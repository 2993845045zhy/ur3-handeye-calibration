#!/usr/bin/env bash
set -e
project_dir="$(dirname "$(realpath "$0")")"
# Jazzy uses system Python 3.12, not the Python from an active Conda environment.
export PATH="/usr/bin:/bin:$PATH"
if [ -z "${ROS_DISTRO:-}" ]; then
  source /opt/ros/jazzy/setup.bash
fi
# Existing ros2_ws checkout, or explicitly selected workspace (standalone repo).
if [ -n "${ROS_WORKSPACE:-}" ]; then
  source "$ROS_WORKSPACE/install/setup.bash"
elif [ -f "$project_dir/../install/setup.bash" ]; then
  source "$project_dir/../install/setup.bash"
fi
echo "RealSense + ArUco starting. The native easy_handeye2 window opens immediately; sampling needs robot and marker TF."
exec ros2 launch "$project_dir/calibrate.launch.py" "$@"
