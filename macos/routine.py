"""
routine.py — Pre-choreographed routine for RoArm-M2-S on macOS.

Performs: LED on → stand up → wave right → wave left → bow → home → LED off.

Port resolution order:
  1. ROARM_PORT environment variable
  2. Auto-detect via find_port.py

Usage:
    python3 routine.py
    ROARM_PORT=/dev/cu.usbserial-0001 python3 routine.py
"""

import os
import sys
import time
import json
import serial

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from find_port import find_roarm_port

BAUDRATE = 115200


def resolve_port() -> str:
    env_port = os.environ.get("ROARM_PORT")
    if env_port:
        return env_port
    port = find_roarm_port()
    if port:
        return port
    print("[ERROR] No CP210x device found. Is the arm connected and powered?")
    print("  Set manually: export ROARM_PORT=/dev/cu.usbserial-XXXX")
    sys.exit(1)


def send_cmd(ser: serial.Serial, cmd_dict: dict):
    cmd_str = json.dumps(cmd_dict) + "\n"
    ser.write(cmd_str.encode("utf-8"))
    print(f"  → {cmd_str.strip()}")
    time.sleep(0.1)
    while ser.in_waiting:
        print(f"     ← {ser.readline().decode('utf-8', errors='ignore').strip()}")


def main():
    port = resolve_port()

    try:
        print(f"Connecting to {port}...")
        ser = serial.Serial(port, BAUDRATE, timeout=1)
        ser.setRTS(False)
        ser.setDTR(False)
        time.sleep(2)
        print(f"Connected. Starting routine...\n")
    except serial.SerialException as e:
        print(f"[ERROR] Could not open {port}: {e}")
        sys.exit(1)

    # 1. LED on
    print("[1/7] LED on")
    send_cmd(ser, {"T": 114, "led": 255})
    time.sleep(1)

    # 2. Stand up straight
    print("[2/7] Stand up")
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 0.0, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)

    # 3. Wave right
    print("[3/7] Wave right")
    send_cmd(ser, {"T": 102, "base": -1.0, "shoulder": 0.2, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)

    # 4. Wave left
    print("[4/7] Wave left")
    send_cmd(ser, {"T": 102, "base": 1.0, "shoulder": 0.2, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)

    # 5. Bow
    print("[5/7] Bow")
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 1.0, "elbow": -1.0, "hand": 1.57, "spd": 0, "acc": 10})
    time.sleep(2)

    # 6. Return to home
    print("[6/7] Return home")
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 0.0, "elbow": 0.0, "hand": 1.57, "spd": 0, "acc": 10})
    time.sleep(2)

    # 7. LED off
    print("[7/7] LED off")
    send_cmd(ser, {"T": 114, "led": 0})
    time.sleep(1)

    print("\n--- Routine Complete ✓ ---")
    ser.close()


if __name__ == "__main__":
    main()
