// Usage: node build_test.mjs <bank.txt> [out.html | --json]
// --json prints the parsed bank instead, for build_video.py.
// Checks a question bank with the test page's own parser, then (with an output name) builds the page.
// Exits 1 without writing if any question would be lost. Quality notes do not block the build.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const [file, out] = process.argv.slice(2);
if (!file) { console.error("Usage: node build_test.mjs <bank.txt> [out.html | --json]"); process.exit(2); }
const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, "..", "assets", "practice-test.html"), "utf8");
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
    .replace(/(<script type="text\/plain" id="bank-source">)[\s\S]*?(<\/script>)/, (_, a, b) => a + text.replace(/<(?=[/!s])/gi, "<\\") + b);
  writeFileSync(out, page);
  console.log(`BUILT ${out}`);
}
