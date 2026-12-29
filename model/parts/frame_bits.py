"""Small RC100 frame hardware details verified against owner photos:
  * M5 bottle-cage boss pads + bolts on the down tube (upper face) and Bordo
    bracket bolts on the forward face of the seat tube
  * Welded cable stops under the top tube, down tube and chainstay
  * Vertical black DECATHLON head-badge wordmark on the +N front of the head tube

Standalone & importable Blender module (API: build(M, G)).
Coordinate system: +X forward, -Y drive side (right), +Z up. Metres.
Run standalone render:
    blender -b --factory-startup -P parts/frame_bits.py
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
# helpers
# ---------------------------------------------------------------------------
def _rot_from_axes(x_ax, y_ax, z_ax):
    return Matrix((x_ax, y_ax, z_ax)).transposed().to_euler()


def _hex_bolt(base, axis, radius, length, mat, name, socket_mat=None,
              washer=True, seg=6):
    """M5-style hex-socket bolt sitting on a surface point `base`, pointing along `axis`."""
    ax = Vector(axis).normalized()
    p = Vector(base)
    h = 0.0
    if washer:
        cyl(p, p + ax * 0.0009, radius * 1.22, mat, f'{name}_washer', seg=20)
        h = 0.0009
    cyl(p + ax * h, p + ax * (h + length), radius, mat, name, seg=seg,
        smooth_shade=False)
    # tiny dark hex-socket recess on the outer face
    cyl(p + ax * (h + length - 0.00005),
        p + ax * (h + length + 0.00018), radius * 0.48,
        socket_mat or mat, f'{name}_socket', seg=seg, smooth_shade=False)
    return h + length


def _ring_loop(center, axis, R, wire_r, mat, name, n=30, wire_seg=10):
    """Closed thin metal wire loop around a tube axis."""
    ax = Vector(axis).normalized()
    ref = _Y if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(ref).normalized()
    e2 = ax.cross(e1).normalized()
    c = Vector(center)
    pts = [c + e1 * (R * math.cos(2 * math.pi * k / n)) +
           e2 * (R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    return tube(pts, wire_r, mat, name, bevel_res=2, cyclic=True, spline='POLY')


def _text_obj(body, loc, x_ax, y_ax, z_ax, size, extrude, mat, name,
              spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu)
    link(ob)
    ob.location = loc
    ob.rotation_euler = _rot_from_axes(x_ax, y_ax, z_ax)
    ob.data.materials.append(mat)
    return ob


# --- chainstays: straight, round and tapered (photos 01-05). Left-hand values; mirror y for the drive side.
CS_F, CS_R = Vector((0.012, 0.0243, 0.2730)), Vector((-0.373, 0.0655, 0.3180))   # BB end, socket at the dropout
CS_RF, CS_RR = 0.0118, 0.0086                                                    # tube radius at those ends


def _cs_pt(x, sy=-1):
    p = CS_F.lerp(CS_R, (x - CS_F.x) / (CS_R.x - CS_F.x))
    return Vector((p.x, sy * p.y, p.z))


# ---------------------------------------------------------------------------
def build(M, G):
    BB = G['BB']
    DT_F = G['DT_F']
    ST_TOP = G['ST_TOP']
    TT_F = G['TT_F']
    TT_R = G['TT_R']
    V = G['V'].normalized()
    U = G['U'].normalized()
    N = G['N'].normalized()
    HT_TOP = G['HT_TOP']
    HT_BOT = G['HT_BOT']

    out = {}

    # =====================================================================
    # 1a. Down-tube bottle-cage boss bolts (upper face, t = 0.28, 0.52)
    # =====================================================================
    dtv = DT_F - BB
    L_dt = dtv.length
    a_dt = dtv / L_dt
    n_dt = Vector((-a_dt.z, 0.0, a_dt.x)).normalized()   # upper/inside face
    r_dt0, r_dt1 = 0.0215, 0.0245

    # match the bottle cage boss spacing in parts/carriers.py
    boss_dt = 0.064
    from .carriers import CAGE_BOLTS, LOCK_BOLTS
    dt_ts = tuple(u * .001 / L_dt for u in CAGE_BOLTS)
    boss_pad_h = 0.0015
    for k, t in enumerate(dt_ts):
        r = 0.0235 + 0.0035 * t            # box-section half height
        surf = BB + a_dt * (t * L_dt) + n_dt * r
        # small raised frame-side boss pad welded onto the down tube
        cyl(surf - n_dt * 0.00025, surf + n_dt * boss_pad_h, 0.0064,
            M['DMETAL'], f'frame_dt_boss_pad_{k}', seg=20)
        base = surf + n_dt * boss_pad_h
        _hex_bolt(base, n_dt, 0.0042, 0.0040, M['STEEL'],
                  f'frame_dt_boss_bolt_{k}', socket_mat=M['BLACK'],
                  washer=True)
    out['dt_bolt_t'] = dt_ts
    out['dt_boss_pad_h'] = boss_pad_h

    # =====================================================================
    # 1b. Seat-tube forward-face Bordo bracket bolts (t = 0.28, 0.50)
    # =====================================================================
    st_len = (ST_TOP - BB).length
    F_st = Vector((V.z, 0.0, -V.x)).normalized()          # forward perpendicular
    r_st = 0.0165
    for k, t in enumerate(u * .001 / st_len for u in LOCK_BOLTS):
        base = BB + V * (t * st_len) + F_st * (r_st + 0.0055)    # head inside the lock holder
        # short, subtle hex-socket screw sitting cleanly on the tube face
        _hex_bolt(base, F_st, 0.0042, 0.0032, M['STEEL'],
                  f'frame_st_bordo_bolt_{k}', socket_mat=M['BLACK'],
                  washer=True)
    out['st_bolt_t'] = tuple(u * .001 / st_len for u in LOCK_BOLTS)

    # =====================================================================
    # 2. Welded cable stops (refs/photos/01, 02, 08): bare wire runs between them
    # =====================================================================
    from .cables import STOPS
    for nm, (p, d, up) in STOPS(G).items():
        c, d, up = Vector(p), Vector(d).normalized(), Vector(up).normalized()
        _annulus = annulus((0, 0, 0), 0.0042, 0.0016, 0.013, M['FRAME'], f'frame_stop_{nm}', seg=24, axis='Z')
        _annulus.location = c; _annulus.rotation_mode = 'QUATERNION'; _annulus.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
        side = d.cross(up).normalized()
        box(c + up * 0.0040, (0.011, 0.0050, 0.0050), M['FRAME'], f'frame_stop_foot_{nm}', rot=_rot_from_axes(d, up.cross(d).normalized(), up))

    # =====================================================================
    # 4. Vertical DECATHLON head-badge wordmark on front of head tube
    # =====================================================================
    ht_mid = (HT_BOT + HT_TOP) * 0.5
    r_ht = 0.0225
    badge_loc = ht_mid + N * (r_ht + 0.00035)   # +N front face, mid head tube
    tx = U                                   # reading direction along head-tube axis
    tz = N                                   # outward face normal (+N)
    ty = tz.cross(tx).normalized()           # letter "up" (right-handed)
    _text_obj('DECATHLON', badge_loc, tx, ty, tz, 0.0098, 0.00022,
              M['DECAL'], 'head_badge_decathlon', spacing=1.06)
    out['head_badge'] = badge_loc.copy()

    # (seat collar + binder bolt are already built by parts/saddle_post.py)

    return out


# ---------------------------------------------------------------------------
if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = make_materials()
    G = bike_geo()
    build(M, G)

    # minimal ghost frame tubes for context
    GHOST = make_mat('frame_bits_ghost', (0.58, 0.64, 0.74), 0.0, 0.55,
                     alpha=0.14)
    BB, V, U, N = G['BB'], G['V'], G['U'], G['N']
    DT_F, ST_TOP = G['DT_F'], G['ST_TOP']
    TT_F, TT_R = G['TT_F'], G['TT_R']
    HT_TOP, HT_BOT = G['HT_TOP'], G['HT_BOT']
    cyl(HT_BOT, HT_TOP, 0.0225, GHOST, 'ghost_head_tube', seg=24)
    cyl(BB, DT_F, 0.0215, GHOST, 'ghost_down_tube', r2=0.0245, seg=24)
    cyl(BB, ST_TOP, 0.0165, GHOST, 'ghost_seat_tube', seg=24)
    cyl(TT_R, TT_F, 0.0165, GHOST, 'ghost_top_tube', r2=0.0185, seg=24)
    # drive-side chainstay ghost matching the frame curve
    cyl(_cs_pt(CS_F.x), _cs_pt(CS_R.x), CS_RF, GHOST, 'ghost_chainstay_drive', r2=CS_RR)

    solo_render(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             'out', 'frame_bits.png'),
                cam_loc=(0.35, -0.95, 0.55),
                target=(0.10, 0.0, 0.45),
                lens=55, samples=28)
