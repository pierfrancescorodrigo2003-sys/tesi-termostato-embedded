#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

// Definizione Pin e Costanti
#define DHTPIN 2
#define DHTTYPE DHT22
#define LED_ATTUATORE 13

// Inizializzazione periferiche
DHT dht(DHTPIN, DHTTYPE);
LiquidCrystal_I2C lcd(0x27, 16, 2);

// Parametri di controllo e isteresi
float sogliaTemperatura = 25.0;
const float ISTERESI = 0.5;
bool statoAttuatore = false;

// Temporizzazione non bloccante (millis)
unsigned long tempoPrecedente = 0;
const unsigned long INTERVALLO_LETTURA = 2000; // 2 secondi

// Buffer seriale statico (evita frammentazione SRAM)
char bufferSeriale[32];
byte indiceBuffer = 0;

void setup() {
  Serial.begin(9600);
  pinMode(LED_ATTUATORE, OUTPUT);
  digitalWrite(LED_ATTUATORE, LOW);

  dht.begin();
  lcd.init();
  lcd.backlight();

  lcd.setCursor(0, 0);
  lcd.print("Sistema Avviato");
  lcd.setCursor(0, 1);
  lcd.print("Attendere...");
}

void loop() {
  // 1. Ascolto continuo e non bloccante della seriale
  gestisciComandiSeriali();

  // 2. Campionamento periodico ogni 2 secondi
  unsigned long tempoAttuale = millis();
  if (tempoAttuale - tempoPrecedente >= INTERVALLO_LETTURA) {
    tempoPrecedente = tempoAttuale;
    eseguiCicloControllo();
  }
}

void eseguiCicloControllo() {
  float umidita = dht.readHumidity();
  float temperatura = dht.readTemperature();

  // Controllo integrità lettura sensore
  if (isnan(umidita) || isnan(temperatura)) {
    lcd.clear();
    lcd.setCursor(0, 0);
    lcd.print("Err: Sensore DHT");
    return;
  }

  // Logica di controllo con isteresi
  if (temperatura > sogliaTemperatura + ISTERESI) {
    statoAttuatore = true;
  } else if (temperatura < sogliaTemperatura - ISTERESI) {
    statoAttuatore = false;
  }

  digitalWrite(LED_ATTUATORE, statoAttuatore ? HIGH : LOW);

  // Aggiornamento Display LCD 16x2
  lcd.clear();
  lcd.setCursor(0, 0);
  lcd.print("T:");
  lcd.print(temperatura, 1);
  lcd.print("C H:");
  lcd.print(umidita, 0);
  lcd.print("%");

  lcd.setCursor(0, 1);
  lcd.print("Sog:");
  lcd.print(sogliaTemperatura, 1);
  lcd.print("C ");
  lcd.print(statoAttuatore ? "[ON]" : "[OFF]");

  // Invio telemetria CSV al PC: TEMP,UMID,SOGLIA,STATO
  Serial.print(temperatura, 1);
  Serial.print(",");
  Serial.print(umidita, 1);
  Serial.print(",");
  Serial.print(sogliaTemperatura, 1);
  Serial.print(",");
  Serial.println(statoAttuatore ? "1" : "0");
}

void gestisciComandiSeriali() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n') {
      bufferSeriale[indiceBuffer] = '\0';
      if (strncmp(bufferSeriale, "SET:", 4) == 0) {
        float nuovaSoglia = atof(bufferSeriale + 4);
        if (nuovaSoglia > 0.0 && nuovaSoglia < 50.0) {
          sogliaTemperatura = nuovaSoglia;
        }
      }
      indiceBuffer = 0;
    } else if (indiceBuffer < sizeof(bufferSeriale) - 1) {
      bufferSeriale[indiceBuffer++] = c;
    }
  }
}