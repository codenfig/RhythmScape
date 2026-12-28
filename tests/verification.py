"""Exercise FFmpeg logs, timer sampling and bilingual panel text in Blender."""
import bpy, sys, tempfile, subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import direct, progress

rs.register()
s=bpy.context.scene
s['rs_id']='verify'
o=bpy.context.window_manager.rhythmscape
class Layout:
    def __getattr__(self,key):
        return lambda *a,**k:self
    def label(self,**kw):
        seen.append(kw.get('text'))
    def progress(self,**kw):
        seen.append((kw['factor'],kw['text']))
    def operator(self,*a,**kw):
        return self

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    log=root/'progress'
    s['rs_output']=str(root/'out.mp4')
    with log.open('wb') as stream:
        subprocess.run([rs.delivery.ffmpeg(),'-nostdin','-v','error','-progress','pipe:1',
            '-f','lavfi','-i','color=size=64x64:duration=1:rate=30','-f','null','-'],
            stdout=stream,check=True)
    assert direct.decoded_frames(log)==30
    log.write_bytes(b'x'*9000+b'\nframe= 25\r\nframe=90')
    assert direct.decoded_frames(log)==25
    direct._job.update(proc=SimpleNamespace(poll=lambda:None),movie=root/'render.mp4',
                       id='verify',frames=100,since=10,audio_check=root/'check.pcm')
    assert direct.poll()==.3
    log.write_bytes(b'frame=2\n')
    assert direct.poll()==.3
    assert direct.summary({'rs_id':'other'}) is None
    with patch.object(direct.time,'monotonic',return_value=15):
        for lang in ('EN','SW'):
            o.ui_language=lang
            seen=[]
            rs.Panel.draw(SimpleNamespace(layout=Layout()),bpy.context)
            assert (.25,'Fremu 25/100' if lang=='SW' else '25/100 frames') in seen,seen
            assert ('Muda uliobaki 0:00:15' if lang=='SW' else 'ETA 0:00:15') in seen
    other=s.copy()
    direct._job.update(master=s,status='')
    assert direct.summary(other) is None
    direct.cancel(other)
    assert direct._job['status']==''
    direct.complete(s)
    assert direct._job['status']=='done'
    direct._job.clear()
    progress.start(s,10)
    assert progress.summary(s,True)[2]=='Inaunda fremu'
    assert progress.summary(other) is None
    progress.written(other)
    progress.finished(other)
    assert progress.current(s) and not progress._state['written']
    bpy.context.window.scene=other
    original=(s['rs_id'],s['rs_output'],s.render.filepath)
    (root/'out-copy-001.mp4').write_bytes(b'existing')
    peer=s.copy()
    peer['rs_output']=str(root/'out-copy-002.mp4')
    assert rs.delivery.shared_destination(other)
    other.render.image_settings.file_format='FFMPEG'
    old_path=other.render.filepath
    with patch.object(rs.delivery,'validate_output',side_effect=ValueError('offline')):
        try:rs.delivery.separate_destination(other)
        except ValueError:pass
        else:raise AssertionError('Offline destination accepted')
    assert (other['rs_id'],other['rs_output'],other.render.filepath)==(*original[:2],old_path)
    assert bpy.ops.rhythmscape.delivery(separate=True)=={'FINISHED'}
    assert other['rs_output']==other.render.filepath==str(root/'out-copy-003.mp4')
    assert other['rs_id']!=s['rs_id'] and not rs.delivery.shared_destination(other)
    assert (s['rs_id'],s['rs_output'],s.render.filepath)==original
    assert (root/'out-copy-001.mp4').read_bytes()==b'existing'
    peer.render.image_settings.file_format='PNG'
    rs.delivery.separate_destination(peer)
    assert peer['rs_id'] in peer.render.filepath and peer.render.filepath.endswith('f######')
    bpy.data.scenes.remove(peer)
    assert bpy.ops.rhythmscape.delivery(fresh=True)=={'FINISHED'}
    bpy.context.window.scene=s
    assert progress.current(s)
    bpy.data.scenes.remove(other)
    progress.cancelled(s)
    assert progress.summary(s,True)[2].startswith('Imesimama')
    old=s['rs_id']
    assert bpy.ops.rhythmscape.delivery(fresh=True)=={'FINISHED'}
    assert s['rs_id']!=old and not progress._state
    progress.reset()
    root=root/'original'
    root.mkdir()
    (root/'out-copy-001.mp4').write_bytes(b'existing')
    s['rs_output']=str(root/'out.mp4')
    project=str(root/'copies.blend')
    rs.strips(s.sequence_editor_create()).new_effect('color','COLOR',1,1,frame_end=3)
    s.frame_end=s['rs_end']=2
    s.render.fps=30
    s.render.resolution_x=s.render.resolution_y=64
    s.render.resolution_percentage=100
    s.use_fake_user=True
    bpy.ops.wm.save_as_mainfile(filepath=project)
    copy=s.copy()
    copy.use_fake_user=True
    copy['rs_output']='//sub/../out.mp4'
    assert rs.delivery.shared_destination(s)
    peer=s.copy()
    peer['rs_output']='//out-copy-002.mp4'
    assert rs.delivery.separate_destination(copy)==root/'out-copy-003.mp4'
    assert copy['rs_output']=='//out-copy-003.mp4'
    bpy.data.scenes.remove(peer)
    s['rs_output']='//out.mp4'
    expected={}
    for index,scene in enumerate((s,copy),1):
        out,folder=rs.delivery.job(scene)
        assert folder.parent==root
        png=folder/f'f{index:06d}.png'
        png.write_bytes(rs.delivery._probe_png())
        assert rs.delivery.prepare(scene,folder,True)==1
        assert scene.render.filepath.startswith('//')
        expected[scene.name]=(scene['rs_id'],out,folder,png)
    assert len({item[2] for item in expected.values()})==2
    bpy.ops.wm.save_as_mainfile(filepath=project)
    moved=root.rename(root.parent/'moved')
    bpy.ops.wm.open_mainfile(filepath=str(moved/'copies.blend'))
    for name,(uid,out,folder,png) in expected.items():
        out,folder=moved/out.name,moved/folder.name
        png=folder/png.name
        restored=bpy.data.scenes[name]
        assert restored['rs_id']==uid and rs.delivery.job(restored)==(out,folder)
        assert not rs.delivery.shared_destination(restored)
        assert rs.delivery.prepare(restored,folder,False)==1
        assert list(folder.iterdir())==[png] and png.read_bytes()==rs.delivery._probe_png()
        assert rs.delivery.prepare(restored,folder,True)==1
        bpy.ops.render.render(animation=True,scene=name)
        assert rs.delivery.prepare(restored,folder,False)==0
        assert png.read_bytes()==rs.delivery._probe_png() and not root.exists()
    print('PASS relative aliases, reserved names and distinct PNG caches after reload')
rs.unregister()
print('PASS FFmpeg progress, partial writes, scene isolation and bilingual ETA')
