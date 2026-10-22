"""Database browser (Navicat-style) for MySQL / MariaDB, PostgreSQL and SQLite.

Connections come from three places: the global settings, each site's .env
(DB_* or DATABASE_URL) and connections the user saved. Remote databases are
reached through an SSH tunnel over the server's existing connection, so no
port has to be opened on the server.

Memory: drivers are imported only when first used, live connections are
pooled per (connection, database) and closed after two idle minutes, result
pages are capped and long values are truncated before they reach the UI.
Exports and imports stream row by row / statement by statement.
"""

import base64
import datetime
import decimal
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import unquote, urlparse

from osutil import private_file

DRIVERS = ("mysql", "mariadb", "pgsql", "sqlite")
DRIVER_LABELS = {"mysql": "MySQL", "mariadb": "MariaDB", "pgsql": "PostgreSQL", "sqlite": "SQLite"}
DEFAULT_PORTS = {"mysql": 3306, "mariadb": 3306, "pgsql": 5432}
SYSTEM_DATABASES = {"information_schema", "performance_schema", "mysql", "sys", "template0", "template1"}
IDLE_SECONDS = 120
MAX_CELL = 2000          # characters of a value sent to the grid
MAX_QUERY_ROWS = 1000    # rows per result set in the SQL editor
NAME_RE = re.compile(r"^[A-Za-z0-9_$\-. ]{1,128}$")


class DBError(Exception):
    pass


def _mysql():
    try:
        import pymysql
    except ImportError as exc:
        raise DBError("MySQL support needs PyMySQL: sudo apt install python3-pymysql (or pip install pymysql)") from exc
    return pymysql


def _pg():
    try:
        import psycopg2
        return "psycopg2", psycopg2
    except ImportError:
        pass
    try:
        import psycopg
        return "psycopg", psycopg
    except ImportError as exc:
        raise DBError("PostgreSQL support needs psycopg: sudo apt install python3-psycopg2 (or pip install psycopg[binary])") from exc


def cell(value):
    """A JSON-friendly value for the grid. Returns (value, truncated, editable)."""
    if value is None or isinstance(value, (bool, int)):
        return value, False, True
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else str(value), False, True
    if isinstance(value, decimal.Decimal):
        return str(value), False, True  # keep the exact digits
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
        return value.isoformat(sep=" ") if isinstance(value, datetime.datetime) else value.isoformat(), False, True
    if isinstance(value, datetime.timedelta):
        return str(value), False, True
    if isinstance(value, memoryview):
        value = value.tobytes()
    if isinstance(value, (bytes, bytearray)):
        try:
            text = bytes(value).decode("utf-8")
            if "\x00" not in text:
                value = text
            else:
                raise UnicodeDecodeError("utf-8", b"", 0, 1, "nul")
        except UnicodeDecodeError:
            return f"(binary · {len(value):,} bytes)", False, False
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    value = str(value)
    if len(value) > MAX_CELL:
        return value[:MAX_CELL], True, True
    return value, False, True


# ── SQL splitting (used by the editor and by imports) ────────────────────────

class SQLSplitter:
    """Splits SQL text into statements, chunk by chunk, so a big dump never has
    to be in memory at once. Knows quotes, comments, PostgreSQL $$ bodies and
    the mysql client's DELIMITER command."""

    COMMENT_ONLY = re.compile(r"(--[^\n]*|#[^\n]*|/\*(?!!).*?\*/|\s)+", re.S)

    def __init__(self, driver):
        self.driver = driver
        self.delim = ";"
        self.mode = None
        self.buf = []
        self.pending = ""
        self._build()

    def _build(self):
        parts = ["'", '"', "`", "--", r"/\*", re.escape(self.delim), r"^[ \t]*DELIMITER[ \t]+\S+[ \t]*$"]
        if self.driver in ("mysql", "mariadb"):
            parts.append("#")
        if self.driver == "pgsql":
            parts.append(r"\$[A-Za-z_0-9]*\$")
        self.token = re.compile("|".join(parts), re.M | re.I)

    def _emit(self, out, text):
        self.buf.append(text)
        stmt = "".join(self.buf).strip()
        self.buf = []
        if stmt and self.COMMENT_ONLY.fullmatch(stmt) is None:
            out.append(stmt)

    def _scan(self, text, final=False):
        out, i, start, n = [], 0, 0, len(text)
        while i < n:
            mode = self.mode
            if mode is None:
                m = self.token.search(text, i)
                if not m:
                    break
                tok = m.group(0)
                if tok == self.delim:
                    self._emit(out, text[start:m.start()])
                    i = start = m.end()
                elif tok.strip().upper().startswith("DELIMITER") and len(tok.split()) == 2:
                    self._emit(out, text[start:m.start()])
                    self.delim = tok.split()[1]
                    self._build()
                    i = start = m.end()
                elif tok in ("'", '"', "`"):
                    self.mode = tok
                    i = m.end()
                elif tok in ("--", "#"):
                    self.mode = "line"
                    i = m.end()
                elif tok == "/*":
                    self.mode = "block"
                    i = m.end()
                elif tok.startswith("$"):
                    self.mode = tok
                    i = m.end()
                else:
                    i = m.end()
            elif mode == "line":
                j = text.find("\n", i)
                if j < 0:
                    i = n
                    break
                self.mode, i = None, j + 1
            elif mode == "block":
                j = text.find("*/", i)
                if j < 0:
                    i = n
                    break
                self.mode, i = None, j + 2
            elif mode in ("'", '"', "`"):
                backslash = self.driver in ("mysql", "mariadb") and mode != "`"
                while True:
                    j = text.find(mode, i)
                    if backslash:
                        b = text.find("\\", i)
                        if b != -1 and (j == -1 or b < j):
                            i = b + 2
                            continue
                    if j < 0:
                        i = n
                        break
                    if j + 1 < n and text[j + 1] == mode:  # doubled quote
                        i = j + 2
                        continue
                    if j + 1 == n and not final:  # maybe half of a doubled quote: decide with the next chunk
                        i = j
                        self.buf.append(text[start:i])
                        return out, text[i:]
                    self.mode, i = None, j + 1
                    break
            else:  # $tag$
                j = text.find(mode, i)
                if j < 0:
                    i = n
                    break
                self.mode, i = None, j + len(mode)
        self.buf.append(text[start:])
        return out, ""

    def feed(self, chunk):
        text = self.pending + chunk
        cut = text.rfind("\n") + 1  # tokens never span lines, so scan whole lines only
        if cut == 0:
            self.pending = text
            return []
        out, carry = self._scan(text[:cut])
        self.pending = carry + text[cut:]
        return out

    def finish(self):
        out, _ = self._scan(self.pending, final=True)
        self.pending = ""
        stmt_out = []
        self._emit(stmt_out, "")
        return out + stmt_out


def split_sql(text, driver):
    splitter = SQLSplitter(driver)
    return splitter.feed(text) + splitter.finish()


# ── a live connection ────────────────────────────────────────────────────────

