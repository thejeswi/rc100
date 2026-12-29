"""rc100.blend -> web/raw.glb + web/fit.json + web/rig.json for the try-on page.

    blender -b --factory-startup -P export_web.py

Objects are joined into nodes named  <module>|<zone>|<material>|<piece>.  Modules can
be shown or hidden, zones recoloured, pieces moved by the take-apart mode.
rig.json carries the chain roller positions and handlebar centrelines.  fit.json holds clearances measured on
the meshes, so it only says what this model says.
"""
import bpy, json, math, os, re, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'rc100.blend'))
from parts import fitments, hidden
from parts.common import bike_geo
G = bike_geo()
fitments.build(G)
hidden.build(G)

MODULES = [  # first prefix match wins
    ('fit_rack', 'fit_rack'), ('fit_panniers', 'fit_panniers'), ('fit_lowrider', 'fit_lowrider'), ('fit_mudguards', 'fit_mudguards'),
    ('front_mudguard', 'clipguard'), ('bordo_', 'lock'), ('bottle_', 'cage'), ('gub_', 'phone'), ('fuxon_', 'headlight'),
    ('taillight_', 'taillight'), ('brake_front', 'brakes'), ('brake_rear', 'brakes'), ('Wheel', 'wheels'),
    *((p, 'drivetrain') for p in ('BB_', 'Cassette', 'Chain', 'Crank', 'Pedal', 'RD_', 'Spider', 'SpokeProtector')),
    *((p, 'saddle') for p in ('saddle_', 'seatpost', 'nose_rail', 'tail_rail', 'tail_wing', 'rocker_', 'clamp_', 'upper_clamp', 'barrel_')),
    *((p, 'cockpit') for p in ('bar_', 'tape_', 'brifter', 'hood_', 'shift_', 'stem_', 'steerer', 'face_', 'cap_', 'top_cap', 'm6_', 'headset', 'lever_')),
    ('cable_', 'cables'), ('brake_lever', 'cockpit'), ('brake_exit', 'cockpit'), ('brake_ferrule', 'cockpit'),
]
def module(n):
    return next((m for p, m in MODULES if n.startswith(p)), 'frame')

def zone(n, mod, mat):
    if mat.startswith('frame_silver'): return 'frame'
    if n.startswith('fork_') and mat.startswith('black_gloss'): return 'fork'
    if mat.startswith(('tyre_cream', 'tyre_tread')): return 'tyre'
    if mat.startswith('rim_black'): return 'rim'
    if mat.startswith('bar_tape_white'): return 'tape'
    if n.startswith(('triban_decal', 'rc100_decal', 'Text')): return 'decal'
    if n.startswith(('saddle_cover', 'saddle_texture', 'saddle_seam')) and mat.split('.')[0] in ('black_matte', 'rubber', 'black_gloss'): return 'saddle'
    if n.startswith('Chainring_38T'): return 'ring'
    if mat.startswith('fit_bag'): return 'bags'
    if mat.startswith('fit_guard'): return 'guards'
    return '-'

def idx(n):
    m = re.search(r'\.(\d+)$', n) or re.search(r'_(\d)(?:_[a-z]+)?$', n)
    return int(m.group(1)) if m else 0

