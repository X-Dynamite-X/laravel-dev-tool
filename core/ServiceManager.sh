#!/usr/bin/env bash

# core/ServiceManager.sh - Installation and lifecycle management of services:
# Nginx, MySQL/MariaDB, PostgreSQL, Redis, Mailpit, Meilisearch, MinIO, Supervisor, Cron, PHP-FPM.

normalize_service_unit() {
  local unit="$1"
  case "$unit" in
    postgres|pgsql)
      echo "postgresql"
      ;;
    redis)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files redis-server.service 2>/dev/null | grep -q "redis-server\.service"; then
        echo "redis-server"
      elif [[ -f /etc/init.d/redis-server || -f /etc/systemd/system/redis-server.service || -f /lib/systemd/system/redis-server.service ]]; then
        echo "redis-server"
      else
        echo "redis"
      fi
      ;;
    redis-server)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files redis.service 2>/dev/null | grep -q "redis\.service" && ! systemctl list-unit-files redis-server.service 2>/dev/null | grep -q "redis-server\.service"; then
        echo "redis"
      elif [[ -f /etc/init.d/redis && ! -f /etc/init.d/redis-server ]]; then
        echo "redis"
      else
        echo "redis-server"
      fi
      ;;
    mysql)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files mariadb.service 2>/dev/null | grep -q "mariadb\.service" && ! systemctl list-unit-files mysql.service 2>/dev/null | grep -q "mysql\.service"; then
        echo "mariadb"
      elif [[ -f /etc/init.d/mariadb && ! -f /etc/init.d/mysql ]]; then
        echo "mariadb"
      else
        echo "mysql"
      fi
      ;;
    mariadb)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files mysql.service 2>/dev/null | grep -q "mysql\.service" && ! systemctl list-unit-files mariadb.service 2>/dev/null | grep -q "mariadb\.service"; then
        echo "mysql"
      elif [[ -f /etc/init.d/mysql && ! -f /etc/init.d/mariadb ]]; then
        echo "mysql"
      else
        echo "mariadb"
      fi
      ;;
    supervisor)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files supervisord.service 2>/dev/null | grep -q "supervisord\.service" && ! systemctl list-unit-files supervisor.service 2>/dev/null | grep -q "supervisor\.service"; then
        echo "supervisord"
      elif [[ -f /etc/init.d/supervisord && ! -f /etc/init.d/supervisor ]]; then
        echo "supervisord"
      else
        echo "supervisor"
      fi
      ;;
    supervisord)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files supervisor.service 2>/dev/null | grep -q "supervisor\.service" && ! systemctl list-unit-files supervisord.service 2>/dev/null | grep -q "supervisord\.service"; then
        echo "supervisor"
      elif [[ -f /etc/init.d/supervisor && ! -f /etc/init.d/supervisord ]]; then
        echo "supervisor"
      else
        echo "supervisord"
      fi
      ;;
    cron|cronie|crond)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files cronie.service 2>/dev/null | grep -q "cronie\.service"; then
        echo "cronie"
      elif command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files crond.service 2>/dev/null | grep -q "crond\.service"; then
        echo "crond"
      elif [[ -f /etc/init.d/cron ]]; then
        echo "cron"
      elif [[ -f /etc/init.d/crond ]]; then
        echo "crond"
      else
        echo "$unit"
      fi
      ;;
    mongodb|mongod)
      if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files mongod.service 2>/dev/null | grep -q "mongod\.service"; then
        echo "mongod"
      else
        echo "mongodb"
      fi
      ;;
    rustfs)
      echo "rustfs"
      ;;
    *)
      echo "$unit"
      ;;
  esac
}

is_service_installed() {
  local raw_unit="$1"
  local unit
  unit="$(normalize_service_unit "$raw_unit")"

  if command -v systemctl >/dev/null 2>&1; then
    if systemctl list-unit-files "$unit.service" 2>/dev/null | grep -q "$unit\.service"; then
      return 0
    fi
  fi
  if [[ -f "/etc/systemd/system/$unit.service" || -f "/lib/systemd/system/$unit.service" || -f "/usr/lib/systemd/system/$unit.service" ]]; then
    return 0
  fi
  if [[ -x "/etc/init.d/$unit" ]]; then
    return 0
  fi
  case "$raw_unit" in
    postgresql|postgres|pgsql)
      command -v psql >/dev/null 2>&1 || command -v postgres >/dev/null 2>&1 || [[ -d /etc/postgresql ]]
      ;;
    nginx)
      command -v nginx >/dev/null 2>&1
      ;;
    mysql|mariadb)
      command -v mysql >/dev/null 2>&1 || command -v mysqld >/dev/null 2>&1 || command -v mariadbd >/dev/null 2>&1
      ;;
    redis|redis-server)
      command -v redis-server >/dev/null 2>&1 || command -v redis-cli >/dev/null 2>&1
      ;;
    supervisor|supervisord)
      command -v supervisord >/dev/null 2>&1 || command -v supervisorctl >/dev/null 2>&1
      ;;
    cron|cronie|crond)
      command -v cron >/dev/null 2>&1 || command -v crond >/dev/null 2>&1 || command -v crontab >/dev/null 2>&1
      ;;
    mailpit)
      command -v mailpit >/dev/null 2>&1 || [[ -f /usr/local/bin/mailpit ]]
      ;;
    meilisearch)
      command -v meilisearch >/dev/null 2>&1 || [[ -f /usr/local/bin/meilisearch ]]
      ;;
    minio)
      command -v minio >/dev/null 2>&1 || [[ -f /usr/local/bin/minio ]]
      ;;
    php*-fpm)
      [[ -d "/etc/php" ]] || command -v "$unit" >/dev/null 2>&1
      ;;
    *)
      command -v "$unit" >/dev/null 2>&1
      ;;
  esac
}

is_service_active() {
  local raw_unit="$1"
  local unit
  unit="$(normalize_service_unit "$raw_unit")"

  # 1. Systemd active check
  if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
    if systemctl is-active --quiet "$unit" 2>/dev/null; then
      return 0
    fi
  fi

  # 2. SysV service status check
  if command -v service >/dev/null 2>&1; then
    local s_out
    s_out="$(service "$unit" status 2>&1 || true)"
    if echo "$s_out" | grep -qiE 'is running|is active|active \(running\)|\bonline\b'; then
      return 0
    fi
  fi

  # 3. Direct init.d status check
  if [[ -x "/etc/init.d/$unit" ]]; then
    local init_out
    init_out="$("/etc/init.d/$unit" status 2>&1 || true)"
    if echo "$init_out" | grep -qiE 'is running|is active|active \(running\)|\bonline\b'; then
      return 0
    fi
  fi

  # 4. Specific service checks
  case "$raw_unit" in
    postgresql|postgres|pgsql)
      if command -v pg_isready >/dev/null 2>&1 && pg_isready -q 2>/dev/null; then
        return 0
      fi
      if command -v pg_lsclusters >/dev/null 2>&1 && pg_lsclusters 2>/dev/null | grep -q 'online'; then
        return 0
      fi
      if pgrep -x postgres >/dev/null 2>&1 || pgrep -x postmaster >/dev/null 2>&1; then
        return 0
      fi
      ;;
    nginx)
      if pgrep -x nginx >/dev/null 2>&1; then
        return 0
      fi
      ;;
    mysql|mariadb)
      if pgrep -x mysqld >/dev/null 2>&1 || pgrep -x mariadbd >/dev/null 2>&1; then
        return 0
      fi
      ;;
    redis|redis-server)
      if pgrep -x redis-server >/dev/null 2>&1; then
        return 0
      fi
      ;;
    supervisor|supervisord)
      if pgrep -x supervisord >/dev/null 2>&1; then
        return 0
      fi
      ;;
    cron|cronie|crond)
      if pgrep -x cron >/dev/null 2>&1 || pgrep -x crond >/dev/null 2>&1; then
        return 0
      fi
      ;;
    mailpit)
      if pgrep -x mailpit >/dev/null 2>&1; then
        return 0
      fi
      ;;
    meilisearch)
      if pgrep -x meilisearch >/dev/null 2>&1; then
        return 0
      fi
      ;;
    minio)
      if pgrep -x minio >/dev/null 2>&1; then
        return 0
      fi
      ;;
    php*-fpm)
      if pgrep -f "$unit" >/dev/null 2>&1 || pgrep -x php-fpm >/dev/null 2>&1; then
        return 0
      fi
      ;;
    *)
      if pgrep -x "$unit" >/dev/null 2>&1; then
        return 0
      fi
      ;;
  esac

  return 1
}

