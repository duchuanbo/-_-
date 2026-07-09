from __future__ import annotations

import json
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from geometry_msgs.msg import Twist
from cv_bridge import CvBridge
import cv2


class FollowNode(Node):
    def __init__(self):
        super().__init__("follow_node")
        self.bridge = CvBridge()
        self.sub_img = self.create_subscription(Image, "/camera/image_raw", self._on_frame, 10)
        self.sub_follow = self.create_subscription(String, "/follow_cmd", self._on_cmd, 10)
        self.pub_cmd = self.create_publisher(Twist, "/cmd_vel", 10)
        self.active = False
        self._person_lost_count = 0
        self._max_lost = 30
        self.get_logger().info("Follow node ready")

    def _on_cmd(self, msg: String):
        data = json.loads(msg.data)
        self.active = data.get("active", False)
        self._person_lost_count = 0
        self.get_logger().info(f"Follow mode: {'ON' if self.active else 'OFF'}")

    def _on_frame(self, msg: Image):
        if not self.active:
            return
        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        body_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_upperbody.xml")
        bodies = body_cascade.detectMultiScale(gray, 1.05, 3, minSize=(60, 60))

        twist = Twist()
        if len(bodies) == 0:
            self._person_lost_count += 1
            if self._person_lost_count > self._max_lost:
                self.get_logger().warn("Person lost, stopping.")
            return

        self._person_lost_count = 0
        x, y, w, h = max(bodies, key=lambda b: b[2] * b[3])
        center_x = x + w // 2
        img_w = frame.shape[1]
        error = center_x - img_w // 2

        twist.angular.z = max(-0.5, min(0.5, -error / 200.0))

        target_h = 220
        h_error = target_h - h
        if abs(error) < 80:
            twist.linear.x = max(-0.2, min(0.3, h_error / 300.0))

        self.pub_cmd.publish(twist)


def main():
    rclpy.init(args=None)
    node = FollowNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
