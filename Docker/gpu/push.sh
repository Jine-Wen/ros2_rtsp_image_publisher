#!/usr/bin/env bash

REPOSITORY="jetseaaiusvfleet/ros2-humble-rtsp-gpu"
TAG="latest"
IMG="${REPOSITORY}:${TAG}"

echo "=================================================="
echo "Pushing Docker image: ${IMG}"
echo "=================================================="

docker push "${IMG}"

echo "=================================================="
echo "Push finished!"
echo "=================================================="
