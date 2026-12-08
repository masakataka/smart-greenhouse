/*
 * Smart Greenhouse — Capstone project (Wokwi, Arduino Uno)
 *
 * Sensors:   DHT22 (temperature + air humidity), potentiometer = soil moisture sensor
 * Actuators: relay -> water pump (blue LED), red alarm LED
 * Display:   LCD 1602 I2C
 * Data log:  CSV lines in Serial Monitor (copy into data/log.csv -> python/plot.py)
 *
 * States: IDLE -> WATERING -> (wet) IDLE
 *                          -> (pump ran too long) REST -> IDLE
 *         any state -> FAULT if the soil sensor gives an impossible value
 */

#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <DHT.h>

// ---------- pins ----------
#define DHT_PIN    2
#define DHT_TYPE   DHT22
#define SOIL_PIN   A0
#define RELAY_PIN  7
#define ALARM_PIN  9

// ---------- settings ----------
const int DRY_LIMIT  = 30;               // % : below -> start watering
const int WET_LIMIT  = 60;               // % : at/above -> stop watering (hysteresis)
const int FAULT_LOW  = 10;               // raw ADC below -> wire broken / short
const int FAULT_HIGH = 1013;             // raw ADC above -> sensor fault
const unsigned long MAX_PUMP_MS = 10000; // safety: pump never runs longer than 10 s
const unsigned long REST_MS     = 30000; // pause after a too-long watering
const unsigned long STEP_MS     = 1000;  // read / log once per second

enum State { IDLE, WATERING, REST, FAULT };
const char* STATE_NAMES[] = { "IDLE", "WATERING", "REST", "FAULT" };

LiquidCrystal_I2C lcd(0x27, 16, 2);
DHT dht(DHT_PIN, DHT_TYPE);

State state = IDLE;
unsigned long pumpStart = 0;
unsigned long restStart = 0;
unsigned long lastStep  = 0;
bool blink = false;

void setup() {
  Serial.begin(9600);
  pinMode(RELAY_PIN, OUTPUT);
  pinMode(ALARM_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, LOW);  // pump OFF at start (safe state)
  digitalWrite(ALARM_PIN, LOW);

  dht.begin();
  lcd.init();
  lcd.backlight();
  lcd.print("Smart Greenhouse");
  lcd.setCursor(0, 1);
  lcd.print("starting...");
  delay(1500);

  Serial.println("time_s,temp_c,humidity_pct,soil_raw,soil_pct,pump,state");
}

void loop() {
  unsigned long now = millis();
  if (now - lastStep < STEP_MS) return;
  lastStep = now;

  // 1. Read sensors
  float t = dht.readTemperature();
  float h = dht.readHumidity();
  int raw  = analogRead(SOIL_PIN);
  int soil = map(raw, 0, 1023, 0, 100);
  bool sensorFault = (raw < FAULT_LOW) || (raw > FAULT_HIGH);

  // 2. Decide (state machine)
  if (sensorFault) {
    state = FAULT;
  } else {
    switch (state) {
      case FAULT:
        state = IDLE;                       // sensor is OK again
        break;
      case IDLE:
        if (soil < DRY_LIMIT) { state = WATERING; pumpStart = now; }
        break;
      case WATERING:
        if (soil >= WET_LIMIT) {
          state = IDLE;
        } else if (now - pumpStart >= MAX_PUMP_MS) {
          state = REST; restStart = now;    // too long: tank empty? pipe broken?
        }
        break;
      case REST:
        if (now - restStart >= REST_MS) state = IDLE;
        break;
    }
  }

  // 3. Act
  bool pumpOn = (state == WATERING);
  digitalWrite(RELAY_PIN, pumpOn ? HIGH : LOW);

  blink = !blink;
  if (state == FAULT)      digitalWrite(ALARM_PIN, blink ? HIGH : LOW); // blinking
  else if (state == REST)  digitalWrite(ALARM_PIN, HIGH);               // steady
  else                     digitalWrite(ALARM_PIN, LOW);

  // 4. Show on LCD
  lcd.clear();
  lcd.setCursor(0, 0);
  if (isnan(t) || isnan(h)) {
    lcd.print("DHT error");
  } else {
    lcd.print("T:"); lcd.print(t, 1); lcd.print("C H:"); lcd.print((int)h); lcd.print("%");
  }
  lcd.setCursor(0, 1);
  if (state == FAULT) {
    lcd.print("SENSOR FAULT!");
  } else {
    lcd.print("Soil:"); lcd.print(soil); lcd.print("% ");
    lcd.print(STATE_NAMES[state]);
  }

  // 5. Log CSV
  Serial.print(now / 1000);   Serial.print(',');
  Serial.print(t, 1);         Serial.print(',');
  Serial.print(h, 1);         Serial.print(',');
  Serial.print(raw);          Serial.print(',');
  Serial.print(soil);         Serial.print(',');
  Serial.print(pumpOn ? 1 : 0); Serial.print(',');
  Serial.println(STATE_NAMES[state]);
}
