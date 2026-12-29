"""Parts you only see once the bike is apart.  Built by export_web.py, not for renders."""
import json, math
import bpy
from mathutils import Vector
from .common import make_mat, cyl, tube, torus, annulus


def build(G):
    alu = make_mat('bare_alu', (0.50, 0.52, 0.54), 0.9, 0.35)
    steel = make_mat('steel', (0.62, 0.64, 0.67), 1.0, 0.22)
    butyl = make_mat('butyl', (0.022, 0.022, 0.025), 0.0, 0.55)
    dark = make_mat('dark_metal', (0.06, 0.062, 0.068), 0.85, 0.36)
    U = G['U']
    # inner tubes; the valve already in the model travels with them
    for tag, C in (('F', G['FA']), ('R', G['RA'])):
        torus(C, 0.327, 0.0125, butyl, axis='Y', name=f'Wheel{tag}_tube', M=96, N=14)
    # bare handlebar under the tape
    for side in 'RL':
        p = json.loads(bpy.context.scene[f'rig_bar_{side}'])
        tube([Vector(v) for v in p['black'] + p['white'][1:]], 0.0118, alu, f'bar_under_{side}', bevel_res=4)
    # fork steerer up through head tube, spacers and stem
    cyl(G['HT_BOT'] - U * 0.012, G['HT_TOP'] + U * 0.040, 0.0142, steel, 'fork_steerer', seg=32)
    # insertion length of the seatpost
    cyl(G['ST_TOP'] - G['V'] * 0.10, G['ST_TOP'] + G['V'] * 0.004, 0.0136, dark, 'seatpost_insert', seg=32)
    # freehub body under the cassette
    RA = G['RA']
    cyl(RA + Vector((0, -0.036, 0)), RA + Vector((0, -0.068, 0)), 0.0168, steel, 'WheelR_freehub', seg=18, smooth_shade=False)
