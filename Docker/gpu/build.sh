#!/usr/bin/env bash

REPOSITORY="jetseaaiusvfleet/ros2-humble-rtsp-gpu"
TAG="latest"

IMG="${REPOSITORY}:${TAG}"

# --------------------------------------------------------
# Get the absolute path of the build.sh script
# --------------------------------------------------------

SCRIPT_NAME=$(basename $BASH_SOURCE)

SOURCE=${BASH_SOURCE[0]}
while [ -L "$SOURCE" ]; do
  SCRIPT_PATH=$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)
  SOURCE=$(readlink "$SOURCE")
  [[ $SOURCE != /* ]] && SOURCE=$SCRIPT_PATH/$SOURCE
done
SCRIPT_PATH=$(cd -P "$(dirname "$SOURCE")" >/dev/null 2>&1 && pwd)

# --------------------------------------------------------
# Check if Dockerfile exists in the script directory
# --------------------------------------------------------
if [ -f "${SCRIPT_PATH}/Dockerfile" ]; then
  DOCKERFILE_PATH="${SCRIPT_PATH}/Dockerfile"
elif [ -f "${SCRIPT_PATH}/dockerfile" ]; then
  DOCKERFILE_PATH="${SCRIPT_PATH}/dockerfile"
else
  echo "ERROR: Dockerfile not found in: ${SCRIPT_PATH}"
  exit 1
fi

echo "=================================================="
BOLD_GREEN="\033[1;32m"
END_COLOR="\033[0m"
echo -e "Using Dockerfile: ${BOLD_GREEN}"
echo -e ""
cat "${DOCKERFILE_PATH}"
echo -e "${END_COLOR}"
echo "=================================================="
echo "Start building Docker image: ${IMG}"

# --------------------------------------------------------
# Build the Docker image using Docker buildx
# --------------------------------------------------------
docker buildx build \
  --rm \
  --load \
  "$@" \
  -f "${DOCKERFILE_PATH}" \
  -t "${IMG}" \
  "${SCRIPT_PATH}/../.."    # Set build context to project root directory

echo ""
echo "=================================================="
echo "Build finished!"
echo "Image: ${IMG}"
echo "=================================================="
