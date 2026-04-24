#!/usr/bin/env python3
# bringup.launch.py
# 전체 시스템을 한 번에 실행:
# Gazebo(맵+로봇) + webcam_bridge + yolo_detector + emergency_stop + goal_driver

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('emergency_stop_nav')

    # 실행 시 인자로 덮어쓸 수 있는 파라미터
    linear_speed = LaunchConfiguration('linear_speed', default='0.15')
    angular_speed = LaunchConfiguration('angular_speed', default='0.0')
    stream_url = LaunchConfiguration(
        'stream_url', default='http://172.30.64.1:8080/stream'
    )

    # 1. Gazebo 월드 (바로 시작)
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_share, 'launch', 'gazebo_world.launch.py')
        )
    )

    # 2. 웹캠 브리지
    webcam_bridge = Node(
        package='emergency_stop_nav',
        executable='webcam_bridge',
        name='webcam_bridge',
        output='screen',
        parameters=[{'stream_url': stream_url}],
    )

    # 3. YOLO 검출 노드
    yolo_detector = Node(
        package='emergency_stop_nav',
        executable='yolo_detector',
        name='yolo_detector',
        output='screen',
    )

    # 4. 비상정지 필터
    emergency_stop = Node(
        package='emergency_stop_nav',
        executable='emergency_stop',
        name='emergency_stop_filter',
        output='screen',
    )

    # 5. 주행 노드
    goal_driver = Node(
        package='emergency_stop_nav',
        executable='goal_driver',
        name='goal_driver',
        output='screen',
        parameters=[{
            'linear_speed': linear_speed,
            'angular_speed': angular_speed,
        }],
    )

    # Gazebo가 완전히 뜨기 전에 다른 노드가 먼저 올라오면 꼬일 수 있어서
    # 지연 기동을 걸어줌. Gazebo 15초, 나머지 순차.
    delayed_webcam = TimerAction(period=15.0, actions=[webcam_bridge])
    delayed_yolo = TimerAction(period=17.0, actions=[yolo_detector])
    delayed_stop = TimerAction(period=18.0, actions=[emergency_stop])
    delayed_driver = TimerAction(period=20.0, actions=[goal_driver])

    return LaunchDescription([
        DeclareLaunchArgument('linear_speed', default_value='0.15'),
        DeclareLaunchArgument('angular_speed', default_value='0.0'),
        DeclareLaunchArgument(
            'stream_url', default_value='http://172.30.64.1:8080/stream'
        ),
        gazebo,
        delayed_webcam,
        delayed_yolo,
        delayed_stop,
        delayed_driver,
    ])
