import time

from dog_talk.filter import SensorFilter
from dog_talk.models import SensorReading


def _reading(distance, status=0):
    return SensorReading("A", distance, status, time.monotonic())


class TestEMAFilter:
    def test_first_value_is_passthrough(self):
        f = SensorFilter(filter_type="ema", ema_alpha=0.3)
        result = f.update(_reading(50.0))
        assert result == 50.0

    def test_converges_toward_stable_value(self):
        f = SensorFilter(filter_type="ema", ema_alpha=0.3)
        for _ in range(20):
            result = f.update(_reading(60.0))
        assert abs(result - 60.0) < 0.01

    def test_smooths_noisy_signal(self):
        f = SensorFilter(filter_type="ema", ema_alpha=0.3)
        results = []
        for d in [50, 55, 48, 52, 51, 49, 53, 50]:
            results.append(f.update(_reading(float(d))))
        # Output variance should be lower than input variance
        input_range = 55 - 48
        output_range = max(results) - min(results)
        assert output_range < input_range

    def test_reset_on_invalid(self):
        f = SensorFilter(filter_type="ema", ema_alpha=0.3)
        f.update(_reading(50.0))
        f.update(_reading(50.0))
        result = f.update(_reading(None, status=1))
        assert result is None
        # Next valid reading should start fresh (no memory of 50.0)
        result = f.update(_reading(100.0))
        assert result == 100.0


class TestMedianFilter:
    def test_single_value(self):
        f = SensorFilter(filter_type="median", window=3)
        result = f.update(_reading(50.0))
        assert result == 50.0

    def test_odd_window(self):
        f = SensorFilter(filter_type="median", window=3)
        f.update(_reading(10.0))
        f.update(_reading(50.0))
        result = f.update(_reading(30.0))
        assert result == 30.0  # median of [10, 50, 30]

    def test_even_window(self):
        f = SensorFilter(filter_type="median", window=4)
        for d in [10.0, 20.0, 30.0, 40.0]:
            result = f.update(_reading(d))
        assert result == 25.0  # median of [10, 20, 30, 40] = (20+30)/2

    def test_rejects_outlier(self):
        f = SensorFilter(filter_type="median", window=5)
        for d in [50.0, 51.0, 200.0, 49.0, 52.0]:
            result = f.update(_reading(d))
        # Median of [50, 51, 200, 49, 52] = 51 — outlier rejected
        assert result == 51.0

    def test_reset_clears_buffer(self):
        f = SensorFilter(filter_type="median", window=3)
        f.update(_reading(50.0))
        f.update(_reading(50.0))
        f.update(_reading(None, status=1))
        result = f.update(_reading(100.0))
        assert result == 100.0  # fresh start, not influenced by old 50s