class Session:
    def __init__(self, spec, database):
        self.driver = spec["driver"]
        self.database = database or ""
        self.lock = threading.RLock()
        self.used = time.time()
        self.pg_flavor = ""
        host, port = spec.get("_host") or spec.get("host") or "127.0.0.1", int(spec.get("_port") or spec.get("port") or DEFAULT_PORTS.get(self.driver, 0) or 0)
        try:
            if self.driver in ("mysql", "mariadb"):
                pymysql = _mysql()
                self.raw = pymysql.connect(host=host, port=port, user=spec.get("user") or "root",
                                           password=spec.get("password") or "", database=database or None,
                                           charset="utf8mb4", connect_timeout=8, autocommit=True,
                                           read_timeout=None, local_infile=False)
            elif self.driver == "pgsql":
                self.pg_flavor, module = _pg()
                kwargs = dict(host=host, port=port, user=spec.get("user") or "postgres",
                              password=spec.get("password") or "", connect_timeout=8)
                if self.pg_flavor == "psycopg2":
                    self.raw = module.connect(dbname=database or spec.get("database") or "postgres", **kwargs)
                    self.raw.autocommit = True
                else:
                    self.raw = module.connect(dbname=database or spec.get("database") or "postgres", autocommit=True, **kwargs)
            elif self.driver == "sqlite":
                path = spec.get("file") or ""
                if not path or not Path(path).is_file():
                    raise DBError(f"SQLite file not found: {path or '(none)'}")
                self.raw = sqlite3.connect(path, timeout=8, isolation_level=None, check_same_thread=False)
                self.raw.execute("PRAGMA foreign_keys = ON")
            else:
                raise DBError(f"Unsupported database type: {self.driver}")
        except DBError:
            raise
        except Exception as exc:  # noqa: BLE001 — driver errors differ per library
            raise DBError(friendly_error(exc)) from exc

    # quoting
    def q(self, ident):
        if self.driver in ("mysql", "mariadb"):
            return "`" + ident.replace("`", "``") + "`"
        return '"' + ident.replace('"', '""') + '"'

    def table_ref(self, table):
        if self.driver == "pgsql" and "." in table:
            schema, name = table.split(".", 1)
            return f"{self.q(schema)}.{self.q(name)}"
        return self.q(table)

    @property
    def ph(self):
        return "?" if self.driver == "sqlite" else "%s"

    def cursor(self, server_side=False):
        """A server-side cursor streams rows instead of loading the whole table."""
        if server_side and self.driver in ("mysql", "mariadb"):
            return self.raw.cursor(_mysql().cursors.SSCursor)
        if server_side and self.driver == "pgsql":
            return self.raw.cursor(name=f"ld_{uuid.uuid4().hex[:8]}", withhold=True)
        return self.raw.cursor()

    @staticmethod
    def execute(cur, sql, params=()):
        # MySQL/PostgreSQL drivers %-format the SQL only when params are given,
        # so a literal % must be written %% exactly when params are passed.
        if params:
            cur.execute(sql, tuple(params))
        else:
            cur.execute(sql)

    def all(self, sql, params=()):
        with self.lock:
            self.used = time.time()
            cur = self.raw.cursor()
            try:
                self.execute(cur, sql, params)
                return cur.fetchall() if cur.description else []
            except Exception as exc:  # noqa: BLE001
                raise DBError(friendly_error(exc)) from exc
            finally:
                cur.close()

    def one(self, sql, params=()):
        rows = self.all(sql, params)
        return rows[0] if rows else None

    def run(self, sql, params=()):
        with self.lock:
            self.used = time.time()
            cur = self.raw.cursor()
            try:
                self.execute(cur, sql, params)
                return cur.rowcount
            except Exception as exc:  # noqa: BLE001
                raise DBError(friendly_error(exc)) from exc
            finally:
                cur.close()

    def alive(self):
        try:
            with self.lock:
                if self.driver in ("mysql", "mariadb"):
                    self.raw.ping(reconnect=False)
                else:
                    self.raw.cursor().execute("SELECT 1")
            return True
        except Exception:  # noqa: BLE001
            return False

    def close(self):
        try:
            self.raw.close()
        except Exception:  # noqa: BLE001
            pass


def friendly_error(exc):
    text = str(exc)
    args = getattr(exc, "args", ())
    if len(args) >= 2 and isinstance(args[0], int) and isinstance(args[1], str):
        code, message = args[0], args[1]  # PyMySQL: (1045, "Access denied ...")
        if code == 2003:
            return "Can't reach the database server — is MySQL/MariaDB running?"
        return f"{message} ({code})"
    return text.strip().splitlines()[0] if text.strip() else exc.__class__.__name__


# ── connection specs found in projects ───────────────────────────────────────

def spec_from_env(env, base_path=""):
    """Turn a project's .env values into a connection spec (or None)."""
    url = env.get("DATABASE_URL") or env.get("DB_URL") or ""
    if url:
        spec = spec_from_url(url, base_path)
        if spec:
            return spec
    driver = (env.get("DB_CONNECTION") or "").lower()
    if driver in ("mysql", "mariadb", "pgsql", "postgres", "postgresql"):
        driver = "pgsql" if driver.startswith("postg") else driver
        return {"driver": driver, "host": env.get("DB_HOST") or "127.0.0.1",
                "port": env.get("DB_PORT") or str(DEFAULT_PORTS[driver]),
                "user": env.get("DB_USERNAME") or env.get("DB_USER") or "",
                "password": env.get("DB_PASSWORD") or "", "database": env.get("DB_DATABASE") or ""}
    if driver == "sqlite":
        path = env.get("DB_DATABASE") or "database/database.sqlite"
        if base_path and not os.path.isabs(path):
            path = os.path.join(base_path, path)
        return {"driver": "sqlite", "file": path}
    if env.get("POSTGRES_DB") or env.get("POSTGRES_USER"):
        return {"driver": "pgsql", "host": env.get("POSTGRES_HOST") or "127.0.0.1", "port": env.get("POSTGRES_PORT") or "5432",
                "user": env.get("POSTGRES_USER") or "postgres", "password": env.get("POSTGRES_PASSWORD") or "",
                "database": env.get("POSTGRES_DB") or ""}
    if env.get("DB_NAME") and env.get("DB_HOST"):  # common in Node and Django projects
        port = env.get("DB_PORT") or ""
        driver = "pgsql" if port == "5432" or "postgres" in (env.get("DB_ENGINE") or env.get("DB_DIALECT") or "").lower() else "mysql"
        return {"driver": driver, "host": env["DB_HOST"], "port": port or str(DEFAULT_PORTS[driver]),
                "user": env.get("DB_USER") or env.get("DB_USERNAME") or "", "password": env.get("DB_PASSWORD") or env.get("DB_PASS") or "",
                "database": env["DB_NAME"]}
    return None


def spec_from_url(url, base_path=""):
    if url.startswith("file:"):  # Prisma SQLite: file:./dev.db, relative to prisma/
        path = url[5:]
        if base_path and not os.path.isabs(path):
            path = os.path.normpath(os.path.join(base_path, "prisma", path))
        return {"driver": "sqlite", "file": path}
    parsed = urlparse(url)
    scheme = parsed.scheme.split("+")[0].lower()
    if scheme in ("sqlite", "sqlite3"):
        # sqlite:///relative.db and sqlite:////absolute/path.db (SQLAlchemy, dj-database-url)
        path = unquote(url.split("://", 1)[1]) if "://" in url else ""
        path = path[1:] if path.startswith("/") else path
        if base_path and not os.path.isabs(path):
            path = os.path.join(base_path, path)
        return {"driver": "sqlite", "file": path}
    driver = {"mysql": "mysql", "mariadb": "mariadb", "postgres": "pgsql", "postgresql": "pgsql", "pgsql": "pgsql"}.get(scheme)
    if not driver:
        return None
    return {"driver": driver, "host": parsed.hostname or "127.0.0.1", "port": str(parsed.port or DEFAULT_PORTS[driver]),
            "user": unquote(parsed.username or ""), "password": unquote(parsed.password or ""),
            "database": unquote(parsed.path.lstrip("/").split("?")[0])}


