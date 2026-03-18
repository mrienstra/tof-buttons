from __future__ import annotations

from enum import Enum, auto
from typing import Optional

from dog_talk.models import ButtonConfig, ButtonState


class Event(Enum):
    """Events emitted by the state machine on transitions."""

    ENTER_HOVER = auto()
    EXIT_HOVER = auto()
    ENTER_BOOP = auto()


class ButtonStateMachine:
    """Per-sensor state machine: idle -> hover -> boop -> cooldown -> idle."""

    def __init__(self, config: ButtonConfig) -> None:
        self._config = config
        self._state = ButtonState.IDLE
        self._cooldown_start: Optional[float] = None

    @property
    def state(self) -> ButtonState:
        return self._state

    def update(
        self, filtered_distance: Optional[float], now: float
    ) -> Optional[Event]:
        """Process one filtered reading. Returns an Event if a transition occurred."""

        # COOLDOWN: ignore everything until timeout
        if self._state == ButtonState.COOLDOWN:
            assert self._cooldown_start is not None
            if now - self._cooldown_start >= self._config.cooldown_seconds:
                self._state = ButtonState.IDLE
                self._cooldown_start = None
            return None

        # No valid reading: force idle
        if filtered_distance is None:
            if self._state == ButtonState.HOVER:
                self._state = ButtonState.IDLE
                return Event.EXIT_HOVER
            self._state = ButtonState.IDLE
            return None

        c = self._config

        # Check for boop (highest priority — from IDLE or HOVER)
        if filtered_distance < c.boop_threshold_mm:
            event = Event.ENTER_BOOP
            self._state = ButtonState.COOLDOWN
            self._cooldown_start = now
            return event

        # Check for hover zone
        in_hover_zone = c.hover_min_mm <= filtered_distance <= c.hover_max_mm

        if self._state == ButtonState.IDLE:
            if in_hover_zone:
                self._state = ButtonState.HOVER
                return Event.ENTER_HOVER
            return None

        if self._state == ButtonState.HOVER:
            if not in_hover_zone:
                self._state = ButtonState.IDLE
                return Event.EXIT_HOVER
            return None

        return None