def piece(n, y):
    """Physical piece an object belongs to; '' means it stays with the frame."""
    side = 'R' if y < 0 else 'L'
    m = re.match(r'brake_(front|rear)_(.*)', n)
    if m:
        p, t = 'b' + m[1][0] + '_', m[2]
        if t.startswith(('inner_wire', 'wire_', 'housing')): return None      # the page draws cables itself
        if t.startswith(('outer_arm', 'anchor_ear', 'qr_hub', 'qr_pivot')): return p + 'carm'
        if t.startswith('qr_cam'): return p + 'qr'
        if t.startswith('pinch'): return p + 'pinch'
        if t.startswith(('inner_arm', 'adjuster_arm', 'arm_web', 'eyelet', 'centering')): return p + 'yarm'
        if t.startswith(('adj_', 'housing')): return p + 'adj'
        if t.startswith('return'): return p + 'spring'
        if t.startswith('center'): return p + 'bolt'
        if t.startswith('sec_'): return p + 'pivot'
        if t.startswith(('inner_wire', 'wire_')): return p + 'wire'
        s = t.split('.')[0]; tag = 'L' if re.search(r'_L(_|$)', s) else 'R'
        return p + ('sbolt' if t.startswith(('toe', 'pad_bolt')) else 'shoe') + tag
    m = re.match(r'frame_stop_(?:foot_)?([a-z]+)', n)
    if m: return 'stop_' + m[1]
    m = re.match(r'Wheel([FR])_(.*)', n)
    if m:
        p, t = 'w' + m[1].lower() + '_', m[2]
        if t.startswith(('tyre', 'tread')): return p + 'tyre'
        if t == 'tube' or t in ('valve',): return p + 'tube'
        if t.startswith(('valve_cap', 'valve_lockring')): return p + t.split('.')[0]
        if t.startswith('qr_acorn'): return p + 'acorn'
        if t.startswith('qr_'): return p + 'qr'
        return p + 'rim'
    for pat, name in (
        (r'RD_B_Pivot', 'rd_bolt'), (r'RD_Hanger', ''), (r'RD_SmartCage_Inner', 'rd_cage_in'), (r'RD_(SmartCage_Outer|CagePivot)', 'rd_cage_out'),
        (r'RD_GuideP', 'rd_guide'), (r'RD_Tension', 'rd_tension'), (r'RD_PulleyAxle', 'rd_pbolt'), (r'RD_BarrelAdj', 'rd_adj'), (r'RD_', 'rd_body'),
        (r'Cassette_Cogs', 'cog'), (r'Cassette_Spacers', 'cogspacer'), (r'Cassette_Hard', 'casslock'), (r'SpokeProt', 'dork'),
        (r'ChainringBolts', 'ringbolt'), (r'Chainring_', 'ring'), (r'CrankArm_Left_Pre', 'crankcap'), (r'CrankArm_Left_Hard', 'pinchL'),
        (r'CrankArm_Left', 'crankL'), (r'CrankArm_Right|Spider|BB_Spindle', 'crankR'), (r'BB_Cups', 'cup'),
        (r'Pedal_Left', 'pedalL'), (r'Pedal_Right', 'pedalR'),
        (r'face_bolt', 'facebolt'), (r'face_boss|bar_clamp_face|stem_face', 'faceplate'), (r'clamp_bolt', 'stembolt'),
        (r'bar_clamp_rear|stem_|steerer_|clamp_ear|clamp_slot', 'stem'), (r'cap_bolt|cap_hex|cap_socket', 'capbolt'), (r'top_cap|cap_recess', 'topcap'),
        (r'headset_spacer', 'spacers'), (r'bar_center|bar_under', 'bar'), (r'bar_end_plug', 'plug' + side), (r'tape_finish', 'finish' + side),
        (r'lever_hood', f'lever{side}_hood'), (r'lever_(blade|pin)', f'lever{side}_blade'), (r'lever_paddle', f'lever{side}_paddle'),
        (r'lever_clampbolt', f'lever{side}_bolt'), (r'lever_clamp', f'lever{side}_clamp'), (r'lever_', f'lever{side}_body'),
        (r'gub_', 'phone'), (r'fuxon_', 'headlight'), (r'taillight', 'taillight'),
        (r'saddle_|nose_rail|tail_', 'saddle'), (r'm6_', 'saddlebolt'), (r'upper_clamp|barrel_', 'saddleclamp'), (r'rocker', 'rocker'), (r'seatpost', 'post'),
        (r'collar_(m5|hex_head)', 'collarbolt'), (r'collar_hex_nut', 'collarnut'), (r'seat_collar|collar_', 'collar'),
        (r'frame_st_bordo', 'lockframebolt'), (r'bordo_lock', 'lockunit'), (r'bordo_', 'lock'),
        (r'bottle_bolt', 'cagebolt'), (r'frame_dt_boss_(bolt|pad)', None), (r'bottle_cage', 'cage'), (r'front_mudguard', 'clipguard'),
        (r'ht_cup_lower', 'cupLo'), (r'ht_cup_upper', 'cupUp'), (r'fork_|mid_fork', 'fork')):
        if re.match(pat, n):
            if name is None: return None                    # doubled by a loose bolt: drop
            if name in ('facebolt', 'stembolt', 'saddlebolt'): return f'{name}{idx(n)}'
            if name == 'lockframebolt': return 'lockframebolt' + re.search(r'_bolt_(\d)', n)[1]
            if name == 'cagebolt': return 'cagebolt' + n.split('.')[0][-1]
            return name
    return ''
