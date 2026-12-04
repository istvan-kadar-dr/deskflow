"""Start at login: a logon task on Windows, a LaunchAgent on macOS (no admin rights needed)."""
from __future__ import annotations

import logging
import os
import plistlib
import subprocess
import sys
import tempfile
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
    except (OSError, subprocess.SubprocessError):
        log.exception("Could not update autostart")


# ----- Windows -----
# A logon task in Task Scheduler. The Run registry key was the first choice, but some
# (managed) Windows installations skip it silently at logon, so Deskflow never started.
TASK_NAME = "Deskflow"


def launch_parts() -> tuple[str, str, str]:
    """Program, arguments and working folder that start Deskflow without a console window."""
    if getattr(sys, "frozen", False):  # PyInstaller exe
        exe = Path(sys.executable)
        return str(exe), "", str(exe.parent)
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    script = Path(__file__).resolve().parent.parent / "run_deskflow.pyw"
    return str(pythonw), f'"{script}"', str(script.parent)


def launch_command() -> str:
    exe, args, _ = launch_parts()
    return f'"{exe}" {args}'.strip()


def _task_xml() -> str:
    from xml.sax.saxutils import escape
    exe, args, workdir = launch_parts()
    user = escape(f"{os.environ.get('USERDOMAIN', '')}\\{os.environ.get('USERNAME', '')}".lstrip("\\"))
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>Starts Deskflow when you sign in.</Description></RegistrationInfo>
  <Triggers>
    <LogonTrigger><Enabled>true</Enabled><UserId>{user}</UserId><Delay>PT10S</Delay></LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author"><UserId>{user}</UserId><LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel></Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>false</StartWhenAvailable>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>{escape(exe)}</Command><Arguments>{escape(args)}</Arguments>
      <WorkingDirectory>{escape(workdir)}</WorkingDirectory></Exec>
  </Actions>
</Task>
"""


def _schtasks(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["schtasks", *args], capture_output=True, text=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _set_task(enabled: bool) -> bool:
    """Create or remove the logon task. True if Task Scheduler did what was asked."""
    if not enabled:
        _schtasks("/Delete", "/TN", TASK_NAME, "/F")  # fails harmlessly when there's none
        return True
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "deskflow-task.xml"
        path.write_text(_task_xml(), encoding="utf-16")
        result = _schtasks("/Create", "/TN", TASK_NAME, "/XML", str(path), "/F")
    if result.returncode != 0:
        log.warning("Could not create the logon task: %s", (result.stderr or result.stdout).strip())
        return False
    return True


def _set_run_key(enabled: bool) -> None:
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, launch_command())
        else:
            try:
                winreg.DeleteValue(k, VALUE_NAME)
            except FileNotFoundError:
                pass


def _set_enabled_windows(enabled: bool) -> None:
    if not enabled:
        _set_task(False)
        _set_run_key(False)
        return
    if _set_task(True):
        _set_run_key(False)  # one way to start is enough; two would race
        log.info("Start with Windows: logon task set")
    else:
        _set_run_key(True)  # fallback
        log.info("Start with Windows: Run registry key set (fallback)")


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
