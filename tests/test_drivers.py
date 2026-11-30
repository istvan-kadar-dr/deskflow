"""Checks every listed driver, and the IDÅSEN's exact bytes: python -m unittest"""
import asyncio
import struct
import unittest

from deskflow.desks import DRIVERS, DeskError, Reading, driver_by_id, identify
from deskflow.desks import linak
from deskflow.desks._template import TemplateDesk


class FakeClient:
    def __init__(self, data=b""):
        self.data, self.written = data, []

    async def read_gatt_char(self, char, **kwargs):
        return self.data

    async def write_gatt_char(self, char, data):
        self.written.append((char, bytes(data)))


class RegistryTest(unittest.TestCase):
    def test_every_driver_is_complete(self):
        self.assertEqual(len({d.id for d in DRIVERS}), len(DRIVERS), "ids must be unique")
        for d in [*DRIVERS, TemplateDesk]:
            with self.subTest(d.__name__):
                d(client=None)  # fails if a method is missing
                self.assertTrue(d.id and d.label and d.required_characteristics)
                self.assertLess(d.min_height_mm, d.max_height_mm)
                self.assertGreater(d.move_timeout_s, d.start_timeout_s)

    def test_template_is_not_active(self):
        self.assertNotIn(TemplateDesk, DRIVERS)

    def test_unknown_driver_is_refused(self):
        with self.assertRaises(DeskError):
            driver_by_id("nonsense")


class LinakTest(unittest.TestCase):
    def test_identified_by_service_or_name(self):
        self.assertIs(identify("", [linak.CONTROL_SERVICE.upper()]), linak.LinakDesk)
        self.assertIs(identify("Desk 1234", []), linak.LinakDesk)
        self.assertIsNone(identify("Headphones", ["0000180f-0000-1000-8000-00805f9b34fb"]))

    def test_read(self):
        desk = linak.LinakDesk(FakeClient(struct.pack("<Hh", 1587, -320)))
        self.assertEqual(asyncio.run(desk.read()), Reading(778.7, -320))

    def test_commands(self):
        client = FakeClient()
        desk = linak.LinakDesk(client)

        async def go():
            await desk.prepare_move()
            await desk.drive(1100, Reading(780, 0))
            await desk.stop()
        asyncio.run(go())
        self.assertEqual(client.written, [
            (linak.COMMAND_CHAR, b"\xfe\x00"), (linak.COMMAND_CHAR, b"\xff\x00"),
            (linak.REFERENCE_INPUT_CHAR, struct.pack("<H", 4800)), (linak.COMMAND_CHAR, b"\xff\x00")])


if __name__ == "__main__":
    unittest.main()
