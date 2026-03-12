from __future__ import annotations

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description() -> LaunchDescription:
    """Launch UR simulation with Gazebo and MoveIt using upstream packages.

    This keeps bringup logic in one place while delegating most heavy lifting
    to the official Universal Robots and MoveIt launch files.
    """
    ur_simulation_pkg = FindPackageShare("ur_simulation_gz")
    moveit_demo_pkg = FindPackageShare("ur_moveit_config")
    protocols_share = FindPackageShare("cell_culture_protocols")

    world_cfg = LaunchConfiguration("world")

    world_default = PathJoinSubstitution(
        [protocols_share, "config", "world_example.yaml"]
    )

    world_arg = DeclareLaunchArgument(
        "world",
        default_value=world_default,
        description="World configuration YAML used for station visualization.",
    )

    ur_sim_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [ur_simulation_pkg, "/launch/ur_sim_control.launch.py"]
        )
    )

    moveit_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [moveit_demo_pkg, "/launch/ur_moveit.launch.py"]
        )
    )

    station_markers_node = Node(
        package="cell_culture_protocols",
        executable="visualize_stations",
        name="station_marker_publisher",
        output="screen",
        arguments=["--world", world_cfg],
    )

    return LaunchDescription(
        [
            world_arg,
            ur_sim_launch,
            moveit_launch,
            station_markers_node,
        ]
    )

