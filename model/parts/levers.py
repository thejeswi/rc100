"""microNEW L3 / R7 brake-shift levers, built as separable pieces.

Laid out in the lever's own axes, in mm:
    f : forward along the hood      s : outwards, away from the stem      u : up
Origin = bar centreline where the clamp band sits.
Sources: hood length, width and toe-in from refs/photos/09 (top view, scaled on the bar width);
hood height from 08; blade and paddle outline from 10 (product shot, about 0.27 mm/px).
Depth of the blade behind the front view is an estimate.
    blender -b --factory-startup -P parts/levers.py     # pair, same angle as photo 10
"""
import math, os, sys
import bpy
from mathutils import Vector

try:
    from .common import make_mat, make_materials, bike_geo, cyl, tube, loft, annulus, link, solo_render
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from common import make_mat, make_materials, bike_geo, cyl, tube, loft, annulus, link, solo_render

MOUNT = (0.079, 0.2045, -0.020)        # on the bar centreline, relative to the bar clamp centre
TOE, PITCH = math.radians(13), math.radians(8)

# f, centre u, half width s, half height u
HOOD = [(-3, 5, 16.0, 18.5), (8, 5.5, 17.5, 20), (22, 5, 17.5, 19.5), (38, 4.5, 16.5, 18), (52, 7, 17.2, 19.5),
        (65, 12, 19.2, 24), (77, 16.5, 20.4, 28), (88, 19.5, 20.0, 28.5), (97, 22, 17.6, 25.5), (103, 23.5, 13.5, 20), (106.5, 24.5, 7, 11)]
# f, s, u, half width, half thickness
BLADE = [(99, 0, 12, 11.5, 2.8), (103.5, 0, 2, 13.6, 3.6), (104, .3, -12, 13.0, 4.2), (101, .8, -25, 11.2, 4.4), (96.5, 2.0, -38, 8.2, 4.2),
         (92, 4.6, -52, 8.0, 3.7), (89, 8.4, -65, 8.6, 3.3), (88.5, 12.6, -79, 7.6, 3.0), (91, 15.8, -92, 6.3, 2.8), (95.5, 17.4, -103, 5.2, 2.6)]
# name plate: u, half width, f of its centre line
PLATE = [(42, 13.5, 101), (38, 17.2, 103.5), (28, 18.8, 107), (16, 17.4, 109), (6, 12.8, 109.4), (-3, 6.8, 109), (-8, 1.6, 108.4)]
PADDLE_UP = [(92, .5, -14, 5.5, 1.8), (88, 1, -26, 7.4, 2.0), (83.5, 2, -38, 7.8, 2.0), (80.5, 3.2, -47, 6.4, 1.8)]
PADDLE_LO = [(83, 4, -47, 5.5, 1.8), (78, 5.5, -56, 8.6, 2.2), (75, 8.5, -68, 10.4, 2.3), (75, 11.5, -80, 9.0, 2.1), (77, 13, -87, 6.5, 1.8)]


def _cr(st, subs=5):
    ext = [tuple(2 * a - b for a, b in zip(st[0], st[1]))] + list(st) + [tuple(2 * a - b for a, b in zip(st[-1], st[-2]))]
    out = []
    for i in range(len(st) - 1):
        p0, p1, p2, p3 = ext[i:i + 4]
        for k in range(subs):
            t = k / subs
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(st[-1])]


