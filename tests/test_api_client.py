"""Tests for the Postman-compatible API Client & Documentation Studio (ui/api_client.py)."""
from __future__ import annotations

import http.server
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "ui") not in sys.path:
    sys.path.insert(0, str(ROOT / "ui"))

import api_client  # noqa: E402


class _MockAPIHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return  # silence stderr during tests

    def do_GET(self):
        if self.path.startswith("/api/users/42"):
            body = json.dumps({
                "ok": True,
                "data": {"id": 42, "name": "Tariq", "token": "tok_secret_999"},
                "auth": self.headers.get("Authorization", ""),
                "api_key": self.headers.get("X-API-Key", ""),
                "query_path": self.path,
            }).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Set-Cookie", "ld_session=abc123; Path=/; HttpOnly; SameSite=Lax")
            self.send_header("X-Test-Header", "hello-laravel-dev")
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/sanctum/csrf-cookie":
            self.send_response(204)
            self.send_header("Set-Cookie", "XSRF-TOKEN=csrf_tok_777; Path=/")
            self.end_headers()
            return

        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"message": "Not Found"}')

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b""
        ctype = self.headers.get("Content-Type", "")
        resp = {
            "path": self.path,
            "content_type": ctype,
            "xsrf_header": self.headers.get("X-XSRF-TOKEN", ""),
            "auth": self.headers.get("Authorization", ""),
            "body_text": raw.decode("utf-8", errors="replace"),
        }
        data = json.dumps(resp).encode("utf-8")
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)


