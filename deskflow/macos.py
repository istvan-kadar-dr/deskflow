"""macOS-only glue (AppKit / Quartz through pyobjc). Import only on macOS."""
from __future__ import annotations

import logging

import objc
import Quartz
from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory, NSWindowCollectionBehaviorCanJoinAllSpaces,
                    NSWindowCollectionBehaviorFullScreenAuxiliary)
from Foundation import NSActivityUserInitiatedAllowingIdleSystemSleep, NSProcessInfo

log = logging.getLogger(__name__)
_ANY_INPUT = 0xFFFFFFFF  # kCGAnyInputEventType
_activity = None


def idle_seconds() -> float:
    return Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateHIDSystemState, _ANY_INPUT)


def is_session_locked() -> bool:
    d = Quartz.CGSessionCopyCurrentDictionary()
    if d is None:  # no GUI session
        return True
    # OnConsole is False while another user is switched in.
    return bool(d.get("CGSSessionScreenIsLocked", False)) or not d.get("kCGSSessionOnConsoleKey", True)


def setup_app() -> None:
    """Menu bar app without a Dock icon, exempt from App Nap (which would delay timers)."""
    global _activity
    NSApplication.sharedApplication().setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    _activity = NSProcessInfo.processInfo().beginActivityWithOptions_reason_(
        NSActivityUserInitiatedAllowingIdleSystemSleep, "Desk switching schedule")


def activate() -> None:
    NSApplication.sharedApplication().activateIgnoringOtherApps_(True)


def show_on_all_spaces(widget) -> None:
    """Keep the countdown visible on every Space and over full-screen apps."""
    window = objc.objc_object(c_void_p=int(widget.winId())).window()
    window.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces
                                  | NSWindowCollectionBehaviorFullScreenAuxiliary)
