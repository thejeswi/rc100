"""FISCHER R.E.Med memory foam saddle, MTB version (EAN 4008153856778, 28 x 14 x 8 cm).
Profile measured off the maker's side view, plan and tail off its front and rear views, position off photo 06.
Saddle space in mm: X forward from the tail, Y left, Z up from the rail centre line."""
import bpy, bmesh, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .common import make_mat, cyl, box, loft

L = 280.0
S_ = [0, .0125, .025, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85, .9, .95, .975, 1]
TOP = [52, 58, 64, 68.6, 74, 74.5, 73, 71, 68.6, 66, 63, 60.8, 59.9, 59.2, 57.8, 56, 54, 53, 53, 52, 49.3, 43.8, 39, 29]
BOT = [46, 43, 42, 40, 33, 23, 13, 5, 1.5, 3.5, 8, 12.5, 16, 18, 20.5, 21, 19.5, 18, 16, 12.5, 11.5, 15, 20, 26]
WID = [36, 43, 48, 54.5, 62, 67, 69.5, 70, 69, 65, 58, 49.5, 42, 36, 31.5, 28.5, 26.5, 25, 24.3, 23.8, 22.5, 19, 15.5, 7]
SLOT = (.355, .755)


def pchip(X, Y):
    h = [b - a for a, b in zip(X, X[1:])]; d = [(b - a) / k for a, b, k in zip(Y, Y[1:], h)]
    m = [d[0]] + [0 if p * q <= 0 else 2 * p * q / (p + q) for p, q in zip(d, d[1:])] + [d[-1]]
    def f(x):
        x = min(max(x, X[0]), X[-1]); i = max(0, min(len(h) - 1, sum(1 for v in X[1:-1] if v <= x))); t = (x - X[i]) / h[i]
        return ((1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return f


top, bot, wid = pchip(S_, TOP), pchip(S_, BOT), pchip(S_, WID)
crest = pchip([0, .1, .35, .6, .74, .84, 1], [.50, .52, .54, .55, .45, .05, .02])          # where the pad is highest, share of the half width
dip = pchip([0, .05, .12, .3, .45, .7, .78, .86, 1], [5, 6.5, 8, 8, 4, 2.5, 1.5, 0, 0])     # valley between the two sides
thick = pchip([0, .0125, .025, .045, .09, .2, .85, .9, .95, .975, 1], [3.5, 13, 19, 20, 15, 13, 13, 17, 26, 17, 2.5])
sm = lambda t: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, t)))


def slot(s):
    t = (s - SLOT[0]) / (SLOT[1] - SLOT[0])
    if t <= 0 or t >= 1: return 0.0
    w = 13.5 * (1 - t) + 5.0 * t
    if t < .16: w *= math.sqrt(1 - ((.16 - t) / .16) ** 2)
    if t > .93: w *= math.sqrt(max(0, 1 - ((t - .93) / .07) ** 2))
    return w


NI, NO, NL = 9, 12, 5
def section(s):
    """Half section, centre (or slot edge) to the bottom edge: [(y, z)]."""
    h, b, w, c0 = top(s), bot(s), wid(s), slot(s); yc = max(crest(s) * w, c0 + .5); zm = b + .36 * (h - b); out = []
    for i in range(NI):
        y = c0 + (yc - c0) * i / NI; out.append((y, h - dip(s) * (.5 + .5 * math.cos(math.pi * y / yc))))
    for i in range(NO + 1):
        a = math.pi / 2 * i / NO; e = 2 / 1.95; out.append((yc + (w - yc) * math.sin(a) ** e, zm + (h - zm) * max(0, math.cos(a)) ** e))
    for i in range(1, NL + 1):
        t = i / NL; out.append((w * (1 - .055 * t * t), zm + (b - zm) * t))
    return out


