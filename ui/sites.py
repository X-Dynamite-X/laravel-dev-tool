"""Sites: settings, the project registry, what is running, and turning UI
requests into tasks.

Two modes:
  managed   Linux with the laravel-dev CLI. Nginx serves every project on a
            .test domain; anything that needs root goes through the CLI.
  portable  macOS and Windows (or LARAVEL_DEV_MODE=portable). Nothing on the
            system is changed: each project runs its own server on a
            localhost port (php artisan serve, npm run dev, manage.py runserver).
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

import apps
import envfile
import osutil
from osutil import HOME, IS_LINUX, IS_MAC, IS_WINDOWS
from tasks import TaskError

UI_DIR = Path(__file__).resolve().parent
BASE_DIR = Path(os.environ.get("LARAVEL_DEV_BASE_DIR") or UI_DIR.parent)
CLI = str(BASE_DIR / "bin" / "laravel-dev")
CONFIG_DIR = osutil.config_dir()
REGISTRY_DIR = CONFIG_DIR / "projects.d"
USER_CONFIG = CONFIG_DIR / "config.env"
PREFS_FILE = CONFIG_DIR / "app.json"
ENV_TYPES_FILE = CONFIG_DIR / "env-types.json"

MANAGED = IS_LINUX and os.access(CLI, os.X_OK) and os.environ.get("LARAVEL_DEV_MODE") != "portable"
MODE = "managed" if MANAGED else "portable"

NEW_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9.-]*$")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
DOMAIN_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
REPO_RE = re.compile(r"^(https?://|ssh://|git@)\S+$")
UNIT_RE = re.compile(r"^(nginx|mysql|mariadb|redis|redis-server|supervisor|supervisord|mailpit|php[0-9.]*-fpm)$")
PLACEMENTS = ("keep", "move", "copy", "symlink")

SERVICES = [
    (("nginx",), "Nginx", "Web server"),
    (("mysql", "mariadb"), "Database", "MySQL / MariaDB"),
    (("redis-server", "redis"), "Redis", "Cache & queues"),
    (("supervisor", "supervisord"), "Supervisor", "Queue workers"),
    (("mailpit",), "Mailpit", "Email testing (SMTP :1025, Web UI :8025)"),
]
TOOLS = [  # what portable mode needs on PATH
    ("php", "PHP", ("-r", "echo PHP_VERSION;")), ("composer", "Composer", ("--version",)),
    ("node", "Node.js", ("--version",)), ("npm", "npm", ("--version",)),
    ("python3" if not IS_WINDOWS else "python", "Python", ("--version",)), ("git", "Git", ("--version",)),
    ("mysql", "MySQL client", ("--version",)),
]

DEFAULT_PREFS = {"editor": "", "theme": "system", "close_to_tray": True, "default_php": ""}

PROCESSES = apps.AppProcesses(CONFIG_DIR / "runtime")


# ── config ───────────────────────────────────────────────────────────────────

def parse_env_file(path):
    try:
        return envfile.to_dict(Path(path).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return {}


def load_settings():
    settings = {
        "LARAVEL_SITES_DIR": str(HOME / "Sites"),
        "DB_TYPE": "mysql", "DB_HOST": "127.0.0.1", "DB_PORT": "3306",
        "DB_USER": "root", "DB_PASSWORD": "",
    }
    merged = {}
    if MANAGED:
        merged.update(parse_env_file(BASE_DIR / "config" / "config.env"))
    merged.update(parse_env_file(USER_CONFIG))
    if merged.get("LARAVEL_SITES_DIR") or merged.get("SITES_DIR"):
        merged["LARAVEL_SITES_DIR"] = merged.get("LARAVEL_SITES_DIR") or merged["SITES_DIR"]
    for key in settings:
        if key in merged:
            settings[key] = merged[key]
    settings["LARAVEL_SITES_DIR"] = os.path.expanduser(
        settings["LARAVEL_SITES_DIR"].replace("${HOME}", str(HOME)).replace("$HOME", str(HOME))
    )
    return settings


def bash_quote(value):
    return '"' + re.sub(r'([\\"$`])', r"\\\1", value) + '"'


def save_settings(updates):
    """Rewrite only the managed keys in the user config, keeping everything else."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    try:
        lines = USER_CONFIG.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = ["# Laravel Dev user settings (managed by the desktop app)."]
    pending = dict(updates)
    out = []
    for line in lines:
        key = line.split("=", 1)[0].strip().removeprefix("export ").strip() if "=" in line else ""
        if key in pending:
            out.append(f"{key}={bash_quote(pending.pop(key))}")
        else:
            out.append(line)
    out.extend(f"{key}={bash_quote(value)}" for key, value in pending.items())
    USER_CONFIG.write_text("\n".join(out) + "\n", encoding="utf-8")
    osutil.private_file(USER_CONFIG)


