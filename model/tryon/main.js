import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { Teardown, GROUPS, describe } from './teardown.js';
import { icon } from './icons.js';
import { RUNS, linkOf, guideFor } from './cables.js';
import { SLOTS, slotOf } from './upgrades.js';
import { PROVIDERS, provider, setProvider, searchUrl, okOwn } from './search.js';
const act = (node, on, word) => { node.replaceChildren(icon(on ? 'on' : 'off'), word); node.classList.toggle('put', on); };
const low = t => t[0].toLowerCase() + t.slice(1);

const $ = (s, el = document) => el.querySelector(s);
const KEY = 'rc100_tryon_v1';

/* ---------- what can be changed ---------- */
// mats: Blender material names written to palette.json. k: tint relative to the picked colour.
const ZONES = [
  { id: 'frame', name: 'Frame', mats: { frame_silver: 1 }, sw: ['#c6c9cc', '#1d2023', '#7d1f22', '#1f3f63', '#2f4a3a', '#c9a227', '#d8d2c2'] },
  { id: 'fork', name: 'Fork', mats: { black_gloss: 1 }, shared: true, sw: ['#1c1c1d', '#c6c9cc', '#7d1f22', '#1f3f63', '#2f4a3a'] },
  { id: 'tyre', name: 'Tyres', mats: { tyre_cream_tan: 1, tyre_tread_tan: 1.33 }, sw: ['#ad956b', '#1b1b1c', '#e6dcc3', '#7a4a2a', '#8c8f92'] },
  { id: 'rim', name: 'Rims', mats: { rim_black: 1 }, sw: ['#2a2b2f', '#c6c9cc', '#a8842c', '#7d1f22'] },
  { id: 'tape', name: 'Bar tape', mats: { bar_tape_white: 1 }, sw: ['#e2e1dc', '#1b1b1c', '#7a4a2a', '#b0764a', '#7d1f22', '#1f3f63'] },
  { id: 'saddle', name: 'Saddle', mats: { black_matte: 1 }, shared: true, sw: ['#1f1f21', '#7a4a2a', '#b0764a', '#e2e1dc'] },
  { id: 'ring', name: 'Chainring', mats: { anod_black: 1 }, shared: true, sw: ['#26272b', '#c6c9cc', '#7d1f22', '#a8842c', '#1f3f63'] },
  { id: 'decal', name: 'Decals', mats: { decal_black: 1 }, sw: ['#171717', '#f2f2ee', '#c6c9cc', '#c9a227', '#b23e12'] },
  { id: 'bags', name: 'Panniers', mats: { fit_bag: 1 }, needs: 'fit_panniers', sw: ['#26282c', '#7d1f22', '#1f3f63', '#2f4a3a', '#c9a227'] },
  { id: 'guards', name: 'Mudguards', mats: { fit_guard: 1 }, needs: 'fit_mudguards', sw: ['#252527', '#c6c9cc', '#7d1f22', '#1f3f63', '#2f4a3a'] },
];
const PARTS = [
  { id: 'fit_rack', name: 'Rear rack', sub: 'Dropout + seatstay eyelets', add: true },
  { id: 'fit_panniers', name: 'Rear panniers', sub: 'About 20 L each, needs the rack', add: true, req: 'fit_rack' },
  { id: 'fit_lowrider', name: 'Front low-rider', sub: 'Mid-fork + fork tip eyelets', add: true },
  { id: 'fit_mudguards', name: 'Full mudguards', sub: '45 mm wide, eyelet stays', add: true, not: 'clipguard' },
  { id: 'clipguard', name: 'Clip-on front guard', sub: 'Fitted today', not: 'fit_mudguards' },
  { id: 'lock', name: 'ABUS Bordo lock and holder', sub: 'Fitted today' },
  { id: 'cage', name: 'Bottle cage', sub: 'Fitted today' },
  { id: 'phone', name: 'GUB phone mount', sub: 'Fitted today' },
  { id: 'headlight', name: 'FUXON headlight', sub: 'Fitted today' },
  { id: 'taillight', name: 'Tail light', sub: 'Fitted today' },
];
const NAMES = { wheels: 'wheels', brakes: 'brake calipers', drivetrain: 'drivetrain', frame: 'frame and fork', saddle: 'saddle', lock: 'lock' };
const partName = id => PARTS.find(p => p.id === id)?.name ?? NAMES[id] ?? id;
const PRESETS = [
  { name: 'Today', c: {} },
  { name: 'Stealth', c: { frame: '#1d2023', tyre: '#1b1b1c', tape: '#1b1b1c', decal: '#4a4d52' } },
  { name: 'Racing green', c: { frame: '#2f4a3a', tyre: '#ad956b', tape: '#7a4a2a', saddle: '#7a4a2a', decal: '#e6dcc3', guards: '#2f4a3a' } },
  { name: 'Navy', c: { frame: '#1f3f63', fork: '#1f3f63', tyre: '#e6dcc3', tape: '#b0764a', saddle: '#b0764a', decal: '#f2f2ee', guards: '#1f3f63' } },
];
const VIEWS = { // position, target (glTF axes: x forward, y up, -z = left side)
  Side: [[0.08, 0.55, 3.1], [0.08, 0.5, 0]], 'Three-quarter': [[1.75, 1.0, 2.3], [0.08, 0.47, 0]],
  Rear: [[-2.1, 1.1, 1.7], [-0.1, 0.5, 0]], 'Front brake': [[0.98, 0.83, 0.17], [0.46, 0.655, 0]],
  'Rear brake': [[-0.72, 0.93, 0.26], [-0.22, 0.64, 0]], Cockpit: [[0.95, 1.2, 0.75], [0.46, 0.86, 0]], Drivetrain: [[-0.05, 0.42, 1.0], [-0.17, 0.3, 0]],
};

