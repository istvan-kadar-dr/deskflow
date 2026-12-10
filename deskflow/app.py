"""Deskflow tray application."""
from __future__ import annotations

import logging
import sys
from datetime import datetime, timedelta

from PySide6.QtCore import QLockFile, QObject, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon
from qfluentwidgets import Action, FluentIcon, SystemTrayMenu, Theme, setFontFamilies, setTheme, setThemeColor

from . import autostart, icons
from .config import APP_DIR, IS_MAC, LOG_PATH, Settings, load_runtime_state, save_runtime_state
from .power_events import PowerEvents
from .desk import CONNECTED, CONNECTING, NOT_VISIBLE, PROBLEM, DeskController
from .popup import SwitchPopup
from .safe_move import MoveResult
from .scheduler import (SIT, STAND, duration_for, effective_align, idle_seconds, is_session_locked, next_switch,
                        other, state_for_height, user_is_away, within_working_hours)
from .settings_window import SettingsWindow
from .tips import TipPicker

log = logging.getLogger("deskflow")
TICK_MS = 15_000
PROBE_MS = 3 * 60_000  # how often to look for the desk while it's not nearby
RETRY_AFTER_FAIL = timedelta(minutes=2)
SNOOZE = timedelta(minutes=5)
PROMPT_EXPIRY = timedelta(minutes=10)  # unanswered reminders close themselves after this


