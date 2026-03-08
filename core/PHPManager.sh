#!/usr/bin/env bash

set -euo pipefail

get_php_socket() {
  local version="$1"
  echo "/run/php/php${version}-fpm.sock"
}
