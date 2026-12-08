"""Everything the interface can ask for. The window (GTK on Linux, the system
web view on macOS/Windows) only carries messages: see shell_gtk.py and
shell_webview.py. Every api_* method here is callable from app.js.
"""

import base64
import datetime
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import api_client
import apps
import envfile
import laravel_dev
import osutil
import perf
import sites
import webhooks
import team_config
import ai_assistant
from database import DatabaseManager, DBError, friendly_error, spec_from_env
from remote import AUTH_MODES, HOST_RE, Remote, RemoteError, USER_RE
from sites import BASE_DIR, CONFIG_DIR, NAME_RE, PROCESSES, UI_DIR, require
from tasks import TaskError, TaskRunner
from vault import VaultManager, VaultError


XDEBUG_LAUNCH_CONFIG = {
    "name": "Listen for Xdebug (Laravel Dev)",
    "type": "php",
    "request": "launch",
    "port": 9003,
}


def _strip_jsonc(text: str) -> str:
    """Removes // and /* */ comments and trailing commas (VS Code's JSON-with-comments),
    leaving string contents untouched."""
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == '"':
                in_str = False
        elif c == '"':
            in_str = True
            out.append(c)
        elif text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        else:
            out.append(c)
        i += 1
    import re as _re
    return _re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def write_xdebug_launch_json(project_path: str) -> dict:
    """Adds the 'Listen for Xdebug' config to <project>/.vscode/launch.json (creating it if
    needed). VS Code only reads launch.json from the folder that is open, so it must live in
    the project being debugged."""
    path = Path(project_path) / ".vscode" / "launch.json"
    if path.is_file():
        raw = path.read_text(encoding="utf-8")
        try:
            data = json.loads(_strip_jsonc(raw))
        except ValueError as exc:
            return {"ok": False, "path": str(path), "error": f"Could not parse existing launch.json ({exc}). Add the config manually."}
        configs = data.setdefault("configurations", [])
        if any(c.get("type") == "php" and c.get("request") == "launch" and int(c.get("port") or 0) == 9003
               and not c.get("program") and not c.get("runtimeArgs") for c in configs if isinstance(c, dict)):
            return {"ok": True, "path": str(path), "created": False, "message": "launch.json already has an Xdebug listener on port 9003."}
        configs.insert(0, dict(XDEBUG_LAUNCH_CONFIG))
        backup = path.with_suffix(".json.bak")
        backup.write_text(raw, encoding="utf-8")
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return {"ok": True, "path": str(path), "created": False, "backup": str(backup),
                "message": "Added the Xdebug listener to the existing launch.json (comments were not kept; original saved as launch.json.bak)."}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": "0.2.0", "configurations": [XDEBUG_LAUNCH_CONFIG]}, indent=2) + "\n", encoding="utf-8")
    return {"ok": True, "path": str(path), "created": True, "message": "Created .vscode/launch.json."}
from cloudflare import CloudflareClient
from github import GitHubClient

NON_EMPTY_RE = re.compile(r"^.+$")
DUMPS_FORMAT = "tcp://127.0.0.1:9912"  # dumps.DUMPS_PORT

# Called on the UI thread: they start tasks or touch UI state.
MAIN_THREAD = ("run", "cancel", "save")
# Run in the network pool (see Backend.net_workers).
NETWORK_PREFIXES = ("gh_", "cf_", "dk_", "mcp_")
# Answer later, after a native file dialog: api_x(params, done).
DIALOGS = ("pick_folder", "pick_file", "server_download", "server_upload", "db_export", "db_import", "db_pick_sqlite",
           "site_preview_capture")


