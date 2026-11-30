"""Settings window."""
from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QTime, Qt, Signal
from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
from qfluentwidgets import (BodyLabel, CaptionLabel, CheckBox, ComboBox, FluentIcon, InfoBar, LineEdit,
                            PrimaryPushButton, PushButton, SimpleCardWidget, SmoothScrollArea, StrongBodyLabel,
                            SubtitleLabel, SwitchButton, TimePicker, TransparentToolButton, isDarkTheme)

from . import icons
from .config import IS_MAC, Settings
from .desk import CONNECTED, CONNECTING, NOT_VISIBLE, PAIRING_HINT, PROBLEM
from .desks import DEFAULT_DRIVER_ID, DRIVERS, DeskError, FoundDesk, driver_by_id
from .scheduler import ALIGN_STEP_MIN, align_fits

INTERVALS = [("Every 30 min", 30), ("Every 60 min", 60), ("Custom", None)]
ALIGNS = [("Off", "none"), ("Full and half hours", "half_hour"), ("Full hours", "hour")]
MODES = [("Move automatically", "auto"), ("Remind me only", "reminder")]
ALIGN_HINT = "Switch only on full or half hours"
OFFICE = [("Remind me to move", True), ("Stay quiet", False)]


class _Card(SimpleCardWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(18, 14, 18, 10)
        self._layout.setSpacing(0)
        head = StrongBodyLabel(title, self)
        self._layout.addWidget(head)
        self._layout.addSpacing(6)

    def row(self, title: str, desc: str, *widgets: QWidget) -> QWidget:
        w = QWidget(self)
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 8, 0, 8)
        text = QVBoxLayout()
        text.setSpacing(0)
        text.addWidget(BodyLabel(title, w))
        w.desc = None
        if desc:
            d = CaptionLabel(desc, w)
            d.setWordWrap(True)
            d.setTextColor("#6b6b6b", "#a8a8a8")
            text.addWidget(d)
            w.desc = d
        h.addLayout(text, 1)
        for x in widgets:
            h.addWidget(x, 0, Qt.AlignmentFlag.AlignVCenter)
        self._layout.addWidget(w)
        return w


class NumberBox(QWidget):
    """Integer input with -/+ buttons.

    Replaces qfluentwidgets.SpinBox, whose text is invisible on Qt 6.12
    (its stylesheet collapses the inner line edit to 1 px).
    """

    valueChanged = Signal(int)

    def __init__(self, lo: int, hi: int, suffix: str, step: int = 1, parent=None):
        super().__init__(parent)
        self.lo, self.hi, self.step = lo, hi, step
        self.edit = LineEdit(self)
        self.edit.setValidator(QIntValidator(0, 99999, self))
        self.edit.setFixedWidth(76)
        self.edit.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.edit.editingFinished.connect(lambda: self.setValue(self.value()))
        minus = TransparentToolButton(FluentIcon.REMOVE, self)
        plus = TransparentToolButton(FluentIcon.ADD, self)
        minus.clicked.connect(lambda: self.setValue(self.value() - self.step))
        plus.clicked.connect(lambda: self.setValue(self.value() + self.step))
        unit = CaptionLabel(suffix.strip(), self)
        unit.setFixedWidth(26)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(4)
        h.addWidget(minus)
        h.addWidget(self.edit)
        h.addWidget(unit)
        h.addWidget(plus)
        self._value = lo

    def value(self) -> int:
        try:
            return int(self.edit.text())
        except ValueError:
            return self._value

    def setValue(self, v: int):
        self._value = max(self.lo, min(self.hi, int(v)))
        self.edit.setText(str(self._value))
        self.valueChanged.emit(self._value)


def _spin(lo: int, hi: int, suffix: str, step: int = 1) -> NumberBox:
    return NumberBox(lo, hi, suffix, step)


