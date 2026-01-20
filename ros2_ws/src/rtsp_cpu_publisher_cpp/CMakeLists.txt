cmake_minimum_required(VERSION 3.8)
project(rtsp_cpu_publisher_cpp)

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
# Try modern CMake approach first
find_package(CUDAToolkit QUIET)

if(CUDAToolkit_FOUND AND CUDAToolkit_nvJPEG_LIBRARY)
  message(STATUS "Using CUDAToolkit package")
  set(NVJPEG_LIBRARY ${CUDAToolkit_nvJPEG_LIBRARY})
  set(CUDART_LIBRARY CUDA::cudart)
else()
  # Fallback to manual search
  message(STATUS "Falling back to manual CUDA search")
  
  find_library(NVJPEG_LIBRARY
    NAMES nvjpeg
    PATHS 
      /usr/local/cuda/targets/x86_64-linux/lib
      /usr/local/cuda/targets/aarch64-linux/lib
      /usr/local/cuda/lib64 
      /usr/lib/x86_64-linux-gnu
      /usr/lib/aarch64-linux-gnu
    REQUIRED
  )
  
  find_library(CUDART_LIBRARY
    NAMES cudart
    PATHS 
      /usr/local/cuda/targets/x86_64-linux/lib
      /usr/local/cuda/targets/aarch64-linux/lib
      /usr/local/cuda/lib64 
      /usr/lib/x86_64-linux-gnu
      /usr/lib/aarch64-linux-gnu
    REQUIRED
  )
  
  find_path(CUDA_INCLUDE_DIR
    NAMES cuda_runtime.h
    PATHS 
      /usr/local/cuda/include
      /usr/local/cuda/targets/x86_64-linux/include
      /usr/local/cuda/targets/aarch64-linux/include
    REQUIRED
  )
  
  include_directories(${CUDA_INCLUDE_DIR})
endif()

message(STATUS "CUDA Include: ${CUDA_INCLUDE_DIR}")
message(STATUS "nvJPEG Library: ${NVJPEG_LIBRARY}")
message(STATUS "CUDA Runtime: ${CUDART_LIBRARY}")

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
add_executable(rtsp_cpu_publisher_cpp 
  src/rtsp_camera_publisher.cpp
)

# Set C++ and CUDA standards
set_target_properties(rtsp_cpu_publisher_cpp PROPERTIES
  CXX_STANDARD 17
  CXX_STANDARD_REQUIRED ON
)

# ROS2 dependencies
ament_target_dependencies(rtsp_cpu_publisher_cpp
  rclcpp
  sensor_msgs
  cv_bridge
  image_transport
)

# ============================
# Link libraries
# ============================
target_link_libraries(rtsp_cpu_publisher_cpp
  ${OpenCV_LIBS}
  ${NVJPEG_LIBRARY}
  ${CUDART_LIBRARY}
  ${FFMPEG_LIBS} 
  Threads::Threads
)

# ============================
# Compiler optimizations
# ============================
target_compile_options(rtsp_cpu_publisher_cpp PRIVATE
  $<$<CONFIG:Release>:-O3>
  $<$<CONFIG:Release>:-march=native>
)

# ============================
# Install
# ============================
install(TARGETS rtsp_cpu_publisher_cpp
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