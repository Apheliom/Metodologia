# UNIDAD 2: PLANTEAMIENTO DEL PROBLEMA Y OBJETIVOS DE INVESTIGACIÓN

**Proyecto de Investigación / Trabajo Especial de Grado en Ingeniería en Sistemas y Telecomunicaciones**  
**Normas Metodológicas:** Estándar Metodológico Venezolano (Fidias Arias / UPEL) y Estándares Internacionales (IEEE / APA 7ma Edición)  
**Línea de Investigación:** Ciberseguridad, Redes de Comunicaciones Tácticas y Sistemas Autónomos  

---

## TÍTULO TENTATIVO DEL PROYECTO

> **"DESARROLLO DE UN SISTEMA AUTÓNOMO DE DETECCIÓN DE ANOMALÍAS ESPECTRALES Y CONMUTACIÓN RESILIENTE (FHSS) MEDIANTE APRENDIZAJE POR REFUERZO Y AUTENTICACIÓN CRIPTOGRÁFICA PARA ENLACES DE COMUNICACIONES TÁCTICAS"**

---

## 1. PLANTEAMIENTO DEL PROBLEMA

### 1.1 Contextualización Macro (Ámbito Internacional / Estado del Arte)

En el escenario geopolítico, industrial y tecnológico contemporáneo, la continuidad operativa de las plataformas autónomas y de defensa depende de manera crítica de la confiabilidad de sus enlaces inalámbricos en el espectro electromagnético. La masificación de Vehículos Aéreos No Tripulados (UAV), redes de sensores distribuidos, estaciones terrestres móviles y centros de Mando y Control (C2) ha consolidado a la **Guerra Electrónica (Electronic Warfare - EW)** como un dominio transversal de vulnerabilidad y disputa tecnológica.

Dentro de la doctrina internacional de telecomunicaciones y seguridad de la información, el espectro radioeléctrico constituye un medio compartido y físicamente expuesto. A diferencia de los enlaces cableados o de fibra óptica, cualquier señal irradiada al espacio libre puede ser interceptada, analizada, degradada o falsificada por un adversario sin requerir acceso físico a los nodos terminales. En la actualidad, las amenazas radioeléctricas intencionales se agrupan principalmente en dos vectores de ataque altamente disruptivos:

1. **Ataques de Denegación de Servicio Electromagnético (Jamming):** Consisten en la emisión deliberada de interferencia de alta potencia (como ruido blanco gaussiano aditivo, señales puntuales de banda estrecha o barridos de banda ancha) sobre la frecuencia portadora del enlace legítimo. Su propósito es colapsar la Relación Señal-Ruido (SNR) en el receptor, saturar las etapas de radiofrecuencia, provocar el desenganche del sincronismo de trama y ocasionar la pérdida sostenida de telemetría y control.
2. **Ataques de Engaño y Suplantación de Identidad (Telemetry / GPS Spoofing):** Consisten en la inyección activa de señales falsificadas o paquetes adulterados que imitan la estructura sintáctica del protocolo legítimo. Mediante esta técnica, un atacante busca inducir desplazamientos fantasma en la trayectoria estimada, corromper la conciencia situacional del operador C2 o secuestrar la lógica de navegación de una plataforma no tripulada.

De acuerdo con los lineamientos de organismos internacionales como el Instituto de Ingenieros Eléctricos y Electrónicos (IEEE Communications Society) y la Unión Internacional de Telecomunicaciones (ITU-R), la resiliencia moderna en comunicaciones críticas exige abandonar las arquitecturas de portadora estática. El abaratamiento y la disponibilidad comercial de plataformas de Radio Definida por Software (SDR) permiten hoy que actores con presupuestos reducidos ejecuten ataques sofisticados de saturación espectral y suplantación digital contra sistemas tácticos o civiles de alto valor.

---

### 1.2 Contextualización Meso y Micro (Ámbito Regional, Nacional e Institucional)

