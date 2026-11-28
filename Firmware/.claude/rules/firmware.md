# Regole firmware

- ESP-IDF **v6.1** (`C:\esp\v6.1\esp-idf`, profilo `Microsoft.v6.1.PowerShell_profile.ps1`); non cambiare
  versione senza chiederlo. Zigbee **1.6.9** (`~1.6.9` in `main/idf_component.yml`): la serie 2.x ha API diverse.
- I pin sono definiti **solo** in `main/Kconfig.projbuild` e devono coincidere con lo schema KiCad e con
  `../docs/HARDWARE.md`. Se cambia un pin, cambiano tutti e tre nello stesso commit.
- Ogni chiamata allo stack Zigbee dall'app task sta fra `esp_zb_lock_acquire` e `esp_zb_lock_release`,
  anche nei percorsi di errore.
- Prima del letargo: LED spento via P-MOS (LED_PWR alto e mantenuto), led_strip distrutta, GPIO isolati;
  risveglio ext1 su GPIO 0-7 con maschere di livello per pin (ESP32-C6).
- Niente `ESP_ERROR_CHECK` su errori recuperabili (I2C del LIS3DH, ADC): loggare e degradare.
- Dopo ogni modifica: `idf.py build` deve chiudere con "Project build complete" e il README (gesti,
  colori LED, tempi) deve descrivere il comportamento reale.
