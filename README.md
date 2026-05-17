# RoArm-M2-S Teleoperation & Vision Pipeline

This repository contains custom, high-performance control scripts and visual servoing pipelines for the **Waveshare RoArm-M2-S** 4-DoF robotic arm. 

By bypassing heavy ROS2 kinematics simulators and communicating directly with the arm's ESP32 microcontroller via a continuous-velocity JSON serial protocol, these scripts achieve buttery-smooth, video-game-style responsiveness and zero-latency computer vision tracking.

## 🚀 Key Features & Scripts

### 1. Xbox Controller Teleoperation (`xbox_teleop.py`)
A highly intuitive, drone/FPS-style control scheme that maps an Xbox controller directly to the robotic arm's continuous velocity commands in 3D Cartesian space.
* **Left Stick:** Move Forward/Backward & Left/Right.
* **Right Stick:** Pitch End-Effector Up/Down.
* **Analog Triggers (LT/RT):** Elevate arm Up/Down.
* **Face Buttons:** Toggle Gripper, Flashlight, Emergency Stop, and Return to Home.

### 2. YOLOv11 Visual Servoing (`vision_teleop.py`)
A lightweight, CPU-friendly computer vision pipeline using Ultralytics YOLOv11 Nano. It captures your webcam stream, detects a target object (e.g., a "cup"), and acts as an automated virtual joystick. The script utilizes a Proportional (P) controller to dynamically steer the robotic arm to keep the target object perfectly centered in its field of view.

### 3. Automated Routines (`routine.py`)
An example script demonstrating how to choreograph direct serial routines, such as waving, bowing, and toggling the onboard LED lights.

---

## 🛠️ Installation

This project is built for Ubuntu/Linux. To install the dependencies for each module, simply run the provided setup scripts.

**Xbox Controller Dependencies:**
```bash
bash setup_xbox.sh
```
*(Installs `pygame` and `pyserial` into the system Python environment)*

**Vision Pipeline Dependencies:**
```bash
bash setup_vision.sh
```
*(Installs `ultralytics` and `opencv-python-headless`)*

---

## 🎮 Usage

**Important:** Because these scripts communicate directly with the arm over `/dev/ttyUSB0`, ensure that no other driver nodes (like `roarm_driver` or `ros2_control`) are running simultaneously.

1. Turn on the RoArm-M2-S and plug it in via USB.
2. (Optional) Connect your Xbox Controller via Bluetooth or pass your Webcam through to the VM.
3. Run your desired script:
```bash
python3 xbox_teleop.py
# or
python3 vision_teleop.py
```
