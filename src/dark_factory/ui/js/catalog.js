// Roles, Skills and MCPs tabs: what the factory owns, how to add more, and what already exists on this machine
// (Claude Code, Cursor, OpenCode, Antigravity) ready to import. Every write goes through /api.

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
  const question = users.length
    ? `Delete ${what}? ${users.join(", ")} ${users.length > 1 ? "have" : "has"} it and will lose it.`
    : `Delete ${what}?`;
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
    <td>${f.in_factory ? '<span class="mut">in the factory</span>' : `<button class="btn" data-import="${i}">Import</button>`}</td></tr>`).join("");
  const html = `<h2 style="margin-top:28px">Found on this machine</h2>
    <div class="mut">Already in Claude Code, Cursor, OpenCode or Antigravity (your user and the target repository).
    Import copies it into the factory, which then owns it; the original is never changed.</div>
    ${found.length ? `<table style="margin-top:8px"><tr><th>Name</th><th>CLI</th><th>Found in</th><th></th></tr>${rows}</table>`
      : '<div class="empty">Nothing found.</div>'}`;
  const bind = () => ctx.app.querySelectorAll("[data-import]").forEach((b) => (b.onclick = async () => {
    const f = found[Number(b.dataset.import)];
    try {
      const done = await api("/ecosystem/import", { method: "POST", body: { kind: KIND[group], name: f.name, source: f.source } });
      if (done.variables.length) alert(`${f.name} imported. Its secrets were not copied: define ${done.variables.join(", ")} where dark-factory serve runs.`);
    } catch (e) { alert(e.message); }
    ctx.route();
  }));
  return { html, bind };
}

export async function rolesScreen(ctx) {
  const { app, api, esc } = ctx;
  const [list, found] = await Promise.all([api("/roles"), foundSection(ctx, "roles")]);
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">Roles</h1>
      <span><button class="btn" id="r-upload">Upload .md</button> <button class="btn pri" id="r-new">+ New role</button></span></div>
    <div class="mut">A role is the .md an agent takes on: who it is and how it works (a subagent). Editing a role affects every agent that uses it.</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>Role</th><th>Used by</th><th></th></tr>
      ${list.map((a) => `<tr><td><b>${esc(a.name)}</b><div class="mut">${esc(a.description)}</div></td>
      <td>${esc(a.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(a.name)}">View / edit</button>
      <button class="btn danger" data-del="${esc(a.name)}">Delete</button></td></tr>`).join("")}</table>`
      : '<div class="empty">No roles yet. Create one (blank or from a template), upload a .md or import one found on this machine.</div>'}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => ctx.editRole(b.dataset.edit)));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => removeRole(ctx, list, list.find((a) => a.name === b.dataset.del))));
  app.querySelector("#r-upload").onclick = () => upload(ctx, "/roles/upload");
  app.querySelector("#r-new").onclick = () => newRole(ctx);
}

async function removeRole(ctx, list, role) {
  const path = "/roles/" + encodeURIComponent(role.name);
  if (!role.used_by.length) return remove(ctx, path, "role " + role.name);
  const { esc } = ctx;
  const others = list.filter((a) => a.name !== role.name);
  if (!others.length) { alert(`${role.used_by.join(", ")} use ${role.name}, and every agent needs a role: create another role first.`); return; }
  const m = modal(`<h2>Delete role ${esc(role.name)}</h2>
    <div class="mut">${esc(role.used_by.join(", "))} use this role, and every agent needs one. Which role do they take?</div>
    <label>New role</label><select id="d-role">${others.map((a) => `<option>${esc(a.name)}</option>`).join("")}</select>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="d-cancel">Cancel</button><button class="btn danger" id="d-ok">Delete</button></div>`);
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
  const { api, esc } = ctx;
  const templates = await api("/roles/templates");
  const m = modal(`<h2>New role</h2>
    <label>Start from</label><select id="n-template"><option value="">Blank</option>
      ${templates.map((t) => `<option value="${esc(t.name)}">${esc(t.name)} · ${esc(t.description)}</option>`).join("")}</select>
    <label>Name</label><input type="text" id="n-name" placeholder="e.g. backend-dev">
    <label>Description (one line: what this role is for)</label><input type="text" id="n-desc">
    <label>Body (Markdown: who the agent is, how it works, what it never does)</label>
    <textarea class="code" id="n-body" rows="14" placeholder="Leave empty to use the template's body"></textarea>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="n-cancel">Cancel</button><button class="btn pri" id="n-save">Create</button></div>`);
  m.el.querySelector("#n-cancel").onclick = m.close;
  m.el.querySelector("#n-save").onclick = async () => {
    const v = (id) => m.el.querySelector(id).value;
    try {
      await api("/roles", { method: "POST", body: { name: v("#n-name"), description: v("#n-desc"), body: v("#n-body"), template: v("#n-template") || null } });
    } catch (e) { m.error(e.message); return; }
    m.close();
    ctx.route();
  };
}

