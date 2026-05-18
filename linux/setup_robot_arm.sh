#!/bin/bash

echo "Adding user to dialout group..."
sudo usermod -a -G dialout $USER

echo "Updating apt packages..."
sudo apt update

echo "Installing python3-pip..."
sudo apt install -y python3-pip

echo "Installing pyserial..."
pip3 install pyserial --break-system-packages || pip3 install pyserial

echo "Setup complete!"
echo "IMPORTANT: You must restart your Ubuntu session (log out and back in) or run 'su - $USER' for the group changes to take effect."
echo "Once rebooted or relogged, check the connection with: ls /dev/ttyUSB*"
