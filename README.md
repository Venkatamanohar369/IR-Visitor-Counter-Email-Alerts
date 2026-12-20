<div align="center">

# IR Visitor Counter with Email Alerts

**A bi-directional people & obstacle counter powered by Arduino Uno and NodeMCU (ESP8266) — live 16x2 LCD readout, instant Gmail SMTP alerts, local Wi-Fi status dashboard, and optional ThingSpeak logging.**

[![Build and Test](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/actions/workflows/build.yml/badge.svg)](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Hardware: Arduino Uno + ESP8266](https://img.shields.io/badge/Hardware-Arduino%20Uno%20%2B%20NodeMCU%20ESP8266-00979D?logo=arduino&logoColor=white)](docs/wiring.md)
[![CLI: Python 3.8+](https://img.shields.io/badge/CLI-Python%203.8%2B%20(stdlib)-3776AB?logo=python&logoColor=white)](#get--run)

[![GitHub Stars](https://img.shields.io/github/stars/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts?style=social)](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts?style=social)](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/network/members)
[![GitHub Issues](https://img.shields.io/github/issues/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts)](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/issues)

[**Watch Demo Video**](https://youtube.com/shorts/PW4oKdwcaw4) · [**Quick Start**](#get--run) · [**Wiring Guide**](docs/wiring.md) · [**Roadmap**](docs/ROADMAP.md) · [**Contributing**](CONTRIBUTING.md)

<br>

<img src="docs/images/setup.jpg" alt="Bi-directional IR Visitor Counter hardware build with Arduino Uno, NodeMCU ESP8266, 16x2 LCD, two LM393 IR sensors, and indicator LEDs" width="760">

</div>

<p align="center">
  <a href="#at-a-glance">At a Glance</a> ·
  <a href="#use-cases--applications">Use Cases</a> ·
  <a href="#how-it-works">How It Works</a> ·
  <a href="#demo--gallery">Gallery</a> ·
  <a href="#get--run">Get &amp; Run</a> ·
  <a href="#troubleshooting">Troubleshooting</a> ·
  <a href="#community-roadmap--support">Community</a>
</p>

---

Two infrared (IR) obstacle sensors placed across a doorway detect direction of travel: Sensor 1 followed by Sensor 2 logs an **entry**, and Sensor 2 followed by Sensor 1 logs an **exit**. The **Arduino Uno** handles deterministic debounced counting, a flicker-free **16x2 LCD**, and entry/exit LEDs, while the **NodeMCU (ESP8266)** delivers batched **Gmail SMTP email alerts**, serves a local **mDNS status dashboard** (`http://visitor-counter.local/`), and optionally pushes occupancy counts to **ThingSpeak**.

## At a Glance

Every figure below matches the default configuration in `src/arduino_uno/arduino_uno.ino`, `src/nodemcu_esp8266/nodemcu_esp8266.ino`, and the repository's CI workflow.

| Feature | Implementation | Key Detail |
| :--- | :--- | :--- |
| **Bi-directional IR Sensing** | 2x LM393 IR obstacle modules on `D2` & `D3` | 50 ms software debounce · 3,000 ms sequence timeout |
| **Local Display & Feedback** | 16x2 HD44780 LCD + Entry/Exit LEDs (`D4`/`D5`) | Padded 16-char line writes (no `lcd.clear()` flicker) · 500 ms LED pulse |
| **Serial Protocol** | Uno → NodeMCU UART at **9600 baud** | Newline-delimited events: `PERSON_HAVE_ENTERED COUNT:N` / `PERSON_HAVE_EXITED COUNT:N` |
| **Level Shifting** | 1kΩ / 2kΩ resistive voltage divider | Safely steps Uno 5 V TX down to 3.3 V NodeMCU RX |
| **Email Notifications** | Gmail SMTP via `EMailSender` (App Password) | 10 s default batching (`EMAIL_MIN_INTERVAL_MS`) folds bursts into one email |
| **Local Web Dashboard** | ESP8266 `ESP8266WebServer` + mDNS | `http://visitor-counter.local/` auto-refreshing UI + JSON API at `/status.json` |
| **Cloud Telemetry** | ThingSpeak HTTP API (optional) | Rate-limited to 16 s intervals (respects free tier's 15 s limit) |
| **Developer Tooling** | Unified stdlib-only Python 3.8+ CLI (`run.py`) | Zero extra pip packages · 25 automated unit tests + sketch compilation in CI |
| **License** | MIT License | Free for academic, personal, and commercial reuse |

## Use Cases & Applications

Built for makers, students, and small venues looking for a low-cost, open-source **Arduino people counter**, **ESP8266 IoT occupancy monitor**, or **IR obstacle detection email alert system**:

- **Retail Store & Shop Footfall Counting** — Track customer entries, exits, and live occupancy without expensive cameras or cloud subscriptions.
- **Libraries, Classrooms & Study Rooms** — Display real-time headcount on a doorway 16x2 LCD and log trends to ThingSpeak.
- **Offices, Labs & Maker Spaces** — Monitor room utilization and receive email notifications when people enter or leave.
- **After-Hours Doorway & Obstacle Alerts** — Repurpose as a lightweight infrared tripwire with instant Gmail notifications over 2.4 GHz Wi-Fi.
- **Small Warehouses & Storage Rooms** — Keep a simple entry/exit audit trail via email without installing a full access-control system.
- **ECE / IoT Diploma & Engineering Projects** — Complete reference build featuring dual-microcontroller UART comms, 5 V-to-3.3 V voltage division, state-machine debouncing, SMTP alerts, mDNS web UI, and CI-tested tooling.

## How It Works

```text
2x LM393 IR Sensors --> Arduino Uno (debounce + FSM) --> 16x2 LCD + Entry/Exit LEDs
                             |
                             | UART 9600 baud (newline-delimited) via 1k/2k divider
                             v
                       NodeMCU ESP8266 (Wi-Fi)
                         ├──> Gmail SMTP alerts (batched every 10 s)
                         ├──> Local Web Dashboard (/ & /status.json via mDNS)
                         └──> ThingSpeak cloud chart (optional, every 16 s)
```

1. **Sensor 1 → Sensor 2** registers an **entry** (`visitorCount++`), pulses the entry LED, updates the LCD, and transmits `PERSON_HAVE_ENTERED COUNT:<n>`.
2. **Sensor 2 → Sensor 1** registers an **exit** (clamped at `0`), pulses the exit LED, updates the LCD, and transmits `PERSON_HAVE_EXITED COUNT:<n>`.
3. If both sensors trigger simultaneously or the second sensor does not trip within 3 s, the state machine waits for both beams to clear so half-passes and hand waves do not miscount.
4. The **NodeMCU** parses one complete line at a time, automatically reconnects to Wi-Fi when dropped, serves live JSON state at `/status.json`, merges rapid events into a single Gmail alert, and skips email or ThingSpeak cleanly when credentials are left blank.

## Demo & Gallery

> **Video Demo:** Watch the hardware running on YouTube Shorts — [IR Based Obstacle Detection with Automated Email Notification](https://youtube.com/shorts/PW4oKdwcaw4) (also saved in [docs/video/video.txt](docs/video/video.txt)).

| Powered Hardware & LCD Readout | Email Notification Received |
| :---: | :---: |
| ![Powered IR visitor counter showing Bi-Directional Visitor Counter on the 16x2 LCD](docs/images/working1.jpg) | ![Gmail alert screenshot showing visitor entry count notifications on a phone](docs/images/working2.jpg) |
| *Custom carrier PCB on MDF base displaying startup message on the 16x2 LCD.* | *Original prototype alert screenshot — the current firmware uses newline-delimited messages and merges rapid events cleanly.* |

## Get & Run

All setup, configuration, sketch building, flashing, device discovery, diagnostics, and tests run through one cross-platform Python launcher at the repository root (`run.py`, stdlib only — no extra Python packages required).

**Prerequisites:**
- **Python 3.8+** (preinstalled on most macOS/Linux systems; on Windows from [python.org](https://www.python.org/downloads/))
- **[arduino-cli](https://arduino.github.io/arduino-cli/latest/installation/)** (or [Arduino IDE](#alternative-arduino-ide-manual)) to compile and flash the boards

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
   - **Windows:** Double-click **`run.bat`** in File Explorer to open the interactive quick-start menu, or open a terminal in that folder and run `.\run.bat` (or `python run.py`).
   - **macOS / Linux:** Open a terminal in the extracted folder and run:
     ```bash
     bash run.sh      # works even if ZIP extraction dropped +x permissions
     # or:
     python3 run.py
     ```
     *(Optional: restore execute bits once with `chmod +x run.sh run.py` so `./run.sh` works directly.)*

### Quick-Start CLI Commands

Running `run.bat`, `./run.sh`, or `python run.py` with **no arguments** opens an interactive quick-start menu. Passing a subcommand runs it directly:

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
│   ├── arduino_uno/        Uno sketch: IR sensors, debounced FSM, 16x2 LCD, LEDs
│   └── nodemcu_esp8266/    NodeMCU sketch: Wi-Fi, Gmail alerts, ThingSpeak, status web UI + secrets.example.h
├── scripts/                Helper Python modules powering run.py (arduino, config, device, doctor, cli)
├── tests/                  Automated unit tests (`python run.py test`)
├── docs/                   Wiring guide, hardware notes, roadmap, report, abstract, photos, video link
└── .github/                CI workflow, issue templates, and PR checklist
```

## Bill of Materials

- **Arduino Uno** (ATmega328P)
- **NodeMCU 1.0 (ESP-12E / ESP8266)**
- **2x IR obstacle sensor modules** (LM393 comparator type with sensitivity pot)
- **16x2 LCD** (HD44780 compatible, e.g., JHD 162A) + **10kΩ potentiometer** for contrast
- **2x LEDs** (+ current-limiting resistors if not built in)
- **1kΩ and 2kΩ resistors** for the 5 V → 3.3 V UART voltage divider *(required — do not skip)*
- Jumper wires and 5 V USB power or regulated 12 V → 5 V supply
- A **Gmail account with 2-Step Verification** enabled (for the 16-character App Password)

Full pinout table, voltage-divider diagram, and power notes are in **[docs/wiring.md](docs/wiring.md)**.

## Alternative: Arduino IDE (Manual)

If you prefer the Arduino IDE GUI instead of `run.py`:

1. Install the Arduino IDE, then in **Boards Manager** install **Arduino AVR Boards** and **esp8266** (add `https://arduino.esp8266.com/stable/package_esp8266com_index.json` under *File → Preferences → Additional boards manager URLs*).
2. In **Library Manager**, install **EMailSender** (and **LiquidCrystal** if missing).
3. Copy `src/nodemcu_esp8266/secrets.example.h` to `secrets.h` in the same folder and fill it in (or run `python run.py config`).
4. Open `src/arduino_uno/arduino_uno.ino`, select **Arduino Uno**, and upload.
5. Open `src/nodemcu_esp8266/nodemcu_esp8266.ino`, select **NodeMCU 1.0 (ESP-12E Module)**, and upload.
6. Open the NodeMCU Serial Monitor at **9600 baud** to view its Wi-Fi IP and web dashboard URL.

> **Tip:** Disconnect the Uno TX → NodeMCU RX wire while uploading to either board (both use those pins for USB flashing), then reconnect it afterward.

## Getting a Gmail App Password

1. Turn on **2-Step Verification** for your sender Gmail account.
2. Go to **Google Account → Security → App passwords**, generate a password, and copy the 16 characters.
3. Paste it into `SENDER_APP_PASS` via `python run.py config` (or directly in `secrets.h`). Your regular Google account password will not work.

Never commit `secrets.h` — it is listed in `.gitignore` and covered by [SECURITY.md](SECURITY.md).

## Configuration Reference

| File | Settings you can tune |
| :--- | :--- |
| `src/arduino_uno/arduino_uno.ino` | Pin assignments, `IR_ACTIVE_STATE` (`LOW`/`HIGH`), `DEBOUNCE_MS`, `SEQUENCE_TIMEOUT_MS`, `LED_PULSE_MS` |
| `src/nodemcu_esp8266/secrets.h` *(via `python run.py config`)* | 2.4 GHz Wi-Fi credentials, Gmail App Password, recipient email, optional ThingSpeak API key & channel ID, `EMAIL_MIN_INTERVAL_MS` |

## Troubleshooting

| Problem | Try this |
| :--- | :--- |
| Upload fails or times out | Disconnect the TX/RX wire between the Uno and NodeMCU before flashing |
| Count never changes | Flip `IR_ACTIVE_STATE` to `HIGH`; tune each sensor's potentiometer until its onboard LED triggers reliably |
| Entry counts as exit | Swap `IR_SENSOR_1_PIN` and `IR_SENSOR_2_PIN` in the Uno sketch (or swap the two sensors physically) |
| LCD shows solid blocks or nothing | Adjust the 10kΩ contrast pot; re-check RS, EN, and D4–D7 wiring |
| NodeMCU never connects | ESP8266 supports **2.4 GHz Wi-Fi only**; inspect SSID/password with `python run.py config --show` |
| `open` cannot find the device | Make sure both PC and NodeMCU share the same Wi-Fi, or pass `--host <IP>` from Serial Monitor |
| `Email: FAILED` | Use a Gmail App Password (not account password) and verify the recipient email address |
| Garbage characters in Serial Monitor | Set baud rate to **9600** |
| `secrets.h not found` while compiling | Run `python run.py config` or `python run.py setup --secrets-only` |

Additional project background and lessons learned are documented in [docs/hardware-notes.md](docs/hardware-notes.md).

## Current Scope & Known Limitations

- **Single-file passages:** Two people walking side-by-side through the doorway at the exact same moment are counted as one event.
- **No EEPROM persistence:** The visitor count resets to `0` after a power cycle.
- **Schematic pending:** Pin tables and ASCII voltage-divider wiring are complete in [docs/wiring.md](docs/wiring.md); a KiCad/Fritzing schematic image is tracked as an open contributor task in [docs/ROADMAP.md](docs/ROADMAP.md).

## Community, Roadmap & Support

If this project helped you build your own IoT counter or learn Arduino + ESP8266 communication, consider giving it a **star** or **fork** so more makers can find it!

- **Found a bug or need wiring help?** Open an issue using the [issue templates](https://github.com/Venkatamanohar369/IR-Visitor-Counter-Email-Alerts/issues/new/choose).
- **Want to contribute?** Check out [docs/ROADMAP.md](docs/ROADMAP.md) for beginner-to-advanced ideas (KiCad schematic, MQTT/Home Assistant support, persistent storage, host C++ tests, enclosure STLs) and read [CONTRIBUTING.md](CONTRIBUTING.md).
- **Community standards & security:** Review our [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md).

## Author & License

Created by **Venkata Manohar Goplar** (originally developed as an ECE diploma final-year project at Mahaveer Institute of Science & Technology, Hyderabad, 2024–25).

Released under the [MIT License](LICENSE).
