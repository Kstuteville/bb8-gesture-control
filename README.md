# Vision-Based Gesture and Emotion Control for an Interactive Star Wars Droid

Real-time human–droid interaction prototype using MediaPipe computer vision, MQTT messaging, and a modular robot adapter layer to control a Droid Depot R2-D2.

> **Background:** This project started targeting a Sphero BB-8, but I wanted to make it modular. The robot layer was redesigned as a pluggable adapter system so the CV + MQTT + decision pipeline runs independently of any specific hardware — and so the droid can be swapped without touching the vision or decision code.

---

## System Architecture

```
[Webcam]
   ↓
[Vision Component]
   ├── MediaPipe Hands  → gesture detection  → MQTT: gesture/state
   └── MediaPipe Face Mesh → expression detection → MQTT: face/expression
   ↓
[MQTT Broker] (Mosquitto)
   ├→ [Decision Component] — state machine: gesture + expression → command
   └→ [Visualizer Component] — Rerun real-time logging
   ↓
[Robot Component] — adapter pattern
   ├── simulation         (default — no hardware needed)
   ├── manual_remote_demo (human operator mirrors commands on remote)
   ├── esp32_bridge       (relay to ESP32 → Droid Depot BLE)
   └── droid_depot_python (direct BLE — placeholder, not yet implemented)
   ↓
[Droid Depot R2-D2]
```

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Webcam

### 1. Clone and set up environment

```bash
cd droid-gesture-control
python3.11 -m venv venv
source venv/bin/activate
pip install paho-mqtt rerun-sdk
```

### 2. Start Docker services (broker, decision, visualizer)

```bash
docker-compose up
```

### 3. Run local components (separate terminals)

```bash
# Terminal 1 — Vision (webcam required, runs on Mac)
source venv/bin/activate
pip install -r vision/requirements.txt
python vision/vision.py

# Terminal 2 — Robot adapter (simulation mode by default)
source venv/bin/activate
pip install -r robot/requirements.txt
ROBOT_BACKEND=simulation python robot/robot.py
```

The system now runs fully in simulation — no droid hardware needed.

---

## Robot Backends

Select the backend via the `ROBOT_BACKEND` environment variable:

| Backend | Variable | Status | Description |
|---|---|---|---|
| **simulation** | `simulation` | Ready | Logs what R2-D2 would do. Default. |
| **manual_remote_demo** | `manual_remote_demo` | Ready | Prints remote prompts for a human operator |
| **esp32_bridge** | `esp32_bridge` | Ready (needs ESP32) | Relays commands to an ESP32 over MQTT |
| **droid_depot_python** | `droid_depot_python` | Placeholder | Direct BLE — no open-source library yet |

```bash
# Examples
ROBOT_BACKEND=simulation          python robot/robot.py
ROBOT_BACKEND=manual_remote_demo  python robot/robot.py
ROBOT_BACKEND=esp32_bridge        python robot/robot.py
```

### Adding a new backend

1. Create `robot/adapters/your_backend.py` — subclass `DroidAdapter`
2. Implement: `connect`, `disconnect`, `execute_command`, `move_forward`, `turn_left`, `turn_right`, `stop`, `spin`, `play_reaction`
3. Register it in `robot/robot.py` `BACKENDS` dict

---

## Gesture Mapping

### Hand Gestures → Movement

| Gesture | Detected As | R2-D2 Action |
|---|---|---|
| Open palm, upright | `forward` | `move_forward` |
| Open hand tilted left | `left` | `turn_left` |
| Open hand tilted right | `right` | `turn_right` |
| Fist | `stop` | `stop` |
| Two hands raised | `spin` | `spin` |
| No hand detected | `idle` | `idle` |

### Facial Expressions → Reactions

| Expression | R2-D2 Reaction |
|---|---|
| Smile | `happy` — cheerful beep / lights |
| Mouth open / surprised | `startled` — overrides all movement |
| Frown | `sad` — descending tone |
| Neutral | no reaction |

### Combined Behaviors

