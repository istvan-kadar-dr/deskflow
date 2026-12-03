"""Bluetooth connection to a desk of any type.

All BLE work runs on a private asyncio loop in a background thread. Results are
reported back to the Qt thread through signals. What is specific to a type of
desk lives in desks/, how it's moved safely in safe_move.py.

The connection doubles as the lock between computers: the desk accepts one at a
time and is invisible to others while connected. While `hold` is set it is kept
open, so only this computer can control the desk.
"""
from __future__ import annotations

import asyncio
import logging
import threading

from bleak import BleakClient, BleakScanner
from bleak.exc import BleakBluetoothNotAvailableError, BleakBluetoothNotAvailableReason
from PySide6.QtCore import QObject, Signal

from .config import IS_MAC
from .desks import (DEFAULT_DRIVER_ID, DeskDriver, DeskError, DeskNotNearby, FoundDesk, check_supported, driver_by_id,
                    identify)
from .safe_move import MoveResult, safe_move

log = logging.getLogger(__name__)

CONNECT_ATTEMPTS = 3
FIRST_READ_TIMEOUT_S = 40.0  # the system's pairing dialog stays up for 30 s

PAIRING_HINT = ("Put the desk in Bluetooth pairing mode (often a Bluetooth button on its panel, held until a light "
                "blinks), then try again.")


def pairing_hint(driver: type[DeskDriver]) -> str:
    return driver.pairing_hint + (" Choose Connect when macOS asks to pair." if IS_MAC else "")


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


