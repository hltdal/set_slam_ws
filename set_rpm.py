# sudo -E python3 set_rpm.py

from smd.red import * # Motor library
from serial.tools.list_ports import comports
from platform import system
import socket
import json
import os

# --- NETWORK SETTINGS (Listening Only) ---
LISTEN_IP = "0.0.0.0"  # Listen on all network interfaces
LISTEN_PORT = 5005     # Port sent by Windows

# --- SOCKET SETUP ---
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind((LISTEN_IP, LISTEN_PORT))
sock.setblocking(True) # Wait until data arrives

print(f"UDP Server Started.")
print(f"LISTENING: {LISTEN_IP}:{LISTEN_PORT}")
print("Task: Only executes incoming motor commands.")

# --- USB PORT DETECTION ---
def USB_Port():
    ports = list(comports())
    usb_names = {
        "Windows": ["USB Serial Port"],
        "Linux": ["/dev/ttyUSB"],
        "Darwin": ["/dev/tty.usbserial"]
    }
    os_name = system()
    if ports:
        for port, desc, hwid in sorted(ports):
            if any(name in port or name in desc for name in usb_names.get(os_name, [])):
                return port
    return None

# --- MOTOR DRIVER SETTINGS ---
port = USB_Port()
if port is None:
    print("ERROR: Motor driver USB port not found! Check connection.")
    exit(1)

m = Master(port)

ID1 = 3 # Left Motor
ID2 = 2 # Right Motor

# Attach motors to system
m.attach(Red(ID1))
m.attach(Red(ID2))

# Motor Parameters (Values provided by you)
# Motor 1
m.set_shaft_cpr(ID1, 6533)
m.set_shaft_rpm(ID1, 100)
m.set_operation_mode(ID1, OperationMode.Velocity)
m.set_control_parameters_velocity(ID1, 30.0, 5.0, 0.0)
m.enable_torque(ID1, True)

# Motor 2
m.set_shaft_cpr(ID2, 6533)
m.set_shaft_rpm(ID2, 100)
m.set_operation_mode(ID2, OperationMode.Velocity)
m.set_control_parameters_velocity(ID2, 30.0, 5.0, 0.0)
m.enable_torque(ID2, True)

print("Motors active and torque enabled. Waiting for data...")

# --- MAIN LOOP ---
try:
    while True:
        # 1. Wait for Data (Blocking)
        data, addr = sock.recvfrom(1024)
        
        if not data:
            continue

        try:
            # 2. Parse Incoming Data (JSON Parsing)
            decoded_data = data.decode('utf-8').strip()
            command = json.loads(decoded_data)
            
            # Expected format: {"L": 50, "R": 50}
            if "L" in command and "R" in command:
                target_l = float(command["L"])
                target_r = float(command["R"])
                
                val_for_id1 = target_l
                val_for_id2 = target_r
                
                motor_1_speed = val_for_id1 * 1  # Change to -1 if needed
                motor_2_speed = val_for_id2 * -1 # Change to -1 if needed
                
                # 3. Apply Speed to Motors
                m.set_velocity(ID1, motor_1_speed)
                m.set_velocity(ID2, motor_2_speed)
                
                # Debug (Uncomment if needed, will flood terminal if data is too fast)
                # print(f"Speed Set -> L: {target_l}, R: {target_r}")
                
            else:
                print(f"Missing Data: {command}")

        except json.JSONDecodeError:
            print(f"Invalid JSON Packet: {decoded_data}")
        except Exception as e:
            print(f"Motor Error: {e}")

except KeyboardInterrupt:
    print("\nProgram stopping...")
    # Stop motors for safe exit
    m.set_velocity(ID1, 0)
    m.set_velocity(ID2, 0)
    sock.close()
    print("Motors stopped, socket closed.")