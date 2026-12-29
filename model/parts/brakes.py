"""Promax RC-482 style dual-pivot rim calipers (front and rear).

The caliper is laid out in its own plane, as on the real part, instead of in
world axes:
    x : across the tyre (image right when looking at the caliper face)
    c : up, along the steerer (front) or the seatstays (rear)
    n : along the mounting bolt, away from the frame
Origin is where the mounting bolt leaves the frame.  All layout numbers are mm.

Front view, proportions measured from refs/crops/user/07-front-caliper-fork:
  * pivot arm  (rear layer): barrel adjuster top-left -> centre bolt -> right leg
  * C-arm (front layer): outer pivot right -> over the tyre -> left leg + QR/pinch

World axes: +X forward, -Y drive side (right), +Z up.  Metres.
    blender -b --factory-startup -P parts/brakes.py      # solo render
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

try:
    from .common import (make_materials, bike_geo, link, cyl, annulus, sphere,
                         torus, tube, loft, solo_render)
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import (make_materials, bike_geo, link, cyl, annulus, sphere,
                        torus, tube, loft, solo_render)

R_TRACK = 0.3065      # brake-track centre radius (track is 0.3032..0.3120)
PAD_N = 11.0          # mm, pad centre in front of the frame face
MM = 0.001


def _pad_groove_diag(wc_xz, Rp, th_c, y_face, s, half_tan, slope,
                     half_w, mat, name, seg=10):
    """Crisp diagonal water groove ribbon on the curved pad contact face."""
    cx, cz = wc_xz
    y_in = y_face + s * 0.00018
    y_out = y_face - s * 0.00038
    ya, yb = min(y_in, y_out), max(y_in, y_out)
    L = math.hypot(1.0, slope)
    ns, nr = -slope / L, 1.0 / L
    bm = bmesh.new()
    rings = []
    for k in range(seg + 1):
        u = -1.0 + 2.0 * k / seg
        s_c = u * half_tan
        r_c = Rp + slope * s_c
        sp = s_c + ns * half_w
        rp = r_c + nr * half_w
        sm = s_c - ns * half_w
        rm = r_c - nr * half_w
        thp = th_c + sp / Rp
        thm = th_c + sm / Rp
        pp = Vector((cx + rp * math.cos(thp), 0.0, cz + rp * math.sin(thp)))
        pm = Vector((cx + rm * math.cos(thm), 0.0, cz + rm * math.sin(thm)))
        rings.append([
            bm.verts.new((pm.x, ya, pm.z)),
            bm.verts.new((pp.x, ya, pp.z)),
            bm.verts.new((pp.x, yb, pp.z)),
            bm.verts.new((pm.x, yb, pm.z)),
        ])
    for k in range(seg):
        a, b = rings[k], rings[k + 1]
        for j in range(4):
            jj = (j + 1) % 4
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob


def _arc_solid(wc_xz, R0, R1, th0, th1, y0, y1, mat, name, seg=16):
    """Annular sector solid around the Y axis (curved pad / holder / rim arc)."""
    cx, cz = wc_xz
    ya, yb = min(y0, y1), max(y0, y1)
    bm = bmesh.new()
    rings = []
    for k in range(seg + 1):
        th = th0 + (th1 - th0) * k / seg
        c, s = math.cos(th), math.sin(th)
        p_in0 = Vector((cx + R0 * c, ya, cz + R0 * s))
        p_in1 = Vector((cx + R0 * c, yb, cz + R0 * s))
        p_out0 = Vector((cx + R1 * c, ya, cz + R1 * s))
        p_out1 = Vector((cx + R1 * c, yb, cz + R1 * s))
        rings.append([bm.verts.new(p_in0), bm.verts.new(p_out0),
                      bm.verts.new(p_out1), bm.verts.new(p_in1)])
    for k in range(seg):
        a, b = rings[k], rings[k + 1]
        for j in range(4):
            jj = (j + 1) % 4
            bm.faces.new((a[j], a[jj], b[jj], b[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = True
    return ob


def _knurled_cyl(p1, p2, r, mat, name, teeth=14, depth=0.91):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-8:
        return None
    bm = bmesh.new()
    n = teeth * 2
    v0, v1 = [], []
    for i in range(n):
        th = 2 * math.pi * i / n
        rr = r if (i % 2 == 0) else r * depth
        x, y = rr * math.cos(th), rr * math.sin(th)
        v0.append(bm.verts.new((x, y, 0.0)))
        v1.append(bm.verts.new((x, y, L)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(v0[::-1])
    bm.faces.new(v1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    ob.data.materials.append(mat)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ob.location = p1            # mesh runs 0..L from p1
    for f in ob.data.polygons:
        f.use_smooth = False
    return ob


class Frame:
    """Caliper-plane coordinates (mm) -> world Vector (m)."""
    def __init__(self, origin, e, c, n):
        self.o, self.e, self.c, self.n = (Vector(v) for v in (origin, e, c, n))

    def __call__(self, x, c, n):
        return self.o + (self.e * x + self.c * c + self.n * n) * MM


def _resample(stations, subs=6):
    """Catmull-Rom over tuples; used for position, width and thickness alike."""
    k = len(stations[0])
    ext = ([tuple(2 * a - b for a, b in zip(stations[0], stations[1]))] + list(stations)
           + [tuple(2 * a - b for a, b in zip(stations[-1], stations[-2]))])
    out = []
    for i in range(len(stations) - 1):
        p0, p1, p2, p3 = ext[i:i + 4]
        for s in range(subs):
            t = s / subs
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t
                       + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                       + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(k)))
    out.append(tuple(stations[-1]))
    return out


def _arm(F, stations, mat, name, round_ends=(True, True)):
    """Forged arm. stations = (x, c, n, half_width_in_plane, half_thickness_n)."""
    st = _resample(stations)
    tang = []
    for i in range(len(st)):
        a, b = st[max(0, i - 1)], st[min(len(st) - 1, i + 1)]
        dx, dc = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dc) or 1.0
        tang.append((dx / L, dc / L))
    rows = [(s, t, 0.0, 1.0) for s, t in zip(st, tang)]
    cap = [math.radians(a) for a in (30, 55, 75, 88)]
    if round_ends[0]:
        rows = [(st[0], tang[0], -math.sin(a), math.cos(a)) for a in reversed(cap)] + rows
    if round_ends[1]:
        rows += [(st[-1], tang[-1], math.sin(a), math.cos(a)) for a in cap]
    secs = []
    for (x, c, n, w, h), (tx, tc), along, k in rows:
        x, c = x + tx * along * w, c + tc * along * w
        sec = []
        for q in range(24):                       # superellipse: flat faces, soft edges
            a = 2 * math.pi * q / 24
            ca, sa = math.cos(a), math.sin(a)
            u = math.copysign(abs(ca) ** 0.55, ca) * w * k
            v = math.copysign(abs(sa) ** 0.55, sa) * h * (0.75 + 0.25 * k)
            sec.append(F(x - tc * u, c + tx * u, n + v))
        secs.append(sec)
    return loft(secs, mat, name, smooth_sides=True, cap_ends=True)


def _bolt(F, x, c, n0, n1, r, M, name, socket=0.0):
    """Bolt/boss along the caliper bolt axis, optional dark hex socket."""
    cyl(F(x, c, n0), F(x, c, n1 - 0.5), r * MM, M, name, seg=32)
    cyl(F(x, c, n1 - 0.5), F(x, c, n1), r * MM, M, name + '_edge', r2=(r - 0.5) * MM, seg=32)
    if socket:
        cyl(F(x, c, n1 - 0.4), F(x, c, n1 + 0.05), socket * MM,
            bpy.data.materials['black_matte'], name + '_socket', seg=6, smooth_shade=False)


def _pad_drop(F, WC):
    """mm below the bolt at which the pad centre meets the brake track."""
    lo, hi = 25.0, 95.0
    for _ in range(50):
        mid = (lo + hi) / 2
        p = F(0, -mid, PAD_N)
        r = math.hypot(p.x - WC.x, p.z - WC.z)
        lo, hi = (mid, hi) if r > R_TRACK else (lo, mid)
    return (lo + hi) / 2


def _shoe(M, WC, pad, s, prefix, tag):
    """Cartridge shoe curved around the wheel; s = world Y side (+1/-1)."""
    wc2 = (WC.x, WC.z)
    th = math.atan2(pad.z - WC.z, pad.x - WC.x)
    Rp = R_TRACK
    nm = lambda t: f'{prefix}_{t}_{tag}'
    ha = 0.0235 / Rp
    _arc_solid(wc2, Rp - 0.0042, Rp + 0.0042, th - ha, th + ha,
               s * 0.0125, s * 0.0195, M['RUBBER'], nm('pad_block'), seg=20)
    for gi, off in enumerate((-0.0125, 0.0, 0.0125)):
        _pad_groove_diag(wc2, Rp, th + off / Rp, s * 0.0125, s, 0.0036, 0.9, 0.0007,
                         M['MATTE'], f'{prefix}_pad_groove_{tag}_{gi}')
    # carrier: wide body with a narrower outer spine, rounded by the step
    hb, hs = 0.0265 / Rp, 0.0205 / Rp
    _arc_solid(wc2, Rp - 0.0058, Rp + 0.0058, th - hb, th + hb,
               s * 0.0180, s * 0.0222, M['MATTE'], nm('holder_back'), seg=22)
    _arc_solid(wc2, Rp - 0.0040, Rp + 0.0040, th - hs, th + hs,
               s * 0.0220, s * 0.0240, M['MATTE'], nm('holder_spine'), seg=18)
    at = lambda y: Vector((pad.x, s * y, pad.z))
    cyl(at(0.0238), at(0.0272), 0.0058, M['STEEL'], nm('toe_washer'), r2=0.0050, seg=28)
    cyl(at(0.0195), at(0.0362), 0.0025, M['STEEL'], nm('pad_bolt_shank'), seg=16)
    cyl(at(0.0326), at(0.0338), 0.0062, M['STEEL'], nm('pad_bolt_washer'), seg=28)
    cyl(at(0.0338), at(0.0372), 0.0050, M['STEEL'], nm('pad_bolt_head'), r2=0.0040, seg=28)
    cyl(at(0.0370), at(0.03725), 0.0021, M['MATTE'], nm('pad_bolt_socket'), seg=6, smooth_shade=False)


def build_caliper(M, F, WC, prefix):
    nm = lambda t: f'{prefix}_{t}'
    drop = _pad_drop(F, WC)
    end = -drop - 5.0
    BL, ST = M['BLACK'], M['STEEL']

    # ---- pivot arm (rear layer): centre bolt -> right shoulder -> right leg
    _arm(F, [(-3, 0, 7, 7.2, 4.0), (9, 1, 7, 7.0, 4.0), (20, -4, 7.2, 6.8, 4.0),
             (28.5, -14, 7.8, 6.2, 4.0), (33, -27, 9.0, 5.0, 4.2),
             (32.5, end * 0.66, 10.4, 3.8, 5.0), (30.2, -drop + 4, PAD_N, 2.6, 6.6),
             (30.0, end, PAD_N, 2.5, 6.4)], BL, nm('inner_arm'), (True, False))
    # ---- pivot arm: branch up to the barrel adjuster
    _arm(F, [(3, -1, 7, 7.2, 4.0), (-8, 5, 7, 6.6, 4.0), (-18, 13, 7.4, 5.4, 4.0),
             (-27, 21, 8.2, 5.2, 4.4), (-34, 26, 9.0, 6.0, 5.6)], BL, nm('adjuster_arm'))
    # web in the crook between both branches, as cast on the RC-482
    _arm(F, [(-14, 7, 6.6, 3.5, 3.2), (-2, 6, 6.6, 4.0, 3.2), (10, 4, 6.6, 3.5, 3.2)],
         BL, nm('arm_web'))

    # ---- C-arm (front layer): outer pivot -> over the tyre -> left leg
    _arm(F, [(26, -17, 15.6, 6.8, 4.0), (15, -8, 16.0, 6.2, 4.0), (0, -4.4, 16.2, 5.8, 4.0),
             (-14, -6.5, 16.2, 6.0, 4.0), (-26, -14, 15.8, 6.2, 4.0),
             (-32.5, -27, 14.6, 5.0, 4.2), (-32.5, end * 0.66, 12.6, 3.8, 5.0),
             (-30.2, -drop + 4, PAD_N, 2.6, 6.6), (-30.0, end, PAD_N, 2.5, 6.4)],
         BL, nm('outer_arm'), (True, False))
    # ---- C-arm: ear out to the quick release
    _arm(F, [(-24, -12, 16, 5.6, 4.0), (-34, -17, 16.6, 5.4, 4.0), (-43, -20, 17.4, 5.6, 4.4)],
         BL, nm('anchor_ear'))

    # ---- pivots
    _bolt(F, 0, 0, -8, 12.6, 5.4, ST, nm('center_bolt'), 2.6)
    cyl(F(0, 0, -0.5), F(0, 0, 3.4), 0.0088, M['ZINC'], nm('center_spacer'), seg=36)
    _bolt(F, 26, -17, 3, 20.6, 4.9, ST, nm('sec_pivot_cap'), 2.4)
    _bolt(F, 17, 3.2, 10, 12.0, 2.3, ST, nm('centering_screw'), 1.1)

    # ---- quick release: hub, hooked cam finger, cable pinch barrel
    _bolt(F, -44, -20.5, 12.5, 23.2, 7.0, BL, nm('qr_hub'))
    _bolt(F, -44, -20.5, 23, 24.2, 3.4, ST, nm('qr_pivot_bolt'), 1.6)
    _arm(F, [(-40, -20, 20.5, 4.2, 1.8), (-36.6, -14, 20.5, 3.6, 1.8), (-36.4, -7, 20.5, 2.8, 1.7),
             (-39.4, -1.5, 20.5, 1.7, 1.5)], BL, nm('qr_cam_lever'))
    cyl(F(-38.5, -10, 15.5), F(-45, -10, 15.5), 0.0046, BL, nm('pinch_block'), seg=24)
    cyl(F(-45, -10, 15.5), F(-46.2, -10, 15.5), 0.0052, ST, nm('pinch_washer'), seg=28)
    cyl(F(-46.2, -10, 15.5), F(-50.5, -10, 15.5), 0.0042, ST, nm('pinch_bolt_head'), seg=6,
        smooth_shade=False)

    # ---- barrel adjuster (black fluted boot) and housing seat
    ax, an = -34.5, 9.5
    cyl(F(ax, 20.5, an), F(ax, 32, an), 0.0066, BL, nm('eyelet_boss'), r2=0.0070, seg=32)
    _knurled_cyl(F(ax, 32, an), F(ax, 46, an), 0.0066, M['MATTE'], nm('adj_barrel'), teeth=8, depth=0.90)
    cyl(F(ax, 46, an), F(ax, 47.6, an), 0.0062, M['MATTE'], nm('adj_barrel_top'), r2=0.0048, seg=28)
    cyl(F(ax, 13.5, an), F(ax, 20.5, an), 0.0030, ST, nm('adj_thread'), seg=20)
    cyl(F(ax, 47.4, an), F(ax, 57, an), 0.0037, M['BRUSH'], nm('housing_seat'), seg=28)

    # ---- inner wire: adjuster -> pinch -> crimped tail
    wire = [F(ax, 14, an), F(-39.5, 0, 13.5), F(-45.6, -10, 11.5), F(-48.5, -26, 13), F(-53, -46, 14)]
    tube(wire, 0.00075, ST, nm('inner_wire'), bevel_res=2, spline='NURBS')
    cyl(F(-52.4, -43, 13.9), F(-54, -50, 14.2), 0.0014, M['BRUSH'], nm('wire_endcap'), seg=14)

    # ---- return spring: one loop beside the bolt, legs to both arms (frame side)
    loop = [F(9 + 5 * math.cos(a), -4 + 5 * math.sin(a), 1.6 + 0.8 * i / 20)
            for i, a in enumerate(2 * math.pi * k / 20 for k in range(21))]
    tube([F(-16, 5, 2.4), F(2, 3, 2.2)] + loop + [F(24, -14, 2.4), F(29, -30, 4)],
         0.0008, ST, nm('return_spring'), bevel_res=2)

    # ---- shoes
    centre = F(0, -drop, PAD_N)
    for s, tag in ((-1.0, 'L'), (1.0, 'R')):
        _shoe(M, WC, Vector((centre.x, 0, centre.z)), s, prefix, tag)

    print(f'CALIPER {prefix}: reach {drop:.1f} mm')
    return {'wire': wire, 'cable_entry': F(ax, 56, an), 'cable_dir': F.c.copy(), 'reach_mm': drop}


def front_frame(G):
    """Bolt hole on the front face of the fork crown, 19 mm below the crown race (reach ~57 mm over a 37 mm tyre)."""
    return Frame(G['HT_BOT'] - G['U'] * 0.019 + G['N'] * 0.015, (0, 1, 0), G['U'], G['N'])


def rear_frame(G):
    """Bolt hole in the brake bridge; caliper sits behind the seatstays."""
    c = (G['SS_JOIN_L'] - G['RA']).normalized()
    n = Vector((-c.z, 0, c.x))
    return Frame(G['BRAKE_BRIDGE'] + n * 0.0095, (0, -1, 0), c, n)


def build(M, G):
    f = build_caliper(M, front_frame(G), G['FA'], 'brake_front')
    r = build_caliper(M, rear_frame(G), G['RA'], 'brake_rear')
    return {'front_wire': f['wire'], 'rear_wire': r['wire'], 'front_entry': f['cable_entry'], 'front_dir': f['cable_dir'],
            'rear_entry': r['cable_entry'], 'rear_dir': r['cable_dir']}


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M, G = make_materials(), bike_geo()
    F = front_frame(G)
    build_caliper(M, F, G['FA'], 'brake_front')
    solo_render(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'brakes.png'),
                cam_loc=F(0, 30, 520), target=F(-4, -8, 8), lens=95, samples=64, res=(960, 900))
