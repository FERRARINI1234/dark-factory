// Dark Factory UI: the validated mock screens, fed by /api and live events from /api/events.
import { knowledgeScreen } from "./knowledge.js";
import { metricsScreen } from "./metrics.js";
import { historyScreen } from "./history.js";
import { boardScreen } from "./board.js";
import { reportScreen } from "./report.js";
import { rolesScreen, skillsScreen, mcpsScreen } from "./catalog.js";
import { hierarchyScreen } from "./hierarchy.js";
import { teamScreen, openMember } from "./team.js";
import { chatScreen } from "./chat.js";
import { t, lang, languages, loadLanguage, chooseLanguage } from "./i18n.js";

const $ = (sel) => document.querySelector(sel);
const app = $("#app");
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const usd = (v) => "US$ " + Number(v || 0).toFixed(2);
const num = (v) => Number(v || 0).toLocaleString(lang === "en" ? "en-US" : lang);
const STATUSES = ["todo", "doing", "blocked", "done"];

function statusLabel(st) {
  switch (st || "idle") {
    case "idle": return t("idle");
    case "working": return t("working");
    case "stuck": return t("stuck");
    case "resuming": return t("resuming");
    case "alerted": return t("alerted");
    default: return st.replaceAll("_", " ");
  }
}
function specStatusLabel(st) {
  switch (st) {
    case "draft": return t("draft");
    case "in_progress": return t("in progress");
    case "stuck": return t("stuck");
    case "tasks_done": return t("tasks done");
    case "in_qa": return t("in QA");
    case "pr_open": return t("PR open");
    case "in_review": return t("in review");
    case "changes_requested": return t("changes requested");
    case "approved": return t("approved");
    case "awaiting_owner": return t("awaiting the owner");
    case "awaiting_policy": return t("awaiting policy");
    case "merged": return t("merged");
    case "archived": return t("archived");
    default: return String(st ?? "").replaceAll("_", " ");
  }
}
function taskStatusLabel(st) {
  switch (st) {
    case "todo": return t("to do");
    case "doing": return t("doing");
    case "blocked": return t("blocked");
    case "done": return t("done");
    default: return st;
  }
}
function verdictLabel(v) {
  switch (v) {
    case "approved": return t("approved");
    case "changes": return t("changes");
    case "pending": return t("pending");
    case "waiting": return t("waiting");
    default: return v;
  }
}
function decisionLabel(d) {
  switch (d) {
    case "approve": return t("approved");
    case "reject": return t("rejected");
    case "request_changes": return t("changes requested");
    case "awaiting_owner": return t("awaiting the owner");
    default: return d;
  }
}
const statusClass = (st) => ({ working: "live", stuck: "err", resuming: "wait", alerted: "wait" })[st] || "idle";

