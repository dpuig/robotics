"""
safety.py — Command validation layer for the VLM robot agent.

All VLM-generated action sequences pass through here before execution.
Prevents out-of-range values, excessive speeds, and malformed commands.
"""

from dataclasses import dataclass
from typing import Any

# ─── Joint limits (radians) ──────────────────────────────────────────────────

JOINT_LIMITS = {
    "base":     (-1.57, 1.57),
    "shoulder": (-1.57, 1.57),
    "elbow":    (0.0,   3.14),
    "hand":     (0.0,   3.14),
}

# ─── Speed limits ────────────────────────────────────────────────────────────

MAX_XYZ_SPEED    = 0.5    # m/s equivalent for xyzt_goal_ctrl
MAX_NUDGE_SPEED  = 20     # max for constant_ctrl
MIN_NUDGE_SPEED  = 1

# ─── Cartesian workspace limits (mm) ─────────────────────────────────────────

XYZ_LIMITS = {
    "x": (0, 320),
    "y": (-220, 220),
    "z": (-50, 420),
}

# ─── Known good tools ────────────────────────────────────────────────────────

VALID_TOOLS = {
    "get_feedback", "move_home", "move_xyz", "nudge",
    "move_joints", "open_gripper", "close_gripper",
    "light", "delay", "emergency_stop",
}


@dataclass
class ValidationResult:
    ok: bool
    action: dict          # potentially corrected action
    warnings: list[str]   # non-fatal issues (clamped values etc.)
    errors: list[str]     # fatal issues (action should be skipped)


def validate_action(action: dict[str, Any]) -> ValidationResult:
    """Validate and sanitize a single action dict. Returns corrected action + report."""
    warnings: list[str] = []
    errors:   list[str] = []
    action = dict(action)  # don't mutate caller's dict

    tool = action.get("tool", "")

    if tool not in VALID_TOOLS:
        errors.append(f"Unknown tool '{tool}'")
        return ValidationResult(ok=False, action=action, warnings=warnings, errors=errors)

    # ── move_xyz ─────────────────────────────────────────────────────────────
    if tool == "move_xyz":
        for ax in ("x", "y", "z"):
            if ax not in action:
                errors.append(f"move_xyz missing required param '{ax}'")
                continue
            lo, hi = XYZ_LIMITS[ax]
            val = float(action[ax])
            if val < lo or val > hi:
                clamped = max(lo, min(hi, val))
                warnings.append(f"move_xyz.{ax}={val} out of range [{lo},{hi}] → clamped to {clamped}")
                action[ax] = clamped

        speed = float(action.get("speed", 0.25))
        if speed > MAX_XYZ_SPEED:
            warnings.append(f"move_xyz.speed={speed} > max {MAX_XYZ_SPEED} → clamped")
            action["speed"] = MAX_XYZ_SPEED

    # ── move_joints ──────────────────────────────────────────────────────────
    elif tool == "move_joints":
        for joint, (lo, hi) in JOINT_LIMITS.items():
            if joint not in action:
                continue
            val = float(action[joint])
            if val < lo or val > hi:
                clamped = max(lo, min(hi, val))
                warnings.append(f"move_joints.{joint}={val:.3f} out of [{lo},{hi}] → clamped to {clamped:.3f}")
                action[joint] = clamped

    # ── nudge ────────────────────────────────────────────────────────────────
    elif tool == "nudge":
        axis = action.get("axis")
        if axis not in (0, 1, 2, 3):
            errors.append(f"nudge.axis={axis} invalid (must be 0-3)")

        direction = action.get("direction")
        if direction not in (1, 2):
            errors.append(f"nudge.direction={direction} invalid (must be 1 or 2)")

        speed = int(action.get("speed", 8))
        if speed > MAX_NUDGE_SPEED:
            warnings.append(f"nudge.speed={speed} > max {MAX_NUDGE_SPEED} → clamped")
            action["speed"] = MAX_NUDGE_SPEED
        elif speed < MIN_NUDGE_SPEED:
            action["speed"] = MIN_NUDGE_SPEED

        duration_ms = int(action.get("duration_ms", 500))
        if duration_ms > 5000:
            warnings.append(f"nudge.duration_ms={duration_ms} > 5000 → clamped")
            action["duration_ms"] = 5000

    # ── close_gripper ────────────────────────────────────────────────────────
    elif tool == "close_gripper":
        strength = float(action.get("strength", 0.5))
        if not 0.0 <= strength <= 1.0:
            clamped = max(0.0, min(1.0, strength))
            warnings.append(f"close_gripper.strength={strength} → clamped to {clamped}")
            action["strength"] = clamped

    # ── delay ────────────────────────────────────────────────────────────────
    elif tool == "delay":
        ms = int(action.get("ms", 500))
        if ms > 10_000:
            warnings.append(f"delay.ms={ms} > 10000 → clamped")
            action["ms"] = 10_000

    ok = len(errors) == 0
    return ValidationResult(ok=ok, action=action, warnings=warnings, errors=errors)


def validate_sequence(actions: list[dict]) -> tuple[list[dict], list[str]]:
    """
    Validate a full action sequence. Returns (safe_actions, all_warnings).
    Skips invalid actions, preserves safe ones.
    """
    safe_actions: list[dict] = []
    all_warnings: list[str]  = []

    for i, action in enumerate(actions):
        result = validate_action(action)
        prefix = f"Action[{i}] {action.get('tool', '?')}"

        for w in result.warnings:
            msg = f"{prefix}: {w}"
            all_warnings.append(msg)

        if result.ok:
            safe_actions.append(result.action)
        else:
            for e in result.errors:
                all_warnings.append(f"{prefix} SKIPPED — {e}")

    return safe_actions, all_warnings
