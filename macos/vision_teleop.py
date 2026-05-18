#!/usr/bin/python3
"""
vision_teleop.py — YOLOv11 visual servoing for RoArm-M2-S on macOS.

Uses a webcam + YOLOv11 Nano to track a target object and steer
the arm to keep it centered in frame via a P-controller.

The model is downloaded automatically on first run (~6 MB).

Port resolution:
  1. ROARM_PORT env var
  2. Auto-detect CP210x

Usage:
    python3 vision_teleop.py
    TARGET_CLASS=bottle python3 vision_teleop.py
    ROARM_PORT=/dev/cu.usbserial-0001 python3 vision_teleop.py
"""

import os
import sys
import json
import time
import serial
import cv2
from ultralytics import YOLO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from find_port import find_roarm_port

BAUDRATE = 115200
TARGET_CLASS = os.environ.get("TARGET_CLASS", "cup")


def resolve_port() -> str:
    env_port = os.environ.get("ROARM_PORT")
    if env_port:
        return env_port
    port = find_roarm_port()
    if port:
        return port
    print("[ERROR] No CP210x device found.")
    print("  Set manually: export ROARM_PORT=/dev/cu.usbserial-XXXX")
    sys.exit(1)


# ─── Serial ─────────────────────────────────────────────────────────────────

port = resolve_port()
try:
    ser = serial.Serial(port, BAUDRATE, timeout=0.1)
    ser.setRTS(False)
    ser.setDTR(False)
    print(f"Connected to {port}")
except serial.SerialException as e:
    print(f"[ERROR] Could not open {port}: {e}")
    sys.exit(1)


def send_command(axis: int, cmd: int, spd: int):
    """axis: 0=X 1=Y 2=Z 3=T | cmd: 0=stop 1=increase 2=decrease"""
    payload = json.dumps({"T": 123, "m": 1, "axis": axis, "cmd": cmd, "spd": int(spd)}) + "\n"
    ser.write(payload.encode("utf-8"))
    while ser.in_waiting:
        ser.read(ser.in_waiting)


# ─── Axis State ─────────────────────────────────────────────────────────────

axis_states: dict[int, tuple[int, int]] = {1: (0, 0), 2: (0, 0)}


def update_axis(axis_idx: int, target_err: float):
    """Translate visual error [-1.0..1.0] → CMD_CONSTANT_CTRL."""
    global axis_states
    deadzone = 0.15
    target_err = max(-1.0, min(1.0, target_err))

    if target_err > deadzone:
        cmd = 1
        spd = int(((target_err - deadzone) / (1.0 - deadzone)) * 10) + 5
    elif target_err < -deadzone:
        cmd = 2
        spd = int(((-target_err - deadzone) / (1.0 - deadzone)) * 10) + 5
    else:
        cmd = 0
        spd = 0

    prev_cmd, prev_spd = axis_states[axis_idx]
    if cmd != prev_cmd or abs(spd - prev_spd) > 2:
        axis_states[axis_idx] = (cmd, spd)
        send_command(axis_idx, cmd, spd)


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    print(f"Loading YOLOv11 Nano model...")
    model = YOLO("yolo11n.pt")

    print("Opening webcam...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        # Try camera index 1 (e.g. when built-in FaceTime cam is index 0 but unavailable)
        cap = cv2.VideoCapture(1)
    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        print("  Check System Settings → Privacy & Security → Camera and allow Terminal/Python.")
        ser.close()
        sys.exit(1)

    print(f"\n--- Vision Pipeline Active ---")
    print(f"  Tracking: '{TARGET_CLASS}'  (set TARGET_CLASS env var to change)")
    print(f"  Press Ctrl+C to stop.\n")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[WARN] Frame capture failed, retrying...")
                time.sleep(0.1)
                continue

            h, w, _ = frame.shape
            cx, cy = w / 2.0, h / 2.0

            results = model(frame, verbose=False)

            target_box = None
            for r in results:
                for box in r.boxes:
                    if model.names[int(box.cls[0])] == TARGET_CLASS:
                        target_box = box.xyxy[0]
                        break
                if target_box is not None:
                    break

            if target_box is not None:
                x1, y1, x2, y2 = target_box
                obj_x = (x1 + x2) / 2.0
                obj_y = (y1 + y2) / 2.0

                # Error: positive = object right/below center
                err_x = (obj_x - cx) / cx
                err_y = (obj_y - cy) / cy

                # Object right → arm moves right (Cartesian -Y)
                update_axis(1, -err_x)
                # Object below → arm moves down (Cartesian -Z)
                update_axis(2, -err_y)
            else:
                # Target lost — stop
                update_axis(1, 0.0)
                update_axis(2, 0.0)

    except KeyboardInterrupt:
        print("\nExiting Vision Tracking...")
    finally:
        send_command(1, 0, 0)
        send_command(2, 0, 0)
        ser.close()
        cap.release()


if __name__ == "__main__":
    main()