class TestApiClientStoreAndRunner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _MockAPIHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_store_collections_environments_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = api_client.ApiClientStore(tmp)
            col = store.save_collection({
                "name": "Shop API",
                "description": "E-commerce endpoints",
                "variables": [{"key": "base_url", "value": self.base_url, "enabled": True}],
                "items": [
                    {
                        "type": "folder",
                        "name": "Users",
                        "items": [
                            {"type": "request", "name": "Get User", "method": "GET", "url": "{{base_url}}/api/users/{id}"}
                        ],
                    }
                ],
            })
            self.assertTrue(col["id"].startswith("col_"))
            listed = store.list_collections()
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["name"], "Shop API")

            env_res = store.upsert_environment({
                "name": "Local",
                "site_name": "shop",
                "variables": [{"key": "base_url", "value": self.base_url, "enabled": True}],
            }, activate=True)
            env_id = env_res["environment"]["id"]
            updated = store.set_env_variables(env_id, {"token": "new_jwt_token"})
            self.assertIsNotNone(updated)
            kv = {v["key"]: v["value"] for v in updated["variables"]}
            self.assertEqual(kv["token"], "new_jwt_token")

            store.append_history({"id": "h1", "method": "GET", "url": self.base_url, "status": 200})
            self.assertEqual(len(store.list_history()), 1)
            store.clear_history()
            self.assertEqual(store.list_history(), [])

            self.assertTrue(store.delete_collection(col["id"]))
            self.assertEqual(store.list_collections(), [])

    def test_execute_get_with_vars_auth_assertions_extractors(self):
        req = {
            "name": "Fetch User",
            "method": "GET",
            "url": "{{base_url}}/api/users/{id}",
            "path_variables": [{"key": "id", "value": "42", "enabled": True}],
            "params": [
                {"key": "include", "value": "roles", "enabled": True},
                {"key": "disabled_param", "value": "no", "enabled": False},
            ],
            "auth": {"type": "bearer", "token": "{{token}}"},
            "headers": [{"key": "X-API-Key", "value": "key-123", "enabled": True}],
            "tests": [
                {"type": "status_equals", "value": "200", "enabled": True},
                {"type": "status_2xx", "enabled": True},
                {"type": "response_time_lt", "value": "5000", "enabled": True},
                {"type": "json_path_equals", "target": "data.name", "value": "Tariq", "enabled": True},
                {"type": "header_exists", "target": "X-Test-Header", "enabled": True},
                {"type": "body_contains", "value": "tok_secret_999", "enabled": True},
            ],
            "extractors": [
                {"source": "json", "path": "data.token", "variable": "captured_token", "enabled": True},
                {"source": "header", "path": "X-Test-Header", "variable": "captured_hdr", "enabled": True},
                {"source": "cookie", "path": "ld_session", "variable": "captured_cookie", "enabled": True},
            ],
        }
        res = api_client.execute_request(req, variables={"base_url": self.base_url, "token": "my_bearer_xyz"})
        self.assertTrue(res["ok"])
        self.assertEqual(res["status"], 200)
        self.assertTrue(res["is_json"])
        self.assertEqual(res["json"]["auth"], "Bearer my_bearer_xyz")
        self.assertEqual(res["json"]["api_key"], "key-123")
        self.assertIn("include=roles", res["json"]["query_path"])
        self.assertNotIn("disabled_param", res["json"]["query_path"])
        self.assertTrue(all(t["passed"] for t in res["test_results"]))
        self.assertEqual(res["extracted_vars"]["captured_token"], "tok_secret_999")
        self.assertEqual(res["extracted_vars"]["captured_hdr"], "hello-laravel-dev")
        self.assertEqual(res["extracted_vars"]["captured_cookie"], "abc123")
        self.assertEqual(len(res["cookies"]), 1)
        self.assertTrue(res["cookies"][0]["http_only"])

    def test_execute_post_multipart_and_sanctum(self):
        with tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False) as f:
            f.write(b"hello-file-content")
            tmp_file = f.name
        try:
            req = {
                "method": "POST",
                "url": f"{self.base_url}/api/upload",
                "auth": {"type": "sanctum", "csrf_url": "/sanctum/csrf-cookie"},
                "body": {
                    "mode": "formdata",
                    "formdata": [
                        {"key": "title", "value": "Report", "type": "text", "enabled": True},
                        {"key": "attachment", "type": "file", "src": tmp_file, "enabled": True},
                    ],
                },
            }
            res = api_client.execute_request(req)
            self.assertTrue(res["ok"])
            self.assertEqual(res["status"], 201)
            self.assertEqual(res["json"]["xsrf_header"], "csrf_tok_777")
            self.assertIn("multipart/form-data", res["json"]["content_type"])
            self.assertIn("hello-file-content", res["json"]["body_text"])
            self.assertIn("Report", res["json"]["body_text"])
        finally:
            Path(tmp_file).unlink(missing_ok=True)

    def test_postman_v21_roundtrip_export_import(self):
        original = api_client.normalize_collection({
            "name": "Billing API",
            "description": "Billing & Invoice endpoints",
            "auth": {"type": "bearer", "token": "{{token}}"},
            "variables": [
                {"key": "base_url", "value": "https://billing.test", "enabled": True, "description": "Base"},
                {"key": "token", "value": "abc", "enabled": True},
            ],
            "items": [
                {
                    "type": "folder",
                    "name": "Invoices",
                    "description": "Invoice operations",
                    "items": [
                        {
                            "type": "request",
                            "name": "Create Invoice",
                            "description": "Creates an invoice",
                            "method": "POST",
                            "url": "{{base_url}}/api/v1/invoices",
                            "params": [{"key": "notify", "value": "1", "enabled": True, "description": "Send email"}],
                            "headers": [{"key": "Accept", "value": "application/json", "enabled": True}],
                            "body": {"mode": "raw", "raw_type": "json", "raw": '{"amount": 150}'},
                            "tests": [{"type": "status_equals", "value": "201", "enabled": True}],
                            "examples": [
                                {
                                    "name": "201 Created",
                                    "status": 201,
                                    "status_text": "Created",
                                    "headers": [{"key": "Content-Type", "value": "application/json"}],
                                    "body": '{"id": 99, "amount": 150}',
                                }
                            ],
                        }
                    ],
                }
            ],
        })

        exported = api_client.export_postman_v21(original)
        self.assertEqual(exported["info"]["schema"], api_client.POSTMAN_V21_SCHEMA)
        self.assertEqual(exported["info"]["name"], "Billing API")
        self.assertEqual(len(exported["item"]), 1)
        self.assertEqual(exported["item"][0]["name"], "Invoices")
        req_v21 = exported["item"][0]["item"][0]
        self.assertEqual(req_v21["request"]["method"], "POST")
        self.assertEqual(len(req_v21["response"]), 1)
        self.assertEqual(req_v21["response"][0]["code"], 201)

        imported = api_client.import_payload(json.dumps(exported))
        self.assertEqual(imported["kind"], "collection")
        col2 = imported["collection"]
        self.assertEqual(col2["name"], "Billing API")
        self.assertEqual(col2["auth"]["type"], "bearer")
        self.assertEqual(len(col2["items"]), 1)
        self.assertEqual(col2["items"][0]["type"], "folder")
        req2 = col2["items"][0]["items"][0]
        self.assertEqual(req2["method"], "POST")
        self.assertEqual(req2["body"]["mode"], "raw")
        self.assertEqual(req2["body"]["raw"], '{"amount": 150}')
        self.assertEqual(len(req2["params"]), 1)
        self.assertEqual(req2["params"][0]["key"], "notify")
        self.assertEqual(len(req2["examples"]), 1)
        self.assertEqual(req2["examples"][0]["status"], 201)

    def test_import_postman_env_openapi_and_curl(self):
        env_json = json.dumps(api_client.export_postman_environment({
            "name": "Staging",
            "variables": [{"key": "base_url", "value": "https://staging.test", "enabled": True, "secret": False}],
        }))
        res_env = api_client.import_payload(env_json)
        self.assertEqual(res_env["kind"], "environment")
        self.assertEqual(res_env["environment"]["name"], "Staging")

        oa_spec = {
            "openapi": "3.0.3",
            "info": {"title": "Pets API", "version": "1.0.0"},
            "servers": [{"url": "https://pets.test"}],
            "paths": {
                "/api/pets/{id}": {
                    "get": {
                        "tags": ["Pets"],
                        "summary": "Show Pet",
                        "parameters": [{"name": "id", "in": "path", "required": True, "example": "7"}],
                        "responses": {
                            "200": {
                                "description": "Pet found",
                                "content": {"application/json": {"example": {"id": 7, "name": "Milo"}}},
                            }
                        },
                    }
                }
            },
        }
        res_oa = api_client.import_payload(json.dumps(oa_spec))
        self.assertEqual(res_oa["kind"], "collection")
        self.assertEqual(res_oa["collection"]["name"], "Pets API")
        self.assertEqual(res_oa["collection"]["items"][0]["name"], "Pets")

        curl_cmd = "curl -X POST 'https://api.test/v1/login?debug=1' -H 'Authorization: Bearer secret123' -d '{\"email\":\"a@b.com\"}'"
        res_curl = api_client.import_payload(curl_cmd)
        self.assertEqual(res_curl["kind"], "request")
        req = res_curl["request"]
        self.assertEqual(req["method"], "POST")
        self.assertEqual(req["auth"]["type"], "bearer")
        self.assertEqual(req["auth"]["token"], "secret123")
        self.assertEqual(req["params"][0]["key"], "debug")
        self.assertEqual(req["body"]["mode"], "raw")

    def test_generate_from_laravel_routes_and_docs_exports(self):
        routes = [
            {"method": "GET|HEAD", "uri": "api/v1/posts", "name": "posts.index", "action": "PostController@index", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/posts", "name": "posts.store", "action": "PostController@store", "middleware": ["api", "auth:sanctum"]},
            {"method": "GET", "uri": "api/v1/posts/{post}", "name": "posts.show", "action": "PostController@show", "middleware": ["api"]},
            {"method": "GET", "uri": "_ignition/health-check", "name": "", "action": "Ignition", "middleware": []},
            {"method": "GET", "uri": "dashboard", "name": "home", "action": "HomeController@index", "middleware": ["web"]},
        ]
        col = api_client.generate_collection_from_routes("blog", "http://blog.test", routes, api_only=True)
        self.assertEqual(col["name"], "blog API")
        self.assertEqual(len(col["items"]), 1)
        v1_folder = col["items"][0]
        self.assertEqual(v1_folder["name"], "v1")
        posts_folder = v1_folder["items"][0]
        self.assertEqual(posts_folder["name"], "posts")
        self.assertEqual(len(posts_folder["items"]), 3)
        store_req = next(r for r in posts_folder["items"] if r["method"] == "POST")
        self.assertEqual(store_req["auth"]["type"], "bearer")
        show_req = next(r for r in posts_folder["items"] if "{post}" in r["url"])
        self.assertEqual(show_req["path_variables"][0]["key"], "post")

        # Export Docs: Markdown, OpenAPI 3.0.3, Standalone HTML
        md = api_client.export_docs_markdown(col)
        self.assertIn("# blog API", md)
        self.assertIn("posts.store", md)
        self.assertIn("```bash", md)

        oa = api_client.export_docs_openapi(col)
        self.assertEqual(oa["openapi"], "3.0.3")
        self.assertIn("/api/v1/posts/{post}", oa["paths"])

        html_doc = api_client.export_docs_html(col)
        self.assertIn("<!doctype html>", html_doc)
        self.assertIn("blog API", html_doc)
        self.assertIn("posts.store", html_doc)

        # Code snippets
        for lang in ("curl", "fetch", "axios", "laravel", "python", "dart"):
            snippet = api_client.generate_code_snippet(store_req, lang=lang, variables={"base_url": "http://blog.test", "token": "t1"})
            self.assertIn("http://blog.test/api/v1/posts", snippet)

    def test_store_init_is_lazy_without_mkdir(self):
        with tempfile.TemporaryDirectory() as tmp:
            nested = Path(tmp) / "not_created_yet" / "api_client"
            store = api_client.ApiClientStore(nested)
            self.assertFalse(nested.exists())
            self.assertEqual(store.list_collections(), [])
            self.assertEqual(store.list_history(), [])
            self.assertEqual(store.get_environments_state()["environments"], [])

    def test_laravel_route_sync_extracts_body_fields_and_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app/Http/Requests").mkdir(parents=True)
            (root / "app/Http/Controllers").mkdir(parents=True)
            (root / "app/Http/Middleware").mkdir(parents=True)

            form_req_file = root / "app/Http/Requests/StoreOrderRequest.php"
            form_req_file.write_text(
                """<?php
namespace App\\Http\\Requests;

use Illuminate\\Foundation\\Http\\FormRequest;
use Illuminate\\Validation\\Rule;

class StoreOrderRequest extends FormRequest
{
    public function rules(): array
    {
        return [
            'customer_email' => 'required|email|max:120',
            'password' => 'required|string|min:8|confirmed',
            'status' => ['required', Rule::in(['pending', 'paid'])],
            'shipping.city' => 'required|string',
            'items' => 'required|array',
            'items.*.product_id' => 'required|integer',
            'items.*.quantity' => ['required', 'integer', 'min:1'],
        ];
    }

    protected function prepareForValidation(): void
    {
        $idem = $this->header('X-Idempotency-Key');
    }
}
""",
                encoding="utf-8",
            )

            mw_file = root / "app/Http/Middleware/TenantHeaderMiddleware.php"
            mw_file.write_text(
                """<?php
namespace App\\Http\\Middleware;

class TenantHeaderMiddleware
{
    public function handle($request, $next)
    {
        $tenant = $request->header('X-Tenant-Id');
        $ver = $_SERVER['HTTP_X_APP_VERSION'] ?? '1.0';
        $tok = $request->bearerToken();
        return $next($request);
    }
}
""",
                encoding="utf-8",
            )

            ctrl_file = root / "app/Http/Controllers/OrderController.php"
            ctrl_file.write_text(
                """<?php
namespace App\\Http\\Controllers;

use App\\Http\\Requests\\StoreOrderRequest;
use Illuminate\\Http\\Request;

class OrderController extends Controller
{
    public function index(Request $request)
    {
        $request->validate([
            'per_page' => 'integer|max:100',
        ]);
        $page = $request->query('page', '1');
        $search = $request->input('search');
        $locale = $request->header('Accept-Language', 'ar');
        return [];
    }

    public function store(StoreOrderRequest $request)
    {
        $notes = $request->input('notes');
        $device = $request->headers->get('X-Device-Id');
        return [];
    }

    public function uploadReceipt(Request $request)
    {
        $request->validate([
            'caption' => 'required|string',
            'receipt' => 'required|file|mimes:pdf,png',
        ]);
        $file = $request->file('receipt');
        return [];
    }
}
""",
                encoding="utf-8",
            )

            routes = [
                {
                    "method": "GET|HEAD",
                    "uri": "api/v1/orders",
                    "name": "orders.index",
                    "action": "App\\Http\\Controllers\\OrderController@index",
                    "middleware": ["api", "App\\Http\\Middleware\\TenantHeaderMiddleware"],
                },
                {
                    "method": "POST",
                    "uri": "api/v1/orders",
                    "name": "orders.store",
                    "action": "App\\Http\\Controllers\\OrderController@store",
                    "middleware": ["api", "App\\Http\\Middleware\\TenantHeaderMiddleware"],
                },
                {
                    "method": "POST",
                    "uri": "api/v1/orders/{order}/receipt",
                    "name": "orders.receipt",
                    "action": "App\\Http\\Controllers\\OrderController@uploadReceipt",
                    "middleware": ["api"],
                },
            ]

            col = api_client.generate_collection_from_routes("shop", "http://shop.test", routes, api_only=True, site_path=root)
            v1_folder = col["items"][0]
            self.assertEqual(v1_folder["name"], "v1")
            orders_folder = v1_folder["items"][0]
            self.assertEqual(orders_folder["name"], "orders")
            by_name = {r["name"]: r for r in orders_folder["items"]}

            # 1. GET orders.index -> query params & headers extracted
            idx_req = by_name["orders.index"]
            idx_params = {p["key"]: p for p in idx_req["params"]}
            self.assertIn("page", idx_params)
            self.assertEqual(idx_params["page"]["value"], "1")
            self.assertIn("per_page", idx_params)
            self.assertIn("search", idx_params)
            idx_hdrs = {h["key"]: h for h in idx_req["headers"]}
            self.assertIn("Accept-Language", idx_hdrs)
            self.assertEqual(idx_hdrs["Accept-Language"]["value"], "ar")
            self.assertIn("X-Tenant-Id", idx_hdrs)
            self.assertIn("X-App-Version", idx_hdrs)
            self.assertEqual(idx_req["auth"]["type"], "bearer")

            # 2. POST orders.store -> FormRequest rules + nested JSON + confirmed + input('notes') + headers
            store_req = by_name["orders.store"]
            self.assertEqual(store_req["body"]["mode"], "raw")
            payload = json.loads(store_req["body"]["raw"])
            self.assertEqual(payload["customer_email"], "user@example.com")
            self.assertEqual(payload["password"], "password123")
            self.assertEqual(payload["password_confirmation"], "password123")
            self.assertEqual(payload["status"], "pending")
            self.assertEqual(payload["shipping"]["city"], "sample_city")
            self.assertEqual(payload["items"][0]["product_id"], 1)
            self.assertEqual(payload["items"][0]["quantity"], 1)
            self.assertIn("notes", payload)
            store_hdrs = {h["key"]: h for h in store_req["headers"]}
            self.assertIn("X-Idempotency-Key", store_hdrs)
            self.assertIn("X-Device-Id", store_hdrs)
            self.assertIn("X-Tenant-Id", store_hdrs)
            self.assertIn("Detected Fields & Rules", store_req["description"])

            # 3. POST orders.receipt -> nested subfolder 'receipt' under orders, with multipart/form-data!
            receipt_folder = next(f for f in orders_folder["items"] if f["type"] == "folder" and f["name"] == "receipt")
            up_req = receipt_folder["items"][0]
            self.assertEqual(up_req["name"], "orders.receipt")
            self.assertEqual(up_req["body"]["mode"], "formdata")
            fd = {f["key"]: f for f in up_req["body"]["formdata"]}
            self.assertEqual(fd["caption"]["type"], "text")
            self.assertEqual(fd["receipt"]["type"], "file")

    def test_nested_vs_flat_folder_structure_and_reorganize(self):
        routes = [
            {"method": "GET", "uri": "api/v1/admin", "name": "admin.home", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/admin/products", "name": "admin.products.index", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/admin/products", "name": "admin.products.store", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/admin/products/{product}", "name": "admin.products.show", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/admin/products/export", "name": "admin.products.export", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/admin/orders", "name": "admin.orders.index", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/admin/orders", "name": "admin.orders.store", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/products", "name": "products.index", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v1/products/{product}/reviews", "name": "products.reviews.index", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/products/{product}/reviews", "name": "products.reviews.store", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/auth/login", "name": "auth.login", "middleware": ["api"]},
            {"method": "POST", "uri": "api/v1/auth/register", "name": "auth.register", "middleware": ["api"]},
            {"method": "GET", "uri": "api/v2/products", "name": "v2.products.index", "middleware": ["api"]},
        ]

        # Nested mode: works uniformly across ALL APIs (admin, products, auth, v2...)
        nested_col = api_client.generate_collection_from_routes("store", "http://store.test", routes, api_only=True, folder_mode="nested")
        top = {f["name"]: f for f in nested_col["items"] if f["type"] == "folder"}
        self.assertIn("v1", top)
        self.assertIn("v2", top)

        v1_children = {f["name"]: f for f in top["v1"]["items"] if f["type"] == "folder"}
        self.assertIn("admin", v1_children)
        self.assertIn("auth", v1_children)
        self.assertIn("products", v1_children)

        # Non-admin nested sub-paths work identically: v1 -> auth -> login & register
        auth_folders = {f["name"]: f for f in v1_children["auth"]["items"] if f["type"] == "folder"}
        self.assertIn("login", auth_folders)
        self.assertIn("register", auth_folders)

        # Non-admin sub-paths after {param} work too: v1 -> products -> reviews
        pub_prod_folders = {f["name"]: f for f in v1_children["products"]["items"] if f["type"] == "folder"}
        pub_prod_direct = [it["name"] for it in v1_children["products"]["items"] if it["type"] == "request"]
        self.assertEqual(pub_prod_direct, ["products.index"])
        self.assertIn("reviews", pub_prod_folders)
        self.assertEqual(
            sorted(it["name"] for it in pub_prod_folders["reviews"]["items"]),
            ["products.reviews.index", "products.reviews.store"],
        )

        # Inside v1/admin: folders 'orders' & 'products', plus direct 'admin.home'
        admin_folders = {f["name"]: f for f in v1_children["admin"]["items"] if f["type"] == "folder"}
        admin_direct_reqs = [it["name"] for it in v1_children["admin"]["items"] if it["type"] == "request"]
        self.assertEqual(admin_direct_reqs, ["admin.home"])
        self.assertIn("products", admin_folders)
        self.assertIn("orders", admin_folders)
        prod_direct = sorted(it["name"] for it in admin_folders["products"]["items"] if it["type"] == "request")
        self.assertEqual(prod_direct, [
            "admin.products.index",
            "admin.products.show",
            "admin.products.store",
        ])
        prod_subfolders = {f["name"]: f for f in admin_folders["products"]["items"] if f["type"] == "folder"}
        self.assertIn("export", prod_subfolders)

        # Flat mode: classic 1-level folders (Admin, Auth, Products)
        flat_col = api_client.generate_collection_from_routes("store", "http://store.test", routes, api_only=True, folder_mode="flat")
        flat_names = sorted(f["name"] for f in flat_col["items"] if f["type"] == "folder")
        self.assertEqual(flat_names, ["Admin", "Auth", "Products"])

        # Reorganize flat -> nested and export Postman v2.1 preserving nested folders
        reorg = api_client.reorganize_collection(flat_col, folder_mode="nested")
        pm = api_client.export_postman_v21(reorg)
        pm_top = {f["name"]: f for f in pm["item"]}
        self.assertIn("v1", pm_top)
        self.assertIn("v2", pm_top)


if __name__ == "__main__":
    unittest.main()
