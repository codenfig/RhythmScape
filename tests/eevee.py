"""Render two actual portrait performance frames from the installed archive."""
import bpy, json, os, platform, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, os.getcwd())
import rhythmscape as rs

def report(**fields):
    print('RS_RENDER '+json.dumps(fields), flush=True)

report(blender=bpy.app.version_string, system=platform.system(), architecture=platform.machine(),
       graphics=rs.studio.graphics_info())
if os.getenv('RS_REQUIRE_45','1')=='1' and bpy.app.version[:2]!=(4,5):
    raise RuntimeError('Blender 4.5 LTS required for this test')
rs.register()
scene=bpy.context.scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
scene['rs_shape']='TALL'
scene['rs_outfit']='TRAIL'
grid=list(range(1,181,15))
from rhythmscape.singing import cues
guide=Path.cwd()/'vocal-test.json'
guide.write_text(json.dumps({'mouthCues':[
    dict(start=2.4,end=3.5,value='D'),dict(start=3.5,end=4.1,value='F')]}))
track=cues(None,guide,210,30)
profile=os.getenv('RS_BENCH_PROFILE')
samples,crowd=2,0
if profile:
    opts=bpy.context.window_manager.rhythmscape
    opts.budget,opts.samples,opts.crowd=profile,'16',13
    samples,crowd=rs.studio.budget(opts)
    report(profile=profile,effective=rs.studio.effective_profile(opts),samples=samples,
           spectators=crowd,requested_samples=16,requested_spectators=13,
           threads=scene.render.threads,version=rs.bl_info['version'])
else:
    report(effective='SMOKE',samples=samples,spectators=crowd,requested_samples=samples,
           requested_spectators=crowd,threads=scene.render.threads,version=rs.bl_info['version'])
started=time.monotonic()
rs.stage.build(scene,grid,180,crowd,False,[.8]*181,[.6]*181,[.7]*len(grid),
               'STEP','FALLS',character='MIRA',singer='LEAD',singing_track=track)
report(build_seconds=round(time.monotonic()-started,3),objects=len(scene.objects))
r=scene.render
assert r.engine=='BLENDER_EEVEE_NEXT'
r.resolution_x,r.resolution_y,r.resolution_percentage=180,320,100
scene.camera.data.sensor_fit='VERTICAL'
scene.camera.data.sensor_height=25
scene.eevee.taa_render_samples=samples
r.image_settings.file_format='PNG'
frames=[]
for f in (65,86):
    scene.frame_set(f)
    lead=scene.objects['Pop crew • 12']
    keys=lead.data.shape_keys.key_blocks
    assert abs(keys['Sing • close'].value-(1-track[0][f-1]))<.001
    assert abs(keys['Sing • round'].value-track[1][f-1])<.001
    assert abs(lead.parent.rotation_euler.z)<.1
    path=Path.cwd()/f'check-{f}.png'
    r.filepath=str(path)
    start=time.monotonic()
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
    render_seconds=time.monotonic()-start
    image=bpy.data.images.load(str(path),check_existing=False)
    assert tuple(image.size)==(180,320)
    rgb=np.array(image.pixels[:]).reshape(-1,4)[:,:3]
    bpy.data.images.remove(image)
    assert np.isfinite(rgb).all() and rgb.std()>.01, 'Blank or invalid frame'
    frames.append(rgb)
    report(engine=r.engine,frame=f,seconds=round(render_seconds,3),samples=scene.eevee.taa_render_samples,width=r.resolution_x,height=r.resolution_y)
delta=float(np.mean(np.abs(frames[0]-frames[1])))
assert delta>.001, 'Frames unexpectedly similar'
report(mean_change=delta)
rs.unregister()
