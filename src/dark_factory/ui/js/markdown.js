// Markdown for what the agents write: headings, paragraphs, bold and italics, code, links, lists (nested by
// indentation), block quotes, rules, tables and front matter. Everything is escaped first, so the output is safe to
// put in innerHTML; links only take http(s) and in-page addresses.
const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escape = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ESC[c]);

const FENCE = /^\s*```/;
const HEADING = /^(#{1,6})\s+(.*)$/;
const RULE = /^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/;
const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)$/;
const QUOTE = /^\s*>\s?/;
const TABLE_RULE = /^\s*\|?\s*:?-{2,}:?\s*(?:\|\s*:?-{2,}:?\s*)*\|?\s*$/;

function inline(src, options) {
  const codes = [];
  let s = String(src).replace(/`([^`\n]+)`/g, (_, code) => {
    codes.push(`<code>${escape(code)}</code>`);
    return `\u0000${codes.length - 1}\u0000`;
  });
  s = escape(s)
    .replace(/\[([^\]\n]+)\]\((https?:\/\/[^\s)]+|#[^\s)]*)\)/g, (_, label, url) => `<a href="${url}" target="_blank" rel="noopener">${label}</a>`)
    .replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>")
    .replace(/(^|[^\w*])\*([^*\n]+)\*(?!\w)/g, "$1<i>$2</i>")
    .replace(/(^|[^\w])_([^_\n]+)_(?!\w)/g, "$1<i>$2</i>");
  if (options.mentions) s = s.replace(/(^|\s)@([\w-]+)/g, '$1<b class="c-at">@$2</b>');
  return s.replace(/\u0000(\d+)\u0000/g, (_, i) => codes[Number(i)]);
}

const splitRow = (line) => line.trim().replace(/^\|/, "").replace(/\|$/, "").split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, "|"));

function table(lines, i, options) {
  const head = splitRow(lines[i]);
  const align = splitRow(lines[i + 1]).map((c) => (c.startsWith(":") && c.endsWith(":") ? "center" : c.endsWith(":") ? "right" : "left"));
  const cell = (tag, text, k) => `<${tag} style="text-align:${align[k] || "left"}">${inline(text, options)}</${tag}>`;
  let html = `<table class="md-table"><thead><tr>${head.map((c, k) => cell("th", c, k)).join("")}</tr></thead><tbody>`;
  let j = i + 2;
  while (j < lines.length && lines[j].includes("|") && lines[j].trim()) {
    html += `<tr>${splitRow(lines[j]).map((c, k) => cell("td", c, k)).join("")}</tr>`;
    j++;
  }
  return [html + "</tbody></table>", j];
}

function renderItems(items, options) {
  const tag = items[0].ordered ? "ol" : "ul";
  const base = items[0].indent;
  let html = `<${tag}>`;
  let k = 0;
  while (k < items.length) {
    let j = k + 1;
    while (j < items.length && items[j].indent > base) j++;
    const nested = items.slice(k + 1, j);
    html += `<li>${inline(items[k].text, options)}${nested.length ? renderItems(nested, options) : ""}</li>`;
    k = j;
  }
  return html + `</${tag}>`;
}

function list(lines, i, options) {
  const items = [];
  let j = i;
  while (j < lines.length) {
    const m = lines[j].match(ITEM);
    if (m) {
      items.push({ indent: m[1].length, ordered: /\d/.test(m[2]), text: m[3] });
    } else if (items.length && lines[j].trim() && /^\s{2,}\S/.test(lines[j])) {
      items[items.length - 1].text += "  " + lines[j].trim();
    } else break;
    j++;
  }
  return [renderItems(items, options), j];
}

const startsBlock = (line, next) =>
  FENCE.test(line) || HEADING.test(line) || RULE.test(line) || QUOTE.test(line) || ITEM.test(line) ||
  (line.includes("|") && next !== undefined && TABLE_RULE.test(next));

export function markdown(text, options = {}) {
  let src = String(text ?? "").replace(/\r\n?/g, "\n");
  let front = "";
  if (src.startsWith("---")) {
    const end = src.indexOf("\n---", 3);
    if (end > 0) { front = src.slice(3, end).trim(); src = src.slice(end + 4); }
  }
  const lines = src.split("\n");
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (FENCE.test(line)) {
      const code = [];
      i++;
      while (i < lines.length && !FENCE.test(lines[i])) code.push(lines[i++]);
      i++;
      out.push(`<pre class="md-code"><code>${escape(code.join("\n"))}</code></pre>`);
      continue;
    }
    const h = line.match(HEADING);
    if (h) { const level = Math.min(h[1].length + 1, 6); out.push(`<h${level}>${inline(h[2], options)}</h${level}>`); i++; continue; }
    if (RULE.test(line)) { out.push("<hr>"); i++; continue; }
    if (line.includes("|") && i + 1 < lines.length && TABLE_RULE.test(lines[i + 1])) {
      const [html, next] = table(lines, i, options);
      out.push(html);
      i = next;
      continue;
    }
    if (QUOTE.test(line)) {
      const quoted = [];
      while (i < lines.length && QUOTE.test(lines[i])) quoted.push(lines[i++].replace(QUOTE, ""));
      out.push(`<blockquote>${markdown(quoted.join("\n"), options)}</blockquote>`);
      continue;
    }
    if (ITEM.test(line)) {
      const [html, next] = list(lines, i, options);
      out.push(html);
      i = next;
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() && !startsBlock(lines[i], lines[i + 1])) para.push(lines[i++]);
    if (!para.length) para.push(lines[i++]);
    out.push(`<p>${para.map((p) => inline(p, options)).join("<br>")}</p>`);
  }
  return (front ? `<pre class="front">${escape(front)}</pre>` : "") + out.join("");
}
