/* Zoom a figure, and move the boundary it was cut on.
 *
 * A figure lifted out of a page is often a few pixels wrong: the frame clips a
 * label, or keeps a sliver of the line below it.  Going back to the PDF to fix
 * that is not something a teacher should have to do, so clicking a figure opens
 * it here: wheel or two fingers to zoom, drag to pan, drag the frame to change
 * the crop, Apply to write it.
 *
 * The frame is measured against the *source* picture kept by the server, never
 * against the file the last crop produced, so a boundary can be moved back out
 * again -- and "Whole picture" is always available.
 *
 * The width slider and percent box are the other half of the job: they change
 * how wide the figure *prints* in its question (the \includegraphics width,
 * as a share of the text line).  That is a real size change, unlike the wheel
 * zoom, and it rewrites only the question's LaTeX -- the picture's pixels are
 * never resampled, so its resolution stays the same.
 */

import { api } from "./api.js";
import { toast } from "./session.js";

const MIN_SCALE = 0.05;
const MAX_SCALE = 12;
const ZOOM_STEP = 0.1;               // the + / - and keyboard zoom by 10 points
const MIN_CROP = 24;                 // matches server/imaging.py MIN_SIDE
const HANDLES = ["nw", "n", "ne", "e", "se", "s", "sw", "w"];

let els = null;
const state = {
  path: "",
  srcW: 1, srcH: 1,
  crop: [0, 0, 1, 1],                // in source pixels
  width: 0.5,                        // printed share of the text line (may be a live preview)
  baseWidth: 0.5,                    // printed width when the viewer opened
  committedWidth: 0.5,               // last width saved on the server
  widthKnown: false,
  scale: 1, ox: 0, oy: 0,            // view zoom and placement of the source
  pointers: new Map(),
  drag: null,
  pinch: null,
  busy: false,
};

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** The media path behind an <img src>, or "" when it is not a figure. */
export function mediaPathOf(src) {
  if (!src) return "";
  let url;
  try { url = new URL(src, location.href); } catch (_) { return ""; }
  let path = url.pathname === "/api/file" ? (url.searchParams.get("path") || "")
                                          : url.pathname;
  path = decodeURIComponent(path).replace(/^\/+/, "");
  return path.startsWith("media/") ? path : "";
}

// ---------------------------------------------------------------------------
// layout
// ---------------------------------------------------------------------------

