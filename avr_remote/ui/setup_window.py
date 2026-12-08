"""The "Receiver setup" window: left navigation, sections of setting rows, undo, close."""
from __future__ import annotations

import json
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDialog, QFrame, QHBoxLayout, QLabel,
                               QLineEdit, QMessageBox, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from ..core import config
from ..core.receiver import Receiver
from ..core.settings_model import PAGES, SETUP_QUERIES, Setting, build
from .widgets import SegmentedControl, SliderWithBox, ToggleSwitch, repolish


class SettingRow(QFrame):
    """One line: title + description on the left, the control on the right."""

    def __init__(self, s: Setting, win: "SetupWindow") -> None:
        super().__init__()
        self.s, self.win, self.r = s, win, win.r
        self.setObjectName("row")
        h = QHBoxLayout(self)
        h.setContentsMargins(22, 10, 22, 10)
        h.setSpacing(20)
        tv = QVBoxLayout()
        tv.setSpacing(2)
        self.title = QLabel(s.title)
        self.title.setObjectName("rowTitle")
        self.desc = QLabel(s.desc)
        self.desc.setObjectName("rowDesc")
        self.desc.setWordWrap(False)
        tv.addWidget(self.title)
        if s.desc or s.write is not None:
            tv.addWidget(self.desc)
        h.addLayout(tv, 1)
        self.ctrl = QWidget()
        cl = QHBoxLayout(self.ctrl)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(12)
        self._build_control(cl)
        h.addWidget(self.ctrl, 0, Qt.AlignmentFlag.AlignVCenter)
        h.addSpacing(40)
        self.update_value()

    # -------------------------------------------------------------- control
    def _build_control(self, cl: QHBoxLayout) -> None:
        s, k = self.s, self.s.kind
        if k == "toggle":
            self.toggle = ToggleSwitch()
            self.toggle.toggled.connect(lambda on: self.win.change(s, s.options[0][1] if on else s.options[1][1]))
            self.toggle_lbl = QLabel("Off")
            self.toggle_lbl.setFixedWidth(40)
            cl.addWidget(self.toggle)
            cl.addWidget(self.toggle_lbl)
        elif k == "segment":
            self.seg = SegmentedControl(s.get_options(self.r))
            self.seg.value_clicked.connect(lambda v: self.win.change(s, v))
            cl.addWidget(self.seg)
        elif k == "combo":
            self.combo = QComboBox()
            self.combo.setFixedWidth(330)
            self.combo.activated.connect(lambda i: self.win.change(s, self.combo.itemData(i)))
            cl.addWidget(self.combo)
        elif k == "slider":
            self.slider = SliderWithBox(s.lo, s.hi, s.step, s.unit, s.decimals)
            self.slider.value_committed.connect(lambda v: self.win.change(s, s.to_raw(v)))
            cl.addWidget(self.slider)
        elif k == "text":
            self.edit = QLineEdit()
            self.edit.setFixedWidth(200)
            self.edit.setMaxLength(16)
            b = QPushButton("Rename")
            b.clicked.connect(lambda: self.win.change(s, self.edit.text().strip() or " "))
            self.edit.returnPressed.connect(b.click)
            cl.addWidget(self.edit)
            cl.addWidget(b)
        elif k == "info":
            self.info = QLabel("-")
            self.info.setObjectName("infoValue")
            self.info.setMinimumWidth(200)
            cl.addWidget(self.info)
        elif k == "buttons":
            save = QPushButton("Save")
            restore = QPushButton("Restore")
            save.setFixedWidth(86)
            restore.setFixedWidth(86)
            save.clicked.connect(self.win.save_speakers)
            restore.clicked.connect(self.win.restore_speakers)
            cl.addWidget(save)
            cl.addWidget(restore)
            self.restore_btn = restore
        elif k == "poweron":
            self.seg = SegmentedControl(s.options)
            self.slider = SliderWithBox(s.lo, s.hi, s.step, "", 0, slider_width=110)

            def seg_click(v):
                if v == "":                                   # "Level"
                    v = s.to_raw(self.slider._value or 25) if s.to_raw else str(int(self.slider._value or 25))
                self.win.change(s, v)
            self.seg.value_clicked.connect(seg_click)
            self.slider.value_committed.connect(lambda v: self.win.change(s, str(int(v))))
            cl.addWidget(self.seg)
            cl.addWidget(self.slider)

    # --------------------------------------------------------------- values
    def update_value(self) -> None:
        s, r = self.s, self.r
        raw = s.read(r)
        reason = s.reason(r) if s.kind != "info" else None
        if raw is None and s.write is not None and reason is None and s.kind not in ("buttons",):
            reason = "Not read from the receiver yet"
        enabled = reason is None
        self.title.setProperty("off", not enabled)
        self.desc.setProperty("off", not enabled)
        self.desc.setText(reason if reason else s.desc)
        repolish(self.title)
        repolish(self.desc)
        self.ctrl.setEnabled(enabled or s.kind in ("info",))
        k = s.kind
        if k == "toggle":
            on = raw == s.options[0][1]
            self.toggle.set_checked_silent(on)
            self.toggle_lbl.setText(s.options[0][0] if on else s.options[1][0])
        elif k == "segment":
            self.seg.set_value(raw)
        elif k == "combo":
            opts = s.get_options(r)
            self.combo.blockSignals(True)
            self.combo.clear()
            found = False
            for label, val in opts:
                self.combo.addItem(label, val)
            for i in range(self.combo.count()):
                if self.combo.itemData(i) == raw:
                    self.combo.setCurrentIndex(i)
                    found = True
            if not found and raw:
                self.combo.addItem(raw, raw)
                self.combo.setCurrentIndex(self.combo.count() - 1)
            self.combo.blockSignals(False)
        elif k == "slider":
            self.slider.set_value(s.to_num(raw) if (raw is not None and s.to_num) else None)
        elif k == "text":
            if not self.edit.hasFocus():
                self.edit.setText(raw or "")
        elif k == "info":
            self.info.setText(raw if raw else "-")
        elif k == "buttons":
            self.desc.setText(raw or s.desc)
            self.restore_btn.setEnabled(config.speaker_backup_file().exists()
                                        and r.local.get("allow_speaker_changes") == "ON")
        elif k == "poweron":
            if raw == "99":
                self.seg.set_value("99")
            elif raw == "0":
                self.seg.set_value("0")
            elif raw:
                self.seg.set_value("")
                try:
                    self.slider.set_value(float(raw))
                except ValueError:
                    pass
            self.slider.setEnabled(enabled and raw not in ("99", "0"))


