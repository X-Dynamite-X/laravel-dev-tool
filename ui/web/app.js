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
  filter: '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
  pulse: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
  layers: '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
  zap: '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
  cpu: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
  share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  bug: '<path d="m8 2 1.88 1.88"/><path d="M14.12 3.88 16 2"/><path d="M9 7.13v-1a3 3 0 1 1 6 0v1"/><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6"/><path d="M12 20v-9"/><path d="M6.53 9C4.6 8.8 3 7.1 3 5"/><path d="M6 13H2"/><path d="M3 21c0-2.1 1.7-3.9 3.8-4"/><path d="M20.97 5c0 2.1-1.6 3.8-3.5 4"/><path d="M22 13h-4"/><path d="M17.2 17c2.1.1 3.8 1.9 3.8 4"/>',
  activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
  sparkles: '<path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/>',
  mic: '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v5M8 22h8"/>',
  loader: '<path d="M12 2v4M12 18v4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M2 12h4M18 12h4M4.9 19.1l2.8-2.8M16.3 7.7l2.8-2.8"/>',
  alert: '<circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/>',
  cloud: '<path d="M17.5 19H9a7 7 0 1 1 6.7-9h1.8a4.5 4.5 0 1 1 0 9z"/>',
  arrow_left: '<path d="M19 12H5M12 19l-7-7 7-7"/>',
  tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><path d="M7 7h.01"/>',
  star: '<polygon points="12 2 15.1 8.3 22 9.3 17 14.1 18.2 21 12 17.8 5.8 21 7 14.1 2 9.3 8.9 8.3"/>',
  "layout-grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
  save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><path d="M17 21v-8H7v8M7 3v5h8"/>',
  spinner: '<path d="M21 12a9 9 0 1 1-6.2-8.6"/>',
  unlock: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>',
  box: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/>',
  chart: '<path d="M3 3v18h18"/><path d="M8 17v-5M13 17V8M18 17v-8"/>',
  "check-circle": '<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>',
  "arrow-up": '<path d="M12 19V5M5 12l7-7 7 7"/>',
  "chevron-right": '<path d="m9 18 6-6-6-6"/>',
  "external-link": '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6M10 14 21 3"/>',
  "eye-off": '<path d="M10.6 5.1A10.6 10.6 0 0 1 12 5c6.4 0 10 7 10 7a17 17 0 0 1-2.7 3.5M6.6 6.6A17 17 0 0 0 2 12s3.6 7 10 7a10 10 0 0 0 5.4-1.6M14.1 14.1a3 3 0 0 1-4.2-4.2M2 2l20 20"/>',
  "git-merge": '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>',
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
  history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5M12 7v5l4 2"/>',
  "rotate-ccw": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  qrcode: '<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/>',
  git: '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 9v12"/><path d="M18 15a9 9 0 0 0-9-9H6"/>',
  minus: '<path d="M5 12h14"/>',
  maximize: '<path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3m0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/>',
  sidebar: '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 3v18"/>',
  map: '<polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><line x1="9" y1="3" x2="9" y2="18"/><line x1="15" y1="6" x2="15" y2="21"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
  external: '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>',
  camera: '<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3z"/><circle cx="12" cy="13" r="3"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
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
  node_ssr: { label: "Node SSR", color: "#5fa04e" },
  django: { label: "Django", color: "#3776ab" },
  fastapi: { label: "FastAPI", color: "#059669" },
  python: { label: "Python", color: "#3776ab" },
  docker: { label: "Docker", color: "#0db7ed" },
  static: { label: "Static SPA", color: "#a855f7" },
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
    if (event.type === "dump") window.LaravelDev?.onDumpEvent(event.dump);
    if (event.type === "perf_request") window.LaravelDev?.onPerfEvent(event);
    if (event.type === "studio") window.LaravelDev?.onStudioEvent(event);
    if (event.type === "ai_hub") window.AIPanel?.onEvent(event);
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
  uptime: {},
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
  // The site workspace occupies the main area; leave it when navigating to a
  // global page from the persistent sidebar.
  if (view !== "sites" && state.drawer.name) closeDrawer();
  state.view = view;
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $$(".view").forEach((v) => (v.hidden = v.id !== `view-${view}`));
  if (view === "services") managed() ? refreshServices() : renderTools();
  if (view === "settings") renderSettings();
  if (view === "servers") window.Servers?.show();
  if (view === "cloudflare") window.Cloudflare?.show();
  if (view === "github") window.GitHub?.show();
  if (view === "containers") window.Containers?.show();
  if (view === "mcp") window.McpHub?.show();
  if (view === "database") window.Database?.show();
  if (view === "api-client") window.ApiClient?.show();
}

/* ── sites ──────────────────────────────────────────────────────────────── */
function sortSitesList(list) {
  const sort = state.prefs?.site_sort || "name";
  return [...list].sort((a, b) => {
    if (sort === "php") return (a.php || "").localeCompare(b.php || "");
    if (sort === "node") return (a.node_version || "").localeCompare(b.node_version || "");
    if (sort === "path") return (a.path || "").localeCompare(b.path || "");
    return (a.name || "").localeCompare(b.name || "");
  });
}

function isFavorite(name) {
  return Array.isArray(state.prefs?.favorites) && state.prefs.favorites.includes(name);
}

function toggleFavorite(name) {
  if (!state.prefs) state.prefs = {};
  if (!Array.isArray(state.prefs.favorites)) state.prefs.favorites = [];
  const idx = state.prefs.favorites.indexOf(name);
  if (idx >= 0) {
    state.prefs.favorites.splice(idx, 1);
  } else {
    state.prefs.favorites.push(name);
  }
  savePrefs();
  renderSites();
}

function isGroupCollapsed(key) {
  return Array.isArray(state.prefs?.collapsed_groups) && state.prefs.collapsed_groups.includes(key);
}

function toggleGroupCollapse(key) {
  if (!state.prefs) state.prefs = {};
  if (!Array.isArray(state.prefs.collapsed_groups)) state.prefs.collapsed_groups = [];
  const idx = state.prefs.collapsed_groups.indexOf(key);
  if (idx >= 0) {
    state.prefs.collapsed_groups.splice(idx, 1);
  } else {
    state.prefs.collapsed_groups.push(key);
  }
  savePrefs();
  renderSites();
}

function renderSites() {
  const body = $("#sites-body");
  const linked = state.sites.filter((s) => s.linked);
  const unlinked = state.sites.filter((s) => !s.linked);
  $("#nav-sites-count").textContent = linked.length || "";
  const dir = (state.settings.LARAVEL_SITES_DIR || "").replace(state.home, "~");
  const countLabel = t(linked.length === 1 ? "site_single" : "site_plural", linked.length === 1 ? "site" : "sites");
  const folderLabel = t("www_folder", "www folder");
  $("#sites-subtitle").innerHTML = `${linked.length} ${countLabel} · ${folderLabel} <bdi>${esc(dir)}</bdi>`;

  const sortSelect = $("#site-sort");
  if (sortSelect && state.prefs?.site_sort) {
    sortSelect.value = state.prefs.site_sort;
  }

  if (!state.loaded) {
    body.innerHTML = `<div class="site-list">${'<div class="skeleton"></div>'.repeat(4)}</div>`;
    return;
  }

  if (!state.sites.length) {
    body.innerHTML = `
      <div class="empty">
        <div class="empty-icon">${icon("sparkles")}</div>
        <h2>${t("no_sites_yet", "No sites yet")}</h2>
        <p>Create a fresh Laravel, Next.js, Nuxt or Django app, link a project you already have, or clone one from Git. ${managed() ? "Each gets its own <b>.test</b> domain." : "Each runs on its own localhost port."}</p>
        <div class="actions">
          <button class="btn primary" data-add="new">${icon("plus")}${t("new_project", "New project")}</button>
          <button class="btn" data-add="link">${icon("folder")}${t("link_folder", "Link folder")}</button>
          <button class="btn" data-add="clone">${icon("branch")}${t("clone_repo", "Clone repo")}</button>
        </div>
      </div>`;
    return;
  }

  const q = state.filter.trim().toLowerCase();
  const match = (s) => !q || [s.name, s.domain, s.path].some((v) => v.toLowerCase().includes(q));
  const shownLinked = sortSitesList(linked.filter(match));
  const shownUnlinked = sortSitesList(unlinked.filter(match));

  const favorites = shownLinked.filter((s) => isFavorite(s.name));
  const nonFavorites = shownLinked.filter((s) => !isFavorite(s.name));
  const isGrid = state.prefs?.site_view === "grid";
  if (isGrid) loadPreviews();
  const containerClass = isGrid ? "site-grid" : "site-list";
  const renderItem = isGrid ? siteCard : siteRow;

  let html = "";

  if (favorites.length) {
    const collapsed = isGroupCollapsed("favorites");
    html += `
      <div class="group-header-collapsible" data-toggle-group="favorites">
        ${icon("star")} <span style="flex:1;">${t("favorites", "Favorites")} (${favorites.length})</span>
        <span style="font-size:11px;opacity:0.7;">${collapsed ? "▶" : "▼"}</span>
      </div>`;
    if (!collapsed) {
      html += `<div class="${containerClass}" style="margin-bottom:18px">${favorites.map(renderItem).join("")}</div>`;
    }
  }

  if (nonFavorites.length) {
    if (favorites.length) {
      const collapsed = isGroupCollapsed("linked");
      html += `
        <div class="group-header-collapsible" data-toggle-group="linked">
          ${icon("globe")} <span style="flex:1;">${t("sites", "Sites")} (${nonFavorites.length})</span>
          <span style="font-size:11px;opacity:0.7;">${collapsed ? "▶" : "▼"}</span>
        </div>`;
      if (!collapsed) {
        html += `<div class="${containerClass}">${nonFavorites.map(renderItem).join("")}</div>`;
      }
    } else {
      html += `<div class="${containerClass}">${nonFavorites.map(renderItem).join("")}</div>`;
    }
  }

  if (shownUnlinked.length) {
    const collapsed = isGroupCollapsed("unlinked");
    html += `<div class="group-header-collapsible" data-toggle-group="unlinked" style="margin-top:${shownLinked.length ? 24 : 0}px">
               ${icon("folder")} <span style="flex:1;">${t("found_in_not_linked", "Found in")} <bdi>${esc(dir)}</bdi> ${t("not_linked_suffix", "but not linked")} (${shownUnlinked.length})</span>
               <span style="font-size:11px;opacity:0.7;">${collapsed ? "▶" : "▼"}</span>
             </div>`;
    if (!collapsed) {
      html += `<div class="${containerClass}">${shownUnlinked.map(renderItem).join("")}</div>`;
    }
  }

  if (!html) html = `<div class="empty"><h2>${t("no_matches", "No matches")}</h2><p>${t("nothing_matches", "Nothing matches")} “${esc(state.filter)}”.</p></div>`;
  body.innerHTML = html;
}

function uptimeChip(site) {
  const u = state.uptime?.[site.name];
  if (!u || typeof u.up !== "boolean") return "";
  if (u.up) {
    return `<span class="chip ok sm" title="HTTP ${esc(String(u.status || 200))} · ${esc(String(u.latency_ms ?? 0))}ms"><span class="dot on"></span>${esc(String(u.latency_ms ?? 0))}ms</span>`;
  }
  return `<span class="chip danger sm" title="Site unreachable (HTTP ${esc(String(u.status || 0))})"><span class="dot off"></span>Down</span>`;
}

/* Choices made in the interface itself (the Settings form saves the others). */
const UI_PREFS = ["favorites", "collapsed_groups", "site_view", "site_sort", "quick_actions", "auto_dev_sites"];
function savePrefs() {
  const prefs = Object.fromEntries(UI_PREFS.filter((k) => k in state.prefs).map((k) => [k, state.prefs[k]]));
  return api("save", { prefs }).catch(() => {});
}

async function loadPreviews() {
  if (state.previews) return;
  state.previews = {};
  try {
    const res = await LD.call("site_previews");
    state.previews = res.previews || {};
    state.previewsSupported = Boolean(res.supported);
    renderSites();
  } catch (_) { /* cards simply have no picture */ }
}

async function takePreview(name) {
  if (state.previewBusy) return;
  state.previewBusy = name;
  renderSites();
  try {
    const res = await LD.call("site_preview_capture", { name });
    if (res?.ok) state.previews[name] = res.image;
    else toast("error", t("site_preview_failed", "Couldn't take the preview"), res?.error || "");
  } catch (err) {
    toast("error", t("site_preview_failed", "Couldn't take the preview"), err.message);
  } finally {
    state.previewBusy = "";
    renderSites();
  }
}

function siteCard(site) {
  const selected = state.drawer.name === site.name ? "selected" : "";
  const chips = [];
  if (!site.exists) chips.push(`<span class="chip warn">${icon("alert")}Missing</span>`);
  if (site.type !== "laravel") chips.push(typeChip(site));
  if (site.linked && site.php) chips.push(`<span class="chip php">PHP ${esc(site.php)}</span>`);
  if (site.linked) {
    const up = uptimeChip(site);
    if (up) chips.push(up);
  }
  if (site.branch) chips.push(`<span class="chip branch">${icon("branch")}${esc(site.branch)}</span>`);
  if (site.ssl) chips.push(`<span class="chip ok">${icon("lock")}HTTPS</span>`);
  if (site.tunnel?.active) chips.push(`<span class="chip ok">${icon("cloud")}Tunnel</span>`);

  const favActive = isFavorite(site.name);
  const favBtn = `<button class="btn ghost icon-btn sm fav-btn" data-fav="${esc(site.name)}" title="${favActive ? t('favorite_remove') : t('favorite_add')}" style="${favActive ? 'color:#eab308;' : 'opacity:0.4;'}">${icon("star")}</button>`;

  const power = runsServer(site) && site.linked && site.exists
    ? `<button class="btn ghost icon-btn sm ${site.running ? "" : "accent"}" data-app="${site.running ? "stop" : "start"}" title="${site.running ? "Stop" : "Start"}" aria-label="${site.running ? "Stop" : "Start"}">${icon(site.running ? "stop" : "play")}</button>`
    : "";

  const actions = site.linked
    ? `${power}<button class="btn ghost icon-btn sm" data-open="browser" title="Open in browser">${icon("browser")}</button>
       <button class="btn ghost icon-btn sm" data-open="editor" title="Open in editor">${icon("code")}</button>
       <button class="btn ghost icon-btn sm" data-open="folder" title="Open folder">${icon("folder")}</button>
       <button class="btn ghost icon-btn sm" data-open="terminal" title="Open terminal">${icon("terminal")}</button>`
    : site.parked
      ? `<button class="btn ghost icon-btn sm" data-open="browser" title="Open in browser">${icon("browser")}</button>
         <button class="btn sm" data-link-site>${icon("link")}${t("link", "Link")}</button>`
      : `<button class="btn sm" data-link-site>${icon("link")}${t("link", "Link")}</button>`;

  const shot = state.previews?.[site.name];
  const canShoot = state.previewsSupported && site.linked && site.exists;
  const preview = shot || canShoot
    ? `<div class="site-preview ${shot ? "" : "no-shot"}">
        ${shot ? `<img src="${esc(shot)}" alt="" loading="lazy">` : ""}
        ${canShoot ? `<button class="btn sm icon-btn site-preview-btn" data-preview="${esc(site.name)}" ${state.previewBusy === site.name ? "disabled" : ""} title="${esc(t("site_preview_take", "Take a preview picture"))}" aria-label="${esc(t("site_preview_take", "Take a preview picture"))}">${icon(state.previewBusy === site.name ? "loader" : "camera", state.previewBusy === site.name ? "spin" : "")}</button>` : ""}
      </div>`
    : "";

  return `
    <div class="site-card ${selected} ${site.exists ? "" : "missing"}" data-site="${esc(site.name)}">
      ${preview}
      <div class="site-card-header">
        ${avatar(site.name)}
        <div class="site-card-title">
          <div class="site-name">${esc(site.name)}</div>
          <div class="site-meta">
            ${site.linked || site.parked ? `<a class="link" data-open="browser">${esc(site.domain)}</a>` : `<span class="path">${esc(site.display_path)}</span>`}
          </div>
        </div>
        ${favBtn}
      </div>
      <div class="site-chips" style="margin:10px 0 6px">${chips.join("")}</div>
      <div class="site-card-actions">${actions}</div>
    </div>`;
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
  if (site.parked) {
    chips.push(`<span class="chip ok" title="Valet-style Parked directory">${icon("sparkles")}${t("parked_badge", "Parked")}</span>`);
  }
  if (site.ssl) {
    chips.push(`<span class="chip ok" title="HTTPS SSL active">${icon("lock")}HTTPS</span>`);
  }
  if (site.worker) {
    chips.push(`<span class="chip ok" title="Queue worker running"><span class="dot on"></span>Queue</span>`);
  } else if (site.worker_configured) {
    chips.push(`<span class="chip muted" title="Queue worker stopped"><span class="dot off"></span>Queue</span>`);
  }
  if (site.cron) {
    chips.push(`<span class="chip ok" title="Cron scheduler active">${icon("clock")}Cron</span>`);
  }
  if (site.log_errors_today && site.log_errors_today > 0) {
    chips.push(`<span class="chip danger" title="${site.log_errors_today} error(s) logged today">${icon("alert")}${site.log_errors_today} err</span>`);
  }
  if (site.reverb?.installed) {
    if (site.reverb.running) {
      chips.push(`<span class="chip ok" title="Reverb WebSocket running on port ${esc(site.reverb.port)}"><span class="dot on"></span>Reverb :${esc(site.reverb.port)}</span>`);
    } else {
      chips.push(`<span class="chip muted" title="Reverb WebSocket stopped"><span class="dot off"></span>Reverb</span>`);
    }
  }

  if (site.tunnel?.active) {
    chips.push(`<span class="chip ok" title="Cloudflare Public Tunnel active: ${esc(site.tunnel.url)}"><span class="dot on"></span>${icon("cloud")}Tunnel</span>`);
  }
  if (site.linked) {
    const up = uptimeChip(site);
    if (up) chips.push(up);
  }

  if (site.perf) {
    if (site.perf.errors_5xx > 0) {
      chips.push(`<span class="chip danger" title="${site.perf.errors_5xx} 5xx server errors in recent requests">${icon("alert")}${site.perf.errors_5xx} 5xx</span>`);
    } else if (site.perf.p95 > 0) {
      chips.push(`<span class="chip sm ${site.perf.p95 > 250 ? 'warn' : 'ok'}" title="P95 latency: ${site.perf.p95}ms">${icon("activity")}${site.perf.p95}ms</span>`);
    }
  }

  const favActive = isFavorite(site.name);
  const favBtn = `<button class="btn ghost icon-btn sm fav-btn" data-fav="${esc(site.name)}" title="${favActive ? t('favorite_remove') : t('favorite_add')}" style="${favActive ? 'color:#eab308;' : 'opacity:0.4;'}">${icon("star")}</button>`;

  const power = runsServer(site) && site.linked && site.exists
    ? `<button class="btn ghost icon-btn sm ${site.running ? "" : "accent"}" data-app="${site.running ? "stop" : "start"}" title="${site.running ? "Stop" : "Start"}" aria-label="${site.running ? "Stop" : "Start"}">${icon(site.running ? "stop" : "play")}</button>`
    : "";
  const actions = site.linked
    ? `${favBtn}${power}<button class="btn ghost icon-btn sm" data-open="browser" title="Open in browser" aria-label="Open in browser">${icon("browser")}</button>
       <button class="btn ghost icon-btn sm" data-open="editor" title="Open in editor" aria-label="Open in editor">${icon("code")}</button>
       <button class="btn ghost icon-btn sm" data-open="folder" title="Open folder" aria-label="Open folder">${icon("folder")}</button>
       <button class="btn ghost icon-btn sm" data-open="terminal" title="Open terminal" aria-label="Open terminal">${icon("terminal")}</button>`
    : site.parked
      ? `<button class="btn ghost icon-btn sm" data-open="browser" title="Open in browser" aria-label="Open in browser">${icon("browser")}</button>
         <button class="btn sm" data-link-site>${icon("link")}${t("link", "Link")}</button>`
      : `<button class="btn sm" data-link-site>${icon("link")}${t("link", "Link")}</button>`;

  return `
    <div class="site-row ${selected} ${site.exists ? "" : "missing"}" data-site="${esc(site.name)}">
      ${avatar(site.name)}
      <div class="site-main">
        <div class="site-name">${esc(site.name)}</div>
        <div class="site-meta">
          ${site.linked || site.parked ? `<a class="link" data-open="browser">${esc(site.domain)}</a><span class="sep">·</span>` : ""}
          <span class="path" title="${esc(site.path)}">${esc(site.display_path)}</span>
        </div>
      </div>
      <div class="site-chips">${chips.join("")}</div>
      <div class="site-actions">${actions}</div>
    </div>`;
}

async function refreshSites(forceDrawer = false) {
  state.sites = await api("sites");
  state.loaded = true;
  renderSites();
  LD.call("sites_uptime").then((u) => {
    if (u?.ok && u.uptime) {
      state.uptime = u.uptime;
      renderSites();
    }
  }).catch(() => {});
  if (state.drawer.name) {
    if (state.sites.some((s) => s.name === state.drawer.name)) loadDrawer(forceDrawer);
    else closeDrawer();
  }
}

function siteByName(name) {
  return state.sites.find((s) => s.name === name);
}

function openOn(target, name) {
  if (target === "browser" && state.prefs?.auto_dev_sites?.includes(name)) {
    toast("info", t("auto_dev_starting", "Starting the dev server…"), name);
  }
  api("open", { target, name }).catch(() => {});
}

/* ── site drawer ────────────────────────────────────────────────────────── */
function openDrawer(name, tab = null) {
  let initialTab = tab;
  if (!initialTab) {
    try {
      initialTab = localStorage.getItem(`ld_site_tab_${name}`);
    } catch {}
  }
  state.drawer = { name, tab: initialTab || "overview", details: null, currentKey: null };
  $("#site-drawer").classList.add("open");
  $("#site-drawer").setAttribute("aria-hidden", "false");
  renderSites();
  renderDrawer(true);
  loadDrawer(false);
}

async function tryCloseDrawer() {
  try {
    if (window.EnvEditor?.dirty()) {
      const ok = await confirmModal({ title: "Discard changes?", message: "You have unsaved environment variables.", confirm: "Discard", danger: true });
      if (!ok) return;
    }
  } catch (err) {
    console.error("Error checking dirty state:", err);
  }
  closeDrawer();
}

function closeDrawer() {
  stopResourceMonitor();
  state.drawer = { name: null, tab: "overview", details: null, currentKey: null };
  try { window.LaravelDev?.destroy(); } catch {}
  try { window.Servers?.closeSite?.(); } catch {}
  const drawer = $("#site-drawer");
  if (drawer) {
    drawer.classList.remove("open", "wide");
    drawer.setAttribute("aria-hidden", "true");
  }
  if (state.view === "sites") renderSites();
}

async function loadDrawer(force = false) {
  const name = state.drawer.name;
  if (!name || !siteByName(name)?.linked) return;
  try {
    const details = await LD.call("site", { name });
    if (state.drawer.name === name) {
      state.drawer.details = details;
      renderDrawer(force);
    }
  } catch { /* site disappeared mid-refresh */ }
}

let _resourceTimer = null;
let _currentRunawayPid = null;

function stopResourceMonitor() {
  if (_resourceTimer) {
    clearInterval(_resourceTimer);
    _resourceTimer = null;
  }
  _currentRunawayPid = null;
}

function startResourceMonitor(siteName) {
  stopResourceMonitor();
  async function poll() {
    if (state.drawer.name !== siteName) {
      stopResourceMonitor();
      return;
    }
    try {
      const res = await LD.call("site_resources", { name: siteName });
      const cpuVal = $("#res-val-cpu");
      const ramVal = $("#res-val-ram");
      const cpuChip = $("#res-chip-cpu");
      const ramChip = $("#res-chip-ram");
      const runawayBanner = $("#runaway-alert-banner");
      const runawayPid = $("#runaway-pid");
      const runawayCpu = $("#runaway-cpu");

      if (cpuVal) cpuVal.textContent = `${res.cpu_percent || 0}%`;
      if (ramVal) ramVal.textContent = `${res.memory_mb || 0} MB`;

      if (cpuChip) {
        cpuChip.classList.toggle("warning", (res.cpu_percent || 0) >= 50 && (res.cpu_percent || 0) < 85);
        cpuChip.classList.toggle("danger", (res.cpu_percent || 0) >= 85);
      }
      if (ramChip) {
        ramChip.classList.toggle("warning", (res.memory_mb || 0) >= 500 && (res.memory_mb || 0) < 1000);
        ramChip.classList.toggle("danger", (res.memory_mb || 0) >= 1000);
      }

      if (runawayBanner) {
        if (res.runaway && res.runaway_process) {
          _currentRunawayPid = res.runaway_process.pid;
          if (runawayPid) runawayPid.textContent = `PID ${_currentRunawayPid}`;
          if (runawayCpu) runawayCpu.textContent = `${res.runaway_process.cpu}%`;
          runawayBanner.style.display = "flex";
        } else {
          runawayBanner.style.display = "none";
          _currentRunawayPid = null;
        }
      }
    } catch {
      // Ignore polling errors
    }
  }

  poll();
  _resourceTimer = setInterval(poll, 4000);

  const killBtn = $("#btn-kill-runaway");
  if (killBtn) {
    killBtn.onclick = async () => {
      if (!_currentRunawayPid) return;
      killBtn.disabled = true;
      try {
        await LD.call("site_kill_process", { name: siteName, pid: _currentRunawayPid });
        toast("info", `Process ${_currentRunawayPid} terminated`);
        poll();
      } catch (err) {
        toast("error", "Failed to terminate process", err.message);
      } finally {
        killBtn.disabled = false;
      }
    };
  }
}

const _overviewCache = new Map();
const _overviewInflight = new Set();

function getOverviewCache(siteName) {
  if (!_overviewCache.has(siteName)) {
    _overviewCache.set(siteName, { artisanHtml: "", doctorHtml: "", auditHtml: "", aboutHtml: "" });
  }
  return _overviewCache.get(siteName);
}

function hydrateOverview(site) {
  if (site) refreshDebugBadge(site.name);
  if (!site || site.type !== "laravel") return;
  populateArtisanDatalist(site.name);
  loadDoctorDiagnostics(site.name);
  loadPackageAudit(site.name);
  loadFrameworkDiagnostics(site.name);
  loadTeamConfig(site.name);
  loadSiteServices(site.name);
  loadOctaneCard(site);
}

/** Starts a task and resolves with the finished task (runAction resolves at start). */
function runActionAndWait(action, params = {}, opts = {}) {
  return runAction(action, params, opts).then((task) => {
    if (!task) return null;
    const finished = (tk) => tk && (tk.status === "success" || tk.status === "error" || tk.status === "cancelled");
    if (finished(state.tasks.get(task.id))) return state.tasks.get(task.id);
    return new Promise((resolve) => {
      const onDone = (e) => {
        if (e.detail?.id !== task.id) return;
        window.removeEventListener("ld:task-done", onDone);
        resolve(e.detail);
      };
      window.addEventListener("ld:task-done", onDone);
    });
  });
}

/* ───────────────────────── Laravel Octane card ───────────────────────── */

function reloadOctaneCard(siteName) {
  const site = (state.sites || []).find((x) => x.name === siteName) || { name: siteName, type: "laravel" };
  loadOctaneCard(site);
}

async function loadOctaneCard(site) {
  const body = document.getElementById(`octane-body-${site.name}`);
  const chip = document.getElementById(`octane-chip-${site.name}`);
  if (!body) return;
  let st;
  try {
    st = await LD.call("octane_status", { name: site.name });
  } catch (err) {
    body.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
    return;
  }
  const req = st.requirements || {};
  const name = esc(site.name);

  if (chip) {
    chip.className = `chip ${st.enabled ? (st.running ? "ok" : "danger") : ""}`;
    chip.textContent = st.enabled
      ? `${st.running ? "● " : "○ "}Octane · ${st.server}`
      : "PHP-FPM";
  }

  if (st.enabled) {
    body.innerHTML = `
      <div class="status-panel ${st.running ? "ok" : "bad"}">
        <div class="status-panel-main">
          <div class="status-title">
            <span class="dot ${st.running ? "on" : "fail"}"></span>
            ${st.running
              ? t("octane_running", "Running")
              : t("octane_down", "Not responding — the site will return 502 until Octane is back")}
          </div>
          <dl class="kv">
            <dt>${t("octane_server", "Server")}</dt><dd class="mono">${esc(st.server)}</dd>
            <dt>${t("octane_upstream", "Upstream")}</dt><dd class="mono">127.0.0.1:${esc(st.port)}</dd>
            <dt>Workers</dt><dd class="mono">${esc(st.workers)}</dd>
            <dt>${t("octane_watch", "Watch")}</dt><dd>${st.watch ? t("on", "On") : t("off", "Off")}</dd>
          </dl>
          <div class="muted sm">${t("octane_memory_notice", "Notice: Octane persists application state in RAM between requests.")}</div>
        </div>
        <div class="btn-row" style="align-self:flex-start">
          ${st.running
            ? `<button type="button" class="btn sm" data-octane-op="reload" data-site="${name}" title="${esc(t("octane_reload_hint", "Gracefully reload workers after code changes"))}">${icon("refresh")}${t("octane_reload_btn", "Reload Workers")}</button>`
            : `<button type="button" class="btn sm primary" data-octane-op="restart" data-site="${name}">${icon("play")}${t("octane_restart_btn", "Restart")}</button>`}
          <button type="button" class="btn sm ghost" data-octane-log="${name}">${icon("file")}${t("octane_view_log", "Log")}</button>
          <button type="button" class="btn sm danger ghost" data-octane-op="disable" data-site="${name}">${t("octane_disable_btn", "Disable Octane")}</button>
        </div>
      </div>`;
    return;
  }

  const missing = [];
  if (!req.supervisor) missing.push(`<li>${t("octane_need_supervisor", "Supervisor is not installed — run")} <code>sudo apt install supervisor</code></li>`);
  body.innerHTML = `
    ${missing.length ? `<div class="notice warn"><b>${t("octane_requirements", "Requirements")}</b><ul>${missing.join("")}</ul></div>` : ""}
    <form class="octane-form" data-octane-enable-form>
      <input type="hidden" name="name" value="${name}">
      <fieldset class="seg-choice" aria-label="${esc(t("octane_server", "Server"))}">
        <label><input type="radio" name="server" value="frankenphp" checked><span><b>FrankenPHP</b><small>${t("octane_fp_desc", "Recommended · single binary, downloaded automatically")}</small></span></label>
        <label><input type="radio" name="server" value="roadrunner"><span><b>RoadRunner</b><small>${t("octane_rr_desc", "Go-based server, binary downloaded automatically")}</small></span></label>
        <label class="${req.swoole ? "" : "disabled"}"><input type="radio" name="server" value="swoole" ${req.swoole ? "" : "disabled"}><span><b>Swoole</b><small>${req.swoole ? t("octane_sw_desc", "PHP extension, fastest for long-running work") : t("octane_sw_missing", "Needs the swoole PHP extension")}</small></span></label>
      </fieldset>
      <div class="octane-options">
        <label class="field inline">
          <span>Workers</span>
          <select name="workers">
            <option value="auto">${t("octane_workers_auto", "Auto (CPU count)")}</option>
            <option value="1">1</option><option value="2">2</option><option value="4">4</option><option value="8">8</option>
          </select>
        </label>
        <label class="check" title="${esc(t("octane_watch_hint", "Reload workers when files change. Installs the chokidar npm package if needed."))}">
          <input type="checkbox" name="watch" ${req.node ? "" : "disabled"}>
          <span>${t("octane_watch_label", "Reload on file changes")}${req.node ? "" : ` <small class="muted">(${t("octane_needs_node", "needs Node.js")})</small>`}</span>
        </label>
        <button class="btn sm primary" type="submit" ${req.supervisor ? "" : "disabled"}>${icon("rocket")}${t("octane_enable_btn", "Enable Octane")}</button>
      </div>
      <p class="muted sm" style="margin:0">${t("octane_enable_note", "The site keeps running on PHP-FPM until Octane answers; if it fails to start, nothing is switched and the log is shown.")}</p>
    </form>`;
}

async function openOctaneLog(siteName) {
  const render = async (root) => {
    const pre = root.querySelector("#octane-log-pre");
    pre.textContent = t("loading", "Loading…");
    try {
      const res = await LD.call("octane_logs", { name: siteName, lines: 200 });
      pre.textContent = res.log || "(empty)";
      pre.scrollTop = pre.scrollHeight;
    } catch (err) {
      pre.textContent = err.message;
    }
  };
  openModal(`
    <div class="modal" style="max-width:820px;width:100%">
      <div class="modal-header">
        <h2>${icon("file")} Octane log · ${esc(siteName)}</h2>
        <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
      </div>
      <div class="modal-body"><pre id="octane-log-pre" class="log-pre"></pre></div>
      <div class="modal-footer">
        <button type="button" class="btn" id="octane-log-refresh">${icon("refresh")}${t("refresh", "Refresh")}</button>
        <button type="button" class="btn primary" data-dismiss>${t("close", "Close")}</button>
      </div>
    </div>`, (root) => {
    render(root);
    root.querySelector("#octane-log-refresh").addEventListener("click", () => render(root));
  });
}

/* ───────────────────────── Debug session ───────────────────────── */

const DEBUG_LAUNCH_JSON = JSON.stringify({
  version: "0.2.0",
  configurations: [{ name: "Listen for Xdebug (Laravel Dev)", type: "php", request: "launch", port: 9003 }],
}, null, 2);

function fmtRemaining(sec) {
  const m = Math.floor(sec / 60);
  const s = sec % 60;
  return m >= 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${m}:${String(s).padStart(2, "0")}`;
}

async function refreshDebugBadge(siteName) {
  const btn = document.getElementById(`qa-debug-${siteName}`);
  if (!btn) return;
  try {
    const st = await LD.call("debug_session_status", { name: siteName });
    const label = btn.querySelector("span");
    btn.classList.toggle("armed", !!st.armed);
    if (label) label.textContent = st.armed ? `${t("debugging", "Debugging")} · ${Math.ceil(st.remaining_seconds / 60)}m` : t("debug_session", "Debug");
  } catch (_) { /* badge is best-effort */ }
}

function openDebugSessionModal(siteName) {
  let st = null;
  let timer = null;
  let busy = false;

  const check = (ok, label, hint = "", pending = false) => `
    <li class="check-row ${ok ? "ok" : pending ? "todo" : "bad"}">
      <span class="check-icon">${ok ? icon("check") : pending ? icon("wrench") : icon("x")}</span>
      <span><b>${label}</b>${hint ? `<small>${hint}</small>` : ""}</span>
    </li>`;

  const render = (root) => {
    const body = root.querySelector("#dbg-body");
    const foot = root.querySelector("#dbg-foot");
    if (!st) return;
    const c = st.checks || {};
    if (!st.supported) {
      body.innerHTML = `<div class="notice warn">${t("debug_octane", "This site runs on Laravel Octane (no PHP-FPM). Disable Octane to step-debug its requests, or use “Debug an artisan command” below.")}</div>`;
      foot.innerHTML = `<button type="button" class="btn" data-dismiss>${t("close", "Close")}</button>`;
      return;
    }
    const setupNote = t("debug_auto_setup", "set up automatically when you start (asks for your password once)");
    body.innerHTML = `
      <div class="debug-hero ${st.armed ? "armed" : ""}">
        <div class="debug-hero-icon">${icon("bug")}</div>
        <div>
          <div class="debug-hero-title">${st.armed
            ? `${t("debug_active", "Debug session active")} · <span class="mono" id="dbg-remaining">${fmtRemaining(st.remaining_seconds)}</span>`
            : t("debug_inactive", "Debug session is off")}</div>
          <div class="muted sm">${t("debug_explain", "While on, every PHP request to")} <b class="mono">${esc(st.domain)}</b> ${t("debug_explain2", "(and its subdomains) stops at your breakpoints — page loads, API calls from your frontend on any origin, Postman/curl and webhooks. No cookie or browser extension needed.")}</div>
        </div>
      </div>

      <ul class="check-list">
        ${check(c.xdebug_installed, `${t("debug_chk_xdebug", "Xdebug installed")} · PHP ${esc(st.php || "?")}`, c.xdebug_installed ? esc(st.xdebug_mode || "") : setupNote, !c.xdebug_installed)}
        ${c.xdebug_installed ? check(c.xdebug_debug_mode, t("debug_chk_mode", "Step debugging enabled (xdebug.mode=debug)"), c.xdebug_debug_mode ? "" : setupNote, !c.xdebug_debug_mode) : ""}
        ${check(c.vhost_hook && c.flag_dir, t("debug_chk_hook", "Site hook installed"), c.vhost_hook && c.flag_dir ? "" : setupNote, !(c.vhost_hook && c.flag_dir))}
        ${check(c.ide_listening, `${t("debug_chk_ide", "IDE listening on port")} ${st.ide_port}`,
          c.ide_listening ? "" : t("debug_ide_hint", "VS Code: install “PHP Debug”, then Run → Start Debugging with the config below. PhpStorm: click “Start Listening for PHP Debug Connections”."))}
      </ul>

      ${c.ide_listening ? "" : `
        <details class="mini-details">
          <summary>${t("debug_vscode_cfg", "VS Code launch.json")}</summary>
          <div class="muted sm" style="margin-bottom:8px">${t("debug_launch_where", "VS Code reads launch.json from the folder you have open — it must be in this site's project, then press F5 (Run → Start Debugging).")}</div>
          <div class="inline-row" style="margin:0 0 10px">
            <button type="button" class="btn sm primary" id="dbg-write-launch">${icon("file")}${t("debug_write_launch", "Add to this project's .vscode/launch.json")}</button>
            <button type="button" class="btn sm ghost" data-open="editor" data-site="${esc(siteName)}">${icon("code")}${t("debug_open_editor", "Open project in editor")}</button>
          </div>
          <div id="dbg-launch-result"></div>
          <div style="position:relative">
            <pre class="code-pre">${esc(DEBUG_LAUNCH_JSON)}</pre>
            <button type="button" class="btn xs ghost" style="position:absolute;top:6px;right:6px" data-copy="${esc(DEBUG_LAUNCH_JSON)}">${icon("copy")}${t("copy", "Copy")}</button>
          </div>
        </details>`}

      <details class="mini-details">
        <summary>${t("debug_more", "More ways to debug")}</summary>
        <div class="debug-more">
          <div>
            <b>${t("debug_artisan", "Debug an artisan command")}</b>
            <div class="inline-row">
              <input class="input sm mono" id="dbg-artisan" placeholder="test --filter=UserTest" autocomplete="off">
              <button type="button" class="btn sm" id="dbg-artisan-run" ${c.xdebug_installed ? "" : "disabled"}>${icon("terminal")}${t("run", "Run")}</button>
            </div>
          </div>
          <div>
            <b>${t("debug_one_request", "Debug one browser request only")}</b>
            <div class="muted sm">${t("debug_one_request_hint", "Opens the site with ?XDEBUG_TRIGGER — only that page load is debugged.")}</div>
            <button type="button" class="btn sm ghost" style="margin-top:6px" data-open-url="${esc(`http://${st.domain}/?XDEBUG_TRIGGER=LARAVEL_DEV`)}" ${c.xdebug_debug_mode ? "" : "disabled"}>${icon("browser")}${t("open", "Open")}</button>
          </div>
        </div>
      </details>`;

    foot.innerHTML = st.armed ? `
        <button type="button" class="btn" id="dbg-extend">${icon("clock")}+30 min</button>
        <button type="button" class="btn danger" id="dbg-stop">${icon("stop")}${t("debug_stop", "Stop debugging")}</button>` : `
        <label class="field inline">
          <span>${t("debug_duration", "For")}</span>
          <select id="dbg-minutes">
            <option value="15">15 min</option><option value="30" selected>30 min</option>
            <option value="60">1 h</option><option value="120">2 h</option>
          </select>
        </label>
        <button type="button" class="btn primary" id="dbg-start">${icon("bug")}${st.ready ? t("debug_start", "Start debugging") : t("debug_setup_start", "Set up & start")}</button>`;

    const act = async (params) => {
      if (busy) return;
      busy = true;
      foot.querySelectorAll("button").forEach((b) => { b.disabled = true; });
      const task = await runActionAndWait("debug-session", { name: siteName, ...params }, { show: !st.ready });
      busy = false;
      if (task?.status === "success" && params.op === "on" && !(st.checks || {}).ide_listening) {
        toast("warn", t("debug_no_ide", "Debug session on — start your IDE listener"), `${t("debug_chk_ide", "IDE listening on port")} ${st.ide_port}`);
      }
      await refresh(root);
    };
    foot.querySelector("#dbg-start")?.addEventListener("click", () => act({ op: "on", minutes: root.querySelector("#dbg-minutes").value }));
    foot.querySelector("#dbg-stop")?.addEventListener("click", () => act({ op: "off" }));
    foot.querySelector("#dbg-extend")?.addEventListener("click", () => act({ op: "on", minutes: Math.min(480, Math.ceil(st.remaining_seconds / 60) + 30) }));
    body.querySelector("#dbg-write-launch")?.addEventListener("click", async (e) => {
      const out = body.querySelector("#dbg-launch-result");
      e.currentTarget.disabled = true;
      try {
        const r = await LD.call("debug_write_launch_json", { name: siteName });
        out.innerHTML = `<p class="sm" style="margin:0 0 10px;color:${r.ok ? "var(--green)" : "var(--red)"}">${r.ok ? "✓" : "✗"} ${esc(r.message || r.error || "")} <span class="mono muted">${esc(r.path || "")}</span></p>`;
      } catch (err) {
        out.innerHTML = `<p class="sm" style="margin:0 0 10px;color:var(--red)">${esc(err.message)}</p>`;
      }
      e.currentTarget.disabled = false;
    });
    body.querySelector("#dbg-artisan-run")?.addEventListener("click", () => {
      const args = body.querySelector("#dbg-artisan").value.trim();
      if (args) runAction("debug-artisan", { name: siteName, args });
    });
  };

  const refresh = async (root) => {
    try {
      st = await LD.call("debug_session_status", { name: siteName });
    } catch (err) {
      root.querySelector("#dbg-body").innerHTML = `<p class="muted">${esc(err.message)}</p>`;
      return;
    }
    if (!busy) render(root);
    refreshDebugBadge(siteName);
  };

  openModal(`
    <div class="modal debug-modal" style="max-width:640px;width:100%">
      <div class="modal-header">
        <h2>${icon("bug")} ${t("debug_title", "Debug session")} · ${esc(siteName)}</h2>
        <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
      </div>
      <div class="modal-body" id="dbg-body"><p class="muted">${t("loading", "Loading…")}</p></div>
      <div class="modal-footer" id="dbg-foot"></div>
    </div>`, (root) => {
    refresh(root);
    let ticks = 0;
    timer = setInterval(() => {
      if (!document.body.contains(root)) { clearInterval(timer); return; }
      ticks += 1;
      if (st?.armed) {
        st.remaining_seconds = Math.max(0, st.remaining_seconds - 1);
        const el = root.querySelector("#dbg-remaining");
        if (el) el.textContent = fmtRemaining(st.remaining_seconds);
      }
      // Re-check the IDE listener / expiry every 4 s while the dialog is open.
      if (ticks % 4 === 0 || (st?.armed && st.remaining_seconds === 0)) refresh(root);
    }, 1000);
  });
}

async function loadTeamConfig(siteName) {
  const card = document.getElementById(`team-config-card-${siteName}`);
  const content = document.getElementById(`team-config-content-${siteName}`);
  if (!card || !content) return;
  try {
    const res = await LD.call("team_config_status", { name: siteName });
    if (!res || !res.has_config) {
      card.style.display = "block";
      content.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
          <div>
            <b>${t("team_config", "Team Config (herd.yml)")}</b>
            <div class="muted sm">No herd.yml found. Standardize environment settings for your team.</div>
          </div>
          <button type="button" class="btn sm" data-team-export="${esc(siteName)}">${icon("download")}${t("team_export", "Export herd.yml")}</button>
        </div>
      `;
      content.querySelector("[data-team-export]")?.addEventListener("click", () => {
        runAction("team-export", { name: siteName, filename: "herd.yml" });
      });
      return;
    }

    card.style.display = "block";
    if (res.matches) {
      content.innerHTML = `
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
          <div style="display:flex;align-items:center;gap:8px">
            <span class="dot on"></span>
            <div>
              <b>${t("team_config", "Team Config")}: <code>${esc(res.file)}</code></b>
              <div class="muted sm" style="color:var(--green)">Environment perfectly matches team requirements (PHP ${esc(res.required?.php || "")}, Node ${esc(res.required?.node || "")})</div>
            </div>
          </div>
          <button type="button" class="btn sm ghost" data-team-export="${esc(siteName)}">${icon("refresh")}${t("team_export", "Re-export")}</button>
        </div>
      `;
      content.querySelector("[data-team-export]")?.addEventListener("click", () => {
        runAction("team-export", { name: siteName, filename: "herd.yml" });
      });
    } else {
      const diffs = res.differences || [];
      const diffItems = diffs.map((d) => `<div style="font-size:12px;margin-top:2px">• <b>${esc(d.component)}:</b> required <code>${esc(d.required)}</code>, currently <code>${esc(d.current)}</code></div>`).join("");
      content.innerHTML = `
        <div style="background:rgba(245, 158, 11, 0.08);border:1px solid rgba(245, 158, 11, 0.25);border-radius:8px;padding:12px">
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px">
            <div style="display:flex;align-items:center;gap:8px">
              <span class="dot warn" style="background:var(--amber)"></span>
              <b style="color:var(--text)">Team Config Mismatch (<code>${esc(res.file)}</code>)</b>
            </div>
            <button type="button" class="btn sm primary" data-team-apply="${esc(siteName)}">${icon("zap")}${t("team_sync", "Sync Environment")}</button>
          </div>
          <div class="muted sm" style="margin-bottom:6px">Your local environment diverges from project specifications:</div>
          ${diffItems}
        </div>
      `;
      content.querySelector("[data-team-apply]")?.addEventListener("click", () => {
        runAction("team-apply", { name: siteName });
      });
    }
  } catch (err) {
    // Non-blocking
  }
}

async function loadSiteServices(siteName) {
  const card = document.getElementById(`site-services-card-${siteName}`);
  const body = document.getElementById(`site-services-body-${siteName}`);
  if (!card || !body) return;

  try {
    const res = await LD.call("site_services_get", { name: siteName });
    if (!res || !res.services) {
      card.style.display = "none";
      return;
    }
    card.style.display = "block";
    const s = res.services;
    const cats = [
      { id: "database", label: t("category_database", "Database"), iconName: "database" },
      { id: "queue", label: t("category_queue", "Queue"), iconName: "layers" },
      { id: "cache", label: t("category_cache", "Cache"), iconName: "zap" },
      { id: "broadcasting", label: t("category_broadcasting", "Broadcasting"), iconName: "pulse" },
      { id: "mail", label: t("category_mail", "Mail"), iconName: "mail" },
    ];

    body.innerHTML = `
      <div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(210px, 1fr));gap:12px">
        ${cats.map(cat => {
          const cdata = s[cat.id] || { current: "unmanaged", options: [] };
          return `
            <div style="background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:10px 12px">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                <span style="font-size:12px;font-weight:600;display:flex;align-items:center;gap:6px">
                  ${icon(cat.iconName)} ${esc(cat.label)}
                </span>
                <span class="chip sm ${cdata.is_managed ? 'ok' : 'muted'}" style="margin:0;font-size:10px">
                  ${cdata.is_managed ? 'managed' : 'custom'}
                </span>
              </div>
              <select class="input sm" data-service-category="${esc(cat.id)}" style="width:100%;font-size:12px">
                ${(cdata.options || []).map(opt => `
                  <option value="${esc(opt.id)}" ${opt.id === cdata.current ? 'selected' : ''}>
                    ${esc(opt.label)}
                  </option>
                `).join('')}
              </select>
            </div>
          `;
        }).join('')}
      </div>
    `;

    body.querySelectorAll("[data-service-category]").forEach(sel => {
      sel.addEventListener("change", async (e) => {
        const cat = sel.dataset.serviceCategory;
        const opt = sel.value;
        sel.disabled = true;
        try {
          const setRes = await LD.call("site_services_set", { name: siteName, category: cat, option: opt });
          if (setRes && setRes.ok) {
            toast("success", `Updated ${cat}`, `Set to ${opt}`);
          }
          await loadSiteServices(siteName);
        } catch (err) {
          toast("error", `Failed to set ${cat}`, err.message);
          sel.disabled = false;
        }
      });
    });
  } catch (err) {
    body.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

function renderDrawer(force = false) {
  const name = state.drawer.name;
  const site = state.drawer.details || siteByName(name);
  const el = $("#site-drawer");
  if (!site) return;

  const key = `${site.name}:${state.drawer.tab}`;
  if (!force && state.drawer.currentKey === key) {
    if (state.drawer.tab === "overview") {
      const pane = $("#drawer-tab", el);
      if (pane) {
        pane.innerHTML = isApp(site) ? appOverviewTab(site) : overviewTab(site);
        hydrateOverview(site);
      }
    } else {
      window.LaravelDev?.update?.(site);
    }
    return;
  }

  state.drawer.currentKey = key;
  window.LaravelDev?.destroy();

  const backLabel = window.t ? window.t("back_to_sites", "Back to Projects") : "Back to Projects";
  const header = `
    <div class="drawer-header site-page-header">
      <button class="back-to-sites-btn" id="drawer-btn-back" data-close-drawer title="${esc(backLabel)} (Esc)">
        ${icon("back")}
        <span>${esc(backLabel)}</span>
      </button>
      <div class="site-header-divider"></div>
      ${avatar(site.name, "md")}
      <div class="site-header-info">
        <div class="site-header-title-row">
          <h2>${esc(site.name)}</h2>
          <span class="chip sm ${site.linked ? 'ok' : 'warn'}">${esc(site.type_label || site.type || 'Laravel')}</span>
          ${site.php ? `<span class="chip sm php">PHP ${esc(site.php)}</span>` : ''}
          ${site.branch ? `<span class="chip sm muted">${icon("git")}${esc(site.branch)}</span>` : ''}
        </div>
        <div class="site-header-sub">
          ${site.linked ? `<a class="link" data-open="browser" title="Open in browser">${esc(site.url)}</a>` : `<span class="muted">Not linked</span>`}
          <span class="site-path-hint" title="${esc(site.path)}">${esc(site.display_path || site.path)}</span>
        </div>
      </div>
      <div class="site-header-actions">
        <div id="site-resource-gauges" class="site-resource-gauges" title="Project Resource Usage">
          <span class="resource-chip cpu" id="res-chip-cpu" title="Total CPU %">
            <span class="res-dot"></span><span id="res-val-cpu">0.0%</span>
          </span>
          <span class="resource-chip ram" id="res-chip-ram" title="Memory RSS">
            <span id="res-val-ram">0.0 MB</span>
          </span>
        </div>
        <button class="btn ghost icon-btn sm close" data-close-drawer title="Close (Esc)" aria-label="Close">${icon("x")}</button>
      </div>
    </div>
    <div id="runaway-alert-banner" class="runaway-alert-banner" style="display:none">
      <div style="display:flex;align-items:center;gap:8px">
        ${icon("alert")}
        <span><b>Runaway Process Alert:</b> Process <code id="runaway-pid" style="font-family:var(--mono)">...</code> is consuming <b id="runaway-cpu">...</b> CPU.</span>
      </div>
      <button id="btn-kill-runaway" class="btn sm danger solid">${icon("trash")} Terminate Process</button>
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

  // Site details are now a full workspace page. Keep requests & queries (perf)
  // prominent right after overview for live debugging.
  const primaryTabs = ["overview", "perf", "models", "routes", "api_client", "logs", "env"];
  if (site.type === "laravel") primaryTabs.push("packages", "tinker", "studio", "queue", "cache", "vite", "media", "mail", "dumps", "trans", "tests", "checkpoints", "deploy");
  else primaryTabs.push("packages", "studio", "vite", "media");
  if (site.git) primaryTabs.push("git");
  const allTabs = primaryTabs;

  if (!allTabs.includes(state.drawer.tab)) state.drawer.tab = "overview";
  const tabLabels = {
    overview: window.t ? window.t("overview", "Overview") : "Overview",
    perf: window.t ? window.t("requests_and_queries", "Requests & Queries") : "Requests & Queries",
    models: window.t ? window.t("models", "Models") : "Models",
    routes: window.t ? window.t("routes", "Routes") : "Routes",
    api_client: window.t ? window.t("api_client", "API Client") : "API Client",
    env: window.t ? window.t("env", "Environment") : "Environment",
    logs: window.t ? window.t("logs", "Logs") : "Logs",
    packages: window.t ? window.t("packages", "Packages") : "Packages",
    tinker: window.t ? window.t("tinker", "Tinker") : "Tinker",
    studio: window.t ? window.t("studio_agent", "Studio Agent") : "Studio Agent",
    queue: window.t ? window.t("queue", "Queues & Cron") : "Queues & Cron",
    cache: window.t ? window.t("cache", "Cache & Redis") : "Cache & Redis",
    vite: window.t ? window.t("vite", "Vite & Assets") : "Vite & Assets",
    media: window.t ? window.t("media", "Storage Gallery") : "Storage Gallery",
    mail: window.t ? window.t("mail", "Mail") : "Mail",
    trans: window.t ? window.t("trans", "Translations") : "Translations",
    dumps: window.t ? window.t("dumps", "Dumps") : "Dumps",
    tests: window.t ? window.t("tests", "Tests") : "Tests",
    checkpoints: window.t ? window.t("checkpoints", "Time Machine") : "Time Machine",
    deploy: window.t ? window.t("deploy", "Deploy") : "Deploy",
    git: window.t ? window.t("git", "Git") : "Git"
  };

  // 18 tabs in one row was too much to scan; they are grouped by what you're doing.
  const groups = [
    { id: "overview", label: "Overview", icon: "home", tabs: ["overview"] },
    { id: "debug", label: "Debug", icon: "pulse", tabs: ["perf", "logs", "dumps", "mail", "tests"] },
    { id: "code", label: "Code", icon: "code", tabs: ["studio", "models", "routes", "api_client", "tinker", "trans", "packages"] },
    { id: "runtime", label: "Runtime", icon: "layers", tabs: ["env", "queue", "cache", "vite", "media"] },
    { id: "ship", label: "Ship", icon: "rocket", tabs: ["git", "checkpoints", "deploy"] },
  ].map((g) => ({ ...g, tabs: g.tabs.filter((t) => allTabs.includes(t)) })).filter((g) => g.tabs.length);
  const activeGroup = groups.find((g) => g.tabs.includes(state.drawer.tab)) || groups[0];
  state.drawer.groupTab = state.drawer.groupTab || {};
  state.drawer.groupTab[activeGroup.id] = state.drawer.tab;

  el.innerHTML = `${header}
    <div class="drawer-body">
      <div class="quick-actions">
        <button class="quick-action" data-open="browser">${icon("browser")}Browser</button>
        <button class="quick-action" data-open="editor">${icon("code")}Editor</button>
        <button class="quick-action" data-open="folder">${icon("folder")}Folder</button>
        <button class="quick-action" data-open="terminal">${icon("terminal")}Terminal</button>
        <button class="quick-action" data-open-db="${esc(site.name)}">${icon("database")}Database</button>
        <button class="quick-action" data-agent-docs="${esc(site.name)}" title="${esc(t("agent_docs_hint", "Tell coding agents (Claude Code, Codex, Cursor...) how to use Laravel Dev in this project: adds a section to AGENTS.md and imports it from CLAUDE.md"))}">${icon("sparkles")}<span>${t("agent_docs", "AI agents")}</span></button>
        ${!["django", "nuxt", "next", "node", "vite"].includes(site.type) ? `<button class="quick-action" data-debug-session="${esc(site.name)}" id="qa-debug-${esc(site.name)}" title="${esc(t("debug_session_hint", "Step-debug every request to this site with Xdebug — including API calls from your frontend"))}">${icon("bug")}<span>${t("debug_session", "Debug")}</span></button>` : ""}
      </div>
      <div class="tab-groups" role="tablist" aria-label="Site sections">
        ${groups.map((g) => {
          const active = g === activeGroup;
          // A section button reopens the tab last used in it.
          const target = active ? state.drawer.tab : (state.drawer.groupTab[g.id] || g.tabs[0]);
          return `<button class="tab-group ${active ? "active" : ""}" role="tab" aria-selected="${active}" data-tab="${target}">${icon(g.icon)}<span>${g.label}</span>${g.tabs.length > 1 ? `<span class="tab-group-count">${g.tabs.length}</span>` : ""}</button>`;
        }).join("")}
      </div>
      ${activeGroup.tabs.length > 1 ? `
      <div class="tabs" role="tablist" aria-label="${esc(activeGroup.label)} tabs">
        ${activeGroup.tabs.map((t) => `<button class="tab ${t === state.drawer.tab ? "active" : ""}" role="tab" aria-selected="${t === state.drawer.tab}" data-tab="${t}">${tabLabels[t] || t}</button>`).join("")}
      </div>` : `<div class="tabs-spacer"></div>`}
      <div id="drawer-tab"></div>
    </div>`;

  el.classList.toggle("wide", true);
  const pane = $("#drawer-tab", el);
  if (state.drawer.tab === "overview") {
    pane.innerHTML = isApp(site) ? appOverviewTab(site) : overviewTab(site);
    hydrateOverview(site);
  }
  if (state.drawer.tab === "git") {
    pane.innerHTML = gitTab(site);
    loadGitTabDetails(site.name);
  }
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
  if (state.drawer.tab === "tinker") {
    LaravelDev.mountTinker(pane, site);
  }
  if (state.drawer.tab === "studio") {
    LaravelDev.mountStudio(pane, site);
  }
  if (state.drawer.tab === "logs") {
    LaravelDev.mountLogs(pane, site);
  }
  if (state.drawer.tab === "queue") {
    LaravelDev.mountQueue(pane, site);
  }
  if (state.drawer.tab === "deploy") {
    LaravelDev.mountDeploy(pane, site);
  }
  if (state.drawer.tab === "models") {
    LaravelDev.mountModels(pane, site);
  }
  if (state.drawer.tab === "routes") {
    LaravelDev.mountRoutes(pane, site);
  }
  if (state.drawer.tab === "api_client") {
    window.ApiClient?.mountSite(pane, site);
  }
  if (state.drawer.tab === "trans") {
    LaravelDev.mountTranslations(pane, site);
  }
  if (state.drawer.tab === "dumps") {
    LaravelDev.mountDumps(pane, site);
  }
  if (state.drawer.tab === "tests") {
    LaravelDev.mountTests(site, pane);
  }
  if (state.drawer.tab === "checkpoints") {
    LaravelDev.mountCheckpoints(pane, site);
  }
  if (state.drawer.tab === "cache") {
    LaravelDev.mountCache(pane, site);
  }
  if (state.drawer.tab === "vite") {
    LaravelDev.mountVite(pane, site);
  }
  if (state.drawer.tab === "media") {
    LaravelDev.mountMedia(pane, site);
  }
  if (state.drawer.tab === "perf") {
    LaravelDev.mountPerf(pane, site);
  }
  if (state.drawer.tab === "packages") {
    LaravelDev.mountPackages(pane, site);
  }
  if (state.drawer.tab === "mail") {
    LaravelDev.mountMail(pane, site);
  }
  startResourceMonitor(site.name);
}

async function populateArtisanDatalist(siteName, force = false) {
  const cache = getOverviewCache(siteName);
  const dl = document.getElementById(`artisan-cmd-list-${siteName}`);
  if (!force && cache.artisanHtml) {
    if (dl && !dl.children.length) dl.innerHTML = cache.artisanHtml;
    return;
  }
  const flightKey = `artisan:${siteName}`;
  if (!force && _overviewInflight.has(flightKey)) return;
  _overviewInflight.add(flightKey);
  try {
    const cmds = await LD.call("artisan_commands", { name: siteName });
    if (cmds && cmds.length) {
      const html = cmds.map((c) => `<option value="${esc(c.name)}">${esc(c.description || "")}</option>`).join("");
      cache.artisanHtml = html;
      const liveDl = document.getElementById(`artisan-cmd-list-${siteName}`);
      if (liveDl) liveDl.innerHTML = html;
    }
  } catch (err) {
    // Non-blocking
  } finally {
    _overviewInflight.delete(flightKey);
  }
}

async function loadDoctorDiagnostics(siteName, force = false) {
  const cache = getOverviewCache(siteName);
  const initialEl = document.getElementById(`doctor-results-${siteName}`);
  if (!force && cache.doctorHtml) {
    if (initialEl) initialEl.innerHTML = cache.doctorHtml;
    return;
  }
  const flightKey = `doctor:${siteName}`;
  if (!force && _overviewInflight.has(flightKey)) return;
  _overviewInflight.add(flightKey);

  if (initialEl && (force || !cache.doctorHtml)) {
    initialEl.innerHTML = `<p class="muted sm" style="margin:0"><span class="dot on"></span> Running diagnostics…</p>`;
  }
  try {
    const checks = await LD.call("site_doctor", { name: siteName });
    let html = "";
    if (!checks || !checks.length) {
      html = `<p class="muted sm">No diagnostics available.</p>`;
    } else {
      const issues = checks.filter((c) => c.status !== "ok");
      const healHeader = issues.length > 0 ? `
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid var(--border);flex-wrap:wrap;gap:8px">
          <span class="chip sm warn" style="font-weight:600">${issues.length} issue(s) detected</span>
          <button type="button" class="btn sm primary" data-auto-heal="${esc(siteName)}">${icon("zap")} Auto-Heal Project</button>
        </div>
      ` : "";

      html = healHeader + checks.map((c) => {
        const dotCls = c.status === "ok" ? "on" : (c.status === "warn" ? "warn" : "fail");
        const dotStyle = c.status === "warn" ? 'style="background:var(--amber)"' : '';
        const fixBtn = c.fix_label ? `<button type="button" class="btn sm primary" data-doctor-fix="${esc(c.id)}" data-site="${esc(siteName)}" data-fix-action="${esc(c.fix_action || 'artisan')}" data-args="${esc(c.fix_params?.args || '')}" data-cmd="${esc(c.fix_params?.cmd || '')}">${esc(c.fix_label)}</button>` : "";
        const aiBtn = c.status !== "ok" ? `<button type="button" class="btn sm ghost" data-ai-doctor-fix="${esc(siteName)}" data-check-name="${esc(c.name)}" data-check-msg="${esc(c.message)}" title="Ask AI for solution">${icon("sparkles")} ${t("ai_fix", "Ask AI")}</button>` : "";
        return `
          <div class="doctor-row" style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 0;border-top:1px solid var(--border)">
            <div style="display:flex;align-items:center;gap:8px;min-width:0">
              <span class="dot ${dotCls}" ${dotStyle}></span>
              <div>
                <b style="font-size:12.5px">${esc(c.name)}</b>
                <div class="muted sm">${esc(c.message)}</div>
              </div>
            </div>
            <div style="display:flex;align-items:center;gap:6px">
              ${fixBtn}
              ${aiBtn}
            </div>
          </div>
        `;
      }).join("");
    }
    cache.doctorHtml = html;
    const liveEl = document.getElementById(`doctor-results-${siteName}`);
    if (liveEl) liveEl.innerHTML = html;
  } catch (err) {
    const errHtml = `<p style="color:var(--red);margin:0">Failed to run health check: ${esc(err.message)}</p>`;
    const liveEl = document.getElementById(`doctor-results-${siteName}`);
    if (liveEl) liveEl.innerHTML = errHtml;
  } finally {
    _overviewInflight.delete(flightKey);
  }
}

async function loadPackageAudit(siteName, force = false) {
  const cache = getOverviewCache(siteName);
  const initialEl = document.getElementById(`package-audit-results-${siteName}`);
  if (!force && cache.auditHtml) {
    if (initialEl) initialEl.innerHTML = cache.auditHtml;
    return;
  }
  const flightKey = `audit:${siteName}`;
  if (!force && _overviewInflight.has(flightKey)) return;
  _overviewInflight.add(flightKey);

  if (initialEl && (force || !cache.auditHtml)) {
    initialEl.innerHTML = `<p class="muted sm" style="margin:0"><span class="dot on"></span> Auditing packages…</p>`;
  }
  try {
    const res = await LD.call("package_audit", { name: siteName, force });
    const totalAdv = (res.composer_advisories?.length || 0) + (res.npm_vulnerabilities || 0);
    const outdated = res.composer_outdated || [];

    let html = "";
    if (totalAdv === 0 && outdated.length === 0) {
      html = `
        <div style="display:flex;align-items:center;gap:8px;color:var(--green)">
          <span class="dot on"></span>
          <span>All packages are secure and up to date.</span>
        </div>
      `;
    } else {
      if (totalAdv > 0) {
        html += `
          <div style="padding:10px 12px;background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.25);border-radius:6px;margin-bottom:10px">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px">
              <b style="color:var(--red);font-size:13px">${icon("alert")}${totalAdv} Security Vulnerabilit${totalAdv === 1 ? "y" : "ies"} Found</b>
              ${res.npm_vulnerabilities > 0 ? `<button type="button" class="btn sm" data-run-npm-fix="${esc(siteName)}">npm audit fix</button>` : ""}
            </div>
            <div style="margin-top:6px;display:flex;flex-direction:column;gap:4px">
              ${(res.composer_advisories || []).map((a) => `
                <div style="font-size:12px">
                  <b>${esc(a.package)}</b>: ${esc(a.title)} ${a.cve ? `<span class="chip sm" style="font-size:10px">${esc(a.cve)}</span>` : ""}
                  ${a.link ? `<a href="${esc(a.link)}" target="_blank" rel="noopener" class="link" style="margin-left:4px">View</a>` : ""}
                </div>
              `).join("")}
              ${res.npm_vulnerabilities > 0 ? `
                <div style="font-size:12px;color:var(--muted)">${res.npm_vulnerabilities} npm package vulnerabilit${res.npm_vulnerabilities === 1 ? "y" : "ies"}.</div>
              ` : ""}
            </div>
          </div>
        `;
      }

      if (outdated.length > 0) {
        html += `
          <div style="padding:10px 12px;background:var(--surface-2);border:1px solid var(--border);border-radius:6px">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px">
              <span style="font-size:13px;font-weight:600">${outdated.length} Outdated Package${outdated.length === 1 ? "" : "s"}</span>
              <button type="button" class="btn sm primary" data-composer-update="${esc(siteName)}">${icon("download")}composer update</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:4px;max-height:160px;overflow-y:auto">
              ${outdated.map((o) => `
                <div style="display:flex;align-items:center;justify-content:space-between;font-size:12px;padding:3px 0;border-bottom:1px solid var(--border)">
                  <span><b>${esc(o.name)}</b> <span class="muted">${esc(o.version)}</span></span>
                  <span class="chip sm" style="color:var(--accent);font-family:var(--mono)">→ ${esc(o.latest)}</span>
                </div>
              `).join("")}
            </div>
          </div>
        `;
      }
    }

    cache.auditHtml = html;
    const liveEl = document.getElementById(`package-audit-results-${siteName}`);
    if (liveEl) liveEl.innerHTML = html;
  } catch (err) {
    const liveEl = document.getElementById(`package-audit-results-${siteName}`);
    if (liveEl) liveEl.innerHTML = `<p style="color:var(--red);margin:0">Failed to audit packages: ${esc(err.message)}</p>`;
  } finally {
    _overviewInflight.delete(flightKey);
  }
}

async function loadFrameworkDiagnostics(siteName, force = false) {
  const cache = getOverviewCache(siteName);
  const initialEl = document.getElementById(`laravel-about-content-${siteName}`);
  if (!force && cache.aboutHtml) {
    if (initialEl) initialEl.innerHTML = cache.aboutHtml;
    return;
  }
  const flightKey = `about:${siteName}`;
  if (!force && _overviewInflight.has(flightKey)) return;
  _overviewInflight.add(flightKey);

  try {
    const res = await LD.call("about_info", { name: siteName });
    let html = "";
    if (!res.ok) {
      html = `<p class="muted sm" style="margin:0">Diagnostics unavailable (${esc(res.error || "artisan about failed")})</p>`;
    } else {
      const ab = res.about || {};
      const envSection = ab.environment || ab.Environment || {};
      const drivers = ab.drivers || ab.Drivers || {};

      const lv = envSection["Laravel Version"] || envSection["laravel_version"] || "10+";
      const pv = envSection["PHP Version"] || envSection["php_version"] || "8.x";
      const appEnv = envSection["App Environment"] || envSection["app_env"] || "local";
      const debug = envSection["App Debug"] !== undefined ? envSection["App Debug"] : true;
      const cacheD = drivers["Cache"] || drivers["cache"] || "file";
      const dbD = drivers["Database"] || drivers["database"] || "mysql";
      const queueD = drivers["Queue"] || drivers["queue"] || "sync";

      html = `
        <div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(130px, 1fr));gap:8px;font-size:12px">
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">Laravel</span>
            <b style="font-family:var(--mono)">v${esc(String(lv))}</b>
          </div>
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">PHP</span>
            <b style="font-family:var(--mono)">v${esc(String(pv))}</b>
          </div>
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">Environment</span>
            <b>${esc(String(appEnv))} ${debug ? '<span class="chip xs" style="color:var(--amber)">debug</span>' : ''}</b>
          </div>
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">Database</span>
            <b>${esc(String(dbD))}</b>
          </div>
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">Queue Driver</span>
            <b>${esc(String(queueD))}</b>
          </div>
          <div style="background:var(--surface-2);padding:8px 10px;border-radius:6px">
            <span class="muted xs" style="display:block">Cache</span>
            <b>${esc(String(cacheD))}</b>
          </div>
        </div>
      `;
    }
    cache.aboutHtml = html;
    const liveEl = document.getElementById(`laravel-about-content-${siteName}`);
    if (liveEl) liveEl.innerHTML = html;
  } catch (err) {
    const liveEl = document.getElementById(`laravel-about-content-${siteName}`);
    if (liveEl) liveEl.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  } finally {
    _overviewInflight.delete(flightKey);
  }
}

async function openEventsModal(siteName) {
  openModal({
    title: "Registered Events & Listeners",
    content: `<div id="events-modal-content" style="min-height:220px"><div class="loading-pane">${icon("pulse")} Loading events…</div></div>`,
    actions: [{ label: "Close", primary: true, run: () => {} }],
  });
  try {
    const res = await LD.call("events_list", { name: siteName });
    const mContent = document.getElementById("events-modal-content");
    if (!mContent) return;
    if (!res.ok) throw new Error(res.error || "Failed to load events");
    const evs = res.events || [];
    let items = [];
    if (Array.isArray(evs)) {
      items = evs;
    } else if (typeof evs === "object") {
      for (const [k, v] of Object.entries(evs)) {
        items.push({ event: k, listeners: Array.isArray(v) ? v : [v] });
      }
    }
    if (!items.length) {
      mContent.innerHTML = `<div class="muted sm" style="padding:20px;text-align:center">No registered application events discovered.</div>`;
      return;
    }
    mContent.innerHTML = `
      <div style="max-height:65vh;overflow-y:auto">
        <table class="routes-table" style="font-size:12px">
          <thead><tr><th>Event</th><th>Listener(s)</th></tr></thead>
          <tbody>
            ${items.map((it) => `
              <tr>
                <td><b style="font-family:var(--mono);font-size:11.5px">${esc(it.event || it.name || "Event")}</b></td>
                <td><span class="muted" style="font-family:var(--mono);font-size:11.5px">${esc(Array.isArray(it.listeners) ? it.listeners.join(", ") : String(it.listeners || "—"))}</span></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;
  } catch (err) {
    const mContent = document.getElementById("events-modal-content");
    if (mContent) mContent.innerHTML = `<div style="padding:16px;color:var(--red)">${esc(err.message)}</div>`;
  }
}

function openConfigInspectorModal(siteName) {
  openModal({
    title: "Config Inspector",
    content: `
      <div style="display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;gap:8px;align-items:center">
          <select id="config-inspector-select" class="select sm" style="width:180px;font-family:var(--mono)">
            <option value="app">config/app.php</option>
            <option value="database">config/database.php</option>
            <option value="auth">config/auth.php</option>
            <option value="cache">config/cache.php</option>
            <option value="queue">config/queue.php</option>
            <option value="mail">config/mail.php</option>
            <option value="services">config/services.php</option>
            <option value="session">config/session.php</option>
          </select>
          <button type="button" class="btn sm" id="btn-config-inspect-load">${icon("refresh")} Load</button>
        </div>
        <pre id="config-inspector-output" class="terminal" style="max-height:420px;overflow:auto;padding:12px;font-size:12px">Select config file and click Load</pre>
      </div>
    `,
    actions: [{ label: "Close", primary: true, run: () => {} }],
  });

  async function loadCfg() {
    const sel = document.getElementById("config-inspector-select");
    const out = document.getElementById("config-inspector-output");
    if (!sel || !out) return;
    out.textContent = "Loading configuration…";
    try {
      const res = await LD.call("config_show", { name: siteName, config: sel.value });
      if (res.config) {
        out.textContent = JSON.stringify(res.config, null, 2);
      } else if (res.raw) {
        out.textContent = res.raw;
      } else {
        out.textContent = res.error || "No config output.";
      }
    } catch (err) {
      out.textContent = `Error: ${err.message}`;
    }
  }
  document.getElementById("btn-config-inspect-load")?.addEventListener("click", loadCfg);
  document.getElementById("config-inspector-select")?.addEventListener("change", loadCfg);
  loadCfg();
}

async function openUpgradeAssistantModal(siteName) {
  openModal({
    title: "Laravel Upgrade Assistant",
    content: `<div id="upgrade-modal-content" style="min-height:180px"><div class="loading-pane">${icon("pulse")} Analyzing packages for compatibility…</div></div>`,
    actions: [{ label: "Close", primary: true, run: () => {} }],
  });
  try {
    const res = await LD.call("upgrade_check", { name: siteName });
    const mContent = document.getElementById("upgrade-modal-content");
    if (!mContent) return;
    if (!res.ok) throw new Error(res.error || "Upgrade check failed");

    mContent.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:12px">
        <div style="display:flex;align-items:center;justify-content:space-between;padding:12px 14px;background:var(--surface-2);border-radius:8px">
          <div>
            <div class="muted sm">Current Version: <b style="color:var(--text)">${esc(res.current_version)}</b></div>
            <div class="muted sm" style="margin-top:2px">Next Major Target: <b style="color:var(--accent)">${esc(res.target_version)}</b></div>
          </div>
          <button type="button" data-open-url="${esc(res.upgrade_guide_url)}" class="btn sm primary">${icon("browser")} Official Upgrade Guide</button>
        </div>

        ${res.blockers && res.blockers.length ? `
          <div>
            <b style="color:var(--red);font-size:13px">${icon("alert")} ${res.blockers.length} Blocking Dependency Conflicts:</b>
            <div class="card" style="margin-top:6px;max-height:220px;overflow-y:auto;background:var(--surface-1);padding:10px">
              ${res.blockers.map((b) => `<div style="font-family:var(--mono);font-size:11.5px;padding:3px 0;color:var(--text)">${esc(b)}</div>`).join("")}
            </div>
          </div>
        ` : `
          <div class="card" style="padding:14px;color:var(--green);display:flex;align-items:center;gap:8px">
            ${icon("check")} No obvious composer blockers detected for ${esc(res.target_version)}. You can prepare for upgrade!
          </div>
        `}
      </div>
    `;
  } catch (err) {
    const mContent = document.getElementById("upgrade-modal-content");
    if (mContent) mContent.innerHTML = `<div style="padding:16px;color:var(--red)">${esc(err.message)}</div>`;
  }
}

function npmCard(site) {
  const d = state.drawer.details || site || {};
  const loading = !state.drawer.details;
  const pm = d.npm_pm || d.package_manager || "npm";
  const hasPkg = Boolean(d.has_package_json || (d.npm_scripts && Object.keys(d.npm_scripts).length));
  const scriptsObj = d.npm_scripts || d.scripts || {};
  const scriptNames = Object.keys(scriptsObj);
  const titleLabel = window.t ? window.t("npm_commands", "NPM & Frontend Assets") : "NPM & Frontend Assets";

  const suggestions = [
    ...scriptNames.map((s) => ({ val: `run ${s}`, desc: scriptsObj[s] || "" })),
    ...(scriptsObj.build ? [] : [{ val: "run build", desc: "Build frontend assets" }]),
    ...(scriptsObj.dev ? [] : [{ val: "run dev", desc: "Start frontend dev watcher" }]),
    { val: "install", desc: "Install dependencies from package.json" },
    { val: "ci", desc: "Clean install from lockfile" },
    { val: "update", desc: "Update packages" },
    { val: "audit fix", desc: "Fix vulnerable dependencies" },
    { val: "outdated", desc: "Check outdated packages" },
  ];

  const statusChip = loading
    ? `<span class="chip sm muted">Checking…</span>`
    : hasPkg
      ? `<span class="chip sm ${d.node_modules_installed ? "ok" : "warn"}">${d.node_modules_installed ? "node_modules ready" : "node_modules missing"}</span>`
      : `<span class="chip sm muted">No package.json</span>`;

  return `
    <div class="card" id="npm-commands-card-${esc(site.name)}">
      <h3>${icon("terminal")}${esc(titleLabel)}
        <span class="right" style="display:flex;align-items:center;gap:6px">
          ${statusChip}
          <span class="chip sm mono">${esc(pm)}</span>
        </span>
      </h3>
      ${!loading && !hasPkg ? `
        <p class="muted sm" style="margin:0 0 10px">No <code>package.json</code> found yet. Initialize Node packages or run custom ${esc(pm)} commands below.</p>
        <div class="btn-row">
          <button type="button" class="btn sm" data-npm="init -y">${esc(pm)} init -y</button>
        </div>
      ` : `
        <div class="btn-row">
          <button type="button" class="btn sm" data-npm="install">${esc(pm)} install</button>
          <button type="button" class="btn sm primary" data-npm="run build" title="${esc(scriptsObj.build || "Build production assets")}">${icon("zap")}${esc(pm)} run build</button>
          ${scriptNames.filter((s) => s !== "build").map((s) => `
            <button type="button" class="btn sm" data-npm="run ${esc(s)}" title="${esc(scriptsObj[s])}">${esc(pm)} run ${esc(s)}</button>
          `).join("")}
          <button type="button" class="btn sm" data-npm="update">${esc(pm)} update</button>
        </div>
      `}
      <form class="artisan-input" data-npm-form>
        <span class="prefix">${esc(pm)}</span>
        <input name="args" list="npm-cmd-list-${esc(site.name)}" aria-label="${esc(pm)} command" placeholder="run build, run dev, install axios, audit fix…" spellcheck="false" autocorrect="off" autocapitalize="off">
        <datalist id="npm-cmd-list-${esc(site.name)}">
          ${suggestions.map((it) => `<option value="${esc(it.val)}">${esc(it.desc)}</option>`).join("")}
        </datalist>
        <button class="btn sm" type="submit">Run</button>
      </form>
      <form class="artisan-input" data-terminal-exec-form style="margin-top:8px">
        <span class="prefix">terminal $</span>
        <input name="command" aria-label="Terminal command" placeholder="Run any bash command: git status, php artisan route:list, npm run build, ls -la…" spellcheck="false" autocorrect="off" autocapitalize="off">
        <button class="btn sm" type="submit">Run</button>
      </form>
    </div>`;
}

function renderTunnelCard(site) {
  const tunnel = site.tunnel || {};
  const active = Boolean(tunnel.active);
  const url = tunnel.url || "";
  const qrSvg = (window.QRCode && url) ? window.QRCode.generateSVG(url, 140) : "";

  if (active) {
    return `
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;flex-wrap:wrap;gap:8px">
        <div style="display:flex;align-items:center;gap:8px">
          <span class="dot on"></span>
          <b>${window.t ? window.t("tunnel_active", "Tunnel Active") : "Tunnel Active"}</b>
          <span class="chip sm" style="font-family:var(--mono)">${esc(tunnel.mode || "quick")}</span>
          ${tunnel.pid ? `<span class="chip sm" style="color:var(--muted)">PID ${esc(tunnel.pid)}</span>` : ""}
        </div>
        <div style="display:flex;gap:6px">
          <button type="button" class="btn sm danger" data-tunnel="stop" data-name="${esc(site.name)}">${icon("stop")}${window.t ? window.t("stop_tunnel", "Stop Tunnel") : "Stop Tunnel"}</button>
          <button type="button" class="btn sm" data-tunnel="restart" data-name="${esc(site.name)}">${icon("refresh")}${window.t ? window.t("restart_tunnel", "Restart") : "Restart"}</button>
          <button type="button" class="btn sm ghost" data-tunnel-log-toggle="${esc(site.name)}">${icon("terminal")}${window.t ? window.t("tunnel_logs", "Logs") : "Logs"}</button>
        </div>
      </div>
      <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px">
        <input type="text" class="input sm" readonly value="${esc(url)}" style="flex:1;font-family:var(--mono)">
        <button type="button" class="btn sm" data-copy="${esc(url)}">${icon("copy")}Copy</button>
        <button type="button" class="btn sm ghost" data-open-url="${esc(url)}">${icon("browser")}Open</button>
        <button type="button" class="btn sm ghost" data-tunnel-qr-toggle="${esc(site.name)}">${icon("qrcode")}QR</button>
      </div>
      <div id="tunnel-qr-${esc(site.name)}" style="display:none;background:#fff;padding:12px;border-radius:8px;margin-bottom:10px;text-align:center">
        ${qrSvg}
        <div style="font-size:11px;color:#333;margin-top:6px">Scan with your smartphone camera to access this project live over HTTPS</div>
      </div>
      <div id="tunnel-log-box-${esc(site.name)}" style="display:none;margin-top:10px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
          <small class="muted">Live cloudflared logs</small>
          <button type="button" class="btn xs ghost" data-tunnel-log-refresh="${esc(site.name)}">${icon("refresh")}Refresh</button>
        </div>
        <pre class="terminal" id="tunnel-log-content-${esc(site.name)}" style="max-height:160px;overflow:auto;font-size:11px;padding:8px;margin:0"></pre>
      </div>
    `;
  }

  return `
    <p class="muted sm" style="margin:0 0 10px">Expose this site securely to the internet with Cloudflare Tunnel (HTTPS) for client previews, mobile testing, or webhooks.</p>
    <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:12px">
      <div style="display:flex;gap:16px;font-size:12px;flex-wrap:wrap">
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer">
          <input type="radio" name="tunnel-mode-${esc(site.name)}" value="quick" checked>
          <span><b>Quick Tunnel</b> (Free trycloudflare.com · No account required)</span>
        </label>
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer">
          <input type="radio" name="tunnel-mode-${esc(site.name)}" value="token" ${tunnel.has_token ? "checked" : ""}>
          <span><b>Custom Domain</b> (Cloudflare Zero Trust Token)</span>
        </label>
      </div>
      <div id="tunnel-token-wrap-${esc(site.name)}" style="${tunnel.has_token ? "" : "display:none"}">
        <input type="password" class="input sm" id="tunnel-token-input-${esc(site.name)}" placeholder="Paste Cloudflare Tunnel Token (eyJh...)" value="${esc(tunnel.token || "")}" style="width:100%">
        <small class="muted" style="display:block;margin-top:4px">From Cloudflare Zero Trust Dashboard &gt; Access &gt; Tunnels</small>
      </div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap">
      <button type="button" class="btn sm primary" data-start-custom-tunnel="${esc(site.name)}">${icon("zap")}${window.t ? window.t("start_tunnel", "Start Cloudflare Tunnel") : "Start Cloudflare Tunnel"}</button>
      <button type="button" class="btn sm ghost" data-tunnel-log-toggle="${esc(site.name)}">${icon("terminal")}${window.t ? window.t("tunnel_logs", "Past Logs") : "Past Logs"}</button>
    </div>
    <div id="tunnel-log-box-${esc(site.name)}" style="display:none;margin-top:10px">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
        <small class="muted">Recent cloudflared logs</small>
        <button type="button" class="btn xs ghost" data-tunnel-log-refresh="${esc(site.name)}">${icon("refresh")}Refresh</button>
      </div>
      <pre class="terminal" id="tunnel-log-content-${esc(site.name)}" style="max-height:160px;overflow:auto;font-size:11px;padding:8px;margin:0"></pre>
    </div>
  `;
}

function overviewTab(site) {
  const loading = !state.drawer.details;
  const ovCache = getOverviewCache(site.name);
  const worker = loading
    ? `<span class="muted">Checking…</span>`
    : !site.worker_configured
      ? `<p class="muted" style="margin:0 0 10px">No queue worker yet. Laravel Dev can keep <code>queue:work</code> running with Supervisor.</p>
         <button type="button" class="btn sm" data-action="worker-setup">${icon("layers")}Set up worker</button>`
      : `<div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
           <span class="dot ${site.worker ? "on" : "off"}"></span>${site.worker ? "Running" : "Stopped"}
           ${site.worker_settings?.effective_mode === "horizon" ? `<span class="chip sm">Horizon</span>` : ""}
         </div>
         <div class="btn-row">
           ${site.worker
             ? `<button type="button" class="btn sm" data-worker="restart">${icon("refresh")}Restart</button>
                <button type="button" class="btn sm" data-worker="stop">${icon("stop")}Stop</button>`
             : `<button type="button" class="btn sm" data-worker="start">${icon("play")}Start</button>`}
         </div>`;

  const sch = site.scheduler || {};
  const scheduler = loading
    ? `<span class="muted">Checking…</span>`
    : `<div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
         <span class="dot ${sch.enabled && sch.service === "active" ? "on" : "off"}"></span>
         ${sch.enabled ? (sch.service === "active" ? "Runs every minute" : `Enabled, but cron is ${esc(sch.service || "not running")}`) : "Off: scheduled tasks don't run on their own"}
       </div>
       <div class="btn-row">
         ${sch.enabled
           ? `<button type="button" class="btn sm" data-cron="disable">${icon("stop")}Disable</button>`
           : `<button type="button" class="btn sm" data-cron="enable">${icon("play")}Enable cron</button>`}
         <button type="button" class="btn sm ghost" data-tab="queue">Tasks &amp; output</button>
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
             ? `<button type="button" class="btn sm" data-reverb="restart">${icon("refresh")}Restart</button>
                <button type="button" class="btn sm danger" data-reverb="stop">${icon("stop")}Stop</button>`
             : `<button type="button" class="btn sm primary" data-reverb="start">${icon("play")}Start</button>`}
         </div>`;

  return `
    ${runsServer(site) ? serverCard(site) : ""}
    <div class="card">
      <dl class="info">
        <dt>${managed() ? "Domain" : "Local"}</dt><dd style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><a class="link text" data-open="browser">${esc(site.domain)}</a> <button type="button" class="btn sm ghost" data-manage-domains="${esc(site.name)}" style="margin-left:auto">${icon("globe")}Domains</button> <button type="button" class="btn sm ghost" data-share-site="${esc(site.name)}">${icon("share")}Share</button></dd>
        ${site.aliases && site.aliases.length > 0 ? `<dt>Aliases</dt><dd class="text muted" style="font-size:12px;font-family:var(--mono)">${site.aliases.map(a => `<a class="link" data-open="browser" data-custom-url="http://${esc(a)}">${esc(a)}</a>`).join(", ")}</dd>` : ""}
        <dt>Path</dt><dd><span class="text selectable" title="${esc(site.path)}">${esc(site.display_path)}</span>
          <button type="button" class="btn ghost icon-btn sm" data-copy="${esc(site.path)}" title="Copy path">${icon("copy")}</button></dd>
        ${managed() ? `<dt>PHP</dt><dd style="display:flex;align-items:center;gap:8px">
          <form class="inline-form" data-php-form>
            <select name="php" title="${t("php_isolate_tip", "Switch this site's PHP-FPM socket and environment")}">${phpOptions(site.php || defaultPhp())}</select>
            <button class="btn sm" type="submit">${t("save", "Apply")}</button>
          </form>
          ${site.php && site.php !== defaultPhp() ? `<button type="button" class="btn sm ghost" data-php-unisolate="${esc(site.name)}" title="${t("php_reset_default", "Reset to default PHP")}">${icon("refresh")}</button>` : ""}
        </dd>` : `<dt>PHP</dt><dd>${esc(state.phpVersions[0] || "not found on PATH")}</dd>`}
        ${site.node_version ? `<dt>Node.js</dt><dd><span class="chip">v${esc(site.node_version)}</span></dd>` : ""}
        ${site.laravel ? `<dt>Laravel</dt><dd>${esc(site.laravel)}</dd>` : ""}
        ${site.branch ? `<dt>Branch</dt><dd>${icon("branch")}${esc(site.branch)}</dd>` : ""}
      </dl>
    </div>

    ${site.type === "laravel" ? `
    <div class="card" id="team-config-card-${esc(site.name)}" style="display:none">
      <div id="team-config-content-${esc(site.name)}"></div>
    </div>` : ""}

    ${site.type === "laravel" ? `
    <div class="card site-services-card" id="site-services-card-${esc(site.name)}" style="display:none">
      <div class="card-head" style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
        <div>
          <h3 style="margin:0;display:flex;align-items:center;gap:8px">${icon("database")}${t("site_services_title", "Site Services")}</h3>
          <div class="muted sm" style="margin-top:2px">${t("site_services_desc", "Configure services for this project (Database, Queue, Cache, Broadcasting, Mail)")}</div>
        </div>
      </div>
      <div id="site-services-body-${esc(site.name)}" style="min-height:80px">
        <p class="muted sm" style="margin:0"><span class="dot on"></span> Loading services…</p>
      </div>
    </div>` : ""}

    ${site.type === "laravel" && managed() ? `
    <div class="card octane-card" id="octane-card-${esc(site.name)}">
      <div class="card-head">
        <div>
          <h3 style="margin:0;display:flex;align-items:center;gap:8px">${icon("activity")}${t("octane_title", "Laravel Octane")}</h3>
          <div class="muted sm" style="margin-top:2px">${t("octane_desc", "Supercharge your application performance with FrankenPHP, RoadRunner, or Swoole")}</div>
        </div>
        <span class="chip" id="octane-chip-${esc(site.name)}" style="margin:0">${site.runtime === "octane" ? "Octane" : "PHP-FPM"}</span>
      </div>
      <div id="octane-body-${esc(site.name)}"><p class="muted sm" style="margin:0">${t("loading", "Loading…")}</p></div>
    </div>` : ""}

    <div class="card">
      <h3>${icon("terminal")}Artisan &amp; Composer</h3>
      <div class="btn-row">
        <button type="button" class="btn sm" data-artisan="migrate">migrate</button>
        <button type="button" class="btn sm" data-artisan="migrate:fresh --seed" data-confirm="This drops every table in the database.">migrate:fresh --seed</button>
        <button type="button" class="btn sm" data-artisan="optimize:clear">optimize:clear</button>
        <button type="button" class="btn sm" data-artisan="storage:link">storage:link</button>
        <button type="button" class="btn sm" data-composer="install">composer install</button>
        <button type="button" class="btn sm" data-composer="update">composer update</button>
        <button type="button" class="btn sm" data-composer="dump-autoload">composer dump-autoload</button>
      </div>
      <form class="artisan-input" data-artisan-form>
        <span class="prefix">php artisan</span>
        <input name="args" list="artisan-cmd-list-${esc(site.name)}" aria-label="Artisan command" placeholder="make:model Post -m, route:list…" spellcheck="false" autocorrect="off" autocapitalize="off">
        <datalist id="artisan-cmd-list-${esc(site.name)}">${ovCache.artisanHtml || ""}</datalist>
        <button class="btn sm" type="submit">Run</button>
      </form>
      <form class="artisan-input" data-composer-form style="margin-top:8px">
        <span class="prefix">composer</span>
        <input name="args" list="composer-cmd-list-${esc(site.name)}" aria-label="Composer command" placeholder="update, require spatie/laravel-permission, dump-autoload…" spellcheck="false" autocorrect="off" autocapitalize="off">
        <datalist id="composer-cmd-list-${esc(site.name)}">
          <option value="update">Update dependencies to latest allowed versions</option>
          <option value="install">Install dependencies from composer.lock</option>
          <option value="dump-autoload">Regenerate Composer autoloader files</option>
          <option value="outdated --direct">Show outdated direct dependencies</option>
          <option value="audit">Scan dependencies for security advisories</option>
          <option value="diagnose">Diagnose Composer environment issues</option>
        </datalist>
        <button class="btn sm" type="submit">Run</button>
      </form>
      <form class="artisan-input" data-terminal-exec-form style="margin-top:8px">
        <span class="prefix">terminal $</span>
        <input name="command" aria-label="Terminal command" placeholder="Run any bash command: git status, php artisan route:list, npm run build, ls -la…" spellcheck="false" autocorrect="off" autocapitalize="off">
        <button class="btn sm" type="submit">Run</button>
      </form>
    </div>

    ${npmCard(site)}

    <div class="card" id="doctor-card" data-site="${esc(site.name)}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
        <h3 style="margin:0">${icon("pulse")}Health & Diagnostics (Doctor)</h3>
        <button type="button" class="btn sm ghost" data-doctor-refresh="${esc(site.name)}" title="Re-run health check">${icon("refresh")}Check</button>
      </div>
      <div id="doctor-results-${esc(site.name)}" class="doctor-results">
        ${ovCache.doctorHtml || `<p class="muted sm" style="margin:0">Scanning project health…</p>`}
      </div>
    </div>

    <div class="card" id="package-audit-card-${esc(site.name)}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
        <h3 style="margin:0">${icon("layers")}Packages &amp; Security</h3>
        <button type="button" class="btn sm ghost" data-audit-refresh="${esc(site.name)}" title="Re-scan package security and updates">${icon("refresh")}Audit</button>
      </div>
      <div id="package-audit-results-${esc(site.name)}" class="package-audit-results">
        ${ovCache.auditHtml || `<p class="muted sm" style="margin:0">Checking package dependencies…</p>`}
      </div>
    </div>

    ${managed() ? `<div class="card">
      <h3>${icon("layers")}Queue worker</h3>
      ${worker}
    </div>

    <div class="card">
      <h3>${icon("pulse")}Scheduler (cron)</h3>
      ${scheduler}
    </div>

    <div class="card">
      <h3>${icon("zap")}Reverb WebSocket</h3>
      ${reverb}
    </div>` : ""}

    <div class="card" id="tunnel-card-${esc(site.name)}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
        <h3 style="margin:0">${icon("cloud")}${window.t ? window.t("cloudflare_tunnel", "Cloudflare Tunnel (Public URL)") : "Cloudflare Tunnel (Public URL)"}</h3>
        <button type="button" class="btn sm ghost" data-share-site="${esc(site.name)}" title="Share &amp; QR">${icon("share")}Share &amp; QR</button>
      </div>
      ${renderTunnelCard(site)}
    </div>

    ${(site.dev_tools?.horizon || site.dev_tools?.telescope || site.dev_tools?.pulse) ? `
    <div class="card">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
        <h3 style="margin:0">${icon("browser")}Developer Dashboards</h3>
      </div>
      <p class="muted sm" style="margin:0 0 10px">Quick access to web dashboards for installed Laravel packages:</p>
      <div class="btn-row">
        ${site.dev_tools?.horizon ? `<button type="button" class="btn sm" data-open-url="${esc(site.url)}/horizon">${icon("layers")}Horizon</button>` : ""}
        ${site.dev_tools?.telescope ? `<button type="button" class="btn sm" data-open-url="${esc(site.url)}/telescope">${icon("search")}Telescope</button>` : ""}
        ${site.dev_tools?.pulse ? `<button type="button" class="btn sm" data-open-url="${esc(site.url)}/pulse">${icon("pulse")}Pulse</button>` : ""}
      </div>
    </div>` : ""}

    ${site.type === "laravel" ? `
    <div class="card" id="laravel-about-card-${esc(site.name)}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;flex-wrap:wrap;gap:8px">
        <h3 style="margin:0">${icon("zap")}Framework Diagnostics &amp; Tools</h3>
        <div style="display:flex;gap:6px">
          <button type="button" class="btn sm ghost" data-open-events-modal="${esc(site.name)}">${icon("pulse")} Events</button>
          <button type="button" class="btn sm ghost" data-open-config-modal="${esc(site.name)}">${icon("file")} Config</button>
          <button type="button" class="btn sm ghost" data-open-upgrade-modal="${esc(site.name)}">${icon("arrow-up")} Upgrade Check</button>
        </div>
      </div>
      <div id="laravel-about-content-${esc(site.name)}">
        ${ovCache.aboutHtml || `<div class="loading-pane sm">${icon("pulse")} Inspecting environment…</div>`}
      </div>
    </div>` : ""}

    <div class="card danger-zone">
      <h3>${icon("wrench")}Maintenance</h3>
      ${managed() ? `<div class="row-item"><div><b>Repair</b><small>Rewrite Nginx config, fix permissions and .env.</small></div>
        <button type="button" class="btn sm" data-action="repair">${icon("wrench")}Repair</button></div>
      <div class="row-item"><div><b>HTTPS</b><small>${site.ssl ? "Trusted local certificate is active. Re-issue it if the browser complains." : "Issue a trusted local certificate and serve on https://."}</small></div>
        <button type="button" class="btn sm" data-action="secure">${icon("lock")}${site.ssl ? "Renew" : "Secure"}</button></div>
      <div class="row-item"><div><b>Diagnose</b><small>Check folder, Nginx, hosts entry and HTTP response.</small></div>
        <button type="button" class="btn sm" data-action="diagnose">${icon("pulse")}Diagnose</button></div>` : ""}
      <div class="row-item"><div><b>Unlink</b><small>Stop serving it. Files and database stay.</small></div>
        <button type="button" class="btn sm danger" data-action="unlink">${icon("unlink")}Unlink</button></div>
      <div class="row-item"><div><b>Delete</b><small>${managed() ? "Removes the folder, database and config." : "Removes the folder."} Cannot be undone.</small></div>
        <button type="button" class="btn sm danger" data-action="delete">${icon("trash")}Delete</button></div>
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
        <button type="button" class="btn sm primary" data-app-run="app-install">${django ? "pip install" : `${esc(d.package_manager || "npm")} install`}</button></div>` : ""}
      <div class="btn-row">
        ${site.running
          ? `<button type="button" class="btn sm" data-app="restart">${icon("refresh")}Restart</button>
             <button type="button" class="btn sm" data-app="stop">${icon("stop")}Stop</button>
             <button type="button" class="btn sm" data-tab="logs">${icon("pulse")}Output</button>`
          : `<button type="button" class="btn sm primary" data-app="start">${icon("play")}Start</button>`}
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
  const pm = d.package_manager || d.npm_pm || "npm";
  const scripts = Object.keys(d.scripts || {}).filter((n) => !["dev", "start", "preview"].includes(n));
  return `
    ${serverCard(site)}

    <div class="card">
      <dl class="info">
        ${managed() ? `<dt>Domain</dt><dd style="display:flex;align-items:center;gap:8px;flex-wrap:wrap"><a class="link text" data-open="browser">${esc(site.domain)}</a> <button type="button" class="btn sm ghost" data-manage-domains="${esc(site.name)}" style="margin-left:auto">${icon("globe")}Domains</button></dd>` : ""}
        <dt>Local</dt><dd style="display:flex;align-items:center;gap:8px"><a class="link text mono" data-open="browser">localhost:${esc(site.port)}</a> <button type="button" class="btn sm ghost" data-share-site="${esc(site.name)}" style="margin-left:auto">${icon("share")}Share</button></dd>
        <dt>Path</dt><dd><span class="text selectable" title="${esc(site.path)}">${esc(site.display_path)}</span>
          <button type="button" class="btn ghost icon-btn sm" data-copy="${esc(site.path)}" title="Copy path">${icon("copy")}</button></dd>
        <dt>Type</dt><dd>${typeChip(site)}</dd>
        ${django && d.python ? `<dt>Python</dt><dd><span class="text mono" title="${esc(d.python)}">${esc(d.python.replace(state.home, "~"))}</span></dd>` : ""}
        ${site.branch ? `<dt>Branch</dt><dd>${icon("branch")}${esc(site.branch)}</dd>` : ""}
      </dl>
    </div>

    ${site.type === "laravel" ? `
    <div class="card" id="team-config-card-${esc(site.name)}" style="display:none">
      <div id="team-config-content-${esc(site.name)}"></div>
    </div>` : ""}

    ${site.type === "laravel" ? `
    <div class="card site-services-card" id="site-services-card-${esc(site.name)}" style="display:none">
      <div class="card-head" style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
        <div>
          <h3 style="margin:0;display:flex;align-items:center;gap:8px">${icon("database")}${t("site_services_title", "Site Services")}</h3>
          <div class="muted sm" style="margin-top:2px">${t("site_services_desc", "Configure services for this project (Database, Queue, Cache, Broadcasting, Mail)")}</div>
        </div>
      </div>
      <div id="site-services-body-${esc(site.name)}" style="min-height:80px">
        <p class="muted sm" style="margin:0"><span class="dot on"></span> Loading services…</p>
      </div>
    </div>` : ""}

    <div class="card">
      ${django ? `
        <h3>${icon("terminal")}manage.py</h3>
        <div class="btn-row">
          <button type="button" class="btn sm" data-manage="migrate">migrate</button>
          <button type="button" class="btn sm" data-manage="makemigrations">makemigrations</button>
          <button type="button" class="btn sm" data-manage="collectstatic --noinput">collectstatic</button>
          <button type="button" class="btn sm" data-manage="check">check</button>
          <button type="button" class="btn sm" data-app-run="app-install">pip install -r requirements.txt</button>
        </div>
        <form class="artisan-input" data-manage-form>
          <span class="prefix">python manage.py</span>
          <input name="args" aria-label="Django manage.py command" placeholder="startapp blog" spellcheck="false" autocorrect="off" autocapitalize="off">
          <button class="btn sm" type="submit">Run</button>
        </form>` : `
        <h3>${icon("terminal")}Scripts <span class="right muted">${esc(pm)}</span></h3>
        <div class="btn-row">
          <button type="button" class="btn sm" data-app-run="app-install">${esc(pm)} install</button>
          <button type="button" class="btn sm primary" data-npm="run build">${icon("zap")}${esc(pm)} run build</button>
          ${scripts.filter((n) => n !== "build").map((n) => `<button type="button" class="btn sm" data-script="${esc(n)}" title="${esc((d.scripts || {})[n])}">${esc(n)}</button>`).join("")}
        </div>
        <form class="artisan-input" data-npm-form>
          <span class="prefix">${esc(pm)}</span>
          <input name="args" aria-label="${esc(pm)} command" placeholder="run build, install axios, audit fix…" spellcheck="false" autocorrect="off" autocapitalize="off">
          <button class="btn sm" type="submit">Run</button>
        </form>`}
    </div>

    ${django ? npmCard(site) : ""}

    <div class="card" id="tunnel-card-${esc(site.name)}">
      <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px">
        <h3 style="margin:0">${icon("cloud")}${window.t ? window.t("cloudflare_tunnel", "Cloudflare Tunnel (Public URL)") : "Cloudflare Tunnel (Public URL)"}</h3>
        <button type="button" class="btn sm ghost" data-share-site="${esc(site.name)}" title="Share &amp; QR">${icon("share")}Share &amp; QR</button>
      </div>
      ${renderTunnelCard(site)}
    </div>

    <div class="card danger-zone">
      <h3>${icon("wrench")}Maintenance</h3>
      ${managed() ? `<div class="row-item"><div><b>Repair</b><small>Rewrite the nginx proxy and the .test domain.</small></div>
        <button type="button" class="btn sm" data-action="repair">${icon("wrench")}Repair</button></div>
      <div class="row-item"><div><b>HTTPS</b><small>${site.ssl ? "Trusted local certificate is active. Re-issue it if the browser complains." : "Issue a trusted local certificate and serve on https://."}</small></div>
        <button type="button" class="btn sm" data-action="secure">${icon("lock")}${site.ssl ? "Renew" : "Secure"}</button></div>` : ""}
      <div class="row-item"><div><b>Unlink</b><small>Stop serving it. Files stay.</small></div>
        <button type="button" class="btn sm danger" data-action="unlink">${icon("unlink")}Unlink</button></div>
      <div class="row-item"><div><b>Delete</b><small>Removes the folder and config. Cannot be undone.</small></div>
        <button type="button" class="btn sm danger" data-action="delete">${icon("trash")}Delete</button></div>
    </div>`;
}

function gitTab(site) {
  const g = site.git || {};
  const sync = !g.upstream
    ? `<span class="chip">No upstream</span>`
    : g.ahead || g.behind
      ? `${g.behind ? `<span class="chip warn">${icon("download")}${g.behind} behind</span>` : ""}${g.ahead ? `<span class="chip php">${icon("upload")}${g.ahead} ahead</span>` : ""}`
      : `<span class="chip ok">${icon("check")}Up to date</span>`;

  return `
    <div id="git-details-${site.name}">
      <div class="card">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:12px">
          <div style="display:flex;align-items:center;gap:8px">
            <span class="muted sm" style="font-weight:600">Branch:</span>
            <select id="git-branch-select-${site.name}" class="input sm" style="max-width:220px;height:28px;padding:2px 8px">
              <option value="${esc(g.branch || "")}">${esc(g.branch || "Loading…")}</option>
            </select>
            <button class="btn sm" id="git-branch-switch-${site.name}">${icon("branch")}Switch</button>
            <button class="btn sm ghost" id="git-branch-new-${site.name}">+ New</button>
          </div>
          <div style="display:flex;align-items:center;gap:6px">
            ${sync}
          </div>
        </div>
        <div class="btn-row">
          <button class="btn sm" data-git="fetch">${icon("refresh")}Fetch</button>
          <button class="btn sm" data-git="pull">${icon("download")}Pull</button>
          <button class="btn sm" data-git="push">${icon("upload")}Push</button>
          <button class="btn sm" data-open="terminal">${icon("terminal")}Terminal</button>
        </div>
      </div>

      <div class="card">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px">
          <h3 style="margin:0">${icon("file")}Changes</h3>
          <div style="display:flex;align-items:center;gap:6px">
            <span id="git-stash-count-${site.name}"></span>
            <button class="btn sm ghost" id="git-stash-push-${site.name}" title="Stash uncommitted changes">${icon("folder")}Stash</button>
            <button class="btn sm ghost" id="git-stash-pop-${site.name}" title="Apply and remove latest stash" disabled>Pop</button>
          </div>
        </div>
        <div id="git-files-list-${site.name}" style="display:flex;flex-direction:column;gap:4px">
          <p class="muted sm" style="margin:4px 0"><span class="dot on"></span> Loading git status…</p>
        </div>
      </div>

      <div class="card" id="git-commit-card-${site.name}" style="display:none">
        <h3 style="margin:0 0 10px 0">${icon("check")}Commit Changes</h3>
        <div style="display:flex;gap:8px;align-items:center">
          <input type="text" id="git-commit-msg-${site.name}" class="input sm" placeholder="Commit message (e.g. Update user controller)" style="flex:1">
          <button class="btn primary sm" id="git-commit-btn-${site.name}">${icon("check")}Commit All</button>
        </div>
      </div>

      <div class="card" id="git-diff-viewer-${site.name}" hidden style="margin-top:12px">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
          <span style="font-weight:600;font-size:13px" id="git-diff-title-${site.name}">Diff</span>
          <button class="btn sm ghost" id="git-diff-close-${site.name}" data-close-diff="${site.name}">${icon("x")}Close</button>
        </div>
        <pre class="terminal diff-view" id="git-diff-content-${site.name}" style="max-height:360px;overflow-y:auto;font-family:monospace;font-size:12px;padding:8px;border-radius:6px;line-height:1.5;white-space:pre-wrap;background:var(--surface-2);color:var(--text)"></pre>
      </div>

      <div class="card" id="git-workspaces-card-${site.name}">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:10px">
          <div>
            <h3 style="margin:0">${icon("branch")}${t("workspaces", "Git Workspaces")}</h3>
            <div class="muted sm">Run multiple Git branches in parallel on dedicated subdomains (branch.domain.test)</div>
          </div>
          <button class="btn sm primary" id="git-workspace-new-${site.name}">+ ${t("workspace_create", "New Workspace")}</button>
        </div>
        <div id="git-workspaces-list-${site.name}" style="display:flex;flex-direction:column;gap:6px">
          <p class="muted sm" style="margin:4px 0"><span class="dot on"></span> Loading workspaces…</p>
        </div>
      </div>
    </div>
  `;
}

function formatGitDiff(raw) {
  if (!raw) return '<span class="muted">(No diff)</span>';
  return raw.split("\n").map((line) => {
    const safe = esc(line);
    if (line.startsWith("+++") || line.startsWith("---")) return `<span style="color:var(--muted);font-weight:600">${safe}</span>`;
    if (line.startsWith("+")) return `<span style="color:var(--green);background:rgba(34,197,94,0.1);display:block">${safe}</span>`;
    if (line.startsWith("-")) return `<span style="color:var(--red);background:rgba(239,68,68,0.1);display:block">${safe}</span>`;
    if (line.startsWith("@@")) return `<span style="color:#a855f7;font-weight:600;display:block">${safe}</span>`;
    return `<span>${safe}</span>`;
  }).join("\n");
}

async function loadGitTabDetails(siteName) {
  const container = document.getElementById(`git-details-${siteName}`);
  if (!container) return;
  try {
    const info = await LD.call("git_info", { name: siteName });
    if (!info.is_git) {
      container.innerHTML = `<div class="card"><p class="muted sm" style="margin:0">Not a Git repository.</p></div>`;
      return;
    }

    const branchSelect = document.getElementById(`git-branch-select-${siteName}`);
    if (branchSelect) {
      const branches = info.branches || [];
      branchSelect.innerHTML = branches.map((b) => `<option value="${esc(b)}" ${b === info.branch ? "selected" : ""}>${esc(b)}${b === info.branch ? " (current)" : ""}</option>`).join("");
    }

    const stashesCount = (info.stashes || []).length;
    const stashCountEl = document.getElementById(`git-stash-count-${siteName}`);
    if (stashCountEl) {
      stashCountEl.innerHTML = stashesCount > 0
        ? `<span class="chip php">${icon("folder")}${stashesCount} stash${stashesCount > 1 ? "es" : ""}</span>`
        : `<span class="muted sm">No stashes</span>`;
    }
    const stashPopBtn = document.getElementById(`git-stash-pop-${siteName}`);
    if (stashPopBtn) stashPopBtn.disabled = stashesCount === 0;

    const filesList = document.getElementById(`git-files-list-${siteName}`);
    const commitCard = document.getElementById(`git-commit-card-${siteName}`);
    const files = info.files || [];

    if (files.length === 0) {
      if (filesList) filesList.innerHTML = `<p class="muted sm" style="margin:4px 0">${icon("check")}Working tree clean. No uncommitted changes.</p>`;
      if (commitCard) commitCard.style.display = "none";
    } else {
      if (commitCard) commitCard.style.display = "block";
      if (filesList) {
        filesList.innerHTML = files.map((f) => {
          let chipClass = "php";
          if (f.status === "M") chipClass = "warn";
          else if (f.status === "A") chipClass = "ok";
          else if (f.status === "D") chipClass = "danger";
          return `
            <div class="row-item" style="padding:6px 0;align-items:center">
              <div style="display:flex;align-items:center;gap:8px;overflow:hidden">
                <span class="chip ${chipClass}" style="min-width:24px;text-align:center;font-weight:700">${esc(f.status)}</span>
                <span class="mono" style="font-size:13px;word-break:break-all">${esc(f.file)}</span>
              </div>
              <button class="btn sm ghost" data-git-diff-file="${esc(f.file)}" style="flex-shrink:0">${icon("code")}Diff</button>
            </div>
          `;
        }).join("");

        filesList.querySelectorAll("[data-git-diff-file]").forEach((btn) => {
          btn.addEventListener("click", () => showGitDiff(siteName, btn.dataset.gitDiffFile));
        });
      }
    }

    const switchBtn = document.getElementById(`git-branch-switch-${siteName}`);
    if (switchBtn) {
      switchBtn.onclick = () => {
        const sel = document.getElementById(`git-branch-select-${siteName}`);
        const targetBranch = sel?.value;
        if (targetBranch && targetBranch !== info.branch) {
          runAction("git-checkout", { name: siteName, branch: targetBranch });
        }
      };
    }

    const newBranchBtn = document.getElementById(`git-branch-new-${siteName}`);
    if (newBranchBtn) {
      newBranchBtn.onclick = async () => {
        const name = await promptModal("New Branch", "Branch name:", "");
        if (name) {
          runAction("git-checkout", { name: siteName, branch: name, new: true });
        }
      };
    }

    const stashPushBtn = document.getElementById(`git-stash-push-${siteName}`);
    if (stashPushBtn) {
      stashPushBtn.onclick = () => runAction("git-stash", { name: siteName, op: "push" });
    }

    const stashPopBtnEl = document.getElementById(`git-stash-pop-${siteName}`);
    if (stashPopBtnEl) {
      stashPopBtnEl.onclick = () => runAction("git-stash", { name: siteName, op: "pop" });
    }

    const commitBtn = document.getElementById(`git-commit-btn-${siteName}`);
    if (commitBtn) {
      commitBtn.onclick = () => {
        const input = document.getElementById(`git-commit-msg-${siteName}`);
        const msg = (input?.value || "").trim();
        if (!msg) {
          toast("error", "Commit message required", "Please enter a message before committing.");
          return;
        }
        runAction("git-commit", { name: siteName, message: msg });
      };
    }

    const diffCloseBtn = document.getElementById(`git-diff-close-${siteName}`);
    if (diffCloseBtn) {
      diffCloseBtn.onclick = () => {
        const viewer = document.getElementById(`git-diff-viewer-${siteName}`);
        if (viewer) viewer.hidden = true;
      };
    }

    // Load branch workspaces
    const wsListEl = document.getElementById(`git-workspaces-list-${siteName}`);
    if (wsListEl) {
      LD.call("workspaces_list", { name: siteName }).then((res) => {
        const list = res.workspaces || [];
        if (!list.length) {
          wsListEl.innerHTML = `<p class="muted sm" style="margin:4px 0">No branch workspaces created yet. Create one to test a branch on its own isolated subdomain.</p>`;
          return;
        }
        wsListEl.innerHTML = list.map((ws) => `
          <div class="row-item" style="padding:8px 10px;border:1px solid var(--border);border-radius:6px;background:var(--bg);align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
            <div>
              <div style="display:flex;align-items:center;gap:6px">
                <span class="dot on"></span>
                <b style="font-size:13px">${esc(ws.branch)}</b>
                <span class="chip sm muted" style="font-family:var(--mono)">${esc(ws.commit || "")}</span>
              </div>
              <div style="margin-top:2px">
                <a class="link text sm" data-open="browser" data-custom-url="${esc(ws.url)}" style="font-weight:600">${esc(ws.url)}</a>
                <span class="muted sm" style="margin-left:6px;font-family:var(--mono);font-size:11px">${esc(ws.path)}</span>
              </div>
            </div>
            <div style="display:flex;gap:6px">
              <button class="btn sm ghost" data-open-workspace-url="${esc(ws.url)}">${icon("browser")}Open</button>
              <button class="btn sm ghost" data-workspace-merge="${esc(ws.branch)}">${icon("git-merge", "git")}${t("workspace_merge", "Merge")}</button>
              <button class="btn sm danger ghost" data-workspace-delete="${esc(ws.branch)}">${icon("trash")}${t("workspace_delete", "Delete")}</button>
            </div>
          </div>
        `).join("");

        wsListEl.querySelectorAll("[data-open-workspace-url]").forEach((b) => {
          b.onclick = () => window.open(b.dataset.openWorkspaceUrl, "_blank");
        });
        wsListEl.querySelectorAll("[data-workspace-merge]").forEach((b) => {
          b.onclick = async () => {
            const br = b.dataset.workspaceMerge;
            if (!(await confirmModal({
              title: `${t("workspace_merge", "Merge Workspace")} (${br})`,
              message: `${t("workspace_merge_confirm", "Merge this branch into the primary branch?")}`,
              confirm: t("workspace_merge", "Merge"),
            }))) return;
            runAction("workspace-merge", { name: siteName, branch: br }).then(() => loadGitTabDetails(siteName));
          };
        });
        wsListEl.querySelectorAll("[data-workspace-delete]").forEach((b) => {
          b.onclick = async () => {
            const br = b.dataset.workspaceDelete;
            if (!(await confirmModal({ title: `Delete Workspace?`, message: `Remove worktree and virtual host for branch '${br}'?`, confirm: "Delete", danger: true }))) return;
            runAction("workspace-delete", { name: siteName, branch: br }).then(() => loadGitTabDetails(siteName));
          };
        });
      }).catch((err) => {
        if (wsListEl) wsListEl.innerHTML = `<p class="muted sm" style="color:var(--red)">Failed to load workspaces: ${esc(err.message)}</p>`;
      });
    }

    const newWsBtn = document.getElementById(`git-workspace-new-${siteName}`);
    if (newWsBtn) {
      newWsBtn.onclick = async () => {
        const opts = await workspaceCreateModal({ siteName });
        if (opts && opts.branch) {
          runAction("workspace-create", {
            name: siteName,
            branch: opts.branch,
            database: opts.database,
            no_migrate: opts.no_migrate,
          }).then(() => loadGitTabDetails(siteName));
        }
      };
    }
  } catch (err) {
    if (container) container.innerHTML = `<p style="color:var(--red);margin:0">Failed to load Git details: ${esc(err.message)}</p>`;
  }
}

async function showGitDiff(siteName, file) {
  const viewer = document.getElementById(`git-diff-viewer-${siteName}`);
  const title = document.getElementById(`git-diff-title-${siteName}`);
  const content = document.getElementById(`git-diff-content-${siteName}`);
  if (!viewer || !content) return;
  viewer.hidden = false;
  title.textContent = file ? `Diff: ${file}` : "Diff";
  content.innerHTML = `<span class="muted">Loading diff…</span>`;
  try {
    const res = await LD.call("git_diff", { name: siteName, file });
    content.innerHTML = formatGitDiff(res.diff);
  } catch (err) {
    content.innerHTML = `<span style="color:var(--red)">Failed to load diff: ${esc(err.message)}</span>`;
  }
}

function logSource(site) {
  if (isApp(site)) return "app";
  return runsServer(site) && state.drawer.logSource === "app" ? "app" : "laravel";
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

  if (task.status === "success") {
    toast("success", task.title, "Finished successfully");
  } else if (task.status === "error") {
    state.activeTask = task.id;
    renderTasks();
    renderTaskOutput();
    openActivity();
    toast("error", task.title, "Failed — see Activity output");
  }

  window.Servers?.onTaskDone(task);
  window.dispatchEvent(new CustomEvent("ld:task-done", { detail: task }));
  const titleLower = (task.title || "").toLowerCase();
  const isWorkerOrCron = titleLower.includes("worker") || titleLower.includes("scheduler") || titleLower.includes("cron");
  const isPkgOrDiag = /^(composer|npm|pnpm|yarn|bun)\b/i.test(task.title || "") || titleLower.includes("repair");
  const shouldForce = Boolean(
    task.site &&
    task.site === state.drawer.name &&
    isWorkerOrCron &&
    state.drawer.tab === "queue"
  );
  if (task.site && isPkgOrDiag) {
    const ovCache = _overviewCache.get(task.site);
    if (ovCache) {
      ovCache.doctorHtml = "";
      ovCache.auditHtml = "";
    }
    if (task.site === state.drawer.name && state.drawer.tab === "overview") {
      loadDoctorDiagnostics(task.site, true);
      loadPackageAudit(task.site, true);
    }
  }
  if (task.site) refreshSites(shouldForce);
  if (task.site && task.site === state.drawer.name && state.drawer.tab === "git") {
    setTimeout(() => loadGitTabDetails(task.site), 500);
  }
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
const SERVICE_ICONS = { Nginx: "globe", Database: "database", Redis: "zap", Supervisor: "layers", Mailpit: "mail", Meilisearch: "search", MinIO: "database" };
const SERVICE_URLS = {
  Mailpit: { url: "http://localhost:8025", label: ":8025" },
  Meilisearch: { url: "http://localhost:7700", label: ":7700" },
  MinIO: { url: "http://localhost:9001", label: ":9001" },
};

async function refreshServices() {
  try {
    state.services = await LD.call("services");
  } catch { return; }
  renderServices();
}

function statusDot(status) {
  return `<span class="dot ${status === "active" ? "on" : status === "failed" ? "fail" : status === "not_installed" ? "warn" : "off"}"></span>`;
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
    const notInstalled = s.status === "not_installed" || s.installed === false;
    const web = SERVICE_URLS[s.label];
    const canUseInProject = ["Mailpit", "Redis", "Meilisearch", "MinIO"].includes(s.label);

    let buttonsHtml = "";
    if (notInstalled) {
      buttonsHtml = `<button class="btn sm primary" data-service-install="${esc(s.unit)}">${icon("download")}Install ${esc(s.label)}</button>`;
    } else {
      buttonsHtml = `
        ${active
          ? `<button class="btn sm" data-service="restart" data-unit="${esc(s.unit)}">${icon("refresh")}Restart</button>
             <button class="btn sm" data-service="stop" data-unit="${esc(s.unit)}">${icon("stop")}Stop</button>`
          : `<button class="btn sm primary" data-service="start" data-unit="${esc(s.unit)}">${icon("play")}Start</button>`}
        ${web && active
          ? `<button class="btn sm ghost" data-open-url="${esc(web.url)}" title="Open Web UI">${icon("browser")}Open UI (${esc(web.label)})</button>`
          : ""}
        ${canUseInProject && (active || s.label === "Mailpit" || s.label === "Redis")
          ? `<button class="btn sm ghost" data-service-env="${esc(s.label.toLowerCase())}" title="Configure in project .env" style="margin-left:auto">${icon("plus")}Use in project</button>`
          : ""}
      `;
    }

    return `
      <div class="card service-card">
        <div class="service-top">
          <div class="service-icon">${icon(SERVICE_ICONS[s.label] || "cpu")}</div>
          <div><div class="service-name">${esc(s.label)}</div><div class="service-desc">${esc(s.description)} · <code>${esc(s.unit)}</code></div></div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <div class="service-status" style="margin-left:0">${statusDot(s.status)}${esc(s.status === "not_installed" ? "Not installed" : s.status)}</div>
        </div>
        <div class="btn-row">
          ${buttonsHtml}
        </div>
      </div>`;
  }).join("") || `<p class="muted">No supported services found. Install nginx, MySQL/MariaDB and PHP-FPM, or rerun install.sh.</p>`;

  const fpm = Object.fromEntries(state.services.filter((s) => /^php[0-9.]*-fpm$/.test(s.unit)).map((s) => [s.unit.replace(/^php|-fpm$/g, ""), s.status]));

  if (!document.activeElement || !document.activeElement.closest("#php-list")) {
    state.phpInfo = state.phpInfo || {};

    if (!state.phpInstallableLoading && !state.phpInstallable) {
      state.phpInstallableLoading = true;
      LD.call("php_installable").then((res) => {
        state.phpInstallable = res.versions || [];
        state.phpInstallableLoading = false;
        renderServices();
      }).catch(() => { state.phpInstallableLoading = false; });
    }

    const installable = state.phpInstallable || [];
    const installHtml = installable.length ? `
      <div class="card" style="margin-bottom:16px;padding:14px 16px">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px">
          <div>
            <b style="font-size:14px">${t("php_install_title", "Install PHP Versions")}</b>
            <div class="muted sm">${t("php_install_desc", "Install multiple PHP versions side-by-side with required extensions.")}</div>
          </div>
        </div>
        <div style="display:flex;gap:10px;flex-wrap:wrap">
          ${installable.map(item => `
            <div style="display:flex;align-items:center;gap:8px;padding:6px 12px;border:1px solid var(--border);border-radius:8px;background:var(--bg)">
              <b style="font-size:13px">PHP ${esc(item.version)}</b>
              ${item.status === "installed" 
                ? `<span class="chip ok" style="margin:0">${t("php_installed", "Installed")}</span>` 
                : `<button type="button" class="btn sm primary" data-php-install="${esc(item.version)}" style="padding:2px 8px;font-size:11px">${t("php_install_btn", "Install")}</button>`}
            </div>
          `).join("")}
        </div>
      </div>
    ` : "";

    const cardsHtml = state.phpVersions.map((v) => {
      const info = state.phpInfo[v];
      if (!info) {
        LD.call("php_info", { version: v }).then((res) => {
          state.phpInfo[v] = res;
          renderServices();
        }).catch(() => {});
        return `
          <div class="card php-card">
            <div class="php-header">
              <b>PHP ${esc(v)}</b>
              <small>${fpm[v] ? `${statusDot(fpm[v])} FPM ${esc(fpm[v])}` : "CLI only"}</small>
              ${v === defaultPhp() ? `<span class="chip php">default</span>` : ""}
            </div>
            <div class="muted sm">Loading PHP settings...</div>
          </div>`;
      }

      const xdebugBtn = `
        <button class="btn sm ${info.xdebug ? "" : "ghost"}" data-php-xdebug="${esc(v)}" data-enable="${info.xdebug ? "0" : "1"}" title="Toggle Xdebug">
          ${icon(info.xdebug ? "check" : "cpu")}
          <span style="${info.xdebug ? "color:var(--green);font-weight:600" : ""}">Xdebug: ${info.xdebug ? "On" : "Off"}</span>
        </button>
      `;

      const extsList = (info.extensions || []).map((e) => `<span class="php-ext-chip">${esc(e)}</span>`).join("");

      return `
        <div class="card php-card">
          <div class="php-header">
            <div style="display:flex;align-items:center;gap:10px">
              <b>PHP ${esc(v)}</b>
              <small>${fpm[v] ? `${statusDot(fpm[v])} FPM ${esc(fpm[v])}` : "CLI only"}</small>
              ${v === defaultPhp() ? `<span class="chip php">default</span>` : ""}
            </div>
            <div style="margin-left:auto;display:flex;align-items:center;gap:8px">
              ${xdebugBtn}
              <button class="btn sm ghost" data-php-jit="${esc(v)}" title="${esc(t("xdebug_jit_hint", "Configure Xdebug to start only on the XDEBUG_TRIGGER=LARAVEL_DEV trigger, so PHP runs at full speed otherwise"))}">${icon("zap")}${t("xdebug_jit", "JIT mode")}</button>
              <button class="btn sm ${info.debug_pool ? "" : "ghost"}" data-php-debug-pool="${esc(v)}" data-pool-op="${info.debug_pool && info.debug_pool_running ? "disable" : "enable"}" title="${esc(t("xdebug_pool_hint", "Runs a separate PHP-FPM with Xdebug. Only requests with an Xdebug trigger use it."))}">${icon("activity")}<span style="${info.debug_pool ? `color:var(${info.debug_pool_running ? "--green" : "--amber"});font-weight:600` : ""}">${t("debug_pool", "Xdebug on demand")}${info.debug_pool ? `: ${info.debug_pool_running ? t("on", "On") : t("stopped", "Stopped")}` : ""}</span></button>
            </div>
          </div>

          <div class="php-ini-group">
            <div class="php-ini-field">
              <label>memory_limit</label>
              <input type="text" class="input sm" style="width:75px" id="ini-${esc(v)}-memory_limit" value="${esc(info.memory_limit || "")}">
            </div>
            <div class="php-ini-field">
              <label>upload_max_filesize</label>
              <input type="text" class="input sm" style="width:75px" id="ini-${esc(v)}-upload_max_filesize" value="${esc(info.upload_max_filesize || "")}">
            </div>
            <div class="php-ini-field">
              <label>max_execution_time</label>
              <input type="text" class="input sm" style="width:65px" id="ini-${esc(v)}-max_execution_time" value="${esc(info.max_execution_time || "")}">
            </div>
            <button class="btn sm" data-php-ini="${esc(v)}" title="Apply php.ini directives and reload PHP-FPM">
              ${icon("check")}Save ini
            </button>
          </div>

          <div class="php-ext-group">
            <div style="display:flex;align-items:center;gap:6px">
              <input type="text" class="input sm" id="php-ext-input-${esc(v)}" placeholder="Install extension (e.g. redis)..." style="width:200px">
              <button class="btn sm" data-php-ext="${esc(v)}">${icon("plus")}Install</button>
            </div>
            <details class="php-ext-details">
              <summary>${(info.extensions || []).length} extensions loaded (click to view)</summary>
              <div class="php-ext-chips">${extsList || '<span class="muted">No extensions detected</span>'}</div>
            </details>
          </div>
        </div>
      `;
    }).join("");
    $("#php-list").innerHTML = installHtml + cardsHtml;
  }
  loadCustomInstances();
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
  if (form.elements.language) form.elements.language.value = window.I18N?.getLang() || "en";
  form.elements.close_to_tray.checked = !!state.prefs.close_to_tray;
  form.elements.autostart.checked = !!state.prefs.autostart;
  if (form.elements.notify_failed_jobs) form.elements.notify_failed_jobs.checked = state.prefs.notify_failed_jobs !== false;
  if (form.elements.notify_log_errors) form.elements.notify_log_errors.checked = state.prefs.notify_log_errors !== false;
  if (form.elements.notify_mail) form.elements.notify_mail.checked = state.prefs.notify_mail !== false;
  if (form.elements.notify_task_fail) form.elements.notify_task_fail.checked = state.prefs.notify_task_fail !== false;
  $("#tray-row").hidden = !state.tray;
  window.Productivity?.renderVaultSection();
  loadVersionCheck(false);
  loadShimStatus();
  loadDnsStatus();
  loadParkStatus();
  loadMcpStatus();
  loadAiSettings();
  loadShortcuts();
}

async function loadShortcuts(op = "status") {
  const body = document.getElementById("shortcuts-card-body");
  if (!body) return;
  try {
    const res = await LD.call("shortcuts", { op });
    const ar = window.I18N?.getLang() === "ar";
    body.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:10px">
        <div>
          <b style="font-size:14px">${t("shortcuts_title", "System-wide shortcuts")}</b>
          <div class="muted sm" style="margin-top:2px">${res.supported ? t("shortcuts_desc", "Open Laravel Dev pages from any application. Keys that are already taken are left alone.") : t("shortcuts_manual", "This desktop is not set up automatically. Add these commands in its keyboard settings:")}</div>
        </div>
        ${res.supported ? `<button type="button" class="btn sm ${res.installed ? "ghost" : "primary"}" data-shortcuts="${res.installed ? "remove" : "install"}">${res.installed ? t("shortcuts_remove", "Remove") : t("shortcuts_install", "Add shortcuts")}</button>` : ""}
      </div>
      <div class="shortcut-grid">
        ${res.shortcuts.map((s) => `
          <div><kbd dir="ltr">${esc(s.keys)}</kbd><span>${esc(ar ? s.label_ar : s.label)}</span>
            ${s.installed ? `<span class="chip ok sm">${t("on", "On")}</span>` : s.conflict ? `<span class="chip warn sm" title="${esc(s.conflict)}">${t("shortcuts_taken", "Key in use")}</span>` : ""}
            ${res.supported ? "" : `<code dir="ltr">${esc(s.command)}</code>`}
          </div>`).join("")}
      </div>`;
  } catch (err) {
    body.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

async function loadShimStatus() {
  const shimBody = document.getElementById("cli-shim-card-body");
  if (!shimBody) return;
  try {
    const res = await LD.call("shim_status");
    const active = res.status === "enabled";
    shimBody.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
        <div>
          <b style="font-size:14px">${t("cli_shim_title", "PHP CLI Automatic Version Shim")}</b>
          <div class="muted sm" style="margin-top:2px">${t("cli_shim_desc", "Automatically routes the 'php' command in terminal to each site's .php-version")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:10px">
          <span class="chip ${active ? "ok" : "muted"}" style="margin:0">${active ? t("cli_shim_active", "Active") : t("cli_shim_inactive", "Inactive")}</span>
          <button type="button" class="btn sm ${active ? "ghost" : "primary"}" data-toggle-shim="${active ? "disable" : "enable"}">
            ${active ? t("cli_shim_disable", "Disable CLI Shim") : t("cli_shim_enable", "Enable CLI Shim")}
          </button>
        </div>
      </div>
    `;
  } catch (err) {
    shimBody.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

async function loadDnsStatus() {
  const container = document.getElementById("dns-card-body");
  if (!container) return;
  try {
    const res = await LD.call("dns_status");
    const active = !!res.enabled;
    container.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
        <div>
          <b style="font-size:14px">${t("dns_title", "Wildcard DNS (*.test)")}</b>
          <div class="muted sm" style="margin-top:2px">${t("dns_desc", "Resolve all *.test domains to 127.0.0.1 using dnsmasq and systemd-resolved")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:10px">
          <span class="chip ${active ? "ok" : "muted"}" style="margin:0">${active ? t("dns_active", "Active") : t("dns_inactive", "Inactive")}</span>
          <button type="button" class="btn sm ${active ? "ghost" : "primary"}" data-toggle-dns="${active ? "disable" : "enable"}">
            ${active ? t("dns_disable", "Disable Wildcard DNS") : t("dns_enable", "Enable Wildcard DNS")}
          </button>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

async function loadParkStatus() {
  const container = document.getElementById("park-card-body");
  if (!container) return;
  try {
    const res = await LD.call("park_status");
    const active = !!res.enabled;
    container.innerHTML = `
      <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px">
        <div>
          <b style="font-size:14px">${t("park_title", "Valet-style Parked Directories")}</b>
          <div class="muted sm" style="margin-top:2px">${t("park_desc", "Automatically serve all Laravel sites in ~/Sites as http://<folder>.test without manual setup")}</div>
        </div>
        <div style="display:flex;align-items:center;gap:10px">
          <span class="chip ${active ? "ok" : "muted"}" style="margin:0">${active ? t("park_active", "Active") : t("park_inactive", "Inactive")}</span>
          <button type="button" class="btn sm ${active ? "ghost" : "primary"}" data-toggle-park="${active ? "disable" : "enable"}">
            ${active ? t("park_disable", "Disable Parked Sites") : t("park_enable", "Enable Parked Sites")}
          </button>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

/* Demo data of the AI settings card (browser preview without the app). */
const demoAi = {
  state: { provider: "ollama", keys: { anthropic: "…7f3a" }, models: {}, ollama_url: "http://127.0.0.1:11434", custom_url: "" },
  meta: {
    ollama: ["Ollama", "llama3", "", "https://ollama.com/download", false], anthropic: ["Anthropic Claude", "claude-sonnet-5-5", "sk-ant-", "https://console.anthropic.com/settings/keys", true],
    openai: ["OpenAI", "gpt-4o-mini", "sk-", "https://platform.openai.com/api-keys", true], gemini: ["Google Gemini", "gemini-2.5-flash", "AIza", "https://aistudio.google.com/app/apikey", true],
    openrouter: ["OpenRouter", "openrouter/auto", "sk-or-", "https://openrouter.ai/keys", true], groq: ["Groq", "llama-3.3-70b-versatile", "gsk_", "https://console.groq.com/keys", true],
    deepseek: ["DeepSeek", "deepseek-chat", "", "https://platform.deepseek.com/api_keys", true], mistral: ["Mistral", "mistral-small-latest", "", "https://console.mistral.ai/api-keys", true],
    cloudflare_ai: ["Cloudflare Workers AI", "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "", "https://dash.cloudflare.com/profile/api-tokens", false],
    custom: ["OpenAI-compatible", "", "", "", "optional"],
  },
  pub() {
    const st = this.state, info = {};
    Object.entries(this.meta).forEach(([id, [label, def, prefix, url, key]]) => {
      info[id] = { id, label, local: id === "ollama", needs_key: key === true, key_optional: key === "optional", key_url: url, key_prefix: prefix,
        default_model: def, model: st.models[id] || "", has_key: !!st.keys[id], key_encrypted: false, key_hint: st.keys[id] || "" };
    });
    const pv = st.provider;
    return { provider: pv, model: st.models[pv] || "", default_model: this.meta[pv][1], ollama_url: st.ollama_url, custom_url: st.custom_url,
      has_key: !!st.keys[pv], key_encrypted: false, providers: Object.keys(this.meta), provider_info: info,
      default_models: Object.fromEntries(Object.entries(this.meta).map(([k, v]) => [k, v[1]])) };
  },
  save(p) {
    const st = this.state;
    if (p.provider) st.provider = p.provider;
    if (p.model !== undefined) st.models[st.provider] = p.model;
    if (p.ollama_url !== undefined) st.ollama_url = p.ollama_url;
    if (p.custom_url !== undefined) st.custom_url = p.custom_url;
    if (p.clear_key) delete st.keys[st.provider];
    else if (p.api_key) st.keys[st.provider] = "…" + p.api_key.slice(-4);
    return this.pub();
  },
  models(pv) {
    const st = this.state;
    const lists = {
      ollama: [{ id: "llama3:latest", label: "llama3:latest · 8.0B", group: "Installed" }, { id: "qwen3:8b", label: "qwen3:8b · 8.2B", group: "Installed" }],
      anthropic: [{ id: "claude-opus-5-5", label: "Claude Opus 5.5" }, { id: "claude-sonnet-5-5", label: "Claude Sonnet 5.5" }, { id: "claude-haiku-5-5", label: "Claude Haiku 5.5" }],
      openai: [{ id: "gpt-5", label: "gpt-5" }, { id: "gpt-4o-mini", label: "gpt-4o-mini" }, { id: "o4-mini", label: "o4-mini" }],
      gemini: [{ id: "gemini-2.5-pro", label: "Gemini 2.5 Pro" }, { id: "gemini-2.5-flash", label: "Gemini 2.5 Flash" }],
      openrouter: [{ id: "anthropic/claude-sonnet-5.5", label: "Claude Sonnet 5.5", group: "anthropic" }, { id: "meta-llama/llama-3.3-70b-instruct:free", label: "Llama 3.3 70B · free", group: "meta-llama" }],
    };
    if (pv !== "ollama" && pv !== "custom" && !st.keys[pv]) return { models: [{ id: this.meta[pv][1], label: this.meta[pv][1] }], error: "", live: false };
    if (pv === "custom" && !st.custom_url) return { models: [], error: "", live: false };
    return { models: lists[pv] || [{ id: this.meta[pv][1] || "local-model", label: this.meta[pv][1] || "local-model" }], error: "", live: true };
  },
};

/* Settings → AI Assistant. Pick a provider tile, paste its key (checked right away by loading the
   models it can use), pick a model from the list. Each provider keeps its own key and model, and
   every change is saved at once — there is no separate Save step. */
const AI_KEY_PATTERNS = [["sk-ant-", "anthropic"], ["sk-or-", "openrouter"], ["gsk_", "groq"], ["AIza", "gemini"], ["sk-", "openai"]];
const aiKeyProvider = (key) => (AI_KEY_PATTERNS.find(([prefix]) => key.startsWith(prefix)) || [])[1] || "";
/* A pasted key that is clearly another provider's (an Anthropic key on the OpenAI tile, …). */
const aiKeyBelongsElsewhere = (provider, key) => {
  const owner = aiKeyProvider(key);
  if (!owner || owner === provider) return "";
  if (["deepseek", "mistral", "custom"].includes(provider) && owner === "openai") return "";  // their keys look alike
  return owner;
};
const AI_BLURB = {
  ollama: ["ai_blurb_ollama", "Local · free · private"],
  anthropic: ["ai_blurb_anthropic", "Claude models"],
  openai: ["ai_blurb_openai", "GPT and o-series"],
  gemini: ["ai_blurb_gemini", "Free tier available"],
  openrouter: ["ai_blurb_openrouter", "Hundreds of models, one key"],
  groq: ["ai_blurb_groq", "Very fast open models"],
  deepseek: ["ai_blurb_deepseek", "Strong and low cost"],
  mistral: ["ai_blurb_mistral", "Mistral and Codestral"],
  cloudflare_ai: ["ai_blurb_cloudflare_ai", "Workers AI · connected Cloudflare account"],
  custom: ["ai_blurb_custom", "LM Studio, vLLM, LiteLLM…"],
};

async function loadAiSettings() {
  const card = document.getElementById("ai-settings-card");
  if (!card) return;
  let cfg;
  try {
    cfg = await LD.call("ai_settings");
  } catch (err) {
    card.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
    return;
  }
  const modelsCache = {};  // provider -> list result
  let models = { models: [], error: "", live: false, loading: true };

  const info = (pv) => (cfg.provider_info || {})[pv] || { id: pv, label: pv, needs_key: pv !== "ollama", default_model: (cfg.default_models || {})[pv] || "" };
  const isReady = (pv) => {
    const i = info(pv);
    if (pv === "ollama") return true;
    if (pv === "custom") return !!cfg.custom_url && !!i.model;
    return i.has_key;
  };
  const tileBadge = (pv) => {
    const i = info(pv);
    if (pv === "ollama") return `<span class="ai-tile-badge">${esc(t("ai_badge_local", "Local"))}</span>`;
    if (pv === "cloudflare_ai") return isReady(pv)
      ? `<span class="ai-tile-badge ok">${icon("check")}${esc(t("ai_badge_cf_linked", "CF Linked"))}</span>`
      : `<span class="ai-tile-badge muted">${esc(t("ai_badge_connect_cf", "Connect CF"))}</span>`;
    if (isReady(pv)) return `<span class="ai-tile-badge ok">${icon("check")}${esc(i.key_hint || t("ai_badge_ready", "Ready"))}</span>`;
    return `<span class="ai-tile-badge muted">${esc(pv === "custom" ? t("ai_badge_setup", "Set up") : t("ai_badge_no_key", "No key"))}</span>`;
  };

  const save = async (fields) => {
    cfg = await LD.call("ai_settings_save", { provider: cfg.provider, ...fields });
    return cfg;
  };

  const header = () => {
    const pv = cfg.provider, i = info(pv);
    const model = i.model || i.default_model;
    const ok = isReady(pv);
    return `
      <div class="ai-head">
        <div>
          <b style="font-size:14px">${icon("sparkles")} ${t("ai_assistant", "AI Assistant")}</b>
          <div class="muted sm" style="margin-top:2px">${t("ai_settings_desc2", "Used by \"AI Fix\" in Logs and Doctor and by Studio. Every provider keeps its own key; keys are encrypted when the Vault is enabled.")}</div>
        </div>
        <span class="chip ${ok ? "ok" : "warn"}" style="margin:0" title="${esc(model)}">
          ${ok ? icon("check") : icon("alert")}${esc(i.label)}${model ? ` · ${esc(model)}` : ""}${ok ? "" : ` — ${esc(pv === "custom" ? t("ai_needs_setup", "needs setup") : t("ai_needs_key", "needs a key"))}`}
        </span>
      </div>`;
  };

  const tiles = () => `
    <div class="ai-tiles" role="radiogroup" aria-label="${esc(t("ai_provider", "Provider"))}">
      ${(cfg.providers || []).map((pv) => `
        <button type="button" class="ai-tile ${pv === cfg.provider ? "active" : ""}" data-ai-provider="${esc(pv)}" role="radio" aria-checked="${pv === cfg.provider}">
          <span class="ai-tile-name">${esc(info(pv).label)}</span>
          <span class="ai-tile-blurb">${esc(t(...AI_BLURB[pv] || ["", ""]))}</span>
          ${tileBadge(pv)}
        </button>`).join("")}
    </div>`;

  const keyBlock = () => {
    const pv = cfg.provider, i = info(pv);
    if (pv === "ollama") return "";
    if (pv === "cloudflare_ai") {
      return `<div class="notice ${i.has_key ? "ok" : "warn"}" style="margin:6px 0">${icon("cloud")}<span>${esc(i.has_key
        ? t("ai_cf_ready_note", "Uses your connected Cloudflare account token (Workers AI OpenAI-compatible endpoint).")
        : t("ai_cf_need_connect", "Connect your Cloudflare account in the Cloudflare tab first (API token with Workers AI: Read)."))}</span></div>`;
    }
    const prefix = i.key_prefix ? ` (${i.key_prefix}…)` : "";
    const placeholder = i.has_key
      ? t("ai_key_replace", "Paste a new key to replace the saved one")
      : t("ai_key_paste", "Paste your {p} API key").replace("{p}", i.label) + prefix;
    return `
      <label class="field">
        <span>${t("ai_api_key", "API key")}${i.key_optional ? ` <span class="muted">(${esc(t("ai_optional", "optional"))})</span>` : ""}</span>
        <div class="ai-key-row">
          <input name="api_key" dir="ltr" type="password" placeholder="${esc(placeholder)}" autocomplete="off" spellcheck="false">
          <button type="button" class="btn sm ghost icon-only" id="btn-ai-eye" title="${esc(t("ai_show_key", "Show / hide"))}">${icon("eye")}</button>
          ${i.key_url ? `<button type="button" class="btn sm ghost" data-open-url="${esc(i.key_url)}">${icon("key")}${esc(t("ai_get_key", "Get a key"))}</button>` : ""}
        </div>
        ${i.has_key ? `<small>${icon("lock")} ${esc(i.key_encrypted ? t("ai_key_vault", "Key in Vault") : t("ai_key_saved", "Key saved"))} ${esc(i.key_hint || "")}
          · <a href="#" id="btn-ai-clear-key">${esc(t("ai_clear_key", "Remove key"))}</a></small>`
          : `<small>${esc(t("ai_key_auto", "The key is saved and checked as soon as you paste it."))}</small>`}
      </label>`;
  };

  const urlBlock = () => {
    if (cfg.provider === "ollama") {
      return `
        <label class="field">
          <span>${t("ai_ollama_url", "Ollama URL")}</span>
          <div class="ai-key-row">
            <input name="ollama_url" dir="ltr" value="${esc(cfg.ollama_url || "")}" autocomplete="off" spellcheck="false">
            <button type="button" class="btn sm ghost" data-open-url="https://ollama.com/download">${icon("download")}${esc(t("ai_get_ollama", "Get Ollama"))}</button>
          </div>
        </label>`;
    }
    if (cfg.provider === "custom") {
      return `
        <label class="field">
          <span>${t("ai_custom_url", "Server URL")}</span>
          <input name="custom_url" dir="ltr" value="${esc(cfg.custom_url || "")}" placeholder="http://127.0.0.1:1234/v1" autocomplete="off" spellcheck="false">
          <small>${esc(t("ai_custom_hint", "Any server with the OpenAI chat API: LM Studio (…:1234/v1), vLLM, LiteLLM, llama.cpp…"))}</small>
        </label>`;
    }
    return "";
  };

  const modelBlock = () => {
    const pv = cfg.provider, i = info(pv);
    const current = i.model || "";
    const list = models.models || [];
    const known = !current || list.some((m) => m.id === current) || current === i.default_model;
    const groups = {};
    list.forEach((m) => { (groups[m.group || ""] ||= []).push(m); });
    const opt = (m) => `<option value="${esc(m.id)}" ${m.id === current ? "selected" : ""}>${esc(m.label && m.label !== m.id ? `${m.label} — ${m.id}` : m.id)}</option>`;
    const options = Object.entries(groups).map(([g, ms]) => g ? `<optgroup label="${esc(g)}">${ms.map(opt).join("")}</optgroup>` : ms.map(opt).join("")).join("");
    let note;
    if (models.loading) note = `<span class="spinner-xs"></span> ${esc(t("ai_models_loading", "Loading models…"))}`;
    else if (models.error) note = `<span style="color:var(--red)">✗ ${esc(models.error)}</span>`;
    else if (models.live) note = `<span style="color:var(--green)">✓</span> ${esc(t("ai_models_count", "{n} models available").replace("{n}", list.length))}`;
    else if (pv === "ollama") note = esc(t("ai_models_none_ollama", "No models found — run: ollama pull llama3"));
    else if (pv === "custom") note = esc(t("ai_models_custom", "Enter the server URL to load its models, or type a model name."));
    else note = esc(t("ai_models_need_key", "Add the key to load every model your account can use."));
    const hasDefault = !!i.default_model;
    return `
      <label class="field">
        <span>${t("ai_model", "Model")}</span>
        <div class="ai-key-row">
          <select name="model_pick">
            ${hasDefault ? `<option value="" ${!current ? "selected" : ""}>${esc(t("ai_model_default", "Recommended"))} — ${esc(i.default_model)}</option>` : (!current ? `<option value="" selected disabled>${esc(t("ai_model_choose", "Choose a model"))}</option>` : "")}
            ${options}
            ${!known ? `<option value="${esc(current)}" selected>${esc(current)}</option>` : ""}
            <option value="__other">${esc(t("ai_model_other", "Other model (type its name)…"))}</option>
          </select>
          <button type="button" class="btn sm ghost icon-only" id="btn-ai-models-refresh" title="${esc(t("ai_models_refresh", "Reload the model list"))}">${icon("refresh")}</button>
        </div>
        <input name="model_other" placeholder="${esc(t("ai_model_other_ph", "Model name, then Enter"))}" autocomplete="off" spellcheck="false" hidden>
        <small id="ai-models-note">${note}</small>
      </label>`;
  };

  const render = () => {
    card.innerHTML = `
      <div id="ai-settings-form" class="ai-settings">
        ${header()}
        ${tiles()}
        <div class="ai-panel">
          ${urlBlock()}
          ${keyBlock()}
          ${modelBlock()}
          <div class="btn-row" style="gap:8px;align-items:center">
            <button type="button" class="btn sm primary" id="btn-ai-test">${icon("pulse")}${t("ai_test", "Test connection")}</button>
            <span class="muted sm" id="ai-settings-status"></span>
          </div>
        </div>
      </div>`;
    bind();
  };

  const loadModels = async (refresh = false) => {
    const pv = cfg.provider;
    if (!refresh && modelsCache[pv]) {
      models = modelsCache[pv];
      return;
    }
    models = { models: [], error: "", live: false, loading: true };
    render();
    let res;
    try {
      res = await LD.call("ai_models", { provider: pv, refresh });
    } catch (err) {
      res = { models: [], error: err.message, live: false };
    }
    if (cfg.provider !== pv) return;  // switched meanwhile
    models = { ...res, loading: false };
    if (res.live) modelsCache[pv] = models;
    render();
  };

  const fail = (err) => {
    const status = $("#ai-settings-status", card);
    if (status) status.innerHTML = `<span style="color:var(--red)">✗ ${esc(err.message || err)}</span>`;
  };

  const saveKey = async (key) => {
    key = key.trim();
    if (!key) return;
    const owner = aiKeyBelongsElsewhere(cfg.provider, key);
    try {
      if (owner) {
        await save({ provider: owner, api_key: key });
        toast("info", t("ai_key_switched", "This is a {p} key — switched to {p}").replaceAll("{p}", info(owner).label));
      } else {
        await save({ api_key: key });
      }
      delete modelsCache[cfg.provider];
      await loadModels(true);
      if (models.live) toast("success", t("ai_key_ok", "Key works — {p} is connected").replace("{p}", info(cfg.provider).label));
    } catch (err) {
      render();
      fail(err);
    }
  };

  function bind() {
    const form = $("#ai-settings-form", card);
    const field = (name) => form.querySelector(`[name="${name}"]`);
    // Enter in these inputs must not submit the surrounding settings form.
    form.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || e.target.tagName !== "INPUT") return;
      e.preventDefault();
      e.target.dispatchEvent(new Event("change"));
    });
    $$("[data-ai-provider]", form).forEach((tile) => tile.addEventListener("click", async () => {
      const pv = tile.dataset.aiProvider;
      if (pv === cfg.provider) return;
      try {
        await save({ provider: pv });
        models = modelsCache[pv] || { models: [], error: "", live: false, loading: true };
        render();
        await loadModels();
        render();
        (field("api_key") && !info(pv).has_key && pv !== "custom" ? field("api_key") : null)?.focus();
      } catch (err) { fail(err); }
    }));
    const keyInput = field("api_key");
    if (keyInput) {
      keyInput.addEventListener("paste", () => setTimeout(() => saveKey(keyInput.value), 0));
      keyInput.addEventListener("change", () => saveKey(keyInput.value));
      $("#btn-ai-eye", form)?.addEventListener("click", () => {
        keyInput.type = keyInput.type === "password" ? "text" : "password";
        keyInput.focus();
      });
    }
    $("#btn-ai-clear-key", form)?.addEventListener("click", async (e) => {
      e.preventDefault();
      try {
        await save({ clear_key: true });
        delete modelsCache[cfg.provider];
        await loadModels(true);
      } catch (err) { fail(err); }
    });
    field("ollama_url")?.addEventListener("change", async (e) => {
      try {
        await save({ ollama_url: e.target.value.trim() });
        delete modelsCache.ollama;
        await loadModels(true);
      } catch (err) { fail(err); }
    });
    field("custom_url")?.addEventListener("change", async (e) => {
      try {
        await save({ custom_url: e.target.value.trim() });
        delete modelsCache.custom;
        await loadModels(true);
      } catch (err) { fail(err); }
    });
    const pick = field("model_pick"), other = field("model_other");
    pick.addEventListener("change", async () => {
      if (pick.value === "__other") {
        other.hidden = false;
        other.value = info(cfg.provider).model || "";
        other.focus();
        return;
      }
      try {
        await save({ model: pick.value });
        render();
        $("#ai-settings-status", card).innerHTML = `<span style="color:var(--green)">✓ ${esc(t("ai_saved", "AI settings saved"))}</span>`;
      } catch (err) { fail(err); }
    });
    other.addEventListener("change", async () => {
      const name = other.value.trim();
      if (!name) return;
      try {
        await save({ model: name });
        render();
      } catch (err) { fail(err); }
    });
    $("#btn-ai-models-refresh", form).addEventListener("click", () => loadModels(true));
    $("#btn-ai-test", form).addEventListener("click", async () => {
      const status = $("#ai-settings-status", card);
      const pending = keyInput?.value.trim();
      if (pending) await saveKey(pending);
      const st = $("#ai-settings-status", card) || status;
      st.innerHTML = `<span class="spinner-xs"></span> ${esc(t("ai_testing", "Testing…"))}`;
      try {
        const res = await LD.call("ai_test", { provider: cfg.provider });
        st.innerHTML = res.ok
          ? `<span style="color:var(--green)">✓ ${esc(res.provider)}${res.model ? ` · ${esc(res.model)}` : ""} ${esc(t("ai_test_ok", "answered"))} “${esc(res.reply || "ok")}”${res.ms ? ` (${(res.ms / 1000).toFixed(1)}s)` : ""}</span>`
          : `<span style="color:var(--red)">✗ ${esc(res.error || "failed")}</span>`;
      } catch (err) {
        st.innerHTML = `<span style="color:var(--red)">✗ ${esc(err.message)}</span>`;
      }
    });
  }

  render();
  loadModels();
}

async function loadMcpStatus() {
  const card = document.getElementById("mcp-settings-card");
  if (!card) return;
  try {
    const res = await LD.call("mcp_status");
    const tools = res.tools || [];
    const command = res.command || "laravel-dev mcp";
    const cliPath = res.cli || "laravel-dev";
    const configSnippet = JSON.stringify({
      mcpServers: {
        "laravel-dev": {
          command: cliPath,
          args: ["mcp"]
        }
      }
    }, null, 2);

    card.innerHTML = `
      <div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:12px">
        <div>
          <div style="display:flex;align-items:center;gap:8px">
            <b style="font-size:14px">${t("mcp_server", "MCP Server")}</b>
            <span class="chip ok sm" style="margin:0">JSON-RPC 2.0 (stdio)</span>
          </div>
          <div class="muted sm" style="margin-top:2px">${t("mcp_desc", "Connect Cursor, Claude Desktop, and AI agents directly via Model Context Protocol.")}</div>
        </div>
        <button type="button" class="btn sm primary" id="btn-settings-open-mcp-hub">${icon("link")}<span>${esc(t("mcp_open_hub", "Open MCP Hub →"))}</span></button>
      </div>

      <div style="margin-bottom:12px">
        <label style="font-size:12px;font-weight:600;display:block;margin-bottom:4px">CLI Command:</label>
        <div style="display:flex;align-items:center;gap:8px;background:var(--bg);border:1px solid var(--border);padding:6px 10px;border-radius:6px">
          <code style="font-size:12px;flex:1">${esc(command)}</code>
          <button type="button" class="btn xs ghost" data-copy="${esc(command)}">${icon("copy")} Copy</button>
        </div>
      </div>

      <div style="margin-bottom:12px">
        <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:4px">
          <label style="font-size:12px;font-weight:600">Claude Desktop / Cursor Config:</label>
          <button type="button" class="btn xs ghost" data-copy="${esc(configSnippet)}">${icon("copy")} Copy Config</button>
        </div>
        <pre style="background:var(--bg);border:1px solid var(--border);border-radius:6px;padding:8px 10px;font-size:11px;color:var(--text);overflow-x:auto;margin:0">${esc(configSnippet)}</pre>
      </div>

      <div style="margin-bottom:12px">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px">
          <label style="font-size:12px;font-weight:600">${t("mcp_clients", "AI clients")}</label>
          <button type="button" class="btn xs" id="btn-mcp-test">${icon("pulse")}${t("mcp_test", "Test server")}</button>
        </div>
        <div id="mcp-test-result"></div>
        <ul class="check-list">
          ${(res.clients || []).map((c) => {
            const srv = c.servers || [];
            const userScope = srv.some((x) => x.scope === "user");
            const badCmd = srv.some((x) => !x.command_ok);
            const state = !c.configured ? "todo" : badCmd ? "bad" : "ok";
            const scopes = srv.map((x) => x.scope === "user"
              ? t("mcp_scope_user", "all projects")
              : `${t("mcp_scope_project", "only in")} ${esc(x.scope.replace(/^project:/, "").split("/").pop())}`).join(", ");
            return `
              <li class="check-row ${state}">
                <span class="check-icon">${state === "ok" ? icon("check") : state === "bad" ? icon("x") : icon("plus")}</span>
                <span style="flex:1;min-width:0"><b>${esc(c.client)}</b>
                  <small>${c.configured
                    ? `${badCmd ? t("mcp_cmd_missing", "Command not found — reinstall or fix the path") + " · " : ""}${scopes}`
                    : c.exists ? t("mcp_not_configured", "Installed, laravel-dev not configured") : t("mcp_client_absent", "Not detected")}</small>
                  ${c.client === "Claude Code" && !userScope ? `<small>${t("mcp_add_user_hint", "Make it available in every project:")} <code class="mono">${esc(`claude mcp add --scope user laravel-dev -- ${cliPath} mcp`)}</code></small>` : ""}
                </span>
                ${c.client === "Claude Code" && !userScope
                  ? `<button type="button" class="btn xs ghost" data-copy="${esc(`claude mcp add --scope user laravel-dev -- ${cliPath} mcp`)}">${icon("copy")}</button>`
                  : !c.configured && c.exists
                    ? `<button type="button" class="btn xs ghost" data-copy="${esc(configSnippet)}" title="${esc(c.path)}">${icon("copy")}</button>` : ""}
              </li>`;
          }).join("")}
        </ul>
      </div>

      <div>
        <label style="font-size:12px;font-weight:600;display:block;margin-bottom:6px">Exposed Tools (${tools.length}):</label>
        <div style="display:flex;flex-wrap:wrap;gap:6px">
          ${tools.map(tool => `
            <span class="chip sm" style="font-family:var(--mono);font-size:11px" title="${esc(tool.description)}">${esc(tool.name)}</span>
          `).join("")}
        </div>
      </div>
    `;
    card.querySelector("#btn-mcp-test")?.addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      const out = card.querySelector("#mcp-test-result");
      btn.disabled = true;
      out.innerHTML = `<p class="muted sm" style="margin:0 0 8px">${t("mcp_testing", "Starting the server like an AI client would…")}</p>`;
      try {
        const r = await LD.call("mcp_test");
        out.innerHTML = r.ok
          ? `<div class="status-panel ok" style="margin-bottom:8px"><div class="status-title"><span class="dot on"></span>${t("mcp_test_ok", "Server works")} · ${esc(r.tools)} tools · ${esc(r.projects)} ${t("mcp_projects", "projects")} · ${esc(r.elapsed_ms)} ms · MCP ${esc(r.protocol)}</div></div>`
          : `<div class="status-panel bad" style="margin-bottom:8px"><div class="status-panel-main"><div class="status-title"><span class="dot fail"></span>${esc(r.error || "failed")}</div>${r.stderr ? `<pre class="log-pre" style="max-height:160px">${esc(r.stderr)}</pre>` : ""}</div></div>`;
      } catch (err) {
        out.innerHTML = `<p class="muted sm">${esc(err.message)}</p>`;
      }
      btn.disabled = false;
    });
    card.querySelector("#btn-settings-open-mcp-hub")?.addEventListener("click", () => setView("mcp"));
  } catch (err) {
    card.innerHTML = `<p class="muted sm" style="margin:0">${esc(err.message)}</p>`;
  }
}

async function loadCustomInstances() {
  const container = document.getElementById("custom-instances-card");
  if (!container) return;
  try {
    const res = await LD.call("instances_list");
    const instances = res.instances || [];
    container.innerHTML = `
      <div class="card" style="padding:14px 16px">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:12px">
          <div>
            <div style="display:flex;align-items:center;gap:8px">
              <b style="font-size:14px">${t("service_instances", "Custom Service Instances")}</b>
              <span class="chip sm" style="margin:0">${instances.filter(i => i.active).length}/${instances.length} ${t("running", "Running")}</span>
            </div>
            <div class="muted sm" style="margin-top:2px">Run isolated instances of Redis, MySQL, or PostgreSQL on dedicated ports.</div>
          </div>
          <button type="button" class="btn sm primary" id="btn-add-instance">
            ${icon("plus")} ${t("add_instance", "Add Instance")}
          </button>
        </div>

        ${instances.length ? `
          <div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(280px, 1fr));gap:10px">
            ${instances.map(inst => `
              <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 12px;border:1px solid var(--border);border-radius:8px;background:var(--bg)">
                <div style="display:flex;align-items:center;gap:10px;min-width:0">
                  <div style="width:32px;height:32px;border-radius:6px;background:var(--surface-2);display:grid;place-items:center">
                    ${icon(inst.type === "redis" ? "zap" : "database")}
                  </div>
                  <div>
                    <div style="font-weight:600;font-size:13px">${esc(inst.type)}${inst.version ? ` ${esc(inst.version)}` : ""}: ${esc(inst.name)}${inst.engine ? ` <span class="chip sm" title="${esc(inst.image || "")}">${esc(inst.engine)}</span>` : ""}</div>
                    <div class="muted sm" style="font-family:var(--mono);font-size:11px">Port: ${esc(inst.port)} · <span class="dot ${inst.active ? 'on' : 'off'}"></span>${inst.active ? 'Running' : 'Stopped'}</div>
                  </div>
                </div>
                <div class="btn-row" style="gap:4px;flex-shrink:0">
                  <button type="button" class="btn xs ghost" data-copy="${esc(instanceConnString(inst))}" title="${esc(t("copy_connection", "Copy connection string"))}">${icon("copy")}</button>
                  <button type="button" class="btn xs ghost" data-clone-instance-type="${esc(inst.type)}" data-clone-instance-name="${esc(inst.name)}" title="${esc(t("clone_instance", "Clone Instance"))}">${icon("layers")}</button>
                  <button type="button" class="btn xs ghost" data-instance-toggle="${inst.active ? "stop" : "start"}" data-instance-type="${esc(inst.type)}" data-instance-name="${esc(inst.name)}" title="${esc(inst.active ? t("stop", "Stop") : t("start", "Start"))}">${icon(inst.active ? "stop" : "play")}</button>
                  <button type="button" class="btn xs ghost danger" data-delete-instance-type="${esc(inst.type)}" data-delete-instance-name="${esc(inst.name)}" title="Delete Instance">
                    ${icon("trash")}
                  </button>
                </div>
              </div>
            `).join("")}
          </div>
        ` : `
          <div class="muted sm" style="padding:8px 0">No custom service instances created. Click "Add Instance" to start an isolated service on a custom port.</div>
        `}
      </div>
    `;

    document.getElementById("btn-add-instance")?.addEventListener("click", () => {
      openAddInstanceModal();
    });

    $$("[data-instance-toggle]", container).forEach(btn => {
      btn.addEventListener("click", async () => {
        const act = btn.dataset.instanceToggle;
        await runAction(`service-instance-${act}`, { type: btn.dataset.instanceType, instance_name: btn.dataset.instanceName });
        setTimeout(() => loadCustomInstances(), 1200);
      });
    });

    $$("[data-clone-instance-type]", container).forEach(btn => {
      btn.addEventListener("click", async () => {
        const type = btn.dataset.cloneInstanceType;
        const srcName = btn.dataset.cloneInstanceName;
        const tgtName = await promptModal(`Clone ${type}:${srcName}`, "New instance name:", `${srcName}-copy`);
        if (tgtName && tgtName !== srcName) {
          await runAction("service-instance-clone", { type, source_name: srcName, target_name: tgtName });
          setTimeout(() => loadCustomInstances(), 1500);
        }
      });
    });

    $$("[data-delete-instance-type]", container).forEach(btn => {
      btn.addEventListener("click", async () => {
        const type = btn.dataset.deleteInstanceType;
        const name = btn.dataset.deleteInstanceName;
        const ok = await confirmModal({
          title: "Delete Service Instance",
          message: `Are you sure you want to stop and remove instance <b>${esc(type)}:${esc(name)}</b>? Its data directory will be removed.`,
          confirm: "Delete",
          danger: true
        });
        if (ok) {
          await runAction("service-instance-delete", { type, instance_name: name });
          setTimeout(() => loadCustomInstances(), 1200);
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="card" style="padding:14px 16px"><p class="muted sm" style="margin:0">${esc(err.message)}</p></div>`;
  }
}

function instanceConnString(inst) {
  const host = inst.host || "127.0.0.1";
  if (inst.type === "mysql") return `mysql://${inst.username || "root"}@${host}:${inst.port}`;
  if (inst.type === "postgresql") return `postgresql://${inst.username || "postgres"}@${host}:${inst.port}/postgres`;
  return `redis://${host}:${inst.port}`;
}

function openAddInstanceModal() {
  openModal(`
    <form class="modal sm" id="add-instance-form">
      <div class="modal-header">
        <h2>${t("add_instance", "Add Service Instance")}</h2>
        <button type="button" class="btn ghost icon-btn close" data-dismiss>${icon("x")}</button>
      </div>
      <div class="modal-body" style="display:flex;flex-direction:column;gap:12px">
        <label class="field">
          <span>${t("instance_type", "Service Type")}</span>
          <select name="type" id="instance-type-select">
            <option value="redis">Redis</option>
            <option value="mysql">MySQL / MariaDB</option>
            <option value="postgresql">PostgreSQL</option>
          </select>
        </label>
        <label class="field">
          <span>${t("instance_name", "Instance Name")}</span>
          <input name="name" placeholder="e.g. cache-2 or staging-db" required pattern="[a-z0-9][a-z0-9_\-]{0,31}" title="lowercase letters, digits, - and _" autocomplete="off">
        </label>
        <label class="field">
          <span>${t("instance_port", "Port")}</span>
          <input name="port" type="number" value="6380" required min="1024" max="65535">
        </label>
        <label class="field">
          <span>${t("instance_version", "Version (optional)")}</span>
          <input name="version" list="instance-versions" pattern="[0-9]+(\\.[0-9]+)*" placeholder="${esc(t("instance_version_ph", "The installed one"))}" autocomplete="off" dir="ltr">
          <datalist id="instance-versions"></datalist>
          <small class="muted">${t("instance_version_hint", "A version that is not installed runs in a container (needs Docker or Podman).")}</small>
        </label>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn" data-dismiss>Cancel</button>
        <button type="submit" class="btn primary">Create Instance</button>
      </div>
    </form>
  `, (root) => {
    const form = $("#add-instance-form", root);
    const typeSelect = $("#instance-type-select", form);
    const portInput = form.elements.port;
    const VERSIONS = {
      redis: ["8", "7", "6.2"],
      mysql: ["9", "8.4", "8.0", "5.7", "11.8", "11.4", "10.11", "10.6"],
      postgresql: ["18", "17", "16", "15", "14"],
    };
    const listVersions = () => {
      $("#instance-versions", form).innerHTML = VERSIONS[typeSelect.value]
        .map((v) => `<option value="${v}">${typeSelect.value === "mysql" ? (parseInt(v, 10) >= 10 ? "MariaDB" : "MySQL") : ""}</option>`).join("");
    };
    listVersions();
    typeSelect.addEventListener("change", () => {
      listVersions();
      if (typeSelect.value === "redis") portInput.value = "6380";
      else if (typeSelect.value === "mysql") portInput.value = "3307";
      else if (typeSelect.value === "postgresql") portInput.value = "5433";
    });
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const type = typeSelect.value;
      const name = form.elements.name.value.trim();
      const port = form.elements.port.value.trim();
      closeModal();
      await runAction("service-instance-create", { type, instance_name: name, port, version: form.elements.version.value.trim() });
      setTimeout(() => loadCustomInstances(), 1200);
    });
  });
}

async function loadVersionCheck(force = false) {
  const container = document.getElementById("updates-card-body");
  if (!container) return;
  if (force) container.innerHTML = `<p class="muted sm" style="margin:0"><span class="dot on"></span> Checking GitHub for updates…</p>`;

  try {
    const res = await LD.call("version_check", { force });
    if (res.has_update) {
      container.innerHTML = `
        <div style="background:rgba(99, 102, 241, 0.08);border:1px solid rgba(99, 102, 241, 0.25);border-radius:8px;padding:12px;margin-top:4px">
          <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px">
            <div>
              <b style="color:var(--text)">Update Available: v${esc(res.latest_version)}</b>
              <div class="muted sm" style="margin-top:2px">Current version: v${esc(res.current_version)}</div>
            </div>
            <div class="btn-row">
              ${res.release_url ? `<button type="button" class="btn sm ghost" data-open-url="${esc(res.release_url)}">${icon("browser")}Release Notes</button>` : ""}
              <button type="button" class="btn sm primary" id="btn-apply-update">${icon("download")}Update Now</button>
            </div>
          </div>
          ${res.release_notes ? `<pre style="margin-top:8px;padding:8px;background:var(--surface);border-radius:6px;font-size:11.5px;max-height:120px;overflow-y:auto;white-space:pre-wrap;color:var(--muted)">${esc(res.release_notes)}</pre>` : ""}
        </div>
      `;
      document.getElementById("btn-apply-update")?.addEventListener("click", () => {
        runAction("app-update");
      });
    } else {
      container.innerHTML = `
        <div style="display:flex;align-items:center;gap:8px;color:var(--green)">
          <span class="dot on"></span>
          <span>You are on the latest version (<b>v${esc(res.current_version)}</b>).</span>
        </div>
      `;
    }
  } catch (err) {
    container.innerHTML = `<p style="color:var(--red);margin:0">Failed to check for updates: ${esc(err.message)}</p>`;
  }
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
    notify_failed_jobs: f.notify_failed_jobs?.checked ?? true,
    notify_log_errors: f.notify_log_errors?.checked ?? true,
    notify_mail: f.notify_mail?.checked ?? true,
    notify_task_fail: f.notify_task_fail?.checked ?? true,
  };
  const saved = await api("save", { settings, prefs });
  const lang = f.language ? f.language.value : "en";
  if (window.I18N && window.I18N.getLang() !== lang) {
    window.I18N.setLang(lang);
  }
  state.settings = saved.settings;
  state.prefs = saved.prefs;
  applyTheme();
  renderSettings();
  refreshSites();
  toast("success", "Settings saved");
}

/* ── modals ─────────────────────────────────────────────────────────────── */
function openModal(optionsOrHtml, onMount) {
  let html = optionsOrHtml;
  if (typeof optionsOrHtml === "object" && optionsOrHtml !== null && !(optionsOrHtml instanceof Node)) {
    const { title = "", content = "", actions = [] } = optionsOrHtml;
    const actionsHtml = actions.map((act, i) =>
      `<button type="button" class="btn ${act.primary ? "primary" : ""}" data-action-idx="${i}" ${act.dismiss ? "data-dismiss" : ""}>${esc(act.label || "OK")}</button>`
    ).join("");
    html = `
      <div class="modal card" style="max-width:700px">
        <div class="modal-header" style="display:flex;align-items:center;justify-content:space-between">
          <h2>${esc(title)}</h2>
          <button type="button" class="btn ghost icon-btn close" data-dismiss aria-label="Close">${icon("x")}</button>
        </div>
        <div class="modal-body" style="padding:16px">${content}</div>
        <div class="modal-footer" style="display:flex;justify-content:flex-end;gap:8px;padding:12px 16px;border-top:1px solid var(--border)">
          ${actionsHtml || '<button type="button" class="btn" data-dismiss>Close</button>'}
        </div>
      </div>
    `;
    const origMount = onMount;
    onMount = (root) => {
      actions.forEach((act, i) => {
        const btn = root.querySelector(`[data-action-idx="${i}"]`);
        if (btn) {
          btn.addEventListener("click", (e) => {
            if (act.run) act.run(e);
            closeModal();
          });
        }
      });
      origMount?.(root);
    };
  }

  const root = $("#modal-root");
  root.innerHTML = html;
  root.hidden = false;
  root.querySelectorAll("[data-dismiss], .modal-close, .dialog-close, [data-close-modal], button.close").forEach(b => {
    b.onclick = (ev) => { ev.preventDefault(); ev.stopPropagation(); closeModal(); };
  });
  onMount?.(root);
  setTimeout(() => $("input:not([type=hidden]), select", root)?.focus(), 30);
}

function closeModal() {
  const root = $("#modal-root");
  if (root) {
    root.hidden = true;
    root.innerHTML = "";
  }
}

$("#modal-root").addEventListener("click", (e) => {
  if (e.target === $("#modal-root")) closeModal();
});

function confirmModal({ title, message, confirm = "Confirm", danger = false, requireText = "" }) {
  return new Promise((resolve) => {
    let resolved = false;
    const finish = (val) => {
      if (!resolved) {
        resolved = true;
        closeModal();
        resolve(val);
      }
    };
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
      form.addEventListener("submit", (e) => { e.preventDefault(); finish(true); });
      $("[data-dismiss]", form).addEventListener("click", () => finish(false));
    });

    const observer = new MutationObserver(() => {
      if ($("#modal-root").hidden && !resolved) {
        resolved = true;
        observer.disconnect();
        resolve(false);
      }
    });
    observer.observe($("#modal-root"), { attributes: true, attributeFilter: ["hidden"] });
  });
}

function promptModal(title, label, value) {
  return new Promise((resolve) => {
    let resolved = false;
    const finish = (val) => {
      if (!resolved) {
        resolved = true;
        closeModal();
        resolve(val);
      }
    };
    openModal(`
      <form class="modal sm" id="prompt-form">
        <div class="modal-header"><h2>${esc(title)}</h2></div>
        <div class="modal-body"><label class="field"><span>${esc(label)}</span><input name="value" value="${esc(value)}" spellcheck="false" autocomplete="off"></label></div>
        <div class="modal-footer"><button type="button" class="btn" data-dismiss>Cancel</button><button type="submit" class="btn primary">OK</button></div>
      </form>`, (root) => {
      const form = $("#prompt-form", root);
      $("[data-dismiss]", form).addEventListener("click", () => finish(""));
      form.addEventListener("submit", (e) => { e.preventDefault(); const v = form.elements.value.value.trim(); finish(v); });
    });

    const observer = new MutationObserver(() => {
      if ($("#modal-root").hidden && !resolved) {
        resolved = true;
        observer.disconnect();
        resolve("");
      }
    });
    observer.observe($("#modal-root"), { attributes: true, attributeFilter: ["hidden"] });
  });
}

/* Ask for several values at once. Resolves to {name: value}, or null when dismissed. */
function formModal({ title, message = "", confirm = "OK", danger = false, fields = [] }) {
  return new Promise((resolve) => {
    let done = false;
    const finish = (val) => {
      if (done) return;
      done = true;
      observer.disconnect();
      closeModal();
      resolve(val);
    };
    // Closed any other way (Esc, backdrop, ✕).
    const observer = new MutationObserver(() => { if ($("#modal-root").hidden) finish(null); });
    openModal(`
      <form class="modal sm" id="form-modal">
        <div class="modal-header"><h2>${esc(title)}</h2></div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:12px">
          ${message ? `<p style="margin:0">${esc(message)}</p>` : ""}
          ${fields.map((f) => `<label class="field"><span>${esc(f.label)}</span><input name="${esc(f.name)}" type="${esc(f.type || "text")}" value="${esc(f.value || "")}" ${f.required ? "required" : ""} ${f.minlength ? `minlength="${f.minlength}"` : ""} autocomplete="off" spellcheck="false"></label>`).join("")}
        </div>
        <div class="modal-footer">
          <button type="button" class="btn" data-dismiss>${t("cancel", "Cancel")}</button>
          <button type="submit" class="btn ${danger ? "danger solid" : "primary"}">${esc(confirm)}</button>
        </div>
      </form>`, (root) => {
      const form = $("#form-modal", root);
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        finish(Object.fromEntries(fields.map((f) => [f.name, form.elements[f.name].value])));
      });
    });
    observer.observe($("#modal-root"), { attributes: true, attributeFilter: ["hidden"] });
  });
}

function workspaceCreateModal({ siteName }) {
  return new Promise((resolve) => {
    let resolved = false;
    const finish = (val) => {
      if (!resolved) {
        resolved = true;
        closeModal();
        resolve(val);
      }
    };
    openModal(`
      <form class="modal" id="ws-create-form" style="max-width:440px">
        <div class="modal-header"><h2>${icon("branch")}${t("workspace_create", "New Branch Workspace")}</h2></div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:12px">
          <label class="field">
            <span>Branch Name</span>
            <input name="branch" required placeholder="e.g. feature/checkout" autocomplete="off" spellcheck="false">
          </label>
          <label class="field">
            <span>${t("workspace_db_mode", "Database Mode")}</span>
            <select name="database" class="select sm">
              <option value="shared">${t("workspace_db_shared", "Shared (use parent database)")}</option>
              <option value="clone">${t("workspace_db_clone", "Clone (isolated copy of database)")}</option>
              <option value="empty">${t("workspace_db_empty", "Empty (isolated blank database)")}</option>
            </select>
          </label>
          <label class="check-item" style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
            <input type="checkbox" name="run_migrate" checked>
            <span>Run database migrations after creation</span>
          </label>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn" data-dismiss>${t("cancel", "Cancel")}</button>
          <button type="submit" class="btn primary">${t("create", "Create")}</button>
        </div>
      </form>`, (root) => {
      const form = $("#ws-create-form", root);
      form.elements.branch.focus();
      form.addEventListener("submit", (e) => {
        e.preventDefault();
        const branch = form.elements.branch.value.trim();
        const database = form.elements.database.value;
        const no_migrate = !form.elements.run_migrate.checked;
        if (!branch) return;
        finish({ branch, database, no_migrate });
      });
      $("[data-dismiss]", form).addEventListener("click", () => finish(null));
    });

    const observer = new MutationObserver(() => {
      if ($("#modal-root").hidden && !resolved) {
        resolved = true;
        observer.disconnect();
        resolve(null);
      }
    });
    observer.observe($("#modal-root"), { attributes: true, attributeFilter: ["hidden"] });
  });
}

async function openAiFixModal(siteName, issue = {}) {
  const issueObj = typeof issue === "string" ? { message: issue } : (issue || {});
  const msg = issueObj.message || issueObj.description || "";
  const file = issueObj.file || "";
  const line = issueObj.line || 1;
  const trace = issueObj.trace || "";
  const prompt = issueObj.prompt || "";

  let currentFixData = null;

  openModal(`
    <div class="modal card" style="max-width:820px;width:95vw">
      <div class="modal-header" style="display:flex;align-items:center;justify-content:space-between">
        <div style="display:flex;align-items:center;gap:8px">
          ${icon("sparkles")}
          <h2 style="margin:0">${t("ai_assistant", "AI Assistant")} · ${esc(siteName)}</h2>
        </div>
        <button type="button" class="btn ghost icon-btn close" data-dismiss aria-label="Close">${icon("x")}</button>
      </div>
      <div class="modal-body" id="ai-fix-modal-body" style="padding:16px;max-height:75vh;overflow-y:auto">
        <div class="loading-pane" style="text-align:center;padding:36px;color:var(--muted)">
          <div style="margin-bottom:10px">${icon("pulse")}</div>
          <div>${t("ai_analyzing", "Analyzing issue and preparing fix…")}</div>
          <div class="muted sm" style="margin-top:6px;font-family:var(--mono);font-size:11px">${esc(msg.slice(0, 100))}</div>
        </div>
      </div>
      <div class="modal-footer" id="ai-fix-modal-footer" style="display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 16px;border-top:1px solid var(--border)">
        <div id="ai-fix-status" style="font-size:12px;color:var(--muted)"></div>
        <div style="display:flex;gap:8px">
          <button type="button" class="btn" data-dismiss>Close</button>
          <button type="button" class="btn danger" id="btn-ai-revert" style="display:none">${t("revert_changes", "Revert Changes")}</button>
          <button type="button" class="btn primary" id="btn-ai-apply" style="display:none">${t("apply_changes", "Apply Changes")}</button>
        </div>
      </div>
    </div>
  `, async (root) => {
    async function runPropose(customQuery = "") {
      const body = $("#ai-fix-modal-body", root);
      const footerStatus = $("#ai-fix-status", root);
      const applyBtn = $("#btn-ai-apply", root);
      const revertBtn = $("#btn-ai-revert", root);

      if (!body) return;

      body.innerHTML = `
        <div class="loading-pane" style="text-align:center;padding:36px;color:var(--muted)">
          <div style="margin-bottom:10px">${icon("pulse")}</div>
          <div>${t("ai_analyzing", "Analyzing issue and preparing fix…")}</div>
        </div>
      `;
      if (applyBtn) applyBtn.style.display = "none";
      if (revertBtn) revertBtn.style.display = "none";

      try {
        const res = await LD.call("ai_propose_fix", {
          name: siteName,
          message: msg,
          file: file,
          line: line,
          trace: trace,
          prompt: customQuery || prompt,
        });

        currentFixData = res;

        if (footerStatus) {
          footerStatus.innerHTML = res.ai_connected
            ? `<span class="chip ok sm">Provider: ${esc(res.provider || "AI")}</span>`
            : `<span class="chip warn sm" title="${esc(res.ai_error || "")}">${t("ai_offline", "AI unavailable")} · ${esc(res.provider || "")}</span>`;
        }

        const diffHtml = DiffViewer.renderDiff(res.diff);

        body.innerHTML = `
          <div style="display:flex;flex-direction:column;gap:12px">
            <div style="background:var(--bg);border:1px solid var(--border);border-radius:8px;padding:12px">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                <b style="font-size:13px">Problem Analysis & Explanation:</b>
                ${res.file_path ? `<span class="chip sm" style="font-family:var(--mono)">${esc(res.rel_file || res.file_path)}${res.line ? `:${res.line}` : ''}</span>` : ''}
              </div>
              <div style="font-size:12.5px;line-height:1.5;color:var(--text);white-space:pre-wrap">${esc(res.explanation || "No explanation provided.")}</div>
            </div>

            <div>
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                <b style="font-size:13px">${t("diff_viewer", "Diff Viewer")}:</b>
              </div>
              ${diffHtml}
            </div>

            <div style="display:flex;gap:8px;margin-top:4px">
              <input type="text" id="ai-refine-prompt" class="field" style="flex:1;padding:6px 10px;font-size:12px" placeholder="Ask AI to refine, adjust, or explain further…">
              <button type="button" class="btn sm" id="btn-ai-refine">${icon("sparkles")} Refine</button>
            </div>
          </div>
        `;

        if (res.diff && res.proposed_content && res.file_path && applyBtn) {
          applyBtn.style.display = "inline-flex";
        }
        if (res.has_backup && revertBtn) {
          revertBtn.style.display = "inline-flex";
        }

        $("#btn-ai-refine", body)?.addEventListener("click", () => {
          const val = $("#ai-refine-prompt", body)?.value.trim();
          if (val) runPropose(val);
        });
        $("#ai-refine-prompt", body)?.addEventListener("keydown", (e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            const val = $("#ai-refine-prompt", body)?.value.trim();
            if (val) runPropose(val);
          }
        });
      } catch (err) {
        body.innerHTML = `<div class="card" style="padding:20px;color:var(--red)">Failed to generate fix: ${esc(err.message)}</div>`;
      }
    }

    $("#btn-ai-apply", root)?.addEventListener("click", async () => {
      if (!currentFixData || !currentFixData.file_path || !currentFixData.proposed_content) return;
      const btn = $("#btn-ai-apply", root);
      btn.disabled = true;
      try {
        const res = await LD.call("ai_apply_changes", {
          name: siteName,
          file_path: currentFixData.file_path,
          new_content: currentFixData.proposed_content,
        });
        if (res.success) {
          toast("success", "Changes applied successfully!", "Backup saved as .ldbak");
          currentFixData.has_backup = true;
          btn.style.display = "none";
          const rev = $("#btn-ai-revert", root);
          if (rev) rev.style.display = "inline-flex";
        } else {
          toast("error", "Failed to apply changes", res.error || "Unknown error");
        }
      } catch (err) {
        toast("error", "Error applying changes", err.message);
      } finally {
        btn.disabled = false;
      }
    });

    $("#btn-ai-revert", root)?.addEventListener("click", async () => {
      if (!currentFixData || !currentFixData.file_path) return;
      const btn = $("#btn-ai-revert", root);
      btn.disabled = true;
      try {
        const res = await LD.call("ai_revert_changes", {
          name: siteName,
          file_path: currentFixData.file_path,
        });
        if (res.success) {
          toast("success", "Reverted changes successfully!");
          btn.style.display = "none";
          const appBtn = $("#btn-ai-apply", root);
          if (appBtn) appBtn.style.display = "inline-flex";
        } else {
          toast("error", "Failed to revert changes", res.error || "Unknown error");
        }
      } catch (err) {
        toast("error", "Error reverting changes", err.message);
      } finally {
        btn.disabled = false;
      }
    });

    await runPropose();
  });
}
window.openAiFixModal = openAiFixModal;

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
        <div class="grid-2" data-for="new">
          <label class="field"><span>${t("starter_kit", "Starter Kit")}</span>
            <select name="starter">
              <option value="none">${t("starter_none", "None (Standard Laravel)")}</option>
              <option value="react">${t("starter_react", "React (Starter Kit / Inertia)")}</option>
              <option value="vue">${t("starter_vue", "Vue (Starter Kit / Inertia)")}</option>
              <option value="livewire">${t("starter_livewire", "Livewire (Starter Kit / Flux)")}</option>
              <option value="api">${t("starter_api", "API only (Sanctum)")}</option>
              <option value="breeze-blade">${t("starter_blade", "Breeze (Blade)")}</option>
            </select>
          </label>
          <label class="field"><span>${t("database", "Database")}</span>
            <select name="db">
              <option value="sqlite">SQLite (Fastest)</option>
              <option value="mysql">MySQL / MariaDB</option>
              <option value="pgsql">PostgreSQL</option>
            </select>
          </label>
        </div>
        <div class="field" data-for="new" style="margin-top:-2px">
          <span style="display:block;font-size:12px;color:var(--text-dim);margin-bottom:6px">${t("addons_title", "Add-on Packages")}</span>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
            <label style="display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer">
              <input type="checkbox" name="addon_filament">
              <span>${t("addon_filament", "Filament Admin Panel")}</span>
            </label>
            <label style="display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer">
              <input type="checkbox" name="addon_horizon">
              <span>${t("addon_horizon", "Laravel Horizon")}</span>
            </label>
            <label style="display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer">
              <input type="checkbox" name="addon_telescope">
              <span>${t("addon_telescope", "Laravel Telescope")}</span>
            </label>
          </div>
        </div>
        <div class="field" data-for="new" style="margin-top:2px">
          <label style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
            <input type="checkbox" name="pest" checked>
            <span>Use Pest PHP testing framework</span>
          </label>
        </div>
        <div class="field" id="worker-field" style="margin-top:2px">
          <label style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
            <input type="checkbox" name="worker">
            <span>Start a queue worker (Supervisor)</span>
          </label>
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
      const isLaravel = (kind === "" || kind === "laravel");
      $("#php-field").hidden = !isLaravel || !managed();
      $("#worker-field").hidden = !isLaravel || !managed();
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
      const addons = [];
      if (f.addon_filament?.checked) addons.push("filament");
      if (f.addon_horizon?.checked) addons.push("horizon");
      if (f.addon_telescope?.checked) addons.push("telescope");

      const params = {
        name: f.name.value.trim(),
        php: f.php.value,
        domain: f.domain.value.trim().toLowerCase(),
        type: selectedType() || "laravel",
        worker: Boolean(f.worker?.checked),
        starter: f.starter?.value || "none",
        db: f.db?.value || "sqlite",
        pest: Boolean(f.pest?.checked),
        addons: addons.join(","),
      };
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

function openShareModal(siteName) {
  openModal(`
    <div class="modal" id="share-modal" style="max-width:540px">
      <div class="modal-header">
        <h2>${icon("share")}Share &amp; Expose · ${esc(siteName)}</h2>
        <button type="button" class="btn ghost icon-btn close" data-dismiss aria-label="Close">${icon("x")}</button>
      </div>
      <div class="modal-body" id="share-modal-body">
        <div style="text-align:center;padding:24px" class="muted">Loading share information…</div>
      </div>
    </div>
  `, (root) => {
    $("[data-dismiss]", root)?.addEventListener("click", closeModal);
    async function update() {
      const body = $("#share-modal-body", root);
      if (!body) return;
      try {
        const info = await LD.call("share_info", { name: siteName });
        const qrSvg = window.QRCode && info.lan_url ? window.QRCode.generateSVG(info.lan_url, 150) : "";

        body.innerHTML = `
          <div style="display:flex;flex-direction:column;gap:16px">
            <!-- Local URL -->
            <div style="padding:12px 14px;border:1px solid var(--border);border-radius:8px;background:var(--surface-2)">
              <div style="font-size:12px;color:var(--muted);margin-bottom:6px">Local Host URL</div>
              <div style="display:flex;align-items:center;gap:8px">
                <input type="text" class="input sm" readonly value="${esc(info.domain_url)}" style="flex:1">
                <button type="button" class="btn sm" data-copy="${esc(info.domain_url)}">${icon("copy")}Copy</button>
                <button type="button" class="btn sm ghost" data-open-url="${esc(info.domain_url)}">${icon("browser")}Open</button>
              </div>
            </div>

            <!-- LAN / Wi-Fi -->
            <div style="padding:14px;border:1px solid var(--border);border-radius:8px;background:var(--surface-2)">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                <b>Local Wi-Fi / LAN Access</b>
                <span class="chip sm" style="font-family:var(--mono)">${esc(info.lan_ip)}</span>
              </div>
              ${info.lan_url ? `<p class="muted sm" style="margin:0 0 10px">Scan this QR code with your phone camera or open the LAN URL on any device connected to the same Wi-Fi.</p>
              <div style="display:flex;align-items:center;gap:16px;flex-wrap:wrap">
                <div style="background:#fff;padding:6px;border-radius:8px;display:inline-block">
                  ${qrSvg}
                </div>
                <div style="flex:1;min-width:180px;display:flex;flex-direction:column;gap:8px">
                  <input type="text" class="input sm" readonly value="${esc(info.lan_url)}">
                  <button type="button" class="btn sm" data-copy="${esc(info.lan_url)}">${icon("copy")}Copy LAN URL</button>
                  <button type="button" class="btn sm ghost" data-open-url="${esc(info.lan_url)}">${icon("browser")}Open LAN URL</button>
                </div>
              </div>` : `<p class="muted sm" style="margin:0">This site has no LAN port yet. Run <b>Repair</b> from the site's Settings tab once to make it reachable from other devices.</p>`}
            </div>

            <!-- Cloudflare Public Tunnel -->
            <div style="padding:14px;border:1px solid var(--border);border-radius:8px;background:var(--surface-2)">
              <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">
                <b>Public Tunnel (Cloudflare)</b>
                <div style="display:flex;align-items:center;gap:6px">
                  <span class="dot ${info.tunnel?.active ? "on" : "off"}"></span>
                  <span style="font-size:12px;color:var(--muted)">${info.tunnel?.active ? "Active" : "Stopped"}</span>
                  ${info.tunnel?.mode ? `<span class="chip sm">${esc(info.tunnel.mode)}</span>` : ""}
                </div>
              </div>
              <p class="muted sm" style="margin:0 0 10px">Encrypted public HTTPS tunnel via Cloudflare for client previews, webhooks, or mobile devices.</p>
              ${info.tunnel?.active ? `
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:10px">
                  <input type="text" class="input sm" readonly value="${esc(info.tunnel.url)}" style="flex:1;font-family:var(--mono)">
                  <button type="button" class="btn sm" data-copy="${esc(info.tunnel.url)}">${icon("copy")}Copy</button>
                  <button type="button" class="btn sm ghost" data-open-url="${esc(info.tunnel.url)}">${icon("browser")}Open</button>
                  <button type="button" class="btn sm ghost" id="btn-toggle-share-tunnel-qr">${icon("qrcode")}QR</button>
                </div>
                <div id="share-tunnel-qr-pane" style="display:none;background:#fff;padding:12px;border-radius:8px;margin-bottom:10px;text-align:center">
                  ${window.QRCode && info.tunnel?.url ? window.QRCode.generateSVG(info.tunnel.url, 140) : ""}
                  <div style="font-size:11px;color:#333;margin-top:6px">Scan with your phone to open this tunnel</div>
                </div>
                <div style="display:flex;gap:6px;flex-wrap:wrap">
                  <button type="button" class="btn sm danger" id="btn-stop-tunnel">${icon("stop")}Stop Tunnel</button>
                  <button type="button" class="btn sm" id="btn-restart-tunnel">${icon("refresh")}Restart</button>
                  <button type="button" class="btn sm ghost" id="btn-view-share-tunnel-logs">${icon("terminal")}Logs</button>
                </div>
              ` : `
                <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:12px">
                  <div style="display:flex;gap:12px;font-size:12px;flex-wrap:wrap">
                    <label style="display:flex;align-items:center;gap:4px;cursor:pointer">
                      <input type="radio" name="modal-tunnel-mode" value="quick" checked> Quick Tunnel (free trycloudflare.com)
                    </label>
                    <label style="display:flex;align-items:center;gap:4px;cursor:pointer">
                      <input type="radio" name="modal-tunnel-mode" value="token" ${info.tunnel?.has_token ? "checked" : ""}> Custom Domain (Token)
                    </label>
                  </div>
                  <div id="modal-tunnel-token-wrap" style="${info.tunnel?.has_token ? "" : "display:none"}">
                    <input type="password" class="input sm" id="modal-tunnel-token-input" placeholder="Cloudflare Zero Trust Token (eyJh...)" value="${esc(info.tunnel?.token || "")}" style="width:100%">
                  </div>
                </div>
                <div style="display:flex;gap:6px">
                  <button type="button" class="btn sm primary" id="btn-start-tunnel">${icon("zap")}Start Cloudflare Tunnel</button>
                  <button type="button" class="btn sm ghost" id="btn-view-share-tunnel-logs">${icon("terminal")}Past Logs</button>
                </div>
              `}
              <div id="share-tunnel-logs-pane" style="display:none;margin-top:10px">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">
                  <small class="muted">cloudflared output</small>
                  <button type="button" class="btn xs ghost" id="btn-refresh-share-logs">${icon("refresh")}Refresh</button>
                </div>
                <pre class="terminal" id="share-tunnel-logs-output" style="max-height:160px;overflow:auto;font-size:11px;padding:8px;margin:0"></pre>
              </div>
            </div>
          </div>
        `;

        root.querySelectorAll('input[name="modal-tunnel-mode"]').forEach((r) => {
          r.addEventListener("change", () => {
            const wrap = $("#modal-tunnel-token-wrap", root);
            if (wrap) wrap.style.display = r.value === "token" ? "block" : "none";
          });
        });

        $("#btn-toggle-share-tunnel-qr", root)?.addEventListener("click", () => {
          const p = $("#share-tunnel-qr-pane", root);
          if (p) p.style.display = p.style.display === "none" ? "block" : "none";
        });

        async function loadShareLogs() {
          const out = $("#share-tunnel-logs-output", root);
          if (!out) return;
          out.textContent = "Loading logs…";
          try {
            const res = await LD.call("tunnel_logs", { name: siteName });
            out.textContent = res.logs || "No logs available.";
          } catch (err) {
            out.textContent = `Error: ${err.message}`;
          }
        }

        $("#btn-view-share-tunnel-logs", root)?.addEventListener("click", () => {
          const p = $("#share-tunnel-logs-pane", root);
          if (p) {
            const isHidden = p.style.display === "none";
            p.style.display = isHidden ? "block" : "none";
            if (isHidden) loadShareLogs();
          }
        });

        $("#btn-refresh-share-logs", root)?.addEventListener("click", loadShareLogs);

        $("#btn-start-tunnel", root)?.addEventListener("click", async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          b.textContent = "Starting tunnel…";
          const modeEl = root.querySelector('input[name="modal-tunnel-mode"]:checked');
          const mode = modeEl ? modeEl.value : "quick";
          const tokenInput = $("#modal-tunnel-token-input", root);
          const token = tokenInput ? tokenInput.value.trim() : "";
          try {
            const res = await LD.call("tunnel_start", { name: siteName, mode, token });
            if (!res.ok) toast("error", "Tunnel failed", res.error || "Could not start tunnel");
            else toast("success", "Public tunnel active", res.url);
          } catch (err) {
            toast("error", "Tunnel failed", err.message);
          }
          update();
          refreshSites();
        });

        $("#btn-stop-tunnel", root)?.addEventListener("click", async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          b.textContent = "Stopping tunnel…";
          try {
            await LD.call("tunnel_stop", { name: siteName });
            toast("info", "Tunnel stopped");
          } catch (err) {
            toast("error", "Stop failed", err.message);
          }
          update();
          refreshSites();
        });

        $("#btn-restart-tunnel", root)?.addEventListener("click", async (e) => {
          const b = e.currentTarget;
          b.disabled = true;
          b.textContent = "Restarting tunnel…";
          try {
            const res = await LD.call("tunnel_restart", { name: siteName });
            if (!res.ok) toast("error", "Tunnel restart failed", res.error || "Could not restart tunnel");
            else toast("success", "Public tunnel restarted", res.url);
          } catch (err) {
            toast("error", "Restart failed", err.message);
          }
          update();
          refreshSites();
        });

      } catch (err) {
        body.innerHTML = `<p style="color:var(--red);margin:0">Failed to load share information: ${esc(err.message)}</p>`;
      }
    }
    update();
  });
}

async function openDomainManagerModal(siteName) {
  const site = siteByName(siteName);
  if (!site) return;

  openModal(`
    <div class="modal md" id="domain-manager-modal">
      <div class="modal-header">
        <h2>${icon("globe")} ${window.t ? window.t("domains", "Domains & Subdomains") : "Domains & Subdomains"} — ${esc(site.name)}</h2>
        <button type="button" class="btn ghost icon-btn close" data-dismiss aria-label="Close">${icon("x")}</button>
      </div>
      <div class="modal-body" style="display:flex;flex-direction:column;gap:16px">
        <div id="domain-modal-content">
          <div class="muted" style="text-align:center;padding:24px">${icon("spinner")} Loading domain configuration...</div>
        </div>
      </div>
      <div class="modal-footer">
        <button type="button" class="btn" data-dismiss>Cancel</button>
        <button type="button" class="btn primary" id="btn-save-domains">${icon("check")} Save & Apply</button>
      </div>
    </div>
  `, async (root) => {
    const content = $("#domain-modal-content", root);
    const saveBtn = $("#btn-save-domains", root);

    try {
      const data = await LD.call("domains_get", { name: site.name });
      const primaryDomain = data.primary_domain || site.domain || `${site.name}.test`;
      let aliases = data.aliases ? [...data.aliases] : [];
      let wildcard = data.wildcard !== false;

      function render() {
        content.innerHTML = `
          <div class="field">
            <label style="font-weight:600">Primary Domain</label>
            <div style="display:flex;align-items:center;gap:8px;margin-top:4px">
              <input type="text" class="input" value="${esc(primaryDomain)}" disabled style="font-family:var(--mono);flex:1">
              <span class="badge ${data.ssl ? "success" : "muted"}" style="font-size:12px">${data.ssl ? "SSL Enabled" : "HTTP"}</span>
            </div>
          </div>

          <div class="field" style="background:var(--surface-2);padding:12px;border-radius:var(--radius);border:1px solid var(--border)">
            <label style="display:flex;align-items:center;justify-content:space-between;cursor:pointer">
              <div>
                <b style="font-size:13px">${icon("globe")} Wildcard Subdomains (*.${esc(primaryDomain)})</b>
                <div class="muted" style="font-size:12px;margin-top:2px">Direct all subdomains (e.g. <code>api.${esc(primaryDomain)}</code>, <code>tenant.${esc(primaryDomain)}</code>) to this project</div>
              </div>
              <input type="checkbox" id="chk-wildcard" ${wildcard ? "checked" : ""} style="width:18px;height:18px;accent-color:var(--accent)">
            </label>
          </div>

          <div>
            <label style="font-weight:600;display:block;margin-bottom:6px">Custom Domain Aliases & Subdomains</label>
            <div style="display:flex;gap:8px;margin-bottom:10px">
              <input type="text" id="input-new-alias" class="input sm" placeholder="e.g. api.${esc(primaryDomain)} or ${esc(site.name)}.local" style="font-family:var(--mono);flex:1">
              <button type="button" id="btn-add-alias" class="btn sm primary">${icon("plus")} Add Alias</button>
            </div>

            <div id="aliases-list-pane" style="display:flex;flex-direction:column;gap:6px">
              ${aliases.length === 0 ? `<div class="muted" style="font-size:12px;padding:8px">No extra domain aliases configured.</div>` : ""}
              ${aliases.map((a, idx) => `
                <div style="display:flex;align-items:center;justify-content:space-between;padding:6px 10px;background:var(--surface);border:1px solid var(--border);border-radius:6px">
                  <span style="font-family:var(--mono);font-size:13px">${esc(a)}</span>
                  <button type="button" class="btn sm danger icon-btn" data-remove-alias="${idx}" title="Remove alias">${icon("trash")}</button>
                </div>
              `).join("")}
            </div>
          </div>
        `;

        $("#chk-wildcard", content).addEventListener("change", (e) => {
          wildcard = e.target.checked;
        });

        const newAliasInput = $("#input-new-alias", content);
        const addAliasBtn = $("#btn-add-alias", content);

        function addAlias() {
          const val = newAliasInput.value.trim().toLowerCase();
          if (!val) return;
          if (val === primaryDomain || aliases.includes(val)) {
            toast("warn", "Alias already exists");
            return;
          }
          aliases.push(val);
          render();
        }

        addAliasBtn.addEventListener("click", addAlias);
        newAliasInput.addEventListener("keydown", (e) => {
          if (e.key === "Enter") {
            e.preventDefault();
            addAlias();
          }
        });

        $$("[data-remove-alias]", content).forEach(b => {
          b.addEventListener("click", () => {
            const idx = parseInt(b.dataset.removeAlias, 10);
            aliases.splice(idx, 1);
            render();
          });
        });
      }

      render();

      saveBtn.addEventListener("click", async () => {
        saveBtn.disabled = true;
        saveBtn.innerHTML = `${icon("spinner")} Applying...`;
        try {
          const res = await LD.call("domains_update", { name: site.name, aliases, wildcard });
          closeModal();
          if (res && res.needs_repair) {
            // Regenerating the nginx config runs as a task so its output (and any sudo prompt) is visible.
            const task = await runAction("repair", { name: site.name });
            if (task) toast("info", "Domains saved", "Applying the new nginx config…");
          } else {
            toast("success", "Domains saved");
          }
          refreshSites();
        } catch (err) {
          toast("error", "Failed to update domains", err.message);
          saveBtn.disabled = false;
          saveBtn.innerHTML = `${icon("check")} Save & Apply`;
        }
      });

    } catch (err) {
      content.innerHTML = `<div class="card error-pane">${icon("alert")} Failed to load domains: ${esc(err.message)}</div>`;
    }
  });
}

// ── Universal Command Palette (Feature 8) ──────────────────────────────────
let _paletteItems = [];
let _paletteSelectedIndex = 0;

async function openCommandPalette() {
  const currentSite = state.drawer.name || "";

  openModal(`
    <div class="palette-modal" id="command-palette-modal">
      <div class="palette-header">
        ${icon("search")}
        <input type="text" id="palette-search-input" class="palette-input" placeholder="Type a command, project, or artisan action... (↑↓ to navigate, Enter to run)" autocomplete="off" spellcheck="false">
        <button type="button" class="btn ghost icon-btn sm close" data-dismiss aria-label="Close">${icon("x")}</button>
      </div>
      <div class="palette-results" id="palette-results-list">
        <div class="muted" style="text-align:center;padding:24px">${icon("spinner")} Loading commands...</div>
      </div>
      <div class="palette-footer">
        <span><kbd>↑</kbd> <kbd>↓</kbd> Navigate</span>
        <span><kbd>↵</kbd> Select</span>
        <span><kbd>Esc</kbd> Close</span>
      </div>
    </div>
  `, (root) => {
    const input = $("#palette-search-input", root);
    const list = $("#palette-results-list", root);
    _paletteSelectedIndex = 0;

    async function executeItem(item) {
      if (!item) return;
      closeModal();
      if (item.action === "open_site") {
        openDrawer(item.params.name);
      } else if (item.action === "nav") {
        setView(item.params.view);
      } else if (item.action === "open_modal") {
        addSiteModal("new");
      } else if (item.action === "artisan_run") {
        const site = siteByName(item.params.name);
        if (site) {
          openDrawer(site.name, "overview");
          try {
            await runAction("artisan", { name: site.name, args: item.params.command });
          } catch (err) {
            toast("error", `Artisan ${item.params.command} failed`, err.message);
          }
        }
      } else if (item.action === "service_action") {
        try {
          await runAction("service", { unit: item.params.service, op: item.params.operation });
        } catch (err) {
          toast("error", `Service action failed`, err.message);
        }
      }
    }

    function renderItems() {
      if (!_paletteItems.length) {
        list.innerHTML = `<div class="muted" style="text-align:center;padding:32px 16px">No commands or projects matched your query.</div>`;
        return;
      }

      let currentCategory = "";
      let html = "";

      _paletteItems.forEach((item, idx) => {
        const cat = item.category || "commands";
        if (cat !== currentCategory) {
          currentCategory = cat;
          const catLabel = cat === "projects" ? "Projects" :
                           cat === "artisan" ? "Artisan Commands" :
                           cat === "navigation" ? "Navigation" : "System Actions";
          html += `<div class="palette-category-label">${catLabel}</div>`;
        }

        const isSelected = idx === _paletteSelectedIndex;
        const badge = item.category === "projects" ? "↵ Open" :
                      item.category === "artisan" ? "↵ Run" : "↵ Select";

        html += `
          <div class="palette-item ${isSelected ? "selected" : ""}" data-palette-index="${idx}">
            <div class="palette-item-left">
              <div class="palette-item-icon">${icon(item.icon || "terminal")}</div>
              <div class="palette-item-text">
                <div class="palette-item-title">${esc(item.title)}</div>
                <div class="palette-item-sub">${esc(item.subtitle || "")}</div>
              </div>
            </div>
            <span class="palette-badge">${badge}</span>
          </div>
        `;
      });

      list.innerHTML = html;

      const selectedEl = $(".palette-item.selected", list);
      if (selectedEl) {
        selectedEl.scrollIntoView({ block: "nearest" });
      }

      $$(".palette-item", list).forEach(el => {
        el.addEventListener("mouseenter", () => {
          _paletteSelectedIndex = parseInt(el.dataset.paletteIndex, 10);
          $$(".palette-item", list).forEach(x => x.classList.remove("selected"));
          el.classList.add("selected");
        });
        el.addEventListener("click", () => {
          const idx = parseInt(el.dataset.paletteIndex, 10);
          executeItem(_paletteItems[idx]);
        });
      });
    }

    async function search(q = "") {
      try {
        const res = await LD.call("palette_search", { query: q, site_name: currentSite });
        _paletteItems = res.items || [];
        _paletteSelectedIndex = 0;
        renderItems();
      } catch (err) {
        list.innerHTML = `<div class="card error-pane">${esc(err.message)}</div>`;
      }
    }

    input.addEventListener("input", () => {
      search(input.value.trim());
    });

    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (_paletteItems.length > 0) {
          _paletteSelectedIndex = (_paletteSelectedIndex + 1) % _paletteItems.length;
          renderItems();
        }
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (_paletteItems.length > 0) {
          _paletteSelectedIndex = (_paletteSelectedIndex - 1 + _paletteItems.length) % _paletteItems.length;
          renderItems();
        }
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (_paletteItems.length > 0) {
          executeItem(_paletteItems[_paletteSelectedIndex]);
        }
      }
    });

    search("");
    setTimeout(() => input.focus(), 40);
  });
}


/* ── events ─────────────────────────────────────────────────────────────── */
function siteFromEvent(target) {
  const row = target.closest("[data-site]");
  return row ? row.dataset.site : state.drawer.name;
}

document.addEventListener("click", async (e) => {
  const t = e.target instanceof Element ? e.target : e.target?.parentElement;
  if (!t || typeof t.closest !== "function") return;

  const dismiss = t.closest("[data-dismiss], .modal-close, .dialog-close, [data-close-modal], #perf-modal-close, #btn-route-tester-close, button.close");
  if (dismiss && $("#modal-root")?.contains(dismiss)) {
    closeModal();
    return;
  }

  if (t.closest("#activity-close")) {
    closeActivity();
    return;
  }

  const closeDiff = t.closest("[data-close-diff]");
  if (closeDiff) {
    const viewer = document.getElementById(`git-diff-viewer-${closeDiff.dataset.closeDiff}`);
    if (viewer) viewer.hidden = true;
    return;
  }

  const nav = t.closest(".nav-item");
  if (nav) return setView(nav.dataset.view);

  const open = t.closest("[data-open]");
  if (open) { e.stopPropagation(); return openOn(open.dataset.open, siteFromEvent(open)); }

  const openUrl = t.closest("[data-open-url]");
  if (openUrl) {
    e.stopPropagation();
    return LD.call("open", { target: "url", url: openUrl.dataset.openUrl });
  }

  const agentDocs = t.closest("[data-agent-docs]");
  if (agentDocs) {
    e.stopPropagation();
    agentDocs.disabled = true;
    LD.call("agent_docs_write", { name: agentDocs.dataset.agentDocs })
      .then((r) => toast("success", window.t("agent_docs_done", "Agent instructions written"),
        (r.files || []).map((f) => `${f.action}: ${f.file}`).join("\n")))
      .catch((err) => toast("error", window.t("agent_docs_failed", "Could not write agent instructions"), err.message))
      .finally(() => { agentDocs.disabled = false; });
    return;
  }

  const openDb = t.closest("[data-open-db]");
  if (openDb) {
    e.stopPropagation();
    closeDrawer();
    setView("database");
    window.Database?.openSite(openDb.dataset.openDb);
    return;
  }

  const shareBtn = t.closest("[data-share-site]");
  if (shareBtn) return openShareModal(shareBtn.dataset.shareSite);

  const domainsBtn = t.closest("[data-manage-domains]");
  if (domainsBtn) return openDomainManagerModal(domainsBtn.dataset.manageDomains);

  const linkBtn = t.closest("[data-link-site]");
  if (linkBtn) {
    const site = siteByName(siteFromEvent(linkBtn));
    return addSiteModal("link", { path: site.path, name: slugify(site.name), type: site.type });
  }

  const keysBtn = t.closest("[data-shortcuts]");
  if (keysBtn) {
    keysBtn.disabled = true;
    return loadShortcuts(keysBtn.dataset.shortcuts);
  }

  const previewBtn = t.closest("[data-preview]");
  if (previewBtn) {
    e.stopPropagation();
    return takePreview(previewBtn.dataset.preview);
  }

  const favBtn = t.closest("[data-fav]");
  if (favBtn) {
    e.stopPropagation();
    return toggleFavorite(favBtn.dataset.fav);
  }

  const toggleGroup = t.closest("[data-toggle-group]");
  if (toggleGroup) {
    e.stopPropagation();
    return toggleGroupCollapse(toggleGroup.dataset.toggleGroup);
  }

  const add = t.closest("[data-add]");
  if (add) return addSiteModal(add.dataset.add);

  const row = t.closest(".site-row[data-site], .site-card[data-site]");
  if (row) return state.drawer.name === row.dataset.site ? closeDrawer() : openDrawer(row.dataset.site);

  if (t.closest("[data-close-drawer], .drawer-close, [aria-label='Close drawer'], #btn-close-drawer") || t.id === "drawer-scrim") return tryCloseDrawer();

  const moreBtn = t.closest(".more-btn");
  if (moreBtn) {
    const menu = $("#tabs-more-menu");
    if (menu) menu.hidden = !menu.hidden;
    return;
  }
  const moreMenu = $("#tabs-more-menu");
  if (moreMenu && !moreMenu.hidden && !t.closest(".tabs-more")) {
    moreMenu.hidden = true;
  }

  const tab = t.closest("[data-tab]");
  if (tab) {
    if (state.drawer.tab === "env" && tab.dataset.tab !== "env" && window.EnvEditor?.dirty()
        && !(await confirmModal({ title: "Discard changes?", message: "You have unsaved environment variables.", confirm: "Discard", danger: true }))) return;
    state.drawer.tab = tab.dataset.tab;
    try {
      localStorage.setItem(`ld_site_tab_${state.drawer.name}`, state.drawer.tab);
    } catch {}
    return renderDrawer(true);
  }

  if (t.closest("[data-log-source]")) {
    state.drawer.logSource = state.drawer.logSource === "app" ? "laravel" : "app";
    return renderDrawer(true);
  }

  const copy = t.closest("[data-copy]");
  if (copy) return copyText(copy.dataset.copy);

  const docRef = t.closest("[data-doctor-refresh]");
  if (docRef) return loadDoctorDiagnostics(docRef.dataset.doctorRefresh, true);

  const auditRef = t.closest("[data-audit-refresh]");
  if (auditRef) return loadPackageAudit(auditRef.dataset.auditRefresh, true);

  const compUpd = t.closest("[data-composer-update]");
  if (compUpd) return runAction("composer", { name: compUpd.dataset.composerUpdate || state.drawer.name, args: "update" });

  const npmFix = t.closest("[data-run-npm-fix]");
  if (npmFix) return runAction("npm", { name: npmFix.dataset.runNpmFix || state.drawer.name, args: "audit fix" });

  const docFix = t.closest("[data-doctor-fix]");
  if (docFix) {
    const fixAction = docFix.dataset.fixAction || "artisan";
    const sName = docFix.dataset.site || state.drawer.name;
    const fixArgs = docFix.dataset.args || docFix.dataset.cmd || (fixAction === "composer" ? "install" : "migrate");
    return runAction(fixAction, { name: sName, args: fixArgs });
  }

  const aiDoc = t.closest("[data-ai-doctor-fix]");
  if (aiDoc) {
    const sName = aiDoc.dataset.aiDoctorFix || state.drawer.name;
    const chkName = aiDoc.dataset.checkName || "";
    const chkMsg = aiDoc.dataset.checkMsg || "";
    return openAiFixModal(sName, {
      message: `${chkName}: ${chkMsg}`,
      prompt: `Doctor diagnostic check "${chkName}" reported an issue: "${chkMsg}". How do I resolve this in my Laravel project? Provide code changes if appropriate.`,
    });
  }

  const autoHeal = t.closest("[data-auto-heal]");
  if (autoHeal) {
    const sName = autoHeal.dataset.autoHeal || state.drawer.name;
    autoHeal.disabled = true;
    try {
      const res = await LD.call("site_doctor_heal", { name: sName });
      toast(res.ok ? "success" : "info", "Auto-Heal Complete", `${(res.fixed || []).length} issue(s) resolved`);
      await loadDoctorDiagnostics(sName, true);
    } catch (err) {
      toast("error", "Auto-Heal Failed", err.message);
    } finally {
      autoHeal.disabled = false;
    }
    return;
  }

  const evModal = t.closest("[data-open-events-modal]");
  if (evModal) return openEventsModal(evModal.dataset.openEventsModal || state.drawer.name);

  const cfgModal = t.closest("[data-open-config-modal]");
  if (cfgModal) return openConfigInspectorModal(cfgModal.dataset.openConfigModal || state.drawer.name);

  const upgModal = t.closest("[data-open-upgrade-modal]");
  if (upgModal) return openUpgradeAssistantModal(upgModal.dataset.openUpgradeModal || state.drawer.name);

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

  const cron = t.closest("[data-cron]");
  if (cron) return runAction("cron", { name, op: cron.dataset.cron }, { show: false });

  const reverb = t.closest("[data-reverb]");
  if (reverb) return runAction("reverb", { name, op: reverb.dataset.reverb }, { show: false });

  const tunnel = t.closest("[data-tunnel]");
  if (tunnel) {
    const op = tunnel.dataset.tunnel;
    const tName = tunnel.dataset.name || name;
    return runAction("tunnel", { name: tName, op }, { show: false });
  }

  const startCustomTunnel = t.closest("[data-start-custom-tunnel]");
  if (startCustomTunnel) {
    const tName = startCustomTunnel.dataset.startCustomTunnel || name;
    const modeEl = $(`input[name="tunnel-mode-${tName}"]:checked`);
    const mode = modeEl ? modeEl.value : "quick";
    const tokenInput = $(`#tunnel-token-input-${tName}`);
    const token = tokenInput ? tokenInput.value.trim() : "";
    return runAction("tunnel", { name: tName, op: "start", mode, token }, { show: false });
  }

  const qrToggle = t.closest("[data-tunnel-qr-toggle]");
  if (qrToggle) {
    const tName = qrToggle.dataset.tunnelQrToggle || name;
    const box = $(`#tunnel-qr-${tName}`);
    if (box) box.style.display = box.style.display === "none" ? "block" : "none";
    return;
  }

  const logToggle = t.closest("[data-tunnel-log-toggle]");
  if (logToggle) {
    const tName = logToggle.dataset.tunnelLogToggle || name;
    const box = $(`#tunnel-log-box-${tName}`);
    if (box) {
      const isHidden = box.style.display === "none";
      box.style.display = isHidden ? "block" : "none";
      if (isHidden) {
        const out = $(`#tunnel-log-content-${tName}`);
        if (out) {
          out.textContent = "Loading logs…";
          LD.call("tunnel_logs", { name: tName }).then((res) => {
            out.textContent = res.logs || "No logs available.";
          }).catch((err) => {
            out.textContent = `Error: ${err.message}`;
          });
        }
      }
    }
    return;
  }

  const logRefresh = t.closest("[data-tunnel-log-refresh]");
  if (logRefresh) {
    const tName = logRefresh.dataset.tunnelLogRefresh || name;
    const out = $(`#tunnel-log-content-${tName}`);
    if (out) {
      out.textContent = "Refreshing logs…";
      LD.call("tunnel_logs", { name: tName }).then((res) => {
        out.textContent = res.logs || "No logs available.";
      }).catch((err) => {
        out.textContent = `Error: ${err.message}`;
      });
    }
    return;
  }

  const git = t.closest("[data-git]");
  if (git) return runAction("git", { name, op: git.dataset.git });

  const artisan = t.closest("[data-artisan]");
  if (artisan) {
    if (artisan.dataset.confirm && !(await confirmModal({ title: `Run ${artisan.dataset.artisan}?`, message: esc(artisan.dataset.confirm), confirm: "Run", danger: true }))) return;
    return runAction("artisan", { name, args: artisan.dataset.artisan });
  }

  const composer = t.closest("[data-composer]");
  if (composer) return runAction("composer", { name, args: composer.dataset.composer });

  const npmBtn = t.closest("[data-npm]");
  if (npmBtn) return runAction("npm", { name, args: npmBtn.dataset.npm });

  const service = t.closest("[data-service]");
  if (service) return runAction("service", { unit: service.dataset.unit, op: service.dataset.service }, { show: false });

  const servInstall = t.closest("[data-service-install]");
  if (servInstall) {
    const unit = servInstall.dataset.serviceInstall;
    servInstall.disabled = true;
    await runAction("service-install", { name: unit });
    return refreshServices();
  }

  const serviceEnv = t.closest("[data-service-env]");
  if (serviceEnv) {
    const sName = serviceEnv.dataset.serviceEnv;
    let target = state.drawer.name;
    if (!target) {
      const siteNames = (state.sites || []).map((s) => s.name);
      if (siteNames.length === 1) target = siteNames[0];
      else if (siteNames.length > 1) {
        target = await promptModal(`Configure ${sName}`, `Select project name (${siteNames.join(', ')}):`, siteNames[0]);
      }
    }
    if (target) {
      await runAction("service-env", { name: target, service: sName });
      toast("success", `Configured ${sName} in ${target} .env`);
    }
    return;
  }

  const services = t.closest("[data-services]");
  if (services) return runAction("services", { op: services.dataset.services });

  const phpJit = t.closest("[data-php-jit]");
  if (phpJit) {
    const version = phpJit.dataset.phpJit;
    if (state.phpInfo) delete state.phpInfo[version];
    await runAction("php-jit", { version });
    return refreshServices();
  }

  const phpPool = t.closest("[data-php-debug-pool]");
  if (phpPool) {
    const version = phpPool.dataset.phpDebugPool;
    const op = phpPool.dataset.poolOp || "enable";
    if (state.phpInfo) delete state.phpInfo[version];
    await runAction("php-debug-pool", { version, op });
    return refreshServices();
  }

  const phpXdebug = t.closest("[data-php-xdebug]");
  if (phpXdebug) {
    const version = phpXdebug.dataset.phpXdebug;
    const enable = phpXdebug.dataset.enable === "1";
    if (state.phpInfo) delete state.phpInfo[version];
    await runAction("php-xdebug", { version, enable });
    return refreshServices();
  }

  const phpIni = t.closest("[data-php-ini]");
  if (phpIni) {
    const version = phpIni.dataset.phpIni;
    const mem = $(`#ini-${version}-memory_limit`)?.value.trim();
    const upload = $(`#ini-${version}-upload_max_filesize`)?.value.trim();
    const time = $(`#ini-${version}-max_execution_time`)?.value.trim();
    if (state.phpInfo) delete state.phpInfo[version];
    if (mem) await runAction("php-ini", { version, key: "memory_limit", value: mem });
    if (upload) await runAction("php-ini", { version, key: "upload_max_filesize", value: upload });
    if (time) await runAction("php-ini", { version, key: "max_execution_time", value: time });
    return refreshServices();
  }

  const phpExt = t.closest("[data-php-ext]");
  if (phpExt) {
    const version = phpExt.dataset.phpExt;
    const input = $(`#php-ext-input-${version}`);
    const ext = input ? input.value.trim() : "";
    if (!ext) return;
    if (state.phpInfo) delete state.phpInfo[version];
    await runAction("php-ext", { version, ext });
    if (input) input.value = "";
    return refreshServices();
  }

  const phpInstall = t.closest("[data-php-install]");
  if (phpInstall) {
    const version = phpInstall.dataset.phpInstall;
    confirmModal({
      title: `${window.t("php_install_btn", "Install")} PHP ${version}`,
      message: `Install PHP ${version} with FPM and standard Laravel extensions (MySQL, PgSQL, SQLite, Redis, cURL, mbstring, XML, Zip)?`,
      confirmText: window.t("php_install_btn", "Install"),
      run: async () => {
        await runAction("php-install", { version });
        state.phpInstallable = null;
        refreshServices();
      },
    });
    return;
  }

  const unisolate = t.closest("[data-php-unisolate]");
  if (unisolate) {
    const siteName = unisolate.dataset.phpUnisolate;
    await runAction("unisolate", { name: siteName });
    refreshSites();
    return;
  }

  const toggleShim = t.closest("[data-toggle-shim]");
  if (toggleShim) {
    const op = toggleShim.dataset.toggleShim;
    await runAction("shim", { op });
    loadShimStatus();
    return;
  }

  const toggleDns = t.closest("[data-toggle-dns]");
  if (toggleDns) {
    const op = toggleDns.dataset.toggleDns;
    await runAction("dns", { op });
    loadDnsStatus();
    return;
  }

  const togglePark = t.closest("[data-toggle-park]");
  if (togglePark) {
    const op = togglePark.dataset.togglePark;
    await runAction("park", { op });
    loadParkStatus();
    refreshSites();
    return;
  }

  const octaneOp = t.closest("[data-octane-op]");
  if (octaneOp) {
    const siteName = octaneOp.dataset.site;
    const op = octaneOp.dataset.octaneOp;
    if (op === "disable") {
      const ok = await confirmModal({
        title: window.t("octane_disable_btn", "Disable Octane"),
        message: window.t("octane_disable_confirm", "Stop the Octane server and switch the site back to PHP-FPM?"),
        confirm: window.t("octane_disable_btn", "Disable Octane"),
        danger: true,
      });
      if (!ok) return;
    }
    octaneOp.disabled = true;
    await runActionAndWait("octane", { name: siteName, op });
    refreshSites(true);
    reloadOctaneCard(siteName);
    return;
  }

  const octaneLog = t.closest("[data-octane-log]");
  if (octaneLog) return openOctaneLog(octaneLog.dataset.octaneLog);

  const debugBtn = t.closest("[data-debug-session]");
  if (debugBtn) return openDebugSessionModal(debugBtn.dataset.debugSession);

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
  if (form.matches("[data-octane-enable-form]")) {
    e.preventDefault();
    const siteName = form.elements.name.value;
    const server = form.elements.server.value;
    const workers = form.elements.workers.value;
    const watch = form.elements.watch?.checked;
    const submit = form.querySelector("[type=submit]");
    if (submit) {
      submit.disabled = true;
      submit.innerHTML = `${icon("refresh")}${t("octane_starting", "Starting…")}`;
    }
    runActionAndWait("octane", { name: siteName, op: "enable", server, workers, watch }).then(() => {
      refreshSites(true);
      reloadOctaneCard(siteName);
    });
    return;
  }
  if (form.matches("[data-php-form]")) {
    e.preventDefault();
    runAction("isolate", { name: state.drawer.name, version: form.elements.php.value });
  }
  if (form.matches("[data-artisan-form]")) {
    e.preventDefault();
    const raw = form.elements.args.value.trim();
    if (!raw) return;
    if (/^composer\s+/i.test(raw)) {
      runAction("composer", { name: state.drawer.name, args: raw.replace(/^composer\s+/i, "") });
    } else if (/^(npm|pnpm|yarn|bun)\s+/i.test(raw)) {
      runAction("npm", { name: state.drawer.name, args: raw });
    } else {
      const args = raw.replace(/^(php\s+)?artisan\s+/i, "");
      if (!args) return;
      runAction("artisan", { name: state.drawer.name, args });
    }
    form.elements.args.value = "";
  }
  if (form.matches("[data-terminal-exec-form]")) {
    e.preventDefault();
    const cmd = form.elements.command.value.trim();
    if (!cmd) return;
    runAction("terminal", { name: state.drawer.name, command: cmd });
    form.elements.command.value = "";
  }
  if (form.matches("[data-composer-form]")) {
    e.preventDefault();
    const args = form.elements.args.value.trim().replace(/^composer\s+/i, "");
    if (!args) return;
    runAction("composer", { name: state.drawer.name, args });
    form.elements.args.value = "";
  }
  if (form.matches("[data-npm-form]")) {
    e.preventDefault();
    const args = form.elements.args.value.trim().replace(/^(npm|pnpm|yarn|bun)\s+/i, "");
    if (!args) return;
    runAction("npm", { name: state.drawer.name, args });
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
  const target = e.target;
  if (target && target.name && target.name.startsWith("tunnel-mode-")) {
    const tName = target.name.replace("tunnel-mode-", "");
    const wrap = $(`#tunnel-token-wrap-${tName}`);
    if (wrap) wrap.style.display = target.value === "token" ? "block" : "none";
    return;
  }
  const select = target;
  if (!select.matches("[data-app-config] [name=mode]")) return;
  const defaults = state.drawer.details?.default_commands || {};
  const input = select.form.elements.command;
  if (!siteByName(state.drawer.name)?.custom_command && defaults[select.value]) input.value = defaults[select.value];
});

$("#site-search").addEventListener("input", (e) => { state.filter = e.target.value; renderSites(); });
$("#site-sort")?.addEventListener("change", (e) => {
  if (!state.prefs) state.prefs = {};
  state.prefs.site_sort = e.target.value;
  savePrefs();
  renderSites();
});
$("#toggle-site-view")?.addEventListener("click", () => {
  if (!state.prefs) state.prefs = {};
  state.prefs.site_view = state.prefs.site_view === "grid" ? "list" : "grid";
  savePrefs();
  renderSites();
});
$("#btn-trigger-palette")?.addEventListener("click", () => openCommandPalette());
$("#add-site").addEventListener("click", () => addSiteModal("new"));
$("#refresh-sites").addEventListener("click", () => { refreshSites(); refreshServices(); });
$("#activity-toggle").addEventListener("click", () => ($("#activity").classList.contains("open") ? closeActivity() : openActivity()));
$("#activity-close").addEventListener("click", closeActivity);
$("#save-settings").addEventListener("click", saveSettings);
$("#btn-check-updates")?.addEventListener("click", () => loadVersionCheck(true));

$("#btn-settings-export")?.addEventListener("click", async () => {
  try {
    const data = await LD.call("settings_export");
    const jsonStr = JSON.stringify(data, null, 2);
    const blob = new Blob([jsonStr], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `laravel-dev-settings-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast("success", "Settings exported successfully");
  } catch (err) {
    toast("error", "Export failed", err.message);
  }
});

const importFile = $("#settings-import-file");
$("#btn-settings-import")?.addEventListener("click", () => {
  importFile?.click();
});
importFile?.addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  try {
    const text = await file.text();
    const parsed = JSON.parse(text);
    const res = await LD.call("settings_import", { data: parsed });
    if (res.ok) {
      toast("success", "Settings imported successfully", `Imported ${res.imported_servers || 0} server profiles.`);
      renderSettings();
    } else {
      toast("error", "Import failed", res.error);
    }
  } catch (err) {
    toast("error", "Invalid settings file", err.message);
  } finally {
    importFile.value = "";
  }
});
$("#settings-language")?.addEventListener("change", (e) => {
  window.I18N?.setLang(e.target.value);
});
window.addEventListener("langchange", () => {
  renderSites();
  renderServices();
  renderDrawer(true);
});

document.addEventListener("keydown", (e) => {
  const ctrl = e.ctrlKey || e.metaKey;
  if (ctrl && (e.key.toLowerCase() === "k" || e.code === "KeyK")) {
    e.preventDefault();
    openCommandPalette();
    return;
  }
  if (e.key === "Escape") {
    if (!$("#modal-root").hidden) return closeModal();
    if ($("#activity").classList.contains("open")) return closeActivity();
    if ($("#site-drawer").classList.contains("open")) return tryCloseDrawer();
  }
  if (!$("#modal-root").hidden) return;

  // Arrow navigation between tabs when focused inside [role="tablist"]
  if (e.target && e.target.closest && e.target.closest('[role="tablist"]')) {
    const list = e.target.closest('[role="tablist"]');
    const tabs = Array.from(list.querySelectorAll('[role="tab"]'));
    const idx = tabs.indexOf(e.target);
    if (idx !== -1) {
      if (e.key === "ArrowRight" || e.key === "ArrowDown") {
        e.preventDefault();
        const next = tabs[(idx + 1) % tabs.length];
        next.focus();
        next.click();
        return;
      } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
        e.preventDefault();
        const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
        prev.focus();
        prev.click();
        return;
      } else if (e.key === "Home") {
        e.preventDefault();
        tabs[0].focus();
        tabs[0].click();
        return;
      } else if (e.key === "End") {
        e.preventDefault();
        tabs[tabs.length - 1].focus();
        tabs[tabs.length - 1].click();
        return;
      }
    }
  }

  if (ctrl && e.key.toLowerCase() === "n" && state.view === "sites") { e.preventDefault(); addSiteModal("new"); }
  if (ctrl && e.key.toLowerCase() === "f" && state.view !== "database" && state.view !== "api-client") { e.preventDefault(); setView("sites"); $("#site-search").focus(); }
  if (ctrl && e.key.toLowerCase() === "r") { e.preventDefault(); refreshSites(); refreshServices(); }
  if (ctrl && e.key === "`") { e.preventDefault(); $("#activity").classList.contains("open") ? closeActivity() : openActivity(); }
  if (ctrl && ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"].includes(e.key)) {
    e.preventDefault();
    const views = ["sites", "database", "api-client", "servers", "cloudflare", "github", "containers", "mcp", "services", "settings"];
    setView(views[e.key === "0" ? 9 : +e.key - 1]);
  }
});

function initA11yObserver() {
  const syncLabels = (root) => {
    $$("button[title]:not([aria-label]), a[title]:not([aria-label])", root).forEach((el) => {
      el.setAttribute("aria-label", el.title);
    });
  };
  syncLabels(document.body);
  const observer = new MutationObserver((mutations) => {
    for (const m of mutations) {
      m.addedNodes.forEach((node) => {
        if (node.nodeType === 1) {
          if (node.matches?.("button[title]:not([aria-label]), a[title]:not([aria-label])")) {
            node.setAttribute("aria-label", node.title);
          }
          syncLabels(node);
        }
      });
    }
  });
  observer.observe(document.body, { childList: true, subtree: true });
}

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
      services: init.services, vault: init.vault, loaded: true,
    });
    window.Productivity?.init();
    window.McpHub?.init();
    window.Containers?.init();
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
  initA11yObserver();
  renderSites();
  renderServices();
  renderTasks();
  if (window.location.hash && window.location.hash.length > 1) {
    LD_navigateRoute(window.location.hash.slice(1));
  }

  setInterval(() => { if (document.visibilityState === "visible") refreshServices(); }, 10000);
  setInterval(() => { if (document.visibilityState === "visible" && !$("#activity").classList.contains("open")) renderTasks(); }, 30000);
}

window.LD_navigateRoute = function LD_navigateRoute(routeStr) {
  if (!routeStr) return;
  const params = new URLSearchParams(String(routeStr).replace(/^#/, ""));
  let page = params.get("page") || params.get("view") || "";
  if (page === "postman") page = "api-client";
  const siteName = params.get("site") || "";
  const tabName = params.get("tab") || "";
  const topViews = new Set(["sites", "database", "api-client", "servers", "cloudflare", "github", "containers", "mcp", "services", "settings"]);
  const drawerTabs = new Set(["mail", "dumps", "logs", "tinker", "studio", "perf", "queue", "env", "git", "models", "routes", "api_client", "trans", "tests", "checkpoints", "cache", "vite", "media", "deploy", "overview"]);

  if (page === "new") {
    setView("sites");
    addSiteModal("new");
    return;
  }
  const targetTab = tabName || (drawerTabs.has(page) ? page : "");
  if (siteName || targetTab) {
    setView("sites");
    const targetSite = siteByName(siteName || state.drawer.name) || state.sites.find((s) => s.linked) || state.sites[0];
    if (targetSite) {
      openDrawer(targetSite.name, targetTab || "overview");
    }
    return;
  }
  if (topViews.has(page)) {
    setView(page);
  }
};

/* ── demo backend: lets you open ui/web/index.html in a browser to work on the design ── */
const Demo = {
  sites: [
    { name: "shop", type: "laravel", path: "/home/you/Sites/shop", display_path: "~/Sites/shop", domain: "shop.test", url: "http://shop.test", linked: true, exists: true, php: "8.4", branch: "main", worker: true, dev_tools: { horizon: true, telescope: true, pulse: false } },
    { name: "blog", type: "laravel", path: "/home/you/Sites/blog", display_path: "~/Sites/blog", domain: "blog.test", url: "http://blog.test", linked: true, exists: true, php: "8.3", branch: "feature/comments", worker: false },
    { name: "crm-api", type: "laravel", path: "/home/you/code/crm/api", display_path: "~/code/crm/api", domain: "api.crm.test", url: "http://api.crm.test", linked: true, exists: true, php: "8.4", branch: "", worker: false },
    { name: "storefront", type: "nuxt", type_label: "Nuxt", path: "/home/you/Sites/storefront", display_path: "~/Sites/storefront", domain: "storefront.test", url: "http://storefront.test", linked: true, exists: true, php: "", branch: "main", worker: false, port: "4102", running: true, mode: "dev", command: "npm run dev -- --port {port}", custom_command: false },
    { name: "admin-panel", type: "django", type_label: "Django", path: "/home/you/code/admin", display_path: "~/code/admin", domain: "admin.test", url: "http://admin.test", linked: true, exists: true, php: "", branch: "", worker: false, port: "4103", running: false, mode: "dev", command: "{py} manage.py runserver 127.0.0.1:{port}", custom_command: false },
    { name: "playground", type: "laravel", path: "/home/you/Sites/playground", display_path: "~/Sites/playground", domain: "playground.test", url: "http://playground.test", linked: false, exists: true, php: "", branch: "", worker: false },
  ],
  services: [
    { unit: "nginx", label: "Nginx", description: "Web server", kind: "core", status: "active", installed: true },
    { unit: "mariadb", label: "Database", description: "MySQL / MariaDB", kind: "core", status: "active", installed: true },
    { unit: "php8.4-fpm", label: "PHP 8.4 FPM", description: "PHP FastCGI", kind: "core", status: "active", installed: true },
    { unit: "redis-server", label: "Redis", description: "Cache & queues (:6379)", kind: "extra", status: "active", installed: true },
    { unit: "supervisor", label: "Supervisor", description: "Queue workers", kind: "extra", status: "active", installed: true },
    { unit: "mailpit", label: "Mailpit", description: "Email testing (SMTP :1025, Web UI :8025)", kind: "extra", status: "active", installed: true },
    { unit: "meilisearch", label: "Meilisearch", description: "Full-text search engine (:7700)", kind: "extra", status: "not_installed", installed: false },
    { unit: "minio", label: "MinIO", description: "Object storage (API :9000, Console :9001)", kind: "extra", status: "not_installed", installed: false },
  ],
  handle(id, method, params) {
    const ok = (data) => setTimeout(() => LD.resolve(id, { ok: true, data }), 120);
    const site = this.sites.find((s) => s.name === params.name);
    switch (method) {
      case "init": return ok({ version: "2.5.0-demo", home: "/home/you", settings: { LARAVEL_SITES_DIR: "/home/you/Sites", DB_TYPE: "mysql", DB_HOST: "127.0.0.1", DB_PORT: "3306", DB_USER: "root", DB_PASSWORD: "" }, prefs: { theme: "system", close_to_tray: true, editor: "code", default_php: "8.4", autostart: false }, php_versions: ["8.3", "8.4"], editors: [{ bin: "code", label: "VS Code" }], tray: true, sites: this.sites, services: this.services, tasks: [] });
      case "sites": return ok(this.sites);
      case "services": return ok(this.services);
      case "site": return ok({ ...site, scripts: site.type === "nuxt" ? { dev: "nuxt dev", build: "nuxt build", generate: "nuxt generate", lint: "eslint ." } : {}, package_manager: site.type === "django" ? "" : "npm", python: site.type === "django" ? "/home/you/code/admin/.venv/bin/python" : "", has_deps: true, deps_installed: site.type !== "django", default_commands: { dev: site.command, prod: "npm run preview" }, laravel: "12.3.0", worker_configured: site.name === "shop", worker_settings: { mode: "", queues: "default", processes: "2", tries: "3", timeout: "90", sleep: "3", has_horizon: false, effective_mode: "queue" }, scheduler: { installed: true, enabled: site.name === "shop", service: "active", unit: "cron" }, has_env: true, git: site.branch ? { branch: site.branch, upstream: true, ahead: 1, behind: 2, changes: 3 } : null, dev_tools: site.dev_tools || { horizon: false, telescope: false, pulse: false } });
      case "queue_status": return ok({ ok: true, worker_running: true, failed_jobs: [], pending_jobs: [], queue_counts: { default: 2 }, dev_tools: { horizon: true, telescope: true, pulse: false }, horizon_status: "running" });
      case "queue_retry": return ok({ ok: true, output: "Job(s) pushed back onto queue" });
      case "queue_forget": return ok({ ok: true, output: "Job(s) deleted" });
      case "queue_delete_pending": return ok({ ok: true, output: "Pending jobs cleared" });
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
      case "worker_log": return ok({ exists: true, text: "2026-10-22 10:01:12 App\\Jobs\\SendInvoice ........ RUNNING\n2026-10-22 10:01:13 App\\Jobs\\SendInvoice ........ 412ms DONE\n" });
      case "scheduler_log": return ok({ exists: true, text: "2026-10-22 10:05:00 Running ['artisan' inspire] ........ 38ms DONE\n" });
      case "save": return ok({ settings: params.settings, prefs: params.prefs });
      case "php_info": return ok({ version: params.version || "8.4", xdebug: false, debug_pool: false, debug_pool_running: false, memory_limit: "512M", upload_max_filesize: "64M", max_execution_time: "60", extensions: ["curl", "mbstring", "openssl", "pdo_mysql", "xml", "zip"] });
      case "php_installable": return ok({ versions: [
        { version: "7.4", status: "available" },
        { version: "8.0", status: "available" },
        { version: "8.1", status: "available" },
        { version: "8.2", status: "available" },
        { version: "8.3", status: "installed" },
        { version: "8.4", status: "installed" },
        { version: "8.5", status: "available" }
      ] });
      case "node_versions": return ok({ versions: ["18.20.4", "20.18.0", "22.11.0"] });
      case "shim_status": return ok({ status: "enabled" });
      case "dns_status": return ok({ installed: true, enabled: false, resolved_active: true, resolves: false });
      case "park_status": return ok({ enabled: true });
      case "octane_status": return ok({
        project: params.name || "demo-app", enabled: false, running: false, package_installed: false, server: "frankenphp",
        port: 80, workers: "auto", watch: false, url: "",
        requirements: { supervisor: true, swoole: false, node: true, chokidar: false },
      });
      case "studio_agents_list": return ok({ ok: true, agents: [
        { id: "claude", name: "Claude Code", kind: "cli", installed: true, source: "cli", mcp: true, description: "Claude Code CLI" },
        { id: "antigravity", name: "Antigravity", kind: "cli", installed: true, source: "cli", mcp: false },
        { id: "opencode", name: "OpenCode", kind: "cli", installed: true, source: "cli", mcp: false },
        { id: "ollama", name: "Ollama (Local LLM)", kind: "local_llm", installed: false, source: "ollama", mcp: false },
        { id: "cloud_llm", name: "Gemini (AI settings)", kind: "cloud_llm", installed: true, source: "settings", mcp: false }] });
      case "studio_agent_run": return ok({ ok: true, agent: params.agent_id === "claude" ? "Claude Code" : "Gemini (AI settings)",
        agent_id: params.agent_id === "claude" ? "claude" : "cloud_llm", source: params.agent_id === "claude" ? "cli" : "settings",
        via_mcp: params.agent_id === "claude", reply: `Demo answer to: ${params.prompt}`, diff: "", files_changed: [], file_status: {},
        conversation_id: params.conversation_id || "a1b2c3d4e5f6", conversation_title: params.prompt.slice(0, 60) });
      case "studio_agent_models": return ok({
        antigravity: { selectable: true, default: "", models: [{ id: "gemini-4-argon-medium", label: "Gemini 4 Argon (Medium)" }, { id: "claude-opus-5-5-high", label: "Claude Opus 5.5 (High)" }] },
        claude: { selectable: true, default: "", efforts: ["low", "medium", "high", "xhigh", "max"], models: [
          { id: "opus", label: "Opus (latest)", group: "Latest" }, { id: "sonnet", label: "Sonnet (latest)", group: "Latest" },
          { id: "haiku", label: "Haiku (latest)", group: "Latest" }, { id: "opusplan", label: "Opus Plan (Opus plans, Sonnet writes)", group: "Latest" },
          { id: "claude-opus-4-7", label: "Opus 4.7", group: "Versions" }, { id: "claude-sonnet-4-6", label: "Sonnet 4.6", group: "Versions" },
          { id: "claude-haiku-4-5", label: "Haiku 4.5", group: "Versions" }] },
        opencode: { selectable: true, default: "", models: [
          { id: "ollama/qwen3:8b", label: "qwen3:8b", group: "ollama" }, { id: "opencode/big-pickle", label: "big-pickle", group: "opencode" },
          { id: "opencode/deepseek-v4.1-flash-free", label: "deepseek-v4.1-flash-free", group: "opencode" }] },
        ollama: { selectable: true, default: "qwen3:8b", models: [{ id: "qwen3:8b", label: "qwen3:8b" }, { id: "qwen2.5-coder:7b", label: "qwen2.5-coder:7b" }] },
        cloud_llm: { selectable: false, default: "gemini-2.5-flash", models: [] },
      }[params.agent_id] || { selectable: false, models: [] });
      case "studio_agent_start": {
        const runId = Math.random().toString(16).slice(2, 14);
        const words = `Demo streamed answer to: ${params.prompt}. Routes live in routes/web.php and routes/api.php; controllers in app/Http/Controllers.`.split(" ");
        Demo.studioRuns = Demo.studioRuns || {};
        const run = Demo.studioRuns[runId] = { cancelled: false };
        const act = (a) => ({ activity: a });
        // What a CLI agent reports on its way: thinking, a remark, tool calls, then the answer.
        const script = [
          [300, act({ kind: "status", code: "starting", agent: "Claude Code" })],
          [700, act({ kind: "status", code: "thinking" })],
          ...["The user wants ", "to know how routing ", "works. I should read ", "routes/web.php first ", "and check the controllers."].map((t) => [180, act({ kind: "thinking", text: t })]),
          [300, { delta: "Let me look at the routes." }],
          [400, act({ kind: "note", text: "Let me look at the routes." })],
          [100, act({ kind: "tool", id: "t1", name: "Read", detail: "routes/web.php", state: "running" })],
          [900, act({ kind: "tool", id: "t1", state: "done", summary: "<?php use Illuminate\\Support\\Facades\\Route;" })],
          [100, act({ kind: "tool", id: "t2", name: "laravel-dev: get_routes", detail: "", state: "running" })],
          [1400, act({ kind: "tool", id: "t2", state: "done", summary: "12 routes" })],
          [300, { permission: { id: "p1", agent: "Claude Code", kind: "execute", tool: "Bash", title: "Run the test suite",
            detail: "php artisan test --compact", editable: true } }],
          [100, act({ kind: "tool", id: "t3", name: "Bash", detail: "php artisan test --compact", state: "running" })],
          [3000, act({ kind: "tool", id: "t3", state: "done", summary: "Tests: 42 passed (118 assertions)" })],
          [400, act({ kind: "thought", seconds: 2.1 })],
        ];
        const log = [];
        let i = 0, w = 0, sent = "";
        const finish = () => LD.onEvent({ type: "studio", run_id: runId, finished: true, result: { ok: !run.cancelled, cancelled: run.cancelled,
          error: run.cancelled ? "Stopped by the user." : "", agent: "Claude Code", agent_id: "claude", source: "cli", model: "sonnet",
          reply: run.denied ? "Stopped: the task needs Run the test suite, which you did not allow." : sent.trim(), diff: "", files_changed: [], file_status: {},
          conversation_id: params.conversation_id || "a1b2c3d4e5f6", activity: log, duration: 24.6, denied: run.denied || [] } });
        run.resume = (decision, input) => {
          const perm = script[i - 1][1].permission;
          const a = { kind: "permission", id: perm.id, perm_kind: perm.kind, tool: perm.tool, title: perm.title, detail: input || perm.detail, decision };
          log.push(a);
          LD.onEvent({ type: "studio", run_id: runId, events: [act(a)] });
          if (decision === "deny") { run.denied = [perm.title]; sent = ""; return finish(); }
          setTimeout(tick, 200);
        };
        const tick = () => {
          if (run.cancelled) return finish();
          if (i < script.length) {
            const [, item] = script[i++];
            if (item.permission) {  // waits for studio_permission_reply
              LD.onEvent({ type: "studio", run_id: runId, events: [item] });
              return;
            }
            if (item.activity && item.activity.kind !== "status") log.push(item.activity);
            LD.onEvent({ type: "studio", run_id: runId, events: [item] });
            return setTimeout(tick, script[i]?.[0] ?? 120);
          }
          if (w >= words.length) return finish();
          const piece = words[w++] + " ";
          sent += piece;
          LD.onEvent({ type: "studio", run_id: runId, events: [{ delta: piece }] });
          setTimeout(tick, 120);
        };
        setTimeout(tick, script[0][0]);
        return ok({ run_id: runId, conversation_id: params.conversation_id || "a1b2c3d4e5f6" });
      }
      case "studio_permission_reply": {
        const run = Demo.studioRuns?.[params.run_id];
        if (!run?.resume) return ok({ ok: false, error: "This request is no longer waiting for an answer." });
        setTimeout(() => run.resume(params.decision, params.input), 50);
        return ok({ ok: true });
      }
      case "studio_agent_cancel":
        if (Demo.studioRuns?.[params.run_id]) Demo.studioRuns[params.run_id].cancelled = true;
        return ok({ ok: true });
      case "studio_conversations_list": return ok({ conversations: [{ id: "a1b2c3d4e5f6", title: "Explain the routing", agent: "Claude Code", updated_at: Date.now() / 1000, messages: 2 }] });
      case "studio_conversation_get": return ok({ id: params.id, title: "Explain the routing", agent_id: "claude", messages: [
        { role: "user", text: "Explain the routing of this project." },
        { role: "agent", text: "Routes live in routes/web.php and routes/api.php…", agent: "Claude Code", source: "cli", duration: 31,
          activity: [{ kind: "thinking", text: "I need to read the route files." }, { kind: "tool", id: "a", name: "Read", detail: "routes/web.php", state: "done", summary: "<?php" },
            { kind: "tool", id: "b", name: "Grep", detail: "Route::", state: "done", summary: "14 matches" }] }] });
      case "studio_conversation_rename": return ok({ id: params.id, title: params.title });
      case "studio_conversation_delete": return ok({ ok: true });
      case "studio_revert": return ok({ ok: true, reverted: Object.keys(params.file_status || {}), errors: [] });
      case "agent_docs_write": return ok({ ok: true, files: [{ file: `/home/you/Sites/${params.name}/AGENTS.md`, action: "created" }, { file: `/home/you/Sites/${params.name}/CLAUDE.md`, action: "created" }] });
      case "debug_write_launch_json": return ok({ ok: true, created: true, path: `/home/you/Sites/${params.name}/.vscode/launch.json`, message: "Created .vscode/launch.json." });
      case "octane_logs": return ok({ log: "INFO  Server running…\n  Local: http://127.0.0.1:4101\n" });
      case "debug_session_status": return ok({
        project: params.name, domain: `${params.name || "shop"}.test`, php: "8.4", runtime: "php-fpm", supported: true,
        armed: false, expires_at: 0, remaining_seconds: 0, ide_port: 9003, xdebug_mode: "",
        checks: { xdebug_installed: false, xdebug_debug_mode: false, trigger_mode: false, vhost_hook: false, flag_dir: false, ide_listening: false },
        ready: false,
      });
      case "webhooks_list": return ok({
        webhooks: [
          {
            id: "whk-demo-001",
            time: Date.now() / 1000 - 120,
            created_at: "2026-11-09 21:15:00",
            method: "POST",
            uri: "/stripe/webhook",
            status: 200,
            duration_ms: 45.2,
            body_size: 1420,
            body_preview: '{"id":"evt_test_123","type":"payment_intent.succeeded"}',
            headers_count: 8
          }
        ]
      });
      case "webhooks_get": return ok({
        webhook: {
          id: "whk-demo-001",
          time: Date.now() / 1000 - 120,
          created_at: "2026-11-09 21:15:00",
          method: "POST",
          uri: "/stripe/webhook",
          url: "http://demo-app.test/stripe/webhook",
          status: 200,
          duration_ms: 45.2,
          headers: {
            "Content-Type": "application/json",
            "Stripe-Signature": "t=1731186900,v1=52576874836e438b855914f6b",
            "User-Agent": "Stripe/1.0 (+https://stripe.com/docs/webhooks)"
          },
          body: JSON.stringify({
            id: "evt_test_123",
            object: "event",
            type: "payment_intent.succeeded",
            data: { object: { amount: 2500, currency: "usd", status: "succeeded" } }
          }),
          response_preview: '{"received":true}'
        }
      });
      case "webhooks_clear": return ok({ ok: true });
      case "webhooks_replay": return ok({ target: "http://demo-app.test/stripe/webhook", method: "POST", status: 200, duration_ms: 38.5, headers: {}, body: '{"received":true}', error: null });
      case "webhooks_curl": return ok({ curl: `curl -X POST "http://demo-app.test/stripe/webhook" -H "Content-Type: application/json" -H "Stripe-Signature: t=1731186900,v1=52576874836e438b855914f6b" --data-raw '{"id":"evt_test_123"}'` });
      case "webhooks_patterns": return ok({ patterns: ["webhook*", "*/webhook*", "stripe/*"] });
      case "webhooks_save_patterns": return ok({ ok: true });
      case "share_info": return ok({ site: params.name, domain_url: `http://${params.name}.test`, lan_ip: "192.168.1.50", lan_port: "8000", lan_url: "http://192.168.1.50:8000", tunnel: { active: false, url: "", started: 0 } });
      case "tunnel_info": return ok({ active: false, url: "", mode: "quick", started: 0 });
      case "tunnel_start": return ok({ ok: true, url: "https://demo-quick-tunnel.trycloudflare.com", mode: params.mode || "quick" });
      case "tunnel_stop": return ok({ ok: true });
      case "tunnel_restart": return ok({ ok: true, url: "https://demo-quick-tunnel.trycloudflare.com", mode: params.mode || "quick" });
      case "tunnel_logs": return ok({ logs: "2026-11-09T17:00:00Z INF Tunnel started\n2026-11-09T17:00:01Z INF Registered tunnel connection\n2026-11-09T17:00:02Z INF Route configured for trycloudflare.com" });
      case "tunnel_token": return ok({ ok: true, token: params.token || "" });
      case "tunnel_list": return ok({ tunnels: [] });
      case "cf_status": return ok({
        configured: true,
        account_id: "demo-account-123456",
        account_name: "Demo Developer Account",
        token_preview: "cf_t...demo",
        token_masked: "cf_t...demo",
        has_token: true,
        total_accounts: 2,
        accounts: [
          { account_id: "demo-account-123456", account_name: "Demo Developer Account", token_preview: "cf_t...demo", is_active: true },
          { account_id: "demo-account-789012", account_name: "Client Production Account", token_preview: "cf_t...prod", is_active: false }
        ]
      });
      case "cf_accounts": return ok({
        ok: true,
        active_id: "demo-account-123456",
        accounts: [
          { account_id: "demo-account-123456", account_name: "Demo Developer Account", token_preview: "cf_t...demo", is_active: true },
          { account_id: "demo-account-789012", account_name: "Client Production Account", token_preview: "cf_t...prod", is_active: false }
        ]
      });
      case "cf_switch_account": return ok({ ok: true, account_id: params.account_id, account_name: "Switched Account" });
      case "cf_remove_account": return ok({ ok: true, removed_id: params.account_id, remaining_count: 1 });
      case "cf_verify_token": return ok({
        valid: true,
        token_id: "demo-token-id",
        status: "active",
        accounts: [{ id: "demo-account-123456", name: "Demo Developer Account" }]
      });
      case "cf_save_credentials": return ok({ ok: true });
      case "cf_disconnect": return ok({ ok: true });
      case "cf_zones": return ok({
        zones: [
          { id: "zone-1", name: "example.com", status: "active", paused: false, name_servers: ["ns1.cloudflare.com", "ns2.cloudflare.com"] },
          { id: "zone-2", name: "myproject.dev", status: "active", paused: false, name_servers: ["ns1.cloudflare.com", "ns2.cloudflare.com"] }
        ]
      });
      case "cf_dns_list": return ok({
        records: [
          { id: "rec-1", type: "A", name: "example.com", content: "192.0.2.1", proxied: true, ttl: 1 },
          { id: "rec-2", type: "CNAME", name: "api.example.com", content: "example.com", proxied: true, ttl: 1 },
          { id: "rec-3", type: "TXT", name: "example.com", content: "v=spf1 include:_spf.google.com ~all", proxied: false, ttl: 3600 }
        ]
      });
      case "cf_dns_save": return ok({ ok: true, record: { id: params.record_id || "rec-new", ...params } });
      case "cf_dns_proxy": return ok({ ok: true, proxied: params.proxied });
      case "cf_dns_delete": return ok({ ok: true });
      case "cf_purge_cache": return ok({ ok: true, purged: params.purge_everything ? "everything" : (params.files || []).length });
      case "cf_dev_mode_get": return ok({ dev_mode: false, time_remaining: 0 });
      case "cf_dev_mode_set": return ok({ ok: true, dev_mode: params.value });
      case "cf_security_level_get": return ok({ level: "medium" });
      case "cf_security_level_set": return ok({ ok: true, level: params.level });
      case "cf_r2_buckets": return ok({
        buckets: [
          { name: "project-uploads", created_at: "2026-01-15T12:00:00Z", jurisdiction: "default" },
          { name: "backups-archive", created_at: "2026-03-01T08:30:00Z", jurisdiction: "default" }
        ],
        account_id: "demo-account-123456"
      });
      case "cf_r2_create_bucket": return ok({ ok: true, name: params.name });
      case "cf_r2_delete_bucket": return ok({ ok: true });
      case "cf_r2_apply_site": return ok({ ok: true, applied_keys: ["AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_BUCKET", "AWS_ENDPOINT"] });
      case "cf_tunnels": return ok({
        tunnels: [
          { id: "tun-demo-1", name: "laravel-dev-office", status: "healthy", created_at: "2026-02-10T11:00:00Z", connections: 2 },
          { id: "tun-demo-2", name: "staging-api", status: "inactive", created_at: "2026-02-12T15:20:00Z", connections: 0 }
        ]
      });
      case "cf_tunnel_create": return ok({ ok: true, tunnel: { id: "tun-new-1", name: params.name } });
      case "cf_tunnel_token": return ok({ ok: true, token: "eyJhIjoiZGVtbyIsInQiOiJkZW1vLXRva2VuIn0=" });
      case "cf_tunnel_delete": return ok({ ok: true });
      case "cf_tunnel_config_get": return ok({
        ok: true,
        ingress: [{ hostname: "app.example.com", service: "http://127.0.0.1:8000" }, { service: "http_status:404" }],
        warp_routing: false,
      });
      case "cf_tunnel_config_set": return ok({ ok: true, ingress: params.ingress || [] });
      case "cf_zone_create": return ok({
        ok: true,
        zone: { id: "zone-new", name: params.name, status: "pending", name_servers: ["aria.ns.cloudflare.com", "noah.ns.cloudflare.com"] },
      });
      case "cf_zone_details": return ok({
        ok: true,
        zone: { id: params.zone_id, name: "example.com", status: "active", plan: "Free", type: "full", created_on: "2026-01-01T00:00:00Z", original_name_servers: ["ns1.registrar.test"] },
      });
      case "cf_zone_activation_check": return ok({ ok: true, result: { id: params.zone_id } });
      case "cf_zone_delete": return ok({ ok: true });
      case "cf_zone_settings": return ok({
        ok: true,
        settings: {
          ssl: "strict", always_use_https: "on", automatic_https_rewrites: "on", min_tls_version: "1.2",
          tls_1_3: "on", brotli: "on", http3: "on", early_hints: "on", cache_level: "aggressive",
          browser_cache_ttl: 14400, always_online: "off", hotlink_protection: "off", email_obfuscation: "on",
        },
      });
      case "cf_zone_setting_set": return ok({ ok: true, id: params.setting_id, value: params.value });
      case "cf_ssl_certs": return ok({
        ok: true,
        universal: { enabled: true, certificate_authority: "google" },
        packs: [{ id: "pack-1", type: "universal", status: "active", hosts: ["example.com", "*.example.com"], certificate_authority: "google" }],
      });
      case "cf_ssl_universal_set": return ok({ ok: true, universal: { enabled: Boolean(params.enabled) } });
      case "cf_analytics": return ok({
        ok: true,
        days: params.days || 7,
        totals: { requests: 128450, cached_requests: 109180, cache_hit_ratio: 85.0, bytes: 3420000000, cached_bytes: 2910000000, threats: 412, uniques: 18400 },
        series: [
          { date: "2026-11-07", requests: 16200, cached_requests: 13700, bytes: 420000000, threats: 48, uniques: 2400 },
          { date: "2026-11-08", requests: 18400, cached_requests: 15800, bytes: 490000000, threats: 61, uniques: 2650 },
          { date: "2026-11-09", requests: 17100, cached_requests: 14500, bytes: 450000000, threats: 52, uniques: 2510 },
          { date: "2026-11-10", requests: 19800, cached_requests: 17000, bytes: 510000000, threats: 74, uniques: 2800 },
          { date: "2026-11-11", requests: 20500, cached_requests: 17600, bytes: 560000000, threats: 66, uniques: 2950 },
          { date: "2026-11-12", requests: 18900, cached_requests: 16100, bytes: 520000000, threats: 58, uniques: 2640 },
          { date: "2026-11-13", requests: 17550, cached_requests: 14480, bytes: 470000000, threats: 53, uniques: 2450 },
        ],
      });
      case "cf_ip_rules": return ok({
        ok: true,
        rules: [{ id: "ipr-1", mode: "block", target: "ip", value: "198.51.100.42", notes: "Demo abusive scraper" }],
      });
      case "cf_ip_rule_create": return ok({ ok: true });
      case "cf_ip_rule_delete": return ok({ ok: true });
      case "cf_waf_rules": return ok({
        ok: true,
        rules: [{ id: "waf-1", description: "Block wp-login brute force", action: "block", expression: '(http.request.uri.path contains "/wp-login.php")', enabled: true }],
      });
      case "cf_waf_rule_add": return ok({ ok: true });
      case "cf_waf_rule_delete": return ok({ ok: true });
      case "cf_bot_get": return ok({ ok: true, fight_mode: true });
      case "cf_bot_set": return ok({ ok: true, fight_mode: Boolean(params.fight_mode) });
      case "cf_page_rules": return ok({
        ok: true,
        rules: [{ id: "pr-1", status: "active", targets: [{ constraint: { value: "https://www.example.com/*" } }], actions: [{ id: "forwarding_url", value: { url: "https://example.com/$1", status_code: 301 } }] }],
      });
      case "cf_page_rule_create": return ok({ ok: true });
      case "cf_page_rule_delete": return ok({ ok: true });
      case "cf_r2_domain_get": return ok({ ok: true, enabled: false, domain: `pub-demo.${params.name || "bucket"}.r2.dev` });
      case "cf_r2_domain_set": return ok({ ok: true, enabled: Boolean(params.enabled), domain: `pub-demo.${params.name || "bucket"}.r2.dev` });
      case "cf_r2_cors_get": return ok({ ok: true, rules: [{ AllowedOrigins: ["*"], AllowedMethods: ["GET", "HEAD"] }] });
      case "cf_r2_cors_set": return ok({ ok: true });
      case "cf_workers": return ok({
        ok: true,
        subdomain: "demo-edge",
        scripts: [{ id: "api-edge-proxy", url: "https://api-edge-proxy.demo-edge.workers.dev" }],
      });
      case "cf_worker_delete": return ok({ ok: true });
      case "cf_worker_routes": return ok({
        ok: true,
        routes: [{ id: "wrt-1", pattern: "api.example.com/*", script: "api-edge-proxy" }],
      });
      case "cf_worker_route_create": return ok({ ok: true });
      case "cf_worker_route_delete": return ok({ ok: true });
      case "cf_kv_namespaces": return ok({
        ok: true,
        namespaces: [{ id: "kv-demo-1", title: "LARAVEL_EDGE_FLAGS" }],
      });
      case "cf_kv_namespace_create": return ok({ ok: true });
      case "cf_kv_namespace_delete": return ok({ ok: true });
      case "cf_kv_keys": return ok({ ok: true, keys: [{ name: "feature:maintenance" }, { name: "config:rate_limit" }] });
      case "cf_kv_get": return ok({ ok: true, key: params.key, value: '{"enabled":false}' });
      case "cf_kv_put": return ok({ ok: true });
      case "cf_kv_delete": return ok({ ok: true });
      case "cf_pages_projects": return ok({
        ok: true,
        projects: [{ name: "laravel-docs-portal", subdomain: "laravel-docs-portal", domains: ["docs.example.com"], production_branch: "main", latest_status: "success" }],
      });
      case "cf_pages_deployments": return ok({
        ok: true,
        deployments: [{ id: "dep-1", short_id: "a1b2c3d4", branch: "main", environment: "production", status: "success", url: "https://a1b2c3d4.laravel-docs-portal.pages.dev", commit_message: "Update edge docs" }],
      });
      case "cf_pages_deploy": return ok({ ok: true });
      case "cf_pages_retry": return ok({ ok: true });
      case "cf_pages_rollback": return ok({ ok: true });
      case "cf_d1_list": return ok({
        ok: true,
        databases: [{ uuid: "d1-demo-1", name: "laravel-edge-cache", file_size: 262144 }],
      });
      case "cf_d1_create": return ok({ ok: true });
      case "cf_d1_delete": return ok({ ok: true });
      case "cf_d1_query": return ok({
        ok: true,
        meta: { duration: 1.8, changes: 0 },
        results: [{ name: "users", type: "table" }, { name: "sessions", type: "table" }],
      });
      case "cf_turnstile_list": return ok({
        ok: true,
        widgets: [{ name: "Laravel Auth Form", sitekey: "0x4AAAAAAA_demoSiteKey123", mode: "managed", domains: ["example.com", "localhost"] }],
      });
      case "cf_turnstile_create": return ok({ ok: true });
      case "cf_turnstile_delete": return ok({ ok: true });
      case "cf_turnstile_apply_site": return ok({ ok: true, applied: ["TURNSTILE_SITE_KEY", "TURNSTILE_SECRET_KEY"] });
      case "cf_email_rules": return ok({
        ok: true,
        routing: { enabled: true },
        rules: [{ tag: "em-1", name: "Support Forward", enabled: true, matchers: [{ value: "support@example.com" }], actions: [{ value: ["owner@gmail.com"] }] }],
      });
      case "cf_email_rule_create": return ok({ ok: true });
      case "cf_email_rule_toggle": return ok({ ok: true });
      case "cf_email_rule_delete": return ok({ ok: true });
      case "cf_browser_open": return ok({ ok: true, embedded: false, url: params.url || "https://dash.cloudflare.com" });
      case "cf_browser_nav": return ok({ ok: true });
      case "cf_browser_close": return ok({ ok: true });
      case "cf_browser_status": return ok({ ok: true, supported: false, embedded: false, active: false });
      case "gh_status": return ok({
        configured: true,
        username: "demo-dev",
        account_name: "Demo Developer",
        avatar_url: "https://avatars.githubusercontent.com/u/583231",
        email: "dev@example.com",
        scopes: ["repo", "workflow", "read:org", "admin:public_key"],
        rate_limit_remaining: 4950,
        rate_limit_total: 5000,
        total_accounts: 1
      });
      case "gh_accounts": return ok({
        ok: true,
        active_id: "demo-dev",
        accounts: [{
          account_id: "demo-dev",
          username: "demo-dev",
          account_name: "Demo Developer",
          email: "dev@example.com",
          token_preview: "ghp_****1234",
          is_active: true
        }]
      });
      case "gh_verify_token": return ok({
        valid: true,
        username: "demo-dev",
        name: "Demo Developer",
        avatar_url: "https://avatars.githubusercontent.com/u/583231",
        email: "dev@example.com",
        scopes: ["repo", "workflow", "read:org"]
      });
      case "gh_save_credentials": return ok({ ok: true });
      case "gh_disconnect": return ok({ ok: true });
      case "gh_repos": return ok({
        ok: true,
        repos: [
          {
            id: 101,
            name: "laravel-app",
            full_name: "demo-dev/laravel-app",
            private: false,
            html_url: "https://github.com/demo-dev/laravel-app",
            description: "Modern Laravel web application",
            fork: false,
            default_branch: "main",
            stargazers_count: 14,
            forks_count: 2,
            open_issues_count: 3,
            language: "PHP",
            updated_at: "2026-11-08T14:20:00Z"
          },
          {
            id: 102,
            name: "saas-api",
            full_name: "demo-dev/saas-api",
            private: true,
            html_url: "https://github.com/demo-dev/saas-api",
            description: "Private microservice backend",
            fork: false,
            default_branch: "main",
            stargazers_count: 3,
            forks_count: 0,
            open_issues_count: 1,
            language: "PHP",
            updated_at: "2026-11-09T18:10:00Z"
          }
        ]
      });
      case "gh_create_repo": return ok({ ok: true, name: params.name, full_name: `demo-dev/${params.name}`, html_url: `https://github.com/demo-dev/${params.name}` });
      case "gh_delete_repo": return ok({ ok: true });
      case "gh_clone_repo": return ok({ ok: true, destination: "/home/user/Sites/" + (params.repo_full_name || "repo").split("/").pop() });
      case "gh_pulls": return ok({
        ok: true,
        pulls: [
          {
            id: 201,
            number: 14,
            title: "Add Stripe payment webhooks",
            state: "open",
            user: "demo-dev",
            html_url: "https://github.com/demo-dev/laravel-app/pull/14",
            head: "feature/stripe-webhooks",
            base: "main",
            draft: false,
            created_at: "2026-11-09T10:00:00Z",
            comments: 2
          }
        ]
      });
      case "gh_create_pull": return ok({ ok: true, number: 15, title: params.title });
      case "gh_merge_pull": return ok({ ok: true, merged: true, message: "Pull Request successfully merged" });
      case "gh_close_pull": return ok({ ok: true });
      case "gh_issues": return ok({
        ok: true,
        issues: [
          {
            id: 301,
            number: 8,
            title: "Refactor queue worker supervisor configs",
            state: "open",
            user: "demo-dev",
            html_url: "https://github.com/demo-dev/laravel-app/issues/8",
            labels: ["enhancement"],
            comments: 1,
            created_at: "2026-11-07T12:00:00Z"
          }
        ]
      });
      case "shortcuts": {
        this.shortcutsOn = params.op === "install" ? true : params.op === "remove" ? false : !!this.shortcutsOn;
        const rows = [["open", "Open Laravel Dev", "فتح Laravel Dev", "D"], ["tinker", "Tinker", "Tinker", "T"], ["logs", "Logs", "السجلات", "G"], ["mail", "Mail", "البريد", "M"], ["database", "Database", "قواعد البيانات", "B"], ["new", "New site", "موقع جديد", "N"]];
        return ok({ ok: true, supported: true, desktop: "GNOME", installed: this.shortcutsOn, shortcuts: rows.map(([id, label, label_ar, k]) => ({ id, label, label_ar, keys: `Alt+Super+${k}`, command: `laravel-dev app --page=${id}`, installed: this.shortcutsOn, conflict: "" })) });
      }
      case "site_previews": return ok({ supported: true, previews: {} });
      case "site_preview_capture": return ok({ ok: true, image: "data:image/svg+xml," + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 300"><rect width="480" height="300" fill="#f53003"/></svg>') });
      case "gh_create_issue": return ok({ ok: true, number: 9, title: params.title });
      case "gh_close_issue": return ok({ ok: true });
      case "gh_actions": return ok({
        ok: true,
        runs: [
          {
            id: 401,
            name: "Tests & Code Style",
            head_branch: "main",
            event: "push",
            status: "completed",
            conclusion: "success",
            html_url: "https://github.com/demo-dev/laravel-app/actions/runs/401",
            created_at: "2026-11-09T18:00:00Z"
          }
        ]
      });
      case "gh_trigger_workflow": return ok({ ok: true });
      case "gh_site_git_status": return ok({ ok: true, is_git: true, clean: true, branch: "main", unpushed: 0, remote_url: "https://github.com/demo-dev/laravel-app.git" });
      case "gh_publish_site": return ok({ ok: true, full_name: `demo-dev/${params.repo_name || "project"}`, html_url: `https://github.com/demo-dev/${params.repo_name || "project"}` });
      case "gh_link_site": return ok({ ok: true, remote_url: `https://github.com/${params.repo_full_name}.git` });
      case "gh_repo_detail": return ok({
        ok: true,
        repo: {
          id: 101,
          name: params.repo || "laravel-app",
          full_name: `${params.owner || "demo-dev"}/${params.repo || "laravel-app"}`,
          owner: params.owner || "demo-dev",
          private: false,
          default_branch: "main",
          description: "Modern Laravel web application",
          language: "PHP",
          license: "MIT",
          stargazers_count: 14,
          forks_count: 2,
          open_issues_count: 3,
          html_url: `https://github.com/${params.owner || "demo-dev"}/${params.repo || "laravel-app"}`,
        }
      });
      case "gh_branches": return ok({ ok: true, branches: ["main", "develop", "feature/stripe-webhooks"] });
      case "gh_tags": return ok({ ok: true, tags: [{ name: "v1.2.0", sha: "a1b2c3d" }] });
      case "gh_languages": return ok({ ok: true, breakdown: [{ name: "PHP", bytes: 42000, pct: 74.2 }, { name: "Blade", bytes: 9500, pct: 16.8 }, { name: "JavaScript", bytes: 5100, pct: 9.0 }] });
      case "gh_star_status": return ok({ ok: true, starred: false });
      case "gh_star_toggle": return ok({ ok: true, starred: !params.starred });
      case "gh_fork": return ok({ ok: true, repo: { full_name: `demo-dev/${params.repo || "fork"}` } });
      case "gh_contents":
        if (params.path) {
          return ok({
            ok: true, kind: "file", name: params.path.split("/").pop(), path: params.path,
            sha: "demo1234", size: 220, is_binary: false, is_markdown: params.path.endsWith(".md"),
            content: params.path.endsWith(".md") ? "# Demo File\nPreview inside Laravel Dev." : "<?php\n\necho 'Laravel Dev GitHub Workspace';\n",
          });
        }
        return ok({
          ok: true, kind: "dir", path: "",
          entries: [
            { name: "app", path: "app", type: "dir", size: 0 },
            { name: "routes", path: "routes", type: "dir", size: 0 },
            { name: "composer.json", path: "composer.json", type: "file", size: 1420 },
            { name: "README.md", path: "README.md", type: "file", size: 640 },
          ],
        });
      case "gh_readme": return ok({ ok: true, name: "README.md", path: "README.md", content: "# Laravel Demo App", html: '<h1>Laravel Demo App</h1><p>Browsed natively inside Laravel Dev.</p><p><img src="docs/logo.svg" alt="Logo" width="96"></p>' });
      case "gh_image": return ok({ ok: true, path: params.path, mime: "image/svg+xml", data_uri: "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 96 96'%3E%3Crect width='96' height='96' rx='20' fill='%23ff2d20'/%3E%3C/svg%3E" });
      case "gh_tree": return ok({ ok: true, tree: [{ path: "app", type: "tree" }, { path: "app/Models/User.php", type: "blob" }, { path: "routes/web.php", type: "blob" }, { path: "README.md", type: "blob" }] });
      case "gh_markdown": return ok({ ok: true, html: `<p>${params.text || ""}</p>` });
      case "gh_file_save": return ok({ ok: true, path: params.path, sha: "newsha" });
      case "gh_file_delete": return ok({ ok: true });
      case "gh_commits": return ok({ ok: true, commits: [{ sha: "9f8e7d6c5b4a", short_sha: "9f8e7d6", headline: "feat: wire native GitHub code browser", author_name: "demo-dev", date: "2026-11-12T10:00:00Z" }] });
      case "gh_commit_detail": return ok({ ok: true, commit: { sha: params.sha, headline: "feat: wire native GitHub code browser", author_name: "demo-dev", stats: { additions: 12, deletions: 2 }, files: [{ filename: "routes/web.php", status: "modified", additions: 4, deletions: 1, patch: "@@ -1,3 +1,5 @@\n Route::get('/', fn () => view('welcome'));\n+Route::get('/health', fn () => ['ok' => true]);" }] } });
      case "gh_compare": return ok({ ok: true, status: "ahead", ahead_by: 2, behind_by: 0, total_commits: 2, commits: [], files: [{ filename: "app/Services/Stripe.php", status: "added", additions: 18, deletions: 0, patch: "@@ -0,0 +1,2 @@\n+<?php\n+// Stripe webhook handler" }] });
      case "gh_releases": return ok({ ok: true, releases: [{ id: 1, tag_name: "v1.2.0", name: "v1.2.0 — Stripe Webhooks", body: "- Added webhook endpoint", draft: false, prerelease: false, assets: [] }] });
      case "gh_create_release": return ok({ ok: true, id: 2, tag_name: params.tag_name });
      case "gh_delete_release": return ok({ ok: true });
      case "gh_repo_update": return ok({ ok: true });
      case "gh_webhooks": return ok({ ok: true, hooks: [{ id: 1, url: "https://example.test/hooks/gh", events: ["push"] }] });
      case "gh_webhook_create": return ok({ ok: true, id: 2 });
      case "gh_webhook_delete": return ok({ ok: true });
      case "gh_deploy_keys": return ok({ ok: true, keys: [] });
      case "gh_delete_deploy_key": return ok({ ok: true });
      case "gh_collaborators": return ok({ ok: true, collaborators: [{ login: "demo-dev", role_name: "admin" }] });
      case "gh_security_alerts": return ok({ ok: true, alerts: [] });
      case "gh_pull_detail": return ok({ ok: true, pull: { number: params.pull_number || 14, title: "Add Stripe payment webhooks", body: "Implements webhook signature verification.", state: "open", merged: false, mergeable_state: "clean", user: "demo-dev", head: "feature/stripe-webhooks", head_sha: "abc123", base: "main", additions: 24, deletions: 4, changed_files: 1, created_at: "2026-11-09T10:00:00Z" } });
      case "gh_pull_commits": return ok({ ok: true, commits: [{ sha: "abc1234", short_sha: "abc1234", headline: "Add webhook controller", author_name: "demo-dev", date: "2026-11-09T10:00:00Z" }] });
      case "gh_pull_files": return ok({ ok: true, files: [{ filename: "app/Http/Controllers/WebhookController.php", status: "added", additions: 24, deletions: 0, patch: "@@ -0,0 +1,3 @@\n+<?php\n+class WebhookController {}" }] });
      case "gh_pull_reviews": return ok({ ok: true, reviews: [{ id: 1, user: "reviewer", state: "APPROVED", body: "Looks clean!" }] });
      case "gh_pull_review_create": return ok({ ok: true, id: 2, state: params.event });
      case "gh_pull_update_branch": return ok({ ok: true });
      case "gh_check_runs": return ok({ ok: true, check_runs: [{ name: "PHPUnit CI", app_name: "GitHub Actions", status: "completed", conclusion: "success" }] });
      case "gh_issue_detail": return ok({ ok: true, issue: { number: params.issue_number || 8, title: "Refactor queue worker supervisor configs", body: "Move supervisor config templates into Horizon preset.", state: "open", user: "demo-dev", comments: 1, labels: [{ name: "enhancement" }], created_at: "2026-11-07T12:00:00Z" } });
      case "gh_issue_comments": return ok({ ok: true, comments: [{ id: 1, user: "demo-dev", body: "Working on this in the next sprint.", created_at: "2026-11-08T09:00:00Z" }] });
      case "gh_issue_comment_create": return ok({ ok: true, comment: { id: 2, user: "demo-dev", body: params.body } });
      case "gh_workflow_jobs": return ok({ ok: true, jobs: [{ id: 501, name: "phpunit", status: "completed", conclusion: "success", steps: [{ number: 1, name: "Checkout", status: "completed", conclusion: "success" }, { number: 2, name: "Run tests", status: "completed", conclusion: "success" }] }] });
      case "gh_job_logs": return ok({ ok: true, text: "2026-11-09T18:00:05Z Checkout complete\n2026-11-09T18:00:12Z OK (42 tests, 118 assertions)\n", truncated: false });
      case "gh_workflow_rerun": return ok({ ok: true });
      case "gh_workflow_cancel": return ok({ ok: true });
      case "gh_run_artifacts": return ok({ ok: true, artifacts: [] });
      case "gh_notifications": return ok({ ok: true, notifications: [{ id: "notif-1", unread: true, reason: "review_requested", subject_type: "PullRequest", subject_number: 14, subject_title: "Add Stripe payment webhooks", repo_full_name: "demo-dev/laravel-app", updated_at: "2026-11-09T12:00:00Z" }] });
      case "gh_notification_read": return ok({ ok: true });
      case "gh_notifications_read_all": return ok({ ok: true });
      case "gh_orgs": return ok({ ok: true, orgs: [{ id: 1, login: "laravel-community", description: "Demo Organization" }] });
      case "gh_org_repos": return ok({ ok: true, repos: [{ name: "starter-kit", full_name: "laravel-community/starter-kit", description: "Shared org starter" }] });
      case "gh_org_members": return ok({ ok: true, members: [{ login: "demo-dev", type: "User" }] });
      case "gh_search": return ok({ ok: true, kind: params.kind || "repositories", total_count: 1, items: [{ name: "laravel", full_name: "laravel/laravel", description: "Laravel framework starter", language: "PHP", stargazers_count: 78000, forks_count: 24000 }] });
      case "gh_gists": return ok({ ok: true, gists: [{ id: "gist-demo-1", description: "Nginx FastCGI snippet", public: false, files: ["laravel.conf"] }] });
      case "gh_gist_detail": return ok({ ok: true, gist: { id: "gist-demo-1", description: "Nginx FastCGI snippet", public: false, files: { "laravel.conf": { filename: "laravel.conf", language: "Nginx", size: 64, content: "try_files $uri $uri/ /index.php?$query_string;" } } } });
      case "gh_gist_create": return ok({ ok: true, id: "gist-new-1" });
      case "gh_profile": return ok({ ok: true, user: { login: "demo-dev", name: "Demo Developer", bio: "Building with Laravel Dev", followers: 120, following: 18, public_repos: 12, public_gists: 4 } });
      case "gh_starred": return ok({ ok: true, repos: [{ full_name: "laravel/framework", language: "PHP", stargazers_count: 32000 }] });
      case "gh_events": return ok({ ok: true, events: [{ id: "ev1", actor: "demo-dev", summary: "pushed 2 commit(s) to main", repo_name: "demo-dev/laravel-app", created_at: "2026-11-09T18:00:00Z" }] });
      case "gh_ssh_keys": return ok({ ok: true, keys: [{ id: 1, title: "Workstation ed25519" }] });
      case "gh_browser_open": return ok({ ok: true, embedded: false, url: params.url || "https://github.com" });
      case "gh_browser_nav": return ok({ ok: true });
      case "gh_browser_close": return ok({ ok: true });
      case "gh_browser_status": return ok({ ok: true, supported: false, embedded: false, active: false });
      case "gh_contributors": return ok({ ok: true, contributors: [{ login: "demo-dev", contributions: 48, avatar_url: "" }] });
      case "gh_labels": return ok({ ok: true, labels: [{ name: "bug", color: "d73a4a" }, { name: "enhancement", color: "a2eeef" }] });
      case "gh_issue_update": return ok({ ok: true });
      case "gh_workflows": return ok({ ok: true, workflows: [{ id: 1, name: "Tests & Code Style", path: ".github/workflows/ci.yml", state: "active" }] });
      case "gh_add_deploy_key": return ok({ ok: true, key: { id: 99, title: params.title || "Deploy Key", read_only: true } });
      case "gh_gist_update": return ok({ ok: true });
      case "sites_uptime": return ok({ ok: true, uptime: { shop: { up: true, status: 200, latency_ms: 14 }, api: { up: true, status: 200, latency_ms: 9 } } });
      case "vault_status": return ok({ enabled: false, unlocked: true, available: true });
      case "cloud_link": return ok({ ok: true, app_name: params.app_name || "demo-app", environment: params.environment || "production", url: `https://${params.app_name || "demo-app"}.laravel.cloud`, cli_linked: false });
      case "tinkerwell_open": return ok({ ok: true, url: `tinkerwell://?project=/home/you/Sites/${params.name || "shop"}` });
      case "vite_ensure": return ok({ ok: true, running: true, pid: 6140, port: 5173 });
      case "vite_touch": return ok({ ok: true });
      case "studio_voice_transcribe": return ok({ ok: true, text: "Create a controller for invoices" });
      case "tests_run": return ok({
        ok: true,
        total: 3,
        passed: 2,
        failed: 1,
        errors: 0,
        time: 0.24,
        raw_output: "PHPUnit 10.5.45 by Sebastian Bergmann and contributors.\n..F   3 / 3 (100%)\nTime: 0.24s, Memory: 18.00 MB\nThere was 1 failure:\n1) Tests\\Feature\\ExampleTest::test_the_application_returns_a_successful_response\nFailed asserting that 404 is 200.",
        cases: [
          { name: "test_basic_test", class: "Tests\\Unit\\ExampleTest", file: "/home/you/Sites/shop/tests/Unit/ExampleTest.php", line: "15", time: 0.04, status: "passed", message: "" },
          { name: "test_database_connection", class: "Tests\\Unit\\DbTest", file: "/home/you/Sites/shop/tests/Unit/DbTest.php", line: "20", time: 0.08, status: "passed", message: "" },
          { name: "test_the_application_returns_a_successful_response", class: "Tests\\Feature\\ExampleTest", file: "/home/you/Sites/shop/tests/Feature/ExampleTest.php", line: "19", time: 0.12, status: "failed", message: "Failed asserting that 404 is 200." },
        ]
      });
      case "package_audit": return ok({
        ok: true,
        has_composer: true,
        has_npm: true,
        composer_advisories: [
          { package: "guzzlehttp/psr7", title: "Improper header parsing", cve: "CVE-2023-29197", link: "https://github.com/advisories/GHSA-wxmh-65f7-jcvw", affected: "<1.9.1", severity: "high" }
        ],
        composer_outdated: [
          { name: "laravel/framework", version: "v12.2.0", latest: "v12.3.0", status: "semver-safe-update", description: "The Laravel Framework." },
          { name: "monolog/monolog", version: "3.7.0", latest: "3.8.1", status: "semver-safe-update", description: "Sends your logs to files, sockets, etc." }
        ],
        npm_vulnerabilities: 0,
        npm_advisories: []
      });
      case "supervisor_programs": return ok([
        { name: "worker", tag: `laravel-dev-${params.name}`, command: "php artisan queue:work --queue=default", numprocs: 1, status: "running", is_worker: true, log: `laravel-dev-${params.name}.log` },
        { name: "schedule", tag: `laravel-dev-${params.name}-schedule`, command: "php artisan schedule:work", numprocs: 1, status: "running", is_worker: false, log: `laravel-dev-${params.name}-schedule.log` },
      ]);
      case "supervisor_program_log": return ok({ exists: true, text: "2026-10-23 00:05:00 Running ['artisan' inspire] ........ 15ms DONE\n" });
      case "git_info": return ok({
        is_git: true,
        branch: "main",
        branches: ["main", "develop", "feature/auth", "origin/main"],
        files: [
          { status: "M", file: "app/Http/Controllers/UserController.php" },
          { status: "A", file: "routes/api_v2.php" },
          { status: "??", file: ".env.backup" }
        ],
        stashes: ["stash@{0}: WIP on main: 7a8b9c Fix user auth"]
      });
      case "git_diff": return ok({
        diff: "--- a/app/Http/Controllers/UserController.php\n+++ b/app/Http/Controllers/UserController.php\n@@ -15,4 +15,6 @@\n-    return response()->json($user);\n+    $user->updateLastLogin();\n+    return response()->json(['user' => $user, 'token' => $token]);\n"
      });
      case "backup_schedule_get": return ok({
        enabled: true,
        frequency: "daily",
        retention: 5,
        type: "full",
        remote: "",
        last_run: "2026-10-23 02:00",
        last_status: "ok",
        last_log: "Snapshot created: backup_full_20261023_020000.tar.gz (42.5 MB) in 420ms\n"
      });
      case "backup_schedule_set": return ok({ ok: true, message: "Backup schedule updated" });
      case "backup_prune": return ok({ ok: true, kept: params.keep || 5, deleted: 1, deleted_files: ["old_backup.tar.gz"] });
      case "version_check": return ok({ checked_at: Date.now() / 1000, current_version: "1.0.1", latest_version: "1.0.1", has_update: false });
      case "env_read": return ok({
        exists: true,
        content: `APP_NAME=Laravel\nAPP_ENV=local\nAPP_KEY=base64:demoKey1234567890=\nAPP_DEBUG=true\nAPP_URL=http://${params.name || 'shop'}.test\n\nLOG_CHANNEL=stack\n\nDB_CONNECTION=mysql\nDB_HOST=127.0.0.1\nDB_PORT=3306\nDB_DATABASE=shop\nDB_USERNAME=root\nDB_PASSWORD=\n\nCACHE_DRIVER=file\nQUEUE_CONNECTION=database\n`,
        variables: [
          { key: "APP_NAME", value: "Laravel" },
          { key: "APP_ENV", value: "local" },
          { key: "APP_KEY", value: "base64:demoKey1234567890=" },
          { key: "APP_DEBUG", value: "true" },
          { key: "APP_URL", value: `http://${params.name || 'shop'}.test` },
          { key: "DB_CONNECTION", value: "mysql" },
          { key: "DB_DATABASE", value: "shop" }
        ].map((v) => ({ ...v, secret: v.key === "APP_KEY" })),
        file: params.file || ".env",
        files: [".env", ".env.testing"],
        missing: [{ key: "MAIL_MAILER", value: "smtp" }],
        hash: "demo",
        scope: `local:/home/you/Sites/${params.name || "shop"}`,
        type: "laravel",
        config_cached: false,
        running: true,
      });
      case "env_save": return this.handle(id, "env_read", params);
      case "backup_list": {
        const ago = (h) => new Date(Date.now() - h * 3600e3).toISOString().slice(0, 16).replace("T", " ");
        return ok([
          { filename: "shop_20261023_020000_full.tar.gz", size_human: "42.5 MB", type: "full", created_at: ago(12) },
          { filename: "shop_20261022_020000_db.sql.gz", size_human: "3.0 MB", type: "db", created_at: ago(36) },
        ]);
      }
      case "backup_estimate": return ok({ db_human: "3.1 MB", storage_human: "39 MB", total_human: "42 MB" });
      case "site_routes": return ok({ ok: true, routes: [
        { method: "GET|HEAD", uri: "/", name: "home", action: "Closure", middleware: ["web"] },
        { method: "GET|HEAD", uri: "orders", name: "orders.index", action: "App\\Http\\Controllers\\OrderController@index", middleware: ["web", "auth"] },
        { method: "POST", uri: "orders", name: "orders.store", action: "App\\Http\\Controllers\\OrderController@store", middleware: ["web", "auth"] },
        { method: "GET|HEAD", uri: "orders/{order}", name: "orders.show", action: "App\\Http\\Controllers\\OrderController@show", middleware: ["web", "auth"] },
        { method: "DELETE", uri: "orders/{order}", name: "orders.destroy", action: "App\\Http\\Controllers\\OrderController@destroy", middleware: ["web", "auth"] },
        { method: "GET|HEAD", uri: "api/products", name: "", action: "App\\Http\\Controllers\\Api\\ProductController@index", middleware: ["api"] },
      ] });
      case "models_list": return ok({ ok: true, models: ["App\\Models\\Order", "App\\Models\\Product", "App\\Models\\User"] });
      case "translations_list": return ok({
        ok: true, lang_dir: "lang", locales: ["ar", "en"], total_keys: 4, missing_keys_count: 1,
        rows: [
          { key: "orders.title", source: "php", values: { ar: "الطلبات", en: "Orders" }, files: { ar: "ar/orders.php", en: "en/orders.php" }, missing: false },
          { key: "orders.empty", source: "php", values: { ar: null, en: "No orders yet" }, files: { en: "en/orders.php" }, missing: true },
          { key: "Welcome back", source: "json", values: { ar: "مرحباً بعودتك", en: "Welcome back" }, missing: false },
          { key: "Sign out", source: "json", values: { ar: "تسجيل الخروج", en: "Sign out" }, missing: false },
        ],
      });
      case "translation_save": return ok({ ok: true });
      case "servers": return ok({
        servers: [
          { id: "srv-prod-1", name: "Production Web 01", host: "198.51.100.10", user: "deploy", port: "22", key: "~/.ssh/id_ed25519", auth_mode: "key", php: "8.4", connected: false },
          { id: "srv-staging", name: "Staging Server", host: "198.51.100.25", user: "forge", port: "22", key: "", auth_mode: "auto", php: "8.3", connected: false }
        ],
        ssh_hosts: ["prod-alias"],
        mux: true
      });
      case "ssh_environment": return ok({
        local_user: "dynamite",
        keys: [
          { path: "/home/dynamite/.ssh/id_ed25519", name: "id_ed25519", type: "ed25519", has_pub: true },
          { path: "/home/dynamite/.ssh/id_rsa", name: "id_rsa", type: "rsa", has_pub: true }
        ],
        config_hosts: [
          { alias: "prod-alias", hostname: "198.51.100.10", user: "deploy", port: "22", identityfile: "/home/dynamite/.ssh/id_ed25519", saved: false }
        ],
        agent_active: true,
        agent_keys: ["256 SHA256:demo id_ed25519 (ED25519)"]
      });
      case "server_test": return ok({ ok: true, ms: 42, auth_mode: params?.auth_mode || "auto", resolved_user: params?.user || "dynamite" });
      case "backups_list": return ok([
        { filename: "shop_20261023_020000_full.tar.gz", size: 44564480, size_formatted: "42.5 MB", type: "full", created: Date.now() / 1000 - 3600 * 12 },
        { filename: "shop_20261022_020000_db.sql.gz", size: 3145728, size_formatted: "3.0 MB", type: "db", created: Date.now() / 1000 - 3600 * 36 }
      ]);
      case "checkpoint_list": return ok({ ok: true, checkpoints: [
        { id: "cp_demo_1", timestamp: Date.now() / 1000 - 3600, created_at: "2026-10-24 19:30:00", note: "Before auth migration", git_branch: "main", git_commit: "a8f3b21", has_db: true, has_env: true, has_storage: true, total_size: 4194304 },
        { id: "cp_demo_2", timestamp: Date.now() / 1000 - 86400, created_at: "2026-10-23 15:00:00", note: "Initial setup checkpoint", git_branch: "main", git_commit: "91b8f42", has_db: true, has_env: true, has_storage: false, total_size: 2097152 }
      ] });
      case "checkpoint_create": return ok({ ok: true, checkpoint: { id: "cp_new", timestamp: Date.now() / 1000, created_at: "Just now", note: params.note || "Manual Checkpoint", total_size: 3145728, has_db: true, has_env: true } });
      case "checkpoint_restore": return ok({ ok: true, message: "Checkpoint restored successfully" });
      case "checkpoint_delete": return ok({ ok: true });
      case "cache_list": return ok({
        ok: true,
        driver: "redis",
        total: 3,
        keys: [
          { key: "framework:cache:user_982", ttl: 342, type: "string", size: 512, preview: '{"id":982,"name":"Ahmed Al-Ali","role":"admin"}' },
          { key: "settings:general", ttl: -1, type: "hash", size: 1024, preview: '{"site_name":"DevShop","theme":"dark"}' },
          { key: "session:token_expired", ttl: 0, type: "string", size: 64, preview: "expired_token_data" }
        ]
      });
      case "cache_get": return ok({
        ok: true,
        key: params.key || "framework:cache:user_982",
        ttl: 342,
        raw: '{"id":982,"name":"Ahmed Al-Ali","role":"admin","permissions":["superadmin","view_dashboard","manage_users"]}',
        value: { id: 982, name: "Ahmed Al-Ali", role: "admin", permissions: ["superadmin", "view_dashboard", "manage_users"] }
      });
      case "cache_delete": return ok({ ok: true, message: "Cache key deleted" });
      case "cache_flush": return ok({ ok: true, message: "Cache flushed successfully" });
      case "domains_get": return ok({
        ok: true,
        name: params.name || "shop",
        primary_domain: `${params.name || "shop"}.test`,
        aliases: [`api.${params.name || "shop"}.test`, `admin.${params.name || "shop"}.test`],
        wildcard: true,
        ssl: true
      });
      case "domains_update": return ok({ ok: true, message: "Domains and Nginx configuration updated successfully" });
      case "site_resources": return ok({
        ok: true,
        name: params.name || "shop",
        process_count: 2,
        cpu_percent: 1.4,
        memory_mb: 52.8,
        runaway: false,
        runaway_process: null,
        processes: [
          { pid: 4812, cpu: 1.2, memory_mb: 34.0, command: "php artisan queue:work" },
          { pid: 4910, cpu: 0.2, memory_mb: 18.8, command: "npm run dev" }
        ]
      });
      case "site_kill_process": return ok({ ok: true, message: "Process terminated" });
      case "palette_search": return ok({
        ok: true,
        query: params.query || "",
        items: [
          { id: "p1", title: "Open Project: shop", subtitle: "shop.test · Laravel · ~/Sites/shop", category: "projects", icon: "folder", action: "open_site", params: { name: "shop" } },
          { id: "p2", title: "php artisan migrate", subtitle: "Run database migrations (shop)", category: "artisan", icon: "database", action: "artisan_run", params: { name: "shop", command: "migrate" } },
          { id: "p3", title: "php artisan cache:clear", subtitle: "Flush application cache store (shop)", category: "artisan", icon: "trash", action: "artisan_run", params: { name: "shop", command: "cache:clear" } },
          { id: "p4", title: "Open Database Studio", subtitle: "SQL query runner and schema inspector", category: "navigation", icon: "database", action: "nav", params: { view: "database" } },
          { id: "p5", title: "Restart Nginx Web Server", subtitle: "Reload web server configuration", category: "system", icon: "refresh", action: "service_action", params: { service: "nginx", operation: "restart" } },
        ]
      });
      case "vite_status": return ok({
        ok: true,
        has_frontend: true,
        running: false,
        pid: null,
        port: 5173,
        logs: [
          "> dev",
          "> vite",
          "",
          "  VITE v5.4.2  ready in 240 ms",
          "",
          "  ➜  Local:   http://localhost:5173/",
          "  ➜  Network: use --host to expose",
          "  ➜  press h + enter to show help"
        ]
      });
      case "vite_start": return ok({ ok: true, running: true, pid: 6140, port: 5173 });
      case "vite_stop": return ok({ ok: true, message: "Watcher stopped" });
      case "notifications_list": return ok({
        ok: true,
        count: 2,
        notifications: [
          { name: "OrderShippedNotification", channels: ["mail", "sms", "database"], relative_path: "app/Notifications/OrderShippedNotification.php" },
          { name: "ServerAlertNotification", channels: ["slack", "mail", "database"], relative_path: "app/Notifications/ServerAlertNotification.php" }
        ]
      });
      case "notification_preview": return ok({
        ok: true,
        channel: params.channel || "mail",
        name: params.class_name || "OrderShippedNotification",
        subject: "Your order #8291 has been shipped!",
        from: "orders@shop.test",
        to: "customer@example.com",
        sender: "SHOP-AUTH",
        message: "Your order #8291 has shipped via DHL Express. Tracking number: 984210982",
        segments: 1,
        character_count: 75,
        title: ":package: Order Dispatched",
        text: "Order #8291 has been handed to the courier service.",
        html: "<div style='padding:20px;font-family:sans-serif'><h2>Order Shipped!</h2><p>Your order #8291 is on its way.</p></div>",
        id: "d9e84b21-4821-4819-bf91-a8391823901a",
        type: "App\\Notifications\\OrderShippedNotification",
        notifiable_type: "App\\Models\\User",
        notifiable_id: 1,
        created_at: "2 minutes ago",
        data: { order_id: 8291, tracking: "984210982", carrier: "DHL Express" }
      });
      case "http_mocks_list": return ok({
        ok: true,
        count: 1,
        rules: [
          { id: "rule_1", url_pattern: "https://api.openai.com/v1/*", method: "POST", status: 200, response: { choices: [{ message: { content: "Mocked AI Response" } }] }, enabled: true }
        ],
        profiler_installed: true,
      });
      case "http_mocks_save": return ok({ ok: true, count: (params.rules || []).length });
      case "http_mock_test": return ok({ ok: true, matched: true, result: { status: 200 } });
      case "http_outgoing_logs": return ok({
        ok: true,
        count: 2,
        calls: [
          { id: "call_1", method: "POST", url: "https://api.openai.com/v1/chat/completions", status: 200, duration_ms: 42.1, mocked: true, rule_id: "rule_1", from: "POST /chat" },
          { id: "call_2", method: "GET", url: "https://api.stripe.com/v1/charges/ch_test_984", status: 200, duration_ms: 315.6, mocked: false, from: "GET /orders/984" }
        ]
      });
      case "media_list": return ok({
        ok: true,
        total_files: 3,
        total_size: 1485760,
        total_size_formatted: "1.4 MB",
        symlink: { linked: true, status: "ok", target: "storage/app/public" },
        files: [
          { filename: "avatar_1.png", relative_path: "avatars/avatar_1.png", storage_url: "/storage/avatars/avatar_1.png", size: 348160, size_formatted: "340 KB", mime_type: "image/png", type: "image", width: 512, height: 512, modified_at: Date.now() / 1000 - 3600 },
          { filename: "banner_hero.webp", relative_path: "banners/banner_hero.webp", storage_url: "/storage/banners/banner_hero.webp", size: 1048576, size_formatted: "1.0 MB", mime_type: "image/webp", type: "image", width: 1920, height: 1080, modified_at: Date.now() / 1000 - 7200 },
          { filename: "terms_and_conditions.pdf", relative_path: "docs/terms_and_conditions.pdf", storage_url: "/storage/docs/terms_and_conditions.pdf", size: 89024, size_formatted: "87 KB", mime_type: "application/pdf", type: "document", width: null, height: null, modified_at: Date.now() / 1000 - 86400 }
        ]
      });
      case "media_delete": return ok({ ok: true, message: "File deleted" });
      case "media_fix_symlink": return ok({ ok: true, message: "Symlink repaired" });
      case "dumps_status": return ok({ running: true, site_active: true, sites_count: 1, config_cached: false });
      case "dumps_list": return ok([]);
      case "perf_status": return ok({ nginx_available: true, profiler_installed: true, profiler_active: true });
      case "perf_telescope": return ok({
        ok: true,
        site: params.name || "shop",
        category: params.category || "requests",
        framework: "Laravel",
        summary: {
          total_requests: 84,
          avg_duration_ms: 54.3,
          p50_ms: 38.2,
          p95_ms: 184.2,
          p99_ms: 420.0,
          error_count: 2,
          error_rate: 2.4,
          total_queries: 42,
          n_plus_one_count: 1,
          framework: "Laravel"
        },
        requests: [
          {
            id: "req-demo-1",
            time: Date.now() / 1000 - 120,
            method: "GET",
            uri: "/products",
            route: "products.index",
            action: "App\\Http\\Controllers\\ProductController@index",
            status: 200,
            duration_ms: 82.5,
            upstream_time_ms: 68.3,
            memory_peak_mb: 18.4,
            query_count: 18,
            query_time_ms: 42.1,
            n_plus_one_count: 1,
            queries: [
              { sql: "select * from `categories` where `id` = ?", time_ms: 2.1, connection: "mysql", file: "app/Http/Controllers/ProductController.php", line: 42, bindings: [1] },
              { sql: "select * from `products` where `active` = 1 order by `id` desc limit 20", time_ms: 14.2, connection: "mysql", file: "app/Http/Controllers/ProductController.php", line: 36, bindings: [] }
            ],
            timeline: [
              { name: "Framework Boot", type: "boot", start_ms: 0.0, duration_ms: 14.2, percentage: 17.2 },
              { name: "Database (18 queries)", type: "database", start_ms: 14.2, duration_ms: 42.1, percentage: 51.0 },
              { name: "Application", type: "app", start_ms: 56.3, duration_ms: 26.2, percentage: 31.8 }
            ]
          },
          {
            id: "req-demo-2",
            time: Date.now() / 1000 - 240,
            method: "POST",
            uri: "/api/cart/add",
            status: 200,
            duration_ms: 34.2,
            upstream_time_ms: 30.1,
            query_count: 4,
            query_time_ms: 8.5,
            n_plus_one_count: 0,
            queries: []
          },
          {
            id: "req-demo-3",
            time: Date.now() / 1000 - 360,
            method: "GET",
            uri: "/api/v1/faulty",
            status: 500,
            duration_ms: 95.4,
            upstream_time_ms: 92.0,
            query_count: 2,
            query_time_ms: 4.1,
            n_plus_one_count: 0,
            queries: []
          }
        ],
        queries: [
          {
            sql: "select * from `categories` where `id` = ?",
            normalized: "select * from `categories` where `id` = ?",
            bindings: [1],
            count: 12,
            total_time_ms: 24.5,
            avg_time_ms: 2.04,
            slow: false,
            connection: "mysql",
            caller: "app/Http/Controllers/ProductController.php:42",
            file: "app/Http/Controllers/ProductController.php",
            line: 42,
            is_n_plus_one: true,
            recent_requests: ["/products"],
            query_type: "SELECT",
            min_time_ms: 1.8, max_time_ms: 2.2, p95_time_ms: 2.2, request_count: 1,
            callers: [{ file: "app/Http/Controllers/ProductController.php", line: 42, count: 12 }],
            executions: [101, 102, 103, 104, 105].map((id, i) => ({
              time_ms: 1.8 + i / 10, bindings: [id], interpolated_sql: `select * from \`categories\` where \`id\` = ${id}`,
              file: "app/Http/Controllers/ProductController.php", line: 42,
              request_id: "req-demo-1", request: "GET /products", request_time: Date.now() / 1000 - 120, start_ms: 20 + i * 2.5,
            })),
          },
          {
            sql: "select count(*) as aggregate from `orders` where `status` = 'pending'",
            normalized: "select count(*) as aggregate from `orders` where `status` = ?",
            bindings: [],
            count: 3,
            total_time_ms: 112.4,
            avg_time_ms: 37.47,
            slow: true,
            connection: "mysql",
            caller: "app/Http/Controllers/ProductController.php:28",
            file: "app/Http/Controllers/ProductController.php",
            line: 28,
            is_n_plus_one: false,
            recent_requests: ["/products", "/admin/analytics"]
          }
        ]
      });
      case "perf_nginx": return ok({
        ok: true,
        exists: true,
        summary: {
          total: 84,
          p50: 38.2,
          p90: 115.4,
          p95: 184.2,
          p99: 420.0,
          avg: 54.3,
          error_count: 2,
          error_rate: 2.4,
          status_counts: { 200: 78, 302: 4, 404: 1, 500: 1 },
          slowest_paths: [
            { path: "/api/orders/export", count: 3, avg_ms: 380.5, max_ms: 420.0 },
            { path: "/checkout/process", count: 8, avg_ms: 210.2, max_ms: 260.4 },
            { path: "/admin/analytics", count: 5, avg_ms: 185.0, max_ms: 215.1 },
            { path: "/products", count: 28, avg_ms: 45.2, max_ms: 98.4 },
            { path: "/login", count: 12, avg_ms: 32.1, max_ms: 64.0 }
          ]
        },
        requests: [
          { time: "2026-10-23T14:40:12+03:00", method: "GET", uri: "/api/orders/export?format=csv", path: "/api/orders/export", status: 200, bytes: 48920, duration_ms: 420.0, upstream_time: "0.418", ip: "127.0.0.1" },
          { time: "2026-10-23T14:39:55+03:00", method: "POST", uri: "/checkout/process", path: "/checkout/process", status: 200, bytes: 1420, duration_ms: 210.2, upstream_time: "0.208", ip: "127.0.0.1" },
          { time: "2026-10-23T14:38:10+03:00", method: "GET", uri: "/products?category=electronics", path: "/products", status: 200, bytes: 18450, duration_ms: 45.2, upstream_time: "0.043", ip: "127.0.0.1" },
          { time: "2026-10-23T14:37:04+03:00", method: "GET", uri: "/legacy-page", path: "/legacy-page", status: 404, bytes: 340, duration_ms: 12.1, upstream_time: "0.011", ip: "127.0.0.1" },
          { time: "2026-10-23T14:35:22+03:00", method: "GET", uri: "/api/v1/faulty", path: "/api/v1/faulty", status: 500, bytes: 840, duration_ms: 95.4, upstream_time: "0.094", ip: "127.0.0.1" }
        ]
      });
      case "perf_requests": return ok({
        ok: true,
        site: params.name || "shop",
        total: 2,
        avg_duration_ms: 58.4,
        avg_queries: 14,
        avg_memory_mb: 16.5,
        n_plus_one_total: 1,
        requests: [
          {
            id: "req-demo-1",
            time: Date.now() / 1000 - 120,
            method: "GET",
            uri: "/products",
            route: "products.index",
            action: "App\\Http\\Controllers\\ProductController@index",
            status: 200,
            duration_ms: 82.5,
            boot_ms: 14.2,
            memory_peak_mb: 18.4,
            query_count: 18,
            query_time_ms: 42.1,
            n_plus_one_count: 1,
            insights: {
              n_plus_one: [
                {
                  pattern: "select * from `categories` where `id` = ?",
                  count: 12,
                  total_time_ms: 24.5,
                  caller: "app/Http/Controllers/ProductController.php:42",
                  file: "app/Http/Controllers/ProductController.php",
                  line: 42,
                  suggestion: "Possible N+1 query. Consider eager loading relationships with ->with('categories')."
                }
              ],
              duplicates: [],
              slow_queries: [
                {
                  sql: "select count(*) as aggregate from `orders` where `status` = 'pending'",
                  time_ms: 112.4,
                  connection: "mysql",
                  caller: "app/Http/Controllers/ProductController.php:28",
                  file: "app/Http/Controllers/ProductController.php",
                  line: 28
                }
              ]
            },
            timeline: [
              { name: "Framework Boot", type: "boot", start_ms: 0.0, duration_ms: 14.2, percentage: 17.2 },
              { name: "Database (18 queries)", type: "database", start_ms: 14.2, duration_ms: 42.1, percentage: 51.0 },
              { name: "Application (ProductController@index)", type: "app", start_ms: 56.3, duration_ms: 26.2, percentage: 31.8 }
            ]
          },
          {
            id: "req-demo-2",
            time: Date.now() / 1000 - 300,
            method: "POST",
            uri: "/api/cart/add",
            route: "cart.add",
            action: "App\\Http\\Controllers\\CartController@add",
            status: 200,
            duration_ms: 34.2,
            boot_ms: 12.0,
            memory_peak_mb: 14.6,
            query_count: 4,
            query_time_ms: 8.5,
            n_plus_one_count: 0,
            insights: { n_plus_one: [], duplicates: [], slow_queries: [] },
            timeline: [
              { name: "Framework Boot", type: "boot", start_ms: 0.0, duration_ms: 12.0, percentage: 35.1 },
              { name: "Database (4 queries)", type: "database", start_ms: 12.0, duration_ms: 8.5, percentage: 24.9 },
              { name: "Application (CartController@add)", type: "app", start_ms: 20.5, duration_ms: 13.7, percentage: 40.0 }
            ]
          }
        ]
      });
      case "perf_detail": return ok({
        ok: true,
        request: {
          id: params.id || "req-demo-1",
          time: Date.now() / 1000 - 120,
          method: "GET",
          uri: "/products?page=2&sort=price",
          query_params: { page: "2", sort: "price" },
          headers: { Host: "shop.test", Accept: "application/json", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Firefox/131.0", Cookie: "[hidden]", "X-Requested-With": "XMLHttpRequest" },
          request: { url: "http://shop.test/products?page=2&sort=price", ip: "127.0.0.1", content_type: "", is_json: false, cookies: ["laravel_session", "XSRF-TOKEN"], files: [] },
          response: {
            status: 200, content_type: "application/json", size: 1840, body_truncated: false, streamed: false,
            headers: { "content-type": "application/json", "cache-control": "no-cache, private", "x-ratelimit-limit": "60", "x-ratelimit-remaining": "57" },
            cookies: [{ name: "laravel_session", expires: "2026-10-25 14:00:00", http_only: true, secure: false, same_site: "lax" }],
            body: JSON.stringify({ data: [{ id: 1, name: "Pizza", price: 9.5, active: true }, { id: 2, name: "Burger", price: 7, active: false }], meta: { page: 2, total: 42 }, next: null }),
          },
          network: { total_ms: 84.1, upstream_ms: 82.9, upstream_header_ms: 82.7, upstream_connect_ms: 0.4, upstream_status: "200", upstream_addr: "unix:/run/php/php8.4-fpm.sock", bytes: 1840, remote_addr: "127.0.0.1", host: "shop.test", referer: "http://shop.test/", user_agent: "Mozilla/5.0 (X11; Linux x86_64) Firefox/131.0" },
          route: "products.index",
          action: "App\\Http\\Controllers\\ProductController@index",
          status: 200,
          duration_ms: 82.5,
          boot_ms: 14.2,
          memory_peak_mb: 18.4,
          query_count: 18,
          query_time_ms: 42.1,
          n_plus_one_count: 1,
          cache: { hits: 4, misses: 1, writes: 0 },
          views: ["products.index", "layouts.app"],
          events_count: 6,
          http_calls: [
            { url: "https://api.stripe.com/v1/exchange_rates", status: 200, duration_ms: 85.0 }
          ],
          queries: [
            {
              sql: "select * from `products` where `active` = ? order by `id` desc limit 15",
              bindings: [1],
              time_ms: 3.2,
              start_ms: 16.0,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 35
            },
            {
              sql: "select * from `categories` where `id` = ?",
              bindings: [101],
              time_ms: 1.8,
              start_ms: 21.5,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 42
            },
            {
              sql: "select * from `categories` where `id` = ?",
              bindings: [102],
              time_ms: 2.1,
              start_ms: 24.0,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 42
            },
            {
              sql: "select * from `categories` where `id` = ?",
              bindings: [103],
              time_ms: 1.9,
              start_ms: 26.6,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 42
            },
            {
              sql: "select * from `categories` where `id` = ?",
              bindings: [104],
              time_ms: 2.0,
              start_ms: 29.1,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 42
            },
            {
              sql: "select * from `categories` where `id` = ?",
              bindings: [105],
              time_ms: 2.2,
              start_ms: 31.8,
              connection: "mysql",
              file: "app/Http/Controllers/ProductController.php",
              line: 42
            }
          ],
          insights: {
            n_plus_one: [
              {
                pattern: "select * from `categories` where `id` = ?",
                count: 12,
                total_time_ms: 24.5,
                caller: "app/Http/Controllers/ProductController.php:42",
                file: "app/Http/Controllers/ProductController.php",
                line: 42,
                suggestion: "Possible N+1 query. Consider eager loading relationships with ->with('categories')."
              }
            ],
            duplicates: [],
            slow_queries: []
          },
          timeline: [
            { name: "Framework Boot", type: "boot", start_ms: 0.0, duration_ms: 14.2, percentage: 17.2 },
            { name: "Database (18 queries)", type: "database", start_ms: 14.2, duration_ms: 42.1, percentage: 51.0 },
            { name: "Application (ProductController@index)", type: "app", start_ms: 56.3, duration_ms: 26.2, percentage: 31.8 }
          ]
        }
      });
      case "perf_clear": return ok({ ok: true });
      case "perf_profiler_toggle": return ok({ ok: true, enabled: params.enable });
      case "pick_folder": return ok("/home/you/code/new-app");
      case "detect": return ok(params.path.includes("nuxt") ? "nuxt" : "laravel");
      case "team_config_status": return ok({
        has_config: true,
        file: "herd.yml",
        path: "/home/you/Sites/" + (params.name || "shop") + "/herd.yml",
        matches: true,
        required: { php: "8.4", node: "22", services: ["mysql", "redis"] },
        differences: []
      });
      case "workspaces_list": return ok({
        workspaces: [
          { branch: "feature/auth", domain: (params.name || "shop") + "-feature-auth.test", path: "/home/you/Sites/" + (params.name || "shop") + "/.worktrees/feature-auth", is_current: false }
        ]
      });
      case "instances_list": return ok({
        instances: [
          { type: "redis", name: "cache", port: 6380, active: true, created_at: "2026-11-01" },
          { type: "mysql", name: "analytics", port: 3307, active: true, version: "8.0", engine: "docker", image: "docker.io/library/mysql:8.0" },
          { type: "postgresql", name: "legacy", port: 5433, active: false, version: "15", engine: "docker", image: "docker.io/library/postgres:15" }
        ]
      });
      case "mcp_test": return ok({ ok: true, elapsed_ms: 1268, protocol: "2025-06-18", tools: 19, projects: 5, server: { name: "laravel-dev-mcp" } });
      case "mcp_hub_state": return ok({ ok: true, cli: "/usr/local/bin/laravel-dev", command: "laravel-dev mcp", builtin_tools: [], clients: [], servers: [], presets: [], http: { running: false, port: 3847, url: "http://127.0.0.1:3847/mcp", token: "demo-token" }, activity: [] });
      case "mcp_scope_summary": return ok({ ok: true, scope: params.scope || "studio", builtin_tools: 19, external_servers: 0, total_servers: 1, total_tools: 19, servers: [] });
      case "ai_hub_engines": return ok({ ok: true, copilot_acp: { installed: false, has_github_pat: false }, cloudflare_ai: { ready: false }, settings_ai: { ready: true, provider: "ollama", label: "Ollama" }, mcp_counts: { github: 0, cloudflare: 0, containers: 0, studio: 0 } });
      case "dk_overview": return ok({ ok: true, docker: { installed: true, running: true, engine: "docker", version: "27.0", compose_available: true, active_context: "default", counts: { running: 2, stopped: 1, total: 3, images: 5, volumes: 2 }, disk_usage: [] }, docker_contexts: [], k8s: { installed: true, connected: false, contexts: [], namespaces: [] }, port_forwards: [] });
      case "mcp_status": return ok({
        ok: true,
        clients: [
          { client: "Claude Code", path: "~/.claude.json", exists: true, configured: true, servers: [{ name: "laravel-dev", scope: "project:/home/you/laravel-dev-tool", command: "/opt/laravel-dev/bin/laravel-dev mcp", command_ok: true }] },
          { client: "Cursor", path: "~/.cursor/mcp.json", exists: true, configured: false, servers: [] },
          { client: "Claude Desktop", path: "", exists: false, configured: false, servers: [] },
        ],
        cli: "/usr/local/bin/laravel-dev",
        command: "laravel-dev mcp",
        tools: [
          { name: "list_projects", description: "List all registered projects with their domains, paths, and PHP versions." },
          { name: "get_project_details", description: "Get comprehensive details for a specific project." },
          { name: "get_routes", description: "Get all registered routes for a Laravel project." },
          { name: "get_models", description: "Inspect Eloquent models and schema attributes." },
          { name: "get_recent_logs", description: "Retrieve recent log entries and exceptions from laravel.log." },
          { name: "run_doctor", description: "Run system and project diagnostic checks." },
          { name: "query_database", description: "Execute read-only SQL queries against project database." },
          { name: "run_artisan", description: "Execute artisan CLI commands." }
        ]
      });
      case "ai_propose_fix": return ok({
        ok: true,
        provider: "demo-ai",
        ai_connected: true,
        file_path: "/home/you/Sites/" + (params.name || "shop") + "/app/Http/Controllers/ProductController.php",
        rel_file: "app/Http/Controllers/ProductController.php",
        line: params.line || 42,
        has_backup: false,
        explanation: "The query in ProductController is suffering from an N+1 relationship query pattern when accessing categories. Using eager loading ->with('categories') solves the issue and improves response latency by ~60%.",
        original_content: "<?php\n\nnamespace App\\Http\\Controllers;\n\nuse App\\Models\\Product;\n\nclass ProductController extends Controller\n{\n    public function index()\n    {\n        $products = Product::all();\n        return view('products.index', compact('products'));\n    }\n}\n",
        proposed_content: "<?php\n\nnamespace App\\Http\\Controllers;\n\nuse App\\Models\\Product;\n\nclass ProductController extends Controller\n{\n    public function index()\n    {\n        $products = Product::with('categories')->get();\n        return view('products.index', compact('products'));\n    }\n}\n",
        diff: "--- app/Http/Controllers/ProductController.php\n+++ app/Http/Controllers/ProductController.php\n@@ -9,3 +9,3 @@\n     public function index()\n     {\n-        $products = Product::all();\n+        $products = Product::with('categories')->get();\n         return view('products.index', compact('products'));\n"
      });
      case "ai_settings": return ok(demoAi.pub());
      case "ai_settings_save": return ok(demoAi.save(params));
      case "ai_models": return ok(demoAi.models(params.provider));
      case "ai_test": return ok({ ok: true, provider: demoAi.pub().provider_info[demoAi.state.provider].label, model: demoAi.pub().model || demoAi.pub().default_model, reply: "pong", ms: 640 });
      case "ai_apply_changes": return ok({ success: true, file: params.file_path, backup: (params.file_path || "file") + ".ldbak" });
      case "ai_revert_changes": return ok({ success: true, file: params.file_path });
      case "ai_generate_diff": return ok({ diff: "--- file\n+++ file\n@@ -1,1 +1,1 @@\n-old\n+new\n" });
      case "site_services_get": return ok({
        ok: true,
        services: {
          database: { current: "mysql", is_managed: true, has_backup: true, options: [
            { id: "sqlite", label: "SQLite", description: "Embedded database" },
            { id: "mysql", label: "MySQL", description: "Local MySQL 8" },
            { id: "mariadb", label: "MariaDB", description: "Local MariaDB" },
            { id: "pgsql", label: "PostgreSQL", description: "Local PostgreSQL" },
            { id: "unmanaged", label: "Unmanaged", description: "Manual in .env" }
          ] },
          queue: { current: "redis", is_managed: true, has_backup: true, options: [
            { id: "sync", label: "Sync", description: "In-process sync" },
            { id: "database", label: "Database", description: "Jobs table" },
            { id: "redis", label: "Redis", description: "Redis queue" },
            { id: "unmanaged", label: "Unmanaged", description: "Manual in .env" }
          ] },
          cache: { current: "redis", is_managed: true, has_backup: true, options: [
            { id: "file", label: "File", description: "File cache" },
            { id: "database", label: "Database", description: "Database cache" },
            { id: "redis", label: "Redis", description: "Redis cache" },
            { id: "array", label: "Array", description: "Ephemeral array" },
            { id: "unmanaged", label: "Unmanaged", description: "Manual in .env" }
          ] },
          broadcasting: { current: "reverb", is_managed: false, has_backup: false, options: [
            { id: "log", label: "Log", description: "laravel.log" },
            { id: "null", label: "Null", description: "Disabled" },
            { id: "reverb", label: "Reverb", description: "WebSocket server" },
            { id: "unmanaged", label: "Unmanaged", description: "Manual in .env" }
          ] },
          mail: { current: "mailpit", is_managed: true, has_backup: true, options: [
            { id: "log", label: "Log", description: "laravel.log" },
            { id: "mailpit", label: "Mailpit", description: "Local SMTP (1025)" },
            { id: "unmanaged", label: "Unmanaged", description: "Manual in .env" }
          ] }
        }
      });
      case "site_services_set": return ok({ ok: true, category: params.category, option: params.option });
      default: return ok(true);
    }
  },
};

boot();
