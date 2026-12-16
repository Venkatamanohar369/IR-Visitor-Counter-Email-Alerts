# IR-Visitor-Counter-Email-Alerts

A bi-directional visitor counter that emails you. Two IR sensors across a doorway tell an
Arduino Uno who is coming in and who is going out. The count shows on a 16x2 LCD, and a
NodeMCU (ESP8266) sends an email for every event over Wi-Fi, exposes a local status web
dashboard, and can optionally log counts to ThingSpeak.

![Hardware setup](docs/images/setup.jpg)

## Get & Run

All setup, configuration, sketch building, flashing, device discovery, diagnostics, and tests
run through one cross-platform Python launcher at the repository root (`run.py`, stdlib only —
no extra Python packages required).

**Prerequisites:** Python 3.8+ (already installed on most macOS/Linux systems; on Windows from
[python.org](https://www.python.org/downloads/)), plus
[arduino-cli](https://arduino.github.io/arduino-cli/latest/installation/) (or Arduino IDE) to
compile and flash the boards.

### Method 1: Git / GitHub CLI

```bash
# Option A: git clone
git clone https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts.git
cd IR-Visitor-Counter-Email-Alerts

# Option B: GitHub CLI
gh repo clone Venkatamanohar369/IR-Visitor-Counter-Email-Alerts
cd IR-Visitor-Counter-Email-Alerts
```

Then launch the interactive menu or run a command directly:

```bash
# Windows (PowerShell or cmd)
.\run.bat            # interactive quick-start menu
python run.py build  # or call run.py directly

# macOS / Linux
./run.sh             # interactive quick-start menu
python3 run.py build
```

### Method 2: GitHub ZIP Download

1. On GitHub, click **`<> Code` → `Download ZIP`**.
2. Extract the ZIP folder anywhere on your computer and open the extracted folder.
3. Launch the project:
   - **Windows:** Double-click **`run.bat`** in File Explorer to open the interactive quick-start
     menu, or open a terminal in that folder and run `.\run.bat` (or `python run.py`).
   - **macOS / Linux:** Open a terminal in the extracted folder and run:
     ```bash
     bash run.sh      # works even if ZIP extraction dropped +x permissions
     # or:
     python3 run.py
     ```
     *(Optional: restore execute bits once with `chmod +x run.sh run.py` so `./run.sh` works directly.)*

### Quick-Start CLI Commands

Running `run.bat`, `./run.sh`, or `python run.py` with **no arguments** opens an interactive
quick-start menu. Passing a subcommand runs it directly:

| Command | What it does |
| :--- | :--- |
| `python run.py doctor` | Check Python, `arduino-cli`, cores, libraries, `secrets.h`, and connected boards |
| `python run.py setup` | Install `arduino:avr` & `esp8266:esp8266` cores, `LiquidCrystal` & `EMailSender` libs, and create `secrets.h` |
| `python run.py config` | Interactive wizard to set Wi-Fi, Gmail App Password, and optional ThingSpeak settings (`--show` to inspect) |
| `python run.py build` | Compile both Uno and NodeMCU sketches (`build uno` / `build nodemcu` for one; uses `secrets.example.h` if `secrets.h` is missing) |
| `python run.py flash uno` | Compile and upload the Uno sketch (auto-detects USB port, or pass e.g. `COM3` / `/dev/ttyUSB0`) |
| `python run.py flash nodemcu` | Compile and upload the NodeMCU sketch (auto-detects USB port, or pass e.g. `COM5` / `/dev/ttyUSB0`) |
| `python run.py open` | Find the running NodeMCU web dashboard (`visitor-counter.local` / LAN scan) or ThingSpeak channel and open it in your browser |
| `python run.py test` | Run the automated Python unit test suite |

Typical first-time flow:

```bash
python run.py setup
python run.py config
python run.py build
python run.py flash uno        # unplug Uno TX (D1) wire first
python run.py flash nodemcu    # unplug NodeMCU RX wire first
python run.py open             # opens live NodeMCU status page in your browser
```

## Project Layout

```text
.
├── run.py                  Cross-platform CLI & interactive menu entrypoint (stdlib only)
├── run.bat                 Minimal Windows launcher (double-click or terminal)
├── run.sh                  Minimal macOS / Linux launcher
├── src/
│   ├── arduino_uno/        Uno sketch: IR sensors, visitor count, 16x2 LCD, LEDs
│   └── nodemcu_esp8266/    NodeMCU sketch: Wi-Fi, Gmail alerts, ThingSpeak, status web UI + secrets.example.h
├── scripts/                Helper Python modules powering run.py (arduino, config, device, doctor, cli)
├── tests/                  Automated unit tests (`python run.py test`)
├── docs/                   Wiring guide, hardware notes, report, abstract, photos, demo video link
└── .github/workflows/      CI workflow running unit tests and compiling both sketches
```

## How It Works

```text
2x IR sensors --> Arduino Uno --> 16x2 LCD + 2 LEDs
                      |
                      | serial, 9600 baud, one line per event
                      v
                  NodeMCU ESP8266 --> Wi-Fi --> Gmail email + Local Web UI (+ ThingSpeak, optional)
```

- Sensor 1 then sensor 2 = someone **entered**. Sensor 2 then sensor 1 = someone **exited**.
- The Uno sends lines like `PERSON_HAVE_ENTERED COUNT:3` to the NodeMCU.
- The NodeMCU turns each line into an email, updates its status web page (`/` and `/status.json`
  at `http://visitor-counter.local/`), and optionally uploads the count to ThingSpeak. Events
  that come in faster than every 10 s are merged into one email so Gmail doesn't flag the account.

![LCD and sensors](docs/images/working1.jpg)
![Email alert](docs/images/working2.jpg)

## What You Need

- Arduino Uno
- NodeMCU 1.0 (ESP-12E)
- 2x IR obstacle sensor modules (LM393 type)
- 16x2 LCD (HD44780 compatible) and a 10k pot for contrast
- 2x LEDs (+ resistors), jumper wires, 2 resistors (1k and 2k) for the voltage divider
- 5 V / 12 V supply, a Gmail account with 2-Step Verification (for the App Password)

Wiring is in [docs/wiring.md](docs/wiring.md). **Don't skip the voltage divider** on Uno TX to NodeMCU RX.

## Alternative: Arduino IDE (Manual)

If you prefer using the Arduino IDE GUI instead of `run.py`:

1. Install the Arduino IDE, then in Boards Manager install **Arduino AVR Boards** and **esp8266**
   (add `https://arduino.esp8266.com/stable/package_esp8266com_index.json` under
   File > Preferences > Additional boards manager URLs).
2. Library Manager: install **EMailSender** (and **LiquidCrystal** if missing).
3. Copy `src/nodemcu_esp8266/secrets.example.h` to `secrets.h` in the same folder and fill it in
   (or run `python run.py config`).
4. Open `src/arduino_uno/arduino_uno.ino`, board **Arduino Uno**, upload.
5. Open `src/nodemcu_esp8266/nodemcu_esp8266.ino`, board **NodeMCU 1.0 (ESP-12E Module)**, upload.
6. Open the NodeMCU Serial Monitor at 9600 baud to see its Wi-Fi IP and web dashboard URL.

**Pull the Uno-to-NodeMCU serial wire while uploading to either board**, then plug it back in.

## Getting the Gmail App Password

1. Turn on 2-Step Verification for the sender Gmail account.
2. Google Account > Security > App passwords, create one, copy the 16 characters.
3. Paste it into `SENDER_APP_PASS` via `python run.py config` (or directly in `secrets.h`). Your
   normal account password will not work.

## Settings You Might Want to Change

| Where | What |
| :--- | :--- |
| `src/arduino_uno/arduino_uno.ino`, top | pin numbers, `IR_ACTIVE_STATE`, debounce and timeout times |
| `src/nodemcu_esp8266/secrets.h` (or `python run.py config`) | Wi-Fi, Gmail, ThingSpeak key & channel ID, `EMAIL_MIN_INTERVAL_MS` |

## Troubleshooting

| Problem | Try this |
| :--- | :--- |
| Upload fails or times out | Disconnect the TX/RX wire between the boards first |
| Count never changes | Set `IR_ACTIVE_STATE` to `HIGH`; adjust the pot on the sensors until their LED reacts |
| Entry counts as exit | Swap the two sensor pins in the Uno sketch (or swap the sensors) |
| LCD shows blocks or nothing | Turn the contrast pot; check the six LCD data wires |
| NodeMCU never connects | Wi-Fi must be 2.4 GHz; verify SSID and password with `python run.py config --show` |
| `open` cannot find the device | Ensure your computer and NodeMCU are on the same Wi-Fi, or pass `--host <IP>` from Serial Monitor |
| `Email: FAILED` | Use an App Password, not the account password; check the recipient address |
| Garbage characters in Serial Monitor | Set the monitor to 9600 baud |
| `secrets.h not found` while compiling | Run `python run.py config` or `python run.py setup --secrets-only` |

More details and project history are in [docs/hardware-notes.md](docs/hardware-notes.md).
Demo video: see [docs/video/video.txt](docs/video/video.txt).

## Limits

- Only one person can pass at a time; two people walking through together count as one.
- No schematic image yet.

## Author

Venkata Manohar Goplar. Originally built as a diploma project (ECE, MIST Hyderabad, 2024-25).
Released under the MIT license.
