"""Close-up inspection renders from rc100.blend.
   /opt/blender-4.3.2-linux-x64/blender -b --factory-startup -P inspect.py
"""
import bpy, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'crops')
os.makedirs(OUT, exist_ok=True)
import sys
WANT = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'rc100.blend'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
try:
    _prefs = bpy.context.preferences.addons['cycles'].preferences
    for _dt in ('OPTIX', 'CUDA'):
        try:
            _prefs.compute_device_type = _dt
            _prefs.refresh_devices()
            _devs = [d for d in _prefs.devices if d.type == _dt]
            if _devs:
                for d in _devs:
                    d.use = True
                sc.cycles.device = 'GPU'
                break
        except Exception:
            pass
except Exception:
    pass
try:
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception as e:
    print('no denoiser', e)
sc.cycles.samples = 26
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = 640
sc.render.resolution_y = 480
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'

cam = bpy.data.objects['cam']

PHOTO01 = ([0.42503, -0.73377, 0.75246], [[0.843377, 0.514814, 0.153892], [0.261, -0.142155, -0.954815], [-0.469675, 0.845434, -0.254257]])

SHOTS = [
    # name, camera location, target, lens
    ('01-cockpit',        (0.98, -1.00, 0.99), (0.50, 0.0, 0.855), 70),
    ('02-crankset',       (0.14, -0.62, 0.34), (0.02, -0.04, 0.235), 60),
    ('03-rear-derailleur',(-0.39, -0.46, 0.29), (-0.39, -0.046, 0.273), 70),
    ('04-front-brake',    (1.02, -0.10, 0.80), (0.455, 0.0, 0.655), 95),
    ('05-rear-brake',     (-0.74, -0.22, 0.95), (-0.225, 0.0, 0.630), 95),
    ('06-rear-hub',       (-0.34, -0.48, 0.41), (-0.419, -0.045, 0.343), 70),
    ('19-saddle-photo06', (-0.324, -0.45, 1.218), (-0.21, 0.0, 0.86), 42),
    ('20-saddle-top',     (-0.20, 0.0, 1.75), (-0.2001, 0.0, 0.90), 80),
    ('21-saddle-tail',    (-0.95, -0.12, 0.88), (-0.21, 0.0, 0.89), 85),
    ('07-saddle-post',    (-0.02, -0.80, 1.00), (-0.175, 0.0, 0.875), 70),
    ('09-side-dt',        (0.18, -1.3, 0.55), (0.18, 0.0, 0.55), 70),
    ('10-pedal',          (0.36, -0.46, 0.36), (0.098, -0.120, 0.132), 85),
    ('17-rear-triangle',  (-0.21, -1.15, 0.42), (-0.21, 0.0, 0.32), 62),
    ('22-qr-rear',        (-0.62, 0.42, 0.45), (-0.425, 0.08, 0.35), 85),
    ('23-qr-front',       (1.05, -0.30, 0.42), (0.58, -0.05, 0.365), 85),
    ('18-dropout',        (-0.62, -0.50, 0.42), (-0.39, -0.06, 0.33), 70),
    ('11-cables-under',   (-0.15, 1.15, 0.50), (0.17, 0.0, 0.72), 50),
    ('12-levers',         (1.25, -0.62, 0.98), (0.56, -0.02, 0.87), 62),
    ('13-lock-cage',      (0.42, -0.62, 0.72), (0.06, 0.0, 0.505), 62),
    ('14-lock-front',     (0.42, 0.20, 0.62), (0.0, 0.0, 0.50), 85),
    ('15-toptube-sticker',(0.16, -0.02, 1.16), (0.325, 0.0, 0.815), 110),
    ('16-lock-inside',    (0.30, -0.10, 0.86), (-0.045, 0.0, 0.50), 85),
    ('08-headtube',       (0.62, -0.52, 0.92), (0.405, 0.0, 0.795), 70),
]

for name, loc, tgt, lens in SHOTS:
    if WANT and not any(w in name for w in WANT):
        continue
    cam.location = loc
    cam.data.lens = lens
    d = Vector(tgt) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('SHOT', name)

# the camera of refs/photos/01-profile-full.jpg, solved from frame points: lay the render over the photo
if not WANT or any('photo01' in w for w in WANT):
    from mathutils import Matrix
    C, R = PHOTO01
    cam.matrix_world = Matrix(((R[0][0], -R[1][0], -R[2][0], C[0]), (R[0][1], -R[1][1], -R[2][1], C[1]), (R[0][2], -R[1][2], -R[2][2], C[2]), (0, 0, 0, 1)))
    cam.data.sensor_width, cam.data.lens = 36, 1214 / 2048 * 36
    sc.render.resolution_x, sc.render.resolution_y = 2048, 946
    sc.render.use_border = sc.render.use_crop_to_border = True
    x0, x1, y0, y1 = 870, 1300, 300, 680
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0 / 2048, x1 / 2048, 1 - y1 / 946, 1 - y0 / 946
    sc.render.filepath = os.path.join(OUT, 'photo01.png'); bpy.ops.render.render(write_still=True)

print('INSPECT DONE')
