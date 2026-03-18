import time

from dog_talk.models import ButtonConfig, ButtonState, SensorReading


class TestSensorReading:
    def test_valid_reading(self):
        r = SensorReading("A", 50.0, 0, time.monotonic())
        assert r.is_valid
        assert r.distance_mm == 50.0

    def test_invalid_status(self):
        r = SensorReading("A", 50.0, 1, time.monotonic())
        assert not r.is_valid

    def test_none_distance(self):
        r = SensorReading("A", None, 0, time.monotonic())
        assert not r.is_valid

    def test_frozen(self):
        r = SensorReading("A", 50.0, 0, time.monotonic())
        try:
            r.distance_mm = 99.0  # type: ignore
            assert False, "Should not be mutable"
        except AttributeError:
            pass


class TestButtonState:
    def test_values(self):
        assert ButtonState.IDLE.value == "idle"
        assert ButtonState.HOVER.value == "hover"
        assert ButtonState.BOOP.value == "boop"
        assert ButtonState.COOLDOWN.value == "cooldown"


class TestButtonConfig:
    def test_defaults(self):
        cfg = ButtonConfig(sensor_id="A", hover_sound="h.wav", boop_sound="b.wav")
        assert cfg.hover_min_mm == 40.0
        assert cfg.hover_max_mm == 70.0
        assert cfg.boop_threshold_mm == 15.0
        assert cfg.cooldown_seconds == 1.5
