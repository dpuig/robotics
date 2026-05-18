# RoArm VLM Agent — macOS

A **Vision-Language-Action (VLA) agent** that uses a local VLM to see your workspace through a webcam and control the RoArm-M2-S arm in response to plain-English instructions.

**No cloud. No training. Runs entirely on your Mac.**

---

## How It Works

```
You: "pick up the red cup"
         ↓
  Webcam captures frame
         ↓
  qwen2.5-vl:7b (Ollama, local)
  sees image + knows arm API
         ↓
  Outputs JSON action sequence
         ↓
  Safety layer validates commands
         ↓
  RoArmController executes via USB
```

---

## Setup

### 1. Pull the vision model

```bash
# qwen2.5-vl:7b — recommended (fast, ~5GB)
ollama pull qwen2.5-vl:7b

# Or for deeper reasoning with your 48GB M4 Max:
ollama pull qwen2.5-vl:32b
```

### 2. Install Python deps

```bash
cd robotics/
source macos/.venv/bin/activate   # or run macos/setup.sh first
pip install ollama opencv-python
```

### 3. Verify setup

```bash
# Check model + camera, no arm needed
python3 macos/agent/agent.py --dry-run --no-arm "describe what you see"
```

---

## Usage

```bash
# Activate venv first
source macos/.venv/bin/activate

# Single task
python3 macos/agent/agent.py "pick up the object in front of you"

# Interactive REPL — type commands, arm executes
python3 macos/agent/agent.py --interactive

# Dry run — see what it would do, no arm movement
python3 macos/agent/agent.py --dry-run "move to the left"

# Confirm mode — approve each action before execution
python3 macos/agent/agent.py --confirm "pick up the cup"

# Watch mode — runs continuously every N seconds
python3 macos/agent/agent.py --watch --interval 4 "track the object and keep arm aligned"

# Use more powerful model (you have 48GB — it fits)
ROARM_VLM_MODEL=qwen2.5-vl:32b python3 macos/agent/agent.py "carefully pick up the fragile object"

# Skip arm connection (vision + reasoning only)
python3 macos/agent/agent.py --no-arm "describe the scene in detail"
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `ROARM_PORT` | auto-detect | Serial port override (e.g. `/dev/cu.usbserial-0001`) |
| `ROARM_VLM_MODEL` | `qwen2.5-vl:7b` | Ollama model name |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |

---

## Architecture

| File | Purpose |
|---|---|
| `agent.py` | Main loop — camera, Ollama calls, execution |
| `arm_tools.py` | Tool schema (injected into system prompt) + executor |
| `prompt.py` | System prompt builder |
| `safety.py` | Command validator — joint limits, speed caps, sanity checks |

---

## Tool Vocabulary

The VLM outputs sequences of these tools:

| Tool | What it does |
|---|---|
| `get_feedback` | Read current arm pose (x, y, z, joint angles) |
| `move_home` | Safe home position |
| `move_xyz` | Cartesian goal — X=forward, Y=left/right, Z=up |
| `nudge` | Relative move on one axis — good for visual alignment |
| `move_joints` | Direct joint angles (radians) |
| `open_gripper` | Release |
| `close_gripper` | Grasp — `strength` 0.0-1.0 |
| `light` | Toggle LED |
| `delay` | Wait N milliseconds |
| `emergency_stop` | Kill all servo torque immediately |

---

## Safety Layer

All VLM commands are validated before execution:
- Joint angles clamped to hardware limits
- Cartesian coordinates clamped to workspace bounds
- Speed capped at `0.5` for xyz moves
- Unknown tools rejected
- Out-of-range values auto-corrected with warnings printed

---

## Tips

- **Start with `--dry-run`** to see what the VLM plans before the arm moves.
- **Use `--confirm`** for new tasks — approve each step manually.
- **Good prompts describe the object clearly:** "pick up the blue cup" beats "get the thing".
- **Camera position matters.** A fixed overhead or side-angle view gives the VLM better spatial context.
- **qwen2.5-vl:32b** gives noticeably better spatial reasoning for complex scenes — with 48GB M4 Max, it's fully viable.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `Model not found` | `ollama pull qwen2.5-vl:7b` |
| `Cannot reach Ollama` | `ollama serve` in a separate terminal |
| `No arm port found` | Check USB, use `python3 macos/find_port.py` |
| Camera permission denied | System Settings → Privacy → Camera → allow Terminal |
| VLM returns non-JSON | Normal occasionally — agent retries parse, falls back gracefully |
