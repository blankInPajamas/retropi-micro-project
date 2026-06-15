# Retropi 🎮

A Raspberry Pi 5 and Arduino UNO SMD-based handheld gaming console that emulates classic Game Boy Advance (GBA) titles with enhanced interactive features including tilt controls, haptic feedback, ambient light auto-pause, and an on-device AI game assistant.

---

## Features

- **8-Button Binary Input** — 8 physical buttons wired to Arduino digital pins D2, D10, D4–D9, read as a single binary byte and forwarded to the Pi as keyboard inputs
- **Tilt-to-Steer** — MPU6050 accelerometer detects left/right tilt on the X-axis and maps it to directional game inputs, enabling motion-based steering
- **Haptic Feedback** — A coin vibration motor driven by an NPN transistor circuit triggers on hard turns detected by the MPU6050
- **Ambient Light Auto-Pause** — A 4-pin LDR sensor monitors room brightness; the game auto-pauses when darkness is detected (e.g. device placed face-down) and resumes when light returns
- **On-Device AI Assistant** — Press F12 during gameplay to open an AI chat overlay powered by Qwen2.5 0.5B running locally via `llama.cpp`. Ask game-related questions without leaving the game or needing internet
- **5-inch HDMI LCD Output** — Game output rendered on a 5-inch resistive LCD at 800×480 resolution via HDMI

---

## Repository Structure

```
retropi/
├── scripts/
│   └── arduino-bridge.py       # Python bridge running on Pi 5
└── code/
    └── arduino-sketch.ino      # Arduino UNO SMD firmware
```

---

## Hardware

| Component | Model / Specification |
|---|---|
| Single-Board Computer | Raspberry Pi 5 |
| Microcontroller | Arduino UNO SMD (ATmega328P) |
| Display | 5-inch Resistive LCD (HDMI, 800×480) |
| IMU / Motion Sensor | MPU6050 (I2C, 6-DOF) |
| Ambient Light Sensor | 4-pin LDR Module |
| Vibration Motor | Coin-type DC Vibration Motor |
| Transistor | NPN BJT (BC547 / 2N2222) |
| Resistor | 1kΩ (base resistor) |
| Diode | Flyback Diode (1N4007) |
| Prototyping | Breadboard, jumper wires |
| Power | 5V USB-C (Pi 5), 5V USB (Arduino) |

---

## Wiring

### Arduino UNO SMD

| Component | Signal | Arduino Pin |
|---|---|---|
| Button 1 | Up | D2 |
| Button 2 | Down | D10 |
| Button 3 | Left | D4 |
| Button 4 | Right | D5 |
| Button 5 | A | D6 |
| Button 6 | B | D7 |
| Button 7 | Start | D8 |
| Button 8 | Select | D9 |
| LDR Module | Analog Out | A0 |
| MPU6050 | SDA | A4 |
| MPU6050 | SCL | A5 |
| Vibration Motor | Signal | D11 |

### Vibration Motor Circuit

```
5V ────────────┬──── Motor (+)
               │
           [Diode]  ← cathode (band) facing UP
               │
          Motor (-)
               │
          Collector
               │
D11 ── 1kΩ ── Base
               │
          Emitter
               │
          GND
```

### Raspberry Pi 5 — LCD Display

| Setting | Value |
|---|---|
| Resolution | 800×480 |
| Port | HDMI-2 (port closest to USB-C) |

Add the following to `/boot/firmware/config.txt`:

```
hdmi_force_hotplug:1=1
hdmi_group:1=2
hdmi_mode:1=87
hdmi_cvt:1=800 480 60 6 0 0 0
hdmi_drive:1=2
```

---

## Software Setup

### Raspberry Pi 5

**1. Install dependencies:**

```bash
sudo apt install python3-pip python3-serial x11-utils -y
pip3 install pyserial evdev --break-system-packages
sudo modprobe uinput
echo 'uinput' | sudo tee -a /etc/modules
```

