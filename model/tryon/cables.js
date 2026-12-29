// Cables, housings and ferrules, generated from the paths in rig.json. Terms follow Park Tool.
import * as THREE from 'three';
const V = (x, y, z) => new THREE.Vector3(x, y, z), S = p => V(p.x / 1000, p.z / 1000, -p.y / 1000);
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = x => x * x * (3 - 2 * x);

/* ---------- Park Tool articles (all checked against their sitemap) ---------- */
const PT = 'https://www.parktool.com/en-us/blog/repair-help/';
const G = {
  housing: ['Sizing and installing cable housing', 'cutting-and-sizing-cable-housing'], brakecable: ['Brake housing and cable, drop bars', 'brake-housing-cable-installation-drop-bars'],
  shiftcable: ['Shift cable replacement, drop bars', 'shift-cable-replacement-drop-bars'], dual: ['Dual pivot brake service', 'dual-pivot-brake-service'], pads: ['Brake pad replacement, rim brakes', 'brake-pad-replacement-rim-brakes'],
  lever: ['Mounting drop bar levers', 'brake-lever-mounting-positioning-drop-bars'], shifter: ['Shift levers', 'shift-levers-shifters'], tape: ['Handlebar tape, drop bars', 'handlebar-tape-installation-drop-bars'],
  wheel: ['Wheel removal and installation', 'wheel-removal-and-installation'], tyre: ['Tire and tube removal', 'tire-and-tube-removal-and-installation'], chain: ['Chain replacement, derailleur bikes', 'chain-replacement-derailleur-bikes'],
  rd: ['Rear derailleur removal', 'rear-derailleur-removal-and-installation'], rdo: ['Rear derailleur overhaul', 'rear-derailleur-overhaul'], rda: ['Rear derailleur adjustment', 'rear-derailleur-adjustment'], cass: ['Cassette removal', 'cassette-removal-and-installation'],
  pedal: ['Pedal removal', 'pedal-installation-and-removal'], crank: ['Two-piece crank removal', 'crank-removal-and-installation-two-piece-compression-slotted'], bb: ['Threaded bottom bracket', 'bottom-bracket-removal-installation-threaded'],
  bar: ['Drop handlebar removal', 'handlebar-removal-installation-drop-bars'], stem: ['Threadless stem removal', 'stem-removal-installation-threadless'], headset: ['Threadless headset service', 'threadless-headset-service'],
  saddle: ['Saddle removal', 'how-to-remove-and-install-a-bike-saddle'], post: ['Seatpost removal', 'how-to-remove-and-install-a-seatpost'],
};
const OP = { release_f: 'wheel', release_r: 'wheel', wheel_f: 'wheel', wheel_r: 'wheel', skewer_f: 'wheel', skewer_r: 'wheel', tyre_f: 'tyre', tyre_r: 'tyre', slack: 'chain', chain_open: 'chain', chain_out: 'chain', rd_off: 'rd', rd_apart: 'rdo', cassette: 'cass',
  pedal_r: 'pedal', pedal_l: 'pedal', crank_l: 'crank', crank_r: 'crank', cups: 'bb', pads_f: 'pads', pads_r: 'pads', caliper_f: 'dual', caliper_r: 'dual', apart_f: 'dual', apart_r: 'dual', tape_R: 'tape', tape_L: 'tape', lever_R: 'lever', lever_L: 'lever', strip_R: 'shifter', strip_L: 'shifter',
  bar: 'bar', stem: 'stem', fork: 'headset', saddle: 'saddle', post: 'post', cable_f: 'brakecable', cable_r: 'brakecable', cable_s: 'shiftcable', housing_f: 'housing', housing_r: 'housing', housing_s: 'housing', inside_b: 'housing', inside_s: 'housing' };
const link = k => (G[k] ? { title: G[k][0], url: PT + G[k][1] } : null);
export const guideFor = id => link(OP[id]);