class Backend:
    def __init__(self, shell):
        """shell provides: post(fn, *args), eval_js(script), choose(kind, title, done, ...),
        refresh_tray(), notify(title, body, task_id), is_active(), has_tray."""
        self.shell = shell
        self.prefs = sites.load_prefs()
        self.runner = TaskRunner(self.emit, shell.post, {"LARAVEL_DEV_BASE_DIR": str(BASE_DIR), "LARAVEL_DEV_GUI": "1"})
        self.remote = Remote(CONFIG_DIR, UI_DIR, lambda event: shell.post(self.emit, event))
        self.vault = VaultManager(CONFIG_DIR)
        self.cf = CloudflareClient(CONFIG_DIR, vault=self.vault)
        self.gh = GitHubClient(CONFIG_DIR, vault=self.vault)
        self.ai_settings = ai_assistant.AISettings(CONFIG_DIR, self.vault, cloudflare_client=self.cf)
        import mcp_client as _mcp_client_mod
        import mcp_http as _mcp_http_mod
        import containers as _containers_mod
        self.mcp_client = _mcp_client_mod.McpClientManager(
            CONFIG_DIR,
            vault=self.vault,
            token_resolvers={
                "github_pat": lambda: self.gh.load_credentials().get("token") or "",
                "cloudflare_token": lambda: self.cf.load_credentials().get("token") or "",
            },
        )
        self.mcp_http = _mcp_http_mod.McpHttpServer(CONFIG_DIR, vault=self.vault, on_call=self.mcp_client._record_call)
        self.k8s_pf = _containers_mod.PortForwardManager()
        try:
            self.mcp_http.maybe_autostart()
        except Exception:
            pass
        self.db = DatabaseManager(CONFIG_DIR, self.remote, self.db_auto_connections, vault=self.vault)
        self.api_client = api_client.ApiClientStore(CONFIG_DIR / "api_client")
        self.workers = ThreadPoolExecutor(max_workers=6, thread_name_prefix="ld-api")
        # GitHub and Cloudflare calls wait on the network (and clones take minutes): in their
        # own pool a slow connection can't block the rest of the app.
        self.net_workers = ThreadPoolExecutor(max_workers=10, thread_name_prefix="ld-net")
        self._auto_cache = (0.0, [])
        self._watcher_stop = threading.Event()
        self._last_log_errors = {}
        self._last_failed_jobs = {}
        self._last_mail_count = None
        self._notified_perf_ids = set()
        self._watcher_thread = threading.Thread(target=self._notification_watcher, daemon=True, name="ld-notify-watcher")
        self._watcher_thread.start()
        import dumps
        self.dumps_server = dumps.get_dumps_server(lambda event: shell.post(self.emit, event))
        try:
            if any(DUMPS_FORMAT in (Path(s.get("path", "")) / ".env").read_text(errors="replace")
                   for s in sites.list_sites() if (Path(s.get("path", "")) / ".env").is_file()):
                self.dumps_server.start()
        except Exception:
            pass
        try:
            perf.ensure_udp_server(emit_fn=lambda event: shell.post(self.emit, event))
        except Exception:
            pass
        try:
            sites.start_uptime_monitor()
        except Exception:
            pass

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
            if not self.prefs.get("notify_task_fail", True) and task.get("status") in ("error", "success"):
                return
            body = {"success": "Finished successfully.", "cancelled": "Cancelled."}.get(task["status"], "Failed — open Laravel Dev for details.")
            self.shell.notify(task["title"], body, task["id"])

    def _notification_watcher(self):
        """Background thread monitoring logs, queue failed jobs, and mail for desktop notifications."""
        tick = 0
        while not self._watcher_stop.wait(30):
            tick += 1
            if self._watcher_stop.is_set():
                break
            try:
                # 1. Check today's log errors for linked Laravel sites every 30s
                if self.prefs.get("notify_log_errors", True):
                    for site in sites.list_sites():
                        if site.get("type") == "laravel" and site.get("linked") and site.get("exists"):
                            name = site["name"]
                            errs = site.get("log_errors_today", 0)
                            if name in self._last_log_errors:
                                prev = self._last_log_errors[name]
                                if errs > prev:
                                    diff = errs - prev
                                    self.shell.post(self.shell.notify,  # GTK calls belong on the main thread
                                        f"Laravel Error · {name}",
                                        f"{diff} new error(s) logged in laravel.log",
                                        f"log-err-{name}"
                                    )
                            self._last_log_errors[name] = errs

                # 2. Check Mailpit messages every 30s
                if self.prefs.get("notify_mail", True):
                    try:
                        import urllib.request
                        req = urllib.request.Request("http://127.0.0.1:8025/api/v1/messages?limit=1", headers={"Accept": "application/json"})
                        with urllib.request.urlopen(req, timeout=2.0) as resp:
                            if resp.status == 200:
                                data = json.loads(resp.read().decode("utf-8"))
                                total = data.get("total", 0)
                                if self._last_mail_count is not None and total > self._last_mail_count:
                                    diff = total - self._last_mail_count
                                    self.shell.post(self.shell.notify,
                                        "Mailpit · New Email",
                                        f"{diff} new message(s) captured in Mailpit",
                                        "mailpit-new"
                                    )
                                self._last_mail_count = total
                    except Exception:
                        pass

                # 3. Check queue failed jobs every 2 minutes (every 4 ticks)
                if tick % 4 == 0 and self.prefs.get("notify_failed_jobs", True):
                    for site in sites.list_sites():
                        if site.get("type") == "laravel" and site.get("linked") and site.get("exists") and (site.get("worker") or site.get("worker_configured")):
                            name = site["name"]
                            try:
                                q = laravel_dev.get_queue_status(site["path"], php_bin=sites.php_binary(site.get("php")))
                                fcount = q.get("failed_count", 0)
                                if name in self._last_failed_jobs:
                                    prev_f = self._last_failed_jobs[name]
                                    if fcount > prev_f:
                                        diff = fcount - prev_f
                                        self.shell.post(self.shell.notify,
                                            f"Queue Job Failed · {name}",
                                            f"{diff} queue job(s) failed execution",
                                            f"queue-fail-{name}"
                                        )
                                self._last_failed_jobs[name] = fcount
                            except Exception:
                                pass

                # 4. Check for new N+1 alerts or 5xx server errors every 30s
                if self.prefs.get("notify_perf_issues", True):
                    for site in sites.list_sites():
                        if not site.get("linked"):
                            continue
                        name = site["name"]
                        with perf._PERF_LOCK:
                            recent_reqs = list(perf._SITE_REQUESTS.get(name, []))[:5]
                        for r in recent_reqs:
                            req_id = r.get("id")
                            if req_id and req_id not in self._notified_perf_ids:
                                self._notified_perf_ids.add(req_id)
                                n1_alerts = r.get("insights", {}).get("n_plus_one", [])
                                if n1_alerts:
                                    self.shell.post(self.shell.notify,
                                        f"N+1 Query Alert · {name}",
                                        f"{len(n1_alerts)} potential N+1 bottleneck(s) in {r.get('uri', '/')}",
                                        f"perf-n1-{name}"
                                    )
                                elif r.get("status", 200) >= 500:
                                    self.shell.post(self.shell.notify,
                                        f"5xx Server Error · {name}",
                                        f"HTTP {r.get('status')} on {r.get('uri', '/')}",
                                        f"perf-5xx-{name}"
                                    )
            except Exception:
                pass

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

        pool = self.net_workers if method.startswith(NETWORK_PREFIXES) else self.workers
        pool.submit(work)

    def start_action(self, action, params):
        if action.startswith("remote-") or action.startswith("forge-"):
            title, argv, env, data = self.remote.build_task(action, params)
            site_name = params.get("site_name") or params.get("name") or params.get("domain")
            task = self.runner.start(title, argv, site=site_name, env_extra=env, stdin_data=data)
            if action in ("remote-deploy", "remote-rollback", "forge-deploy", "forge-rollback", "forge-universal-deploy", "forge-universal-rollback") and site_name:
                def on_task_finish(t):
                    try:
                        hist_status = "rolled_back" if t.code == 42 else t.status
                        hist_msg = (
                            "Health check failed; automatically rolled back to previous release."
                            if t.code == 42 else
                            (f"Exit code: {t.code}" if t.code != 0 else "Completed successfully")
                        )
                        laravel_dev.record_deploy_history(
                            CONFIG_DIR,
                            site_name,
                            action="rollback" if "rollback" in action else "deploy",
                            server_id=params.get("server", ""),
                            status=hist_status,
                            message=hist_msg,
                        )
                    except Exception:
                        pass
                task.on_done = on_task_finish
            return task.summary()
        spec = sites.build_action(action, params)
        return self.runner.start_steps(spec["title"], spec["steps"], spec["site"]).summary()

    def shutdown(self):
        self._watcher_stop.set()
        if hasattr(self, "dumps_server"):
            self.dumps_server.stop()
        if hasattr(self, "mcp_http"):
            self.mcp_http.stop(persist=False)
        if hasattr(self, "k8s_pf"):
            self.k8s_pf.stop_all()
        laravel_dev.stop_all_tinker()
        laravel_dev.stop_all_tunnels()
        for task in self.runner.running():
            self.runner.cancel(task.id)
        for site in sites.list_sites():  # dev servers belong to the app's session
            if site.get("running"):
                PROCESSES.stop(site["name"], site["path"])
        import vite_watcher
        vite_watcher.stop_all()
        self.db.close_all()
        if not self.remote.mux:
            self.remote.disconnect_all()
        self.workers.shutdown(wait=False, cancel_futures=True)
        self.net_workers.shutdown(wait=False, cancel_futures=True)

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
            "vault": self.vault.status(),
        }

    def api_version_check(self, p):
        force = bool(p.get("force"))
        curr = (BASE_DIR / "VERSION").read_text().strip() if (BASE_DIR / "VERSION").is_file() else "2.5.0"
        return sites.check_for_updates(CONFIG_DIR, curr, force=force)

    def api_sites(self, _p):
        return sites.list_sites()

    def api_site(self, p):
        return sites.site_details(require(NAME_RE, p.get("name"), "site name"))

    def api_site_services_get(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        import site_services
        return {"ok": True, "services": site_services.get_site_services(site["path"])}

    def api_site_services_set(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        category = str(p.get("category") or "").strip()
        option = str(p.get("option") or "").strip()
        db_name = p.get("database_name")
        import site_services
        return site_services.set_site_service(site["path"], category, option, database_name=db_name)

    def api_services(self, _p):
        return sites.list_services()

    def api_tools(self, _p):
        return sites.list_tools()

    def api_php_info(self, p):
        version = p.get("version") or (sites.php_versions()[0] if sites.php_versions() else "8.4")
        return sites.php_config_info(version)

    def api_php_installable(self, _p):
        return {"versions": sites.php_installable_list()}

    def api_node_versions(self, _p):
        code, out = sites.run_quiet([sites.CLI, "node-versions"])
        versions = [v.strip() for v in out.splitlines() if v.strip()] if code == 0 else []
        return {"versions": versions}

    def api_shim_status(self, _p):
        code, out = sites.run_quiet([sites.CLI, "shim", "status"])
        return {"status": out.strip() if code == 0 else "disabled"}

    def api_dns_status(self, _p):
        return sites.dns_status_info()

    def api_park_status(self, _p):
        return sites.park_status_info()

    def api_octane_status(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        return sites.octane_status_info(site_name)

    def api_octane_logs(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        return {"log": sites.octane_logs(site_name, int(p.get("lines") or 80))}

    def api_debug_write_launch_json(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return write_xdebug_launch_json(site["path"])

    def api_debug_session_status(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        return sites.debug_session_info(site_name)

    def api_team_config_status(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        details = sites.site_details(site_name)
        srv_map = {}
        for s in sites.list_services():
            active = s.get("status") == "active"
            unit = s.get("unit", "").lower()
            label = s.get("label", "").lower()
            if "mysql" in unit or "mariadb" in unit or "database" in label:
                srv_map["mysql"] = active
                srv_map["mariadb"] = active
            elif "postgres" in unit:
                srv_map["postgresql"] = active
                srv_map["pgsql"] = active
            elif "redis" in unit:
                srv_map["redis"] = active
            elif "mailpit" in unit:
                srv_map["mail"] = active
                srv_map["mailpit"] = active
            elif "meilisearch" in unit:
                srv_map["meilisearch"] = active
            elif "minio" in unit:
                srv_map["minio"] = active
        curr_env = {
            "php": details.get("php") or site.get("php", ""),
            "node": details.get("node_version") or details.get("node", ""),
            "services": srv_map,
        }
        return team_config.inspect_team_config(site["path"], curr_env)

    def api_workspaces_list(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        code, out = sites.run_quiet([sites.CLI, "workspace", "list", site_name])
        if code == 0 and out.strip():
            try:
                return {"workspaces": json.loads(out)}
            except Exception:
                pass
        return {"workspaces": []}

    def api_instances_list(self, _p):
        code, out = sites.run_quiet([sites.CLI, "instance", "list"])
        if code == 0 and out.strip():
            try:
                return {"instances": json.loads(out)}
            except Exception:
                pass
        return {"instances": []}

    def api_mcp_status(self, _p):
        import mcp_server
        resp = mcp_server.process_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        tools = resp.get("result", {}).get("tools", []) if isinstance(resp, dict) else []
        return {
            "ok": True,
            "cli": str(sites.CLI),
            "command": f"{sites.CLI} mcp",
            "tools": [{"name": t["name"], "description": t["description"]} for t in tools],
            "clients": mcp_server.client_configs(),
        }

    def api_agent_docs_write(self, p):
        import agent_cli
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return agent_cli.write_agent_instructions(site)

    def api_mcp_test(self, _p):
        import mcp_server
        return mcp_server.self_test(str(sites.CLI))

    def api_ai_settings(self, _p):
        return self.ai_settings.public()

    def api_ai_settings_save(self, p):
        """Saves what the page sends; a missing field keeps its stored value."""
        def opt(name):
            return str(p[name]) if p.get(name) is not None else None
        api_key = "" if p.get("clear_key") else (opt("api_key") or None)  # empty = keep the stored key
        try:
            return self.ai_settings.save(provider=opt("provider"), model=opt("model"), ollama_url=opt("ollama_url"),
                                         api_key=api_key, custom_url=opt("custom_url"))
        except VaultError as exc:
            raise ValueError(str(exc)) from exc

    def api_ai_models(self, p):
        """Models of a provider for the model picker (loaded with that provider's saved key)."""
        provider = str(p.get("provider") or "") or None
        try:
            cfg = self.ai_settings.call_config(provider)
        except ValueError as exc:  # vault locked
            return {"models": [], "error": str(exc), "live": False}
        return ai_assistant.list_models(cfg, refresh=bool(p.get("refresh")))

    def api_ai_test(self, p):
        try:
            cfg = self.ai_settings.call_config(str(p.get("provider") or "") or None)
        except ValueError as exc:
            return {"ok": False, "provider": str(p.get("provider") or ""), "error": str(exc)}
        label = ai_assistant.provider_label(cfg["provider"])
        started = time.monotonic()
        reply, err = ai_assistant.ask_llm("Reply with the single word: pong", cfg)
        if err:
            return {"ok": False, "provider": label, "error": err}
        return {"ok": True, "provider": label, "model": cfg.get("model") or ai_assistant.DEFAULT_MODELS.get(cfg["provider"], ""),
                "reply": (reply or "").strip()[:200], "ms": int((time.monotonic() - started) * 1000)}

    def api_ai_propose_fix(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        ai_cfg = self.ai_settings.call_config()
        return ai_assistant.propose_fix(
            project_path=site["path"],
            error_message=str(p.get("message") or ""),
            file_path=str(p.get("file") or ""),
            line=int(p.get("line") or 1),
            trace=str(p.get("trace") or ""),
            custom_prompt=str(p.get("prompt") or ""),
            ai_config=ai_cfg,
        )

    def api_ai_generate_diff(self, p):
        original = p.get("original") or ""
        new_text = p.get("new_text") or ""
        filename = p.get("filename") or "file"
        diff = ai_assistant.generate_diff(original, new_text, filename)
        return {"diff": diff}

    def _ai_file_root(self, p):
        """Project root a file edit/revert is confined to: the named site, or the registered
        project that contains the file. Raises when the file is outside every project."""
        site_name = p.get("name")
        if site_name:
            return sites.find_site(require(NAME_RE, site_name, "site name"))["path"]
        resolved = Path(str(p.get("file_path") or "").strip()).resolve()
        matched_root = next(
            (s["path"] for s in sites.list_sites() if s.get("path") and resolved.is_relative_to(Path(s["path"]).resolve())),
            None,
        )
        if not matched_root:
            raise ValueError("Target file must belong to a registered project.")
        return matched_root

    def api_ai_apply_changes(self, p):
        try:
            allowed_root = self._ai_file_root(p)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}
        file_path = str(p.get("file_path") or "").strip()
        new_content = p.get("new_content") or ""
        return ai_assistant.apply_file_changes(file_path, new_content, allowed_root=allowed_root)

    def api_ai_revert_changes(self, p):
        try:
            allowed_root = self._ai_file_root(p)
        except ValueError as exc:
            return {"success": False, "error": str(exc)}
        file_path = str(p.get("file_path") or "").strip()
        return ai_assistant.revert_file_changes(file_path, allowed_root=allowed_root)

    def api_webhooks_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        limit = int(p.get("limit") or 100)
        return {"webhooks": webhooks.list_webhooks(site["path"], limit=limit)}

    def api_webhooks_get(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        wh_id = str(p.get("id") or "").strip()
        data = webhooks.get_webhook(site["path"], wh_id)
        if not data:
            raise ValueError("Webhook not found")
        return {"webhook": data}

    def api_webhooks_clear(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        ok = webhooks.clear_webhooks(site["path"])
        return {"ok": ok}

    def api_webhooks_replay(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        wh_id = str(p.get("id") or "").strip()
        wh_data = webhooks.get_webhook(site["path"], wh_id) if wh_id else p.get("webhook")
        if not wh_data:
            raise ValueError("Webhook data required for replay")
        custom_body = p.get("custom_body")
        site_url = site.get("url") or f"http://{site['domain']}"
        res = webhooks.replay_webhook(site_url, wh_data, custom_body=custom_body)
        return res

    def api_webhooks_curl(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        wh_id = str(p.get("id") or "").strip()
        wh_data = webhooks.get_webhook(site["path"], wh_id) if wh_id else p.get("webhook")
        if not wh_data:
            raise ValueError("Webhook data required for cURL export")
        site_url = site.get("url") or f"http://{site['domain']}"
        cmd = webhooks.export_curl(wh_data, site_url=site_url)
        return {"curl": cmd}

    def api_webhooks_patterns(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return {"patterns": webhooks.get_patterns(site["path"])}

    def api_webhooks_save_patterns(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        patterns = p.get("patterns") or []
        ok = webhooks.save_patterns(site["path"], patterns)
        return {"ok": ok}

    def api_log(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        file_name = p.get("file") or "laravel.log"
        offset = int(p.get("offset", 0))
        inode = int(p.get("inode", 0))
        mode = p.get("mode") or "structured"
        return laravel_dev.parse_laravel_logs(
            site["path"],
            file_name=file_name,
            offset=offset,
            inode=inode,
            mode=mode,
        )

    def api_tinker(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        code = p.get("code") or ""
        return laravel_dev.run_tinker(site["path"], php_bin=php_bin, code=code, site_name=site["name"])

    def api_tinker_stop(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(name)
        killed = laravel_dev.stop_tinker(name) or laravel_dev.stop_tinker(site["path"])
        return {"ok": True, "stopped": killed}

    def api_mail(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.fetch_captured_mail(site["path"], site_name=site["name"])

    def api_mail_message(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        msg_id = p.get("id") or ""
        source = p.get("source") or "mailpit"
        return laravel_dev.fetch_mail_message(site["path"], msg_id, source=source)

    def api_mail_clear(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        ids = p.get("ids")
        return laravel_dev.clear_captured_mail(site["path"], site_name=site["name"], ids=ids)

    def api_queue_status(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        res = laravel_dev.get_queue_status(site["path"], php_bin=php_bin)
        res["worker_running"] = bool(site.get("worker"))
        details = sites.site_details(site["name"])
        dev_tools = details.get("dev_tools", {})
        res["dev_tools"] = dev_tools
        if dev_tools.get("horizon"):
            res["horizon_status"] = laravel_dev.check_horizon_status(site["path"], php_bin=php_bin)
        return res

    def api_queue_retry(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.retry_failed_job(site["path"], php_bin=php_bin, job_id=p.get("id", "all"))

    def api_queue_forget(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.forget_failed_job(site["path"], php_bin=php_bin, job_id=p.get("id", "all"))

    def api_queue_delete_pending(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.clear_pending_jobs(site["path"], php_bin=php_bin, job_id=p.get("id", "all"))

    def api_worker_log(self, p):
        return sites.worker_log(require(NAME_RE, p.get("name"), "site name"))

    def api_supervisor_programs(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return sites.list_supervisor_programs(site["name"])

    def api_supervisor_program_log(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        program = require(re.compile(r"^[a-zA-Z0-9_-]+$"), p.get("program"), "program name")
        log_name = f"laravel-dev-{site['name']}.log" if program == "worker" else f"laravel-dev-{site['name']}-{program}.log"
        log_file = Path.home() / ".local" / "log" / "laravel-dev" / log_name
        if not log_file.is_file():
            return {"exists": False, "text": ""}
        text = osutil.tail_file(log_file, lines=100)
        return {"exists": True, "text": text}

    def api_scheduler_log(self, p):
        return sites.scheduler_log(require(NAME_RE, p.get("name"), "site name"))

    def api_schedule_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_schedule_list(site["path"], php_bin=php_bin)

    def api_backup_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.list_backups(site["path"])

    def api_backup_estimate(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.estimate_backup(site["path"])

    def api_backup_delete(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.delete_backup(site["path"], filename=p.get("filename", ""))

    def api_backup_schedule_get(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.get_backup_schedule(site["name"])

    def api_backup_schedule_set(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        freq = str(p.get("frequency") or "off").strip()
        retention = int(p.get("retention") or 5)
        btype = str(p.get("type") or "full").strip()
        remote_id = str(p.get("remote") or "").strip()
        if freq not in ("off", "daily", "weekly") or btype not in ("full", "db", "storage") \
                or not re.fullmatch(r"[A-Za-z0-9._-]*", remote_id) or not 1 <= retention <= 999:
            raise ValueError("Invalid backup schedule")
        return laravel_dev.set_backup_schedule(site["name"], site["path"], frequency=freq, retention=retention, backup_type=btype, remote_id=remote_id)

    def api_backup_prune(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        keep = int(p.get("keep") or 5)
        return laravel_dev.prune_backups(site["path"], keep=keep)

    def api_site_routes(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        force = bool(p.get("force"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_routes(site["path"], php_bin=php_bin, force=force)

    def api_open_file(self, p):
        path = p.get("path")
        line = p.get("line")
        # The profiler reports callers relative to the project (app/Models/User.php).
        if path and not os.path.isabs(path) and p.get("name"):
            root = os.path.realpath(sites.find_site(require(NAME_RE, p.get("name"), "site name"))["path"])
            path = os.path.realpath(os.path.join(root, path))
            if not path.startswith(root + os.sep):
                raise ValueError("That file is outside the project")
        if not path or not os.path.exists(path):
            raise ValueError(f"File not found: {path}")
        return osutil.open_in_editor(path, self.prefs.get("editor", ""), line=line)

    def api_artisan_commands(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_artisan_commands(site["path"], php_bin=php_bin)

    def api_site_doctor(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.check_site_health(site["path"], php_bin=php_bin)

    def api_site_doctor_heal(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.heal_site(site["path"], php_bin=php_bin)

    def api_tests_discover(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        import test_runner
        return test_runner.discover_tests(site["path"])

    def api_tests_run(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        filter_q = str(p.get("filter") or "").strip()
        cov = bool(p.get("coverage", False))
        stop_on_fail = bool(p.get("stop_on_failure", False))
        import test_runner
        return test_runner.run_tests_enhanced(site["path"], php_bin=php_bin, filter_query=filter_q, coverage=cov, stop_on_failure=stop_on_fail)

    def api_package_audit(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        force = bool(p.get("force"))
        return laravel_dev.audit_packages(site["path"], php_bin=php_bin, force=force)

    def api_git_info(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return sites.git_extended_info(site["name"])

    def api_git_diff(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return sites.git_file_diff(site["name"], file_path=str(p.get("file") or "").strip())

    def api_dumps_list(self, p):
        return self.dumps_server.list_dumps(site_name=p.get("name", ""))

    def api_dumps_clear(self, _p):
        self.dumps_server.clear()
        return {"ok": True}

    def api_dumps_status(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        env_file = Path(site["path"]) / ".env"
        active = False
        if env_file.is_file():
            try:
                import envfile
                ed = envfile.to_dict(env_file.read_text(encoding="utf-8", errors="replace"))
                active = ed.get("VAR_DUMPER_FORMAT") == DUMPS_FORMAT
            except Exception:
                pass
        import dumps
        config_cached = (Path(site["path"]) / "bootstrap" / "cache" / "config.php").is_file()
        return {
            "server_running": self.dumps_server.running,
            "port": dumps.DUMPS_PORT,
            "site_active": active,
            "config_cached": config_cached,
            "count": len(self.dumps_server.list_dumps(site["name"])),
        }

    def api_dumps_toggle(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        enable = bool(p.get("enable"))
        env_file = Path(site["path"]) / ".env"
        if not env_file.is_file():
            return {"ok": False, "error": ".env file not found"}
        import dumps
        if enable and not self.dumps_server.running:
            started = self.dumps_server.start()
            if not started:
                return {
                    "ok": False,
                    "error": f"Could not bind to port {dumps.DUMPS_PORT}. Another process (such as php artisan dump-server) may be using it."
                }
        elif not enable:
            try:
                other_active = False
                for s in sites.list_sites():
                    if s["name"] != site["name"]:
                        ef = Path(s.get("path", "")) / ".env"
                        if ef.is_file() and DUMPS_FORMAT in ef.read_text(errors="replace"):
                            other_active = True
                            break
                if not other_active and self.dumps_server.running:
                    self.dumps_server.stop()
            except Exception:
                pass

        import envfile
        text = env_file.read_text(encoding="utf-8", errors="replace")
        changes = {"VAR_DUMPER_FORMAT": DUMPS_FORMAT if enable else None}
        if "VAR_DUMPER_SERVER" in envfile.to_dict(text):
            changes["VAR_DUMPER_SERVER"] = None
        env_file.write_text(envfile.apply(text, changes), encoding="utf-8")
        cached = (Path(site["path"]) / "bootstrap" / "cache" / "config.php").is_file()
        return {"ok": True, "server_running": self.dumps_server.running, "site_active": enable, "config_cached": cached}

    # ── Performance Monitor & Profiler (Phase 6) ─────────────────────────────

    def api_perf_status(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        profiler = perf.check_profiler_status(site["path"])
        log_file = Path(f"/var/log/nginx/laravel-dev/{site['name']}.json")
        fallback_log = CONFIG_DIR / "logs" / f"{site['name']}.json"
        return {
            "nginx_available": log_file.is_file() or fallback_log.is_file(),
            "profiler_installed": profiler["installed"],
            "profiler_active": profiler["active"],
            # Request traffic is universal; the SQL collector is currently a
            # Laravel adapter and needs the managed installer to add Composer
            # metadata safely.
            "profiler_supported": sites.MANAGED and site.get("type") == "laravel",
            "profiler_adapter": "laravel" if site.get("type") == "laravel" else "",
        }

    def api_perf_nginx(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        limit = max(1, min(int(p.get("limit") or 100), 500))
        filter_assets = bool(p.get("filter_assets", True))
        status = str(p.get("status") or "").strip()
        min_dur = float(p.get("min_duration_ms") or 0.0)
        search = str(p.get("search") or "").strip()
        return perf.get_nginx_requests(
            name, limit=limit, filter_assets=filter_assets,
            status_filter=status, min_duration_ms=min_dur, search=search
        )

    def api_perf_requests(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        limit = max(1, min(int(p.get("limit") or 50), 200))
        n_plus_one_only = bool(p.get("n_plus_one_only", False))
        route = str(p.get("route") or "").strip()
        return perf.get_profiled_requests(
            name, limit=limit, n_plus_one_only=n_plus_one_only, route=route
        )

    def api_perf_telescope(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        limit = max(1, min(int(p.get("limit") or 100), 500))
        category = str(p.get("category") or "requests").strip()
        search = str(p.get("search") or "").strip()
        status = str(p.get("status") or "").strip()
        min_dur = float(p.get("min_duration_ms") or 0.0)
        filter_assets = bool(p.get("filter_assets", True))
        return perf.get_telescope_feed(
            name, limit=limit, category=category, search=search,
            status_filter=status, min_duration_ms=min_dur, filter_assets=filter_assets
        )

    def api_perf_detail(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        req_id = str(p.get("id") or "").strip()
        return perf.get_request_detail(name, req_id)

    def api_perf_clear(self, p):
        name = require(NAME_RE, p.get("name"), "site name")
        return perf.clear_perf_data(name)

    def api_perf_profiler_toggle(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        enable = bool(p.get("enable", True))
        if site.get("type") != "laravel":
            raise ValueError("Detailed SQL profiling needs a framework adapter. This site still has universal request monitoring through Nginx.")
        if not sites.MANAGED:
            raise ValueError("Install the Laravel profiler from managed Linux mode. This site still has universal request monitoring when access logging is configured.")

        bin_path = sites.BASE_DIR / "bin" / "laravel-dev"
        cmd = [str(bin_path), "profiler", "enable" if enable else "disable", site["name"]]
        # composer needs far longer than run_quiet's 10s, and its errors go to stderr.
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            return {"ok": False, "message": "composer took longer than 10 minutes", "enabled": not enable}
        out = (proc.stdout + "\n" + proc.stderr).strip()
        return {"ok": proc.returncode == 0, "message": out[-2000:], "enabled": enable}

    def api_share_info(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.get_share_info(site["name"], domain=site.get("domain", ""), port=str(site.get("port") or ""))

    def api_tunnel_info(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.get_tunnel_status(site["name"])

    def api_tunnel_start(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        mode = p.get("mode", "quick")
        token = p.get("token", "")
        return laravel_dev.start_tunnel(site["name"], domain=site.get("domain", ""), port=str(site.get("port") or ""),
                                        mode=mode, token=token)

    def api_tunnel_stop(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return {"ok": laravel_dev.stop_tunnel(site["name"])}

    def api_tunnel_restart(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        mode = p.get("mode", "quick")
        token = p.get("token", "")
        return laravel_dev.restart_tunnel(site["name"], domain=site.get("domain", ""), port=str(site.get("port") or ""),
                                          mode=mode, token=token)

    def api_tunnel_logs(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        lines = int(p.get("lines", 100))
        return {"logs": laravel_dev.get_tunnel_logs(site["name"], lines=lines)}

    def api_tunnel_token(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        if "token" in p:
            token = p.get("token", "")
            return {"ok": laravel_dev.set_tunnel_token(site["name"], token), "token": token}
        return {"token": laravel_dev.get_tunnel_token(site["name"])}

    def api_tunnel_list(self, _p):
        return {"tunnels": laravel_dev.list_all_tunnels()}

    def api_deploy_target_get(self, p):
        return laravel_dev.get_deploy_target(CONFIG_DIR, require(NAME_RE, p.get("name"), "site name"))

    def api_deploy_target_save(self, p):
        return laravel_dev.save_deploy_target(CONFIG_DIR, require(NAME_RE, p.get("name"), "site name"),
                                              p.get("server", ""), p.get("path", ""), p.get("branch", "main"),
                                              server_php=p.get("server_php", ""))

    def api_vault_status(self, _p):
        return self.vault.status()

    def api_vault_set_key(self, p):
        return self.vault.set_master_key(
            p.get("password", ""),
            old_password=p.get("old_password"),
            migrator=self._rekey_all_secrets,
        )

    def api_vault_unlock(self, p):
        return self.vault.unlock(p.get("password", ""))

    def api_vault_lock(self, _p):
        return self.vault.lock()

    def api_vault_disable(self, p):
        return self.vault.disable_vault(
            p.get("password", ""),
            migrator=self._rekey_all_secrets,
        )

    def _rekey_all_secrets(self, old_key, new_key):
        self.db.rekey_secrets(old_key, new_key)
        self.ai_settings.rekey(old_key, new_key)
        self.cf.rekey_secrets(old_key, new_key)
        self.gh.rekey_secrets(old_key, new_key)
        if hasattr(self, "mcp_client"):
            self.mcp_client.rekey_secrets(old_key, new_key)
        if hasattr(self, "mcp_http"):
            self.mcp_http.rekey_secrets(old_key, new_key)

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
            if (
                not p.get("external")
                and re.match(r"^https?://(www\.|gist\.)?github\.com(/|$)", url, re.I)
                and hasattr(self.shell, "open_github_browser")
            ):
                self.shell.open_github_browser(url)
                return True
            return osutil.open_path(url)
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        path = site["path"]
        if target == "browser":
            if not site.get("url"):
                raise ValueError("Start the site first — it gets its address when it runs.")
            if site["name"] in (self.prefs.get("auto_dev_sites") or []):
                # Wait for Vite, so the first page doesn't load with missing assets.
                import vite_watcher
                if vite_watcher.has_dev_server(path):
                    res = vite_watcher.ensure_vite_running(path, wait=True, timeout=25)
                    osutil.open_path(site["url"])
                    if not res.get("ok") or not res.get("ready"):
                        raise ValueError(res.get("error") or "The site was opened, but its dev server is not ready yet. "
                                                             "See the Vite & Assets tab.")
                    return True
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

    # ── site previews ───────────────────────────────────────
    @staticmethod
    def _preview_path(name):
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "laravel-dev" / "previews"
        base.mkdir(mode=0o700, parents=True, exist_ok=True)
        return base / f"{name}.png"

    def api_site_previews(self, _p):
        """Saved previews as {site: data URI}; supported says whether this window can take new ones."""
        out = {}
        for site in sites.list_sites():
            path = self._preview_path(site["name"])
            if path.is_file():
                out[site["name"]] = "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")
        return {"supported": hasattr(self.shell, "capture_page"), "previews": out}

    def api_site_preview_capture(self, p, done):
        site = sites.find_site(str(p.get("name") or ""))
        if not hasattr(self.shell, "capture_page"):
            raise ValueError("Previews need the GTK window.")
        path = self._preview_path(site["name"])

        def finished(error):
            if error or not path.is_file():
                done({"ok": False, "error": error or "No picture was taken."})
            else:
                done({"ok": True, "image": "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")})

        self.shell.capture_page(site["url"], path, finished)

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
        self.shell.refresh_tray()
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

    def api_ssh_environment(self, _p):
        return self.remote.discover_ssh_environment()

    def api_server_test(self, p):
        host = (p.get("host") or "").strip()
        if p.get("id") and not host:
            return self.remote.test_connection(p["id"])
        user = (p.get("user") or "").strip()
        port = str(p.get("port") if p.get("port") is not None else "").strip()
        key = os.path.expanduser((p.get("key") or "").strip())
        auth_mode = (p.get("auth_mode") or "auto").strip().lower()
        if not HOST_RE.fullmatch(host):
            raise RemoteError("Enter a valid host, IP or ~/.ssh/config alias")
        if user and not USER_RE.fullmatch(user):
            raise RemoteError("Invalid SSH username")
        if port and (not port.isdigit() or not 0 < int(port) < 65536):
            raise RemoteError("Port must be between 1 and 65535")
        if key and not Path(key).is_file():
            raise RemoteError("Identity file not found")
        if auth_mode not in AUTH_MODES:
            raise RemoteError("Invalid authentication mode")
        return self.remote.test_connection({
            "id": p.get("id") or "adhoc_server_test",
            "host": host,
            "user": user,
            "port": port,
            "key": key,
            "auth_mode": auth_mode,
        })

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

    def api_forge_provision_status(self, p):
        import forge
        return {"ok": True, "status": forge.get_provision_status(self.remote, p.get("server", ""))}

    def api_forge_list_releases(self, p):
        import forge
        return {"ok": True, **forge.list_releases(self.remote, p.get("server", ""), p.get("path", ""))}

    def api_forge_deploy_key(self, p):
        server_id = p.get("server", "")
        domain = p.get("domain", "")
        github_repo = p.get("github_repo", "")
        server = self.remote.get(server_id)
        key_name = f"ld_{domain.replace('.', '_')}"
        script = f"""
mkdir -p ~/.ssh && chmod 700 ~/.ssh
KEY_FILE="$HOME/.ssh/{key_name}"
if [ ! -f "$KEY_FILE" ]; then
  ssh-keygen -t ed25519 -N "" -f "$KEY_FILE" -C "laravel-dev-{domain}" >/dev/null
fi
if [ -n "{domain}" ] && ! grep -q "Host gh-{domain}" ~/.ssh/config 2>/dev/null; then
  cat << 'EOF' >> ~/.ssh/config

Host gh-{domain}
  HostName github.com
  User git
  IdentityFile ~/.ssh/{key_name}
  IdentitiesOnly yes
  StrictHostKeyChecking accept-new
EOF
  chmod 600 ~/.ssh/config
fi
cat "$KEY_FILE.pub"
"""
        code, pubkey, err = self.remote.run(server, script)
        if code != 0 or not pubkey.strip():
            return {"ok": False, "error": f"Failed to generate deploy key: {err}"}
        pubkey = pubkey.strip()
        gh_res = None
        if github_repo and "/" in github_repo:
            owner, repo = github_repo.split("/", 1)
            gh_res = self.gh.add_deploy_key(owner, repo, f"Laravel Dev Tool ({server['name']} · {domain})", pubkey, read_only=True)
        return {"ok": True, "public_key": pubkey, "github_result": gh_res}

    def api_forge_dns_setup(self, p):
        zone_id = p.get("zone_id", "")
        domain = p.get("domain", "")
        server_ip = p.get("server_ip", "")
        proxied = bool(p.get("proxied", True))
        if not zone_id or not domain or not server_ip:
            return {"ok": False, "error": "zone_id, domain, and server_ip are required"}
        return self.cf.create_dns_record(zone_id, "A", domain, server_ip, proxied=proxied)

    def api_forge_db_pull(self, p):
        import forge
        import gzip
        import shutil
        server_id = p.get("server", "")
        app_dir = p.get("path", "")
        local_site_name = p.get("local_site", "")
        exclude = p.get("exclude", "sessions,jobs,telescope_entries")

        all_sites = sites.list_sites()
        local_site = next((s for s in all_sites if s["name"] == local_site_name), None)
        if not local_site:
            return {"ok": False, "error": f"Local site '{local_site_name}' not found."}

        # 1. Snapshot local database first
        snap_res = laravel_dev.create_db_snapshot(local_site["path"], local_site["name"], "pre_forge_pull", "Pre-pull backup before remote DB sync")

        # 2. Dump from remote
        server = self.remote.get(server_id)
        script_path = forge.FORGE_SCRIPTS_DIR / "db_dump.sh"
        script_content = script_path.read_text(encoding="utf-8")
        code, raw_dump, err = self.remote.run(server, script_content, app_dir, exclude, binary=True, timeout=600)
        if code != 0 or not raw_dump:
            return {"ok": False, "error": f"Remote database dump failed: {err.strip() or 'No data returned'}"}

        # 3. Import locally
        try:
            sql_bytes = gzip.decompress(raw_dump)
        except Exception:
            sql_bytes = raw_dump

        spec = laravel_dev.get_site_db_spec(Path(local_site["path"]))
        if not spec:
            return {"ok": False, "error": "No database connection configured in local site .env"}

        driver = spec.get("driver")
        if driver in ("mysql", "mariadb"):
            tool = shutil.which("mysql")
            if not tool:
                return {"ok": False, "error": "Local mysql client not found"}
            sql_bytes = re.sub(rb"/\*M!999999\\?-? enable the sandbox mode \*/\s*", b"", sql_bytes)
            env = os.environ.copy()
            env["MYSQL_PWD"] = spec.get("password") or ""
            argv = [tool, "-h", spec.get("host") or "127.0.0.1", "-P", str(spec.get("port") or "3306"),
                    "-u", spec.get("user") or "root", spec["database"]]
            proc = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _, stderr = proc.communicate(input=sql_bytes)
            if proc.returncode != 0:
                return {"ok": False, "error": f"MySQL local import failed: {stderr.decode('utf-8', errors='replace').strip()}"}
        elif driver in ("pgsql", "postgres", "postgresql"):
            tool = shutil.which("psql")
            if not tool:
                return {"ok": False, "error": "Local psql client not found"}
            env = os.environ.copy()
            env["PGPASSWORD"] = spec.get("password") or ""
            argv = [tool, "-h", spec.get("host") or "127.0.0.1", "-p", str(spec.get("port") or "5432"),
                    "-U", spec.get("user") or "postgres", "-d", spec["database"]]
            proc = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            _, stderr = proc.communicate(input=sql_bytes)
            if proc.returncode != 0:
                return {"ok": False, "error": f"PostgreSQL local import failed: {stderr.decode('utf-8', errors='replace').strip()}"}
        else:
            return {"ok": False, "error": f"Unsupported database driver: {driver}"}

        return {"ok": True, "message": f"Successfully pulled remote DB to local '{local_site_name}'!", "snapshot": snap_res.get("snapshot")}

    # ── universal multi-stack deploy & pre-flight ──────────────────────────

    def _resolve_local_project_path(self, p):
        local_path = (p.get("local_path") or "").strip()
        if local_path:
            expanded = str(Path(local_path).expanduser())
            if not Path(expanded).is_dir():
                raise ValueError(f"Local directory not found: {local_path}")
            return expanded, os.path.basename(expanded.rstrip("/"))
        site_name = (p.get("local_site") or p.get("site_name") or "").strip()
        if site_name:
            for s in sites.list_sites():
                if s.get("name") == site_name:
                    return s["path"], s["name"]
            raise ValueError(f"Local site '{site_name}' not found")
        return "", ""

    def api_remote_preflight(self, p):
        server_id = (p.get("server") or p.get("id") or "").strip()
        stack = (p.get("stack") or "").strip()
        target_path = (p.get("path") or "/var/www").strip()
        preferred_port = int(p.get("port") or (8000 if stack == "python" else 3000))
        return self.remote.preflight(server_id, stack=stack, target_path=target_path, preferred_port=preferred_port)

    def api_remote_install_tools(self, p):
        return self.start_action("forge-install-tools", p)

    def api_deploy_inspect_local(self, p):
        local_path, site_name = self._resolve_local_project_path(p)
        if not local_path:
            return {"ok": False, "error": "Select a local site or enter a valid local directory path."}
        info = laravel_dev.inspect_project_stack(local_path)
        saved = laravel_dev.get_deploy_target(CONFIG_DIR, site_name) if site_name else {}
        info["saved_target"] = saved
        return info

    def api_deploy_recipe_get(self, p):
        server_id = (p.get("server") or "").strip()
        remote_path = (p.get("path") or "").strip()
        site_name = (p.get("site_name") or "").strip()
        entry = {}
        if server_id and remote_path:
            entry = laravel_dev.get_deploy_recipe_by_remote(CONFIG_DIR, server_id, remote_path)
        if not entry and site_name:
            entry = laravel_dev.get_deploy_target(CONFIG_DIR, site_name)
        return {"ok": True, "entry": entry}

    def api_deploy_recipe_save(self, p):
        server_id = (p.get("server") or "").strip()
        remote_path = (p.get("path") or "").strip()
        if not server_id or not remote_path:
            return {"ok": False, "error": "server and path are required."}
        saved = laravel_dev.save_deploy_recipe_for_remote(CONFIG_DIR, server_id, remote_path, p)
        if p.get("save_to_repo") and p.get("local_path") and Path(p["local_path"]).is_dir():
            recipe_file = {
                "stack": p.get("stack") or saved.get("stack") or "laravel",
                "port": int(p.get("port") or saved.get("port") or 3000),
                **(p.get("recipe") or {}),
            }
            laravel_dev.save_local_deploy_recipe_file(p["local_path"], recipe_file)
        return {"ok": True, "entry": saved}

    def api_deploy_env_diff(self, p):
        server_id = (p.get("server") or "").strip()
        remote_path = (p.get("path") or "").strip()
        if not server_id or not remote_path:
            return {"ok": False, "error": "server and path are required."}
        local_path, _ = self._resolve_local_project_path(p)
        local_text = ""
        example_text = ""
        if local_path:
            lp = Path(local_path)
            if (lp / ".env").is_file():
                local_text = (lp / ".env").read_text(encoding="utf-8", errors="replace")
            for ex_name in (".env.example", ".env.sample", ".env.dist"):
                if (lp / ex_name).is_file():
                    example_text = (lp / ex_name).read_text(encoding="utf-8", errors="replace")
                    break
        elif p.get("local_env_text"):
            local_text = str(p.get("local_env_text"))

        remote_text, resolved_path = self.remote.read_env_raw(server_id, remote_path)
        diff = laravel_dev.diff_env_content(local_text, example_text, remote_text)
        return {"ok": True, "remote_env_path": resolved_path, **diff}

    def api_deploy_env_sync(self, p):
        server_id = (p.get("server") or "").strip()
        remote_path = (p.get("path") or "").strip()
        updates = p.get("updates") or {}
        if not server_id or not remote_path:
            return {"ok": False, "error": "server and path are required."}
        if not isinstance(updates, dict) or not updates:
            return {"ok": False, "error": "No .env keys selected to sync."}
        remote_text, resolved_path = self.remote.read_env_raw(server_id, remote_path)
        merged = laravel_dev.merge_env_content(remote_text, updates)
        self.remote.write_env_with_backup(server_id, resolved_path, merged)
        return {"ok": True, "remote_env_path": resolved_path, "updated_count": len(updates)}

    def api_deploy_universal_start(self, p):
        import forge
        server_id = (p.get("server") or "").strip()
        server = self.remote.get(server_id)
        domain = (p.get("domain") or "").strip()
        stack = forge.validate_stack(p.get("stack") or "laravel")
        source_mode = (p.get("source_mode") or "git").strip()
        deploy_layout = (p.get("deploy_layout") or "inplace").strip()
        app_dir = (p.get("path") or p.get("app_dir") or (f"/var/www/{domain}" if domain else "")).strip()
        if not app_dir:
            raise ValueError("Remote path or domain is required")
        if not (app_dir.startswith("/") or app_dir.startswith("~/")):
            raise ValueError(f"Invalid application path: '{app_dir}'")

        local_path, resolved_site = self._resolve_local_project_path(p) if source_mode != "git" else ("", "")
        if source_mode != "git" and not local_path:
            raise ValueError("Select a local project or folder when deploying from your machine")

        repo_url = (p.get("repo_url") or "").strip()
        branch = (p.get("branch") or "main").strip()
        port = int(p.get("port") or (8000 if stack == "python" else 3000))
        php = (p.get("php") or "8.3").strip()
        public_dir = (p.get("public_dir") or ("public" if stack == "laravel" else "dist")).strip()
        health_path = str(p.get("health_path") if p.get("health_path") is not None else ("/up" if stack == "laravel" else "/")).strip()
        auto_rollback = bool(p.get("auto_rollback", True))
        recipe = forge.validate_recipe(p.get("recipe"), stack=stack)
        if not recipe.get("public_dir") and public_dir:
            recipe["public_dir"] = public_dir
        release_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

        # Persist deploy configuration & recipe for future quick re-deploys
        site_key = (p.get("site_name") or resolved_site or domain or os.path.basename(app_dir.rstrip("/"))).strip()
        laravel_dev.save_deploy_recipe_for_remote(
            CONFIG_DIR,
            server_id,
            app_dir,
            {
                "site_name": site_key,
                "branch": branch,
                "php": php,
                "stack": stack,
                "deploy_layout": deploy_layout,
                "source_mode": source_mode,
                "local_path": local_path,
                "domain": domain,
                "port": port,
                "github_repo": p.get("github_repo") or "",
                "recipe": recipe,
            },
        )

        steps = []
        cf_zone = (p.get("cf_zone") or "").strip()
        setup_deploy_key = bool(p.get("setup_deploy_key"))
        if cf_zone or (setup_deploy_key and repo_url):
            def prep_network_and_key(log):
                if cf_zone and domain:
                    log(f"==> Creating Cloudflare DNS A record for {domain}...\n")
                    try:
                        dns_res = self.cf.create_dns_record(cf_zone, "A", domain, server["host"], proxied=bool(p.get("cf_proxied", True)))
                        if dns_res.get("ok"):
                            log("==> Cloudflare DNS record ready.\n")
                        else:
                            log(f"Warning: Cloudflare DNS returned: {dns_res.get('error')}\n")
                    except Exception as exc:
                        log(f"Warning: Cloudflare DNS skipped ({exc})\n")
                if setup_deploy_key and repo_url and domain:
                    m_gh = re.search(r"[:/]([^/]+/[^/.]+)(?:\.git)?$", repo_url)
                    gh_repo = m_gh.group(1) if m_gh else ""
                    if gh_repo:
                        log(f"==> Registering SSH Deploy Key for {gh_repo}...\n")
                        try:
                            dk_res = self.api_forge_deploy_key({"server": server_id, "domain": domain, "github_repo": gh_repo})
                            gh_out = (dk_res or {}).get("github_result") or {}
                            if gh_out.get("ok"):
                                log("==> SSH Deploy Key ready on GitHub.\n")
                            elif gh_out.get("error"):
                                log(f"Warning: GitHub Deploy Key note: {gh_out.get('error')}\n")
                        except Exception as exc:
                            log(f"Warning: Deploy key setup skipped ({exc})\n")

            steps.append(("py", prep_network_and_key))

        if p.get("create_site") and domain:
            _, argv_c, env_c, data_c = forge.build_forge_task(
                self.remote,
                "forge-universal-site-create",
                {
                    "server": server_id,
                    "domain": domain,
                    "stack": stack,
                    "app_dir": app_dir,
                    "port": port,
                    "public_dir": public_dir,
                    "php": php,
                    "db_engine": p.get("db_engine", "none"),
                    "db_name": p.get("db_name", ""),
                    "db_user": p.get("db_user", ""),
                    "db_pass": p.get("db_pass", ""),
                    "db_host": p.get("db_host", "127.0.0.1"),
                    "db_port": p.get("db_port", ""),
                    "db_mode": p.get("db_mode", "create"),
                    "deploy_layout": deploy_layout,
                    "sudo": p.get("sudo") or "password",
                },
            )
            steps.append(("run", argv_c, None, env_c, data_c))
        elif p.get("db_engine", "none") not in ("none", "") and (p.get("db_name") or p.get("db_user") or p.get("db_pass")):
            def sync_db_step(log):
                db_eng = p.get("db_engine", "mysql")
                db_m = p.get("db_mode", "create")
                log(f"==> Configuring database ({db_eng} · {db_m})...\n")
                try:
                    res = self.api_server_db_configure({
                        "server": server_id,
                        "path": app_dir,
                        "driver": db_eng,
                        "host": p.get("db_host") or "127.0.0.1",
                        "port": p.get("db_port") or ("5432" if db_eng == "pgsql" else "3306"),
                        "database": p.get("db_name") or "",
                        "user": p.get("db_user") or "",
                        "password": p.get("db_pass") or "",
                        "mode": "env_only" if db_m == "existing" else "create",
                    })
                    log(f"==> Database {res.get('database')} ({res.get('user')}) configured.\n")
                except Exception as exc:
                    log(f"Warning: Database step note: {exc}\n")

            steps.append(("py", sync_db_step))

        env_updates = p.get("env_updates")
        if isinstance(env_updates, dict) and env_updates:
            def sync_env_step(log):
                log(f"==> Syncing {len(env_updates)} .env key(s) to server...\n")
                rem_txt, rem_path = self.remote.read_env_raw(server_id, app_dir)
                merged = laravel_dev.merge_env_content(rem_txt, env_updates)
                self.remote.write_env_with_backup(server_id, rem_path, merged)
                log(f"==> Saved {rem_path}\n")

            steps.append(("py", sync_env_step))

        if source_mode == "local_artifact":
            local_build_cmd = (p.get("local_build_cmd") or recipe.get("build_cmd") or "").strip()
            if local_build_cmd:
                build_env = os.environ.copy()
                node_prelude = apps.NODE_PRELUDE if hasattr(apps, "NODE_PRELUDE") else ""
                cmd_full = f"{node_prelude}{local_build_cmd}"
                steps.append(("run", ["bash", "-lc", cmd_full], local_path, build_env, None))

        if source_mode in ("local_source", "local_artifact"):
            target_extract_dir = f"{app_dir.rstrip('/')}/releases/{release_id}" if deploy_layout == "atomic" else app_dir
            def upload_step(log):
                self.remote.upload_release_archive(
                    server_id,
                    local_path,
                    target_extract_dir,
                    mode=source_mode,
                    log_fn=log,
                )

            steps.append(("py", upload_step))

        title_d, argv_d, env_d, data_d = forge.build_forge_task(
            self.remote,
            "forge-universal-deploy",
            {
                "server": server_id,
                "path": app_dir,
                "stack": stack,
                "source_mode": source_mode,
                "deploy_layout": deploy_layout,
                "repo_url": repo_url,
                "branch": branch,
                "release_id": release_id,
                "port": port,
                "php": php,
                "health_path": health_path,
                "auto_rollback": auto_rollback,
                "recipe": recipe,
            },
        )
        steps.append(("run", argv_d, None, env_d, data_d))

        task = self.runner.start_steps(title_d, steps, site=site_key)

        def on_universal_done(t):
            try:
                hist_status = "rolled_back" if t.code == 42 else t.status
                hist_msg = (
                    "Health check failed; automatically rolled back to previous healthy release."
                    if t.code == 42 else
                    (f"Exit code: {t.code}" if t.code != 0 else "Deployed & health check passed")
                )
                laravel_dev.record_deploy_history(
                    CONFIG_DIR,
                    site_key,
                    action="deploy",
                    server_id=server_id,
                    status=hist_status,
                    message=hist_msg,
                )
            except Exception:
                pass

        task.on_done = on_universal_done
        return task.summary()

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
            if (
                spec.get("driver") in ("mysql", "mariadb", "pgsql")
                and (spec.get("host") or "127.0.0.1") in ("127.0.0.1", "localhost")
                and settings.get("DB_TYPE") in ("mysql", "mariadb", "pgsql")
            ):
                spec["_fallback_user"] = settings.get("DB_USER") or ""
                spec["_fallback_password"] = settings.get("DB_PASSWORD") or ""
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

    def api_db_generate_migration(self, p):
        return self.db.generate_migration(p.get("conn", ""), p.get("database") or "", p.get("table") or "")

    def api_db_generate_model(self, p):
        return self.db.generate_model(p.get("conn", ""), p.get("database") or "", p.get("table") or "")

    def api_db_seed_data(self, p):
        return self.db.seed_data(p.get("conn", ""), p.get("database") or "", p.get("table") or "",
                                 count=int(p.get("count", 25)), mode=p.get("mode", "code"))

    def api_db_save_code(self, p):
        return self.db.save_code_to_project(
            p.get("site") or "",
            p.get("type") or "model",
            p.get("file_name") or "",
            p.get("code") or "",
            overwrite=bool(p.get("overwrite", False)),
        )

    def api_db_explain(self, p):
        return self.db.explain_query(p.get("conn", ""), p.get("database") or "", p.get("sql") or "")

    def api_db_diff(self, p):
        return self.db.schema_diff(p.get("src_conn", ""), p.get("src_db") or "",
                                  p.get("tgt_conn", ""), p.get("tgt_db") or "")

    def api_db_sync(self, p):
        stop_on_error = p.get("stop_on_error", True)
        return self.db.execute_sync(p.get("tgt_conn", ""), p.get("tgt_db") or "", p.get("statements") or [], stop_on_error=stop_on_error)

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

    def _ensure_remote_db_ready(self, server_id: str, project: str, env_path: str, env_text: str, spec: dict) -> dict:
        """Verify remote DB credentials over 127.0.0.1 and self-heal if needed (e.g. missing @'127.0.0.1' or password out of sync)."""
        driver = spec.get("driver") or "mysql"
        host = spec.get("host") or "127.0.0.1"
        if driver not in ("mysql", "mariadb", "pgsql") or host not in ("127.0.0.1", "localhost"):
            return spec
        db_name = re.sub(r"[^a-zA-Z0-9_]", "", spec.get("database") or "")
        db_user = re.sub(r"[^a-zA-Z0-9_]", "", spec.get("user") or "")
        db_pass = spec.get("password") or ""
        if not db_name:
            return spec
        try:
            if driver in ("mysql", "mariadb"):
                # If user is empty or root with empty password (which fails over TCP when auth_socket is active),
                # or if the user's password in MySQL was desynced or lacked @'127.0.0.1', ensure it works via root/sudo mysql.
                need_env_sync = False
                if not db_user or (db_user == "root" and not db_pass):
                    db_user = db_name[:28] or "app_user"
                    db_pass = secrets.token_urlsafe(16).replace("-", "a").replace("_", "b")[:20]
                    need_env_sync = True
                elif not db_pass:
                    db_pass = secrets.token_urlsafe(16).replace("-", "a").replace("_", "b")[:20]
                    need_env_sync = True
                safe_pass = db_pass.replace("\\", "\\\\").replace("'", "\\'")
                check_and_fix = (
                    f"if ! MYSQL_PWD={shlex.quote(db_pass)} mysql -h 127.0.0.1 -u {shlex.quote(db_user)} -e 'SELECT 1' {shlex.quote(db_name)} >/dev/null 2>&1; then "
                    f"SQL=\"CREATE DATABASE IF NOT EXISTS \\`{db_name}\\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; "
                    f"CREATE USER IF NOT EXISTS '{db_user}'@'localhost' IDENTIFIED BY '{safe_pass}'; "
                    f"CREATE USER IF NOT EXISTS '{db_user}'@'127.0.0.1' IDENTIFIED BY '{safe_pass}'; "
                    f"ALTER USER '{db_user}'@'localhost' IDENTIFIED BY '{safe_pass}'; "
                    f"ALTER USER '{db_user}'@'127.0.0.1' IDENTIFIED BY '{safe_pass}'; "
                    f"GRANT ALL PRIVILEGES ON \\`{db_name}\\`.* TO '{db_user}'@'localhost'; "
                    f"GRANT ALL PRIVILEGES ON \\`{db_name}\\`.* TO '{db_user}'@'127.0.0.1'; "
                    f"FLUSH PRIVILEGES;\"; "
                    f"mysql -u root -e \"$SQL\" >/dev/null 2>&1 || sudo -n mysql -u root -e \"$SQL\" >/dev/null 2>&1 || true; "
                    f"fi"
                )
                self.remote.exec(server_id, check_and_fix, timeout=12)
                if need_env_sync and env_path:
                    updates = {
                        "DB_CONNECTION": driver,
                        "DB_HOST": "127.0.0.1",
                        "DB_PORT": str(spec.get("port") or "3306"),
                        "DB_DATABASE": db_name,
                        "DB_USERNAME": db_user,
                        "DB_PASSWORD": f'"{db_pass}"',
                    }
                    merged = laravel_dev.merge_env_content(env_text or "", updates)
                    self.remote.write_env_with_backup(server_id, env_path, merged)
                    spec = dict(spec, user=db_user, password=db_pass, host="127.0.0.1")
        except Exception:
            pass
        return spec

    def api_server_db(self, p):
        """Open the database a server site uses, through an SSH tunnel."""
        server_id, project = p.get("id", ""), (p.get("path") or "").rstrip("/")
        if not project.startswith("/"):
            raise ValueError("Invalid project path")
        server = self.remote.get(server_id)
        text, env_path = self.remote.read_env_raw(server_id, project)
        if not text:
            _, text, _ = self.remote.read_env(server_id, project, ".env")
        spec = spec_from_env(envfile.to_dict(text or ""), project)
        if spec is None:
            raise ValueError("No database settings found in the server's .env (DB_CONNECTION / DATABASE_URL).")
        if spec["driver"] == "sqlite":
            raise ValueError("This site uses SQLite on the server — download the database file to open it.")
        spec = self._ensure_remote_db_ready(server_id, project, env_path, text, spec)
        conn_id = f"r{abs(hash((server_id, project))) % 10**10}"
        spec.update({"id": conn_id, "name": f"{os.path.basename(project)} · {server['name']}", "server": server_id,
                     "source": "server", "server_name": server["name"]})
        self.db.close_connection(conn_id)
        self.db.add_ephemeral(spec)
        return {"conn": conn_id, "database": spec.get("database") or ""}

    def api_server_db_info(self, p):
        """Return current .env database configuration for a remote site plus existing databases on the server."""
        server_id = (p.get("server") or p.get("id") or "").strip()
        project = (p.get("path") or "").strip().rstrip("/")
        if not server_id:
            raise ValueError("Server ID is required")
        env_dict = {}
        env_path = ""
        spec = None
        if project and project.startswith("/"):
            text, env_path = self.remote.read_env_raw(server_id, project)
            env_dict = envfile.to_dict(text or "")
            spec = spec_from_env(env_dict, project)

        driver = (spec.get("driver") if spec else (env_dict.get("DB_CONNECTION") or "mysql")).lower()
        if driver not in ("mysql", "mariadb", "pgsql", "sqlite"):
            driver = "mysql"
        default_port = "5432" if driver == "pgsql" else "3306"
        host = (spec.get("host") if spec else env_dict.get("DB_HOST")) or "127.0.0.1"
        port = str((spec.get("port") if spec else env_dict.get("DB_PORT")) or default_port)
        default_db = re.sub(r"[^a-zA-Z0-9_]", "_", os.path.basename(project).split(".")[0])[:32] if project else ""
        database = (spec.get("database") if spec else env_dict.get("DB_DATABASE")) or default_db
        user = (spec.get("user") if spec else (env_dict.get("DB_USERNAME") or env_dict.get("DB_USER"))) or database[:28]
        password = (spec.get("password") if spec else env_dict.get("DB_PASSWORD")) or ""
        if password.strip().lower() in ("null", "(null)"):
            password = ""

        # List existing databases on the server for quick selection
        mysql_dbs = []
        pgsql_dbs = []
        try:
            list_cmd = (
                "echo '__MYSQL__'; "
                "(mysql -u root -N -B -e 'SHOW DATABASES;' 2>/dev/null || sudo -n mysql -u root -N -B -e 'SHOW DATABASES;' 2>/dev/null || true); "
                "echo '__PGSQL__'; "
                "(sudo -n -u postgres psql -t -A -c 'SELECT datname FROM pg_database WHERE datistemplate = false;' 2>/dev/null || true)"
            )
            code, out, _ = self.remote.exec(server_id, list_cmd, timeout=10)
            mode = ""
            sys_dbs = {"information_schema", "performance_schema", "mysql", "sys", "postgres"}
            for raw_line in (out or "").splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                if line == "__MYSQL__":
                    mode = "mysql"
                    continue
                if line == "__PGSQL__":
                    mode = "pgsql"
                    continue
                if line in sys_dbs:
                    continue
                if mode == "mysql":
                    mysql_dbs.append(line)
                elif mode == "pgsql":
                    pgsql_dbs.append(line)
        except Exception:
            pass

        return {
            "ok": True,
            "env_path": env_path,
            "driver": driver,
            "host": host,
            "port": port,
            "database": database,
            "user": user,
            "password": password,
            "mysql_databases": mysql_dbs,
            "pgsql_databases": pgsql_dbs,
        }

    def api_server_db_configure(self, p):
        """Create/sync a database & user on the remote server and/or save credentials to the project's .env."""
        server_id = (p.get("server") or p.get("id") or "").strip()
        project = (p.get("path") or "").strip().rstrip("/")
        if not server_id:
            raise ValueError("Server ID is required")
        driver = (p.get("driver") or "mysql").strip().lower()
        if driver not in ("mysql", "mariadb", "pgsql"):
            raise ValueError("Unsupported database engine (choose mysql, mariadb, or pgsql)")
        host = (p.get("host") or "127.0.0.1").strip()
        port = str(p.get("port") or ("5432" if driver == "pgsql" else "3306")).strip()
        if not port.isdigit() or not (0 < int(port) < 65536):
            raise ValueError("Port must be a number between 1 and 65535")

        raw_db = (p.get("database") or "").strip()
        raw_user = (p.get("user") or "").strip() or raw_db[:28]
        password = p.get("password") if p.get("password") is not None else ""
        mode = (p.get("mode") or "create").strip().lower()  # "create" or "env_only"

        if not raw_db:
            raise ValueError("Database name is required")
        if not re.match(r"^[A-Za-z0-9_$-]{1,64}$", raw_db):
            raise ValueError("Invalid database name (use letters, numbers, or underscores)")
        if not raw_user or not re.match(r"^[A-Za-z0-9_$-]{1,32}$", raw_user):
            raise ValueError("Invalid database username (use letters, numbers, or underscores)")

        if mode == "create" and not password:
            password = secrets.token_urlsafe(16).replace("-", "a").replace("_", "b")[:20]

        provisioned_on_server = False
        if mode == "create" and host in ("127.0.0.1", "localhost", ""):
            if driver in ("mysql", "mariadb"):
                safe_pass = password.replace("\\", "\\\\").replace("'", "\\'")
                sql = (
                    f"CREATE DATABASE IF NOT EXISTS `{raw_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; "
                    f"CREATE USER IF NOT EXISTS '{raw_user}'@'localhost' IDENTIFIED BY '{safe_pass}'; "
                    f"CREATE USER IF NOT EXISTS '{raw_user}'@'127.0.0.1' IDENTIFIED BY '{safe_pass}'; "
                    f"ALTER USER '{raw_user}'@'localhost' IDENTIFIED BY '{safe_pass}'; "
                    f"ALTER USER '{raw_user}'@'127.0.0.1' IDENTIFIED BY '{safe_pass}'; "
                    f"GRANT ALL PRIVILEGES ON `{raw_db}`.* TO '{raw_user}'@'localhost'; "
                    f"GRANT ALL PRIVILEGES ON `{raw_db}`.* TO '{raw_user}'@'127.0.0.1'; "
                    f"FLUSH PRIVILEGES;"
                )
                cmd = f"mysql -u root -e {shlex.quote(sql)} || sudo -n mysql -u root -e {shlex.quote(sql)}"
                code, out, err = self.remote.exec(server_id, cmd, timeout=20)
                if code != 0:
                    raise ValueError(f"Failed to create/update MySQL database on server: {(err or out or '').strip()}")
                provisioned_on_server = True
            elif driver == "pgsql":
                safe_pass = password.replace("'", "''")
                pg_cmd = (
                    f"sudo -n -u postgres psql -tAc \"SELECT 1 FROM pg_roles WHERE rolname='{raw_user}'\" | grep -q 1 "
                    f"&& sudo -n -u postgres psql -c \"ALTER USER \\\"{raw_user}\\\" WITH PASSWORD '{safe_pass}';\" "
                    f"|| sudo -n -u postgres psql -c \"CREATE USER \\\"{raw_user}\\\" WITH PASSWORD '{safe_pass}';\"; "
                    f"sudo -n -u postgres psql -tAc \"SELECT 1 FROM pg_database WHERE datname='{raw_db}'\" | grep -q 1 "
                    f"|| sudo -n -u postgres psql -c \"CREATE DATABASE \\\"{raw_db}\\\" OWNER \\\"{raw_user}\\\";\"; "
                    f"sudo -n -u postgres psql -c \"GRANT ALL PRIVILEGES ON DATABASE \\\"{raw_db}\\\" TO \\\"{raw_user}\\\";\""
                )
                code, out, err = self.remote.exec(server_id, pg_cmd, timeout=20)
                if code != 0:
                    raise ValueError(f"Failed to create/update PostgreSQL database on server: {(err or out or '').strip()}")
                provisioned_on_server = True

        saved_env_path = ""
        conn_id = ""
        if project and project.startswith("/"):
            rem_txt, rem_path = self.remote.read_env_raw(server_id, project)
            # Remove stale DATABASE_URL if present so DB_* takes clean precedence, or update it
            cleaned_lines = [
                ln for ln in (rem_txt or "").splitlines()
                if not re.match(r"^\s*DATABASE_URL\s*=", ln)
            ]
            cleaned_txt = "\n".join(cleaned_lines) + ("\n" if cleaned_lines else "")
            updates = {
                "DB_CONNECTION": driver,
                "DB_HOST": host,
                "DB_PORT": port,
                "DB_DATABASE": raw_db,
                "DB_USERNAME": raw_user,
                "DB_PASSWORD": f'"{password}"' if password else "",
            }
            merged = laravel_dev.merge_env_content(cleaned_txt, updates)
            self.remote.write_env_with_backup(server_id, rem_path, merged)
            saved_env_path = rem_path

            server = self.remote.get(server_id)
            conn_id = f"r{abs(hash((server_id, project))) % 10**10}"
            spec = {
                "id": conn_id,
                "name": f"{os.path.basename(project)} · {server['name']}",
                "driver": driver,
                "host": host,
                "port": port,
                "user": raw_user,
                "password": password,
                "database": raw_db,
                "server": server_id,
                "source": "server",
                "server_name": server["name"],
            }
            self.db.close_connection(conn_id)
            self.db.add_ephemeral(spec)

        return {
            "ok": True,
            "driver": driver,
            "host": host,
            "port": port,
            "database": raw_db,
            "user": raw_user,
            "password": password,
            "provisioned": provisioned_on_server,
            "env_path": saved_env_path,
            "conn": conn_id,
        }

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

    # ── Phase 7: Productivity & Developer Tools ──────────────────────────────

    def api_models_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return {"ok": True, "models": laravel_dev.list_models(site["path"])}

    def api_model_show(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        model_name = str(p.get("model") or "").strip()
        if not model_name:
            return {"ok": False, "error": "Model name required"}
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.show_model(site["path"], model_name, php_bin=php_bin)

    def api_log_errors_aggregated(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        file_name = p.get("file") or "laravel.log"
        return laravel_dev.get_aggregated_errors(site["path"], file_name=file_name)

    def api_log_error_resolve(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        sig = str(p.get("signature") or "")
        resolved = bool(p.get("resolved", True))
        return laravel_dev.mark_error_resolved(site["path"], sig, resolved=resolved)

    def api_route_test(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        method = str(p.get("method") or "GET").upper()
        uri = str(p.get("uri") or "/")
        if not uri.startswith("/"):
            uri = "/" + uri
        base = site.get("url") or f"http://{site['domain']}"
        url = f"{base.rstrip('/')}{uri}"
        headers = p.get("headers") or {}
        body = p.get("body") or ""
        return laravel_dev.test_route_request(url, method=method, headers=headers, body=body)

    # ── API Client & Documentation Studio (Postman-compatible) ───────────────

    def api_postman_state(self, p):
        return self.api_client.get_full_state()

    def api_postman_save_collection(self, p):
        col = p.get("collection")
        if not isinstance(col, dict):
            raise ValueError("Collection payload is required")
        saved = self.api_client.save_collection(col)
        return {"ok": True, "collection": saved}

    def api_postman_delete_collection(self, p):
        cid = str(p.get("id") or "").strip()
        if not cid:
            raise ValueError("Collection id is required")
        deleted = self.api_client.delete_collection(cid)
        return {"ok": True, "deleted": deleted}

    def api_postman_save_environments(self, p):
        envs = p.get("environments") or []
        active = str(p.get("active_env_id") or "")
        saved = self.api_client.save_environments_state(envs, active_env_id=active)
        return {"ok": True, **saved}

    def api_postman_send(self, p):
        req_spec = p.get("request")
        if not isinstance(req_spec, dict):
            raise ValueError("Request specification is required")
        env_id = str(p.get("env_id") or "")
        col_vars = p.get("collection_variables") or []
        inherited_auth = p.get("inherited_auth")
        timeout = float(p.get("timeout") or 30.0)
        follow_redirects = bool(p.get("follow_redirects", True))
        verify_ssl = p.get("verify_ssl", None)

        env_state = self.api_client.get_environments_state()
        active_env = next((e for e in env_state["environments"] if e["id"] == env_id), None)
        env_vars = active_env.get("variables", []) if active_env else []
        merged_vars = api_client.merge_variables(col_vars, env_vars)

        res = api_client.execute_request(
            req_spec,
            variables=merged_vars,
            inherited_auth=inherited_auth,
            timeout=timeout,
            follow_redirects=follow_redirects,
            verify_ssl=verify_ssl,
        )

        # Auto-apply extracted variables to the active environment
        updated_env = None
        extracted = res.get("extracted_vars") or {}
        if extracted and active_env:
            updated_env = self.api_client.set_env_variables(active_env["id"], extracted)

        # Append to request history
        resolved = res.get("resolved_request") or {}
        history_entry = {
            "id": f"hist_{uuid.uuid4().hex[:10]}",
            "timestamp": res.get("timestamp") or api_client._now_iso(),
            "method": str(req_spec.get("method") or "GET").upper(),
            "url": resolved.get("url") or str(req_spec.get("url") or ""),
            "raw_url": str(req_spec.get("url") or ""),
            "name": str(req_spec.get("name") or ""),
            "status": res.get("status", 0),
            "duration_ms": res.get("duration_ms", 0),
            "size_bytes": res.get("size_bytes", 0),
            "ok": bool(res.get("ok")),
            "error": res.get("error") or "",
            "request": api_client.normalize_item({**req_spec, "type": "request"}),
        }
        history = self.api_client.append_history(history_entry)
        res["history"] = history
        if updated_env:
            res["updated_environment"] = updated_env
        return res

    def api_postman_clear_history(self, p):
        self.api_client.clear_history()
        return {"ok": True, "history": []}

    def api_postman_from_routes(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        api_only = bool(p.get("api_only", True))
        force = bool(p.get("force", False))
        folder_mode = str(p.get("folder_mode") or "nested").lower()
        php_bin = sites.php_binary(site.get("php"))
        routes_res = laravel_dev.get_routes(site["path"], php_bin=php_bin, force=force)
        if not routes_res.get("ok"):
            return {"ok": False, "error": routes_res.get("error") or "Failed to load routes"}
        routes = routes_res.get("routes") or []
        site_url = site.get("url") or f"http://{site['domain']}"
        col = api_client.generate_collection_from_routes(
            site["name"],
            site_url,
            routes,
            api_only=api_only,
            site_path=site["path"],
            folder_mode=folder_mode,
        )
        sync_stats = col.pop("_sync_stats", {})
        # If an existing collection is already linked to this site, optionally overwrite or create new
        if p.get("replace_existing"):
            for existing in self.api_client.list_collections():
                if existing.get("site_name") == site["name"]:
                    col["id"] = existing["id"]
                    break
        saved_col = self.api_client.save_collection(col)
        env_up = self.api_client.upsert_environment(
            {
                "name": f"{site['name']} (Local)",
                "site_name": site["name"],
                "variables": [
                    {"key": "base_url", "value": site_url.rstrip("/"), "enabled": True, "secret": False, "description": "Site URL"},
                    {"key": "token", "value": "", "enabled": True, "secret": True, "description": "Bearer Token"},
                ],
            },
            activate=True,
        )
        return {
            "ok": True,
            "collection": saved_col,
            "environment": env_up["environment"],
            "routes_count": len(routes),
            "sync_stats": sync_stats,
            "state": self.api_client.get_full_state(),
        }

    def api_postman_import(self, p):
        raw_text = str(p.get("content") or "")
        if len(raw_text) > 15 * 1024 * 1024:
            raise ValueError("Import file is too large (max 15 MB)")
        parsed = api_client.import_payload(raw_text)
        kind = parsed["kind"]
        if kind == "collection":
            saved = self.api_client.save_collection(parsed["collection"])
            return {"ok": True, "kind": "collection", "collection": saved, "state": self.api_client.get_full_state()}
        if kind == "environment":
            up = self.api_client.upsert_environment(parsed["environment"], activate=True)
            return {"ok": True, "kind": "environment", "environment": up["environment"], "state": self.api_client.get_full_state()}
        return {"ok": True, "kind": "request", "request": parsed["request"]}

    def api_postman_export(self, p):
        fmt = str(p.get("format") or "postman_v21").lower()
        if fmt == "postman_env":
            env_id = str(p.get("env_id") or "")
            envs = self.api_client.get_environments_state()["environments"]
            env = next((e for e in envs if e["id"] == env_id), None)
            if not env:
                raise ValueError("Environment not found")
            slug = re.sub(r"[^a-zA-Z0-9_\-]+", "-", env["name"].lower()).strip("-") or "environment"
            return {
                "ok": True,
                "filename": f"{slug}.postman_environment.json",
                "mime": "application/json",
                "content": json.dumps(api_client.export_postman_environment(env), indent=2, ensure_ascii=False),
            }

        col = p.get("collection")
        if not isinstance(col, dict):
            col = self.api_client.get_collection(str(p.get("collection_id") or ""))
        if not col:
            raise ValueError("Collection not found")
        folder_mode = str(p.get("folder_mode") or "original").lower()
        if folder_mode in ("nested", "flat"):
            col = api_client.reorganize_collection(col, folder_mode=folder_mode)

        env_id = str(p.get("env_id") or "")
        env_vars = []
        if env_id:
            envs = self.api_client.get_environments_state()["environments"]
            active_env = next((e for e in envs if e["id"] == env_id), None)
            if active_env:
                env_vars = active_env.get("variables", [])

        slug = re.sub(r"[^a-zA-Z0-9_\-]+", "-", col.get("name", "collection").lower()).strip("-") or "collection"
        if fmt == "postman_v21":
            return {
                "ok": True,
                "filename": f"{slug}.postman_collection.json",
                "mime": "application/json",
                "content": json.dumps(api_client.export_postman_v21(col), indent=2, ensure_ascii=False),
            }
        if fmt == "markdown":
            return {
                "ok": True,
                "filename": f"{slug}-api-docs.md",
                "mime": "text/markdown",
                "content": api_client.export_docs_markdown(col, env_vars=env_vars),
            }
        if fmt == "openapi":
            return {
                "ok": True,
                "filename": f"{slug}-openapi.json",
                "mime": "application/json",
                "content": json.dumps(api_client.export_docs_openapi(col, env_vars=env_vars), indent=2, ensure_ascii=False),
            }
        if fmt == "html":
            return {
                "ok": True,
                "filename": f"{slug}-api-docs.html",
                "mime": "text/html",
                "content": api_client.export_docs_html(col, env_vars=env_vars),
            }
        raise ValueError(f"Unsupported export format: {fmt}")

    def api_postman_snippet(self, p):
        req_spec = p.get("request") or {}
        lang = str(p.get("lang") or "curl")
        env_id = str(p.get("env_id") or "")
        col_vars = p.get("collection_variables") or []
        inherited_auth = p.get("inherited_auth")
        env_vars = []
        if env_id:
            envs = self.api_client.get_environments_state()["environments"]
            active_env = next((e for e in envs if e["id"] == env_id), None)
            if active_env:
                env_vars = active_env.get("variables", [])
        merged = api_client.merge_variables(col_vars, env_vars)
        code = api_client.generate_code_snippet(req_spec, lang=lang, variables=merged, inherited_auth=inherited_auth)
        return {"ok": True, "lang": lang, "code": code}

    def api_about_info(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_about_info(site["path"], php_bin=php_bin)

    def api_events_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_events_list(site["path"], php_bin=php_bin)

    def api_config_show(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        cfg_name = str(p.get("config") or "app").strip()
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.get_config_show(site["path"], config_name=cfg_name, php_bin=php_bin)

    def api_mailables_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return {"ok": True, "mailables": laravel_dev.list_mailables(site["path"])}

    def api_mailable_render(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        mailable = str(p.get("mailable") or "").strip()
        if not mailable:
            return {"ok": False, "error": "Mailable name required"}
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.render_mailable(site["path"], mailable, php_bin=php_bin)

    def api_translations_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return laravel_dev.get_translations(site["path"], php_bin=sites.php_binary(site.get("php")))

    def api_translation_save(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        loc = str(p.get("locale") or "en").strip()
        key = str(p.get("key") or "").strip()
        val = str(p.get("value") or "")
        return laravel_dev.save_translation(site["path"], loc, key, val)

    def api_db_snapshots_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        return {"ok": True, "snapshots": laravel_dev.list_db_snapshots(site["name"])}

    def api_db_snapshot_create(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        name = str(p.get("snapshot_name") or "snapshot").strip()
        desc = str(p.get("description") or "").strip()
        return laravel_dev.create_db_snapshot(site["path"], site["name"], name=name, description=desc)

    def api_db_snapshot_restore(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        snap_id = str(p.get("snapshot_id") or "").strip()
        return laravel_dev.restore_db_snapshot(site["path"], site["name"], snap_id)

    def api_db_snapshot_delete(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        snap_id = str(p.get("snapshot_id") or "").strip()
        return laravel_dev.delete_db_snapshot(site["name"], snap_id)

    # ── Project Time Machine / Checkpoints ─────────────────────────────────
    def api_checkpoint_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        import checkpoints
        return {"ok": True, "checkpoints": checkpoints.list_checkpoints(site["name"])}

    def api_checkpoint_create(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        import checkpoints
        note = str(p.get("note") or "").strip()
        include_storage = bool(p.get("include_storage", True))
        return checkpoints.create_checkpoint(site["name"], site["path"], note=note, include_storage=include_storage)

    def api_checkpoint_restore(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        cp_id = require(NAME_RE, p.get("id"), "checkpoint id")
        import checkpoints
        return checkpoints.restore_checkpoint(site["name"], site["path"], cp_id)

    def api_checkpoint_delete(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        cp_id = require(NAME_RE, p.get("id"), "checkpoint id")
        import checkpoints
        return checkpoints.delete_checkpoint(site["name"], cp_id)

    # ── Live Cache & Redis Explorer (Feature 5) ────────────────────────────
    def api_cache_list(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import cache_explorer
        q = str(p.get("query") or "").strip()
        limit = max(1, min(int(p.get("limit") or 100), 500))
        return cache_explorer.list_cache_keys(site_path, query=q, limit=limit)

    def api_cache_get(self, p):
        site_path = str(p.get("site_path") or "").strip()
        php_bin = "php"
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
            php_bin = sites.php_binary(site.get("php"))
        key = require(NON_EMPTY_RE, p.get("key"), "cache key")
        import cache_explorer
        return cache_explorer.get_cache_value(site_path, key, php_bin=php_bin)

    def api_cache_delete(self, p):
        site_path = str(p.get("site_path") or "").strip()
        php_bin = "php"
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
            php_bin = sites.php_binary(site.get("php"))
        key = require(NON_EMPTY_RE, p.get("key"), "cache key")
        import cache_explorer
        return cache_explorer.delete_cache_key(site_path, key, php_bin=php_bin)

    def api_cache_flush(self, p):
        site_path = str(p.get("site_path") or "").strip()
        php_bin = "php"
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
            php_bin = sites.php_binary(site.get("php"))
        import cache_explorer
        return cache_explorer.flush_all_cache(site_path, php_bin=php_bin)

    # ── Multi-Domain & Wildcard Subdomains (Feature 6) ─────────────────────
    def api_domains_get(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        return sites.get_site_domains(site_name)

    def api_domains_update(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        aliases = p.get("aliases")
        if isinstance(aliases, str):
            aliases = [a.strip() for a in aliases.replace(",", " ").split() if a.strip()]
        wildcard = bool(p.get("wildcard", True))
        return sites.update_site_domains(site_name, aliases=aliases, wildcard=wildcard)

    # ── Per-Site Resource Monitor (Feature 7) ──────────────────────────────
    def api_site_resources(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        import resources
        return resources.get_site_metrics(site["name"], site["path"])

    def api_site_kill_process(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        pid = int(p.get("pid") or 0)
        import resources
        return resources.kill_site_process(site["name"], site["path"], pid)

    # ── Universal Command Palette (Feature 8) ──────────────────────────────
    def api_palette_search(self, p):
        query = str(p.get("query") or "").strip()
        site_name = str(p.get("site_name") or "").strip()
        import palette
        items = palette.search_palette(query, current_site_name=site_name)
        return {"ok": True, "query": query, "items": items, "count": len(items)}

    # ── Vite & Asset Watcher Supervisor (Feature 9) ────────────────────────
    def api_vite_status(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import vite_watcher
        return vite_watcher.get_vite_status(site_path)

    def api_vite_start(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import vite_watcher
        return vite_watcher.start_vite(site_path)

    def api_vite_stop(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import vite_watcher
        return vite_watcher.stop_vite(site_path)

    def api_vite_ensure(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        wait = bool(p.get("wait", True))
        timeout = float(p.get("timeout", 10.0))
        import vite_watcher
        return vite_watcher.ensure_vite_running(site_path, wait=wait, timeout=timeout)

    def api_shortcuts(self, p):
        import shortcuts
        op = p.get("op") or "status"
        if op not in ("status", "install", "remove"):
            raise ValueError("Unknown operation")
        return getattr(shortcuts, op)()

    def api_vite_touch(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import vite_watcher
        vite_watcher.touch_vite_activity(site_path)
        return {"ok": True}

    # ── Laravel Cloud CLI Integration (Stage 12) ───────────────────────────
    def api_cloud_status(self, p):
        import laravel_cloud
        cli_st = laravel_cloud.get_cloud_cli_status()
        site_st = None
        site_name = str(p.get("name") or "").strip()
        site_path = str(p.get("site_path") or "").strip()
        if not site_path and site_name:
            try:
                site = sites.find_site(site_name)
                if site:
                    site_path = site["path"]
            except Exception:
                pass
        if site_path:
            site_st = laravel_cloud.get_project_cloud_status(site_path)
        return {"ok": True, "cli": cli_st, "project": site_st}

    def api_cloud_link(self, p):
        import laravel_cloud
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        app_name = str(p.get("app_name") or site["name"]).strip()
        env = str(p.get("environment") or "production").strip()
        return laravel_cloud.link_project_cloud(site["path"], app_name, environment=env)

    def api_cloud_deploy(self, p):
        import laravel_cloud
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        env = str(p.get("environment") or "production").strip()
        branch = str(p.get("branch") or "").strip() or None
        return laravel_cloud.deploy_project_cloud(site["path"], environment=env, branch=branch)

    # ── In-Browser Studio & Studio Agent (Stage 13) ────────────────────────
    def api_studio_agents_list(self, _p):
        import studio_agent
        agents = studio_agent.detect_installed_agents(self.ai_settings)
        return {"ok": True, "agents": agents, "count": len(agents)}

    def api_studio_agent_run(self, p):
        """One turn of a saved Studio conversation (creates the conversation when none is given)."""
        import studio_agent
        import studio_history
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        prompt = str(p.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Prompt cannot be empty.")
        agent_id = str(p.get("agent_id") or "auto").strip()
        conv_id = str(p.get("conversation_id") or "").strip()
        conv = studio_history.get(site_name, conv_id) if conv_id else studio_history.create(site_name, agent_id)
        res = studio_agent.run_studio_agent_task(
            site["path"], prompt, agent_id=agent_id, conversation=conv, ai_settings=self.ai_settings,
            allow_edits=bool(p.get("allow_edits")), mcp_cli=str(sites.CLI) if sites.MANAGED else "",
            model=str(p.get("model") or ""), effort=str(p.get("effort") or ""),
            mcp_client=self.mcp_client, github_token=self.gh.load_credentials().get("token") or "",
        )
        if "agent" not in res:  # the project directory is missing: nothing ran
            raise ValueError(res.get("error") or "Agent could not run.")
        conv = studio_history.append(site_name, conv["id"], [
            {"role": "user", "text": prompt},
            {"role": "agent", "text": res.get("reply") or "", "agent": res.get("agent"), "source": res.get("source"),
             "model": res.get("model") or "", "effort": res.get("effort") or "", "files_changed": res.get("files_changed") or [],
             "error": res.get("error") or "",
             "activity": res.get("activity") or [], "duration": res.get("duration") or 0},
        ], agent_id=res.get("agent_id"), agent=res.get("agent"), session_id=res.get("session_id") or "",
                        model=res.get("model") or "")
        res["conversation_id"] = conv["id"]
        res["conversation_title"] = conv["title"]
        return res

    def api_studio_agent_models(self, p):
        import studio_agent
        agent_id = require(re.compile(r"^[a-z_]{1,32}$"), p.get("agent_id") or "", "agent id")
        return studio_agent.list_agent_models(agent_id, self.ai_settings, refresh=bool(p.get("refresh")))

    def api_studio_agent_start(self, p):
        """Starts a Studio turn in the background and streams it to the page:
        {"type": "studio", "run_id", "events": [{"delta": text} | {"activity": {...}}, …]} while the agent
        works (the answer text and what it does on the way: thinking, tool calls — see
        studio_agent._ActivityStream), then {"type": "studio", "run_id", "finished": true, "result": {...}}
        (the same result as studio_agent_run). Stop it with studio_agent_cancel."""
        import studio_agent
        import studio_history
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        prompt = str(p.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Prompt cannot be empty.")
        agent_id = str(p.get("agent_id") or "auto").strip()
        conv_id = str(p.get("conversation_id") or "").strip()
        conv = studio_history.get(site_name, conv_id) if conv_id else studio_history.create(site_name, agent_id)
        run_id = uuid.uuid4().hex[:12]
        cancel = threading.Event()
        runs = self.__dict__.setdefault("_studio_runs", {})
        runs[run_id] = cancel
        post = lambda event: self.shell.post(self.emit, event)  # noqa: E731 — eval_js belongs on the main thread
        queue, lock, last = [], threading.Lock(), [0.0]

        def flush(force=False):
            with lock:
                if not queue or (not force and time.monotonic() - last[0] < 0.08):
                    return
                events = list(queue)
                queue.clear()
                last[0] = time.monotonic()
            post({"type": "studio", "run_id": run_id, "events": events})

        def push(item):
            with lock:
                prev = queue[-1] if queue else None
                # Merge consecutive text pieces and thinking pieces: one event per ~80 ms, not per token.
                if prev and "delta" in item and "delta" in prev:
                    prev["delta"] += item["delta"]
                elif (prev and item.get("activity", {}).get("kind") == "thinking"
                      and prev.get("activity", {}).get("kind") == "thinking"):
                    prev["activity"] = {**prev["activity"], "text": prev["activity"]["text"] + item["activity"]["text"]}
                else:
                    queue.append(item)
            flush()

        def on_delta(text):
            push({"delta": text})

        def on_activity(event):
            push({"activity": dict(event)})

        perms = self.__dict__.setdefault("_studio_perms", {})

        def ask_permission(request):
            """Shows the request in Studio and waits for studio_permission_reply (or Stop)."""
            import studio_permissions
            waiter = {"run_id": run_id, "event": threading.Event(), "answer": None}
            perms[request["id"]] = waiter
            push({"permission": request})
            flush(force=True)
            studio_agent.notify_agent_completion(site_name, f"{request['agent']} needs your approval: {request['title']}",
                                                 "Studio: approval needed")
            deadline = time.monotonic() + studio_permissions.ANSWER_TIMEOUT
            try:
                while not waiter["event"].wait(0.25):
                    if cancel.is_set() or time.monotonic() > deadline:
                        break
            finally:
                perms.pop(request["id"], None)
            return waiter["answer"] or {"decision": "deny"}

        # "Allow for this conversation" answers, kept while the app runs.
        always = self.__dict__.setdefault("_studio_always", {}).setdefault(conv["id"], set())

        def work():
            try:
                gh_obj = getattr(self, "gh", None)
                gh_tok = (gh_obj.load_credentials().get("token") or "") if gh_obj is not None else ""
                res = studio_agent.run_studio_agent_task(
                    site["path"], prompt, agent_id=agent_id, conversation=conv, ai_settings=self.ai_settings,
                    allow_edits=bool(p.get("allow_edits")), mcp_cli=str(sites.CLI) if sites.MANAGED else "",
                    on_delta=on_delta, cancel=cancel, model=str(p.get("model") or ""),
                    on_activity=on_activity, think=bool(p.get("think")), effort=str(p.get("effort") or ""),
                    ask_permission=ask_permission, always_allowed=always,
                    mcp_client=getattr(self, "mcp_client", None), github_token=gh_tok)
                flush(force=True)
                if "agent" in res:
                    saved = studio_history.append(site_name, conv["id"], [
                        {"role": "user", "text": prompt},
                        {"role": "agent", "text": res.get("reply") or "", "agent": res.get("agent"),
                         "source": res.get("source"), "model": res.get("model") or "", "effort": res.get("effort") or "", "files_changed": res.get("files_changed") or [],
                         "error": "" if res.get("cancelled") else (res.get("error") or ""),
                         "activity": res.get("activity") or [], "duration": res.get("duration") or 0},
                    ], agent_id=res.get("agent_id"), agent=res.get("agent"), session_id=res.get("session_id") or "",
                        model=res.get("model") or "")
                    res["conversation_title"] = saved["title"]
                res["conversation_id"] = conv["id"]
            except Exception as exc:  # noqa: BLE001 — shown in the chat
                res = {"ok": False, "error": str(exc), "reply": str(exc), "conversation_id": conv["id"]}
            finally:
                runs.pop(run_id, None)
            post({"type": "studio", "run_id": run_id, "finished": True, "result": res})

        threading.Thread(target=work, daemon=True, name=f"studio-{run_id}").start()
        return {"run_id": run_id, "conversation_id": conv["id"]}

    def api_studio_permission_reply(self, p):
        """The user's answer to a permission request of a running Studio agent:
        {run_id, request_id, decision: allow | always | deny, input?: the edited command}."""
        import studio_permissions
        waiter = self.__dict__.get("_studio_perms", {}).get(str(p.get("request_id") or ""))
        if waiter is None or waiter["run_id"] != str(p.get("run_id") or ""):
            return {"ok": False, "error": "This request is no longer waiting for an answer."}
        decision = str(p.get("decision") or "")
        if decision not in studio_permissions.DECISIONS:
            raise ValueError(f"Unknown decision: {decision}")
        edited = p.get("input")
        waiter["answer"] = {"decision": decision,
                            "input": str(edited)[:20000] if isinstance(edited, str) and edited.strip() else None}
        waiter["event"].set()
        return {"ok": True}

    def api_studio_agent_cancel(self, p):
        cancel = self.__dict__.get("_studio_runs", {}).get(str(p.get("run_id") or ""))
        if cancel is None:
            return {"ok": False, "running": False}
        cancel.set()
        return {"ok": True}

    def api_studio_conversations_list(self, p):
        import studio_history
        return {"conversations": studio_history.list_conversations(require(NAME_RE, p.get("name"), "site name"))}

    def api_studio_conversation_get(self, p):
        import studio_history
        return studio_history.get(require(NAME_RE, p.get("name"), "site name"), str(p.get("id") or ""))

    def api_studio_conversation_rename(self, p):
        import studio_history
        return studio_history.rename(require(NAME_RE, p.get("name"), "site name"), str(p.get("id") or ""), str(p.get("title") or ""))

    def api_studio_conversation_delete(self, p):
        import studio_history
        return {"ok": studio_history.delete(require(NAME_RE, p.get("name"), "site name"), str(p.get("id") or ""))}

    def api_studio_revert(self, p):
        import studio_agent
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        status = p.get("file_status") or {}
        if not isinstance(status, dict):
            raise ValueError("file_status must be an object")
        return studio_agent.revert_agent_changes(site["path"], {str(k): str(v) for k, v in status.items()})

    def api_studio_voice_transcribe(self, p):
        import studio_agent
        audio_path = str(p.get("audio_path") or "").strip()
        return studio_agent.transcribe_audio_whisper(audio_path)

    def api_tinkerwell_open(self, p):
        import urllib.parse
        site_name = require(NAME_RE, p.get("name"), "site name")
        site = sites.find_site(site_name)
        url = f"tinkerwell://?project={urllib.parse.quote(site['path'])}"
        import subprocess, shutil
        if shutil.which("xdg-open"):
            try:
                subprocess.Popen(["xdg-open", url])
            except Exception:
                pass
        return {"ok": True, "url": url}

    # ── Notification & Email Studio (Feature 10) ───────────────────────────
    def api_notifications_list(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        import notification_studio
        notifs = notification_studio.list_notifications(site_path)
        return {"ok": True, "notifications": notifs, "count": len(notifs)}

    def api_notification_preview(self, p):
        site_path = str(p.get("site_path") or "").strip()
        if not site_path:
            site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
            site_path = site["path"]
        name = require(NON_EMPTY_RE, p.get("class_name") or p.get("name"), "notification class name")
        channel = str(p.get("channel") or "mail").strip().lower()
        import notification_studio
        return notification_studio.get_notification_preview(site_path, name, channel=channel)

    # ── Outgoing HTTP Mock & Interceptor (Feature 11) ──────────────────────
    def api_http_mocks_list(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        import http_interceptor
        rules = http_interceptor.list_mock_rules(site_name)
        status = http_interceptor.mocks_status(sites.find_site(site_name)["path"])
        return {"ok": True, "rules": rules, "count": len(rules), **status}

    def api_http_mocks_save(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        rules = p.get("rules") or []
        import http_interceptor
        return http_interceptor.save_mock_rules(site["name"], rules, site_path=site["path"])

    def api_http_mock_test(self, p):
        site_name = require(NAME_RE, p.get("name"), "site name")
        url = require(NON_EMPTY_RE, p.get("url"), "url")
        method = str(p.get("method") or "GET").upper()
        import http_interceptor
        match = http_interceptor.match_mock_rule(site_name, url, method=method)
        return {"ok": True, "url": url, "method": method, "matched": match is not None, "result": match}

    def api_http_outgoing_logs(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        import http_interceptor
        calls = http_interceptor.get_outgoing_http_logs(site["name"], site["path"])
        return {"ok": True, "calls": calls, "count": len(calls)}

    # ── Local Media & Storage Gallery (Feature 12) ─────────────────────────
    # The site's path always comes from the registry, never from the page.
    def api_media_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        folder = str(p.get("folder") or "").strip()
        query = str(p.get("query") or "").strip()
        file_type = str(p.get("type") or "all").strip()
        offset = max(0, int(p.get("offset") or 0))
        limit = max(1, min(int(p.get("limit") or 120), 500))
        import media_gallery
        return media_gallery.list_media_files(site["path"], folder=folder, query=query, file_type=file_type,
                                              offset=offset, limit=limit)

    def api_media_delete(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        rel_path = require(NON_EMPTY_RE, p.get("file_path") or p.get("path"), "media file path")
        import media_gallery
        res = media_gallery.delete_media_file(site["path"], rel_path)
        if not res.get("ok"):
            raise ValueError(res.get("error") or "Could not delete the file")
        return res

    def api_media_fix_symlink(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        import media_gallery
        res = media_gallery.fix_storage_symlink(site["path"], php_bin=php_bin)
        if not res.get("ok"):
            raise ValueError(res.get("error") or "Could not repair the link")
        return res

    # ── Environment Vault & Diff Inspector (Feature 13) ───────────────────
    def api_env_compare_files(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        file_a = str(p.get("file_a") or ".env").strip()
        file_b = str(p.get("file_b") or ".env.example").strip()
        import env_vault
        return env_vault.compare_env_files(site["path"], file_a_name=file_a, file_b_name=file_b)

    def api_env_encrypt(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        cipher = str(p.get("cipher") or "AES-256-CBC").strip()
        php_bin = sites.php_binary(site.get("php"))
        import env_vault
        return env_vault.encrypt_env(site["path"], cipher=cipher, php_bin=php_bin)

    def api_env_decrypt(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        key = require(NON_EMPTY_RE, p.get("key"), "encryption key")
        php_bin = sites.php_binary(site.get("php"))
        import env_vault
        return env_vault.decrypt_env(site["path"], key=key, php_bin=php_bin)

    def api_env_diff_server(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        server_id = str(p.get("server_id") or "").strip()
        remote_path = str(p.get("remote_path") or "").rstrip("/")
        if not remote_path:
            target = laravel_dev.get_deploy_target(Path(self.ui_dir).parent / "config", site["name"])
            remote_path = target.get("remote_path", "")
        if not server_id or not remote_path:
            return {"ok": False, "error": "Server ID and remote project path are required."}
        try:
            _, remote_text, _ = self.remote.read_env(server_id, remote_path, ".env")
        except Exception as exc:
            return {"ok": False, "error": f"Failed to read remote .env: {exc}"}
        return laravel_dev.compare_env_with_server(site["path"], remote_text)

    def api_artisan_make(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        make_type = str(p.get("type") or "model").strip()
        name = str(p.get("make_name") or "").strip()
        flags = p.get("flags") or []
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.artisan_make(site["path"], make_type, name, flags=flags, php_bin=php_bin)

    def api_upgrade_check(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        target_major = int(p.get("target_major")) if p.get("target_major") else None
        php_bin = sites.php_binary(site.get("php"))
        return laravel_dev.check_laravel_upgrade(site["path"], target_major=target_major, php_bin=php_bin)

    def api_settings_export(self, p):
        all_sites = sites.list_sites()
        servers_list = []
        for s in self.remote.servers():
            sc = dict(s)
            sc.pop("password", None)
            sc.pop("private_key", None)
            servers_list.append(sc)
        prefs = sites.load_prefs()  # stored in app.json
        prefs.pop("autostart", None)  # a property of this machine, not a setting to carry over
        return {
            "version": "1.0",
            "exported_at": datetime.datetime.now().isoformat(),
            "sites": [
                {"name": s.get("name"), "domain": s.get("domain"), "path": s.get("path"), "php": s.get("php"), "type": s.get("type")}
                for s in all_sites
            ],
            "servers": servers_list,
            "preferences": prefs,
        }

    def api_settings_import(self, p):
        data = p.get("data") or {}
        if not isinstance(data, dict):
            return {"ok": False, "error": "Invalid settings JSON format"}
        prefs = data.get("preferences")
        if isinstance(prefs, dict):
            merged = {**self.prefs, **{k: v for k, v in prefs.items() if k != "autostart"}}
            sites.save_prefs(merged)  # keeps only known keys
            self.prefs = sites.load_prefs()
        for s in data.get("servers", []):
            if isinstance(s, dict) and s.get("id") and s.get("host"):
                self.remote.upsert(s)
        return {"ok": True, "imported_servers": len(data.get("servers", []))}

    def api_sites_uptime(self, p):
        return {"ok": True, "uptime": sites.get_sites_uptime()}

    # ── Visual Package Hub (Feature 14) ───────────────────────────
    def api_packages_list(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        import package_hub
        return package_hub.list_packages(site["path"], php_bin=php_bin)

    def api_packages_outdated(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        force = bool(p.get("force"))
        import package_hub
        return package_hub.check_outdated(site["path"], php_bin=php_bin, force=force)

    def api_packages_audit(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        php_bin = sites.php_binary(site.get("php"))
        force = bool(p.get("force"))
        import package_hub
        return package_hub.audit_packages(site["path"], php_bin=php_bin, force=force)

    def api_packages_manage(self, p):
        site = sites.find_site(require(NAME_RE, p.get("name"), "site name"))
        action = require(NAME_RE, p.get("action"), "action")
        manager = require(NAME_RE, p.get("manager"), "package manager")
        package_name = str(p.get("package") or "").strip()
        dev = bool(p.get("dev"))
        php_bin = sites.php_binary(site.get("php"))
        import package_hub
        return package_hub.manage_package(site["path"], action=action, manager=manager, package_name=package_name, dev=dev, php_bin=php_bin)

    # ── Cloudflare Hub (Feature 15) ──────────────────────────────
    def api_cf_status(self, _p):
        return self.cf.get_status()

    def api_cf_accounts(self, _p):
        return {
            "ok": True,
            "accounts": self.cf.list_stored_accounts(),
            "active_id": self.cf.get_active_account_id(),
        }

    def api_cf_switch_account(self, p):
        account_id = str(p.get("account_id") or "").strip()
        if not account_id:
            return {"ok": False, "error": "Account ID is required"}
        res = self.cf.switch_account(account_id)
        if res.get("ok"):
            res["status"] = self.cf.get_status()
        return res

    def api_cf_remove_account(self, p):
        account_id = str(p.get("account_id") or "").strip()
        if not account_id:
            return {"ok": False, "error": "Account ID is required"}
        res = self.cf.remove_account(account_id)
        if res.get("ok"):
            res["status"] = self.cf.get_status()
        return res

    def api_cf_verify_token(self, p):
        token = str(p.get("token") or "").strip()
        if not token:
            return {"ok": False, "error": "Token is required"}
        return self.cf.verify_token(token)

    def api_cf_save_credentials(self, p):
        token = str(p.get("token") or "").strip()
        account_id = str(p.get("account_id") or "").strip()
        account_name = str(p.get("account_name") or "").strip()
        email = str(p.get("email") or "").strip()
        if not token:
            return {"ok": False, "error": "Token is required"}
        ok = self.cf.save_credentials(token, account_id=account_id, account_name=account_name, email=email)
        return {"ok": ok, "status": self.cf.get_status()}

    def api_cf_disconnect(self, _p):
        return {"ok": self.cf.clear_credentials()}

    def api_cf_zones(self, p):
        page = int(p.get("page", 1))
        per_page = int(p.get("per_page", 50))
        return self.cf.list_zones(page=page, per_page=per_page)

    def api_cf_dns_list(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        if not zone_id:
            return {"ok": False, "error": "zone_id is required"}
        record_type = str(p.get("type") or "").strip()
        name = str(p.get("name") or "").strip()
        page = int(p.get("page", 1))
        return self.cf.list_dns_records(zone_id, record_type=record_type, name=name, page=page)

    def api_cf_dns_save(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        record_id = str(p.get("record_id") or "").strip()
        record_type = str(p.get("type") or "A").strip()
        name = str(p.get("name") or "").strip()
        content = str(p.get("content") or "").strip()
        proxied = bool(p.get("proxied"))
        ttl = int(p.get("ttl", 1))
        priority = int(p["priority"]) if p.get("priority") is not None and str(p.get("priority")).isdigit() else None
        comment = str(p.get("comment") or "").strip()

        if not zone_id or not name or not content:
            return {"ok": False, "error": "zone_id, name, and content are required"}

        if record_id:
            return self.cf.update_dns_record(
                zone_id, record_id, record_type, name, content,
                proxied=proxied, ttl=ttl, priority=priority, comment=comment
            )
        else:
            return self.cf.create_dns_record(
                zone_id, record_type, name, content,
                proxied=proxied, ttl=ttl, priority=priority, comment=comment
            )

    def api_cf_dns_proxy(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        record_id = str(p.get("record_id") or "").strip()
        proxied = bool(p.get("proxied"))
        if not zone_id or not record_id:
            return {"ok": False, "error": "zone_id and record_id are required"}
        return self.cf.toggle_dns_proxy(zone_id, record_id, proxied)

    def api_cf_dns_delete(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        record_id = str(p.get("record_id") or "").strip()
        if not zone_id or not record_id:
            return {"ok": False, "error": "zone_id and record_id are required"}
        return self.cf.delete_dns_record(zone_id, record_id)

    def api_cf_purge_cache(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        purge_everything = bool(p.get("purge_everything", True))
        files = p.get("files")
        if not zone_id:
            return {"ok": False, "error": "zone_id is required"}
        return self.cf.purge_cache(zone_id, purge_everything=purge_everything, files=files)

    def api_cf_dev_mode_get(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        if not zone_id:
            return {"ok": False, "error": "zone_id is required"}
        return self.cf.get_dev_mode(zone_id)

    def api_cf_dev_mode_set(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        enable = bool(p.get("enable"))
        if not zone_id:
            return {"ok": False, "error": "zone_id is required"}
        return self.cf.set_dev_mode(zone_id, enable)

    def api_cf_security_level_get(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        if not zone_id:
            return {"ok": False, "error": "zone_id is required"}
        return self.cf.get_security_level(zone_id)

    def api_cf_security_level_set(self, p):
        zone_id = str(p.get("zone_id") or "").strip()
        level = str(p.get("level") or "").strip()
        if not zone_id or not level:
            return {"ok": False, "error": "zone_id and level are required"}
        return self.cf.set_security_level(zone_id, level)

    def api_cf_r2_buckets(self, _p):
        return self.cf.list_r2_buckets()

    def api_cf_r2_create_bucket(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Bucket name is required"}
        location_hint = str(p.get("location_hint") or "").strip()
        return self.cf.create_r2_bucket(name, location_hint=location_hint)

    def api_cf_r2_delete_bucket(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Bucket name is required"}
        return self.cf.delete_r2_bucket(name)

    def _apply_site_env_updates(self, site_name: str, updates: dict[str, str]):
        site = sites.find_site(require(NAME_RE, site_name, "site name"))
        env_path = Path(site["path"]) / ".env"
        if not env_path.is_file():
            return {"ok": False, "error": f".env file not found at {env_path}"}

        try:
            lines = env_path.read_text(encoding="utf-8").splitlines()
            existing_keys = set()
            new_lines = []
            for line in lines:
                m = re.match(r"^([A-Za-z0-9_]+)=", line)
                if m and m.group(1) in updates:
                    k = m.group(1)
                    existing_keys.add(k)
                    new_lines.append(f"{k}={updates[k]}")
                else:
                    new_lines.append(line)

            for k, v in updates.items():
                if k not in existing_keys:
                    new_lines.append(f"{k}={v}")

            env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
            return {"ok": True, "applied": list(updates.keys())}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def api_cf_r2_apply_site(self, p):
        site_name = str(p.get("site") or "").strip()
        bucket = str(p.get("bucket") or "").strip()
        access_key = str(p.get("access_key") or "").strip()
        secret_key = str(p.get("secret_key") or "").strip()
        if not site_name or not bucket:
            return {"ok": False, "error": "Site and bucket name are required"}

        acc_id = self.cf.load_credentials().get("account_id", "")
        endpoint = f"https://{acc_id}.r2.cloudflarestorage.com" if acc_id else ""

        updates = {
            "FILESYSTEM_DISK": "r2",
            "R2_BUCKET": bucket,
        }
        if endpoint:
            updates["R2_ENDPOINT"] = endpoint
        if access_key:
            updates["R2_ACCESS_KEY_ID"] = access_key
        if secret_key:
            updates["R2_SECRET_ACCESS_KEY"] = secret_key

        return self._apply_site_env_updates(site_name, updates)

    def api_cf_tunnels(self, _p):
        return self.cf.list_account_tunnels()

    def api_cf_tunnel_create(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Tunnel name is required"}
        return self.cf.create_account_tunnel(name)

    def api_cf_tunnel_token(self, p):
        tunnel_id = str(p.get("tunnel_id") or "").strip()
        if not tunnel_id:
            return {"ok": False, "error": "Tunnel ID is required"}
        return self.cf.get_tunnel_token(tunnel_id)

    def api_cf_tunnel_delete(self, p):
        tunnel_id = str(p.get("tunnel_id") or "").strip()
        if not tunnel_id:
            return {"ok": False, "error": "Tunnel ID is required"}
        return self.cf.delete_account_tunnel(tunnel_id)

    def api_cf_tunnel_config_get(self, p):
        tunnel_id = str(p.get("tunnel_id") or "").strip()
        if not tunnel_id:
            return {"ok": False, "error": "Tunnel ID is required"}
        return self.cf.get_tunnel_config(tunnel_id)

    def api_cf_tunnel_config_set(self, p):
        tunnel_id = str(p.get("tunnel_id") or "").strip()
        ingress = p.get("ingress")
        if not tunnel_id or not isinstance(ingress, list):
            return {"ok": False, "error": "tunnel_id and ingress list are required"}
        return self.cf.update_tunnel_config(tunnel_id, ingress, warp_routing=bool(p.get("warp_routing", False)))

    # ── Cloudflare Extended Platform Controls ───────────────────────────────
    @staticmethod
    def _require_cf_zone(p):
        zone_id = str(p.get("zone_id") or "").strip()
        if not zone_id:
            return "", {"ok": False, "error": "zone_id is required"}
        return zone_id, None

    def api_cf_zone_create(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Domain name is required"}
        return self.cf.create_zone(
            name,
            zone_type=str(p.get("zone_type") or "full"),
            jump_start=bool(p.get("jump_start", True)),
        )

    def api_cf_zone_details(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.get_zone_details(zone_id)

    def api_cf_zone_activation_check(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.zone_activation_check(zone_id)

    def api_cf_zone_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.delete_zone(zone_id)

    def api_cf_zone_settings(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.get_zone_settings_bundle(zone_id)

    def api_cf_zone_setting_set(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        setting_id = str(p.get("setting_id") or "").strip()
        if not setting_id:
            return {"ok": False, "error": "setting_id is required"}
        return self.cf.update_zone_setting(zone_id, setting_id, p.get("value"))

    def api_cf_ssl_certs(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        univ = self.cf.get_universal_ssl(zone_id)
        packs = self.cf.list_certificate_packs(zone_id)
        if not univ.get("ok") and not packs.get("ok"):
            return univ
        return {
            "ok": True,
            "universal": univ.get("universal", {}) if univ.get("ok") else {},
            "packs": packs.get("packs", []) if packs.get("ok") else [],
            "packs_error": "" if packs.get("ok") else packs.get("error", ""),
        }

    def api_cf_ssl_universal_set(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.set_universal_ssl(zone_id, bool(p.get("enabled", True)))

    def api_cf_analytics(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.get_zone_analytics(zone_id, days=int(p.get("days", 7) or 7))

    def api_cf_ip_rules(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.list_ip_access_rules(zone_id, page=int(p.get("page", 1) or 1))

    def api_cf_ip_rule_create(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        mode = str(p.get("mode") or "block").strip()
        target = str(p.get("target") or "ip").strip()
        value = str(p.get("value") or "").strip()
        if not value:
            return {"ok": False, "error": "Rule value (IP, range, or country) is required"}
        return self.cf.create_ip_access_rule(zone_id, mode, target, value, notes=str(p.get("notes") or ""))

    def api_cf_ip_rule_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        rule_id = str(p.get("rule_id") or "").strip()
        if err:
            return err
        if not rule_id:
            return {"ok": False, "error": "rule_id is required"}
        return self.cf.delete_ip_access_rule(zone_id, rule_id)

    def api_cf_waf_rules(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.get_waf_custom_rules(zone_id)

    def api_cf_waf_rule_add(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        expr = str(p.get("expression") or "").strip()
        if not expr:
            return {"ok": False, "error": "WAF filter expression is required"}
        return self.cf.add_waf_custom_rule(
            zone_id,
            description=str(p.get("description") or "Custom WAF Rule"),
            expression=expr,
            action=str(p.get("action") or "block"),
            enabled=bool(p.get("enabled", True)),
        )

    def api_cf_waf_rule_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        rule_id = str(p.get("rule_id") or "").strip()
        if err:
            return err
        if not rule_id:
            return {"ok": False, "error": "rule_id is required"}
        return self.cf.delete_waf_custom_rule(zone_id, rule_id)

    def api_cf_bot_get(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.get_bot_management(zone_id)

    def api_cf_bot_set(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.set_bot_management(zone_id, bool(p.get("fight_mode", True)))

    def api_cf_page_rules(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.list_page_rules(zone_id)

    def api_cf_page_rule_create(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        pattern = str(p.get("url_pattern") or "").strip()
        actions = p.get("actions")
        if not pattern or not isinstance(actions, list) or not actions:
            return {"ok": False, "error": "url_pattern and at least one action are required"}
        return self.cf.create_page_rule(
            zone_id,
            url_pattern=pattern,
            actions=actions,
            status=str(p.get("status") or "active"),
            priority=int(p.get("priority", 1) or 1),
        )

    def api_cf_page_rule_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        rule_id = str(p.get("rule_id") or "").strip()
        if err:
            return err
        if not rule_id:
            return {"ok": False, "error": "rule_id is required"}
        return self.cf.delete_page_rule(zone_id, rule_id)

    def api_cf_r2_domain_get(self, p):
        name = str(p.get("name") or "").strip()
        return self.cf.get_r2_managed_domain(name) if name else {"ok": False, "error": "Bucket name is required"}

    def api_cf_r2_domain_set(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Bucket name is required"}
        return self.cf.set_r2_managed_domain(name, bool(p.get("enabled", True)))

    def api_cf_r2_cors_get(self, p):
        name = str(p.get("name") or "").strip()
        return self.cf.get_r2_cors(name) if name else {"ok": False, "error": "Bucket name is required"}

    def api_cf_r2_cors_set(self, p):
        name = str(p.get("name") or "").strip()
        rules = p.get("rules")
        if not name or not isinstance(rules, list):
            return {"ok": False, "error": "Bucket name and CORS rules list are required"}
        return self.cf.set_r2_cors(name, rules)

    def api_cf_workers(self, _p):
        return self.cf.list_workers_scripts()

    def api_cf_worker_delete(self, p):
        name = str(p.get("name") or "").strip()
        return self.cf.delete_worker_script(name) if name else {"ok": False, "error": "Worker script name is required"}

    def api_cf_worker_routes(self, p):
        zone_id, err = self._require_cf_zone(p)
        return err or self.cf.list_worker_routes(zone_id)

    def api_cf_worker_route_create(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        pattern = str(p.get("pattern") or "").strip()
        script = str(p.get("script") or "").strip()
        if not pattern:
            return {"ok": False, "error": "Route pattern is required"}
        return self.cf.create_worker_route(zone_id, pattern, script)

    def api_cf_worker_route_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        route_id = str(p.get("route_id") or "").strip()
        if err:
            return err
        if not route_id:
            return {"ok": False, "error": "route_id is required"}
        return self.cf.delete_worker_route(zone_id, route_id)

    def api_cf_kv_namespaces(self, p):
        return self.cf.list_kv_namespaces(page=int(p.get("page", 1) or 1))

    def api_cf_kv_namespace_create(self, p):
        title = str(p.get("title") or "").strip()
        return self.cf.create_kv_namespace(title) if title else {"ok": False, "error": "Namespace title is required"}

    def api_cf_kv_namespace_delete(self, p):
        nid = str(p.get("namespace_id") or "").strip()
        return self.cf.delete_kv_namespace(nid) if nid else {"ok": False, "error": "namespace_id is required"}

    def api_cf_kv_keys(self, p):
        nid = str(p.get("namespace_id") or "").strip()
        if not nid:
            return {"ok": False, "error": "namespace_id is required"}
        return self.cf.list_kv_keys(nid, prefix=str(p.get("prefix") or ""))

    def api_cf_kv_get(self, p):
        nid = str(p.get("namespace_id") or "").strip()
        key = str(p.get("key") or "")
        if not nid or not key:
            return {"ok": False, "error": "namespace_id and key are required"}
        return self.cf.get_kv_value(nid, key)

    def api_cf_kv_put(self, p):
        nid = str(p.get("namespace_id") or "").strip()
        key = str(p.get("key") or "").strip()
        value = str(p.get("value") if p.get("value") is not None else "")
        if not nid or not key:
            return {"ok": False, "error": "namespace_id and key are required"}
        return self.cf.put_kv_value(nid, key, value)

    def api_cf_kv_delete(self, p):
        nid = str(p.get("namespace_id") or "").strip()
        key = str(p.get("key") or "").strip()
        if not nid or not key:
            return {"ok": False, "error": "namespace_id and key are required"}
        return self.cf.delete_kv_value(nid, key)

    def api_cf_pages_projects(self, _p):
        return self.cf.list_pages_projects()

    def api_cf_pages_deployments(self, p):
        proj = str(p.get("project") or "").strip()
        return self.cf.list_pages_deployments(proj) if proj else {"ok": False, "error": "project is required"}

    def api_cf_pages_deploy(self, p):
        proj = str(p.get("project") or "").strip()
        return self.cf.create_pages_deployment(proj) if proj else {"ok": False, "error": "project is required"}

    def api_cf_pages_retry(self, p):
        proj = str(p.get("project") or "").strip()
        did = str(p.get("deployment_id") or "").strip()
        if not proj or not did:
            return {"ok": False, "error": "project and deployment_id are required"}
        return self.cf.retry_pages_deployment(proj, did)

    def api_cf_pages_rollback(self, p):
        proj = str(p.get("project") or "").strip()
        did = str(p.get("deployment_id") or "").strip()
        if not proj or not did:
            return {"ok": False, "error": "project and deployment_id are required"}
        return self.cf.rollback_pages_deployment(proj, did)

    def api_cf_d1_list(self, _p):
        return self.cf.list_d1_databases()

    def api_cf_d1_create(self, p):
        name = str(p.get("name") or "").strip()
        if not name:
            return {"ok": False, "error": "Database name is required"}
        return self.cf.create_d1_database(name, primary_location_hint=str(p.get("location") or ""))

    def api_cf_d1_delete(self, p):
        did = str(p.get("database_id") or "").strip()
        return self.cf.delete_d1_database(did) if did else {"ok": False, "error": "database_id is required"}

    def api_cf_d1_query(self, p):
        did = str(p.get("database_id") or "").strip()
        sql = str(p.get("sql") or "").strip()
        if not did or not sql:
            return {"ok": False, "error": "database_id and sql are required"}
        return self.cf.query_d1_database(did, sql, params=p.get("params") if isinstance(p.get("params"), list) else None)

    def api_cf_turnstile_list(self, _p):
        return self.cf.list_turnstile_widgets()

    def api_cf_turnstile_create(self, p):
        name = str(p.get("name") or "").strip()
        domains_raw = p.get("domains")
        if isinstance(domains_raw, str):
            domains = [d.strip() for d in domains_raw.split(",") if d.strip()]
        elif isinstance(domains_raw, list):
            domains = [str(d).strip() for d in domains_raw if str(d).strip()]
        else:
            domains = []
        if not name or not domains:
            return {"ok": False, "error": "Widget name and at least one domain are required"}
        return self.cf.create_turnstile_widget(name, domains, mode=str(p.get("mode") or "managed"))

    def api_cf_turnstile_delete(self, p):
        skey = str(p.get("sitekey") or "").strip()
        return self.cf.delete_turnstile_widget(skey) if skey else {"ok": False, "error": "sitekey is required"}

    def api_cf_turnstile_apply_site(self, p):
        site_name = str(p.get("site") or "").strip()
        sitekey = str(p.get("sitekey") or "").strip()
        secret = str(p.get("secret") or "").strip()
        if not site_name or not sitekey:
            return {"ok": False, "error": "site and sitekey are required"}
        updates = {"TURNSTILE_SITE_KEY": sitekey}
        if secret:
            updates["TURNSTILE_SECRET_KEY"] = secret
        return self._apply_site_env_updates(site_name, updates)

    def api_cf_email_rules(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        st = self.cf.get_email_routing_status(zone_id)
        rules = self.cf.list_email_routing_rules(zone_id)
        if not rules.get("ok") and not st.get("ok"):
            return rules
        return {
            "ok": True,
            "routing": st.get("routing", {}) if st.get("ok") else {},
            "rules": rules.get("rules", []) if rules.get("ok") else [],
            "rules_error": "" if rules.get("ok") else rules.get("error", ""),
        }

    def api_cf_email_rule_create(self, p):
        zone_id, err = self._require_cf_zone(p)
        if err:
            return err
        custom_addr = str(p.get("custom_address") or "").strip()
        forward_to = str(p.get("forward_to") or "").strip()
        if not custom_addr or not forward_to:
            return {"ok": False, "error": "custom_address and forward_to are required"}
        return self.cf.create_email_routing_rule(
            zone_id,
            name=str(p.get("name") or f"Forward {custom_addr}"),
            custom_address=custom_addr,
            forward_to=forward_to,
            enabled=bool(p.get("enabled", True)),
        )

    def api_cf_email_rule_toggle(self, p):
        zone_id, err = self._require_cf_zone(p)
        rule_id = str(p.get("rule_id") or "").strip()
        custom_addr = str(p.get("custom_address") or "").strip()
        forward_to = str(p.get("forward_to") or "").strip()
        if err:
            return err
        if not rule_id or not custom_addr or not forward_to:
            return {"ok": False, "error": "rule_id, custom_address, and forward_to are required"}
        return self.cf.toggle_email_routing_rule(
            zone_id,
            rule_id=rule_id,
            enabled=bool(p.get("enabled", True)),
            name=str(p.get("name") or f"Forward {custom_addr}"),
            custom_address=custom_addr,
            forward_to=forward_to,
        )

    def api_cf_email_rule_delete(self, p):
        zone_id, err = self._require_cf_zone(p)
        rule_id = str(p.get("rule_id") or "").strip()
        if err:
            return err
        if not rule_id:
            return {"ok": False, "error": "rule_id is required"}
        return self.cf.delete_email_routing_rule(zone_id, rule_id)

    def api_cf_browser_open(self, p):
        url = str(p.get("url") or "https://dash.cloudflare.com").strip()
        if not re.match(r"^https?://", url):
            url = "https://dash.cloudflare.com"
        if hasattr(self.shell, "open_cf_browser"):
            self.shell.open_cf_browser(url)
            return {"ok": True, "embedded": True, "url": url}
        osutil.open_path(url)
        return {"ok": True, "embedded": False, "url": url}

    def api_cf_browser_close(self, _p):
        if hasattr(self.shell, "close_cf_browser"):
            self.shell.close_cf_browser()
        return {"ok": True}

    def api_cf_browser_nav(self, p):
        action = str(p.get("action") or "reload")
        url = str(p.get("url") or "")
        if hasattr(self.shell, "nav_cf_browser"):
            self.shell.nav_cf_browser(action=action, url=url)
            return {"ok": True}
        return {"ok": False, "error": "Embedded browser not available"}

    def api_cf_browser_status(self, _p):
        if hasattr(self.shell, "get_cf_browser_status"):
            return self.shell.get_cf_browser_status()
        return {"ok": True, "supported": False, "embedded": False, "active": False, "url": ""}

    # ── GitHub Hub (Feature 16) ──────────────────────────────────
    def api_gh_status(self, _p):
        return self.gh.get_status()

    def api_gh_accounts(self, _p):
        return {
            "ok": True,
            "accounts": self.gh.list_stored_accounts(),
            "active_id": self.gh.get_active_account_id(),
        }

    def api_gh_switch_account(self, p):
        account_id = str(p.get("account_id") or "").strip()
        if not account_id:
            return {"ok": False, "error": "Account ID is required"}
        res = self.gh.switch_account(account_id)
        if res.get("ok"):
            res["status"] = self.gh.get_status()
        return res

    def api_gh_remove_account(self, p):
        account_id = str(p.get("account_id") or "").strip()
        if not account_id:
            return {"ok": False, "error": "Account ID is required"}
        res = self.gh.remove_account(account_id)
        if res.get("ok"):
            res["status"] = self.gh.get_status()
        return res

    def api_gh_verify_token(self, p):
        token = str(p.get("token") or "").strip()
        if not token:
            return {"ok": False, "error": "Token is required"}
        return self.gh.verify_token(token)

    def api_gh_save_credentials(self, p):
        token = str(p.get("token") or "").strip()
        username = str(p.get("username") or "").strip()
        account_name = str(p.get("account_name") or "").strip()
        avatar_url = str(p.get("avatar_url") or "").strip()
        email = str(p.get("email") or "").strip()
        scopes = p.get("scopes") or []
        if not token:
            return {"ok": False, "error": "Token is required"}
        try:
            ok = self.gh.save_credentials(
                token=token,
                username=username,
                account_name=account_name,
                avatar_url=avatar_url,
                email=email,
                scopes=scopes,
                make_active=True,
            )
        except VaultError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": ok, "status": self.gh.get_status()}

    def api_gh_disconnect(self, _p):
        return {"ok": self.gh.clear_credentials()}

    def api_gh_repos(self, p):
        visibility = str(p.get("visibility") or "all").strip()
        affiliation = str(p.get("affiliation") or "owner,collaborator,organization_member").strip()
        sort = str(p.get("sort") or "updated").strip()
        direction = str(p.get("direction") or "desc").strip()
        page = int(p.get("page", 1))
        per_page = int(p.get("per_page", 30))
        return self.gh.list_repos(
            visibility=visibility,
            affiliation=affiliation,
            sort=sort,
            direction=direction,
            page=page,
            per_page=per_page,
        )

    def api_gh_create_repo(self, p):
        name = str(p.get("name") or "").strip()
        description = str(p.get("description") or "").strip()
        private = bool(p.get("private", True))
        auto_init = bool(p.get("auto_init", False))
        gitignore_template = str(p.get("gitignore_template") or "").strip()
        license_template = str(p.get("license_template") or "").strip()
        if not name:
            return {"ok": False, "error": "Repository name is required"}
        return self.gh.create_repo(
            name=name,
            description=description,
            private=private,
            auto_init=auto_init,
            gitignore_template=gitignore_template,
            license_template=license_template,
        )

    def api_gh_delete_repo(self, p):
        full_name = str(p.get("full_name") or "").strip()
        if not full_name:
            return {"ok": False, "error": "Repository full name is required"}
        return self.gh.delete_repo(full_name)

    def api_gh_clone_repo(self, p):
        repo_full_name = str(p.get("repo_full_name") or "").strip()
        target_dir = str(p.get("target_dir") or "").strip()
        if not repo_full_name:
            return {"ok": False, "error": "Repository full name is required"}
        return self.gh.clone_repo(repo_full_name, target_dir)

    def api_gh_branches(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        if not owner or not repo:
            return {"ok": False, "error": "Owner and repository are required"}
        return self.gh.list_branches(owner, repo)

    def api_gh_pulls(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        state = str(p.get("state") or "open").strip()
        page = int(p.get("page", 1))
        per_page = int(p.get("per_page", 30))
        if not owner or not repo:
            return {"ok": False, "error": "Owner and repository are required"}
        return self.gh.list_pulls(owner, repo, state=state, page=page, per_page=per_page)

    def api_gh_create_pull(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        title = str(p.get("title") or "").strip()
        head = str(p.get("head") or "").strip()
        base = str(p.get("base") or "main").strip()
        body = str(p.get("body") or "").strip()
        if not owner or not repo or not title or not head:
            return {"ok": False, "error": "Owner, repo, title, and head branch are required"}
        return self.gh.create_pull(owner, repo, title, head, base=base, body=body)

    def api_gh_merge_pull(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        pull_number = int(p.get("pull_number", 0))
        commit_title = str(p.get("commit_title") or "").strip()
        commit_message = str(p.get("commit_message") or "").strip()
        merge_method = str(p.get("merge_method") or "merge").strip()
        if not owner or not repo or not pull_number:
            return {"ok": False, "error": "Owner, repo, and pull_number are required"}
        return self.gh.merge_pull(
            owner, repo, pull_number,
            commit_title=commit_title,
            commit_message=commit_message,
            merge_method=merge_method,
        )

    def api_gh_close_pull(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        pull_number = int(p.get("pull_number", 0))
        if not owner or not repo or not pull_number:
            return {"ok": False, "error": "Owner, repo, and pull_number are required"}
        return self.gh.close_pull(owner, repo, pull_number)

    def api_gh_issues(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        state = str(p.get("state") or "open").strip()
        page = int(p.get("page", 1))
        per_page = int(p.get("per_page", 30))
        if not owner or not repo:
            return {"ok": False, "error": "Owner and repository are required"}
        return self.gh.list_issues(owner, repo, state=state, page=page, per_page=per_page)

    def api_gh_create_issue(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        title = str(p.get("title") or "").strip()
        body = str(p.get("body") or "").strip()
        labels = p.get("labels")
        assignees = p.get("assignees")
        if not owner or not repo or not title:
            return {"ok": False, "error": "Owner, repo, and issue title are required"}
        return self.gh.create_issue(owner, repo, title, body=body, labels=labels, assignees=assignees)

    def api_gh_close_issue(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        issue_number = int(p.get("issue_number", 0))
        state = str(p.get("state") or "closed").strip()
        state_reason = str(p.get("state_reason") or "completed").strip()
        if not owner or not repo or not issue_number:
            return {"ok": False, "error": "Owner, repo, and issue_number are required"}
        return self.gh.close_issue(owner, repo, issue_number, state=state, state_reason=state_reason)

    def api_gh_actions(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        branch = str(p.get("branch") or "").strip()
        event = str(p.get("event") or "").strip()
        status = str(p.get("status") or "").strip()
        page = int(p.get("page", 1))
        per_page = int(p.get("per_page", 30))
        if not owner or not repo:
            return {"ok": False, "error": "Owner and repository are required"}
        return self.gh.list_workflow_runs(
            owner, repo,
            branch=branch,
            event=event,
            status=status,
            page=page,
            per_page=per_page,
        )

    def api_gh_trigger_workflow(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        workflow_id = str(p.get("workflow_id") or "").strip()
        ref = str(p.get("ref") or "main").strip()
        inputs = p.get("inputs")
        if not owner or not repo or not workflow_id:
            return {"ok": False, "error": "Owner, repo, and workflow_id are required"}
        return self.gh.trigger_workflow(owner, repo, workflow_id, ref=ref, inputs=inputs)

    @staticmethod
    def _gh_site_target(p):
        """A site's real folder: sites may live anywhere, not only in ~/Sites."""
        path = str(p.get("path") or "").strip()
        if path and os.path.isabs(path) and os.path.isdir(path):
            return path
        name = str(p.get("site") or "").strip()
        found = next((s for s in sites.list_sites() if s.get("name") == name), None) if name else None
        return str(found["path"]) if found and found.get("path") else name

    def api_gh_site_git_status(self, p):
        site = self._gh_site_target(p)
        if not site:
            return {"ok": False, "error": "Site name or path is required"}
        return self.gh.get_site_git_status(site)

    def api_gh_publish_site(self, p):
        site = self._gh_site_target(p)
        repo_name = str(p.get("repo_name") or "").strip()
        private = bool(p.get("private", True))
        description = str(p.get("description") or "").strip()
        if not site:
            return {"ok": False, "error": "Site name or path is required"}
        return self.gh.publish_site(site, repo_name=repo_name, private=private, description=description)

    def api_gh_link_site(self, p):
        site = self._gh_site_target(p)
        repo_full_name = str(p.get("repo_full_name") or "").strip()
        if not site or not repo_full_name:
            return {"ok": False, "error": "Site name and repo_full_name are required"}
        return self.gh.link_site(site, repo_full_name)

    def api_gh_ssh_keys(self, _p):
        return self.gh.list_ssh_keys()

    def api_gh_add_deploy_key(self, p):
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        title = str(p.get("title") or "").strip()
        key = str(p.get("key") or "").strip()
        read_only = bool(p.get("read_only", True))
        if not owner or not repo or not title or not key:
            return {"ok": False, "error": "Owner, repo, title, and SSH key are required"}
        return self.gh.add_deploy_key(owner, repo, title, key, read_only=read_only)

    # ── Extended GitHub Explorer, PR/Issue/CI Details & Embedded Web Browser ─

    @staticmethod
    def _gh_repo_parts(p: dict) -> tuple[str, str, dict | None]:
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        full = str(p.get("full_name") or "").strip()
        if (not owner or not repo) and "/" in full:
            owner, repo = full.split("/", 1)
            owner, repo = owner.strip(), repo.strip()
        if not owner or not repo:
            return "", "", {"ok": False, "error": "Owner and repository are required"}
        return owner, repo, None

    def api_gh_repo_detail(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo(o, r)

    def api_gh_tags(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_tags(o, r, page=int(p.get("page", 1)), per_page=int(p.get("per_page", 30)))

    def api_gh_languages(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo_languages(o, r)

    def api_gh_contents(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo_contents(o, r, path=str(p.get("path") or ""), ref=str(p.get("ref") or ""))

    def api_gh_image(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo_image(o, r, path=str(p.get("path") or ""), ref=str(p.get("ref") or ""))

    def api_gh_readme(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo_readme(
            o, r, ref=str(p.get("ref") or ""), render_html=bool(p.get("render_html", True))
        )

    def api_gh_tree(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_repo_tree(
            o, r, ref=str(p.get("ref") or "main"), recursive=bool(p.get("recursive", True))
        )

    def api_gh_markdown(self, p):
        return self.gh.render_markdown(
            str(p.get("text") or ""),
            context_repo=str(p.get("context_repo") or ""),
            mode=str(p.get("mode") or "gfm"),
        )

    def api_gh_file_save(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.update_or_create_file(
            o, r,
            path=str(p.get("path") or ""),
            content=str(p.get("content") or ""),
            message=str(p.get("message") or ""),
            branch=str(p.get("branch") or ""),
            sha=str(p.get("sha") or ""),
        )

    def api_gh_file_delete(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.delete_file(
            o, r,
            path=str(p.get("path") or ""),
            message=str(p.get("message") or ""),
            sha=str(p.get("sha") or ""),
            branch=str(p.get("branch") or ""),
        )

    def api_gh_commits(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_commits(
            o, r,
            sha=str(p.get("sha") or ""),
            path=str(p.get("path") or ""),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 30)),
        )

    def api_gh_commit_detail(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        sha = str(p.get("sha") or "").strip()
        if not sha:
            return {"ok": False, "error": "Commit SHA is required"}
        return self.gh.get_commit_detail(o, r, sha)

    def api_gh_compare(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        base = str(p.get("base") or "").strip()
        head = str(p.get("head") or "").strip()
        if not base or not head:
            return {"ok": False, "error": "Base and head refs are required"}
        return self.gh.compare_refs(o, r, base, head)

    def api_gh_releases(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_releases(o, r, page=int(p.get("page", 1)), per_page=int(p.get("per_page", 20)))

    def api_gh_create_release(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        tag = str(p.get("tag_name") or "").strip()
        if not tag:
            return {"ok": False, "error": "Tag name is required"}
        return self.gh.create_release(
            o, r, tag,
            name=str(p.get("name") or ""),
            body=str(p.get("body") or ""),
            draft=bool(p.get("draft", False)),
            prerelease=bool(p.get("prerelease", False)),
            target_commitish=str(p.get("target_commitish") or ""),
        )

    def api_gh_delete_release(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        rid = int(p.get("release_id", 0))
        if not rid:
            return {"ok": False, "error": "release_id is required"}
        return self.gh.delete_release(o, r, rid)

    def api_gh_contributors(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_contributors(o, r, per_page=int(p.get("per_page", 30)))

    def api_gh_star_status(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.is_repo_starred(o, r)

    def api_gh_star_toggle(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        starred = bool(p.get("starred", False))
        return self.gh.unstar_repo(o, r) if starred else self.gh.star_repo(o, r)

    def api_gh_fork(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.fork_repo(o, r, organization=str(p.get("organization") or ""))

    def api_gh_repo_update(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.update_repo_settings(o, r, p.get("updates") or {})

    def api_gh_webhooks(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_repo_webhooks(o, r)

    def api_gh_webhook_create(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        url = str(p.get("url") or "").strip()
        if not url:
            return {"ok": False, "error": "Webhook payload URL is required"}
        return self.gh.create_repo_webhook(
            o, r, url,
            events=p.get("events") or ["push"],
            secret=str(p.get("secret") or ""),
            active=bool(p.get("active", True)),
        )

    def api_gh_webhook_delete(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        hid = int(p.get("hook_id", 0))
        if not hid:
            return {"ok": False, "error": "hook_id is required"}
        return self.gh.delete_repo_webhook(o, r, hid)

    def api_gh_collaborators(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_collaborators(o, r)

    def api_gh_deploy_keys(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_deploy_keys(o, r)

    def api_gh_delete_deploy_key(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        kid = int(p.get("key_id", 0))
        if not kid:
            return {"ok": False, "error": "key_id is required"}
        return self.gh.delete_deploy_key(o, r, kid)

    def api_gh_security_alerts(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_dependabot_alerts(o, r, state=str(p.get("state") or "open"))

    def api_gh_pull_detail(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_pull_detail(o, r, int(p.get("pull_number", 0)))

    def api_gh_pull_commits(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_pull_commits(o, r, int(p.get("pull_number", 0)), page=int(p.get("page", 1)))

    def api_gh_pull_files(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_pull_files(o, r, int(p.get("pull_number", 0)), page=int(p.get("page", 1)))

    def api_gh_pull_reviews(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_pull_reviews(o, r, int(p.get("pull_number", 0)))

    def api_gh_pull_review_create(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.create_pull_review(
            o, r, int(p.get("pull_number", 0)),
            event=str(p.get("event") or "COMMENT"),
            body=str(p.get("body") or ""),
            comments=p.get("comments"),
        )

    def api_gh_pull_update_branch(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.update_pull_branch(
            o, r, int(p.get("pull_number", 0)), expected_head_sha=str(p.get("expected_head_sha") or "")
        )

    def api_gh_check_runs(self, p):
        o, r, err = self._gh_repo_parts(p)
        if err:
            return err
        ref = str(p.get("ref") or "").strip()
        if not ref:
            return {"ok": False, "error": "Commit ref is required"}
        return self.gh.list_check_runs(o, r, ref)

    def api_gh_issue_detail(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_issue_detail(o, r, int(p.get("issue_number", 0)))

    def api_gh_issue_comments(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_issue_comments(o, r, int(p.get("issue_number", 0)), page=int(p.get("page", 1)))

    def api_gh_issue_comment_create(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.create_issue_comment(o, r, int(p.get("issue_number", 0)), str(p.get("body") or ""))

    def api_gh_issue_update(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.update_issue(
            o, r, int(p.get("issue_number", 0)),
            title=p.get("title"),
            body=p.get("body"),
            state=p.get("state"),
            state_reason=p.get("state_reason"),
            labels=p.get("labels"),
            assignees=p.get("assignees"),
        )

    def api_gh_labels(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_repo_labels(o, r)

    def api_gh_workflows(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_workflows(o, r)

    def api_gh_workflow_jobs(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_workflow_jobs(o, r, int(p.get("run_id", 0)))

    def api_gh_job_logs(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.get_job_logs(o, r, int(p.get("job_id", 0)))

    def api_gh_workflow_rerun(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.rerun_workflow(o, r, int(p.get("run_id", 0)), failed_only=bool(p.get("failed_only", False)))

    def api_gh_workflow_cancel(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.cancel_workflow_run(o, r, int(p.get("run_id", 0)))

    def api_gh_run_artifacts(self, p):
        o, r, err = self._gh_repo_parts(p)
        return err or self.gh.list_run_artifacts(o, r, int(p.get("run_id", 0)))

    def api_gh_notifications(self, p):
        return self.gh.list_notifications(
            all_notifs=bool(p.get("all", False)),
            participating=bool(p.get("participating", False)),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 30)),
        )

    def api_gh_notification_read(self, p):
        tid = str(p.get("thread_id") or "").strip()
        if not tid:
            return {"ok": False, "error": "thread_id is required"}
        return self.gh.mark_notification_read(tid)

    def api_gh_notifications_read_all(self, _p):
        return self.gh.mark_all_notifications_read()

    def api_gh_orgs(self, _p):
        return self.gh.list_orgs()

    def api_gh_org_repos(self, p):
        org = str(p.get("org") or "").strip()
        if not org:
            return {"ok": False, "error": "Organization login is required"}
        return self.gh.list_org_repos(
            org,
            repo_type=str(p.get("type") or "all"),
            sort=str(p.get("sort") or "updated"),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 30)),
        )

    def api_gh_org_members(self, p):
        org = str(p.get("org") or "").strip()
        if not org:
            return {"ok": False, "error": "Organization login is required"}
        return self.gh.list_org_members(org, page=int(p.get("page", 1)))

    def api_gh_search(self, p):
        return self.gh.search_github(
            kind=str(p.get("kind") or "repositories"),
            q=str(p.get("q") or ""),
            sort=str(p.get("sort") or ""),
            order=str(p.get("order") or "desc"),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 25)),
        )

    def api_gh_gists(self, p):
        return self.gh.list_gists(page=int(p.get("page", 1)), per_page=int(p.get("per_page", 30)))

    def api_gh_gist_detail(self, p):
        gid = str(p.get("gist_id") or "").strip()
        if not gid:
            return {"ok": False, "error": "gist_id is required"}
        return self.gh.get_gist(gid)

    def api_gh_gist_create(self, p):
        return self.gh.create_gist(
            files=p.get("files") or {},
            description=str(p.get("description") or ""),
            public=bool(p.get("public", False)),
        )

    def api_gh_gist_update(self, p):
        gid = str(p.get("gist_id") or "").strip()
        if not gid:
            return {"ok": False, "error": "gist_id is required"}
        return self.gh.update_gist(gid, files=p.get("files"), description=p.get("description"))

    def api_gh_profile(self, p):
        return self.gh.get_user_profile(str(p.get("username") or ""))

    def api_gh_starred(self, p):
        return self.gh.list_starred_repos(
            username=str(p.get("username") or ""),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 30)),
        )

    def api_gh_events(self, p):
        return self.gh.list_user_events(
            username=str(p.get("username") or ""),
            received=bool(p.get("received", True)),
            page=int(p.get("page", 1)),
            per_page=int(p.get("per_page", 30)),
        )

    def api_gh_browser_open(self, p):
        url = str(p.get("url") or "https://github.com").strip()
        if not re.match(r"^https?://", url):
            url = "https://github.com"
        if hasattr(self.shell, "open_github_browser"):
            self.shell.open_github_browser(url)
            return {"ok": True, "embedded": True, "url": url}
        osutil.open_path(url)
        return {"ok": True, "embedded": False, "url": url}

    def api_gh_browser_close(self, _p):
        if hasattr(self.shell, "close_github_browser"):
            self.shell.close_github_browser()
        return {"ok": True}

    def api_gh_browser_nav(self, p):
        action = str(p.get("action") or "reload")
        url = str(p.get("url") or "")
        if hasattr(self.shell, "nav_github_browser"):
            self.shell.nav_github_browser(action=action, url=url)
            return {"ok": True}
        return {"ok": False, "error": "Embedded browser not available"}

    def api_gh_browser_status(self, _p):
        if hasattr(self.shell, "get_github_browser_status"):
            return self.shell.get_github_browser_status()
        return {"ok": True, "supported": False, "embedded": False, "active": False, "url": "", "repo": ""}

    # ── GitHub CI/CD, Actions Secrets/Variables, Environments & VPS Linker ─

    def api_gh_repo_capabilities(self, p):
        return self.gh.get_repo_capabilities(p.get("owner", ""), p.get("repo", ""))

    def api_gh_cicd_inspect(self, p):
        return self.gh.inspect_repo_cicd(p.get("owner", ""), p.get("repo", ""), ref=str(p.get("ref") or ""))

    def api_gh_cicd_preview_yaml(self, p):
        yaml_text = self.gh.build_cicd_workflow_yaml(
            stack=str(p.get("stack") or "laravel"),
            branch=str(p.get("branch") or "main"),
            strategy=str(p.get("strategy") or "ci_build_upload"),
            environment=str(p.get("environment") or ""),
            health_path=str(p.get("health_path") if p.get("health_path") is not None else "/"),
            php_version=str(p.get("php_version") or "8.3"),
            node_version=str(p.get("node_version") or "20"),
        )
        return {"ok": True, "yaml": yaml_text}

    def api_gh_secrets_list(self, p):
        return self.gh.list_repo_secrets(p.get("owner", ""), p.get("repo", ""), env_name=str(p.get("env") or ""))

    def api_gh_secret_upsert(self, p):
        return self.gh.upsert_repo_secret(
            p.get("owner", ""), p.get("repo", ""),
            p.get("name", ""), p.get("value", ""),
            env_name=str(p.get("env") or ""),
        )

    def api_gh_secret_delete(self, p):
        return self.gh.delete_repo_secret(
            p.get("owner", ""), p.get("repo", ""),
            p.get("name", ""), env_name=str(p.get("env") or ""),
        )

    def api_gh_variables_list(self, p):
        return self.gh.list_repo_variables(p.get("owner", ""), p.get("repo", ""), env_name=str(p.get("env") or ""))

    def api_gh_variable_upsert(self, p):
        return self.gh.upsert_repo_variable(
            p.get("owner", ""), p.get("repo", ""),
            p.get("name", ""), p.get("value", ""),
            env_name=str(p.get("env") or ""),
        )

    def api_gh_variable_delete(self, p):
        return self.gh.delete_repo_variable(
            p.get("owner", ""), p.get("repo", ""),
            p.get("name", ""), env_name=str(p.get("env") or ""),
        )

    def api_gh_environments_list(self, p):
        return self.gh.list_environments(p.get("owner", ""), p.get("repo", ""))

    def api_gh_environment_upsert(self, p):
        return self.gh.upsert_environment(p.get("owner", ""), p.get("repo", ""), p.get("env", ""))

    def api_gh_environment_delete(self, p):
        return self.gh.delete_environment(p.get("owner", ""), p.get("repo", ""), p.get("env", ""))

    def api_gh_env_bulk_parse(self, p):
        """Parse .env text or a local project's .env into classified Secret vs Variable candidates."""
        raw_text = str(p.get("env_text") or "")
        if not raw_text and p.get("local_site"):
            for s in sites.list_sites():
                if s.get("name") == p.get("local_site"):
                    env_file = Path(s["path"]) / ".env"
                    if env_file.is_file():
                        raw_text = env_file.read_text(encoding="utf-8", errors="replace")
                    break
        parsed = laravel_dev.parse_env_text(raw_text)
        items = [
            {
                "key": k,
                "value": v,
                "kind": "secret" if laravel_dev.is_secret_env_key(k) else "variable",
            }
            for k, v in parsed.items()
        ]
        return {"ok": True, "items": items}

    def api_gh_env_bulk_import(self, p):
        """Bulk-upload classified Env Keys to GitHub Actions Secrets and Variables."""
        owner = str(p.get("owner") or "")
        repo = str(p.get("repo") or "")
        env_name = str(p.get("env") or "")
        items = p.get("items") or []
        if not owner or not repo:
            return {"ok": False, "error": "owner and repo are required."}
        if env_name:
            self.gh.upsert_environment(owner, repo, env_name)
        secrets_saved, vars_saved, errors = [], [], []
        for it in items:
            key = str(it.get("key") or "").strip()
            val = str(it.get("value") if it.get("value") is not None else "")
            kind = str(it.get("kind") or "variable").lower()
            if not key or kind == "skip":
                continue
            try:
                if kind == "secret":
                    res = self.gh.upsert_repo_secret(owner, repo, key, val, env_name=env_name)
                    if res.get("ok"):
                        secrets_saved.append(key)
                    else:
                        errors.append(f"{key}: {res.get('error') or 'Secret upload failed'}")
                else:
                    res = self.gh.upsert_repo_variable(owner, repo, key, val, env_name=env_name)
                    if res.get("ok"):
                        vars_saved.append(key)
                    else:
                        errors.append(f"{key}: {res.get('error') or 'Variable upload failed'}")
            except Exception as exc:
                errors.append(f"{key}: {exc}")
        return {
            "ok": len(errors) == 0 or bool(secrets_saved or vars_saved),
            "secrets_saved": secrets_saved,
            "variables_saved": vars_saved,
            "errors": errors,
        }

    def _resolve_ssh_connection_details(self, server: dict) -> tuple[str, str, str]:
        """Resolve an SSH alias from ~/.ssh/config into reachable hostname, user, and port for CI."""
        host = str(server.get("host") or "").strip()
        user = str(server.get("user") or "").strip() or "root"
        port = str(server.get("port") or "").strip() or "22"
        if shutil.which("ssh") and host:
            try:
                res = subprocess.run(
                    ["ssh", "-G", host],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=3,
                )
                if res.returncode == 0:
                    cfg = {}
                    for ln in res.stdout.splitlines():
                        parts = ln.split(None, 1)
                        if len(parts) == 2:
                            cfg[parts[0].lower()] = parts[1].strip()
                    if not re.match(r"^\d+\.\d+\.\d+\.\d+$", host) and "." not in host and cfg.get("hostname"):
                        host = cfg["hostname"]
                    if not server.get("user") and cfg.get("user"):
                        user = cfg["user"]
                    if not server.get("port") and cfg.get("port"):
                        port = cfg["port"]
            except Exception:
                pass
        return host, user, port

    def api_gh_vps_bind(self, p):
        """1-Click link a GitHub repository to a saved SSH VPS server with CI/CD & Secrets."""
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        server_id = str(p.get("server_id") or "").strip()
        domain = str(p.get("domain") or "").strip()
        deploy_path = str(p.get("deploy_path") or (f"/var/www/{domain}" if domain else f"/var/www/{repo}")).strip()
        stack = str(p.get("stack") or "laravel").strip()
        branch = str(p.get("branch") or "main").strip()
        port = str(int(p.get("port") or (8000 if stack == "python" else 3000)))
        health_path = str(p.get("health_path") if p.get("health_path") is not None else ("/up" if stack == "laravel" else "/")).strip()
        strategy = str(p.get("strategy") or "ci_build_upload").strip()
        environment = str(p.get("environment") or "").strip()
        workflow_path = str(p.get("workflow_path") or ".github/workflows/laravel-dev-deploy.yml").strip()
        custom_yaml = str(p.get("workflow_yaml") or "").strip()
        scaffold_remote = bool(p.get("scaffold_remote", True))

        if not owner or not repo or not server_id:
            return {"ok": False, "error": "owner, repo, and server_id are required."}

        caps = self.gh.get_repo_capabilities(owner, repo)
        if not caps.get("ok"):
            return caps
        if not caps.get("can_manage_secrets") or not caps.get("can_edit_workflows"):
            return {
                "ok": False,
                "error": caps.get("read_only_reason") or "Missing GitHub permissions to configure CI/CD Secrets or Workflows.",
                "capabilities": caps,
            }

        server = self.remote.get(server_id)
        vps_host, vps_user, vps_port = self._resolve_ssh_connection_details(server)
        key_tag = f"# laravel-dev-ci:{owner}/{repo}"
        steps_log = []

        # 1. Generate ephemeral ed25519 SSH keypair & install public key on VPS authorized_keys
        with tempfile.TemporaryDirectory() as tmpdir:
            key_path = Path(tmpdir) / "ci_deploy_key"
            kg = subprocess.run(
                ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(key_path), "-C", f"laravel-dev-ci:{owner}/{repo}"],
                capture_output=True,
                text=True,
                check=False,
            )
            if kg.returncode != 0 or not key_path.is_file():
                return {"ok": False, "error": f"ssh-keygen failed: {kg.stderr or kg.stdout}"}
            private_key = key_path.read_text(encoding="utf-8")
            public_key = (key_path.with_suffix(".pub")).read_text(encoding="utf-8").strip()

        self.remote.authorized_keys_add(server_id, public_key, comment=key_tag)
        steps_log.append(f"Installed SSH public key on {server['name']} (~/.ssh/authorized_keys)")

        # 2. Optionally ensure VPS deploy folder structure exists
        if scaffold_remote:
            scaffold_cmd = 'mkdir -p "$1"' + (' "$1/storage/logs" "$1/bootstrap/cache"' if stack == "laravel" else "")
            self.remote.run(self.remote.get(server_id), scaffold_cmd, deploy_path, timeout=30)
            steps_log.append(f"Prepared application directory on VPS at {deploy_path}")

        # 3. Create environment if specified
        if environment:
            env_res = self.gh.upsert_environment(owner, repo, environment)
            if not env_res.get("ok"):
                return {"ok": False, "error": f"Failed to create environment '{environment}': {env_res.get('error')}", "steps": steps_log}
            steps_log.append(f"Ready GitHub Environment: {environment}")

        # 4. Upload encrypted Secrets
        secret_pairs = {
            "VPS_HOST": vps_host,
            "VPS_USER": vps_user,
            "VPS_PORT": vps_port,
            "VPS_SSH_KEY": private_key,
        }
        for sname, sval in secret_pairs.items():
            sres = self.gh.upsert_repo_secret(owner, repo, sname, sval, env_name=environment)
            if not sres.get("ok"):
                return {"ok": False, "error": f"Failed saving Secret {sname}: {sres.get('error')}", "steps": steps_log}
        steps_log.append("Encrypted & saved Secrets: VPS_HOST, VPS_USER, VPS_PORT, VPS_SSH_KEY")

        # 5. Upload Actions Variables
        var_pairs = {
            "DEPLOY_PATH": deploy_path,
            "APP_DOMAIN": domain or repo,
            "APP_STACK": stack,
            "PORT": port,
            "HEALTH_CHECK_URL": health_path,
        }
        if strategy == "vps_git_pull":
            var_pairs["GIT_REPO_URL"] = f"git@github.com:{owner}/{repo}.git"
            try:
                self.api_forge_deploy_key({"server": server_id, "domain": domain or repo, "github_repo": f"{owner}/{repo}"})
                steps_log.append("Registered read-only SSH Deploy Key for GitHub pulls on VPS")
            except Exception:
                pass

        for vname, vval in var_pairs.items():
            vres = self.gh.upsert_repo_variable(owner, repo, vname, str(vval), env_name=environment)
            if not vres.get("ok"):
                return {"ok": False, "error": f"Failed saving Variable {vname}: {vres.get('error')}", "steps": steps_log}
        steps_log.append("Saved Actions Variables: DEPLOY_PATH, APP_DOMAIN, APP_STACK, PORT")

        # 6. Commit or update .github/workflows/laravel-dev-deploy.yml
        yaml_content = custom_yaml or self.gh.build_cicd_workflow_yaml(
            stack=stack,
            branch=branch,
            strategy=strategy,
            environment=environment,
            health_path=health_path,
        )
        existing = self.gh.get_repo_contents(owner, repo, workflow_path, ref=branch)
        existing_sha = existing.get("sha", "") if existing.get("ok") and existing.get("kind") == "file" else ""
        commit_res = self.gh.update_or_create_file(
            owner,
            repo,
            workflow_path,
            yaml_content,
            message=p.get("commit_message") or f"Configure CI/CD deploy workflow for {vps_host}",
            branch=branch,
            sha=existing_sha,
        )
        if not commit_res.get("ok"):
            return {
                "ok": False,
                "error": f"Secrets & Variables were saved, but committing {workflow_path} failed: {commit_res.get('error')}",
                "steps": steps_log,
            }
        steps_log.append(f"Committed {workflow_path} on branch '{branch}'")

        # 7. Link mapping in deployments.json so Servers & GitHub tabs stay in sync
        laravel_dev.save_deploy_recipe_for_remote(
            CONFIG_DIR,
            server_id,
            deploy_path,
            {
                "site_name": repo,
                "branch": branch,
                "stack": stack,
                "deploy_layout": "inplace",
                "source_mode": "git",
                "domain": domain,
                "port": int(port),
                "github_repo": f"{owner}/{repo}",
            },
        )

        return {
            "ok": True,
            "steps": steps_log,
            "workflow_path": workflow_path,
            "commit_sha": commit_res.get("commit_sha", ""),
            "html_url": commit_res.get("html_url", ""),
            "vps_host": vps_host,
        }

    # ── MCP Hub (Bidirectional MCP Client Manager, HTTP Server & Verifier) ──

    def api_mcp_hub_state(self, _p):
        import mcp_server
        resp = mcp_server.process_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        builtin_tools = resp.get("result", {}).get("tools", []) if isinstance(resp, dict) else []
        return {
            "ok": True,
            "cli": str(sites.CLI),
            "command": f"{sites.CLI} mcp",
            "builtin_tools": builtin_tools,
            "clients": mcp_server.client_configs(),
            "servers": self.mcp_client.list_servers(),
            "presets": self.mcp_client.get_presets(),
            "http": self.mcp_http.status(include_token=True),
            "activity": self.mcp_client.get_activity(60),
        }

    def api_mcp_servers_list(self, _p):
        return {"ok": True, "servers": self.mcp_client.list_servers(), "presets": self.mcp_client.get_presets()}

    def api_mcp_server_save(self, p):
        try:
            saved = self.mcp_client.save_server(p or {})
            return {"ok": True, "server": saved}
        except VaultError as exc:
            raise ValueError(str(exc)) from exc

    def api_mcp_server_delete(self, p):
        return self.mcp_client.delete_server(str(p.get("id") or "").strip())

    def api_mcp_server_toggle(self, p):
        srv = self.mcp_client.toggle_server(str(p.get("id") or "").strip(), bool(p.get("enabled", True)))
        return {"ok": True, "server": srv}

    def api_mcp_server_test(self, p):
        return self.mcp_client.test_server(str(p.get("id") or "").strip())

    def api_mcp_import_json(self, p):
        return self.mcp_client.import_mcp_json(str(p.get("json") or ""), scopes=p.get("scopes"))

    def api_mcp_call_tool(self, p):
        import mcp_server
        server_id = str(p.get("server_id") or "laravel-dev").strip()
        tool_name = str(p.get("tool") or "").strip()
        args = p.get("arguments") or {}
        if isinstance(args, str):
            args = json.loads(args) if args.strip() else {}
        if not tool_name:
            raise ValueError("Tool name is required.")
        if server_id == "laravel-dev":
            res = mcp_server.test_tool_call(tool_name, args)
            self.mcp_client._record_call({
                "ts": time.time(), "server_id": "laravel-dev", "server_name": "Laravel Dev (Built-in)",
                "tool": tool_name, "args": args, "scope": "tester", "ok": res["ok"],
                "latency_ms": res["latency_ms"], "summary": (res.get("text") or res.get("error") or "")[:160],
            })
            return res
        return self.mcp_client.call_tool(server_id, tool_name, args, scope="tester")

    def api_mcp_connect_client(self, p):
        import mcp_server
        client = str(p.get("client") or "").strip()
        return mcp_server.install_client_config(client, str(sites.CLI))

    def api_mcp_http_status(self, p):
        return self.mcp_http.status(include_token=bool(p.get("include_token", True)))

    def api_mcp_http_toggle(self, p):
        if bool(p.get("enabled")):
            port = int(p.get("port") or 3847)
            return self.mcp_http.start(port=port)
        return self.mcp_http.stop(persist=True)

    def api_mcp_http_rotate_token(self, _p):
        return self.mcp_http.rotate_token()

    def api_mcp_activity(self, p):
        return {"ok": True, "activity": self.mcp_client.get_activity(int(p.get("limit") or 60))}

    def api_mcp_activity_clear(self, _p):
        self.mcp_client.clear_activity()
        return {"ok": True}

    def api_mcp_scope_summary(self, p):
        import mcp_server
        scope = str(p.get("scope") or "studio").strip()
        return {"ok": True, **self.mcp_client.scope_summary(scope, builtin_tools_count=len(mcp_server.MCP_TOOLS))}

    # ── Contextual AI Hub (GitHub Copilot / Cloudflare Workers AI / Containers) ──

    def api_ai_hub_engines(self, _p):
        import ai_hub
        return ai_hub.available_engines(self.ai_settings, cf_client=self.cf, gh_client=self.gh, mcp_client=self.mcp_client)

    def api_ai_hub_conversations(self, p):
        import ai_hub
        return {"ok": True, "conversations": ai_hub.list_conversations(str(p.get("scope") or "github"), str(p.get("context_key") or "default"))}

    def api_ai_hub_conversation_get(self, p):
        import ai_hub
        return ai_hub.get_conversation(str(p.get("scope") or "github"), str(p.get("context_key") or "default"), str(p.get("id") or ""))

    def api_ai_hub_conversation_delete(self, p):
        import ai_hub
        return {"ok": ai_hub.delete_conversation(str(p.get("scope") or "github"), str(p.get("context_key") or "default"), str(p.get("id") or ""))}

    def api_ai_hub_start(self, p):
        """Starts a streaming contextual AI Hub turn for GitHub, Cloudflare, or Docker/K8s."""
        import ai_hub
        import studio_permissions
        scope = str(p.get("scope") or "github").strip()
        context_key = str(p.get("context_key") or "default").strip() or "default"
        prompt = str(p.get("prompt") or "").strip()
        if not prompt:
            raise ValueError("Prompt cannot be empty.")
        engine = str(p.get("engine") or "auto").strip()
        model = str(p.get("model") or "").strip()
        effort = str(p.get("effort") or "").strip()
        lang = str(p.get("lang") or self.prefs.get("language") or "en").strip()
        context = p.get("context") if isinstance(p.get("context"), dict) else {}
        conv_id = str(p.get("conversation_id") or "").strip()
        conv = ai_hub.get_conversation(scope, context_key, conv_id) if conv_id else ai_hub.create_conversation(scope, context_key, engine=engine)

        run_id = uuid.uuid4().hex[:12]
        cancel = threading.Event()
        runs = self.__dict__.setdefault("_ai_hub_runs", {})
        runs[run_id] = cancel
        perms = self.__dict__.setdefault("_ai_hub_perms", {})
        always = self.__dict__.setdefault("_ai_hub_always", {}).setdefault(conv["id"], set())
        post = lambda event: self.shell.post(self.emit, event)  # noqa: E731
        queue, lock, last = [], threading.Lock(), [0.0]

        def flush(force=False):
            with lock:
                if not queue or (not force and time.monotonic() - last[0] < 0.08):
                    return
                events = list(queue)
                queue.clear()
                last[0] = time.monotonic()
            post({"type": "ai_hub", "run_id": run_id, "scope": scope, "events": events})

        def push(item):
            with lock:
                prev = queue[-1] if queue else None
                if prev and "delta" in item and "delta" in prev:
                    prev["delta"] += item["delta"]
                elif (prev and item.get("activity", {}).get("kind") == "thinking"
                      and prev.get("activity", {}).get("kind") == "thinking"):
                    prev["activity"] = {**prev["activity"], "text": prev["activity"]["text"] + item["activity"]["text"]}
                else:
                    queue.append(item)
            flush()

        def ask_permission(request):
            waiter = {"run_id": run_id, "event": threading.Event(), "answer": None}
            perms[request["id"]] = waiter
            push({"permission": request})
            flush(force=True)
            deadline = time.monotonic() + studio_permissions.ANSWER_TIMEOUT
            try:
                while not waiter["event"].wait(0.25):
                    if cancel.is_set() or time.monotonic() > deadline:
                        break
            finally:
                perms.pop(request["id"], None)
            return waiter["answer"] or {"decision": "deny"}

        def work():
            try:
                res = ai_hub.run_ai_hub_turn(
                    scope=scope, context_key=context_key, prompt=prompt, context=context,
                    engine=engine, model=model, effort=effort, lang=lang, conversation=conv,
                    ai_settings=self.ai_settings, gh_client=self.gh, cf_client=self.cf,
                    mcp_client=self.mcp_client,
                    on_delta=lambda txt: push({"delta": txt}),
                    on_activity=lambda ev: push({"activity": dict(ev)}),
                    cancel=cancel, ask_permission=ask_permission, always_allowed=always,
                )
                flush(force=True)
                saved = ai_hub.append_conversation(
                    scope, context_key, conv["id"],
                    [
                        {"role": "user", "text": prompt},
                        {"role": "agent", "text": res.get("reply") or "", "engine": res.get("engine_label") or res.get("engine"),
                         "model": res.get("model") or "", "error": "" if res.get("cancelled") else (res.get("error") or ""),
                         "activity": res.get("activity") or [], "duration": res.get("duration") or 0},
                    ],
                    engine=res.get("engine"), session_id=res.get("session_id") or "",
                )
                res["conversation_id"] = conv["id"]
                res["conversation_title"] = saved["title"]
            except Exception as exc:  # noqa: BLE001
                res = {"ok": False, "error": str(exc), "reply": str(exc), "conversation_id": conv["id"]}
            finally:
                runs.pop(run_id, None)
            post({"type": "ai_hub", "run_id": run_id, "scope": scope, "finished": True, "result": res})

        threading.Thread(target=work, daemon=True, name=f"aihub-{run_id}").start()
        return {"run_id": run_id, "conversation_id": conv["id"]}

    def api_ai_hub_cancel(self, p):
        cancel = self.__dict__.get("_ai_hub_runs", {}).get(str(p.get("run_id") or ""))
        if cancel is None:
            return {"ok": False, "running": False}
        cancel.set()
        return {"ok": True}

    def api_ai_hub_permission_reply(self, p):
        import studio_permissions
        waiter = self.__dict__.get("_ai_hub_perms", {}).get(str(p.get("request_id") or ""))
        if waiter is None or waiter["run_id"] != str(p.get("run_id") or ""):
            return {"ok": False, "error": "Request is no longer waiting."}
        decision = str(p.get("decision") or "")
        if decision not in studio_permissions.DECISIONS:
            raise ValueError(f"Unknown decision: {decision}")
        waiter["answer"] = {"decision": decision, "input": p.get("input")}
        waiter["event"].set()
        return {"ok": True}

    def api_ai_hub_execute_action(self, p):
        import ai_hub
        return ai_hub.execute_confirmed_action(
            str(p.get("action") or ""), p.get("params") or {}, gh_client=self.gh, cf_client=self.cf,
        )

    def api_gh_ai_diagnose_run(self, p):
        """Fetches complete secret-safe failure data for a GitHub Actions run/job for instant AI diagnosis."""
        import ai_hub
        owner = str(p.get("owner") or "").strip()
        repo = str(p.get("repo") or "").strip()
        run_id = int(p.get("run_id") or 0)
        job_id = int(p["job_id"]) if p.get("job_id") else None
        if not owner or not repo or not run_id:
            raise ValueError("owner, repo, and run_id are required.")
        return ai_hub.build_gh_run_failure_report(self.gh, owner, repo, run_id, job_id=job_id)

    def api_gh_copilot_web_open(self, p):
        repo = str(p.get("repo") or "").strip()
        url = f"https://github.com/copilot?repo={repo}" if repo else "https://github.com/copilot"
        return self.api_gh_browser_open({"url": url})

    def api_cf_ai_models(self, _p):
        return self.cf.list_ai_models()

    def api_cf_agent_lee_open(self, p):
        acc_id = str(p.get("account_id") or self.cf.get_active_account_id() or "").strip()
        zone_name = str(p.get("zone_name") or "").strip()
        if acc_id and not acc_id.startswith("acc_"):
            url = f"https://dash.cloudflare.com/{acc_id}/{zone_name}" if zone_name else f"https://dash.cloudflare.com/{acc_id}"
        else:
            url = "https://dash.cloudflare.com"
        return self.api_cf_browser_open({"url": url})

    # ── Docker & Kubernetes Hub ──────────────────────────────────────────────

    def api_dk_overview(self, _p):
        import containers
        return {
            "ok": True,
            "docker": containers.docker_status(),
            "docker_contexts": containers.docker_contexts().get("contexts", []),
            "k8s": containers.k8s_status(),
            "port_forwards": self.k8s_pf.list_forwards(),
        }

    def api_dk_docker_use_context(self, p):
        import containers
        return containers.docker_use_context(str(p.get("context") or ""))

    def api_dk_containers(self, p):
        import containers
        return containers.docker_containers(show_all=bool(p.get("all", True)), include_stats=bool(p.get("stats", True)))

    def api_dk_container_action(self, p):
        import containers
        return containers.docker_container_action(str(p.get("id") or ""), str(p.get("action") or ""))

    def api_dk_container_logs(self, p):
        import containers
        return containers.docker_container_logs(str(p.get("id") or ""), tail=int(p.get("tail") or 200), timestamps=bool(p.get("timestamps", True)))

    def api_dk_container_inspect(self, p):
        import containers
        return containers.docker_container_inspect(str(p.get("id") or ""))

    def api_dk_container_exec(self, p):
        import containers
        return containers.docker_container_exec(str(p.get("id") or ""), str(p.get("command") or ""))

    def api_dk_compose_list(self, _p):
        import containers
        return containers.docker_compose_projects(sites.list_sites())

    def api_dk_compose_action(self, p):
        import containers
        return containers.docker_compose_action(str(p.get("dir") or ""), str(p.get("action") or ""), str(p.get("project") or ""))

    def api_dk_compose_read(self, p):
        import containers
        return containers.docker_compose_read(str(p.get("path") or ""))

    def api_dk_compose_save(self, p):
        import containers
        return containers.docker_compose_save(str(p.get("path") or ""), str(p.get("content") or ""))

    def api_dk_images(self, _p):
        import containers
        return containers.docker_images()

    def api_dk_image_pull(self, p):
        import containers
        return containers.docker_image_pull(str(p.get("image") or ""))

    def api_dk_image_remove(self, p):
        import containers
        return containers.docker_image_remove(str(p.get("id") or ""), force=bool(p.get("force", False)))

    def api_dk_volumes(self, _p):
        import containers
        return containers.docker_volumes()

    def api_dk_volume_remove(self, p):
        import containers
        return containers.docker_volume_remove(str(p.get("name") or ""))

    def api_dk_networks(self, _p):
        import containers
        return containers.docker_networks()

    def api_dk_network_remove(self, p):
        import containers
        return containers.docker_network_remove(str(p.get("name") or ""))

    def api_dk_prune(self, p):
        import containers
        return containers.docker_prune(str(p.get("target") or "images"))

    def api_dk_k8s_status(self, _p):
        import containers
        return containers.k8s_status()

    def api_dk_k8s_use_context(self, p):
        import containers
        return containers.k8s_use_context(str(p.get("context") or ""))

    def api_dk_k8s_nodes(self, _p):
        import containers
        return containers.k8s_nodes()

    def api_dk_k8s_events(self, p):
        import containers
        return containers.k8s_events(str(p.get("namespace") or "default"))

    def api_dk_k8s_workloads(self, p):
        import containers
        return containers.k8s_workloads(str(p.get("namespace") or "default"))

    def api_dk_k8s_pod_logs(self, p):
        import containers
        return containers.k8s_pod_logs(
            str(p.get("namespace") or "default"), str(p.get("pod") or ""),
            container=str(p.get("container") or ""), tail=int(p.get("tail") or 200), previous=bool(p.get("previous", False)),
        )

    def api_dk_k8s_describe(self, p):
        import containers
        return containers.k8s_describe(str(p.get("namespace") or "default"), str(p.get("kind") or "pod"), str(p.get("name") or ""))

    def api_dk_k8s_yaml(self, p):
        import containers
        return containers.k8s_get_yaml(str(p.get("namespace") or "default"), str(p.get("kind") or "deployment"), str(p.get("name") or ""))

    def api_dk_k8s_pod_exec(self, p):
        import containers
        return containers.k8s_pod_exec(
            str(p.get("namespace") or "default"), str(p.get("pod") or ""),
            str(p.get("command") or ""), container=str(p.get("container") or ""),
        )

    def api_dk_k8s_pod_delete(self, p):
        import containers
        return containers.k8s_pod_delete(str(p.get("namespace") or "default"), str(p.get("pod") or ""))

    def api_dk_k8s_scale(self, p):
        import containers
        return containers.k8s_deployment_scale(str(p.get("namespace") or "default"), str(p.get("name") or ""), int(p.get("replicas") or 1))

    def api_dk_k8s_rollout(self, p):
        import containers
        return containers.k8s_deployment_rollout(str(p.get("namespace") or "default"), str(p.get("name") or ""), str(p.get("action") or "restart"))

    def api_dk_k8s_networking(self, p):
        import containers
        return {
            **containers.k8s_networking(str(p.get("namespace") or "default")),
            "port_forwards": self.k8s_pf.list_forwards(),
        }

    def api_dk_k8s_secret_reveal(self, p):
        import containers
        return containers.k8s_secret_reveal(str(p.get("namespace") or "default"), str(p.get("name") or ""), str(p.get("key") or ""))

    def api_dk_k8s_apply(self, p):
        import containers
        return containers.k8s_apply_yaml(str(p.get("namespace") or "default"), str(p.get("yaml") or ""), dry_run=bool(p.get("dry_run", False)))

    def api_dk_k8s_helm(self, p):
        import containers
        return containers.k8s_helm_releases(str(p.get("namespace") or "default"))

    def api_dk_k8s_pf_list(self, _p):
        return {"ok": True, "port_forwards": self.k8s_pf.list_forwards()}

    def api_dk_k8s_pf_start(self, p):
        return self.k8s_pf.start_forward(
            str(p.get("namespace") or "default"), str(p.get("kind") or "service"),
            str(p.get("name") or ""), int(p.get("local_port") or 8080), int(p.get("remote_port") or 80),
        )

    def api_dk_k8s_pf_stop(self, p):
        return self.k8s_pf.stop_forward(str(p.get("id") or ""))

