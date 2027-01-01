"""One parametric gravel bike, built from the maker's size table (bikes.py).

    blender -b --factory-startup -P gravel.py -- <bike id> <out dir> [--pictures]

Writes <out dir>/raw.glb (one node per piece and material, named piece|zone|material|piece as the app's scene.ts reads them)
and <out dir>/geo.json (key points for the camera views). Axes: x forward, y left (drive side is -y), z up, metres, ground at z = 0.
Sizes that no maker publishes (tube sections, lever and saddle shapes) are estimates from photos.
"""
import json, math, os, sys
import bmesh, bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bikes import BIKES

args = sys.argv[sys.argv.index('--') + 1:]
BID, OUT, PICS = args[0], args[1], '--pictures' in args
B = BIKES[BID]; G = {k: (v if k in ('ha', 'sa') else v / 1000) for k, v in B['geo'].items()}
Y = V((0, 1, 0)); PI = math.pi
sin, cos, rad = math.sin, math.cos, math.radians

# ---------------------------------------------------------------- key points
RIM = .311; TYRE = B['tyre'] / 1000; R = RIM + TYRE
HA, SA = rad(G['ha']), rad(G['sa'])
U, N, S = V((-cos(HA), 0, sin(HA))), V((sin(HA), 0, cos(HA))), V((-cos(SA), 0, sin(SA)))   # up the steerer, forward of it, up the seat tube
BB = V((0, 0, R - G['bbdrop']))
RA = V((-math.sqrt(G['cs'] ** 2 - G['bbdrop'] ** 2), 0, R)); FA = V((RA.x + G['wb'], 0, R))
STACK = V((G['reach'], 0, BB.z + G['stack']))
if 'fork' in G:   # the listed stack includes a shock unit between frame and stem: place the head tube from the fork instead
    HB = FA + U * (G['fork'] + .008) - N * G['rake']; HT = HB + U * G['ht']
else:
    HT = STACK; HB = HT - U * G['ht']
A2C, RAKE = (HB - FA).dot(U), -(HB - FA).dot(N)
assert .385 < A2C < .425 and .040 < RAKE < .060, (BID, 'fork does not fit the size table', A2C, RAKE)
ST = BB + S * G['st']; TTR = BB + S * (G['st'] - .036); TTF = HT - U * .034; DTF = HB + U * .042
SSJ = BB + S * (G['st'] - .036 - B['ss_drop'] / 1000)
BOOT = max(0, (STACK - HT).dot(U)); SC = HT + U * (BOOT + .034)      # stem clamp centre above 14 mm of spacers
sa_ = PI / 2 - HA - rad(6); BC = SC + V((cos(sa_), 0, sin(sa_))) * (B['stem'] / 1000)
SAD = BB + S * .722                                                   # saddle top for a size M rider, estimate
YR, YF = .0475, .0385                                                 # rotor planes

# ---------------------------------------------------------------- materials
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
C = B['colour']
MATS = dict(z_frame=(C['frame'], .15, .36), z_fork=(C['fork'], .15, .36), z_decal=(C['decal'], 0, .45), z_tyre_side=(C['tyre_side'], 0, .8),
            z_tyre_tread=('#1a1a1b', 0, .9), z_rim=('#1e1f22', .5, .36), z_tape=(C['tape'], 0, .85), z_saddle=(C['saddle'], 0, .75),
            black=('#1c1d1f', .3, .42), plastic=('#17181a', 0, .6), dark=('#3c3e42', .8, .36), anod=('#26282b', .75, .32), steel=('#c4c8cd', 1, .25),
            grey=('#8b8f95', .8, .34), chain_a=('#62666b', .85, .36), chain_b=('#505459', .85, .4), cog=('#7d8085' if B['maker'] == 'sram' else '#4a4c50', .9, .36), rotor=('#a5a9ae', .95, .3), rubber=('#1d1e20', 0, .82))

# ---------------------------------------------------------------- mesh buffers: (piece, material) -> verts, faces
BUF = {}
def add(p, m, vs, fs):
    v, f = BUF.setdefault((p, m), ([], [])); o = len(v)
    v.extend(tuple(q) for q in vs); f.extend(tuple(i + o for i in q) for q in fs)
def loft(p, m, rings, closed=False, cap=True):
    n, k = len(rings[0]), len(rings); vs = [q for r in rings for q in r]; fs = []
    for i in range(k if closed else k - 1):
        a, b = i * n, ((i + 1) % k) * n
        fs += [(a + j, a + (j + 1) % n, b + (j + 1) % n, b + j) for j in range(n)]
    if cap and not closed: fs += [tuple(range(n))[::-1], tuple((k - 1) * n + j for j in range(n))]
    add(p, m, vs, fs)
def smooth(pts, n=6):
    """Catmull-Rom through points of any length (extra numbers are carried along)."""
    P = [list(q) for q in pts]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; out.append([.5 * (2 * q + (r - p_) * t + (2 * p_ - 5 * q + 4 * r - s) * t * t + (-p_ + 3 * q - 3 * r + s) * t ** 3) for p_, q, r, s in zip(a, b, c, d)])
    return out + [P[-1]]
def sweep(p, m, pts, seg=16, pw=1.0, cap=True):
    """Tube through (x, y, z, lateral half width, other half width); pw < 1 makes the section squarer."""
    P = [V(q[:3]) for q in pts]; rings = []
    for i, q in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        ref = Y if abs(t.y) < .9 else V((0, 0, 1)); h = t.cross(ref).normalized(); w = h.cross(t)
        a, b = pts[i][3], pts[i][4] if len(pts[i]) > 4 else pts[i][3]
        rings.append([q + w * (a * math.copysign(abs(cos(x)) ** pw, cos(x))) + h * (b * math.copysign(abs(sin(x)) ** pw, sin(x))) for x in (2 * PI * j / seg for j in range(seg))])
    loft(p, m, rings, cap=cap)
def cyl(p, m, a, b, r, r2=None, seg=20): sweep(p, m, [(*a, r), (*b, r if r2 is None else r2)], seg)
def annulus(p, m, c, ro, ri, y0, y1, seg=48):
    f = lambda r, y: [V((c.x + r * cos(x), y, c.z + r * sin(x))) for x in (2 * PI * j / seg for j in range(seg))]
    loft(p, m, [f(ro, y0), f(ro, y1), f(ri, y1), f(ri, y0)], closed=True)
