"""Render isolated side views for inspection. Set RS_SIDE to a new output directory."""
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
from mathutils import Vector
from pathlib import Path
folder=Path(os.environ.get('RS_SIDE','side')).resolve()
folder.mkdir(exist_ok=True)
cam=bpy.data.objects.new('Profile',bpy.data.cameras.new('Profile'))
s.collection.objects.link(cam)
s.camera=cam
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.use_denoising=False
s.render.resolution_x=288
s.render.resolution_y=352
s.render.resolution_percentage=100
for i in (2,12):
    actor=s.objects['Pop crew • %02d'%i]
    for ob in s.objects:
        if ob.type=='MESH':
            ob.hide_render=ob!=actor and not (i==2 and ob.name in ('Stage tom.002','Hide.002'))
    for f in (1,4,6,9):
        s.frame_set(f)
        center=actor.matrix_world @ Vector((0,-.15,1))
        cam.location=center+Vector((3.6,-1.65,.4))*actor.matrix_world.to_scale().x
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(folder/f'{i:02}-{f}.png')
        bpy.ops.render.render(write_still=True)
rs.unregister()