function build() {
  const root = document.createElement("div");
  root.className = "iv";
  root.hidden = true;
  root.innerHTML = `
    <div class="iv-bar">
      <span class="iv-name"></span>
      <span class="iv-size"></span>
      <div class="iv-tools">
        <button class="btn btn-ghost btn-sm" data-act="out" title="Zoom out">−</button>
        <span class="iv-zoom">100%</span>
        <button class="btn btn-ghost btn-sm" data-act="in" title="Zoom in">+</button>
        <button class="btn btn-ghost btn-sm" data-act="fit">Fit</button>
        <span class="iv-sep"></span>
        <span class="iv-width-box" title="Printed width on the page, as a share of the text line. Drag the slider or type a percent to scale the figure; its pixels are left untouched.">
          <span class="iv-width-label">Width</span>
          <input class="iv-range" type="range" min="1" max="100" step="1"
                 aria-label="Printed width, percent of the text line" />
          <input class="iv-width-input" type="number" min="1" max="100" step="1"
                 aria-label="Printed width, percent of the text line" />
          <span class="iv-width-pct">% of line</span>
        </span>
        <span class="iv-sep"></span>
        <button class="btn btn-ghost btn-sm" data-act="reset">Whole picture</button>
        <button class="btn btn-primary btn-sm" data-act="apply">Apply crop</button>
        <button class="btn btn-ghost btn-sm" data-act="close" title="Close (Esc)">Close</button>
      </div>
    </div>
    <div class="iv-stage">
      <img class="iv-img" alt="" draggable="false" />
      <div class="iv-shade" data-s="t"></div>
      <div class="iv-shade" data-s="b"></div>
      <div class="iv-shade" data-s="l"></div>
      <div class="iv-shade" data-s="r"></div>
      <div class="iv-rect">
        ${HANDLES.map(h => `<span class="iv-h" data-h="${h}"></span>`).join("")}
      </div>
      <div class="iv-loading">Loading the figure…</div>
    </div>
    <div class="iv-foot">
      <span>wheel or two fingers to zoom the view · drag to pan · drag the frame to set the crop · drag Width (or type a %) to change the printed size — pixels stay the same</span>
    </div>`;
  document.body.appendChild(root);

  els = {
    root,
    name: root.querySelector(".iv-name"),
    size: root.querySelector(".iv-size"),
    stage: root.querySelector(".iv-stage"),
    img: root.querySelector(".iv-img"),
    rect: root.querySelector(".iv-rect"),
    loading: root.querySelector(".iv-loading"),
    zoom: root.querySelector(".iv-zoom"),
    range: root.querySelector(".iv-range"),
    widthInput: root.querySelector(".iv-width-input"),
    shades: {
      t: root.querySelector('[data-s="t"]'),
      b: root.querySelector('[data-s="b"]'),
      l: root.querySelector('[data-s="l"]'),
      r: root.querySelector('[data-s="r"]'),
    },
  };

  root.addEventListener("click", onToolbarClick);
  els.range.addEventListener("input", () => {
    els.widthInput.value = els.range.value;
    if (!state.busy) previewWidth(Number(els.range.value) / 100);
  });
  els.range.addEventListener("change", () => commitWidth(els.range.value));
  els.widthInput.addEventListener("input", () => {
    const pct = Number(els.widthInput.value);
    if (Number.isFinite(pct) && pct >= 1 && pct <= 100) {
      els.range.value = String(Math.round(pct));
      if (!state.busy) previewWidth(pct / 100);
    }
  });
  els.widthInput.addEventListener("change", () => commitWidth(els.widthInput.value));
  els.widthInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); commitWidth(els.widthInput.value); }
  });
  els.stage.addEventListener("wheel", onWheel, { passive: false });
  els.stage.addEventListener("pointerdown", onPointerDown);
  els.stage.addEventListener("pointermove", onPointerMove);
  els.stage.addEventListener("pointerup", onPointerUp);
  els.stage.addEventListener("pointercancel", onPointerUp);
  els.stage.addEventListener("dblclick", (e) => {
    e.preventDefault();
    fit();
  });
  document.addEventListener("keydown", onKey);
}

function onKey(e) {
  if (!els || els.root.hidden) return;
  if (e.key === "Escape") { close(); e.preventDefault(); return; }
  if (e.key === "+" || e.key === "=") { zoomStep(1); e.preventDefault(); }
  if (e.key === "-" || e.key === "_") { zoomStep(-1); e.preventDefault(); }
}

function onToolbarClick(e) {
  const button = e.target.closest("[data-act]");
  if (!button) return;
  const act = button.dataset.act;
  if (act === "close") close();
  else if (act === "fit") fit();
  else if (act === "in") zoomStep(1);
  else if (act === "out") zoomStep(-1);
  else if (act === "reset") resetToWholePicture();
  else if (act === "apply") applyCrop();
}

// ---------------------------------------------------------------------------
// drawing
// ---------------------------------------------------------------------------

/** The change in printed width is also a change in the preview's size. */
function widthRatio() {
  if (!state.widthKnown || !(state.baseWidth > 0)) return 1;
  return state.width / state.baseWidth;
}

function viewScale() {
  return state.scale * widthRatio();
}

function render() {
  if (!els) return;
  const { ox, oy } = state;
  const scale = viewScale();
  els.img.style.transform = `translate(${ox}px, ${oy}px) scale(${scale})`;

  const [l, t, r, b] = state.crop;
  const x0 = ox + l * scale;
  const y0 = oy + t * scale;
  const x1 = ox + r * scale;
  const y1 = oy + b * scale;

  const rect = els.rect;
  rect.style.left = `${x0}px`;
  rect.style.top = `${y0}px`;
  rect.style.width = `${Math.max(0, x1 - x0)}px`;
  rect.style.height = `${Math.max(0, y1 - y0)}px`;

  // Four shades rather than one translucent sheet with a hole: a hole needs
  // either clip-path support or a mask, and the four rectangles are exact.
  const W = els.stage.clientWidth;
  const H = els.stage.clientHeight;
  const place = (el, x, y, w, h) => {
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;
    el.style.width = `${Math.max(0, w)}px`;
    el.style.height = `${Math.max(0, h)}px`;
  };
  place(els.shades.t, 0, 0, W, y0);
  place(els.shades.b, 0, y1, W, H - y1);
  place(els.shades.l, 0, y0, x0, y1 - y0);
  place(els.shades.r, x1, y0, W - x1, y1 - y0);

  els.zoom.textContent = `${Math.round(state.scale * 100)}%`;
  els.size.textContent =
    `${Math.round(r - l)} × ${Math.round(b - t)} of ${state.srcW} × ${state.srcH}`;
}

