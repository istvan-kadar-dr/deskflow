"""The one place where a desk is moved, whatever its type.

Safety principles:
- If the desk stops early, does not start, moves the wrong way (e.g. someone
  presses the panel) or a move takes too long, we stop and give up. No retries.
- A STOP command is always sent at the end of a move.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Callable

from .desks import DeskDriver

log = logging.getLogger(__name__)
DRIFT_MM = 5  # this much further from the target than before = moving away


@dataclass
class MoveResult:
    ok: bool
    height_mm: float | None
    message: str = ""
    not_nearby: bool = False


async def safe_move(driver: DeskDriver, target_mm: float,
                    on_progress: Callable[[float], None] = lambda fraction: None,
                    on_height: Callable[[float], None] = lambda mm: None) -> MoveResult:
    """Move to an absolute height. on_progress gets 0..1, on_height the final height."""
    last: float | None = None
    try:
        now = await driver.read()
        start = last = now.height_mm
        if not driver.min_height_mm <= target_mm <= driver.max_height_mm:
            return MoveResult(False, start, f"{target_mm:.0f} mm is outside this desk's range "
                                            f"({driver.min_height_mm}–{driver.max_height_mm} mm).")
        direction = 1 if target_mm > start else -1
        best = total = _distance(target_mm, start)
        if total <= driver.tolerance_mm:
            return MoveResult(True, start, "Already there")

        await driver.prepare_move()

        loop = asyncio.get_running_loop()
        t0 = loop.time()
        moved = False
        on_progress(0.0)
        while True:
            elapsed = loop.time() - t0
            if elapsed > driver.move_timeout_s:
                return MoveResult(False, last, "The move took too long, so it was stopped.")
            await driver.drive(target_mm, now)
            await asyncio.sleep(driver.poll_interval_s)
            now = await driver.read()
            last = now.height_mm
            dist = _distance(target_mm, last)
            on_progress(max(0.0, min(1.0, 1 - dist / total)))

            if dist <= driver.tolerance_mm and now.speed == 0:
                return MoveResult(True, last)

            if now.speed != 0:
                moved = True
                if (now.speed > 0) != (direction > 0):
                    return MoveResult(False, last,
                                      "The desk reversed: its anti-collision may have hit something, "
                                      "or the panel was pressed. The move was cancelled.")

            if dist > best + DRIFT_MM:
                return MoveResult(False, last, "The desk moved away from the target, so the move was cancelled.")
            best = min(best, dist)

            if not moved and elapsed > driver.start_timeout_s:
                return MoveResult(False, last, "The desk didn't start moving.")
            if moved and now.speed == 0:
                return MoveResult(False, last, "The desk stopped before reaching the target. "
                                               "Something may be in the way, so it wasn't retried.")
    finally:
        try:
            await driver.stop()
        except Exception:  # noqa: BLE001
            log.warning("Could not send STOP")
        if last is not None:
            on_height(last)


def _distance(a: float, b: float) -> float:
    return round(abs(a - b), 3)  # no float noise at the tolerance
