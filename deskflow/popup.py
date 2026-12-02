"""Countdown / reminder popup (bottom-right; top-right on macOS), with an optional healthy tip."""
from __future__ import annotations

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QElapsedTimer, QRectF, QSize, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget
from qfluentwidgets import (BodyLabel, CaptionLabel, FluentIcon, IconWidget, PrimaryPushButton, PushButton,
                            StrongBodyLabel, TransparentToolButton, isDarkTheme)

from . import icons
from .config import IS_MAC
from .scheduler import STAND
from .tips import Tip

TEAL = "#1D9E75"
RING = 56
TIP_ICON = 44
BAR_HEIGHT = 4


class _Ring(QWidget):
    """Countdown ring with the remaining seconds, or a desk glyph."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(RING, RING)
        self.total = 10
        self.remaining: int | None = None
        self.state = STAND
        self.color = QColor(TEAL)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark = isDarkTheme()
        r = QRectF(3, 3, RING - 6, RING - 6)
        if self.remaining is None:
            p.setPen(Qt.PenStyle.NoPen)
            fill = QColor(self.color)
            fill.setAlpha(70 if dark else 38)
            p.setBrush(fill)
            p.drawEllipse(r)
            glyph = self.color.lighter(140) if dark else self.color.darker(130)
            p.drawPixmap(13, 13, icons.glyph(self.state, glyph.name(), 30))
            return
        p.setPen(QPen(QColor(255, 255, 255, 40) if dark else QColor(0, 0, 0, 25), 4))
        p.drawEllipse(r)
        pen = QPen(self.color, 4)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(r, 90 * 16, int(360 * 16 * self.remaining / max(self.total, 1)))
        p.setPen(QColor("#ffffff") if dark else QColor("#1a1a1a"))
        f = p.font()
        f.setPixelSize(18)
        f.setWeight(f.Weight.DemiBold)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, str(self.remaining))


class _TipIcon(QWidget):
    """Emoji icon with a small pop-in bounce."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(TIP_ICON + 8, TIP_ICON + 8)
        self._pix = QPixmap()
        self._scale = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.4)
        self._anim.setEndValue(1.0)
        self._anim.setDuration(450)
        self._anim.setEasingCurve(QEasingCurve.Type.OutBack)
        self._anim.valueChanged.connect(self._on_value)

    def set_icon(self, path: str):
        self._pix = QPixmap(path)
        self.update()

    def pop(self):
        self._anim.stop()
        self._anim.start()

    def _on_value(self, v):
        self._scale = float(v)
        self.update()

    def paintEvent(self, _):
        if self._pix.isNull():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        size = TIP_ICON * self._scale
        x = (self.width() - size) / 2
        y = (self.height() - size) / 2
        p.drawPixmap(QRectF(x, y, size, size), self._pix, QRectF(self._pix.rect()))


