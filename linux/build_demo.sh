#!/bin/bash
set -e

echo "=========================================="
echo " Preparing the ROS2 MoveIt Demo..."
echo "=========================================="

echo "[1/4] Installing Python requirements..."
cd ~/dev/robotics/ros2_ws/src/roarm_ws_em0
pip3 install -r requirements.txt --break-system-packages || true

echo "[2/4] Initializing and updating rosdep..."
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
    sudo rosdep init || true
fi
rosdep update || true

echo "[3/4] Installing ROS2 dependencies via rosdep..."
cd ~/dev/robotics/ros2_ws
source /opt/ros/jazzy/setup.bash
rosdep install -i --from-path src --rosdistro jazzy -y --skip-keys "rviz warehouse_ros_mongo"

echo "[4/4] Building the ROS2 workspace..."
sudo apt install -y ros-jazzy-moveit-servo
export PATH=$(echo $PATH | tr ':' '\n' | grep -v linuxbrew | paste -sd ':' -)
rm -rf build/roarm_moveit_cmd build/ros2web_example_py install/roarm_moveit_cmd install/ros2web_example_py
colcon build --cmake-args -DPython3_EXECUTABLE=/usr/bin/python3

echo "=========================================="
echo " Build Complete!"
echo " Source the workspace to run the demo:"
echo " source ~/dev/robotics/ros2_ws/install/setup.bash"
echo "=========================================="
