// Board tab: every task of the open specs and the items that are not spec tasks (cards and epics), by status, live.
// The flow moves spec tasks; the owner and the agents move the items.
import { t, lang } from "./i18n.js";

const sel = { spec: "", assignee: "", inProgressOnly: false, lanes: false, showDone: false };
const DONE_VISIBLE = 3;
const REFRESH_MS = 60000;
let clock = null;
let pending = null;
let request = 0; // only the response to the latest request draws the board

// a function, not a constant: the language is only known after the page loads
const STATUSES = ["todo", "doing", "blocked", "done"];
const statusLabel = (status) => ({ todo: t("To do"), doing: t("In progress"), blocked: t("Blocked"), done: t("Done") })[status];

function ago(since, now) {
  if (!since) return "—";
  const min = Math.max(0, Math.floor((now - new Date(since)) / 60000));
  if (min < 60) return t("{min} min ago", { min });
  const h = Math.floor(min / 60);
  if (h >= 24) return t("{d} d {h} h ago", { d: Math.floor(h / 24), h: h % 24 });
  return min % 60 ? t("{h} h {min} min ago", { h, min: min % 60 }) : t("{h} h ago", { h });
}

function filter(cards) {
  return cards.filter((c) => (!sel.spec || c.spec === sel.spec) && (!sel.assignee || c.assignee?.uuid === sel.assignee));
}

function cardHTML(c, specs, now, esc) {
  if (c.kind && c.kind !== "task") return itemHTML(c, esc);
  const who = c.assignee ? `${esc(c.assignee.name)} · ${esc(c.assignee.provider)}` : t("unassigned");
  const initial = c.assignee ? esc(c.assignee.name.slice(0, 1).toUpperCase()) : "?";
  const badges = [
    c.checks_running ? `<div class="b-badge live">${t("checks running · {n}", { n: esc(c.checks_running) })}</div>` : "",
    c.stuck_agent ? `<div class="b-badge err">${t("agent stuck")}</div>` : "",
    c.stop_reason && !c.stuck_agent ? `<div class="b-badge wait">${t("stopped: {reason}", { reason: esc(c.stop_reason) })}</div>` : "",
    c.blocker ? `<div class="b-badge err">${esc(c.blocker)}</div>` : "",
    c.awaiting_review ? `<div class="b-badge">${t("awaiting review")}</div>` : "",
  ].join("");
  return `<button class="b-card${c.stop ? " stopped" : ""}${c.status === "blocked" ? " blocked" : ""}" data-spec="${esc(c.spec)}" data-task="${esc(c.task)}"
      title="${esc(specs[c.spec] || "")}">
    <div class="b-top"><code>${esc(c.task)}</code><span class="tag b-spec">${esc(c.spec)}</span>${c.system ? `<span class="tag">${t("system")}</span>` : ""}</div>
    <div class="b-title">${esc(c.title)}</div>
    <div class="b-foot"><span class="b-avatar" aria-hidden="true">${initial}</span><span>${who}</span>
      <span class="b-time">${esc(c.status === "done" ? t("done {when}", { when: ago(c.since, now) }) : ago(c.since, now))}</span></div>
    ${badges}</button>`;
}

// a card or an epic that is not a spec task: its status is changed right here
function itemHTML(c, esc) {
  const who = c.assignee ? esc(c.assignee.name) : t("unassigned");
  const kind = c.kind === "epic" ? t("Epic") : t("Card");
  return `<div class="b-card b-item${c.status === "blocked" ? " blocked" : ""}">
    <div class="b-top"><code>${esc(c.task)}</code><span class="tag">${kind}</span>${c.epic ? `<span class="tag b-spec">${esc(c.epic)}</span>` : ""}</div>
    <div class="b-title">${esc(c.title)}</div>
    <div class="b-foot"><span>${who}</span>
      <select class="b-move" data-item="${esc(c.task)}" aria-label="${t("Status")}">${options(STATUSES.map((s) => [s, statusLabel(s)]), c.status, esc)}</select></div>
    ${c.blocker ? `<div class="b-badge err">${esc(c.blocker)}</div>` : ""}</div>`;
}

