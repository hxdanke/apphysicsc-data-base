// Render every maths run in a payload (or a whole bank) through KaTeX.
//
// A formula that only looks wrong in the browser is expensive to find by eye,
// so this does it mechanically: an unclosed run, an unbalanced brace or an
// unsupported macro all surface here.
//
// Usage:
//   node check_katex.mjs <payload.json> [more.json ...]
//   node check_katex.mjs --bank ap1
//
// Needs the repository's vendored KaTeX at web/vendor/katex/katex.mjs.
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const argv = process.argv.slice(2);
const repo = process.env.AP_REPO || process.cwd();
const katex = (await import(
  pathToFileURL(path.join(repo, "web/vendor/katex/katex.mjs")).href
)).default;

// Mirrors the delimiters the app itself recognises.
function mathsRuns(source) {
  const runs = [];
  let i = 0;
  while (i < source.length) {
    if (source[i] === "$" && source[i + 1] === "$") {
      const end = source.indexOf("$$", i + 2);
      if (end > i + 1) { runs.push(source.slice(i + 2, end)); i = end + 2; continue; }
    }
    if (source[i] === "$") {
      const end = source.indexOf("$", i + 1);
      if (end > i + 1) { runs.push(source.slice(i + 1, end)); i = end + 1; continue; }
    }
    i += 1;
  }
  return runs;
}

function fieldsOf(question) {
  const parts = [["stem", question.stem || ""]];
  (question.choices || []).forEach((choice, i) => {
    for (const key of Object.keys(choice)) {
      if (key.startsWith("text")) parts.push([`choice${i + 1}.${key}`, choice[key] || ""]);
    }
  });
  parts.push(["solution", question.solution || ""]);
  for (const row of question.stem_table?.rows || []) {
    row.forEach((cell, i) => parts.push([`table.cell${i}`, String(cell ?? "")]));
  }
  return parts;
}

let errors = 0;
let formulas = 0;
let questions = 0;

function check(label, question) {
  questions += 1;
  for (const [field, text] of fieldsOf(question)) {
    for (const body of mathsRuns(text)) {
      formulas += 1;
      try {
        katex.renderToString(body, { throwOnError: true, strict: "ignore" });
      } catch (err) {
        errors += 1;
        console.log(`  ERROR ${label} ${field}: ${err.message.split("\n")[0]}`);
      }
    }
  }
}

if (argv[0] === "--bank") {
  const course = argv[1];
  if (!course) { console.error("usage: check_katex.mjs --bank <course>"); process.exit(2); }
  const bank = JSON.parse(
    fs.readFileSync(path.join(repo, "data/banks", course, "bank.json"), "utf8"));
  for (const question of bank.questions) check(question.id, question);
  console.log(`bank ${course}: ${questions} questions, ${formulas} formulas, ${errors} KaTeX error(s)`);
} else {
  if (!argv.length) { console.error("usage: check_katex.mjs <payload.json> [...]"); process.exit(2); }
  for (const file of argv) {
    const payload = JSON.parse(fs.readFileSync(file, "utf8"));
    for (const question of payload.questions || []) {
      check(`${path.basename(file)} Q${question.number}`, question);
    }
  }
  console.log(`${argv.length} payload(s): ${questions} questions, ${formulas} formulas, ${errors} KaTeX error(s)`);
}

process.exit(errors ? 1 : 0);