/* ---------- each run in order, lever to end cap ---------- */
const anchor = (p, t) => [p, 'Cable anchor', t], cap = k => [`cable${k}_cap`, 'Cable end cap', 'Crimped on. Stops the strands fraying.'];
const ferr = (k, i, t = 'Also called a housing end cap. Seats the housing square in its stop.') => [`cable${k}_ferrule${i}`, 'Ferrule', t];
export const RUNS = [
  { id: 'F', name: 'Front brake cable', type: 'Full housing: one piece, lever to caliper', guides: [link('brakecable'), link('dual')], items: [
    anchor('leverR_body', 'In the right lever. Holds the cable head.'), ['cableF_cable', 'Brake cable', 'Mushroom-shaped head, for drop bar levers'], ferr('F', 1), ['cableF_housing1', 'Brake housing', '5 mm, wound like a spring. Runs under the bar tape.'], ferr('F', 2),
    ['bf_adj', 'Barrel adjuster', 'Turn anticlockwise to bring the pads closer to the rim'], ['bf_pinch', 'Pinch bolt', 'Clamps the cable to the caliper arm. Typically 5 Nm.'], cap('F')] },
  { id: 'R', name: 'Rear brake cable', type: 'Segmented housing: bare cable under the top tube', guides: [link('brakecable'), link('housing')], items: [
    anchor('leverL_body', 'In the left lever. Holds the cable head.'), ['cableR_cable', 'Brake cable', 'Mushroom-shaped head, for drop bar levers'], ferr('R', 1), ['cableR_housing1', 'Brake housing, front', '5 mm wound. Under the tape, then left of the head tube.'], ['cableR_sleeve', 'Rubber sleeve', 'Keeps the housing from rubbing the head tube'], ferr('R', 2),
    ['stop_ttfront', 'Housing stop, front', 'Welded under the top tube. Housing ends, bare cable starts.'], ['stop_ttrear', 'Housing stop, rear', 'Housing starts again here'], ferr('R', 3), ['cableR_housing2', 'Brake housing, rear', 'Short loop past the seat tube'], ferr('R', 4),
    ['br_adj', 'Barrel adjuster', 'Turn anticlockwise to bring the pads closer to the rim'], ['br_pinch', 'Pinch bolt', 'Clamps the cable to the caliper arm. Typically 5 Nm.'], cap('R')] },
  { id: 'S', name: 'Rear shift cable', type: 'Segmented housing: bare cable under the down tube and chainstay', guides: [link('shiftcable'), link('housing'), link('rda')], items: [
    anchor('leverR_body', 'In the ratchet of the R7 shifter. Holds the cable head.'), ['cableS_cable', 'Shift cable', 'Thinner than a brake cable, with a small round head'], ferr('S', 1), ['cableS_housing1', 'Shift housing, front', '4 mm compressionless. Never use it for a brake.'], ['cableS_sleeve', 'Rubber sleeve', 'Keeps the housing from rubbing the head tube'], ferr('S', 2),
    ['stop_dtright', 'Housing stop, down tube', 'The left one beside it is for a front derailleur, so it’s empty'], ['stop_bbguide', 'Bottom bracket cable guide', 'Turns the bare cable under the frame. Assumed: not visible in the photos.'], ['stop_chainstay', 'Housing stop, chainstay', 'Housing starts again here'], ferr('S', 3), ['cableS_housing2', 'Shift housing, rear loop', 'Must enter the derailleur straight'], ferr('S', 4),
    ['rd_adj', 'Barrel adjuster', 'Fine-tunes the gear indexing'], ['rd_pinch', 'Pinch bolt', 'Clamps the cable to the derailleur. Typically about 5 Nm.'], cap('S')] },
];
export function linkOf(piece, prefer) {
  const hit = r => r.items.findIndex(i => i[0] === piece), runs = [...RUNS].sort((a, b) => (b.id === prefer) - (a.id === prefer));
  for (const r of runs) { const i = hit(r); if (i >= 0) return { run: r, i }; } return null;
}

