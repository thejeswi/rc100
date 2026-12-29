"""Triban RC100 front & rear wheels (Schwalbe cream/tan commuter tyres,
black alloy rims with silver CNC brake tracks, 24 crossed spokes with
silver nipples, dark hubs with flanges, quick releases and Presta valves).

Standalone & importable Blender module.  Coordinate system:
    +X forward, -Y drive side (right), +Z up.  Metres.
    Axle along Y.  Tyre outer radius 0.348 m (37-622).

Run standalone hero render:
    blender -b --factory-startup -P parts/wheels.py
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

try:
    from .common import (
        make_mat, make_materials, bike_geo, link, smooth, cyl, annulus,
        box, torus, tube, loft, extrude_2d_y, solo_render,
    )
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import (
        make_mat, make_materials, bike_geo, link, smooth, cyl, annulus,
        box, torus, tube, loft, extrude_2d_y, solo_render,
    )

_HERE = os.path.dirname(os.path.abspath(__file__))
TYRE_W = 0.037                      # Schwalbe 37-622 (owner)
TYRE_r = TYRE_W / 2
WHEEL_R = 0.311 + TYRE_W            # 0.348
TYRE_R = WHEEL_R - TYRE_r           # centre line of the section


def _get_or_make(name, color, metallic=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None:
        m = make_mat(name, color, metallic, rough)
    return m


def _turned(prefix, c, y0, side, prof, mat, name, seg=24):
    """Solid of revolution on the axle: prof = [(mm out from the frame, radius mm)]."""
    rings = [[(c.x + r * .001 * math.cos(2 * math.pi * k / seg), side * (y0 + o * .001), c.z + r * .001 * math.sin(2 * math.pi * k / seg)) for k in range(seg)] for o, r in prof]
    return loft(rings, mat, f'{prefix}_{name}', smooth_sides=True)


# closed lever from photo 07 (5.2 px/mm): (mm along the arm, mm out from the frame, width, thickness)
QR_ARM = [(-10.3, 16.5, 7, 5), (-8.8, 16.5, 13, 9.5), (-4.5, 16.5, 17.5, 12.6), (0, 16.5, 18.5, 13), (5, 16.8, 17, 12), (10, 18, 14, 8.6), (16, 19.8, 11.6, 5.8), (24, 20.6, 10.5, 4.6),
          (32, 20.2, 10.5, 4.2), (40, 18.3, 11, 3.9), (47, 15.3, 11.4, 3.6), (53, 11.8, 10.6, 3.2), (56.4, 9.4, 7.6, 2.6), (57.6, 8.5, 3.4, 1.4)]


def _quick_release(M, prefix, c, y0, side, angle):
    """Skewer with its closed lever on `side` (-1 drive side, 1 left) pointing to `angle` in the side view, and the nut opposite. y0: outer face of the frame."""
    d = Vector((math.cos(math.radians(angle)), 0, math.sin(math.radians(angle)))); q = Vector((-d.z, 0, d.x)); out = Vector((0, side, 0))
    at = lambda s, o: Vector((c.x, 0, c.z)) + d * s * .001 + out * (y0 + o * .001)
    P = []
    for i in range(len(QR_ARM) - 1):                      # smooth the stations
        a, b, e, f = (QR_ARM[max(0, min(len(QR_ARM) - 1, i + k))] for k in (-1, 0, 1, 2))
        for t in (0, .5): P.append([.5 * (2 * b[k] + (e[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * e[k] - f[k]) * t * t + (3 * b[k] - a[k] - 3 * e[k] + f[k]) * t ** 3) for k in range(4)])
    P.append(list(QR_ARM[-1])); secs = []
    for i, (s, o, w, h) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; ds, do = b[0] - a[0], b[1] - a[1]; L = math.hypot(ds, do); up = (d * -do + out * ds) / L      # square to the arm
        ring = []
        for k in range(20):
            u = 2 * math.pi * k / 20; cu, su = math.cos(u), math.sin(u); e = 2 / 2.7
            ring.append(at(s, o) + (q * w * .5 * math.copysign(abs(cu) ** e, cu) + up * h * .5 * math.copysign(abs(su) ** e, su)) * .001)
        secs.append(ring)
    loft(secs, M['BLACK'], f'{prefix}_qr_lever', smooth_sides=True)
    cyl(at(0, 16.5) - q * .0098, at(0, 16.5) + q * .0098, .0033, M['STEEL'], f'{prefix}_qr_pin', seg=16)
    _turned(prefix, c, y0, side, [(0, 9.1), (1.7, 9.2), (1.9, 9.0), (2.1, 8.1), (2.4, 8.0), (9.2, 8.0), (10.6, 7.5), (13, 6.5)], M['DMETAL'], 'qr_housing')
    _turned(prefix, c, y0, -side, [(0, 8.7), (.3, 9.0), (8.5, 9.0), (11.4, 8.5), (13.2, 7.2), (14.0, 5.2), (14.2, 2.5)], M['BLACK'], 'qr_acorn')
    cyl(at(0, 11), Vector((c.x, -side * (y0 + .012), c.z)), .0025, M['STEEL'], f'{prefix}_qr_rod', seg=12)


def _arc_text(body, loc, radial, normal, size, extrude, mat, name,
              align='CENTER'):
    """Extruded text lying on a wheel sidewall/rim face.

    local X = reading tangent, local Y = radial up, local Z = outward normal.
    """
    radial = radial.normalized()
    normal = normal.normalized()
    x_ax = radial.cross(normal).normalized()
    y_ax = radial
    z_ax = normal
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.space_character = 1.0
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    ob.data.materials.append(mat)
    ob.matrix_world = Matrix(((x_ax.x, y_ax.x, z_ax.x, loc.x),
                              (x_ax.y, y_ax.y, z_ax.y, loc.y),
                              (x_ax.z, y_ax.z, z_ax.z, loc.z),
                              (0.0, 0.0, 0.0, 1.0)))
    return ob


def _sidewall_text(M, C0, prefix, sy, text_mat):
    """SCHWALBE letters arced along the upper tyre sidewall (10-11 o'clock)."""
    word = 'SCHWALBE'
    r_text = TYRE_R - 0.0008
    theta_c = math.radians(133.0)
    dtheta = 0.0054 / r_text
    for j, ch in enumerate(word):
        off = (j - (len(word) - 1) / 2.0) * dtheta
        th = theta_c + (off if sy > 0 else -off)
        radial = Vector((math.cos(th), 0.0, math.sin(th)))
        normal = Vector((0.0, 1.0 if sy > 0 else -1.0, 0.0))
        loc = C0 + radial * r_text + Vector((0.0, sy * (TYRE_r - 0.00012), 0.0))
        _arc_text(ch, loc, radial, normal, 0.0068, 0.00030,
                  text_mat, f'{prefix}_tyre_txt_{"p" if sy > 0 else "n"}_{j}')


def _rim_text(M, C0, prefix, sy, theta_deg, body, mat):
    """Small rim decal text on the dark band, readable from each side."""
    th = math.radians(theta_deg)
    radial = Vector((math.cos(th), 0.0, math.sin(th)))
    normal = Vector((0.0, 1.0 if sy > 0 else -1.0, 0.0))
    r_text = 0.2980
    loc = C0 + radial * r_text + Vector((0.0, sy * 0.01195, 0.0))
    _arc_text(body, loc, radial, normal, 0.0046, 0.00020, mat,
              f'{prefix}_rim_txt_{"p" if sy > 0 else "n"}_{body}')


def _leaf_tread(C0, mat, name, n=58):
    """Overlapping slanted leaves from the crown down to the shoulders, following
    the tyre section, as in refs/crops/user/07-...__front_tyre_tread.jpg."""
    R, r = TYRE_R, TYRE_r
    bm = bmesh.new()
    def pt(th, ph, h):
        rr = R + (r + h) * math.cos(ph)
        return bm.verts.new((C0.x + rr * math.cos(th), C0.y + (r + h) * math.sin(ph), C0.z + rr * math.sin(th)))
    pitch = 2 * math.pi / n
    N = 7
    for i in range(n):
        for side in (-1, 1):
            t0 = (i + (0.5 if side > 0 else 0.0)) * pitch
            rows = []
            for k in range(N + 1):
                u = k / N
                ph = side * math.radians(3 + 57 * u)
                mid = t0 + pitch * 1.05 * u ** 1.3              # sweeps back towards the shoulder
                w = pitch * (0.10 + 0.34 * math.sin(math.pi * min(1, 0.12 + 0.88 * u)) ** 0.8)
                h = 0.0010 * (1 - 0.45 * u)
                rows.append([pt(mid - w, ph, -0.0004), pt(mid - w * 0.86, ph, h),
                             pt(mid + w * 0.86, ph, h), pt(mid + w, ph, -0.0004)])
            for a, b in zip(rows, rows[1:]):
                for q in range(3):
                    bm.faces.new((a[q], a[q + 1], b[q + 1], b[q]))
            bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    me.materials.append(mat)
    return ob


def _build_one_wheel(M, center, is_rear):
    prefix = 'WheelR' if is_rear else 'WheelF'
    cx, cy, cz = center
    C0 = Vector((cx, cy, cz))

    tread_mat = _get_or_make('tyre_tread_tan', (0.56, 0.42, 0.21), 0.0, 0.88)
    side_txt_mat = _get_or_make('tyre_sidewall_text',
                                (0.74, 0.71, 0.64), 0.0, 0.72)
    rim_band_mat = _get_or_make('rim_decal_grey',
                                (0.058, 0.061, 0.066), 0.15, 0.42)

    # ---- TYRE: cream/tan torus 37-622
    torus(C0, TYRE_R, TYRE_r, M['TYRE_T'], axis='Y',
          name=f'{prefix}_tyre', M=96, N=16)

    # directional leaf tread (one mesh per wheel)
    _leaf_tread(C0, tread_mat, f'{prefix}_tread')

    # embossed SCHWALBE sidewall lettering on both sidewalls (upper arc)
    for sy in (-1, 1):
        _sidewall_text(M, C0, prefix, sy, side_txt_mat)

    # ---- RIM: black body + silver CNC brake track + inner dark decal band
    annulus(C0, 0.3032, 0.2940, 0.0230, M['RIM_BK'],
            f'{prefix}_rim_body', seg=96)
    annulus(C0, 0.3120, 0.3032, 0.0230, M['RIM'],
            f'{prefix}_rim_brake_track', seg=96)
    decal_mat = M.get('DECAL', M['BLACK'])
    annulus(C0, 0.2998, 0.2962, 0.0235, rim_band_mat,
            f'{prefix}_rim_decal', seg=96)
    annulus(C0, 0.2964, 0.2954, 0.0236, decal_mat,
            f'{prefix}_rim_decal_edge', seg=96)
    for sy in (-1, 1):
        _rim_text(M, C0, prefix, sy, 68.0, 'TRIBAN', side_txt_mat)
        _rim_text(M, C0, prefix, sy, 112.0, '700C', side_txt_mat)

    # ---- SPOKES: 24 crossed, dark steel r=0.0012 + silver nipples at rim end
    n = 24
    for i in range(n):
        th = 2 * math.pi * i / n
        sy = 1 if i % 2 else -1
        # 3-cross lacing: opposing hub offsets make clean spoke crossings
        dh = math.radians(31) * (1 if (i // 2) % 2 else -1)
        p_hub = Vector((cx + 0.0245 * math.cos(th + dh), sy * 0.033,
                        cz + 0.0245 * math.sin(th + dh)))
        p_rim = Vector((cx + 0.2965 * math.cos(th), sy * 0.0070,
                        cz + 0.2965 * math.sin(th)))
        cyl(p_hub, p_rim, 0.00115, M['DMETAL'],
            f'{prefix}_spoke_{i:02d}', seg=6, smooth_shade=False)
        # silver spoke nipple aligned to spoke, seated at rim bed r = 0.2935
        dir_v = (p_rim - p_hub).normalized()
        rad_rim = Vector((math.cos(th), 0.0, math.sin(th)))
        p_nip = Vector((cx, sy * 0.0072, cz)) + rad_rim * 0.2935
        cyl(p_nip - dir_v * 0.0042, p_nip + dir_v * 0.0042,
            0.00165, M['STEEL'], f'{prefix}_nipple_{i:02d}',
            seg=8, smooth_shade=False)

    # ---- HUB: dark metal shell + flanges at y=+/-0.028..0.036 + hole/lip detail
    hl = 0.075 if is_rear else 0.062
    cyl((cx, -hl / 2, cz), (cx, hl / 2, cz), 0.0175, M['DMETAL'],
        f'{prefix}_hub_shell', seg=24)
    # small end collars on hub shell
    for sy in (-1, 1):
        cyl((cx, sy * (hl / 2 - 0.004), cz), (cx, sy * (hl / 2 + 0.001), cz),
            0.0142, M['DMETAL'], f'{prefix}_hub_collar_{"p" if sy > 0 else "n"}',
            seg=20)
    for sy in (-1, 1):
        tag = 'p' if sy > 0 else 'n'
        # proper flange
        cyl((cx, sy * 0.028, cz), (cx, sy * 0.036, cz), 0.026, M['DMETAL'],
            f'{prefix}_flange_{tag}', seg=32)
        # flange outer lip ring
        annulus((cx, sy * 0.0362, cz), 0.0263, 0.0248, 0.0012, M['DMETAL'],
                f'{prefix}_flange_lip_{tag}', seg=32)
        # 8 lightening holes per flange face (outer + inner)
        for face_y in (sy * 0.0357, sy * 0.0283):
            fdir = 1.0 if face_y > 0 else -1.0
            for k in range(8):
                ha = 2 * math.pi * (k + 0.5) / 8
                hx = cx + 0.0205 * math.cos(ha)
                hz = cz + 0.0205 * math.sin(ha)
                cyl((hx, face_y - fdir * 0.0007, hz),
                    (hx, face_y + fdir * 0.0005, hz),
                    0.0018, M['BLACK'],
                    f'{prefix}_flange_hole_{tag}_{"o" if face_y == sy * 0.0357 else "i"}_{k}',
                    seg=10, smooth_shade=False)

    # ---- axle ends: cone and locknut fill the space up to the frame, so the skewer never shows (the cassette covers the rear drive side)
    face = 0.0687 if is_rear else 0.0520
    for sy in ((1,) if is_rear else (-1, 1)):
        cyl((cx, sy * hl / 2, cz), (cx, sy * (face - 0.005), cz), 0.0070, M['DMETAL'], f'{prefix}_hub_cone_{"p" if sy > 0 else "n"}', seg=20)
        cyl((cx, sy * (face - 0.005), cz), (cx, sy * face, cz), 0.0085, M['STEEL'], f'{prefix}_hub_locknut_{"p" if sy > 0 else "n"}', seg=6, smooth_shade=False)

    # ---- QUICK RELEASE
    # photos 04 and 05: rear nut on the drive side. Photo 07: front lever on the drive side, up along the blade. Rear lever angle: ESTIMATE, between the stays, clear of bags
    if is_rear: _quick_release(M, prefix, Vector((cx, 0, cz)), 0.07425, 1, 24)
    else: _quick_release(M, prefix, Vector((cx, 0, cz)), 0.0570, -1, 107)

    # ---- VALVE: Presta valve at the rim pointing inward
    va = math.radians(-100)
    ux, uz = math.cos(va), math.sin(va)
    u_rad = Vector((ux, 0.0, uz))
    def vp(r):
        return Vector((cx + r * ux, cy, cz + r * uz))
    cyl(vp(0.2980), vp(0.2600), 0.00245, M['STEEL'],
        f'{prefix}_valve', seg=12)
    # valve cap on the inner tip
    cyl(vp(0.2600), vp(0.2500), 0.00305, M['BLACK'],
        f'{prefix}_valve_cap', seg=12)
    # reinforcement eyelet at the rim bed
    cyl(vp(0.2952), vp(0.2916), 0.00470, M['STEEL'],
        f'{prefix}_valve_eyelet', seg=14, smooth_shade=False)
    cyl(vp(0.2938), vp(0.2928), 0.00510, M['DMETAL'],
        f'{prefix}_valve_eyelet_lip', seg=14, smooth_shade=False)
    # lockring nut near the rim bed
    cyl(vp(0.2900) - u_rad * 0.0009, vp(0.2900) + u_rad * 0.0009,
        0.00440, M['ZINC'], f'{prefix}_valve_lockring', seg=10,
        smooth_shade=False)
    return C0


def build(M, G):
    """Build BOTH wheels: front at G['FA'], rear at G['RA']."""
    fa = _build_one_wheel(M, G['FA'], False)
    ra = _build_one_wheel(M, G['RA'], True)
    return {'front': fa, 'rear': ra}


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = make_materials()
    G = bike_geo()
    build(M, G)
    solo_render(os.path.join(_HERE, 'out', 'wheels.png'),
                cam_loc=(0.35, -1.15, 0.45),
                target=(0.15, 0.0, 0.30),
                lens=60, samples=32)