function columnHTML(col, specs, now, esc) {
  let cards = filter(col.cards);
  let collapsed = 0;
  if (col.status === "done") {
    cards = [...cards].sort((a, b) => String(b.since || "").localeCompare(String(a.since || "")));
    if (!sel.showDone && cards.length > DONE_VISIBLE) {
      collapsed = cards.length - DONE_VISIBLE;
      cards = cards.slice(0, DONE_VISIBLE);
    }
  }
  const faded = sel.inProgressOnly && col.status !== "doing";
  const label = statusLabel(col.status) || col.label;
  return `<section class="b-col b-${esc(col.status)}${faded ? " faded" : ""}" aria-label="${esc(label)}">
    <h2><i></i>${esc(label)}<span class="b-count">${cards.length + collapsed}</span></h2>
    ${cards.map((c) => cardHTML(c, specs, now, esc)).join("") || `<div class="b-none">${t("nothing here")}</div>`}
    ${collapsed ? `<button class="b-more" data-done="1">${t("+ {n} done · show", { n: collapsed })}</button>` : ""}
    ${col.status === "done" && sel.showDone && cards.length > DONE_VISIBLE ? `<button class="b-more" data-done="0">${t("collapse done")}</button>` : ""}
  </section>`;
}

function wipHTML(columns, esc) {
  const doing = filter(columns.find((c) => c.status === "doing")?.cards || []);
  const byAgent = new Map();
  doing.forEach((c) => c.assignee && byAgent.set(c.assignee.name, (byAgent.get(c.assignee.name) || 0) + 1));
  if (!byAgent.size) return "";
  return `<div class="b-wip"><span class="mut">${t("In progress by agent:")}</span>${[...byAgent].map(([n, k]) => `<span class="pill">${esc(n)} <b>${k}</b></span>`).join("")}</div>`;
}

function gridHTML(columns, specs, now, esc) {
  return `<div class="b-grid">${columns.map((col) => columnHTML(col, specs, now, esc)).join("")}</div>`;
}

function lanesHTML(b, specs, now, esc) {
  const ids = b.specs.map((s) => s.id).filter((id) => !sel.spec || id === sel.spec);
  return ids.map((id) => {
    const columns = b.columns.map((col) => ({ ...col, cards: col.cards.filter((c) => c.spec === id) }));
    return `<div class="b-lane"><h3>${esc(id)} · ${esc(specs[id])}</h3>${gridHTML(columns, specs, now, esc)}</div>`;
  }).join("");
}

