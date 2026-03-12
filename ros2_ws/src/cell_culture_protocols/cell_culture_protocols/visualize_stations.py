from __future__ import annotations

import argparse
import logging
from pathlib import Path

import rclpy
from rclpy.node import Node
from visualization_msgs.msg import Marker, MarkerArray

from .world_model import WorldModel

LOG = logging.getLogger(__name__)


class StationMarkerPublisher(Node):
    """Publish simple RViz markers for each station pose.

    This helps visualize where the start and end poses are relative to the robot
    and the planned trajectory.
    """

    def __init__(self, world_path: Path) -> None:
        super().__init__("station_marker_publisher")
        self._world = WorldModel.from_config(self._load_world(world_path))
        self._pub = self.create_publisher(MarkerArray, "station_markers", 10)
        self._timer = self.create_timer(1.0, self._on_timer)

    @staticmethod
    def _load_world(path: Path):
        import yaml

        with path.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def _on_timer(self) -> None:
        markers = MarkerArray()
        now = self.get_clock().now().to_msg()
        for i, station in enumerate(self._world._stations.values()):
            m = Marker()
            m.header.stamp = now
            m.header.frame_id = station.frame
            m.ns = "stations"
            m.id = i
            m.type = Marker.SPHERE
            m.action = Marker.ADD
            m.pose.position.x = station.pose.x
            m.pose.position.y = station.pose.y
            m.pose.position.z = station.pose.z
            m.pose.orientation.x = station.pose.qx
            m.pose.orientation.y = station.pose.qy
            m.pose.orientation.z = station.pose.qz
            m.pose.orientation.w = station.pose.qw
            m.scale.x = 0.04
            m.scale.y = 0.04
            m.scale.z = 0.04
            # First station: green, second: blue, others: gray
            if i == 0:
                m.color.r = 0.1
                m.color.g = 0.9
                m.color.b = 0.1
            elif i == 1:
                m.color.r = 0.1
                m.color.g = 0.1
                m.color.b = 0.9
            else:
                m.color.r = 0.5
                m.color.g = 0.5
                m.color.b = 0.5
            m.color.a = 0.8
            markers.markers.append(m)
        self._pub.publish(markers)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description="Publish RViz markers for stations from a world config.")
    parser.add_argument("--world", type=Path, required=True, help="Path to world configuration YAML.")
    args = parser.parse_args()

    rclpy.init()
    node = StationMarkerPublisher(args.world)
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
 
 
if __name__ == "__main__":
    main()