# joined objects that hold several pieces: split into loose parts, then number the clusters
SPLIT = {'Cassette_Cogs': ('y', 0.0022), 'Cassette_Spacers': ('y', 0.0022), 'ChainringBolts': ('xz', 0.014), 'CrankArm_Left_Hardware': ('xyz', 0.012),
         'RD_PulleyAxleBolts': ('xz', 0.012), 'BB_Cups': ('side', 0)}

for ob in list(bpy.data.objects):
    if ob.name.startswith('floor') or ob.type in ('LIGHT', 'CAMERA'):
        bpy.data.objects.remove(ob)
todo = [o for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT')]
for o in todo:
    if o.type != 'MESH' and o.data.bevel_resolution > 2: o.data.bevel_resolution = 2
    if o.type == 'CURVE': o.data.resolution_u = min(o.data.resolution_u, 4)
    if o.name.startswith('Chainring_38T_Mach'): o.modifiers.new('dec', 'DECIMATE').ratio = 0.45
bpy.ops.object.select_all(action='DESELECT')
for o in todo: o.select_set(True)
bpy.context.view_layer.objects.active = todo[0]
bpy.ops.object.make_single_user(object=True, obdata=True)
bpy.ops.object.convert(target='MESH')
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def loose(o):
    before = set(bpy.data.objects)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    # glTF import splits vertices at hard edges, so weld first or every face becomes its own part
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-6); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    return [o] + [x for x in bpy.data.objects if x not in before]
def mid(o):
    vs = [v.co for v in o.data.vertices]
    return Vector([(min(v[i] for v in vs) + max(v[i] for v in vs)) / 2 for i in range(3)])

# ---------------------------------------------------------------- chain: 1 template per link type + roller centres
obj = bpy.data.objects
rollers = loose(obj['Chain_Rollers'])
left, order = {i: mid(o) for i, o in enumerate(rollers)}, [0]
cur = left.pop(0)
while left:
    k = min(left, key=lambda i: (left[i] - cur).length); order.append(k); cur = left.pop(k)
rc = [mid(rollers[i]) for i in order]
if sum(a.x * b.z - b.x * a.z for a, b in zip(rc, rc[1:] + rc[:1])) < 0:      # counter-clockwise in x/z
    rc.reverse(); order.reverse()
n = len(rc)
chain = {'rollers': [[round(c * 1000, 3) for c in p] for p in rc]}
def frame_at(k):
    a, b = rc[k], rc[(k + 1) % n]; t = (b - a).normalized()
    from mathutils import Matrix
    return Matrix((t, Vector((0, 1, 0)), t.cross(Vector((0, 1, 0))))).to_4x4() @ Matrix.Translation(-(a + b) / 2)
tpl = []
top = max(range(n), key=lambda k: rc[k].z + rc[(k + 1) % n].z if abs(rc[k].x + 0.2) < 0.03 else -1)
for src, tag in (('Chain_OuterPlates', 'outer'), ('Chain_InnerPlates', 'inner')):
    parts = loose(obj[src]); mids = [(o, mid(o)) for o in parts]
    def near(k):
        c = (rc[k] + rc[(k + 1) % n]) / 2
        return [o for o, m in mids if math.hypot(m.x - c.x, m.z - c.z) < 0.003]
    k = next(k for k in (top, (top + 1) % n) if near(k))
    chain[tag + '_parity'] = k % 2
    keep = near(k)
    if tag == 'outer':
        pins = loose(obj['Chain_Pins'])
        keep_pins = [o for o in pins if any(math.hypot(mid(o).x - rc[j % n].x, mid(o).z - rc[j % n].z) < 0.003 for j in (k, k + 1))]
        for o in pins:
            if o not in keep_pins: obj.remove(o)
        keep = keep + keep_pins
    F = frame_at(k)
    for o in keep: o.data.transform(F); o['tpl'] = tag; tpl.append(o)
    for o in parts:
        if o not in keep: obj.remove(o)
