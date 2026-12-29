"""Seatpost with its set-back head and one-bolt rail clamp, black seat collar and tail light, placed from photo 06
(tools/photo_camera_06.py). The saddle itself is in parts/saddle.py. API: build(M, G)."""
import os, sys, math
import bpy, bmesh
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from .common import (make_mat, make_materials, bike_geo, cyl, annulus,
                         box, tube, loft, solo_render)
except ImportError:
    from common import (make_mat, make_materials, bike_geo, cyl, annulus,
                        box, tube, loft, solo_render)


def _super_loop(hw, hh, n=24, exp=3.2):
    p, pts = 2.0 / exp, []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        pts.append((hw * math.copysign(abs(c) ** p, c),
                    hh * math.copysign(abs(s) ** p, s)))
    return pts


def _swept_tube(points, r, mat, name='tube', seg=14, cyclic=False):
    """Single continuous swept mesh along a polyline (no overlapping segments)."""
    pts = [Vector(points[0])]
    for p in points[1:]:
        p = Vector(p)
        if (p - pts[-1]).length > 1e-6:
            pts.append(p)
    if cyclic and (pts[0] - pts[-1]).length < 1e-6:
        pts.pop()
    n = len(pts)
    tang = []
    for i in range(n):
        if cyclic:
            t = pts[(i + 1) % n] - pts[(i - 1) % n]
        elif i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = pts[i + 1] - pts[i - 1]
        tang.append(t.normalized())
    ref = Vector((0, 0, 1))
    if abs(tang[0].dot(ref)) > 0.9:
        ref = Vector((0, 1, 0))
    nrm = (ref - tang[0] * ref.dot(tang[0])).normalized()
    bm = bmesh.new()
    rings = []
    for p, t in zip(pts, tang):
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bit = t.cross(nrm).normalized()
        ring = []
        for j in range(seg):
            a = 2.0 * math.pi * j / seg
            ring.append(bm.verts.new(p + (nrm * math.cos(a) +
                                          bit * math.sin(a)) * r))
        rings.append(ring)
    nseg = n if cyclic else n - 1
    for i in range(nseg):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(seg):
            k = (j + 1) % seg
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if not cyclic:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def _lobed_knob(center, axis, r_out, r_in, depth, mat, name='knob',
                lobes=8, smooth_sides=False):
    """Scalloped thumbscrew knob extruded along axis."""
    c, ax = Vector(center), Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((0, 1, 0))
    e1 = (ref - ax * ref.dot(ax)).normalized()
    e2 = ax.cross(e1).normalized()
    n = lobes * 2
    bm = bmesh.new()
    r0, r1 = [], []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        rr = r_out if i % 2 == 0 else r_in
        p = c + (e1 * math.cos(a) + e2 * math.sin(a)) * rr
        r0.append(bm.verts.new(p - ax * depth * 0.5))
        r1.append(bm.verts.new(p + ax * depth * 0.5))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(r0[::-1]); bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = bool(smooth_sides and len(f.vertices) == 4)
    return ob


