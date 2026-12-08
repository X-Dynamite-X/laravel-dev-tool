"""Unit tests for ui/containers.py (Docker/Podman & Kubernetes manager)."""
import base64
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from ui import containers


def _cp(stdout="", stderr="", returncode=0):
    return subprocess.CompletedProcess(["cmd"], returncode, stdout, stderr)


class TestContainersManager(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ld_test_dk_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_strict_validators_reject_command_injection(self):
        with patch.object(containers, "_docker_bin", return_value=("/usr/bin/docker", "docker")), \
             patch.object(containers, "_kubectl_bin", return_value="/usr/bin/kubectl"):
            for bad in ["foo; rm -rf /", "../etc/passwd", "$(whoami)", "foo\nbar", ""]:
                with self.assertRaises(ValueError, msg=bad):
                    containers.docker_container_action(bad, "restart")
                with self.assertRaises(ValueError, msg=bad):
                    containers.docker_image_pull(bad)
                with self.assertRaises(ValueError, msg=bad):
                    containers.k8s_pod_logs("default", bad)
                with self.assertRaises(ValueError, msg=bad):
                    containers.k8s_use_context(bad)
            with self.assertRaises(ValueError):
                containers.docker_container_action("web1", "destroy_everything")
            with self.assertRaises(ValueError):
                containers.k8s_describe("default", "evilkind", "pod1")

    def test_docker_containers_and_redacted_inspect(self):
        ps_out = json.dumps({
            "ID": "abcdef1234567890",
            "Names": "laravel-redis",
            "Image": "redis:7-alpine",
            "State": "running",
            "Status": "Up 2 hours",
            "Ports": "6379/tcp",
            "Labels": "com.docker.compose.project=shop",
        })
        stats_out = json.dumps({
            "ID": "abcdef123456",
            "CPUPerc": "0.50%",
            "MemUsage": "12MiB / 8GiB",
            "MemPerc": "0.15%",
            "NetIO": "1kB / 2kB",
        })
        inspect_out = json.dumps([{
            "Name": "/laravel-redis",
            "Config": {
                "Image": "redis:7-alpine",
                "Env": ["APP_ENV=local", "REDIS_PASSWORD=supersecret", "API_TOKEN=tok123"],
            },
            "State": {"Status": "running"},
        }])

        def fake_run(argv, **_kwargs):
            if "ps" in argv:
                return _cp(ps_out)
            if "stats" in argv:
                return _cp(stats_out)
            if "inspect" in argv:
                return _cp(inspect_out)
            return _cp()

        with patch.object(containers, "_docker_bin", return_value=("/usr/bin/docker", "docker")), \
             patch.object(containers, "_run", side_effect=fake_run):
            res = containers.docker_containers(show_all=True, include_stats=True)
            self.assertTrue(res["ok"])
            self.assertEqual(len(res["containers"]), 1)
            c = res["containers"][0]
            self.assertEqual(c["name"], "laravel-redis")
            self.assertEqual(c["compose_project"], "shop")
            self.assertEqual(c["cpu"], "0.50%")

            insp = containers.docker_container_inspect("abcdef123456")
            self.assertTrue(insp["ok"])
            env_list = insp["inspect"]["Config"]["Env"]
            self.assertIn("APP_ENV=local", env_list)
            self.assertIn("REDIS_PASSWORD=••••••••", env_list)
            self.assertIn("API_TOKEN=••••••••", env_list)
            self.assertNotIn("supersecret", json.dumps(insp))

    def test_docker_compose_discovers_site_compose_file(self):
        site_dir = self.tmp / "shop"
        site_dir.mkdir()
        (site_dir / "compose.yml").write_text("services:\n  redis:\n    image: redis:7\n", encoding="utf-8")
        with patch.object(containers, "_compose_prefix", return_value=["/usr/bin/docker", "compose"]), \
             patch.object(containers, "_run", return_value=_cp("[]")):
            res = containers.docker_compose_projects([{"name": "shop", "path": str(site_dir)}])
        self.assertTrue(res["ok"])
        self.assertEqual(len(res["projects"]), 1)
        self.assertEqual(res["projects"][0]["site"], "shop")

        read_r = containers.docker_compose_read(str(site_dir / "compose.yml"))
        self.assertIn("redis:7", read_r["content"])
        save_r = containers.docker_compose_save(str(site_dir / "compose.yml"), "services:\n  redis:\n    image: redis:7-alpine\n")
        self.assertTrue(save_r["ok"])
        self.assertTrue(Path(save_r["backup"]).is_file())

    def test_k8s_workloads_and_secret_masking(self):
        workloads_json = json.dumps({
            "items": [
                {
                    "kind": "Pod",
                    "metadata": {"name": "api-1", "namespace": "prod"},
                    "spec": {"containers": [{"name": "php"}], "nodeName": "node-1"},
                    "status": {
                        "phase": "Running",
                        "podIP": "10.0.0.5",
                        "containerStatuses": [{
                            "ready": False,
                            "restartCount": 6,
                            "state": {"waiting": {"reason": "CrashLoopBackOff"}},
                        }],
                    },
                },
                {
                    "kind": "Deployment",
                    "metadata": {"name": "api", "namespace": "prod"},
                    "spec": {"replicas": 3},
                    "status": {"readyReplicas": 2, "availableReplicas": 2, "updatedReplicas": 3},
                },
            ]
        })
        net_json = json.dumps({
            "items": [
                {
                    "kind": "Service",
                    "metadata": {"name": "api-svc", "namespace": "prod"},
                    "spec": {"type": "ClusterIP", "clusterIP": "10.96.0.10", "ports": [{"port": 80, "targetPort": 8080}]},
                },
                {
                    "kind": "Secret",
                    "metadata": {"name": "app-secrets", "namespace": "prod"},
                    "type": "Opaque",
                    "data": {"DB_PASSWORD": base64.b64encode(b"s3cr3t-pass").decode("ascii")},
                },
            ]
        })
        secret_single = json.dumps({
            "data": {"DB_PASSWORD": base64.b64encode(b"s3cr3t-pass").decode("ascii")}
        })

        def fake_k8s(argv, **_kwargs):
            if "pods,deployments,statefulsets,cronjobs" in argv:
                return _cp(workloads_json)
            if "services,ingresses,configmaps,secrets" in argv:
                return _cp(net_json)
            if "secret" in argv and "app-secrets" in argv:
                return _cp(secret_single)
            return _cp()

        with patch.object(containers, "_kubectl_bin", return_value="/usr/bin/kubectl"), \
             patch.object(containers, "_run", side_effect=fake_k8s):
            wl = containers.k8s_workloads("prod")
            self.assertTrue(wl["ok"])
            self.assertTrue(wl["pods"][0]["unhealthy"])
            self.assertEqual(wl["pods"][0]["status"], "CrashLoopBackOff")
            self.assertEqual(wl["deployments"][0]["replicas"], 3)

            net = containers.k8s_networking("prod")
            self.assertTrue(net["ok"])
            self.assertEqual(net["secrets"][0]["keys"], ["DB_PASSWORD"])
            # Raw or base64 secret values MUST NOT appear in list output
            self.assertNotIn("s3cr3t-pass", json.dumps(net))
            self.assertNotIn(base64.b64encode(b"s3cr3t-pass").decode("ascii"), json.dumps(net))

            rev = containers.k8s_secret_reveal("prod", "app-secrets", "DB_PASSWORD")
            self.assertTrue(rev["ok"])
            self.assertEqual(rev["value"], "s3cr3t-pass")

    def test_port_forward_manager_validation_and_lifecycle(self):
        pf = containers.PortForwardManager()
        with patch.object(containers, "_kubectl_bin", return_value="/usr/bin/kubectl"):
            with self.assertRaises(ValueError):
                pf.start_forward("default", "service", "web", 80, 80)  # local port < 1024 rejected
            with self.assertRaises(ValueError):
                pf.start_forward("default", "secret", "web", 8080, 80)  # invalid kind

            fake_proc = MagicMock()
            fake_proc.poll.return_value = None
            fake_proc.pid = 99999
            with patch("subprocess.Popen", return_value=fake_proc), \
                 patch("time.sleep"), \
                 patch.object(pf, "_kill_proc") as mock_kill:
                started = pf.start_forward("default", "service", "web", 18080, 80)
                self.assertTrue(started["ok"])
                self.assertEqual(started["url"], "http://127.0.0.1:18080")
                listed = pf.list_forwards()
                self.assertEqual(len(listed), 1)
                stopped = pf.stop_forward(started["id"])
                self.assertTrue(stopped["ok"])
                mock_kill.assert_called_once()
                self.assertEqual(pf.list_forwards(), [])


if __name__ == "__main__":
    unittest.main()
