from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():

    return LaunchDescription([
        Node(
            package='rtsp_cpu_publisher_cpp',          # 你的 package 名稱
            executable='rtsp_cpu_publisher_cpp',       # 要跟 CMake add_executable 一致
            name='rtsp_cpu_publisher_cpp',
            parameters=[
                {"rtsp_url": "rtsp://root:admin1234@192.168.121.139:554/live1s1.sdp"},
                {"use_h265": True},
                {"topic_name": "/camera1/gpu/compressed"},
                {"camera_name": "cam1"},
                {"jpeg_quality": 95},
                {"use_hw_decoder": True},              
                {"rtsp_transport": "udp" },
                
            ]
        )
    ])
