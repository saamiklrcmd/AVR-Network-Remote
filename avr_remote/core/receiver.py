"""One object that holds everything the app knows about the receiver."""
from __future__ import annotations

from PySide6.QtCore import QObject, QTimer, Signal

from .state import ReceiverState
from .telnet import TelnetClient
from .webapi import WebSetupClient, xml_wrap

# Everything the main window shows, asked for on connect and on "Refresh".
MAIN_QUERIES = [
    "PW?", "ZM?", "MV?", "MU?", "SI?", "MS?", "SD?", "DC?", "SLP?", "ECO?", "NSFRN ?",
    "SSINFAISSIG ?", "SSINFAISFSV ?", "SSINFAISFOR ?", "SYSMI ?", "SSFUN ?", "SSSOD ?",
    "Z2?", "Z2MU?", "Z3?", "Z3MU?",          # models without zones simply do not answer
]
ZONES = ("Z2", "Z3")


class Receiver(QObject):
    """telnet + parsed state + web setup pages, plus a few helpers for the UI."""
    connection_changed = Signal(bool, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.telnet = TelnetClient(self)
        self.state = ReceiverState(self)
        self.web = WebSetupClient(self)
        self.local: dict[str, str] = {}          # values only this app remembers
        self.telnet.line_received.connect(self.state.feed)
        self.telnet.connection_changed.connect(self._on_conn)
        self.host = ""
        self.port = 23
        self.connected = False
        # keep the status fresh even if an event is missed
        self._poll = QTimer(self)
        self._poll.timeout.connect(self._poll_tick)
        self._poll.start(15000)

    # ------------------------------------------------------------ connection
    def connect_to(self, host: str, port: int = 23) -> None:
        self.host, self.port = host.strip(), int(port or 23)
        self.state.clear()
        self.web.set_host(self.host)
        self.telnet.connect_to(self.host, self.port)

    def _on_conn(self, ok: bool, text: str) -> None:
        self.connected = ok
        self.connection_changed.emit(ok, text)
        if ok:
            self.refresh()

    def refresh(self) -> None:
        self.telnet.send_many(MAIN_QUERIES)

    def _poll_tick(self) -> None:
        if self.connected:
            q = ["PW?", "MV?", "MU?", "SI?", "MS?"]
            for z in self.state.zones:
                q += [f"{z}?", f"{z}MU?"]
            self.telnet.send_many(q)

    # ---------------------------------------------------------------- zones
    def zone_volume(self, zone: str) -> float | None:
        return decode_half(self.state.get(f"{zone}MV"))

    def set_zone_volume(self, zone: str, value: float) -> None:
        value = max(0.0, min(98.0, round(value * 2) / 2))
        self.send(f"{zone}{encode_half(value)}")

    # ------------------------------------------------------------- commands
    def send(self, cmd: str) -> None:
        self.telnet.send(cmd)

    def set_volume(self, value: float) -> None:
        """value on the 0-98 scale, 0.5 steps."""
        limit = self.volume_limit()
        value = max(0.0, min(float(limit), round(value * 2) / 2))
        whole = int(value)
        raw = f"{whole:02d}" if value == whole else f"{whole:02d}5"
        self.send(f"MV{raw}")

    def volume(self) -> float | None:
        return decode_half(self.state.get("MV"))

    def volume_limit(self) -> float:
        v = decode_half(self.state.get("MVMAX "))
        return v if v is not None else 98.0

    def web_value(self, section: str, type_: int, path: str):
        root = self.web.pages.get((section, type_))
        if root is None:
            return None
        el = root if path == "." else root.find(path)
        return el

    def web_set(self, section: str, type_: int, tags: list[str], value: str,
                attrs: dict | None = None) -> None:
        self.web.set_value(section, type_, xml_wrap(tags, value, attrs))


def decode_half(raw: str | None) -> float | None:
    """'40' -> 40.0, '405' -> 40.5 (Denon's half-step notation)."""
    if raw is None:
        return None
    raw = raw.strip()
    if not raw.isdigit():
        return None
    if len(raw) == 3:
        return int(raw[:2]) + 0.5
    return float(int(raw))


def encode_half(value: float) -> str:
    value = round(value * 2) / 2
    whole = int(value)
    return f"{whole:02d}" if value == whole else f"{whole:02d}5"
