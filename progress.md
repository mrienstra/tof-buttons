# Dog Talk Board — Progress Log

## 2026-03-18: Project scaffolding complete

### What's done

Full Python project scaffolded with a sensor simulator, allowing development and testing on Mac while waiting for hardware.

**34 tests passing**, app runs end-to-end with simulated sensors.

### Project structure

| File | Purpose |
|---|---|
| `src/dog_talk/models.py` | `SensorReading`, `ButtonState`, `ButtonConfig` dataclasses |
| `src/dog_talk/config.py` | `AppConfig` with TOML loader, sensible defaults for all thresholds |
| `src/dog_talk/sensor/base.py` | `SensorBackend` Protocol — interface contract for sensor drivers |
| `src/dog_talk/sensor/simulator.py` | Scenario-driven fake readings (demo, idle, hover_only, rapid_boop, error_burst) |
| `src/dog_talk/sensor/vl6180x.py` | Stub — raises `NotImplementedError` until hardware arrives |
| `src/dog_talk/filter.py` | EMA and rolling-median filter, resets on bad sensor status |
| `src/dog_talk/state_machine.py` | Per-sensor state machine: idle → hover → boop → cooldown |
| `src/dog_talk/audio.py` | pygame.mixer wrapper — hover channel (looping) + boop channel (interrupts hover) |
| `src/dog_talk/app.py` | Main polling loop: sensor → filter → state machine → audio dispatch |
| `src/dog_talk/cli.py` | `dog-talk` CLI entry point with `--config`, `--verbose`, `--no-audio` flags |
| `sounds/` | 6 placeholder WAV tones (generated sine waves, different pitch per button) |
| `config.toml` | Default config file |
| `scripts/generate_tones.py` | Stdlib-only script to regenerate placeholder WAVs |

### How to run

```bash
source .venv/bin/activate
dog-talk -v              # simulator + audio through Mac speakers
dog-talk -v --no-audio   # simulator, log output only
pytest                   # 34 tests
```

### What's next (when hardware arrives)

1. Implement `src/dog_talk/sensor/vl6180x.py` (XSHUT init sequence + sensor reads via Blinka)
2. Set `sensor_backend = "vl6180x"` in `config.toml`
3. Calibrate hover/boop thresholds empirically
4. Replace placeholder sounds with real audio
