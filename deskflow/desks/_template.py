"""Template for a new desk. Copy it, rename it, and add the class to DRIVERS in __init__.py.

It shows the harder kind of desk: one that only knows up, down and stop, and sends
its height as notifications. If your desk accepts a target height, drive() is a
single write, as in linak.py. All UUIDs and bytes here are placeholders.
"""
from __future__ import annotations

import asyncio
import time

from .base import DeskDriver, DeskError, Reading

SERVICE = "00000000-0000-0000-0000-000000000001"
COMMAND_CHAR = "00000000-0000-0000-0000-000000000002"
HEIGHT_CHAR = "00000000-0000-0000-0000-000000000003"
CMD_UP, CMD_DOWN, CMD_STOP = b"\x01", b"\x02", b"\x00"


class TemplateDesk(DeskDriver):
    id = "template"
    label = "Brand and model"
    min_height_mm = 600
    max_height_mm = 1250
    service_uuids = frozenset({SERVICE})
    required_characteristics = (COMMAND_CHAR, HEIGHT_CHAR)
    tolerance_mm = 10      # up/down desks coast to a stop, so allow more
    coast_mm = 8           # stop sending this far before the target; measure it on the real desk

    def __init__(self, client):
        super().__init__(client)
        self._arrived = asyncio.Event()
        self._last: tuple[float, float] | None = None  # (time, height)
        self._speed = 0.0

    async def open(self) -> None:
        await self.client.start_notify(HEIGHT_CHAR, self._on_height)

    async def close(self) -> None:
        await self.client.stop_notify(HEIGHT_CHAR)

    def _on_height(self, _char, data: bytearray) -> None:
        now, height = time.monotonic(), float(int.from_bytes(data[:2], "little"))  # in mm
        if self._last is not None and now > self._last[0]:
            # This desk doesn't report its speed, so derive it. With a coarse scale (1 cm steps)
            # compare over a longer time, or the desk seems to stand still between two steps.
            self._speed = (height - self._last[1]) / (now - self._last[0])
        self._last = (now, height)
        self._arrived.set()

    async def read(self, timeout: float | None = None) -> Reading:
        # Assumes the desk keeps notifying. If it only does so while moving, request the height here.
        self._arrived.clear()
        try:
            await asyncio.wait_for(self._arrived.wait(), timeout or 2.0)
        except asyncio.TimeoutError:
            raise DeskError("The desk doesn't report its height.") from None
        return Reading(self._last[1], self._speed)

    async def drive(self, target_mm: float, now: Reading) -> None:
        left = target_mm - now.height_mm
        if abs(left) <= self.coast_mm:
            await self.stop()
        else:
            await self.client.write_gatt_char(COMMAND_CHAR, CMD_UP if left > 0 else CMD_DOWN)

    async def stop(self) -> None:
        await self.client.write_gatt_char(COMMAND_CHAR, CMD_STOP)
