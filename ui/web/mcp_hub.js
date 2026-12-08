"use strict";

/* ── Dedicated MCP Hub (ui/web/mcp_hub.js) ────────────────────────────────────
   Central bidirectional Model Context Protocol workspace:
   1. Connect external apps & MCP servers (stdio / Streamable HTTP / SSE) to the in-app AI
      with per-scope bindings (All, Studio, GitHub, Cloudflare, Docker & K8s) & live verification.
   2. Explore all built-in + external tools and run live interactive test calls.
   3. Manage this app's own MCP server (stdio + Streamable HTTP/SSE) and 1-click connect
      external personal assistants (Claude, Cursor, Antigravity, OpenCode, Copilot CLI, Hermes).
   4. Live MCP Activity & Diagnostics log. */

const McpHub = (() => {
  const S = {
    tab: "servers", // servers | tools | server | activity
    loaded: false,
    loading: false,
    cli: "laravel-dev",
    command: "laravel-dev mcp",
    builtinTools: [],
    clients: [],
    servers: [],
    presets: [],
    http: { running: false, enabled: false, port: 3847, url: "http://127.0.0.1:3847/mcp", token: "", token_preview: "", requests: 0 },
    activity: [],
    toolSearch: "",
    toolServerFilter: "all",
    selectedTool: null, // { server_id, server_name, name, description, inputSchema }
    testerArgs: "{}",
    testerResult: null,
    testerRunning: false,
    serverSelfTest: null,
    showHttpToken: false,
    testingId: "",
  };

  const tr = (k, fb) => (window.t ? window.t(k, fb) : fb);
  const view = () => $("#view-mcp");

  function init() {
    window.addEventListener("langchange", () => {
      const root = view();
      if (root && !root.hidden) render();
    });
  }

  async function show() {
    render();
    await refresh();
  }

  async function refresh() {
    S.loading = true;
    render();
    try {
      const res = await LD.call("mcp_hub_state");
      if (res?.ok) {
        S.cli = res.cli || "laravel-dev";
        S.command = res.command || "laravel-dev mcp";
        S.builtinTools = res.builtin_tools || [];
        S.clients = res.clients || [];
        S.servers = res.servers || [];
        S.presets = res.presets || [];
        S.http = res.http || S.http;
        S.activity = res.activity || [];
        S.loaded = true;
      }
    } catch (err) {
      toast("error", "MCP Hub", err.message);
    } finally {
      S.loading = false;
      render();
    }
  }

  function allTools() {
    const out = [];
    for (const t of S.builtinTools) {
      out.push({
        server_id: "laravel-dev",
        server_name: "Laravel Dev (Built-in)",
        name: t.name,
        description: t.description || "",
        inputSchema: t.inputSchema || { type: "object", properties: {} },
      });
    }
    for (const srv of S.servers) {
      for (const t of (srv.tools || [])) {
        out.push({
          server_id: srv.id,
          server_name: srv.name || srv.id,
          name: t.name,
          description: t.description || "",
          inputSchema: t.inputSchema || { type: "object", properties: {} },
        });
      }
    }
    return out;
  }

  function skeletonArgs(schema) {
    const props = (schema && schema.properties) || {};
    const obj = {};
    for (const [k, meta] of Object.entries(props)) {
      const tp = meta?.type || "string";
      if (tp === "integer" || tp === "number") obj[k] = meta?.default ?? 10;
      else if (tp === "boolean") obj[k] = meta?.default ?? false;
      else if (tp === "array") obj[k] = [];
      else if (tp === "object") obj[k] = {};
      else obj[k] = meta?.default ?? "";
    }
    return JSON.stringify(obj, null, 2);
  }

  function render() {
    const root = view();
    if (!root) return;

    const enabledExt = S.servers.filter((s) => s.enabled).length;
    const extTools = S.servers.filter((s) => s.enabled).reduce((n, s) => n + (s.tool_count || 0), 0);
    const totalTools = S.builtinTools.length + extTools;
    const configuredClients = S.clients.filter((c) => c.configured).length;

    root.innerHTML = `
      <header class="view-header">
        <div>
          <h1>${icon("link")} <span>${esc(tr("mcp_hub_title", "MCP Hub"))}</span></h1>
          <p class="subtitle">${esc(tr("mcp_hub_subtitle", "Connect external apps to the in-app AI via Model Context Protocol, verify connections, and expose Laravel Dev to external AI assistants."))}</p>
        </div>
        <div class="header-actions" style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="btn sm ghost" id="mcp-btn-import">${icon("upload")} <span>${esc(tr("mcp_import_json", "Import JSON"))}</span></button>
          <button type="button" class="btn sm primary" id="mcp-btn-add">${icon("plus")} <span>${esc(tr("mcp_add_server", "Add MCP Server"))}</span></button>
          <button type="button" class="btn sm icon-btn ghost" id="mcp-btn-refresh" title="${esc(tr("refresh", "Refresh"))}">${icon("refresh", S.loading ? "spin" : "")}</button>
        </div>
      </header>

      <div class="gh-sub-nav">
        <button type="button" class="tab-btn ${S.tab === "servers" ? "active" : ""}" data-mcp-tab="servers">
          ${icon("link")} <span>${esc(tr("mcp_tab_servers", "Connected Apps & Servers"))}</span>
          <span class="chip sm">${S.servers.length}</span>
        </button>
        <button type="button" class="tab-btn ${S.tab === "tools" ? "active" : ""}" data-mcp-tab="tools">
          ${icon("wrench")} <span>${esc(tr("mcp_tab_tools", "Tools Explorer & Tester"))}</span>
          <span class="chip sm">${totalTools}</span>
        </button>
        <button type="button" class="tab-btn ${S.tab === "server" ? "active" : ""}" data-mcp-tab="server">
          ${icon("server")} <span>${esc(tr("mcp_tab_this_server", "This App as MCP Server"))}</span>
          <span class="chip sm ${S.http.running ? "ok" : ""}">${S.http.running ? "HTTP ON" : "stdio"}</span>
        </button>
        <button type="button" class="tab-btn ${S.tab === "activity" ? "active" : ""}" data-mcp-tab="activity">
          ${icon("activity")} <span>${esc(tr("mcp_tab_activity", "Activity & Diagnostics"))}</span>
          <span class="chip sm">${S.activity.length}</span>
        </button>
      </div>

      <div class="view-body" style="display:flex;flex-direction:column;gap:16px">
        <div class="gh-stat-grid">
          <div class="card gh-stat-card">
            <span class="gh-stat-label">${icon("link")} ${esc(tr("mcp_stat_ext", "External MCP Servers"))}</span>
            <b class="gh-stat-val">${enabledExt} <small class="muted" style="font-size:12px">/ ${S.servers.length}</small></b>
          </div>
          <div class="card gh-stat-card">
            <span class="gh-stat-label">${icon("wrench")} ${esc(tr("mcp_stat_tools", "Available Tools"))}</span>
            <b class="gh-stat-val" style="color:var(--accent)">${totalTools}</b>
          </div>
          <div class="card gh-stat-card">
            <span class="gh-stat-label">${icon("server")} ${esc(tr("mcp_stat_http", "HTTP/SSE Bridge"))}</span>
            <b class="gh-stat-val" style="color:${S.http.running ? "var(--green)" : "var(--muted)"}">${S.http.running ? `:${S.http.port}` : "OFF"}</b>
          </div>
          <div class="card gh-stat-card">
            <span class="gh-stat-label">${icon("sparkles")} ${esc(tr("mcp_stat_clients", "Connected AI Clients"))}</span>
            <b class="gh-stat-val">${configuredClients} <small class="muted" style="font-size:12px">/ ${S.clients.length}</small></b>
          </div>
        </div>

        ${S.tab === "servers" ? renderServersTab() : ""}
        ${S.tab === "tools" ? renderToolsTab() : ""}
        ${S.tab === "server" ? renderAppServerTab() : ""}
        ${S.tab === "activity" ? renderActivityTab() : ""}
      </div>
    `;

    bindEvents(root);
  }

  function renderServersTab() {
    const scopeLabel = (sc) => ({
      all: tr("mcp_scope_all", "All AI"),
      studio: "Studio",
      github: "GitHub",
      cloudflare: "Cloudflare",
      containers: "Docker & K8s",
    }[sc] || sc);

    return `
      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="card" style="padding:16px">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px">
            <div>
              <h3 style="margin:0;font-size:14.5px">${icon("zap")} ${esc(tr("mcp_quick_connectors", "Quick Connectors (Add Official & External Apps)"))}</h3>
              <p class="muted sm" style="margin:3px 0 0">${esc(tr("mcp_quick_connectors_desc", "Add an official MCP connector or any external application so your in-app AI can interact with it."))}</p>
            </div>
          </div>
          <div class="mcp-preset-grid">
            ${S.presets.map((p) => {
              const exists = S.servers.some((s) => s.id === p.id);
              return `
                <div class="mcp-preset-card">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
                    <b style="font-size:13px">${esc(p.name)}</b>
                    <span class="chip sm muted mono">${esc(p.transport)}</span>
                  </div>
                  <p class="muted xs" style="margin:4px 0 10px;line-height:1.45">${esc(p.description)}</p>
                  <button type="button" class="btn xs ${exists ? "ghost" : "primary"} mcp-use-preset" data-preset="${esc(p.preset_id)}">
                    ${exists ? `${icon("edit")} ${esc(tr("edit", "Configure"))}` : `${icon("plus")} ${esc(tr("mcp_connect", "Connect"))}`}
                  </button>
                </div>
              `;
            }).join("")}
          </div>
        </div>

        <div class="card" style="padding:16px">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:12px">
            <h3 style="margin:0;font-size:14.5px">${icon("link")} ${esc(tr("mcp_connected_servers", "Configured External MCP Servers"))} (${S.servers.length})</h3>
            <div style="display:flex;gap:8px">
              ${S.servers.length ? `<button type="button" class="btn xs ghost" id="mcp-verify-all">${icon("pulse")} ${esc(tr("mcp_verify_all", "Verify All"))}</button>` : ""}
            </div>
          </div>

          ${!S.servers.length ? `
            <div class="muted sm" style="text-align:center;padding:24px 12px">
              ${esc(tr("mcp_no_ext_servers", "No external MCP servers configured yet. Pick a Quick Connector above, paste a JSON config, or click Add MCP Server."))}
            </div>
          ` : `
            <div style="display:flex;flex-direction:column;gap:10px">
              ${S.servers.map((srv) => {
                const chk = srv.last_check;
                const isTesting = S.testingId === srv.id;
                const statusBadge = !chk
                  ? `<span class="chip sm muted">${esc(tr("mcp_unverified", "Not verified yet"))}</span>`
                  : chk.ok
                    ? `<span class="chip sm ok">✔ ${srv.tool_count || 0} tools · ${chk.latency_ms || 0} ms</span>`
                    : `<span class="chip sm" style="color:var(--red)">✖ ${esc((chk.error || "Failed").slice(0, 60))}</span>`;
                return `
                  <div class="mcp-server-row ${srv.enabled ? "" : "disabled"}">
                    <div style="min-width:0;flex:1">
                      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                        <b style="font-size:14px">${esc(srv.name)}</b>
                        <span class="chip sm mono">${esc(srv.transport)}</span>
                        ${statusBadge}
                        <span class="chip sm muted">${srv.permission_mode === "allow_readonly" ? "Read-only auto" : "Ask permission"}</span>
                      </div>
                      <div class="muted xs mono" style="margin-top:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
                        ${esc(srv.transport === "stdio" ? [srv.command, ...(srv.args || [])].join(" ") : srv.url)}
                      </div>
                      <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;align-items:center">
                        <span class="muted xs">${esc(tr("mcp_bound_to", "Bound to"))}:</span>
                        ${(srv.scopes || ["all"]).map((sc) => `<span class="chip sm">${esc(scopeLabel(sc))}</span>`).join("")}
                        ${srv.auth_source ? `<span class="chip sm ok">Auto Auth: ${esc(srv.auth_source)}</span>` : ""}
                      </div>
                    </div>
                    <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
                      <label class="xs" style="display:flex;align-items:center;gap:4px">
                        <input type="checkbox" class="switch mcp-srv-toggle" data-id="${esc(srv.id)}" ${srv.enabled ? "checked" : ""}>
                      </label>
                      <button type="button" class="btn xs primary mcp-srv-test" data-id="${esc(srv.id)}" ${isTesting ? "disabled" : ""}>
                        ${icon("pulse", isTesting ? "spin" : "")} <span>${esc(tr("mcp_verify", "Verify"))}</span>
                      </button>
                      <button type="button" class="btn xs ghost mcp-srv-edit" data-id="${esc(srv.id)}" title="Edit">${icon("edit")}</button>
                      <button type="button" class="btn xs ghost danger mcp-srv-del" data-id="${esc(srv.id)}" title="Delete">${icon("trash")}</button>
                    </div>
                  </div>
                `;
              }).join("")}
            </div>
          `}
        </div>
      </div>
    `;
  }

  function renderToolsTab() {
    const list = allTools().filter((t) => {
      if (S.toolServerFilter !== "all" && t.server_id !== S.toolServerFilter) return false;
      if (S.toolSearch) {
        const q = S.toolSearch.toLowerCase();
        return t.name.toLowerCase().includes(q) || t.description.toLowerCase().includes(q) || t.server_name.toLowerCase().includes(q);
      }
      return true;
    });
    const sel = S.selectedTool;
    const serverOpts = [
      { id: "all", name: tr("mcp_all_servers", "All servers") },
      { id: "laravel-dev", name: "Laravel Dev (Built-in)" },
      ...S.servers.map((s) => ({ id: s.id, name: s.name })),
    ];

    return `
      <div class="mcp-tools-grid">
        <div class="card" style="padding:14px;display:flex;flex-direction:column;gap:10px;min-height:420px">
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <input type="text" id="mcp-tool-search" class="input sm" style="flex:1" placeholder="${esc(tr("mcp_search_tools", "Search tools…"))}" value="${esc(S.toolSearch)}">
            <select id="mcp-tool-server" class="input sm" style="max-width:170px">
              ${serverOpts.map((o) => `<option value="${esc(o.id)}" ${o.id === S.toolServerFilter ? "selected" : ""}>${esc(o.name)}</option>`).join("")}
            </select>
          </div>
          <div class="mcp-tools-list">
            ${list.length ? list.map((t) => {
              const active = sel && sel.server_id === t.server_id && sel.name === t.name;
              return `
                <button type="button" class="mcp-tool-item ${active ? "active" : ""}" data-srv="${esc(t.server_id)}" data-tool="${esc(t.name)}">
                  <div style="display:flex;justify-content:space-between;gap:6px;align-items:center">
                    <b class="mono xs">${esc(t.name)}</b>
                    <span class="chip sm muted">${esc(t.server_id)}</span>
                  </div>
                  <div class="muted xs" style="margin-top:2px;text-align:start">${esc(t.description.slice(0, 100))}</div>
                </button>
              `;
            }).join("") : `<div class="muted sm" style="padding:20px;text-align:center">${esc(tr("mcp_no_tools", "No tools match. Verify an external server first to discover its tools."))}</div>`}
          </div>
        </div>

        <div class="card" style="padding:16px;display:flex;flex-direction:column;gap:12px">
          ${!sel ? `
            <div class="muted sm" style="padding:40px 16px;text-align:center">
              ${icon("wrench")}<br><br>
              ${esc(tr("mcp_pick_tool", "Select any tool on the left to inspect its schema and run a live verification test call."))}
            </div>
          ` : `
            <div>
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                <b class="mono" style="font-size:14px">${esc(sel.name)}</b>
                <span class="chip sm">${esc(sel.server_name)}</span>
              </div>
              <p class="muted sm" style="margin:6px 0 0">${esc(sel.description)}</p>
            </div>
            <label class="field" style="margin:0">
              <span>${esc(tr("mcp_tool_args", "Arguments (JSON)"))}</span>
              <textarea id="mcp-tester-args" class="input mono sm" rows="6" spellcheck="false">${esc(S.testerArgs)}</textarea>
            </label>
            <div style="display:flex;justify-content:flex-end;gap:8px">
              <button type="button" class="btn sm primary" id="mcp-run-tool-test" ${S.testerRunning ? "disabled" : ""}>
                ${icon("play")} <span>${S.testerRunning ? tr("running", "Running…") : tr("mcp_run_test", "Run Live Tool Test")}</span>
              </button>
            </div>
            ${S.testerResult ? `
              <div class="mcp-test-out ${S.testerResult.ok ? "ok" : "bad"}">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;font-size:12px">
                  <b>${S.testerResult.ok ? "✔ Success" : "✖ Error"}</b>
                  <span class="muted mono">${S.testerResult.latency_ms ?? 0} ms</span>
                </div>
                <pre class="ac-json-pre sm">${esc(S.testerResult.text || S.testerResult.error || "")}</pre>
              </div>
            ` : ""}
          `}
        </div>
      </div>
    `;
  }

  function renderAppServerTab() {
    const stdioSnippet = JSON.stringify({ mcpServers: { "laravel-dev": { command: S.cli, args: ["mcp"] } } }, null, 2);
    const httpSnippet = JSON.stringify({
      mcpServers: {
        "laravel-dev": {
          type: "http",
          url: S.http.url,
          headers: { Authorization: `Bearer ${S.http.token || "<YOUR_TOKEN>"}` },
        },
      },
    }, null, 2);

    return `
      <div style="display:flex;flex-direction:column;gap:16px">
        <div class="grid-2">
          <div class="card" style="padding:16px;display:flex;flex-direction:column;gap:10px">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
              <b>${icon("terminal")} ${esc(tr("mcp_stdio_title", "Local stdio MCP Server"))}</b>
              <button type="button" class="btn xs primary" id="mcp-hub-selftest">${icon("pulse")} ${esc(tr("mcp_test", "Test server"))}</button>
            </div>
            <p class="muted sm" style="margin:0">${esc(tr("mcp_stdio_desc", "Standard local JSON-RPC stdio transport for IDE & CLI agents."))}</p>
            <div style="display:flex;gap:6px;align-items:center;background:var(--bg);border:1px solid var(--border);padding:6px 10px;border-radius:6px">
              <code class="mono xs" style="flex:1">${esc(S.command)}</code>
              <button type="button" class="btn xs ghost" data-copy-mcp="${esc(S.command)}">${icon("copy")}</button>
            </div>
            <div style="position:relative">
              <pre class="ac-json-pre sm">${esc(stdioSnippet)}</pre>
              <button type="button" class="btn xs ghost" style="position:absolute;top:6px;inset-inline-end:6px" data-copy-mcp="${esc(stdioSnippet)}">${icon("copy")}</button>
            </div>
            ${S.serverSelfTest ? `
              <div class="status-panel ${S.serverSelfTest.ok ? "ok" : "bad"}">
                <div class="status-title">
                  <span class="dot ${S.serverSelfTest.ok ? "on" : "fail"}"></span>
                  ${S.serverSelfTest.ok
                    ? `${esc(tr("mcp_test_ok", "Server works"))} · ${S.serverSelfTest.tools} tools · ${S.serverSelfTest.projects} projects · ${S.serverSelfTest.elapsed_ms} ms`
                    : esc(S.serverSelfTest.error || "Test failed")}
                </div>
              </div>
            ` : ""}
          </div>

          <div class="card" style="padding:16px;display:flex;flex-direction:column;gap:10px">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
              <b>${icon("globe")} ${esc(tr("mcp_http_title", "Streamable HTTP / SSE MCP Server"))}</b>
              <span class="chip sm ${S.http.running ? "ok" : "muted"}">${S.http.running ? `Running · :${S.http.port}` : "Stopped"}</span>
            </div>
            <p class="muted sm" style="margin:0">${esc(tr("mcp_http_desc", "Loopback-only HTTP endpoint (127.0.0.1) protected by Bearer token for external personal assistants, n8n, OpenWebUI, and Hermes."))}</p>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <label class="xs muted">Port:</label>
              <input type="number" id="mcp-http-port" class="input sm mono" style="width:95px" value="${esc(String(S.http.port || 3847))}" min="1024" max="65535" ${S.http.running ? "disabled" : ""}>
              <button type="button" class="btn sm ${S.http.running ? "danger" : "primary"}" id="mcp-http-toggle">
                ${S.http.running ? `${icon("stop")} ${esc(tr("stop", "Stop"))}` : `${icon("play")} ${esc(tr("start", "Start HTTP MCP"))}`}
              </button>
              <button type="button" class="btn xs ghost" id="mcp-http-rotate" title="Rotate Bearer token">${icon("refresh")} ${esc(tr("mcp_rotate_token", "Rotate Token"))}</button>
            </div>
            <div style="display:flex;gap:6px;align-items:center;background:var(--bg);border:1px solid var(--border);padding:6px 10px;border-radius:6px">
              <code class="mono xs" style="flex:1">${esc(S.http.url)}</code>
              <button type="button" class="btn xs ghost" data-copy-mcp="${esc(S.http.url)}">${icon("copy")}</button>
            </div>
            ${S.http.has_token ? `
              <div style="display:flex;gap:6px;align-items:center;background:var(--bg);border:1px solid var(--border);padding:6px 10px;border-radius:6px">
                <span class="muted xs">Token:</span>
                <code class="mono xs" style="flex:1">${esc(S.showHttpToken && S.http.token ? S.http.token : (S.http.token_preview || "••••••••"))}</code>
                <button type="button" class="btn xs ghost" id="mcp-http-eye">${icon("eye")}</button>
                ${S.http.token ? `<button type="button" class="btn xs ghost" data-copy-mcp="${esc(S.http.token)}">${icon("copy")}</button>` : ""}
              </div>
            ` : ""}
            <div style="position:relative">
              <pre class="ac-json-pre sm">${esc(httpSnippet)}</pre>
              <button type="button" class="btn xs ghost" style="position:absolute;top:6px;inset-inline-end:6px" data-copy-mcp="${esc(httpSnippet)}">${icon("copy")}</button>
            </div>
          </div>
        </div>

        <div class="card" style="padding:16px">
          <h3 style="margin:0 0 10px;font-size:14.5px">${icon("sparkles")} ${esc(tr("mcp_clients", "Detected AI Clients & Personal Assistants"))}</h3>
          <ul class="check-list">
            ${S.clients.map((c) => {
              const srv = c.servers || [];
              const bad = srv.some((x) => !x.command_ok);
              const cls = !c.configured ? "todo" : bad ? "bad" : "ok";
              return `
                <li class="check-row ${cls}">
                  <span class="check-icon">${cls === "ok" ? icon("check") : cls === "bad" ? icon("x") : icon("plus")}</span>
                  <span style="flex:1;min-width:0">
                    <b>${esc(c.client)}</b>
                    <small>${c.configured ? esc(srv.map((x) => `${x.name} (${x.scope})`).join(", ")) : (c.exists ? tr("mcp_not_configured", "Detected, not connected yet") : tr("mcp_client_absent", "Not detected"))}</small>
                  </span>
                  ${!c.configured ? `<button type="button" class="btn xs primary mcp-connect-client" data-client="${esc(c.client)}">${icon("link")} ${esc(tr("mcp_connect", "Connect"))}</button>` : `<span class="chip sm ok">✔</span>`}
                </li>
              `;
            }).join("")}
          </ul>
        </div>
      </div>
    `;
  }

  function renderActivityTab() {
    return `
      <div class="card" style="padding:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <h3 style="margin:0;font-size:14.5px">${icon("activity")} ${esc(tr("mcp_activity_title", "Recent MCP Tool Calls & Verification Log"))}</h3>
          <div style="display:flex;gap:8px">
            <button type="button" class="btn xs ghost" id="mcp-act-refresh">${icon("refresh")}</button>
            <button type="button" class="btn xs ghost danger" id="mcp-act-clear">${icon("trash")} ${esc(tr("clear", "Clear"))}</button>
          </div>
        </div>
        ${!S.activity.length ? `<div class="muted sm" style="text-align:center;padding:24px">${esc(tr("mcp_no_activity", "No MCP calls recorded in this session yet."))}</div>` : `
          <div style="overflow-x:auto">
            <table class="ac-simple-table">
              <thead><tr><th>Time</th><th>Server</th><th>Tool</th><th>Scope</th><th>Status</th><th>Latency</th><th>Summary</th></tr></thead>
              <tbody>
                ${S.activity.map((a) => `
                  <tr>
                    <td class="mono xs muted">${esc(new Date((a.ts || 0) * 1000).toLocaleTimeString())}</td>
                    <td><b>${esc(a.server_name || a.server_id)}</b></td>
                    <td class="mono xs">${esc(a.tool)}</td>
                    <td><span class="chip sm muted">${esc(a.scope || "")}</span></td>
                    <td><span class="chip sm ${a.ok ? "ok" : ""}" style="${a.ok ? "" : "color:var(--red)"}">${a.ok ? "OK" : "ERR"}</span></td>
                    <td class="mono xs">${a.latency_ms ?? 0} ms</td>
                    <td class="xs muted">${esc(a.error || a.summary || "")}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        `}
      </div>
    `;
  }

  function openServerModal(initial = null) {
    const srv = initial || {
      id: "", name: "", description: "", transport: "http", command: "npx", args: [],
      url: "", auth_source: "", headers: {}, env: {}, scopes: ["all"], permission_mode: "ask", enabled: true,
    };
    const isEdit = Boolean(initial && S.servers.some((x) => x.id === initial.id));
    const scopesSet = new Set(srv.scopes || ["all"]);
    const envLines = Object.entries(srv.env || {}).map(([k, v]) => `${k}=${v}`).join("\n");
    const hdrLines = Object.entries(srv.headers || {}).map(([k, v]) => `${k}: ${v}`).join("\n");

    openModal(`
      <form class="modal" id="mcp-server-form" style="max-width:600px">
        <div class="modal-header">
          <h2>${isEdit ? tr("mcp_edit_server", "Edit MCP Server") : tr("mcp_add_server", "Add External MCP Server")}</h2>
          <p>${esc(tr("mcp_modal_desc", "Bind any external app or MCP server so the in-app AI can call its tools."))}</p>
        </div>
        <div class="modal-body" style="display:flex;flex-direction:column;gap:12px">
          <div class="grid-2">
            <label class="field" style="margin:0"><span>Name *</span>
              <input name="name" class="input sm" value="${esc(srv.name)}" placeholder="e.g. GitHub, Notion, n8n" required>
            </label>
            <label class="field" style="margin:0"><span>Server ID</span>
              <input name="id" class="input sm mono" value="${esc(srv.id)}" placeholder="auto-generated" ${isEdit ? "readonly" : ""}>
            </label>
          </div>
          <div class="grid-2">
            <label class="field" style="margin:0"><span>Transport</span>
              <select name="transport" id="mcp-f-transport" class="input sm">
                <option value="http" ${srv.transport === "http" ? "selected" : ""}>Streamable HTTP (URL)</option>
                <option value="sse" ${srv.transport === "sse" ? "selected" : ""}>SSE (URL)</option>
                <option value="stdio" ${srv.transport === "stdio" ? "selected" : ""}>Local Command (stdio)</option>
              </select>
            </label>
            <label class="field" style="margin:0"><span>Permission Policy</span>
              <select name="permission_mode" class="input sm">
                <option value="ask" ${srv.permission_mode !== "allow_readonly" ? "selected" : ""}>Ask before every tool call</option>
                <option value="allow_readonly" ${srv.permission_mode === "allow_readonly" ? "selected" : ""}>Auto-allow read-only tools</option>
              </select>
            </label>
          </div>

          <div id="mcp-f-http-wrap" style="display:${srv.transport === "stdio" ? "none" : "flex"};flex-direction:column;gap:10px">
            <label class="field" style="margin:0"><span>MCP Endpoint URL *</span>
              <input name="url" class="input sm mono" value="${esc(srv.url || "")}" placeholder="https://api.githubcopilot.com/mcp/">
            </label>
            <div class="grid-2">
              <label class="field" style="margin:0"><span>Auto Auth Source</span>
                <select name="auth_source" class="input sm">
                  <option value="" ${!srv.auth_source ? "selected" : ""}>Manual / None</option>
                  <option value="github_pat" ${srv.auth_source === "github_pat" ? "selected" : ""}>Active GitHub PAT</option>
                  <option value="cloudflare_token" ${srv.auth_source === "cloudflare_token" ? "selected" : ""}>Active Cloudflare Token</option>
                </select>
              </label>
              <label class="field" style="margin:0"><span>Bearer Token (optional, Vault-encrypted)</span>
                <input name="bearer_token" type="password" class="input sm mono" placeholder="Paste token to set/replace">
              </label>
            </div>
            <label class="field" style="margin:0"><span>Custom Headers (Key: Value per line)</span>
              <textarea name="headers_text" class="input sm mono" rows="2" placeholder="X-Custom-Header: value">${esc(hdrLines)}</textarea>
            </label>
          </div>

          <div id="mcp-f-stdio-wrap" style="display:${srv.transport === "stdio" ? "flex" : "none"};flex-direction:column;gap:10px">
            <div class="grid-2">
              <label class="field" style="margin:0"><span>Command *</span>
                <input name="command" class="input sm mono" value="${esc(srv.command || "")}" placeholder="npx / uvx / python3">
              </label>
              <label class="field" style="margin:0"><span>Arguments</span>
                <input name="args" class="input sm mono" value="${esc((srv.args || []).join(" "))}" placeholder="-y @modelcontextprotocol/server-...">
              </label>
            </div>
            <label class="field" style="margin:0"><span>Environment Variables (KEY=VALUE per line, secrets encrypted)</span>
              <textarea name="env_text" class="input sm mono" rows="2" placeholder="API_KEY=...">${esc(envLines)}</textarea>
            </label>
          </div>

          <div>
            <div class="xs" style="font-weight:600;margin-bottom:6px">${esc(tr("mcp_bind_scopes", "Bind to In-App AI Sections:"))}</div>
            <div style="display:flex;gap:10px;flex-wrap:wrap;font-size:12.5px">
              ${[["all", "All AI"], ["studio", "Site Studio"], ["github", "GitHub AI"], ["cloudflare", "Cloudflare AI"], ["containers", "Docker & K8s AI"]].map(([sc, lbl]) => `
                <label style="display:flex;align-items:center;gap:4px"><input type="checkbox" class="mcp-f-scope" value="${sc}" ${scopesSet.has(sc) ? "checked" : ""}> ${esc(lbl)}</label>
              `).join("")}
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn" data-dismiss>${esc(tr("cancel", "Cancel"))}</button>
          <button type="submit" class="btn primary">${icon("check")} ${esc(tr("mcp_save_and_verify", "Save & Verify"))}</button>
        </div>
      </form>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#mcp-f-transport", mRoot)?.addEventListener("change", (e) => {
        const isStdio = e.target.value === "stdio";
        $("#mcp-f-stdio-wrap", mRoot).style.display = isStdio ? "flex" : "none";
        $("#mcp-f-http-wrap", mRoot).style.display = isStdio ? "none" : "flex";
      });
      $("#mcp-server-form", mRoot)?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const scopes = $$(".mcp-f-scope:checked", mRoot).map((c) => c.value);
        const headers = {};
        String(fd.get("headers_text") || "").split("\n").forEach((ln) => {
          const i = ln.indexOf(":");
          if (i > 0) headers[ln.slice(0, i).trim()] = ln.slice(i + 1).trim();
        });
        const env = {};
        String(fd.get("env_text") || "").split("\n").forEach((ln) => {
          const i = ln.indexOf("=");
          if (i > 0) env[ln.slice(0, i).trim()] = ln.slice(i + 1).trim();
        });
        try {
          const saved = await LD.call("mcp_server_save", {
            id: fd.get("id") || fd.get("name"),
            name: fd.get("name"),
            description: srv.description || "",
            transport: fd.get("transport"),
            command: fd.get("command"),
            args: fd.get("args"),
            url: fd.get("url"),
            auth_source: fd.get("auth_source"),
            bearer_token: fd.get("bearer_token"),
            headers,
            env,
            scopes: scopes.length ? scopes : ["all"],
            permission_mode: fd.get("permission_mode"),
            enabled: true,
          });
          closeModal();
          toast("success", "MCP Server saved", saved.server?.name || "");
          await refresh();
          if (saved.server?.id) verifyServer(saved.server.id);
        } catch (err) {
          toast("error", "Save failed", err.message);
        }
      });
    });
  }

  function openImportModal() {
    openModal(`
      <form class="modal" id="mcp-import-form" style="max-width:560px">
        <div class="modal-header">
          <h2>${icon("upload")} ${esc(tr("mcp_import_json", "Import MCP JSON"))}</h2>
          <p>Paste any standard <code>{"mcpServers": {...}}</code> or VS Code <code>{"servers": {...}}</code> config.</p>
        </div>
        <div class="modal-body">
          <textarea id="mcp-import-text" class="input mono sm" rows="10" required placeholder='{\n  "mcpServers": {\n    "my-app": {\n      "url": "https://example.com/mcp"\n    }\n  }\n}'></textarea>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn" data-dismiss>${esc(tr("cancel", "Cancel"))}</button>
          <button type="submit" class="btn primary">${icon("upload")} Import</button>
        </div>
      </form>
    `, (mRoot) => {
      $("[data-dismiss]", mRoot)?.addEventListener("click", closeModal);
      $("#mcp-import-form", mRoot)?.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          const res = await LD.call("mcp_import_json", { json: $("#mcp-import-text", mRoot).value });
          closeModal();
          toast(res.count ? "success" : "error", `Imported ${res.count || 0} MCP server(s)`, (res.errors || []).join("; "));
          await refresh();
        } catch (err) {
          toast("error", "Import failed", err.message);
        }
      });
    });
  }

  async function verifyServer(id) {
    S.testingId = id;
    render();
    try {
      const res = await LD.call("mcp_server_test", { id });
      if (res.ok) toast("success", `${id} connected`, `${res.tool_count || 0} tools · ${res.latency_ms} ms · MCP ${res.protocol}`);
      else toast("error", `${id} verification failed`, res.error || "");
    } catch (err) {
      toast("error", "Verification failed", err.message);
    } finally {
      S.testingId = "";
      await refresh();
    }
  }

  function bindEvents(root) {
    $$("[data-mcp-tab]", root).forEach((b) => b.addEventListener("click", () => { S.tab = b.dataset.mcpTab; render(); }));
    $("#mcp-btn-refresh", root)?.addEventListener("click", refresh);
    $("#mcp-btn-add", root)?.addEventListener("click", () => openServerModal());
    $("#mcp-btn-import", root)?.addEventListener("click", openImportModal);

    $$(".mcp-use-preset", root).forEach((b) => {
      b.addEventListener("click", () => {
        const preset = S.presets.find((p) => p.preset_id === b.dataset.preset);
        const existing = preset && S.servers.find((s) => s.id === preset.id);
        if (existing) openServerModal(existing);
        else if (preset) openServerModal({ ...preset });
      });
    });

    $$(".mcp-srv-toggle", root).forEach((cb) => {
      cb.addEventListener("change", async () => {
        await LD.call("mcp_server_toggle", { id: cb.dataset.id, enabled: cb.checked }).catch((e) => toast("error", "Toggle failed", e.message));
        await refresh();
      });
    });
    $$(".mcp-srv-test", root).forEach((b) => b.addEventListener("click", () => verifyServer(b.dataset.id)));
    $$(".mcp-srv-edit", root).forEach((b) => {
      b.addEventListener("click", () => {
        const srv = S.servers.find((s) => s.id === b.dataset.id);
        if (srv) openServerModal(srv);
      });
    });
    $$(".mcp-srv-del", root).forEach((b) => {
      b.addEventListener("click", async () => {
        if (!(await confirmModal({ title: "Remove MCP Server", message: `Remove '${b.dataset.id}'?`, confirm: "Delete", danger: true }))) return;
        await LD.call("mcp_server_delete", { id: b.dataset.id }).catch(() => {});
        await refresh();
      });
    });
    $("#mcp-verify-all", root)?.addEventListener("click", async () => {
      for (const s of S.servers.filter((x) => x.enabled)) await verifyServer(s.id);
    });

    // Tools explorer
    $("#mcp-tool-search", root)?.addEventListener("input", (e) => { S.toolSearch = e.target.value; render(); $("#mcp-tool-search", root)?.focus(); });
    $("#mcp-tool-server", root)?.addEventListener("change", (e) => { S.toolServerFilter = e.target.value; render(); });
    $$(".mcp-tool-item", root).forEach((b) => {
      b.addEventListener("click", () => {
        const found = allTools().find((t) => t.server_id === b.dataset.srv && t.name === b.dataset.tool);
        if (found) {
          S.selectedTool = found;
          S.testerArgs = skeletonArgs(found.inputSchema);
          S.testerResult = null;
          render();
        }
      });
    });
    $("#mcp-run-tool-test", root)?.addEventListener("click", async () => {
      if (!S.selectedTool) return;
      S.testerArgs = $("#mcp-tester-args", root)?.value || "{}";
      S.testerRunning = true;
      render();
      try {
        S.testerResult = await LD.call("mcp_call_tool", {
          server_id: S.selectedTool.server_id,
          tool: S.selectedTool.name,
          arguments: S.testerArgs,
        });
      } catch (err) {
        S.testerResult = { ok: false, error: err.message, latency_ms: 0 };
      } finally {
        S.testerRunning = false;
        render();
      }
    });

    // App MCP server tab
    $$("[data-copy-mcp]", root).forEach((b) => b.addEventListener("click", () => copyText(b.dataset.copyMcp)));
    $("#mcp-hub-selftest", root)?.addEventListener("click", async () => {
      S.serverSelfTest = { ok: false, error: "Testing…" };
      render();
      try {
        S.serverSelfTest = await LD.call("mcp_test");
      } catch (err) {
        S.serverSelfTest = { ok: false, error: err.message };
      }
      render();
    });
    $("#mcp-http-toggle", root)?.addEventListener("click", async () => {
      const port = parseInt($("#mcp-http-port", root)?.value || "3847", 10) || 3847;
      try {
        S.http = await LD.call("mcp_http_toggle", { enabled: !S.http.running, port });
        toast("success", S.http.running ? "HTTP MCP server started" : "HTTP MCP server stopped", S.http.running ? S.http.url : "");
        render();
      } catch (err) {
        toast("error", "HTTP MCP error", err.message);
      }
    });
    $("#mcp-http-rotate", root)?.addEventListener("click", async () => {
      try {
        S.http = await LD.call("mcp_http_rotate_token");
        toast("success", "Bearer token rotated");
        render();
      } catch (err) {
        toast("error", "Rotate failed", err.message);
      }
    });
    $("#mcp-http-eye", root)?.addEventListener("click", () => { S.showHttpToken = !S.showHttpToken; render(); });
    $$(".mcp-connect-client", root).forEach((b) => {
      b.addEventListener("click", async () => {
        try {
          const r = await LD.call("mcp_connect_client", { client: b.dataset.client });
          if (r.ok) toast("success", `Connected ${b.dataset.client}`, r.path || r.message || "");
          else toast("error", `Could not connect ${b.dataset.client}`, r.error || "");
          await refresh();
        } catch (err) {
          toast("error", "Connect failed", err.message);
        }
      });
    });

    // Activity tab
    $("#mcp-act-refresh", root)?.addEventListener("click", refresh);
    $("#mcp-act-clear", root)?.addEventListener("click", async () => {
      await LD.call("mcp_activity_clear").catch(() => {});
      S.activity = [];
      render();
    });
  }

  return { init, show, refresh };
})();
window.McpHub = McpHub;
