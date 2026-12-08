"""Find Denon / Marantz receivers on the local network.

First SSDP (UPnP discovery). If nothing answers (a firewall often drops the UDP replies),
fall back to a quick scan of the local /24 networks for hosts that have both the Denon
UPnP port 60006 and the telnet control port 23 open."""
from __future__ import annotations

import re

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import (QAbstractSocket, QHostAddress, QNetworkInterface, QTcpSocket,
                               QUdpSocket)

SSDP_ADDR = QHostAddress("239.255.255.250")
SSDP_PORT = 1900
SEARCH_TARGETS = [
    "urn:schemas-denon-com:device:ACT-Denon:1",
    "urn:schemas-upnp-org:device:MediaRenderer:1",
    "ssdp:all",
]
SCAN_PORTS = (60006, 23)
SCAN_TIMEOUT_MS = 1500


def local_prefixes() -> list[str]:
    """'192.168.2.' style prefixes of the PC's private IPv4 networks."""
    out: list[str] = []
    for iface in QNetworkInterface.allInterfaces():
        flags = iface.flags()
        if not (flags & QNetworkInterface.InterfaceFlag.IsUp) or \
                (flags & QNetworkInterface.InterfaceFlag.IsLoopBack):
            continue
        for entry in iface.addressEntries():
            ip = entry.ip()
            if ip.protocol() != QAbstractSocket.NetworkLayerProtocol.IPv4Protocol:
                continue
            s = ip.toString()
            if not (s.startswith("192.168.") or s.startswith("10.") or
                    re.match(r"172\.(1[6-9]|2\d|3[01])\.", s)):
                continue
            prefix = s.rsplit(".", 1)[0] + "."
            if prefix not in out:
                out.append(prefix)
    return out


class Discovery(QObject):
    found = Signal(str, str)        # ip, hint text
    finished = Signal(list)         # list of ips

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._sock = QUdpSocket(self)
        self._sock.readyRead.connect(self._read)
        self._ips: list[str] = []
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._ssdp_done)
        self._probes: list[QTcpSocket] = []
        self._open: dict[str, set[int]] = {}
        self._running = False

    def start(self, seconds: float = 3.0) -> None:
        if self._running:
            return
        self._running = True
        self._ips = []
        if self._sock.state() == QUdpSocket.SocketState.UnconnectedState:
            self._sock.bind(QHostAddress(QHostAddress.SpecialAddress.AnyIPv4), 0)
        for st in SEARCH_TARGETS:
            msg = ("M-SEARCH * HTTP/1.1\r\n"
                   f"HOST: 239.255.255.250:{SSDP_PORT}\r\n"
                   'MAN: "ssdp:discover"\r\nMX: 2\r\n'
                   f"ST: {st}\r\n\r\n")
            self._sock.writeDatagram(msg.encode("ascii"), SSDP_ADDR, SSDP_PORT)
        self._timer.start(int(seconds * 1000))

    def _read(self) -> None:
        while self._sock.hasPendingDatagrams():
            dg = self._sock.receiveDatagram()
            text = bytes(dg.data()).decode("utf-8", "replace")
            ip = dg.senderAddress().toString().replace("::ffff:", "")
            low = text.lower()
            loc = re.search(r"location:\s*(\S+)", text, re.I)
            location = loc.group(1) if loc else ""
            is_avr = (":60006/" in location or "denon" in low or "marantz" in low
                      or "act-denon" in low)
            if is_avr and ip not in self._ips:
                self._ips.append(ip)
                server = re.search(r"server:\s*(.+)", text, re.I)
                self.found.emit(ip, server.group(1).strip() if server else location)

    def _ssdp_done(self) -> None:
        if self._ips:
            self._finish()
        else:
            self._scan()

    # ---------------------------------------------------------- fallback scan
    def _scan(self) -> None:
        self._open = {}
        self._probes = []
        for prefix in local_prefixes():
            for n in range(1, 255):
                ip = f"{prefix}{n}"
                s = QTcpSocket(self)
                s.connected.connect(lambda ip=ip, s=s: self._probe_ok(ip, s))
                s.errorOccurred.connect(lambda _e, s=s: s.abort())
                s.connectToHost(ip, SCAN_PORTS[0])
                self._probes.append(s)
        if not self._probes:
            self._finish()
            return
        QTimer.singleShot(SCAN_TIMEOUT_MS, self._check_second_port)

    def _probe_ok(self, ip: str, s: QTcpSocket) -> None:
        self._open.setdefault(ip, set()).add(s.peerPort())
        s.abort()

    def _check_second_port(self) -> None:
        self._stop_probes()
        hosts = [ip for ip, ports in self._open.items() if SCAN_PORTS[0] in ports]
        if not hosts:
            self._finish()
            return
        for ip in hosts:
            s = QTcpSocket(self)
            s.connected.connect(lambda ip=ip, s=s: self._probe_ok(ip, s))
            s.errorOccurred.connect(lambda _e, s=s: s.abort())
            s.connectToHost(ip, SCAN_PORTS[1])
            self._probes.append(s)
        QTimer.singleShot(SCAN_TIMEOUT_MS, self._scan_done)

    def _scan_done(self) -> None:
        self._stop_probes()
        for ip, ports in sorted(self._open.items(), key=lambda kv: int(kv[0].rsplit(".", 1)[1])):
            if all(p in ports for p in SCAN_PORTS) and ip not in self._ips:
                self._ips.append(ip)
                self.found.emit(ip, "port scan")
        self._finish()

    def _stop_probes(self) -> None:
        for s in self._probes:
            s.blockSignals(True)
            s.abort()
            s.deleteLater()
        self._probes = []

    def _finish(self) -> None:
        self._running = False
        self.finished.emit(list(self._ips))
