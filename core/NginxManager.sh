#!/usr/bin/env bash

set -euo pipefail

get_nginx_include_glob() {
  local nginx_conf="/etc/nginx/nginx.conf"

  if [[ -d /etc/nginx/sites-enabled ]]; then
    echo "/etc/nginx/sites-enabled/*"
    return 0
  fi
  if [[ -f "$nginx_conf" ]] && grep -qE '/etc/nginx/http\.d/\*\.conf' "$nginx_conf"; then
    echo "/etc/nginx/http.d/*.conf"
    return 0
  fi
  if [[ -f "$nginx_conf" ]] && grep -qE '/etc/nginx/conf\.d/\*\.conf' "$nginx_conf"; then
    echo "/etc/nginx/conf.d/*.conf"
    return 0
  fi
  if [[ -d /etc/nginx/http.d ]]; then
    echo "/etc/nginx/http.d/*.conf"
    return 0
  fi
  echo "/etc/nginx/conf.d/*.conf"
}

get_nginx_config_path() {
  local name="$1"
  local include_glob=""

  if [[ -d /etc/nginx/sites-available ]]; then
    echo "/etc/nginx/sites-available/$name"
    return 0
  fi

  include_glob="$(get_nginx_include_glob)"
  echo "${include_glob/\*/$name.conf}"
}

