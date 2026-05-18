#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

echo "================================================="
echo "  RoArm-M2-S macOS Setup"
echo "================================================="

# Check Python 3
if ! command -v python3 &>/dev/null; then
    echo "[ERROR] python3 not found. Install via: brew install python"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1)
echo "Using: $PYTHON_VERSION"

# Create venv
if [ ! -d "$VENV_DIR" ]; then
    echo ""
    echo "Creating virtual environment at .venv ..."
    python3 -m venv "$VENV_DIR"
else
    echo ""
    echo "Virtual environment already exists at .venv"
fi

# Activate and install
source "$VENV_DIR/bin/activate"

echo ""
echo "Installing dependencies ..."
pip install --quiet --upgrade pip
pip install pyserial pygame opencv-python ultralytics

echo ""
echo "================================================="
echo "  Setup complete!"
echo ""
echo "  Activate the environment:"
echo "    source macos/.venv/bin/activate"
echo ""
echo "  Then verify your arm port:"
echo "    python3 macos/find_port.py"
echo "================================================="
