#!/usr/bin/env python3
"""Интеграционный тест: UdpReceiver + отправка пакетов."""

from __future__ import annotations

import socket
import struct
import sys
import time

from PyQt6.QtCore import QCoreApplication, QTimer

from tlm.crc import crc16_ccitt
from tlm.receiver import UdpReceiver

TEST_PORT = 15999


def send_test_packet(udp_socket: socket.socket, packet_counter: int) -> None:
    packet_body = struct.pack("<IIdd", 0x12345678, packet_counter, time.time(), 0.5)
    checksum = crc16_ccitt(packet_body)
    wire_bytes = (packet_body + struct.pack("<H", checksum))[:25]
    udp_socket.sendto(wire_bytes, ("127.0.0.1", TEST_PORT))


def main() -> int:
    application = QCoreApplication(sys.argv)
    receiver = UdpReceiver(port=TEST_PORT)
    received_packets = []

    receiver.packet_received.connect(received_packets.append)
    receiver.start()

    sender_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    send_test_packet(sender_socket, 1)
    send_test_packet(sender_socket, 2)

    def check_results() -> None:
        receiver.poll()
        if len(received_packets) >= 2:
            assert all(packet.is_valid for packet in received_packets)
            print("Интеграционный тест пройден.")
            receiver.stop()
            sender_socket.close()
            application.quit()

    poll_timer = QTimer()
    poll_timer.timeout.connect(check_results)
    poll_timer.start(50)

    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
