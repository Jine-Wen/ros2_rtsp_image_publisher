
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument(
            "rtsp_url",
            default_value="rtsp://root:admin1234@192.168.121.139:554/live1s1.sdp",
            description="RTSP stream URL"
        ),
        DeclareLaunchArgument(
            "use_h265",
            default_value="True",
            description="Use H.265 codec"
        ),
        DeclareLaunchArgument(
            "topic_name",
            default_value="/camera/image_cpp/compressed",
            description="ROS topic name"
        ),
        DeclareLaunchArgument(
            "camera_name",
            default_value="cam1",
            description="Camera name"
        ),
        DeclareLaunchArgument(
            "jpeg_quality",
            default_value="95",
            description="JPEG quality"
        ),
        DeclareLaunchArgument(
            "use_hw_decoder",
            default_value="True",
            description="Use GPU decoder"
        ),
        DeclareLaunchArgument(
            "rtsp_transport",
            default_value="udp",
            description="RTSP transport protocol"
        ),
        DeclareLaunchArgument(
            "use_test_pattern",
            default_value="False",
            description="Use test pattern"
        ),
        Node(
            package='rtsp_publisher_cpp',
            executable='rtsp_publisher_cpp',
            name='rtsp_publisher_cpp',
            parameters=[
                {"rtsp_url": LaunchConfiguration("rtsp_url")},
                {"use_h265": LaunchConfiguration("use_h265")},
                {"topic_name": LaunchConfiguration("topic_name")},
                {"camera_name": LaunchConfiguration("camera_name")},
                {"jpeg_quality": LaunchConfiguration("jpeg_quality")},
                {"use_hw_decoder": LaunchConfiguration("use_hw_decoder")},
                {"rtsp_transport": LaunchConfiguration("rtsp_transport")},
                {"use_test_pattern": LaunchConfiguration("use_test_pattern")},
            ]
        )
    ])
