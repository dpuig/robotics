#!/bin/bash
echo "Installing dependencies for Xbox Controller Teleop..."
/usr/bin/python3 -m pip install pygame pyserial --break-system-packages

echo "========================================================="
echo "Dependencies installed successfully!"
echo "To connect your Xbox controller via Bluetooth:"
echo "1. Put your Xbox controller in pairing mode (hold the sync button until Xbox logo flashes quickly)."
echo "2. Go to your Ubuntu Bluetooth Settings and click 'Xbox Wireless Controller' to pair."
echo "   (Alternatively, use 'bluetoothctl' in the terminal)"
echo "3. Once paired, run the script: python3 ~/dev/robotics/xbox_teleop.py"
echo "========================================================="
