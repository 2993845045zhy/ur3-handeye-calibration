# UR3 手眼标定

[English](README.md) · [简体中文](README.zh-CN.md)

**基于 ROS 2 Jazzy、UR3、RealSense、ArUco 和 easy_handeye2 原生标定工具的最简手眼标定项目。**

## 项目简介

本项目将官方 UR3 驱动、RealSense 彩色相机、ArUco 标记检测与 easy_handeye2 连接为独立的手眼标定流程。支持眼在手上（Eye-in-Hand）和眼在手外（Eye-on-Base）。

- 使用 easy_handeye2 自带的 RQT 窗口和 ROS 原生相机预览，不重新开发 UI。
- 使用示教器手动调整机械臂位姿，采集样本、计算并保存外参。
- 支持纯命令行采样、标定结果 TF 发布及原生评估。
- 提供固定版本的依赖清单与 Jazzy 兼容补丁。

不需要 UR3 Studio、Conda、MoveIt 运动规划或抓取模块。

## 环境与安装

推荐 Ubuntu 24.04 LTS、ROS 2 Jazzy Desktop、系统 Python 3.12。已验证 UR3 实机及 Intel RealSense D435 相机。

```bash
git clone https://github.com/2993845045zhy/ur3-handeye-calibration.git
cd ur3-handeye-calibration

# 退出已激活的 Conda 环境，使用系统 ROS 2。
source /opt/ros/jazzy/setup.bash
sudo apt install git python3-colcon-common-extensions python3-vcstool python3-rosdep \
    python3-transforms3d ros-jazzy-ur-robot-driver ros-jazzy-realsense2-camera \
    ros-jazzy-rqt-image-view

PROJECT_DIR="$(pwd)"
mkdir -p ~/ur3_handeye_ws/src
cd ~/ur3_handeye_ws
vcs import src < "$PROJECT_DIR/dependencies.repos"
git -C src/easy_handeye2 apply "$PROJECT_DIR/easy_handeye2_jazzy.patch"

# 首次使用 rosdep 时执行 sudo rosdep init
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y \
    --skip-keys python-transforms3d-pip
colcon build --symlink-install
source install/setup.bash
cd "$PROJECT_DIR"
```

补丁用于解决上游 easy_handeye2 的 Jazzy 兼容性和原生窗口启动等待问题，不替换标定算法或界面。

## 快速启动

将下列命令中的示例地址 `192.0.2.10` 替换为实际机器人 IP。

### 眼在手外

相机固定在机器人外部，标定板固定在机械臂末端。

```bash
source /opt/ros/jazzy/setup.bash
source ~/ur3_handeye_ws/install/setup.bash
./run_handeye.sh start_robot:=true robot_ip:=192.0.2.10
```

### 眼在手上

相机固定在机械臂末端，标定板固定在工作台上。

```bash
./run_handeye.sh start_robot:=true robot_ip:=192.0.2.10 \
    calibration_type:=eye_in_hand name:=my_eih_calib
```

脚本启动官方 UR 驱动、RealSense RGB 相机、ArUco 检测、ROS 图像预览及 easy_handeye2 原生 RQT 标定窗口。不会自动上电、解锁或移动机器人，也不激活轨迹运动控制器。按 UR 驱动正常连接流程操作，使用示教器手动移动机械臂。

如果机械臂驱动已运行，则直接执行 `./run_handeye.sh`，避免重复启动。如果已有相机节点，可添加 `start_camera:=false`。

新终端需要重新 source 工作区，也可用 `ROS_WORKSPACE=~/ur3_handeye_ws ./run_handeye.sh ...`。

## 配置参数

默认使用 409 号、黑框边长 95 mm 的 ArUco 标记。请根据实际标定板修改：

```bash
./run_handeye.sh marker_id:=0 marker_size:=0.05
```

| 参数 | 默认值 |
| --- | --- |
| 标定名称 `name` | `my_eob_calib` |
| 标定类型 `calibration_type` | `eye_on_base` |
| 标记 ID `marker_id` | `409` |
| 标记尺寸 `marker_size`（米） | `0.095` |
| 机器人基座 `robot_base_frame` | `base` |
| 机器人末端 `robot_effector_frame` | `wrist_3_link` |
| 相机光学坐标系 `tracking_base_frame` | `camera_color_optical_frame` |
| 标记坐标系 `tracking_marker_frame` | `aruco_marker_frame` |
| 彩色图像 `image_topic` | `/camera/camera/color/image_raw` |
| 相机内参 `camera_info_topic` | `/camera/camera/color/camera_info` |
| 启动相机 `start_camera` | `true` |
| 启动机器人驱动 `start_robot` | `false` |
| 机器人 IP `robot_ip` | 空 |
| 原生标定窗口 `gui` | `true` |
| 原生图像预览 `preview` | 同 `gui` |

