#include <chrono>
#include <thread>
#include <atomic>
#include <string>
#include <vector>
#include <iostream>
#include <sstream>

#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/compressed_image.hpp>

#include <opencv2/opencv.hpp>

using namespace std::chrono_literals;

// ============================================================================
// RtspCameraPublisher Node (Industrial Stable Mode A)
// ============================================================================

class RtspCameraPublisher : public rclcpp::Node
{
public:
    RtspCameraPublisher()
        : Node("rtsp_publisher_cpp"),
          frame_count_(0),
          running_(false)
    {
        start_time_ = std::chrono::steady_clock::now();

        // Parameters
        declare_parameter<std::string>("camera_name", "cam1");
        declare_parameter<std::string>("rtsp_url", "");
        declare_parameter<std::string>("topic_name", "/camera/image/compressed");

        declare_parameter<bool>("use_h265", true);
        declare_parameter<bool>("use_hw_decoder", true);
        declare_parameter<bool>("use_test_pattern", false);
        declare_parameter<std::string>("rtsp_transport", "tcp");
        declare_parameter<int>("rtsp_latency", 200);
        declare_parameter<int>("target_fps", 30);
        declare_parameter<int>("jpeg_quality", 95);

        camera_name_ = get_parameter("camera_name").as_string();
        rtsp_url_    = get_parameter("rtsp_url").as_string();
        topic_name_  = get_parameter("topic_name").as_string();
        use_h265_    = get_parameter("use_h265").as_bool();
        use_hw_decoder_ = get_parameter("use_hw_decoder").as_bool();
        use_test_pattern_ = get_parameter("use_test_pattern").as_bool();
        rtsp_transport_ = get_parameter("rtsp_transport").as_string();
        rtsp_latency_ = get_parameter("rtsp_latency").as_int();
        target_fps_   = get_parameter("target_fps").as_int();
        jpeg_quality_ = get_parameter("jpeg_quality").as_int();

        // Log
        RCLCPP_INFO(get_logger(), "========================================");
        RCLCPP_INFO(get_logger(), "RTSP Camera Publisher Configuration:");
        RCLCPP_INFO(get_logger(), "  Camera Name   : %s", camera_name_.c_str());
        RCLCPP_INFO(get_logger(), "  RTSP URL      : %s",
                    use_test_pattern_ ? "(test pattern)" : rtsp_url_.c_str());
        if (use_test_pattern_) {
            RCLCPP_INFO(get_logger(), "  Test Pattern  : YES (videotestsrc)");
        }
        RCLCPP_INFO(get_logger(), "  Decoder (req) : %s",
                    use_test_pattern_ ? "N/A" : use_hw_decoder_ ? "NVDEC (GPU)" : "CPU");
        RCLCPP_INFO(get_logger(), "  JPEG Quality  : %d", jpeg_quality_);
        RCLCPP_INFO(get_logger(), "  Target FPS    : %d", target_fps_);
        RCLCPP_INFO(get_logger(), "========================================");

        // Publisher
        rclcpp::QoS qos(rclcpp::KeepLast(1));
        qos.best_effort();
        qos.durability_volatile();
        publisher_ = create_publisher<sensor_msgs::msg::CompressedImage>(topic_name_, qos);

        // Test pattern bypasses RTSP and GPU/CPU selection entirely
        if (use_test_pattern_) {
            RCLCPP_INFO(get_logger(), "🎬 Test pattern mode: using videotestsrc (no RTSP needed)");
            pipeline_ = buildTestPipeline();
            cap_.open(pipeline_, cv::CAP_GSTREAMER);
            use_hw_decoder_ = false;
            if (!cap_.isOpened()) {
                throw std::runtime_error("❌ Cannot open test pattern pipeline!");
            }
        } else if (use_hw_decoder_) {
            // Try GPU first, fall back to CPU
            pipeline_ = buildGpuPipeline();
            cap_.open(pipeline_, cv::CAP_GSTREAMER);

            if (!cap_.isOpened()) {
                RCLCPP_WARN(get_logger(), "GPU pipeline failed. Trying CPU...");
                pipeline_ = buildCpuPipeline();
                cap_.open(pipeline_, cv::CAP_GSTREAMER);

                if (!cap_.isOpened()) {
                    throw std::runtime_error("❌ Cannot open RTSP stream!");
                }

                use_hw_decoder_ = false;
                RCLCPP_INFO(get_logger(), "✅ Fallback to CPU decoding succeeded.");
            } else {
                RCLCPP_INFO(get_logger(), "✅ GPU (NVDEC) pipeline opened successfully.");
            }
        } else {
            // CPU-only
            pipeline_ = buildCpuPipeline();
            cap_.open(pipeline_, cv::CAP_GSTREAMER);

            if (!cap_.isOpened()) {
                throw std::runtime_error("❌ Cannot open RTSP stream (CPU pipeline)!");
            }

            RCLCPP_INFO(get_logger(), "✅ CPU pipeline opened successfully.");
        }

        RCLCPP_INFO(get_logger(), "  Decoder (final): %s",
                    use_test_pattern_ ? "N/A (test pattern)" :
                    use_hw_decoder_   ? "NVDEC (GPU)" : "CPU (avdec)");

        running_.store(true);

        // Start worker thread
        worker_ = std::thread(&RtspCameraPublisher::streamLoop, this);

        // FPS monitor
        fps_timer_ = create_wall_timer(
            5s, std::bind(&RtspCameraPublisher::printFpsCallback, this));
    }

