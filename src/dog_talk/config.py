from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dog_talk.models import ButtonConfig

# Default sound directory relative to project root
_DEFAULT_SOUNDS = Path(__file__).resolve().parent.parent.parent / "sounds"


@dataclass
class AppConfig:
    poll_hz: float = 50.0
    filter_type: str = "ema"  # "ema" or "median"
    filter_window: int = 5
    ema_alpha: float = 0.3
    cooldown_seconds: float = 1.5
    hover_min_mm: float = 40.0
    hover_max_mm: float = 70.0
    boop_threshold_mm: float = 15.0
    sensor_backend: str = "simulator"  # "simulator" or "vl6180x"
    audio_enabled: bool = True
    buttons: list[ButtonConfig] = field(default_factory=list)

    # Simulator-specific
    simulator_scenario: str = "demo"

    # Hardware-specific (ignored in simulator mode)
    i2c_bus: int = 1
    sensor_addresses: dict[str, int] = field(
        default_factory=lambda: {"A": 0x30, "B": 0x31, "C": 0x32}
    )
    xshut_pins: dict[str, int] = field(
        default_factory=lambda: {"A": 4, "B": 17, "C": 27}
    )

    def __post_init__(self) -> None:
        if not self.buttons:
            self.buttons = _default_buttons()


def _default_buttons() -> list[ButtonConfig]:
    """Three buttons with default sounds and thresholds."""
    return [
        ButtonConfig(
            sensor_id=sid,
            hover_sound=str(_DEFAULT_SOUNDS / f"{sid.lower()}_hover.wav"),
            boop_sound=str(_DEFAULT_SOUNDS / f"{sid.lower()}_boop.wav"),
        )
        for sid in ("A", "B", "C")
    ]


def load_config(path: Optional[Path] = None) -> AppConfig:
    """Load config from a TOML file, falling back to defaults."""
    if path is None:
        return AppConfig()

    with open(path, "rb") as f:
        raw = tomllib.load(f)

    buttons_raw = raw.pop("buttons", None)
    config = AppConfig(**{k: v for k, v in raw.items() if hasattr(AppConfig, k)})

    if buttons_raw:
        config.buttons = [ButtonConfig(**b) for b in buttons_raw]

    return config
