import sys,os,bpy
import numpy as np
from types import SimpleNamespace
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
o=bpy.context.window_manager.rhythmscape
assert o.outfit=='DEFAULT' and not o.custom_colors
o.custom_colors=True
class Layout:
 def __getattr__(self,k):
  return lambda *args,**kwargs:self
 def prop(self,obj,key,**kwargs):
  getattr(obj,key)
  seen.append(kwargs.get('text'))
 def operator(self,*args,**kwargs):
  if args[0]==rs.ChooseTemplate.bl_idname:assert kwargs.get("icon")=="VIEWZOOM"
  seen.append(kwargs.get('text'))
  return self
for language in ['SW','EN']:
 o.ui_language=language
 o.render_open=o.music_open=o.scene_open=o.cast_open=True
 seen=[]
 rs.Panel.draw(SimpleNamespace(layout=Layout()),bpy.context)
 assert ('Tengeneza MP4' if language=='SW' else 'Create MP4') in seen
 assert ('Kitambaa' if language=='SW' else 'Fabric') in seen
 if language=='SW':assert 'Mavazi' in seen
print('PASS panel',flush=True)
for name in ['TRAIL','GALA','SPORT']:
 s=bpy.data.scenes.new(name)
 bpy.context.window.scene=s
 s['rs_outfit']=name
 if name=='SPORT':
  s['rs_fabric']=tuple(o.fabric_color)
  s['rs_trim']=tuple(o.trim_color)
 grid=list(range(1,181,15))
 jaw=np.zeros(180)
 jaw[:60]=.65
 jaw[120:]=.8
 rs.stage.build(s,grid,180,0,False,world='STAG',character='FINN',singer='GROUP',singing_track=(jaw,jaw*.5))
 cast=[obj.data.shape_keys.key_blocks for obj in s.objects if obj.type=='MESH' and obj.data.shape_keys and 'Sing • close' in obj.data.shape_keys.key_blocks]
 assert len(cast)==8
 for keys in cast:
  rest=keys[0].data
  mouth=[i for i,v in enumerate(keys['Sing • round'].data) if abs(v.co.y-rest[i].co.y)>.001]
  assert mouth
  for key in keys:
   if key.name.startswith(('Fabric drift','Hem lift','Sleeve','Locks •')):
    assert all((key.data[i].co-rest[i].co).length<1e-6 for i in mouth),(name,key.name)
 for frame in (1,60,61,90,120,121,180):
  s.frame_set(frame)
  for keys in cast:
   assert abs(keys['Sing • close'].value-(1-jaw[frame-1]))<.001
   assert abs(keys['Sing • round'].value-jaw[frame-1]*.5)<.001
 lead=next(obj for obj in s.objects if obj.get('outfit')==name)
 if name=='SPORT':
  for label,color in [('Lead fabric',o.fabric_color),('Lead trim',o.trim_color)]:
   m=lead.data.materials[label]
   assert tuple(m.diffuse_color[:3])==tuple(color)
   assert any(poly.material_index==lead.data.materials.find(label) for poly in lead.data.polygons)
 print('PASS',name,len(lead.data.vertices),flush=True)
 if os.environ.get('RS_PORTRAITS'):
  from mathutils import Vector
  s.frame_set(18)
  for ob in s.objects:
   if ob.type=='MESH' and ob!=lead: ob.hide_render=True
  body=lead.evaluated_get(bpy.context.evaluated_depsgraph_get())
  points=[body.matrix_world @ Vector(v) for v in body.bound_box]
  center=sum(points,Vector())/8
  height=max(v.z for v in points)-min(v.z for v in points)
  camera=bpy.data.objects.new('Wardrobe camera',bpy.data.cameras.new('Portrait'))
  s.collection.objects.link(camera)
  s.camera=camera
  camera.location=center+Vector((0,-height*1.85,height*.05))
  camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
  s.render.engine='CYCLES'
  s.cycles.samples=4
  s.cycles.use_denoising=False
  s.render.resolution_x=320
  s.render.resolution_y=400
  s.render.resolution_percentage=100
  s.render.filepath=os.path.abspath(os.path.join(os.environ['RS_PORTRAITS'],name+'.png'))
  bpy.ops.render.render(write_still=True)
