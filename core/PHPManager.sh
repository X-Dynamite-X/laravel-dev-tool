#!/usr/bin/env bash

set -euo pipefail

get_php_socket() {
  local version="$1"
  local candidates=(
    "/run/php/php${version}-fpm.sock"
    "/run/php-fpm/php${version}-fpm.sock"
    "/run/php-fpm/www.sock"
    "/run/php-fpm/php-fpm.sock"
  )
  local sock=""

  for sock in "${candidates[@]}"; do
    if [[ -S "$sock" ]]; then
      echo "$sock"
      return 0
    fi
  done

  echo "/run/php/php${version}-fpm.sock"
}