    ~RtspCameraPublisher()
    {
        running_.store(false);
        if (worker_.joinable()) worker_.join();
        cap_.release();
        std::cout << "[rtsp_publisher_cpp] Node destructed cleanly." << std::endl;
    }
    void on_shutdown()
    {
        RCLCPP_INFO(this->get_logger(), "==========================================");
        RCLCPP_INFO(this->get_logger(), " Shutting down RTSP Camera Publisher...");
        RCLCPP_INFO(this->get_logger(), " Camera Name: %s", camera_name_.c_str());
        RCLCPP_INFO(this->get_logger(), " Total Frames Published: %lu", frame_count_.load());
        RCLCPP_INFO(this->get_logger(), " Stopping worker thread...");
        RCLCPP_INFO(this->get_logger(), "==========================================");

        running_.store(false);

        if (worker_.joinable()) {
            worker_.join();
            RCLCPP_INFO(this->get_logger(), "✔ Worker thread stopped");
        }

        cap_.release();
        RCLCPP_INFO(this->get_logger(), "✔ VideoCapture released");

        RCLCPP_INFO(this->get_logger(), " Shutdown completed.");
    }


private:

    // ==========================================================================
    // Build GPU Pipeline
    // ==========================================================================
    std::string buildGpuPipeline()
    {
        std::stringstream ss;

        ss << "rtspsrc location=" << rtsp_url_
           << " latency=" << rtsp_latency_
           << " protocols=" << rtsp_transport_
           << " ! ";

        if (use_h265_)
            ss << "rtph265depay ! h265parse ! nvh265dec ! ";
        else
            ss << "rtph264depay ! h264parse ! nvh264dec ! ";

        ss << "videoconvert ! video/x-raw,format=BGR ! "
           << "queue max-size-buffers=5 leaky=downstream ! "
           << "videorate ! video/x-raw,framerate=" << target_fps_ << "/1 ! "
           << "appsink drop=true max-buffers=1 sync=false";

        return ss.str();
    }

    // ==========================================================================
    // Build CPU Pipeline
    // ==========================================================================
    std::string buildCpuPipeline()
    {
        std::stringstream ss;

        ss << "rtspsrc location=" << rtsp_url_
           << " latency=" << rtsp_latency_
           << " protocols=" << rtsp_transport_
           << " ! ";

        if (use_h265_)
            ss << "rtph265depay ! h265parse ! avdec_h265 ! ";
        else
            ss << "rtph264depay ! h264parse ! avdec_h264 ! ";

        ss << "videoconvert n-threads=4 ! video/x-raw,format=BGR ! "
           << "videorate ! video/x-raw,framerate=" << target_fps_ << "/1 ! "
           << "appsink drop=true max-buffers=1 sync=false";

        return ss.str();
    }

    // ==========================================================================
    // Build Test Pattern Pipeline (no RTSP needed)
    // ==========================================================================
    std::string buildTestPipeline()
    {
        std::stringstream ss;
        ss << "videotestsrc pattern=ball ! "
           << "video/x-raw,format=BGR,width=1280,height=720,framerate=" << target_fps_ << "/1 ! "
           << "appsink drop=true max-buffers=1 sync=false";
        return ss.str();
    }

    // ==========================================================================
    // Reopen
    // ==========================================================================
    bool reopenCapture(const std::string &reason)
    {
        cap_.release();

        RCLCPP_WARN(get_logger(),
            "Reopening RTSP stream (reason=%s)...", reason.c_str());

        cap_.open(pipeline_, cv::CAP_GSTREAMER);

        if (cap_.isOpened())
        {
            RCLCPP_INFO(get_logger(),
                "Reopen succeeded. Backend=%s fps=%.2f",
                cap_.getBackendName().c_str(),
                cap_.get(cv::CAP_PROP_FPS));
            return true; 
        }

        RCLCPP_ERROR(get_logger(), "Reopen failed!");
        return false;
    }

