"""Fitted RC100 frame accessories verified in photos 01-profile-full.jpg,
02-drive-side.jpg and 06-saddle-fischer-rear.jpg:

  * Black wire road bottle cage on the top face of the down tube
  * ABUS Bordo folding-lock holster on the forward face of the seat tube
  * Short clip-on front crown mudguard deflector

Standalone & importable Blender module (API: build(M, G)).
Coordinate system: +X forward, -Y drive side (right), +Z up. Metres.
Run standalone render:
    blender -b --factory-startup -P parts/accessories.py
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
try:
    from .common import (make_mat, make_materials, bike_geo, link, smooth,
                         cyl, annulus, sphere, box, tube, loft, solo_render)
except ImportError:
    from common import (make_mat, make_materials, bike_geo, link, smooth,
                        cyl, annulus, sphere, box, tube, loft, solo_render)

_Y = Vector((0.0, 1.0, 0.0))


# ---------------------------------------------------------------------------
# small geometry helpers
# ---------------------------------------------------------------------------
def _catmull(ctrl, subs=5):
    """Open Catmull-Rom resampling of a 3D control polyline."""
    pts = [Vector(p) for p in ctrl]
    if len(pts) < 2:
        return pts
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], k / subs) for k in range(subs + 1)]
    ext = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(subs):
            t = k / subs
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t +
                              (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                              (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def _rrect_loop(hx, hy, r, seg=3):
    """CCW rounded-rectangle loop in 2D (x, y)."""
    r = max(1e-5, min(r, hx * 0.98, hy * 0.98))
    pts = []
    for cx, cy, a0 in ((hx - r, hy - r, 0.0), (-hx + r, hy - r, 90.0),
                       (-hx + r, -hy + r, 180.0), (hx - r, -hy + r, 270.0)):
        for k in range(seg + 1):
            a = math.radians(a0 + 90.0 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _cha(m, lo, hi):
    return max(lo, min(hi, m))


def _ribbon(pts, side, width, thick, mat, name, chamfer=0.0, smooth=False):
    """Flat strap / rubber flap swept along a 3D path with a chosen width axis."""
    pts = [Vector(p) for p in pts]
    side = Vector(side).normalized()
    hw, ht = width * 0.5, thick * 0.5
    c = _cha(chamfer, 0.0, min(hw, ht) * 0.85)
    if c > 1e-6:
        sec2 = [(hw, -ht + c), (hw, ht - c), (hw - c, ht),
                (-hw + c, ht), (-hw, ht - c), (-hw, -ht + c),
                (-hw + c, -ht), (hw - c, -ht)]
    else:
        sec2 = [(hw, -ht), (hw, ht), (-hw, ht), (-hw, -ht)]
    sections = []
    for i, p in enumerate(pts):
        if i == 0:
            tang = pts[1] - pts[0]
        elif i == len(pts) - 1:
            tang = pts[-1] - pts[-2]
        else:
            tang = pts[i + 1] - pts[i - 1]
        if tang.length < 1e-8:
            continue
        tang.normalize()
        sa = side - tang * side.dot(tang)
        if sa.length < 1e-6:
            sa = Vector((1, 0, 0)) - tang * tang.x
        sa.normalize()
        nrm = tang.cross(sa)
        if nrm.length < 1e-6:
            nrm = Vector((0, 0, 1))
        nrm.normalize()
        sections.append([p + sa * u + nrm * v for u, v in sec2])
    return loft(sections, mat, name, smooth_sides=smooth, cap_ends=True)


def _fender_blade(FA, R, th0, th1, half_w, thick, sag, mat, name,
                  n_arc=32, n_w=11, end_taper=0.0):
    """Curved, transversely contoured shell segment around the front axle."""
    cx, cz = FA.x, FA.z
    hw = half_w

    def rmid(y):
        return R - sag * (y / hw) ** 2

    bm = bmesh.new()
    O = [[None] * n_w for _ in range(n_arc)]
    I = [[None] * n_w for _ in range(n_arc)]
    for i in range(n_arc):
        u = i / (n_arc - 1)
        th = th0 + (th1 - th0) * u
        er = Vector((math.cos(th), 0.0, math.sin(th)))
        wf = 1.0
        if end_taper > 0.0:
            e = min(u, 1.0 - u) / 0.10
            wf = 1.0 - end_taper * (1.0 - _cha(e, 0.0, 1.0))
        for j in range(n_w):
            v = -1.0 + 2.0 * j / (n_w - 1)
            y = hw * wf * v
            rm = rmid(y)
            base = Vector((cx, 0.0, cz)) + er * rm + _Y * y
            O[i][j] = bm.verts.new(base + er * (thick * 0.5))
            I[i][j] = bm.verts.new(base - er * (thick * 0.5))

    for i in range(n_arc - 1):
        for j in range(n_w - 1):
            f1 = bm.faces.new((O[i][j], O[i + 1][j], O[i + 1][j + 1], O[i][j + 1]))
            f2 = bm.faces.new((I[i][j], I[i][j + 1], I[i + 1][j + 1], I[i + 1][j]))
            f1.smooth = True
            f2.smooth = True
        for j in (0, n_w - 1):
            if j == 0:
                f = bm.faces.new((O[i][0], I[i][0], I[i + 1][0], O[i + 1][0]))
            else:
                f = bm.faces.new((O[i][-1], O[i + 1][-1], I[i + 1][-1], I[i][-1]))
            f.smooth = False
    for j in range(n_w - 1):
        f0 = bm.faces.new((O[0][j], O[0][j + 1], I[0][j + 1], I[0][j]))
        f1 = bm.faces.new((O[-1][j], I[-1][j], I[-1][j + 1], O[-1][j + 1]))
        f0.smooth = False
        f1.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    link(ob)
    ob.data.materials.append(mat)
    return ob


# ---------------------------------------------------------------------------
def build(M, G):
    BB = G['BB']
    DT_F = G['DT_F']
    V = G['V'].normalized()
    ST_TOP = G['ST_TOP']
    CROWN_C = G['CROWN_C']
    FA = G['FA']
    U = G['U'].normalized()

    out = {}

    # 1 and 2. bottle cage and lock holder: see parts/carriers.py
    from . import carriers
    carriers.build(M, G)

    # =====================================================================
    # 3. Short clip-on front crown mudguard deflector
    # =====================================================================
    R_fen = 0.364                                   # 16 mm clear above the 0.348 tyre
    WHEEL_R = G.get('WHEEL_R', 0.348)
    th_crown = math.atan2(CROWN_C.z - FA.z, CROWN_C.x - FA.x)
    # start cleanly aft of the crown block, sweep rearward toward down tube
    th0 = th_crown + math.radians(11.0)
    th1 = th0 + 0.160 / R_fen                      # 160 mm arc length
    _fender_blade(FA, R_fen, th0, th1, 0.023, 0.0025, 0.0020,
                  M['MATTE'], 'front_mudguard', n_arc=44, n_w=13,
                  end_taper=0.10)

    # rolled edge lips along both lateral edges of the plastic blade
    for sy, tag in ((-1.0, 'R'), (1.0, 'L')):
        edge_pts = []
        n_e = 40
        for i in range(n_e):
            u = i / (n_e - 1)
            th = th0 + (th1 - th0) * u
            e = min(u, 1.0 - u) / 0.10
            wf = 1.0 - 0.10 * (1.0 - _cha(e, 0.0, 1.0))
            y = sy * 0.0222 * wf
            rm = R_fen - 0.0020 * (y / 0.023) ** 2
            er = Vector((math.cos(th), 0.0, math.sin(th)))
            edge_pts.append(Vector((FA.x, 0.0, FA.z)) + er * rm + _Y * y)
        tube(edge_pts, 0.0020, M['MATTE'], f'front_mudguard_lip_{tag}',
             bevel_res=5, spline='POLY')

    # clamp saddle hugging the top-rear of the fender blade
    th_a = th0 + 0.045
    R_cl, hw_cl, sag_cl = R_fen + 0.0025, 0.021, 0.0020
    _fender_blade(FA, R_cl, th_a - 0.036, th_a + 0.036,
                  hw_cl, 0.0042, sag_cl, M['BLACK'],
                  'front_mudguard_clamp', n_arc=14, n_w=9)

    # clamp ears + two silver side bolts (washers, hex heads, dark sockets)
    era = Vector((math.cos(th_a), 0.0, math.sin(th_a)))
    eta = Vector((-math.sin(th_a), 0.0, math.cos(th_a)))
    rot_ear = Matrix((era, _Y, eta)).transposed().to_euler()
    r_ear = R_cl - sag_cl * (0.0200 / hw_cl) ** 2
    p_ear = Vector((FA.x, 0.0, FA.z)) + era * r_ear
    for sy, tag in ((-1.0, 'R'), (1.0, 'L')):
        box(p_ear + _Y * (sy * 0.0212), (0.010, 0.0055, 0.014),
            M['BLACK'], f'front_mudguard_clamp_ear_{tag}', rot=rot_ear)
        cyl(p_ear + _Y * (sy * 0.0232), p_ear + _Y * (sy * 0.0246),
            0.0048, M['ZINC'], f'front_mudguard_side_washer_{tag}', seg=18)
        cyl(p_ear + _Y * (sy * 0.0244), p_ear + _Y * (sy * 0.0278),
            0.0035, M['STEEL'], f'front_mudguard_side_bolt_{tag}', seg=6,
            smooth_shade=False)
        cyl(p_ear + _Y * (sy * 0.0277), p_ear + _Y * (sy * 0.02805),
            0.0017, M['BLACK'], f'front_mudguard_side_socket_{tag}', seg=6,
            smooth_shade=False)

    # slim chamfered crown rear mounting plate
    N_cr = Vector((U.z, 0.0, -U.x)).normalized()    # crown forward-up axis
    plate_c = CROWN_C - N_cr * 0.016 - U * 0.006
    plate_loop = _rrect_loop(0.0040, 0.0110, 0.0018, seg=2)
    plate_secs = []
    for yy, sc in ((-0.0140, 0.90), (-0.0132, 0.99),
                   (0.0132, 0.99), (0.0140, 0.90)):
        plate_secs.append([plate_c + N_cr * (u * sc) + _Y * yy + U * (w * sc)
                           for u, w in plate_loop])
    loft(plate_secs, M['BLACK'], 'front_mudguard_crown_plate',
         smooth_sides=True, cap_ends=True)

    # slim L-bracket from rear of the crown plate down to the fender clamp
    p_fen = FA + era * (R_cl + 0.0021)
    p0 = plate_c - N_cr * 0.005 - U * 0.006
    p_elbow = p0 + Vector((-0.024, 0.0, 0.0))        # horizontal rear arm
    _ribbon([p0, p_elbow, p_fen], _Y, 0.013, 0.0030, M['BLACK'],
            'front_mudguard_l_bracket', chamfer=0.0008, smooth=False)
    # small silver pivot pin through the L-bracket elbow
    cyl(p_elbow - _Y * 0.0085, p_elbow + _Y * 0.0085,
        0.0026, M['STEEL'], 'front_mudguard_bracket_pivot', seg=16)

    out['fender_span'] = (th0, th1)
    out['fender_clearance'] = R_fen - WHEEL_R
    out['fender_width'] = 0.046

    return out


# ---------------------------------------------------------------------------
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = make_materials()
    G = bike_geo()
    build(M, G)

    # minimal ghost main triangle & fork crown for context
    GHOST = make_mat('accessories_ghost', (0.58, 0.64, 0.74), 0.0, 0.55,
                     alpha=0.14)
    BB, V, U = G['BB'], G['V'], G['U']
    DT_F, ST_TOP = G['DT_F'], G['ST_TOP']
    CROWN_C = G['CROWN_C']
    TT_R = BB + V * 0.470
    TT_F = CROWN_C + U * 0.132
    cyl(BB, DT_F, 0.0215, GHOST, 'ghost_down_tube', r2=0.0245, seg=24)
    cyl(BB, ST_TOP, 0.0165, GHOST, 'ghost_seat_tube', seg=24)
    cyl(TT_R, TT_F, 0.0165, GHOST, 'ghost_top_tube', r2=0.0185, seg=24)
    cyl(CROWN_C - U * 0.018, CROWN_C + U * 0.020, 0.021, GHOST,
        'ghost_fork_crown', seg=24)
    box(CROWN_C - U * 0.004, (0.030, 0.088, 0.024), GHOST,
        'ghost_fork_crown_block', rot=(0, math.radians(-17.5), 0))

    solo_render(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             'out', 'accessories.png'),
                cam_loc=(0.55, -1.25, 0.56),
                target=(0.14, 0.0, 0.48),
                lens=60, samples=32)
