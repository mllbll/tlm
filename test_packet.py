#!/usr/bin/env python3
"""Проверка разбора пакетов и CRC."""

from __future__ import annotations

import math
import struct
import time

from tlm.crc import crc16_ccitt
from tlm.packet import SYNC_MARKER, parse_packet


def test_valid_packet() -> None:
    packet_counter = 42
    timestamp_unix = time.time()
    payload_value = math.sin(3.0)

    packet_body = struct.pack("<IIdd", SYNC_MARKER, packet_counter, timestamp_unix, payload_value)
    checksum = crc16_ccitt(packet_body)
    wire_bytes = (packet_body + struct.pack("<H", checksum))[:25]

    packet = parse_packet(wire_bytes)
    assert packet is not None
    assert packet.is_valid
    assert packet.packet_counter == packet_counter
    assert abs(packet.payload_value - payload_value) < 1e-9


def test_invalid_sync_marker() -> None:
    packet_body = struct.pack("<IIdd", SYNC_MARKER, 1, time.time(), 0.5)
    wire_bytes = bytearray((packet_body + struct.pack("<H", crc16_ccitt(packet_body)))[:25])
    struct.pack_into("<I", wire_bytes, 0, 0xDEADBEEF)

    packet = parse_packet(bytes(wire_bytes))
    assert packet is not None
    assert not packet.sync_marker_valid


def test_invalid_checksum() -> None:
    packet_body = struct.pack("<IIdd", SYNC_MARKER, 1, time.time(), 0.5)
    wire_bytes = bytearray((packet_body + struct.pack("<H", crc16_ccitt(packet_body)))[:25])
    wire_bytes[24] ^= 0xFF

    packet = parse_packet(bytes(wire_bytes))
    assert packet is not None
    assert not packet.checksum_valid


def test_invalid_timestamp() -> None:
    packet_body = struct.pack("<IIdd", SYNC_MARKER, 1, 1e30, 0.5)
    wire_bytes = (packet_body + struct.pack("<H", crc16_ccitt(packet_body)))[:25]

    packet = parse_packet(wire_bytes)
    assert packet is not None
    assert packet.timestamp_utc is None
    assert "(raw)" in packet.format_timestamp()


if __name__ == "__main__":
    test_valid_packet()
    test_invalid_sync_marker()
    test_invalid_checksum()
    test_invalid_timestamp()
    print("Все тесты пройдены.")