/** Open at 100% view zoom, centred on the stage. */
function defaultView() {
  const W = els.stage.clientWidth;
  const H = els.stage.clientHeight;
  if (!W || !H) return;
  state.scale = 1;
  const s = viewScale();
  state.ox = (W - state.srcW * s) / 2;
  state.oy = (H - state.srcH * s) / 2;
  render();
}

/** Scale the whole source picture so its crop frame sits comfortably inside. */
function fit() {
  const W = els.stage.clientWidth;
  const H = els.stage.clientHeight;
  if (!W || !H) return;
  const pad = 72;
  const [l, t, r, b] = state.crop;
  const w = Math.max(1, r - l);
  const h = Math.max(1, b - t);
  const ratio = widthRatio();
  const fitScale = Math.min((W - pad) / w, (H - pad) / h);
  state.scale = clamp(fitScale / ratio, MIN_SCALE, MAX_SCALE);
  const s = viewScale();
  state.ox = (W - (l + r) * s) / 2;
  state.oy = (H - (t + b) * s) / 2;
  render();
}

function zoomCentre(factor) {
  zoomAt(els.stage.clientWidth / 2, els.stage.clientHeight / 2, factor);
}

/** Zoom in or out by ten percentage points. */
function zoomStep(direction) {
  const cur = state.scale;
  const target = direction > 0
    ? Math.floor(cur * 10 + 1e-6) / 10 + ZOOM_STEP
    : Math.ceil(cur * 10 - 1e-6) / 10 - ZOOM_STEP;
  const next = clamp(Math.round(target * 100) / 100, MIN_SCALE, MAX_SCALE);
  if (Math.abs(next - cur) < 1e-9) return;
  zoomCentre(next / cur);
}

/** Zoom about a point of the stage, so the pixel under the cursor stays put. */
function zoomAt(cx, cy, factor) {
  const before = state.scale;
  const after = clamp(before * factor, MIN_SCALE, MAX_SCALE);
  if (after === before) return;
  const k = after / before;
  state.ox = cx - (cx - state.ox) * k;
  state.oy = cy - (cy - state.oy) * k;
  state.scale = after;
  render();
}

// ---------------------------------------------------------------------------
// gestures: wheel, drag, pinch
// ---------------------------------------------------------------------------

function onWheel(e) {
  e.preventDefault();
  const box = els.stage.getBoundingClientRect();
  // A trackpad reports small deltas, a mouse wheel large ones; the exponential
  // keeps both feeling like the same speed and never overshoots.
  zoomAt(e.clientX - box.left, e.clientY - box.top, Math.exp(-e.deltaY * 0.0015));
}

function localPoint(e) {
  const box = els.stage.getBoundingClientRect();
  return { x: e.clientX - box.left, y: e.clientY - box.top };
}

function onPointerDown(e) {
  if (e.button !== undefined && e.button !== 0 && e.pointerType === "mouse") return;
  els.stage.setPointerCapture(e.pointerId);
  state.pointers.set(e.pointerId, localPoint(e));

  if (state.pointers.size === 2) {
    // A second finger always means "zoom", whatever the first one was doing.
    state.drag = null;
    state.pinch = beginPinch();
    return;
  }
  if (state.pointers.size > 2) return;

  const point = localPoint(e);
  const handle = e.target.closest("[data-h]");
  if (handle) {
    state.drag = { pointerId: e.pointerId, type: "edge", edge: handle.dataset.h,
                   start: point, crop: state.crop.slice() };
  } else if (e.target.closest(".iv-rect")) {
    state.drag = { pointerId: e.pointerId, type: "move", start: point,
                   crop: state.crop.slice() };
  } else {
    state.drag = { pointerId: e.pointerId, type: "pan", start: point,
                   ox: state.ox, oy: state.oy };
  }
}

