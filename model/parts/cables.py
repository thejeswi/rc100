"""The three cable systems, built the way they are assembled (terms from Park Tool, "Cutting and Sizing Cable Housing").

One cable runs unbroken from the cable head in the lever to the end cap.  Around it, in order:
    cable anchor (lever) > ferrule > housing > ferrule > housing stop > bare cable > housing stop >
    ferrule > housing > ferrule > barrel adjuster > pinch bolt > cable end cap
  F  front brake : full housing, right lever -> front caliper
  R  rear brake  : segmented housing, left lever -> two stops under the top tube -> rear caliper
  S  shift       : segmented housing, R7 -> stop under the down tube -> BB cable guide -> chainstay stop -> derailleur
Brake housing is 5 mm (wound), shift housing 4 mm (compressionless).
Routes and stops come from refs/photos/01, 02, 07, 08, 09 (about 10 mm of error).  The BB cable guide is
assumed: the photos show the bare wire on both sides of it, not the guide itself.

build() draws them for renders and stores the same paths in scene['rig_cables'] for the web page.
"""
import json, math
import bpy
from mathutils import Vector
from .common import cyl, tube, box
from .frame_bits import _cs_pt

V = lambda *a: Vector(a)


def STOPS(G):
    """name -> (centre, cable direction, direction towards the tube)"""
    TT_F, TT_R, BB, DT_F = (Vector(G[k]) for k in ('TT_F', 'TT_R', 'BB', 'DT_F'))
    a = (TT_R - TT_F).normalized(); L = (TT_R - TT_F).length
    n = Vector((a.z, 0, -a.x)).normalized(); n = n if n.z > 0 else -n
    out = {}
    th = math.radians(24); up = (n * math.cos(th) + Vector((0, -math.sin(th), 0))).normalized()   # below, slightly left
    for nm, s in (('ttfront', .072), ('ttrear', L - .062)):
        r = .0185 - .0020 * s / L
        out[nm] = (TT_F + a * s - up * (r + .0048), a, up)
    b = (BB - DT_F).normalized(); LD = (BB - DT_F).length
    m = Vector((b.z, 0, -b.x)).normalized(); m = m if m.z > 0 else -m
    h = .0235 + .0035 * .84
    out['dtright'] = (DT_F + b * (LD * .16) - m * (h + .0044) + Vector((0, -.011, 0)), b, m)
    out['dtleft'] = (DT_F + b * (LD * .16) - m * (h + .0044) + Vector((0, .011, 0)), b, m)
    p, q = _cs_pt(-.350), _cs_pt(-.300)
    d = (p - q).normalized(); w = Vector((0, 1, 0)).cross(d).normalized(); w = w if w.z > 0 else -w
    out['chainstay'] = (p - w * .0136, d, w)
    return out


def _spline(P, step=.004):
    """Clamped cubic B-spline, sampled about every `step` metres."""
    P = [Vector(p) for p in P]; n = len(P)
    if n == 2: k = max(1, int((P[1] - P[0]).length / step)); return [P[0].lerp(P[1], i / k) for i in range(k + 1)]
    d = min(3, n - 1); U = [0] * d + list(range(n - d + 1)) + [n - d] * d
    m = max(8, int(sum((b - a).length for a, b in zip(P, P[1:])) / step)); out = []
    for i in range(m + 1):
        u = (n - d) * i / m; k = min(int(u), n - d - 1) + d; D = [P[j + k - d].copy() for j in range(d + 1)]
        for r in range(1, d + 1):
            for j in range(d, r - 1, -1):
                a0, a1 = U[j + k - d], U[j + 1 + k - r]; al = 0 if a1 == a0 else (u - a0) / (a1 - a0)
                D[j] = D[j - 1] * (1 - al) + D[j] * al
        out.append(D[d])
    return out


def _under_tape(side, y_exit):
    """Points beside the bar, on its front lower side, from the lever clamp towards the stem."""
    rig = json.loads(bpy.context.scene[f'rig_bar_{side}'])
    P = [Vector(p) for p in rig['black'] + rig['white'][1:]]
    k = min(range(len(P)), key=lambda i: abs(P[i].z - (P[0].z - .010)) + (0 if abs(P[i].y) > .19 else 9))
    out, last = [], None
    for i in range(k, 0, -1):
        if abs(P[i].y) < y_exit: break
        t = (P[i] - P[i - 1]).normalized(); w = V(.86, 0, -.5); w = (w - t * w.dot(t)).normalized()
        q = P[i] + w * .0143
        if last is None or (q - last).length > .012: out.append(q); last = q
    return out


def _end(S, nm, k): return S[nm][0] + S[nm][1].normalized() * k * .0065


