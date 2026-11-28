---
name: firmware-review
description: Revisione completa del firmware con gli agenti del progetto (Zigbee/sleep, periferiche, risorse/RAII, debug 6.1) lanciati in parallelo, poi correzione dei problemi confermati e build. Usare prima di un rilascio o dopo modifiche estese.
---

# Skill: Firmware Review

1. Lanciare in parallelo, in sola lettura, gli agenti `esp-idf-zigbee-reviewer`, `esp-idf-embedded-reviewer`,
   `esp-idf-raii-debugger` (e `esp-idf-6.1-debugger` se ci sono problemi di build), con il brief:
   file in `main/`, contesto in `../README.md`, `../docs/HARDWARE.md`, pin in `main/Kconfig.projbuild`.
2. Unire i risultati, togliere i duplicati, verificare ogni segnalazione leggendo il codice: tenere solo
   i problemi confermati, ordinati per gravita'.
3. Correggere nel codice (una modifica minima per problema), poi `/esp-idf-6.1-build`.
4. Aggiornare `../README.md` se cambia il comportamento visibile; riepilogare all'utente cosa e' stato
   corretto e cosa e' stato scartato e perche'.