ensure_service_prerequisites() {
  local raw_unit="$1"
  local unit
  unit="$(normalize_service_unit "$raw_unit")"

  case "$raw_unit" in
    postgresql|postgres|pgsql)
      if id postgres >/dev/null 2>&1; then
        sudo_cmd mkdir -p /var/run/postgresql /run/postgresql 2>/dev/null || true
        sudo_cmd chown postgres:postgres /var/run/postgresql /run/postgresql 2>/dev/null || true
        sudo_cmd chmod 2775 /var/run/postgresql /run/postgresql 2>/dev/null || true
      fi
      if command -v pg_lsclusters >/dev/null 2>&1 && command -v pg_createcluster >/dev/null 2>&1; then
        if [[ -z "$(pg_lsclusters --no-header 2>/dev/null)" ]]; then
          local pg_ver
          pg_ver="$(ls -1 /etc/postgresql 2>/dev/null | sort -V | tail -n1 || echo "")"
          if [[ -n "$pg_ver" ]]; then
            sudo_cmd pg_createcluster "$pg_ver" main 2>/dev/null || true
          fi
        fi
      fi
      ;;
    redis|redis-server)
      if id redis >/dev/null 2>&1; then
        sudo_cmd mkdir -p /var/run/redis /run/redis /var/lib/redis 2>/dev/null || true
        sudo_cmd chown redis:redis /var/run/redis /run/redis /var/lib/redis 2>/dev/null || true
      fi
      ;;
    meilisearch)
      sudo_cmd mkdir -p /var/lib/meilisearch/data 2>/dev/null || true
      ;;
    minio)
      sudo_cmd mkdir -p /var/lib/minio/data 2>/dev/null || true
      ;;
    nginx)
      sudo_cmd mkdir -p /var/log/nginx /var/log/nginx/laravel-dev 2>/dev/null || true
      ;;
  esac
}

control_service() {
  local action="$1"
  local raw_unit="$2"
  local unit
  unit="$(normalize_service_unit "$raw_unit")"

  if [[ ! "$action" =~ ^(start|stop|restart|reload|status)$ ]]; then
    echo "Error: invalid action '$action'. Must be start, stop, restart, reload, or status." >&2
    return 1
  fi

  if [[ "$action" == "status" ]]; then
    if is_service_active "$raw_unit"; then
      echo "$raw_unit: active"
      return 0
    else
      echo "$raw_unit: inactive"
      return 1
    fi
  fi

  require_system_access

  if [[ "$action" =~ ^(start|restart)$ ]]; then
    ensure_service_prerequisites "$raw_unit"
  fi

  # If unit is nginx and action is start/restart/reload, test config first
  if [[ "$unit" == "nginx" && "$action" =~ ^(start|restart|reload)$ ]]; then
    if command -v nginx >/dev/null 2>&1; then
      if ! sudo_cmd nginx -t >/dev/null 2>&1; then
        echo "Error: Nginx configuration test failed. Check syntax before $action." >&2
        return 1
      fi
    fi
  fi

  # Attempt 1: systemctl if systemd is active PID 1
  local systemd_ok=0
  if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
    local sys_state
    sys_state="$(systemctl is-system-running 2>/dev/null || true)"
    if [[ "$sys_state" =~ ^(running|degraded|starting)$ ]]; then
      systemd_ok=1
    fi
  fi

  if [[ "$systemd_ok" -eq 1 ]]; then
    if sudo_cmd systemctl "$action" "$unit" 2>/dev/null; then
      return 0
    fi
    if [[ "$raw_unit" != "$unit" ]]; then
      if sudo_cmd systemctl "$action" "$raw_unit" 2>/dev/null; then
        return 0
      fi
    fi
  fi

  # Attempt 2: SysV init via `service`
  if command -v service >/dev/null 2>&1; then
    if sudo_cmd service "$unit" "$action" 2>/dev/null; then
      return 0
    fi
    if [[ "$raw_unit" != "$unit" ]]; then
      if sudo_cmd service "$raw_unit" "$action" 2>/dev/null; then
        return 0
      fi
    fi
  fi

  # Attempt 3: direct /etc/init.d/ script
  if [[ -x "/etc/init.d/$unit" ]]; then
    if sudo_cmd "/etc/init.d/$unit" "$action" 2>/dev/null; then
      return 0
    fi
  fi
  if [[ "$raw_unit" != "$unit" && -x "/etc/init.d/$raw_unit" ]]; then
    if sudo_cmd "/etc/init.d/$raw_unit" "$action" 2>/dev/null; then
      return 0
    fi
  fi

  # Attempt 4: PostgreSQL specific fallback via pg_ctlcluster
  if [[ "$unit" == "postgresql" ]] && command -v pg_ctlcluster >/dev/null 2>&1; then
    local cluster_action="$action"
    [[ "$cluster_action" == "reload" ]] && cluster_action="restart"
    local any_started=0
    while read -r ver cluster port status rest; do
      [[ -z "$ver" || "$ver" == "Ver" ]] && continue
      if sudo_cmd pg_ctlcluster "$ver" "$cluster" "$cluster_action" 2>/dev/null; then
        any_started=1
      fi
    done < <(pg_lsclusters --no-header 2>/dev/null || true)
    if [[ "$any_started" -eq 1 ]]; then
      return 0
    fi
  fi

  # Attempt 5: Non-systemd standalone service fallback (mailpit, meilisearch, minio)
  case "$raw_unit" in
    mailpit)
      local bin_path
      bin_path="$(command -v mailpit || echo "/usr/local/bin/mailpit")"
      if [[ -x "$bin_path" ]]; then
        if [[ "$action" =~ ^(stop|restart)$ ]]; then
          sudo_cmd pkill -x mailpit 2>/dev/null || true
        fi
        if [[ "$action" =~ ^(start|restart)$ ]]; then
          sudo_cmd nohup "$bin_path" --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025 >/dev/null 2>&1 &
        fi
        return 0
      fi
      ;;
    meilisearch)
      local bin_path
      bin_path="$(command -v meilisearch || echo "/usr/local/bin/meilisearch")"
      if [[ -x "$bin_path" ]]; then
        if [[ "$action" =~ ^(stop|restart)$ ]]; then
          sudo_cmd pkill -x meilisearch 2>/dev/null || true
        fi
        if [[ "$action" =~ ^(start|restart)$ ]]; then
          sudo_cmd mkdir -p /var/lib/meilisearch/data
          sudo_cmd nohup "$bin_path" --db-path /var/lib/meilisearch/data --http-addr 127.0.0.1:7700 --env development --no-analytics >/dev/null 2>&1 &
        fi
        return 0
      fi
      ;;
    minio)
      local bin_path
      bin_path="$(command -v minio || echo "/usr/local/bin/minio")"
      if [[ -x "$bin_path" ]]; then
        if [[ "$action" =~ ^(stop|restart)$ ]]; then
          sudo_cmd pkill -x minio 2>/dev/null || true
        fi
        if [[ "$action" =~ ^(start|restart)$ ]]; then
          load_minio_credentials
          sudo_cmd mkdir -p /var/lib/minio/data
          MINIO_ROOT_USER="$MINIO_USER" MINIO_ROOT_PASSWORD="$MINIO_PASSWORD" sudo_cmd -E nohup "$bin_path" server /var/lib/minio/data --address 127.0.0.1:9000 --console-address 127.0.0.1:9001 >/dev/null 2>&1 &
        fi
        return 0
      fi
      ;;
  esac

  echo "Failed to $action service '$unit'." >&2
  return 1
}

service_install_mailpit() {
  require_system_access
  echo "Installing Mailpit..."
  if ! command -v mailpit >/dev/null 2>&1; then
    if curl -sL https://raw.githubusercontent.com/axllent/mailpit/develop/install.sh | bash; then
      echo "Mailpit binary installed successfully."
    else
      echo "Failed to install Mailpit via installer script."
      return 1
    fi
  fi

  local bin_path
  bin_path="$(command -v mailpit || echo "/usr/local/bin/mailpit")"

  if [[ ! -f /etc/systemd/system/mailpit.service ]]; then
    echo "Creating /etc/systemd/system/mailpit.service..."
    sudo_cmd tee /etc/systemd/system/mailpit.service >/dev/null <<EOF
[Unit]
Description=Mailpit - local mail catcher
After=network.target

[Service]
Type=simple
# Local only: Mailpit listens on all interfaces by default.
ExecStart=${bin_path} --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
    sudo_cmd systemctl daemon-reload
  fi

  sudo_cmd systemctl enable --now mailpit
  echo "Mailpit is active on SMTP :1025 and Web UI http://localhost:8025"
}

service_install_redis() {
  require_system_access
  echo "Installing Redis..."
  if command -v apt-get >/dev/null 2>&1; then
    sudo_cmd apt-get update -qq && sudo_cmd apt-get install -y redis-server
  elif command -v dnf >/dev/null 2>&1; then
    sudo_cmd dnf install -y redis
  elif command -v pacman >/dev/null 2>&1; then
    sudo_cmd pacman -S --noconfirm redis
  else
    echo "Unsupported package manager for automatic Redis installation."
    return 1
  fi
  ensure_service_prerequisites "redis-server"
  if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
    sudo_cmd systemctl enable redis-server 2>/dev/null || sudo_cmd systemctl enable redis 2>/dev/null || true
  fi
  control_service "start" "redis-server" || true
  echo "Redis is active on port 6379"
}

