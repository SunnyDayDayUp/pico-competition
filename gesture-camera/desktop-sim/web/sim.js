// Desktop gesture simulator front-end.
// Webcam → MediaPipe HandLandmarker (21 landmarks/hand) → map to the 6 joints gesture-core needs
// → POST to the Kotlin server (which runs the same gesture-core as the PICO app) → draw result.
//
// Coordinate convention (same as the PICO app): viewer at the origin, looking down -Z, +Y up,
// meters. The webcam stands in for the viewer's eye; the image is mirrored so it feels like
// looking through your own hands.
import { FilesetResolver, HandLandmarker } from "./vendor/vision_bundle.mjs";

const video = document.getElementById("video");
const canvas = document.getElementById("view");
const ctx = canvas.getContext("2d");
const ui = {
  status: document.getElementById("status"),
  state: document.getElementById("state"),
  hands: document.getElementById("hands"),
  fov: document.getElementById("fov"),
  fovVal: document.getElementById("fovVal"),
  record: document.getElementById("record"),
  reset: document.getElementById("reset"),
  lockLevel: document.getElementById("lockLevel"),
  gallery: document.getElementById("gallery"),
  modeTabs: document.getElementById("modeTabs"),
  cardPanel: document.getElementById("cardPanel"),
  cardShapes: document.getElementById("cardShapes"),
  cardFocals: document.getElementById("cardFocals"),
  cardAnchors: document.getElementById("cardAnchors"),
  cardHome: document.getElementById("cardHome"),
};

// Card mode (CardController in gesture-core): shapes and focal presets offered in the UI.
const CARD_SHAPES = ["RECT", "SQUARE", "ROUNDED_RECT", "CIRCLE", "HEART", "STAR", "HEXAGON", "TREE"];
const CARD_FOCALS = [24, 35, 50, 70];
let mode = "gesture";

const AMBER = "#ffb000";
const SHAPE_NAMES = { RECT: "矩形", SQUARE: "正方形", ROUNDED_RECT: "圆角矩形", CIRCLE: "圆形",
  TRIANGLE: "三角形", DIAMOND: "菱形", HEART: "爱心", STAR: "星形", HEXAGON: "六边形", TREE: "圣诞树" };
// MediaPipe landmark ids → the joints gesture-core uses (see FrameCodec.kt for order).
// Joints highlighted on screen (thumb and index); all 21 are sent (FrameCodec.kt).
const JOINTS = [2, 3, 4, 5, 6, 8];
const BONES = [[0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],[10,11],[11,12],
  [9,13],[13,14],[14,15],[15,16],[13,17],[0,17],[17,18],[18,19],[19,20]];

let lastPhase = null, bootId = null, stale = false;
let landmarker, lastResult = null, inFlight = false, recording = false, flashUntil = 0;

function focalPx() {
  const hfov = (Number(ui.fov.value) * Math.PI) / 180;
  return canvas.width / 2 / Math.tan(hfov / 2);
}

// --- 3D reconstruction -------------------------------------------------------------------
// Each hand's shape comes from MediaPipe world landmarks (metric, hand-centred). Its position
// comes from the wrist's image position plus a depth estimated from the real vs. pixel palm size.
function handTo3D(image, world) {
  // Every joint is placed ON its own pixel ray, so the 3D hand projects exactly onto the video
  // (what the eye sees). Only depth is estimated: wrist depth from real vs. pixel palm size, plus
  // MediaPipe's metric relative depth per joint (smaller z = closer to the camera).
  const W = canvas.width, H = canvas.height, f = focalPx();
  const px = (i) => [(1 - image[i].x) * W, image[i].y * H]; // mirrored pixels
  const [wx, wy] = px(0), [mx, my] = px(5);
  const palmPx = Math.hypot(mx - wx, my - wy);
  const palmM = Math.hypot(world[5].x - world[0].x, world[5].y - world[0].y, world[5].z - world[0].z);
  const depth = Math.min(1.2, Math.max(0.15, (f * palmM) / Math.max(palmPx, 1)));
  return world.map((p, i) => {
    const d = depth + (p.z - world[0].z);
    const [x, y] = px(i);
    return [((x - W / 2) / f) * d, (-(y - H / 2) / f) * d, -d];
  });
}

function project([x, y, z]) {
  const f = focalPx();
  return [canvas.width / 2 + (f * x) / -z, canvas.height / 2 - (f * y) / -z];
}

