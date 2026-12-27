import json
import time
import random
import threading
import paho.mqtt.client as mqtt

# Configurazione Broker MQTT pubblico (gratuito)
BROKER = "test.mosquitto.org"
PORT = 1883
TOPIC_TELEMETRIA = "pierfrancesco/tesi/termostato/telemetria"
TOPIC_COMANDI = "pierfrancesco/tesi/termostato/comandi"

# Stato locale del termostato (usato in modalità simulata)
soglia = 25.0
stato_attuatore = 0


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[MQTT] Connesso al broker {BROKER}:{PORT} (rc={reason_code})")
    client.subscribe(TOPIC_COMANDI)
    print(f"[MQTT] In ascolto comandi su: {TOPIC_COMANDI}")


def on_message(client, userdata, msg):
    global soglia
    payload = msg.payload.decode("utf-8", errors="ignore").strip()
    print(f"[CMD RICEVUTO] {msg.topic} -> {payload}")
    if payload.startswith("SET:"):
        try:
            val = float(payload.replace("SET:", "").replace(",", "."))
            if 0.0 < val < 50.0:
                soglia = val
                print(f"[OK] Soglia aggiornata a {soglia:.1f} °C")
            else:
                print("[ERR] Soglia fuori intervallo (0-50 °C)")
        except ValueError:
            print("[ERR] Formato comando non valido")


def avvia_gateway_simulato():
    global stato_attuatore
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    print("[GATEWAY] Connessione al broker MQTT...")
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    try:
        while True:
            # Simula lettura DHT22
            temp = round(random.uniform(23.5, 27.0), 1)
            hum = round(random.uniform(38.0, 55.0), 1)

            # Logica di isteresi (Delta T = 0.5 °C)
            if temp > soglia + 0.5:
                stato_attuatore = 1
            elif temp < soglia - 0.5:
                stato_attuatore = 0

            payload = json.dumps({
                "temperatura": temp,
                "umidita": hum,
                "soglia": soglia,
                "attuatore": "ON" if stato_attuatore else "OFF"
            })

            client.publish(TOPIC_TELEMETRIA, payload)
            print(f"[PUB] {TOPIC_TELEMETRIA} -> {payload}")
            time.sleep(2)
    except KeyboardInterrupt:
        print("\n[GATEWAY] Arresto in corso...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    avvia_gateway_simulato()