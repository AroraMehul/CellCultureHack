from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass

import rclpy
from rclpy.node import Node

from geometry_msgs.msg import Pose
from moveit_msgs.msg import PlanningScene, CollisionObject
from shape_msgs.msg import SolidPrimitive

LOG = logging.getLogger(__name__)


@dataclass
class TableConfig:
    frame_id: str = "base_link"
    size_x: float = 1.4  # length along X [m]
    size_y: float = 0.8  # width along Y [m]
    size_z: float = 0.8  # height [m]
    center_x: float = 0.8
    center_y: float = 0.0
    center_z: float = 0.4  # half of height if table top ~0.8 m


class TableScenePublisher(Node):
    """Add collision geometry (table + optional floor) to the MoveIt planning scene.

    This node publishes a PlanningScene diff with a single box-shaped CollisionObject
    named \"table\". It is meant to be run once after move_group starts so that all
    subsequent plans avoid going through the table.
    """

    def __init__(self, cfg: TableConfig) -> None:
        super().__init__("add_table_to_scene")
        self._cfg = cfg
        self._pub = self.create_publisher(PlanningScene, "planning_scene", 10)
        self._timer = self.create_timer(1.0, self._on_timer)
        self._published = False

    def _on_timer(self) -> None:
        if self._published:
            return

        self.get_logger().info(
            f"Publishing table collision object to planning_scene "
            f"(frame={self._cfg.frame_id}, center=({self._cfg.center_x:.2f}, "
            f"{self._cfg.center_y:.2f}, {self._cfg.center_z:.2f}))"
        )

        # Table collision object
        table = CollisionObject()
        table.id = "table"
        table.header.frame_id = self._cfg.frame_id

        table_primitive = SolidPrimitive()
        table_primitive.type = SolidPrimitive.BOX
        table_primitive.dimensions = [
            float(self._cfg.size_x),
            float(self._cfg.size_y),
            float(self._cfg.size_z),
        ]

        table_pose = Pose()
        table_pose.position.x = float(self._cfg.center_x)
        table_pose.position.y = float(self._cfg.center_y)
        table_pose.position.z = float(self._cfg.center_z)
        table_pose.orientation.w = 1.0

        table.primitives = [table_primitive]
        table.primitive_poses = [table_pose]
        table.operation = CollisionObject.ADD

        # Floor collision object: thin box under the robot to prevent planning
        # below the base plane. Parameters are conservative and can be tuned.
        floor = CollisionObject()
        floor.id = "floor"
        floor.header.frame_id = self._cfg.frame_id

        floor_primitive = SolidPrimitive()
        floor_primitive.type = SolidPrimitive.BOX
        floor_primitive.dimensions = [
            float(self._cfg.size_x * 2.0),
            float(self._cfg.size_y * 2.0),
            0.05,
        ]

        floor_pose = Pose()
        floor_pose.position.x = 0.0
        floor_pose.position.y = 0.0
        floor_pose.position.z = -0.03  # slightly below base_link plane
        floor_pose.orientation.w = 1.0

        floor.primitives = [floor_primitive]
        floor.primitive_poses = [floor_pose]
        floor.operation = CollisionObject.ADD

        # Back wall collision object: thin vertical slab behind the robot to
        # discourage trajectories that go behind the base when a path in front
        # exists. This models the common \"robot at table edge\" setup.
        back_wall = CollisionObject()
        back_wall.id = "back_wall"
        back_wall.header.frame_id = self._cfg.frame_id

        wall_primitive = SolidPrimitive()
        wall_primitive.type = SolidPrimitive.BOX
        wall_thickness = 0.10
        wall_height = 1.5  # approx. robot height
        wall_primitive.dimensions = [
            wall_thickness,  # thin in X
            float(self._cfg.size_y * 2.0),
            wall_height,
        ]

        wall_pose = Pose()
        # Place the wall behind the robot along -X, independent of table center.
        # Assumes base_link is near x ~= 0 and the table/work area is in +X.
        wall_pose.position.x = float(
            -(self._cfg.size_x / 2.0 + wall_thickness / 2.0)
        )
        wall_pose.position.y = float(self._cfg.center_y)
        wall_pose.position.z = wall_height / 2.0
        wall_pose.orientation.w = 1.0

        back_wall.primitives = [wall_primitive]
        back_wall.primitive_poses = [wall_pose]
        back_wall.operation = CollisionObject.ADD

        scene = PlanningScene()
        scene.is_diff = True
        scene.world.collision_objects = [table, floor, back_wall]

        self._pub.publish(scene)
        self._published = True
        self.get_logger().info("Table collision object published.")


def main() -> None:
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser(
        description="Add a table collision object to the MoveIt planning scene."
    )
    parser.add_argument(
        "--frame",
        default="base_link",
        help="Frame for the table center (default: base_link).",
    )
    parser.add_argument(
        "--size-x",
        type=float,
        default=1.4,
        help="Table length in X (default: 1.4 m).",
    )
    parser.add_argument(
        "--size-y",
        type=float,
        default=0.8,
        help="Table width in Y (default: 0.8 m).",
    )
    parser.add_argument(
        "--size-z",
        type=float,
        default=0.8,
        help="Table height in Z (default: 0.8 m).",
    )
    parser.add_argument(
        "--center-x",
        type=float,
        default=0.8,
        help="Table center X (default: 0.8 m).",
    )
    parser.add_argument(
        "--center-y",
        type=float,
        default=0.0,
        help="Table center Y (default: 0.0 m).",
    )
    parser.add_argument(
        "--center-z",
        type=float,
        default=0.4,
        help="Table center Z (default: 0.4 m, i.e. top ~0.8 m).",
    )
    args = parser.parse_args()

    cfg = TableConfig(
        frame_id=args.frame,
        size_x=args.size_x,
        size_y=args.size_y,
        size_z=args.size_z,
        center_x=args.center_x,
        center_y=args.center_y,
        center_z=args.center_z,
    )

    rclpy.init()
    node = TableScenePublisher(cfg)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