def stations():
    s = set([0, .004, .009, .016, .025, .036, .05, .067, .085] + [.1 + .025 * i for i in range(35)] + [.965, .98, .99, 1])
    for e, d in ((SLOT[0], 1), (SLOT[1], -1)):
        s = {v for v in s if abs(v - e) > .012 * (1 if d > 0 else 1.6)} | {e + d * k for k in (0, .0008, .003, .0065, .0115)} | {e - d * .009}
    return sorted(round(v, 5) for v in s if 0 <= v <= 1)


def build(M, G, x_tail, z_rail):
    W = lambda p: Vector((x_tail + p[0] * .001, p[1] * .001, z_rail + p[2] * .001))
    edge = [(L * (SLOT[0] + (SLOT[1] - SLOT[0]) * i / 80), slot(SLOT[0] + (SLOT[1] - SLOT[0]) * i / 80)) for i in range(81)]
    ST = stations(); skin, under = [], []
    for s in ST:
        sec = section(s); n = len(sec); f = max(0, 1 - s / .22) ** 2; a, b = [], []
        for i, (y, z) in enumerate(sec):
            p, q = sec[max(i - 1, 0)], sec[min(i + 1, n - 1)]; ty, tz = q[0] - p[0], q[1] - p[1]; k = math.hypot(ty, tz) or 1
            ny, nz = tz / k, -ty / k                                             # inward
            if i == 0: ny, nz = 0, -1
            th = thick(s) + (3.2 - thick(s)) * sm((i - NI) / (n - 1 - NI)); th = min(th, .92 * max(1, z - bot(s) + 3.2)) if i > NI else th
            x = L * s + 11 * math.exp(-(y / 21) ** 2) * f
            d = min(math.hypot(L * s - ex, y - ey) for ex, ey in edge); r = 6.0
            a.append((x, y, z - (3.2 * (1 - d / r) ** 2 if d < r else 0)))
            b.append((x, max(y + ny * th, slot(s) if i == 0 else 0), z + nz * th))
        skin.append(a); under.append(b)
    for row in under:                                   # no folds where the padding is thicker than the bend
        for i in range(1, len(row)): row[i] = (row[i][0], max(row[i][1], row[i - 1][1] + 1e-3), row[i][2])
    bm = bmesh.new(); bu = bmesh.new()
    for sy in (-1, 1):
        # wound by hand: the web page hides back faces, and automatic normals guess wrong on open sheets
        up = lambda q: bm.faces.new(q[::-1] if sy > 0 else q)
        rev = lambda q: up(q[::-1])
        A = [[bm.verts.new(W((x, sy * y, z))) for x, y, z in r] for r in skin]; B = [[bu.verts.new(W((x, sy * y, z))) for x, y, z in r] for r in under]
        AB = [[bm.verts.new(W((x, sy * y, z))) for x, y, z in (r[0], r[-1])] for r in under]
        for i in range(len(ST) - 1):
            for j in range(len(A[0]) - 1):
                q = (B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]); bu.faces.new(q if sy > 0 else q[::-1])
                up((A[i][j], A[i][j + 1], A[i + 1][j + 1], A[i + 1][j]))
            up((A[i][-1], AB[i][1], AB[i + 1][1], A[i + 1][-1]))      # rolled lower edge
            if skin[i][0][1] > 0 or skin[i + 1][0][1] > 0: rev((A[i][0], AB[i][0], AB[i + 1][0], A[i + 1][0]))   # slot wall
        for row, r2, put in ((A[0], under[0], rev), (A[-1], under[-1], up)):
            e = [bm.verts.new(W((x, sy * y, z))) for x, y, z in r2]
            for j in range(len(row) - 1): put((row[j], row[j + 1], e[j + 1], e[j]))
    def done(b, name, mat):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-6)
        for f in b.faces: f.smooth = True
        me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        me.materials.append(mat); return ob
    cover = done(bm, 'saddle_cover', M['MATTE'])
    shell = done(bu, 'saddle_shell', M['BLACK'])

    # ---- drape things onto the cover
    tree = BVHTree.FromPolygons([v.co for v in cover.data.vertices], [p.vertices[:] for p in cover.data.polygons])
    def hit(p, d, lift=.00022):
        d = Vector(d).normalized(); h = tree.ray_cast(p - d * .15, d)
        return None if h[0] is None else (h[0] + (h[1] if h[1].dot(d) < 0 else -h[1]) * lift, h[1] if h[1].dot(d) < 0 else -h[1])
    def mesh(name, V, F, mat):
        me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(mat); return ob
    PRINT = make_mat('saddle_print', (.86, .87, .88), 0.0, .55)
    def text(body, at, ray, xd, width, name, shear=0.0, bold=0.0):
        """Print `body`, `width` mm wide, centred where a ray through `at` meets the cover; xd = reading direction."""
        cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = 1; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.shear = shear; cu.offset = bold; cu.resolution_u = 3
        o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
        V = [v.co.copy() for v in me.vertices]; F = [p.vertices[:] for p in me.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(o)
        x0, x1 = min(v.x for v in V), max(v.x for v in V); k = width * .001 / (x1 - x0); h = hit(W(at), ray); n = h[1]
        X = Vector(xd); X = (X - n * X.dot(n)).normalized(); Y = n.cross(X); out = []
        for v in V:
            p = h[0] + X * ((v.x - (x0 + x1) / 2) * k) + Y * (v.y * k); g = hit(p, -n); out.append(g[0] if g else p)
        ob = mesh(name, out, F, PRINT)
        if sum(p.normal.dot(n) for p in ob.data.polygons) < 0: ob.data.flip_normals()
    DN = (0, 0, -1)
    for sy in (-1, 1):
        text('FISCHER', (208, sy * 60, 40), (0, -sy, 0), (-sy, 0, 0), 32, 'saddle_print_fischer', .18, .02)
        text('COMFORTZONE', (36, sy * 23, 90), DN, (-sy, 0, 0), 23, 'saddle_print_comfort')
    text('DECOMPRESSIONZONE', (62, 3.5, 90), DN, (1, 0, 0), 38, 'saddle_print_decomp', 0, .012)
    text('with memory foam', (56, -2.2, 90), DN, (1, 0, 0), 26, 'saddle_print_decomp2')
    text('DYNAMICZONE', (236, 1.5, 90), DN, (1, 0, 0), 28, 'saddle_print_dynamic')
    text('medi.FOAM', (-30, 0, 57), (1, 0, 0), (0, -1, 0), 28, 'saddle_print_medifoam', 0, .02)

    # ---- raised link texture: patches in plan (x, |y|) or side view (x, z)
    V, F = [], []
    def link(pt, ray, u, v):
        ring = []
        for k in (1, .62):
            for a, b in ((-2.1, -.5), (-1.1, -1.35), (1.3, -1.35), (2.1, .5), (1.1, 1.35), (-1.3, 1.35)):
                h = hit(pt + u * (a * k * .001) + v * (b * k * .001), ray, .00025)
                if h is None: return
                ring.append(h[0])
        i = len(V); V.extend(ring); n = hit(pt, ray)[1]
        for j in range(6):
            q = (i + j, i + (j + 1) % 6, i + 6 + (j + 1) % 6, i + 6 + j); a, b, c = (V[t] for t in q[:3]); F.append(q if (b - a).cross(c - b).dot(n) > 0 else q[::-1])
    def inside(P, x, y):
        c = False
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: c = not c
        return c
    plan = [[(26, 32), (50, 32), (60, 57), (40, 57), (31, 48)], [(56, 31), (80, 26), (96, 40), (92, 52), (67, 58)], [(87, 25), (95, 23), (110, 33), (103, 41)], [(99, 22), (108, 20.5), (118, 28), (113, 33)]]
    nose = [[(219, 5), (238, 5), (238, 15), (226, 17), (219, 13)], [(242, 4), (252, 4), (252, 14), (242, 15)], [(256, 3.5), (264, 3.5), (264, 10), (256, 12)]]
    side = [[(182, 21), (193, 33), (233, 34), (236, 17), (222, 16)]]
    for sy in (-1, 1):
        for P in plan + nose:
            for r in range(26):
                for c in range(60):
                    x, y = 20 + c * 5.0 + (r % 2) * 2.5, 2.5 + r * 3.2
                    if inside(P, x, y): link(W((x, sy * y, 90)), DN, Vector((1, 0, 0)), Vector((0, 1, 0)))
        for P in side:
            for r in range(8):
                for c in range(14):
                    x, z = 178 + c * 5.0 + (r % 2) * 2.5, 15 + r * 3.2
                    if inside(P, x, z): link(W((x, sy * 60, z)), (0, -sy, 0), Vector((1, 0, 0)), Vector((0, 0, 1)))
    tx = mesh('saddle_texture', V, F, M['RUBBER'])
    for p in tx.data.polygons: p.use_smooth = True

    # ---- creases in the cover: thin dark lines (side view x, z)
    from .saddle_post import _swept_tube
    for sy in (-1, 1):
        for P in ([(15, 60), (19, 50), (24, 38), (31, 29.5), (45, 24.5), (99, 5.5)], [(114, 47), (122, 51), (150, 51), (180, 49.5), (206, 48.5)], [(163, 21), (178, 30), (193, 38)]):
            pts = []
            for (x0, z0), (x1, z1) in zip(P, P[1:]):
                n = max(2, int(math.hypot(x1 - x0, z1 - z0) / 4))
                for i in range(n):
                    h = hit(W((x0 + (x1 - x0) * i / n, sy * 80, z0 + (z1 - z0) * i / n)), (0, -sy, 0), .00002)
                    if h: pts.append(h[0])
            _swept_tube(pts, .00032, M['BLACK'], 'saddle_seam', seg=5)

    # ---- black 7 mm rails: rear cups -> flat, 44 mm apart -> up into the nose
    def fillet(P, r=11):
        P = [Vector(p) for p in P]; out = [P[0]]
        for a, b, c in zip(P, P[1:], P[2:]):
            u, v = b + (a - b).normalized() * r, b + (c - b).normalized() * r
            out += [u * (1 - t) ** 2 + b * 2 * t * (1 - t) + v * t * t for t in (i / 6 for i in range(7))]
        return out + [P[-1]]
    for sy in (-1, 1):
        _swept_tube([W((x, sy * y, z)) for x, y, z in fillet([(36, 36, 38), (97, 22, 0), (174, 22, 0), (218, 12.5, 20), (246, 9, 31)])], .0035, M['BLACK'], 'saddle_rail', seg=12)
        ax = Vector((-.25, 0, -1)).normalized(); c = W((36, sy * 36, 40))
        cyl(c - ax * .021, c, .0150, M['BLACK'], 'tail_cup', seg=28); cyl(c - ax * .001, c + ax * .008, .0122, M['BLACK'], 'tail_cup_step', seg=28)
        cyl(c + ax * .0078, c + ax * .0086, .0085, M['MATTE'], 'tail_cup_plug', seg=20)
    box(W((246, 0, 33)), (.022, .030, .014), M['BLACK'], 'nose_rail_pocket', bevel=.003)
    # clamp scale printed on the drive side rail
    v, f = [], []
    for i in range(19):
        x, h = 118 + 2 * i, (2.0 if i % 5 == 0 else 1.1); k = len(v)
        for a, b in ((-.16, -h), (.16, -h), (.16, .4), (-.16, .4)): v.append(W((x + a, -22 - math.sqrt(3.5 ** 2 - b * b) - .12, b)))
        f.append((k, k + 1, k + 2, k + 3))
    mesh('saddle_print_scale', v, f, PRINT)
    return cover