    // ==========================================================================
    // Streaming Loop (Industrial Stable Mode A)
    // ==========================================================================
    void streamLoop()
    {
        RCLCPP_INFO(get_logger(), "Streaming loop started (Industrial Stable Mode A)...");

        cv::Mat frame;

        const int JPEG_QUALITY = jpeg_quality_;
        std::vector<int> encode_params = {cv::IMWRITE_JPEG_QUALITY, JPEG_QUALITY};

        uint64_t consec_fail = 0;
        uint64_t total_fail = 0;

        auto last_success_tp = std::chrono::steady_clock::now();

        const int64_t MAX_STALL_MS = 1500;      // 允許 GPU 最大停頓 1.5 秒
        const uint64_t MAX_CONSEC_FAIL = 2000;  // 允許 2000 次 read fail

        while (rclcpp::ok() && running_.load())
        {
            bool ok = cap_.read(frame);

            if (!ok || frame.empty())
            {
                total_fail++;
                consec_fail++;

                auto now_tp = std::chrono::steady_clock::now();
                int64_t stall_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
                    now_tp - last_success_tp).count();

                RCLCPP_WARN(get_logger(),
                    "⚠ Failed to read frame (total_fail=%lu, consec_fail=%lu) | No-success-duration = %ld ms",
                    total_fail, consec_fail, stall_ms);

                if (stall_ms > MAX_STALL_MS || consec_fail > MAX_CONSEC_FAIL)
                {
                    RCLCPP_WARN(get_logger(),
                        "❗ Severe stall: stall=%ld ms, consec_fail=%lu → Reconnecting...",
                        stall_ms, consec_fail);

                    if (!reopenCapture("industrial_stall"))
                    {
                        RCLCPP_ERROR(get_logger(),
                            "❌ Reopen failed — retry in 2 seconds...");
                        std::this_thread::sleep_for(2s);
                    }

                    consec_fail = 0;
                    last_success_tp = std::chrono::steady_clock::now();
                }

                std::this_thread::sleep_for(1ms);
                continue;
            }

            consec_fail = 0;
            last_success_tp = std::chrono::steady_clock::now();

            sensor_msgs::msg::CompressedImage msg;
            msg.header.stamp = now();
            msg.header.frame_id = camera_name_;
            msg.format = "jpeg";

            cv::imencode(".jpg", frame, msg.data, encode_params);
            publisher_->publish(msg);

            frame_count_++;
        }

        RCLCPP_INFO(get_logger(), "Streaming loop exited.");
    }

    // ==========================================================================
    // FPS Print
    // ==========================================================================
    void printFpsCallback()
    {
        static uint64_t last_count = 0;
        static auto last_time = std::chrono::steady_clock::now();

        uint64_t count_now = frame_count_.load();
        auto now_time = std::chrono::steady_clock::now();
        auto diff_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
                           now_time - last_time).count();

        if (diff_ms > 0) {
            double fps = (count_now - last_count) * 1000.0 / diff_ms;
            RCLCPP_INFO(get_logger(),
                        "[%s] Frames=%lu | FPS=%.1f | Decoder=%s",
                        camera_name_.c_str(),
                        count_now,
                        fps,
                        use_hw_decoder_ ? "NVDEC (GPU)" : "CPU");
        }

        last_count = count_now;
        last_time = now_time;
    }


private:

    rclcpp::Publisher<sensor_msgs::msg::CompressedImage>::SharedPtr publisher_;
    rclcpp::TimerBase::SharedPtr fps_timer_;

    std::string camera_name_;
    std::string rtsp_url_;
    std::string topic_name_;
    std::string rtsp_transport_;
    bool        use_h265_;
    bool        use_hw_decoder_;
    bool        use_test_pattern_;
    int         rtsp_latency_;
    int         target_fps_;
    int         jpeg_quality_;

    cv::VideoCapture cap_;
    std::string pipeline_;

    std::atomic<uint64_t> frame_count_;
    std::atomic<bool> running_;
    std::thread worker_;

    std::chrono::steady_clock::time_point start_time_;
};

// ============================================================================
// Main
// ============================================================================
int main(int argc, char **argv)
{
    rclcpp::init(argc, argv);

    auto node = std::make_shared<RtspCameraPublisher>();

    rclcpp::spin(node);

    node->on_shutdown();

    rclcpp::shutdown();
    return 0;
}