En el ámbito latinoamericano, nacional y en los entornos académicos y productivos venezolanos, la mayor parte de los prototipos de telemetría, monitoreo remoto, inspección aérea con drones y enlaces punto a punto operan en bandas libres no licenciadas, particularmente en la **banda ISM de 2.4 GHz** (2412 MHz a 2462 MHz en esquemas canalizados estándar). Aunque esta banda favorece el despliegue ágil y de bajo costo, presenta una elevada exposición tanto a congestión accidental como a interferencias deliberadas.

En las implementaciones convencionales observadas en proyectos regionales e institucionales, persisten tres debilidades estructurales críticas cuando el enlace enfrenta un escenario hostil:

- **Dependencia de la Conmutación Manual:** Ante la caída abrupta de la calidad del enlace, la reconfiguración del canal suele requerir la intervención del operador humano. Este proceso introduce latencias de varios segundos o incluso minutos, lapso suficiente para que una aeronave no tripulada pierda la ruta de retorno, colisione o quede completamente incomunicada.
- **Predecibilidad en el Salto de Frecuencia Tradicional (FHSS Rígido):** Muchos sistemas que implementan Espectro Ensanchado por Salto de Frecuencia utilizan tablas de salto secuenciales o deterministas sin entropía criptográfica ni retroalimentación histórica ($CH\text{-}1 \rightarrow CH\text{-}2 \rightarrow CH\text{-}3$). Un perturbador inteligente (*Smart Follower Jammer*) puede inferir el patrón tras pocas iteraciones o saturar simultáneamente los canales siguientes.
- **Insuficiencia de la Verificación de Integridad por Suma de Comprobación:** Numerosos protocolos ligeros de telemetría delegan la integridad del paquete únicamente en códigos de detección de errores como CRC-32. Si bien un CRC detecta corrupción aleatoria inducida por ruido físico, resulta completamente ineficaz frente a un atacante de *Spoofing*, dado que el adversario puede recalcular el CRC válido de cualquier coordenada falsificada e inyectarla en el receptor.

Esta brecha tecnológica evidencia la necesidad de investigar y desarrollar soluciones de **Contramedidas Electrónicas (ECCM)** integradas en software, capaces de ejecutar detección autónoma multicapa y conmutación inteligente en milisegundos sin depender de hardware militar propietario inaccesible en el entorno universitario.

---

### 1.3 Análisis de Síntomas, Causas, Consecuencias y Control del Pronóstico

Siguiendo la metodología diagnóstica propuesta por Fidias Arias y Méndez para la caracterización científica de problemas de ingeniería, se desglosa la problemática mediante sus indicadores observables, factores etiológicos, impacto proyectado y mecanismo de intervención:

| Dimensión | Descripción Metodológica del Problema |
| :--- | :--- |
| **Síntomas** | Descenso abrupto de la Relación Señal-Ruido por debajo del umbral operativo crítico ($SNR < 7.0\text{ dB}$) y colapso físico de modulación ($SNR < 3.0\text{ dB}$); incremento acelerado en la tasa de paquetes perdidos o corruptos; saltos geográficos anómalos que superan el límite cinemático físico de la plataforma ($> 65.0\text{ m/s}$ frente a una velocidad crucero nominal de $22.0\text{ m/s}$); inestabilidad en la consola de supervisión C2. |
| **Causas** | Emisión hostil de perturbación electromagnética en modalidades puntual (*Spot*), de barrido (*Barrage*) o pulsada (*Pulsed*); ausencia de códigos criptográficos de autenticación por mensaje en la capa de enlace; carencia de modelos estadísticos y de aprendizaje automático para discriminar ruido natural frente a ataques dirigidos; ausencia de memoria adaptativa para evitar frecuencias previamente atacadas. |
| **Consecuencias (Pronóstico)** | Pérdida total de control y telemetría de activos autónomos o aeronaves no tripuladas; desvío deliberado de rutas de navegación por aceptación de coordenadas falsificadas; vulnerabilidad crítica ante ataques de bajo costo basados en SDR; imposibilidad de garantizar disponibilidad, integridad y autenticidad en misiones sensibles. |
| **Control del Pronóstico (Solución Propuesta)** | Diseño e implementación de un sistema autónomo ECCM de defensa en profundidad que combine análisis espectral digital (FFT/Welch PSD), detección híbrida de anomalías (Z-score estadístico, validación cinemática y modelo no supervisado `IsolationForest`), autenticación simétrica en tiempo constante (`HMAC-SHA256`), y una máquina de estados finitos FHSS con generación pseudoaleatoria sincronizada (`PRNG` basado en `SHA-256`) optimizada mediante Aprendizaje por Refuerzo (`Q-Learning`). |

