# Hardware notes and project history

## What was built

The original project was my diploma final-year project (ECE, Mahaveer Institute of Science &
Technology, Hyderabad, 2024-25, guide: Mrs. Amreen Fatima). It ran on a custom single-sided
PCB on an MDF base, see `images/setup.jpg` and `images/working1.jpg`.

| Part | Details |
| :--- | :--- |
| Arduino Uno | counting logic, LCD, LEDs |
| NodeMCU 1.0 (ESP-12E) | Wi-Fi, Gmail, ThingSpeak |
| 2x IR obstacle sensor | LM393 comparator with a sensitivity pot |
| 16x2 LCD | JHD 162A (HD44780 compatible) |
| 2x LEDs | entry / exit indicators |
| Carrier PCB | 12 V jack, linear regulator + heatsink, filter caps, power LED, reset button |

The abstract mentions "ESP8266 or ESP32" and the report mentions a relay, but the finished
build uses an ESP8266 and no relay.

## About the code in this repo

- `src/nodemcu_esp8266/` started from the sketch in the report's appendix. It has since been
  reworked: credentials moved to `secrets.h`, line-based serial reading, a Wi-Fi reconnect check,
  email batching, a ThingSpeak rate limit, and a local HTTP status dashboard (`/` and `/status.json`).
- `src/arduino_uno/` is a rewrite. The original Uno sketch was lost, so this one was written
  from scratch to match what the hardware does and the messages in `images/working2.jpg`.

## Things worth knowing

- The old NodeMCU sketch used `Serial.readString()` with a 1 s delay, so two quick events
  got glued together into one email (visible in `images/working2.jpg`: `...COUNT:3PERSON_HAVE_ENTERED COUNT:4`).
  The messages now end with a newline and are read one at a time.
- ThingSpeak's free plan accepts one update per 15 s, so the sketch only uploads the newest count
  at most every 16 s.
- Gmail may block an account that sends lots of mail in a short time, so emails are spaced at
  least 10 s apart (`EMAIL_MIN_INTERVAL_MS`). Events inside that window are merged into one email.
- Credentials that appeared in the very first version of the project should be treated as leaked.
  Change the Wi-Fi password, revoke the Gmail App Password and regenerate the ThingSpeak key.

## Not done yet

Tracked with other open ideas in [ROADMAP.md](ROADMAP.md):

- A proper circuit diagram (schematic) image.
- Whether the original PCB already had a level shifter on the UART line was never checked.