// Left/right by on-screen position (mirrored view). With one hand, MediaPipe's label is used;
// it assumes mirrored input, so on raw webcam frames it is swapped.
function assignHands(result) {
  const hands = result.landmarks.map((lm, i) => ({
    image: lm,
    pts: handTo3D(lm, result.worldLandmarks[i]),
    label: result.handedness[i]?.[0]?.categoryName,
  }));
  if (hands.length >= 2) {
    hands.sort((a, b) => (1 - a.image[0].x) - (1 - b.image[0].x));
    return { left: hands[0], right: hands[1] };
  }
  if (hands.length === 1) return hands[0].label === "Left" ? { right: hands[0] } : { left: hands[0] };
  return {};
}

function encodeHand(h) {
  return h ? h.pts.flatMap((p) => p.map((v) => v.toFixed(4))).join(",") : "-";
}

// --- diagnostics (display only; the decision is made by gesture-core) -------------------------
function diag(h) {
  if (!h) return "未检测到";
  const sub = (a, b) => a.map((v, k) => v - b[k]);
  const len = (v) => Math.hypot(...v);
  const ang = (a, b) => (Math.acos(Math.min(1, Math.max(-1,
    a.reduce((s, v, k) => s + v * b[k], 0) / (len(a) * len(b))))) * 180) / Math.PI;
  const straight = (a, b, c) => len(sub(c, a)) / (len(sub(b, a)) + len(sub(c, b)));
  const p = h.pts;
  return `夹角 ${ang(sub(p[4], p[2]), sub(p[8], p[5])).toFixed(0)}°  ` +
    `拇指直度 ${straight(p[2], p[3], p[4]).toFixed(2)}  食指直度 ${straight(p[5], p[6], p[8]).toFixed(2)}  ` +
    `距离 ${(-p[0][2] * 100).toFixed(0)}cm`;
}

// --- drawing --------------------------------------------------------------------------------
function drawVideo() {
  ctx.save();
  ctx.translate(canvas.width, 0);
  ctx.scale(-1, 1);
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  ctx.restore();
}

function drawHand(h, color) {
  const W = canvas.width, H = canvas.height;
  const pt = (i) => [(1 - h.image[i].x) * W, h.image[i].y * H];
  ctx.strokeStyle = color; ctx.lineWidth = 2;
  for (const [a, b] of BONES) { ctx.beginPath(); ctx.moveTo(...pt(a)); ctx.lineTo(...pt(b)); ctx.stroke(); }
  for (const i of JOINTS) { ctx.fillStyle = color; ctx.beginPath(); ctx.arc(...pt(i), 4, 0, 7); ctx.fill(); }
}

function corners(fr) {
  const add = (a, b, s) => a.map((v, k) => v + b[k] * s);
  const c = fr.c, hw = fr.w / 2, hh = fr.h / 2;
  return [add(add(c, fr.r, -hw), fr.u, hh), add(add(c, fr.r, hw), fr.u, hh),
          add(add(c, fr.r, hw), fr.u, -hh), add(add(c, fr.r, -hw), fr.u, -hh)].map(project);
}

function drawFrame(res) {
  if (res?.mode === "card") return drawCard(res);
  if (res?.phase === "REARM") {
    ctx.fillStyle = "rgba(0,0,0,0.55)"; ctx.fillRect(canvas.width / 2 - 150, 16, 300, 36);
    ctx.fillStyle = "#fff"; ctx.font = "16px -apple-system, 'PingFang SC'"; ctx.textAlign = "center";
    ctx.fillText("已拍摄 · 松开手势后可再拍", canvas.width / 2, 40); ctx.textAlign = "start";
  }
  if (!res?.frame) return;
  drawOutline(res.frame, res.state === "LOCKED", res.phase === "COUNTDOWN" ? res.progress : null);
  // Aim progress (white, along the outline): fills while the frame is held steady, rewinds while
  // it is being adjusted; the frame locks when it is full.
  if (res.phase === "TRACKING" && res.state === "PREVIEW" && res.aim > 0) {
    strokeAlong((res.frame.pts || []).map(project), res.aim, "rgba(255,255,255,0.95)", 4);
  }
}

/**
 * Draws any frame shape from its outline points (computed in Kotlin: ShapeOutlines), with the
 * level/tilt label and, during the countdown, a progress stroke running once around the outline.
 * Shared by gesture mode and card mode.
 */
