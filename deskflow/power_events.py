"""Know right away when the computer locks, sleeps or turns its screen off.

The regular presence check runs every 15 s, which is too slow for closing a
laptop lid: the computer would fall asleep still connected to the desk, and the
desk would stay invisible to every other device until it's unplugged.
"""
from __future__ import annotations

import ctypes
import logging
import sys

from PySide6.QtCore import QObject, Signal

log = logging.getLogger(__name__)


class PowerEvents(QObject):
    going_away = Signal(str)  # reason: "lock", "sleep", "display off"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._impl = None
        try:
            if sys.platform == "win32":
                self._impl = _WindowsListener(self.going_away.emit)
            elif sys.platform == "darwin":
                from . import macos
                self._impl = macos.watch_power_events(self.going_away.emit)
        except Exception:  # noqa: BLE001  (the 15 s presence check still works without it)
            log.exception("Could not watch for sleep and lock events")


if sys.platform == "win32":
    from ctypes import wintypes

    from PySide6.QtWidgets import QWidget

    WM_POWERBROADCAST = 0x0218
    WM_WTSSESSION_CHANGE = 0x02B1
    PBT_APMSUSPEND = 0x0004
    PBT_POWERSETTINGCHANGE = 0x8013
    WTS_SESSION_LOCK = 0x7
    NOTIFY_FOR_THIS_SESSION = 0

    class _GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                    ("Data4", ctypes.c_ubyte * 8)]

    # GUID_CONSOLE_DISPLAY_STATE {6FE69556-704A-47A0-8F24-C28D936FDA47}: 0 = off, 1 = on, 2 = dimmed
    GUID_CONSOLE_DISPLAY_STATE = _GUID(0x6FE69556, 0x704A, 0x47A0,
                                       (ctypes.c_ubyte * 8)(0x8F, 0x24, 0xC2, 0x8D, 0x93, 0x6F, 0xDA, 0x47))

    class _POWERBROADCAST_SETTING(ctypes.Structure):
        _fields_ = [("PowerSetting", _GUID), ("DataLength", wintypes.DWORD), ("Data", wintypes.DWORD)]

    class _WindowsListener(QWidget):
        """A hidden top-level window: Windows sends power and session messages to windows only."""

        def __init__(self, callback):
            super().__init__()
            self._callback = callback
            hwnd = wintypes.HWND(int(self.winId()))  # creates the native window; it's never shown
            if not ctypes.windll.wtsapi32.WTSRegisterSessionNotification(hwnd, NOTIFY_FOR_THIS_SESSION):
                log.warning("Could not register for lock notifications")
            register = ctypes.windll.user32.RegisterPowerSettingNotification
            register.restype = ctypes.c_void_p
            if not register(hwnd, ctypes.byref(GUID_CONSOLE_DISPLAY_STATE), 0):
                log.warning("Could not register for display notifications")

        def nativeEvent(self, event_type, message):
            try:
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == WM_WTSSESSION_CHANGE and msg.wParam == WTS_SESSION_LOCK:
                    self._callback("lock")
                elif msg.message == WM_POWERBROADCAST:
                    if msg.wParam == PBT_APMSUSPEND:
                        self._callback("sleep")
                    elif msg.wParam == PBT_POWERSETTINGCHANGE and msg.lParam:
                        setting = _POWERBROADCAST_SETTING.from_address(msg.lParam)
                        if (bytes(setting.PowerSetting) == bytes(GUID_CONSOLE_DISPLAY_STATE)
                                and setting.Data == 0):
                            self._callback("display off")
            except Exception:  # noqa: BLE001  (never break the message loop)
                log.exception("Power event handling failed")
            return False, 0
