#!/usr/bin/env bash

REPOSITORY="jetseaaiusvfleet/ros2-humble-rtsp-gpu"
TAG="latest"
IMG="${REPOSITORY}:${TAG}"

echo "=================================================="
echo "Pulling Docker image: ${IMG}"
echo "=================================================="

# 檢查是否已登入 Docker Hub
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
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
    echo "❌ Pull failed. You can build the image locally instead:"
    echo "  ./build.sh"
    exit 1
fi

echo "=================================================="
echo "Pull finished!"
echo "=================================================="