def band(p, m, outer, inner, y0, y1):
    """Flat ring between two outlines of the same length, in x and z."""
    f = lambda L, y: [V((x, y, z)) for x, z in L]
    loft(p, m, [f(outer, y0), f(outer, y1), f(inner, y1), f(inner, y0)], closed=True)
def plate(p, m, poly, y0, y1): loft(p, m, [[V((x, y0, z)) for x, z in poly], [V((x, y1, z)) for x, z in poly]])
def box(p, m, c, size, ry=0, r=.18):
    """Rounded block, turned by ry round y."""
    x, y, z = (q / 2 for q in size); rot = Matrix.Rotation(ry, 3, 'Y'); rings = []
    for yy, k in ((-y, 1 - r), (-y * (1 - r), 1), (y * (1 - r), 1), (y, 1 - r)):
        rings.append([V(c) + rot @ V((x * k * math.copysign(abs(cos(a)) ** .35, cos(a)), yy, z * k * math.copysign(abs(sin(a)) ** .35, sin(a)))) for a in (2 * PI * j / 16 for j in range(16))])
    loft(p, m, rings)
def bolt(p, c, n, r=.0036, h=.003, m='dark'): n = V(n).normalized(); cyl(p, m, V(c) - n * .003, V(c) + n * h, r, seg=8)
def text(p, m, s, size, place, extrude=.0005, bold=.0011):
    """Letters as mesh; place(x, y, z) puts every vertex on the part's surface.
    They are cut into pieces of at most 6 mm first: a long stroke with corners only at its ends would go straight through a round tube."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = extrude; cu.offset = bold; cu.align_x = cu.align_y = 'CENTER'; cu.resolution_u = 3
    ob = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(ob); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new(); bm.from_mesh(me)
    while True:
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        long = [e for e in bm.edges if e.calc_length() > .006]
        if not long: break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
    bm.to_mesh(me); bm.free()
    add(p, m, [place(*v.co) for v in me.vertices], [tuple(f.vertices) for f in me.polygons]); bpy.data.objects.remove(ob)
def toothed(c, r, n, ph, tip=.0034, root=.0036, k=6):
    out = []
    for i in range(n):
        for a, d in ((-.5, -root), (-.26, -root), (-.10, tip), (.10, tip), (.26, -root), (.499, -root))[:k]:
            t = ph + 2 * PI * (i + .5 + a) / n; out.append((c.x + (r + d) * cos(t), c.z + (r + d) * sin(t)))
    return out
circle = lambda c, r, n, a0=0: [(c.x + r * cos(a0 + 2 * PI * i / n), c.z + r * sin(a0 + 2 * PI * i / n)) for i in range(n)]
at = lambda c, x=0, y=0, z=0: V((c.x + x, y, c.z + z))
pitch = lambda t: .00635 / sin(PI / t)

# ---------------------------------------------------------------- frame
def tube_pts(a, b, sec): return [(*(a + (b - a) * f), w / 2, h / 2) for f, w, h in sec]
DT = [(0, .045, .046), (.12, .050, .050), (.35, .050, .052), (.6, .048, .050), (.85, .045, .047), (1, .042, .044)]; DT = [(f, w * B['dt'], h * B['dt']) for f, w, h in DT]
sweep('frame', 'z_frame', [(*(HB + U * (G['ht'] * f)), r) for f, r in ((0, .0290), (.25, .0268), (.6, .0245), (.9, .0238), (1, .0245))], 24)
sweep('frame', 'z_frame', tube_pts(BB, DTF, DT), 24, .82)
sweep('frame', 'z_frame', tube_pts(TTR, TTF, [(0, .029, .027), (.3, .032, .028), (.7, .036, .031), (1, .038, .036)]), 20, .88)
sweep('frame', 'z_frame', tube_pts(BB, ST, [(0, .037, .037), (.4, .034, .034), (.8, .0325, .0325), (1, .0325, .0325)]), 20)
cyl('frame', 'z_frame', at(BB, y=-.0365), at(BB, y=.0365), .0245, seg=28)
def stay(a, b, prof, sg):   # prof: along, y, half widths, vertical offset
    return [(*(a + (b - a) * f + V((0, sg * y, z))), w, h) for f, y, w, h, z in prof]
for sg in (-1, 1):
    ss = [(-.03, .004, .009, .013, .004), (.02, .011, .0092, .0125, 0), (.07, .0235, .0088, .012, 0), (.15, .0335, .0082, .0115, 0), (.35, .040, .008, .0108, 0), (.6, .049, .0075, .010, 0), (.85, .065, .0068, .0095, 0), (1, .0745, .0055, .011, 0)]
    sweep('frame', 'z_frame', smooth(stay(SSJ, RA, ss, sg), 3), 14)
    d = -B['cs_drop'] / 1000 if sg < 0 else 0
    cs = [(-.02, .022, .010, .013, 0), (.06, .0335, .0075, .0165, d * .45), (.17, .0365, .0062, .017, d), (.32, .041, .0072, .0148, d * .95), (.55, .051, .0078, .0125, d * .55), (.8, .066, .007, .011, d * .12), (1, .0745, .0055, .0115, 0)]
    CS = smooth(stay(BB, RA, cs, sg), 4); sweep('frame', 'z_frame', CS, 14, .9)
    if sg < 0: sweep('frame', 'plastic', [(q[0], q[1] - q[3] - .0006, q[2] + .002, .0011, q[4] * .52) for q in CS[7:19]], 8)   # slim guard on the outside of the stay
    plate('frame', 'z_frame', [(RA.x + .0175 * cos(a) + .002, RA.z + .0215 * sin(a) - .001) for a in (2 * PI * i / 22 for i in range(22))], sg * .0745 - .0045, sg * .0745 + .0045)
dtd = (DTF - BB).normalized(); dtl = (DTF - BB).length; dtu = V((-dtd.z, 0, dtd.x)); dtu = dtu if dtu.z > 0 else -dtu
def dt_sec(f):
    f = max(0, min(1, f)); k = max(i for i in range(len(DT) - 1) if DT[i][0] <= f); a, b = DT[k], DT[k + 1]; u = (f - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
for f, s in ((.30, 1), (.30 + .064 / dtl, 1), (.30 + .128 / dtl, 1), (.36, -1), (.36 + .064 / dtl, -1)): bolt('frame', BB + dtd * (dtl * f) + dtu * (s * dt_sec(f)[1] / 2), dtu * s)
stn = V((S.z, 0, -S.x))
for q in (.205, .269): bolt('frame', BB + S * q + stn * .0168, stn)
ttd = (TTF - TTR).normalized(); ttu = V((-ttd.z, 0, ttd.x))
for q in (.055, .119): bolt('frame', TTF - ttd * q + ttu * .0155, ttu)
if B.get('swat'):   # storage door on the down tube
    sweep('frame', 'plastic', [(*(BB + dtd * (dtl * f) + dtu * (dt_sec(f)[1] / 2 - .0015)), .0168, .003) for f in (.20, .22, .35, .50, .52)], 16, .6)
def on_dt(side, f0, size):
    ax = dtd if side < 0 else -dtd
    def place(x, y, z):
        f = f0 + (x if side < 0 else -x) / dtl; w, h = dt_sec(f); k = min(.97, abs(y) / (h / 2))
        return BB + dtd * (dtl * f) + dtu * y + V((0, side * (w / 2 * (1 - k ** 2.44) ** .41 + .0012 + z), 0))
    return place
for sg in (-1, 1): text('frame', 'z_decal', B['decal'], B['decal_size'] / 1000, on_dt(sg, .56, 0))
# seat clamp
if not B.get('clean'):
    sweep('collar', 'anod', [(*(ST - S * .014), .0192), (*(ST - S * .001), .0192)], 24); bolt('collar', ST - S * .0075 - stn * .021, -stn, .0042, .006)
else: sweep('collar', 'plastic', [(*(ST - S * .003), .0168), (*(ST + S * .003), .0160)], 24)
cyl('axle_r', 'anod', at(RA, y=-.087), at(RA, y=-.079), .0088); cyl('axle_r', 'black', at(RA, y=-.08), at(RA, y=.083), .006, seg=12); cyl('axle_r', 'anod', at(RA, y=.079), at(RA, y=.0845), .0078)
cyl('axle_f', 'anod', at(FA, y=-.066), at(FA, y=-.058), .0088); cyl('axle_f', 'black', at(FA, y=-.06), at(FA, y=.062), .006, seg=12); cyl('axle_f', 'anod', at(FA, y=.0575), at(FA, y=.0635), .0078)

# ---------------------------------------------------------------- fork, headset, bottom bracket
CR = HB - U * .013
rings = []
for y, rx, rz, dz in ((-.0525, .012, .010, -.012), (-.049, .019, .018, -.009), (-.040, .0235, .0205, -.004), (-.018, .027, .019, .002), (0, .0285, .0185, .003), (.018, .027, .019, .002), (.040, .0235, .0205, -.004), (.049, .019, .018, -.009), (.0525, .012, .010, -.012)):
    rings.append([V((CR.x + rx * cos(a), y, CR.z - .004 + dz + rz * sin(a))) for a in (2 * PI * i / 20 for i in range(20))])
loft('fork', 'z_fork', rings)
Lf = (CR - FA).dot(U); LEG = {}
for sg in (-1, 1):
    pr = [(.03, .0405, .0100, .0235, .05), (.2, .0420, .0098, .0235, .24), (.45, .0450, .0092, .0210, .50), (.7, .0485, .0082, .0172, .74), (.9, .0510, .0072, .0135, .91), (1, .0520, .0058, .0125, 1)]
    LEG[sg] = smooth([(*(CR - U * (Lf * f) + N * (RAKE * k) + V((0, sg * y, 0))), w, h) for f, y, w, h, k in pr], 4)
    sweep('fork', 'z_fork', LEG[sg], 18, .9)
    plate('fork', 'z_fork', [(FA.x + .0155 * cos(a), FA.z + .0185 * sin(a)) for a in (2 * PI * i / 20 for i in range(20))], sg * .0525 - .0045, sg * .0525 + .0045)
    for i in (7, 10, 13): q = LEG[sg][i]; bolt('fork', (q[0], q[1] + sg * q[3], q[2]), (0, sg, 0), .0046, .0028)
cyl('headset', 'anod', HB - U * .011, HB, .0262, .0292, 24); cyl('headset', 'anod', HT, HT + U * .005, .0245, .0225, 24)
if BOOT > .01: sweep('headset', 'rubber', [(*(HT + U * (BOOT * f + .004)), r) for f, r in ((0, .0238), (.25, .0246), (.6, .0236), (1, .0212))], 24)   # shock unit under its boot
cyl('headset', 'black', HT + U * (BOOT + .004), SC - U * .0205, .0188, seg=24)
for sg in (-1, 1): cyl('bb', 'dark', at(BB, y=sg * .036), at(BB, y=sg * .046), .0222, .0205, 28)

# ---------------------------------------------------------------- wheels and tyres
ta = TYRE / 2; tc = RIM + ta - .001; SEG = 112
for w, ax in (('f', FA), ('r', RA)):
    P = 'tyre_' + w; lug = .0019
    rev = lambda prof, seg=SEG: [[V((ax.x + r * cos(a), y, ax.z + r * sin(a))) for r, y in prof] for a in (2 * PI * i / seg for i in range(seg))]
    side = [(tc + ta * cos(rad(x)), ta * sin(rad(x))) for x in (52, 66, 80, 94, 110, 128, 146)]
    for sg in (1, -1): loft(P, 'z_tyre_side', rev([(r, sg * y) for r, y in side] + [(r - .0012, sg * (y - .0014)) for r, y in side[::-1]], 96), closed=True)
    tr = [(tc + (ta - .0016) * cos(rad(x)), (ta - .0004) * sin(rad(x))) for x in (-56, -44, -32, -20, -8, 8, 20, 32, 44, 56)]
    base = rev(tr + [(r - .004, y * .96) for r, y in tr[::-1]], 96); loft(P, 'z_tyre_tread', base, closed=True)
    for j, x in enumerate((-46, -30, -14, 0, 14, 30, 46)):   # rows of small lugs, every other row shifted by half a step
        n = 92 if abs(x) < 20 else 70; du, dv = (.0050, 5.0) if abs(x) < 20 else (.0062, 5.6)
        for i in range(n):
            a = 2 * PI * (i + (j % 2) / 2) / n; q = []
            for rr, k in ((tc + ta - .0032, 1), (tc + ta - .0004, .78)):
                for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    b, e = a + s1 * k * du / 2 / R, rad(x + s2 * k * dv); rho = tc + (rr - tc) * cos(e); q.append(V((ax.x + rho * cos(b), (rr - tc) * sin(e), ax.z + rho * sin(b))))
            add(P, 'z_tyre_tread', q, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    P = 'wheel_' + w; rp = [(RIM + .0035, .0122), (RIM + .0038, .0145), (RIM - .004, .0150), (RIM - .014, .0128), (RIM - .0225, .0068), (RIM - .0245, 0)]
    loft(P, 'z_rim', rev(rp + [(r, -y) for r, y in rp[-2::-1]] + [(RIM - .004, -.0105), (RIM - .008, 0), (RIM - .004, .0105)], 96), closed=True)
    fl = (-.034, .034) if w == 'f' else (-.0205, .034); hy = .049 if w == 'f' else .070
    sweep(P, 'black', [(ax.x, y, ax.z, r) for y, r in ((-hy, .0095), (-hy + .006, .0125), (fl[0] - .003, .0145), (fl[0], .0155), (fl[0] + .010, .0125), (0, .0118), (fl[1] - .010, .0125), (fl[1], .0155), (fl[1] + .004, .0150), (hy - .006, .0125), (hy, .0095))], 24)
    for y in fl: annulus(P, 'black', ax, .0265, .012, y - .0014, y + .0014, 28)
    for i in range(24):   # two-cross lacing
        s = i % 2; a = 2 * PI * i / 24; cross = (1 if (i // 2) % 2 else -1) * rad(62)
        p0 = V((ax.x + .0238 * cos(a + cross), fl[s] + (.0016 if (i // 2) % 2 else -.0016), ax.z + .0238 * sin(a + cross))); p1 = V((ax.x + (RIM - .022) * cos(a), (-.0022, .0022)[s], ax.z + (RIM - .022) * sin(a)))
        cyl(P, 'dark', p0, p1, .00095, seg=5); cyl(P, 'grey', p1 - (p1 - p0).normalized() * .011, p1, .0019, seg=6)
    P = 'rotor_' + w; yr = YF if w == 'f' else YR
    wave = lambda r, amp, n, ph=0: [(ax.x + (r + amp * cos(n * a + ph)) * cos(a), ax.z + (r + amp * cos(n * a + ph)) * sin(a)) for a in (2 * PI * i / 144 for i in range(144))]
    band(P, 'rotor', wave(.0793, .0007, 24), wave(.0655, .0011, 24, 1.2), yr - .0009, yr + .0009)
    for i in range(6):
        a = 2 * PI * i / 6; q = [(.021, a - .30), (.045, a - .02), (.0668, a + .16), (.0668, a + .27), (.045, a + .15), (.021, a + .06)]
        plate(P, 'dark', [(ax.x + r * cos(t), ax.z + r * sin(t)) for r, t in q], yr - .0008, yr + .0008)
    annulus(P, 'dark', ax, .0235, .0125, yr - .003, yr + .003, 28)
    for i in range(24):
        for r, o in ((.0692, 0), (.0752, .5)): t = 2 * PI * (i + o) / 24; c = V((ax.x + r * cos(t), 0, ax.z + r * sin(t))); cyl(P, 'plastic', V((c.x, yr - .00105, c.z)), V((c.x, yr + .00105, c.z)), .0017, seg=6)

# ---------------------------------------------------------------- brakes (flat mount, left side)
def caliper(P, c, ax, yr, out):
    e = (at(c) - at(ax)).normalized(); ang = math.atan2(e.x, e.z)
    box(P, 'black', V((c.x, yr + .0125, c.z)), (.052, .020, .030), ang, .3); box(P, 'black', V((c.x, yr - .0115, c.z)), (.044, .016, .027), ang, .3)
    box(P, 'anod', V((c.x + e.x * .0125, yr, c.z + e.z * .0125)), (.034, .030, .010), ang, .3)
    for s in (-.017, .017): t = V((e.z, 0, -e.x)); bolt(P, V((c.x, yr + .0225, c.z)) + t * s, (0, 1, 0), .0038, .003, 'steel')
    for s in (-1, 1): box(P, 'steel', V((c.x - e.x * .010, yr + s * .0032, c.z - e.z * .010)), (.024, .0022, .016), ang)
q = LEG[1][16]; cf = V((q[0] - .026, 0, q[2] + .006)); caliper('brake_f', cf, FA, YF, 1)
box('brake_f', 'black', (cf.x + .013, YF + .013, cf.z - .002), (.018, .016, .058), rad(90) - HA)
cr = BB.lerp(RA, .80) + V((0, 0, .034)); caliper('brake_r', cr, RA, YR, 1)
box('brake_r', 'black', (cr.x, YR + .0125, cr.z - .017), (.066, .013, .010), -math.atan2(RA.z - BB.z, BB.x - RA.x))

# ---------------------------------------------------------------- stem, bar, tape, levers, hoses
stemd = (BC - SC).normalized()
cyl('stem', 'anod', SC - U * .0205, SC + U * .0195, .0202, seg=28); cyl('stem', 'black', SC + U * .0195, SC + U * .0235, .0186, .0165, 28); bolt('stem', SC + U * .0235, U, .0042, .001)
sweep('stem', 'anod', [(*(SC + (BC - SC) * f), w, h) for f, w, h in ((.05, .0165, .0172), (.3, .0158, .0158), (.65, .0165, .0150), (.95, .0195, .0165))], 20, .85)
cyl('stem', 'anod', at(BC, y=-.0215), at(BC, y=.0215), .0205, seg=28)
for sy in (-.0135, .0135):
    for sz in (-1, 1): bolt('stem', BC + stemd * .0165 + U * (sz * .0135) + V((0, sy, 0)), stemd, .0030, .0045)
for z in (-.010, .010): bolt('stem', SC + U * z - N * .016 + V((0, -.0125, 0)), (0, -1, 0), .003, .007)
hw = B['bar'] / 2000
HALF = [(0, 0, 0), (0, .05, 0), (0, .10, 0), (.0005, hw - .055, 0), (.008, hw - .030, -.0005), (.024, hw - .012, -.0015), (.045, hw - .003, -.004), (.062, hw + .001, -.011), (.0715, hw + .004, -.026), (.0725, hw + .008, -.047), (.065, hw + .013, -.071), (.050, hw + .018, -.092), (.028, hw + .022, -.108), (.002, hw + .025, -.1165), (-.028, hw + .027, -.120)]
half = smooth(HALF, 6); BAR = {s: [BC + V((x, s * y, z)) for x, y, z in half] for s in (1, -1)}
for s in (1, -1): sweep('bar', 'black', [(*q, .0159 if abs(q.y) < .045 else .0159 - .004 * min(1, (abs(q.y) - .045) / .02)) for q in BAR[s]], 18)
def resample(pts, step):
    L = [0]
    for a, b in zip(pts, pts[1:]): L.append(L[-1] + (b - a).length)
    n = int(L[-1] / step); out = []; k = 0
    for i in range(n + 1):
        d = L[-1] * i / n
        while L[k + 1] < d - 1e-9: k += 1
        out.append(pts[k].lerp(pts[k + 1], (d - L[k]) / (L[k + 1] - L[k])))
    return out
for s in (1, -1):
    tp = resample([q for q in BAR[s] if abs(q.y) > .066], .0052)
    sweep('tape', 'z_tape', [(*q, .0141 + (.0002, .0013, .0011, .0008)[i % 4]) for i, q in enumerate(tp)], 14)   # wrapped turns, a step about every 21 mm
    e = tp[-1]; d = (e - tp[-2]).normalized(); cyl('bar', 'plastic', e - d * .001, e + d * .003, .0146, .0125, 16)
    A = BC + V((.047, s * (hw - .002), -.003)); P = 'levers'
    hood = [(-.008, .001, .0158, .0165), (.018, .007, .0170, .0185), (.046, .012, .0166, .0195), (.069, .019, .0160, .0215), (.086, .033, .0150, .0210), (.095, .050, .0132, .0168), (.0985, .062, .0098, .0117), (.0993, .0690, .0045, .0055)]
    sweep(P, 'rubber', smooth([(*(A + V((x, s * x * .03, z))), w, h) for x, z, w, h in hood], 4), 20, .86)
    blade = [(.0890, .040, .0060, .0110, 0), (.1010, .030, .0074, .0135, 0), (.1070, .008, .0070, .0135, .001), (.1070, -.018, .0060, .0125, .003), (.1040, -.042, .0052, .0112, .006), (.1005, -.063, .0046, .0098, .010), (.0995, -.077, .0040, .0080, .013), (.1015, -.087, .0026, .0045, .0145)]
    sweep(P, 'anod' if B['maker'] == 'shimano' else 'black', smooth([(*(A + V((x, s * o, z))), w, h) for x, z, w, h, o in blade], 4), 14)
    pad = [(.082, .012, .0050, .0085, 0), (.0885, -.008, .0048, .0110, .001), (.0870, -.030, .0040, .0110, .004), (.0825, -.050, .0030, .0075, .007)]
    sweep(P, 'plastic', smooth([(*(A + V((x, s * o, z))), w, h) for x, z, w, h, o in pad], 4), 12)
    # hoses: into the frame beside the head tube, or through the headset cover on bikes with hidden cables
    if B.get('clean'): line = [BC + V((-.002, s * .062, -.015)), BC + V((-.010, s * .036, -.021)), SC - U * .010 + N * .024 + V((0, s * .012, 0)), HT + U * .010 + N * .010 + V((0, s * .006, 0))]
    elif s < 0: line = [BC + V((.002, -.070, -.015)), BC + V((.032, -.066, -.028)), BC + V((.050, -.054, -.070)), HT - U * .055 + N * .052 + V((0, -.044, 0)), BB + dtd * (dtl - .060) + V((.004, -.034, .030)), BB + dtd * (dtl - .115) + V((0, -.020, .006))]
    else: line = [BC + V((.002, .070, -.015)), BC + V((.034, .068, -.028)), BC + V((.054, .062, -.078)), HB + U * .035 + N * .055 + V((0, .056, 0)), CR + N * .030 - U * .012 + V((0, .056, 0)), CR + N * .004 - U * .045 + V((0, .047, 0))]
    sweep('hoses', 'plastic', smooth([(*q, .0026) for q in line], 8), 8)
    if s < 0 or len(B['rings']) == 2:   # shift cable beside it
        off = V((0, -s * .007, -.004)); sweep('hoses', 'plastic', smooth([(*(q + off * (1 if 0 < i < len(line) - 1 else .5)), .0022) for i, q in enumerate(line if s < 0 or B.get('clean') else [*line[:3], HT - U * .055 + N * .052 + V((0, .044, 0)), BB + dtd * (dtl - .060) + V((.004, .034, .030)), BB + dtd * (dtl - .115) + V((0, .020, .006))])], 8), 8)

# ---------------------------------------------------------------- seatpost, saddle
CL = SAD - S * .047; fore = V((1, 0, 0))
sweep('post', 'black', [(*(ST - S * .06), .0136, .0136), (*(CL - S * .012), .0136, .0118 if B.get('dpost') else .0136)], 24, .9)
box('post', 'anod', CL + V((-.006, 0, -.004)), (.036, .036, .016), 0, .3); box('post', 'anod', CL + V((-.006, 0, .0085)), (.034, .050, .006), 0, .3)
for x in (-.020, .009): cyl('post', 'steel', CL + V((x, 0, -.013)), CL + V((x, 0, .013)), .0026, seg=8)
SL = .236; X0 = SAD.x - .130; ZT = SAD.z
prof = smooth([(0, .030, .0035, .020), (.05, .056, .0080, .031), (.12, .0690, .0088, .035), (.22, .0725, .0062, .034), (.34, .0655, .0018, .029), (.46, .0500, -.0008, .024), (.58, .0365, 0, .019), (.70, .0280, .0010, .016), (.82, .0228, .0004, .014), (.92, .0192, -.0028, .012), (.98, .0145, -.0072, .009), (1, .0070, -.0105, .006)], 3)
rings = []
for u, w, zt, e in prof:
    top = [-1 + 2 * k / 16 for k in range(17)]; gm = max(0, min(1, (u - .10) / .12)) * max(0, min(1, (.86 - u) / .12)); x = X0 + u * SL
    ring = [V((x, w * k, ZT + zt - e * abs(k) ** 2.5 - .0055 * gm * math.exp(-(w * k / .0085) ** 2))) for k in top]
    rings.append(ring + [V((x, w * .88 * k, ZT + zt - e * .93 * abs(k) ** 2.2 - .013 + .006 * abs(k))) for k in top[-2:0:-2]])
loft('saddle', 'z_saddle', rings)
for sg in (-1, 1):
    rail = [(X0 + SL * .09, .030, ZT - .024), (X0 + SL * .17, .028, ZT - .034), (X0 + SL * .28, .0225, CL.z + .0045), (X0 + SL * .62, .0220, CL.z + .0045), (X0 + SL * .74, .0180, ZT - .034), (X0 + SL * .90, .0085, ZT - .014)]
    sweep('saddle', 'dark', smooth([(x, sg * y, z, .0035) for x, y, z in rail], 5), 10)

# ---------------------------------------------------------------- crank, rings, chain, gears
rs = [pitch(t) for t in B['rings']]; big = rs[0]; two = len(rs) == 2; yf = -.0500 if two else -.0470
cogs = B['cogs']; pt = {10: .00395, 11: .00374, 12: .00350}[len(cogs)]; y0 = -.0655; sel = 2; yr_ = y0 + sel * pt; rc = pitch(cogs[sel])
rg = pitch(11); rt = pitch(11 if B['maker'] == 'shimano' else 13)
GP = RA + V((.022, 0, -.088)); cg = B['cage'] / 1000; ca_ = rad(B['cage_deg']); TP = GP + V((sin(ca_) * cg, 0, -cos(ca_) * cg))
def chain_path(cs):
    T = []
    for i in range(4):
        a, b = cs[i], cs[(i + 1) % 4]; dx, dz = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dz)
        nu = math.atan2(dz, dx) - math.acos(max(-1, min(1, -(b[3] * b[2] - a[3] * a[2]) / d))); n = (cos(nu), sin(nu))
        T.append(((a[0] + a[3] * a[2] * n[0], a[1] + a[3] * a[2] * n[1]), (b[0] + b[3] * b[2] * n[0], b[1] + b[3] * b[2] * n[1])))
    pts = []
    for i in range(4):
        p, q = T[i]; b = cs[(i + 1) % 4]; nx = T[(i + 1) % 4][0]; k = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / .002))
        pts += [(p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k) for j in range(k)]
        a0, a1 = math.atan2(q[1] - b[1], q[0] - b[0]), math.atan2(nx[1] - b[1], nx[0] - b[0])
        while (a1 - a0) * b[3] < 0: a1 += b[3] * 2 * PI
        k = max(2, int(abs(a1 - a0) * b[2] / .002)); pts += [(b[0] + b[2] * cos(a0 + (a1 - a0) * j / k), b[1] + b[2] * sin(a0 + (a1 - a0) * j / k)) for j in range(k)]
    return pts
path = [V((x, 0, z)) for x, z in chain_path([(0, BB.z, big, 1), (RA.x, RA.z, rc, 1), (GP.x, GP.z, rg, -1), (TP.x, TP.z, rt, 1)])]
ln = sum((b - a).length for a, b in zip(path, path[1:] + path[:1])); links = 2 * round(ln / .0127 / 2)
rol = resample(path + path[:1], ln / links * .99999)[:links]
for q in rol: q.y = yf + (yr_ - yf) * max(0, min(1, q.x / RA.x))
def phase(c, r):   # put a gap between two teeth under a roller that lies on this gear
    q = min(rol, key=lambda p: abs(math.hypot(p.x - c.x, p.z - c.z) - r)); return math.atan2(q.z - c.z, q.x - c.x)
for i, a in enumerate(rol):
    b = rol[(i + 1) % links]; mid = (a + b) / 2; t = (b - a).normalized(); n = t.cross(Y).normalized(); hd = (b - a).length / 2; outer = i % 2 == 0; off, m = (.0024, 'chain_a') if outer else (.0016, 'chain_b')
    prof_ = [(-hd - .0040, 0), (-hd - .0022, .0037), (-hd + .0018, .0037), (0, .0027), (hd - .0018, .0037), (hd + .0022, .0037), (hd + .0040, 0), (hd + .0022, -.0037), (hd - .0018, -.0037), (0, -.0027), (-hd + .0018, -.0037), (-hd - .0022, -.0037)]
    for s in (-1, 1): loft('chain', m, [[mid + t * u + n * v + Y * (s * off + k) for u, v in prof_] for k in (-.0005, .0005)])
    cyl('chain', 'chain_b', a - Y * .0022, a + Y * .0022, .0038, seg=8)
for k, t in enumerate(B['rings']):
    r = rs[k]; y = yf if k == 0 else yf + .0068; wide = .0195 if k == 0 else .011
    band('rings', 'anod', toothed(BB, r, t, phase(BB, big) if k == 0 else .05), [(BB.x + (r - wide) * cos(a), BB.z + (r - wide) * sin(a)) for a in ((phase(BB, big) if k == 0 else .05) + 2 * PI * (i / 6 + 0) / t for i in range(t * 6))], y - .0010, y + .0010)
CA = rad(-14)                                        # right arm points forward, a little down
arms = [rad(a) + CA for a in ((38, 118, 204, 302) if B['maker'] == 'shimano' else (30, 100, 160, 212, 270, 330))]; sg_ = .29 if B['maker'] == 'shimano' else .17
star = []
for i in range(120):   # broad uneven arms that run into the ring
    a = 2 * PI * i / 120; k = max(math.exp(-((a - q + PI) % (2 * PI) - PI) ** 2 / sg_ ** 2 / 1.1) for q in arms); star.append((BB.x + (.027 + (big - .0165 - .027) * k ** .8) * cos(a), BB.z + (.027 + (big - .0165 - .027) * k ** .8) * sin(a)))
plate('crank', 'black', star, yf - .0085, yf - .0012)
for q in arms: bolt('rings', at(BB, .055 * cos(q), yf - .0085, .055 * sin(q)), (0, -1, 0), .0042, .0008, 'grey')
CRK = B['crank'] / 1000
for s in (-1, 1):
    a = CA if s < 0 else CA + PI; d = V((cos(a), 0, sin(a))); up = V((-sin(a), 0, cos(a)))
    pr = [(-.021, .008, .0045), (-.015, .0175, .0062), (0, .0228, .0070), (.022, .0212, .0070), (.05, .0168, .0066), (.085, .0142, .0062), (.125, .0136, .0060), (CRK - .012, .0158, .0062), (CRK + .004, .0150, .0060), (CRK + .013, .0085, .0045)]
    rings = []
    for u, h, th in (q for q in smooth(pr, 3)):
        c = BB + d * u + V((0, s * (.0635 + .008 * max(0, u) / CRK), 0)); rings.append([c + up * (h * math.copysign(abs(cos(x)) ** .55, cos(x))) + Y * (th * math.copysign(abs(sin(x)) ** .55, sin(x))) for x in (2 * PI * j / 18 for j in range(18))])
    loft('crank', 'black', rings)
    e = BB + d * CRK; annulus('crank', 'grey', e, .0088, .0066, s * .0715 - .0066, s * .0715 + .0066, 20)
    cyl('crank', 'black', at(BB, y=s * .046), at(BB, y=s * .060), .0185, .0215, 28); cyl('crank', 'dark', at(BB, y=s * .068), at(BB, y=s * .0715), .0125, .0115, 24)
for i, t in enumerate(cogs):
    r = pitch(t); y = y0 + i * pt; band('cassette', 'cog', toothed(RA, r, t, phase(RA, rc) if i == sel else i * .3), circle(RA, max(.0165, r - (.0125 if t < 24 else .0165)), t * 6, (phase(RA, rc) if i == sel else i * .3)), y - .0009, y + .0009)
    if t >= 21:
        for k in range(6): a = 2 * PI * k / 6 + i * .12; w = .13; plate('cassette', 'dark', [(RA.x + q * cos(x), RA.z + q * sin(x)) for q, x in ((.017, a - .3), (r - .0155, a - w * .6), (r - .0155, a + w * .6), (.017, a + .3))], y - .0007, y + .0007)
cyl('cassette', 'dark', at(RA, y=y0 - .003), at(RA, y=y0 + pt * (len(cogs) - 1)), .0172, seg=24)
# rear derailleur: hanger, upper knuckle, broad angled body, lower knuckle, long smooth cage
H = RA + V((-.007, 0, -.029)); PK = RA + V((-.008, 0, -.092)); lk = 'grey' if B['maker'] == 'shimano' else 'dark'
plate('rd', 'dark', [(RA.x - .012, RA.z - .010), (RA.x + .010, RA.z - .012), (H.x + .010, H.z + .004), (H.x + .008, H.z - .009), (H.x - .004, H.z - .013), (H.x - .013, H.z - .006), (H.x - .013, H.z + .008)], -.0835, -.0775)
cyl('rd', 'black', at(H, y=-.083), at(H, y=-.101), .0128, .0118, 24); bolt('rd', at(H, y=-.101), (0, -1, 0), .0058, .0012, 'steel')
bd = [(*at(H, .002, -.0925, .004), .0085, .0115), (*at(H, -.009, -.0945, -.018), .0095, .0160), (*at(H, -.013, -.0940, -.040), .0098, .0180), (*at(PK, 0, -.0890, .004), .0100, .0170)]
sweep('rd', 'black', smooth(bd, 5), 18, .72)
sweep('rd', lk, smooth([(q[0], q[1] - .0085, q[2], .0024, q[4] * .60) for q in bd], 5), 14, .7)       # pale outer link
cyl('rd', 'black', at(PK, y=yr_ - .008), at(PK, y=-.1000), .0205, .0188, 30); cyl('rd', 'dark', at(PK, y=-.1000), at(PK, y=-.1022), .0150, .0135, 26)
def hull(pts):
    P = sorted(set((round(x, 6), round(z, 6)) for x, z in pts)); out = []
    for Q in (P, P[::-1]):
        h = []
        for q in Q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
            h.append(q)
        out += h[:-1]
    return out
def cage(y, w, m):   # wide round the knuckle and guide pulley, slim down to the lower pulley
    plate('rd', m, hull(circle(PK, w, 20) + circle(GP, w, 20)), y - .0008, y + .0008)
    mid = GP.lerp(TP, .45); plate('rd', m, hull(circle(PK.lerp(GP, .55), w * .95, 16) + circle(mid, w * .72, 16)), y - .0007, y + .0007); plate('rd', m, hull(circle(mid, w * .72, 16) + circle(TP, w * 1.05, 20)), y - .0008, y + .0008)
cage(yr_ - .0068, .0135, 'black'); cage(yr_ + .0062, .0125, 'dark')
for c, r, t in ((GP, rg, 11), (TP, rt, 11 if B['maker'] == 'shimano' else 13)):
    band('rd', 'plastic', toothed(c, r, t, phase(c, r), .0028, .0034), circle(c, .0085, t * 6, phase(c, r)), yr_ - .0014, yr_ + .0014); cyl('rd', 'steel', at(c, y=yr_ - .0085), at(c, y=yr_ + .0072), .0042, seg=12)
sweep('hoses', 'plastic', smooth([(*at(RA, .060, -.071, -.030), .0024), (*at(RA, .020, -.083, -.034), .0024), (*at(RA, -.022, -.094, -.022), .0024), (*at(H, -.038, -.098, -.004), .0024), (*at(H, -.030, -.099, -.026), .0024), (*at(H, -.006, -.097, -.024), .0024)], 6), 8)
if two:   # front derailleur: arm from the seat tube, body, cage over the big ring
    f0 = BB + S * (big + .050); cyl('fd', 'black', f0 + S * -.009, f0 + S * .009, .0182, seg=28)
    ar = lambda a, r: at(BB, r * cos(rad(a)), 0, r * sin(rad(a)))
    top = ar(112, big + .020); sweep('fd', 'black', smooth([(*(f0 + V((-.002, -.016, 0))), .010, .010), (*(f0 + V((.001, -.030, -.004))), .0095, .0115), (*(V((f0.x * .4 + top.x * .6, -.041, (f0.z + top.z) / 2))), .0070, .011), (*(V((top.x, -.050, top.z))), .0045, .008)], 4), 14, .75)
    sweep('fd', 'grey', smooth([(*(f0 + V((.002, -.0405, -.002))), .0022, .0065), (*(V((top.x + .004, -.0535, top.z + .010))), .0020, .0055)], 3), 10, .8)
    for y, m, r0, r1, a0, a1 in ((yf - .0070, 'dark', .0045, .0235, 78, 152), (yf + .0075, 'dark', .0010, .0215, 84, 148)):
        n = 22; o, i_ = [], []
        for k in range(n + 1): u = k / n; a = a0 + (a1 - a0) * u; h = (r1 - r0) * (1 - .62 * max(0, u - .35) / .65) * min(1, .55 + u * 3); i_.append(ar(a, big + r0)); o.append(ar(a, big + r0 + h))
        plate('fd', m, [(q.x, q.z) for q in o + i_[::-1]], y - .0008, y + .0008)
    e1, e2 = ar(148, big + .0085), ar(100, big + .0225)
    for e in (e1, e2): cyl('fd', 'dark', V((e.x, yf - .0075, e.z)), V((e.x, yf + .008, e.z)), .0022, seg=8)

# ---------------------------------------------------------------- write
for ob in list(bpy.data.objects): bpy.data.objects.remove(ob)
mats = {}
for k, (h, met, ro) in MATS.items():
    m = mats[k] = bpy.data.materials.new(k); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(h), 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = ro
tris = 0; lo, hi = V((9, 9, 9)), V((-9, -9, -9))
for (p, m), (vs, fs) in BUF.items():
    zone = {'z_tyre_side': 'tyre', 'z_tyre_tread': '-'}.get(m, m[2:] if m.startswith('z_') else '-'); name = f'{p}|{zone}|{m}|{p}'; me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); me.update()
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for q in me.polygons: q.use_smooth = True
    me.set_sharp_from_angle(angle=rad(38)); me.materials.append(mats[m]); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.calc_loop_triangles(); tris += len(me.loop_triangles)
    for v in vs: lo = V(map(min, lo, v)); hi = V(map(max, hi, v))
assert abs(lo.z) < .003, ('tyres must stand on the ground', lo.z)
assert abs((FA - RA).length - G['wb']) < 1e-4 and abs((RA - BB).length - G['cs']) < 1e-4
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/raw.glb', export_format='GLB', export_texcoords=False, export_animations=False)
yup = lambda q: [round(q.x, 4), round(q.z, 4), round(-q.y, 4)]
json.dump(dict(bike=BID, tris=tris, a2c=round(A2C, 4), rake=round(RAKE, 4), min=yup(lo), max=yup(hi), points={k: yup(v) for k, v in dict(bb=BB, ra=RA, fa=FA, ht=HT, bar=BC, saddle=SAD, stem=SC).items()}, pieces=sorted({p for p, _ in BUF})), open(f'{OUT}/geo.json', 'w'))
print('BUILT', BID, 'triangles', tris, 'pieces', len({p for p, _ in BUF}), 'fork', round(A2C, 3), 'rake', round(RAKE, 3))

if PICS:
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.93, .94, .95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75; sc.world = w
    for loc, e, s in (((1.5, -3, 3), 120, 2.5), ((-2.5, -2, 2.2), 60, 2), ((0, 3, 2.5), 50, 3)):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (V((0, 0, .5)) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
    pl = bpy.data.meshes.new('floor'); pl.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); fm = bpy.data.materials.new('floor'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.82, .83, .84, 1); pl.materials.append(fm); sc.collection.objects.link(bpy.data.objects.new('floor', pl))
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; mx = (RA.x + FA.x) / 2
    cam.type = 'ORTHO'; cam.ortho_scale = 1.9; co.location = (mx, -4, .55); co.rotation_euler = (PI / 2, 0, 0); sc.render.resolution_x, sc.render.resolution_y = 1900, 1100
    sc.render.film_transparent = True; bpy.data.objects['floor'].hide_render = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = f'{OUT}/ortho.png'; bpy.ops.render.render(write_still=True)
    sc.render.film_transparent = False; bpy.data.objects['floor'].hide_render = False; sc.render.image_settings.color_mode = 'RGB'; cam.type = 'PERSP'
    for nm, loc, tg, lens, size in (('side', (mx, -5.6, .62), (mx, 0, .50), 100, (1600, 1000)), ('angle', (1.75, -2.35, 1.05), (mx, 0, .48), 58, (1600, 1000)), ('cockpit', (BC.x + .42, -.95, BC.z + .28), (BC.x + .02, 0, BC.z - .03), 60, (1200, 900)), ('drive', (-.12, -1.25, .42), (-.19, 0, .30), 55, (1400, 900)), ('saddle', (SAD.x + .25, -.9, SAD.z + .16), (SAD.x, 0, SAD.z - .06), 62, (1200, 800))):
        co.location = loc; co.rotation_euler = (V(tg) - V(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.lens = lens; sc.render.resolution_x, sc.render.resolution_y = size; sc.render.image_settings.file_format = 'JPEG'; sc.render.filepath = f'{OUT}/{nm}.jpg'; bpy.ops.render.render(write_still=True)
