"""
connect_arm.py — Test serial connection to RoArm-M2-S on macOS.

Port resolution order:
  1. ROARM_PORT environment variable
  2. Auto-detect via find_port.py (CP210x scan)

Usage:
    python3 connect_arm.py
    ROARM_PORT=/dev/cu.usbserial-0001 python3 connect_arm.py
"""

import os
import sys
import time
import json
import serial

# Allow importing from the repo root (for roarm_controller.py)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from find_port import find_roarm_port

BAUDRATE = 115200


def resolve_port() -> str:
    env_port = os.environ.get("ROARM_PORT")
    if env_port:
        print(f"Using ROARM_PORT env var: {env_port}")
        return env_port

    print("Auto-detecting port...")
    port = find_roarm_port()
    if port:
        print(f"Found: {port}")
        return port

    print("\n[ERROR] No CP210x device found.")
    print("  • Is the arm powered on (12V 5A)?")
    print("  • Using the MIDDLE USB-C port on the driver board?")
    print("  • CP210x driver installed? https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers")
    print("  • Or set manually: export ROARM_PORT=/dev/cu.usbserial-XXXX")
    sys.exit(1)


def main():
    port = resolve_port()

    try:
        print(f"\nConnecting to {port} at {BAUDRATE} baud...")
        ser = serial.Serial(port, BAUDRATE, timeout=1)
        ser.setRTS(False)
        ser.setDTR(False)

        # Wait for connection to settle
        time.sleep(2)
        print("Connected successfully!")

        # Request firmware feedback (T:105)
        print("\nRequesting arm feedback (T:105)...")
        cmd = json.dumps({"T": 105}) + "\n"
        ser.write(cmd.encode("utf-8"))

        time.sleep(0.5)
        responses = 0
        while ser.in_waiting:
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if line:
                print(f"  Arm → {line}")
                responses += 1

        if responses == 0:
            print("  (no response — arm may still be booting, try again in a few seconds)")

        ser.close()
        print("\nConnection closed. ✓")

    except serial.SerialException as e:
        print(f"\n[ERROR] Serial connection failed: {e}")
        print(f"  Port '{port}' exists but could not be opened.")
        print("  Try: sudo chmod 666 " + port)
        sys.exit(1)


if __name__ == "__main__":
    main()
