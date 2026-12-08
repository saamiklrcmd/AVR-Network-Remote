"""Keeps the last value the receiver reported for every telnet "key".

A key is a registered command prefix such as "MV", "PSDEH " or "SSLEVFL ".
Every line from the receiver is matched against the longest registered prefix,
so "MVMAX 70" lands on "MVMAX " and "MV19" lands on "MV".
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from .models import CV_CHANNELS

# Prefixes the main window needs. Settings add their own (see settings_defs).
BASE_PREFIXES = [
    "PW", "ZM", "MV", "MVMAX ", "MU", "SI", "MS", "SD", "DC", "SV", "SLP", "STBY", "ECO",
    "SYSMI ", "SYSDA ", "SSINFAISSIG ", "SSINFAISFSV ", "SSINFAISFOR ", "NSFRN ", "OPINFASP ",
    "OPINFINS ", "SSINFFRMAVR ", "CVEND", "SSFUN", "SSSOD", "BTTX ", "DIM ", "MNMEN ",
    "PSSWL2 ", "PSSWL3 ", "PSSWL4 ",
] + [f"CV{code} " for code, _name in CV_CHANNELS]

# Zone 2 / Zone 3 lines that are not power, volume or source ("Z2MUON", "Z2CVFL 50", ...)
ZONE_SUB_PREFIXES = ["MU", "CV", "CS", "PS", "SLP", "STBY", "HPF", "QUICK", "SMART", "HDA"]

# Keys whose answer can be a level or a word ("PSSWL 445" and "PSSWL ON").
FLAG_KEYS = {"PSSWL ", "CVSW ", "PSEFF ", "PSSWL2 ", "PSSWL3 ", "PSSWL4 "}


class ReceiverState(QObject):
    changed = Signal(str, str)          # key, value
    source_names_changed = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.values: dict[str, str] = {}
        self._prefixes: list[str] = []
        # SI code -> name shown on the receiver (renamed sources, e.g. SAT/CBL -> MagentaTV ONE)
        self.source_names: dict[str, str] = {}
        # SI codes the receiver says are in use (SSSOD ... USE)
        self.sources_in_use: list[str] = []
        self._sod_collect: list[str] = []
        # zones that answered ("Z2", "Z3")
        self.zones: list[str] = []
        for p in BASE_PREFIXES:
            self.register(p)

    def register(self, prefix: str) -> None:
        if prefix and prefix not in self._prefixes:
            self._prefixes.append(prefix)
            self._prefixes.sort(key=len, reverse=True)

    def get(self, key: str, default: str | None = None) -> str | None:
        return self.values.get(key, default)

    def clear(self) -> None:
        self.values.clear()
        self.zones = []

    def _set(self, key: str, value: str) -> None:
        self.values[key] = value
        self.changed.emit(key, value)

    def _feed_zone(self, zone: str, body: str) -> None:
        """Zone 2/3 lines. Power, volume and source share the bare prefix, so split them:
        Z2ON / Z2OFF -> "Z2PW", Z245 / Z2455 -> "Z2MV", Z2TUNER / Z2SOURCE -> "Z2SI"."""
        if zone not in self.zones:
            self.zones.append(zone)
            self.zones.sort()
            self._set("ZONES", ",".join(self.zones))
        for sub in ZONE_SUB_PREFIXES:
            if body.startswith(sub):
                rest = body[len(sub):].strip()
                if sub in ("CV", "PS"):            # Z2CVFL 50 -> "Z2CVFL", Z2PSBAS 50 -> "Z2PSBAS"
                    name, _, rest = rest.partition(" ")
                    sub += name
                self._set(f"{zone}{sub}", rest.strip())
                return
        if body in ("ON", "OFF"):
            self._set(f"{zone}PW", body)
        elif body.isdigit():
            self._set(f"{zone}MV", body)
        elif body:
            self._set(f"{zone}SI", body)

    def feed(self, line: str) -> None:
        if line[:2] in ("Z2", "Z3"):
            self._feed_zone(line[:2], line[2:].strip())
            return
        # Source names: "SSFUNSAT/CBL MagentaTV ONE" ... "SSFUN END"
        if line.startswith("SSFUN"):
            body = line[5:]
            if body.strip() == "END":
                self.source_names_changed.emit()
                return
            code, _, name = body.partition(" ")
            if code:
                self.source_names[code] = name.strip() or code
            return
        if line.startswith("SSSOD"):
            body = line[5:]
            if body.strip() == "END":
                self.sources_in_use = list(self._sod_collect)
                self._sod_collect = []
                self.source_names_changed.emit()
                return
            code, _, use = body.partition(" ")
            if use.strip() == "USE" and code not in self._sod_collect:
                self._sod_collect.append(code)
            return
        for p in self._prefixes:
            if line.startswith(p):
                value = line[len(p):].strip()
                if p in FLAG_KEYS and not value[:1].isdigit():
                    p = p + "!"         # e.g. "PSSWL ON" next to the level "PSSWL 445"
                self.values[p] = value
                self.changed.emit(p, value)
                return
        # unknown line: keep it under its own text so nothing is lost
        self.values[line] = ""
