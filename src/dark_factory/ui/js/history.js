// A spec's history (#/specs/SPEC-012/history): trace, numbers, the spec's path, tasks over time and commits.
// Every text that comes from the API (titles and LLM messages) goes through esc().
import { t, lang } from "./i18n.js";

const LIVE = ["commit", "task", "checks", "checks_aborted", "spec", "review", "qa", "approval"];
const marker = (kind) => ({
  created: t("created"), started: t("started"), attempt: t("attempt"), commit: t("commit"), checks_ok: t("checks ok"),
  checks_failed: t("checks failed"), checks_aborted: t("checks aborted"), returned: t("returned"), blocked: t("blocked"), stuck: t("stuck"),
})[kind] || kind;
const LEGEND = ["created", "attempt", "commit", "checks_ok", "checks_failed", "returned"];
// commit situation as the API reports it
const CURRENT = "current";
const PENDING = "pending";
const REPLACED = "replaced";

let request = 0;
let pending = null;

const locale = () => (lang === "en" ? "en-US" : lang);
const date = (iso) => new Date(iso).toLocaleString(locale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
const time = (iso) => new Date(iso).toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" });
const usd = (v) => "US$ " + Number(v || 0).toFixed(2);

function duration(s) {
  const min = Math.round(s / 60);
  const h = Math.floor(min / 60);
  if (h >= 24) return `${Math.floor(h / 24)} d ${h % 24} h`;
  return h ? `${h} h ${String(min % 60).padStart(2, "0")}` : `${min} min`;
}

// Names and notes of the spec path are written by the server in English: show them in the panel's language.
const STAGE = () => ({
  Request: t("Request"), Tasks: t("Tasks"), Sync: t("Sync"), QA: t("QA"), Review: t("PR review"), Owner: t("Owner"), Merge: t("Merge"),
});
const stageName = (name) => STAGE()[name] || name;
function fromServer(note) {
  const fixed = {
    open: t("open"), approved: t("approved"), rejected: t("rejected"),
    "conflict resolved": t("conflict resolved"), "automatic rebase": t("automatic rebase"),
  };
  if (note in fixed) return fixed[note];
  let m;
  if ((m = /^(\d+) task\(s\), (\d+) agent\(s\)$/.exec(note))) return t("{tasks} task(s), {agents} agent(s)", { tasks: m[1], agents: m[2] });
  if ((m = /^rejected (\d+)x, then (approved|rejected)$/.exec(note)))
    return m[2] === "approved" ? t("rejected {n}x, then approved", { n: m[1] }) : t("rejected {n}x, then rejected", { n: m[1] });
  if ((m = /^(\d+) change request\(s\)$/.exec(note))) return t("{n} change request(s)", { n: m[1] });
  if ((m = /^(\d+) commit\(s\)$/.exec(note))) return t("{n} commit(s)", { n: m[1] });
  if ((m = /^(\d+) commit\(s\) · returned (\d+)x$/.exec(note))) return t("{n} commit(s) · returned {r}x", { n: m[1], r: m[2] });
  return note;
}

function numbersHTML(d, esc) {
  const n = d.numbers;
  const largest = n.cost.largest ? t("{pct}% on {task}", { pct: Math.round(n.cost.largest.fraction * 100), task: esc(n.cost.largest.task) }) : "";
  const lines = { added: n.commits.added, removed: n.commits.removed, replaced: n.commits.replaced };
  const checks = { ok: n.checks.ok, failed: n.checks.failed, aborted: n.checks.aborted };
  const cards = [
    [t("Tasks"), n.tasks.work + n.tasks.system, t("{work} work · {system} system", { work: n.tasks.work, system: n.tasks.system })],
    [t("Commits"), n.commits.current, lines.replaced ? t("+{added} −{removed} lines · {replaced} replaced", lines) : t("+{added} −{removed} lines", lines)],
    [t("Returns"), n.returns.total, esc(n.returns.tasks.join(` ${t("and")} `))],
    [t("Checks"), n.checks.ok + n.checks.failed, checks.aborted ? t("{ok} ok · {failed} failed · {aborted} aborted", checks) : t("{ok} ok · {failed} failed", checks)],
    [t("PR reviews"), n.reviews.total, n.reviews.changes_requested ? t("{n} change request(s)", { n: n.reviews.changes_requested }) : ""],
    [t("Duration"), duration(n.duration_s), d.closed ? t("request → merge") : t("so far")],
    [t("Cost"), usd(n.cost.total_usd), largest],
  ];
  return `<div class="h-numbers">${cards.map(([r, v, note]) => `<div><small>${r}</small><b>${esc(v)}</b><span>${note}</span></div>`).join("")}</div>`;
}

function stagesHTML(d, esc) {
  const when = (st) => (st.end ? `${time(st.start)} – ${time(st.end)}` : date(st.start));
  return `<div class="h-path">${d.stages.map((st) => `<div class="h-stage${st.alert ? " alert" : ""}">
    <b>${esc(stageName(st.name))}</b><small>${esc(when(st))}</small><span>${esc(fromServer(st.note))}</span></div>`).join('<i aria-hidden="true">→</i>')}</div>`;
}

function tasksHTML(d, esc) {
  const start = new Date(d.start).getTime();
  const total = Math.max(new Date(d.end).getTime() - start, 1);
  const x = (iso) => Math.min(100, Math.max(0, ((new Date(iso).getTime() - start) / total) * 100));
  const lanes = d.tasks.map((task, i) => {
    const bar = task.start ? `<div class="h-bar" style="left:${x(task.start)}%;width:${Math.max(x(task.end) - x(task.start), 0.5)}%"></div>` : "";
    const markers = task.markers.map((m, j) => `<button class="h-marker m-${esc(m.kind)}" style="left:${x(m.at)}%" data-marker="${i}:${j}"
      title="${esc(`${marker(m.kind)} · ${time(m.at)} · ${m.text}`)}" aria-label="${esc(t("{task} {marker} at {time}", { task: task.id, marker: marker(m.kind), time: time(m.at) }))}"></button>`).join("");
    return `<div class="h-lane"><div class="h-label"><b>${esc(task.id)}</b> ${esc(task.title)}
      <small>${esc(task.assignee || t("unassigned"))} · ${esc(fromServer(task.summary))}${task.cost_usd ? ` · ${usd(task.cost_usd)}` : ""}</small></div>
      <div class="h-track">${bar}${markers}</div></div>`;
  }).join("");
  return `<div class="h-legend">${LEGEND.map((m) => `<span><i class="h-marker m-${m}"></i>${marker(m)}</span>`).join("")}</div>
    ${lanes || `<div class="empty">${t("No tasks yet.")}</div>`}`;
}

const situationTag = (c, where, esc) => (c.situation === CURRENT ? `<span class="tag ok">${where}</span>`
  : c.situation === PENDING ? `<span class="tag">${t("in review")}</span>`
  : `<span class="tag sub">${t("replaced · {reason}", { reason: esc(c.reason || "") })}</span>`);

function commitsHTML(d, esc) {
  if (!d.commits.length) return `<div class="empty">${d.notice ? esc(d.notice) : t("No commits yet.")}</div>`;
  const where = d.spec.status === "merged" || d.spec.status === "archived" ? t("on main") : t("on integration");
  return d.commits.map((c, i) => {
    const sha = c.url ? `<a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer"><code>${esc(c.short)}</code></a>` : `<code>${esc(c.short)}</code>`;
    return `<div class="h-commit${c.situation === REPLACED ? " sub" : ""}">${sha}
      <button class="h-msg" data-commit="${i}">${esc(c.message)}</button>${situationTag(c, where, esc)}
      <small>${esc(c.author)} · ${esc(time(c.at))} · +${esc(c.added)} −${esc(c.removed)}${c.task ? ` · ${esc(c.task)}` : ""}</small></div>`;
  }).join("");
}

// The big picture: the spec became these tasks, each implemented in this commit, inside this PR.
function traceHTML(d, esc) {
  const r = d.trace;
  const pr = r.pr;
  const index = new Map(d.commits.map((c, i) => [c.sha, i]));
  const PR_STATUS = { open: t("open"), merged: t("merged"), closed: t("closed without merge") };
  const name = pr.number ? `PR #${esc(pr.number)}` : "PR";
  const prHTML = !pr.url ? `<span class="mut">${t("PR not opened yet")}</span>`
    : (/^https?:/.test(pr.url) ? `<a href="${esc(pr.url)}" target="_blank" rel="noopener noreferrer">${name}</a>` : `<b>${name}</b>`)
      + (pr.status ? ` <span class="tag${pr.status === "merged" ? " ok" : ""}">${esc(PR_STATUS[pr.status] || pr.status)}</span>` : "")
      + (r.merge_sha ? ` <span class="mut">${t("merge")} <code>${esc(r.merge_sha.slice(0, 7))}</code></span>` : "")
      + (r.squashed ? ` <span class="tag" title="${t("The host squashed the PR on merge: the task commits below are kept in the PR, not in the base branch")}">${t("squashed")}</span>` : "");
  const tasks = r.tasks.map((task) => {
    const shas = task.commits.map((c) => `<button class="h-sha" data-commit="${index.get(c.sha)}" title="${t("Commit details")}"><code>${esc(c.short)}</code></button>`
      + (c.url ? ` <a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer" aria-label="${esc(t("Open {sha} on the host", { sha: c.short }))}">↗</a>` : "")
      + (c.situation === PENDING ? ` <span class="tag">${t("in review")}</span>` : "")).join(" ");
    return `<li><span class="h-tid">${esc(task.id)}</span> <span class="h-ttitle">${esc(task.title)}</span>
      <span class="h-dots" aria-hidden="true"></span><span class="h-shas">${shas || `<span class="mut">${task.status === "done" ? t("no commit recorded") : t("no commit yet")}</span>`}</span>
      ${task.returns ? `<small class="mut">${t("{n} return(s)", { n: esc(task.returns) })}</small>` : ""}</li>`;
  }).join("");
  return `<div class="h-trace"><div><b>${esc(d.spec.id)}</b> · ${esc(d.spec.title)}</div>
    <div class="h-pr">${prHTML}</div>
    <ul>${tasks || `<li class="mut">${t("No tasks yet.")}</li>`}</ul></div>`;
}

function openMarker(task, m, esc) {
  const d = document.querySelector("#drawer");
  d.innerHTML = `<button class="btn" style="float:right" id="close" aria-label="${t("Close")}">✕</button>
    <h2>${esc(task.id)} · ${esc(marker(m.kind))}</h2><div class="mut">${esc(task.title)}</div>
    <div class="kv"><span>${t("When")}</span><span>${esc(date(m.at))}</span><span>${t("What happened")}</span><span>${esc(m.text)}</span>
    ${m.sha ? `<span>${t("Commit")}</span><span><code>${esc(m.sha)}</code></span>` : ""}</div>`;
  d.classList.add("open");
  d.querySelector("#close").onclick = () => d.classList.remove("open");
  d.querySelector("#close").focus();
}

function openCommit(c, esc) {
  const d = document.querySelector("#drawer");
  const situation = c.situation === REPLACED ? t("replaced · {reason}", { reason: esc(c.reason || "") }) : c.situation === PENDING ? t("in review") : t("current");
  d.innerHTML = `<button class="btn" style="float:right" id="close" aria-label="${t("Close")}">✕</button>
    <h2><code>${esc(c.short)}</code> ${esc(c.message)}</h2>
    <div class="kv"><span>${t("SHA")}</span><span><code>${esc(c.sha)}</code></span><span>${t("Task")}</span><span>${esc(c.task || "—")}</span>
    <span>${t("Author")}</span><span>${esc(c.author)}</span><span>${t("When")}</span><span>${esc(date(c.at))}</span>
    <span>${t("Lines")}</span><span>+${esc(c.added)} −${esc(c.removed)}</span>
    <span>${t("Status")}</span><span>${situation}</span>
    ${c.url ? `<span>${t("On the host")}</span><span><a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">${t("open the commit")}</a></span>` : ""}</div>
    <h3>${t("Files ({n})", { n: c.files.length })}</h3><pre class="md">${esc(c.files.join("\n") || "—")}</pre>`;
  d.classList.add("open");
  d.querySelector("#close").onclick = () => d.classList.remove("open");
  d.querySelector("#close").focus();
}

export async function historyScreen(ctx) {
  const { app, api, esc, state, specId } = ctx;
  const n = ++request;
  const route = ctx.route || (ctx.route = location.hash); // this screen's route, saved the first time
  const d = await api(`/specs/${encodeURIComponent(specId)}/history`);
  if (n !== request || location.hash !== route) return;
  const s = d.spec;
  const merge = d.stages.find((st) => st.name === "Merge");
  const replaced = d.numbers.commits.replaced;
  app.innerHTML = `<div class="mut h-crumbs"><a href="#/specs">${t("Specs")}</a> › ${esc(s.id)} › ${t("History")}</div>
    <h1>${esc(s.id)} · ${esc(s.title)}</h1>
    <div class="mut">${esc(s.status.replaceAll("_", " "))} · ${t("requested {date}", { date: esc(date(d.start)) })}${merge ? ` · ${t("merged {date}", { date: esc(date(merge.start)) })}` : d.closed ? "" : ` · ${t("in progress")}`}
      ${s.pr && /^https?:/.test(s.pr) ? ` · <a href="${esc(s.pr)}" target="_blank" rel="noopener noreferrer">PR</a>` : ""}</div>
    ${d.notice ? `<div class="h-notice">${esc(d.notice)}</div>` : ""}
    <section class="card h-sec"><h2>${t("Trace")} <small class="mut">${t("spec → PR → tasks → each task's commit")}</small></h2>${traceHTML(d, esc)}</section>
    ${numbersHTML(d, esc)}
    <section class="card h-sec"><h2>${t("Spec path")}</h2>${stagesHTML(d, esc)}</section>
    <section class="card h-sec"><h2>${t("Tasks over time")} <small class="mut">${esc(time(d.start))} → ${esc(time(d.end))}</small></h2>${tasksHTML(d, esc)}</section>
    <details class="card h-sec h-all"><summary><h2>${t("All commits")} <small class="mut">${replaced ? t("{n} current, {r} replaced", { n: esc(d.numbers.commits.current), r: esc(replaced) }) : t("{n} current", { n: esc(d.numbers.commits.current) })}</small></h2></summary>
      ${commitsHTML(d, esc)}</details>`;
  app.querySelectorAll("[data-marker]").forEach((b) => (b.onclick = () => {
    const [i, j] = b.dataset.marker.split(":").map(Number);
    openMarker(d.tasks[i], d.tasks[i].markers[j], esc);
  }));
  app.querySelectorAll("[data-commit]").forEach((b) => (b.onclick = () => openCommit(d.commits[Number(b.dataset.commit)], esc)));
  clearTimeout(pending);
  if (d.closed) { state.onEvent = null; return; }
  state.onEvent = (kind, data) => {
    if (!LIVE.includes(kind) || String(data?.spec || "").toUpperCase() !== s.id) return;
    clearTimeout(pending);
    pending = setTimeout(() => {
      if (location.hash === route) historyScreen(ctx).catch((e) => console.error("history:", e));
    }, 300);
  };
}
