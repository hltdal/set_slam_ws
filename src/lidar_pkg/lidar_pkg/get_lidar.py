#!/usr/bin/env python3
"""
This node runs on a Raspberry Pi.
It listens to the /scan topic in ROS2 and sends the data via UDP to a Windows computer.
Target IP: 192.168.1.158
Port: 5008
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
import socket
import json


class ScanUDPSender(Node):
    def __init__(self):
        super().__init__('scan_udp_sender')

        # Target computer (Windows)
        self.TARGET_IP = '192.168.1.158' #PC nin local ip'si
        self.TARGET_PORT = 5008

        # Create UDP socket (no connection needed)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # A flag to ensure the "started sending" message is printed only once
        self.first_message_sent = False

        # ROS2 subscriber
        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )
        self.get_logger().info(
            f"Listening to /scan topic and sending via UDP to {self.TARGET_IP}:{self.TARGET_PORT}"
        )

    def scan_callback(self, msg: LaserScan):
        """Sends the ROS2 /scan message over UDP"""

        if not self.first_message_sent:
            self.get_logger().info("First /scan message received. Starting UDP transmission...")
            self.first_message_sent = True

        try:
            # Convert the message to JSON
            scan_dict = {
                "angle_min": msg.angle_min,
                "angle_max": msg.angle_max,
                "angle_increment": msg.angle_increment,
                "time_increment": msg.time_increment,
                "scan_time": msg.scan_time,
                "range_min": msg.range_min,
                "range_max": msg.range_max,
                "ranges": list(msg.ranges),
                "intensities": list(msg.intensities)
            }

            json_data = json.dumps(scan_dict) + '\n'
            self.sock.sendto(json_data.encode('utf-8'), (self.TARGET_IP, self.TARGET_PORT))

        except Exception as e:
            self.get_logger().warn(f"Error sending UDP data: {e}")


def main(args=None):
    rclpy.init(args=args)
    node = ScanUDPSender()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down scan sender...")
    finally:
        node.sock.close()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
