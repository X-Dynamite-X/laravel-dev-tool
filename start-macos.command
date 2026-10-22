#!/bin/bash
# Laravel Dev for macOS: double-click to open. Installs its Python packages once.
# Needs Python 3.10+ (python.org installer or `brew install python`).
cd "$(dirname "$0")" || exit 1
PY="$(command -v python3)"
if [ -z "$PY" ]; then
  osascript -e 'display alert "Laravel Dev needs Python 3" message "Install it from python.org or with: brew install python"'
  exit 1
fi
if ! "$PY" -c "import webview, pymysql" 2>/dev/null; then
  echo "Installing Laravel Dev's Python packages..."
  "$PY" -m pip install --user -r requirements.txt || exit 1
fi
exec "$PY" ui/app.py "$@"
