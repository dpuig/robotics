To manage and program your **RoArm-M2-S** from an Ubuntu VM in Parallels, you must establish a stable USB serial passthrough. Since the arm uses an **ESP32** main controller, it identifies as a serial device (typically CP210x).

### 1. Hardware Connection

* **Target Port:** Use the **middle** USB Type-C port on the driver board.
* *Note:* The Type-C port on the edge is dedicated to radar communication, not the ESP32 controller.


* **Power:** Ensure the arm is powered by the **12V 5A** power supply. The USB cable alone is usually insufficient to power the servos and the controller simultaneously for programming.

### 2. Parallels USB Passthrough

1. Connect the USB cable to your Mac.
2. If a Parallels pop-up appears asking where to connect the device, select **Ubuntu**.
3. If no pop-up appears:
* Go to the macOS menu bar (top of screen).
* Select **Devices** > **USB & Bluetooth**.
* Look for a device named **CP2102 USB to UART Bridge** (or similar "CP210x" entry).
* Click it to ensure there is a checkmark next to it. This "hides" the device from macOS and gives full control to Ubuntu.



### 3. Ubuntu Environment Setup

Open a terminal in Ubuntu and run the following to grant your user permission to access serial ports:

```bash
# Add your user to the dialout group
sudo usermod -a -G dialout $USER

# Install Python serial support (required for ESP32 programming)
sudo apt update
sudo apt install python3-pip
pip3 install pyserial

```

> **Important:** You must **restart your Ubuntu session** (log out and back in) for the group changes to take effect.

### 4. Verify the Connection

Run this command in the terminal to ensure Ubuntu sees the device:

```bash
ls /dev/ttyUSB*

```

If the connection is successful, you should see `/dev/ttyUSB0`.

### 5. Programming & Management

Depending on your goals, choose one of these methods:

#### A. Direct Programming (Arduino IDE)

1. Download the **Linux ARM64** version of the Arduino IDE (since you are on Parallels/macOS, your Ubuntu is likely ARM-based).
2. Add the ESP32 board URL in Preferences: `[https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json](https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json)`
3. In **Boards Manager**, install `esp32` by Espressif Systems.
4. Select **Board:** "ESP32 Dev Module" and **Port:** `/dev/ttyUSB0`.

#### B. ROS2 Management

If you intend to use the official Waveshare ROS2 workspace:

1. Install **ROS2 Humble** (standard for RoArm-M2-S).
2. Clone the official workspace:
```bash
git clone https://github.com/waveshareteam/roarm_m2.git

```


3. Install dependencies and compile using `colcon build`.

### Troubleshooting

* **Device not showing up:** Check the macOS "System Report" (About This Mac > System Report > USB) to see if the Mac itself detects the "CP2102." If the Mac doesn't see it, try a different USB-C cable (some are power-only).
* **Permission Denied:** If you get an error opening the port, double-check that you ran the `usermod` command and **rebooted** the VM.

Would you like the specific Python commands to send JSON-based motion instructions once the serial port is open?

```

```