class SetupWindow(QDialog):
    def __init__(self, receiver: Receiver, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.r = receiver
        self.setWindowTitle("Receiver setup")
        self.resize(1010, 720)
        self.setObjectName("root")
        self.page = "quick"
        self.rows: list[SettingRow] = []
        self.undo_stack: list[tuple[Setting, str, str]] = []
        self.nav_buttons: dict[str, QPushButton] = {}

        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._header())
        mid = QHBoxLayout()
        mid.setSpacing(0)
        mid.addWidget(self._nav())
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        mid.addWidget(self.scroll, 1)
        v.addLayout(mid, 1)
        v.addWidget(self._footer())

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.timeout.connect(self._refresh_values)
        self._rebuild_timer = QTimer(self)
        self._rebuild_timer.setSingleShot(True)
        self._rebuild_timer.timeout.connect(self.show_page)
        self.r.state.changed.connect(lambda *_: self._refresh_timer.start(120))
        self.r.web.page_loaded.connect(self._web_page_loaded)
        self.r.web.write_finished.connect(self._write_finished)
        self.r.connection_changed.connect(lambda *_: self._update_header())
        self.show_page()

    # ------------------------------------------------------------ chrome
    def _header(self) -> QFrame:
        f = QFrame()
        f.setObjectName("header")
        f.setFixedHeight(84)
        h = QHBoxLayout(f)
        h.setContentsMargins(22, 12, 22, 12)
        tv = QVBoxLayout()
        tv.setSpacing(4)
        self.dev_name = QLabel("Receiver")
        self.dev_name.setObjectName("deviceName")
        self.conn = QLabel("")
        self.conn.setObjectName("connected")
        tv.addWidget(self.dev_name)
        tv.addWidget(self.conn)
        h.addLayout(tv)
        h.addStretch(1)
        eq = QPushButton("Equalizer...")
        eq.setFixedSize(124, 38)
        eq.clicked.connect(self.open_equalizer)
        h.addWidget(eq)
        return f

    def _nav(self) -> QWidget:
        w = QWidget()
        w.setFixedWidth(194)
        w.setStyleSheet("background: #0c1016;")
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 10, 0, 10)
        v.setSpacing(0)
        group = QButtonGroup(self)
        last_group = None
        for key, label, grp in PAGES:
            if grp != last_group:
                gl = QLabel(grp)
                gl.setObjectName("navGroup")
                gl.setContentsMargins(18, 10 if last_group else 4, 0, 4)
                v.addWidget(gl)
                last_group = grp
            b = QPushButton(label)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self.select_page(k))
            group.addButton(b)
            v.addWidget(b)
            self.nav_buttons[key] = b
        v.addStretch(1)
        self.nav_buttons["quick"].setChecked(True)
        return w

    def _footer(self) -> QFrame:
        f = QFrame()
        f.setObjectName("footer")
        f.setFixedHeight(82)
        h = QHBoxLayout(f)
        h.setContentsMargins(18, 18, 22, 18)
        h.setSpacing(18)
        self.undo_btn = QPushButton("Nothing to undo")
        self.undo_btn.setFixedSize(192, 40)
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self.undo)
        self.status = QLabel("")
        self.status.setObjectName("muted")
        close = QPushButton("Close")
        close.setFixedSize(108, 40)
        close.clicked.connect(self.close)
        h.addWidget(self.undo_btn)
        h.addWidget(self.status, 1)
        h.addWidget(close)
        return f

    def _update_header(self) -> None:
        name = self.r.state.get("NSFRN ") or "Receiver"
        self.dev_name.setText(name)
        if self.r.connected:
            self.conn.setText(f"●  Connected - receiver on  {self.r.host}")
            self.conn.setStyleSheet("")
        else:
            self.conn.setText("●  Not connected")
            self.conn.setStyleSheet("color: #8a939e;")

    # ------------------------------------------------------------- pages
    def reload(self) -> None:
        """Ask the receiver for everything shown here (telnet answers arrive one by one)."""
        self.r.telnet.send_many(SETUP_QUERIES)
        if self.r.connected and not self.r.web.pages:
            self.r.web.load_all()
        self._update_header()
        self.show_page()

    def select_page(self, key: str) -> None:
        self.page = key
        self.nav_buttons[key].setChecked(True)
        self.show_page()

    def show_page(self) -> None:
        y = self.scroll.verticalScrollBar().value()
        content = QWidget()
        content.setObjectName("page")
        v = QVBoxLayout(content)
        v.setContentsMargins(24, 16, 24, 24)
        v.setSpacing(0)
        self.rows = []
        current_section = None
        box: QVBoxLayout | None = None
        for s in build(self.page, self.r):
            if s.section != current_section:
                current_section = s.section
                head = QLabel(s.section)
                head.setObjectName("sectionTitle")
                head.setContentsMargins(4, 16, 0, 2 if s.section_desc else 6)
                v.addWidget(head)
                if s.section_desc:
                    d = QLabel(s.section_desc)
                    d.setObjectName("sectionDesc")
                    d.setContentsMargins(4, 0, 0, 6)
                    v.addWidget(d)
                card = QFrame()
                card.setObjectName("rowsCard")
                box = QVBoxLayout(card)
                box.setContentsMargins(0, 0, 0, 0)
                box.setSpacing(0)
                v.addWidget(card)
            row = SettingRow(s, self)
            box.addWidget(row)
            self.rows.append(row)
        v.addStretch(1)
        self.scroll.setWidget(content)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(y))
        self._update_counts()

    def _refresh_values(self) -> None:
        for row in self.rows:
            row.update_value()
        self._update_header()
        self._update_counts()

    def _web_page_loaded(self, section: str, type_: int, _root) -> None:
        structural = {"speakers": ("speakers",), "inputs": ("inputs",), "audio": ("audio",),
                      "general": ("general",)}
        if self.page in structural and section in structural[self.page]:
            self._rebuild_timer.start(200)
        else:
            self._refresh_timer.start(150)

    def _update_counts(self) -> None:
        total = 0
        for key, label, _g in PAGES:
            settings = build(key, self.r)
            n = len(settings)
            total += sum(1 for s in settings if s.read(self.r) is not None)
            self.nav_buttons[key].setText(f"{label}  ({n})")
        name = self.r.state.get("NSFRN ") or "the receiver"
        self.status.setText(f"{total} settings read from {name}. Changes apply at once and can be undone.")

    # ----------------------------------------------------------- changes
    def change(self, s: Setting, new_raw: str | None, record: bool = True) -> None:
        if new_raw is None or s.write is None:
            return
        old = s.read(self.r)
        if old == new_raw:
            return
        if record and old is not None and not s.id.startswith("allow"):
            self.undo_stack.append((s, old, new_raw))
        s.write(self.r, new_raw)
        self._update_undo()
        if s.id == "allow":
            self.show_page()
        else:
            self._refresh_timer.start(400)

    def undo(self) -> None:
        if not self.undo_stack:
            return
        s, old, _new = self.undo_stack.pop()
        s.write(self.r, old)
        self.status.setText(f"Undone: {s.title}")
        self._update_undo()
        self._refresh_timer.start(500)

    def _update_undo(self) -> None:
        if self.undo_stack:
            s = self.undo_stack[-1][0]
            self.undo_btn.setText(f"Undo: {s.title}"[:28])
            self.undo_btn.setEnabled(True)
        else:
            self.undo_btn.setText("Nothing to undo")
            self.undo_btn.setEnabled(False)

    def _write_finished(self, ok: bool, msg: str) -> None:
        if not ok:
            self.status.setText(msg)

    # ------------------------------------------------- speaker backup
    def _speaker_values(self) -> dict[str, str]:
        out = {}
        for s in build("speakers", self.r):
            # amp assign is wiring, not calibration: never part of the backup
            if s.kind in ("slider", "segment", "combo") and s.id != "allow" and not s.id.startswith("amp_"):
                v = s.read(self.r)
                if v is not None:
                    out[s.id] = v
        return out

    def save_speakers(self) -> None:
        vals = self._speaker_values()
        data = {"device": self.r.state.get("NSFRN "), "saved": time.strftime("%Y-%m-%d %H:%M"),
                "values": vals}
        config.speaker_backup_file().write_text(json.dumps(data, indent=2), encoding="utf-8")
        self.r.local["speaker_backup_info"] = f"Saved {data['saved']} ({len(vals)} values) on this computer"
        self._refresh_values()

    def restore_speakers(self) -> None:
        try:
            data = json.loads(config.speaker_backup_file().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        settings = {s.id: s for s in build("speakers", self.r)}
        todo = [(settings[k], v) for k, v in data.get("values", {}).items()
                if k in settings and settings[k].read(self.r) != v]
        if not todo:
            self.status.setText("The receiver already has the saved speaker setup.")
            return
        ok = QMessageBox.question(self, "Restore speaker setup",
                                  f"Write {len(todo)} saved speaker values to the receiver?")
        if ok != QMessageBox.StandardButton.Yes:
            return
        for s, v in todo:
            self.change(s, v)

    # --------------------------------------------------------- equalizer
    def open_equalizer(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Equalizer")
        dlg.setObjectName("root")
        dlg.resize(760, 420)
        v = QVBoxLayout(dlg)
        v.setContentsMargins(20, 16, 20, 16)
        head = QLabel("TONE")
        head.setObjectName("sectionTitle")
        v.addWidget(head)
        card = QFrame()
        card.setObjectName("rowsCard")
        cv = QVBoxLayout(card)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        rows = []
        for s in build("quick", self.r):
            if s.id in ("tone", "bass", "treble"):
                row = SettingRow(s, self)
                rows.append(row)
                cv.addWidget(row)
        v.addWidget(card)
        head2 = QLabel("CHANNEL LEVELS (CURRENT)")
        head2.setObjectName("sectionTitle")
        head2.setContentsMargins(0, 14, 0, 0)
        v.addWidget(head2)
        card2 = QFrame()
        card2.setObjectName("rowsCard")
        cv2 = QVBoxLayout(card2)
        cv2.setContentsMargins(0, 0, 0, 0)
        cv2.setSpacing(0)
        for s in build("audio", self.r):
            if s.id.startswith("cv_"):
                row = SettingRow(s, self)
                rows.append(row)
                cv2.addWidget(row)
        v.addWidget(card2)
        v.addStretch(1)
        timer = QTimer(dlg)
        timer.timeout.connect(lambda: [r.update_value() for r in rows])
        timer.start(500)
        dlg.show()
