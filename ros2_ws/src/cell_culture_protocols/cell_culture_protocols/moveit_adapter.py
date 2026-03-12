"""
MoveIt 2 adapter: drives the robot in simulation (or real) via the MoveGroup action.

Requires the move_group node to be running (e.g. from ur_simulation_gz + MoveIt launch).
"""

from __future__ import annotations

import logging
import time

from .engine import RobotAdapter
from .world_model import WorldModel, Station, Pose

LOG = logging.getLogger(__name__)


def _pose_to_ros_pose(pose: Pose):
    """Convert world_model.Pose to geometry_msgs/Pose (built at runtime to avoid import at module level)."""
    from geometry_msgs.msg import Pose as RosPose, Point, Quaternion
    p = RosPose()
    p.position = Point(x=float(pose.x), y=float(pose.y), z=float(pose.z))
    p.orientation = Quaternion(x=float(pose.qx), y=float(pose.qy), z=float(pose.qz), w=float(pose.qw))
    return p


def _build_move_group_goal(
    station: Station,
    group_name: str,
    link_name: str,
):
    """Build a MoveGroup.Goal for moving the end-effector to the station pose."""
    from std_msgs.msg import Header
    from geometry_msgs.msg import Point
    from shape_msgs.msg import SolidPrimitive
    from moveit_msgs.msg import (
        MotionPlanRequest,
        Constraints,
        PositionConstraint,
        OrientationConstraint,
        BoundingVolume,
    )
    from moveit_msgs.action import MoveGroup

    pose = station.pose
    frame_id = station.frame

    # Position constraint: goal region (sphere) so the planner can choose a reachable pose within it.
    # Radius 1.5 cm is typical for "place at station"; tight enough for accuracy, loose enough to be achievable.
    pos = PositionConstraint()
    pos.header = Header(frame_id=frame_id)
    pos.link_name = link_name
    pos.target_point_offset.x = 0.0
    pos.target_point_offset.y = 0.0
    pos.target_point_offset.z = 0.0
    region = BoundingVolume()
    sphere = SolidPrimitive()
    sphere.type = SolidPrimitive.SPHERE
    sphere.dimensions = [0.015]  # 1.5 cm radius goal region
    region.primitives = [sphere]
    region.primitive_poses = [_pose_to_ros_pose(pose)]
    pos.constraint_region = region
    pos.weight = 1.0

    # Orientation constraint: relaxed tolerances so the planner can avoid singularities / awkward poses.
    orient = OrientationConstraint()
    orient.header = Header(frame_id=frame_id)
    orient.link_name = link_name
    orient.orientation.x = pose.qx
    orient.orientation.y = pose.qy
    orient.orientation.z = pose.qz
    orient.orientation.w = pose.qw
    orient.absolute_x_axis_tolerance = 0.05
    orient.absolute_y_axis_tolerance = 0.05
    orient.absolute_z_axis_tolerance = 0.05
    orient.weight = 1.0

    constraints = Constraints()
    constraints.name = "pose_goal"
    constraints.position_constraints = [pos]
    constraints.orientation_constraints = [orient]

    request = MotionPlanRequest()
    request.group_name = group_name
    request.num_planning_attempts = 10
    request.allowed_planning_time = 10.0
    request.max_velocity_scaling_factor = 0.05
    request.max_acceleration_scaling_factor = 0.05
    request.goal_constraints = [constraints]

    goal = MoveGroup.Goal()
    goal.request = request
    return goal


