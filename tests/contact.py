"""High-energy concert test at 180 BPM. Run from checkout or extracted ZIP."""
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
def surface(names):
    ids={lead.vertex_groups[n].index for n in names}
    idx=[v.index for v in lead.data.vertices if any(g.group in ids for g in v.groups)]
    lookup={v:i for i,v in enumerate(idx)}
    faces=[[lookup[i] for i in p.vertices] for p in lead.data.polygons if all(i in lookup for i in p.vertices)]
    assert faces
    return lambda mesh: BVHTree.FromPolygons([mesh.vertices[i].co for i in idx],faces)
cloth=surface(['Fabric'])
legs=surface(['Thigh1','Thigh-1'])
hits={}
hands=[]
for side in (-1,1):
    group=lead.vertex_groups['Hand'+str(side)].index
    hands.append([v.index for v in lead.data.vertices if any(g.group==group for g in v.groups)])
gaps=[]
for f in range(1,121):
    s.frame_set(f)
    mesh=lead.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    pairs=cloth(mesh).overlap(legs(mesh))
    if pairs:hits[f]=set(i//32 for i,j in pairs)
    gap=min(mesh.vertices[i].co.x for i in hands[1])-max(mesh.vertices[i].co.x for i in hands[0])
    gaps.append(gap)
print('skirt overlaps',len(hits),list(hits.items())[:12])
assert not hits, hits
if style=="CLAP":
    assert all(abs(gaps[f-1])<.001 for f in grid), gaps
    assert all(gaps[f+4]>.5 for f in grid)
    assert min(gaps)>-.001
print("PASS",style,"Rigify",s["rs_rigify"])
rs.unregister()
