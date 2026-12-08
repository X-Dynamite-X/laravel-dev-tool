"""Local Streamable HTTP / SSE MCP Server for laravel-dev-tool.

Exposes the exact same MCP tools/resources/prompts as ui/mcp_server.py over a
loopback-only HTTP server (127.0.0.1:<port>/mcp) protected by a Bearer token.
Allows external personal assistants, web agents, n8n, OpenWebUI, and Hermes
gateway to connect over HTTP in addition to stdio.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Optional

try:
    from osutil import config_dir, private_dir, private_file
    import mcp_server
except ImportError:
    from ui.osutil import config_dir, private_dir, private_file
    from ui import mcp_server

DEFAULT_PORT = 3847
MIN_PORT = 1024
MAX_PORT = 65535
MAX_BODY_BYTES = 1_048_576  # 1 MiB


class McpHttpServer:
    """Loopback Streamable HTTP MCP endpoint backed by mcp_server.process_message."""

    def __init__(
        self,
        cfg_dir: Optional[Path] = None,
        vault: Any = None,
        on_call: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.config_dir = Path(cfg_dir).resolve() if cfg_dir else config_dir()
        self.config_file = self.config_dir / "mcp_http.json"
        self.vault = vault
        self.on_call = on_call
        self._lock = threading.Lock()
        self._httpd: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._running_port: int = 0
        self._active_token: str = ""
        self._started_at: float = 0.0
        self._request_count: int = 0

    # ── Config & Vault ───────────────────────────────────────────────────────

    def _load_cfg(self) -> Dict[str, Any]:
        if self.config_file.is_file():
            try:
                data = json.loads(self.config_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {"port": DEFAULT_PORT, "enabled": False, "token": ""}

    def _save_cfg(self, data: Dict[str, Any]) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        private_dir(self.config_dir)
        tmp = self.config_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        private_file(tmp)
        tmp.replace(self.config_file)

    def _ensure_token(self, cfg: Dict[str, Any]) -> str:
        raw = str(cfg.get("token") or "")
        if raw:
            if raw.startswith("enc:"):
                if self.vault is None or not self.vault.is_unlocked():
                    raise ValueError("Unlock the Credential Vault to start the HTTP MCP server.")
                return self.vault.decrypt(raw)
            return raw
        plain = "ldmcp_" + secrets.token_urlsafe(24)
        stored = self.vault.encrypt(plain) if (self.vault is not None and self.vault.is_enabled() and self.vault.is_unlocked()) else plain
        cfg["token"] = stored
        self._save_cfg(cfg)
        return plain

    def rekey_secrets(self, old_vault_key: Optional[bytes], new_vault_key: Optional[bytes]) -> None:
        from cryptography.fernet import Fernet
        old_f = Fernet(old_vault_key) if old_vault_key else None
        new_f = Fernet(new_vault_key) if new_vault_key else None
        with self._lock:
            cfg = self._load_cfg()
            tok = str(cfg.get("token") or "")
            if not tok:
                return
            if tok.startswith("enc:"):
                if not old_f:
                    return
                try:
                    plain = old_f.decrypt(tok[4:].encode("ascii")).decode("utf-8")
                except Exception:
                    return
            else:
                plain = tok
            cfg["token"] = ("enc:" + new_f.encrypt(plain.encode("utf-8")).decode("ascii")) if new_f else plain
            self._save_cfg(cfg)

    # ── Lifecycle ────────────────────────────────────────────────────────────

    def is_running(self) -> bool:
        return self._httpd is not None and self._thread is not None and self._thread.is_alive()

    def start(self, port: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            cfg = self._load_cfg()
            target_port = int(port if port is not None else cfg.get("port") or DEFAULT_PORT)
            if not (MIN_PORT <= target_port <= MAX_PORT):
                raise ValueError(f"Port must be between {MIN_PORT} and {MAX_PORT}.")
            token = self._ensure_token(cfg)
            self._active_token = token
            if self.is_running() and self._running_port == target_port:
                return self.status(include_token=True)
            if self.is_running():
                self._stop_unlocked()

            parent = self

            class _Handler(BaseHTTPRequestHandler):
                protocol_version = "HTTP/1.1"

                def log_message(self, format, *args):  # noqa: A002
                    return

                def _cors_origin(self) -> str:
                    origin = self.headers.get("Origin") or ""
                    if origin.startswith(("http://127.0.0.1", "http://localhost", "https://127.0.0.1", "https://localhost")):
                        return origin
                    return ""

                def _send_json(self, code: int, payload: Any, extra_headers: Optional[Dict[str, str]] = None) -> None:
                    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(raw)))
                    origin = self._cors_origin()
                    if origin:
                        self.send_header("Access-Control-Allow-Origin", origin)
                        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, Accept, Mcp-Session-Id")
                        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                    for k, v in (extra_headers or {}).items():
                        self.send_header(k, v)
                    self.end_headers()
                    self.wfile.write(raw)

                def _authorized(self) -> bool:
                    auth = self.headers.get("Authorization") or ""
                    if not auth.startswith("Bearer "):
                        return False
                    given = auth[7:].strip()
                    expected = parent._active_token
                    return bool(expected) and secrets.compare_digest(given, expected)

                def do_OPTIONS(self):  # noqa: N802
                    self.send_response(204)
                    origin = self._cors_origin()
                    if origin:
                        self.send_header("Access-Control-Allow-Origin", origin)
                        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, Accept, Mcp-Session-Id")
                        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                    self.send_header("Content-Length", "0")
                    self.end_headers()

                def do_GET(self):  # noqa: N802
                    path = self.path.split("?", 1)[0]
                    if path == "/health":
                        self._send_json(200, {"ok": True, "server": "laravel-dev-mcp", "transport": "streamable-http"})
                        return
                    if path != "/mcp":
                        self._send_json(404, {"error": "Not found"})
                        return
                    if not self._authorized():
                        self._send_json(401, {"error": "Unauthorized: invalid or missing Bearer token."})
                        return
                    self._send_json(200, {
                        "ok": True,
                        "server": "laravel-dev-mcp",
                        "protocol": mcp_server.SUPPORTED_PROTOCOLS[-1],
                        "tools": len(mcp_server.MCP_TOOLS),
                    })

                def do_POST(self):  # noqa: N802
                    path = self.path.split("?", 1)[0]
                    if path != "/mcp":
                        self._send_json(404, {"error": "Not found"})
                        return
                    if not self._authorized():
                        self._send_json(401, {"error": "Unauthorized: invalid or missing Bearer token."})
                        return
                    try:
                        length = int(self.headers.get("Content-Length") or 0)
                    except ValueError:
                        length = 0
                    if length <= 0 or length > MAX_BODY_BYTES:
                        self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid body length"}})
                        return
                    try:
                        body = self.rfile.read(length).decode("utf-8", errors="replace")
                        req = json.loads(body)
                    except Exception as exc:
                        self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}})
                        return

                    if not isinstance(req, dict):
                        self._send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}})
                        return

                    started = time.monotonic()
                    parent._request_count += 1
                    resp = mcp_server.process_message(req)
                    elapsed = round((time.monotonic() - started) * 1000)

                    if parent.on_call and req.get("method") == "tools/call":
                        params = req.get("params") or {}
                        is_err = bool(((resp or {}).get("result") or {}).get("isError"))
                        try:
                            parent.on_call({
                                "ts": time.time(),
                                "server_id": "laravel-dev-http",
                                "server_name": "Laravel Dev (HTTP MCP)",
                                "tool": str(params.get("name") or ""),
                                "scope": "external_http",
                                "ok": not is_err,
                                "latency_ms": elapsed,
                                "summary": "External MCP client call",
                            })
                        except Exception:
                            pass

                    sid = self.headers.get("Mcp-Session-Id") or uuid.uuid4().hex
                    if resp is None:
                        self.send_response(202)
                        self.send_header("Mcp-Session-Id", sid)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    self._send_json(200, resp, {"Mcp-Session-Id": sid})

            class _ReusableThreadingServer(ThreadingHTTPServer):
                allow_reuse_address = True
                daemon_threads = True

            try:
                httpd = _ReusableThreadingServer(("127.0.0.1", target_port), _Handler)
            except OSError as exc:
                raise RuntimeError(f"Could not bind HTTP MCP server on 127.0.0.1:{target_port}: {exc}") from exc

            self._httpd = httpd
            self._running_port = httpd.server_address[1]
            self._started_at = time.time()
            self._thread = threading.Thread(target=httpd.serve_forever, daemon=True, name="ld-mcp-http")
            self._thread.start()

            cfg["port"] = self._running_port
            cfg["enabled"] = True
            self._save_cfg(cfg)
            return self.status(include_token=True)

    def _stop_unlocked(self) -> None:
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except Exception:
                pass
        self._httpd = None
        self._thread = None
        self._running_port = 0

    def stop(self, persist: bool = True) -> Dict[str, Any]:
        with self._lock:
            self._stop_unlocked()
            if persist:
                cfg = self._load_cfg()
                cfg["enabled"] = False
                self._save_cfg(cfg)
            return self.status()

    def rotate_token(self) -> Dict[str, Any]:
        with self._lock:
            cfg = self._load_cfg()
            plain = "ldmcp_" + secrets.token_urlsafe(24)
            stored = self.vault.encrypt(plain) if (self.vault is not None and self.vault.is_enabled() and self.vault.is_unlocked()) else plain
            cfg["token"] = stored
            self._active_token = plain
            self._save_cfg(cfg)
        return self.status(include_token=True)

    def maybe_autostart(self) -> None:
        cfg = self._load_cfg()
        if cfg.get("enabled"):
            try:
                self.start(port=int(cfg.get("port") or DEFAULT_PORT))
            except Exception:
                pass

    def status(self, include_token: bool = False) -> Dict[str, Any]:
        cfg = self._load_cfg()
        port = self._running_port or int(cfg.get("port") or DEFAULT_PORT)
        running = self.is_running()
        token_plain = ""
        vault_locked = False
        raw = str(cfg.get("token") or "")
        if raw.startswith("enc:"):
            if self.vault is not None and self.vault.is_unlocked():
                try:
                    token_plain = self.vault.decrypt(raw)
                except Exception:
                    vault_locked = True
            else:
                vault_locked = True
        else:
            token_plain = raw
        url = f"http://127.0.0.1:{port}/mcp"
        out: Dict[str, Any] = {
            "ok": True,
            "running": running,
            "enabled": bool(cfg.get("enabled")),
            "port": port,
            "url": url,
            "vault_locked": vault_locked,
            "has_token": bool(raw),
            "token_preview": (f"{token_plain[:8]}…{token_plain[-4:]}" if len(token_plain) > 12 else ("••••" if raw else "")),
            "requests": self._request_count,
            "uptime_s": round(time.time() - self._started_at, 1) if running and self._started_at else 0,
        }
        if include_token and token_plain:
            out["token"] = token_plain
        return out
