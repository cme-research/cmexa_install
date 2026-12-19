#!/usr/bin/env python3
"""Publish map -> base_link as /robot_pose, like map_pose_node in the hardware image."""
import rclpy
from geometry_msgs.msg import PoseStamped
from rclpy.time import Time
from tf2_ros import Buffer, TransformListener

rclpy.init()
node = rclpy.create_node('robot_pose')
buf = Buffer()
TransformListener(buf, node)
pub = node.create_publisher(PoseStamped, '/robot_pose', 10)


def tick():
    try:
        t = buf.lookup_transform('map', 'base_link', Time())
    except Exception:
        return
    if (node.get_clock().now() - Time.from_msg(t.header.stamp)).nanoseconds > 1e9:
        return
    msg = PoseStamped()
    msg.header = t.header
    msg.pose.position.x = t.transform.translation.x
    msg.pose.position.y = t.transform.translation.y
    msg.pose.orientation = t.transform.rotation
    pub.publish(msg)


node.create_timer(0.1, tick)
rclpy.spin(node)
