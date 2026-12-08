"""Model Context Protocol (MCP) Client Manager for laravel-dev-tool.

Connects the in-app AI assistants (Studio, GitHub AI, Cloudflare AI, Docker & K8s AI)
to external MCP servers (stdio and Streamable HTTP / SSE), with Vault-encrypted secrets,
per-scope bindings, JSON config import, official connector presets, live verification,
and a sanitized call activity log. Uses Python standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from osutil import IS_WINDOWS, NO_WINDOW, config_dir, private_dir, private_file
except ImportError:
    from ui.osutil import IS_WINDOWS, NO_WINDOW, config_dir, private_dir, private_file

SERVER_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
URL_RE = re.compile(r"^https?://[^\s]+$", re.I)
VALID_TRANSPORTS = ("stdio", "http", "sse")
VALID_SCOPES = ("all", "studio", "github", "cloudflare", "containers")
VALID_PERM_MODES = ("ask", "allow_readonly")
SENSITIVE_KEY_RE = re.compile(r"(token|secret|pass|key|auth|cookie|credential)", re.I)
PROTOCOL_VERSION = "2025-06-18"
MAX_ACTIVITY_LOG = 120

MCP_PRESETS: List[Dict[str, Any]] = [
    {
        "preset_id": "github_official",
        "id": "github",
        "name": "GitHub Official MCP",
        "description": "Official remote GitHub Copilot MCP server (repos, PRs, issues, actions, code search). Uses your connected GitHub PAT automatically.",
        "transport": "http",
        "url": "https://api.githubcopilot.com/mcp/",
        "auth_source": "github_pat",
        "scopes": ["github", "studio"],
        "permission_mode": "allow_readonly",
        "category": "official",
    },
    {
        "preset_id": "cloudflare_official",
        "id": "cloudflare",
        "name": "Cloudflare Official API MCP",
        "description": "Cloudflare's consolidated MCP server (Cloudflare API, docs, Workers, R2, D1, DNS, Observability & Radar).",
        "transport": "http",
        "url": "https://mcp.cloudflare.com/mcp",
        "auth_source": "cloudflare_token",
        "scopes": ["cloudflare", "studio"],
        "permission_mode": "ask",
        "category": "official",
    },
    {
        "preset_id": "filesystem",
        "id": "filesystem",
        "name": "Filesystem MCP",
        "description": "Read/search files in an external directory via @modelcontextprotocol/server-filesystem.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", str(Path.home())],
        "scopes": ["studio"],
        "permission_mode": "ask",
        "category": "app",
    },
    {
        "preset_id": "fetch",
        "id": "fetch",
        "name": "Web Fetch MCP",
        "description": "Fetch web pages and documentation for AI assistants via mcp-server-fetch.",
        "transport": "stdio",
        "command": "uvx",
        "args": ["mcp-server-fetch"],
        "scopes": ["all"],
        "permission_mode": "allow_readonly",
        "category": "app",
    },
    {
        "preset_id": "postgres",
        "id": "postgres",
        "name": "PostgreSQL MCP",
        "description": "Inspect schemas and run read-only queries on an external PostgreSQL database.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://user:pass@localhost:5432/mydb"],
        "scopes": ["studio"],
        "permission_mode": "allow_readonly",
        "category": "app",
    },
    {
        "preset_id": "custom_http",
        "id": "external-app",
        "name": "External App (Streamable HTTP / SSE)",
        "description": "Connect any external app, n8n workflow, personal assistant, or SaaS MCP endpoint via URL + Bearer token.",
        "transport": "http",
        "url": "http://127.0.0.1:8080/mcp",
        "scopes": ["all"],
        "permission_mode": "ask",
        "category": "custom",
    },
    {
        "preset_id": "custom_stdio",
        "id": "custom-tool",
        "name": "Custom Local MCP (stdio)",
        "description": "Launch any local CLI / Python / Node MCP server over stdio.",
        "transport": "stdio",
        "command": "npx",
        "args": ["-y", "your-mcp-package"],
        "scopes": ["all"],
        "permission_mode": "ask",
        "category": "custom",
    },
]


def _slugify_id(raw: str) -> str:
    s = re.sub(r"[^a-z0-9._-]+", "-", (raw or "").strip().lower()).strip("-._")
    if not s or not s[0].isalnum():
        s = "mcp-" + (s or uuid.uuid4().hex[:6])
    return s[:64]


def _mask_secret(val: str) -> str:
    if not val:
        return ""
    if val.startswith("enc:"):
        return "••••••••"
    if len(val) <= 8:
        return "••••"
    return f"{val[:4]}…{val[-4:]}"


def _is_sensitive_key(k: str) -> bool:
    return bool(SENSITIVE_KEY_RE.search(k or ""))


def _sanitize_args(args: Any) -> Any:
    if isinstance(args, dict):
        return {k: ("••••" if _is_sensitive_key(str(k)) else _sanitize_args(v)) for k, v in args.items()}
    if isinstance(args, list):
        return [_sanitize_args(v) for v in args[:20]]
    if isinstance(args, str) and len(args) > 240:
        return args[:240] + "…"
    return args


def _read_stdio_message(stdout) -> Optional[Dict[str, Any]]:
    """Reads one JSON-RPC message (supports both newline-delimited JSON and Content-Length headers)."""
    while True:
        line = stdout.readline()
        if not line:
            return None
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith("content-length:"):
            try:
                length = int(stripped.split(":", 1)[1].strip())
            except ValueError:
                continue
            # Consume remaining headers up to empty line
            while True:
                hdr = stdout.readline()
                if not hdr or not hdr.strip():
                    break
            body = stdout.read(length)
            if not body:
                return None
            try:
                return json.loads(body)
            except ValueError:
                continue
        try:
            obj = json.loads(stripped)
            if isinstance(obj, dict):
                return obj
        except ValueError:
            continue


def _stdio_rpc_session(
    command: str,
    args: List[str],
    env_extra: Dict[str, str],
    requests: List[Dict[str, Any]],
    timeout: float = 20.0,
) -> Tuple[Dict[Any, Dict[str, Any]], str, int]:
    """Runs a short-lived stdio MCP JSON-RPC session and returns (replies_by_id, stderr, returncode)."""
    cmd = [command, *args]
    env = {**os.environ, **env_extra, "LARAVEL_DEV_NONINTERACTIVE": "1"}
    popen_kwargs: Dict[str, Any] = {
        "stdin": subprocess.PIPE,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "bufsize": 1,
        "env": env,
    }
    if IS_WINDOWS:
        popen_kwargs["creationflags"] = NO_WINDOW
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **popen_kwargs)
    wanted_ids = {r["id"] for r in requests if "id" in r}
    replies: Dict[Any, Dict[str, Any]] = {}
    stderr_lines: List[str] = []

    def _drain_stderr():
        try:
            for ln in proc.stderr:
                stderr_lines.append(ln)
                del stderr_lines[:-40]
        except Exception:
            pass

    def _read_stdout():
        try:
            while len(replies) < len(wanted_ids):
                msg = _read_stdio_message(proc.stdout)
                if msg is None:
                    break
                if "id" in msg and msg["id"] in wanted_ids:
                    replies[msg["id"]] = msg
        except Exception:
            pass

    t_err = threading.Thread(target=_drain_stderr, daemon=True)
    t_out = threading.Thread(target=_read_stdout, daemon=True)
    t_err.start()
    t_out.start()

    try:
        for req in requests:
            proc.stdin.write(json.dumps(req) + "\n")
            proc.stdin.flush()
            # Give initialize a moment before notifications/requests if needed
            if req.get("method") == "initialize":
                deadline = time.monotonic() + min(timeout, 12.0)
                while req["id"] not in replies and time.monotonic() < deadline and proc.poll() is None:
                    time.sleep(0.03)
        t_out.join(timeout=timeout)
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        try:
            proc.wait(timeout=1.5)
        except subprocess.TimeoutExpired:
            try:
                if not IS_WINDOWS:
                    os.killpg(proc.pid, 15)
                else:
                    proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        t_err.join(timeout=0.5)
        for p in (proc.stdout, proc.stderr):
            try:
                if p:
                    p.close()
            except Exception:
                pass

    return replies, "".join(stderr_lines).strip()[-1200:], proc.returncode if proc.returncode is not None else 0


def _parse_http_mcp_body(raw: str, content_type: str) -> List[Dict[str, Any]]:
    """Parses either application/json or text/event-stream MCP HTTP response."""
    objs: List[Dict[str, Any]] = []
    if "text/event-stream" in (content_type or "").lower() or raw.lstrip().startswith("data:") or raw.lstrip().startswith("event:"):
        for line in raw.splitlines():
            s = line.strip()
            if s.startswith("data:"):
                payload = s[5:].strip()
                if not payload or payload == "[DONE]":
                    continue
                try:
                    item = json.loads(payload)
                    if isinstance(item, dict):
                        objs.append(item)
                except ValueError:
                    continue
        return objs
    text = raw.strip()
    if not text:
        return objs
    parsed = json.loads(text)
    if isinstance(parsed, dict):
        objs.append(parsed)
    elif isinstance(parsed, list):
        objs.extend(x for x in parsed if isinstance(x, dict))
    return objs


def _http_rpc_session(
    url: str,
    headers: Dict[str, str],
    requests: List[Dict[str, Any]],
    timeout: float = 20.0,
) -> Dict[Any, Dict[str, Any]]:
    """Runs Streamable HTTP MCP JSON-RPC calls sequentially, preserving Mcp-Session-Id."""
    replies: Dict[Any, Dict[str, Any]] = {}
    session_id = ""
    ctx = ssl.create_default_context() if url.lower().startswith("https://") else None

    for req_obj in requests:
        hdrs = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "Laravel-Dev-MCP-Client/1.0",
            **headers,
        }
        if session_id:
            hdrs["Mcp-Session-Id"] = session_id
        body = json.dumps(req_obj).encode("utf-8")
        http_req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
        try:
            with urllib.request.urlopen(http_req, timeout=timeout, context=ctx) as resp:
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    session_id = sid
                raw = resp.read().decode("utf-8", errors="replace")
                ctype = resp.headers.get("Content-Type", "")
                for msg in _parse_http_mcp_body(raw, ctype):
                    if "id" in msg:
                        replies[msg["id"]] = msg
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")[:400]
            except Exception:
                pass
            if "id" in req_obj:
                raise RuntimeError(f"HTTP {exc.code}: {err_body or exc.reason}") from exc
            # Notifications may return 202/204/405 on older servers; ignore non-fatal notification responses
            if exc.code not in (202, 204, 405):
                raise RuntimeError(f"HTTP {exc.code}: {err_body or exc.reason}") from exc
    return replies


def _tool_is_readonly(tool_name: str, description: str = "") -> bool:
    name = (tool_name or "").lower()
    readonly_prefixes = ("list_", "get_", "read_", "search_", "find_", "show_", "describe_", "inspect_", "check_", "fetch_", "query_", "status", "analyze")
    write_words = ("delete", "remove", "drop", "create", "update", "write", "edit", "set_", "put_", "post_", "merge", "close", "apply", "exec", "run_command", "restart", "stop", "kill", "purge")
    if any(w in name for w in write_words):
        return False
    return name.startswith(readonly_prefixes) or "read-only" in (description or "").lower()


class McpClientManager:
    """Manages external MCP server configurations, Vault-protected credentials,
    live connection verification, tool discovery, execution, and activity history."""

    def __init__(
        self,
        cfg_dir: Optional[Path] = None,
        vault: Any = None,
        token_resolvers: Optional[Dict[str, Callable[[], str]]] = None,
    ):
        self.config_dir = Path(cfg_dir).resolve() if cfg_dir else config_dir()
        self.config_file = self.config_dir / "mcp_clients.json"
        self.vault = vault
        self.token_resolvers: Dict[str, Callable[[], str]] = token_resolvers or {}
        self._lock = threading.Lock()
        self._activity: List[Dict[str, Any]] = []

    # ── Storage & Vault encryption ───────────────────────────────────────────

    def _encrypt_val(self, val: str) -> str:
        if not val or self.vault is None or not self.vault.is_enabled():
            return val
        if val.startswith("enc:"):
            return val
        return self.vault.encrypt(val)

    def _decrypt_val(self, val: str) -> Tuple[str, bool]:
        if not val or not isinstance(val, str):
            return "", False
        if val.startswith("enc:"):
            if self.vault is None or not self.vault.is_unlocked():
                return "", True
            try:
                return self.vault.decrypt(val), False
            except Exception:
                return "", True
        return val, False

    def _load_raw(self) -> Dict[str, Any]:
        if not self.config_file.is_file():
            return {"version": 1, "servers": []}
        try:
            data = json.loads(self.config_file.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("servers"), list):
                return data
        except Exception:
            pass
        return {"version": 1, "servers": []}

    def _save_raw(self, data: Dict[str, Any]) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        private_dir(self.config_dir)
        tmp = self.config_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        private_file(tmp)
        tmp.replace(self.config_file)

    def rekey_secrets(self, old_vault_key: Optional[bytes], new_vault_key: Optional[bytes]) -> None:
        """Vault migrator hook: re-encrypts sensitive headers & env values."""
        from cryptography.fernet import Fernet
        old_f = Fernet(old_vault_key) if old_vault_key else None
        new_f = Fernet(new_vault_key) if new_vault_key else None
        with self._lock:
            data = self._load_raw()
            changed = False
            for srv in data.get("servers", []):
                if not isinstance(srv, dict):
                    continue
                for map_key in ("headers", "env"):
                    mapping = srv.get(map_key)
                    if not isinstance(mapping, dict):
                        continue
                    for k, v in list(mapping.items()):
                        if not isinstance(v, str) or not v:
                            continue
                        if v.startswith("enc:"):
                            if not old_f:
                                continue
                            try:
                                plain = old_f.decrypt(v[4:].encode("ascii")).decode("utf-8")
                            except Exception:
                                continue
                        elif _is_sensitive_key(k):
                            plain = v
                        else:
                            continue
                        if new_f:
                            mapping[k] = "enc:" + new_f.encrypt(plain.encode("utf-8")).decode("ascii")
                        else:
                            mapping[k] = plain
                        changed = True
            if changed:
                self._save_raw(data)

    # ── Public CRUD ──────────────────────────────────────────────────────────

    def _public_server(self, srv: Dict[str, Any]) -> Dict[str, Any]:
        headers_pub = {}
        vault_locked = False
        for k, v in (srv.get("headers") or {}).items():
            if isinstance(v, str) and (v.startswith("enc:") or _is_sensitive_key(k)):
                if v.startswith("enc:") and self.vault is not None and not self.vault.is_unlocked():
                    vault_locked = True
                headers_pub[k] = _mask_secret(v)
            else:
                headers_pub[k] = v
        env_pub = {}
        for k, v in (srv.get("env") or {}).items():
            if isinstance(v, str) and (v.startswith("enc:") or _is_sensitive_key(k)):
                if v.startswith("enc:") and self.vault is not None and not self.vault.is_unlocked():
                    vault_locked = True
                env_pub[k] = _mask_secret(v)
            else:
                env_pub[k] = v
        return {
            "id": srv.get("id", ""),
            "name": srv.get("name", srv.get("id", "")),
            "description": srv.get("description", ""),
            "transport": srv.get("transport", "stdio"),
            "command": srv.get("command", ""),
            "args": list(srv.get("args") or []),
            "url": srv.get("url", ""),
            "auth_source": srv.get("auth_source", ""),
            "headers": headers_pub,
            "env": env_pub,
            "scopes": list(srv.get("scopes") or ["all"]),
            "permission_mode": srv.get("permission_mode", "ask"),
            "enabled": bool(srv.get("enabled", True)),
            "vault_locked": vault_locked,
            "last_check": srv.get("last_check") or None,
            "tools": list(srv.get("tools") or []),
            "tool_count": len(srv.get("tools") or []),
        }

    def list_servers(self) -> List[Dict[str, Any]]:
        with self._lock:
            data = self._load_raw()
        return [self._public_server(s) for s in data.get("servers", []) if isinstance(s, dict)]

    def get_presets(self) -> List[Dict[str, Any]]:
        return [dict(p) for p in MCP_PRESETS]

    def _find_raw(self, data: Dict[str, Any], server_id: str) -> Optional[Dict[str, Any]]:
        for s in data.get("servers", []):
            if isinstance(s, dict) and s.get("id") == server_id:
                return s
        return None

    def save_server(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Creates or updates an external MCP server configuration."""
        transport = str(payload.get("transport") or "stdio").strip().lower()
        if transport not in VALID_TRANSPORTS:
            raise ValueError(f"Unsupported transport '{transport}'. Use stdio, http, or sse.")

        raw_id = str(payload.get("id") or payload.get("name") or "").strip()
        server_id = _slugify_id(raw_id)
        if server_id == "laravel-dev":
            raise ValueError("The id 'laravel-dev' is reserved for the built-in MCP server.")
        if not SERVER_ID_RE.fullmatch(server_id):
            raise ValueError("Invalid server id.")

        name = str(payload.get("name") or server_id).strip()[:80]
        description = str(payload.get("description") or "").strip()[:300]
        command = str(payload.get("command") or "").strip()
        raw_args = payload.get("args")
        if isinstance(raw_args, str):
            args = shlex.split(raw_args) if raw_args.strip() else []
        elif isinstance(raw_args, list):
            args = [str(a) for a in raw_args if str(a) != ""]
        else:
            args = []
        url = str(payload.get("url") or "").strip()
        auth_source = str(payload.get("auth_source") or "").strip().lower()
        if auth_source not in ("", "github_pat", "cloudflare_token"):
            auth_source = ""

        if transport == "stdio":
            if not command:
                raise ValueError("Command is required for stdio MCP servers.")
        else:
            if not url or not URL_RE.match(url):
                raise ValueError("A valid http:// or https:// URL is required for HTTP/SSE MCP servers.")

        scopes_in = payload.get("scopes") or ["all"]
        if isinstance(scopes_in, str):
            scopes_in = [s.strip() for s in scopes_in.split(",") if s.strip()]
        scopes = [s for s in scopes_in if s in VALID_SCOPES] or ["all"]
        if "all" in scopes:
            scopes = ["all"]

        perm_mode = str(payload.get("permission_mode") or "ask").strip().lower()
        if perm_mode not in VALID_PERM_MODES:
            perm_mode = "ask"

        with self._lock:
            data = self._load_raw()
            existing = self._find_raw(data, server_id)

            def _merge_secret_map(incoming: Any, prev: Dict[str, str]) -> Dict[str, str]:
                if incoming is None:
                    return dict(prev)
                out: Dict[str, str] = {}
                if isinstance(incoming, dict):
                    for k, v in incoming.items():
                        ks = str(k).strip()
                        if not ks:
                            continue
                        vs = str(v or "")
                        # Preserve masked unchanged secret on edit
                        if vs in ("••••••••", "••••") or ("…" in vs and ks in prev and _mask_secret(prev[ks]) == vs):
                            if ks in prev:
                                out[ks] = prev[ks]
                            continue
                        out[ks] = self._encrypt_val(vs) if (_is_sensitive_key(ks) and vs) else vs
                return out

            prev_headers = dict(existing.get("headers") or {}) if existing else {}
            prev_env = dict(existing.get("env") or {}) if existing else {}
            headers = _merge_secret_map(payload.get("headers"), prev_headers)
            env_map = _merge_secret_map(payload.get("env"), prev_env)

            # Optional convenience bearer_token field
            bearer = payload.get("bearer_token")
            if isinstance(bearer, str) and bearer.strip() and bearer.strip() not in ("••••••••", "••••"):
                headers["Authorization"] = self._encrypt_val(f"Bearer {bearer.strip()}")

            entry = {
                "id": server_id,
                "name": name,
                "description": description,
                "transport": transport,
                "command": command if transport == "stdio" else "",
                "args": args if transport == "stdio" else [],
                "url": url if transport != "stdio" else "",
                "auth_source": auth_source,
                "headers": headers,
                "env": env_map,
                "scopes": scopes,
                "permission_mode": perm_mode,
                "enabled": bool(payload.get("enabled", existing.get("enabled", True) if existing else True)),
                "last_check": existing.get("last_check") if existing else None,
                "tools": existing.get("tools", []) if existing else [],
            }

            if existing is not None:
                idx = data["servers"].index(existing)
                data["servers"][idx] = entry
            else:
                data["servers"].append(entry)
            self._save_raw(data)

        return self._public_server(entry)

    def delete_server(self, server_id: str) -> Dict[str, Any]:
        with self._lock:
            data = self._load_raw()
            before = len(data["servers"])
            data["servers"] = [s for s in data["servers"] if s.get("id") != server_id]
            if len(data["servers"]) == before:
                return {"ok": False, "error": f"Server '{server_id}' not found."}
            self._save_raw(data)
        return {"ok": True, "deleted": server_id}

    def toggle_server(self, server_id: str, enabled: bool) -> Dict[str, Any]:
        with self._lock:
            data = self._load_raw()
            srv = self._find_raw(data, server_id)
            if srv is None:
                raise ValueError(f"Server '{server_id}' not found.")
            srv["enabled"] = bool(enabled)
            self._save_raw(data)
            return self._public_server(srv)

    def import_mcp_json(self, raw_json: str, scopes: Optional[List[str]] = None) -> Dict[str, Any]:
        """Imports standard mcpServers / servers JSON snippets into McpClientManager."""
        try:
            obj = json.loads(raw_json or "")
        except ValueError as exc:
            raise ValueError(f"Invalid JSON: {exc}") from exc
        if not isinstance(obj, dict):
            raise ValueError("JSON root must be an object.")

        servers_map = obj.get("mcpServers") or obj.get("servers")
        if not isinstance(servers_map, dict):
            # Support pasting a single server object directly
            if "command" in obj or "url" in obj:
                servers_map = {str(obj.get("name") or obj.get("id") or "imported-mcp"): obj}
            else:
                raise ValueError("JSON must contain an 'mcpServers' or 'servers' object (or a single server definition).")

        imported = []
        errors = []
        for raw_name, cfg in servers_map.items():
            if not isinstance(cfg, dict):
                continue
            if _slugify_id(str(raw_name)) == "laravel-dev":
                continue
            try:
                is_http = bool(cfg.get("url")) or str(cfg.get("type") or cfg.get("transport") or "").lower() in ("http", "sse", "streamable-http")
                transport = "sse" if str(cfg.get("type") or cfg.get("transport") or "").lower() == "sse" else ("http" if is_http else "stdio")
                saved = self.save_server({
                    "id": _slugify_id(str(raw_name)),
                    "name": str(cfg.get("name") or raw_name),
                    "description": str(cfg.get("description") or ""),
                    "transport": transport,
                    "command": str(cfg.get("command") or ""),
                    "args": cfg.get("args") or [],
                    "url": str(cfg.get("url") or ""),
                    "headers": cfg.get("headers") or {},
                    "env": cfg.get("env") or {},
                    "scopes": scopes or ["all"],
                    "enabled": True,
                })
                imported.append(saved)
            except Exception as exc:
                errors.append(f"{raw_name}: {exc}")
        return {"ok": bool(imported) and not errors, "imported": imported, "count": len(imported), "errors": errors}

    # ── Runtime credential resolution ────────────────────────────────────────

    def _resolve_runtime(self, srv: Dict[str, Any]) -> Tuple[Dict[str, str], Dict[str, str]]:
        """Decrypts headers & env and injects dynamic auth_source tokens if configured."""
        headers: Dict[str, str] = {}
        env_map: Dict[str, str] = {}
        for k, v in (srv.get("headers") or {}).items():
            plain, locked = self._decrypt_val(str(v))
            if locked:
                raise ValueError("Credential Vault is locked. Unlock Vault to connect to this MCP server.")
            if plain:
                headers[k] = plain
        for k, v in (srv.get("env") or {}).items():
            plain, locked = self._decrypt_val(str(v))
            if locked:
                raise ValueError("Credential Vault is locked. Unlock Vault to connect to this MCP server.")
            if plain:
                env_map[k] = plain

        auth_src = srv.get("auth_source") or ""
        if auth_src and "Authorization" not in headers and auth_src in self.token_resolvers:
            tok = (self.token_resolvers[auth_src]() or "").strip()
            if tok:
                headers["Authorization"] = f"Bearer {tok}"
        return headers, env_map

    # ── Live verification & tool execution ───────────────────────────────────

    def _record_call(self, entry: Dict[str, Any]) -> None:
        with self._lock:
            self._activity.insert(0, entry)
            del self._activity[MAX_ACTIVITY_LOG:]

    def get_activity(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._activity[: max(1, min(int(limit or 50), MAX_ACTIVITY_LOG))])

    def clear_activity(self) -> None:
        with self._lock:
            self._activity.clear()

    def test_server(self, server_id: str, timeout: float = 20.0) -> Dict[str, Any]:
        """Connects to a configured MCP server, runs initialize + tools/list, and caches its tools."""
        with self._lock:
            data = self._load_raw()
            srv = self._find_raw(data, server_id)
            if srv is None:
                return {"ok": False, "error": f"MCP server '{server_id}' not found."}
            srv_copy = json.loads(json.dumps(srv))

        started = time.monotonic()
        try:
            headers, env_map = self._resolve_runtime(srv_copy)
        except Exception as exc:
            res = {"ok": False, "server_id": server_id, "error": str(exc), "latency_ms": 0, "tools": []}
            self._save_check(server_id, res)
            return res

        msgs = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": "laravel-dev-mcp-client", "version": "1.0.0"},
                },
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        ]

        stderr = ""
        try:
            if srv_copy.get("transport") == "stdio":
                cmd = srv_copy.get("command") or ""
                if not shutil.which(cmd) and not os.access(cmd, os.X_OK):
                    raise FileNotFoundError(f"Command not found: '{cmd}'")
                replies, stderr, rc = _stdio_rpc_session(cmd, srv_copy.get("args") or [], env_map, msgs, timeout=timeout)
            else:
                replies = _http_rpc_session(srv_copy.get("url") or "", headers, msgs, timeout=timeout)
        except Exception as exc:
            elapsed = round((time.monotonic() - started) * 1000)
            res = {
                "ok": False,
                "server_id": server_id,
                "error": str(exc),
                "stderr": stderr,
                "latency_ms": elapsed,
                "tools": [],
            }
            self._save_check(server_id, res)
            self._record_call({
                "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
                "tool": "initialize / tools/list", "scope": "verify", "ok": False, "latency_ms": elapsed, "error": str(exc)[:200],
            })
            return res

        elapsed = round((time.monotonic() - started) * 1000)
        init = replies.get(1)
        tools_reply = replies.get(2)
        if not init or "result" not in init:
            err = (init or {}).get("error", {}).get("message") if isinstance(init, dict) else ""
            res = {
                "ok": False,
                "server_id": server_id,
                "error": err or "No valid MCP initialize response received.",
                "stderr": stderr,
                "latency_ms": elapsed,
                "tools": [],
            }
            self._save_check(server_id, res)
            return res

        raw_tools = ((tools_reply or {}).get("result") or {}).get("tools") or []
        tools_clean = []
        for t in raw_tools:
            if not isinstance(t, dict) or not t.get("name"):
                continue
            tools_clean.append({
                "name": str(t["name"]),
                "description": str(t.get("description") or "")[:400],
                "inputSchema": t.get("inputSchema") or {"type": "object", "properties": {}},
                "readonly_hint": _tool_is_readonly(str(t["name"]), str(t.get("description") or "")),
            })

        init_res = init.get("result") or {}
        res = {
            "ok": True,
            "server_id": server_id,
            "protocol": init_res.get("protocolVersion") or PROTOCOL_VERSION,
            "server_info": init_res.get("serverInfo") or {},
            "latency_ms": elapsed,
            "tools": tools_clean,
            "tool_count": len(tools_clean),
            "stderr": stderr,
            "checked_at": time.time(),
        }
        self._save_check(server_id, res)
        self._record_call({
            "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
            "tool": "verify (tools/list)", "scope": "verify", "ok": True, "latency_ms": elapsed,
            "summary": f"{len(tools_clean)} tools · MCP {res['protocol']}",
        })
        return res

    def _save_check(self, server_id: str, res: Dict[str, Any]) -> None:
        with self._lock:
            data = self._load_raw()
            srv = self._find_raw(data, server_id)
            if srv is None:
                return
            srv["last_check"] = {
                "ok": bool(res.get("ok")),
                "latency_ms": res.get("latency_ms", 0),
                "protocol": res.get("protocol", ""),
                "server_info": res.get("server_info") or {},
                "error": res.get("error", ""),
                "checked_at": time.time(),
            }
            if res.get("ok"):
                srv["tools"] = res.get("tools", [])
            self._save_raw(data)

    def call_tool(
        self,
        server_id: str,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        scope: str = "manual",
        timeout: float = 30.0,
    ) -> Dict[str, Any]:
        """Executes a tool on an external MCP server and records the call in activity."""
        with self._lock:
            data = self._load_raw()
            srv = self._find_raw(data, server_id)
            if srv is None:
                return {"ok": False, "error": f"MCP server '{server_id}' not found."}
            srv_copy = json.loads(json.dumps(srv))

        started = time.monotonic()
        args = arguments if isinstance(arguments, dict) else {}
        try:
            headers, env_map = self._resolve_runtime(srv_copy)
            msgs = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": PROTOCOL_VERSION,
                        "capabilities": {},
                        "clientInfo": {"name": "laravel-dev-mcp-client", "version": "1.0.0"},
                    },
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": args},
                },
            ]
            if srv_copy.get("transport") == "stdio":
                replies, stderr, _ = _stdio_rpc_session(
                    srv_copy.get("command") or "", srv_copy.get("args") or [], env_map, msgs, timeout=timeout
                )
            else:
                replies = _http_rpc_session(srv_copy.get("url") or "", headers, msgs, timeout=timeout)
                stderr = ""
        except Exception as exc:
            elapsed = round((time.monotonic() - started) * 1000)
            self._record_call({
                "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
                "tool": tool_name, "args": _sanitize_args(args), "scope": scope, "ok": False,
                "latency_ms": elapsed, "error": str(exc)[:240],
            })
            return {"ok": False, "error": str(exc), "latency_ms": elapsed}

        elapsed = round((time.monotonic() - started) * 1000)
        reply = replies.get(2)
        if not reply:
            err = f"No response from tool '{tool_name}'." + (f" ({stderr[:200]})" if stderr else "")
            self._record_call({
                "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
                "tool": tool_name, "args": _sanitize_args(args), "scope": scope, "ok": False,
                "latency_ms": elapsed, "error": err[:240],
            })
            return {"ok": False, "error": err, "latency_ms": elapsed}

        if "error" in reply:
            err = str((reply.get("error") or {}).get("message") or reply.get("error"))
            self._record_call({
                "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
                "tool": tool_name, "args": _sanitize_args(args), "scope": scope, "ok": False,
                "latency_ms": elapsed, "error": err[:240],
            })
            return {"ok": False, "error": err, "latency_ms": elapsed}

        result = reply.get("result") or {}
        content = result.get("content") or []
        parts = []
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") == "text":
                parts.append(str(blk.get("text") or ""))
            elif isinstance(blk, dict):
                parts.append(json.dumps(blk, ensure_ascii=False))
        text = "\n".join(parts).strip()
        is_error = bool(result.get("isError"))
        self._record_call({
            "ts": time.time(), "server_id": server_id, "server_name": srv_copy.get("name", server_id),
            "tool": tool_name, "args": _sanitize_args(args), "scope": scope, "ok": not is_error,
            "latency_ms": elapsed, "summary": text[:160],
        })
        return {
            "ok": not is_error,
            "is_error": is_error,
            "content": content,
            "text": text,
            "latency_ms": elapsed,
            "error": text if is_error else "",
        }

    # ── Scope filtering & Agent config builders ──────────────────────────────

    def enabled_servers_for_scope(self, scope: str = "all") -> List[Dict[str, Any]]:
        with self._lock:
            data = self._load_raw()
        out = []
        for s in data.get("servers", []):
            if not isinstance(s, dict) or not s.get("enabled", True):
                continue
            scopes = s.get("scopes") or ["all"]
            if scope == "all" or "all" in scopes or scope in scopes:
                out.append(json.loads(json.dumps(s)))
        return out

    def tools_for_scope(self, scope: str = "studio") -> List[Dict[str, Any]]:
        """Returns cached tool descriptors for all enabled external servers bound to `scope`."""
        tools: List[Dict[str, Any]] = []
        for srv in self.enabled_servers_for_scope(scope):
            sid = srv["id"]
            for t in srv.get("tools") or []:
                if not isinstance(t, dict) or not t.get("name"):
                    continue
                tools.append({
                    "server_id": sid,
                    "server_name": srv.get("name", sid),
                    "name": t["name"],
                    "full_name": f"mcp__{sid}__{t['name']}",
                    "description": f"[{srv.get('name', sid)}] {t.get('description') or ''}".strip(),
                    "inputSchema": t.get("inputSchema") or {"type": "object", "properties": {}},
                    "permission_mode": srv.get("permission_mode", "ask"),
                    "readonly_hint": bool(t.get("readonly_hint", False)),
                })
        return tools

    def scope_summary(self, scope: str = "studio", builtin_tools_count: int = 0) -> Dict[str, Any]:
        srvs = self.enabled_servers_for_scope(scope)
        ext_tools = sum(len(s.get("tools") or []) for s in srvs)
        return {
            "scope": scope,
            "builtin_active": True,
            "builtin_tools": builtin_tools_count,
            "external_servers": len(srvs),
            "external_tools": ext_tools,
            "total_servers": len(srvs) + 1,
            "total_tools": builtin_tools_count + ext_tools,
            "servers": [{"id": s["id"], "name": s.get("name", s["id"]), "transport": s.get("transport"),
                         "tools": len(s.get("tools") or []), "ok": (s.get("last_check") or {}).get("ok")} for s in srvs],
        }

    def acp_mcp_servers(self, scope: str = "studio", builtin_argv: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Builds ACP-compliant `mcpServers` list for `session/new` & `session/load`."""
        servers: List[Dict[str, Any]] = []
        if builtin_argv:
            servers.append({
                "name": "laravel-dev",
                "command": builtin_argv[0],
                "args": list(builtin_argv[1:]),
                "env": [{"name": "LARAVEL_DEV_NONINTERACTIVE", "value": "1"}],
            })
        for srv in self.enabled_servers_for_scope(scope):
            try:
                headers, env_map = self._resolve_runtime(srv)
            except Exception:
                continue
            if srv.get("transport") == "stdio" and srv.get("command"):
                servers.append({
                    "name": srv["id"],
                    "command": srv["command"],
                    "args": list(srv.get("args") or []),
                    "env": [{"name": k, "value": v} for k, v in env_map.items()],
                })
            elif srv.get("url"):
                servers.append({
                    "type": "sse" if srv.get("transport") == "sse" else "http",
                    "name": srv["id"],
                    "url": srv["url"],
                    "headers": [{"name": k, "value": v} for k, v in headers.items()],
                })
        return servers

    def claude_mcp_config(self, scope: str = "studio", builtin_argv: Optional[List[str]] = None) -> Dict[str, Any]:
        """Builds `{"mcpServers": {...}}` JSON for Claude Code `--mcp-config`."""
        out: Dict[str, Any] = {}
        if builtin_argv:
            out["laravel-dev"] = {"command": builtin_argv[0], "args": list(builtin_argv[1:])}
        for srv in self.enabled_servers_for_scope(scope):
            try:
                headers, env_map = self._resolve_runtime(srv)
            except Exception:
                continue
            if srv.get("transport") == "stdio" and srv.get("command"):
                entry: Dict[str, Any] = {"command": srv["command"], "args": list(srv.get("args") or [])}
                if env_map:
                    entry["env"] = env_map
                out[srv["id"]] = entry
            elif srv.get("url"):
                entry = {"type": "sse" if srv.get("transport") == "sse" else "http", "url": srv["url"]}
                if headers:
                    entry["headers"] = headers
                out[srv["id"]] = entry
        return {"mcpServers": out}


def default_builtin_mcp_argv() -> List[str]:
    """Resolves the runnable argv for the built-in laravel-dev MCP server (works in managed & portable modes)."""
    try:
        import sites
        if getattr(sites, "MANAGED", False) and getattr(sites, "CLI", None) and Path(sites.CLI).exists():
            return [str(sites.CLI), "mcp"]
    except Exception:
        pass
    mcp_py = Path(__file__).resolve().parent / "mcp_server.py"
    return [sys.executable, str(mcp_py)]
