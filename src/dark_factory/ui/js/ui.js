// Pieces shared by the screens: page frame that fills the window, avatars, file picker, modal and the banner of
// what exists on this machine but is not in the factory yet.
import { t } from "./i18n.js";

export const SUB_ICON = '<svg class="ic-sub" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M9 13h6"/><path d="M9 17h4"/></svg>';
export const COLORS = ["#d97757", "#5ec3f2", "#a78bfa", "#3ecf8e", "#f5a524", "#f472b6", "#60a5fa", "#fb923c", "#2dd4bf"];
export const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function initials(name) {
  const words = (name || "?").trim().split(/\s+/);
  return (words.length > 1 ? words[0][0] + words[1][0] : words[0].slice(0, 2)).toUpperCase();
}
export function colorOf(agents, uuid) {
  const i = agents.findIndex((a) => a.uuid === uuid);
  return COLORS[(i < 0 ? 0 : i) % COLORS.length];
}
export const avatar = (name, color, size = 34) =>
  `<span class="av" style="background:${color};width:${size}px;height:${size}px;font-size:${Math.round(size * 0.37)}px" aria-hidden="true">${esc(initials(name))}</span>`;
export const stack = (agents, names) => names.map((n) => {
  const a = agents.find((x) => x.name === n);
  return `<span title="${esc(n)}">${avatar(n, a ? colorOf(agents, a.uuid) : "#6b7079", 22)}</span>`;
}).join("");

// A page that fills the window under the header: only its inner parts scroll.
export function fill(root) {
  const fit = () => { if (root.isConnected) root.style.height = Math.max(360, innerHeight - root.getBoundingClientRect().top) + "px"; else removeEventListener("resize", fit); };
  fit();
  addEventListener("resize", fit);
}

export function pickFiles(accept, multiple = false) {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = accept;
    input.multiple = multiple;
    input.onchange = async () => resolve(await Promise.all([...input.files].map(async (f) => ({ filename: f.name, text: await f.text() }))));
    input.click();
  });
}

export function modal(html, width = 680) {
  const m = document.querySelector("#modal");
  m.innerHTML = `<div class="form dlg" style="width:${width}px">${html}<div class="st err" id="dlg-error"></div></div>`;
  m.classList.add("open");
  const close = () => { m.classList.remove("open"); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape") close(); };
  document.addEventListener("keydown", onKey);
  m.onclick = (e) => { if (e.target === m) close(); };
  return { el: m, close, error: (msg) => (m.querySelector("#dlg-error").textContent = msg) };
}

const CLI = { claude: "Claude Code", cursor: "Cursor", opencode: "OpenCode", antigravity: "Antigravity" };
const KIND = { roles: "role", skills: "skill", mcps: "mcp" };

// "3 subagents from your Claude Code are not in the factory yet" — shown only when there is something to import.
export async function foundBanner(ctx, group, holder, onImported) {
  const key = "df-dismissed-" + group;
  const dismissed = new Set(JSON.parse(localStorage.getItem(key) || "[]"));
  const all = ((await ctx.api("/ecosystem").catch(() => ({})))[group] || []).filter((f) => !f.in_factory);
  const found = all.filter((f) => !dismissed.has(f.source));
  if (!found.length) { holder.innerHTML = ""; return; }
  const clis = [...new Set(found.map((f) => CLI[f.provider] || f.provider))].join(", ");
  const names = found.slice(0, 3).map((f) => f.name).join(", ") + (found.length > 3 ? "…" : "");
  const what = { roles: t("{n} subagents", { n: found.length }), skills: t("{n} skills", { n: found.length }), mcps: t("{n} MCPs", { n: found.length }) }[group];
  holder.innerHTML = `<div class="found"><span class="found-ic" aria-hidden="true">✦</span>
    <span><b>${esc(what)}</b> ${esc(t("from your {clis} are not in the factory yet: {names}", { clis, names }))}</span>
    <span style="flex:1"></span><button class="btn" data-review>${t("Review and import")}</button><button class="btn ghost" data-dismiss>${t("Dismiss")}</button></div>
    <div class="found-list card" hidden>${found.map((f, i) => `<div class="found-row"><div style="flex:1;min-width:0"><b>${esc(f.name)}</b>
      <span class="pill">${esc(CLI[f.provider] || f.provider)}</span><div class="mut small ellipsis">${esc(f.description || f.source)}</div></div>
      <button class="btn" data-import="${i}">${t("Import")}</button></div>`).join("")}</div>`;
  const list = holder.querySelector(".found-list");
  holder.querySelector("[data-review]").onclick = () => (list.hidden = !list.hidden);
  holder.querySelector("[data-dismiss]").onclick = () => {
    localStorage.setItem(key, JSON.stringify([...dismissed, ...found.map((f) => f.source)]));
    holder.innerHTML = "";
  };
  holder.querySelectorAll("[data-import]").forEach((b) => (b.onclick = async () => {
    const f = found[Number(b.dataset.import)];
    try {
      const done = await ctx.api("/ecosystem/import", { method: "POST", body: { kind: KIND[group], name: f.name, source: f.source } });
      if (done.variables.length) alert(t("{name} imported. Its secrets were not copied: define {variables} where dark-factory serve runs.", { name: f.name, variables: done.variables.join(", ") }));
    } catch (e) { alert(e.message); return; }
    onImported();
  }));
}

// Small Markdown for previews: headings, lists, bold, inline code and front matter as a muted block.
export function markdown(text) {
  let src = String(text || "");
  let front = "";
  if (src.startsWith("---")) {
    const end = src.indexOf("\n---", 3);
    if (end > 0) { front = src.slice(3, end).trim(); src = src.slice(end + 4); }
  }
  const inline = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  const out = [];
  let list = null;
  for (const line of src.split("\n")) {
    const item = line.match(/^\s*(?:[-*]|\d+\.)\s+(.*)$/);
    if (item) { if (!list) { list = []; } list.push(`<li>${inline(item[1])}</li>`); continue; }
    if (list) { out.push(`<ul>${list.join("")}</ul>`); list = null; }
    const h = line.match(/^(#{1,4})\s+(.*)$/);
    if (h) out.push(`<h${h[1].length + 1}>${inline(h[2])}</h${h[1].length + 1}>`);
    else if (line.trim()) out.push(`<p>${inline(line)}</p>`);
  }
  if (list) out.push(`<ul>${list.join("")}</ul>`);
  return (front ? `<pre class="front">${esc(front)}</pre>` : "") + out.join("");
}
