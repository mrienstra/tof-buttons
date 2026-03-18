from __future__ import annotations

import logging
import time

from dog_talk.audio import AudioPlayer
from dog_talk.config import AppConfig
from dog_talk.filter import SensorFilter
from dog_talk.sensor import create_backend
from dog_talk.state_machine import ButtonStateMachine, Event

logger = logging.getLogger(__name__)


class App:
    """Main application: sensor -> filter -> state machine -> audio."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._backend = create_backend(config)
        self._filters: dict[str, SensorFilter] = {}
        self._machines: dict[str, ButtonStateMachine] = {}
        self._audio = AudioPlayer(enabled=config.audio_enabled)
        self._running = False

        for btn in config.buttons:
            self._filters[btn.sensor_id] = SensorFilter(
                filter_type=config.filter_type,
                window=config.filter_window,
                ema_alpha=config.ema_alpha,
            )
            self._machines[btn.sensor_id] = ButtonStateMachine(btn)

    def run(self) -> None:
        """Main polling loop. Blocks until KeyboardInterrupt or stop()."""
        self._backend.initialize()
        self._audio.initialize(self._config.buttons)
        self._running = True
        interval = 1.0 / self._config.poll_hz

        logger.info(
            "Running with %s backend at %.0f Hz",
            self._config.sensor_backend,
            self._config.poll_hz,
        )

        try:
            while self._running:
                loop_start = time.monotonic()
                readings = self._backend.read_all()

                for reading in readings:
                    sid = reading.sensor_id
                    filtered = self._filters[sid].update(reading)
                    event = self._machines[sid].update(filtered, reading.timestamp)

                    if event == Event.ENTER_HOVER:
                        logger.info(
                            "Sensor %s: HOVER (%.1fmm)", sid, filtered
                        )
                        self._audio.play_hover(sid)
                    elif event == Event.EXIT_HOVER:
                        logger.info("Sensor %s: idle", sid)
                        self._audio.stop_hover()
                    elif event == Event.ENTER_BOOP:
                        logger.info(
                            "Sensor %s: BOOP! (%.1fmm)", sid, filtered
                        )
                        self._audio.play_boop(sid)

                elapsed = time.monotonic() - loop_start
                sleep_time = interval - elapsed
                if sleep_time > 0:
                    time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            self._running = False
            self._audio.close()
            self._backend.close()

    def stop(self) -> None:
        self._running = False