class SettingsWindow(QWidget):
    saved = Signal(object)  # Settings
    request_scan = Signal()
    request_height = Signal()
    request_connect = Signal()
    request_disconnect = Signal()
    request_move = Signal(str, int)  # target state, height mm

    def __init__(self, settings: Settings):
        super().__init__()
        self.setWindowTitle("Deskflow settings")
        self.setWindowIcon(icons.app_icon())
        self.resize(640, 760)
        self._settings = settings
        self._found: list[FoundDesk] = []
        self._current_height: float | None = None
        self._link_action = "connect"

        scroll = SmoothScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{border:none;background:transparent}")
        body = QWidget()
        body.setStyleSheet("background:transparent")
        scroll.setWidget(body)
        col = QVBoxLayout(body)
        col.setContentsMargins(24, 20, 24, 20)
        col.setSpacing(14)

        header = QHBoxLayout()
        logo = BodyLabel()
        logo.setPixmap(icons.app_icon().pixmap(32, 32))
        header.addWidget(logo)
        header.addSpacing(8)
        header.addWidget(SubtitleLabel("Deskflow"))
        header.addStretch(1)
        col.addLayout(header)

        # --- Desk ---
        desk = _Card("Desk")
        self.desk_combo = ComboBox()
        self.desk_combo.setMinimumWidth(170)
        self.scan_btn = PushButton("Find desk")
        desk.row("Connected desk", "Your desk's Bluetooth controller", self.desk_combo, self.scan_btn)
        self.link_dot = BodyLabel()
        self.link_btn = PushButton("Connect")
        self.link_btn.setMinimumWidth(110)
        self.link_row = desk.row("This computer", "Not connected", self.link_dot, self.link_btn)
        self.height_label = BodyLabel("–")
        self.refresh_btn = PushButton("Read")
        desk.row("Current height", "Move the desk with its panel, then pick Use current below",
                 self.height_label, self.refresh_btn)
        lo, hi = DRIVERS[0].min_height_mm, DRIVERS[0].max_height_mm
        self.sit_spin = _spin(lo, hi, " mm", 5)
        self.sit_use = PushButton("Use current")
        desk.row("Sitting height", "", self.sit_spin, self.sit_use)
        self.stand_spin = _spin(lo, hi, " mm", 5)
        self.stand_use = PushButton("Use current")
        desk.row("Standing height", "", self.stand_spin, self.stand_use)
        self.test_sit_btn = PushButton("Sit")
        self.test_sit_btn.setIcon(FluentIcon.DOWN)
        self.test_stand_btn = PushButton("Stand")
        self.test_stand_btn.setIcon(FluentIcon.UP)
        desk.row("Test positions", "Uses the heights above, even before you save",
                 self.test_sit_btn, self.test_stand_btn)
        col.addWidget(desk)

        # --- Schedule ---
        sched = _Card("Schedule")
        self.interval_combo = ComboBox()
        self.interval_combo.addItems([t for t, _ in INTERVALS])
        self.interval_combo.setMinimumWidth(190)
        sched.row("Switch position", "", self.interval_combo)
        self.sit_min = _spin(5, 480, " min", 5)
        self.stand_min = _spin(5, 480, " min", 5)
        self.sit_min_row = sched.row("Sitting time", "", self.sit_min)
        self.stand_min_row = sched.row("Standing time", "", self.stand_min)
        self.align_combo = ComboBox()
        self.align_combo.addItems([t for t, _ in ALIGNS])
        self.align_combo.setMinimumWidth(190)
        self.align_row = sched.row("Align to the clock", ALIGN_HINT, self.align_combo)
        self.mode_combo = ComboBox()
        self.mode_combo.addItems([t for t, _ in MODES])
        self.mode_combo.setMinimumWidth(190)
        sched.row("When it's time", "Move after a countdown, or just remind you", self.mode_combo)
        self.countdown_spin = _spin(5, 60, " s")
        self.countdown_row = sched.row("Countdown", "Time to cancel before the desk moves", self.countdown_spin)
        self.tips_switch = SwitchButton()
        sched.row("Healthy tips", "A friendly nudge with each switch: water, stretches, eye breaks",
                  self.tips_switch)
        col.addWidget(sched)

        # --- Behaviour ---
        beh = _Card("Behaviour")
        self.away_switch = SwitchButton()
        beh.row("Skip when I'm away", f"Don't move the desk while your {'Mac' if IS_MAC else 'PC'} is locked or idle", self.away_switch)
        self.away_min = _spin(1, 60, " min")
        self.away_row = beh.row("Away after", "Time without keyboard or mouse input", self.away_min)
        self.office_combo = ComboBox()
        self.office_combo.addItems([t for t, _ in OFFICE])
        self.office_combo.setMinimumWidth(190)
        beh.row("When the desk isn't nearby", "For example when your laptop is at the office",
                self.office_combo)
        self.work_switch = SwitchButton()
        beh.row("Working hours only", "Switch only within set hours", self.work_switch)
        self.work_start = TimePicker()
        self.work_end = TimePicker()
        self.work_time_row = beh.row("Hours", "", self.work_start, CaptionLabel("–"), self.work_end)
        self.weekdays = CheckBox("Weekdays only")
        self.weekdays_row = beh.row("Days", "", self.weekdays)
        col.addWidget(beh)

        # --- General ---
        gen = _Card("General")
        self.autostart_switch = SwitchButton()
        gen.row("Open at login" if IS_MAC else "Start with Windows", "", self.autostart_switch)
        col.addWidget(gen)

        about = CaptionLabel("For " + ", ".join(d.label for d in DRIVERS) + ".\n"
                             "Unofficial app, not affiliated with any desk maker.")
        about.setTextColor("#6b6b6b", "#a8a8a8")
        col.addWidget(about)
        col.addStretch(1)

        self.save_btn = PrimaryPushButton("Save")
        self.cancel_btn = PushButton("Close")
        footer = QHBoxLayout()
        footer.setContentsMargins(24, 10, 24, 16)
        footer.addStretch(1)
        footer.addWidget(self.cancel_btn)
        footer.addWidget(self.save_btn)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll, 1)
        root.addLayout(footer)

        # wiring
        self.interval_combo.currentIndexChanged.connect(self._sync_visibility)
        self.sit_min.valueChanged.connect(self._sync_align)
        self.stand_min.valueChanged.connect(self._sync_align)
        self.align_combo.currentIndexChanged.connect(self._on_align_chosen)
        self.mode_combo.currentIndexChanged.connect(self._sync_visibility)
        self.away_switch.checkedChanged.connect(self._sync_visibility)
        self.work_switch.checkedChanged.connect(self._sync_visibility)
        self.desk_combo.currentIndexChanged.connect(self._sync_range)
        self.scan_btn.clicked.connect(self._scan)
        self.refresh_btn.clicked.connect(self.request_height.emit)
        self.link_btn.clicked.connect(self._toggle_link)
        self.sit_use.clicked.connect(lambda: self._use_current(self.sit_spin))
        self.stand_use.clicked.connect(lambda: self._use_current(self.stand_spin))
        self.test_sit_btn.clicked.connect(lambda: self.request_move.emit("sit", self.sit_spin.value()))
        self.test_stand_btn.clicked.connect(lambda: self.request_move.emit("stand", self.stand_spin.value()))
        self.save_btn.clicked.connect(self._save)
        self.cancel_btn.clicked.connect(self.close)

        self._apply_theme()
        self.load(settings)

    # ----- data -----
    def load(self, s: Settings):
        self._align_guard = self._loading = True
        try:
            self._load(s)
        finally:
            self._align_guard = self._loading = False
        self._align_prev = self.align_combo.currentIndex()
        self._sync_visibility()

    def _load(self, s: Settings):
        self._settings = s
        self.desk_combo.clear()
        if s.desk_address:
            self._found = [FoundDesk(s.desk_name or s.desk_address, s.desk_address, s.desk_driver)]
            self.desk_combo.addItem(self._found[0].name)
        else:
            self._found = []
            self.desk_combo.addItem("No desk selected")
        self._sync_range()
        self.sit_spin.setValue(s.sit_height_mm)
        self.stand_spin.setValue(s.stand_height_mm)
        if s.sit_minutes == s.stand_minutes and s.sit_minutes in (30, 60):
            self.interval_combo.setCurrentIndex(0 if s.sit_minutes == 30 else 1)
        else:
            self.interval_combo.setCurrentIndex(2)
        self.sit_min.setValue(s.sit_minutes)
        self.stand_min.setValue(s.stand_minutes)
        self.align_combo.setCurrentIndex([v for _, v in ALIGNS].index(s.align) if s.align in [v for _, v in ALIGNS] else 0)
        self.mode_combo.setCurrentIndex(0 if s.mode == "auto" else 1)
        self.countdown_spin.setValue(s.countdown_seconds)
        self.tips_switch.setChecked(s.show_tips)
        self.away_switch.setChecked(s.skip_when_away)
        self.away_min.setValue(s.away_idle_minutes)
        self.office_combo.setCurrentIndex(0 if s.away_reminders else 1)
        self.work_switch.setChecked(s.working_hours_enabled)
        self.work_start.setTime(QTime.fromString(s.working_start, "HH:mm"))
        self.work_end.setTime(QTime.fromString(s.working_end, "HH:mm"))
        self.weekdays.setChecked(s.working_weekdays_only)
        self.autostart_switch.setChecked(s.start_with_windows)
        self._sync_visibility()

    def _collect(self) -> Settings:
        interval = INTERVALS[self.interval_combo.currentIndex()][1]
        idx = self.desk_combo.currentIndex()
        desk = self._found[idx] if 0 <= idx < len(self._found) else FoundDesk("", "", DEFAULT_DRIVER_ID)
        return replace(
            self._settings,
            desk_name=desk.name, desk_address=desk.address, desk_driver=desk.driver_id,
            sit_height_mm=self.sit_spin.value(), stand_height_mm=self.stand_spin.value(),
            sit_minutes=interval or self.sit_min.value(),
            stand_minutes=interval or self.stand_min.value(),
            align=ALIGNS[self.align_combo.currentIndex()][1],
            mode=MODES[self.mode_combo.currentIndex()][1],
            countdown_seconds=self.countdown_spin.value(),
            show_tips=self.tips_switch.isChecked(),
            skip_when_away=self.away_switch.isChecked(),
            away_idle_minutes=self.away_min.value(),
            away_reminders=OFFICE[self.office_combo.currentIndex()][1],
            working_hours_enabled=self.work_switch.isChecked(),
            working_start=self.work_start.time.toString("HH:mm"),
            working_end=self.work_end.time.toString("HH:mm"),
            working_weekdays_only=self.weekdays.isChecked(),
            start_with_windows=self.autostart_switch.isChecked(),
        )

    def _save(self):
        s = self._collect()
        if s.stand_height_mm - s.sit_height_mm < 100:
            InfoBar.error("Check the heights", "Standing height must be at least 100 mm above sitting height.",
                          parent=self, duration=5000)
            return
        self._settings = s
        self.saved.emit(s)
        InfoBar.success("Settings saved", "", parent=self, duration=2000)

    # ----- desk callbacks (called by the app) -----
    def on_height(self, mm: float):
        self._current_height = mm
        self.height_label.setText(f"{mm:.0f} mm")

    def on_connection(self, ok: bool, message: str):
        if not ok:
            self.height_label.setText("–")

    def set_link(self, state: str, title: str, detail: str, wanted: bool):
        """wanted: this computer should control the desk (so the button offers Disconnect)."""
        color = {CONNECTED: "#1D9E75", CONNECTING: "#EF9F27", NOT_VISIBLE: "#EF9F27",
                 PROBLEM: "#E24B4A"}.get(state, "#888780")
        self.link_dot.setPixmap(icons.status_dot(color))
        self.link_row.desc.setText(f"{title}. {detail}" if detail else title)
        self._link_action = "disconnect" if state == CONNECTED else "connect"
        self.link_btn.setText("Connecting…" if state == CONNECTING else
                              "Disconnect" if state == CONNECTED else "Connect")
        self.link_btn.setEnabled(state != CONNECTING)
        for b in (self.refresh_btn, self.sit_use, self.stand_use, self.test_sit_btn, self.test_stand_btn):
            b.setEnabled(wanted)
        if state != CONNECTED:
            self.height_label.setText("–")
            self._current_height = None

    def _toggle_link(self):
        (self.request_disconnect if self._link_action == "disconnect" else self.request_connect).emit()

    def on_scan_failed(self, message: str):
        self.scan_btn.setEnabled(True)
        self.scan_btn.setText("Find desk")
        InfoBar.error("Can't search", message, parent=self, duration=10_000)

    def on_scan(self, found: list):
        self.scan_btn.setEnabled(True)
        self.scan_btn.setText("Find desk")
        self.desk_combo.clear()
        self._found = list(found)
        if found:
            self.desk_combo.addItems([d.name for d in found])
            self.desk_combo.setCurrentIndex(0)
            self._sync_range()
        else:
            self.desk_combo.addItem("No desk found")
            InfoBar.warning("No desk found", PAIRING_HINT, parent=self, duration=10_000)

    # ----- ui helpers -----
    def _scan(self):
        self.scan_btn.setEnabled(False)
        self.scan_btn.setText("Searching…")
        self.request_scan.emit()

    def _sync_range(self, *_):
        """Limit the heights to what the chosen desk can reach."""
        idx = self.desk_combo.currentIndex()
        try:
            driver = driver_by_id(self._found[idx].driver_id if 0 <= idx < len(self._found) else DEFAULT_DRIVER_ID)
        except DeskError:
            return
        for spin in (self.sit_spin, self.stand_spin):
            spin.lo, spin.hi = driver.min_height_mm, driver.max_height_mm
            spin.setValue(spin.value())

    def _use_current(self, spin: NumberBox):
        if self._current_height is None:
            self.request_height.emit()
            return
        spin.setValue(int(round(self._current_height / 5) * 5))

    def _minutes(self) -> tuple[int, int]:
        interval = INTERVALS[self.interval_combo.currentIndex()][1]
        if interval:
            return interval, interval
        return self.sit_min.value(), self.stand_min.value()

    def _sync_align(self, *_):
        """Grey out clock alignment when it can't fit the chosen times, and drop a choice that no longer fits."""
        if getattr(self, "_loading", False):
            return
        sit, stand = self._minutes()
        any_fits = any(align_fits(a, sit, stand) for _, a in ALIGNS[1:])
        current = ALIGNS[self.align_combo.currentIndex()][1]
        if not align_fits(current, sit, stand):
            # Fall back to half hours if that still fits (e.g. 90/60 min), else off.
            fallback = 1 if current == "hour" and align_fits("half_hour", sit, stand) else 0
            self._set_align_silently(fallback)
        self.align_combo.setEnabled(any_fits)
        self.align_row.desc.setText(ALIGN_HINT if any_fits else
                                    "Needs times in multiples of 30 min, so it's off for these times")

    def _on_align_chosen(self, index: int):
        if getattr(self, "_align_guard", False):
            return
        align = ALIGNS[index][1]
        sit, stand = self._minutes()
        if align_fits(align, sit, stand):
            self._align_prev = index
        else:
            step = ALIGN_STEP_MIN[align]
            prev = getattr(self, "_align_prev", 0)
            self._set_align_silently(prev if align_fits(ALIGNS[prev][1], sit, stand) else 0)
            InfoBar.warning("Doesn't fit your times",
                            f"{ALIGNS[index][0]} needs sitting and standing times in multiples of {step} min.",
                            parent=self, duration=4000)

    def _set_align_silently(self, index: int):
        self._align_guard = True
        self.align_combo.setCurrentIndex(index)
        self._align_guard = False
        self._align_prev = index

    def _sync_visibility(self, *_):
        custom = INTERVALS[self.interval_combo.currentIndex()][1] is None
        self.sit_min_row.setVisible(custom)
        self.stand_min_row.setVisible(custom)
        self.countdown_row.setVisible(MODES[self.mode_combo.currentIndex()][1] == "auto")
        self.away_row.setVisible(self.away_switch.isChecked())
        work = self.work_switch.isChecked()
        self.work_time_row.setVisible(work)
        self.weekdays_row.setVisible(work)
        self._sync_align()

    def _apply_theme(self):
        self.setStyleSheet("SettingsWindow{background:%s}" % ("#202020" if isDarkTheme() else "#f3f3f3"))

    def showEvent(self, e):
        self._apply_theme()
        self.load(self._settings)
        if self._settings.desk_address:
            self.request_height.emit()
        super().showEvent(e)
