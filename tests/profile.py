"""blender -b --factory-startup --python-exit-code 1 -P tests/profile.py"""
from pathlib import Path
import bpy, sys, tempfile, subprocess, time, platform
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
rs.register()
opts=bpy.context.window_manager.rhythmscape
opts.samples='16'
opts.crowd=13
opts.size='1080'
opts.aspect='TALL'
assert rs.studio.budget(opts)==(16,13)
opts.budget='AUTO'
for system,arch,expected in [('Darwin','x86_64',(4,4)),('Darwin','arm64',(16,13)),('Linux','x86_64',(16,13))]:
    with patch.object(platform,'system',return_value=system),patch.object(platform,'machine',return_value=arch):
        assert rs.studio.budget(opts)==expected
opts.budget='LIGHT'
opts.samples='1'
opts.crowd=0
assert rs.studio.budget(opts)==(1,0)
opts.samples='16'
opts.crowd=13
opts.singing='OFF'
opts.world='STAG'
sizes=[]
with tempfile.TemporaryDirectory() as folder:
    path=str(Path(folder)/'song.wav')
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=6',path])
    grid=list(range(1,181,15))
    e=[.7]*181
    for mode in ['CUSTOM','LIGHT']:
        opts.budget=mode
        opts.output=str(Path(folder)/(mode+'.mp4'))
        start=time.monotonic()
        master=rs.generate(bpy.context,opts,path,180,120,grid,e,e,[.75]*12)
        editor=master.sequence_editor
        tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
        child=next(t.scene for t in tracks if t.type=='SCENE')
        samples,crowd=rs.studio.budget(opts)
        for scene in (master,child):
            assert scene.eevee.taa_render_samples==samples
            assert (scene.render.resolution_x,scene.render.resolution_y)==(1080,1920)
        assert sum(o.type=='ARMATURE' for o in child.objects)==13+crowd
        assert opts.samples=='16' and opts.crowd==13
        sizes.append(sum(len(o.data.vertices) for o in child.objects if o.type=='MESH'))
        print(mode,sizes[-1],round(time.monotonic()-start,2),flush=True)
assert sizes[1]<sizes[0]
rs.unregister()
print('PASS profile')
