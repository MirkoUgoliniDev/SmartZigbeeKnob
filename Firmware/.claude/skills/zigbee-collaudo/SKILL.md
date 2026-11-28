---
name: zigbee-collaudo
description: Procedura di collaudo Zigbee del knob sul prototipo: flash, pairing con Zigbee2MQTT o ZHA, installazione del convertitore esterno, binding alle luci, prova dei gesti, batteria, light sleep e letargo, lettura dei log. Usare al primo avvio di una scheda e dopo ogni modifica a zb_knob.c o al convertitore.
---

# Skill: Collaudo Zigbee

## 1. Flash e log
```powershell
. C:\Espressif\tools\Microsoft.v6.1.PowerShell_profile.ps1
cd C:\Lavori\ESP-IDF\SmartZigbeeKnob\Firmware
idf.py -p COMx erase-flash flash monitor
```
`erase-flash` cancella anche la rete salvata: il dispositivo parte in pairing. Con la USB collegata non va in
light sleep, quindi i log sono stabili; per i log durante il letargo usare J3 (UART0, 3,3 V).

## 2. Convertitore Zigbee2MQTT
Copiare `zigbee2mqtt/smart_zigbee_knob.mjs` in `<dati z2m>/external_converters/` e riavviare Z2M.
In ZHA il dispositivo è riconosciuto come Color Dimmer Switch generico: le azioni arrivano come eventi
`zha_event` (cluster command).

## 3. Pairing
In Z2M "Permit join" (o in HA "Aggiungi dispositivo"). LED blu che respira = ricerca; 3 lampeggi verdi =
in rete. Se non entra entro 3 minuti il firmware va in letargo: premere la manopola per riprovare.
Reset: manopola 10 s (LED bianco 1 s) o BOOT 5 s.

## 4. Binding
Z2M → dispositivo → Bind: endpoint 1 → coordinatore (per vedere le azioni in `action`) e → luce o gruppo
per i cluster OnOff, LevelCtrl, ColorCtrl, Scenes. Le scene dei preset usano il gruppo
`CONFIG_KNOB_SCENE_GROUP_ID` (0 = scene del singolo dispositivo bindato).

## 5. Prove (spuntare)
- [ ] rotazione: `brightness_step_up/down`, nessun comando più fitto di 80 ms, accelerazione girando veloce
- [ ] rotazione con manopola premuta: `color_temperature_step_up/down`, nessun clic al rilascio
- [ ] clic / doppio / lungo / triplo / 3 s+rilascio: un solo evento per gesto, nel log `knob: ENC ...`
- [ ] clic BOOT: in Z2M aggiornano `battery` e `voltage`
- [ ] dopo 1,5 s fermo: light sleep (consumo medio 0,15-0,3 mA al PPK2), primo comando dopo la pausa senza ritardo
- [ ] dopo 10 min fermo: letargo (< 10 µA); risveglio con push (comando eseguito entro ~1 s), movimento, USB
- [ ] spegnere il router parent: il log mostra `parent non raggiungibile`, poi `rejoin completato`
- [ ] USB collegata: LED arancio che respira, poi verde fisso a fine carica; staccata: nessun LED

## 6. Se qualcosa non va
Usare l'agente `zigbee-integration-expert` con i log: segnali BDB/ZDO, "coda eventi piena",
"evento troppo vecchio", "non in rete". Regole in `.claude/rules/zigbee.md`.
