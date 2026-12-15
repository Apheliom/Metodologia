"""
Modulo de Guerra Electronica: Suplantador de Senales Tacticas (Tactical Spoofer).

Ejecuta ataques de suplantacion de senal (Deception / GPS Spoofing) inyectando
coordenadas falsas y alterando telemetria. Dado que el atacante carece de la
clave simetrica compartida (ECCM Shared Secret), las tramas forjadas portan
tokens HMAC invalidos o caducos.
"""

from __future__ import annotations

import hashlib
import hmac
import time
import zlib
from typing import Optional

from core.radio_channel import TelemetryPacket


ADVERSARY_FAKE_KEY: bytes = b"ADVERSARY-UNKNOWN-KEY-FAKE"


class TacticalSpoofer:
    """
    Simulador de Inyeccion Hostil de Senales y Falsificacion de Coordenadas.
    
    Modalidades:
    - POSITION_JUMP: Salto instantaneo de gran magnitud (+16 km).
    - STEALTH_DRIFT: Desviacion sigilosa incremental.
    - KINEMATIC_EXCESS: Velocidad hipersonica fuera de limites mecanicos.
    """

    def __init__(
        self,
        target_channel: int = 1,
        mode: str = "POSITION_JUMP",
    ) -> None:
        """Inicializa el modulo de suplantacion hostil."""
        self.target_channel: int = target_channel
        self.mode: str = mode
        self.is_active: bool = False
        
        self.drift_accum_lat: float = 0.0
        self.drift_accum_lon: float = 0.0
        self.spoofed_packets_count: int = 0

    def activate(
        self,
        target_channel: Optional[int] = None,
        mode: Optional[str] = None,
    ) -> None:
        """Habilita la emision de senales de suplantacion."""
        if target_channel is not None:
            self.target_channel = target_channel
        if mode is not None:
            self.mode = mode
        self.is_active = True
        self.drift_accum_lat = 0.0
        self.drift_accum_lon = 0.0

    def deactivate(self) -> None:
        """Desconecta la emision hostil."""
        self.is_active = False

    def intercept_and_spoof(
        self,
        current_rx_channel: int,
        legitimate_packet: Optional[TelemetryPacket],
    ) -> Optional[TelemetryPacket]:
        """
        Inyecta trama falseada en el canal bajo ataque sin la clave criptografica valida.
        """
        if not self.is_active or current_rx_channel != self.target_channel:
            return None

        self.spoofed_packets_count += 1

        base_id = legitimate_packet.packet_id if legitimate_packet else self.spoofed_packets_count
        base_t = legitimate_packet.timestamp if legitimate_packet else time.time()
        base_lat = legitimate_packet.latitude if legitimate_packet else 4.609710
        base_lon = legitimate_packet.longitude if legitimate_packet else -74.081750
        base_alt = legitimate_packet.altitude if legitimate_packet else 120.0
        base_vel = legitimate_packet.velocity_mps if legitimate_packet else 22.0
        freq = legitimate_packet.frequency_mhz if legitimate_packet else 2412.0

        spoofed_lat = base_lat
        spoofed_lon = base_lon
        spoofed_alt = base_alt
        spoofed_vel = base_vel

        if self.mode == "POSITION_JUMP":
            spoofed_lat += 0.15
            spoofed_lon -= 0.12
            spoofed_alt += 850.0

        elif self.mode == "STEALTH_DRIFT":
            self.drift_accum_lat += 0.003
            self.drift_accum_lon += 0.002
            spoofed_lat += self.drift_accum_lat
            spoofed_lon += self.drift_accum_lon

        elif self.mode == "KINEMATIC_EXCESS":
            spoofed_vel = 550.0
            spoofed_lat += 0.05
            spoofed_alt = -40.0

        payload_repr = (
            f"ID:{base_id}|T:{base_t:.3f}|LAT:{spoofed_lat:.6f}|LON:{spoofed_lon:.6f}|"
            f"ALT:{spoofed_alt:.2f}|V:{spoofed_vel:.2f}|CH:{current_rx_channel}"
        )
        payload_bytes = payload_repr.encode("utf-8")
        payload_hash = hashlib.sha256(payload_bytes).hexdigest()[:16]

        # El atacante no conoce la clave original; genera firma con clave falsa
        forged_hmac = hmac.new(ADVERSARY_FAKE_KEY, payload_bytes, hashlib.sha256).hexdigest()
        spoofed_crc = zlib.crc32(payload_bytes) & 0xFFFFFFFF

        return TelemetryPacket(
            packet_id=base_id,
            timestamp=base_t,
            channel_id=current_rx_channel,
            frequency_mhz=freq,
            latitude=spoofed_lat,
            longitude=spoofed_lon,
            altitude=spoofed_alt,
            velocity_mps=spoofed_vel,
            payload_hash=payload_hash,
            hmac_token=forged_hmac,
            crc=spoofed_crc,
            is_corrupted=False,
            is_spoofed=True,
            auth_valid=False,
        )
