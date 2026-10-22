# Laravel Dev - Private Source Repository

This repository is the private source code workspace for `Laravel Dev`.

The project is maintained with two separate repositories:

- Private repo:
  Contains the full source code, build scripts, UI, assets, and release workflow.
- Public repo:
  Contains only the downloadable release files prepared from `github-release/`.

This separation keeps development work in the private repository while the public repository stays focused on installation assets for end users.

## What Laravel Dev Is

Laravel Dev is a local development tool for Laravel projects (Linux first, with macOS and
Windows support). It provides:

- A desktop app (in the spirit of Laravel Herd) for managing sites: create, link, clone,
  switch PHP version, run artisan, tail logs, control queue workers and Git
- Next.js, Nuxt, Vite, Node and Django apps next to Laravel: each gets a `.test` domain
  (nginx reverse proxy), and the app starts/stops its dev server, shows its output and runs
  npm scripts or `manage.py`
- Remote servers over SSH (nothing installed on the server): health overview, service control,
  Laravel site discovery with one-click deploy / artisan / logs, and a file manager whose files
  open in your local editor and upload back on save
- A Navicat-style database manager inside the app: MySQL / MariaDB, PostgreSQL and SQLite,
  connections read from each project's `.env`, server databases through an SSH tunnel, editable
  grid with one-transaction saves, SQL editor, structure / DDL, streamed export and import
- An environment-variables editor (Cloudflare / Vercel style) for local and server `.env` files
- A "www folder": linking a project can move it, copy it or add a shortcut to it there
- A tray icon with quick access to every site and to the services
- A CLI for creating, linking, repairing, listing, and diagnosing Laravel projects
- Local service management for Nginx, database, PHP-FPM, Redis and Supervisor

## Main Repository Structure

- `bin/laravel-dev`
  Main CLI entrypoint.
- `core/`
  Bash managers for project setup, registry, Nginx, database, PHP, and config logic.
- `ui/app.py`
  Entry point: picks the window for the platform.
- `ui/shell_gtk.py` / `ui/shell_webview.py`
  The window: GTK + WebKitGTK with a tray icon on Linux; the system web view through pywebview
  (WKWebView / Edge WebView2) on macOS and Windows. Both only carry messages.
- `ui/backend.py`
  Every call the interface can make (`api_*`), the task runner and the dialogs.
- `ui/sites.py`
  Settings, the project registry, site discovery and turning UI requests into tasks
  (the `laravel-dev` CLI on Linux, plain commands / Python steps in portable mode).
- `ui/database.py`
  Database manager backend: drivers loaded on demand, pooled connections closed after 2 idle
  minutes, row/structure/DDL queries, staged edits, SQL splitting, streamed export/import.
- `ui/envfile.py`
  `.env` parsing and editing that keeps comments, order and quoting of untouched lines.
- `ui/osutil.py` / `ui/tasks.py`
  Platform differences (folders, opening things, terminals, process control) and the
  background task runner (pty on Linux/macOS, pipes on Windows).
- `ui/apps.py`
  Local Next.js / Nuxt / Vite / Node / Django apps: type detection, default commands, dev-server processes.
- `core/AppManager.sh` + `config/nginx-proxy-template.conf`
  `link-app` / `create-app`: nginx reverse proxy from `<name>.test` to the app's port.
- `ui/remote.py`
  SSH backend for the Servers page (system `ssh` + ControlMaster, file sync, remote tasks).
- `ui/web/`
  The app's interface (plain HTML/CSS/JS, no build step); `servers.js` is the Servers page,
  `database.js` the Database page and `env.js` the environment editor.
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

Run straight from the checkout without installing (`LARAVEL_DEV_DEBUG=1` enables the WebKit inspector and logs JS console output):

```bash
LARAVEL_DEV_BASE_DIR="$PWD" LARAVEL_DEV_DEBUG=1 bin/laravel-dev app
```

To work on the design in a normal browser, serve `ui/web/` and open `index.html`; outside the app it runs against built-in demo data:

```bash
python3 -m http.server -d ui/web 4111   # then open http://127.0.0.1:4111
```

Try the macOS/Windows window and portable mode on Linux (needs `pip install pywebview`):

```bash
LARAVEL_DEV_SHELL=webview LARAVEL_DEV_MODE=portable python3 ui/app.py
```

Checks:

```bash
python3 -m py_compile ui/*.py && for f in ui/web/*.js; do node --check "$f"; done && bash -n bin/laravel-dev core/*.sh
```

### How the app works

- The UI never touches the system itself. It sends requests over the web view's message bridge
  (WebKit script messages on Linux, `window.pywebview.api` on macOS/Windows) to `ui/backend.py`;
  there is no HTTP server and no open port.
- Every input is validated in `build_action()` in `ui/sites.py`, then the matching `laravel-dev` CLI
  command runs on a pseudo-terminal and its output streams into the Activity panel.
- Two modes. **Managed** (Linux with the CLI): nginx serves every project on a `.test` domain.
  **Portable** (macOS, Windows, or `LARAVEL_DEV_MODE=portable`): nothing on the system is
  changed; each project runs its own server on a localhost port (`php artisan serve`,
  `npm run dev`, `manage.py runserver`) and the Services page shows the tools found on PATH.
  Config lives in `~/Library/Application Support/LaravelDev` (macOS) or `%APPDATA%\LaravelDev`
  (Windows). Windows' OpenSSH has no ControlMaster, so servers need key / ssh-agent logins there.
- Linking with "Move / Copy / Shortcut" runs `laravel-dev adopt` first (with sudo when the www
  folder is root-owned, e.g. `/var/www`), then links the project at its new place.
- The Database page reads connections from Settings (the local server), from each linked site's
  `.env` (`DB_*` or `DATABASE_URL`, Django's `db.sqlite3`) and from saved connections in
  `connections.json` (mode 600). Opening a server site's database forwards a local port over the
  existing SSH connection (`ssh -O forward`), so nothing is exposed on the server.
- Memory: drivers are imported on first use, idle DB connections close after two minutes, grids
  are paginated (≤1000 rows, long values truncated and fetched on demand), tabs not looked at
  recently drop their rows, exports/imports stream, and WebKit runs with the document-viewer
  cache model and no page cache.
- When a command needs root, the CLI asks for the password through a GUI askpass dialog
  (zenity / ssh-askpass). Expect one password prompt per privileged action.
- Non-PHP apps get a port in 4100–4999. Nginx proxies `<name>.test` to it and presents every
  request as `Host`/`Origin: localhost:<port>`, which Vite/Nuxt host checks, Django
  `ALLOWED_HOSTS`/CSRF and Next Server Actions accept without project changes. The dev server
  runs in its own session with a pid file in `~/.config/laravel-dev/runtime/projects/`; quitting
  the app stops it.
- Remote servers use the system `ssh` client, so `~/.ssh/config`, keys, ssh-agent and
  `known_hosts` apply. One shared connection per server is opened with `ssh -f -N`
  (ControlMaster, kept 15 min) and every other command reuses it with `ControlMaster=no`;
  password, passphrase and new host-key prompts go through `ui/ssh-askpass.sh`.
  Saved servers live in `~/.config/laravel-dev/servers.json` (no secrets). A remote sudo
  password, when needed, stays in memory and is sent on stdin, never on the command line.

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
- `ui/web/logo.svg`
- `assets/laravel-dev.desktop`

These assets are used in:

- The app sidebar
- The Linux app window and tray icon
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

- `cloudflared` when available for public tunnel workflows
- `phpMyAdmin` when available for local database inspection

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
