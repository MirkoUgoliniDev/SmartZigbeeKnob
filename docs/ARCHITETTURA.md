# Architettura

Diagrammi del dispositivo: hardware, firmware, integrazione Zigbee e flusso di lavoro del progetto.
GitHub li disegna da solo (Mermaid); in VS Code serve l'estensione *Markdown Preview Mermaid Support*.

## Hardware: schema a blocchi

```mermaid
flowchart LR
    USB["USB-C J1<br/>VBUS 5 V · D+/D-"] --> ESD["USBLC6-2SC6<br/>protezione ESD"]
    USB --> CHG["MCP73831<br/>caricatore LiPo<br/>R_PROG 4,7 k → 210 mA"]
    CHG --> BATT["LiPo 1S 603450<br/>1000 mAh"]
    BATT --> Q3["Q3 AO3401A<br/>protezione inversione"]
    Q3 --> J4["J4 / JP1<br/>misura PPK2 · bypass"]
    J4 --> LS["Load sharing<br/>D1 B5819W + Q1 AO3401A"]
    USB -. VBUS .-> LS
    LS --> LDO["XC6220 / 3,3 V<br/>LDO a basso Iq"]
    LDO --> C6["ESP32-C6-MINI-1-N4<br/>Zigbee · USB Serial/JTAG"]
    ESD -. "D+/D- IO12/IO13" .-> C6
    ENC["Encoder PEC11R<br/>24 scatti · pulsante"] -- "A/B IO18/19 · SW IO4" --> C6
    ACC["LIS3DH<br/>accelerometro"] -- "I2C IO20/21 · INT IO5" --> C6
    C6 -- "LED_PWR IO23 (P-MOS Q2)" --> LED["SK6812MINI-E<br/>montaggio inverso, foro luce"]
    C6 -- "LED_DATA IO22 · 33 Ω" --> LED
    BATT -- "partitore 1:2 → IO6 ADC" --> C6
    USB -- "VBUS_DET IO7" --> C6
    CHG -- "STAT → CHG_DET IO14" --> C6
    J3["J3 JST-SH<br/>UART di analisi"] -- "IO16/IO17" --> C6
```

## Firmware: task e flusso degli eventi

```mermaid
flowchart TB
    subgraph HW["Periferiche"]
        PCNT["PCNT<br/>encoder"]
        GPIO["GPIO ISR<br/>pulsante · VBUS · INT LIS3DH"]
        TMR["esp_timer<br/>campionamento · timeout"]
    end
    subgraph T1["input task (prio 6)"]
        INP["input.c<br/>fronti encoder, debounce"]
        BTN["buttons.c<br/>macchina a stati dei gesti"]
    end
    subgraph T2["app task (prio 5)"]
        APP["main.c<br/>eventi → comandi<br/>batteria · letargo"]
    end
    subgraph T3["zigbee task (prio 5)"]
        ZB["zb_knob.c<br/>endpoint 1 Color Dimmer Switch<br/>binding · report batteria"]
        STACK["esp-zboss 1.6.9"]
    end
    PCNT --> INP
    GPIO --> INP
    TMR --> BTN
    INP --> BTN
    INP -- "EV_ROTATE" --> Q[("coda eventi<br/>32 elementi")]
    BTN -- "EV_BUTTON (in testa)" --> Q
    Q --> APP
    APP -- "esp_zb_lock_acquire" --> ZB
    ZB --> STACK
    APP -- "led.c (RMT solo a LED acceso)" --> LED["LED"]
    APP -- "power.c" --> SLEEP["light sleep · deep sleep"]
```

## Firmware: stati di alimentazione

