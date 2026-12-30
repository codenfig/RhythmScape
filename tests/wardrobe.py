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
rs.unregister()