class DeskflowApp(QObject):
    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.s = Settings.load()

        # Restore position and timer from the last run, so restarts keep the rhythm.
        # Confirmed (or corrected) by the first height read in _on_height.
        saved = load_runtime_state()
        self.state = saved.get("state") if saved.get("state") in (SIT, STAND) else SIT
        try:
            self._last_change = datetime.fromisoformat(saved["last_change"])
        except (KeyError, ValueError, TypeError):
            self._last_change = datetime.now()
        self._initial_read = True
        # Set when the user disconnects here: another computer may control the desk, this one leaves it alone.
        self.released = bool(saved.get("released"))
        self._link_detail = ""
        self._user_connect = False  # the user asked to connect and wants to hear if it fails
        self._let_go = False  # disconnected because the user left
        # When the computer locked, slept or turned its screen off. Until the user touches it again,
        # it stays off the desk, also through a wake-up without anyone there.
        self._away_event_at: datetime | None = None
        self.snooze_until: datetime | None = None
        self.paused_until: datetime | None = None
        self.blocked_reason: str | None = None  # set after a failed move; needs the user to resume
        self.blocked_at: datetime | None = None
        self.reachable = True
        self.away_since: datetime | None = None
        self.pending_check = False   # waiting for a height read before prompting
        self.prompt_open = False
        self.target: str | None = None
        self._first_scan = False
        self._first_run = False  # set in start()
        self.tips = TipPicker()
        self.current_tip = None
        self.retry_after: datetime | None = None  # back-off after a failed connection

        # Away from the desk (e.g. laptop at the office): quiet, cheap presence checks,
        # optional movement reminders on the same rhythm.
        self.desk_nearby = True
        self._returning = False
        self.prompt_kind = "desk"  # "desk" = desk switch, "move" = movement break without a desk
        try:  # restored so a restart doesn't push the next movement break back
            self._office_last = datetime.fromisoformat(saved["office_last"])
        except (KeyError, ValueError, TypeError):
            self._office_last = datetime.now()
        self._prompt_opened_at: datetime | None = None  # unanswered reminders close themselves
        self._slot: datetime | None = None  # the scheduled time of the open reminder, to keep the clock rhythm
        self.office_snooze: datetime | None = None
        self.probe_timer = QTimer(self)
        self.probe_timer.setInterval(PROBE_MS)

        self.desk = DeskController(self.s.desk_address, self.s.desk_driver)
        self.popup = SwitchPopup()
        self.settings_win = SettingsWindow(self.s)

        self.tray = QSystemTrayIcon(self)
        # macOS shows the menu natively, which needs a plain QMenu.
        self.menu = QMenu() if IS_MAC else SystemTrayMenu(parent=None)
        self._build_menu()
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_tray_activated)

        # signals
        self.desk.height_read.connect(self._on_height)
        self.desk.move_finished.connect(self._on_move_finished)
        self.desk.move_progress.connect(self.popup.set_move_progress)
        self.desk.connection_changed.connect(self._on_connection)
        self.desk.not_nearby.connect(self._on_not_nearby)
        self.desk.probe_finished.connect(self._on_probe)
        self.probe_timer.timeout.connect(self.desk.probe)
        self.desk.scan_finished.connect(self._on_scan)
        self.desk.scan_failed.connect(self._on_scan_failed)
        self.desk.link_changed.connect(self._on_link)
        self.desk.scan_failed.connect(self.settings_win.on_scan_failed)
        self.settings_win.request_connect.connect(self._connect_here)
        self.settings_win.request_disconnect.connect(self._disconnect_here)
        self.desk.height_read.connect(self.settings_win.on_height)
        self.desk.connection_changed.connect(self.settings_win.on_connection)
        self.desk.scan_finished.connect(self.settings_win.on_scan)
        self.settings_win.request_scan.connect(self.desk.scan)
        self.settings_win.request_height.connect(self._read_height)
        self.settings_win.saved.connect(self._on_settings_saved)
        self.settings_win.request_move.connect(self._test_move)
        self.popup.go.connect(self._on_go)
        self.popup.snooze.connect(self._on_snooze)
        self.popup.dismiss.connect(self._on_dismiss)

        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)

        self.power = PowerEvents(self)
        self.power.going_away.connect(self._on_going_away)

    # ----- startup -----
    def start(self):
        first_run = self._first_run = not self.s.first_run_done
        if first_run:
            autostart.set_enabled(self.s.start_with_windows)
            self.s.first_run_done = True
            self.s.save()
        else:
            # The app may have been moved since; on Windows this also moves older setups to the logon task.
            autostart.set_enabled(self.s.start_with_windows)
        self._refresh_ui()
        self.tray.show()
        if IS_MAC and first_run:
            self._open_settings()  # menu bar icons are easy to miss
        if self.s.desk_address:
            self.desk.hold = not self.released
            self._read_height()
        else:
            # No standing desk (yet): movement breaks right away; look for a desk once, in the background.
            self._initial_read = False
            self._first_scan = True
            self.desk.scan()
        self.timer.start()

    # ----- menu -----
    def _build_menu(self):
        m = self.menu
        self.status_action = Action(FluentIcon.INFO, "")
        self.status_action.setEnabled(False)
        m.addAction(self.status_action)
        m.addSeparator()
        self.switch_action = Action(FluentIcon.UP, "Switch now", triggered=self._switch_now)
        self.pause_hour_action = Action(FluentIcon.PAUSE, "Pause for 1 hour", triggered=lambda: self._pause(timedelta(hours=1)))
        self.pause_day_action = Action(FluentIcon.QUIET_HOURS, "Pause until tomorrow", triggered=self._pause_until_tomorrow)
        self.resume_action = Action(FluentIcon.PLAY, "Resume", triggered=self._resume)
        m.addActions([self.switch_action, self.pause_hour_action, self.pause_day_action, self.resume_action])
        m.addSeparator()
        self.connect_action = Action(FluentIcon.LINK, "Connect", triggered=self._toggle_link)
        m.addAction(self.connect_action)
        # Kept as attributes: QMenu doesn't own its actions, so they would be garbage collected.
        self.settings_action = Action(FluentIcon.SETTING, "Settings", triggered=self._open_settings)
        self.quit_action = Action(FluentIcon.POWER_BUTTON, "Quit", triggered=self._quit)
        m.addActions([self.settings_action, self.quit_action])
        for action in m.actions():
            # Otherwise macOS moves "Settings" and "Quit" to the application menu, which a menu bar app doesn't show.
            action.setMenuRole(QAction.MenuRole.NoRole)

    def _on_tray_activated(self, reason):
        if IS_MAC:  # a click opens the menu there
            return
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._open_settings()

    def _open_settings(self):
        self.settings_win.show()
        if IS_MAC:
            from . import macos
            macos.activate()
        self.settings_win.raise_()
        self.settings_win.activateWindow()

    # ----- ui state -----
    def _due(self) -> datetime:
        if self.snooze_until:
            return self.snooze_until
        return next_switch(self.last_change, self.state, self.s)

    def _office_due(self) -> datetime:
        if self.office_snooze:
            return self.office_snooze
        return next_switch(self.office_last, SIT, self.s)

    def _refresh_ui(self):
        pos = "Standing" if self.state == STAND else "Sitting"
        if not self.s.desk_address:
            # No standing desk: movement breaks are the whole app, so this is the normal look, not an error.
            badge = "paused" if self.paused_until else None
            if self.paused_until:
                status = f"Paused until {self.paused_until:%H:%M}"
            elif self.s.away_reminders:
                status = f"Next move break at {self._office_due():%H:%M}"
            else:
                status = "Move breaks are off (Settings)"
        elif self.released:
            badge, status = "away", "Disconnected on this computer"
        elif not self.desk_nearby:
            badge = "away"
            if self.paused_until:
                status = f"Desk not nearby · paused until {self.paused_until:%H:%M}"
            elif self.s.away_reminders:
                status = f"Desk not nearby · move break at {self._office_due():%H:%M}"
            else:
                status = "Desk not nearby"
        elif self.blocked_reason:
            when = f" at {self.blocked_at:%H:%M}" if self.blocked_at else ""
            badge, status = "error", f"Paused: desk stopped{when} · Resume in menu"
        elif not self.reachable:
            badge, status = "error", f"{pos} · desk not reachable"
        elif self.paused_until:
            badge, status = "paused", f"{pos} · paused until {self.paused_until:%H:%M}"
        else:
            nxt = "standing" if other(self.state) == STAND else "sitting"
            badge, status = None, f"{pos} · {nxt} at {self._due():%H:%M}"
        self.tray.setIcon(icons.tray_icon(self.state, badge))
        self.tray.setToolTip(f"Deskflow\n{status}")
        self.status_action.setText(status)
        self.switch_action.setText("Stand up now" if self.state == SIT else "Sit down now")
        self.switch_action.setIcon(FluentIcon.UP if self.state == SIT else FluentIcon.DOWN)
        self.switch_action.setVisible(self.desk_nearby and bool(self.s.desk_address) and not self.released)
        self.connect_action.setVisible(bool(self.s.desk_address))
        self._refresh_link()
        paused = bool(self.paused_until or self.blocked_reason)
        self.resume_action.setVisible(paused)
        self.pause_hour_action.setVisible(not paused and not self.released)
        self.pause_day_action.setVisible(not paused and not self.released)
        self.resume_action.setVisible(paused and not self.released)

    # ----- connection: whoever holds it controls the desk -----
    def _refresh_link(self):
        link = self.desk.link
        if not self.s.desk_address:
            title, detail = "No desk selected", "Click Find desk, then Save."
        elif link == CONNECTED:
            title, detail = "Connected: this computer controls the desk", ""
        elif link == CONNECTING:
            title, detail = "Connecting", ""
        elif self.released:
            title, detail = "Disconnected", "Deskflow leaves the desk alone here, so another computer can use it."
        elif link in (NOT_VISIBLE, PROBLEM):
            title, detail = ("Desk not visible" if link == NOT_VISIBLE else "Can't connect"), self._link_detail
        else:
            title, detail = "Not connected", self._link_detail or "Connects by itself while you're at this computer."
        self.settings_win.set_link(link, title, detail, wanted=bool(self.s.desk_address) and not self.released)
        self.connect_action.setText("Disconnect from desk" if link == CONNECTED else
                                    "Connecting…" if link == CONNECTING else "Connect to desk")
        self.connect_action.setEnabled(link != CONNECTING and bool(self.s.desk_address))

    def _on_link(self, state: str, detail: str):
        self._link_detail = detail
        if self._user_connect and state in (CONNECTED, NOT_VISIBLE, PROBLEM):
            self._user_connect = False
            if state != CONNECTED:
                self.tray.showMessage("Deskflow", detail, QSystemTrayIcon.MessageIcon.Warning, 8000)
        self._refresh_ui()

    def _toggle_link(self):
        if self.desk.link == CONNECTED:
            self._disconnect_here()
        else:
            self._connect_here()

    def _set_released(self, value: bool):
        self.released = value
        self._save_state()

    def _save_state(self):
        save_runtime_state(self.state, self._last_change.isoformat(timespec="seconds"), self.released,
                           self._office_last.isoformat(timespec="seconds"))

    @property
    def office_last(self) -> datetime:
        return self._office_last

    @office_last.setter
    def office_last(self, value: datetime):
        self._office_last = value
        self._save_state()

    def _connect_here(self):
        if not self.s.desk_address:
            return
        if self.released:
            log.info("Connect chosen on this computer")
            self._set_released(False)
            self._returning = self.desk_nearby  # start a fresh cycle from the desk's real position
        self._initial_read = False
        self._user_connect = True
        self.desk.hold = True
        self.retry_after = None
        self.desk.read_height()
        self._refresh_ui()

    def _disconnect_here(self):
        log.info("Disconnect chosen on this computer")
        self._set_released(True)
        self._initial_read = self.pending_check = self._returning = False
        self.desk_nearby, self.reachable = True, True
        self.snooze_until = self.retry_after = self.office_snooze = None
        self.probe_timer.stop()
        if not self.popup.moving:  # a running move finishes (with its STOP) before the release
            self.popup.cancel()
            self.prompt_open = False
        self.prompt_kind = "desk"
        self.desk.release()
        self._refresh_ui()

    def _read_height(self):
        if not self.released:
            self.desk.read_height()
        self._refresh_ui()

    # ----- scheduling -----
    @property
    def last_change(self) -> datetime:
        return self._last_change

    @last_change.setter
    def last_change(self, value: datetime):
        self._last_change = value
        self._save_state()
        log.info("Now %s since %s; next switch due %s", self.state, f"{value:%H:%M:%S}",
                 f"{self._due():%H:%M}")

    def _tick(self):
        try:
            self._tick_inner()
        except Exception:  # noqa: BLE001 - never let the timer die silently
            log.exception("Scheduler tick failed")

    def _expire_unanswered_prompt(self, now: datetime):
        """A reminder nobody answers must not block the schedule: close it after a while, as skipped.

        Only time at the computer counts: a reminder waits through a walk or lunch, so Done can be
        clicked on return, and closes itself only if it's ignored for a while after that.
        """
        if not self.prompt_open or self.popup.moving:
            return
        if self.prompt_kind == "desk" and self.s.mode == "auto":
            return  # a countdown always ends by itself
        try:
            away = user_is_away(self.s)
        except Exception:  # noqa: BLE001
            away = False
        if away:
            self._prompt_opened_at = None
            return
        if self._prompt_opened_at is None:  # just back: the clock starts now
            self._prompt_opened_at = now
            return
        if now - self._prompt_opened_at < PROMPT_EXPIRY:
            return
        log.info("Reminder unanswered for %d min; closing it as skipped", PROMPT_EXPIRY.total_seconds() // 60)
        self.popup.hide()
        self._on_dismiss()

    def _tick_inner(self):
        now = datetime.now()
        self._expire_unanswered_prompt(now)
        if self.released:
            return
        if self._hold_while_present():
            return
        no_desk = not self.s.desk_address  # movement breaks only
        if self.desk.busy or self.prompt_open or self.pending_check or self.blocked_reason or self._initial_read:
            return
        if self.paused_until:
            if now < self.paused_until:
                return
            self.paused_until = None
            if no_desk:
                self.office_last = now
            else:
                self.last_change = now
        if not within_working_hours(now, self.s):
            if now - self.last_change > timedelta(minutes=10):  # keep the timer fresh, without log spam
                self.snooze_until = None
                self.last_change = now
            if now - self.office_last > timedelta(minutes=10):  # same, for movement breaks
                self.office_last = now
            self.office_snooze = None
            self._refresh_ui()
            return
        presence = self._presence(now)
        if presence == "away":
            return
        if no_desk or not self.desk_nearby:
            self._office_tick(now, presence)
            return
        if presence == "back_after_break" and now >= self._due():
            # A long absence was a break in itself: start a fresh cycle instead of
            # switching right away. After a short one, an overdue switch still happens.
            self.snooze_until = None
            self.last_change = now
            self._refresh_ui()
            return
        if self.retry_after and now < self.retry_after:
            return
        if now >= self._due():
            # Read the real height first, in case the desk was moved by hand.
            log.info("Switch due (%s); checking desk height", f"{self._due():%H:%M}")
            self.pending_check = True
            self.desk.read_height()
        self._refresh_ui()

    def _on_going_away(self, reason: str):
        """The computer locks, sleeps or turns its screen off: let go of the desk now, not at the next tick.

        Otherwise a closed laptop lid keeps the desk connected through sleep, and the desk stays
        invisible to every other device until it's unplugged.
        """
        if self.prompt_open and not self.popup.moving:
            if self.prompt_kind == "desk" and self.s.mode == "auto":
                log.info("Computer %s: snoozing the switch", reason)
                self.popup.hide()
                self._on_snooze()  # don't let a countdown move the desk while nobody is there
            else:
                # Walking away is often the break itself: keep the reminder so Done can be clicked on return.
                log.info("Computer %s: keeping the reminder open for when you're back", reason)
                self._prompt_opened_at = None  # the auto-close clock restarts when you're back
        if self.released or not self.s.desk_address:
            return
        log.info("Computer %s: letting go of the desk right away", reason)
        self._let_go = True
        self._away_event_at = datetime.now()
        self.desk.release_now()
        self._refresh_ui()

    def _used_since_away_event(self) -> bool:
        """True once there was keyboard or mouse input after the lock / sleep / screen-off."""
        if self._away_event_at is None:
            return True
        try:
            if is_session_locked():
                return False
            since = (datetime.now() - self._away_event_at).total_seconds()
            if idle_seconds() >= since - 1:  # no input since then, e.g. a wake-up without anyone there
                return False
        except Exception:  # noqa: BLE001
            log.exception("Presence check failed")
        log.info("Back at this computer")
        self._away_event_at = None
        return True

    def _hold_while_present(self) -> bool:
        """Keep the desk connected while the user is here; let go when they leave. True if it just acted."""
        if self.desk.busy or self.prompt_open or self.pending_check or not self.s.desk_address:
            return False
        if not self._used_since_away_event():
            return False
        if user_is_away(self.s):
            if not self._let_go:
                self._let_go = True
                log.info("User away; letting go of the desk")
                self.desk.release()
            return False
        self.desk.hold = True
        if self._let_go:
            self._let_go = False
            if not self.desk_nearby:
                self.desk.probe()  # back at this computer: look right away
        if (self.desk_nearby and self.desk.link not in (CONNECTED, CONNECTING) and not self._initial_read
                and not (self.retry_after and datetime.now() < self.retry_after)):
            self.desk.read_height()
            return True
        return False

    def _presence(self, now: datetime) -> str:
        """'away', 'back_after_break' (absent at least one sitting period), or 'present'."""
        if user_is_away(self.s):
            if self.away_since is None:
                self.away_since = now
                log.info("User away; holding switches")
            return "away"
        if self.away_since is None:
            return "present"
        away_for = now - self.away_since
        self.away_since = None
        log.info("User back after %d min", away_for.total_seconds() // 60)
        period = duration_for(self.state if self.desk_nearby and self.s.desk_address else SIT, self.s)
        return "back_after_break" if away_for >= period else "present"

    # ----- away from the desk -----
    def _office_tick(self, now: datetime, presence: str):
        """Movement breaks while the desk isn't nearby (e.g. at the office)."""
        if not self.s.away_reminders:
            return
        if presence == "back_after_break":
            self.office_last, self.office_snooze = now, None
            self._refresh_ui()
            return
        if now >= self._office_due():
            log.info("Movement break due (desk not nearby)")
            self.prompt_kind = "move"
            self.prompt_open = True
            self._prompt_opened_at = now
            self._slot = next_switch(self.office_last, SIT, self.s)  # the regular time, also when snoozed
            # Always a concrete stand-up task: without a desk to move, the task is the reminder.
            sat = int((now - self.office_last).total_seconds() // 60)
            self.popup.ask_move(self.tips.pick_away(), sat)
        self._refresh_ui()

    def _on_not_nearby(self):
        quiet = self._returning  # it just reappeared and vanished again: don't notify twice
        self._returning = False
        self.pending_check = False
        self._initial_read = False
        if not self.desk_nearby or self.released:
            return
        self.desk_nearby = False
        now = datetime.now()
        # Keep a recent timer (e.g. after a restart at the office); otherwise start counting now.
        recent = (self.office_last.date() == now.date()
                  and now - self.office_last <= duration_for(SIT, self.s) + timedelta(hours=2))
        if not recent:
            self.office_last = now
        else:
            self._save_state()  # so the next restart keeps it too
        self.office_snooze = None
        self.probe_timer.start()
        log.info("Desk not nearby; away-from-desk mode, checking every %d min", PROBE_MS // 60_000)
        if not quiet:
            extra = " Meanwhile, you'll get a short movement break now and then." if self.s.away_reminders else ""
            self.tray.showMessage("Deskflow",
                                  "Desk not visible: out of range, or another device is connected to it. "
                                  "Deskflow will reconnect by itself." + extra,
                                  QSystemTrayIcon.MessageIcon.Information, 8000)
        self._refresh_ui()

    def _on_probe(self, found: bool):
        if found and not self.desk_nearby and not self.released and not self._let_go:
            self._desk_seen()
            self.desk.read_height()

    def _desk_seen(self):
        if self.desk_nearby:
            return
        self.desk_nearby = True
        self._returning = True
        self.probe_timer.stop()
        if self.prompt_kind == "move" and self.prompt_open:
            self.popup.hide()
            self.prompt_open = False
        self.prompt_kind = "desk"
        log.info("Desk is back")
        self.tray.showMessage("Deskflow", f"Welcome back. {self.s.desk_name or 'Your desk'} is connected.",
                              QSystemTrayIcon.MessageIcon.Information, 5000)
        self._refresh_ui()

    def _on_height(self, mm: float):
        if self.released or self.desk.busy or self.prompt_open:  # a move is in progress; its result decides the state
            return
        actual = state_for_height(mm, self.s)
        if self._returning:
            self._returning = False
            log.info("Back at the desk (%s); starting a fresh cycle", actual)
            self.state = actual
            self.snooze_until = None
            self.last_change = datetime.now()
            self._refresh_ui()
            return
        if self._initial_read:
            self._initial_read = False
            # Only a real break (overnight, or hours with the PC off) resets the timer;
            # otherwise an overdue switch is still made.
            now = datetime.now()
            stale = (now.date() != self.last_change.date()
                     or now - self.last_change > duration_for(self.state, self.s) + timedelta(hours=2))
            if actual != self.state or stale:
                log.info("Startup: desk is %s (%.0f mm), starting a fresh cycle", actual, mm)
                self.state = actual
                self.last_change = datetime.now()
            else:
                log.info("Startup: desk is %s, keeping timer from %s", actual, f"{self.last_change:%H:%M:%S}")
            self._refresh_ui()
            return
        if self.pending_check:
            self.pending_check = False
            if actual != self.state:
                log.info("Desk was moved by hand to %s", actual)
                self.state = actual
                self.last_change = datetime.now()
                self.snooze_until = None
            else:
                self._prompt(other(self.state))
        elif actual != self.state:
            self.state = actual
            self.last_change = datetime.now()
        self._refresh_ui()

    def _on_connection(self, ok: bool, message: str):
        if self.released:
            return
        was = self.reachable
        self.reachable = ok
        if ok:
            self.retry_after = None
            self._desk_seen()
        else:
            self.pending_check = False
            self._initial_read = False  # carry on with the restored state; retried when a switch is due
            self.retry_after = datetime.now() + RETRY_AFTER_FAIL  # don't hammer Bluetooth
            if was:
                self.tray.showMessage("Deskflow", message, QSystemTrayIcon.MessageIcon.Warning, 6000)
        self._refresh_ui()

    def _on_scan_failed(self, message: str):
        if self._first_scan:
            self._first_scan = False
            if self._first_run:  # without a desk, Bluetooth problems don't matter at every start
                self.tray.showMessage("Deskflow", message, QSystemTrayIcon.MessageIcon.Warning, 8000)

    def _on_scan(self, found: list):
        if not self._first_scan:
            return
        self._first_scan = False
        if len(found) >= 1:
            d = found[0]
            self.s.desk_name, self.s.desk_address, self.s.desk_driver = d.name, d.address, d.driver_id
            self.s.save()
            self.desk.set_desk(self.s.desk_address, self.s.desk_driver)
            self.tray.showMessage("Deskflow", f"Connected to {self.s.desk_name}.",
                                  QSystemTrayIcon.MessageIcon.Information, 5000)
            self.desk.read_height()
        elif self._first_run:  # said once; after that, no desk is simply how this computer is used
            self.tray.showMessage(
                "Deskflow",
                "No standing desk found, so Deskflow will remind you to get up and move. "
                "Got one? Open Settings and click Find desk.",
                QSystemTrayIcon.MessageIcon.Information, 10000)
        self._refresh_ui()

    # ----- prompting & moving -----
    def _pick_tip(self, target: str):
        self.current_tip = self.tips.pick(target) if self.s.show_tips else None
        return self.current_tip

    def _rhythm_anchor(self, state: str) -> datetime:
        """Where the next period counts from, after a reminder is answered.

        With clock alignment, from the slot the reminder was for: a break at 14:30 done at 14:41
        is followed by 15:00, not 15:30. Unless that leaves less than half a period; then from now.
        Without alignment, from now.
        """
        now = datetime.now()
        slot, self._slot = self._slot, None
        if slot is None or slot > now or effective_align(self.s) == "none":
            return now
        if next_switch(slot, state, self.s) - now < duration_for(state, self.s) / 2:
            return now
        return slot

    def _prompt(self, target: str):
        self.target = target
        self.prompt_open = True
        self._prompt_opened_at = datetime.now()
        self._slot = next_switch(self.last_change, self.state, self.s)  # the regular time, also when snoozed
        minutes = int((datetime.now() - self.last_change).total_seconds() // 60)
        self.popup.ask(target, self.s.mode == "auto", self.s.countdown_seconds, minutes,
                       tip=self._pick_tip(target))

    def _on_go(self):
        if self.prompt_kind == "move":  # movement break done
            self.prompt_kind, self.prompt_open = "desk", False
            self.office_last, self.office_snooze = self._rhythm_anchor(SIT), None
            # Same box and size, task kept: only the texts change, the status line takes the buttons' place.
            self.popup.show_message("Nice one", "Back to work.", 6000, keep_tip=True,
                                    footer=f"Next break at {self._office_due():%H:%M}")
            self._refresh_ui()
            return
        if self.released:
            return
        target = self.target or other(self.state)
        height = self.s.stand_height_mm if target == STAND else self.s.sit_height_mm
        self._start_move(target, height)

    def _start_move(self, target: str, height: int, tip=None):
        self.target = target
        self.prompt_open = True
        self.popup.show_moving(target, tip)
        log.info("Moving to %s (%s mm)", target, height)
        self.desk.move_to(height)

    def _test_move(self, target: str, height: int):
        """Move requested from the settings window (uses the not-yet-saved heights)."""
        if self.desk.busy or self.prompt_open or self.released:
            return
        self._slot = None
        self.current_tip = None
        self.popup.clear_tip()
        self._start_move(target, height)

    def _on_move_finished(self, result: MoveResult):
        self.prompt_open = False
        self.snooze_until = None
        target = self.target or other(self.state)
        self.target = None
        tip, self.current_tip = self.current_tip, None
        if self.released:  # disconnected during the move
            if result.height_mm is not None:
                self.state = state_for_height(result.height_mm, self.s)
            self.popup.cancel()
            self._refresh_ui()
            return
        if result.not_nearby:  # the desk vanished (e.g. laptop taken away): not a stuck desk
            self.popup.hide()
            self._refresh_ui()
            return
        if result.ok:
            self.state = target
            self.last_change = self._rhythm_anchor(target)
            self.popup.show_message("You're standing now" if target == STAND else "You're sitting now",
                                    "The desk is in position.", 15000 if tip else 4000, keep_tip=bool(tip),
                                    footer=f"Next switch at {self._due():%H:%M}")
        else:
            if result.height_mm is not None:
                self.state = state_for_height(result.height_mm, self.s)
            self._slot = None
            self.last_change = datetime.now()
            if self.reachable:
                self.blocked_reason = result.message
                self.blocked_at = datetime.now()
                log.info("Automatic switching paused until Resume")
                self.popup.show_message("Desk stopped", result.message, 20_000, keep_tip=bool(tip),
                                        footer="Switching is paused. Use Resume in the menu.",
                                        footer_icon=FluentIcon.PAUSE)
                # The popup goes away; this stays in the notification centre.
                self.tray.showMessage("Deskflow: desk stopped",
                                      "Automatic switching is paused. Check that nothing is in the way, "
                                      "then choose Resume in the menu.",
                                      QSystemTrayIcon.MessageIcon.Warning, 10000)
            else:
                self.popup.hide()
        self._refresh_ui()

    def _on_snooze(self):
        self.prompt_open = False
        if self.prompt_kind == "move":
            self.prompt_kind = "desk"
            self.office_snooze = datetime.now() + SNOOZE
        else:
            self.snooze_until = datetime.now() + SNOOZE
        self._refresh_ui()

    def _on_dismiss(self):
        self.prompt_open = False
        if self.prompt_kind == "move":
            self.prompt_kind = "desk"
            self.office_last, self.office_snooze = self._rhythm_anchor(SIT), None
        else:
            self.snooze_until = None
            self.last_change = self._rhythm_anchor(self.state)
        self._refresh_ui()

    def _switch_now(self):
        if self.desk.busy or self.popup.moving and self.prompt_open or not self.desk_nearby or self.released:
            return
        target = other(self.state)
        height = self.s.stand_height_mm if target == STAND else self.s.sit_height_mm
        self._slot = None  # by hand: the next period counts from now
        self._start_move(target, height, tip=self._pick_tip(target))

    # ----- pause / resume -----
    def _pause(self, delta: timedelta):
        self.paused_until = datetime.now() + delta
        self._refresh_ui()

    def _pause_until_tomorrow(self):
        tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        self.paused_until = tomorrow
        self._refresh_ui()

    def _resume(self):
        self.paused_until = None
        self.blocked_reason = self.blocked_at = None
        self.snooze_until = None
        self.last_change = datetime.now()
        self._read_height()

    # ----- settings -----
    def _on_settings_saved(self, s: Settings):
        autostart_changed = s.start_with_windows != self.s.start_with_windows
        self.s = s
        s.save()
        self.desk.set_desk(s.desk_address, s.desk_driver)
        if autostart_changed:
            autostart.set_enabled(s.start_with_windows)
        self._read_height()
        self._refresh_ui()

    def _quit(self):
        self.timer.stop()
        self.tray.hide()
        self.desk.shutdown()
        self.app.quit()


def self_test() -> int:
    """Load everything and build the windows, without Bluetooth, settings or a tray icon. For release builds."""
    from .tips import TIPS
    app = QApplication(sys.argv)
    if IS_MAC:
        from . import macos
        macos.idle_seconds()
    elif sys.platform == "win32":
        # Bleak loads its Windows Bluetooth backend only on first use; make sure a build includes it.
        from bleak.backends.winrt import client as _client, scanner as _scanner  # noqa: F401
        from .power_events import PowerEvents
        PowerEvents()
    assert all(t.icon_path.is_file() for t in TIPS)
    assert not icons.tray_icon(SIT, "error").isNull()
    SettingsWindow(Settings())
    SwitchPopup()
    app.processEvents()
    print("Self-test OK")
    return 0


def main():
    if "--self-test" in sys.argv:
        return self_test()
    APP_DIR.mkdir(parents=True, exist_ok=True)
    # Own taskbar identity on Windows, so Windows shows Deskflow's icon instead of python's.
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Deskflow.Deskflow")
        except Exception:  # noqa: BLE001
            pass
    logging.basicConfig(filename=LOG_PATH, level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from . import __version__
    log.info("Deskflow %s starting", __version__)  # shows in the log whether a start at login happened
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("Deskflow")
    app.setWindowIcon(icons.app_icon())

    lock = QLockFile(str(APP_DIR / "deskflow.lock"))
    if not lock.tryLock(100):
        return 0  # already running

    if IS_MAC:
        from . import macos
        macos.setup_app()
        setFontFamilies([app.font().family()])
    setTheme(Theme.AUTO)
    setThemeColor("#1D9E75")
    deskflow = DeskflowApp(app)
    deskflow.start()
    return app.exec()
