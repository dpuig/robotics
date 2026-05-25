# VLM Skill Card: Joint-Space Angular Kinematics (`move_joints`)

Control all 4 joints simultaneously by specifying exact joint-space radian angles.

---

## 1. Skill Reference
* **Action Identifier:** `move_joints`
* **JSON Schema:**
  ```json
  {
    "tool": "move_joints",
    "base": 0.0,
    "shoulder": 0.0,
    "elbow": 1.57,
    "hand": 3.14,
    "speed": 0
  }
  ```
* **ESP32 Underlying Command:** `{"T": 102, "base": base, "shoulder": shoulder, "elbow": elbow, "hand": hand, "spd": speed, "acc": 10}`

---

## 2. Key Parameter & Kinematic Insights

| Parameter | Type | Valid Range | Physical Angle Equivalent | Motion Effect |
|---|---|---|---|---|
| `base` | float | `[-1.57, 1.57]` | `-90°` (Right) to `+90°` (Left) | Rotates the entire arm base left/right |
| `shoulder` | float | `[-1.57, 1.57]` | `-90°` to `+90°` | Tilts the main arm segment forward/backward |
| `elbow` | float | `[0.0, 3.14]` | `0°` (Closed) to `180°` (Fully Open) | Extends/flexes the forearm segment |
| `hand` | float | `[0.0, 3.14]` | `0.0` (Claw closed) to `3.14` (Claw open) | Adjusts pitch / gripper aperture |
| `speed` | int | `[0, 100]` | `0` = default speed, `100` = max | Sets movement interpolation speed |

---

## 3. Best Practices & VLM Guidelines

### When to Use
1. **Choreographies & Poses:** Perfect for waving, bowing, pointing, or lifting motions where exact coordinates don't matter, but joint repeatability does.
2. **Known Static Poses:** If you have predefined postures (e.g. looking down, leaning left), use `move_joints` to transition reliably.

### Kinematics Safety Notes
* **Collision Limits:** Avoid setting combinations like `shoulder=1.57` and `elbow=0.0` which will force the arm down hard into the table.
* **Torque Load:** When shoulder and elbow are both fully extended, they experience maximum gravitational torque load. Use moderate speeds to prevent joint slippage.
