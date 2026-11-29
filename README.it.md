# Smart Zigbee Knob

*[English](README.md) · Italiano*

Manopola Zigbee **a batteria ricaricabile**: un solo comando, una manopola di qualità
(ruota e premi), con 4 preset richiamabili con i gesti. Basata su ESP32-C6 (modulo
ESP32-C6-MINI-1 su scheda rotonda Ø60 mm).
Firmware ESP-IDF, si integra con **Zigbee2MQTT** e **ZHA** e, con i binding, comanda
le luci anche a Home Assistant spento.

<p align="center">
  <img src="Case/render/case_montato.png" width="46%" alt="Contenitore montato con pomello">
  <img src="Case/render/case_esploso.png" width="46%" alt="Vista esplosa: fondo con PCB, coperchio, guida ottica, pomello">
</p>

| | |
|:---:|:---:|
| ![PCB lato componenti](PCB/render/pcb_3d_sotto.png) | ![PCB lato manopola](PCB/render/pcb_3d_sopra.png) |
| *Lato saldature: modulo ESP32-C6 con antenna sporgente, LiPo, USB-C* | *Lato manopola: encoder PEC11R e foro luce del LED* |
| ![Modulo ESP32-C6 e alimentazione](PCB/render/pcb_modulo_esp32_dettaglio.png) | ![Contenitore aperto con il PCB](Case/render/case_aperto.png) |
| *Dettaglio: modulo, LDO, caricatore e protezioni* | *Fondo con PCB montato, torrette e sede batteria* |

