"""
find_port.py — Auto-detect the RoArm-M2-S serial port on macOS.

The arm uses a Silicon Labs CP210x USB-to-UART bridge which appears as:
  /dev/cu.usbserial-XXXX  or  /dev/cu.SLAB_USBtoUART

Usage:
    python3 find_port.py              # Print detected port
    python3 find_port.py --quiet      # Print port only (for scripting)

Returns exit code 1 if no port found.
"""

import sys
import argparse
import serial.tools.list_ports

# Keywords that identify CP210x devices on macOS
CP210X_KEYWORDS = ["CP210", "SLAB", "Silicon Labs", "usbserial"]


def find_roarm_port() -> str | None:
    """Return the first CP210x serial port found, or None."""
    ports = serial.tools.list_ports.comports()
    for port in ports:
        description = (port.description or "").lower()
        manufacturer = (port.manufacturer or "").lower()
        hwid = (port.hwid or "").lower()
        device = (port.device or "")

        combined = " ".join([description, manufacturer, hwid, device]).lower()

        if any(kw.lower() in combined for kw in CP210X_KEYWORDS):
            return port.device

    return None


def list_all_ports():
    """Print all detected serial ports for debugging."""
    ports = serial.tools.list_ports.comports()
    if not ports:
        print("  (no serial ports found)")
        return
    for p in ports:
        print(f"  {p.device:<30} {p.description}")


def main():
    parser = argparse.ArgumentParser(description="Detect RoArm-M2-S port on macOS")
    parser.add_argument("--quiet", action="store_true", help="Print port path only")
    args = parser.parse_args()

    port = find_roarm_port()

    if args.quiet:
        if port:
            print(port)
            sys.exit(0)
        else:
            sys.exit(1)

    print("Scanning serial ports for RoArm-M2-S (CP210x)...")
    print()

    if port:
        print(f"✓ Found RoArm port: {port}")
        print()
        print(f"  To set permanently:")
        print(f"    export ROARM_PORT={port}")
        print()
        print(f"  Or run directly:")
        print(f"    ROARM_PORT={port} python3 connect_arm.py")
    else:
        print("✗ No CP210x device found.")
        print()
        print("All detected ports:")
        list_all_ports()
        print()
        print("Troubleshooting:")
        print("  1. Is the arm powered on? (12V 5A supply required)")
        print("  2. Are you using the MIDDLE USB-C port on the driver board?")
        print("  3. Is the Silicon Labs CP210x driver installed?")
        print("     https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers")
        print("  4. Try a different USB cable (some are power-only)")
        sys.exit(1)


if __name__ == "__main__":
    main()