async function api(path, options = {}) {
  const r = await fetch("/api" + path, {
    headers: { "Content-Type": "application/json", "X-Language": lang },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  const text = await r.text(); // 204 (remove an agent, role, skill or MCP server) has no body
  return text ? JSON.parse(text) : null;
}

const state = { factory: null, agents: [], feed: [] };
const nameOf = (uuid) => state.agents.find((p) => p.uuid === uuid)?.name
  || (state.factory?.removed_agents?.[uuid] ? t("{name} (removed)", { name: state.factory.removed_agents[uuid] }) : uuid || "—");
const groups = () => [["code_reviewers", t("Code reviewers")], ["qa", t("QA")], ["reviewers", t("PR reviewers")]];
const names = (uuids) => (uuids || []).map((u) => esc(nameOf(u))).join(", ") || "—";
const VERDICT = { approved: "done", changes: "err", pending: "wait", waiting: "idle" };
const validatorsHTML = (list) => (list || []).map((v) =>
  `<span class="tag" title="${esc(v.focus || t("no focus"))}">${esc(nameOf(v.agent))}${v.focus ? " · " + esc(v.focus) : ""} <span class="st ${VERDICT[v.verdict] || "idle"}">${esc(verdictLabel(v.verdict))}</span></span>`).join(" ");

async function reload() {
  [state.factory, state.agents] = await Promise.all([api("/factory"), api("/agents")]);
  $("#title").innerHTML = `Dark Factory <span class="hd-sep">/</span> <span class="hd-name">${esc(state.factory.name)}</span>`;
  drawStatus();
  drawSetup();
}

// What the factory still lacks to take requests: shown on every screen until it is fixed.
function drawSetup() {
  const f = state.factory;
  const box = $("#setup");
  const missing = [];
  if (!state.agents.length) missing.push(t("no members yet: bring in {roles}, {skills} and {mcps} (or import what you already use in Claude Code, Cursor, OpenCode or Antigravity), then add members in {team}", {
    roles: `<a href="#/roles">${t("Subagents")}</a>`, skills: `<a href="#/skills">${t("Skills")}</a>`, mcps: `<a href="#/mcps">${t("MCPs")}</a>`, team: `<a href="#/team">${t("Team")}</a>`,
  }));
  const notes = [];
  if (state.agents.length && !f.supervisor) notes.push(t("no Supervisor: the assistant names who takes each request ({choose})", { choose: `<a href="#" id="setup-sup">${t("choose one")}</a>` }));
  if (state.agents.length && !(f.code_reviewers || []).length) notes.push(t("no code reviewer: tasks are integrated without code review"));
  if (state.agents.length && !(f.reviewers || []).length) notes.push(t("no PR reviewer: you approve each merge yourself"));
  box.hidden = !missing.length && !notes.length;
  box.className = missing.length ? "setup err" : "setup";
  box.innerHTML = missing.length ? `<b>${t("Setup incomplete.")}</b> ${missing.join(". ")}.`
    : `<span class="mut">${notes.join(" · ")}. <a href="#" id="setup-val">${t("Edit validators")}</a></span>`;
  const sup = $("#setup-sup");
  if (sup) sup.onclick = (ev) => { ev.preventDefault(); openGroups(); };
  const val = $("#setup-val");
  if (val) val.onclick = (ev) => { ev.preventDefault(); openGroups(); };
}

// ---------- screens ----------
const screens = {
  async home() {
    await chatScreen({ app, api, esc, nameOf, state, openTimeline });
  },
  async metrics(arg) {
    await metricsScreen({ app, api, esc, arg });
  },

  async report() {
    await reportScreen({ app, api, esc });
  },

  async knowledge(arg) {
    await knowledgeScreen({ app, api, esc, arg });
  },

  async roles() {
    await rolesScreen({ app, api, esc, route, state });
  },

  async skills() {
    await skillsScreen({ app, api, esc, route, state });
  },

  async mcps() {
    await mcpsScreen({ app, api, esc, route, state });
  },

  async board() {
    await boardScreen({ app, api, esc, state, openTimeline });
  },

  async factory() {
    const f = state.factory;
    const specs = await api("/specs");
    const working = state.agents.filter((p) => p.state?.status === "working").length;
    app.innerHTML = `<h1>${esc(f.name)}</h1><div class="mut">${esc(f.description || "")}</div>
      <div class="kpis"><div><small>${t("Agents")}</small><span>${state.agents.length}</span></div>
      <div><small>${t("Working now")}</small><span>${working}</span></div>
      <div><small>${t("Specs")}</small><span>${specs.length}</span></div>
      <div><small>${t("Total spend")}</small><span>${usd(f.total_cost_usd)}</span></div>
      <div><small>${t("Budget")}</small><span>${f.budget_usd ? usd(f.budget_usd) : "—"}</span></div></div>
      <div class="kv"><span>${t("Target repository")}</span><span>${t("{repo} · base {branch}", { repo: `<code>${esc(f.target_repo)}</code>`, branch: `<code>${esc(f.base_branch)}</code>` })}</span>
      <span>${t("Supervisor")}</span><span>${f.supervisor ? esc(nameOf(f.supervisor)) : `<span class="st err">${t("none")}</span>`}</span>
      <span>${t("Curator")}</span><span>${f.curator ? esc(nameOf(f.curator)) : `<span class="mut">${t("none")}</span>`}</span>
      <span>${t("Code reviewers")}</span><span>${names(f.code_reviewers)}</span>
      <span>${t("QA")}</span><span>${names(f.qa)}${f.qa_command ? ` · <code>${esc(f.qa_command)}</code>` : ""}</span>
      <span>${t("PR reviewers")}</span><span>${names(f.reviewers)} <button class="btn" id="bt-groups">${t("Edit Supervisor, curator and validators")}</button></span>
      <span>${t("Parallelism")}</span><span>${t("{count} sessions", { count: esc(f.max_parallel) })}</span>
      <span>${t("Status")}</span><span class="st ${f.paused ? "wait" : "live"}">${f.paused ? t("paused · {reason}", { reason: esc(f.reason) }) : t("running")}</span>
      <span>${t("Browser notifications")}</span><span><button class="btn" id="bt-notify">${notificationsOn() ? t("Turn off") : t("Turn on")}</button>
      <span class="mut">${t("stuck agent, failing checks, budget reached, PR opened, merge, questions for you")}</span></span></div>`;
    $("#bt-groups").onclick = openGroups;
    $("#bt-notify").onclick = async () => {
      if (notificationsOn()) localStorage.removeItem("df-notifications");
      else if ("Notification" in window && (await Notification.requestPermission()) === "granted") localStorage.setItem("df-notifications", "1");
      route();
    };
  },

  async specs(arg, sub) {
    if (arg && sub === "history") return historyScreen({ app, api, esc, state, specId: decodeURIComponent(arg) });
    const specs = await api("/specs");
    if (!specs.length) {
      app.innerHTML = `<h1>${t("Specs")}</h1><div class="empty">${t("No specs yet. Send a request: the Supervisor turns it into a spec and tasks.")}</div>`;
      return;
    }
    app.innerHTML = `<h1>${t("Specs")}</h1>` + specs.map((s) => `<div class="card" style="margin-bottom:14px">
      <h3>${esc(s.id)} · ${esc(s.title)} <button class="btn" data-timeline="${esc(s.id)}">${t("Timeline")}</button>
        <a class="btn" href="#/specs/${encodeURIComponent(s.id)}/history">${t("History")}</a></h3>
      <div class="mut">${t("status {status} · owner {owner}", { status: `<b>${esc(specStatusLabel(s.status))}</b>`, owner: esc(nameOf(s.owner)) })}${s.pr?.url ? " · " + t("PR {url} ({status})", { url: `<code>${esc(s.pr.url)}</code>`, status: esc(s.pr.status) }) : ""}</div>
      <div class="validators"><span class="mut">${t("Code review")}</span> ${validatorsHTML(s.code_reviewers) || "—"}
        <span class="mut">${t("QA")}</span> ${s.no_qa ? t("none") : validatorsHTML(s.qa) || "—"}
        <span class="mut">${t("PR review")}</span> ${validatorsHTML(s.reviewers) || "—"}</div>
      ${s.budget_blocked ? `<div class="toolbar"><span class="st err">${t("blocked by the budget")}</span><button class="btn" data-raise="${esc(s.id)}">${t("Raise budget")}</button></div>` : ""}
      ${s.status === "awaiting_owner" ? (state.factory.approval === "owner"
        ? `<div class="toolbar"><button class="btn pri" data-approve="${esc(s.id)}">${t("Approve merge")}</button><button class="btn danger" data-reject="${esc(s.id)}">${t("Reject")}</button></div>`
        : `<div class="st wait">${t("The reviewer approved: merge on the host; the factory carries on by itself.")}</div>`) : ""}
      <div class="kanban">${STATUSES.map((st) => `<div class="col"><h4>${taskStatusLabel(st)}</h4>${s.tasks.filter((task) => task.status === st).map((task) => `
        <div class="t"><b>${esc(task.id)}</b> ${esc(task.title)}<br><span class="mut">${esc(nameOf(task.assignee))}</span>
        ${task.awaiting_review ? `<span class="tag">${t("review")}</span>` : ""}${(task.code_review || []).length ? `<div>${validatorsHTML(task.code_review)}</div>` : ""}${task.blocker ? `<div class="st err">${esc(task.blocker)}</div>` : ""}
        ${task.commit ? `<div><code>${esc(task.commit.slice(0, 8))}</code></div>` : ""}</div>`).join("")}</div>`).join("")}</div></div>`).join("");
    app.querySelectorAll("[data-timeline]").forEach((b) => (b.onclick = () => openTimeline(b.dataset.timeline)));
    const decide = async (id, approve, reasons = []) => {
      try { await api(`/specs/${encodeURIComponent(id)}/approval`, { method: "POST", body: { approve, reasons } }); }
      catch (e) { alert(e.message); }
      route();
    };
    app.querySelectorAll("[data-raise]").forEach((b) => (b.onclick = async () => {
      const amount = Number(prompt(t("How much to add to this spec's budget (US$)?"), "5"));
      if (!(amount > 0)) return;
      try { await api(`/specs/${encodeURIComponent(b.dataset.raise)}/raise-budget`, { method: "POST", body: { more_usd: amount } }); }
      catch (e) { alert(e.message); }
      route();
    }));
    app.querySelectorAll("[data-approve]").forEach((b) => (b.onclick = () => decide(b.dataset.approve, true)));
    app.querySelectorAll("[data-reject]").forEach((b) => (b.onclick = () => {
      const text = prompt(t("Reasons for rejecting (one per line; each becomes a task):"));
      if (text && text.trim()) decide(b.dataset.reject, false, text.split("\n"));
    }));
  },

  async runs() {
    await hierarchyScreen({ app, api, state, openAgent, statusLabel, reload, nameOf });
  },

  async team() {
    await teamScreen({ app, api, state, statusLabel, reload, route });
  },

  async files() {
    const tree = await api("/files?depth=4");
    const ul = (items) => `<ul>${items.map((i) => i.folder
      ? `<li class="dir">📁 ${esc(i.label || i.name)}${i.children ? ul(i.children) : ""}</li>`
      : `<li data-c="${esc(i.path)}">📄 ${esc(i.name)}</li>`).join("")}</ul>`;
    app.innerHTML = `<h1>${t("Factory files")}</h1><div class="mut">${t("Everything is .md in the factory's git (repo/, worktrees/ and .runtime/ stay out of version control).")}</div>
      <div class="files" style="margin-top:12px"><div class="card">${ul(tree)}</div><div><pre class="md" id="file-view">${t("Pick a file.")}</pre></div></div>`;
    app.querySelectorAll("li[data-c]").forEach((li) => li.addEventListener("click", async (ev) => {
      ev.stopPropagation();
      $("#file-view").textContent = (await api("/file?path=" + encodeURIComponent(li.dataset.c))).content;
    }));
  },

  async chat(uuid) {
    const p = await api("/agents/" + uuid);
    document.title = t("Chat · {name}", { name: p.name });
    app.innerHTML = `<div class="chat" style="margin:-22px"><aside><h2>${esc(p.name)}</h2><div class="mut">${esc(p.title)}</div>
      <div class="kv"><span>${t("Provider")}</span><span>${esc(p.provider)} · ${esc(p.model)}</span><span>${t("Subagent")}</span><span>${esc(p.role)}</span>
      <span>${t("Manager")}</span><span>${esc(nameOf(p.manager))}</span><span>${t("Status")}</span><span id="ch-st">${esc(statusLabel(p.state?.status))}</span><span>${t("Isolation")}</span><span>${esc(p.isolation || "")}</span></div>
      ${p.state?.status === "stuck" ? `<button class="btn danger" id="bt-resume">${t("Resume agent")}</button>` : ""}
      <label class="check"><input type="checkbox" id="urgent"> ${t("Urgent (interrupts the current turn)")}</label></aside>
      <div><div class="msgs" id="msgs"></div><div class="compose"><input id="inp" placeholder="${t("Talk to {name}: your message enters the session as an intervention", { name: esc(p.name) })}">
      <button class="btn pri" id="send">${t("Send")}</button></div></div></div>`;
    const draw = async () => {
      const conversation = await api(`/agents/${uuid}/chat`);
      $("#msgs").innerHTML = conversation.map((m) => {
        const cls = m.role === "entry" ? "me" : m.role === "tool" ? "sys" : "";
        const who = m.role === "entry" ? t("to {name}", { name: p.name }) : m.role === "tool" ? t("tool") : p.name;
        return `<div class="msg ${cls}"><div class="who">${esc(who)} · ${esc((m.at || "").slice(11, 19))}</div>${esc(m.text).replace(/\n/g, "<br>")}</div>`;
      }).join("");
      $("#msgs").scrollTop = 1e9;
    };
    const resume = $("#bt-resume");
    if (resume) resume.onclick = async () => {
      await api(`/agents/${uuid}/resume`, { method: "POST" });
      resume.remove();
      $("#ch-st").textContent = statusLabel("idle");
    };
    const send = async () => {
      const i = $("#inp");
      if (!i.value.trim()) return;
      await api(`/agents/${uuid}/chat`, { method: "POST", body: { text: i.value, urgent: $("#urgent").checked } });
      i.value = "";
    };
    $("#send").addEventListener("click", send);
    $("#inp").addEventListener("keydown", (e) => e.key === "Enter" && send());
    state.onEvent = (kind, d) => {
      if (d.agent === uuid) { draw(); if (d.status) $("#ch-st").textContent = statusLabel(d.status); }
    };
    await draw();
  },
};


// ---------- drawer, editor, roles, request ----------
function eventLabel(kind) {
  switch (kind) {
    case "spec": return t("spec");
    case "task": return t("task");
    case "checks": case "checks_aborted": return t("checks");
    case "commit": return t("commit");
    case "review": return t("review");
    case "qa": return t("QA");
    case "stuck": return t("stuck");
    case "approval": return t("owner");
    case "budget": return t("budget");
    default: return kind;
  }
}
function describeEvent(ev) {
  const who = nameOf(ev.assignee || ev.agent || ev.reviewer || ev.qa);
  switch (ev.kind) {
    case "spec": return `→ <b>${esc(specStatusLabel(ev.status))}</b>${ev.pr && ev.status === "pr_open" ? ` · <code>${esc(ev.pr)}</code>` : ""}`;
    case "task": return `<b>${esc(ev.task)}</b> ${esc(ev.action || ev.status)}${ev.reason ? `: ${esc(ev.reason)}` : ""} · ${esc(who)}`;
    case "checks": return `${esc(ev.label)}${ev.task ? " " + esc(ev.task) : ""}: <span class="st ${ev.ok ? "live" : "err"}">${ev.ok ? t("ok") : t("failed")}</span>`;
    case "checks_aborted": return `${esc(ev.label)}${ev.task ? " " + esc(ev.task) : ""}: ${t("aborted")}${ev.error ? ` · ${esc(ev.error)}` : ""}`;
    case "review": return `${esc(decisionLabel(ev.decision))} · ${esc(who)}${ev.comments ? `<div class="mut">${esc(ev.comments)}</div>` : ""}`;
    case "qa": return `${esc(decisionLabel(ev.decision))}${ev.reasons ? `<div class="mut">${ev.reasons.map(esc).join("<br>")}</div>` : ""}`;
    case "approval": return `${esc(decisionLabel(ev.decision))}${ev.reasons?.length ? `<div class="mut">${ev.reasons.map(esc).join("<br>")}</div>` : ""}`;
    case "budget": return ev.reached ? t("budget reached · {cost} of {budget}", { cost: usd(ev.cost_usd), budget: usd(ev.budget_usd) }) : t("budget raised to {budget}", { budget: usd(ev.budget_usd) });
    case "stuck": return t("{who} on {task}: {reason}", { who: esc(who), task: esc(ev.task), reason: esc(ev.reason) });
    default: return esc(ev.action || "");
  }
}

async function openTimeline(specId) {
  const events = await api(`/specs/${encodeURIComponent(specId)}/timeline`);
  const d = $("#drawer");
  d.innerHTML = `<button class="btn" style="float:right" id="close">✕</button><h2>${t("{spec} · timeline", { spec: esc(specId) })}</h2>
    ${events.length ? `<ol class="timeline">${events.map((ev) => `<li><small>${esc(ev.at.slice(5, 16).replace("T", " "))} · US$ ${Number(ev.running_cost_usd).toFixed(4)}</small>
      <span class="tag">${esc(eventLabel(ev.kind))}</span> ${describeEvent(ev)}</li>`).join("")}</ol>`
      : `<div class="empty">${t("No events recorded for this spec.")}</div>`}`;
  d.classList.add("open");
  $("#close").onclick = () => d.classList.remove("open");
}

async function openAgent(uuid) {
  const p = await api("/agents/" + uuid);
  const d = $("#drawer");
  d.innerHTML = `<button class="btn" style="float:right" id="close">✕</button><h2>${esc(p.name)}</h2><div class="mut">${esc(p.title)} · <code>${esc(p.uuid)}</code></div>
    <div class="toolbar"><button class="btn pri" id="d-chat">${t("Open chat")}</button><button class="btn" id="d-edit">${t("Edit agent")}</button></div>
    <div class="kv"><span>${t("Subagent")}</span><span>${esc(p.role)}</span><span>${t("Skills")}</span><span>${esc((p.skills || []).join(", ") || "—")}</span>
    <span>${t("MCPs")}</span><span>${esc((p.mcps || []).join(", ") || "—")}</span><span>${t("Context window")}</span><span>${t("{count} tokens", { count: num(p.context_window_max) })}</span>
    <span>${t("Can add members")}</span><span>${p.can_hire ? t("yes, up to {max}", { max: esc(p.max_reports) }) : t("no")}</span></div>
    ${["AGENT.md", "MEMORY.md", "TASKS.md"].map((n) => `<h3>${n}</h3><pre class="md">${esc(p.files[n])}</pre>`).join("")}`;
  d.classList.add("open");
  $("#close").onclick = () => d.classList.remove("open");
  $("#d-chat").onclick = () => window.open(location.pathname + "#/chat/" + uuid, "_blank");
  $("#d-edit").onclick = () => { $("#drawer").classList.remove("open"); editMember(p); };
}

const editMember = (p = null) => openMember({ api, state, reload, route }, p);

function openGroups() {
  const f = state.factory;
  const m = $("#modal");
  const active = state.agents.filter((p) => p.active !== false);
  m.innerHTML = `<div class="form"><h2>${t("Supervisor, curator and validators")}</h2><div class="mut">${t("Validators are optional: each spec picks its own from these groups, with a focus. With no PR reviewer, you approve the merge.")}</div>
    <label>${t("Supervisor (receives the requests and coordinates the team)")}</label><select id="g-sup"><option value="">${t("— none")}</option>
      ${active.map((p) => `<option value="${esc(p.uuid)}" ${p.uuid === f.supervisor ? "selected" : ""}>${esc(p.name)} · ${esc(p.title)}</option>`).join("")}</select>
    <label>${t("Curator (curates the knowledge base after each merge)")}</label><select id="g-cur"><option value="">${t("— none")}</option>
      ${active.map((p) => `<option value="${esc(p.uuid)}" ${p.uuid === f.curator ? "selected" : ""}>${esc(p.name)} · ${esc(p.title)}</option>`).join("")}</select>
    ${groups().map(([kind, label]) => `<label>${label}</label><div class="checks" data-kind="${kind}">${active.map((p) =>
      `<label><input type="checkbox" value="${esc(p.uuid)}" ${(f[kind] || []).includes(p.uuid) ? "checked" : ""}> ${esc(p.name)} <span class="mut">${esc(p.title)}</span></label>`).join("")}</div>`).join("")}
    <div class="st err" id="g-error"></div>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="g-cancel">${t("Cancel")}</button><button class="btn pri" id="g-save">${t("Save")}</button></div></div>`;
  m.classList.add("open");
  $("#g-cancel").onclick = () => m.classList.remove("open");
  $("#g-save").onclick = async () => {
    try {
      if (($("#g-sup").value || null) !== (f.supervisor || null)) await api("/factory/supervisor", { method: "PUT", body: { agent: $("#g-sup").value || null } });
      if (($("#g-cur").value || null) !== (f.curator || null)) await api("/factory/curator", { method: "PUT", body: { agent: $("#g-cur").value || null } });
      for (const [kind] of groups()) {
        const members = [...m.querySelectorAll(`[data-kind="${kind}"] input:checked`)].map((i) => i.value);
        await api("/factory/validators/" + kind, { method: "PUT", body: { members } });
      }
    } catch (e) { $("#g-error").textContent = e.message; return; }
    m.classList.remove("open");
    await reload(); route();
  };
}

function openRequest() {
  const m = $("#modal");
  const people = state.agents.filter((a) => a.active !== false);
  const options = (none) => `<option value="">${none}</option>` + people.map((a) => `<option value="${esc(a.uuid)}">${esc(a.name)} · ${esc(a.title || a.role)}</option>`).join("");
  m.innerHTML = `<div class="form"><h2>${t("New request")}</h2><div class="mut">${t("It goes to whoever takes it: they write the spec (or the spec writer drafts it for your ok) and do or delegate the work. In the Chat, the assistant picks them for you.")}</div>
    <label>${t("Title")}</label><input type="text" id="rq-title"><label>${t("Description")}</label><textarea id="rq-text" rows="8"></textarea>
    <div class="f2"><div><label>${t("Who takes it")}</label><select id="rq-to">${options(state.factory.supervisor ? t("The Supervisor") : t("Choose an agent"))}</select></div>
    <div><label>${t("Spec writer")}</label><select id="rq-writer">${options(t("None (they write it)"))}</select></div></div>
    <label>${t("Priority")}</label><select id="rq-prio"><option value="normal">${t("normal")}</option><option value="high">${t("high")}</option><option value="low">${t("low")}</option></select>
    <h3>${t("Who validates")}</h3><div class="mut">${t("One per line, as {format}. Leave empty and whoever takes it asks you (validators are optional).", { format: `<code>${t("Name: focus")}</code>` })}</div>
    <label>${t("Code review")}</label><textarea id="rq-cr" rows="2" placeholder="${t("Code Reviewer: SOLID and naming")}"></textarea>
    <label>${t("QA")}</label><textarea id="rq-qa" rows="2" placeholder="${t("QA: business rules")}"></textarea>
    <label><input type="checkbox" id="rq-noqa"> ${t("No QA (a simple task)")}</label>
    <label>${t("PR review")}</label><textarea id="rq-rv" rows="2" placeholder="${t("Reviewer: backend")}"></textarea>
    <label><input type="checkbox" id="rq-generic"> ${t("Use the generic validator where none is named")}</label>
    <div class="st err" id="rq-error"></div>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="rq-cancel">${t("Cancel")}</button><button class="btn pri" id="rq-send">${t("Send")}</button></div></div>`;
  m.classList.add("open");
  const lines = (id) => $(id).value.split("\n").map((l) => l.trim()).filter(Boolean);
  $("#rq-cancel").onclick = () => m.classList.remove("open");
  $("#rq-send").onclick = async () => {
    if (!$("#rq-title").value.trim()) return;
    const body = {
      title: $("#rq-title").value, text: $("#rq-text").value, priority: $("#rq-prio").value,
      code_reviewers: lines("#rq-cr"), qa: lines("#rq-qa"), reviewers: lines("#rq-rv"),
      no_qa: $("#rq-noqa").checked, generic: $("#rq-generic").checked,
      to: $("#rq-to").value || null, writer: $("#rq-writer").value || null,
    };
    try { await api("/requests", { method: "POST", body }); }
    catch (e) { $("#rq-error").textContent = e.message; return; }
    m.classList.remove("open");
  };
}

// ---------- questions for the owner ----------
async function drawQuestions() {
  const box = $("#questions");
  const open = await api("/questions?open=1").catch(() => []);
  box.hidden = !open.length || onChat();  // the Chat shows them in the conversation
  box.innerHTML = open.length ? `<h3>${t("Questions for you")}</h3>` + open.map((q) => `
    <div class="question" data-q="${esc(q.id)}">
      <div class="mut">${esc(q.id)} · ${esc(q.agent_name)}${q.spec ? " · " + esc(q.spec) : ""}</div>
      <div class="q-text">${esc(q.text)}</div>
      <div class="q-answer"><textarea rows="2" placeholder="${t("Your answer")}"></textarea><button class="btn pri">${t("Answer")}</button></div>
      <div class="st err"></div>
    </div>`).join("") : "";
  box.querySelectorAll(".question").forEach((el) => {
    el.querySelector("button").onclick = async () => {
      const text = el.querySelector("textarea").value.trim();
      if (!text) return;
      try { await api("/questions/" + encodeURIComponent(el.dataset.q) + "/answer", { method: "POST", body: { text } }); }
      catch (e) { el.querySelector(".err").textContent = e.message; return; }
      drawQuestions();
    };
  });
}

// ---------- routing and events ----------
const onChat = () => ["", "home"].includes(location.hash.split("/")[1] || "");

async function route() {
  const [, name = "home", arg, sub] = location.hash.split("/");
  drawQuestions();
  state.onEvent = null;
  document.querySelectorAll("nav a").forEach((a) => a.classList.toggle("on", a.dataset.r === name));
  try { await (screens[name] || screens.home)(arg, sub); }
  catch (e) { app.innerHTML = `<div class="empty">${t("Error: {message}", { message: esc(e.message) })}</div>`; }
}

const notificationsOn = () => localStorage.getItem("df-notifications") === "1" && "Notification" in window && Notification.permission === "granted";

const EVENT_KINDS = [
  "factory", "agent", "task", "spec", "checks", "checks_started", "checks_aborted", "review", "approval", "budget",
  "stuck", "knowledge", "notification", "turn", "commit", "qa", "handoff", "trace", "question", "code_review",
  "chat", "assistant",
];
let redraw = null;
function live() {
  const source = new EventSource("/api/events");
  const handle = (kind) => source.addEventListener(kind, async (ev) => {
    const d = JSON.parse(ev.data);
    if (kind === "notification" && notificationsOn()) new Notification(d.title, { body: d.text, tag: d.event });
    if (kind === "question") drawQuestions();
    if (kind === "trace") {
      const text = d.event === "tool" ? "→ " + (d.data?.name || "") : d.event === "error" ? t("error: {error}", { error: d.data?.stderr || "" }) : (d.data?.text || "").slice(0, 160);
      state.feed.push({ at: d.at, agent: d.agent, text });
    }
    if (kind === "factory" && state.factory && "paused" in d) {
      // the header button applies to every screen, even those that handle their own events
      Object.assign(state.factory, { paused: d.paused, reason: d.reason });
      drawStatus();
    }
    if (kind === "agent" && d.agent && d.status) {
      // the header counts who is working on every screen
      const a = state.agents.find((x) => x.uuid === d.agent);
      if (a) { a.state = { ...(a.state || {}), status: d.status }; drawStatus(); }
    }
    if (state.onEvent) { state.onEvent(kind, d); return; }
    if (["agent", "spec", "task", "factory"].includes(kind)) {
      clearTimeout(redraw);
      redraw = setTimeout(async () => { await reload(); route(); }, 400);
    }
  });
  EVENT_KINDS.forEach(handle);
}

// ---------- header: status chip, "+ New" menu and language ----------
function drawStatus() {
  const f = state.factory;
  if (!f) return;
  const working = state.agents.filter((a) => a.active !== false && (a.state || {}).status === "working").length;
  const label = f.paused ? t("Paused") : working ? t("Running · {count} working", { count: working }) : t("Running");
  const cost = `US$ ${Number(f.total_cost_usd || 0).toFixed(2)}${f.budget_usd ? " / " + Number(f.budget_usd).toFixed(0) : ""}`;
  const icon = f.paused ? '<path d="M7 4l12 8-12 8z"/>' : '<path d="M9 5v14"/><path d="M15 5v14"/>';
  const button = $("#bt-pause");
  button.classList.toggle("paused", !!f.paused);
  button.title = f.paused ? t("Resume the factory") + (f.reason ? ` (${f.reason})` : "") : t("Pause the factory");
  button.innerHTML = `<span class="hd-dot" aria-hidden="true"></span><span>${esc(label)}</span><span class="hd-cost">${esc(cost)}</span>
    <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#9a9ea6" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${icon}</svg>`;
}
function dropdown(button, menu) {
  const close = () => { menu.hidden = true; button.setAttribute("aria-expanded", "false"); };
  button.onclick = (ev) => {
    ev.stopPropagation();
    const opening = menu.hidden;
    document.querySelectorAll(".hd-menu").forEach((m) => { m.hidden = true; });
    menu.hidden = !opening;
    button.setAttribute("aria-expanded", String(opening));
    if (opening) menu.querySelector("button")?.focus();
  };
  menu.addEventListener("click", close);
  menu.addEventListener("keydown", (ev) => { if (ev.key === "Escape") { close(); button.focus(); } });
  document.addEventListener("click", (ev) => { if (!menu.hidden && !menu.contains(ev.target)) close(); });
}
$("#bt-request").onclick = openRequest;
$("#bt-hire").onclick = () => editMember();
dropdown($("#bt-new"), $("#bt-new").nextElementSibling);
const LANGUAGE_NAMES = { en: "English", "pt-BR": "Português (Brasil)" };
async function setupLanguage() {
  await loadLanguage();
  $("#bt-language-code").textContent = (lang.split("-")[0] || "en").toUpperCase();
  const menu = $("#language-menu");
  menu.innerHTML = languages.map((code) => `<button role="menuitemradio" aria-checked="${code === lang}" data-language="${esc(code)}">
    <span></span><span>${esc(LANGUAGE_NAMES[code] || code)}</span><span class="hd-check">${code === lang ? "✓" : ""}</span></button>`).join("");
  menu.querySelectorAll("[data-language]").forEach((el) => el.onclick = () => { if (el.dataset.language !== lang) chooseLanguage(el.dataset.language); });
  dropdown($("#bt-language"), menu);
}
await setupLanguage();
$("#bt-pause").onclick = async () => { await api(state.factory.paused ? "/resume" : "/pause", { method: "POST" }); await reload(); route(); };
window.addEventListener("hashchange", route);
await reload();
await route();
live();
