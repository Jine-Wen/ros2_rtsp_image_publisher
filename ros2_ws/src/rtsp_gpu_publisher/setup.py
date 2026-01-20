from setuptools import setup

package_name = 'rtsp_gpu_publisher'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', 
            ['launch/rtsp_gpu_publisher.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='arg',
    maintainer_email='none@example.com',
    description='ROS2 RTSP GPU publisher with nvJPEG and GStreamer',
    license='MIT',
    entry_points={
        'console_scripts': [
            # name in ROS2 CLI   = package.module:function
            'rtsp_gpu_publisher_node = rtsp_gpu_publisher.camera_publisher_node:main',
        ],
    },
)
