"""RC100 cockpit: forged 4-bolt 100mm stem, compact drop bar with dual-tone tape,
microNEW 3x7 brifters, GUB CNC phone clamp, and FUXON LED headlight.
Standalone (blender -b -P parts/cockpit.py) and importable (from parts.cockpit import build).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
from common import (make_materials, bike_geo, link, smooth, cyl, annulus, box,
                    tube, loft, extrude_2d_y, solo_render)
import levers


# ---------------------------------------------------------------- helpers
def _se_loop(cy, cz, hw, hh, exp, seg):
    p = 2.0 / exp; out = []
    for i in range(seg):
        a = 2 * math.pi * i / seg; c, s = math.cos(a), math.sin(a)
        out.append((cy + hw * math.copysign(abs(c) ** p, c),
                    cz + hh * math.copysign(abs(s) ** p, s)))
    return out


def _rr_ring(center, ow, oh, iw, ih, depth, mat, exp=4.0, seg=44, name='frame'):
    cx, cy, cz = center; x0, x1 = cx - depth / 2, cx + depth / 2
    lo = _se_loop(cy, cz, ow, oh, exp, seg); li = _se_loop(cy, cz, iw, ih, exp, seg)
    bm = bmesh.new()
    OB = [bm.verts.new((x0, y, z)) for y, z in lo]; OF = [bm.verts.new((x1, y, z)) for y, z in lo]
    IB = [bm.verts.new((x0, y, z)) for y, z in li]; IF = [bm.verts.new((x1, y, z)) for y, z in li]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((OB[i], OB[j], OF[j], OF[i]))
        bm.faces.new((IB[i], IF[i], IF[j], IB[j]))
        bm.faces.new((OF[i], OF[j], IF[j], IF[i]))
        bm.faces.new((OB[i], IB[i], IB[j], OB[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat); smooth(ob)
    return ob


def _rr_solid(cx, cy, cz, hw, hh, depth, mat, exp=4.0, seg=40, name='rr'):
    x0, x1 = cx - depth / 2, cx + depth / 2
    loop = _se_loop(cy, cz, hw, hh, exp, seg)
    bm = bmesh.new()
    B = [bm.verts.new((x0, y, z)) for y, z in loop]
    F = [bm.verts.new((x1, y, z)) for y, z in loop]
    side = [bm.faces.new((B[i], B[j], F[j], F[i])) for i in range(seg) for j in [(i + 1) % seg]]
    c0 = bm.faces.new(B[::-1]); c1 = bm.faces.new(F)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in side:
        f.smooth = True
    c0.smooth = c1.smooth = False
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    return ob


def _ring_axis(center, axis, R, r, mat, name='wrap', M=18, N=5):
    ax = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(ref).normalized(); e2 = ax.cross(e1).normalized(); c0 = Vector(center)
    bm = bmesh.new(); rows = []
    for i in range(M):
        th = 2 * math.pi * i / M; ring = []
        for j in range(N):
            ph = 2 * math.pi * j / N; rr = R + r * math.cos(ph)
            ring.append(bm.verts.new(c0 + e1 * (rr * math.cos(th)) +
                                     e2 * (rr * math.sin(th)) + ax * (r * math.sin(ph))))
        rows.append(ring)
    for i in range(M):
        a, b = rows[i], rows[(i + 1) % M]
        for j in range(N):
            k = (j + 1) % N
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat); smooth(ob)
    return ob


def _bev_box(center, dims, mat, name, bevel=0.0012):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]; v.co.y *= dims[1]; v.co.z *= dims[2]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat); ob.location = center
    md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return ob


def _annulus_axis(center, axis, r_out, r_in, depth, mat, name='ring', seg=28):
    """Flat circular ring with arbitrary axis; smooth walls, crisp cap edges."""
    c = Vector(center); ax = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(ref).normalized(); e2 = ax.cross(e1).normalized()
    h = depth * 0.5; bm = bmesh.new()
    def ring(r, s):
        return [bm.verts.new(c + e1 * (r * math.cos(2 * math.pi * i / seg)) +
                             e2 * (r * math.sin(2 * math.pi * i / seg)) + ax * (s * h))
                for i in range(seg)]
    ob0, ob1 = ring(r_out, -1), ring(r_out, 1)
    ib0, ib1 = ring(r_in, -1), ring(r_in, 1)
    for i in range(seg):
        j = (i + 1) % seg
        f0 = bm.faces.new((ob0[i], ob0[j], ob1[j], ob1[i])); f0.smooth = True
        f1 = bm.faces.new((ib0[j], ib0[i], ib1[i], ib1[j])); f1.smooth = True
        bm.faces.new((ob1[i], ob1[j], ib1[j], ib1[i]))
        bm.faces.new((ob0[j], ob0[i], ib0[i], ib0[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    return ob


def _text_plane(body, pos, size, mat, name, right=(0, 1, 0), up=(0, 0, 1),
                normal=(1, 0, 0), extrude=0.00025, spacing=1.05):
    """Built-in Blender font text, centred, extruded along local +normal (no assets)."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.space_character = spacing; cu.resolution_u = 4
    ob = bpy.data.objects.new(name, cu); link(ob)
    ob.data.materials.append(mat)
    R = Matrix((right, up, normal)).transposed()
    ob.matrix_world = Matrix.Translation(Vector(pos)) @ R.to_4x4()
    return ob