service_install_postgresql() {
  local req_ver="${1:-}"
  if [[ -n "$req_ver" && ! "$req_ver" =~ ^[0-9]{1,2}$ ]]; then
    echo "Error: invalid PostgreSQL version '$req_ver' (expected major version such as 16, 17, or 18)." >&2
    return 1
  fi
  require_system_access
  echo "Installing PostgreSQL${req_ver:+ $req_ver}..."
  local pm
  pm="$(detect_package_manager)"
  case "$pm" in
    apt)
      sudo_cmd apt-get update -qq
      if [[ -n "$req_ver" ]]; then
        if ! apt-cache show "postgresql-${req_ver}" >/dev/null 2>&1; then
          local codename=""
          if [[ -r /etc/os-release ]]; then
            codename="$(. /etc/os-release && echo "${VERSION_CODENAME:-${UBUNTU_CODENAME:-}}")"
          fi
          case "$codename" in
            noble|jammy|focal|bookworm|bullseye|trixie) ;;
            *) codename="bookworm" ;;
          esac
          if command -v curl >/dev/null 2>&1 && command -v gpg >/dev/null 2>&1; then
            echo "Adding official PostgreSQL PGDG repository for '$codename'..."
            sudo_cmd mkdir -p /usr/share/keyrings
            curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo_cmd gpg --dearmor --yes -o /usr/share/keyrings/postgresql-pgdg.gpg
            echo "deb [signed-by=/usr/share/keyrings/postgresql-pgdg.gpg] https://apt.postgresql.org/pub/repos/apt ${codename}-pgdg main" \
              | sudo_cmd tee /etc/apt/sources.list.d/pgdg.list >/dev/null
            sudo_cmd apt-get update -qq
          fi
        fi
        sudo_cmd apt-get install -y "postgresql-${req_ver}" "postgresql-client-${req_ver}" || return 1
      else
        sudo_cmd apt-get install -y postgresql postgresql-contrib
      fi
      ;;
    dnf)
      if [[ -n "$req_ver" ]]; then
        sudo_cmd dnf install -y "postgresql${req_ver}-server" "postgresql${req_ver}-contrib" || return 1
        sudo_cmd "/usr/pgsql-${req_ver}/bin/postgresql-${req_ver}-setup" initdb 2>/dev/null || true
      else
        sudo_cmd dnf install -y postgresql-server postgresql-contrib
        sudo_cmd postgresql-setup --initdb 2>/dev/null || true
      fi
      ;;
    pacman)
      sudo_cmd pacman -S --noconfirm postgresql
      if [[ ! -d /var/lib/postgres/data/base ]]; then
        sudo_cmd -u postgres initdb -D /var/lib/postgres/data 2>/dev/null || true
      fi
      ;;
    *)
      echo "Unsupported package manager for automatic PostgreSQL installation."
      return 1
      ;;
  esac
  ensure_service_prerequisites "postgresql"
  if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
    sudo_cmd systemctl enable postgresql 2>/dev/null || true
  fi
  control_service "start" "postgresql" || true
  echo "PostgreSQL${req_ver:+ $req_ver} is active on port 5432"
}

service_install_meilisearch() {
  require_system_access
  echo "Installing Meilisearch..."
  if ! command -v meilisearch >/dev/null 2>&1 && [[ ! -f /usr/local/bin/meilisearch ]]; then
    local tmp_dir
    tmp_dir="$(mktemp -d)"
    local installed=0
    if ( cd "$tmp_dir" && curl -fsSL https://install.meilisearch.com | sh ); then
      if [[ -f "$tmp_dir/meilisearch" ]]; then
        sudo_cmd mv "$tmp_dir/meilisearch" /usr/local/bin/meilisearch
        sudo_cmd chmod +x /usr/local/bin/meilisearch
        installed=1
      fi
    fi

    if [[ "$installed" -ne 1 ]]; then
      local arch
      arch="$(uname -m)"
      case "$arch" in
        x86_64) arch="amd64" ;;
        aarch64|arm64) arch="aarch64" ;;
        *) arch="" ;;
      esac
      if [[ -n "$arch" ]]; then
        echo "Attempting fallback download of Meilisearch binary for $arch..."
        if curl -fsSL "https://github.com/meilisearch/meilisearch/releases/latest/download/meilisearch-linux-${arch}" -o "$tmp_dir/meilisearch"; then
          sudo_cmd mv "$tmp_dir/meilisearch" /usr/local/bin/meilisearch
          sudo_cmd chmod +x /usr/local/bin/meilisearch
          installed=1
        fi
      fi
    fi

    rm -rf "$tmp_dir"
    if [[ "$installed" -ne 1 ]]; then
      echo "Could not download Meilisearch binary."
      return 1
    fi
  fi

  sudo_cmd mkdir -p /var/lib/meilisearch/data

  if [[ ! -f /etc/systemd/system/meilisearch.service ]]; then
    echo "Creating /etc/systemd/system/meilisearch.service..."
    sudo_cmd tee /etc/systemd/system/meilisearch.service >/dev/null <<'EOF'
[Unit]
Description=Meilisearch Full-Text Search Server
After=network.target

[Service]
Type=simple
ExecStart=/usr/local/bin/meilisearch --db-path /var/lib/meilisearch/data --http-addr 127.0.0.1:7700 --env development --no-analytics
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
    sudo_cmd systemctl daemon-reload
  fi

  sudo_cmd systemctl enable --now meilisearch
  echo "Meilisearch is active on http://127.0.0.1:7700"
}

# MinIO root credentials: generated once per machine and kept in a user-only
# file, so the app can fill AWS_* in a project's .env. An existing unit keeps
# the credentials it already runs with (changing them can lock out its data).
minio_credentials_file() {
  echo "${XDG_CONFIG_HOME:-$HOME/.config}/laravel-dev/minio.env"
}

load_minio_credentials() {
  local file unit=/etc/systemd/system/minio.service
  file="$(minio_credentials_file)"
  MINIO_USER="" MINIO_PASSWORD=""
  if [[ -f "$unit" ]]; then
    MINIO_USER="$(sed -n 's/^Environment="MINIO_ROOT_USER=\(.*\)"$/\1/p' "$unit" | head -n1)"
    MINIO_PASSWORD="$(sed -n 's/^Environment="MINIO_ROOT_PASSWORD=\(.*\)"$/\1/p' "$unit" | head -n1)"
  fi
  if [[ -z "$MINIO_USER" && -f "$file" ]]; then
    MINIO_USER="$(sed -n 's/^MINIO_ROOT_USER=//p' "$file" | head -n1)"
    MINIO_PASSWORD="$(sed -n 's/^MINIO_ROOT_PASSWORD=//p' "$file" | head -n1)"
  fi
  # The old shared default is replaced; projects pick the new pair up when
  # MinIO is applied to their .env again.
  if [[ -z "$MINIO_USER" || -z "$MINIO_PASSWORD" || "$MINIO_PASSWORD" == "minioadmin" ]]; then
    [[ "$MINIO_PASSWORD" == "minioadmin" ]] && echo "Replacing the default minioadmin password. Re-apply MinIO to each project's .env afterwards."
    MINIO_USER="laravel-dev"
    MINIO_PASSWORD="$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')"
  fi
  mkdir -p "$(dirname "$file")"
  ( umask 077; printf 'MINIO_ROOT_USER=%s\nMINIO_ROOT_PASSWORD=%s\n' "$MINIO_USER" "$MINIO_PASSWORD" > "$file" )
}

service_install_minio() {
  require_system_access
  echo "Installing MinIO..."
  if ! command -v minio >/dev/null 2>&1 && [[ ! -f /usr/local/bin/minio ]]; then
    local arch
    arch="$(uname -m)"
    if [[ "$arch" == "x86_64" ]]; then
      arch="amd64"
    elif [[ "$arch" == "aarch64" || "$arch" == "arm64" ]]; then
      arch="arm64"
    else
      echo "Unsupported architecture for MinIO: $arch"
      return 1
    fi

    local tmp_bin
    tmp_bin="$(mktemp)"
    local downloaded=0
    local minio_urls=(
      "https://dl.min.io/server/minio/release/linux-${arch}/minio"
      "https://github.com/minio/minio/releases/latest/download/minio"
      "https://github.com/easybill/minio-builds/releases/download/RELEASE.2025-10-15T17-29-55Z/minio-linux-${arch}"
      "https://github.com/golithus/minio-builds/releases/download/RELEASE.2025-10-15T17-29-55Z/minio-linux-${arch}"
    )

    for url in "${minio_urls[@]}"; do
      echo "Downloading MinIO binary from $url..."
      if curl -fsSL "$url" -o "$tmp_bin" && [[ -s "$tmp_bin" ]]; then
        downloaded=1
        break
      fi
    done

    if [[ "$downloaded" -ne 1 ]] && command -v go >/dev/null 2>&1; then
      echo "Attempting to build MinIO via 'go install github.com/minio/minio@latest'..."
      if go install github.com/minio/minio@latest 2>/dev/null; then
        local gopath_bin
        gopath_bin="$(go env GOPATH 2>/dev/null || echo "$HOME/go")/bin/minio"
        if [[ -f "$gopath_bin" ]]; then
          cp "$gopath_bin" "$tmp_bin"
          downloaded=1
        fi
      fi
    fi

    if [[ "$downloaded" -eq 1 ]]; then
      sudo_cmd mv "$tmp_bin" /usr/local/bin/minio
      sudo_cmd chmod +x /usr/local/bin/minio
    else
      rm -f "$tmp_bin"
      echo "Failed to download MinIO binary. MinIO discontinued direct binary downloads on dl.min.io."
      echo "You can install MinIO manually or run 'go install github.com/minio/minio@latest'."
      return 1
    fi
  fi

  sudo_cmd mkdir -p /var/lib/minio/data

  if [[ ! -f /etc/systemd/system/minio.service ]]; then
    echo "Creating /etc/systemd/system/minio.service..."
    load_minio_credentials
    sudo_cmd tee /etc/systemd/system/minio.service >/dev/null <<EOF
[Unit]
Description=MinIO Object Storage
After=network.target

[Service]
Type=simple
Environment="MINIO_ROOT_USER=${MINIO_USER}"
Environment="MINIO_ROOT_PASSWORD=${MINIO_PASSWORD}"
# Local only: the default credentials must never be reachable from the network.
ExecStart=/usr/local/bin/minio server /var/lib/minio/data --address 127.0.0.1:9000 --console-address 127.0.0.1:9001
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
    sudo_cmd systemctl daemon-reload
  fi

  sudo_cmd systemctl enable --now minio
  echo "MinIO is active on API :9000 and Web Console http://127.0.0.1:9001"
  echo "Credentials: $(minio_credentials_file)"
}

