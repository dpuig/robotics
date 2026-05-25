#!/usr/bin/python3
"""
imitate.py — Real-time Human Arm Pose Servoing for RoArm-M2-S using YOLO Pose.

Tracks human body pose via USB camera and YOLOv11 Pose, computes joint angles
for the robotic arm, and streams them smoothly over serial at ~12 Hz.

Control Scheme:
    - Right Arm (Shoulder, Elbow, Wrist) maps to the robot's joints (Base, Shoulder, Elbow).
    - Left Hand height acts as the Gripper trigger:
        * Raise Left Hand above Left Shoulder to CLOSE gripper.
        * Lower Left Hand to OPEN gripper.

Controls:
    q : Quit
    d : Toggle Dry-Run mode (no physical movements sent to serial)
    c : Reconnect / toggle serial connection
    h : Send home command
"""

import os
import sys
import time
import math
import json
import argparse
import serial
import cv2
from ultralytics import YOLO

# Path setups to import find_port
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, ROOT_DIR)

from find_port import find_roarm_port

# ─── Configuration ───────────────────────────────────────────────────────────
BAUDRATE = 115200
ALPHA = 0.25           # EMA smoothing factor (0.0=frozen, 1.0=instant)
UPDATE_RATE_HZ = 12    # Serial message streaming rate

# ─── Physical Clamping Constraints ───────────────────────────────────────────
LIMITS = {
    "base":     (-1.57, 1.57),
    "shoulder": (-1.57, 1.57),
    "elbow":    (0.0,   3.14),
    "hand":     (0.0,   3.14),
}


class SmoothAngleFilter:
    """Applies Exponential Moving Average (EMA) to smooth angles."""
    def __init__(self, start_val=0.0):
        self.val = start_val

    def filter(self, next_val):
        self.val = (ALPHA * next_val) + ((1.0 - ALPHA) * self.val)
        return self.val


def compute_arm_angles(kpts):
    """
    Computes RoArm-M2-S joint angles from YOLO Pose keypoints (COCO format).
    kpts: numpy array of shape [17, 2] containing [x, y] in screen pixels.
    """
    # Keypoint indices:
    # 5: Left Shoulder,  6: Right Shoulder
    # 7: Left Elbow,     8: Right Elbow
    # 9: Left Wrist,    10: Right Wrist
    
    # Extract right arm keypoints
    sh_x, sh_y = kpts[6]
    el_x, el_y = kpts[8]
    wr_x, wr_y = kpts[10]

    # Extract left arm keypoints for gripper control
    l_sh_y = kpts[5][1]
    l_wr_y = kpts[9][1]

    # Check tracking confidence (0,0 indicates untracked by YOLO)
    if (sh_x == 0 and sh_y == 0) or (el_x == 0 and el_y == 0) or (wr_x == 0 and wr_y == 0):
        return None

    # ─── 1. Elbow Flexion Angle ───
    # Vector A: from Elbow to Shoulder
    ax, ay = sh_x - el_x, sh_y - el_y
    # Vector B: from Elbow to Wrist
    bx, by = wr_x - el_x, wr_y - el_y

    dot_product = ax*bx + ay*by
    mag_a = math.sqrt(ax**2 + ay**2)
    mag_b = math.sqrt(bx**2 + by**2)
    
    if mag_a * mag_b == 0:
        elbow_angle = 1.57
    else:
        cos_theta = dot_product / (mag_a * mag_b)
        cos_theta = max(-1.0, min(1.0, cos_theta))
        elbow_angle = math.acos(cos_theta)
        
    elbow_angle = max(LIMITS["elbow"][0], min(LIMITS["elbow"][1], elbow_angle))

    # ─── 2. Base Pan Angle (Yaw) ───
    # Compute relative sideways difference of wrist normalized by upper arm size
    upper_arm_len = mag_a
    if upper_arm_len == 0:
        base_angle = 0.0
    else:
        dx = wr_x - sh_x
        # Human moving hand to their left (screen right) -> base rotates left (positive)
        # Human moving hand to their right (screen left) -> base rotates right (negative)
        ratio = dx / (upper_arm_len * 1.4)
        ratio = max(-1.0, min(1.0, ratio))
        base_angle = ratio * 1.57  # scale to range
        
    base_angle = max(LIMITS["base"][0], min(LIMITS["base"][1], base_angle))

    # ─── 3. Shoulder Elevation Angle (Pitch) ───
    # Calculate angle of upper arm relative to horizontal torso
    # In screen coordinates, positive y is down
    dy = sh_y - el_y  # positive if elbow is higher than shoulder
    if upper_arm_len == 0:
        shoulder_angle = 0.0
    else:
        ratio_y = dy / upper_arm_len
        ratio_y = max(-1.0, min(1.0, ratio_y))
        shoulder_angle = ratio_y * 1.3  # scaling gain
        
    shoulder_angle = max(LIMITS["shoulder"][0], min(LIMITS["shoulder"][1], shoulder_angle))

    # ─── 4. Hand/Gripper Aperture (Gesture Switch) ───
    # Left Wrist raised above Left Shoulder (smaller y coordinate) -> CLOSE gripper
    if l_wr_y > 0 and l_sh_y > 0 and l_wr_y < l_sh_y:
        gripper_val = 1.25  # closed
    else:
        gripper_val = 3.14  # open

    return {
        "base": base_angle,
        "shoulder": shoulder_angle,
        "elbow": elbow_angle,
        "hand": gripper_val
    }


