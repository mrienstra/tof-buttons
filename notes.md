# Dog Talk Board — Project Notes

## Overview

Touchless pet communication board for a dog. Sensors detect nose proximity ("hover") and contact ("boop") to trigger audio feedback. No physical buttons — uses Time-of-Flight distance sensors behind an enclosure.

**Interaction model:**
- **Hover** (nose within ~60–75mm): plays a localized preview sound
- **Boop** (nose at contact distance, reading drops below near-surface threshold, e.g. <10–15mm): plays the primary audio command

---

## MVP Bill of Materials

| Item | Notes |
|---|---|
| Raspberry Pi Zero 2W | Pre-soldered headers |
| Pi power supply | |
| 32GB microSD | |
| VL6180X ToF sensor × 3 | Adafruit #3316, comes with headers (need soldering) |
| MAX98357A I2S Amplifier | Adafruit #3006 |
| Speaker, 3" 4Ω 3W | Adafruit #1314 |
| 0.1µF ceramic cap × 3 | VCC decoupling, one per sensor |
| 100–470µF electrolytic cap × 1 | Across 5V/GND near MAX98357A — optional but recommended for supply stability |

**Deferred to future versions:** RGB LEDs, TCA9548A I2C multiplexer, hex overlay enclosure.

---

## Sensor Notes (VL6180X)

- Design range: 0–100mm (spec guarantees up to 100mm; longer readings possible in practice but not relied on). The ceiling is a feature — dogs walking past at >100mm generate no reading, eliminating false triggers without software filtering.
- All three sensors default to I2C address `0x29`. They must be assigned unique addresses on every boot via sequential XSHUT enable (see startup sequence below).
- Recommended center-to-center pitch: **65–70mm** — conservative starting point based on FoV geometry; can be reduced if empirical tests show acceptable crosstalk.
- Place one 0.1µF ceramic cap close to each sensor's VCC pin.

**Initial thresholds (to be calibrated empirically):**
- Hover: 40–70mm
- Boop: <10–15mm
- Apply a small exponential moving average (EMA) or rolling median (3–5 samples) before threshold decisions — don't trigger on single raw samples. **Clear the buffer on any non-OK status** — if the dog walks away and the sensor returns errors, those readings must not pollute the filter state when the dog returns.

**Range status / error handling:** VL6180X exposes status/error codes alongside distance readings. Log both. Treat any non-OK status as "no valid reading" — don't trigger hover or boop from it.

**Data model** — each sensor reading should carry:
- `sensor_id` (e.g. `"A"`, `"B"`, `"C"`, or I2C address)
- `distance_mm` (int/float, `None` if invalid)
- `status` (raw VL6180X status code)
- `timestamp` (monotonic time)

---

## GPIO Assignments

| Signal | GPIO | Notes |
|---|---|---|
| I2C SDA | GPIO 2 | Shared by all 3 VL6180X |
| I2C SCL | GPIO 3 | Shared by all 3 VL6180X |
| XSHUT A | GPIO 4 | One per sensor |
| XSHUT B | GPIO 17 | |
| XSHUT C | GPIO 27 | |
| I2S BCLK | GPIO 18 | MAX98357A |
| I2S LRCLK | GPIO 19 | MAX98357A |
| I2S DIN | GPIO 21 | MAX98357A |

**Future note (when LEDs are added):** rpi_ws281x defaults to GPIO 18 (PWM), conflicting with I2S. Use GPIO 10 (SPI MOSI) for NeoPixel data instead — avoids the conflict and is more timing-stable on the Zero 2W.

---

## Wiring Topology

- **Daisy-chain the sensors** for I2C + power. Run 4 wires (VCC, GND, SDA, SCL) from Pi → sensor 1 → sensor 2 → sensor 3. XSHUT lines run individually back to the Pi (3 wires, unavoidable).
- **Dupont ribbon cable** for the 4-wire I2C bus — peel a 4-wide strip, it stays flat and tidy.
- **I2C speed:** use default 100 kHz. No need to increase for this use case. Assume breakout boards provide pull-ups; revisit if adding more devices to the bus later.
- **MAX98357A GAIN pin:** floating = 15dB (fine for now). SD pin can be left unconnected for always-on, or tied to a GPIO for software mute.

