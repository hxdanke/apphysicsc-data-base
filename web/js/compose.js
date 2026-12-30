import { api } from "./api.js";
import { renderLatex, plainPreview, groupHeaderHtml, frqPartsHtml, mergedStemHtml } from "./render.js";

const selection = [];   // ordered list of question objects
let movedIds = new Set();   // questions the last PDF layout pulled forward

let els = {};

export function init(ctx) {
  els = {
    list: document.getElementById("c-list"),
    count: document.getElementById("c-count"),
    preview: document.getElementById("c-preview"),
    instructions: document.getElementById("c-instructions"),
    answers: document.getElementById("c-answers"),
    solutions: document.getElementById("c-solutions"),
    group: document.getElementById("c-group"),
    filename: document.getElementById("c-filename"),
    status: document.getElementById("c-status"),
  };
  ctx.getBrowseContext = ctx.getBrowseContext || (() => ({}));

  document.getElementById("c-tex").onclick = () => download(false);
  document.getElementById("c-pdf").onclick = () => download(true);
  document.getElementById("c-clear").onclick = () => { selection.length = 0; movedIds.clear(); render(); };
  document.getElementById("c-addtopic").onclick = addCurrentTopic;

  render();
}

export function add(q) {
  if (selection.some(x => x.id === q.id)) return false;
  selection.push(q);
  movedIds.clear();
  render();
  return true;
}

async function addCurrentTopic() {
  const ctx = window.__browseContext || {};
  if (!ctx.topic) { setStatus("Pick a topic in Browse first.", true); return; }
  const res = await api.questions({ topic: ctx.topic, limit: 300 });
  let n = 0;
  for (const q of res.questions) if (add(q)) n++;
  setStatus(`Added ${n} question(s) from ${ctx.topic}.`);
}

function options() {
  return {
    ids: selection.map(q => q.id),
    instructions: els.instructions.value || "",
    show_answer: els.answers.checked,
    show_solution: els.solutions.checked,
    group_by_topic: els.group.checked,
    filename: (els.filename.value || "practice-set").replace(/[^\w.-]+/g, "_"),
  };
}

// ---- saved-paper plumbing -----------------------------------------------------------
// My Papers needs to capture exactly what Compose is showing and restore it later.

export function exportOptions() {
  return {
    instructions: els.instructions.value || "",
    show_answer: els.answers.checked,
    show_solution: els.solutions.checked,
    group_by_topic: els.group.checked,
    filename: (els.filename.value || "practice-set").replace(/[^\w.-]+/g, "_"),
  };
}

export function applyOptions(opts = {}) {
  if (opts.instructions != null) els.instructions.value = opts.instructions;
  if (opts.show_answer != null) els.answers.checked = !!opts.show_answer;
  if (opts.show_solution != null) els.solutions.checked = !!opts.show_solution;
  if (opts.group_by_topic != null) els.group.checked = !!opts.group_by_topic;
  if (opts.filename) els.filename.value = opts.filename;
}

/** Empty the basket -- used when the teacher switches to another course. */
export function reset() {
  selection.length = 0;
  movedIds.clear();
  if (els.list) render();
}

export function selectionIds() {
  return selection.map(q => q.id);
}

export function hasSelection() {
  return selection.length > 0;
}

/** Replace the basket with `questions` (already resolved objects), in order. */
export function setSelection(questions) {
  selection.length = 0;
  for (const q of questions || []) if (q) selection.push(q);
  movedIds.clear();
  render();
}

/**
 * Apply the layout plan returned with the PDF: reorder the basket to the
 * printed order, flag the questions that moved up, and describe the change so
 * the teacher knows why the list changed.
 */
function applyAdjustment(adjust) {
  if (!adjust) return "PDF downloaded.";
  const beforeIds = selection.map(q => q.id).join("|");
  const moves = Array.isArray(adjust.moves) ? adjust.moves : [];
  movedIds = new Set();
  if (Array.isArray(adjust.order) && adjust.order.length) {
    const byId = new Map(selection.map(q => [q.id, q]));
    const ordered = [];
    for (const id of adjust.order) {
      if (byId.has(id)) { ordered.push(byId.get(id)); byId.delete(id); }
    }
    for (const q of byId.values()) ordered.push(q);
    selection.length = 0;
    for (const q of ordered) selection.push(q);
  }
  for (const m of moves) {
    const ids = (m.ids && m.ids.length) ? m.ids : [m.id];
    for (const id of ids) if (id) movedIds.add(id);
  }
  render();
  if (moves.length) {
    const shown = moves.slice(0, 3).map(m => `${m.id} moved before ${m.before}`);
    const more = moves.length > 3 ? ` and ${moves.length - 3} more` : "";
    return `PDF downloaded. To fill page space, ${moves.length} question(s) moved up: ${shown.join("; ")}${more}. Compose list updated.`;
  }
  if (selection.map(q => q.id).join("|") !== beforeIds) {
    return "PDF downloaded. Compose list synced to the printed order.";
  }
  return "PDF downloaded.";
}

