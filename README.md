# 🌱 Smart Greenhouse — Capstone project (Wokwi)

Тема: **Smart greenhouse — soil moisture sensor, pump, data log** (Advanced, grade 5).

### ▶ Проект в Wokwi: <https://wokwi.com/projects/482809413145390081>
### 📂 GitHub: <https://github.com/masakataka/smart-greenhouse>

Умная теплица на Arduino Uno в симуляторе **Wokwi**: измеряет влажность почвы, температуру и влажность воздуха, сама включает насос, показывает данные на LCD, пишет лог в CSV и защищает растения от поломок датчика и насоса.

| Требование | Где в проекте |
|---|---|
| 1. Hardware | [`wokwi/diagram.json`](wokwi/diagram.json), [`wokwi/sketch.ino`](wokwi/sketch.ino), раздел [Hardware](#1-hardware) |
| 2. Logic (flowchart + truth table) | раздел [Logic](#2-logic) |
| 3. Data (CSV + graph) | [`data/`](data), [`python/plot.py`](python/plot.py), раздел [Data](#3-data) |
| 4. Git | этот репозиторий |
| 5. Ethics & safety | раздел [Ethics and safety](#5-ethics-and-safety) |
| 6. Bonus — Java | [`java/Greenhouse.java`](java/Greenhouse.java) |

---

## 1. Hardware

| Компонент (Wokwi) | Роль | Пин Arduino |
|---|---|---|
| Arduino Uno | микроконтроллер | — |
| DHT22 | **датчик** температуры и влажности воздуха | D2 |
| Potentiometer | **датчик** влажности почвы (в Wokwi нет soil sensor, потенциометр его имитирует: 0…1023) | A0 |
| Relay module | **актуатор** — включает насос | D7 |
| Синий LED + 220 Ω | «насос» (горит = насос качает воду), подключён через реле | через реле |
| Красный LED + 220 Ω | **актуатор** — сигнал тревоги | D9 |
| LCD 1602 (I2C, 0x27) | дисплей | SDA → A4, SCL → A5 |

**Ссылка на схему в Wokwi:** <https://wokwi.com/projects/482809413145390081> — открыть и нажать ▶ (зелёная кнопка).

**Скриншот схемы** (идёт полив: почва 14 %, синий LED «насос» горит, на LCD — WATERING):

![Wokwi schematic](docs/schematic.jpg)

### Как собрать заново (если нужна своя копия)
1. Открыть <https://wokwi.com> → **New Project → Arduino Uno**.
2. Вкладка `sketch.ino` — вставить код из [`wokwi/sketch.ino`](wokwi/sketch.ino).
3. Вкладка `diagram.json` — заменить всё содержимым [`wokwi/diagram.json`](wokwi/diagram.json).
4. **Library Manager** (или файл `libraries.txt`) → добавить `DHT sensor library`, `Adafruit Unified Sensor`, `LiquidCrystal I2C`.
5. ▶ Start. Крутить **потенциометр** = менять влажность почвы, кликнуть на **DHT22** = менять температуру/влажность воздуха.
6. **Save** → появится ссылка на проект.

Что проверить в симуляции:
- потенциометр влево (почва < 30 %) → синий LED (насос) загорается;
- потенциометр вправо (≥ 60 %) → насос выключается;
- держать почву сухой > 10 с → насос сам выключается, красный LED горит ровно (REST, 30 с);
- потенциометр в самый край (0 или 1023) → «SENSOR FAULT!», красный LED мигает, насос выключен.

---

## 2. Logic

### Pseudocode
```
каждую 1 секунду:
    прочитать T, H (DHT22) и raw (почва, 0..1023)
    soil = raw * 100 / 1023
    fault = raw < 10 ИЛИ raw > 1013          // обрыв или замыкание датчика

    если fault:                       state = FAULT
    иначе если state == FAULT:        state = IDLE
    иначе если state == IDLE и soil < 30:      state = WATERING, запомнить время старта
    иначе если state == WATERING:
        если soil >= 60:              state = IDLE
        иначе если насос работает >= 10 с:    state = REST, запомнить время
    иначе если state == REST и прошло >= 30 с: state = IDLE

    насос  = (state == WATERING)
    тревога = мигает при FAULT, горит при REST, иначе выкл
    показать T, H, soil, state на LCD
    отправить строку CSV в Serial
```

### Flowchart

![Flowchart](docs/flowchart.png)

Редактируемая версия для draw.io: [`docs/flowchart.drawio`](docs/flowchart.drawio) (app.diagrams.net → File → Open from → Device).

Та же логика в виде Mermaid-кода:
```mermaid
flowchart TD
    A([Start]) --> B[Setup: pump OFF, LCD, DHT22]
    B --> C[Read T, H, soil raw]
    C --> D{raw < 10 or raw > 1013?}
    D -- yes --> F[state = FAULT<br/>pump OFF, alarm blinks]
    D -- no --> E{current state?}
    E -- FAULT --> I[state = IDLE]
    E -- IDLE --> G{soil < 30%?}
    G -- yes --> W[state = WATERING<br/>pump ON, start timer]
    G -- no --> I2[stay IDLE, pump OFF]
    E -- WATERING --> H{soil >= 60%?}
    H -- yes --> I3[state = IDLE, pump OFF]
    H -- no --> T{pump ON >= 10 s?}
    T -- yes --> R[state = REST<br/>pump OFF, alarm ON]
    T -- no --> W2[keep watering]
    E -- REST --> RT{rest >= 30 s?}
    RT -- yes --> I4[state = IDLE]
    RT -- no --> R2[stay REST]
    F & I & W & I2 & I3 & R & W2 & I4 & R2 --> L[Show on LCD + log CSV]
    L --> Z[wait 1 s] --> C
```
> Для draw.io: **Arrange → Insert → Advanced → Mermaid** и вставить этот код — получится редактируемая схема. GitHub рисует эти схемы прямо в README.

### State diagram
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

### Truth table

![Truth table](docs/truth_table.png)

Входы: **F** — неисправность датчика, **D** — почва сухая (< 30 %), **W** — почва влажная (≥ 60 %), **T** — насос уже работал ≥ 10 с.
Выходы: **Pump** — насос, **Alarm** — красный LED. (D и W одновременно = 1 невозможно.)

| F | D | W | T | Текущее состояние | Следующее состояние | Pump | Alarm |
|:-:|:-:|:-:|:-:|---|---|:-:|:-:|
| 1 | x | x | x | любое | FAULT | 0 | мигает |
| 0 | 0 | 0 | x | IDLE | IDLE | 0 | 0 |
| 0 | 0 | 1 | x | IDLE | IDLE | 0 | 0 |
| 0 | 1 | 0 | x | IDLE | WATERING | **1** | 0 |
| 0 | 1 | 0 | 0 | WATERING | WATERING | **1** | 0 |
| 0 | 0 | 0 | 0 | WATERING (30–59 %) | WATERING | **1** | 0 |
| 0 | 0 | 1 | x | WATERING | IDLE | 0 | 0 |
| 0 | x | 0 | 1 | WATERING | REST | 0 | 1 |
| 0 | x | x | x | REST (< 30 с) | REST | 0 | 1 |
| 0 | x | x | x | REST (≥ 30 с) | IDLE | 0 | 0 |
| 0 | x | x | x | FAULT | IDLE | 0 | 0 |

`x` — не важно. Между 30 % и 60 % насос **сохраняет** предыдущее состояние — это гистерезис, чтобы насос не щёлкал вкл/выкл каждую секунду.

---

## 3. Data

Arduino раз в секунду печатает строку CSV в Serial Monitor:
```
time_s,temp_c,humidity_pct,soil_raw,soil_pct,pump,state
12,24.0,45.0,286,27,1,WATERING
```

- **Лог из Wokwi:** скопировать вывод Serial Monitor в `data/log.csv`.
- **Пример лога:** [`data/java_sim_log.csv`](data/java_sim_log.csv) — 180 секунд работы из Java-симулятора: полив, пустой бак (REST) и поломка датчика (FAULT).
- **График:**
  ```
  pip install matplotlib
  python python/plot.py data/java_sim_log.csv
  ```
  ![Graph](data/java_sim_log.png)

  Рисует влажность почвы с порогами 30/60 %, температуру и влажность воздуха, состояние насоса; оранжевым отмечен REST, красным — FAULT. Картинка сохраняется рядом с CSV (`data/java_sim_log.png`).

---

## 4. Git

Ссылка на репозиторий: <https://github.com/masakataka/smart-greenhouse>

---

## 5. Ethics and safety

**Что будет, если датчик сломается и насос зальёт растения?**
- Если провод датчика оборвётся или замкнёт, `analogRead` выдаст 0 или 1023. Наивная программа решит «почва сухая» и будет лить воду бесконечно. У нас такие значения считаются **неисправностью (FAULT)**: насос выключается, красный LED мигает, на LCD — «SENSOR FAULT!».
- Ограничение: значение 0 при полностью сухой почве выглядит так же, как обрыв провода. Реальный ёмкостный датчик в сухой земле не выдаёт ровно 0, поэтому порог 10 оставляет запас; в настоящей теплице стоит поставить второй датчик или датчик уровня воды.
- **Таймаут насоса:** насос не работает дольше 10 секунд подряд. Если почва за это время не намокла (пустой бак, сорвало шланг, датчик «залип»), система уходит в **REST** на 30 секунд и включает тревогу — так не будет потопа и насос не сгорит «на сухую».
- **Безопасное состояние при старте и сбое:** насос всегда выключен по умолчанию (`LOW`), включается только явным решением логики.
- **Электробезопасность:** насос на 220 В/12 В подключается только через реле, вода далеко от электроники, Arduino питается от низкого напряжения. В Wokwi всё виртуально, но в реальной сборке это обязательно.

**Кто отвечает за данные?**
- Данные (температура, влажность, полив) хранит владелец теплицы; в лог не пишутся личные данные, только показания датчиков и время.
- Если лог отправляется в облако, владелец должен знать, куда и зачем, и иметь возможность его удалить.
- Автоматика **помогает**, но не заменяет человека: ответственность за растения остаётся на владельце, поэтому система сообщает о проблемах (тревога), а не молчит.
- Экономия воды: гистерезис и таймаут не дают лить воду зря.

---

## 6. Bonus — Java

[`java/Greenhouse.java`](java/Greenhouse.java) — тот же pseudocode на Java:
- `GreenhouseController` — та же машина состояний, что в `sketch.ino` (IDLE / WATERING / REST / FAULT, те же пороги);
- `main()` — симуляция теплицы на 180 с: почва сохнет, насос поливает, на 95–130 с бак пустой, на 160–165 с ломается датчик. Результат пишется в `data/java_sim_log.csv` в том же формате, что и Arduino, поэтому его можно сразу нарисовать `plot.py`.

```
javac -d java/out java/Greenhouse.java
java -cp java/out Greenhouse
```
(запускать из корня проекта)

---

## Структура
```
smart-greenhouse/
├── wokwi/
│   ├── sketch.ino       # код Arduino
│   ├── diagram.json     # схема Wokwi
│   └── libraries.txt    # библиотеки
├── java/Greenhouse.java # бонус: логика + симуляция на Java
├── python/plot.py       # график из CSV
├── data/java_sim_log.csv + .png  # пример лога и график
└── docs/
    ├── schematic.jpg      # скриншот схемы из Wokwi
    ├── flowchart.png      # блок-схема
    ├── flowchart.drawio   # блок-схема для draw.io
    ├── truth_table.png    # таблица истинности
    └── make_diagrams.py   # рисует эти три файла
```
