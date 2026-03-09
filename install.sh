#!/usr/bin/env bash

set -euo pipefail

INSTALL_DIR=/opt/laravel-dev
DESKTOP_FILE=/usr/share/applications/laravel-dev.desktop

detect_package_manager() {
  if command -v apt-get >/dev/null 2>&1; then
    echo "apt"
    return
  fi
  if command -v pacman >/dev/null 2>&1; then
    echo "pacman"
    return
  fi
  if command -v dnf >/dev/null 2>&1; then
    echo "dnf"
    return
  fi
  if command -v yum >/dev/null 2>&1; then
    echo "yum"
    return
  fi
  if command -v zypper >/dev/null 2>&1; then
    echo "zypper"
    return
  fi
  echo ""
}

install_dependencies() {
  local pm
  pm="$(detect_package_manager)"

  if [[ -z "$pm" ]]; then
    echo "Warning: unsupported package manager. Please install dependencies manually."
    return 0
  fi

  echo "Installing system dependencies using: $pm"

  case "$pm" in
    apt)
      sudo apt-get update
      local apt_pkgs=(
        bash sudo curl ca-certificates git unzip
        nginx mariadb-server
        php php-cli php-fpm php-mysql php-xml php-mbstring php-curl php-zip
        composer
        python3 python3-gi gir1.2-gtk-3.0
        ssh-askpass
        zenity
      )
      sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "${apt_pkgs[@]}"
      if apt-cache show gir1.2-webkit2-4.1 >/dev/null 2>&1; then
        sudo DEBIAN_FRONTEND=noninteractive apt-get install -y gir1.2-webkit2-4.1
      elif apt-cache show gir1.2-webkit2-4.0 >/dev/null 2>&1; then
        sudo DEBIAN_FRONTEND=noninteractive apt-get install -y gir1.2-webkit2-4.0
      else
        echo "Warning: WebKit GTK package not found via apt; desktop UI may not open."
      fi
      ;;
    pacman)
      local pacman_pkgs=(
        bash sudo curl ca-certificates git unzip
        nginx mariadb
        php php-fpm composer
        python python-gobject gtk3 webkit2gtk
        x11-ssh-askpass
        zenity
      )
      sudo pacman -S --noconfirm --needed "${pacman_pkgs[@]}"
      if ! command -v python3 >/dev/null 2>&1 && command -v python >/dev/null 2>&1; then
        sudo ln -sf "$(command -v python)" /usr/local/bin/python3
      fi
      ;;
    dnf)
      local dnf_pkgs=(
        bash sudo curl ca-certificates git unzip
        nginx mariadb-server
        php php-cli php-fpm php-mysqlnd php-xml php-mbstring php-json php-curl php-zip composer
        python3 python3-gobject gtk3 webkit2gtk3
        openssh-askpass
        zenity
      )
      sudo dnf install -y "${dnf_pkgs[@]}" || sudo dnf install -y bash sudo nginx mariadb-server php php-cli php-fpm composer python3
      ;;
    yum)
      local yum_pkgs=(
        bash sudo curl ca-certificates git unzip
        nginx mariadb-server
        php php-cli php-fpm php-mysqlnd php-xml php-mbstring php-json php-curl php-zip composer
        python3 python3-gobject gtk3 webkit2gtk3
        openssh-askpass
        zenity
      )
      sudo yum install -y "${yum_pkgs[@]}" || sudo yum install -y bash sudo nginx mariadb-server php php-cli php-fpm composer python3
      ;;
    zypper)
      local zypper_pkgs=(
        bash sudo curl ca-certificates git unzip
        nginx mariadb
        php8 php8-cli php8-fpm php8-mysql php8-xml php8-mbstring php8-curl php8-zip
        composer
        python3 python3-gobject gtk3 webkit2gtk3
        openssh-askpass
        zenity
      )
      sudo zypper --non-interactive refresh
      sudo zypper --non-interactive install --no-recommends "${zypper_pkgs[@]}" || sudo zypper --non-interactive install nginx mariadb php8 php8-fpm composer python3
      ;;
  esac
}

echo "Installing Laravel Dev"
install_dependencies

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
if [[ -f "$INSTALL_DIR/ui/sudo-askpass.sh" ]]; then
  sudo chmod +x "$INSTALL_DIR/ui/sudo-askpass.sh"
fi

echo "Installation complete"
echo "Use command: laravel-dev app"
echo "Or launch 'Laravel Dev' from app menu"
