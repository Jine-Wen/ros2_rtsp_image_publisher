cmake_minimum_required(VERSION 3.8)
project(rtsp_publisher_cpp)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Compiler warnings
if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# ============================
# ROS2 dependencies
# ============================
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(cv_bridge REQUIRED)
find_package(image_transport REQUIRED)
find_package(OpenCV REQUIRED)
find_package(Threads REQUIRED)

# ============================
# CUDA / nvJPEG
# ============================
# CUDA / nvJPEG (optional - GPU acceleration)
# Falls back gracefully if CUDA is not available
# ============================
set(NVJPEG_LIBRARY "")
set(CUDART_LIBRARY "")
set(HAVE_CUDA FALSE)

find_package(CUDAToolkit QUIET)

if(CUDAToolkit_FOUND AND CUDAToolkit_nvJPEG_LIBRARY)
  message(STATUS "CUDAToolkit found - enabling GPU acceleration")
  set(NVJPEG_LIBRARY ${CUDAToolkit_nvJPEG_LIBRARY})
  set(CUDART_LIBRARY CUDA::cudart)
  set(HAVE_CUDA TRUE)
else()
  # Fallback to manual search (optional, no REQUIRED)
  message(STATUS "CUDAToolkit not found - trying manual CUDA search")

  find_library(NVJPEG_LIBRARY
    NAMES nvjpeg
    PATHS
      /usr/local/cuda/targets/x86_64-linux/lib
      /usr/local/cuda/targets/aarch64-linux/lib
      /usr/local/cuda/lib64
      /usr/lib/x86_64-linux-gnu
      /usr/lib/aarch64-linux-gnu
  )

  find_library(CUDART_LIBRARY
    NAMES cudart
    PATHS
      /usr/local/cuda/targets/x86_64-linux/lib
      /usr/local/cuda/targets/aarch64-linux/lib
      /usr/local/cuda/lib64
      /usr/lib/x86_64-linux-gnu
      /usr/lib/aarch64-linux-gnu
  )

  find_path(CUDA_INCLUDE_DIR
    NAMES cuda_runtime.h
    PATHS
      /usr/local/cuda/include
      /usr/local/cuda/targets/x86_64-linux/include
      /usr/local/cuda/targets/aarch64-linux/include
  )

  if(NVJPEG_LIBRARY AND CUDART_LIBRARY AND CUDA_INCLUDE_DIR)
    message(STATUS "Manual CUDA search succeeded - enabling GPU acceleration")
    include_directories(${CUDA_INCLUDE_DIR})
    set(HAVE_CUDA TRUE)
  else()
    message(STATUS "CUDA not found - building without GPU acceleration (CPU-only mode)")
  endif()
endif()

message(STATUS "HAVE_CUDA      : ${HAVE_CUDA}")
message(STATUS "nvJPEG Library : ${NVJPEG_LIBRARY}")
message(STATUS "CUDA Runtime   : ${CUDART_LIBRARY}")

# CUDA architecture 
# RTX 4060 (Ada Lovelace): 89
# RTX 3000 series (Ampere): 86
# Jetson Orin: 87
# Jetson Xavier: 72
set(CMAKE_CUDA_ARCHITECTURES "72;86;87;89")

# ============================
# FFmpeg libraries (absolute paths)
# ============================
set(FFMPEG_LIBS
    /usr/local/lib/libavcodec.so
    /usr/local/lib/libavformat.so
    /usr/local/lib/libavutil.so
    /usr/local/lib/libswscale.so
    /usr/local/lib/libswresample.so
)

# ============================
# Include directories
# ============================
include_directories(
  include
  ${OpenCV_INCLUDE_DIRS}
)

# ============================
# Executable
# ============================
add_executable(rtsp_publisher_cpp 
  src/rtsp_camera_publisher.cpp
)

# Set C++ and CUDA standards
set_target_properties(rtsp_publisher_cpp PROPERTIES
  CXX_STANDARD 17
  CXX_STANDARD_REQUIRED ON
)

# ROS2 dependencies
ament_target_dependencies(rtsp_publisher_cpp
  rclcpp
  sensor_msgs
  cv_bridge
  image_transport
)

# ============================
# Link libraries
# ============================
target_link_libraries(rtsp_publisher_cpp
  ${OpenCV_LIBS}
  ${FFMPEG_LIBS}
  Threads::Threads
)

# Link CUDA/nvJPEG only if available
if(HAVE_CUDA)
  target_link_libraries(rtsp_publisher_cpp
    ${NVJPEG_LIBRARY}
    ${CUDART_LIBRARY}
  )
  target_compile_definitions(rtsp_publisher_cpp PRIVATE HAVE_CUDA=1)
  message(STATUS "rtsp_publisher_cpp: GPU acceleration ENABLED")
else()
  message(STATUS "rtsp_publisher_cpp: GPU acceleration DISABLED (CPU-only)")
endif()

# ============================
# Compiler optimizations
# ============================
target_compile_options(rtsp_publisher_cpp PRIVATE
  $<$<CONFIG:Release>:-O3>
  $<$<CONFIG:Release>:-march=native>
)

# ============================
# Install
# ============================
install(TARGETS rtsp_publisher_cpp
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}/
)

# Install config files if they exist
if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/config")
  install(DIRECTORY config
    DESTINATION share/${PROJECT_NAME}/
  )
endif()

# ============================
# Testing (optional)
# ============================
if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  ament_lint_auto_find_test_dependencies()
endif()

# ============================
# Package
# ============================
ament_package()