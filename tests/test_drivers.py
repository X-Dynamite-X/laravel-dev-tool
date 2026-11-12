import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(REPO / "ui") not in sys.path:
    sys.path.insert(0, str(REPO / "ui"))

from ui import drivers
from ui.agent_cli import cmd_which


class TestDrivers(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp_dir.name)

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_detect_laravel(self):
        proj = self.root / "my-laravel"
        proj.mkdir()
        (proj / "artisan").write_text("#!/usr/bin/env php\n")
        (proj / "public").mkdir()
        (proj / "public" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "laravel")
        self.assertEqual(res["public_dir"], "public")
        self.assertEqual(res["front_controller"], "index.php")
        self.assertTrue(res["php"])

    def test_detect_statamic(self):
        proj = self.root / "my-statamic"
        proj.mkdir()
        (proj / "artisan").write_text("#!/usr/bin/env php\n")
        (proj / "please").write_text("#!/usr/bin/env php\n")
        (proj / "public").mkdir()
        (proj / "public" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "statamic")
        self.assertEqual(res["public_dir"], "public")

    def test_detect_wordpress(self):
        proj = self.root / "my-wp"
        proj.mkdir()
        (proj / "wp-config.php").write_text("<?php\n")
        (proj / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "wordpress")
        self.assertEqual(res["public_dir"], "")
        self.assertEqual(res["front_controller"], "index.php")

    def test_detect_bedrock(self):
        proj = self.root / "my-bedrock"
        proj.mkdir()
        (proj / "web" / "wp").mkdir(parents=True)
        (proj / "web" / "wp" / "wp-settings.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "bedrock")
        self.assertEqual(res["public_dir"], "web")

    def test_detect_craft(self):
        proj = self.root / "my-craft"
        proj.mkdir()
        (proj / "craft").write_text("#!/usr/bin/env php\n")
        (proj / "web").mkdir()
        (proj / "web" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "craft")
        self.assertEqual(res["public_dir"], "web")

    def test_detect_magento(self):
        proj = self.root / "my-magento"
        proj.mkdir()
        (proj / "bin").mkdir()
        (proj / "bin" / "magento").write_text("#!/usr/bin/env php\n")
        (proj / "pub").mkdir()
        (proj / "pub" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "magento")
        self.assertEqual(res["public_dir"], "pub")

    def test_detect_cakephp(self):
        proj = self.root / "my-cake"
        proj.mkdir()
        (proj / "bin").mkdir()
        (proj / "bin" / "cake").write_text("#!/usr/bin/env php\n")
        (proj / "webroot").mkdir()
        (proj / "webroot" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "cakephp")
        self.assertEqual(res["public_dir"], "webroot")

    def test_detect_symfony(self):
        proj = self.root / "my-symfony"
        proj.mkdir()
        (proj / "bin").mkdir()
        (proj / "bin" / "console").write_text("#!/usr/bin/env php\n")
        (proj / "public").mkdir()
        (proj / "public" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "symfony")
        self.assertEqual(res["public_dir"], "public")

    def test_detect_drupal(self):
        proj = self.root / "my-drupal"
        proj.mkdir()
        (proj / "web" / "core").mkdir(parents=True)
        (proj / "web" / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "drupal")
        self.assertEqual(res["public_dir"], "web")

    def test_detect_joomla(self):
        proj = self.root / "my-joomla"
        proj.mkdir()
        (proj / "configuration.php").write_text("<?php\n")
        (proj / "administrator").mkdir()
        (proj / "index.php").write_text("<?php\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "joomla")
        self.assertEqual(res["public_dir"], "")

    def test_detect_static_html(self):
        proj = self.root / "my-static"
        proj.mkdir()
        (proj / "index.html").write_text("<!doctype html><h1>Hi</h1>\n")

        res = drivers.detect_driver(proj)
        self.assertEqual(res["driver"], "static")
        self.assertEqual(res["front_controller"], "index.html")
        self.assertFalse(res["php"])

    def test_custom_driver_conf_and_json(self):
        custom_dir = self.root / "drivers"
        custom_dir.mkdir()

        (custom_dir / "mycms.conf").write_text(
            "label=My Custom CMS\ncheck_file=mycms.lock\npublic=dist\nindex=app.php\nphp=true\n"
        )
        (custom_dir / "special.json").write_text(
            '{"label": "Special App", "check_file": "special.json", "public": "build", "index": "index.html", "php": false}'
        )

        with patch("ui.drivers.custom_drivers_dir", return_value=custom_dir):
            p1 = self.root / "site1"
            p1.mkdir()
            (p1 / "mycms.lock").write_text("lock\n")
            (p1 / "dist").mkdir()
            (p1 / "dist" / "app.php").write_text("<?php\n")

            d1 = drivers.detect_driver(p1)
            self.assertEqual(d1["driver"], "mycms")
            self.assertEqual(d1["driver_label"], "My Custom CMS")
            self.assertEqual(d1["public_dir"], "dist")
            self.assertEqual(d1["front_controller"], "app.php")
            self.assertTrue(d1["php"])

            p2 = self.root / "site2"
            p2.mkdir()
            (p2 / "special.json").write_text("{}\n")
            d2 = drivers.detect_driver(p2)
            self.assertEqual(d2["driver"], "special")
            self.assertEqual(d2["driver_label"], "Special App")
            self.assertFalse(d2["php"])

    def test_cmd_which(self):
        proj = self.root / "my-laravel"
        proj.mkdir()
        (proj / "artisan").write_text("#!/usr/bin/env php\n")
        (proj / "public").mkdir()
        (proj / "public" / "index.php").write_text("<?php\n")

        with patch("ui.agent_cli.resolve_site", return_value={"name": "my-laravel", "path": str(proj), "php": "8.4"}):
            exit_code = cmd_which([], {})
            self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