/* ---------- state ---------- */
const blank = () => ({ c: {}, on: Object.fromEntries(PARTS.map(p => [p.id, !p.add])) });
const okHex = v => /^#[0-9a-f]{6}$/i.test(v);
function clean(s) {
  const b = blank();
  for (const z of ZONES) if (okHex(s?.c?.[z.id])) b.c[z.id] = s.c[z.id].toLowerCase();
  for (const p of PARTS) if (typeof s?.on?.[p.id] === 'boolean') b.on[p.id] = s.on[p.id];
  return b;
}
function decode(hash) { // colours and parts in a link; null if it carries none
  const q = new URLSearchParams(hash.replace(/^#/, '')), hues = ZONES.filter(z => okHex('#' + q.get(z.id)));
  if (!hues.length && !q.has('on')) return null;
  const s = blank(); for (const z of hues) s.c[z.id] = '#' + q.get(z.id);
  if (q.has('on')) { const on = q.get('on').split('.'); for (const p of PARTS) s.on[p.id] = on.includes(p.id); }
  return s;
}
function goOf() { return new URLSearchParams(location.hash.slice(1)).get('go'); }
function encode(full = false) { // the address of what is on screen; full: also spell out the standard setup
  const q = new URLSearchParams(), go = where(), on = PARTS.filter(p => S.on[p.id]).map(p => p.id).join('.');
  if (go) q.set('go', go); for (const [k, v] of Object.entries(S.c)) q.set(k, v.slice(1));
  if (full || on !== PARTS.filter(p => !p.add).map(p => p.id).join('.')) q.set('on', on);
  return String(q) && '#' + q;
}
function where() { // same words as go() reads
  const t = TABS.find(t => !$('#p-' + t).hidden), op = td.ops[stepAt], see = sel && `see.${sel}${alone ? '.close' : ''}`;
  if (t === 'upgrades') return slot ? 'upgrades.' + slot.id : t;
  if (t === 'cables') return route ? `cables.${route}${RUNS.find(r => r.id === route).items.some(i => i[0] === sel) ? '.' + sel : ''}` : see || t;
  if (t === 'look') return see || '';
  return lastDid === 'pick' && see ? see : td.laid ? 'apart.all' : op?.goal ? 'apart.' + op.id : see || t;
}
let syncing = false, lastDid = '';
function sync() { // keep the address bar in step, once per change
  if (syncing) return; syncing = true;
  queueMicrotask(() => { syncing = false; if (!td || goTo) return; const h = encode(); $('.sitenav a[href^="/rc100/parts/"]').href = '/rc100/parts/' + (slot?.part ? '#part-' + slot.part : ''); if (h !== location.hash) history.replaceState(null, '', location.pathname + location.search + h); });
}
let saved = null;
try { saved = JSON.parse(localStorage.getItem(KEY)); } catch {}
let S = decode(location.hash) ?? clean(saved), goTo = goOf();

/* ---------- scene ---------- */
const stage = $('#stage');
let renderer;
try { renderer = new THREE.WebGLRenderer({ antialias: true }); }
catch { fail('This browser has no WebGL, so the 3D view can’t run. There are rendered pictures under How it’s built.'); throw new Error('no webgl'); }
renderer.debug.checkShaderErrors = false; // the check makes the browser wait for every shader; turn it on when changing materials
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;
stage.append(renderer.domElement);
renderer.domElement.setAttribute('role', 'img');
renderer.domElement.setAttribute('aria-label', '3D model of the bike. Drag to turn, pinch or scroll to zoom.');
const scene = new THREE.Scene();
const pm = new THREE.PMREMGenerator(renderer);
scene.environment = pm.fromScene(new RoomEnvironment(), 0.03).texture;
scene.environmentIntensity = 0.75;
const key = new THREE.DirectionalLight(0xffffff, 1.5); key.position.set(1.5, 3, 2.5); scene.add(key);
const cam = new THREE.PerspectiveCamera(28, 1, 0.02, 30);
const ctl = new OrbitControls(cam, renderer.domElement);
Object.assign(ctl, { minDistance: 0.06, maxDistance: 17, maxPolarAngle: Math.PI * 0.56 });
const ground = new THREE.Group(); scene.add(ground);
{ // soft contact shadow
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d', { willReadFrequently: true });
  const r = g.createRadialGradient(64, 64, 4, 64, 64, 62); r.addColorStop(0, 'rgba(0,0,0,.42)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const m = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false });
  for (const [x, w] of [[0.583, 0.62], [-0.419, 0.62], [0.08, 1.7]]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(w, w > 1 ? 0.5 : 0.2), m); p.rotation.x = -Math.PI / 2; p.position.set(x, -0.0045, 0); ground.add(p);
  }
}
const dark = matchMedia('(prefers-color-scheme: dark)');
const paintBg = () => { scene.background = new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--stage').trim()); draw(); };
let td = null, tween = null, last = 0;
let queued = false;
function draw() { if (!queued) { queued = true; requestAnimationFrame(frame); } }
const calm = matchMedia('(prefers-reduced-motion: reduce)');
function frame(now) {
  queued = false; const dt = Math.min(0.05, (now - last) / 1000 || 0.016); last = now; let more = false;
  if (td?.moving) { if (calm.matches) td.finish(); else td.step(dt); more = td.moving; ground.position.y = -0.42 * Math.min(1, td.amount * 1.5); if (!more) apply(); }
  if (tween) {
    tween.t = calm.matches ? 1 : Math.min(1, tween.t + dt / 0.7); const e = 1 - (1 - tween.t) ** 3;
    ctl.target.lerpVectors(tween.t0, tween.t1, e); cam.position.lerpVectors(tween.p0, tween.p1, e); if (tween.t === 1) tween = null; ctl.update(); more = true;
  }
  if (shift(calm.matches ? 1 : Math.min(1, dt * 12))) more = true;
  renderer.render(scene, cam); if (more) draw();
}
// The 3D view fills the window. `free()` is the part no menu covers; the lens is shifted so its middle is the picture's middle.
const panel = $('#panel'), dock = $('#dock'), side = () => !matchMedia('(max-width: 860px) and (orientation: portrait)').matches;
function free() {
  const W = innerWidth, H = innerHeight, p = panel.getBoundingClientRect(), n = $('.sitenav').getBoundingClientRect(), d = dock.getBoundingClientRect(), shut = panel.classList.contains('folded');
  const right = side() && !shut ? p.left : W, top = Math.max(n.bottom, side() && shut ? p.bottom : 0), bottom = Math.max(top + 80, d.top);
  return { W, H, w: right, h: bottom - top, x: right / 2, y: (top + bottom) / 2 };
}
const lens = { x: 0, y: 0, set: false };
function shift(k) { // returns true while still sliding
  const f = free(), x = f.W / 2 - f.x, y = f.H / 2 - f.y; if (!lens.set) { k = 1; lens.set = true; }
  lens.x += (x - lens.x) * k; lens.y += (y - lens.y) * k; const more = Math.hypot(x - lens.x, y - lens.y) > .5; if (!more) { lens.x = x; lens.y = y; }
  cam.setViewOffset(f.W, f.H, lens.x, lens.y, f.W, f.H); return more;
}
function pose(name) { // a preset view, moved back until it fits the free area
  const [p, t] = VIEWS[name], v = new THREE.Vector3(...p), c = new THREE.Vector3(...t), f = free(), wide = v.distanceTo(c) > 1.5;
  return [c, v.sub(c).multiplyScalar(Math.max(1, f.H / f.h, wide ? 1.45 * f.H / f.w : 0)).add(c)];
}
function glide(target, pos) { touched = true; tween = { t: 0, t0: ctl.target.clone(), t1: target, p0: cam.position.clone(), p1: pos }; draw(); }
function frameBox(box, pad = 1.12, dir = cam.position.clone().sub(ctl.target).normalize()) { // closest distance at which all corners fit
  const c = box.getCenter(new THREE.Vector3()), f = dir.clone().negate(), r = new THREE.Vector3().crossVectors(f, cam.up).normalize(), u = new THREE.Vector3().crossVectors(r, f);
  const f0 = free(), tan = Math.tan(cam.fov * Math.PI / 360), ty = tan * f0.h / f0.H, tx = tan * f0.w / f0.H; let d = 0.09;
  for (let i = 0; i < 8; i++) { const v = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(c); d = Math.max(d, Math.abs(v.dot(r)) * pad / tx - v.dot(f), Math.abs(v.dot(u)) * pad / ty - v.dot(f)); }
  glide(c, c.clone().addScaledVector(dir, d));
}
ctl.addEventListener('change', draw);
let view = 'Three-quarter';
function look(name) {
  view = name; const [t, p] = pose(name); ctl.target.copy(t); cam.position.copy(p);
  ctl.update(); draw();
}
let touched = false; ctl.addEventListener('start', () => { touched = true; tween = null; });
new ResizeObserver(() => {
  const w = stage.clientWidth, h = stage.clientHeight; if (!w || !h) return;
  renderer.setSize(w, h); cam.aspect = w / h; lens.set = false; if (!touched) look(view); draw();
}).observe(stage);
const cards = new ResizeObserver(() => { if (!touched) look(view); draw(); }); for (const c of [panel, dock, $('.sitenav')]) cards.observe(c);
function mini(shut) { dock.classList.toggle('mini', shut); const b = $('#vtog'); b.setAttribute('aria-expanded', String(!shut)); b.title = shut ? 'Show the camera views' : 'Hide the camera views'; b.setAttribute('aria-label', b.title); draw(); }
$('#vtog').onclick = () => mini(!dock.classList.contains('mini'));
function fold(shut) { mini(shut); panel.classList.toggle('folded', shut); dock.classList.toggle('low', shut); const b = $('#fold'); b.setAttribute('aria-expanded', String(!shut)); b.setAttribute('aria-label', shut ? 'Show the menu' : 'Hide the menu'); b.title = shut ? 'Show the menu' : 'Hide the menu'; draw(); }
$('#fold').append(icon('fold')); $('#fold').onclick = () => fold(!panel.classList.contains('folded')); fold(false);
dark.addEventListener('change', paintBg);

/* ---------- model ---------- */
const mods = {}, zones = {};
let fit = null;
function addZone(zone, mat, m) { m.userData.stock = m.color.clone(); (zones[zone] ??= []).push({ m, mat }); return m; }
function fail(msg) { const m = $('#msg'); m.textContent = msg; m.hidden = false; }
async function load() {
  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const [g, f, rig] = await Promise.all([
    loader.loadAsync('rc100-web.glb', e => { $('#msg').textContent = `Loading the bike… ${(e.loaded / 1e6).toFixed(1)} MB`; }),
    fetch('fit.json').then(r => (r.ok ? r.json() : null)).catch(() => null),
    Promise.all(['rig.json', 'sheet.json'].map(f => fetch(f).then(r => r.json()))).then(([r, sheet]) => ({ ...r, sheet }))]);
  fit = f;
  const meshes = [], tpl = [], own = {};
  g.scene.updateMatrixWorld(true);
  g.scene.traverse(o => {
    if (!o.isMesh) return;
    const tag = [o.userData.name, o.name, o.parent?.userData.name, o.parent?.name].find(n => n?.includes('|')); if (!tag) return;
    const [mod, zone, matRaw, pieceRaw = ''] = tag.split('|'), mat = matRaw.replace(/_\d+$/, ''), piece = pieceRaw.replace(/_\d{3,}$/, '');
    if (zone !== '-') { // identical materials are merged in the file; each colour zone needs its own
      o.material = own[zone + mat] ??= addZone(zone, mat, o.material.clone());
    }
    if (piece.startsWith('tpl_')) { o.userData.kind = piece.slice(4); tpl.push(o); return; }
    o.userData.piece = piece || (mod === 'frame' || mod === 'cables' || mod === 'drivetrain' || mod === 'cage' ? 'frame' : mod);
    (mods[mod] ??= []).push(o); meshes.push(o);
  });
  const cloth = (c, r) => new THREE.MeshStandardMaterial({ color: new THREE.Color(...c), roughness: r, side: THREE.DoubleSide });
  const mats = { black: cloth([0.014, 0.014, 0.016], 0.82), white: addZone('tape', 'bar_tape_white', cloth([0.76, 0.75, 0.72], 0.86)) };
  td = new Teardown(rig, meshes, tpl, scene, mats);
  await renderer.compileAsync(scene, cam);            // build all shaders side by side before the first picture
  $('#msg').hidden = true; window.__td = td; window.__view = { look, cam, ctl, draw, select, closer, run, frameBox, showRun, pick, tab, free, fold, scene, ground };
  buildJobs(); buildRuns(); runsUi(); apply(); if (goTo) go(goTo);
}
/* Links from other pages: #go=look | apart[.job] | cables[.F|R|S[.piece]] | upgrades[.part] | see.piece[.close]. where() writes the same words into the address bar. */
function go(to) {
  const [t, a, b] = to.split('.'); goTo = null; if (alone) isolate(false);
  if (t === 'see') { if (td.pieces.has(a)) { tab('apart'); fold(innerWidth < 861); pick(a, null); if (/^b[fr]_/.test(a)) { tween = null; look(a[1] === 'f' ? 'Front brake' : 'Rear brake'); }  if (b === 'close') isolate(true); } }
  else if (TABS.includes(t)) {
    tab(t); fold(false);
    if (t === 'apart' && a === 'all') spread();
    if (t === 'apart' && td.by[a]) { stepAt = td.ops.indexOf(td.by[a]); run(td.by[a], 1); $('#now').scrollIntoView({ block: 'nearest' }); }
    if (t === 'upgrades') { const s = SLOTS.find(s => s.id === a) ?? SLOTS.find(s => s.part === a); if (s) openSlot(s); }
    if (t === 'cables' && runRows[a]) { showRun(a); runRows[a].show.closest('.run').scrollIntoView({ block: 'start' }); if (td.pieces.has(b)) { pick(b, a); runRows[a].btns.find(x => x[0] === b)?.[1].scrollIntoView({ block: 'center' }); } }
  }
  touched = true;
}
function apply() {
  for (const p of PARTS) for (const o of mods[p.id] ?? []) o.visible = S.on[p.id] && !(p.add && td?.ops.some(o => o.goal || o.t));
  for (const z of ZONES) for (const { m, mat } of zones[z.id] ?? []) {
    if (!S.c[z.id]) m.color.copy(m.userData.stock);
    else m.color.set(S.c[z.id]).multiplyScalar(z.mats[mat] ?? 1);
  }
  try { localStorage.setItem(KEY, JSON.stringify(S)); } catch {}
  sync(); ui(); draw();
}

/* ---------- fit ---------- */
function fitFor(id) {
  if (!fit) return [];
  const out = [];
  for (const r of fit.pairs) {
    if (r.a !== id && !(r.b === id && S.on[r.a])) continue;
    const other = r.a === id ? r.b : r.a;
    if (PARTS.some(p => p.id === other) && !S.on[other]) continue;
    if (r.hits && id === 'fit_lowrider' && other === 'wheels') out.push({ lvl: 'warn', t: 'Touches the front wheel lever, which is on the drive side. Close the lever at another angle or turn the skewer round.' });
    else if (r.hits) out.push({ lvl: 'bad', t: `Hits the ${partName(other)} in the model` });
    else if (r.gap_mm != null && r.gap_mm < 5) out.push({ lvl: 'warn', t: `${r.gap_mm} mm from the ${partName(other)}` });
  }
  const n = fit.numbers;
  if (id === 'fit_mudguards') out.push({ lvl: 'info', t: `Modelled space between tyre and caliper: ${n.arch_front_mm} mm front, ${n.arch_rear_mm} mm rear. Measure yours before buying.` });
  if (id === 'fit_panniers') out.push({ lvl: n.heel_gap_mm < 15 ? 'warn' : 'info', t: `About ${n.heel_gap_mm} mm between heel and bag, for an EU 43 shoe and 170 mm cranks` });
  if (!out.some(o => o.lvl !== 'info')) out.unshift({ lvl: 'ok', t: 'No collisions in the model' });
  return out;
}

/* ---------- take apart ---------- */
let sel = null, alone = false, stepAt = -1; const jobRows = {};
const lit = new Map();
function select(id) {
  for (const [m, base] of lit) { m.material.dispose(); m.material = base; } lit.clear();
  sel = id; slot = id ? slotOf(id) : null; lastDid = id ? 'pick' : '';
  if (id) td.pieces.get(id).g.traverse(m => { if (m.isMesh) { const c = m.material.clone(); if (c.emissive) { c.emissive.set(0x2f6fff); c.emissiveIntensity = 0.28; } else c.color.set(0x2f6fff); lit.set(m, m.material); m.material = c; } });
  jobsUi(); draw();
}
function tint(on) { for (const m of lit.keys()) m.material.emissiveIntensity = on ? 0.28 : 0; }
function isolate(on) { alone = on; tint(!on); for (const p of td.pieces.values()) p.g.visible = !on || p.id === sel; ground.visible = !on && !td.laid; if (on) frameBox(td.bounds([sel]), 1.25); jobsUi(); draw(); }
function closer() { if (alone) frameBox(td.bounds([sel]), 1.25); else isolate(true); }
function spread() { if (route) showRun(null); if (sel) select(null); const b = td.layOut(); ground.visible = false; apply(); jobsUi(); if (!side()) fold(true); // phones: give it the whole screen
  frameBox(b, 1.05, new THREE.Vector3(0, 0, 1)); } // laid out flat, seen square on
function whole() { if (td.laid) { frameBox(td.sheet.box, 1.05, new THREE.Vector3(0, 0, 1)); return; } if (alone) isolate(false); const b = new THREE.Box3(); for (const p of td.pieces.values()) b.union(td.bounds([p.id], o => o.goal)); frameBox(b, 1.06); }
function run(op, goal, focus = true) {
  if (alone) isolate(false); if (route) showRun(null);
  td.set(op.id, goal); lastDid = 'job'; apply(); jobsUi();
  if (op.strip && goal) { const [r, h] = op.strip, H = td.runs[r].houses[h], p = td.pieces.get(`cable${r}_housing${h + 1}`), b = new THREE.Box3(), m = td.matrix(p, o => (o === op ? 1 : o.goal)); for (const s of [0, 30, 62, 85]) { const q = H.path.at(s); b.expandByPoint(new THREE.Vector3(q.x, q.z, -q.y).multiplyScalar(0.001).applyMatrix4(m)); } frameBox(b.expandByScalar(0.004), 1.15); }
  else if (focus) { const ids = [...td.pieces.keys()].filter(id => td.owns(op, id)), done = o => (o === op ? 1 : o.goal), b = td.bounds(ids, o => (o === op ? 0 : o.goal)).union(td.bounds(ids, done)); if (op.pull) b.union(new THREE.Box3(new THREE.Vector3(-0.21, 0.06, 0.05), new THREE.Vector3(0.21, 0.48, 0.05))); /* room for the turning crank */ if (!b.isEmpty()) frameBox(b, 1.2); }
  if (goal && td.ops.every(o => o.goal)) spread(); // the last job done: tidy up
  draw();
}
function step(d) {
  if (d > 0) { const o = td.ops.find(o => !o.goal); if (!o) return; const first = o.needs.map(n => td.by[n]).find(n => !n.goal) ?? o; stepAt = td.ops.indexOf(first); run(first, 1); }
  else { const o = td.ops.findLast(o => o.goal && !td.ops.some(q => q.goal && q.needs.includes(o.id))); if (!o) return; stepAt = td.ops.indexOf(o); run(o, 0); }
}
function buildJobs() {
  for (const g of GROUPS) {
    const box = el('div', { className: 'jobs' });
    for (const o of td.ops.filter(o => o.g === g)) {
      const b = el('button', { type: 'button', className: 'job', onclick: () => { stepAt = td.ops.indexOf(o); run(o, o.goal ? 0 : 1); } }, el('span', { textContent: o.name }), el('i', { className: 'act' }));
      box.append(b); jobRows[o.id] = b;
    }
    $('#joblist').append(el('h2', { className: 'gh' }, icon(g, 'ic pic'), g), box);
  }
  $('#tall').onclick = () => { if (alone) isolate(false); stepAt = -1; spread(); };
  $('#tnone').onclick = () => { if (alone) isolate(false); stepAt = -1; td.all(0); ground.visible = true; jobsUi(); touched = false; glide(...pose('Three-quarter')); };
  $('#tnext').onclick = () => step(1); $('#tback').onclick = () => step(-1); $('#twhole').onclick = whole;
  $('#sclose').onclick = () => { if (alone) isolate(false); select(null); };
  $('#slook').onclick = () => (alone ? isolate(false) : closer());
  $('#sup').onclick = () => { tab('upgrades'); fold(false); $('#pbody').scrollTop = 0; };
  $('#soff').onclick = () => { const o = td.opFor(sel); if (o) { stepAt = td.ops.indexOf(o); run(o, o.goal ? 0 : 1); } };
  let down = null; const c = renderer.domElement, ray = new THREE.Raycaster(), at = new THREE.Vector2();
  c.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; });
  c.addEventListener('pointerup', e => {
    if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return;
    const r = c.getBoundingClientRect(); at.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); ray.setFromCamera(at, cam);
    const hit = ray.intersectObjects([...td.pieces.values()].filter(p => p.g.visible).map(p => p.g), true).find(h => h.object.visible);
    if (alone) return; const id = hit?.object.userData.piece; select(id && !id.startsWith('fit_') ? id : null);
  });
  jobsUi();
}
const WORDS = { lock_out: ['Slide out', 'Slide in'], release_f: ['Open', 'Close'], release_r: ['Open', 'Close'], slack: ['Slacken', 'Tension'], chain_open: ['Open', 'Join'], cable_f: ['Draw out', 'Thread in'], cable_r: ['Draw out', 'Thread in'], cable_s: ['Draw out', 'Thread in'], inside_b: ['Look', 'Close'], inside_s: ['Look', 'Close'], tape_R: ['Unwind', 'Wrap'], tape_L: ['Unwind', 'Wrap'] };
const word = o => (WORDS[o.id] ?? (/^(apart|strip|rd_apart)/.test(o.id) ? ['Split', 'Join'] : ['Take off', 'Put back']))[o.goal ? 1 : 0];
function jobsUi() {
  for (const o of td.ops) { const b = jobRows[o.id]; b.setAttribute('aria-pressed', String(!!o.goal)); act(b.lastChild, !!o.goal, word(o)); b.classList.toggle('now', td.ops[stepAt] === o); }
  const n = td.ops.filter(o => o.goal).length, o = td.ops[stepAt];
  $('#tnext').disabled = n === td.ops.length; $('#tback').disabled = !n; $('#tnone').disabled = !n; $('#tall').disabled = n === td.ops.length;
  $('#now').hidden = !o; if (o) { $('#nowt').textContent = o.goal ? o.name : `Put back: ${low(o.name)}`; $('#nowh').textContent = o.how; const gd = guideFor(o.id); $('#nowg').hidden = !gd; if (gd) { $('#nowg').href = gd.url; $('#nowg').textContent = `Park Tool: ${gd.title}`; } const need = o.goal ? o.needs.map(i => low(td.by[i].name)) : []; $('#nown').textContent = need.length ? `First: ${need.join(', ')}.` : ''; }
  $('#sel').hidden = !sel; const L = sel && linkOf(sel, via); $('#selrun').hidden = !L;
  if (L) { const { run, i } = L, a = run.items[i - 1], b = run.items[i + 1]; $('#runpos').textContent = `${run.name}, ${i + 1} of ${run.items.length}`; for (const [q, t, w] of [['#prev', a, '‹ '], ['#next', b, ' ›']]) { $(q).hidden = !t; if (t) { $(q).textContent = q === '#prev' ? w + t[1] : t[1] + w; $(q).onclick = () => pick(t[0], run.id); } } }
  if (runRows.F) runsUi();
  upgradesUi(); sync();
  if (sel) { const [a, b] = describe(sel), op = td.opFor(sel); $('#selt').textContent = a; $('#sels').textContent = b; $('#slook').replaceChildren(icon(alone ? 'bike' : 'look'), alone ? 'Whole bike' : 'Look closely'); $('#soff').hidden = !op; $('#sup').hidden = !slot || !$('#p-upgrades').hidden; if (op) act($('#soff'), !!op.goal, word(op)); }
}