service_repair_mailpit() {
  require_system_access
  local bin_path
  bin_path="$(command -v mailpit || echo "/usr/local/bin/mailpit")"
  if [[ ! -x "$bin_path" ]]; then
    echo "Error: mailpit binary not found at $bin_path"
    return 1
  fi
  echo "Repairing /etc/systemd/system/mailpit.service to bind strictly to 127.0.0.1..."
  sudo_cmd tee /etc/systemd/system/mailpit.service >/dev/null <<EOF
[Unit]
Description=Mailpit - local mail catcher
After=network.target

[Service]
Type=simple
ExecStart=${bin_path} --listen 127.0.0.1:8025 --smtp 127.0.0.1:1025
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
  sudo_cmd systemctl daemon-reload
  sudo_cmd systemctl restart mailpit
  echo "Mailpit repaired: strictly listening on 127.0.0.1:8025 and 127.0.0.1:1025"
}

service_repair_meilisearch() {
  require_system_access
  local bin_path
  bin_path="$(command -v meilisearch || echo "/usr/local/bin/meilisearch")"
  if [[ ! -x "$bin_path" ]]; then
    echo "Error: meilisearch binary not found at $bin_path"
    return 1
  fi
  sudo_cmd mkdir -p /var/lib/meilisearch/data
  echo "Repairing /etc/systemd/system/meilisearch.service to bind strictly to 127.0.0.1:7700..."
  sudo_cmd tee /etc/systemd/system/meilisearch.service >/dev/null <<EOF
[Unit]
Description=Meilisearch Full-Text Search Server
After=network.target

[Service]
Type=simple
ExecStart=${bin_path} --db-path /var/lib/meilisearch/data --http-addr 127.0.0.1:7700 --env development --no-analytics
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
  sudo_cmd systemctl daemon-reload
  sudo_cmd systemctl restart meilisearch
  echo "Meilisearch repaired: strictly listening on 127.0.0.1:7700"
}

service_repair_minio() {
  require_system_access
  local bin_path
  bin_path="$(command -v minio || echo "/usr/local/bin/minio")"
  if [[ ! -x "$bin_path" ]]; then
    echo "Error: minio binary not found at $bin_path"
    return 1
  fi
  sudo_cmd mkdir -p /var/lib/minio/data
  echo "Repairing /etc/systemd/system/minio.service to bind strictly to 127.0.0.1..."
  load_minio_credentials
  sudo_cmd tee /etc/systemd/system/minio.service >/dev/null <<EOF
[Unit]
Description=MinIO Object Storage
After=network.target

[Service]
Type=simple
Environment="MINIO_ROOT_USER=${MINIO_USER}"
Environment="MINIO_ROOT_PASSWORD=${MINIO_PASSWORD}"
ExecStart=${bin_path} server /var/lib/minio/data --address 127.0.0.1:9000 --console-address 127.0.0.1:9001
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
  sudo_cmd systemctl daemon-reload
  sudo_cmd chmod 600 /etc/systemd/system/minio.service
  sudo_cmd systemctl restart minio
  echo "MinIO repaired: strictly listening on 127.0.0.1:9000 and 127.0.0.1:9001"
  echo "Credentials: $(minio_credentials_file)"
}

service_repair() {
  local service_name="${1:-}"
  case "$service_name" in
    mailpit)
      service_repair_mailpit
      ;;
    meilisearch)
      service_repair_meilisearch
      ;;
    minio)
      service_repair_minio
      ;;
    postgresql|postgres|pgsql)
      require_system_access
      echo "Repairing PostgreSQL configuration and directories..."
      ensure_service_prerequisites "postgresql"
      control_service "restart" "postgresql" || true
      if is_service_active "postgresql"; then
        echo "PostgreSQL repaired and active on port 5432."
      else
        echo "PostgreSQL service restarted."
      fi
      ;;
    redis|redis-server)
      require_system_access
      echo "Repairing Redis configuration and directories..."
      ensure_service_prerequisites "redis-server"
      control_service "restart" "redis-server" || true
      if is_service_active "redis-server"; then
        echo "Redis repaired and active on port 6379."
      else
        echo "Redis service restarted."
      fi
      ;;
    nginx)
      require_system_access
      echo "Testing and repairing Nginx configuration..."
      ensure_service_prerequisites "nginx"
      if command -v nginx >/dev/null 2>&1; then
        sudo_cmd nginx -t || true
      fi
      control_service "restart" "nginx" || true
      echo "Nginx service restarted."
      ;;
    mysql|mariadb)
      require_system_access
      echo "Repairing MySQL/MariaDB service..."
      control_service "restart" "mysql" || control_service "restart" "mariadb" || true
      echo "MySQL/MariaDB service restarted."
      ;;
    all)
      service_repair_mailpit || true
      service_repair_meilisearch || true
      service_repair_minio || true
      service_repair "postgresql" || true
      service_repair "redis" || true
      service_repair "nginx" || true
      service_repair "mysql" || true
      ;;
    *)
      echo "Usage: laravel-dev service-repair <mailpit|meilisearch|minio|postgresql|redis|nginx|mysql|all>"
      return 1
      ;;
  esac
}

service_install_mongodb() {
  require_system_access
  local pkg_mgr
  pkg_mgr="$(detect_package_manager)"
  echo "Installing MongoDB..."
  case "$pkg_mgr" in
    apt)
      sudo_cmd apt-get update -y
      if ! apt-cache show mongodb-org >/dev/null 2>&1 && command -v curl >/dev/null 2>&1 && command -v gpg >/dev/null 2>&1; then
        local os_id="" os_codename="" repo_base="debian" repo_suite="bookworm"
        if [[ -r /etc/os-release ]]; then
          os_id="$(. /etc/os-release && echo "${ID:-}")"
          os_codename="$(. /etc/os-release && echo "${VERSION_CODENAME:-${UBUNTU_CODENAME:-}}")"
        fi
        case "$os_id" in
          ubuntu|linuxmint|pop)
            repo_base="ubuntu"
            case "$os_codename" in
              noble|jammy|focal) repo_suite="$os_codename" ;;
              *) repo_suite="noble" ;;
            esac
            ;;
          *)
            repo_base="debian"
            case "$os_codename" in
              bookworm|bullseye) repo_suite="$os_codename" ;;
              *) repo_suite="bookworm" ;;
            esac
            ;;
        esac
        echo "Adding official MongoDB 8.0 repository (${repo_base}/${repo_suite})..."
        sudo_cmd mkdir -p /usr/share/keyrings
        curl -fsSL https://www.mongodb.org/static/pgp/server-8.0.asc | sudo_cmd gpg --dearmor --yes -o /usr/share/keyrings/mongodb-server-8.0.gpg
        echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-8.0.gpg ] https://repo.mongodb.org/apt/${repo_base} ${repo_suite}/mongodb-org/8.0 multiverse" \
          | sudo_cmd tee /etc/apt/sources.list.d/mongodb-org-8.0.list >/dev/null
        sudo_cmd apt-get update -y
      fi
      if ! sudo_cmd apt-get install -y mongodb-org 2>/dev/null; then
        sudo_cmd apt-get install -y mongodb || true
      fi
      ;;
    dnf|yum)
      if [[ ! -f /etc/yum.repos.d/mongodb-org-8.0.repo ]] && ! "$pkg_mgr" info mongodb-org >/dev/null 2>&1; then
        echo "Adding official MongoDB 8.0 RPM repository..."
        cat <<'EOF' | sudo_cmd tee /etc/yum.repos.d/mongodb-org-8.0.repo >/dev/null