/* ---------- geometry ---------- */
export class Path {
  constructor(p) { this.p = p; this.s = [0]; for (let i = 1; i < p.length; i++) this.s.push(this.s[i - 1] + p[i].distanceTo(p[i - 1])); this.length = this.s.at(-1); }
  at(s, out = V()) { let a = 0, b = this.s.length - 1; s = clamp(s, 0, this.length); while (b - a > 1) { const m = (a + b) >> 1; if (this.s[m] <= s) a = m; else b = m; } return out.lerpVectors(this.p[a], this.p[b], (s - this.s[a]) / ((this.s[b] - this.s[a]) || 1)); }
  tan(s) { return this.at(Math.min(s + 1.5, this.length)).sub(this.at(Math.max(s - 1.5, 0))).normalize(); }
  frames(s0, s1, n) { // rotation-minimising
    const f = []; let N = null;
    for (let i = 0; i <= n; i++) { const s = s0 + (s1 - s0) * i / n, t = this.tan(s); N ??= Math.abs(t.z) < .8 ? V(0, 0, 1) : V(1, 0, 0); N = N.clone().addScaledVector(t, -N.dot(t)).normalize(); f.push({ c: this.at(s), t, N, B: t.clone().cross(N) }); }
    return f;
  }
}
function tubeGeo(fr, r, k, g = new THREE.BufferGeometry()) {
  const n = fr.length, P = g.attributes.position?.array ?? new Float32Array(n * (k + 1) * 3), Q = g.attributes.normal?.array ?? new Float32Array(P.length); let w = 0; const q = V(), m = V();
  for (const f of fr) for (let j = 0; j <= k; j++) { const a = 2 * Math.PI * j / k; m.copy(f.N).multiplyScalar(Math.cos(a)).addScaledVector(f.B, Math.sin(a)); q.copy(f.c).addScaledVector(m, r); P[w] = q.x / 1000; P[w + 1] = q.z / 1000; P[w + 2] = -q.y / 1000; Q[w] = m.x; Q[w + 1] = m.z; Q[w + 2] = -m.y; w += 3; }
  if (!g.index) { const ix = []; for (let i = 0; i < n - 1; i++) for (let j = 0; j < k; j++) { const a = i * (k + 1) + j, b = a + k + 1; ix.push(a, a + 1, b, b, a + 1, b + 1); } g.setIndex(ix); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(Q, 3)); }
  else { g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; }
  g.boundingBox = g.boundingSphere = null; return g;
}
const std = (c, metalness, roughness) => new THREE.MeshStandardMaterial({ color: c, metalness, roughness, side: THREE.DoubleSide });
const M = { trace: new THREE.MeshBasicMaterial({ color: 0x2f6fff }), cable: std(0xb9bdc2, 1, .3), jacket: std(0x141416, 0, .55), wire: std(0x9aa0a6, 1, .32), liner: std(0xe9ecef, 0, .5), hole: std(0x050505, 0, 1), ferrule: std(0x1b1b1d, .1, .4), alu: std(0xb4b8bd, .9, .35), cap: std(0xb4b8bd, .9, .35), rubber: std(0x101011, 0, .85) };
const mesh = (g, m) => { const o = new THREE.Mesh(g, m); o.frustumCulled = false; return o; };
function lathe(prof, k = 28) { return new THREE.LatheGeometry(prof.map(([r, y]) => new THREE.Vector2(r / 1000, y / 1000)), k); }      // axis = +Y
function place(o, c, dir) { o.position.copy(S(c)); o.quaternion.setFromUnitVectors(V(0, 1, 0), V(dir.x, dir.z, -dir.y).normalize()); return o; }

