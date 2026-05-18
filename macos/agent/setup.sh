#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/../.venv"

echo "================================================="
echo "  RoArm VLM Agent Setup"
echo "  Apple M4 Max | 48GB | Ollama"
echo "================================================="

# ── 1. Check Ollama ───────────────────────────────────
if ! command -v ollama &>/dev/null; then
    echo "[ERROR] Ollama not found. Install via:"
    echo "  brew install ollama"
    exit 1
fi
echo "✓ Ollama found: $(ollama --version 2>/dev/null | head -1)"

# ── 2. Check / start Ollama server ───────────────────
if ! curl -sf http://localhost:11434 &>/dev/null; then
    echo "Starting Ollama server..."
    ollama serve &>/dev/null &
    sleep 3
fi
echo "✓ Ollama server running at http://localhost:11434"

# ── 3. Pull vision model ──────────────────────────────
# qwen2.5-vl:7b  — best spatial reasoning, ~5GB, fast on M4 Max
# qwen2.5-vl:32b — deeper reasoning, ~20GB, also fits in 48GB
MODEL="${ROARM_MODEL:-qwen2.5-vl:7b}"
echo ""
echo "Pulling vision model: $MODEL"
echo "(override with: ROARM_MODEL=qwen2.5-vl:32b bash setup.sh)"
ollama pull "$MODEL"
echo "✓ Model ready: $MODEL"

# ── 4. Python venv + deps ─────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    echo ""
    echo "Creating virtual environment at macos/.venv ..."
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"
echo ""
echo "Installing Python dependencies..."
pip install --quiet --upgrade pip
pip install pyserial opencv-python ollama

echo ""
echo "================================================="
echo "  Setup complete!"
echo ""
echo "  1. Activate env:    source macos/.venv/bin/activate"
echo "  2. Connect arm via USB, then:"
echo "  3. Run agent:"
echo "       python3 macos/agent/agent.py 'pick up the red cup'"
echo "       python3 macos/agent/agent.py --interactive"
echo "       python3 macos/agent/agent.py --dry-run 'wave'"
echo "================================================="