def main():
    parser = argparse.ArgumentParser(description="RoArm real-time human imitation controller")
    parser.add_argument("--dry-run", "-d", action="store_true", help="Run without sending serial control commands")
    args = parser.parse_args()

    dry_run = args.dry_run

    # ─── Setup Serial Port ───
    ser = None
    port = find_roarm_port()
    
    def connect_serial():
        nonlocal ser
        if dry_run:
            print("[INFO] Dry-run active. Serial connection skipped.")
            return True
        if not port:
            print("[WARN] No CP210x serial port found.")
            return False
        try:
            print(f"[INFO] Connecting to {port} at {BAUDRATE} baud...")
            ser = serial.Serial(port, BAUDRATE, timeout=0.1)
            ser.setRTS(False)
            ser.setDTR(False)
            time.sleep(1)
            # Toggle LED
            ser.write(json.dumps({"T": 114, "led": 120}).encode("utf-8") + b"\n")
            print("[SUCCESS] Robot connected!")
            return True
        except serial.SerialException as e:
            print(f"[ERROR] Serial connection failed: {e}")
            ser = None
            return False

    connect_serial()

    # ─── Setup YOLO Pose Model ───
    print("Loading YOLOv11 Pose Model...")
    model = YOLO("yolo11n-pose.pt")

    # ─── Filters & State ───
    filters = {
        "base": SmoothAngleFilter(0.0),
        "shoulder": SmoothAngleFilter(0.0),
        "elbow": SmoothAngleFilter(1.57),
        "hand": SmoothAngleFilter(3.14),
    }

    # ─── Video Loop ───
    print("\nOpening USB Camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)
    if not cap.isOpened():
        print("[ERROR] Could not open webcam.")
        sys.exit(1)

    print("\n=================================================")
    print("  RoArm-M2-S Imitation Mode Active (YOLO Pose)!")
    print("  Controls:")
    print("    [q] : Quit imitation")
    print("    [d] : Toggle Dry-Run (no arm motion)")
    print("    [c] : Reconnect serial port")
    print("    [h] : Move to Home position")
    print("=================================================\n")

    last_send_time = 0
    send_interval = 1.0 / UPDATE_RATE_HZ

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                print("[WARN] Frame capture failed.")
                continue

            # Mirror frame for intuitive human tracking
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape

            # Run YOLO Pose inference
            results = model(frame, verbose=False)
            
            active_angles = None
            kpts = None

            if results and len(results) > 0:
                keypoints_obj = results[0].keypoints
                if keypoints_obj is not None and len(keypoints_obj.xy) > 0:
                    # Get standard keypoints of the first person detected
                    kpts = keypoints_obj.xy[0].cpu().numpy()
                    
                    # Compute joint angles
                    raw_angles = compute_arm_angles(kpts)
                    
                    if raw_angles:
                        # Apply EMA smoothing
                        active_angles = {
                            k: filters[k].filter(v) for k, v in raw_angles.items()
                        }

                    # Render skeleton overlay
                    # Draw bones
                    bones = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12)]
                    for b1, b2 in bones:
                        x1, y1 = int(kpts[b1][0]), int(kpts[b1][1])
                        x2, y2 = int(kpts[b2][0]), int(kpts[b2][1])
                        if x1 > 0 and y1 > 0 and x2 > 0 and y2 > 0:
                            cv2.line(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Draw joint circles
                    for ki in [5, 6, 7, 8, 9, 10]:
                        kx, ky = int(kpts[ki][0]), int(kpts[ki][1])
                        if kx > 0 and ky > 0:
                            cv2.circle(frame, (kx, ky), 5, (0, 0, 255), -1)

            # ─── Stream serial command ───
            now = time.time()
            if active_angles and (now - last_send_time >= send_interval):
                last_send_time = now
                
                cmd = {
                    "T": 102,
                    "base": round(float(active_angles["base"]), 4),
                    "shoulder": round(float(active_angles["shoulder"]), 4),
                    "elbow": round(float(active_angles["elbow"]), 4),
                    "hand": round(float(active_angles["hand"]), 4),
                    "spd": 0,
                    "acc": 12
                }

                if not dry_run and ser and ser.is_open:
                    payload = json.dumps(cmd) + "\n"
                    ser.write(payload.encode("utf-8"))
                    # Drain input buffer
                    while ser.in_waiting:
                        ser.read(ser.in_waiting)

            # ─── GUI Overlay ───
            # Dashboard banner
            cv2.rectangle(frame, (10, 10), (360, 190), (0, 0, 0), -1)
            cv2.rectangle(frame, (10, 10), (360, 190), (0, 255, 0), 2)

            status_text = "DRY-RUN (NO ARM)" if dry_run else ("CONNECTED" if ser and ser.is_open else "DISCONNECTED")
            status_color = (0, 165, 255) if dry_run else ((0, 255, 0) if ser and ser.is_open else (0, 0, 255))
            
            cv2.putText(frame, f"STATUS: {status_text}", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
            
            # Show gesture status
            if kpts is not None:
                l_sh_y = kpts[5][1]
                l_wr_y = kpts[9][1]
                is_close = l_wr_y > 0 and l_sh_y > 0 and l_wr_y < l_sh_y
                gesture_text = "CLOSE Gripper (Hand Up)" if is_close else "OPEN Gripper (Hand Down)"
                gesture_color = (0, 255, 255) if is_close else (255, 255, 255)
                cv2.putText(frame, gesture_text, (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, gesture_color, 1)

            if active_angles:
                cv2.putText(frame, f"Base:     {math.degrees(active_angles['base']):6.1f} deg", (20, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.putText(frame, f"Shoulder: {math.degrees(active_angles['shoulder']):6.1f} deg", (20, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                cv2.putText(frame, f"Elbow:    {math.degrees(active_angles['elbow']):6.1f} deg", (20, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                gripper_percent = 100 if active_angles['hand'] < 1.5 else 0
                cv2.putText(frame, f"Gripper:  {gripper_percent:5d} % closed", (20, 155), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            else:
                cv2.putText(frame, "HUMAN ARM NOT DETECTED", (20, 115), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

            cv2.imshow("RoArm-M2-S Imitation Dashboard", frame)

            # Keyboard triggers
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("[INFO] Exiting Imitation Mode...")
                break
            elif key == ord('d'):
                dry_run = not dry_run
                print(f"[INFO] Dry-run toggled to: {dry_run}")
                if dry_run and ser:
                    ser.close()
                    ser = None
                elif not dry_run:
                    connect_serial()
            elif key == ord('c'):
                print("[INFO] Attempting port reconnection...")
                connect_serial()
            elif key == ord('h'):
                if not dry_run and ser and ser.is_open:
                    print("[INFO] Sending Home Position cmd...")
                    ser.write(json.dumps({"T": 100}).encode("utf-8") + b"\n")

    except KeyboardInterrupt:
        pass
    finally:
        # Emergency shutdown / light off
        if ser and ser.is_open:
            try:
                ser.write(json.dumps({"T": 114, "led": 0}).encode("utf-8") + b"\n")
                ser.close()
            except:
                pass
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Clean shutdown complete.")


if __name__ == "__main__":
    main()
