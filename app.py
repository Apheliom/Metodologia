"""
Sistema Autonomo de Comunicaciones Tacticas Resilientes (ECCM / Guerra Electronica).
Consola Dual Profesional: Modulo Ofensivo (Guerra Electronica) y Modulo Defensivo (Mando y Control C2).

Disenado bajo estandares de ingenieria industrial y militar:
- Barra de navegacion superior nativa con st.segmented_control (100% responsiva, sin iframe, ancho completo).
- Contenedores simetricos alineados para configuracion de ataque y parametros defensivos.
- Cero graficos estaticos (Renderizado dinamico exclusivo con Plotly).
- Cero emojis decorativos (Tipografia sobria, codigos de color estructurales, indicadores luminosos CSS).
- Autenticacion Criptografica HMAC-SHA256, PRNG Sincronizado y Q-Learning Espectral.
"""

from __future__ import annotations

import hashlib
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from attacks.jammer import ElectronicJammer
from attacks.spoofer import TacticalSpoofer
from core.radio_channel import ChannelState, RadioChannel, TelemetryPacket
from core.transmitter import TacticalTransmitter
from defense.detector import DetectionResult, TacticalAnomalyDetector
from defense.fhss_controller import FHSSController, HoppingEvent


# Configuracion de pagina de Streamlit
st.set_page_config(
    page_title="Consola Tactica - Comunicaciones Resilientes (ECCM / EW)",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Estilos CSS de grado industrial / dark mode militar (Ocultando barra lateral completamente)
st.markdown(
    """
    <style>
    /* Ocultar barra lateral y controles colapsables por completo */
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], section[data-testid="stSidebar"] {
        display: none !important;
    }

    /* Reducir margen superior vacio de Streamlit */
    .block-container {
        padding-top: 1.0rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 98% !important;
    }
    header[data-testid="stHeader"] {
        background-color: transparent !important;
        height: 1.0rem !important;
    }
    
    .stApp {
        background-color: #0B0F19;
        color: #E2E8F0;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }
    
    .c2-header {
        border-bottom: 2px solid #1E293B;
        padding-bottom: 8px;
        margin-top: 6px;
        margin-bottom: 14px;
    }
    .c2-title {
        font-size: 21px;
        font-weight: 700;
        letter-spacing: 1.2px;
        color: #F8FAFC;
        text-transform: uppercase;
        margin: 0;
    }
    .c2-subtitle {
        font-size: 13px;
        color: #94A3B8;
        margin-top: 3px;
        margin-bottom: 0px;
    }

    .metric-box {
        background-color: #111827;
        border: 1px solid #1F2937;
        border-radius: 6px;
        padding: 12px 14px;
        text-align: left;
    }
    .metric-label {
        font-size: 11px;
        font-weight: 600;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .metric-value {
        font-size: 20px;
        font-weight: 700;
        color: #F1F5F9;
        font-family: "Courier New", Courier, monospace;
        margin-top: 4px;
    }

    .badge-nominal {
        color: #10B981;
        font-weight: 700;
    }
    .badge-jamming {
        color: #EF4444;
        font-weight: 700;
    }
    .badge-spoofing {
        color: #F59E0B;
        font-weight: 700;
    }
    .badge-fsm {
        color: #38BDF8;
        font-weight: 700;
    }

    .desc-block {
        background-color: #0F172A;
        border-left: 3px solid #3B82F6;
        padding: 10px 14px;
        border-radius: 0 6px 6px 0;
        font-size: 13px;
        line-height: 1.5;
        color: #CBD5E1;
        margin-bottom: 14px;
    }

    .desc-block-ew {
        background-color: #1A0E12;
        border-left: 3px solid #EF4444;
        padding: 10px 14px;
        border-radius: 0 6px 6px 0;
        font-size: 13px;
        line-height: 1.5;
        color: #FECACA;
        margin-bottom: 14px;
    }

    /* Estilos de alta fidelidad para el control segmentado nativo */
    div[data-testid="stSegmentedControl"] {
        background-color: #0F172A;
        padding: 4px;
        border-radius: 8px;
        border: 1px solid #1E293B;
        margin-bottom: 10px;
    }
    div[data-testid="stSegmentedControl"] button {
        font-weight: 700 !important;
        font-size: 13px !important;
        letter-spacing: 0.8px !important;
        padding: 8px 16px !important;
        border-radius: 6px !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def run_simulation_step() -> None:
    """Ejecuta un ciclo de transmision, guerra electronica, deteccion y reaccion FHSS."""
    st.session_state.sim_tick += 1
    tick = st.session_state.sim_tick
    sim_time = tick * 1.0

    tx: TacticalTransmitter = st.session_state.transmitter
    channel: RadioChannel = st.session_state.radio_channel
    jammer: ElectronicJammer = st.session_state.jammer
    spoofer: TacticalSpoofer = st.session_state.spoofer
    detector: TacticalAnomalyDetector = st.session_state.detector
    fhss: FHSSController = st.session_state.fhss_controller

    st.session_state.packets_total_count += 1

    # 1. Emision de trama aliada con HMAC
    packet = tx.build_packet(custom_timestamp=sim_time)
    current_tx_channel = tx.current_channel
    st.session_state.trajectory_legit.append((packet.latitude, packet.longitude))

    # 2. Sintesis de interferencia hostil (Jamming) y suplantacion (Spoofing)
    j_wave, j_power = jammer.generate_interference(
        current_rx_channel=current_tx_channel,
        sampling_rate_hz=channel.sampling_rate_hz,
        n_samples=channel.n_samples,
    )
    spoofed_pkt = spoofer.intercept_and_spoof(
        current_rx_channel=current_tx_channel,
        legitimate_packet=packet,
    )

    # 3. Propagacion electromagnetica, atenuacion y demodulacion
    t_start_dsp = time.perf_counter()
    channel_state: ChannelState = channel.propagate(
        packet=packet,
        tx_power_dbm=tx.tx_power_dbm,
        active_channel=current_tx_channel,
        jammer_waveform=j_wave,
        jammer_power_dbm=j_power,
        spoofer_packet=spoofed_pkt,
    )
    t_end_dsp = time.perf_counter()

    # 4. Motor Defensivo: HMAC, SNR Z-Score, Cinematica e Isolation Forest
    detection_res: DetectionResult = detector.analyze(channel_state)
    t_end_det = time.perf_counter()

    # Metricas de auditoria en tiempo real para modo demostracion
    st.session_state.dsp_latency_us = round((t_end_dsp - t_start_dsp) * 1e6, 1)
    st.session_state.det_latency_us = round((t_end_det - t_end_dsp) * 1e6, 1)
    st.session_state.total_bytes_processed = st.session_state.get("total_bytes_processed", 0) + 164
    st.session_state.last_hmac_token = packet.hmac_token
    st.session_state.last_prng_hash = hashlib.sha256(f"{fhss.shared_seed}:{fhss.hop_epoch}".encode("utf-8")).hexdigest()

    if not channel_state.packet_received or not detection_res.hmac_verified:
        st.session_state.packets_lost_count += 1

    # 5. Controlador FHSS: Conmutacion pseudoaleatoria (PRNG) guiada por Q-Learning
    new_channel, hop_event = fhss.process_telemetry_cycle(
        detection_result=detection_res,
        sim_timestamp=sim_time,
    )

    if new_channel is not None and hop_event is not None:
        tx.set_channel(new_channel)
        st.session_state.tactical_events.insert(0, {
            "Tick": tick,
            "Tiempo": f"T+{sim_time:.1f}s",
            "Accion": "CONMUTACION PRNG EJECUTADA",
            "Causa Amenaza": hop_event.threat_cause,
            "Canal Origen": f"CH-{hop_event.from_channel}",
            "Canal Destino": f"CH-{hop_event.to_channel}",
            "Latencia (ms)": f"{hop_event.reaction_latency_ms:.1f}",
            "HMAC": "VALIDO" if detection_res.hmac_verified else "RECHAZADO",
            "Valor Q Destino": f"{hop_event.q_value_target:.2f}",
        })

    if detection_res.is_anomaly and hop_event is None:
        st.session_state.tactical_events.insert(0, {
            "Tick": tick,
            "Tiempo": f"T+{sim_time:.1f}s",
            "Accion": f"AMENAZA: {detection_res.threat_category}",
            "Causa Amenaza": detection_res.detailed_reason,
            "Canal Origen": f"CH-{current_tx_channel}",
            "Canal Destino": "EVALUANDO",
            "Latencia (ms)": "-",
            "HMAC": "VALIDO" if detection_res.hmac_verified else "RECHAZADO",
            "Valor Q Destino": "-",
        })

    rec_pkt = channel_state.packet
    if rec_pkt is not None:
        if rec_pkt.is_spoofed or not detection_res.hmac_verified or "SPOOFING" in detection_res.threat_category:
            st.session_state.trajectory_spoofed_rejected.append((rec_pkt.latitude, rec_pkt.longitude))
            st.session_state.spoofed_blocked_count += 1
        elif not rec_pkt.is_corrupted:
            st.session_state.trajectory_received.append((rec_pkt.latitude, rec_pkt.longitude))
            st.session_state.legit_accepted_count += 1

    loss_rate = (st.session_state.packets_lost_count / max(1, st.session_state.packets_total_count)) * 100.0

    st.session_state.history_records.append({
        "Tick": tick,
        "Time_s": sim_time,
        "Channel": current_tx_channel,
        "Frequency_MHz": channel_state.frequency_mhz,
        "SNR_dB": channel_state.snr_db,
        "RxPower_dBm": channel_state.rx_signal_power_dbm,
        "NoisePower_dBm": channel_state.total_noise_power_dbm,
        "Threat": detection_res.threat_category,
        "Is_Anomaly": detection_res.is_anomaly,
        "HMAC_Valid": detection_res.hmac_verified,
        "Confidence": detection_res.confidence,
        "Z_Score": detection_res.snr_z_score,
        "ML_Score": detection_res.ml_anomaly_score,
        "Apparent_Speed_mps": detection_res.apparent_speed_mps,
        "FSM_State": fhss.fsm_state,
        "Loss_Rate_Pct": round(loss_rate, 2),
    })

    st.session_state.latest_channel_state = channel_state
    st.session_state.latest_detection = detection_res


def initialize_session_state() -> None:
    """Inicializa de forma persistente los modulos de comunicaciones y buffers."""
    if "initialized" not in st.session_state:
        st.session_state.radio_channel = RadioChannel(
            sampling_rate_hz=20000,
            samples_per_symbol=500,
            noise_floor_dbm=-95.0,
            nominal_path_loss_db=35.0,
        )
        st.session_state.transmitter = TacticalTransmitter(
            initial_channel=1,
            tx_power_dbm=23.0,
            base_latitude=4.609710,
            base_longitude=-74.081750,
            base_altitude_m=120.0,
            cruising_speed_mps=22.0,
        )
        st.session_state.jammer = ElectronicJammer(
            target_channel=1,
            power_dbm=42.0,
            mode="SPOT",
        )
        st.session_state.spoofer = TacticalSpoofer(
            target_channel=1,
            mode="POSITION_JUMP",
        )
        st.session_state.detector = TacticalAnomalyDetector(
            snr_critical_threshold_db=7.0,
            max_physical_speed_mps=65.0,
            history_window_size=30,
        )
        st.session_state.fhss_controller = FHSSController(
            persistence_threshold=2,
            initial_channel=1,
        )

        st.session_state.sim_tick = 0
        st.session_state.history_records = []
        st.session_state.tactical_events = []
        st.session_state.trajectory_legit = []
        st.session_state.trajectory_received = []
        st.session_state.trajectory_spoofed_rejected = []
        st.session_state.legit_accepted_count = 0
        st.session_state.spoofed_blocked_count = 0
        st.session_state.packets_lost_count = 0
        st.session_state.packets_total_count = 0
        st.session_state.auto_run = False
        st.session_state.dsp_latency_us = 0.0
        st.session_state.det_latency_us = 0.0
        st.session_state.total_bytes_processed = 0
        st.session_state.last_hmac_token = "N/A"
        st.session_state.last_prng_hash = "N/A"
        st.session_state.active_console = "MODULO 2: ESTACION DEFENSIVA (MANDO Y CONTROL C2 - ECCM)"

        # Ejecucion de tick inicial base para poblar metricas en arranque
        run_simulation_step()
        st.session_state.initialized = True


initialize_session_state()


# Sincronizacion preventiva de parametros si ya existen en session_state
if "ew_toggle_jammer" in st.session_state:
    j_on = st.session_state.ew_toggle_jammer
    j_pwr = float(st.session_state.get("ew_sl_jammer_pwr", 42.0))
    j_mode = st.session_state.get("ew_sb_jammer_mode", "SPOT")
    j_sel = st.session_state.get("ew_sb_jammer_ch", "Sintonizar en Canal Activo del Defensor (Auto)")
    target_j_ch = st.session_state.transmitter.current_channel if "Auto" in j_sel else int(j_sel.split()[-1])
    target_j_ch = max(1, min(6, target_j_ch))
    if j_on:
        st.session_state.jammer.activate(target_channel=target_j_ch, power_dbm=j_pwr, mode=j_mode)
    else:
        st.session_state.jammer.deactivate()

if "ew_toggle_spoofer" in st.session_state:
    s_on = st.session_state.ew_toggle_spoofer
    s_mode = st.session_state.get("ew_sb_spoofer_mode", "POSITION_JUMP")
    s_sel = st.session_state.get("ew_sb_spoofer_ch", "Sintonizar en Canal Activo del Defensor (Auto)")
    target_s_ch = st.session_state.transmitter.current_channel if "Auto" in s_sel else int(s_sel.split()[-1])
    target_s_ch = max(1, min(6, target_s_ch))
    if s_on:
        st.session_state.spoofer.activate(target_channel=target_s_ch, mode=s_mode)
    else:
        st.session_state.spoofer.deactivate()

if "c2_sl_snr_thresh" in st.session_state:
    st.session_state.detector.snr_critical_threshold_db = float(st.session_state.c2_sl_snr_thresh)
if "c2_sl_speed_limit" in st.session_state:
    st.session_state.detector.max_physical_speed_mps = float(st.session_state.c2_sl_speed_limit)
if "c2_ni_fhss_persist" in st.session_state:
    st.session_state.fhss_controller.persistence_threshold = int(st.session_state.c2_ni_fhss_persist)


# ==============================================================================
# CABECERA TACTICA Y SELECTOR DE MODULO SUPERIOR (NATIVO RESPONSIVO)
# ==============================================================================
st.markdown(
    """
    <div style="display: flex; justify-content: space-between; align-items: center; background-color: #0F172A; border: 1px solid #1E293B; border-radius: 8px; padding: 8px 16px; margin-bottom: 8px;">
        <div style="display: flex; align-items: center;">
            <span style="display:inline-block; width:10px; height:10px; border-radius:50%; background-color:#38BDF8; box-shadow: 0 0 8px #38BDF8; margin-right: 10px;"></span>
            <div>
                <span style="font-size: 13px; font-weight: 800; color: #F8FAFC; letter-spacing: 1px;">SISTEMA TACTICO C2 / EW &bull; ECCM SUITE</span>
                <span style="font-size: 11px; color: #94A3B8; margin-left: 10px; font-family: monospace;">ARQUITECTURA DUAL INTEGRADA</span>
            </div>
        </div>
        <div style="font-size: 11px; color: #94A3B8; font-family: monospace;">
            BANDA ISM: 2.4 GHz (6 CANALES) &bull; CRIPTOGRAFIA HMAC-SHA256 &bull; SALTO PRNG + Q-LEARNING
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

CONSOLE_OPTIONS = [
    "MODULO 1: CONSOLA DEL ATACANTE (GUERRA ELECTRONICA - EW)",
    "MODULO 2: ESTACION DEFENSIVA (MANDO Y CONTROL C2 - ECCM)",
]

curr_sel = st.session_state.get("active_console", CONSOLE_OPTIONS[1])
default_idx = 0 if "ATACANTE" in curr_sel else 1

selected_module = st.segmented_control(
    "CONSOLA OPERACIONAL",
    options=CONSOLE_OPTIONS,
    default=CONSOLE_OPTIONS[default_idx],
    width="stretch",
    label_visibility="collapsed",
    key="nav_segmented_control",
)

if selected_module and selected_module != st.session_state.get("active_console"):
    st.session_state.active_console = selected_module
    st.rerun()

active_console = st.session_state.get("active_console", CONSOLE_OPTIONS[1])


# ==============================================================================
# BARRA COMUN DE CONTROL DE SIMULACION (CICLO, REINICIO, EJECUCION CONTINUA)
# ==============================================================================
with st.container(border=True):
    col_ctrl1, col_ctrl2, col_ctrl3, col_ctrl4 = st.columns([1.5, 1.5, 2.0, 5.0])

    with col_ctrl1:
        btn_step = st.button("Ejecutar Ciclo", width="stretch", key="btn_global_step")

    with col_ctrl2:
        btn_reset = st.button("Reiniciar", width="stretch", key="btn_global_reset")

    with col_ctrl3:
        auto_run = st.checkbox(
            "Ejecucion Continua",
            value=st.session_state.get("auto_run", False),
            key="cb_global_auto_run",
        )
        st.session_state.auto_run = auto_run

    with col_ctrl4:
        st.markdown(
            f"""
            <div style="background-color: #0B0F19; border: 1px solid #1F2937; border-radius: 6px; padding: 6px 12px; font-size: 12px; color: #94A3B8; display: flex; justify-content: space-between; align-items: center; height: 100%;">
                <span>TIEMPO SIMULADO: <b style="color: #38BDF8; font-family: monospace;">T+{st.session_state.sim_tick * 1.0:.1f}s</b> (Ciclo #{st.session_state.sim_tick})</span>
                <span style="color: {'#10B981' if st.session_state.auto_run else '#64748B'}; font-weight: 700;">
                    {'[MOTOR EN EJECUCION CONTINUA]' if st.session_state.auto_run else '[MOTOR PAUSADO / MANUAL]'}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

if btn_reset:
    st.session_state.clear()
    initialize_session_state()
    st.rerun()

if btn_step:
    run_simulation_step()


# ==========================================
# EXTRACCION DE VARIABLES COMUNES DE ESTADO
# ==========================================
latest_cs: Optional[ChannelState] = st.session_state.get("latest_channel_state", None)
latest_det: Optional[DetectionResult] = st.session_state.get("latest_detection", None)
tx_obj: TacticalTransmitter = st.session_state.transmitter
fhss_obj: FHSSController = st.session_state.fhss_controller
jammer_obj: ElectronicJammer = st.session_state.jammer
spoofer_obj: TacticalSpoofer = st.session_state.spoofer

current_ch = tx_obj.current_channel
freq_mhz = RadioChannel.CHANNEL_FREQUENCIES_MHZ.get(current_ch, 2412.0)
snr_val = latest_cs.snr_db if latest_cs is not None else 22.5
threat_cat = latest_det.threat_category if latest_det is not None else "NOMINAL"
fsm_state = fhss_obj.fsm_state
loss_rate_val = (st.session_state.packets_lost_count / max(1, st.session_state.packets_total_count)) * 100.0

latencies = [e.reaction_latency_ms for e in fhss_obj.hop_history]
avg_lat = f"{sum(latencies)/len(latencies):.1f} ms" if latencies else "0.0 ms"
conf_str = f"{latest_det.confidence * 100:.0f}%" if latest_det is not None else "100%"

target_jammer_ch = max(1, min(6, int(jammer_obj.target_channel)))
target_spoofer_ch = max(1, min(6, int(spoofer_obj.target_channel)))
is_jamming_on_target = jammer_obj.is_active and (target_jammer_ch == current_ch)
is_jamming_evaded = jammer_obj.is_active and (target_jammer_ch != current_ch)


# ==============================================================================
# BIFURCACION MODULAR
# ==============================================================================

if "ATACANTE" in active_console:
    # ==========================================================================
    # MODULO 1: CONSOLA DEL ATACANTE (GUERRA ELECTRONICA - EW)
    # ==========================================================================
    st.markdown(
        """
        <div class="c2-header">
            <h1 class="c2-title" style="color: #F87171;">Consola Ofensiva - Guerra Electronica (EW POD)</h1>
            <p class="c2-subtitle">Configuracion de Ataque RF | Suplantacion de Coordenadas | Evaluacion Didactica de Evasion Defensiva</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # PANEL REPARTIDO: ESTRUCTURA SIMETRICA EN 2 TARJETAS
    card_col1, card_col2 = st.columns(2)

    with card_col1:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1F2937; padding-bottom: 8px; margin-bottom: 10px;">
                    <span style="font-size: 12px; font-weight: 700; color: #EF4444; letter-spacing: 0.8px;">1. PERTURBADOR RADIOELECTRICO (RF JAMMER)</span>
                    <span style="font-size: 10px; font-weight: 700; color: {'#EF4444' if jammer_obj.is_active else '#64748B'}; background-color: {'rgba(239, 68, 68, 0.15)' if jammer_obj.is_active else '#111827'}; border: 1px solid {'#EF4444' if jammer_obj.is_active else '#1F2937'}; padding: 2px 8px; border-radius: 4px;">
                        {'[TRANSMITIENDO]' if jammer_obj.is_active else '[STANDBY]'}
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            j_r1_c1, j_r1_c2 = st.columns(2)
            with j_r1_c1:
                jammer_active = st.toggle(
                    "Activar Emision Hostil",
                    value=jammer_obj.is_active,
                    key="ew_toggle_jammer",
                )
            with j_r1_c2:
                jammer_mode = st.selectbox(
                    "Modo de Perturbacion",
                    options=["SPOT", "BARRAGE", "PULSED"],
                    index=["SPOT", "BARRAGE", "PULSED"].index(jammer_obj.mode),
                    key="ew_sb_jammer_mode",
                )

            j_r2_c1, j_r2_c2 = st.columns(2)
            with j_r2_c1:
                jammer_ch_options = ["Sintonizar en Canal Activo del Defensor (Auto)"] + [f"Canal Fijo {i}" for i in range(1, 7)]
                jammer_ch_selection = st.selectbox(
                    "Canal Objetivo Jammer",
                    options=jammer_ch_options,
                    index=0,
                    key="ew_sb_jammer_ch",
                )
                if "Auto" in jammer_ch_selection:
                    target_jammer_ch = current_ch
                else:
                    target_jammer_ch = int(jammer_ch_selection.split()[-1])
                target_jammer_ch = max(1, min(6, target_jammer_ch))
            with j_r2_c2:
                jammer_power = st.slider(
                    "Potencia de Emision (dBm)",
                    min_value=25.0,
                    max_value=55.0,
                    value=float(jammer_obj.power_dbm),
                    step=1.0,
                    key="ew_sl_jammer_pwr",
                )

            if jammer_active:
                jammer_obj.activate(target_channel=target_jammer_ch, power_dbm=jammer_power, mode=jammer_mode)
            else:
                jammer_obj.deactivate()

            st.caption(f"Frecuencia fijada: CH-{target_jammer_ch} ({RadioChannel.CHANNEL_FREQUENCIES_MHZ[target_jammer_ch]:.0f} MHz) | Blanco: {'IMPACTANDO' if is_jamming_on_target else ('ESQUIVADO' if is_jamming_evaded else 'EN REPOSO')}")

    with card_col2:
        with st.container(border=True):
            st.markdown(
                f"""
                <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1F2937; padding-bottom: 8px; margin-bottom: 10px;">
                    <span style="font-size: 12px; font-weight: 700; color: #F59E0B; letter-spacing: 0.8px;">2. SUPLANTADOR DE COORDENADAS (GPS SPOOFER)</span>
                    <span style="font-size: 10px; font-weight: 700; color: {'#F59E0B' if spoofer_obj.is_active else '#64748B'}; background-color: {'rgba(245, 158, 11, 0.15)' if spoofer_obj.is_active else '#111827'}; border: 1px solid {'#F59E0B' if spoofer_obj.is_active else '#1F2937'}; padding: 2px 8px; border-radius: 4px;">
                        {'[INYECTANDO]' if spoofer_obj.is_active else '[STANDBY]'}
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
            s_r1_c1, s_r1_c2 = st.columns(2)
            with s_r1_c1:
                spoofer_active = st.toggle(
                    "Activar Suplantacion GPS",
                    value=spoofer_obj.is_active,
                    key="ew_toggle_spoofer",
                )
            with s_r1_c2:
                spoofer_mode = st.selectbox(
                    "Estrategia de Manipulacion",
                    options=["POSITION_JUMP", "STEALTH_DRIFT", "KINEMATIC_EXCESS"],
                    index=["POSITION_JUMP", "STEALTH_DRIFT", "KINEMATIC_EXCESS"].index(spoofer_obj.mode),
                    key="ew_sb_spoofer_mode",
                )

            s_r2_c1, s_r2_c2 = st.columns(2)
            with s_r2_c1:
                spoofer_ch_options = ["Sintonizar en Canal Activo del Defensor (Auto)"] + [f"Canal Fijo {i}" for i in range(1, 7)]
                spoofer_ch_selection = st.selectbox(
                    "Canal Objetivo Spoofer",
                    options=spoofer_ch_options,
                    index=0,
                    key="ew_sb_spoofer_ch",
                )
                if "Auto" in spoofer_ch_selection:
                    target_spoofer_ch = current_ch
                else:
                    target_spoofer_ch = int(spoofer_ch_selection.split()[-1])
                target_spoofer_ch = max(1, min(6, target_spoofer_ch))
            with s_r2_c2:
                st.markdown(
                    """
                    <div style="background-color: #0B0F19; border: 1px solid #1F2937; border-radius: 6px; padding: 6px 10px; margin-top: 24px;">
                        <div style="font-size: 10px; color: #94A3B8;">ESTADO DE FIRMA CRIPTOGRAFICA</div>
                        <div style="font-size: 11px; font-weight: 700; color: #EF4444; font-family: monospace;">CLAVE ADVERSARIA FORJADA</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            if spoofer_active:
                spoofer_obj.activate(target_channel=target_spoofer_ch, mode=spoofer_mode)
            else:
                spoofer_obj.deactivate()

            st.caption(f"Frecuencia inyectada: CH-{target_spoofer_ch} ({RadioChannel.CHANNEL_FREQUENCIES_MHZ[target_spoofer_ch]:.0f} MHz) | Bloqueo: Firewall HMAC y Cinematica")

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # 1. Banner Narrativo del Atacante
    if not jammer_obj.is_active and not spoofer_obj.is_active:
        ew_bg = "rgba(100, 116, 139, 0.12)"
        ew_border = "#64748B"
        ew_text_color = "#94A3B8"
        ew_tag = "[SISTEMA EN ESPERA]"
        ew_title = "EMISIONES OFENSIVAS EN SILENCIO ELECTROMAGNETICO"
        ew_desc = "Los transmisores hostiles estan en reposo. Active la perturbacion RF o la suplantacion en los controles superiores para iniciar el ataque."
    elif is_jamming_on_target:
        ew_bg = "rgba(239, 68, 68, 0.16)"
        ew_border = "#EF4444"
        ew_text_color = "#F87171"
        ew_tag = "[DISPARO IMPACTANDO]"
        ew_title = f"BLANCO ALCANZADO: INTERFERENCIA ACTIVA EN CANAL {target_jammer_ch}"
        ew_desc = f"La potencia de perturbacion ({jammer_obj.power_dbm:.0f} dBm) satura exitosamente la recepcion aliada. SNR degradado a {snr_val:.1f} dB. El defensor sufre perdida de tramas."
    elif is_jamming_evaded:
        ew_bg = "rgba(245, 158, 11, 0.16)"
        ew_border = "#F59E0B"
        ew_text_color = "#FBBF24"
        ew_tag = "[DEFENSOR HA ESQUIVADO EL ATAQUE]"
        ew_title = f"DISPARO NEUTRALIZADO: EL DEFENSOR SALTO A CANAL {current_ch}"
        ew_desc = (
            f"El perturbador continua emitiendo en CH-{target_jammer_ch}, pero el algoritmo inteligente del defensor "
            f"detecto el dano y ejecuto un salto FHSS coordinado a CH-{current_ch}. La emision hostil esta cayendo en espectro vacio."
        )
    elif spoofer_obj.is_active:
        ew_bg = "rgba(245, 158, 11, 0.14)"
        ew_border = "#F59E0B"
        ew_text_color = "#FBBF24"
        ew_tag = "[SUPLANTACION EN EMISION]"
        ew_title = f"INYECTANDO TRAMAS FALSAS EN CANAL {target_spoofer_ch}"
        ew_desc = "El suplantador transmite telemetria adulterada. El defensor procesa la firma HMAC y evalua la coherencia cinematica."
    else:
        ew_bg = "rgba(100, 116, 139, 0.12)"
        ew_border = "#64748B"
        ew_text_color = "#94A3B8"
        ew_tag = "[ESTADO EW]"
        ew_title = "ESTADO INDETERMINADO"
        ew_desc = "Monitoreando espectro."

    st.markdown(
        f"""
        <div style="
            background-color: {ew_bg};
            border: 1px solid {ew_border};
            border-left: 5px solid {ew_border};
            border-radius: 6px;
            padding: 12px 18px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
        ">
            <div style="margin-right: 14px; display: flex; align-items: center;">
                <span style="display:inline-block; width:12px; height:12px; border-radius:50%; background-color:{ew_border}; box-shadow: 0 0 10px {ew_border};"></span>
            </div>
            <div>
                <div style="font-size: 11px; font-weight: 700; color: {ew_text_color}; letter-spacing: 1px;">
                    {ew_tag} &nbsp;|&nbsp; {ew_title}
                </div>
                <div style="font-size: 13px; color: #E2E8F0; margin-top: 2px; line-height: 1.4;">
                    {ew_desc}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Metricas Operativas del Atacante (Formato Limpio sin 'CH--')
    col_a1, col_a2, col_a3, col_a4, col_a5, col_a6 = st.columns(6)

    with col_a1:
        target_display = f"CH-{target_jammer_ch}" if jammer_obj.is_active else "STANDBY"
        sub_target = f"{RadioChannel.CHANNEL_FREQUENCIES_MHZ[target_jammer_ch]:.0f} MHz" if jammer_obj.is_active else "Sin Emision"
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Canal Apuntado</div>
                <div class="metric-value" style="color: {'#EF4444' if jammer_obj.is_active else '#64748B'};">{target_display}</div>
                <div style="font-size: 11px; color: #64748B;">{sub_target}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_a2:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Canal Real Defensor</div>
                <div class="metric-value" style="color: #10B981;">CH-{current_ch}</div>
                <div style="font-size: 11px; color: #64748B;">{freq_mhz:.0f} MHz (Sintonizado)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_a3:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Potencia Disparo</div>
                <div class="metric-value">{jammer_obj.power_dbm:.0f} dBm</div>
                <div style="font-size: 11px; color: #64748B;">Modo: {jammer_obj.mode}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_a4:
        status_label = "INACTIVO"
        status_color = "#94A3B8"
        if is_jamming_on_target:
            status_label = "IMPACTANDO"
            status_color = "#EF4444"
        elif is_jamming_evaded:
            status_label = "ESQUIVADO"
            status_color = "#F59E0B"
        elif jammer_obj.is_active:
            status_label = "DISPARANDO"
            status_color = "#38BDF8"

        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Efectividad Ataque</div>
                <div class="metric-value" style="color: {status_color};">{status_label}</div>
                <div style="font-size: 11px; color: #64748B;">Estado Blanco</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_a5:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Dano Causado (Perdida)</div>
                <div class="metric-value" style="color: {'#EF4444' if loss_rate_val > 10 else '#10B981'};">{loss_rate_val:.1f}%</div>
                <div style="font-size: 11px; color: #64748B;">Paquetes Bloqueados</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_a6:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Spoofing Rechazado</div>
                <div class="metric-value" style="color: #F59E0B;">{st.session_state.spoofed_blocked_count}</div>
                <div style="font-size: 11px; color: #64748B;">Bloqueos por HMAC</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 3. Pestanas de Visualizacion Didactica Ofensiva
    ew_tab1, ew_tab2, ew_tab3 = st.tabs([
        "Radar Espectral: Blanco vs Esquiva del Defensor",
        "Evolucion Temporal del Dano Causado",
        "Diagnostico Tactico de Inteligencia EW",
    ])

    with ew_tab1:
        st.markdown(
            """
            <div class="desc-block-ew">
                <strong>Visualización Didáctica de Maniobra Defensiva:</strong>
                Este radar táctico compara la frecuencia donde está disparando el perturbador hostil (columna roja) 
                frente a la posición real donde el defensor está operando (columna verde). Cuando el defensor detecta 
                el ataque, el algoritmo inteligente calcula un salto pseudoaleatorio (PRNG) hacia un canal seguro, 
                trazando una flecha de evasión que deja la interferencia disparando en vacío.
            </div>
            """,
            unsafe_allow_html=True,
        )

        channels_list = list(range(1, 7))
        ch_labels = [f"Canal {c}<br>({RadioChannel.CHANNEL_FREQUENCIES_MHZ[c]:.0f} MHz)" for c in channels_list]

        p_att = []
        p_def = []
        t_att = []
        t_def = []

        for c in channels_list:
            if jammer_obj.is_active and c == target_jammer_ch:
                p_att.append(float(jammer_obj.power_dbm))
                t_att.append(f"Emision Hostil: CH-{c} ({jammer_obj.power_dbm:.0f} dBm)")
            else:
                p_att.append(0.0)
                t_att.append(f"CH-{c}: Sin emision hostil")

            if c == current_ch:
                p_def.append(float(tx_obj.tx_power_dbm))
                t_def.append(f"Defensor Sintonizado: CH-{c} ({tx_obj.tx_power_dbm:.0f} dBm)")
            else:
                p_def.append(0.0)
                t_def.append(f"CH-{c}: Canal libre")

        fig_ew_radar = go.Figure()

        fig_ew_radar.add_trace(go.Bar(
            name="Ataque: Emision Hostil (Jammer)",
            x=ch_labels,
            y=p_att,
            marker=dict(color="#EF4444", line=dict(color="#B91C1C", width=2)),
            hovertext=t_att,
        ))

        fig_ew_radar.add_trace(go.Bar(
            name="Defensor: Enlace Sintonizado",
            x=ch_labels,
            y=p_def,
            marker=dict(color="#10B981", line=dict(color="#059669", width=2)),
            hovertext=t_def,
        ))

        if is_jamming_evaded:
            idx_from = target_jammer_ch - 1
            idx_to = current_ch - 1
            fig_ew_radar.add_annotation(
                x=ch_labels[idx_to],
                y=tx_obj.tx_power_dbm + 6,
                ax=ch_labels[idx_from],
                ay=jammer_obj.power_dbm + 6,
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                text=f"¡DEFENSOR ESQUIVO A CH-{current_ch}!<br>(Salto PRNG / Q-Learning)",
                showarrow=True,
                arrowhead=3,
                arrowsize=1.5,
                arrowwidth=2.5,
                arrowcolor="#F59E0B",
                font=dict(color="#FDE68A", size=12, family="monospace"),
                bgcolor="rgba(17, 24, 39, 0.95)",
                bordercolor="#F59E0B",
                borderwidth=1.5,
                borderpad=6,
            )
        elif is_jamming_on_target:
            idx_hit = target_jammer_ch - 1
            fig_ew_radar.add_annotation(
                x=ch_labels[idx_hit],
                y=max(jammer_obj.power_dbm, tx_obj.tx_power_dbm) + 6,
                text=f"¡BLANCO FIJADO! Saturando receptor en CH-{target_jammer_ch}",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.2,
                arrowwidth=2,
                arrowcolor="#EF4444",
                font=dict(color="#FECACA", size=12, family="monospace"),
                bgcolor="rgba(17, 24, 39, 0.95)",
                bordercolor="#EF4444",
                borderwidth=1.5,
                borderpad=6,
            )

        fig_ew_radar.update_layout(
            template="plotly_dark",
            barmode="group",
            title=dict(
                text="<b>DISTRIBUCION DE POTENCIA ESPECTRAL: EMISION HOSTIL VS POSICION DEFENSIVA</b>",
                font=dict(size=14, color="#F8FAFC"),
            ),
            xaxis=dict(title="Canales Espectrales ISM (2.4 GHz)", gridcolor="#1F2937"),
            yaxis=dict(title="Potencia RF (dBm)", range=[0, 65], gridcolor="#1F2937"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=60, b=40),
            height=380,
        )
        st.plotly_chart(fig_ew_radar, width="stretch")

        ed_c1, ed_c2, ed_c3 = st.columns(3)
        with ed_c1:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 12px;">
                    <div style="font-size: 11px; font-weight: 700; color: #EF4444; letter-spacing: 0.8px;">1. IMPACTO DEL JAMMER</div>
                    <div style="font-size: 12px; color: #CBD5E1; margin-top: 6px; line-height: 1.4;">
                        <b>Potencia inyectada:</b> {jammer_obj.power_dbm:.0f} dBm en CH-{target_jammer_ch}.<br>
                        <b>Efecto actual:</b> {'El receptor aliado experimenta una caida severa de SNR, forzando la perdida de datos.' if is_jamming_on_target else 'El jammer dispara a un canal desocupado; no causa degradacion al defensor.'}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with ed_c2:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 12px;">
                    <div style="font-size: 11px; font-weight: 700; color: #F59E0B; letter-spacing: 0.8px;">2. MECANISMO DE ESQUIVA (FHSS)</div>
                    <div style="font-size: 12px; color: #CBD5E1; margin-top: 6px; line-height: 1.4;">
                        <b>Algoritmo defensivo:</b> PRNG sincronizado con seleccion Q-Learning.<br>
                        <b>Como escapo el defensor:</b> Al caer el SNR por debajo del umbral critico, el agente defensivo cambio su frecuencia a CH-{current_ch}, inutilizando el ataque enemigo.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with ed_c3:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 12px;">
                    <div style="font-size: 11px; font-weight: 700; color: #38BDF8; letter-spacing: 0.8px;">3. BARRERA CRIPTOGRAFICA HMAC</div>
                    <div style="font-size: 12px; color: #CBD5E1; margin-top: 6px; line-height: 1.4;">
                        <b>Suplantacion GPS:</b> {'Activa (' + spoofer_obj.mode + ')' if spoofer_obj.is_active else 'Inactiva'}.<br>
                        <b>Resultado del ataque:</b> Bloqueado por falta de clave secreta simetrica. {st.session_state.spoofed_blocked_count} tramas falsas descartadas en el firewall.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with ew_tab2:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Cronología de Daño e Interferencia:</strong>
                Muestra la relación señal-ruido (SNR) del receptor a lo largo del tiempo. Las caídas bruscas hacia la 
                zona roja representan momentos en los que el ataque tuvo éxito, mientras que las recuperaciones inmediatas 
                reflejan cómo el defensor esquivó la agresión cambiando de frecuencia.
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.history_records:
            df_hist = pd.DataFrame(st.session_state.history_records)
            fig_ew_snr = go.Figure()

            fig_ew_snr.add_hrect(
                y0=st.session_state.detector.snr_critical_threshold_db,
                y1=35.0,
                fillcolor="rgba(16, 185, 129, 0.08)",
                layer="below",
                line_width=0,
            )
            fig_ew_snr.add_hrect(
                y0=-15.0,
                y1=st.session_state.detector.snr_critical_threshold_db,
                fillcolor="rgba(239, 68, 68, 0.12)",
                layer="below",
                line_width=0,
            )

            fig_ew_snr.add_trace(go.Scatter(
                x=df_hist["Time_s"],
                y=df_hist["SNR_dB"],
                mode="lines+markers",
                name="SNR del Receptor (dB)",
                line=dict(color="#38BDF8", width=2.5),
                marker=dict(size=5, color="#0284C7"),
            ))

            fig_ew_snr.add_hline(
                y=st.session_state.detector.snr_critical_threshold_db,
                line_dash="dash",
                line_color="#EF4444",
                line_width=2,
                annotation_text=f"Umbral de Caida ({st.session_state.detector.snr_critical_threshold_db:.1f} dB)",
                annotation_position="bottom right",
                annotation_font=dict(color="#EF4444", size=11),
            )

            fig_ew_snr.update_layout(
                template="plotly_dark",
                title=dict(text="<b>EVOLUCION DE SNR DEL DEFENSOR FRENTE A LOS ATAQUES HOSTILES</b>", font=dict(size=14)),
                xaxis=dict(title="Tiempo de Simulación (segundos)", gridcolor="#1F2937"),
                yaxis=dict(title="SNR (dB)", gridcolor="#1F2937", range=[-10, 32]),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                height=360,
                margin=dict(l=40, r=40, t=60, b=40),
            )
            st.plotly_chart(fig_ew_snr, width="stretch")
        else:
            st.info("Sin registros cronologicos disponibles.")

    with ew_tab3:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Registro de Inteligencia Táctica (EW Log):</strong>
                Auditoría detallada de las maniobras defensivas provocadas por las acciones de guerra electrónica.
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.tactical_events:
            df_ev = pd.DataFrame(st.session_state.tactical_events)
            st.dataframe(df_ev, width="stretch", hide_index=True)
        else:
            st.info("No se han registrado maniobras defensivas.")


else:
    # ==========================================================================
    # MODULO 2: ESTACION DEFENSIVA (MANDO Y CONTROL C2 - ECCM)
    # ==========================================================================
    st.markdown(
        """
        <div class="c2-header">
            <h1 class="c2-title">Centro de Mando C2 - Comunicaciones Tacticas Resilientes (ECCM)</h1>
            <p class="c2-subtitle">Monitoreo Espectral DSP | Autenticacion HMAC-SHA256 | Salto PRNG Sincronizado | Aprendizaje Q-Learning</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # PANEL REPARTIDO: PARAMETROS DEFENSIVOS EN CONTENEDOR UNIFICADO
    with st.container(border=True):
        st.markdown(
            """
            <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1F2937; padding-bottom: 8px; margin-bottom: 10px;">
                <span style="font-size: 12px; font-weight: 700; color: #38BDF8; letter-spacing: 0.8px;">PARAMETROS DEL AGENTE DEFENSIVO INTELIGENTE (ECCM ENGINE)</span>
                <span style="font-size: 10px; font-weight: 700; color: #10B981; background-color: rgba(16, 185, 129, 0.15); border: 1px solid #10B981; padding: 2px 8px; border-radius: 4px;">
                    PROTECCION ACTIVA
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        def_col1, def_col2, def_col3, def_col4 = st.columns([1.5, 1.5, 1.2, 1.8])
        with def_col1:
            snr_thresh = st.slider(
                "Umbral Critico SNR (dB)",
                min_value=3.0,
                max_value=15.0,
                value=float(st.session_state.detector.snr_critical_threshold_db),
                step=0.5,
                key="c2_sl_snr_thresh",
            )
            st.session_state.detector.snr_critical_threshold_db = snr_thresh
        with def_col2:
            speed_limit = st.slider(
                "Velocidad Maxima Cinematica (m/s)",
                min_value=30.0,
                max_value=120.0,
                value=float(st.session_state.detector.max_physical_speed_mps),
                step=5.0,
                key="c2_sl_speed_limit",
            )
            st.session_state.detector.max_physical_speed_mps = speed_limit
        with def_col3:
            fhss_persistence = st.number_input(
                "Persistencia de Salto (Ticks)",
                min_value=1,
                max_value=5,
                value=int(st.session_state.fhss_controller.persistence_threshold),
                key="c2_ni_fhss_persist",
            )
            st.session_state.fhss_controller.persistence_threshold = int(fhss_persistence)
        with def_col4:
            j_on = jammer_obj.is_active
            s_on = spoofer_obj.is_active
            t_j = jammer_obj.target_channel
            st.markdown(
                f"""
                <div style="background-color: #0B0F19; border: 1px solid #1F2937; border-radius: 6px; padding: 10px 12px; font-size: 11px;">
                    <div style="font-weight: 700; color: #94A3B8; text-transform: uppercase;">Estado Amenazas Externas:</div>
                    <div style="margin-top: 4px;">
                        Jammer: <b style="color: {'#EF4444' if j_on else '#64748B'};">{'ACTIVO en CH-' + str(t_j) if j_on else 'INACTIVO'}</b>
                    </div>
                    <div style="margin-top: 2px;">
                        Spoofer: <b style="color: {'#F59E0B' if s_on else '#64748B'};">{'ACTIVO' if s_on else 'INACTIVO'}</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)

    # 1. Panel Narrativo en Vivo (Lenguaje Claro sin emojis)
    if fsm_state == "HOPPING":
        narrative_bg = "rgba(245, 158, 11, 0.12)"
        narrative_border = "#F59E0B"
        narrative_text_color = "#FBBF24"
        narrative_tag = "[ESQUIVANDO ATAQUE]"
        narrative_title = "EVADIENDO AMENAZA RADIOELECTRICA"
        narrative_desc = (
            f"El agente defensivo confirmo el ataque en el Canal {current_ch} y esta ejecutando un salto de frecuencia "
            f"pseudoaleatorio (PRNG + Q-Learning) hacia un canal seguro para rescatar la comunicacion."
        )
    elif threat_cat == "JAMMING":
        narrative_bg = "rgba(239, 68, 68, 0.12)"
        narrative_border = "#EF4444"
        narrative_text_color = "#F87171"
        narrative_tag = "[ALERTA DE COMBATE]"
        narrative_title = f"INTERFERENCIA HOSTIL (JAMMING) EN CANAL {current_ch}"
        narrative_desc = (
            f"El enemigo esta saturando el canal con ruido de alta potencia. La relacion senal-ruido cayo a {snr_val:.1f} dB "
            f"(critico). El sistema esta perdiendo paquetes y activando el protocolo de conmutacion."
        )
    elif "SPOOFING" in threat_cat:
        narrative_bg = "rgba(245, 158, 11, 0.12)"
        narrative_border = "#F59E0B"
        narrative_text_color = "#FBBF24"
        narrative_tag = "[ALERTA DE SEGURIDAD]"
        narrative_title = f"SUPLANTACION TACTICA (SPOOFING) EN CANAL {current_ch}"
        narrative_desc = (
            "Se detectaron tramas con firma criptografica HMAC forjada o saltos de posicion imposibles. "
            "El firewall de enlace esta bloqueando los paquetes falsos para proteger la navegacion de la aeronave."
        )
    elif fsm_state == "SECURED":
        narrative_bg = "rgba(16, 185, 129, 0.12)"
        narrative_border = "#10B981"
        narrative_text_color = "#34D399"
        narrative_tag = "[ENLACE RESCATADO]"
        narrative_title = f"CANAL SEGURO RESTABLECIDO EN CH-{current_ch}"
        narrative_desc = (
            f"El sistema evadio exitosamente la interferencia enemiga migrando a una frecuencia limpia ({freq_mhz:.1f} MHz). "
            f"La telemetria cifrada fluye con SNR nominal ({snr_val:.1f} dB)."
        )
    else:
        narrative_bg = "rgba(16, 185, 129, 0.08)"
        narrative_border = "#10B981"
        narrative_text_color = "#34D399"
        narrative_tag = "[SISTEMA EN LINEA]"
        narrative_title = "ESTADO OPERACIONAL NORMAL (ENLACE SEGURO)"
        narrative_desc = (
            f"Los nodos tacticos se comunican de forma limpia y cifrada en el Canal {current_ch} ({freq_mhz:.1f} MHz). "
            f"La relacion SNR ({snr_val:.1f} dB) y la autenticacion HMAC garantizan integridad total."
        )

    st.markdown(
        f"""
        <div style="
            background-color: {narrative_bg};
            border: 1px solid {narrative_border};
            border-left: 5px solid {narrative_border};
            border-radius: 6px;
            padding: 12px 18px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
        ">
            <div style="margin-right: 14px; display: flex; align-items: center;">
                <span style="display:inline-block; width:12px; height:12px; border-radius:50%; background-color:{narrative_border}; box-shadow: 0 0 10px {narrative_border};"></span>
            </div>
            <div>
                <div style="font-size: 11px; font-weight: 700; color: {narrative_text_color}; letter-spacing: 1px;">
                    {narrative_tag} &nbsp;|&nbsp; {narrative_title}
                </div>
                <div style="font-size: 13px; color: #E2E8F0; margin-top: 2px; line-height: 1.4;">
                    {narrative_desc}
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Tarjetas de Metricas Superiores
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Canal Activo</div>
                <div class="metric-value">CH-{current_ch}</div>
                <div style="font-size: 11px; color: #64748B;">{freq_mhz:.1f} MHz</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Relacion SNR</div>
                <div class="metric-value">{snr_val:.1f} dB</div>
                <div style="font-size: 11px; color: #64748B;">Umbral: {st.session_state.detector.snr_critical_threshold_db:.1f} dB</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c3:
        badge_class = "badge-nominal"
        if threat_cat == "JAMMING":
            badge_class = "badge-jamming"
        elif "SPOOFING" in threat_cat:
            badge_class = "badge-spoofing"
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Condicion Enlace</div>
                <div class="metric-value {badge_class}">{threat_cat}</div>
                <div style="font-size: 11px; color: #64748B;">Confianza: {conf_str}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c4:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Controlador FHSS</div>
                <div class="metric-value badge-fsm">{fsm_state}</div>
                <div style="font-size: 11px; color: #64748B;">Saltos: {fhss_obj.hop_counter}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c5:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Perdida Paquetes</div>
                <div class="metric-value">{loss_rate_val:.1f}%</div>
                <div style="font-size: 11px; color: #64748B;">Descartados / Error</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c6:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label">Latencia Media</div>
                <div class="metric-value">{avg_lat}</div>
                <div style="font-size: 11px; color: #64748B;">Tiempo Conmutacion</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # 3. Pestanas de Visualizacion Dinamica C2 (Plotly)
    tab_duel, tab_psd, tab_snr, tab_qlearning, tab_geo, tab_log = st.tabs([
        "Mapa del Espectro: Atacante vs Defensor",
        "Densidad Espectral y Dominio Temporal",
        "Evolucion Temporal de SNR",
        "Matriz de Rendimiento (Q-Learning)",
        "Vigilancia Cinematica 2D",
        "Bitacora Operacional",
    ])

    # TAB 1: DUELO EN EL ESPECTRO
    with tab_duel:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Tablero Táctico en Tiempo Real (Atacante vs. Defensor):</strong> 
                Esta visualización didáctica muestra la distribución de los 6 canales en la banda ISM de 2.4 GHz. 
                Permite comprobar al instante dónde está atacando el perturbador hostil (en rojo) y dónde 
                se encuentra transmitiendo de forma segura el defensor (en verde). Cuando se ejecuta un salto FHSS, 
                la flecha de esquiva traza en vivo la maniobra de evasión hacia la frecuencia protegida.
            </div>
            """,
            unsafe_allow_html=True,
        )

        channels_list = list(range(1, 7))
        ch_labels_duel = [f"Canal {c}<br>({RadioChannel.CHANNEL_FREQUENCIES_MHZ[c]:.0f} MHz)" for c in channels_list]

        defender_powers = []
        attacker_powers = []
        hover_texts_def = []
        hover_texts_att = []

        for c in channels_list:
            if c == current_ch:
                defender_powers.append(tx_obj.tx_power_dbm)
                hover_texts_def.append(f"Canal Activo del Defensor: CH-{c} ({tx_obj.tx_power_dbm:.1f} dBm)")
            else:
                defender_powers.append(0.0)
                hover_texts_def.append(f"Canal en Reserva: CH-{c} (Despejado)")

            if jammer_obj.is_active and c == target_jammer_ch:
                attacker_powers.append(float(jammer_obj.power_dbm))
                hover_texts_att.append(f"Interferencia Hostil EW: CH-{c} ({jammer_obj.power_dbm:.1f} dBm)")
            else:
                attacker_powers.append(0.0)
                hover_texts_att.append(f"Sin Interferencia en CH-{c}")

        fig_duel = go.Figure()

        fig_duel.add_trace(go.Bar(
            name="Defensor (Canal Seguro Sintonizado)",
            x=ch_labels_duel,
            y=defender_powers,
            marker=dict(color="#10B981", line=dict(color="#059669", width=2)),
            hovertext=hover_texts_def,
        ))

        fig_duel.add_trace(go.Bar(
            name="Atacante (Interferencia Hostil EW)",
            x=ch_labels_duel,
            y=attacker_powers,
            marker=dict(color="#EF4444", line=dict(color="#DC2626", width=2)),
            hovertext=hover_texts_att,
        ))

        if is_jamming_evaded:
            idx_from = target_jammer_ch - 1
            idx_to = current_ch - 1
            fig_duel.add_annotation(
                x=ch_labels_duel[idx_to],
                y=tx_obj.tx_power_dbm + 6,
                ax=ch_labels_duel[idx_from],
                ay=jammer_obj.power_dbm + 6,
                xref="x",
                yref="y",
                axref="x",
                ayref="y",
                text=f"¡ATAQUE ESQUIVADO!<br>Salto defensivo a CH-{current_ch}",
                showarrow=True,
                arrowhead=3,
                arrowsize=1.5,
                arrowwidth=2.5,
                arrowcolor="#F59E0B",
                font=dict(color="#FDE68A", size=12, family="monospace"),
                bgcolor="rgba(17, 24, 39, 0.95)",
                bordercolor="#F59E0B",
                borderwidth=1.5,
                borderpad=6,
            )
        elif is_jamming_on_target:
            idx_hit = target_jammer_ch - 1
            fig_duel.add_annotation(
                x=ch_labels_duel[idx_hit],
                y=max(jammer_obj.power_dbm, tx_obj.tx_power_dbm) + 6,
                text="¡CANAL BAJO FUEGO! Preparando salto de emergencia...",
                showarrow=True,
                arrowhead=2,
                arrowsize=1.2,
                arrowwidth=2,
                arrowcolor="#EF4444",
                font=dict(color="#FECACA", size=12, family="monospace"),
                bgcolor="rgba(17, 24, 39, 0.95)",
                bordercolor="#EF4444",
                borderwidth=1.5,
                borderpad=6,
            )

        fig_duel.update_layout(
            template="plotly_dark",
            barmode="group",
            title=dict(
                text="<b>DUELO ESPECTRAL EN VIVO: POSICION DEL DEFENSOR VS FOCO DEL ATACANTE</b>",
                font=dict(size=14, color="#F8FAFC"),
            ),
            xaxis=dict(title="Canales Tácticos ISM (2.4 GHz)", gridcolor="#1F2937"),
            yaxis=dict(title="Nivel de Potencia RF (dBm)", range=[0, 65], gridcolor="#1F2937"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=40, r=40, t=60, b=40),
            height=370,
        )
        st.plotly_chart(fig_duel, width="stretch")

    # TAB 2: DENSIDAD ESPECTRAL Y FORMA DE ONDA
    with tab_psd:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Análisis Físico de RF (FFT PSD & Osciloscopio):</strong> 
                Muestra la Densidad Espectral de Potencia estimada por FFT y la envolvente en el dominio 
                temporal. La línea horizontal discontinua roja marca el <em>Umbral de Saturación / Jamming</em> (-60 dB/Hz). 
                La forma de onda cambia de verde esmeralda (onda limpia) a rojo carmesí (onda contaminada) ante perturbación.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_psd1, col_psd2 = st.columns(2)

        with col_psd1:
            if latest_cs is not None and len(latest_cs.fft_freqs_khz) > 0:
                fig_psd = go.Figure()
                psd_clean = np.nan_to_num(latest_cs.fft_psd_db, nan=-140.0, posinf=0.0, neginf=-140.0)

                fig_psd.add_trace(go.Scatter(
                    x=latest_cs.fft_freqs_khz,
                    y=psd_clean,
                    mode="lines",
                    name="PSD Estimada (FFT)",
                    line=dict(color="#10B981" if threat_cat == "NOMINAL" else "#EF4444", width=2),
                    fill="tozeroy",
                    fillcolor="rgba(16, 185, 129, 0.1)" if threat_cat == "NOMINAL" else "rgba(239, 68, 68, 0.15)",
                ))

                JAMMING_SATURATION_THRESHOLD_DB = -60.0
                fig_psd.add_hline(
                    y=JAMMING_SATURATION_THRESHOLD_DB,
                    line_dash="dash",
                    line_color="#EF4444",
                    line_width=2,
                    annotation_text="Umbral de Saturacion / Jamming (-60 dB/Hz)",
                    annotation_position="top left",
                    annotation_font=dict(color="#EF4444", size=11, family="monospace"),
                )

                max_idx = int(np.argmax(psd_clean))
                peak_freq_khz = float(latest_cs.fft_freqs_khz[max_idx])
                peak_power_db = float(psd_clean[max_idx])

                if threat_cat == "JAMMING":
                    annot_text = "Senal Aplastada por Interferencia"
                    annot_color = "#EF4444"
                else:
                    annot_text = "Senal Legitima Nominal"
                    annot_color = "#10B981"

                fig_psd.add_annotation(
                    x=peak_freq_khz,
                    y=peak_power_db,
                    text=annot_text,
                    showarrow=True,
                    arrowhead=2,
                    arrowsize=1.2,
                    arrowwidth=2,
                    arrowcolor=annot_color,
                    font=dict(color="#FFFFFF", size=11, family="monospace"),
                    bgcolor="rgba(17, 24, 39, 0.9)",
                    bordercolor=annot_color,
                    borderwidth=1,
                    borderpad=4,
                    ay=-40,
                )

                fig_psd.update_layout(
                    template="plotly_dark",
                    title=dict(text="<b>DENSIDAD ESPECTRAL DE POTENCIA (PSD)</b>", font=dict(size=13)),
                    xaxis=dict(title="Frecuencia Banda Base (kHz)", gridcolor="#1F2937"),
                    yaxis=dict(title="Densidad de Potencia (dB/Hz)", gridcolor="#1F2937", range=[-130, -20]),
                    margin=dict(l=40, r=40, t=50, b=40),
                    height=340,
                )
                st.plotly_chart(fig_psd, width="stretch")
            else:
                st.info("Sin datos espectrales activos.")

        with col_psd2:
            if latest_cs is not None and len(latest_cs.composite_waveform) > 0:
                raw_s = latest_cs.composite_waveform[:400]
                samp_rate = st.session_state.radio_channel.sampling_rate_hz
                t_vec = np.arange(len(raw_s)) / (samp_rate / 1e3)

                is_clean = (threat_cat == "NOMINAL")
                wave_color = "#10B981" if is_clean else "#EF4444"
                wave_title = "Onda Limpia (Sin Interferencia)" if is_clean else "Onda Contaminada por Ruido Hostil"

                fig_time = go.Figure()
                fig_time.add_trace(go.Scatter(
                    x=t_vec,
                    y=np.real(raw_s),
                    mode="lines",
                    name="Envolvente Real",
                    line=dict(color=wave_color, width=1.8),
                ))

                fig_time.update_layout(
                    template="plotly_dark",
                    title=dict(text=f"<b>FORMA DE ONDA TEMPORAL - {wave_title.upper()}</b>", font=dict(size=13)),
                    xaxis=dict(title="Tiempo (ms)", gridcolor="#1F2937"),
                    yaxis=dict(title="Amplitud Normalizada", gridcolor="#1F2937"),
                    margin=dict(l=40, r=40, t=50, b=40),
                    height=340,
                )
                st.plotly_chart(fig_time, width="stretch")
            else:
                st.info("Sin muestras temporales en buffer.")

    # TAB 3: EVOLUCION TEMPORAL DE SNR
    with tab_snr:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Evolución Temporal de SNR y Detección de Anomalías:</strong> 
                La gráfica está dividida visualmente en dos zonas de control operacional:
                <br>&bull; <span style="color: #10B981; font-weight: 700;">ZONA SEGURA (> 7.0 dB):</span> Comunicación estable, modulación coherente y HMAC íntegro.
                <br>&bull; <span style="color: #EF4444; font-weight: 700;">ZONA CRÍTICA (< 7.0 dB):</span> Pérdida de paquetes, desincronización y riesgo inminente de derribo de enlace.
                <br>Las estrellas doradas marcan el momento exacto en que el sistema ejecuta el salto FHSS para rescatar el enlace.
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.history_records:
            df_hist = pd.DataFrame(st.session_state.history_records)

            fig_snr = go.Figure()

            CRITICAL_SNR_THRESHOLD = st.session_state.detector.snr_critical_threshold_db

            fig_snr.add_hrect(
                y0=CRITICAL_SNR_THRESHOLD,
                y1=35.0,
                fillcolor="rgba(16, 185, 129, 0.08)",
                layer="below",
                line_width=0,
                annotation_text="ZONA SEGURA (Comunicacion Estable)",
                annotation_position="top left",
                annotation_font=dict(color="#10B981", size=11, family="monospace"),
            )

            fig_snr.add_hrect(
                y0=-15.0,
                y1=CRITICAL_SNR_THRESHOLD,
                fillcolor="rgba(239, 68, 68, 0.12)",
                layer="below",
                line_width=0,
                annotation_text="ZONA CRITICA (Perdida de Enlace / Ataque)",
                annotation_position="bottom left",
                annotation_font=dict(color="#EF4444", size=11, family="monospace"),
            )

            fig_snr.add_trace(go.Scatter(
                x=df_hist["Time_s"],
                y=df_hist["SNR_dB"],
                mode="lines+markers",
                name="SNR Medido (dB)",
                line=dict(color="#38BDF8", width=2.5),
                marker=dict(size=5, color="#0284C7"),
            ))

            fig_snr.add_hline(
                y=CRITICAL_SNR_THRESHOLD,
                line_dash="dash",
                line_color="#EF4444",
                line_width=2,
                annotation_text=f"Umbral Critico ({CRITICAL_SNR_THRESHOLD:.1f} dB)",
                annotation_position="bottom right",
                annotation_font=dict(color="#EF4444", size=11),
            )

            hops = [e for e in fhss_obj.hop_history]
            if hops:
                hop_times = [h.timestamp for h in hops]
                matching_snrs = []
                for ht in hop_times:
                    sub = df_hist[np.isclose(df_hist["Time_s"], ht, atol=0.6)]
                    matching_snrs.append(sub["SNR_dB"].values[0] if len(sub) > 0 else CRITICAL_SNR_THRESHOLD)

                fig_snr.add_trace(go.Scatter(
                    x=hop_times,
                    y=matching_snrs,
                    mode="markers",
                    name="Salto FHSS de Rescate",
                    marker=dict(
                        symbol="star",
                        size=14,
                        color="#F59E0B",
                        line=dict(color="#B45309", width=1.5),
                    ),
                    text=[f"Salto: CH-{h.from_channel} -> CH-{h.to_channel}" for h in hops],
                    hoverinfo="text+x+y",
                ))

            fig_snr.update_layout(
                template="plotly_dark",
                title=dict(text="<b>HISTORIAL DE SNR EN TIEMPO REAL CON ZONAS DE CONTROL OPERACIONAL</b>", font=dict(size=14)),
                xaxis=dict(title="Tiempo de Mision (segundos)", gridcolor="#1F2937"),
                yaxis=dict(title="Relacion SNR (dB)", gridcolor="#1F2937", range=[-10, 32]),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(l=40, r=40, t=60, b=40),
                height=370,
            )
            st.plotly_chart(fig_snr, width="stretch")
        else:
            st.info("Sin registros cronologicos de SNR.")

    # TAB 4: MATRIZ DE RENDIMIENTO Q-LEARNING
    with tab_qlearning:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Matriz de Rendimiento Espectral (Algoritmo Q-Learning):</strong> 
                Cada canal posee un peso de recompensa acumulada Q(c). Los canales en verde representan 
                frecuencias limpias preferidas por el algoritmo. Los canales en rojo indican frecuencias 
                penalizadas por interferencia recurrente. El borde brillante destaca el <em>Canal Activo Actual</em>.
            </div>
            """,
            unsafe_allow_html=True,
        )

        q_dict = fhss_obj.q_agent.get_q_values()
        channels = sorted(list(q_dict.keys()))
        q_values = [q_dict[c] for c in channels]

        bar_colors = []
        bar_labels = []
        border_widths = []
        border_colors = []

        for c, q in zip(channels, q_values):
            if q >= 8.0:
                bar_colors.append("#10B981")
                bar_labels.append("Preferido (Limpio)")
            elif q >= 0.0:
                bar_colors.append("#F59E0B")
                bar_labels.append("Neutral")
            else:
                bar_colors.append("#EF4444")
                bar_labels.append("Evitar - Atacado")

            if c == current_ch:
                border_widths.append(4)
                border_colors.append("#38BDF8")
            else:
                border_widths.append(1)
                border_colors.append("#1F2937")

        fig_q = go.Figure()
        fig_q.add_trace(go.Bar(
            x=[f"CH-{c}<br>({RadioChannel.CHANNEL_FREQUENCIES_MHZ[c]:.0f} MHz)" for c in channels],
            y=q_values,
            text=[f"{q:+.1f}<br><b>{lbl}</b>" for q, lbl in zip(q_values, bar_labels)],
            textposition="auto",
            marker=dict(
                color=bar_colors,
                line=dict(color=border_colors, width=border_widths),
            ),
        ))

        fig_q.update_layout(
            template="plotly_dark",
            title=dict(
                text=f"<b>VALORES Q DE LOS CANALES TACTICOS (CANAL ACTIVO: CH-{current_ch})</b>",
                font=dict(size=14, color="#F8FAFC"),
            ),
            xaxis=dict(title="Canales Espectrales ISM (2.4 GHz)", gridcolor="#1F2937"),
            yaxis=dict(title="Valor de Calidad Q(c)", gridcolor="#1F2937"),
            margin=dict(l=40, r=40, t=60, b=40),
            height=370,
        )
        st.plotly_chart(fig_q, width="stretch")

    # TAB 5: VIGILANCIA CINEMATICA 2D
    with tab_geo:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Vigilancia Cinemática 2D y Detección de Suplantación (GPS Spoofing):</strong> 
                La línea continua verde representa la trayectoria física real verificada criptográficamente con HMAC-SHA256. 
                Los marcadores en cruz roja (X) representan coordenadas falsas inyectadas por el adversario, 
                bloqueadas en tiempo real por el filtro de velocidad cinemática y la firma digital.
            </div>
            """,
            unsafe_allow_html=True,
        )

        legit_pts = st.session_state.trajectory_legit
        spoofed_pts = st.session_state.trajectory_spoofed_rejected

        col_g1, col_g2 = st.columns([3, 1])

        with col_g2:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 14px; margin-bottom: 12px;">
                    <div style="font-size: 11px; font-weight: 700; color: #94A3B8; text-transform: uppercase;">Estadísticas de Navegación</div>
                    <div style="margin-top: 10px;">
                        <span style="font-size: 12px; color: #10B981; font-weight: 600;">Paquetes Legítimos Aceptados:</span>
                        <div style="font-size: 22px; font-weight: 700; color: #F1F5F9; font-family: monospace;">{st.session_state.legit_accepted_count}</div>
                    </div>
                    <div style="margin-top: 10px;">
                        <span style="font-size: 12px; color: #EF4444; font-weight: 600;">Ataques de Spoofing Bloqueados:</span>
                        <div style="font-size: 22px; font-weight: 700; color: #EF4444; font-family: monospace;">{st.session_state.spoofed_blocked_count}</div>
                    </div>
                    <div style="margin-top: 10px; font-size: 11px; color: #64748B; border-top: 1px solid #1E293B; padding-top: 8px;">
                        Autenticación simétrica: HMAC-SHA256<br>
                        Filtro cinemático: &le; {st.session_state.detector.max_physical_speed_mps:.0f} m/s
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_g1:
            fig_geo = go.Figure()

            if legit_pts:
                lats = [p[0] for p in legit_pts]
                lons = [p[1] for p in legit_pts]
                fig_geo.add_trace(go.Scatter(
                    x=lons,
                    y=lats,
                    mode="lines+markers",
                    name="Trayectoria Real Verificada (HMAC Valido)",
                    line=dict(color="#10B981", width=2.5),
                    marker=dict(size=6, color="#059669"),
                ))
                fig_geo.add_trace(go.Scatter(
                    x=[lons[-1]],
                    y=[lats[-1]],
                    mode="markers",
                    name="Posicion Actual del UAV",
                    marker=dict(size=12, color="#38BDF8", symbol="circle"),
                ))

            if spoofed_pts:
                s_lats = [p[0] for p in spoofed_pts]
                s_lons = [p[1] for p in spoofed_pts]
                fig_geo.add_trace(go.Scatter(
                    x=s_lons,
                    y=s_lats,
                    mode="markers",
                    name="Coordenadas Falsas Rechazadas (Spoofing Bloqueado)",
                    marker=dict(size=11, color="#EF4444", symbol="x", line=dict(width=2.5, color="#DC2626")),
                ))

            fig_geo.update_layout(
                template="plotly_dark",
                title=dict(text="<b>RADAR DE SEGUIMIENTO TACTICO 2D</b>", font=dict(size=14)),
                xaxis=dict(title="Longitud", gridcolor="#1F2937"),
                yaxis=dict(title="Latitud", gridcolor="#1F2937"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(l=40, r=40, t=60, b=40),
                height=380,
            )
            st.plotly_chart(fig_geo, width="stretch")

    # TAB 6: BITACORA OPERACIONAL
    with tab_log:
        st.markdown(
            """
            <div class="desc-block">
                <strong>Registro de Auditoría Operacional (Tactical Events Log):</strong> 
                Consignación cronológica de eventos de conmutación FHSS, anomalías detectadas, latencias de 
                reacción y decisiones autónomas tomadas por el controlador defensivo.
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.tactical_events:
            df_events = pd.DataFrame(st.session_state.tactical_events)
            st.dataframe(df_events, width="stretch", hide_index=True)
        else:
            st.info("Registro de auditoria operacional sin incidencias activas.")

    # 4. Panel de Auditoria Matematica en Vivo (Modo Demostracion)
    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)

    with st.expander("Auditoría de Motor en Tiempo Real (Modo Demostración)", expanded=False):
        st.markdown(
            """
            <div style="font-size: 13px; color: #94A3B8; margin-bottom: 12px; line-height: 1.5;">
                Este panel expone en tiempo real los registros internos del procesador DSP, criptografía simétrica HMAC y 
                aprendizaje por refuerzo adaptativo Q-Learning, certificando ante el jurado la autenticidad matemática 
                de cada cálculo efectuado en el ciclo actual de la simulación.
            </div>
            """,
            unsafe_allow_html=True,
        )

        a_col1, a_col2, a_col3 = st.columns(3)

        with a_col1:
            prng_hash_display = st.session_state.get('last_prng_hash', 'N/A')
            hmac_display = st.session_state.get('last_hmac_token', 'N/A')
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 14px;">
                    <div style="font-size: 11px; font-weight: 700; color: #38BDF8; letter-spacing: 0.8px;">1. CRIPTOGRAFÍA & PRNG DE ENLACE</div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 8px;"><b>Semilla Maestra Compartida:</b> <code style="color: #F1F5F9;">{fhss_obj.shared_seed}</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;"><b>Época Actual de Salto:</b> <code style="color: #F1F5F9;">#{fhss_obj.hop_epoch}</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 6px;"><b>Hash SHA-256 Época PRNG:</b></div>
                    <div style="font-size: 10px; color: #F1F5F9; font-family: monospace; word-break: break-all; background-color: #0B0F19; padding: 4px 6px; border-radius: 4px; margin-top: 2px;">{prng_hash_display}</div>
                    <div style="margin-top: 6px; font-size: 12px; color: #94A3B8;"><b>Token Criptográfico HMAC-SHA256:</b></div>
                    <div style="font-size: 10px; color: #10B981; font-family: monospace; word-break: break-all; background-color: #0B0F19; padding: 4px 6px; border-radius: 4px; margin-top: 2px;">{hmac_display}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with a_col2:
            q_raw = fhss_obj.q_agent.get_q_values()
            q_lines = "".join([f"<div style='margin-bottom: 2px;'>Canal {ch} ({RadioChannel.CHANNEL_FREQUENCIES_MHZ[ch]:.0f} MHz): <b style='color: {'#10B981' if q_raw[ch] >= 8.0 else ('#F59E0B' if q_raw[ch] >= 0.0 else '#EF4444')};'>{q_raw[ch]:+.3f}</b></div>" for ch in sorted(q_raw.keys())])
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 14px;">
                    <div style="font-size: 11px; font-weight: 700; color: #38BDF8; letter-spacing: 0.8px;">2. MATRIZ NUMÉRICA Q-LEARNING (Q-VALUES)</div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 8px;"><b>Tasa de Aprendizaje (&alpha;):</b> <code style="color: #F1F5F9;">{fhss_obj.q_agent.learning_rate}</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 6px;"><b>Pesos Numéricos Reales Q(c):</b></div>
                    <div style="font-size: 11px; font-family: monospace; background-color: #0B0F19; padding: 6px 8px; border-radius: 4px; margin-top: 4px;">
                        {q_lines}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with a_col3:
            n_bytes = st.session_state.get('total_bytes_processed', 0)
            dsp_lat = st.session_state.get('dsp_latency_us', 0.0)
            det_lat = st.session_state.get('det_latency_us', 0.0)
            z_score_val = latest_det.snr_z_score if latest_det else 0.0
            ml_score_val = latest_det.ml_anomaly_score if latest_det else 0.0

            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 6px; padding: 14px;">
                    <div style="font-size: 11px; font-weight: 700; color: #38BDF8; letter-spacing: 0.8px;">3. TELEMETRÍA DE CÓMPUTO EN TIEMPO REAL</div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 8px;"><b>Volumen Procesado:</b> <code style="color: #F1F5F9;">{n_bytes:,} Bytes</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;"><b>Latencia Síntesis DSP / FFT:</b> <code style="color: #F1F5F9;">{dsp_lat:.1f} &mu;s</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;"><b>Latencia Verificación HMAC & ML:</b> <code style="color: #F1F5F9;">{det_lat:.1f} &mu;s</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;"><b>Z-Score Instantáneo SNR:</b> <code style="color: {'#EF4444' if z_score_val < -2.0 else '#10B981'};">{z_score_val:+.2f} &sigma;</code></div>
                    <div style="font-size: 12px; color: #94A3B8; margin-top: 4px;"><b>Isolation Forest Score:</b> <code style="color: {'#EF4444' if ml_score_val < 0.0 else '#10B981'};">{ml_score_val:+.4f}</code></div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ==========================================
# BUCLE DE EJECUCION CONTINUA AL FINAL
# ==========================================
if auto_run:
    run_simulation_step()
    time.sleep(0.4)
    st.rerun()
