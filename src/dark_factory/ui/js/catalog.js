// Roles, Skills and MCPs tabs: what the factory owns, how to add more, and what already exists on this machine
// (Claude Code, Cursor, OpenCode, Antigravity) ready to import. Every write goes through /api.

import { t } from "./i18n.js";

const KIND = { roles: "role", skills: "skill", mcps: "mcp" };

function modal(html) {
  const m = document.querySelector("#modal");
  m.innerHTML = `<div class="form" style="width:760px">${html}<div class="st err" id="c-error"></div></div>`;
  m.classList.add("open");
  return {
    el: m,
    close: () => m.classList.remove("open"),
    error: (msg) => (m.querySelector("#c-error").textContent = msg),
  };
}

function readFile(accept) {
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = accept;
    input.onchange = async () => {
      const file = input.files[0];
      resolve(file ? { filename: file.webkitRelativePath || file.name, text: await file.text() } : null);
    };
    input.click();
  });
}

async function upload(ctx, path) {
  const file = await readFile(".md,text/markdown");
  if (!file) return;
  try { await ctx.api(path, { method: "POST", body: file }); }
  catch (e) { alert(e.message); }
  ctx.route();
}

async function remove(ctx, path, what, users = []) {
  const names = users.join(", ");
  const question = !users.length ? t("Delete {what}?", { what })
    : users.length > 1 ? t("Delete {what}? {users} have it and will lose it.", { what, users: names })
    : t("Delete {what}? {users} has it and will lose it.", { what, users: names });
  if (!confirm(question)) return;
  try { await ctx.api(path + (users.length ? "?detach=true" : ""), { method: "DELETE" }); }
  catch (e) { alert(e.message); }
  ctx.route();
}

// What exists on this machine, with Import. `group` is roles, skills or mcps.
async function foundSection(ctx, group) {
  const { api, esc } = ctx;
  const found = (await api("/ecosystem").catch(() => ({})))[group] || [];
  const rows = found.map((f, i) => `<tr><td><b>${esc(f.name)}</b><div class="mut">${esc(f.description)}</div></td>
    <td><span class="tag">${esc(f.provider)}</span></td><td class="mut"><code>${esc(f.source)}</code></td>
    <td>${f.in_factory ? `<span class="mut">${t("in the factory")}</span>` : `<button class="btn" data-import="${i}">${t("Import")}</button>`}</td></tr>`).join("");
  const html = `<h2 style="margin-top:28px">${t("Found on this machine")}</h2>
    <div class="mut">${t("Already in Claude Code, Cursor, OpenCode or Antigravity (your user and the target repository). Import copies it into the factory, which then owns it; the original is never changed.")}</div>
    ${found.length ? `<table style="margin-top:8px"><tr><th>${t("Name")}</th><th>CLI</th><th>${t("Found in")}</th><th></th></tr>${rows}</table>`
      : `<div class="empty">${t("Nothing found.")}</div>`}`;
  const bind = () => ctx.app.querySelectorAll("[data-import]").forEach((b) => (b.onclick = async () => {
    const f = found[Number(b.dataset.import)];
    try {
      const done = await api("/ecosystem/import", { method: "POST", body: { kind: KIND[group], name: f.name, source: f.source } });
      if (done.variables.length) alert(t("{name} imported. Its secrets were not copied: define {variables} where dark-factory serve runs.", { name: f.name, variables: done.variables.join(", ") }));
    } catch (e) { alert(e.message); }
    ctx.route();
  }));
  return { html, bind };
}