标记尺寸是黑色正方形的外边长，不是纸张尺寸，必须实测。标记字典应受 aruco_ros 支持；若相机存在明显畸变，使用正确校正的图像和配套内参。

脚本关闭 RealSense 的 TF 发布，避免标定结果与相机驱动为同一光学坐标系发布不同父变换。自行启动相机时也应避免该冲突。

## 标定流程

1. 将标定板放入相机视野。
2. 确认工作空间安全，使用示教器手动改变机械臂位姿。
3. 等机械臂与标记稳定后，点击原生 RQT 窗口中的 **Take Sample**。
4. 建议采集约 15–25 组不同位姿，包含多个轴向旋转，避免移动过程中采样。
5. 查看自动计算的结果，可切换原生窗口内的 OpenCV 标定算法。
6. 点击 **Save** 保存。

即使 TF 尚未就绪，原生窗口也会先打开；只有两路时间匹配的 TF 均有效且稳定时，采样按钮才会启用。

### 无界面模式

在启动命令末尾添加 `gui:=false`。每次调整位姿并静止后：

```bash
ros2 service call /easy_handeye2/calibration/take_sample easy_handeye2_msgs/srv/TakeSample '{}'
```

采完后计算，确认返回 `valid: true` 再保存：

```bash
ros2 service call /easy_handeye2/calibration/compute_calibration easy_handeye2_msgs/srv/ComputeCalibration '{}'
ros2 service call /easy_handeye2/calibration/save_calibration easy_handeye2_msgs/srv/SaveCalibration '{}'
```

## 标定结果与发布

easy_handeye2 将 YAML 格式的结果保存到：

```text
~/.ros2/easy_handeye2/calibrations/my_eob_calib.calib
```

眼在手上示例对应 `my_eih_calib.calib`。文件包含平移（米）、旋转四元数及坐标系参数。

发布时使用同一个标定名称：

```bash
ros2 launch easy_handeye2 publish.launch.py name:=my_eob_calib
```

眼在手外发布 `base → camera_color_optical_frame`，眼在手上发布 `wrist_3_link → camera_color_optical_frame`。

在机器人和相机正常运行时，还可启动原生评估工具：

```bash
ros2 launch easy_handeye2 evaluate.launch.py name:=my_eob_calib
```

实际应用前，应通过独立验证位姿检查标定精度。

## 常见问题

在另一个已 source 工作区的终端，分别检查两路 TF：

```bash
ros2 run tf2_ros tf2_echo base wrist_3_link
ros2 run tf2_ros tf2_echo camera_color_optical_frame aruco_marker_frame
```

| 问题 | 检查项 |
| --- | --- |
| 无相机图像 | USB 连接、RealSense 节点与彩色图像话题 |
| 无标记 TF | 标记可见性、ID、字典、尺寸、内参 |
| 无机械臂 TF | UR3 IP、驱动连接、`/joint_states`、坐标系名称 |
| 原生窗口未显示 | 是否应用本仓库补丁、是否 source 正确工作区 |
| **Take Sample** 为灰色 | 两路 TF 是否同时可用，以及机械臂与标记是否静止 |

脚本会保持 ArUco 位姿话题的订阅，使检测在关闭图像预览或无界面运行时也保持启用。

## 验证情况与许可

- 独立工作区中，5 个固定源码依赖包均重新编译通过。
- 已验证真实 UR3、D435、两路 TF、原生窗口及采样功能。
- 两种标定模式均通过合成 TF 的采样、计算和保存测试，结果 TF 发布已验证。

以上验证说明功能流程正常，不代表已量化所有实机标定精度。

本项目的启动脚本与文档采用 [BSD 3-Clause](LICENSE) 许可证；easy_handeye2 修改部分遵循其上游 [LGPLv3](LICENSE.easy_handeye2.md) 许可证（[GPLv3](LICENSE.GPL-3.0.txt)）。其他依赖遵循各自的上游许可。

感谢 [easy_handeye2](https://github.com/marcoesposito1988/easy_handeye2)、[aruco_ros](https://github.com/pal-robotics/aruco_ros)、[Universal Robots ROS 2 Driver](https://github.com/UniversalRobots/Universal_Robots_ROS2_Driver) 和 [realsense-ros](https://github.com/IntelRealSense/realsense-ros) 的维护者。
