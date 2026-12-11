// Shared set-up for Invisium demos: renderer, lights, drag-to-orbit, visibility-aware loop, reduced-motion handling.
import * as THREE from "three";

export function hasWebGL() {
  try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; }
}

export function createStage(el, { fov = 32, pos = [0, 2.2, 9], target = [0, 0, 0] } = {}) {
  // #capture: full-frame stage used once to make the demo's card image (no page chrome)
  if (location.hash === "#capture") {
    document.documentElement.style.background = "#07080B";
    Object.assign(el.style, { position: "fixed", inset: "0", zIndex: "999", borderRadius: "0", border: "0", aspectRatio: "auto", minHeight: "0" });
    el.querySelectorAll(".demo-hud").forEach((h) => h.remove());
  }
  if (!hasWebGL()) {
    el.insertAdjacentHTML("beforeend", '<div class="fallback">Your browser has WebGL turned off, so this 3D demo cannot run. The explanation below covers the same ideas.</div>');
    return null;
  }
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  el.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(fov, 16 / 9, 0.1, 100);
  const tgt = new THREE.Vector3(...target);
  // lighting: one motivated warm key, a cool rim, low ambient (dark, premium, filmed rather than drawn)
  scene.add(new THREE.HemisphereLight(0xaeb4bb, 0x07080b, 0.55));
  const key = new THREE.DirectionalLight(0xfff1d6, 2.4); key.position.set(4, 6, 5); scene.add(key);
  const rim = new THREE.DirectionalLight(0x46d2ff, 0.9); rim.position.set(-6, 2, -4); scene.add(rim);

  // drag to orbit (yaw/pitch around the target), clamped and gentle
  const base = new THREE.Vector3(...pos).sub(tgt);
  const r0 = base.length();
  let yaw = Math.atan2(base.x, base.z), pitch = Math.asin(base.y / r0);
  const place = () => {
    camera.position.set(tgt.x + r0 * Math.cos(pitch) * Math.sin(yaw), tgt.y + r0 * Math.sin(pitch), tgt.z + r0 * Math.cos(pitch) * Math.cos(yaw));
    camera.lookAt(tgt);
  };
  place();
  let drag = null;
  const cv = renderer.domElement;
  cv.style.touchAction = "pan-y";
  cv.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, yaw, pitch }; cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", (e) => {
    if (!drag) return;
    yaw = drag.yaw - (e.clientX - drag.x) * 0.006;
    pitch = Math.max(-0.2, Math.min(1.1, drag.pitch + (e.clientY - drag.y) * 0.004));
    place(); stage.requestFrame();
  });
  const end = () => { drag = null; };
  cv.addEventListener("pointerup", end); cv.addEventListener("pointercancel", end);

  const resize = () => {
    const w = el.clientWidth, h = el.clientHeight;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); stage.requestFrame();
  };
  new ResizeObserver(resize).observe(el);

  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let running = !reduce, visible = true, raf = 0, last = performance.now();
  const stage = {
    THREE, scene, camera, renderer, reduce,
    update: (dt) => {},
    get running() { return running; },
    setRunning(v) { running = v; last = performance.now(); loop(); },
    requestFrame() { if (!raf) raf = requestAnimationFrame(tick); },
  };
  function tick(now) {
    raf = 0;
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    stage.update(running ? dt : 0);
    renderer.render(scene, camera);
    if (running && visible && !document.hidden) raf = requestAnimationFrame(tick);
  }
  function loop() { stage.requestFrame(); }
  new IntersectionObserver((en) => { visible = en[0].isIntersecting; if (visible) loop(); }).observe(el);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) { last = performance.now(); loop(); } });
  resize();
  return stage;
}

export function bindPlay(stage) {
  const b = document.getElementById("play");
  if (!b) return;
  const sync = () => { b.setAttribute("aria-pressed", stage.running ? "true" : "false"); b.textContent = stage.running ? "Running" : "Paused · press to run"; };
  b.addEventListener("click", () => { stage.setRunning(!stage.running); sync(); });
  sync();
}

export const fmt = (n, d = 0) => n.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
