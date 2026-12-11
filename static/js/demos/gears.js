// Gear ratio demo: a 12-tooth driver meshing with a driven gear of 12-60 teeth.
import * as THREE from "three";
import { createStage, bindPlay, fmt } from "./common.js?v=2";

const MODULE = 0.12;            // tooth size (scene units per tooth of pitch diameter)
const DRIVER_T = 12, TORQUE_IN = 0.5, EFF = 0.97;
const el = document.getElementById("stage");
const stage = createStage(el, { pos: [0.8, 5.4, 9.4], target: [0, -0.1, 0] });

function gearShape(teeth) {
  const rp = MODULE * teeth / 2, ra = rp + MODULE, rr = rp - 1.25 * MODULE;
  const s = new THREE.Shape();
  const step = (Math.PI * 2) / teeth;
  for (let i = 0; i < teeth; i++) {
    const a = i * step;
    // trapezoidal tooth approximating an involute profile: root -> flank -> tip -> flank -> root
    const pts = [[rr, a - step * 0.5], [rr, a - step * 0.27], [ra, a - step * 0.13], [ra, a + step * 0.13], [rr, a + step * 0.27]];
    pts.forEach(([r, t], j) => { const x = r * Math.cos(t), y = r * Math.sin(t); (i === 0 && j === 0) ? s.moveTo(x, y) : s.lineTo(x, y); });
  }
  s.closePath();
  const hole = new THREE.Path(); hole.absarc(0, 0, Math.max(0.12, rr * 0.22), 0, Math.PI * 2, true); s.holes.push(hole);
  return s;
}

function makeGear(teeth, color, edge) {
  const geo = new THREE.ExtrudeGeometry(gearShape(teeth), { depth: 0.32, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 2, curveSegments: 6 });
  geo.translate(0, 0, -0.16);
  const mat = new THREE.MeshStandardMaterial({ color, metalness: 0.45, roughness: 0.38 });
  const g = new THREE.Group();
  const m = new THREE.Mesh(geo, mat); g.add(m);
  // spokes ring + index mark so rotation is readable
  const rr = MODULE * teeth / 2 - 1.25 * MODULE;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(rr * 0.62, 0.018, 8, 64), new THREE.MeshStandardMaterial({ color: edge, metalness: 0.6, roughness: 0.4, emissive: edge, emissiveIntensity: 0.15 }));
  ring.position.z = 0.17; g.add(ring);
  const mark = new THREE.Mesh(new THREE.BoxGeometry(rr * 0.55, 0.05, 0.02), new THREE.MeshStandardMaterial({ color: edge, emissive: edge, emissiveIntensity: 0.6 }));
  mark.position.set(rr * 0.55, 0, 0.18); g.add(mark);
  g.rotation.x = -Math.PI / 2 + 0.0;
  return g;
}

if (stage) {
  const { scene } = stage;
  const floor = new THREE.Mesh(new THREE.CircleGeometry(12, 64), new THREE.MeshStandardMaterial({ color: 0x0d0f13, roughness: 0.9, metalness: 0.1 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = -0.2; scene.add(floor);
  const fill = new THREE.PointLight(0xf7c483, 18, 14, 1.6); fill.position.set(-2.5, 2.5, 2.5); scene.add(fill);
  const holder = new THREE.Group(); scene.add(holder);
  const driverPivot = new THREE.Group(), drivenPivot = new THREE.Group();
  holder.add(driverPivot, drivenPivot);
  const driver = makeGear(DRIVER_T, 0xe0913a, 0xf7c483);
  driverPivot.add(driver);
  // a little motor can under the driver
  const motor = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.7, 40), new THREE.MeshStandardMaterial({ color: 0x262a31, metalness: 0.7, roughness: 0.45 }));
  motor.position.y = -0.55; driverPivot.add(motor);

  let driven = null, teeth = 36, rpm = 3000, angle = 0;
  const $ = (id) => document.getElementById(id);

  function rebuild() {
    if (driven) { drivenPivot.remove(driven); driven.traverse((o) => { o.geometry && o.geometry.dispose(); }); }
    driven = makeGear(teeth, 0x949aa2, 0x3aa9e8);
    drivenPivot.add(driven);
    const c = MODULE * (DRIVER_T + teeth) / 2;
    driverPivot.position.x = 0; drivenPivot.position.x = c;
    holder.position.x = -c / 2;
  }
  function readouts() {
    const ratio = teeth / DRIVER_T, out = rpm / ratio, tq = TORQUE_IN * ratio * EFF;
    const pin = TORQUE_IN * rpm * 2 * Math.PI / 60, pout = pin * EFF;
    $("teeth-out").textContent = teeth; $("rpm-out").textContent = fmt(rpm) + " rpm";
    $("r-ratio").textContent = fmt(ratio, 1) + " : 1";
    $("r-speed").textContent = fmt(out) + " rpm";
    $("r-torque").textContent = fmt(tq, 2) + " N·m";
    $("r-power").textContent = fmt(pin) + " → " + fmt(pout) + " W";
  }
  // On-screen speed is the real speed slowed 300x, so 3,000 rpm reads as a calm 10 rpm.
  const SLOW = 300;
  stage.update = (dt) => {
    angle += (rpm / 60) * 2 * Math.PI / SLOW * dt;
    driver.rotation.z = angle;
    // driven gear turns the opposite way at 1/ratio; half-tooth phase offset keeps the teeth meshed
    driven.rotation.z = -angle * DRIVER_T / teeth + Math.PI + Math.PI / teeth;
  };
  $("teeth").addEventListener("input", (e) => { teeth = +e.target.value; rebuild(); readouts(); stage.requestFrame(); });
  $("rpm").addEventListener("input", (e) => { rpm = +e.target.value; readouts(); stage.requestFrame(); });
  rebuild(); readouts(); bindPlay(stage); stage.requestFrame();
}