[mongodb-org-8.0]
name=MongoDB Repository
baseurl=https://repo.mongodb.org/yum/redhat/9/mongodb-org/8.0/$basearch/
gpgcheck=1
enabled=1
gpgkey=https://pgp.mongodb.com/server-8.0.asc
EOF
      fi
      sudo_cmd "$pkg_mgr" install -y mongodb-org || sudo_cmd "$pkg_mgr" install -y mongodb || true
      ;;
    pacman)
      sudo_cmd pacman -S --noconfirm mongodb-bin || sudo_cmd pacman -S --noconfirm mongodb || true
      ;;
    apk)
      sudo_cmd apk add mongodb || true
      ;;
    zypper)
      sudo_cmd zypper install -y mongodb || true
      ;;
    *)
      echo "Error: unsupported package manager for MongoDB."
      return 1
      ;;
  esac
  if ! command -v mongod >/dev/null 2>&1; then
    echo "Error: MongoDB could not be installed from the configured package sources." >&2
    echo "Add MongoDB's official repository (https://www.mongodb.com/docs/manual/administration/install-on-linux/) and run this again." >&2
    return 1
  fi
  local unit
  unit="$(normalize_service_unit mongodb)"
  sudo_cmd systemctl enable "$unit" 2>/dev/null || true
  if ! sudo_cmd systemctl restart "$unit"; then
    echo "Error: MongoDB is installed but the $unit service did not start (journalctl -u $unit)." >&2
    return 1
  fi
  echo "MongoDB installed and running."
}

service_install_rustfs() {
  require_system_access
  echo "Setting up RustFS (high-performance object storage)..."
  local bin_dest="/usr/local/bin/rustfs"
  if [[ ! -x "$bin_dest" ]]; then
    if command -v curl >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1; then
      local arch dl_url tmp_dl
      arch="$(uname -m)"
      dl_url="$(curl -fsSL https://api.github.com/repos/rustfs/rustfs/releases/latest 2>/dev/null | python3 -c "
import json, sys
arch = sys.argv[1]
want = ['x86_64', 'amd64'] if arch in ('x86_64', 'amd64') else ['aarch64', 'arm64']
try:
    rel = json.load(sys.stdin)
    for a in rel.get('assets', []):
        n = a.get('name', '').lower()
        if 'linux' in n and any(w in n for w in want) and (n.endswith('.zip') or n.endswith('.tar.gz') or n.endswith('.tgz')):
            print(a['browser_download_url'])
            break
except Exception:
    pass
" "$arch" || true)"
      if [[ -n "$dl_url" ]]; then
        tmp_dl="$(mktemp -d)"
        echo "Downloading RustFS binary from $dl_url..."
        if curl -fsSL "$dl_url" -o "$tmp_dl/rustfs.pkg"; then
          if [[ "$dl_url" == *.zip ]] && command -v unzip >/dev/null 2>&1; then
            unzip -q "$tmp_dl/rustfs.pkg" -d "$tmp_dl/ext" 2>/dev/null || true
          else
            mkdir -p "$tmp_dl/ext"
            tar -xzf "$tmp_dl/rustfs.pkg" -C "$tmp_dl/ext" 2>/dev/null || true
          fi
          local found_bin
          found_bin="$(find "$tmp_dl/ext" -type f -name rustfs 2>/dev/null | head -1 || true)"
          if [[ -n "$found_bin" && -f "$found_bin" ]]; then
            sudo_cmd install -m 0755 "$found_bin" "$bin_dest"
          fi
        fi
        rm -rf "$tmp_dl"
      fi
    fi
    if [[ ! -x "$bin_dest" ]] && command -v cargo >/dev/null 2>&1; then
      cargo install rustfs --root /usr/local 2>/dev/null || true
    fi
  fi
  local service_file="/etc/systemd/system/rustfs.service"
  if [[ -x "$bin_dest" ]]; then
    if [[ ! -f /etc/default/rustfs ]]; then
      cat <<'EOF' | sudo_cmd tee /etc/default/rustfs >/dev/null
RUSTFS_ACCESS_KEY=rustfsadmin
RUSTFS_SECRET_KEY=rustfsadmin
EOF
      sudo_cmd chmod 600 /etc/default/rustfs
    fi
    cat <<EOF | sudo_cmd tee "$service_file" >/dev/null
[Unit]
Description=RustFS High-Performance Object Storage
After=network.target

[Service]
Type=simple
EnvironmentFile=-/etc/default/rustfs
ExecStart=$bin_dest /var/lib/rustfs --address 127.0.0.1:9878 --console-enable --console-address 127.0.0.1:9879
Restart=always
User=root
LimitNOFILE=65536

[Install]
WantedBy=multi-user.target
EOF
    sudo_cmd mkdir -p /var/lib/rustfs
    sudo_cmd systemctl daemon-reload
    sudo_cmd systemctl enable rustfs 2>/dev/null || true
    sudo_cmd systemctl restart rustfs 2>/dev/null || true
    if ! sudo_cmd systemctl is-active --quiet rustfs; then
      echo "Error: the rustfs service did not start (journalctl -u rustfs)." >&2
      return 1
    fi
    echo "RustFS service installed and listening on 127.0.0.1:9878 (Console :9879)."
  else
    echo "Error: RustFS binary not found; download it from https://github.com/rustfs/rustfs/releases and place it at $bin_dest." >&2
    return 1
  fi
}

service_install_pg_extension() {
  local ext="${1:-pgvector}" db_name="${2:-}"
  if [[ -n "$db_name" && ! "$db_name" =~ ^[a-zA-Z0-9_-]+$ ]]; then
    echo "Error: invalid database name '$db_name'." >&2
    return 1
  fi
  require_system_access
  local pkg_mgr
  pkg_mgr="$(detect_package_manager)"
  local pg_ver
  pg_ver="$(psql --version 2>/dev/null | grep -oE '[0-9]+' | head -1 || echo "")"
  [[ -n "$pg_ver" ]] || pg_ver="16"

  echo "Installing PostgreSQL extension '$ext' for PostgreSQL $pg_ver..."
  case "$pkg_mgr" in
    apt)
      sudo_cmd apt-get update -y
      if [[ "$ext" == "pgvector" ]]; then
        sudo_cmd apt-get install -y "postgresql-${pg_ver}-pgvector" || sudo_cmd apt-get install -y postgresql-pgvector || true
      elif [[ "$ext" == "postgis" ]]; then
        sudo_cmd apt-get install -y "postgresql-${pg_ver}-postgis-3" || sudo_cmd apt-get install -y postgis || true
      fi
      ;;
    dnf|yum)
      if [[ "$ext" == "pgvector" ]]; then
        sudo_cmd "$pkg_mgr" install -y "pgvector_${pg_ver}" || sudo_cmd "$pkg_mgr" install -y pgvector || true
      elif [[ "$ext" == "postgis" ]]; then
        sudo_cmd "$pkg_mgr" install -y "postgis34_${pg_ver}" || sudo_cmd "$pkg_mgr" install -y postgis || true
      fi
      ;;
    pacman)
      if [[ "$ext" == "pgvector" ]]; then
        sudo_cmd pacman -S --noconfirm pgvector || true
      elif [[ "$ext" == "postgis" ]]; then
        sudo_cmd pacman -S --noconfirm postgis || true
      fi
      ;;
    *)
      echo "Warning: package manager '$pkg_mgr' extension installation not automated."
      ;;
  esac
  local control="vector"
  [[ "$ext" == "postgis" ]] && control="postgis"
  if ! compgen -G "/usr/share/postgresql/*/extension/${control}.control" >/dev/null \
     && ! compgen -G "/usr/pgsql-*/share/extension/${control}.control" >/dev/null; then
    echo "Error: the '$ext' extension files were not installed for PostgreSQL $pg_ver." >&2
    return 1
  fi
  if [[ -n "$db_name" ]]; then
    if sudo_cmd -u postgres psql -d "$db_name" -c "CREATE EXTENSION IF NOT EXISTS ${control};"; then
      echo "PostgreSQL extension '$ext' ($control) enabled in database '$db_name'."
      return 0
    fi
    echo "Error: PostgreSQL extension installed, but failed to enable '$control' on database '$db_name'." >&2
    return 1
  fi
  echo "PostgreSQL extension '$ext' installed. Enable it per database with: CREATE EXTENSION ${control}; (or run: laravel-dev service-install ${ext} <database>)"
}

service_install() {
  local service_name="${1:-}"
  local extra_arg="${2:-}"
  case "$service_name" in
    mailpit)
      service_install_mailpit
      ;;
    redis|redis-server)
      service_install_redis
      ;;
    meilisearch)
      service_install_meilisearch
      ;;
    minio)
      service_install_minio
      ;;
    postgresql|postgres|pgsql)
      service_install_postgresql "$extra_arg"
      ;;
    mongodb|mongod)
      service_install_mongodb
      ;;
    rustfs)
      service_install_rustfs
      ;;
    pgvector)
      service_install_pg_extension "pgvector" "$extra_arg"
      ;;
    postgis)
      service_install_pg_extension "postgis" "$extra_arg"
      ;;
    *)
      echo "Error: unknown service '$service_name'. Supported: mailpit, redis, meilisearch, minio, postgresql, mongodb, rustfs, pgvector, postgis"
      return 1
      ;;
  esac
}

# ── Multi-instance services (isolated redis / mysql / postgresql on custom ports) ──
# Each instance gets its own data directory and a `systemd --user` unit when a user
# session bus is available, otherwise a plain background process with a pid file.

INSTANCE_CONF_DIR="${HOME}/.config/laravel-dev/instances"
INSTANCE_DATA_ROOT="${HOME}/.config/laravel-dev/services"
INSTANCE_UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

