# Termostato Embedded con Supervisione Seriale

Sistema embedded per il controllo ambientale (temperatura e umidità) sviluppato per la tesi di laurea in Ingegneria Informatica.  
Il progetto integra un circuito simulato su **Wokwi** basato su **Arduino Uno (ATmega328P)**, un firmware C++ non bloccante con logica di **isteresi termica** e un'applicazione desktop **Python (Tkinter)** per il monitoraggio e la riconfigurazione via porta seriale.

---

## Risorse e Collegamenti

- **Simulazione interattiva Wokwi:** [Apri il progetto su Wokwi](https://wokwi.com/projects/483030882751079425)
- **Repository GitHub:** [tesi-termostato-embedded](https://github.com/pierfrancescorodrigo2003-sys/tesi-termostato-embedded)

---

## Architettura del Sistema

Il prototipo è composto da due livelli principali che comunicano in modo bidirezionale su linea seriale UART a **9600 bps**:

1. **Livello Embedded (Arduino Uno / Wokwi):**
   - **Sensore DHT22:** acquisizione periodica di temperatura e umidità ogni 2 secondi.
   - **Display LCD 16×2 I2C (`0x27`):** visualizzazione locale di temperatura, umidità, soglia impostata e stato dell'attuatore.
   - **Attuatore (LED su pin digitale 13):** pilotato da una logica di controllo a due posizioni con **banda di isteresi** ($\Delta T = 0.5\ ^\circ\text{C}$) per evitare commutazioni spurie (*chattering*).
   - **Firmware non bloccante:** temporizzazione gestita tramite `millis()` e ricezione comandi seriali con buffer statico per garantire determinismo e affidabilità su 2 KB di SRAM.

2. **Livello di Supervisione (Python / Tkinter):**
   - Applicazione desktop (`termostato_gui.py`) con lettura seriale su thread separato (`threading.Thread`) per mantenere l'interfaccia fluida e reattiva.
   - Visualizzazione in tempo reale della telemetria CSV e invio di comandi di aggiornamento soglia (`SET:<valore>\n`).

---

## Contenuto del Repository

| File | Descrizione |
| :--- | :--- |
| `sketch.ino` | Firmware C++ per Arduino Uno (lettura DHT22, LCD I2C, isteresi, protocollo seriale). |
| `diagram.json` | Schema dei collegamenti elettrici per il simulatore Wokwi. |
| `libraries` | Elenco delle librerie Arduino richieste (`DHT`, `LiquidCrystal_I2C`). |
| `wokwi-project` | Configurazione del progetto Wokwi. |
| `termostato_gui.py` | Applicazione grafica desktop in Python (Tkinter) per telemetria e controllo seriale. |

---

## Protocollo di Comunicazione Seriale

- **Baud rate:** `9600 bps`
- **Telemetria (Arduino → PC, ogni 2 s):**
  ```text
  <temperatura>,<umidità>,<soglia>,<stato_attuatore>

## Gateway MQTT (Estensione IoT)

Lo script `mqtt_gateway.py` estende il progetto verso un'architettura IoT, pubblicando la telemetria in formato JSON e ricevendo comandi remoti tramite il broker pubblico `test.mosquitto.org` (porta `1883`).

### Installazione e avvio
* Installazione dipendenza: `pip install paho-mqtt`
* Avvio gateway: `python mqtt_gateway.py`

### Topic MQTT
* **Telemetria (PUB):** `pierfrancesco/tesi/termostato/telemetria`  
  Esempio JSON: `{"temperatura": 26.8, "umidita": 44.9, "soglia": 25.0, "attuatore": "ON"}`
* **Comandi (SUB):** `pierfrancesco/tesi/termostato/comandi`  
  Esempio comando: `SET:27.5`