async function download(asPdf) {
  if (!selection.length) { setStatus("Nothing selected.", true); return; }
  const opts = options();
  setStatus(asPdf ? "Compiling — this can take a minute…" : "Building LaTeX…");
  try {
    if (asPdf) {
      const adjust = await api.exportPdf(opts, opts.filename + ".pdf");
      setStatus(applyAdjustment(adjust));
    } else {
      const res = await api.exportTex(opts);
      const blob = new Blob([res.tex], { type: "application/x-tex" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = opts.filename + ".tex"; a.click();
      URL.revokeObjectURL(url);
      setStatus(`LaTeX exported (${res.count} questions).`);
    }
  } catch (err) {
    setStatus(String(err.message || err), true);
  }
}

function setStatus(msg, isError = false) {
  els.status.textContent = msg;
  els.status.className = "status" + (isError ? " err" : " ok");
}

function render() {
  els.count.textContent = selection.length;
  els.list.innerHTML = "";
  selection.forEach((q, i) => {
    const moved = movedIds.has(q.id);
    const card = document.createElement("div");
    card.className = "qcard" + (selection.__current === q.id ? " active" : "")
      + (moved ? " moved" : "");
    card.draggable = true;
    card.innerHTML =
      `<button class="qcard-remove" title="remove">×</button>
       <div class="qcard-top">
         <span class="qcard-id">${i + 1}. ${q.id}</span>
         <span class="qcard-tags">${moved ? '<span class="tag tag-moved">moved up</span>' : ""}<span class="tag">${q.topic || ""}</span></span>
       </div>
       <div class="qcard-body">${plainPreview(q, 120).replace(/</g, "&lt;")}</div>`;
    card.querySelector(".qcard-remove").onclick = (e) => {
      e.stopPropagation();
      selection.splice(i, 1);
      movedIds.clear();
      render();
    };
    card.onclick = () => { selection.__current = q.id; render(); preview(q); };
    card.ondragstart = (e) => { e.dataTransfer.setData("text/plain", String(i)); };
    card.ondragover = (e) => { e.preventDefault(); };
    card.ondrop = (e) => {
      e.preventDefault();
      const from = parseInt(e.dataTransfer.getData("text/plain"), 10);
      if (isNaN(from) || from === i) return;
      const [movedItem] = selection.splice(from, 1);
      selection.splice(i, 0, movedItem);
      movedIds.clear();
      render();
    };
    els.list.appendChild(card);
  });
}

function preview(q) {
  const choices = (q.choices || []).map(c =>
    `<li><span class="choice-label">${c.label}</span><span>${renderLatex(c.text)}</span></li>`).join("");
  // A group only gets its "Questions xx-yy" heading when both members are in the
  // paper.  A lone member prints the main stem and its own sub-question as one.
  const groupMembers = q.group_id ? selection.filter(x => x.group_id === q.group_id) : [];
  const lone = q.group_id && groupMembers.length < 2;
  // the preview mirrors the printed page: the question itself, nothing else
  els.preview.innerHTML = `
    <div class="qpaper">
      ${lone ? mergedStemHtml(q) : `${groupHeaderHtml(q)}<div class="qstem">${renderLatex(q.stem)}</div>`}
      ${frqPartsHtml(q, { answers: true, solutions: true })}
      ${choices ? `<ul class="choices">${choices}</ul>` : ""}
      ${q.answer && !(q.frq_parts || []).length ? `<div class="answer-box"><strong>Answer:</strong> ${q.answer}</div>` : ""}
      ${q.solution && !(q.frq_parts || []).length ? `<div class="solution-box"><strong>Solution.</strong> ${renderLatex(q.solution)}</div>` : ""}
    </div>`;
}

export function count() { return selection.length; }
