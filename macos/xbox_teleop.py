#!/usr/bin/python3
"""
xbox_teleop.py — Xbox controller teleoperation for RoArm-M2-S on macOS.

Maps Xbox controller axes to continuous Cartesian velocity commands via
the arm's CMD_CONSTANT_CTRL (T:123) protocol.

Control scheme:
  Left Stick X/Y  → Move Y / X (Left-Right / Forward-Back)
  Right Stick Y   → Pitch end-effector (T-axis)
  LT / RT         → Elevate Down / Up (Z-axis)
  A               → Toggle Gripper
  X               → Toggle Flashlight
  Y               → Return to Home
  B               → Emergency Stop

Port resolution:
  1. ROARM_PORT env var
  2. Auto-detect CP210x

Usage:
    python3 xbox_teleop.py
    ROARM_PORT=/dev/cu.usbserial-0001 python3 xbox_teleop.py
"""

import os
import sys
import time
import json
import serial
import pygame

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from find_port import find_roarm_port

BAUDRATE = 115200


def resolve_port() -> str:
    env_port = os.environ.get("ROARM_PORT")
    if env_port:
        print(f"Using ROARM_PORT: {env_port}")
        return env_port
    print("Auto-detecting port...")
    port = find_roarm_port()
    if port:
        print(f"Found: {port}")
        return port
    print("[ERROR] No CP210x device found.")
    print("  • Is the arm powered on (12V 5A)?")
    print("  • Using MIDDLE USB-C port on the driver board?")
    print("  • Or set: export ROARM_PORT=/dev/cu.usbserial-XXXX")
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


def send_command(cmd_dict: dict):
    cmd_str = json.dumps(cmd_dict) + "\n"
    ser.write(cmd_str.encode("utf-8"))
    # Drain read buffer to avoid backlog
    while ser.in_waiting:
        ser.read(ser.in_waiting)


# ─── Axis State ─────────────────────────────────────────────────────────────

axis_states = {0: (0, 0), 1: (0, 0), 2: (0, 0), 3: (0, 0)}
led_state = False
gripper_state = False


def update_axis(axis_idx: int, target_vel: float):
    """Translate normalized velocity [-1.0..1.0] → CMD_CONSTANT_CTRL."""
    global axis_states
    deadzone = 0.2
    target_vel = max(-1.0, min(1.0, target_vel))

    if target_vel > deadzone:
        cmd = 1
        spd = int(((target_vel - deadzone) / (1.0 - deadzone)) * 15) + 5
    elif target_vel < -deadzone:
        cmd = 2
        spd = int(((-target_vel - deadzone) / (1.0 - deadzone)) * 15) + 5
    else:
        cmd = 0
        spd = 0

    prev_cmd, prev_spd = axis_states[axis_idx]
    if cmd != prev_cmd or abs(spd - prev_spd) > 2:
        axis_states[axis_idx] = (cmd, spd)
        send_command({"T": 123, "m": 1, "axis": axis_idx, "cmd": cmd, "spd": spd})


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    global led_state, gripper_state

    # On macOS, pygame needs the real display for event processing.
    # Do NOT set SDL_VIDEODRIVER=dummy here (unlike the Linux VM version).
    pygame.init()
    pygame.joystick.init()

    if pygame.joystick.get_count() == 0:
        print("[ERROR] No joystick detected.")
        print("  Connect your Xbox controller via Bluetooth before running this script.")
        ser.close()
        sys.exit(1)

    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print(f"Controller: {joystick.get_name()}")
    print("Teleop active. Press Ctrl+C to exit.\n")

    rt_val = -1.0
    lt_val = -1.0

    try:
        while True:
            for event in pygame.event.get():

                if event.type == pygame.JOYAXISMOTION:
                    # Left Stick X → Y-axis (Left/Right)
                    if event.axis == 0:
                        update_axis(1, -event.value)

                    # Left Stick Y → X-axis (Forward/Back)
                    elif event.axis == 1:
                        update_axis(0, -event.value)

                    # Right Stick Y → T-axis (Pitch)
                    elif event.axis == 3:
                        update_axis(3, -event.value)

                    # Triggers → Z-axis (Elevation)
                    # macOS SDL2: Left Trigger = axis 4, Right Trigger = axis 5
                    elif event.axis == 4:
                        lt_val = event.value
                    elif event.axis == 5:
                        rt_val = event.value

                    # Net Z: RT = up, LT = down. Triggers range -1 (idle) → +1 (pressed).
                    z_up   = (rt_val + 1.0) / 2.0
                    z_down = (lt_val + 1.0) / 2.0
                    update_axis(2, z_up - z_down)

                elif event.type == pygame.JOYBUTTONDOWN:
                    # A → Toggle Gripper
                    if event.button == 0:
                        gripper_state = not gripper_state
                        if gripper_state:
                            print("Gripper: CLOSE")
                            send_command({"T": 106, "cmd": 1.5, "spd": 0, "acc": 10})
                        else:
                            print("Gripper: OPEN")
                            send_command({"T": 106, "cmd": 3.14, "spd": 0, "acc": 10})

                    # X → Toggle Flashlight
                    elif event.button == 2:
                        led_state = not led_state
                        send_command({"T": 114, "led": 255 if led_state else 0})
                        print(f"Flashlight: {'ON' if led_state else 'OFF'}")

                    # Y → Home position
                    elif event.button == 3:
                        print("Moving to Home...")
                        for i in range(4):
                            update_axis(i, 0.0)
                        send_command({"T": 102, "base": 0.0, "shoulder": 0.0,
                                      "elbow": 0.0, "hand": 1.57, "spd": 0, "acc": 10})

                    # B → Emergency Stop
                    elif event.button == 1:
                        print("EMERGENCY STOP")
                        for i in range(4):
                            update_axis(i, 0.0)

            time.sleep(0.01)  # ~100 Hz loop

    except KeyboardInterrupt:
        print("\nExiting teleop...")
    finally:
        for i in range(4):
            send_command({"T": 123, "m": 1, "axis": i, "cmd": 0, "spd": 0})
        ser.close()
        pygame.quit()


if __name__ == "__main__":
    main()
