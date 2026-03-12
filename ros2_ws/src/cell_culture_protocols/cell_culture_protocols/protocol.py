from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any


class StepType(str, Enum):
    TRANSFER_FLASK = "TransferFlask"
    OPEN_CAP = "OpenCap"
    CLOSE_CAP = "CloseCap"
    WAIT = "Wait"


@dataclass
class Step:
    type: StepType
    params: Dict[str, Any]


@dataclass
class Protocol:
    name: str
    steps: List[Step]

