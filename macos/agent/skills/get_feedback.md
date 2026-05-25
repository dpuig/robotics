# VLM Skill Card: Pose Assessment (`get_feedback`)

Read current spatial position, joint coordinates, torques, and operating voltage.

---

## 1. Skill Reference
* **Action Identifier:** `get_feedback`
* **JSON Schema:**
  ```json
  { "tool": "get_feedback" }
  ```
* **ESP32 Underlying Command:** `{"T": 105}`
* **Response format:**
  ```json
  {"T":1051,"x":307.94,"y":3.77,"z":238.36,"b":0.012,"s":-0.009,"e":1.569,"t":3.143,"torB":-40,"torS":-32,"torE":0,"torH":20,"v":1211}
  ```

---

## 2. Key Parameter & Kinematic Insights

| Key | Description | Unit | Range / Reference |
|---|---|---|---|
| `x` | Cartesian distance forward | mm | `0` to `320` mm |
| `y` | Cartesian distance left(+)/right(-) | mm | `-220` to `220` mm |
| `z` | Cartesian distance up(+)/down(-) | mm | `-50` to `420` mm |
| `b` | Base joint angle | radians | `-1.57` to `1.57` rad |
| `s` | Shoulder joint angle | radians | `-1.57` to `1.57` rad |
| `e` | Elbow joint angle | radians | `0.0` to `3.14` rad |
| `t` | Hand / Gripper joint angle | radians | `0.0` to `3.14` rad |
| `v` | Input voltage | mV | ~`1200` (`12.0V` to `12.6V`) |

---

## 3. Best Practices & VLM Guidelines

### When to Call
1. **At boot time / session start:** Always run this tool first to establish the arm's physical baseline.
2. **When unsure of position:** If a series of Cartesian movements fails or errors out, request feedback to check the actual joint limits.
3. **Collision safety check:** Read torques (`torB`, `torS`, `torE`, `torH`). If values are excessively high or close to maximum torque, the arm might be colliding with an obstacle.

### Visual Feedback Loop
* Compare the returns in `x`, `y`, `z` with the visual location of the end-effector in the webcam frame to calibrate depth perspective.
