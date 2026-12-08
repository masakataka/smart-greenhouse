# 🌱 Smart Greenhouse

**Capstone project · IEMIT / EEAIR · Advanced topic (grade 5): Smart greenhouse — soil moisture sensor, pump, data log**

| | |
|---|---|
| ▶ **Wokwi project** | <https://wokwi.com/projects/482809413145390081> |
| 📂 **GitHub** | <https://github.com/masakataka/smart-greenhouse> |

**Idea:** the plant waters itself. Every second the Arduino measures the soil moisture. If the soil is dry, it turns the pump on; when the soil is wet enough, it turns the pump off. It also measures air temperature and humidity, shows everything on a display, keeps a data log and protects the plant from flooding if something breaks.

---

## 1. Hardware (schematic)

![Wokwi schematic](docs/schematic.jpg)

*The screenshot shows watering in progress: soil moisture is 14 %, the blue "PUMP" LED is on, and the display shows `Soil:14% WATERING`.*

| Part | What it does | Connected to |
|---|---|---|
| **Arduino Uno** | the microcontroller — the "brain" that runs the program | — |
| **DHT22** | air temperature and humidity sensor | pin D2 |
| **Potentiometer** | soil moisture sensor (Wokwi has no soil sensor, so a knob plays its role: turning it makes the soil "dry" or "wet") | pin A0 (analog input, 0…1023) |
| **Relay module** | an electronic switch for the pump: a weak Arduino signal switches a powerful load | pin D7 |
| **Blue LED "PUMP"** | represents the pump: on = the pump is running | through the relay |
| **Red LED "ALARM"** | alarm signal | pin D9 |
| **LCD 1602 (I2C)** | display: shows temperature, humidity and the current mode | SDA → A4, SCL → A5 |

**Sensors:** DHT22 and the soil moisture sensor. **Actuators:** the pump (through the relay) and the alarm LED.

**How to test it in Wokwi:** open the link → press the green ▶ button → turn the potentiometer:
- to the left (soil < 30 %) → the pump turns on;
- to the right (soil ≥ 60 %) → the pump turns off;
- keep the soil dry for more than 10 seconds → the pump stops by itself and the red LED turns on;
- all the way to the end → the display shows `SENSOR FAULT!`, the red LED blinks, the pump is off.

Clicking on the DHT22 during the simulation lets you change the air temperature and humidity.

---

## 2. Logic

The program works as a **state machine**: at every moment the system is in one of four modes (states).

| State | What happens | Pump | Alarm |
|---|---|:-:|:-:|
| **IDLE** | the soil is fine, the system just monitors it | off | off |
| **WATERING** | the soil is dry, watering is in progress | **on** | off |
| **REST** | the pump ran for 10 s but the soil did not get wet (empty tank? broken hose?). The pump rests for 30 s | off | on |
| **FAULT** | the soil sensor returns an impossible value (broken or shorted wire) | off | blinking |

**Main rules:**
1. Soil **below 30 %** → start watering.
2. Soil **60 % or more** → stop watering.
3. Between 30 % and 60 % the pump **keeps** its previous state — this is **hysteresis**. Without it, the pump would switch on and off every second around a single threshold and would wear out quickly.
4. The pump **never runs longer than 10 seconds** in a row → REST mode for 30 seconds.
5. A sensor value **below 10 or above 1013** (out of 1023) → FAULT mode: the sensor is broken, watering is not allowed.

**Pseudocode:**
```
every 1 second:
    read temperature T, air humidity H and soil sensor raw (0..1023)
    soil = raw * 100 / 1023                        // convert to percent

    if raw < 10 or raw > 1013:  state = FAULT      // sensor is broken
    else:
        FAULT     → IDLE                           // sensor is OK again
        IDLE      → WATERING, if soil < 30 %
        WATERING  → IDLE,     if soil ≥ 60 %
                  → REST,     if the pump has been on ≥ 10 s
        REST      → IDLE,     if 30 s have passed

    pump  = ON only in WATERING
    alarm = blinking in FAULT, on in REST
    show the data on the LCD and print a CSV line to the log
```

State transition diagram:
```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> WATERING: soil < 30%
    WATERING --> IDLE: soil >= 60%
    WATERING --> REST: pump ON >= 10 s
    REST --> IDLE: 30 s passed
    IDLE --> FAULT: sensor fault
    WATERING --> FAULT: sensor fault
    REST --> FAULT: sensor fault
    FAULT --> IDLE: sensor OK
```

Program code: [`wokwi/sketch.ino`](wokwi/sketch.ino).

---

## 3. Flowchart

![Flowchart](docs/flowchart.png)

How to read it: the oval is the start, a rectangle is an action, a **diamond is a question** (condition). From a diamond, **yes** goes to the right — an action is performed; **no** goes down — to the next check. The checks are ordered by importance: safety first (is the sensor broken? is the pump resting?), then watering. At the end the data is shown on the display and written to the log, and after 1 second the loop repeats (the arrow on the left goes back to reading the sensors).

