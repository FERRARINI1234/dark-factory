// Subagents, Skills and MCPs tabs: what the factory owns, how to add more and, only when there is something, what
// already exists on this machine (Claude Code, Cursor, OpenCode, Antigravity) ready to import.
import { t } from "./i18n.js";
import { esc, fill, foundBanner, markdown, modal, pickFiles, stack, SUB_ICON } from "./ui.js";

async function upload(ctx, path, after) {
  const files = await pickFiles(".md,text/markdown", true);
  for (const file of files) {
    try { await ctx.api(path, { method: "POST", body: file }); }
    catch (e) { alert(`${file.filename}: ${e.message}`); }
  }
  if (files.length) after();
}

async function remove(ctx, path, what, users = []) {
  const names = users.join(", ");
  const question = !users.length ? t("Delete {what}?", { what })
    : users.length > 1 ? t("Delete {what}? {users} have it and will lose it.", { what, users: names })
    : t("Delete {what}? {users} has it and will lose it.", { what, users: names });
  if (!confirm(question)) return false;
  try { await ctx.api(path + (users.length ? "?detach=true" : ""), { method: "DELETE" }); }
  catch (e) { alert(e.message); return false; }
  return true;
}

// Ready-made items that ship with Dark Factory and that this factory does not have yet.
async function libraryBox(box, items, add, after) {
  const pending = items.filter((i) => !i.added);
  if (!pending.length) { box.innerHTML = ""; return; }
  box.innerHTML = `<div class="lib-head"><b>${t("Library")}</b><span class="mut small">${t("Ready-made, ships with Dark Factory. Adding one copies it into this factory.")}</span></div>
    ${pending.map((i) => `<div class="lib-row"><div class="tg-text"><b class="ellipsis">${esc(i.name)}</b><span class="mut small ellipsis">${esc(i.description || "")}</span></div>
      <button class="btn small-btn" data-add="${esc(i.name)}">${t("Add")}</button></div>`).join("")}`;
  box.querySelectorAll("[data-add]").forEach((b) => (b.onclick = async () => {
    try { await add(b.dataset.add); after(b.dataset.add); } catch (e) { alert(e.message); }
  }));
}

const usedBy = (ctx, names) => names.length
  ? `<span class="stack">${stack(ctx.state.agents, names)}</span><span class="ellipsis">${esc(t("used by {names}", { names: names.join(", ") }))}</span>`
  : `<span>${t("No member uses it yet")}</span>`;
const segment = (holder, options, current, pick) => {
  holder.innerHTML = options.map(([k, label]) => `<button class="${current === k ? "on" : ""}" data-f="${k}">${label}</button>`).join("");
  holder.querySelectorAll("button").forEach((b) => (b.onclick = () => pick(b.dataset.f)));
};

