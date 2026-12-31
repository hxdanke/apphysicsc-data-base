import { api } from "./api.js";
import { renderLatex, plainPreview, stemTableFor, groupHeaderHtml, groupTitle, frqPartsHtml } from "./render.js";
import { openWholeEditor, openMathPopup } from "./edit.js";
import * as courses from "./courses.js";
import * as author from "./author.js";
import * as tags from "./tags.js";
import { toast as sessionToast } from "./session.js";

const state = {
  taxonomy: null,
  unit: null,
  topic: "",
  query: "",
  items: [],
  current: null,
  filters: { needs_review: false, untagged: false },
};

let els = {};

export function init(ctx) {
  els = {
    tree: document.getElementById("tree"),
    list: document.getElementById("qlist"),
    title: document.getElementById("list-title"),
    count: document.getElementById("list-count"),
    detail: document.getElementById("detail"),
    search: document.getElementById("search"),
    fReview: document.getElementById("f-review"),
    fUntagged: document.getElementById("f-untagged"),
  };
  state.onSelect = ctx.onSelect;

  els.detail.addEventListener("click", onDetailClick);

  els.search.addEventListener("input", debounce(() => {
    state.query = els.search.value.trim();
    reload();
  }, 220));
  els.fReview.addEventListener("change", () => {
    state.filters.needs_review = els.fReview.checked; reload();
  });
  els.fUntagged.addEventListener("change", () => {
    state.filters.untagged = els.fUntagged.checked; reload();
  });

  return refreshTree();
}

function debounce(fn, ms) {
  let t;
  return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
}

export async function refreshTree() {
  state.taxonomy = await api.taxonomy();
  renderTree();
}

function renderTree() {
  const tax = state.taxonomy;
  els.tree.innerHTML = "";
  const all = document.createElement("button");
  all.className = "tree-unit-head";
  all.innerHTML = `<span class="caret">▸</span> All questions
                   <span class="tree-count">${tax.units.reduce((s, u) => s + (u.count || 0), 0)}</span>`;
  all.onclick = () => { state.unit = null; state.topic = ""; renderTree(); reload(); };
  els.tree.appendChild(all);

  for (const unit of tax.units) {
    const wrap = document.createElement("div");
    wrap.className = "tree-unit" + (state.unit === unit.id ? " open" : "");
    const head = document.createElement("button");
    head.className = "tree-unit-head";
    head.innerHTML = `<span class="caret">${state.unit === unit.id ? "▾" : "▸"}</span>
                      Unit ${unit.id} · ${unit.title}
                      <span class="tree-count">${unit.count || 0}</span>`;
    head.onclick = () => {
      state.unit = state.unit === unit.id ? null : unit.id;
      state.topic = "";
      renderTree();
      reload();
    };
    wrap.appendChild(head);

    const topics = document.createElement("div");
    topics.className = "tree-topics";
    for (const t of unit.topics) {
      const b = document.createElement("button");
      b.className = "tree-topic" + (state.topic === t.id ? " active" : "");
      b.innerHTML = `<span>${t.id} ${t.title}</span><span class="tree-count">${t.count || 0}</span>`;
      b.onclick = () => { state.unit = unit.id; state.topic = t.id; renderTree(); reload(); };
      topics.appendChild(b);
    }
    wrap.appendChild(topics);
    els.tree.appendChild(wrap);
  }
}

export async function reload() {
  const res = await api.questions({
    q: state.query,
    unit: state.unit ?? "",
    topic: state.topic,
    needs_review: state.filters.needs_review,
    untagged: state.filters.untagged,
    limit: 300,
  });
  state.items = res.questions;
  const label = state.topic ? `Unit ${state.unit} · ${state.topic}`
              : state.unit ? `Unit ${state.unit}`
              : state.query ? `Search: ${state.query}` : "All questions";
  els.title.textContent = label;
  els.count.textContent = `${res.total} question${res.total === 1 ? "" : "s"}`;
  renderList();
  // The selected question may have changed underneath us (a figure width set
  // from the viewer, tags edited elsewhere): re-render it from the fresh copy
  // so the next edit cannot save the stale LaTeX back over the change.
  if (state.current) {
    const fresh = state.items.find(q => q.id === state.current.id);
    if (fresh) {
      state.current = fresh;
      renderDetail(fresh);
    }
  }
}

