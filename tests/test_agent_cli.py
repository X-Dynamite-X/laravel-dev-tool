"""ui/agent_cli.py: argument parsing, site detection, .env/db/mail/insights commands (no network, no root)."""
import io
import json
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "ui"))

import agent_cli  # noqa: E402


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = agent_cli.main(argv)
    return code, out.getvalue(), err.getvalue()


class TestParsing(unittest.TestCase):
    def test_parse_args(self):
        pos, opts = agent_cli.parse_args(["set", "APP_NAME", "My App", "--site=shop", "--json", "--no-migrate"])
        self.assertEqual(pos, ["set", "APP_NAME", "My App"])
        self.assertEqual(opts, {"site": "shop", "json": True, "no_migrate": True})
        pos, _ = agent_cli.parse_args(["--", "--not-an-option"])
        self.assertEqual(pos, ["--not-an-option"])

    def test_option_without_value_is_a_usage_error(self):
        with self.assertRaises(agent_cli.UsageError):
            agent_cli.opt_str({"to": True}, "to")

    def test_unknown_command_exit_2(self):
        code, _, err = run(["nope:nope"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown command", err)

    def test_parse_since(self):
        now = time.time()
        self.assertAlmostEqual(agent_cli._parse_since("5 minutes ago"), now - 300, delta=2)
        self.assertAlmostEqual(agent_cli._parse_since("2h"), now - 7200, delta=2)
        with self.assertRaises(agent_cli.UsageError):
            agent_cli._parse_since("yesterday-ish")


class SiteFixture(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.shop = self.tmp / "shop"
        (self.shop / "app" / "Models").mkdir(parents=True)
        (self.shop / ".env").write_text("# app\nAPP_NAME=Shop\nAPP_URL=http://shop.test\n\n# db\nDB_CONNECTION=sqlite\n"
                                        "DB_DATABASE=database/database.sqlite\n")
        self.nested = self.tmp / "shop" / "packages" / "inner"
        self.nested.mkdir(parents=True)
        self.sites = [
            {"name": "shop", "domain": "shop.test", "path": str(self.shop), "url": "http://shop.test", "php": "8.4", "type": "laravel"},
            {"name": "inner", "domain": "inner.test", "path": str(self.nested), "url": "http://inner.test", "php": "8.3", "type": "laravel"},
        ]
        patcher = mock.patch.object(agent_cli, "_sites", return_value=self.sites)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestSiteDetection(SiteFixture):
    def test_longest_matching_path_wins(self):
        self.assertEqual(agent_cli.resolve_site({}, cwd=str(self.shop / "app" / "Models"))["name"], "shop")
        self.assertEqual(agent_cli.resolve_site({}, cwd=str(self.nested))["name"], "inner")

    def test_site_option_accepts_name_or_domain(self):
        self.assertEqual(agent_cli.resolve_site({"site": "shop.test"}, cwd="/")["name"], "shop")
        self.assertEqual(agent_cli.resolve_site({"site": "inner"}, cwd="/")["name"], "inner")
        with self.assertRaises(agent_cli.CliError):
            agent_cli.resolve_site({"site": "missing"}, cwd="/")

    def test_outside_any_site(self):
        with self.assertRaises(agent_cli.CliError):
            agent_cli.resolve_site({}, cwd="/")


class TestSiteEnv(SiteFixture):
    def test_get_set_unset_keep_comments(self):
        code, out, _ = run(["site:env", "get", "APP_NAME", "--site=shop"])
        self.assertEqual((code, out.strip()), (0, "Shop"))
        code, _, _ = run(["site:env", "set", "APP_NAME", "My", "Shop", "--site=shop"])
        self.assertEqual(code, 0)
        text = (self.shop / ".env").read_text()
        self.assertIn('APP_NAME="My Shop"', text)
        self.assertTrue(text.startswith("# app\n"), "comments and order are kept")
        run(["site:env", "unset", "APP_URL", "--site=shop"])
        self.assertNotIn("APP_URL", (self.shop / ".env").read_text())
        code, out, _ = run(["site:env", "get", "APP_URL", "--site=shop", "--json"])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["exists"])

    def test_invalid_key(self):
        code, _, _ = run(["site:env", "set", "BAD-KEY", "x", "--site=shop"])
        self.assertEqual(code, 2)

    def test_env_services(self):
        svc = agent_cli.env_services({"DB_CONNECTION": "mysql", "QUEUE_CONNECTION": "redis", "CACHE_STORE": "file",
                                      "MAIL_MAILER": "smtp", "MAIL_PORT": "1025", "BROADCAST_CONNECTION": "reverb"})
        self.assertEqual(svc["database"]["driver"], "mysql")
        self.assertEqual((svc["queue"], svc["cache"], svc["mail"], svc["broadcasting"]), ("redis", "file", "mailpit", "reverb"))


class TestSqliteDatabase(SiteFixture):
    def test_connection_create_and_use(self):
        code, out, _ = run(["db:connection", "--site=shop", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["driver"], "sqlite")
        code, out, _ = run(["db:create", "--site=shop", "--json"])
        self.assertEqual(code, 0, out)
        self.assertTrue((self.shop / "database" / "database.sqlite").is_file())
        code, _, err = run(["db:use", "database/testing.sqlite", "--site=shop"])
        self.assertEqual(code, 1)
        self.assertIn("--create", err)
        code, _, _ = run(["db:use", "database/testing.sqlite", "--create", "--site=shop"])
        self.assertEqual(code, 0)
        self.assertTrue((self.shop / "database" / "testing.sqlite").is_file())
        self.assertIn("DB_DATABASE=database/testing.sqlite", (self.shop / ".env").read_text())

    def test_drop_refuses_sqlite(self):
        code, _, _ = run(["db:drop", "x", "--site=shop"])
        self.assertEqual(code, 1)

    def test_connection_url(self):
        url = agent_cli.connection_url({"driver": "pgsql", "host": "127.0.0.1", "port": "5432", "user": "me",
                                        "password": "p@ss", "database": "shop"})
        self.assertEqual(url, "postgresql://me:p%40ss@127.0.0.1:5432/shop")

        tp = agent_cli.tableplus_url({"driver": "mysql", "host": "127.0.0.1", "port": "3306", "user": "root",
                                      "password": "", "database": "shop"})
        self.assertIn("tableplus://?driver=mysql", tp)
        self.assertIn("database=shop", tp)

        # Never open a real application from the test suite.
        code, out, _ = run(["db:open", "--site=shop", "--json", "--print"])
        self.assertEqual(code, 0)
        self.assertIn("tableplus_url", json.loads(out))
        with mock.patch.object(agent_cli, "tableplus_installed", return_value=False), \
             mock.patch.object(agent_cli.subprocess, "run") as run_mock:
            code, out, _ = run(["db:open", "--site=shop", "--json"])
        self.assertEqual(code, 1)
        self.assertFalse(json.loads(out)["launched"])
        run_mock.assert_not_called()
        self.assertEqual(agent_cli.dbeaver_connection({"driver": "mysql", "host": "127.0.0.1", "port": "3306", "user": "u",
                                                       "password": "", "database": "shop"}),
                         "driver=mysql|host=127.0.0.1|port=3306|database=shop|user=u|name=laravel-dev shop")


class TestMail(unittest.TestCase):
    MAILS = [
        {"ID": "b2", "Created": "2026-11-12T10:05:00Z", "From": {"Name": "Shop", "Address": "hi@shop.test"},
         "To": [{"Name": "", "Address": "taylor@laravel.com"}], "Subject": "Verify Email Address", "Tags": ["shop"]},
        {"ID": "a1", "Created": "2026-11-12T10:00:00Z", "From": {"Name": "", "Address": "x@y.z"},
         "To": [{"Name": "", "Address": "other@example.com"}], "Subject": "Invoice", "Tags": []},
    ]

    def test_filters_are_case_insensitive_partial(self):
        with mock.patch.object(agent_cli, "_mailpit", return_value={"messages": self.MAILS}):
            self.assertEqual([m["id"] for m in agent_cli.fetch_mails({"to": "TAYLOR"})], ["b2"])
            self.assertEqual([m["id"] for m in agent_cli.fetch_mails({"subject": "voice"})], ["a1"])
            self.assertEqual([m["id"] for m in agent_cli.fetch_mails({"mailbox": "shop"})], ["b2"])

    def test_extract_links(self):
        markup = '<a href="https://shop.test/verify?id=1&amp;sig=x">Verify</a> <a href="mailto:a@b.c">m</a> <a href="#top">t</a>'
        links = agent_cli.extract_links(markup, "Or open https://shop.test/verify?id=1&sig=x.")
        self.assertEqual(links[0], "https://shop.test/verify?id=1&sig=x")
        self.assertFalse(any(link.startswith(("mailto:", "#")) for link in links))

    def test_html_to_text(self):
        self.assertEqual(agent_cli.html_to_text("<style>p{}</style><p>Hello&nbsp;<b>you</b></p><p>Bye</p>"), "Hello\xa0you\nBye")

    def test_wait_only_counts_new_mails(self):
        calls = {"n": 0}
        old = [self.MAILS[1]]

        def fake_mailpit(path, **kw):
            if path.startswith("/api/v1/messages"):
                calls["n"] += 1
                return {"messages": old if calls["n"] == 1 else self.MAILS}
            return {"ID": "b2", "Subject": "Verify Email Address", "HTML": '<a href="https://shop.test/v">v</a>'}

        clock = iter(range(100)).__next__
        with mock.patch.object(agent_cli, "_mailpit", side_effect=fake_mailpit):
            mail = agent_cli.wait_for_mail({}, timeout=10, sleep=lambda s: None, clock=clock)
        self.assertEqual(mail["id"], "b2")
        self.assertEqual(mail["links"], ["https://shop.test/v"])

    def test_wait_times_out(self):
        clock = iter(range(100)).__next__
        with mock.patch.object(agent_cli, "_mailpit", return_value={"messages": self.MAILS}):
            self.assertIsNone(agent_cli.wait_for_mail({}, timeout=3, sleep=lambda s: None, clock=clock))

    def test_unreachable_mailpit_is_a_clear_error(self):
        with mock.patch.object(agent_cli, "MAILPIT_API", "http://127.0.0.1:9"):
            code, _, err = run(["mail:list"])
        self.assertEqual(code, 1)
        self.assertIn("Mailpit is not reachable", err)

    def test_rejects_bad_ids(self):
        with self.assertRaises(agent_cli.UsageError):
            agent_cli.mail_detail("../../etc")


class TestInsights(SiteFixture):
    def setUp(self):
        super().setUp()
        self.perf = self.tmp / "perf"
        self.perf.mkdir()
        patcher = mock.patch.object(agent_cli, "PERF_DIR", self.perf)
        patcher.start()
        self.addCleanup(patcher.stop)
        conn = sqlite3.connect(str(self.perf / "shop.sqlite"))
        conn.execute("CREATE TABLE requests (id TEXT PRIMARY KEY, created_at REAL, method TEXT, uri TEXT, route TEXT, action TEXT, "
                     "status INTEGER, duration_ms REAL, memory_mb REAL, query_count INTEGER, query_time_ms REAL, n_plus_one_count INTEGER, data TEXT)")
        n1 = [{"sql": "select * from users where id = ?", "bindings": [i], "time_ms": 1.0, "file": "app/Http/C.php", "line": 12}
              for i in range(6)]
        reqs = [
            ("r1", 100.0, {"id": "r1", "method": "GET", "uri": "/posts", "status": 200, "duration_ms": 50, "queries": n1}),
            ("r2", 200.0, {"id": "r2", "method": "GET", "uri": "/boom", "status": 500, "duration_ms": 1500, "queries": [],
                           "exception": {"message": "Division by zero", "file": "app/X.php", "line": 3}}),
            ("up", 300.0, {"id": "up", "method": "GET", "uri": "/up", "status": 200, "queries": []}),
        ]
        for rid, ts, data in reqs:
            conn.execute("INSERT INTO requests (id, created_at, uri, data) VALUES (?, ?, ?, ?)", (rid, ts, data["uri"], json.dumps(data)))
        conn.commit()
        conn.close()

    def test_list_skips_uptime_pings(self):
        code, out, _ = run(["insights:list", "--site=shop", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual([r["id"] for r in json.loads(out)], ["r2", "r1"])

    def test_query_listing(self):
        _, out, _ = run(["insights:list", "--site=shop", "--type=query", "--json"])
        self.assertEqual(len(json.loads(out)), 6)

    def test_analyze_and_cursor(self):
        _, out, _ = run(["insights:analyze", "--site=shop", "--json"])
        data = json.loads(out)
        types = sorted({i["type"] for i in data["issues"]})
        self.assertEqual(types, ["error", "n_plus_one", "slow_request"])
        n1 = next(i for i in data["issues"] if i["type"] == "n_plus_one")
        self.assertEqual((n1["file"], n1["line"], n1["count"]), ("app/Http/C.php", 12, 6))
        _, out, _ = run(["insights:analyze", "--site=shop", "--json", f"--after={data['cursor']}"])
        self.assertEqual(json.loads(out)["requests_analyzed"], 0, "only requests after the cursor are analyzed")

    def test_clear(self):
        run(["insights:clear", "--site=shop"])
        _, out, _ = run(["insights:list", "--site=shop", "--json"])
        self.assertEqual(json.loads(out), [])


class TestAgentInstructions(SiteFixture):
    def test_creates_then_refreshes_without_duplicating(self):
        site = self.sites[0]
        (self.shop / "CLAUDE.md").write_text("# Project rules\nUse Pest.\n")
        res = agent_cli.write_agent_instructions(site)
        self.assertEqual([f["action"] for f in res["files"]], ["created", "added import"])
        claude = (self.shop / "CLAUDE.md").read_text()
        self.assertTrue(claude.startswith("# Project rules\nUse Pest.\n"), "existing instructions are kept")
        self.assertIn("@AGENTS.md", claude)
        agents = (self.shop / "AGENTS.md").read_text()
        self.assertIn("laravel-dev mail:wait", agents)
        self.assertIn("http://shop.test", agents)

        site["url"] = "https://shop.test"
        res = agent_cli.write_agent_instructions(site)
        self.assertEqual([f["action"] for f in res["files"]], ["updated"])
        agents = (self.shop / "AGENTS.md").read_text()
        self.assertEqual(agents.count(agent_cli.AGENT_BLOCK_START), 1)
        self.assertIn("https://shop.test", agents)
        self.assertEqual((self.shop / "CLAUDE.md").read_text().count("@AGENTS.md"), 1)
        self.assertEqual(agent_cli.write_agent_instructions(site)["files"][0]["action"], "unchanged")

    def test_keeps_existing_agents_md_content(self):
        (self.shop / "AGENTS.md").write_text("# Team\nRun tests before commits.\n")
        agent_cli.write_agent_instructions(self.sites[0])
        text = (self.shop / "AGENTS.md").read_text()
        self.assertTrue(text.startswith("# Team\nRun tests before commits.\n\n<!-- laravel-dev:start -->"))


class TestMcpTools(SiteFixture):
    def test_new_tools_are_listed_and_work(self):
        import mcp_server
        names = {t["name"] for t in mcp_server.MCP_TOOLS}
        for expected in ("site_info", "site_env_get", "site_env_set", "db_connection", "list_mail", "read_mail",
                         "wait_for_mail", "insights_list", "insights_analyze", "get_status", "list_php_versions"):
            self.assertIn(expected, names)
        with mock.patch.object(mcp_server, "list_sites", return_value=self.sites):
            self.assertEqual(mcp_server.handle_tool_call("site_env_get", {"project": "shop"})["keys"],
                             ["APP_NAME", "APP_URL", "DB_CONNECTION", "DB_DATABASE"])
            mcp_server.handle_tool_call("site_env_set", {"project": "shop", "values": {"APP_NAME": "New", "APP_URL": None}})
            self.assertEqual(mcp_server.handle_tool_call("site_env_get", {"project": "shop", "keys": ["APP_NAME", "APP_URL"]}),
                             {"APP_NAME": "New", "APP_URL": None})
            prompt = mcp_server.get_prompt("debug_site", {"project": "shop"})
            self.assertIn("insights_analyze", prompt["messages"][0]["content"]["text"])
            with self.assertRaises(ValueError):
                mcp_server.read_resource("file:///etc/passwd")

    def test_initialize_advertises_resources_and_prompts(self):
        import mcp_server
        caps = mcp_server.process_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})["result"]["capabilities"]
        self.assertIn("resources", caps)
        self.assertIn("prompts", caps)


if __name__ == "__main__":
    unittest.main()
