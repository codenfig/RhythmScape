import os,sys,bpy
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
from rhythmscape import director
rs.register()
s=bpy.context.scene
s['rs_outfit']='GALA'
import addon_utils;addon_utils.enable('rigify',default_set=True);s['rs_rigify']=True
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete()
grid=list(range(1,181,15));e=[.65]*181
plan=director.plan([(0,4,'We explore the forest'),(4,6,'Dance party')],0,180,grid,e)
print(plan,flush=True)
import numpy as np
track=(np.linspace(0,1,180),np.linspace(0,.4,180))
rs.stage.build(s,grid,180,0,False,e,e,[.7]*12,'AUTO','STAG',character=os.getenv('RS_LEAD','MIRA'),companion=True,story=plan,singer="LEAD",singing_track=track)
s.render.resolution_x=480;s.render.resolution_y=270
for f in [1,56,106,130]:
 s.frame_set(f)
 assert s.objects["Pop crew • 07"].hide_render==(f<121)
 y=s.objects['dance • 12'].location.y
 print(f,y,flush=True)
 if f==106:assert y<-4
 if f==130:assert abs(y+3.01)<.01
actors=[o for o in s.objects if o.get('rs_rig')]
assert len(actors)==13
rig=next(o for o in actors if o.name=='Rig • 12')
print(list(rig.pose.bones.keys()),flush=True)
assert rig.pose.bones['Finger0.1'].parent.name=='Hand1'
assert rig.pose.bones['Toe-1'].parent.name=='Shoe-1'
s.frame_set(10)
finger=rig.pose.bones['Finger0.1']
a=finger.rotation_euler.x
assert rig.pose.bones['Head'].matrix.translation.z>1
s.frame_set(18)
assert abs(finger.rotation_euler.x-a)>.001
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
clearance=[]
for f in range(1,181):
    s.frame_set(f)
    mesh=lead.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    clearance.append(lead.data.shape_keys.key_blocks["Knee clearance"].value)
    pairs=cloth(mesh).overlap(legs(mesh))
    count=len(pairs)
    if count:hits[f]=count
print('Collisions',len(hits),sorted(hits.items(),key=lambda pair:-pair[1])[:10],flush=True)
assert not hits and max(clearance)-min(clearance)>.1
soles=[]
for h in (-1,1):
    group=lead.vertex_groups['Shoe'+str(h)].index
    soles.append([v.index for v in lead.data.vertices if any(g.group==group for g in v.groups)])
angles=[]
worst=0
for f in range(1,121):
    s.frame_set(f)
    ev=lead.evaluated_get(bpy.context.evaluated_depsgraph_get())
    levels=[min((ev.matrix_world @ ev.data.vertices[i].co).z for i in ids) for ids in soles]
    worst=max(worst,abs(min(levels)))
    angles.append(rig.pose.bones['Shoe1'].rotation_quaternion.to_euler().x)
print('Ground error',worst,'pitch range',min(angles),max(angles),flush=True)
assert worst<.003 and min(angles)<-.1 and max(angles)>.2
print('PASS Rigify',len(actors))
import tempfile
with tempfile.TemporaryDirectory() as folder:
    path=os.path.join(folder,'rig.blend')
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    s=bpy.context.scene
    s.frame_set(18)
    rig=s.objects['Rig • 12']
    assert rig.pose.bones['Head'].matrix.translation.z>1
    assert abs(rig.pose.bones['Finger0.1'].rotation_euler.x-a)>.001
    face=s.objects["Pop crew • 12"].data.shape_keys.key_blocks
    assert abs(face["Sing • close"].value-(1-track[0][17]))<.001
    assert abs(face["Gaze horizontal"].value)>.05
    s.frame_set(91)
    assert face["Blink"].value>.99 and abs(face["Gaze vertical"].value)<.001
    s.frame_set(130)
    assert face["Smile corners"].value>.9
    print("PASS gaze, blink, smile and vocals",flush=True)
    s.frame_set(18)
    print('PASS reopen',flush=True)
if '--render-test' in sys.argv:
    s.render.engine='CYCLES'
    s.cycles.samples=6
    s.cycles.use_denoising=False
    s.cycles.max_bounces=1
    s.render.filepath=os.path.abspath('rigcheck.png')
    bpy.ops.render.render(write_still=True)