def build(M, G):
    ST_TOP, V, POST_TOP = G['ST_TOP'], G['V'].copy(), G['POST_TOP']
    base = POST_TOP.z
    F = Vector((V.z, 0.0, -V.x)).normalized()       # forward perpendicular to post
    Y, U = Vector((0.0, 1.0, 0.0)), V

    def lpt(org, x, y, z):
        return org + F * x + Y * y + U * z

    def lbox(org, loc, dims, mat, name):
        rot = Matrix(((F.x, Y.x, U.x), (F.y, Y.y, U.y),
                      (F.z, Y.z, U.z))).to_euler()
        return box(lpt(org, *loc), dims, mat, name, rot=rot)

    def band(center, r_out, depth, mat, name, r_in=0.01375):
        ob = annulus((0, 0, 0), r_out, r_in, depth, mat, name, seg=48, axis='Z')
        ob.location, ob.rotation_mode = center, 'QUATERNION'
        ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(V)
        return ob

    # ---- 27.2mm matte-black shaft, aluminum collar and offset neck ----
    cyl(ST_TOP - V * 0.012, ST_TOP + V * 0.119, 0.0136, M['MATTE'],
        'seatpost_shaft', seg=32)
    band(ST_TOP, 0.0189, 0.019, M['MATTE'], 'seat_collar')
    band(ST_TOP + V * 0.0082, 0.0195, 0.0026, M['MATTE'], 'collar_top_lip')
    band(ST_TOP - V * 0.0082, 0.0195, 0.0026, M['MATTE'], 'collar_bot_lip')
    for sy in (-1, 1):
        lbox(ST_TOP, (-0.0240, sy * 0.0042, 0.0), (0.016, 0.0038, 0.015),
             M['MATTE'], 'collar_ear')
    cyl(lpt(ST_TOP, -0.0235, -0.0115, 0), lpt(ST_TOP, -0.0235, 0.0115, 0),
        0.0029, M['STEEL'], 'collar_m5_bolt', seg=16)
    cyl(lpt(ST_TOP, -0.0235, -0.0145, 0), lpt(ST_TOP, -0.0235, -0.0085, 0),
        0.0050, M['STEEL'], 'collar_hex_head', seg=6)
    cyl(lpt(ST_TOP, -0.0235, 0.0080, 0), lpt(ST_TOP, -0.0235, 0.0128, 0),
        0.0044, M['STEEL'], 'collar_hex_nut', seg=6)

    # (seatpost graduation bands removed: real post is plain matte black)

    head_x = ST_TOP.x - 0.0675                     # clamp centre, 19 mm behind the post axis (photo 06)
    base = ST_TOP.z + 0.160 - 0.0165
    secs = []
    for c, X, a, b, ex in ((ST_TOP + V * .118, F, .0136, .0136, 2.0), (ST_TOP + V * .128, F, .0140, .0138, 2.0),
                           (Vector((ST_TOP.x - .0480, 0, ST_TOP.z + .1335)), Vector((.985, 0, -.17)), .0215, .0140, 2.3),
                           (Vector((ST_TOP.x - .0555, 0, ST_TOP.z + .1410)), Vector((1, 0, 0)), .0265, .0150, 2.8),
                           (Vector((ST_TOP.x - .0575, 0, ST_TOP.z + .1490)), Vector((1, 0, 0)), .0265, .0155, 3.2)):
        secs.append([c + X * px + Y * py for px, py in _super_loop(a, b, 32, ex)])
    loft(secs, M['MATTE'], 'seatpost_head', smooth_sides=True, cap_ends=True)
    hump = []                                       # the front of the head rises past the clamp
    for x, z, a, b in ((-.0405, .146, .0095, .0145), (-.0420, .154, .0080, .0135), (-.0445, .161, .0055, .0115), (-.0465, .1645, .0025, .0080)):
        hump.append([Vector((ST_TOP.x + x + px, py, ST_TOP.z + z)) for px, py in _super_loop(a, b, 24, 2.6)])
    loft(hump, M['MATTE'], 'seatpost_head_front', smooth_sides=True, cap_ends=True)

    # ---- one-bolt rail clamp ----

    def arc(yc, R, angs):
        return [(yc + R * math.cos(math.radians(a)),
                 0.0165 + R * math.sin(math.radians(a))) for a in angs]

    a5 = (210, 230, 250, 270, 290, 310, 330)
    a6 = (30, 50, 70, 90, 110, 130, 150)
    prof_cradle = ([(-0.0300, 0.0115), (-0.0275, 0.0140)] + arc(-0.0215, 0.0047, a5) +
                   [(-0.012, 0.0154), (0.0, 0.0158), (0.012, 0.0154)] +
                   arc(0.0215, 0.0047, a5) +
                   [(0.0275, 0.0140), (0.0300, 0.0115), (0.0290, 0.0070),
                    (0.0240, 0.0038), (0.0150, 0.0028), (0.0, 0.0032),
                    (-0.0150, 0.0028), (-0.0240, 0.0038), (-0.0290, 0.0070)])
    cradle_secs = []
    for dx, sy, sz in [(-0.031, 0.84, 0.76), (-0.029, 0.95, 0.92),
                       (-0.018, 1.0, 1.0), (0.0, 1.0, 1.0), (0.018, 1.0, 1.0),
                       (0.029, 0.95, 0.92), (0.031, 0.84, 0.76)]:
        cradle_secs.append([Vector((head_x + dx * .60, y * sy,
                                    base + 0.0095 + (z - 0.0095) * sz))
                            for y, z in prof_cradle])
    loft(cradle_secs, M['BLACK'], 'rocker_cradle', smooth_sides=False, cap_ends=True)

    prof_plate = ([(-0.0300, 0.0210), (-0.0240, 0.0228), (-0.0130, 0.0237),
                   (0.0, 0.0240), (0.0130, 0.0237), (0.0240, 0.0228),
                   (0.0300, 0.0210), (0.0305, 0.0185), (0.0265, 0.0172)] +
                  arc(0.0215, 0.0042, a6) +
                  [(0.0120, 0.0182), (0.0, 0.0188), (-0.0120, 0.0182)] +
                  arc(-0.0215, 0.0042, a6) +
                  [(-0.0265, 0.0172), (-0.0305, 0.0185)])
    plate_secs = []
    for dx, sy, sz in [(-0.030, 0.86, 0.76), (-0.028, 0.96, 0.92),
                       (-0.016, 1.0, 1.0), (0.0, 1.0, 1.0), (0.016, 1.0, 1.0),
                       (0.028, 0.96, 0.92), (0.030, 0.86, 0.76)]:
        plate_secs.append([Vector((head_x + dx * .60, y * sy,
                                   base + 0.0205 + (z - 0.0205) * sz))
                           for y, z in prof_plate])
    loft(plate_secs, M['BLACK'], 'upper_clamp_plate', smooth_sides=False, cap_ends=True)

    bx = head_x                                     # stock Triban style: one bolt, head underneath
    cyl((bx, 0, base - 0.0100), (bx, 0, base + 0.0290), 0.0039, M['STEEL'], 'm6_clamp_bolt', seg=16)
    cyl((bx, 0, base - 0.0165), (bx, 0, base - 0.0060), 0.0065, M['STEEL'], 'm6_socket_head', seg=20)
    cyl((bx, 0, base - 0.0168), (bx, 0, base - 0.0150), 0.0034, M['BLACK'], 'm6_hex_socket', seg=6)
    cyl((bx, 0, base + 0.0232), (bx, 0, base + 0.0285), 0.0085, M['BLACK'], 'barrel_nut', seg=6)

    try: from . import saddle
    except ImportError: import saddle
    saddle.build(M, G, ST_TOP.x - 0.207, ST_TOP.z + 0.160)

    # ---- USB tail light: 68 mm long, on a rubber strap (photo 06) ----
    rp = ST_TOP + V * 0.081
    band(rp, 0.0172, 0.017, M['RUBBER'], 'taillight_silicone_strap', r_in=0.0137)
    lbox(rp, (-0.0185, 0.0, 0.0), (0.012, 0.022, 0.016), M['RUBBER'], 'taillight_strap_block')
    lx, lz = ST_TOP.x - 0.0965, ST_TOP.z + 0.104
    kn = Vector((ST_TOP.x - 0.056, 0, ST_TOP.z + 0.076))
    red_lens = (bpy.data.materials.get('red_lens') or
                make_mat('red_lens', (0.90, 0.015, 0.015), metallic=0.0, rough=0.14))
    b = red_lens.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (0.90, 0.015, 0.015, 1.0)
        b.inputs['Metallic'].default_value = 0.0
        b.inputs['Roughness'].default_value = 0.14
        ec = b.inputs.get('Emission Color')
        if ec is None:
            ec = b.inputs.get('Emission')
        if ec is not None:
            ec.default_value = (0.85, 0.02, 0.02, 1.0)
        es = b.inputs.get('Emission Strength')
        if es is not None:
            es.default_value = 0.15

    red_lens.name = 'red_lens'
    def bar(x0, x1, hy, hz, mat, name, ease=0.002, sc=.90):
        secs = [[Vector((x, y * k, lz + z * k)) for y, z in _super_loop(hy, hz, 40, 4.5)] for x, k in ((x0, sc), (x0 + ease, 1), (x1 - ease, 1), (x1, sc))]
        return loft(secs, mat, name, smooth_sides=True, cap_ends=True)
    bar(lx - .0255, lx + .034, .0130, .0165, M['BLACK'], 'taillight_housing')
    bar(lx - .0340, lx - .0245, .0126, .0160, red_lens, 'taillight_led_lens', .0025, .86)
    box((lx - .0335, 0, lz), (.0035, .0275, .0070), M['BLACK'], 'taillight_lens_notch', bevel=.001)
    box((lx - .0150, 0, lz + .0166), (.0110, .0090, .0014), M['DMETAL'], 'taillight_power_button', bevel=.0005)
    box((lx + .0200, 0, lz - .0180), (.0240, .0150, .0040), M['BLACK'], 'taillight_foot', bevel=.0008)
    cyl((lx + .0270, 0, lz - .0185), kn, .0048, M['BLACK'], 'taillight_mount_arm', seg=14)
    cyl(kn, lpt(rp, -0.0200, 0, -.001), .0048, M['BLACK'], 'taillight_mount_arm2', seg=14)
    cyl(kn - Y * .0110, kn + Y * .0110, .0070, M['BLACK'], 'taillight_pivot', seg=20)
    _lobed_knob(kn - Y * .0165, Y, .0085, .0068, .0080, M['BLACK'], 'taillight_thumbscrew_knob', lobes=7)


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M, G = make_materials(), bike_geo()
    build(M, G)
    ghost = make_mat('ghost_seat_tube', (0.68, 0.70, 0.73), 0.6, 0.4, alpha=0.25)
    cyl(G['ST_TOP'] - G['V'] * 0.115, G['ST_TOP'] - G['V'] * 0.010,
        0.0165, ghost, 'ghost_seat_tube_top', seg=28)
    solo_render(os.path.join(_HERE, 'out', 'saddle_post.png'),
                cam_loc=(-0.44, -0.52, 1.05), target=(-0.185, 0.0, 0.865),
                lens=65, samples=36)
