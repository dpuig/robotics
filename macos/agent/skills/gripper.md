# VLM Skill Card: End-of-Arm Tool Gripper Manipulation (`open_gripper` / `close_gripper`)

Open or close the robotic claw to grasp or release target objects.

---

## 1. Skill Reference
* **Action Identifier:** `open_gripper` / `close_gripper`
* **JSON Schema:**
  ```json
  { "tool": "open_gripper" }
  ```
  ```json
  {
    "tool": "close_gripper",
    "strength": 0.5
  }
  ```
* **ESP32 Underlying Command:** `{"T": 106, "cmd": angle, "spd": 0, "acc": 10}`

---

## 2. Key Parameter & Kinematic Insights

### `open_gripper`
* Moves the gripper servo to its fully opened limit of **`3.14` rad** (`180°`).
* **Visual Verification:** Gripper claws are fully spread wide, providing maximum clearing width.

### `close_gripper`
* Parameters: `strength` (`[0.0, 1.0]`).
* Maps `strength` to joint space angle via: `angle = 3.14 - (strength * 1.94)`.
* **Physics / Grasp Profile:**
  * `strength = 0.0` translates to `3.14` rad (claw open / no grasp).
  * `strength = 0.5` translates to `2.17` rad (standard soft grasp / default).
  * `strength = 1.0` translates to `1.20` rad (maximum force tight grasp).

---

## 3. Best Practices & VLM Guidelines

### Grasp Safety Guidelines
* **Match Strength to Object Rigidity:**
  * **Soft/Deformable Objects** (paper cups, cardboard boxes, plastic cups) must use low strength (**`0.2` to `0.4`**) to prevent crushing them.
  * **Solid/Heavy Objects** (screws, wooden blocks, metal tools, glass jars) should use higher strength (**`0.6` to `0.9`**) to prevent slippage.
* **Open Gripper First:** Always execute an `open_gripper` action *before* descending into coordinates to pick up an object. This prevents the closed claws from knocking the target over during the downward approach.