function renderList() {
  els.list.innerHTML = "";
  for (const q of state.items) {
    const card = document.createElement("div");
    card.className = "qcard" + (state.current && state.current.id === q.id ? " active" : "");
    const badges = [];
    if ((q.images || []).length) badges.push(`<span class="tag tag-fig">fig ×${q.images.length}</span>`);
    if (q.answer) badges.push(`<span class="tag tag-ans">${q.answer}</span>`);
    if (q.difficulty) badges.push(`<span class="tag">${q.difficulty}</span>`);
    if (q.needs_review) badges.push(`<span class="tag tag-review">review</span>`);
    const extras = q.additional_topics || [];
    if (extras.length) badges.push(`<span class="tag tag-extra">+${extras.length} block</span>`);
    for (const name of q.tags || []) {
      badges.push(`<span class="tag tag-label">${escapeBraces(name)}</span>`);
    }
    card.innerHTML =
      `<div class="qcard-top">
         <span class="qcard-id">${q.id}</span>
         <span class="qcard-tags">${badges.join("")}</span>
       </div>
       <div class="qcard-body">${escapeBraces(plainPreview(q))}</div>`;
    card.onclick = () => select(q, card);
    els.list.appendChild(card);
  }
}

function escapeBraces(s) {
  return String(s).replace(/</g, "&lt;");
}

function escapeHtml(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
              .replace(/>/g, "&gt;");
}

function select(q, card) {
  state.current = q;
  [...els.list.children].forEach(c => c.classList.remove("active"));
  if (card) card.classList.add("active");
  try {
    renderDetail(q);
  } catch (err) {
    // Never leave the pane on the previous question: say what failed and let the
    // user fall back to the raw LaTeX.
    console.error("preview failed for", q.id, err);
    els.detail.innerHTML = `
      <div class="qpaper">
        <div class="qpaper-head"><h3>Question ${q.number || ""}</h3>
          <span class="muted">${q.id}</span></div>
        <p class="muted">This question could not be rendered: ${escapeHtml(err.message)}</p>
        <div class="qactions">
          <button class="btn" data-act="retry">Retry</button>
          <button class="btn btn-primary" data-act="edit">Edit LaTeX</button>
        </div>
      </div>`;
    const r = els.detail.querySelector('[data-act="retry"]');
    if (r) r.onclick = () => select(q, card);
    const e = els.detail.querySelector('[data-act="edit"]');
    if (e) e.onclick = () => openWholeEditor(q, (parsed) => {
      q.stem = parsed.stem; q.choices = parsed.choices;
      q.answer = parsed.answer; q.solution = parsed.solution;
      select(q, card); reload();
    });
  }
}

function renderChoices(q) {
  const choices = q.choices || [];
  if (q.choice_layout === "table" && choices.length && choices[0].text2 !== undefined) {
    // number of data columns = widest row (text, text2, text3, ...)
    const ncol = Math.max(2, ...choices.map(c => {
      let n = 1;
      for (const k of ["text2", "text3", "text4"]) if (c[k] !== undefined) n++;
      return n;
    }));
    const headers = (q.table_headers && q.table_headers.length) ? q.table_headers : [];
    const headCells = Array.from({ length: ncol },
      (_, i) => `<th>${renderLatex(headers[i] || "")}</th>`).join("");
    const rows = choices.map(c => {
      const cells = [];
      for (const k of ["text", "text2", "text3", "text4"]) {
        if (k === "text" || c[k] !== undefined) {
          cells.push(`<td>${renderLatex(c[k], "choice-" + k)}</td>`);
        }
      }
      return `<tr><td class="choice-label">(${c.label})</td>${cells.join("")}</tr>`;
    }).join("");
    return `<table class="choice-table"><thead><tr><th></th>${headCells}</tr></thead><tbody>${rows}</tbody></table>`;
  }
  return `<ul class="choices">` + choices.map((c, ci) =>
    `<li><span class="choice-label">${c.label}</span><span>${renderLatex(c.text, "choice:" + ci)}</span></li>`).join("") + `</ul>`;
}

