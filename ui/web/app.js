"use strict";

/* ── icons (lucide-style paths) ─────────────────────────────────────────── */
const ICONS = {
  globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
  server: '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><path d="M6 6h.01M6 18h.01"/>',
  settings: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
  terminal: '<path d="m4 17 6-6-6-6M12 19h8"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  refresh: '<path d="M21 12a9 9 0 0 1-15.5 6.2L3 16M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5M3 21v-5h5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  lock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  play: '<path d="m7 4 13 8-13 8z"/>',
  stop: '<rect x="5" y="5" width="14" height="14" rx="2"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  browser: '<path d="M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  code: '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
  folder: '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.7-.9l-.8-1.2A2 2 0 0 0 7.9 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2z"/>',
  file: '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
  branch: '<circle cx="6" cy="5" r="2.5"/><circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="7" r="2.5"/><path d="M6 7.5v9M18 9.5c0 5-6 4-11 7.5"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  trash: '<path d="M3 6h18M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
  unlink: '<path d="m18.8 13.4 1.7-1.7a5 5 0 0 0-7.1-7.1l-1.7 1.7M5.2 10.6l-1.7 1.7a5 5 0 0 0 7.1 7.1l1.7-1.7M8 2v3M2 8h3M16 22v-3M22 16h-3"/>',
  wrench: '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9z"/>',
  pulse: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  sparkles: '<path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/>',
  alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
  cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 1 1 0 9z"/>',
  back: '<path d="m15 18-6-6 6-6"/>',
  up: '<path d="m18 15-6-6-6 6"/>',
  home: '<path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
  edit: '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  rocket: '<path d="M4.5 16.5c-1.5 1.3-2 5-2 5s3.7-.5 5-2c.7-.8.7-2.1-.1-2.9a2.2 2.2 0 0 0-2.9-.1z"/><path d="m12 15-3-3a22 22 0 0 1 2-3.9A12.9 12.9 0 0 1 22 2c0 2.7-.8 7.5-6 11a22.4 22.4 0 0 1-4 2z"/><path d="M9 12H4s.6-3 2-4c1.6-1.1 5 0 5 0M12 15v5s3-.6 4-2c1.1-1.6 0-5 0-5"/>',
  power: '<path d="M18.4 6.6a9 9 0 1 1-12.8 0M12 2v10"/>',
  key: '<circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6M15.5 7.5l3 3L22 7l-3-3"/>',
  rename: '<path d="M17 22h-1a4 4 0 0 1-4-4V6a4 4 0 0 1 4-4h1M7 22h1a4 4 0 0 0 4-4v-1M7 2h1a4 4 0 0 1 4 4v1"/>',
  eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7-10-7-10-7z"/><circle cx="12" cy="12" r="3"/>',
  mail: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
  grid: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M3 15h18M9 3v18"/>',
  env: '<path d="M4 7h16M4 12h10M4 17h7"/><circle cx="18" cy="16" r="3"/><path d="m20.2 18.2 1.8 1.8"/>',
};

