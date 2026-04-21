import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
import os
from launch_ros.actions import Node

def generate_launch_description():
    # 获得一个默认的机器人URDF文件路径
    urdfpkg_path = get_package_share_directory('fishbot_description')
    xacro_path = os.path.join(urdfpkg_path, 'urdf', 'fishbot/fishbot.urdf.xacro')
    default_gazebo_world_path = os.path.join(urdfpkg_path, 'world', 'test_room.world') 
    # 声明一个xacro目录的参数，方便修改
    action_declare_xacro_dir = launch.actions.DeclareLaunchArgument(
        name='xacro_dir',
        default_value=xacro_path,
        description='The path of the xacro file'
    )
    # 通过文件路径，获取内容并转化成参数值对象，以供robot_state_publisher节点使用
    command_result = launch.substitutions.Command(['xacro ', launch.substitutions.LaunchConfiguration('xacro_dir')])
    robot_description_value = launch_ros.parameter_descriptions.ParameterValue(command_result, value_type=str)
    my_slam_params_file = os.path.join(
        get_package_share_directory('fishbot_description'), # 替换为你的实际包名
        'config',
        'my_slam_params.yaml'
    )

    start_async_slam_toolbox_node = Node(
        parameters=[
          my_slam_params_file,
          {'use_sim_time': True}
        ],
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen'
    )
    
    action_robot_state_publisher = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description_value,
            'use_sim_time': True
        }]
    )

    action_gazebo = launch.actions.IncludeLaunchDescription(
        launch.launch_description_sources.PythonLaunchDescriptionSource(
            os.path.join(get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')
        ),
        launch_arguments={'world': default_gazebo_world_path, 'verbose': 'true'}.items()
    ) 

    action_spawn_entity = launch_ros.actions.Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'fishbot'],
        output='screen'
    )

    action_load_joint_state_broadcaster = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', 'fishbot_joint_state_broadcaster', '--set-state', 'active'],
        output='screen'
    )
    '''
    action_load_effort_controllers = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', 'fishbot_effort_controller', '--set-state', 'active'],
        output='screen'
    )
    '''
    action_load_diff_drive_controller = launch.actions.ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller', 'fishbot_diff_drive_controller', '--set-state', 'active'],
        output='screen'
    )
    return launch.LaunchDescription([
        action_declare_xacro_dir,
        action_robot_state_publisher,
        action_gazebo,
        action_spawn_entity,
        launch.actions.RegisterEventHandler(launch.event_handlers.OnProcessExit(
            target_action=action_spawn_entity,
            on_exit=[action_load_joint_state_broadcaster]
        )),
        launch.actions.RegisterEventHandler(launch.event_handlers.OnProcessExit(
            target_action=action_load_joint_state_broadcaster,
            on_exit=[action_load_diff_drive_controller]
        )),
        
        #start_async_slam_toolbox_node
    ])