_instance_default_port() {
  case "$1" in
    redis) echo 6380 ;;
    mysql) echo 3307 ;;
    postgresql) echo 5433 ;;
  esac
}

_instance_validate() {
  local type="$1" name="$2"
  case "$type" in
    redis|mysql|postgresql) ;;
    *) echo "Error: unsupported instance type '$type'. Supported: redis, mysql, postgresql" >&2; return 1 ;;
  esac
  if [[ ! "$name" =~ ^[a-z0-9][a-z0-9_-]{0,31}$ ]]; then
    echo "Error: invalid instance name '$name' (use lowercase letters, digits, - and _)." >&2
    return 1
  fi
}

_instance_port_in_use() {
  (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null
}

_instance_unit() { echo "laravel-dev-${1}-${2}.service"; }

_instance_has_systemd_user() {
  command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1
}

_instance_find_mysqld() {
  local c
  for c in "$(command -v mariadbd 2>/dev/null)" "$(command -v mysqld 2>/dev/null)" /usr/sbin/mariadbd /usr/sbin/mysqld /usr/libexec/mysqld /usr/bin/mysqld; do
    [[ -n "$c" && -x "$c" ]] && { echo "$c"; return 0; }
  done
  return 1
}

_instance_find_pg_bindir() {
  local req_ver="${1:-}" c
  if [[ -n "$req_ver" ]]; then
    for c in "/usr/lib/postgresql/${req_ver}/bin" "/usr/pgsql-${req_ver}/bin"; do
      if [[ -x "$c/initdb" ]]; then
        echo "$c"
        return 0
      fi
    done
    return 1
  fi
  c="$(command -v initdb 2>/dev/null || true)"
  if [[ -n "$c" ]]; then dirname "$c"; return 0; fi
  c="$(ls -d /usr/lib/postgresql/*/bin /usr/pgsql-*/bin 2>/dev/null | sort -V | tail -1)"
  [[ -n "$c" && -x "$c/initdb" ]] && { echo "$c"; return 0; }
  return 1
}

# ── Versions ──
# An instance may ask for a version (PostgreSQL 15, MySQL 8.0, MariaDB 10.11, Redis 7...).
# When that version is installed on this machine it's used directly; otherwise the official
# container image runs it, with Docker or Podman, as the current user and on 127.0.0.1 only.

# "8.0" matches 8.0.43; "17" matches 17.2.
_instance_version_matches() {
  [[ "$2" == "$1" || "$2" == "$1".* ]]
}

_instance_native_version() {
  local type="$1" out=""
  case "$type" in
    redis) out="$(redis-server --version 2>/dev/null | grep -oE 'v=[0-9.]+' | cut -d= -f2)" ;;
    mysql)
      local mysqld
      mysqld="$(_instance_find_mysqld)" || return 1
      out="$("$mysqld" --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+(\.[0-9]+)?' | head -1)" ;;
  esac
  [[ -n "$out" ]] && echo "$out"
}

# Can this machine run the version without a container?
_instance_has_native() {
  local type="$1" version="$2" native
  if [[ "$type" == "postgresql" ]]; then
    _instance_find_pg_bindir "$version" >/dev/null
    return
  fi
  [[ -z "$version" ]] && return 0
  native="$(_instance_native_version "$type")" || return 1
  _instance_version_matches "$version" "$native"
}

_instance_image() {
  local type="$1" version="$2"
  case "$type" in
    redis) echo "docker.io/library/redis:${version}" ;;
    postgresql) echo "docker.io/library/postgres:${version}" ;;
    # MariaDB has been on 10.x and later since 2012; MySQL is 5.x, 8.x and 9.x.
    mysql) if (( ${version%%.*} >= 10 )); then echo "docker.io/library/mariadb:${version}"; else echo "docker.io/library/mysql:${version}"; fi ;;
  esac
}

_instance_container_engine() {
  local c
  for c in podman docker; do
    if command -v "$c" >/dev/null 2>&1 && timeout 10 "$c" info >/dev/null 2>&1; then
      echo "$c"
      return 0
    fi
  done
  return 1
}

_instance_container_name() { echo "laravel-dev-$1-$2"; }

# The run script stays in the foreground, so systemd (or the pid file) controls the container.
_instance_write_container_run() {
  local type="$1" name="$2" port="$3" data_dir="$4" engine="$5" image="$6"
  local cname inner target
  cname="$(_instance_container_name "$type" "$name")"
  local -a opts=()
  case "$type" in
    redis) inner=6379; target=/data ;;
    postgresql)
      inner=5432
      # Outside /var/lib/postgresql: PostgreSQL 18 images refuse a mount on its data folder.
      target=/laravel-dev
      opts+=(-e POSTGRES_HOST_AUTH_METHOD=trust -e PGDATA=/laravel-dev/pgdata) ;;
    mysql) inner=3306; target=/var/lib/mysql; opts+=(-e MYSQL_ALLOW_EMPTY_PASSWORD=1 -e MARIADB_ALLOW_EMPTY_ROOT_PASSWORD=1) ;;
  esac
  # Files in the data folder must belong to the user, not to root.
  if [[ "$engine" == "podman" ]]; then
    opts+=(--userns=keep-id)
  fi
  opts+=(--user "$(id -u):$(id -g)")
  mkdir -p "$data_dir/data"
  {
    printf '#!/usr/bin/env bash\n'
    printf '%q rm -f %q >/dev/null 2>&1 || true\n' "$engine" "$cname"
    printf 'exec %q run --rm --name %q -p %q -v %q' "$engine" "$cname" "127.0.0.1:${port}:${inner}" "$data_dir/data:$target"
    printf ' %q' "${opts[@]}"
    printf ' %q\n' "$image"
  } > "$data_dir/run.sh"
  chmod 700 "$data_dir/run.sh"
}

# Docker opens the port before the server inside is ready, so ask the server itself.
_instance_wait_container() {
  local type="$1" name="$2" engine="$3" cname i
  cname="$(_instance_container_name "$type" "$name")"
  for i in $(seq 1 120); do
    case "$type" in
      redis) "$engine" exec "$cname" redis-cli ping >/dev/null 2>&1 && return 0 ;;
      postgresql) "$engine" exec "$cname" pg_isready -h 127.0.0.1 -U postgres >/dev/null 2>&1 && return 0 ;;
      mysql) "$engine" exec "$cname" sh -c 'if command -v mariadb-admin >/dev/null; then A=mariadb-admin; else A=mysqladmin; fi; $A ping -h 127.0.0.1 -u root --silent' >/dev/null 2>&1 && return 0 ;;
    esac
    sleep 0.5
  done
  return 1
}

_instance_conf_get() {
  python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get(sys.argv[2]) or "")' "$1" "$2" 2>/dev/null || true
}

_instance_wait_port() {
  local port="$1" i
  for i in $(seq 1 30); do
    _instance_port_in_use "$port" && return 0
    sleep 0.5
  done
  return 1
}

_instance_port_assigned() {
  python3 - "$INSTANCE_CONF_DIR" "$1" <<'PY'
import glob, json, os, sys
for f in glob.glob(os.path.join(sys.argv[1], '*.json')):
    try:
        if int(json.load(open(f)).get('port') or 0) == int(sys.argv[2]):
            sys.exit(0)
    except Exception:
        pass
sys.exit(1)
PY
}

service_instance_list() {
  mkdir -p "$INSTANCE_CONF_DIR"
  python3 - "$INSTANCE_CONF_DIR" <<'PY'
import glob, json, os, socket, sys
res = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    try:
        with open(f) as fp:
            data = json.load(fp)
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.5)
        data['active'] = sock.connect_ex(('127.0.0.1', int(data.get('port') or 0))) == 0
        sock.close()
        res.append(data)
    except Exception:
        pass
print(json.dumps(res, indent=2))
PY
}

