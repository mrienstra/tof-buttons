import threading
import time

from dog_talk.app import App
from dog_talk.config import AppConfig


class TestAppIntegration:
    def test_runs_and_stops_cleanly(self):
        """App with simulator + no audio runs for a bit and stops without error."""
        config = AppConfig(
            sensor_backend="simulator",
            audio_enabled=False,
            poll_hz=100.0,  # fast for testing
            simulator_scenario="demo",
        )
        app = App(config)

        # Run in a thread, stop after a short time
        t = threading.Thread(target=app.run)
        t.start()
        time.sleep(0.3)
        app.stop()
        t.join(timeout=2.0)
        assert not t.is_alive()