function onPointerMove(e) {
  if (!state.pointers.has(e.pointerId)) return;
  const point = localPoint(e);
  state.pointers.set(e.pointerId, point);

  if (state.pinch && state.pointers.size >= 2) { updatePinch(); return; }
  const drag = state.drag;
  if (!drag || drag.pointerId !== e.pointerId) return;

  const dx = (point.x - drag.start.x) / viewScale();
  const dy = (point.y - drag.start.y) / viewScale();

  if (drag.type === "pan") {
    state.ox = drag.ox + (point.x - drag.start.x);
    state.oy = drag.oy + (point.y - drag.start.y);
    render();
    return;
  }
  if (drag.type === "move") {
    const [l, t, r, b] = drag.crop;
    let nl = l + dx, nr = r + dx, nt = t + dy, nb = b + dy;
    if (nl < 0) { nr -= nl; nl = 0; }
    if (nr > state.srcW) { nl -= nr - state.srcW; nr = state.srcW; }
    if (nt < 0) { nb -= nt; nt = 0; }
    if (nb > state.srcH) { nt -= nb - state.srcH; nb = state.srcH; }
    state.crop = [nl, nt, nr, nb];
    render();
    return;
  }

  // one edge or corner
  let [l, t, r, b] = drag.crop;
  const edge = drag.edge;
  if (edge.includes("w")) l = clamp(l + dx, 0, r - MIN_CROP);
  if (edge.includes("e")) r = clamp(r + dx, l + MIN_CROP, state.srcW);
  if (edge.includes("n")) t = clamp(t + dy, 0, b - MIN_CROP);
  if (edge.includes("s")) b = clamp(b + dy, t + MIN_CROP, state.srcH);
  state.crop = [l, t, r, b];
  render();
}

function onPointerUp(e) {
  state.pointers.delete(e.pointerId);
  if (state.pointers.size < 2) state.pinch = null;
  if (state.drag && state.drag.pointerId === e.pointerId) state.drag = null;
  if (state.pointers.size === 0) { state.drag = null; state.pinch = null; }
}

function beginPinch() {
  const [a, b] = [...state.pointers.values()];
  return {
    dist: Math.hypot(b.x - a.x, b.y - a.y) || 1,
    mid: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 },
    scale: state.scale, ox: state.ox, oy: state.oy,
  };
}

/** Two fingers: the distance sets the zoom, the midpoint carries the pan. */
function updatePinch() {
  const [a, b] = [...state.pointers.values()];
  const dist = Math.hypot(b.x - a.x, b.y - a.y) || 1;
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  const g = state.pinch;
  const scale = clamp(g.scale * (dist / g.dist), MIN_SCALE, MAX_SCALE);
  const k = scale / g.scale;
  state.scale = scale;
  state.ox = mid.x - (g.mid.x - g.ox) * k;
  state.oy = mid.y - (g.mid.y - g.oy) * k;
  render();
}

// ---------------------------------------------------------------------------
// printed width (scales the figure in its question, not the view)
// ---------------------------------------------------------------------------

function widthPercent() {
  return Math.min(100, Math.max(1, Math.round(state.width * 100)));
}

/** Put the current (or given) percent into both controls. */
function syncWidth(pct = widthPercent()) {
  if (!els) return;
  const value = Math.min(100, Math.max(1, Math.round(Number(pct) || 0)));
  els.range.value = String(value);
  els.widthInput.value = String(value);
  els.range.disabled = !state.widthKnown;
  els.widthInput.disabled = !state.widthKnown;
}

/** Live preview: resize the figure's drawing around the stage centre. */
function previewWidth(width) {
  if (!(width > 0) || !state.widthKnown) return;
  const old = state.width;
  if (Math.abs(old - width) < 1e-6) return;
  if (old > 0) {
    const k = width / old;
    const cx = els.stage.clientWidth / 2;
    const cy = els.stage.clientHeight / 2;
    state.ox = cx - (cx - state.ox) * k;
    state.oy = cy - (cy - state.oy) * k;
  }
  state.width = width;
  render();
}

