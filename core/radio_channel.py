"""
Modulo de Simulacion de Canal Radioelectrico Tactico (ECCM / EW).

Modela la propagacion de senales en el espectro tactico (2.4 GHz ISM),
ruido termico AWGN, atenuacion en espacio libre, inyeccion de interferencias
y analisis espectral PSD (Power Spectral Density / FFT).
"""

from __future__ import annotations

import hmac
import hashlib
import math
import zlib
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import signal


SHARED_TACTICAL_SECRET: bytes = b"ECCM-TACTICAL-KEY-DELTA-9"


@dataclass
class TelemetryPacket:
    """Trama estructurada de telemetria tactica con autenticacion HMAC-SHA256."""

    packet_id: int
    timestamp: float
    channel_id: int
    frequency_mhz: float
    latitude: float
    longitude: float
    altitude: float
    velocity_mps: float
    payload_hash: str
    hmac_token: str
    crc: int
    is_corrupted: bool = False
    is_spoofed: bool = False
    auth_valid: bool = True

    def to_dict(self) -> Dict[str, object]:
        return {
            "packet_id": self.packet_id,
            "timestamp": round(self.timestamp, 4),
            "channel_id": self.channel_id,
            "frequency_mhz": self.frequency_mhz,
            "latitude": round(self.latitude, 6),
            "longitude": round(self.longitude, 6),
            "altitude": round(self.altitude, 2),
            "velocity_mps": round(self.velocity_mps, 2),
            "hmac_token": self.hmac_token[:8] + "...",
            "auth_valid": self.auth_valid,
            "is_corrupted": self.is_corrupted,
            "is_spoofed": self.is_spoofed,
        }


@dataclass
class ChannelState:
    """Estado fisico y espectral instantaneo del canal de comunicaciones."""

    channel_id: int
    frequency_mhz: float
    snr_db: float
    rx_signal_power_dbm: float
    total_noise_power_dbm: float
    signal_waveform: np.ndarray
    noise_waveform: np.ndarray
    composite_waveform: np.ndarray
    fft_freqs_khz: np.ndarray
    fft_psd_db: np.ndarray
    packet: Optional[TelemetryPacket] = None
    packet_received: bool = False
    status_label: str = "NOMINAL"


