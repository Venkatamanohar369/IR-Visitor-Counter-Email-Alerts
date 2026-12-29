# Wiring

Pin numbers here match the defaults at the top of `src/arduino_uno/arduino_uno.ino`.
If you wire things differently, change the constants there, nothing else needs touching.

## Arduino Uno

| Part | Uno pin |
| :--- | :--- |
| LCD RS / EN | D13 / D12 |
| LCD D4 / D5 / D6 / D7 | D11 / D10 / D9 / D8 |
| IR sensor 1 OUT (entry side) | D2 |
| IR sensor 2 OUT (exit side) | D3 |
| Entry LED | D4 |
| Exit LED | D5 |
| TX (D1) | NodeMCU RX, through the divider below |
| GND | NodeMCU GND (must be shared) |

IR sensors: VCC to 5V, GND to GND. LCD: VSS/RW/K to GND, VDD/A to 5V (A through ~220 ohm if
your module has no resistor), V0 to the middle pin of a 10k pot for contrast.

Sensor order matters. Sensor 1 is the one a person reaches first when walking **in**.
If your Entry/Exit are swapped, swap the two sensor pin constants in the sketch.

## Uno TX to NodeMCU RX (5 V to 3.3 V)

The Uno talks at 5 V, the ESP8266 pins only tolerate 3.3 V. Put a divider on that one wire (`1 kΩ` series + `2 kΩ` to `GND`; two `1 kΩ` in series works as `2 kΩ`):

![Uno TX to NodeMCU RX 5V-to-3.33V Voltage Divider](diagrams/uart-voltage-divider.svg)

The NodeMCU's own TX does not need to go back to the Uno.

## Power

The carrier PCB takes 12 V on the barrel jack and a linear regulator drops it to 5 V.
A 7805 gets hot with Wi-Fi and LEDs running, which is why it has a heatsink. If you build
this on a breadboard, powering the Uno from USB and the NodeMCU from its own USB is fine,
just join the grounds.

## Uploading with the boards wired together

D0/D1 on the Uno and RX/TX on the NodeMCU are also the USB lines. If the two boards are
connected while you upload, the upload usually fails with a timeout. Pull the TX/RX wire
first, upload, then plug it back in.
