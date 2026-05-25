# VLM Skill Card: Cartesian Spatial Reach (`move_xyz`)

Extend and position the end-effector to an exact 3D coordinate point in millimeters.

---

## 1. Skill Reference
* **Action Identifier:** `move_xyz`
* **JSON Schema:**
  ```json
  {
    "tool": "move_xyz",
    "x": 200.0,
    "y": 0.0,
    "z": 80.0,
    "speed": 0.25
  }
  ```
* **ESP32 Underlying Command:** `{"T": 104, "x": x, "y": y, "z": z, "t": 1.57, "spd": speed}`

---

## 2. Key Parameter & Kinematic Insights

| Parameter | Type | Valid Range | Physical Axis Meaning | Settle Coordinates |
|---|---|---|---|---|
| `x` | float | `[0, 320]` mm | Depth/reach extension | `0` = retracted base, `320` = full forward extension |
| `y` | float | `[-220, 220]` mm | Side translation | Positive is Left, Negative is Right |
| `z` | float | `[-50, 420]` mm | Vertical altitude | Positive is Above table, Negative is Below table edge |
| `speed` | float | `[0.05, 0.5]` m/s | Slew speed | `0.25` is standard, `0.05` for precise slow approach |

---

## 3. Best Practices & VLM Guidelines

### Guidelines for Visual Placement
* **The "Approach and Hover" Strategy:** Never move the arm directly from a distant position (like home) to the floor coordinates of a target. First, execute a `move_xyz` to **hover** directly above the target (e.g. $Z = 80$ to $120$ mm). Once aligned, perform a small descent (e.g. $Z = 30$ mm).
* **Inverse Kinematics Singularities:** Avoid combinations near the maximum outer boundary (e.g., $X=320$ mm combined with $Y=220$ mm), as the arm's physical structure cannot reach them, resulting in IK calculation failures on the controller board.

### Visual Feedback Loop
* **Depth Calibration:** Use the fixed camera feed to verify alignment. Because depth (X) is harder to judge than width (Y), prioritize hovering first to verify position.
