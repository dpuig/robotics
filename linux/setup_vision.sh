#!/bin/bash
echo "Installing dependencies for Vision pipeline..."
/usr/bin/python3 -m pip install ultralytics opencv-python-headless pyserial --break-system-packages

echo "========================================================="
echo "Dependencies installed successfully!"
echo "Ultralytics YOLO and OpenCV are ready."
echo "========================================================="