```mermaid
stateDiagram-v2
    [*] --> Attivo: boot / risveglio
    Attivo --> LightSleep: nessun evento per 1,5 s<br/>(Sleepy End Device, keep-alive 7,5 s)
    LightSleep --> Attivo: encoder · pulsante · VBUS · pacchetto Zigbee
    Attivo --> DeepSleep: inattivo da 10 min<br/>e nessun comando in volo
    LightSleep --> DeepSleep: inattivo da 10 min
    DeepSleep --> Attivo: ext1: pulsante, encoder,<br/>LIS3DH (tocco), VBUS<br/>oppure timer 6 h (report batteria)
    note right of DeepSleep
        LED spento via P-MOS (hold GPIO),
        led_strip distrutta, GPIO isolati,
        stato Zigbee e preset in RTC
    end note
```

## Firmware: gesti della manopola

```mermaid
stateDiagram-v2
    [*] --> Riposo
    Riposo --> Premuto: pressione
    Premuto --> Riposo: rilascio < 800 ms → <b>clic</b><br/>(finestra doppio clic 300 ms)
    Premuto --> RotazionePremuta: rotazione mentre premuto<br/>→ <b>temperatura colore</b>
    RotazionePremuta --> Riposo: rilascio
    Premuto --> Lunga: 800 ms senza girare<br/>→ <b>luce notte</b> (livello 25)
    Lunga --> Store: 3 s
    Store --> Riposo: rilascio entro 10 s<br/>→ <b>salva preset</b> (Scenes store)
    Store --> Reset: 10 s → <b>reset di fabbrica</b>
    Reset --> [*]
    Riposo --> Riposo: rotazione → <b>luminosità</b><br/>(step 8, accelerazione)
    Riposo --> Riposo: triplo clic → <b>preset successivo</b><br/>(Scenes recall, LED del colore del preset)
```

## Integrazione Zigbee

```mermaid
sequenceDiagram
    participant K as Smart Zigbee Knob<br/>(End Device)
    participant C as Coordinatore<br/>Zigbee2MQTT / ZHA
    participant L as Luci / gruppo<br/>(binding)
    participant HA as Home Assistant
    K->>C: join / rejoin (pairing 180 s, LED blu)
    C-->>K: binding verso le luci o il gruppo
    Note over K,L: con i binding i comandi arrivano<br/>alle luci anche a Home Assistant spento
    K->>L: On/Off toggle · Level step · Color step · Scenes
    K->>C: stessi comandi (azioni `toggle`, `brightness_step_up`, ...)
    C->>HA: MQTT `zigbee2mqtt/<nome>/action`
    K->>C: report Power Configuration<br/>(batteria %, ogni 6 h o su richiesta)
    C->>HA: sensore batteria
```

## Flusso di lavoro del progetto

```mermaid
flowchart LR
    subgraph PCB["PCB/ (KiCad 10)"]
        GS["genera_schema.py"] --> SCH[".kicad_sch<br/>ERC 0"]
        SCH --> PCBF[".kicad_pcb<br/>sbroglio a mano + route_one.py<br/>DRC 0"]
        PCBF --> VER["scripts/verifica_schema.py<br/>pinout ↔ Kconfig ↔ schema ↔ PCB"]
        PCBF --> EXP["BOM · CPL · Gerber zip<br/>STEP · render"]
    end
    subgraph FW["Firmware/ (ESP-IDF 6.1)"]
        KC["main/Kconfig.projbuild<br/>pin e tempi"] --> BUILD["idf.py build<br/>flash via USB-C"]
        Z2M["zigbee2mqtt/<br/>convertitore esterno"]
    end
    subgraph CASE["Case/ (FreeCAD 1.1)"]
        GEN["genera_contenitore.py<br/>foglio Parametri"] --> INT["verifica_interferenze.py<br/>0 interferenze"]
        INT --> TAV["crea_tavola.py + esporta_tavola.py<br/>tavole ISO E 2×2"]
        GEN --> STL["STEP / STL"]
    end
    KC -. "stesso pinout" .-> VER
    EXP -- "SmartZigbeeKnob_PCB.step" --> INT
    EXP --> JLC["JLCPCB<br/>produzione + assemblaggio"]
    STL --> PRINT["stampa 3D"]
```
