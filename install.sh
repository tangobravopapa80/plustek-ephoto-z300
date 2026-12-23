#!/usr/bin/env bash
# Installs the Plustek ePhoto Z300 driver (udev rule + SANE backend).
# Usage: sudo bash install.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[ "$(id -u)" = 0 ] || { echo "Please run with sudo: sudo bash install.sh"; exit 1; }
USER_NAME="${SUDO_USER:-root}"

echo "== Build dependencies"
apt-get install -y libusb-1.0-0-dev libsane-dev pkg-config

echo "== udev rule (device access without root)"
install -m644 tools/60-plustek-ephoto.rules /etc/udev/rules.d/
udevadm control --reload-rules
udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=07b3

echo "== Building the SANE backend (as $USER_NAME) and installing it"
sudo -u "$USER_NAME" make -C sane clean
sudo -u "$USER_NAME" make -C sane
make -C sane install

echo "== Done. Test as a normal user:"
echo "   scanimage -L"
echo "   scanimage -d ephoto:ephoto:z300 --resolution 300 --format=png -o scan.png"
