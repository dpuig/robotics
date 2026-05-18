# RoArm-M2-S Teleoperation & Vision Pipeline

Custom, high-performance control scripts for the **Waveshare RoArm-M2-S** 4-DoF robotic arm.

Direct ESP32 serial control — no ROS2 required. Buttery-smooth, video-game-style responsiveness.

---

## Choose Your Platform

| Platform | Folder | Notes |
|---|---|---|
| **macOS** | [`macos/`](macos/README.md) | Native USB serial, no VM needed |
| **Linux / Ubuntu** | [`linux/`](linux/README.md) | Full ROS2 support, Parallels docs |

---

## Shared SDK

[`roarm_controller.py`](roarm_controller.py) — cross-platform Python SDK covering every ESP32 command (arm control, gripper, missions, WiFi, servos, file system). Both platform stacks import from this.

```python
from roarm_controller import RoArmController

with RoArmController("/dev/cu.usbserial-0001") as arm:  # or /dev/ttyUSB0 on Linux
    arm.move_init()
    arm.joints_rad_ctrl(base=0, shoulder=0, elbow=1.57, hand=3.14)
    print(arm.get_feedback())
```

---

## Scripts Overview

| Script | Description |
|---|---|
| `connect_arm.py` | Test serial connection + print firmware feedback |
| `routine.py` | Pre-choreographed wave / bow / LED sequence |
| `xbox_teleop.py` | Real-time Xbox controller teleoperation |
| `vision_teleop.py` | YOLOv11 Nano visual servoing (tracks a target object) |

---

## Hardware Notes

- **Power:** 12V 5A supply required. USB alone cannot drive servos.
- **Port:** Use the **middle** USB-C port on the driver board (not the radar port on the edge).
- **Protocol:** ESP32 accepts newline-terminated JSON at 115200 baud.
- **Conflict:** Do not run `roarm_driver` or `ros2_control` simultaneously with these scripts.