r0 = rollers[order[top]]; r0.data.transform(__import__('mathutils').Matrix.Translation(-rc[top])); r0['tpl'] = 'roller'; tpl.append(r0)
for o in rollers:
    if o is not r0: obj.remove(o)
for o in tpl:
    if len(o.data.polygons) > 260: o.modifiers.new('dec', 'DECIMATE').ratio = 260 / len(o.data.polygons)
for o in tpl:
    if o.modifiers:
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
print('CHAIN', n, 'rollers', {k: v for k, v in chain.items() if k != 'rollers'}, [(o['tpl'], len(o.data.polygons)) for o in tpl])

# ---------------------------------------------------------------- pieces
for o in [o for o in obj if o.type == 'MESH' and len(o.data.polygons)]:
    if 'tpl' in o: o['piece'] = 'tpl_' + o['tpl']; continue
    if o.name.startswith(('bar_tape_', 'tape_edge', 'tape_step', 'tape_overlap', 'cable_')):
        obj.remove(o); continue                                        # the page winds its own tape
    if o.name.startswith('RD_Parallelogram_Hardware'):                 # holds the cable pinch bolt and a baked-in cable tail
        for q in loose(o):
            m = mid(q); size = max(q.dimensions)
            near = lambda a, r: (m - Vector(a)).length < r
            if (size > .040 and near((-.4195, -.060, .292), .012)) or near((-.391, -.060, .268), .006): print('DROP', [round(v * 1000) for v in m], round(size * 1000)); obj.remove(q); continue
            q['piece'] = 'rd_pinch' if near((-.4095, -.057, .288), .005) and size < .011 else 'rd_body'; q['src'] = 'RD_Parallelogram_Hardware'
            if q['piece'] == 'rd_pinch': print('PINCH', [round(v * 1000, 1) for v in m], round(size * 1000, 1))
        continue
    key = next((k for k in SPLIT if o.name.startswith(k)), None)
    if not key:
        p = piece(o.name, mid(o).y)
        if p is None: obj.remove(o)
        else: o['piece'] = p
        continue
    mode, tol = SPLIT[key]; base = o.name; clusters = []
    for q in sorted(loose(o), key=lambda q: tuple(mid(q))):
        m = mid(q)
        if mode == 'side': q['piece'] = piece(base, m.y) + ('R' if m.y < 0 else 'L'); q['src'] = base; continue
        d = {'y': lambda a, b: abs(a.y - b.y), 'xz': lambda a, b: math.hypot(a.x - b.x, a.z - b.z), 'xyz': lambda a, b: (a - b).length}[mode]
        hit = next((c for c in clusters if d(c[0], m) < tol), None)
        if not hit: hit = (m, []); clusters.append(hit)
        hit[1].append(q)
    clusters.sort(key=lambda c: c[0].y if mode == 'y' else c[0].x)
    for i, (c, qs) in enumerate(clusters):
        p = piece(base, c.y)
        if p == 'pinchL' and math.hypot(c.x, c.z - G['BB'].z) > 0.045: p, i = 'crankL', ''
        for q in qs: q['piece'] = f'{p}{i}'; q['src'] = base
    if clusters: print('SPLIT', base, len(clusters), [round(c[0].y * 1000) for c in clusters])

groups = {}
for o in [o for o in obj if o.type == 'MESH' and len(o.data.polygons)]:
    mat = o.data.materials[0].name if o.data.materials and o.data.materials[0] else 'none'
    name = o.get('src', o.name); mod = module('Chain' if 'tpl' in o else name)
    groups.setdefault((mod, zone(name, mod, mat), mat.split('.')[0], o['piece']), []).append(o)
nodes = {}
for (mod, zn, mat, pc), obs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    ob.name = f'{mod}|{zn}|{mat}|{pc}'
    if zn != '-':                       # own material per zone, so a recolour stays in its zone
        for sl in ob.material_slots:
            if sl.material: sl.material = sl.material.copy(); sl.material.name = f'zone_{zn}_{mat}'
    if not pc.startswith('tpl_'): nodes.setdefault(mod, []).append(ob)

