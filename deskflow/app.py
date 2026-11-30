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
from .desk import DeskController, MoveResult
from .popup import SwitchPopup
from .scheduler import (SIT, STAND, duration_for, next_switch, other, state_for_height, user_is_away,
                        within_working_hours)
from .settings_window import SettingsWindow
from .tips import TipPicker

log = logging.getLogger("deskflow")
TICK_MS = 15_000
PROBE_MS = 3 * 60_000  # how often to look for the desk while it's not nearby
RETRY_AFTER_FAIL = timedelta(minutes=2)
SNOOZE = timedelta(minutes=5)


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
        self.snooze_until: datetime | None = None
        self.paused_until: datetime | None = None
        self.blocked_reason: str | None = None  # set after a failed move; needs the user to resume
        self.reachable = True
        self.away_since: datetime | None = None
        self.pending_check = False   # waiting for a height read before prompting
        self.prompt_open = False
        self.target: str | None = None
        self._first_scan = False
        self.tips = TipPicker()
        self.current_tip = None
        self.retry_after: datetime | None = None  # back-off after a failed connection

        # Away from the desk (e.g. laptop at the office): quiet, cheap presence checks,
        # optional movement reminders on the same rhythm.
        self.desk_nearby = True
        self._returning = False
        self.prompt_kind = "desk"  # "desk" = desk switch, "move" = movement break without a desk
        self.office_last = datetime.now()
        self.office_snooze: datetime | None = None
        self.probe_timer = QTimer(self)
        self.probe_timer.setInterval(PROBE_MS)

        self.desk = DeskController(self.s.desk_address)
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
        self.desk.height_read.connect(self.settings_win.on_height)
        self.desk.connection_changed.connect(self.settings_win.on_connection)
        self.desk.scan_finished.connect(self.settings_win.on_scan)
        self.settings_win.request_scan.connect(self.desk.scan)
        self.settings_win.request_height.connect(self.desk.read_height)
        self.settings_win.saved.connect(self._on_settings_saved)
        self.settings_win.request_move.connect(self._test_move)
        self.popup.go.connect(self._on_go)
        self.popup.snooze.connect(self._on_snooze)
        self.popup.dismiss.connect(self._on_dismiss)

        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)

    # ----- startup -----
    def start(self):
        if not self.s.first_run_done:
            autostart.set_enabled(self.s.start_with_windows)
            self.s.first_run_done = True
            self.s.save()
        self._refresh_ui()
        self.tray.show()
        if IS_MAC and not self.s.desk_address:
            self._open_settings()  # menu bar icons are easy to miss; heights need setting anyway
        if self.s.desk_address:
            self.desk.read_height()
        else:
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
        if not self.desk_nearby and self.s.desk_address:
            badge = "away"
            if self.paused_until:
                status = f"Desk not nearby · paused until {self.paused_until:%H:%M}"
            elif self.s.away_reminders:
                status = f"Desk not nearby · move break at {self._office_due():%H:%M}"
            else:
                status = "Desk not nearby"
        elif self.blocked_reason:
            badge, status = "error", "Stopped: needs your attention"
        elif not self.s.desk_address:
            badge, status = "error", "No desk selected"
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
        self.switch_action.setVisible(self.desk_nearby)
        paused = bool(self.paused_until or self.blocked_reason)
        self.resume_action.setVisible(paused)
        self.pause_hour_action.setVisible(not paused)
        self.pause_day_action.setVisible(not paused)

    # ----- scheduling -----
    @property
    def last_change(self) -> datetime:
        return self._last_change

    @last_change.setter
    def last_change(self, value: datetime):
        self._last_change = value
        save_runtime_state(self.state, value.isoformat(timespec="seconds"))
        log.info("Now %s since %s; next switch due %s", self.state, f"{value:%H:%M:%S}",
                 f"{self._due():%H:%M}")

    def _tick(self):
        try:
            self._tick_inner()
        except Exception:  # noqa: BLE001 - never let the timer die silently
            log.exception("Scheduler tick failed")

    def _tick_inner(self):
        now = datetime.now()
        if (self.desk.busy or self.prompt_open or self.pending_check or self.blocked_reason
                or self._initial_read or not self.s.desk_address):
            return
        if self.paused_until:
            if now < self.paused_until:
                return
            self.paused_until = None
            self.last_change = now
        if not within_working_hours(now, self.s):
            if now - self.last_change > timedelta(minutes=10):  # keep the timer fresh, without log spam
                self.snooze_until = None
                self.last_change = now
            self.office_last, self.office_snooze = now, None
            self._refresh_ui()
            return
        presence = self._presence(now)
        if presence == "away":
            return
        if not self.desk_nearby:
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
        period = duration_for(self.state if self.desk_nearby else SIT, self.s)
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
            tip = self.tips.pick(STAND) if self.s.show_tips else None
            self.popup.ask_move(tip)
        self._refresh_ui()

    def _on_not_nearby(self):
        quiet = self._returning  # it just reappeared and vanished again: don't notify twice
        self._returning = False
        self.pending_check = False
        self._initial_read = False
        if not self.desk_nearby:
            return
        self.desk_nearby = False
        self.office_last, self.office_snooze = datetime.now(), None
        self.probe_timer.start()
        log.info("Desk not nearby; away-from-desk mode, checking every %d min", PROBE_MS // 60_000)
        if not quiet:
            extra = " Meanwhile, you'll get a short movement break now and then." if self.s.away_reminders else ""
            self.tray.showMessage("Deskflow",
                                  "Desk not nearby. Deskflow will reconnect automatically when you're back." + extra,
                                  QSystemTrayIcon.MessageIcon.Information, 8000)
        self._refresh_ui()

    def _on_probe(self, found: bool):
        if found and not self.desk_nearby:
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
        if self.desk.busy or self.prompt_open:  # a move is in progress; its result decides the state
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

    def _on_scan(self, found: list):
        if not self._first_scan:
            return
        self._first_scan = False
        if len(found) >= 1:
            self.s.desk_name, self.s.desk_address = found[0]
            self.s.save()
            self.desk.address = self.s.desk_address
            self.tray.showMessage("Deskflow", f"Connected to {self.s.desk_name}.",
                                  QSystemTrayIcon.MessageIcon.Information, 5000)
            self.desk.read_height()
        else:
            self.tray.showMessage("Deskflow", "No desk found. Open Settings to search again.",
                                  QSystemTrayIcon.MessageIcon.Warning, 8000)
        self._refresh_ui()

    # ----- prompting & moving -----
    def _pick_tip(self, target: str):
        self.current_tip = self.tips.pick(target) if self.s.show_tips else None
        return self.current_tip

    def _prompt(self, target: str):
        self.target = target
        self.prompt_open = True
        minutes = int((datetime.now() - self.last_change).total_seconds() // 60)
        self.popup.ask(target, self.s.mode == "auto", self.s.countdown_seconds, minutes,
                       tip=self._pick_tip(target))

    def _on_go(self):
        if self.prompt_kind == "move":  # movement break done
            self.prompt_kind, self.prompt_open = "desk", False
            self.office_last, self.office_snooze = datetime.now(), None
            self.popup.show_message("Nice one", f"Next move break at {self._office_due():%H:%M}", 4000)
            self._refresh_ui()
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
        if self.desk.busy or self.prompt_open:
            return
        self.current_tip = None
        self.popup.clear_tip()
        self._start_move(target, height)

    def _on_move_finished(self, result: MoveResult):
        self.prompt_open = False
        self.snooze_until = None
        target = self.target or other(self.state)
        self.target = None
        tip, self.current_tip = self.current_tip, None
        if result.not_nearby:  # the desk vanished (e.g. laptop taken away): not a stuck desk
            self.popup.hide()
            self._refresh_ui()
            return
        if result.ok:
            self.state = target
            self.last_change = datetime.now()
            self.popup.show_message("You're standing now" if target == STAND else "You're sitting now",
                                    f"Next switch at {self._due():%H:%M}",
                                    15000 if tip else 4000, keep_tip=bool(tip))
        else:
            if result.height_mm is not None:
                self.state = state_for_height(result.height_mm, self.s)
            self.last_change = datetime.now()
            if self.reachable:
                self.blocked_reason = result.message
                self.popup.show_message("Desk stopped", result.message +
                                        " Automatic switching is paused. Use Resume in the tray menu.", 20_000)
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
            self.office_last, self.office_snooze = datetime.now(), None
        else:
            self.snooze_until = None
            self.last_change = datetime.now()
        self._refresh_ui()

    def _switch_now(self):
        if self.desk.busy or not self.desk_nearby:
            return
        target = other(self.state)
        height = self.s.stand_height_mm if target == STAND else self.s.sit_height_mm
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
        self.blocked_reason = None
        self.snooze_until = None
        self.last_change = datetime.now()
        self.desk.read_height()
        self._refresh_ui()

    # ----- settings -----
    def _on_settings_saved(self, s: Settings):
        autostart_changed = s.start_with_windows != self.s.start_with_windows
        self.s = s
        s.save()
        self.desk.address = s.desk_address
        if autostart_changed:
            autostart.set_enabled(s.start_with_windows)
        self.desk.read_height()
        self._refresh_ui()

    def _quit(self):
        self.timer.stop()
        self.tray.hide()
        self.desk.shutdown()
        self.app.quit()


def main():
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
