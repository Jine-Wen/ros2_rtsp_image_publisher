# ROS 2 RTSP Image Publisher

Convert any RTSP camera stream into a ROS 2 `CompressedImage` topic — with optional GPU acceleration that **automatically falls back to CPU** when no GPU is present.

> **Works on both GPU and CPU-only machines.**  
> No code changes needed — the nodes detect the hardware at runtime.

| Package | Language | Decoding | Encoding | Default Topic |
|---------|----------|----------|----------|---------------|
| `rtsp_publisher_cpp` | C++ | NVDEC GPU → CPU fallback | OpenCV (CPU) | `/camera/image_cpp/compressed` |
| `rtsp_publisher` | Python | NVDEC GPU → CPU fallback | nvJPEG GPU → CPU fallback | `/camera/image_py/compressed` |

Tested on **ROS 2 Humble**, **Ubuntu 22.04**.

---

## Table of Contents

1. [Prerequisites](#1-prerequisites)
2. [Clone the Repository](#2-clone-the-repository)
3. [Get the Docker Image](#3-get-the-docker-image)
4. [Run the Docker Container](#4-run-the-docker-container)
5. [Build the ROS 2 Workspace](#5-build-the-ros-2-workspace)
6. [Run the Nodes](#6-run-the-nodes)
7. [Parameter Reference](#7-parameter-reference)
8. [Subscribe to the Image Topic](#8-subscribe-to-the-image-topic)
9. [Architecture](#9-architecture)
10. [Troubleshooting](#10-troubleshooting)

---

## 1. Prerequisites

### Required (all machines)

| Requirement | Version | Install |
|-------------|---------|---------|
| Ubuntu | 22.04 | — |
| Docker | 24.0+ | See below |
| Git | any | `sudo apt install git` |

### Optional (GPU machines only)

| Requirement | Version | Purpose |
|-------------|---------|---------|
| NVIDIA Driver | 515+ | Run GPU inside Docker |
| NVIDIA Container Toolkit | latest | Enables `--gpus all` flag |

> **No GPU?** Skip all GPU steps. The Docker image runs fine on CPU-only machines.  
> Both nodes detect hardware at startup and fall back to CPU automatically.

---

### Install Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
# Verify
docker run --rm hello-world
```

---

### Install NVIDIA Container Toolkit (GPU machines only)

> Allows Docker containers to access the host NVIDIA GPU.  
> Required for `--gpus all` in `docker_run.sh`.

```bash
distribution=$(. /etc/os-release; echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list \
  | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
# Verify
docker run --rm --gpus all nvidia/cuda:11.7.1-base-ubuntu22.04 nvidia-smi
```

---

## 2. Clone the Repository

```bash
git clone https://github.com/JetSeaAI/ros2_rtsp_image_publisher.git
cd ros2_rtsp_image_publisher
```

Project structure:

```
ros2_rtsp_image_publisher/
├── Docker/
│   └── gpu/
│       ├── Dockerfile          ← Image definition (CUDA devel + ROS 2 + FFmpeg + GStreamer)
│       ├── build.sh            ← Build Docker image locally
│       ├── pull.sh             ← Pull pre-built image from Docker Hub
│       └── docker_run.sh       ← Run / attach to Docker container
├── ros2_ws/
│   └── src/
│       ├── rtsp_publisher_cpp/          ← C++ node
│       │   ├── CMakeLists.txt
│       │   ├── package.xml
│       │   ├── src/rtsp_camera_publisher.cpp
│       │   └── launch/rtsp_publisher.launch.py
│       └── rtsp_publisher/              ← Python node
│           ├── package.xml
│           ├── setup.py
│           ├── rtsp_publisher/camera_publisher_node.py
│           └── launch/rtsp_publisher.launch.py
└── README.md
```

---

## 3. Get the Docker Image

### Option A: Pull from Docker Hub (recommended, fastest)

```bash
cd Docker/gpu
chmod +x pull.sh docker_run.sh
./pull.sh
```

### Option B: Build locally (~10–20 minutes)

```bash
cd Docker/gpu
chmod +x build.sh docker_run.sh
./build.sh
```

> Option B builds FFmpeg from source with optional NVDEC/NVENC support.  
> Subsequent builds use Docker layer cache and are much faster.

The image is tagged as:
```
jscoredev/ros2-humble-rtsp-gpu:latest
```

**What the image includes:**
- Ubuntu 22.04 + CUDA 11.7.1 cudnn8-devel (builds correctly on CPU-only machines too)
- ROS 2 Humble (ros-base + image-transport + cv-bridge + rqt + rviz2)
- FFmpeg built from source (with NVDEC/NVENC if CUDA headers present, software codecs otherwise)
- GStreamer (with NVIDIA plugins if GPU is present)
- Python: OpenCV, pynvjpeg (skipped silently on CPU-only)
- colcon + Tab completion pre-configured

---

## 4. Run the Docker Container

```bash
cd Docker/gpu
./docker_run.sh
```

**What this script does:**

| Feature | Detail |
|---------|--------|
| GPU auto-detect | Adds `--gpus all` if `nvidia-smi` succeeds; runs CPU-only otherwise |
| Workspace mount | Mounts repo into `/root/ros2_rtsp_image_publisher` |
| Auto-source | Sources ROS 2 Humble + workspace on every shell start |
| Tab completion | `colcon` and `ros2` Tab completion pre-enabled |
| X11 forwarding | Enables GUI tools (`rqt_image_view`, `rviz2`) |
| Auto-attach | If container `ros2_rtsp` is already running, attaches to it instead |

To exit:
```bash
exit
```

---

## 5. Build the ROS 2 Workspace

Inside the container:

```bash
cd ~/ros2_rtsp_image_publisher/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

> The workspace is auto-sourced on every subsequent container start.  
> `source install/setup.bash` is only needed in the **current** session after a fresh build.

Build a single package:

```bash
colcon build --symlink-install --packages-select rtsp_publisher_cpp
colcon build --symlink-install --packages-select rtsp_publisher
```

**Expected build output — GPU machine:**
```
[rtsp_publisher_cpp] rtsp_publisher_cpp: GPU acceleration ENABLED
```

**Expected build output — CPU-only machine:**
```
[rtsp_publisher_cpp] rtsp_publisher_cpp: GPU acceleration DISABLED (CPU-only)
```

---

## 6. Run the Nodes

### Quick verify (no RTSP camera needed)

Both nodes support a built-in test pattern (`videotestsrc`) to verify everything works before connecting a real camera:

```bash
# C++ node — test pattern
ros2 run rtsp_publisher_cpp rtsp_publisher_cpp \
  --ros-args -p use_test_pattern:=true

# Python node — test pattern
ros2 run rtsp_publisher rtsp_publisher_node \
  --ros-args -p use_test_pattern:=true

# Verify topics are publishing
ros2 topic hz /camera/image_cpp/compressed
ros2 topic hz /camera/image_py/compressed
```

---

### C++ Node — Real RTSP stream

**Launch file (recommended):**

Edit `ros2_ws/src/rtsp_publisher_cpp/launch/rtsp_publisher.launch.py` to set your `rtsp_url`, then:

```bash
ros2 launch rtsp_publisher_cpp rtsp_publisher.launch.py
```

**Direct run:**

```bash
ros2 run rtsp_publisher_cpp rtsp_publisher_cpp \
  --ros-args \
  -p rtsp_url:="rtsp://username:password@192.168.1.100:554/stream" \
  -p use_h265:=true \
  -p use_hw_decoder:=true \
  -p topic_name:="/camera/image_cpp/compressed"
```

> `use_hw_decoder:=true` — tries NVDEC GPU first, **automatically falls back to CPU** if no GPU.

---

### Python Node — Real RTSP stream

**Launch file (recommended):**

```bash
ros2 launch rtsp_publisher rtsp_publisher.launch.py \
  rtsp_url:="rtsp://username:password@192.168.1.100:554/stream"
```

**Direct run:**

```bash
ros2 run rtsp_publisher rtsp_publisher_node \
  --ros-args \
  -p rtsp_url:="rtsp://username:password@192.168.1.100:554/stream" \
  -p use_h265:=true \
  -p use_hw_decoder:=false \
  -p use_gpu_encode:=true \
  -p topic_name:="/camera/image_py/compressed"
```

> `use_gpu_encode:=true` — uses nvJPEG if available, **automatically falls back to OpenCV CPU** if not.

---

### RTSP URL Format

```
rtsp://[username:password@]IP:PORT/stream_path
```

| Example | Description |
|---------|-------------|
| `rtsp://admin:12345@192.168.1.100:554/live1s1.sdp` | H.264 with auth |
| `rtsp://root:pass@192.168.1.100:554/live1s1.sdp` | H.265 with auth |
| `rtsp://192.168.1.100:8554/test` | No auth (e.g. MediaMTX local) |

---

## 7. Parameter Reference

### C++ Node (`rtsp_publisher_cpp`)

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `camera_name` | string | `"cam1"` | Frame ID and log label |
| `rtsp_url` | string | `""` | RTSP stream URL |
| `topic_name` | string | `"/camera/image_cpp/compressed"` | Published ROS 2 topic |
| `use_h265` | bool | `true` | `true` = H.265, `false` = H.264 |
| `use_hw_decoder` | bool | `true` | Try NVDEC GPU; auto-fallback to CPU |
| `use_test_pattern` | bool | `false` | Use `videotestsrc` instead of RTSP |
| `rtsp_transport` | string | `"tcp"` | `"tcp"` or `"udp"` |
| `rtsp_latency` | int | `200` | RTSP buffer (ms) |
| `target_fps` | int | `30` | Target frame rate |
| `jpeg_quality` | int | `95` | JPEG quality (1–100) |

### Python Node (`rtsp_publisher`)

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `camera_name` | string | `"cam1"` | Frame ID and log label |
| `rtsp_url` | string | `""` | RTSP stream URL |
| `topic_name` | string | `"/camera/image_py/compressed"` | Published ROS 2 topic |
| `use_h265` | bool | `true` | `true` = H.265, `false` = H.264 |
| `use_hw_decoder` | bool | `false` | Try NVDEC GPU decoding; auto-fallback to CPU |
| `use_gpu_encode` | bool | `false` | Try nvJPEG GPU encoding; auto-fallback to CPU |
| `use_test_pattern` | bool | `false` | Use `videotestsrc` instead of RTSP |
| `jpeg_quality` | int | `95` | JPEG quality (0–100) |

---

## 8. Subscribe to the Image Topic

**Default topics:**

| Node | Topic |
|------|-------|
| C++ | `/camera/image_cpp/compressed` |
| Python | `/camera/image_py/compressed` |

```bash
# List all active image topics
ros2 topic list | grep compressed

# Check publish rate
ros2 topic hz /camera/image_cpp/compressed
ros2 topic hz /camera/image_py/compressed

# Print message header (no raw image data)
ros2 topic echo /camera/image_cpp/compressed --no-arr

# View live image (requires X11 / display)
ros2 run rqt_image_view rqt_image_view /camera/image_cpp/compressed
```

---

## 9. Architecture

### C++ Node — Pipeline Selection

```
[startup]
    │
    ├─ use_test_pattern=true ──→ videotestsrc (ball pattern, no network needed)
    │
    └─ use_test_pattern=false
           │
           ├─ use_hw_decoder=true
           │       ├─ GPU available ──→ rtspsrc → nvh265dec → videoconvert → appsink
           │       └─ GPU failed   ──→ rtspsrc → avdec_h265 → videoconvert → appsink  (auto fallback)
           │
           └─ use_hw_decoder=false ──→ rtspsrc → avdec_h265 → videoconvert → appsink
```

### Python Node — Pipeline Selection

```
[startup]
    │
    ├─ use_test_pattern=true ──→ videotestsrc (ball pattern, no network needed)
    │
    └─ use_test_pattern=false
           │
           ├─ use_hw_decoder=true
           │       ├─ GPU available ──→ rtspsrc → nvh265dec → videoconvert → appsink
           │       └─ GPU failed   ──→ rtspsrc → avdec_h265 → videoconvert → appsink  (auto fallback)
           │
           └─ use_hw_decoder=false ──→ rtspsrc → avdec_h265 → videoconvert → appsink

    JPEG encoding:
           ├─ use_gpu_encode=true + pynvjpeg available ──→ nvJPEG (GPU)
           └─ otherwise ──────────────────────────────→ cv2.imencode (CPU)
```

### Performance Log

Every 5 seconds the C++ node prints:
```
[cam1] Frames=1523 | FPS=30.0 | Decoder=NVDEC (GPU)
[cam1] Frames=1523 | FPS=30.0 | Decoder=CPU
```

Every 5 seconds the Python node prints:
```
Published 750 frames | FPS: 30.0 | Encoding: GPU (nvJPEG)
Published 750 frames | FPS: 30.0 | Encoding: CPU
```

---

## 10. Troubleshooting

### `ros2: command not found` inside container

```bash
source /opt/ros/humble/setup.bash
```

> This is permanent after container rebuild. Happens if you run commands before `.bashrc` is sourced.

---

### Cannot open RTSP stream

```bash
# 1. Test URL directly with FFplay (inside container)
ffplay rtsp://your_url

# 2. Check network
ping 192.168.1.100

# 3. Verify GStreamer RTSP plugin
gst-inspect-1.0 rtspsrc

# 4. Try switching transport
-p rtsp_transport:="tcp"   # more reliable over unstable networks
```

---

### GPU decoding not working / falling back to CPU

```bash
# Check NVIDIA GStreamer plugins are present
gst-inspect-1.0 nvh265dec
gst-inspect-1.0 nvh264dec

# Check GPU is visible inside container
nvidia-smi

# Check CUDA libraries
ldconfig -p | grep libcuda
```

> If GPU is absent or driver version is too old, the node **automatically falls back to CPU** — no action needed.

---

### pynvjpeg not available (Python node)

```
⚠️ pynvjpeg not available, falling back to CPU encoding
```

This is expected on CPU-only machines. The Python node uses `cv2.imencode` (CPU) automatically.

---

### Tab completion not working inside container

```bash
source /usr/share/colcon_argcomplete/hook/colcon-argcomplete.bash
# Verify
complete -p colcon
```

---

### FPS unstable or low

| Symptom | Recommended fix |
|---------|-----------------|
| Packet loss (WiFi) | Set `rtsp_transport:="tcp"` |
| High latency | Reduce `rtsp_latency` to `50`–`100` |
| High CPU load | Set `use_hw_decoder:=true` |
| FPS too high | Reduce `target_fps` to `15`–`25` |
| GPU not helping | Check `gst-inspect-1.0 nvh265dec` |

---

### Workspace not sourced after re-entering container

```bash
cd ~/ros2_rtsp_image_publisher/ros2_ws
colcon build --symlink-install
source install/setup.bash
```

---

## Quick Reference

| Task | Command |
|------|---------|
| Pull Docker image | `cd Docker/gpu && ./pull.sh` |
| Build Docker image locally | `cd Docker/gpu && ./build.sh` |
| Start / attach container | `cd Docker/gpu && ./docker_run.sh` |
| Build workspace (in container) | `colcon build --symlink-install` |
| Source workspace | `source install/setup.bash` |
| Test without camera (C++) | `ros2 run rtsp_publisher_cpp rtsp_publisher_cpp --ros-args -p use_test_pattern:=true` |
| Test without camera (Python) | `ros2 run rtsp_publisher rtsp_publisher_node --ros-args -p use_test_pattern:=true` |
| Run C++ node (launch) | `ros2 launch rtsp_publisher_cpp rtsp_publisher.launch.py` |
| Run Python node (launch) | `ros2 launch rtsp_publisher rtsp_publisher.launch.py` |
| Check C++ topic rate | `ros2 topic hz /camera/image_cpp/compressed` |
| Check Python topic rate | `ros2 topic hz /camera/image_py/compressed` |
| View live image | `ros2 run rqt_image_view rqt_image_view /camera/image_cpp/compressed` |
