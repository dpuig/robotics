#!/usr/bin/python3
import cv2
import json
import time
import serial
import sys
from ultralytics import YOLO

# --- Configuration ---
TARGET_CLASS = 'cup'  # Change this to 'bottle', 'apple', 'person', etc.
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

# Connect to the arm
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    print(f"Connected to RoArm-M2-S on {SERIAL_PORT}")
except Exception as e:
    print(f"Failed to connect to {SERIAL_PORT}: {e}")
    sys.exit(1)

def send_command(axis, cmd, spd):
    """
    axis: 0=X, 1=Y, 2=Z, 3=T
    cmd: 0=Stop, 1=Increase, 2=Decrease
    """
    cmd_dict = {"T": 123, "m": 1, "axis": axis, "cmd": cmd, "spd": int(spd)}
    cmd_str = json.dumps(cmd_dict) + "\n"
    ser.write(cmd_str.encode('utf-8'))
    while ser.in_waiting:
        ser.read(ser.in_waiting)

# State trackers to avoid serial flooding
axis_states = {1: (0, 0), 2: (0, 0)} # Tracking Y and Z

def update_axis(axis_idx, target_err):
    """
    Translates visual error [-1.0 to 1.0] to CMD_CONSTANT_CTRL
    """
    global axis_states
    deadzone = 0.15
    target_err = max(-1.0, min(1.0, target_err))
    
    if target_err > deadzone:
        cmd = 1 # Increase
        spd = int(((target_err - deadzone) / (1.0 - deadzone)) * 10) + 5
    elif target_err < -deadzone:
        cmd = 2 # Decrease
        spd = int(((-target_err - deadzone) / (1.0 - deadzone)) * 10) + 5
    else:
        cmd = 0
        spd = 0
        
    prev_cmd, prev_spd = axis_states[axis_idx]
    if cmd != prev_cmd or abs(spd - prev_spd) > 2:
        axis_states[axis_idx] = (cmd, spd)
        send_command(axis_idx, cmd, spd)


def main():
    print("Loading YOLOv11 Nano model...")
    model = YOLO('yolov11n.pt') # Lightweight model
    
    # Try to open the webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam (/dev/video0).")
        print("Please ensure you have routed your webcam to Parallels!")
        sys.exit(1)
        
    print(f"--- Vision Pipeline Active ---")
    print(f"Tracking object: {TARGET_CLASS}")
    print("Hold up a 'cup' to the camera to see the arm track it!")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            h, w, _ = frame.shape
            center_x, center_y = w / 2.0, h / 2.0
            
            # Run inference
            results = model(frame, verbose=False)
            
            target_box = None
            for r in results:
                for box in r.boxes:
                    cls = int(box.cls[0])
                    name = model.names[cls]
                    if name == TARGET_CLASS:
                        target_box = box.xyxy[0] # [x1, y1, x2, y2]
                        break
                if target_box is not None:
                    break
                    
            if target_box is not None:
                x1, y1, x2, y2 = target_box
                obj_x = (x1 + x2) / 2.0
                obj_y = (y1 + y2) / 2.0
                
                # Calculate error from center (-1.0 to 1.0)
                # +X error means object is to the RIGHT of the center
                err_x = (obj_x - center_x) / center_x
                # +Y error means object is BELOW the center
                err_y = (obj_y - center_y) / center_y
                
                # To track an object on the right (err_x > 0), the arm must move RIGHT (Cartesian -Y)
                update_axis(1, -err_x)
                
                # To track an object below (err_y > 0), the arm must move DOWN (Cartesian -Z)
                update_axis(2, -err_y)
                
                # Draw bounding box for visual feedback (if you have X11 forwarding, otherwise just runs headless)
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                cv2.circle(frame, (int(obj_x), int(obj_y)), 5, (0, 0, 255), -1)
            else:
                # Stop if target lost
                update_axis(1, 0.0)
                update_axis(2, 0.0)
                
            # Optional: cv2.imshow('Vision Tracking', frame)
            # cv2.waitKey(1)

    except KeyboardInterrupt:
        print("\nExiting Vision Tracking...")
    finally:
        # Stop all movement
        send_command(1, 0, 0)
        send_command(2, 0, 0)
        ser.close()
        cap.release()

if __name__ == "__main__":
    main()