/* ---------- upgrades ---------- */
let slot = null;
const shown = id => { let on = false; td.pieces.get(id)?.g.traverse(m => { if (m.isMesh && m.visible) on = true; }); return on; };
function openSlot(s) { // from the list: find the part on the bike too, unless it is switched off
  const id = td && [...td.pieces.keys()].find(k => s.match.test(k) && shown(k));
  if (id) pick(id, null); else if (sel) select(null);
  slot = s; upgradesUi(); sync(); $('#pbody').scrollTop = 0;
  $('#upall').focus({ preventScroll: true });
}
function upgradesUi() {
  const box = $('#uplist'); if (!box) return;
  $('#upall').hidden = !slot; $('#uplead').hidden = !!slot;
  $('#uplead').textContent = sel ? `Nothing listed for this piece: ${low(describe(sel)[0])}. Pick a part below.` : 'Tap a part on the bike, or pick one here.';
  if (!slot) { box.replaceChildren(...SLOTS.map(s => el('button', { type: 'button', className: 'slotrow', onclick: () => openSlot(s) }, pic(s.id), el('b', { textContent: s.name })))); return; }
  const s = slot, li = (c, t) => el('li', { className: c, textContent: t });
  const find = o => { const a = el('a', { href: searchUrl(o.q), target: '_blank', rel: 'noopener noreferrer', className: 'find', title: `Search: ${o.q}` }, icon('search')); a.setAttribute('aria-label', `Search for ${o.name}`); return a; };
  box.replaceChildren(
    el('div', { className: 'hero' }, pic(s.id), el('div', {}, el('h2', { textContent: s.name }), el('p', { className: 'lead', textContent: s.now }))),
    el('h3', { textContent: 'A new one must match' }), el('ul', { className: 'must' }, ...s.must.map(t => { const l = li('', t); l.prepend(icon('check')); return l; })),
    el('h3', { textContent: 'What to look for' }),
    ...s.options.map(o => el('div', { className: 'opt' }, el('div', {}, el('b', { textContent: o.name }), el('p', { textContent: o.why }),
      ...(o.check ? [el('p', { className: 'chk' }, icon('warn'), el('span', { textContent: o.check }))] : []),
      ...(o.src ? [el('a', { href: o.src, target: '_blank', rel: 'noopener noreferrer', className: 'src' }, new URL(o.src).hostname.replace(/^www\./, ''), icon('out'))] : [])), find(o))),
    ...(s.avoid ? [el('p', { className: 'avoid' }, icon('close'), el('span', { textContent: s.avoid }))] : []),
    ...(s.part ? [el('a', { className: 'btn', href: `/rc100/parts/#part-${s.part}` }, icon('go'), 'Open in the parts list')] : []));
}
function buildUpgrades() {
  const pickr = $('#eng'), own = $('#own'), p = provider();
  pickr.append(...PROVIDERS.map(q => el('option', { value: q.id, textContent: q.name }))); pickr.value = p.id; own.value = p.own;
  const save = () => { setProvider(pickr.value, own.value); $('#ownrow').hidden = pickr.value !== 'own'; $('#ownbad').hidden = !own.value.trim() || okOwn(own.value.trim()); upgradesUi(); };
  pickr.onchange = () => { save(); if (pickr.value === 'own') own.focus(); }; own.oninput = save; save();
  $('#upall').onclick = () => { if (alone) isolate(false); select(null); $('#pbody').scrollTop = 0; };
}

