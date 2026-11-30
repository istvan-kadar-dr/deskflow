"""Bluetooth LE control of a LINAK-based desk (IKEA IDÅSEN).

All BLE work runs on a private asyncio loop in a background thread. Results are
reported back to the Qt thread through signals.

Safety principles:
- Movement goes to an absolute target via the desk's reference input; the desk
  itself handles acceleration and its own anti-collision.
- If the desk stops early, does not start, moves the wrong way (e.g. someone
  presses the panel) or a move takes too long, we stop and give up. No retries.
- A STOP command is always sent at the end of a move.

The connection doubles as the lock between computers: the desk accepts one at a
time and is invisible to others while connected. While `hold` is set it is kept
open, so only this computer can control the desk.
"""
from __future__ import annotations

import asyncio
import logging
import struct
import threading
from dataclasses import dataclass

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakBluetoothNotAvailableError, BleakBluetoothNotAvailableReason
from PySide6.QtCore import QObject, Signal

from .config import IS_MAC, MIN_HEIGHT_MM

log = logging.getLogger(__name__)

LINAK_CONTROL_SERVICE = "99fa0001-338a-1024-8a49-009c0215f78a"
COMMAND_CHAR = "99fa0002-338a-1024-8a49-009c0215f78a"
HEIGHT_CHAR = "99fa0021-338a-1024-8a49-009c0215f78a"
REFERENCE_INPUT_CHAR = "99fa0031-338a-1024-8a49-009c0215f78a"
CMD_WAKEUP = bytes([0xFE, 0x00])
CMD_STOP = bytes([0xFF, 0x00])

BASE_HEIGHT_MM = MIN_HEIGHT_MM  # raw height is an offset from this, in 0.1 mm
MOVE_TIMEOUT_S = 30
START_TIMEOUT_S = 2.5
TARGET_TOLERANCE_MM = 3
POLL_INTERVAL_S = 0.2
CONNECT_ATTEMPTS = 3
FIRST_READ_TIMEOUT_S = 40.0  # the system's pairing dialog stays up for 30 s

PAIRING_HINT = "Hold the Bluetooth button on the desk panel until the light blinks, then try again."
if IS_MAC:
    PAIRING_HINT += " Choose Connect when macOS asks to pair."


class DeskError(Exception):
    """A failure that should be shown to the user."""


class DeskNotNearby(DeskError):
    """The desk isn't advertising: out of range (e.g. at the office) or busy with another device."""


# Link states, as shown to the user
CONNECTED, CONNECTING, DISCONNECTED = "connected", "connecting", "disconnected"
NOT_VISIBLE, PROBLEM = "not_visible", "problem"
NOT_VISIBLE_HINT = ("The desk is out of range, or another device is connected to it. "
                    "If it's another computer, choose Disconnect there first.")


def describe_error(e: Exception) -> str:
    """Tell 'Bluetooth is off' and 'no permission' apart from desk problems."""
    if isinstance(e, BleakBluetoothNotAvailableError):
        if e.reason == BleakBluetoothNotAvailableReason.POWERED_OFF:
            return "Bluetooth is turned off on this computer."
        if e.reason == BleakBluetoothNotAvailableReason.NO_BLUETOOTH:
            return "This computer has no Bluetooth."
        if e.reason.name.startswith("DENIED"):
            return ("Deskflow isn't allowed to use Bluetooth. Turn it on under System Settings > "
                    "Privacy & Security > Bluetooth." if IS_MAC else
                    "Deskflow isn't allowed to use Bluetooth. Check the Windows privacy settings.")
        return "Bluetooth isn't available right now."
    return str(e) or type(e).__name__


@dataclass
class MoveResult:
    ok: bool
    height_mm: float | None
    message: str = ""
    not_nearby: bool = False


def raw_to_mm(raw: int) -> float:
    return BASE_HEIGHT_MM + raw / 10


def mm_to_raw(mm: float) -> int:
    return int(round((mm - BASE_HEIGHT_MM) * 10))


