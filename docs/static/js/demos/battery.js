// Lithium-ion cell demo: schematic cross-section with ions in the electrolyte and electrons in the external circuit.
import * as THREE from "three";
import { createStage, bindPlay, fmt } from "./common.js?v=2";

const el = document.getElementById("stage");
const stage = createStage(el, { fov: 30, pos: [0, 1.6, 11.5], target: [0, 0.45, 0] });
const N_ION = 50;                                            // 40 of 50 start in the graphite: exactly 80%
const RATES = { 1: "Trickle", 2: "Gentle", 3: "Normal", 4: "Fast", 5: "Very fast" };

if (stage) {
  const { scene } = stage;
  const $ = (id) => document.getElementById(id);
  const W = 7.2, H = 3.2, D = 1.6;
  const AX = -2.55, CX = 2.55, SEP = 0;         // electrode centres, separator plane
  const mat = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, metalness: 0.2, roughness: 0.6, ...o });

  // casing (glass-like shell, open front so the inside reads)
  const shell = new THREE.Mesh(new THREE.BoxGeometry(W + 0.3, H + 0.3, D), new THREE.MeshPhysicalMaterial({ color: 0x15171c, metalness: 0.1, roughness: 0.15, transmission: 0, transparent: true, opacity: 0.18 }));
  scene.add(shell);
  const electrolyte = new THREE.Mesh(new THREE.BoxGeometry(W, H, D * 0.9), mat(0x12404d, { transparent: true, opacity: 0.32, roughness: 0.2 }));
  electrolyte.renderOrder = 2; scene.add(electrolyte);

  // anode: stacked graphite sheets
  const anode = new THREE.Group(); anode.position.x = AX; scene.add(anode);
  for (let i = 0; i < 7; i++) {
    const s = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.07, D * 0.85), mat(0x5a6069, { metalness: 0.35, roughness: 0.5 }));
    s.position.y = -1.3 + i * 0.43; anode.add(s);
  }
  // cathode: layered oxide drawn as a lattice of gold-toned blocks
  const cathode = new THREE.Group(); cathode.position.x = CX; scene.add(cathode);
  for (let i = 0; i < 7; i++) {
    const s = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.11, D * 0.85), mat(0xa8823f, { metalness: 0.4, roughness: 0.45 }));
    s.position.y = -1.3 + i * 0.43; cathode.add(s);
  }
  // current collectors (copper on the anode, aluminium on the cathode)
  const cu = new THREE.Mesh(new THREE.BoxGeometry(0.08, H, D * 0.9), mat(0xb87333, { metalness: 0.9, roughness: 0.3 })); cu.position.x = AX - 0.95; scene.add(cu);
  const al = new THREE.Mesh(new THREE.BoxGeometry(0.08, H, D * 0.9), mat(0xc9ccd1, { metalness: 0.9, roughness: 0.3 })); al.position.x = CX + 0.95; scene.add(al);
  // separator: thin porous membrane
  const sep = new THREE.Mesh(new THREE.BoxGeometry(0.1, H, D * 0.9), new THREE.MeshStandardMaterial({ color: 0x8a929c, roughness: 0.85, emissive: 0x3aa9e8, emissiveIntensity: 0.12 }));
  sep.position.x = SEP; scene.add(sep);

  // external circuit: a wire over the top with a load/charger box in the middle
  const wirePts = [new THREE.Vector3(AX - 0.95, H / 2, 0), new THREE.Vector3(AX - 0.95, H / 2 + 1.1, 0), new THREE.Vector3(CX + 0.95, H / 2 + 1.1, 0), new THREE.Vector3(CX + 0.95, H / 2, 0)];
  const wirePath = new THREE.CurvePath(); for (let i = 0; i < 3; i++) wirePath.add(new THREE.LineCurve3(wirePts[i], wirePts[i + 1]));
  wirePts.slice(0, 3).forEach((p, i) => {
    const q = wirePts[i + 1], len = p.distanceTo(q);
    const w = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, len, 8), mat(0x585e66, { metalness: 0.8 }));
    w.position.copy(p).add(q).multiplyScalar(0.5);
    if (Math.abs(p.y - q.y) < 1e-6) w.rotation.z = Math.PI / 2;
    scene.add(w);
  });
  const loadBox = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.5, 0.5), mat(0x15171c, { metalness: 0.6, roughness: 0.35 }));
  loadBox.position.set(0, H / 2 + 1.1, 0); scene.add(loadBox);
  const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.14, 24, 16), new THREE.MeshStandardMaterial({ color: 0xf7c483, emissive: 0xf7c483, emissiveIntensity: 1.2 }));
  lamp.position.set(0, H / 2 + 1.1, 0.27); scene.add(lamp);

  // ions (signal cyan) and electrons (gold, small)
  const ionGeo = new THREE.SphereGeometry(0.085, 16, 12);
  const ionMat = new THREE.MeshStandardMaterial({ color: 0x3aa9e8, emissive: 0x3aa9e8, emissiveIntensity: 0.9, roughness: 0.3 });
  const eGeo = new THREE.SphereGeometry(0.05, 10, 8);
  const eMat = new THREE.MeshStandardMaterial({ color: 0xf7c483, emissive: 0xf7c483, emissiveIntensity: 1.1 });
  const layerY = (k) => -1.3 + k * 0.43 + 0.2;                // sits between sheets (intercalation sites)
  const site = (side, k, j) => new THREE.Vector3((side < 0 ? AX : CX) - 0.6 + (j % 6) * 0.24, layerY(k % 6), -0.45 + ((j * 7 + k) % 4) * 0.3);
  const ions = [];
  for (let i = 0; i < N_ION; i++) {
    const m = new THREE.Mesh(ionGeo, ionMat); scene.add(m);
    const side = i < Math.round(N_ION * 0.8) ? -1 : 1;         // start at 80% state of charge
    const ion = { m, side, k: i % 6, j: Math.floor(i / 6), t: 1, from: null, to: null, jitter: Math.random() * 6.28 };
    ion.home = site(side, ion.k, ion.j); m.position.copy(ion.home); ions.push(ion);
  }
  const electrons = []; for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(eGeo, eMat); scene.add(m); electrons.push({ m, u: i / 14 }); }

  const LABELS = [["Anode · graphite", [AX, -H / 2 - 0.35, 0]], ["Separator", [SEP, -H / 2 - 0.35, 0]], ["Cathode · metal oxide", [CX, -H / 2 - 0.35, 0]], ["Electrolyte", [-1.2, H / 2 - 0.25, 0.8]]];
  const loadLabel = document.createElement("span");
  const tags = LABELS.map(([t, p]) => { const d = document.createElement("span"); d.textContent = t; d.className = "demo-label"; el.appendChild(d); return { d, v: new THREE.Vector3(...p) }; });
  loadLabel.className = "demo-label"; el.appendChild(loadLabel); tags.push({ d: loadLabel, v: new THREE.Vector3(0, H / 2 + 1.55, 0) });
  const place = () => { const w = el.clientWidth, h = el.clientHeight; for (const t of tags) { const q = t.v.clone().project(stage.camera); t.d.style.transform = `translate(${(q.x + 1) / 2 * w}px, ${(1 - q.y) / 2 * h}px) translate(-50%, -50%)`; } };
  let mode = "discharge", pending = null, rate = 2, acc = 0, ePhase = 0;
  // One inventory: every ion is settled in the anode, settled in the cathode, or crossing (counted on arrival).
  const anodeCount = () => ions.filter((x) => x.side < 0 && x.t >= 1).length;
  const cathodeCount = () => ions.filter((x) => x.side > 0 && x.t >= 1).length;
  const crossing = () => ions.filter((x) => x.t < 1).length;
  const sourceSide = () => (mode === "discharge" ? -1 : 1);
  // At the end of a charge or discharge the current stops; the reader switches mode to continue (no automatic reversal).
  const atEnd = () => !crossing() && !ions.some((x) => x.side === sourceSide());
  function readouts() {
    const end = atEnd();
    $("r-soc").textContent = Math.round((anodeCount() / N_ION) * 100) + "%";
    $("r-anode").textContent = fmt(anodeCount());
    $("r-cathode").textContent = fmt(cathodeCount());
    $("r-crossing").textContent = fmt(crossing());
    $("r-flow").textContent = end ? (mode === "discharge" ? "none · fully discharged" : "none · fully charged")
      : mode === "discharge" ? "anode → load → cathode" : "cathode → charger → anode";
    $("rate-out").textContent = RATES[rate];
    $("rate-note").textContent = pending
      ? `Switching to ${pending === "charge" ? "charging" : "discharging"} once the ions already crossing have arrived.`
      : end
      ? (mode === "discharge" ? "Fully discharged in this model. Choose Charge to continue." : "Fully charged in this model. Choose Discharge to continue.")
      : mode === "charge" && rate >= 4
      ? "At high charging currents, lithium metal can form on the graphite surface (plating). The risk rises when a cell is cold or nearly full and varies by design; this slider is an illustration, not a measured threshold."
      : "";
  }
  function launch() {
    if (pending) return;                                         // a mode change is queued: no new transfers
    const fromSide = mode === "discharge" ? -1 : 1;
    const cand = ions.filter((x) => x.side === fromSide && x.t >= 1);
    if (!cand.length) return;                                    // nothing left to move: the transfers in flight finish, then the current stops
    const ion = cand[Math.floor(Math.random() * cand.length)];
    ion.from = ion.m.position.clone();
    ion.side = -fromSide; ion.k = Math.floor(Math.random() * 6); ion.j = Math.floor(Math.random() * 8);
    ion.home = site(ion.side, ion.k, ion.j); ion.to = ion.home.clone(); ion.t = 0;
  }
  stage.update = (dt) => {
    const speed = 0.25 + rate * 0.22;
    acc += dt * (0.6 + rate * 0.9);
    while (acc > 1) { acc -= 1; launch(); }
    if (pending && !crossing()) { applyMode(pending); pending = null; }
    const time = performance.now() / 1000;
    for (const x of ions) {
      if (x.t < 1) {
        x.t = Math.min(1, x.t + dt * speed * 0.6);
        const e = x.t < 0.5 ? 2 * x.t * x.t : 1 - Math.pow(-2 * x.t + 2, 2) / 2;
        x.m.position.lerpVectors(x.from, x.to, e);
        x.m.position.y += Math.sin(x.t * Math.PI * 3 + x.jitter) * 0.18 * (1 - Math.abs(0.5 - x.t) * 2);   // diffusion wobble mid-electrolyte
      } else {
        x.m.position.copy(x.home); x.m.position.x += Math.sin(time * 2 + x.jitter) * 0.015;               // thermal jiggle in place
      }
    }
    const flowing = !atEnd();
    if (flowing) ePhase += dt * speed * 0.35 * (mode === "discharge" ? 1 : -1);
    for (const e of electrons) { let u = (e.u + ePhase) % 1; if (u < 0) u += 1; e.m.position.copy(wirePath.getPointAt(u)); }
    lamp.material.emissiveIntensity = !flowing ? 0.05 : mode === "discharge" ? 0.6 + rate * 0.25 : 0.15;
    lamp.material.color.set(mode === "discharge" ? 0xf7c483 : 0x3aa9e8);
    lamp.material.emissive.set(mode === "discharge" ? 0xf7c483 : 0x3aa9e8);
    loadLabel.textContent = mode === "discharge" ? "Load · your device" : "Charger";
    place();
    if (dt) readouts();
  };
  function applyMode(m) {                                       // mode, electrons, label, lamp and warning change together
    mode = m;
    document.querySelectorAll("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.mode === m ? "true" : "false"));
    readouts(); stage.requestFrame();
  }
  function setMode(m) {
    if (m === mode && !pending) return;
    if (m === mode) { pending = null; readouts(); stage.requestFrame(); return; }   // changed their mind before the switch
    if (!crossing()) { pending = null; applyMode(m); return; }
    pending = m; readouts(); stage.requestFrame();                // finish the transfers in flight first
  }
  document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  $("rate").addEventListener("input", (e) => { rate = +e.target.value; readouts(); });
  readouts(); bindPlay(stage); stage.requestFrame();
}
