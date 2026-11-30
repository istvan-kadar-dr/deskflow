"""Read-only connection test. Does NOT move the desk.

    python test_connection.py                  find a supported desk and read its height
    python test_connection.py --inspect NAME   list what a device offers (to write a driver for it)
"""
import argparse
import asyncio

from bleak import BleakClient, BleakScanner

from deskflow.desks import check_supported, identify


async def main(inspect: str | None):
    print("Scanning for BLE devices (10 s)...")
    found = await BleakScanner.discover(timeout=10.0, return_adv=True)
    chosen = driver_type = None
    for dev, adv in found.values():
        name = dev.name or adv.local_name or ""
        driver = identify(name, adv.service_uuids)
        if name or driver:
            print(f"  {dev.address}  rssi={adv.rssi:>4}  {name}{f'   <-- {driver.label}' if driver else ''}")
        wanted = inspect.lower() in (name.lower(), dev.address.lower()) if inspect else driver is not None
        if wanted and chosen is None:
            chosen, driver_type = dev, driver

    if chosen is None:
        print("\nNot found. Is another device connected to it? Try pressing the desk's Bluetooth button.")
        return

    print(f"\nConnecting to {chosen.name} ({chosen.address})...")
    async with BleakClient(chosen, timeout=20.0) as client:
        if inspect:
            for service in client.services:
                print(f"service {service.uuid}  {service.description}")
                for char in service.characteristics:
                    print(f"    {char.uuid}  {', '.join(char.properties)}")
            return
        driver = driver_type(client)
        check_supported(driver)
        await driver.open()
        try:
            now = await driver.read(timeout=40)  # time to accept a pairing dialog
        finally:
            await driver.close()
        print(f"Current height: {now.height_mm:.1f} mm  (speed={now.speed})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--inspect", metavar="NAME", help="name or address of any Bluetooth LE device")
    asyncio.run(main(parser.parse_args().inspect))
