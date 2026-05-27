"""UDP-приёмник — слой инфраструктуры, отделён от GUI."""

from __future__ import annotations

import socket
from enum import Enum, auto

from PyQt6.QtCore import QObject, pyqtSignal as Signal

from tlm.packet import TelemetryPacket, parse_packet


class ReceiverState(Enum):
    STOPPED = auto()
    RUNNING = auto()
    PAUSED = auto()


class UdpReceiver(QObject):
    """Слушает UDP-порт и отдаёт распарсенные пакеты через сигналы Qt."""

    packet_received = Signal(object)
    state_changed = Signal(object)
    error_occurred = Signal(str)

    def __init__(self, port: int = 15000, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._port = port
        self._socket: socket.socket | None = None
        self._state = ReceiverState.STOPPED

    @property
    def state(self) -> ReceiverState:
        return self._state

    @property
    def port(self) -> int:
        return self._port

    def start(self, port: int | None = None) -> None:
        if self._state == ReceiverState.RUNNING:
            return

        if port is not None:
            self._port = port

        if self._socket is None:
            socket_instance = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            socket_instance.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                socket_instance.bind(("", self._port))
            except OSError as error:
                socket_instance.close()
                self.error_occurred.emit(f"Не удалось открыть порт {self._port}: {error}")
                return

            # неблокирующий режим — poll() вызывается из QTimer, gui не виснет
            socket_instance.setblocking(False)
            self._socket = socket_instance

        self._set_state(ReceiverState.RUNNING)

    def pause(self) -> None:
        if self._state == ReceiverState.RUNNING:
            self._set_state(ReceiverState.PAUSED)

    def resume(self) -> None:
        if self._state == ReceiverState.PAUSED:
            self._set_state(ReceiverState.RUNNING)

    def stop(self) -> None:
        if self._socket is not None:
            self._socket.close()
            self._socket = None
        self._set_state(ReceiverState.STOPPED)

    def poll(self) -> None:
        """Вычитывает все доступные датаграммы за один вызов."""
        if self._state != ReceiverState.RUNNING or self._socket is None:
            return

        while True:
            try:
                raw_data, _sender_address = self._socket.recvfrom(4096)
            except BlockingIOError:
                break
            except OSError as error:
                self.error_occurred.emit(f"Ошибка приёма UDP: {error}")
                self.stop()
                break

            try:
                packet = parse_packet(raw_data)
            except Exception:
                continue

            if packet is not None:
                self.packet_received.emit(packet)

    def _set_state(self, new_state: ReceiverState) -> None:
        if self._state != new_state:
            self._state = new_state
            self.state_changed.emit(new_state)
