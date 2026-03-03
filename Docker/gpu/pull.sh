#!/usr/bin/env bash

REPOSITORY="jetseaaiusvfleet/ros2-humble-rtsp-gpu"
TAG="latest"
IMG="${REPOSITORY}:${TAG}"

# 判斷是否用 source 執行，決定用 return 還是 exit
(return 0 2>/dev/null) && SOURCED=1 || SOURCED=0
bail() { [ $SOURCED -eq 1 ] && return 1 || exit 1; }

echo "=================================================="
echo "Pulling Docker image: ${IMG}"
echo "=================================================="

# 檢查 Docker 是否運行
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    bail
fi

# 拉取 image
if docker pull "${IMG}"; then
    echo ""
    echo "✅ Image pulled successfully: ${IMG}"
    echo ""
    echo "Next step — run the container:"
    echo "  ./docker_run.sh"
else
    echo ""
    echo "❌ Pull failed. Possible reasons:"
    echo "   1. Not logged in   → run: docker login"
    echo "   2. Image not found → run: ./build.sh"
    echo "   3. Network issue   → check your internet connection"
    bail
fi

echo "=================================================="
echo "Pull finished!"
echo "=================================================="