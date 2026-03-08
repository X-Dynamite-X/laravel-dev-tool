#!/usr/bin/env bash

set -euo pipefail

update_env_key() {
  local env_file="$1"
  local key="$2"
  local value="$3"

  # Remove all duplicates, then append a single canonical value.
  sed -i "/^${key}=.*/d" "$env_file"
  echo "${key}=${value}" >>"$env_file"
}

configure_project_env() {
  local dir="$1"
  local name="$2"
  local env_file="$dir/.env"

  if [[ ! -f "$env_file" ]]; then
    return 0
  fi

  update_env_key "$env_file" "DB_CONNECTION" "mysql"
  update_env_key "$env_file" "DB_HOST" "$DB_HOST"
  update_env_key "$env_file" "DB_PORT" "3306"
  update_env_key "$env_file" "DB_DATABASE" "$name"
  update_env_key "$env_file" "DB_USERNAME" "$DB_USER"
  update_env_key "$env_file" "DB_PASSWORD" "${DB_PASSWORD:-}"
  update_env_key "$env_file" "SESSION_DRIVER" "file"
  update_env_key "$env_file" "CACHE_STORE" "file"
}

fix_project_permissions() {
  local dir="$1"
  mkdir -p \
    "$dir/storage/framework/cache" \
    "$dir/storage/framework/sessions" \
    "$dir/storage/framework/views" \
    "$dir/storage/logs" \
    "$dir/bootstrap/cache"

  find "$dir/storage" "$dir/bootstrap/cache" -type d -exec chmod u+rwx {} \; || true
  find "$dir/storage" "$dir/bootstrap/cache" -type d -exec chmod g+rwxs {} \; || true

  # Prefer ACL for php-fpm user when available, no sudo required for owner.
  if command -v setfacl >/dev/null 2>&1 && id -u www-data >/dev/null 2>&1; then
    setfacl -R -m u:www-data:rwx "$dir/storage" "$dir/bootstrap/cache" 2>/dev/null || true
    setfacl -dR -m u:www-data:rwx "$dir/storage" "$dir/bootstrap/cache" 2>/dev/null || true
  else
    # Local-dev fallback to avoid "File not found." and tempnam warnings.
    find "$dir/storage" "$dir/bootstrap/cache" -type d -exec chmod a+rwx {} \; || true
  fi

  # Clear generated runtime files that may be owned by another user.
  rm -f "$dir/storage/framework/views/"*.php 2>/dev/null || true
  rm -f "$dir/storage/framework/cache/data/"* 2>/dev/null || true
  rm -f "$dir/storage/logs/"*.log 2>/dev/null || true
}

create_project() {
  local name="$1"
  local php_version="$2"
  local dir="$SITES_DIR/$name"

  if [[ -d "$dir" ]]; then
    echo "Error: Project directory already exists: $dir"
    exit 1
  fi

  mkdir -p "$SITES_DIR"

  if ! command -v "php$php_version" >/dev/null 2>&1; then
    echo "Error: php$php_version not found in PATH"
    exit 1
  fi

  if ! command -v composer >/dev/null 2>&1; then
    echo "Error: composer not found in PATH"
    exit 1
  fi

  "php$php_version" "$(command -v composer)" create-project laravel/laravel "$dir"
  fix_project_permissions "$dir"
}

delete_project() {
  local name="$1"
  local dir="$SITES_DIR/$name"

  rm -rf "$dir"

  if [[ -L "/etc/nginx/sites-enabled/$name" ]]; then
    sudo rm -f "/etc/nginx/sites-enabled/$name"
  fi

  if [[ -f "/etc/nginx/sites-available/$name" ]]; then
    sudo rm -f "/etc/nginx/sites-available/$name"
  fi

  if [[ -f /etc/hosts ]]; then
    sudo sed -i "/^127\\.0\\.0\\.1[[:space:]]\\+$name\\.test$/d" /etc/hosts || true
  fi

  mysql -h "$DB_HOST" -u "$DB_USER" -e "DROP DATABASE IF EXISTS \`$name\`;" || true

  sudo systemctl restart nginx || true

  echo "Deleted project: $name"
}

repair_project() {
  local name="$1"
  local dir="$SITES_DIR/$name"

  if [[ ! -d "$dir" ]]; then
    echo "Error: project not found: $dir"
    exit 1
  fi

  configure_project_env "$dir" "$name"
  fix_project_permissions "$dir"
  echo "Repaired runtime permissions for: $name"
}
