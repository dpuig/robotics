# VLM Skill Card: Relative Visual Nudging (`nudge`)

Make a small, controlled incremental movement in a single axis direction. Highly recommended for visual feedback loops.

---

## 1. Skill Reference
* **Action Identifier:** `nudge`
* **JSON Schema:**
  ```json
  {
    "tool": "nudge",
    "axis": 1,
    "direction": 1,
    "speed": 8,
    "duration_ms": 500
  }
  ```
* **ESP32 Underlying Command:** Uses constant velocity mode `{"T": 123, "m": 1, "axis": axis, "cmd": direction, "spd": speed}` followed by a delay, then a stop command `{"T": 123, "m": 1, "axis": axis, "cmd": 0, "spd": 0}`.

---

## 2. Key Parameter & Kinematic Insights

| Parameter | Type | Valid Range | Meaning | Settle Coordinates |
|---|---|---|---|---|
| `axis` | int | `[0, 1, 2, 3]` | Motion Dimension | `0` = X (depth), `1` = Y (side), `2` = Z (vertical), `3` = T (hand pitch) |
| `direction` | int | `[1, 2]` | Command Direction | `1` = Increase (+), `2` = Decrease (-) |
| `speed` | int | `[1, 20]` | Slew rate speed | `8` is standard, `5` is slow/precise, `15` is fast |
| `duration_ms` | int | `[100, 5000]` ms | Settle time duration | `500` ms is default (standard visual nudge step) |

### Physical Coordinate Directions for Nudge:
* **Axis 0 (X):** `direction 1` = extend forward, `direction 2` = retract backward.
* **Axis 1 (Y):** `direction 1` = shift left, `direction 2` = shift right.
* **Axis 2 (Z):** `direction 1` = shift upward, `direction 2` = shift downward.
* **Axis 3 (T):** `direction 1` = pitch wrist up, `direction 2` = pitch wrist down.

---

## 3. Best Practices & VLM Guidelines

### Why Nudging is Best
Webcam images can suffer from lens distortion, and depth projection is often non-linear. Calculating absolute Cartesian millimeters is error-prone. By contrast, **relative nudging** is extremely robust. It mimics human motor control:
1. Observe the target object on the camera feed.
2. If the object is to the left of the gripper, send `{"tool": "nudge", "axis": 1, "direction": 1, "duration_ms": 400}` (nudge left).
3. Capture a new frame and check if the target is now centered in the claw.
4. Repeat or adjust as needed.

### Safety Notes
* Always use moderate durations (e.g. `400ms` to `800ms`) to avoid nudging too far and colliding with objects or the table.
