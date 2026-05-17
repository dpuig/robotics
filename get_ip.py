import serial
import time
import json
import sys

try:
    ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
    print("Connected to /dev/ttyUSB0")
except Exception as e:
    print(f"Failed to connect: {e}")
    sys.exit(1)

# Request WiFi info
print("Requesting WiFi info...")
ser.write(b'{"T": 405}\n')
time.sleep(1)
while ser.in_waiting:
    print("Arm response:", ser.readline().decode().strip())

ser.close()
