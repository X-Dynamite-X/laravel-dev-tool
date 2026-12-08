import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

import cloudflare  # noqa: E402
from cloudflare import CloudflareClient, analyze_cf_error  # noqa: E402
from vault import HAS_CRYPTOGRAPHY, VaultManager  # noqa: E402
import backend as backend_mod  # noqa: E402
try:
    import shell_gtk  # noqa: E402
except (ImportError, ValueError):
    shell_gtk = None


class _FakeHTTPResponse:
    def __init__(self, body: str | bytes, status: int = 200, headers: dict | None = None):
        if isinstance(body, str):
            self._data = body.encode("utf-8")
        else:
            self._data = body
        self.status = status
        self.headers = headers or {}
        self.closed = False

    def read(self):
        return self._data

    def close(self):
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
        return False


class _TrackCloseHTTPError(urllib.error.HTTPError):
    def __init__(self, url: str, code: int, msg: str, hdrs: dict, payload: bytes):
        super().__init__(url, code, msg, hdrs, io.BytesIO(payload))
        self.was_closed = False

    def close(self):
        self.was_closed = True
        super().close()


class _DummyShell:
    def __init__(self):
        self.cf_opened = []
        self.cf_closed = 0
        self.cf_navs = []
        self.cf_active = False

    def post(self, fn, *args):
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

    def has_tray(self):
        return False

    def open_cf_browser(self, url="https://dash.cloudflare.com"):
        self.cf_active = True
        self.cf_opened.append(url)

    def close_cf_browser(self):
        self.cf_active = False
        self.cf_closed += 1

    def nav_cf_browser(self, action="reload", url=""):
        self.cf_navs.append((action, url))

    def get_cf_browser_status(self):
        return {
            "ok": True,
            "supported": True,
            "embedded": True,
            "active": self.cf_active,
            "url": self.cf_opened[-1] if self.cf_opened else "",
        }


class TestCloudflareErrorAnalyzer(unittest.TestCase):
    def test_contextual_hints_cover_all_services(self):
        cases = [
            (10000, 403, "/zones", "Authentication error", "Zone > Zone > Read"),
            (9109, 403, "/user/tokens/verify", "Unauthorized", "API Tokens"),
            (0, 403, "/accounts/acc1/workers/scripts", "Forbidden", "Workers"),
            (0, 403, "/accounts/acc1/storage/kv/namespaces", "Forbidden", "KV"),
            (0, 403, "/accounts/acc1/pages/projects", "Forbidden", "Pages"),
            (0, 403, "/accounts/acc1/d1/database", "Forbidden", "D1"),
            (0, 403, "/accounts/acc1/challenges/widgets", "Forbidden", "Turnstile"),
            (0, 403, "/zones/z1/email/routing/rules", "Forbidden", "Email Routing"),
            (0, 403, "/zones/z1/rulesets/phases/http_request_firewall_custom/entrypoint", "Forbidden", "Firewall"),
            (0, 403, "/zones/z1/pagerules", "Forbidden", "Page Rules"),
            (0, 403, "/zones/z1/bot_management", "Forbidden", "Firewall"),
            (0, 403, "/zones/z1/ssl/certificate_packs", "Forbidden", "SSL"),
            (0, 403, "/graphql", "Forbidden", "Analytics"),
            (0, 403, "/accounts/acc1/r2/buckets", "Forbidden", "R2"),
            (0, 403, "/accounts/acc1/cfd_tunnel", "Forbidden", "Tunnel"),
        ]
        for code, status, endpoint, msg, keyword in cases:
            with self.subTest(endpoint=endpoint, code=code):
                hint = analyze_cf_error(msg, error_code=code, status_code=status, endpoint=endpoint)
                combined = f"{hint.get('title', '')} {hint.get('hint', '')} {hint.get('action', '')}".lower()
                self.assertIn(keyword.lower(), combined)


