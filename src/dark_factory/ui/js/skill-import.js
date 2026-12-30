// Importing a skill as a whole folder: look first (every file can be read), then import and give it to members.
import { t } from "./i18n.js";
import { esc, modal } from "./ui.js";

const kb = (bytes) => t("{n} KB", { n: (bytes / 1024).toFixed(bytes < 10240 ? 1 : 0) });

export async function skillImportScreen(ctx) {
  const { app, api, state } = ctx;
  app.innerHTML = `<div class="imp">
    <div class="ph"><div><h2>${t("Import skill")}</h2><p>${t("The whole folder comes along: instructions, references and scripts.")}</p></div>
      <div class="r"><a class="btn" href="#/skills">${t("Cancel")}</a></div></div>
    <form class="imp-src" id="i-form"><input type="text" class="inp" id="i-source" aria-label="${t("Skill address")}" placeholder="https://github.com/owner/repo/tree/main/folder" required><button class="btn" id="i-look">${t("Look")}</button></form>
    <p class="mut small">${t("A GitHub address or a folder of this computer. Nothing is executed by importing.")}</p>
    <div id="i-error" class="imp-warn" role="alert" hidden></div>
    <div id="i-result"></div></div>`;
  const $ = (sel) => app.querySelector(sel);
  const fail = (message) => { $("#i-error").hidden = !message; $("#i-error").textContent = message; };
  $("#i-form").onsubmit = async (ev) => {
    ev.preventDefault();
    const source = $("#i-source").value;
    fail("");
    $("#i-result").innerHTML = "";
    $("#i-look").disabled = true;
    try { show(source, await api("/skills/preview", { method: "POST", body: { source } })); }
    catch (e) { fail(e.message); }
    finally { $("#i-look").disabled = false; }
  };

  function show(source, seen) {
    const size = (files) => files.reduce((sum, f) => sum + f.size, 0);
    const main = seen.files.find((f) => f.path === "SKILL.md");
    const scripts = seen.files.filter((f) => f.script);
    const head = new TextEncoder().encode(seen.name + seen.description).length;
    const people = state.agents.filter((a) => a.active !== false);
    $("#i-result").innerHTML = `<div class="imp-cols">
      <div class="imp-col">
        <div class="card imp-card"><h3>${esc(seen.name)} · ${t("{n} files", { n: seen.files.length })} · ${kb(size(seen.files))}</h3>
          ${seen.files.map((f, i) => `<button class="imp-file" data-file="${i}"><code>${esc(f.path)}</code>
            <span class="${f.script ? "imp-script" : "mut"}">${f.path === "SKILL.md" ? t("instructions") : f.script ? t("executable code") : t("read on demand")}</span><span class="mut">${kb(f.size)}</span></button>`).join("")}</div>
        ${scripts.length ? `<div class="imp-warn"><b>${t("It brings scripts.")}</b> ${esc(t("Read them before importing: {files}", { files: scripts.map((f) => f.path).join(", ") }))}</div>` : ""}
      </div>
      <div class="imp-col">
        <div class="card imp-card"><h3>${t("What it takes from a member")}</h3>
          <div class="imp-size"><b>${seen.description ? t("In the prompt, on every wake") : t("In the prompt, whole (it has no description)")}</b><span>${kb(seen.description ? head : main.size)}</span></div>
          <div class="imp-size mut"><span>${t("Stays in the folder, opened when needed")}</span><span>${kb(size(seen.files) - (seen.description ? 0 : main.size))}</span></div></div>
        <div class="card imp-card"><h3>${t("Who will use it")}</h3>
          ${people.map((a) => `<label class="imp-who"><input type="checkbox" value="${esc(a.uuid)}"><b>${esc(a.name)}</b><span class="mut">${esc(a.title || "")}</span></label>`).join("")}</div>
      </div></div>
      <p class="mut small">${esc(t("Version {version}. It only changes if you delete it and import again.", { version: seen.version.slice(0, 12) }))}</p>
      <div class="dlg-foot">${seen.exists ? `<span class="mut">${t("There is already a skill with this name.")}</span>` : ""}<button class="btn pri" id="i-import" ${seen.exists ? "disabled" : ""}>${t("Import")}</button></div>`;
    app.querySelectorAll("[data-file]").forEach((b) => (b.onclick = () => {
      const f = seen.files[Number(b.dataset.file)];
      const m = modal(`<h2>${esc(f.path)}</h2><pre class="imp-text">${esc(f.text ?? t("Not a text file."))}</pre>
        <div class="dlg-foot"><button class="btn" id="i-close">${t("Close")}</button></div>`, 820);
      m.el.querySelector("#i-close").onclick = m.close;
    }));
    $("#i-import").onclick = async () => {
      const agents = [...app.querySelectorAll(".imp-who input:checked")].map((c) => c.value);
      $("#i-import").disabled = true;
      try { await api("/skills/import", { method: "POST", body: { source, version: seen.version, agents } }); }
      catch (e) { fail(e.message); $("#i-import").disabled = false; return; }
      location.hash = "#/skills";
    };
  }
}
