from setuptools import find_packages, setup

package_name = "lab_agent"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/lab_agent.launch.py"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="dcb",
    maintainer_email="dcb@k1.local",
    description="K1 Lab Assistant agent runtime.",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "lab_agent_api = lab_agent.agent_api:main",
            "lab_gateway = lab_agent.ros_gateway:main",
            "camera_node = lab_agent.camera_node:main",
            "yolo_node = lab_agent.yolo_node:main",
            "face_node = lab_agent.face_node:main",
            "follow_node = lab_agent.follow_node:main",
            "servo_node = lab_agent.servo_node:main",
            "greet_node = lab_agent.greet_node:main",
        ],
    },
)
