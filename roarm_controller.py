"""
RoArm-M2-S Controller SDK

A comprehensive Python SDK for controlling the Waveshare RoArm-M2-S robotic arm
over USB serial. Replicates every capability of the Wi-Fi web interface.

The ESP32 firmware accepts newline-terminated JSON commands over UART at 115200 baud
and uses the same jsonCmdReceiveHandler() for both serial and HTTP inputs.

Usage:
    from roarm_controller import RoArmController

    arm = RoArmController("/dev/ttyUSB0")
    arm.connect()
    print(arm.get_feedback())
    arm.move_init()
    arm.joints_rad_ctrl(base=0, shoulder=0, elbow=1.57, hand=3.14)
    arm.disconnect()
"""

import serial
import json
import time
import threading
import queue
from typing import Optional, Dict, Any


class RoArmController:
    """Controls a RoArm-M2-S robotic arm over USB serial."""

    def __init__(self, port: str = "/dev/ttyUSB0", baudrate: int = 115200, timeout: float = 1.0):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self._ser: Optional[serial.Serial] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()
        self._feedback_queue: queue.Queue = queue.Queue()
        self._debug_print = True

    # ─── Transport Layer ────────────────────────────────────────────────

    def connect(self):
        """Open the serial connection and start the background reader thread."""
        self._ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
        self._ser.setRTS(False)
        self._ser.setDTR(False)
        self._running = True
        self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self._reader_thread.start()
        # Let connection settle and drain boot messages
        time.sleep(2)
        while not self._feedback_queue.empty():
            try:
                self._feedback_queue.get_nowait()
            except queue.Empty:
                break

    def disconnect(self):
        """Stop the reader thread and close the serial port."""
        self._running = False
        if self._reader_thread and self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2)
        if self._ser and self._ser.is_open:
            self._ser.close()
        self._ser = None

    @property
    def is_connected(self) -> bool:
        return self._ser is not None and self._ser.is_open

    def _reader_loop(self):
        """Background thread that reads lines from serial and routes feedback."""
        while self._running and self._ser and self._ser.is_open:
            try:
                if self._ser.in_waiting:
                    line = self._ser.readline().decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    # Try to parse as JSON feedback
                    try:
                        data = json.loads(line)
                        self._feedback_queue.put(data)
                    except json.JSONDecodeError:
                        # Debug/info output from firmware
                        if self._debug_print:
                            print(f"[RoArm] {line}")
                else:
                    time.sleep(0.01)
            except (serial.SerialException, OSError):
                break

    def _send(self, cmd: dict) -> None:
        """Send a JSON command over serial (thread-safe)."""
        if not self.is_connected:
            raise ConnectionError("Not connected. Call connect() first.")
        with self._lock:
            payload = json.dumps(cmd) + "\n"
            self._ser.write(payload.encode("utf-8"))

    def _send_and_wait(self, cmd: dict, timeout: float = 2.0) -> Optional[Dict[str, Any]]:
        """Send a command and wait for a JSON feedback response.

        The firmware echoes back the sent command as JSON before sending
        the actual response (e.g. sends {"T":105} echo, then {"T":1051,...}).
        This method skips any echoed commands and returns the real feedback.
        """
        sent_t = cmd.get("T")
        # Drain any stale feedback
        while not self._feedback_queue.empty():
            try:
                self._feedback_queue.get_nowait()
            except queue.Empty:
                break
        self._send(cmd)
        deadline = time.time() + timeout
        while time.time() < deadline:
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            try:
                data = self._feedback_queue.get(timeout=remaining)
                # Skip if this is just the echoed command
                if data.get("T") == sent_t and len(data) <= 1:
                    continue
                return data
            except queue.Empty:
                break
        return None

    def send_raw(self, cmd: dict) -> Optional[Dict[str, Any]]:
        """Send an arbitrary JSON command and optionally capture a response."""
        return self._send_and_wait(cmd)

    # ─── Emergency ──────────────────────────────────────────────────────

    def emergency_stop(self):
        """Emergency stop — releases all servo torque for 10 seconds. (T:0)"""
        self._send({"T": 0})

    def reset_emergency(self):
        """Reset the emergency stop flag. (T:999)"""
        self._send({"T": 999})

    # ─── EoAT Configuration ────────────────────────────────────────────

    def set_eoat_type(self, mode: int):
        """Set end-of-arm tool type. 0=gripper, 1=wrist. (T:1)"""
        self._send({"T": 1, "mode": mode})

    def config_eoat(self, pos: int, ea: float, eb: float):
        """Configure EoAT assembly parameters. (T:2)"""
        self._send({"T": 2, "pos": pos, "ea": ea, "eb": eb})

    # ─── Arm Control ────────────────────────────────────────────────────

    def move_init(self):
        """Move all joints to their init (home) position. (T:100)"""
        self._send({"T": 100})

    def single_joint_ctrl(self, joint: int, rad: float, spd: int = 0, acc: int = 10):
        """Control a single joint in radians.
        joint: 1=BASE, 2=SHOULDER, 3=ELBOW, 4=EOAT. (T:101)"""
        self._send({"T": 101, "joint": joint, "rad": rad, "spd": spd, "acc": acc})

    def joints_rad_ctrl(self, base: float = 0, shoulder: float = 0,
                        elbow: float = 1.57, hand: float = 3.14,
                        spd: int = 0, acc: int = 10):
        """Control all joints simultaneously in radians. (T:102)"""
        self._send({"T": 102, "base": base, "shoulder": shoulder,
                     "elbow": elbow, "hand": hand, "spd": spd, "acc": acc})

    def single_axis_ctrl(self, axis: int, pos: float, spd: float = 0.25):
        """Control a single Cartesian axis. 1=X, 2=Y, 3=Z, 4=T. (T:103)"""
        self._send({"T": 103, "axis": axis, "pos": pos, "spd": spd})

    def xyzt_goal_ctrl(self, x: float, y: float, z: float, t: float, spd: float = 0.25):
        """Move to Cartesian goal with Bezier interpolation. (T:104)"""
        self._send({"T": 104, "x": x, "y": y, "z": z, "t": t, "spd": spd})

    def xyzt_direct_ctrl(self, x: float, y: float, z: float, t: float):
        """Move to Cartesian goal directly (no interpolation). (T:1041)"""
        self._send({"T": 1041, "x": x, "y": y, "z": z, "t": t})

    # ─── Feedback ───────────────────────────────────────────────────────

    def get_feedback(self, timeout: float = 2.0) -> Optional[Dict[str, Any]]:
        """Request and return current pose feedback as a dict.
        Returns keys: x, y, z, b, s, e, t, torB, torS, torE, torH. (T:105)"""
        return self._send_and_wait({"T": 105}, timeout=timeout)

    # ─── Hand / Gripper ─────────────────────────────────────────────────

    def hand_ctrl(self, cmd: float = 3.14, spd: int = 0, acc: int = 0):
        """Control the hand/gripper joint angle in radians.
        ~1.57=release, ~3.14=grab. (T:106)"""
        self._send({"T": 106, "cmd": cmd, "spd": spd, "acc": acc})

    def set_grab_torque(self, torque: int = 200):
        """Set the grab torque limit for the gripper. (T:107)"""
        self._send({"T": 107, "tor": torque})

    # ─── PID ────────────────────────────────────────────────────────────

    def set_joint_pid(self, joint: int, p: float = 16, i: float = 0):
        """Set PID parameters for a joint. 1=BASE, 2=SHOULDER, 3=ELBOW, 4=EOAT. (T:108)"""
        self._send({"T": 108, "joint": joint, "p": p, "i": i})

    def reset_pid(self):
        """Reset all joint PID to defaults. (T:109)"""
        self._send({"T": 109})

    # ─── Axis / Delay / Dynamic ─────────────────────────────────────────

    def set_new_x(self, angle: float = 0):
        """Set a new X-axis reference angle. (T:110)"""
        self._send({"T": 110, "xAxisAngle": angle})

    def delay_millis(self, ms: int):
        """Insert a delay on the ESP32 (blocks firmware loop). (T:111)"""
        self._send({"T": 111, "cmd": ms})

    def dynamic_adaptation(self, mode: int, b: int = 60, s: int = 110,
                           e: int = 50, h: int = 50):
        """Enable/disable dynamic external force adaptation.
        mode: 0=stop (reset torques to max), 1=start. (T:112)"""
        self._send({"T": 112, "mode": mode, "b": b, "s": s, "e": e, "h": h})

    # ─── Peripherals ────────────────────────────────────────────────────

    def switch_ctrl(self, pwm_a: int = 0, pwm_b: int = 0):
        """Control the 12V switch outputs. Range: -255 to 255. (T:113)"""
        self._send({"T": 113, "pwm_a": pwm_a, "pwm_b": pwm_b})

    def light_ctrl(self, led: int = 255):
        """Control the LED brightness. 0=off, 255=max. (T:114)"""
        self._send({"T": 114, "led": led})

    def switch_off(self):
        """Emergency switch off for peripherals. (T:115)"""
        self._send({"T": 115})

    # ─── Angle Control ──────────────────────────────────────────────────

    def single_joint_angle(self, joint: int, angle: float, spd: float = 10, acc: float = 10):
        """Control a single joint in degrees. (T:121)"""
        self._send({"T": 121, "joint": joint, "angle": angle, "spd": spd, "acc": acc})

    def joints_angle_ctrl(self, b: float = 0, s: float = 0, e: float = 90,
                          h: float = 180, spd: float = 10, acc: float = 10):
        """Control all joints simultaneously in degrees. (T:122)"""
        self._send({"T": 122, "b": b, "s": s, "e": e, "h": h, "spd": spd, "acc": acc})

    def constant_ctrl(self, m: int = 0, axis: int = 0, cmd: int = 0, spd: float = 3):
        """Constant motion control. m: 0=angle, 1=xyzt.
        cmd: 0=stop, 1=increase, 2=decrease. (T:123)"""
        self._send({"T": 123, "m": m, "axis": axis, "cmd": cmd, "spd": spd})

    # ─── File System ────────────────────────────────────────────────────

    def scan_files(self) -> Optional[Dict[str, Any]]:
        """Scan files stored in ESP32 flash. (T:200)"""
        return self._send_and_wait({"T": 200})

    def create_file(self, name: str, content: str):
        """Create a new file in flash. (T:201)"""
        self._send({"T": 201, "name": name, "content": content})

    def read_file(self, name: str) -> Optional[Dict[str, Any]]:
        """Read a file from flash. (T:202)"""
        return self._send_and_wait({"T": 202, "name": name})

    def delete_file(self, name: str):
        """Delete a file from flash. (T:203)"""
        self._send({"T": 203, "name": name})

    def append_line(self, name: str, content: str):
        """Append a line to a file. (T:204)"""
        self._send({"T": 204, "name": name, "content": content})

    def insert_line(self, name: str, line_num: int, content: str):
        """Insert a line at a specific position. (T:205)"""
        self._send({"T": 205, "name": name, "lineNum": line_num, "content": content})

    def replace_line(self, name: str, line_num: int, content: str):
        """Replace a line in a file. (T:206)"""
        self._send({"T": 206, "name": name, "lineNum": line_num, "content": content})

    def read_line(self, name: str, line_num: int) -> Optional[Dict[str, Any]]:
        """Read a single line from a file. (T:207)"""
        return self._send_and_wait({"T": 207, "name": name, "lineNum": line_num})

    def delete_line(self, name: str, line_num: int):
        """Delete a single line from a file. (T:208)"""
        self._send({"T": 208, "name": name, "lineNum": line_num})

    # ─── Torque Lock ────────────────────────────────────────────────────

    def torque_ctrl(self, cmd: int = 1):
        """Toggle torque lock. 0=off (release), 1=on (hold). (T:210)"""
        self._send({"T": 210, "cmd": cmd})

    # ─── Mission Control ────────────────────────────────────────────────

    def create_mission(self, name: str, intro: str = ""):
        """Create a new mission in flash. (T:220)"""
        self._send({"T": 220, "name": name, "intro": intro})

    def mission_content(self, name: str) -> Optional[Dict[str, Any]]:
        """Get the content of a mission. (T:221)"""
        return self._send_and_wait({"T": 221, "name": name})

    def append_step_json(self, name: str, step: str):
        """Append a step (JSON string) to a mission. (T:222)"""
        self._send({"T": 222, "name": name, "step": step})

    def append_step_fb(self, name: str, spd: float = 0.25):
        """Append the current feedback position as a step. (T:223)"""
        self._send({"T": 223, "name": name, "spd": spd})

    def append_delay(self, name: str, delay: int = 3000):
        """Append a delay step to a mission. (T:224)"""
        self._send({"T": 224, "name": name, "delay": delay})

    def insert_step_json(self, name: str, step_num: int, step: str):
        """Insert a step (JSON string) at a position. (T:225)"""
        self._send({"T": 225, "name": name, "stepNum": step_num, "step": step})

    def insert_step_fb(self, name: str, step_num: int, spd: float = 0.25):
        """Insert current feedback as a step at a position. (T:226)"""
        self._send({"T": 226, "name": name, "stepNum": step_num, "spd": spd})

    def insert_delay(self, name: str, step_num: int, delay: int = 3000):
        """Insert a delay at a position. (T:227)"""
        self._send({"T": 227, "name": name, "stepNum": step_num, "delay": delay})

    def replace_step_json(self, name: str, step_num: int, step: str):
        """Replace a step with a new JSON command. (T:228)"""
        self._send({"T": 228, "name": name, "stepNum": step_num, "step": step})

    def replace_step_fb(self, name: str, step_num: int, spd: float = 0.25):
        """Replace a step with current feedback. (T:229)"""
        self._send({"T": 229, "name": name, "stepNum": step_num, "spd": spd})

    def replace_delay(self, name: str, step_num: int, delay: int = 3000):
        """Replace a step with a delay. (T:230)"""
        self._send({"T": 230, "name": name, "stepNum": step_num, "delay": delay})

    def delete_step(self, name: str, step_num: int):
        """Delete a step from a mission. (T:231)"""
        self._send({"T": 231, "name": name, "stepNum": step_num})

    def move_to_step(self, name: str, step_num: int):
        """Move to a specific step in a mission. (T:241)"""
        self._send({"T": 241, "name": name, "stepNum": step_num})

    def mission_play(self, name: str, times: int = 1):
        """Play a mission. times=-1 for infinite loop. (T:242)"""
        self._send({"T": 242, "name": name, "times": times})

    # ─── ESP-NOW ────────────────────────────────────────────────────────

    def broadcast_follower(self, mode: int, mac: str = "FF:FF:FF:FF:FF:FF"):
        """Configure broadcast follower mode. (T:300)"""
        self._send({"T": 300, "mode": mode, "mac": mac})

    def esp_now_config(self, mode: int = 3):
        """Set ESP-NOW mode. 0=none, 1=flow-leader(group), 2=flow-leader(single), 3=follower. (T:301)"""
        self._send({"T": 301, "mode": mode})

    def get_mac_address(self) -> Optional[Dict[str, Any]]:
        """Get this device's MAC address. (T:302)"""
        return self._send_and_wait({"T": 302})

    def esp_now_add_follower(self, mac: str):
        """Add a follower MAC address. (T:303)"""
        self._send({"T": 303, "mac": mac})

    def esp_now_remove_follower(self, mac: str):
        """Remove a follower MAC address. (T:304)"""
        self._send({"T": 304, "mac": mac})

    def esp_now_group_ctrl(self, dev: int, b: float, s: float, e: float,
                           h: float, cmd: int = 0, megs: str = ""):
        """Send command to all group peers. (T:305)"""
        self._send({"T": 305, "dev": dev, "b": b, "s": s, "e": e,
                     "h": h, "cmd": cmd, "megs": megs})

    def esp_now_single(self, mac: str, dev: int, b: float, s: float,
                       e: float, h: float, cmd: int = 0, megs: str = ""):
        """Send command to a single peer. (T:306)"""
        self._send({"T": 306, "mac": mac, "dev": dev, "b": b, "s": s,
                     "e": e, "h": h, "cmd": cmd, "megs": megs})

    # ─── WiFi Settings ──────────────────────────────────────────────────

    def wifi_on_boot(self, cmd: int = 3):
        """Set WiFi mode on boot. 0=off, 1=AP, 2=STA, 3=AP+STA. (T:401)"""
        self._send({"T": 401, "cmd": cmd})

    def set_ap(self, ssid: str = "RoArm-M2", password: str = "12345678"):
        """Configure AP mode. (T:402)"""
        self._send({"T": 402, "ssid": ssid, "password": password})

    def set_sta(self, ssid: str, password: str):
        """Configure STA mode (connect to a network). (T:403)"""
        self._send({"T": 403, "ssid": ssid, "password": password})

    def wifi_apsta(self, ap_ssid: str, ap_password: str,
                   sta_ssid: str, sta_password: str):
        """Configure AP+STA mode. (T:404)"""
        self._send({"T": 404, "ap_ssid": ap_ssid, "ap_password": ap_password,
                     "sta_ssid": sta_ssid, "sta_password": sta_password})

    def wifi_info(self) -> Optional[Dict[str, Any]]:
        """Get current WiFi status. (T:405)"""
        return self._send_and_wait({"T": 405})

    def wifi_config_create_by_status(self):
        """Save current WiFi config to flash. (T:406)"""
        self._send({"T": 406})

    def wifi_config_create_by_input(self, mode: int, ap_ssid: str, ap_password: str,
                                     sta_ssid: str, sta_password: str):
        """Save a specific WiFi config to flash. (T:407)"""
        self._send({"T": 407, "mode": mode, "ap_ssid": ap_ssid,
                     "ap_password": ap_password, "sta_ssid": sta_ssid,
                     "sta_password": sta_password})

    def wifi_stop(self):
        """Disconnect WiFi. (T:408)"""
        self._send({"T": 408})

    # ─── Servo Settings ─────────────────────────────────────────────────

    def set_servo_id(self, raw_id: int, new_id: int):
        """Change a servo's ID. (T:501)"""
        self._send({"T": 501, "raw": raw_id, "new": new_id})

    def set_middle(self, servo_id: int):
        """Set current position as the middle for a servo. (T:502)"""
        self._send({"T": 502, "id": servo_id})

    def set_servo_pid(self, servo_id: int, p: float = 16):
        """Set PID P value for a specific servo. (T:503)"""
        self._send({"T": 503, "id": servo_id, "p": p})

    # ─── ESP32 System ───────────────────────────────────────────────────

    def reboot(self):
        """Reboot the ESP32. (T:600)"""
        self._send({"T": 600})

    def free_flash_space(self) -> Optional[Dict[str, Any]]:
        """Get free flash space. (T:601)"""
        return self._send_and_wait({"T": 601})

    def boot_mission_info(self) -> Optional[Dict[str, Any]]:
        """Get boot mission content. (T:602)"""
        return self._send_and_wait({"T": 602})

    def reset_boot_mission(self):
        """Reset the boot mission. (T:603)"""
        self._send({"T": 603})

    def nvs_clear(self):
        """Clear NVS flash (fixes WiFi issues). (T:604)"""
        self._send({"T": 604})

    def set_info_print(self, cmd: int = 1):
        """Set debug print mode. 0=off, 1=serial debug, 2=flow feedback. (T:605)"""
        self._send({"T": 605, "cmd": cmd})

    # ─── Context Manager ────────────────────────────────────────────────

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()
        return False
