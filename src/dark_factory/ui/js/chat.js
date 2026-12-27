// The Chat tab: the single conversation with the factory. Without @mentions the owner talks to the assistant (the
// CLI they chose); @Name goes straight to that agent. Notices, questions and Allow/Deny cards arrive in the stream.

import { t } from "./i18n.js";
const CLI_LABEL = { claude: "Claude Code", cursor: "Cursor", opencode: "OpenCode", antigravity: "Antigravity" };

export async function chatScreen(ctx) {
  const { app, api, esc, nameOf, state, openTimeline } = ctx;
  const $ = (sel) => app.querySelector(sel);
  let entries = [];
  let assistant = {};

  app.innerHTML = `<div class="chat home" style="margin:-22px">
    <aside>
      <h2>Dark Factory</h2>
      <div class="mut">${t("Your assistant runs the CLI you choose, in the factory's folder. Write <code>@Name</code> to talk to an agent directly.")}</div>
      <label>CLI</label><select id="as-provider"></select>
      <label>${t("Model")}</label><input type="text" id="as-model">
      <label>${t("Permission mode")}</label><select id="as-mode"></select>
      <div class="mut" id="as-hint"></div>
      <div class="toolbar"><button class="btn" id="as-save">${t("Save")}</button><button class="btn" id="as-reset">${t("New conversation")}</button></div>
      <div class="st err" id="as-error"></div>
      <h3>${t("Team")}</h3><div id="as-team"></div>
    </aside>
    <div>
      <div class="msgs" id="msgs"></div>
      <div class="compose">
        <div class="mention" id="mention" hidden></div>
        <textarea id="inp" rows="2" placeholder="${t("Ask the factory for anything, or @Name to talk to an agent (Enter sends, Shift+Enter breaks the line)")}"></textarea>
        <button class="btn pri" id="send">${t("Send")}</button>
      </div>
      <div class="mut busy" id="busy"></div>
    </div>
  </div>`;

  // ---------- assistant settings ----------
  const drawSettings = () => {
    const modes = assistant.modes || {};
    $("#as-provider").innerHTML = Object.keys(modes).map((p) => `<option value="${p}" ${p === assistant.provider ? "selected" : ""}>${esc(CLI_LABEL[p] || p)}</option>`).join("");
    $("#as-model").value = assistant.model || "";
    drawModes(assistant.provider, assistant.mode);
    $("#busy").textContent = assistant.busy ? t("{cli} is working…", { cli: CLI_LABEL[assistant.provider] || assistant.provider }) : "";
  };
  const drawModes = (provider, chosen) => {
    const list = (assistant.modes || {})[provider] || [];
    $("#as-mode").innerHTML = list.map((m) => `<option ${m === chosen ? "selected" : ""}>${esc(m)}</option>`).join("");
    $("#as-hint").textContent = ["claude", "antigravity"].includes(provider)
      ? t("It asks you here (Allow or Deny) before what its mode does not allow.")
      : t("This CLI cannot ask in the chat: what its mode does not allow is refused.");
  };
  $("#as-provider").onchange = () => drawModes($("#as-provider").value, null);
  $("#as-save").onclick = async () => {
    $("#as-error").textContent = "";
    try {
      assistant = await api("/assistant", { method: "PUT", body: { provider: $("#as-provider").value, model: $("#as-model").value, mode: $("#as-mode").value } });
      drawSettings();
    } catch (e) { $("#as-error").textContent = e.message; }
  };
  $("#as-reset").onclick = async () => { assistant = await api("/assistant/reset", { method: "POST" }); drawSettings(); };

  // ---------- team: click a name to mention it ----------
  const active = () => state.agents.filter((a) => a.active !== false);
  $("#as-team").innerHTML = active().map((a) => `<div class="as-agent"><a href="#" data-mention="${esc(a.name)}">@${esc(a.name)}</a>
    <span class="mut">${esc(a.title || a.role || "")}</span> <a class="mut" href="#/chat/${esc(a.uuid)}" target="_blank" title="${esc(t("{name}'s own thread", { name: a.name }))}">${t("thread")}</a></div>`).join("")
    || `<div class="mut">${t('No agents yet. <a href="#/team">Hire them</a>, or ask the assistant to build the team.')}</div>`;
  app.querySelectorAll("[data-mention]").forEach((el) => el.onclick = (ev) => { ev.preventDefault(); insertMention(el.dataset.mention); });

  // ---------- the stream ----------
  const text = (s) => esc(s).replace(/\n/g, "<br>");
  const time = (e) => esc((e.at || "").slice(11, 16));
  const specLink = (id) => id ? `<a href="#" data-spec="${esc(id)}">${esc(id)}</a>` : "";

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

  function entryHTML(e, closed) {
    const d = e.data || {};
    switch (e.kind) {
      case "owner": {
        const to = (d.to || []).length ? ` → ${d.to.map((u) => esc(nameOf(u))).join(", ")}` : "";
        return `<div class="msg me"><div class="who">${t("You")}${to} · ${time(e)}</div>${text(e.text)}</div>`;
      }
      case "assistant":
        return `<div class="msg"><div class="who">Dark Factory · ${time(e)}</div>${text(e.text)}</div>`;
      case "tool":
        return `<details class="tool"><summary>${esc(e.text)}</summary>${d.input ? `<pre>${esc(JSON.stringify(d.input, null, 2))}</pre>` : ""}</details>`;
      case "error":
        return `<div class="msg sys err">${text(e.text)}</div>`;
      case "agent":
        return `<div class="msg agent"><div class="who">${esc(nameOf(e.agent))} · ${time(e)} · <a href="#/chat/${esc(e.agent)}" target="_blank">${t("thread")}</a></div>${text(e.text)}</div>`;
      case "question": {
        const open = !closed.has("q:" + d.question);
        return `<div class="msg agent ask" data-question="${esc(d.question)}"><div class="who">${esc(t("{name} asks", { name: nameOf(e.agent) }))} · ${time(e)}${d.spec ? " · " + specLink(d.spec) : ""}</div>${text(e.text)}
          ${open ? `<div class="q-answer"><textarea rows="2" placeholder="${t("Your answer")}"></textarea><button class="btn pri" data-answer>${t("Answer")}</button></div><div class="st err"></div>` : `<div class="mut">${t("Answered.")}</div>`}</div>`;
      }
      case "permission": {
        const decided = entries.find((x) => x.kind === "decided" && x.data?.permission === d.permission);
        const body = d.input ? `<pre>${esc(JSON.stringify(d.input, null, 2))}</pre>` : "";
        const actions = decided ? `<div class="mut">${decided.data.allow ? t("Allowed.") : t("Denied.")}</div>`
          : `<div class="toolbar"><button class="btn pri" data-allow="${esc(d.permission)}">${t("Allow")}</button><button class="btn danger" data-deny="${esc(d.permission)}">${t("Deny")}</button></div>`;
        return `<div class="msg perm"><div class="who">${t("Dark Factory wants to use <b>{tool}</b>", { tool: esc(d.tool) })} · ${time(e)}</div>${body}${actions}</div>`;
      }
      case "notice": {
        const open = !closed.has("n:" + e.id);
        let actions = "";
        if (open && d.event === "draft") actions = `<button class="btn pri" data-start="${esc(d.spec)}">${t("Start")}</button><button class="btn" data-changes="${esc(d.spec)}">${t("Ask for changes")}</button>`;
        if (open && d.event === "awaiting_owner") actions = `<button class="btn pri" data-approve="${esc(d.spec)}">${t("Approve merge")}</button><button class="btn danger" data-reject="${esc(d.spec)}">${t("Reject")}</button>`;
        const pr = d.pr ? ` · <a href="${esc(d.pr)}" target="_blank">PR</a>` : "";
        return `<div class="notice ${esc(d.event || "")}"><span class="mut">${time(e)}</span> ${text(d.tpl ? t(d.tpl, d.vals || {}).trim() : e.text)}${d.spec ? " · " + specLink(d.spec) : ""}${pr}
          ${actions ? `<div class="toolbar">${actions}</div>` : ""}</div>`;
      }
      default:
        return "";
    }
  }

  function draw() {
    const closed = closedOnes();
    const box = $("#msgs");
    const atBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
    box.innerHTML = entries.map((e) => entryHTML(e, closed)).join("")
      || `<div class="empty">${t("Tell the factory what you need. The assistant picks who takes it, drafts the spec with your spec writer, and brings it back here for your ok.")}</div>`;
    if (atBottom) box.scrollTop = 1e9;
    wire(box);
  }

  const act = async (fn, el) => {
    try { await fn(); } catch (e) { (el.closest(".msg, .notice")?.querySelector(".err") || el).insertAdjacentHTML("afterend", `<div class="st err">${esc(e.message)}</div>`); }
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

  // ---------- composer with @ autocomplete ----------
  const input = $("#inp");
  const popup = $("#mention");
  let choices = [];
  let picked = 0;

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
    popup.hidden = true;
  }
  function drawPopup() {
    const typed = typedMention();
    choices = typed === null ? [] : active().filter((a) => a.name.toLowerCase().startsWith(typed.toLowerCase()));
    popup.hidden = !choices.length;
    picked = Math.min(picked, Math.max(choices.length - 1, 0));
    popup.innerHTML = choices.map((a, i) => `<div class="${i === picked ? "on" : ""}" data-pick="${i}">@${esc(a.name)} <span class="mut">${esc(a.title || "")}</span></div>`).join("");
    popup.querySelectorAll("[data-pick]").forEach((el) => el.onmousedown = (ev) => { ev.preventDefault(); insertMention(choices[+el.dataset.pick].name); });
  }
  input.addEventListener("input", () => { picked = 0; drawPopup(); });
  input.addEventListener("keydown", (ev) => {
    if (!popup.hidden && choices.length) {
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") { ev.preventDefault(); picked = (picked + (ev.key === "ArrowDown" ? 1 : choices.length - 1)) % choices.length; drawPopup(); return; }
      if (ev.key === "Tab" || ev.key === "Enter") { ev.preventDefault(); insertMention(choices[picked].name); return; }
      if (ev.key === "Escape") { popup.hidden = true; return; }
    }
    if (ev.key === "Enter" && !ev.shiftKey) { ev.preventDefault(); send(); }
  });
  async function send() {
    const said = input.value.trim();
    if (!said) return;
    input.value = "";
    popup.hidden = true;
    try { await api("/chat", { method: "POST", body: { text: said } }); }
    catch (e) { input.value = said; $("#busy").textContent = e.message; }
  }
  $("#send").onclick = send;

  // ---------- live ----------
  state.onEvent = (kind, d) => {
    if (kind === "chat") { entries.push(d.entry); draw(); }
    if (kind === "assistant") { Object.assign(assistant, d); $("#busy").textContent = assistant.busy ? t("{cli} is working…", { cli: CLI_LABEL[assistant.provider] || assistant.provider }) : ""; }
  };
  const loaded = await api("/chat");
  entries = loaded.entries;
  assistant = loaded.assistant;
  drawSettings();
  draw();
  $("#msgs").scrollTop = 1e9;
  input.focus();
}