En síntesis, de no incorporarse mecanismos autónomos de discriminación espectral, validación criptográfica por trama y evasión adaptativa, los enlaces tácticos de telemetría continuarán operando en estado de indefensión frente a perturbaciones de guerra electrónica, comprometiendo tanto la seguridad operacional como la confiabilidad de las misiones automatizadas.

---

### 1.4 Formulación del Problema (Interrogante Principal)

En virtud del diagnóstico expuesto y de los vacíos detectados en las arquitecturas convencionales, se plantea la siguiente interrogante central de investigación:

> **¿De qué manera el diseño e implementación de un sistema autónomo fundamentado en procesamiento digital de señales, detección híbrida de anomalías, autenticación criptográfica HMAC-SHA256 y aprendizaje por refuerzo (Q-Learning) permite mitigar ataques de guerra electrónica (Jamming y Spoofing) mediante la conmutación resiliente de frecuencia en enlaces de comunicaciones tácticas?**

---

### 1.5 Sistematización del Problema (Interrogantes Específicas)

Para dar respuesta estructurada a la interrogante general, el problema se desagrega en cuatro preguntas específicas orientadoras del desarrollo técnico y experimental:

1. ¿Qué parámetros físicos, espectrales y estadísticos del canal inalámbrico en banda ISM de 2.4 GHz permiten modelar con fidelidad los efectos de atenuación, ruido térmico AWGN, interferencia hostil y anomalías cinemáticas de telemetría?
2. ¿Cómo articular una arquitectura defensiva multicapa que integre autenticación criptográfica HMAC-SHA256, análisis estadístico Z-score, aprendizaje automático no supervisado y una política adaptativa Q-Learning sobre un generador PRNG sincronizado para ejecutar saltos de frecuencia no predecibles?
3. ¿Qué estructura modular de software y qué componentes de visualización interactiva permiten simular de forma dual, didáctica y auditable tanto la configuración de ataques de guerra electrónica como la respuesta autónoma de la estación defensiva C2 en tiempo real?
4. ¿Cuál es el comportamiento cuantitativo del sistema frente a escenarios controlados de Jamming y Spoofing en términos de latencia de reacción, preservación de la integridad de trayectoria, penalización de canales hostiles y recuperación de la relación SNR?

---

## 2. OBJETIVOS DE LA INVESTIGACIÓN

### 2.1 Objetivo General

**Desarrollar un prototipo de sistema autónomo de detección de anomalías espectrales y conmutación resiliente de frecuencia (FHSS), fundamentado en procesamiento digital de señales (DSP), autenticación criptográfica HMAC-SHA256 y aprendizaje por refuerzo (Q-Learning), para mitigar ataques de guerra electrónica (Jamming y Spoofing) en enlaces de comunicaciones tácticas.**

---

### 2.2 Objetivos Específicos

En correspondencia directa con las interrogantes sistematizadas y siguiendo la secuencia metodológica de proyectos tecnológicos e ingenieriles (Taxonomía de Bloom aplicada a investigación y desarrollo):