async function openTask({ api, esc, openTimeline }, spec, task) {
  const info = await api(`/specs/${encodeURIComponent(spec)}/tasks/${encodeURIComponent(task)}`);
  const d = document.querySelector("#drawer");
  const r = info.assignee;
  d.innerHTML = `<button class="btn" style="float:right" id="close" aria-label="${t("Close")}">✕</button>
    <h2>${esc(info.spec)} / ${esc(info.task)}</h2><div class="b-title">${esc(info.title)}</div>
    <div class="toolbar">
      ${r ? `<button class="btn pri" id="b-chat">${t("Talk to {name}", { name: esc(r.name) })}</button>` : ""}
      <button class="btn" id="b-timeline">${t("Spec timeline")}</button>
      <a class="btn" href="#/specs/${encodeURIComponent(info.spec)}/history">${t("Spec history")}</a>
    </div>
    <div class="kv"><span>${t("Status")}</span><span>${esc(statusLabel(info.status) || info.status)}${info.since ? ` · ${esc(ago(info.since, new Date()))}` : ""}</span>
      <span>${t("Assignee")}</span><span>${r ? `${esc(r.name)} · ${esc(r.provider)} · ${esc(r.model)}` : "—"}</span>
      ${info.system ? `<span>${t("System")}</span><span>${esc(info.system)}</span>` : ""}
      ${info.depends_on.length ? `<span>${t("Depends on")}</span><span>${esc(info.depends_on.join(", "))}</span>` : ""}
      ${info.commit ? `<span>${t("Commit")}</span><span><code>${esc(info.commit.slice(0, 12))}</code></span>` : ""}
      ${info.checks_running ? `<span>${t("Checks")}</span><span class="st live">${t("running · {n}", { n: esc(info.checks_running) })}</span>` : ""}
      ${info.stop_reason ? `<span>${t("Stopped")}</span><span class="st wait">${esc(info.stop_reason)}</span>` : ""}
      ${info.blocker ? `<span>${t("Blocker")}</span><span class="st err">${esc(info.blocker)}</span>` : ""}</div>
    <h3>${t("History")}</h3>
    ${info.events.length ? `<ol class="timeline">${info.events.map((ev) => `<li><small>${esc(ev.at.slice(5, 16).replace("T", " "))}</small>
      <span class="tag">${esc(ev.kind)}</span> ${esc(ev.text)}</li>`).join("")}</ol>`
      : `<div class="empty">${t("No events recorded for this task.")}</div>`}
    <h3>${t("Description")}</h3><pre class="md">${esc(info.body || "—")}</pre>`;
  d.classList.add("open");
  d.querySelector("#close").onclick = () => d.classList.remove("open");
  d.querySelector("#b-timeline").onclick = () => openTimeline(info.spec);
  if (r) d.querySelector("#b-chat").onclick = () => window.open(location.pathname + "#/chat/" + r.uuid, "_blank");
  d.querySelector("#close").focus();
}

function options(list, current, esc) {
  return list.map(([v, r]) => `<option value="${esc(v)}"${v === current ? " selected" : ""}>${esc(r)}</option>`).join("");
}

