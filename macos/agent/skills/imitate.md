# VLM Skill Card: Real-Time Human Arm Imitation (`imitate`)

Enable the USB camera to serve as high-speed visual eyes and mirror human arm movements in real-time.

---

## 1. Skill Reference
* **Action Identifier:** `imitate`
* **Execution Script:** `macos/imitate.py`
* **Activation Command:**
  ```bash
  macos/.venv/bin/python3 macos/imitate.py
  ```
* **Dry-Run mode (Simulated controls):**
  ```bash
  macos/.venv/bin/python3 macos/imitate.py --dry-run
  ```

---

## 2. Dynamic Human-to-Robot Kinematic Mapping

The script uses a standard webcam frame stream, feeds it into **Google MediaPipe Pose Landmark Estimation**, and computes joint angles using 3D geometric projections:

```mermaid
graph LR
    A[Human Pose Landmarks] --> B[Trigonometric Vectors]
    B --> C[Joint Angle Projection]
    C --> D[EMA Slew Filter]
    D --> E[ESP32 Serial Stream ~12Hz]
```

### 2.1 Elbow Extension (SK-05 Projection)
Computes the interior angle formed by the Vector from Elbow to Shoulder ($\vec{A}$) and Vector from Elbow to Wrist ($\vec{B}$):
$$\theta_{\text{elbow}} = \arccos\left(\frac{\vec{A} \cdot \vec{B}}{\|\vec{A}\| \|\vec{B}\|}\right)$$
This maps 1-to-1 to the elbow joint, ranging from `0.5` rad (folded forearm) to `3.14` rad (fully straight).

### 2.2 Base Pan Yaw
Calculates the horizontal displacement of the wrist relative to the shoulder ($\Delta x$), normalized by the tracked arm size:
$$\theta_{\text{base}} = -\arcsin\left(\frac{x_{\text{wrist}} - x_{\text{shoulder}}}{\text{arm\_length} \times 1.5}\right) \times 1.5$$
This maps human left/right arm swings directly to the `base` panning range `[-1.57, 1.57]` rad.

### 2.3 Shoulder Elevation Pitch
Calculates the elevation of the elbow relative to the shoulder vertically:
$$\theta_{\text{shoulder}} = \arcsin\left(\frac{y_{\text{shoulder}} - y_{\text{elbow}}}{\text{upper\_arm\_length}}\right) \times 1.3$$
Maps human up/down arm movements to the `shoulder` pitch range `[-1.57, 1.57]` rad.

### 2.4 Gripper Claw Aperture
Measures the distance between the wrist and index finger tip relative to the forearm size:
* **Open Palm:** When ratio $> 0.26$, claw is set to **`3.14` rad** (fully open).
* **Closed Fist:** When ratio $< 0.19$, claw clamps at **`1.25` rad** (firm grasp).

---

## 3. Operations & Safety Safeguards

1. **Dead Man's Switch:** If the user's arm joints are obscured or move out of the camera's frame, the command stream halts immediately, freezing the arm to prevent runaway actions.
2. **Slew Smoothing (EMA):** An Exponential Moving Average ($\alpha = 0.25$) is applied to filter out high-frequency human hand tremors or camera tracking noise, preventing mechanical servo wear.
3. **Key Bindings for Operator:**
   * `q`: Quit.
   * `d`: Toggle Dry-Run (simulate joint math on-screen without moving physical servos).
   * `c`: Attempt serial reconnection.
   * `h`: Safely retract arm back to `move_home` posture.