def build(M, G, ck, bk, ADJ):
    S = STOPS(G); dirn = lambda nm: S[nm][1].normalized(); Lv = ck['levers']; BB = Vector(G['BB'])
    runs = {}

    # ---- F: front brake, one full-length housing
    a, w, d = Lv['R']['brake'], bk['front_wire'], Vector(bk['front_dir']); e = Vector(bk['front_entry'])
    t = _under_tape('R', .085)
    runs['F'] = {'kind': 'brake', 'segs': [
        ['lever', _spline(a[:3])],
        ['housing', _spline(a[2:] + t + [t[-1] + V(.020, .012, -.012), V(.507, -.066, .845), V(.497, -.062, .795), e + d * .045, e + d * .012, e - d * .004])],
        ['caliper', _spline([e - d * .004, w[0]]) + _spline(w)[1:]]]}

    # ---- R: rear brake, two housings with bare cable under the top tube
    a, w, d = Lv['L']['brake'], bk['rear_wire'], Vector(bk['rear_dir']); e = Vector(bk['rear_entry'])
    t = _under_tape('L', .085); f0, x = _end(S, 'ttfront', -1), dirn('ttfront'); r0, y = _end(S, 'ttrear', 1), dirn('ttrear')
    runs['R'] = {'kind': 'brake', 'segs': [
        ['lever', _spline(a[:3])],
        ['housing', _spline(a[2:] + t + [t[-1] + V(.016, -.012, -.014), V(.480, .060, .845), V(.452, .050, .808), V(.424, .036, .790), V(.386, .0305, .7835), f0 - x * .024 + V(0, .004, 0), f0 - x * .008, f0])],
        ['bare', _spline([f0, r0])],
        ['housing', _spline([r0, r0 + y * .012, r0 + y * .034 + V(0, .012, .004), V(-.128, .0300, .7300), V(-.156, .0335, .7420), e + d * .034, e + d * .012, e - d * .004])],
        ['caliper', _spline([e - d * .004, w[0]]) + _spline(w)[1:]]], 'sleeve': [.420, .370]}

    # ---- S: shift cable
    a, sd = Lv['R']['shift'], Vector(Lv['R']['shift_dir']); se = a[-1]
    d0, z = _end(S, 'dtright', -1), dirn('dtright'); c0, c1, c = _end(S, 'chainstay', -1), _end(S, 'chainstay', 1), dirn('chainstay'); A = Vector(ADJ)
    guide = [V(.024, -.011, BB.z - .0205), V(.006, -.0125, BB.z - .0252), V(-.014, -.0150, BB.z - .0250), V(-.032, -.0200, .2470)]
    runs['S'] = {'kind': 'shift', 'segs': [
        ['lever', _spline(a)],
        ['housing', _spline([se, se + sd * .030, V(.545, -.075, .905), V(.545, .000, .868), V(.522, .040, .820), V(.482, .036, .775), V(.446, .004, .752),
                             V(.420, -.027, .738), V(.392, -.0335, .716), d0 - z * .036 + V(0, -.009, .004), d0 - z * .010, d0])],
        ['bare', _spline([d0, _end(S, 'dtright', 1), guide[0]]) + _spline(guide)[1:] + _spline([guide[-1], guide[-1].lerp(c0, .5), c0])[1:] + _spline([c0, c1])[1:]],
        ['housing', _spline([c1, c1 + c * .014, V(-.386, -.0800, .3060), V(-.408, -.0850, .3190), V(-.442, -.0830, .3350), V(-.478, -.074, .3420), V(-.500, -.068, .3270), V(-.492, -.065, .3110), V(-.470, -.064, .3120), A])],
        ['derailleur', _spline([A, V(-.432, -.0615, .307), V(-.416, -.0575, .294), V(-.4095, -.056, .288)]) + _spline([V(-.4095, -.056, .288), V(-.401, -.0585, .277), V(-.391, -.060, .268)])[1:]]],
        'sleeve': [.428, .374]}

    # ---- assumed plastic cable guide under the bottom bracket shell
    box((.000, -.010, BB.z - .0228), (.034, .022, .0028), M['MATTE'], 'frame_stop_bbguide', bevel=.0008)
    cyl((.000, -.004, BB.z - .0250), (.000, -.004, BB.z - .0236), .0030, M['STEEL'], 'frame_stop_bbguide_screw', seg=16)

    # ---- draw for renders; the tape hides housing next to the bar, so start where it leaves the bar
    for k, r in runs.items():
        R, wr = (.0025, .0008) if r['kind'] == 'brake' else (.0020, .0006); hs = [s for s in r['segs'] if s[0] == 'housing']
        for i, (typ, pts) in enumerate(r['segs']):
            if typ == 'bare': tube(pts, wr, M['STEEL'], f'cable_{k}_bare', bevel_res=2)
            if typ != 'housing': continue
            vis = pts
            if k in 'FR' and i == 1:
                rig = json.loads(bpy.context.scene[f"rig_bar_{'R' if k == 'F' else 'L'}"]); bar = [Vector(q) for q in rig['black'] + rig['white']]
                n = max(j for j, p in enumerate(pts) if min((p - q).length for q in bar) < .0165); vis = pts[n:]
            tube(vis, R, M['MATTE'], f'cable_{k}_housing', bevel_res=4)
            for end, q in ((0, 6), (-1, -7)):
                if vis is not pts and end == 0: continue
                p, u = pts[end], (pts[q] - pts[end]).normalized(); cyl(p, p + u * .009, R + .0006, M['BLACK'], f'cable_{k}_ferrule', seg=20)
        if 'sleeve' in r:
            x0, x1 = r['sleeve']; p = [q for q in hs[0][1] if x1 <= q.x <= x0 and q.z < .80]
            r['sleeve'] = p; tube(p, R + .0017, M['RUBBER'], f'cable_{k}_sleeve', bevel_res=4)
    mm = lambda ps: [[round(c * 1000, 2) for c in p] for p in ps]
    bpy.context.scene['rig_cables'] = json.dumps({k: {'kind': r['kind'], 'segs': [[t, mm(p)] for t, p in r['segs']], 'sleeve': mm(r.get('sleeve', []))} for k, r in runs.items()})
    for k, r in runs.items():
        print('CABLE', k, [(t, round(sum((b - a).length for a, b in zip(p, p[1:])) * 1000)) for t, p in r['segs']])
    return {}
