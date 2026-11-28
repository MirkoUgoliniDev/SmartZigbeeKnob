// Zigbee2MQTT - convertitore esterno per Smart Zigbee Knob (ESP32-C6)
// Copiare in <z2m-data>/external_converters/ e riavviare Zigbee2MQTT.
//
// Azioni pubblicate su zigbee2mqtt/<nome>/action :
//   toggle                         clic manopola
//   brightness_step_up / _down     rotazione
//   brightness_move_to_level       doppio clic (max) / pressione lunga (luce notte)
//   color_temperature_step_up/down rotazione tenendo premuta la manopola
//   recall_1 ... recall_4          triplo clic: preset successivo 1-4
//   store_1 ... store_4            manopola tenuta premuta 3 s e rilasciata: salva nel preset corrente
import * as m from "zigbee-herdsman-converters/lib/modernExtend";

export default {
    zigbeeModel: ["SmartZigbeeKnob"],
    model: "SmartZigbeeKnob",
    vendor: "DIY",
    description: "Manopola Zigbee a batteria con 4 preset (ESP32-C6)",
    extend: [
        m.battery({percentage: true, voltage: true, voltageReporting: true}),
        m.identify({isSleepy: true}),
        m.commandsOnOff({commands: ["toggle"]}),
        m.commandsLevelCtrl({commands: ["brightness_step_up", "brightness_step_down", "brightness_move_to_level"]}),
        m.commandsColorCtrl({commands: ["color_temperature_step_up", "color_temperature_step_down"]}),
        m.commandsScenes({commands: ["recall", "store"]}),
    ],
};
