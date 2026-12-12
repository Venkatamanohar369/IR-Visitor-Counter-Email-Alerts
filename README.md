# IR Obstacle Detection with Email Notification

A bi-directional visitor counter that emails you. Two IR sensors across a doorway tell an
Arduino Uno who is coming in and who is going out. The count shows on a 16x2 LCD, and a
NodeMCU (ESP8266) sends an email for every event over Wi-Fi. It can also log the count to ThingSpeak.

![Hardware setup](docs/images/setup.jpg)

## How it works

```text
2x IR sensors --> Arduino Uno --> 16x2 LCD + 2 LEDs
                      |
                      | serial, 9600 baud, one line per event
                      v
                  NodeMCU ESP8266 --> Wi-Fi --> Gmail email (+ ThingSpeak, optional)
```

- Sensor 1 then sensor 2 = someone **entered**. Sensor 2 then sensor 1 = someone **exited**.
- The Uno sends lines like `PERSON_HAVE_ENTERED COUNT:3` to the NodeMCU.
- The NodeMCU turns each line into an email. Events that come in faster than every 10 s are
  merged into one email so Gmail doesn't flag the account.

![LCD and sensors](docs/images/working1.jpg)
![Email alert](docs/images/working2.jpg)

## What you need

- Arduino Uno
- NodeMCU 1.0 (ESP-12E)
- 2x IR obstacle sensor modules (LM393 type)
- 16x2 LCD (HD44780 compatible) and a 10k pot for contrast
- 2x LEDs (+ resistors), jumper wires, 2 resistors (1k and 2k) for the voltage divider
- 5 V / 12 V supply, a Gmail account with 2-Step Verification (for the App Password)

Wiring is in [docs/wiring.md](docs/wiring.md). **Don't skip the voltage divider** on Uno TX to NodeMCU RX.

## Quick start (with scripts)

You need [arduino-cli](https://arduino.github.io/arduino-cli/latest/installation/) installed.

**Windows (PowerShell)**

```powershell
.\scripts\setup.ps1
# edit src\nodemcu_esp8266\secrets.h
arduino-cli board list                 # shows your COM ports
.\scripts\flash.ps1 uno COM3
.\scripts\flash.ps1 nodemcu COM5
```

**macOS / Linux**

```bash
./scripts/setup.sh
# edit src/nodemcu_esp8266/secrets.h
./scripts/flash.sh uno
./scripts/flash.sh nodemcu
```

`setup` installs the board packages, the `LiquidCrystal` and `EMailSender` libraries, and creates `secrets.h` for you.
`flash check` compiles both sketches without any board connected.

## Quick start (Arduino IDE)

1. Install the Arduino IDE, then in Boards Manager install **Arduino AVR Boards** and **esp8266**
   (add `https://arduino.esp8266.com/stable/package_esp8266com_index.json` under
   File > Preferences > Additional boards manager URLs).
2. Library Manager: install **EMailSender**. (`LiquidCrystal` comes with the IDE, but if the Uno sketch says it can't find it, install it here too.)
3. Copy `src/nodemcu_esp8266/secrets.example.h` to `secrets.h` in the same folder and fill it in.
4. Open `src/arduino_uno/arduino_uno.ino`, board **Arduino Uno**, upload.
5. Open `src/nodemcu_esp8266/nodemcu_esp8266.ino`, board **NodeMCU 1.0 (ESP-12E Module)**, upload.
6. Open the NodeMCU Serial Monitor at 9600 baud. You should see it connect to Wi-Fi.

**Pull the Uno-to-NodeMCU serial wire while uploading to either board**, then plug it back in.

## Getting the Gmail App Password

1. Turn on 2-Step Verification for the sender Gmail account.
2. Google Account > Security > App passwords, create one, copy the 16 characters.
3. Paste it into `SENDER_APP_PASS` in `secrets.h`. Your normal password will not work.

## Settings you might want to change

| Where | What |
| :--- | :--- |
| `arduino_uno.ino`, top | pin numbers, `IR_ACTIVE_STATE`, debounce and timeout times |
| `secrets.h` | Wi-Fi, Gmail, ThingSpeak key, `EMAIL_MIN_INTERVAL_MS` |

## Troubleshooting

| Problem | Try this |
| :--- | :--- |
| Upload fails or times out | Disconnect the TX/RX wire between the boards first |
| Count never changes | Set `IR_ACTIVE_STATE` to `HIGH`; adjust the pot on the sensors until their LED reacts |
| Entry counts as exit | Swap the two sensor pins in the Uno sketch (or swap the sensors) |
| LCD shows blocks or nothing | Turn the contrast pot; check the six LCD data wires |
| NodeMCU never connects | Wi-Fi must be 2.4 GHz; check SSID and password in `secrets.h` |
| `Email: FAILED` | Use an App Password, not the account password; check the recipient address |
| Garbage characters in Serial Monitor | Set the monitor to 9600 baud |
| `secrets.h not found` while compiling | Copy `secrets.example.h` to `secrets.h` (see above) |

## Project layout

```text
src/
  arduino_uno/arduino_uno.ino          Uno: sensors, count, LCD, LEDs
  nodemcu_esp8266/nodemcu_esp8266.ino  NodeMCU: Wi-Fi, email, ThingSpeak
  nodemcu_esp8266/secrets.example.h    copy to secrets.h and fill in
scripts/                               setup + flash helpers (bash and PowerShell)
docs/                                  wiring, notes, report, abstract, photos, demo video link
.github/workflows/build.yml            compiles both sketches on every push
```

More details and the project history are in [docs/hardware-notes.md](docs/hardware-notes.md).
Demo video: see [docs/video/video.txt](docs/video/video.txt).

## Limits

- Only one person can pass at a time; two people walking through together count as one.
- The latest rewrite of both sketches, the scripts and the GitHub Actions file have not been run on
  the real hardware or on every OS yet. If you hit a problem, please open an issue.
- No schematic image yet.

## Author

Venkata Manohar Goplar. Originally built as a diploma project (ECE, MIST Hyderabad, 2024-25).
Released under the MIT license.
