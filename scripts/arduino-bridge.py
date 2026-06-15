import serial
import time
from evdev import UInput, ecodes as e

# ── Virtual keyboard setup ─────────────────────────────────────
capabilities = {
    e.EV_KEY: [
        e.KEY_1,
        e.KEY_2,
        e.KEY_3,
        e.KEY_4,
        e.KEY_5,
        e.KEY_6,
        e.KEY_7,
        e.KEY_8,
        e.KEY_K,
        e.KEY_P,
    ],
    e.EV_SYN: [],
}

ui = UInput(
    capabilities,
    name="GBA-Controller",
    version=0x3,
    bustype=0x11,
    vendor=0x045e,
    product=0x028e,
    phys="pi/input0"
)

# ── Serial port ────────────────────────────────────────────────
ARDUINO_PORT = "/dev/ttyUSB0"
BAUD         = 9600

arduino = serial.Serial(ARDUINO_PORT, BAUD, timeout=0.1)

# ── Thresholds ─────────────────────────────────────────────────
TILT_LEFT_THRESHOLD  = -6000
TILT_RIGHT_THRESHOLD =  6000
LDR_DARK_THRESHOLD   =  750

# ── Button bit mapping ─────────────────────────────────────────
BTN_MAP = {
    0: e.KEY_1,
    1: e.KEY_2,
    2: e.KEY_3,
    3: e.KEY_4,
    4: e.KEY_5,
    5: e.KEY_6,
    6: e.KEY_7,
    7: e.KEY_8,
}

prev_btn_state  = 0
prev_tilt_left  = False
prev_tilt_right = False
is_paused       = False

print("Arduino bridge running on", ARDUINO_PORT)

def press(key):
    ui.write(e.EV_KEY, key, 1)

def release(key):
    ui.write(e.EV_KEY, key, 0)

def sync():
    ui.syn()

def tap(key):
    press(key)
    sync()
    time.sleep(0.05)
    release(key)
    sync()

while True:
    try:
        line = arduino.readline().decode("utf-8").strip()
        if not line:
            continue

        parts = line.split(",")
        if len(parts) != 3:
            continue

        btn_state = int(parts[0])
        ax        = int(parts[1])
        ldr_value = int(parts[2])

        # ── Button presses/releases ────────────────────────────
        for bit, key in BTN_MAP.items():
            curr = bool(btn_state & (1 << bit))
            prev = bool(prev_btn_state & (1 << bit))
            if curr and not prev:
                press(key)
            elif not curr and prev:
                release(key)

        # ── Tilt steering left/right ───────────────────────────
        tilt_left  = ax < TILT_LEFT_THRESHOLD
        tilt_right = ax > TILT_RIGHT_THRESHOLD

        if tilt_left and not prev_tilt_left:
            press(e.KEY_5)
        elif not tilt_left and prev_tilt_left:
            release(e.KEY_5)

        if tilt_right and not prev_tilt_right:
            press(e.KEY_6)
        elif not tilt_right and prev_tilt_right:
            release(e.KEY_6)

        sync()

        # ── LDR auto-pause ─────────────────────────────────────
        dark = ldr_value > LDR_DARK_THRESHOLD

        if dark and not is_paused:
            tap(e.KEY_K)
            is_paused = True
            print("Auto-paused — darkness detected")

        elif not dark and is_paused:
            tap(e.KEY_P)
            is_paused = False
            print("Auto-resumed — light detected")

        prev_btn_state  = btn_state
        prev_tilt_left  = tilt_left
        prev_tilt_right = tilt_right

    except Exception as ex:
        print("Error:", ex)
        time.sleep(0.1)