"""web/raw.glb -> web/slim.glb without changing how anything looks.

    blender -b --factory-startup -P slim_web.py

1. Drops triangles that sit inside other solid surfaces of the SAME piece. A piece never comes apart on the page, so they
   can't be seen in any view or take-apart step. A triangle stays if one ray from any of its sample points gets out.
2. Stores a mesh once when two nodes have the same shape in another position (front and rear wheel, both brakes).
Visible triangles, their corners and their normals are copied over untouched.
"""
import json, math, os, struct, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
# pieces where a culled sliver showed through a gap in the picture comparison: left as they are
WHOLE = {'taillight', 'headlight', 'collar', 'cupR', 'cupL', 'leverR_clamp', 'leverL_clamp'}
RIM = {'rd_body'}
HERE = os.path.dirname(os.path.abspath(__file__)); RAYS, STEP, EPS = 192, 0.0025, 1e-5
b = open(os.path.join(HERE, 'web', 'raw.glb'), 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
J = json.loads(b[20:20 + n]); BIN = b[28 + n:]
KIND = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
def read(i):
    a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; w = {'SCALAR': 1, 'VEC3': 3}[a['type']]; assert 'byteStride' not in v
    return np.frombuffer(BIN, KIND[a['componentType']], a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
def world(nd):
    assert 'rotation' not in nd and 'matrix' not in nd and 'children' not in nd, nd
    return np.array(nd.get('scale', [1, 1, 1])), np.array(nd.get('translation', [0, 0, 0]))
nodes = []
for nd in J['nodes']:
    if 'mesh' not in nd: continue                    # empty groups left over from the drivetrain import
    pr = J['meshes'][nd['mesh']]['primitives']; assert len(pr) == 1; p = pr[0]; s, t = world(nd); m = J['materials'][p['material']]
    nodes.append({'name': nd['name'], 'mat': p['material'], 'P': read(p['attributes']['POSITION']) * s + t, 'N': read(p['attributes']['NORMAL']), 'I': read(p['indices']).reshape(-1, 3).astype(np.int64),
                  'two': m.get('doubleSided', False), 'clear': m.get('alphaMode', 'OPAQUE') != 'OPAQUE', 'node': nd})
groups = {}
for k, o in enumerate(nodes):
    mod, _, _, pc = (o['name'].split('|') + [''])[:4]; groups.setdefault(('', pc) if pc else (mod, ''), []).append(k)      # pieceless parts can be hidden per module
i = np.arange(RAYS) + .5; ph = np.arccos(1 - 2 * i / RAYS); th = math.pi * (1 + 5 ** .5) * i
DIRS = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); rng = np.random.default_rng(1); DIRS = DIRS[rng.permutation(RAYS)]

def scan(key):
    ks = [k for k in groups[key]]; V, F, own = [], [], []
    for k in ks:
        if nodes[k]['clear']: continue
        o = nodes[k]; base = len(V); V += [tuple(p) for p in o['P']]; F += [tuple(int(x) + base for x in f) for f in o['I']]; own += [o['two']] * len(o['I'])
    out = {k: np.ones(len(nodes[k]['I']), bool) for k in ks}
    if not F or key[1].startswith('tpl_') or key[1] in WHOLE: return out
    T = BVHTree.FromPolygons(V, F, all_triangles=True)
    def free(p, d):
        d = Vector(d); p = Vector(p) + d * EPS
        for _ in range(40):
            h = T.ray_cast(p, d)
            if h[0] is None: return True
            if h[3] > EPS and (own[h[2]] or h[1].dot(d) > 0): return False      # solid from the viewer's side
            p = h[0] + d * EPS
        return True
    for k in ks:
        o = nodes[k]; A = o['P'][o['I']]; nn = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); L = np.linalg.norm(nn, axis=1)
        for f in range(len(A)):
            if L[f] < 1e-14: out[k][f] = False; continue
            nf = nn[f] / L[f]; e = max(np.linalg.norm(A[f] - np.roll(A[f], 1, 0), axis=1)); g = min(12, max(2, math.ceil(e / STEP)))
            W = [(1 / 3, 1 / 3, 1 / 3)] + [((a + .06) / (g + .18), (c + .06) / (g + .18), (g - a - c + .06) / (g + .18)) for a in range(g + 1) for c in range(g + 1 - a)]
            c = DIRS @ nf; ds = DIRS[c > .01]; ds = np.concatenate([ds, -DIRS[c < -.01]]) if len(ds) < RAYS else ds
            if o['two']: ds = np.concatenate([ds, -ds])
            out[k][f] = any(free(np.dot(w, A[f]), d) for w in W for d in ds)
    if key[1] in RIM:                                       # tight gaps inside: also keep whatever touches a visible surface
        near = {tuple(np.round(p, 5)) for k in ks for p in nodes[k]['P'][nodes[k]['I'][out[k]]].reshape(-1, 3)}
        for k in ks: out[k] |= np.array([any(tuple(np.round(p, 5)) in near for p in nodes[k]['P'][f]) for f in nodes[k]['I']])
    return out

