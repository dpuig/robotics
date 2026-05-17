"""Interactive test script exercising multiple RoArmController SDK features."""

import sys
import time
from roarm_controller import RoArmController

PORT = "/dev/ttyUSB0"

def print_feedback(arm: RoArmController):
    fb = arm.get_feedback(timeout=3)
    if fb:
        print(f"  Pos:     x={fb.get('x', 0):.2f}  y={fb.get('y', 0):.2f}  z={fb.get('z', 0):.2f}")
        print(f"  Joints:  b={fb.get('b', 0):.2f}  s={fb.get('s', 0):.2f}  "
              f"e={fb.get('e', 0):.2f}  t={fb.get('t', 0):.2f}")
        print(f"  Torques: B={fb.get('torB', 0)}  S={fb.get('torS', 0)}  "
              f"E={fb.get('torE', 0)}  H={fb.get('torH', 0)}")
    else:
        print("  (no feedback received)")
    return fb

def main():
    port = sys.argv[1] if len(sys.argv) > 1 else PORT

    with RoArmController(port) as arm:
        # Suppress firmware debug output to keep serial clean
        arm.set_info_print(0)
        arm._debug_print = False
        print(f"Connected to {port}\n")

        # 1. Get initial pose
        print("=== 1. Current Pose ===")
        print_feedback(arm)

        # 2. Move to init position
        print("\n=== 2. Move to Init Position ===")
        arm.move_init()
        time.sleep(3)
        print_feedback(arm)

        # 3. Individual joint control (base rotate left 30°)
        print("\n=== 3. Single Joint: Base rotate (0.52 rad ≈ 30°) ===")
        arm.single_joint_ctrl(joint=1, rad=0.52, spd=500, acc=10)
        time.sleep(2)
        print_feedback(arm)

        # 4. Return base to center
        print("\n=== 4. Return base to center ===")
        arm.single_joint_ctrl(joint=1, rad=0.0, spd=500, acc=10)
        time.sleep(2)

        # 5. Cartesian control
        print("\n=== 5. Cartesian Move (x=250, y=0, z=200, t=3.14) ===")
        arm.xyzt_goal_ctrl(x=250, y=0, z=200, t=3.14, spd=0.25)
        time.sleep(3)
        print_feedback(arm)

        # 6. LED control
        print("\n=== 6. LED On (brightness=255) ===")
        arm.light_ctrl(led=255)
        time.sleep(1)
        print("  LED on.")

        print("  LED Off...")
        arm.light_ctrl(led=0)
        time.sleep(0.5)

        # 7. Torque lock toggle
        print("\n=== 7. Torque Lock Off (servos release) ===")
        arm.torque_ctrl(cmd=0)
        time.sleep(2)
        print("  Torque released. You can manually move the arm.")

        print("  Re-engaging torque...")
        arm.torque_ctrl(cmd=1)
        time.sleep(1)

        # 8. Back to init
        print("\n=== 8. Return to Init ===")
        arm.move_init()
        time.sleep(3)
        print_feedback(arm)

        print("\n=== All tests complete ===")

if __name__ == "__main__":
    main()
