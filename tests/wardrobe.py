import sys,os,bpy
from types import SimpleNamespace
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
o=bpy.context.window_manager.rhythmscape
assert o.outfit=='DEFAULT'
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
 if language=='SW':assert 'Mavazi' in seen
print('PASS panel',flush=True)
for name in ['TRAIL','GALA','SPORT']:
 s=bpy.data.scenes.new(name)
 bpy.context.window.scene=s
 s['rs_outfit']=name
 grid=list(range(1,181,15))
 rs.stage.build(s,grid,180,0,False,world='STAG',character='FINN')
 lead=next(obj for obj in s.objects if obj.get('outfit')==name)
 print('PASS',name,len(lead.data.vertices),flush=True)
rs.unregister()
