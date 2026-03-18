from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dog_talk.config import AppConfig
    from dog_talk.sensor.base import SensorBackend


def create_backend(config: AppConfig) -> SensorBackend:
    """Factory: returns the sensor backend specified in config."""
    if config.sensor_backend == "simulator":
        from dog_talk.sensor.simulator import SimulatorBackend

        return SimulatorBackend(config)
    elif config.sensor_backend == "vl6180x":
        from dog_talk.sensor.vl6180x import VL6180XBackend

        return VL6180XBackend(config)
    else:
        raise ValueError(f"Unknown sensor backend: {config.sensor_backend!r}")