| Gesture + Expression | Command | Source |
|---|---|---|
| Forward + smile | `move_forward` | `combined` |
| Spin + smile | `spin` | `combined` |
| Any + surprised | `startled` | `expression` |
| Idle + smile | `happy` | `expression` |
| Idle + frown | `sad` | `expression` |

---

## MQTT Topics

| Topic | Publisher | Subscriber | Payload |
|---|---|---|---|
| `gesture/state` | vision.py | decision.py | `{"gesture": "forward"}` |
| `face/expression` | vision.py | decision.py | `{"expression": "smile"}` |
| `robot/command` | decision.py | robot.py | see schema below |
| `system/log` | all | visualizer.py | `{"component": "vision", "msg": "..."}` |
| `droid/esp32/command` | esp32_bridge adapter | ESP32 | same as robot/command |

### robot/command schema

```json
{
  "action":    "move_forward | turn_left | turn_right | stop | spin | happy | startled | sad | idle",
  "speed":     0-100,
  "duration":  1.0,
  "source":    "gesture | expression | combined",
  "timestamp": "2026-01-01T00:00:00+00:00"
}
```

---

## Component Details

| Component | Role | Runs Where |
|---|---|---|
| **vision.py** | MediaPipe hand + face detection | Local (Mac) — webcam access |
| **decision.py** | State machine: gesture + expression → command | Docker |
| **robot.py** | Adapter router → droid backend | Local (Mac) — BLE access |
| **visualizer.py** | Rerun real-time dashboard | Docker |
| **broker (Mosquitto)** | MQTT message bus | Docker |

---

## Testing Without Hardware

### Run the test decision matrix

```bash
python tools/test_decision.py
```

### Simulate vision inputs over MQTT

```bash
# Start Docker services first: docker-compose up

# Single gesture
python tools/simulate_inputs.py --gesture forward --expression smile

# Loop every 1 second
python tools/simulate_inputs.py --gesture forward --expression smile --loop 1

# Random sequence
python tools/simulate_inputs.py --random --interval 0.5
```

### Monitor all MQTT traffic

```bash
mosquitto_sub -h localhost -t '#' -v
```

---

## Droid Depot R2-D2 — Connecting

> Direct Python BLE control of the Droid Depot R2-D2 is not yet possible via any stable open-source library. The droid uses a proprietary BLE GATT profile. Options being explored:
>
> **Option A — ESP32 bridge:** An ESP32 programmed to speak the Droid Depot BLE protocol acts as a bridge. Python sends JSON commands to the ESP32 over MQTT or serial; the ESP32 forwards them to R2-D2 via BLE. Use `ROBOT_BACKEND=esp32_bridge`.
>
> **Option B — Manual remote demo:** Run `ROBOT_BACKEND=manual_remote_demo`. The full CV pipeline runs; the terminal prints prompts like `▶ Push joystick FORWARD` so a human operator can mirror commands in real time using the included Droid Depot remote.
>
> **Option C — Direct BLE (future):** If a Python library becomes available, implement `robot/adapters/droid_depot_python.py` and set `ROBOT_BACKEND=droid_depot_python`.

**Note:** The fact that the Droid Depot app connects to R2-D2 over Bluetooth does not mean plug-and-play Python control is available. The app uses a proprietary BLE protocol that has not been fully reverse-engineered in a publicly available Python library.

---

## Troubleshooting

### Webcam not found
```bash
python -c "import cv2; print(cv2.VideoCapture(0).isOpened())"
```

### MQTT connection refused
```bash
docker-compose logs broker
mosquitto_pub -h localhost -t test -m "hello"
```

### Rerun viewer not spawning
```bash
pip install rerun-sdk
rerun --version
```

---

## Performance Notes

- Vision: ~30 FPS on modern Mac
- MQTT latency: <10ms local
- R2-D2 BLE response: ~100–300ms (hardware dependent)

---

## Project Status

1. ✅ Project structure & Docker foundation
2. ✅ Gesture detection (MediaPipe hand landmarks)
3. ⏳ Facial expression tuning
4. ⏳ Droid Depot R2-D2 BLE connection
5. ⏳ ESP32 bridge firmware
6. ⏳ Rerun visualization upgrade
7. ⏳ Demo video

---

Built for Disney Imagineering R&D internship preparation.