function drawOutline(frame, locked, progress, extraLabel, labelOverride) {
  const pts = corners(frame);
  const outline = (frame.pts || []).map(project);
  ctx.lineWidth = 2;
  ctx.strokeStyle = locked ? AMBER : "rgba(255,255,255,0.7)";
  ctx.beginPath(); outline.forEach((p, i) => (i ? ctx.lineTo(...p) : ctx.moveTo(...p))); ctx.closePath(); ctx.stroke();
  const res = { frame, progress };
  // Level / tilt indicator next to the frame's top-left corner, so the user knows before the
  // shutter fires whether the frame is level (snapped) or deliberately tilted.
  const kindName = SHAPE_NAMES[frame.kind] || frame.kind;
  const label = labelOverride != null ? labelOverride : res.frame.tilt === 0 ? `${kindName} · 水平` : `${kindName} · ${res.frame.tilt > 0 ? "↺" : "↻"} 倾斜 ${Math.round(Math.abs(res.frame.tilt))}°`;
  ctx.font = labelOverride != null ? "13px ui-monospace, Menlo, monospace" : "13px -apple-system, 'PingFang SC'";
  ctx.fillStyle = locked ? AMBER : "rgba(255,255,255,0.9)";
  ctx.fillText(extraLabel ? `${label}  ${extraLabel}` : label, pts[0][0] + 4, pts[0][1] - 6);
  if (progress != null) strokeAlong(outline, progress, AMBER, 5);
}

/** Strokes the first `progress` (0..1) of a closed projected outline, starting at its first point. */
function strokeAlong(outline, progress, color, width) {
  if (outline.length < 2 || progress <= 0) return;
  const n = outline.length;
  const per = outline.map((p, i) => Math.hypot(outline[(i + 1) % n][0] - p[0], outline[(i + 1) % n][1] - p[1]));
  let left = per.reduce((a, b) => a + b) * Math.min(1, progress);
  ctx.lineWidth = width; ctx.strokeStyle = color; ctx.beginPath(); ctx.moveTo(...outline[0]);
  for (let i = 0; i < n && left > 0; i++) {
    const a = outline[i], b = outline[(i + 1) % n], t = per[i] > 0 ? Math.min(1, left / per[i]) : 1;
    ctx.lineTo(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t); left -= per[i];
  }
  ctx.stroke();
}

/**
 * Card mode: outline (white; amber while grabbed or pressed), equivalent focal at the top-left
 * corner, drag handle at the top-right corner, shutter cable + button below, pinch points.
 * All positions come from gesture-core (world space) and are projected here.
 */
function drawCard(res) {
  const c = res.card, fr = res.frame;
  if (!c || !fr) return;
  const active = c.grab !== "NONE" || c.pressed;
  const focal = `${Math.round(c.focal)}mm${c.inRange ? "" : " · 超出 24–70"}`;
  drawOutline(fr, active, null, null, c.anchor === "WORLD" ? `≈${focal}` : focal);

  // Drag handle: small rounded square with grip lines.
  const [hx, hy] = project(c.handle);
  const grabbed = c.grab !== "NONE";
  ctx.fillStyle = grabbed ? "rgba(255,176,0,0.35)" : "rgba(0,0,0,0.35)";
  ctx.strokeStyle = grabbed ? AMBER : "rgba(255,255,255,0.85)"; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.roundRect(hx - 9, hy - 9, 18, 18, 4); ctx.fill(); ctx.stroke();
  ctx.beginPath();
  for (const d of [-4, 0, 4]) { ctx.moveTo(hx - 5, hy + d); ctx.lineTo(hx + 5, hy + d); }
  ctx.stroke();

  // Shutter cable: a soft curve with a slight sway (visual only), then the button.
  const top = project(c.cableTop), btn = project(c.button);
  const rPx = Math.max(6, (focalPx() * c.buttonR) / -c.button[2]);
  const sway = Math.sin(performance.now() / 600) * 6;
  ctx.strokeStyle = "rgba(255,255,255,0.75)"; ctx.lineWidth = 1.5;
  ctx.beginPath(); ctx.moveTo(...top);
  ctx.quadraticCurveTo(top[0] + sway, (top[1] + btn[1]) / 2 + 6, btn[0], btn[1] - rPx * 0.9);
  ctx.stroke();
  // Cylindrical button seen slightly from above: body + top face; the top face sinks when pressed.
  const sink = c.press * rPx * 0.45, bodyH = rPx * 0.6;
  const col = c.pressed ? AMBER : "rgba(255,255,255,0.9)";
  ctx.fillStyle = "rgba(40,40,40,0.85)"; ctx.strokeStyle = col;
  ctx.beginPath(); ctx.ellipse(btn[0], btn[1] + bodyH * 0.5, rPx, rPx * 0.35, 0, 0, Math.PI); ctx.lineTo(btn[0] - rPx, btn[1] - bodyH * 0.5 + sink);
  ctx.ellipse(btn[0], btn[1] - bodyH * 0.5 + sink, rPx, rPx * 0.35, 0, Math.PI, 0, true); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = c.pressed ? AMBER : "#ddd";
  ctx.beginPath(); ctx.ellipse(btn[0], btn[1] - bodyH * 0.5 + sink, rPx, rPx * 0.35, 0, 0, 2 * Math.PI); ctx.fill();

  // Pinch points: amber dot while pinched, white ring otherwise.
  for (const h of ["LEFT", "RIGHT"]) {
    const p = c.pinch?.[h];
    if (!p) continue;
    const [x, y] = project(p.p);
    ctx.beginPath(); ctx.arc(x, y, p.on ? 7 : 5, 0, 2 * Math.PI);
    if (p.on) { ctx.fillStyle = AMBER; ctx.fill(); } else { ctx.strokeStyle = "rgba(255,255,255,0.8)"; ctx.lineWidth = 1.5; ctx.stroke(); }
  }
}

