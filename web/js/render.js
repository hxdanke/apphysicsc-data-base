/* LaTeX -> HTML, using KaTeX for math and <img> for \includegraphics. */

const IMG_RE = /\\includegraphics\s*(?:\[([^\]]*)\])?\s*\{([^{}]*)\}/g;
const WIDTH_RE = /width\s*=\s*([0-9.]+)\s*\\(?:linewidth|textwidth|columnwidth)/;

export function resolveMedia(path) {
  const p = String(path).replace(/^\.\//, "").replace(/\\/g, "/");
  if (p.startsWith("media/")) return "/" + p;
  return "/api/file?path=" + encodeURIComponent(p);
}

function escapeHtml(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function escapeAttr(s) {
  return String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;")
              .replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function katexReady() {
  return typeof window !== "undefined" && typeof window.katex !== "undefined"
    && typeof window.katex.renderToString === "function";
}

/** Render one maths expression (source *without* delimiters). */
function renderMath(src, display) {
  const tex = String(src).trim();
  if (!tex) return "";
  if (!katexReady()) {
    // KaTeX not available yet: show the source so nothing silently disappears.
    return `<code class="raw">${escapeHtml(tex)}</code>`;
  }
  try {
    return window.katex.renderToString(tex, {
      displayMode: !!display,
      throwOnError: false,
      strict: "ignore",
      output: "html",
    });
  } catch (err) {
    return `<code class="raw">${escapeHtml(tex)}</code>`;
  }
}

/**
 * Locate every maths run in a TeX fragment, with its boundaries, body and the
 * delimiter kind that opened it.  `$$`/`\[`/`\(` are display; single `$` inline.
 *
 * The result drives both rendering (so each formula can carry a data-idx) and
 * the single-formula editor (which replaces the body by index).
 */
export function extractMathRuns(src) {
  const runs = [];
  let i = 0;
  while (i < src.length) {
    const ch = src[i];

    if (ch === "$" && src[i + 1] === "$") {
      const end = src.indexOf("$$", i + 2);
      if (end > i + 1) {
        runs.push({ start: i, end: end + 2, body: src.slice(i + 2, end),
                    delim: "$$", display: true });
        i = end + 2;
        continue;
      }
    }
    if (ch === "\\" && src[i + 1] === "[") {
      const end = src.indexOf("\\]", i + 2);
      if (end > i) {
        runs.push({ start: i, end: end + 2, body: src.slice(i + 2, end),
                    delim: "\\[", display: true });
        i = end + 2;
        continue;
      }
    }
    if (ch === "\\" && src[i + 1] === "(") {
      const end = src.indexOf("\\)", i + 2);
      if (end > i) {
        runs.push({ start: i, end: end + 2, body: src.slice(i + 2, end),
                    delim: "\\(", display: false });
        i = end + 2;
        continue;
      }
    }
    if (ch === "$") {
      const end = src.indexOf("$", i + 1);
      if (end > i + 1) {
        runs.push({ start: i, end: end + 1, body: src.slice(i + 1, end),
                    delim: "$", display: false });
        i = end + 1;
        continue;
      }
    }
    i += 1;
  }
  return runs;
}

/**
 * Replace the body of the idx-th maths run (0-based) with `newBody`, keeping the
 * surrounding delimiters.  Returns null when the index is out of range.
 */
export function replaceMathRun(src, idx, newBody) {
  const runs = extractMathRuns(src);
  if (idx < 0 || idx >= runs.length) return null;
  const r = runs[idx];
  let open, close;
  if (r.delim === "$$") { open = "$$"; close = "$$"; }
  else if (r.delim === "\\[") { open = "\\["; close = "\\]"; }
  else if (r.delim === "\\(") { open = "\\("; close = "\\)"; }
  else { open = "$"; close = "$"; }
  return src.slice(0, r.start) + open + newBody + close + src.slice(r.end);
}

/** Render a TeX fragment: inline $...$, display, images, plain text. */export function renderLatex(src, fieldKey = "") {
  if (!src) return "";
  src = String(src);

  // Split into image / text chunks so \includegraphics stays intact.
  const chunks = [];
  let last = 0;
  IMG_RE.lastIndex = 0;
  let m;
  while ((m = IMG_RE.exec(src)) !== null) {
    if (m.index > last) chunks.push({ type: "text", text: src.slice(last, m.index) });
    const opts = m[1] || "";
    const wm = opts.match(WIDTH_RE);
    const pct = wm ? Math.min(100, Math.round(parseFloat(wm[1]) * 100)) : null;
    chunks.push({ type: "img", src: m[2], pct });
    last = IMG_RE.lastIndex;
  }
  if (last < src.length) chunks.push({ type: "text", text: src.slice(last) });

  let html = "";
  for (const c of chunks) {
    if (c.type === "img") {
      html += `<img class="qfig" loading="lazy" src="${resolveMedia(c.src)}"` +
              (c.pct ? ` style="width:${c.pct}%"` : "") + ` alt="figure" />`;
    } else {
      html += renderTextRuns(c.text, fieldKey);
    }
  }
  return html;
}

/**
 * Render a text chunk, handing every maths run to KaTeX and wrapping it in a
 * clickable span that carries the raw source (for the single-formula editor).
 * `idxState` keeps a running index across the whole field so the editor can
 * address a formula by its position.
 */
function renderTextRuns(chunk, fieldKey) {
  // A literal tab is a real horizontal gap in the printed prompt (e.g. between
  // checkbox choices); HTML would collapse it to a space like TeX does.
  const escText = (s) => escapeHtml(s).replace(/\t/g, '<span class="qtab"></span>');
  const runs = extractMathRuns(chunk);
  if (!runs.length) return escText(chunk);

  let out = "";
  let last = 0;
  let idx = 0;
  for (const r of runs) {
    if (r.start > last) out += escText(chunk.slice(last, r.start));
    const html = renderMath(r.body, r.display);
    out += `<span class="math" data-field="${escapeAttr(fieldKey)}" ` +
           `data-idx="${idx}" data-tex="${escapeAttr(r.body)}" ` +
           `data-display="${r.display ? 1 : 0}" tabindex="0" ` +
           `title="Click to edit formula">${html}</span>`;
    idx += 1;
    last = r.end;
  }
  if (last < chunk.length) out += escText(chunk.slice(last));
  return out;
}

/** Short single-line preview for list cards. */
export function plainPreview(q, max = 180) {
  let s = (q.stem || "") + " " + (q.choices || []).map(c => c.text || "").join(" ");
  s = s.replace(IMG_RE, " [figure] ")
       .replace(/\$([^$]*)\$/g, (_, m) => m.replace(/\\mathrm\{([^}]*)\}/g, "$1")
                                          .replace(/\\[a-zA-Z]+/g, " ")
                                          .replace(/[{}]/g, ""))
       .replace(/\s+/g, " ")
       .trim();
  return s.length > max ? s.slice(0, max) + "…" : s;
}

/**
 * A stem data table: readings to reason from, as opposed to `choice_layout:
 * "table"`, which lays out the options.  Cells go through the same renderer as
 * everything else so the preview matches the printed paper, and the table is
 * placed before or after the stem text as the book prints it.
 */
export function renderStemTable(spec) {
  if (!spec) return "";
  const headers = spec.headers || [];
  const rows = spec.rows || [];
  const ncol = Math.max(headers.length, ...rows.map(r => r.length), 0);
  if (!ncol) return "";

  const pad = (cells) => cells.concat(Array(Math.max(0, ncol - cells.length)).fill(""));
  const head = headers.length
    ? `<thead><tr>${pad(headers).map(h => `<th>${renderLatex(h)}</th>`).join("")}</tr></thead>`
    : "";
  const body = rows
    .map(r => `<tr>${pad(r).map(c => `<td>${renderLatex(c)}</td>`).join("")}</tr>`)
    .join("");
  return `<table class="q-stem-table">${head}<tbody>${body}</tbody></table>`;
}

/** The table for one side of the stem, or nothing if it belongs on the other. */
export function stemTableFor(spec, when) {
  if (!spec) return "";
  return (spec.position || "before") === when ? renderStemTable(spec) : "";
}

/** The bold heading a bound question group prints above its shared stem. */
export function groupTitle(q) {
  if (!q) return "";
  if (q.group_title) return q.group_title;
  const numbers = q.group_numbers || [];
  if (numbers.length >= 2) return `Questions ${numbers[0]}-${numbers[numbers.length - 1]}`;
  return "Questions";
}

/**
 * The shared half of a bound question group: the bold "Questions 24-25" line and
 * the main stem (with its own figure or table), printed once no matter how many
 * members of the group are in the paper.
 */
export function groupHeaderHtml(q) {
  if (!q || !q.group_id) return "";
  const stem = q.group_stem
    ? `<div class="qgroup-stem">${stemTableFor(q.group_stem_table, "before")}${renderLatex(q.group_stem)}${stemTableFor(q.group_stem_table, "after")}</div>`
    : (q.group_stem_table
        ? `<div class="qgroup-stem">${stemTableFor(q.group_stem_table, "before")}${stemTableFor(q.group_stem_table, "after")}</div>`
        : "");
  return `<div class="qgroup"><div class="qgroup-title"><strong>${escapeHtml(groupTitle(q))}</strong></div>${stem}</div>`;
}

/** One member of a group on its own: main stem joined to the sub-question. */
export function mergedStemHtml(q) {
  const stem = [q.group_stem, q.stem].filter(Boolean).join(" ").trim();
  return `${stemTableFor(q.group_stem_table, "before")}`
    + `<div class="qstem">${renderLatex(stem)}</div>`
    + `${stemTableFor(q.group_stem_table, "after")}`;
}

/** Part-label shape as the source prints it: (a), i., 1. or Part A. */
export function frqPartKind(label) {
  const lab = (label || "").trim();
  if (/^Part\s+[A-Z]$/.test(lab)) return { kind: "part", display: lab };
  let m = /^Part\s+([A-Z])\s+([ivx]+)$/.exec(lab);
  if (m) return { kind: "sub", display: m[2] };
  if (/^[a-z]\.$/.test(lab)) return { kind: "letter", display: `(${lab[0]})` };
  m = /^([a-z])\.\s+([ivx]+)$/.exec(lab);
  if (m) return { kind: "sub", display: m[2] };
  m = /^([a-z])\s+([ivx]+)$/.exec(lab);
  if (m) return { kind: "sub", display: m[2] };
  if (/^[0-9]+$/.test(lab)) return { kind: "num", display: lab };
  return { kind: "letter", display: `(${lab})` };
}

/** Label as it reads in the answer/solution block: (a), (c)(i), Part A. */
export function frqLabelText(label) {
  const { kind, display } = frqPartKind(label);
  if (kind === "part") return display;
  if (kind === "sub") {
    const tokens = (label || "").trim().split(/\s+/);
    if (tokens[0] === "Part") return `Part ${tokens[1]}(${display})`;
    return `(${tokens[0].replace(/\.$/, "")})(${display})`;
  }
  if (kind === "num") return `(${display})`;
  return display;
}

/** Prompt text with every [[TABLE]] replaced by the part-level table. */
function frqTextWithTable(raw, spec) {
  const text = (raw || "").trim();
  if (!text) return "";
  if (!text.includes("[[TABLE]]")) return renderLatex(text);
  const chunks = text.split("[[TABLE]]");
  let html = "";
  chunks.forEach((chunk, i) => {
    const piece = chunk.trim();
    if (piece) html += `<div class="frq-chunk">${renderLatex(piece)}</div>`;
    if (i < chunks.length - 1 && spec) html += renderStemTable(spec);
  });
  return html;
}

/** Free-response parts: their prompts, and optionally their answers/solutions. */
export function frqPartsHtml(q, opts = {}) {
  const parts = (q && q.frq_parts) || [];
  if (!parts.length) return "";
  const prompts = parts.map(part => {
    const { kind, display } = frqPartKind(part.label || "");
    const preRaw = (part.pre || "").trim();
    const promptRaw = (part.prompt || "").trim();
    const pre = frqTextWithTable(preRaw, part.table);
    let prompt = frqTextWithTable(promptRaw, part.table);
    if (part.table && !preRaw.includes("[[TABLE]]") && !promptRaw.includes("[[TABLE]]")) {
      prompt += renderStemTable(part.table);
    }
    let inner;
    if (kind === "part") {
      inner = `<div class="frq-part-head"><strong>${escapeHtml(display)}</strong></div>`
        + `<div class="frq-part-body">${prompt}</div>`;
    } else if (kind === "sub") {
      inner = `<span class="frq-label frq-sub-label">${escapeHtml(display)}.</span> ${prompt}`;
    } else if (kind === "num") {
      inner = `<span class="frq-label">${escapeHtml(display)}.</span> ${prompt}`;
    } else if (kind === "letterdot") {
      inner = `<span class="frq-label">${escapeHtml(display)}</span> ${prompt}`;
    } else {
      inner = `<span class="frq-label">${escapeHtml(display)}</span> ${prompt}`;
    }
    const preHtml = pre ? `<div class="frq-pre">${pre}</div>` : "";
    return `${preHtml}<div class="frq-part frq-part-${kind}">${inner}</div>`;
  }).join("");
  let answers = "";
  if (opts.answers) {
    const bits = parts.filter(part => (part.answer || "").trim())
      .map(part => `${escapeHtml(frqLabelText(part.label || ""))} ${renderLatex(part.answer)}`).join(" ");
    if (bits) answers = `<div class="answer-box"><strong>Answer:</strong> ${bits}</div>`;
  }
  let solutions = "";
  if (opts.solutions) {
    const bits = parts.filter(part => (part.solution || "").trim())
      .map(part => `<div class="frq-part-sol"><span class="frq-label">${escapeHtml(frqLabelText(part.label || ""))}</span> ${renderLatex(part.solution)}</div>`)
      .join("");
    if (bits) solutions = `<div class="solution-box"><strong>Solution.</strong> ${bits}</div>`;
  }
  return prompts + answers + solutions;
}
