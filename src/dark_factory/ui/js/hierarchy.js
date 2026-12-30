// Hierarchy tab: who reports to whom and what each member is doing now, on a canvas with zoom and pan. The live
// trace sits below, collapsed until the owner wants to read it.
import { t, lang } from "./i18n.js";
import { avatar, colorOf, esc, fill, SUB_ICON } from "./ui.js";

const STATUS = { working: ["g", "working"], stuck: ["r", "stuck"], idle: ["", "idle"], closed: ["", "idle"] };

export async function hierarchyScreen(ctx) {
  const { app, api, state, openAgent, statusLabel, reload } = ctx;
  const num = (v) => Number(v || 0).toLocaleString(lang === "en" ? "en-US" : lang);
  const view = { x: 0, y: 0, z: 1 };
  let seen = state.feed.length;
  let traceOpen = localStorage.getItem("df-trace-open") === "1";
  let current = {};

  app.innerHTML = `<div class="page-fill hier">
    <div class="ph"><div><h2>${t("Factory hierarchy")}</h2><p>${t("Who reports to whom and what each member is doing now. Click a member to open their chat and memory.")}</p></div>
      <div class="r"><button class="btn" id="h-fit">⤢ ${t("Fit to screen")}</button></div></div>
    <div class="h-canvas" id="h-canvas">
      <div class="h-zoom"><button id="h-in" aria-label="${t("Zoom in")}">+</button><span id="h-pct"></span><button id="h-out" aria-label="${t("Zoom out")}">−</button></div>
      <div class="h-world" id="h-world"></div>
      <div class="hc-legend"><span><i class="dot"></i> ${t("working")}</span><span><i class="dot idle"></i> ${t("idle")}</span><span><i class="dot err"></i> ${t("stuck")}</span>
        <span class="mut">· ${t("Ctrl + wheel zooms · drag to move")}</span></div>
    </div>
    <div class="h-trace card"><button class="h-trace-bar" id="h-trace-bar" aria-expanded="false"></button><div class="h-trace-list" id="h-trace-list" hidden></div></div>
  </div>`;
  const root = app.querySelector(".hier");
  const canvas = app.querySelector("#h-canvas");
  const world = app.querySelector("#h-world");
  fill(root);

  const apply = () => {
    world.style.transform = `translate(${view.x}px, ${view.y}px) scale(${view.z})`;
    app.querySelector("#h-pct").textContent = Math.round(view.z * 100) + "%";
  };
  const zoomAt = (factor, cx = canvas.clientWidth / 2, cy = canvas.clientHeight / 2) => {
    const z = Math.min(2, Math.max(0.3, view.z * factor));
    view.x = cx - ((cx - view.x) * z) / view.z;
    view.y = cy - ((cy - view.y) * z) / view.z;
    view.z = z;
    apply();
  };
  const fit = () => {
    const w = world.scrollWidth, h = world.scrollHeight;
    view.z = Math.min(1, (canvas.clientWidth - 60) / Math.max(w, 1), (canvas.clientHeight - 80) / Math.max(h, 1));
    view.x = (canvas.clientWidth - w * view.z) / 2;
    view.y = 30;
    apply();
  };

  const card = (p) => {
    const e = p.state || {};
    const [cls, word] = STATUS[e.status] || STATUS.idle;
    const pct = Math.min(100, Math.round((100 * (e.context || 0)) / (p.context_window_max || 1)));
    return `<button class="h-node ${e.status === "working" ? "live" : ""} ${e.status === "stuck" ? "stuck" : ""} ${p.active === false ? "off" : ""}" data-p="${esc(p.uuid)}">
      <div class="h-row">${avatar(p.name, colorOf(state.agents, p.uuid))}<div class="h-who"><b>${esc(p.name)}</b><span class="mut small">${esc(p.title)}</span></div>
        <span class="pill ${cls}">${e.status === "working" ? '<i class="dot"></i>' : ""}${esc(statusLabel(e.status) || t(word))}</span></div>
      <div class="h-task">${esc(current[p.uuid] || t("no task"))}</div>
      <div class="h-bar"><i class="${pct >= 80 ? "hi" : ""}" style="width:${pct}%"></i></div>
      <div class="h-row mut small"><span>${t("context {pct}%", { pct })} · ${num(e.context)}</span><span class="mono">US$ ${Number(e.cost_usd || 0).toFixed(2)}</span></div>
      <div class="h-tags"><span class="pill o">${SUB_ICON} ${esc(p.role)}</span><span class="pill mono">${esc(p.provider)} · ${esc(p.model)}</span>
        ${p.uuid === state.factory.supervisor ? `<span class="pill">${t("supervisor")}</span>` : ""}</div></button>`;
  };
  const drawTree = () => {
    const ids = new Set(state.agents.map((a) => a.uuid));
    const roots = state.agents.filter((p) => !p.manager || !ids.has(p.manager));
    const branch = (p) => {
      const reports = state.agents.filter((x) => x.manager === p.uuid);
      return `<li>${card(p)}${reports.length ? `<ul>${reports.map(branch).join("")}</ul>` : ""}</li>`;
    };
    world.innerHTML = roots.length ? `<div class="h-tree"><ul>${roots.map(branch).join("")}</ul></div>`
      : `<div class="empty">${t("No members yet. Add the first one in the Team tab.")}</div>`;
    world.querySelectorAll(".h-node").forEach((n) => (n.onclick = () => { if (!dragged) openAgent(n.dataset.p); }));
  };

  const traceRow = (f) => `<div class="h-ev"><span class="mono mut">${esc((f.at || "").slice(11, 16))}</span><b>${esc(ctx.nameOf(f.agent))}</b>
    <span class="${f.text.startsWith("→") ? "mono" : ""}">${esc(f.text)}</span></div>`;
  const drawTrace = () => {
    const fresh = state.feed.length - seen;
    const last = state.feed[state.feed.length - 1];
    app.querySelector("#h-trace-bar").setAttribute("aria-expanded", String(traceOpen));
    app.querySelector("#h-trace-bar").innerHTML = `<b>${t("Live trace")}</b>
      ${fresh > 0 && !traceOpen ? `<span class="pill g"><i class="dot"></i>${t("{n} new", { n: fresh })}</span>` : ""}
      <span class="mut small ellipsis" style="flex:1;text-align:left">${last ? esc(ctx.nameOf(last.agent) + " · " + last.text) : esc(t("Nothing yet."))}</span>
      <span class="mut small">${traceOpen ? t("Collapse ▴") : t("See the conversations ▾")}</span>`;
    const list = app.querySelector("#h-trace-list");
    list.hidden = !traceOpen;
    if (traceOpen) {
      seen = state.feed.length;
      list.innerHTML = state.feed.slice(-200).reverse().map(traceRow).join("") || `<div class="empty">${t("Nothing yet.")}</div>`;
    }
  };
  app.querySelector("#h-trace-bar").onclick = () => {
    traceOpen = !traceOpen;
    localStorage.setItem("df-trace-open", traceOpen ? "1" : "0");
    drawTrace();
  };

  // zoom: buttons and Ctrl + wheel; pan: drag the background or scroll
  app.querySelector("#h-in").onclick = () => zoomAt(1.2);
  app.querySelector("#h-out").onclick = () => zoomAt(1 / 1.2);
  app.querySelector("#h-fit").onclick = fit;
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const r = canvas.getBoundingClientRect();
    if (e.ctrlKey || e.metaKey) zoomAt(e.deltaY > 0 ? 1 / 1.1 : 1.1, e.clientX - r.left, e.clientY - r.top);
    else { view.x -= e.deltaX; view.y -= e.deltaY; apply(); }
  }, { passive: false });
  let drag = null;
  let dragged = false;
  canvas.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".h-zoom")) return;
    drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y };
    dragged = false;
  });
  const onMove = (e) => {
    if (!root.isConnected) { removeEventListener("pointermove", onMove); removeEventListener("pointerup", onUp); return; }
    if (!drag) return;
    if (Math.abs(e.clientX - drag.x) + Math.abs(e.clientY - drag.y) > 4) { dragged = true; canvas.classList.add("dragging"); }
    view.x = drag.vx + e.clientX - drag.x;
    view.y = drag.vy + e.clientY - drag.y;
    apply();
  };
  const onUp = () => { drag = null; canvas.classList.remove("dragging"); setTimeout(() => (dragged = false)); };
  addEventListener("pointermove", onMove);
  addEventListener("pointerup", onUp);

  const loadTasks = async () => {
    const specs = await api("/specs");
    current = {};
    specs.forEach((s) => s.tasks.filter((x) => x.status === "doing" && x.assignee).forEach((x) => (current[x.assignee] = `${s.id}/${x.id} ${x.title}`)));
  };
  let pending = null;
  state.onEvent = (kind, d) => {
    if (kind === "trace") drawTrace();
    if (kind === "agent" && d.agent && d.status) {
      const a = state.agents.find((x) => x.uuid === d.agent);
      if (a) { a.state = { ...(a.state || {}), status: d.status }; drawTree(); }
    }
    if (["agent", "task", "spec"].includes(kind)) {
      clearTimeout(pending);
      pending = setTimeout(async () => { if (!root.isConnected) return; await reload(); await loadTasks(); drawTree(); }, 600);
    }
  };

  await loadTasks();
  drawTree();
  drawTrace();
  fit();
}
