# Hallazgos Tecnicos, Criptograficos y de UI/UX (findings.md)

## 1. Actualizacion de Seguridad y Contramedidas Electronicas (ECCM)

### 1.1 Autenticacion HMAC-SHA256 (`core/radio_channel.py`, `core/transmitter.py`, `defense/detector.py`)
- Se implemento la clave compartida de grado tactico `SHARED_TACTICAL_SECRET = b"ECCM-TACTICAL-KEY-DELTA-9"`.
- Los paquetes legibles portan `hmac_token` computado sobre la representacion canonica del paquete.
- En `attacks/spoofer.py`, el atacante simula la inyeccion con claves falsas (`ADVERSARY_FAKE_KEY`).
- En `defense/detector.py`, la verificacion se ejecuta con `hmac.compare_digest`. El fallo de autenticacion genera clasificacion inmediata `SPOOFING_CRYPTO_FAIL`, bloqueando la inyeccion a nivel logico antes de tocar el subsistema de navegacion.

### 1.2 Algoritmo de Salto Pseudoaleatorio PRNG Sincronizado (`defense/fhss_controller.py`)
- Semilla compartida `PRNG_SHARED_SEED = 133742`.
- El controlador deriva la secuencia pseudoaleatoria de canales de contingencia combinando la semilla y el contador de epoca mediante hashing SHA-256 (`Random(seed_int).shuffle()`).

### 1.3 Aprendizaje por Refuerzo Ligero Q-Learning (`defense/fhss_controller.py`)
- Clase `QLearningChannelSelector` manteniendo vector de valor $Q(c)$ para los canales 1 a 6.
- Actualizacion por ciclo:
  $$Q(c) \leftarrow Q(c) + \alpha [R(c) - Q(c)]$$
  con tasa de aprendizaje $\alpha = 0.25$.
- Recompensas: $R = -30.0$ ante Jamming; $R = -15.0$ ante Spoofing; $R = +12.0$ ante transmision nominal.
- El orquestador FHSS filtra los candidatos PRNG seleccionando aquel con mayor reputacion $Q(c)$, evitando canales castigados por perturbacion hostil recurrente.

## 2. Corrección del Modelo Electromagnético del Jammer (`attacks/jammer.py`)
- **Problema Detectado por el Usuario:** Al configurar el Jammer en un canal fijo (ej: `Canal Fijo 1`), el defensor saltaba a otros canales (CH-3, CH-4), pero el jammer parecía seguir atacando a todos porque el sistema continuaba saltando indefinidamente.
- **Causa Raíz:** En `attacks/jammer.py`, la atenuación fuera de banda para canales distantes (`channel_delta >= 2`) estaba configurada en un valor genérico de `-55 dB`. Con una potencia de emisión de $42\text{ dBm}$, la potencia residual en cualquier canal era $42 - 55 = -13\text{ dBm}$. Frente a una potencia de recepción de $-12\text{ dBm}$, la relación SNR resultaba en $+1.0\text{ dB}$, por debajo del umbral crítico ($7\text{ dB}$). En consecuencia, el detector clasificaba erróneamente todos los canales como atacados.
- **Solución Implementada:**
  - En modo `SPOT` (puntual):
    - Canal objetivo ($\Delta = 0$): Impacto directo ($42\text{ dBm}$, colapso a $-54\text{ dB}$).
    - Canal adyacente ($\Delta = 1$): Aislamiento pasa-banda de $-65\text{ dB}$ (SNR residual $\approx +11\text{ dB} > 7\text{ dB}$, enlace operativo).
    - Canales distantes ($\Delta \ge 2$): Aislamiento total de filtro RF (`return None, None`), SNR nominal ($22.5\text{ dB}$).
  - En modo `BARRAGE`: Perturba únicamente la banda objetivo $\Delta \le 1$. Para $\Delta \ge 2$ retorna canal despejado.
- **Propósito del Selector de Modo de Canal:**
  - **Canal Fijo (1..6):** Simula un perturbador estático. Al saltar el defensor a otro canal, la comunicación se restablece en verde y el jammer queda disparando en vacío (demostración de evasión exitosa).
  - **Sintonizar en Canal Activo (Auto):** Simula un perturbador seguidor (Smart Follower Jammer) que persigue continuamente al defensor cada vez que cambia de canal.

## 3. Dependencias Consolidadas
- `numpy>=1.24.0`
- `scipy>=1.10.0`
- `scikit-learn>=1.2.0`
- `pandas>=2.0.0`
- `streamlit>=1.67.0`
- `plotly>=5.18.0`