class Housing {
  constructor(path, brake) {
    this.path = path; this.brake = brake; this.R = brake ? 2.5 : 2.0; this.g = new THREE.Group(); this.cut = -1; const L = path.length;
    this.n = Math.max(12, Math.round(L / 6)); this.jacket = mesh(new THREE.BufferGeometry(), M.jacket); this.g.add(this.jacket);
    for (const [s, sg] of [[0, -1], [L, 1]]) { // cut face: jacket, steel, liner, hole
      const d = path.tan(s).multiplyScalar(sg), f = new THREE.Group(); let r1 = this.R;
      for (const [r0, m] of [[this.R * .8, M.jacket], [this.R * .5, M.wire], [this.R * .38, M.liner], [0, M.hole]]) { const x = mesh(new THREE.RingGeometry(r0 / 1000, r1 / 1000, 28), m); x.rotation.x = -Math.PI / 2; f.add(x); r1 = r0; }
      place(f, path.at(s).addScaledVector(d, .05), d); this.g.add(f); if (!s) this.face = f;
    }
    this.inner = new THREE.Group(); this.inner.visible = false; this.g.add(this.inner);
    this.liner = mesh(new THREE.BufferGeometry(), M.liner); this.inner.add(this.liner); this.wires = [];
    this.set(0);
  }
  set(c) { // strip the front end back in layers
    if (c === this.cut) return; this.cut = c; const e = ease(c), L = this.path.length, j0 = 62 * e, w0 = 30 * e;
    tubeGeo(this.path.frames(j0, L, this.n), this.R, 14, this.jacket.geometry); this.inner.visible = c > 0; this.face.visible = c === 0; if (!c) return;
    tubeGeo(this.path.frames(0, 75, 30), this.R * .46, 12, this.liner.geometry);
    for (const m of this.wires) { m.geometry.dispose(); this.inner.remove(m); } this.wires = [];
    const add = pts => { const p = new Path(pts), m = mesh(tubeGeo(p.frames(0, p.length, pts.length - 1), this.brake ? .42 : .24, 6), M.wire); this.wires.push(m); this.inner.add(m); };
    if (this.brake) { const turns = (72 - w0) / 1.0, n = Math.round(turns * 12), f = this.path.frames(w0, 72, n), pts = f.map((q, i) => { const a = 2 * Math.PI * i / 12; return q.c.clone().addScaledVector(q.N, 1.62 * Math.cos(a)).addScaledVector(q.B, 1.62 * Math.sin(a)); }); add(pts); }
    else { const f = this.path.frames(w0, 72, 24); for (let k = 0; k < 16; k++) { const a = 2 * Math.PI * k / 16; add(f.map((q, i) => { const sp = 1 + (i < 6 ? (6 - i) * .07 * e : 0); return q.c.clone().addScaledVector(q.N, 1.2 * sp * Math.cos(a)).addScaledVector(q.B, 1.2 * sp * Math.sin(a)); })); } }
  }
}

