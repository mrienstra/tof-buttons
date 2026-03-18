from __future__ import annotations

import logging
from typing import Optional

import pygame.mixer

from dog_talk.models import ButtonConfig

logger = logging.getLogger(__name__)


class AudioPlayer:
    """Manages audio playback via pygame.mixer."""

    def __init__(self, enabled: bool = True) -> None:
        self._enabled = enabled
        self._hover_sounds: dict = {}
        self._boop_sounds: dict = {}
        self._hover_channel: Optional[pygame.mixer.Channel] = None
        self._boop_channel: Optional[pygame.mixer.Channel] = None

    def initialize(self, buttons: list[ButtonConfig]) -> None:
        if not self._enabled:
            return

        pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=1024)
        pygame.mixer.set_num_channels(2)
        self._hover_channel = pygame.mixer.Channel(0)
        self._boop_channel = pygame.mixer.Channel(1)

        for btn in buttons:
            try:
                self._hover_sounds[btn.sensor_id] = pygame.mixer.Sound(btn.hover_sound)
            except Exception as e:
                logger.warning("Could not load hover sound %s: %s", btn.hover_sound, e)
            try:
                self._boop_sounds[btn.sensor_id] = pygame.mixer.Sound(btn.boop_sound)
            except Exception as e:
                logger.warning("Could not load boop sound %s: %s", btn.boop_sound, e)

    def play_hover(self, sensor_id: str) -> None:
        if not self._enabled or self._hover_channel is None:
            return
        sound = self._hover_sounds.get(sensor_id)
        if sound and not self._hover_channel.get_busy():
            self._hover_channel.play(sound, loops=-1)

    def stop_hover(self) -> None:
        if self._enabled and self._hover_channel is not None:
            self._hover_channel.stop()

    def play_boop(self, sensor_id: str) -> None:
        if not self._enabled or self._boop_channel is None:
            return
        # Boop interrupts hover
        if self._hover_channel is not None:
            self._hover_channel.stop()
        sound = self._boop_sounds.get(sensor_id)
        if sound:
            self._boop_channel.play(sound)

    def close(self) -> None:
        if not self._enabled:
            return
        try:
            pygame.mixer.quit()
        except Exception:
            pass
