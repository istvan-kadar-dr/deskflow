"""macOS-only glue (AppKit / Quartz through pyobjc). Import only on macOS."""
from __future__ import annotations

import logging

import objc
import Quartz
from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory, NSWindowCollectionBehaviorCanJoinAllSpaces,
                    NSWindowCollectionBehaviorFullScreenAuxiliary, NSWorkspace)
from Foundation import (NSActivityUserInitiatedAllowingIdleSystemSleep, NSDistributedNotificationCenter, NSObject,
                        NSProcessInfo)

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


class _PowerObserver(NSObject):
    """Receives sleep, screen sleep and screen lock notifications on the main thread."""

    def initWithCallback_(self, callback):
        self = objc.super(_PowerObserver, self).init()
        if self is not None:
            self._callback = callback
        return self

    def willSleep_(self, _note):
        self._callback("sleep")  # macOS waits for this to return before sleeping

    def screensDidSleep_(self, _note):
        self._callback("display off")

    def screenLocked_(self, _note):
        self._callback("lock")


def watch_power_events(callback):
    """Call callback(reason) when the Mac sleeps (also on closing the lid), its screen sleeps or locks.

    Returns the observer; keep a reference to it.
    """
    observer = _PowerObserver.alloc().initWithCallback_(callback)
    workspace = NSWorkspace.sharedWorkspace().notificationCenter()
    workspace.addObserver_selector_name_object_(observer, b"willSleep:", "NSWorkspaceWillSleepNotification", None)
    workspace.addObserver_selector_name_object_(observer, b"screensDidSleep:",
                                                "NSWorkspaceScreensDidSleepNotification", None)
    NSDistributedNotificationCenter.defaultCenter().addObserver_selector_name_object_(
        observer, b"screenLocked:", "com.apple.screenIsLocked", None)
    return observer


def show_on_all_spaces(widget) -> None:
    """Keep the countdown visible on every Space and over full-screen apps."""
    window = objc.objc_object(c_void_p=int(widget.winId())).window()
    window.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces
                                  | NSWindowCollectionBehaviorFullScreenAuxiliary)