# Rapid walking cuts with and without garment simulation.
for strength in (0.,1.):
 scene=bpy.data.scenes.new('Sleeves')
 bpy.context.window.scene=scene
 scene['rs_outfit']='TRAIL'
 scene['rs_dynamics']=strength
 scene['rs_wind']=0.
 shots=[(1,'Journey','Verse'),(21,'Love','Verse'),(27,'Journey','Verse'),(47,'Love','Verse')]
 rs.stage.build(scene,[1,16,31,46],60,0,False,world='STAG',character='FINN',story=dict(shots=shots,sections=shots))
 lead=next(obj for obj in scene.objects if obj.get('outfit')=='TRAIL')
 keys=lead.data.shape_keys
 for side in ('-1','1'):
  label='Sleeve '+side
  if not strength:
   assert label not in keys.key_blocks
   continue
  key=keys.key_blocks[label]
  rest=keys.key_blocks[0].data
  curve=keys.animation_data.action.fcurves.find(key.path_from_id('value'))
  for cut in (20,26,46):
   assert curve.evaluate(cut)==curve.evaluate(cut+.75)
   assert abs(curve.evaluate(cut+1))<1e-5
  assert max(abs(curve.evaluate(f)) for f in range(28,46))>.001
  for part in ('Arm','Forearm'):
   group=lead.vertex_groups[part+side].index
   ids=[v.index for v in lead.data.vertices if any(g.group==group for g in v.groups)]
   shifts=[(key.data[i].co-rest[i].co).length for i in ids]
   assert .0079<max(shifts)<.0091
   for i,d in zip(ids,shifts):
    if rest[i].co.y<.001 or (part=='Arm' and rest[i].co.y>.25):
     assert d<1e-6
print('PASS Trail sleeve anchors, recovery after rapid cuts and disabled dynamics')
import addon_utils
addon_utils.enable('rigify',default_set=True)
def clearance(style,rigged):
    scene=bpy.data.scenes.new('Cuff clearance')
    bpy.context.window.scene=scene
    scene['rs_outfit']='TRAIL'
    scene['rs_rigify']=rigged
    scene['rs_wind']=1.5
    scene['rs_dynamics']=1.35
    shots=[(1,'Journey','Verse'),(61,'Love','Verse'),(91,'Party','Verse')]
    if style=='CLAP':
        rs.stage.build(scene,list(range(1,121,15)),120,0,False,style=style,world='STAG',character='FINN',story=dict(shots=shots,sections=shots))
    else:
        rs.stage.build(scene,list(range(1,49,10)),48,0,False,[1.]*49,[1.]*49,[1.]*5,style=style,world='STAG',character='FINN')
    lead=next(obj for obj in scene.objects if obj.get('outfit')=='TRAIL')
    def members(names):
        groups={lead.vertex_groups[n].index for n in names if n in lead.vertex_groups}
        return [v.index for v in lead.data.vertices if any(g.group in groups for g in v.groups)]
    for side in ('-1','1'):
        arm=members(['Forearm'+side])
        hand=members(['Hand'+side,'Thumb'+side]+['Finger%d.%s'%(n,side) for n in range(4)])
        rest=lead.data.vertices
        def ring(y):
            return [i for i in arm if abs(rest[i].co.y-y)<1e-5]
        rim=ring(rs.dynamics.TRAIL_TRIM_END)
        elbow=ring(0)
        assert rim and elbow and hand
        gaps=[]
        times=range(1,121) if style=='CLAP' else np.arange(1,48.01,.5)
        for frame in times:
            scene.frame_set(int(frame),subframe=float(frame%1))
            obj=lead.evaluated_get(bpy.context.evaluated_depsgraph_get())
            def coords(ids):
                return np.array([obj.matrix_world @ obj.data.vertices[i].co for i in ids])
            center=coords(rim).mean(0)
            axis=center-coords(elbow).mean(0)
            axis/=np.linalg.norm(axis)
            gaps.append(((coords(hand)-center)@axis).min())
        print('Clearance',style,rigged,side,min(gaps),sum(g<0 for g in gaps),flush=True)
        assert min(gaps)>.005,(side,min(gaps))

clearance('CLAP',True)
for style in ('WAVE','SHUFFLE'):
    for rigged in (False,True):
        clearance(style,rigged)
rs.unregister()