**2. Install RetroArch / RetroPie** and configure player 1 keyboard bindings in `~/.config/retroarch/retroarch.cfg`:

```
input_player1_a = "z"
input_player1_b = "x"
input_player1_start = "enter"
input_player1_select = "rshift"
input_player1_up = "up"
input_player1_down = "down"
input_player1_left = "left"
input_player1_right = "right"
```

**3. Install llama.cpp and Qwen2.5 0.5B for the AI assistant:**

```bash
sudo apt install cmake build-essential -y
git clone https://github.com/ggerganov/llama.cpp
cd llama.cpp && cmake -B build && cmake --build build -j4
# Download Qwen2.5 0.5B Q4_K_M GGUF model and place in llama.cpp/models/
```

**4. Run the bridge script:**

```bash
python3 scripts/arduino-bridge.py
```

**5. Auto-start on boot** — add to `/etc/rc.local` before `exit 0`:

```bash
python3 /home/piconsole/scripts/arduino-bridge.py &
```

### Arduino UNO SMD

**1. Install Arduino IDE 2.x**

**2. Install required libraries** via Library Manager:
- `MPU6050` by Electronic Cats
- `Wire` (built-in)

**3. Select board:** `Tools → Board → Arduino AVR Boards → Arduino Uno`

**4. Upload** `code/arduino-sketch.ino`

---

## How It Works

### Control Flow

```
Physical Input (buttons / tilt)
        ↓
  Arduino UNO SMD
  ├── Reads 8 buttons as binary byte
  ├── Reads MPU6050 X-axis (ax)
  ├── Reads LDR ambient light value
  └── Triggers vibration motor on hard turn (|ax| > 8000)
        ↓
  Serial USB (9600 baud) → format: btnState,ax,ldrValue
        ↓
  Raspberry Pi 5 (arduino-bridge.py)
  ├── Maps button bits → keyboard keys (1–8)
  ├── Maps tilt → KEY_5 (left) / KEY_6 (right)
  ├── Auto-pauses game (KEY_K) when LDR > 750
  └── Auto-resumes game (KEY_P) when light returns
        ↓
     RetroArch (GBA Emulator)
```

### AI Assistant Flow

```
F12 keypress detected by evdev
        ↓
Emulator suspended (SIGSTOP)
        ↓
tkinter overlay opens
        ↓
User types game question
        ↓
Query sent to llama.cpp (Qwen2.5 0.5B)
        ↓
Response displayed in overlay
        ↓
Overlay closed → Emulator resumed (SIGCONT)
```

---

## Thresholds (Tunable)

| Parameter | Value | Location |
|---|---|---|
| Tilt left threshold | ax < -6000 | `arduino-bridge.py` |
| Tilt right threshold | ax > 6000 | `arduino-bridge.py` |
| Hard turn vibration | \|ax\| > 8000 | `arduino-sketch.ino` |
| Vibration dead zone | \|ax\| < 4000 | `arduino-sketch.ino` |
| LDR dark threshold | ldrValue > 750 | `arduino-bridge.py` |

---

## Games Tested

| # | Game | Notes |
|---|---|---|
| 1 | NFS Most Wanted Black Edition | Tilt steering works well |
| 2 | Pokémon Emerald | AI assistant useful for gym strategies |
| 3 | Harry Potter and the Sorcerer's Stone | Auto-pause tested |

---

## Known Limitations

- The resistive LCD has lower brightness than IPS panels — outdoor visibility is reduced
- The breadboard handle is mechanically fragile and not ergonomically optimised
- The LDR can trigger false pauses from shadows or sudden lighting changes
- Qwen2.5 0.5B may hallucinate on obscure GBA game mechanics
- Arduino serial communication introduces minor input latency (~20ms loop interval)

---

## Future Work

- Custom PCB enclosure to replace the breadboard
- Rechargeable LiPo battery circuit
- Upgrade AI model to a larger parameter count as Pi hardware improves
- Extend emulation to NES, SNES, and PS1 platforms
- Improve LDR threshold logic with hysteresis to reduce false pauses
