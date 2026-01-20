###############################################################################
# Base image: CUDA 11.7 + cuDNN8 + Ubuntu 22.04
###############################################################################
FROM nvidia/cuda:11.7.1-cudnn8-devel-ubuntu22.04

SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=en_US.UTF-8

###############################################################################
# Basic system packages
###############################################################################
RUN apt-get update && apt-get -y dist-upgrade && \
    apt-get install -y --no-install-recommends \
    locales tzdata sudo curl gnupg2 lsb-release \
    build-essential cmake git \
    python3 python3-pip python3-dev python3-numpy \
    vim net-tools \
    libopencv-dev python3-opencv \
    && rm -rf /var/lib/apt/lists/*

RUN locale-gen en_US.UTF-8 && \
    update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
    
###############################################################################
# Extra build deps for FFmpeg + NVDEC/NVENC
###############################################################################
RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config \
    yasm \
    nasm \
    libnuma-dev \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

###############################################################################
# Install NVIDIA nv-codec-headers (for NVDEC/NVENC support)
###############################################################################
RUN cd /tmp && \
    git clone https://github.com/FFmpeg/nv-codec-headers.git && \
    cd nv-codec-headers && \
    make -j"$(nproc)" && \
    make install && \
    cd /tmp && rm -rf nv-codec-headers

###############################################################################
# Build and install FFmpeg with NVIDIA NVDEC/NVENC support
###############################################################################
RUN cd /tmp && \
    git clone https://github.com/FFmpeg/FFmpeg.git && \
    cd FFmpeg && \
    ./configure \
      --prefix=/usr/local \
      --extra-cflags="-I/usr/local/cuda/include" \
      --extra-ldflags="-L/usr/local/cuda/lib64" \
      --enable-nonfree \
      --enable-nvenc \
      --enable-nvdec \
      --enable-libnpp \
      --disable-static \
      --enable-shared \
      --disable-debug \
      --disable-doc \
      --disable-ffplay && \
    make -j"$(nproc)" && \
    make install && \
    ldconfig && \
    cd /tmp && rm -rf FFmpeg

###############################################################################
# Install GStreamer
###############################################################################
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgstreamer1.0-dev \
    libgstreamer-plugins-base1.0-dev \
    libgstreamer-plugins-bad1.0-dev \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    gstreamer1.0-tools \
    gstreamer1.0-gl \
    gstreamer1.0-x \
    libgstrtspserver-1.0-0 \
    && rm -rf /var/lib/apt/lists/*

###############################################################################
# Install ROS2 Humble
###############################################################################
RUN apt-get update && apt-get install -y software-properties-common && \
    add-apt-repository universe

RUN apt-get update && apt-get install -y curl gnupg2 lsb-release && \
    rm -rf /var/lib/apt/lists/*

RUN curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
    -o /usr/share/keyrings/ros-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) \
    signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] \
    http://packages.ros.org/ros2/ubuntu \
    $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
    > /etc/apt/sources.list.d/ros2.list

RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-ros-base \
    ros-humble-image-transport \
    ros-humble-image-transport-plugins \
    ros-humble-compressed-image-transport \
    ros-humble-cv-bridge \
    ros-humble-rclcpp \
    ros-humble-rcutils \
    ros-humble-rosidl-default-runtime \
    ros-humble-rosidl-default-generators \
    ros-humble-rmw-fastrtps-cpp \
    ros-humble-rmw-cyclonedds-cpp \
    ros-humble-rmw-zenoh-cpp \
    && rm -rf /var/lib/apt/lists/*

###############################################################################
# Install rqt, rviz, rosbag2
###############################################################################
RUN apt-get update && apt-get install -y --no-install-recommends \
    ros-humble-ros2bag \
    ros-humble-rosbag2-transport \
    ros-humble-rosbag2-storage \
    ros-humble-rqt \
    ros-humble-rqt-common-plugins \
    ros-humble-rqt-image-view \
    ros-humble-image-tools \
    ros-humble-rviz2 \
    && rm -rf /var/lib/apt/lists/*

###############################################################################
# Python Dependencies
###############################################################################

RUN pip3 install --no-cache-dir pynvjpeg

###############################################################################
# Install colcon
###############################################################################
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-colcon-argcomplete \
    ros-dev-tools \
    && rm -rf /var/lib/apt/lists/*

###############################################################################
# Auto-source ROS only (NO workspace source)
###############################################################################
RUN echo "source /opt/ros/humble/setup.bash" >> /root/.bashrc

###############################################################################
# Stay as ROOT forever
###############################################################################
USER root

CMD ["bash"]