export async function rolesScreen(ctx) {
  const { app, api, esc } = ctx;
  const [list, found] = await Promise.all([api("/roles"), foundSection(ctx, "roles")]);
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">${t("Roles")}</h1>
      <span><button class="btn" id="r-upload">${t("Upload .md")}</button> <button class="btn pri" id="r-new">${t("+ New role")}</button></span></div>
    <div class="mut">${t("A role is the .md an agent takes on: who it is and how it works (a subagent). Editing a role affects every agent that uses it.")}</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>${t("Role")}</th><th>${t("Used by")}</th><th></th></tr>
      ${list.map((a) => `<tr><td><b>${esc(a.name)}</b><div class="mut">${esc(a.description)}</div></td>
      <td>${esc(a.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(a.name)}">${t("View / edit")}</button>
      <button class="btn danger" data-del="${esc(a.name)}">${t("Delete")}</button></td></tr>`).join("")}</table>`
      : `<div class="empty">${t("No roles yet. Create one, upload a .md or import one found on this machine.")}</div>`}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => ctx.editRole(b.dataset.edit)));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => removeRole(ctx, list, list.find((a) => a.name === b.dataset.del))));
  app.querySelector("#r-upload").onclick = () => upload(ctx, "/roles/upload");
  app.querySelector("#r-new").onclick = () => newRole(ctx);
}

async function removeRole(ctx, list, role) {
  const path = "/roles/" + encodeURIComponent(role.name);
  if (!role.used_by.length) return remove(ctx, path, t("role {name}", { name: role.name }));
  const { esc } = ctx;
  const others = list.filter((a) => a.name !== role.name);
  if (!others.length) { alert(t("{users} use {role}, and every agent needs a role: create another role first.", { users: role.used_by.join(", "), role: role.name })); return; }
  const m = modal(`<h2>${t("Delete role {name}", { name: esc(role.name) })}</h2>
    <div class="mut">${t("{users} use this role, and every agent needs one. Which role do they take?", { users: esc(role.used_by.join(", ")) })}</div>
    <label>${t("New role")}</label><select id="d-role">${others.map((a) => `<option>${esc(a.name)}</option>`).join("")}</select>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="d-cancel">${t("Cancel")}</button><button class="btn danger" id="d-ok">${t("Delete")}</button></div>`);
  m.el.querySelector("#d-cancel").onclick = m.close;
  m.el.querySelector("#d-ok").onclick = async () => {
    const other = m.el.querySelector("#d-role").value;
    try { await ctx.api(`${path}?replace_with=${encodeURIComponent(other)}`, { method: "DELETE" }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    ctx.route();
  };
}

async function newRole(ctx) {
  const { api } = ctx;
  const m = modal(`<h2>${t("New role")}</h2>
    <label>${t("Name")}</label><input type="text" id="n-name" placeholder="${t("e.g. backend-dev")}">
    <label>${t("Description (one line: what this role is for and what work it takes)")}</label><input type="text" id="n-desc">
    <label>${t("Body (Markdown: who the agent is, how it works, what it never does)")}</label>
    <textarea class="code" id="n-body" rows="14"></textarea>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="n-cancel">${t("Cancel")}</button><button class="btn pri" id="n-save">${t("Create")}</button></div>`);
  m.el.querySelector("#n-cancel").onclick = m.close;
  m.el.querySelector("#n-save").onclick = async () => {
    const v = (id) => m.el.querySelector(id).value;
    try {
      await api("/roles", { method: "POST", body: { name: v("#n-name"), description: v("#n-desc"), body: v("#n-body") } });
    } catch (e) { m.error(e.message); return; }
    m.close();
    ctx.route();
  };
}

export async function skillsScreen(ctx) {
  const { app, api, esc } = ctx;
  const [list, found] = await Promise.all([api("/skills"), foundSection(ctx, "skills")]);
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">${t("Skills")}</h1>
      <span><button class="btn" id="s-upload">${t("Upload .md")}</button> <button class="btn pri" id="s-new">${t("+ New skill")}</button></span></div>
    <div class="mut">${t("A skill is a set of instructions (Markdown). Tick it on an agent and its whole body goes into that agent's context.")}</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>${t("Skill")}</th><th>${t("Used by")}</th><th></th></tr>
      ${list.map((s) => `<tr><td><b>${esc(s.name)}</b><div class="mut">${esc(s.description || (s.has_file ? "" : t("listed in FACTORY.md, no file yet")))}</div></td>
      <td>${esc(s.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(s.name)}">${t("View / edit")}</button>
      <button class="btn danger" data-del="${esc(s.name)}">${t("Delete")}</button></td></tr>`).join("")}</table>`
      : `<div class="empty">${t("No skills yet. Write one, upload a .md (or a SKILL.md) or import one found on this machine.")}</div>`}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editSkill(ctx, list.find((s) => s.name === b.dataset.edit))));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => remove(ctx, "/skills/" + encodeURIComponent(b.dataset.del), t("skill {name}", { name: b.dataset.del }),
    list.find((s) => s.name === b.dataset.del).used_by)));
  app.querySelector("#s-upload").onclick = () => upload(ctx, "/skills/upload");
  app.querySelector("#s-new").onclick = () => editSkill(ctx, null);
}