class MoveIt2Adapter(RobotAdapter):
    """
    Adapter that sends motion goals to MoveIt 2 (move_group node).

    Use this when Gazebo (or real robot) and the move_group node are running.
    """

    def __init__(
        self,
        node: "rclpy.node.Node",
        world: WorldModel,
        *,
        move_action_name: str = "/move_action",
        planning_group: str = "ur_manipulator",
        end_effector_link: str = "tool0",
    ) -> None:
        import rclpy
        from rclpy.action import ActionClient
        from moveit_msgs.action import MoveGroup

        self._node = node
        self._world = world
        self._move_action_name = move_action_name
        self._planning_group = planning_group
        self._link_name = end_effector_link
        self._client = ActionClient(node, MoveGroup, move_action_name)

    def _wait_for_server(self, timeout_sec: float = 10.0) -> bool:
        import rclpy
        if self._client.wait_for_server(timeout_sec=timeout_sec):
            return True
        LOG.error(
            "MoveGroup action server '%s' not available. Start the sim and move_group (e.g. ros2 launch ur_simulation_gz ur_sim_control.launch.py).",
            self._move_action_name,
        )
        return False

    def _move_to_station(self, station: Station, timeout_sec: float = 120.0) -> None:
        import rclpy
        from rclpy.executors import SingleThreadedExecutor

        if not self._wait_for_server(timeout_sec=5.0):
            raise RuntimeError(
                f"MoveGroup action server '{self._move_action_name}' not available. "
                "Start Gazebo and the move_group node first."
            )

        LOG.info(
            "MoveIt goal: frame=%s position=(%.3f, %.3f, %.3f)",
            station.frame, station.pose.x, station.pose.y, station.pose.z,
        )
        goal_msg = _build_move_group_goal(
            station,
            group_name=self._planning_group,
            link_name=self._link_name,
        )

        send_future = self._client.send_goal_async(goal_msg)
        executor = SingleThreadedExecutor()
        executor.add_node(self._node)
        executor.spin_until_future_complete(send_future, timeout_sec=5.0)

        if not send_future.done():
            raise RuntimeError("Send goal timed out")
        goal_handle = send_future.result()
        if not goal_handle.accepted:
            raise RuntimeError("MoveGroup goal was rejected")

        result_future = goal_handle.get_result_async()
        executor.spin_until_future_complete(result_future, timeout_sec=timeout_sec)
        if not result_future.done():
            goal_handle.cancel_goal_async()
            raise RuntimeError("Move execution timed out")

        result = result_future.result().result
        from moveit_msgs.msg import MoveItErrorCodes
        if result.error_code.val != MoveItErrorCodes.SUCCESS:
            raise RuntimeError(
                f"MoveGroup failed with error code {result.error_code.val}"
            )

    def transfer_flask(self, flask_id: str, from_station: str, to_station: str) -> None:
        """Transfer using an up–across–down pattern with multiple waypoints.

        Pattern (all in the station frame, typically base_link):
          from -> from_up -> corridor_up -> to_up -> to
        This is closer to how industrial cells are programmed in practice and
        tends to avoid singular/awkward configurations.
        """
        from_s = self._world.get_station(from_station)
        to_s = self._world.get_station(to_station)

        if from_s.frame != to_s.frame:
            LOG.warning(
                "transfer_flask: station frames differ (%s vs %s), using from_station frame",
                from_s.frame,
                to_s.frame,
            )
        frame = from_s.frame

        # Choose a clearance height comfortably above both stations.
        clear_z = max(from_s.pose.z, to_s.pose.z) + 0.20

        from_up = Station(
            name=f"{from_station}_up",
            frame=frame,
            pose=Pose(
                x=from_s.pose.x,
                y=from_s.pose.y,
                z=clear_z,
                qx=from_s.pose.qx,
                qy=from_s.pose.qy,
                qz=from_s.pose.qz,
                qw=from_s.pose.qw,
            ),
            approach_offset_z=0.0,
        )
        to_up = Station(
            name=f"{to_station}_up",
            frame=frame,
            pose=Pose(
                x=to_s.pose.x,
                y=to_s.pose.y,
                z=clear_z,
                qx=to_s.pose.qx,
                qy=to_s.pose.qy,
                qz=to_s.pose.qz,
                qw=to_s.pose.qw,
            ),
            approach_offset_z=0.0,
        )
        corridor_up = Station(
            name=f"corridor_{from_station}_to_{to_station}",
            frame=frame,
            pose=Pose(
                x=(from_up.pose.x + to_up.pose.x) / 2.0,
                y=(from_up.pose.y + to_up.pose.y) / 2.0,
                z=clear_z,
                qx=from_s.pose.qx,
                qy=from_s.pose.qy,
                qz=from_s.pose.qz,
                qw=from_s.pose.qw,
            ),
            approach_offset_z=0.0,
        )

        LOG.info("MoveIt: moving to %s to pick flask %s", from_station, flask_id)
        self._move_to_station(from_s)

        LOG.info("MoveIt: moving to %s (up)", from_up.name)
        self._move_to_station(from_up)

        LOG.info("MoveIt: moving via corridor between %s and %s", from_station, to_station)
        self._move_to_station(corridor_up)

        LOG.info("MoveIt: moving to %s (up)", to_up.name)
        self._move_to_station(to_up)

        LOG.info("MoveIt: moving to %s to place flask %s", to_station, flask_id)
        self._move_to_station(to_s)

    def open_cap(self, flask_id: str, station: str) -> None:
        station_obj = self._world.get_station(station)
        LOG.info("MoveIt: moving to %s to open cap for flask %s", station, flask_id)
        self._move_to_station(station_obj)
        # TODO: trigger cap opener hardware when integrated

    def close_cap(self, flask_id: str, station: str) -> None:
        station_obj = self._world.get_station(station)
        LOG.info("MoveIt: moving to %s to close cap for flask %s", station, flask_id)
        self._move_to_station(station_obj)
        # TODO: trigger cap opener hardware when integrated

    def wait(self, seconds: float) -> None:
        time.sleep(seconds)