export async function boardScreen(ctx) {
  const { app, api, esc, state } = ctx;
  const n = ++request;
  const b = await api("/board");
  if (n !== request || !location.hash.startsWith("#/board")) return;
  const now = new Date();
  const specs = Object.fromEntries(b.specs.map((s) => [s.id, s.title]));
  const total = b.columns.reduce((n, c) => n + c.cards.length, 0);
  const assignees = new Map();
  b.columns.forEach((col) => col.cards.forEach((c) => c.assignee && assignees.set(c.assignee.uuid, c.assignee.name)));
  if (sel.spec && !specs[sel.spec]) sel.spec = "";
  if (sel.assignee && !assignees.has(sel.assignee)) sel.assignee = "";
  const hours = (s) => (s == null ? t("off") : `${Math.round(s / 360) / 10} h`);
  const epics = b.columns.flatMap((col) => col.cards).filter((c) => c.kind === "epic");
  const people = (state.agents || []).filter((p) => p.active !== false);
  const hasItems = b.columns.some((col) => col.cards.some((c) => c.kind && c.kind !== "task"));
  const newForm = `<details class="b-new"><summary>${t("+ New item")}</summary>
    <form id="b-new-form" class="b-new-form">
      <label>${t("Kind")}<select name="kind">${options([["card", t("Card")], ["epic", t("Epic")]], "card", esc)}</select></label>
      <label>${t("Title")}<input name="title" required></label>
      <label>${t("Status")}<select name="status">${options(STATUSES.map((s) => [s, statusLabel(s)]), "todo", esc)}</select></label>
      <label>${t("Epic")}<select name="epic"><option value="">${t("— none")}</option>${options(epics.map((e) => [e.task, `${e.task} · ${e.title}`]), "", esc)}</select></label>
      <label>${t("Assignee")}<select name="assignee"><option value="">${t("unassigned")}</option>${options(people.map((p) => [p.uuid, p.name]), "", esc)}</select></label>
      <button class="btn pri" type="submit">${t("Save item")}</button>
      <div class="st err" id="b-new-error"></div>
    </form></details>`;
  const toggle = (key, label) => `<button class="btn${sel[key] ? " on" : ""}" data-toggle="${key}" aria-pressed="${sel[key]}">${label}</button>`;

  app.innerHTML = `<div class="b-head"><div><h1>${t("Board")}</h1>
      <div class="mut">${t("{specs} open specs · {tasks} tasks · updated {time}", { specs: b.specs.length, tasks: total, time: now.toLocaleTimeString(lang === "en" ? "en-US" : lang, { hour: "2-digit", minute: "2-digit" }) })}</div></div>
    <div class="sp"></div>
    <div class="b-filters">
      <label>${t("Spec")}<select id="b-spec">${options([["", t("All")], ...b.specs.map((s) => [s.id, `${s.id} · ${s.title}`])], sel.spec, esc)}</select></label>
      <label>${t("Assignee")}<select id="b-assignee">${options([["", t("All")], ...assignees], sel.assignee, esc)}</select></label>
      ${toggle("inProgressOnly", t("In progress only"))}${toggle("lanes", t("Lanes by spec"))}
    </div></div>
    ${newForm}
    ${b.specs.length || hasItems ? wipHTML(b.columns, esc) + (sel.lanes ? lanesHTML(b, specs, now, esc) : gridHTML(b.columns, specs, now, esc))
      : `<div class="empty">${t("No open specs. Send a request: the Supervisor turns it into a spec and tasks, and they show up here.")}</div>`}
    <p class="mut b-note">${t("Stopped: in progress with no activity (from the task or its assigned agent) for more than {elapsed}, blocked for more than {blocked}, or assignee stuck. The board does not move tasks: the flow changes their status. Click a card to see its history and talk to the assignee.", { elapsed: hours(b.limits.elapsed_s), blocked: hours(b.limits.blocked_s) })}</p>`;

  const redraw = () => boardScreen(ctx).catch((e) => console.error("board:", e));
  // no automatic redraw while a filter is open: replacing the HTML would close the list mid-choice
  const auto = () => { if (!document.activeElement?.closest(".b-filters")) redraw(); };
  app.querySelector("#b-spec").onchange = (e) => { sel.spec = e.target.value; redraw(); };
  app.querySelector("#b-assignee").onchange = (e) => { sel.assignee = e.target.value; redraw(); };
  app.querySelectorAll("[data-toggle]").forEach((btn) => (btn.onclick = () => { sel[btn.dataset.toggle] = !sel[btn.dataset.toggle]; redraw(); }));
  app.querySelectorAll("[data-done]").forEach((btn) => (btn.onclick = () => { sel.showDone = btn.dataset.done === "1"; redraw(); }));
  app.querySelectorAll(".b-card[data-spec]").forEach((btn) => (btn.onclick = () => openTask(ctx, btn.dataset.spec, btn.dataset.task).catch((e) => console.error("task:", e))));
  app.querySelectorAll(".b-move").forEach((sel) => (sel.onchange = () =>
    api(`/board/items/${encodeURIComponent(sel.dataset.item)}`, { method: "PUT", body: { status: sel.value } }).then(redraw).catch((e) => console.error("board item:", e))));
  app.querySelector("#b-new-form").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await api("/board/items", { method: "POST", body: Object.fromEntries(new FormData(e.target)) });
      redraw();
    } catch (err) {
      app.querySelector("#b-new-error").textContent = err.message;
    }
  };

  state.onEvent = (kind) => {
    if (!["task", "checks", "checks_started", "checks_aborted", "agent", "spec", "board"].includes(kind)) return;
    clearTimeout(pending);
    pending = setTimeout(auto, 300);
  };
  clearInterval(clock);
  clock = setInterval(() => {
    if (location.hash.startsWith("#/board")) auto();
    else clearInterval(clock);
  }, REFRESH_MS);
}