class RadioChannel:
    """
    Simulador de Canal Inalambrico Tactico para Evaluacion de Guerra Electronica.
    
    Gestiona una cuadrícula de 6 canales en la banda ISM de 2.4 GHz,
    atenuacion por distancia, ruido AWGN y sintesis espectral de alta resolucion.
    """

    CHANNEL_FREQUENCIES_MHZ: Dict[int, float] = {
        1: 2412.0,
        2: 2422.0,
        3: 2432.0,
        4: 2442.0,
        5: 2452.0,
        6: 2462.0,
    }

    def __init__(
        self,
        sampling_rate_hz: int = 20000,
        samples_per_symbol: int = 500,
        noise_floor_dbm: float = -95.0,
        nominal_path_loss_db: float = 35.0,
    ) -> None:
        """
        Inicializa las constantes fisicas del enlace.

        :param sampling_rate_hz: Tasa de muestreo digital (Hz).
        :param samples_per_symbol: Numero de muestras por trama.
        :param noise_floor_dbm: Potencia del piso de ruido termico.
        :param nominal_path_loss_db: Perdida de propagacion en espacio libre.
        """
        self.sampling_rate_hz: int = sampling_rate_hz
        self.n_samples: int = samples_per_symbol
        self.noise_floor_dbm: float = noise_floor_dbm
        self.nominal_path_loss_db: float = nominal_path_loss_db
        self.time_vector: np.ndarray = np.linspace(
            0, self.n_samples / self.sampling_rate_hz, self.n_samples, endpoint=False
        )

    def get_channel_frequency(self, channel_id: int) -> float:
        """Devuelve la frecuencia central del canal en MHz."""
        return self.CHANNEL_FREQUENCIES_MHZ.get(channel_id, 2412.0)

    @staticmethod
    def dbm_to_watts(power_dbm: float) -> float:
        """Conversion logaritmica a potencia lineal en vatios."""
        return 1e-3 * (10.0 ** (power_dbm / 10.0))

    @staticmethod
    def watts_to_dbm(power_watts: float) -> float:
        """Conversion lineal a escala logaritmica dBm."""
        if power_watts <= 1e-15:
            return -150.0
        return 10.0 * math.log10(power_watts / 1e-3)

    def generate_awgn(self, noise_power_dbm: float) -> np.ndarray:
        """Genera muestras de ruido blanco gaussiano aditivo (AWGN)."""
        noise_variance = self.dbm_to_watts(noise_power_dbm)
        std_dev = math.sqrt(noise_variance)
        return np.random.normal(0.0, std_dev, self.n_samples)

    def generate_carrier_signal(
        self, channel_id: int, power_dbm: float, phase_rad: float = 0.0
    ) -> np.ndarray:
        """
        Sintetiza la forma de onda portadora trasladada a frecuencia intermedia (FI).
        """
        f_intermediate_hz = 1000.0 * channel_id
        amplitude = math.sqrt(2.0 * self.dbm_to_watts(power_dbm))
        signal_wave = amplitude * np.cos(
            2.0 * np.pi * f_intermediate_hz * self.time_vector + phase_rad
        )
        window = np.hanning(self.n_samples)
        return signal_wave * window

    def propagate(
        self,
        packet: Optional[TelemetryPacket],
        tx_power_dbm: float,
        active_channel: int,
        jammer_waveform: Optional[np.ndarray] = None,
        jammer_power_dbm: Optional[float] = None,
        spoofer_packet: Optional[TelemetryPacket] = None,
    ) -> ChannelState:
        """
        Calcula la propagacion electromagnetica, interferencias y recepcion de trama.

        :param packet: Paquete de telemetria emitido por el transmisor aliado.
        :param tx_power_dbm: Potencia nominal de emision.
        :param active_channel: Canal sintonizado en el receptor.
        :param jammer_waveform: Senal de interferencia inyectada.
        :param jammer_power_dbm: Potencia del perturbador.
        :param spoofer_packet: Trama generada por el atacante.
        :return: ChannelState con parametros medidos.
        """
        rx_signal_power_dbm = tx_power_dbm - self.nominal_path_loss_db
        rx_signal_power_watts = self.dbm_to_watts(rx_signal_power_dbm)

        signal_waveform = self.generate_carrier_signal(active_channel, rx_signal_power_dbm)
        noise_waveform = self.generate_awgn(self.noise_floor_dbm)
        total_noise_power_watts = self.dbm_to_watts(self.noise_floor_dbm)

        if jammer_waveform is not None and jammer_power_dbm is not None:
            noise_waveform = noise_waveform + jammer_waveform
            total_noise_power_watts += self.dbm_to_watts(jammer_power_dbm)

        composite_waveform = signal_waveform + noise_waveform
        total_noise_power_dbm = self.watts_to_dbm(total_noise_power_watts)
        snr_linear = rx_signal_power_watts / max(total_noise_power_watts, 1e-15)
        snr_db = 10.0 * math.log10(snr_linear)

        # Densidad Espectral de Potencia (Welch)
        freqs, psd = signal.welch(
            composite_waveform,
            fs=self.sampling_rate_hz,
            nperseg=min(256, self.n_samples),
            scaling="density",
        )
        freqs_khz = freqs / 1000.0
        psd_db = 10.0 * np.log10(np.maximum(psd, 1e-15))

        delivered_packet: Optional[TelemetryPacket] = None
        status_label = "NOMINAL"

        # Umbral fisico de colapso de modulacion por ruido (3.0 dB)
        if snr_db < 3.0:
            status_label = "JAMMING_COLLAPSE"
            if packet is not None:
                delivered_packet = TelemetryPacket(
                    packet_id=packet.packet_id,
                    timestamp=packet.timestamp,
                    channel_id=packet.channel_id,
                    frequency_mhz=packet.frequency_mhz,
                    latitude=packet.latitude,
                    longitude=packet.longitude,
                    altitude=packet.altitude,
                    velocity_mps=packet.velocity_mps,
                    payload_hash=packet.payload_hash,
                    hmac_token=packet.hmac_token,
                    crc=packet.crc ^ 0xFFFFFFFF,
                    is_corrupted=True,
                    is_spoofed=False,
                    auth_valid=False,
                )
        elif spoofer_packet is not None:
            status_label = "SPOOFING_INJECTED"
            delivered_packet = spoofer_packet
        else:
            delivered_packet = packet

        return ChannelState(
            channel_id=active_channel,
            frequency_mhz=self.get_channel_frequency(active_channel),
            snr_db=round(snr_db, 2),
            rx_signal_power_dbm=round(rx_signal_power_dbm, 2),
            total_noise_power_dbm=round(total_noise_power_dbm, 2),
            signal_waveform=signal_waveform,
            noise_waveform=noise_waveform,
            composite_waveform=composite_waveform,
            fft_freqs_khz=freqs_khz,
            fft_psd_db=psd_db,
            packet=delivered_packet,
            packet_received=delivered_packet is not None and not delivered_packet.is_corrupted,
            status_label=status_label,
        )