1. **Modelar matemáticamente y simular el canal de radiofrecuencia táctico** en la banda ISM de 2.4 GHz (6 canales discretos entre 2412 MHz y 2462 MHz), incorporando pérdida de trayectoria en espacio libre, piso de ruido térmico AWGN, estimación de Densidad Espectral de Potencia (Welch PSD) y generadores configurables de interferencia hostil (`SPOT`, `BARRAGE`, `PULSED`) y suplantación de telemetría (`POSITION_JUMP`, `STEALTH_DRIFT`, `KINEMATIC_EXCESS`).
2. **Diseñar la arquitectura defensiva inteligente multinivel**, articulando un firewall criptográfico a nivel de trama mediante `HMAC-SHA256` en tiempo constante, un detector híbrido basado en umbral crítico de SNR, puntaje Z-score, coherencia física de velocidad y `IsolationForest`, junto con un controlador de estados finitos FHSS asistido por un generador pseudoaleatorio sincronizado (`PRNG` con `SHA-256`) y un selector adaptativo `Q-Learning`.
3. **Implementar la plataforma de software modular y su consola dual de operación** en lenguaje Python, integrando un módulo ofensivo de Guerra Electrónica (EW) y una estación defensiva de Mando y Control (C2) sobre `Streamlit` y `Plotly`, incorporando paneles narrativos, diagramas autoexplicativos en tiempo real y un módulo de auditoría matemática en vivo.
4. **Evaluar el desempeño operacional y la resiliencia del prototipo** ante escenarios reproducibles de ataque estático y adaptativo, midiendo la latencia de procesamiento y conmutación, el bloqueo efectivo de tramas apócrifas, la convergencia de los pesos $Q(c)$ en la selección de canales limpios y el restablecimiento sostenido del SNR en zona segura.

---

## 3. JUSTIFICACIÓN DE LA INVESTIGACIÓN

### 3.1 Justificación Técnica y Operacional

Desde el punto de vista ingenieril y operacional, la vulnerabilidad de los enlaces tácticos y de plataformas no tripuladas frente a interferencias asimétricas representa un riesgo crítico de indisponibilidad y secuestro lógico. La facilidad con la que se pueden adquirir transceptores SDR de bajo costo contrasta con el elevado costo económico y estratégico de las aeronaves o sistemas remotos que dependen de enlaces estáticos.

El sistema desarrollado aporta una arquitectura de **Contramedidas Electrónicas (ECCM)** completamente autónoma que elimina el tiempo muerto asociado a la intervención humana. Al integrar detección rápida en banda base, persistencia controlada contra falsos positivos y conmutación coordinada sin transmisión explícita del próximo canal en el aire, el enlace mantiene su operatividad frente a perturbadores fijos y obliga a los perturbadores seguidores a una persecución constante sobre espectro penalizado.

### 3.2 Justificación Teórica y Científica

La presente investigación posee un marcado valor interdisciplinario al unificar cuatro áreas fundamentales de la Ingeniería en Telecomunicaciones y las Ciencias de la Computación dentro de un entorno cohesivo y verificable:

- **Procesamiento Digital de Señales (DSP):** Implementación computacional de portadoras trasladadas a frecuencia intermedia, cálculo de relación señal-ruido en escala logarítmica, simulación de aislamiento pasa-banda y estimación espectral mediante el periodograma de Welch.
- **Inteligencia Artificial y Aprendizaje Automático:** Sinergia entre aprendizaje no supervisado (`IsolationForest`) para detectar comportamientos anómalos en variables acopladas (SNR, Z-score y velocidad aparente) y aprendizaje por refuerzo (`Q-Learning` con actualización incremental $Q(c) \leftarrow Q(c) + \alpha [R(c) - Q(c)]$) para construir memoria espectral sobre la calidad histórica de cada canal.
- **Criptografía Aplicada a Enlaces de Datos:** Sustitución de validaciones débiles basadas exclusivamente en CRC por autenticación simétrica `HMAC-SHA256` comparada en tiempo constante (`hmac.compare_digest`), mitigando tanto la inyección de paquetes falsificados como ataques de canal lateral por temporización.
- **Teoría de Control y Máquinas de Estados Finitos (FSM):** Formalización determinista del ciclo de vida de la amenaza (`MONITORING`, `CONFIRMING`, `HOPPING`, `SECURED`) para evitar oscilaciones innecesarias ante perturbaciones transitorias aisladas.

### 3.3 Justificación Metodológica

