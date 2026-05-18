import serial
import time
import json
import sys

def send_cmd(ser, cmd_dict):
    cmd_str = json.dumps(cmd_dict) + "\n"
    ser.write(cmd_str.encode('utf-8'))
    print(f"Sent: {cmd_str.strip()}")
    # Read any responses
    time.sleep(0.1)
    while ser.in_waiting:
        print(f"Robot: {ser.readline().decode('utf-8', errors='ignore').strip()}")

def main():
    try:
        ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
        print("Connected to RoArm-M2-S")
    except Exception as e:
        print(f"Failed to connect: {e}")
        print("Make sure no other terminals (like roarm_driver) are running!")
        sys.exit(1)

    time.sleep(2) # Wait for serial connection to stabilize

    print("\n--- Starting Routine ---")
    
    # 1. Turn on the LED light (max brightness)
    send_cmd(ser, {"T": 114, "led": 255})
    time.sleep(1)

    # 2. Stand up straight
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 0.0, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)

    # 3. Wave Right
    send_cmd(ser, {"T": 102, "base": -1.0, "shoulder": 0.2, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)

    # 4. Wave Left
    send_cmd(ser, {"T": 102, "base": 1.0, "shoulder": 0.2, "elbow": 1.57, "hand": 3.14, "spd": 0, "acc": 10})
    time.sleep(2)
    
    # 5. Look Down (Bow)
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 1.0, "elbow": -1.0, "hand": 1.57, "spd": 0, "acc": 10})
    time.sleep(2)

    # 6. Return to resting position
    send_cmd(ser, {"T": 102, "base": 0.0, "shoulder": 0.0, "elbow": 0.0, "hand": 1.57, "spd": 0, "acc": 10})
    time.sleep(2)

    # 7. Turn off the LED light
    send_cmd(ser, {"T": 114, "led": 0})
    time.sleep(1)

    print("\n--- Routine Complete ---")
    ser.close()

if __name__ == "__main__":
    main()
