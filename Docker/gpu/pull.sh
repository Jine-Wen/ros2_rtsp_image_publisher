#!/usr/bin/env bash

REPOSITORY="jetseaai/ros2-humble-rtsp-gpu"
TAG="latest"
IMG="${REPOSITORY}:${TAG}"

echo "=================================================="
echo "Pulling Docker image: ${IMG}"
echo "=================================================="

docker pull "${IMG}"

echo "=================================================="
echo "Pull finished!"
echo "=================================================="
