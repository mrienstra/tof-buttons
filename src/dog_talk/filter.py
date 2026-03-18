from __future__ import annotations

from collections import deque
from typing import Optional

from dog_talk.models import SensorReading


class SensorFilter:
    """Smooths sensor distance readings with EMA or rolling median."""

    def __init__(
        self,
        filter_type: str = "ema",
        window: int = 5,
        ema_alpha: float = 0.3,
    ) -> None:
        self._type = filter_type
        self._window = window
        self._alpha = ema_alpha
        self._buffer: deque[float] = deque(maxlen=window)
        self._ema_value: Optional[float] = None

    def update(self, reading: SensorReading) -> Optional[float]:
        """Feed a reading. Returns smoothed distance, or None if invalid."""
        if not reading.is_valid:
            self.reset()
            return None

        distance = reading.distance_mm
        assert distance is not None  # guaranteed by is_valid
        if self._type == "median":
            return self._update_median(distance)
        return self._update_ema(distance)

    def reset(self) -> None:
        """Clear all filter state. Called on non-OK sensor status."""
        self._buffer.clear()
        self._ema_value = None

    def _update_ema(self, distance: float) -> float:
        if self._ema_value is None:
            self._ema_value = distance
        else:
            self._ema_value = (
                self._alpha * distance + (1 - self._alpha) * self._ema_value
            )
        return self._ema_value

    def _update_median(self, distance: float) -> float:
        self._buffer.append(distance)
        sorted_buf = sorted(self._buffer)
        mid = len(sorted_buf) // 2
        if len(sorted_buf) % 2 == 0:
            return (sorted_buf[mid - 1] + sorted_buf[mid]) / 2
        return sorted_buf[mid]
