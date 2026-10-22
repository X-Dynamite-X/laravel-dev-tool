"""Everything the interface can ask for. The window (GTK on Linux, the system
web view on macOS/Windows) only carries messages: see shell_gtk.py and
shell_webview.py. Every api_* method here is callable from app.js.
"""

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import apps
import envfile
import osutil
import sites
from database import DatabaseManager, DBError, friendly_error, spec_from_env
from remote import Remote, RemoteError
from sites import BASE_DIR, CONFIG_DIR, NAME_RE, PROCESSES, UI_DIR, require
from tasks import TaskRunner

# Called on the UI thread: they start tasks or touch UI state.
MAIN_THREAD = ("run", "cancel", "save")
# Answer later, after a native file dialog: api_x(params, done).
DIALOGS = ("pick_folder", "pick_file", "server_download", "server_upload", "db_export", "db_import", "db_pick_sqlite")


class Backend:
    def __init__(self, shell):
        """shell provides: post(fn, *args), eval_js(script), choose(kind, title, done, ...),
        refresh_tray(), notify(title, body, task_id), is_active(), has_tray."""
        self.shell = shell
        self.prefs = sites.load_prefs()
        self.runner = TaskRunner(self.emit, shell.post, {"LARAVEL_DEV_BASE_DIR": str(BASE_DIR), "LARAVEL_DEV_GUI": "1"})
        self.remote = Remote(CONFIG_DIR, UI_DIR, lambda event: shell.post(self.emit, event))
        self.db = DatabaseManager(CONFIG_DIR, self.remote, self.db_auto_connections)
        self.workers = ThreadPoolExecutor(max_workers=6, thread_name_prefix="ld-api")
        self._auto_cache = (0.0, [])

    # ── bridge ──────────────────────────────────────────────
    def emit(self, event):
        self.shell.eval_js(f"window.LD && window.LD.onEvent({json.dumps(event, default=str)})")
        if event.get("done"):
            self.on_task_done(event["task"])
        return False

    def on_task_done(self, task):
        if task.get("site") or task["title"].endswith("services"):
            self.shell.refresh_tray()
        if not self.shell.is_active():
            body = {"success": "Finished successfully.", "cancelled": "Cancelled."}.get(task["status"], "Failed — open Laravel Dev for details.")
            self.shell.notify(task["title"], body, task["id"])

    def handle(self, raw):
        """Entry point for a message from app.js: {"id", "method", "params"}."""
        try:
            message = json.loads(raw)
            call_id, method, params = message["id"], message["method"], message.get("params") or {}
        except (ValueError, KeyError, TypeError):
            return

        def reply(payload):
            self.shell.eval_js(f"window.LD && window.LD.resolve({json.dumps(call_id)}, {json.dumps(payload, default=str)})")
            return False

        def fail(exc):
            if isinstance(exc, (ValueError, DBError, RemoteError, OSError)):
                return {"ok": False, "error": str(exc) or exc.__class__.__name__}
            return {"ok": False, "error": friendly_error(exc)}

        handler = getattr(self, f"api_{method}", None)
        if handler is None:
            reply({"ok": False, "error": f"Unknown method {method}"})
            return

        if method in DIALOGS:
            try:
                handler(params, lambda data: self.shell.post(reply, {"ok": True, "data": data}))
            except Exception as exc:  # noqa: BLE001 — surfaced to the UI
                reply(fail(exc))
            return

        if method in MAIN_THREAD:
            try:
                reply({"ok": True, "data": handler(params)})
            except Exception as exc:  # noqa: BLE001
                reply(fail(exc))
            return

        def work():
            try:
                payload = {"ok": True, "data": handler(params)}
            except Exception as exc:  # noqa: BLE001
                payload = fail(exc)
            self.shell.post(reply, payload)

        self.workers.submit(work)

    def start_action(self, action, params):
        if action.startswith("remote-"):
            title, argv, env, data = self.remote.build_task(action, params)
            return self.runner.start(title, argv, env_extra=env, stdin_data=data).summary()
        spec = sites.build_action(action, params)
        return self.runner.start_steps(spec["title"], spec["steps"], spec["site"]).summary()

    def shutdown(self):
        for task in self.runner.running():
            self.runner.cancel(task.id)
        for site in sites.list_sites():  # dev servers belong to the app's session
            if site.get("running"):
                PROCESSES.stop(site["name"], site["path"])
        self.db.close_all()
        if not self.remote.mux:
            self.remote.disconnect_all()
        self.workers.shutdown(wait=False, cancel_futures=True)

    # ── app ─────────────────────────────────────────────────
    def api_init(self, _p):
        return {
            "version": (BASE_DIR / "VERSION").read_text().strip() if (BASE_DIR / "VERSION").is_file() else "",
            "home": str(osutil.HOME),
            "platform": osutil.PLATFORM,
            "mode": sites.MODE,
            "sep": os.sep,
            "settings": sites.load_settings(),
            "config_dir": str(CONFIG_DIR).replace(str(osutil.HOME), "~", 1),
            "prefs": self.prefs,
            "php_versions": sites.php_versions(),
            "editors": osutil.detect_editors(),
            "tray": self.shell.has_tray,
            "sites": sites.list_sites(),
            "services": sites.list_services(),
            "tasks": [t.summary() for t in self.runner.tasks.values()],
        }

    def api_sites(self, _p):
        return sites.list_sites()

    def api_site(self, p):
        return sites.site_details(require(NAME_RE, p.get("name"), "site name"))

    def api_services(self, _p):
        return sites.list_services()

    def api_tools(self, _p):
        return sites.list_tools()

    def api_log(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        log = sites.tail_file(os.path.join(site["path"], "storage", "logs", "laravel.log"))
        return {"text": log if log is not None else "", "exists": log is not None}

    def api_clear_log(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        log = Path(site["path"], "storage", "logs", "laravel.log")
        if log.is_file():
            log.write_text("")
        return True

    def api_open(self, p):
        target = p.get("target")
        if target == "url":
            url = p.get("url", "")
            if not re.match(r"^https?://", url):
                raise ValueError("Only http(s) links can be opened")
            return osutil.open_path(url)
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        path = site["path"]
        if target == "browser":
            if not site.get("url"):
                raise ValueError("Start the site first — it gets its address when it runs.")
            return osutil.open_path(site["url"])
        if target == "folder":
            return osutil.open_path(path)
        if target in ("editor", "env"):
            return osutil.open_in_editor(os.path.join(path, ".env") if target == "env" else path, self.prefs.get("editor", ""))
        if target == "terminal":
            return osutil.open_terminal(cwd=path)
        raise ValueError(f"Unknown target: {target}")

    def api_run(self, p):
        return self.start_action(p.get("action"), p.get("params") or {})

    def api_cancel(self, p):
        self.runner.cancel(p.get("id"))
        return True

    def api_pick_folder(self, p, done):
        start = os.path.expanduser(p.get("current") or "")
        while start and not os.path.isdir(start):
            parent = os.path.dirname(start)
            start = "" if parent == start else parent
        self.shell.choose("folder", p.get("title") or "Choose a folder", lambda paths: done(paths[0] if paths else ""),
                          start=start or str(osutil.HOME))

    def api_pick_file(self, p, done):
        self.shell.choose("open", p.get("title") or "Choose a file", lambda paths: done(paths[0] if paths else ""),
                          start=os.path.expanduser(p.get("current") or str(osutil.HOME)))

    def api_detect(self, p):
        path = os.path.realpath(os.path.expanduser(p.get("path") or ""))
        return apps.detect_type(path) if os.path.isdir(path) else ""

    def api_save(self, p):
        settings = p.get("settings") or {}
        updates = {}
        if "LARAVEL_SITES_DIR" in settings:
            folder = os.path.expanduser(settings["LARAVEL_SITES_DIR"].strip())
            if not osutil.is_abs(folder):
                raise ValueError("The www folder must be an absolute path")
            updates["LARAVEL_SITES_DIR"] = updates["SITES_DIR"] = folder
        if settings.get("DB_TYPE", "mysql") not in ("mysql", "mariadb", "pgsql", "sqlite"):
            raise ValueError("Unsupported database type")
        if settings.get("DB_PORT") and not str(settings["DB_PORT"]).isdigit():
            raise ValueError("Database port must be a number")
        for key in ("DB_TYPE", "DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD"):
            if key in settings:
                updates[key] = str(settings[key]).strip() if key != "DB_PASSWORD" else str(settings[key])
        if updates:
            sites.save_settings(updates)
            self._auto_cache = (0.0, [])
            self.db.close_connection("local")

        prefs = p.get("prefs")
        if prefs is not None:
            self.prefs.update({k: prefs[k] for k in (*sites.DEFAULT_PREFS, "autostart") if k in prefs})
            sites.save_prefs(self.prefs)
            self.prefs = sites.load_prefs()
        return {"settings": sites.load_settings(), "prefs": self.prefs}

    # ── apps (own server process) ───────────────────────────
    def _app_site(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        if not site.get("process") or not site["linked"]:
            raise ValueError("Only linked sites that run their own server can be started here")
        if not site.get("port"):
            raise ValueError("No port recorded for this app — unlink it and link it again")
        return site

    def _start(self, site):
        PROCESSES.start(site["name"], site["path"], site["command"], site["port"], site["type"], sites.php_binary(site.get("php")))

    def api_app_start(self, p):
        self._start(self._app_site(p))
        self.shell.refresh_tray()
        return True

    def api_app_stop(self, p):
        site = self._app_site(p)
        PROCESSES.stop(site["name"], site["path"])
        self.shell.refresh_tray()
        return True

    def api_app_restart(self, p):
        site = self._app_site(p)
        PROCESSES.stop(site["name"], site["path"])
        self._start(site)
        return True

    def api_app_log(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        text = PROCESSES.log(site["name"])
        return {"text": text or "", "exists": text is not None}

    def api_app_config(self, p):
        site = self._app_site(p)
        mode = p.get("mode") if p.get("mode") in ("dev", "prod") else site["mode"]
        command = (p.get("command") or "").strip()
        if "\n" in command or len(command) > 500:
            raise ValueError("Invalid command")
        default = apps.default_command(site["type"], mode, site["path"])
        sites.update_record(site["name"], {"RUN_MODE": mode, "RUN_COMMAND": "" if command in ("", default) else command})
        return True

    # ── environment variables ───────────────────────────────
    def api_env_read(self, p):
        if p.get("server"):
            return self._server_env(p)
        return sites.read_local_env(p.get("name"), p.get("file") or "")

    def api_env_save(self, p):
        if p.get("server"):
            return self._server_env(p, save=True)
        return sites.write_local_env(p.get("name"), p.get("file"), p.get("changes") or {}, p.get("hash") or "")

    def api_env_type(self, p):
        key = (p.get("key") or "").strip()
        if not envfile.KEY_RE.fullmatch(key) or not p.get("scope"):
            raise ValueError("Invalid variable")
        sites.set_env_type(str(p["scope"])[:500], key, bool(p.get("secret")))
        return True

    def api_env_parse(self, p):
        text = str(p.get("text") or "")
        if len(text) > 1_000_000:
            raise ValueError("That is too much text to import")
        return [{"key": i["key"], "value": i["value"]} for i in envfile.parse(text)]

    def _server_env(self, p, save=False):
        server_id, project = p.get("server", ""), (p.get("path") or "").rstrip("/")
        if not project.startswith("/"):
            raise ValueError("Invalid project path")
        name = sites.env_file_name(p.get("file") or ".env")
        files, text, example = self.remote.read_env(server_id, project, name)
        if save:
            if p.get("hash") and envfile.digest(text or "") != p["hash"]:
                raise ValueError("The file changed on the server since you opened it. Reload to see the latest values.")
            new_text = envfile.apply(text or "", envfile.validate_changes(p.get("changes") or {}))
            self.remote.write_env(server_id, f"{project}/{name}", new_text)
            files, text, example = self.remote.read_env(server_id, project, name)
        payload = sites.env_payload(text or "", text is not None, files or [".env"], name, f"server:{server_id}:{project}", example)
        payload["remote"] = True
        return payload

    # ── remote servers ──────────────────────────────────────
    def api_servers(self, _p):
        return {"servers": self.remote.list(), "ssh_hosts": self.remote.ssh_config_hosts(), "mux": self.remote.mux}

    def api_server_save(self, p):
        return self.remote.upsert(p)

    def api_server_remove(self, p):
        return self.remote.remove(p.get("id", ""))

    def api_server_info(self, p):
        return self.remote.info(p.get("id", ""))

    def api_server_disconnect(self, p):
        for spec in list(self.db.ephemeral.values()):
            if spec.get("server") == p.get("id"):
                self.db.close_connection(spec["id"])
        return self.remote.disconnect(p.get("id", ""))

    def api_server_sites(self, p):
        return self.remote.sites(p.get("id", ""))

    def api_server_ls(self, p):
        return self.remote.list_dir(p.get("id", ""), p.get("path") or "~", bool(p.get("hidden")))

    def api_server_log(self, p):
        return self.remote.tail_log(p.get("id", ""), p.get("path", ""), p.get("type") or "laravel",
                                    p.get("pm2") if p.get("pm2") is not None else "", p.get("unit") or "")

    def api_server_file_op(self, p):
        return self.remote.file_op(p.get("id", ""), p.get("op"), p.get("path", ""), p.get("target", ""))

    def api_server_edit(self, p):
        local = self.remote.fetch_for_edit(p.get("id", ""), p.get("path", ""))
        return osutil.open_in_editor(local, self.prefs.get("editor", ""))

    def api_server_sudo(self, p):
        return self.remote.verify_sudo(p.get("id", ""), p.get("password") or "")

    def api_server_terminal(self, p):
        return osutil.open_terminal(command=self.remote.terminal_argv(p.get("id", ""), p.get("path", "")))

    def _transfer(self, label, work):
        def run():
            try:
                work()
                self.shell.post(self.emit, {"type": "transfer", "ok": True, "label": label})
            except (RemoteError, OSError) as exc:
                self.shell.post(self.emit, {"type": "transfer", "ok": False, "label": label, "error": str(exc)})
        threading.Thread(target=run, daemon=True).start()

    def api_server_download(self, p, done):
        server_id, remote_path, is_dir = p.get("id", ""), p.get("path", ""), bool(p.get("dir"))
        name = os.path.basename(remote_path.rstrip("/")) + (".tar.gz" if is_dir else "")

        def chosen(paths):
            if paths:
                self._transfer(f"Downloaded {name}", lambda: self.remote.download(server_id, remote_path, is_dir, paths[0]))
            done(bool(paths))

        self.shell.choose("save", "Save download", chosen, start=osutil.downloads_dir(), name=name, accept="Save")

    def api_server_upload(self, p, done):
        server_id, remote_dir = p.get("id", ""), p.get("dir", "").rstrip("/")

        def chosen(files):
            if files:
                def work():
                    for local in files:
                        remote_path = f"{remote_dir}/{os.path.basename(local)}"
                        self.remote.upload_bytes(server_id, remote_path, Path(local).read_bytes(), overwrite=False)
                self._transfer(f"Uploaded {len(files)} file{'s' if len(files) > 1 else ''}", work)
            done(len(files))

        self.shell.choose("open", "Upload files", chosen, start=str(osutil.HOME), multiple=True, accept="Upload")

    # ── databases ───────────────────────────────────────────
    def db_auto_connections(self):
        """Connections that need no setup: the local server from Settings and each site's .env."""
        stamp, cached = self._auto_cache
        if time.time() - stamp < 15:
            return cached
        specs = []
        settings = sites.load_settings()
        if settings.get("DB_TYPE") in ("mysql", "mariadb", "pgsql"):
            specs.append({"id": "local", "name": "Local server", "driver": settings["DB_TYPE"],
                          "host": settings.get("DB_HOST") or "127.0.0.1", "port": settings.get("DB_PORT") or "",
                          "user": settings.get("DB_USER") or "", "password": settings.get("DB_PASSWORD") or "", "source": "local"})
        for site in sites.list_sites():
            if not site["linked"] or not site["exists"]:
                continue
            env = sites.parse_env_file(Path(site["path"]) / ".env")
            spec = spec_from_env(env, site["path"])
            if spec is None and site["type"] == "django" and (Path(site["path"]) / "db.sqlite3").is_file():
                spec = {"driver": "sqlite", "file": str(Path(site["path"]) / "db.sqlite3")}
            if spec is None:
                continue
            spec.update({"id": f"site:{site['name']}", "name": site["name"], "source": "site", "site": site["name"], "type": site["type"]})
            specs.append(spec)
        self._auto_cache = (time.time(), specs)
        return specs

    def api_db_connections(self, p):
        if p.get("refresh"):
            self._auto_cache = (0.0, [])
        return self.db.list()

    def api_db_save(self, p):
        return self.db.save(p)

    def api_db_remove(self, p):
        return self.db.remove(p.get("id", ""))

    def api_db_test(self, p):
        return self.db.test(p)

    def api_db_test_ssh(self, p):
        return self.db.test_ssh(p)

    def api_db_close(self, p):
        return self.db.close_connection(p.get("id", ""))

    def api_db_databases(self, p):
        return self.db.databases(p.get("conn", ""))

    def api_db_tables(self, p):
        return self.db.tables(p.get("conn", ""), p.get("database") or "")

    def api_db_structure(self, p):
        return self.db.structure(p.get("conn", ""), p.get("database") or "", p.get("table") or "")

    def api_db_hologram(self, p):
        return self.db.hologram(p.get("conn", ""), p.get("database") or "")

    def api_db_rows(self, p):
        return self.db.rows(p.get("conn", ""), p.get("database") or "", p.get("table") or "", page=p.get("page", 1),
                            limit=p.get("limit", 100), sort=p.get("sort") or "", direction=p.get("dir") or "ASC",
                            filters=p.get("filters") or [], search=p.get("search") or "", where=p.get("where") or "")

    def api_db_cell(self, p):
        return self.db.cell_value(p.get("conn", ""), p.get("database") or "", p.get("table") or "", p.get("key") or {}, p.get("column") or "")

    def api_db_apply(self, p):
        return self.db.apply(p.get("conn", ""), p.get("database") or "", p.get("table") or "", p.get("changes") or {})

    def api_db_query(self, p):
        return self.db.query(p.get("conn", ""), p.get("database") or "", p.get("sql") or "")

    def api_db_create_database(self, p):
        return self.db.create_database(p.get("conn", ""), (p.get("name") or "").strip(),
                                       p.get("charset") or "utf8mb4", p.get("collation") or "utf8mb4_unicode_ci")

    def api_db_drop_database(self, p):
        return self.db.drop_database(p.get("conn", ""), p.get("name") or "")

    def api_db_table_op(self, p):
        return self.db.table_op(p.get("conn", ""), p.get("database") or "", p.get("table") or "", p.get("op"), p.get("target") or "")

    def api_db_for_site(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        self._auto_cache = (0.0, [])
        for spec in self.db_auto_connections():
            if spec.get("site") == name:
                return {"conn": spec["id"], "database": spec.get("database") or ("main" if spec["driver"] == "sqlite" else "")}
        raise ValueError("No database settings found in this project's .env (DB_CONNECTION / DB_DATABASE or DATABASE_URL).")

    def api_server_db(self, p):
        """Open the database a server site uses, through an SSH tunnel."""
        server_id, project = p.get("id", ""), (p.get("path") or "").rstrip("/")
        if not project.startswith("/"):
            raise ValueError("Invalid project path")
        server = self.remote.get(server_id)
        _, text, _ = self.remote.read_env(server_id, project, ".env")
        spec = spec_from_env(envfile.to_dict(text or ""), project)
        if spec is None:
            raise ValueError("No database settings found in the server's .env (DB_CONNECTION / DATABASE_URL).")
        if spec["driver"] == "sqlite":
            raise ValueError("This site uses SQLite on the server — download the database file to open it.")
        conn_id = f"r{abs(hash((server_id, project))) % 10**10}"
        spec.update({"id": conn_id, "name": f"{os.path.basename(project)} · {server['name']}", "server": server_id,
                     "source": "server", "server_name": server["name"]})
        self.db.close_connection(conn_id)
        self.db.add_ephemeral(spec)
        return {"conn": conn_id, "database": spec.get("database") or ""}

    def _db_job(self, kind, label, work):
        def run():
            last = [0.0]

            def progress(count):
                if time.time() - last[0] > 0.5:
                    last[0] = time.time()
                    self.shell.post(self.emit, {"type": "db-progress", "kind": kind, "label": label, "count": count})
            try:
                count = work(progress)
                self.shell.post(self.emit, {"type": "db-job", "kind": kind, "ok": True, "label": label, "count": count})
            except Exception as exc:  # noqa: BLE001
                self.shell.post(self.emit, {"type": "db-job", "kind": kind, "ok": False, "label": label,
                                            "error": str(exc) if isinstance(exc, (DBError, OSError)) else friendly_error(exc)})
        threading.Thread(target=run, daemon=True).start()

    def api_db_export(self, p, done):
        conn, database, tables = p.get("conn", ""), p.get("database") or "", p.get("tables") or []
        fmt = p.get("format") if p.get("format") in ("sql", "csv", "json") else "sql"
        base = tables[0] if len(tables) == 1 else (database or "database")
        name = f"{re.sub(r'[^A-Za-z0-9_.-]+', '_', base)}-{time.strftime('%Y%m%d-%H%M')}.{fmt}"

        def chosen(paths):
            if paths:
                self._db_job("export", f"Exported {base}", lambda progress: self.db.export(conn, database, tables, fmt, paths[0], progress))
            done(bool(paths))

        self.shell.choose("save", "Export", chosen, start=osutil.downloads_dir(), name=name, accept="Export")

    def api_db_import(self, p, done):
        conn, database = p.get("conn", ""), p.get("database") or ""

        def chosen(paths):
            if paths:
                label = f"Imported {os.path.basename(paths[0])} into {database or 'database'}"
                self._db_job("import", label, lambda progress: self.db.import_sql(conn, database, paths[0], progress))
            done(bool(paths))

        self.shell.choose("open", "Import an .sql file", chosen, start=osutil.downloads_dir(), accept="Import")

    def api_db_pick_sqlite(self, p, done):
        self.shell.choose("open", "Choose a SQLite database", lambda paths: done(paths[0] if paths else ""),
                          start=os.path.expanduser(p.get("current") or str(osutil.HOME)))
