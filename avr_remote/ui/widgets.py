"""Small reusable controls: toggle switch, segmented buttons, slider with value box."""
from __future__ import annotations

from PySide6.QtCore import QPropertyAnimation, QRectF, QSize, Qt, Signal, Property
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSlider, QWidget)

from . import style


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


class ToggleSwitch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pos = 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(120)
        self.toggled.connect(self._animate)

    def sizeHint(self) -> QSize:
        return QSize(42, 22)

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def set_checked_silent(self, on: bool) -> None:
        self.blockSignals(True)
        self.setChecked(on)
        self._pos = 1.0 if on else 0.0
        self.blockSignals(False)
        self.update()

    def get_knob(self) -> float:
        return self._pos

    def set_knob(self, v: float) -> None:
        self._pos = v
        self.update()

    knob = Property(float, get_knob, set_knob)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        on = self.isChecked()
        enabled = self.isEnabled()
        track = QColor(style.ACCENT if on else "#3a434e")
        if not enabled:
            track = QColor("#4a5560" if on else "#2a3139")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + self._pos * (r.width() - d - 6)
        p.setBrush(QColor("#0d1a1f" if on and enabled else ("#9aa3ad" if enabled else "#5f6973")))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))


class SegmentedControl(QWidget):
    """Row of joined buttons; one is selected. Emits the raw value of the clicked option."""
    value_clicked = Signal(str)

    def __init__(self, options: list[tuple[str, str]], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        for label, raw in options:
            b = QPushButton(label)
            b.setObjectName("seg")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, v=raw: self.value_clicked.emit(v))
            self._group.addButton(b)
            lay.addWidget(b)
            self._buttons[raw] = b

    def set_value(self, raw: str | None) -> None:
        self._group.setExclusive(False)
        for v, b in self._buttons.items():
            b.setChecked(v == raw)
        self._group.setExclusive(True)


class SliderWithBox(QWidget):
    """Slider plus an editable value box with a unit. Works in real units (dB, ms, m)."""
    value_committed = Signal(float)

    def __init__(self, lo: float, hi: float, step: float, unit: str = "", decimals: int = 0,
                 parent: QWidget | None = None, slider_width: int = 210) -> None:
        super().__init__(parent)
        self.lo, self.hi, self.step, self.decimals = lo, hi, step, decimals
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, max(1, int(round((hi - lo) / step))))
        self.slider.setFixedWidth(slider_width)
        self.slider.setCursor(Qt.CursorShape.PointingHandCursor)
        self.box = QLineEdit()
        self.box.setObjectName("valueBox")
        self.box.setFixedWidth(62)
        self.unit = QLabel(unit)
        self.unit.setObjectName("muted")
        self.unit.setFixedWidth(24)
        lay.addWidget(self.slider)
        lay.addWidget(self.box)
        lay.addWidget(self.unit)
        self.slider.valueChanged.connect(self._slider_moved)
        self.slider.sliderReleased.connect(self._commit_slider)
        self.slider.actionTriggered.connect(self._slider_action)
        self.box.editingFinished.connect(self._commit_box)
        self._value: float | None = None

    def _fmt(self, v: float) -> str:
        s = f"{v:.{self.decimals}f}"
        if self.lo < 0 and v > 0:
            s = "+" + s
        return s

    def _from_pos(self, pos: int) -> float:
        return round(self.lo + pos * self.step, 4)

    def set_value(self, v: float | None) -> None:
        self._value = v
        self.slider.blockSignals(True)
        if v is None:
            self.box.setText("-")
        else:
            self.slider.setValue(int(round((v - self.lo) / self.step)))
            self.box.setText(self._fmt(v))
        self.slider.blockSignals(False)

    def _slider_moved(self, pos: int) -> None:
        self.box.setText(self._fmt(self._from_pos(pos)))

    def _slider_action(self, action: int) -> None:
        # clicks on the groove and arrow keys: commit once the slider has moved
        if action in (QSlider.SliderAction.SliderSingleStepAdd, QSlider.SliderAction.SliderSingleStepSub,
                      QSlider.SliderAction.SliderPageStepAdd, QSlider.SliderAction.SliderPageStepSub):
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self._commit_slider)

    def _commit_slider(self) -> None:
        v = self._from_pos(self.slider.value())
        if v != self._value:
            self._value = v
            self.value_committed.emit(v)

    def _commit_box(self) -> None:
        txt = self.box.text().replace(",", ".").replace("+", "").strip()
        try:
            v = float(txt)
        except ValueError:
            self.set_value(self._value)
            return
        v = round(max(self.lo, min(self.hi, round(v / self.step) * self.step)), 4)
        old = self._value
        self.set_value(v)
        if old is None or abs(v - old) > 1e-9:
            self.value_committed.emit(v)
