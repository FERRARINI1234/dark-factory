// Report tab: what the factory delivered in the period — numbers, PRs per week, where spec time goes and the
// table of delivered specs (each one opens its history). Every text that comes from the API goes through esc().
import { t, lang } from "./i18n.js";

const periods = () => [["7d", t("7 days")], ["30d", t("30 days")], ["90d", t("90 days")], ["", t("All")]];
const sel = { since: "30d" };
let request = 0;

const usd = (v) => "US$ " + Number(v || 0).toFixed(2);
// a bare "2026-12-21" is read as UTC midnight (the previous day west of UTC): without a zone, use local time
const local = (iso) => new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
const locale = () => (lang === "en" ? "en-US" : lang);
const day = (iso) => local(iso).toLocaleDateString(locale(), { day: "2-digit", month: "2-digit" });
const fullDate = (iso) => new Date(iso).toLocaleDateString(locale());

function duration(s) {
  if (s == null) return "—";
  const min = Math.round(s / 60);
  const h = Math.floor(min / 60);
  if (h >= 24) return `${Math.floor(h / 24)} d ${h % 24} h`;
  return h ? `${h} h ${String(min % 60).padStart(2, "0")}` : `${min} min`;
}

// the server names the period in English ("last 7 days"): show it in the panel's language
function periodLabel(label) {
  let m;
  if (label === "last day") return t("last day");
  if (label === "last hour") return t("last hour");
  if (label === "last minute") return t("last minute");
  if ((m = /^last (\d+) (days|hours|minutes)$/.exec(label))) {
    if (m[2] === "days") return t("last {n} days", { n: m[1] });
    return m[2] === "hours" ? t("last {n} hours", { n: m[1] }) : t("last {n} minutes", { n: m[1] });
  }
  return label;
}

function range(p) {
  const until = fullDate(p.until);
  if (!p.since) return t("all, until {until}", { until });
  const dates = t("{since} to {until}", { since: fullDate(p.since), until });
  return p.label ? `${periodLabel(p.label)} · ${dates}` : dates;
}

// "▲ 2 vs. previous": the difference to the previous period of the same length, with no judgment of good or bad
function change(current, before, format) {
  if (current == null || before == null) return "";
  const diff = current - before;
  const text = Math.abs(diff) < 1e-9 ? t("= same as previous") : t("{arrow} {diff} vs. previous", { arrow: diff > 0 ? "▲" : "▼", diff: format(Math.abs(diff)) });
  return `<em class="r-var" title="${t("previous period: {value}", { value: format(before) })}">${text}</em>`;
}

function numbersHTML(n, a) {
  const r = n.first_review;
  const pct = (f) => (f == null ? null : Math.round(f * 100));
  const count = (v) => String(v);
  const cards = [
    [t("Specs delivered"), n.delivered, t("merged in the period · {n} opened", { n: n.opened }), a && change(n.delivered, a.delivered, count)],
    [t("PRs opened"), n.prs.opened, t("{n} still open", { n: n.prs.still_open }), a && change(n.prs.opened, a.prs.opened, count)],
    [t("PRs merged"), n.prs.merged, t("{n} closed without merge", { n: n.prs.closed }), a && change(n.prs.merged, a.prs.merged, count)],
    [t("Approved on 1st review"), r.fraction == null ? "—" : `${pct(r.fraction)}%`, r.reviewed ? t("{approved} of {reviewed}", { approved: r.approved, reviewed: r.reviewed }) : t("no review in the period"),
      a && change(pct(r.fraction), pct(a.first_review.fraction), (v) => t("{v} pp", { v }))],
    [t("Request → merge"), duration(n.median_s), t("median"), a && change(n.median_s, a.median_s, duration)],
    [t("Cost"), usd(n.cost_usd), n.cost_per_spec_usd == null ? t("of the delivered specs") : t("{cost} per spec", { cost: usd(n.cost_per_spec_usd) }), a && change(n.cost_usd, a.cost_usd, usd)],
  ];
  return `<div class="h-numbers r-numbers">${cards.map(([label, v, note, diff]) => `<div><small>${label}</small><b>${v}</b><span>${note}</span>${diff || ""}</div>`).join("")}</div>`;
}

function scale(max) {
  // a "round" top for the axis, split into 4
  const step = Math.max(1, Math.ceil(max / 4));
  return step * 4;
}

function weeksHTML(weeks) {
  if (!weeks.length) return `<div class="empty">${t("No PRs in the period.")}</div>`;
  const top = scale(Math.max(1, ...weeks.flatMap((w) => [w.opened, w.merged])));
  const skip = Math.ceil(weeks.length / 13); // at most ~13 labels on the axis
  const bar = (v, cls, text) => `<i class="r-b ${cls}" style="height:${(v / top) * 100}%" title="${text}" aria-label="${text}" role="img"></i>`;
  const columns = weeks.map((w, i) => `<div class="r-col">
      <div class="r-pair">${bar(w.opened, "a", t("Week of {day}: {n} PR(s) opened", { day: day(w.start), n: w.opened }))}${bar(w.merged, "m", t("Week of {day}: {n} PR(s) merged", { day: day(w.start), n: w.merged }))}</div>
      <span>${i % skip === 0 ? day(w.start) : ""}</span></div>`).join("");
  const axis = [top, (top * 3) / 4, top / 2, top / 4, 0].map((v) => `<span>${v}</span>`).join("");
  return `<div class="r-chart"><div class="r-axis">${axis}</div><div class="r-area">${columns}</div></div>`;
}

