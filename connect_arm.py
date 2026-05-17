import serial
import time
import json

# Replace with the correct port, usually /dev/ttyUSB0 on Linux
PORT = '/dev/ttyUSB0'
BAUDRATE = 115200  # Standard ESP32 baudrate

def main():
    try:
        print(f"Connecting to {PORT} at {BAUDRATE} baud...")
        ser = serial.Serial(PORT, BAUDRATE, timeout=1)
        
        # Wait a moment for the connection to settle
        time.sleep(2) 
        print("Connected successfully!")
        
        # Example: sending a JSON command (uncomment and adjust based on actual API)
        # command_payload = {"T": 100, "x": 0, "y": 150, "z": 100}
        # command_str = json.dumps(command_payload) + "\n"
        # print(f"Sending: {command_str.strip()}")
        # ser.write(command_str.encode('utf-8'))
        
        # response = ser.readline().decode('utf-8').strip()
        # print(f"Response: {response}")
        
        ser.close()
        print("Connection closed.")
        
    except serial.SerialException as e:
        print(f"\n[ERROR] Failed to connect: {e}")
        print("Troubleshooting steps:")
        print("1. Did you run './setup_robot_arm.sh' and restart your Ubuntu session?")
        print(f"2. Is the arm connected and powered (12V 5A)?")
        print(f"3. Check if {PORT} exists by running: ls /dev/ttyUSB*")

if __name__ == "__main__":
    main()