/* ---------- cables ---------- */
let route = null; const ghost = new THREE.MeshBasicMaterial({ color: 0x7d8792, transparent: true, opacity: 0.07, depthWrite: false }), faded = new Map(), runRows = {};
function showRun(id, fit = true) { // fade everything that is not part of this cable
  const keep = sel; if (sel) select(null);
  for (const [m, base] of faded) m.material = base; faded.clear(); if (route) td.runs[route].trace(false); route = id; ground.visible = !id && !td.laid; if (id) td.runs[id].trace(true);
  if (id) {
    if (alone) isolate(false); const own = new Set(RUNS.find(r => r.id === id).items.map(i => i[0]));
    for (const p of td.pieces.values()) if (!own.has(p.id)) p.g.traverse(m => { if (m.isMesh) { faded.set(m, m.material); m.material = ghost; } });
    if (fit) frameBox(td.bounds([...own], o => o.goal), 1.1);
  } else if (keep) select(keep);
  runsUi(); draw();
}
function buildRuns() {
  for (const r of RUNS) {
    const len = td.runs[r.id], hs = len.houses.map(h => Math.round(h.path.length)), ol = el('ol', { className: 'chainlist' });
    const btns = r.items.map(([p, name, note]) => { const b = el('button', { type: 'button', onclick: () => { if (route !== r.id) showRun(r.id, false); pick(p, r.id); } }, el('b', { textContent: name }), el('small', { textContent: note })); ol.append(el('li', {}, b)); return [p, b]; });
    const show = el('button', { type: 'button', className: 'btn', onclick: () => showRun(route === r.id ? null : r.id) });
    const links = el('p', { className: 'links2' }, ...r.guides.map(g => el('a', { href: g.url, target: '_blank', rel: 'noopener', textContent: `Park Tool: ${g.title}` })));
    $('#runs').append(el('section', { className: 'run' }, el('div', { className: 'zh' }, el('h2', { textContent: r.name }), show), el('p', { className: 'lead', textContent: `${r.type}. In this model: cable ${Math.round(len.L)} mm, housing ${hs.join(' + ')} mm.` }), ol, links));
    runRows[r.id] = { show, btns };
  }
}
function runsUi() { sync(); for (const r of RUNS) { const w = runRows[r.id]; w.show.replaceChildren(icon(route === r.id ? 'bike' : 'look'), route === r.id ? 'Whole bike' : 'Show'); w.show.setAttribute('aria-label', route === r.id ? 'Show the whole bike' : `Show the ${low(r.name)} on the bike`); for (const [p, b] of w.btns) b.setAttribute('aria-current', String(route === r.id && p === sel)); } }
function pick(p, run) { via = run; select(p); const b = td.bounds([p], o => o.goal); if (!b.isEmpty()) frameBox(b, Math.max(1.3, 0.12 / Math.max(0.02, b.getSize(new THREE.Vector3()).length()))); }
let via = null;

