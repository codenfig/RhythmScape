"""Measure alternating palm contact against the deformed drumhead in Blender."""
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
from mathutils import Vector
grid=[1,11,22,33,45,56,69,83,99,116]
accents=[0,.25,.5,.75,1]*2
energy=[.8]*121
end,bass=120,energy
if os.getenv('RS_AUDIO_TEST'):
    from pathlib import Path
    import tempfile
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from timing import fixture
    with tempfile.TemporaryDirectory() as folder:
        path,times=fixture(Path(folder),120,.1,True,'mp3')
        end,bpm,grid,energy,bass,accents=rs.analyse(str(path))
        assert grid==[1+round(t*30) for t in times]
rs.stage.build(s,grid,end,0,False,energy,bass,accents,'AUTO','STAG',character='LUMI')
heads=[ob for ob in s.objects if ob.name.startswith('Hide') and ob.type=='MESH']
assert len(heads)==5
gaps=[]
for n,f in enumerate(grid):
    s.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    for i in range(5):
        mesh=s.objects['Pop crew • %02d'%i].evaluated_get(graph)
        head=min(heads,key=lambda ob:(ob.location-mesh.matrix_world.translation).length).evaluated_get(graph)
        side=1 if n%2==0 else -1
        group=mesh.vertex_groups['Hand'+str(side)].index
        point=min((v.co for v in mesh.data.vertices if any(g.group==group for g in v.groups)),key=lambda v:v.z)
        palm=head.matrix_world.inverted() @ mesh.matrix_world @ point
        ok,hit,_,_=head.ray_cast(palm+Vector((0,0,.1)),(0,0,-1))
        assert ok
        gaps.append((palm.z-hit.z)*head.scale.z)
    s.frame_set(f+2)
    for head in heads:
        resonance=head.data.shape_keys.key_blocks["Resonance"].value
        assert abs(resonance-.18*accents[n])<.0001
print('Strike gap range',min(gaps),max(gaps),flush=True)
assert max(map(abs,gaps))<.001
print('PASS',len(gaps),'drum hits')
rs.unregister()
