"""Telnet (TCP port 23) connection to a Denon / Marantz receiver.

Protocol (Denon "AVR control protocol"):
  * every command and every answer is ASCII text ending with a carriage return (0x0D)
  * commands must be at least 50 ms apart; after PWON wait about 1 s
  * "XX?" asks for the current value; the receiver also sends changes on its own
  * the receiver accepts only ONE telnet connection at a time
"""
from __future__ import annotations

from collections import deque

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QAbstractSocket, QTcpSocket

COMMAND_GAP_MS = 70          # a little above the 50 ms the protocol asks for
POWER_ON_GAP_MS = 1100       # the protocol asks for 1 s after PWON
RECONNECT_MS = 4000


class TelnetClient(QObject):
    line_received = Signal(str)
    connection_changed = Signal(bool, str)   # connected?, human readable status

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._sock = QTcpSocket(self)
        self._sock.connected.connect(self._on_connected)
        self._sock.disconnected.connect(self._on_disconnected)
        self._sock.readyRead.connect(self._on_ready_read)
        self._sock.errorOccurred.connect(self._on_error)
        self._buffer = b""
        self._queue: deque[str] = deque()
        self._send_timer = QTimer(self)
        self._send_timer.setSingleShot(True)
        self._send_timer.timeout.connect(self._send_next)
        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setSingleShot(True)
        self._reconnect_timer.timeout.connect(self._reconnect)
        self.host = ""
        self.port = 23
        self._wanted = False

    # ----------------------------------------------------------------- public
    @property
    def is_connected(self) -> bool:
        return self._sock.state() == QAbstractSocket.SocketState.ConnectedState

    def connect_to(self, host: str, port: int = 23) -> None:
        self.host, self.port = host.strip(), int(port)
        self._wanted = True
        self._queue.clear()
        self._sock.abort()
        self._buffer = b""
        if not self.host:
            self.connection_changed.emit(False, "No IP address")
            return
        self.connection_changed.emit(False, f"Connecting to {self.host}:{self.port} ...")
        self._sock.connectToHost(self.host, self.port)

    def disconnect_from(self) -> None:
        self._wanted = False
        self._reconnect_timer.stop()
        self._queue.clear()
        self._sock.disconnectFromHost()

    def send(self, command: str) -> None:
        """Queue one command (without the trailing CR)."""
        command = command.strip("\r\n")
        if not command:
            return
        self._queue.append(command)
        if not self._send_timer.isActive():
            self._send_timer.start(0)

    def send_many(self, commands) -> None:
        for c in commands:
            self.send(c)

    # ---------------------------------------------------------------- private
    def _send_next(self) -> None:
        if not self._queue:
            return
        if not self.is_connected:
            return  # stays queued until the connection is back
        cmd = self._queue.popleft()
        self._sock.write(cmd.encode("ascii", "replace") + b"\r")
        gap = POWER_ON_GAP_MS if cmd in ("PWON", "ZMON") else COMMAND_GAP_MS
        if self._queue:
            self._send_timer.start(gap)

    def _on_connected(self) -> None:
        self.connection_changed.emit(True, f"Connected to {self.host}")
        if self._queue:
            self._send_timer.start(0)

    def _on_disconnected(self) -> None:
        self.connection_changed.emit(False, "Disconnected")
        if self._wanted:
            self._reconnect_timer.start(RECONNECT_MS)

    def _on_error(self, _err) -> None:
        msg = self._sock.errorString()
        self.connection_changed.emit(False, f"Connection problem: {msg}")
        if self._wanted and not self._reconnect_timer.isActive():
            self._reconnect_timer.start(RECONNECT_MS)

    def _reconnect(self) -> None:
        if self._wanted and not self.is_connected and self.host:
            self._sock.abort()
            self._sock.connectToHost(self.host, self.port)

    def _on_ready_read(self) -> None:
        self._buffer += bytes(self._sock.readAll())
        while b"\r" in self._buffer:
            raw, self._buffer = self._buffer.split(b"\r", 1)
            text = raw.decode("utf-8", "replace").strip("\n").rstrip()
            if text:
                self.line_received.emit(text)
