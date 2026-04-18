# Laravel Dev - Owner Guide

This guide is for the project owner/maintainer.

## 1) Project Structure
- `bin/laravel-dev`: main CLI
- `core/`: managers (project, registry, node, nginx, database, php, config)
- `public/`: dashboard backend/UI
- `ui/linux-app.py`: desktop app window (Linux GUI)
- `assets/laravel-dev.desktop`: app launcher
- `install.sh` / `uninstall.sh`: local install/remove
- `release/build-release.sh`: build distributable release
- `dist/`: generated release files

## 2) Local Development Install
From repository root:
```bash
sudo ./install.sh
```
Run app:
```bash
laravel-dev app
```

## 3) Build Release
From repository root:
```bash
./release/build-release.sh
```
Output files:
- `dist/laravel-dev-<version>.tar.gz`
- `dist/laravel-dev-<version>.tar.gz.sha256`
- `dist/laravel-dev-<version>-installer.sh`
- `./laravel-dev-installer.sh` (copy for easy sharing)

The build script now also syncs:

- `github-release/laravel-dev-installer.sh`
- `github-release/laravel-dev-<version>-installer.sh`
- `github-release/laravel-dev-tool.tar.gz`
- `github-release/laravel-dev-<version>.tar.gz.sha256`

Version source:
- `VERSION` file (update before building a new release)

## 4) What to Share
For end users, share:
- `laravel-dev-installer.sh`

Optional integrity verification assets:
- `dist/laravel-dev-<version>.tar.gz.sha256`

## 5) Packaging Notes
- This project is script-based (Bash/PHP/Python). Full source hiding is not realistic on Linux.
- Current release flow provides checksum verification to detect tampering.

## 6) Dependencies (Target Machine)
Required:
- `bash`, `sudo`, `php`, `composer`, `nginx`, `mysql` or `mariadb`
- `node`, `npm`

Desktop app runtime:
- `python3`
- `python3-gi`
- `gir1.2-gtk-3.0`
- `gir1.2-webkit2-4.1` (or `gir1.2-webkit2-4.0`)

Optional but supported:

- `phpMyAdmin`
- `cloudflared`

## 7) Quick Maintenance Commands
Reinstall latest local code:
```bash
sudo ./install.sh
```

Rebuild release:
```bash
./release/build-release.sh
```

Uninstall from machine:
```bash
sudo /opt/laravel-dev/uninstall.sh
```