# ── launch at login ──────────────────────────────────────────────────────────

def app_command(hidden=True):
    """How to start this app again (used for launch-at-login)."""
    if MANAGED:
        return [CLI, "app", *(["--hidden"] if hidden else [])]
    launcher = os.environ.get("LARAVEL_DEV_LAUNCHER")  # set by the macOS app bundle
    if launcher and os.path.isfile(launcher):
        return [launcher, *(["--hidden"] if hidden else [])]
    python = sys.executable
    if IS_WINDOWS and python.lower().endswith("python.exe"):
        python = python[:-10] + "pythonw.exe"  # no console window
    return [python, str(UI_DIR / "app.py"), *(["--hidden"] if hidden else [])]


def autostart_file():
    if IS_WINDOWS:
        return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "Laravel Dev.cmd"
    if IS_MAC:
        return HOME / "Library" / "LaunchAgents" / "dev.laravel.LaravelDev.plist"
    return Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "autostart" / "laravel-dev.desktop"


def write_autostart(enabled):
    path = autostart_file()
    if not enabled:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    argv = app_command(hidden=True)
    if IS_WINDOWS:
        path.write_text(f'@start "" {subprocess.list2cmdline(argv)}\r\n', encoding="utf-8")
    elif IS_MAC:
        args = "".join(f"<string>{a}</string>" for a in argv)
        path.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
            f"<key>Label</key><string>dev.laravel.LaravelDev</string><key>ProgramArguments</key><array>{args}</array>"
            "<key>RunAtLoad</key><true/></dict></plist>\n", encoding="utf-8")
    else:
        path.write_text("[Desktop Entry]\nType=Application\nName=Laravel Dev\n"
                        f"Exec={shlex.join(argv)}\nIcon=laravel-dev\nX-GNOME-Autostart-enabled=true\n", encoding="utf-8")


