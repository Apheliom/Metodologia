"""
Módulo de Guerra Electrónica: Perturbador Radioeléctrico (Electronic Jammer).

Genera emisiones de interferencia hostil para saturar el receptor táctico,
degradar la relación señal-ruido (SNR) e inducir denegación de servicio (DoS)
en el espectro inalámbrico.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

import numpy as np


class ElectronicJammer:
    """
    Sistema de Guerra Electrónica (EW) para ataque de Jamming Activo.
    
    Soporta modalidades:
    - SPOT: Interferencia concentrada de alta densidad en un solo canal.
    - BARRAGE: Ruido de banda ancha repartido en canales contiguos.
    - PULSED: Ráfagas intermitentes de alta potencia.
    """

    def __init__(
        self,
        target_channel: int = 1,
        power_dbm: float = 40.0,  # 10 W de potencia de emisión EW
        mode: str = "SPOT",
    ) -> None:
        """
        Inicializa el perturbador táctico.

        :param target_channel: Canal objetivo de la interferencia (1 a 6).
        :param power_dbm: Potencia del transmisor de perturbación.
        :param mode: Modo de ataque ('SPOT', 'BARRAGE', 'PULSED').
        """
        self.target_channel: int = target_channel
        self.power_dbm: float = power_dbm
        self.mode: str = mode
        self.is_active: bool = False
        self.pulse_counter: int = 0

    def activate(
        self,
        target_channel: Optional[int] = None,
        power_dbm: Optional[float] = None,
        mode: Optional[str] = None,
    ) -> None:
        """Activa el sistema de perturbación con parámetros configurables en caliente."""
        if target_channel is not None:
            self.target_channel = target_channel
        if power_dbm is not None:
            self.power_dbm = power_dbm
        if mode is not None:
            self.mode = mode
        self.is_active = True

    def deactivate(self) -> None:
        """Desconecta la emisión de interferencia."""
        self.is_active = False

    def generate_interference(
        self,
        current_rx_channel: int,
        sampling_rate_hz: int,
        n_samples: int,
    ) -> Tuple[Optional[np.ndarray], Optional[float]]:
        """
        Sintetiza la onda de interferencia recibida en el canal activo del transceptor.

        :param current_rx_channel: Canal en el que está escuchando actualmente la radio defensiva.
        :param sampling_rate_hz: Tasa de muestreo digital.
        :param n_samples: Número de muestras temporales.
        :return: Tupla con (forma de onda de interferencia, potencia recibida en dBm).
        """
        if not self.is_active:
            return None, None

        self.pulse_counter += 1

        # Modo PULSED: Sólo interfiere en ciclos alternados (50% duty cycle)
        if self.mode == "PULSED" and (self.pulse_counter % 2 == 0):
            return None, None

        # Evaluación de atenuación si el receptor no está en el canal objetivo
        channel_delta = abs(current_rx_channel - self.target_channel)

        effective_power_dbm = self.power_dbm

        if self.mode == "SPOT":
            if channel_delta == 0:
                # Impacto directo total en la frecuencia objetivo
                pass
            elif channel_delta == 1:
                # Aislamiento de filtro pasa-banda en canal adyacente (-65 dB)
                effective_power_dbm -= 65.0
            else:
                # Completamente fuera de banda: canal despejado
                return None, None

        elif self.mode == "BARRAGE":
            # Perturbación de barrido que abarca el canal objetivo y adyacentes inmediatos (±1)
            if channel_delta == 0:
                effective_power_dbm -= 4.0
            elif channel_delta == 1:
                effective_power_dbm -= 8.0
            else:
                # Fuera del ancho de barrido
                return None, None

        elif self.mode == "PULSED":
            if channel_delta == 0:
                effective_power_dbm += 3.0  # Ráfagas con potencia de pico aumentada
            else:
                return None, None

        # Si la interferencia decae por debajo de -100 dBm, su efecto es despreciable
        if effective_power_dbm < -100.0:
            return None, None

        # Síntesis temporal de ruido de interferencia modulado en FI
        # Potencia en vatios
        p_watts = 1e-3 * (10.0 ** (effective_power_dbm / 10.0))
        noise_std = math.sqrt(p_watts)

        # Base de ruido blanco gaussiano
        base_noise = np.random.normal(0.0, noise_std, n_samples)

        # Modulación espectral hacia la FI del canal de perturbación
        time_vector = np.linspace(0, n_samples / sampling_rate_hz, n_samples, endpoint=False)
        f_center_jam = 1000.0 * self.target_channel
        carrier = np.cos(2.0 * np.pi * f_center_jam * time_vector)

        # Forma de onda de Jamming compuesta
        jamming_waveform = base_noise * (1.0 + 0.5 * carrier)

        return jamming_waveform, effective_power_dbm