// --- simulated capture --------------------------------------------------------------------
// Crops the (mirrored) webcam frame to the frozen region — stands in for the SpatialML camera
// image on the real device.
async function capture(frame) {
  // corners(): top-left, top-right, bottom-right, bottom-left (canvas pixels). The frame may be
  // tilted: crop the rotated rectangle and save it upright.
  const [tl, tr, , bl] = corners(frame);
  const w = Math.hypot(tr[0] - tl[0], tr[1] - tl[1]), h = Math.hypot(bl[0] - tl[0], bl[1] - tl[1]);
  if (w < 4 || h < 4) return;
  const angle = Math.atan2(tr[1] - tl[1], tr[0] - tl[0]);
  // Crop from the camera's native resolution, not the smaller on-screen canvas.
  const vw = video.videoWidth, vh = video.videoHeight, k = vw / canvas.width;
  const full = document.createElement("canvas");
  full.width = vw; full.height = vh;
  const fctx = full.getContext("2d");
  fctx.translate(vw, 0); fctx.scale(-1, 1); fctx.drawImage(video, 0, 0, vw, vh);
  const out = document.createElement("canvas");
  out.width = Math.round(w * k); out.height = Math.round(h * k);
  const octx = out.getContext("2d");
  octx.rotate(-angle);
  octx.translate(-tl[0] * k, -tl[1] * k); // canvas and video share the 16:9 aspect
  octx.drawImage(full, 0, 0);
  // Non-rectangular shapes become stickers: keep only the inside of the outline (transparent
  // outside), using the same outline points the viewfinder draws.
  if (frame.kind && frame.kind !== "RECT" && frame.kind !== "SQUARE" && frame.pts) {
    octx.globalCompositeOperation = "destination-in";
    octx.beginPath();
    frame.pts.map(project).forEach((p, i) => (i ? octx.lineTo(p[0] * k, p[1] * k) : octx.moveTo(p[0] * k, p[1] * k)));
    octx.closePath(); octx.fill();
    octx.globalCompositeOperation = "source-over";
  }
  const blob = await new Promise((r) => out.toBlob(r, "image/png"));
  await fetch("/api/photo", { method: "POST", body: blob });
  const img = document.createElement("img");
  img.src = URL.createObjectURL(blob);
  ui.gallery.prepend(img);
  flashUntil = performance.now() + 120;
}

