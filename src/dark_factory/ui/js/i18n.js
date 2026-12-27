// The panel's language: English is the base; another language is a catalog that maps the English text to its
// translation (the same catalog the terminal uses). The choice is kept in this browser.
const KEY = "dark-factory-language";
let words = {};
export let lang = "en";
export let languages = ["en"];

export function t(text, values = {}) {
  const out = words[text] ?? text;
  return out.replace(/\{(\w+)\}/g, (all, name) => (name in values ? String(values[name]) : all));
}

export async function loadLanguage() {
  const info = await fetch("/api/i18n").then((r) => r.json()).catch(() => ({ languages: ["en"], default: "en" }));
  languages = info.languages;
  const chosen = localStorage.getItem(KEY);
  lang = languages.includes(chosen) ? chosen : info.default;
  words = lang === "en" ? {} : await fetch("/api/i18n/" + lang).then((r) => r.json()).catch(() => ({}));
  document.documentElement.lang = lang;
  translatePage();
}

export function chooseLanguage(code) {
  localStorage.setItem(KEY, code);
  location.reload();
}

// Static text of index.html: data-t="English text" on the element, data-t-title for its title attribute.
export function translatePage(root = document) {
  root.querySelectorAll("[data-t]").forEach((el) => (el.textContent = t(el.dataset.t)));
  root.querySelectorAll("[data-t-title]").forEach((el) => (el.title = t(el.dataset.tTitle)));
}
