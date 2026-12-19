#!/usr/bin/env python3
"""
Simulated robot for testing the nav stack without hardware or Webots.

Publishes a 360-degree LaserScan of a fixed 8 m x 6 m room with a few
obstacles, perfect odometry (odom -> base_link TF and /odom) and the true pose
on /truth. It follows /cmd_vel like a holonomic robot and also /test_vel
(drive.py), so it can be driven while Nav2's velocity output is connected.

usage: fake_robot.py <scan_topic> <s|u>   (s: /cmd_vel is TwistStamped)
"""
import math
import sys

from geometry_msgs.msg import PoseStamped, TransformStamped, Twist, TwistStamped
from nav_msgs.msg import Odometry
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from tf2_ros import StaticTransformBroadcaster, TransformBroadcaster


def box(x0, y0, x1, y1):
    return [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]


# Wall segments (x0, y0, x1, y1). The robot starts at (0, 0) facing +x.
WALLS = np.array(box(-2, -2, 6, 4) + box(2, 1.5, 2.8, 2.6) + box(3.8, -1.2, 4.4, -0.4)
                 + box(-1.4, 2.6, -0.6, 3.4) + [(0.9, 4, 0.9, 2.9), (6, 1, 4.9, 1)])
DT = 0.02
CMD_TIMEOUT_STEPS = 25   # stop 0.5 s after the last command


class FakeRobot(Node):

    def __init__(self, scan_topic, stamped):
        super().__init__('fake_robot')
        self.pose = [0.0, 0.0, 0.0]
        self.vel = (0.0, 0.0, 0.0)
        self.steps_left = 0
        self.tf = TransformBroadcaster(self)
        self.static_tf = StaticTransformBroadcaster(self)
        st = TransformStamped()
        st.header.stamp = self.get_clock().now().to_msg()
        st.header.frame_id = 'base_link'
        st.child_frame_id = 'base_footprint'
        st.transform.rotation.w = 1.0
        self.static_tf.sendTransform(st)
        self.scan_pub = self.create_publisher(LaserScan, scan_topic, 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.truth_pub = self.create_publisher(PoseStamped, '/truth', 10)
        if stamped:
            self.create_subscription(TwistStamped, '/cmd_vel', lambda m: self.command(m.twist), 10)
        else:
            self.create_subscription(Twist, '/cmd_vel', self.command, 10)
        self.create_subscription(Twist, '/test_vel', self.command, 10)
        self.create_timer(DT, self.step)
        self.create_timer(0.1, self.publish_scan)

    def command(self, twist):
        self.vel = (twist.linear.x, twist.linear.y, twist.angular.z)
        self.steps_left = CMD_TIMEOUT_STEPS

    def step(self):
        self.steps_left -= 1
        if self.steps_left < 0:
            self.vel = (0.0, 0.0, 0.0)
        x, y, a = self.pose
        vx, vy, w = self.vel
        self.pose = [x + (vx * math.cos(a) - vy * math.sin(a)) * DT,
                     y + (vx * math.sin(a) + vy * math.cos(a)) * DT,
                     a + w * DT]
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x, t.transform.translation.y = self.pose[:2]
        t.transform.rotation.z = math.sin(self.pose[2] / 2)
        t.transform.rotation.w = math.cos(self.pose[2] / 2)
        self.tf.sendTransform(t)
        odom = Odometry()
        odom.header = t.header
        odom.child_frame_id = 'base_link'
        odom.pose.pose.position.x, odom.pose.pose.position.y = self.pose[:2]
        odom.pose.pose.orientation = t.transform.rotation
        odom.twist.twist.linear.x, odom.twist.twist.linear.y = vx, vy
        odom.twist.twist.angular.z = w
        self.odom_pub.publish(odom)
        truth = PoseStamped()
        truth.header = t.header
        truth.pose = odom.pose.pose
        self.truth_pub.publish(truth)

    def publish_scan(self):
        n = 360
        x, y, a = self.pose
        angles = a - math.pi + np.arange(n) * 2 * math.pi / n
        dx, dy = np.cos(angles)[:, None], np.sin(angles)[:, None]
        x1, y1 = WALLS[:, 0] - x, WALLS[:, 1] - y
        ex, ey = WALLS[:, 2] - WALLS[:, 0], WALLS[:, 3] - WALLS[:, 1]
        d = dx * ey - dy * ex
        with np.errstate(all='ignore'):
            r = (x1 * ey - y1 * ex) / d
            u = (x1 * dy - y1 * dx) / d
        ranges = np.where((r > 0.02) & (u >= 0) & (u <= 1), r, np.inf).min(1)
        ranges += np.random.normal(0, 0.01, n)
        scan = LaserScan()
        scan.header.stamp = self.get_clock().now().to_msg()
        scan.header.frame_id = 'base_link'
        scan.angle_min = -math.pi
        scan.angle_increment = 2 * math.pi / n
        scan.angle_max = math.pi - scan.angle_increment
        scan.range_min, scan.range_max = 0.05, 12.0
        scan.ranges = [float(v) for v in ranges]
        self.scan_pub.publish(scan)


def main():
    rclpy.init()
    rclpy.spin(FakeRobot(sys.argv[1], sys.argv[2] == 's'))


if __name__ == '__main__':
    main()