// --- main loop ------------------------------------------------------------------------------
async function send(hands) {
  if (inFlight) return;
  inFlight = true;
  try {
    const body = `t=${Date.now()};L=${encodeHand(hands.left)};R=${encodeHand(hands.right)}`;
    const res = await (await fetch("/api/frame", { method: "POST", body })).json();
    lastResult = res;
    // Server restarted (code updated) since this tab loaded → this tab runs old code.
    if (bootId && res.boot && res.boot !== bootId && !stale) {
      stale = true;
      ui.status.textContent = "⚠️ 模拟器已更新，请按 Cmd+Shift+R 刷新页面";
      ui.status.style.color = "#ff6b6b";
    }
    if (res.capture && res.frame) {
      // Card mode: save the annotated view at the moment of the shot (agent-readable, like the
      // gesture-mode lock snapshot). toBlob copies the canvas now, before the flash is drawn.
      if (res.mode === "card") canvas.toBlob((b) => fetch("/api/snapshot?kind=card", { method: "POST", body: b }), "image/png");
      capture(res.frame);
    }
    if (res.mode === "card" && res.card) highlightCard({ focal: res.card.focal, anchor: res.card.anchor });
  } catch (e) {
    ui.status.textContent = "服务器连接失败：" + e;
  } finally {
    inFlight = false;
  }
}

function loop() {
  if (video.readyState >= 2) {
    const result = landmarker.detectForVideo(video, performance.now());
    const hands = assignHands(result);
    send(hands);
    drawVideo();
    if (hands.left) drawHand(hands.left, "#4fc3f7");
    if (hands.right) drawHand(hands.right, "#81c784");
    drawFrame(lastResult);
    // At the moment of lock, save the annotated view (hands + outline) for the agent to inspect.
    if (lastResult?.phase === "COUNTDOWN" && lastPhase !== "COUNTDOWN") {
      canvas.toBlob((b) => fetch("/api/snapshot", { method: "POST", body: b }), "image/png");
    }
    lastPhase = lastResult?.phase;
    if (performance.now() < flashUntil) { ctx.fillStyle = "rgba(255,255,255,0.8)"; ctx.fillRect(0, 0, canvas.width, canvas.height); }
    const r = lastResult;
    const GRAB = { NONE: "—", DRAG: "拖动", SCALE: "双手缩放" };
    ui.state.textContent = r?.mode === "card" && r.card
      ? `模式   卡片 · ${r.card.anchor === "HEAD" ? "(a) 跟着头走" : "(b) 摆在世界里"}\n形状   ${SHAPE_NAMES[r.frame.kind] || r.frame.kind}\n` +
        `焦段   ${r.card.focal.toFixed(1)} mm${r.card.inRange ? "" : "（超出 24–70）"}\n` +
        `尺寸   ${(r.frame.w * 100).toFixed(1)} × ${(r.frame.h * 100).toFixed(1)} cm\n` +
        `手     ${GRAB[r.card.grab]}${r.card.grabHands.length ? " (" + r.card.grabHands.map((h) => (h === "LEFT" ? "左" : "右")).join("+") + ")" : ""}\n` +
        `按钮   ${r.card.pressed ? "按下 " + Math.round(r.card.press * 100) + "%" : "—"}`
      : r ? `phase  ${r.phase}\nstate  ${r.state}\n` + (r.frame ? `size   ${(r.frame.w * 100).toFixed(1)} × ${(r.frame.h * 100).toFixed(1)} cm\ntilt   ${r.frame.tilt === 0 ? "水平（已自动摆正）" : (r.frame.tilt > 0 ? "逆时针 " : "顺时针 ") + Math.abs(r.frame.tilt).toFixed(1) + "°"}` : "size   —")
      : "—";
    ui.hands.textContent = `左手(蓝)  ${diag(hands.left)}\n右手(绿)  ${diag(hands.right)}`;
  }
  requestAnimationFrame(loop);
}

