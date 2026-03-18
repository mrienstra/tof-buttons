import time

from dog_talk.models import ButtonConfig, ButtonState
from dog_talk.state_machine import ButtonStateMachine, Event


def _cfg(**kwargs):
    defaults = dict(
        sensor_id="A",
        hover_sound="h.wav",
        boop_sound="b.wav",
        hover_min_mm=40.0,
        hover_max_mm=70.0,
        boop_threshold_mm=15.0,
        cooldown_seconds=1.0,
    )
    defaults.update(kwargs)
    return ButtonConfig(**defaults)


class TestIdleTransitions:
    def test_stays_idle_when_far(self):
        sm = ButtonStateMachine(_cfg())
        event = sm.update(100.0, time.monotonic())
        assert event is None
        assert sm.state == ButtonState.IDLE

    def test_enters_hover(self):
        sm = ButtonStateMachine(_cfg())
        event = sm.update(55.0, time.monotonic())
        assert event == Event.ENTER_HOVER
        assert sm.state == ButtonState.HOVER

    def test_direct_boop_from_idle(self):
        sm = ButtonStateMachine(_cfg())
        event = sm.update(5.0, time.monotonic())
        assert event == Event.ENTER_BOOP
        assert sm.state == ButtonState.COOLDOWN


class TestHoverTransitions:
    def test_exits_hover_when_far(self):
        sm = ButtonStateMachine(_cfg())
        sm.update(55.0, time.monotonic())  # enter hover
        event = sm.update(100.0, time.monotonic())
        assert event == Event.EXIT_HOVER
        assert sm.state == ButtonState.IDLE

    def test_hover_to_boop(self):
        sm = ButtonStateMachine(_cfg())
        sm.update(55.0, time.monotonic())  # enter hover
        event = sm.update(5.0, time.monotonic())
        assert event == Event.ENTER_BOOP
        assert sm.state == ButtonState.COOLDOWN

    def test_stays_in_hover(self):
        sm = ButtonStateMachine(_cfg())
        sm.update(55.0, time.monotonic())  # enter hover
        event = sm.update(50.0, time.monotonic())
        assert event is None
        assert sm.state == ButtonState.HOVER


class TestCooldown:
    def test_ignores_readings_during_cooldown(self):
        sm = ButtonStateMachine(_cfg(cooldown_seconds=0.5))
        sm.update(5.0, time.monotonic())  # boop -> cooldown
        now = time.monotonic()
        event = sm.update(55.0, now)  # hover-distance during cooldown
        assert event is None
        assert sm.state == ButtonState.COOLDOWN

    def test_exits_cooldown_after_timeout(self):
        sm = ButtonStateMachine(_cfg(cooldown_seconds=0.0))
        now = time.monotonic()
        sm.update(5.0, now)  # boop -> cooldown
        event = sm.update(100.0, now + 0.01)  # after cooldown
        assert sm.state == ButtonState.IDLE


class TestInvalidReadings:
    def test_none_forces_idle_from_hover(self):
        sm = ButtonStateMachine(_cfg())
        sm.update(55.0, time.monotonic())  # enter hover
        event = sm.update(None, time.monotonic())
        assert event == Event.EXIT_HOVER
        assert sm.state == ButtonState.IDLE

    def test_none_stays_idle(self):
        sm = ButtonStateMachine(_cfg())
        event = sm.update(None, time.monotonic())
        assert event is None
        assert sm.state == ButtonState.IDLE