export async function skillsScreen(ctx) {
  const { app, api, esc } = ctx;
  const [list, found] = await Promise.all([api("/skills"), foundSection(ctx, "skills")]);
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">Skills</h1>
      <span><button class="btn" id="s-upload">Upload .md</button> <button class="btn pri" id="s-new">+ New skill</button></span></div>
    <div class="mut">A skill is a set of instructions (Markdown). Tick it on an agent and its whole body goes into that agent's context.</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>Skill</th><th>Used by</th><th></th></tr>
      ${list.map((s) => `<tr><td><b>${esc(s.name)}</b><div class="mut">${esc(s.description || (s.has_file ? "" : "listed in FACTORY.md, no file yet"))}</div></td>
      <td>${esc(s.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(s.name)}">View / edit</button>
      <button class="btn danger" data-del="${esc(s.name)}">Delete</button></td></tr>`).join("")}</table>`
      : '<div class="empty">No skills yet. Write one, upload a .md (or a SKILL.md) or import one found on this machine.</div>'}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editSkill(ctx, list.find((s) => s.name === b.dataset.edit))));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => remove(ctx, "/skills/" + encodeURIComponent(b.dataset.del), "skill " + b.dataset.del,
    list.find((s) => s.name === b.dataset.del).used_by)));
  app.querySelector("#s-upload").onclick = () => upload(ctx, "/skills/upload");
  app.querySelector("#s-new").onclick = () => editSkill(ctx, null);
}

function editSkill(ctx, s) {
  const { api, esc } = ctx;
  const m = modal(`<h2>${s ? "Skill " + esc(s.name) : "New skill"}</h2>
    <label>Name</label><input type="text" id="k-name" value="${esc(s?.name || "")}" ${s ? "disabled" : ""} placeholder="e.g. sql-style">
    <label>Description (one line: when to use it)</label><input type="text" id="k-desc" value="${esc(s?.description || "")}">
    <label>Instructions (Markdown)</label><textarea class="code" id="k-body" rows="16">${esc(s?.body || "")}</textarea>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="k-cancel">Cancel</button><button class="btn pri" id="k-save">Save</button></div>`);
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
  app.innerHTML = `<div class="toolbar" style="justify-content:space-between"><h1 style="margin:0">MCP servers</h1>
      <button class="btn pri" id="m-new">+ Add MCP server</button></div>
    <div class="mut">Tools an agent can use. Tick a server on an agent and it reaches that agent's session, whatever its CLI.
    Secrets are never stored: write <code>\${NAME}</code> and define NAME where <code>dark-factory serve</code> runs.</div>
    ${list.length ? `<table style="margin-top:12px"><tr><th>Server</th><th>Type</th><th>Used by</th><th></th></tr>
      ${list.map((x) => `<tr><td><b>${esc(x.name)}</b><div class="mut"><code>${esc(target(x.server))}</code></div></td><td>${esc(x.server.type)}</td>
      <td>${esc(x.used_by.join(", ") || "—")}</td><td class="actions"><button class="btn" data-edit="${esc(x.name)}">Edit</button>
      <button class="btn danger" data-del="${esc(x.name)}">Delete</button></td></tr>`).join("")}</table>`
      : '<div class="empty">No MCP servers yet. Add one or import one found on this machine.</div>'}
    ${found.html}`;
  found.bind();
  app.querySelectorAll("[data-edit]").forEach((b) => (b.onclick = () => editMcp(ctx, list.find((x) => x.name === b.dataset.edit))));
  app.querySelectorAll("[data-del]").forEach((b) => (b.onclick = () => remove(ctx, "/mcps/" + encodeURIComponent(b.dataset.del), "MCP server " + b.dataset.del,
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
  const m = modal(`<h2>${x ? "MCP server " + esc(x.name) : "Add MCP server"}</h2>
    <div class="f2"><div><label>Name</label><input type="text" id="p-name" value="${esc(x?.name || "")}" ${x ? "disabled" : ""} placeholder="e.g. context7"></div>
    <div><label>Type</label><select id="p-type"><option value="http">http (URL)</option><option value="stdio">stdio (command)</option></select></div></div>
    <div id="p-http"><label>URL</label><input type="text" id="p-url" value="${esc(s.url || "")}" placeholder="https://mcp.example.com/mcp">
      <label>Headers, one per line (NAME=VALUE; secrets as \${VAR})</label><textarea id="p-headers" rows="3">${esc(pairsText(s.headers))}</textarea></div>
    <div id="p-stdio"><label>Command</label><input type="text" id="p-cmd" value="${esc(s.command || "")}" placeholder="npx">
      <label>Arguments, one per line</label><textarea id="p-args" rows="3">${esc((s.args || []).join("\n"))}</textarea>
      <label>Environment, one per line (NAME=VALUE; secrets as \${VAR})</label><textarea id="p-env" rows="3">${esc(pairsText(s.env))}</textarea></div>
    <div class="toolbar" style="justify-content:flex-end"><button class="btn" id="p-cancel">Cancel</button><button class="btn pri" id="p-save">Save</button></div>`);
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
