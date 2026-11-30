"""Read-only connection test for an IKEA IDÅSEN / LINAK desk. Does NOT move the desk."""
import asyncio
import struct

from bleak import BleakClient, BleakScanner

LINAK_CONTROL_SERVICE = "99fa0001-338a-1024-8a49-009c0215f78a"
HEIGHT_CHAR = "99fa0021-338a-1024-8a49-009c0215f78a"
BASE_HEIGHT_MM = 620  # IDÅSEN minimum height; raw value is offset from this in 0.1 mm


async def main():
    print("Scanning for BLE devices (10 s)...")
    found = await BleakScanner.discover(timeout=10.0, return_adv=True)
    desk = None
    for dev, adv in found.values():
        uuids = [u.lower() for u in adv.service_uuids]
        name = dev.name or adv.local_name or ""
        is_desk = LINAK_CONTROL_SERVICE in uuids or "desk" in name.lower()
        if name or is_desk:
            print(f"  {dev.address}  rssi={adv.rssi:>4}  {name}{'   <-- DESK' if is_desk else ''}")
        if is_desk and desk is None:
            desk = dev

    if desk is None:
        print("\nNo desk found. Is the phone app disconnected? Try pressing the desk's BT button.")
        return

    print(f"\nConnecting to {desk.name} ({desk.address})...")
    async with BleakClient(desk, timeout=20.0) as client:
        print("Connected:", client.is_connected)
        raw = await client.read_gatt_char(HEIGHT_CHAR)
        pos, speed = struct.unpack("<Hh", raw[:4])
        print(f"Current height: {BASE_HEIGHT_MM + pos / 10:.1f} mm  (raw={pos}, speed={speed})")


if __name__ == "__main__":
    asyncio.run(main())
