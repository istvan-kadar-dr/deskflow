"""Pure scheduling logic and presence detection."""
from __future__ import annotations

import ctypes
import logging
import math
from datetime import datetime, time, timedelta

from .config import IS_MAC, Settings

log = logging.getLogger(__name__)

SIT = "sit"
STAND = "stand"


def other(state: str) -> str:
    return STAND if state == SIT else SIT


def state_for_height(height_mm: float, s: Settings) -> str:
    """Which preset the desk is closest to."""
    return STAND if abs(height_mm - s.stand_height_mm) < abs(height_mm - s.sit_height_mm) else SIT


def duration_for(state: str, s: Settings) -> timedelta:
    return timedelta(minutes=s.stand_minutes if state == STAND else s.sit_minutes)


def align_up(t: datetime, align: str) -> datetime:
    step = {"half_hour": 30, "hour": 60}.get(align)
    if not step:
        return t
    midnight = t.replace(hour=0, minute=0, second=0, microsecond=0)
    minutes = (t - midnight).total_seconds() / 60
    # Small tolerance so 14:30:00.4 counts as 14:30 instead of jumping to 15:00.
    slots = math.ceil((minutes - 0.05) / step)
    return midnight + timedelta(minutes=slots * step)


ALIGN_STEP_MIN = {"half_hour": 30, "hour": 60}


def align_fits(align: str, sit_minutes: int, stand_minutes: int) -> bool:
    """Alignment only makes sense if both periods are whole multiples of the slot.

    Otherwise e.g. 45/15 min with half-hour alignment silently becomes 60/30.
    """
    step = ALIGN_STEP_MIN.get(align)
    if not step:
        return True
    return sit_minutes % step == 0 and stand_minutes % step == 0


def effective_align(s: Settings) -> str:
    return s.align if align_fits(s.align, s.sit_minutes, s.stand_minutes) else "none"


def next_switch(last_change: datetime, state: str, s: Settings) -> datetime:
    """When the next switch is due.

    With clock alignment, a little slack is allowed: a switch that finishes at
    17:00:33 (or was snoozed to 17:05) must lead to 17:30, not jump to 18:00.
    """
    duration = duration_for(state, s)
    align = effective_align(s)
    if align == "none":
        return last_change + duration
    grace = min(timedelta(minutes=10), duration / 3)
    return align_up(last_change + duration - grace, align)


def _parse_hhmm(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def within_working_hours(now: datetime, s: Settings) -> bool:
    if not s.working_hours_enabled:
        return True
    if s.working_weekdays_only and now.weekday() >= 5:
        return False
    try:
        start, end = _parse_hhmm(s.working_start), _parse_hhmm(s.working_end)
    except ValueError:
        return True
    return start <= now.time() < end


# ----- presence detection -----
class _LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def idle_seconds() -> float:
    if IS_MAC:
        from . import macos
        return macos.idle_seconds()
    info = _LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    tick = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
    return ((tick - info.dwTime) & 0xFFFFFFFF) / 1000.0


def is_session_locked() -> bool:
    if IS_MAC:
        from . import macos
        return macos.is_session_locked()
    DESKTOP_SWITCHDESKTOP = 0x0100
    user32 = ctypes.windll.user32
    hdesk = user32.OpenInputDesktop(0, False, DESKTOP_SWITCHDESKTOP)
    if not hdesk:
        return True
    try:
        return not user32.SwitchDesktop(hdesk)
    finally:
        user32.CloseDesktop(hdesk)


def user_is_away(s: Settings) -> bool:
    if not s.skip_when_away:
        return False
    try:
        return is_session_locked() or idle_seconds() > s.away_idle_minutes * 60
    except Exception:  # noqa: BLE001
        log.exception("Presence check failed")
        return False
