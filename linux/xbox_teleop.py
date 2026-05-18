#!/usr/bin/python3
import os
import sys
import time
import json
import serial
import pygame

# Initialize Serial Connection
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 115200

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    print(f"Successfully connected to {SERIAL_PORT}")
except Exception as e:
    print(f"Error connecting to serial port: {e}")
    print("Ensure the robot is plugged in and no other processes (like roarm_driver) are using it.")
    sys.exit(1)

def send_command(cmd_dict):
    cmd_str = json.dumps(cmd_dict) + "\n"
    ser.write(cmd_str.encode('utf-8'))
    # Keep buffer clean
    while ser.in_waiting:
        ser.read(ser.in_waiting)

# State trackers
axis_states = {0: (0, 0), 1: (0, 0), 2: (0, 0), 3: (0, 0)}
led_state = False
gripper_state = False

def update_axis(axis_idx, target_vel):
    """
    Translates normalized target velocity [-1.0 to 1.0] to CMD_CONSTANT_CTRL
    axis_idx mapping (Cartesian): 0=X, 1=Y, 2=Z, 3=T(Pitch)
    """
    global axis_states
    deadzone = 0.2
    
    # Clamp target_vel to [-1.0, 1.0] just in case
    target_vel = max(-1.0, min(1.0, target_vel))
    
    if target_vel > deadzone:
        cmd = 1  # Increase coordinate
        spd = int(((target_vel - deadzone) / (1.0 - deadzone)) * 15) + 5
    elif target_vel < -deadzone:
        cmd = 2  # Decrease coordinate
        spd = int(((-target_vel - deadzone) / (1.0 - deadzone)) * 15) + 5
    else:
        cmd = 0  # Stop
        spd = 0
        
    # Only send serial command if the command or speed changed significantly
    prev_cmd, prev_spd = axis_states[axis_idx]
    if cmd != prev_cmd or abs(spd - prev_spd) > 2:
        axis_states[axis_idx] = (cmd, spd)
        send_command({"T": 123, "m": 1, "axis": axis_idx, "cmd": cmd, "spd": spd})

def main():
    global led_state, gripper_state
    
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    pygame.joystick.init()
    
    if pygame.joystick.get_count() == 0:
        print("No joystick detected! Please connect your Xbox controller.")
        sys.exit(1)
        
    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print(f"Connected to Controller: {joystick.get_name()}")
    
    # Track trigger values independently
    rt_val = -1.0
    lt_val = -1.0

    try:
        while True:
            for event in pygame.event.get():
                
                if event.type == pygame.JOYAXISMOTION:
                    # LEFT STICK X -> Move Left/Right (Y-axis)
                    if event.axis == 0:
                        # Pygame: -1=Left, +1=Right
                        # Cartesian Y: +Y is Left, -Y is Right
                        update_axis(1, -event.value)
                        
                    # LEFT STICK Y -> Move Forward/Back (X-axis)
                    elif event.axis == 1:
                        # Pygame: -1=Up, +1=Down
                        # Cartesian X: +X is Forward, -X is Backward
                        update_axis(0, -event.value)
                        
                    # RIGHT STICK Y -> Pitch Hand Up/Down (T-axis)
                    elif event.axis == 3 or event.axis == 4: # Pygame often maps right stick Y to 3 or 4
                        # Double check it's not a trigger (triggers only go from -1 to 1)
                        if event.axis == 3:
                            # Pygame: -1=Up, +1=Down
                            # Cartesian T: +T is Pitch Up
                            update_axis(3, -event.value)

                    # TRIGGERS -> Elevation Up/Down (Z-axis)
                    # SDL2 generally maps Left Trigger to Axis 4, Right Trigger to Axis 5
                    elif event.axis == 4: # Left Trigger
                        lt_val = event.value
                    elif event.axis == 5: # Right Trigger
                        rt_val = event.value
                        
                    # Calculate net Z velocity from triggers
                    # Triggers return -1.0 (unpressed) to 1.0 (fully pressed)
                    z_up = (rt_val + 1.0) / 2.0
                    z_down = (lt_val + 1.0) / 2.0
                    z_net = z_up - z_down
                    update_axis(2, z_net)
                
                elif event.type == pygame.JOYBUTTONDOWN:
                    # 'A' Button -> Toggle Gripper
                    if event.button == 0:
                        gripper_state = not gripper_state
                        if gripper_state:
                            print("Closing Gripper")
                            send_command({"T": 106, "cmd": 1.5, "spd": 0, "acc": 10})
                        else:
                            print("Opening Gripper")
                            send_command({"T": 106, "cmd": 3.14, "spd": 0, "acc": 10})
                            
                    # 'X' Button -> Toggle LED Flashlight
                    elif event.button == 2:
                        led_state = not led_state
                        send_command({"T": 114, "led": 255 if led_state else 0})
                        print(f"Flashlight {'ON' if led_state else 'OFF'}")
                        
                    # 'Y' Button -> Go to Home Resting Position
                    elif event.button == 3:
                        print("Moving to Home Position")
                        # First stop all constant velocity commands
                        for i in range(4):
                            update_axis(i, 0.0)
                        # Then send absolute position command
                        send_command({"T": 102, "base": 0.0, "shoulder": 0.0, "elbow": 0.0, "hand": 1.57, "spd": 0, "acc": 10})

                    # 'B' Button -> Emergency Stop
                    elif event.button == 1:
                        print("EMERGENCY STOP")
                        for i in range(4):
                            update_axis(i, 0.0)

            time.sleep(0.01) # ~100Hz loop
            
    except KeyboardInterrupt:
        print("\nExiting Teleop...")
    finally:
        # Stop all movement on exit
        for i in range(4):
            send_command({"T": 123, "m": 1, "axis": i, "cmd": 0, "spd": 0})
        ser.close()
        pygame.quit()

if __name__ == "__main__":
    main()
