// Team tab: the members as cards, and the side panel that adds or edits one (profile, subagent, model, tools,
// personality and, for an existing member, memory). The panel also opens from the header's + New menu.
import { t, lang } from "./i18n.js";
import { avatar, colorOf, esc, fill, markdown, pickFiles, SUB_ICON } from "./ui.js";

const CLIS = [["claude", "Claude Code"], ["cursor", "Cursor"], ["opencode", "OpenCode"], ["antigravity", "Antigravity"]];

export async function teamScreen(ctx) {
  const { app, state, statusLabel } = ctx;
  let filter = "all";
  let query = "";
  app.innerHTML = `<div class="page-fill">
    <div class="ph"><div><h2>${t("Team")}</h2><p>${t("Each member is a subagent with a name, a model, tools and a manager.")}</p></div>
      <div class="r"><button class="btn pri" id="t-add">${t("+ Add member")}</button></div></div>
    <div class="ph-tools"><input type="text" class="inp" id="t-q" placeholder="${t("Search by name, subagent or skill")}" style="max-width:340px">
      <span class="seg" id="t-seg"></span></div>
    <div class="scroll grid2" id="t-cards"></div></div>`;
  fill(app.querySelector(".page-fill"));
  const counts = () => ({
    all: state.agents.length,
    working: state.agents.filter((a) => a.state?.status === "working").length,
    stuck: state.agents.filter((a) => a.state?.status === "stuck").length,
  });
  const draw = () => {
    const c = counts();
    app.querySelector("#t-seg").innerHTML = [["all", t("All")], ["working", t("Working")], ["stuck", t("Stuck")]]
      .map(([k, label]) => `<button class="${filter === k ? "on" : ""}" data-f="${k}">${label} ${c[k]}</button>`).join("");
    app.querySelectorAll("#t-seg button").forEach((b) => (b.onclick = () => { filter = b.dataset.f; draw(); }));
    const q = query.toLowerCase();
    const list = state.agents.filter((a) => (filter === "all" || a.state?.status === filter)
      && (!q || [a.name, a.title, a.role, ...(a.skills || [])].join(" ").toLowerCase().includes(q)));
    const cards = app.querySelector("#t-cards");
    cards.innerHTML = list.map((p) => {
      const st = p.state?.status;
      const cls = st === "working" ? "g" : st === "stuck" ? "r" : "";
      const manager = state.agents.find((x) => x.uuid === p.manager);
      return `<button class="card member ${p.active === false ? "off" : ""}" data-p="${esc(p.uuid)}">
        <div class="h-row">${avatar(p.name, colorOf(state.agents, p.uuid), 40)}<div class="h-who"><b>${esc(p.name)}</b><span class="mut small">${esc(p.title)}</span></div>
          <span class="pill ${cls}">${esc(p.active === false ? t("disabled") : statusLabel(st))}</span></div>
        <div class="h-tags"><span class="pill o">${SUB_ICON} ${esc(p.role)}</span><span class="pill mono">${esc(p.provider)} · ${esc(p.model)}</span>
          ${p.uuid === state.factory.supervisor ? `<span class="pill">${t("supervisor")}</span>` : ""}${p.can_hire ? `<span class="pill">${t("adds members")}</span>` : ""}</div>
        <div class="mut small member-meta"><span>${(p.skills || []).length === 1 ? t("1 skill") : t("{n} skills", { n: (p.skills || []).length })}</span><span>${t("{n} MCPs", { n: (p.mcps || []).length })}</span>
          <span>${manager ? esc(t("reports to {name}", { name: manager.name })) : esc(t("at the top"))}</span></div></button>`;
    }).join("") || `<div class="empty" style="grid-column:1/-1">${state.agents.length ? t("Nobody matches.") : t("No members yet. Add the first one: pick a subagent, a model and the tools.")}</div>`;
    cards.querySelectorAll(".member").forEach((b) => (b.onclick = () => openMember(ctx, state.agents.find((a) => a.uuid === b.dataset.p))));
  };
  app.querySelector("#t-q").oninput = (e) => { query = e.target.value; draw(); };
  app.querySelector("#t-add").onclick = () => openMember(ctx);
  draw();
}

