from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any, Dict

import yaml

from .engine import ProtocolEngine, RobotAdapter
from .protocol import Protocol, Step, StepType
from .world_model import WorldModel

LOG = logging.getLogger(__name__)


class NoOpAdapter(RobotAdapter):
    """Adapter that logs actions instead of talking to a real robot.

    Useful for testing protocol logic without ROS 2 or simulation.
    """

    def transfer_flask(self, flask_id: str, from_station: str, to_station: str) -> None:
        LOG.info("NO-OP: transfer flask '%s' from '%s' to '%s'", flask_id, from_station, to_station)

    def open_cap(self, flask_id: str, station: str) -> None:
        LOG.info("NO-OP: open cap for flask '%s' at '%s'", flask_id, station)

    def close_cap(self, flask_id: str, station: str) -> None:
        LOG.info("NO-OP: close cap for flask '%s' at '%s'", flask_id, station)

    def wait(self, seconds: float) -> None:
        LOG.info("NO-OP: wait for %.1f seconds", seconds)


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_protocol(config: Dict[str, Any]) -> Protocol:
    name = config.get("name", "unnamed")
    steps_cfg = config.get("steps", [])
    steps: list[Step] = []
    for s in steps_cfg:
        step_type = StepType(s["type"])
        params = {k: v for k, v in s.items() if k != "type"}
        steps.append(Step(type=step_type, params=params))
    return Protocol(name=name, steps=steps)


def main() -> None:
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser(description="Run a cell culture protocol.")
    parser.add_argument("--world", type=Path, required=True, help="Path to world configuration YAML.")
    parser.add_argument("--protocol", type=Path, required=True, help="Path to protocol YAML.")
    parser.add_argument(
        "--adapter",
        choices=("noop", "sim"),
        default="noop",
        help="Adapter: 'noop' logs only; 'sim' drives MoveIt 2 (requires move_group running).",
    )
    parser.add_argument(
        "--move-action",
        default="/move_action",
        help="MoveGroup action name (default: /move_action).",
    )
    parser.add_argument(
        "--planning-group",
        default="ur_manipulator",
        help="MoveIt planning group name (default: ur_manipulator).",
    )
    args = parser.parse_args()

    world_cfg = load_yaml(args.world)
    protocol_cfg = load_yaml(args.protocol)

    world = WorldModel.from_config(world_cfg)
    protocol = parse_protocol(protocol_cfg)

    if args.adapter == "sim":
        import rclpy
        from .moveit_adapter import MoveIt2Adapter

        rclpy.init()
        node = rclpy.create_node("cell_culture_protocol")
        try:
            adapter = MoveIt2Adapter(
                node,
                world,
                move_action_name=args.move_action,
                planning_group=args.planning_group,
            )
            engine = ProtocolEngine(world=world, adapter=adapter)
            engine.run(protocol)
        finally:
            node.destroy_node()
            rclpy.shutdown()
    else:
        adapter = NoOpAdapter()
        engine = ProtocolEngine(world=world, adapter=adapter)
        engine.run(protocol)


if __name__ == "__main__":
    main()
