"""Background render and simulated UI completion/cancellation. Run from the ZIP root."""
import bpy
from pathlib import Path
import subprocess, sys, tempfile, time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import direct
rs.register()
s=bpy.context.scene
opts=bpy.context.window_manager.rhythmscape
s['rs_id']='direct'
s.frame_end=30
r=s.render
r.resolution_x=r.resolution_y=64
r.resolution_percentage=100
r.fps=30
r.image_settings.file_format='FFMPEG'
r.ffmpeg.format='MPEG4'
r.ffmpeg.codec='H264'
r.ffmpeg.audio_codec='AAC'
seq=rs.strips(s.sequence_editor_create())
seq.new_effect('color','COLOR',1,1,frame_end=31)
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    wav=root/'sample.wav'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=1',str(wav)])
    seq.new_sound('audio',str(wav),2,1).sound.pack()
    out=root/'first.mp4'
    r.filepath=str(out)
    direct.start(s,opts)
    assert out.stat().st_size and not direct.busy() and r.filepath==str(out)
    assert opts.result.startswith('Saved ')
    print('PASS direct Blender video and audio')
    for mode in ('cancel','success','race','lost','replaced','changed','broken'):
        opts.ui_language='SW'
        target=root/(mode+'.mp4')
        r.filepath=str(target)
        def launch(*args,**kwargs):
            Path(r.filepath).write_bytes(b'bad' if mode=='broken' else out.read_bytes())
            return {'RUNNING_MODAL'}
        timers=SimpleNamespace(register=lambda *args,**kwargs:None)
        api=SimpleNamespace(ops=SimpleNamespace(render=SimpleNamespace(render=launch)),
            app=SimpleNamespace(timers=timers,background=False,is_job_running=lambda _:False))
        link=direct.os.link
        def interfere(src,dst):
            link(src,dst)
            if mode in ('lost','replaced'):
                dst.unlink()
                if mode=='replaced':dst.write_bytes(b'peer')
        with patch.object(direct,'bpy',api), patch.object(direct.os,'link',interfere):
            direct.start(s,opts)
            direct.complete({'rs_id':'other'})
            assert direct.poll() and not target.exists()
            if mode=='race':target.write_bytes(b'keep')
            if mode=='cancel':direct.cancel(s)
            else:direct.complete(s)
            limit=time.monotonic()+10
            if mode=='changed':
                assert direct.poll()
                direct._job['proc'].wait(timeout=10)
                direct._job['movie'].write_bytes(b'changed')
            while direct.poll():
                assert time.monotonic()<limit
                time.sleep(.02)
        assert not direct.busy() and r.filepath==str(target)
        if mode=='race':
            assert target.read_bytes()==b'keep'
            assert any(p.read_bytes()==out.read_bytes() for p in root.glob('RhythmScape-*/render.mp4'))
        elif mode in ('lost','replaced'):
            assert 'iliyothibitishwa ipo' in opts.result
            assert Path(opts.result.split('ipo ',1)[1]).read_bytes()==out.read_bytes()
            assert target.read_bytes()==b'peer' if mode=='replaced' else not target.exists()
        elif mode=='changed':
            assert not target.exists() and 'imebadilika' in opts.result
        elif mode=='success':
            assert target.read_bytes()==out.read_bytes() and opts.result.startswith('Imehifadhiwa')
        else:
            assert not target.exists() and 'Imehifadhiwa' not in opts.result
        print('PASS',mode,opts.result)
    project=str(root/'output.blend')
    bpy.ops.wm.save_as_mainfile(filepath=project,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=project)
    assert bpy.context.scene.render.filepath==str(target)
    print('PASS reopened output path')
rs.unregister()
