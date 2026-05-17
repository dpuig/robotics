"""Test basic RoArm-M2-S movement over USB serial using the RoArmController SDK."""

import sys
import time
from roarm_controller import RoArmController

PORT = "/dev/ttyUSB0"

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else PORT

    try:
        with RoArmController(port) as arm:
            print(f"Connected to {port}")

            # Request current pose
            print("\n--- Current Pose ---")
            feedback = arm.get_feedback()
            if feedback:
                print(f"  Position: x={feedback.get('x', '?'):.2f}, "
                      f"y={feedback.get('y', '?'):.2f}, "
                      f"z={feedback.get('z', '?'):.2f}")
                print(f"  Joints:   base={feedback.get('b', '?'):.2f}, "
                      f"shoulder={feedback.get('s', '?'):.2f}, "
                      f"elbow={feedback.get('e', '?'):.2f}, "
                      f"hand={feedback.get('t', '?'):.2f}")
            else:
                print("  No feedback received.")

            time.sleep(0.5)

            # Send move command
            print("\n--- Sending Move Command ---")
            print("  Moving: base=0, shoulder=0, elbow=0, hand=3.14")
            arm.joints_rad_ctrl(base=0.0, shoulder=0.0, elbow=0.0, hand=3.14, spd=0, acc=10)
            time.sleep(2)

            print("\nDone.")

    except serial.serialutil.SerialException as e:
        print(f"Serial error: {e}")
        print(f"Is the arm connected via USB? Check: ls /dev/ttyUSB*")
        sys.exit(1)
