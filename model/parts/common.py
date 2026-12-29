"""Shared Blender primitives, materials, bike geometry constants, and solo studio renderer.
Used by both modular parts (parts/*.py) and the full bike assembler (build_bike.py).
Coordinate system: +X forward, -Y drive side (right), +Z up. Metres.
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix


def _palette_override(name):
    import json
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    fp = os.path.join(here, 'palette.json')
    try:
        with open(fp) as fh:
            pal = json.load(fh)
        if name in pal:
            v = pal[name]
            if isinstance(v, (list, tuple)) and len(v) >= 3:
                return {'color': v[:3]}
            if isinstance(v, dict):
                return v
    except Exception:
        pass
    return None


def make_mat(name, color, metallic=0.0, rough=0.5, alpha=1.0):
    ov = _palette_override(name)
    if ov:
        color = tuple(ov.get('color', color))
        metallic = float(ov.get('metallic', metallic))
        rough = float(ov.get('rough', rough))
        alpha = float(ov.get('alpha', alpha))
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    return m


def make_materials():
    return {
        'FRAME':  make_mat('frame_silver',    (0.56, 0.58, 0.60), 0.70, 0.40),
        'CLEAR':  make_mat('clear_reflector', (0.86, 0.88, 0.90), 0.05, 0.14),
        'RED':    make_mat('red_reflector',   (0.58, 0.02, 0.02), 0.05, 0.22),
        'DISK':   make_mat('dork_disc',       (0.86, 0.88, 0.90), 0.00, 0.30, alpha=0.22),
        'BLACK':  make_mat('black_gloss',     (0.018, 0.018, 0.020), 0.25, 0.26),
        'MATTE':  make_mat('black_matte',     (0.014, 0.014, 0.016), 0.00, 0.72),
        'RUBBER': make_mat('rubber',          (0.016, 0.016, 0.018), 0.00, 0.86),
        'DMETAL': make_mat('dark_metal',      (0.060, 0.062, 0.068), 0.85, 0.36),
        'CASS':   make_mat('cassette_black',  (0.045, 0.047, 0.052), 0.75, 0.44),
        'ANOD':   make_mat('crank_anod',      (0.032, 0.034, 0.038), 0.78, 0.30),
        'STEEL':  make_mat('steel',           (0.62, 0.64, 0.67), 1.00, 0.22),
        'ZINC':   make_mat('zinc_silver',     (0.46, 0.48, 0.50), 0.88, 0.38),
        'BRUSH':  make_mat('brushed_alu',     (0.72, 0.74, 0.77), 0.95, 0.24),
        'RIM':    make_mat('rim_silver',      (0.55, 0.57, 0.60), 0.90, 0.30),
        'DECAL':  make_mat('decal_black',     (0.008, 0.008, 0.008), 0.00, 0.45),
        'AMBER':  make_mat('amber',           (0.85, 0.35, 0.03), 0.00, 0.28),
        'TAPE':   make_mat('bar_tape',        (0.014, 0.014, 0.016), 0.00, 0.82),
        'TAPE_W': make_mat('bar_tape_white',  (0.76, 0.75, 0.72), 0.00, 0.86),
        'TYRE_T': make_mat('tyre_cream_tan',  (0.42, 0.30, 0.15), 0.00, 0.85),
        'RIM_BK': make_mat('rim_black',       (0.024, 0.026, 0.030), 0.65, 0.34),
        'GUB':    make_mat('gub_titanium',    (0.32, 0.34, 0.37), 0.88, 0.28),
        'FLOOR':  make_mat('floor',           (0.92, 0.92, 0.92), 0.00, 0.55),
    }


def bike_geo():
    """Authoritative RC100 size-M coordinate table shared by all parts."""
    WHEEL_R = 0.348
    BB = Vector((0.0, 0.0, 0.271))
    HA = math.radians(72.5)
    SA = math.radians(73.5)
    U = Vector((-math.cos(HA), 0, math.sin(HA)))
    N = Vector((math.sin(HA), 0, math.cos(HA)))
    HT_TOP = BB + Vector((0.376, 0, 0.580))
    HT_LEN = 0.165
    HT_BOT = HT_TOP - U * HT_LEN
    A2C, RAKE = 0.382, 0.045
    FA = HT_BOT - U * A2C + N * RAKE
    RA = Vector((-0.419, 0, BB.z + 0.072))
    V = Vector((-math.cos(SA), 0, math.sin(SA)))
    ST_TOP = BB + V * 0.505
    TT_F = HT_TOP - U * 0.045
    TT_R = BB + V * 0.470
    DT_F = HT_BOT + U * 0.050
    SS_JOIN_L = BB + V * 0.492
    DROP_Y = 0.0675
    CHAIN_Y = -0.0479
    CH_R = 0.0768      # SNAIL 38T 104 BCD narrow-wide chainring (verified from bike photo)
    POST_TOP = ST_TOP + V * 0.145
    S = HT_TOP + U * 0.030
    D_STEM = Vector((math.cos(math.radians(11.5)), 0, math.sin(math.radians(11.5))))
    C = S + D_STEM * 0.100   # Triban 100mm stem (verified from stem faceplate photo)
    crown_c = HT_BOT - U * 0.012
    t_b = 0.255   # bridge ~20 mm above the tyre: 47-60 mm caliper reach
    bpt = Vector((SS_JOIN_L.x, 0, SS_JOIN_L.z)).lerp(Vector((RA.x, 0, RA.z)), t_b)
    return {
        'WHEEL_R': WHEEL_R, 'BB': BB, 'HA': HA, 'SA': SA, 'U': U, 'N': N, 'V': V,
        'HT_TOP': HT_TOP, 'HT_LEN': HT_LEN, 'HT_BOT': HT_BOT, 'FA': FA, 'RA': RA,
        'ST_TOP': ST_TOP, 'TT_F': TT_F, 'TT_R': TT_R, 'DT_F': DT_F,
        'SS_JOIN_L': SS_JOIN_L, 'DROP_Y': DROP_Y, 'CHAIN_Y': CHAIN_Y, 'CH_R': CH_R,
        'POST_TOP': POST_TOP, 'S': S, 'D_STEM': D_STEM, 'C': C,
        'CROWN_C': crown_c, 'BRAKE_BRIDGE': bpt,
    }


def link(ob):
    bpy.context.collection.objects.link(ob)
    return ob


def smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def cyl(p1, p2, r1, mat, name='cyl', r2=None, seg=24, smooth_shade=True):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-7:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r1, radius2=(r2 if r2 is not None else r1), depth=L)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    ob.location = (p1 + p2) / 2
    if smooth_shade:
        for p in ob.data.polygons:
            if len(p.vertices) == 4:
                p.use_smooth = True
    return ob


def annulus(center, r_out, r_in, depth, mat, name='annulus', seg=64, axis='Y'):
    """Extruded ring around Y (default), X, or Z axis."""
    cx, cy, cz = center
    bm = bmesh.new()
    h0, h1 = -depth / 2, depth / 2
    rings = []
    for i in range(seg):
        th = 2 * math.pi * i / seg
        c, s = math.cos(th), math.sin(th)
        if axis == 'Y':
            pts = [Vector((cx + r_out * c, cy + h0, cz + r_out * s)),
                   Vector((cx + r_out * c, cy + h1, cz + r_out * s)),
                   Vector((cx + r_in * c,  cy + h1, cz + r_in * s)),
                   Vector((cx + r_in * c,  cy + h0, cz + r_in * s))]
        elif axis == 'Z':
            pts = [Vector((cx + r_out * c, cy + r_out * s, cz + h0)),
                   Vector((cx + r_out * c, cy + r_out * s, cz + h1)),
                   Vector((cx + r_in * c,  cy + r_in * s,  cz + h1)),
                   Vector((cx + r_in * c,  cy + r_in * s,  cz + h0))]
        else:
            pts = [Vector((cx + h0, cy + r_out * c, cz + r_out * s)),
                   Vector((cx + h1, cy + r_out * c, cz + r_out * s)),
                   Vector((cx + h1, cy + r_in * c,  cz + r_in * s)),
                   Vector((cx + h0, cy + r_in * c,  cz + r_in * s))]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(seg):
        a, b = rings[i], rings[(i + 1) % seg]
        for j in range(4):
            bm.faces.new((a[j], b[j], b[(j + 1) % 4], a[(j + 1) % 4]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        if len(p.vertices) == 4:
            p.use_smooth = True
    return ob


def sphere(center, radii, mat, name='sph', seg=24, rings=14, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    ob.location = center
    ob.scale = radii
    if rot:
        ob.rotation_euler = rot
    smooth(ob)
    return ob


def box(center, dims, mat, name='box', rot=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    ob.location = center
    ob.scale = dims
    if rot:
        ob.rotation_euler = rot
    if bevel:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3
    for p in ob.data.polygons:
        p.use_smooth = False
    return ob


def torus(center, R, r, mat, axis='Y', name='torus', M=64, N=12):
    bm = bmesh.new()
    rings = []
    for i in range(M):
        th = 2 * math.pi * i / M
        ring = []
        for j in range(N):
            ph = 2 * math.pi * j / N
            rr = R + r * math.cos(ph)
            if axis == 'Y':
                p = Vector((rr * math.cos(th), r * math.sin(ph), rr * math.sin(th)))
            elif axis == 'Z':
                p = Vector((rr * math.cos(th), rr * math.sin(th), r * math.sin(ph)))
            else:
                p = Vector((r * math.sin(ph), rr * math.cos(th), rr * math.sin(th)))
            ring.append(bm.verts.new(Vector(center) + p))
        rings.append(ring)
    for i in range(M):
        a, b = rings[i], rings[(i + 1) % M]
        for j in range(N):
            bm.faces.new((a[j], b[j], b[(j + 1) % N], a[(j + 1) % N]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    smooth(ob)
    return ob


def tube(points, r, mat, name='tube', bevel_res=3, cyclic=False, spline='POLY'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new(spline)
    sp.points.add(len(points) - 1)
    for i, P in enumerate(points):
        sp.points[i].co = (P[0], P[1], P[2], 1.0)
    sp.use_cyclic_u = cyclic
    if spline == 'NURBS':
        sp.order_u = min(4, len(points))
        sp.use_endpoint_u = True
    cu.bevel_depth = r
    cu.bevel_resolution = bevel_res
    cu.resolution_u = 8
    cu.use_fill_caps = True
    ob = bpy.data.objects.new(name, cu); link(ob)
    ob.data.materials.append(mat)
    return ob


def loft(sections, mat, name='loft', smooth_sides=False, cap_ends=True):
    """Lofted solid across ordered closed cross-section vertex rings."""
    bm = bmesh.new()
    m = len(sections[0])
    rings = [[bm.verts.new(p) for p in sec] for sec in sections]
    side_faces = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for j in range(m):
            k = (j + 1) % m
            side_faces.append(bm.faces.new((a[j], a[k], b[k], b[j])))
    cap_faces = []
    if cap_ends:
        cap_faces.append(bm.faces.new(rings[0][::-1]))
        cap_faces.append(bm.faces.new(rings[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth_sides:
        for f in side_faces:
            f.smooth = True
        for f in cap_faces:
            f.smooth = False
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    if not smooth_sides:
        for f in ob.data.polygons:
            f.use_smooth = False
    return ob


def extrude_2d_y(pts_xz, y_center, thickness, mat, name='plate', bevel=0.0):
    """Extrude a 2D (x, z) polygon along Y."""
    bm = bmesh.new()
    m = len(pts_xz)
    y0, y1 = y_center - thickness / 2, y_center + thickness / 2
    lo = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    hi = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    if bevel:
        md = ob.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 2
    for f in ob.data.polygons:
        f.use_smooth = False
    return ob


def gear_mesh(center, teeth, r_tip, r_root, thickness, mat, name='gear', hole_r=0.015, cutouts=0, spoke_half=0.0026):
    """Machined sprocket in the X-Z plane extruded along Y: 4-point flat-valley trapezoid teeth."""
    cx, cy, cz = center
    y0, y1 = cy - thickness / 2, cy + thickness / 2
    bm = bmesh.new()
    p = 2 * math.pi / teeth
    st = []
    for i in range(teeth):
        a = i * p
        st += [(a - 0.36 * p, r_root), (a - 0.13 * p, r_tip),
               (a + 0.13 * p, r_tip),  (a + 0.36 * p, r_root)]
    n = len(st)
    def ring(r, use_st=False):
        rs = [s[1] for s in st] if use_st else [r] * n
        return ([bm.verts.new((cx + rs[i] * math.cos(st[i][0]), y0, cz + rs[i] * math.sin(st[i][0]))) for i in range(n)],
                [bm.verts.new((cx + rs[i] * math.cos(st[i][0]), y1, cz + rs[i] * math.sin(st[i][0]))) for i in range(n)])
    def cylwall(R):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((R[0][i], R[0][j], R[1][j], R[1][i]))
    def cap(A, B):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[0][i], B[0][i], B[0][j], A[0][j]))
            bm.faces.new((A[1][i], A[1][j], B[1][j], B[1][i]))
    O, B = ring(0, True), ring(hole_r)
    cylwall(O); cylwall(B)
    if cutouts:
        ub = hole_r + 0.0045
        rb = max(ub + 0.005, 0.72 * r_root)
        U, C = ring(ub), ring(rb)
        cylwall(U); cylwall(C); cap(B, U); cap(C, O)
        for k in range(cutouts):
            a = 2 * math.pi * k / cutouts + 0.3
            ca, sa = math.cos(a), math.sin(a)
            cs = [(cx + rad * ca - tan * sa, cz + rad * sa + tan * ca)
                  for rad, tan in ((ub - 0.001, -spoke_half), (ub - 0.001, spoke_half),
                                   (rb + 0.001, spoke_half),  (rb + 0.001, -spoke_half))]
            A = [bm.verts.new((x, y0, z)) for x, z in cs]
            Bv = [bm.verts.new((x, y1, z)) for x, z in cs]
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((A[i], A[j], Bv[j], Bv[i]))
            bm.faces.new(A); bm.faces.new(Bv[::-1])
    else:
        cap(B, O)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob)
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.use_smooth = False
    return ob


def enable_gpu(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for dt in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = dt
                prefs.refresh_devices()
                devs = [d for d in prefs.devices if d.type == dt]
                if devs:
                    for d in devs:
                        d.use = True
                    scene.cycles.device = 'GPU'
                    print('GPU DEVICE', dt, [d.name for d in devs])
                    return dt
            except Exception:
                pass
    except Exception:
        pass
    return 'CPU'


def solo_render(out_png, cam_loc, target, lens=75, samples=32, res=(640, 480)):
    """Render a clean studio close-up of a standalone part on white/light-grey background."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new('world'); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.93, 0.93, 0.94, 1)
    bg.inputs['Strength'].default_value = 0.55

    t = Vector(target)
    def alight(name, offset, size, energy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.shape = 'RECTANGLE'; ld.size = size[0]; ld.size_y = size[1]
        ld.energy = energy; ld.color = color
        lo = bpy.data.objects.new(name, ld); link(lo)
        lo.location = t + Vector(offset)
        lo.rotation_euler = (t - lo.location).to_track_quat('-Z', 'Y').to_euler()

    alight('key',  (0.45, -0.70, 0.65), (0.9, 0.7), 65, (1.0, 0.99, 0.96))
    alight('fill', (-0.55, -0.55, 0.35), (1.0, 0.8), 32, (0.93, 0.96, 1.0))
    alight('rim',  (-0.30,  0.75, 0.60), (0.9, 0.7), 45, (1.0, 1.0, 1.0))

    cam_d = bpy.data.cameras.new('cam'); cam_d.lens = lens
    cam = bpy.data.objects.new('cam', cam_d); link(cam)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    enable_gpu(scene)
    try:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        scene.cycles.use_denoising = False
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.use_adaptive_sampling = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print('SOLO_RENDER', out_png)
