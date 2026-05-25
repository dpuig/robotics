#!/usr/bin/env python3
"""
agent.py — VLM Robot Agent for RoArm-M2-S on macOS.

Uses qwen2.5-vl:7b (or 32b) via Ollama as the vision-language brain.
Captures webcam frames → sends to VLM → executes JSON arm commands.

Modes:
  python3 agent.py "pick up the red cup"      # single task
  python3 agent.py --interactive              # REPL: type tasks, arm executes
  python3 agent.py --dry-run "wave"           # parse + print, no execution
  python3 agent.py --confirm "move left"      # ask before each action
  python3 agent.py --watch "track the cup"    # continuous autonomous loop

Port resolution:
  1. ROARM_PORT env var
  2. Auto-detect CP210x (find_port.py)

Model:
  Default: qwen2.5-vl:7b
  Override: ROARM_VLM_MODEL=qwen2.5-vl:32b python3 agent.py ...
"""

import os
import sys
import cv2
import json
import time
import base64
import argparse
import textwrap

import ollama

# ── Path setup ────────────────────────────────────────────────────────────────

AGENT_DIR  = os.path.dirname(os.path.abspath(__file__))
MACOS_DIR  = os.path.dirname(AGENT_DIR)
ROOT_DIR   = os.path.dirname(MACOS_DIR)

sys.path.insert(0, AGENT_DIR)   # arm_tools, prompt, safety
sys.path.insert(0, MACOS_DIR)   # find_port
sys.path.insert(0, ROOT_DIR)    # roarm_controller

from roarm_controller import RoArmController
from find_port import find_roarm_port
from arm_tools import ToolExecutor
from prompt import build_system_prompt, build_user_message
from safety import validate_sequence

# ── Config ───────────────────────────────────────────────────────────────────

BAUDRATE  = 115200
VLM_MODEL = os.environ.get("ROARM_VLM_MODEL", "qwen2.5-vl:7b")
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# ── ANSI colors (skip on non-TTY) ────────────────────────────────────────────
_TTY = sys.stdout.isatty()
def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _TTY else text

BOLD  = lambda t: _c("1", t)
DIM   = lambda t: _c("2", t)
GREEN = lambda t: _c("32", t)
CYAN  = lambda t: _c("36", t)
YELLOW= lambda t: _c("33", t)
RED   = lambda t: _c("31", t)


# ── Port resolution ───────────────────────────────────────────────────────────

def resolve_port() -> str | None:
    env_port = os.environ.get("ROARM_PORT")
    if env_port:
        return env_port
    return find_roarm_port()


# ── Webcam ────────────────────────────────────────────────────────────────────

def open_camera() -> cv2.VideoCapture:
    for idx in (0, 1, 2):
        cap = cv2.VideoCapture(idx)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            print(DIM(f"  Camera opened at index {idx}"))
            return cap
    print(RED("[ERROR] Could not open any webcam."))
    print("  Check System Settings → Privacy & Security → Camera")
    sys.exit(1)


def capture_frame(cap: cv2.VideoCapture) -> tuple[bool, bytes]:
    """Capture a frame and return (success, jpeg_bytes)."""
    # Read a few frames to flush camera buffer (avoid stale frames)
    for _ in range(3):
        cap.read()
    ret, frame = cap.read()
    if not ret:
        return False, b""
    _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return True, buf.tobytes()


def frame_to_b64(jpeg_bytes: bytes) -> str:
    return base64.b64encode(jpeg_bytes).decode("utf-8")


# ── VLM inference ────────────────────────────────────────────────────────────

def infer(task: str, jpeg_bytes: bytes, feedback: dict | None) -> dict:
    """Send image + task to VLM, return parsed JSON response."""
    system_prompt = build_system_prompt()
    user_text = build_user_message(task, feedback)

    print(DIM(f"  Calling {VLM_MODEL} via Ollama..."))
    t0 = time.time()

    response = ollama.chat(
        model=VLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": user_text,
                "images": [frame_to_b64(jpeg_bytes)],
            },
        ],
        options={"temperature": 0.1},   # low temp for deterministic commands
    )

    elapsed = time.time() - t0
    raw = response["message"]["content"]
    print(DIM(f"  VLM responded in {elapsed:.1f}s"))

    return _parse_response(raw)


def _parse_response(raw: str) -> dict:
    """Extract JSON from VLM response. Handles markdown code fences."""
    text = raw.strip()

    # Strip ```json ... ``` fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        # Drop first and last fence lines
        inner = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        text = inner.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in response
        start = text.find("{")
        end   = text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass

    print(RED("[WARN] Could not parse VLM response as JSON. Raw output:"))
    print(DIM(textwrap.indent(raw, "  ")))
    return {"scene": "", "reasoning": "Parse error", "actions": []}


