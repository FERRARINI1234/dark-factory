// Files tab: the factory's folder tree (collapsible, filterable, lazy for deep folders) and a viewer for the files
// that can be read as text.
import { t } from "./i18n.js";
import { esc, markdown } from "./ui.js";

const ICONS = {
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  file: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>',
  doc: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
  data: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
  code: '<path d="M8 8l-4 4 4 4M16 8l4 4-4 4M14 4l-4 16"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M21 16l-5-5-8 8"/>',
  slides: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  chevron: '<path d="M9 6l6 6-6 6"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
  expand: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  collapse: '<path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/>',
};
const KIND_OF = {
  md: "doc", txt: "doc", json: "data", jsonl: "data", yaml: "data", yml: "data",
  py: "code", js: "code", ts: "code", sh: "code", toml: "code",
  png: "image", jpg: "image", jpeg: "image", gif: "image", svg: "image",
  pptx: "slides", potx: "slides", ppt: "slides",
};
const VIEWABLE = new Set(["md", "txt", "json", "jsonl", "yaml", "yml"]);

const svg = (name, cls = "") =>
  `<svg class="fx-ic ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;
const extension = (name) => (name.includes(".") ? name.split(".").pop().toLowerCase() : "");
const fileIcon = (name) => svg(KIND_OF[extension(name)] || "file", `fx-k-${KIND_OF[extension(name)] || "plain"}`);

function findNode(items, path) {
  for (const i of items) {
    if (i.path === path) return i;
    const inner = i.folder && i.children ? findNode(i.children, path) : null;
    if (inner) return inner;
  }
  return null;
}

function allFolders(items, out = []) {
  for (const i of items) if (i.folder) { out.push(i.path); if (i.children) allFolders(i.children, out); }
  return out;
}

export async function filesScreen({ app, api }) {
  const state = { tree: await api("/files?depth=4"), open: new Set(), selected: null, query: "" };
  app.innerHTML = `<h1>${t("Factory files")}</h1>
    <div class="mut">${t("Everything is .md in the factory's git (repo/, worktrees/ and .runtime/ stay out of version control).")}</div>
    <div class="fx">
      <aside class="fx-side">
        <div class="fx-tools">
          <label class="fx-search">${svg("search")}<input id="fx-q" type="search" autocomplete="off" placeholder="${t("Filter files")}" aria-label="${t("Filter files")}"></label>
          <button class="fx-tool" id="fx-expand" title="${t("Expand all")}" aria-label="${t("Expand all")}">${svg("expand")}</button>
          <button class="fx-tool" id="fx-collapse" title="${t("Collapse all")}" aria-label="${t("Collapse all")}">${svg("collapse")}</button>
        </div>
        <div class="fx-tree" id="fx-tree" role="tree"></div>
      </aside>
      <section class="fx-view">
        <div class="fx-bar"><div class="fx-crumbs" id="fx-crumbs"></div></div>
        <div class="fx-body" id="fx-body"></div>
      </section>
    </div>`;
  const tree = app.querySelector("#fx-tree");
  const body = app.querySelector("#fx-body");
  const crumbs = app.querySelector("#fx-crumbs");

  const branch = (items, q) => items.map((i) => {
    if (!i.folder) {
      if (q && !i.name.toLowerCase().includes(q)) return "";
      const on = state.selected === i.path;
      return `<li role="none"><button class="fx-row fx-file${on ? " is-on" : ""}" role="treeitem" aria-selected="${on}" data-file="${esc(i.path)}" title="${esc(i.path)}">${fileIcon(i.name)}<span class="fx-name">${esc(i.name)}</span></button></li>`;
    }
    const selfMatch = !q || i.name.toLowerCase().includes(q);
    const open = !!q || state.open.has(i.path);
    const inner = open && i.children ? branch(i.children, selfMatch ? "" : q) : "";
    if (q && !selfMatch && !inner) return "";
    const count = i.children ? `<span class="fx-count">${i.children.length}</span>` : "";
    return `<li role="none"><button class="fx-row fx-dir" role="treeitem" aria-expanded="${open}" data-dir="${esc(i.path)}">${svg("chevron", "fx-chev")}${svg("folder", "fx-k-folder")}<span class="fx-name">${esc(i.label || i.name)}</span>${count}</button>${open ? `<ul role="group">${inner}</ul>` : ""}</li>`;
  }).join("");

  const draw = () => {
    const q = state.query.trim().toLowerCase();
    const html = branch(state.tree, q);
    tree.innerHTML = html ? `<ul role="group">${html}</ul>` : `<p class="fx-none">${t("Nothing matches the filter.")}</p>`;
  };

  const empty = (text, icon = "file") => `<div class="fx-empty">${svg(icon)}<span>${text}</span></div>`;

  const show = async (path) => {
    const parts = path.split("/");
    crumbs.innerHTML = parts.map((p, i) => (i === parts.length - 1 ? `<b>${esc(p)}</b>` : `<span>${esc(p)}</span>`)).join('<span class="fx-sep">/</span>');
    const ext = extension(path);
    if (!VIEWABLE.has(ext)) { body.innerHTML = empty(t("This file type has no preview here.")); return; }
    body.innerHTML = empty(t("Loading..."));
    try {
      const { content } = await api("/file?path=" + encodeURIComponent(path));
      if (state.selected !== path) return;
      body.innerHTML = ext === "md" ? `<article class="md-view fx-doc">${markdown(content)}</article>` : `<pre class="fx-code">${esc(content)}</pre>`;
    } catch (e) {
      body.innerHTML = empty(esc(e.message));
    }
  };

  const toggle = async (path) => {
    if (state.open.has(path)) { state.open.delete(path); draw(); return; }
    state.open.add(path);
    const node = findNode(state.tree, path);
    if (node && !node.children) {
      // Folders below the depth of the first request are read when they are opened.
      node.children = await api(`/files?path=${encodeURIComponent(path)}&depth=3`);
    }
    draw();
  };

  tree.addEventListener("click", (ev) => {
    const dir = ev.target.closest("[data-dir]");
    if (dir) { toggle(dir.dataset.dir); return; }
    const file = ev.target.closest("[data-file]");
    if (file) { state.selected = file.dataset.file; draw(); show(state.selected); }
  });
  app.querySelector("#fx-q").addEventListener("input", (ev) => { state.query = ev.target.value; draw(); });
  app.querySelector("#fx-expand").addEventListener("click", () => { allFolders(state.tree).forEach((p) => state.open.add(p)); draw(); });
  app.querySelector("#fx-collapse").addEventListener("click", () => { state.open.clear(); draw(); });

  draw();
  body.innerHTML = empty(t("Pick a file to read it."));
}
