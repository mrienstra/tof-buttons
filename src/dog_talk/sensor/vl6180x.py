"""Real VL6180X hardware backend — stub until hardware arrives.

Requires: adafruit-circuitpython-vl6180x, adafruit-blinka
Only runs on Raspberry Pi with I2C enabled.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dog_talk.config import AppConfig
    from dog_talk.models import SensorReading


class VL6180XBackend:
    def __init__(self, config: AppConfig) -> None:
        raise NotImplementedError(
            "VL6180X hardware backend not yet implemented — waiting for hardware. "
            "Use sensor_backend = 'simulator' in config."
        )

    def initialize(self) -> None: ...
    def read_all(self) -> list[SensorReading]: ...
    def close(self) -> None: ...