jobs = sorted(groups, key=lambda g: -sum(len(nodes[k]['I']) for k in groups[g])); keep = {}
kids = []; C = max(1, (os.cpu_count() or 2) - 1)
import pickle, tempfile
tmp = tempfile.mkdtemp()
for c in range(C):                                                         # simple fork pool: deal the pieces out
    pid = os.fork()
    if pid == 0:
        try:
            r = {}
            while True:                                                    # claim jobs through O_EXCL files
                todo = None
                for q, g in enumerate(jobs):
                    try: os.close(os.open(f'{tmp}/{q}', os.O_CREAT | os.O_EXCL)); todo = g; break
                    except FileExistsError: continue
                if todo is None: break
                r.update(scan(todo))
            pickle.dump(r, open(f'{tmp}/r{c}', 'wb')); os._exit(0)
        except BaseException as e: print('KID', repr(e), flush=True); os._exit(1)
    kids.append(pid)
assert all(os.waitpid(p, 0)[1] == 0 for p in kids), 'a worker failed'
for c in range(C): keep.update(pickle.load(open(f'{tmp}/r{c}', 'rb')))
__import__('shutil').rmtree(tmp)

# ---- same shape elsewhere?
def fit(a, c):
    if len(a['P']) != len(c['P']) or a['mat'] != c['mat'] and json.dumps({**J['materials'][a['mat']], 'name': 0}) != json.dumps({**J['materials'][c['mat']], 'name': 0}) or a['I'].shape != c['I'].shape or not (a['I'] == c['I']).all(): return None
    x, y = a['P'], c['P']; mx, my = x.mean(0), y.mean(0); U, S, Vt = np.linalg.svd((x - mx).T @ (y - my)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    if np.abs((x - mx) @ R.T + my - y).max() > 4e-6 or np.abs(a['N'] @ R.T - c['N']).max() > 4e-3: return None
    if np.abs(R - np.eye(3)).max() < 1e-5: R = np.eye(3)
    return R, my - R @ mx
def quat(R):
    K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], np.trace(R)]]) / 3
    w, v = np.linalg.eigh(K); return [float(q) for q in v[:, -1]]
like = {}
for k, o in enumerate(nodes):
    if '|tpl_' in o['name']: continue
    for m in range(k):
        if m in like: continue
        r = fit(nodes[m], o)
        if r: like[k] = (m, r); keep[m] = keep[m] | keep[k]; break

buf = bytearray(); views, accs, meshes, outn, at = [], [], [], [], {}
def put(a, target, ct, ty, mm=False):
    while len(buf) % 4: buf.append(0)
    views.append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes, 'target': target}); buf.extend(a.tobytes())
    accs.append({'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a) if a.ndim > 1 else a.size, 'type': ty, **({'min': a.min(0).tolist(), 'max': a.max(0).tolist()} if mm else {})}); return len(accs) - 1
for k, o in enumerate(nodes):
    nd = {'name': o['name'], **({'extras': o['node']['extras']} if 'extras' in o['node'] else {})}
    if k in like:
        m, (R, t) = like[k]; nd.update(mesh=at[m], translation=[float(x) for x in t])
        if (R != np.eye(3)).any(): nd['rotation'] = quat(R)
        outn.append(nd); continue
    F = o['I'][keep[k]]
    if not len(F): print('EMPTY', o['name']); continue
    used, inv = np.unique(F, return_inverse=True); I = inv.reshape(-1).astype(np.uint16 if len(used) < 65535 else np.uint32)
    p = {'attributes': {'POSITION': put(o['P'][used].astype(np.float32), 34962, 5126, 'VEC3', True), 'NORMAL': put(o['N'][used].astype(np.float32), 34962, 5126, 'VEC3')}, 'indices': put(I, 34963, 5123 if I.dtype == np.uint16 else 5125, 'SCALAR'), 'material': o['mat']}
    at[k] = len(meshes); meshes.append({'name': J['meshes'][o['node']['mesh']].get('name', o['name']), 'primitives': [p]}); outn.append({**nd, 'mesh': at[k]})
while len(buf) % 4: buf.append(0)
G = {'asset': J['asset'], 'scene': 0, 'scenes': [{'name': 'Scene', 'nodes': list(range(len(outn)))}], 'nodes': outn, 'meshes': meshes, 'materials': J['materials'], 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(buf)}], **{k: J[k] for k in ('extensionsUsed', 'extensionsRequired') if k in J}}
j = json.dumps(G, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
open(os.path.join(HERE, 'web', 'slim.glb'), 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(buf)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(buf), 0x004E4942) + bytes(buf))
tot = sum(len(o['I']) for o in nodes); left = sum(int(keep[k].sum()) for k in range(len(nodes)) if k not in like)
print(f'SLIM triangles drawn {tot} -> {sum(int(keep[like[k][0] if k in like else k].sum()) for k in range(len(nodes)))}, stored {left}; shared {len(like)} of {len(nodes)} meshes')
cut = sorted(((int((~keep[k]).sum()), len(nodes[k]['I']), nodes[k]['name']) for k in range(len(nodes)) if k not in like), reverse=True)[:16]; print('CUT', cut)
