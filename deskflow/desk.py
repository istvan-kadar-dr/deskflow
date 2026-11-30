"""Bluetooth LE control of a LINAK-based desk (IKEA IDÅSEN).

All BLE work runs on a private asyncio loop in a background thread. Results are
reported back to the Qt thread through signals.

Safety principles:
- Movement goes to an absolute target via the desk's reference input; the desk
  itself handles acceleration and its own anti-collision.
- If the desk stops early, does not start, moves the wrong way (e.g. someone
  presses the panel) or a move takes too long, we stop and give up. No retries.
- A STOP command is always sent at the end of a move.
"""
from __future__ import annotations

import asyncio
import logging
import struct
import threading
from dataclasses import dataclass

from bleak import BleakClient, BleakScanner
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

    def __init__(self, address: str = "", parent=None):
        super().__init__(parent)
        self.address = address
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="ble", daemon=True)
        self._thread.start()
        self._lock = asyncio.Lock()
        self._busy = False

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

    def shutdown(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)

    # ----- internals (BLE thread) -----
    def _submit(self, coro) -> None:
        asyncio.run_coroutine_threadsafe(coro, self._loop)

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
                client = BleakClient(device, timeout=15.0)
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
                client = await self._connect()
                try:
                    await self._ensure_paired(client)
                    pos, _ = await self._read(client)
                finally:
                    await client.disconnect()
                mm = raw_to_mm(pos)
                self.connection_changed.emit(True, "")
                self.height_read.emit(mm)
            except DeskNotNearby:
                self.not_nearby.emit()
            except Exception as e:  # noqa: BLE001
                log.warning("Read height failed: %s", e)
                self.connection_changed.emit(False, str(e))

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
                result = MoveResult(False, None, str(e))
                self.connection_changed.emit(False, str(e))
            finally:
                self._busy = False
            log.info("Move result: %s", result)
            self.move_finished.emit(result)

    async def _move(self, target_mm: float) -> MoveResult:
        client = await self._connect()
        self.connection_changed.emit(True, "")
        last_pos = None
        try:
            await self._ensure_paired(client)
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
            await client.disconnect()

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
            self.scan_finished.emit(found)