/* ---------- panel ---------- */
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const linHex = c => '#' + c.getHexString();
const current = z => S.c[z.id] ?? (zones[z.id] ? linHex(zones[z.id][0].m.userData.stock) : z.sw[0]);
function setColour(z, v) { S.c[z.id] = v; apply(); }
function setPart(p, on) {
  S.on[p.id] = on;
  if (on && p.req) S.on[p.req] = true;
  if (on && p.not) S.on[p.not] = false;
  if (!on) for (const q of PARTS) if (q.req === p.id) S.on[q.id] = false;
  apply();
}
const rows = {};
for (const b of document.querySelectorAll('[data-ic]')) b.prepend(icon(b.dataset.ic));
const pic = (id, cls = 'tp') => { const i = el('img', { src: `thumbs/${id}.webp`, alt: '', loading: 'lazy', decoding: 'async', className: cls, width: 240, height: 180 }); i.onerror = () => { i.style.visibility = 'hidden'; }; return i; };
function build() {
  for (const p of PRESETS) $('#presets').append(el('button', { type: 'button', className: 'btn', onclick: () => { S.c = { ...p.c }; apply(); } }, el('span', { className: 'dots' }, ...['frame', 'fork', 'tyre', 'tape'].map(z => { const d = el('i'); d.style.background = p.c[z] ?? ZONES.find(q => q.id === z).sw[0]; return d; })), p.name));
  for (const v of Object.keys(VIEWS)) $('#views').append(el('button', { type: 'button', className: 'view', onclick: () => { if (alone) isolate(false); tween = null; look(v); touched = false; } }, pic('view-' + v.toLowerCase().replace(' ', '-')), el('span', { textContent: v === 'Three-quarter' ? 'Angle' : v })));
  for (const z of ZONES) {
    const sw = el('div', { className: 'sws' });
    const btns = z.sw.map(h => { const b = el('button', { type: 'button', className: 'sw', title: h, onclick: () => setColour(z, h) }); b.style.setProperty('--c', h); b.setAttribute('aria-label', `${z.name} ${h}`); sw.append(b); return [h, b]; });
    const pick = el('input', { type: 'color', className: 'pick', oninput: e => setColour(z, e.target.value) }); pick.setAttribute('aria-label', `${z.name}: any colour`);
    sw.append(pick);
    const undo = el('button', { type: 'button', className: 'undo', textContent: 'Undo', onclick: () => { delete S.c[z.id]; apply(); } });
    undo.setAttribute('aria-label', `${z.name}: back to today’s colour`);
    const row = el('div', { className: 'zone' }, el('div', { className: 'zh' }, el('span', { textContent: z.name }), undo), sw);
    $('#zones').append(row); rows[z.id] = { row, btns, pick, undo };
  }
  for (const p of PARTS) {
    const box = el('input', { type: 'checkbox', onchange: e => setPart(p, e.target.checked) });
    const notes = el('ul', { className: 'notes' }), chip = el('i', { className: 'act' }); chip.setAttribute('aria-hidden', 'true');
    $(p.add ? '#adds' : '#fitted').append(el('div', { className: 'part' },
      el('label', {}, box, icon(p.id, 'ic pic'), el('span', {}, el('b', { textContent: p.name }), el('small', { textContent: p.sub })), chip), notes));
    rows[p.id] = { box, notes, chip };
  }
  $('#link').onclick = async () => { const url = location.origin + location.pathname + encode(true); try { await navigator.clipboard.writeText(url); say('Link copied'); } catch { prompt('Copy this link', url); } };
  $('#shot').onclick = () => { cam.clearViewOffset(); renderer.render(scene, cam); // picture without the menu shift
    save(renderer.domElement.toDataURL('image/png'), 'rc100-tryon.png'); draw(); };
  $('#pal').onclick = () => {
    const out = {}, skipped = [];
    for (const z of ZONES) if (S.c[z.id]) {
      if (z.shared) { skipped.push(z.name.toLowerCase()); continue; } // that Blender material is also used on other parts
      for (const [mat, k] of Object.entries(z.mats)) out[mat] = { color: new THREE.Color(S.c[z.id]).multiplyScalar(k).toArray().map(v => +Math.min(1, v).toFixed(4)) };
    }
    save(URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' })), 'palette.json');
    say(skipped.length ? `Saved without ${skipped.join(', ')}: Blender shares that material with other parts` : 'palette.json saved');
  };
  $('#reset').onclick = () => { S = blank(); apply(); };
  addEventListener('hashchange', () => { const g = goOf(); const s = decode(location.hash); if (s) { S = s; apply(); } if (g && td) go(g); });
}
function save(href, name) { const a = el('a', { href, download: name }); a.click(); }
let tt; function say(t) { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => e.classList.remove('on'), 3200); }
function ui() {
  for (const z of ZONES) {
    const r = rows[z.id], c = current(z);
    r.row.hidden = !!z.needs && !S.on[z.needs]; r.pick.value = c; r.undo.hidden = !S.c[z.id];
    for (const [h, b] of r.btns) b.setAttribute('aria-pressed', String(h === S.c[z.id]));
  }
  for (const p of PARTS) {
    const r = rows[p.id]; r.box.checked = S.on[p.id]; act(r.chip, !S.on[p.id], S.on[p.id] ? 'Take off' : 'Put on'); r.box.closest('.part').classList.toggle('isoff', !S.on[p.id]);
    r.notes.replaceChildren(...(S.on[p.id] && (p.add || p.id === 'clipguard') ? fitFor(p.id).map(n => el('li', { className: n.lvl, textContent: n.t })) : []));
  }
}
const TABS = ['look', 'apart', 'cables', 'upgrades'];
function tab(name) { sync(); if (name !== 'cables' && route) showRun(null); for (const t of TABS) { $('#p-' + t).hidden = t !== name; $('#t-' + t).setAttribute('aria-selected', String(t === name)); $('#t-' + t).tabIndex = t === name ? 0 : -1; } $('#sup').hidden = !slot || name === 'upgrades'; }
for (const t of TABS) { const b = $('#t-' + t); b.onclick = () => { fold(false); if (b.getAttribute('aria-selected') !== 'true') $('#pbody').scrollTop = 0; tab(t); }; b.onkeydown = e => { if (/Arrow(Left|Right)/.test(e.key)) { const o = TABS[(TABS.indexOf(t) + (e.key === 'ArrowRight' ? 1 : TABS.length - 1)) % TABS.length]; tab(o); $('#t-' + o).focus(); } }; }
build(); buildUpgrades(); ui(); paintBg(); look(view);
load().catch(e => { console.error(e); fail('The bike model didn’t load. Check the connection and reload the page.'); });
