"""Bottom-right countdown / reminder popup."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget
from qfluentwidgets import BodyLabel, CaptionLabel, PrimaryPushButton, PushButton, StrongBodyLabel, isDarkTheme

from . import icons
from .scheduler import STAND

TEAL = QColor("#1D9E75")
RING = 56


class _Ring(QWidget):
    """Countdown ring with the remaining seconds, or a desk glyph."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(RING, RING)
        self.total = 10
        self.remaining: int | None = None
        self.state = STAND

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark = isDarkTheme()
        r = QRectF(3, 3, RING - 6, RING - 6)
        if self.remaining is None:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#085041") if dark else QColor("#E1F5EE"))
            p.drawEllipse(r)
            color = "#9FE1CB" if dark else "#0F6E56"
            p.drawPixmap(13, 13, icons.glyph(self.state, color, 30))
            return
        track = QPen(QColor(255, 255, 255, 40) if dark else QColor(0, 0, 0, 25), 4)
        p.setPen(track)
        p.drawEllipse(r)
        pen = QPen(TEAL, 4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        span = int(360 * 16 * self.remaining / max(self.total, 1))
        p.drawArc(r, 90 * 16, span)
        p.setPen(QColor("#ffffff") if dark else QColor("#1a1a1a"))
        f = p.font()
        f.setPixelSize(18)
        f.setWeight(f.Weight.DemiBold)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self.remaining))


class SwitchPopup(QWidget):
    go = Signal()       # user confirmed or countdown expired
    snooze = Signal()   # +5 min
    dismiss = Signal()  # cancel / not now

    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(360)

        self.ring = _Ring(self)
        self.title = StrongBodyLabel(self)
        self.subtitle = CaptionLabel(self)
        self.subtitle.setWordWrap(True)
        self.go_btn = PrimaryPushButton(self)
        self.snooze_btn = PushButton("+5 min", self)
        self.cancel_btn = PushButton(self)

        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(self.title)
        text.addWidget(self.subtitle)
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self.ring)
        top.addLayout(text, 1)
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        buttons.addWidget(self.go_btn, 1)
        buttons.addWidget(self.snooze_btn)
        buttons.addWidget(self.cancel_btn)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(14)
        root.addLayout(top)
        root.addLayout(buttons)

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._target = STAND
        self._auto = True

        self.go_btn.clicked.connect(self._on_go)
        self.snooze_btn.clicked.connect(lambda: self._finish(self.snooze))
        self.cancel_btn.clicked.connect(lambda: self._finish(self.dismiss))

    # ----- public -----
    def ask(self, target: str, auto: bool, seconds: int, sat_minutes: int | None = None):
        self._target, self._auto = target, auto
        standing = target == STAND
        self.title.setText("Time to stand up" if standing else "Time to sit down")
        self.ring.state = target
        self._set_buttons_visible(True)
        if auto:
            self.ring.total = self.ring.remaining = seconds
            self.go_btn.setText("Go now")
            self.cancel_btn.setText("Cancel")
            self._update_countdown_text()
            self._timer.start()
        else:
            self.ring.remaining = None
            self.go_btn.setText("Raise desk" if standing else "Lower desk")
            self.cancel_btn.setText("Not now")
            pos = "sitting" if standing else "standing"
            self.subtitle.setText(f"You've been {pos} for {sat_minutes} min." if sat_minutes
                                  else "Your desk is ready to switch.")
        self._show()

    def show_moving(self, target: str):
        self._timer.stop()
        self.ring.remaining = None
        self.ring.state = target
        self.title.setText("Moving to standing position…" if target == STAND else "Moving to sitting position…")
        self.subtitle.setText("Press the desk panel to stop it.")
        self._set_buttons_visible(False)
        self._show()

    def show_message(self, title: str, text: str, close_after_ms: int = 6000):
        self._timer.stop()
        self.ring.remaining = None
        self.title.setText(title)
        self.subtitle.setText(text)
        self._set_buttons_visible(False)
        self._show()
        if close_after_ms:
            QTimer.singleShot(close_after_ms, self.hide)

    # ----- internals -----
    def _update_countdown_text(self):
        pos = "standing" if self._target == STAND else "sitting"
        self.subtitle.setText(f"Desk moves to {pos} position in {self.ring.remaining} s")
        self.ring.update()

    def _tick(self):
        self.ring.remaining -= 1
        if self.ring.remaining <= 0:
            self._timer.stop()
            self.go.emit()
            return
        self._update_countdown_text()

    def _on_go(self):
        self._timer.stop()
        self.go.emit()

    def _finish(self, signal):
        self._timer.stop()
        self.hide()
        signal.emit()

    def _set_buttons_visible(self, visible: bool):
        for b in (self.go_btn, self.snooze_btn, self.cancel_btn):
            b.setVisible(visible)

    def _show(self):
        self.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 16, screen.bottom() - self.height() - 16)
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark = isDarkTheme()
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.fillPath(path, QColor("#2b2b2b") if dark else QColor("#ffffff"))
        p.setPen(QPen(QColor(255, 255, 255, 30) if dark else QColor(0, 0, 0, 30), 1))
        p.drawPath(path)
