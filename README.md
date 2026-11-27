# 基于 ROS 2 和 Navigation 2 自动巡检机器人

## 1.项目介绍

本项目基于 ROS 2 和  Navigation 2 设计了一个自动巡检机器人仿真功能。

该巡检机器人要能够在不同的目标点之间进行循环移动，每到达一个目标点后首先通过语音播放到达的目标点信息，接着通过摄像头采集一张实时的图像并保存到本地。

各功能包功能如下：
- fishbot_description 机器人描述文件，包含仿真相关配置
- fishbot_navigation2 机器人导航配置文件
- fishbot_application 机器人导航应用 Python 代码
- fishbot_application_cpp 机器人导航应用 C++ 代码
- autopatrol_interfaces  自动巡检相关接口
- autopatrol_robot  自动巡检实现功能包

## 2.使用方法

本项目开发平台信息如下：

- 系统版本： Ubunt22.04
- ROS 版本：ROS 2 Humble

### 2.1安装

本项目建图采用 slam-toolbox，导航采用 Navigation 2 ,仿真采用 Gazebo，运动控制采用 ros2-control 实现，构建之前请先安装依赖，指令如下：

1. 安装 SLAM 和 Navigation 2

```
sudo apt install ros-$ROS_DISTRO-nav2-bringup ros-$ROS_DISTRO-slam-toolbox
```

2. 安装仿真相关功能包

```
sudo apt install ros-$ROS_DISTRO-robot-state-publisher  ros-$ROS_DISTRO-joint-state-publisher ros-$ROS_DISTRO-gazebo-ros-pkgs ros-$ROS_DISTRO-ros2-controllers ros-$ROS_DISTRO-xacro
```

3. 安装语音合成和图像相关功能包

```
sudo apt install python3-pip  -y
sudo apt install espeak-ng -y
sudo pip3 install espeakng
sudo apt install ros-$ROS_DISTRO-tf-transformations
sudo pip3 install transforms3d
```

### 2.2运行

安装完成依赖后，可以使用 colcon 工具进行构建和运行。

构建功能包

```
colcon build
```

运行仿真

```
source install/setup.bash
ros2 launch fishbot_description gazebo_sim.launch.py
```

运行导航

```
source install/setup.bash
ros2 launch fishbot_navigation2 navigation2.launch.py
```

运行自动巡检

```
source install/setup.bash
ros2 launch autopatrol_robot autopatrol.launch.py
```

## 3.项目结构梳理

按"造机器人 → 加控制器 → 建导航 → 写接口 → 写应用 → 总启动"的顺序。

### 3.1 五个功能包分工

| 功能包 | 角色 | 核心内容 |
|---|---|---|
| `autopatrol_interfaces` | 自定义接口 | `SpeechText.srv`（语音服务：请求 text → 响应 result） |
| `fishbot_description` | 机器人本体模型 | URDF/xacro、Gazebo 世界、传感器插件、控制器 |
| `fishbot_navigation2` | 导航 | Nav2 参数、地图、navigation2.launch |
| `fishbot_application` | 学习用 demo 节点 | init_robot_pose、nav_to_pose、waypoint_follower、get_robot_pose |
| `auto_patrol_robot` | 项目主体 | patrol_node、speaker、patrol.launch、patrol_config.yaml |

### 3.2 机器人本体（fishbot_description）

#### 机器人身体（URDF/xacro）

文件在 `fishbot_description/urdf/fishbot/` 下，每个文件是一个宏（macro），最后被主文件组装。

| 文件 | 完成什么任务 |
|---|---|
| `common_inertia.xacro` | 公共惯量宏（质量+转动惯量），所有部件共用 |
| `base.urdf.xacro` | 底盘：`base_footprint`（坐标原点）+ `base_link`（车身） |
| `sensor/camera.urdf.xacro` | 相机本体：`camera_link` + `camera_optical_link` |
| `sensor/laser.urdf.xacro` | 激光雷达：`laser_link` + `laser_cylinder_link` |
| `sensor/imu.urdf.xacro` | IMU 惯性单元：`imu_link` |
| `actuator/wheel.urdf.xacro` | 驱动轮：`continuous` 关节（无限旋转） |
| `actuator/caster.urdf.xacro` | 万向轮：`fixed` 关节（支撑，不驱动） |
| `actuator/arm.urdf.xacro` | 机械臂：`revolute` 关节（位置控制） |
| `fishbot.urdf.xacro` | **主文件**：include 所有宏并调用组装 |

