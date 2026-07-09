from __future__ import annotations

import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


KNOWN_FACES = {
    "dcb": "实验室管理员",
    "teacher": "指导老师",
}


class GreetNode(Node):
    def __init__(self):
        super().__init__("greet_node")
        self.sub = self.create_subscription(String, "/face_id", self._on_face, 10)
        self.pub_greeting = self.create_publisher(String, "/greeting", 10)
        self._seen = set()
        self.get_logger().info("Greet node ready")

    def _on_face(self, msg: String):
        data = json.loads(msg.data)
        faces = data.get("faces", [])
        for face in faces:
            identity = face.get("identity", "unknown")
            name = face.get("name", "未知访客")
            if identity in self._seen:
                continue
            self._seen.add(identity)
            greeting = f"你好，{name}！今天需要我帮忙做什么？"
            self.get_logger().info(f"Greeting: {greeting}")
            self.pub_greeting.publish(String(data=json.dumps({
                "greeting": greeting, "identity": identity, "name": name,
            }, ensure_ascii=False)))

            if len(self._seen) > 20:
                self._seen = set(list(self._seen)[-5:])


def main():
    rclpy.init(args=None)
    node = GreetNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
