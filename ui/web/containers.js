"use strict";

/* ── Docker & Kubernetes Hub (ui/web/containers.js) ──────────────────────────
   Local Docker/Podman containers, Compose stacks, Images/Volumes/Networks,
   plus Kubernetes contexts, namespaces, workloads, services, port-forwards,
   masked Secrets reveal, nodes, events, Helm releases, YAML apply, and
   contextual 1-click AI crash & manifest assistance via window.AIPanel. */

const Containers = (() => {
  const S = {
    tab: "overview", // overview | containers | compose | storage | k8s-workloads | k8s-net | k8s-cluster
    loading: false,
    docker: null,
    dockerContexts: [],
    k8s: null,
    namespace: "default",
    portForwards: [],
    containers: [],
    containerFilter: "all", // all | running | exited
    containerSearch: "",
    composeProjects: [],
    composeAvailable: false,
    images: [],
    volumes: [],
    networks: [],
    pods: [],
    deployments: [],
    statefulsets: [],
    cronjobs: [],
    services: [],
    ingresses: [],
    configmaps: [],
    secrets: [],
    nodes: [],
    events: [],
    helmInstalled: false,
    helmReleases: [],
    applyYaml: "",
    applyOut: "",
    applyErr: "",
    tabError: "",
  };

  const tr = (k, fb) => (window.t ? window.t(k, fb) : fb);
  const view = () => $("#view-containers");

  function init() {
    window.addEventListener("langchange", () => {
      const r = view();
      if (r && !r.hidden) render();
    });
  }

  async function show() {
    render();
    await loadOverview();
    await loadActiveTab();
    render();
  }

  async function refresh() {
    await loadOverview();
    await loadActiveTab();
    render();
  }

  async function loadOverview() {
    S.loading = true;
    try {
      const res = await LD.call("dk_overview");
      S.docker = res.docker || null;
      S.dockerContexts = res.docker_contexts || [];
      S.k8s = res.k8s || null;
      S.portForwards = res.port_forwards || [];
      if (S.k8s?.namespaces?.length && S.namespace !== "_all" && !S.k8s.namespaces.includes(S.namespace)) {
        S.namespace = S.k8s.namespaces.includes("default") ? "default" : S.k8s.namespaces[0];
      }
    } catch (err) {
      S.tabError = err.message || String(err);
    } finally {
      S.loading = false;
    }
  }

  async function loadActiveTab() {
    S.tabError = "";
    try {
      if (S.tab === "overview") {
        // Load lightweight snapshots for unhealthy alerts if daemons are reachable
        const tasks = [];
        if (S.docker?.running) {
          tasks.push(LD.call("dk_containers", { all: true, stats: false }).then((r) => {
            if (r?.ok) S.containers = r.containers || [];
          }).catch(() => {}));
        }
        if (S.k8s?.connected) {
          tasks.push(LD.call("dk_k8s_workloads", { namespace: S.namespace }).then((r) => {
            if (r?.ok) {
              S.pods = r.pods || [];
              S.deployments = r.deployments || [];
            }
          }).catch(() => {}));
        }
        await Promise.all(tasks);
      } else if (S.tab === "containers") {
        if (!S.docker?.running) return;
        const r = await LD.call("dk_containers", { all: true, stats: true });
        if (r?.ok) S.containers = r.containers || [];
        else S.tabError = r?.error || "";
      } else if (S.tab === "compose") {
        const r = await LD.call("dk_compose_list");
        S.composeAvailable = Boolean(r?.compose_available);
        S.composeProjects = r?.projects || [];
      } else if (S.tab === "storage") {
        if (!S.docker?.running) return;
        const [img, vol, net] = await Promise.all([
          LD.call("dk_images").catch(() => ({ ok: false, images: [] })),
          LD.call("dk_volumes").catch(() => ({ ok: false, volumes: [] })),
          LD.call("dk_networks").catch(() => ({ ok: false, networks: [] })),
        ]);
        S.images = img.images || [];
        S.volumes = vol.volumes || [];
        S.networks = net.networks || [];
      } else if (S.tab === "k8s-workloads") {
        if (!S.k8s?.connected) return;
        const r = await LD.call("dk_k8s_workloads", { namespace: S.namespace });
        if (r?.ok) {
          S.pods = r.pods || [];
          S.deployments = r.deployments || [];
          S.statefulsets = r.statefulsets || [];
          S.cronjobs = r.cronjobs || [];
        } else {
          S.tabError = r?.error || "";
        }
      } else if (S.tab === "k8s-net") {
        if (!S.k8s?.connected) return;
        const r = await LD.call("dk_k8s_networking", { namespace: S.namespace });
        if (r?.ok) {
          S.services = r.services || [];
          S.ingresses = r.ingresses || [];
          S.configmaps = r.configmaps || [];
          S.secrets = r.secrets || [];
          S.portForwards = r.port_forwards || S.portForwards;
        } else {
          S.tabError = r?.error || "";
        }
      } else if (S.tab === "k8s-cluster") {
        if (!S.k8s?.connected) return;
        const [nd, ev, hl] = await Promise.all([
          LD.call("dk_k8s_nodes").catch(() => ({ ok: false, nodes: [] })),
          LD.call("dk_k8s_events", { namespace: S.namespace }).catch(() => ({ ok: false, events: [] })),
          LD.call("dk_k8s_helm", { namespace: S.namespace }).catch(() => ({ ok: false, installed: false, releases: [] })),
        ]);
        S.nodes = nd.nodes || [];
        S.events = ev.events || [];
        S.helmInstalled = Boolean(hl.installed);
        S.helmReleases = hl.releases || [];
      }
    } catch (err) {
      S.tabError = err.message || String(err);
    }
  }

  function aiContext() {
    return {
      tab: S.tab,
      docker_engine: S.docker?.engine || "",
      docker_running: Boolean(S.docker?.running),
      docker_context: S.docker?.active_context || "",
      k8s_connected: Boolean(S.k8s?.connected),
      k8s_context: S.k8s?.current_context || "",
      namespace: S.namespace,
    };
  }

  function aiQuickPrompts() {
    const ns = S.namespace === "_all" ? "default" : S.namespace;
    return [
      {
        label: tr("dk_ai_health", "Cluster & Docker Health Audit"),
        prompt: "Inspect running/stopped Docker containers and Kubernetes pods/events in the active namespace. Summarize any unhealthy workloads and give exact fixes.",
        autoSend: true,
      },
      {
        label: tr("dk_ai_laravel_compose", "Laravel Docker Compose"),
        prompt: "Generate a production-ready Laravel 11 + PHP-FPM + Nginx + Redis + PostgreSQL docker-compose.yml with healthchecks.",
        autoSend: false,
      },
      {
        label: tr("dk_ai_k8s_manifest", "Generate K8s Deployment"),
        prompt: `Generate a Kubernetes Deployment + Service YAML manifest for a Laravel web + queue worker in namespace '${ns}' with resource limits and readiness probes.`,
        autoSend: false,
      },
      {
        label: tr("dk_ai_optimize_dockerfile", "Optimize Dockerfile"),
        prompt: "Write a multi-stage minimal production Dockerfile for a Laravel + Vite application using Alpine PHP-FPM.",
        autoSend: false,
      },
    ];
  }

  function openAI(opts = {}) {
    window.AIPanel?.open({
      scope: "containers",
      contextKey: `${S.k8s?.current_context || "local"}:${S.namespace}`,
      title: opts.title || tr("dk_ai_title", "Docker & Kubernetes AI"),
      subtitle: opts.subtitle || `${S.docker?.engine || "docker"} · ${S.k8s?.current_context || "no k8s"} (${S.namespace})`,
      context: { ...aiContext(), ...(opts.context || {}) },
      quickPrompts: opts.quickPrompts || aiQuickPrompts(),
      onInsert: opts.onInsert || ((code, lang) => {
        if (["yaml", "yml"].includes(lang)) {
          S.applyYaml = code;
          if (S.tab === "k8s-cluster") {
            const ta = $("#dk-k8s-apply-yaml", view());
            if (ta) ta.value = code;
          }
        }
      }),
      initialPrompt: opts.initialPrompt,
      autoSend: Boolean(opts.autoSend),
      newChat: Boolean(opts.newChat),
    });
  }

  function diagnoseContainer(c) {
    openAI({
      title: `AI · ${c.name}`,
      subtitle: `Container ${c.id} (${c.state})`,
      context: { container_id: c.id, container_name: c.name, image: c.image, state: c.state, status: c.status },
      initialPrompt: `Diagnose Docker container '${c.name}' (id: ${c.id}, image: ${c.image}, status: ${c.status}). Use your Docker tools to inspect its logs and state, explain the root cause clearly, and provide the exact fix.`,
      autoSend: true,
    });
  }

  function diagnosePod(pod) {
    openAI({
      title: `AI · ${pod.name}`,
      subtitle: `Pod ${pod.namespace}/${pod.name} (${pod.status})`,
      context: { pod: pod.name, namespace: pod.namespace, status: pod.status, restarts: pod.restarts },
      initialPrompt: `Diagnose Kubernetes pod '${pod.name}' in namespace '${pod.namespace}' (status: ${pod.status}, restarts: ${pod.restarts}). Call your Kubernetes describe, logs, and events tools to pinpoint the exact failure root cause and give a concrete fix or patched YAML.`,
      autoSend: true,
    });
  }

  function renderPortForwardsBar() {
    if (!S.portForwards.length) return "";
    return `
      <div class="card dk-pf-bar">
        <div class="dk-pf-label">${icon("link")} <b>${esc(tr("dk_active_pfs", "Active Port-Forwards"))} (${S.portForwards.length})</b></div>
        <div class="dk-pf-chips">
          ${S.portForwards.map((pf) => `
            <span class="chip sm ok dk-pf-chip">
              <button type="button" class="link-btn mono" data-dk-open-url="${esc(pf.url)}">${esc(pf.url)}</button>
              <span class="muted">→ ${esc(pf.namespace)}/${esc(pf.target)}:${pf.remote_port}</span>
              <button type="button" class="dk-pf-stop" data-dk-stop-pf="${esc(pf.id)}" title="${esc(tr("stop", "Stop"))}">×</button>
            </span>
          `).join("")}
        </div>
      </div>
    `;
  }

  function render() {
    const root = view();
    if (!root) return;

    const dk = S.docker || {};
    const k8 = S.k8s || {};
    const tabs = [
      ["overview", "home", tr("dk_tab_overview", "Overview")],
      ["containers", "box", tr("dk_tab_containers", "Containers")],
      ["compose", "layers", tr("dk_tab_compose", "Compose")],
      ["storage", "database", tr("dk_tab_storage", "Images & Volumes")],
      ["k8s-workloads", "cpu", tr("dk_tab_workloads", "K8s Workloads")],
      ["k8s-net", "globe", tr("dk_tab_k8s_net", "K8s Services & Secrets")],
      ["k8s-cluster", "server", tr("dk_tab_k8s_cluster", "Nodes, Events & YAML")],
    ];

    root.innerHTML = `
      <header class="view-header dk-header">
        <div>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <h1>${icon("box")} ${esc(tr("containers", "Docker & Kubernetes"))}</h1>
            <span class="chip sm ${dk.running ? "ok" : dk.installed ? "warn" : "muted"}">
              ${dk.running ? `${esc(dk.engine || "docker")} ${esc(dk.version || "")}` : dk.installed ? tr("dk_daemon_stopped", "Daemon Stopped") : tr("dk_not_installed", "No Docker")}
            </span>
            <span class="chip sm ${k8.connected ? "ok" : k8.installed ? "warn" : "muted"}">
              ${k8.connected ? `K8s ${esc(k8.server_version || "Connected")}` : k8.installed ? tr("dk_k8s_offline", "K8s Offline") : tr("dk_no_kubectl", "No kubectl")}
            </span>
          </div>
          <p class="subtitle">${esc(tr("dk_subtitle", "Manage local Docker/Podman containers, Compose stacks, and Kubernetes clusters with 1-click AI diagnostics."))}</p>
        </div>

        <div class="dk-header-controls">
          ${S.dockerContexts.length > 1 ? `
            <select id="dk-docker-ctx" class="input sm" title="Docker Context">
              ${S.dockerContexts.map((c) => `<option value="${esc(c.name)}" ${c.current ? "selected" : ""}>🐳 ${esc(c.name)}</option>`).join("")}
            </select>
          ` : ""}
          ${k8.contexts?.length ? `
            <select id="dk-k8s-ctx" class="input sm" title="Kubernetes Context">
              ${k8.contexts.map((c) => `<option value="${esc(c)}" ${c === k8.current_context ? "selected" : ""}>☸ ${esc(c)}</option>`).join("")}
            </select>
          ` : ""}
          ${k8.connected && k8.namespaces?.length ? `
            <select id="dk-k8s-ns" class="input sm" title="Kubernetes Namespace">
              <option value="_all" ${S.namespace === "_all" ? "selected" : ""}>${esc(tr("dk_all_ns", "All Namespaces"))}</option>
              ${k8.namespaces.map((n) => `<option value="${esc(n)}" ${n === S.namespace ? "selected" : ""}>ns: ${esc(n)}</option>`).join("")}
            </select>
          ` : ""}
          <button type="button" class="btn sm primary" id="dk-open-ai">
            ${icon("sparkles")} <span>${esc(tr("ai_assistant", "AI Assistant"))}</span>
          </button>
          <button type="button" class="btn sm ghost icon-btn" id="dk-refresh-btn" title="${esc(tr("refresh", "Refresh"))}">
            ${icon("refresh", S.loading ? "spin" : "")}
          </button>
        </div>
      </header>

      <div class="dk-sub-nav">
        ${tabs.map(([id, ic, label]) => `
          <button type="button" class="tab-btn ${S.tab === id ? "active" : ""}" data-dk-tab="${id}">
            ${icon(ic)} <span>${esc(label)}</span>
          </button>
        `).join("")}
      </div>

      <div class="view-body dk-body">
        ${renderPortForwardsBar()}
        ${S.tabError ? `<div class="notice warn" style="margin-bottom:14px">${icon("alert")}<span>${esc(S.tabError)}</span></div>` : ""}
        ${renderTabBody()}
      </div>
    `;

    bindEvents(root);
  }

  function renderTabBody() {
    switch (S.tab) {
      case "overview": return renderOverviewTab();
      case "containers": return renderContainersTab();
      case "compose": return renderComposeTab();
      case "storage": return renderStorageTab();
      case "k8s-workloads": return renderWorkloadsTab();
      case "k8s-net": return renderK8sNetTab();
      case "k8s-cluster": return renderK8sClusterTab();
      default: return "";
    }
  }

  // ── Tab 1: Overview ───────────────────────────────────────────────────────
  function renderOverviewTab() {
    const dk = S.docker || { counts: {} };
    const counts = dk.counts || {};
    const k8 = S.k8s || {};
    const unhealthyContainers = S.containers.filter((c) => c.state !== "running" && /exited \([1-9]|restarting|dead/i.test(c.status || c.state));
    const unhealthyPods = S.pods.filter((p) => p.unhealthy);

    return `
      <div class="dk-stack">
        <div class="dk-kpi-grid">
          <div class="card dk-kpi">
            <span class="muted xs">${icon("play")} ${esc(tr("dk_running_containers", "Running Containers"))}</span>
            <b style="color:var(--green)">${counts.running ?? 0}</b>
          </div>
          <div class="card dk-kpi">
            <span class="muted xs">${icon("stop")} ${esc(tr("dk_stopped_containers", "Stopped Containers"))}</span>
            <b>${counts.stopped ?? 0}</b>
          </div>
          <div class="card dk-kpi">
            <span class="muted xs">${icon("layers")} ${esc(tr("dk_images", "Docker Images"))}</span>
            <b>${counts.images ?? 0}</b>
          </div>
          <div class="card dk-kpi">
            <span class="muted xs">${icon("database")} ${esc(tr("dk_volumes", "Docker Volumes"))}</span>
            <b>${counts.volumes ?? 0}</b>
          </div>
          <div class="card dk-kpi">
            <span class="muted xs">${icon("server")} Kubernetes</span>
            <b style="font-size:15px;color:${k8.connected ? "var(--green)" : "var(--muted)"}">${esc(k8.connected ? (k8.current_context || "Connected") : tr("dk_disconnected", "Not Connected"))}</b>
          </div>
          <div class="card dk-kpi">
            <span class="muted xs">${icon("link")} ${esc(tr("dk_active_pfs", "Port-Forwards"))}</span>
            <b style="color:var(--accent)">${S.portForwards.length}</b>
          </div>
        </div>

        ${(unhealthyContainers.length || unhealthyPods.length) ? `
          <div class="card dk-alert-card">
            <div class="dk-panel-head">
              <h3 style="color:var(--red)">${icon("alert")} ${esc(tr("dk_unhealthy_workloads", "Unhealthy Containers & Pods Detected"))}</h3>
            </div>
            <div class="dk-list">
              ${unhealthyContainers.map((c) => `
                <div class="dk-row">
                  <div>
                    <b>🐳 ${esc(c.name)}</b> <span class="chip sm danger">${esc(c.status || c.state)}</span>
                    <div class="muted xs mono">${esc(c.image)}</div>
                  </div>
                  <button type="button" class="btn xs primary" data-dk-diag-c="${esc(c.id)}">${icon("sparkles")} ${esc(tr("dk_diagnose_ai", "Diagnose Crash (AI)"))}</button>
                </div>
              `).join("")}
              ${unhealthyPods.map((p) => `
                <div class="dk-row">
                  <div>
                    <b>☸ ${esc(p.namespace)}/${esc(p.name)}</b> <span class="chip sm danger">${esc(p.status)}</span>
                    <div class="muted xs">Restarts: ${p.restarts} · Ready: ${esc(p.ready)}</div>
                  </div>
                  <button type="button" class="btn xs primary" data-dk-diag-pod="${esc(p.name)}" data-dk-pod-ns="${esc(p.namespace)}">${icon("sparkles")} ${esc(tr("dk_diagnose_ai", "Diagnose Crash (AI)"))}</button>
                </div>
              `).join("")}
            </div>
          </div>
        ` : ""}

        <div class="grid-2">
          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("box")} Docker / Podman</h3>
              ${dk.running ? `<button type="button" class="btn xs ghost danger" data-dk-prune="system">${icon("trash")} ${esc(tr("dk_prune_system", "System Prune"))}</button>` : ""}
            </div>
            ${!dk.installed ? `
              <p class="muted sm">${esc(tr("dk_install_docker_hint", "Docker or Podman CLI was not found on PATH."))}</p>
              <code class="dk-cmd" data-copy-cmd="curl -fsSL https://get.docker.com | sh">curl -fsSL https://get.docker.com | sh</code>
            ` : !dk.running ? `
              <div class="notice warn">${icon("alert")}<span>${esc(dk.error || "Docker daemon is not running.")}</span></div>
              <p class="muted xs" style="margin-top:8px">Linux tip: <code>sudo systemctl start docker</code> or add your user to the <code>docker</code> group.</p>
            ` : `
              <div class="muted sm" style="margin-bottom:10px">
                Engine: <b>${esc(dk.engine)}</b> · Version: <code>${esc(dk.version)}</code> · Context: <code>${esc(dk.active_context)}</code> · Compose: <b>${dk.compose_available ? "✔" : "—"}</b>
              </div>
              ${dk.disk_usage?.length ? `
                <table class="table sm">
                  <thead><tr><th>Type</th><th>Total</th><th>Active</th><th>Size</th><th>Reclaimable</th></tr></thead>
                  <tbody>
                    ${dk.disk_usage.map((d) => `
                      <tr>
                        <td>${esc(d.Type)}</td>
                        <td>${esc(d.TotalCount)}</td>
                        <td>${esc(d.Active)}</td>
                        <td class="mono sm">${esc(d.Size)}</td>
                        <td class="mono sm muted">${esc(d.Reclaimable)}</td>
                      </tr>
                    `).join("")}
                  </tbody>
                </table>
              ` : ""}
            `}
          </div>

          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("server")} Kubernetes Cluster</h3>
              ${k8.connected ? `<span class="chip sm ok">${k8.namespaces?.length || 0} namespaces</span>` : ""}
            </div>
            ${!k8.installed ? `
              <p class="muted sm">${esc(tr("dk_install_kubectl_hint", "kubectl is not installed on PATH. Install kubectl + minikube/k3d/kind or connect a remote kubeconfig (~/.kube/config). "))}</p>
              <code class="dk-cmd" data-copy-cmd="curl -LO https://dl.k8s.io/release/$(curl -Ls https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl">kubectl Linux binary download</code>
            ` : !k8.connected ? `
              <div class="notice warn">${icon("alert")}<span>${esc(k8.error || "No reachable Kubernetes cluster.")}</span></div>
              <p class="muted xs" style="margin-top:8px">Client: <code>${esc(k8.client_version || "installed")}</code> · Helm: <b>${k8.helm_installed ? "✔" : "—"}</b> · Contexts: ${k8.contexts?.length || 0}</p>
            ` : `
              <div class="dk-kv-list">
                <div><span class="muted">Context:</span> <b class="mono">${esc(k8.current_context)}</b></div>
                <div><span class="muted">Server:</span> <code>${esc(k8.server_version)}</code> · <span class="muted">Client:</span> <code>${esc(k8.client_version)}</code></div>
                <div><span class="muted">Helm CLI:</span> <b>${k8.helm_installed ? "Installed ✔" : "Not installed"}</b></div>
                <div><span class="muted">Active Namespace:</span> <code>${esc(S.namespace)}</code></div>
              </div>
              <div class="btn-row" style="margin-top:12px">
                <button type="button" class="btn xs" data-dk-tab="k8s-workloads">${icon("cpu")} Workloads</button>
                <button type="button" class="btn xs ghost" data-dk-tab="k8s-net">${icon("globe")} Services &amp; Port-Forward</button>
                <button type="button" class="btn xs ghost" data-dk-tab="k8s-cluster">${icon("code")} Apply YAML</button>
              </div>
            `}
          </div>
        </div>
      </div>
    `;
  }

  // ── Tab 2: Docker Containers ──────────────────────────────────────────────
  function renderContainersTab() {
    if (!S.docker?.running) {
      return `<div class="card"><p class="muted">${esc(S.docker?.error || tr("dk_docker_unavailable", "Docker daemon is not running."))}</p></div>`;
    }
    const q = S.containerSearch.trim().toLowerCase();
    const list = S.containers.filter((c) => {
      if (S.containerFilter === "running" && c.state !== "running") return false;
      if (S.containerFilter === "exited" && c.state === "running") return false;
      if (q && !`${c.name} ${c.image} ${c.id} ${c.compose_project}`.toLowerCase().includes(q)) return false;
      return true;
    });

    return `
      <div class="dk-stack">
        <div class="card dk-toolbar">
          <div class="btn-row">
            <button type="button" class="btn xs ${S.containerFilter === "all" ? "primary" : "ghost"}" data-dk-cfilter="all">${esc(tr("all", "All"))} (${S.containers.length})</button>
            <button type="button" class="btn xs ${S.containerFilter === "running" ? "primary" : "ghost"}" data-dk-cfilter="running">${esc(tr("dk_running", "Running"))}</button>
            <button type="button" class="btn xs ${S.containerFilter === "exited" ? "primary" : "ghost"}" data-dk-cfilter="exited">${esc(tr("dk_stopped", "Stopped"))}</button>
          </div>
          <div class="btn-row">
            <input type="text" id="dk-c-search" class="input sm" placeholder="${esc(tr("dk_filter_containers", "Filter containers or image…"))}" value="${esc(S.containerSearch)}" />
            <button type="button" class="btn xs ghost danger" data-dk-prune="containers">${icon("trash")} ${esc(tr("dk_prune_stopped", "Prune Stopped"))}</button>
          </div>
        </div>

        <div class="card dk-panel" style="padding:0;overflow-x:auto">
          <table class="table">
            <thead>
              <tr>
                <th>Container</th>
                <th>Image</th>
                <th>Status</th>
                <th>CPU / MEM</th>
                <th>Ports</th>
                <th style="text-align:end">Actions</th>
              </tr>
            </thead>
            <tbody>
              ${!list.length ? `
                <tr><td colspan="6" class="muted" style="text-align:center;padding:28px">${esc(tr("dk_no_containers", "No containers match your filter."))}</td></tr>
              ` : list.map((c) => {
                const isRun = c.state === "running";
                return `
                  <tr>
                    <td>
                      <b>${esc(c.name)}</b>
                      <div class="muted xs mono">${esc(c.id)}${c.compose_project ? ` · ${esc(c.compose_project)}` : ""}</div>
                    </td>
                    <td class="mono xs">${esc(c.image)}</td>
                    <td>
                      <span class="chip sm ${isRun ? "ok" : /exited \(0\)/i.test(c.status) ? "muted" : "danger"}">${esc(c.state)}</span>
                      <div class="muted xs">${esc(c.status)}</div>
                    </td>
                    <td class="mono xs">${isRun ? `${esc(c.cpu || "—")}<br><span class="muted">${esc(c.mem || "")}</span>` : "—"}</td>
                    <td class="mono xs" style="max-width:190px;word-break:break-word">${esc(c.ports || "—")}</td>
                    <td style="text-align:end;white-space:nowrap">
                      ${isRun ? `
                        <button type="button" class="btn xs ghost" data-dk-cact="stop" data-dk-cid="${esc(c.id)}" title="Stop">${icon("stop")}</button>
                        <button type="button" class="btn xs ghost" data-dk-cact="restart" data-dk-cid="${esc(c.id)}" title="Restart">${icon("refresh")}</button>
                        <button type="button" class="btn xs ghost" data-dk-cexec="${esc(c.id)}" data-dk-cname="${esc(c.name)}" title="Exec Command">${icon("terminal")}</button>
                      ` : `
                        <button type="button" class="btn xs primary" data-dk-cact="start" data-dk-cid="${esc(c.id)}" title="Start">${icon("play")}</button>
                      `}
                      <button type="button" class="btn xs ghost" data-dk-clogs="${esc(c.id)}" data-dk-cname="${esc(c.name)}" title="Logs">${icon("file")}</button>
                      <button type="button" class="btn xs ghost" data-dk-cinspect="${esc(c.id)}" data-dk-cname="${esc(c.name)}" title="Inspect">${icon("eye")}</button>
                      <button type="button" class="btn xs ${isRun ? "ghost" : "primary"}" data-dk-diag-c="${esc(c.id)}" title="${esc(tr("dk_diagnose_ai", "AI Diagnose"))}">${icon("sparkles")}</button>
                      <button type="button" class="btn xs ghost danger" data-dk-cact="remove" data-dk-cid="${esc(c.id)}" data-dk-cname="${esc(c.name)}" title="Remove">${icon("trash")}</button>
                    </td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }

  // ── Tab 3: Docker Compose ─────────────────────────────────────────────────
  function renderComposeTab() {
    return `
      <div class="dk-stack">
        <div class="card dk-panel">
          <div class="dk-panel-head">
            <div>
              <h3>${icon("layers")} ${esc(tr("dk_compose_stacks", "Docker Compose Stacks"))} (${S.composeProjects.length})</h3>
              <p class="muted sm">${esc(tr("dk_compose_sub", "Active Compose projects plus compose.yml files discovered inside your local Laravel sites."))}</p>
            </div>
            <span class="chip sm ${S.composeAvailable ? "ok" : "warn"}">${S.composeAvailable ? "docker compose ✔" : "Compose CLI unavailable"}</span>
          </div>

          ${!S.composeProjects.length ? `
            <p class="muted sm">${esc(tr("dk_no_compose", "No running Docker Compose projects or local site compose.yml files found."))}</p>
          ` : `
            <div class="dk-list">
              ${S.composeProjects.map((p) => `
                <div class="dk-row">
                  <div style="min-width:0">
                    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">
                      <b>${esc(p.name)}</b>
                      <span class="chip sm ${/running/i.test(p.status) ? "ok" : "muted"}">${esc(p.status || "stopped")}</span>
                      ${p.site ? `<span class="chip sm">site: ${esc(p.site)}</span>` : ""}
                    </div>
                    <div class="muted xs mono" style="margin-top:2px;word-break:break-all">${esc(p.config_file || p.dir)}</div>
                  </div>
                  <div class="btn-row" style="flex-shrink:0">
                    <button type="button" class="btn xs primary" data-dk-cmp="up" data-dk-dir="${esc(p.dir)}" data-dk-proj="${esc(p.name)}">${icon("play")} Up</button>
                    <button type="button" class="btn xs ghost" data-dk-cmp="up_build" data-dk-dir="${esc(p.dir)}" data-dk-proj="${esc(p.name)}">Build &amp; Up</button>
                    <button type="button" class="btn xs ghost" data-dk-cmp="restart" data-dk-dir="${esc(p.dir)}" data-dk-proj="${esc(p.name)}">${icon("refresh")}</button>
                    <button type="button" class="btn xs ghost" data-dk-cmp="logs" data-dk-dir="${esc(p.dir)}" data-dk-proj="${esc(p.name)}">${icon("file")} Logs</button>
                    ${p.config_file ? `<button type="button" class="btn xs ghost" data-dk-cmp-edit="${esc(p.config_file)}">${icon("edit")} YAML</button>` : ""}
                    <button type="button" class="btn xs ghost danger" data-dk-cmp="down" data-dk-dir="${esc(p.dir)}" data-dk-proj="${esc(p.name)}">${icon("stop")} Down</button>
                  </div>
                </div>
              `).join("")}
            </div>
          `}
        </div>
      </div>
    `;
  }

  // ── Tab 4: Images, Volumes & Networks ─────────────────────────────────────
  function renderStorageTab() {
    if (!S.docker?.running) {
      return `<div class="card"><p class="muted">${esc(S.docker?.error || tr("dk_docker_unavailable", "Docker daemon is not running."))}</p></div>`;
    }
    return `
      <div class="dk-stack">
        <div class="card dk-panel">
          <div class="dk-panel-head">
            <h3>${icon("layers")} ${esc(tr("dk_images", "Docker Images"))} (${S.images.length})</h3>
            <div class="btn-row">
              <form id="dk-pull-form" style="display:flex;gap:6px;align-items:center">
                <input type="text" id="dk-pull-input" class="input sm mono" placeholder="e.g. redis:7-alpine" style="width:200px" />
                <button type="submit" class="btn sm primary" id="dk-pull-btn">${icon("download")} Pull</button>
              </form>
              <button type="button" class="btn sm ghost danger" data-dk-prune="images">${icon("trash")} Prune Dangling</button>
            </div>
          </div>
          <div style="overflow-x:auto">
            <table class="table sm">
              <thead><tr><th>Repository</th><th>Tag</th><th>ID</th><th>Size</th><th>Created</th><th style="text-align:end">Actions</th></tr></thead>
              <tbody>
                ${!S.images.length ? `<tr><td colspan="6" class="muted" style="text-align:center;padding:18px">No images found.</td></tr>` : S.images.map((im) => `
                  <tr>
                    <td class="mono sm"><b>${esc(im.repository)}</b></td>
                    <td><span class="chip sm muted mono">${esc(im.tag)}</span></td>
                    <td class="mono xs muted">${esc(im.id)}</td>
                    <td class="mono xs">${esc(im.size)}</td>
                    <td class="muted xs">${esc(im.created)}</td>
                    <td style="text-align:end"><button type="button" class="btn xs ghost danger" data-dk-rm-img="${esc(im.id)}">${icon("trash")}</button></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="grid-2">
          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("database")} ${esc(tr("dk_volumes", "Volumes"))} (${S.volumes.length})</h3>
              <button type="button" class="btn xs ghost danger" data-dk-prune="volumes">${icon("trash")} Prune</button>
            </div>
            <div class="dk-list" style="max-height:280px;overflow:auto">
              ${!S.volumes.length ? `<p class="muted sm">No Docker volumes.</p>` : S.volumes.map((v) => `
                <div class="dk-row">
                  <div style="min-width:0">
                    <b class="mono sm" style="word-break:break-all">${esc(v.name)}</b>
                    <div class="muted xs">${esc(v.driver)}</div>
                  </div>
                  <button type="button" class="btn xs ghost danger" data-dk-rm-vol="${esc(v.name)}">${icon("trash")}</button>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("globe")} ${esc(tr("dk_networks", "Networks"))} (${S.networks.length})</h3>
              <button type="button" class="btn xs ghost danger" data-dk-prune="networks">${icon("trash")} Prune</button>
            </div>
            <div class="dk-list" style="max-height:280px;overflow:auto">
              ${!S.networks.length ? `<p class="muted sm">No Docker networks.</p>` : S.networks.map((n) => `
                <div class="dk-row">
                  <div>
                    <b class="mono sm">${esc(n.name)}</b>
                    <div class="muted xs">${esc(n.driver)} · ${esc(n.scope)}</div>
                  </div>
                  ${["bridge", "host", "none"].includes(n.name) ? `<span class="chip xs muted">built-in</span>` : `
                    <button type="button" class="btn xs ghost danger" data-dk-rm-net="${esc(n.name)}">${icon("trash")}</button>
                  `}
                </div>
              `).join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  // ── Tab 5: Kubernetes Workloads ───────────────────────────────────────────
  function renderWorkloadsTab() {
    if (!S.k8s?.connected) {
      return `<div class="card"><p class="muted">${esc(S.k8s?.error || tr("dk_k8s_unavailable", "Kubernetes cluster is not connected."))}</p></div>`;
    }
    return `
      <div class="dk-stack">
        <div class="card dk-panel">
          <div class="dk-panel-head">
            <h3>${icon("box")} Pods (${S.pods.length})</h3>
            <span class="chip sm muted mono">ns: ${esc(S.namespace)}</span>
          </div>
          <div style="overflow-x:auto">
            <table class="table sm">
              <thead><tr><th>Pod</th><th>Status</th><th>Ready</th><th>Restarts</th><th>Node / IP</th><th style="text-align:end">Actions</th></tr></thead>
              <tbody>
                ${!S.pods.length ? `<tr><td colspan="6" class="muted" style="text-align:center;padding:20px">No pods in namespace '${esc(S.namespace)}'.</td></tr>` : S.pods.map((p) => `
                  <tr>
                    <td>
                      <b class="mono sm">${esc(p.name)}</b>
                      ${S.namespace === "_all" ? `<div class="muted xs">ns: ${esc(p.namespace)}</div>` : ""}
                    </td>
                    <td><span class="chip sm ${p.unhealthy ? "danger" : p.status === "Running" || p.status === "Succeeded" ? "ok" : "warn"}">${esc(p.status)}</span></td>
                    <td class="mono xs">${esc(p.ready)}</td>
                    <td class="mono xs" style="${p.restarts > 0 ? "color:var(--red);font-weight:700" : ""}">${p.restarts}</td>
                    <td class="mono xs muted">${esc(p.node || "—")}${p.ip ? `<br>${esc(p.ip)}` : ""}</td>
                    <td style="text-align:end;white-space:nowrap">
                      <button type="button" class="btn xs ghost" data-dk-pod-logs="${esc(p.name)}" data-dk-pod-ns="${esc(p.namespace)}" data-dk-pod-cs="${esc((p.containers || []).join(","))}" title="Logs">${icon("file")}</button>
                      <button type="button" class="btn xs ghost" data-dk-describe="pod" data-dk-rname="${esc(p.name)}" data-dk-rns="${esc(p.namespace)}" title="Describe">${icon("eye")}</button>
                      <button type="button" class="btn xs ghost" data-dk-pod-exec="${esc(p.name)}" data-dk-pod-ns="${esc(p.namespace)}" data-dk-pod-cs="${esc((p.containers || []).join(","))}" title="Exec">${icon("terminal")}</button>
                      <button type="button" class="btn xs ${p.unhealthy ? "primary" : "ghost"}" data-dk-diag-pod="${esc(p.name)}" data-dk-pod-ns="${esc(p.namespace)}" title="${esc(tr("dk_diagnose_ai", "AI Diagnose"))}">${icon("sparkles")}</button>
                      <button type="button" class="btn xs ghost danger" data-dk-pod-del="${esc(p.name)}" data-dk-pod-ns="${esc(p.namespace)}" title="Delete Pod">${icon("trash")}</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card dk-panel">
          <div class="dk-panel-head"><h3>${icon("layers")} Deployments (${S.deployments.length})</h3></div>
          <div style="overflow-x:auto">
            <table class="table sm">
              <thead><tr><th>Deployment</th><th>Ready / Desired</th><th>Available</th><th style="text-align:end">Actions</th></tr></thead>
              <tbody>
                ${!S.deployments.length ? `<tr><td colspan="4" class="muted" style="text-align:center;padding:18px">No deployments found.</td></tr>` : S.deployments.map((d) => `
                  <tr>
                    <td><b class="mono sm">${esc(d.name)}</b>${S.namespace === "_all" ? ` <span class="chip xs muted">${esc(d.namespace)}</span>` : ""}</td>
                    <td><span class="chip sm ${d.ready === d.replicas && d.replicas > 0 ? "ok" : "warn"} mono">${d.ready}/${d.replicas}</span></td>
                    <td class="mono xs">${d.available}</td>
                    <td style="text-align:end;white-space:nowrap">
                      <button type="button" class="btn xs ghost" data-dk-scale="${esc(d.name)}" data-dk-rns="${esc(d.namespace)}" data-dk-reps="${Math.max(0, d.replicas - 1)}" title="Scale Down">${icon("minus")}</button>
                      <button type="button" class="btn xs ghost" data-dk-scale="${esc(d.name)}" data-dk-rns="${esc(d.namespace)}" data-dk-reps="${d.replicas + 1}" title="Scale Up">${icon("plus")}</button>
                      <button type="button" class="btn xs ghost" data-dk-rollout="restart" data-dk-rname="${esc(d.name)}" data-dk-rns="${esc(d.namespace)}" title="Rollout Restart">${icon("refresh")} Restart</button>
                      <button type="button" class="btn xs ghost" data-dk-rollout="undo" data-dk-rname="${esc(d.name)}" data-dk-rns="${esc(d.namespace)}" title="Rollout Undo">${icon("rotate-ccw")} Undo</button>
                      <button type="button" class="btn xs ghost" data-dk-yaml="deployment" data-dk-rname="${esc(d.name)}" data-dk-rns="${esc(d.namespace)}" title="View YAML">${icon("code")}</button>
                    </td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        ${(S.statefulsets.length || S.cronjobs.length) ? `
          <div class="grid-2">
            <div class="card dk-panel">
              <h3>StatefulSets (${S.statefulsets.length})</h3>
              <div class="dk-list">
                ${S.statefulsets.map((st) => `
                  <div class="dk-row">
                    <div><b class="mono sm">${esc(st.name)}</b> <span class="chip xs muted">${st.ready}/${st.replicas}</span></div>
                    <button type="button" class="btn xs ghost" data-dk-yaml="statefulset" data-dk-rname="${esc(st.name)}" data-dk-rns="${esc(st.namespace)}">${icon("code")} YAML</button>
                  </div>
                `).join("") || `<p class="muted sm">None</p>`}
              </div>
            </div>
            <div class="card dk-panel">
              <h3>CronJobs (${S.cronjobs.length})</h3>
              <div class="dk-list">
                ${S.cronjobs.map((cj) => `
                  <div class="dk-row">
                    <div>
                      <b class="mono sm">${esc(cj.name)}</b>
                      <div class="muted xs mono">${esc(cj.schedule)}${cj.suspend ? " (suspended)" : ""}</div>
                    </div>
                    <button type="button" class="btn xs ghost" data-dk-yaml="cronjob" data-dk-rname="${esc(cj.name)}" data-dk-rns="${esc(cj.namespace)}">${icon("code")} YAML</button>
                  </div>
                `).join("") || `<p class="muted sm">None</p>`}
              </div>
            </div>
          </div>
        ` : ""}
      </div>
    `;
  }

  // ── Tab 6: Services, Ingress, ConfigMaps & Secrets ────────────────────────
  function renderK8sNetTab() {
    if (!S.k8s?.connected) {
      return `<div class="card"><p class="muted">${esc(S.k8s?.error || tr("dk_k8s_unavailable", "Kubernetes cluster is not connected."))}</p></div>`;
    }
    return `
      <div class="dk-stack">
        <div class="card dk-panel">
          <div class="dk-panel-head"><h3>${icon("globe")} Services (${S.services.length})</h3></div>
          <div style="overflow-x:auto">
            <table class="table sm">
              <thead><tr><th>Service</th><th>Type</th><th>Cluster IP</th><th>Ports</th><th style="text-align:end">Actions</th></tr></thead>
              <tbody>
                ${!S.services.length ? `<tr><td colspan="5" class="muted" style="text-align:center;padding:18px">No services found.</td></tr>` : S.services.map((sv) => {
                  const firstPort = sv.ports?.[0]?.port || 80;
                  const portTxt = (sv.ports || []).map((pt) => `${pt.port}→${pt.target}`).join(", ");
                  return `
                    <tr>
                      <td><b class="mono sm">${esc(sv.name)}</b>${S.namespace === "_all" ? ` <span class="chip xs muted">${esc(sv.namespace)}</span>` : ""}</td>
                      <td><span class="chip xs muted">${esc(sv.type)}</span></td>
                      <td class="mono xs">${esc(sv.cluster_ip || "—")}</td>
                      <td class="mono xs">${esc(portTxt || "—")}</td>
                      <td style="text-align:end">
                        <button type="button" class="btn xs primary" data-dk-pf-svc="${esc(sv.name)}" data-dk-rns="${esc(sv.namespace)}" data-dk-rport="${firstPort}">${icon("link")} Port-Forward</button>
                        <button type="button" class="btn xs ghost" data-dk-yaml="service" data-dk-rname="${esc(sv.name)}" data-dk-rns="${esc(sv.namespace)}">${icon("code")}</button>
                      </td>
                    </tr>
                  `;
                }).join("")}
              </tbody>
            </table>
          </div>
        </div>

        ${S.ingresses.length ? `
          <div class="card dk-panel">
            <h3>${icon("link")} Ingresses (${S.ingresses.length})</h3>
            <div class="dk-list">
              ${S.ingresses.map((ing) => `
                <div class="dk-row">
                  <div>
                    <b class="mono sm">${esc(ing.name)}</b> ${ing.tls ? `<span class="chip xs ok">TLS</span>` : ""}
                    <div class="muted xs mono">${esc((ing.hosts || []).join(", ") || "(no host)")}</div>
                  </div>
                  <button type="button" class="btn xs ghost" data-dk-yaml="ingress" data-dk-rname="${esc(ing.name)}" data-dk-rns="${esc(ing.namespace)}">${icon("code")} YAML</button>
                </div>
              `).join("")}
            </div>
          </div>
        ` : ""}

        <div class="grid-2">
          <div class="card dk-panel">
            <h3>${icon("file")} ConfigMaps (${S.configmaps.length})</h3>
            <div class="dk-list" style="max-height:280px;overflow:auto">
              ${!S.configmaps.length ? `<p class="muted sm">No ConfigMaps.</p>` : S.configmaps.map((cm) => `
                <div class="dk-row">
                  <div>
                    <b class="mono sm">${esc(cm.name)}</b> <span class="chip xs muted">${cm.count} keys</span>
                    <div class="muted xs mono">${esc((cm.keys || []).slice(0, 6).join(", "))}</div>
                  </div>
                  <button type="button" class="btn xs ghost" data-dk-yaml="configmap" data-dk-rname="${esc(cm.name)}" data-dk-rns="${esc(cm.namespace)}">${icon("code")}</button>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("lock")} Secrets (${S.secrets.length})</h3>
              <span class="muted xs">${esc(tr("dk_secrets_masked", "Values masked · click a key to reveal"))}</span>
            </div>
            <div class="dk-list" style="max-height:280px;overflow:auto">
              ${!S.secrets.length ? `<p class="muted sm">No Secrets.</p>` : S.secrets.map((sec) => `
                <div class="dk-row" style="flex-direction:column;align-items:stretch;gap:6px">
                  <div style="display:flex;justify-content:space-between;align-items:center">
                    <b class="mono sm">${esc(sec.name)}</b>
                    <span class="chip xs muted">${esc(sec.type)}</span>
                  </div>
                  <div style="display:flex;flex-wrap:wrap;gap:4px">
                    ${(sec.keys || []).map((k) => `
                      <button type="button" class="chip xs ghost mono" data-dk-reveal-sec="${esc(sec.name)}" data-dk-rns="${esc(sec.namespace)}" data-dk-skey="${esc(k)}">
                        ${icon("eye")} ${esc(k)}
                      </button>
                    `).join("")}
                  </div>
                </div>
              `).join("")}
            </div>
          </div>
        </div>
      </div>
    `;
  }

  // ── Tab 7: Nodes, Events, Helm & YAML Apply ───────────────────────────────
  function renderK8sClusterTab() {
    if (!S.k8s?.connected) {
      return `<div class="card"><p class="muted">${esc(S.k8s?.error || tr("dk_k8s_unavailable", "Kubernetes cluster is not connected."))}</p></div>`;
    }
    const warnCount = S.events.filter((e) => e.type === "Warning").length;
    return `
      <div class="dk-stack">
        <div class="card dk-panel">
          <h3>${icon("server")} Nodes (${S.nodes.length})</h3>
          <div style="overflow-x:auto">
            <table class="table sm">
              <thead><tr><th>Node</th><th>Status</th><th>Roles</th><th>Version</th><th>CPU / Memory</th><th style="text-align:end">Actions</th></tr></thead>
              <tbody>
                ${!S.nodes.length ? `<tr><td colspan="6" class="muted" style="text-align:center;padding:16px">No nodes returned.</td></tr>` : S.nodes.map((nd) => `
                  <tr>
                    <td><b class="mono sm">${esc(nd.name)}</b><div class="muted xs">${esc(nd.os)}</div></td>
                    <td><span class="chip sm ${nd.ready ? "ok" : "danger"}">${nd.ready ? "Ready" : "NotReady"}</span></td>
                    <td class="mono xs">${esc((nd.roles || []).join(", "))}</td>
                    <td class="mono xs">${esc(nd.version)}</td>
                    <td class="mono xs">${esc(nd.cpu)} CPU · ${esc(nd.memory)}</td>
                    <td style="text-align:end"><button type="button" class="btn xs ghost" data-dk-describe="node" data-dk-rname="${esc(nd.name)}" data-dk-rns="default">${icon("eye")} Describe</button></td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="grid-2">
          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("activity")} Events (${S.events.length})${warnCount ? ` · <span style="color:var(--red)">${warnCount} Warning</span>` : ""}</h3>
              ${warnCount ? `<button type="button" class="btn xs primary" id="dk-ai-events">${icon("sparkles")} Analyze Warnings</button>` : ""}
            </div>
            <div class="dk-list" style="max-height:300px;overflow:auto">
              ${!S.events.length ? `<p class="muted sm">No recent events.</p>` : S.events.slice(0, 40).map((ev) => `
                <div class="dk-row" style="align-items:flex-start">
                  <div style="min-width:0">
                    <div>
                      <span class="chip xs ${ev.type === "Warning" ? "danger" : "muted"}">${esc(ev.reason || ev.type)}</span>
                      <b class="mono xs">${esc(ev.object)}</b>
                      ${ev.count > 1 ? `<span class="muted xs">×${ev.count}</span>` : ""}
                    </div>
                    <div class="sm" style="margin-top:3px;word-break:break-word">${esc(ev.message)}</div>
                  </div>
                </div>
              `).join("")}
            </div>
          </div>

          <div class="card dk-panel">
            <div class="dk-panel-head">
              <h3>${icon("layers")} Helm Releases (${S.helmReleases.length})</h3>
              <span class="chip xs ${S.helmInstalled ? "ok" : "muted"}">${S.helmInstalled ? "helm ✔" : "helm not installed"}</span>
            </div>
            <div class="dk-list" style="max-height:300px;overflow:auto">
              ${!S.helmInstalled ? `<p class="muted sm">Install <code>helm</code> CLI to inspect Helm chart releases.</p>`
                : !S.helmReleases.length ? `<p class="muted sm">No Helm releases in this namespace.</p>`
                : S.helmReleases.map((r) => `
                  <div class="dk-row">
                    <div>
                      <b class="mono sm">${esc(r.name)}</b> <span class="chip xs ${r.status === "deployed" ? "ok" : "warn"}">${esc(r.status)}</span>
                      <div class="muted xs mono">${esc(r.chart)} · rev ${esc(r.revision)} · ns: ${esc(r.namespace)}</div>
                    </div>
                  </div>
                `).join("")}
            </div>
          </div>
        </div>

        <div class="card dk-panel">
          <div class="dk-panel-head">
            <div>
              <h3>${icon("code")} ${esc(tr("dk_apply_yaml", "Apply Kubernetes YAML Manifest"))}</h3>
              <p class="muted xs">${esc(tr("dk_apply_hint", "Validate with Dry-Run first, or generate a manifest using the AI Assistant."))}</p>
            </div>
            <div class="btn-row">
              <button type="button" class="btn xs ghost" id="dk-tpl-nginx">Nginx Sample</button>
              <button type="button" class="btn xs primary" id="dk-ai-gen-yaml">${icon("sparkles")} ${esc(tr("dk_ai_generate_yaml", "Generate with AI"))}</button>
            </div>
          </div>
          <textarea id="dk-k8s-apply-yaml" class="input mono" rows="10" placeholder="apiVersion: apps/v1&#10;kind: Deployment&#10;...">${esc(S.applyYaml)}</textarea>
          <div class="btn-row" style="justify-content:flex-end;margin-top:8px">
            <button type="button" class="btn sm ghost" id="dk-k8s-dryrun">${icon("check")} Dry-Run</button>
            <button type="button" class="btn sm primary" id="dk-k8s-apply">${icon("upload")} Apply to '${esc(S.namespace)}'</button>
          </div>
          ${S.applyOut ? `<pre class="dk-pre" style="margin-top:8px">${esc(S.applyOut)}</pre>` : ""}
          ${S.applyErr ? `<div class="notice warn" style="margin-top:8px">${icon("alert")}<span>${esc(S.applyErr)}</span></div>` : ""}
        </div>
      </div>
    `;
  }

  // ── Modals ────────────────────────────────────────────────────────────────
  async function openContainerLogsModal(cid, cname) {
    let tail = 200;
    const loadLogs = async () => LD.call("dk_container_logs", { id: cid, tail, timestamps: true });
    const initial = await loadLogs().catch((e) => ({ ok: false, error: e.message }));
    openModal(`
      <div class="modal" style="max-width:820px">
        <div class="modal-header">
          <h2>${icon("file")} Logs — ${esc(cname)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <div class="btn-row">
              <select id="dk-log-tail" class="input sm" style="width:110px">
                <option value="100">100 lines</option>
                <option value="200" selected>200 lines</option>
                <option value="500">500 lines</option>
                <option value="1000">1000 lines</option>
              </select>
              <button type="button" class="btn xs ghost" id="dk-log-refresh">${icon("refresh")} Refresh</button>
              <button type="button" class="btn xs ghost" id="dk-log-copy">${icon("copy")} Copy</button>
            </div>
            <button type="button" class="btn xs primary" id="dk-log-ai">${icon("sparkles")} Analyze Logs with AI</button>
          </div>
          <pre id="dk-log-pre" class="dk-pre" style="max-height:460px">${esc(initial.ok ? (initial.logs || "(empty logs)") : (initial.error || "Failed to load logs"))}</pre>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      const pre = $("#dk-log-pre", mRoot);
      const reload = async () => {
        tail = Number($("#dk-log-tail", mRoot)?.value || 200);
        const r = await loadLogs().catch((e) => ({ ok: false, error: e.message }));
        if (pre) pre.textContent = r.ok ? (r.logs || "(empty)") : (r.error || "Error");
      };
      $("#dk-log-tail", mRoot)?.addEventListener("change", reload);
      $("#dk-log-refresh", mRoot)?.addEventListener("click", reload);
      $("#dk-log-copy", mRoot)?.addEventListener("click", () => copyText(pre?.textContent || ""));
      $("#dk-log-ai", mRoot)?.addEventListener("click", () => {
        const snippet = (pre?.textContent || "").slice(-6000);
        closeModal();
        openAI({
          title: `Logs · ${cname}`,
          subtitle: `Docker ${cid}`,
          initialPrompt: `Analyze these logs from Docker container '${cname}' and explain any errors, warnings, or misconfigurations with concrete fixes:\n\n\`\`\`\n${snippet}\n\`\`\``,
          autoSend: true,
        });
      });
    });
  }

  async function openInspectModal(cid, cname) {
    const res = await LD.call("dk_container_inspect", { id: cid }).catch((e) => ({ ok: false, error: e.message }));
    const text = res.ok ? (typeof res.inspect === "string" ? res.inspect : JSON.stringify(res.inspect, null, 2)) : (res.error || "Failed");
    openModal(`
      <div class="modal" style="max-width:820px">
        <div class="modal-header">
          <h2>${icon("eye")} Inspect — ${esc(cname)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div class="btn-row" style="justify-content:flex-end">
            <button type="button" class="btn xs ghost" id="dk-insp-copy">${icon("copy")} Copy JSON</button>
          </div>
          <pre class="dk-pre" style="max-height:480px">${esc(text)}</pre>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#dk-insp-copy", mRoot)?.addEventListener("click", () => copyText(text));
    });
  }

  function openExecModal({ mode, id, name, namespace, containers }) {
    const cList = (containers || "").split(",").filter(Boolean);
    openModal(`
      <div class="modal" style="max-width:680px">
        <div class="modal-header">
          <h2>${icon("terminal")} Exec — ${esc(name)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div style="display:flex;gap:6px;flex-wrap:wrap">
            ${["php -v", "php artisan --version", "ls -la", "ps aux", "df -h"].map((cmd) => `<button type="button" class="chip xs ghost mono" data-dk-qcmd="${esc(cmd)}">${esc(cmd)}</button>`).join("")}
          </div>
          <form id="dk-exec-form" style="display:flex;gap:8px;align-items:center">
            ${mode === "k8s" && cList.length > 1 ? `
              <select id="dk-exec-c" class="input sm" style="width:140px">${cList.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select>
            ` : ""}
            <input type="text" id="dk-exec-cmd" class="input sm mono" placeholder="Command (e.g. ls -la or php artisan about)" required style="flex:1" />
            <button type="submit" class="btn sm primary" id="dk-exec-run">${icon("play")} Run</button>
          </form>
          <pre id="dk-exec-out" class="dk-pre" style="min-height:140px;max-height:360px">Ready.</pre>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      const cmdInp = $("#dk-exec-cmd", mRoot);
      const out = $("#dk-exec-out", mRoot);
      $$("[data-dk-qcmd]", mRoot).forEach((b) => b.addEventListener("click", () => { if (cmdInp) { cmdInp.value = b.dataset.dkQcmd; cmdInp.focus(); } }));
      $("#dk-exec-form", mRoot)?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const cmd = cmdInp?.value.trim();
        if (!cmd) return;
        const btn = $("#dk-exec-run", mRoot);
        if (btn) btn.disabled = true;
        if (out) out.textContent = "Running…";
        try {
          const res = mode === "docker"
            ? await LD.call("dk_container_exec", { id, command: cmd })
            : await LD.call("dk_k8s_pod_exec", { namespace, pod: name, command: cmd, container: $("#dk-exec-c", mRoot)?.value || "" });
          if (out) out.textContent = [res.stdout, res.stderr, !res.ok && !res.stderr ? res.error : ""].filter(Boolean).join("\n") || `(exit ${res.exit_code})`;
        } catch (err) {
          if (out) out.textContent = err.message || String(err);
        } finally {
          if (btn) btn.disabled = false;
        }
      });
    });
  }

  async function openComposeEditModal(path) {
    const res = await LD.call("dk_compose_read", { path }).catch((e) => ({ ok: false, error: e.message }));
    if (!res.ok) return toast("error", "Read failed", res.error);
    openModal(`
      <div class="modal" style="max-width:780px">
        <div class="modal-header">
          <h2>${icon("edit")} ${esc(path.split("/").pop())}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div class="muted xs mono">${esc(path)}</div>
          <textarea id="dk-cmp-yaml" class="input mono" rows="16">${esc(res.content || "")}</textarea>
          <div class="modal-footer" style="justify-content:space-between">
            <button type="button" class="btn sm ghost" id="dk-cmp-ai">${icon("sparkles")} Audit Compose with AI</button>
            <div class="btn-row">
              <button type="button" class="btn" data-dismiss>Cancel</button>
              <button type="button" class="btn primary" id="dk-cmp-save">${icon("save")} Save (.bak backup)</button>
            </div>
          </div>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#dk-cmp-save", mRoot)?.addEventListener("click", async () => {
        const content = $("#dk-cmp-yaml", mRoot)?.value ?? "";
        const sr = await LD.call("dk_compose_save", { path, content }).catch((e) => ({ ok: false, error: e.message }));
        if (sr.ok) { closeModal(); toast("success", "Compose file saved", path); }
        else toast("error", "Save failed", sr.error);
      });
      $("#dk-cmp-ai", mRoot)?.addEventListener("click", () => {
        const content = ($("#dk-cmp-yaml", mRoot)?.value || "").slice(0, 8000);
        closeModal();
        openAI({
          title: "Compose Audit",
          subtitle: path.split("/").pop(),
          initialPrompt: `Review this Docker Compose file for bugs, security risks, missing healthchecks, and performance improvements:\n\n\`\`\`yaml\n${content}\n\`\`\``,
          autoSend: true,
        });
      });
    });
  }

  async function openPodLogsModal(ns, pod, containersCsv) {
    const cList = (containersCsv || "").split(",").filter(Boolean);
    let container = cList[0] || "";
    let previous = false;
    const fetchLogs = () => LD.call("dk_k8s_pod_logs", { namespace: ns, pod, container, tail: 250, previous });
    const first = await fetchLogs().catch((e) => ({ ok: false, error: e.message }));
    openModal(`
      <div class="modal" style="max-width:820px">
        <div class="modal-header">
          <h2>${icon("file")} Pod Logs — ${esc(ns)}/${esc(pod)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
            <div class="btn-row">
              ${cList.length > 1 ? `<select id="dk-pl-c" class="input sm">${cList.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}</select>` : ""}
              <label style="display:inline-flex;align-items:center;gap:6px;font-size:12px"><input type="checkbox" id="dk-pl-prev"> --previous (crashed)</label>
              <button type="button" class="btn xs ghost" id="dk-pl-ref">${icon("refresh")} Refresh</button>
            </div>
            <button type="button" class="btn xs primary" id="dk-pl-ai">${icon("sparkles")} Diagnose with AI</button>
          </div>
          <pre id="dk-pl-pre" class="dk-pre" style="max-height:460px">${esc(first.ok ? (first.logs || "(empty logs)") : (first.error || "Error"))}</pre>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      const pre = $("#dk-pl-pre", mRoot);
      const reload = async () => {
        container = $("#dk-pl-c", mRoot)?.value || container;
        previous = Boolean($("#dk-pl-prev", mRoot)?.checked);
        const r = await fetchLogs().catch((e) => ({ ok: false, error: e.message }));
        if (pre) pre.textContent = r.ok ? (r.logs || "(empty)") : (r.error || "Error");
      };
      $("#dk-pl-c", mRoot)?.addEventListener("change", reload);
      $("#dk-pl-prev", mRoot)?.addEventListener("change", reload);
      $("#dk-pl-ref", mRoot)?.addEventListener("click", reload);
      $("#dk-pl-ai", mRoot)?.addEventListener("click", () => {
        closeModal();
        diagnosePod({ name: pod, namespace: ns, status: previous ? "Previous Crash" : "Logs", restarts: 0 });
      });
    });
  }

  async function openTextModal(title, content) {
    openModal(`
      <div class="modal" style="max-width:820px">
        <div class="modal-header">
          <h2>${esc(title)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:10px">
          <div class="btn-row" style="justify-content:flex-end">
            <button type="button" class="btn xs ghost" id="dk-txt-copy">${icon("copy")} Copy</button>
          </div>
          <pre class="dk-pre" style="max-height:500px">${esc(content)}</pre>
        </div>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#dk-txt-copy", mRoot)?.addEventListener("click", () => copyText(content));
    });
  }

  function openPortForwardModal(ns, svcName, remotePort) {
    openModal(`
      <div class="modal" style="max-width:440px">
        <div class="modal-header">
          <h2>${icon("link")} Port-Forward — ${esc(svcName)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
        </div>
        <form id="dk-pf-form" class="modal-body" style="display:flex;flex-direction:column;gap:12px">
          <div class="muted sm">Binds exclusively to <code>127.0.0.1</code> in namespace <code>${esc(ns)}</code>.</div>
          <div class="grid-2">
            <label class="field"><span>Local Port (1024–65535)</span><input type="number" name="local_port" value="${remotePort >= 1024 ? remotePort : 8080}" min="1024" max="65535" required></label>
            <label class="field"><span>Remote Port</span><input type="number" name="remote_port" value="${remotePort || 80}" min="1" max="65535" required></label>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn" data-dismiss>Cancel</button>
            <button type="submit" class="btn primary">${icon("play")} Start Forward</button>
          </div>
        </form>
      </div>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#dk-pf-form", mRoot)?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const res = await LD.call("dk_k8s_pf_start", {
          namespace: ns, kind: "service", name: svcName,
          local_port: Number(fd.get("local_port")), remote_port: Number(fd.get("remote_port")),
        }).catch((err) => ({ ok: false, error: err.message }));
        if (res.ok) {
          closeModal();
          toast("success", "Port-Forward Active", res.url);
          await refresh();
        } else {
          toast("error", "Port-Forward Failed", res.error);
        }
      });
    });
  }

  // ── Event Binding ─────────────────────────────────────────────────────────
  function bindEvents(root) {
    $$("[data-dk-tab]", root).forEach((btn) => {
      btn.addEventListener("click", async () => {
        S.tab = btn.dataset.dkTab;
        render();
        await loadActiveTab();
        render();
      });
    });

    $("#dk-refresh-btn", root)?.addEventListener("click", () => refresh());
    $("#dk-open-ai", root)?.addEventListener("click", () => openAI());

    $("#dk-docker-ctx", root)?.addEventListener("change", async (e) => {
      const res = await LD.call("dk_docker_use_context", { context: e.target.value }).catch((err) => ({ ok: false, error: err.message }));
      if (res.ok) { toast("success", "Docker context switched", e.target.value); await refresh(); }
      else toast("error", "Switch failed", res.error);
    });

    $("#dk-k8s-ctx", root)?.addEventListener("change", async (e) => {
      const res = await LD.call("dk_k8s_use_context", { context: e.target.value }).catch((err) => ({ ok: false, error: err.message }));
      if (res.ok) { toast("success", "Kubernetes context switched", e.target.value); await refresh(); }
      else toast("error", "Switch failed", res.error);
    });

    $("#dk-k8s-ns", root)?.addEventListener("change", async (e) => {
      S.namespace = e.target.value;
      await loadActiveTab();
      render();
    });

    $$("[data-dk-open-url]", root).forEach((b) => {
      b.addEventListener("click", () => LD.call("open", { target: "url", url: b.dataset.dkOpenUrl }));
    });
    $$("[data-dk-stop-pf]", root).forEach((b) => {
      b.addEventListener("click", async () => {
        await LD.call("dk_k8s_pf_stop", { id: b.dataset.dkStopPf }).catch(() => {});
        await refresh();
      });
    });

    $$("[data-copy-cmd]", root).forEach((el) => {
      el.addEventListener("click", () => copyText(el.dataset.copyCmd || el.textContent));
    });

    // Containers
    $$("[data-dk-cfilter]", root).forEach((b) => b.addEventListener("click", () => { S.containerFilter = b.dataset.dkCfilter; render(); }));
    $("#dk-c-search", root)?.addEventListener("input", (e) => { S.containerSearch = e.target.value; render(); });

    $$("[data-dk-cact]", root).forEach((b) => {
      b.addEventListener("click", async () => {
        const act = b.dataset.dkCact;
        const cid = b.dataset.dkCid;
        if (act === "remove") {
          const ok = await confirmModal({ title: `Remove container '${b.dataset.dkCname || cid}'?`, message: "Force-remove this Docker container?", confirm: "Remove", danger: true });
          if (!ok) return;
        }
        const r = await LD.call("dk_container_action", { id: cid, action: act }).catch((e) => ({ ok: false, error: e.message }));
        if (r.ok) { toast("success", `Container ${act}`, cid); await refresh(); }
        else toast("error", `Failed to ${act}`, r.error);
      });
    });
    $$("[data-dk-clogs]", root).forEach((b) => b.addEventListener("click", () => openContainerLogsModal(b.dataset.dkClogs, b.dataset.dkCname)));
    $$("[data-dk-cinspect]", root).forEach((b) => b.addEventListener("click", () => openInspectModal(b.dataset.dkCinspect, b.dataset.dkCname)));
    $$("[data-dk-cexec]", root).forEach((b) => b.addEventListener("click", () => openExecModal({ mode: "docker", id: b.dataset.dkCexec, name: b.dataset.dkCname })));
    $$("[data-dk-diag-c]", root).forEach((b) => {
      b.addEventListener("click", () => {
        const c = S.containers.find((x) => x.id === b.dataset.dkDiagC) || { id: b.dataset.dkDiagC, name: b.dataset.dkDiagC, image: "", state: "unknown", status: "" };
        diagnoseContainer(c);
      });
    });

    // Compose
    $$("[data-dk-cmp]", root).forEach((b) => {
      b.addEventListener("click", async () => {
        const act = b.dataset.dkCmp;
        if (act === "down") {
          const ok = await confirmModal({ title: `Stop Compose stack '${b.dataset.dkProj}'?`, message: "Run docker compose down in this project?", confirm: "Down", danger: true });
          if (!ok) return;
        }
        toast("info", `Running compose ${act}…`, b.dataset.dkProj);
        const r = await LD.call("dk_compose_action", { dir: b.dataset.dkDir, action: act, project: b.dataset.dkProj }).catch((e) => ({ ok: false, error: e.message }));
        if (act === "logs") {
          openTextModal(`Compose Logs — ${b.dataset.dkProj}`, r.ok ? (r.output || "(empty)") : (r.error || "Failed"));
        } else if (r.ok) {
          toast("success", `Compose ${act} done`, b.dataset.dkProj);
          await refresh();
        } else {
          toast("error", `Compose ${act} failed`, r.error);
        }
      });
    });
    $$("[data-dk-cmp-edit]", root).forEach((b) => b.addEventListener("click", () => openComposeEditModal(b.dataset.dkCmpEdit)));

    // Images / Volumes / Networks / Prune
    $("#dk-pull-form", root)?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const image = $("#dk-pull-input", root)?.value.trim();
      if (!image) return;
      const btn = $("#dk-pull-btn", root);
      if (btn) btn.disabled = true;
      toast("info", `Pulling ${image}…`);
      const r = await LD.call("dk_image_pull", { image }).catch((err) => ({ ok: false, error: err.message }));
      if (btn) btn.disabled = false;
      if (r.ok) { toast("success", "Image pulled", image); await refresh(); }
      else toast("error", "Pull failed", r.error);
    });
    $$("[data-dk-rm-img]", root).forEach((b) => b.addEventListener("click", async () => {
      const ok = await confirmModal({ title: "Remove Docker Image?", message: `Delete image ${b.dataset.dkRmImg}?`, confirm: "Remove", danger: true });
      if (!ok) return;
      const r = await LD.call("dk_image_remove", { id: b.dataset.dkRmImg, force: true }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", "Image removed"); await refresh(); } else toast("error", "Failed", r.error);
    }));
    $$("[data-dk-rm-vol]", root).forEach((b) => b.addEventListener("click", async () => {
      const ok = await confirmModal({ title: "Remove Volume?", message: `Delete volume '${b.dataset.dkRmVol}'?`, confirm: "Remove", danger: true });
      if (!ok) return;
      const r = await LD.call("dk_volume_remove", { name: b.dataset.dkRmVol }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", "Volume removed"); await refresh(); } else toast("error", "Failed", r.error);
    }));
    $$("[data-dk-rm-net]", root).forEach((b) => b.addEventListener("click", async () => {
      const ok = await confirmModal({ title: "Remove Network?", message: `Delete network '${b.dataset.dkRmNet}'?`, confirm: "Remove", danger: true });
      if (!ok) return;
      const r = await LD.call("dk_network_remove", { name: b.dataset.dkRmNet }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", "Network removed"); await refresh(); } else toast("error", "Failed", r.error);
    }));
    $$("[data-dk-prune]", root).forEach((b) => b.addEventListener("click", async () => {
      const target = b.dataset.dkPrune;
      const ok = await confirmModal({ title: `Prune unused Docker ${target}?`, message: `Reclaim disk space by pruning unused ${target}.`, confirm: "Prune", danger: true });
      if (!ok) return;
      const r = await LD.call("dk_prune", { target }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", `Pruned ${target}`); await refresh(); } else toast("error", "Prune failed", r.error);
    }));

    // K8s Workloads
    $$("[data-dk-pod-logs]", root).forEach((b) => b.addEventListener("click", () => openPodLogsModal(b.dataset.dkPodNs, b.dataset.dkPodLogs, b.dataset.dkPodCs)));
    $$("[data-dk-pod-exec]", root).forEach((b) => b.addEventListener("click", () => openExecModal({ mode: "k8s", name: b.dataset.dkPodExec, namespace: b.dataset.dkPodNs, containers: b.dataset.dkPodCs })));
    $$("[data-dk-diag-pod]", root).forEach((b) => {
      b.addEventListener("click", () => {
        const pod = S.pods.find((p) => p.name === b.dataset.dkDiagPod && p.namespace === b.dataset.dkPodNs)
          || { name: b.dataset.dkDiagPod, namespace: b.dataset.dkPodNs, status: "Unknown", restarts: 0 };
        diagnosePod(pod);
      });
    });
    $$("[data-dk-pod-del]", root).forEach((b) => b.addEventListener("click", async () => {
      const ok = await confirmModal({ title: `Delete pod '${b.dataset.dkPodDel}'?`, message: `Delete pod in namespace '${b.dataset.dkPodNs}'.`, confirm: "Delete", danger: true });
      if (!ok) return;
      const r = await LD.call("dk_k8s_pod_delete", { namespace: b.dataset.dkPodNs, pod: b.dataset.dkPodDel }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", "Pod deleted"); await refresh(); } else toast("error", "Delete failed", r.error);
    }));
    $$("[data-dk-describe]", root).forEach((b) => b.addEventListener("click", async () => {
      const r = await LD.call("dk_k8s_describe", { namespace: b.dataset.dkRns, kind: b.dataset.dkDescribe, name: b.dataset.dkRname }).catch((e) => ({ ok: false, error: e.message }));
      openTextModal(`Describe ${b.dataset.dkDescribe}/${b.dataset.dkRname}`, r.ok ? r.output : (r.error || "Failed"));
    }));
    $$("[data-dk-yaml]", root).forEach((b) => b.addEventListener("click", async () => {
      const r = await LD.call("dk_k8s_yaml", { namespace: b.dataset.dkRns, kind: b.dataset.dkYaml, name: b.dataset.dkRname }).catch((e) => ({ ok: false, error: e.message }));
      openTextModal(`YAML — ${b.dataset.dkYaml}/${b.dataset.dkRname}`, r.ok ? r.yaml : (r.error || "Failed"));
    }));
    $$("[data-dk-scale]", root).forEach((b) => b.addEventListener("click", async () => {
      const reps = Number(b.dataset.dkReps);
      const r = await LD.call("dk_k8s_scale", { namespace: b.dataset.dkRns, name: b.dataset.dkScale, replicas: reps }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", `Scaled ${b.dataset.dkScale} → ${reps}`); await refresh(); } else toast("error", "Scale failed", r.error);
    }));
    $$("[data-dk-rollout]", root).forEach((b) => b.addEventListener("click", async () => {
      const r = await LD.call("dk_k8s_rollout", { namespace: b.dataset.dkRns, name: b.dataset.dkRname, action: b.dataset.dkRollout }).catch((e) => ({ ok: false, error: e.message }));
      if (r.ok) { toast("success", `Rollout ${b.dataset.dkRollout}`, b.dataset.dkRname); await refresh(); } else toast("error", "Rollout failed", r.error);
    }));

    // K8s Services, Port-Forward & Secrets Reveal
    $$("[data-dk-pf-svc]", root).forEach((b) => {
      b.addEventListener("click", () => openPortForwardModal(b.dataset.dkRns, b.dataset.dkPfSvc, Number(b.dataset.dkRport || 80)));
    });
    $$("[data-dk-reveal-sec]", root).forEach((b) => {
      b.addEventListener("click", async () => {
        const r = await LD.call("dk_k8s_secret_reveal", { namespace: b.dataset.dkRns, name: b.dataset.dkRevealSec, key: b.dataset.dkSkey }).catch((e) => ({ ok: false, error: e.message }));
        if (!r.ok) return toast("error", "Reveal failed", r.error);
        openTextModal(`Secret ${b.dataset.dkRevealSec} · ${b.dataset.dkSkey}`, r.value || "");
      });
    });

    // K8s Events & YAML Apply
    $("#dk-ai-events", root)?.addEventListener("click", () => {
      const warns = S.events.filter((e) => e.type === "Warning").slice(0, 15).map((e) => `${e.object} [${e.reason}]: ${e.message}`).join("\n");
      openAI({
        title: "AI · K8s Warning Events",
        subtitle: `ns: ${S.namespace}`,
        initialPrompt: `Explain these Kubernetes Warning events in namespace '${S.namespace}' and provide concrete fixes:\n\n\`\`\`\n${warns}\n\`\`\``,
        autoSend: true,
      });
    });
    $("#dk-k8s-apply-yaml", root)?.addEventListener("input", (e) => { S.applyYaml = e.target.value; });
    $("#dk-tpl-nginx", root)?.addEventListener("click", () => {
      S.applyYaml = `apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: web-sample\nspec:\n  replicas: 1\n  selector:\n    matchLabels:\n      app: web-sample\n  template:\n    metadata:\n      labels:\n        app: web-sample\n    spec:\n      containers:\n        - name: nginx\n          image: nginx:alpine\n          ports:\n            - containerPort: 80\n`;
      const ta = $("#dk-k8s-apply-yaml", root);
      if (ta) ta.value = S.applyYaml;
    });
    $("#dk-ai-gen-yaml", root)?.addEventListener("click", () => {
      openAI({
        title: "Generate Kubernetes YAML",
        subtitle: `ns: ${S.namespace}`,
        initialPrompt: `Generate a clean Kubernetes Deployment + Service YAML manifest for namespace '${S.namespace === "_all" ? "default" : S.namespace}'. Wrap the manifest in a \`\`\`yaml fenced block so I can insert it directly.`,
        autoSend: false,
      });
    });
    const runApply = async (dryRun) => {
      const yamlText = $("#dk-k8s-apply-yaml", root)?.value || S.applyYaml;
      S.applyYaml = yamlText;
      if (!yamlText.trim()) return toast("warn", "Enter a YAML manifest first");
      if (!dryRun) {
        const ok = await confirmModal({ title: `Apply YAML to '${S.namespace}'?`, message: "This will apply the manifest to your active Kubernetes cluster.", confirm: "Apply" });
        if (!ok) return;
      }
      const r = await LD.call("dk_k8s_apply", { namespace: S.namespace, yaml: yamlText, dry_run: dryRun }).catch((e) => ({ ok: false, error: e.message }));
      S.applyOut = r.ok ? (r.output || "OK") : "";
      S.applyErr = r.ok ? "" : (r.error || "Failed");
      if (r.ok) toast("success", dryRun ? "Dry-Run Passed" : "Manifest Applied");
      render();
    };
    $("#dk-k8s-dryrun", root)?.addEventListener("click", () => runApply(true));
    $("#dk-k8s-apply", root)?.addEventListener("click", () => runApply(false));
  }

  return { init, show, refresh };
})();
window.Containers = Containers;
