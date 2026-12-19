#!/usr/bin/env python3
"""Drive the fake robot a loop through the room on /test_vel (about 30 s)."""
import time

from geometry_msgs.msg import Twist
import rclpy

# (vx m/s, wz rad/s, seconds)
ROUTE = [(0.3, 0, 4), (0, 0.5, 3.1), (0.3, 0, 3), (0, 0.5, 3.2), (0.3, 0, 3),
         (0, -0.5, 3), (0.3, 0, 3), (0, -0.6, 10)]

rclpy.init()
node = rclpy.create_node('drive')
pub = node.create_publisher(Twist, '/test_vel', 10)
time.sleep(1)
for vx, wz, seconds in ROUTE:
    end = time.time() + seconds
    while time.time() < end:
        msg = Twist()
        msg.linear.x, msg.angular.z = float(vx), float(wz)
        pub.publish(msg)
        time.sleep(0.05)
