#!/bin/bash
set -e

echo "=========================================="
echo " Setting up ROS2 Jazzy on Ubuntu 24.04..."
echo "=========================================="

echo "[1/6] Setting locale..."
sudo apt update && sudo apt install -y locales
sudo locale-gen en_US en_US.UTF-8
sudo update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo "[2/6] Adding ROS2 apt repositories..."
sudo apt install -y software-properties-common curl
sudo add-apt-repository universe -y
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null

echo "[3/6] Installing ROS2 Desktop & Build Tools..."
sudo apt update
sudo apt install -y ros-jazzy-desktop python3-colcon-common-extensions python3-rosdep python3-serial

echo "[4/6] Initializing rosdep..."
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
    sudo rosdep init
fi
rosdep update

echo "[5/6] Setting up Waveshare RoArm-M2-S Workspace..."
mkdir -p ~/dev/robotics/ros2_ws/src
cd ~/dev/robotics/ros2_ws/src

if [ ! -d "roarm_m2" ]; then
    git clone https://github.com/waveshareteam/roarm_m2.git
fi

cd ~/dev/robotics/ros2_ws
echo "[6/6] Installing workspace dependencies and building..."
source /opt/ros/jazzy/setup.bash
rosdep install -i --from-path src --rosdistro jazzy -y
colcon build

echo "=========================================="
echo " Setup Complete!"
echo " Adding workspace to ~/.bashrc..."
if ! grep -q "source /opt/ros/jazzy/setup.bash" ~/.bashrc; then
    echo "source /opt/ros/jazzy/setup.bash" >> ~/.bashrc
fi
if ! grep -q "source ~/dev/robotics/ros2_ws/install/setup.bash" ~/.bashrc; then
    echo "source ~/dev/robotics/ros2_ws/install/setup.bash" >> ~/.bashrc
fi

echo "Please run 'source ~/.bashrc' or open a new terminal to start using ROS2."
echo "=========================================="
