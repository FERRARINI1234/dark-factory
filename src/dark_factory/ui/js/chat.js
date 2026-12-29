// The Chat tab: the single conversation with the factory. Without @mentions the owner talks to the assistant (the
// CLI they chose); @Name goes straight to that agent. Notices, questions and Allow/Deny cards arrive in the stream.
// Settings live in the composer, as in a CLI: /model, /cli and /permissions; Shift+Tab cycles the permission mode.

import { lang, t } from "./i18n.js";
import { markdown } from "./markdown.js";
const CLI_LABEL = { claude: "Claude Code", cursor: "Cursor", opencode: "OpenCode", antigravity: "Antigravity" };
const COLORS = ["#5ec3f2", "#a78bfa", "#3ecf8e", "#f5a524", "#f472b6", "#60a5fa", "#fb923c", "#2dd4bf"];
const ASSISTANT_COLOR = "#d97757";

export async function chatScreen(ctx) {
  const { app, api, esc, nameOf, state, openTimeline } = ctx;
  const $ = (sel) => app.querySelector(sel);
  let entries = [];
  let assistant = {};
  const doing = {}; // agent uuid → what it is doing now, from its trace

  app.innerHTML = `<div class="chat2">
    <div class="c-top">
      <span class="c-title" id="c-title"></span>
      <div class="c-top-actions">
        <div class="c-drop">
          <button class="c-tool" id="c-history" aria-haspopup="dialog" aria-expanded="false" title="${t("Conversations (/resume)")}"><svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/></svg>${t("History")}</button>
          <div class="c-hist" id="c-hist" role="dialog" aria-label="${t("Conversations")}" hidden></div>
        </div>
        <button class="c-tool" id="c-new" title="${t("New conversation (/new)")}"><svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14"/><path d="M5 12h14"/></svg>${t("New chat")}</button>
      </div>
    </div>
    <div class="c-thread" id="thread"><div class="c-col" id="msgs"></div></div>
    <div class="c-live" id="live"></div>
    <div class="c-composer">
      <div class="c-box">
        <div class="c-menu" id="menu" hidden></div>
        <div class="c-input">
          <span class="c-caret" aria-hidden="true">❯</span>
          <textarea id="inp" rows="1" aria-label="${t("Message to the factory")}"
            placeholder="${t("Ask the factory for anything · / for commands · @ to talk to an agent")}"></textarea>
          <button class="c-send" id="send" aria-label="${t("Send")}" title="${t("Send (Enter)")}"><svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="M5 12l7-7 7 7"/></svg></button>
        </div>
        <div class="c-status" id="status"></div>
        <div class="st err" id="c-error"></div>
      </div>
    </div>
  </div>`;

  // ---------- fill the window: only the thread scrolls ----------
  const root = $(".chat2");
  const fit = () => { if (root.isConnected) root.style.height = Math.max(320, innerHeight - root.getBoundingClientRect().top) + "px"; };
  fit();
  window.addEventListener("resize", fit);

  // ---------- who is who ----------
  const active = () => state.agents.filter((a) => a.active !== false);
  const colorOf = (uuid) => {
    const i = state.agents.findIndex((a) => a.uuid === uuid);
    return COLORS[(i < 0 ? 0 : i) % COLORS.length];
  };
  const initials = (name) => {
    const words = (name || "?").trim().split(/\s+/);
    return (words.length > 1 ? words[0][0] + words[1][0] : words[0].slice(0, 2)).toUpperCase();
  };
  const avatar = (name, color) => `<div class="c-av" style="background:${color}" aria-hidden="true">${esc(initials(name))}</div>`;
  const agentOf = (uuid) => state.agents.find((a) => a.uuid === uuid) || {};

  // ---------- the stream ----------
  const text = (s) => esc(s).replace(/(^|\s)@([\w-]+)/g, '$1<b class="c-at">@$2</b>').replace(/\n/g, "<br>");
  const time = (e) => esc((e.at || "").slice(11, 16));
  const specLink = (id) => id ? `<a href="#" data-spec="${esc(id)}">${esc(id)}</a>` : "";
  const cli = () => CLI_LABEL[assistant.provider] || assistant.provider || "";

  function closedOnes() {
    // which cards were already answered: a later entry settles a permission, a question, a draft or a merge
    // a draft closes when it starts (or a newer draft replaces it); a merge card when it is decided
    const SETTLES = { draft: ["draft", "spec"], awaiting_owner: ["awaiting_owner", "decided", "auto", "merged"] };
    const closed = new Set();
    const open = {};
    for (const e of entries) {
      const d = e.data || {};
      if (e.kind === "decided") closed.add("p:" + d.permission);
      if (e.kind === "answered") closed.add("q:" + d.question);
      if (e.kind !== "notice" || !d.spec) continue;
      for (const [card, settlers] of Object.entries(SETTLES)) {
        const key = card + ":" + d.spec;
        if (settlers.includes(d.event) && open[key]) { closed.add("n:" + open[key]); delete open[key]; }
      }
      if (SETTLES[d.event]) open[d.event + ":" + d.spec] = e.id;
    }
    return closed;
  }

  // the sender of an entry: consecutive entries of one sender share one header
  const sender = (e) => {
    if (["assistant", "tool", "permission"].includes(e.kind)) return "assistant";
    if (["agent", "question"].includes(e.kind)) return "agent:" + e.agent;
    return null;
  };
  const header = (e) => {
    if (sender(e) === "assistant") {
      return `<div class="c-who"><b>${t("Assistant")}</b><span class="c-role">${esc(cli())}${assistant.model ? " · " + esc(assistant.model) : ""}</span><span class="c-time">${time(e)}</span></div>`;
    }
    const a = agentOf(e.agent);
    return `<div class="c-who"><b>${esc(nameOf(e.agent))}</b><span class="c-role">${esc(a.title || a.role || "")}</span>
      <a class="c-role" href="#/chat/${esc(e.agent)}" target="_blank">${t("thread")}</a><span class="c-time">${time(e)}</span></div>`;
  };

  function bodyHTML(e, closed) {
    const d = e.data || {};
    switch (e.kind) {
      case "assistant":
      case "agent":
        return `<div class="c-text md-view">${markdown(e.text, { mentions: true })}</div>`;
      case "tool":
        return `<details class="c-step"><summary><span class="c-dot" aria-hidden="true">●</span> <b>${esc(e.text)}</b></summary>${d.input ? `<pre>${esc(JSON.stringify(d.input, null, 2))}</pre>` : ""}</details>`;
      case "question": {
        const open = !closed.has("q:" + d.question);
        return `<div class="c-card" data-question="${esc(d.question)}"><div class="c-card-title">${esc(t("{name} asks", { name: nameOf(e.agent) }))}${d.spec ? " · " + specLink(d.spec) : ""}</div>
          <div class="c-text md-view">${markdown(e.text, { mentions: true })}</div>
          ${open ? `<div class="q-answer"><textarea rows="2" placeholder="${t("Your answer")}"></textarea><button class="btn pri" data-answer>${t("Answer")}</button></div>` : `<div class="mut">${t("Answered.")}</div>`}</div>`;
      }
      case "permission": {
        const decided = entries.find((x) => x.kind === "decided" && x.data?.permission === d.permission);
        const body = d.input ? `<pre>${esc(JSON.stringify(d.input, null, 2))}</pre>` : "";
        const actions = decided ? `<div class="mut">${decided.data.allow ? t("Allowed.") : t("Denied.")}</div>`
          : `<div class="toolbar"><button class="btn pri" data-allow="${esc(d.permission)}">${t("Allow")}</button><button class="btn danger" data-deny="${esc(d.permission)}">${t("Deny")}</button></div>`;
        return `<div class="c-card ${decided ? "" : "c-perm"}"><div class="c-card-title"><span class="c-warn" aria-hidden="true">▲</span> ${t("Dark Factory wants to use <b>{tool}</b>", { tool: esc(d.tool) })}</div>${body}${actions}</div>`;
      }
      default:
        return "";
    }
  }

  function noticeHTML(e, closed) {
    const d = e.data || {};
    const open = !closed.has("n:" + e.id);
    let actions = "";
    if (open && d.event === "draft") actions = `<button class="btn pri" data-start="${esc(d.spec)}">${t("Start")}</button><button class="btn" data-changes="${esc(d.spec)}">${t("Ask for changes")}</button>`;
    if (open && d.event === "awaiting_owner") actions = `<button class="btn pri" data-approve="${esc(d.spec)}">${t("Approve merge")}</button><button class="btn danger" data-reject="${esc(d.spec)}">${t("Reject")}</button>`;
    const pr = d.pr ? ` · <a href="${esc(d.pr)}" target="_blank">PR</a>` : "";
    const said = text(d.tpl ? t(d.tpl, d.vals || {}).trim() : e.text);
    const line = `<div class="c-notice ${esc(d.event || "")}"><i aria-hidden="true">•</i><span>${said}${d.spec ? " · " + specLink(d.spec) : ""}${pr}</span><span class="c-time">${time(e)}</span></div>`;
    return actions ? `${line}<div class="c-notice-acts toolbar">${actions}</div>` : line;
  }

  function draw() {
    const closed = closedOnes();
    const thread = $("#thread");
    const atBottom = thread.scrollHeight - thread.scrollTop - thread.clientHeight < 80;
    const out = [];
    let group = null; // the open message group: { key, head, avatar, parts }
    // consecutive tool steps of one sender fold into one collapsible block that lists what ran
    const toolsHTML = (steps) => {
      const counts = {};
      for (const s of steps) { const n = (s.text || "").split("__").pop(); counts[n] = (counts[n] || 0) + 1; }
      const names = Object.entries(counts);
      const summary = names.slice(0, 4).map(([n, c]) => (c > 1 ? `${esc(n)} ×${c}` : esc(n))).join(" · ") + (names.length > 4 ? " …" : "");
      return `<details class="c-tools"><summary><span class="c-dot" aria-hidden="true">●</span> <b>${steps.length === 1 ? t("1 action run") : t("{count} actions run", { count: steps.length })}</b><span class="c-tools-names">${summary}</span></summary><div class="c-tools-list">${steps.map((s) => bodyHTML(s, closed)).join("")}</div></details>`;
    };
    // the calls of one turn sit in one block, where the first of them came; the next text closes it
    const flushTools = () => {
      if (group && group.tools.length) { group.parts.splice(group.toolSlot, 0, toolsHTML(group.tools)); group.tools = []; }
    };
    const flush = () => {
      if (group) { flushTools(); out.push(`<div class="c-msg">${group.avatar}<div class="c-main">${group.head}${group.parts.join("")}</div></div>`); }
      group = null;
    };
    for (const e of entries) {
      if (e.kind === "owner") {
        flush();
        const to = (e.data?.to || []).length ? `<div class="c-to">→ ${e.data.to.map((u) => esc(nameOf(u))).join(", ")}</div>` : "";
        out.push(`<div class="c-me"><div class="c-bubble">${text(e.text)}${to}</div></div>`);
        continue;
      }
      // a notice on the assistant's own turn stays in that message, so its tool calls keep one header
      if (e.kind === "notice" && group && group.key === "assistant") { group.parts.push(noticeHTML(e, closed)); continue; }
      if (e.kind === "notice") { flush(); out.push(noticeHTML(e, closed)); continue; }
      if (e.kind === "error") { flush(); out.push(`<div class="c-notice c-err"><i aria-hidden="true">!</i><span>${text(e.text)}</span><span class="c-time">${time(e)}</span></div>`); continue; }
      const key = sender(e);
      if (!key) continue;
      if (!group || group.key !== key) {
        flush();
        const mine = key === "assistant";
        group = { key, parts: [], tools: [], toolSlot: 0, head: header(e), avatar: mine ? avatar("DF", ASSISTANT_COLOR) : avatar(nameOf(e.agent), colorOf(e.agent)) };
      }
      if (e.kind === "tool") {
        if (!group.tools.length) group.toolSlot = group.parts.length;
        group.tools.push(e);
        continue;
      }
      flushTools();
      group.parts.push(bodyHTML(e, closed));
    }
    flush();
    $("#msgs").innerHTML = out.join("")
      || `<div class="c-empty">${t("Tell the factory what you need. The assistant picks who takes it, drafts the spec with your spec writer, and brings it back here for your ok.")}</div>`;
    if (atBottom) thread.scrollTop = 1e9;
    wire($("#msgs"));
  }

  const act = async (fn, el) => {
    try { await fn(); } catch (e) { el.insertAdjacentHTML("afterend", `<div class="st err">${esc(e.message)}</div>`); }
  };
  function wire(box) {
    box.querySelectorAll("[data-spec]").forEach((el) => el.onclick = (ev) => { ev.preventDefault(); openTimeline(el.dataset.spec); });
    box.querySelectorAll("[data-allow]").forEach((el) => el.onclick = () => act(() => api(`/chat/permissions/${el.dataset.allow}`, { method: "POST", body: { allow: true } }), el));
    box.querySelectorAll("[data-deny]").forEach((el) => el.onclick = () => act(() => api(`/chat/permissions/${el.dataset.deny}`, { method: "POST", body: { allow: false } }), el));
    box.querySelectorAll("[data-start]").forEach((el) => el.onclick = () => act(() => api(`/specs/${el.dataset.start}/draft`, { method: "POST", body: { start: true } }), el));
    box.querySelectorAll("[data-changes]").forEach((el) => el.onclick = () => {
      const changes = prompt(t("What should change in the draft?"));
      if (changes) act(() => api(`/specs/${el.dataset.changes}/draft`, { method: "POST", body: { start: false, changes } }), el);
    });
    box.querySelectorAll("[data-approve]").forEach((el) => el.onclick = () => act(() => api(`/specs/${el.dataset.approve}/approval`, { method: "POST", body: { approve: true, reasons: [] } }), el));
    box.querySelectorAll("[data-reject]").forEach((el) => el.onclick = () => {
      const reason = prompt(t("Why? Each line becomes a fix task."));
      if (reason) act(() => api(`/specs/${el.dataset.reject}/approval`, { method: "POST", body: { approve: false, reasons: reason.split("\n").filter(Boolean) } }), el);
    });
    box.querySelectorAll("[data-question]").forEach((el) => {
      const button = el.querySelector("[data-answer]");
      if (button) button.onclick = () => {
        const answer = el.querySelector("textarea").value.trim();
        if (answer) act(() => api(`/questions/${encodeURIComponent(el.dataset.question)}/answer`, { method: "POST", body: { text: answer } }), button);
      };
    });
  }

  // ---------- live: who is working right now ----------
  const elapsed = (since) => {
    if (!since) return "";
    const s = Math.max(0, Math.round((Date.now() - new Date(since).getTime()) / 1000));
    return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${String(s % 60).padStart(2, "0")}s`;
  };
  function drawLive() {
    const rows = [];
    if (assistant.busy) {
      const last = [...entries].reverse().find((e) => e.kind === "tool");
      rows.push({ name: t("Assistant"), color: ASSISTANT_COLOR, what: last ? "→ " + last.text : t("thinking…"), since: assistant.since });
    }
    for (const a of active()) {
      const st = a.state || {};
      if (st.status !== "working") continue;
      rows.push({ name: a.name, color: colorOf(a.uuid), what: doing[a.uuid] || (st.current_task ? t("on {task}", { task: st.current_task }) : t("working…")), since: st.turn_since });
    }
    $("#live").innerHTML = rows.map((r) => `<div class="c-live-row"><span class="c-spin" style="border-top-color:${r.color}" aria-hidden="true"></span>
      <span class="c-live-what"><b>${esc(r.name)}</b> ${esc(r.what)}</span><span class="c-time">${elapsed(r.since)}</span></div>`).join("");
  }
  const ticker = setInterval(() => {
    if (!root.isConnected) { clearInterval(ticker); window.removeEventListener("resize", fit); return; }
    drawLive();
  }, 1000);

  // ---------- status line ----------
  const modesOf = (provider) => (assistant.modes || {})[provider] || [];
  const modeClass = (mode) => (/plan/i.test(mode) ? "plan" : /auto|bypass|force|yolo|accept|dangerous/i.test(mode) ? "auto" : "ask");
  function drawStatus() {
    const working = active().filter((a) => (a.state || {}).status === "working").length;
    const f = state.factory || {};
    const spent = f.total_cost_usd;
    $("#status").innerHTML = `<button class="c-mode ${modeClass(assistant.mode || "")}" id="c-mode" title="${t("Permission mode")}">▸▸ ${esc(assistant.mode || "")}</button>
      <span class="c-k">${t("(shift+tab to cycle)")}</span><span class="c-sep">·</span><span>${esc(cli())}</span><span class="c-sep">·</span><span>${esc(assistant.model || "")}</span>
      <span class="c-sep">·</span><span>${t("{agents} agents · {working} working", { agents: active().length, working })}</span>
      ${spent != null ? `<span class="c-right">US$ ${Number(spent).toFixed(2)}${f.budget_usd ? " / US$ " + Number(f.budget_usd).toFixed(2) : ""}</span>` : ""}`;
    $("#c-mode").onclick = cycleMode;
  }
  async function configure(change) {
    $("#c-error").textContent = "";
    const next = { provider: assistant.provider, model: assistant.model, mode: assistant.mode, ...change };
    try {
      assistant = { ...assistant, ...(await api("/assistant", { method: "PUT", body: next })) };
      drawStatus();
      draw();
    } catch (e) { $("#c-error").textContent = e.message; }
  }
  function cycleMode() {
    const list = modesOf(assistant.provider);
    if (list.length) configure({ mode: list[(list.indexOf(assistant.mode) + 1) % list.length] });
  }
  const modelsOf = (provider) => (state.factory?.suggested_models || {})[provider] || [];
  function switchCli(provider) {
    const models = modelsOf(provider);
    const modes = modesOf(provider);
    configure({
      provider,
      model: models.includes(assistant.model) || !models.length ? assistant.model : models[0],
      mode: modes.includes(assistant.mode) ? assistant.mode : modes[0],
    });
  }

  // ---------- composer: / commands and @ mentions ----------
  const input = $("#inp");
  const menu = $("#menu");
  const CURRENT = t("✓ current");
  let choices = []; // { label, desc, mark, color, initials, run }
  let picked = 0;
  let moved = false;
  let title = "";

  const fill = (value) => { input.value = value; input.focus(); input.selectionStart = input.selectionEnd = value.length; picked = 0; moved = false; refresh(); };
  const done = () => { input.value = ""; refresh(); };
  async function newConversation() {
    done();
    if (!entries.length) return;
    try { conversations = await api("/chat/conversations", { method: "POST" }); }
    catch (e) { $("#c-error").textContent = e.message; }
  }
  const commands = () => [
    { label: "/model", desc: t("Change the assistant's model"), run: () => fill("/model ") },
    { label: "/cli", desc: t("Change the CLI (Claude Code, Cursor, OpenCode, Antigravity)"), run: () => fill("/cli ") },
    { label: "/permissions", desc: t("Change the permission mode"), run: () => fill("/permissions ") },
    { label: "/agents", desc: t("Talk to an agent"), run: () => fill("@") },
    { label: "/new", desc: t("New conversation (the current one stays in the history)"), run: newConversation },
    { label: "/resume", desc: t("Open or delete an earlier conversation"), run: () => { done(); toggleHistory(true); } },
  ];

  function typedMention() {
    const before = input.value.slice(0, input.selectionStart);
    const m = before.match(/(^|\s)@([^\s@]*)$/);
    return m ? m[2] : null;
  }
  function insertMention(name) {
    const caret = input.selectionStart ?? input.value.length;
    const before = input.value.slice(0, caret).replace(/(^|\s)@[^\s@]*$/, (all, sp) => sp);
    const after = input.value.slice(caret);
    const piece = (before && !before.endsWith(" ") ? " " : "") + "@" + name + " ";
    input.value = before + piece + after;
    input.focus();
    input.selectionStart = input.selectionEnd = (before + piece).length;
    refresh();
  }

  // what the menu offers for what is typed so far
  function options() {
    const value = input.value;
    const sub = value.match(/^\/(model|cli|permissions)\s+(.*)$/);
    if (sub) {
      const q = sub[2].trim().toLowerCase();
      if (sub[1] === "model") {
        title = t("Model (now: {model}) · or type another name and press Enter", { model: assistant.model || "" });
        return modelsOf(assistant.provider).filter((m) => m.toLowerCase().includes(q))
          .map((m) => ({ label: m, desc: "", mark: m === assistant.model ? CURRENT : "", run: () => { done(); configure({ model: m }); } }));
      }
      if (sub[1] === "cli") {
        title = t("CLI (now: {cli})", { cli: cli() });
        return Object.keys(assistant.modes || {}).filter((p) => (CLI_LABEL[p] || p).toLowerCase().includes(q))
          .map((p) => ({ label: CLI_LABEL[p] || p, desc: p, mark: p === assistant.provider ? CURRENT : "", run: () => { done(); switchCli(p); } }));
      }
      title = t("Permission mode (now: {mode})", { mode: assistant.mode || "" })
        + (assistant.asks === false ? " · " + t("This CLI cannot ask in the chat: what its mode does not allow is refused.") : "");
      return modesOf(assistant.provider).filter((m) => m.toLowerCase().includes(q))
        .map((m) => ({ label: m, desc: "", mark: m === assistant.mode ? CURRENT : "", run: () => { done(); configure({ mode: m }); } }));
    }
    title = "";
    if (/^\/\S*$/.test(value)) return commands().filter((c) => c.label.startsWith(value));
    const typed = typedMention();
    if (typed === null) return [];
    return active().filter((a) => a.name.toLowerCase().startsWith(typed.toLowerCase()))
      .map((a) => ({ label: "@" + a.name, desc: a.title || a.role || "", mark: (a.state || {}).status === "working" ? t("working") : "", color: colorOf(a.uuid), initials: initials(a.name), run: () => insertMention(a.name) }));
  }
  function refresh() {
    choices = options();
    if (!moved) picked = Math.max(0, choices.findIndex((c) => c.mark === CURRENT));
    picked = Math.min(picked, Math.max(choices.length - 1, 0));
    menu.hidden = !choices.length;
    menu.innerHTML = (title ? `<div class="c-menu-title">${esc(title)}</div>` : "")
      + choices.map((c, i) => `<button type="button" class="c-item ${i === picked ? "on" : ""}" data-pick="${i}">
          <span class="c-item-icon">${c.color ? `<span class="c-av sm" style="background:${c.color}">${esc(c.initials)}</span>` : ""}</span>
          <span class="c-item-label">${esc(c.label)}</span><span class="c-item-desc">${esc(c.desc)}</span><span class="c-item-mark">${esc(c.mark || "")}</span></button>`).join("")
      + `<div class="c-menu-foot">${t("↑↓ to move · Enter to choose · Esc to close")}</div>`;
    menu.querySelectorAll("[data-pick]").forEach((el) => el.onmousedown = (ev) => { ev.preventDefault(); choices[+el.dataset.pick].run(); });
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 200) + "px";
  }
  input.addEventListener("input", () => { moved = false; refresh(); });
  input.addEventListener("keydown", (ev) => {
    if (ev.key === "Tab" && ev.shiftKey) { ev.preventDefault(); cycleMode(); return; }
    if (!menu.hidden && choices.length) {
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        moved = true;
        picked = (picked + (ev.key === "ArrowDown" ? 1 : choices.length - 1)) % choices.length;
        refresh();
        return;
      }
      const typedName = /^\/model\s+\S+$/.test(input.value) && !moved && !choices.some((c) => c.label === input.value.split(/\s+/)[1]);
      if (ev.key === "Tab" || (ev.key === "Enter" && !ev.shiftKey && !typedName)) { ev.preventDefault(); choices[picked].run(); return; }
      if (ev.key === "Escape") { ev.preventDefault(); menu.hidden = true; return; }
    }
    if (ev.key === "Escape" && input.value.startsWith("/")) { done(); return; }
    if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); send(); }
  });
  async function send() {
    const said = input.value.trim();
    if (!said) return;
    const model = said.match(/^\/model\s+(\S+)$/);
    if (model) { done(); configure({ model: model[1] }); return; }
    if (said.startsWith("/")) { $("#c-error").textContent = t("Unknown command: {command}", { command: said.split(/\s/)[0] }); return; }
    input.value = "";
    refresh();
    try { await api("/chat", { method: "POST", body: { text: said } }); }
    catch (e) { input.value = said; $("#c-error").textContent = e.message; }
  }
  $("#send").onclick = send;

  // ---------- conversations: new, open and delete ----------
  let conversations = [];
  const hist = $("#c-hist");
  const when = (at) => at ? new Date(at).toLocaleString(lang, { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : "";
  function drawTitle() {
    const first = entries.find((e) => e.kind === "owner");
    $("#c-title").textContent = first ? first.text.replace(/\s+/g, " ").slice(0, 90) : t("New conversation");
  }
  function drawHistory() {
    hist.innerHTML = conversations.length ? conversations.map((c) => `<div class="c-conv${c.id === "current" ? " on" : ""}">
        <button class="c-conv-open" data-open="${esc(c.id)}"${c.id === "current" ? " disabled" : ""}>
          <span class="c-conv-title">${esc(c.title || t("(no message from you)"))}</span>
          <span class="c-conv-meta">${c.id === "current" ? esc(t("current")) + " · " : ""}${esc(when(c.at))} · ${esc(t("{count} entries", { count: c.count }))}</span>
        </button>
        <button class="c-conv-del" data-del="${esc(c.id)}" title="${t("Delete")}" aria-label="${t("Delete")}"><svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M6 7l1 13h10l1-13"/><path d="M9 7V4h6v3"/></svg></button>
      </div>`).join("") : `<div class="c-conv-empty">${t("No conversations yet.")}</div>`;
  }
  async function toggleHistory(open = hist.hidden) {
    hist.hidden = !open;
    $("#c-history").setAttribute("aria-expanded", String(open));
    if (!open) return;
    try { conversations = await api("/chat/conversations"); } catch (e) { $("#c-error").textContent = e.message; }
    drawHistory();
  }
  $("#c-history").onclick = (ev) => { ev.stopPropagation(); toggleHistory(); };
  $("#c-new").onclick = newConversation;
  hist.addEventListener("click", async (ev) => {
    ev.stopPropagation();
    const open = ev.target.closest("[data-open]");
    const del = ev.target.closest("[data-del]");
    try {
      if (open) { conversations = await api(`/chat/conversations/${open.dataset.open}/open`, { method: "POST" }); toggleHistory(false); }
      if (del) {
        const c = conversations.find((x) => x.id === del.dataset.del);
        if (!confirm(t("Delete the conversation \"{title}\"? This cannot be undone.", { title: c?.title || when(c?.at) }))) return;
        conversations = await api(`/chat/conversations/${del.dataset.del}`, { method: "DELETE" });
        drawHistory();
      }
    } catch (e) { $("#c-error").textContent = e.message; }
  });
  hist.addEventListener("keydown", (ev) => { if (ev.key === "Escape") { toggleHistory(false); $("#c-history").focus(); } });
  const closeHistory = (ev) => { if (!root.isConnected) document.removeEventListener("click", closeHistory); else if (!hist.hidden && !hist.contains(ev.target)) toggleHistory(false); };
  document.addEventListener("click", closeHistory);
  async function reloadConversation() {
    const fresh = await api("/chat");
    entries = fresh.entries;
    Object.assign(assistant, fresh.assistant);
    drawTitle(); draw(); drawLive(); drawStatus();
    $("#thread").scrollTop = 1e9;
    if (!hist.hidden) { conversations = await api("/chat/conversations"); drawHistory(); }
  }

  // ---------- events ----------
  state.onEvent = (kind, d) => {
    if (kind === "chat" && !d.entry) { reloadConversation(); return; }
    if (kind === "chat") { entries.push(d.entry); draw(); drawLive(); if (d.entry.kind === "owner") drawTitle(); }
    if (kind === "assistant") {
      if (d.busy && !assistant.busy) assistant.since = new Date().toISOString();
      Object.assign(assistant, d);
      drawLive();
      drawStatus();
    }
    if (kind === "trace" && d.agent) {
      if (d.event === "tool") doing[d.agent] = "→ " + (d.data?.name || "");
      else if (d.event === "text") doing[d.agent] = (d.data?.text || "").split("\n")[0].slice(0, 120);
      drawLive();
    }
    if (kind === "agent" && d.agent && d.status) {
      const a = state.agents.find((x) => x.uuid === d.agent);
      if (!a) return;
      const was = a.state || {};
      const since = d.status === "working" ? (was.status === "working" ? was.turn_since : new Date().toISOString()) : null;
      a.state = { ...was, status: d.status, turn_since: since };
      if (d.status !== "working") delete doing[d.agent];
      drawLive();
      drawStatus();
    }
  };
  const loaded = await api("/chat");
  entries = loaded.entries;
  assistant = loaded.assistant;
  if (assistant.busy) assistant.since = new Date().toISOString();
  drawTitle();
  drawStatus();
  draw();
  drawLive();
  refresh();
  $("#thread").scrollTop = 1e9;
  input.focus();
}