class DeskController(QObject):
    """Thread-safe facade. Call the public methods from the Qt thread."""

    height_read = Signal(float)  # mm
    move_finished = Signal(object)  # MoveResult
    move_progress = Signal(float)  # 0..1 of the way from start to target
    connection_changed = Signal(bool, str)  # reachable, message
    not_nearby = Signal()  # the desk wasn't seen at all
    probe_finished = Signal(bool)  # light presence check: desk seen?
    scan_finished = Signal(list)  # [(name, address)]
    scan_failed = Signal(str)
    link_changed = Signal(str, str)  # link state, detail

    def __init__(self, address: str = "", parent=None):
        super().__init__(parent)
        self.address = address
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="ble", daemon=True)
        self._thread.start()
        self._lock = asyncio.Lock()
        self._busy = False
        self.hold = True  # keep the connection open between operations
        self._client: BleakClient | None = None
        self.link = DISCONNECTED

    @property
    def busy(self) -> bool:
        return self._busy

    # ----- public API (Qt thread) -----
    def read_height(self) -> None:
        self._submit(self._read_height_job())

    def move_to(self, target_mm: float) -> None:
        self._submit(self._move_job(target_mm))

    def scan(self) -> None:
        self._submit(self._scan_job())

    def probe(self) -> None:
        """Listen briefly for the desk's advertisement, without connecting."""
        self._submit(self._probe_job())

    def release(self) -> None:
        """Disconnect, after any running move, so another device can use the desk."""
        self.hold = False
        self._submit(self._release_job())

    def set_address(self, address: str) -> None:
        if address != self.address:
            self.address = address
            self._submit(self._drop_job())

    def shutdown(self) -> None:
        self.hold = False
        future = asyncio.run_coroutine_threadsafe(self._release_job(), self._loop)
        try:
            future.result(timeout=3)
        except Exception:  # noqa: BLE001  (a move is running; the process exit drops the link)
            log.warning("Could not disconnect cleanly")
        self._loop.call_soon_threadsafe(self._loop.stop)

    # ----- internals (BLE thread) -----
    def _submit(self, coro) -> None:
        asyncio.run_coroutine_threadsafe(coro, self._loop)

    def _set_link(self, state: str, detail: str = "") -> None:
        if state != self.link:
            log.info("Desk link: %s %s", state, detail)
        self.link = state
        self.link_changed.emit(state, detail)

    def _on_disconnect(self, client: BleakClient) -> None:
        if client is self._client:  # not one we let go of ourselves
            self._client = None
            self._set_link(DISCONNECTED, "The connection to the desk was lost.")

    async def _acquire(self) -> BleakClient:
        """The open connection if it still answers, else a new one. Nothing has been written to the desk yet."""
        client = self._client
        if client is not None:
            try:
                if client.is_connected and client.address == self.address:
                    await asyncio.wait_for(self._read(client), 5)
                    return client
            except Exception as e:  # noqa: BLE001
                log.info("Open connection no longer answers: %s", type(e).__name__)
            await self._drop()
        self._set_link(CONNECTING)
        client = None
        try:
            client = await self._connect()
            await self._ensure_paired(client)
        except BaseException as e:
            if client is not None:
                await self._close(client)
            if isinstance(e, DeskNotNearby):
                self._set_link(NOT_VISIBLE, NOT_VISIBLE_HINT)
            elif isinstance(e, Exception):
                self._set_link(PROBLEM, describe_error(e))
            raise
        if not client.is_connected:
            self._set_link(DISCONNECTED, "The connection to the desk was lost.")
            raise DeskError("The connection to the desk was lost.")
        self._client = client
        self._set_link(CONNECTED)
        return client

    async def _done(self) -> None:
        if not self.hold and self._client is not None:
            await self._drop()
            self._set_link(DISCONNECTED)

    async def _drop(self) -> None:
        client, self._client = self._client, None
        if client is not None:
            await self._close(client)

    @staticmethod
    async def _close(client: BleakClient) -> None:
        try:
            await client.disconnect()
        except Exception as e:  # noqa: BLE001
            log.warning("Disconnect failed: %s", e)

    async def _release_job(self) -> None:
        async with self._lock:
            if not self.hold:  # not asked to connect again in the meantime
                await self._drop()
                self._set_link(DISCONNECTED)

    async def _drop_job(self) -> None:
        async with self._lock:
            await self._drop()
            self._set_link(DISCONNECTED)

    async def _connect(self) -> BleakClient:
        if not self.address:
            raise DeskError("No desk selected. Open Settings and scan for your desk.")
        device = None
        for _ in range(2):  # two short listens, so a missed advertisement isn't mistaken for "away"
            device = await BleakScanner.find_device_by_address(self.address, timeout=6.0)
            if device is not None:
                break
        if device is None:
            raise DeskNotNearby("Desk not nearby.")
        last_err: Exception | None = None
        for attempt in range(1, CONNECT_ATTEMPTS + 1):
            try:
                client = BleakClient(device, timeout=15.0, disconnected_callback=self._on_disconnect)
                await client.connect()
                return client
            except Exception as e:  # noqa: BLE001
                last_err = e
                log.warning("Connect attempt %d failed: %s", attempt, e)
                await asyncio.sleep(1.0)
        raise DeskError(
            "Can't connect to the desk. Is the phone app or another computer connected to it?"
            + (f" If it isn't paired with this Mac yet: {PAIRING_HINT}" if IS_MAC
               else f" ({last_err})")
        )

    @staticmethod
    async def _ensure_paired(client: BleakClient) -> None:
        """macOS has no pairing API: the first protected read makes the system ask.

        Wait long enough for the user to answer, before anything else is sent.
        """
        if not IS_MAC:
            return
        try:
            await client.read_gatt_char(HEIGHT_CHAR, timeout=FIRST_READ_TIMEOUT_S)
        except Exception as e:  # noqa: BLE001
            log.warning("First read failed (not paired?): %s %s", type(e).__name__, e)
            raise DeskError(f"The desk isn't paired with this Mac. {PAIRING_HINT}") from e

    @staticmethod
    async def _read(client: BleakClient) -> tuple[int, int]:
        raw = await client.read_gatt_char(HEIGHT_CHAR)
        pos, speed = struct.unpack("<Hh", raw[:4])
        return pos, speed

    async def _read_height_job(self) -> None:
        async with self._lock:
            try:
                try:
                    client = await self._acquire()
                    pos, _ = await self._read(client)
                finally:
                    await self._done()
                mm = raw_to_mm(pos)
                self.connection_changed.emit(True, "")
                self.height_read.emit(mm)
            except DeskNotNearby:
                self.not_nearby.emit()
            except Exception as e:  # noqa: BLE001
                log.warning("Read height failed: %s", e)
                self.connection_changed.emit(False, describe_error(e))

    async def _move_job(self, target_mm: float) -> None:
        async with self._lock:
            self._busy = True
            try:
                result = await self._move(target_mm)
            except DeskNotNearby as e:
                result = MoveResult(False, None, str(e), not_nearby=True)
                self.not_nearby.emit()
            except Exception as e:  # noqa: BLE001
                log.exception("Move failed")
                result = MoveResult(False, None, describe_error(e))
                self.connection_changed.emit(False, describe_error(e))
            finally:
                self._busy = False
            log.info("Move result: %s", result)
            self.move_finished.emit(result)

    async def _move(self, target_mm: float) -> MoveResult:
        client = await self._acquire()
        self.connection_changed.emit(True, "")
        last_pos = None
        try:
            target = mm_to_raw(target_mm)
            start, _ = await self._read(client)
            last_pos = start
            direction = 1 if target > start else -1
            if abs(target - start) <= TARGET_TOLERANCE_MM * 10:
                return MoveResult(True, raw_to_mm(start), "Already there")

            await client.write_gatt_char(COMMAND_CHAR, CMD_WAKEUP)
            await client.write_gatt_char(COMMAND_CHAR, CMD_STOP)

            loop = asyncio.get_running_loop()
            t0 = loop.time()
            moved = False
            best_dist = total = abs(target - start)
            self.move_progress.emit(0.0)
            while True:
                now = loop.time()
                if now - t0 > MOVE_TIMEOUT_S:
                    return MoveResult(False, raw_to_mm(last_pos), "The move took too long, so it was stopped.")
                await client.write_gatt_char(REFERENCE_INPUT_CHAR, struct.pack("<H", target))
                await asyncio.sleep(POLL_INTERVAL_S)
                pos, speed = await self._read(client)
                last_pos = pos
                dist = abs(target - pos)
                self.move_progress.emit(max(0.0, min(1.0, 1 - dist / total)))

                if dist <= TARGET_TOLERANCE_MM * 10 and speed == 0:
                    return MoveResult(True, raw_to_mm(pos))

                if speed != 0:
                    moved = True
                    if (speed > 0) != (direction > 0):
                        return MoveResult(False, raw_to_mm(pos),
                                          "The desk moved the other way (panel pressed?), so the move was cancelled.")

                if dist > best_dist + 50:  # drifted >5 mm away from target
                    return MoveResult(False, raw_to_mm(pos),
                                      "The desk moved away from the target, so the move was cancelled.")
                best_dist = min(best_dist, dist)

                if not moved and now - t0 > START_TIMEOUT_S:
                    return MoveResult(False, raw_to_mm(pos), "The desk didn't start moving.")
                if moved and speed == 0:
                    return MoveResult(False, raw_to_mm(pos),
                                      "The desk stopped before reaching the target. "
                                      "Something may be in the way, so it wasn't retried.")
        finally:
            try:
                await client.write_gatt_char(COMMAND_CHAR, CMD_STOP)
            except Exception:  # noqa: BLE001
                log.warning("Could not send STOP")
            if last_pos is not None:
                self.height_read.emit(raw_to_mm(last_pos))
            await self._done()

    async def _probe_job(self) -> None:
        async with self._lock:
            found = False
            try:
                if self.address:
                    found = await BleakScanner.find_device_by_address(self.address, timeout=6.0) is not None
            except Exception as e:  # noqa: BLE001  (e.g. Bluetooth switched off)
                log.debug("Probe failed: %s", e)
            self.probe_finished.emit(found)

    async def _scan_job(self) -> None:
        async with self._lock:
            found = []
            try:
                results = await BleakScanner.discover(timeout=8.0, return_adv=True)
                for dev, adv in results.values():
                    uuids = [u.lower() for u in adv.service_uuids]
                    name = dev.name or adv.local_name or ""
                    if LINAK_CONTROL_SERVICE in uuids or name.lower().startswith("desk"):
                        found.append((name or dev.address, dev.address))
            except Exception as e:  # noqa: BLE001
                log.warning("Scan failed: %s", e)
                self.scan_failed.emit(describe_error(e))
                return
            self.scan_finished.emit(found)
