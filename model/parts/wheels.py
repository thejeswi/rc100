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
        sphere, box, torus, tube, extrude_2d_y, solo_render,
    )
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import (
        make_mat, make_materials, bike_geo, link, smooth, cyl, annulus,
        sphere, box, torus, tube, extrude_2d_y, solo_render,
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


def _qr_lever(prefix, cx, cz, y_mid, mat):
    """Curved flat steel QR lever in the XZ plane, ~46 mm long, slight bend."""
    # centerline from cam outward (forward/down along the dropout)
    ctrl = [
        Vector((cx + 0.001, cz + 0.005)),
        Vector((cx + 0.012, cz + 0.002)),
        Vector((cx + 0.027, cz - 0.003)),
        Vector((cx + 0.044, cz - 0.010)),
    ]
    # resample with a simple Catmull-Rom for a smooth slight bend
    pts = []
    ext = [ctrl[0] + (ctrl[0] - ctrl[1])] + ctrl + [ctrl[-1] + (ctrl[-1] - ctrl[-2])]
    for i in range(len(ctrl) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(4):
            t = k / 4.0
            t2, t3 = t * t, t * t * t
            p = 0.5 * ((2 * p1) + (-p0 + p2) * t +
                       (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            pts.append(p)
    pts.append(ctrl[-1])
    # build flat outline: upper + lower offset along 2D normal, tapering at tip
    n = len(pts)
    upper, lower = [], []
    for i, p in enumerate(pts):
        if i == 0:
            dx, dz = pts[1].x - pts[0].x, pts[1].y - pts[0].y
        elif i == n - 1:
            dx, dz = pts[-1].x - pts[-2].x, pts[-1].y - pts[-2].y
        else:
            dx, dz = pts[i + 1].x - pts[i - 1].x, pts[i + 1].y - pts[i - 1].y
        dl = math.hypot(dx, dz) or 1.0
        dx, dz = dx / dl, dz / dl
        nx, nz = -dz, dx
        u = i / (n - 1)
        hw = 0.0050 * (1.0 - 0.25 * u)
        upper.append((p.x + nx * hw, p.y + nz * hw))
        lower.append((p.x - nx * hw, p.y - nz * hw))
    outline = upper + lower[::-1]
    return extrude_2d_y(outline, y_mid, 0.0055, mat,
                        f'{prefix}_qr_lever', bevel=0.0012)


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

    # ---- QUICK RELEASE (spacing matches fork tips ~|y|=0.057 vs rear dropouts ~|y|=0.074)
    qr_out = 0.080 if is_rear else 0.064
    cyl((cx, -qr_out, cz), (cx, qr_out, cz), 0.0030, M['STEEL'],
        f'{prefix}_qr_rod', seg=12)
    # drive side (-Y) acorn nut
    cyl((cx, -qr_out, cz), (cx, -(qr_out + 0.006), cz), 0.0080, M['STEEL'],
        f'{prefix}_qr_acorn', r2=0.0066, seg=16)
    # non-drive side (+Y) cam housing + curved lever
    cam_in = 0.074 if is_rear else 0.057
    cyl((cx, cam_in, cz), (cx, qr_out, cz), 0.0095, M['DMETAL'],
        f'{prefix}_qr_cam', seg=20)
    annulus((cx, qr_out - 0.0002, cz), 0.0088, 0.0045, 0.0018, M['STEEL'],
            f'{prefix}_qr_cam_ring', seg=18)
    _qr_lever(prefix, cx, cz, qr_out - 0.0005, M['STEEL'])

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
