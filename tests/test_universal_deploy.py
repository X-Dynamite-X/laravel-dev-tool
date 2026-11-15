import io
import json
import shutil
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

UI_DIR = str(Path(__file__).resolve().parent.parent / "ui")
if UI_DIR not in sys.path:
    sys.path.insert(0, UI_DIR)

import forge  # noqa: E402
import laravel_dev  # noqa: E402
from remote import Remote  # noqa: E402


class TestStackDetectionAndEnv(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_inspect_laravel_stack(self):
        app = self.tmp / "shop"
        app.mkdir()
        (app / "artisan").write_text("#!/usr/bin/env php\n", encoding="utf-8")
        (app / "composer.json").write_text(json.dumps({"require": {"laravel/framework": "^11.0"}}), encoding="utf-8")
        info = laravel_dev.inspect_project_stack(app)
        self.assertTrue(info["ok"])
        self.assertEqual(info["stack"], "laravel")
        self.assertEqual(info["public_dir"], "public")
        self.assertEqual(info["health_path"], "/up")

    def test_inspect_node_ssr_and_static_and_python_and_docker(self):
        nuxt = self.tmp / "web-nuxt"
        nuxt.mkdir()
        (nuxt / "package.json").write_text(json.dumps({
            "dependencies": {"nuxt": "^3.12.0"},
            "scripts": {"build": "nuxt build"},
        }), encoding="utf-8")
        (nuxt / "pnpm-lock.yaml").write_text("", encoding="utf-8")
        n_info = laravel_dev.inspect_project_stack(nuxt)
        self.assertEqual(n_info["stack"], "node_ssr")
        self.assertEqual(n_info["package_manager"], "pnpm")
        self.assertEqual(n_info["port"], 3000)

        vite = self.tmp / "spa"
        vite.mkdir()
        (vite / "package.json").write_text(json.dumps({
            "devDependencies": {"vite": "^5.0.0", "react": "^18.0.0"},
            "scripts": {"build": "vite build"},
        }), encoding="utf-8")
        v_info = laravel_dev.inspect_project_stack(vite)
        self.assertEqual(v_info["stack"], "static")
        self.assertEqual(v_info["public_dir"], "dist")

        py = self.tmp / "api-py"
        py.mkdir()
        (py / "requirements.txt").write_text("fastapi==0.115.0\nuvicorn\n", encoding="utf-8")
        p_info = laravel_dev.inspect_project_stack(py)
        self.assertEqual(p_info["stack"], "python")
        self.assertEqual(p_info["port"], 8000)

        dk = self.tmp / "container-app"
        dk.mkdir()
        (dk / "Dockerfile").write_text("FROM node:20\n", encoding="utf-8")
        (dk / "docker-compose.yml").write_text("services:\n  app:\n    build: .\n", encoding="utf-8")
        d_info = laravel_dev.inspect_project_stack(dk)
        self.assertEqual(d_info["stack"], "docker")
        self.assertTrue(d_info["has_docker"])

        # Explicit .laravel-dev-deploy.json recipe override
        laravel_dev.save_local_deploy_recipe_file(nuxt, {"port": 4100, "build_cmd": "pnpm build:prod"})
        over = laravel_dev.inspect_project_stack(nuxt)
        self.assertEqual(over["port"], 4100)
        self.assertEqual(over["build_cmd"], "pnpm build:prod")

    def test_env_parse_classify_diff_and_merge(self):
        self.assertTrue(laravel_dev.is_secret_env_key("DB_PASSWORD"))
        self.assertTrue(laravel_dev.is_secret_env_key("STRIPE_SECRET_KEY"))
        self.assertTrue(laravel_dev.is_secret_env_key("DATABASE_URL"))
        self.assertFalse(laravel_dev.is_secret_env_key("APP_NAME"))
        self.assertFalse(laravel_dev.is_secret_env_key("APP_URL"))

        local_txt = '# comment\nAPP_NAME="My Shop"\nAPP_URL=https://shop.test\nSTRIPE_SECRET=sk_live_123\nNEW_VAR=abc=def\n'
        remote_txt = 'APP_NAME="My Shop"\nAPP_URL=https://old.test\nONLY_REMOTE=keep\n'
        diff = laravel_dev.diff_env_content(local_txt, "", remote_txt)
        missing_keys = {x["key"] for x in diff["missing_on_server"]}
        diff_keys = {x["key"] for x in diff["different_on_server"]}
        self.assertEqual(missing_keys, {"STRIPE_SECRET", "NEW_VAR"})
        self.assertEqual(diff_keys, {"APP_URL"})
        self.assertEqual(diff["same_count"], 1)
        self.assertEqual([x["key"] for x in diff["remote_only"]], ["ONLY_REMOTE"])

        merged = laravel_dev.merge_env_content(remote_txt, {"APP_URL": "https://prod.shop", "NEW_VAR": "hello world"})
        parsed = laravel_dev.parse_env_text(merged)
        self.assertEqual(parsed["APP_URL"], "https://prod.shop")
        self.assertEqual(parsed["NEW_VAR"], "hello world")
        self.assertEqual(parsed["ONLY_REMOTE"], "keep")

    def test_recipe_persistence(self):
        cfg = self.tmp / "cfg"
        cfg.mkdir()
        saved = laravel_dev.save_deploy_recipe_for_remote(
            cfg,
            "prod",
            "/var/www/app.example.com/",
            {
                "site_name": "myapp",
                "stack": "node_ssr",
                "deploy_layout": "atomic",
                "source_mode": "local_artifact",
                "port": 3105,
                "github_repo": "octo/myapp",
                "recipe": {"build_cmd": "npm run build"},
            },
        )
        self.assertEqual(saved["stack"], "node_ssr")
        loaded = laravel_dev.get_deploy_recipe_by_remote(cfg, "prod", "/var/www/app.example.com")
        self.assertEqual(loaded["port"], 3105)
        self.assertEqual(loaded["github_repo"], "octo/myapp")
        self.assertEqual(loaded["recipe"]["build_cmd"], "npm run build")


class TestForgeAndRemoteUniversal(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.remote = Remote(self.tmp, Path(UI_DIR), lambda _ev: None)
        self.remote.upsert({"id": "vps1", "name": "Demo VPS", "host": "198.51.100.10", "user": "deploy", "port": "22"})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_forge_universal_validation_and_tasks(self):
        self.assertEqual(forge.validate_stack("Node_SSR"), "node_ssr")
        with self.assertRaises(ValueError):
            forge.validate_stack("unknown_stack")

        rec = forge.validate_recipe({"build_cmd": "npm run build", "shared_paths": ["storage", "uploads", "../evil"]}, stack="static")
        self.assertEqual(rec["shared_paths"], ["storage", "uploads"])

        with mock.patch.object(self.remote, "sudo_prefix", return_value=("", None)):
            title, argv, _env, data = forge.build_forge_task(
                self.remote,
                "forge-universal-site-create",
                {"server": "vps1", "domain": "app.example.com", "stack": "node_ssr", "port": 3005},
            )
            self.assertIn("Create NODE_SSR Site app.example.com", title)
            self.assertIn(b"create_universal_site", data)

        t2, argv2, _e2, data2 = forge.build_forge_task(
            self.remote,
            "forge-universal-deploy",
            {
                "server": "vps1",
                "path": "~/apps/front",
                "stack": "static",
                "source_mode": "local_artifact",
                "deploy_layout": "atomic",
                "health_path": "/",
                "auto_rollback": True,
            },
        )
        self.assertIn("Deploy (static)", t2)
        self.assertIn(b"deploy_universal.sh", data2)

        t3, argv3, _e3, _d3 = forge.build_forge_task(
            self.remote,
            "forge-universal-rollback",
            {"server": "vps1", "path": "~/apps/front", "release": "20261114010101"},
        )
        self.assertIn("Rollback front", t3)
        self.assertIn("~/apps/front", " ".join(argv3))

        with mock.patch.object(self.remote, "sudo_prefix", return_value=("", None)):
            t4, argv4, _e4, _d4 = forge.build_forge_task(
                self.remote,
                "forge-install-tools",
                {"server": "vps1", "tools": ["pm2", "docker", "rm -rf /"]},
            )
            self.assertIn("Install Server Tools", t4)

    def test_preflight_parsing_and_recommendations(self):
        fake_out = "\n".join([
            "tool\tphp\tyes\t8.3.12",
            "tool\tnode\tyes\tv20.11.0",
            "tool\tnpm\tyes\t10.2.4",
            "tool\tpm2\tno\t",
            "tool\tdocker\tno\t",
            "sys\tmem_avail_mb\t700",
            "sys\tswap_total_mb\t0",
            "sys\tdisk_free_mb\t12000",
            "sys\tsudo\tnopasswd",
            "sys\twritable\tyes",
            "ports\t22,80,443,3000,3001",
        ])
        with mock.patch.object(self.remote, "run", return_value=(0, fake_out, "")):
            pf = self.remote.preflight("vps1", stack="node_ssr", target_path="/var/www", preferred_port=3000)
        self.assertTrue(pf["ok"])
        self.assertEqual(pf["suggested_port"], 3002)
        self.assertIn("pm2", pf["missing_tools"])
        self.assertTrue(any("Low available RAM" in r for r in pf["recommendations"]))

    def test_upload_release_archive_filters(self):
        proj = self.tmp / "proj"
        (proj / "src").mkdir(parents=True)
        (proj / "node_modules" / "pkg").mkdir(parents=True)
        (proj / "dist").mkdir(parents=True)
        (proj / ".git").mkdir()
        (proj / ".env").write_text("SECRET=1", encoding="utf-8")
        (proj / "src" / "app.ts").write_text("console.log(1)", encoding="utf-8")
        (proj / "node_modules" / "pkg" / "index.js").write_text("x", encoding="utf-8")
        (proj / "dist" / "index.html").write_text("<h1>Hi</h1>", encoding="utf-8")
        (proj / ".git" / "HEAD").write_text("ref: refs/heads/main", encoding="utf-8")

        captured = {}

        def fake_run(_srv, _script, *_args, data=None, timeout=None):
            captured["data"] = data
            return (0, "", "")

        with mock.patch.object(self.remote, "run", side_effect=fake_run):
            self.remote.upload_release_archive("vps1", str(proj), "/var/www/app/releases/1", mode="local_source")
        with tarfile.open(fileobj=io.BytesIO(captured["data"]), mode="r:gz") as tf:
            names_src = set(tf.getnames())
        self.assertIn("./src/app.ts", names_src)
        self.assertFalse(any("node_modules" in n or ".git" in n or n.endswith(".env") or "/dist" in n for n in names_src))

        with mock.patch.object(self.remote, "run", side_effect=fake_run):
            self.remote.upload_release_archive("vps1", str(proj), "/var/www/app/releases/2", mode="local_artifact")
        with tarfile.open(fileobj=io.BytesIO(captured["data"]), mode="r:gz") as tf:
            names_art = set(tf.getnames())
        self.assertIn("./dist/index.html", names_art)
        self.assertFalse(any("node_modules" in n or n.endswith(".env") for n in names_art))

    def test_deploy_universal_script_atomic_and_auto_rollback_exit_42(self):
        import base64
        import subprocess
        script = Path(UI_DIR) / "forge_scripts" / "deploy_universal.sh"
        app_dir = self.tmp / "site"
        r1 = app_dir / "releases" / "20260101000000"
        r2 = app_dir / "releases" / "20260102000000"
        (r1 / "dist").mkdir(parents=True)
        (r2 / "dist").mkdir(parents=True)
        (r1 / "dist" / "index.html").write_text("v1", encoding="utf-8")
        (r2 / "dist" / "index.html").write_text("v2", encoding="utf-8")
        (app_dir / "shared").mkdir(parents=True)
        (app_dir / "current").symlink_to(r1)

        # 1. Failing post_deploy triggers automatic rollback to r1 with exit code 42
        bad_recipe = base64.b64encode(json.dumps({"post_deploy": "exit 1"}).encode("utf-8")).decode("ascii")
        res_fail = subprocess.run(
            [
                "bash", str(script),
                str(app_dir), "static", "local_artifact", "atomic",
                "", "main", "20260102000000", "3000", "8.3", "", "1", bad_recipe,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_fail.returncode, 42, res_fail.stderr + res_fail.stdout)
        self.assertEqual((app_dir / "current").resolve(), r1.resolve())

        # 2. Healthy deploy switches current symlink to r2 with exit code 0
        ok_recipe = base64.b64encode(json.dumps({"post_deploy": "true"}).encode("utf-8")).decode("ascii")
        res_ok = subprocess.run(
            [
                "bash", str(script),
                str(app_dir), "static", "local_artifact", "atomic",
                "", "main", "20260102000000", "3000", "8.3", "", "1", ok_recipe,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res_ok.returncode, 0, res_ok.stderr + res_ok.stdout)
        self.assertEqual((app_dir / "current").resolve(), r2.resolve())

    def test_taskrunner_multistep_bash_s_does_not_hang_on_pty(self):
        import base64
        import time
        from tasks import TaskRunner

        outputs = []
        runner = TaskRunner(
            lambda ev: outputs.append(ev.get("text", "")) if ev.get("type") == "output" else None,
            lambda fn, *a: fn(*a),
        )
        create_script = (Path(UI_DIR) / "forge_scripts" / "create_universal_site.sh").read_bytes()
        deploy_script = (Path(UI_DIR) / "forge_scripts" / "deploy_universal.sh").read_bytes()

        site_dir = self.tmp / "api.example.education"
        (site_dir / "dist").mkdir(parents=True)
        (site_dir / "dist" / "index.html").write_text("<h1>OK</h1>", encoding="utf-8")

        recipe_b64 = base64.b64encode(json.dumps({"post_deploy": "echo POST_DEPLOY_OK"}).encode("utf-8")).decode("ascii")
        steps = [
            ("py", lambda log: log("==> Step 1: DNS & Deploy Key prep\n")),
            (
                "run",
                ["bash", "-s", "--", "api.example.education", "static", str(site_dir), "3000", "dist", "8.3", "none", "", "", ""],
                None,
                None,
                create_script,
            ),
            (
                "run",
                [
                    "bash", "-s", "--",
                    str(site_dir), "static", "local_artifact", "inplace",
                    "", "main", "20261114010101", "3000", "8.3", "", "1", recipe_b64,
                ],
                None,
                None,
                deploy_script,
            ),
        ]
        task = runner.start_steps("Universal Deploy Test", steps, site="api.example.education")
        deadline = time.time() + 10.0
        while task.status == "running" and time.time() < deadline:
            time.sleep(0.05)

        full_log = "".join(outputs)
        self.assertEqual(task.status, "success", f"Task hung or failed ({task.status}, code={task.code}):\n{full_log}")
        self.assertEqual(task.code, 0)
        self.assertIn("Universal site scaffold complete for api.example.education", full_log)
        self.assertIn("POST_DEPLOY_OK", full_log)
        self.assertIn("Deployment complete! Release 20261114010101 is live.", full_log)
        self.assertFalse((site_dir / "releases").exists())
        self.assertFalse((site_dir / "shared").exists())
        self.assertFalse((site_dir / "current").exists())

    def test_deploy_universal_migrates_legacy_atomic_to_direct_inplace(self):
        import base64
        import subprocess
        script = Path(UI_DIR) / "forge_scripts" / "deploy_universal.sh"
        app_dir = self.tmp / "migrated.example.com"
        rel_dir = app_dir / "releases" / "20261114180556"
        (rel_dir / "public").mkdir(parents=True)
        (rel_dir / "public" / "index.php").write_text("<?php echo 'ok';", encoding="utf-8")
        (app_dir / "shared" / "storage" / "logs").mkdir(parents=True)
        (app_dir / "shared" / "storage" / "logs" / "laravel.log").write_text("saved_log", encoding="utf-8")
        (app_dir / "shared" / ".env").write_text("APP_NAME=ShopJo\nDB_DATABASE=shopjo\n", encoding="utf-8")
        (app_dir / "current").symlink_to(rel_dir)

        ok_recipe = base64.b64encode(json.dumps({"post_deploy": "true"}).encode("utf-8")).decode("ascii")
        res = subprocess.run(
            [
                "bash", str(script),
                str(app_dir), "static", "local_artifact", "inplace",
                "", "main", "20261114190000", "3000", "8.3", "", "1", ok_recipe,
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertFalse((app_dir / "releases").exists())
        self.assertFalse((app_dir / "shared").exists())
        self.assertFalse((app_dir / "current").is_symlink())
        self.assertTrue((app_dir / ".env").is_file())
        self.assertIn("DB_DATABASE=shopjo", (app_dir / ".env").read_text(encoding="utf-8"))
        self.assertEqual((app_dir / "storage" / "logs" / "laravel.log").read_text(encoding="utf-8"), "saved_log")
        self.assertTrue((app_dir / "public" / "index.php").is_file())

    def test_database_quick_connect_env_and_copy_from_id(self):
        from database import DatabaseManager, spec_from_env

        # 1. DB_PASSWORD=null is normalized to empty string, and explicit DB_* overrides stale DATABASE_URL
        spec1 = spec_from_env({
            "DB_CONNECTION": "mysql",
            "DB_HOST": "127.0.0.1",
            "DB_PORT": "3306",
            "DB_DATABASE": "shopjo",
            "DB_USERNAME": "shopjo_user",
            "DB_PASSWORD": "new_secret_pass",
            "DATABASE_URL": "mysql://old_user:old_pass@127.0.0.1:3306/shopjo",
        })
        self.assertEqual(spec1["user"], "shopjo_user")
        self.assertEqual(spec1["password"], "new_secret_pass")

        spec2 = spec_from_env({
            "DB_CONNECTION": "mysql",
            "DB_DATABASE": "shopjo",
            "DB_USERNAME": "root",
            "DB_PASSWORD": "null",
        })
        self.assertEqual(spec2["password"], "")

        # 2. Saving or testing a quick-connected ephemeral/auto connection preserves its password via copy_from_id
        mgr = DatabaseManager(self.tmp, self.remote, lambda: [
            {
                "id": "site:my-shop",
                "name": "my-shop",
                "driver": "mysql",
                "host": "127.0.0.1",
                "port": "3306",
                "user": "shop_user",
                "password": "secret_auto_password",
                "database": "shop_db",
                "source": "site",
            }
        ])
        mgr.add_ephemeral({
            "id": "r12345",
            "name": "api · vps",
            "driver": "mysql",
            "host": "127.0.0.1",
            "port": "3306",
            "user": "vps_user",
            "password": "secret_vps_password",
            "database": "vps_db",
            "server": "vps1",
            "source": "server",
        })

        cleaned_site_copy = mgr.clean_spec({
            "copy_from_id": "site:my-shop",
            "name": "my-shop copy",
            "driver": "mysql",
            "host": "127.0.0.1",
            "port": "3306",
            "user": "shop_user",
            "password": None,  # (unchanged) in modal
            "database": "shop_db",
        })
        self.assertEqual(cleaned_site_copy["password"], "secret_auto_password")

        cleaned_srv_copy = mgr.clean_spec({
            "copy_from_id": "r12345",
            "name": "api · vps copy",
            "driver": "mysql",
            "host": "127.0.0.1",
            "port": "3306",
            "user": "vps_user",
            "password": None,  # (unchanged) in modal
            "database": "vps_db",
            "use_ssh": True,
            "ssh_mode": "server",
            "server": "vps1",
        })
        self.assertEqual(cleaned_srv_copy["password"], "secret_vps_password")


if __name__ == "__main__":
    unittest.main()
