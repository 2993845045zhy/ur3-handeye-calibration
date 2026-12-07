"""UR3 + RealSense + ArUco hand-eye calibration using native easy_handeye2 nodes."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    args = [
        DeclareLaunchArgument('name', default_value='my_eob_calib'),
        DeclareLaunchArgument('calibration_type', default_value='eye_on_base',
                              choices=['eye_in_hand', 'eye_on_base']),
        DeclareLaunchArgument('robot_base_frame', default_value='base'),
        DeclareLaunchArgument('robot_effector_frame', default_value='wrist_3_link'),
        DeclareLaunchArgument('tracking_base_frame', default_value='camera_color_optical_frame'),
        DeclareLaunchArgument('tracking_marker_frame', default_value='aruco_marker_frame'),
        DeclareLaunchArgument('marker_id', default_value='409'),
        DeclareLaunchArgument('marker_size', default_value='0.095',
                              description='Black marker square edge length in meters'),
        DeclareLaunchArgument('image_topic', default_value='/camera/camera/color/image_raw'),
        DeclareLaunchArgument('camera_info_topic', default_value='/camera/camera/color/camera_info'),
        DeclareLaunchArgument('start_camera', default_value='true'),
        DeclareLaunchArgument('start_robot', default_value='false',
                              description='Start the official UR3 driver (requires robot_ip)'),
        DeclareLaunchArgument('robot_ip', default_value='',
                              description='Robot IP; only needed when start_robot is true'),
        DeclareLaunchArgument('gui', default_value='true',
                              description='Enable the native easy_handeye2 RQT calibrator'),
        DeclareLaunchArgument('preview', default_value=LaunchConfiguration('gui'),
                              description='Show the native ROS ArUco image viewer'),
    ]
    calibration_params = {
        key: LaunchConfiguration(key) for key in (
            'name', 'calibration_type', 'robot_base_frame', 'robot_effector_frame',
            'tracking_base_frame', 'tracking_marker_frame',
        )
    }

    # Optional official driver, with no trajectory controller activated.
    robot = GroupAction(
        condition=IfCondition(LaunchConfiguration('start_robot')),
        actions=[IncludeLaunchDescription(
            PythonLaunchDescriptionSource(PathJoinSubstitution([
                FindPackageShare('ur_robot_driver'), 'launch', 'ur_control.launch.py',
            ])),
            launch_arguments={
                'ur_type': 'ur3',
                'robot_ip': LaunchConfiguration('robot_ip'),
                'headless_mode': 'false',
                'launch_rviz': 'false',
                'activate_joint_controller': 'false',
            }.items(),
        )],
    )

    # Only the RGB stream is needed. Do not give the optical frame a second TF parent.
    camera = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        namespace='camera',
        name='camera',
        condition=IfCondition(LaunchConfiguration('start_camera')),
        output='screen',
        parameters=[{
            'enable_color': True,
            'enable_depth': False,
            'enable_infra': False,
            'enable_infra1': False,
            'enable_infra2': False,
            'enable_gyro': False,
            'enable_accel': False,
            'publish_tf': False,
        }],
    )

    # Set RealSense topics directly; no modification of upstream aruco_ros is needed.
    aruco = Node(
        package='aruco_ros',
        executable='single',
        output='screen',
        parameters=[{
            'image_is_rectified': True,
            'marker_id': ParameterValue(LaunchConfiguration('marker_id'), value_type=int),
            'marker_size': ParameterValue(LaunchConfiguration('marker_size'), value_type=float),
            'camera_frame': LaunchConfiguration('tracking_base_frame'),
            'reference_frame': LaunchConfiguration('tracking_base_frame'),
            'marker_frame': LaunchConfiguration('tracking_marker_frame'),
        }],
        remappings=[
            ('/image', LaunchConfiguration('image_topic')),
            ('/camera_info', LaunchConfiguration('camera_info_topic')),
        ],
    )

    # aruco_ros skips detection if nobody subscribes to its output topics.
    # The native viewer activates detection and also shows the camera before RQT is ready.
    preview = Node(
        package='rqt_image_view',
        executable='rqt_image_view',
        arguments=['/aruco_single/result'],
        condition=IfCondition(LaunchConfiguration('preview')),
        output='screen',
    )
    # Keep detection active even if the user closes the viewer or runs headless.
    marker_monitor = ExecuteProcess(
        cmd=['ros2', 'topic', 'hz', '/aruco_single/pose'],
        output='screen',
    )

    # Native easy_handeye2 sampling, calculation and storage; no custom GUI or robot motion.
    server = Node(
        package='easy_handeye2',
        executable='handeye_server',
        name='handeye_server',
        output='screen',
        parameters=[calibration_params, {'start_without_tf': True}],
    )
    rqt = Node(
        package='easy_handeye2',
        executable='rqt_calibrator.py',
        name='handeye_rqt_calibrator',
        condition=IfCondition(LaunchConfiguration('gui')),
        output='screen',
        parameters=[calibration_params],
    )
    return LaunchDescription(args + [robot, camera, aruco, preview, marker_monitor, server, rqt])
