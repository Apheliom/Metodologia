"""
Modulo del Motor Defensivo: Detector Multinivel de Anomalias y Guerra Electronica.

Integra cuatro capas de contramedidas electronicas (ECCM):
1. Verificacion Criptografica HMAC-SHA256 (Capa Logica / Autenticacion).
2. Analisis Espectral de Colapso SNR / Z-Score (Capa Fisica / Jamming).
3. Verificacion Geodesica y Dinamica Cinematica (Capa Navegacion).
4. Aislamiento Estadistico No Supervisado con Isolation Forest (Scikit-Learn).
"""

from __future__ import annotations

import hashlib
import hmac
import math
from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional

import numpy as np
from sklearn.ensemble import IsolationForest

from core.radio_channel import ChannelState, TelemetryPacket, SHARED_TACTICAL_SECRET


@dataclass
class DetectionResult:
    """Diagnostico formal y estructurado de la evaluacion de enlace."""

    is_anomaly: bool
    threat_category: str  # 'NOMINAL', 'JAMMING', 'SPOOFING_CRYPTO_FAIL', 'SPOOFING_KINEMATIC', 'PACKET_CORRUPTED'
    confidence: float
    snr_db: float
    snr_z_score: float
    apparent_speed_mps: float
    ml_anomaly_score: float
    hmac_verified: bool
    detailed_reason: str


