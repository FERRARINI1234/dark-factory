// "Needs you": everything stopped waiting for the owner, decisions first, with the action beside each one.
import { t } from "./i18n.js";
import { avatar, colorOf, esc } from "./ui.js";

const PROBLEMS = ["spec_budget", "blocked_task", "stuck", "paused", "budget"];

function describe(item) {
  switch (item.kind) {
    case "question": return { tag: t("Question"), title: item.title };
    case "draft": return { tag: t("Draft to start"), title: `${item.spec}: ${item.title}` };
    case "approval": return { tag: t("Approve merge"), title: `${item.spec}: ${item.title}` };
    case "host_merge": return { tag: t("Merge on the host"), title: `${item.spec}: ${item.title}` };
    case "spec_budget": return { tag: t("Blocked by the budget"), title: `${item.spec}: ${item.title}` };
    case "blocked_task": return { tag: t("Blocked task"), title: `${item.spec}: ${item.title}` };
    case "stuck": return { tag: t("Stuck agent"), title: t("{name} is stuck", { name: item.agent_name }) };
    case "paused": return { tag: t("Factory paused"), title: t("No agent is woken up until you resume") };
    default: return { tag: t("Budget"), title: t("{cost} of {budget} used", { cost: "US$ " + item.cost_usd.toFixed(2), budget: "US$ " + item.budget_usd.toFixed(2) }) };
  }
}

const button = (label, action, primary = false) => `<button class="btn ${primary ? "pri" : ""}" data-action="${action}">${esc(label)}</button>`;
const link = (label, href) => `<a class="btn" href="${href}">${esc(label)}</a>`;
const history = (item) => link(t("History"), `#/specs/${encodeURIComponent(item.spec)}/history`);

function actions(item) {
  switch (item.kind) {
    case "question": return link(t("Answer"), "#/home");
    case "draft": return button(t("Start"), "start", true) + button(t("Ask for changes"), "changes") + link(t("Read"), "#/home");
    case "approval": return button(t("Approve merge"), "approve", true) + button(t("Reject"), "reject") + history(item);
    case "host_merge": return history(item);
    case "spec_budget": return button(t("Raise budget"), "raise", true) + history(item);
    case "blocked_task": return history(item);
    case "stuck": return button(t("Resume"), "resume", true) + link(t("Open chat"), `#/chat/${item.agent}`);
    case "paused": return button(t("Resume the factory"), "unpause", true);
    default: return link(t("See spending"), "#/metrics");
  }
}

// Returns the request an action makes, or null when the owner gives up on the prompt.
function request(item, action) {
  const spec = encodeURIComponent(item.spec || "");
  if (action === "start") return [`/specs/${spec}/draft`, { start: true }];
  if (action === "approve") return [`/specs/${spec}/approval`, { approve: true }];
  if (action === "resume") return [`/agents/${item.agent}/resume`];
  if (action === "unpause") return ["/resume"];
  if (action === "changes") {
    const changes = prompt(t("What should change in the draft?"));
    return changes?.trim() ? [`/specs/${spec}/draft`, { start: false, changes }] : null;
  }
  if (action === "reject") {
    const reasons = prompt(t("Reasons for rejecting (one per line; each becomes a task):"));
    return reasons?.trim() ? [`/specs/${spec}/approval`, { approve: false, reasons: reasons.split("\n") }] : null;
  }
  const amount = Number(prompt(t("How much to add to this spec's budget (US$)?"), "5"));
  return amount > 0 ? [`/specs/${spec}/raise-budget`, { more_usd: amount }] : null;
}

export async function inboxScreen({ app, api, state, redraw }) {
  const items = await api("/inbox");
  const groups = [[t("Waiting for your decision"), items.filter((i) => !PROBLEMS.includes(i.kind))], [t("Problems"), items.filter((i) => PROBLEMS.includes(i.kind))]];
  const row = (item) => {
    const { tag, title } = describe(item);
    const who = item.agent_name ? avatar(item.agent_name, colorOf(state.agents, item.agent), 36) : avatar("DF", "#b39b89", 36);
    const detail = [item.agent_name, item.kind === "question" ? item.spec : null, item.detail].filter(Boolean).join(" · ");
    return `<div class="in-row" data-id="${esc(item.id)}">${who}<div class="in-body"><div class="in-text">
      <span class="in-tag ${PROBLEMS.includes(item.kind) ? "bad" : ""}">${esc(tag)}</span><b>${esc(title)}</b>${detail ? `<span class="mut">${esc(detail)}</span>` : ""}</div>
      <div class="in-actions">${actions(item)}</div></div></div>`;
  };
  app.innerHTML = `<h1>${t("Needs you")}</h1><div class="mut">${t("What is stopped waiting for a decision of yours. The factory handles the rest by itself.")}</div>
    ${items.length ? groups.filter(([, list]) => list.length).map(([label, list]) => `<h2 class="in-group">${esc(label)}</h2><div class="in-list">${list.map(row).join("")}</div>`).join("")
      : `<div class="empty">${t("Nothing is waiting for you.")}</div>`}`;
  app.querySelectorAll("[data-action]").forEach((b) => (b.onclick = async () => {
    const item = items.find((i) => i.id === b.closest("[data-id]").dataset.id);
    const call = request(item, b.dataset.action);
    if (!call) return;
    b.disabled = true;
    try { await api(call[0], { method: "POST", body: call[1] }); }
    catch (e) { alert(e.message); }
    redraw();
  }));
}