function icon(name, cls = "") {
  return `<svg class="icon ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;
}

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const NEW_NAME_RE = /^[a-z0-9][a-z0-9.-]*$/;

const TYPES = {
  laravel: { label: "Laravel", color: "#f53003" },
  next: { label: "Next.js", color: "#71717a" },
  nuxt: { label: "Nuxt", color: "#00a86b" },
  vite: { label: "Vite", color: "#8b5cf6" },
  node: { label: "Node", color: "#5fa04e" },
  django: { label: "Django", color: "#3776ab" },
};
const isApp = (site) => site && site.type && site.type !== "laravel";
// Runs its own server process (start/stop): every non-Laravel app, and Laravel too on macOS/Windows.
const runsServer = (site) => !!(site && site.process);
const managed = () => state.mode !== "portable";

function typeChip(site) {
  const meta = TYPES[site.type] || TYPES.node;
  return `<span class="chip type" style="--type:${meta.color}">${esc(site.type_label || meta.label)}</span>`;
}
const DOMAIN_RE = /^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$/;

/* ── bridge to ui/app.py ────────────────────────────────────────────────── */
const LD = {
  seq: 0,
  pending: new Map(),
  call(method, params = {}) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      const message = JSON.stringify({ id, method, params });
      if (window.webkit?.messageHandlers?.ld) {
        window.webkit.messageHandlers.ld.postMessage(message);
      } else if (window.pywebview?.api) {
        window.pywebview.api.post(message);
      } else {
        Demo.handle(id, method, params);
      }
    });
  },
  resolve(id, payload) {
    const entry = this.pending.get(id);
    if (!entry) return;
    this.pending.delete(id);
    payload.ok ? entry.resolve(payload.data) : entry.reject(new Error(payload.error || "Unknown error"));
  },
  onEvent(event) {
    if (event.type === "task") onTaskEvent(event.task, event.done);
    if (event.type === "output") onTaskOutput(event.id, event.text);
    window.Servers?.onEvent(event);
    window.Database?.onEvent(event);
  },
};
window.LD = LD;

/* ── state ──────────────────────────────────────────────────────────────── */
const state = {
  view: "sites",
  filter: "",
  sites: [],
  services: [],
  phpVersions: [],
  settings: {},
  prefs: {},
  editors: [],
  tray: false,
  tasks: new Map(),
  output: new Map(),
  activeTask: null,
  drawer: { name: null, tab: "overview", details: null },
  loaded: false,
  mode: "managed",
  platform: "linux",
  tools: null,
};

/* ── helpers ────────────────────────────────────────────────────────────── */
function avatarColor(name) {
  let hash = 0;
  for (const ch of name) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  return `hsl(${hash % 360} 62% 52%)`;
}

function avatar(name, size = "") {
  return `<div class="avatar ${size}" style="background:${avatarColor(name)}">${esc(name[0] || "?")}</div>`;
}

function toast(type, title, detail = "") {
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.innerHTML = `${icon(type === "error" ? "alert" : "check")}<div><b>${esc(title)}</b>${detail ? `<small>${esc(detail)}</small>` : ""}</div>`;
  $("#toasts").append(el);
  setTimeout(() => { el.classList.add("leaving"); setTimeout(() => el.remove(), 220); }, type === "error" ? 6000 : 3500);
}

async function api(method, params) {
  try {
    return await LD.call(method, params);
  } catch (err) {
    toast("error", "Something went wrong", err.message);
    throw err;
  }
}

function copyText(text) {
  const area = document.createElement("textarea");
  area.value = text;
  document.body.append(area);
  area.select();
  document.execCommand("copy");
  area.remove();
  toast("success", "Copied to clipboard");
}

function timeAgo(ts) {
  const s = Math.max(0, Math.round(Date.now() / 1000 - ts));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  return `${Math.floor(s / 3600)}h ago`;
}

function phpOptions(selected) {
  return state.phpVersions.map((v) => `<option value="${esc(v)}" ${v === selected ? "selected" : ""}>PHP ${esc(v)}</option>`).join("");
}

function defaultPhp() {
  const pref = state.prefs.default_php;
  return state.phpVersions.includes(pref) ? pref : state.phpVersions[state.phpVersions.length - 1];
}

function slugify(value) {
  return value.toLowerCase().replace(/\.git$/, "").replace(/[^a-z0-9.-]+/g, "-").replace(/^[^a-z0-9]+|-+$/g, "");
}

function applyTheme() {
  const theme = state.prefs.theme || "system";
  if (theme === "system") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.setAttribute("data-theme", theme);
}

/* ── navigation ─────────────────────────────────────────────────────────── */
function setView(view) {
  state.view = view;
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $$(".view").forEach((v) => (v.hidden = v.id !== `view-${view}`));
  if (view === "services") managed() ? refreshServices() : renderTools();
  if (view === "settings") renderSettings();
  if (view === "servers") window.Servers?.show();
  if (view === "database") window.Database?.show();
}

/* ── sites ──────────────────────────────────────────────────────────────── */
function renderSites() {
  const body = $("#sites-body");
  const linked = state.sites.filter((s) => s.linked);
  const unlinked = state.sites.filter((s) => !s.linked);
  $("#nav-sites-count").textContent = linked.length || "";
  const dir = (state.settings.LARAVEL_SITES_DIR || "").replace(state.home, "~");
  $("#sites-subtitle").textContent = `${linked.length} ${linked.length === 1 ? "site" : "sites"} · www folder ${dir}`;

  if (!state.loaded) {
    body.innerHTML = `<div class="site-list">${'<div class="skeleton"></div>'.repeat(4)}</div>`;
    return;
  }

  if (!state.sites.length) {
    body.innerHTML = `
      <div class="empty">
        <div class="empty-icon">${icon("sparkles")}</div>
        <h2>No sites yet</h2>
        <p>Create a fresh Laravel, Next.js, Nuxt or Django app, link a project you already have, or clone one from Git. ${managed() ? "Each gets its own <b>.test</b> domain." : "Each runs on its own localhost port."}</p>
        <div class="actions">
          <button class="btn primary" data-add="new">${icon("plus")}New project</button>
          <button class="btn" data-add="link">${icon("folder")}Link folder</button>
          <button class="btn" data-add="clone">${icon("branch")}Clone repo</button>
        </div>
      </div>`;
    return;
  }

  const q = state.filter.trim().toLowerCase();
  const match = (s) => !q || [s.name, s.domain, s.path].some((v) => v.toLowerCase().includes(q));
  const shownLinked = linked.filter(match);
  const shownUnlinked = unlinked.filter(match);

  let html = "";
  if (shownLinked.length) html += `<div class="site-list">${shownLinked.map(siteRow).join("")}</div>`;
  if (shownUnlinked.length) {
    html += `<div class="group-label" style="margin-top:${shownLinked.length ? 24 : 0}px">${icon("folder")}Found in ${esc(dir)} but not linked</div>
             <div class="site-list">${shownUnlinked.map(siteRow).join("")}</div>`;
  }
  if (!html) html = `<div class="empty"><h2>No matches</h2><p>Nothing matches “${esc(state.filter)}”.</p></div>`;
  body.innerHTML = html;
}

function siteRow(site) {
  const selected = state.drawer.name === site.name ? "selected" : "";
  const chips = [];
  if (!site.exists) chips.push(`<span class="chip warn">${icon("alert")}Folder missing</span>`);
  if (site.type !== "laravel") chips.push(typeChip(site));
  if (site.linked && site.php) chips.push(`<span class="chip php">PHP ${esc(site.php)}</span>`);
  if (runsServer(site) && site.linked) chips.push(site.running
    ? `<span class="chip ok" title="Running on port ${esc(site.port)}"><span class="dot on"></span>:${esc(site.port)}</span>`
    : `<span class="chip">Stopped</span>`);
  if (site.branch) chips.push(`<span class="chip branch">${icon("branch")}${esc(site.branch)}</span>`);
  if (site.worker) chips.push(`<span class="chip ok" title="Queue worker running"><span class="dot on"></span>Queue</span>`);
  if (site.reverb?.installed) {
    if (site.reverb.running) {
      chips.push(`<span class="chip ok" title="Reverb WebSocket running on port ${esc(site.reverb.port)}"><span class="dot on"></span>Reverb :${esc(site.reverb.port)}</span>`);
    } else {
      chips.push(`<span class="chip muted" title="Reverb WebSocket stopped"><span class="dot off"></span>Reverb</span>`);
    }
  }

  const power = runsServer(site) && site.linked && site.exists
    ? `<button class="btn ghost icon-btn sm ${site.running ? "" : "accent"}" data-app="${site.running ? "stop" : "start"}" title="${site.running ? "Stop" : "Start"}">${icon(site.running ? "stop" : "play")}</button>`
    : "";
  const actions = site.linked
    ? `${power}<button class="btn ghost icon-btn sm" data-open="browser" title="Open in browser">${icon("browser")}</button>
       <button class="btn ghost icon-btn sm" data-open="editor" title="Open in editor">${icon("code")}</button>
       <button class="btn ghost icon-btn sm" data-open="folder" title="Open folder">${icon("folder")}</button>
       <button class="btn ghost icon-btn sm" data-open="terminal" title="Open terminal">${icon("terminal")}</button>`
    : `<button class="btn sm" data-link-site>${icon("link")}Link</button>`;

  return `
    <div class="site-row ${selected} ${site.exists ? "" : "missing"}" data-site="${esc(site.name)}">
      ${avatar(site.name)}
      <div class="site-main">
        <div class="site-name">${esc(site.name)}</div>
        <div class="site-meta">
          ${site.linked ? `<a class="link" data-open="browser">${esc(site.domain)}</a><span class="sep">·</span>` : ""}
          <span class="path" title="${esc(site.path)}">${esc(site.display_path)}</span>
        </div>
      </div>
      <div class="site-chips">${chips.join("")}</div>
      <div class="site-actions">${actions}</div>
    </div>`;
}

async function refreshSites() {
  state.sites = await api("sites");
  state.loaded = true;
  renderSites();
  if (state.drawer.name) {
    if (state.sites.some((s) => s.name === state.drawer.name)) loadDrawer();
    else closeDrawer();
  }
}

function siteByName(name) {
  return state.sites.find((s) => s.name === name);
}

function openOn(target, name) {
  api("open", { target, name });
}

/* ── site drawer ────────────────────────────────────────────────────────── */
let logTimer = null;

function openDrawer(name, tab = "overview") {
  state.drawer = { name, tab, details: null };
  $("#site-drawer").classList.add("open");
  $("#site-drawer").setAttribute("aria-hidden", "false");
  $("#drawer-scrim").hidden = false;
  renderSites();
  renderDrawer();
  loadDrawer();
}

async function tryCloseDrawer() {
  if (window.EnvEditor?.dirty() && !(await confirmModal({ title: "Discard changes?", message: "You have unsaved environment variables.", confirm: "Discard", danger: true }))) return;
  closeDrawer();
}

function closeDrawer() {
  state.drawer = { name: null, tab: "overview", details: null };
  clearInterval(logTimer);
  $("#site-drawer").classList.remove("open", "wide");
  $("#site-drawer").setAttribute("aria-hidden", "true");
  $("#drawer-scrim").hidden = true;
  renderSites();
}

async function loadDrawer() {
  const name = state.drawer.name;
  if (!name || !siteByName(name)?.linked) return;
  try {
    const details = await LD.call("site", { name });
    if (state.drawer.name === name) {
      state.drawer.details = details;
      renderDrawer();
    }
  } catch { /* site disappeared mid-refresh */ }
}

function renderDrawer() {
  const name = state.drawer.name;
  const site = state.drawer.details || siteByName(name);
  const el = $("#site-drawer");
  if (!site) return;
  clearInterval(logTimer);

  const header = `
    <div class="drawer-header">
      ${avatar(site.name, "lg")}
      <div style="min-width:0">
        <h2>${esc(site.name)}</h2>
        ${site.linked ? `<a class="link" data-open="browser">${esc(site.url)}</a>` : `<span class="muted">Not linked</span>`}
      </div>
      <button class="btn ghost icon-btn close" data-close-drawer title="Close (Esc)">${icon("x")}</button>
    </div>`;

  if (!site.linked) {
    el.innerHTML = `${header}
      <div class="drawer-body">
        <div class="card">
          <h3>${icon("link")}Link this project</h3>
          <p class="muted" style="margin-top:0">${managed()
            ? `This project lives in your www folder but isn't served yet. Linking sets up Nginx and a <b>${esc(site.domain)}</b> domain${site.type === "laravel" ? ", a database and the <code>.env</code> file" : ""}.`
            : "This project lives in your www folder but isn't linked yet. Linking gives it its own localhost port and a Start button."}</p>
          <button class="btn primary" data-link-site>${icon("link")}Link ${esc(site.name)}</button>
        </div>
      </div>`;
    return;
  }

  const tabs = ["overview", "env", "logs"].concat(site.git ? ["git"] : []);
  if (!tabs.includes(state.drawer.tab)) state.drawer.tab = "overview";
  const tabLabels = { overview: "Overview", env: "Environment", logs: "Logs", git: "Git" };

  el.innerHTML = `${header}
    <div class="drawer-body">
      <div class="quick-actions">
        <button class="quick-action" data-open="browser">${icon("browser")}Browser</button>
        <button class="quick-action" data-open="editor">${icon("code")}Editor</button>
        <button class="quick-action" data-open="folder">${icon("folder")}Folder</button>
        <button class="quick-action" data-open="terminal">${icon("terminal")}Terminal</button>
        <button class="quick-action" data-tab="env">${icon("env")}Variables</button>
        <button class="quick-action" data-open-db="${esc(site.name)}">${icon("database")}Database</button>
      </div>
      <div class="tabs">${tabs.map((t) => `<button class="tab ${t === state.drawer.tab ? "active" : ""}" data-tab="${t}">${tabLabels[t]}</button>`).join("")}</div>
      <div id="drawer-tab"></div>
    </div>`;

  el.classList.toggle("wide", state.drawer.tab === "env");
  const pane = $("#drawer-tab", el);
  if (state.drawer.tab === "overview") pane.innerHTML = isApp(site) ? appOverviewTab(site) : overviewTab(site);
  if (state.drawer.tab === "git") pane.innerHTML = gitTab(site);
  if (state.drawer.tab === "env") {
    EnvEditor.mount(pane, { name: site.name }, {
      afterSave: (saved) => {
        const actions = [];
        if (site.type === "laravel" && saved.config_cached) actions.push({ label: "Clear config cache", run: () => runAction("artisan", { name: site.name, args: "config:clear" }, { show: false }) });
        if (runsServer(site) && site.running) actions.push({ label: "Restart server", run: () => LD.call("app_restart", { name: site.name }).then(() => toast("success", `${site.name} restarted`)).catch((err) => toast("error", "Couldn't restart", err.message)) });
        if (site.worker) actions.push({ label: "Restart queue worker", run: () => runAction("worker", { name: site.name, op: "restart" }, { show: false }) });
        return actions;
      },
    });
  }
  if (state.drawer.tab === "logs") {
    pane.innerHTML = `
      <div class="log-toolbar">
        <span class="muted">${logSource(site) === "app" ? "Server output" : "storage/logs/laravel.log"} · refreshes every 3s</span>
        ${site.type === "laravel" && runsServer(site) ? `<button class="btn sm" data-log-source>${icon("pulse")}${logSource(site) === "app" ? "laravel.log" : "Server output"}</button>` : ""}
        <button class="btn sm" data-log="refresh">${icon("refresh")}Refresh</button>
        ${logSource(site) === "app" ? "" : `<button class="btn sm" data-log="clear">${icon("trash")}Clear</button>`}
      </div>
      <pre class="log-view" id="log-view">Loading…</pre>`;
    loadLog(true);
    logTimer = setInterval(() => loadLog(false), 3000);
  }
}

function overviewTab(site) {
  const loading = !state.drawer.details;
  const worker = loading
    ? `<span class="muted">Checking…</span>`
    : !site.worker_configured
      ? `<p class="muted" style="margin:0 0 10px">No queue worker yet. Laravel Dev can keep <code>queue:work</code> running with Supervisor.</p>
         <button class="btn sm" data-action="worker-setup">${icon("layers")}Set up worker</button>`
      : `<div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
           <span class="dot ${site.worker ? "on" : "off"}"></span>${site.worker ? "Running" : "Stopped"}
         </div>
         <div class="btn-row">
           ${site.worker
             ? `<button class="btn sm" data-worker="restart">${icon("refresh")}Restart</button>
                <button class="btn sm" data-worker="stop">${icon("stop")}Stop</button>`
             : `<button class="btn sm" data-worker="start">${icon("play")}Start</button>`}
         </div>`;

  const reverb = loading
    ? `<span class="muted">Checking…</span>`
    : !site.reverb?.installed
      ? `<p class="muted" style="margin:0 0 10px">Reverb is not installed in this project.</p>`
      : `<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;flex-wrap:wrap;gap:6px">
           <div style="display:flex;align-items:center;gap:8px">
             <span class="dot ${site.reverb.running ? "on" : "off"}"></span>
             <b>${site.reverb.running ? "Running" : "Stopped"}</b>
             <span class="chip sm" style="font-family:var(--mono)">${esc(site.reverb.url)}</span>
             ${site.reverb.pid ? `<span class="chip sm" style="color:var(--muted)">PID ${site.reverb.pid}</span>` : ""}
           </div>
         </div>
         <div class="btn-row">
           ${site.reverb.running
             ? `<button class="btn sm" data-reverb="restart">${icon("refresh")}Restart</button>
                <button class="btn sm danger" data-reverb="stop">${icon("stop")}Stop</button>`
             : `<button class="btn sm primary" data-reverb="start">${icon("play")}Start</button>`}
         </div>`;

  return `
    ${runsServer(site) ? serverCard(site) : ""}
    <div class="card">
      <dl class="info">
        <dt>${managed() ? "Domain" : "Local"}</dt><dd><a class="link text" data-open="browser">${esc(site.domain)}</a></dd>
        <dt>Path</dt><dd><span class="text selectable" title="${esc(site.path)}">${esc(site.display_path)}</span>
          <button class="btn ghost icon-btn sm" data-copy="${esc(site.path)}" title="Copy path">${icon("copy")}</button></dd>
        ${managed() ? `<dt>PHP</dt><dd>
          <form class="inline-form" data-php-form>
            <select name="php">${phpOptions(site.php || defaultPhp())}</select>
            <button class="btn sm" type="submit">Apply</button>
          </form></dd>` : `<dt>PHP</dt><dd>${esc(state.phpVersions[0] || "not found on PATH")}</dd>`}
        ${site.laravel ? `<dt>Laravel</dt><dd>${esc(site.laravel)}</dd>` : ""}
        ${site.branch ? `<dt>Branch</dt><dd>${icon("branch")}${esc(site.branch)}</dd>` : ""}
      </dl>
    </div>

    <div class="card">
      <h3>${icon("terminal")}Artisan</h3>
      <div class="btn-row">
        <button class="btn sm" data-artisan="migrate">migrate</button>
        <button class="btn sm" data-artisan="migrate:fresh --seed" data-confirm="This drops every table in the database.">migrate:fresh --seed</button>
        <button class="btn sm" data-artisan="optimize:clear">optimize:clear</button>
        <button class="btn sm" data-artisan="storage:link">storage:link</button>
        <button class="btn sm" data-composer="install">composer install</button>
      </div>
      <form class="artisan-input" data-artisan-form>
        <span class="prefix">php artisan</span>
        <input name="args" placeholder="make:model Post -m" spellcheck="false">
        <button class="btn sm" type="submit">Run</button>
      </form>
    </div>

    ${managed() ? `<div class="card">
      <h3>${icon("layers")}Queue worker</h3>
      ${worker}
    </div>

    <div class="card">
      <h3>${icon("zap")}Reverb WebSocket</h3>
      ${reverb}
    </div>` : ""}

    <div class="card danger-zone">
      <h3>${icon("wrench")}Maintenance</h3>
      ${managed() ? `<div class="row-item"><div><b>Repair</b><small>Rewrite Nginx config, fix permissions and .env.</small></div>
        <button class="btn sm" data-action="repair">${icon("wrench")}Repair</button></div>
      <div class="row-item"><div><b>HTTPS</b><small>${site.ssl ? "Trusted local certificate is active. Re-issue it if the browser complains." : "Issue a trusted local certificate and serve on https://."}</small></div>
        <button class="btn sm" data-action="secure">${icon("lock")}${site.ssl ? "Renew" : "Secure"}</button></div>
      <div class="row-item"><div><b>Diagnose</b><small>Check folder, Nginx, hosts entry and HTTP response.</small></div>
        <button class="btn sm" data-action="diagnose">${icon("pulse")}Diagnose</button></div>` : ""}
      <div class="row-item"><div><b>Unlink</b><small>Stop serving it. Files and database stay.</small></div>
        <button class="btn sm danger" data-action="unlink">${icon("unlink")}Unlink</button></div>
      <div class="row-item"><div><b>Delete</b><small>${managed() ? "Removes the folder, database and config." : "Removes the folder."} Cannot be undone.</small></div>
        <button class="btn sm danger" data-action="delete">${icon("trash")}Delete</button></div>
    </div>`;
}

function serverCard(site) {
  const d = state.drawer.details || {};
  const django = site.type === "django";
  const depsMissing = d.has_deps && !d.deps_installed;
  const placeholders = `<code>{port}</code> = ${esc(site.port)}${django ? ", <code>{py}</code> = project python" : ""}${site.type === "laravel" ? ", <code>{php}</code> = PHP" : ""}`;
  return `
    <div class="card">
      <h3>${icon("play")}Server <span class="right">${site.running
        ? `<span class="chip ok"><span class="dot on"></span>Running on :${esc(site.port)}</span>`
        : `<span class="chip">Stopped</span>`}</span></h3>
      ${depsMissing ? `<div class="notice">${icon("alert")}<span>Dependencies aren't installed yet.</span>
        <button class="btn sm primary" data-app-run="app-install">${django ? "pip install" : `${esc(d.package_manager || "npm")} install`}</button></div>` : ""}
      <div class="btn-row">
        ${site.running
          ? `<button class="btn sm" data-app="restart">${icon("refresh")}Restart</button>
             <button class="btn sm" data-app="stop">${icon("stop")}Stop</button>
             <button class="btn sm" data-tab="logs">${icon("pulse")}Output</button>`
          : `<button class="btn sm primary" data-app="start">${icon("play")}Start</button>`}
      </div>
      <form class="app-config" data-app-config>
        ${site.type === "laravel" ? `<input type="hidden" name="mode" value="dev">` : `
        <label class="field"><span>Mode</span>
          <select name="mode">
            <option value="dev" ${site.mode === "dev" ? "selected" : ""}>Development (hot reload)</option>
            <option value="prod" ${site.mode === "prod" ? "selected" : ""}>Production preview</option>
          </select>
        </label>`}
        <label class="field"><span>Command <small>· ${placeholders}</small></span>
          <input name="command" value="${esc(site.command)}" spellcheck="false" class="mono">
        </label>
        <div class="btn-row"><button class="btn sm" type="submit">Save</button>
          ${site.custom_command ? `<button class="btn sm ghost" type="button" data-app-reset>Reset to default</button>` : ""}</div>
      </form>
    </div>`;
}

function appOverviewTab(site) {
  const d = state.drawer.details || {};
  const django = site.type === "django";
  const scripts = Object.keys(d.scripts || {}).filter((n) => !["dev", "start", "preview"].includes(n));
  return `
    ${serverCard(site)}

    <div class="card">
      <dl class="info">
        ${managed() ? `<dt>Domain</dt><dd><a class="link text" data-open="browser">${esc(site.domain)}</a></dd>` : ""}
        <dt>Local</dt><dd><a class="link text mono" data-open="browser">localhost:${esc(site.port)}</a></dd>
        <dt>Path</dt><dd><span class="text selectable" title="${esc(site.path)}">${esc(site.display_path)}</span>
          <button class="btn ghost icon-btn sm" data-copy="${esc(site.path)}" title="Copy path">${icon("copy")}</button></dd>
        <dt>Type</dt><dd>${typeChip(site)}</dd>
        ${django && d.python ? `<dt>Python</dt><dd><span class="text mono" title="${esc(d.python)}">${esc(d.python.replace(state.home, "~"))}</span></dd>` : ""}
        ${site.branch ? `<dt>Branch</dt><dd>${icon("branch")}${esc(site.branch)}</dd>` : ""}
      </dl>
    </div>

    <div class="card">
      ${django ? `
        <h3>${icon("terminal")}manage.py</h3>
        <div class="btn-row">
          <button class="btn sm" data-manage="migrate">migrate</button>
          <button class="btn sm" data-manage="makemigrations">makemigrations</button>
          <button class="btn sm" data-manage="collectstatic --noinput">collectstatic</button>
          <button class="btn sm" data-manage="check">check</button>
          <button class="btn sm" data-app-run="app-install">pip install -r requirements.txt</button>
        </div>
        <form class="artisan-input" data-manage-form>
          <span class="prefix">python manage.py</span>
          <input name="args" placeholder="startapp blog" spellcheck="false">
          <button class="btn sm" type="submit">Run</button>
        </form>` : `
        <h3>${icon("terminal")}Scripts <span class="right muted">${esc(d.package_manager || "")}</span></h3>
        <div class="btn-row">
          <button class="btn sm" data-app-run="app-install">${esc(d.package_manager || "npm")} install</button>
          ${scripts.map((n) => `<button class="btn sm" data-script="${esc(n)}" title="${esc((d.scripts || {})[n])}">${esc(n)}</button>`).join("")}
        </div>`}
    </div>

    <div class="card danger-zone">
      <h3>${icon("wrench")}Maintenance</h3>
      ${managed() ? `<div class="row-item"><div><b>Repair</b><small>Rewrite the nginx proxy and the .test domain.</small></div>
        <button class="btn sm" data-action="repair">${icon("wrench")}Repair</button></div>
      <div class="row-item"><div><b>HTTPS</b><small>${site.ssl ? "Trusted local certificate is active. Re-issue it if the browser complains." : "Issue a trusted local certificate and serve on https://."}</small></div>
        <button class="btn sm" data-action="secure">${icon("lock")}${site.ssl ? "Renew" : "Secure"}</button></div>` : ""}
      <div class="row-item"><div><b>Unlink</b><small>Stop serving it. Files stay.</small></div>
        <button class="btn sm danger" data-action="unlink">${icon("unlink")}Unlink</button></div>
      <div class="row-item"><div><b>Delete</b><small>Removes the folder and config. Cannot be undone.</small></div>
        <button class="btn sm danger" data-action="delete">${icon("trash")}Delete</button></div>
    </div>`;
}

function gitTab(site) {
  const g = site.git;
  const sync = !g.upstream
    ? `<span class="chip">No upstream</span>`
    : g.ahead || g.behind
      ? `${g.behind ? `<span class="chip warn">${icon("download")}${g.behind} behind</span>` : ""}${g.ahead ? `<span class="chip php">${icon("upload")}${g.ahead} ahead</span>` : ""}`
      : `<span class="chip ok">${icon("check")}Up to date</span>`;
  return `
    <div class="card">
      <dl class="info">
        <dt>Branch</dt><dd>${icon("branch")}<b>${esc(g.branch)}</b></dd>
        <dt>Remote</dt><dd>${sync}</dd>
        <dt>Changes</dt><dd>${g.changes ? `<span class="chip warn">${g.changes} uncommitted</span>` : `<span class="muted">Working tree clean</span>`}</dd>
      </dl>
    </div>
    <div class="card">
      <h3>Sync</h3>
      <div class="btn-row">
        <button class="btn sm" data-git="fetch">${icon("refresh")}Fetch</button>
        <button class="btn sm" data-git="pull">${icon("download")}Pull</button>
        <button class="btn sm" data-git="push">${icon("upload")}Push</button>
        <button class="btn sm" data-open="terminal">${icon("terminal")}Terminal</button>
      </div>
    </div>`;
}

function logSource(site) {
  if (isApp(site)) return "app";
  return runsServer(site) && state.drawer.logSource === "app" ? "app" : "laravel";
}

async function loadLog(scrollToEnd) {
  const view = $("#log-view");
  if (!view || !state.drawer.name) return;
  const atBottom = view.scrollHeight - view.scrollTop - view.clientHeight < 40;
  try {
    const log = await LD.call(logSource(siteByName(state.drawer.name)) === "app" ? "app_log" : "log", { name: state.drawer.name });
    const current = $("#log-view");
    if (!current) return;
    current.innerHTML = log.exists && log.text
      ? log.text.split("\n").map((line) => {
          const cls = /\.(ERROR|CRITICAL|ALERT|EMERGENCY):/.test(line) ? "log-line-error" : /\.WARNING:/.test(line) ? "log-line-warning" : "";
          return cls ? `<span class="${cls}">${esc(line)}</span>` : esc(line);
        }).join("\n")
      : `<span style="opacity:.6">${log.exists ? "Log is empty." : "No laravel.log yet."}</span>`;
    if (scrollToEnd || atBottom) current.scrollTop = current.scrollHeight;
  } catch { /* ignore transient read errors */ }
}

/* ── tasks / activity ───────────────────────────────────────────────────── */
async function runAction(action, params = {}, { show = true } = {}) {
  try {
    const task = await LD.call("run", { action, params });
    state.activeTask = task.id;
    if (show) openActivity();
    return task;
  } catch (err) {
    toast("error", "Couldn't start", err.message);
    return null;
  }
}

function onTaskEvent(task, done) {
  state.tasks.set(task.id, task);
  if (!state.output.has(task.id)) state.output.set(task.id, "");
  if (!state.activeTask) state.activeTask = task.id;
  renderTasks();
  if (!done) return;

  if (task.status === "success") toast("success", task.title, "Finished successfully");
  else if (task.status === "error") toast("error", task.title, "Failed — see Activity for details");

  window.Servers?.onTaskDone(task);
  if (task.site) refreshSites();
  refreshServices();
}

function onTaskOutput(id, text) {
  let buffer = (state.output.get(id) || "") + text;
  buffer = buffer.replace(/\r\n/g, "\n").replace(/[^\n]*\r(?=[^\n])/g, "");
  if (buffer.length > 250000) buffer = buffer.slice(-200000);
  state.output.set(id, buffer);
  if (id === state.activeTask) renderTaskOutput();
}

function renderTasks() {
  const list = $("#task-list");
  const tasks = [...state.tasks.values()].sort((a, b) => b.started - a.started);
  const running = tasks.filter((t) => t.status === "running").length;
  const badge = $("#activity-badge");
  badge.hidden = running === 0;
  badge.textContent = running;
  badge.classList.toggle("spin", running > 0);

  list.innerHTML = tasks.length
    ? tasks.map((t) => `
        <li class="task ${t.id === state.activeTask ? "active" : ""}" data-task="${t.id}">
          <span class="status-icon ${t.status}">${t.status === "success" ? icon("check") : t.status === "running" ? "" : icon("x")}</span>
          <div><div class="task-title">${esc(t.title)}</div><div class="task-time">${timeAgo(t.started)}</div></div>
        </li>`).join("")
    : `<li class="empty-tasks">Commands you run show up here with their live output.</li>`;
  renderTaskOutput();
}

function renderTaskOutput() {
  const task = state.tasks.get(state.activeTask);
  const out = $("#task-output");
  const header = $("#task-output-header");
  if (!task) {
    header.innerHTML = "";
    out.textContent = "";
    return;
  }
  const label = { running: "Running…", success: "Completed", error: `Failed (exit ${task.code})`, cancelled: "Cancelled" }[task.status];
  header.innerHTML = `<b>${esc(task.title)}</b><span>· ${label}</span>
    ${task.status === "running" ? `<button class="btn sm" data-cancel="${task.id}">${icon("stop")}Cancel</button>` : ""}`;
  const stick = out.scrollHeight - out.scrollTop - out.clientHeight < 40;
  out.textContent = state.output.get(task.id) || (task.status === "running" ? "Waiting for output…" : "(no output)");
  if (stick) out.scrollTop = out.scrollHeight;
}

function openActivity() {
  $("#activity").classList.add("open");
  $("#activity").setAttribute("aria-hidden", "false");
  renderTasks();
  const out = $("#task-output");
  out.scrollTop = out.scrollHeight;
}

function closeActivity() {
  $("#activity").classList.remove("open");
  $("#activity").setAttribute("aria-hidden", "true");
}

/* ── services ───────────────────────────────────────────────────────────── */
const SERVICE_ICONS = { Nginx: "globe", Database: "database", Redis: "zap", Supervisor: "layers", Mailpit: "mail" };

async function refreshServices() {
  try {
    state.services = await LD.call("services");
  } catch { return; }
  renderServices();
}

function statusDot(status) {
  return `<span class="dot ${status === "active" ? "on" : status === "failed" ? "fail" : "off"}"></span>`;
}

async function renderTools() {
  if (!state.tools) {
    $("#service-grid").innerHTML = `<div class="skeleton" style="height:90px"></div>`;
    try { state.tools = await LD.call("tools"); } catch { state.tools = []; }
  }
  $("#service-grid").innerHTML = state.tools.map((t) => `
    <div class="card service-card">
      <div class="service-top">
        <div class="service-icon">${icon({ php: "code", composer: "layers", node: "zap", npm: "layers", git: "branch", mysql: "database" }[t.bin] || "cpu")}</div>
        <div><div class="service-name">${esc(t.label)}</div><div class="service-desc"><code>${esc(t.bin)}</code></div></div>
      </div>
      <div class="service-status" style="margin-left:0">${t.version ? `<span class="dot on"></span>${esc(t.version)}` : `<span class="dot off"></span>Not found on PATH`}</div>
    </div>`).join("");
  $("#php-list").innerHTML = "";
}

function renderServices() {
  if (!managed()) {
    $("#mini-services").innerHTML = `<div class="mini-service">${{ windows: "Windows", macos: "macOS", linux: "Linux" }[state.platform] || ""} · portable mode</div>`;
    return;
  }
  const core = state.services.filter((s) => s.kind === "core");
  $("#mini-services").innerHTML = core.length
    ? core.map((s) => `<div class="mini-service"><b>${esc(s.label.replace(" FPM", ""))}</b>${statusDot(s.status)}</div>`).join("")
    : `<div class="mini-service">No services detected</div>`;

  $("#service-grid").innerHTML = state.services.map((s) => {
    const active = s.status === "active";
    return `
      <div class="card service-card">
        <div class="service-top">
          <div class="service-icon">${icon(SERVICE_ICONS[s.label] || "cpu")}</div>
          <div><div class="service-name">${esc(s.label)}</div><div class="service-desc">${esc(s.description)} · <code>${esc(s.unit)}</code></div></div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <div class="service-status" style="margin-left:0">${statusDot(s.status)}${esc(s.status)}</div>
        </div>
        <div class="btn-row">
          ${active
            ? `<button class="btn sm" data-service="restart" data-unit="${esc(s.unit)}">${icon("refresh")}Restart</button>
               <button class="btn sm" data-service="stop" data-unit="${esc(s.unit)}">${icon("stop")}Stop</button>`
            : `<button class="btn sm primary" data-service="start" data-unit="${esc(s.unit)}">${icon("play")}Start</button>`}
          ${s.label === "Mailpit" && active
            ? `<button class="btn sm ghost" data-open-url="http://localhost:8025" style="margin-left:auto" title="Open Mailpit Web UI">${icon("browser")}Open UI (:8025)</button>`
            : ""}
        </div>
      </div>`;
  }).join("") || `<p class="muted">No supported services found. Install nginx, MySQL/MariaDB and PHP-FPM, or rerun install.sh.</p>`;

  const fpm = Object.fromEntries(state.services.filter((s) => /^php[0-9.]*-fpm$/.test(s.unit)).map((s) => [s.unit.replace(/^php|-fpm$/g, ""), s.status]));
  $("#php-list").innerHTML = state.phpVersions.map((v) => `
    <div class="php-item">
      <b>${esc(v)}</b>
      <small>${fpm[v] ? `${statusDot(fpm[v])} FPM ${esc(fpm[v])}` : "CLI only"}</small>
      ${v === defaultPhp() ? `<span class="chip php">default</span>` : ""}
    </div>`).join("");
}

/* ── settings ───────────────────────────────────────────────────────────── */
function renderSettings() {
  const form = $("#settings-form");
  form.elements.default_php.innerHTML = phpOptions(defaultPhp());
  form.elements.editor.innerHTML = `<option value="">System default</option>` +
    state.editors.map((e) => `<option value="${esc(e.bin)}">${esc(e.label)}</option>`).join("");
  for (const [key, value] of Object.entries(state.settings)) if (form.elements[key]) form.elements[key].value = value;
  form.elements.editor.value = state.prefs.editor || "";
  form.elements.theme.value = state.prefs.theme || "system";
  form.elements.close_to_tray.checked = !!state.prefs.close_to_tray;
  form.elements.autostart.checked = !!state.prefs.autostart;
  $("#tray-row").hidden = !state.tray;
}

async function saveSettings() {
  const form = $("#settings-form");
  const f = form.elements;
  if (!/^(\/|~|[A-Za-z]:[\\/]|\\\\)/.test(f.LARAVEL_SITES_DIR.value.trim())) {
    f.LARAVEL_SITES_DIR.classList.add("invalid");
    toast("error", "The www folder must be an absolute path");
    return;
  }
  f.LARAVEL_SITES_DIR.classList.remove("invalid");
  const settings = {};
  for (const key of ["LARAVEL_SITES_DIR", "DB_TYPE", "DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD"]) settings[key] = f[key].value;
  const prefs = {
    default_php: f.default_php.value, editor: f.editor.value, theme: f.theme.value,
    close_to_tray: f.close_to_tray.checked, autostart: f.autostart.checked,
  };
  const saved = await api("save", { settings, prefs });
  state.settings = saved.settings;
  state.prefs = saved.prefs;
  applyTheme();
  renderSettings();
  refreshSites();
  toast("success", "Settings saved");
}

/* ── modals ─────────────────────────────────────────────────────────────── */
function openModal(html, onMount) {
  const root = $("#modal-root");
  root.innerHTML = html;
  root.hidden = false;
  onMount?.(root);
  setTimeout(() => $("input:not([type=hidden]), select", root)?.focus(), 30);
}

function closeModal() {
  $("#modal-root").hidden = true;
  $("#modal-root").innerHTML = "";
}

function confirmModal({ title, message, confirm = "Confirm", danger = false, requireText = "" }) {
  return new Promise((resolve) => {
    openModal(`
      <form class="modal sm" id="confirm-form">
        <div class="modal-header"><h2>${esc(title)}</h2></div>
        <div class="modal-body">
          <p style="margin:0">${message}</p>
          ${requireText ? `<label class="field"><span>Type <code>${esc(requireText)}</code> to confirm</span><input name="confirm" autocomplete="off" spellcheck="false"></label>` : ""}
        </div>
        <div class="modal-footer">
          <button type="button" class="btn" data-dismiss>Cancel</button>
          <button type="submit" class="btn ${danger ? "danger solid" : "primary"}" ${requireText ? "disabled" : ""}>${esc(confirm)}</button>
        </div>
      </form>`, (root) => {
      const form = $("#confirm-form", root);
      const submit = $("button[type=submit]", form);
      if (requireText) form.elements.confirm.addEventListener("input", (e) => (submit.disabled = e.target.value !== requireText));
      if (!requireText) setTimeout(() => submit.focus(), 40);
      form.addEventListener("submit", (e) => { e.preventDefault(); closeModal(); resolve(true); });
      $("[data-dismiss]", form).addEventListener("click", () => { closeModal(); resolve(false); });
    });
  });
}

function promptModal(title, label, value) {
  return new Promise((resolve) => {
    openModal(`
      <form class="modal sm" id="prompt-form">
        <div class="modal-header"><h2>${esc(title)}</h2></div>
        <div class="modal-body"><label class="field"><span>${esc(label)}</span><input name="value" value="${esc(value)}" spellcheck="false" autocomplete="off"></label></div>
        <div class="modal-footer"><button type="button" class="btn" data-dismiss>Cancel</button><button type="submit" class="btn primary">OK</button></div>
      </form>`, (root) => {
      const form = $("#prompt-form", root);
      $("[data-dismiss]", form).addEventListener("click", () => { closeModal(); resolve(""); });
      form.addEventListener("submit", (e) => { e.preventDefault(); const v = form.elements.value.value.trim(); closeModal(); resolve(v); });
    });
  });
}

function addSiteModal(mode = "new", prefill = {}) {
  openModal(`
    <form class="modal" id="add-form" novalidate>
      <div class="modal-header">
        <h2>Add a site</h2>
        <p>It will be served at its own local domain.</p>
      </div>
      <div class="modal-body">
        <div class="segmented">
          <button type="button" class="segment" data-mode="new">${icon("sparkles")}New project</button>
          <button type="button" class="segment" data-mode="link">${icon("folder")}Existing folder</button>
          <button type="button" class="segment" data-mode="clone">${icon("branch")}Git repository</button>
        </div>
        <div class="field" data-for="new"><span>Framework</span>
          <div class="framework-picker">
            ${["laravel", "next", "nuxt", "django"].map((t) => `
              <label class="framework" style="--type:${TYPES[t].color}">
                <input type="radio" name="framework" value="${t}" ${t === (prefill.framework || "laravel") ? "checked" : ""}>
                <span class="framework-dot"></span>${TYPES[t].label}
              </label>`).join("")}
          </div>
        </div>
        <label class="field" data-for="link"><span>Project folder</span>
          <span class="input-group" style="width:100%"><input name="path" placeholder="/home/you/code/my-app" spellcheck="false"><button type="button" class="btn" data-browse>Browse</button></span>
        </label>
        <label class="field" data-for="clone"><span>Repository URL</span><input name="repo" placeholder="https://github.com/acme/shop.git" spellcheck="false"></label>
        <label class="field" data-for="link"><span>Project type <small id="detected-type"></small></span>
          <select name="type">${Object.entries(TYPES).map(([t, m]) => `<option value="${t}">${m.label}</option>`).join("")}</select>
        </label>
        <div class="field" data-for="link" id="placement-field"><span>Put it in the www folder <small class="mono" id="www-dir"></small></span>
          <div class="placement">
            ${[["move", "Move", "The folder moves into www"], ["copy", "Copy", "Original stays untouched"],
               ["symlink", "Shortcut", "A link in www points to it"], ["keep", "Leave it", "Serve it from where it is"]].map(([v, label, hint]) => `
              <label class="place-opt"><input type="radio" name="placement" value="${v}" ${v === (prefill.placement || "move") ? "checked" : ""}>
                <span><b>${label}</b><small>${hint}</small></span></label>`).join("")}
          </div>
        </div>
        <label class="field"><span>Site name</span><input name="name" placeholder="my-app" spellcheck="false" maxlength="60"></label>
        <div class="grid-2">
          <label class="field" id="php-field"><span>PHP version <small id="php-hint"></small></span><select name="php">${phpOptions(defaultPhp())}</select></label>
          <label class="field"><span>Domain <small>(optional)</small></span><input name="domain" placeholder="my-app.test" spellcheck="false"></label>
        </div>
        <label class="field" data-for="clone"><span>Access token <small>(private repos only)</small></span><input name="token" type="password" autocomplete="off"></label>
        <div class="domain-preview" id="domain-preview"></div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn" data-dismiss>Cancel</button>
        <button type="submit" class="btn primary" id="add-submit">Create</button>
      </div>
    </form>`, (root) => {
    const form = $("#add-form", root);
    const f = form.elements;
    let current = mode;
    let nameTouched = !!prefill.name;
    if (prefill.path) f.path.value = prefill.path;
    if (prefill.name) f.name.value = prefill.name;
    if (prefill.type) f.type.value = prefill.type;

    const selectedType = () => current === "new" ? f.framework.value : current === "link" ? f.type.value : "";

    let detectSeq = 0;
    const detect = async () => {
      const path = f.path.value.trim();
      const seq = ++detectSeq;
      const kind = path ? await LD.call("detect", { path }).catch(() => "") : "";
      if (seq !== detectSeq) return;
      if (kind) f.type.value = kind;
      $("#detected-type").textContent = kind ? `· detected ${TYPES[kind]?.label || kind}` : path ? "· couldn't detect, pick one" : "";
      update();
    };

    const update = () => {
      $$(".segment", form).forEach((b) => b.classList.toggle("active", b.dataset.mode === current));
      $$("[data-for]", form).forEach((el) => (el.hidden = el.dataset.for !== current));
      $("#add-submit").innerHTML = { new: `${icon("sparkles")}Create app`, link: `${icon("link")}Link site`, clone: `${icon("download")}Clone & link` }[current];
      const kind = selectedType();
      $("#php-field").hidden = (kind !== "" && kind !== "laravel") || !managed();
      const www = (state.settings.LARAVEL_SITES_DIR || "").replace(/[\\/]+$/, "");
      const path = f.path.value.trim().replace(/[\\/]+$/, "");
      const parent = path.replace(/[\\/][^\\/]*$/, "");
      $("#www-dir").textContent = www.replace(state.home, "~");
      // Already directly inside www: nothing to move.
      if (current === "link") $("#placement-field").hidden = !path || parent === www;
      $("#php-hint").textContent = current === "clone" ? "(used if it's a Laravel app)" : "";
      const name = f.name.value.trim();
      const domain = f.domain.value.trim().toLowerCase() || (name ? `${name}.test` : "");
      f.domain.placeholder = name ? `${name}.test` : "my-app.test";
      f.domain.closest(".field").hidden = !managed();
      $("#domain-preview").innerHTML = !managed() ? (name ? "It gets its own <b>localhost</b> port — press ▶ to start it." : "")
        : domain ? `Will be available at <b>http://${esc(domain)}</b>` : "";
    };

    const autoName = (source) => {
      if (nameTouched || !source) return;
      f.name.value = slugify(source.split(/[\\/]/).filter(Boolean).pop() || "");
      update();
    };

    $$(".segment", form).forEach((b) => b.addEventListener("click", () => { current = b.dataset.mode; update(); }));
    f.name.addEventListener("input", () => { nameTouched = true; f.name.value = f.name.value.toLowerCase().replace(/\s+/g, "-"); update(); });
    f.domain.addEventListener("input", update);
    let detectTimer = null;
    f.path.addEventListener("input", () => { autoName(f.path.value); clearTimeout(detectTimer); detectTimer = setTimeout(detect, 350); });
    f.type.addEventListener("change", update);
    f.path.addEventListener("input", update);
    $$("[name=framework]", form).forEach((r) => r.addEventListener("change", update));
    f.repo.addEventListener("input", () => autoName(f.repo.value));
    $("[data-browse]", form).addEventListener("click", async () => {
      const path = await api("pick_folder", { title: "Choose a project folder", current: f.path.value || state.settings.LARAVEL_SITES_DIR || state.home });
      if (path) { f.path.value = path; autoName(path); detect(); }
    });
    $("[data-dismiss]", form).addEventListener("click", closeModal);

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      $$(".invalid", form).forEach((el) => el.classList.remove("invalid"));
      const params = { name: f.name.value.trim(), php: f.php.value, domain: f.domain.value.trim().toLowerCase(), type: selectedType() || "laravel" };
      const errors = [];
      if (!NEW_NAME_RE.test(params.name)) errors.push([f.name, "Use lowercase letters, numbers, dashes and dots."]);
      if (state.sites.some((s) => s.linked && s.name === params.name)) errors.push([f.name, `A site called “${params.name}” already exists.`]);
      if (params.domain && !DOMAIN_RE.test(params.domain)) errors.push([f.domain, "That doesn't look like a domain (e.g. shop.test)."]);
      if (current === "link") {
        params.path = f.path.value.trim();
        params.placement = $("#placement-field").hidden ? "keep" : (form.querySelector("[name=placement]:checked")?.value || "keep");
        if (!params.path) errors.push([f.path, "Choose the project folder."]);
      }
      if (current === "clone") {
        params.repo = f.repo.value.trim();
        params.token = f.token.value;
        if (!/^(https?:\/\/|ssh:\/\/|git@)\S+$/.test(params.repo)) errors.push([f.repo, "Enter an https:// or git@ repository URL."]);
      }
      if (errors.length) {
        errors.forEach(([el]) => el.classList.add("invalid"));
        errors[0][0].focus();
        toast("error", errors[0][1]);
        return;
      }
      const task = await runAction(current === "new" ? "create" : current, params);
      if (task) closeModal();
    });

    update();
    if (prefill.path) { autoName(prefill.path); detect(); }
  });
}

