from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(package="lab_agent", executable="camera_node", name="camera_node", output="screen"),
        Node(package="lab_agent", executable="yolo_node", name="yolo_node", output="screen"),
        Node(package="lab_agent", executable="face_node", name="face_node", output="screen"),
        Node(package="lab_agent", executable="follow_node", name="follow_node", output="screen"),
        Node(package="lab_agent", executable="servo_node", name="servo_node", output="screen"),
        Node(package="lab_agent", executable="greet_node", name="greet_node", output="screen"),
    ])
