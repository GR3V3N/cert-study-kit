// Usage: node build_test.mjs <bank.txt> [out.html | --json] [--ui <language>]
// --color "#RRGGBB" gives the progress bars the exam's brand colour (yellow without it).
//        node build_test.mjs --ui-keys        prints every text of the page, ready to translate
// --ui puts the page itself in another language: a code from assets/ui (da, de, es) or a file made from --ui-keys.
// --json prints the parsed bank instead, for build_video.py.
// Checks a question bank with the test page's own parser, then (with an output name) builds the page.
// Exits 1 without writing if any question would be lost. Quality notes do not block the build.
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const args = process.argv.slice(2), at = args.indexOf("--ui"), uiName = at < 0 ? null : args.splice(at, 2)[1] || "";
const ct = args.indexOf("--color"), color = ct < 0 ? null : args.splice(ct, 2)[1] || "";
if (color !== null && !/^#[0-9a-f]{6}$/i.test(color)) { console.error("--color needs a colour such as \"#5B2A86\""); process.exit(2); }
const [file, out] = args;
if (!file) { console.error("Usage: node build_test.mjs <bank.txt> [out.html | --json] [--ui <language>] [--color \"#RRGGBB\"]"); process.exit(2); }
const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, "..", "assets", "practice-test.html"), "utf8");

// Every page text is a t('...') or tn(n, 'one', 'many') call, so the page itself is the list of what to translate.
const quoted = String.raw`'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"`;
const pick = (re, ...groups) => [...html.matchAll(re)].flatMap(m => groups.map(g => m[g]).filter(Boolean));
const keys = [...new Set([
  ...pick(new RegExp(String.raw`\b[tw]\((?:${quoted})`, "g"), 1, 2),
  ...pick(/\btn\([^']*?'([^']+)', '([^']+)'/g, 1, 2),
  ...pick(/\bt\([^'"()]*\([^)]*\) \? '([^']+)' : '([^']+)'/g, 1, 2),
])];
if (file === "--ui-keys") { console.log(JSON.stringify({ lang: "xx", dir: "ltr", text: Object.fromEntries(keys.map(k => [k, ""])) }, null, 1)); process.exit(0); }
let ui = null;
if (uiName !== null) {
  const dir = join(here, "..", "assets", "ui"), own = join(dir, `${uiName}.json`), path = existsSync(own) ? own : uiName;
  if (!existsSync(path)) { console.error(`No page texts for "${uiName}". Ready: ${readdirSync(dir).map(f => f.replace(".json", "")).join(", ")}. For another language, translate the output of --ui-keys and pass that file.`); process.exit(2); }
  ui = JSON.parse(readFileSync(path, "utf8"));
  const marks = s => (s.match(/\{\w+\}/g) || []).sort().join(), bad = [];
  if (!ui.lang || ui.lang === "xx") bad.push("lang is missing: use the language code, such as da");
  for (const k of keys) {
    const v = ui.text?.[k];
    if (!v) bad.push(`not translated: ${k}`);
    else if (marks(v) !== marks(k)) bad.push(`must keep ${marks(k) || "no {marks}"}: ${k}`);
    else if (/[<>"]/.test(v)) bad.push(`may not contain < > or straight double quotes: ${k}`);
  }
  if (bad.length) { console.error(`Page texts in ${path}:\n${bad.map(b => `  - ${b}`).join("\n")}`); process.exit(1); }
}
const src = html.match(/function parseBank[\s\S]*?\n}\n/);
if (!src) { console.error("Could not find parseBank in the page template"); process.exit(2); }
const parseBank = new Function(src[0] + ";return parseBank")();
const text = readFileSync(file, "utf8").replace(/^\uFEFF/, "").trim();
const r = parseBank(text), qs = r.questions;

if (out === "--json") { console.log(JSON.stringify(r)); process.exit(qs.length && !r.warnings.length ? 0 : 1); }
console.log(`Title: ${r.title}\nQuestions read: ${qs.length}`);
for (const d of r.domains) console.log(`  ${d.name}: ${d.count}${d.weight != null ? ` (weight ${d.weight}%)` : ""}`);
const multi = qs.filter(q => q.a.length > 1).map(q => q.n);
if (multi.length) console.log(`Multi-answer: ${multi.join(", ")}`);

// Quality: things that parse but make a poor test.
const notes = [];
const noX = qs.filter(q => !q.x).map(q => q.n);
if (noX.length) notes.push(`No explanation: ${noX.join(", ")}`);
const longest = q => q.o.every((o, i) => i === q.a[0] || o.length < q.o[q.a[0]].length);
const single = qs.filter(q => q.a.length === 1), tell = single.filter(longest);
if (single.length >= 8 && tell.length / single.length > 0.4)
  notes.push(`The correct option is the longest in ${tell.length} of ${single.length} single-answer questions, so length gives the answer away. Even out the options in: ${tell.map(q => q.n).join(", ")}`);
const byLetter = /\b(?:options?|answers?|choices?)\s+[A-H]\b|\b[A-H] (?:and|or) [A-H]\b|\b(?:all|none|both) of the above\b/;
const pos = qs.filter(q => byLetter.test([...q.o, q.x].join("\n"))).map(q => q.n);
if (pos.length) notes.push(`Refers to an option by letter or position, but the page shuffles options: ${pos.join(", ")}`);
if (notes.length) console.log(`Quality notes:\n${notes.map(n => `  - ${n}`).join("\n")}`);

if (r.warnings.length) console.log(`Parse warnings:\n${r.warnings.map(w => `  - ${w}`).join("\n")}`);
if (!qs.length || r.warnings.length) { console.log("NOT BUILT: fix the parse warnings first."); process.exit(1); }
if (out) {
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  // Function replacements, so "$" in a question is not read as a replacement pattern.
  const page = html
    .replace(/<title>[^<]*<\/title>/, () => `<title>${esc(r.title)}</title>`)
    .replace(/(<script type="text\/plain" id="bank-source">)[\s\S]*?(<\/script>)/, (_, a, b) => a + text.replace(/<(?=[/!s])/gi, "<\\") + b)
    .replace(/(<script type="application\/json" id="ui-source">)[\s\S]*?(<\/script>)/, (_, a, b) => a + (ui ? JSON.stringify(ui) : "") + b);
  const lum = [1, 3, 5].map(i => parseInt((color || "#ffe600").slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
  const coloured = color ? page.replace("--yel:#ffe600;--onyel:#111;", `--yel:${color};--onyel:${lum > 0.2 ? "#111" : "#fff"};`) : page;
  writeFileSync(out, coloured);
  console.log(`BUILT ${out}${ui ? ` (page in ${ui.lang})` : ""}`);
}