service_instance_create() {
  local type="${1:-}" name="${2:-}" port="${3:-}" version="${4:-}"
  if [[ -z "$type" || -z "$name" ]]; then
    echo "Usage: laravel-dev instance create <redis|mysql|postgresql> <name> [port] [version]" >&2
    return 1
  fi
  if [[ -n "$version" && ! "$version" =~ ^[0-9]+(\.[0-9]+)*$ ]]; then
    echo "Error: invalid service version '$version'." >&2
    return 1
  fi
  _instance_validate "$type" "$name" || return 1
  port="${port:-$(_instance_default_port "$type")}"
  if [[ ! "$port" =~ ^[0-9]+$ ]] || (( port < 1024 || port > 65535 )); then
    echo "Error: port must be a number between 1024 and 65535." >&2
    return 1
  fi

  local id="${type}-${name}"
  local conf_file="$INSTANCE_CONF_DIR/${id}.json"
  local data_dir="$INSTANCE_DATA_ROOT/${id}"
  mkdir -p "$INSTANCE_CONF_DIR"
  if [[ -f "$conf_file" ]]; then
    echo "Error: Instance '$id' already exists." >&2
    return 1
  fi
  if _instance_port_assigned "$port"; then
    echo "Error: port $port is already assigned to another instance." >&2
    return 1
  fi
  if _instance_port_in_use "$port"; then
    echo "Error: port $port is already in use on this machine." >&2
    return 1
  fi

  # Decide how to run it, and download the image, before anything is created.
  local engine="" image=""
  if ! _instance_has_native "$type" "$version"; then
    if [[ -z "$version" ]]; then
      echo "Error: ${type} is not installed. Install it (laravel-dev service-install ${type}) or ask for a version to run it in a container." >&2
      return 1
    fi
    if ! engine="$(_instance_container_engine)"; then
      echo "Error: ${type} ${version} is not installed here, and no working Docker or Podman was found to run it in a container." >&2
      echo "Start Docker (sudo systemctl start docker) and make sure you may use it, or install Podman." >&2
      return 1
    fi
    image="$(_instance_image "$type" "$version")"
    echo "${type} ${version} is not installed here; using the container image ${image} with ${engine}."
    if ! "$engine" image inspect "$image" >/dev/null 2>&1 && ! "$engine" pull "$image"; then
      echo "Error: could not download ${image}. Check the version and your connection." >&2
      return 1
    fi
  fi

  mkdir -p "$data_dir"
  chmod 700 "$data_dir"
  local run_script="$data_dir/run.sh"
  local user
  user="$(id -un)"
  # Unix socket paths are limited to ~107 bytes, so keep sockets in the short runtime dir.
  local sock_dir="${XDG_RUNTIME_DIR:-/tmp}/laravel-dev-instances"
  mkdir -p "$sock_dir"
  chmod 700 "$sock_dir"

  echo "Creating ${type} instance '${name}' on 127.0.0.1:${port}..."
  if [[ -n "$engine" ]]; then
    _instance_write_container_run "$type" "$name" "$port" "$data_dir" "$engine" "$image"
  else case "$type" in
    redis)
      command -v redis-server >/dev/null 2>&1 || { echo "Error: redis-server is not installed (laravel-dev service-install redis)." >&2; return 1; }
      cat > "$data_dir/redis.conf" <<EOF
port $port
bind 127.0.0.1
daemonize no
dir $data_dir
logfile $data_dir/redis.log
EOF
      printf '#!/usr/bin/env bash\nexec %q %q\n' "$(command -v redis-server)" "$data_dir/redis.conf" > "$run_script"
      ;;
    mysql)
      local mysqld
      mysqld="$(_instance_find_mysqld)" || { echo "Error: mysqld/mariadbd is not installed." >&2; return 1; }
      mkdir -p "$data_dir/data"
      local extra=""
      if "$mysqld" --version 2>/dev/null | grep -qi mariadb; then
        local installer
        installer="$(command -v mariadb-install-db || command -v mysql_install_db || true)"
        [[ -n "$installer" ]] || { echo "Error: mariadb-install-db not found." >&2; return 1; }
        "$installer" --no-defaults --datadir="$data_dir/data" --user="$user" \
          --auth-root-authentication-method=normal --skip-test-db >"$data_dir/init.log" 2>&1 \
          || { echo "Error: MariaDB initialisation failed, see $data_dir/init.log" >&2; return 1; }
      else
        "$mysqld" --no-defaults --initialize-insecure --datadir="$data_dir/data" --user="$user" >"$data_dir/init.log" 2>&1 \
          || { echo "Error: MySQL initialisation failed, see $data_dir/init.log (AppArmor may block data directories outside /var/lib/mysql)." >&2; return 1; }
        extra="--mysqlx=OFF"
      fi
      printf '#!/usr/bin/env bash\nexec %q --no-defaults --datadir=%q --port=%q --bind-address=127.0.0.1 --socket=%q --pid-file=%q --log-error=%q %s\n' \
        "$mysqld" "$data_dir/data" "$port" "$sock_dir/${id}.sock" "$data_dir/mysqld.pid" "$data_dir/mysqld.log" "$extra" > "$run_script"
      ;;
    postgresql)
      local pgbin
      if ! pgbin="$(_instance_find_pg_bindir "$version")"; then
        if [[ -n "$version" ]]; then
          echo "Error: PostgreSQL ${version} binaries not found. Run: laravel-dev service-install postgresql ${version}" >&2
        else
          echo "Error: PostgreSQL server binaries (initdb) are not installed." >&2
        fi
        return 1
      fi
      "$pgbin/initdb" -D "$data_dir/data" -U postgres --auth=trust -E UTF8 >"$data_dir/init.log" 2>&1 \
        || { echo "Error: PostgreSQL initialisation failed, see $data_dir/init.log" >&2; return 1; }
      printf '#!/usr/bin/env bash\nexec %q -D %q -p %q -k %q -c listen_addresses=127.0.0.1\n' \
        "$pgbin/postgres" "$data_dir/data" "$port" "$sock_dir" > "$run_script"
      ;;
  esac; fi
  chmod 700 "$run_script"

  local manager="process" unit=""
  if _instance_has_systemd_user; then
    manager="systemd"
    unit="$(_instance_unit "$type" "$name")"
    mkdir -p "$INSTANCE_UNIT_DIR"
    cat > "$INSTANCE_UNIT_DIR/$unit" <<EOF
[Unit]
Description=Laravel Dev ${type} instance '${name}' (port ${port})
After=network.target

[Service]
Type=simple
ExecStart=${run_script}
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable "$unit" >/dev/null 2>&1 || true
  fi

  python3 - "$conf_file" "$name" "$type" "$port" "$data_dir" "$manager" "$unit" "$version" "$engine" "$image" <<'PY'
import json, sys
f, name, typ, port, data_dir, manager, unit, version, engine, image = sys.argv[1:11]
users = {"redis": "", "mysql": "root", "postgresql": "postgres"}
with open(f, "w") as fp:
    payload = {"name": name, "type": typ, "port": int(port), "host": "127.0.0.1",
               "username": users[typ], "password": "", "data_dir": data_dir,
               "manager": manager, "unit": unit}
    if version:
        payload["version"] = version
    if engine:
        payload.update(engine=engine, image=image)
    json.dump(payload, fp, indent=2)
PY

  service_instance_control start "$type" "$name" || return 1
  echo "Instance '$id' created and running on 127.0.0.1:$port."
  case "$type" in
    mysql) echo "Connect: mysql -h 127.0.0.1 -P $port -u root   (no password)" ;;
    postgresql) echo "Connect: psql -h 127.0.0.1 -p $port -U postgres" ;;
    redis) echo "Connect: redis-cli -p $port" ;;
  esac
}

service_instance_control() {
  local action="${1:-}" type="${2:-}" name="${3:-}"
  _instance_validate "$type" "$name" || return 1
  local id="${type}-${name}"
  local conf_file="$INSTANCE_CONF_DIR/${id}.json"
  local data_dir="$INSTANCE_DATA_ROOT/${id}"
  [[ -f "$conf_file" ]] || { echo "Error: Instance '$id' does not exist." >&2; return 1; }
  local port unit
  port="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["port"])' "$conf_file")"
  unit="$(_instance_unit "$type" "$name")"

  if [[ -f "$INSTANCE_UNIT_DIR/$unit" ]] && _instance_has_systemd_user; then
    systemctl --user "$action" "$unit"
  elif [[ "$action" == "start" ]]; then
    if ! _instance_port_in_use "$port"; then
      nohup "$data_dir/run.sh" >>"$data_dir/instance.log" 2>&1 &
      echo $! > "$data_dir/instance.pid"
    fi
  elif [[ -f "$data_dir/instance.pid" ]]; then
    local pid i
    pid="$(cat "$data_dir/instance.pid")"
    kill "$pid" 2>/dev/null || true
    # Wait until it has really stopped: its files are copied (clone) or deleted next.
    for i in $(seq 1 60); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.5
    done
    rm -f -- "${data_dir:?}/instance.pid"
  fi

  if [[ "$action" == "start" ]]; then
    local engine
    engine="$(_instance_conf_get "$conf_file" engine)"
    if { [[ -n "$engine" ]] && ! _instance_wait_container "$type" "$name" "$engine"; } || ! _instance_wait_port "$port"; then
      echo "Error: instance '$id' did not start listening on port $port. Logs: $data_dir" >&2
      return 1
    fi
    echo "Instance '$id' is running on 127.0.0.1:$port."
  else
    echo "Instance '$id' stopped."
  fi
}

service_instance_delete() {
  local type="${1:-}" name="${2:-}"
  _instance_validate "$type" "$name" || return 1
  local id="${type}-${name}"
  local conf_file="$INSTANCE_CONF_DIR/${id}.json"
  local data_dir="$INSTANCE_DATA_ROOT/${id}"
  local unit
  unit="$(_instance_unit "$type" "$name")"

  if [[ -f "$conf_file" ]]; then
    service_instance_control stop "$type" "$name" >/dev/null 2>&1 || true
    local engine
    engine="$(_instance_conf_get "$conf_file" engine)"
    if [[ -n "$engine" ]]; then
      "$engine" rm -f "$(_instance_container_name "$type" "$name")" >/dev/null 2>&1 || true
    fi
  fi
  if [[ -f "$INSTANCE_UNIT_DIR/$unit" ]]; then
    systemctl --user disable "$unit" >/dev/null 2>&1 || true
    rm -f -- "${INSTANCE_UNIT_DIR:?}/${unit:?}"
    systemctl --user daemon-reload >/dev/null 2>&1 || true
  fi

  rm -f -- "${conf_file:?}"
  # $type and $name are validated above, so this is always <data-root>/<type>-<name>.
  if [[ -d "$data_dir" ]]; then
    rm -rf -- "${INSTANCE_DATA_ROOT:?}/${id:?}"
  fi
  echo "Instance '$id' deleted."
}