**In sintesi**
- Scheda rotonda Ø60 mm, 2 strati, 49 componenti montati da JLCPCB su un solo lato; encoder a mano.
- Batteria LiPo 1000 mAh ricaricabile da USB-C (210 mA), protezione contro l'inversione, misura in sede con PPK2.
- Sleepy End Device: light sleep dopo 1,5 s, letargo dopo 10 min, risveglio al tocco (LIS3DH).
- LED RGB a montaggio inverso: la luce esce da un foro nel PCB e sale in una guida ottica nel coperchio.
- Contenitore Ø76 mm in tre pezzi stampati, viti solo dal basso, tutto parametrico in FreeCAD.
- Diagrammi di architettura (hardware, firmware, Zigbee): [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (in inglese).

## Pronto per la produzione

Nella cartella [PCB/](PCB/) c'è tutto quello che serve per far produrre e assemblare la scheda da JLCPCB,
già verificato (ERC 0, DRC 0, coerenza schema/PCB/firmware 0, una riga CPL per ogni componente):

| File | Uso |
|---|---|
| [gerber/SmartZigbeeKnob_gerber.zip](PCB/gerber/SmartZigbeeKnob_gerber.zip) | Gerber 2 strati + fori PTH/NPTH separati, pronto da caricare |
| [bom/SmartZigbeeKnob_BOM_JLCPCB.csv](PCB/bom/SmartZigbeeKnob_BOM_JLCPCB.csv) | distinta con codici LCSC, 29 righe / 49 componenti, un solo fornitore |
| [bom/SmartZigbeeKnob_CPL_JLCPCB.csv](PCB/bom/SmartZigbeeKnob_CPL_JLCPCB.csv) | posizioni e rotazioni per l'assemblaggio (lato Bottom) |
| [SmartZigbeeKnob_schema.pdf](PCB/SmartZigbeeKnob_schema.pdf) | schema elettrico A3 |
| [3d/SmartZigbeeKnob_PCB.step](PCB/3d/SmartZigbeeKnob_PCB.step) | modello 3D completo con i componenti reali |
| [SmartZigbeeKnob.kicad_pro](PCB/SmartZigbeeKnob.kicad_pro) | progetto KiCad 10 sorgente |

Assemblaggio su un solo lato, parti Basic tranne 10 Extended, costo componenti circa 11 $ a scheda.
La procedura passo-passo è in [Ordinare le schede assemblate da JLCPCB](#ordinare-le-schede-assemblate-da-jlcpcb);
l'encoder (unico THT, lato manopola) si salda a mano.

## Struttura

| Cartella | Contenuto |
|---|---|
| [Firmware/](Firmware/) | progetto ESP-IDF v6.1 (`main/`, `sdkconfig`), convertitore [Zigbee2MQTT](Firmware/zigbee2mqtt/), `.claude` del firmware |
| [PCB/](PCB/) | progetto KiCad 10: schema e PCB rotondo Ø60 mm, BOM/CPL/Gerber per JLCPCB, STEP, render, script |
| [Case/](Case/) | contenitore, guida ottica e pomello parametrici in FreeCAD: STEP/STL e tavole quotate |
| [docs/HARDWARE.md](docs/HARDWARE.md) | (in inglese) schema a blocchi, pinout, distinta componenti, consumi, PCB, contenitore, revisioni |

## Comandi

| Gesto | Comando Zigbee | Azione Z2M |
|---|---|---|
| Ruota | Level Control *step with on/off* | `brightness_step_up` / `_down` |
| Ruota tenendo premuta la manopola | Color Control *step color temperature* | `color_temperature_step_up` / `_down` |
| Clic manopola | On/Off *toggle* | `toggle` |
| Doppio clic manopola | *move to level* 254 | `brightness_move_to_level` |
| Pressione lunga manopola (0,8-3 s, senza girare) | *move to level* 25 (luce notte) | `brightness_move_to_level` |
| Triplo clic | preset successivo 1→2→3→4→1: Scenes *recall*, il LED si accende del colore del preset | `recall_1` … `recall_4` |
| Manopola tenuta premuta 3 s e rilasciata | Scenes *store* nel preset corrente (salva lo stato attuale delle luci); si salva al rilascio, così tenendo premuto fino al reset (10 s) non si sovrascrive un preset | `store_1` … `store_4` |
| Clic BOOT (sulla scheda) | invia subito la batteria | — |
| Manopola 10 s oppure BOOT 5 s | reset di fabbrica e nuovo pairing | — |

Colori dei preset: 1 ciano, 2 viola, 3 giallo, 4 bianco. Il preset corrente resta memorizzato
anche durante il letargo.

Rotazione: i comandi partono al massimo ogni 80 ms, accumulando gli scatti, con
accelerazione (giro veloce = passi più grandi). Orario = più luce / luce più fredda.

## LED di stato (RGB SK6812MINI-E, montaggio inverso)

| Colore | Significato |
|---|---|
| Arancio che respira lentamente | USB collegata, **in carica** |
| Verde fisso tenue | USB collegata, **carica completa** |
| Blu che respira | ricerca della rete Zigbee (pairing) |
| Verde, 3 lampeggi | entrato in rete |
| Un lampo lungo del colore del preset | preset richiamato (triplo clic) |
| 2 lampeggi del colore del preset (1 ciano, 2 viola, 3 giallo, 4 bianco) | preset salvato |
| Un lampo verde / giallo / rosso al risveglio dal letargo con il push (non per un urto) | batteria > 50 % / 20-50 % / < 20 % |
| Rosso, 2 lampi brevi | batteria sotto il 10 %: ricaricare |
| Bianco fisso 1 s | reset di fabbrica |

Collegando il cavo USB il dispositivo si sveglia anche dal letargo e mostra subito lo stato della
carica; finché il cavo resta collegato non va in letargo. Il LED è alimentato solo quando è acceso
(da spento 0 µA); la luminosità massima si regola in menuconfig (`Luminosita' massima`).

## Misurare il consumo (Nordic PPK2)

Sulla scheda c'è **J4**, un connettore **JST-SH a 3 poli** (passo 1 mm, SMD, basso) accanto al
connettore della LiPo, con l'imbocco verso il bordo: pin 1 = batteria (BATT_RAW), pin 2 = circuito
(+BATT), pin 3 = GND. Accanto c'è **JP1**, un ponte a stagno tra i pin 1 e 2.

> **Importante:** nell'uso normale **JP1 deve essere chiuso** con una goccia di stagno,
> altrimenti la batteria non alimenta il circuito (con l'USB collegata funziona comunque).

Per misurare il consumo:

1. Scollega l'USB (con l'USB collegata il dispositivo non dorme e si alimenta dal cavo).
2. Apri JP1 (togli lo stagno con la treccia dissaldante).
3. Collega il PPK2 in modalità **Ampere meter** con un cavetto JST-SH 3 poli
   (si trovano già crimpati, "JST SH 1.0 mm 3 pin"): VIN al pin 1, VOUT al pin 2, GND al pin 3.
4. In nRF Connect → Power Profiler avvia la misura: vedi i picchi della radio, il light sleep tra un
   poll e l'altro e, dopo 10 minuti senza tocchi, il letargo.
5. Finito, richiudi JP1.

Se misuri spesso, puoi anche lasciare JP1 aperto e tenere inserito nel J4 un connettore JST-SH
con i fili 1 e 2 uniti: fa da "ponticello" e si toglie in un attimo.

## Gestione energia

1. **Attivo**: mentre la usi il chip è sveglio e l'encoder è contato in hardware (PCNT).
2. **Light sleep** dopo 1,5 s di inattività: resta in rete come *Sleepy End Device* e
   qualsiasi movimento o tasto lo sveglia in pochi ms. Nessun comando perso, risposta immediata.
3. **Letargo (deep sleep)** dopo 10 minuti senza tocchi. Si risveglia con:
   - il **push della manopola**: il comando viene eseguito appena il dispositivo rientra
     in rete (~0,5-1 s);
   - il **cavo USB**: collegandolo si sveglia e mostra lo stato della carica;
   - il **sensore di movimento** LIS3DH: basta toccare il
     dispositivo e, quando giri la manopola, è già pronto. Se dopo un risveglio da movimento
     non lo usi entro 60 s, torna in letargo;
   - un **timer ogni 6 ore** per comunicare la batteria e restare nella rete.

Tutti i tempi si cambiano in `idf.py menuconfig` → **Smart Zigbee Knob**.

## Ordinare le schede assemblate da JLCPCB

Tutti i componenti sono a catalogo LCSC/JLCPCB (codici nella proprietà `LCSC` dei simboli; dettagli e
Basic/Extended in [docs/HARDWARE.md](docs/HARDWARE.md)). I file per l'ordine sono in `PCB/gerber/`
e `PCB/bom/`, rigenerabili con:

```powershell
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\PCB
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-x2 --no-netlist --subtract-soldermask -o gerber/ SmartZigbeeKnob.kicad_pcb
```
```powershell
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb export drill --format excellon --excellon-units mm --excellon-separate-th -o gerber/ SmartZigbeeKnob.kicad_pcb
```

Procedura:
1. Su [jlcpcb.com/quote](https://cart.jlcpcb.com/quote) carica `PCB/gerber/SmartZigbeeKnob_gerber.zip`.
   Impostazioni: 2 strati, 1,6 mm, colore a piacere, finitura **ENIG** consigliata (pad LGA del LIS3DH e
   pad fini del modulo), "Remove order number: specify a location" se non vuoi il codice sulla scheda.
2. Attiva **PCB Assembly**: lato **Bottom**, *Economic*. Tutto il montato sta sotto, LED compreso
   (montaggio inverso, la luce esce da un foro nel PCB). Sopra resta solo l'encoder, a foro passante:
   spunta "assemblaggio THT" oppure lo saldi tu (5 pin, 2 minuti).
3. Carica `PCB/bom/SmartZigbeeKnob_BOM_JLCPCB.csv` e `PCB/bom/SmartZigbeeKnob_CPL_JLCPCB.csv`
   (49 componenti: controlla che JLCPCB li riconosca tutti, nessuna riga "not found").
4. Controlla l'anteprima del piazzamento. La CPL contiene già le correzioni di rotazione e posizione per
   JLCPCB (`PCB/scripts/cpl_jlcpcb.py`): il pin 1 di ogni modello JLCPCB deve cadere sul segno in serigrafia
   (U1, U2-U5, Q1-Q3, D1, LED1, J1-J4). Se qualcosa non torna, correggi la CPL e ricaricala: le modifiche
   fatte nel visore si perdono al ricaricamento.
5. Le 10 parti Extended costano 3 $ ciascuna una tantum; le Basic sono gratis.

Dopo il montaggio: chiudi **JP1** con una goccia di stagno (altrimenti la batteria non alimenta il circuito),
collega la LiPo a J2, carica il firmware dalla USB-C.

## Compilazione e flash

Richiede ESP-IDF ≥ 5.3 (testato con **ESP-IDF v6.1**). Le librerie Zigbee
(`esp-zigbee-lib` / `esp-zboss-lib` 1.6.9) vengono scaricate automaticamente.

```powershell
. C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\Firmware
idf.py set-target esp32c6
idf.py build
idf.py -p COMx flash monitor
```

Programmazione e log passano dalla USB-C (USB Serial/JTAG nativa): esptool mette il C6 in download da solo,
anche su scheda vergine. BOOT e RESET (SW6/SW7, lato saldature, sotto la batteria) servono solo in emergenza:
tieni premuto **BOOT**, premi e rilascia **RESET**, poi rilascia BOOT. Con la
USB collegata al PC il dispositivo non va in light sleep, quindi i log restano stabili.

Per cancellare anche l'associazione Zigbee: `idf.py -p COMx erase-flash flash`.

Flash e log passano dalla USB-C (USB Serial/JTAG nativa). Per analizzare il comportamento anche durante
il letargo profondo, quando la USB nativa si spegne, c'è **J3**: JST-SH a 3 poli (1 GND, 2 TX, 3 RX,
livelli 3,3 V) da collegare a un adattatore USB-seriale (TX di J3 → RX dell'adattatore). Stesso
connettore e stesso cavetto di J4.

## Pairing con Zigbee2MQTT

1. Copia [Firmware/zigbee2mqtt/smart_zigbee_knob.mjs](Firmware/zigbee2mqtt/smart_zigbee_knob.mjs) in
   `<z2m-data>/external_converters/` e riavvia Zigbee2MQTT.
2. Attiva *Permit join*.
3. Accendi la manopola: se non è mai stata associata, il LED **respira in blu** mentre
   cerca la rete e fa **3 lampeggi verdi** quando entra.
4. In Z2M apri il dispositivo e premi **Reconfigure** tenendolo sveglio (gira la manopola):
   così vengono creati i binding verso il coordinatore e configurato il report della batteria.

Con **ZHA** non serve nessun convertitore: i comandi arrivano come `zha_event`.

### Comandare le luci senza Home Assistant (binding)

In Z2M → dispositivo → **Bind**: collega l'endpoint 1 a una lampada o a un gruppo per i
cluster *OnOff*, *LevelCtrl*, *ColorCtrl* e *Scenes*. I comandi vanno direttamente alle luci
e la manopola funziona anche con Home Assistant spento.

### Preset (scene)

I 4 preset sono scene con ID 1-4 salvate nelle lampade collegate. Con il **triplo clic** passi
al preset successivo (il LED mostra il suo colore); per salvarne uno, regola le luci come vuoi e
**tieni premuta la manopola 3 s**: lo stato attuale viene salvato nel preset corrente (2 lampeggi).
Se usi un gruppo Zigbee, imposta il suo ID in menuconfig (`Group ID usato per le scene`).

### Esempio di automazione Home Assistant (Z2M, MQTT)

```yaml
alias: Manopola - preset 1 apre la scena relax
triggers:
  - trigger: mqtt
    topic: zigbee2mqtt/SmartZigbeeKnob/action
    payload: recall_1
actions:
  - action: scene.turn_on
    target:
      entity_id: scene.relax
mode: single
```

## Struttura del codice

| File | Ruolo |
|---|---|
| `Firmware/main/main.c` | logica applicativa: eventi → comandi Zigbee, batteria, letargo |
| `Firmware/main/input.c` | encoder (PCNT), campionamento pulsanti, risveglio dal light sleep |
| `Firmware/main/buttons.c` | debounce e gesti (clic, doppio clic, pressione lunga, salvataggio, reset) |
| `Firmware/main/zb_knob.c` | stack Zigbee: endpoint, commissioning, invio comandi, report batteria |
| `Firmware/main/power.c` | power management, cause di risveglio, ingresso in deep sleep |
| `Firmware/main/lis3dh.c` | accelerometro come sensore di tocco |
| `Firmware/main/battery.c` | misura della LiPo con ADC calibrato |
| `Firmware/main/led.c` | LED SK6812: animazioni, stato carica, alimentazione solo quando acceso |
| `Firmware/main/Kconfig.projbuild` | tutti i parametri (pin, passi, tempi, soglie) |
| `Firmware/zigbee2mqtt/smart_zigbee_knob.mjs` | convertitore esterno Zigbee2MQTT |

## Licenza

Software libero e hardware aperto:

| Parte | Licenza |
|---|---|
| Firmware (`Firmware/`) e script | [MIT](LICENSE) |
| Hardware: schema, PCB, contenitore (`PCB/`, `Case/`) | [CERN-OHL-P v2](LICENSE-HARDWARE) (open hardware permissiva) |
| Documentazione, tavole e render | [CC BY 4.0](LICENSE-DOCS) |

Librerie di terzi, parti delle librerie KiCad e modelli 3D dei produttori restano con i loro termini:
vedi [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Copyright (c) 2026 Mirko Ugolini.