# ── Display helpers ───────────────────────────────────────────────────────────

def print_response(data: dict):
    scene = data.get("scene", "")
    reasoning = data.get("reasoning", "")
    actions = data.get("actions", [])

    print()
    print(BOLD("── Scene ─────────────────────────────"))
    print(f"  {scene}")
    print()
    print(BOLD("── Reasoning ─────────────────────────"))
    for line in reasoning.splitlines():
        print(f"  {line}")
    print()
    print(BOLD(f"── Actions ({len(actions)}) ──────────────────────"))
    for i, a in enumerate(actions):
        tool = a.get("tool", "?")
        params = {k: v for k, v in a.items() if k != "tool"}
        param_str = "  " + json.dumps(params) if params else ""
        print(f"  [{i+1}] {CYAN(tool)}{DIM(param_str)}")
    print()


# ── Execution ────────────────────────────────────────────────────────────────

def execute_sequence(
    actions: list[dict],
    executor: ToolExecutor,
    dry_run: bool,
    confirm: bool,
) -> None:
    safe_actions, warnings = validate_sequence(actions)

    if warnings:
        print(YELLOW("── Safety warnings ───────────────────"))
        for w in warnings:
            print(f"  {YELLOW('!')} {w}")
        print()

    if not safe_actions:
        print(RED("  No safe actions to execute."))
        return

    if dry_run:
        print(DIM("  [dry-run] Would execute:"))
        for a in safe_actions:
            print(DIM(f"    {json.dumps(a)}"))
        return

    for i, action in enumerate(safe_actions):
        tool = action.get("tool", "?")
        params = {k: v for k, v in action.items() if k != "tool"}
        label = f"[{i+1}/{len(safe_actions)}] {tool}"
        if params:
            label += f"  {json.dumps(params)}"

        if confirm:
            resp = input(f"  {label}  → execute? [Y/n] ").strip().lower()
            if resp == "n":
                print(DIM("  skipped"))
                continue

        print(f"  {GREEN('▶')} {label}")
        result = executor.execute(action)
        print(DIM(f"      {result}"))

        # Emergency stop breaks the sequence
        if tool == "emergency_stop":
            print(RED("  Emergency stop triggered. Halting sequence."))
            break


# ── Watch mode ───────────────────────────────────────────────────────────────

