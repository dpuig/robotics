# Waveshare RoArm-M2-S — VLM Skill Catalog

This catalog outlines all possible physical and mathematical movements of the **Waveshare RoArm-M2-S** 4-DoF robotic arm under an **Eye-in-Hand camera configuration** (webcam mounted directly on the gripper, looking downward). Each capability is formalized as a distinct "VLM Skill" with precise parameters, coordinate mathematics, physical implications, and feedback loops.

---

## 1. Physical and Coordinate System Anatomy

The RoArm-M2-S operates under two primary movement spaces: **Cartesian Space** (coordinates in mm) and **Joint Space** (angles in radians).

```mermaid
graph TD
    A[RoArm-M2-S Arm Controller] --> B[Cartesian Space: mm]
    A --> C[Joint Space: Radians]
    B --> D[X: Forward extension 0 to 320mm]
    B --> E[Y: Sideways translation -220 to 220mm]
    B --> F[Z: Vertical height -50 to 420mm]
    C --> G[Base servo: -1.57 to 1.57 rad]
    C --> H[Shoulder servo: -1.57 to 1.57 rad]
    C --> I[Elbow servo: 0 to 3.14 rad]
    C --> J[Hand gripper servo: 0 to 3.14 rad]
```

### 1.1 Eye-in-Hand Camera Coordinates vs. Robot Motion
Because the camera is mounted on the gripper looking down, screen coordinate displacements map directly to robot movements:
* **Target in Upper Frame (further out):** Nudge X forward (+ / direction 1) to align.
* **Target in Lower Frame (closer to base):** Nudge X backward (- / direction 2) to align.
* **Target in Left Frame:** Nudge Y left (+ / direction 1) to align.
* **Target in Right Frame:** Nudge Y right (- / direction 2) to align.
* **Centered Target:** Descend Z downward (- / direction 2) to prepare to grasp.

### 1.2 Joint Space Angular Anatomy
* **Base Servo (`b`):** Left-right base pan rotation. range is **`[-1.57, 1.57]` rad** (`[-90°, 90°]`).
* **Shoulder Servo (`s`):** Main forward/backward leverage. range is **`[-1.57, 1.57]` rad**.
* **Elbow Servo (`e`):** Elbow reach extension. range is **`[0.0, 3.14]` rad** (`[0°, 180°]`).
* **Hand / Gripper Servo (`t`):** Rotation/pitch of end-effector and gripper closing angle. range is **`[0.0, 3.14]` rad**.

---

## 2. VLM Motion Skill Catalog

The control brain can issue actions choosing from 7 primary motion skills:

| Skill ID | Tool Name | Math / Param Space | Ideal Use Case | Visual Feedback Loop Check |
|---|---|---|---|---|
| **SK-01** | `get_feedback` | None | Read current spatial position before acting | Compare coordinates return values with expected states. |
| **SK-02** | `move_home` | None | Reset to safe posture, clear singularities | Arm stands upright at $[X=308, Y=4, Z=238]$ mm. |
| **SK-03** | `nudge` | `axis` (0=X, 1=Y, 2=Z), `direction` (1=inc, 2=dec) | Relative visual correction & centering | Check if target object moves closer to image center. |
| **SK-04** | `move_xyz` | `x` (mm), `y` (mm), `z` (mm), `speed` | Precise coordinate approach | Verify gripper matches 3D target coordinates visually. |
| **SK-05** | `move_joints` | `base`, `shoulder`, `elbow`, `hand` (rad) | Choreographed or highly repeatable poses | Joints settle at exact target angles. |
| **SK-06** | `open_gripper` | None | Release grasped items, prepare to grab | Verify claw fingers are physically extended. |
| **SK-07** | `close_gripper`| `strength` (`[0.0, 1.0]`) | Grasping/clamping objects securely | Verify target item is locked in fingers without slipping. |

---

## 3. High-Fidelity Skill Guidelines

### SK-01: Spatial Pose Assessment (`get_feedback`)
* **Underlying API:** `T:105`
* **When to use:** Crucial at the start of any conversation or sequence. Use to read coordinates and joint states to self-correct positioning.
* **Physics Check:** Returns torque indicators (`torB`, `torS`, `torE`, `torH`) which can show if a motor is experiencing physical resistance.

### SK-02: Home Calibration (`move_home`)
* **Underlying API:** `T:100` (runs ESP32 `move_init`)
* **When to use:** Before starting any picking task, and immediately after releasing an object. 
* **Safety note:** Prevents physical collisions with the table because it lifts joints upward first.

### SK-03: Relative Visual Nudging (`nudge`)
* **Underlying API:** `T:123` (Constant speed move for `duration_ms` then halt)
* **Parameters:**
  * `axis`: `0` (forward/back), `1` (left/right), `2` (up/down).
  * `direction`: `1` (increase: forward, left, up), `2` (decrease: backward, right, down).
  * `speed`: range `[1, 20]` (default is `8`).
  * `duration_ms`: time of active motion, range `[100, 5000]` ms (default `500`).
* **Why it's preferred:** Camera perspective suffers from radial distortion and depth ambiguity. `nudge` allows the VLM to make small, incremental, closed-loop corrections based on what it sees frame-by-frame.

### SK-04: Cartesian Spatial Reach (`move_xyz`)
* **Underlying API:** `T:104` (Bezier-interpolated path coordinate goal)
* **Parameters:** `x` `[0..320]`, `y` `[-220..220]`, `z` `[-50..420]` mm.
* **Math Note:** The arm uses inverse kinematics (IK) on the ESP32. Avoid extreme bounds (e.g. $X=320, Y=220, Z=-50$) which cause physical reach issues or mathematical singularities. 
* **VLM Advice:** Keep $Z$ height high (e.g. $Z \ge 80$) during coordinate movements, and only descend ($Z \le 40$) when directly over target object.

### SK-05: Direct Joint Angle Control (`move_joints`)
* **Underlying API:** `T:102` (Joint radians)
* **Parameters:** `base` `[-1.57..1.57]`, `shoulder` `[-1.57..1.57]`, `elbow` `[0.0..3.14]`, `hand` `[0.0..3.14]`.
* **When to use:** Perfect for repeating precise choreographies (waving, bowing, or specific home profiles) that do not depend on visual feedback coordinates.

### SK-06 & SK-07: End-of-Arm Tool Gripper Manipulation (`open_gripper` / `close_gripper`)
* **Underlying API:** `T:106` (controls hand/gripper angle)
* **Gripper Mechanics:**
  * Open command corresponds to hand angle `3.14` rad (claw open wide).
  * Close command translates `strength` value to target angle: `angle = 3.14 - (strength * 1.94)`. 
  * A strength of `1.0` sets gripper angle to `1.2` rad (fully closed/maximum grasp).
  * Soft/fragile items (like paper cups) should use lower strength (`0.3` to `0.5`). Heavy/rigid items (like tools or plastic bottles) should use higher strength (`0.7` to `1.0`).