def _build_one(M, C, tangent, sy):
    o = C + Vector((MOUNT[0], sy * MOUNT[1], MOUNT[2]))
    f = Vector((math.cos(PITCH) * math.cos(TOE), -sy * math.sin(TOE) * math.cos(PITCH), math.sin(PITCH)))
    s = Vector((math.sin(TOE), sy * math.cos(TOE), 0)); s = (s - f * s.dot(f)).normalized()
    u = f.cross(s) * (1 if f.cross(s).z > 0 else -1)
    P = lambda a, b, c: o + (f * a + s * b + u * c) * 0.001
    D = lambda a, b, c: (f * a + s * b + u * c).normalized()
    rubber, body, steel = M['MATTE'], make_mat('lever_black', (.020, .020, .022), .15, .46), M['STEEL']
    white = make_mat('lever_print', (.85, .85, .84), 0, .6)

    def section(st, off, shear, n=28):
        a, uc, hw, hh = st; ring = []
        for q in range(n):
            t = 2 * math.pi * q / n; c, d = math.cos(t), math.sin(t)
            b = math.copysign(abs(c) ** .82, c) * (hw - off); v = math.copysign(abs(d) ** .82, d) * (hh - off)
            b *= 1 - .16 * max(0, -v / hh)                       # narrower underneath, as in the product shot
            ring.append(P(a + shear * v, b, uc + v))
        return ring

    fine = _cr(HOOD, 4)
    # plastic body: whole shape, 1.6 mm inside the rubber, bare at the front (name plate)
    loft([section(st, 1.6 if st[0] < 84 else .5, 0) for st in fine if st[0] <= 98], body, 'lever_body', smooth_sides=True)
    # rubber hood: open shell; its front edge leans forward at the top like the real brow
    rows = [st for st in fine if st[0] <= 91]
    lean = lambda a: .50 * max(0, (a - 58) / 33) ** 2
    outer = [section(st, 0, lean(st[0])) for st in rows]
    inner = [section(st, 1.3, lean(st[0])) for st in rows]
    loft(outer + inner[::-1] + [outer[0]], rubber, 'lever_hood', smooth_sides=True, cap_ends=False)

    def blade(stations, mat, name, bow=.35):
        st = _cr(stations, 6); secs = []; N = len(st)
        ends = [(0, -math.sin(a), math.cos(a)) for a in map(math.radians, (80, 50, 22))] + [(i, 0, 1) for i in range(N)] + [(N - 1, math.sin(a), math.cos(a)) for a in map(math.radians, (22, 50, 80))]
        for i, ext, k in ends:
            a, b, c, w, h = st[i]; q0, q1 = st[max(0, i - 1)], st[min(N - 1, i + 1)]
            t = Vector((q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2])).normalized()
            side = Vector((0, 1, 0)); side = (side - t * side.dot(t)).normalized(); nrm = side.cross(t)
            if nrm.x < 0: nrm.negate()                           # nrm points to the front of the lever
            ring = []
            for q in range(20):
                an = 2 * math.pi * q / 20; x = math.copysign(abs(math.cos(an)) ** .75, math.cos(an)); y = math.copysign(abs(math.sin(an)) ** .75, math.sin(an))
                p = Vector((a, b, c)) + t * (ext * w * .8) + side * (x * w * k) + nrm * (y * h * (.5 + .5 * k) - bow * h * x * x)
                ring.append(P(*p))
            secs.append(ring)
        return loft(secs, mat, name, smooth_sides=True)

    blade(BLADE, body, 'lever_blade')
    for e in (-1, 1):                                            # ears from the blade back to the pivot
        ear = [(100, e * 11.5, 2, 5.5), (91, e * 14.5, -4, 5.0), (82, e * 15.2, -9, 4.6)]
        secs = []
        for a, b, c, r in ear:
            secs.append([P(a + r * .55 * math.cos(q), b + e * 1.2 * dy, c + r * math.sin(q)) for dy, qs in ((1, range(12)), (-1, range(11, -1, -1))) for q in (2 * math.pi * k / 12 for k in qs)])
        loft(secs, body, 'lever_blade_ear', smooth_sides=False)
    cyl(P(82, -17.4, -9), P(82, 17.4, -9), .0022, steel, 'lever_pin', seg=20)
    blade(PADDLE_UP, rubber, 'lever_paddle_up', .2); blade(PADDLE_LO, rubber, 'lever_paddle_lo', .2)

    # clamp band around the bar, bolt along the hood
    t = Vector((tangent.x, sy * tangent.y, tangent.z)).normalized()
    band = annulus((0, 0, 0), .0127, .0119, .010, steel, 'lever_clamp', seg=40, axis='Z')
    band.location = o; band.rotation_mode = 'QUATERNION'; band.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(t)
    bolt = f - t * f.dot(t); bolt.normalize()
    cyl(o + bolt * .0125, o + bolt * .036, .0025, steel, 'lever_clampbolt', seg=16)
    cyl(o + bolt * .036, o + bolt * .041, .0043, steel, 'lever_clampbolt_head', seg=24)

    # shift cable port on the inner side of the head (both levers have one)
    port, d = P(68, -17, 13), D(-.18, -1, -.05)
    cyl(port, port + d * .012, .0056, body, 'lever_port', r2=.0044, seg=24)
    cyl(port + d * .012, port + d * .015, .0036, M['BLACK'], 'lever_port_tip', seg=20)

    # pointed name plate over the top of the blade
    pl = _cr(PLATE, 5)
    def plate_f(h, b):
        k = next((k for k in range(1, len(pl)) if pl[k][0] <= h), len(pl) - 1); a, c = pl[k - 1], pl[k]; q = (h - a[0]) / (c[0] - a[0])
        return a[2] + (c[2] - a[2]) * q - 5.5 * (b / 19) ** 2
    secs = []
    for h, w, _ in pl:
        xs = [w * (-1 + 2 * q / 10) for q in range(11)]
        secs.append([P(plate_f(h, b) - (.7 if abs(b) > .95 * w else 0), b, h) for b in xs] + [P(plate_f(h, b) - 3.2, b * .97, h) for b in reversed(xs)])
    loft(secs, body, 'lever_plate', smooth_sides=True)
    # print, bent onto the plate
    flip = 1 if (s.y > 0) else -1
    for txt, size, h in (('R7' if sy < 0 else 'L3', 8.5, 30), ('microNEW', 4.2, 23.5)):
        cu = bpy.data.curves.new('tmp', 'FONT'); cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = txt, size, 'CENTER', 'CENTER', 3
        tmp = link(bpy.data.objects.new('tmp', cu)); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(tmp)
        for v in me.vertices:
            b = v.co.x * flip; v.co = P(plate_f(h + v.co.y, b) + .15, b, h + v.co.y)
        me.materials.clear(); me.materials.append(white); link(bpy.data.objects.new('lever_print', me))
    # where the cables live inside the lever: head first, then the way out
    return {'shift': [P(74, 9, 10), P(71, 0, 12), port, port + d * .015], 'shift_dir': d,
            'brake': [P(96, 0, 7), P(80, 0, 4), P(66, 0, 0), P(46, 0, -2), P(28, 0, -2)]}