// ---------- the side panel ----------
export async function openMember(ctx, p = null, tab = "profile") {
  const { api, state, reload, route } = ctx;
  const [roles, skills, mcps, found, full] = await Promise.all([
    api("/roles"), api("/skills"), api("/mcps"), api("/ecosystem").catch(() => ({})), p ? api("/agents/" + p.uuid) : null,
  ]);
  const f = state.factory;
  const v = p ? { ...p, skills: [...(p.skills || [])], mcps: [...(p.mcps || [])] }
    : { name: "", title: "", provider: "claude", model: (f.suggested_models?.claude || ["claude-haiku-5-5"])[0], role: roles[0]?.name || "",
      manager: f.supervisor || "", skills: [], mcps: [], context_window_max: 120000, can_hire: false, max_reports: 5, about: "", personality: "" };
  const tabs = [["profile", t("Profile")], ["subagent", t("Subagent")], ["model", t("Model")], ["tools", t("Tools")], ["personality", t("Personality")],
    ...(p ? [["memory", t("Memory")]] : [])];
  let panel = document.querySelector("#panel");
  if (!panel) { panel = document.createElement("aside"); panel.id = "panel"; panel.className = "side-panel"; document.body.append(panel); }
  const color = p ? colorOf(state.agents, p.uuid) : "#71706e";
  panel.innerHTML = `<div class="sp-head">${avatar(v.name || "+", color, 46)}<div style="flex:1;min-width:0"><div class="mut small">${p ? t("Edit member") : t("New member")}</div>
      <div class="sp-title" id="m-title">${esc(v.name || t("New member"))}</div></div>
      ${p ? `<button class="btn" id="m-chat">${t("Open chat")}</button>` : ""}<button class="btn ghost" id="m-close" aria-label="${t("Close")}">✕</button></div>
    <div class="sp-tabs" role="tablist">${tabs.map(([k, label]) => `<button role="tab" data-tab="${k}">${label}</button>`).join("")}</div>
    <div class="sp-body scroll" id="m-body"></div>
    <div class="sp-foot">${p ? `<button class="btn danger" id="m-remove">${t("Remove from the team")}</button>` : ""}<span style="flex:1"></span>
      <span class="st err" id="m-error"></span><button class="btn" id="m-cancel">${t("Cancel")}</button><button class="btn pri" id="m-save">${p ? t("Save") : t("Add member")}</button></div>`;
  panel.style.top = Math.max(0, document.querySelector(".topbar").getBoundingClientRect().bottom) + "px";
  panel.classList.add("open");
  const $ = (sel) => panel.querySelector(sel);
  const close = () => { panel.classList.remove("open"); document.removeEventListener("keydown", onKey); };
  const onKey = (e) => { if (e.key === "Escape" && !document.querySelector("#modal.open")) close(); };
  document.addEventListener("keydown", onKey);
  $("#m-close").onclick = close;
  $("#m-cancel").onclick = close;
  if (p) $("#m-chat").onclick = () => window.open(location.pathname + "#/chat/" + p.uuid, "_blank");

  const field = (label, html, hint = "") => `<div class="fld"><div class="lbl">${label}</div>${html}${hint ? `<div class="mut small hint">${hint}</div>` : ""}</div>`;
  const toggle = (group, name, desc) => {
    const on = v[group].includes(name);
    return `<button class="tg ${on ? "on" : ""}" data-group="${group}" data-name="${esc(name)}" aria-pressed="${on}"><span class="box">${on ? "✓" : ""}</span>
      <span class="tg-text"><b>${esc(name)}</b><span class="mut small">${esc(desc || "")}</span></span></button>`;
  };
  const notInFactory = (group) => (found[group] || []).filter((x) => !x.in_factory).length;
  const toolsGroup = (group, items, label, tabName) => {
    const missing = notInFactory(group);
    const head = `<div class="fld-head"><div class="lbl">${label} · ${t("{a} of {b}", { a: v[group].length, b: items.length })}</div>
      <a href="#/${tabName}" class="link small" data-go>${group === "skills" ? t("Manage skills ↗") : t("Manage MCPs ↗")}</a></div>`;
    const empty = !items.length ? `<div class="empty-box">${group === "skills" ? t("No skills in the factory yet.") : t("No MCPs in the factory yet.")}
      ${missing ? ` <a href="#/${tabName}" class="link" data-go>${t("{n} found on this machine: review and import", { n: missing })}</a>` : ""}</div>` : "";
    const extra = items.length && missing ? `<div class="mut small hint">${t("{n} more on this machine are not in the factory yet.", { n: missing })} <a href="#/${tabName}" class="link" data-go>${t("Import")}</a></div>` : "";
    return `<div class="fld">${head}${empty}<div class="tg-grid ${group === "mcps" ? "one" : ""}">${items.map((x) => toggle(group, x.name, x.description)).join("")}</div>${extra}</div>`;
  };
  const views = {
    profile: () => `<div class="f2">${field(t("Name"), `<input type="text" class="inp" data-k="name" value="${esc(v.name)}" placeholder="${t("e.g. Lia")}">`)}
        ${field(t("Title"), `<input type="text" class="inp" data-k="title" value="${esc(v.title)}" placeholder="${t("e.g. QA")}">`)}</div>
      ${field(t("Manager"), `<select class="inp" data-k="manager"><option value="">${t("— (top)")}</option>${state.agents.filter((x) => x.uuid !== v.uuid && x.active !== false)
        .map((x) => `<option value="${esc(x.uuid)}" ${x.uuid === v.manager ? "selected" : ""}>${esc(x.name)} · ${esc(x.title)}</option>`).join("")}</select>`, t("Whoever this member reports to and receives work from."))}
      <div class="f2">${field(t("Can add members"), `<label class="switch"><input type="checkbox" data-k="can_hire" ${v.can_hire ? "checked" : ""}><span>${t("Yes, they can add people below them")}</span></label>`)}
        ${field(t("Maximum reports"), `<input type="number" class="inp" data-k="max_reports" min="1" max="50" value="${Number(v.max_reports || 5)}">`)}</div>
      ${field(t("About"), `<textarea class="inp" rows="5" data-k="about" placeholder="${t("Free text that goes into the member's context: what they cover, what to look out for.")}">${esc(v.about || "")}</textarea>`)}`,
    subagent: () => `<div class="fld"><div class="fld-head"><div class="lbl">${t("Subagent")}</div><button class="btn small-btn" id="m-browse">${t("Browse .md…")}</button></div>
      <div class="mut small hint" style="margin:0 0 10px">${t("The .md with the instructions for the job. Edit them in the Subagents tab.")}</div>
      ${roles.length ? `<div class="rad-list">${roles.map((r) => `<button class="rad ${r.name === v.role ? "on" : ""}" data-role="${esc(r.name)}"><span class="rad-dot"></span>
        <span class="tg-text"><b>${esc(r.name)}</b><span class="mut small">${esc(r.description || "")}</span></span>
        <span class="mut small">${r.used_by.length ? esc(r.used_by.join(", ")) : ""}</span></button>`).join("")}</div>`
        : `<div class="empty-box">${t("No subagents yet. Browse a .md or create one in the Subagents tab.")}</div>`}</div>
      <div id="m-preview"></div>`,
    model: () => `${field(t("CLI"), `<div class="seg wide">${CLIS.map(([k, label]) => `<button data-cli="${k}" class="${v.provider === k ? "on" : ""}">${label}</button>`).join("")}</div>`)}
      ${field(t("Model"), `<input type="text" class="inp mono" data-k="model" list="m-models" value="${esc(v.model)}"><datalist id="m-models">${((f.suggested_models || {})[v.provider] || [])
        .map((x) => `<option value="${esc(x)}">`).join("")}</datalist>`, t("Pick a suggestion or type any model the CLI accepts."))}
      ${field(t("Maximum context window"), `<div class="range"><input type="range" data-k="context_window_max" min="20000" max="1000000" step="10000" value="${Number(v.context_window_max)}">
        <b class="mono" id="m-ctx">${Number(v.context_window_max).toLocaleString(lang === "en" ? "en-US" : lang)}</b></div>`, t("The session renews when it reaches the factory limit."))}`,
    tools: () => toolsGroup("skills", skills, t("Skills"), "skills") + toolsGroup("mcps", mcps.map((x) => ({ name: x.name, description: x.server.url || [x.server.command, ...(x.server.args || [])].join(" ") })), t("MCPs"), "mcps"),
    personality: () => field(t("Personality"), `<textarea class="inp" rows="10" data-k="personality" placeholder="${t("Tone: direct and friendly. Values: simplicity, tests first. Collaboration: asks the manager early.")}">${esc(v.personality || "")}</textarea>`,
      t("Tone, values, work style and how they collaborate.")),
    memory: () => ["AGENT.md", "MEMORY.md", "TASKS.md"].map((n) => `<div class="fld"><div class="lbl">${n}</div><pre class="md-box">${esc(full?.files?.[n] || "")}</pre></div>`).join(""),
  };
  const preview = async () => {
    const box = $("#m-preview");
    if (!box || !v.role) return;
    try { const r = await api("/roles/" + encodeURIComponent(v.role)); box.innerHTML = `<div class="lbl" style="margin-top:6px">${esc(v.role)}.md</div><div class="md-view">${markdown(r.text)}</div>`; }
    catch { box.innerHTML = ""; }
  };
  const show = (name) => {
    tab = name;
    panel.querySelectorAll("[data-tab]").forEach((b) => b.classList.toggle("on", b.dataset.tab === name));
    $("#m-body").innerHTML = views[name]();
    $("#m-body").querySelectorAll("[data-k]").forEach((el) => {
      el.oninput = el.onchange = () => {
        const k = el.dataset.k;
        v[k] = el.type === "checkbox" ? el.checked : el.type === "range" || el.type === "number" ? Number(el.value) : el.value;
        if (k === "name") $("#m-title").textContent = v.name || t("New member");
        if (k === "context_window_max") $("#m-ctx").textContent = Number(v[k]).toLocaleString(lang === "en" ? "en-US" : lang);
      };
    });
    $("#m-body").querySelectorAll(".tg").forEach((b) => (b.onclick = () => {
      const list = v[b.dataset.group];
      const i = list.indexOf(b.dataset.name);
      if (i < 0) list.push(b.dataset.name); else list.splice(i, 1);
      show("tools");
    }));
    $("#m-body").querySelectorAll("[data-role]").forEach((b) => (b.onclick = () => { v.role = b.dataset.role; show("subagent"); }));
    $("#m-body").querySelectorAll("[data-cli]").forEach((b) => (b.onclick = () => {
      v.provider = b.dataset.cli;
      const list = (f.suggested_models || {})[v.provider] || [];
      if (list.length && !list.includes(v.model)) v.model = list[0];
      show("model");
    }));
    $("#m-body").querySelectorAll("[data-go]").forEach((a) => (a.onclick = close));
    const browse = $("#m-browse");
    if (browse) browse.onclick = async () => {
      const [file] = await pickFiles(".md,text/markdown");
      if (!file) return;
      try {
        const made = await api("/roles/upload", { method: "POST", body: file });
        roles.push({ name: made.name, description: "", used_by: [] });
        v.role = made.name;
      } catch (e) { $("#m-error").textContent = e.message; return; }
      show("subagent");
    };
    if (name === "subagent") preview();
  };
  panel.querySelectorAll("[data-tab]").forEach((b) => (b.onclick = () => show(b.dataset.tab)));
  show(tabs.some(([k]) => k === tab) ? tab : "profile");

  $("#m-save").onclick = async () => {
    const missing = [["name", t("name")], ["title", t("title")], ["model", t("model")], ["role", t("subagent")]].filter(([k]) => !String(v[k] || "").trim()).map(([, n]) => n);
    if (missing.length) { $("#m-error").textContent = t("Fill in: {fields}", { fields: missing.join(", ") }); return; }
    const body = {
      name: v.name.trim(), title: v.title.trim(), provider: v.provider, model: v.model.trim(), role: v.role, manager: v.manager || null,
      skills: v.skills, mcps: v.mcps, context_window_max: Number(v.context_window_max), can_hire: !!v.can_hire,
      max_reports: Number(v.max_reports || 5), about: v.about || "", personality: v.personality || "",
    };
    try { await api(p ? "/agents/" + p.uuid : "/agents", { method: p ? "PATCH" : "POST", body }); }
    catch (e) { $("#m-error").textContent = e.message; return; }
    close();
    await reload();
    route();
  };
  if (p) $("#m-remove").onclick = async () => {
    if (!confirm(t("Remove {name} from the factory? The session, worktree and files go; the name stays in the history.", { name: p.name }))) return;
    try { await api("/agents/" + p.uuid, { method: "DELETE" }); }
    catch (e) { $("#m-error").textContent = e.message; return; }
    close();
    await reload();
    route();
  };
}
