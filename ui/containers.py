"""Docker / Podman & Kubernetes Manager for laravel-dev-tool.

Zero-dependency wrapper around local `docker` (with `podman` fallback), `docker compose`,
`kubectl`, and `helm` CLIs. All commands run with `shell=False`, strict regex validation,
bounded output, and timeouts. Includes a managed background `kubectl port-forward` controller
and crash diagnostics helpers for AI-assisted troubleshooting.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shlex
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from osutil import IS_WINDOWS, NO_WINDOW
except ImportError:
    from ui.osutil import IS_WINDOWS, NO_WINDOW

CONTAINER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
IMAGE_REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/:@-]{0,255}$")
K8S_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,252}$")
K8S_CONTEXT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@+-]{0,255}$")
COMPOSE_PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
VALID_K8S_KINDS = ("pod", "deployment", "statefulset", "daemonset", "cronjob", "job", "service", "ingress", "configmap", "secret", "node")
VALID_CONTAINER_ACTIONS = ("start", "stop", "restart", "pause", "unpause", "remove")
VALID_COMPOSE_ACTIONS = ("up", "up_build", "down", "restart", "pull", "logs")
VALID_PRUNE_TARGETS = ("containers", "images", "volumes", "networks", "system")
VALID_ROLLOUT_ACTIONS = ("restart", "undo", "status")
MAX_LOG_CHARS = 180_000


def _validate(regex: re.Pattern, value: str, label: str) -> str:
    val = str(value or "").strip()
    if not val or not regex.fullmatch(val):
        raise ValueError(f"Invalid {label}: '{val}'")
    return val


def _run(argv: List[str], cwd: Optional[str] = None, timeout: float = 20.0, stdin_text: Optional[str] = None) -> subprocess.CompletedProcess:
    kwargs: Dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": timeout,
        "cwd": cwd,
    }
    if stdin_text is not None:
        kwargs["input"] = stdin_text
    else:
        kwargs["stdin"] = subprocess.DEVNULL
    if IS_WINDOWS:
        kwargs["creationflags"] = NO_WINDOW
    try:
        return subprocess.run(argv, **kwargs)
    except FileNotFoundError:
        return subprocess.CompletedProcess(argv, 127, "", f"Command not found: {argv[0]}")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 124, "", f"Command timed out after {int(timeout)}s")
    except OSError as exc:
        return subprocess.CompletedProcess(argv, 1, "", str(exc))


def _parse_json_lines(text: str) -> List[Dict[str, Any]]:
    out = []
    for ln in (text or "").splitlines():
        s = ln.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
            if isinstance(obj, dict):
                out.append(obj)
        except ValueError:
            continue
    return out


def _docker_bin() -> Tuple[str, str]:
    """Returns (binary_path, engine_name 'docker'|'podman'|'')."""
    d = shutil.which("docker")
    if d:
        return d, "docker"
    p = shutil.which("podman")
    if p:
        return p, "podman"
    return "", ""


def _compose_prefix() -> List[str]:
    dbin, engine = _docker_bin()
    if not dbin:
        return []
    chk = _run([dbin, "compose", "version"], timeout=5)
    if chk.returncode == 0:
        return [dbin, "compose"]
    dc = shutil.which("docker-compose")
    if dc:
        return [dc]
    if engine == "podman":
        pc = shutil.which("podman-compose")
        if pc:
            return [pc]
    return []


def _kubectl_bin() -> str:
    return shutil.which("kubectl") or ""


def _helm_bin() -> str:
    return shutil.which("helm") or ""


# ── Docker / Podman ──────────────────────────────────────────────────────────

def docker_status() -> Dict[str, Any]:
    dbin, engine = _docker_bin()
    if not dbin:
        return {
            "ok": True, "installed": False, "running": False, "engine": "",
            "version": "", "compose_available": False, "active_context": "",
            "counts": {"running": 0, "stopped": 0, "total": 0, "images": 0, "volumes": 0},
            "disk_usage": [], "error": "Docker (or Podman) is not installed on PATH.",
        }

    ver_p = _run([dbin, "version", "--format", "{{json .}}"], timeout=8)
    info_p = _run([dbin, "info", "--format", "{{json .}}"], timeout=8)
    running = info_p.returncode == 0
    version_str = ""
    if ver_p.returncode == 0:
        try:
            vd = json.loads(ver_p.stdout)
            client_v = (vd.get("Client") or {}).get("Version") or vd.get("Version") or ""
            server_v = (vd.get("Server") or {}).get("Version") or ""
            version_str = server_v or client_v
        except ValueError:
            version_str = ver_p.stdout.strip().splitlines()[0][:40] if ver_p.stdout.strip() else ""

    counts = {"running": 0, "stopped": 0, "total": 0, "images": 0, "volumes": 0}
    os_type = ""
    if running:
        try:
            inf = json.loads(info_p.stdout)
            counts["running"] = int(inf.get("ContainersRunning") or 0)
            counts["stopped"] = int(inf.get("ContainersStopped") or 0) + int(inf.get("ContainersPaused") or 0)
            counts["total"] = int(inf.get("Containers") or (counts["running"] + counts["stopped"]))
            counts["images"] = int(inf.get("Images") or 0)
            os_type = str(inf.get("OperatingSystem") or "")
        except ValueError:
            pass

    active_ctx = ""
    if engine == "docker":
        ctx_p = _run([dbin, "context", "show"], timeout=5)
        if ctx_p.returncode == 0:
            active_ctx = ctx_p.stdout.strip()

    disk_usage = []
    if running:
        df_p = _run([dbin, "system", "df", "--format", "{{json .}}"], timeout=8)
        if df_p.returncode == 0:
            disk_usage = _parse_json_lines(df_p.stdout)
            for row in disk_usage:
                if str(row.get("Type") or "").lower().startswith("local vol"):
                    try:
                        counts["volumes"] = int(row.get("TotalCount") or 0)
                    except ValueError:
                        pass

    return {
        "ok": True,
        "installed": True,
        "running": running,
        "engine": engine,
        "version": version_str,
        "os": os_type,
        "compose_available": bool(_compose_prefix()),
        "active_context": active_ctx or "default",
        "counts": counts,
        "disk_usage": disk_usage,
        "error": "" if running else (info_p.stderr.strip() or "Docker daemon is not running or permission denied (check `docker` group).")[:400],
    }


def docker_contexts() -> Dict[str, Any]:
    dbin, engine = _docker_bin()
    if not dbin or engine != "docker":
        return {"ok": True, "contexts": []}
    p = _run([dbin, "context", "ls", "--format", "{{json .}}"], timeout=8)
    if p.returncode != 0:
        return {"ok": False, "contexts": [], "error": p.stderr.strip()[:300]}
    items = []
    for row in _parse_json_lines(p.stdout):
        items.append({
            "name": row.get("Name") or "",
            "current": bool(row.get("Current")),
            "description": row.get("Description") or "",
            "endpoint": row.get("DockerEndpoint") or "",
        })
    return {"ok": True, "contexts": items}


def docker_use_context(name: str) -> Dict[str, Any]:
    dbin, engine = _docker_bin()
    if not dbin or engine != "docker":
        return {"ok": False, "error": "Docker CLI not available."}
    ctx = _validate(K8S_CONTEXT_RE, name, "docker context")
    p = _run([dbin, "context", "use", ctx], timeout=8)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:300]}
    return {"ok": True, "context": ctx}


def docker_containers(show_all: bool = True, include_stats: bool = True) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "containers": [], "error": "Docker is not installed."}
    argv = [dbin, "ps", "--no-trunc", "--format", "{{json .}}"]
    if show_all:
        argv.insert(2, "-a")
    p = _run(argv, timeout=12)
    if p.returncode != 0:
        return {"ok": False, "containers": [], "error": (p.stderr or p.stdout).strip()[:400]}

    stats_map: Dict[str, Dict[str, str]] = {}
    if include_stats:
        sp = _run([dbin, "stats", "--no-stream", "--format", "{{json .}}"], timeout=10)
        if sp.returncode == 0:
            for row in _parse_json_lines(sp.stdout):
                cid = str(row.get("ID") or "")[:12]
                if cid:
                    stats_map[cid] = {
                        "cpu": str(row.get("CPUPerc") or ""),
                        "mem": str(row.get("MemUsage") or ""),
                        "mem_pct": str(row.get("MemPerc") or ""),
                        "net": str(row.get("NetIO") or ""),
                    }

    containers = []
    for row in _parse_json_lines(p.stdout):
        full_id = str(row.get("ID") or "")
        short_id = full_id[:12]
        names = str(row.get("Names") or "").lstrip("/")
        state = str(row.get("State") or "").lower()
        status = str(row.get("Status") or "")
        if not state:
            state = "running" if status.lower().startswith("up") else "exited"
        st = stats_map.get(short_id, {})
        labels_raw = str(row.get("Labels") or "")
        compose_proj = ""
        for part in labels_raw.split(","):
            if part.startswith("com.docker.compose.project="):
                compose_proj = part.split("=", 1)[1]
                break
        containers.append({
            "id": short_id,
            "full_id": full_id,
            "name": names or short_id,
            "image": str(row.get("Image") or ""),
            "state": state,
            "status": status,
            "ports": str(row.get("Ports") or ""),
            "created": str(row.get("RunningFor") or row.get("CreatedAt") or ""),
            "compose_project": compose_proj,
            "cpu": st.get("cpu", ""),
            "mem": st.get("mem", ""),
            "mem_pct": st.get("mem_pct", ""),
            "net": st.get("net", ""),
        })
    return {"ok": True, "containers": containers}


def docker_container_action(cid: str, action: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    target = _validate(CONTAINER_RE, cid, "container")
    act = str(action or "").strip().lower()
    if act not in VALID_CONTAINER_ACTIONS:
        raise ValueError(f"Unsupported action '{act}'.")
    argv = [dbin, "rm", "-f", target] if act == "remove" else [dbin, act, target]
    p = _run(argv, timeout=30)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return {"ok": True, "container": target, "action": act, "output": p.stdout.strip()}


def docker_container_logs(cid: str, tail: int = 200, timestamps: bool = True) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    target = _validate(CONTAINER_RE, cid, "container")
    n = max(10, min(int(tail or 200), 2000))
    argv = [dbin, "logs", "--tail", str(n)]
    if timestamps:
        argv.append("-t")
    argv.append(target)
    p = _run(argv, timeout=15)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    combined = (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()
    return {"ok": True, "container": target, "logs": combined[-MAX_LOG_CHARS:]}


def docker_container_inspect(cid: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    target = _validate(CONTAINER_RE, cid, "container")
    p = _run([dbin, "inspect", target], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    try:
        arr = json.loads(p.stdout)
        obj = arr[0] if isinstance(arr, list) and arr else arr
        # Redact sensitive env values before returning to UI/AI
        if isinstance(obj, dict):
            cfg = obj.get("Config") or {}
            if isinstance(cfg.get("Env"), list):
                safe_env = []
                for item in cfg["Env"]:
                    if "=" in str(item):
                        k, v = str(item).split("=", 1)
                        if re.search(r"(pass|secret|token|key|pwd|auth)", k, re.I):
                            safe_env.append(f"{k}=••••••••")
                        else:
                            safe_env.append(f"{k}={v}")
                    else:
                        safe_env.append(str(item))
                cfg["Env"] = safe_env
        return {"ok": True, "container": target, "inspect": obj}
    except ValueError:
        return {"ok": True, "container": target, "inspect": p.stdout[:60000]}


def docker_container_exec(cid: str, command: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    target = _validate(CONTAINER_RE, cid, "container")
    cmd = str(command or "").strip()
    if not cmd:
        raise ValueError("Command is required.")
    try:
        argv_inner = shlex.split(cmd)
    except ValueError as exc:
        raise ValueError(f"Could not parse command: {exc}") from exc
    if not argv_inner:
        raise ValueError("Command is required.")
    p = _run([dbin, "exec", target, *argv_inner], timeout=30)
    return {
        "ok": p.returncode == 0,
        "exit_code": p.returncode,
        "stdout": p.stdout[-40000:],
        "stderr": p.stderr[-10000:],
        "error": "" if p.returncode == 0 else (p.stderr.strip() or f"Exited with code {p.returncode}")[:400],
    }


def docker_compose_projects(sites_list: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    prefix = _compose_prefix()
    projects: Dict[str, Dict[str, Any]] = {}
    if prefix:
        p = _run([*prefix, "ls", "-a", "--format", "json"], timeout=12)
        if p.returncode == 0 and p.stdout.strip():
            try:
                rows = json.loads(p.stdout)
                if isinstance(rows, list):
                    for r in rows:
                        if not isinstance(r, dict):
                            continue
                        name = str(r.get("Name") or "")
                        cfg_files = str(r.get("ConfigFiles") or "")
                        first_cfg = cfg_files.split(",")[0].strip() if cfg_files else ""
                        projects[name] = {
                            "name": name,
                            "status": str(r.get("Status") or ""),
                            "config_file": first_cfg,
                            "dir": str(Path(first_cfg).parent) if first_cfg else "",
                            "source": "docker",
                        }
            except ValueError:
                pass

    # Discover compose files in local Laravel Dev sites
    for s in sites_list or []:
        spath = s.get("path") or ""
        if not spath:
            continue
        root = Path(spath)
        if not root.is_dir():
            continue
        for fname in ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml"):
            cf = root / fname
            if cf.is_file():
                pname = str(s.get("name") or root.name)
                existing = next((v for v in projects.values() if v.get("dir") == str(root)), None)
                if existing:
                    existing["site"] = pname
                else:
                    projects[f"site:{pname}"] = {
                        "name": pname,
                        "status": "stopped",
                        "config_file": str(cf),
                        "dir": str(root),
                        "site": pname,
                        "source": "site",
                    }
                break

    return {"ok": True, "compose_available": bool(prefix), "projects": list(projects.values())}


def docker_compose_action(project_dir: str, action: str, project_name: str = "") -> Dict[str, Any]:
    prefix = _compose_prefix()
    if not prefix:
        return {"ok": False, "error": "Docker Compose is not available."}
    act = str(action or "").strip().lower()
    if act not in VALID_COMPOSE_ACTIONS:
        raise ValueError(f"Unsupported compose action '{act}'.")
    cwd_path = Path(project_dir or "").resolve()
    if not cwd_path.is_dir():
        raise ValueError("Compose project directory does not exist.")
    argv = list(prefix)
    if project_name:
        argv += ["-p", _validate(COMPOSE_PROJECT_RE, project_name, "project name")]
    if act == "up":
        argv += ["up", "-d"]
    elif act == "up_build":
        argv += ["up", "-d", "--build"]
    elif act == "down":
        argv += ["down"]
    elif act == "restart":
        argv += ["restart"]
    elif act == "pull":
        argv += ["pull"]
    elif act == "logs":
        argv += ["logs", "--tail", "200", "--no-color"]
    p = _run(argv, cwd=str(cwd_path), timeout=180 if act in ("up", "up_build", "pull") else 30)
    combined = (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()
    return {
        "ok": p.returncode == 0,
        "action": act,
        "output": combined[-MAX_LOG_CHARS:],
        "error": "" if p.returncode == 0 else (p.stderr.strip() or p.stdout.strip() or f"Exit {p.returncode}")[:400],
    }


def _validate_compose_file(file_path: str) -> Path:
    p = Path(file_path or "").resolve()
    if p.name not in ("compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml"):
        raise ValueError("Only compose.yml / docker-compose.yml files can be read or edited here.")
    if not p.is_file():
        raise ValueError(f"Compose file not found: {p}")
    return p


def docker_compose_read(file_path: str) -> Dict[str, Any]:
    p = _validate_compose_file(file_path)
    return {"ok": True, "path": str(p), "content": p.read_text(encoding="utf-8", errors="replace")}


def docker_compose_save(file_path: str, content: str) -> Dict[str, Any]:
    p = _validate_compose_file(file_path)
    backup = p.with_suffix(p.suffix + ".bak")
    backup.write_text(p.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    p.write_text(content or "", encoding="utf-8")
    return {"ok": True, "path": str(p), "backup": str(backup)}


def docker_images() -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "images": [], "error": "Docker is not installed."}
    p = _run([dbin, "images", "--format", "{{json .}}"], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "images": [], "error": (p.stderr or p.stdout).strip()[:400]}
    images = []
    for row in _parse_json_lines(p.stdout):
        images.append({
            "id": str(row.get("ID") or "")[:12],
            "repository": str(row.get("Repository") or "<none>"),
            "tag": str(row.get("Tag") or "<none>"),
            "size": str(row.get("Size") or ""),
            "created": str(row.get("CreatedSince") or row.get("CreatedAt") or ""),
        })
    return {"ok": True, "images": images}


def docker_image_pull(image_ref: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    ref = _validate(IMAGE_REF_RE, image_ref, "image reference")
    p = _run([dbin, "pull", ref], timeout=300)
    return {
        "ok": p.returncode == 0,
        "image": ref,
        "output": (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()[-10000:],
        "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400],
    }


def docker_image_remove(image_id: str, force: bool = False) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    ref = _validate(IMAGE_REF_RE, image_id, "image id")
    argv = [dbin, "rmi", "-f", ref] if force else [dbin, "rmi", ref]
    p = _run(argv, timeout=30)
    return {"ok": p.returncode == 0, "output": p.stdout.strip(), "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def docker_volumes() -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "volumes": [], "error": "Docker is not installed."}
    p = _run([dbin, "volume", "ls", "--format", "{{json .}}"], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "volumes": [], "error": (p.stderr or p.stdout).strip()[:400]}
    vols = [{"name": str(r.get("Name") or ""), "driver": str(r.get("Driver") or ""), "mountpoint": str(r.get("Mountpoint") or "")}
            for r in _parse_json_lines(p.stdout)]
    return {"ok": True, "volumes": vols}


def docker_volume_remove(name: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    vol = _validate(CONTAINER_RE, name, "volume name")
    p = _run([dbin, "volume", "rm", vol], timeout=20)
    return {"ok": p.returncode == 0, "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def docker_networks() -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "networks": [], "error": "Docker is not installed."}
    p = _run([dbin, "network", "ls", "--format", "{{json .}}"], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "networks": [], "error": (p.stderr or p.stdout).strip()[:400]}
    nets = [{"id": str(r.get("ID") or "")[:12], "name": str(r.get("Name") or ""), "driver": str(r.get("Driver") or ""),
             "scope": str(r.get("Scope") or "")} for r in _parse_json_lines(p.stdout)]
    return {"ok": True, "networks": nets}


def docker_network_remove(name: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    net = _validate(CONTAINER_RE, name, "network name")
    p = _run([dbin, "network", "rm", net], timeout=20)
    return {"ok": p.returncode == 0, "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def docker_prune(target: str) -> Dict[str, Any]:
    dbin, _ = _docker_bin()
    if not dbin:
        return {"ok": False, "error": "Docker is not installed."}
    t = str(target or "").strip().lower()
    if t not in VALID_PRUNE_TARGETS:
        raise ValueError(f"Unsupported prune target '{t}'.")
    cmd_map = {
        "containers": [dbin, "container", "prune", "-f"],
        "images": [dbin, "image", "prune", "-f"],
        "volumes": [dbin, "volume", "prune", "-f"],
        "networks": [dbin, "network", "prune", "-f"],
        "system": [dbin, "system", "prune", "-f"],
    }
    p = _run(cmd_map[t], timeout=60)
    return {
        "ok": p.returncode == 0,
        "output": p.stdout.strip()[-4000:],
        "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400],
    }


# ── Kubernetes (kubectl + helm) ──────────────────────────────────────────────

def _ns_flags(namespace: str) -> List[str]:
    ns = str(namespace or "default").strip()
    if ns in ("", "_all", "all", "*"):
        return ["--all-namespaces"]
    return ["-n", _validate(K8S_NAME_RE, ns, "namespace")]


def k8s_status() -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {
            "ok": True, "installed": False, "connected": False, "helm_installed": bool(_helm_bin()),
            "current_context": "", "contexts": [], "namespaces": [], "client_version": "", "server_version": "",
            "error": "kubectl is not installed on PATH.",
        }

    ctx_p = _run([kbin, "config", "current-context"], timeout=5)
    current_ctx = ctx_p.stdout.strip() if ctx_p.returncode == 0 else ""

    ctxs_p = _run([kbin, "config", "get-contexts", "-o", "name"], timeout=5)
    contexts = [ln.strip() for ln in ctxs_p.stdout.splitlines() if ln.strip()] if ctxs_p.returncode == 0 else []

    ver_p = _run([kbin, "version", "-o", "json"], timeout=8)
    client_v, server_v = "", ""
    connected = False
    if ver_p.stdout.strip():
        try:
            vd = json.loads(ver_p.stdout)
            client_v = (vd.get("clientVersion") or {}).get("gitVersion") or ""
            sv = vd.get("serverVersion") or {}
            server_v = sv.get("gitVersion") or ""
            connected = bool(server_v)
        except ValueError:
            pass

    namespaces: List[str] = []
    err = ""
    if connected:
        ns_p = _run([kbin, "get", "namespaces", "-o", "json"], timeout=10)
        if ns_p.returncode == 0:
            try:
                data = json.loads(ns_p.stdout)
                namespaces = [str((it.get("metadata") or {}).get("name") or "") for it in data.get("items") or []]
                namespaces = [n for n in namespaces if n]
            except ValueError:
                pass
    else:
        err = (ver_p.stderr.strip() or ("No active kubeconfig context." if not current_ctx else "Could not reach Kubernetes cluster."))[:400]

    return {
        "ok": True,
        "installed": True,
        "connected": connected,
        "helm_installed": bool(_helm_bin()),
        "current_context": current_ctx,
        "contexts": contexts,
        "namespaces": namespaces or (["default"] if connected else []),
        "client_version": client_v,
        "server_version": server_v,
        "error": err,
    }


def k8s_use_context(context: str) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ctx = _validate(K8S_CONTEXT_RE, context, "context")
    p = _run([kbin, "config", "use-context", ctx], timeout=8)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return {"ok": True, "context": ctx}


def k8s_nodes() -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "nodes": [], "error": "kubectl is not installed."}
    p = _run([kbin, "get", "nodes", "-o", "json"], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "nodes": [], "error": (p.stderr or p.stdout).strip()[:400]}
    nodes = []
    try:
        items = json.loads(p.stdout).get("items") or []
    except ValueError:
        items = []
    for it in items:
        meta = it.get("metadata") or {}
        st = it.get("status") or {}
        labels = meta.get("labels") or {}
        roles = [k.split("/", 1)[1] for k in labels if k.startswith("node-role.kubernetes.io/")]
        conds = st.get("conditions") or []
        ready = next((c.get("status") == "True" for c in conds if c.get("type") == "Ready"), False)
        cap = st.get("capacity") or {}
        info = st.get("nodeInfo") or {}
        nodes.append({
            "name": meta.get("name", ""),
            "ready": ready,
            "roles": roles or ["worker"],
            "version": info.get("kubeletVersion", ""),
            "os": info.get("osImage", ""),
            "cpu": cap.get("cpu", ""),
            "memory": cap.get("memory", ""),
            "created": meta.get("creationTimestamp", ""),
        })
    return {"ok": True, "nodes": nodes}


def k8s_events(namespace: str = "default", limit: int = 80) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "events": [], "error": "kubectl is not installed."}
    p = _run([kbin, "get", "events", *_ns_flags(namespace), "--sort-by=.lastTimestamp", "-o", "json"], timeout=12)
    if p.returncode != 0:
        return {"ok": False, "events": [], "error": (p.stderr or p.stdout).strip()[:400]}
    events = []
    try:
        items = json.loads(p.stdout).get("items") or []
    except ValueError:
        items = []
    for it in reversed(items[-max(10, min(int(limit or 80), 200)):]):
        meta = it.get("metadata") or {}
        inv = it.get("involvedObject") or {}
        events.append({
            "type": it.get("type", "Normal"),
            "reason": it.get("reason", ""),
            "message": it.get("message", ""),
            "object": f"{inv.get('kind', '')}/{inv.get('name', '')}".strip("/"),
            "namespace": meta.get("namespace", ""),
            "count": int(it.get("count") or 1),
            "last_seen": it.get("lastTimestamp") or meta.get("creationTimestamp") or "",
        })
    return {"ok": True, "events": events}


def _pod_summary(it: Dict[str, Any]) -> Dict[str, Any]:
    meta = it.get("metadata") or {}
    spec = it.get("spec") or {}
    st = it.get("status") or {}
    c_statuses = st.get("containerStatuses") or []
    ready_cnt = sum(1 for c in c_statuses if c.get("ready"))
    total_cnt = len(c_statuses) or len(spec.get("containers") or [])
    restarts = sum(int(c.get("restartCount") or 0) for c in c_statuses)
    reason = str(st.get("phase") or "Unknown")
    for c in c_statuses:
        state = c.get("state") or {}
        if "waiting" in state and state["waiting"].get("reason"):
            reason = str(state["waiting"]["reason"])
            break
        if "terminated" in state and state["terminated"].get("reason"):
            reason = str(state["terminated"]["reason"])
            break
    containers = [c.get("name", "") for c in (spec.get("containers") or []) if c.get("name")]
    return {
        "name": meta.get("name", ""),
        "namespace": meta.get("namespace", "default"),
        "phase": st.get("phase", ""),
        "status": reason,
        "ready": f"{ready_cnt}/{total_cnt}",
        "restarts": restarts,
        "node": spec.get("nodeName", ""),
        "ip": st.get("podIP", ""),
        "containers": containers,
        "created": meta.get("creationTimestamp", ""),
        "unhealthy": reason in ("CrashLoopBackOff", "ImagePullBackOff", "ErrImagePull", "OOMKilled", "Error", "Failed", "Pending", "CreateContainerConfigError"),
    }


def k8s_workloads(namespace: str = "default") -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "pods": [], "deployments": [], "statefulsets": [], "cronjobs": [], "error": "kubectl is not installed."}
    nsf = _ns_flags(namespace)
    p = _run([kbin, "get", "pods,deployments,statefulsets,cronjobs", *nsf, "-o", "json"], timeout=15)
    if p.returncode != 0:
        # Fallback to pods + deployments only (older clusters without batch/v1 cronjobs)
        p = _run([kbin, "get", "pods,deployments", *nsf, "-o", "json"], timeout=15)
        if p.returncode != 0:
            return {"ok": False, "pods": [], "deployments": [], "statefulsets": [], "cronjobs": [], "error": (p.stderr or p.stdout).strip()[:400]}

    pods, deps, sts_list, crons = [], [], [], []
    try:
        items = json.loads(p.stdout).get("items") or []
    except ValueError:
        items = []
    for it in items:
        kind = str(it.get("kind") or "")
        meta = it.get("metadata") or {}
        spec = it.get("spec") or {}
        st = it.get("status") or {}
        if kind == "Pod":
            pods.append(_pod_summary(it))
        elif kind == "Deployment":
            deps.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "replicas": int(spec.get("replicas") or 0),
                "ready": int(st.get("readyReplicas") or 0),
                "available": int(st.get("availableReplicas") or 0),
                "updated": int(st.get("updatedReplicas") or 0),
                "created": meta.get("creationTimestamp", ""),
            })
        elif kind == "StatefulSet":
            sts_list.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "replicas": int(spec.get("replicas") or 0),
                "ready": int(st.get("readyReplicas") or 0),
                "created": meta.get("creationTimestamp", ""),
            })
        elif kind == "CronJob":
            crons.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "schedule": spec.get("schedule", ""),
                "suspend": bool(spec.get("suspend", False)),
                "last_schedule": st.get("lastScheduleTime", ""),
            })
    return {"ok": True, "pods": pods, "deployments": deps, "statefulsets": sts_list, "cronjobs": crons}


def k8s_pod_logs(namespace: str, pod: str, container: str = "", tail: int = 200, previous: bool = False) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    pod_name = _validate(K8S_NAME_RE, pod, "pod name")
    n = max(10, min(int(tail or 200), 2000))
    argv = [kbin, "logs", "-n", ns, pod_name, f"--tail={n}", "--timestamps"]
    if container:
        argv += ["-c", _validate(K8S_NAME_RE, container, "container")]
    if previous:
        argv.append("--previous")
    p = _run(argv, timeout=15)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return {"ok": True, "pod": pod_name, "namespace": ns, "logs": p.stdout[-MAX_LOG_CHARS:]}


def k8s_describe(namespace: str, kind: str, name: str) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    k = str(kind or "").strip().lower()
    if k not in VALID_K8S_KINDS:
        raise ValueError(f"Unsupported resource kind '{k}'.")
    rname = _validate(K8S_NAME_RE, name, "resource name")
    argv = [kbin, "describe", k, rname]
    if k != "node":
        argv += ["-n", _validate(K8S_NAME_RE, namespace or "default", "namespace")]
    p = _run(argv, timeout=15)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return {"ok": True, "kind": k, "name": rname, "output": p.stdout[-MAX_LOG_CHARS:]}


def k8s_get_yaml(namespace: str, kind: str, name: str) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    k = str(kind or "").strip().lower()
    if k not in VALID_K8S_KINDS:
        raise ValueError(f"Unsupported resource kind '{k}'.")
    rname = _validate(K8S_NAME_RE, name, "resource name")
    argv = [kbin, "get", k, rname, "-o", "yaml"]
    if k != "node":
        argv += ["-n", _validate(K8S_NAME_RE, namespace or "default", "namespace")]
    p = _run(argv, timeout=15)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    return {"ok": True, "kind": k, "name": rname, "yaml": p.stdout[-MAX_LOG_CHARS:]}


def k8s_pod_exec(namespace: str, pod: str, command: str, container: str = "") -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    pod_name = _validate(K8S_NAME_RE, pod, "pod name")
    cmd = str(command or "").strip()
    if not cmd:
        raise ValueError("Command is required.")
    inner = shlex.split(cmd)
    if not inner:
        raise ValueError("Command is required.")
    argv = [kbin, "exec", "-n", ns, pod_name]
    if container:
        argv += ["-c", _validate(K8S_NAME_RE, container, "container")]
    argv += ["--", *inner]
    p = _run(argv, timeout=30)
    return {
        "ok": p.returncode == 0,
        "exit_code": p.returncode,
        "stdout": p.stdout[-40000:],
        "stderr": p.stderr[-10000:],
        "error": "" if p.returncode == 0 else (p.stderr.strip() or f"Exit {p.returncode}")[:400],
    }


def k8s_pod_delete(namespace: str, pod: str) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    pod_name = _validate(K8S_NAME_RE, pod, "pod name")
    p = _run([kbin, "delete", "pod", pod_name, "-n", ns], timeout=25)
    return {"ok": p.returncode == 0, "output": p.stdout.strip(), "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def k8s_deployment_scale(namespace: str, name: str, replicas: int) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    dep = _validate(K8S_NAME_RE, name, "deployment name")
    reps = max(0, min(int(replicas), 100))
    p = _run([kbin, "scale", "deployment", dep, "-n", ns, f"--replicas={reps}"], timeout=20)
    return {"ok": p.returncode == 0, "replicas": reps, "output": p.stdout.strip(), "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def k8s_deployment_rollout(namespace: str, name: str, action: str) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    dep = _validate(K8S_NAME_RE, name, "deployment name")
    act = str(action or "").strip().lower()
    if act not in VALID_ROLLOUT_ACTIONS:
        raise ValueError(f"Unsupported rollout action '{act}'.")
    p = _run([kbin, "rollout", act, f"deployment/{dep}", "-n", ns], timeout=30)
    return {"ok": p.returncode == 0, "output": p.stdout.strip(), "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400]}


def k8s_networking(namespace: str = "default") -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "services": [], "ingresses": [], "configmaps": [], "secrets": [], "error": "kubectl is not installed."}
    nsf = _ns_flags(namespace)
    p = _run([kbin, "get", "services,ingresses,configmaps,secrets", *nsf, "-o", "json"], timeout=15)
    if p.returncode != 0:
        return {"ok": False, "services": [], "ingresses": [], "configmaps": [], "secrets": [], "error": (p.stderr or p.stdout).strip()[:400]}

    services, ingresses, configmaps, secrets_list = [], [], [], []
    try:
        items = json.loads(p.stdout).get("items") or []
    except ValueError:
        items = []
    for it in items:
        kind = str(it.get("kind") or "")
        meta = it.get("metadata") or {}
        spec = it.get("spec") or {}
        if kind == "Service":
            ports = []
            for pt in spec.get("ports") or []:
                ports.append({"name": pt.get("name", ""), "port": pt.get("port"), "target": pt.get("targetPort"),
                              "node_port": pt.get("nodePort"), "protocol": pt.get("protocol", "TCP")})
            services.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "type": spec.get("type", "ClusterIP"),
                "cluster_ip": spec.get("clusterIP", ""),
                "ports": ports,
            })
        elif kind == "Ingress":
            hosts = [r.get("host", "") for r in (spec.get("rules") or []) if r.get("host")]
            tls = bool(spec.get("tls"))
            ingresses.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "class": spec.get("ingressClassName", ""),
                "hosts": hosts,
                "tls": tls,
            })
        elif kind == "ConfigMap":
            data = it.get("data") or {}
            configmaps.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "keys": list(data.keys()),
                "count": len(data),
            })
        elif kind == "Secret":
            data = it.get("data") or {}
            # Never return secret values in list calls!
            secrets_list.append({
                "name": meta.get("name", ""),
                "namespace": meta.get("namespace", "default"),
                "type": it.get("type", "Opaque"),
                "keys": list(data.keys()),
                "count": len(data),
            })
    return {"ok": True, "services": services, "ingresses": ingresses, "configmaps": configmaps, "secrets": secrets_list}


def k8s_secret_reveal(namespace: str, name: str, key: str) -> Dict[str, Any]:
    """Explicitly decodes a single Kubernetes Secret key on user request."""
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
    sname = _validate(K8S_NAME_RE, name, "secret name")
    p = _run([kbin, "get", "secret", sname, "-n", ns, "-o", "json"], timeout=10)
    if p.returncode != 0:
        return {"ok": False, "error": (p.stderr or p.stdout).strip()[:400]}
    try:
        data = json.loads(p.stdout).get("data") or {}
    except ValueError:
        return {"ok": False, "error": "Invalid JSON from kubectl."}
    if key not in data:
        return {"ok": False, "error": f"Key '{key}' not found in secret '{sname}'."}
    try:
        decoded = base64.b64decode(data[key]).decode("utf-8", errors="replace")
    except Exception:
        decoded = str(data[key])
    return {"ok": True, "name": sname, "key": key, "value": decoded}


def k8s_apply_yaml(namespace: str, yaml_text: str, dry_run: bool = False) -> Dict[str, Any]:
    kbin = _kubectl_bin()
    if not kbin:
        return {"ok": False, "error": "kubectl is not installed."}
    text = str(yaml_text or "").strip()
    if not text:
        raise ValueError("YAML manifest cannot be empty.")
    argv = [kbin, "apply", "-f", "-"]
    if namespace and namespace not in ("_all", "all", "*"):
        argv += ["-n", _validate(K8S_NAME_RE, namespace, "namespace")]
    if dry_run:
        argv.append("--dry-run=client")
    p = _run(argv, timeout=30, stdin_text=text)
    return {
        "ok": p.returncode == 0,
        "dry_run": dry_run,
        "output": (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()[:20000],
        "error": "" if p.returncode == 0 else (p.stderr or p.stdout).strip()[:400],
    }


def k8s_helm_releases(namespace: str = "default") -> Dict[str, Any]:
    hbin = _helm_bin()
    if not hbin:
        return {"ok": True, "installed": False, "releases": []}
    nsf = ["--all-namespaces"] if namespace in ("", "_all", "all", "*") else ["-n", _validate(K8S_NAME_RE, namespace, "namespace")]
    p = _run([hbin, "list", *nsf, "-o", "json"], timeout=15)
    if p.returncode != 0:
        return {"ok": False, "installed": True, "releases": [], "error": (p.stderr or p.stdout).strip()[:400]}
    try:
        releases = json.loads(p.stdout)
        if not isinstance(releases, list):
            releases = []
    except ValueError:
        releases = []
    return {"ok": True, "installed": True, "releases": releases}


class PortForwardManager:
    """Manages local `kubectl port-forward` background processes cleanly."""

    def __init__(self):
        self._lock = threading.Lock()
        self._forwards: Dict[str, Dict[str, Any]] = {}

    def list_forwards(self) -> List[Dict[str, Any]]:
        out = []
        with self._lock:
            dead = []
            for fid, item in self._forwards.items():
                proc = item["proc"]
                alive = proc.poll() is None
                if not alive:
                    dead.append(fid)
                    continue
                out.append({
                    "id": fid,
                    "namespace": item["namespace"],
                    "target": item["target"],
                    "local_port": item["local_port"],
                    "remote_port": item["remote_port"],
                    "url": f"http://127.0.0.1:{item['local_port']}",
                    "started_at": item["started_at"],
                })
            for fid in dead:
                self._forwards.pop(fid, None)
        return out

    def start_forward(self, namespace: str, kind: str, name: str, local_port: int, remote_port: int) -> Dict[str, Any]:
        kbin = _kubectl_bin()
        if not kbin:
            return {"ok": False, "error": "kubectl is not installed."}
        ns = _validate(K8S_NAME_RE, namespace or "default", "namespace")
        k = str(kind or "service").strip().lower()
        if k not in ("service", "svc", "pod", "deployment"):
            raise ValueError("Port-forward supports service, pod, or deployment.")
        rname = _validate(K8S_NAME_RE, name, "target name")
        lp = int(local_port)
        rp = int(remote_port)
        if not (1024 <= lp <= 65535 and 1 <= rp <= 65535):
            raise ValueError("Local port must be 1024-65535 and remote port 1-65535.")

        target = f"{k}/{rname}"
        argv = [kbin, "port-forward", "-n", ns, "--address", "127.0.0.1", target, f"{lp}:{rp}"]
        kwargs: Dict[str, Any] = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "text": True,
        }
        if IS_WINDOWS:
            kwargs["creationflags"] = NO_WINDOW
        else:
            kwargs["start_new_session"] = True
        proc = subprocess.Popen(argv, **kwargs)
        time.sleep(0.45)
        if proc.poll() is not None:
            err = (proc.stderr.read() if proc.stderr else "").strip() or (proc.stdout.read() if proc.stdout else "").strip()
            return {"ok": False, "error": err[:400] or f"port-forward exited with code {proc.returncode}"}

        fid = uuid.uuid4().hex[:10]
        with self._lock:
            self._forwards[fid] = {
                "proc": proc, "namespace": ns, "target": target,
                "local_port": lp, "remote_port": rp, "started_at": time.time(),
            }
        return {"ok": True, "id": fid, "url": f"http://127.0.0.1:{lp}", "target": target, "namespace": ns, "local_port": lp, "remote_port": rp}

    def stop_forward(self, fid: str) -> Dict[str, Any]:
        with self._lock:
            item = self._forwards.pop(fid, None)
        if not item:
            return {"ok": False, "error": "Port-forward not found."}
        self._kill_proc(item["proc"])
        return {"ok": True, "stopped": fid}

    def stop_all(self) -> None:
        with self._lock:
            items = list(self._forwards.values())
            self._forwards.clear()
        for item in items:
            self._kill_proc(item["proc"])

    @staticmethod
    def _kill_proc(proc: subprocess.Popen) -> None:
        try:
            if proc.poll() is None:
                if not IS_WINDOWS:
                    os.killpg(proc.pid, 15)
                else:
                    proc.terminate()
                proc.wait(timeout=2)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


# ── AI Crash Diagnostic Context Helpers ──────────────────────────────────────

def build_container_crash_context(cid: str) -> Dict[str, Any]:
    logs = docker_container_logs(cid, tail=150, timestamps=True)
    insp = docker_container_inspect(cid)
    state_info = {}
    if insp.get("ok") and isinstance(insp.get("inspect"), dict):
        obj = insp["inspect"]
        state_info = {
            "name": obj.get("Name", ""),
            "image": (obj.get("Config") or {}).get("Image", ""),
            "cmd": (obj.get("Config") or {}).get("Cmd"),
            "entrypoint": (obj.get("Config") or {}).get("Entrypoint"),
            "state": obj.get("State", {}),
            "restart_count": obj.get("RestartCount", 0),
        }
    return {
        "container": cid,
        "state": state_info,
        "logs": (logs.get("logs") or "")[-12000:],
    }


def build_pod_crash_context(namespace: str, pod: str) -> Dict[str, Any]:
    desc = k8s_describe(namespace, "pod", pod)
    prev = k8s_pod_logs(namespace, pod, tail=120, previous=True)
    curr = k8s_pod_logs(namespace, pod, tail=120, previous=False)
    ev = k8s_events(namespace, limit=30)
    pod_events = [e for e in (ev.get("events") or []) if pod in str(e.get("object") or "")][:15]
    return {
        "namespace": namespace,
        "pod": pod,
        "describe": (desc.get("output") or "")[-10000:],
        "previous_logs": (prev.get("logs") or "")[-8000:] if prev.get("ok") else "",
        "current_logs": (curr.get("logs") or "")[-8000:] if curr.get("ok") else "",
        "events": pod_events,
    }
