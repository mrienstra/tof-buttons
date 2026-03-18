from __future__ import annotations

from typing import Protocol

from dog_talk.models import SensorReading


class SensorBackend(Protocol):
    """Interface for reading distance sensors."""

    def initialize(self) -> None:
        """Set up sensors (address assignment, etc.). Called once at startup."""
        ...

    def read_all(self) -> list[SensorReading]:
        """Read all sensors once. Returns one SensorReading per sensor."""
        ...

    def close(self) -> None:
        """Release hardware resources."""
        ...
