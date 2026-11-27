import os
import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    fishbot_description_dir = get_package_share_directory('fishbot_description')
    fishbot_navigation2_dir = get_package_share_directory('fishbot_navigation2')
    auto_patrol_robot_dir = get_package_share_directory('auto_patrol_robot')

    patrol_config_default = os.path.join(auto_patrol_robot_dir, 'config', 'patrol_config.yaml')

    return launch.LaunchDescription([
        launch.actions.DeclareLaunchArgument('patrol_config', default_value=patrol_config_default,
                                             description='巡逻参数文件路径'),

        # 1. 启动 Gazebo 仿真
        launch.actions.IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                [fishbot_description_dir, '/launch', '/gazebo_sim.launch.py']),
        ),

        # 2. 启动 Navigation2（显式传参数，避开 Nav2 的 include 空参数坑）
        launch.actions.IncludeLaunchDescription(
            PythonLaunchDescriptionSource(
                [fishbot_navigation2_dir, '/launch', '/navigation2.launch.py']),
            launch_arguments={
                'use_sim_time': 'true',
                'map': os.path.join(fishbot_navigation2_dir, 'maps', 'room.yaml'),
                'params_file': os.path.join(fishbot_navigation2_dir, 'config', 'nav2_params.yaml'),
            }.items(),
        ),

        # 3. 启动语音服务节点
        launch_ros.actions.Node(
            package='auto_patrol_robot',
            executable='speaker',
            name='speaker',
            output='screen',
        ),

        # 4. 启动巡逻节点（加载 patrol_config.yaml，延迟 8 秒）
        launch.actions.TimerAction(
            period=8.0,
            actions=[
                launch_ros.actions.Node(
                    package='auto_patrol_robot',
                    executable='patrol_node',
                    name='patrol_node',
                    parameters=[launch.substitutions.LaunchConfiguration('patrol_config')],
                    output='screen',
                ),
            ],
        ),
    ])
