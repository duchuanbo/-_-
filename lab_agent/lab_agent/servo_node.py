from __future__ import annotations

import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class ServoNode(Node):
    def __init__(self):
        super().__init__("servo_node")
        self.sub = self.create_subscription(String, "/servo_cmd", self._on_cmd, 10)
        self.pub_state = self.create_publisher(String, "/servo_state", 10)
        self._angle = 0
        self.get_logger().info("Servo node ready")

    def _on_cmd(self, msg: String):
        data = json.loads(msg.data)
        angle = data.get("angle", 0)
        self._angle = max(0, min(90, angle))
        self.get_logger().info(f"Servo -> {self._angle} degrees")
        self.pub_state.publish(String(data=json.dumps({"angle": self._angle, "ok": True})))


def main():
    rclpy.init(args=None)
    node = ServoNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