export class CableRun {
  constructor(id, data) {
    this.id = id; this.brake = data.kind === 'brake'; const all = []; this.marks = [];
    for (const [t, pts] of data.segs) { const p = pts.map(q => V(...q)); this.marks.push([t, p]); all.push(...(all.length ? p.slice(1) : p)); }
    this.path = new Path(all); this.L = this.path.length;
    // way out: from the anchor forwards out of the lever, then into a coil
    const side = id === 'R' ? 1 : -1, a = all[0], out = this.path.tan(0).negate(), c = V(...{ F: [800, -250, 560], R: [800, 250, 560], S: [560, -470, 640] }[id]), r = 72, e = V(1, 0, 0), u = V(0, 0, 1), pts = [];
    const p1 = c.clone().addScaledVector(u, r), k1 = a.clone().addScaledVector(out, id === 'S' ? 90 : 130), k2 = p1.clone().addScaledVector(e, -110);
    for (let i = 0; i <= 40; i++) { const t = i / 40, v = 1 - t; pts.push(V(0, 0, 0).addScaledVector(a, v ** 3).addScaledVector(k1, 3 * v * v * t).addScaledVector(k2, 3 * v * t * t).addScaledVector(p1, t ** 3)); }
    this.lead = new Path(pts).length; const turns = (this.L + 60) / (2 * Math.PI * r), n = Math.ceil(turns * 40);
    for (let i = 1; i <= n; i++) { const h = 2 * Math.PI * turns * i / n; pts.push(c.clone().addScaledVector(e, r * Math.sin(h)).addScaledVector(u, r * Math.cos(h)).add(V(0, side * 1.9 * (h / 6.283) + 3 * Math.sin(h * 1.7), 0))); }
    this.full = new Path([...pts.reverse(), ...all.slice(1)]); this.X = this.full.length - this.L; this.D = this.L + this.lead;
    this.coil = new THREE.Box3().setFromPoints([S(c.clone().add(V(-r, -14, -r))), S(c.clone().add(V(r, 14, r)))]);
    this.n = Math.ceil(this.L / 5); this.tube = mesh(new THREE.BufferGeometry(), M.cable); this.cable = new THREE.Group(); this.cable.add(this.tube);
    this.head = mesh(this.brake ? lathe([[0, 0], [1.4, 0], [2.6, -1], [3.5, -3], [3.6, -4.6], [2.8, -5.8], [0, -6.2]]) : lathe([[0, 0], [2.2, 0], [2.2, -4.4], [0, -4.4]]), M.alu); this.cable.add(this.head);
    this.pieces = { [`cable${id}_cable`]: this.cable }; this.houses = []; let h = 0, f = 0;
    const F = (p, d, alu) => { const o = mesh(lathe([[.95, 1.3], [this.brake ? 2.2 : 1.7, 1.3], [this.R + .1, .9], [this.R + .1, 0], [this.R + .65, 0], [this.R + .65, -8.2], [this.R + .1, -8.6]]), alu ? M.alu : M.ferrule), g = new THREE.Group(); g.add(place(o, p, d)); return g; };
    this.R = this.brake ? 2.5 : 2; this.ends = {};
    for (const [t, p] of this.marks) if (t === 'housing') {
      const P = new Path(p), H = new Housing(P, this.brake); h++; this.houses.push(H); this.pieces[`cable${id}_housing${h}`] = H.g;
      for (const [s, sg] of [[0, -1], [P.length, 1]]) { f++; const d = P.tan(s).multiplyScalar(sg), k = `cable${id}_ferrule${f}`; this.pieces[k] = F(P.at(s), d, this.brake && sg > 0 && p === this.marks.filter(m => m[0] === 'housing').at(-1)[1]); this.ends[k] = { d, h }; }
    }
    if (data.sleeve.length > 2) { const p = new Path(data.sleeve.map(q => V(...q))), g = new THREE.Group(); g.add(mesh(tubeGeo(p.frames(0, p.length, 20), this.R + 1.7, 16), M.rubber)); this.pieces[`cable${id}_sleeve`] = g; }
    { const g = new THREE.Group(), d = this.path.tan(this.L); g.add(place(mesh(lathe([[0, 1], [.9, .8], [1.45, 0], [1.45, -8], [1.1, -8.4]], 18), M.cap), this.path.at(this.L), d)); this.pieces[`cable${id}_cap`] = g; this.capDir = d; }
    this.t = -1; this.pull(0);
  }
  trace(on) { this.boost = on ? (this.brake ? 1.4 : 1.1) : 0; this.tube.material = on ? M.trace : M.cable; const t = this.t; this.t = -1; this.pull(t); }
  pull(t) {
    if (t === this.t) return; this.t = t; const s0 = this.X - ease(t) * this.D, fr = this.full.frames(s0, s0 + this.L, this.n);
    tubeGeo(fr, (this.brake ? .8 : .6) + (this.boost ?? 0), 6, this.tube.geometry); place(this.head, this.full.at(s0).addScaledVector(fr[0].t, this.brake ? 2 : 1), fr[0].t);
  }
}
