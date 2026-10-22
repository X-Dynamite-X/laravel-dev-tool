# Laravel Dev - User Guide (Release)

This guide is for users who download the release installer.

## 1) Download
Download file:
- `laravel-dev-installer.sh`

## 2) Install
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
`` Ctrl+` `` activity · `Ctrl+1/2/3` switch page · `Esc` close.

## 4) Create Project
Click **Add site** and choose a new Laravel app, an existing folder, or a Git repository.
Laravel folders already inside your sites directory are listed automatically with a **Link** button.

CLI alternative:
```bash
laravel-dev create myproject 8.4
```
Then open:
- `http://myproject.test`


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
