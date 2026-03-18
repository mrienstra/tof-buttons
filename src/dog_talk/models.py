from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Optional


@dataclass(frozen=True, slots=True)
class SensorReading:
    """A single reading from one distance sensor."""

    sensor_id: str  # "A", "B", "C"
    distance_mm: Optional[float]  # None if status != 0
    status: int  # 0 = OK, others are VL6180X error codes
    timestamp: float  # time.monotonic()

    @property
    def is_valid(self) -> bool:
        return self.status == 0 and self.distance_mm is not None


class ButtonState(Enum):
    IDLE = "idle"
    HOVER = "hover"
    BOOP = "boop"
    COOLDOWN = "cooldown"


@dataclass
class ButtonConfig:
    """Configuration for a single sensor/button."""

    sensor_id: str
    hover_sound: str  # path to hover .wav
    boop_sound: str  # path to boop .wav
    hover_min_mm: float = 40.0
    hover_max_mm: float = 70.0
    boop_threshold_mm: float = 15.0
    cooldown_seconds: float = 1.5
