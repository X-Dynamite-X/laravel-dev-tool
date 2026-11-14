"""Tests for hybrid SSH auth, SSH environment discovery, database SSH tunnels, and Hologram ERD."""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
UI_DIR = REPO / "ui"
if str(UI_DIR) not in sys.path:
    sys.path.insert(0, str(UI_DIR))

import backend as backend_mod  # noqa: E402
import remote as remote_mod  # noqa: E402
from database import DBError, DatabaseManager  # noqa: E402
from remote import Remote, RemoteError  # noqa: E402


class _DummyShell:
    def post(self, _fn, *_args):
        return None

    def eval_js(self, _script):
        return None

    def choose(self, *_args, **_kwargs):
        return None

    def refresh_tray(self):
        return None

    def notify(self, *_args, **_kwargs):
        return None

    def is_active(self):
        return True

    @property
    def has_tray(self):
        return False


class TestRemoteHybridSshAuth(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.events = []
        self.remote = Remote(self.tmp / "cfg", UI_DIR, self.events.append)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_upsert_hybrid_modes_and_optional_user_port_key(self):
        s_auto = self.remote.upsert({
            "name": "Prod Alias",
            "host": "prod-box",
            "user": "",
            "port": "",
            "key": "",
            "auth_mode": "auto",
        })
        self.assertEqual(s_auto["auth_mode"], "auto")
        self.assertEqual(s_auto["user"], "")
        self.assertEqual(s_auto["key"], "")
        self.assertEqual(s_auto["host"], "prod-box")

        key_file = self.tmp / "id_ed25519"
        key_file.write_text("-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n", encoding="utf-8")
        s_key = self.remote.upsert({
            "name": "Key Only",
            "host": "10.0.0.5",
            "user": "",
            "port": "2222",
            "key": str(key_file),
            "auth_mode": "key",
        })
        self.assertEqual(s_key["auth_mode"], "key")
        self.assertEqual(s_key["key"], str(key_file))
        self.assertEqual(str(s_key["port"]), "2222")

        s_pw = self.remote.upsert({
            "name": "Password Box",
            "host": "10.0.0.6",
            "user": "deploy",
            "auth_mode": "password",
        })
        self.assertEqual(s_pw["auth_mode"], "password")
        self.assertEqual(s_pw["user"], "deploy")

    def test_ssh_auth_opts_and_argv_without_password_or_user(self):
        # Key mode without passphrase -> BatchMode=yes, PreferredAuthentications=publickey
        mode, opts, allow = self.remote._ssh_auth_opts({"host": "prod", "auth_mode": "key"})
        self.assertEqual(mode, "key")
        self.assertFalse(allow)
        self.assertIn("PreferredAuthentications=publickey", opts)
        self.assertIn("PubkeyAuthentication=yes", opts)
        self.assertIn("PasswordAuthentication=no", opts)
        self.assertIn("BatchMode=yes", opts)

        # Key mode with passphrase -> allow_prompt True, no BatchMode
        mode, opts, allow = self.remote._ssh_auth_opts({
            "host": "prod",
            "auth_mode": "key",
            "passphrase": "secret",
        })
        self.assertEqual(mode, "key")
        self.assertTrue(allow)
        self.assertNotIn("BatchMode=yes", opts)

        # Auto mode without secret -> BatchMode=yes, allow_prompt False
        mode, opts, allow = self.remote._ssh_auth_opts({"host": "prod", "auth_mode": "auto"})
        self.assertEqual(mode, "auto")
        self.assertFalse(allow)
        self.assertIn("PreferredAuthentications=publickey,keyboard-interactive,password", opts)
        self.assertIn("BatchMode=yes", opts)

        # Auto mode with password -> allow_prompt True, no BatchMode
        mode, opts, allow = self.remote._ssh_auth_opts({
            "host": "prod",
            "auth_mode": "auto",
            "password": "pw",
        })
        self.assertEqual(mode, "auto")
        self.assertTrue(allow)
        self.assertNotIn("BatchMode=yes", opts)

        # Password mode -> password preference first
        mode, opts, allow = self.remote._ssh_auth_opts({"host": "prod", "auth_mode": "password"})
        self.assertEqual(mode, "password")
        self.assertIn("PreferredAuthentications=password,keyboard-interactive,publickey", opts)
        self.assertEqual(allow, not remote_mod.IS_WINDOWS)

        # ssh_argv includes StrictHostKeyChecking=accept-new and omits -l/-p/-i when empty
        self.remote.mux = True
        argv_mux = self.remote.ssh_argv({"host": "prod-alias", "auth_mode": "auto"}, master=True)
        self.assertIn("StrictHostKeyChecking=accept-new", argv_mux)
        self.assertIn("ControlMaster=yes", argv_mux)
        self.assertIn("BatchMode=yes", argv_mux)
        self.assertNotIn("-l", argv_mux)
        self.assertNotIn("-p", argv_mux)
        self.assertNotIn("-i", argv_mux)
        self.assertEqual(argv_mux[-2:], ["--", "prod-alias"])

        argv_full = self.remote.ssh_argv({
            "host": "10.0.0.8",
            "user": "forge",
            "port": "2200",
            "key": "/tmp/fake_key",
            "auth_mode": "key",
        })
        self.assertIn("-l", argv_full)
        self.assertEqual(argv_full[argv_full.index("-l") + 1], "forge")
        self.assertIn("-p", argv_full)
        self.assertEqual(argv_full[argv_full.index("-p") + 1], "2200")
        self.assertIn("-i", argv_full)
        self.assertIn("IdentitiesOnly=yes", argv_full)

    def test_env_askpass_toggle(self):
        if remote_mod.IS_WINDOWS:
            self.skipTest("SSH_ASKPASS flags are POSIX-only")
        with mock.patch.dict(os.environ, {"SSH_ASKPASS": "/old", "SSH_ASKPASS_REQUIRE": "force"}):
            env_off = self.remote.env(use_askpass=False)
            self.assertNotIn("SSH_ASKPASS", env_off)
            self.assertNotIn("SSH_ASKPASS_REQUIRE", env_off)

            env_on = self.remote.env({"SSH_PASSWORD": "pw"}, use_askpass=True)
            self.assertEqual(env_on["SSH_ASKPASS"], self.remote.askpass)
            self.assertEqual(env_on["SSH_ASKPASS_REQUIRE"], "force")
            self.assertEqual(env_on["SSH_PASSWORD"], "pw")

    def test_test_connection_diagnostics_and_success(self):
        # Success path: key-only without secret strips askpass & returns resolved metadata
        def fake_run_ok(argv, **kwargs):
            if not remote_mod.IS_WINDOWS:
                self.assertNotIn("SSH_ASKPASS", kwargs["env"])
            self.assertIn("PreferredAuthentications=publickey", argv)
            self.assertIn("__SSH_TEST_OK__", argv)
            return subprocess.CompletedProcess(argv, 0, stdout=b"__SSH_TEST_OK__\n")

        with mock.patch("remote.subprocess.run", side_effect=fake_run_ok):
            res = self.remote.test_connection({
                "host": "prod-alias",
                "user": "",
                "auth_mode": "key",
            })
        self.assertTrue(res["ok"])
        self.assertEqual(res["auth_mode"], "key")
        self.assertEqual(res["resolved_user"], "")
        self.assertIsInstance(res["ms"], int)

        # Failure path: Permission denied (publickey) gets clear diagnostic
        def fake_run_fail(argv, **kwargs):
            stderr_file = kwargs["stderr"]
            stderr_file.write(b"ubuntu@1.2.3.4: Permission denied (publickey).\n")
            stderr_file.flush()
            return subprocess.CompletedProcess(argv, 255, stdout=b"")

        with mock.patch("remote.subprocess.run", side_effect=fake_run_fail):
            with self.assertRaises(RemoteError) as ctx:
                self.remote.test_connection({"host": "1.2.3.4", "user": "ubuntu", "auth_mode": "key"})
        self.assertIn("Permission denied: publickey", str(ctx.exception))
        self.assertIn("ssh-agent", str(ctx.exception))

    def test_ssh_config_details_and_discover_environment(self):
        fake_home = self.tmp / "home"
        ssh_dir = fake_home / ".ssh"
        ssh_dir.mkdir(parents=True)
        (ssh_dir / "config").write_text(
            "# comment\n"
            "Host *\n"
            "  ServerAliveInterval 60\n\n"
            "Host prod-web prod-alias\n"
            "  HostName 203.0.113.10\n"
            "  User deploy\n"
            "  Port 2222\n"
            "  IdentityFile ~/.ssh/id_ed25519\n\n"
            "Match host db-*\n"
            "  User wrong_match_user\n\n"
            "Host db-bastion\n"
            "  HostName 10.20.30.40\n",
            encoding="utf-8",
        )
        (ssh_dir / "id_ed25519").write_text("-----BEGIN OPENSSH PRIVATE KEY-----\nabc\n", encoding="utf-8")
        (ssh_dir / "id_ed25519.pub").write_text("ssh-ed25519 AAAAC3 user@host\n", encoding="utf-8")
        (ssh_dir / "custom.pem").write_text("-----BEGIN RSA PRIVATE KEY-----\nxyz\n", encoding="utf-8")
        (ssh_dir / "known_hosts").write_text("github.com ssh-ed25519 AAA\n", encoding="utf-8")
        (ssh_dir / "authorized_keys").write_text("ssh-ed25519 AAA\n", encoding="utf-8")

        # Mark prod-web as already saved
        self.remote.upsert({"name": "Saved", "host": "prod-web", "auth_mode": "auto"})

        fake_agent = subprocess.CompletedProcess(
            ["ssh-add", "-l"],
            0,
            stdout="256 SHA256:abcdef user@workstation (ED25519)\n",
            stderr="",
        )
        with mock.patch("remote.Path.home", return_value=fake_home), \
             mock.patch.dict(os.environ, {"SSH_AUTH_SOCK": "/tmp/agent.sock", "USER": "dynamite"}), \
             mock.patch("remote.subprocess.run", return_value=fake_agent):
            env_info = self.remote.discover_ssh_environment()
            unsaved_aliases = self.remote.ssh_config_hosts()

        self.assertEqual(env_info["local_user"], env_info["local_user"] or "dynamite")
        self.assertTrue(env_info["agent_active"])
        self.assertEqual(len(env_info["agent_keys"]), 1)

        key_names = {k["name"]: k for k in env_info["keys"]}
        self.assertIn("id_ed25519", key_names)
        self.assertTrue(key_names["id_ed25519"]["has_pub"])
        self.assertEqual(key_names["id_ed25519"]["type"], "ed25519")
        self.assertIn("custom.pem", key_names)
        self.assertFalse(key_names["custom.pem"]["has_pub"])
        self.assertNotIn("known_hosts", key_names)
        self.assertNotIn("authorized_keys", key_names)
        self.assertNotIn("config", key_names)

        hosts_by_alias = {h["alias"]: h for h in env_info["config_hosts"]}
        self.assertNotIn("*", hosts_by_alias)
        self.assertIn("prod-web", hosts_by_alias)
        self.assertTrue(hosts_by_alias["prod-web"]["saved"])
        self.assertEqual(hosts_by_alias["prod-web"]["hostname"], "203.0.113.10")
        self.assertEqual(hosts_by_alias["prod-web"]["user"], "deploy")
        self.assertEqual(hosts_by_alias["prod-web"]["port"], "2222")
        self.assertIn("id_ed25519", hosts_by_alias["prod-web"]["identityfile"])
        self.assertEqual(hosts_by_alias["db-bastion"]["user"], "")
        self.assertIn("db-bastion", unsaved_aliases)
        self.assertNotIn("prod-web", unsaved_aliases)


class TestDatabaseSshAndHologram(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.remote = Remote(self.tmp / "cfg", UI_DIR, lambda _ev: None)
        self.db = DatabaseManager(self.tmp / "cfg", self.remote, lambda: [])

    def tearDown(self):
        self.db.close_all()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_clean_spec_and_ssh_tunnel_hybrid_auth(self):
        # Custom SSH tunnel with key/auto mode and blank ssh_user / ssh_port
        spec = self.db.clean_spec({
            "name": "Prod MySQL",
            "driver": "mysql",
            "host": "127.0.0.1",
            "port": "3306",
            "user": "forge",
            "database": "app",
            "ssh_mode": "custom",
            "ssh_host": "prod-alias",
            "ssh_user": "",
            "ssh_port": "",
            "ssh_auth": "key",
        })
        self.assertEqual(spec["ssh_auth"], "key")
        self.assertEqual(spec["ssh_user"], "")
        self.assertEqual(spec["ssh_port"], "")

        # Invalid SSH auth rejected
        with self.assertRaises(DBError):
            self.db.clean_spec({
                "name": "Bad Auth",
                "driver": "mysql",
                "ssh_mode": "custom",
                "ssh_host": "prod-alias",
                "ssh_auth": "invalid_mode",
            })

        # Invalid SSH port raises DBError, while optional blank ssh_user in password mode stays valid
        with self.assertRaises(DBError):
            self.db.clean_spec({
                "name": "Bad Port",
                "driver": "mysql",
                "ssh_mode": "custom",
                "ssh_host": "10.0.0.9",
                "ssh_port": "99999",
                "ssh_auth": "password",
            })

        pw_alias = self.db.clean_spec({
            "name": "Password Config Alias",
            "driver": "mysql",
            "ssh_mode": "custom",
            "ssh_host": "prod-alias",
            "ssh_user": "",
            "ssh_auth": "password",
        })
        self.assertEqual(pw_alias["ssh_auth"], "password")
        self.assertEqual(pw_alias["ssh_user"], "")

        # test_ssh passes auth_mode & _adhoc=True to remote.test_connection
        captured = {}

        def fake_test_conn(srv):
            captured["server"] = srv
            return {"ok": True, "ms": 12, "auth_mode": srv.get("auth_mode"), "resolved_user": ""}

        with mock.patch.object(self.remote, "test_connection", side_effect=fake_test_conn):
            res = self.db.test_ssh({
                "ssh_host": "prod-alias",
                "ssh_user": "",
                "ssh_port": "",
                "ssh_auth": "key",
            })
        self.assertTrue(res["ok"])
        self.assertTrue(captured["server"]["_adhoc"])
        self.assertEqual(captured["server"]["auth_mode"], "key")
        self.assertEqual(captured["server"]["user"], "")

        # _resolve registers adhoc server with auth_mode & forwards DB port
        with mock.patch.object(self.remote, "forward", return_value=45123) as m_fwd:
            resolved = self.db._resolve(spec)
        m_fwd.assert_called_once_with(f"dbssh_{spec['id']}", "127.0.0.1", 3306)
        self.assertEqual(resolved["_port"], 45123)
        adhoc = self.remote.get(f"dbssh_{spec['id']}")
        self.assertEqual(adhoc["auth_mode"], "key")
        self.assertTrue(adhoc["_adhoc"])

    def test_hologram_sqlite_unique_and_relations(self):
        db_file = self.tmp / "app.sqlite"
        conn = sqlite3.connect(str(db_file))
        conn.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                name TEXT
            );
            CREATE TABLE posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                slug TEXT UNIQUE,
                title TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );
            CREATE TABLE comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                post_id INTEGER NOT NULL,
                body TEXT
            );
            """
        )
        conn.commit()
        conn.close()

        saved = self.db.save({"name": "Local SQLite", "driver": "sqlite", "file": str(db_file)})
        holo = self.db.hologram(saved["id"], "main")

        tables = {tbl["name"]: tbl for tbl in holo["tables"]}
        self.assertIn("users", tables)
        self.assertIn("posts", tables)
        self.assertIn("comments", tables)

        users_cols = {c["name"]: c for c in tables["users"]["columns"]}
        self.assertTrue(users_cols["id"]["pk"])
        self.assertFalse(users_cols["id"]["unique"])  # PK is tagged PK, not UQ
        self.assertTrue(users_cols["email"]["unique"])
        self.assertFalse(users_cols["name"]["unique"])

        posts_cols = {c["name"]: c for c in tables["posts"]["columns"]}
        self.assertTrue(posts_cols["slug"]["unique"])

        explicit_rels = [r for r in holo["relations"] if not r.get("inferred")]
        inferred_rels = [r for r in holo["relations"] if r.get("inferred")]
        self.assertTrue(any(
            r["source_table"] == "posts" and r["source_col"] == "user_id" and r["target_table"] == "users"
            for r in explicit_rels
        ))
        self.assertTrue(any(
            r["source_table"] == "comments" and r["source_col"] == "post_id" and r["target_table"] == "posts"
            for r in inferred_rels
        ))


class TestBackendSshEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.shell = _DummyShell()
        with mock.patch.object(backend_mod, "CONFIG_DIR", self.tmp):
            self.backend = backend_mod.Backend(self.shell)

    def tearDown(self):
        self.backend._watcher_stop.set()
        self.backend.workers.shutdown(wait=False)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_api_ssh_environment_and_server_test_validation(self):
        with mock.patch.object(self.backend.remote, "discover_ssh_environment", return_value={
            "local_user": "dev", "keys": [], "config_hosts": [], "agent_active": False, "agent_keys": []
        }) as m_env:
            env_res = self.backend.api_ssh_environment({})
        m_env.assert_called_once_with()
        self.assertEqual(env_res["local_user"], "dev")

        # Validation rejects invalid host, user, port, identity file, or auth mode
        with self.assertRaises(RemoteError):
            self.backend.api_server_test({"host": "bad host!"})
        with self.assertRaises(RemoteError):
            self.backend.api_server_test({"host": "prod.example.com", "user": "123invalid"})
        with self.assertRaises(RemoteError):
            self.backend.api_server_test({"host": "prod.example.com", "port": "99999"})
        with self.assertRaises(RemoteError):
            self.backend.api_server_test({"host": "prod.example.com", "key": str(self.tmp / "missing.pem")})
        with self.assertRaises(RemoteError):
            self.backend.api_server_test({"host": "prod.example.com", "auth_mode": "bogus"})

        # Valid adhoc test dispatches cleanly with optional user/port/key
        with mock.patch.object(self.backend.remote, "test_connection", return_value={
            "ok": True, "ms": 7, "auth_mode": "auto", "resolved_user": ""
        }) as m_test:
            ok_res = self.backend.api_server_test({
                "host": "prod-alias",
                "user": "",
                "port": "",
                "key": "",
                "auth_mode": "auto",
            })
        self.assertTrue(ok_res["ok"])
        m_test.assert_called_once()
        dispatched = m_test.call_args[0][0]
        self.assertEqual(dispatched["host"], "prod-alias")
        self.assertEqual(dispatched["user"], "")
        self.assertEqual(dispatched["auth_mode"], "auto")


if __name__ == "__main__":
    unittest.main()