/* ── events ─────────────────────────────────────────────────────────────── */
function siteFromEvent(target) {
  const row = target.closest("[data-site]");
  return row ? row.dataset.site : state.drawer.name;
}

document.addEventListener("click", async (e) => {
  const t = e.target;

  const nav = t.closest(".nav-item");
  if (nav) return setView(nav.dataset.view);

  const open = t.closest("[data-open]");
  if (open) { e.stopPropagation(); return openOn(open.dataset.open, siteFromEvent(open)); }

  const openUrl = t.closest("[data-open-url]");
  if (openUrl) {
    e.stopPropagation();
    return LD.call("open", { target: "url", url: openUrl.dataset.openUrl });
  }

  const openDb = t.closest("[data-open-db]");
  if (openDb) {
    e.stopPropagation();
    closeDrawer();
    setView("database");
    window.Database?.openSite(openDb.dataset.openDb);
    return;
  }

  const linkBtn = t.closest("[data-link-site]");
  if (linkBtn) {
    const site = siteByName(siteFromEvent(linkBtn));
    return addSiteModal("link", { path: site.path, name: slugify(site.name), type: site.type });
  }

  const add = t.closest("[data-add]");
  if (add) return addSiteModal(add.dataset.add);

  const row = t.closest(".site-row[data-site]");
  if (row) return state.drawer.name === row.dataset.site ? closeDrawer() : openDrawer(row.dataset.site);

  if (t.closest("[data-close-drawer]") || t.id === "drawer-scrim") return tryCloseDrawer();

  const tab = t.closest("[data-tab]");
  if (tab) {
    if (state.drawer.tab === "env" && tab.dataset.tab !== "env" && window.EnvEditor?.dirty()
        && !(await confirmModal({ title: "Discard changes?", message: "You have unsaved environment variables.", confirm: "Discard", danger: true }))) return;
    state.drawer.tab = tab.dataset.tab;
    return renderDrawer();
  }

  if (t.closest("[data-log-source]")) {
    state.drawer.logSource = state.drawer.logSource === "app" ? "laravel" : "app";
    return renderDrawer();
  }

  const copy = t.closest("[data-copy]");
  if (copy) return copyText(copy.dataset.copy);

  const name = state.drawer.name;

  const action = t.closest("[data-action]");
  if (action) {
    const kind = action.dataset.action;
    if (kind === "delete") {
      const ok = await confirmModal({
        title: `Delete ${name}?`, danger: true, confirm: "Delete forever", requireText: name,
        message: `This permanently deletes <b>${esc(siteByName(name)?.display_path)}</b>, its database and its Nginx config.`,
      });
      if (!ok) return;
    }
    if (kind === "unlink") {
      const ok = await confirmModal({ title: `Unlink ${name}?`, confirm: "Unlink", message: "The site stops being served. Your files and database are kept and you can link it again later." });
      if (!ok) return;
    }
    if (kind === "delete" || kind === "unlink") closeDrawer();
    return runAction(kind, { name });
  }

  const appBtn = t.closest("[data-app]");
  if (appBtn) {
    e.stopPropagation();
    const target = siteFromEvent(appBtn);
    const op = appBtn.dataset.app;
    appBtn.disabled = true;
    try {
      await LD.call(`app_${op}`, { name: target });
      toast("success", `${target} ${{ start: "started", stop: "stopped", restart: "restarted" }[op]}`,
        op === "stop" ? "" : `http://${siteByName(target)?.domain}`);
    } catch (err) {
      toast("error", `Couldn't ${op} ${target}`, err.message);
      if (op !== "stop") {  // show the output so the reason is visible
        if (state.drawer.name === target) { state.drawer.tab = "logs"; renderDrawer(); } else openDrawer(target, "logs");
      }
    }
    return refreshSites();
  }

  const appRun = t.closest("[data-app-run]");
  if (appRun) return runAction(appRun.dataset.appRun, { name });

  const script = t.closest("[data-script]");
  if (script) return runAction("app-script", { name, script: script.dataset.script });

  const manage = t.closest("[data-manage]");
  if (manage) return runAction("manage", { name, args: manage.dataset.manage });

  if (t.closest("[data-app-reset]")) {
    await api("app_config", { name, mode: siteByName(name).mode, command: "" });
    toast("success", "Command reset to default");
    return refreshSites();
  }

  const worker = t.closest("[data-worker]");
  if (worker) return runAction("worker", { name, op: worker.dataset.worker }, { show: false });

  const reverb = t.closest("[data-reverb]");
  if (reverb) return runAction("reverb", { name, op: reverb.dataset.reverb }, { show: false });

  const git = t.closest("[data-git]");
  if (git) return runAction("git", { name, op: git.dataset.git });

  const artisan = t.closest("[data-artisan]");
  if (artisan) {
    if (artisan.dataset.confirm && !(await confirmModal({ title: `Run ${artisan.dataset.artisan}?`, message: esc(artisan.dataset.confirm), confirm: "Run", danger: true }))) return;
    return runAction("artisan", { name, args: artisan.dataset.artisan });
  }

  const composer = t.closest("[data-composer]");
  if (composer) return runAction("composer", { name, args: composer.dataset.composer });

  const log = t.closest("[data-log]");
  if (log) {
    if (log.dataset.log === "clear") await api("clear_log", { name });
    return loadLog(true);
  }

  const service = t.closest("[data-service]");
  if (service) return runAction("service", { unit: service.dataset.unit, op: service.dataset.service }, { show: false });

  const services = t.closest("[data-services]");
  if (services) return runAction("services", { op: services.dataset.services });

  const task = t.closest("[data-task]");
  if (task) { state.activeTask = task.dataset.task; renderTasks(); const out = $("#task-output"); out.scrollTop = out.scrollHeight; return; }

  const cancel = t.closest("[data-cancel]");
  if (cancel) return api("cancel", { id: cancel.dataset.cancel });

  const pick = t.closest("[data-pick]");
  if (pick) {
    const input = $("#settings-form").elements[pick.dataset.pick];
    const path = await api("pick_folder", { title: "Choose your www folder", current: input.value });
    if (path) input.value = path;
  }
});

