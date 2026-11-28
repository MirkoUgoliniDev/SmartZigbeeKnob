# Smart Zigbee Knob — hardware

Scheda custom a batteria LiPo ricaricabile da USB-C, con modulo **ESP32-C6-MINI-1**,
encoder di qualità come unico comando (preset con i gesti), LED RGB di stato, sensore di movimento
per uscire dal letargo e connettore J4 per misurare il consumo con un Nordic PPK2.

## Perché un modulo e non il chip nudo

L'ESP32-C6 nudo (QFN40) richiede rete di adattamento RF, quarzo da 40 MHz, flash esterna
e un'antenna progettata e tarata: senza strumenti RF la portata Zigbee ne soffre.
Il modulo **ESP32-C6-MINI-1-N4** (13,2 × 16,6 mm, 4 MB flash, antenna PCB) ha già tutto
questo, è certificato e si salda a mano (passo 0,8 mm, pad laterali + pad di massa centrale:
consigliato stagno sul pad centrale e aria calda, oppure piastra).
Variante **-1U** con connettore U.FL se il contenitore è metallico.

## Schema elettrico (KiCad 10)

- [PCB/SmartZigbeeKnob.kicad_pro](../PCB/SmartZigbeeKnob.kicad_pro): progetto KiCad
- [PCB/SmartZigbeeKnob_schema.pdf](../PCB/SmartZigbeeKnob_schema.pdf): schema in PDF (A3)
- [PCB/genera_schema.py](../PCB/genera_schema.py): genera lo schema. I valori dei componenti
  sono nel dizionario `P` e le impronte in `FP`. Dopo una modifica:
  `python PCB/genera_schema.py`. ERC: 0 violazioni.

Lo schema usa solo simboli e impronte delle librerie ufficiali KiCad 10, con impronta e codice
produttore (MPN) già assegnati. Il regolatore è disegnato con il simbolo XC6220B331MR, che ha
la stessa piedinatura del RT9080-33GJ5; l'encoder usa l'impronta ALPS EC11E, compatibile con il PEC11R.
I collegamenti sono fatti con etichette di rete: in KiCad *Strumenti → Aggiorna PCB da schema*
porta tutto nel PCB.

## PCB (KiCad 10)

- [PCB/SmartZigbeeKnob.kicad_pcb](../PCB/SmartZigbeeKnob.kicad_pcb): **rotondo Ø60 mm**, 2 strati, spessore 1,6 mm
- Render: [sopra](../PCB/render/pcb_sopra.png), [sotto](../PCB/render/pcb_sotto.png),
  [3D sopra](../PCB/render/pcb_3d_sopra.png), [3D sotto](../PCB/render/pcb_3d_sotto.png);
  strati in PDF: [pcb_strati.pdf](../PCB/render/pcb_strati.pdf)
- **Modello 3D completo** per progettare il contenitore: [PCB/3d/SmartZigbeeKnob_PCB.step](../PCB/3d/SmartZigbeeKnob_PCB.step)
  (scheda + tutti i componenti, pomello Ø30 compreso). Il pomello (segnaposto per il contenitore) e i
  pulsanti BOOT/RESET sono generati in modo parametrico da
  [PCB/3d/genera_modelli_3d.py](../PCB/3d/genera_modelli_3d.py) con FreeCAD:
  `& "C:/Program Files/FreeCAD 1.1/bin/freecadcmd.exe" genera_modelli_3d.py`, poi `genera_pcb.py models`.
- Encoder SW1: modello **reale** del catalogo LCSC (`easyeda2kicad --3d --lcsc_id C143790`, file
  `SW-TH_5P-L12.5-W13.4-P2.50-LS14.5.step`), ruotato di -90° e spostato sull'asse dell'impronta ALPS EC11E
  (offset 7,5 ; -2,5 ; 5,5 mm: il modello ha l'albero sull'origine e il fondo del corpo a z = -5,5).
  Albero: 15 mm sopra il corpo, cioè circa 21,5 mm dal PCB; il pomello va da 12,5 a 24,5 mm.
