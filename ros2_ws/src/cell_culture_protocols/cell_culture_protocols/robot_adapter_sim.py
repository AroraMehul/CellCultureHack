from __future__ import annotations

import time
from dataclasses import dataclass

from .engine import RobotAdapter
from .world_model import WorldModel, Station


@dataclass
class MoveResult:
    success: bool
    message: str = ""


class GazeboMoveItAdapter(RobotAdapter):
    """Simulation adapter stub for Gazebo + MoveIt.

    This class is structured so that it can later be extended to use rclpy and
    MoveIt 2 APIs to plan and execute real motions. For now, it only sleeps to
    simulate time passing and relies on the world model for station poses.
    """

    def __init__(self, world: WorldModel) -> None:
        self._world = world

    def _simulate_move_to_station(self, station: Station) -> MoveResult:
        # Placeholder for real motion planning + execution.
        time.sleep(0.1)
        return MoveResult(success=True)

    def transfer_flask(self, flask_id: str, from_station: str, to_station: str) -> None:
        from_s = self._world.get_station(from_station)
        to_s = self._world.get_station(to_station)
        result = self._simulate_move_to_station(from_s)
        if not result.success:
            raise RuntimeError(f"Failed to move to station '{from_station}': {result.message}")
        result = self._simulate_move_to_station(to_s)
        if not result.success:
            raise RuntimeError(f"Failed to move to station '{to_station}': {result.message}")

    def open_cap(self, flask_id: str, station: str) -> None:
        station_obj = self._world.get_station(station)
        result = self._simulate_move_to_station(station_obj)
        if not result.success:
            raise RuntimeError(f"Failed to move to station '{station}' for cap open: {result.message}")

    def close_cap(self, flask_id: str, station: str) -> None:
        station_obj = self._world.get_station(station)
        result = self._simulate_move_to_station(station_obj)
        if not result.success:
            raise RuntimeError(f"Failed to move to station '{station}' for cap close: {result.message}")

    def wait(self, seconds: float) -> None:
        time.sleep(seconds)

