"""Доменная модель и разбор телеметрического пакета."""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass
from datetime import datetime, timezone

from tlm.crc import crc16_ccitt

# константы из таблички
SYNC_MARKER = 0x12345678
PACKET_SIZE_ON_WIRE = 25
PACKET_SIZE_FULL = 26
PAYLOAD_CRC_OFFSET = 24


@dataclass
class TelemetryPacket:
    sync_marker: int
    packet_counter: int
    timestamp_unix: float
    payload_value: float
    crc_received: int
    crc_calculated: int
    raw_bytes: bytes
    sync_marker_valid: bool
    checksum_valid: bool

    @property
    def is_valid(self) -> bool:
        return self.sync_marker_valid and self.checksum_valid

    @property
    def timestamp_utc(self) -> datetime | None:
        """None — если unix-время не конвертируется (бывает у битых пакетов java-клиента)."""
        if not math.isfinite(self.timestamp_unix):
            return None
        try:
            return datetime.fromtimestamp(self.timestamp_unix, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None

    def format_timestamp(self) -> str:
        timestamp = self.timestamp_utc
        if timestamp is not None:
            return timestamp.strftime("%Y-%m-%d %H:%M:%S")
        return f"{self.timestamp_unix:.6e} (raw)"

    @property
    def status_message(self) -> str:
        if self.is_valid:
            return "OK"

        errors = []
        if not self.sync_marker_valid:
            errors.append("синхромаркер")
        if not self.checksum_valid:
            errors.append("CRC")
        return "Ошибка: " + ", ".join(errors)


def parse_packet(data: bytes) -> TelemetryPacket | None:
    """Разбирает UDP-пayload в TelemetryPacket. None — если данных мало."""
    if len(data) < PACKET_SIZE_ON_WIRE:
        return None

    sync_marker, packet_counter = struct.unpack_from("<II", data, 0)
    try:
        timestamp_unix, payload_value = struct.unpack_from("<dd", data, 8)
    except struct.error:
        return None

    crc_calculated = crc16_ccitt(data, 0, PAYLOAD_CRC_OFFSET)

    # java-клиент шлёт 25 байт — crc только младший байт
    if len(data) >= PACKET_SIZE_FULL:
        crc_received = struct.unpack_from("<H", data, PAYLOAD_CRC_OFFSET)[0]
        checksum_valid = crc_calculated == crc_received
    else:
        crc_received = data[PAYLOAD_CRC_OFFSET]
        checksum_valid = (crc_calculated & 0xFF) == crc_received

    sync_marker_valid = sync_marker == SYNC_MARKER

    return TelemetryPacket(
        sync_marker=sync_marker,
        packet_counter=packet_counter,
        timestamp_unix=timestamp_unix,
        payload_value=payload_value,
        crc_received=crc_received,
        crc_calculated=crc_calculated,
        raw_bytes=bytes(data[:PACKET_SIZE_ON_WIRE]),
        sync_marker_valid=sync_marker_valid,
        checksum_valid=checksum_valid,
    )
