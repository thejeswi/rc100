"""Bottle cage and ABUS Bordo holder, measured from refs/photos/01 and 02.

The camera of photo 01 was solved from known frame points (tools/photo_camera.py),
so numbers here are read off the picture in two local frames, in millimetres:
  cage   cp(u, y, h)   u along the down tube from the BB, h above the tube axis
  holder lp(f, y, v)   f forward from the seat tube axis, v along the seat tube from the BB
About +-3 mm. Not visible in any photo, so estimated: left side of the holder, spine width, bolt positions.
Confirmed by the owner: two screws each; the cage is half wire, half plastic.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from .common import cyl, box, tube, loft, link, annulus

Y = Vector((0.0, 1.0, 0.0))
CAGE_BOLTS = (229.0, 293.0)          # mm from the BB along the down tube, 64 mm apart
LOCK_BOLTS = (182.0, 246.0)          # mm from the BB along the seat tube; estimated, in line with the holder's windows


def _smooth(ctrl, subs=6):
    p = [Vector(c) for c in ctrl]
    e = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(len(p) - 1):
        a, b, c, d = e[i:i + 4]
        for k in range(subs):
            t = k / subs
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-1]]


def _rr(x0, x1, y0, y1, r, seg=4):
    """rounded rectangle, counter-clockwise; r may be one value or (x1y1, x0y1, x0y0, x1y0)"""
    r = r if isinstance(r, tuple) else (r,) * 4
    pts = []
    for (cx, cy, sx, sy, a0), q in zip(((x1, y1, -1, -1, 0), (x0, y1, 1, -1, 90), (x0, y0, 1, 1, 180), (x1, y0, -1, 1, 270)), r):
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + sx * q + q * math.cos(a), cy + sy * q + q * math.sin(a)))
    return pts


def _slab(outline, put, lo, hi, mat, name, edge=0.8):
    """2D outline extruded from lo to hi with a small bevel on both faces; put(a, b, depth) -> world"""
    cx = sum(p[0] for p in outline) / len(outline); cy = sum(p[1] for p in outline) / len(outline)
    R = max(max(abs(p[0] - cx), abs(p[1] - cy)) for p in outline); s = 1 - edge / R; d = edge * (1 if hi > lo else -1)
    secs = [[put(cx + (a - cx) * k, cy + (b - cy) * k, z) for a, b in outline] for z, k in ((lo, s), (lo + d, 1), (hi - d, 1), (hi, s))]
    ob = loft(secs, mat, name, smooth_sides=False, cap_ends=True)
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
    _auto(ob); return ob


def _auto(ob, deg=32):
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(deg))


def _cut(ob, tools):
    for t in tools:
        m = ob.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = t; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me
    for t in tools: bpy.data.objects.remove(t, do_unlink=True)
    _auto(ob)


def _text(body, at, x, y, size, mat, name, depth=0.0003):
    c = bpy.data.curves.new(name, 'FONT'); c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, depth, 'CENTER', 'CENTER'
    c.resolution_u = 3; ob = bpy.data.objects.new(name, c); link(ob); c.materials.append(mat)
    m = Matrix((x, y, x.cross(y))).transposed().to_4x4(); m.translation = at; ob.matrix_world = m
    return ob


def _strap(path, side, half, thick, mat, name):
    secs = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); n = t.cross(side).normalized(); w, h = half[i], thick / 2; c = h * .55
        secs.append([p + side * a + n * b for a, b in ((w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c), (-w + c, -h), (w - c, -h))])
    ob = loft(secs, mat, name, smooth_sides=True, cap_ends=True); _auto(ob, 40); return ob


# ------------------------------------------------------------------ bottle cage
def cage(M, G):
    BB = G['BB']; a = (G['DT_F'] - BB).normalized(); n = Vector((-a.z, 0, a.x))
    cp = lambda u, y, h: BB + (a * u + Y * y + n * h) * .001
    # flat plastic spine on two standoffs, bolt heads sunk in
    secs = []
    for u, w, lo, hi in ((213, 5.5, 29.2, 32.4), (214.2, 6.6, 28.6, 33.4), (219, 9.2, 28, 35), (226, 10, 28, 35.4), (296, 10, 28, 35.4), (303, 8.6, 28.4, 35), (309, 5.6, 29.4, 34.4), (310.5, 4.6, 30, 33.9)):
        secs.append([cp(u, y, h) for y, h in _rr(-w, w, lo, hi, min(1.6, (hi - lo) * .4), 3)])
    sp = loft(secs, M['MATTE'], 'bottle_cage_spine', smooth_sides=True, cap_ends=True)
    bm = bmesh.new(); bm.from_mesh(sp.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(sp.data); bm.free()
    _cut(sp, [cyl(cp(u, 0, 31.2), cp(u, 0, 37), .0056, M['MATTE'], f'_c{i}', seg=24) for i, u in enumerate(CAGE_BOLTS)])
    for i, (u, tag) in enumerate(zip(CAGE_BOLTS, 'ab')):
        cyl(cp(u, 0, 24.6), cp(u, 0, 28.2), .0062, M['MATTE'], f'bottle_cage_foot_{tag}', seg=20)
        cyl(cp(u, 0, 25), cp(u, 0, 31.6), .0024, M['STEEL'], f'bottle_bolt_shank_{tag}', seg=10)
        cyl(cp(u, 0, 31.3), cp(u, 0, 34.6), .0043, M['STEEL'], f'bottle_bolt_m5_{tag}', seg=20)
        cyl(cp(u, 0, 34.5), cp(u, 0, 34.75), .0021, M['BLACK'], f'bottle_bolt_socket_{tag}', seg=6, smooth_shade=False)
    # one 5 mm wire: out under the bottle, back along both sides, over the front in an arch
    half = [(222, 4.5, 31), (212, 7.5, 32.5), (190, 21, 50.5), (172, 32.5, 67), (168.5, 34.8, 73.5), (172.5, 35.4, 78.6), (182, 35.5, 79.4), (212, 35.4, 77), (242, 35, 74.6), (252, 34.6, 75.6), (258, 33.4, 80), (261.5, 30.5, 88), (265.5, 23, 97), (270, 11, 102.6), (271.5, 0, 104)]
    pts = [cp(u, -y, h) for u, y, h in half] + [cp(u, y, h) for u, y, h in half[-2::-1]]
    tube(_smooth(pts, 5), .0025, M['BLACK'], 'bottle_cage_wire', bevel_res=4, spline='POLY')
    # neck and the forked lip that clicks into the bottle's groove
    _strap(_smooth([cp(304, 0, 32), cp(312, 0, 32.4), cp(319, 0, 34.8), cp(325, 0, 38.5), cp(329, 0, 41)], 4), Y, [(6.4 - 1.0 * math.sin(math.pi * i / 13) + max(0, i - 11) * .9) * .001 for i in range(17)], .0046, M['MATTE'], 'bottle_cage_neck')
    secs = []
    for i in range(17):
        s = -1 + i / 8; q = abs(s); e = 1 if q < .9 else .72
        b, t = Vector((324.5 + 4.5 * q, 35.6 + 5.4 * q * q)), Vector((335.5 + 1.5 * q, 43.5 + 9.5 * q ** 1.7 - (3 if q == 1 else 0)))
        d = (t - b).normalized(); w = Vector((d.y, -d.x)) * 1.9 * e; ring = [b - w * .6, b + w, b.lerp(t, .6) + w, t + w * .35, t - w * .35, b.lerp(t, .6) - w]
        secs.append([cp(p.x, 18.5 * s, p.y) for p in ring])
    fk = loft(secs, M['MATTE'], 'bottle_cage_fork', smooth_sides=True, cap_ends=True); _auto(fk, 50)


# ------------------------------------------------------------------ lock and holder
CROSS = [(19.5, -15), (22, -20), (25, -22), (49, -22), (57.8, -17.5), (58.4, -16.5), (58.4, 16.5), (57.8, 17.5), (49, 22), (25, 22), (22, 20), (19.5, 15)]


def _perimeter(step=1.7):
    out = []
    for i, p in enumerate(CROSS):
        q = CROSS[(i + 1) % len(CROSS)]; m = max(1, round(math.dist(p, q) / step))
        out += [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m)]
    return out


def _rim(f):
    """height of the holder's edge: high at the back, a U for the key housing, lower lip at the front"""
    if f < 39.5: return 290 + 32 * min(1, (39.5 - f) / 15) ** 2.4
    return 290 + 17.5 * min(1, (f - 39.5) / 12.5) ** 2.4


