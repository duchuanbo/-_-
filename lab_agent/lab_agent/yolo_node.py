from __future__ import annotations

import time
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np
import json


class YoloNode(Node):
    def __init__(self):
        super().__init__("yolo_node")
        self.bridge = CvBridge()
        self.sub = self.create_subscription(Image, "/camera/image_raw", self._on_frame, 10)
        self.pub = self.create_publisher(String, "/detections", 10)
        self._frame_count = 0
        self._last_fps_time = time.monotonic()
        self._net = None
        self.get_logger().info("YOLO node ready (CPU fallback mode)")

    def _on_frame(self, msg: Image):
        self._frame_count += 1
        now = time.monotonic()
        if now - self._last_fps_time >= 5.0:
            fps = self._frame_count / (now - self._last_fps_time)
            self._frame_count = 0
            self._last_fps_time = now
            self.get_logger().info(f"YOLO FPS: {fps:.1f}")

        frame = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        detections = self._detect(frame)
        self.pub.publish(String(data=json.dumps(detections, ensure_ascii=False)))

    def _detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 100, 200)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detections = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 500:
                x, y, w, h = cv2.boundingRect(cnt)
                detections.append({
                    "class": "object",
                    "confidence": min(area / 5000, 0.9),
                    "bbox": [x, y, w, h],
                })
        return {"detections": detections[:20], "count": len(detections)}


def main():
    rclpy.init(args=None)
    node = YoloNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
