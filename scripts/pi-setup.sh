#!/usr/bin/env bash
# pi-setup.sh — First-boot setup for Dog Talk Board on Raspberry Pi Zero 2W
#
# Run once after flashing Raspberry Pi OS Lite (64-bit) and SSHing in:
#   curl -sSL <raw-url> | bash
#   — or —
#   git clone <repo> && cd dog-talk-hover-buttons && bash scripts/pi-setup.sh
#
# What this does:
#   1. Enables I2C and I2S via raspi-config (non-interactive)
#   2. Configures /boot/firmware/config.txt for the MAX98357A I2S amp
#   3. Installs system packages (python3, pip, venv, libgpiod)
#   4. Installs Adafruit Blinka + CircuitPython libraries
#   5. Creates a venv and installs the project with hardware extras
#
# After running, REBOOT for config.txt changes to take effect.

set -euo pipefail

CONFIG_TXT="/boot/firmware/config.txt"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# --- Colors for output ---
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

info()  { echo -e "${GREEN}[+]${NC} $*"; }
warn()  { echo -e "${YELLOW}[!]${NC} $*"; }

# --- Sanity checks ---
if [[ "$(uname -m)" != "aarch64" ]]; then
    warn "This script is intended for Raspberry Pi (aarch64). Current arch: $(uname -m)"
    warn "Continuing anyway, but some steps may fail."
fi

if [[ $EUID -ne 0 ]]; then
    echo "This script needs sudo for raspi-config and apt. Re-running with sudo..."
    exec sudo bash "$0" "$@"
fi

# --- 1. Enable I2C and I2S via raspi-config ---
info "Enabling I2C..."
raspi-config nonint do_i2c 0  # 0 = enable

info "Enabling SPI (needed by Blinka)..."
raspi-config nonint do_spi 0

# I2S is enabled via config.txt dtparam below (raspi-config doesn't have
# a dedicated nonint command for I2S)

# --- 2. Configure /boot/firmware/config.txt ---
info "Configuring ${CONFIG_TXT} for I2S + MAX98357A..."

# Ensure dtparam=i2s=on is present
if ! grep -q "^dtparam=i2s=on" "$CONFIG_TXT"; then
    echo "dtparam=i2s=on" >> "$CONFIG_TXT"
    info "  Added dtparam=i2s=on"
else
    info "  dtparam=i2s=on already present"
fi

# Ensure dtoverlay=max98357a is present
if ! grep -q "^dtoverlay=max98357a" "$CONFIG_TXT"; then
    echo "dtoverlay=max98357a" >> "$CONFIG_TXT"
    info "  Added dtoverlay=max98357a"
else
    info "  dtoverlay=max98357a already present"
fi

# Comment out onboard audio if enabled
if grep -q "^dtparam=audio=on" "$CONFIG_TXT"; then
    sed -i 's/^dtparam=audio=on/# dtparam=audio=on/' "$CONFIG_TXT"
    info "  Commented out dtparam=audio=on"
else
    info "  dtparam=audio=on already commented or absent"
fi

# --- 3. Install system packages ---
info "Updating apt and installing system packages..."
apt-get update -qq
apt-get install -y -qq \
    python3-pip \
    python3-venv \
    python3-dev \
    libgpiod2 \
    i2c-tools \
    git

# --- 4. Install Blinka ---
info "Installing Adafruit Blinka..."
pip3 install --break-system-packages adafruit-blinka 2>/dev/null || \
    pip3 install adafruit-blinka

# --- 5. Set up project venv and install ---
info "Setting up project at ${PROJECT_DIR}..."
cd "$PROJECT_DIR"

python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -e ".[hardware]"

info "Generating placeholder sounds..."
python scripts/generate_tones.py

# --- 6. Verify ---
info "Verifying I2C bus..."
if ls /dev/i2c-* 2>/dev/null; then
    info "  I2C device(s) found"
else
    warn "  No I2C devices yet — will appear after reboot"
fi

echo ""
info "=========================================="
info " Setup complete!"
info "=========================================="
echo ""
warn "REBOOT NOW for config.txt changes to take effect:"
echo "  sudo reboot"
echo ""
echo "After reboot, verify:"
echo "  i2cdetect -y 1          # should show the I2C bus"
echo "  aplay -l                 # should show the MAX98357A"
echo "  cd ${PROJECT_DIR}"
echo "  source .venv/bin/activate"
echo "  dog-talk -v              # run with real sensors"