class DeskController(QObject):
    """Thread-safe facade. Call the public methods from the Qt thread."""

    height_read = Signal(float)  # mm
    move_finished = Signal(object)  # MoveResult
    move_progress = Signal(float)  # 0..1 of the way from start to target
    connection_changed = Signal(bool, str)  # reachable, message
    not_nearby = Signal()  # the desk wasn't seen at all
    probe_finished = Signal(bool)  # light presence check: desk seen?
    scan_finished = Signal(list)  # [FoundDesk]
    scan_failed = Signal(str)
    link_changed = Signal(str, str)  # link state, detail

    def __init__(self, address: str = "", driver_id: str = DEFAULT_DRIVER_ID, parent=None):
        super().__init__(parent)
        self.address = address
        self.driver_id = driver_id
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="ble", daemon=True)
        self._thread.start()
        self._lock = asyncio.Lock()
        self._busy = False
        self.hold = True  # keep the connection open between operations
        self._driver: DeskDriver | None = None  # of the open connection
        # Every client this process opened. A connection the app lost track of (e.g. one macOS completed
        # after the attempt had timed out) would hold the desk unseen: the desk stops advertising, so no
        # computer can find it until this process quits. Such leftovers are closed by _sweep().
        self._clients: set[BleakClient] = set()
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

    def release_now(self, timeout: float = 3.0) -> None:
        """Disconnect and wait for it, e.g. before the computer sleeps. A running move still finishes first."""
        self.hold = False
        future = asyncio.run_coroutine_threadsafe(self._release_job(), self._loop)
        try:
            future.result(timeout=timeout)
        except Exception:  # noqa: BLE001  (a move is running: it lets go right after, with its STOP)
            log.warning("Could not let go of the desk within %.0f s", timeout)

    def set_desk(self, address: str, driver_id: str) -> None:
        if (address, driver_id) != (self.address, self.driver_id):
            self.address, self.driver_id = address, driver_id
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
        if self._driver is not None and client is self._driver.client:  # not one we let go of ourselves
            self._driver = None
            self._set_link(DISCONNECTED, "The connection to the desk was lost.")

    async def _acquire(self) -> DeskDriver:
        """The open connection if it still answers, else a new one. The desk hasn't been told to move yet."""
        driver = self._driver
        if driver is not None:
            try:
                if (driver.client.is_connected and driver.client.address == self.address
                        and driver.id == self.driver_id):
                    await asyncio.wait_for(driver.read(), 5)
                    return driver
            except Exception as e:  # noqa: BLE001
                log.info("Open connection no longer answers: %s", type(e).__name__)
            await self._drop()
        self._set_link(CONNECTING)
        driver = None
        try:
            driver_type = driver_by_id(self.driver_id)
            driver = driver_type(await self._connect(driver_type))
            check_supported(driver)
            await self._open(driver)
        except BaseException as e:
            if driver is not None:
                await self._close(driver)
            if isinstance(e, DeskNotNearby):
                self._set_link(NOT_VISIBLE, NOT_VISIBLE_HINT)
            elif isinstance(e, Exception):
                self._set_link(PROBLEM, describe_error(e))
            raise
        if not driver.client.is_connected:
            self._set_link(DISCONNECTED, "The connection to the desk was lost.")
            raise DeskError("The connection to the desk was lost.")
        self._driver = driver
        self._set_link(CONNECTED)
        return driver

    @staticmethod
    async def _open(driver: DeskDriver) -> None:
        """Open the driver and, where the desk needs it, wait for pairing.

        macOS has no pairing API: the first protected access makes the system ask.
        Wait long enough for the user to answer, before anything else is sent.
        """
        if not (IS_MAC and driver.needs_pairing):
            await driver.open()
            return
        try:
            await asyncio.wait_for(driver.open(), FIRST_READ_TIMEOUT_S)
            await driver.read(timeout=FIRST_READ_TIMEOUT_S)
        except Exception as e:  # noqa: BLE001
            log.warning("First read failed (not paired?): %s %s", type(e).__name__, e)
            raise DeskError(f"The desk isn't paired with this Mac. {pairing_hint(type(driver))}") from e

    async def _done(self) -> None:
        if not self.hold and self._driver is not None:
            await self._drop()
            self._set_link(DISCONNECTED)

    async def _drop(self) -> None:
        driver, self._driver = self._driver, None
        if driver is not None:
            await self._close(driver)
        await self._sweep()

    async def _close(self, driver: DeskDriver) -> None:
        try:
            if driver.client.is_connected:
                await driver.close()
        except Exception as e:  # noqa: BLE001
            log.warning("Driver close failed: %s", e)
        await self._discard(driver.client)

    async def _discard(self, client: BleakClient) -> None:
        """Disconnect a client (also cancels a connection still being made) and forget it once it's gone."""
        try:
            await client.disconnect()
        except Exception as e:  # noqa: BLE001
            log.warning("Disconnect failed: %s", e)
        try:
            gone = not client.is_connected
        except Exception:  # noqa: BLE001
            gone = True
        if gone:
            self._clients.discard(client)  # otherwise kept, so the next sweep tries again

    async def _sweep(self) -> None:
        """Close every connection of this process that isn't the one in use."""
        current = self._driver.client if self._driver is not None else None
        for client in list(self._clients):
            if client is current:
                continue
            try:
                connected = client.is_connected
            except Exception:  # noqa: BLE001
                connected = False
            if connected:
                log.warning("Closing a leftover connection to the desk")
            await self._discard(client)

    async def _release_job(self) -> None:
        async with self._lock:
            if not self.hold:  # not asked to connect again in the meantime
                await self._drop()
                self._set_link(DISCONNECTED)

    async def _drop_job(self) -> None:
        async with self._lock:
            await self._drop()
            self._set_link(DISCONNECTED)

    async def _connect(self, driver_type: type[DeskDriver]) -> BleakClient:
        if not self.address:
            raise DeskError("No desk selected. Open Settings and scan for your desk.")
        await self._sweep()  # a leftover connection of ours would hide the desk from the search below
        device = None
        for _ in range(2):  # two short listens, so a missed advertisement isn't mistaken for "away"
            device = await BleakScanner.find_device_by_address(self.address, timeout=6.0)
            if device is not None:
                break
        if device is None:
            raise DeskNotNearby("Desk not nearby.")
        last_err: Exception | None = None
        for attempt in range(1, CONNECT_ATTEMPTS + 1):
            client = BleakClient(device, timeout=15.0, disconnected_callback=self._on_disconnect)
            self._clients.add(client)
            try:
                await client.connect()
                return client
            except BaseException as e:
                # A failed or cancelled attempt may still have connected (or connect later): close it.
                await self._discard(client)
                if not isinstance(e, Exception):
                    raise
                last_err = e
                log.warning("Connect attempt %d failed: %s", attempt, e)
                await asyncio.sleep(1.0)
        raise DeskError(
            "Can't connect to the desk. Is the phone app or another computer connected to it?"
            + (f" If it isn't paired with this Mac yet: {pairing_hint(driver_type)}" if IS_MAC and driver_type.needs_pairing
               else f" ({last_err})")
        )

    async def _read_height_job(self) -> None:
        async with self._lock:
            try:
                try:
                    driver = await self._acquire()
                    mm = (await driver.read()).height_mm
                finally:
                    await self._done()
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
        driver = await self._acquire()
        self.connection_changed.emit(True, "")
        try:
            return await safe_move(driver, target_mm, self.move_progress.emit, self.height_read.emit)
        finally:
            await self._done()

    async def _probe_job(self) -> None:
        async with self._lock:
            found = False
            try:
                await self._sweep()  # our own leftover connection would keep the desk invisible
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
                    name = dev.name or adv.local_name or ""
                    driver = identify(name, adv.service_uuids)
                    if driver is not None:
                        found.append(FoundDesk(name or dev.address, dev.address, driver.id))
            except Exception as e:  # noqa: BLE001
                log.warning("Scan failed: %s", e)
                self.scan_failed.emit(describe_error(e))
                return
            self.scan_finished.emit(found)
