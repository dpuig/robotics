"""
arm_tools.py — Tool definitions and executors for the VLM robot agent.

Two responsibilities:
  1. SCHEMA  — a compact, human-readable spec injected into the VLM system prompt
               so the model knows exactly what commands are available.
  2. EXECUTOR — maps each tool name → actual RoArmController call.

Design rationale:
  - Uses a hybrid control vocabulary:
      * nudge()      — visual-feedback-friendly relative moves (coarse)
      * move_xyz()   — goal-directed Cartesian (when confident of position)
      * move_joints()— direct joint angles for known poses
  - Always exposes get_feedback() so the VLM can self-correct.
  - emergency_stop() always available.
"""

import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

from roarm_controller import RoArmController

# ─── Tool Schema (injected into system prompt) ───────────────────────────────
# Keep this concise — every token in the system prompt costs inference time.

TOOL_SCHEMA = """
## Available Tools

Output a JSON object with this structure:
{
  "scene": "<1-2 sentence description of what you see>",
  "reasoning": "<step-by-step plan>",
  "actions": [ <list of tool calls> ]
}

### Tool Reference

| Tool | Parameters | Description |
|------|-----------|-------------|
| get_feedback | — | Read current arm pose. Always call first if uncertain. |
| move_home | — | Safe home position. Use to reset before complex moves. |
| move_xyz | x, y, z, speed=0.25 | Cartesian goal (mm). X=forward, Y=left(+)/right(-), Z=up. |
| nudge | axis, direction, speed=8, duration_ms=500 | Relative move. axis: 0=X 1=Y 2=Z 3=pitch. direction: 1=increase 2=decrease |
| move_joints | base, shoulder, elbow, hand, speed=0 | All joints in radians simultaneously. |
| open_gripper | — | Release. Gripper angle ~3.14 rad. |
| close_gripper | strength=0.5 | Grasp. 0.0=gentle 1.0=max force. |
| light | on | Toggle LED. on: true/false |
| delay | ms | Wait N milliseconds. Use between sequential moves. |
| emergency_stop | — | Immediately cut all servo torque. Use if unsafe. |

### Joint Limits
- base:     ±1.57 rad  (±90°)
- shoulder: ±1.57 rad
- elbow:     0 to 3.14 rad
- hand:      0 to 3.14 rad (gripper)

### Coordinate Reference (arm at home)
- Arm reaches roughly 300mm forward (X), ±200mm sideways (Y), 0-400mm height (Z)
- Prefer nudge() when object position is visually uncertain
- Use move_xyz() for precise placement after visual confirmation

### Example — pick up object on the left
```json
{
  "scene": "Red cup visible at left side of frame, roughly arm's length away.",
  "reasoning": "1. Home to known state. 2. Rotate left via nudge. 3. Extend forward. 4. Lower. 5. Grasp.",
  "actions": [
    {"tool": "move_home"},
    {"tool": "open_gripper"},
    {"tool": "nudge", "axis": 1, "direction": 1, "speed": 10, "duration_ms": 600},
    {"tool": "move_xyz", "x": 200, "y": 60, "z": 80, "speed": 0.2},
    {"tool": "move_xyz", "x": 200, "y": 60, "z": 30, "speed": 0.15},
    {"tool": "close_gripper", "strength": 0.6},
    {"tool": "move_xyz", "x": 200, "y": 60, "z": 150, "speed": 0.2}
  ]
}
```
"""


# ─── Executor ────────────────────────────────────────────────────────────────

class ToolExecutor:
    """Maps tool names from VLM JSON output → actual RoArmController calls."""

    def __init__(self, arm: RoArmController):
        self._arm = arm

    def execute(self, action: dict) -> str:
        """Execute a single action dict. Returns a status string."""
        tool = action.get("tool")
        if not tool:
            return "[ERROR] Action missing 'tool' key"

        try:
            return self._dispatch(tool, action)
        except Exception as e:
            return f"[ERROR] {tool} failed: {e}"

    def _dispatch(self, tool: str, a: dict) -> str:
        arm = self._arm

        if tool == "get_feedback":
            fb = arm.get_feedback(timeout=3.0)
            return f"feedback: {fb}"

        elif tool == "move_home":
            arm.move_init()
            time.sleep(2.0)
            return "moved to home"

        elif tool == "move_xyz":
            arm.xyzt_goal_ctrl(
                x=float(a["x"]),
                y=float(a["y"]),
                z=float(a["z"]),
                t=float(a.get("t", 1.57)),
                spd=float(a.get("speed", 0.25)),
            )
            time.sleep(1.5)
            return f"moved to xyz({a['x']}, {a['y']}, {a['z']})"

        elif tool == "nudge":
            axis = int(a["axis"])
            direction = int(a["direction"])   # 1=increase, 2=decrease
            speed = int(a.get("speed", 8))
            duration_ms = int(a.get("duration_ms", 500))

            arm.constant_ctrl(m=1, axis=axis, cmd=direction, spd=speed)
            time.sleep(duration_ms / 1000.0)
            arm.constant_ctrl(m=1, axis=axis, cmd=0, spd=0)  # stop
            return f"nudged axis={axis} dir={direction} for {duration_ms}ms"

        elif tool == "move_joints":
            arm.joints_rad_ctrl(
                base=float(a.get("base", 0)),
                shoulder=float(a.get("shoulder", 0)),
                elbow=float(a.get("elbow", 1.57)),
                hand=float(a.get("hand", 3.14)),
                spd=int(a.get("speed", 0)),
                acc=10,
            )
            time.sleep(2.0)
            return f"moved joints to {a}"

        elif tool == "open_gripper":
            arm.hand_ctrl(cmd=3.14, spd=0, acc=10)
            time.sleep(0.8)
            return "gripper opened"

        elif tool == "close_gripper":
            strength = float(a.get("strength", 0.5))
            # Map 0.0-1.0 → 3.14 (open) → 1.2 (fully closed)
            angle = 3.14 - (strength * 1.94)
            arm.hand_ctrl(cmd=angle, spd=0, acc=10)
            time.sleep(0.8)
            return f"gripper closed (strength={strength})"

        elif tool == "light":
            on = bool(a.get("on", True))
            arm.light_ctrl(led=255 if on else 0)
            return f"light {'on' if on else 'off'}"

        elif tool == "delay":
            ms = int(a.get("ms", 500))
            time.sleep(ms / 1000.0)
            return f"waited {ms}ms"

        elif tool == "emergency_stop":
            arm.emergency_stop()
            return "EMERGENCY STOP — all torque released"

        else:
            return f"[WARN] Unknown tool: '{tool}' — skipped"