---

## OS & Software

**OS:** Raspberry Pi OS Lite (64-bit). No desktop, SSH only. 64-bit matters — the Zero 2W's chip supports it and some audio stack components behave better on 64-bit userland.

**Required raspi-config steps before anything works:**
- Enable I2C (`/dev/i2c-1` — standard bus on Pi OS, use this explicitly rather than letting libraries probe)
- Enable I2S

**MAX98357A audio config (`/boot/firmware/config.txt`):** raspi-config enables I2S at the kernel level but the amp also needs its device tree overlay. Ensure the following are present:
```
dtparam=i2s=on
dtoverlay=max98357a
```
`dtoverlay=max98357a` uses BCLK=18, LRCLK=19, DIN=21 by default — matching the GPIO table above. If pins ever change, the overlay parameters must change too.
And comment out the default onboard audio line if present:
```
# dtparam=audio=on
```
Without `dtoverlay=max98357a`, pygame won't see a valid output device.

**Libraries:**

| Library | Purpose |
|---|---|
| `adafruit-circuitpython-vl6180x` via Blinka | Sensor abstraction — cleanest path |
| `board` + `digitalio` (Blinka) | XSHUT pin control — use these instead of `RPi.GPIO` |
| `pygame` | Audio playback (WAV/MP3), low enough latency for this use case, simpler than raw ALSA. Auto-detect the ALSA device created by `max98357a` or expose a config option for the output device name — don't hardcode. |

**Do not mix `RPi.GPIO` or `smbus2` with Blinka.** Blinka uses `libgpiod` for pin management; mixing in `RPi.GPIO` causes resource lock conflicts ("Pin already in use"). The Adafruit VL6180X library has a built-in address-change method, so raw SMBus commands aren't needed either. Keep everything inside the Adafruit/Blinka ecosystem.

---

## XSHUT Startup Sequence

All sensors boot at `0x29`. On every startup:
1. Pull all XSHUT pins LOW (disable all sensors)
2. Enable sensor A (XSHUT A HIGH), **wait at least 10ms** (`time.sleep(0.01)`) for the chip to boot, then assign a new address (e.g. `0x30`)
3. Enable sensor B (XSHUT B HIGH), wait 10ms, assign new address (e.g. `0x31`)
4. Enable sensor C (XSHUT C HIGH), wait 10ms, assign new address (e.g. `0x32`)

This is the foundation everything else depends on — worth getting solid and reusable first.

---

## Build Order

1. **XSHUT init script** — address assignment, confirm all 3 sensors readable
2. **Sensor streaming + local visualization** — validates hardware, gives empirical hover/boop threshold data. Target: read each sensor at ~20–30 Hz; a global loop of 50–60 Hz sampling all 3 sensors per iteration is fine.
3. **Audio pipeline in isolation** — get a WAV file playing through I2S cleanly, independent of sensor code
4. **State machine skeleton** — hover state → boop state → cooldown, with `print()` stubs for audio triggers
5. **Integration** — wire sensor → state machine → audio
6. **Polish** — logging, interrupt/queue logic, audio interrupt behavior

---

## Architecture Note: Sync vs Async

For 3 sensors and simple triggers, a polling loop with `time.sleep()` works fine. If clean audio interrupt behavior is wanted (new boop interrupts currently-playing audio), add `asyncio` or a simple threading model for the audio player early rather than retrofitting. `pygame.mixer` handles this reasonably with channels.

---

## Reference Links

- [VL6180X breakout (wiring + library)](https://www.adafruit.com/product/3316)
- [Adafruit VL6180X guide](https://learn.adafruit.com/adafruit-vl6180x-time-of-flight-micro-lidar-distance-sensor-breakout)
- [MAX98357A Pi wiring + ALSA config](https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp/raspberry-pi-usage)
- [Blinka install on Raspberry Pi](https://learn.adafruit.com/circuitpython-on-raspberrypi-linux/installing-circuitpython-on-raspberry-pi)