def _tape_step_rings(path, mat, name, spacing=0.022, start=0.012,
                     R=0.01315, r=0.00032):
    """Shallow same-material spiral-overlap step rings at ~22 mm pitch."""
    acc = 0.0; nxt = start; m = len(path)
    for i in range(1, m):
        a, b = Vector(path[i - 1]), Vector(path[i])
        seg = b - a; L = seg.length
        if L < 1e-7:
            continue
        while nxt <= acc + L + 1e-9:
            t = (nxt - acc) / L; p = a.lerp(b, t)
            pa = Vector(path[max(0, i - 2)]); pb = Vector(path[min(m - 1, i + 1)])
            tan = (pb - pa).normalized() if (pb - pa).length > 1e-7 else seg.normalized()
            _ring_axis(p, tan, R, r, mat, name, M=18, N=4)
            nxt += spacing
        acc += L


def _hood_top_ridge(c0, c1, h0, h1, t, mat, name):
    p = c0.lerp(c1, t)
    hw = h0[0] * (1 - t) + h1[0] * t
    hh = h0[1] * (1 - t) + h1[1] * t
    T = (c1 - c0)
    if T.length < 1e-7:
        return None
    T.normalize(); b1 = T.cross(Vector((0, 0, 1)))
    if b1.length < 1e-5:
        b1 = Vector((0, 1, 0))
    b1.normalize(); b2 = b1.cross(T).normalized()
    if b2.z < 0:
        b2 = -b2
    top = p + b2 * (hh * 0.985)
    return tube([top - b1 * (hw * 0.68), top, top + b1 * (hw * 0.68)],
                0.00062, mat, name, bevel_res=2)


