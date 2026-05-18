# RoArm-M2-S — Linux / Ubuntu

This folder contains all scripts for controlling the RoArm-M2-S from an **Ubuntu Linux** environment (natively or via Parallels VM on macOS).

> **macOS users:** See [`../macos/`](../macos/README.md) for a native macOS control stack.

---

## Prerequisites

The arm communicates over USB serial (`/dev/ttyUSB0`) using an ESP32 (CP210x UART).

```bash
# Add user to dialout group (required once, then reboot/re-login)
sudo usermod -a -G dialout $USER
```

Verify the arm is visible after connecting via USB:
```bash
ls /dev/ttyUSB*
# Expected: /dev/ttyUSB0
```

---

## Setup

### Xbox Controller Teleop
```bash
bash setup_xbox.sh
```
Installs `pygame` and `pyserial`.

### Vision Pipeline (YOLOv11)
```bash
bash setup_vision.sh
```
Installs `ultralytics` and `opencv-python-headless`.

### ROS2 Jazzy (optional)
```bash
bash install_ros2_jazzy.sh
```

---

## Usage

> **Important:** Ensure no other driver nodes (`roarm_driver`, `ros2_control`) are using the serial port before running these scripts.

```bash
# Test serial connection
python3 connect_arm.py

# Run a pre-choreographed routine (wave, bow, etc.)
python3 routine.py

# Xbox controller teleoperation
python3 xbox_teleop.py

# YOLOv11 visual servoing
python3 vision_teleop.py
```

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

---

## ROS2 Workspace

The `ros2_ws/` directory contains the official Waveshare ROS2 workspace. Build with:
```bash
cd ros2_ws
colcon build
source install/setup.bash
```