ensure_nginx_include_exists() {
  local nginx_conf="/etc/nginx/nginx.conf"
  local include_glob=""
  local include_line=""

  if [[ ! -f "$nginx_conf" ]]; then
    return 0
  fi

  include_glob="$(get_nginx_include_glob)"
  include_line="    include ${include_glob};"

  if grep -Fq "$include_glob" "$nginx_conf"; then
    return 0
  fi

  sudo_cmd mkdir -p "$(dirname "$include_glob")"
  sudo_cmd cp "$nginx_conf" "${nginx_conf}.bak-laravel-dev"
  sudo_cmd awk -v include_line="$include_line" '
    BEGIN { inserted = 0; in_http = 0; depth = 0 }
    {
      line = $0
      if (line ~ /^[[:space:]]*http[[:space:]]*\{[[:space:]]*$/) {
        in_http = 1
        depth = 1
        print line
        next
      }

      if (in_http) {
        opens = gsub(/\{/, "{", line)
        closes = gsub(/\}/, "}", line)
        if (!inserted && depth == 1 && closes > 0 && opens == 0) {
          print include_line
          inserted = 1
        }
        print line
        depth += opens - closes
        if (depth <= 0) {
          in_http = 0
        }
        next
      }

      print line
    }
    END {
      if (!inserted) {
        exit 1
      }
    }
  ' "$nginx_conf" | sudo_cmd tee "$nginx_conf.tmp" >/dev/null
  sudo_cmd mv "$nginx_conf.tmp" "$nginx_conf"
}

remove_nginx_site() {
  local name="$1"
  local config_path
  config_path="$(get_nginx_config_path "$name")"

  sudo_cmd rm -f "$config_path" 2>/dev/null || true
  sudo_cmd rm -f "/etc/nginx/sites-enabled/$name" "/etc/nginx/sites-enabled/$name.conf" 2>/dev/null || true
  sudo_cmd rm -f "/etc/nginx/http.d/${name}.conf" 2>/dev/null || true
  sudo_cmd rm -f "/etc/nginx/conf.d/${name}.conf" 2>/dev/null || true
}

detect_project_php_version() {
  local name="$1"
  local config
  local parsed=""
  config="$(get_nginx_config_path "$name")"

  if [[ ! -f "$config" && -f "/etc/nginx/sites-available/$name" ]]; then
    config="/etc/nginx/sites-available/$name"
  fi
  if [[ ! -f "$config" && -f "/etc/nginx/sites-available/$name.conf" ]]; then
    config="/etc/nginx/sites-available/$name.conf"
  fi

  if [[ -f "$config" ]]; then
    parsed="$(grep -Eo 'php[0-9]+\.[0-9]+-fpm\.sock' "$config" | head -n1 | sed -E 's/php([0-9]+\.[0-9]+)-fpm\.sock/\1/' || true)"
  fi

  if [[ -n "$parsed" ]]; then
    echo "$parsed"
    return 0
  fi

  if command -v php >/dev/null 2>&1; then
    php -r 'echo PHP_MAJOR_VERSION.".".PHP_MINOR_VERSION;'
    return 0
  fi

  default_php_version
}

ensure_domain_mapping() {
  local name="$1"
  local domain="${name}.test"

  if ! grep -qE "^127\\.0\\.0\\.1[[:space:]]+${domain}$" /etc/hosts; then
    echo "127.0.0.1 ${domain}" | sudo_cmd tee -a /etc/hosts >/dev/null
  fi
  if ! grep -qE "^::1[[:space:]]+${domain}$" /etc/hosts; then
    echo "::1 ${domain}" | sudo_cmd tee -a /etc/hosts >/dev/null
  fi

  # Refresh resolver cache when available.
  if command -v resolvectl >/dev/null 2>&1; then
    sudo_cmd resolvectl flush-caches >/dev/null 2>&1 || true
  elif command -v systemd-resolve >/dev/null 2>&1; then
    sudo_cmd systemd-resolve --flush-caches >/dev/null 2>&1 || true
  fi

  # Hard check to prevent "DNS_PROBE_POSSIBLE" after a "successful" create.
  if ! getent hosts "$domain" | awk '{print $1}' | grep -Eq "^(127\\.0\\.0\\.1|::1)$"; then
    echo "Error: domain mapping failed for $domain. Verify /etc/hosts and NSS config."
    exit 1
  fi
}

create_nginx() {
  local name="$1"
  local php_version="$2"
  local socket
  local config
  local project_root

  socket="$(get_php_socket "$php_version")"
  config="$(get_nginx_config_path "$name")"
  project_root="$SITES_DIR/$name/public"

  ensure_nginx_include_exists
  sudo_cmd mkdir -p "$(dirname "$config")"

  if [[ ! -S "$socket" ]]; then
    local fallback_socket
    fallback_socket="$(
      ls -1 /run/php/php*-fpm.sock /run/php-fpm/php*-fpm.sock /run/php-fpm/www.sock /run/php-fpm/php-fpm.sock 2>/dev/null \
      | head -n1 || true
    )"
    if [[ -n "$fallback_socket" ]]; then
      echo "Warning: requested socket '$socket' not found, using '$fallback_socket'"
      socket="$fallback_socket"
    fi
  fi

  if [[ ! -f "$BASE_DIR/config/nginx-template.conf" ]]; then
    echo "Error: nginx template not found"
    exit 1
  fi

  sudo_cmd cp "$BASE_DIR/config/nginx-template.conf" "$config"

  # Replace longer placeholders first to avoid partial replacement bugs
  # like PROJECT_ROOT -> test2_ROOT when PROJECT is replaced first.
  sudo_cmd sed -i "s#PROJECT_ROOT#$project_root#g" "$config"
  sudo_cmd sed -i "s#PHP_SOCKET#$socket#g" "$config"
  sudo_cmd sed -i "s/PROJECT/$name/g" "$config"
  # Backward compatibility with old template placeholder.
  sudo_cmd sed -i "s#HOME_PATH#$HOME#g" "$config"

  if sudo_cmd grep -qE 'PROJECT_ROOT|PROJECT|PHP_SOCKET|HOME_PATH' "$config"; then
    echo "Error: unresolved placeholders detected in nginx config: $config"
    exit 1
  fi

  if [[ ! -f "$project_root/index.php" ]]; then
    echo "Error: project public index not found at $project_root/index.php"
    exit 1
  fi

  if [[ -d /etc/nginx/sites-enabled ]]; then
    sudo_cmd ln -sfn "$config" "/etc/nginx/sites-enabled/$name"
  fi

  ensure_domain_mapping "$name"

  sudo_cmd nginx -t
  sudo_cmd systemctl restart nginx || sudo_cmd service nginx restart
}
