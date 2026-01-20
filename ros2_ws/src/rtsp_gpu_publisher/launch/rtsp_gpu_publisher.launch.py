from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, TextSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([

        DeclareLaunchArgument(
            'camera_name',
            default_value='cam1',
            description='Camera identifier'
        ),

        DeclareLaunchArgument(
            'rtsp_url',
            default_value='rtsp://root:admin1234@192.168.121.139:554/live1s1.sdp',
            description='RTSP stream URL'
        ),

        DeclareLaunchArgument(
            'topic_name',
            default_value='/camera1/gpu_py/compressed',
            description='ROS2 topic name for compressed images'
        ),

        DeclareLaunchArgument(
            'use_h265',
            default_value='true',
            description='Use H.265/HEVC decoder (true) or H.264/AVC (false)'
        ),

        DeclareLaunchArgument(
            'use_test_pattern',
            default_value='false',
            description='Use test pattern instead of RTSP stream'
        ),

        DeclareLaunchArgument(
            'use_gpu_encode',
            default_value='true',
            description='Use nvJPEG GPU encoding (true) or CPU encoding (false)'
        ),

        DeclareLaunchArgument(
            'jpeg_quality',
            default_value='95',
            description='JPEG quality (0-100)'
        ),

        Node(
            package='rtsp_gpu_publisher',
            executable='rtsp_gpu_publisher_node',
            name='rtsp_camera_publisher',
            parameters=[{
                'camera_name': LaunchConfiguration('camera_name'),
                'rtsp_url': LaunchConfiguration('rtsp_url'),
                'topic_name': LaunchConfiguration('topic_name'),
                'use_h265': LaunchConfiguration('use_h265'),
                'use_test_pattern': LaunchConfiguration('use_test_pattern'),
                'use_gpu_encode': LaunchConfiguration('use_gpu_encode'),
                'jpeg_quality': LaunchConfiguration('jpeg_quality'),
            }],
            output='screen',
            emulate_tty=True,
            arguments=['--ros-args', '--log-level', 'INFO']
        )
    ])