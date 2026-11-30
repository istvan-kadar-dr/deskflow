"""Safety rules, checked without a desk: python -m unittest"""
import asyncio
import unittest

from deskflow.desks import DeskDriver, Reading
from deskflow.safe_move import safe_move


class FakeDesk(DeskDriver):
    """Follows a script of (height, speed); the last entry repeats."""

    id, label = "fake", "Fake"
    min_height_mm, max_height_mm = 600, 1300
    poll_interval_s = 0.001
    start_timeout_s = 0.02
    move_timeout_s = 0.05

    def __init__(self, *script):
        super().__init__(client=None)
        self.script = list(script)
        self.calls = []

    async def read(self, timeout=None):
        item = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(item, Exception):
            raise item
        return Reading(*item)

    async def prepare_move(self):
        self.calls.append("prepare")

    async def drive(self, target_mm, now):
        self.calls.append("drive")

    async def stop(self):
        self.calls.append("stop")


def run(desk, target):
    return asyncio.run(safe_move(desk, target))


class SafeMoveTest(unittest.TestCase):
    def check(self, desk, target, ok, words=""):
        result = run(desk, target)
        self.assertEqual(result.ok, ok, result)
        self.assertIn(words, result.message)
        self.assertEqual(desk.calls[-1], "stop")  # whatever happened
        return result

    def test_arrives(self):
        self.check(FakeDesk((700, 0), (750, 10), (799, 5), (800, 0)), 800, True)

    def test_already_there_does_not_move(self):
        desk = FakeDesk((802, 0))
        self.check(desk, 800, True, "Already there")
        self.assertNotIn("drive", desk.calls)

    def test_obstacle(self):
        self.check(FakeDesk((700, 0), (750, 10), (760, 0)), 800, False, "stopped before")

    def test_does_not_start(self):
        self.check(FakeDesk((700, 0)), 800, False, "didn't start")

    def test_wrong_way(self):
        self.check(FakeDesk((700, 0), (699, -10)), 800, False, "other way")

    def test_drifts_away_without_speed_sign(self):
        self.check(FakeDesk((700, 0), (720, 1), (710, 1)), 800, False, "away from the target")

    def test_takes_too_long(self):
        self.check(FakeDesk((700, 0), (701, 1)), 800, False, "too long")

    def test_out_of_range_does_not_move(self):
        for target in (599, 1301):
            desk = FakeDesk((700, 0))
            self.check(desk, target, False, "outside")
            self.assertNotIn("drive", desk.calls)

    def test_connection_lost_still_tries_to_stop(self):
        desk = FakeDesk((700, 0), (710, 10), OSError("gone"))
        with self.assertRaises(OSError):
            run(desk, 800)
        self.assertEqual(desk.calls[-1], "stop")


if __name__ == "__main__":
    unittest.main()
