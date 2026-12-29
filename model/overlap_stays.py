"""Which parts cut into the stays and dropouts?  ./bz.sh overlap_stays.py"""
import bpy, os
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rc100.blend'))
dg = bpy.context.evaluated_depsgraph_get()
def tree(o):
    e = o.evaluated_get(dg); m = e.to_mesh()
    if not m or not m.polygons: return None
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in m.vertices], [p.vertices[:] for p in m.polygons])
T = {o.name: tree(o) for o in bpy.data.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render}
for a in T:
    if a.split('.')[0] in ('chainstay', 'seatstay', 'rear_dropout', 'cs_bridge') and T[a]:
        print('CUT', a, {b: len(T[a].overlap(t)) for b, t in T.items() if t and b != a and T[a].overlap(t)})
