"""Persistent settings stored as JSON in the user's application data folder."""
from __future__ import annotations

import json
import logging
import os
import sys
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .desks import DEFAULT_DRIVER_ID

APP_NAME = "Deskflow"
IS_MAC = sys.platform == "darwin"
if IS_MAC:
    APP_DIR = Path.home() / "Library" / "Application Support" / APP_NAME
else:
    APP_DIR = Path(os.environ.get("APPDATA", Path.home())) / APP_NAME
CONFIG_PATH = APP_DIR / "config.json"
STATE_PATH = APP_DIR / "state.json"
LOG_PATH = APP_DIR / "deskflow.log"

log = logging.getLogger(__name__)


@dataclass
class Settings:
    # Desk
    desk_address: str = ""
    desk_name: str = ""
    desk_driver: str = DEFAULT_DRIVER_ID
    sit_height_mm: int = 780
    stand_height_mm: int = 1100

    # Schedule
    sit_minutes: int = 60
    stand_minutes: int = 60
    align: str = "none"  # "none" | "half_hour" | "hour"
    mode: str = "auto"  # "auto" | "reminder"
    countdown_seconds: int = 10
    show_tips: bool = True

    # Behaviour
    skip_when_away: bool = True
    away_reminders: bool = True  # movement breaks while the desk isn't nearby
    away_idle_minutes: int = 5
    working_hours_enabled: bool = False
    working_start: str = "09:00"
    working_end: str = "17:00"
    working_weekdays_only: bool = True

    # General
    start_with_windows: bool = True  # on macOS: open at login
    first_run_done: bool = False

    extra: dict = field(default_factory=dict)

    @classmethod
    def load(cls) -> "Settings":
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return cls()
        except Exception:
            log.exception("Could not read config, using defaults")
            return cls()
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    def save(self) -> None:
        _write_json(CONFIG_PATH, asdict(self))


def _write_json(path: Path, data: dict) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(path)


def load_runtime_state() -> dict:
    """Last known desk position and when it changed, so restarts keep the rhythm."""
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def save_runtime_state(state: str, last_change_iso: str, released: bool, office_last_iso: str | None = None) -> None:
    data = {"state": state, "last_change": last_change_iso, "released": released}
    if office_last_iso:
        data["office_last"] = office_last_iso  # last movement break away from the desk
    try:
        _write_json(STATE_PATH, data)
    except Exception:  # noqa: BLE001
        log.exception("Could not save runtime state")