def watch_loop(
    task: str,
    cap: cv2.VideoCapture,
    arm: RoArmController | None,
    executor: ToolExecutor | None,
    dry_run: bool,
    confirm: bool,
    interval: float = 3.0,
) -> None:
    print(YELLOW(f"  Watch mode — running every {interval}s. Press Ctrl+C to stop.\n"))
    try:
        while True:
            ok, jpeg = capture_frame(cap)
            if not ok:
                print(YELLOW("[WARN] Frame capture failed, retrying..."))
                time.sleep(1.0)
                continue

            feedback = arm.get_feedback() if arm else None
            data = infer(task, jpeg, feedback)
            print_response(data)

            actions = data.get("actions", [])
            execute_sequence(actions, executor, dry_run, confirm)

            print(DIM(f"  Next observation in {interval}s..."))
            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n  Watch mode stopped.")


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="VLM Robot Agent — controls RoArm-M2-S via vision + language",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
        Examples:
          python3 agent.py "pick up the cup"
          python3 agent.py --interactive
          python3 agent.py --dry-run "wave at the camera"
          python3 agent.py --confirm "move the arm to the left"
          python3 agent.py --watch --interval 5 "keep the cup centered"
          ROARM_VLM_MODEL=qwen2.5-vl:32b python3 agent.py "describe the scene"
        """),
    )
    parser.add_argument("task", nargs="?", default=None, help="Task instruction")
    parser.add_argument("--interactive", "-i", action="store_true", help="REPL mode")
    parser.add_argument("--dry-run",     "-n", action="store_true", help="Parse + print, no execution")
    parser.add_argument("--confirm",     "-c", action="store_true", help="Confirm each action before executing")
    parser.add_argument("--watch",       "-w", action="store_true", help="Continuous autonomous loop")
    parser.add_argument("--interval",          type=float, default=3.0, help="Watch mode interval (seconds)")
    parser.add_argument("--no-arm",            action="store_true", help="Skip arm connection (vision only)")
    parser.add_argument("--model",             default=None, help="Override VLM model name")
    args = parser.parse_args()

    global VLM_MODEL
    if args.model:
        VLM_MODEL = args.model

    if not args.interactive and not args.task and not args.watch:
        parser.print_help()
        sys.exit(0)

    # ── Header ────────────────────────────────────────────────────────────────
    print()
    print(BOLD("RoArm-M2-S  ·  VLM Agent"))
    print(DIM(f"  Model: {VLM_MODEL}  |  Ollama: {OLLAMA_HOST}"))
    if args.dry_run:
        print(YELLOW("  [DRY RUN] Commands will be printed but NOT executed"))
    print()

    # ── Check Ollama + model ──────────────────────────────────────────────────
    try:
        list_resp = ollama.list()
        models_raw = list_resp.models if hasattr(list_resp, "models") else list_resp.get("models", [])
        models = []
        for m in models_raw:
            if hasattr(m, "model"):
                models.append(m.model)
            elif hasattr(m, "name"):
                models.append(m.name)
            elif isinstance(m, dict):
                models.append(m.get("model") or m.get("name") or "")
            else:
                models.append(str(m))

        # Normalize names to support variants (e.g., qwen2.5-vl and qwen2.5vl)
        def normalize(name):
            return name.lower().replace("-", "").replace("_", "")

        target_prefix = normalize(VLM_MODEL.split(":")[0])
        matched = [m for m in models if normalize(m).startswith(target_prefix)]

        if not matched:
            print(YELLOW(f"[WARN] Model '{VLM_MODEL}' not found in Ollama."))
            print(f"  Pull it: ollama pull {VLM_MODEL}")
            print(f"  Available: {', '.join(models[:5])}")
            sys.exit(1)
        
        # Use the exact model name found in Ollama
        VLM_MODEL = matched[0]
        print(DIM(f"  ✓ Model available: {VLM_MODEL}"))
    except Exception as e:
        print(RED(f"[ERROR] Cannot reach Ollama: {e}"))
        print("  Start it: ollama serve")
        sys.exit(1)

    # ── Arm connection ────────────────────────────────────────────────────────
    arm: RoArmController | None = None
    executor: ToolExecutor | None = None

    if not args.no_arm and not args.dry_run:
        port = resolve_port()
        if not port:
            print(RED("[ERROR] No arm port found."))
            print("  Connect arm, or use --dry-run / --no-arm to skip.")
            sys.exit(1)
        print(DIM(f"  Connecting to arm on {port}..."))
        arm = RoArmController(port, BAUDRATE)
        arm.connect()
        executor = ToolExecutor(arm)
        print(DIM("  ✓ Arm connected"))
    else:
        print(DIM("  Arm: skipped (dry-run / --no-arm)"))

    # Create a dummy executor for dry-run/no-arm mode
    if executor is None:
        # Create a fake arm-less executor that just logs
        class _DryExecutor:
            def execute(self, action):
                return f"[dry] {json.dumps(action)}"
        executor = _DryExecutor()

    # ── Camera ────────────────────────────────────────────────────────────────
    cap = open_camera()
    print(DIM("  ✓ Camera ready"))
    print()

    # ── Run ───────────────────────────────────────────────────────────────────
    try:
        if args.watch:
            task = args.task or input("Watch task: ").strip()
            watch_loop(task, cap, arm, executor, args.dry_run, args.confirm, args.interval)

        elif args.interactive:
            print(BOLD("Interactive mode") + DIM(" — type a task, press Enter. 'quit' to exit.\n"))
            while True:
                try:
                    task = input(CYAN("task> ")).strip()
                except (EOFError, KeyboardInterrupt):
                    break
                if task.lower() in ("quit", "exit", "q"):
                    break
                if not task:
                    continue

                ok, jpeg = capture_frame(cap)
                if not ok:
                    print(RED("  Frame capture failed."))
                    continue

                feedback = arm.get_feedback() if arm else None
                data = infer(task, jpeg, feedback)
                print_response(data)
                execute_sequence(data.get("actions", []), executor, args.dry_run, args.confirm)

        else:
            # Single task
            task = args.task
            print(BOLD(f"Task: {task}\n"))

            ok, jpeg = capture_frame(cap)
            if not ok:
                print(RED("[ERROR] Could not capture frame."))
                sys.exit(1)

            feedback = arm.get_feedback() if arm else None
            data = infer(task, jpeg, feedback)
            print_response(data)
            execute_sequence(data.get("actions", []), executor, args.dry_run, args.confirm)

    finally:
        cap.release()
        if arm:
            print(DIM("\n  Disconnecting arm..."))
            arm.disconnect()
        print(DIM("  Done."))


if __name__ == "__main__":
    main()