document.addEventListener("submit", (e) => {
  const form = e.target;
  if (form.matches("[data-php-form]")) {
    e.preventDefault();
    runAction("repair", { name: state.drawer.name, php: form.elements.php.value });
  }
  if (form.matches("[data-artisan-form]")) {
    e.preventDefault();
    const args = form.elements.args.value.trim().replace(/^(php\s+)?artisan\s+/, "");
    if (!args) return;
    runAction("artisan", { name: state.drawer.name, args });
    form.elements.args.value = "";
  }
  if (form.matches("[data-manage-form]")) {
    e.preventDefault();
    const args = form.elements.args.value.trim().replace(/^(python3?\s+)?manage\.py\s+/, "");
    if (!args) return;
    runAction("manage", { name: state.drawer.name, args });
    form.elements.args.value = "";
  }
  if (form.matches("[data-app-config]")) {
    e.preventDefault();
    const site = siteByName(state.drawer.name);
    const mode = form.elements.mode.value;
    // Switching mode without editing the command picks that mode's default.
    const command = mode !== site.mode && form.elements.command.value === site.command ? "" : form.elements.command.value;
    api("app_config", { name: site.name, mode, command }).then(() => {
      toast("success", "Saved", site.running ? "Restart the app to use the new command." : "");
      refreshSites();
    });
  }
  if (form.id === "settings-form") { e.preventDefault(); saveSettings(); }
});

