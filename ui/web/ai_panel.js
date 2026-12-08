"use strict";

/* ── Shared Docked Contextual AI Copilot Panel (ui/web/ai_panel.js) ──────────
   Powers native & Settings AI inside GitHub (GitHub Copilot ACP / Web / Settings AI),
   Cloudflare (Cloudflare Workers AI / Agent Lee / Settings AI), and Docker & K8s. */

const AIPanel = (() => {
  const S = {
    open: false,
    expanded: false,
    scope: "github", // github | cloudflare | containers
    contextKey: "default",
    title: "AI Assistant",
    subtitle: "",
    context: {},
    quickPrompts: [],
    onInsert: null, // optional callback(code, lang)
    engines: null,
    selectedEngine: "auto",
    cfModels: [],
    selectedModel: "",
    effort: "",
    conversations: [],
    convId: "",
    messages: [],
    activeRun: null, // { id, el, textEl, statusEl, activityEl, permCards, startedAt, timer }
  };

  const earlyEvents = new Map();
  let rootEl = null;

  const tr = (k, fb) => (window.t ? window.t(k, fb) : fb);
  const langCode = () => (window.I18N && window.I18N.getLang ? window.I18N.getLang() : "en");

  function ensureRoot() {
    if (rootEl && document.body.contains(rootEl)) return rootEl;
    rootEl = document.createElement("aside");
    rootEl.id = "ai-copilot-panel";
    rootEl.className = "ai-dock";
    rootEl.setAttribute("aria-hidden", "true");
    document.body.appendChild(rootEl);
    return rootEl;
  }

  function renderMarkdownSafe(mdText) {
    const raw = String(mdText || "");
    const blocks = [];
    // Extract fenced code blocks first so inline formatting doesn't touch code
    const placeholder = raw.replace(/```([a-zA-Z0-9_-]*)\n([\s\S]*?)```/g, (_m, lang, code) => {
      const idx = blocks.length;
      blocks.push({ lang: (lang || "").toLowerCase(), code: code.replace(/\n$/, "") });
      return `\u0000CODEBLOCK_${idx}\u0000`;
    });

    const lines = esc(placeholder).split("\n");
    const out = [];
    let inList = false;
    for (const line of lines) {
      const cbMatch = line.match(/^\u0000CODEBLOCK_(\d+)\u0000$/);
      if (cbMatch) {
        if (inList) { out.push("</ul>"); inList = false; }
        const b = blocks[+cbMatch[1]];
        const canInsert = typeof S.onInsert === "function" && (
          (S.scope === "cloudflare" && ["waf", "sql", "json", "js", "javascript"].includes(b.lang)) ||
          (S.scope === "github" && ["yaml", "yml", "markdown", "md", ""].includes(b.lang)) ||
          (S.scope === "containers" && ["yaml", "yml", "dockerfile"].includes(b.lang))
        );
        out.push(`
          <div class="ai-code-box">
            <div class="ai-code-head">
              <span class="mono xs muted">${esc(b.lang || "code")}</span>
              <div style="display:flex;gap:4px">
                ${canInsert ? `<button type="button" class="btn xs primary ai-code-insert" data-code-idx="${+cbMatch[1]}">${icon("check")} ${esc(tr("ai_insert_code", "Use / Insert"))}</button>` : ""}
                <button type="button" class="btn xs ghost ai-code-copy" data-code-idx="${+cbMatch[1]}">${icon("copy")} ${esc(tr("copy", "Copy"))}</button>
              </div>
            </div>
            <pre class="ai-code-pre"><code>${esc(b.code)}</code></pre>
          </div>
        `);
        continue;
      }
      const h3 = line.match(/^###\s+(.+)$/);
      const h2 = line.match(/^##\s+(.+)$/);
      const h1 = line.match(/^#\s+(.+)$/);
      const li = line.match(/^\s*[-*]\s+(.+)$/) || line.match(/^\s*\d+\.\s+(.+)$/);
      const fmtInline = (s) => s
        .replace(/`([^`]+)`/g, '<code class="ai-inline-code">$1</code>')
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

      if (h1 || h2 || h3) {
        if (inList) { out.push("</ul>"); inList = false; }
        const txt = (h1 || h2 || h3)[1];
        out.push(`<div class="ai-md-h">${fmtInline(txt)}</div>`);
      } else if (li) {
        if (!inList) { out.push('<ul class="ai-md-ul">'); inList = true; }
        out.push(`<li>${fmtInline(li[1])}</li>`);
      } else if (!line.trim()) {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push('<div style="height:6px"></div>');
      } else {
        if (inList) { out.push("</ul>"); inList = false; }
        out.push(`<p class="ai-md-p">${fmtInline(line)}</p>`);
      }
    }
    if (inList) out.push("</ul>");
    return { html: out.join(""), blocks };
  }

  function bindCodeButtons(el, blocks) {
    $$(".ai-code-copy", el).forEach((btn) => {
      btn.addEventListener("click", () => {
        const b = blocks[+btn.dataset.codeIdx];
        if (b) copyText(b.code);
      });
    });
    $$(".ai-code-insert", el).forEach((btn) => {
      btn.addEventListener("click", () => {
        const b = blocks[+btn.dataset.codeIdx];
        if (b && typeof S.onInsert === "function") {
          S.onInsert(b.code, b.lang);
          toast("success", tr("ai_inserted", "Inserted into form"));
        }
      });
    });
  }

  async function refreshEngines() {
    try {
      S.engines = await LD.call("ai_hub_engines");
    } catch {
      S.engines = null;
    }
    if (S.scope === "cloudflare" && S.engines?.cloudflare_ai?.ready && !S.cfModels.length) {
      LD.call("cf_ai_models").then((r) => {
        if (r?.ok && Array.isArray(r.models)) {
          S.cfModels = r.models;
          if (S.open) render();
        }
      }).catch(() => {});
    }
  }

  async function loadConversations(selectId) {
    try {
      const res = await LD.call("ai_hub_conversations", { scope: S.scope, context_key: S.contextKey });
      S.conversations = res?.conversations || [];
    } catch {
      S.conversations = [];
    }
    if (selectId !== undefined) S.convId = selectId;
    else if (!S.conversations.some((c) => c.id === S.convId)) S.convId = S.conversations[0]?.id || "";
  }

  async function openConversation(id) {
    S.convId = id || "";
    if (!S.convId) {
      S.messages = [];
      renderStream();
      return;
    }
    try {
      const conv = await LD.call("ai_hub_conversation_get", { scope: S.scope, context_key: S.contextKey, id: S.convId });
      S.messages = conv?.messages || [];
    } catch {
      S.messages = [];
    }
    renderStream();
  }

  async function open(opts = {}) {
    const scopeChanged = (opts.scope && opts.scope !== S.scope) || (opts.contextKey && opts.contextKey !== S.contextKey);
    if (opts.scope) S.scope = opts.scope;
    if (opts.contextKey) S.contextKey = opts.contextKey;
    if (opts.title !== undefined) S.title = opts.title;
    if (opts.subtitle !== undefined) S.subtitle = opts.subtitle;
    if (opts.context !== undefined) S.context = opts.context;
    if (opts.quickPrompts !== undefined) S.quickPrompts = opts.quickPrompts;
    if (opts.onInsert !== undefined) S.onInsert = opts.onInsert;

    if (scopeChanged) {
      const savedEng = (() => { try { return localStorage.getItem(`ld.aihub.engine.${S.scope}`) || "auto"; } catch { return "auto"; } })();
      S.selectedEngine = savedEng;
      S.convId = "";
      S.messages = [];
    }

    S.open = true;
    const el = ensureRoot();
    el.classList.add("open");
    el.classList.toggle("expanded", S.expanded);
    el.setAttribute("aria-hidden", "false");
    render();

    await Promise.all([refreshEngines(), loadConversations(opts.newChat ? "" : undefined)]);
    if (opts.newChat) {
      S.convId = "";
      S.messages = [];
    } else if (S.convId) {
      await openConversation(S.convId);
    }
    render();

    if (opts.initialPrompt) {
      const inp = $("#ai-dock-input", el);
      if (inp) inp.value = opts.initialPrompt;
      if (opts.autoSend) {
        sendPrompt(opts.initialPrompt);
      } else {
        inp?.focus();
      }
    } else {
      $("#ai-dock-input", el)?.focus();
    }
  }

  function toggle(opts = {}) {
    if (S.open && (!opts.scope || opts.scope === S.scope)) {
      close();
    } else {
      open(opts);
    }
  }

  function close() {
    S.open = false;
    if (rootEl) {
      rootEl.classList.remove("open");
      rootEl.setAttribute("aria-hidden", "true");
    }
  }

  function updateContext(opts = {}) {
    if (opts.contextKey) S.contextKey = opts.contextKey;
    if (opts.title !== undefined) S.title = opts.title;
    if (opts.subtitle !== undefined) S.subtitle = opts.subtitle;
    if (opts.context !== undefined) S.context = opts.context;
    if (opts.quickPrompts !== undefined) S.quickPrompts = opts.quickPrompts;
    if (opts.onInsert !== undefined) S.onInsert = opts.onInsert;
    if (S.open && !S.activeRun) render();
  }

  function engineOptionsHtml() {
    const e = S.engines || {};
    const copOk = Boolean(e.copilot_acp?.installed);
    const cfOk = Boolean(e.cloudflare_ai?.ready);
    const setLabel = e.settings_ai?.label || tr("ai_engine_settings", "Settings AI");

    if (S.scope === "github") {
      return `
        <option value="auto" ${S.selectedEngine === "auto" ? "selected" : ""}>${esc(tr("ai_engine_auto", "Auto (Native first)"))}</option>
        <option value="copilot_acp" ${S.selectedEngine === "copilot_acp" ? "selected" : ""}>GitHub Copilot (ACP) ${copOk ? "✔" : "(CLI not installed)"}</option>
        <option value="settings_ai" ${S.selectedEngine === "settings_ai" ? "selected" : ""}>${esc(setLabel)} + GitHub Tools</option>
      `;
    }
    if (S.scope === "cloudflare") {
      return `
        <option value="auto" ${S.selectedEngine === "auto" ? "selected" : ""}>${esc(tr("ai_engine_auto", "Auto (Native first)"))}</option>
        <option value="cloudflare_ai" ${S.selectedEngine === "cloudflare_ai" ? "selected" : ""}>Cloudflare Workers AI ${cfOk ? "✔" : "(connect CF)"}</option>
        <option value="settings_ai" ${S.selectedEngine === "settings_ai" ? "selected" : ""}>${esc(setLabel)} + CF Tools</option>
      `;
    }
    return `
      <option value="auto" ${S.selectedEngine === "auto" ? "selected" : ""}>${esc(tr("ai_engine_auto", "Auto"))}</option>
      <option value="settings_ai" ${S.selectedEngine === "settings_ai" ? "selected" : ""}>${esc(setLabel)}</option>
      ${copOk ? `<option value="copilot_acp" ${S.selectedEngine === "copilot_acp" ? "selected" : ""}>GitHub Copilot (ACP) ✔</option>` : ""}
      ${cfOk ? `<option value="cloudflare_ai" ${S.selectedEngine === "cloudflare_ai" ? "selected" : ""}>Cloudflare Workers AI ✔</option>` : ""}
    `;
  }

  function nativeBarHtml() {
    const e = S.engines || {};
    const mcpCount = e.mcp_counts?.[S.scope] ?? 0;
    const mcpPill = `<button type="button" class="chip sm ghost" id="ai-dock-open-mcp" title="${esc(tr("ai_mcp_hub_tip", "Manage MCP servers bound to this assistant"))}">🔌 MCP: ${mcpCount + 1}</button>`;

    if (S.scope === "github") {
      const copInstalled = Boolean(e.copilot_acp?.installed);
      return `
        <div class="ai-native-bar">
          <button type="button" class="btn xs" id="ai-dock-copilot-web" title="Open GitHub Copilot inside the embedded app browser">
            ${icon("globe")} <span>${esc(tr("ai_open_copilot_web", "GitHub Copilot Web"))}</span>
          </button>
          ${!copInstalled ? `
            <button type="button" class="btn xs ghost" id="ai-dock-copilot-install" title="Copy CLI install command">
              ${icon("terminal")} <span>Install Copilot CLI</span>
            </button>
          ` : `<span class="chip sm ok">Copilot CLI ✔</span>`}
          ${mcpPill}
        </div>
      `;
    }
    if (S.scope === "cloudflare") {
      return `
        <div class="ai-native-bar">
          <button type="button" class="btn xs" id="ai-dock-agent-lee" title="Open Cloudflare Dashboard Agent Lee (Ask AI) and copy context">
            ${icon("cloud")} <span>${esc(tr("ai_open_agent_lee", "Cloudflare Agent Lee"))}</span>
          </button>
          ${e.cloudflare_ai?.ready ? `<span class="chip sm ok">Workers AI ✔</span>` : ""}
          ${mcpPill}
        </div>
      `;
    }
    return `<div class="ai-native-bar">${mcpPill}</div>`;
  }

  function renderBubble(m) {
    const el = document.createElement("div");
    if (m.role === "user") {
      el.className = "ai-msg ai-msg-user";
      el.textContent = m.text || "";
      return el;
    }
    el.className = "ai-msg ai-msg-agent";
    const { html, blocks } = renderMarkdownSafe(m.text || "");
    const stepsCount = (m.activity || []).filter((a) => a.kind === "tool" || a.kind === "thinking").length;
    el.innerHTML = `
      <div class="ai-msg-meta">
        <span style="font-weight:600;color:${m.error ? "var(--red)" : "var(--accent)"}">${icon(m.error ? "alert" : "sparkles")} ${esc(m.engine || "AI")}</span>
        ${m.duration ? `<span class="muted xs">${esc(String(m.duration))}s</span>` : ""}
      </div>
      ${stepsCount ? `
        <details class="ai-act-details">
          <summary class="muted xs">${esc(tr("ai_steps_used", "Activity"))} · ${stepsCount}</summary>
          <div class="ai-act-list">
            ${(m.activity || []).map((a) => {
              if (a.kind === "tool") {
                return `<div class="ai-act-row ${esc(a.state || "done")}"><span>${a.state === "error" ? "✖" : "✔"}</span><b>${esc(a.name || "tool")}</b> <span class="muted">${esc(a.detail || a.summary || "")}</span></div>`;
              }
              if (a.kind === "note") return `<div class="ai-act-row"><span>•</span><span>${esc(a.text || "")}</span></div>`;
              return "";
            }).join("")}
          </div>
        </details>
      ` : ""}
      <div class="ai-md-body">${html}</div>
    `;
    bindCodeButtons(el, blocks);
    return el;
  }

  function renderStream() {
    if (!rootEl) return;
    const stream = $("#ai-dock-stream", rootEl);
    if (!stream) return;
    stream.innerHTML = "";
    if (!S.messages.length) {
      stream.innerHTML = `
        <div class="ai-dock-empty muted sm">
          <div style="font-size:22px;margin-bottom:6px">${icon("sparkles")}</div>
          <b>${esc(S.title || tr("ai_assistant", "AI Assistant"))}</b>
          <p style="margin:6px 0 0">${esc(tr("ai_dock_empty_hint", "Ask anything about the active view, or pick a quick action below."))}</p>
        </div>`;
      return;
    }
    S.messages.forEach((m) => stream.appendChild(renderBubble(m)));
    stream.scrollTop = stream.scrollHeight;
  }

  function render() {
    const el = ensureRoot();
    el.classList.toggle("expanded", S.expanded);
    const showCfModels = S.scope === "cloudflare" && (S.selectedEngine === "cloudflare_ai" || (S.selectedEngine === "auto" && S.engines?.cloudflare_ai?.ready)) && S.cfModels.length > 0;

    el.innerHTML = `
      <header class="ai-dock-head">
        <div style="min-width:0">
          <div style="display:flex;align-items:center;gap:6px">
            <span style="color:var(--accent)">${icon("sparkles")}</span>
            <b class="ai-dock-title">${esc(S.title)}</b>
          </div>
          ${S.subtitle ? `<div class="muted xs mono ai-dock-sub" title="${esc(S.subtitle)}">${esc(S.subtitle)}</div>` : ""}
        </div>
        <div style="display:flex;gap:4px;align-items:center;flex-shrink:0">
          <button type="button" class="btn xs ghost icon-btn" id="ai-dock-expand" title="${esc(tr("ai_expand", "Expand / Compact"))}">${icon("maximize")}</button>
          <button type="button" class="btn xs ghost icon-btn" id="ai-dock-close" title="${esc(tr("close", "Close"))}">${icon("x")}</button>
        </div>
      </header>

      <div class="ai-dock-controls">
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
          <select id="ai-dock-engine" class="input sm" style="flex:1;min-width:160px;font-size:12px">
            ${engineOptionsHtml()}
          </select>
          <select id="ai-dock-conv" class="input sm" style="max-width:155px;font-size:12px">
            <option value="">${esc(tr("ai_new_chat", "New chat"))}</option>
            ${S.conversations.map((c) => `<option value="${esc(c.id)}" ${c.id === S.convId ? "selected" : ""}>${esc(c.title)} (${c.messages})</option>`).join("")}
          </select>
          <button type="button" class="btn xs ghost icon-btn" id="ai-dock-new-chat" title="${esc(tr("ai_new_chat", "New chat"))}">${icon("plus")}</button>
          ${S.convId ? `<button type="button" class="btn xs ghost icon-btn danger" id="ai-dock-del-chat" title="${esc(tr("delete", "Delete"))}">${icon("trash")}</button>` : ""}
        </div>
        ${showCfModels ? `
          <select id="ai-dock-model" class="input sm" style="font-size:11.5px">
            <option value="">Default (@cf/meta/llama-3.3-70b-instruct-fp8-fast)</option>
            ${S.cfModels.map((m) => `<option value="${esc(m.id)}" ${m.id === S.selectedModel ? "selected" : ""}>${esc(m.label)}${m.function_calling ? " · tools" : ""}</option>`).join("")}
          </select>
        ` : ""}
        ${nativeBarHtml()}
      </div>

      ${S.quickPrompts.length ? `
        <div class="ai-dock-chips">
          ${S.quickPrompts.map((qp, idx) => `<button type="button" class="chip sm ghost ai-quick-chip" data-qp="${idx}">${esc(qp.label)}</button>`).join("")}
        </div>
      ` : ""}

      <div class="ai-dock-stream" id="ai-dock-stream"></div>

      <div class="ai-dock-composer">
        <textarea id="ai-dock-input" class="input" rows="3" placeholder="${esc(tr("ai_dock_placeholder", "Ask anything (Ctrl+Enter to send)…"))}"></textarea>
        <div class="ai-dock-composer-foot">
          <span class="muted xs">Ctrl+Enter</span>
          <button type="button" class="btn sm ${S.activeRun ? "danger" : "primary"}" id="ai-dock-send">
            ${S.activeRun ? `${icon("x")} ${esc(tr("studio_stop", "Stop"))}` : `${icon("play")} ${esc(tr("studio_send", "Send"))}`}
          </button>
        </div>
      </div>
    `;

    renderStream();
    bindEvents(el);
  }

  function bindEvents(el) {
    $("#ai-dock-close", el)?.addEventListener("click", close);
    $("#ai-dock-expand", el)?.addEventListener("click", () => { S.expanded = !S.expanded; el.classList.toggle("expanded", S.expanded); });
    $("#ai-dock-engine", el)?.addEventListener("change", (e) => {
      S.selectedEngine = e.target.value;
      try { localStorage.setItem(`ld.aihub.engine.${S.scope}`, S.selectedEngine); } catch {}
      render();
    });
    $("#ai-dock-model", el)?.addEventListener("change", (e) => { S.selectedModel = e.target.value; });
    $("#ai-dock-conv", el)?.addEventListener("change", (e) => openConversation(e.target.value));
    $("#ai-dock-new-chat", el)?.addEventListener("click", () => { S.convId = ""; S.messages = []; render(); $("#ai-dock-input", el)?.focus(); });
    $("#ai-dock-del-chat", el)?.addEventListener("click", async () => {
      if (!S.convId) return;
      await LD.call("ai_hub_conversation_delete", { scope: S.scope, context_key: S.contextKey, id: S.convId }).catch(() => {});
      S.convId = "";
      S.messages = [];
      await loadConversations("");
      render();
    });

    $("#ai-dock-open-mcp", el)?.addEventListener("click", () => {
      close();
      setView("mcp");
    });

    $("#ai-dock-copilot-web", el)?.addEventListener("click", () => {
      LD.call("gh_copilot_web_open", { repo: S.context?.repo || "" }).catch((err) => toast("error", "GitHub Copilot Web", err.message));
    });
    $("#ai-dock-copilot-install", el)?.addEventListener("click", () => {
      copyText("npm install -g @github/copilot && copilot");
      toast("info", "Copied GitHub Copilot CLI install command", "Run it in your terminal, sign in with /login, then reopen AI Assistant.");
    });
    $("#ai-dock-agent-lee", el)?.addEventListener("click", () => {
      const ctxSummary = S.context?.zone_name ? `Help me with my Cloudflare zone ${S.context.zone_name} (${S.context.tab || "overview"}).` : "";
      if (ctxSummary) copyText(ctxSummary);
      LD.call("cf_agent_lee_open", { account_id: S.context?.account_id || "", zone_name: S.context?.zone_name || "" })
        .then(() => toast("info", "Opened Cloudflare Dashboard", "Click 'Ask AI' (Agent Lee) in the top-right corner of the dashboard."))
        .catch((err) => toast("error", "Cloudflare Agent Lee", err.message));
    });

    $$(".ai-quick-chip", el).forEach((btn) => {
      btn.addEventListener("click", () => {
        const qp = S.quickPrompts[+btn.dataset.qp];
        if (!qp) return;
        if (qp.autoSend) sendPrompt(qp.prompt);
        else {
          const inp = $("#ai-dock-input", el);
          if (inp) { inp.value = qp.prompt; inp.focus(); }
        }
      });
    });

    const inp = $("#ai-dock-input", el);
    const sendBtn = $("#ai-dock-send", el);
    sendBtn?.addEventListener("click", () => {
      if (S.activeRun) {
        LD.call("ai_hub_cancel", { run_id: S.activeRun.id }).catch(() => {});
        return;
      }
      const txt = inp?.value.trim();
      if (txt) {
        inp.value = "";
        sendPrompt(txt);
      }
    });
    inp?.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        sendBtn?.click();
      }
    });
  }

  function makePermissionCard(run, req) {
    const card = document.createElement("div");
    card.className = "studio-perm-card";
    card.innerHTML = `
      <div class="perm-head">${icon("lock")} <b>${esc(req.agent || "AI")}</b> ${esc(tr("studio_perm_wants", "wants to"))} ${esc(req.title || req.tool || "use a tool")}</div>
      ${req.detail ? `<pre class="perm-detail">${esc(req.detail)}</pre>` : ""}
      <div class="perm-actions">
        <button type="button" class="btn primary xs" data-d="allow">${icon("check")} ${esc(tr("studio_perm_allow", "Allow"))}</button>
        <button type="button" class="btn ghost xs" data-d="always">${esc(tr("studio_perm_always", "Always"))}</button>
        <button type="button" class="btn ghost xs" data-d="deny">${icon("x")} ${esc(tr("studio_perm_deny", "Deny"))}</button>
      </div>`;
    $$("[data-d]", card).forEach((btn) => {
      btn.addEventListener("click", async () => {
        $$("button", card).forEach((b) => { b.disabled = true; });
        try {
          await LD.call("ai_hub_permission_reply", { run_id: run.id, request_id: req.id, decision: btn.dataset.d });
          card.remove();
        } catch (err) {
          toast("error", "Permission reply failed", err.message);
        }
      });
    });
    return card;
  }

  async function sendPrompt(text) {
    if (S.activeRun || !text) return;
    const el = ensureRoot();
    const stream = $("#ai-dock-stream", el);
    if (!stream) return;

    stream.querySelector(".ai-dock-empty")?.remove();
    S.messages.push({ role: "user", text });
    stream.appendChild(renderBubble({ role: "user", text }));

    const pending = document.createElement("div");
    pending.className = "ai-msg ai-msg-agent";
    pending.innerHTML = `
      <div class="ai-msg-meta">
        <span class="spin-dot"></span>
        <span class="ai-live-status muted xs">${esc(tr("studio_thinking", "Thinking…"))}</span>
      </div>
      <div class="ai-live-act"></div>
      <div class="ai-live-text" style="white-space:pre-wrap;font-size:13px;line-height:1.5"></div>
    `;
    stream.appendChild(pending);
    stream.scrollTop = stream.scrollHeight;

    const sendBtn = $("#ai-dock-send", el);
    if (sendBtn) {
      sendBtn.classList.remove("primary");
      sendBtn.classList.add("danger");
      sendBtn.innerHTML = `${icon("x")} ${esc(tr("studio_stop", "Stop"))}`;
    }

    try {
      const start = await LD.call("ai_hub_start", {
        scope: S.scope,
        context_key: S.contextKey,
        prompt: text,
        context: S.context,
        engine: S.selectedEngine,
        model: S.selectedModel,
        effort: S.effort,
        lang: langCode(),
        conversation_id: S.convId,
      });
      S.convId = start.conversation_id || S.convId;
      S.activeRun = {
        id: start.run_id,
        el: pending,
        textEl: $(".ai-live-text", pending),
        statusEl: $(".ai-live-status", pending),
        actEl: $(".ai-live-act", pending),
        tools: new Map(),
        permCards: {},
      };
      (earlyEvents.get(start.run_id) || []).forEach(onEvent);
      earlyEvents.delete(start.run_id);
    } catch (err) {
      S.activeRun = null;
      pending.replaceWith(renderBubble({ role: "agent", text: err.message || String(err), engine: "Error", error: true }));
      if (sendBtn) {
        sendBtn.classList.add("primary");
        sendBtn.classList.remove("danger");
        sendBtn.innerHTML = `${icon("play")} ${esc(tr("studio_send", "Send"))}`;
      }
    }
  }

  function applyEventItem(run, item) {
    if (item.permission) {
      const card = makePermissionCard(run, item.permission);
      run.permCards[item.permission.id] = card;
      run.textEl.before(card);
      run.statusEl.textContent = tr("studio_perm_waiting", "Waiting for approval…");
      return;
    }
    if (item.delta) {
      run.textEl.append(item.delta);
      run.statusEl.textContent = tr("studio_writing", "Writing…");
      const stream = $("#ai-dock-stream", rootEl);
      if (stream) stream.scrollTop = stream.scrollHeight;
      return;
    }
    const a = item.activity;
    if (!a) return;
    if (a.kind === "status") {
      run.statusEl.textContent = a.code === "starting" ? `${tr("studio_starting", "Starting")} ${a.agent || ""}…` : tr("studio_waiting", "Working…");
    } else if (a.kind === "tool") {
      let row = run.tools.get(a.id);
      if (!row) {
        row = document.createElement("div");
        row.className = "ai-act-row running";
        run.actEl.appendChild(row);
        run.tools.set(a.id, row);
      }
      row.className = `ai-act-row ${a.state || "running"}`;
      const mark = a.state === "running" ? "⏳" : a.state === "error" ? "✖" : "✔";
      row.innerHTML = `<span>${mark}</span><b>${esc(a.name || "tool")}</b> <span class="muted">${esc(a.detail || a.summary || "")}</span>`;
      run.statusEl.textContent = a.state === "running" ? `${tr("studio_running_tool", "Running")} ${a.name || ""}…` : tr("studio_working", "Working…");
    } else if (a.kind === "note" && a.moved) {
      run.textEl.textContent = "";
    }
  }

  async function finishRun(res) {
    const run = S.activeRun;
    S.activeRun = null;
    Object.values(run?.permCards || {}).forEach((c) => c.remove());
    const agentMsg = {
      role: "agent",
      text: res.reply || res.error || "",
      engine: res.engine_label || res.engine || "AI",
      model: res.model || "",
      error: Boolean(res.error && !res.cancelled),
      activity: res.activity || [],
      duration: res.duration || 0,
    };
    S.messages.push(agentMsg);
    run?.el.replaceWith(renderBubble(agentMsg));
    if (res.conversation_id) S.convId = res.conversation_id;
    await loadConversations(S.convId);
    const sendBtn = rootEl ? $("#ai-dock-send", rootEl) : null;
    if (sendBtn) {
      sendBtn.classList.add("primary");
      sendBtn.classList.remove("danger");
      sendBtn.innerHTML = `${icon("play")} ${esc(tr("studio_send", "Send"))}`;
    }
    const convSel = rootEl ? $("#ai-dock-conv", rootEl) : null;
    if (convSel) {
      convSel.innerHTML = `<option value="">${esc(tr("ai_new_chat", "New chat"))}</option>` +
        S.conversations.map((c) => `<option value="${esc(c.id)}" ${c.id === S.convId ? "selected" : ""}>${esc(c.title)} (${c.messages})</option>`).join("");
    }
    const stream = rootEl ? $("#ai-dock-stream", rootEl) : null;
    if (stream) stream.scrollTop = stream.scrollHeight;
  }

  function onEvent(ev) {
    if (!ev || ev.type !== "ai_hub") return;
    if (!S.activeRun || ev.run_id !== S.activeRun.id) {
      if (ev.run_id) {
        const list = earlyEvents.get(ev.run_id) || [];
        list.push(ev);
        earlyEvents.set(ev.run_id, list.slice(-300));
      }
      return;
    }
    (ev.events || []).forEach((item) => applyEventItem(S.activeRun, item));
    if (ev.finished) finishRun(ev.result || {});
  }

  return { open, toggle, close, updateContext, sendPrompt, onEvent, get isOpen() { return S.open; } };
})();
window.AIPanel = AIPanel;
