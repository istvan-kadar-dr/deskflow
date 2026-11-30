"""Start at login: per-user Run registry key on Windows, LaunchAgent on macOS (no admin rights needed)."""
from __future__ import annotations

import logging
import plistlib
import sys
from pathlib import Path

if sys.platform == "win32":
    import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "Deskflow"
AGENT_LABEL = "io.github.istvan-kadar-dr.deskflow.login"
AGENT_PATH = Path.home() / "Library" / "LaunchAgents" / f"{AGENT_LABEL}.plist"
log = logging.getLogger(__name__)


def set_enabled(enabled: bool) -> None:
    try:
        if sys.platform == "darwin":
            _set_enabled_macos(enabled)
        elif sys.platform == "win32":
            _set_enabled_windows(enabled)
    except OSError:
        log.exception("Could not update autostart")


# ----- Windows -----
def launch_command() -> str:
    if getattr(sys, "frozen", False):  # PyInstaller exe
        return f'"{sys.executable}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    script = Path(__file__).resolve().parent.parent / "run_deskflow.pyw"
    return f'"{pythonw}" "{script}"'


def _set_enabled_windows(enabled: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, launch_command())
        else:
            try:
                winreg.DeleteValue(k, VALUE_NAME)
            except FileNotFoundError:
                pass


# ----- macOS -----
def _set_enabled_macos(enabled: bool) -> None:
    if not enabled:
        AGENT_PATH.unlink(missing_ok=True)
        return
    if not getattr(sys, "frozen", False):
        # Started by launchd, a bare Python has no Bluetooth permission and gets killed.
        log.info("Open at login needs Deskflow.app; not set when running from source")
        return
    bundle = Path(sys.executable).resolve().parents[2]  # Deskflow.app/Contents/MacOS/Deskflow
    if "/AppTranslocation/" in str(bundle) or str(bundle).startswith("/Volumes/"):
        # Opened from the disk image or a download: that path won't exist at the next login.
        log.info("Open at login needs Deskflow.app in the Applications folder; not set for now")
        return
    AGENT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AGENT_PATH.write_bytes(plistlib.dumps({
        "Label": AGENT_LABEL,
        "ProgramArguments": ["/usr/bin/open", "-g", str(bundle)],
        "RunAtLoad": True,
    }))
