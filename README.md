# UR3 Hand-Eye Calibration

[![ROS 2](https://img.shields.io/badge/ROS%202-Jazzy-22314E)](https://docs.ros.org/en/jazzy/) [![Ubuntu](https://img.shields.io/badge/Ubuntu-24.04-E95420)](https://ubuntu.com/) [![License](https://img.shields.io/badge/License-BSD%203--Clause-blue)](LICENSE)

**A minimal hand-eye calibration workflow for UR3 and Intel RealSense on ROS 2 Jazzy, using the original easy_handeye2 RQT tools.**

[English](README.md) · [简体中文](README.zh-CN.md)

## Overview

This project connects the official UR robot driver, an RGB camera, ArUco marker tracking and [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2). It provides a single entry point for both **eye-in-hand** and **eye-on-base** calibration.

- Original easy_handeye2 RQT calibrator and ROS image viewer; no custom GUI.
- Manual robot positioning, sample collection, calibration and YAML result export.
- Optional headless operation through native ROS 2 services.
- Native static TF publishing and evaluation.
- Pinned upstream sources plus a small Jazzy compatibility/startup patch.

No MoveIt motion planning, Conda, custom robot-motion code or UR3 Studio is required.

```text
UR3 driver ─────────── robot TF ──────┐
                                      ├── easy_handeye2 ── .calib file ── static TF
RealSense RGB ── aruco_ros ─ marker TF ┘          │
                                          original RQT
```

## Requirements

| Component | Requirement |
| --- | --- |
| Operating system | Ubuntu 24.04 LTS |
| ROS | ROS 2 Jazzy Desktop |
| Python | System Python 3.12 |
| Robot | Universal Robots UR3 |
| Camera | Intel RealSense RGB camera (D435 verified) |
| Target | ArUco marker of known size |

## Installation

Clone this repository and install the dependencies in a clean colcon workspace. Use a system terminal rather than an active Conda environment.

```bash
git clone https://github.com/2993845045zhy/ur3-handeye-calibration.git
cd ur3-handeye-calibration

source /opt/ros/jazzy/setup.bash
sudo apt install git python3-colcon-common-extensions python3-vcstool python3-rosdep \
    python3-transforms3d ros-jazzy-ur-robot-driver ros-jazzy-realsense2-camera \
    ros-jazzy-rqt-image-view

PROJECT_DIR="$(pwd)"
mkdir -p ~/ur3_handeye_ws/src
cd ~/ur3_handeye_ws

vcs import src < "$PROJECT_DIR/dependencies.repos"
git -C src/easy_handeye2 apply "$PROJECT_DIR/easy_handeye2_jazzy.patch"

# On a new rosdep installation, run: sudo rosdep init
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y \
    --skip-keys python-transforms3d-pip

colcon build --symlink-install
source install/setup.bash
cd "$PROJECT_DIR"
```

The patch is required for the pinned easy_handeye2 revision on Jazzy. It also allows the native calibrator window to open before the hardware TF chains are available, without accepting invalid samples or changing the calibration algorithm.

## Quick start

Set the robot IP to your own UR3 address. The address below is a documentation-only example.

### Eye-on-base

The camera is fixed externally and the marker is rigidly attached to the robot end effector.

```bash
source /opt/ros/jazzy/setup.bash
source ~/ur3_handeye_ws/install/setup.bash

./run_handeye.sh start_robot:=true robot_ip:=192.0.2.10
```

### Eye-in-hand

The camera is rigidly mounted on the end effector and the marker is fixed in the workspace.

```bash
./run_handeye.sh start_robot:=true robot_ip:=192.0.2.10 \
    calibration_type:=eye_in_hand name:=my_eih_calib
```

These commands start the UR driver, RealSense RGB stream, ArUco detector, native image preview and easy_handeye2 calibrator. The script does not power on, unlock or move the robot, and does not activate a trajectory controller. Follow the official UR driver connection procedure, including External Control if required, and move the robot manually using the teach pendant.

If your UR driver is already running, omit `start_robot:=true` and `robot_ip` to avoid duplicate drivers. If the camera is already running, add `start_camera:=false`.

In a new terminal, source the workspace again or use `ROS_WORKSPACE=~/ur3_handeye_ws ./run_handeye.sh ...`.

## Configuration

| Argument | Default | Description |
| --- | --- | --- |
| `name` | `my_eob_calib` | Calibration file name |
| `calibration_type` | `eye_on_base` | `eye_on_base` or `eye_in_hand` |
| `marker_id` | `409` | ArUco marker ID |
| `marker_size` | `0.095` | Outer black square edge length, in meters |
| `robot_base_frame` | `base` | Robot base TF frame |
| `robot_effector_frame` | `wrist_3_link` | Robot end-effector TF frame |
| `tracking_base_frame` | `camera_color_optical_frame` | Camera optical TF frame |
| `tracking_marker_frame` | `aruco_marker_frame` | Marker TF frame |
| `image_topic` | `/camera/camera/color/image_raw` | RGB image topic |
| `camera_info_topic` | `/camera/camera/color/camera_info` | Camera intrinsics topic |
| `start_camera` | `true` | Start RealSense |
| `start_robot` | `false` | Start the official UR3 driver |
| `robot_ip` | empty | Required when starting the driver |
| `gui` | `true` | Native easy_handeye2 RQT window |
| `preview` | same as `gui` | Native ROS image viewer |

For example, for marker ID 0 with a 50 mm black square:

```bash
./run_handeye.sh marker_id:=0 marker_size:=0.05
```

Measure the black square, not the whole printed sheet, and use a marker dictionary supported by aruco_ros. The default camera configuration assumes an approximately undistorted color stream; use correctly rectified images and matching intrinsics when required.

The launch file disables the RealSense TF broadcaster so that the calibration publisher can own the camera optical frame's parent transform. An external camera driver must not publish a conflicting transform.

## Calibration workflow

1. Place the marker in the camera's field of view.
2. Verify the workspace is safe and manually adjust the robot pose using the teach pendant.
3. Wait for the robot and marker to become stationary, then click **Take Sample** in the native RQT window.
4. Collect about 15–25 diverse poses, including rotations about multiple axes. Do not sample during motion.
5. Inspect the automatically computed calibration, optionally select another OpenCV algorithm, and click **Save**.

The native window opens even when TF is missing, but sampling stays disabled until both time-matched TF chains are available and stable.

### Headless mode

Append `gui:=false` to the launch command. The image viewer is also disabled by default in this mode. After each stationary pose:

```bash
ros2 service call /easy_handeye2/calibration/take_sample easy_handeye2_msgs/srv/TakeSample '{}'
```

Compute the result, verify `valid: true`, then save:

```bash
ros2 service call /easy_handeye2/calibration/compute_calibration easy_handeye2_msgs/srv/ComputeCalibration '{}'
ros2 service call /easy_handeye2/calibration/save_calibration easy_handeye2_msgs/srv/SaveCalibration '{}'
```

## Results

easy_handeye2 saves a YAML-format calibration file at:

```text
~/.ros2/easy_handeye2/calibrations/my_eob_calib.calib
```

For the eye-in-hand example, the file is `my_eih_calib.calib`.

Use the same calibration name to publish the result:

```bash
ros2 launch easy_handeye2 publish.launch.py name:=my_eob_calib
```

| Mode | Published transform |
| --- | --- |
| Eye-on-base | `base → camera_color_optical_frame` |
| Eye-in-hand | `wrist_3_link → camera_color_optical_frame` |

The native evaluation tool is also available while the robot and camera are running:

```bash
ros2 launch easy_handeye2 evaluate.launch.py name:=my_eob_calib
```

Validate accuracy using independent robot poses before deploying a calibration in a robot application.

## Troubleshooting

In a terminal with the workspace sourced, verify the two TF chains:

```bash
ros2 run tf2_ros tf2_echo base wrist_3_link
ros2 run tf2_ros tf2_echo camera_color_optical_frame aruco_marker_frame
```

| Symptom | What to check |
| --- | --- |
| No image | Camera connection, RGB stream and image topics |
| No marker pose | Marker visibility, dictionary, ID, size and camera intrinsics |
| No robot TF | Driver connection, robot IP, `/joint_states` and frame names |
| RQT window does not appear | Patched easy_handeye2 and the sourced workspace |
| **Take Sample** is disabled | Both TF chains must be present at the requested time; the robot and marker must be stationary |

The launch file keeps a native ROS topic-rate monitor subscribed to the ArUco pose, so detection continues even when the image preview is closed.

## Repository layout

```text
ur3-handeye-calibration/
├── run_handeye.sh              # Launch entry point
├── calibrate.launch.py         # ROS 2 nodes and parameters
├── dependencies.repos          # Pinned upstream repositories
├── easy_handeye2_jazzy.patch   # Compatibility and startup fixes
├── README.md
├── README.zh-CN.md
└── LICENSE*                   # Integration and upstream patch licenses
```

## Validation

| Check | Result |
| --- | --- |
| Clean colcon build of the five pinned-source ROS packages | Passed |
| Physical UR3 and RealSense D435 joint/marker TF | Verified |
| Native RQT startup and sampling availability on hardware | Verified |
| Eye-on-base and eye-in-hand synthetic sampling, computation and saving | Passed |
| Native saved-calibration TF publishing | Verified |

These checks establish functional integration, not a quantified real-world calibration-accuracy guarantee.

## License and acknowledgements

The integration scripts and documentation are released under the [BSD 3-Clause License](LICENSE). Changes to easy_handeye2 are distributed under its LGPLv3 license ([LGPL](LICENSE.easy_handeye2.md), [GPLv3](LICENSE.GPL-3.0.txt)). Upstream projects are downloaded separately and retain their own licenses.

Thanks to the maintainers and contributors of:

- [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2)
- [aruco_ros](https://github.com/pal-robotics/aruco_ros)
- [Universal Robots ROS 2 Driver](https://github.com/UniversalRobots/Universal_Robots_ROS2_Driver)
- [realsense-ros](https://github.com/IntelRealSense/realsense-ros)