function editSkill(ctx, s) {
  const { api, esc } = ctx;
  const m = modal(`<h2>${s ? t("Skill {name}", { name: esc(s.name) }) : t("New skill")}</h2>
    <label>${t("Name")}</label><input type="text" id="k-name" value="${esc(s?.name || "")}" ${s ? "disabled" : ""} placeholder="${t("e.g. sql-style")}">
    <label>${t("Description (one line: when to use it)")}</label><input type="text" id="k-desc" value="${esc(s?.description || "")}">
    <label>${t("Instructions (Markdown)")}</label><textarea class="code" id="k-body" rows="16">${esc(s?.body || "")}</textarea>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="k-cancel">${t("Cancel")}</button><button class="btn pri" id="k-save">${t("Save")}</button></div>`);
  m.el.querySelector("#k-cancel").onclick = m.close;
  m.el.querySelector("#k-save").onclick = async () => {
    const v = (id) => m.el.querySelector(id).value;
    const body = { name: v("#k-name"), description: v("#k-desc"), body: v("#k-body") };
    try { await api(s ? "/skills/" + encodeURIComponent(s.name) : "/skills", { method: s ? "PUT" : "POST", body }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    ctx.route();
  };
}

export async function mcpsScreen(ctx) {
  const { app, api, esc } = ctx;
  const [list, found] = await Promise.all([api("/mcps"), foundSection(ctx, "mcps")]);
  const target = (s) => s.url || [s.command, ...(s.args || [])].join(" ");
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">${t("MCP servers")}</h1>
      <button class="btn pri" id="m-new">${t("+ Add MCP server")}</button></div>
    <div class="mut">${t("Tools an agent can use. Tick a server on an agent and it reaches that agent's session, whatever its CLI. Secrets are never stored: write <code>{placeholder}</code> and define NAME where <code>dark-factory serve</code> runs.", { placeholder: "${NAME}" })}</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>${t("Server")}</th><th>${t("Type")}</th><th>${t("Used by")}</th><th></th></tr>
      ${list.map((x) => `<tr><td><b>${esc(x.name)}</b><div class="mut"><code>${esc(target(x.server))}</code></div></td><td>${esc(x.server.type)}</td>
      <td>${esc(x.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(x.name)}">${t("Edit")}</button>
      <button class="btn danger" data-del="${esc(x.name)}">${t("Delete")}</button></td></tr>`).join("")}</table>`
      : `<div class="empty">${t("No MCP servers yet. Add one or import one found on this machine.")}</div>`}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editMcp(ctx, list.find((x) => x.name === b.dataset.edit))));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => remove(ctx, "/mcps/" + encodeURIComponent(b.dataset.del), t("MCP server {name}", { name: b.dataset.del }),
    list.find((x) => x.name === b.dataset.del).used_by)));
  app.querySelector("#m-new").onclick = () => editMcp(ctx, null);
}

const pairsText = (obj) => Object.entries(obj || {}).map(([k, v]) => `${k}=${v}`).join("\n");
const pairs = (text) => Object.fromEntries(text.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => {
  const i = l.indexOf("=");
  return i < 0 ? [l, ""] : [l.slice(0, i).trim(), l.slice(i + 1)];
}));

function editMcp(ctx, x) {
  const { api, esc } = ctx;
  const s = x?.server || { type: "http" };
  const m = modal(`<h2>${x ? t("MCP server {name}", { name: esc(x.name) }) : t("Add MCP server")}</h2>
    <div class="f2"><div><label>${t("Name")}</label><input type="text" id="p-name" value="${esc(x?.name || "")}" ${x ? "disabled" : ""} placeholder="${t("e.g. context7")}"></div>
    <div><label>${t("Type")}</label><select id="p-type"><option value="http">${t("http (URL)")}</option><option value="stdio">${t("stdio (command)")}</option></select></div></div>
    <div id="p-http"><label>URL</label><input type="text" id="p-url" value="${esc(s.url || "")}" placeholder="https://mcp.example.com/mcp">
      <label>${t("Headers, one per line (NAME=VALUE; secrets as {var})", { var: "${VAR}" })}</label><textarea id="p-headers" rows="3">${esc(pairsText(s.headers))}</textarea></div>
    <div id="p-stdio"><label>${t("Command")}</label><input type="text" id="p-cmd" value="${esc(s.command || "")}" placeholder="npx">
      <label>${t("Arguments, one per line")}</label><textarea id="p-args" rows="3">${esc((s.args || []).join("\n"))}</textarea>
      <label>${t("Environment, one per line (NAME=VALUE; secrets as {var})", { var: "${VAR}" })}</label><textarea id="p-env" rows="3">${esc(pairsText(s.env))}</textarea></div>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="p-cancel">${t("Cancel")}</button><button class="btn pri" id="p-save">${t("Save")}</button></div>`);
  const el = (id) => m.el.querySelector(id);
  const show = () => { el("#p-http").hidden = el("#p-type").value !== "http"; el("#p-stdio").hidden = el("#p-type").value === "http"; };
  el("#p-type").value = s.type === "stdio" ? "stdio" : "http";
  el("#p-type").onchange = show;
  show();
  el("#p-cancel").onclick = m.close;
  el("#p-save").onclick = async () => {
    const server = el("#p-type").value === "http"
      ? { type: "http", url: el("#p-url").value.trim(), headers: pairs(el("#p-headers").value) }
      : { type: "stdio", command: el("#p-cmd").value.trim(), args: el("#p-args").value.split("\n").map((a) => a.trim()).filter(Boolean), env: pairs(el("#p-env").value) };
    const name = el("#p-name").value.trim();
    try { await api(x ? "/mcps/" + encodeURIComponent(name) : "/mcps", { method: x ? "PUT" : "POST", body: { name, server } }); }
    catch (e) { m.error(e.message); return; }
    m.close();
    ctx.route();
  };
}
