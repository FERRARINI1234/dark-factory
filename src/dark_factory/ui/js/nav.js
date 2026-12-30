// The side menu: seven places, each with the screens that belong to it, the team at a glance and the factory's state.
import { t } from "./i18n.js";
import { avatar, colorOf, esc } from "./ui.js";

const icon = (paths, size = 19) => `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${paths}</svg>`;
const ICONS = {
  inbox: '<path d="M3 13h5l1.5 3h5L16 13h5"/><path d="M5 5h14l2 8v6H3v-6z"/>',
  chat: '<path d="M4 5h16v11H8l-4 4z"/>',
  specs: '<path d="M6 3h9l4 4v14H6z"/><path d="M9 12h6M9 16h6"/>',
  board: '<path d="M4 4h4v16H4zM10 4h4v11h-4zM16 4h4v8h-4z"/>',
  team: '<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6 7-6s7 2 7 6M17 4a4 4 0 0 1 0 8M22 21c0-3-1-5-4-6"/>',
  factory: '<path d="M3 21V10l6 4v-4l6 4V4h4v17z"/>',
  files: '<path d="M3 6h6l2 2h10v11H3z"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  collapse: '<path d="M15 6l-6 6 6 6"/>',
};

// Each place opens on its first screen; the others are tabs above it.
const places = () => [
  { id: "inbox", label: t("Needs you"), screens: [["inbox", t("Needs you")]] },
  { id: "chat", label: t("Chat"), screens: [["home", t("Chat")]] },
  { id: "specs", label: t("Specs"), screens: [["specs", t("Specs")]] },
  { id: "board", label: t("Board"), screens: [["board", t("Board")]] },
  { id: "team", label: t("Team"), screens: [["team", t("Members")], ["runs", t("Hierarchy")], ["roles", t("Subagents")], ["skills", t("Skills")], ["mcps", t("MCPs")]] },
  { id: "factory", label: t("Factory"), screens: [["factory", t("Overview")], ["metrics", t("Metrics")], ["report", t("Report")]] },
  { id: "files", label: t("Files"), screens: [["files", t("Files")], ["knowledge", t("Knowledge")]] },
];

const SHOWN_AGENTS = 5;
const ORDER = { stuck: 0, working: 1, resuming: 2, alerted: 2 };
const $ = (sel) => document.querySelector(sel);

export function drawNav(route, waiting) {
  const all = places();
  if (route === "skill-import") route = "skills"; // a step of the Skills tab
  const current = all.find((p) => p.screens.some(([name]) => name === route)) || all[1];
  $("#nav").innerHTML = all.map((p) => `<a href="#/${p.screens[0][0]}" class="${p === current ? "on" : ""}" data-label="${esc(p.label)}" aria-label="${esc(p.label)}" ${p === current ? 'aria-current="page"' : ""}>
    ${icon(ICONS[p.id])}<span>${esc(p.label)}</span>${p.id === "inbox" && waiting ? `<em class="side-count">${waiting}</em>` : ""}</a>`).join("");
  $("#tabs").innerHTML = current.screens.length < 2 ? "" : current.screens.map(([name, label]) =>
    `<a href="#/${name}" class="${name === route ? "on" : ""}">${esc(label)}</a>`).join("");
}

export function drawAgents({ agents, supervisor, statusLabel, open }) {
  const active = agents.filter((a) => a.active !== false);
  const status = (a) => a.state?.status || "idle";
  const shown = [...active].sort((a, b) => (ORDER[status(a)] ?? 3) - (ORDER[status(b)] ?? 3)).slice(0, SHOWN_AGENTS);
  const box = $("#side-agents");
  box.innerHTML = `<div class="side-list">` + shown.map((a) => {
    const what = status(a) === "idle" && a.uuid === supervisor ? t("supervisor") : statusLabel(status(a));
    return `<button data-agent="${esc(a.uuid)}" data-label="${esc(a.name)}" aria-label="${esc(a.name + ", " + what)}">
      <span class="side-face ${esc(status(a))}">${avatar(a.name, colorOf(agents, a.uuid), 32)}</span><span class="side-who">${esc(a.name)}</span><small>${esc(what)}</small></button>`;
  }).join("") + `</div><a href="#/team" class="side-all">${t("Whole team")}</a>`;
  box.querySelectorAll("[data-agent]").forEach((b) => (b.onclick = () => open(b.dataset.agent)));
}

// Collapsing is remembered in this browser; on a narrow screen the menu is a drawer over the page.
export function setupNav() {
  const KEY = "dark-factory-menu";
  const drawer = (open) => {
    document.body.classList.toggle("menu-open", open);
    $("#scrim").hidden = !open;
    $("#bt-menu").setAttribute("aria-expanded", String(open));
  };
  $("#side-logo").innerHTML = icon(ICONS.factory, 20);
  $("#bt-menu").innerHTML = icon(ICONS.menu, 20);
  $("#bt-collapse").innerHTML = icon(ICONS.collapse, 16);
  document.body.classList.toggle("rail", localStorage.getItem(KEY) === "collapsed");
  $("#bt-collapse").onclick = () => {
    if (matchMedia("(max-width: 860px)").matches) return drawer(false);
    localStorage.setItem(KEY, document.body.classList.toggle("rail") ? "collapsed" : "open");
    dispatchEvent(new Event("resize"));
  };
  $("#bt-menu").onclick = () => drawer(true);
  $("#scrim").onclick = () => drawer(false);
  $("#side").addEventListener("click", (ev) => { if (ev.target.closest("a, [data-agent]")) drawer(false); });
  document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") drawer(false); });
}
