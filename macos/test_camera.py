import cv2
import sys
import time

def main():
    print("Opening webcam...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Camera index 0 failed, trying camera index 1...")
        cap = cv2.VideoCapture(1)
        
    if not cap.isOpened():
        print("\n[ERROR] Could not open any camera.")
        print("Please check your macOS Camera privacy permissions:")
        print("1. Go to System Settings -> Privacy & Security -> Camera.")
        print("2. Ensure your terminal app, IDE, or Python has Camera access enabled.")
        sys.exit(1)

    print("Camera opened successfully. Flushing buffer...")
    # Warm up camera
    for _ in range(5):
        cap.read()
        time.sleep(0.1)

    ret, frame = cap.read()
    if ret:
        print("Frame captured successfully!")
        cv2.imwrite("camera_test.jpg", frame)
        print("Saved test image to: camera_test.jpg")
    else:
        print("[ERROR] Could not read frame from camera.")
        
    cap.release()

if __name__ == "__main__":
    main()
