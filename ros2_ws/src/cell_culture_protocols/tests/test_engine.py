from __future__ import annotations

from cell_culture_protocols.engine import ProtocolEngine, RobotAdapter
from cell_culture_protocols.protocol import Protocol, Step, StepType
from cell_culture_protocols.world_model import WorldModel


class RecordingAdapter(RobotAdapter):
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple, dict]] = []

    def transfer_flask(self, flask_id: str, from_station: str, to_station: str) -> None:
        self.calls.append(("transfer_flask", (flask_id, from_station, to_station), {}))

    def open_cap(self, flask_id: str, station: str) -> None:
        self.calls.append(("open_cap", (flask_id, station), {}))

    def close_cap(self, flask_id: str, station: str) -> None:
        self.calls.append(("close_cap", (flask_id, station), {}))

    def wait(self, seconds: float) -> None:
        self.calls.append(("wait", (seconds,), {}))


def make_world() -> WorldModel:
    config = {
        "stations": [
            {
                "name": "Incubator_Slot_A",
                "frame": "world",
                "pose": {"x": 0, "y": 0, "z": 0, "qx": 0, "qy": 0, "qz": 0, "qw": 1},
            },
            {
                "name": "Microscope_Stage",
                "frame": "world",
                "pose": {"x": 1, "y": 0, "z": 0, "qx": 0, "qy": 0, "qz": 0, "qw": 1},
            },
        ],
        "flasks": [
            {"id": "flask_1", "station": "Incubator_Slot_A"},
        ],
    }
    return WorldModel.from_config(config)


def test_engine_runs_protocol_and_updates_world() -> None:
    world = make_world()
    adapter = RecordingAdapter()
    engine = ProtocolEngine(world=world, adapter=adapter)

    protocol = Protocol(
        name="demo",
        steps=[
            Step(
                type=StepType.TRANSFER_FLASK,
                params={"flask_id": "flask_1", "from": "Incubator_Slot_A", "to": "Microscope_Stage"},
            ),
            Step(
                type=StepType.WAIT,
                params={"seconds": 1.0},
            ),
        ],
    )

    engine.run(protocol)

    assert ("transfer_flask", ("flask_1", "Incubator_Slot_A", "Microscope_Stage"), {}) in adapter.calls
    assert any(call[0] == "wait" for call in adapter.calls)

    loc = world.get_flask_location("flask_1")
    assert loc.station_name == "Microscope_Stage"