def load_prefs():
    prefs = dict(DEFAULT_PREFS)
    try:
        prefs.update(json.loads(PREFS_FILE.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass
    prefs["autostart"] = autostart_file().exists()
    return prefs


def save_prefs(prefs):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    data = {key: prefs.get(key, default) for key, default in DEFAULT_PREFS.items()}
    PREFS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    write_autostart(bool(prefs.get("autostart")))


# ── system inspection ────────────────────────────────────────────────────────

run_quiet = osutil.run_quiet


def php_versions():
    if MANAGED:
        code, out = run_quiet([CLI, "php-versions"])
        versions = [v for v in out.splitlines() if re.fullmatch(r"\d+\.\d+", v.strip())] if code == 0 else []
        return versions or ["8.4"]
    version = osutil.tool_version("php", ("-r", "echo PHP_MAJOR_VERSION.'.'.PHP_MINOR_VERSION;"))
    return [version] if re.fullmatch(r"\d+\.\d+", version) else []


def php_binary(version):
    if version and shutil.which(f"php{version}"):
        return f"php{version}"
    return shutil.which("php") or "php"


def nginx_sites():
    """Index every nginx site config by file name, server_name and project root,
    so sites created before the registry existed are still recognised."""
    index = {"file": {}, "domain": {}, "root": {}}
    if not MANAGED:
        return index
    for folder in ("/etc/nginx/sites-available", "/etc/nginx/conf.d", "/etc/nginx/http.d"):
        try:
            files = sorted(Path(folder).iterdir())
        except OSError:
            continue
        for conf in files:
            if not conf.is_file() or ".bak" in conf.name or ".backup" in conf.name:
                continue
            try:
                text = conf.read_text(errors="replace")
            except OSError:
                continue
            php = re.search(r"php(\d+\.\d+)-fpm\.sock", text)
            names = re.search(r"^\s*server_name\s+([^;]+);", text, re.M)
            root = re.search(r"^\s*root\s+([^;]+);", text, re.M)
            ssl = bool(re.search(r"^\s*listen\s+[^;]*443\s+ssl", text, re.M))
            info = {
                "php": php.group(1) if php else "",
                "domain": names.group(1).split()[0].lower() if names else "",
                "root": root.group(1).strip() if root else "",
                "ssl": ssl,
            }
            index["file"][conf.name.removesuffix(".conf")] = info
            if info["domain"]:
                index["domain"].setdefault(info["domain"], info)
            if info["root"]:
                index["root"].setdefault(os.path.realpath(info["root"].removesuffix("/public")), info)
    return index


def nginx_lookup(index, name, domain, path):
    return (index["domain"].get(domain)
            or index["root"].get(os.path.realpath(path))
            or index["file"].get(name))


def git_branch(path):
    try:
        head = (Path(path) / ".git" / "HEAD").read_text().strip()
    except OSError:
        return ""
    return head.removeprefix("ref: refs/heads/") if head.startswith("ref:") else head[:8]


def find_reverb_processes():
    results = {}
    if not IS_LINUX:
        return results
    my_pid = os.getpid()
    for proc_dir in Path("/proc").glob("[0-9]*"):
        try:
            pid = int(proc_dir.name)
            if pid == my_pid:
                continue
            args = [a.decode("utf-8", errors="replace") for a in (proc_dir / "cmdline").read_bytes().split(b"\0") if a]
            if len(args) >= 2 and any(a.endswith("artisan") for a in args) and any("reverb:start" in a for a in args):
                results[os.path.realpath(proc_dir / "cwd")] = {"pid": pid, "cmd": " ".join(args)}
        except (OSError, ValueError):
            continue
    return results


def reverb_info(path, running_map):
    path_str = str(os.path.realpath(path))
    composer_file = Path(path) / "composer.json"
    has_reverb = (Path(path) / "config" / "reverb.php").is_file()
    if not has_reverb and composer_file.is_file():
        try:
            has_reverb = "laravel/reverb" in composer_file.read_text()
        except OSError:
            pass
    env = parse_env_file(Path(path) / ".env")
    if not has_reverb and (env.get("REVERB_APP_KEY") or env.get("BROADCAST_CONNECTION") == "reverb"):
        has_reverb = True
    if not has_reverb:
        return {"installed": False, "running": False}

    proc = running_map.get(path_str)
    host = env.get("REVERB_HOST") or "localhost"
    port = env.get("REVERB_PORT") or "8080"
    scheme = env.get("REVERB_SCHEME") or "http"
    return {
        "installed": True,
        "running": proc is not None,
        "pid": proc["pid"] if proc else None,
        "host": host, "port": port, "scheme": scheme,
        "url": f"{'wss' if scheme == 'https' else 'ws'}://{host}:{port}",
        "app_id": env.get("REVERB_APP_ID") or "",
        "app_key": env.get("REVERB_APP_KEY") or "",
        "managed": MANAGED,
    }


def running_workers():
    if not MANAGED:
        return []
    code, out = run_quiet(["ps", "-eo", "args"])
    return [line for line in out.splitlines() if "artisan queue:work" in line] if code == 0 else []


# ── registry ─────────────────────────────────────────────────────────────────

def write_record(name, fields):
    """Same KEY="value" format as write_project_record in core/RegistryManager.sh."""
    osutil.private_dir(REGISTRY_DIR)
    lines = [f'PROJECT_NAME="{name}"']
    for key, value in fields.items():
        lines.append(f'{key}="{str(value).replace(chr(34), chr(92) + chr(34))}"')
    path = REGISTRY_DIR / f"{name}.env"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    osutil.private_file(path)


def update_record(name, updates):
    record_file = REGISTRY_DIR / f"{name}.env"
    if not record_file.is_file():
        raise ValueError(f"{name} is not linked")
    lines = [line for line in record_file.read_text().splitlines()
             if line.split("=", 1)[0] not in updates]
    for key, value in updates.items():
        escaped = str(value).replace('"', '\\"')
        lines.append(f'{key}="{escaped}"')
    record_file.write_text("\n".join(lines) + "\n")


def used_ports():
    ports = set()
    for record_file in REGISTRY_DIR.glob("*.env"):
        port = parse_env_file(record_file).get("PORT", "")
        if port.isdigit() and port != "80":
            ports.add(int(port))
    return ports


def sites_dir():
    return Path(load_settings()["LARAVEL_SITES_DIR"])


def list_sites():
    root = sites_dir()
    workers = running_workers()
    reverb_map = find_reverb_processes()
    nginx = nginx_sites()
    sites = []
    known_paths = set()

    for record_file in sorted(REGISTRY_DIR.glob("*.env")):
        record = parse_env_file(record_file)
        name = record.get("PROJECT_NAME") or record_file.stem
        path = record.get("PROJECT_PATH") or str(root / name)
        known_paths.add(os.path.realpath(path))
        domain = record.get("DOMAIN") or f"{name}.test"
        conf = nginx_lookup(nginx, name, domain, path) or {}
        raw_type = record.get("PROJECT_TYPE") or "laravel"
        kind = raw_type if raw_type in ("laravel", *apps.APP_TYPES) else "node"  # e.g. nest, express
        site = site_entry(name, path, domain, True, workers, conf.get("php", ""), kind, bool(conf.get("ssl")), reverb_map)
        site["type_label"] = apps.TYPE_LABELS.get(raw_type, raw_type.capitalize())
        if site["process"]:
            site.update(app_state(name, path, site["type"], record))
            if not MANAGED:
                site["url"] = f"http://localhost:{site['port']}" if site["port"] else ""
                site["domain"] = f"localhost:{site['port']}" if site["port"] else name
        sites.append(site)

    if root.is_dir():
        for child in sorted(root.iterdir()):
            try:
                if not child.is_dir() or child.name.startswith(".") or os.path.realpath(child) in known_paths:
                    continue
            except OSError:
                continue
            kind = apps.detect_type(child)
            if not kind:
                continue
            # A Laravel folder nginx already serves (set up by an older version) counts as linked.
            conf = nginx_lookup(nginx, child.name, f"{child.name.lower()}.test", str(child)) if kind == "laravel" and MANAGED else None
            domain = conf["domain"] if conf and conf["domain"] else f"{child.name.lower()}.test"
            site = site_entry(child.name, str(child), domain, bool(conf), workers, (conf or {}).get("php", ""), kind,
                              bool((conf or {}).get("ssl")), reverb_map)
            if not MANAGED:
                site["domain"] = child.name
            sites.append(site)

    sites.sort(key=lambda site: (not site["linked"], site["name"].lower()))
    return sites


def site_entry(name, path, domain, linked, workers, php="", kind="laravel", ssl=False, reverb_map=None):
    exists = Path(path).is_dir()
    scheme = "https" if ssl else "http"
    reverb = reverb_info(path, reverb_map or {}) if kind == "laravel" and exists else None
    return {
        "type": kind,
        "type_label": apps.TYPE_LABELS.get(kind, kind.capitalize()),
        "name": name,
        "path": path,
        "display_path": path.replace(str(HOME), "~", 1),
        "domain": domain,
        "url": f"{scheme}://{domain}",
        "ssl": ssl,
        "linked": linked,
        "exists": exists,
        "php": php,
        "branch": git_branch(path) if exists else "",
        "worker": any(f"{path}/artisan queue:work" in line for line in workers),
        "reverb": reverb,
        # Runs its own server process (start/stop in the UI) instead of nginx + php-fpm.
        "process": kind != "laravel" or not MANAGED,
        "in_www": os.path.realpath(os.path.dirname(os.path.abspath(path))) == os.path.realpath(sites_dir()),
    }


def app_state(name, path, kind, record):
    mode = record.get("RUN_MODE") or "dev"
    command = record.get("RUN_COMMAND") or apps.default_command(kind, mode, path)
    port = record.get("PORT") or ""
    return {
        "port": port if port != "80" else "",
        "mode": mode,
        "command": command,
        "custom_command": bool(record.get("RUN_COMMAND")),
        "running": PROCESSES.running(name, path),
    }


def find_site(name):
    for site in list_sites():
        if site["name"] == name:
            return site
    raise ValueError(f"Unknown site: {name}")


def site_details(name):
    site = find_site(name)
    path = Path(site["path"])
    details = dict(site)
    details["laravel"] = ""
    try:
        lock = json.loads((path / "composer.lock").read_text())
        for package in lock.get("packages", []):
            if package.get("name") == "laravel/framework":
                details["laravel"] = package.get("version", "").lstrip("v")
                break
    except (OSError, ValueError):
        pass

    if site["type"] != "laravel":
        details["scripts"] = apps.scripts(path) if site["type"] != "django" else {}
        details["package_manager"] = apps.package_manager(path) if site["type"] != "django" else ""
        details["python"] = apps.venv_python(path) if site["type"] == "django" else ""
        details["has_deps"] = (path / ("requirements.txt" if site["type"] == "django" else "package.json")).is_file()
        details["deps_installed"] = (path / "node_modules").is_dir() if site["type"] != "django" else details["python"] not in ("python3", "python")
    if site["process"]:
        details["default_commands"] = {m: apps.default_command(site["type"], m, path) for m in ("dev", "prod")}
    details["worker_configured"] = MANAGED and Path(f"/etc/supervisor/conf.d/laravel-dev-{name}.conf").exists()
    details["reverb"] = reverb_info(path, find_reverb_processes()) if site["type"] == "laravel" else None
    details["has_env"] = (path / ".env").is_file()
    details["git"] = None
    if (path / ".git").exists():
        code, out = run_quiet(["git", "-C", str(path), "status", "--porcelain=v1", "-b"])
        if code == 0:
            lines = out.splitlines()
            head = lines[0] if lines else ""
            ahead = re.search(r"ahead (\d+)", head)
            behind = re.search(r"behind (\d+)", head)
            details["git"] = {
                "branch": site["branch"],
                "upstream": "..." in head,
                "ahead": int(ahead.group(1)) if ahead else 0,
                "behind": int(behind.group(1)) if behind else 0,
                "changes": max(len(lines) - 1, 0),
            }
    return details


def list_services():
    if not MANAGED:
        return []
    code, out = run_quiet(["systemctl", "list-unit-files", "--type=service", "--no-legend", "--plain"])
    units = {line.split()[0].removesuffix(".service") for line in out.splitlines() if line.strip()} if code == 0 else set()

    rows = []
    for candidates, label, description in SERVICES:
        unit = next((u for u in candidates if u in units), None)
        if unit:
            rows.append({"unit": unit, "label": label, "description": description, "kind": "core" if label in ("Nginx", "Database") else "extra"})
    for unit in sorted(u for u in units if re.fullmatch(r"php[0-9.]*-fpm", u)):
        version = unit.removeprefix("php").removesuffix("-fpm") or "default"
        rows.append({"unit": unit, "label": f"PHP {version} FPM", "description": "PHP FastCGI", "kind": "core"})

    if rows:
        code, out = run_quiet(["systemctl", "is-active", *[row["unit"] for row in rows]])
        states = out.splitlines()
        for index, row in enumerate(rows):
            row["status"] = states[index].strip() if index < len(states) else "unknown"
    return rows


def list_tools():
    return [{"bin": b, "label": label, "version": osutil.tool_version(b, args)} for b, label, args in TOOLS]


def tail_file(path, lines=300):
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(size - 256 * 1024, 0))
            data = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    return "\n".join(data.splitlines()[-lines:])


# ── actions ──────────────────────────────────────────────────────────────────

def require(pattern, value, label):
    value = (value or "").strip()
    if not pattern.fullmatch(value):
        raise ValueError(f"Invalid {label}: {value or '(empty)'}")
    return value


def write_git_token(token):
    """Hand a clone token to the CLI's git askpass helper without putting it on argv."""
    runtime = CONFIG_DIR / "runtime"
    osutil.private_dir(runtime)
    token_file = runtime / "git-token"
    fd = os.open(token_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as handle:
        handle.write(f"{int(time.time()) + 900}\n{token}\n")


def run_step(argv, cwd=None, env=None, stdin=None):
    return ("run", argv, cwd, env, stdin)


def tool(name):
    path = shutil.which(name)
    if not path:
        raise ValueError(f"{name} is not installed or not on PATH")
    return path


def node_step(argv, cwd):
    """A Node command: on Linux/macOS load nvm/volta first (the app has no shell profile)."""
    if IS_WINDOWS:
        return run_step([tool(argv[0]), *argv[1:]], cwd)
    return run_step(["bash", "-c", apps.NODE_PRELUDE + 'exec "$@"', "ld", *argv], cwd)


def place_project(src, dest, mode):
    """Portable-mode version of `laravel-dev adopt`: returns a step."""
    def work(log):
        if os.path.lexists(dest):
            raise TaskError(f"{dest} already exists in the www folder. Choose another site name.")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if mode == "move":
            log(f"Moving {src} -> {dest}\n")
            shutil.move(src, dest)
        elif mode == "copy":
            log(f"Copying {src} -> {dest} (this can take a while for node_modules / vendor)\n")
            shutil.copytree(src, dest, symlinks=True)
        else:
            log(f"Linking {dest} -> {src}\n")
            try:
                os.symlink(src, dest, target_is_directory=True)
            except OSError:
                if not IS_WINDOWS:
                    raise
                # Symlinks need Developer Mode on Windows; a junction does not.
                res = subprocess.run(["cmd", "/C", "mklink", "/J", dest, src], capture_output=True, text=True,
                                     creationflags=osutil.NO_WINDOW)
                if res.returncode != 0:
                    raise TaskError(res.stdout + res.stderr) from None
        log("Done.\n")
    return ("py", work)


def register_step(name, path_getter, kind, port, domain=""):
    """Portable mode: write the registry record once the project folder exists."""
    def work(log):
        path = path_getter()
        detected = kind or apps.detect_type(path) or "node"
        fields = {
            "PROJECT_TYPE": detected,
            "RUNTIME": "python" if detected == "django" else "php" if detected == "laravel" else "node",
            "PROJECT_PATH": path, "DOMAIN": domain or f"localhost:{port}", "PORT": port,
            "RUN_MODE": "dev", "RUN_COMMAND": "", "STATUS": "ready",
            "PACKAGE_MANAGER": apps.package_manager(path) if detected not in ("django", "laravel") else "",
        }
        write_record(name, fields)
        if detected == "laravel":
            env_path = Path(path) / ".env"
            if not env_path.exists() and (Path(path) / ".env.example").exists():
                shutil.copyfile(Path(path) / ".env.example", env_path)
            if env_path.exists():
                env_path.write_text(envfile.apply(env_path.read_text(encoding="utf-8"), {"APP_URL": f"http://localhost:{port}"}), encoding="utf-8")
        log(f"Linked {name} ({apps.TYPE_LABELS.get(detected, detected)}) on http://localhost:{port}\nStart it from Laravel Dev.\n")
    return ("py", work)


def build_action(action, p):
    """Translate a UI request into {"title", "steps", "site"}. All input is validated here."""
    versions = php_versions()

    def php(optional=False):
        version = (p.get("php") or "").strip()
        if optional and not version:
            return ""
        if not MANAGED and not version:
            return versions[0] if versions else ""
        if version not in versions:
            raise ValueError(f"PHP {version or '(none)'} is not installed")
        return version

    def domain():
        value = (p.get("domain") or "").strip().lower()
        return require(DOMAIN_RE, value, "domain") if value else ""

    def task(title, steps, site=None):
        return {"title": title, "steps": steps, "site": site}

    kind = (p.get("type") or "laravel").strip()
    if kind not in ("laravel", *apps.APP_TYPES):
        raise ValueError(f"Unsupported project type: {kind}")
    root = sites_dir()

    if action == "create":
        name = require(NEW_NAME_RE, p.get("name"), "site name")
        custom_domain = domain()
        if kind not in ("laravel", "next", "nuxt", "django"):
            raise ValueError("New projects can be Laravel, Next.js, Nuxt or Django")
        port = str(apps.allocate_port(used_ports()))
        label = f"Create {apps.TYPE_LABELS[kind]} {name}" if kind != "laravel" else f"Create {name}"
        if MANAGED:
            if kind != "laravel":
                return task(label, [run_step([CLI, "create-app", kind, name, port, custom_domain])], name)
            return task(label, [run_step([CLI, "create", name, php()] + ([custom_domain] if custom_domain else []))], name)
        dest = root / name
        if dest.exists():
            raise ValueError(f"{dest} already exists")
        root.mkdir(parents=True, exist_ok=True)
        if kind == "laravel":
            steps = [run_step([tool("composer"), "create-project", "--no-interaction", "laravel/laravel", name], str(root))]
        elif kind == "next":
            steps = [node_step(["npx", "--yes", "create-next-app@latest", name, "--yes", "--skip-install", "--disable-git"], str(root)),
                     node_step(["npm", "install"], str(dest))]
        elif kind == "nuxt":
            steps = [node_step(["npx", "--yes", "nuxi@latest", "init", name, "--template", "minimal", "--packageManager", "npm",
                                "--no-gitInit", "--no-install", "--modules="], str(root)),
                     node_step(["npm", "install"], str(dest))]
        else:
            python = tool("python" if IS_WINDOWS else "python3")
            venv_py = str(dest / apps.VENV_PYTHON)
            steps = [("py", lambda log: dest.mkdir(parents=True)),
                     run_step([python, "-m", "venv", str(dest / ".venv")], str(dest)),
                     run_step([venv_py, "-m", "pip", "install", "--upgrade", "pip", "django"], str(dest)),
                     run_step([venv_py, "-m", "django", "startproject", "config", str(dest)], str(dest)),
                     ("py", lambda log: (dest / "requirements.txt").write_text(
                         subprocess.run([venv_py, "-m", "pip", "freeze"], capture_output=True, text=True,
                                        creationflags=osutil.NO_WINDOW).stdout))]
        return task(label, steps + [register_step(name, lambda: str(dest), kind, port)], name)

    if action == "link":
        name = require(NEW_NAME_RE, p.get("name"), "site name")
        path = os.path.realpath(os.path.expanduser((p.get("path") or "").strip()))
        if not os.path.isdir(path):
            raise ValueError("That folder does not exist.")
        placement = p.get("placement") or "keep"
        if placement not in PLACEMENTS:
            raise ValueError("Unknown placement")
        dest = str(root / name)
        if placement != "keep" and os.path.realpath(dest) == path:
            placement = "keep"
        if placement != "keep" and os.path.lexists(dest):
            raise ValueError(f"{dest} already exists in the www folder — choose another site name.")
        if kind == "laravel" and not Path(path, "public", "index.php").is_file():
            raise ValueError("That folder has no public/index.php — pick a Laravel project root.")
        target = path if placement == "keep" else dest
        port = str(apps.allocate_port(used_ports()))
        steps = []
        if MANAGED:
            if placement != "keep":
                steps.append(run_step([CLI, "adopt", placement, path, name]))
            if kind != "laravel":
                steps.append(run_step([CLI, "link-app", name, target, kind, port, domain()]))
            else:
                steps.append(run_step([CLI, "link", name, target, php(), domain()]))
        else:
            if placement != "keep":
                steps.append(place_project(path, dest, placement))
            steps.append(register_step(name, lambda: target, kind, port))
        return task(f"Link {name}", steps, name)

    if action == "clone":
        name = require(NEW_NAME_RE, p.get("name"), "site name")
        repo = require(REPO_RE, p.get("repo"), "repository URL")
        port = str(apps.allocate_port(used_ports()))
        if MANAGED:
            if (p.get("token") or "").strip():
                write_git_token(p["token"].strip())
            return task(f"Clone {name}", [run_step([CLI, "git-clone", name, repo, php(), "", domain(), port])], name)
        dest = root / name
        if dest.exists():
            raise ValueError(f"{dest} already exists")
        root.mkdir(parents=True, exist_ok=True)
        url = repo
        token = (p.get("token") or "").strip()
        if token and url.startswith("https://"):
            url = "https://" + "x-access-token:" + token + "@" + url[len("https://"):]
        return task(f"Clone {name}", [run_step([tool("git"), "clone", "--progress", url, name], str(root)),
                                      register_step(name, lambda: str(dest), "", port)], name)

    if action in ("app-install", "app-build", "app-script", "manage"):
        site = find_site(require(NAME_RE, p.get("name"), "site name"))
        path = site["path"]
        if site["type"] == "django":
            py = apps.venv_python(path)
            if action == "app-install":
                if not Path(path, "requirements.txt").is_file():
                    raise ValueError("No requirements.txt in this project")
                return task(f"pip install · {site['name']}", [run_step([py, "-m", "pip", "install", "-r", "requirements.txt"], path)], site["name"])
            if action == "manage":
                args = shlex.split(p.get("args") or "")
                if not args:
                    raise ValueError("Type a manage.py command, e.g. migrate")
                return task(f"manage.py {args[0]} · {site['name']}", [run_step([py, "manage.py", *args], path)], site["name"])
            raise ValueError("Not available for Django projects")
        if site["type"] == "laravel":
            raise ValueError("Not available for Laravel projects")
        pm = apps.package_manager(path)
        if action == "app-install":
            argv = [pm, "install"]
        elif action == "app-build":
            argv = [pm, "run", "build"]
        elif action == "app-script":
            script = (p.get("script") or "").strip()
            if script not in apps.scripts(path):
                raise ValueError(f"package.json has no script called {script!r}")
            argv = [pm, "run", script]
        else:
            raise ValueError("manage.py is only for Django projects")
        return task(f"{' '.join(argv)} · {site['name']}", [node_step(argv, path)], site["name"])

    if action in ("unlink", "delete") and not MANAGED:
        name = require(NAME_RE, p.get("name"), "site name")
        site = find_site(name)

        def remove(log):
            if site.get("running"):
                PROCESSES.stop(name, site["path"])
            if action == "delete":
                target = os.path.realpath(site["path"])
                if target in (os.path.realpath(str(HOME)), os.path.realpath(str(sites_dir())), os.path.abspath(os.sep)):
                    raise TaskError(f"Refusing to delete {target}")
                if os.path.islink(site["path"]):
                    os.unlink(site["path"])
                elif os.path.isdir(target):
                    log(f"Deleting {target}\n")
                    shutil.rmtree(target)
            (REGISTRY_DIR / f"{name}.env").unlink(missing_ok=True)
            log(f"{'Deleted' if action == 'delete' else 'Unlinked'} {name}.\n")
        return task(f"{action.capitalize()} {name}", [("py", remove)], name)

    if not MANAGED and action in ("repair", "secure", "diagnose", "worker-setup", "worker", "reverb", "service", "services"):
        raise ValueError("Not available on this system — on macOS and Windows each site runs its own server.")

    if action in ("repair", "secure", "unlink", "delete", "diagnose", "worker-setup"):
        name = require(NAME_RE, p.get("name"), "site name")
        if action in ("unlink", "delete"):
            site = next((s for s in list_sites() if s["name"] == name), None)
            if site and site.get("running"):
                PROCESSES.stop(name, site["path"])  # free the port and the folder first
        argv = [CLI, action, name]
        if action in ("repair", "worker-setup") and php(optional=True):
            argv.append(php())
        return task(f"{action.replace('-', ' ').capitalize()} {name}", [run_step(argv)], name)

    if action == "worker":
        name = require(NAME_RE, p.get("name"), "site name")
        op = require(re.compile(r"start|stop|restart"), p.get("op"), "worker action")
        return task(f"{op.capitalize()} worker · {name}", [run_step([CLI, "worker", op, name])], name)

    if action == "reverb":
        name = require(NAME_RE, p.get("name"), "site name")
        op = require(re.compile(r"start|stop|restart|status|log"), p.get("op"), "reverb action")
        return task(f"{op.capitalize()} Reverb · {name}", [run_step([CLI, "reverb", op, name])], name)

    if action == "service":
        unit = require(UNIT_RE, p.get("unit"), "service")
        op = require(re.compile(r"start|stop|restart"), p.get("op"), "service action")
        return task(f"{op.capitalize()} {unit}", [run_step([CLI, "service", op, unit])])

    if action == "services":
        op = require(re.compile(r"start|stop"), p.get("op"), "action")
        return task(f"{op.capitalize()} all services", [run_step([CLI, op])])

    if action == "git":
        site = find_site(require(NAME_RE, p.get("name"), "site name"))
        op = require(re.compile(r"fetch|pull|push"), p.get("op"), "git action")
        argv = [CLI, f"git-{op}", site["path"]] if MANAGED else [tool("git"), op, *(["--ff-only"] if op == "pull" else [])]
        return task(f"Git {op} · {site['name']}", [run_step(argv, None if MANAGED else site["path"])], site["name"])

    if action in ("artisan", "composer"):
        site = find_site(require(NAME_RE, p.get("name"), "site name"))
        args = shlex.split(p.get("args") or "")
        binary = php_binary(site["php"])
        if action == "artisan":
            if not args:
                raise ValueError("Type an artisan command, e.g. migrate")
            argv = [binary, "artisan", *args]
        else:
            composer = shutil.which("composer")
            if not composer:
                raise ValueError("composer is not installed")
            # composer is a PHP script on Linux/macOS (run it with the site's PHP); a .bat on Windows.
            argv = [composer, *(args or ["install"])] if IS_WINDOWS else [binary, composer, *(args or ["install"])]
        return task(f"{action} {' '.join(args) or 'install'} · {site['name']}", [run_step(argv, site["path"])], site["name"])

    raise ValueError(f"Unknown action: {action}")


# ── environment variables (.env) ─────────────────────────────────────────────

def env_types():
    try:
        return json.loads(ENV_TYPES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def set_env_type(scope, key, secret):
    data = env_types()
    entry = data.setdefault(scope, {})
    entry[key] = bool(secret)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    ENV_TYPES_FILE.write_text(json.dumps(data, indent=1), encoding="utf-8")


def env_payload(text, exists, files, current, scope, example_text=None):
    """What the Environment editor shows: variables, their kind, and keys .env.example has but this file lacks."""
    overrides = env_types().get(scope, {})
    items = envfile.parse(text) if exists else []
    keys = {i["key"] for i in items}
    variables = [{"key": i["key"], "value": i["value"],
                  "secret": overrides.get(i["key"], envfile.looks_secret(i["key"]))} for i in items]
    missing = []
    if example_text:
        example = envfile.parse(example_text)
        missing = [{"key": i["key"], "value": i["value"]} for i in example if i["key"] not in keys]
    return {"file": current, "files": files, "exists": exists, "variables": variables, "missing": missing,
            "hash": envfile.digest(text if exists else ""), "scope": scope}


def local_env_files(path):
    names = [n for n in envfile.ENV_FILES if (Path(path) / n).is_file()]
    for extra in sorted(p.name for p in Path(path).glob(".env.*")):
        if extra not in names and extra not in (".env.example", ".env.sample", ".env.dist") and not extra.endswith((".bak", "~")):
            names.append(extra)
    return names or [".env"]


def env_file_name(name):
    name = (name or ".env").strip()
    if not re.fullmatch(r"\.env(\.[A-Za-z0-9_.-]+)?", name) or name in (".env.example",):
        raise ValueError("Pick an .env file")
    return name


def read_local_env(site_name, file_name=""):
    site = find_site(require(NAME_RE, site_name, "site name"))
    path = Path(site["path"])
    files = local_env_files(path)
    current = env_file_name(file_name or files[0])
    target = path / current
    exists = target.is_file()
    text = target.read_text(encoding="utf-8", errors="replace") if exists else ""
    example = None
    for candidate in (".env.example", ".env.sample", ".env.dist"):
        if (path / candidate).is_file():
            example = (path / candidate).read_text(encoding="utf-8", errors="replace")
            break
    payload = env_payload(text, exists, files, current, f"local:{site['path']}", example)
    payload["type"] = site["type"]
    payload["config_cached"] = (path / "bootstrap" / "cache" / "config.php").is_file()
    payload["running"] = bool(site.get("running"))
    return payload


def write_local_env(site_name, file_name, changes, base_hash):
    site = find_site(require(NAME_RE, site_name, "site name"))
    target = Path(site["path"]) / env_file_name(file_name)
    text = target.read_text(encoding="utf-8", errors="replace") if target.is_file() else ""
    if base_hash and envfile.digest(text) != base_hash:
        raise ValueError("The file changed on disk since you opened it. Reload to see the latest values.")
    new_text = envfile.apply(text, envfile.validate_changes(changes))
    tmp = target.with_name(target.name + ".ld-tmp")
    tmp.write_text(new_text, encoding="utf-8")
    if target.exists() and not IS_WINDOWS:
        os.chmod(tmp, target.stat().st_mode & 0o777)
    os.replace(tmp, target)
    return read_local_env(site_name, target.name)