service_instance_clone() {
  local type="${1:-}" source_name="${2:-}" target_name="${3:-}" port="${4:-}"
  if [[ -z "$type" || -z "$source_name" || -z "$target_name" ]]; then
    echo "Usage: laravel-dev instance clone <redis|mysql|postgresql> <source-name> <target-name> [port]" >&2
    return 1
  fi
  _instance_validate "$type" "$source_name" || return 1
  _instance_validate "$type" "$target_name" || return 1

  local src_id="${type}-${source_name}"
  local tgt_id="${type}-${target_name}"
  local src_conf="$INSTANCE_CONF_DIR/${src_id}.json"
  local tgt_conf="$INSTANCE_CONF_DIR/${tgt_id}.json"
  local src_data="$INSTANCE_DATA_ROOT/${src_id}"
  local tgt_data="$INSTANCE_DATA_ROOT/${tgt_id}"

  [[ -f "$src_conf" ]] || { echo "Error: Source instance '$src_id' does not exist." >&2; return 1; }
  [[ ! -f "$tgt_conf" ]] || { echo "Error: Target instance '$tgt_id' already exists." >&2; return 1; }

  local src_port
  src_port="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["port"])' "$src_conf")"

  if [[ -z "$port" ]]; then
    port=$((src_port + 1))
    while _instance_port_assigned "$port" || _instance_port_in_use "$port"; do
      port=$((port + 1))
    done
  fi

  if [[ ! "$port" =~ ^[0-9]+$ ]] || (( port < 1024 || port > 65535 )); then
    echo "Error: port must be a number between 1024 and 65535." >&2
    return 1
  fi
  if _instance_port_assigned "$port" || _instance_port_in_use "$port"; then
    echo "Error: port $port is already in use or assigned." >&2
    return 1
  fi

  echo "Cloning instance '$src_id' to '$tgt_id' on port $port..."

  local was_running=0
  if _instance_port_in_use "$src_port"; then
    was_running=1
    service_instance_control stop "$type" "$source_name" >/dev/null 2>&1 || true
  fi

  mkdir -p "$INSTANCE_DATA_ROOT"
  local copied=1
  cp -a "$src_data" "$tgt_data" || copied=0

  if [[ "$was_running" -eq 1 ]]; then
    service_instance_control start "$type" "$source_name" >/dev/null 2>&1 || true
  fi
  if [[ "$copied" -eq 0 ]]; then
    rm -rf -- "${INSTANCE_DATA_ROOT:?}/${tgt_id:?}"
    echo "Error: could not copy the data of '$src_id'." >&2
    return 1
  fi
  chmod 700 "$tgt_data"
  rm -f -- "$tgt_data/instance.pid" "$tgt_data/instance.log"

  local sock_dir="${XDG_RUNTIME_DIR:-/tmp}/laravel-dev-instances"
  local run_script="$tgt_data/run.sh"
  local engine image version
  engine="$(_instance_conf_get "$src_conf" engine)"
  image="$(_instance_conf_get "$src_conf" image)"
  version="$(_instance_conf_get "$src_conf" version)"

  if [[ -n "$engine" ]]; then
    _instance_write_container_run "$type" "$target_name" "$port" "$tgt_data" "$engine" "$image"
  else case "$type" in
    redis)
      sed -i "s|^port .*|port $port|" "$tgt_data/redis.conf"
      sed -i "s|^dir .*|dir $tgt_data|" "$tgt_data/redis.conf"
      sed -i "s|^logfile .*|logfile $tgt_data/redis.log|" "$tgt_data/redis.conf"
      ;;
    mysql)
      sed -i "s|--port=[0-9]*|--port=$port|g" "$run_script"
      sed -i "s|--datadir=[^ ]*|--datadir=$tgt_data/data|g" "$run_script"
      sed -i "s|--socket=[^ ]*|--socket=$sock_dir/${tgt_id}.sock|g" "$run_script"
      sed -i "s|--pid-file=[^ ]*|--pid-file=$tgt_data/mysqld.pid|g" "$run_script"
      sed -i "s|--log-error=[^ ]*|--log-error=$tgt_data/mysqld.log|g" "$run_script"
      ;;
    postgresql)
      sed -i "s|-p [0-9]*|-p $port|g" "$run_script"
      sed -i "s|-D [^ ]*|-D $tgt_data/data|g" "$run_script"
      ;;
  esac; fi
  chmod 700 "$run_script"

  local manager="process" unit=""
  if _instance_has_systemd_user; then
    manager="systemd"
    unit="$(_instance_unit "$type" "$target_name")"
    mkdir -p "$INSTANCE_UNIT_DIR"
    cat > "$INSTANCE_UNIT_DIR/$unit" <<EOF
[Unit]
Description=Laravel Dev ${type} instance '${target_name}' (port ${port})
After=network.target

[Service]
Type=simple
ExecStart=${run_script}
Restart=on-failure
RestartSec=3

[Install]
WantedBy=default.target
EOF
    systemctl --user daemon-reload
    systemctl --user enable "$unit" >/dev/null 2>&1 || true
  fi

  python3 - "$tgt_conf" "$target_name" "$type" "$port" "$tgt_data" "$manager" "$unit" "$version" "$engine" "$image" <<'PY'
import json, sys
f, name, typ, port, data_dir, manager, unit, version, engine, image = sys.argv[1:11]
users = {"redis": "", "mysql": "root", "postgresql": "postgres"}
payload = {"name": name, "type": typ, "port": int(port), "host": "127.0.0.1",
           "username": users[typ], "password": "", "data_dir": data_dir,
           "manager": manager, "unit": unit}
if version:
    payload["version"] = version
if engine:
    payload.update(engine=engine, image=image)
with open(f, "w") as fp:
    json.dump(payload, fp, indent=2)
PY

  service_instance_control start "$type" "$target_name" || return 1
  echo "Cloned instance '$tgt_id' is running on 127.0.0.1:$port."
}

services_versions() {
  local json_mode=0
  for a in "$@"; do
    [[ "$a" == "--json" ]] && json_mode=1
  done

  python3 - "$json_mode" <<'PY'
import glob, json, os, subprocess, sys

def get_output(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return ""

versions = {}

# MySQL / MariaDB
mysql_ver = get_output(["mysql", "--version"]) or get_output(["mariadb", "--version"])
versions["mysql"] = {"installed": bool(mysql_ver), "version": mysql_ver.split("\n")[0] if mysql_ver else "Not installed"}

# PostgreSQL
pg_bins = glob.glob("/usr/lib/postgresql/*/bin/postgres") + glob.glob("/usr/pgsql-*/bin/postgres")
pg_installed_versions = []
for p in sorted(pg_bins):
    v = get_output([p, "--version"])
    if v:
        pg_installed_versions.append(v.split("\n")[0])
psql_ver = get_output(["psql", "--version"])
versions["postgresql"] = {
    "installed": bool(psql_ver or pg_installed_versions),
    "default": psql_ver.split("\n")[0] if psql_ver else "Not installed",
    "versions": pg_installed_versions or ([psql_ver] if psql_ver else []),
}

# Redis
redis_ver = get_output(["redis-server", "--version"])
versions["redis"] = {"installed": bool(redis_ver), "version": redis_ver.split("\n")[0] if redis_ver else "Not installed"}

# Mailpit
mailpit_ver = get_output(["mailpit", "version"])
versions["mailpit"] = {"installed": bool(mailpit_ver), "version": mailpit_ver if mailpit_ver else "Not installed"}

# Meilisearch
meili_ver = get_output(["meilisearch", "--version"])
versions["meilisearch"] = {"installed": bool(meili_ver), "version": meili_ver if meili_ver else "Not installed"}

# MinIO
minio_ver = get_output(["minio", "--version"])
versions["minio"] = {"installed": bool(minio_ver), "version": minio_ver.split("\n")[0] if minio_ver else "Not installed"}

# MongoDB
mongo_ver = get_output(["mongod", "--version"]) or get_output(["mongosh", "--version"])
versions["mongodb"] = {"installed": bool(mongo_ver), "version": mongo_ver.split("\n")[0] if mongo_ver else "Not installed"}

# RustFS
rustfs_ver = get_output(["rustfs", "--version"])
versions["rustfs"] = {"installed": bool(rustfs_ver), "version": rustfs_ver if rustfs_ver else "Not installed"}

if sys.argv[1] == "1":
    print(json.dumps(versions, indent=2))
else:
    print(f"{'Service':<14} {'Status':<12} {'Version / Details'}")
    print("-" * 65)
    for k, v in sorted(versions.items()):
        status = "Installed" if v["installed"] else "Available"
        det = v.get("default") or v.get("version") or ""
        print(f"{k:<14} {status:<12} {det}")
PY
}