// ---------- Subagents ----------
export async function rolesScreen(ctx, selected = null) {
  const { app, api } = ctx;
  app.innerHTML = `<div class="page-fill">
    <div class="ph"><div><h2>${t("Subagents")}</h2><p>${t("The .md with the instructions for a job. One subagent can serve several members of the Team.")}</p></div>
      <div class="r"><button class="btn" id="r-template">${t("Agent template")}</button><button class="btn" id="r-browse">${t("Browse .md…")}</button><button class="btn pri" id="r-new">${t("+ New subagent")}</button></div></div>
    <div id="r-found"></div>
    <div class="split"><div class="card col"><div class="col-head"><input type="text" class="inp" id="r-q" placeholder="${t("Search subagent")}"></div><div class="scroll" id="r-list"></div><div id="r-lib" class="lib"></div></div>
      <div class="card col" id="r-detail"></div></div></div>`;
  fill(app.querySelector(".page-fill"));
  const reloadAll = () => rolesScreen(ctx, selected);
  foundBanner(ctx, "roles", app.querySelector("#r-found"), reloadAll);
  app.querySelector("#r-browse").onclick = () => upload(ctx, "/roles/upload", reloadAll);
  app.querySelector("#r-template").onclick = () => templateModal(ctx, reloadAll);
  app.querySelector("#r-new").onclick = () => newRole(ctx, (name) => rolesScreen(ctx, name));
  const list = await api("/roles");
  selected = list.some((r) => r.name === selected) ? selected : list[0]?.name || null;
  const have = new Set(list.map((r) => r.name));
  const ready = (await api("/roles/templates")).map((r) => ({ ...r, added: have.has(r.name) }));
  libraryBox(app.querySelector("#r-lib"), ready,
    (name) => api("/roles", { method: "POST", body: { name, template: name } }), (name) => rolesScreen(ctx, name));
  let query = "";
  const drawList = () => {
    const q = query.toLowerCase();
    app.querySelector("#r-list").innerHTML = list.filter((r) => !q || (r.name + " " + r.description).toLowerCase().includes(q)).map((r) =>
      `<button class="it ${r.name === selected ? "on" : ""}" data-r="${esc(r.name)}"><span class="it-ic">${SUB_ICON}</span><span class="tg-text"><b>${esc(r.name)}</b>
      <span class="mut small ellipsis">${esc(r.description || "")}</span></span><span class="stack">${r.used_by.length ? stack(ctx.state.agents, r.used_by) : `<span class="mut small">${t("unused")}</span>`}</span></button>`).join("")
      || `<div class="empty">${list.length ? t("Nobody matches.") : t("No subagents yet. Create one, browse a .md or import one found on this machine.")}</div>`;
    app.querySelectorAll("[data-r]").forEach((b) => (b.onclick = () => { selected = b.dataset.r; drawList(); drawDetail(); }));
  };
  const drawDetail = async () => {
    const box = app.querySelector("#r-detail");
    if (!selected) { box.innerHTML = `<div class="empty">${t("Pick a subagent on the left.")}</div>`; return; }
    const r = await api("/roles/" + encodeURIComponent(selected));
    let mode = "edit";
    box.innerHTML = `<div class="col-head row"><div style="min-width:0"><div class="sp-title">${esc(r.name)}</div>
        <div class="mut small row">${r.used_by.length ? usedBy(ctx, r.used_by) : t("No member uses it yet")}</div></div><span style="flex:1"></span>
        <span class="seg" id="r-mode"></span><button class="btn" id="r-dup">${t("Duplicate")}</button><button class="btn danger" id="r-del">${t("Delete")}</button><button class="btn pri" id="r-save">${t("Save")}</button></div>
      ${r.used_by.length > 1 ? `<div class="note-warn">${esc(t("Shared by {names}: the edit affects all of them.", { names: r.used_by.join(", ") }))}</div>` : ""}
      <div class="scroll grow" id="r-body"></div><div class="st err" id="r-error" style="padding:0 18px 10px"></div>`;
    let text = r.text;
    const body = () => {
      segment(box.querySelector("#r-mode"), [["edit", t("Edit")], ["view", t("Preview")]], mode, (m) => { mode = m; body(); });
      const holder = box.querySelector("#r-body");
      holder.innerHTML = mode === "edit" ? `<textarea class="code-edit" id="r-text" spellcheck="false">${esc(text)}</textarea>` : `<div class="md-view">${markdown(text)}</div>`;
      const area = holder.querySelector("#r-text");
      if (area) area.oninput = () => (text = area.value);
    };
    body();
    box.querySelector("#r-save").onclick = async () => {
      try { await api("/roles/" + encodeURIComponent(r.name), { method: "PUT", body: { text } }); box.querySelector("#r-error").textContent = ""; reloadAll(); }
      catch (e) { box.querySelector("#r-error").textContent = e.message; }
    };
    box.querySelector("#r-dup").onclick = async () => {
      const suffix = prompt(t("Name the copy after (e.g. Diego): it becomes {name}-<suffix>", { name: r.name }));
      if (!suffix?.trim()) return;
      try { const made = await api("/roles/" + encodeURIComponent(r.name) + "/duplicate", { method: "POST", body: { suffix } }); rolesScreen(ctx, made.name || selected); }
      catch (e) { box.querySelector("#r-error").textContent = e.message; }
    };
    box.querySelector("#r-del").onclick = () => removeRole(ctx, list, list.find((x) => x.name === r.name), () => rolesScreen(ctx));
  };
  app.querySelector("#r-q").oninput = (e) => { query = e.target.value; drawList(); };
  drawList();
  drawDetail();
}

