# Laravel Dev - User Guide (Release)

This guide is for users who download the release installer.

## 1) Download
- Linux: `laravel-dev-installer.sh`
- Windows: `laravel-dev-installer-windows.cmd`
- macOS: `laravel-dev-installer-macos.command`

Each installer is a single file with the app inside (checked with SHA-256). Run it again later to update.
Both need Python 3.10+; if it is missing the installer offers to install it (winget on Windows,
Homebrew on macOS) or opens python.org.

### Windows
Double-click `laravel-dev-installer-windows.cmd`. If SmartScreen says "Windows protected your PC",
click **More info → Run anyway**. Laravel Dev is installed for your user only
(`%LOCALAPPDATA%\Programs\LaravelDev`, no admin rights), with a Start menu and desktop shortcut.
Uninstall from **Settings → Apps → Installed apps**.

### macOS
Open Terminal in the download folder and run:
```bash
bash laravel-dev-installer-macos.command
```
It installs **Laravel Dev.app** in `~/Applications` (Launchpad and Spotlight find it), without sudo.
Uninstall: `bash ~/Library/Application\ Support/LaravelDev/install/uninstall.command`.

On macOS and Windows Laravel Dev changes nothing on your system: every site runs its own server on
a `localhost` port (Laravel through `php artisan serve`, Next/Nuxt through their dev server, Django
through `manage.py runserver`). PHP, Composer, Node, Python and Git are used from your PATH — the
**Tools** page shows what was found. Remote servers need an SSH key (or ssh-agent) on Windows.

## 2) Install (Linux)
Open terminal in download folder and run:
```bash
chmod +x laravel-dev-installer.sh
./laravel-dev-installer.sh
```

Installer now attempts to install required dependencies automatically on:
- Ubuntu / Debian / Kali (`apt`)
- Arch / Manjaro (`pacman`)
- Fedora / RHEL / AlmaLinux / Rocky (`dnf` or `yum`)
- openSUSE (`zypper`)

After install, it also auto-enables and starts core services:
- `nginx`
- `mysql`/`mariadb` (auto-detected)
- `php-fpm` (service name auto-detected)

If your distro/package names differ, install these manually:
- `nginx`
- `mariadb` or `mysql`
- `php`, `php-fpm`, `php-mysql`
- `composer`
- `python3`, `python3-gi`, `gtk3`, `webkit2gtk`
- `python3-pymysql` (Database page, MySQL/MariaDB); `python3-psycopg2` for PostgreSQL
- optional, for the tray icon: `gir1.2-ayatanaappindicator3-0.1` (or `libayatana-appindicator`)

## 3) Start App
Run:
```bash
laravel-dev app
```
Or open from app menu: **Laravel Dev**

Closing the window keeps Laravel Dev in the tray (turn this off in Settings).
Settings → "Launch at login" starts it quietly in the tray.

Keyboard shortcuts: `Ctrl+N` add site · `Ctrl+F` search · `Ctrl+R` refresh ·
`` Ctrl+` `` activity · `Ctrl+1…5` switch page · `Esc` close.
Database page: `Ctrl+Enter` run query · `Ctrl+S` save edits · `Ctrl+T` new query · `Ctrl+W` close tab ·
`F5` reload rows · `Delete` delete selected rows.

## 4) Create Project
Click **Add site** and choose a new Laravel app, an existing folder, or a Git repository.
Projects already inside your **www folder** (Settings) are listed automatically with a **Link** button.

CLI alternative:
```bash
laravel-dev create myproject 8.4
```
Then open:
- `http://myproject.test`

When you link a folder from somewhere else, choose where it should live:
- **Move** — the folder moves into the www folder (the default)
- **Copy** — a copy goes into the www folder; the original is untouched
- **Shortcut** — a link in the www folder points to where the project is
- **Leave it** — serve it from where it is

The www folder can be `/var/www`: Laravel Dev asks for your password when it needs sudo there.

### Environment variables
Open a site → **Environment** (also for sites on your servers). Variables are listed like on Cloudflare
or Vercel: Text or Secret (secrets are hidden until you click the eye), add, edit, delete, paste a
whole `.env` with **Import .env**, or add what `.env.example` has and `.env` is missing. Nothing is
written until you press **Save**; comments and order in the file are kept, and you get buttons to apply
the change (clear Laravel's config cache, restart the app, redeploy on a server). You can switch
between `.env`, `.env.local`, `.env.production`, … or create a new one.

### Database
The **Database** page works like Navicat, in the same window: connections on the left (your local
server, each project's database read from its `.env`, connections you add), and tabs on the right for
databases, tables and SQL queries.
- Double-click a cell to edit it, add or delete rows, then **Save** — all changes go in one transaction
- Filter with a `WHERE` clause or search every column, sort by clicking a header, page through big tables
- Right-click a cell: copy value / row as JSON / row as INSERT, filter by value, set NULL
- **Structure** and **DDL** tabs, rename / empty / drop tables, create / drop databases
- Export a table (SQL, CSV, JSON) or a whole database (SQL); import an `.sql` file
- On a server site, **Database** opens the server's database through SSH — no port is opened on the server
MySQL, MariaDB, PostgreSQL and SQLite are supported.


### Next.js, Nuxt, Vite, Node and Django
**Add site** → *New project* can create Laravel, Next.js, Nuxt or Django apps; *Existing folder* detects the
type automatically. Each app gets a `.test` domain; press **Start** (▶) to run its dev server.
The drawer lets you switch between development and production mode, edit the command (`{port}` is
replaced with the app's port), run npm scripts or `manage.py`, and read the server output.
Django uses the project's virtualenv (`.venv`, `venv`, or one in a parent folder).

## 5) Remote Servers (SSH)
Open **Servers** → **Add server** (or pick a host from `~/.ssh/config`). Nothing is installed on the server.

- **Overview**: CPU, memory, disk, uptime, and start/stop/restart for nginx, MySQL/MariaDB, PHP-FPM, Redis, Supervisor…
- **Sites**: Laravel, Next.js, Nuxt and Django projects found in nginx configs, pm2 processes,
  `/var/www`, `/srv` and home folders. **Deploy** adapts to the type:
  - Laravel: git pull → composer install --no-dev → migrate --force → optimize → queue:restart
  - Next.js / Nuxt: git pull → npm ci (or pnpm/yarn/bun) → build → `pm2 reload` or `systemctl restart`
  - Django: git pull → pip install -r requirements.txt → migrate → collectstatic → restart the systemd unit
  Plus artisan / manage.py commands, maintenance mode and live logs (laravel.log, pm2 logs or journalctl).
- **Files**: browse, upload, download (folders as .tar.gz), rename and delete. Clicking a file opens it
  in your editor; every save is uploaded back automatically.
- **SSH terminal** opens your terminal already connected (and in the site's folder from a site).

Key-based login is recommended; password logins are asked once per connection.

## 6) Useful Commands
List projects:
```bash
laravel-dev list
```

Repair project setup:
```bash
laravel-dev repair myproject 8.4
```

Start core services:
```bash
laravel-dev start
```

Stop core services:
```bash
laravel-dev stop
```

## 7) Uninstall
```bash
sudo /opt/laravel-dev/uninstall.sh
```

## 8) If Desktop App Does Not Open
Install GUI dependencies manually:
```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1
```
If `4.1` is unavailable:
```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.0
```
