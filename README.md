# RTSP Camera Publisher (ROS 2)

一個高效能的 ROS 2 RTSP 攝影機串流發布節點,支援 GPU 硬體解碼(NVDEC)與 CPU 軟體解碼自動切換,專為工業應用設計的穩定模式。

## 功能特色

- ✅ **雙模式解碼器**: 自動嘗試 GPU 硬體解碼(NVDEC),失敗時回退至 CPU 解碼
- ✅ **H.264/H.265 支援**: 支援兩種主流編碼格式
- ✅ **工業級穩定性**: 內建斷線重連機制與停頓偵測
- ✅ **低延遲串流**: 可配置 RTSP 延遲與傳輸協定(TCP/UDP)
- ✅ **即時 FPS 監控**: 每 5 秒顯示效能統計
- ✅ **JPEG 壓縮發布**: 發布 `CompressedImage` 格式,節省頻寬

## 系統需求

### 必要套件

```bash
# ROS 2 (Humble/Iron/Jazzy 等)
sudo apt update
sudo apt install ros-${ROS_DISTRO}-rclcpp ros-${ROS_DISTRO}-sensor-msgs

# OpenCV with GStreamer 支援
sudo apt install libopencv-dev

# GStreamer 完整套件
sudo apt install \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    libgstreamer1.0-dev \
    libgstreamer-plugins-base1.0-dev
```

### GPU 硬體解碼(選用)

如需使用 NVIDIA GPU 解碼(NVDEC),請安裝:

```bash
# NVIDIA GStreamer 外掛
sudo apt install gstreamer1.0-nvidia

# 確認 CUDA 與 驅動程式已正確安裝
nvidia-smi
```

## 編譯安裝

### 1. 建立 ROS 2 工作空間

```bash
mkdir -p ~/ros2_ws/src
cd ~/ros2_ws/src
```

### 2. 複製程式碼

將 `rtsp_cpu_publisher_cpp.cpp` 與 launch 檔案放置於:

```
~/ros2_ws/src/rtsp_cpu_publisher_cpp/
├── CMakeLists.txt
├── package.xml
├── src/
│   └── rtsp_cpu_publisher_cpp.cpp
└── launch/
    └── rtsp_launch.py
```

### 3. CMakeLists.txt 範例

```cmake
cmake_minimum_required(VERSION 3.8)
project(rtsp_cpu_publisher_cpp)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(OpenCV REQUIRED)

add_executable(rtsp_cpu_publisher_cpp src/rtsp_cpu_publisher_cpp.cpp)

ament_target_dependencies(rtsp_cpu_publisher_cpp
  rclcpp
  sensor_msgs
)

target_link_libraries(rtsp_cpu_publisher_cpp ${OpenCV_LIBS})

install(TARGETS rtsp_cpu_publisher_cpp
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
```

### 4. 編譯

```bash
cd ~/ros2_ws
colcon build --packages-select rtsp_cpu_publisher_cpp
source install/setup.bash
```

## 使用方式

### 方法一: 使用 Launch 檔案(推薦)

```bash
ros2 launch rtsp_cpu_publisher_cpp rtsp_launch.py
```

### 方法二: 直接執行節點

```bash
ros2 run rtsp_cpu_publisher_cpp rtsp_cpu_publisher_cpp \
  --ros-args \
  -p rtsp_url:="rtsp://username:password@192.168.1.100:554/stream" \
  -p camera_name:="cam1" \
  -p use_h265:=true \
  -p use_hw_decoder:=true \
  -p topic_name:="/camera1/gpu/compressed"
```

## 參數說明

| 參數名稱 | 類型 | 預設值 | 說明 |
|---------|------|--------|------|
| `camera_name` | string | `"cam1"` | 攝影機識別名稱 |
| `rtsp_url` | string | `""` | RTSP 串流 URL |
| `topic_name` | string | `"/camera/image/compressed"` | ROS 2 發布主題名稱 |
| `use_h265` | bool | `true` | 使用 H.265(true) 或 H.264(false) |
| `use_hw_decoder` | bool | `true` | 啟用 GPU 硬體解碼 |
| `rtsp_transport` | string | `"tcp"` | 傳輸協定: `"tcp"` 或 `"udp"` |
| `rtsp_latency` | int | `200` | RTSP 緩衝延遲(毫秒) |
| `target_fps` | int | `30` | 目標影格率 |
| `jpeg_quality` | int | `95` | JPEG 壓縮品質(1-100) |

### RTSP URL 格式範例

```bash
# 一般格式
rtsp://username:password@IP:PORT/stream_path

# 實際範例
rtsp://admin:12345@192.168.1.100:554/live1s1.sdp
rtsp://root:admin1234@192.168.121.139:554/live1s1.sdp
```

## 訂閱影像

```bash
# 查看發布的主題
ros2 topic list

# 檢視影像資訊
ros2 topic echo /camera1/gpu/compressed --no-arr

# 使用 rqt_image_view 顯示影像
ros2 run rqt_image_view rqt_image_view /camera1/gpu/compressed
```

## 架構說明

### 解碼器自動切換

1. **優先使用 GPU Pipeline** (NVDEC):
   ```
   rtspsrc → rtph265depay → h265parse → nvh265dec → videoconvert → appsink
   ```

2. **GPU 失敗時回退至 CPU Pipeline**:
   ```
   rtspsrc → rtph265depay → h265parse → avdec_h265 → videoconvert → appsink
   ```

### 效能監控

每 5 秒自動輸出:
```
[cam1] Frames=1523 | FPS=30.0 | Decoder=NVDEC (GPU)
```

## 疑難排解

### 問題 1: 無法開啟 RTSP 串流

**檢查清單:**
```bash
# 1. 測試 RTSP URL 是否有效
ffplay rtsp://your_url

# 2. 確認 GStreamer 安裝完整
gst-inspect-1.0 rtspsrc

# 3. 檢查網路連線與防火牆
ping 192.168.1.100
```

### 問題 2: GPU 解碼失敗

**解決方案:**
```bash
# 1. 檢查 NVIDIA 外掛
gst-inspect-1.0 nvh264dec
gst-inspect-1.0 nvh265dec

# 2. 驗證 CUDA 環境
nvidia-smi

# 3. 若無 GPU,程式會自動回退至 CPU 解碼
```

### 問題 3: FPS 不穩定

**調整參數:**
```python
# 在 launch 檔案中調整
{"rtsp_latency": 500},      # 增加緩衝
{"rtsp_transport": "tcp"},  # 使用 TCP 提升穩定性
{"target_fps": 25}          # 降低目標 FPS
```
