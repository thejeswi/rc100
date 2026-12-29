"""Optional parts for test fitting.  Not on the owner's bike: only export_web.py builds them.

Generic shapes at typical retail sizes, bolted to the verified eyelets.  Every
object is named fit_<module>_*, which is how export_web.py groups them.
"""
import math
from mathutils import Vector
from .common import make_mat, cyl, tube, box, loft, annulus
from .accessories import _fender_blade


def _mats():
    return {'BLK': make_mat('fit_black', (0.016, 0.016, 0.018), 0.4, 0.42),
            'BAG': make_mat('fit_bag', (0.020, 0.022, 0.026), 0.0, 0.62),
            'TRIM': make_mat('fit_trim', (0.35, 0.36, 0.38), 0.0, 0.40),
            'GRD': make_mat('fit_guard', (0.018, 0.018, 0.020), 0.0, 0.38)}


def _rrect(cx, cy, hx, hy, r, z, seg=5):
    out = []
    for x, y, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for q in range(seg + 1):
            a = math.radians(a0 + 90 * q / seg)
            out.append(Vector((cx + x + r * math.cos(a), cy + y + r * math.sin(a), z)))
    return out


def rack(M, G):
    RA, z = G['RA'], 0.728
    ss = G['SS_JOIN_L']
    x0, x1 = -0.255, -0.625
    for sy in (-1, 1):
        tube([(x0, 0, z), (x0, sy * 0.040, z), (x0 - 0.012, sy * 0.056, z), (x0 - 0.05, sy * 0.058, z),
              (x1 + 0.05, sy * 0.058, z), (x1 + 0.012, sy * 0.056, z), (x1, sy * 0.040, z), (x1, 0, z)],
             0.005, M['BLK'], 'fit_rack_rail', spline='NURBS')
        foot = Vector((RA.x + 0.006, sy * 0.0920, RA.z + 0.027))    # upper eyelet: struts clear the QR
        for xt in (-0.375, -0.455, -0.530):
            tube([foot, foot + Vector((0.002, sy * 0.004, 0.045)), (xt, sy * 0.072, z - 0.075), (xt, sy * 0.058, z)],
                 0.0045, M['BLK'], 'fit_rack_strut', spline='NURBS')
        # lower bag rail (dog-leg) keeps panniers out of the spokes
        tube([(-0.375, sy * 0.072, z - 0.070), (-0.625, sy * 0.072, z - 0.070), (x1, sy * 0.050, z)],
             0.005, M['BLK'], 'fit_rack_bagrail')
        ey = Vector((ss.x, sy * 0.020, ss.z)).lerp(Vector((RA.x, sy * G['DROP_Y'], RA.z)), 0.17)
        ey.y += sy * 0.0125
        tube([(x0 - 0.02, sy * 0.058, z), (x0 + 0.035, sy * 0.062, z - 0.010), ey + Vector((0, sy * 0.003, 0.012)), ey],
             0.0035, M['BLK'], 'fit_rack_arm', spline='NURBS')
        for p in (ey, foot):
            cyl(p - Vector((0, sy * 0.004, 0)), p + Vector((0, sy * 0.005, 0)), 0.0045, M['TRIM'], 'fit_rack_bolt', seg=6)
    for x in (-0.33, -0.42, -0.51):
        cyl((x, -0.058, z), (x, 0.058, z), 0.0035, M['BLK'], 'fit_rack_slat')


def panniers(M, G):
    """20 L roll-top pair: 32 wide x 40 high x 16 deep (cm)."""
    for sy in (-1, 1):
        cy = sy * 0.163
        rows = [(0.345, 0.110, 0.055), (0.352, 0.122, 0.068), (0.42, 0.138, 0.078), (0.58, 0.155, 0.080),
                (0.700, 0.160, 0.076), (0.745, 0.160, 0.050), (0.762, 0.158, 0.022), (0.772, 0.156, 0.012)]
        loft([_rrect(-0.525, cy, hx, hy, min(hx, hy) * 0.55, z) for z, hx, hy in rows],
             M['BAG'], 'fit_panniers_bag', smooth_sides=True)
        for dx in (-0.09, 0.09):
            box((-0.525 + dx, sy * 0.245, 0.60), (0.024, 0.003, 0.22), M['TRIM'], 'fit_panniers_strap', bevel=0.001)
        annulus((-0.525, sy * 0.2435, 0.50), 0.026, 0.0001, 0.002, M['TRIM'], 'fit_panniers_reflector', seg=32)


def lowrider(M, G):
    FA = G['FA']
    top, tip = G['CROWN_C'] + Vector((0, 0, -0.004)), FA
    mid = top.lerp(tip, 0.5); mid.x += 0.006
    for sy in (-1, 1):
        y = sy * 0.084
        m = Vector((mid.x, sy * 0.0655, mid.z))
        t = Vector((FA.x - 0.009, sy * 0.0720, FA.z + 0.010))
        tube([(0.455, y, 0.520), (0.715, y, 0.520), (0.735, y, 0.505), (0.725, y, 0.485), (0.640, y, 0.400),
              t + Vector((0.016, sy * 0.016, 0.034)), t + Vector((0, sy * 0.004, 0.012)), t], 0.0038, M['BLK'], 'fit_lowrider_hoop', spline='NURBS')
        tube([(0.455, y, 0.520), (0.448, y, 0.505), (0.470, y, 0.470), t + Vector((-0.012, sy * 0.014, 0.030)), t],
             0.0038, M['BLK'], 'fit_lowrider_leg', spline='NURBS')
        tube([(m.x, y, 0.520), m], 0.0038, M['BLK'], 'fit_lowrider_arm')
        for p in (m, t):
            cyl(p - Vector((0, sy * 0.004, 0)), p + Vector((0, sy * 0.005, 0)), 0.0035, M['TRIM'], 'fit_lowrider_bolt', seg=6)


def mudguards(M, G):
    """Full-length 45 mm guards with 13 mm nominal tyre gap."""
    R, d = 0.361, math.radians
    for C, th0, th1, stays, yb, eye in (
            (G['FA'], d(48), d(212), (d(196),), 0.0645, Vector((-0.009, 0, 0.010))),
            (G['RA'], d(4), d(202), (d(150), d(192)), 0.0885, Vector((-0.0065, 0, 0.014)))):
        tag = 'f' if C is G['FA'] else 'r'
        _fender_blade(C, R, th0, th1, 0.0225, 0.0016, 0.006, M['GRD'], f'fit_mudguards_blade_{tag}', n_arc=72, n_w=13)
        for th in stays:
            q = Vector((C.x + (R + 0.004) * math.cos(th), 0, C.z + (R + 0.004) * math.sin(th)))
            for sy in (-1, 1):
                p = C + eye + Vector((0, sy * yb, 0))
                tube([p, (q.x, sy * 0.026, q.z), (q.x, sy * 0.018, q.z)], 0.0017, M['TRIM'], f'fit_mudguards_stay_{tag}')


def build(G):
    M = _mats()
    for f in (rack, panniers, lowrider, mudguards):
        f(M, G)