async function removeRole(ctx, list, role, after) {
  const path = "/roles/" + encodeURIComponent(role.name);
  if (!role.used_by.length) { if (await remove(ctx, path, t("subagent {name}", { name: role.name }))) after(); return; }
  const others = list.filter((a) => a.name !== role.name);
  if (!others.length) { alert(t("{users} use {role}, and every member needs a subagent: create another one first.", { users: role.used_by.join(", "), role: role.name })); return; }
  const m = modal(`<h2>${t("Delete subagent {name}", { name: esc(role.name) })}</h2>
    <p class="mut">${t("{users} use this subagent, and every member needs one. Which one do they take?", { users: esc(role.used_by.join(", ")) })}</p>
    <div class="fld"><div class="lbl">${t("Subagent")}</div><select class="inp" id="d-role">${others.map((a) => `<option>${esc(a.name)}</option>`).join("")}</select></div>
    <div class="dlg-foot"><button class="btn" id="d-cancel">${t("Cancel")}</button><button class="btn danger" id="d-ok">${t("Delete")}</button></div>`, 520);
  m.el.querySelector("#d-cancel").onclick = m.close;
  m.el.querySelector("#d-ok").onclick = async () => {
    try { await ctx.api(`${path}?replace_with=${encodeURIComponent(m.el.querySelector("#d-role").value)}`, { method: "DELETE" }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after();
  };
}

async function templateModal(ctx, after) {
  const tpl = await ctx.api("/roles/template");
  const m = modal(`<h2>${t("Agent template")}</h2>
    <p class="mut small">${t("Every subagent created in this factory must have these sections (level-2 headings). A heading marked (optional) may be left out.")}</p>
    <div class="fld"><textarea class="code-edit" id="tp-text" rows="22" placeholder="${t("Paste the template here")}">${esc(tpl.text)}</textarea></div>
    <div class="dlg-foot"><button class="btn" id="tp-remove">${t("Remove template")}</button><button class="btn" id="tp-cancel">${t("Cancel")}</button><button class="btn pri" id="tp-save">${t("Save")}</button></div>`, 820);
  m.el.querySelector("#tp-cancel").onclick = m.close;
  m.el.querySelector("#tp-save").onclick = async () => {
    try { await ctx.api("/roles/template", { method: "PUT", body: { text: m.el.querySelector("#tp-text").value } }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after();
  };
  m.el.querySelector("#tp-remove").onclick = async () => {
    try { await ctx.api("/roles/template", { method: "DELETE" }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after();
  };
}

async function newRole(ctx, after) {
  const tpl = await ctx.api("/roles/template");
  const m = modal(`<h2>${t("New subagent")}</h2>
    <div class="fld"><div class="lbl">${t("Name")}</div><input type="text" class="inp" id="n-name" placeholder="${t("e.g. backend-dev")}"></div>
    <div class="fld"><div class="lbl">${t("Description")}</div><input type="text" class="inp" id="n-desc" placeholder="${t("One line: what this subagent is for and what work it takes")}"></div>
    <div class="fld"><div class="lbl">${t("Instructions (Markdown)")}</div>${tpl.sections.length ? `<div class="mut small">${t("Factory template: the sections required are")} ${esc(tpl.sections.join(", "))}</div>` : ""}<textarea class="code-edit" id="n-body" rows="14" placeholder="${t("Who the member is, how they work, what they never do")}">${esc(tpl.body)}</textarea></div>
    <div class="dlg-foot"><button class="btn" id="n-cancel">${t("Cancel")}</button><button class="btn pri" id="n-save">${t("Create")}</button></div>`, 760);
  m.el.querySelector("#n-cancel").onclick = m.close;
  m.el.querySelector("#n-save").onclick = async () => {
    const v = (id) => m.el.querySelector(id).value;
    try { await ctx.api("/roles", { method: "POST", body: { name: v("#n-name"), description: v("#n-desc"), body: v("#n-body") } }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after(v("#n-name").trim());
  };
}

// ---------- Skills ----------
export async function skillsScreen(ctx) {
  const { app, api } = ctx;
  let filter = "all";
  let query = "";
  app.innerHTML = `<div class="page-fill">
    <div class="ph"><div><h2>${t("Skills")}</h2><p>${t("Practical know-how you switch on for members in the Team. A member sees each skill's name and description and reads the rest only when the work asks for it.")}</p></div>
      <div class="r"><a class="btn" href="#/skill-import">${t("Import folder…")}</a><button class="btn" id="s-browse">${t("Browse…")}</button><button class="btn pri" id="s-new">${t("+ New skill")}</button></div></div>
    <div id="s-found"></div>
    <div class="ph-tools"><input type="text" class="inp" id="s-q" placeholder="${t("Search skill")}" style="max-width:340px"><span class="seg" id="s-seg"></span></div>
    <div class="scroll grid3" id="s-cards"></div><div id="s-lib" class="lib"></div></div>`;
  fill(app.querySelector(".page-fill"));
  const again = () => skillsScreen(ctx);
  libraryBox(app.querySelector("#s-lib"), await api("/skills/library"),
    (name) => api("/skills/library/" + encodeURIComponent(name), { method: "POST" }), again);
  foundBanner(ctx, "skills", app.querySelector("#s-found"), again);
  app.querySelector("#s-browse").onclick = () => upload(ctx, "/skills/upload", again);
  app.querySelector("#s-new").onclick = () => editSkill(ctx, null, again);
  const list = await api("/skills");
  const draw = () => {
    const used = list.filter((s) => s.used_by.length).length;
    segment(app.querySelector("#s-seg"), [["all", `${t("All")} ${list.length}`], ["used", `${t("In use")} ${used}`], ["unused", `${t("Unused")} ${list.length - used}`]], filter, (f) => { filter = f; draw(); });
    const q = query.toLowerCase();
    const shown = list.filter((s) => (filter === "all" || (filter === "used") === s.used_by.length > 0) && (!q || (s.name + " " + (s.description || "")).toLowerCase().includes(q)));
    const cards = app.querySelector("#s-cards");
    cards.innerHTML = shown.map((s) => `<div class="card tile"><div class="h-row"><span class="tile-ic sk">✦</span><b class="ellipsis" style="flex:1">${esc(s.name)}</b>
        <button class="ib" data-edit="${esc(s.name)}" title="${t("Edit")}" aria-label="${t("Edit")}">✎</button>
        <button class="ib del" data-del="${esc(s.name)}" title="${t("Delete")}" aria-label="${t("Delete")}"><svg aria-hidden="true" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 7h16"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M6 7l1 13h10l1-13"/><path d="M9 7V4h6v3"/></svg></button></div>
      <div class="mut small tile-desc">${esc(s.description || (s.has_file ? "" : t("listed in FACTORY.md, no file yet")))}</div>
      <div class="mut small row">${s.files.length ? `<span class="skill-files">${t("+{n} files", { n: s.files.length })}</span>` : ""}${usedBy(ctx, s.used_by)}</div></div>`).join("")
      || `<div class="empty" style="grid-column:1/-1">${list.length ? t("Nobody matches.") : t("No skills yet. Write one, browse a .md (or a SKILL.md) or import one found on this machine.")}</div>`;
    cards.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editSkill(ctx, list.find((s) => s.name === b.dataset.edit), again)));
    cards.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
      const s = list.find((x) => x.name === b.dataset.del);
      if (await remove(ctx, "/skills/" + encodeURIComponent(s.name), t("skill {name}", { name: s.name }), s.used_by)) again();
    }));
  };
  app.querySelector("#s-q").oninput = (e) => { query = e.target.value; draw(); };
  draw();
}

function editSkill(ctx, s, after) {
  const m = modal(`<h2>${s ? esc(s.name) : t("New skill")}</h2>
    <div class="fld"><div class="lbl">${t("Name")}</div><input type="text" class="inp" id="k-name" value="${esc(s?.name || "")}" ${s ? "disabled" : ""} placeholder="${t("e.g. sql-style")}"></div>
    <div class="fld"><div class="lbl">${t("Description")}</div><input type="text" class="inp" id="k-desc" value="${esc(s?.description || "")}" placeholder="${t("One line: when to use it")}"></div>
    <div class="fld"><div class="lbl">${t("Instructions (Markdown)")}</div><textarea class="code-edit" id="k-body" rows="16">${esc(s?.body || "")}</textarea></div>
    <div class="dlg-foot"><button class="btn" id="k-cancel">${t("Cancel")}</button><button class="btn pri" id="k-save">${t("Save")}</button></div>`, 760);
  m.el.querySelector("#k-cancel").onclick = m.close;
  m.el.querySelector("#k-save").onclick = async () => {
    const v = (id) => m.el.querySelector(id).value;
    const body = { name: v("#k-name"), description: v("#k-desc"), body: v("#k-body") };
    try { await ctx.api(s ? "/skills/" + encodeURIComponent(s.name) : "/skills", { method: s ? "PUT" : "POST", body }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after();
  };
}

// ---------- MCPs ----------
export async function mcpsScreen(ctx) {
  const { app, api } = ctx;
  app.innerHTML = `<div class="page-fill">
    <div class="ph"><div><h2>${t("MCPs")}</h2><p>${t("Tool servers the members can use. Switch each one on for members in the Team.")}</p></div>
      <div class="r"><button class="btn pri" id="m-new">${t("+ Add MCP")}</button></div></div>
    <div id="m-found"></div>
    <div class="scroll grid2" id="m-cards"></div></div>`;
  fill(app.querySelector(".page-fill"));
  const again = () => mcpsScreen(ctx);
  foundBanner(ctx, "mcps", app.querySelector("#m-found"), again);
  app.querySelector("#m-new").onclick = () => editMcp(ctx, null, again);
  const list = await api("/mcps");
  const target = (s) => s.url || [s.command, ...(s.args || [])].join(" ");
  const cards = app.querySelector("#m-cards");
  cards.innerHTML = list.map((x) => {
    const http = x.server.type !== "stdio";
    const missing = (x.variables || []).filter((v) => !v.defined);
    const status = missing.length ? `<span class="pill y">${t("missing variable")}</span>` : `<span class="pill g"><i class="dot"></i>${t("ready")}</span>`;
    const vars = (x.variables || []).map((v) => `<span class="pill mono ${v.defined ? "g" : "y"}">${v.defined ? "✓" : "!"} \${${esc(v.name)}} ${v.defined ? t("defined") : t("not defined")}</span>`).join("")
      || `<span class="mut small">${t("No variables")}</span>`;
    return `<div class="card tile"><div class="h-row"><span class="tile-ic ${http ? "http" : "cmd"}">${http ? "⇄" : "›_"}</span><div class="h-who"><b>${esc(x.name)}</b>
        <span class="mut small">${http ? t("HTTP (URL)") : t("Local command")}</span></div>${status}</div>
      <div class="mono target">${esc(target(x.server))}</div><div class="h-tags">${vars}</div>
      ${missing.length ? `<div class="mut small">${t("Define {names} where dark-factory serve runs, then restart it.", { names: missing.map((v) => v.name).join(", ") })}</div>` : ""}
      <div class="tile-foot mut small"><span class="row" style="flex:1;min-width:0">${usedBy(ctx, x.used_by)}</span>
        <button class="btn" data-edit="${esc(x.name)}">${t("Edit")}</button><button class="btn danger" data-del="${esc(x.name)}">${t("Delete")}</button></div></div>`;
  }).join("") || `<div class="empty" style="grid-column:1/-1">${t("No MCPs yet. Add one or import one found on this machine.")}</div>`;
  cards.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editMcp(ctx, list.find((x) => x.name === b.dataset.edit), again)));
  cards.querySelectorAll("[data-del]").forEach((b) => (b.onclick = async () => {
    const x = list.find((y) => y.name === b.dataset.del);
    if (await remove(ctx, "/mcps/" + encodeURIComponent(x.name), t("MCP {name}", { name: x.name }), x.used_by)) again();
  }));
}

const pairsText = (obj) => Object.entries(obj || {}).map(([k, v]) => `${k}=${v}`).join("\n");
const pairs = (text) => Object.fromEntries(text.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => {
  const i = l.indexOf("=");
  return i < 0 ? [l, ""] : [l.slice(0, i).trim(), l.slice(i + 1)];
}));

function editMcp(ctx, x, after) {
  const s = x?.server || { type: "http" };
  let type = s.type === "stdio" ? "stdio" : "http";
  const m = modal(`<h2>${x ? esc(x.name) : t("Add MCP")}</h2>
    <div class="fld"><div class="lbl">${t("Type")}</div><span class="seg wide" id="p-type"></span></div>
    <div class="fld"><div class="lbl">${t("Name")}</div><input type="text" class="inp" id="p-name" value="${esc(x?.name || "")}" ${x ? "disabled" : ""} placeholder="${t("e.g. context7")}"></div>
    <div id="p-http"><div class="fld"><div class="lbl">URL</div><input type="text" class="inp mono" id="p-url" value="${esc(s.url || "")}" placeholder="https://mcp.example.com/mcp"></div>
      <div class="fld"><div class="lbl">${t("Headers")}</div><textarea class="inp mono" id="p-headers" rows="3" placeholder="Authorization=Bearer \${TOKEN}">${esc(pairsText(s.headers))}</textarea></div></div>
    <div id="p-stdio"><div class="fld"><div class="lbl">${t("Command")}</div><input type="text" class="inp mono" id="p-cmd" value="${esc(s.command || "")}" placeholder="npx"></div>
      <div class="fld"><div class="lbl">${t("Arguments, one per line")}</div><textarea class="inp mono" id="p-args" rows="3">${esc((s.args || []).join("\n"))}</textarea></div>
      <div class="fld"><div class="lbl">${t("Environment")}</div><textarea class="inp mono" id="p-env" rows="3" placeholder="GITHUB_TOKEN=\${GITHUB_TOKEN}">${esc(pairsText(s.env))}</textarea></div></div>
    <div class="mut small hint">${t("One NAME=VALUE per line. Secrets always as {var}: the value lives where the factory runs, never in the factory.", { var: "<code>${NAME}</code>" })}</div>
    <div class="dlg-foot"><button class="btn" id="p-cancel">${t("Cancel")}</button><button class="btn pri" id="p-save">${x ? t("Save") : t("Add")}</button></div>`, 620);
  const el = (id) => m.el.querySelector(id);
  const show = () => {
    segment(el("#p-type"), [["http", t("HTTP (URL)")], ["stdio", t("Local command")]], type, (k) => { type = k; show(); });
    el("#p-http").hidden = type !== "http";
    el("#p-stdio").hidden = type === "http";
  };
  show();
  el("#p-cancel").onclick = m.close;
  el("#p-save").onclick = async () => {
    const server = type === "http"
      ? { type: "http", url: el("#p-url").value.trim(), headers: pairs(el("#p-headers").value) }
      : { type: "stdio", command: el("#p-cmd").value.trim(), args: el("#p-args").value.split("\n").map((a) => a.trim()).filter(Boolean), env: pairs(el("#p-env").value) };
    const name = el("#p-name").value.trim();
    try { await ctx.api(x ? "/mcps/" + encodeURIComponent(name) : "/mcps", { method: x ? "PUT" : "POST", body: { name, server } }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    after();
  };
}
