"""LINAK Bluetooth controllers (IKEA IDÅSEN, LINAK DPG1C).

The desk drives to an absolute target by itself while it keeps receiving it, with
its own acceleration, braking and anti-collision.
"""
from __future__ import annotations

import struct

from .base import DeskDriver, Reading

CONTROL_SERVICE = "99fa0001-338a-1024-8a49-009c0215f78a"
COMMAND_CHAR = "99fa0002-338a-1024-8a49-009c0215f78a"
HEIGHT_CHAR = "99fa0021-338a-1024-8a49-009c0215f78a"
REFERENCE_INPUT_CHAR = "99fa0031-338a-1024-8a49-009c0215f78a"
CMD_WAKEUP = bytes([0xFE, 0x00])
CMD_STOP = bytes([0xFF, 0x00])


class LinakDesk(DeskDriver):
    id = "linak"
    label = "IKEA IDÅSEN and other LINAK DPG1C desks"
    min_height_mm = 620  # the desk reports an offset from this, in 0.1 mm
    max_height_mm = 1270
    service_uuids = frozenset({CONTROL_SERVICE})
    required_characteristics = (COMMAND_CHAR, HEIGHT_CHAR, REFERENCE_INPUT_CHAR)
    needs_pairing = True
    pairing_hint = "Hold the Bluetooth button on the desk panel until the light blinks, then try again."

    @classmethod
    def matches_name(cls, name: str) -> bool:
        return name.lower().startswith("desk")  # "Desk ####"; it doesn't always advertise the service

    async def read(self, timeout: float | None = None) -> Reading:
        kwargs = {} if timeout is None else {"timeout": timeout}
        raw = await self.client.read_gatt_char(HEIGHT_CHAR, **kwargs)
        pos, speed = struct.unpack("<Hh", raw[:4])
        return Reading(self.min_height_mm + pos / 10, speed)

    async def prepare_move(self) -> None:
        await self.client.write_gatt_char(COMMAND_CHAR, CMD_WAKEUP)
        await self.client.write_gatt_char(COMMAND_CHAR, CMD_STOP)

    async def drive(self, target_mm: float, now: Reading) -> None:
        raw = int(round((target_mm - self.min_height_mm) * 10))
        await self.client.write_gatt_char(REFERENCE_INPUT_CHAR, struct.pack("<H", raw))

    async def stop(self) -> None:
        await self.client.write_gatt_char(COMMAND_CHAR, CMD_STOP)
