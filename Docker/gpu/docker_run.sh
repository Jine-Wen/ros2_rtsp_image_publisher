#!/usr/bin/env bash

###############################################################################
# ROS2 Docker Runner (ROOT ONLY + FIXED WORKSPACE + CLEAN START)
###############################################################################

# ==============================
# Basic Config
# ==============================
REPOSITORY="jetseaaiusvfleet/ros2-humble-rtsp-gpu"
TAG="latest"
IMG="${REPOSITORY}:${TAG}"
CONTAINER_NAME="ros2_rtsp"

AUTO_BUILD=1
AUTO_CLEAN=1

# ==============================
# Resolve Project Root
# ==============================
SOURCE=${BASH_SOURCE[0]}
while [ -L "$SOURCE" ]; do
  SCRIPT_PATH=$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)
  SOURCE=$(readlink "$SOURCE")
  [[ $SOURCE != /* ]] && SOURCE=$SCRIPT_PATH/$SOURCE
done
SCRIPT_PATH=$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)
PROJECT_ROOT=$(cd "${SCRIPT_PATH}/../.." && pwd)

WS_ROOT="${PROJECT_ROOT}/ros2_ws"

echo "Project root detected: ${PROJECT_ROOT}"
echo "Workspace: ${WS_ROOT}"

# ==============================
# Auto-attach if running
# ==============================
EXISTING=$(docker ps -qf "name=${CONTAINER_NAME}")
if [ "${EXISTING}" ]; then
  echo "Attaching to running container..."
  xhost +
  docker exec -it ${CONTAINER_NAME} bash -i
  xhost -
  exit 0
fi

# ==============================
# Setup X11 Auth
# ==============================
XAUTH=/tmp/.docker.xauth
if [ ! -f $XAUTH ]; then
  xauth_list=$(xauth nlist $DISPLAY)
  xauth_list=$(sed -e 's/^..../ffff/' <<< "$xauth_list")
  if [ ! -z "$xauth_list" ]; then
    echo "$xauth_list" | xauth -f $XAUTH nmerge -
  else
    touch $XAUTH
  fi
  chmod a+r $XAUTH
fi

# ==============================
# Run Container
# ==============================
xhost +

# Auto-detect GPU: add --gpus all only if nvidia-smi is available
GPU_FLAG=""
if command -v nvidia-smi &>/dev/null && nvidia-smi &>/dev/null; then
  echo "GPU detected - enabling GPU acceleration (--gpus all)"
  GPU_FLAG="--gpus all"
else
  echo "No GPU detected - running in CPU-only mode"
fi

docker run -d \
  ${GPU_FLAG} \
  --name "${CONTAINER_NAME}" \
  --network host \
  --privileged \
  --shm-size=2g \
  --user root \
  -e DISPLAY=$DISPLAY \
  -e XAUTHORITY=$XAUTH \
  -e NVIDIA_DRIVER_CAPABILITIES=all \
  -v "$XAUTH:$XAUTH" \
  -v "/tmp/.X11-unix:/tmp/.X11-unix" \
  -v "${PROJECT_ROOT}:/root/ros2_rtsp_image_publisher" \
  -v "/etc/localtime:/etc/localtime:ro" \
  --workdir "/root/ros2_rtsp_image_publisher" \
  "${IMG}" \
  sleep infinity

echo "Container started in background. Opening shell session..."
docker exec -it ${CONTAINER_NAME} bash -i
xhost -
