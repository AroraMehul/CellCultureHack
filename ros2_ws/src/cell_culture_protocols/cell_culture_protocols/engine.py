from __future__ import annotations

import logging
from typing import Iterable

from .protocol import Protocol, StepType
from .world_model import WorldModel

LOG = logging.getLogger(__name__)


class RobotAdapterError(Exception):
    pass


class RobotAdapter:
    """Abstract interface for robot operations used by the protocol engine."""

    def transfer_flask(self, flask_id: str, from_station: str, to_station: str) -> None:
        raise NotImplementedError

    def open_cap(self, flask_id: str, station: str) -> None:
        raise NotImplementedError

    def close_cap(self, flask_id: str, station: str) -> None:
        raise NotImplementedError

    def wait(self, seconds: float) -> None:
        raise NotImplementedError


class ProtocolEngine:
    def __init__(self, world: WorldModel, adapter: RobotAdapter) -> None:
        self._world = world
        self._adapter = adapter

    def run(self, protocol: Protocol) -> None:
        LOG.info("Starting protocol '%s' with %d steps", protocol.name, len(protocol.steps))
        for index, step in enumerate(protocol.steps):
            LOG.info("Executing step %d: %s", index + 1, step.type.value)
            if step.type is StepType.TRANSFER_FLASK:
                flask_id = step.params["flask_id"]
                from_station = step.params["from"]
                to_station = step.params["to"]
                self._ensure_flask_at_station(flask_id, from_station)
                self._adapter.transfer_flask(flask_id, from_station, to_station)
                self._world.update_flask_location(flask_id, to_station)
            elif step.type is StepType.OPEN_CAP:
                flask_id = step.params["flask_id"]
                station = step.params["station"]
                self._ensure_flask_at_station(flask_id, station)
                self._adapter.open_cap(flask_id, station)
            elif step.type is StepType.CLOSE_CAP:
                flask_id = step.params["flask_id"]
                station = step.params["station"]
                self._ensure_flask_at_station(flask_id, station)
                self._adapter.close_cap(flask_id, station)
            elif step.type is StepType.WAIT:
                seconds = float(step.params["seconds"])
                self._adapter.wait(seconds)
            else:
                raise ValueError(f"Unsupported step type: {step.type}")

        LOG.info("Protocol '%s' completed", protocol.name)

    def _ensure_flask_at_station(self, flask_id: str, station_name: str) -> None:
        location = self._world.get_flask_location(flask_id)
        if location.station_name != station_name:
            raise RobotAdapterError(
                f"Flask '{flask_id}' expected at '{station_name}' but is at '{location.station_name}'"
            )

