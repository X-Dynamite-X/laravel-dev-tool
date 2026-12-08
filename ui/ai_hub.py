"""Contextual AI Hub Engine for GitHub, Cloudflare, and Docker/Kubernetes.

Unifies:
  - Native platform assistants:
      * GitHub Copilot CLI via official ACP (`copilot --acp`) + GitHub Official Remote MCP
      * Cloudflare Workers AI (`/accounts/{id}/ai/v1/chat/completions`) via connected CF account
  - Settings AI providers (Ollama, Anthropic, OpenAI, Gemini, OpenRouter, Groq, DeepSeek, Mistral, Custom)
  - Live read-only domain tools (GitHub Actions logs/PR/Issue/Files/CI-CD, Cloudflare DNS/SSL/WAF/Analytics/D1/Tunnels,
    Docker containers/logs & K8s pod diagnostics)
  - External MCP Hub servers bound to each scope (`github`, `cloudflare`, `containers`)
  - Explicit user-confirmed write action execution (`execute_confirmed_action`)
  - Atomic per-scope conversation persistence in `<config>/ai_hub/<scope>/<key>/<id>.json`
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    import acp_client
    import ai_assistant
    import containers as containers_mod
    import mcp_client as mcp_client_mod
    import studio_agent
    import studio_permissions
    from osutil import config_dir, private_dir, private_file
except ImportError:
    from ui import acp_client, ai_assistant, containers as containers_mod, mcp_client as mcp_client_mod
    from ui import studio_agent, studio_permissions
    from ui.osutil import config_dir, private_dir, private_file

VALID_SCOPES = ("github", "cloudflare", "containers")
KEY_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
ID_RE = re.compile(r"^[a-f0-9]{12}$")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
ERROR_LINE_RE = re.compile(
    r"##\[error\]|\berror\b[:\s]|\bfatal\b[:\s]|\bfailed\b|exception|traceback|syntaxerror|exit code [1-9]|"
    r"npm err!|composer.*failed|phpunit|pest.*fail|command failed|permission denied|not found|timed out",
    re.I,
)
MAX_TOOL_ROUNDS = 6


# ── Conversation persistence ─────────────────────────────────────────────────

def _hub_root() -> Path:
    return Path(os.environ.get("LARAVEL_DEV_AI_HUB_DIR") or (config_dir() / "ai_hub"))


def _safe_key(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", (raw or "default").strip()).strip("_") or "default"
    return cleaned[:120]


def _conv_dir(scope: str, ctx_key: str) -> Path:
    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid AI Hub scope '{scope}'.")
    key = _safe_key(ctx_key)
    return _hub_root() / scope / key


def _conv_file(scope: str, ctx_key: str, conv_id: str) -> Path:
    if not ID_RE.fullmatch(conv_id or ""):
        raise ValueError("Invalid conversation id.")
    return _conv_dir(scope, ctx_key) / f"{conv_id}.json"


def _write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    private_dir(path.parent)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    private_file(tmp)
    tmp.replace(path)


def create_conversation(scope: str, ctx_key: str, engine: str = "auto", title: str = "") -> Dict[str, Any]:
    now = time.time()
    conv = {
        "id": uuid.uuid4().hex[:12],
        "scope": scope,
        "context_key": _safe_key(ctx_key),
        "title": title or "New chat",
        "engine": engine,
        "session_id": "",
        "created_at": now,
        "updated_at": now,
        "messages": [],
    }
    _write_json(_conv_file(scope, ctx_key, conv["id"]), conv)
    return conv


def get_conversation(scope: str, ctx_key: str, conv_id: str) -> Dict[str, Any]:
    p = _conv_file(scope, ctx_key, conv_id)
    if not p.is_file():
        raise ValueError("Conversation not found.")
    return json.loads(p.read_text(encoding="utf-8"))


def list_conversations(scope: str, ctx_key: str) -> List[Dict[str, Any]]:
    d = _conv_dir(scope, ctx_key)
    out = []
    if d.is_dir():
        for f in d.glob("*.json"):
            try:
                c = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append({
                "id": c.get("id"),
                "title": c.get("title") or "Chat",
                "engine": c.get("engine") or "",
                "updated_at": c.get("updated_at") or 0,
                "messages": len(c.get("messages") or []),
            })
    return sorted(out, key=lambda x: x["updated_at"], reverse=True)


def append_conversation(scope: str, ctx_key: str, conv_id: str, messages: List[Dict[str, Any]], **meta: Any) -> Dict[str, Any]:
    conv = get_conversation(scope, ctx_key, conv_id)
    now = time.time()
    for m in messages:
        entry = {"role": m.get("role", "user"), "text": str(m.get("text") or "")[:180_000], "ts": now}
        for k in ("engine", "model", "activity", "error", "duration", "actions"):
            if m.get(k):
                entry[k] = m[k]
        conv["messages"].append(entry)
    conv["messages"] = conv["messages"][-200:]
    if conv.get("title") in ("", "New chat"):
        first = next((m["text"] for m in conv["messages"] if m["role"] == "user"), "")
        line = " ".join(first.split())
        conv["title"] = (line[:58] + "…") if len(line) > 58 else (line or "Chat")
    for k, v in meta.items():
        if v is not None:
            conv[k] = v
    conv["updated_at"] = now
    _write_json(_conv_file(scope, ctx_key, conv_id), conv)
    return conv


def delete_conversation(scope: str, ctx_key: str, conv_id: str) -> bool:
    p = _conv_file(scope, ctx_key, conv_id)
    if p.is_file():
        p.unlink()
        return True
    return False


# ── Engine discovery ─────────────────────────────────────────────────────────

def available_engines(ai_settings, cf_client=None, gh_client=None, mcp_client=None) -> Dict[str, Any]:
    pub = ai_settings.public() if ai_settings else {"provider": "ollama", "ready": True, "model": ""}
    copilot_bin = shutil.which("copilot")
    gh_creds = gh_client.load_credentials() if gh_client else {}
    cf_cfg = cf_client.workers_ai_config() if cf_client else {"ok": False}

    def _scope_mcp_count(sc: str) -> int:
        if mcp_client is None:
            return 0
        return len(mcp_client.enabled_servers_for_scope(sc))

    return {
        "ok": True,
        "copilot_acp": {
            "id": "copilot_acp",
            "label": "GitHub Copilot (ACP)",
            "installed": bool(copilot_bin),
            "path": copilot_bin or "",
            "gh_connected": bool(gh_creds.get("token")),
            "install_hint": "npm install -g @github/copilot && copilot",
        },
        "cloudflare_ai": {
            "id": "cloudflare_ai",
            "label": "Cloudflare Workers AI",
            "ready": bool(cf_cfg.get("ok")),
            "account_id": cf_cfg.get("account_id", ""),
            "default_model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            "error": "" if cf_cfg.get("ok") else cf_cfg.get("error", ""),
        },
        "settings_ai": {
            "id": "settings_ai",
            "label": f"{ai_assistant.provider_label(pub.get('provider') or 'ollama')} (Settings AI)",
            "provider": pub.get("provider") or "ollama",
            "model": pub.get("model") or pub.get("default_model") or "",
            "ready": bool(pub.get("ready")),
        },
        "mcp_counts": {
            "github": _scope_mcp_count("github"),
            "cloudflare": _scope_mcp_count("cloudflare"),
            "containers": _scope_mcp_count("containers"),
            "studio": _scope_mcp_count("studio"),
        },
    }


# ── Smart Log Extraction & GitHub CI/CD Failure Context ──────────────────────

def extract_log_errors(raw_logs: str, max_chars: int = 10000) -> Dict[str, Any]:
    """Strips ANSI escape sequences and extracts error excerpts + tail from CI/CD raw logs."""
    cleaned = ANSI_RE.sub("", raw_logs or "")
    lines = cleaned.splitlines()
    if not lines:
        return {"highlights": [], "tail": "", "total_lines": 0}

    hit_indices: List[int] = []
    for idx, ln in enumerate(lines):
        if ERROR_LINE_RE.search(ln):
            hit_indices.append(idx)

    # Expand 2 lines before and 3 lines after each error hit, merging overlapping windows
    windows: List[Tuple[int, int]] = []
    for idx in hit_indices[-25:]:
        lo, hi = max(0, idx - 2), min(len(lines), idx + 4)
        if windows and lo <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(windows[-1][1], hi))
        else:
            windows.append((lo, hi))

    highlights: List[str] = []
    budget = max_chars // 2
    used = 0
    for lo, hi in windows:
        snippet = "\n".join(f"L{i + 1}: {lines[i]}" for i in range(lo, hi))
        if used + len(snippet) > budget:
            break
        highlights.append(snippet)
        used += len(snippet)

    tail = "\n".join(lines[-120:])[-(max_chars - used):]
    return {"highlights": highlights, "tail": tail, "total_lines": len(lines)}


def build_gh_run_failure_report(gh_client, owner: str, repo: str, run_id: int, job_id: Optional[int] = None) -> Dict[str, Any]:
    """Collects complete, secret-safe failure context for a GitHub Actions workflow run."""
    jobs_res = gh_client.list_workflow_jobs(owner, repo, int(run_id))
    if not jobs_res.get("ok"):
        return {"ok": False, "error": jobs_res.get("error") or "Could not fetch workflow jobs."}

    jobs = jobs_res.get("jobs") or []
    target_jobs = []
    if job_id:
        target_jobs = [j for j in jobs if int(j.get("id") or 0) == int(job_id)]
    if not target_jobs:
        target_jobs = [j for j in jobs if j.get("conclusion") in ("failure", "timed_out", "cancelled")]
    if not target_jobs:
        target_jobs = jobs[:2]

    job_reports = []
    head_sha = ""
    for job in target_jobs[:3]:
        jid = int(job.get("id") or 0)
        head_sha = head_sha or str(job.get("head_sha") or "")
        failed_steps = [
            {"number": s.get("number"), "name": s.get("name"), "conclusion": s.get("conclusion"), "status": s.get("status")}
            for s in (job.get("steps") or [])
            if s.get("conclusion") not in ("success", "skipped", None)
        ]
        log_res = gh_client.get_job_logs(owner, repo, jid)
        raw_log = log_res.get("text") or log_res.get("logs") or ""
        extracted = extract_log_errors(raw_log) if log_res.get("ok") else {"highlights": [], "tail": "", "total_lines": 0}
        job_reports.append({
            "id": jid,
            "name": job.get("name"),
            "conclusion": job.get("conclusion") or job.get("status"),
            "runner": job.get("runner_name", ""),
            "failed_steps": failed_steps,
            "error_excerpts": extracted["highlights"],
            "log_tail": extracted["tail"],
            "log_error": "" if log_res.get("ok") else (log_res.get("error") or "Logs unavailable"),
        })

    # Fetch workflow files & secret/var NAMES (never values!)
    workflows_info = []
    try:
        insp = gh_client.inspect_repo_cicd(owner, repo)
        if insp.get("ok"):
            for wf in (insp.get("workflows") or [])[:3]:
                wpath = wf.get("path") or ""
                if wpath:
                    fres = gh_client.get_repo_contents(owner, repo, wpath)
                    if fres.get("ok") and fres.get("kind") == "file" and not fres.get("is_binary"):
                        workflows_info.append({"path": wpath, "name": wf.get("name"), "content": (fres.get("content") or "")[:6000]})
    except Exception:
        pass

    secret_names: List[str] = []
    var_names: List[str] = []
    try:
        sres = gh_client.list_repo_secrets(owner, repo)
        if sres.get("ok"):
            secret_names = [s.get("name", "") for s in (sres.get("secrets") or []) if s.get("name")]
        vres = gh_client.list_repo_variables(owner, repo)
        if vres.get("ok"):
            var_names = [v.get("name", "") for v in (vres.get("variables") or []) if v.get("name")]
    except Exception:
        pass

    commit_summary = None
    if head_sha:
        try:
            cres = gh_client.get_commit_detail(owner, repo, head_sha)
            if cres.get("ok") and cres.get("commit"):
                c = cres["commit"]
                commit_summary = {
                    "sha": c.get("short_sha") or head_sha[:7],
                    "headline": c.get("headline", ""),
                    "author": c.get("author_name", ""),
                    "files": [f.get("filename") for f in (c.get("files") or [])[:20]],
                }
        except Exception:
            pass

    return {
        "ok": True,
        "owner": owner,
        "repo": repo,
        "run_id": int(run_id),
        "jobs": job_reports,
        "workflows": workflows_info,
        "configured_secret_names": secret_names,
        "configured_variable_names": var_names,
        "commit": commit_summary,
    }


# ── Domain Read-Only Tools Registry ──────────────────────────────────────────

def _build_domain_tools(
    scope: str,
    gh_client=None,
    cf_client=None,
    mcp_client=None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Callable[[Dict[str, Any]], Any]], Dict[str, Dict[str, Any]]]:
    """Returns (tool_definitions, builtin_handlers, mcp_meta_registry)."""
    defs: List[Dict[str, Any]] = []
    handlers: Dict[str, Callable[[Dict[str, Any]], Any]] = {}
    mcp_meta: Dict[str, Dict[str, Any]] = {}

    def add(name: str, desc: str, props: Dict[str, Any], req: List[str], fn: Callable[[Dict[str, Any]], Any]):
        defs.append({"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": req}})
        handlers[name] = fn

    if scope == "github" and gh_client is not None:
        add("gh_get_run_failure_report",
            "Fetch jobs, failed steps, ANSI-cleaned error logs, workflow YAML, commit files, and configured secret/variable names (no values) for a GitHub Actions run.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "run_id": {"type": "integer"}, "job_id": {"type": "integer"}},
            ["owner", "repo", "run_id"],
            lambda a: build_gh_run_failure_report(gh_client, a["owner"], a["repo"], int(a["run_id"]), a.get("job_id")))
        add("gh_list_workflow_runs",
            "List recent GitHub Actions workflow runs for a repository.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "limit": {"type": "integer"}},
            ["owner", "repo"],
            lambda a: gh_client.list_workflow_runs(a["owner"], a["repo"], per_page=max(1, min(int(a.get("limit") or 15), 40))))
        add("gh_read_file",
            "Read a text file from a GitHub repository (e.g. .github/workflows/ci.yml, composer.json, Dockerfile).",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "path": {"type": "string"}, "ref": {"type": "string"}},
            ["owner", "repo", "path"],
            lambda a: _safe_gh_file(gh_client, a["owner"], a["repo"], a["path"], a.get("ref") or ""))
        add("gh_list_repo_tree",
            "List file paths in a GitHub repository (first 150 entries).",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "ref": {"type": "string"}},
            ["owner", "repo"],
            lambda a: _safe_gh_tree(gh_client, a["owner"], a["repo"], a.get("ref") or "main"))
        add("gh_get_pr_context",
            "Get full details, changed files/patches, commits, checks, and comments for a Pull Request.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "pull_number": {"type": "integer"}},
            ["owner", "repo", "pull_number"],
            lambda a: _safe_gh_pr(gh_client, a["owner"], a["repo"], int(a["pull_number"])))
        add("gh_get_issue_context",
            "Get issue body, labels, and discussion comments for a GitHub Issue.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "issue_number": {"type": "integer"}},
            ["owner", "repo", "issue_number"],
            lambda a: _safe_gh_issue(gh_client, a["owner"], a["repo"], int(a["issue_number"])))
        add("gh_list_security_alerts",
            "List open Dependabot security alerts for a repository.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}},
            ["owner", "repo"],
            lambda a: gh_client.list_dependabot_alerts(a["owner"], a["repo"]))
        add("gh_list_cicd_keys",
            "List configured GitHub Actions Environments, Secret names (values are never exposed), and plain Variable names.",
            {"owner": {"type": "string"}, "repo": {"type": "string"}, "env": {"type": "string"}},
            ["owner", "repo"],
            lambda a: _safe_gh_cicd_keys(gh_client, a["owner"], a["repo"], a.get("env") or ""))

    elif scope == "cloudflare" and cf_client is not None:
        add("cf_list_zones", "List Cloudflare domains/zones in the active account.", {}, [], lambda _a: cf_client.list_zones())
        add("cf_get_zone_summary", "Get zone details, nameservers, status, and plan.",
            {"zone_id": {"type": "string"}}, ["zone_id"], lambda a: cf_client.get_zone_details(a["zone_id"]))
        add("cf_get_analytics", "Get Cloudflare HTTP traffic, cache ratio, bandwidth, and threat analytics.",
            {"zone_id": {"type": "string"}, "days": {"type": "integer"}}, ["zone_id"],
            lambda a: cf_client.get_zone_analytics(a["zone_id"], days=max(1, min(int(a.get("days") or 7), 30))))
        add("cf_list_dns_records", "List all DNS records (A, AAAA, CNAME, MX, TXT, proxied status, TTL) for a zone.",
            {"zone_id": {"type": "string"}}, ["zone_id"], lambda a: cf_client.list_dns_records(a["zone_id"]))
        add("cf_get_edge_ssl", "Get SSL/TLS mode, Universal SSL, certificate packs, Dev Mode, and Edge speed/cache settings.",
            {"zone_id": {"type": "string"}}, ["zone_id"],
            lambda a: {
                "settings": cf_client.get_zone_settings_bundle(a["zone_id"]),
                "universal_ssl": cf_client.get_universal_ssl(a["zone_id"]),
                "dev_mode": cf_client.get_dev_mode(a["zone_id"]),
            })
        add("cf_get_security_rules", "Get Security Level, Bot Fight Mode, IP Access Rules, WAF Custom Rules, and Page Rules.",
            {"zone_id": {"type": "string"}}, ["zone_id"],
            lambda a: {
                "security_level": cf_client.get_security_level(a["zone_id"]),
                "bot_management": cf_client.get_bot_management(a["zone_id"]),
                "waf_rules": cf_client.get_waf_custom_rules(a["zone_id"]),
                "ip_rules": cf_client.list_ip_access_rules(a["zone_id"]),
                "page_rules": cf_client.list_page_rules(a["zone_id"]),
            })
        add("cf_list_compute", "List Workers scripts, Worker routes (for zone_id), and Pages projects.",
            {"zone_id": {"type": "string"}}, [],
            lambda a: {
                "workers": cf_client.list_workers_scripts(),
                "routes": cf_client.list_worker_routes(a["zone_id"]) if a.get("zone_id") else {},
                "pages": cf_client.list_pages_projects(),
            })
        add("cf_list_storage", "List Cloudflare R2 buckets, KV namespaces, and D1 databases.", {}, [],
            lambda _a: {"r2": cf_client.list_r2_buckets(), "kv": cf_client.list_kv_namespaces(), "d1": cf_client.list_d1_databases()})
        add("cf_list_tunnels", "List Cloudflare Zero Trust Tunnels.", {}, [], lambda _a: cf_client.list_account_tunnels())
        add("cf_get_email_routing", "Get Cloudflare Email Routing status and rules for a zone.",
            {"zone_id": {"type": "string"}}, ["zone_id"],
            lambda a: {"status": cf_client.get_email_routing_status(a["zone_id"]), "rules": cf_client.list_email_routing_rules(a["zone_id"])})

    elif scope == "containers":
        add("dk_docker_overview", "Get Docker daemon status, containers list, images, and Compose stacks.", {}, [],
            lambda _a: {"status": containers_mod.docker_status(), "containers": containers_mod.docker_containers(show_all=True, include_stats=False)})
        add("dk_container_diagnostics", "Inspect a Docker container's state, exit code, and recent logs.",
            {"container": {"type": "string"}}, ["container"],
            lambda a: containers_mod.build_container_crash_context(a["container"]))
        add("dk_k8s_overview", "Get Kubernetes cluster status, active context, nodes, and workloads in a namespace.",
            {"namespace": {"type": "string"}}, [],
            lambda a: {"status": containers_mod.k8s_status(), "workloads": containers_mod.k8s_workloads(a.get("namespace") or "default")})
        add("dk_k8s_pod_diagnostics", "Get full Kubernetes Pod diagnostics: kubectl describe, current & previous crashed logs, and recent events.",
            {"namespace": {"type": "string"}, "pod": {"type": "string"}}, ["pod"],
            lambda a: containers_mod.build_pod_crash_context(a.get("namespace") or "default", a["pod"]))
        add("dk_k8s_events", "List recent Kubernetes events (including Warnings) in a namespace.",
            {"namespace": {"type": "string"}}, [],
            lambda a: containers_mod.k8s_events(a.get("namespace") or "default"))

    # Add external MCP Hub servers bound to this scope
    if mcp_client is not None:
        for ext in mcp_client.tools_for_scope(scope):
            fname = ext["full_name"]
            if fname in handlers or fname in mcp_meta:
                continue
            defs.append({
                "name": fname,
                "description": ext.get("description") or "",
                "parameters": ext.get("inputSchema") or {"type": "object", "properties": {}},
            })
            mcp_meta[fname] = ext

    return defs, handlers, mcp_meta


def _safe_gh_file(gh, owner: str, repo: str, path: str, ref: str = "") -> Dict[str, Any]:
    res = gh.get_repo_contents(owner, repo, path, ref=ref)
    if res.get("ok") and res.get("kind") == "file" and isinstance(res.get("content"), str):
        res = {**res, "content": res["content"][:14000]}
    return res


def _safe_gh_tree(gh, owner: str, repo: str, ref: str = "main") -> Dict[str, Any]:
    res = gh.get_repo_tree(owner, repo, ref=ref)
    if res.get("ok"):
        res = {**res, "tree": [t.get("path") for t in (res.get("tree") or [])[:150]]}
    return res


def _safe_gh_pr(gh, owner: str, repo: str, num: int) -> Dict[str, Any]:
    det = gh.get_pull_detail(owner, repo, num)
    files = gh.list_pull_files(owner, repo, num)
    cmts = gh.list_pull_commits(owner, repo, num)
    pr = det.get("pull") if det.get("ok") else {}
    checks = gh.list_check_runs(owner, repo, pr.get("head_sha") or "") if pr.get("head_sha") else {}
    trimmed_files = []
    for f in (files.get("files") or [])[:20]:
        trimmed_files.append({
            "filename": f.get("filename"), "status": f.get("status"),
            "additions": f.get("additions"), "deletions": f.get("deletions"),
            "patch": (f.get("patch") or "")[:2500],
        })
    return {"ok": det.get("ok", False), "pull": pr, "files": trimmed_files,
            "commits": (cmts.get("commits") or [])[:20], "checks": (checks.get("check_runs") or [])[:20]}


def _safe_gh_issue(gh, owner: str, repo: str, num: int) -> Dict[str, Any]:
    det = gh.get_issue_detail(owner, repo, num)
    cmts = gh.list_issue_comments(owner, repo, num)
    return {"ok": det.get("ok", False), "issue": det.get("issue"), "comments": (cmts.get("comments") or [])[-15:]}


def _safe_gh_cicd_keys(gh, owner: str, repo: str, env: str = "") -> Dict[str, Any]:
    envs = gh.list_environments(owner, repo)
    secs = gh.list_repo_secrets(owner, repo, env_name=env)
    vars_ = gh.list_repo_variables(owner, repo, env_name=env)
    return {
        "ok": True,
        "environments": [e.get("name") for e in (envs.get("environments") or [])],
        "secret_names": [s.get("name") for s in (secs.get("secrets") or [])],
        "variables": [{"name": v.get("name"), "value": (v.get("value") or "")[:120]} for v in (vars_.get("variables") or [])],
    }


# ── System Prompt & Context Framing ──────────────────────────────────────────

def _system_prompt(scope: str, context: Dict[str, Any], lang: str = "en") -> str:
    lang_note = (
        "Respond in clear, natural Arabic (العربية) while keeping technical terms, commands, YAML keys, and code in English."
        if lang == "ar" else "Respond concisely and clearly in English."
    )
    ctx_json = json.dumps(context or {}, ensure_ascii=False, default=str)[:8000]
    if scope == "github":
        return (
            "You are an expert GitHub Copilot & DevOps/CI-CD Engineer integrated inside Laravel Dev Tool's GitHub Hub.\n"
            f"{lang_note}\n"
            "You have live read-only GitHub tools (and any connected MCP tools) to inspect workflow runs, failed job logs, "
            "workflow YAML files, PR diffs, Issues, repository files, Dependabot alerts, and secret/variable names.\n"
            "When diagnosing CI/CD or Actions failures, ALWAYS structure your answer clearly:\n"
            "1. **Root Cause Summary** (exact failing job/step and why it failed)\n"
            "2. **Evidence** (the exact error line / file / missing secret)\n"
            "3. **Recommended Fix** (exact YAML, code patch, or configuration change in fenced code blocks)\n"
            "Never invent logs or file contents—call the tools when you need more details.\n\n"
            f"Current GitHub UI Context:\n{ctx_json}"
        )
    if scope == "cloudflare":
        return (
            "You are an expert Cloudflare Platform & Edge Security Architect integrated inside Laravel Dev Tool's Cloudflare Hub.\n"
            f"{lang_note}\n"
            "You have live read-only Cloudflare tools (and any connected MCP tools) covering Zones, GraphQL Analytics, DNS Records, "
            "SSL/TLS & Edge settings, WAF/IP/Page Rules, Workers, Pages, R2, KV, D1, Zero Trust Tunnels, and Email Routing.\n"
            "When generating a Cloudflare WAF expression, put the pure Wirefilter expression in a fenced ```waf block so the user can insert it with 1 click.\n"
            "When generating a D1 SQL query, put the SQL in a fenced ```sql block so the user can insert it directly into the D1 query editor.\n\n"
            f"Current Cloudflare UI Context:\n{ctx_json}"
        )
    return (
        "You are a Senior Docker & Kubernetes SRE integrated inside Laravel Dev Tool's Docker & Kubernetes Hub.\n"
        f"{lang_note}\n"
        "You have live read-only Docker and Kubernetes diagnostic tools (and any connected MCP tools) covering containers, "
        "Compose stacks, images, Pods, Deployments, CrashLoopBackOff/OOMKilled logs (`--previous`), `kubectl describe`, and cluster events.\n"
        "Give exact root causes, safe commands, and clean Dockerfile / compose.yml / K8s YAML fixes.\n\n"
        f"Current Docker & K8s UI Context:\n{ctx_json}"
    )


# ── Execution Runner ─────────────────────────────────────────────────────────

def run_ai_hub_turn(
    scope: str,
    context_key: str,
    prompt: str,
    context: Optional[Dict[str, Any]] = None,
    engine: str = "auto",
    model: str = "",
    effort: str = "",
    lang: str = "en",
    conversation: Optional[Dict[str, Any]] = None,
    ai_settings=None,
    gh_client=None,
    cf_client=None,
    mcp_client=None,
    on_delta=None,
    on_activity=None,
    cancel=None,
    ask_permission=None,
    always_allowed=None,
) -> Dict[str, Any]:
    """Runs one streaming contextual AI turn for GitHub, Cloudflare, or Docker & K8s."""
    started = time.monotonic()
    activity_log: List[Dict[str, Any]] = []

    def activity(ev: Dict[str, Any]):
        studio_agent._record_activity(activity_log, ev)
        if on_activity:
            on_activity(ev)

    ctx = dict(context or {})
    conv = conversation or {}
    engines_info = available_engines(ai_settings, cf_client, gh_client, mcp_client)

    chosen = (engine or "auto").strip().lower()
    if chosen == "auto":
        if scope == "github" and engines_info["copilot_acp"]["installed"]:
            chosen = "copilot_acp"
        elif scope == "cloudflare" and engines_info["cloudflare_ai"]["ready"]:
            chosen = "cloudflare_ai"
        else:
            chosen = "settings_ai"

    # ── Path 1: Native GitHub Copilot via Official ACP (`copilot --acp`) ─────
    if chosen == "copilot_acp":
        cop = engines_info["copilot_acp"]
        if not cop["installed"]:
            return {
                "ok": False, "engine": "copilot_acp", "engine_label": "GitHub Copilot (ACP)",
                "error": "GitHub Copilot CLI is not installed. Run `npm install -g @github/copilot && copilot` (or switch the engine to Settings AI).",
                "reply": "", "activity": activity_log, "duration": round(time.monotonic() - started, 1),
            }

        gh_tok = (gh_client.load_credentials().get("token") or "") if gh_client else ""
        # Build ACP mcpServers: GitHub Official MCP (if PAT) + builtin laravel-dev + user scope MCP servers
        builtin_argv = mcp_client_mod.default_builtin_mcp_argv()
        acp_servers = mcp_client.acp_mcp_servers(scope, builtin_argv=builtin_argv) if mcp_client else [
            {"name": "laravel-dev", "command": builtin_argv[0], "args": builtin_argv[1:], "env": [{"name": "LARAVEL_DEV_NONINTERACTIVE", "value": "1"}]}
        ]
        if scope == "github" and gh_tok and not any(s.get("name") == "github" for s in acp_servers):
            acp_servers.append({
                "type": "http", "name": "github", "url": "https://api.githubcopilot.com/mcp/",
                "headers": [{"name": "Authorization", "value": f"Bearer {gh_tok}"}],
            })

        # Pick local workspace cwd if linked, else home dir
        cwd = Path(ctx.get("local_path") or Path.home()).resolve()
        if not cwd.is_dir():
            cwd = Path.home()

        sys_banner = _system_prompt(scope, ctx, lang=lang)
        full_prompt = f"{sys_banner}\n\nUser request:\n{prompt}"
        session_id = (conv.get("session_id") or "") if conv.get("engine") == "copilot_acp" else ""
        agent_obj = {"id": "copilot", "name": "GitHub Copilot", "path": cop["path"]}
        gate = studio_permissions.PermissionGate(cwd, "GitHub Copilot", ask_permission, cancel, always_allowed, activity)

        activity({"kind": "status", "code": "starting", "agent": "GitHub Copilot"})
        try:
            reply, new_sid, err = studio_agent._run_acp(
                agent_obj, cwd,
                prompt=prompt if session_id else full_prompt,
                fresh_prompt=full_prompt,
                session_id=session_id,
                model=model,
                allow_edits=False,
                on_delta=on_delta,
                cancel=cancel,
                activity=activity,
                gate=gate,
                mcp_servers=acp_servers,
                effort=effort,
                github_token=gh_tok,
            )
        except studio_agent.AcpUnavailable as exc:
            reply, new_sid, err = "", "", f"GitHub Copilot ACP unavailable: {exc}"

        return {
            "ok": not err,
            "cancelled": err == ai_assistant.CANCELLED,
            "engine": "copilot_acp",
            "engine_label": "GitHub Copilot (ACP)",
            "model": model or "copilot",
            "session_id": new_sid,
            "reply": reply or err,
            "error": err,
            "activity": activity_log,
            "duration": round(time.monotonic() - started, 1),
        }

    # ── Path 2: Cloudflare Workers AI OR Settings AI with Live Domain + MCP Tools ──
    if chosen == "cloudflare_ai":
        if cf_client is None:
            return {"ok": False, "engine": "cloudflare_ai", "engine_label": "Cloudflare Workers AI",
                    "error": "Cloudflare client is not initialized.", "reply": "", "activity": activity_log,
                    "duration": round(time.monotonic() - started, 1)}
        call_cfg = cf_client.workers_ai_config(model=model)
        if not call_cfg.get("ok"):
            return {"ok": False, "engine": "cloudflare_ai", "engine_label": "Cloudflare Workers AI",
                    "error": call_cfg.get("error") or "Cloudflare Workers AI not ready.", "reply": "",
                    "activity": activity_log, "duration": round(time.monotonic() - started, 1)}
        engine_label = f"Cloudflare Workers AI · {call_cfg.get('model', '').split('/')[-1]}"
    else:
        chosen = "settings_ai"
        try:
            call_cfg = ai_settings.call_config()
        except Exception as exc:
            return {"ok": False, "engine": "settings_ai", "engine_label": "Settings AI",
                    "error": str(exc), "reply": "", "activity": activity_log,
                    "duration": round(time.monotonic() - started, 1)}
        if model:
            call_cfg = {**call_cfg, "model": model}
        engine_label = f"{ai_assistant.provider_label(call_cfg.get('provider') or 'ollama')}"

    tool_defs, domain_handlers, mcp_meta = _build_domain_tools(scope, gh_client=gh_client, cf_client=cf_client, mcp_client=mcp_client)
    messages: List[Dict[str, Any]] = [{"role": "system", "content": _system_prompt(scope, ctx, lang=lang)}]
    for m in (conv.get("messages") or [])[-8:]:
        if m.get("role") in ("user", "agent") and not m.get("error") and m.get("text"):
            messages.append({"role": "assistant" if m["role"] == "agent" else "user", "content": str(m["text"])[:4000]})
    messages.append({"role": "user", "content": prompt})

    gate = studio_permissions.PermissionGate(Path.home(), engine_label, ask_permission, cancel, always_allowed, activity)
    final_reply = ""
    err = ""

    for _round in range(MAX_TOOL_ROUNDS):
        if cancel is not None and cancel.is_set():
            err = ai_assistant.CANCELLED
            break
        activity({"kind": "status", "code": "waiting"})
        chunks: List[str] = []

        def _delta(piece):
            chunks.append(piece)
            if on_delta:
                on_delta(piece)

        res = ai_assistant.chat_with_tools(
            messages, tools=tool_defs, ai_config=call_cfg, on_delta=_delta, cancel=cancel,
            on_thinking=lambda txt: activity({"kind": "thinking", "text": txt}),
        )
        if not res.get("ok"):
            err = res.get("error") or "AI request failed."
            final_reply = "".join(chunks).strip() or final_reply
            break

        turn_text = (res.get("text") or "".join(chunks)).strip()
        tool_calls = res.get("tool_calls") or []
        if not tool_calls:
            final_reply = turn_text
            break

        if turn_text:
            activity({"kind": "note", "text": turn_text, "moved": True})
        messages.append({"role": "assistant", "content": turn_text, "tool_calls": tool_calls})

        for idx, tc in enumerate(tool_calls):
            if cancel is not None and cancel.is_set():
                err = ai_assistant.CANCELLED
                break
            fname = str(tc.get("name") or "")
            targs = tc.get("arguments") if isinstance(tc.get("arguments"), dict) else {}
            tid = str(tc.get("id") or f"hubtc_{_round}_{idx}")
            detail = studio_agent._tool_detail(targs, Path.home())

            if fname in domain_handlers:
                activity({"kind": "tool", "id": tid, "name": fname, "detail": detail, "state": "running"})
                try:
                    out = domain_handlers[fname](targs)
                    text_out = json.dumps(out, ensure_ascii=False, default=str)[:16000]
                    activity({"kind": "tool", "id": tid, "name": fname, "detail": detail,
                              "state": "done", "summary": studio_agent._tool_summary(text_out)})
                    messages.append({"role": "tool", "tool_call_id": tid, "name": fname, "content": text_out})
                except Exception as exc:
                    activity({"kind": "tool", "id": tid, "name": fname, "detail": detail,
                              "state": "error", "summary": str(exc)[:140]})
                    messages.append({"role": "tool", "tool_call_id": tid, "name": fname, "content": json.dumps({"error": str(exc)})})
            elif fname in mcp_meta and mcp_client is not None:
                meta = mcp_meta[fname]
                allowed = (meta.get("permission_mode") == "allow_readonly" and meta.get("readonly_hint"))
                if not allowed:
                    dec = gate.decide("mcp", fname, f"Use {studio_agent._tool_name(fname)}", detail)
                    allowed = dec["decision"] in ("allow", "always")
                if not allowed:
                    activity({"kind": "tool", "id": tid, "name": studio_agent._tool_name(fname), "detail": detail,
                              "state": "error", "summary": "Denied by user"})
                    messages.append({"role": "tool", "tool_call_id": tid, "name": fname, "content": json.dumps({"error": "Permission denied."})})
                    continue
                activity({"kind": "tool", "id": tid, "name": studio_agent._tool_name(fname), "detail": detail, "state": "running"})
                call_res = mcp_client.call_tool(meta["server_id"], meta["name"], targs, scope=scope)
                text_out = (call_res.get("text") or json.dumps(call_res, ensure_ascii=False))[:16000]
                activity({"kind": "tool", "id": tid, "name": studio_agent._tool_name(fname), "detail": detail,
                          "state": "done" if call_res.get("ok") else "error",
                          "summary": studio_agent._tool_summary(call_res.get("error") or text_out)})
                messages.append({"role": "tool", "tool_call_id": tid, "name": fname, "content": text_out})
            else:
                messages.append({"role": "tool", "tool_call_id": tid, "name": fname, "content": json.dumps({"error": f"Unknown tool '{fname}'"})})

    return {
        "ok": not err,
        "cancelled": err == ai_assistant.CANCELLED,
        "engine": chosen,
        "engine_label": engine_label,
        "model": call_cfg.get("model") or "",
        "session_id": "",
        "reply": final_reply or err,
        "error": err,
        "activity": activity_log,
        "duration": round(time.monotonic() - started, 1),
    }


def execute_confirmed_action(action: str, params: Dict[str, Any], gh_client=None, cf_client=None) -> Dict[str, Any]:
    """Executes an explicitly user-confirmed action suggested by the AI Hub."""
    act = str(action or "").strip()
    p = params or {}
    if act == "gh_post_pr_comment" and gh_client:
        return gh_client.create_issue_comment(p["owner"], p["repo"], int(p["number"]), str(p["body"]))
    if act == "gh_post_issue_comment" and gh_client:
        return gh_client.create_issue_comment(p["owner"], p["repo"], int(p["number"]), str(p["body"]))
    if act == "gh_rerun_failed" and gh_client:
        return gh_client.rerun_workflow(p["owner"], p["repo"], int(p["run_id"]), failed_only=True)
    if act == "cf_create_dns" and cf_client:
        return cf_client.create_dns_record(
            p["zone_id"], p["type"], p["name"], p["content"],
            ttl=int(p.get("ttl") or 1), proxied=bool(p.get("proxied", False)),
        )
    if act == "cf_add_waf_rule" and cf_client:
        return cf_client.add_waf_custom_rule(
            p["zone_id"], str(p.get("description") or "AI WAF Rule"),
            str(p["expression"]), action=str(p.get("waf_action") or "block"), enabled=True,
        )
    if act == "cf_purge_cache" and cf_client:
        return cf_client.purge_cache(p["zone_id"], purge_everything=True)
    if act == "dk_restart_container":
        return containers_mod.docker_container_action(p["container"], "restart")
    if act == "dk_rollout_restart":
        return containers_mod.k8s_deployment_rollout(p.get("namespace") or "default", p["deployment"], "restart")
    raise ValueError(f"Unknown or unavailable action '{act}'.")
