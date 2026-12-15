# Sistema Autonomo de Comunicaciones Tacticas (ECCM / Guerra Electronica)
### Prototipo de Investigacion en Ingenieria de Sistemas y Telecomunicaciones
**Dominio:** Guerra Electronica (EW) | Contramedidas Electronicas (ECCM) | Radio Definida por Software (SDR) | Machine Learning

---

## 1. Descripcion General del Sistema
Este sistema simula un radioenlace tactico de comunicaciones militares sometido a agresiones en el espectro electromagnetico:
- **Interferencia Hostil (Jamming DoS):** Inyeccion de alta densidad espectral de potencia en el canal activo, provocando el colapso abrupto de la relacion senal-ruido (SNR) y la perdida de sincronismo de trama.
- **Suplantacion de Senal (GPS Spoofing / Deception):** Intrusiones hostiles que inyectan coordenadas adulteradas y vectores cinematicos fraudulentos para desviar vehiculos aereos o engañar al centro de mando.

Para neutralizar estas amenazas en tiempo real, el sistema implementa una arquitectura defensiva autonoma de 4 capas con conmutacion resiliente por **Salto de Frecuencia Pseudoaleatorio (FHSS)** guiado por **Q-Learning**.

---

## 2. Arquitectura de Ciberdefensa y Algoritmica

1. **Autenticacion Criptografica HMAC-SHA256 (Capa de Enlace / Datos):**
   - Cada paquete de telemetria incorpora un token criptografico `hmac_token` generado con una clave simetrica compartida (`SHARED_TACTICAL_SECRET`) y verificado mediante comparacion de tiempo constante (`hmac.compare_digest`).
   - Todo paquete falseado sin firma valida es descartado inmediatamente en la capa logica sin alterar el cuadro de navegacion.
2. **Salto de Frecuencia Pseudoaleatorio (PRNG Sincronizado):**
   - La conmutacion no sigue secuencias lineales predecibles ($1 \rightarrow 2 \rightarrow 3$), sino un generador pseudoaleatorio determinista derivado criptograficamente mediante hashing y semilla de epoca compartida entre emisor y receptor.
3. **Aprendizaje Adaptativo de Canales (Q-Learning Ligero):**
   - El agente defensivo computa una matriz de evaluacion continua $Q(c)$ para los 6 canales del espectro ($2.405\text{ GHz} - 2.465\text{ GHz}$).
   - Si un canal sufre Jamming recurrente, la recompensa negativa ($R = -30.0$) castiga su reputacion. Al ordenarse un salto, el orquestador FHSS veta frecuencias castigadas y selecciona el canal de mayor fiabilidad historica.
4. **Analisis Espectral y Estadistico DSP (Z-Score & Isolation Forest):**
   - Estimacion de la Densidad Espectral de Potencia (PSD mediante el algoritmo de Welch).
   - Deteccion de colapso de SNR mediante ventana deslizante EWMA y Z-score ($Z < -2.8$).
   - Aislamiento estadistico no supervisado multidimensional con `IsolationForest` (`scikit-learn`).

---

## 3. Diseno Visual y Experiencia de Usuario (UI/UX Industrial)

- **Cero Graficos Estaticos:** Construido 100% sobre **Plotly (`plotly.graph_objects`)**, permitiendo interactividad, zoom, inspeccion de valores flotantes y actualizacion fluida por fotogramas.
- **Cero Emojis Infantiles:** Diseno visual sobrio basado en codigos de color estructurales:
  - **Verde Esmeralda (`#10B981`):** Estado Nominal.
  - **Rojo Carmesi (`#EF4444`):** Alerta de Jamming / Colapso.
  - **Ambar Ocre (`#F59E0B`):** Suplantacion / Advertencia.
  - **Azul Cobalto (`#38BDF8`):** Conmutacion FHSS y Parametros de Radio.
- **Explicaciones Tecnicas en Espanol Academico:** Cada grafica incluye un bloque formal que explica la fisica del canal y la respuesta defensiva del agente.

---

## 4. Requisitos e Instalacion

### Requisitos:
- **Python:** 3.10 o superior (Verificado en Python 3.15.2).

### Instalacion de Dependencias:
```bash
py -m pip install -r requirements.txt
```

---

## 5. Ejecucion de la Aplicacion

Para iniciar la consola C2 en tiempo real:

```bash
py -m streamlit run app.py
```

La consola abrira el navegador en `http://localhost:8501`.

---

## 6. Verificacion y Pruebas Automatizadas

Para validar todos los modulos matematicos, criptograficos y de salto sin levantar la interfaz grafica:

```bash
py verify_system.py
```
