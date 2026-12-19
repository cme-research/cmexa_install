#!/usr/bin/env python3
"""Send one Nav2 goal: nav_goal.py <x> <y>. Prints the result (4 = succeeded)."""
import sys

from nav2_msgs.action import NavigateToPose
import rclpy
from rclpy.action import ActionClient

rclpy.init()
node = rclpy.create_node('nav_goal')
client = ActionClient(node, NavigateToPose, 'navigate_to_pose')
assert client.wait_for_server(20), 'navigate_to_pose not available'
goal = NavigateToPose.Goal()
goal.pose.header.frame_id = 'map'
goal.pose.pose.position.x, goal.pose.pose.position.y = map(float, sys.argv[1:3])
goal.pose.pose.orientation.w = 1.0
sent = client.send_goal_async(goal)
rclpy.spin_until_future_complete(node, sent)
result = sent.result().get_result_async()
rclpy.spin_until_future_complete(node, result, timeout_sec=60)
print('goal result status (4=succeeded):', result.result().status if result.done() else 'timeout')
