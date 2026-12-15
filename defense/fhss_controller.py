"""
Modulo del Orquestador Defensivo FHSS con PRNG Criptografico y Q-Learning Adaptativo.

Controla la conmutacion de frecuencias de radio utilizando:
1. Generador Pseudoaleatorio (PRNG) sincronizado por semilla criptografica.
2. Aprendizaje por Refuerzo Ligero (Q-Learning) para calificar la fiabilidad de canales.
"""

from __future__ import annotations

import hashlib
import random
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from core.radio_channel import RadioChannel
from defense.detector import DetectionResult


PRNG_SHARED_SEED: int = 133742


@dataclass
class HoppingEvent:
    """Registro detallado de una conmutacion FHSS."""

    event_id: int
    timestamp: float
    from_channel: int
    to_channel: int
    threat_cause: str
    confidence: float
    reaction_latency_ms: float
    q_value_target: float
    status: str


class QLearningChannelSelector:
    """
    Agente de Aprendizaje por Refuerzo Ligero (Q-Learning) para Evaluacion Espectral.
    
    Aprende la calidad de cada canal y penaliza fuertemente canales bajo Jamming reiterado.
    """

    def __init__(
        self,
        channels: List[int],
        learning_rate: float = 0.25,
        initial_q: float = 10.0,
    ) -> None:
        self.channels = channels
        self.learning_rate = learning_rate
        # Tabla Q: canal -> valor Q esperado (inicialmente neutral/positivo)
        self.q_table: Dict[int, float] = {ch: initial_q for ch in channels}

    def update(self, channel: int, reward: float) -> None:
        """Actualiza el valor Q del canal observado: Q = Q + alpha * (reward - Q)."""
        current_q = self.q_table[channel]
        self.q_table[channel] = round(current_q + self.learning_rate * (reward - current_q), 3)

    def get_best_channel(self, candidate_channels: List[int]) -> int:
        """Retorna el canal con mayor valor Q dentro de un subconjunto de candidatos."""
        return max(candidate_channels, key=lambda ch: self.q_table.get(ch, 0.0))

    def get_q_values(self) -> Dict[int, float]:
        """Devuelve una copia de los valores Q actuales para monitoreo."""
        return dict(self.q_table)


class FHSSController:
    """
    Controlador Autonomo de Salto de Frecuencia (PRNG + Q-Learning).
    """

    def __init__(
        self,
        persistence_threshold: int = 2,
        initial_channel: int = 1,
        shared_seed: int = PRNG_SHARED_SEED,
    ) -> None:
        self.persistence_threshold: int = persistence_threshold
        self.current_channel: int = initial_channel
        self.shared_seed: int = shared_seed
        self.channel_pool: List[int] = list(RadioChannel.CHANNEL_FREQUENCIES_MHZ.keys())

        # Agente Q-Learning para ponderacion de canales
        self.q_agent = QLearningChannelSelector(channels=self.channel_pool)

        # Generador de saltos pseudoaleatorios determinista sincronizado
        self.hop_epoch: int = 0
        self.consecutive_anomalies: int = 0
        self.first_anomaly_time: Optional[float] = None
        self.fsm_state: str = "MONITORING"
        self.hop_counter: int = 0
        self.hop_history: List[HoppingEvent] = []

    def _generate_prng_candidate_sequence(self, epoch: int, exclude_channel: int) -> List[int]:
        """
        Genera una permutacion pseudoaleatoria determinista de canales a partir de la semilla y la epoca.
        """
        # Creacion de semilla determinista combinando la clave y la epoca
        hasher = hashlib.sha256(f"{self.shared_seed}:{epoch}".encode("utf-8"))
        seed_int = int(hasher.hexdigest()[:8], 16)
        rng = random.Random(seed_int)

        available = [ch for ch in self.channel_pool if ch != exclude_channel]
        rng.shuffle(available)
        return available

    def select_next_channel(self, compromised_channel: int) -> Tuple[int, float]:
        """
        Combina la secuencia pseudoaleatoria PRNG con la matriz de recompensas Q-Learning.
        """
        self.hop_epoch += 1
        candidates = self._generate_prng_candidate_sequence(self.hop_epoch, compromised_channel)

        # Entre los candidatos PRNG seleccionados, Q-Learning elige el de mejor historial
        best_channel = self.q_agent.get_best_channel(candidates)
        best_q = self.q_agent.q_table[best_channel]
        return best_channel, best_q

    def process_telemetry_cycle(
        self,
        detection_result: DetectionResult,
        sim_timestamp: Optional[float] = None,
    ) -> Tuple[Optional[int], Optional[HoppingEvent]]:
        """
        Evalua la condicion del canal, actualiza la matriz Q-Learning y ejecuta conmutacion PRNG si procede.
        """
        now = sim_timestamp if sim_timestamp is not None else time.time()
        active_ch = self.current_channel

        # 1. Retroalimentacion al agente Q-Learning
        if detection_result.is_anomaly:
            if detection_result.threat_category == "JAMMING":
                # Fuerte penalizacion por saturacion hostil de canal
                reward = -30.0
            elif "SPOOFING" in detection_result.threat_category:
                reward = -15.0
            else:
                reward = -5.0
        else:
            # Recompensa por transmision limpia y autenticada
            reward = 12.0

        self.q_agent.update(active_ch, reward)

        # 2. Logica de Maquina de Estados FSM y Persistencia
        if not detection_result.is_anomaly:
            self.consecutive_anomalies = 0
            self.first_anomaly_time = None
            self.fsm_state = "MONITORING"
            return None, None

        if self.consecutive_anomalies == 0:
            self.first_anomaly_time = now
            self.fsm_state = "CONFIRMING"

        self.consecutive_anomalies += 1

        # Si supera el umbral de persistencia, se confirma el ataque y se salta
        if self.consecutive_anomalies >= self.persistence_threshold:
            self.fsm_state = "HOPPING"
            self.hop_counter += 1

            latency_s = max(0.001, now - (self.first_anomaly_time or now))
            latency_ms = round(latency_s * 1000.0, 2)

            old_channel = self.current_channel
            new_channel, target_q = self.select_next_channel(old_channel)
            self.current_channel = new_channel

            event = HoppingEvent(
                event_id=self.hop_counter,
                timestamp=now,
                from_channel=old_channel,
                to_channel=new_channel,
                threat_cause=detection_result.threat_category,
                confidence=detection_result.confidence,
                reaction_latency_ms=latency_ms,
                q_value_target=target_q,
                status="CONMUTACION_PRNG_EXITOSA",
            )

            self.hop_history.append(event)
            self.fsm_state = "SECURED"
            self.consecutive_anomalies = 0
            self.first_anomaly_time = None

            return new_channel, event

        return None, None
