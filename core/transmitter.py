"""
Modulo del Nodo Emisor Tactico (Transmitter) con Criptografia HMAC y PRNG.

Simula la plataforma aliada en mision que genera telemetria, autentica las tramas
mediante HMAC-SHA256 y conmuta canales bajo secuencias pseudoaleatorias sincronizadas.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import time
import zlib
from typing import List, Tuple

from core.radio_channel import RadioChannel, TelemetryPacket, SHARED_TACTICAL_SECRET


class TacticalTransmitter:
    """
    Nodo Emisor Tactico con autenticacion HMAC y soporte de salto PRNG.
    """

    def __init__(
        self,
        initial_channel: int = 1,
        tx_power_dbm: float = 23.0,
        base_latitude: float = 4.609710,
        base_longitude: float = -74.081750,
        base_altitude_m: float = 120.0,
        cruising_speed_mps: float = 22.0,
    ) -> None:
        """
        Inicializa los parametros cinemáticos y de enlace del transmisor.
        """
        self.current_channel: int = initial_channel
        self.tx_power_dbm: float = tx_power_dbm
        self.packet_counter: int = 0
        self.start_time: float = time.time()
        
        self.current_lat: float = base_latitude
        self.current_lon: float = base_longitude
        self.current_alt: float = base_altitude_m
        self.cruising_speed: float = cruising_speed_mps
        self.heading_rad: float = 0.785398
        
        self.transmission_log: List[TelemetryPacket] = []

    def set_channel(self, channel_id: int) -> None:
        """Sintoniza la frecuencia de transmision a un canal especifico (1-6)."""
        if channel_id in RadioChannel.CHANNEL_FREQUENCIES_MHZ:
            self.current_channel = channel_id

    def update_kinematics(self, delta_time_s: float = 1.0) -> Tuple[float, float, float, float]:
        """Avanza la posicion del vector cinemático respetando dinamica de vuelo."""
        self.heading_rad += 0.05 * delta_time_s
        distance_meters = self.cruising_speed * delta_time_s
        dx = distance_meters * math.cos(self.heading_rad)
        dy = distance_meters * math.sin(self.heading_rad)

        delta_lat = dy / 111111.0
        delta_lon = dx / (111111.0 * math.cos(math.radians(self.current_lat)))
        
        self.current_lat += delta_lat
        self.current_lon += delta_lon
        self.current_alt += 0.5 * math.sin(self.packet_counter * 0.2)
        
        return self.current_lat, self.current_lon, self.current_alt, self.cruising_speed

    @staticmethod
    def generate_hmac_token(payload_bytes: bytes) -> str:
        """Genera firma criptografica HMAC-SHA256 con el secreto compartido."""
        return hmac.new(SHARED_TACTICAL_SECRET, payload_bytes, hashlib.sha256).hexdigest()

    def build_packet(self, custom_timestamp: float | None = None) -> TelemetryPacket:
        """
        Ensambla y autentica una trama de telemetria completa.
        """
        self.packet_counter += 1
        pkt_time = custom_timestamp if custom_timestamp is not None else (time.time() - self.start_time)
        lat, lon, alt, speed = self.update_kinematics(delta_time_s=1.0)

        payload_repr = (
            f"ID:{self.packet_counter}|T:{pkt_time:.3f}|LAT:{lat:.6f}|LON:{lon:.6f}|"
            f"ALT:{alt:.2f}|V:{speed:.2f}|CH:{self.current_channel}"
        )
        payload_bytes = payload_repr.encode("utf-8")
        
        payload_hash = hashlib.sha256(payload_bytes).hexdigest()[:16]
        hmac_token = self.generate_hmac_token(payload_bytes)
        crc_val = zlib.crc32(payload_bytes) & 0xFFFFFFFF

        freq_mhz = RadioChannel.CHANNEL_FREQUENCIES_MHZ.get(self.current_channel, 2412.0)

        packet = TelemetryPacket(
            packet_id=self.packet_counter,
            timestamp=pkt_time,
            channel_id=self.current_channel,
            frequency_mhz=freq_mhz,
            latitude=lat,
            longitude=lon,
            altitude=alt,
            velocity_mps=speed,
            payload_hash=payload_hash,
            hmac_token=hmac_token,
            crc=crc_val,
            is_corrupted=False,
            is_spoofed=False,
            auth_valid=True,
        )

        self.transmission_log.append(packet)
        if len(self.transmission_log) > 200:
            self.transmission_log.pop(0)

        return packet
