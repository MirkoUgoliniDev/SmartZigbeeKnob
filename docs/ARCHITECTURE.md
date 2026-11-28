# Architecture

Diagrams of the device: hardware, firmware, Zigbee integration and the project workflow.
GitHub renders them natively (Mermaid); in VS Code use the *Markdown Preview Mermaid Support* extension.

## Hardware: block diagram

```mermaid
flowchart LR
    USB["USB-C J1<br/>VBUS 5 V · D+/D-"] --> ESD["USBLC6-2SC6<br/>ESD protection"]
    USB --> CHG["MCP73831<br/>LiPo charger<br/>R_PROG 4.7 k → 210 mA"]
    CHG --> BATT["LiPo 1S 603450<br/>1000 mAh"]
    BATT --> Q3["Q3 AO3401A<br/>reverse-polarity protection"]
    Q3 --> J4["J4 / JP1<br/>PPK2 measurement · bypass"]
    J4 --> LS["Load sharing<br/>D1 B5819W + Q1 AO3401A"]
    USB -. VBUS .-> LS
    LS --> LDO["XC6220 / 3.3 V<br/>low-Iq LDO"]
    LDO --> C6["ESP32-C6-MINI-1-N4<br/>Zigbee · USB Serial/JTAG"]
    ESD -. "D+/D- IO12/IO13" .-> C6
    ENC["PEC11R encoder<br/>24 detents · push button"] -- "A/B IO18/19 · SW IO4" --> C6
    ACC["LIS3DH<br/>accelerometer"] -- "I2C IO20/21 · INT IO5" --> C6
    C6 -- "LED_PWR IO23 (P-MOS Q2)" --> LED["SK6812MINI-E<br/>reverse mount, light hole"]
    C6 -- "LED_DATA IO22 · 33 Ω" --> LED
    BATT -- "1:2 divider → IO6 ADC" --> C6
    USB -- "VBUS_DET IO7" --> C6
    CHG -- "STAT → CHG_DET IO14" --> C6
    J3["J3 JST-SH<br/>debug UART"] -- "IO16/IO17" --> C6
```

## Firmware: tasks and event flow

```mermaid
flowchart TB
    subgraph HW["Peripherals"]
        PCNT["PCNT<br/>encoder"]
        GPIO["GPIO ISR<br/>button · VBUS · LIS3DH INT"]
        TMR["esp_timer<br/>sampling · timeouts"]
    end
    subgraph T1["input task (prio 6)"]
        INP["input.c<br/>encoder edges, debounce"]
        BTN["buttons.c<br/>gesture state machine"]
    end
    subgraph T2["app task (prio 5)"]
        APP["main.c<br/>events → commands<br/>battery · deep sleep"]
    end
    subgraph T3["zigbee task (prio 5)"]
        ZB["zb_knob.c<br/>endpoint 1 Color Dimmer Switch<br/>binding · battery reports"]
        STACK["esp-zboss 1.6.9"]
    end
    PCNT --> INP
    GPIO --> INP
    TMR --> BTN
    INP --> BTN
    INP -- "EV_ROTATE" --> Q[("event queue<br/>32 entries")]
    BTN -- "EV_BUTTON (to front)" --> Q
    Q --> APP
    APP -- "esp_zb_lock_acquire" --> ZB
    ZB --> STACK
    APP -- "led.c (RMT only while the LED is on)" --> LED["LED"]
    APP -- "power.c" --> SLEEP["light sleep · deep sleep"]
```

## Firmware: power states

```mermaid
stateDiagram-v2
    [*] --> Active: boot / wake-up
    Active --> LightSleep: no event for 1.5 s<br/>(Sleepy End Device, keep-alive 7.5 s)
    LightSleep --> Active: encoder · button · VBUS · Zigbee packet
    Active --> DeepSleep: idle for 10 min<br/>and no command in flight
    LightSleep --> DeepSleep: idle for 10 min
    DeepSleep --> Active: ext1: button, encoder,<br/>LIS3DH (touch), VBUS<br/>or 6 h timer (battery report)
    note right of DeepSleep
        LED off through the P-MOS (GPIO hold),
        led_strip destroyed, GPIOs isolated,
        Zigbee state and preset kept in RTC memory
    end note
```

## Firmware: knob gestures

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Pressed: press
    Pressed --> Idle: release < 800 ms → <b>click</b><br/>(double-click window 300 ms)
    Pressed --> TurnWhilePressed: rotation while pressed<br/>→ <b>colour temperature</b>
    TurnWhilePressed --> Idle: release
    Pressed --> LongPress: 800 ms without turning<br/>→ <b>night light</b> (level 25)
    LongPress --> Store: 3 s
    Store --> Idle: release within 10 s<br/>→ <b>store preset</b> (Scenes store)
    Store --> Reset: 10 s → <b>factory reset</b>
    Reset --> [*]
    Idle --> Idle: rotation → <b>brightness</b><br/>(step 8, acceleration)
    Idle --> Idle: triple click → <b>next preset</b><br/>(Scenes recall, LED in the preset colour)
```

## Zigbee integration

```mermaid
sequenceDiagram
    participant K as Smart Zigbee Knob<br/>(End Device)
    participant C as Coordinator<br/>Zigbee2MQTT / ZHA
    participant L as Lights / group<br/>(binding)
    participant HA as Home Assistant
    K->>C: join / rejoin (pairing 180 s, blue LED)
    C-->>K: bindings to the lights or the group
    Note over K,L: with bindings the commands reach<br/>the lights even with Home Assistant off
    K->>L: On/Off toggle · Level step · Color step · Scenes
    K->>C: same commands (actions `toggle`, `brightness_step_up`, ...)
    C->>HA: MQTT `zigbee2mqtt/<name>/action`
    K->>C: Power Configuration report<br/>(battery %, every 6 h or on request)
    C->>HA: battery sensor
```

## Project workflow

```mermaid
flowchart LR
    subgraph PCB["PCB/ (KiCad 10)"]
        GS["genera_schema.py"] --> SCH[".kicad_sch<br/>ERC 0"]
        SCH --> PCBF[".kicad_pcb<br/>hand routing + route_one.py<br/>DRC 0"]
        PCBF --> VER["scripts/verifica_schema.py<br/>pinout ↔ Kconfig ↔ schematic ↔ PCB"]
        PCBF --> EXP["BOM · CPL · Gerber zip<br/>STEP · renders"]
    end
    subgraph FW["Firmware/ (ESP-IDF 6.1)"]
        KC["main/Kconfig.projbuild<br/>pins and timings"] --> BUILD["idf.py build<br/>flash over USB-C"]
        Z2M["zigbee2mqtt/<br/>external converter"]
    end
    subgraph CASE["Case/ (FreeCAD 1.1)"]
        GEN["genera_contenitore.py<br/>Parametri spreadsheet"] --> INT["verifica_interferenze.py<br/>0 interferences"]
        INT --> TAV["crea_tavola.py + esporta_tavola.py<br/>ISO E 2×2 drawing sheets"]
        GEN --> STL["STEP / STL"]
    end
    KC -. "same pinout" .-> VER
    EXP -- "SmartZigbeeKnob_PCB.step" --> INT
    EXP --> JLC["JLCPCB<br/>fabrication + assembly"]
    STL --> PRINT["3D printing"]
```
