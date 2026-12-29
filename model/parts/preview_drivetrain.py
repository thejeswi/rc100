"""Import drivetrain.glb from three.js and render studio previews in Blender."""
import bpy, sys, os, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.join(HERE, 'drivetrain.glb')
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene

# print stats
n_mesh = 0; tris = 0
bb_min = Vector((1e9, 1e9, 1e9)); bb_max = Vector((-1e9, -1e9, -1e9))
names = []
for o in bpy.data.objects:
    if o.type == 'MESH':
        n_mesh += 1
        me = o.data
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            bb_min = Vector((min(bb_min.x, w.x), min(bb_min.y, w.y), min(bb_min.z, w.z)))
            bb_max = Vector((max(bb_max.x, w.x), max(bb_max.y, w.y), max(bb_max.z, w.z)))
        names.append(o.name)
print('IMPORTED meshes=%d tris=%d' % (n_mesh, tris))
print('BBOX', tuple(round(v, 3) for v in bb_min), tuple(round(v, 3) for v in bb_max))
print('NAMES', ','.join(sorted(names)[:40]))

# Move whole drivetrain by BB height (glTF origin = BB; Blender world BB at z=0.271)
for o in list(bpy.data.objects):
    if o.parent is None and o.type in ('MESH', 'EMPTY'):
        o.location.z += 0.271

# ---- studio
world = bpy.data.worlds.new('world'); sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.92, 0.92, 0.93, 1)
bg.inputs['Strength'].default_value = 0.50

def alight(name, loc, target, size, energy, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'; ld.size = size[0]; ld.size_y = size[1]
    ld.energy = energy; ld.color = color
    lo = bpy.data.objects.new(name, ld); bpy.context.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

T = Vector((0.08, 0, 0.30))
alight('key', (1.2, -2.2, 2.2), T, (3.0, 2.2), 600, (1, 0.98, 0.95))
alight('fill', (-2.0, -1.8, 1.2), T, (3.5, 2.6), 260, (0.93, 0.96, 1.0))
alight('rim', (-1.0, 2.4, 2.0), T, (2.6, 2.0), 400)

floor_mesh = bpy.data.meshes.new('floor')
import bmesh
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=10.0); bm.to_mesh(floor_mesh); bm.free()
floor = bpy.data.objects.new('floor', floor_mesh); bpy.context.collection.objects.link(floor)
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.90, 0.90, 0.90, 1)
floor_mesh.materials.append(fm)

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d)
bpy.context.collection.objects.link(cam); sc.camera = cam

# GPU OptiX
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
try:
    p = bpy.context.preferences.addons['cycles'].preferences
    for dt in ('OPTIX', 'CUDA'):
        try:
            p.compute_device_type = dt; p.refresh_devices()
            devs = [d for d in p.devices if d.type == dt]
            if devs:
                for d in devs: d.use = True
                sc.cycles.device = 'GPU'; print('GPU', dt); break
        except Exception: pass
except Exception: pass
try:
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.samples = 48
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = 1200; sc.render.resolution_y = 800
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'

def shot(name, loc, tgt, lens):
    cam.location = loc; cam_d.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)

shot('glb_drive.png', (0.05, -1.55, 0.42), (-0.10, 0, 0.28), 70)
shot('glb_rd.png', (-0.16, -0.62, 0.36), (-0.39, -0.05, 0.29), 85)
shot('glb_crank.png', (0.26, -0.62, 0.34), (0.0, -0.04, 0.285), 75)
print('DONE_PREVIEW')
