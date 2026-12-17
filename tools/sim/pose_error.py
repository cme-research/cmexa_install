#!/usr/bin/env python3
"""
Print how far the localization (map -> base_link) is from the true pose.

usage: pose_error.py <label>
Odometry is perfect, so any error comes from SLAM or a wrong start pose.
"""
import math
import sys
import time

from geometry_msgs.msg import PoseStamped
import rclpy
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener

rclpy.init()
node = rclpy.create_node('pose_error')
buf = Buffer()
TransformListener(buf, node)
truth = [None]
node.create_subscription(PoseStamped, '/truth', lambda m: truth.__setitem__(0, m), 10)
errors = []
end = time.time() + 8
while time.time() < end:
    rclpy.spin_once(node, timeout_sec=0.05)
    try:
        t = buf.lookup_transform('map', 'base_link', Time()).transform.translation
    except Exception:
        continue
    if truth[0]:
        p = truth[0].pose.position
        errors.append(math.hypot(t.x - p.x, t.y - p.y))
label = sys.argv[1] if len(sys.argv) > 1 else ''
if errors:
    print(f'{label} pose error: mean {sum(errors) / len(errors):.3f} max {max(errors):.3f} m')
else:
    print(f'{label} pose error: NO map -> base_link TF')
