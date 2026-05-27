#!/usr/bin/env python3
"""Тестовый UDP-отправитель — имитирует java TLMClient."""

from __future__ import annotations

import math
import random
import socket
import struct
import time

from tlm.crc import crc16_ccitt
from tlm.packet import SYNC_MARKER, PACKET_SIZE_ON_WIRE

TARGET_HOST = "127.0.0.1"
TARGET_PORT = 15000
SEND_INTERVAL_SEC = 0.2


def build_telemetry_packet(packet_counter: int, corruption: str | None = None) -> bytes:
    sync_marker = SYNC_MARKER
    if corruption == "sync":
        sync_marker = 0x57849563  # битый маркер, как в java-клиенте

    timestamp_unix = time.time()
    payload_value = math.sin(random.randint(0, 9))

    packet_body = struct.pack("<IIdd", sync_marker, packet_counter, timestamp_unix, payload_value)
    checksum = crc16_ccitt(packet_body)

    if corruption == "crc":
        checksum = 0x1795

    full_packet = packet_body + struct.pack("<H", checksum)
    return full_packet[:PACKET_SIZE_ON_WIRE]


def main() -> None:
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    packet_counter = 0

    print(f"Отправка пакетов на {TARGET_HOST}:{TARGET_PORT} (Ctrl+C для остановки)")

    try:
        while True:
            packet_counter += 1
            corruption_type = None

            random_roll = random.randint(0, 9)
            if random_roll == 0:
                corruption_type = "sync"
            elif random_roll == 1:
                corruption_type = "crc"

            packet_bytes = build_telemetry_packet(packet_counter, corruption_type)
            udp_socket.sendto(packet_bytes, (TARGET_HOST, TARGET_PORT))
            time.sleep(SEND_INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\nОстановлено.")
    finally:
        udp_socket.close()


if __name__ == "__main__":
    main()
