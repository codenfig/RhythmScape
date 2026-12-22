import os,sys,bpy
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
from rhythmscape import director
rs.register()
s=bpy.context.scene
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete()
grid=list(range(1,181,15));e=[.65]*181
plan=director.plan([(0,4,'We explore the forest'),(4,6,'Dance party')],0,180,grid,e)
print(plan,flush=True)
rs.stage.build(s,grid,180,0,False,e,e,[.7]*12,'AUTO','STAG',character='MIRA',companion=True,story=plan)
s.render.resolution_x=480;s.render.resolution_y=270
for f in [1,56,106,130]:
 s.frame_set(f)
 assert s.objects["Pop crew • 07"].hide_render==(f<121)
 y=s.objects['dance • 12'].location.y
 print(f,y,flush=True)
 if f==106:assert y<-4
 if f==130:assert abs(y+3.01)<.01