def literal(value, driver):
    """A SQL literal for dumps."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return ("TRUE" if value else "FALSE") if driver == "pgsql" else ("1" if value else "0")
    if isinstance(value, (int, float, decimal.Decimal)):
        return str(value)
    if isinstance(value, memoryview):
        value = value.tobytes()
    if isinstance(value, (bytes, bytearray)):
        return f"'\\x{bytes(value).hex()}'::bytea" if driver == "pgsql" else f"X'{bytes(value).hex()}'"
    if isinstance(value, (datetime.datetime, datetime.date, datetime.time, datetime.timedelta)):
        value = str(value)
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value).replace("'", "''")
    if driver in ("mysql", "mariadb"):
        text = text.replace("\\", "\\\\").replace("\x00", "\\0")
    return f"'{text}'"


# ── manager ──────────────────────────────────────────────────────────────────

class DatabaseManager:
    def __init__(self, config_dir, remote, auto_connections):
        """auto_connections() -> list of specs found in settings and projects."""
        self.file = Path(config_dir) / "connections.json"
        self.remote = remote
        self.auto_connections = auto_connections
        self.ephemeral = {}  # id -> spec, e.g. a server site's database opened this session
        self.pool = {}       # (conn id, database) -> Session
        self.lock = threading.Lock()
        self._reaper = None

    # specs
    def saved(self):
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def _write(self, items):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(items, indent=2), encoding="utf-8")
        private_file(self.file)

    def all_specs(self):
        specs = []
        for spec in self.auto_connections():
            specs.append(spec)
        specs += [dict(s, source="saved") for s in self.saved()]
        specs += list(self.ephemeral.values())
        return specs

    def spec(self, conn_id):
        for spec in self.all_specs():
            if spec["id"] == conn_id:
                return spec
        raise DBError("That connection no longer exists — refresh the list.")

    def list(self):
        out = []
        for spec in self.all_specs():
            item = {k: v for k, v in spec.items() if k not in ("password", "ssh_password", "ssh_passphrase") and not k.startswith("_")}
            item["has_password"] = bool(spec.get("password"))
            item["has_ssh_password"] = bool(spec.get("ssh_password"))
            item["has_ssh_passphrase"] = bool(spec.get("ssh_passphrase"))
            item["label"] = DRIVER_LABELS.get(spec["driver"], spec["driver"])
            item["open"] = any(key[0] == spec["id"] for key in self.pool)
            out.append(item)
        return out

    def clean_spec(self, p):
        driver = p.get("driver")
        if driver not in DRIVERS:
            raise DBError("Pick a database type")
        name = (p.get("name") or "").strip()
        if not name or len(name) > 60:
            raise DBError("Give the connection a name")
        spec = {"id": p.get("id") or f"c{uuid.uuid4().hex[:8]}", "name": name, "driver": driver, "color": p.get("color") or ""}
        if driver == "sqlite":
            path = os.path.expanduser((p.get("file") or "").strip())
            if not path:
                raise DBError("Choose the SQLite database file")
            spec["file"] = path
        else:
            port = str(p.get("port") or DEFAULT_PORTS[driver]).strip()
            if not port.isdigit() or not 0 < int(port) < 65536:
                raise DBError("Port must be a number between 1 and 65535")
            spec.update({"host": (p.get("host") or "127.0.0.1").strip(), "port": port,
                         "user": (p.get("user") or "").strip(), "database": (p.get("database") or "").strip()})
            password = p.get("password")
            if password is None and p.get("id"):  # unchanged: keep the stored one
                password = next((s.get("password", "") for s in self.saved() if s["id"] == p["id"]), "")
            spec["password"] = password or ""

            # Dedicated SSH configuration (Navicat style: custom SSH settings or saved server)
            use_ssh = bool(p.get("use_ssh") or p.get("ssh_host") or p.get("server"))
            spec["use_ssh"] = use_ssh
            if use_ssh:
                ssh_mode = p.get("ssh_mode") or ("server" if p.get("server") and not p.get("ssh_host") else "custom")
                spec["ssh_mode"] = ssh_mode
                if ssh_mode == "server":
                    spec["server"] = p.get("server") or ""
                    spec["ssh_host"] = ""
                    spec["ssh_port"] = ""
                    spec["ssh_user"] = ""
                    spec["ssh_auth"] = ""
                    spec["ssh_password"] = ""
                    spec["ssh_key"] = ""
                    spec["ssh_passphrase"] = ""
                else:
                    spec["server"] = ""
                    spec["ssh_host"] = (p.get("ssh_host") or "").strip()
                    ssh_port = str(p.get("ssh_port") or 22).strip()
                    if ssh_port and not ssh_port.isdigit():
                        raise DBError("SSH port must be a valid number")
                    spec["ssh_port"] = ssh_port or "22"
                    spec["ssh_user"] = (p.get("ssh_user") or "").strip()
                    spec["ssh_auth"] = p.get("ssh_auth") or "password"
                    spec["ssh_key"] = os.path.expanduser((p.get("ssh_key") or "").strip())

                    ssh_pass = p.get("ssh_password")
                    if ssh_pass is None and p.get("id"):
                        ssh_pass = next((s.get("ssh_password", "") for s in self.saved() if s["id"] == p["id"]), "")
                    spec["ssh_password"] = ssh_pass or ""

                    ssh_passphrase = p.get("ssh_passphrase")
                    if ssh_passphrase is None and p.get("id"):
                        ssh_passphrase = next((s.get("ssh_passphrase", "") for s in self.saved() if s["id"] == p["id"]), "")
                    spec["ssh_passphrase"] = ssh_passphrase or ""
            else:
                spec["use_ssh"] = False
                spec["server"] = ""
                spec["ssh_host"] = ""
                spec["ssh_port"] = ""
                spec["ssh_user"] = ""
                spec["ssh_auth"] = ""
                spec["ssh_password"] = ""
                spec["ssh_key"] = ""
                spec["ssh_passphrase"] = ""
        return spec

    def save(self, p):
        spec = self.clean_spec(p)
        items = [s for s in self.saved() if s["id"] != spec["id"]] + [spec]
        items.sort(key=lambda s: s["name"].lower())
        self._write(items)
        self.close_connection(spec["id"])
        if self.remote:
            try:
                self.remote.disconnect(f"dbssh_{spec['id']}")
            except Exception:
                pass
        return {k: v for k, v in spec.items() if k not in ("password", "ssh_password", "ssh_passphrase")}

    def remove(self, conn_id):
        self.close_connection(conn_id)
        if self.remote:
            try:
                self.remote.disconnect(f"dbssh_{conn_id}")
            except Exception:
                pass
        self._write([s for s in self.saved() if s["id"] != conn_id])
        self.ephemeral.pop(conn_id, None)
        return True

    def test_ssh(self, p):
        if self.remote is None:
            raise DBError("SSH is not available in this environment")
        if p.get("ssh_mode") == "server" and p.get("server"):
            return self.remote.test_connection(p["server"])
        ssh_host = (p.get("ssh_host") or "").strip()
        if not ssh_host:
            raise DBError("Enter an SSH host or IP address")
        server = {
            "id": "adhoc_test",
            "host": ssh_host,
            "port": str(p.get("ssh_port") or 22).strip(),
            "user": (p.get("ssh_user") or "").strip(),
            "key": os.path.expanduser((p.get("ssh_key") or "").strip()),
            "password": p.get("ssh_password") or "",
            "passphrase": p.get("ssh_passphrase") or "",
        }
        return self.remote.test_connection(server)

    def test(self, p):
        spec = self.spec(p["id"]) if p.get("id") and p.get("existing") else self.clean_spec(p)
        started = time.time()
        ssh_info = None
        use_ssh = spec.get("use_ssh") or bool(spec.get("ssh_host")) or bool(spec.get("server"))
        if use_ssh and spec.get("driver") != "sqlite":
            ssh_started = time.time()
            try:
                resolved = self._resolve(spec)
                ssh_ms = round((time.time() - ssh_started) * 1000)
                ssh_host = spec.get("ssh_host") or spec.get("server")
                ssh_info = {"ok": True, "ms": ssh_ms, "host": ssh_host}
            except Exception as exc:
                raise DBError(f"SSH Tunnel Failed: {exc}") from exc
        else:
            resolved = self._resolve(spec)

        session = Session(resolved, spec.get("database") or "")
        try:
            version = self._version(session)
        except Exception as exc:
            if ssh_info:
                raise DBError(f"SSH Tunnel connected ({ssh_info['ms']}ms), but Database connection failed: {exc}") from exc
            raise
        finally:
            session.close()
        total_ms = round((time.time() - started) * 1000)
        res = {"ok": True, "version": version, "ms": total_ms}
        if ssh_info:
            res["ssh"] = ssh_info
        return res

    def add_ephemeral(self, spec):
        spec = dict(spec)
        spec.setdefault("id", f"e{uuid.uuid4().hex[:8]}")
        self.ephemeral[spec["id"]] = spec
        return spec["id"]

    # pool
    def _resolve(self, spec):
        """Point a spec that goes through an SSH server at the local end of a tunnel."""
        if spec.get("driver") == "sqlite":
            return spec
        use_ssh = spec.get("use_ssh") or bool(spec.get("ssh_host")) or bool(spec.get("server"))
        if not use_ssh:
            return spec
        if self.remote is None:
            raise DBError("SSH tunnels are not available")

        ssh_mode = spec.get("ssh_mode") or ("server" if spec.get("server") and not spec.get("ssh_host") else "custom")
        if ssh_mode == "server" and spec.get("server"):
            server_id = spec["server"]
        elif spec.get("ssh_host"):
            adhoc = {
                "id": f"dbssh_{spec.get('id', 'adhoc')}",
                "name": f"DB SSH ({spec['ssh_host']})",
                "host": spec["ssh_host"],
                "port": str(spec.get("ssh_port") or 22),
                "user": spec.get("ssh_user") or "",
                "key": spec.get("ssh_key") or "",
                "password": spec.get("ssh_password") or "",
                "passphrase": spec.get("ssh_passphrase") or "",
            }
            self.remote.register_adhoc(adhoc)
            server_id = adhoc["id"]
        elif spec.get("server"):
            server_id = spec["server"]
        else:
            return spec

        port = self.remote.forward(server_id, spec.get("host") or "127.0.0.1",
                                   int(spec.get("port") or DEFAULT_PORTS.get(spec["driver"], 3306)))
        return dict(spec, _host="127.0.0.1", _port=port)

    def session(self, conn_id, database=""):
        spec = self.spec(conn_id)
        if spec["driver"] == "sqlite":
            database = "main"
        key = (conn_id, database or "")
        with self.lock:
            session = self.pool.get(key)
        if session is not None:
            if time.time() - session.used < 30 or session.alive():
                session.used = time.time()
                return session
            self._drop(key)
        session = Session(self._resolve(spec), database if spec["driver"] != "sqlite" else "")
        with self.lock:
            old = self.pool.get(key)
            self.pool[key] = session
        if old is not None:
            old.close()
        self._start_reaper()
        return session

    def _drop(self, key):
        with self.lock:
            session = self.pool.pop(key, None)
        if session:
            session.close()

    def close_connection(self, conn_id):
        for key in [k for k in list(self.pool) if k[0] == conn_id]:
            self._drop(key)
        return True

    def close_all(self):
        for key in list(self.pool):
            self._drop(key)

    def _start_reaper(self):
        if self._reaper and self._reaper.is_alive():
            return

        def reap():
            while True:
                time.sleep(30)
                with self.lock:
                    idle = [k for k, s in self.pool.items() if time.time() - s.used > IDLE_SECONDS]
                for key in idle:
                    self._drop(key)
                if not self.pool:
                    return

        self._reaper = threading.Thread(target=reap, daemon=True)
        self._reaper.start()

    def _version(self, s):
        if s.driver == "sqlite":
            return "SQLite " + sqlite3.sqlite_version
        row = s.one("SELECT VERSION()" if s.driver != "pgsql" else "SHOW server_version")
        return str(row[0]) if row else ""

    # browsing
    def databases(self, conn_id):
        spec = self.spec(conn_id)
        if spec["driver"] == "sqlite":
            return {"databases": [{"name": "main", "system": False}], "version": "SQLite " + sqlite3.sqlite_version}
        s = self.session(conn_id, spec.get("database") or "")
        if s.driver == "pgsql":
            names = [r[0] for r in s.all("SELECT datname FROM pg_database WHERE NOT datistemplate ORDER BY datname")]
        else:
            names = [r[0] for r in s.all("SHOW DATABASES")]
        return {"databases": [{"name": n, "system": n in SYSTEM_DATABASES or (s.driver == "pgsql" and n == "postgres")} for n in names],
                "version": self._version(s), "default": spec.get("database") or ""}

    def tables(self, conn_id, database):
        s = self.session(conn_id, database)
        items = []
        if s.driver in ("mysql", "mariadb"):
            rows = s.all("SELECT TABLE_NAME, TABLE_TYPE, TABLE_ROWS, DATA_LENGTH + INDEX_LENGTH, ENGINE, TABLE_COMMENT "
                         "FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s ORDER BY TABLE_NAME", (database,))
            for name, kind, rows_est, size, engine, comment in rows:
                items.append({"name": name, "view": kind == "VIEW", "rows": rows_est, "size": size, "engine": engine or "", "comment": comment or ""})
        elif s.driver == "pgsql":
            rows = s.all("""
                SELECT n.nspname, c.relname, c.relkind, c.reltuples::bigint, pg_total_relation_size(c.oid)
                FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind IN ('r', 'v', 'm', 'p') AND n.nspname NOT IN ('pg_catalog', 'information_schema')
                  AND n.nspname NOT LIKE 'pg_toast%'
                ORDER BY n.nspname <> 'public', n.nspname, c.relname""")
            for schema, name, kind, rows_est, size in rows:
                items.append({"name": name if schema == "public" else f"{schema}.{name}", "view": kind in ("v", "m"),
                              "rows": max(rows_est, 0) if rows_est is not None else None, "size": size, "engine": "", "comment": ""})
        else:
            for name, kind in s.all("SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') "
                                    "AND name NOT LIKE 'sqlite_%' ORDER BY name"):
                items.append({"name": name, "view": kind == "view", "rows": None, "size": None, "engine": "", "comment": ""})
        return items

    def structure(self, conn_id, database, table):
        s = self.session(conn_id, database)
        columns, indexes, fks, ddl = [], [], [], ""
        if s.driver in ("mysql", "mariadb"):
            for row in s.all("SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_KEY, EXTRA, COLUMN_COMMENT "
                             "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s ORDER BY ORDINAL_POSITION",
                             (database, table)):
                columns.append({"name": row[0], "type": row[1], "nullable": row[2] == "YES", "default": row[3],
                                "pk": row[4] == "PRI", "auto": "auto_increment" in (row[5] or ""), "extra": row[5] or "", "comment": row[6] or ""})
            grouped = {}
            for name, column, non_unique, kind in s.all(
                    "SELECT INDEX_NAME, COLUMN_NAME, NON_UNIQUE, INDEX_TYPE FROM information_schema.STATISTICS "
                    "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s ORDER BY INDEX_NAME, SEQ_IN_INDEX", (database, table)):
                entry = grouped.setdefault(name, {"name": name, "columns": [], "unique": not non_unique, "primary": name == "PRIMARY", "type": kind})
                entry["columns"].append(column)
            indexes = list(grouped.values())
            fk_map = {}
            for name, column, ref_table, ref_column, on_update, on_delete in s.all(
                    "SELECT k.CONSTRAINT_NAME, k.COLUMN_NAME, k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME, r.UPDATE_RULE, r.DELETE_RULE "
                    "FROM information_schema.KEY_COLUMN_USAGE k JOIN information_schema.REFERENTIAL_CONSTRAINTS r "
                    "ON r.CONSTRAINT_SCHEMA = k.CONSTRAINT_SCHEMA AND r.CONSTRAINT_NAME = k.CONSTRAINT_NAME "
                    "WHERE k.TABLE_SCHEMA = %s AND k.TABLE_NAME = %s ORDER BY k.CONSTRAINT_NAME, k.ORDINAL_POSITION", (database, table)):
                entry = fk_map.setdefault(name, {"name": name, "columns": [], "ref_table": ref_table, "ref_columns": [],
                                                 "on_update": on_update, "on_delete": on_delete})
                entry["columns"].append(column)
                entry["ref_columns"].append(ref_column)
            fks = list(fk_map.values())
            row = s.one(f"SHOW CREATE TABLE {s.q(table)}")
            ddl = row[1] if row else ""
        elif s.driver == "pgsql":
            schema, name = table.split(".", 1) if "." in table else ("public", table)
            pks = {r[0] for r in s.all("""
                SELECT a.attname FROM pg_index i
                JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = ANY(i.indkey)
                WHERE i.indrelid = %s::regclass AND i.indisprimary""", (s.table_ref(table),))}
            for col, kind, nullable, default, comment in s.all("""
                SELECT c.column_name,
                       CASE WHEN c.data_type IN ('character varying', 'character') AND c.character_maximum_length IS NOT NULL
                            THEN c.data_type || '(' || c.character_maximum_length || ')'
                            WHEN c.data_type = 'USER-DEFINED' THEN c.udt_name ELSE c.data_type END,
                       c.is_nullable, c.column_default,
                       col_description((quote_ident(c.table_schema) || '.' || quote_ident(c.table_name))::regclass, c.ordinal_position)
                FROM information_schema.columns c WHERE c.table_schema = %s AND c.table_name = %s ORDER BY c.ordinal_position""",
                    (schema, name)):
                columns.append({"name": col, "type": kind, "nullable": nullable == "YES", "default": default, "pk": col in pks,
                                "auto": bool(default and "nextval(" in default), "extra": "", "comment": comment or ""})
            for idx_name, definition in s.all("SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = %s AND tablename = %s ORDER BY indexname", (schema, name)):
                cols = re.search(r"\((.*)\)", definition)
                indexes.append({"name": idx_name, "columns": [c.strip().strip('"') for c in cols.group(1).split(",")] if cols else [],
                                "unique": "UNIQUE" in definition, "primary": idx_name.endswith("_pkey"), "type": (re.search(r"USING (\w+)", definition) or [None, ""])[1]})
            fk_map = {}
            for fk_name, col, ref_table, ref_col, on_update, on_delete in s.all("""
                SELECT tc.constraint_name, kcu.column_name, ccu.table_name, ccu.column_name, rc.update_rule, rc.delete_rule
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name
                JOIN information_schema.referential_constraints rc ON rc.constraint_name = tc.constraint_name
                WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = %s AND tc.table_name = %s""", (schema, name)):
                entry = fk_map.setdefault(fk_name, {"name": fk_name, "columns": [], "ref_table": ref_table, "ref_columns": [],
                                                    "on_update": on_update, "on_delete": on_delete})
                entry["columns"].append(col)
                entry["ref_columns"].append(ref_col)
            fks = list(fk_map.values())
            ddl = self._pg_ddl(s, table, columns, indexes)
        else:
            for _cid, col, kind, notnull, default, pk in s.all(f"PRAGMA table_info({s.q(table)})"):
                columns.append({"name": col, "type": kind, "nullable": not notnull, "default": default, "pk": bool(pk),
                                "auto": bool(pk) and kind.upper() == "INTEGER", "extra": "", "comment": ""})
            for row in s.all(f"PRAGMA index_list({s.q(table)})"):
                idx_name, unique = row[1], bool(row[2])
                cols = [r[2] for r in s.all(f"PRAGMA index_info({s.q(idx_name)})")]
                indexes.append({"name": idx_name, "columns": cols, "unique": unique, "primary": len(row) > 3 and row[3] == "pk", "type": ""})
            fk_map = {}
            for row in s.all(f"PRAGMA foreign_key_list({s.q(table)})"):
                entry = fk_map.setdefault(row[0], {"name": f"fk_{row[0]}", "columns": [], "ref_table": row[2], "ref_columns": [],
                                                   "on_update": row[5], "on_delete": row[6]})
                entry["columns"].append(row[3])
                entry["ref_columns"].append(row[4])
            fks = list(fk_map.values())
            row = s.one("SELECT sql FROM sqlite_master WHERE name = ?", (table,))
            ddl = (row[0] or "") if row else ""
        return {"columns": columns, "indexes": indexes, "foreign_keys": fks, "ddl": ddl}

    def hologram(self, conn_id, database):
        s = self.session(conn_id, database)
        tables = []
        relations = []

        if s.driver in ("mysql", "mariadb"):
            table_rows = s.all(
                "SELECT TABLE_NAME, TABLE_ROWS, DATA_LENGTH + INDEX_LENGTH, TABLE_COMMENT "
                "FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE' "
                "ORDER BY TABLE_NAME", (database,))
            col_rows = s.all(
                "SELECT TABLE_NAME, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_DEFAULT, COLUMN_KEY, EXTRA, COLUMN_COMMENT "
                "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = %s "
                "ORDER BY TABLE_NAME, ORDINAL_POSITION", (database,))
            table_cols = {}
            for tname, cname, ctype, nullable, default, ckey, extra, comment in col_rows:
                table_cols.setdefault(tname, []).append({
                    "name": cname, "type": ctype, "pk": ckey == "PRI",
                    "nullable": nullable == "YES", "default": default,
                    "auto": "auto_increment" in (extra or ""), "comment": comment or ""
                })
            fk_rows = s.all(
                "SELECT k.TABLE_NAME, k.COLUMN_NAME, k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME, "
                "k.CONSTRAINT_NAME, r.UPDATE_RULE, r.DELETE_RULE "
                "FROM information_schema.KEY_COLUMN_USAGE k "
                "JOIN information_schema.REFERENTIAL_CONSTRAINTS r "
                "ON r.CONSTRAINT_SCHEMA = k.CONSTRAINT_SCHEMA AND r.CONSTRAINT_NAME = k.CONSTRAINT_NAME "
                "WHERE k.TABLE_SCHEMA = %s AND k.REFERENCED_TABLE_NAME IS NOT NULL "
                "ORDER BY k.TABLE_NAME, k.ORDINAL_POSITION", (database,))
            for tname, col, ref_table, ref_col, cname, on_upd, on_del in fk_rows:
                relations.append({
                    "id": f"{tname}_{col}_{ref_table}_{ref_col}",
                    "source_table": tname, "source_col": col,
                    "target_table": ref_table, "target_col": ref_col,
                    "constraint": cname, "on_update": on_upd or "", "on_delete": on_del or "",
                    "inferred": False
                })
            for tname, rows_est, size, comment in table_rows:
                tables.append({
                    "name": tname, "rows": rows_est, "size": size, "comment": comment or "",
                    "columns": table_cols.get(tname, [])
                })

        elif s.driver == "pgsql":
            schema = "public"
            table_rows = s.all("""
                SELECT c.relname, c.reltuples::bigint, pg_total_relation_size(c.oid),
                       obj_description(c.oid, 'pg_class')
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind IN ('r', 'p') AND n.nspname = %s
                ORDER BY c.relname""", (schema,))
            pks_by_table = {}
            for tname, attname in s.all("""
                SELECT c.relname, a.attname
                FROM pg_index i
                JOIN pg_class c ON c.oid = i.indrelid
                JOIN pg_namespace n ON n.oid = c.relnamespace
                JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY(i.indkey)
                WHERE n.nspname = %s AND i.indisprimary""", (schema,)):
                pks_by_table.setdefault(tname, set()).add(attname)
            col_rows = s.all("""
                SELECT c.table_name, c.column_name,
                       CASE WHEN c.data_type IN ('character varying', 'character') AND c.character_maximum_length IS NOT NULL
                            THEN c.data_type || '(' || c.character_maximum_length || ')'
                            WHEN c.data_type = 'USER-DEFINED' THEN c.udt_name ELSE c.data_type END,
                       c.is_nullable, c.column_default
                FROM information_schema.columns c
                WHERE c.table_schema = %s
                ORDER BY c.table_name, c.ordinal_position""", (schema,))
            table_cols = {}
            for tname, col, kind, nullable, default in col_rows:
                table_cols.setdefault(tname, []).append({
                    "name": col, "type": kind, "pk": col in pks_by_table.get(tname, set()),
                    "nullable": nullable == "YES", "default": default,
                    "auto": bool(default and "nextval(" in default), "comment": ""
                })
            fk_rows = s.all("""
                SELECT tc.table_name, kcu.column_name, ccu.table_name AS ref_table, ccu.column_name AS ref_col,
                       tc.constraint_name, rc.update_rule, rc.delete_rule
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name = tc.constraint_name
                JOIN information_schema.referential_constraints rc ON rc.constraint_name = tc.constraint_name
                WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = %s""", (schema,))
            for tname, col, ref_table, ref_col, cname, on_upd, on_del in fk_rows:
                relations.append({
                    "id": f"{tname}_{col}_{ref_table}_{ref_col}",
                    "source_table": tname, "source_col": col,
                    "target_table": ref_table, "target_col": ref_col,
                    "constraint": cname, "on_update": on_upd or "", "on_delete": on_del or "",
                    "inferred": False
                })
            for tname, rows_est, size, comment in table_rows:
                tables.append({
                    "name": tname, "rows": max(rows_est, 0) if rows_est is not None else None,
                    "size": size, "comment": comment or "", "columns": table_cols.get(tname, [])
                })

        else:
            for tname, in s.all("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
                cols = []
                for _cid, col, kind, notnull, default, pk in s.all(f"PRAGMA table_info({s.q(tname)})"):
                    cols.append({
                        "name": col, "type": kind, "pk": bool(pk),
                        "nullable": not notnull, "default": default,
                        "auto": bool(pk) and (kind or "").upper() == "INTEGER",
                        "comment": ""
                    })
                for row in s.all(f"PRAGMA foreign_key_list({s.q(tname)})"):
                    relations.append({
                        "id": f"{tname}_{row[3]}_{row[2]}_{row[4]}",
                        "source_table": tname, "source_col": row[3],
                        "target_table": row[2], "target_col": row[4],
                        "constraint": f"fk_{row[0]}", "on_update": row[5] or "", "on_delete": row[6] or "",
                        "inferred": False
                    })
                tables.append({
                    "name": tname, "rows": None, "size": None, "comment": "", "columns": cols
                })

        relations += self._infer_relations(tables, relations)
        return {"tables": tables, "relations": relations, "database": database}

    @staticmethod
    def _infer_relations(tables, explicit_relations):
        existing = {(r["source_table"], r["source_col"]) for r in explicit_relations}
        table_map = {t["name"].lower(): t for t in tables}
        inferred = []
        for t in tables:
            tname = t["name"]
            for col in t.get("columns", []):
                cname = col["name"]
                if (tname, cname) in existing:
                    continue
                if not cname.endswith("_id") or len(cname) <= 3:
                    continue
                prefix = cname[:-3].lower()
                candidates = [
                    prefix + "s",
                    prefix + "es",
                    prefix[:-1] + "ies" if prefix.endswith("y") else None,
                    prefix
                ]
                matches = [c for c in candidates if c and c in table_map and c != tname.lower()]
                if not matches:
                    continue
                target_table = table_map[matches[0]]["name"]
                target_cols = [c["name"] for c in table_map[matches[0]].get("columns", [])]
                target_col = "id" if "id" in target_cols else (f"{prefix}_id" if f"{prefix}_id" in target_cols else (target_cols[0] if target_cols else ""))
                if target_col:
                    inferred.append({
                        "id": f"inf_{tname}_{cname}_{target_table}_{target_col}",
                        "source_table": tname,
                        "source_col": cname,
                        "target_table": target_table,
                        "target_col": target_col,
                        "constraint": "inferred",
                        "on_update": "",
                        "on_delete": "",
                        "inferred": True
                    })
        return inferred

    def _pg_ddl(self, s, table, columns, indexes):
        lines = []
        for c in columns:
            line = f"  {s.q(c['name'])} {c['type']}"
            if c["default"] is not None:
                line += f" DEFAULT {c['default']}"
            if not c["nullable"]:
                line += " NOT NULL"
            lines.append(line)
        pks = [c["name"] for c in columns if c["pk"]]
        if pks:
            lines.append(f"  PRIMARY KEY ({', '.join(s.q(p) for p in pks)})")
        ddl = f"CREATE TABLE {s.table_ref(table)} (\n" + ",\n".join(lines) + "\n);"
        extra = [i for i in indexes if not i["primary"]]
        if extra:
            defs = s.all("SELECT indexdef FROM pg_indexes WHERE schemaname = %s AND tablename = %s AND indexname = ANY(%s)",
                         (*(table.split(".", 1) if "." in table else ("public", table)), [i["name"] for i in extra]))
            ddl += "\n" + "\n".join(d[0] + ";" for d in defs)
        return ddl

    # rows
    def _identity(self, s, table, columns):
        """How rows of this table are addressed when editing: its primary key,
        or the engine's physical row id (SQLite rowid, PostgreSQL ctid)."""
        pks = [c["name"] for c in columns if c["pk"]]
        if pks:
            return pks, ""
        if s.driver == "sqlite":
            return ["__rowid__"], "rowid AS __rowid__"
        if s.driver == "pgsql":
            return ["__ctid__"], "ctid::text AS __ctid__"
        return [], ""

    def _where(self, s, columns, filters, search, raw_where):
        clauses, params = [], []
        names = {c["name"] for c in columns}
        for f in filters or []:
            col, op, value = f.get("column"), (f.get("op") or "=").upper(), f.get("value")
            if col not in names:
                continue
            ref = s.q(col)
            if op in ("IS NULL", "IS NOT NULL"):
                clauses.append(f"{ref} {op}")
            elif op in ("=", "!=", "<", ">", "<=", ">=", "LIKE", "NOT LIKE"):
                if s.driver == "pgsql" and "LIKE" in op:
                    ref += "::text"
                clauses.append(f"{ref} {op.replace('!=', '<>')} {s.ph}")
                params.append(value)
            elif op == "CONTAINS":
                clauses.append(f"{ref}{'::text' if s.driver == 'pgsql' else ''} LIKE {s.ph}")
                params.append(f"%{value}%")
        if search:
            like = []
            for c in columns:
                like.append(f"{s.q(c['name'])}::text ILIKE {s.ph}" if s.driver == "pgsql" else f"{s.q(c['name'])} LIKE {s.ph}")
                params.append(f"%{search}%")
            if like:
                clauses.append("(" + " OR ".join(like) + ")")
        if raw_where and raw_where.strip():
            raw = raw_where.strip().rstrip(";")
            if params and s.driver != "sqlite":  # see Session.execute
                raw = raw.replace("%", "%%")
            clauses.append(f"({raw})")
        return (" WHERE " + " AND ".join(clauses)) if clauses else "", params

    def rows(self, conn_id, database, table, page=1, limit=100, sort="", direction="ASC",
             filters=None, search="", where=""):
        s = self.session(conn_id, database)
        info = self.structure(conn_id, database, table)
        columns = info["columns"]
        identity, extra_select = self._identity(s, table, columns)
        page, limit = max(1, int(page or 1)), min(1000, max(1, int(limit or 100)))
        where_sql, params = self._where(s, columns, filters, (search or "").strip(), where)
        order = ""
        if sort and sort in {c["name"] for c in columns}:
            order = f" ORDER BY {s.q(sort)} {'DESC' if str(direction).upper() == 'DESC' else 'ASC'}"
        elif identity and identity[0] not in ("__ctid__",):
            order = " ORDER BY " + ", ".join("rowid" if i == "__rowid__" else s.q(i) for i in identity)

        estimated = False
        total = None
        if not where_sql and s.driver in ("mysql", "mariadb"):
            row = s.one("SELECT TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s", (database, table))
            if row and row[0] and row[0] > 200000:  # COUNT(*) on a big InnoDB table takes seconds
                total, estimated = int(row[0]), True
        if total is None:
            total = s.one(f"SELECT COUNT(*) FROM {s.table_ref(table)}{where_sql}", tuple(params))[0]

        select = f"SELECT {extra_select + ', ' if extra_select else ''}* FROM {s.table_ref(table)}{where_sql}{order} LIMIT {limit} OFFSET {(page - 1) * limit}"
        with s.lock:
            s.used = time.time()
            cur = s.raw.cursor()
            try:
                try:
                    s.execute(cur, select, params)
                except Exception:
                    if not extra_select or s.driver != "sqlite":
                        raise
                    identity, extra_select = [], ""  # WITHOUT ROWID table
                    s.execute(cur, select.replace("rowid AS __rowid__, ", ""), params)
                names = [d[0] for d in cur.description]
                raw_rows = cur.fetchall()
            finally:
                cur.close()

        rows, truncated, binary = [], [], set()
        for r_index, raw in enumerate(raw_rows):
            out = []
            for c_index, value in enumerate(raw):
                value, cut, editable = cell(value)
                if cut:
                    truncated.append([r_index, c_index])
                if not editable:
                    binary.add(names[c_index])
                out.append(value)
            rows.append(out)
        meta = {c["name"]: c for c in columns}
        return {
            "columns": [dict(meta.get(n, {"name": n, "type": "", "nullable": True, "pk": False, "auto": False}),
                             hidden=n in ("__rowid__", "__ctid__"), binary=n in binary) for n in names],
            "identity": identity, "rows": rows, "truncated": truncated,
            "total": total, "estimated": estimated, "page": page, "limit": limit,
            "pages": max(1, -(-total // limit)), "view": info["ddl"].upper().startswith("CREATE VIEW") if info["ddl"] else False,
        }

    def cell_value(self, conn_id, database, table, key, column):
        s = self.session(conn_id, database)
        where, params = self._key_where(s, key)
        row = s.one(f"SELECT {s.q(column)} FROM {s.table_ref(table)} WHERE {where} LIMIT 1", tuple(params))
        if row is None:
            raise DBError("Row not found — it may have changed. Refresh.")
        value = row[0]
        if isinstance(value, (bytes, bytearray, memoryview)):
            return {"value": f"(binary · {len(bytes(value)):,} bytes)", "binary": True}
        return {"value": cell(value)[0] if not isinstance(value, str) else value, "binary": False}

    def _key_where(self, s, key):
        if not key:
            raise DBError("Can't tell which row to change — refresh and try again.")
        parts, params = [], []
        for col, value in key.items():
            if col == "__rowid__":
                parts.append(f"rowid = {s.ph}")
            elif col == "__ctid__":
                parts.append(f"ctid = {s.ph}::tid")
            elif value is None:
                parts.append(f"{s.q(col)} IS NULL")
                continue
            else:
                parts.append(f"{s.q(col)} = {s.ph}")
            params.append(value)
        return " AND ".join(parts), params

    def apply(self, conn_id, database, table, changes):
        """Save edits from the grid in one transaction: {"updates": [{"key", "values"}], "inserts": [{...}], "deletes": [{"key"}]}."""
        s = self.session(conn_id, database)
        info = self.structure(conn_id, database, table)
        names = {c["name"] for c in info["columns"]}
        counts = {"updated": 0, "inserted": 0, "deleted": 0}

        def check(cols):
            bad = [c for c in cols if c not in names]
            if bad:
                raise DBError(f"Unknown column: {bad[0]}")

        with s.lock:
            s.used = time.time()
            cur = s.raw.cursor()
            try:
                cur.execute("BEGIN")
                # Tables without a key are matched on every column; LIMIT 1 then
                # keeps one edit from touching identical duplicate rows (MySQL).
                limit = " LIMIT 1" if s.driver in ("mysql", "mariadb") else ""
                for item in changes.get("deletes") or []:
                    where, params = self._key_where(s, item.get("key"))
                    s.execute(cur, f"DELETE FROM {s.table_ref(table)} WHERE {where}{limit if item.get('match_all') else ''}", params)
                    counts["deleted"] += cur.rowcount
                for item in changes.get("updates") or []:
                    values = item.get("values") or {}
                    if not values:
                        continue
                    check(values)
                    where, params = self._key_where(s, item.get("key"))
                    sets = ", ".join(f"{s.q(c)} = {s.ph}" for c in values)
                    s.execute(cur, f"UPDATE {s.table_ref(table)} SET {sets} WHERE {where}{limit if item.get('match_all') else ''}",
                              (*values.values(), *params))
                    if cur.rowcount == 0:
                        raise DBError("A row you edited no longer matches — someone changed it. Refresh and try again.")
                    counts["updated"] += cur.rowcount
                for values in changes.get("inserts") or []:
                    values = dict(values)
                    check(values)
                    if values:
                        cols = ", ".join(s.q(c) for c in values)
                        marks = ", ".join(s.ph for _ in values)
                        s.execute(cur, f"INSERT INTO {s.table_ref(table)} ({cols}) VALUES ({marks})", tuple(values.values()))
                    else:
                        cur.execute(f"INSERT INTO {s.table_ref(table)} DEFAULT VALUES" if s.driver != "mysql" and s.driver != "mariadb"
                                    else f"INSERT INTO {s.table_ref(table)} () VALUES ()")
                    counts["inserted"] += 1
                cur.execute("COMMIT")
            except DBError:
                cur.execute("ROLLBACK")
                raise
            except Exception as exc:  # noqa: BLE001
                try:
                    cur.execute("ROLLBACK")
                except Exception:  # noqa: BLE001
                    pass
                raise DBError(friendly_error(exc)) from exc
            finally:
                cur.close()
        return counts

    # SQL editor
    def query(self, conn_id, database, sql):
        s = self.session(conn_id, database)
        statements = split_sql(sql or "", s.driver)
        if not statements:
            raise DBError("Write a query first")
        results = []
        with s.lock:
            for index, statement in enumerate(statements):
                s.used = time.time()
                started = time.time()
                cur = s.raw.cursor()
                try:
                    cur.execute(statement)
                    ms = round((time.time() - started) * 1000, 1)
                    short = re.sub(r"\s+", " ", statement)[:120]
                    if cur.description:
                        names = [d[0] for d in cur.description]
                        fetched = cur.fetchmany(MAX_QUERY_ROWS + 1)
                        more = len(fetched) > MAX_QUERY_ROWS
                        rows = [[cell(v)[0] for v in r] for r in fetched[:MAX_QUERY_ROWS]]
                        results.append({"sql": short, "columns": names, "rows": rows, "more": more, "ms": ms})
                    else:
                        results.append({"sql": short, "affected": cur.rowcount, "ms": ms})
                except Exception as exc:  # noqa: BLE001
                    results.append({"sql": re.sub(r"\s+", " ", statement)[:120], "error": friendly_error(exc), "index": index})
                    break
                finally:
                    cur.close()
                with_rows = [r for r in results if r.get("rows")]
                if len(with_rows) > 5:  # a script of many SELECTs: keep the last five grids
                    with_rows[0]["rows"], with_rows[0]["dropped"] = [], True
        return {"results": results, "count": len(statements)}

    # databases & tables
    def create_database(self, conn_id, name, charset="utf8mb4", collation="utf8mb4_unicode_ci"):
        if not NAME_RE.fullmatch(name or ""):
            raise DBError("Use letters, numbers, - and _ for the database name")
        spec = self.spec(conn_id)
        s = self.session(conn_id, spec.get("database") or "")
        if s.driver == "sqlite":
            raise DBError("A SQLite connection is a single database file")
        if s.driver == "pgsql":
            s.run(f"CREATE DATABASE {s.q(name)}")
        else:
            if not re.fullmatch(r"[a-z0-9_]+", charset or "") or not re.fullmatch(r"[a-z0-9_]+", collation or ""):
                raise DBError("Invalid charset")
            s.run(f"CREATE DATABASE {s.q(name)} CHARACTER SET {charset} COLLATE {collation}")
        return True

    def drop_database(self, conn_id, name):
        if name in SYSTEM_DATABASES:
            raise DBError("System databases can't be dropped")
        spec = self.spec(conn_id)
        for key in [k for k in list(self.pool) if k == (conn_id, name)]:
            self._drop(key)
        s = self.session(conn_id, spec.get("database") if spec.get("database") != name else "")
        if s.driver == "sqlite":
            raise DBError("Delete the SQLite file instead")
        s.run(f"DROP DATABASE {s.q(name)}")
        return True

    def table_op(self, conn_id, database, table, op, target=""):
        s = self.session(conn_id, database)
        ref = s.table_ref(table)
        if op == "truncate":
            s.run(f"DELETE FROM {ref}" if s.driver == "sqlite" else f"TRUNCATE TABLE {ref}")
        elif op == "drop":
            is_view = False
            for t in self.tables(conn_id, database):
                if t["name"] == table:
                    is_view = t["view"]
            s.run(f"DROP {'VIEW' if is_view else 'TABLE'} {ref}")
        elif op == "rename":
            if not NAME_RE.fullmatch(target or ""):
                raise DBError("Invalid table name")
            if s.driver in ("mysql", "mariadb"):
                s.run(f"RENAME TABLE {ref} TO {s.q(target)}")
            else:
                s.run(f"ALTER TABLE {ref} RENAME TO {s.q(target.split('.')[-1])}")
        else:
            raise DBError("Unknown table operation")
        return True

    # export & import (streamed)
    def export(self, conn_id, database, tables, fmt, path, progress):
        s = self.session(conn_id, database)
        if not tables:
            tables = [t["name"] for t in self.tables(conn_id, database) if not t["view"]]
        if fmt in ("csv", "json") and len(tables) != 1:
            raise DBError("CSV and JSON export one table at a time")
        written = 0
        with open(path, "w", encoding="utf-8", newline="") as out, s.lock:
            if fmt == "sql":
                out.write(f"-- Laravel Dev export of {database} ({DRIVER_LABELS[s.driver]})\n-- {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n")
                if s.driver in ("mysql", "mariadb"):
                    out.write("SET NAMES utf8mb4;\nSET FOREIGN_KEY_CHECKS = 0;\n\n")
            for table in tables:
                info = self.structure(conn_id, database, table)
                columns = [c["name"] for c in info["columns"]]
                if fmt == "sql":
                    ddl = info["ddl"]
                    out.write(f"-- Table {table}\nDROP TABLE IF EXISTS {s.table_ref(table)};\n{ddl.rstrip(';')};\n\n")
                    col_list = ", ".join(s.q(c) for c in columns)
                cur = s.cursor(server_side=True)
                try:
                    cur.execute(f"SELECT * FROM {s.table_ref(table)}")
                    if fmt == "csv":
                        import csv
                        writer = csv.writer(out)
                        writer.writerow(columns)
                    elif fmt == "json":
                        out.write("[\n")
                    first, batch = True, []
                    while True:
                        chunk = cur.fetchmany(500)
                        if not chunk:
                            break
                        for row in chunk:
                            written += 1
                            if fmt == "csv":
                                writer.writerow(["" if v is None else (cell(v)[0] if not isinstance(v, str) else v) for v in row])
                            elif fmt == "json":
                                record = {c: (v if isinstance(v, (str, int, float, bool)) or v is None else
                                              base64.b64encode(bytes(v)).decode() if isinstance(v, (bytes, bytearray, memoryview)) else str(v))
                                          for c, v in zip(columns, row)}
                                out.write(("" if first else ",\n") + "  " + json.dumps(record, ensure_ascii=False))
                                first = False
                            else:
                                batch.append("(" + ", ".join(literal(v, s.driver) for v in row) + ")")
                                if len(batch) >= 100:
                                    out.write(f"INSERT INTO {s.table_ref(table)} ({col_list}) VALUES\n" + ",\n".join(batch) + ";\n")
                                    batch = []
                        progress(written)
                    if fmt == "sql" and batch:
                        out.write(f"INSERT INTO {s.table_ref(table)} ({col_list}) VALUES\n" + ",\n".join(batch) + ";\n")
                    if fmt == "json":
                        out.write("\n]\n")
                    if fmt == "sql":
                        out.write("\n")
                finally:
                    cur.close()
            if fmt == "sql" and s.driver in ("mysql", "mariadb"):
                out.write("SET FOREIGN_KEY_CHECKS = 1;\n")
            s.used = time.time()
        return written

    def import_sql(self, conn_id, database, path, progress):
        s = self.session(conn_id, database)
        splitter = SQLSplitter(s.driver)
        done = 0
        line_hint = ""
        with open(path, encoding="utf-8", errors="replace") as handle, s.lock:
            cur = s.raw.cursor()
            try:
                while True:
                    chunk = handle.read(1 << 20)
                    statements = splitter.feed(chunk) if chunk else splitter.finish()
                    for statement in statements:
                        line_hint = re.sub(r"\s+", " ", statement)[:100]
                        cur.execute(statement)
                        done += 1
                        if done % 200 == 0:
                            s.used = time.time()
                            progress(done)
                    if not chunk:
                        break
            except Exception as exc:  # noqa: BLE001
                raise DBError(f"Statement {done + 1} failed: {friendly_error(exc)}\n{line_hint}") from exc
            finally:
                cur.close()
        progress(done)
        return done
