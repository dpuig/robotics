# VLM Skill Card: Home Reset & Calibration (`move_home`)

Reset the robotic arm to its default upright initialized posture.

---

## 1. Skill Reference
* **Action Identifier:** `move_home`
* **JSON Schema:**
  ```json
  { "tool": "move_home" }
  ```
* **ESP32 Underlying Command:** `{"T": 100}`

---

## 2. Spatial Settle Coordinates

When the `move_home` command executes, the arm moves all joints simultaneously to reach the following posture:
* **Cartesian coordinates:** $X \approx 308$ mm, $Y \approx 4$ mm, $Z \approx 238$ mm
* **Joint angles:** $\text{Base} \approx 0.0$ rad, $\text{Shoulder} \approx 0.0$ rad, $\text{Elbow} \approx 1.57$ rad, $\text{Hand} \approx 3.14$ rad

---

## 3. Best Practices & VLM Guidelines

### When to Call
1. **Pre-Task Setup:** Always output `move_home` as the very first step of any complex picking or placing mission.
2. **Post-Task Settle:** Call after placing or dropping an object to retract the arm into a stable, non-obstructive posture.
3. **Singularity Recovery:** If the arm gets stuck in an awkward angle or suffers inverse kinematics failure during `move_xyz`, calling `move_home` resets the mathematical solver.

### Physics & Safety Check
* **Clearance:** Lifts the arm's elbow and end-effector up and away from the table surface. This is the safest transition movement to avoid hitting objects lying on the surface.