draw.io file: [`docs/flowchart.drawio`](docs/flowchart.drawio) (app.diagrams.net → File → Open from → Device).

---

## 4. Truth table

![Truth table](docs/truth_table.png)

**Inputs** (conditions, 1 = yes, 0 = no):
- **F** — the soil sensor is faulty;
- **D** — the soil is dry (< 30 %);
- **W** — the soil is wet (≥ 60 %);
- **T** — the pump has been running for 10 seconds or longer.

**Outputs:** the next state, **Pump** (1 = on) and **Alarm**.

**x** means "doesn't matter". For example, the first row: if the sensor is broken (F = 1), the other inputs don't matter — the pump turns off and the alarm blinks. D and W can never both be 1 (the soil cannot be dry and wet at the same time).

Why the table has a "Current state" column: the output depends not only on the inputs but also on the current mode. At 45 % soil moisture the pump can be on (watering, not yet at 60 %) or off (waiting until the soil dries to 30 %). This is hysteresis.

---

## 5. Data

Every second the Arduino sends a line to the Serial Monitor in **CSV** format (comma-separated values — opens in Excel):
```
time_s,temp_c,humidity_pct,soil_raw,soil_pct,pump,state
12,24.0,45.0,286,27,1,WATERING
```
time (s), temperature (°C), air humidity (%), raw soil sensor value (0–1023), soil moisture (%), pump (0/1), state.

The graph is drawn by a Python program, [`python/plot.py`](python/plot.py):

![Graph](data/java_sim_log.png)

- **Top chart** — soil moisture. The dashed lines are the thresholds 30 % (start watering) and 60 % (stop). You can see the soil drying slowly and getting wet quickly during watering. Orange marks REST (empty tank, watering doesn't help), red marks FAULT (the sensor broke and the value dropped to 0).
- **Middle chart** — air temperature and humidity.
- **Bottom chart** — the pump: ON / OFF.

Example log: [`data/java_sim_log.csv`](data/java_sim_log.csv). To run: `pip install matplotlib`, then `python python/plot.py data/java_sim_log.csv`.

---

## 6. Ethics and safety

**What happens if the sensor breaks and the pump floods the plants?**
- If the wire breaks or shorts, the sensor gives an extreme value (0 or 1023). A simple program would decide "the soil is dry" and keep pumping water forever. In my project such values are detected as a **fault (FAULT)**: the pump turns off, the alarm blinks and the display shows `SENSOR FAULT!`.
- **Watering time limit:** the pump never runs longer than 10 seconds in a row. If the soil does not get wet (empty tank, broken hose, stuck sensor), the system pauses and turns on the alarm. This prevents flooding and keeps the pump from burning out by running dry.
- **Safe default state:** at start-up and on any error the pump is off. Only an explicit decision of the program can turn it on.
- **Electrical safety:** the pump is connected only through a relay, the electronics are kept away from water, and the Arduino runs on safe low voltage.
- **Limitation:** completely dry soil (0 %) and a broken wire give the same value. A real sensor in dry soil does not read exactly 0, so the threshold of 10 gives a margin. In a real greenhouse it would be better to add a second sensor or a water level sensor in the tank.

**Who is responsible for the data?**
- The data belongs to the greenhouse owner. The log contains no personal information — only sensor readings and time.
- If the log is sent to the internet, the owner must know where and why, and be able to delete it.
- Automation helps but does not replace a person: the owner is still responsible for the plants. That is why the system does not stay silent — it reports problems with an alarm.
- Saving water: hysteresis and the time limit prevent wasting water.

---

## 7. Git

The whole project is stored in the repository: <https://github.com/masakataka/smart-greenhouse>

```
smart-greenhouse/
├── wokwi/
│   ├── sketch.ino          # Arduino program
│   ├── diagram.json        # Wokwi circuit
│   └── libraries.txt       # libraries (DHT, LCD)
├── docs/
│   ├── schematic.jpg       # schematic screenshot
│   ├── flowchart.png       # flowchart
│   ├── flowchart.drawio    # flowchart for draw.io
│   ├── truth_table.png     # truth table
│   └── make_diagrams.py    # draws the flowchart and the table
├── data/
│   ├── java_sim_log.csv    # data log
│   └── java_sim_log.png    # graph
├── python/plot.py          # plots the graph
└── java/Greenhouse.java    # bonus: the logic in Java
```

---

## 8. Bonus: Java

[`java/Greenhouse.java`](java/Greenhouse.java) is the same pseudocode written in Java.

- The **`step`** method has the same logic as the Arduino, written with simple if / else: 4 states, the same thresholds 30 / 60 %, 10 s and 30 s.
- The **`main`** method simulates the greenhouse for 180 seconds: the soil dries, the pump waters it. From 95 to 130 s the tank is empty (tests REST), from 160 to 165 s the sensor breaks (tests FAULT). The result is saved to `data/java_sim_log.csv` in the same format as the Arduino log. The graph above is built from this file.

Run from the project folder:
```
javac -d java/out java/Greenhouse.java
java -cp java/out Greenhouse
```