async function commitWidth(raw) {
  const pct = Math.round(Number(raw));
  if (!Number.isFinite(pct) || pct < 1 || pct > 100 || !state.widthKnown || state.busy) {
    syncWidth();
    return;
  }
  const width = pct / 100;
  syncWidth(pct);
  previewWidth(width);
  if (Math.abs(state.committedWidth - width) < 0.0005) return;
  const before = state.committedWidth;
  state.busy = true;
  try {
    const res = await api.setImageWidth(state.path, width);
    state.committedWidth = res.width;
    previewWidth(res.width);
    syncWidth();
    refreshFigures(state.path, res.width);
    window.dispatchEvent(new CustomEvent("bank:changed"));
    toast(`Figure width set to ${Math.round(res.width * 100)}% of the line (pixels unchanged)`);
  } catch (err) {
    state.committedWidth = before;
    previewWidth(before);
    syncWidth();
    toast(String(err.message || err));
  } finally {
    state.busy = false;
  }
}

// ---------------------------------------------------------------------------
// open / apply / close
// ---------------------------------------------------------------------------

function loadImage(url) {
  return new Promise((resolve, reject) => {
    els.img.onload = () => resolve();
    els.img.onerror = () => reject(new Error("the figure could not be loaded"));
    els.img.src = url;
  });
}

export async function open(path) {
  if (!els) build();
  state.path = path;
  state.pointers.clear();
  state.drag = null;
  state.pinch = null;
  els.loading.hidden = false;
  els.root.hidden = false;
  document.body.classList.add("iv-open");
  els.name.textContent = path.split("/").pop();

  try {
    const meta = await api.imageMeta(path);
    state.srcW = meta.source_width;
    state.srcH = meta.source_height;
    state.crop = meta.crop.slice();
    state.widthKnown = typeof meta.width === "number";
    state.width = state.widthKnown ? meta.width : 0.5;
    state.baseWidth = state.width;
    state.committedWidth = state.width;
    syncWidth();
    // The browser caches images for ever; a crop changed in another window has
    // to be re-fetched, so the source URL carries a one-time stamp.
    await loadImage(`${meta.source_url}&v=${Date.now()}`);
    els.loading.hidden = true;
    defaultView();
  } catch (err) {
    close();
    toast(String(err.message || err));
  }
}

function close() {
  if (!els) return;
  els.root.hidden = true;
  els.img.removeAttribute("src");
  document.body.classList.remove("iv-open");
  state.drag = null;
  state.pinch = null;
  state.pointers.clear();
}

async function resetToWholePicture() {
  if (state.busy) return;
  state.busy = true;
  try {
    const res = await api.resetImageCrop(state.path);
    state.crop = res.crop.slice();
    state.srcW = Math.max(state.srcW, res.crop[2]);
    state.srcH = Math.max(state.srcH, res.crop[3]);
    fit();
    refreshFigures(state.path);
    toast("Whole picture restored");
  } catch (err) {
    toast(String(err.message || err));
  } finally {
    state.busy = false;
  }
}

async function applyCrop() {
  if (state.busy) return;
  const crop = state.crop.map(v => Math.round(v));
  state.busy = true;
  try {
    const res = await api.cropImage(state.path, crop);
    refreshFigures(state.path);
    close();
    toast(`Cropped to ${res.width} × ${res.height}`);
    window.dispatchEvent(new CustomEvent("bank:changed"));
  } catch (err) {
    toast(String(err.message || err));
  } finally {
    state.busy = false;
  }
}

/** Re-fetch the cropped file (or apply a new printed width) wherever it is on screen. */
function refreshFigures(path, width) {
  document.querySelectorAll("img").forEach(img => {
    if (mediaPathOf(img.getAttribute("src")) !== path) return;
    if (width != null) {
      // Printed width lives in the question's LaTeX and the preview's inline
      // width; the picture file itself is unchanged, so no refetch is needed.
      const pct = Math.min(100, Math.max(1, Math.round(width * 100)));
      img.style.width = `${pct}%`;
      return;
    }
    const url = new URL(img.getAttribute("src"), location.href);
    url.searchParams.set("v", String(Date.now()));
    img.src = url.pathname + url.search;
  });
}

// ---------------------------------------------------------------------------
// wiring
// ---------------------------------------------------------------------------

export function init() {
  if (els) return;
  build();

  // Every rendered figure is a way into the viewer: one listener for the whole
  // page beats threading a callback through browse, compose, author and edit.
  document.addEventListener("click", (e) => {
    if (e.target.closest(".iv")) return;
    const img = e.target.closest("img");
    if (!img || !img.classList.contains("qfig")) return;
    const path = mediaPathOf(img.getAttribute("src"));
    if (!path) return;
    e.preventDefault();
    open(path);
  });
}
