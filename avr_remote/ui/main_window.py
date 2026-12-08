"""Main window: header, MAIN ZONE banner, Volume, Source, Sound Mode, Current Audio, Status."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QDoubleSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMainWindow, QMenu, QPushButton, QSlider, QVBoxLayout,
                               QWidget)

from ..core import config
from ..core.discovery import Discovery
from ..core.receiver import Receiver
from ..core.settings_model import sound_mode_label
from . import style
from .widgets import repolish

# (label, SI code) in the order of the reference app
SOURCE_ORDER = [
    ("TV Audio", "TV"), ("CBL/SAT", "SAT/CBL"), ("Blu-ray", "BD"), ("DVD", "DVD"), ("Game", "GAME"),
    ("Media Player", "MPLAY"), ("CD", "CD"), ("Tuner", "TUNER"), ("USB/iPod", "USB/IPOD"),
    ("Phono", "PHONO"), ("HEOS / Net", "NET"), ("Bluetooth", "BT"), ("AUX 1", "AUX1"),
    ("AUX 2", "AUX2"), ("8K", "8K"),
]
DEFAULT_SOURCES = ["TV", "SAT/CBL", "BD", "DVD", "GAME", "MPLAY", "CD", "TUNER", "USB/IPOD",
                   "PHONO", "NET", "BT", "AUX1", "AUX2"]

# (button label, command sent with "MS")
SOUND_BUTTONS = [
    ("Auto", "AUTO"), ("Stereo", "STEREO"), ("Direct", "DIRECT"), ("MULTI CH IN", "DIRECT"),
    ("Multi Ch Stereo", "MCH STEREO"), ("Dolby Atmos", "DOLBY DIGITAL"),
    ("Dolby Surround", "DOLBY DIGITAL"), ("Dolby Audio", "DOLBY DIGITAL"),
    ("Dolby Digital", "DOLBY DIGITAL"), ("Dolby Digital+", "DOLBY DIGITAL"),
    ("Dolby TrueHD", "DOLBY DIGITAL"), ("DTS:X", "DTS SURROUND"), ("DTS Neural:X", "NEURAL:X"),
    ("DTS Virtual:X", "VIRTUAL:X"), ("DTS Surround", "DTS SURROUND"),
    ("DTS-HD Master", "DTS SURROUND"), ("DTS-HD Hi Res", "DTS SURROUND"),
    ("DTS 96/24", "DTS SURROUND"), ("DTS Express", "DTS SURROUND"), ("Virtual", "VIRTUAL"),
]


def card(title: str) -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(26, 20, 26, 22)
    lay.setSpacing(14)
    t = QLabel(title)
    t.setObjectName("cardTitle")
    lay.addWidget(t)
    return f, lay


class MainWindow(QMainWindow):
    def __init__(self, receiver: Receiver) -> None:
        super().__init__()
        self.r = receiver
        self.setWindowTitle("AVR Network Remote")
        self.resize(1280, 820)
        self._setup_window = None
        self.cfg = config.load()

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._build_header())
        v.addWidget(self._build_zone())
        body = QWidget()
        body.setObjectName("page")
        g = QGridLayout(body)
        g.setContentsMargins(34, 38, 32, 10)
        g.setHorizontalSpacing(26)
        g.setVerticalSpacing(26)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(26)
        lv.addWidget(self._build_volume())
        lv.addWidget(self._build_current_audio())
        lv.addStretch(1)
        g.addWidget(left, 0, 0)
        right = QWidget()
        rv = QGridLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setHorizontalSpacing(20)
        rv.setVerticalSpacing(26)
        rv.addWidget(self._build_sources(), 0, 0, 1, 2)
        rv.addWidget(self._build_sound_modes(), 1, 0)
        rv.addWidget(self._build_status(), 1, 1)
        rv.setColumnStretch(0, 3)
        rv.setColumnStretch(1, 1)
        rv.setRowStretch(2, 1)
        g.addWidget(right, 0, 1)
        g.setColumnStretch(0, 5)
        g.setColumnStretch(1, 7)
        v.addWidget(body, 1)

        self.discovery = Discovery(self)
        self.discovery.finished.connect(self._discovery_done)

        self.r.state.changed.connect(self._on_state)
        self.r.state.source_names_changed.connect(self._rebuild_sources)
        self.r.connection_changed.connect(self._on_connection)
        self.r.web.page_loaded.connect(self._on_web_page)

        ip = self.cfg.get("host", "")
        self.ip.setText(ip)
        self.port.setText(str(self.cfg.get("port", 23)))
        self._rebuild_sources()
        if ip:
            QTimer.singleShot(50, self._connect)
        else:
            # first start: look for the receiver on the network by itself
            QTimer.singleShot(300, self._find)

    # ---------------------------------------------------------------- header
    def _build_header(self) -> QFrame:
        f = QFrame()
        f.setObjectName("header")
        f.setFixedHeight(72)
        h = QHBoxLayout(f)
        h.setContentsMargins(32, 8, 110, 8)
        h.setSpacing(10)
        tv = QVBoxLayout()
        tv.setSpacing(0)
        t = QLabel("AVR NETWORK REMOTE")
        t.setObjectName("appTitle")
        self.sub = QLabel("Denon / Marantz main zone control")
        self.sub.setObjectName("appSub")
        tv.addWidget(t)
        tv.addWidget(self.sub)
        h.addLayout(tv)
        h.addStretch(1)
        gear = QPushButton("⚙")
        gear.setObjectName("gear")
        gear.setToolTip("Receiver setup")
        gear.setCursor(Qt.CursorShape.PointingHandCursor)
        gear.clicked.connect(self.open_setup)
        h.addWidget(gear)
        h.addSpacing(8)
        self.ip = QLineEdit()
        self.ip.setObjectName("ipBox")
        self.ip.setFixedSize(154, 26)
        self.ip.setPlaceholderText("Receiver IP")
        self.ip.returnPressed.connect(self._save_and_connect)
        h.addWidget(self.ip)
        find = QPushButton("Find")
        find.setFixedSize(78, 38)
        find.clicked.connect(self._find)
        self.find_btn = find
        h.addWidget(find)
        self.port = QLineEdit()
        self.port.setObjectName("ipBox")
        self.port.setFixedSize(78, 26)
        h.addWidget(self.port)
        for text, slot, name in [("Save", self._save_and_connect, ""),
                                 ("Refresh", self._refresh, "accent"),
                                 ("Full", self._toggle_full, "")]:
            b = QPushButton(text)
            b.setFixedSize(78 if text != "Refresh" else 94, 38)
            if name:
                b.setObjectName(name)
            b.clicked.connect(slot)
            h.addWidget(b)
        return f

    # ----------------------------------------------------------- zone banner
    def _build_zone(self) -> QFrame:
        f = QFrame()
        f.setObjectName("zone")
        f.setFixedHeight(124)
        h = QHBoxLayout(f)
        h.setContentsMargins(36, 18, 60, 14)
        h.setSpacing(16)
        lv = QVBoxLayout()
        lv.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.zone_title = QLabel("MAIN ZONE")
        self.zone_title.setObjectName("zoneTitle")
        top.addWidget(self.zone_title)
        top.addSpacing(14)
        # Zone 2 / Zone 3 tabs: only shown when the receiver answers for a zone
        self.zone_tabs: dict[str, QPushButton] = {}
        for zone in ("MAIN", "Z2", "Z3"):
            b = QPushButton({"MAIN": "Main", "Z2": "Zone 2", "Z3": "Zone 3"}[zone])
            b.setObjectName("grid")
            b.setFixedSize(84, 26)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, z=zone: self.select_zone(z))
            b.hide()
            top.addWidget(b)
            self.zone_tabs[zone] = b
        top.addStretch(1)
        s = QLabel("Selected input")
        s.setObjectName("muted")
        self.zone_input = QLabel("-")
        self.zone_input.setObjectName("zoneInput")
        lv.addLayout(top)
        lv.addWidget(s)
        lv.addSpacing(6)
        lv.addWidget(self.zone_input)
        lv.addStretch(1)
        h.addLayout(lv)
        h.addStretch(1)
        for text, name, slot in [("Power On", "power", lambda: self.r.send(self._zcmd("ON"))),
                                 ("Standby", "standby", lambda: self.r.send(self._zcmd("OFF"))),
                                 ("Mute", "zoneMute", self._toggle_mute)]:
            b = QPushButton(text)
            b.setObjectName(name)
            b.setFixedSize(104, 76)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(slot)
            h.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
            if name == "zoneMute":
                self.zone_mute_btn = b
        h.addSpacing(14)
        self.zone_vol = self._zone_stat(h, "Volume")
        h.addSpacing(70)
        self.zone_muted = self._zone_stat(h, "Mute")
        return f

    def _zone_stat(self, h: QHBoxLayout, title: str) -> QLabel:
        v = QVBoxLayout()
        v.setSpacing(10)
        k = QLabel(title)
        k.setObjectName("statKey")
        val = QLabel("-")
        val.setObjectName("bigValue")
        v.addWidget(k)
        v.addWidget(val)
        v.addStretch(1)
        h.addLayout(v)
        return val

    # ---------------------------------------------------------------- volume
    def _build_volume(self) -> QFrame:
        f, lay = card("Volume")
        row = QHBoxLayout()
        row.setSpacing(8)
        for text, delta in [("-5", -5), ("-1", -1), ("+1", 1), ("+5", 5)]:
            b = QPushButton(text)
            b.setFixedHeight(38)
            b.clicked.connect(lambda _=False, d=delta: self._step_volume(d))
            row.addWidget(b)
        for text, cmd in [("Mute", "MUON"), ("Unmute", "MUOFF")]:
            b = QPushButton(text)
            b.setObjectName("outline")
            b.setFixedHeight(38)
            b.clicked.connect(lambda _=False, c=cmd: self.r.send(self._zcmd(c)))
            row.addWidget(b)
            if cmd == "MUON":
                self.mute_on_btn = b
            else:
                self.mute_off_btn = b
        lay.addLayout(row)

        sr = QHBoxLayout()
        sr.setSpacing(30)
        self.vol_slider = QSlider(Qt.Orientation.Horizontal)
        self.vol_slider.setObjectName("volume")
        self.vol_slider.setRange(0, 196)            # half steps, 0..98
        self.vol_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.vol_slider.setTickInterval(10)
        self.vol_slider.setPageStep(10)
        self.vol_slider.sliderReleased.connect(
            lambda: self._set_volume(self.vol_slider.value() / 2))
        self.vol_slider.actionTriggered.connect(self._vol_slider_action)
        sr.addSpacing(20)
        sr.addWidget(self.vol_slider, 1)
        self.vol_spin = QDoubleSpinBox()
        self.vol_spin.setRange(0, 98)
        self.vol_spin.setSingleStep(0.5)
        self.vol_spin.setDecimals(1)
        self.vol_spin.setFixedSize(128, 54)
        self.vol_spin.setKeyboardTracking(False)
        self.vol_spin.setStyleSheet("QDoubleSpinBox { font-size: 22px; padding-left: 16px; }"
                                    "QDoubleSpinBox::up-button, QDoubleSpinBox::down-button "
                                    "{ width: 26px; background: #161b22; border-left: 1px solid #3a434e; }"
                                    "QDoubleSpinBox::up-arrow { image: url(" + style.icon("up.svg") + "); width: 10px; }"
                                    "QDoubleSpinBox::down-arrow { image: url(" + style.icon("down.svg") + "); width: 10px; }")
        self.vol_spin.valueChanged.connect(self._spin_changed)
        sr.addWidget(self.vol_spin)
        lay.addLayout(sr)

        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        for i, n in enumerate(range(10, 101, 10)):
            b = QPushButton(f"MV {n}")
            b.setFixedHeight(36)
            b.setToolTip("Never above the receiver's volume limit")
            b.clicked.connect(lambda _=False, val=n: self._set_volume(min(val, 98)))
            grid.addWidget(b, i // 5, i % 5)
        lay.addLayout(grid)
        return f

    def _vol_slider_action(self, action: int) -> None:
        if action in (QSlider.SliderAction.SliderPageStepAdd, QSlider.SliderAction.SliderPageStepSub,
                      QSlider.SliderAction.SliderSingleStepAdd, QSlider.SliderAction.SliderSingleStepSub):
            QTimer.singleShot(0, lambda: self._set_volume(self.vol_slider.value() / 2))

    def _spin_changed(self, v: float) -> None:
        if self._updating:
            return
        self._set_volume(v)

    _updating = False
    zone = "MAIN"                     # zone the banner, volume and source buttons control

    # ------------------------------------------------------------------ zones
    def _zcmd(self, cmd: str) -> str:
        """Main zone command -> the same command for the selected zone.
        ON/OFF are power: PWON/PWSTANDBY in the main zone, Z2ON/Z2OFF in Zone 2."""
        if self.zone == "MAIN":
            return {"ON": "PWON", "OFF": "PWSTANDBY"}.get(cmd, cmd)
        return f"{self.zone}{cmd}"

    def _zkey(self, key: str) -> str:
        """State key of the selected zone: "MV" -> "Z2MV"."""
        return key if self.zone == "MAIN" else f"{self.zone}{key}"

    def _zvolume(self) -> float | None:
        return self.r.volume() if self.zone == "MAIN" else self.r.zone_volume(self.zone)

    def _set_volume(self, value: float) -> None:
        if self.zone == "MAIN":
            self.r.set_volume(value)
        else:
            self.r.set_zone_volume(self.zone, value)

    def select_zone(self, zone: str) -> None:
        self.zone = zone
        if zone != "MAIN":
            self.r.telnet.send_many([f"{zone}?", f"{zone}MU?"])
        self._rebuild_sources()
        self._show_zone()

    def _update_zone_tabs(self) -> None:
        zones = self.r.state.zones
        for z, b in self.zone_tabs.items():
            b.setVisible(bool(zones) and (z == "MAIN" or z in zones))
            b.setText(self._zone_label(z))
            b.setProperty("active", z == self.zone)
            repolish(b)
        if self.zone != "MAIN" and self.zone not in zones:
            self.select_zone("MAIN")

    def _zone_label(self, zone: str) -> str:
        from ..core.settings_model import zone_name
        if zone == "MAIN":
            return "Main"
        return zone_name(self.r, zone)

    def _show_zone(self) -> None:
        """Banner, volume card and status card for the selected zone."""
        s = self.r.state
        self._update_zone_tabs()
        main = self.zone == "MAIN"
        self.zone_title.setText("MAIN ZONE" if main else self._zone_label(self.zone).upper())
        vol = self._zvolume()
        txt = "-" if vol is None else self.locale().toString(vol, "f", 1)
        self.zone_vol.setText(txt)
        self.st["volume"].setText(txt)
        if vol is not None and not self.vol_slider.isSliderDown():
            self._updating = True
            self.vol_slider.blockSignals(True)
            self.vol_slider.setValue(int(vol * 2))
            self.vol_slider.blockSignals(False)
            self.vol_spin.setMaximum(self.r.volume_limit() if main else 98)
            self.vol_spin.setValue(vol)
            self._updating = False
        mu = s.get(self._zkey("MU"))
        on = mu == "ON"
        self.zone_muted.setText("-" if mu is None else ("On" if on else "Off"))
        self.st["mute"].setText("-" if mu is None else ("On" if on else "Off"))
        for b in (self.zone_mute_btn, self.mute_on_btn):
            b.setProperty("active", on)
            repolish(b)
        pw = s.get(self._zkey("PW"))
        self.st["power"].setText({"ON": "On", "STANDBY": "Standby", "OFF": "Off"}.get(pw or "", pw or "-"))
        si = s.get(self._zkey("SI"))
        if not main and si == "SOURCE":
            name = f"Main zone source ({self.source_name(s.get('SI'))})"
        else:
            name = self.source_name(si)
        self.zone_input.setText(name)
        self.st["input"].setText(name)
        self._highlight_source()

    def _step_volume(self, delta: int) -> None:
        cur = self._zvolume()
        if cur is None:
            self.r.send(self._zcmd("MVUP" if delta > 0 else "MVDOWN") if self.zone == "MAIN"
                        else f"{self.zone}{'UP' if delta > 0 else 'DOWN'}")
            return
        self._set_volume(cur + delta)

    def _toggle_mute(self) -> None:
        self.r.send(self._zcmd("MUOFF" if self.r.state.get(self._zkey("MU")) == "ON" else "MUON"))

    # --------------------------------------------------------------- sources
    def _build_sources(self) -> QFrame:
        f, lay = card("Source")
        lay.addSpacing(8)
        self.src_grid = QGridLayout()
        self.src_grid.setHorizontalSpacing(14)
        self.src_grid.setVerticalSpacing(10)
        lay.addLayout(self.src_grid)
        lay.addStretch(1)
        self.src_buttons: dict[str, QPushButton] = {}
        return f

    def _hidden_sources(self) -> set[str]:
        """SI codes hidden on the receiver (Inputs > Hide sources)."""
        idx_to_code = {"1": "SAT/CBL", "3": "BD", "4": "GAME", "5": "MPLAY", "6": "TV", "7": "AUX1",
                       "8": "AUX2", "10": "PHONO", "11": "TUNER", "2": "DVD", "9": "CD"}
        root = self.r.web.pages.get(("inputs", 4))
        out = set()
        if root is not None:
            for s in root.findall("Source"):
                if (s.findtext("Hide") or "").strip() == "2":
                    code = idx_to_code.get(s.get("index", ""))
                    if code:
                        out.add(code)
        return out

    def _rebuild_sources(self) -> None:
        while self.src_grid.count():
            w = self.src_grid.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.src_buttons.clear()
        in_use = list(self.r.state.sources_in_use)
        if in_use:
            codes = [c for _l, c in SOURCE_ORDER if c in in_use] + [c for c in in_use if c not in
                                                                    [x for _l, x in SOURCE_ORDER]]
            if "BT" not in codes:
                codes.append("BT")
        else:
            codes = DEFAULT_SOURCES
        hidden = self._hidden_sources()
        codes = [c for c in codes if c not in hidden]
        if self.zone != "MAIN":
            codes = ["SOURCE"] + codes            # Zone 2/3 can follow the main zone's source
        labels = dict((c, l) for l, c in SOURCE_ORDER)
        labels["SOURCE"] = "Main source"
        prefix = "SI" if self.zone == "MAIN" else self.zone
        for i, code in enumerate(codes):
            name = self.r.state.source_names.get(code) or labels.get(code, code)
            if code == "NET":
                name = "HEOS / Net"
            b = QPushButton(name)
            b.setObjectName("grid")
            b.setFixedHeight(28)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, c=code, p=prefix: self.r.send(f"{p}{c}"))
            self.src_grid.addWidget(b, i // 6, i % 6)
            self.src_buttons[code] = b
        self._highlight_source()

    def _highlight_source(self) -> None:
        cur = self.r.state.get(self._zkey("SI"))
        for code, b in self.src_buttons.items():
            b.setProperty("active", code == cur)
            repolish(b)

    def source_name(self, code: str | None) -> str:
        if not code:
            return "-"
        if code == "NET":
            return "HEOS Music"
        labels = dict((c, l) for l, c in SOURCE_ORDER)
        return self.r.state.source_names.get(code) or labels.get(code, code)

    # ----------------------------------------------------------- sound modes
    def _build_sound_modes(self) -> QFrame:
        f, lay = card("Sound Mode")
        lay.addSpacing(8)
        grid = QGridLayout()
        grid.setHorizontalSpacing(2)
        grid.setVerticalSpacing(4)
        self.mode_buttons: list[tuple[str, QPushButton]] = []
        for i, (label, cmd) in enumerate(SOUND_BUTTONS):
            b = QPushButton(label)
            b.setObjectName("grid")
            b.setFixedHeight(34)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, c=cmd: self.r.send(f"MS{c}"))
            grid.addWidget(b, i // 4, i % 4)
            self.mode_buttons.append((label, b))
        lay.addLayout(grid)
        lay.addStretch(1)
        return f

    def _highlight_mode(self) -> None:
        cur = sound_mode_label(self.r.state.get("MS"))
        for label, b in self.mode_buttons:
            b.setProperty("active", label == cur)
            repolish(b)

    # ---------------------------------------------------- current audio card
    def _build_current_audio(self) -> QFrame:
        f, lay = card("Current Audio")
        lay.addSpacing(10)
        g = QGridLayout()
        g.setHorizontalSpacing(30)
        g.setVerticalSpacing(30)
        self.ca: dict[str, QLabel] = {}
        for i, (key, title) in enumerate([("mode", "Mode"), ("format", "Format"),
                                          ("signal", "Signal"), ("channels", "Channels")]):
            k = QLabel(title)
            k.setObjectName("statKey")
            val = QLabel("-")
            val.setObjectName("statVal")
            row, col = divmod(i, 2)
            g.addWidget(k, row, col * 2)
            g.addWidget(val, row, col * 2 + 1)
            self.ca[key] = val
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)
        lay.addLayout(g)
        lay.addStretch(1)
        return f

    # ---------------------------------------------------------- status card
    def _build_status(self) -> QFrame:
        f, lay = card("Receiver Status")
        lay.addSpacing(16)
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(22)
        self.st: dict[str, QLabel] = {}
        for i, (key, title) in enumerate([("device", "Device"), ("power", "Power"),
                                          ("input", "Input"), ("volume", "Volume"),
                                          ("mute", "Mute")]):
            k = QLabel(title)
            k.setObjectName("statKey")
            val = QLabel("-")
            val.setObjectName("statVal")
            val.setWordWrap(True)
            g.addWidget(k, i, 0)
            g.addWidget(val, i, 1)
            self.st[key] = val
        g.setColumnStretch(1, 1)
        lay.addLayout(g)
        lay.addStretch(1)
        f.setMinimumWidth(180)
        return f

    # ---------------------------------------------------------- state hooks
    def _on_state(self, key: str, value: str) -> None:
        s = self.r.state
        if key == "ZONES":
            self._update_zone_tabs()
        elif key in ("MV", "MVMAX ", "MU", "PW", "SI") or key[:2] in ("Z2", "Z3"):
            self._show_zone()
        elif key == "MS":
            self.ca["mode"].setText(sound_mode_label(value))
            self._highlight_mode()
        elif key == "SYSDA ":
            self.ca["signal"].setText(value or "-")
        elif key == "SSINFAISSIG " and not s.get("SYSDA "):
            self.ca["signal"].setText(value)
        elif key == "SSINFAISFSV ":
            self.ca["format"].setText(_sample_rate(value))
        elif key == "SSINFAISFOR ":
            self.ca["channels"].setText(_channels(value))
        elif key == "NSFRN ":
            self.st["device"].setText(value)
            self.setWindowTitle(f"AVR Network Remote - {value}")

    def _on_web_page(self, section: str, type_: int, _root) -> None:
        if (section, type_) == ("inputs", 4):
            self._rebuild_sources()
        elif (section, type_) == ("general", 6):       # zone names
            self._show_zone()

    def _on_connection(self, ok: bool, text: str) -> None:
        self.sub.setText("Denon / Marantz main zone control" + (f"   ·   {text}" if text else ""))
        if ok:
            self.r.web.load_all()

    # ------------------------------------------------------------- actions
    def _connect(self) -> None:
        try:
            port = int(self.port.text() or 23)
        except ValueError:
            port = 23
        self.r.connect_to(self.ip.text(), port)

    def _save_and_connect(self) -> None:
        self.cfg["host"] = self.ip.text().strip()
        try:
            self.cfg["port"] = int(self.port.text() or 23)
        except ValueError:
            self.cfg["port"] = 23
        config.save(self.cfg)
        self._connect()

    def _refresh(self) -> None:
        if not self.r.connected:
            self._connect()
        else:
            self.r.refresh()

    def _toggle_full(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _find(self) -> None:
        self.find_btn.setEnabled(False)
        self.find_btn.setText("...")
        self.discovery.start()

    def _discovery_done(self, ips: list[str]) -> None:
        self.find_btn.setEnabled(True)
        self.find_btn.setText("Find")
        if not ips:
            self.sub.setText("Denon / Marantz main zone control   ·   No receiver found on the network")
            return
        if len(ips) == 1:
            self.ip.setText(ips[0])
            self._save_and_connect()
            return
        m = QMenu(self)
        for ip in ips:
            m.addAction(ip, lambda ip=ip: (self.ip.setText(ip), self._save_and_connect()))
        m.exec(self.find_btn.mapToGlobal(self.find_btn.rect().bottomLeft()))

    def open_setup(self) -> None:
        from .setup_window import SetupWindow
        if self._setup_window is None:
            self._setup_window = SetupWindow(self.r, self)
        self._setup_window.show()
        self._setup_window.raise_()
        self._setup_window.activateWindow()
        self._setup_window.reload()


def _sample_rate(raw: str) -> str:
    raw = raw.strip()
    if raw.isdigit() and len(raw) >= 2:
        khz = int(raw) / 10
        return f"{khz:g} kHz"
    return raw or "-"


def _channels(raw: str) -> str:
    """'2/0/.0' -> front/surround/LFE -> '2.0'"""
    parts = raw.strip().split("/")
    if len(parts) == 3:
        try:
            front = int(parts[0]) if parts[0].strip().isdigit() else 0
            surr = int(parts[1]) if parts[1].strip().isdigit() else 0
            lfe = parts[2].strip().lstrip(".")
            lfe = int(lfe) if lfe.isdigit() else 0
            return f"{front + surr}.{lfe}  ({raw.strip()})"
        except ValueError:
            pass
    return raw or "-"