async function init() {
  ui.fov.oninput = () => (ui.fovVal.textContent = ui.fov.value + "°");
  // Lock-level setting: remembered in this browser, sent to the server on load and on change.
  ui.lockLevel.checked = localStorage.getItem("lockLevel") === "1";
  const sendSettings = () => fetch(`/api/settings?lockLevel=${ui.lockLevel.checked ? 1 : 0}`, { method: "POST" });
  ui.lockLevel.onchange = () => { localStorage.setItem("lockLevel", ui.lockLevel.checked ? "1" : "0"); sendSettings(); };
  await sendSettings();
  ui.reset.onclick = () => fetch("/api/reset", { method: "POST" });
  ui.record.onclick = async () => {
    recording = !recording;
    try {
      const r = await (await fetch(`/api/record?on=${recording ? 1 : 0}`, { method: "POST" })).json();
      ui.status.textContent = r.recording ? "正在录制片段：" + r.path : "片段已保存";
    } catch (e) { ui.status.textContent = "录制请求失败：" + e; }
    ui.record.classList.toggle("on", recording);
    ui.record.textContent = recording ? "■ 停止录制" : "● 录制关节数据";
  };

  await initCardUi();

  bootId = (await (await fetch("/api/hello?page=" + Date.now())).json()).boot;
  const fileset = await FilesetResolver.forVisionTasks("./vendor/wasm");
  landmarker = await HandLandmarker.createFromOptions(fileset, {
    baseOptions: { modelAssetPath: "./models/hand_landmarker.task" },
    runningMode: "VIDEO",
    numHands: 2,
  });
  const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 1280, height: 720 } });
  video.srcObject = stream;
  await video.play();
  ui.status.textContent = "就绪：把双手放到摄像头前";
  loop();
}

// --- mode tabs and card controls -------------------------------------------------------------
function setModeUi(m) {
  mode = m;
  for (const b of ui.modeTabs.querySelectorAll("button")) b.classList.toggle("sel", b.dataset.mode === m);
  ui.cardPanel.style.display = m === "card" ? "" : "none";
  for (const el of document.querySelectorAll(".gestureOnly")) el.style.display = m === "card" ? "none" : "";
}

function highlightCard(s) {
  if (s.shape) for (const b of ui.cardShapes.children) b.classList.toggle("sel", b.dataset.shape === s.shape);
  if (s.focal != null) for (const b of ui.cardFocals.children) b.classList.toggle("sel", Math.abs(Number(b.dataset.focal) - s.focal) < 0.5);
  if (s.anchor) for (const b of ui.cardAnchors.children) b.classList.toggle("sel", b.dataset.anchor === s.anchor);
}

// Sends card settings (remembered in this browser) and updates the buttons from the reply.
async function cardRequest(params) {
  const q = new URLSearchParams(params).toString();
  const s = await (await fetch("/api/card?" + q, { method: "POST" })).json();
  if (s.shape) {
    localStorage.setItem("cardShape", s.shape);
    localStorage.setItem("cardAnchor", s.anchor);
    if (params.focal) localStorage.setItem("cardFocal", String(params.focal));
    highlightCard(s);
  }
  return s;
}

async function setMode(m) {
  localStorage.setItem("mode", m);
  const r = await (await fetch("/api/mode?m=" + m, { method: "POST" })).json();
  setModeUi(r.mode);
}

async function initCardUi() {
  for (const k of CARD_SHAPES) {
    const b = document.createElement("button");
    b.dataset.shape = k; b.textContent = SHAPE_NAMES[k];
    b.onclick = () => cardRequest({ shape: k });
    ui.cardShapes.append(b);
  }
  for (const f of CARD_FOCALS) {
    const b = document.createElement("button");
    b.dataset.focal = f; b.textContent = f + "mm";
    b.onclick = () => cardRequest({ focal: f });
    ui.cardFocals.append(b);
  }
  for (const b of ui.cardAnchors.children) b.onclick = () => cardRequest({ anchor: b.dataset.anchor });
  ui.cardHome.onclick = () => cardRequest({ reset: 1 });
  for (const b of ui.modeTabs.querySelectorAll("button")) b.onclick = () => setMode(b.dataset.mode);
  // Keyboard fallback for the shutter cable (card mode only).
  window.addEventListener("keydown", (e) => {
    if (e.code !== "Space" || mode !== "card") return;
    e.preventDefault();
    document.activeElement?.blur?.(); // otherwise Space would also click the focused button
    if (!e.repeat) fetch("/api/card?shutter=1", { method: "POST" });
  });
  window.addEventListener("keyup", (e) => { if (e.code === "Space" && mode === "card") e.preventDefault(); });
  // Restore this browser's last mode and card settings on the (possibly restarted) server.
  const saved = { shape: localStorage.getItem("cardShape") || "RECT", anchor: localStorage.getItem("cardAnchor") || "HEAD" };
  const focal = localStorage.getItem("cardFocal");
  await cardRequest(focal ? { ...saved, focal } : saved);
  await setMode(localStorage.getItem("mode") === "card" ? "card" : "gesture");
}

init().catch((e) => (ui.status.textContent = "启动失败：" + e));
