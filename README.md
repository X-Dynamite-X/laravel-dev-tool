# Laravel Dev - Private Source Repository

This repository is the private source code workspace for `Laravel Dev`.

The project is maintained with two separate repositories:

- Private repo:
  Contains the full source code, build scripts, UI, assets, and release workflow.
- Public repo:
  Contains only the downloadable release files prepared from `github-release/`.

This separation keeps development work in the private repository while the public repository stays focused on installation assets for end users.

## What Laravel Dev Is

Laravel Dev is a Linux-first local development tool for Laravel projects. It provides:

- A CLI for creating, linking, repairing, listing, and diagnosing Laravel projects
- Managed Node workspaces for `Next.js`, `Nuxt`, and `NestJS`
- A local dashboard built with PHP
- A Linux desktop wrapper built with GTK/WebKit
- Local service management for Nginx, database, and PHP-FPM
- Project-level database configuration, cron management, and workspace linking
- Search and filtering across managed projects
- Local/LAN/public-oriented dashboard access settings
- A branded UI with light/dark mode and activity logs

## Main Repository Structure

- `bin/laravel-dev`
  Main CLI entrypoint.
- `core/`
  Bash managers for project setup, registry, Node runtimes, Nginx, database, PHP, and config logic.
- `public/`
  Dashboard backend and UI.
- `ui/linux-app.py`
  Linux desktop application wrapper.
- `assets/`
  Desktop launcher, project icon, and branding assets.
- `install.sh`
  Full installer used locally and inside release packages.
- `uninstall.sh`
  Removes the installed application from the target machine.
- `release/build-release.sh`
  Builds the downloadable release files.
- `dist/`
  Generated build output.
- `github-release/`
  Public-release staging directory for the separate public repository.

## Local Development

Install the project locally from the repository root:

```bash
sudo ./install.sh
```

Launch the app:

```bash
laravel-dev app
```

Useful during development:

```bash
php -l public/index.php
python3 -m py_compile ui/linux-app.py
```

## Release Workflow

Update the version first:

```bash
nano VERSION
```

Build the release:

```bash
./release/build-release.sh
```

This generates:

- `dist/laravel-dev-<version>.tar.gz`
- `dist/laravel-dev-<version>.tar.gz.sha256`
- `dist/laravel-dev-<version>-installer.sh`
- `./laravel-dev-installer.sh`

It also syncs the latest public release assets into `github-release/`.

## Public Repository Workflow

After building a release, update the public release directory:

- Keep `github-release/laravel-dev-installer.sh` as the main installer
- Keep `github-release/laravel-dev-<version>-installer.sh` as the versioned installer
- Keep `github-release/laravel-dev-tool.tar.gz` as the packaged archive for the public repo
- Keep `github-release/laravel-dev-<version>.tar.gz.sha256` as the checksum file
- Update `github-release/README.md` so it matches the current public release

Recommended publishing flow:

1. Build the release in this private repository.
2. Verify the generated files in `dist/`.
3. Copy the final public files into `github-release/`.
4. Push only `github-release/` contents to the public repository.

## Branding And UI Assets

Current branding files:

- `assets/laravel-dev.svg`
- `assets/laravel-dev.png`
- `public/logo.svg`
- `assets/laravel-dev.desktop`

These assets are used in:

- The web dashboard
- The Linux app window icon
- The desktop launcher
- Installed system icons

## Installer Notes

The installer is designed for Linux systems and attempts to:

- Detect the package manager
- Install required dependencies automatically when possible
- Install the app under `/opt/laravel-dev`
- Register the desktop entry
- Install the app icon
- Enable and start runtime services when possible

Supported package manager families in the current installer:

- `apt`
- `pacman`
- `dnf`
- `yum`
- `zypper`

The installer now also attempts to install:

- Node.js and npm for managed `Next.js`, `Nuxt`, and `NestJS` projects
- `cloudflared` when available for public tunnel workflows
- `phpMyAdmin` when available for local database inspection

## Dashboard Networking

Laravel Dev now binds the dashboard to `0.0.0.0` by default so it can be reached from any network interface on the machine.

The dashboard URL is controlled by config values:

- `WEB_BIND_HOST`
- `WEB_PUBLIC_HOST`
- `WEB_PUBLIC_SCHEME`
- `WEB_PORT`

This allows users to:

- Open the panel locally
- Reach it from LAN IPs
- Point a custom host or domain to the machine if they want a friendlier URL

## Maintenance Notes

- This project is script-based, so full source-code hiding is not realistic on Linux after shipping a release package.
- The private/public split is still useful for keeping the main development history and raw source out of the public download repository.
- The public repository should stay clean and limited to installable artifacts and user-facing documentation.

## Quick Commands

Reinstall locally:

```bash
sudo ./install.sh
```

Rebuild release:

```bash
./release/build-release.sh
```

Uninstall from a machine:

```bash
sudo /opt/laravel-dev/uninstall.sh
```