function renderDetail(q) {
  const choices = renderChoices(q);
  const meta = [];
  if (q.topic) meta.push(`<span class="tag">${q.topic} ${q.topic_title || ""}</span>`);
  for (const extra of q.additional_topics || []) {
    meta.push(`<span class="tag tag-extra">+${extra}</span>`);
  }
  if (q.qtype) meta.push(`<span class="tag">${q.qtype}</span>`);

  els.detail.innerHTML = `
    <div class="qpaper">
      <div class="qpaper-head">
        <h3>Question ${q.number || ""}</h3>
        <span class="muted">${q.id}</span>
      </div>
      ${groupHeaderHtml(q)}
      <div class="qstem">${stemTableFor(q.stem_table, "before")}${renderLatex(q.stem, "stem")}${stemTableFor(q.stem_table, "after")}</div>
      ${frqPartsHtml(q, { answers: true, solutions: true })}
      ${choices}
      ${q.answer && !(q.frq_parts || []).length ? `<div class="answer-box"><strong>Answer:</strong> ${renderLatex(q.answer, "answer")}</div>` : ""}
      ${q.solution && !(q.frq_parts || []).length ? `<div class="solution-box"><strong>Solution.</strong> ${renderLatex(q.solution, "solution")}</div>` : ""}
      <div class="qmeta">${meta.join("")}</div>
      <div class="qtags-block">
        <div class="lbl">Tags</div>
        <div id="q-tags" class="tag-editor"></div>
      </div>
      <div class="qactions">
        <button class="btn" data-act="add">Add to paper</button>
        <button class="btn" data-act="edit">Edit LaTeX</button>
        <button class="btn" data-act="topics">Knowledge blocks</button>
        <button class="btn" data-act="tex">View LaTeX</button>
        <button class="btn" data-act="toggle-review">${q.needs_review ? "Clear review flag" : "Flag for review"}</button>
        <button class="btn danger" data-act="delete">Delete</button>
      </div>
      <div id="tex-slot"></div>
    </div>`;

  els.detail.querySelector('[data-act="add"]').onclick = async () => {
    state.onSelect(q);
    // A question bound into a group shares one main stem with its partners; ask
    // whether to bring the partners along, because the paper prints the shared
    // material once either way.
    const partners = (q.group_members || []).filter(id => id !== q.id);
    if (q.group_id && partners.length &&
        confirm(`${q.id} is bound with ${partners.join(", ")} (${groupTitle(q)}).\n\n` +
                `Add the bound question(s) too?`)) {
      for (const id of partners) {
        try {
          state.onSelect(await api.question(id));
        } catch (err) {
          toast(`Could not add ${id}: ${err.message || err}`, true);
        }
      }
    }
    toast(`${q.id} added to the paper`);
  };
  els.detail.querySelector('[data-act="edit"]').onclick = () => {
    openWholeEditor(q, (parsed) => {
      q.stem = parsed.stem;
      q.choices = parsed.choices;
      q.answer = parsed.answer;
      q.solution = parsed.solution;
      renderDetail(q);
      reload();
    });
  };
  els.detail.querySelector('[data-act="topics"]').onclick = () => {
    courses.openTopicEditor(q, (saved) => {
      Object.assign(q, saved);
      renderDetail(q);
      reload();
      sessionToast(`${q.id} knowledge blocks updated`);
    });
  };
  mountTagEditor(q);
  els.detail.querySelector('[data-act="delete"]').onclick = () => removeQuestion(q);
  els.detail.querySelector('[data-act="toggle-review"]').onclick = async () => {
    await api.patch(q.id, { needs_review: !q.needs_review });
    q.needs_review = !q.needs_review;
    toast("updated");
    reload();
  };
  els.detail.querySelector('[data-act="tex"]').onclick = async () => {
    const slot = document.getElementById("tex-slot");
    if (slot.dataset.open === "1") { slot.innerHTML = ""; slot.dataset.open = "0"; return; }
    const tex = await api.questionTex(q.id);
    slot.innerHTML = `<pre class="texbox">${escapeBraces(tex)}</pre>`;
    slot.dataset.open = "1";
  };
}

/** PATCH one field and refresh the in-memory question + previews. */
async function commitField(field, value) {
  const q = state.current;
  await api.patch(q.id, { [field]: value });
  if (field === "choices") q.choices = value;
  else q[field] = value;
  renderDetail(q);
  reload();
}

/** Tags are persisted one edit at a time, so there is nothing to confirm. */
async function mountTagEditor(q) {
  const host = els.detail.querySelector("#q-tags");
  if (!host) return;
  await tags.renderTagEditor(host, {
    tags: q.tags || [],
    onChange: async (next) => {
      try {
        const saved = await api.patch(q.id, { tags: next });
        q.tags = saved.tags || next;
        // A brand-new tag becomes available to everyone straight away.
        tags.invalidate();
        reload();
      } catch (err) {
        sessionToast(String(err.message || err), true);
      }
    },
  });
}

/**
 * Deleting asks first, because it is the one action a teacher cannot undo from
 * this screen.  The question goes to the recycle bin, not to nowhere.
 */
async function removeQuestion(q) {
  const ok = confirm(
    `Delete ${q.id}?\n\nIt moves to the Recycle Bin and is kept for 30 days, ` +
    `where you can restore it.`);
  if (!ok) return;
  try {
    await api.remove(q.id);
    state.current = null;
    await reload();
    els.detail.innerHTML =
      `<div class="empty"><p>${q.id} moved to the Recycle Bin.</p></div>`;
    toast(`${q.id} moved to the Recycle Bin`);
    window.dispatchEvent(new CustomEvent("bank:changed"));
  } catch (err) {
    toast(String(err.message || err), true);
  }
}

/** Open the single-formula popover when a rendered formula is clicked. */
function onDetailClick(e) {
  const span = e.target.closest(".math");
  if (!span || !els.detail.contains(span)) return;
  const fieldKey = span.dataset.field || "";
  const idx = parseInt(span.dataset.idx || "0", 10);
  openMathPopup({
    q: state.current,
    fieldKey,
    idx,
    anchorEl: span,
    commit: commitField,
  });
}

export function currentContext() {
  return { unit: state.unit, topic: state.topic, items: state.items };
}

let toastTimer;
export function toast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 2200);
}