document.addEventListener("change", (e) => {
  const select = e.target;
  if (!select.matches("[data-app-config] [name=mode]")) return;
  const defaults = state.drawer.details?.default_commands || {};
  const input = select.form.elements.command;
  if (!siteByName(state.drawer.name)?.custom_command && defaults[select.value]) input.value = defaults[select.value];
});

$("#site-search").addEventListener("input", (e) => { state.filter = e.target.value; renderSites(); });
$("#add-site").addEventListener("click", () => addSiteModal("new"));
$("#refresh-sites").addEventListener("click", () => { refreshSites(); refreshServices(); });
$("#activity-toggle").addEventListener("click", () => ($("#activity").classList.contains("open") ? closeActivity() : openActivity()));
$("#activity-close").addEventListener("click", closeActivity);
$("#save-settings").addEventListener("click", saveSettings);

document.addEventListener("keydown", (e) => {
  const ctrl = e.ctrlKey || e.metaKey;
  if (e.key === "Escape") {
    if (!$("#modal-root").hidden) return closeModal();
    if ($("#activity").classList.contains("open")) return closeActivity();
    if ($("#site-drawer").classList.contains("open")) return tryCloseDrawer();
  }
  if (!$("#modal-root").hidden) return;
  if (ctrl && e.key.toLowerCase() === "n" && state.view === "sites") { e.preventDefault(); addSiteModal("new"); }
  if (ctrl && e.key.toLowerCase() === "f" && state.view !== "database") { e.preventDefault(); setView("sites"); $("#site-search").focus(); }
  if (ctrl && e.key.toLowerCase() === "r") { e.preventDefault(); refreshSites(); refreshServices(); }
  if (ctrl && e.key === "`") { e.preventDefault(); $("#activity").classList.contains("open") ? closeActivity() : openActivity(); }
  if (ctrl && ["1", "2", "3", "4", "5"].includes(e.key)) { e.preventDefault(); setView(["sites", "database", "servers", "services", "settings"][+e.key - 1]); }
});

