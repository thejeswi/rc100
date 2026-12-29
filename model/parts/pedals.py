"""Shimano PD-EF202-family flat pedals with rubber grip pads (as fitted: refs/photos/01, 03).

Shape follows the owner's product pictures.  Overall size (about 104 x 97 x 19 mm)
is an estimate, not a Shimano figure.  Local axes: u fore-aft, v outwards, z up.
"""
import math
import bpy, bmesh
from mathutils import Vector
from .common import make_mat, link, cyl


def _sheet(name, loops, z0, z1, mat, bevel=0.0009):
    """2D outline with holes, extruded from z0 to z1 (metres)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    for loop in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(loop) - 1); sp.use_cyclic_u = True
        for p, (x, y) in zip(sp.points, loop): p.co = (x, y, 0, 1)
    cu.extrude = (z1 - z0) / 2 - bevel; cu.bevel_depth = bevel; cu.bevel_resolution = 1; cu.offset = -bevel
    ob = link(bpy.data.objects.new(name, cu)); ob.location.z = (z0 + z1) / 2
    cu.materials.append(mat)
    return ob


def _round(poly, r=0.004, k=4):
    """Round the corners of a closed polygon."""
    out, n = [], len(poly)
    for i, p in enumerate(poly):
        p, a, b = Vector(p), Vector(poly[i - 1]), Vector(poly[(i + 1) % n])
        q0, q1 = p + (a - p).normalized() * min(r, (a - p).length * .45), p + (b - p).normalized() * min(r, (b - p).length * .45)
        for s in range(k + 1):
            t = s / k; out.append(tuple(q0 * (1 - t) ** 2 + p * 2 * t * (1 - t) + q1 * t * t))
    return out


def _pedal(side, axle, sy):
    n = f'Pedal_{side}_'
    alu, rub = make_mat('pedal_silver', (0.50, 0.53, 0.57), 0.55, 0.42), make_mat('rubber', (0.016, 0.016, 0.018), 0, 0.86)
    steel, blk = make_mat('steel', (0.62, 0.64, 0.67), 1.0, 0.22), make_mat('black_matte', (0.014, 0.014, 0.016), 0, 0.72)
    mm = lambda pts: [(u / 1000, v / 1000) for u, v in pts]
    mir = lambda pts: [(-u, v) for u, v in reversed(pts)]
    half = [(13, 0), (34, 13), (47, 16), (52, 22), (52, 73), (47, 80), (36, 83), (19, 97)]
    outline = _round(mm(half + mir(half)))
    hole = [(17, 21), (30, 21), (40, 28), (40, 69), (31, 77), (17, 77)]
    holes = [_round(mm(hole), .003), _round(mm(mir(hole)), .003)]
    obs = [_sheet(n + 'Body_top', [outline] + holes, .0040, .0088, alu), _sheet(n + 'Body_bottom', [outline] + holes, -.0088, -.0040, alu)]
    core = [(14, 1), (14, 96), (-14, 96), (-14, 1)]                       # axle tube, full height
    obs.append(_sheet(n + 'Body_core', [_round(mm(core), .003)], -.0075, .0075, alu))
    for s in (-1, 1):                                                    # posts joining both plates
        for pts in ([(44, 17), (50, 23), (50, 30), (42, 30), (36, 22), (36, 16)], [(42, 66), (50, 66), (50, 73), (45, 79), (34, 82), (34, 78)]):
            obs.append(_sheet(n + 'Body_post', [mm(pts if s > 0 else mir(pts))], -.0050, .0050, alu, .0004))
        pad = [(18, 22), (29.5, 22), (39, 28.5), (39, 68.5), (30.5, 76), (18, 76)]
        obs.append(_sheet(n + 'Pads', [_round(mm(pad if s > 0 else mir(pad)), .003)], -.0089, .0089, rub))
        bm = bmesh.new()                                                 # raised diamond grip, both faces
        for i in range(5):
            for j in range(11):
                u, v = 20.6 + i * 4.1, 25 + j * 4.75
                if u + max(0, (30 - v)) * 1.3 > 38.4 or u + max(0, v - 67) * 1.1 > 38.4: continue
                for f in (-1, 1):
                    b = [bm.verts.new((s * (u + a) / 1000, (v + c) / 1000, f * .0086)) for a, c in ((1.7, 0), (0, 2.0), (-1.7, 0), (0, -2.0))]
                    t = [bm.verts.new((s * (u + a) / 1000, (v + c) / 1000, f * .0101)) for a, c in ((.9, 0), (0, 1.1), (-.9, 0), (0, -1.1))]
                    bm.faces.new(t)
                    for q in range(4): bm.faces.new((b[q], b[(q + 1) % 4], t[(q + 1) % 4], t[q]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(n + 'Pads_grip'); bm.to_mesh(me); bm.free(); me.materials.append(rub)
        obs.append(link(bpy.data.objects.new(n + 'Pads_grip', me)))
        for u, v in ((46, 26), (46, 47), (46, 68), (27, 87)):            # moulded studs
            for f in (-1, 1):
                obs.append(cyl((s * u / 1000, v / 1000, f * .0086), (s * u / 1000, v / 1000, f * .0104), .0019, alu, n + 'Body_stud', r2=.0012, seg=8))
    bm = bmesh.new()                                                     # stippled centre bridge
    for i in range(5):
        for j in range(17):
            u, v = (i - 2) * 3.6 + (j % 2) * 1.8 - .9, 15 + j * 4
            for f in (-1, 1):
                b = [bm.verts.new(((u + a) / 1000, (v + c) / 1000, f * z)) for a, c, z in ((-1, -.7, .0086), (1, -.7, .0086), (1, .7, .0086), (-1, .7, .0086), (0, .5, .0095))]
                for q in range(4): bm.faces.new((b[q], b[(q + 1) % 4], b[4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(n + 'Body_stipple'); bm.to_mesh(me); bm.free(); me.materials.append(alu)
    obs.append(link(bpy.data.objects.new(n + 'Body_stipple', me)))
    y = lambda v: (0, v / 1000, 0)
    obs += [cyl(y(95), y(98.2), .0082, blk, n + 'Cap', r2=.0076, seg=32), cyl(y(-5), y(2), .0085, steel, n + 'Spindle_flats', seg=6, smooth_shade=False),
            cyl(y(-18), y(-5), .0070, steel, n + 'Spindle_thread', seg=24)]
    for i in range(9): obs.append(cyl(y(-17 + i * 1.27), y(-16.5 + i * 1.27), .00745, steel, n + 'Spindle_ridge', seg=24))
    for o in obs:                                                        # v axis -> outwards on this side
        o.data.transform(o.matrix_basis) if o.type == 'MESH' else None
        if o.type == 'MESH': o.matrix_basis.identity()
        off = Vector((0, 0, o.location.z)) if o.type == 'CURVE' else Vector()
        o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, 0 if sy > 0 else math.pi)
        o.location = Vector(axle) + off
        o.name = o.name.split('.')[0]


def build(G):
    BB = G['BB']
    _pedal('Right', (BB.x + 0.0978, -0.0745, BB.z - 0.139), -1)
    _pedal('Left', (BB.x - 0.0978, 0.0745, BB.z + 0.139), 1)
