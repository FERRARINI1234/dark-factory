// The dialog that creates a board item (a card or an epic). Opened from the board's "+ New item" button.
import { t } from "./i18n.js";
import { esc, modal } from "./ui.js";

const STATUSES = ["todo", "doing", "blocked", "done"];
const statusLabel = (status) => ({ todo: t("To do"), doing: t("In progress"), blocked: t("Blocked"), done: t("Done") })[status];
const STATUS_DOT = { todo: "#908f8d", doing: "#4a9eff", blocked: "#e5484d", done: "#3fb950" };

// epics: the board's epics ({task, title}); people: the factory's active agents ({uuid, name}).
export function openItemDialog({ api, epics, people, onSaved }) {
  const s = { kind: "card", status: "todo", epic: "", assignee: "", title: "", body: "", menu: "" };
  const m = modal("", 560);
  const dlg = m.el.querySelector(".dlg");
  const menus = {
    epic: [{ value: "", label: t("No epic") }, ...epics.map((e) => ({ value: e.task, label: `${e.task} · ${e.title}` }))],
    assignee: [{ value: "", label: t("unassigned") }, ...people.map((p) => ({ value: p.uuid, label: p.name }))],
  };
  const labelOf = (key) => menus[key].find((o) => o.value === s[key])?.label || menus[key][0].label;

  const picker = (key, caption) => `<div class="bi-pickwrap">
      <div class="lbl">${caption}</div>
      <button type="button" class="bi-pick" data-pick="${key}" aria-expanded="${s.menu === key}">
        <span>${esc(labelOf(key))}</span><span class="bi-chev">${s.menu === key ? "▴" : "▾"}</span>
      </button>
      ${s.menu === key ? `<div class="bi-menu">${menus[key].map((o) => `<button type="button" class="bi-opt${o.value === s[key] ? " on" : ""}" data-set="${key}" data-value="${esc(o.value)}">${esc(o.label)}</button>`).join("")}</div>` : ""}
    </div>`;

  const view = () => `
    <div class="bi-title">${t("New item")}</div>
    <div class="bi-seg">${[["card", t("Card")], ["epic", t("Epic")]].map(([v, l]) => `<button type="button" data-kind="${v}" class="${s.kind === v ? "on" : ""}">${l}</button>`).join("")}</div>
    <div class="fld"><div class="lbl">${t("Title")}</div>
      <input class="inp bi-input" id="bi-title" value="${esc(s.title)}" placeholder="${esc(s.kind === "card" ? t("What needs to be done?") : t("Epic name"))}"></div>
    <div class="fld"><div class="lbl">${t("Description")} <span class="bi-opt-label">${t("optional")}</span></div>
      <textarea class="inp" id="bi-body" rows="3" placeholder="${esc(s.kind === "card" ? t("What has to be done and how to know it is finished") : t("The goal of the epic and what it groups"))}">${esc(s.body)}</textarea></div>
    <div class="fld"><div class="lbl">${t("Status")}</div>
      <div class="bi-chips">${STATUSES.map((st) => `<button type="button" data-status="${st}" class="${s.status === st ? "on" : ""}"><i style="background:${STATUS_DOT[st]}"></i>${statusLabel(st)}</button>`).join("")}</div></div>
    <div class="bi-row">
      ${s.kind === "card" ? picker("epic", t("Epic")) : ""}
      ${picker("assignee", t("Assignee"))}
    </div>
    <div class="st err" id="dlg-error"></div>
    <div class="dlg-foot"><button class="btn" id="bi-cancel">${t("Cancel")}</button><button class="btn pri" id="bi-save">${t("Add")}</button></div>`;

  const paint = () => {
    dlg.innerHTML = view();
    dlg.querySelectorAll("[data-kind]").forEach((b) => (b.onclick = () => { s.kind = b.dataset.kind; s.menu = ""; paint(); }));
    dlg.querySelectorAll("[data-status]").forEach((b) => (b.onclick = () => { s.status = b.dataset.status; paint(); }));
    dlg.querySelectorAll("[data-pick]").forEach((b) => (b.onclick = () => { s.menu = s.menu === b.dataset.pick ? "" : b.dataset.pick; paint(); }));
    dlg.querySelectorAll("[data-set]").forEach((b) => (b.onclick = () => { s[b.dataset.set] = b.dataset.value; s.menu = ""; paint(); }));
    const title = dlg.querySelector("#bi-title");
    title.oninput = () => (s.title = title.value);
    title.onkeydown = (e) => { if (e.key === "Enter") save(); };
    dlg.querySelector("#bi-body").oninput = (e) => (s.body = e.target.value);
    dlg.querySelector("#bi-cancel").onclick = m.close;
    dlg.querySelector("#bi-save").onclick = save;
  };

  const save = async () => {
    if (!s.title.trim()) return m.error(t("a board item needs a title"));
    try {
      await api("/board/items", {
        method: "POST",
        body: { kind: s.kind, title: s.title.trim(), body: s.body, status: s.status, epic: s.kind === "card" ? s.epic : "", assignee: s.assignee },
      });
      m.close();
      onSaved();
    } catch (err) {
      m.error(err.message);
    }
  };

  paint();
  dlg.querySelector("#bi-title").focus();
}