// the server names the stages in English
const stageName = (name) => ({
  "Tasks in progress": t("Tasks in progress"), "Sync and PR": t("Sync and PR"), QA: t("QA"),
  "PR review": t("PR review"), "Awaiting the owner": t("Awaiting the owner"),
})[name] || name;

function stagesHTML(stages, esc) {
  if (!stages.length) return `<div class="empty">${t("Shows up once a spec is delivered in the period.")}</div>`;
  return stages.map((e) => `<div class="r-stage"><div><span>${esc(stageName(e.name))}</span><b>${duration(e.average_s)}</b></div>
    <div class="r-track" role="img" aria-label="${esc(t("{stage}: {pct}% of the time", { stage: stageName(e.name), pct: Math.round(e.fraction * 100) }))}"><i style="width:${Math.max(e.fraction * 100, e.average_s ? 1 : 0)}%"></i></div></div>`).join("");
}

function specsHTML(specs, esc) {
  if (!specs.length) return `<div class="empty">${t("No spec delivered in the period. Specs count here by merge date.")}</div>`;
  const pr = (s) => {
    const label = s.pr.number ? `#${esc(s.pr.number)}` : "PR";
    return s.pr.url && /^https?:/.test(s.pr.url) ? `<a href="${esc(s.pr.url)}" target="_blank" rel="noopener">${label}</a>` : (s.pr.number ? label : "—");
  };
  const rows = specs.map((s) => `<tr>
      <td><a href="#/specs/${encodeURIComponent(s.id)}/history"><code>${esc(s.id)}</code></a> ${esc(s.title)}<small>${esc(fullDate(s.delivered_at))}</small></td>
      <td class="n">${esc(s.tasks)}</td><td class="n">${esc(s.commits)}</td><td class="n">${esc(s.returns)}</td><td class="n">${esc(s.reviews)}</td>
      <td class="n">${duration(s.duration_s)}</td><td class="n">${usd(s.cost_usd)}</td><td>${pr(s)}</td></tr>`).join("");
  return `<div class="r-scroll"><table class="tab r-tab"><thead><tr><th>${t("Spec")}</th><th class="n">${t("Tasks")}</th><th class="n">${t("Commits")}</th>
    <th class="n">${t("Returns")}</th><th class="n">${t("PR reviews")}</th><th class="n">${t("Request → merge")}</th><th class="n">${t("Cost")}</th><th>PR</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

// Downloads the export only on a good response; an error (422, 500) shows on screen instead of becoming the file
async function exportFile(url, name, esc) {
  const notice = document.querySelector("#r-error");
  notice.hidden = true;
  try {
    const r = await fetch(url);
    if (!r.ok) {
      const body = await r.json().catch(() => ({}));
      throw new Error(body.detail || `HTTP ${r.status}`);
    }
    const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(await r.blob()), download: name });
    link.click();
    URL.revokeObjectURL(link.href);
  } catch (e) {
    notice.innerHTML = t("Could not export: {error}", { error: esc(String(e.message || e)) });
    notice.hidden = false;
  }
}

export async function reportScreen({ app, api, esc }) {
  const n = ++request;
  // the browser's time zone: weeks and dates without a time in the viewer's zone, not the server's
  const params = new URLSearchParams({ tz: Intl.DateTimeFormat().resolvedOptions().timeZone || "" });
  if (sel.since) params.set("since", sel.since);
  const query = "?" + params.toString();
  const d = await api("/report" + query);
  if (n !== request || !location.hash.startsWith("#/report")) return;
  const buttons = periods().map(([v, r]) => `<button class="btn ${v === sel.since ? "pri" : ""}" data-p="${v}" aria-pressed="${v === sel.since}">${r}</button>`).join("");
  app.innerHTML = `<div class="r-top"><div><h1>${t("Delivery report")}</h1><div class="mut">${esc(range(d.period))}</div></div>
      <span class="sp"></span><div class="r-periods" role="group" aria-label="${t("Period")}">${buttons}</div>
      <button class="btn" data-export="csv">${t("Export CSV")}</button>
      <button class="btn" data-export="md">${t("Export Markdown")}</button></div>
    <div class="h-notice" id="r-error" role="alert" hidden></div>
    ${d.ignored.length ? `<div class="h-notice">${t("Left out of the report because of unreadable data: {items}. See the serve log.", { items: esc(d.ignored.join(", ")) })}</div>` : ""}
    ${numbersHTML(d.numbers, d.previous && d.previous.numbers)}
    <div class="r-side">
      <section class="card h-sec r-weeks"><h2>${t("Pull requests per week")}${d.weeks_omitted ? ` <small class="mut">${t("last {n} weeks", { n: d.weeks.length })}</small>` : ""}</h2>
        <div class="r-legend"><span><i class="r-b a"></i>${t("opened")}</span><span><i class="r-b m"></i>${t("merged")}</span></div>
        ${weeksHTML(d.weeks)}</section>
      <section class="card h-sec r-time"><h2>${t("Where spec time goes")}</h2>
        <div class="mut r-sub">${t("average per delivered spec, from request to merge")}</div>${stagesHTML(d.stages, esc)}</section>
    </div>
    <section class="card h-sec"><h2>${t("Specs delivered in the period")} <small class="mut">${t("click a spec to open its history")}</small></h2>
      ${specsHTML(d.specs, esc)}</section>`;
  app.querySelectorAll("[data-export]").forEach((b) => (b.onclick = () => {
    const ext = b.dataset.export;
    exportFile(`/api/report.${ext}${query}`, `report.${ext}`, esc);
  }));
  app.querySelectorAll("[data-p]").forEach((b) => (b.onclick = () => {
    sel.since = b.dataset.p;
    reportScreen({ app, api, esc }).catch((e) => console.error("report:", e));
  }));
}