- Modulo ESP32-C6-MINI-1: modello 3D **ufficiale Espressif** (repository github.com/espressif/kicad-libraries,
  file in `PCB/3d/espressif/`), allineato all'impronta KiCad con offset (-6,55 ; -5,6 ; 0,5) mm.
  USB-C GCT USB4105 e JST-SH (J3, J4): modelli ufficiali KiCad. J2 (JST-PH SMD) e LED1 (SK6812MINI-E):
  modelli del catalogo LCSC/EasyEDA scaricati con `easyeda2kicad --3d --lcsc_id C295747 C5149201`
  in `PCB/3d/lcsc/` (J2 allineato all'impronta KiCad con offset +1,0 ; -2,45 mm).
- **Contenitore** (cartella `Case/`, FreeCAD parametrico con foglio "Parametri", script
  `genera_contenitore.py`): disco Ø76 (parete 2 mm, interno Ø72 per far posto all'antenna), altezza
  25,3 mm senza pomello: pavimento 2 + 12,6 sotto il PCB (J2 JST-PH 5,6 + batteria 603450 da 6 + 1 di gioco)
  + PCB 1,6 + 7,1 sopra (corpo encoder 6,6 + 0,5) + piastra 2. Con una 103450 (10 mm) basta cambiare `batt_t`. Due pezzi: *Fondo* (torrette per le 4 viti
  M2,5 dal basso, sede batteria, feritoia USB-C) e *Coperchio* (piastra con foro per la boccola M7
  dell'encoder, bussole per le viti autofilettanti, boss della guida ottica con 2 perni Ø2,3 nei fori
  H5/H6), più la *GuidaOttica* Ø3 lunga 9 mm. Il dado dell'encoder stringe la piastra sulla boccola.
  Verifica interferenze con il PCB montato (`verifica_interferenze.py`, importa lo STEP di KiCad): 0;
  `Contenitore_con_PCB.FCStd` contiene anche il PCB per il controllo visivo. Tavole quotate ISO E 2×2
  con riferimenti ai parametri (`crea_tavola.py` + `esporta_tavola.py`): `Contenitore_Tavola1_Fondo.pdf`,
  `Contenitore_Tavola2_Coperchio.pdf`, `Contenitore_Tavola3_Pomello.pdf`.
- **Pomello** (stesso script, pezzo *Pomello*): Ø30 × 14 mm, bordo raccordato R2,5, 1 mm sopra il coperchio.
  Da sotto: sede Ø13 fino a quota 11,8 che copre dado M7 e boccola, poi foro a D per l'albero PEC11R
  (Ø6 con piano a 4,5 sul lato +X, misurato sul modello LCSC: il piano inizia a 15 mm dal PCB, sotto è
  tondo), foro radiale Ø2,5 lungo +X per un grano M3 che preme sul piano. Verifica interferenze con
  l'encoder: 0. Nessuna vite visibile sul lato superiore: le 4 M2,5 entrano dal fondo.
- **Centraggio**: il coperchio ha un labbro (anello 1 mm × 2 mm, gioco 0,25) che entra nel fondo sotto il
  piano di divisione, così i due gusci restano allineati e le viti non lavorano di taglio.
- Controlli finali: ogni pezzo è un solido unico, chiuso e valido (Fondo 17,3 cm³, Coperchio 13,1,
  Pomello 9,2); nessun volume in comune fra i pezzi né con il PCB montato.
- Ingombri: pomello fino a 28,5 mm sopra il PCB; sotto il PCB al massimo 5,6 mm (J2),
  e circa 3 mm per i connettori J2 e J4.
- [PCB/genera_pcb.py](../PCB/genera_pcb.py): piazzamento (tabella `PLACE`), contorno, piani GND,
  sbroglio con Freerouting, via di cucitura. Va eseguito con il Python di KiCad:

```powershell
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\PCB
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py place               # ricrea la scheda da zero
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py route 60 00:06:00   # sbroglio (parte dalle piste esistenti)
& "C:\Program Files\KiCad\10.0\bin\python.exe" genera_pcb.py fill                # solo riempimento piani
```

Prima di `place` rigenerare la netlist dallo schema:
`kicad-cli sch export netlist --format kicadsexpr -o SmartZigbeeKnob.net SmartZigbeeKnob.kicad_sch`.
`place` **cancella le piste**: dopo aver tracciato a mano non va più rilanciato.

**Disposizione**
- Lato sopra: solo la manopola. Il LED di stato è a montaggio inverso sul lato sotto, a ore 12
  (centro a 4,2 mm dal bordo): la luce esce dal foro nel PCB. Il frontale resta pulito, stile "dial"
  e l'assemblaggio JLCPCB è a un solo lato (Bottom); l'encoder THT si salda a mano.
- **Guida ottica**: un tondino trasparente Ø3 mm (PMMA) nel guscio porta la luce del LED a filo
  della superficie del contenitore. Base appoggiata sul PCB attorno al foro (il LED sta sotto), faccia superiore
  smerigliata per un punto di luce uniforme, foro nel guscio in materiale opaco. Il cerchio Ø3
  sullo strato commenti del PCB ne segna la posizione.  La guida è tenuta da un **supporto stampato
  in 3D** fissato al PCB con due fori non metallizzati Ø2,5 mm (H5, H6) simmetrici rispetto al LED:
  centri a (24,5 ; 4,45) e (35,5 ; 4,45) mm, interasse 11 mm, per viti o perni da 2,5 mm
  (posizione trovata da `scripts/aggiungi_fori_led.py`, costante `LED_FIX_HOLES` in `genera_pcb.py`).
- Lato sotto: tutta l'elettronica. Il modulo ESP32-C6 sta sul bordo destro con l'**antenna che sporge di
  5,5 mm** fuori dalla scheda, come raccomanda Espressif: il contenitore deve lasciarle spazio e non
  essere metallico in quel punto.
- USB-C sul bordo inferiore (ore 6), con BOOT e RESET ai lati; connettore della LiPo a sinistra,
  con l'imbocco verso il basso; sopra c'e' J4 (JST-SH per il PPK2, imbocco verso il bordo) e accanto JP1 (ponte a stagno).
- Il sensore di movimento LIS3DH sta sotto la manopola, tra i pin dell'encoder.
- 4 fori M2,5 sulle diagonali, a 25,5 mm dal centro.

**Regole**: piste di segnale 0,2 mm, alimentazioni 0,3 mm (per circa 0,5 A bastano: una pista esterna
da 0,3 mm porta circa 1 A), isolamento 0,15 mm, via 0,6/0,3 mm, distanza foro-rame 0,19 mm (la richiede il land pattern
ufficiale della USB-C GCT USB4105 tra pad e fori di centraggio). Rientra nelle capacità standard di
JLCPCB/PCBWay. Piani GND su entrambi i lati, cuciti da circa 150 via.

**Stato**: completamente sbrogliato (Freerouting + l'ultima pista con `scripts/route_one.py`, un piccolo
router A* che usa le collisioni di pcbnew), **DRC senza errori e nessun collegamento mancante**
(restano avvisi estetici sulla serigrafia e sulle razze termiche dei pad meccanici dello schermo USB-C).
Verifica di coerenza automatica (ERC, 30 controlli elettrici sulla netlist, pinout firmware ↔ schema,
impronte/valori/reti di ogni pad PCB ↔ schema): `scripts/verifica_schema.py`, da lanciare con il Python di KiCad. Prima di ordinare conviene comunque aprirlo in KiCad,
dare un'occhiata alle piste e rilanciare *Ispeziona → Controllo regole di progettazione*.

Se modifichi il PCB a mano, da quel momento non rilanciare `genera_pcb.py place`
(ricrea la scheda da zero e cancella le piste).

## Schema a blocchi

```
USB-C ──┬── VBUS ──► MCP73831 (carica 4,2 V) ──► BAT+ ── LiPo 1S (con protezione PCM)
        │                │ STAT ─► partitore ─► GPIO14 (stato carica)
        │                ▼
        │        load sharing (P-MOS + Schottky)
        │                ▼
        │              VSYS ──► RT9080-33 (LDO, Iq 2 µA) ──► 3V3
        │
        ├── VBUS ── 100k/150k ──► GPIO7 (USB presente, sveglia dal letargo)
        └── D-/D+ ──► USBLC6-2 ──► GPIO12 / GPIO13 (USB Serial/JTAG: flash e log)

3V3 ── P-MOS Q2 (gate = GPIO23, pull-up 100k) ──► SK6812MINI ◄── GPIO22 (dato, 33 Ω)

BAT+ ── 1 MΩ ──┬── 1 MΩ ── GND         (partitore batteria, ~2 µA)
               └── 100 nF ── GND ──► GPIO6 (ADC)
```

## Pinout (default del firmware, modificabile da menuconfig)

| GPIO | Funzione | Note |
|---|---|---|
| 0-3 | liberi | LP: disponibili per future aggiunte |
| 4 | Push dell'encoder | LP (pin JTAG MTMS, innocuo con pull-up) |
| 5 | LIS3DH INT1 (oppure sensore a vibrazione) | LP (pin JTAG MTDI: il firmware lo configura come ingresso digitale) |
| 6 | Partitore batteria | ADC1_CH6 |
| 7 | USB presente (VBUS 100k/150k) | LP: collegare il cavo sveglia dal letargo |
| 8 | libero | strapping: lasciato scollegato (pull-up interno) |
| 9 | Pulsante BOOT verso GND | strapping: premuto all'accensione = modalità download |
| 12 / 13 | USB D- / D+ | |
| 14 | Stato carica (STAT 82k/150k) | basso = in carica, alto = finita (82k: VOH di STAT resta sopra VIH anche con VBUS 4,5 V) |
| 16 / 17 | UART0 TX / RX | **J3** JST-SH 3 poli (1 GND, 2 TX dal chip, 3 RX verso il chip), livelli 3,3 V: seriale di analisi, attiva anche nel letargo quando la USB nativa è spenta |
| 18 | Encoder A | |
| 19 | Encoder B | |
| 20 / 21 | I2C SDA / SCL (LIS3DH) | 4,7 kΩ a 3V3 |
| 22 | Dato LED SK6812 (33 Ω in serie) | |
| 23 | Alimentazione LED (gate P-MOS, attivo basso) | pull-up 100 kΩ: LED spento in letargo |
| EN | Reset: 10 kΩ a 3V3 + 1 µF a GND + pulsante RESET | |

Push dell'encoder, INT del sensore e USB presente sono sui **GPIO 0-7 (dominio LP)**, gli unici
che possono svegliare l'ESP32-C6 dal deep sleep. Il push chiude verso GND (pull-up interno).

## Distinta componenti

| Rif. | Componente | Note |
|---|---|---|
| U1 | ESP32-C6-MINI-1-N4 (LCSC C5736265) | rispettare la zona libera sotto l'antenna (niente rame su tutti i layer) |
| U2 | MCP73831T-2ACI/OT (SOT-23-5, LCSC C424093) | caricatore LiPo 4,2 V; R PROG 4,7 kΩ = ~210 mA (scelta prudente: a 500 mA il SOT-23 andrebbe in limitazione termica nel contenitore chiuso; 1000 mAh in ~5 h). Piazzola GND con collegamento pieno al piano e 2 via accanto, per smaltire il calore |
| U3 | RT9080-33GJ5 (TSOT-23-5, LCSC C841192) | LDO 600 mA, Iq 2 µA. Alternativa: XC6220B331MR |
| U4 | LIS3DHTR (LGA-16 3×3, LCSC C15134) | indirizzo 0x19: SDO/SA0 e CS a 3V3 tramite R15 10 kΩ (con SDO a GND il pull-up interno consumerebbe corrente). Si salda ad aria calda; in alternativa vedi sotto |
| U5 | USBLC6-2SC6 (LCSC C7519) | ESD sulle linee USB |
| Q1 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | load sharing: gate su VBUS con 10 kΩ a GND, source su VSYS, drain su BAT |
| Q3 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | **protezione inversione batteria**: in serie sul positivo (drain verso J2, source verso J4/JP1, gate a GND). Cella giusta: Vgs = -Vbat, conduce (~50 mΩ); cella al contrario: interdetto, body-diode bloccato. Rete a valle: BATT_PROT |
| D1 | B5819W (Schottky SOD-123, LCSC C8598, Basic) | da VBUS a VSYS |
| J1 | USB-C 16 pin GCT USB4105-GF-A (LCSC C3020560) | CC1 e CC2 con 5,1 kΩ a GND; impronta e modello 3D ufficiali KiCad |
| J2 | JST-PH 2,0 mm 2 poli **SMD** S2B-PH-SM4-TB (LCSC C295747) | batteria: stesso cavetto JST-PH delle LiPo in commercio, montaggio superficiale con alette di ancoraggio |
| J4 | JST-SH SM03B-SRSS-TB (3 poli, 1 mm, SMD, LCSC C160403) | 1 batteria, 2 circuito, 3 GND: con JP1 aperto ci colleghi il PPK2 (Ampere meter) |
| JP1 | ponte a stagno | **da chiudere con lo stagno per l'uso normale**; si apre solo per misurare il consumo |
| BT1 | LiPo 1S 1000 mAh (es. 603450) **con PCM integrato** | **Polarità**: pin 1 di J2 = + (segno "+" in serigrafia). Le LiPo con JST-PH hanno cavetti con polarità non univoca: verificare comunque con il tester; se è invertita Q3 blocca tutto e non si rompe nulla. |
| SW1 | Encoder Bourns PEC11R-4215F-S0024 (LCSC C143790) | 24 scatti / 24 impulsi, con pulsante, albero D 15 mm (il 4220K con albero 20 mm zigrinato ha stock quasi nullo). Vedi nota |
| SW6, SW7 | BOOT e RESET | XKB TS-1187A-B-A-B (LCSC C318884, Basic) |
| LED1 | SK6812MINI-E (3,2×2,8 mm, LCSC C5149201) | LED RGB indirizzabile **a montaggio inverso sul lato sotto**: emette attraverso un foro luce 3,0×2,6 mm (angoli r 0,3) fresato nel PCB verso la guida ottica. Il foro è disegnato su Edge.Cuts a livello scheda da `genera_pcb.py` (costante `LED_HOLE`), al posto di quello dell'impronta KiCad (3,5×3,1, troppo vicino ai pad): non fare "Aggiorna impronta dalla libreria" su LED1, altrimenti torna il foro grande. Alimentato a 3,3 V (specifica 3,5 V min, prassi comune; da verificare sul prototipo) |
| Q2 | AO3401A (P-MOS SOT-23, LCSC C15127, Basic) | toglie l'alimentazione al LED da spento (da acceso a vuoto consumerebbe ~1 mA) |
| C | 1 µF sul LED, 10 µF + 100 nF su 3V3 vicino al modulo, 4,7 µF in/out LDO e caricatore, 1 µF su EN, 100 nF partitore, 2× 10 nF encoder | |
| R | 2× 1 MΩ partitore, 2× 4,7 kΩ I2C, 2× 5,1 kΩ CC, 10 kΩ EN, 10 kΩ gate Q1 (scarica VBUS in ~40 ms allo scollegamento: altrimenti VSYS resta sul body-diode di Q1 e il 3V3 scende sotto 3,0 V per 150 ms con cella bassa), 100 kΩ gate Q2, 2× 1 kΩ serie encoder, 4,7 kΩ PROG, 100 kΩ + 150 kΩ VBUS_DET e 82 kΩ + 150 kΩ CHG_DET, 33 Ω dato LED | |

### Encoder: perché il PEC11R 24/24

- Il firmware conta l'encoder in **hardware (PCNT) a quadratura ×4**, con filtro anti-glitch
  e isteresi di 3 fronti su 4: nessuno scatto perso o doppio, anche girando velocemente.
- Con un encoder "impulsi = scatti" in posizione di riposo i contatti A e B sono **aperti**:
  i pull-up non consumano nulla mentre dorme. **Verificalo col tester sul pezzo che compri**:
  se a riposo un contatto resta chiuso, ogni pull-up consuma ~70 µA.
- Filtro consigliato: 1 kΩ in serie su A e B, 10 nF verso GND lato GPIO.
- Encoder con 2 fronti per scatto (es. 30 scatti/15 impulsi): impostare
  `Fronti per scatto = 2` in menuconfig.

### Sensore di risveglio: LIS3DH

- **LIS3DH**: ~3 µA, rileva il tocco della manopola in qualsiasi orientamento (filtro passa-alto),
  soglia regolabile. Se non vuoi saldare il package LGA puoi usare un modulino breakout
  (GY-LIS3DH / Adafruit 2809) cablato sugli stessi pin. Il firmware supporta ancora, come opzione
  di menuconfig, un sensore a vibrazione SW-18010P sullo stesso pin, ma sulla scheda non c'è piu'
  la sua piazzola.

## Produzione e assemblaggio JLCPCB

Tutti i componenti sono a catalogo LCSC/JLCPCB (verificato il 2026-11-27 con l'API parti JLCPCB,
script `scripts/jlc_api.py`). Il codice e' nella proprieta' **LCSC** di ogni simbolo dello schema.

- **Basic** (nessun costo di caricamento): tutte le resistenze e i condensatori, Q1/Q2, D1, SW6/SW7.
- **Extended** (3 $ una tantum ciascuno): U1, U2, U3, U4, U5, J1, J2, J3+J4 (stesso codice), LED1, SW1 (10 codici).
- **Assemblaggio a un solo lato (Bottom)**: tutto il montato sta sotto, LED compreso (montaggio inverso).
- **THT**: solo l'encoder SW1 sul lato sopra: JLCPCB lo assembla con supplemento, oppure si salda a mano (5 pin).
- J3 (UART) usa lo stesso JST-SH di J4 (C160403): nessuna parte Extended in più.
- JP1 è solo rame: non va nella BOM.

File per l'ordine (cartella `PCB/bom/`): `SmartZigbeeKnob_BOM_JLCPCB.csv` (colonne Comment,
Designator, Footprint, LCSC Part #) e `SmartZigbeeKnob_CPL_JLCPCB.csv` (posizioni). Gerber e forature
con `kicad-cli pcb export gerbers` / `drill` (vedi README).

## Consumi stimati (da misurare sul prototipo)

| Stato | Corrente | Quando |
|---|---|---|
| Attivo (manopola in uso) | 20-40 mA | pochi secondi a interazione |
| Light sleep in rete (Sleepy End Device) | ~0,15-0,3 mA | fino a 10 min dopo l'ultimo tocco |
| Letargo (deep sleep) | ~15 µA (chip 7 + LDO 2 + LIS3DH 3 + partitore 2 + caricatore) | resto del tempo |

Con 1000 mAh e un uso domestico tipico (decine di interazioni al giorno) la stima teorica
supera l'anno; in pratica conta **6-12 mesi**, finché non hai misurato i consumi reali.

Per ridurre ancora il consumo in light sleep si può abilitare
`CONFIG_PM_POWER_DOWN_PERIPHERAL_IN_LIGHT_SLEEP`: in quel caso solo i GPIO 0-7 possono
svegliare il chip, quindi anche encoder A/B andrebbero spostati sui pin LP.

## Revisione elettrica (2026-11-28)

Esito: topologia corretta (load sharing, caricatore, LDO, USB, ADC, LIS3DH, strapping del C6, LED, J4/JP1
verificati). Modifiche applicate: R3 2 k → 4,7 k (carica ~210 mA), R5 100 k → 10 k (scarica di VBUS), R20
100 k → 82 k (margine CHG_DET), Q3 AO3401A di protezione contro l'inversione della batteria (BATT_RAW → Q3 → BATT_PROT → J4/JP1), piazzola GND di U2 con collegamento pieno al piano + 2 via termiche, piste batteria 0,3 mm, segno "+" su J2, scarto della prima lettura ADC nel firmware (GPIO6 è un
pin JTAG con pull-up al reset). Note aperte, da valutare sul prototipo:
- D1 B5819W: corrente inversa di alcuni µA a caldo (decine a 60 °C) con la USB staccata, entra nel budget
  di letargo; alternativa MBR0520 / PMEG2010 se il PPK2 mostra più di ~10 µA.
- Nessun fusibile né TVS su VBUS (solo l'USBLC6): accettabile per uso domestico; un PTC 0,5 A e un TVS
  5 V si aggiungono in una revisione successiva se serve.
- IO8: Espressif consiglia 10 k di pull-up esterno (interno attivo al reset): opzionale.
- Soglia "batteria scarica" consigliata 3,4-3,5 V: sotto, l'LDO è in dropout e il 3V3 segue la cella.

## Revisione del layout (2026-11-28)

Misure fatte con pcbnew sul file sbrogliato (agente dedicato), poi verificate e corrette:
- **Pad termico di U1 senza via**: `stitch()` escludeva tutto il rettangolo del modulo. Aggiunte 8 via 0,6/0,3
  nei centri delle sotto-piazzole del pad 49 (via-in-pad come sui DevKit Espressif; una sotto-piazzola e'
  occupata da una pista +3V3 sul lato F). E' il riferimento RF del modulo.
- **Fascia x > 47 mm senza cucitura**: 16 via GND fra il corpo del modulo e il bordo (y ~ 18-22 e 38-44, piu' due
  accanto ai pad d'angolo 50/53) e 8 via nelle isole del piano B.Cu (C6/C7/C8/C9/C10/C12). Script
  `scripts/aggiungi_via_gnd.py` (controlla rame di altre reti, fori, aree di rispetto, bordo).
- **C7 (100 nF di U1)** spostato da 13 mm a 1,9 mm dal pin 3V3 del modulo: (55,8; 38,6) sotto il modulo, pista
  diretta. **C13 (1 µF LED_VDD)** da 8 mm a 3,3 mm dal pin VDD del LED: (31,5; 9,0). Script `scripts/sposta_comp.py`
  (toglie solo il ramo di pista della piazzola, controlla courtyard a L di U1 e rame sotto le piazzole), poi
  `route_one.py` (ora accetta la larghezza come 8o argomento; il 7o puo' essere `-`).
- **Torretta H1 contro J3**: con torretta Ø6 restavano 0,17 mm dal courtyard di J3. `d_torretta` 5,5 nel contenitore.
- **USB-C dentro la parete**: la presa sta sul bordo del PCB, ma la parete e' 6 mm piu' fuori (spazio per
  l'antenna). La feritoia 10x5,6 non lasciava passare il guscio del connettore del cavo: ora 13x7,5 (`usb_l`,
  `usb_h`, `usb_z` -6,6). Da provare con il cavo che si usera'.
- Verificati senza problemi: area di rispetto antenna (nessun rame da x = 59), larghezze piste (alimentazioni 0,3,
  segnali 0,2), decoupling di U3/U4, VBAT_SENSE lontano da reti commutate, I2C, fori, serigrafia, regole JLCPCB.
- Lasciati cosi': USB D+/D- non accoppiati (40 vs 51 mm, 3 via ciascuna): Full-Speed 12 Mb/s, tollerabile;
  BOOT/RESET (SW6/SW7) sotto la batteria: non servono, la USB Serial/JTAG del C6 entra in download da sola
  con esptool; in emergenza si tolgono le 4 viti.
Esito: DRC 0 errori, 0 non connessi, verifica schema/PCB 0/0, CPL 49 righe, contenitore 0 interferenze.
