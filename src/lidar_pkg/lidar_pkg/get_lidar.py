#!/usr/bin/env python3
# File Location: /home/halit/set_slam_ws/src/lidar_pkg/lidar_pkg/get_lidar.py
# Usage: ros2 run lidar_pkg get_lidar --ros-args -p target_ip:="192.168.1.xxx"

import os
import socket
import json
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

class ScanUDPSender(Node):
    def __init__(self):
        super().__init__('scan_udp_sender')

        # Get target IP as a parameter (Default is empty)
        self.declare_parameter('target_ip', '')
        param_ip = self.get_parameter('target_ip').get_parameter_value().string_value

        if param_ip:
            self.TARGET_IP = param_ip
            self.get_logger().info(f"Target IP obtained from parameter: {self.TARGET_IP}")
        else:
            # If no parameter, try to resolve IP from SSH connection
            ssh_client = os.environ.get('SSH_CLIENT')
            if ssh_client:
                self.TARGET_IP = ssh_client.split()[0]
                self.get_logger().info(f"Target IP detected via SSH: {self.TARGET_IP}")
            else:
                # If that fails too, handle missing IP (You can replace this with your Static Windows IP)
                self.get_logger().warn(f"IP not found")

        self.TARGET_PORT = 5008
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
        # Broadcast permission (Enable if needed)
        # self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )
        self.get_logger().info(f"UDP Broadcast Started -> {self.TARGET_IP}:{self.TARGET_PORT}")

    def scan_callback(self, msg: LaserScan):
        try:
            # We can discard unnecessary precision to reduce data size (optional)
            scan_dict = {
                "angle_min": round(msg.angle_min, 4),
                "angle_max": round(msg.angle_max, 4),
                "angle_increment": round(msg.angle_increment, 6),
                "ranges": [round(r, 3) for r in msg.ranges], # 3 decimal places precision is sufficient
                "intensities": [int(i) for i in msg.intensities]
            }
            json_data = json.dumps(scan_dict) + '\n'
            self.sock.sendto(json_data.encode('utf-8'), (self.TARGET_IP, self.TARGET_PORT))
        except Exception as e:
            self.get_logger().warn(f"UDP send error: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = ScanUDPSender()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.sock.close()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()