def build(M, C, bar):
    """bar: right-hand-positive centreline points relative to C. Returns cable points inside each lever: {'R': ..., 'L': ...}."""
    m = Vector(MOUNT); i = min(range(1, len(bar) - 1), key=lambda k: (bar[k] - m).length)
    t = bar[i + 1] - bar[i - 1]
    return {tag: _build_one(M, Vector(C), t, sy) for sy, tag in ((-1, 'R'), (1, 'L'))}


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = make_materials(); C = Vector((0, 0, 0))
    build(M, C, [Vector((.074, .204, -.008)), Vector((.079, .2045, -.020)), Vector((.084, .205, -.038))])
    for ob in bpy.data.objects:                                  # bring the pair together for the picture
        c = sum((ob.matrix_world @ Vector(b) for b in ob.bound_box), Vector()) / 8
        ob.location.y += .125 if c.y < 0 else -.125
    solo_render(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'levers.png'), cam_loc=(1.15, 0, -.02), target=(.16, 0, -.045), lens=105, samples=64, res=(900, 900))
    cam = bpy.context.scene.camera
    for n, loc, tgt in (('levers_side', (.13, -1.2, .02), (.13, -.08, -.03)), ('levers_top', (.12, 0, 1.1), (.13, 0, 0))):
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.render.filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', n + '.png'); bpy.ops.render.render(write_still=True)
