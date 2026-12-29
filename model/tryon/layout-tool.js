/* Build tool, not part of the page: measures every taken-off piece and turns it flat towards the viewer (+z, the drive side). layout.mjs runs it, layout.py finds the places. */
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D = Math.PI / 180;
const LEFT = /^(leverL_|crankL|cupL|pinchL)/;                                  // turned round, so their outside faces you
const FACE = { saddle: 'y', bar: 'x', fork: 'x', faceplate: 'x', phone: 'y', taillight: 'z', headlight: 'z', pedalR: 'y', pedalL: 'y', stem: 'z' };

function measure(p, tmp = V()) { // points of the piece in its own axes
  const pts = [], M = new THREE.Matrix4(), I = new THREE.Matrix4(), inv = p.g.matrixWorld.clone().invert();
  p.g.updateWorldMatrix(true, true); inv.copy(p.g.matrixWorld).invert();
  p.g.traverse(m => {
    const P = m.isMesh && m.visible && m.geometry.attributes.position; if (!P?.count) return; const step = Math.max(1, Math.floor(P.count / (m.isInstancedMesh ? 8 : 500))), idx = m.geometry.index, end = Math.min(idx?.count ?? P.count, m.geometry.drawRange.count);
    M.multiplyMatrices(inv, m.matrixWorld);
    for (let k = 0; k < (m.isInstancedMesh ? m.count : 1); k++) { const W = m.isInstancedMesh ? (m.getMatrixAt(k, I), I.premultiply(M)) : M;
      for (let i = 0; i < end; i += step) pts.push(tmp.fromBufferAttribute(P, idx ? idx.getX(i) : i).applyMatrix4(W).clone()); }
  });
  return pts;
}
function flat(id, pts) { // turn the piece flat towards the viewer, long side level
  const b = new THREE.Box3().setFromPoints(pts), s = b.getSize(V()), c = b.getCenter(V());
  const face = FACE[id] ?? (s.z <= Math.min(s.x, s.y) * 1.35 ? 'z' : s.y <= s.x ? 'y' : 'x'), q = new THREE.Quaternion();
  if (face === 'y') q.setFromAxisAngle(V(1, 0, 0), 90 * D); else if (face === 'x') q.setFromAxisAngle(V(0, 1, 0), -90 * D); else if (LEFT.test(id)) q.setFromAxisAngle(V(0, 1, 0), 180 * D);
  const f = pts.map(p => p.clone().sub(c).applyQuaternion(q)), size = a => { const C = Math.cos(a), S = Math.sin(a); let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const p of f) { const x = p.x * C - p.y * S, y = p.x * S + p.y * C; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return { w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, a }; };
  let best = size(0); if (id !== 'chain' && !/^w[fr]_(tyre|tube|rim)/.test(id)) for (let d = -44; d <= 45; d += 1.5) { const t = size(d * D); if (t.w * t.h < best.w * best.h * (best.a ? 1 : .94)) best = t; }
  if (best.h > best.w * 1.15 && best.h > .1) best = size(best.a - 90 * D * (best.a > 0 ? 1 : -1));
  q.premultiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), best.a));
  const mid = c.clone().add(V(best.cx, best.cy, 0).applyQuaternion(q.clone().invert()));
  return { id, q, mid, w: best.w, h: best.h };
}
window.__flat = td => { td.freeze(() => { window.__out = [...td.pieces.values()].filter(p => !p.id.startsWith('fit_')).map(p => {
  const pts = measure(p); if (!pts.length) return null; if (/^(frame$|stop_)/.test(p.id)) return { id: p.id, stay: true, pts: p.id === 'frame' ? pts.map(v => [v.x, v.y]) : [] };
  const f = flat(p.id, pts); return { id: p.id, q: f.q.toArray(), mid: f.mid.toArray(), w: f.w, h: f.h }; }).filter(Boolean); }); return window.__out; };