主文件 `fishbot.urdf.xacro` 的组装逻辑：先 include 所有部件的宏定义，再调用宏把部件拼起来（给出 xyz 位置），最后加载传感器插件和 ros2_control。

#### 让机器人动起来（控制器/插件）

| 文件 | 完成什么任务 |
|---|---|
| `plugins/gazebo_control_plugin.xacro` | 差速驱动插件：`cmd_vel` → 左右轮转动 + 发布 `odom` |
| `plugins/gazebo_sensor_plugin.xacro` | 传感器插件：激光、IMU、相机（libgazebo_ros_camera.so） |
| `fishbot.ros2_control.xacro` | ros2_control 硬件接口：声明关节的 command/state interface |
| `config/fishbot_ros2_controller.yaml` | 控制器配置：注册 4 个控制器 |

`fishbot_ros2_controller.yaml` 里的 4 个控制器：

| 控制器 | 作用 |
|---|---|
| `fishbot_joint_state_broadcaster` | 发布关节状态（TF 用） |
| `fishbot_effort_controller` | 力矩控制（备用） |
| `fishbot_diff_drive_controller` | 差速驱动（主控制器，接收 cmd_vel） |
| `fishbot_arm_controller` | 机械臂位置控制 |

#### 仿真环境

| 文件 | 完成什么任务 |
|---|---|
| `world/custom_room.world` | Gazebo 世界（房子、墙体） |
| `launch/gazebo_sim.launch.py` | xacro 展开 → robot_state_publisher → Gazebo → spawn 机器人 → 激活控制器 |
| `launch/display_robot.launch.py` | 只在 RViz 显示机器人（不仿真） |

### 3.3 导航（fishbot_navigation2）

| 文件 | 完成什么任务 |
|---|---|
| `maps/room.yaml` + `room.pgm` | 地图：`room.pgm` 占位图 + `room.yaml` 分辨率/原点/比例尺 |
| `config/nav2_params.yaml` | Nav2 参数：AMCL 定位 + 代价地图 + 规划器 + 控制器（RPP） |
| `launch/navigation2.launch.py` | 启动 Nav2（bringup）+ RViz |

### 3.4 自定义接口（autopatrol_interfaces）

| 文件 | 完成什么任务 |
|---|---|
| `srv/SpeechText.srv` | 语音服务接口：请求 `string text` → 响应 `bool result` |

### 3.5 应用层

#### fishbot_application（学习用 demo 节点）

| 文件 | 完成什么任务 |
|---|---|
| `init_robot_pose.py` | 初始化位姿（setInitialPose） |
| `nav_to_pose.py` | 导航到单个目标点 |
| `waypoint_follower.py` | 导航到多个航点 |
| `get_robot_pose.py` | 通过 TF 获取当前位姿 |

#### auto_patrol_robot（项目主体）

| 文件 | 完成什么任务 |
|---|---|
| `speaker.py` | 语音服务节点：提供 `/speech_text` 服务，espeakng 朗读 |
| `patrol_node.py` | 巡逻主节点：初始化位姿 → 循环导航 → 拍照 → 语音播报 |
| `config/patrol_config.yaml` | 巡逻参数：`initial_point`（起点）+ `target_points`（目标点） |
| `launch/patrol.launch.py` | 总启动文件 |

### 3.6 总启动 patrol.launch.py

一条命令串起全部：

1. `gazebo_sim.launch` → 机器人进 Gazebo（含相机插件）
2. `navigation2.launch` → Nav2 导航 + RViz
3. `speaker` 节点 → 语音服务
4. `patrol_node` 节点 → 巡逻主逻辑（延迟 8 秒）

### 3.7 数据流

```
相机插件 ──/camera_sensor/image_raw──> patrol_node ──/speech_text服务──> speaker
Nav2 ──规划路径──> patrol_node ──goToPose──> diff_drive_controller ──> 轮子转动
robot_state_publisher ──/robot_description──> Gazebo(spawn)
```

## 4.作者

- [fishros](https://github.com/fishros) 老师
- [Lyy](https://gitee.com/Liyangyang0417) 学生