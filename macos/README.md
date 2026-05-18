# RoArm-M2-S — macOS

Native macOS control stack for the Waveshare RoArm-M2-S robotic arm. Talks directly to the arm over USB serial — no VM, no ROS2 required.

> **Linux / Ubuntu users:** See [`../linux/`](../linux/README.md).

---

## 1. Install the CP210x USB Driver

The arm uses a Silicon Labs CP210x USB-to-UART bridge. macOS requires a VCP driver.

1. Download from: https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers
2. Install the `.dmg` (allow in **System Settings → Privacy & Security** if prompted)
3. Reboot

Verify the driver loaded after plugging in the arm:
```bash
ls /dev/cu.*
# Expected: /dev/cu.usbserial-0001  or  /dev/cu.SLAB_USBtoUART
```

---

## 2. Setup Python Environment

```bash
cd macos/
bash setup.sh
```

This creates a `.venv` and installs: `pyserial`, `pygame`, `opencv-python`, `ultralytics`.

Activate before running any script:
```bash
source .venv/bin/activate
```

---

## 3. Verify Connection

```bash
python3 find_port.py
```

Expected output:
```
Found RoArm port: /dev/cu.usbserial-0001
  Run: export ROARM_PORT=/dev/cu.usbserial-0001
```

You can set this env var in your shell profile or prefix it inline:
```bash
ROARM_PORT=/dev/cu.usbserial-0001 python3 connect_arm.py
```

All scripts auto-detect the port if only one CP210x device is connected.

---

## 4. Run Scripts

```bash
# Test connection + print firmware feedback
python3 connect_arm.py

# Pre-choreographed routine (wave, bow, LED)
python3 routine.py

# Xbox controller teleoperation
python3 xbox_teleop.py

# YOLOv11 visual servoing (webcam)
python3 vision_teleop.py
```

---

## 5. VLM Agent (autonomous control)

Gives the arm a plain-English task. Local VLM sees webcam, plans and executes arm movements.

### Prerequisites

```bash
# Pull vision model (one-time, ~5GB)
ollama pull qwen2.5-vl:7b

# Or, with 48GB M4 Max, the 32b variant for deeper reasoning:
ollama pull qwen2.5-vl:32b

# Install Python client
source .venv/bin/activate
pip install ollama
```

> Ollama must be running: `ollama serve` (or it auto-starts on macOS after install).

### Run

```bash
# Single task
python3 agent/agent.py "pick up the red cup"

# Interactive REPL
python3 agent/agent.py --interactive

# Dry run — see what VLM plans, no arm movement
python3 agent/agent.py --dry-run --no-arm "describe the scene"

# Confirm each action before executing
python3 agent/agent.py --confirm "move the arm left"

# Autonomous watch loop (runs every N seconds)
python3 agent/agent.py --watch --interval 4 "keep the object centered"

# Use 32b model
ROARM_VLM_MODEL=qwen2.5-vl:32b python3 agent/agent.py --interactive
```

### Environment variables

| Variable | Default | Description |
|---|---|---|
| `ROARM_PORT` | auto-detect | Serial port (`/dev/cu.usbserial-*`) |
| `ROARM_VLM_MODEL` | `qwen2.5-vl:7b` | Ollama model name |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |

See [`agent/README.md`](agent/README.md) for full architecture docs.

---

## Controller Mapping (Xbox)

| Input | Action |
|---|---|
| Left Stick | Forward / Back / Left / Right |
| Right Stick Y | Pitch end-effector |
| LT / RT | Elevate Up / Down |
| A | Toggle Gripper |
| X | Toggle Flashlight |
| Y | Return to Home |
| B | Emergency Stop |

Connect the Xbox controller via Bluetooth **before** launching `xbox_teleop.py`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ls /dev/cu.*` shows no usbserial device | Reinstall CP210x driver, reboot, try different cable |
| `find_port.py` finds nothing | Arm powered? 12V 5A supply required. Middle USB-C port only |
| `Permission denied` on serial port | `sudo chmod 666 /dev/cu.usbserial-*` (or use `ROARM_PORT` env var) |
| Pygame no joystick | Connect Xbox controller before running script |
| YOLO model download slow | First run downloads `yolo11n.pt` (~6 MB). Normal. |
| `Model not found` in agent | `ollama pull qwen2.5-vl:7b` |
| `Cannot reach Ollama` | `ollama serve` in a separate terminal |
| VLM returns non-JSON | Rare — agent retries parse, falls back gracefully. Try `--dry-run` to inspect raw output |
| Agent slow to respond | 7b averages ~10-15 tok/s on M4 Max. Use `qwen2.5-vl:7b` not 72b for interactive use |
