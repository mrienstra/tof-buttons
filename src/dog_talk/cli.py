from __future__ import annotations

import argparse
import logging
from pathlib import Path

from dog_talk.app import App
from dog_talk.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Dog Talk Hover Buttons")
    parser.add_argument(
        "-c", "--config", type=Path, default=None, help="Path to config.toml"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable debug logging"
    )
    parser.add_argument(
        "--no-audio", action="store_true", help="Disable audio playback"
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)-20s %(levelname)-7s %(message)s",
    )

    config = load_config(args.config)
    if args.no_audio:
        config.audio_enabled = False

    app = App(config)
    app.run()


if __name__ == "__main__":
    main()
