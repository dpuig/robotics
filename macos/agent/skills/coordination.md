# VLM Skill Card: Illumination, Delay, and Safety Coordination (`light` / `delay` / `emergency_stop`)

Manage physical safety, coordinate sequential movements, and adjust environment lighting.

---

## 1. Skill Reference

### `light`
* **JSON Schema:** `{ "tool": "light", "on": true }`
* **ESP32 Underlying Command:** `{"T": 114, "led": 255}` (on) / `{"T": 114, "led": 0}` (off).
* **Purpose:** Toggle the built-in white LED flashlight mounted on the arm's hand/gripper assembly.

### `delay`
* **JSON Schema:** `{ "tool": "delay", "ms": 500 }`
* **Underlying Action:** Pauses python execution on the host machine for `ms` milliseconds. Range `[100, 10000]` ms.
* **Purpose:** Introduce a wait step to allow physical joint transitions or vibrations to settle before starting the next motion.

### `emergency_stop`
* **JSON Schema:** `{ "tool": "emergency_stop" }`
* **ESP32 Underlying Command:** `{"T": 0}`
* **Purpose:** Immediately release all servo torques for 10 seconds.
* **Warning:** The arm will physically drop/collapse under gravity if this is triggered while the joints are elevated.

---

## 2. Best Practices & VLM Guidelines

### LED Flashlight (`light`)
* Use to illuminate the workspace if the camera feed is dark or shadows prevent clear detection of target items.
* Can be flashed as a status indicator (e.g. flash 3 times) to signal task completion.

### Settle Delays (`delay`)
* Robotic arms suffer from minor inertial vibrations when accelerating/decelerating heavy joints.
* Inserting a `{"tool": "delay", "ms": 500}` after a rapid Cartesian move allows the camera image to stabilize before the next frame is captured, avoiding blurry frames that can throw off the vision model.

### Emergency Cutout (`emergency_stop`)
* If the task instruction is physically impossible, violates boundary conditions, or risks hardware damage (e.g., "ram the table"), the VLM must output `emergency_stop` immediately to protect the hardware.
