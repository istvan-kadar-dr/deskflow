"""Small movement test for an IKEA IDÅSEN / LINAK desk: raise by 50 mm, pause, return.

Safety: 5 s countdown, per-move timeout, and a STOP command is always sent at the end.
Press Ctrl+C at any time to stop the desk.
"""
import asyncio
import struct
import sys

from bleak import BleakClient, BleakScanner

LINAK_CONTROL_SERVICE = "99fa0001-338a-1024-8a49-009c0215f78a"
COMMAND_CHAR = "99fa0002-338a-1024-8a49-009c0215f78a"
HEIGHT_CHAR = "99fa0021-338a-1024-8a49-009c0215f78a"
REFERENCE_INPUT_CHAR = "99fa0031-338a-1024-8a49-009c0215f78a"
CMD_WAKEUP = bytes([0xFE, 0x00])
CMD_STOP = bytes([0xFF, 0x00])
BASE_HEIGHT_MM = 620
DELTA_MM = 50
MOVE_TIMEOUT_S = 20


async def read_pos(client):
    raw = await client.read_gatt_char(HEIGHT_CHAR)
    pos, speed = struct.unpack("<Hh", raw[:4])
    return pos, speed


def mm(pos):
    return BASE_HEIGHT_MM + pos / 10


async def move_to(client, target_pos):
    print(f"  -> moving to {mm(target_pos):.1f} mm")
    await client.write_gatt_char(COMMAND_CHAR, CMD_WAKEUP)
    await client.write_gatt_char(COMMAND_CHAR, CMD_STOP)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + MOVE_TIMEOUT_S
    moved = False
    while loop.time() < deadline:
        await client.write_gatt_char(REFERENCE_INPUT_CHAR, struct.pack("<H", target_pos))
        await asyncio.sleep(0.2)
        pos, speed = await read_pos(client)
        print(f"     {mm(pos):7.1f} mm  speed={speed}")
        if speed != 0:
            moved = True
        if abs(pos - target_pos) <= 20 and speed == 0:  # within 2 mm and stopped
            return True
        if moved and speed == 0:  # desk stopped on its own (e.g. anti-collision)
            print("     desk stopped before reaching target")
            return False
    print("     timeout")
    return False


async def main():
    # The IDÅSEN doesn't always advertise the LINAK service, so match the "Desk XXXX" name too.
    device = await BleakScanner.find_device_by_filter(
        lambda d, adv: LINAK_CONTROL_SERVICE in [u.lower() for u in adv.service_uuids]
        or (d.name or adv.local_name or "").lower().startswith("desk"),
        timeout=10.0)
    if device is None:
        sys.exit("Desk not found.")
    print(f"Found {device.name} ({device.address})")
    async with BleakClient(device, timeout=20.0) as client:
        try:
            start, _ = await read_pos(client)
            print(f"Start height: {mm(start):.1f} mm")
            for i in range(5, 0, -1):
                print(f"Desk will move UP {DELTA_MM} mm in {i}...")
                await asyncio.sleep(1)
            await move_to(client, start + DELTA_MM * 10)
            await asyncio.sleep(2)
            print("Returning to start height")
            await move_to(client, start)
            end, _ = await read_pos(client)
            print(f"End height: {mm(end):.1f} mm")
        finally:
            await client.write_gatt_char(COMMAND_CHAR, CMD_STOP)
            print("STOP sent")


if __name__ == "__main__":
    asyncio.run(main())