def lock(M, G):
    BB, S = G['BB'], G['V'].normalized(); F = Vector((S.z, 0, -S.x))
    lp = lambda f, y, v: BB + (F * f + Y * y + S * v) * .001
    P = _perimeter(); c = 39.0
    ins = lambda p, d: (c + (p[0] - c) * (1 - d / 19.5), p[1] * (1 - d / 22))
    rows = [[lp(*ins(p, 1.4), 150) for p in P], [lp(*p, 151.4) for p in P], [lp(*p, 215) for p in P], [lp(*p, 282) for p in P]]
    rows += [[lp(*p, 282 + (_rim(p[0]) - .5 - 282) * k) for p in P] for k in (.35, .7, 1)]
    rows += [[lp(*ins(p, .6), _rim(p[0])) for p in P], [lp(*ins(p, 2.0), _rim(p[0])) for p in P], [lp(*ins(p, 2.6), _rim(p[0]) - .6) for p in P], [lp(*ins(p, 2.6), 154) for p in P]]          # hollow: the lock drops in
    body = loft(rows, M['MATTE'], 'bordo_holder_body', smooth_sides=True, cap_ends=True)
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(body.data); bm.free()
    # two crescent windows, the lower one is the upper one turned half a turn about the badge
    up = [(-17, 226.5), (-16.8, 234), (-15, 239.5), (-11.5, 244.5), (-3, 251.5), (6, 255.2), (16.8, 257), (16.8, 247.2), (8, 245.6), (0, 242), (-7.5, 237), (-13.5, 231)]
    lo = [(-y, 428 - v) for y, v in up]; tools = []
    for i, poly in enumerate((up, lo)):
        t = loft([[lp(f, y, v) for y, v in poly] for f in (54.2, 62)], M['MATTE'], f'_w{i}', smooth_sides=False, cap_ends=True)
        bm = bmesh.new(); bm.from_mesh(t.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(t.data); bm.free(); tools.append(t)
        for k in (0, 1, 3, 4):                               # ribs seen through the window
            y = (-9.5 + 5.4 * k) * (1 if i == 0 else -1); v0, v1 = _span(poly, y)
            if v1 - v0 > 2: cyl(lp(54.7, y, v0 - 1.5), lp(54.7, y, v1 + 1.5), .0008, M['BLACK'], f'bordo_holder_rib_{i}{k}', seg=6)
    tools += [cyl(lp(17, 0, v), lp(25, 0, v), .0029, M['MATTE'], f'_h{v}', seg=16) for v in LOCK_BOLTS]
    _cut(body, tools)
    for side, x, y0 in ((-1, F, -22.15), (1, -F, 22.15)):     # raised badge on both flanks
        ring = [(39.6 + a, v) for a, v in _rr(-4.4, 4.4, 210, 249, (.8, .8, 4.2, 4.2), 4)]
        tube([lp(f, y0, v) for f, v in ring + ring[:1]], .00045, M['MATTE'], f'bordo_holder_badge_{"RL"[side > 0]}', bevel_res=1, spline='POLY')
        _text('ABUS', lp(39.6, y0, 229.5), -S, x, .0088, M['MATTE'], f'bordo_holder_logo_{"RL"[side > 0]}')
    ring = _rr(-14.5, 12.5, 210, 218.4, (3.6, .8, .8, 3.6), 4)
    tube([lp(58.5, y, v) for y, v in ring + ring[:1]], .00045, M['MATTE'], 'bordo_holder_badge_F', bevel_res=1, spline='POLY')
    _text('ABUS', lp(58.5, -1, 214.2), Y, S, .0072, M['MATTE'], 'bordo_holder_logo_F')
    _slab(_rr(-3.2, 3.2, 290.5, 297, 1.4, 3), lambda a, b, d: lp(d, a, b), 57.5, 61, M['MATTE'], 'bordo_holder_stud', .7)
    for i, v in enumerate(LOCK_BOLTS): cyl(lp(15.6, 0, v), lp(20, 0, v), .008, M['MATTE'], f'bordo_holder_foot_{i}', seg=20)
    # rubber strap, hanging open as in the photos
    path = _smooth([lp(*q) for q in ((21.2, 0, 300), (20.6, 0, 322), (20.8, 0, 338), (27.5, 0, 349.5), (43, 0, 354), (62, 0, 350.5), (77, 0, 337.5), (91, 0, 320.5), (107, 0, 302))], 5)
    half = [(11 if i < 29 else 11 - 2.4 * min(1, (i - 29) / 8)) * .001 for i in range(len(path))]
    _strap(path, Y, half, .0026, M['RUBBER'], 'bordo_strap')
    e, d = path[-1], (path[-1] - path[-4]).normalized(); up_ = Y.cross(d).normalized(); up_ = up_ if up_.z > 0 else -up_
    q = path[-8]; st = bpy.data.objects['bordo_strap']; w = d.cross(Y)
    _cut(st, [loft([[q + d * a + Y * b + w * z for a, b in ((-.0034, -.0019), (.0034, -.0019), (.0034, .0019), (-.0034, .0019))] for z in (-.006, .006)], M['BLACK'], '_slot', smooth_sides=False, cap_ends=True)])
    for k in (0, 1): cyl(e - d * (.0062 - .0032 * k) + up_ * .0011 - Y * .0068, e - d * (.0062 - .0032 * k) + up_ * .0011 + Y * .0068, .0008, M['RUBBER'], f'bordo_strap_rib_{k}', seg=8)
    tube(_smooth([e - Y * .0096 + up_ * .0046, e - Y * .007 + up_ * .0016, e, e + Y * .007 + up_ * .0016, e + Y * .0096 + up_ * .0046], 4), .0014, M['RUBBER'], 'bordo_strap_lip', bevel_res=2, spline='POLY')
    # the folded lock: key housing in the notch, link plates behind it
    hous = _rr(27.6, 51, 292.4, 344, (4.5, 4.5, 11, 11), 6)
    _slab(hous, lambda a, b, d: lp(a, d, b), -24.2, -8, M['BLACK'], 'bordo_lock_housing', 1.1)
    _slab(_rr(28.4, 49.6, 319.5, 343, 3.6, 5), lambda a, b, d: lp(a, d, b), -26, -23.6, M['BLACK'], 'bordo_lock_keycover', .9)
    for k, dv in enumerate((0, 6)): cyl(lp(39.4 + (2.4 if k else 0), -24.1, 300 + dv * .3), lp(39.4 + (2.4 if k else 0), -24.35, 300 + dv * .3), .0008, M['DMETAL'], f'bordo_lock_screw_{k}', seg=10)
    for k in range(4):
        f = 26.2 + 5.6 * k; _slab(_rr(-7.4, 19.0, 156, 342.6 - (1.6 if k % 2 else 0), (7, 5, 1, 1), 5), lambda a, b, d: lp(d, a, b), f, f + 4.9, M['BLACK'], f'bordo_lock_link_{k}', .6)
        cyl(lp(f - .2, 9.5, 332), lp(f + 5.1, 9.5, 332), .0042, M['DMETAL'], f'bordo_lock_rivet_{k}', seg=18)
    front = [(-18.4, 322), (-10, 325.5), (0, 327), (10, 325.5), (20.4, 322)] + [(y, v) for y, v in _rr(-18.4, 20.4, 322, 343, 5, 5) if v > 335]
    _slab(front, lambda a, b, d: lp(d, a, b), 49.2, 54.4, M['BLACK'], 'bordo_lock_front', .7)
    # separate black clamp band low on the seat tube (photo 01): bare band, screw at the back
    v = 107; ob = annulus((0, 0, 0), .0189, .0168, .013, M['MATTE'], 'frame_st_band', seg=40, axis='Z')
    ob.location = lp(0, 0, v); ob.rotation_mode = 'QUATERNION'; ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(S)
    for i, (y, end) in enumerate(((-17.9, -20.5), (-13.5, -13.5))):
        t = _smooth([lp(2 if i == 0 else -11, y, v), lp(-10 if i == 0 else -14, y, v), lp(-20, y - (.6 if i == 0 else 0), v), lp(-29, end, v - 1.5)], 4)
        _strap(t, S, [.0065] * len(t), .0018, M['MATTE'], f'frame_st_band_ear_{i}')
    cyl(lp(-20, -11, v), lp(-20, -20.6, v), .0036, M['STEEL'], 'frame_st_band_screw', seg=18)
    for k, (w, h) in enumerate(((4.2, .9), (.9, 4.2))):
        b = box(lp(-20, -20.65, v), (w * .001, .0003, h * .001), M['BLACK'], f'frame_st_band_cross_{k}')


def _span(poly, y):
    vs = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        if (p[0] - y) * (q[0] - y) < 0: vs.append(p[1] + (q[1] - p[1]) * (y - p[0]) / (q[0] - p[0]))
    return (min(vs), max(vs)) if len(vs) > 1 else (0, 0)


def build(M, G):
    cage(M, G); lock(M, G)
