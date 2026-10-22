"use strict";

/* Database manager (Navicat-style): a connection tree on the left, tabs for
   databases, tables and SQL editors on the right, all in one window.
   Grid edits are staged and saved in one transaction.
   Uses the helpers defined in app.js (icon, esc, LD, toast, modals). */

const Database = (() => {
  const DRIVERS = { mysql: "MySQL", mariadb: "MariaDB", pgsql: "PostgreSQL", sqlite: "SQLite" };
  const DRIVER_COLORS = { mysql: "#00758f", mariadb: "#c0765a", pgsql: "#336791", sqlite: "#0f80cc" };
  const PAGE_SIZES = [50, 100, 250, 500];
  const KEEP_DATA_TABS = 4; // inactive tabs beyond this drop their rows to save memory

  const S = {
    loaded: false,
    conns: [],
    tree: {},          // conn id -> {open, loading, error, version, databases, dbs: {name: {open, loading, tables, error}}}
    filter: "",
    showSystem: false,
    tabs: [],
    active: null,
    recent: [],        // tab ids, most recent first
    servers: [],
  };
  let seq = 0;
  let menuEl = null;

  const view = () => $("#view-database");
  const conn = (id) => S.conns.find((c) => c.id === id);
  const tab = () => S.tabs.find((t) => t.id === S.active);
  const inDb = (el) => el.closest("#view-database");
  const q = (driver, name) => driver === "mysql" || driver === "mariadb" ? "`" + name.replace(/`/g, "``") + "`" : `"${name.replace(/"/g, '""')}"`;

  function fmtNum(n) {
    if (n === null || n === undefined) return "";
    return n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e4 ? `${Math.round(n / 1e3)}k` : String(n);
  }
  function fmtBytes(n) {
    if (!n) return "—";
    const u = ["B", "KB", "MB", "GB"];
    const i = Math.min(Math.floor(Math.log(n) / Math.log(1024)), u.length - 1);
    return `${(n / 1024 ** i).toFixed(i ? 1 : 0)} ${u[i]}`;
  }
  function display(value) {
    if (value === null || value === undefined) return `<span class="null">NULL</span>`;
    const text = String(value);
    return esc(text.length > 300 ? text.slice(0, 300) + "…" : text).replace(/\n/g, "↵");
  }

  /* ── data loading ───────────────────────────────────────── */
  async function loadConns(refresh = false) {
    try {
      S.conns = await LD.call("db_connections", { refresh });
    } catch (err) {
      toast("error", "Couldn't load connections", err.message);
    }
    S.loaded = true;
  }

  async function openConn(id, { quiet = false } = {}) {
    const node = S.tree[id] || (S.tree[id] = { open: false, dbs: {} });
    node.open = true;
    node.loading = true;
    node.error = "";
    renderTree();
    try {
      const data = await LD.call("db_databases", { conn: id });
      Object.assign(node, { databases: data.databases, version: data.version, default: data.default, loading: false });
      const c = conn(id);
      if (c) c.open = true;
      if (data.default && data.databases.some((d) => d.name === data.default)) await openDb(id, data.default);
    } catch (err) {
      Object.assign(node, { loading: false, error: err.message });
      if (!quiet) toast("error", `Couldn't connect to ${conn(id)?.name || "database"}`, err.message);
    }
    renderTree();
  }

  async function openDb(id, db, force = false) {
    const node = S.tree[id];
    const dbn = node.dbs[db] || (node.dbs[db] = {});
    dbn.open = true;
    if (dbn.tables && !force) return renderTree();
    dbn.loading = true;
    renderTree();
    try {
      dbn.tables = await LD.call("db_tables", { conn: id, database: db });
      dbn.error = "";
    } catch (err) {
      dbn.error = err.message;
    }
    dbn.loading = false;
    renderTree();
    S.tabs.filter((t) => t.kind === "db" && t.conn === id && t.db === db).forEach(() => renderMain());
  }

  /* ── layout ─────────────────────────────────────────────── */
  function render() {
    const root = view();
    if (!root) return;
    if (!$(".dbm", root)) {
      root.innerHTML = `
        <div class="dbm">
          <aside class="dbm-side">
            <div class="dbm-side-head">
              <b>Connections</b>
              <span class="spacer"></span>
              <button class="btn ghost icon-btn sm" data-db="refresh-conns" title="Refresh">${icon("refresh")}</button>
              <button class="btn ghost icon-btn sm" data-db="new-conn" title="New connection">${icon("plus")}</button>
            </div>
            <div class="search sm dbm-filter">${icon("search")}<input data-db-filter placeholder="Filter tables" autocomplete="off" spellcheck="false"></div>
            <div class="dbm-tree" id="dbm-tree"></div>
          </aside>
          <section class="dbm-main">
            <div class="dbm-tabs" id="dbm-tabs"></div>
            <div class="dbm-content" id="dbm-content"></div>
          </section>
        </div>`;
    }
    renderTree();
    renderTabs();
    renderMain();
  }

  function renderTree() {
    const el = $("#dbm-tree");
    if (!el) return;
    if (!S.loaded) {
      el.innerHTML = `<div class="skeleton" style="height:28px;margin:8px"></div>`.repeat(4);
      return;
    }
    const filter = S.filter.trim().toLowerCase();
    const groups = [
      ["Projects", S.conns.filter((c) => c.source === "site")],
      ["Connections", S.conns.filter((c) => c.source === "local" || c.source === "saved")],
      ["Servers", S.conns.filter((c) => c.source === "server")],
    ].filter(([, list]) => list.length);
    if (!groups.length) {
      el.innerHTML = `<div class="dbm-hint">No connections yet.<br><button class="btn sm primary" data-db="new-conn">${icon("plus")}New connection</button></div>`;
      return;
    }
    el.innerHTML = groups.map(([label, list]) => `
      <div class="dbm-group">${esc(label)}</div>
      ${list.map((c) => connNode(c, filter)).join("")}`).join("");
  }

  function connNode(c, filter) {
    const node = S.tree[c.id] || {};
    const open = node.open;
    const sub = c.driver === "sqlite" ? (c.file || "").split(/[\\/]/).pop() : `${c.server_name ? `${c.server_name} · ` : ""}${c.database || c.host || ""}`;
    let children = "";
    if (open) {
      if (node.loading) children = `<div class="dbm-node dim" style="--depth:1"><span class="spin-dot"></span>Connecting…</div>`;
      else if (node.error) children = `<div class="dbm-node error" style="--depth:1" title="${esc(node.error)}">${icon("alert")}<span class="label">${esc(node.error)}</span></div>`;
      else {
        // A project's connection shows just the project's database until asked for the rest.
        const focused = c.source !== "saved" && c.source !== "local" && node.default && !node.showAll;
        const dbs = (node.databases || []).filter((d) => focused ? d.name === node.default : S.showSystem || !d.system || d.name === node.default);
        children = dbs.map((d) => dbNode(c, d, filter)).join("") || `<div class="dbm-node dim" style="--depth:1">No databases</div>`;
        const hidden = (node.databases || []).length - dbs.length;
        if (hidden > 0) children += focused
          ? `<div class="dbm-node dim link" style="--depth:1" data-db="show-all" data-conn="${esc(c.id)}">Show ${hidden} other database${hidden > 1 ? "s" : ""} on this server</div>`
          : `<div class="dbm-node dim link" style="--depth:1" data-db="show-system">Show ${hidden} system database${hidden > 1 ? "s" : ""}</div>`;
      }
    }
    return `
      <div class="dbm-node conn ${open ? "open" : ""}" style="--depth:0" data-node="conn" data-conn="${esc(c.id)}">
        <span class="chev">${icon("back", "flip-down")}</span>
        <span class="drv" style="--c:${DRIVER_COLORS[c.driver] || "#888"}" title="${esc(DRIVERS[c.driver] || c.driver)}">${esc((DRIVERS[c.driver] || "?").slice(0, 2))}</span>
        <span class="label"><b>${esc(c.name)}</b><small>${esc(sub)}</small></span>
        <span class="dot ${c.open ? "on" : "off"}" title="${c.open ? "Connected" : "Not connected"}"></span>
        <button class="btn ghost icon-btn xs node-more" data-menu="conn" title="More">⋯</button>
      </div>${children}`;
  }

  function dbNode(c, d, filter) {
    const dbn = S.tree[c.id].dbs[d.name] || {};
    let children = "";
    if (dbn.open) {
      if (dbn.loading) children = `<div class="dbm-node dim" style="--depth:2"><span class="spin-dot"></span>Loading…</div>`;
      else if (dbn.error) children = `<div class="dbm-node error" style="--depth:2" title="${esc(dbn.error)}">${icon("alert")}<span class="label">${esc(dbn.error)}</span></div>`;
      else {
        const tables = (dbn.tables || []).filter((t) => !filter || t.name.toLowerCase().includes(filter));
        children = tables.map((t) => `
          <div class="dbm-node table ${isActiveTable(c.id, d.name, t.name) ? "active" : ""}" style="--depth:2" data-node="table" data-conn="${esc(c.id)}" data-dbname="${esc(d.name)}" data-table="${esc(t.name)}" title="${esc(t.name)}${t.comment ? ` — ${esc(t.comment)}` : ""}">
            ${icon(t.view ? "eye" : "grid")}<span class="label">${esc(t.name)}</span>
            <span class="count">${fmtNum(t.rows)}</span>
          </div>`).join("") || `<div class="dbm-node dim" style="--depth:2">${filter ? "No match" : "No tables"}</div>`;
      }
    }
    return `
      <div class="dbm-node db ${dbn.open ? "open" : ""} ${d.system ? "system" : ""}" style="--depth:1" data-node="db" data-conn="${esc(c.id)}" data-dbname="${esc(d.name)}">
        <span class="chev">${icon("back", "flip-down")}</span>${icon("database")}
        <span class="label">${esc(d.name)}</span>
        <button class="btn ghost icon-btn xs node-more" data-db="query-here" title="New query">${icon("terminal")}</button>
        <button class="btn ghost icon-btn xs node-more" data-menu="db" title="More">⋯</button>
      </div>${children}`;
  }

  const isActiveTable = (c, d, t) => { const a = tab(); return a && a.kind === "table" && a.conn === c && a.db === d && a.table === t; };

  function renderTabs() {
    const el = $("#dbm-tabs");
    if (!el) return;
    el.innerHTML = S.tabs.map((t) => {
      const dirty = t.kind === "table" && pendingCount(t);
      const label = t.kind === "query" ? t.title : t.kind === "db" ? t.db : t.table;
      const ico = t.kind === "query" ? "terminal" : t.kind === "db" ? "database" : "grid";
      return `<button class="dbm-tab ${t.id === S.active ? "active" : ""}" data-tab-id="${t.id}" title="${esc(conn(t.conn)?.name || "")} · ${esc(t.db)}${t.table ? ` · ${esc(t.table)}` : ""}">
        ${icon(ico)}<span>${esc(label)}</span>${dirty ? `<span class="dirty-dot"></span>` : ""}
        <span class="x" data-close-tab="${t.id}">${icon("x")}</span></button>`;
    }).join("") + (S.tabs.length ? `<button class="dbm-tab add" data-db="new-query" title="New query (Ctrl+T)">${icon("plus")}</button>` : "");
  }

  function renderMain() {
    const el = $("#dbm-content");
    if (!el) return;
    const t = tab();
    if (!t) return (el.innerHTML = welcome());
    // Re-rendering replaces the grid: keep its scroll position when it is the same tab.
    const grid = $(".dbm-grid-wrap", el);
    const key = t.id + (t.sub || "");
    const scroll = grid && el.dataset.tab === key ? [grid.scrollTop, grid.scrollLeft] : null;
    el.dataset.tab = key;
    if (t.kind === "db") el.innerHTML = dbTab(t);
    if (t.kind === "table") el.innerHTML = tableTab(t);
    if (scroll && t.kind !== "query") {
      const next = $(".dbm-grid-wrap", el);
      if (next) [next.scrollTop, next.scrollLeft] = scroll;
    }
    if (t.kind === "query") {
      const editor = $(".sql-editor", el);
      if (editor && editor.dataset.tab === t.id) {
        $("#dbm-query-results").innerHTML = queryResults(t);
        $("#dbm-query-bar").innerHTML = queryBar(t);
        return;
      }
      el.innerHTML = queryTab(t);
      const area = $(".sql-editor", el);
      area.value = t.sql;
      area.focus();
    }
  }

  function welcome() {
    const projects = S.conns.filter((c) => c.source === "site");
    return `
      <div class="dbm-welcome">
        <div class="empty-icon">${icon("database")}</div>
        <h2>Databases</h2>
        <p class="muted">Browse and edit MySQL, MariaDB, PostgreSQL and SQLite — your projects' databases are already here, read from their <code>.env</code>. Server databases open through SSH.</p>
        <div class="btn-row" style="justify-content:center">
          <button class="btn primary" data-db="new-conn">${icon("plus")}New connection</button>
          ${S.conns.length ? `<button class="btn" data-db="new-query">${icon("terminal")}New query</button>` : ""}
        </div>
        ${projects.length ? `<div class="dbm-cards">${projects.map((c) => `
          <button class="dbm-card" data-open-conn="${esc(c.id)}">
            <span class="drv" style="--c:${DRIVER_COLORS[c.driver]}">${esc(DRIVERS[c.driver].slice(0, 2))}</span>
            <span><b>${esc(c.name)}</b><small>${esc(c.database || (c.file || "").split(/[\\/]/).pop())}</small></span>
          </button>`).join("")}</div>` : ""}
      </div>`;
  }

  /* ── tabs ───────────────────────────────────────────────── */
  function activate(id) {
    S.active = id;
    S.recent = [id, ...S.recent.filter((r) => r !== id)];
    // Memory: tabs that haven't been looked at for a while forget their rows.
    S.recent.slice(KEEP_DATA_TABS).forEach((rid) => {
      const old = S.tabs.find((t) => t.id === rid);
      if (old && old.kind === "table" && !pendingCount(old)) old.data = null;
      if (old && old.kind === "query") old.results = old.results?.map((r) => (r.rows ? { ...r, rows: [], dropped: true } : r)) || null;
    });
    const t = tab();
    renderTabs();
    renderMain();
    renderTree();
    if (t && t.kind === "table" && !t.data && !t.loading) loadRows(t);
    if (t && t.kind === "db" && !S.tree[t.conn]?.dbs[t.db]?.tables) openDb(t.conn, t.db);
  }

  function openTab(spec) {
    const existing = S.tabs.find((t) => t.kind === spec.kind && t.conn === spec.conn && t.db === spec.db && (spec.kind !== "table" || t.table === spec.table) && spec.kind !== "query");
    if (existing) return activate(existing.id);
    const t = { id: `t${++seq}`, ...spec };
    if (t.kind === "table") Object.assign(t, { sub: "data", page: 1, limit: 100, sort: "", dir: "ASC", where: "", search: "", data: null, edits: new Map(), inserts: [], deletes: new Set(), selected: new Set(), structure: null });
    if (t.kind === "query") Object.assign(t, { title: `Query ${seq}`, sql: spec.sql || "", results: null, running: false, resultIndex: 0 });
    S.tabs.push(t);
    activate(t.id);
  }

  async function closeTab(id) {
    const t = S.tabs.find((x) => x.id === id);
    if (!t) return;
    if (t.kind === "table" && pendingCount(t) && !(await confirmModal({ title: `Discard changes to ${t.table}?`, message: "You have edits that were not saved.", confirm: "Discard", danger: true }))) return;
    const index = S.tabs.indexOf(t);
    S.tabs.splice(index, 1);
    S.recent = S.recent.filter((r) => r !== id);
    if (S.active === id) S.active = S.recent[0] || S.tabs[Math.max(0, index - 1)]?.id || null;
    if (S.active) activate(S.active);
    else { renderTabs(); renderMain(); renderTree(); }
  }

  /* ── database (objects) tab ─────────────────────────────── */
  function dbTab(t) {
    const c = conn(t.conn);
    const dbn = S.tree[t.conn]?.dbs[t.db] || {};
    const tables = dbn.tables || [];
    return `
      <div class="dbm-pane">
        <div class="dbm-bar">
          <div class="crumbs-db">${esc(c?.name || "")}<span class="sep">›</span><b>${esc(t.db)}</b>
            ${S.tree[t.conn]?.version ? `<span class="chip">${esc(S.tree[t.conn].version)}</span>` : ""}</div>
          <span class="spacer"></span>
          <button class="btn sm" data-db="query-db">${icon("terminal")}New query</button>
          <button class="btn sm" data-db="import">${icon("upload")}Import .sql</button>
          <button class="btn sm" data-db="export-db">${icon("download")}Export</button>
          <button class="btn icon-btn sm" data-db="refresh-db" title="Refresh">${icon("refresh")}</button>
        </div>
        <div class="dbm-grid-wrap">
          ${dbn.loading && !tables.length ? `<div class="skeleton" style="height:120px;margin:16px"></div>` : `
          <table class="dbg objects">
            <thead><tr><th>Name</th><th class="num">Rows</th><th class="num">Size</th>${c?.driver === "sqlite" ? "" : "<th>Engine</th>"}<th>Comment</th><th></th></tr></thead>
            <tbody>${tables.map((tb) => `
              <tr data-node="table" data-conn="${esc(t.conn)}" data-dbname="${esc(t.db)}" data-table="${esc(tb.name)}">
                <td>${icon(tb.view ? "eye" : "grid")} <b>${esc(tb.name)}</b>${tb.view ? ` <span class="chip">view</span>` : ""}</td>
                <td class="num">${tb.rows === null ? "—" : `${tb.rows > 0 && c?.driver !== "sqlite" ? "~" : ""}${Number(tb.rows).toLocaleString()}`}</td>
                <td class="num">${fmtBytes(tb.size)}</td>${c?.driver === "sqlite" ? "" : `<td>${esc(tb.engine)}</td>`}
                <td class="muted">${esc(tb.comment)}</td>
                <td class="row-actions"><button class="btn ghost icon-btn xs" data-menu="table" title="More">⋯</button></td>
              </tr>`).join("") || `<tr><td colspan="6" class="dbm-hint">No tables in this database.</td></tr>`}</tbody>
          </table>`}
        </div>
      </div>`;
  }

  /* ── table tab ──────────────────────────────────────────── */
  const pendingCount = (t) => t.kind === "table" ? t.edits.size + t.inserts.length + t.deletes.size : 0;

  async function loadRows(t, { keepPage = true } = {}) {
    t.loading = true;
    if (!keepPage) t.page = 1;
    if (S.active === t.id) renderMain();
    const started = performance.now();
    try {
      t.data = await LD.call("db_rows", { conn: t.conn, database: t.db, table: t.table, page: t.page, limit: t.limit,
        sort: t.sort, dir: t.dir, where: t.where, search: t.search });
      t.error = "";
      t.ms = Math.round(performance.now() - started);
      t.selected = new Set();
    } catch (err) {
      t.error = err.message;
    }
    t.loading = false;
    if (S.active === t.id) renderMain();
  }

  async function loadStructure(t) {
    try {
      t.structure = await LD.call("db_structure", { conn: t.conn, database: t.db, table: t.table });
    } catch (err) {
      t.structure = { error: err.message };
    }
    if (S.active === t.id) renderMain();
  }

  function tableTab(t) {
    const c = conn(t.conn);
    const sub = `
      <div class="seg sm">
        ${["data", "structure", "ddl"].map((s) => `<button class="${t.sub === s ? "active" : ""}" data-sub="${s}">${{ data: "Data", structure: "Structure", ddl: "DDL" }[s]}</button>`).join("")}
      </div>`;
    const head = `
      <div class="dbm-bar">
        <div class="crumbs-db">${esc(c?.name || "")}<span class="sep">›</span>${esc(t.db)}<span class="sep">›</span><b>${esc(t.table)}</b></div>
        <span class="spacer"></span>${sub}
      </div>`;
    if (t.sub !== "data") {
      if (!t.structure) { loadStructure(t); return head + `<div class="skeleton" style="height:160px;margin:16px"></div>`; }
      if (t.structure.error) return head + `<div class="card error-card" style="margin:16px">${esc(t.structure.error)}</div>`;
      return head + (t.sub === "structure" ? structureView(t.structure) : `
        <div class="dbm-pane-scroll"><div class="ddl-box"><button class="btn sm" data-db="copy-ddl">${icon("copy")}Copy</button><pre class="mono">${esc(t.structure.ddl || "-- not available")}</pre></div></div>`);
    }
    return head + dataView(t);
  }

  function dataView(t) {
    const d = t.data;
    const pending = pendingCount(t);
    const readOnly = d?.view;
    const toolbar = `
      <div class="dbm-toolbar">
        <button class="btn icon-btn sm" data-db="reload" title="Refresh (F5)">${icon("refresh")}</button>
        ${readOnly ? `<span class="chip">Read-only view</span>` : `
        <button class="btn sm" data-db="add-row">${icon("plus")}Row</button>
        <button class="btn sm" data-db="delete-rows" ${t.selected.size ? "" : "disabled"}>${icon("trash")}Delete${t.selected.size ? ` (${t.selected.size})` : ""}</button>`}
        <form class="where-box" data-where-form>
          <span class="mono">WHERE</span>
          <input name="where" class="mono" value="${esc(t.where)}" placeholder="id > 100 AND status = 'active'" spellcheck="false" autocomplete="off">
        </form>
        <div class="search sm">${icon("search")}<input data-row-search placeholder="Search all columns" value="${esc(t.search)}" autocomplete="off" spellcheck="false"></div>
        <button class="btn icon-btn sm" data-db="export-table" title="Export">${icon("download")}</button>
      </div>
      ${pending ? `<div class="dbm-pending"><span><b>${pending}</b> unsaved change${pending > 1 ? "s" : ""}</span><span class="spacer"></span>
        <button class="btn sm" data-db="discard">Discard</button><button class="btn sm primary" data-db="save">${icon("check")}Save (Ctrl+S)</button></div>` : ""}`;
    if (t.error && !d) return toolbar + `<div class="card error-card" style="margin:16px"><h3>${icon("alert")}Couldn't load rows</h3><p class="muted">${esc(t.error)}</p></div>`;
    if (!d) return toolbar + `<div class="skeleton" style="height:220px;margin:16px"></div>`;

    const cols = d.columns;
    const visible = cols.map((col, i) => ({ ...col, i })).filter((col) => !col.hidden);
    const truncated = new Set(d.truncated.map(([r, ci]) => `${r}:${ci}`));
    const headCells = visible.map((col) => `
      <th data-sort="${esc(col.name)}" class="${t.sort === col.name ? "sorted" : ""}" title="${esc(col.type || "")}${col.nullable ? "" : " · NOT NULL"}${col.comment ? ` — ${esc(col.comment)}` : ""}">
        <span>${col.pk ? `<span class="pk">PK</span>` : ""}${esc(col.name)}</span><small>${esc((col.type || "").replace(/\(.*\)/, ""))}</small>
        ${t.sort === col.name ? `<i>${t.dir === "ASC" ? "▲" : "▼"}</i>` : ""}
      </th>`).join("");

    const insertRows = t.inserts.map((row, ni) => `
      <tr class="new" data-new="${ni}">
        <td class="rn"><button class="btn ghost icon-btn xs" data-db="drop-new" title="Remove">${icon("x")}</button></td>
        ${visible.map((col) => `<td data-new-cell="${esc(col.name)}" class="${row[col.name] !== undefined ? "dirty" : ""}">${row[col.name] !== undefined ? display(row[col.name]) : `<span class="null">${col.auto ? "auto" : col.default !== null && col.default !== undefined ? "default" : "NULL"}</span>`}</td>`).join("")}
      </tr>`).join("");

    const bodyRows = d.rows.map((row, ri) => {
      const edits = t.edits.get(ri) || {};
      const deleted = t.deletes.has(ri);
      return `
        <tr class="${deleted ? "deleted" : ""} ${t.selected.has(ri) ? "selected" : ""}" data-row="${ri}">
          <td class="rn" data-select-row>${(d.page - 1) * d.limit + ri + 1}</td>
          ${visible.map((col) => {
            const has = Object.prototype.hasOwnProperty.call(edits, col.name);
            const value = has ? edits[col.name] : row[col.i];
            const cut = !has && truncated.has(`${ri}:${col.i}`);
            return `<td data-cell="${col.i}" class="${has ? "dirty" : ""} ${col.binary ? "bin" : ""} ${typeof value === "number" ? "num" : ""}">${display(value)}${cut ? `<span class="cut">…</span>` : ""}</td>`;
          }).join("")}
        </tr>`;
    }).join("");

    const from = d.total ? (d.page - 1) * d.limit + 1 : 0;
    return toolbar + `
      <div class="dbm-grid-wrap ${t.loading ? "loading" : ""}" tabindex="0" data-grid>
        <table class="dbg">
          <thead><tr><th class="rn" data-select-all title="Select all">#</th>${headCells}</tr></thead>
          <tbody>${insertRows}${bodyRows || (insertRows ? "" : `<tr><td colspan="${visible.length + 1}" class="dbm-hint">${t.where || t.search ? "No rows match." : "This table is empty."}</td></tr>`)}</tbody>
        </table>
      </div>
      <div class="dbm-foot">
        <span class="muted">${from}–${Math.min(d.page * d.limit, d.total)} of ${d.estimated ? "~" : ""}${Number(d.total).toLocaleString()} rows${t.ms ? ` · ${t.ms} ms` : ""}</span>
        ${!d.identity.length && !d.view ? `<span class="chip warn" title="Edits match the whole row and change one row at a time">No primary key</span>` : ""}
        <span class="spacer"></span>
        <button class="btn icon-btn sm" data-page="first" ${d.page <= 1 ? "disabled" : ""} title="First page">«</button>
        <button class="btn icon-btn sm" data-page="prev" ${d.page <= 1 ? "disabled" : ""}>${icon("back")}</button>
        <span class="page-input">Page <input type="number" min="1" max="${d.pages}" value="${d.page}" data-page-input> of ${d.pages}</span>
        <button class="btn icon-btn sm" data-page="next" ${d.page >= d.pages ? "disabled" : ""}>${icon("back", "flip")}</button>
        <button class="btn icon-btn sm" data-page="last" ${d.page >= d.pages ? "disabled" : ""} title="Last page">»</button>
        <select data-page-size class="sm">${PAGE_SIZES.map((n) => `<option value="${n}" ${n === d.limit ? "selected" : ""}>${n} / page</option>`).join("")}</select>
      </div>`;
  }

  function structureView(s) {
    return `
      <div class="dbm-pane-scroll">
        <h4 class="dbm-h">Columns <span class="muted">${s.columns.length}</span></h4>
        <table class="dbg plain">
          <thead><tr><th>#</th><th>Name</th><th>Type</th><th>Null</th><th>Default</th><th>Key</th><th>Extra</th><th>Comment</th></tr></thead>
          <tbody>${s.columns.map((c, i) => `<tr>
            <td class="muted">${i + 1}</td><td><b>${esc(c.name)}</b></td><td class="mono">${esc(c.type)}</td>
            <td>${c.nullable ? "YES" : `<span class="chip">NOT NULL</span>`}</td>
            <td class="mono">${c.default === null || c.default === undefined ? `<span class="null">NULL</span>` : esc(c.default)}</td>
            <td>${c.pk ? `<span class="pk">PK</span>` : ""}</td><td class="mono muted">${esc(c.extra || (c.auto ? "auto increment" : ""))}</td><td class="muted">${esc(c.comment)}</td>
          </tr>`).join("")}</tbody>
        </table>
        <h4 class="dbm-h">Indexes <span class="muted">${s.indexes.length}</span></h4>
        <table class="dbg plain">
          <thead><tr><th>Name</th><th>Columns</th><th>Kind</th><th>Method</th></tr></thead>
          <tbody>${s.indexes.map((x) => `<tr><td><b>${esc(x.name)}</b></td><td class="mono">${esc(x.columns.join(", "))}</td>
            <td>${x.primary ? `<span class="pk">PRIMARY</span>` : x.unique ? `<span class="chip">UNIQUE</span>` : "INDEX"}</td><td class="muted">${esc(x.type || "")}</td></tr>`).join("") || `<tr><td colspan="4" class="dbm-hint">No indexes</td></tr>`}</tbody>
        </table>
        <h4 class="dbm-h">Foreign keys <span class="muted">${s.foreign_keys.length}</span></h4>
        <table class="dbg plain">
          <thead><tr><th>Name</th><th>Columns</th><th>References</th><th>On update</th><th>On delete</th></tr></thead>
          <tbody>${s.foreign_keys.map((f) => `<tr><td><b>${esc(f.name)}</b></td><td class="mono">${esc(f.columns.join(", "))}</td>
            <td class="mono">${esc(f.ref_table)}(${esc(f.ref_columns.join(", "))})</td><td>${esc(f.on_update || "")}</td><td>${esc(f.on_delete || "")}</td></tr>`).join("") || `<tr><td colspan="5" class="dbm-hint">No foreign keys</td></tr>`}</tbody>
        </table>
      </div>`;
  }

  /* cell editing */
  function startEdit(td) {
    const t = tab();
    if (!t?.data || t.data.view) return;
    const tr = td.closest("tr");
    const isNew = tr.dataset.new !== undefined;
    const colName = isNew ? td.dataset.newCell : t.data.columns[+td.dataset.cell].name;
    const col = t.data.columns.find((c) => c.name === colName);
    if (col.binary) return toast("error", "Binary values can't be edited here", "Use the SQL editor.");
    const ri = isNew ? +tr.dataset.new : +tr.dataset.row;
    if (!isNew && t.deletes.has(ri)) return;
    let value;
    if (isNew) value = t.inserts[ri][colName];
    else {
      const edits = t.edits.get(ri) || {};
      value = Object.prototype.hasOwnProperty.call(edits, colName) ? edits[colName] : t.data.rows[ri][+td.dataset.cell];
    }
    const truncated = !isNew && t.data.truncated.some(([r, c]) => r === ri && c === +td.dataset.cell) && !(t.edits.get(ri) || {})[colName];
    const long = typeof value === "string" && (value.length > 80 || value.includes("\n"));
    td.classList.add("editing");
    td.innerHTML = long || truncated
      ? `<textarea class="cell-input mono" rows="4" spellcheck="false"></textarea>`
      : `<input class="cell-input mono" spellcheck="false" autocomplete="off">`;
    const input = $(".cell-input", td);
    input.value = value === null || value === undefined ? "" : String(value);
    input.placeholder = value === null ? "NULL" : "";
    input.dataset.wasNull = value === null || value === undefined ? "1" : "";
    input.focus();
    input.select();
    if (truncated) {
      input.disabled = true;
      LD.call("db_cell", { conn: t.conn, database: t.db, table: t.table, key: rowKey(t, ri), column: colName })
        .then((res) => { input.value = res.value ?? ""; input.disabled = false; input.focus(); })
        .catch((err) => { toast("error", "Couldn't load the full value", err.message); renderMain(); });
    }
    const finish = (commit, move = 0) => {
      if (!td.classList.contains("editing")) return;
      td.classList.remove("editing");
      if (commit) {
        const raw = input.value;
        const newValue = raw === "" && input.dataset.wasNull ? null : raw;
        setCell(t, isNew, ri, colName, newValue, td);
      }
      renderMain();
      if (move) {
        const cells = $$(`#dbm-content tr[data-${isNew ? "new" : "row"}="${ri}"] td[data-${isNew ? "new-cell" : "cell"}]`);
        const index = cells.findIndex((c) => (isNew ? c.dataset.newCell === colName : t.data.columns[+c.dataset.cell].name === colName));
        const next = cells[index + move];
        if (next) startEdit(next);
      }
    };
    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); finish(false); }
      else if (e.key === "Enter" && (input.tagName === "INPUT" || e.ctrlKey)) { e.preventDefault(); finish(true); }
      else if (e.key === "Tab") { e.preventDefault(); finish(true, e.shiftKey ? -1 : 1); }
    });
    input.addEventListener("blur", () => setTimeout(() => finish(true), 0));
  }

  function setCell(t, isNew, ri, colName, value) {
    if (isNew) {
      t.inserts[ri][colName] = value;
      return renderTabs();
    }
    const colIndex = t.data.columns.findIndex((c) => c.name === colName);
    const original = t.data.rows[ri][colIndex];
    const edits = t.edits.get(ri) || {};
    if (value === original || (original !== null && value !== null && String(original) === value)) delete edits[colName];
    else edits[colName] = value;
    Object.keys(edits).length ? t.edits.set(ri, edits) : t.edits.delete(ri);
    renderTabs();
  }

  function rowKey(t, ri) {
    const d = t.data;
    const row = d.rows[ri];
    const key = {};
    if (d.identity.length) {
      for (const name of d.identity) key[name] = row[d.columns.findIndex((c) => c.name === name)];
    } else {
      const cut = new Set(d.truncated.filter(([r]) => r === ri).map(([, c]) => c));
      d.columns.forEach((c, i) => { if (!c.binary && !cut.has(i)) key[c.name] = row[i]; });
    }
    return key;
  }

  async function saveChanges(t) {
    if (!pendingCount(t)) return;
    const matchAll = !t.data.identity.length;
    const changes = {
      deletes: [...t.deletes].map((ri) => ({ key: rowKey(t, ri), match_all: matchAll })),
      updates: [...t.edits].filter(([ri]) => !t.deletes.has(ri)).map(([ri, values]) => ({ key: rowKey(t, ri), values, match_all: matchAll })),
      inserts: t.inserts,
    };
    try {
      const res = await LD.call("db_apply", { conn: t.conn, database: t.db, table: t.table, changes });
      t.edits = new Map(); t.inserts = []; t.deletes = new Set();
      const parts = [res.inserted && `${res.inserted} added`, res.updated && `${res.updated} updated`, res.deleted && `${res.deleted} deleted`].filter(Boolean);
      toast("success", `Saved ${t.table}`, parts.join(", "));
      renderTabs();
      await loadRows(t);
    } catch (err) {
      toast("error", "Nothing was saved", err.message);
    }
  }

  /* ── query tab ──────────────────────────────────────────── */
  function queryTab(t) {
    const c = conn(t.conn);
    const dbs = (S.tree[t.conn]?.databases || []).filter((d) => S.showSystem || !d.system || d.name === t.db);
    return `
      <div class="dbm-query">
        <div class="dbm-bar">
          <select data-query-conn class="sm">${S.conns.map((x) => `<option value="${esc(x.id)}" ${x.id === t.conn ? "selected" : ""}>${esc(x.name)}</option>`).join("")}</select>
          ${c?.driver === "sqlite" ? "" : `<select data-query-db class="sm"><option value="">(no database)</option>${dbs.map((d) => `<option ${d.name === t.db ? "selected" : ""}>${esc(d.name)}</option>`).join("")}</select>`}
          <span class="spacer"></span>
          <div id="dbm-query-bar">${queryBar(t)}</div>
        </div>
        <textarea class="sql-editor mono" data-tab="${t.id}" spellcheck="false" placeholder="SELECT * FROM users LIMIT 100;&#10;&#10;Ctrl+Enter runs the selection, or everything."></textarea>
        <div class="dbm-results" id="dbm-query-results">${queryResults(t)}</div>
      </div>`;
  }

  function queryBar(t) {
    return `<button class="btn sm primary" data-db="run-query" ${t.running ? "disabled" : ""}>${icon("play")}${t.running ? "Running…" : "Run"} <kbd>Ctrl ↵</kbd></button>`;
  }

  function queryResults(t) {
    if (t.running) return `<div class="dbm-hint"><span class="spin-dot"></span>Running…</div>`;
    if (!t.results) return `<div class="dbm-hint">Results show up here.</div>`;
    const results = t.results;
    const index = Math.min(t.resultIndex, results.length - 1);
    const r = results[index];
    const tabs = results.length > 1 ? `<div class="seg sm result-tabs">${results.map((x, i) => `<button class="${i === index ? "active" : ""}" data-result="${i}">${x.error ? "⚠ Error" : x.columns ? `Result ${i + 1}` : `Query ${i + 1}`}</button>`).join("")}</div>` : "";
    let body;
    if (r.error) body = `<div class="query-msg error">${icon("alert")}<div><b>${esc(r.error)}</b><small class="mono">${esc(r.sql)}</small></div></div>`;
    else if (!r.columns) body = `<div class="query-msg ok">${icon("check")}<div><b>${r.affected >= 0 ? `${r.affected} row${r.affected === 1 ? "" : "s"} affected` : "Done"}</b><small class="mono">${esc(r.sql)} · ${r.ms} ms</small></div></div>`;
    else if (r.dropped) body = `<div class="dbm-hint">Rows released to save memory — run the query again.</div>`;
    else body = `
      <div class="dbm-grid-wrap"><table class="dbg">
        <thead><tr><th class="rn">#</th>${r.columns.map((c) => `<th><span>${esc(c)}</span></th>`).join("")}</tr></thead>
        <tbody>${r.rows.map((row, i) => `<tr><td class="rn">${i + 1}</td>${row.map((v) => `<td class="${typeof v === "number" ? "num" : ""}">${display(v)}</td>`).join("")}</tr>`).join("") || `<tr><td colspan="${r.columns.length + 1}" class="dbm-hint">No rows</td></tr>`}</tbody>
      </table></div>
      <div class="dbm-foot"><span class="muted">${r.rows.length}${r.more ? "+" : ""} row${r.rows.length === 1 ? "" : "s"} · ${r.ms} ms${r.more ? " · showing the first 1000" : ""}</span></div>`;
    return tabs + body;
  }

  async function runQuery(t) {
    const area = $(".sql-editor");
    if (area) t.sql = area.value;
    const selected = area && area.selectionEnd > area.selectionStart ? area.value.slice(area.selectionStart, area.selectionEnd) : t.sql;
    if (!selected.trim()) return toast("error", "Write a query first");
    t.running = true;
    renderMain();
    try {
      const res = await LD.call("db_query", { conn: t.conn, database: t.db, sql: selected });
      t.results = res.results;
      const firstError = res.results.findIndex((r) => r.error);
      const lastGrid = res.results.map((r, i) => (r.columns ? i : -1)).filter((i) => i >= 0).pop();
      t.resultIndex = firstError >= 0 ? firstError : lastGrid ?? res.results.length - 1;
      if (/\b(create|drop|alter|rename)\b/i.test(selected) && S.tree[t.conn]?.dbs[t.db]) openDb(t.conn, t.db, true);
    } catch (err) {
      t.results = [{ error: err.message, sql: selected.slice(0, 120) }];
      t.resultIndex = 0;
    }
    t.running = false;
    renderMain();
  }

  /* ── connections ────────────────────────────────────────── */
  async function connModal(existing = {}) {
    if (!S.servers.length) {
      try { S.servers = (await LD.call("servers")).servers; } catch { S.servers = []; }
    }
    const driver = existing.driver || "mysql";
    openModal(`
      <form class="modal" id="conn-form" novalidate>
        <div class="modal-header"><h2>${existing.id ? "Edit connection" : "New connection"}</h2>
          <p>Saved to your config folder, readable only by you.</p></div>
        <div class="modal-body">
          <div class="segmented">${Object.entries(DRIVERS).map(([k, v]) => `<button type="button" class="segment ${k === driver ? "active" : ""}" data-driver="${k}">${v}</button>`).join("")}</div>
          <input type="hidden" name="driver" value="${esc(driver)}">
          <label class="field"><span>Name</span><input name="name" value="${esc(existing.name || "")}" placeholder="Production read replica"></label>
          <div data-net>
            <div class="grid-2">
              <label class="field"><span>Host</span><input name="host" value="${esc(existing.host || "127.0.0.1")}" spellcheck="false"></label>
              <label class="field"><span>Port</span><input name="port" value="${esc(existing.port || "")}" placeholder="${driver === "pgsql" ? 5432 : 3306}" inputmode="numeric"></label>
              <label class="field"><span>User</span><input name="user" value="${esc(existing.user || "")}" spellcheck="false" autocomplete="off"></label>
              <label class="field"><span>Password</span><input name="password" type="password" placeholder="${existing.has_password ? "(unchanged)" : ""}" autocomplete="new-password"></label>
            </div>
            <label class="field"><span>Default database <small>(optional)</small></span><input name="database" value="${esc(existing.database || "")}" spellcheck="false"></label>
            <label class="field"><span>Connect through SSH <small>— the host above is as seen from that server</small></span>
              <select name="server"><option value="">Direct connection</option>${S.servers.map((s) => `<option value="${esc(s.id)}" ${s.id === existing.server ? "selected" : ""}>${esc(s.name)} (${esc(s.host)})</option>`).join("")}</select></label>
          </div>
          <label class="field" data-file><span>Database file</span>
            <span class="input-group" style="width:100%"><input name="file" value="${esc(existing.file || "")}" spellcheck="false" placeholder="/path/to/database.sqlite"><button type="button" class="btn" data-pick-sqlite>Browse</button></span></label>
          <div class="test-result" id="conn-test"></div>
        </div>
        <div class="modal-footer">
          ${existing.id ? `<button type="button" class="btn danger" data-remove style="margin-right:auto">${icon("trash")}Remove</button>` : ""}
          <button type="button" class="btn" data-test>${icon("pulse")}Test</button>
          <button type="button" class="btn" data-dismiss>Cancel</button>
          <button type="submit" class="btn primary">${existing.id ? "Save" : `${icon("plus")}Add`}</button>
        </div>
      </form>`, (root) => {
      const form = $("#conn-form", root);
      const f = form.elements;
      const sync = () => {
        const sqlite = f.driver.value === "sqlite";
        $("[data-net]", form).hidden = sqlite;
        $("[data-file]", form).hidden = !sqlite;
        f.port.placeholder = f.driver.value === "pgsql" ? "5432" : "3306";
      };
      $$("[data-driver]", form).forEach((b) => b.addEventListener("click", () => {
        $$("[data-driver]", form).forEach((x) => x.classList.toggle("active", x === b));
        f.driver.value = b.dataset.driver;
        sync();
      }));
      const payload = () => ({
        id: existing.id, name: f.name.value, driver: f.driver.value, host: f.host.value, port: f.port.value,
        user: f.user.value, password: f.password.value === "" && existing.has_password ? null : f.password.value,
        database: f.database.value, server: f.server.value, file: f.file.value,
      });
      $("[data-dismiss]", form).addEventListener("click", closeModal);
      $("[data-pick-sqlite]", form).addEventListener("click", async () => {
        const path = await LD.call("db_pick_sqlite", { current: f.file.value }).catch(() => "");
        if (path) { f.file.value = path; if (!f.name.value) f.name.value = path.split(/[\\/]/).pop(); }
      });
      $("[data-test]", form).addEventListener("click", async () => {
        const out = $("#conn-test", form);
        out.className = "test-result";
        out.innerHTML = `<span class="spin-dot"></span>Connecting…`;
        try {
          const res = await LD.call("db_test", { ...payload(), name: payload().name || "test" });
          out.className = "test-result ok";
          out.innerHTML = `${icon("check")}Connected · ${esc(res.version)} · ${res.ms} ms`;
        } catch (err) {
          out.className = "test-result error";
          out.innerHTML = `${icon("alert")}${esc(err.message)}`;
        }
      });
      $("[data-remove]", form)?.addEventListener("click", async () => {
        closeModal();
        if (!(await confirmModal({ title: `Remove ${existing.name}?`, message: "Only the saved connection is removed; the database is not touched.", confirm: "Remove", danger: true }))) return;
        await LD.call("db_remove", { id: existing.id });
        S.tabs.filter((t) => t.conn === existing.id).forEach((t) => closeTab(t.id));
        delete S.tree[existing.id];
        await loadConns();
        render();
      });
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const saved = await LD.call("db_save", payload());
          closeModal();
          delete S.tree[saved.id];
          await loadConns();
          render();
          openConn(saved.id);
        } catch (err) {
          toast("error", err.message);
        }
      });
      sync();
    });
  }

  /* ── context menu ───────────────────────────────────────── */
  function showMenu(x, y, items) {
    hideMenu();
    menuEl = document.createElement("div");
    menuEl.className = "ctx-menu";
    menuEl.innerHTML = items.map((it, i) => it === "-" ? `<hr>` : `<button data-mi="${i}" class="${it.danger ? "danger" : ""}" ${it.disabled ? "disabled" : ""}>${it.icon ? icon(it.icon) : ""}${esc(it.label)}</button>`).join("");
    document.body.append(menuEl);
    const rect = menuEl.getBoundingClientRect();
    menuEl.style.left = `${Math.min(x, innerWidth - rect.width - 8)}px`;
    menuEl.style.top = `${Math.min(y, innerHeight - rect.height - 8)}px`;
    menuEl.addEventListener("click", (e) => {
      const b = e.target.closest("[data-mi]");
      if (!b) return;
      const item = items[+b.dataset.mi];
      hideMenu();
      item.run();
    });
  }
  function hideMenu() { menuEl?.remove(); menuEl = null; }

  function connMenu(c) {
    const node = S.tree[c.id];
    return [
      { label: node?.open ? "Refresh" : "Connect", icon: "refresh", run: () => openConn(c.id) },
      { label: "New query", icon: "terminal", run: () => openTab({ kind: "query", conn: c.id, db: c.database || node?.default || (c.driver === "sqlite" ? "main" : "") }) },
      ...(c.driver !== "sqlite" ? [{ label: "New database…", icon: "plus", run: () => createDbModal(c) }] : []),
      "-",
      ...(c.source === "saved" ? [{ label: "Edit connection…", icon: "edit", run: () => connModal(c) }] : []),
      ...(c.source === "site" ? [{ label: "Edit project .env", icon: "file", run: () => { setView("sites"); openDrawer(c.site, "env"); } }] : []),
      ...(c.source !== "saved" ? [{ label: "Save as connection…", icon: "plus", run: () => connModal({ ...c, id: undefined, name: `${c.name} copy`, source: "saved" }) }] : []),
      { label: "Disconnect", icon: "power", disabled: !c.open, run: async () => {
        await LD.call("db_close", { id: c.id });
        c.open = false;
        if (S.tree[c.id]) S.tree[c.id].open = false;
        renderTree();
      } },
    ];
  }

  function dbMenu(c, db) {
    return [
      { label: "Open", icon: "database", run: () => openTab({ kind: "db", conn: c.id, db }) },
      { label: "New query", icon: "terminal", run: () => openTab({ kind: "query", conn: c.id, db }) },
      { label: "Refresh", icon: "refresh", run: () => openDb(c.id, db, true) },
      "-",
      { label: "Export as SQL…", icon: "download", run: () => exportData(c.id, db, [], "sql") },
      { label: "Import .sql file…", icon: "upload", run: () => importSql(c.id, db) },
      ...(c.driver !== "sqlite" ? ["-", { label: "Drop database…", icon: "trash", danger: true, run: () => dropDb(c, db) }] : []),
    ];
  }

  function tableMenu(c, db, table) {
    const meta = S.tree[c.id]?.dbs[db]?.tables?.find((t) => t.name === table) || {};
    return [
      { label: "Open", icon: "grid", run: () => openTab({ kind: "table", conn: c.id, db, table }) },
      { label: "Structure", icon: "layers", run: () => { openTab({ kind: "table", conn: c.id, db, table }); tab().sub = "structure"; renderMain(); } },
      { label: "Query this table", icon: "terminal", run: () => openTab({ kind: "query", conn: c.id, db, sql: `SELECT * FROM ${q(c.driver, table)} LIMIT 100;` }) },
      "-",
      { label: "Export as SQL…", icon: "download", run: () => exportData(c.id, db, [table], "sql") },
      { label: "Export as CSV…", icon: "download", run: () => exportData(c.id, db, [table], "csv") },
      { label: "Export as JSON…", icon: "download", run: () => exportData(c.id, db, [table], "json") },
      "-",
      { label: "Rename…", icon: "rename", run: () => renameTable(c, db, table) },
      ...(meta.view ? [] : [{ label: "Empty table…", icon: "x", danger: true, run: () => tableOp(c, db, table, "truncate") }]),
      { label: `Drop ${meta.view ? "view" : "table"}…`, icon: "trash", danger: true, run: () => tableOp(c, db, table, "drop") },
    ];
  }

  function cellMenu(t, ri, colIndex) {
    const d = t.data;
    const col = d.columns[colIndex];
    const row = d.rows[ri];
    const value = (t.edits.get(ri) || {})[col.name] ?? row[colIndex];
    const asObject = Object.fromEntries(d.columns.filter((c) => !c.hidden).map((c) => [c.name, row[d.columns.indexOf(c)]]));
    return [
      { label: "Copy value", icon: "copy", run: () => copyText(value === null ? "NULL" : String(value)) },
      { label: "Copy row as JSON", icon: "copy", run: () => copyText(JSON.stringify(asObject, null, 2)) },
      { label: "Copy row as INSERT", icon: "copy", run: () => {
        const cols = Object.keys(asObject);
        const vals = Object.values(asObject).map((v) => v === null ? "NULL" : typeof v === "number" ? v : `'${String(v).replace(/'/g, "''")}'`);
        copyText(`INSERT INTO ${q(conn(t.conn).driver, t.table)} (${cols.map((c) => q(conn(t.conn).driver, c)).join(", ")}) VALUES (${vals.join(", ")});`);
      } },
      "-",
      { label: `Filter: ${col.name} = this`, icon: "search", run: () => {
        t.where = value === null ? `${q(conn(t.conn).driver, col.name)} IS NULL` : `${q(conn(t.conn).driver, col.name)} = '${String(value).replace(/'/g, "''")}'`;
        loadRows(t, { keepPage: false });
      } },
      ...(d.view ? [] : [
        { label: "Set NULL", icon: "x", disabled: !col.nullable || col.binary, run: () => { setCell(t, false, ri, col.name, null); renderMain(); } },
        { label: t.deletes.has(ri) ? "Restore row" : "Delete row", icon: "trash", danger: !t.deletes.has(ri), run: () => {
          t.deletes.has(ri) ? t.deletes.delete(ri) : t.deletes.add(ri);
          renderTabs(); renderMain();
        } },
      ]),
    ];
  }

  /* ── operations ─────────────────────────────────────────── */
  function exportData(connId, db, tables, format) {
    LD.call("db_export", { conn: connId, database: db, tables, format }).then((started) => {
      if (started) toast("success", "Export started", "You'll get a message when it's done.");
    }).catch((err) => toast("error", "Export failed", err.message));
  }

  async function importSql(connId, db) {
    if (!(await confirmModal({ title: `Import into ${db}?`, message: `Statements in the file run against <b>${esc(db)}</b> on ${esc(conn(connId)?.name)}. Dumps usually drop and recreate their tables.`, confirm: "Choose file…" }))) return;
    LD.call("db_import", { conn: connId, database: db }).then((started) => {
      if (started) toast("success", "Import started");
    }).catch((err) => toast("error", "Import failed", err.message));
  }

  function createDbModal(c) {
    openModal(`
      <form class="modal sm" id="newdb-form">
        <div class="modal-header"><h2>New database</h2><p>On ${esc(c.name)}</p></div>
        <div class="modal-body">
          <label class="field"><span>Name</span><input name="name" placeholder="shop" spellcheck="false" autocomplete="off"></label>
          ${c.driver !== "pgsql" ? `<div class="grid-2">
            <label class="field"><span>Charset</span><input name="charset" value="utf8mb4"></label>
            <label class="field"><span>Collation</span><input name="collation" value="utf8mb4_unicode_ci"></label></div>` : ""}
        </div>
        <div class="modal-footer"><button type="button" class="btn" data-dismiss>Cancel</button><button type="submit" class="btn primary">Create</button></div>
      </form>`, (root) => {
      const form = $("#newdb-form", root);
      $("[data-dismiss]", form).addEventListener("click", closeModal);
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const name = form.elements.name.value.trim();
        try {
          await LD.call("db_create_database", { conn: c.id, name, charset: form.elements.charset?.value, collation: form.elements.collation?.value });
          closeModal();
          toast("success", `Database ${name} created`);
          await openConn(c.id);
          openDb(c.id, name);
        } catch (err) {
          toast("error", "Couldn't create the database", err.message);
        }
      });
    });
  }

  async function dropDb(c, db) {
    if (!(await confirmModal({ title: `Drop ${db}?`, danger: true, confirm: "Drop database", requireText: db,
      message: `Permanently deletes <b>${esc(db)}</b> and every table in it on ${esc(c.name)}.` }))) return;
    try {
      await LD.call("db_drop_database", { conn: c.id, name: db });
      S.tabs.filter((t) => t.conn === c.id && t.db === db).forEach((t) => { t.edits = new Map(); t.inserts = []; t.deletes = new Set(); closeTab(t.id); });
      toast("success", `Dropped ${db}`);
      openConn(c.id);
    } catch (err) {
      toast("error", "Couldn't drop it", err.message);
    }
  }

  async function tableOp(c, db, table, op) {
    const verb = op === "drop" ? "Drop" : "Empty";
    if (!(await confirmModal({ title: `${verb} ${table}?`, danger: true, confirm: verb, requireText: op === "drop" ? table : "",
      message: op === "drop" ? `Permanently deletes <b>${esc(table)}</b> and its data.` : `Deletes every row in <b>${esc(table)}</b>. The table stays.` }))) return;
    try {
      await LD.call("db_table_op", { conn: c.id, database: db, table, op });
      toast("success", `${verb === "Drop" ? "Dropped" : "Emptied"} ${table}`);
      if (op === "drop") S.tabs.filter((t) => t.kind === "table" && t.conn === c.id && t.db === db && t.table === table).forEach((t) => { t.edits = new Map(); t.inserts = []; t.deletes = new Set(); closeTab(t.id); });
      else S.tabs.filter((t) => t.kind === "table" && t.table === table && t.conn === c.id).forEach((t) => loadRows(t));
      openDb(c.id, db, true);
    } catch (err) {
      toast("error", `Couldn't ${verb.toLowerCase()} ${table}`, err.message);
    }
  }

  async function renameTable(c, db, table) {
    const target = await promptModal(`Rename ${table}`, "New name", table);
    if (!target || target === table) return;
    try {
      await LD.call("db_table_op", { conn: c.id, database: db, table, op: "rename", target });
      S.tabs.filter((t) => t.kind === "table" && t.conn === c.id && t.db === db && t.table === table).forEach((t) => { t.table = target; t.data = null; });
      openDb(c.id, db, true);
      renderTabs();
      renderMain();
    } catch (err) {
      toast("error", "Couldn't rename", err.message);
    }
  }

  /* ── events ─────────────────────────────────────────────── */

  document.addEventListener("click", async (e) => {
    if (menuEl && !menuEl.contains(e.target)) hideMenu();
    const t = e.target;
    if (!inDb(t)) return;
    let el;

    if ((el = t.closest("[data-close-tab]"))) { e.stopPropagation(); return closeTab(el.dataset.closeTab); }
    if ((el = t.closest("[data-tab-id]"))) return activate(el.dataset.tabId);
    if ((el = t.closest("[data-open-conn]"))) return openConn(el.dataset.openConn);
    if ((el = t.closest("[data-menu]"))) {
      e.stopPropagation();
      const node = el.closest("[data-conn]");
      const c = conn(node.dataset.conn);
      const r = el.getBoundingClientRect();
      const items = el.dataset.menu === "conn" ? connMenu(c) : el.dataset.menu === "db" ? dbMenu(c, node.dataset.dbname) : tableMenu(c, node.dataset.dbname, node.dataset.table);
      return showMenu(r.left, r.bottom + 4, items);
    }

    const action = t.closest("[data-db]")?.dataset.db;
    const current = tab();
    switch (action) {
      case "new-conn": return connModal();
      case "refresh-conns": await loadConns(true); for (const id of Object.keys(S.tree)) if (S.tree[id].open && conn(id)) openConn(id, { quiet: true }); return render();
      case "show-system": S.showSystem = true; return renderTree();
      case "show-all": S.tree[t.closest("[data-conn]").dataset.conn].showAll = true; return renderTree();
      case "query-here": {
        e.stopPropagation();
        const node = t.closest("[data-conn]");
        return openTab({ kind: "query", conn: node.dataset.conn, db: node.dataset.dbname });
      }
      case "new-query": {
        const base = current || { conn: S.conns[0]?.id, db: S.conns[0]?.database || "" };
        if (!base.conn) return toast("error", "Add a connection first");
        return openTab({ kind: "query", conn: base.conn, db: base.db || "" });
      }
      case "query-db": return openTab({ kind: "query", conn: current.conn, db: current.db });
      case "refresh-db": return openDb(current.conn, current.db, true);
      case "export-db": return exportData(current.conn, current.db, [], "sql");
      case "import": return importSql(current.conn, current.db);
      case "copy-ddl": return copyText(current.structure?.ddl || "");
      case "reload":
        if (pendingCount(current) && !(await confirmModal({ title: "Discard changes?", message: "Refreshing drops your unsaved edits.", confirm: "Discard", danger: true }))) return;
        current.edits = new Map(); current.inserts = []; current.deletes = new Set();
        renderTabs();
        return loadRows(current);
      case "add-row": current.inserts.unshift({}); renderTabs(); renderMain(); {
        const first = $("#dbm-content tr.new td[data-new-cell]");
        const visible = current.data.columns.filter((c) => !c.hidden);
        const target = visible.find((c) => !c.auto);
        const cell = target ? $(`#dbm-content tr[data-new="0"] td[data-new-cell="${CSS.escape(target.name)}"]`) : first;
        if (cell) startEdit(cell);
      }
        return;
      case "drop-new": current.inserts.splice(+t.closest("[data-new]").dataset.new, 1); renderTabs(); return renderMain();
      case "delete-rows": current.selected.forEach((ri) => current.deletes.add(ri)); current.selected = new Set(); renderTabs(); return renderMain();
      case "discard": current.edits = new Map(); current.inserts = []; current.deletes = new Set(); renderTabs(); return renderMain();
      case "save": return saveChanges(current);
      case "export-table": return showMenu(e.clientX, e.clientY, ["sql", "csv", "json"].map((f) => ({ label: `Export as ${f.toUpperCase()}…`, icon: "download", run: () => exportData(current.conn, current.db, [current.table], f) })));
      case "run-query": return runQuery(current);
    }

    if ((el = t.closest("[data-node]")) && !t.closest("button")) {
      const kind = el.dataset.node;
      const id = el.dataset.conn;
      if (kind === "conn") {
        const node = S.tree[id];
        if (node?.open && !node.error) { node.open = false; return renderTree(); }
        return openConn(id);
      }
      if (kind === "db") {
        const dbn = S.tree[id].dbs[el.dataset.dbname];
        if (dbn?.open) { dbn.open = false; return renderTree(); }
        return openDb(id, el.dataset.dbname);
      }
      if (kind === "table") return openTab({ kind: "table", conn: id, db: el.dataset.dbname, table: el.dataset.table });
    }

    if ((el = t.closest("[data-sub]"))) { current.sub = el.dataset.sub; return renderMain(); }
    if ((el = t.closest("[data-result]"))) { current.resultIndex = +el.dataset.result; return renderMain(); }
    if ((el = t.closest("[data-sort]"))) {
      const col = el.dataset.sort;
      current.dir = current.sort === col && current.dir === "ASC" ? "DESC" : "ASC";
      current.sort = col;
      return loadRows(current);
    }
    if ((el = t.closest("[data-page]"))) {
      const d = current.data;
      current.page = { first: 1, prev: d.page - 1, next: d.page + 1, last: d.pages }[el.dataset.page];
      return loadRows(current);
    }
    if (t.closest("[data-select-all]")) {
      const all = current.data.rows.map((_, i) => i);
      current.selected = current.selected.size === all.length ? new Set() : new Set(all);
      return renderMain();
    }
    if ((el = t.closest("[data-select-row]"))) {
      const ri = +el.closest("tr").dataset.row;
      if (e.shiftKey && current.lastSelected !== undefined) {
        const [a, b] = [current.lastSelected, ri].sort((x, y) => x - y);
        for (let i = a; i <= b; i++) current.selected.add(i);
      } else if (e.ctrlKey || e.metaKey) {
        current.selected.has(ri) ? current.selected.delete(ri) : current.selected.add(ri);
      } else {
        current.selected = current.selected.has(ri) && current.selected.size === 1 ? new Set() : new Set([ri]);
      }
      current.lastSelected = ri;
      return renderMain();
    }
  });

  document.addEventListener("dblclick", (e) => {
    const td = e.target.closest("#view-database td[data-cell], #view-database td[data-new-cell]");
    if (td && !td.classList.contains("editing")) startEdit(td);
  });

  document.addEventListener("contextmenu", (e) => {
    const t = e.target;
    if (!inDb(t)) return;
    const current = tab();
    const td = t.closest("td[data-cell]");
    if (td && current?.kind === "table") {
      e.preventDefault();
      return showMenu(e.clientX, e.clientY, cellMenu(current, +td.closest("tr").dataset.row, +td.dataset.cell));
    }
    const node = t.closest("[data-node]");
    if (node) {
      e.preventDefault();
      const c = conn(node.dataset.conn);
      const items = node.dataset.node === "conn" ? connMenu(c) : node.dataset.node === "db" ? dbMenu(c, node.dataset.dbname) : tableMenu(c, node.dataset.dbname, node.dataset.table);
      showMenu(e.clientX, e.clientY, items);
    }
  });

  document.addEventListener("submit", (e) => {
    if (!e.target.matches("#view-database [data-where-form]")) return;
    e.preventDefault();
    const t = tab();
    t.where = e.target.elements.where.value.trim();
    loadRows(t, { keepPage: false });
  });

  let searchTimer = null;
  document.addEventListener("input", (e) => {
    const t = e.target;
    if (t.matches("#view-database [data-db-filter]")) {
      S.filter = t.value;
      return renderTree();
    }
    if (t.matches("#view-database [data-row-search]")) {
      clearTimeout(searchTimer);
      searchTimer = setTimeout(() => {
        const current = tab();
        current.search = t.value;
        loadRows(current, { keepPage: false }).then(() => {
          const box = $("#view-database [data-row-search]");
          if (box) { box.focus(); box.setSelectionRange(box.value.length, box.value.length); }
        });
      }, 350);
    }
    if (t.matches("#view-database .sql-editor")) {
      const current = tab();
      if (current?.kind === "query") current.sql = t.value;
    }
  });

  document.addEventListener("change", async (e) => {
    const t = e.target;
    if (!inDb(t)) return;
    const current = tab();
    if (t.matches("[data-page-size]")) { current.limit = +t.value; return loadRows(current, { keepPage: false }); }
    if (t.matches("[data-page-input]")) {
      current.page = Math.min(Math.max(1, +t.value || 1), current.data.pages);
      return loadRows(current);
    }
    if (t.matches("[data-query-conn]")) {
      current.conn = t.value;
      current.db = conn(t.value)?.database || (conn(t.value)?.driver === "sqlite" ? "main" : "");
      if (!S.tree[t.value]?.databases) await openConn(t.value, { quiet: true });
      $("#dbm-content").innerHTML = queryTab(current);
      $(".sql-editor").value = current.sql;
      return;
    }
    if (t.matches("[data-query-db]")) current.db = t.value;
  });

  document.addEventListener("keydown", (e) => {
    if (state.view !== "database" || !$("#modal-root").hidden) return;
    const current = tab();
    const ctrl = e.ctrlKey || e.metaKey;
    if (e.target.matches(".sql-editor")) {
      if (ctrl && e.key === "Enter") { e.preventDefault(); return runQuery(current); }
      if (e.key === "Tab") {
        e.preventDefault();
        const a = e.target;
        const s = a.selectionStart;
        a.setRangeText("  ", s, a.selectionEnd, "end");
        current.sql = a.value;
      }
      return;
    }
    if (ctrl && e.key.toLowerCase() === "s" && current?.kind === "table") { e.preventDefault(); return saveChanges(current); }
    if (ctrl && e.key.toLowerCase() === "t") { e.preventDefault(); $("[data-db='new-query']")?.click(); return; }
    if (ctrl && e.key.toLowerCase() === "w" && current) { e.preventDefault(); return closeTab(current.id); }
    if (e.key === "F5" && current?.kind === "table") { e.preventDefault(); return loadRows(current); }
    if (e.key === "Delete" && current?.kind === "table" && current.selected.size && !e.target.matches("input, textarea")) {
      e.preventDefault();
      current.selected.forEach((ri) => current.deletes.add(ri));
      current.selected = new Set();
      renderTabs();
      return renderMain();
    }
    if (e.key === "Escape") hideMenu();
  });

  window.addEventListener("blur", hideMenu);

  /* ── public ─────────────────────────────────────────────── */
  async function ensureLoaded() {
    if (!S.loaded) await loadConns();
  }

  return {
    async show() {
      render();
      await ensureLoaded();
      render();
    },
    dirty: () => S.tabs.some((t) => pendingCount(t)),
    async open(connId, db) {
      await loadConns(true);
      render();
      if (!conn(connId)) return toast("error", "Connection not found");
      await openConn(connId, { quiet: false });
      if (db) {
        await openDb(connId, db);
        openTab({ kind: "db", conn: connId, db });
      }
    },
    async openSite(name) {
      try {
        const target = await LD.call("db_for_site", { name });
        await this.open(target.conn, target.database);
      } catch (err) {
        toast("error", "No database for this project", err.message);
      }
    },
    onEvent(event) {
      if (event.type === "db-progress") {
        const el = $("#db-job");
        const text = `${event.kind === "export" ? "Exporting" : "Importing"}… ${event.count.toLocaleString()} ${event.kind === "export" ? "rows" : "statements"}`;
        if (el) el.textContent = text;
        else { const n = document.createElement("div"); n.id = "db-job"; n.className = "db-job"; n.textContent = text; document.body.append(n); }
      }
      if (event.type === "db-job") {
        $("#db-job")?.remove();
        event.ok ? toast("success", event.label, `${event.count.toLocaleString()} ${event.kind === "export" ? "rows" : "statements"}`)
                 : toast("error", event.kind === "export" ? "Export failed" : "Import failed", event.error);
        if (event.ok && event.kind === "import") {
          for (const [id, node] of Object.entries(S.tree)) for (const [db, dbn] of Object.entries(node.dbs || {})) if (dbn.open) openDb(id, db, true);
        }
      }
    },
  };
})();
window.Database = Database;
