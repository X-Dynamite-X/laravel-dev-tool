#!/usr/bin/env bash

set -euo pipefail

load_config() {
  SITES_DIR="$HOME/Sites"
  DB_HOST="127.0.0.1"
  DB_USER="root"
  DB_PASSWORD=""
  WEB_PORT="4040"

  local config_file="$BASE_DIR/config/config.env"
  if [[ -f "$config_file" ]]; then
    # shellcheck source=/dev/null
    source "$config_file"
  fi
}