# ---------------------------------------------------------------- clearances
def soup(obs):
    vs, fs = [], []
    for o in obs:
        k = len(vs); vs += [v.co.copy() for v in o.data.vertices]
        fs += [[k + i for i in p.vertices] for p in o.data.polygons]
    return vs, fs
SOUP = {m: soup(o) for m, o in nodes.items()}
TREE = {m: BVHTree.FromPolygons(*s) for m, s in SOUP.items()}
def gap(a, b):
    """(min vertex-to-surface distance in mm, number of intersecting face pairs)"""
    d = min((TREE[b].find_nearest(v, 0.08)[3] or 9 for v in SOUP[a][0]), default=9)
    d2 = min((TREE[a].find_nearest(v, 0.08)[3] or 9 for v in SOUP[b][0]), default=9)
    d = min(d, d2)
    return (None if d > 0.08 else round(d * 1000, 1)), len(TREE[a].overlap(TREE[b]))

# Bolted joints touch by design; anything else that touches is a collision.
SOUP['guards'] = soup([o for o in nodes['fit_mudguards'] if '|guards|' in o.name])   # blades without stays
TREE['guards'] = BVHTree.FromPolygons(*SOUP['guards'])
CHECK = {
    'fit_rack': ['wheels', 'brakes', 'drivetrain', 'saddle', 'guards'],
    'fit_panniers': ['wheels', 'drivetrain', 'frame', 'brakes', 'saddle'],
    'fit_lowrider': ['wheels', 'brakes'],
    'guards': ['wheels', 'brakes', 'frame', 'drivetrain', 'lock'],
    'clipguard': ['wheels', 'brakes'],
}
fit = {'pairs': [], 'numbers': {}}
for a, bs in CHECK.items():
    for b in bs:
        d, hits = gap(a, b)
        fit['pairs'].append({'a': 'fit_mudguards' if a == 'guards' else a, 'b': 'fit_mudguards' if b == 'guards' else b,
                             'gap_mm': 0 if hits else d, 'hits': hits})

def reach(axle, obs, y):               # lowest caliper point over the tyre
    return min(math.hypot(v.co.x - axle.x, v.co.z - axle.z) for o in obs for v in o.data.vertices
               if abs(v.co.y) < y and abs(v.co.x - axle.x) < 0.4)
fit['numbers']['arch_front_mm'] = round((reach(G['FA'], nodes['brakes'], 0.008) - 0.348) * 1000, 1)
fit['numbers']['arch_rear_mm'] = round((reach(G['RA'], nodes['brakes'], 0.008) - 0.348) * 1000, 1)
bag = [v.co for o in nodes['fit_panniers'] for v in o.data.vertices]
heel_x = -(0.170 + 0.190)              # 170 mm crank level + 190 mm pedal axle to heel (approx. EU 43 shoe)
fit['numbers']['heel_gap_mm'] = round((heel_x - max(p.x for p in bag if 0.345 < p.z < 0.42)) * 1000)
os.makedirs(os.path.join(HERE, 'web'), exist_ok=True)
json.dump(fit, open(os.path.join(HERE, 'web', 'fit.json'), 'w'), indent=1)
sc = bpy.context.scene
mm = lambda ps: [[round(c * 1000, 2) for c in p] for p in ps]
rig = {'chain': chain, 'bar': {k: {c: mm(v) for c, v in json.loads(sc['rig_bar_' + k]).items()} for k in 'RL'},
       'cables': json.loads(sc['rig_cables']), 'U': list(G['U']), 'V': list(G['V']), 'N': list(G['N'])}
json.dump(rig, open(os.path.join(HERE, 'web', 'rig.json'), 'w'))
print('FIT', json.dumps(fit))
print('TRIS', sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons),
      'NODES', sum(len(v) for v in nodes.values()))
print('PIECES', sorted({k[3] for k in groups}))
print('STAYS', sorted((k[0], k[2]) for k in groups if not k[3]))
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'web', 'raw.glb'), export_format='GLB', export_texcoords=False,
                          export_animations=False, export_lights=False, export_cameras=False)
