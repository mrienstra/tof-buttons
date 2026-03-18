#!/usr/bin/env python3
"""Generate placeholder .wav files for development.

Each button gets two tones:
  - hover: quiet, higher-pitched, short
  - boop: louder, lower-pitched, longer

Different buttons get different frequencies so you can tell them apart.
Uses only stdlib (wave + struct) — no dependencies.
"""

import math
import struct
import wave
from pathlib import Path

SOUNDS_DIR = Path(__file__).resolve().parent.parent / "sounds"
SAMPLE_RATE = 44100

# (frequency_hz, duration_seconds, amplitude 0.0-1.0)
TONES: dict[str, tuple[float, float, float]] = {
    "a_hover": (880, 0.4, 0.25),
    "a_boop": (440, 0.8, 0.7),
    "b_hover": (988, 0.4, 0.25),
    "b_boop": (494, 0.8, 0.7),
    "c_hover": (1047, 0.4, 0.25),
    "c_boop": (523, 0.8, 0.7),
}


def generate_wav(path: Path, freq: float, duration: float, amplitude: float) -> None:
    n_samples = int(SAMPLE_RATE * duration)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit
        wf.setframerate(SAMPLE_RATE)
        for i in range(n_samples):
            t = i / SAMPLE_RATE
            # Apply a short fade-in/out to avoid clicks
            envelope = 1.0
            fade_samples = int(SAMPLE_RATE * 0.01)  # 10ms fade
            if i < fade_samples:
                envelope = i / fade_samples
            elif i > n_samples - fade_samples:
                envelope = (n_samples - i) / fade_samples
            sample = amplitude * envelope * math.sin(2 * math.pi * freq * t)
            wf.writeframes(struct.pack("<h", int(sample * 32767)))


def main() -> None:
    SOUNDS_DIR.mkdir(exist_ok=True)
    for name, (freq, dur, amp) in TONES.items():
        path = SOUNDS_DIR / f"{name}.wav"
        generate_wav(path, freq, dur, amp)
        print(f"  {path.name}: {freq}Hz, {dur}s, amplitude={amp}")
    print(f"\nGenerated {len(TONES)} files in {SOUNDS_DIR}/")


if __name__ == "__main__":
    main()