class _TipStrip(QWidget):
    """Rounded, category-coloured band with the tip icon and text."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.icon = _TipIcon(self)
        self.text = BodyLabel(self)
        self.text.setWordWrap(True)
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 6, 12, 6)
        h.setSpacing(8)
        h.addWidget(self.icon, 0, Qt.AlignmentFlag.AlignVCenter)
        h.addWidget(self.text, 1)
        self._tip: Tip | None = None

    def set_tip(self, tip: Tip):
        self._tip = tip
        self.icon.set_icon(str(tip.icon_path))
        self.text.setText(tip.text)
        self._apply_colors()

    def _apply_colors(self):
        if not self._tip:
            return
        c = self._tip.cat
        self.text.setTextColor(QColor(c.text_light), QColor(c.text_dark))
        self.update()

    def paintEvent(self, _):
        if not self._tip:
            return
        c = self._tip.cat
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), 10, 10)
        p.fillPath(path, QColor(c.bg_dark if isDarkTheme() else c.bg_light))


class SwitchPopup(QWidget):
    go = Signal()       # user confirmed or countdown expired
    snooze = Signal()   # +5 min
    dismiss = Signal()  # cancel / not now

    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if IS_MAC:
            # macOS hides tool windows of inactive apps; the countdown must always be visible.
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
            # The native shadow keeps the outline of earlier contents on translucent windows.
            self.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint)
        self.setFixedWidth(380)

        self.ring = _Ring(self)
        self.title = StrongBodyLabel(self)
        self.subtitle = CaptionLabel(self)
        self.subtitle.setWordWrap(True)
        self.tip_strip = _TipStrip(self)
        self.tip_strip.hide()
        self.go_btn = PrimaryPushButton(self)
        self.snooze_btn = PushButton("+5 min", self)
        self.cancel_btn = PushButton(self)
        self.close_btn = TransparentToolButton(FluentIcon.CLOSE, self)
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setIconSize(QSize(10, 10))
        self.close_btn.setToolTip("Close")

        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(self.title)
        text.addWidget(self.subtitle)
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(self.ring)
        top.addLayout(text, 1)
        top.addWidget(self.close_btn, 0, Qt.AlignmentFlag.AlignTop)
        # Footer: the buttons while asking, then a status line of the same height, so the box keeps
        # its size from the question to the end (moving, arrived, done) and reads as one notification.
        self.button_row = QWidget(self)
        buttons = QHBoxLayout(self.button_row)
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(8)
        buttons.addWidget(self.go_btn, 1)
        buttons.addWidget(self.snooze_btn)
        buttons.addWidget(self.cancel_btn)
        # Status line: a small clock icon and normal-size text, so it reads as information, not a footnote.
        self.note_row = QWidget(self)
        note = QHBoxLayout(self.note_row)
        note.setContentsMargins(4, 0, 0, 0)
        note.setSpacing(8)
        self.note_icon = IconWidget(FluentIcon.HISTORY, self.note_row)
        self.note_icon.setFixedSize(16, 16)
        self.footer_note = BodyLabel(self.note_row)
        note.addWidget(self.note_icon, 0, Qt.AlignmentFlag.AlignVCenter)
        note.addWidget(self.footer_note, 1, Qt.AlignmentFlag.AlignVCenter)
        self.footer = QStackedWidget(self)
        self.footer.addWidget(self.button_row)
        self.footer.addWidget(self.note_row)
        self.footer.setFixedHeight(self.go_btn.sizeHint().height())
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 12, 18)
        root.setSpacing(12)
        root.addLayout(top)
        root.addWidget(self.tip_strip)
        root.addWidget(self.footer)

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        # Remaining display time after a message; drives the draining bar.
        self._life = QVariantAnimation(self)
        self._life.setStartValue(1.0)
        self._life.setEndValue(0.0)
        self._life.valueChanged.connect(self._on_life)
        self._life.finished.connect(self.hide)
        # The desk reports its position a few times a second; glide between the reports.
        # Runs 0..1 between two stored ends.
        self._glide = QVariantAnimation(self)
        self._glide.setStartValue(0.0)
        self._glide.setEndValue(1.0)
        self._glide_from = self._glide_to = 0.0
        self._glide.setEasingCurve(QEasingCurve.Type.Linear)
        self._glide.valueChanged.connect(self._on_glide)
        self._report_clock = QElapsedTimer()
        self._report_gap = 250.0  # ms between reports, running average
        self._target = STAND
        self._tip: Tip | None = None
        self._mode = "ask"         # "ask" | "moving" | "message"
        self._bar: float | None = None  # 0..1, or None for no bar

        self.go_btn.clicked.connect(self._on_go)
        self.snooze_btn.clicked.connect(lambda: self._finish(self.snooze))
        self.cancel_btn.clicked.connect(lambda: self._finish(self.dismiss))
        self.close_btn.clicked.connect(self._on_close)

    # ----- public -----
    def ask(self, target: str, auto: bool, seconds: int, sat_minutes: int | None = None,
            tip: Tip | None = None):
        self._life.stop()
        self._mode, self._bar = "ask", None
        self._target = target
        self._set_tip(tip, animate=True)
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

    def ask_move(self, tip: Tip | None = None, sat_minutes: int | None = None):
        """Movement break while the desk isn't nearby: no countdown, nothing moves. You've been sitting."""
        self._life.stop()
        self._timer.stop()
        self._mode, self._bar = "ask", None
        self._target = STAND
        self._set_tip(tip, animate=True)
        self.ring.state = STAND
        self.ring.remaining = None
        self.title.setText("Time to stand up")
        sitting = f"You've been sitting for {sat_minutes} min." if sat_minutes else "You've been sitting a while."
        self.subtitle.setText(sitting if tip else f"{sitting} Get up and move for a minute.")  # tasks say "Stand up…"
        self._set_buttons_visible(True)
        self.go_btn.setText("Done")
        self.cancel_btn.setText("Skip")
        self._show()

    def show_moving(self, target: str, tip: Tip | None = None):
        """Desk is moving. Keeps the current tip unless a new one is given."""
        self._timer.stop()
        self._life.stop()
        self._glide.stop()
        self._report_clock.invalidate()
        self._mode, self._bar = "moving", 0.0
        if tip is not None and tip is not self._tip:
            self._set_tip(tip, animate=True)
        self.ring.remaining = None
        self.ring.state = target
        self.title.setText("Moving to standing position…" if target == STAND else "Moving to sitting position…")
        self.subtitle.setText("Takes a few seconds.")
        self._set_footer_note("Press the desk panel to stop it.", FluentIcon.INFO)
        self._show()

    def show_message(self, title: str, text: str, close_after_ms: int = 6000, keep_tip: bool = False,
                     footer: str | None = None, footer_icon=FluentIcon.HISTORY):
        """footer: a status line in place of the buttons, so a follow-up keeps the box's size."""
        self._timer.stop()
        self._life.stop()
        self._glide.stop()
        self._mode = "message"
        if not keep_tip:
            self._set_tip(None)
        self.ring.remaining = None
        self.title.setText(title)
        self.subtitle.setText(text)
        self._set_footer_note(footer, footer_icon)
        self._bar = 1.0 if close_after_ms else None
        self._show()
        if close_after_ms:
            self._life.setDuration(close_after_ms)
            self._life.start()

    def set_move_progress(self, fraction: float):
        if self._mode != "moving":
            return
        if self._report_clock.isValid():
            gap = min(max(self._report_clock.restart(), 100), 800)
            self._report_gap += 0.3 * (gap - self._report_gap)
        else:
            self._report_clock.start()
        shown = self._bar or 0.0
        self._glide.blockSignals(True)  # restarting emits values from the previous run, which would jump
        self._glide.stop()
        self._glide_from = shown
        self._glide_to = max(shown, fraction)  # never backwards
        # A bit longer than the usual gap, so it's still moving when the next report arrives.
        self._glide.setDuration(int(self._report_gap * 1.3))
        self._glide.start()
        self._glide.blockSignals(False)

    @property
    def moving(self) -> bool:
        return self._mode == "moving"

    def cancel(self):
        """Close without emitting anything; also stops a running countdown."""
        self._timer.stop()
        self._life.stop()
        self._glide.stop()
        self.hide()

    def clear_tip(self):
        self._set_tip(None)

    # ----- close button & hover -----
    def _on_close(self):
        if self._mode == "ask":
            self._finish(self.dismiss)  # same as Cancel / Not now: the desk stays put
        else:
            self._life.stop()
            self.hide()  # a move in progress carries on

    def enterEvent(self, e):
        if self._life.state() == QAbstractAnimation.State.Running:
            self._life.pause()  # keep the message up while it's being read
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self._life.state() == QAbstractAnimation.State.Paused:
            self._life.resume()
        super().leaveEvent(e)

    def _on_life(self, v):
        self._set_bar(float(v))

    def _on_glide(self, v):
        if self._mode == "moving":
            self._set_bar(self._glide_from + (self._glide_to - self._glide_from) * float(v))

    def _set_bar(self, value: float):
        self._bar = value
        self.update(0, self.height() - BAR_HEIGHT - 1, self.width(), BAR_HEIGHT + 1)

    # ----- internals -----
    def _set_tip(self, tip: Tip | None, animate: bool = False):
        self._tip = tip
        if tip is None:
            self.tip_strip.hide()
            self.ring.color = QColor(TEAL)
        else:
            self.tip_strip.set_tip(tip)
            self.tip_strip.show()
            self.ring.color = QColor(tip.cat.accent)
            if animate:
                self.tip_strip.icon.pop()
        self.ring.update()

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
        self._life.stop()
        self.hide()
        signal.emit()

    def _set_buttons_visible(self, visible: bool):
        if visible:
            self.footer.setCurrentWidget(self.button_row)
            self.footer.show()
        else:
            self._set_footer_note(None)

    def _set_footer_note(self, note: str | None, icon=FluentIcon.HISTORY):
        """A status line in place of the buttons (same height), or no footer at all for a standalone message."""
        if note is None:
            self.footer.hide()
            return
        self.note_icon.setIcon(icon)
        self.footer_note.setText(note)
        self.footer.setCurrentWidget(self.note_row)
        self.footer.show()

    def _show(self):
        self.tip_strip._apply_colors()
        self.layout().activate()
        self.adjustSize()
        screen = QGuiApplication.primaryScreen().availableGeometry()
        y = screen.top() + 12 if IS_MAC else screen.bottom() - self.height() - 16
        self.move(screen.right() - self.width() - 16, y)
        self.show()
        if IS_MAC:
            from . import macos
            macos.show_on_all_spaces(self)
        self.raise_()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        dark = isDarkTheme()
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.fillPath(path, QColor("#2b2b2b") if dark else QColor("#ffffff"))
        if self._bar is not None:
            p.save()
            p.setClipPath(path)
            h = BAR_HEIGHT
            track = QRectF(0, self.height() - h, self.width(), h)
            p.fillRect(track, QColor(255, 255, 255, 25) if dark else QColor(0, 0, 0, 18))
            p.fillRect(QRectF(0, self.height() - h, self.width() * self._bar, h), self.ring.color)
            p.restore()
        p.setPen(QPen(QColor(255, 255, 255, 30) if dark else QColor(0, 0, 0, 30), 1))
        p.drawPath(path)
