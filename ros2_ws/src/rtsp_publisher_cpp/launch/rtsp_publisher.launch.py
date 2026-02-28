from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():

    return LaunchDescription([
        Node(
            package='rtsp_publisher_cpp',
            executable='rtsp_publisher_cpp',
            name='rtsp_publisher_cpp',
            parameters=[
                {"rtsp_url": "rtsp://root:admin1234@192.168.121.139:554/live1s1.sdp"},
                {"use_h265": True},
                {"topic_name": "/camera/image_cpp/compressed"},
                {"camera_name": "cam1"},
                {"jpeg_quality": 95},
                {"use_hw_decoder": True},
                {"rtsp_transport": "udp"},
                {"use_test_pattern": False},
            ]
        )
    ])
