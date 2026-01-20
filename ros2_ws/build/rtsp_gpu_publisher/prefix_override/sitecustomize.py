import sys
if sys.prefix == '/usr':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/root/ros2_rtsp_image_publisher/ros2_ws/install/rtsp_gpu_publisher'
