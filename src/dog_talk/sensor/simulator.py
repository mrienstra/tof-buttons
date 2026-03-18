from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Optional

from dog_talk.config import AppConfig
from dog_talk.models import SensorReading


@dataclass
class ScenarioPhase:
    """One phase in a sensor scenario timeline."""

    duration_seconds: float
    distance_range: tuple[float, float]  # (min_mm, max_mm)
    error_probability: float = 0.0  # chance of non-OK status per read
    noise_std: float = 3.0  # gaussian noise in mm


# Pre-built scenario phase sequences
SCENARIOS: dict[str, list[ScenarioPhase]] = {
    "demo": [
        ScenarioPhase(3.0, (120.0, 200.0)),  # idle — dog not near
        ScenarioPhase(1.5, (70.0, 120.0), noise_std=5.0),  # approach
        ScenarioPhase(3.0, (45.0, 65.0), noise_std=4.0),  # hover zone
        ScenarioPhase(0.3, (5.0, 12.0), noise_std=2.0),  # boop!
        ScenarioPhase(1.0, (15.0, 50.0), noise_std=5.0),  # pull back
        ScenarioPhase(2.0, (100.0, 250.0), error_probability=0.3),  # walk away
    ],
    "idle": [
        ScenarioPhase(10.0, (150.0, 300.0), error_probability=0.1),
    ],
    "hover_only": [
        ScenarioPhase(2.0, (120.0, 200.0)),
        ScenarioPhase(1.0, (70.0, 100.0), noise_std=5.0),
        ScenarioPhase(5.0, (45.0, 65.0), noise_std=4.0),
        ScenarioPhase(2.0, (100.0, 200.0)),
    ],
    "rapid_boop": [
        ScenarioPhase(1.0, (120.0, 200.0)),
        ScenarioPhase(0.5, (45.0, 65.0)),
        ScenarioPhase(0.2, (3.0, 10.0), noise_std=1.0),
        ScenarioPhase(0.8, (100.0, 200.0)),
    ],
    "error_burst": [
        ScenarioPhase(2.0, (50.0, 60.0)),
        ScenarioPhase(2.0, (50.0, 60.0), error_probability=1.0),
        ScenarioPhase(2.0, (50.0, 60.0)),
    ],
}


class SensorScenario:
    """Walks through scenario phases, generating distance readings."""

    def __init__(self, phases: list[ScenarioPhase]) -> None:
        self._phases = phases
        self._phase_idx = 0
        self._phase_start: Optional[float] = None

    def sample(self, now: float) -> tuple[Optional[float], int]:
        """Return (distance_mm or None, status_code) for the current moment."""
        if self._phase_start is None:
            self._phase_start = now

        phase = self._phases[self._phase_idx]
        elapsed = now - self._phase_start

        # Advance to next phase if duration exceeded
        if elapsed >= phase.duration_seconds:
            self._phase_idx = (self._phase_idx + 1) % len(self._phases)
            self._phase_start = now
            phase = self._phases[self._phase_idx]

        # Simulate error
        if phase.error_probability > 0 and random.random() < phase.error_probability:
            return None, 1  # status 1 = range error

        # Generate distance within range + noise
        lo, hi = phase.distance_range
        base = random.uniform(lo, hi)
        noisy = base + random.gauss(0, phase.noise_std)
        distance = max(0.0, noisy)
        return distance, 0


class SimulatorBackend:
    """Generates fake sensor readings for development without hardware."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._scenarios: dict[str, SensorScenario] = {}

    def initialize(self) -> None:
        scenario_name = self._config.simulator_scenario
        phases = SCENARIOS.get(scenario_name, SCENARIOS["demo"])

        # Stagger sensors so they don't all trigger at the same time.
        # Sensor A starts at phase 0, B starts offset by ~1/3, C by ~2/3.
        total_duration = sum(p.duration_seconds for p in phases)
        offsets = {"A": 0.0, "B": total_duration / 3, "C": 2 * total_duration / 3}

        for sensor_id in ("A", "B", "C"):
            scenario = SensorScenario(phases)
            # Pre-advance the scenario clock by the offset
            scenario._phase_start = time.monotonic() - offsets[sensor_id]
            self._scenarios[sensor_id] = scenario

    def read_all(self) -> list[SensorReading]:
        now = time.monotonic()
        readings = []
        for sensor_id in ("A", "B", "C"):
            distance, status = self._scenarios[sensor_id].sample(now)
            readings.append(
                SensorReading(
                    sensor_id=sensor_id,
                    distance_mm=distance if status == 0 else None,
                    status=status,
                    timestamp=now,
                )
            )
        return readings

    def close(self) -> None:
        pass
