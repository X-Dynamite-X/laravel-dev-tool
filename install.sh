#!/usr/bin/env bash

set -euo pipefail

INSTALL_DIR=/opt/laravel-dev
DESKTOP_FILE=/usr/share/applications/laravel-dev.desktop

echo "Installing Laravel Dev"

sudo mkdir -p "$INSTALL_DIR"
sudo cp -r bin config core public ui "$INSTALL_DIR/"

if [[ -f uninstall.sh ]]; then
  sudo cp uninstall.sh "$INSTALL_DIR/uninstall.sh"
fi

if [[ -f assets/laravel-dev.desktop ]]; then
  sudo cp assets/laravel-dev.desktop "$DESKTOP_FILE"
fi

sudo ln -sf "$INSTALL_DIR/bin/laravel-dev" /usr/local/bin/laravel-dev
sudo chmod +x /usr/local/bin/laravel-dev
sudo chmod +x "$INSTALL_DIR/bin/laravel-dev"
sudo chmod +x "$INSTALL_DIR/ui/linux-app.py"

echo "Installation complete"
echo "Use command: laravel-dev app"
echo "Or launch 'Laravel Dev' from app menu"
