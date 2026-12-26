"""Check all five drummers for leg intersections at 180 BPM."""
import bpy, sys, os
sys.path.insert(0, os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.context.scene
s['rs_outfit']='GALA'
s['rs_rigify']=bool(os.getenv('RS_RIG'))
if s['rs_rigify']:
    import addon_utils
    addon_utils.enable('rigify',default_set=True)
grid=list(range(1,121,10))
energy=[1.0]*121
style=os.getenv('RS_STYLE','CLAP')
rs.stage.build(s,grid,120,0,False,energy,energy,[1.0]*12,style,'STAG',character='LUMI')
lead=s.objects['Pop crew • 12']
from mathutils.bvhtree import BVHTree
graph=bpy.context.evaluated_depsgraph_get()
drums=[ob for ob in s.objects if ob.name.startswith('Stage tom')]
assert len(drums)==5
hits=[]
checks=[]
for i in range(5):
    body=s.objects['Pop crew • %02d'%i]
    drum=min(drums,key=lambda d:(d.location-body.matrix_world.translation).length)
    shell=BVHTree.FromPolygons([drum.matrix_world @ v.co for v in drum.data.vertices],
                               [list(p.vertices) for p in drum.data.polygons])
    groups={body.vertex_groups[part+side].index for part in ('Thigh','Calf') for side in ('1','-1')}
    indices=[v.index for v in body.data.vertices if any(g.group in groups for g in v.groups)]
    remap={v:i for i,v in enumerate(indices)}
    faces=[[remap[j] for j in p.vertices] for p in body.data.polygons if all(j in remap for j in p.vertices)]
    assert faces
    checks.append((i,body,shell,indices,faces))
for f in range(1,121):
    s.frame_set(f)
    for i,body,shell,indices,faces in checks:
        ev=body.evaluated_get(graph)
        legs=BVHTree.FromPolygons([ev.matrix_world @ ev.data.vertices[j].co for j in indices],faces)
        if shell.overlap(legs): hits.append((i,f))
print('Leg-shell intersections',len(hits),hits[:4],flush=True)
assert not hits
rs.unregister()
