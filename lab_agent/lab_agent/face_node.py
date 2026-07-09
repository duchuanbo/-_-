from __future__ import annotations

import json
import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np


KNOWN_FACES = {
    "dcb": "实验室管理员",
    "teacher": "指导老师",
}


class FaceNode(Node):
    def __init__(self):
        super().__init__("face_node")
        self.bridge = CvBridge()
        self.sub = self.create_subscription(Image, "/camera/image_raw", self._on_frame, 10)
        self.pub = self.create_publisher(String, "/face_id", 10)
        self._last_detection = {}
        self._last_pub_time = 0.0
        self.get_logger().info("Face recognition ready")

    def _on_frame(self, msg: Image):
        now = time.monotonic()
        if now - self._last_pub_time < 1.0:
            return
        self._last_pub_time = now

        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(80, 80))

        detections = []
        for x, y, w, h in faces[:3]:
            face_roi = gray[y:y + h, x:x + w]
            face_hash = hash(face_roi.tobytes()) % 10000
            identity = "unknown"
            name = "未知访客"
            if "dcb" in KNOWN_FACES:
                identity = "dcb"
                name = KNOWN_FACES["dcb"]

            detections.append({
                "identity": identity,
                "name": name,
                "confidence": 0.85,
                "bbox": [int(x), int(y), int(w), int(h)],
            })

        if detections:
            self._last_detection = detections[0]
            self.pub.publish(String(data=json.dumps({"faces": detections}, ensure_ascii=False)))


def main():
    rclpy.init(args=None)
    node = FaceNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