def _catmull(way, samples=8):
    n = len(way)
    P = [way[0] + (way[0] - way[1])] + list(way) + [way[-1] + (way[-1] - way[-2])]
    pts = []
    for i in range(1, n):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(samples):
            t = k / samples; t2 = t * t; t3 = t2 * t
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                              (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    pts.append(way[-1].copy())
    return pts


def _sections(centers, halfs, exps, n=24, lever=False):
    secs = []; m = len(centers)
    for i, c in enumerate(centers):
        T = (centers[1] - centers[0] if i == 0 else
             centers[-1] - centers[-2] if i == m - 1 else centers[i + 1] - centers[i - 1])
        T.normalize()
        if lever:
            b1 = Vector((0, 1, 0)); b1 = (b1 - T * b1.dot(T)).normalized()
        else:
            b1 = T.cross(Vector((0, 0, 1)))
            if b1.length < 1e-5:
                b1 = Vector((1, 0, 0))
            b1.normalize()
        b2 = b1.cross(T).normalized(); u, v = halfs[i]
        secs.append([c + b1 * du + b2 * dv for du, dv in _se_loop(0, 0, u, v, exps[i], n)])
    return secs


def _bar_at_y(pts, y):
    for i in range(1, len(pts)):
        if pts[i - 1].y <= y <= pts[i].y and pts[i].y > pts[i - 1].y:
            t = (y - pts[i - 1].y) / (pts[i].y - pts[i - 1].y)
            return pts[i - 1].lerp(pts[i], t)
    return pts[-1].copy()


# ---------------------------------------------------------------- build
def build(M, G):
    S, D_STEM, C = G['S'], G['D_STEM'].normalized(), G['C']
    U, HT_TOP = G['U'].normalized(), G['HT_TOP']
    BLACK, MATTE, TAPE, STEEL = M['BLACK'], M['MATTE'], M['TAPE'], M['STEEL']
    TAPEW, GUB, RUBBER = M['TAPE_W'], M['GUB'], M['RUBBER']
    DMETAL, CLEAR = M['DMETAL'], M['CLEAR']
    cap_rot = (0, math.atan2(U.x, U.z), 0)
    back = Vector((-U.z, 0, U.x)).normalized()

    # ---- headset spacers (three rings + 0.4 mm seams) and top cap
    a0 = HT_TOP + U * 0.008; span = (S - U * 0.011 - a0).dot(U)
    seam = 0.0004; rh = (span - 2 * seam) / 3.0
    for i, r in enumerate((0.0182, 0.0185, 0.0180)):
        p1 = a0 + U * (i * (rh + seam))
        cyl(p1, p1 + U * rh, r, BLACK, 'headset_spacer', seg=32)
    ctop = S + U * 0.011
    cyl(ctop - U * 0.0005, ctop + U * 0.0055, 0.0188, BLACK, 'top_cap', r2=0.0150, seg=32)
    tp = ctop + U * 0.0055
    cyl(tp - U * 0.0010, tp + U * 0.0002, 0.0062, DMETAL, 'cap_recess', seg=28)
    # round M6 cap bolt head with a genuinely recessed hex socket
    _annulus_axis(tp + U * 0.0010, U, 0.0047, 0.00235, 0.0016,
                  STEEL, 'cap_bolt_m6', seg=28)
    cyl(tp + U * 0.0001, tp + U * 0.0008, 0.00228, BLACK, 'cap_hex_socket',
        seg=6, smooth_shade=False)
    cyl(tp + U * 0.0000, tp + U * 0.0003, 0.0024, DMETAL, 'cap_socket_floor', seg=18)

    # ---- steerer clamp with rear relief slot, ears and 2 M5 pinch bolts
    cyl(S - U * 0.011, S + U * 0.011, 0.0192, BLACK, 'steerer_clamp', seg=32)
    box(S + back * 0.0186, (0.0022, 0.0024, 0.0192), MATTE, 'clamp_slot', rot=cap_rot)
    for sy in (-1, 1):
        box(S + back * 0.0190 + Vector((0, sy * 0.0072, 0)),
            (0.011, 0.0068, 0.020), BLACK, 'clamp_ear', rot=cap_rot, bevel=0.12)
    for du in (-0.006, 0.006):
        base = S + back * 0.0190 + U * du
        cyl(base + Vector((0, -0.0112, 0)), base + Vector((0, 0.0105, 0)),
            0.0021, STEEL, 'clamp_bolt_m5', seg=10)
        cyl(base + Vector((0, -0.0140, 0)), base + Vector((0, -0.0108, 0)),
            0.0035, STEEL, 'clamp_bolt_head', seg=6, smooth_shade=False)

    # ---- lofted oval/squircle forged 100 mm stem body
    ts = (0.0, 0.14, 0.32, 0.52, 0.72, 0.88, 1.0)
    ws = (0.0168, 0.0160, 0.0152, 0.0144, 0.0140, 0.0148, 0.0172)
    hs = (0.0195, 0.0192, 0.0185, 0.0176, 0.0172, 0.0180, 0.0200)
    b1 = Vector((0, 1, 0)); b2 = D_STEM.cross(b1).normalized(); secs = []
    for t, w, h in zip(ts, ws, hs):
        c = S + D_STEM * (0.100 * t)
        secs.append([c + b1 * du + b2 * dv for du, dv in _se_loop(0, 0, w, h, 2.8, 24)])
    loft(secs, BLACK, 'stem_body', smooth_sides=True)

    # ---- two-piece 31.8 mm bar clamp: rear saddle + front faceplate, 2 mm gap
    R = 0.0215; gap = 0.001; N = 24
    th1 = math.acos(-gap / R)
    rear_pts = [(C.x + R * math.cos(th1 + (2 * math.pi - 2 * th1) * k / N),
                 C.z + R * math.sin(th1 + (2 * math.pi - 2 * th1) * k / N)) for k in range(N + 1)]
    th2 = math.acos(gap / R)
    front_pts = [(C.x + R * math.cos(-th2 + 2 * th2 * k / N),
                  C.z + R * math.sin(-th2 + 2 * th2 * k / N)) for k in range(N + 1)]
    extrude_2d_y(rear_pts, C.y, 0.044, BLACK, 'bar_clamp_rear', bevel=0.0008)
    extrude_2d_y(front_pts, C.y, 0.044, BLACK, 'bar_clamp_face', bevel=0.0008)
    for sy in (-1, 1):
        for sz in (-1, 1):
            by, bz = sy * 0.0150, C.z + sz * 0.0090
            # hollow counterbored boss; silver M5 socket head sits recessed inside
            annulus((C.x + 0.0183, C.y + by, bz), 0.0060, 0.0042, 0.0086,
                    BLACK, 'face_boss', seg=18, axis='X')
            cyl((C.x + 0.0170, C.y + by, bz), (C.x + 0.0213, C.y + by, bz),
                0.0035, STEEL, 'face_bolt_m5', seg=14)
            cyl((C.x + 0.0211, C.y + by, bz), (C.x + 0.0217, C.y + by, bz),
                0.0017, BLACK, 'face_bolt_hex', seg=6, smooth_shade=False)

    # ---- subtle matte-black raised faceplate lettering, 0.25 mm proud
    _text_plane('TRIBAN', (C.x + 0.02145, C.y, C.z + 0.00145), 0.0028, MATTE,
                'stem_face_text_triban', extrude=0.00025, spacing=1.10)
    _text_plane('100 mm', (C.x + 0.02145, C.y, C.z - 0.00155), 0.00215, MATTE,
                'stem_face_text_100mm', extrude=0.00025, spacing=1.05)

    # ---- compact drop handlebar: smooth Catmull-Rom centerline
    wp = [(0, 0, 0), (0, 0.068, 0), (0.004, 0.105, 0), (0.024, 0.145, 0),
          (0.052, 0.175, 0), (0.068, 0.196, 0.001), (0.074, 0.204, -0.008),
          (0.084, 0.205, -0.038), (0.082, 0.205, -0.072), (0.067, 0.205, -0.099),
          (0.043, 0.205, -0.116), (0.022, 0.205, -0.120)]
    way = [Vector(p) for p in wp]
    dense = _catmull(way, 8)  # waypoint k at index 8*k
    bys = (-0.032, -0.022, -0.010, 0.0, 0.010, 0.022, 0.032)
    brs = (0.0120, 0.0140, 0.0154, 0.0159, 0.0154, 0.0140, 0.0120)
    loft(_sections([C + Vector((0, y, 0)) for y in bys], [(r, r) for r in brs],
                   [2.0] * len(bys), 28), BLACK, 'bar_center', smooth_sides=True)

    # dual-tone tape: black inner tops |y|=0.032..~0.16, white ramps/drops
    split = next(i for i, p in enumerate(dense) if p.y >= 0.160)
    for sy in (-1, 1):
        bpath = [C + Vector((0, sy * 0.032, 0))] + [C + Vector((p.x, sy * p.y, p.z)) for p in dense[8:split + 1]]
        wpath = [C + Vector((p.x, sy * p.y, p.z)) for p in dense[split:]]
        bpy.context.scene[f"rig_bar_{'R' if sy < 0 else 'L'}"] = json.dumps(
            {'black': [tuple(p) for p in bpath], 'white': [tuple(p) for p in wpath]})
        tube(bpath, 0.0132, TAPE, 'bar_tape_black', bevel_res=4)
        tube(wpath, 0.0132, TAPEW, 'bar_tape_white', bevel_res=4)
        # subtle spiral-overlap step rings every ~22 mm, same-material and shallow
        _tape_step_rings(bpath, TAPE, 'tape_step_black', spacing=0.022, start=0.010)
        _tape_step_rings(wpath, TAPEW, 'tape_step_white', spacing=0.022, start=0.016)
        # 2 glossy black finishing wraps near stem
        for yy in (0.0315, 0.0402):
            cyl((C.x, sy * (yy - 0.0021), C.z), (C.x, sy * (yy + 0.0021), C.z),
                0.01346, BLACK, 'tape_finish_gloss', seg=28)
        # subtle overlapping tape edge step rings at the black/white transition
        ps = C + Vector((dense[split].x, sy * dense[split].y, dense[split].z))
        tv = (dense[split + 1] - dense[split - 1]).normalized()
        tv = Vector((tv.x, sy * tv.y, tv.z))
        cyl(ps - tv * 0.0052, ps + tv * 0.0002, 0.01340, TAPE, 'tape_edge_black', seg=28)
        cyl(ps - tv * 0.0006, ps + tv * 0.0048, 0.01356, TAPEW, 'tape_edge_white', seg=28)
        cyl(ps + tv * 0.0038, ps + tv * 0.0060, 0.01344, TAPEW, 'tape_overlap_step', seg=28)
        # flush black bar-end plug, cap ends level with the tape
        pe = C + Vector((dense[-1].x, sy * dense[-1].y, dense[-1].z))
        tan = (dense[-1] - dense[-2]).normalized()
        tm = Vector((tan.x, sy * tan.y, tan.z))
        cyl(pe - tm * 0.0080, pe - tm * 0.0002, 0.0126, BLACK, 'bar_end_plug_body', seg=24)
        cyl(pe - tm * 0.0005, pe + tm * 0.00025, 0.01324, BLACK, 'bar_end_plug', seg=28)

    # ---- microNEW L3 / R7 levers
    lever_cables = levers.build(M, C, dense)

    # ---- GUB grey CNC aluminum smartphone clamp: sits clear above stem faceplate
    P = C + Vector((0.004, 0.0, 0.033))
    annulus((C.x, C.y, C.z), 0.0234, 0.0212, 0.012, GUB, 'gub_bar_clamp', seg=48, axis='Y')
    # slim angled neck bracket from clamp band top to rear underside of U-frame
    A = Vector((C.x - 0.006, C.y, C.z + 0.0225))
    B = Vector((P.x - 0.023, P.y, P.z - 0.0015))
    dneck = B - A; Lneck = dneck.length
    neck = _bev_box((A + B) * 0.5, (Lneck * 1.08, 0.011, 0.0055),
                    GUB, 'gub_neck', bevel=0.0012)
    neck.rotation_euler[1] = -math.atan2(dneck.z, dneck.x)
    # crisp bevelled machined U-frame rails (rear crossbar + side rails, open forward)
    _bev_box(P + Vector((-0.026, 0.0, 0.0)), (0.010, 0.072, 0.006),
             GUB, 'gub_u_cross', bevel=0.0013)
    for sy in (-1, 1):
        _bev_box(P + Vector((0.003, sy * 0.033, 0.0)), (0.060, 0.009, 0.006),
                 GUB, 'gub_u_rail', bevel=0.0011)
    for dy in (-0.018, 0.0, 0.018):
        cyl((P.x - 0.026, P.y + dy, P.z + 0.0025),
            (P.x - 0.026, P.y + dy, P.z + 0.0044),
            0.0022, STEEL, 'gub_screw', seg=12)
        cyl((P.x - 0.026, P.y + dy, P.z + 0.0043),
            (P.x - 0.026, P.y + dy, P.z + 0.0050),
            0.0011, BLACK, 'gub_screw_hex', seg=6, smooth_shade=False)
    # 4 crisp hooked corner claws with rubber inner pads
    for sx in (-1, 1):
        cx = P.x + (0.024 if sx > 0 else -0.024)
        for sy in (-1, 1):
            _bev_box(Vector((cx, P.y + sy * 0.0360, P.z + 0.010)),
                     (0.012, 0.0055, 0.014), GUB, 'gub_claw', bevel=0.0011)
            _bev_box(Vector((cx, P.y + sy * 0.0320, P.z + 0.0165)),
                     (0.012, 0.0085, 0.0040), GUB, 'gub_claw_lip', bevel=0.0010)
            _bev_box(Vector((cx, P.y + sy * 0.0282, P.z + 0.0135)),
                     (0.010, 0.0028, 0.0060), GUB, 'gub_claw_hook', bevel=0.0008)
            _bev_box(Vector((cx, P.y + sy * 0.0264, P.z + 0.0138)),
                     (0.008, 0.0010, 0.0046), RUBBER, 'gub_claw_pad', bevel=0.0004)
    # distinct silver knurled thumbscrew on the right edge (-Y), ring grooves
    kx, kz = P.x + 0.004, P.z
    cyl((kx, -0.036, kz), (kx, -0.045, kz), 0.0026, GUB, 'gub_knob_shaft', seg=12)
    for i in range(6):
        y0 = -0.0440 - i * 0.0027; y1 = y0 - 0.0027
        rr = 0.0082 if i % 2 == 0 else 0.0073
        cyl((kx, y0, kz), (kx, y1, kz), rr, STEEL, 'gub_knob_groove', seg=20)
    cyl((kx, -0.0602, kz), (kx, -0.0616, kz), 0.0060, STEEL,
        'gub_knob_cap', r2=0.0052, seg=18)

    # ---- FUXON black pill LED headlight, lifted clear above left bar top
    PL = C + Vector((0.010, 0.072, 0.030))
    bp = _bar_at_y(dense, 0.072)
    bc = C + Vector((bp.x, 0.072, bp.z))
    annulus(bc, 0.0178, 0.0130, 0.018, BLACK, 'fuxon_clamp', seg=40, axis='Y')
    _bev_box(C + Vector((0.0085, 0.072, 0.0180)), (0.012, 0.014, 0.014),
             BLACK, 'fuxon_neck', bevel=0.0014)
    lc = [PL + Vector((dx, 0, 0)) for dx in (-0.0325, -0.0305, -0.0240, -0.0120, 0.0040, 0.0180, 0.0270, 0.0325)]
    lh = [(0.0040, 0.0035), (0.0105, 0.0095), (0.0132, 0.0115), (0.0140, 0.0120),
          (0.0140, 0.0120), (0.0138, 0.0118), (0.0135, 0.0115), (0.0132, 0.0112)]
    le = [2.4, 2.7, 2.9, 3.0, 3.0, 2.9, 2.8, 2.7]
    loft(_sections(lc, lh, le, 24), BLACK, 'fuxon_body', smooth_sides=True)
    _rr_ring((PL.x + 0.0335, PL.y, PL.z), 0.0142, 0.0122, 0.0118, 0.0098, 0.005,
             BLACK, exp=2.8, seg=36, name='fuxon_bezel')
    _rr_ring((PL.x + 0.0338, PL.y, PL.z), 0.0117, 0.0097, 0.0097, 0.0077, 0.0038,
             CLEAR, exp=2.8, seg=32, name='fuxon_lens_ring')
    _rr_solid(PL.x + 0.0334, PL.y, PL.z, 0.0096, 0.0076, 0.0032, CLEAR, exp=2.8, seg=28, name='fuxon_lens')
    # raised rubber power button seated in a small bezel on the capsule top
    annulus((PL.x - 0.012, PL.y, PL.z + 0.0117), 0.0048, 0.0035, 0.0010,
            DMETAL, 'fuxon_button_bezel', seg=20, axis='Z')
    cyl((PL.x - 0.012, PL.y, PL.z + 0.0104), (PL.x - 0.012, PL.y, PL.z + 0.0138),
        0.0037, RUBBER, 'fuxon_button', r2=0.0032, seg=20)

    return {'levers': lever_cables}


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M, G = make_materials(), bike_geo()
    build(M, G)
    U, HT_TOP, HT_BOT = G['U'], G['HT_TOP'], G['HT_BOT']
    cyl(HT_BOT - U * 0.040, HT_TOP + U * 0.005, 0.0175, M['DISK'], 'ghost_headtube', seg=32)
    out_png = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'cockpit.png')
    solo_render(out_png, cam_loc=(0.95, -0.78, 0.99), target=(0.51, 0.0, 0.87),
                lens=65, samples=36)
