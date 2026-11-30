"""Small movement test on a real desk: raise by 50 mm, pause, return.

Uses the same safe_move as the app. Press Ctrl+C at any time to stop the desk.
Quit Deskflow first, because the desk accepts only one connection.
"""
import asyncio
import sys

from bleak import BleakClient, BleakScanner

from deskflow.desks import check_supported, identify
from deskflow.safe_move import safe_move

DELTA_MM = 50


async def move(driver, target_mm: float) -> bool:
    print(f"  -> moving to {target_mm:.1f} mm")
    result = await safe_move(driver, target_mm, on_progress=lambda f: print(f"     {f:4.0%}"))
    print(f"     {'OK' if result.ok else 'FAILED'}, at {result.height_mm:.1f} mm  {result.message}")
    return result.ok


async def main():
    device = await BleakScanner.find_device_by_filter(
        lambda d, adv: identify(d.name or adv.local_name or "", adv.service_uuids) is not None, timeout=10.0)
    if device is None:
        sys.exit("Desk not found.")
    adv_name = device.name or ""
    async with BleakClient(device, timeout=20.0) as client:
        driver_type = identify(adv_name, [s.uuid for s in client.services])
        if driver_type is None:
            sys.exit("Connected, but it isn't a supported desk.")
        print(f"Found {adv_name}: {driver_type.label}")
        driver = driver_type(client)
        check_supported(driver)
        await driver.open()
        try:
            start = (await driver.read(timeout=40)).height_mm
            print(f"Start height: {start:.1f} mm")
            for i in range(5, 0, -1):
                print(f"Desk will move UP {DELTA_MM} mm in {i}...")
                await asyncio.sleep(1)
            if await move(driver, start + DELTA_MM):
                await asyncio.sleep(2)
                print("Returning to start height")
                await move(driver, start)
        finally:
            await driver.stop()
            await driver.close()
            print("STOP sent")


if __name__ == "__main__":
    asyncio.run(main())
