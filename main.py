#!/usr/bin/env python3
"""PyQt-приложение для отображения UDP-телеметрии."""

from __future__ import annotations

import sys

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from tlm.packet import TelemetryPacket
from tlm.receiver import ReceiverState, UdpReceiver

DEFAULT_UDP_PORT = 15000
MAX_TABLE_ROWS = 200
POLL_INTERVAL_MS = 50


class MainWindow(QMainWindow):
    """Слой представления — только UI и связь с UdpReceiver."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("TLM Viewer")
        self.resize(900, 520)

        self._packets_total = 0
        self._packets_valid = 0
        self._packets_invalid = 0

        self._receiver = UdpReceiver()
        self._receiver.packet_received.connect(self._handle_packet_received)
        self._receiver.state_changed.connect(self._handle_state_changed)
        self._receiver.error_occurred.connect(self._handle_receiver_error)

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(POLL_INTERVAL_MS)
        self._poll_timer.timeout.connect(self._receiver.poll)

        self._build_ui()
        self._start_listening()

    def _build_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        controls_layout = QHBoxLayout()
        controls_layout.addWidget(QLabel("Порт:"))

        self._port_spinbox = QSpinBox()
        self._port_spinbox.setRange(1024, 65535)
        self._port_spinbox.setValue(DEFAULT_UDP_PORT)
        controls_layout.addWidget(self._port_spinbox)

        self._start_button = QPushButton("Старт")
        self._start_button.clicked.connect(self._start_listening)
        controls_layout.addWidget(self._start_button)

        self._pause_button = QPushButton("Пауза")
        self._pause_button.clicked.connect(self._pause_listening)
        controls_layout.addWidget(self._pause_button)

        self._resume_button = QPushButton("Возобновить")
        self._resume_button.clicked.connect(self._resume_listening)
        controls_layout.addWidget(self._resume_button)

        self._stop_button = QPushButton("Стоп")
        self._stop_button.clicked.connect(self._stop_listening)
        controls_layout.addWidget(self._stop_button)

        controls_layout.addStretch()
        main_layout.addLayout(controls_layout)

        self._statistics_label = QLabel("Ожидание данных...")
        main_layout.addWidget(self._statistics_label)

        self._packets_table = QTableWidget(0, 6)
        self._packets_table.setHorizontalHeaderLabels(
            [
                "Счётчик",
                "Время (UTC)",
                "Полезная нагрузка",
                "CRC",
                "Синхромаркер",
                "Статус",
            ]
        )
        header = self._packets_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._packets_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        main_layout.addWidget(self._packets_table)

    def _start_listening(self) -> None:
        self._receiver.stop()
        self._receiver.start(self._port_spinbox.value())

        if self._receiver.state == ReceiverState.RUNNING:
            self._poll_timer.start()
            self._update_controls()

    def _pause_listening(self) -> None:
        self._receiver.pause()
        self._update_controls()

    def _resume_listening(self) -> None:
        self._receiver.resume()
        self._update_controls()

    def _stop_listening(self) -> None:
        self._poll_timer.stop()
        self._receiver.stop()
        self._update_controls()

    def _handle_packet_received(self, packet: TelemetryPacket) -> None:
        try:
            self._append_packet_row(packet)
        except Exception as error:
            # один битый пакет не должен валить всё приложение
            print(f"ошибка отображения пакета: {error}", file=sys.stderr)

    def _append_packet_row(self, packet: TelemetryPacket) -> None:
        self._packets_total += 1
        if packet.is_valid:
            self._packets_valid += 1
        else:
            self._packets_invalid += 1

        self._packets_table.insertRow(0)
        row_values = [
            str(packet.packet_counter),
            packet.format_timestamp(),
            f"{packet.payload_value:.6f}",
            "OK" if packet.checksum_valid else "FAIL",
            f"0x{packet.sync_marker:08X}",
            packet.status_message,
        ]

        for column_index, cell_text in enumerate(row_values):
            table_item = QTableWidgetItem(cell_text)
            table_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if not packet.is_valid:
                table_item.setBackground(QColor(255, 210, 210))
            self._packets_table.setItem(0, column_index, table_item)

        if self._packets_table.rowCount() > MAX_TABLE_ROWS:
            self._packets_table.removeRow(self._packets_table.rowCount() - 1)

        self._update_statistics()

    def _handle_state_changed(self, _state: ReceiverState) -> None:
        self._update_controls()

    def _handle_receiver_error(self, message: str) -> None:
        self._stop_listening()
        QMessageBox.critical(self, "Ошибка", message)

    def _update_controls(self) -> None:
        state = self._receiver.state
        is_stopped = state == ReceiverState.STOPPED
        is_running = state == ReceiverState.RUNNING
        is_paused = state == ReceiverState.PAUSED

        self._port_spinbox.setEnabled(is_stopped)
        self._start_button.setEnabled(is_stopped)
        self._pause_button.setEnabled(is_running)
        self._resume_button.setEnabled(is_paused)
        self._stop_button.setEnabled(not is_stopped)

    def _update_statistics(self) -> None:
        self._statistics_label.setText(
            f"Всего пакетов: {self._packets_total} | "
            f"Корректных: {self._packets_valid} | "
            f"С ошибками: {self._packets_invalid}"
        )

    def closeEvent(self, event) -> None:
        self._stop_listening()
        super().closeEvent(event)


def main() -> int:
    application = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
