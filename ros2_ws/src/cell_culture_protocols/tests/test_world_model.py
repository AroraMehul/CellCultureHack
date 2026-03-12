from __future__ import annotations

from cell_culture_protocols.world_model import WorldModel


def test_world_model_from_config_and_update() -> None:
    config = {
        "stations": [
            {
                "name": "A",
                "frame": "world",
                "pose": {"x": 0, "y": 0, "z": 0, "qx": 0, "qy": 0, "qz": 0, "qw": 1},
            },
            {
                "name": "B",
                "frame": "world",
                "pose": {"x": 1, "y": 0, "z": 0, "qx": 0, "qy": 0, "qz": 0, "qw": 1},
            },
        ],
        "flasks": [
            {"id": "flask_1", "station": "A"},
        ],
    }
    world = WorldModel.from_config(config)

    loc = world.get_flask_location("flask_1")
    assert loc.station_name == "A"

    world.update_flask_location("flask_1", "B")
    loc2 = world.get_flask_location("flask_1")
    assert loc2.station_name == "B"

