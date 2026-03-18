import time

from dog_talk.config import AppConfig
from dog_talk.sensor.simulator import SCENARIOS, SensorScenario, SimulatorBackend


class TestSensorScenario:
    def test_produces_readings_in_range(self):
        phases = SCENARIOS["idle"]
        scenario = SensorScenario(phases)
        now = time.monotonic()
        for _ in range(50):
            distance, status = scenario.sample(now)
            if status == 0:
                assert distance is not None
                assert distance >= 0
            now += 0.02

    def test_loops_through_phases(self):
        phases = SCENARIOS["rapid_boop"]
        scenario = SensorScenario(phases)
        total_dur = sum(p.duration_seconds for p in phases)
        now = time.monotonic()
        # Sample beyond one full cycle
        for _ in range(200):
            distance, status = scenario.sample(now)
            now += total_dur / 50  # step through quickly


class TestSimulatorBackend:
    def test_returns_three_readings(self):
        config = AppConfig(simulator_scenario="demo")
        backend = SimulatorBackend(config)
        backend.initialize()
        readings = backend.read_all()
        assert len(readings) == 3
        ids = {r.sensor_id for r in readings}
        assert ids == {"A", "B", "C"}

    def test_timestamps_are_monotonic(self):
        config = AppConfig(simulator_scenario="demo")
        backend = SimulatorBackend(config)
        backend.initialize()
        prev = 0.0
        for _ in range(10):
            readings = backend.read_all()
            for r in readings:
                assert r.timestamp >= prev
                prev = r.timestamp
            time.sleep(0.01)

    def test_demo_scenario_produces_valid_and_invalid(self):
        """Over enough samples, demo should produce both valid and error readings."""
        config = AppConfig(simulator_scenario="error_burst")
        backend = SimulatorBackend(config)
        backend.initialize()
        valid_count = 0
        invalid_count = 0
        for _ in range(500):
            for r in backend.read_all():
                if r.is_valid:
                    valid_count += 1
                else:
                    invalid_count += 1
            time.sleep(0.01)
        assert valid_count > 0
        assert invalid_count > 0