/* ── boot ───────────────────────────────────────────────────────────────── */
async function boot() {
  $$("[data-icon]").forEach((el) => (el.outerHTML = icon(el.dataset.icon)));
  renderSites();
  if (!window.webkit?.messageHandlers?.ld && !window.pywebview?.api) {
    // pywebview (macOS/Windows) injects its bridge just after the page loads.
    await new Promise((resolve) => { window.addEventListener("pywebviewready", resolve, { once: true }); setTimeout(resolve, 1500); });
  }
  try {
    const init = await LD.call("init");
    Object.assign(state, {
      home: init.home, settings: init.settings, prefs: init.prefs, editors: init.editors, mode: init.mode || "managed",
      platform: init.platform || "linux", phpVersions: init.php_versions, tray: init.tray, sites: init.sites,
      services: init.services, loaded: true,
    });
    document.documentElement.dataset.platform = state.platform;
    if (init.config_dir) $("#settings-subtitle").textContent = `Saved to ${init.config_dir}`;
    if (!managed()) {
      $$("[data-services]").forEach((b) => (b.hidden = true));
      $("#view-services h1").textContent = "Tools";
      $("#view-services .subtitle").textContent = "What Laravel Dev uses from your PATH.";
      $("#php-section-title").hidden = true;
      $(".nav-item[data-view=services]").lastChild.textContent = "Tools";
    }
    init.tasks.forEach((t) => onTaskEvent(t, false));
    $("#version").textContent = init.version ? `v${init.version}` : "";
  } catch (err) {
    state.loaded = true;
    toast("error", "Couldn't load", err.message);
  }
  applyTheme();
  renderSites();
  renderServices();
  renderTasks();

  setInterval(() => { if (document.visibilityState === "visible") refreshServices(); }, 10000);
  setInterval(() => { if (document.visibilityState === "visible" && !$("#activity").classList.contains("open")) renderTasks(); }, 30000);
}

