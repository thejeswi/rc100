"""Shimano Altus RD-M310 derailleur, CS-HG200-7 12-32T cassette, CN-HG71 chain.
Coordinate system: +X forward, -Y drive side, +Z up. Metres.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from .common import (make_materials, bike_geo, link, cyl, annulus, box, tube,
                         loft, extrude_2d_y, gear_mesh, solo_render)
except ImportError:
    from common import (make_materials, bike_geo, link, cyl, annulus, box, tube,
                        loft, extrude_2d_y, gear_mesh, solo_render)


def _round_sweep(centers, ax1, ax2, as_, bs, mat, name, seg=18, power=2.35):
    sections = []
    for c, a, b in zip(centers, as_, bs):
        ring = []
        for i in range(seg):
            th = 2 * math.pi * i / seg; co, si = math.cos(th), math.sin(th)
            x = math.copysign(abs(co) ** (2.0 / power), co) * a
            y = math.copysign(abs(si) ** (2.0 / power), si) * b
            ring.append(c + ax1 * x + ax2 * y)
        sections.append(ring)
    return loft(sections, mat, name, smooth_sides=True, cap_ends=True)


def _arc_band(c, r_in, r_out, a0, a1, y, thick, mat, name, seg=24):
    cx, cz = c; y0, y1 = y - thick / 2, y + thick / 2
    bm = bmesh.new(); rows = []
    for i in range(seg + 1):
        a = a0 + (a1 - a0) * i / seg; ca, sa = math.cos(a), math.sin(a)
        rows.append([bm.verts.new(p) for p in (
            (cx + r_in * ca, y0, cz + r_in * sa), (cx + r_out * ca, y0, cz + r_out * sa),
            (cx + r_out * ca, y1, cz + r_out * sa), (cx + r_in * ca, y1, cz + r_in * sa))])
    for i in range(seg):
        a, b = rows[i], rows[i + 1]
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((a[j], b[j], b[k], a[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob); ob.data.materials.append(mat)
    return ob


def _capsule_xz(c1, c2, r1, r2, y, thick, mat, name, bevel=0.0008, n=10):
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]
    a = math.atan2(dz, dx); pts = []
    for k in range(n + 1):
        th = a + math.pi / 2 - math.pi * k / n
        pts.append((c2[0] + r2 * math.cos(th), c2[1] + r2 * math.sin(th)))
    for k in range(n + 1):
        th = a - math.pi / 2 - math.pi * k / n
        pts.append((c1[0] + r1 * math.cos(th), c1[1] + r1 * math.sin(th)))
    return extrude_2d_y(pts, y, thick, mat, name, bevel=bevel)


def _ring_plate_xz(outer, inner, y, thick, mat, name, bevel=0.0003):
    n = len(outer); y0, y1 = y - thick / 2, y + thick / 2
    bm = bmesh.new()
    O0 = [bm.verts.new((x, y0, z)) for x, z in outer]
    O1 = [bm.verts.new((x, y1, z)) for x, z in outer]
    I0 = [bm.verts.new((x, y0, z)) for x, z in inner]
    I1 = [bm.verts.new((x, y1, z)) for x, z in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((O0[i], O0[j], I0[j], I0[i]))
        bm.faces.new((O1[i], I1[i], I1[j], O1[j]))
        bm.faces.new((O0[j], O0[i], O1[i], O1[j]))
        bm.faces.new((I0[i], I0[j], I1[j], I1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob); ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    return ob


def _smartcage_plate(y, mat, name, rdu, rdl, thick=0.0020, backing=False):
    sc = 0.94 if backing else 1.0
    rL, rU, rW = 0.0390 * sc, 0.0145 * sc, 0.0338 * sc
    C = Vector((rdl.x, rdl.z)); A = Vector((rdu.x, rdu.z))
    d = A - C; D = d.length; w = d / D; v = Vector((-w.y, w.x))
    cg = math.acos(max(-1.0, min(1.0, (rL - rU) / D)))
    hull = []
    for i in range(19):                       # rounded upper cap enclosing RDU
        ang = cg - 2.0 * cg * i / 18
        hull.append((D + rU * math.cos(ang), rU * math.sin(ang)))
    sweep = 2.0 * math.pi - 2.0 * cg
    for i in range(37):                       # large circular bottom lobe at RDL
        ang = -cg - sweep * i / 36
        hull.append((rL * math.cos(ang), rL * math.sin(ang)))
    def radius_at(theta):
        ex, ez = math.cos(theta), math.sin(theta); best = 1e9
        for i in range(len(hull)):
            p, q = hull[i], hull[(i + 1) % len(hull)]
            dx, dz = q[0] - p[0], q[1] - p[1]
            den = ex * dz - ez * dx
            if abs(den) < 1e-12:
                continue
            t = (p[0] * dz - p[1] * dx) / den
            u = (p[0] * ez - p[1] * ex) / den
            if t > 1e-9 and -1e-9 <= u <= 1.0 + 1e-9 and t < best:
                best = t
        return best
    N = 64; outer, inner = [], []
    for i in range(N):
        th = 2.0 * math.pi * i / N; ct, st = math.cos(th), math.sin(th)
        ro = radius_at(th)
        po = C + w * (ro * ct) + v * (ro * st)
        outer.append((po.x, po.y))
        if not backing:
            pin = C + w * (rW * ct) + v * (rW * st)
            inner.append((pin.x, pin.y))
    if backing:
        return extrude_2d_y(outer, y, thick, mat, name, bevel=0.0003)
    return _ring_plate_xz(outer, inner, y, thick, mat, name, bevel=0.0003)


def _text(body, loc, u, q, size, mat, name):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = 0.00022
    try:
        cu.offset = 0.00008
    except Exception:
        pass
    ob = bpy.data.objects.new(name, cu); link(ob); ob.data.materials.append(mat)
    ob.matrix_world = Matrix(((u.x, q.x, 0.0, loc.x), (0.0, 0.0, -1.0, loc.y),
                              (u.z, q.z, 0.0, loc.z), (0.0, 0.0, 0.0, 1.0)))
    return ob


def build_cassette(M, G):
    RA, CHAIN_Y = G['RA'], G['CHAIN_Y']
    cx, cz = RA.x, RA.z
    annulus((cx, -0.0360, cz), 0.095, 0.026, 0.0010, M['DISK'], 'dork_disc', seg=64)
    cogs = [32, 26, 21, 18, 16, 14, 12]
    for k, T in enumerate(cogs):
        rp = 0.002022 * T; rt, rr = rp + 0.0020, rp - 0.0024
        yc = -0.0395 - k * 0.0042
        cut = 6 if T in (32, 26) else (5 if T == 21 else 0)
        gear_mesh((cx, yc, cz), T, rt, rr, 0.0019, M['CASS'], 'cog_%dT' % T,
                  hole_r=0.015, cutouts=cut, spoke_half=0.0024)
        if k < len(cogs) - 1:
            annulus((cx, yc - 0.0021, cz), 0.0195, 0.0155, 0.0020, M['MATTE'],
                    'cog_spacer_%d' % k, seg=40)
    for i in range(3):
        a = 0.3 + 2 * math.pi * i / 3
        px, pz = cx + 0.027 * math.cos(a), cz + 0.027 * math.sin(a)
        cyl((px, -0.0398, pz), (px, -0.0560, pz), 0.0021, M['STEEL'],
            'cassette_rivet_%d' % i, seg=10)
    gear_mesh((cx, -0.0664, cz), 16, 0.0150, 0.0132, 0.0016, M['MATTE'],
              'lockring', hole_r=0.0064)
    cyl((cx, -0.0662, cz), (cx, -0.0672, cz), 0.0086, M['STEEL'],
        'lockring_bevel', r2=0.0062, seg=24)
    cyl((cx, -0.0674, cz), (cx, -0.0671, cz), 0.0048, M['DMETAL'],
        'lockring_socket', seg=6)
    cyl((cx, -0.0220, cz), (cx, -0.0665, cz), 0.0165, M['DMETAL'], 'freehub', seg=24)


def build_derailleur(M, G):
    RA, CHAIN_Y = G['RA'], G['CHAIN_Y']
    BP = Vector((-0.417, -0.065, 0.314))
    ADJ = Vector((-0.448, -0.064, 0.316))
    PK = Vector((-0.398, -0.056, 0.282))
    RDU = Vector((-0.406, CHAIN_Y, 0.275))
    RDL = Vector((-0.362, CHAIN_Y, 0.220))

    _capsule_xz((RA.x, RA.z), (BP.x, BP.z), 0.0138, 0.0090, -0.0665, 0.0045,
                M['BLACK'], 'rd_hanger', bevel=0.0010)
    cyl((BP.x, -0.0690, BP.z), (BP.x, -0.0555, BP.z), 0.0088, M['BLACK'], 'rd_b_boss', seg=28)
    cyl((BP.x, -0.0698, BP.z), (BP.x, -0.0670, BP.z), 0.0070, M['STEEL'], 'rd_b_bolt', seg=20)
    cyl((BP.x, -0.0701, BP.z), (BP.x, -0.0695, BP.z), 0.0032, M['DMETAL'], 'rd_b_socket', seg=6)
    bt0 = Vector((-0.428, -0.0645, 0.307)); bt1 = Vector((-0.441, -0.0645, 0.304))
    btd = (bt1 - bt0).normalized()
    cyl(bt0, bt1, 0.0021, M['STEEL'], 'rd_b_tension', seg=10)
    cyl(bt1, bt1 + btd * 0.0024, 0.0027, M['STEEL'], 'rd_b_tension_head', seg=12)

    d_bk = Vector((math.cos(math.radians(-42)), 0, math.sin(math.radians(-42))))
    bk_ax = Vector((-d_bk.z, 0, d_bk.x)); cs, rys, rqs = [], [], []
    for t, ry, rq in [(0.0, 0.0048, 0.0080), (0.004, 0.0056, 0.0104),
                      (0.009, 0.0056, 0.0106), (0.012, 0.0052, 0.0102),
                      (0.015, 0.0048, 0.0096), (0.021, 0.0042, 0.0078),
                      (0.026, 0.0034, 0.0058)]:
        cs.append(BP + Vector((0, 0.0016, 0)) + d_bk * t)
        rys.append(ry); rqs.append(rq)
    _round_sweep(cs, Vector((0, 1, 0)), bk_ax, rys, rqs, M['BLACK'],
                 'rd_b_knuckle', seg=18, power=2.35)

    b0 = Vector((-0.4250, -0.0640, 0.3200))
    w = ADJ - b0; L = w.length; w.normalize()
    e1 = (Vector((0, 1, 0)) - w * w.y).normalized(); e2 = w.cross(e1).normalized()
    def bp(t): return b0 + w * t
    cyl(bp(0.0), bp(0.0105), 0.0040, M['STEEL'], 'adj_sleeve', seg=14)
    for tt in (0.0022, 0.0048, 0.0074, 0.0100):
        cyl(bp(tt - 0.00035), bp(tt + 0.00035), 0.0048, M['ZINC'], 'adj_thread', seg=16)
    cyl(bp(0.0098), bp(0.0135), 0.0064, M['BLACK'], 'adj_step', seg=18)
    cyl(bp(0.0125), bp(L - 0.0015), 0.0054, M['BLACK'], 'adj_collar', seg=18)
    cyl(bp(L - 0.0045), bp(L), 0.0062, M['BLACK'], 'adj_tip', seg=18)
    for i in range(4):
        a = 2 * math.pi * i / 4 + math.pi / 4
        off = e1 * (0.0072 * math.cos(a)) + e2 * (0.0072 * math.sin(a))
        cyl(bp(0.0115) + off, bp(L - 0.0045) + off, 0.0018, M['BLACK'], 'adj_fin_%d' % i, seg=8)
    for hz in (0.303, 0.298):
        cyl((-0.431, -0.064, hz), (-0.438, -0.064, hz), 0.0015, M['STEEL'], 'rd_limit_screw', seg=8)

    a = math.radians(-40.0)
    u = Vector((math.cos(a), 0, math.sin(a))); q = Vector((-math.sin(a), 0, math.cos(a)))
    C_link = Vector((-0.4040, -0.0600, 0.2985)); cs, rys, rqs = [], [], []
    for t, rq, ry in [(-0.030, 0.0030, 0.0018), (-0.026, 0.0072, 0.0032),
                      (-0.019, 0.0108, 0.0042), (-0.010, 0.0130, 0.0048),
                      (0.0, 0.0140, 0.0050), (0.010, 0.0134, 0.0047),
                      (0.019, 0.0115, 0.0042), (0.026, 0.0078, 0.0032),
                      (0.030, 0.0030, 0.0018)]:
        cs.append(C_link + u * t + q * (0.0022 * math.sin(math.pi * (t + 0.030) / 0.060)))
        rys.append(ry); rqs.append(rq)
    _round_sweep(cs, Vector((0, 1, 0)), q, rys, rqs, M['BLACK'],
                 'rd_outer_link', seg=20, power=2.30)

    C_fp = C_link + u * 0.0058
    Lh, pr = 0.0108, 0.0064
    outline = []
    for k in range(9):
        th = math.pi / 2 + math.pi * k / 8
        outline.append((-Lh + pr * math.cos(th), pr * math.sin(th)))
    for k in range(9):
        th = -math.pi / 2 + math.pi * k / 8
        outline.append((Lh + pr * math.cos(th), pr * math.sin(th)))
    def fp_pts(scale):
        return [(C_fp.x + u.x * uu * scale + q.x * vv * scale,
                 C_fp.z + u.z * uu * scale + q.z * vv * scale) for uu, vv in outline]
    extrude_2d_y(fp_pts(1.10), -0.0648, 0.0024, M['BLACK'], 'rd_plate_bezel', bevel=0.0004)
    extrude_2d_y(fp_pts(1.0), -0.0659, 0.0012, M['BRUSH'], 'rd_faceplate', bevel=0.0003)
    extrude_2d_y(fp_pts(0.88), -0.06635, 0.0005, M['BRUSH'], 'rd_faceplate_dome', bevel=0.0003)
    ty = -0.06780
    _text('SHIMANO', Vector((C_fp.x + q.x * 0.0027, ty, C_fp.z + q.z * 0.0027)),
          u, q, 0.0029, M['MATTE'], 'rd_text_shimano')
    _text('ALTUS', Vector((C_fp.x - q.x * 0.0022, ty, C_fp.z - q.z * 0.0022)),
          u, q, 0.0041, M['MATTE'], 'rd_text_altus')

    C_in = Vector((C_link.x - q.x * 0.0040, -0.0535, C_link.z - q.z * 0.0040))
    cs, rys, rqs = [], [], []
    for t, rq, ry in [(-0.022, 0.0024, 0.0014), (-0.015, 0.0048, 0.0022),
                      (-0.005, 0.0064, 0.0026), (0.005, 0.0062, 0.0026),
                      (0.015, 0.0048, 0.0022), (0.022, 0.0024, 0.0014)]:
        cs.append(C_in + u * t); rys.append(ry); rqs.append(rq)
    _round_sweep(cs, Vector((0, 1, 0)), q, rys, rqs, M['BLACK'],
                 'rd_inner_link', seg=16, power=2.4)
    for su in (-1, 1):
        for sq in (-1, 1):
            p = C_link + u * (su * 0.0235) + q * (sq * 0.0065)
            cyl((p.x, -0.0678, p.z), (p.x, -0.0505, p.z), 0.0020, M['STEEL'],
                'rd_link_rivet', seg=10)

    cyl((PK.x, -0.0635, PK.z), (PK.x, -0.047, PK.z), 0.0105, M['BLACK'], 'rd_p_knuckle', seg=24)
    cyl((PK.x, -0.0648, PK.z), (PK.x, -0.0455, PK.z), 0.0022, M['STEEL'], 'rd_p_pin', seg=10)

    CP = Vector((-0.3915, -0.0565, 0.2795))
    wd = (CP - ADJ).normalized()
    mid = ADJ.lerp(CP, 0.5) + Vector((0, -0.0030, 0.0020))
    tail = CP + wd * 0.032
    tube([ADJ, mid, CP, tail], 0.00075, M['STEEL'], 'rd_shift_wire', bevel_res=2, spline='POLY')
    cyl(tail - wd * 0.009, tail + wd * 0.001, 0.00125, M['BRUSH'], 'rd_wire_endcap', seg=10)
    box((CP.x, CP.y, CP.z), (0.009, 0.007, 0.008), M['DMETAL'], 'rd_cable_pinch',
        rot=(0, math.radians(20), 0), bevel=0.0012)
    cyl((CP.x, -0.0625, CP.z), (CP.x, -0.0510, CP.z), 0.0034, M['STEEL'], 'rd_pinch_bolt', seg=6)

    gear_mesh(RDU, 13, 0.0225, 0.0190, 0.0055, M['MATTE'], 'rd_pulley_upper', hole_r=0.0042)
    gear_mesh(RDL, 15, 0.0305, 0.0265, 0.0055, M['MATTE'], 'rd_pulley_lower',
              hole_r=0.0042, cutouts=5, spoke_half=0.0028)
    for P, tag in ((RDU, 'u'), (RDL, 'l')):
        cyl((P.x, CHAIN_Y - 0.0022, P.z), (P.x, CHAIN_Y + 0.0022, P.z),
            0.0064, M['MATTE'], 'pulley_hub_' + tag, seg=18)
        cyl((P.x, CHAIN_Y - 0.0076, P.z), (P.x, CHAIN_Y + 0.0076, P.z),
            0.0040, M['STEEL'], 'pulley_axle_' + tag, seg=12)
        cyl((P.x, CHAIN_Y - 0.0088, P.z), (P.x, CHAIN_Y - 0.0070, P.z),
            0.0044, M['STEEL'], 'pulley_bolt_' + tag, seg=16)
        cyl((P.x, CHAIN_Y - 0.0092, P.z), (P.x, CHAIN_Y - 0.0086, P.z),
            0.0021, M['DMETAL'], 'pulley_hex_' + tag, seg=6)

    y_out, y_in = CHAIN_Y - 0.0062, CHAIN_Y + 0.0062
    _smartcage_plate(y_out, M['BLACK'], 'rd_cage_outer', RDU, RDL, thick=0.0020)
    _smartcage_plate(y_in, M['ZINC'], 'rd_cage_inner', RDU, RDL, thick=0.0020, backing=True)
    cyl((RDU.x, -0.05545, RDU.z), (RDU.x, -0.05502, RDU.z), 0.0062, M['MATTE'],
        'rd_cage_pivot_recess', seg=24)
    er = (math.cos(math.radians(-50)), math.sin(math.radians(-50)))
    et = (-er[1], er[0]); wt = 0.0032
    tab = [(RDL.x + er[0] * r - et[0] * wt * s, RDL.z + er[1] * r - et[1] * wt * s)
           for r, s in ((0.013, 1), (0.013, -1), (0.025, -1), (0.025, 1))]
    extrude_2d_y(tab, y_in, 0.0020, M['ZINC'], 'rd_cage_tab', bevel=0.0003)
    fx, fz = RDL.x + er[0] * 0.022, RDL.z + er[1] * 0.022
    box((fx, CHAIN_Y + 0.0044, fz), (0.0070, 0.0034, 0.0028), M['ZINC'],
        'rd_cage_tab_fold', rot=(0, math.radians(50), 0), bevel=0.0004)
    return ADJ, RDU, RDL


def _ccw(a0, a1):
    a1 = a0 + ((a1 - a0) % (2 * math.pi))
    return a0, (a1 + 2 * math.pi if a1 <= a0 + 1e-9 else a1)


def _cw(a0, a1):
    a1 = a0 - ((a0 - a1) % (2 * math.pi))
    return a0, (a1 - 2 * math.pi if a1 >= a0 - 1e-9 else a1)


def _tangent_angles(c1, r1, d1, c2, r2, internal):
    dx, dz = c2[0] - c1[0], c2[1] - c1[1]
    d = math.hypot(dx, dz)
    al = math.acos(max(-1.0, min(1.0, ((r1 + r2) if internal else (r1 - r2)) / d)))
    phi = math.atan2(dz, dx)
    for sg in (1, -1):
        th = phi + sg * al; th2 = th + math.pi if internal else th
        p1 = (c1[0] + r1 * math.cos(th), c1[1] + r1 * math.sin(th))
        p2 = (c2[0] + r2 * math.cos(th2), c2[1] + r2 * math.sin(th2))
        if d1 * (-math.sin(th) * (p2[0] - p1[0]) + math.cos(th) * (p2[1] - p1[1])) > 0:
            return th, th2
    raise RuntimeError('tangent branch not found')


def build_chain(M, G, RDU, RDL):
    RA, BB, CHAIN_Y, CH_R = G['RA'], G['BB'], G['CHAIN_Y'], G['CH_R']
    C_C, C_U, C_L, C_B = (RA.x, RA.z), (RDU.x, RDU.z), (RDL.x, RDL.z), (BB.x, BB.z)
    R21, RU, RL = 0.0425, 0.0208, 0.0285
    tb, tc = _tangent_angles(C_B, CH_R, 1, C_C, R21, False)   # top run
    t0, t1 = _tangent_angles(C_C, R21, 1, C_U, RU, True)      # cog -> guide
    t2, t3 = _tangent_angles(C_U, RU, -1, C_L, RL, True)      # guide -> tension
    t4, t5 = _tangent_angles(C_L, RL, 1, C_B, CH_R, False)    # tension -> ring
    def AP(c, r, a):
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    def add_arc(c, r, a0, a1, n):
        for k in range(1, n + 1):
            a = a0 + (a1 - a0) * k / n
            path.append(AP(c, r, a))
    path = [AP(C_B, CH_R, tb), AP(C_C, R21, tc)]
    ca0, ca1 = _ccw(tc, t0)
    add_arc(C_C, R21, ca0, ca1, 32)
    path.append(AP(C_U, RU, t1))
    cu0, cu1 = _cw(t1, t2)
    add_arc(C_U, RU, cu0, cu1, 20)
    path.append(AP(C_L, RL, t3))
    cl0, cl1 = _ccw(t3, t4)
    add_arc(C_L, RL, cl0, cl1, 20)
    path.append(AP(C_B, CH_R, t5))
    cb0, cb1 = _ccw(t5, tb)
    add_arc(C_B, CH_R, cb0, cb1, 48)
    loop = []
    for p in path:
        if not loop or math.hypot(p[0] - loop[-1][0], p[1] - loop[-1][1]) > 1e-9:
            loop.append(p)
    if math.hypot(loop[0][0] - loop[-1][0], loop[0][1] - loop[-1][1]) < 1e-9:
        loop.pop()
    cum = [0.0]
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    LEN = cum[-1]; NL = max(3, round(LEN / 0.0127)); pitch = LEN / NL
    if NL % 2:
        NL += 1
        pitch = LEN / NL
    def on_path(s):
        s %= LEN; lo, hi = 0, len(loop)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if cum[mid] <= s: lo = mid
            else: hi = mid
        a, b = loop[lo], loop[(lo + 1) % len(loop)]
        seg = cum[lo + 1] - cum[lo]
        t = 0.0 if seg < 1e-12 else (s - cum[lo]) / seg
        dx, dz = b[0] - a[0], b[1] - a[1]; dl = math.hypot(dx, dz) or 1.0
        return a[0] + dx * t, a[1] + dz * t, dx / dl, dz / dl
    joints = [on_path(i * pitch)[:2] for i in range(NL)]
    spacings = [math.hypot(joints[(i + 1) % NL][0] - joints[i][0],
                           joints[(i + 1) % NL][1] - joints[i][1]) for i in range(NL)]
    assert abs(pitch - 0.0127) <= 0.0005, 'chain pitch off: %.5f' % pitch
    assert all(abs(s - 0.0127) <= 0.0005 and abs(s - pitch) <= 0.0005 for s in spacings), \
        'chain resample spacing off: %.5f..%.5f' % (min(spacings), max(spacings))
    bm = bmesh.new()
    def add_face(vs, mi):
        f = bm.faces.new(vs); f.material_index = mi
    def add_link(mx, mz, tx, tz, outer, half):
        nx, nz = -tz, tx
        def P(u, v, y):
            return bm.verts.new((mx + u * tx + v * nx, CHAIN_Y + y,
                                 mz + u * tz + v * nz))
        uj = half; sg = 10; ps = 8
        Rv = [P(uj + 0.0036 * math.cos(2 * math.pi * k / sg),
                0.0036 * math.sin(2 * math.pi * k / sg), y)
              for y in (-0.0016, 0.0016) for k in range(sg)]
        for k in range(sg):
            j = (k + 1) % sg
            add_face((Rv[k], Rv[j], Rv[sg + j], Rv[sg + k]), 2)
        add_face(Rv[:sg][::-1], 2); add_face(Rv[sg:], 2)
        Pn = [P(uj + 0.0017 * math.cos(2 * math.pi * k / ps),
                0.0017 * math.sin(2 * math.pi * k / ps), y)
              for y in (-0.0037, 0.0037) for k in range(ps)]
        for k in range(ps):
            j = (k + 1) % ps
            add_face((Pn[k], Pn[j], Pn[ps + j], Pn[ps + k]), 2)
        add_face(Pn[:ps][::-1], 2); add_face(Pn[ps:], 2)
        # crisp figure-8 chain plates: two round pin lobes + pinched waist
        Rl, w0 = 0.0039, 0.0021
        prof = [(0.0, w0)]
        for k in range(11):
            ang = math.radians(150 - 300 * k / 10)
            prof.append((uj + Rl * math.cos(ang), Rl * math.sin(ang)))
        prof.append((0.0, -w0))
        for k in range(11):
            ang = math.radians(-30 - 300 * k / 10)
            prof.append((-uj + Rl * math.cos(ang), Rl * math.sin(ang)))
        py = 0.0031 if outer else 0.0020; mi = 0 if outer else 1
        for sy in (-1, 1):
            A = [P(u, v, sy * py - 0.0005) for u, v in prof]
            B = [P(u, v, sy * py + 0.0005) for u, v in prof]
            for i in range(len(prof)):
                j = (i + 1) % len(prof)
                add_face((A[i], A[j], B[j], B[i]), mi)
            add_face(A[::-1], mi); add_face(B, mi)
    prev = None; max_turn = 0.0
    for i in range(NL):
        p0 = joints[i]; p1 = joints[(i + 1) % NL]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        sl = math.hypot(dx, dz); tx, tz = dx / sl, dz / sl
        if prev:
            max_turn = max(max_turn, math.degrees(math.acos(max(-1.0, min(1.0, tx * prev[0] + tz * prev[1])))))
        prev = (tx, tz)
        add_link((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, tx, tz, i % 2 == 0, 0.5 * sl)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('chain_links'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('chain_links', me); link(ob)
    ob.data.materials.append(M['STEEL']); ob.data.materials.append(M['ZINC'])
    ob.data.materials.append(M['DMETAL'])
    for f in me.polygons:
        f.use_smooth = False
    print('ALTUS_CHAIN links=%d len=%.4f pitch=%.5f spacing=%.5f..%.5f max_turn=%.1f deg' %
          (NL, LEN, pitch, min(spacings), max(spacings), max_turn))
    assert max_turn < 38.0, 'chain turn too sharp: %.1f' % max_turn


def build(M, G):
    build_cassette(M, G)
    ADJ, RDU, RDL = build_derailleur(M, G)
    build_chain(M, G, RDU, RDL)
    return ADJ


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = make_materials(); G = bike_geo(); build(M, G); RA = G['RA']
    cyl(G['BB'], RA, 0.0075, M['FRAME'], 'ghost_chainstay', seg=12)
    cyl(G['SS_JOIN_L'], RA, 0.0065, M['FRAME'], 'ghost_seatstay', seg=12)
    annulus((RA.x, -G['DROP_Y'], RA.z), 0.017, 0.008, 0.003, M['FRAME'], 'ghost_dropout', seg=24)
    solo_render(os.path.join(_HERE, 'out', 'altus_rd.png'),
                cam_loc=(-0.29, -0.46, 0.32), target=(-0.392, -0.050, 0.275),
                lens=70, samples=36)
