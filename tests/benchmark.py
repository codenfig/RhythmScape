"""Opt-in EEVEE benchmark on a generated project. Never saves the blend."""
import bpy
import platform
import statistics
import time

scene=bpy.context.scene
if 'rs_id' not in scene or not scene.sequence_editor:
    raise RuntimeError('Open a generated master scene first')
editor=scene.sequence_editor
tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
concert=next(t.scene for t in tracks if t.type=='SCENE')
if concert.render.engine!='BLENDER_EEVEE_NEXT':
    raise RuntimeError('Expected EEVEE')
print('BENCHMARK',bpy.app.version_string,platform.system(),platform.machine(),
      concert.render.resolution_x,concert.render.resolution_y,
      concert.render.resolution_percentage,concert.eevee.taa_render_samples,
      sum(o.type=='ARMATURE' for o in concert.objects),flush=True)
previous=concert.frame_current
times=[]
try:
    for fraction in (.1,.1,.4,.7,.9):
        concert.frame_set(1+round((concert.frame_end-1)*fraction))
        start=time.monotonic()
        result=bpy.ops.render.render('EXEC_DEFAULT',scene=concert.name,write_still=False)
        assert 'FINISHED' in result
        times.append(time.monotonic()-start)
        print('FRAME',concert.frame_current,round(times[-1],3),flush=True)
    print('MEDIAN excluding warmup',round(statistics.median(times[1:]),3),'seconds')
finally:
    concert.frame_set(previous)
