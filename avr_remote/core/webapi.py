"""The receiver's own setup web interface (HTTPS, port 10443).

The built-in web page reads settings with
    GET /ajax/<section>/get_config?type=<n>            -> XML
and changes them with
    GET /ajax/<section>/set_config?type=<n>&data=<xml>
where <xml> is the changed value wrapped in its tags, e.g. <Mode>3</Mode>.

The receiver's small web server is fragile: asking for a page the model does not
have can make it stop answering for a while. So requests go out one at a time,
and only pages the receiver lists in its own setup menu are read.
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from collections import deque
from dataclasses import dataclass
from typing import Callable
from urllib.parse import quote

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

WEB_PORT = 10443
TIMEOUT_MS = 9000
GAP_MS = 120

# get_config types per section (from the receiver's own GlobalsServerInterface.js etc.)
SECTION_TYPES = {
    "audio": {"CenterLevelAdjust": 2, "SubwooferLevelAdjust": 3, "SurroundParameter": 4,
              "Restorer": 5, "AudioDelay": 6, "Volume": 7, "BilingualMode": 8, "Audyssey": 9,
              "GraphicEQ": 10, "BassSync": 11, "DialogLevelAdjust": 12, "DACFilter": 13,
              "DiracLive": 14},
    "video": {"PictureAdjust": 2, "HDMISetup": 3, "OutputSettings": 4, "ComponentVideo": 5,
              "AnalogVideoOut": 6, "OnScreenDisplay": 7, "FourKSignalFormat": 8, "TVFormat": 9,
              "FourKEightKSignalFormat": 10, "HDCPSetup": 11, "ScreenSaver": 12, "HDMIScaler": 13},
    "inputs": {"InputAssign": 2, "SourceRename": 3, "HideSource": 4, "SourceLevel": 5,
               "InputSelect": 6},
    "speakers": {"AmpAssign": 2, "SpeakerConfig": 3, "Distances": 4, "Levels": 5,
                 "Crossovers": 6, "Bass": 7, "Subwoofer": 10, "XLROutputAssign": 12,
                 "TactileTransducer": 13},
    "general": {"Language": 2, "ECO": 3, "ZONE2Setup": 4, "ZONE3Setup": 5, "ZONERename": 6,
                "QuickSelectNames": 7,
                "FrontDisplay": 10, "Firmware": 11, "Information": 12, "UsageData": 14,
                "AutoStandby": 17},
}
# Pages read even when the setup menu does not list them by that name.
ALWAYS = {("general", 12), ("general", 14), ("general", 17)}


@dataclass
class _Job:
    url: str
    done: Callable[[bool, bytes], None]


def xml_wrap(tags: list[str], value: str, attrs: dict | None = None) -> str:
    """xml_wrap(["OnScreenDisplay", "Info"], "1") -> <OnScreenDisplay><Info>1</Info></OnScreenDisplay>
    attrs go on the innermost tag."""
    value = (str(value).replace("&", "&amp;").replace('"', "&quot;").replace("'", "&apos;")
             .replace("<", "&lt;").replace(">", "&gt;"))
    out = value
    for i, tag in enumerate(reversed(tags)):
        a = ""
        if i == 0 and attrs:
            a = "".join(f' {k}="{v}"' for k, v in attrs.items())
        out = f"<{tag}{a}>{out}</{tag}>"
    return out


class WebSetupClient(QObject):
    page_loaded = Signal(str, int, object)     # section, type, ElementTree root
    all_loaded = Signal(int)                   # number of pages read
    write_finished = Signal(bool, str)         # ok, message

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.host = ""
        self._nam = QNetworkAccessManager(self)
        self._queue: deque[_Job] = deque()
        self._busy = False
        self._loaded = 0
        self._fresh: set[tuple[str, int]] | None = None     # pages read by a running load_all
        self.pages: dict[tuple[str, int], ET.Element] = {}

    # ----------------------------------------------------------------- public
    def set_host(self, host: str) -> None:
        if host.strip() != self.host:
            self.pages.clear()            # never show another receiver's settings
        self.host = host.strip()

    def load_all(self) -> None:
        """Read the setup menus, then every page they list."""
        if not self.host:
            return
        # old pages stay readable until the new ones are in (no empty setup window meanwhile);
        # pages the receiver no longer lists are dropped at the end
        self._fresh: set[tuple[str, int]] = set()
        self._loaded = 0
        sections = list(SECTION_TYPES)
        pending = {"n": len(sections)}

        def finish(_ok: bool, _d: bytes) -> None:
            for key in [k for k in self.pages if k not in self._fresh]:
                del self.pages[key]
            self._fresh = None
            self.all_loaded.emit(self._loaded)

        def menu_done(section: str):
            def cb(ok: bool, data: bytes):
                if ok:
                    root = _parse(data)
                    if root is not None:
                        self._queue_pages_from_menu(section, root)
                pending["n"] -= 1
                if pending["n"] == 0:
                    for (s, t) in sorted(ALWAYS):
                        self._get_page(s, t)
                    self._enqueue(_Job("", finish))
            return cb

        for s in sections:
            self._enqueue(_Job(self._url(s, "get_config", 1), menu_done(s)))

    def reload_page(self, section: str, type_: int) -> None:
        self._get_page(section, type_)

    def set_value(self, section: str, type_: int, xml: str, reload: bool = True) -> None:
        url = self._url(section, "set_config", type_) + "&data=" + quote(xml, safe="")

        def cb(ok: bool, _d: bytes):
            self.write_finished.emit(ok, "Saved" if ok else "The receiver did not accept the change")
            if reload:
                self._get_page(section, type_)
        self._enqueue(_Job(url, cb))

    # ---------------------------------------------------------------- private
    def _url(self, section: str, op: str, type_: int) -> str:
        # AVR_WEB_BASE (e.g. http://127.0.0.1:18443) points the app at the test simulator
        base = os.environ.get("AVR_WEB_BASE") or f"https://{self.host}:{WEB_PORT}"
        return f"{base}/ajax/{section}/{op}?type={type_}"

    def _queue_pages_from_menu(self, section: str, menu: ET.Element) -> None:
        for child in menu:
            t = SECTION_TYPES.get(section, {}).get(child.tag)
            if t is None:
                continue
            try:
                shown = int((child.text or "1").strip())
            except ValueError:
                shown = 1
            if shown != 1:              # 1 = not on this model
                self._get_page(section, t)

    def _get_page(self, section: str, type_: int) -> None:
        def cb(ok: bool, data: bytes):
            if not ok:
                return
            root = _parse(data)
            if root is not None:
                self.pages[(section, type_)] = root
                if self._fresh is not None:
                    self._fresh.add((section, type_))
                self._loaded += 1
                self.page_loaded.emit(section, type_, root)
        self._enqueue(_Job(self._url(section, "get_config", type_), cb))

    def _enqueue(self, job: _Job) -> None:
        self._queue.append(job)
        if not self._busy:
            self._next()

    def _next(self) -> None:
        if not self._queue:
            self._busy = False
            return
        self._busy = True
        job = self._queue.popleft()
        if not job.url:                       # marker job
            job.done(True, b"")
            QTimer.singleShot(0, self._next)
            return
        req = QNetworkRequest(QUrl(job.url))
        req.setTransferTimeout(TIMEOUT_MS)
        reply = self._nam.get(req)
        reply.sslErrors.connect(lambda _errs, r=reply: r.ignoreSslErrors())   # self-signed cert

        def finished(r: QNetworkReply = reply, j: _Job = job):
            ok = r.error() == QNetworkReply.NetworkError.NoError
            data = bytes(r.readAll()) if ok else b""
            r.deleteLater()
            try:
                j.done(ok, data)
            finally:
                QTimer.singleShot(GAP_MS, self._next)
        reply.finished.connect(finished)


def _parse(data: bytes) -> ET.Element | None:
    try:
        return ET.fromstring(data)
    except ET.ParseError:
        return None
