#!/usr/bin/env python3
"""
ROS2 RTSP Camera Publisher with nvJPEG GPU encoding
Compatible with existing rtsp_publisher package structure
"""
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from sensor_msgs.msg import CompressedImage
import cv2
import numpy as np
from threading import Thread
import time
import cProfile
import pstats
import io
import signal
import sys

try:
    from nvjpeg import NvJpeg
    NVJPEG_AVAILABLE = True
except ImportError:
    NVJPEG_AVAILABLE = False
    print("⚠️ pynvjpeg not available, falling back to CPU encoding")


class RTSPCameraPublisher(Node):
    def __init__(self):
        super().__init__('rtsp_publisher_node')
        
        # Declare parameters
        self.declare_parameter('camera_name', 'cam1')
        self.declare_parameter('rtsp_url', 'rtsp://root:admin1234@192.168.1.100:554/live1s1.sdp')
        self.declare_parameter('topic_name', '/camera/image/compressed')
        self.declare_parameter('use_h265', True)
        self.declare_parameter('use_test_pattern', False)
        self.declare_parameter('use_gpu_encode', True)
        self.declare_parameter('use_hw_decoder', False)
        self.declare_parameter('jpeg_quality', 95)
        
        # Get parameters (handle string to bool conversion)
        self.camera_name = self.get_parameter('camera_name').value
        self.rtsp_url = self.get_parameter('rtsp_url').value
        self.topic_name = self.get_parameter('topic_name').value
        
        # Convert string parameters to bool
        use_h265_param = self.get_parameter('use_h265').value
        self.use_h265 = use_h265_param if isinstance(use_h265_param, bool) else use_h265_param.lower() == 'true'
        
        use_test_param = self.get_parameter('use_test_pattern').value
        self.use_test_pattern = use_test_param if isinstance(use_test_param, bool) else use_test_param.lower() == 'true'
        
        use_gpu_param = self.get_parameter('use_gpu_encode').value
        use_gpu_bool = use_gpu_param if isinstance(use_gpu_param, bool) else use_gpu_param.lower() == 'true'
        self.use_gpu_encode = use_gpu_bool and NVJPEG_AVAILABLE

        use_hw_dec_param = self.get_parameter('use_hw_decoder').value
        self.use_hw_decoder = use_hw_dec_param if isinstance(use_hw_dec_param, bool) else use_hw_dec_param.lower() == 'true'

        self.jpeg_quality = int(self.get_parameter('jpeg_quality').value)
        
        self.get_logger().info(f'Camera: {self.camera_name}')
        self.get_logger().info(f'RTSP URL: {self.rtsp_url}')
        self.get_logger().info(f'HW Decoder: {self.use_hw_decoder}')
        self.get_logger().info(f'GPU Encode: {self.use_gpu_encode}')
        
        # Setup publisher with QoS
        qos = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST
        )
        self.publisher = self.create_publisher(CompressedImage, self.topic_name, qos)
        
        # Initialize nvJPEG if available
        if self.use_gpu_encode:
            try:
                self.nvjpeg = NvJpeg()
                self.get_logger().info('✅ nvJPEG initialized successfully')
            except Exception as e:
                self.get_logger().warn(f'❌ nvJPEG init failed: {e}, falling back to CPU')
                self.use_gpu_encode = False
        
        # Setup GStreamer pipeline
        if self.use_test_pattern:
            self.pipeline = (
                "videotestsrc pattern=ball ! "
                "video/x-raw,format=BGR,width=1280,height=720,framerate=30/1 ! "
                "appsink drop=true max-buffers=1 sync=false"
            )
            self.get_logger().info('🎬 Using test pattern (no RTSP needed)')
        elif self.use_hw_decoder:
            # GPU decoding pipeline (NVDEC), falls back to CPU if it fails
            if self.use_h265:
                gpu_pipeline = (
                    f"rtspsrc location={self.rtsp_url} latency=100 protocols=udp drop-on-latency=true ! "
                    "rtph265depay ! h265parse ! nvh265dec ! videoconvert ! "
                    "queue max-size-buffers=1 leaky=downstream ! "
                    "video/x-raw,format=BGR ! "
                    "appsink drop=true max-buffers=1 sync=false"
                )
            else:
                gpu_pipeline = (
                    f"rtspsrc location={self.rtsp_url} latency=0 protocols=udp drop-on-latency=true ! "
                    "rtph264depay ! h264parse ! nvh264dec ! videoconvert ! "
                    "video/x-raw,format=BGR ! "
                    "appsink drop=true max-buffers=1 sync=false"
                )
            # Try GPU pipeline first
            self.get_logger().info('Trying GPU (NVDEC) pipeline...')
            test_cap = cv2.VideoCapture(gpu_pipeline, cv2.CAP_GSTREAMER)
            if test_cap.isOpened():
                self.pipeline = gpu_pipeline
                test_cap.release()
                self.get_logger().info('✅ GPU (NVDEC) pipeline selected')
            else:
                test_cap.release()
                self.get_logger().warn('⚠️ GPU pipeline failed, falling back to CPU decoder')
                self.use_hw_decoder = False
                if self.use_h265:
                    self.pipeline = (
                        f"rtspsrc location={self.rtsp_url} latency=100 protocols=udp drop-on-latency=true ! "
                        "rtph265depay ! h265parse ! avdec_h265 ! videoconvert ! "
                        "queue max-size-buffers=1 leaky=downstream ! "
                        "video/x-raw,format=BGR ! "
                        "appsink drop=true max-buffers=1 sync=false"
                    )
                else:
                    self.pipeline = (
                        f"rtspsrc location={self.rtsp_url} latency=0 protocols=udp drop-on-latency=true ! "
                        "rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! "
                        "video/x-raw,format=BGR ! "
                        "appsink drop=true max-buffers=1 sync=false"
                    )
                self.get_logger().info('✅ CPU pipeline selected (fallback)')
        elif self.use_h265:
            self.pipeline = (
                f"rtspsrc location={self.rtsp_url} latency=100 protocols=udp drop-on-latency=true ! "
                "rtph265depay ! h265parse ! avdec_h265 ! videoconvert ! "
                "queue max-size-buffers=1 leaky=downstream ! "
                "video/x-raw,format=BGR ! "
                "appsink drop=true max-buffers=1 sync=false"
            )
            self.get_logger().info('Using H.265/HEVC decoder')
        else:
            self.pipeline = (
                f"rtspsrc location={self.rtsp_url} latency=0 protocols=udp drop-on-latency=true ! "
                "rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! "
                "video/x-raw,format=BGR ! "
                "appsink drop=true max-buffers=1 sync=false"
            )
            self.get_logger().info('Using H.264/AVC decoder')
        
        self.get_logger().info('Opening video stream...')
        self.cap = cv2.VideoCapture(self.pipeline, cv2.CAP_GSTREAMER)
        
        if not self.cap.isOpened():
            self.get_logger().error('❌ Failed to open video stream')
            raise RuntimeError('Failed to open video stream')
        
        # Start streaming thread
        self.running = True
        self.thread = Thread(target=self.stream_loop, daemon=True)
        self.thread.start()
        self.get_logger().info('✅ Streaming started')
    
    def stream_loop(self):
        """Main streaming loop"""
        frame_count = 0
        start_time = time.time()
        last_log_time = start_time
        
        while self.running:
            if not rclpy.ok():
                break
                
            ret, frame = self.cap.read()
            if not ret or frame is None:
                self.get_logger().warn('Failed to read frame', throttle_duration_sec=1.0)
                time.sleep(0.002)
                continue
            
            try:
                # Create message
                msg = CompressedImage()
                msg.header.stamp = self.get_clock().now().to_msg()
                msg.header.frame_id = self.camera_name
                msg.format = 'jpeg'
                
                # Encode
                if self.use_gpu_encode:
                    try:
                        # nvJPEG encoding
                        jpeg_bytes = self.nvjpeg.encode(frame, self.jpeg_quality)
                        msg.data = jpeg_bytes
                    except Exception as e:
                        self.get_logger().warn(
                            f'nvJPEG encode failed: {e}, using CPU', 
                            throttle_duration_sec=5.0
                        )
                        _, buffer = cv2.imencode('.jpg', frame, 
                                                [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
                        msg.data = buffer.tobytes()
                else:
                    # CPU encoding
                    _, buffer = cv2.imencode('.jpg', frame, 
                                            [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality])
                    msg.data = buffer.tobytes()
                
                # Publish
                if rclpy.ok():
                    self.publisher.publish(msg)
                    frame_count += 1
                
                # Log FPS every 5 seconds
                current_time = time.time()
                if current_time - last_log_time >= 5.0:
                    elapsed = current_time - start_time
                    fps = frame_count / elapsed
                    encode_method = "GPU (nvJPEG)" if self.use_gpu_encode else "CPU"
                    self.get_logger().info(
                        f'Published {frame_count} frames | FPS: {fps:.1f} | Encoding: {encode_method}'
                    )
                    last_log_time = current_time
                    
            except Exception as e:
                if rclpy.ok():
                    self.get_logger().error(f'Error in stream loop: {e}')
                time.sleep(0.1)
        
        self.get_logger().info('Stream loop ended')
    
    def destroy_node(self):
        """Cleanup"""
        self.get_logger().info('Shutting down...')
        self.running = False
        if hasattr(self, 'thread'):
            self.thread.join(timeout=2.0)
        if hasattr(self, 'cap') and self.cap is not None:
            self.cap.release()
        super().destroy_node()


def signal_handler(sig, frame):
    global pr, node, executor
    pr.disable()
    s = io.StringIO()
    sortby = 'tottime'
    ps = pstats.Stats(pr, stream=s).sort_stats(sortby)
    ps.print_stats()
    print(s.getvalue())
    try:
        node.destroy_node()
    except Exception:
        pass
    if rclpy.ok():
        rclpy.shutdown()
    sys.exit(0)

def main(args=None):
    global pr, node, executor
    rclpy.init(args=args)
    node = None
    try:
        node = RTSPCameraPublisher()
        executor = rclpy.executors.MultiThreadedExecutor()
        executor.add_node(node)

        pr = cProfile.Profile()
        pr.enable()

        signal.signal(signal.SIGINT, signal_handler)

        executor.spin()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        if node is not None:
            node.get_logger().error(f'Error: {e}')
        else:
            print(f'Error: {e}')
    finally:
        if node is not None:
            try:
                node.destroy_node()
            except:
                pass
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()