from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    z: float
    qx: float
    qy: float
    qz: float
    qw: float


@dataclass
class Station:
    name: str
    frame: str
    pose: Pose
    approach_offset_z: float = 0.05


@dataclass
class FlaskLocation:
    flask_id: str
    station_name: str


class WorldModel:
    def __init__(
        self,
        stations: Dict[str, Station],
        flasks: Dict[str, FlaskLocation],
    ) -> None:
        self._stations = stations
        self._flasks = flasks

    def get_station(self, name: str) -> Station:
        try:
            return self._stations[name]
        except KeyError as exc:
            raise KeyError(f"Unknown station '{name}'") from exc

    def get_flask_location(self, flask_id: str) -> FlaskLocation:
        try:
            return self._flasks[flask_id]
        except KeyError as exc:
            raise KeyError(f"Unknown flask '{flask_id}'") from exc

    def update_flask_location(self, flask_id: str, station_name: str) -> None:
        if station_name not in self._stations:
            raise KeyError(f"Unknown station '{station_name}'")
        self._flasks[flask_id] = FlaskLocation(flask_id=flask_id, station_name=station_name)

    @classmethod
    def from_config(cls, config: Dict) -> "WorldModel":
        stations_cfg = config.get("stations", [])
        flasks_cfg = config.get("flasks", [])

        stations: Dict[str, Station] = {}
        for s in stations_cfg:
            pose_cfg = s["pose"]
            station = Station(
                name=s["name"],
                frame=s.get("frame", "world"),
                pose=Pose(
                    x=pose_cfg["x"],
                    y=pose_cfg["y"],
                    z=pose_cfg["z"],
                    qx=pose_cfg["qx"],
                    qy=pose_cfg["qy"],
                    qz=pose_cfg["qz"],
                    qw=pose_cfg["qw"],
                ),
                approach_offset_z=s.get("approach_offset_z", 0.05),
            )
            stations[station.name] = station

        flasks: Dict[str, FlaskLocation] = {}
        for f in flasks_cfg:
            flask_loc = FlaskLocation(flask_id=f["id"], station_name=f["station"])
            if flask_loc.station_name not in stations:
                raise ValueError(
                    f"Flask '{flask_loc.flask_id}' references unknown station '{flask_loc.station_name}'"
                )
            flasks[flask_loc.flask_id] = flask_loc

        return cls(stations=stations, flasks=flasks)