/* ── demo backend: lets you open ui/web/index.html in a browser to work on the design ── */
const Demo = {
  sites: [
    { name: "shop", type: "laravel", path: "/home/you/Sites/shop", display_path: "~/Sites/shop", domain: "shop.test", url: "http://shop.test", linked: true, exists: true, php: "8.4", branch: "main", worker: true },
    { name: "blog", type: "laravel", path: "/home/you/Sites/blog", display_path: "~/Sites/blog", domain: "blog.test", url: "http://blog.test", linked: true, exists: true, php: "8.3", branch: "feature/comments", worker: false },
    { name: "crm-api", type: "laravel", path: "/home/you/code/crm/api", display_path: "~/code/crm/api", domain: "api.crm.test", url: "http://api.crm.test", linked: true, exists: true, php: "8.4", branch: "", worker: false },
    { name: "storefront", type: "nuxt", type_label: "Nuxt", path: "/home/you/Sites/storefront", display_path: "~/Sites/storefront", domain: "storefront.test", url: "http://storefront.test", linked: true, exists: true, php: "", branch: "main", worker: false, port: "4102", running: true, mode: "dev", command: "npm run dev -- --port {port}", custom_command: false },
    { name: "admin-panel", type: "django", type_label: "Django", path: "/home/you/code/admin", display_path: "~/code/admin", domain: "admin.test", url: "http://admin.test", linked: true, exists: true, php: "", branch: "", worker: false, port: "4103", running: false, mode: "dev", command: "{py} manage.py runserver 127.0.0.1:{port}", custom_command: false },
    { name: "playground", type: "laravel", path: "/home/you/Sites/playground", display_path: "~/Sites/playground", domain: "playground.test", url: "http://playground.test", linked: false, exists: true, php: "", branch: "", worker: false },
  ],
  services: [
    { unit: "nginx", label: "Nginx", description: "Web server", kind: "core", status: "active" },
    { unit: "mariadb", label: "Database", description: "MySQL / MariaDB", kind: "core", status: "active" },
    { unit: "php8.4-fpm", label: "PHP 8.4 FPM", description: "PHP FastCGI", kind: "core", status: "active" },
    { unit: "redis-server", label: "Redis", description: "Cache & queues", kind: "extra", status: "inactive" },
    { unit: "supervisor", label: "Supervisor", description: "Queue workers", kind: "extra", status: "active" },
  ],
  handle(id, method, params) {
    const ok = (data) => setTimeout(() => LD.resolve(id, { ok: true, data }), 120);
    const site = this.sites.find((s) => s.name === params.name);
    switch (method) {
      case "init": return ok({ version: "1.1.0-demo", home: "/home/you", settings: { LARAVEL_SITES_DIR: "/home/you/Sites", DB_TYPE: "mysql", DB_HOST: "127.0.0.1", DB_PORT: "3306", DB_USER: "root", DB_PASSWORD: "" }, prefs: { theme: "system", close_to_tray: true, editor: "code", default_php: "8.4", autostart: false }, php_versions: ["8.3", "8.4"], editors: [{ bin: "code", label: "VS Code" }], tray: true, sites: this.sites, services: this.services, tasks: [] });
      case "sites": return ok(this.sites);
      case "services": return ok(this.services);
      case "site": return ok({ ...site, scripts: site.type === "nuxt" ? { dev: "nuxt dev", build: "nuxt build", generate: "nuxt generate", lint: "eslint ." } : {}, package_manager: site.type === "django" ? "" : "npm", python: site.type === "django" ? "/home/you/code/admin/.venv/bin/python" : "", has_deps: true, deps_installed: site.type !== "django", default_commands: { dev: site.command, prod: "npm run preview" }, laravel: "12.3.0", worker_configured: site.name === "shop", has_env: true, git: site.branch ? { branch: site.branch, upstream: true, ahead: 1, behind: 2, changes: 3 } : null });
      case "log": return ok({ exists: true, text: "[2026-10-22 10:01:12] local.INFO: Order 1042 created\n[2026-10-22 10:02:40] local.WARNING: Slow query (1.2s)\n[2026-10-22 10:03:05] local.ERROR: Call to undefined method App\\Models\\Order::total()" });
      case "run": {
        const task = { id: String(Date.now()), title: `${params.action} ${params.params.name || params.params.unit || ""}`.trim(), status: "running", started: Date.now() / 1000 };
        ok(task);
        setTimeout(() => LD.onEvent({ type: "task", task }), 150);
        ["Creating project...\n", "Installing dependencies (lock file)\n", "  - Installing laravel/framework (v12.3.0)\n", "Configuring Nginx...\n", "Project Ready\n"].forEach((line, i) =>
          setTimeout(() => LD.onEvent({ type: "output", id: task.id, text: line }), 400 + i * 350));
        setTimeout(() => LD.onEvent({ type: "task", task: { ...task, status: "success", code: 0 }, done: true }), 2400);
        return;
      }
      case "save": return ok({ settings: params.settings, prefs: params.prefs });
      case "pick_folder": return ok("/home/you/code/new-app");
      case "detect": return ok(params.path.includes("nuxt") ? "nuxt" : "laravel");
      default: return ok(true);
    }
  },
};

boot();
