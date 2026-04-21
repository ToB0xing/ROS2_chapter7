import launch
import launch_ros
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    # 获得一个默认的机器人URDF文件路径
    urdfpkg_path = get_package_share_directory('fishbot_description')
    urdf_path = os.path.join(urdfpkg_path, 'urdf', 'first_robot.urdf')
    default_rviz_config_path = os.path.join(urdfpkg_path, 'config', 'display_robot_model.rviz') 
    # 声明一个urdf目录的参数，方便修改
    action_declare_urdf_dir = launch.actions.DeclareLaunchArgument(
        name='urdf_dir',
        default_value=urdf_path,
        description='The path of the urdf file'
    )
    # 通过文件路径，获取内容并转化成参数值对象，以供robot_state_publisher节点使用
    command_result = launch.substitutions.Command(['xacro ', launch.substitutions.LaunchConfiguration('urdf_dir')])
    robot_description_value = launch_ros.parameter_descriptions.ParameterValue(command_result, value_type=str)
    action_robot_state_publisher = launch_ros.actions.Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description_value
        }]
    )

    action_joint_state_publisher = launch_ros.actions.Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        output='screen',
    )

    action_rviz2 = launch_ros.actions.Node(
        package='rviz2',
        executable='rviz2',
        output='screen',
        arguments=['-d', default_rviz_config_path]
    )   

    return launch.LaunchDescription([
        action_declare_urdf_dir,
        action_robot_state_publisher,
        action_joint_state_publisher,
        action_rviz2,
    ])