En el plano metodológico, este trabajo sigue rigurosamente los lineamientos de investigación tecnológica y proyectiva establecidos en la normativa académica venezolana (Fidias Arias; Manual UPEL) en armonía con estándares internacionales de ingeniería (IEEE y APA 7ma Edición). El producto resultante no solo cumple con una función técnica de simulación, sino que se consolida como una herramienta pedagógica y de auditoría experimental abierta.

Gracias a la arquitectura de consola dual (Módulo Ofensivo EW y Estación Defensiva C2) y al panel de auditoría matemática en vivo, docentes, investigadores y jurados evaluadores pueden reproducir experimentos controlados, inspeccionar en microsegundos la latencia de cómputo, verificar los hashes PRNG y tokens HMAC generados por ciclo, y observar gráficamente la maniobra de evasión de frecuencia sin ambigüedades conceptuales.

### 3.4 Justificación Económica y Social

En términos económicos y académicos, el desarrollo de un banco de pruebas integral en software libre basado en Python evita la adquisición inicial de equipamiento especializado de guerra electrónica y analizadores de espectro de laboratorio cuyo costo resulta prohibitivo para muchas instituciones universitarias. Esto democratiza la formación de talento humano nacional en áreas estratégicas de ciberdefensa, telecomunicaciones seguras y protección de infraestructuras críticas, sentando bases sólidas para futuras fases de implementación sobre hardware SDR real.

---

## 4. DELIMITACIÓN Y ALCANCE DE LA INVESTIGACIÓN

Para garantizar la viabilidad técnica, la profundidad analítica y la objetividad en la evaluación experimental, el estudio se delimita bajo cuatro dimensiones precisas:

- **Delimitación Temática:** El proyecto se circunscribe a los mecanismos de seguridad y resiliencia en las capas Física y de Enlace de Datos (Capas 1 y 2 del modelo de referencia OSI/ISO). Específicamente, se evalúa la banda ISM de 2.4 GHz segmentada en 6 canales tácticos discretos (2412 MHz, 2422 MHz, 2432 MHz, 2442 MHz, 2452 MHz y 2462 MHz) frente a ataques simulados de *Jamming* y *Spoofing*. No contempla en esta etapa el enrutamiento de red multicapa ni cifrado de capa de aplicación extremo a extremo distinto a la autenticación HMAC de trama.
- **Delimitación Espacial:** La evaluación se realiza mediante un entorno de simulación cinemática controlada que modela la telemetría de una plataforma aérea no tripulada (UAV táctico) desplazándose bajo dinámica de vuelo nominal (velocidad crucero de 22.0 m/s y umbral físico máximo de 65.0 m/s) sobre coordenadas geográficas de referencia.
- **Delimitación Temporal:** El alcance corresponde al diseño, codificación, verificación unitaria y validación funcional del prototipo de simulación dentro del período académico vigente de la asignatura / proyecto de investigación, ejecutando pruebas en ciclos discretos en tiempo simulado ($T+1.0\text{ s}$ por iteración) y mediciones de latencia de cómputo en tiempo real.
- **Delimitación Tecnológica:** El prototipo está implementado íntegramente en lenguaje Python (versión 3.10 o superior), apoyándose en las bibliotecas científicas `NumPy`, `SciPy`, `Scikit-Learn` y `Pandas` para el motor matemático y de aprendizaje automático, junto con `Plotly` y `Streamlit` para el desarrollo de la interfaz visual interactiva dual sin dependencia de hardware propietario externo.

---

## 5. REFERENCIAS METODOLÓGICAS Y TÉCNICAS BASE

- Arias, F. G. (2012). *El proyecto de investigación: Introducción a la metodología científica* (6ta ed.). Editorial Episteme.
- Stallings, W. (2017). *Cryptography and Network Security: Principles and Practice* (7th ed.). Pearson.
- Sutton, R. S., & Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2nd ed.). MIT Press.
- Universidad Pedagógica Experimental Libertador [UPEL]. (2016). *Manual de Trabajos de Grado de Especialización y Maestría y Tesis Doctorales* (5ta ed.). FEDUPEL.
- Liu, F. T., Ting, K. M., & Zhou, Z.-H. (2008). Isolation Forest. *2008 Eighth IEEE International Conference on Data Mining*, 413-422.