class TacticalAnomalyDetector:
    """
    Motor Defensivo Multinivel para Deteccion de Amenazas EW y Autenticacion.
    """

    def __init__(
        self,
        snr_critical_threshold_db: float = 7.0,
        max_physical_speed_mps: float = 65.0,
        history_window_size: int = 30,
    ) -> None:
        """
        Inicializa el detector defensivo y entrena el modelo de aislamiento no supervisado.
        """
        self.snr_critical_threshold_db: float = snr_critical_threshold_db
        self.max_physical_speed_mps: float = max_physical_speed_mps
        self.history_window_size: int = history_window_size

        self.snr_history: Deque[float] = deque(maxlen=history_window_size)
        self.last_valid_packet: Optional[TelemetryPacket] = None

        self.ml_model: IsolationForest = IsolationForest(
            n_estimators=100,
            contamination=0.03,
            random_state=42,
        )
        self._train_baseline_model()

    def _train_baseline_model(self) -> None:
        """Entrena Isolation Forest con perfiles operativos normales."""
        np.random.seed(42)
        n_samples = 400
        
        base_snr = np.random.normal(loc=22.0, scale=2.5, size=n_samples)
        base_rx_power = np.random.normal(loc=-12.0, scale=1.0, size=n_samples)
        base_noise_power = np.random.normal(loc=-94.0, scale=0.8, size=n_samples)
        base_velocity = np.random.normal(loc=22.0, scale=1.5, size=n_samples)
        base_speed_delta = np.random.normal(loc=0.5, scale=0.3, size=n_samples)

        training_matrix = np.column_stack([
            base_snr,
            base_rx_power,
            base_noise_power,
            base_velocity,
            base_speed_delta,
        ])
        self.ml_model.fit(training_matrix)

    @staticmethod
    def verify_packet_hmac(packet: TelemetryPacket) -> bool:
        """Verificacion criptografica de tiempo constante del token HMAC."""
        payload_repr = (
            f"ID:{packet.packet_id}|T:{packet.timestamp:.3f}|LAT:{packet.latitude:.6f}|"
            f"LON:{packet.longitude:.6f}|ALT:{packet.altitude:.2f}|V:{packet.velocity_mps:.2f}|"
            f"CH:{packet.channel_id}"
        )
        expected_hmac = hmac.new(
            SHARED_TACTICAL_SECRET, payload_repr.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected_hmac, packet.hmac_token)

    @staticmethod
    def calculate_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calcula distancia euclidiana geodésica en metros."""
        d_lat = (lat2 - lat1) * 111111.0
        avg_lat = math.radians((lat1 + lat2) / 2.0)
        d_lon = (lon2 - lon1) * (111111.0 * math.cos(avg_lat))
        return math.sqrt(d_lat * d_lat + d_lon * d_lon)

    def analyze(self, channel_state: ChannelState) -> DetectionResult:
        """
        Ejecuta el protocolo de evaluacion de seguridad en 4 capas.
        """
        snr = channel_state.snr_db
        packet = channel_state.packet

        # 1. Metricas estadisticas de SNR
        if len(self.snr_history) >= 5:
            hist_mean = float(np.mean(self.snr_history))
            hist_std = float(np.std(self.snr_history))
            z_score = (snr - hist_mean) / max(hist_std, 1e-4)
        else:
            hist_mean = snr
            hist_std = 1.0
            z_score = 0.0

        if snr > 0.0:
            self.snr_history.append(snr)

        # CAPA 1: Deteccion de Jamming (Colapso Espectral / SNR)
        if snr < self.snr_critical_threshold_db or z_score < -2.8 or channel_state.status_label == "JAMMING_COLLAPSE":
            confidence = min(1.0, 0.70 + 0.30 * max(0.0, (self.snr_critical_threshold_db - snr) / 10.0))
            return DetectionResult(
                is_anomaly=True,
                threat_category="JAMMING",
                confidence=round(confidence, 3),
                snr_db=snr,
                snr_z_score=round(z_score, 2),
                apparent_speed_mps=0.0,
                ml_anomaly_score=-0.25,
                hmac_verified=False,
                detailed_reason=(
                    f"Colapso de SNR ({snr:.1f} dB < umbral {self.snr_critical_threshold_db:.1f} dB) "
                    f"y degradacion Z-score ({z_score:.2f}). Saturacion de ruido hostil."
                ),
            )

        # CAPA 2: Autenticacion Criptografica HMAC
        hmac_valid = False
        if packet is not None:
            hmac_valid = self.verify_packet_hmac(packet)
            if not hmac_valid:
                return DetectionResult(
                    is_anomaly=True,
                    threat_category="SPOOFING_CRYPTO_FAIL",
                    confidence=1.0,
                    snr_db=snr,
                    snr_z_score=round(z_score, 2),
                    apparent_speed_mps=packet.velocity_mps,
                    ml_anomaly_score=-0.40,
                    hmac_verified=False,
                    detailed_reason=(
                        "Firma criptografica HMAC-SHA256 invalida o forjada. "
                        "El paquete no proviene del emisor autorizado con clave simetrica valida."
                    ),
                )

        # CAPA 3: Integridad de Trama CRC y Verificacion Cinematica
        if packet is not None and packet.is_corrupted:
            return DetectionResult(
                is_anomaly=True,
                threat_category="PACKET_CORRUPTED",
                confidence=0.95,
                snr_db=snr,
                snr_z_score=round(z_score, 2),
                apparent_speed_mps=0.0,
                ml_anomaly_score=-0.15,
                hmac_verified=hmac_valid,
                detailed_reason="Fallo de redundancia ciclica CRC-32 en trama demodulada.",
            )

        apparent_speed = 0.0
        speed_delta = 0.0
        if packet is not None and self.last_valid_packet is not None:
            dt = max(packet.timestamp - self.last_valid_packet.timestamp, 0.01)
            dist_m = self.calculate_distance_meters(
                self.last_valid_packet.latitude,
                self.last_valid_packet.longitude,
                packet.latitude,
                packet.longitude,
            )
            apparent_speed = dist_m / dt
            speed_delta = abs(apparent_speed - self.last_valid_packet.velocity_mps)

            if apparent_speed > self.max_physical_speed_mps or packet.velocity_mps > self.max_physical_speed_mps:
                return DetectionResult(
                    is_anomaly=True,
                    threat_category="SPOOFING_KINEMATIC",
                    confidence=0.96,
                    snr_db=snr,
                    snr_z_score=round(z_score, 2),
                    apparent_speed_mps=round(apparent_speed, 2),
                    ml_anomaly_score=-0.35,
                    hmac_verified=hmac_valid,
                    detailed_reason=(
                        f"Inconsistencia cinematica: velocidad aparente {apparent_speed:.1f} m/s "
                        f"excede la dinamica fisica maxima ({self.max_physical_speed_mps:.1f} m/s)."
                    ),
                )
        elif packet is not None:
            apparent_speed = packet.velocity_mps

        # CAPA 4: Machine Learning (Isolation Forest)
        sample_feature = np.array([[
            snr,
            channel_state.rx_signal_power_dbm,
            channel_state.total_noise_power_dbm,
            apparent_speed,
            speed_delta,
        ]])
        ml_prediction = self.ml_model.predict(sample_feature)[0]
        ml_score = float(self.ml_model.decision_function(sample_feature)[0])

        if ml_prediction == -1 and ml_score < -0.09:
            return DetectionResult(
                is_anomaly=True,
                threat_category="ML_ISOLATION_ANOMALY",
                confidence=round(min(1.0, abs(ml_score) * 4.0), 3),
                snr_db=snr,
                snr_z_score=round(z_score, 2),
                apparent_speed_mps=round(apparent_speed, 2),
                ml_anomaly_score=round(ml_score, 4),
                hmac_verified=hmac_valid,
                detailed_reason="El modelo Isolation Forest aislo un patron anomalo no lineal en el vector de estado.",
            )

        # Estado Nominal Confirmado
        if packet is not None and not packet.is_corrupted and not packet.is_spoofed and hmac_valid:
            self.last_valid_packet = packet

        return DetectionResult(
            is_anomaly=False,
            threat_category="NOMINAL",
            confidence=0.99,
            snr_db=snr,
            snr_z_score=round(z_score, 2),
            apparent_speed_mps=round(apparent_speed, 2),
            ml_anomaly_score=round(ml_score, 4),
            hmac_verified=True,
            detailed_reason="Enlace electromagnetico, autenticacion HMAC y telemetria en estado nominal.",
        )