class TestCloudflareVaultAndAccounts(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @unittest.skipUnless(HAS_CRYPTOGRAPHY, "cryptography package not installed")
    def test_vault_encryption_locking_rekey_and_multi_account(self):
        vault = VaultManager(self.dir)
        vault.set_master_key("first-pass-123")
        cf = CloudflareClient(self.dir, vault=vault)

        saved = cf.save_credentials(
            "cf-secret-token-alpha-123456",
            account_id="acc_alpha",
            account_name="Alpha Studio",
            email="alpha@example.com",
        )
        self.assertTrue(saved)
        cfg_file = self.dir / "cloudflare.json"
        self.assertEqual(oct(os.stat(cfg_file).st_mode & 0o777), "0o600")
        raw = json.loads(cfg_file.read_text(encoding="utf-8"))
        self.assertTrue(raw["accounts"][0]["token"].startswith("enc:"))
        self.assertNotIn("cf-secret-token-alpha-123456", cfg_file.read_text(encoding="utf-8"))

        # Add a second account and switch between them
        cf.save_credentials(
            "cf-secret-token-beta-999999",
            account_id="acc_beta",
            account_name="Beta Cloud",
            email="beta@example.com",
            make_active=True,
        )
        status = cf.get_status()
        self.assertTrue(status["configured"])
        self.assertFalse(status["vault_locked"])
        self.assertEqual(status["account_id"], "acc_beta")
        self.assertEqual(len(status["accounts"]), 2)
        self.assertIn("...", status["token_masked"])

        switched = cf.switch_account("acc_alpha")
        self.assertTrue(switched["ok"])
        self.assertEqual(cf.get_active_account_id(), "acc_alpha")

        # Lock Vault -> API requests short-circuit with vault_locked=True
        vault.lock()
        locked_status = cf.get_status()
        self.assertTrue(locked_status["vault_locked"])
        with mock.patch("urllib.request.urlopen") as m_open:
            locked_zones = cf.list_zones()
        m_open.assert_not_called()
        self.assertFalse(locked_zones["ok"])
        self.assertTrue(locked_zones["vault_locked"])

        # Unlock and rotate master key
        vault.unlock("first-pass-123")
        vault.set_master_key("second-pass-456", "first-pass-123", migrator=lambda o, n: cf.rekey_secrets(o, n))
        vault.lock()
        vault.unlock("second-pass-456")
        creds = cf.load_credentials()
        self.assertEqual(creds["token"], "cf-secret-token-alpha-123456")

        # Remove an account
        rem = cf.remove_account("acc_beta")
        self.assertTrue(rem["ok"])
        self.assertEqual(len(cf.list_stored_accounts()), 1)

        # Disable Vault -> stores decrypted plaintext again cleanly
        vault.disable_vault("second-pass-456", migrator=lambda o, n: cf.rekey_secrets(o, n))
        plain_raw = json.loads(cfg_file.read_text(encoding="utf-8"))
        self.assertEqual(plain_raw["accounts"][0]["token"], "cf-secret-token-alpha-123456")

    def test_http_error_is_explicitly_closed_and_analyzed(self):
        cf = CloudflareClient(self.dir)
        cf.save_credentials("cf-token-ok", account_id="acc1")
        payload = json.dumps({
            "success": False,
            "errors": [{"code": 10000, "message": "Authentication error"}],
        }).encode("utf-8")
        raised_errors = []

        def fake_err(*_args, **_kwargs):
            err_obj = _TrackCloseHTTPError(
                "https://api.cloudflare.com/client/v4/zones",
                403,
                "Forbidden",
                {},
                payload,
            )
            raised_errors.append(err_obj)
            raise err_obj

        with mock.patch("urllib.request.urlopen", side_effect=fake_err):
            res = cf.list_zones()

        self.assertFalse(res["ok"])
        self.assertEqual(res["status_code"], 403)
        self.assertEqual(res["error_code"], 10000)
        self.assertEqual(res["cause_key"], "missing_permission")
        self.assertTrue(raised_errors and all(e.was_closed for e in raised_errors))


class TestCloudflarePlatformServices(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.cf = CloudflareClient(self.dir)
        self.cf.save_credentials("cf-token-platform", account_id="acc123")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    @staticmethod
    def _cf_ok(result):
        return _FakeHTTPResponse(json.dumps({"success": True, "result": result, "result_info": {"total_count": 1}}))

    def test_zones_settings_ssl_and_graphql_analytics(self):
        recorded = []

        def fake_urlopen(req, timeout=15, context=None):
            recorded.append((req.get_method(), req.full_url, req.data.decode("utf-8") if req.data else ""))
            u = req.full_url
            m = req.get_method()
            if u.endswith("/zones") and m == "POST":
                return self._cf_ok({"id": "z99", "name": "newapp.test", "status": "pending", "name_servers": ["ns1.cf", "ns2.cf"], "type": "full"})
            if u.endswith("/zones/z99") and m == "GET":
                return self._cf_ok({"id": "z99", "name": "newapp.test", "status": "active", "plan": {"name": "Free"}, "name_servers": ["ns1.cf"]})
            if u.endswith("/zones/z99/activation_check") and m == "PUT":
                return self._cf_ok({"id": "z99"})
            if u.endswith("/zones/z99/settings") and m == "GET":
                return self._cf_ok([{"id": "ssl", "value": "strict"}, {"id": "http3", "value": "on"}])
            if u.endswith("/zones/z99/settings/http3") and m == "PATCH":
                return self._cf_ok({"id": "http3", "value": "off"})
            if u.endswith("/zones/z99/ssl/universal/settings") and m in ("GET", "PATCH"):
                return self._cf_ok({"enabled": True, "certificate_authority": "lets_encrypt"})
            if "/ssl/certificate_packs" in u:
                return self._cf_ok([{"id": "cp1", "type": "universal", "status": "active", "hosts": ["*.newapp.test"]}])
            if u.endswith("/graphql"):
                return _FakeHTTPResponse(json.dumps({
                    "data": {
                        "viewer": {
                            "zones": [{
                                "httpRequests1dGroups": [
                                    {"dimensions": {"date": "2026-11-12"}, "sum": {"requests": 800, "cachedRequests": 600, "bytes": 4000, "cachedBytes": 3000, "threats": 5}, "uniq": {"uniques": 120}},
                                    {"dimensions": {"date": "2026-11-13"}, "sum": {"requests": 200, "cachedRequests": 100, "bytes": 1000, "cachedBytes": 500, "threats": 1}, "uniq": {"uniques": 40}},
                                ]
                            }]
                        }
                    }
                }))
            if u.endswith("/zones/z99") and m == "DELETE":
                return self._cf_ok({"id": "z99"})
            raise AssertionError(f"Unexpected call: {m} {u}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            z_created = self.cf.create_zone("newapp.test")
            self.assertTrue(z_created["ok"])
            self.assertEqual(z_created["zone"]["id"], "z99")

            details = self.cf.get_zone_details("z99")
            self.assertEqual(details["zone"]["plan"], "Free")
            self.assertTrue(self.cf.zone_activation_check("z99")["ok"])

            bundle = self.cf.get_zone_settings_bundle("z99")
            self.assertEqual(bundle["settings"]["ssl"], "strict")
            self.assertEqual(self.cf.update_zone_setting("z99", "http3", "off")["value"], "off")
            bad = self.cf.update_zone_setting("z99", "unsafe_key", "on")
            self.assertFalse(bad["ok"])

            self.assertTrue(self.cf.get_universal_ssl("z99")["universal"]["enabled"])
            self.assertTrue(self.cf.set_universal_ssl("z99", False)["ok"])
            self.assertEqual(self.cf.list_certificate_packs("z99")["packs"][0]["type"], "universal")

            analytics = self.cf.get_zone_analytics("z99", days=7)
            self.assertTrue(analytics["ok"])
            self.assertEqual(analytics["totals"]["requests"], 1000)
            self.assertEqual(analytics["totals"]["cached_requests"], 700)
            self.assertEqual(analytics["totals"]["cache_hit_ratio"], 70.0)
            self.assertEqual(analytics["totals"]["threats"], 6)
            self.assertEqual(len(analytics["series"]), 2)

            self.assertTrue(self.cf.delete_zone("z99")["ok"])

    def test_security_waf_bot_and_page_rules(self):
        waf_store = []

        def fake_urlopen(req, timeout=15, context=None):
            u = req.full_url
            m = req.get_method()
            body = json.loads(req.data.decode("utf-8")) if req.data else {}
            if "/firewall/access_rules/rules" in u:
                if m == "GET":
                    return self._cf_ok([{"id": "ip1", "mode": "block", "configuration": {"target": "ip", "value": "1.2.3.4"}, "notes": "Spam"}])
                return self._cf_ok({"id": "ip1"})
            if "/rulesets/phases/http_request_firewall_custom/entrypoint" in u:
                if m == "GET":
                    if not waf_store:
                        raise _TrackCloseHTTPError(u, 404, "Not Found", {}, b'{"success":false,"errors":[{"code":10000,"message":"not found"}]}')
                    return self._cf_ok({"id": "rs1", "rules": waf_store})
                if m == "PUT":
                    waf_store.clear()
                    for idx, r in enumerate(body.get("rules", []), start=1):
                        item = dict(r)
                        item.setdefault("id", f"wr{idx}")
                        waf_store.append(item)
                    return self._cf_ok({"id": "rs1", "rules": waf_store})
            if u.endswith("/bot_management"):
                return self._cf_ok({"fight_mode": body.get("fight_mode", True)})
            if "/pagerules" in u:
                if m == "GET":
                    return self._cf_ok([{"id": "pr1", "targets": [{"constraint": {"value": "*example.test/api/*"}}], "actions": [{"id": "cache_level", "value": "bypass"}]}])
                return self._cf_ok({"id": "pr1"})
            raise AssertionError(f"Unexpected call: {m} {u}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            self.assertEqual(self.cf.list_ip_access_rules("z1")["rules"][0]["value"], "1.2.3.4")
            self.assertTrue(self.cf.create_ip_access_rule("z1", "block", "ip", "5.6.7.8", "Bad bot")["ok"])
            self.assertTrue(self.cf.delete_ip_access_rule("z1", "ip1")["ok"])

            # Initially 404 -> returns empty list gracefully
            self.assertEqual(self.cf.get_waf_custom_rules("z1")["rules"], [])
            added = self.cf.add_waf_custom_rule("z1", "Block XMLRPC", '(http.request.uri.path contains "xmlrpc.php")', "block")
            self.assertTrue(added["ok"])
            self.assertEqual(len(added["rules"]), 1)
            deleted = self.cf.delete_waf_custom_rule("z1", added["rules"][0]["id"])
            self.assertEqual(deleted["rules"], [])

            self.assertTrue(self.cf.set_bot_management("z1", True)["fight_mode"])
            self.assertTrue(self.cf.get_bot_management("z1")["fight_mode"])

            self.assertEqual(len(self.cf.list_page_rules("z1")["rules"]), 1)
            self.assertTrue(self.cf.create_page_rule("z1", "*example.test/admin*", [{"id": "always_use_https"}])["ok"])
            self.assertTrue(self.cf.delete_page_rule("z1", "pr1")["ok"])

    def test_r2_endpoint_cors_domain_and_tunnel_ingress(self):
        captured_tunnel = {}

        def fake_urlopen(req, timeout=15, context=None):
            u = req.full_url
            m = req.get_method()
            body = json.loads(req.data.decode("utf-8")) if req.data else {}
            if u.endswith("/r2/buckets") and m == "GET":
                return self._cf_ok({"buckets": [{"name": "media", "location": "EEUR", "creation_date": "2026-01-01"}]})
            if u.endswith("/r2/buckets") and m == "POST":
                return self._cf_ok({"name": "uploads"})
            if u.endswith("/r2/buckets/media/domains/managed"):
                return self._cf_ok({"enabled": True, "domain": "pub-123.r2.dev"})
            if u.endswith("/r2/buckets/media/cors") and m == "GET":
                return self._cf_ok({"rules": [{"AllowedOrigins": ["*"]}]})
            if u.endswith("/r2/buckets/media/cors") and m == "PUT":
                return self._cf_ok({"rules": body.get("rules", [])})
            if "/cfd_tunnel/tun1/configurations" in u and m == "GET":
                raise _TrackCloseHTTPError(u, 404, "Not Found", {}, b'{"success":false,"errors":[]}')
            if "/cfd_tunnel/tun1/configurations" in u and m == "PUT":
                captured_tunnel["payload"] = body
                return self._cf_ok({"config": body["config"]})
            raise AssertionError(f"Unexpected call: {m} {u}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            r2_list = self.cf.list_r2_buckets()
            self.assertEqual(r2_list["endpoint"], "https://acc123.r2.cloudflarestorage.com")
            self.assertNotIn("cloudflaredstorage", r2_list["endpoint"])

            r2_created = self.cf.create_r2_bucket("uploads", location_hint="weur")
            self.assertEqual(r2_created["endpoint"], "https://acc123.r2.cloudflarestorage.com")

            self.assertEqual(self.cf.set_r2_managed_domain("media", True)["domain"], "pub-123.r2.dev")
            self.assertEqual(len(self.cf.get_r2_cors("media")["rules"]), 1)
            self.assertTrue(self.cf.set_r2_cors("media", [{"AllowedOrigins": ["https://app.test"]}])["ok"])

            self.assertEqual(self.cf.get_tunnel_config("tun1")["ingress"], [])
            t_put = self.cf.update_tunnel_config("tun1", [{"hostname": "api.app.test", "service": "http://127.0.0.1:8000"}], warp_routing=True)
            self.assertTrue(t_put["ok"])
            self.assertEqual(t_put["ingress"][-1], {"service": "http_status:404"})
            self.assertTrue(captured_tunnel["payload"]["config"]["warp-routing"]["enabled"])

    def test_workers_kv_pages_d1_turnstile_and_email_routing(self):
        def fake_urlopen(req, timeout=15, context=None):
            u = req.full_url
            m = req.get_method()
            raw_data = req.data.decode("utf-8") if req.data else ""
            if u.endswith("/workers/scripts") and m == "GET":
                return self._cf_ok([{"id": "edge-proxy", "usage_model": "standard"}])
            if u.endswith("/workers/subdomain") and m == "GET":
                return self._cf_ok({"subdomain": "dynamite"})
            if u.endswith("/workers/scripts/edge-proxy") and m == "DELETE":
                return self._cf_ok({"id": "edge-proxy"})
            if u.endswith("/zones/z1/workers/routes") and m in ("GET", "POST"):
                return self._cf_ok([{"id": "wr1", "pattern": "*app.test/api/*", "script": "edge-proxy"}])
            if u.endswith("/zones/z1/workers/routes/wr1") and m == "DELETE":
                return self._cf_ok({"id": "wr1"})
            if "/storage/kv/namespaces" in u and "/keys" not in u and "/values" not in u:
                if m == "GET":
                    return self._cf_ok([{"id": "kv1", "title": "LARAVEL_CACHE"}])
                return self._cf_ok({"id": "kv1", "title": "LARAVEL_CACHE"})
            if "/storage/kv/namespaces/kv1/keys" in u:
                return self._cf_ok([{"name": "flag:beta"}])
            if "/storage/kv/namespaces/kv1/values/flag%3Abeta" in u:
                if m == "GET":
                    return _FakeHTTPResponse('{"enabled":true}')
                if m == "PUT":
                    self.assertEqual(raw_data, '{"enabled":false}')
                    return _FakeHTTPResponse('{"success":true}')
                if m == "DELETE":
                    return self._cf_ok({})
            if u.endswith("/pages/projects") and m == "GET":
                return self._cf_ok([{"name": "docs-site", "subdomain": "docs-site.pages.dev", "latest_deployment": {"latest_stage": {"status": "success"}}}])
            if u.endswith("/pages/projects/docs-site/deployments") and m == "GET":
                return self._cf_ok([{"id": "dep1", "short_id": "d1", "latest_stage": {"status": "success"}}])
            if u.endswith("/pages/projects/docs-site/deployments") and m == "POST":
                return self._cf_ok({"id": "dep2"})
            if "/deployments/dep1/retry" in u or "/deployments/dep1/rollback" in u:
                return self._cf_ok({"id": "dep1"})
            if "/d1/database" in u:
                if u.endswith("/query") and m == "POST":
                    return self._cf_ok([{"results": [{"count": 42}], "meta": {"duration": 0.4}}])
                if m == "GET":
                    return self._cf_ok([{"uuid": "db1", "name": "app_edge", "version": "production"}])
                return self._cf_ok({"uuid": "db1", "name": "app_edge"})
            if "/challenges/widgets" in u:
                if m == "GET":
                    return self._cf_ok([{"sitekey": "0x4AAA", "name": "Login Form", "mode": "managed", "domains": ["app.test"]}])
                if m == "POST":
                    return self._cf_ok({"sitekey": "0x4BBB", "secret": "0xSEC", "name": "Login Form"})
                return self._cf_ok({"sitekey": "0x4AAA"})
            if u.endswith("/zones/z1/email/routing") and m == "GET":
                return self._cf_ok({"enabled": True, "name": "app.test"})
            if "/zones/z1/email/routing/rules" in u:
                if m == "GET":
                    return self._cf_ok([{"id": "em1", "name": "Support", "enabled": True}])
                return self._cf_ok({"id": "em1", "enabled": False})
            raise AssertionError(f"Unexpected call: {m} {u}")

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            workers = self.cf.list_workers_scripts()
            self.assertEqual(workers["scripts"][0]["url"], "https://edge-proxy.dynamite.workers.dev")
            self.assertTrue(self.cf.delete_worker_script("edge-proxy")["ok"])
            self.assertEqual(len(self.cf.list_worker_routes("z1")["routes"]), 1)
            self.assertTrue(self.cf.create_worker_route("z1", "*app.test/*", "edge-proxy")["ok"])
            self.assertTrue(self.cf.delete_worker_route("z1", "wr1")["ok"])

            self.assertEqual(self.cf.list_kv_namespaces()["namespaces"][0]["id"], "kv1")
            self.assertTrue(self.cf.create_kv_namespace("LARAVEL_CACHE")["ok"])
            self.assertEqual(self.cf.list_kv_keys("kv1")["keys"][0]["name"], "flag:beta")
            self.assertEqual(self.cf.get_kv_value("kv1", "flag:beta")["value"], '{"enabled":true}')
            self.assertTrue(self.cf.put_kv_value("kv1", "flag:beta", '{"enabled":false}')["ok"])
            self.assertTrue(self.cf.delete_kv_value("kv1", "flag:beta")["ok"])
            self.assertTrue(self.cf.delete_kv_namespace("kv1")["ok"])

            self.assertEqual(self.cf.list_pages_projects()["projects"][0]["name"], "docs-site")
            self.assertEqual(self.cf.list_pages_deployments("docs-site")["deployments"][0]["id"], "dep1")
            self.assertTrue(self.cf.create_pages_deployment("docs-site")["ok"])
            self.assertTrue(self.cf.retry_pages_deployment("docs-site", "dep1")["ok"])
            self.assertTrue(self.cf.rollback_pages_deployment("docs-site", "dep1")["ok"])

            self.assertEqual(self.cf.list_d1_databases()["databases"][0]["uuid"], "db1")
            self.assertTrue(self.cf.create_d1_database("app_edge", primary_location_hint="weur")["ok"])
            q_res = self.cf.query_d1_database("db1", "SELECT COUNT(*) AS count FROM users;")
            self.assertEqual(q_res["results"][0]["count"], 42)
            self.assertTrue(self.cf.delete_d1_database("db1")["ok"])

            self.assertEqual(self.cf.list_turnstile_widgets()["widgets"][0]["sitekey"], "0x4AAA")
            self.assertEqual(self.cf.create_turnstile_widget("Login Form", ["app.test"])["result"]["secret"], "0xSEC")
            self.assertTrue(self.cf.delete_turnstile_widget("0x4AAA")["ok"])

            self.assertTrue(self.cf.get_email_routing_status("z1")["routing"]["enabled"])
            self.assertEqual(self.cf.list_email_routing_rules("z1")["rules"][0]["id"], "em1")
            self.assertTrue(self.cf.create_email_routing_rule("z1", "Support", "help@app.test", "me@gmail.com")["ok"])
            self.assertTrue(self.cf.toggle_email_routing_rule("z1", "em1", False, "Support", "help@app.test", "me@gmail.com")["ok"])
            self.assertTrue(self.cf.delete_email_routing_rule("z1", "em1")["ok"])


class TestCloudflareBackendAndShell(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.site_dir = self.dir / "my-laravel-app"
        self.site_dir.mkdir(parents=True)
        (self.site_dir / ".env").write_text("APP_NAME=Laravel\nFILESYSTEM_DISK=local\n", encoding="utf-8")

        self.shell = _DummyShell()
        with mock.patch.object(backend_mod, "CONFIG_DIR", self.dir):
            self.backend = backend_mod.Backend(self.shell)
        self.backend.cf = CloudflareClient(self.dir, vault=self.backend.vault)
        self.backend.cf.save_credentials("cf-token-be", account_id="acc777")

    def tearDown(self):
        self.backend._watcher_stop.set()
        self.backend.workers.shutdown(wait=False)
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_backend_validation_env_apply_and_browser_routing(self):
        # Missing required fields fail cleanly without HTTP
        self.assertFalse(self.backend.api_cf_zone_details({})["ok"])
        self.assertFalse(self.backend.api_cf_zone_setting_set({"zone_id": "z1"})["ok"])
        self.assertFalse(self.backend.api_cf_waf_rule_add({"zone_id": "z1", "expression": ""})["ok"])
        self.assertFalse(self.backend.api_cf_d1_query({"database_id": "db1", "sql": ""})["ok"])
        self.assertFalse(self.backend.api_cf_email_rule_create({"zone_id": "z1"})["ok"])
        self.assertFalse(self.backend.api_cf_tunnel_config_set({"tunnel_id": "t1", "ingress": "bad"})["ok"])

        # Apply R2 and Turnstile credentials cleanly to site .env via shared helper
        fake_site = {"name": "my-laravel-app", "path": str(self.site_dir)}
        with mock.patch.object(backend_mod.sites, "find_site", return_value=fake_site):
            r2_res = self.backend.api_cf_r2_apply_site({
                "site": "my-laravel-app",
                "bucket": "assets-bucket",
                "access_key": "R2KEY",
                "secret_key": "R2SEC",
            })
            ts_res = self.backend.api_cf_turnstile_apply_site({
                "site": "my-laravel-app",
                "sitekey": "0x4SITE",
                "secret": "0x4SECRET",
            })

        self.assertTrue(r2_res["ok"])
        self.assertTrue(ts_res["ok"])
        env_text = (self.site_dir / ".env").read_text(encoding="utf-8")
        self.assertIn("APP_NAME=Laravel", env_text)
        self.assertIn("FILESYSTEM_DISK=r2", env_text)
        self.assertIn("R2_BUCKET=assets-bucket", env_text)
        self.assertIn("R2_ENDPOINT=https://acc777.r2.cloudflarestorage.com", env_text)
        self.assertIn("TURNSTILE_SITE_KEY=0x4SITE", env_text)
        self.assertIn("TURNSTILE_SECRET_KEY=0x4SECRET", env_text)

        # Embedded browser APIs sanitize unsafe schemes and drive shell
        opened = self.backend.api_cf_browser_open({"url": "javascript:alert(1)"})
        self.assertTrue(opened["ok"])
        self.assertEqual(opened["url"], "https://dash.cloudflare.com")
        self.assertEqual(self.shell.cf_opened[-1], "https://dash.cloudflare.com")
        self.assertTrue(self.backend.api_cf_browser_status({})["active"])
        self.backend.api_cf_browser_nav({"action": "goto", "url": "https://dash.cloudflare.com/?to=/:account/workers-and-pages"})
        self.assertEqual(self.shell.cf_navs[-1][0], "goto")
        self.backend.api_cf_browser_close({})
        self.assertFalse(self.backend.api_cf_browser_status({})["active"])

    def test_shell_gtk_host_matching_and_webview_cloudflare_window(self):
        if shell_gtk is not None:
            self.assertTrue(shell_gtk._is_cloudflare_web_host("dash.cloudflare.com"))
            self.assertTrue(shell_gtk._is_cloudflare_web_host("developers.cloudflare.com"))
            self.assertTrue(shell_gtk._is_cloudflare_web_host("cloudflare.com"))
            self.assertFalse(shell_gtk._is_cloudflare_web_host("cloudflare.com.attacker.test"))
            self.assertFalse(shell_gtk._is_cloudflare_web_host(""))

        # Verify WebviewShell Cloudflare browser lifecycle with lightweight mock webview module
        fake_webview = types.ModuleType("webview")
        created_windows = []

        class _FakeWindow:
            def __init__(self, title, url):
                self.title = title
                self.url = url
                self.closed = False
                self.events = types.SimpleNamespace(closed=self)
                self._handlers = []

            def __iadd__(self, fn):
                self._handlers.append(fn)
                return self

            def load_url(self, u):
                self.url = u

            def evaluate_js(self, _js):
                return None

            def destroy(self):
                self.closed = True
                for fn in list(self._handlers):
                    fn()

        def _create_window(title, url="", **_kwargs):
            w = _FakeWindow(title, url)
            created_windows.append(w)
            return w

        fake_webview.create_window = _create_window
        with mock.patch.dict(sys.modules, {"webview": fake_webview}):
            if "shell_webview" in sys.modules:
                del sys.modules["shell_webview"]
            import shell_webview  # noqa: E402

            ws = shell_webview.WebviewShell(Path("/tmp/nonexistent"))
            ws.open_cf_browser("https://dash.cloudflare.com")
            self.assertEqual(len(created_windows), 1)
            self.assertTrue(ws.get_cf_browser_status()["active"])
            ws.nav_cf_browser(action="goto", url="https://dash.cloudflare.com/?to=/:account/r2/overview")
            self.assertIn("/r2/overview", ws.get_cf_browser_status()["url"])
            ws.close_cf_browser()
            self.assertFalse(ws.get_cf_browser_status()["active"])


if __name__ == "__main__":
    unittest.main()
