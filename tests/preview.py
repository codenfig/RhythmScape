"""Run in Blender background mode from the repository root."""
from unittest.mock import patch, Mock
import errno
import bpy, tempfile, sys, subprocess, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
rs.register()
report = rs.studio.checks()
assert 'FFmpeg ready (MP4 H.264/AAC)' in report and rs.studio.ffmpeg() in report, report
with patch.object(rs.studio,'ffmpeg',return_value='/missing/tools/ffmpeg'), patch.object(
        rs.studio.shutil,'which',return_value='/bin/ffprobe'), patch.object(
        subprocess,'run',return_value=subprocess.CompletedProcess([],0,stdout=b'')):
    assert 'ffprobe found' in rs.studio.checks()
encoders = subprocess.CompletedProcess([],0,stdout=b' V..... libx264\n A..... aac\n')
failure = subprocess.CalledProcessError(1,'ffmpeg')
for sw, expected in [(False,'MP4 decode test failed'),(True,'kusoma MP4')]:
    with patch.object(subprocess,'run',side_effect=[encoders,encoders,failure]):
        report = rs.studio.checks(sw)
        assert expected in report and 'ready' not in report and 'tayari' not in report
with patch.object(subprocess,'run',side_effect=[encoders,subprocess.TimeoutExpired('ffmpeg',10)]):
    assert 'encode test timed out' in rs.studio.checks()
with patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,stdout=b' V..... libx264\n')):
    assert 'FFmpeg missing aac' in rs.studio.checks()
print('PASS local MP4 round trip and simulated setup failures')
with tempfile.TemporaryDirectory() as folder:
    opts=bpy.context.window_manager.rhythmscape
    opts.result='/Users/private/track.wav'
    for lang in ('EN','SW'):
        opts.ui_language=lang
        path=Path(folder)/lang
        with patch.object(rs.studio,'graphics_info',return_value='METAL • /Users/private/device'), patch.object(
                rs.studio,'ffmpeg',side_effect=PermissionError('/Users/private/ffmpeg')):
            assert bpy.ops.rhythmscape.export_setup(filepath=str(path))=={'FINISHED'}
        target=path.with_suffix('.json')
        saved=target.read_bytes()
        doc=json.loads(saved)
        assert doc['language']==lang and b'private' not in saved and 'METAL' in doc['diagnostics']
        assert ('Ruhusa' if lang=='SW' else 'Permission denied') in doc['diagnostics']
        with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('/Users/private/ffmpeg')):
            assert 'private' not in json.dumps(rs.studio.setup_report(opts))
            assert bpy.ops.rhythmscape.export_setup(filepath=str(target))=={'CANCELLED'}
        assert target.read_bytes()==saved
        op=Mock()
        selector=Mock()
        assert rs.studio.ExportSetup.invoke(op,selector,None)=={'RUNNING_MODAL'}
        selector.window_manager.fileselect_add.assert_called_once_with(op)
        with patch.object(rs.studio,'setup_report',return_value={}) as probe:
            for op.filepath in ('', ' ', folder, str(path/'offline'/'test'), str(target)):
                assert rs.studio.ExportSetup.execute(op,bpy.context)=={'CANCELLED'}
            probe.assert_not_called()
            op.filepath=str(Path(folder)/'retry.json')
            for code,en,sw in ((errno.EIO,'Reconnect','Unganisha'),(errno.EACCES,'writable','ruhusa'),
                               (errno.ENOSPC,'Free disk','Ongeza')):
                with patch.object(rs.studio.os,'fsync',side_effect=OSError(code,'private')):
                    assert rs.studio.ExportSetup.execute(op,bpy.context)=={'CANCELLED'}
                message=op.report.call_args.args[1]
                assert (sw if lang=='SW' else en) in message and 'private' not in message
                assert not Path(op.filepath).exists()
            assert rs.studio.ExportSetup.execute(op,bpy.context)=={'FINISHED'}
            Path(op.filepath).unlink()
    opts.ui_language='EN'
    opts.result=''
    public=rs.studio.setup_report(opts)
    assert rs.studio.ffmpeg() not in public['diagnostics'] and 'FFmpeg ready' in public['diagnostics']
print('PASS local bilingual diagnostic export, private path exclusion and overwrite protection')
s=bpy.context.scene
s.render.resolution_x=1080
s.render.resolution_y=1920
s.render.fps=30
s.frame_end=100
s.frame_set(1)
s.timeline_markers.new('Lead singer',frame=9)
s.timeline_markers.new('Action • Rain',frame=32)
other=bpy.data.scenes.new('Destination')
other.frame_end=10
editor=s.sequence_editor_create()
tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
cut=tracks.new_scene('Location 2',other,4,56)
assert bpy.ops.rhythmscape.next_cue()=={'FINISHED'} and s.frame_current==32
assert rs.studio.next_cue(s)==56
cut.mute=True
assert rs.studio.next_cue(s) is None
tracks.remove(cut)
bpy.data.scenes.remove(other)
s.sequence_editor_clear()
ed=s.sequence_editor_create()
seq=ed.strips if hasattr(ed,'strips') else ed.sequences
seq.new_effect('color','COLOR',1,1,frame_end=101)
with tempfile.TemporaryDirectory() as temp:
    out=Path(temp)/'final.mp4'
    out.write_bytes(b'keep')
    audio=Path(temp)/'test.wav'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=4',str(audio)])
    seq.new_sound('audio',str(audio),2,1).sound.pack()
    s['rs_output']=str(out)
    original=s.render.filepath
    from time import monotonic
    from contextlib import redirect_stdout
    from io import StringIO
    group = seq.new_meta('Motion',3,1)
    seq['color'].move_to_meta(group)
    group.frame_final_duration = 100
    driver = group.transform.driver_add('offset_x')
    driver.driver.expression = 'frame * 2'
    s['rs_id'] = 'preview-test'
    variable=driver.driver.variables.new()
    variable.name='factor'
    variable.type='SINGLE_PROP'
    target=variable.targets[0]
    target.id_type='SCENE'
    target.id=s
    target.data_path='["gone"]'
    driver.driver.expression='frame * factor'
    for sw,word in ((False,'Restore'),(True,'Rejesha')):
        try:rs.studio.check_movies(s,sw)
        except ValueError as exc:
            assert all(x in str(exc) for x in (word,'Motion','factor')),exc
        else:raise AssertionError('Unresolved driver input accepted')
    try:rs.studio.preview(s,sw=True)
    except ValueError as exc:assert 'Rejesha' in str(exc) and 'factor' in str(exc)
    else:raise AssertionError('Preview ignored missing driver input')
    assert out.read_bytes()==b'keep'
    driver.driver.expression='frame * 2'
    rs.studio.check_movies(s)
    driver.driver.expression='frame * factor'
    driver.mute=True
    rs.studio.check_movies(s)
    driver.mute=False
    group.mute=True
    rs.studio.check_movies(s)
    group.mute=False
    rs.studio.check_movies(s,start=101,stop=110)
    with patch.object(rs.delivery,'cached_frame',return_value=True):
        rs.studio.check_movies(s,cache=Path(temp))
    if hasattr(target,'use_fallback_value'):
        target.use_fallback_value=True
        rs.studio.check_movies(s)
        target.use_fallback_value=False
    target.data_path='frame_start'
    rs.studio.check_movies(s)
    driver.driver.expression='frame * 2'
    driver.driver.variables.remove(variable)
    still=Path(temp)/'cover.png'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','color=blue:s=64x64',
                           '-frames:v','1','-threads','1',str(still)])
    cover=seq.new_image('Cover',str(still),4,32)
    cover.frame_final_duration=20
    rs.studio.check_movies(s)
    saved=still.read_bytes()
    still.unlink()
    rs.studio.check_movies(s,start=52)
    cover.mute=True
    rs.studio.check_movies(s)
    cover.mute=False
    for sw,word in ((False,'Restore'),(True,'Rejesha')):
        try:rs.studio.preview(s,sw=sw)
        except ValueError as exc:assert word in str(exc) and still.name in str(exc),exc
        else:raise AssertionError('Offline cover accepted')
        assert out.read_bytes()==b'keep'
    still.write_bytes(b"")
    try:rs.studio.check_movies(s)
    except ValueError as exc:assert still.name in str(exc)
    else:raise AssertionError("Empty cover accepted")
    with patch.object(rs.delivery,"cached_frame",return_value=True):
        rs.studio.check_movies(s,cache=Path(temp))
    still.write_bytes(saved)
    rs.studio.check_movies(s)
    still.write_bytes(b'not an image')
    try:rs.studio.check_movies(s)
    except ValueError as exc:assert still.name in str(exc)
    else:raise AssertionError('Corrupt cover accepted')
    still.write_bytes(saved)
    def bind_images(name):
        folder=Path(temp)/name
        folder.mkdir()
        def check():
            rs.delivery.check_cache_inputs(s,seq['audio'].sound,folder,False,initialize=True)
        check()
        assert str(temp).encode() not in (folder/'inputs-v1.json').read_bytes()
        return check
    def reject_images(check):
        try:check()
        except ValueError as exc:assert 'cache' in str(exc)
        else:raise AssertionError('Stale images accepted')
    check_cover=bind_images('cover-cache')
    for owner,field,new in ((cover.transform,'offset_x',4),(cover.crop,'max_y',5),
                            (cover,'blend_alpha',0.4),(cover,'use_flip_y',True)):
        old=getattr(owner,field)
        setattr(owner,field,new)
        reject_images(check_cover)
        setattr(owner,field,old)
        check_cover()
    replacement=subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i',
        'color=red:s=64x64','-frames:v','1','-threads','1','-c:v','png','-f','image2pipe','-'])
    still.write_bytes(replacement)
    rs.studio.check_movies(s)
    reject_images(check_cover)
    still.write_bytes(saved)
    check_cover()
    seq.remove(cover)
    second=Path(temp)/'second.png'
    second.write_bytes(saved)
    sequence=seq.new_image('Sequence',str(still),4,32)
    sequence.elements.append(second.name)
    sequence.frame_final_duration=2
    assert sequence.strip_elem_from_frame(33).filename==second.name
    rs.studio.check_movies(s)
    check_sequence=bind_images('sequence-cache')
    sequence.transform.rotation=0.3
    reject_images(check_sequence)
    sequence.transform.rotation=0
    check_sequence()
    sequence.use_reverse_frames=True
    reject_images(check_sequence)
    second.unlink()
    rs.studio.check_movies(s,start=33)
    try:rs.studio.check_movies(s,stop=33)
    except ValueError as exc:assert second.name in str(exc)
    else:raise AssertionError('Missing reversed frame accepted')
    sequence.use_reverse_frames=False
    check_sequence()
    second.write_bytes(replacement)
    reject_images(check_sequence)
    second.unlink()
    rs.studio.check_movies(s,stop=33)
    try:rs.studio.check_movies(s,True,start=33)
    except ValueError as exc:assert second.name in str(exc) and 'Rejesha' in str(exc)
    else:raise AssertionError('Missing sequence element accepted')
    second.write_bytes(saved)
    still.unlink()
    with patch.object(rs.delivery,'cached_frame',side_effect=lambda path,*args:path.name=='f000032.png'):
        rs.studio.check_movies(s,cache=Path(temp))
    seq.remove(sequence)
    still.write_bytes(saved)
    long_strip=seq.new_image('Long',str(still),4,1)
    for i in range(1,600):
        item=Path(temp)/f'frame{i}.png'
        item.write_bytes(saved)
        long_strip.elements.append(item.name)
    long_strip.frame_final_duration=600
    s.frame_end=600
    scan=bind_images('long-cache')
    start_scan=monotonic()
    scan()
    print('600 image sequence scan seconds',monotonic()-start_scan)
    item.write_bytes(replacement)
    reject_images(scan)
    seq.remove(long_strip)
    s.frame_end=100
    handlers = list(bpy.app.handlers.render_post)
    started = monotonic()
    log = StringIO()
    with redirect_stdout(log):
        draft=rs.studio.preview(s)
    print('PASS 60-frame driven preview seconds',monotonic()-started,log.getvalue())
    assert 'Preview 10/60 • ETA' in log.getvalue() and 'Preview 60/60' in log.getvalue()
    assert list(bpy.app.handlers.render_post)==handlers

    def interrupt(*args,scene,**kwargs):
        copy = bpy.data.scenes[scene]
        assert 'rs_id' not in copy
        assert len(bpy.app.handlers.render_post)==len(handlers)+1
        return {'CANCELLED'}
    from types import SimpleNamespace
    api=SimpleNamespace(app=bpy.app,data=bpy.data,context=bpy.context,
                        ops=SimpleNamespace(render=SimpleNamespace(render=interrupt)))
    with patch.object(rs.studio,'bpy',api):
        try:rs.studio.preview(s,sw=True)
        except ValueError as exc:assert 'Onyesho' in str(exc)
        else:raise AssertionError('Cancellation ignored')
    assert list(bpy.app.handlers.render_post)==handlers
    assert s['rs_id']=='preview-test' and driver.driver.expression=='frame * 2'
    assert list(Path(temp).glob('final-preview-*'))==[draft]
    scenes=set(bpy.data.scenes)
    def disconnect(scene,sw):
        Path(scene.render.filepath).parent.rmdir()
        return {'FINISHED'}
    for sw in (True,False):
        with patch.object(rs.studio,'_render_preview',side_effect=disconnect) as render:
            try:rs.studio.preview(s,sw)
            except ValueError as exc:assert ('Unganisha' if sw else 'Reconnect') in str(exc)
            else:raise AssertionError('Lost preview folder ignored')
            render.assert_called_once()
        warnings=[]
        with patch.object(rs.studio,'_render_preview',return_value={'CANCELLED'}), patch.object(
                rs.studio.shutil,'rmtree',side_effect=OSError(errno.EIO,'offline')):
            try:rs.studio.preview(s,sw,notices=warnings)
            except ValueError as exc:assert 'CANCELLED' in str(exc)
            else:raise AssertionError('Cancellation hidden')
        assert len(warnings)==1 and ('muda' if sw else 'temporary') in warnings[0]
        assert set(bpy.data.scenes)==scenes and list(bpy.app.handlers.render_post)==handlers
        assert list(Path(temp).glob('final-preview-*'))==[draft]
    group.transform.driver_remove('offset_x')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(draft)]))
    v,a=info['streams']
    assert (v['width'],v['height'],v['nb_frames'],a['codec_name'])==(360,640,'60','aac')
    assert out.read_bytes()==b'keep' and s.render.filepath==original and s.frame_current==32
    assert s.frame_end==100 and len(bpy.data.scenes)==1
    print('PASS portrait preview')

    with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
        rs.studio.validate_preview(draft,60,True)
    with patch.object(rs.studio,"ffmpeg",side_effect=rs.studio.FFmpegPermissionError("blocked")):
        rs.studio.validate_preview(draft,60,True)
    s.frame_set(100)
    short=rs.studio.preview(s)
    rs.studio.validate_preview(short,1,True)
    fast=Path(temp)/'fast.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(short),'-c','copy','-movflags','+faststart',str(fast)],check=True)
    cut=Path(temp)/'truncated.mp4'
    exe=rs.studio.ffmpeg()
    for sw in (False,True):
        with patch.object(rs.studio,'ffmpeg',return_value=exe), patch.object(
                rs.studio.subprocess,'run',side_effect=subprocess.TimeoutExpired('ffmpeg',30)):
            try:rs.studio.validate_preview(short,1,True,sw=sw)
            except ValueError as exc:assert ('umeisha' if sw else 'timed out') in str(exc)
            else:raise AssertionError('Timeout ignored')
        for source in (short,fast):
            cut.write_bytes(source.read_bytes()[:-1])
            for native in (False,True):
                with patch.object(rs.studio,'ffmpeg',return_value=exe,side_effect=ValueError('missing') if native else None):
                    assert rs.studio.validate_preview(source,1,True,sw=sw)==native
                    try:rs.studio.validate_preview(cut,1,True,sw=sw)
                    except ValueError as exc:assert ('haijakamilika' if sw else 'Incomplete') in str(exc)
                    else:raise AssertionError('Accepted truncated MP4')
    s.frame_set(32)
    silent=Path(temp)/'silent.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(draft),'-an','-c:v','copy',str(silent)],check=True)
    late=Path(temp)/'late.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(draft),'-c:v','copy',
                    '-af','apad=pad_dur=0.4','-ar','44100','-c:a','aac',str(late)],check=True)
    for sw in (False,True):
        try:rs.studio.validate_preview(late,60,True,sw=sw)
        except ValueError as exc:assert ('inaendelea' if sw else 'extends beyond') in str(exc),exc
        else:raise AssertionError('Accepted an audio-only tail')
    early=Path(temp)/'early.mp4'
    subprocess.run(['ffmpeg','-v','error','-i',str(draft),'-c:v','copy',
                    '-af','atrim=duration=0.5','-c:a','aac',str(early)],check=True)
    before=(len(bpy.data.sounds),len(bpy.data.movieclips),len(bpy.data.scenes))
    with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
        for sw in (False,True):
            try:rs.studio.validate_preview(late,60,True,sw=sw)
            except ValueError as exc:assert ('inaendelea' if sw else 'extends beyond') in str(exc),exc
            else:raise AssertionError('Native check missed long audio')
        for movie in (silent,early):
            try:rs.studio.validate_preview(movie,60,True)
            except ValueError as exc:assert 'audio' in str(exc)
            else:raise AssertionError(movie)
        assert rs.studio.validate_preview(early,60,True,through=15)
        assert rs.studio.validate_preview(short,1,True)
        assert rs.studio.validate_preview(silent,60,False)
        notices=[]
        native=rs.studio.preview(s,sw=True,notices=notices)
        assert native.is_file() and 'muda pekee' in notices[0]
        native.unlink()
    assert before==(len(bpy.data.sounds),len(bpy.data.movieclips),len(bpy.data.scenes))
    print('PASS native audio duration, missing stream, one-frame clip, cleanup and Swahili notice')
    for bad in (b'bad container', short.read_bytes(), silent.read_bytes(), early.read_bytes()):
        def fake_render(*args,scene,**kwargs):
            Path(bpy.data.scenes[scene].render.filepath).write_bytes(bad)
            return {'FINISHED'}
        from types import SimpleNamespace
        api=SimpleNamespace(app=bpy.app,data=bpy.data,ops=SimpleNamespace(render=SimpleNamespace(render=fake_render)))
        with patch.object(rs.studio,'bpy',api):
            try:rs.studio.preview(s)
            except ValueError as e:assert 'decode' in str(e) or 'Incomplete' in str(e)
            else:raise AssertionError('Published a defective draft')
        assert set(Path(temp).glob('final-preview-*'))=={short,draft}
        assert out.read_bytes()==b'keep' and len(bpy.data.scenes)==1
    print('PASS last frame, native fallback, corrupt, truncated and silent draft rejection')
    # End is exclusive. A 15-frame sound strip can finish before the picture.
    seq['audio'].frame_final_end=47
    with patch.object(rs.studio,'bpy',api):
        partial=rs.studio.preview(s)
    assert partial.read_bytes()==early.read_bytes()
    seq['audio'].frame_final_end=101
    seq['audio'].frame_final_start=77
    with patch.object(rs.studio,'bpy',api):
        try:rs.studio.preview(s,sw=True)
        except ValueError as exc:assert 'imekatika' in str(exc)
        else:raise AssertionError('Missed a delayed strip')
    for movie,reason in ((silent,'kusoma video na sauti'),(short,'haijakamilika')):
        try:rs.studio.validate_preview(movie,60,movie==silent,sw=True)
        except ValueError as exc:assert reason in str(exc),exc
        else:raise AssertionError(movie)
    rate=s.render.ffmpeg.audio_mixrate
    s.render.ffmpeg.audio_mixrate=44100
    delayed=rs.studio.preview(s)
    s.render.ffmpeg.audio_mixrate=rate
    stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
            '-show_streams','-of','json',str(delayed)]))['streams'][0]
    assert stream['sample_rate']=='44100',stream
    import numpy as np
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(delayed),
        '-ac','1','-f','f32le','-']),dtype='<f4')
    # Preview starts at frame 32 and the packed sound strip enters at 77.
    onset=np.flatnonzero(abs(pcm)>.01)[0]
    assert abs(onset-45*1470)<1470,onset
    assert 88200<=len(pcm)<=89224,len(pcm)
    with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
        assert rs.studio.validate_preview(delayed,60,True)
    print('PASS native and external 44.1 kHz preview validation')
    rs.studio.validate_preview(delayed,60,True)
    seq['audio'].mute=True
    bad=silent.read_bytes()
    with patch.object(rs.studio,'bpy',api):
        assert rs.studio.preview(s).read_bytes()==bad
    seq['audio'].mute=False
    seq['audio'].frame_final_start=1
    print('PASS early audio rejection, partial, delayed and muted strips')
    # Simulate a false FINISHED status, then use Blender's real encoder.
    threads=(s.render.threads_mode,s.render.threads)
    prior_bytes=draft.read_bytes()
    def replace_during_check(movie,*args,**kwargs):
        replacement=movie.with_suffix('.new')
        replacement.write_bytes(movie.read_bytes())
        replacement.replace(movie)
        return False
    before=set(Path(temp).iterdir())
    with patch.object(rs.studio,'bpy',api), patch.object(rs.studio,'validate_preview',replace_during_check):
        try:rs.studio.preview(s)
        except ValueError as exc:assert 'changed' in str(exc), exc
        else:raise AssertionError('Published unverified replacement')
    assert set(Path(temp).iterdir())==before and draft.read_bytes()==prior_bytes
    for mode in ('missing','empty','persistent','cancel'):
        attempts=[]
        def transient(*args,scene,**kwargs):
            settings=bpy.data.scenes[scene].render
            path=Path(settings.filepath)
            attempts.append(path)
            if mode=='cancel':
                path.write_bytes(b'partial render')
                return {'CANCELLED'}
            if len(attempts)==2:
                assert attempts[0]!=path
                # Blender command-line thread overrides take priority over scene settings.
                if not {'-t','--threads'}.intersection(sys.argv):
                    assert settings.threads_mode=='FIXED' and settings.threads==1
                if mode!='persistent':
                    return bpy.ops.render.render(*args,scene=scene,**kwargs)
            if mode!='missing':
                path.touch()
            return {'FINISHED'}
        api.ops.render.render=transient
        before=set(Path(temp).iterdir())
        with patch.object(rs.studio,'bpy',api):
            try:
                recovered=rs.studio.preview(s,sw=True)
            except ValueError as exc:
                assert (mode=='persistent' and 'mawili' in str(exc)) or (mode=='cancel' and 'halikukamilika' in str(exc)), exc
                assert set(Path(temp).iterdir())==before
            else:
                assert mode in ('missing','empty') and recovered not in before
                rs.studio.validate_preview(recovered,60,True)
        assert draft.read_bytes()==prior_bytes and not attempts[0].parent.exists()
        assert len(attempts)==(1 if mode=='cancel' else 2)
        assert (s.render.threads_mode,s.render.threads)==threads and s.frame_current==32
        assert len(bpy.data.scenes)==1 and out.read_bytes()==b'keep'
    print('PASS missing and empty retry, bounded failure and cancellation')

# Check the generated project's nested scene path and cleanup on cancellation.
child=bpy.data.scenes.new('Concert')
child.eevee.taa_render_samples=16
strip=seq.new_scene('Concert',child,3,1)
strip.frame_final_end=50
other=bpy.data.scenes.new('Other')
for name, concert, begin, end in [
        ('Before', other, 1, 32), ('Return', child, 50, 92),
        ('After', other, 92, 101), ('Hidden', other, 32, 92)]:
    part=seq.new_scene(name,concert,4 if name!='Hidden' else 5,begin)
    part.frame_final_end=end
    part.mute=name=='Hidden'
def cancel(*args,scene,**kwargs):
    tmp=bpy.data.scenes[scene]
    editor=tmp.sequence_editor
    tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
    assert tracks['Concert'].scene!=child
    assert tracks['Concert'].scene.eevee.taa_render_samples==1
    assert tracks['Return'].scene==tracks['Concert'].scene
    assert all(tracks[k].scene==other for k in ('Before','After','Hidden'))
    assert len(bpy.data.scenes)==5  # three originals, draft and one concert
    return {'CANCELLED'}
with tempfile.TemporaryDirectory() as folder:
    s['rs_output']=str(Path(folder)/'out.mp4')
    from types import SimpleNamespace
    api=SimpleNamespace(app=bpy.app,data=bpy.data,ops=SimpleNamespace(render=SimpleNamespace(render=cancel)))
    with patch.object(rs.studio,'bpy',api):
        try:rs.studio.preview(s)
        except ValueError as e:assert 'did not finish' in str(e)
        else:raise AssertionError('Expected cancellation')
    assert len(bpy.data.scenes)==3 and strip.scene==child and child.eevee.taa_render_samples==16
    assert not list(Path(folder).iterdir())
with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
    assert 'FFmpeg unavailable' in rs.studio.checks()
print('PASS nested scene isolation, cancellation and missing dependency')
# Compare a full-size master and reduced preview across two scene strips.
with tempfile.TemporaryDirectory() as folder:
    master=bpy.data.scenes.new('Cut test')
    master.frame_end=54
    master['rs_output']=str(Path(folder)/'master.mp4')
    editor=master.sequence_editor_create()
    tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
    children=[]
    for name,start,colour in [('Valley',1,(1,0,0)),('Lake',33,(0,0,1))]:
        child=bpy.data.scenes.new(name)
        children.append(child)
        child.frame_end=32 if start==1 else 12
        child.render.resolution_x=800
        child.render.resolution_y=450
        child.render.resolution_percentage=100
        ed=child.sequence_editor_create()
        strips=ed.strips if hasattr(ed,'strips') else ed.sequences
        strips.new_effect(name,'COLOR',1,1,frame_end=child.frame_end+1).color=colour
        track=tracks.new_scene(name,child,1,start)
        track.scene_input='SEQUENCER'
    back=tracks.new_scene('Return',children[0],1,45)
    back.scene_input='SEQUENCER'
    back.frame_final_end=55
    import wave, math, array
    wav=Path(folder)/'sync.wav'
    samples=array.array('h',[0])*(54*1600)
    for boundary in (32,44):
        for j in range(1600):
            samples[boundary*1600+j]=int(16000*math.sin(j*math.pi/24))
    with wave.open(str(wav),'wb') as stream:
        stream.setparams((1,2,48000,0,'NONE','NONE'))
        stream.writeframes(samples.tobytes())
    master.render.fps=30
    tracks.new_sound('Sync',str(wav),2,1).sound.pack()
    wav.unlink()
    r=master.render
    r.ffmpeg.audio_codec='AAC'
    r.ffmpeg.audio_mixrate=48000
    r.ffmpeg.audio_bitrate=320
    r.resolution_x,r.resolution_y,r.resolution_percentage=800,450,100
    r.fps=30
    r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format='MPEG4'
    r.ffmpeg.codec='H264'
    r.filepath=master['rs_output']
    bpy.ops.render.render(animation=True,scene=master.name)
    master.frame_set(33)
    clip=rs.studio.preview(master,around=True)
    assert master.frame_current==33 and r.resolution_x==800
    def frames(path):
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vf','scale=2:2','-pix_fmt','rgb24','-f','rawvideo','-'])
        return [raw[i:i+3] for i in range(0,len(raw),12)]
    full=next(p for p in Path(folder).glob('master*.mp4') if p != clip)
    reference=frames(full)
    for path,offset in [(full,0),(clip,2)]:
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar','48000','-f','s16le','-'])
        pcm=array.array('h',raw)
        hits=[i for i,v in enumerate(pcm) if abs(v)>3000]
        starts=[v for i,v in enumerate(hits) if not i or v-hits[i-1]>800]
        print('Audio onsets',starts)
        assert len(starts)==2 and all(abs(v-(b-offset)*1600)<800 for v,b in zip(starts,(32,44))),starts
    master.frame_set(45)
    assert rs.studio.next_cue(master,previous=True)==33
    reduced=frames(clip)
    assert len(reference)==54 and len(reduced)==52,(len(reference),len(reduced))
    assert all(rgb[0]>rgb[2]+80 if i<32 or i>=44 else rgb[2]>rgb[0]+80 for i,rgb in enumerate(reference)),reference
    assert max(abs(a-b) for x,y in zip(reference[2:],reduced) for a,b in zip(x,y))<10
    for item in [master]+children:bpy.data.scenes.remove(item)
    print('PASS decoded scene cut and preview pre-roll')
rs.unregister()

opts=SimpleNamespace(budget='AUTO',samples='16',crowd=13)
with patch.object(rs.studio.platform,'system',return_value='Darwin'), patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
    for model in ('x86_64','AMD64','arm64'):
        with patch.object(rs.studio.platform,'machine',return_value=model):
            report=rs.studio.checks(True)
            assert model in report and 'FFmpeg haipatikani' in report
            assert ('Hali ya Intel' in report)==(model!='arm64')
            assert rs.studio.profile_label(opts,True)==('Otomatiki · Mipangilio yako' if model=='arm64' else 'Otomatiki · Nyepesi')
            assert rs.studio.effective_profile(opts)==('CUSTOM' if model=='arm64' else 'LIGHT')
            assert rs.studio.budget(opts)==((16,13) if model=='arm64' else (4,4))
assert opts.samples=='16' and opts.crowd==13
for mode in ('LIGHT','CUSTOM'):
    for samples,crowd in [(1,0),(4,3),(16,13)]:
        chosen=SimpleNamespace(budget=mode,samples=str(samples),crowd=crowd)
        assert rs.studio.budget(chosen)==((min(samples,4),min(crowd,4)) if mode=='LIGHT' else (samples,crowd))
        assert chosen.samples==str(samples) and chosen.crowd==crowd
print('PASS simulated Mac profile and Swahili diagnostics')

with patch.object(rs.studio.platform,'system',return_value='Darwin'), patch.object(
        rs.studio.platform,'machine',return_value='x86_64'), patch.object(
        rs.studio,'ffmpeg',return_value='/usr/local/bin/ffmpeg'):
    for error,en,sw in [(PermissionError(),'Permission denied','Ruhusa'),
                        (OSError(86,'bad CPU'),'supports Intel Mac','inaoana'),
                        (subprocess.TimeoutExpired('ffmpeg',10),'10 seconds','sekunde 10'),
                        (subprocess.CalledProcessError(1,'ffmpeg'),'list encoders','visimbaji')]:
        with patch.object(subprocess,'run',side_effect=error):
            assert en in rs.studio.checks() and sw in rs.studio.checks(True)
print('PASS bilingual Intel Mac setup failure diagnostics')

from rhythmscape import pulse
import os
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    blocked, good, alias = [folder/name for name in ('blocked','good','ffmpeg')]
    blocked.touch(mode=0o600)
    good.touch(mode=0o755)
    good.chmod(0o755)
    with patch.object(pulse,'_FFMPEG_FALLBACKS',(tmp,str(blocked),str(good))), patch.dict(os.environ,PATH=tmp):
        assert pulse.ffmpeg()==str(good)
        alias.symlink_to(good)
        assert pulse.ffmpeg()==str(alias)
        alias.unlink()
        good.unlink()
        assert 'Permission denied' in rs.studio.checks()
        assert 'Ruhusa' in rs.studio.checks(True)
        blocked.unlink()
        try:
            pulse.ffmpeg()
        except ValueError:
            pass
        else:
            raise AssertionError('directory accepted as FFmpeg')
print('PASS FFmpeg PATH priority, symlink, directory and denied fallback')

from rhythmscape import director
with tempfile.TemporaryDirectory() as tmp, patch.object(Path,'home',return_value=Path(tmp)):
    local=Path(tmp)/'.local/bin/whisper'
    local.parent.mkdir(parents=True)
    local.touch(mode=0o755)
    local.chmod(0o755)
    with patch.object(director.shutil,'which',return_value=tmp):
        assert director.whisper_path()==str(local)
    alias=Path(tmp)/'whisper'
    alias.symlink_to(local)
    with patch.dict(os.environ,PATH=tmp):
        assert director.whisper_path()==str(alias)
        for lang,msg in [('SW','haikuanza'),('EN','Cannot launch')]:
            opts=SimpleNamespace(script_file='',lyrics='',vocals='',language='auto',ui_language=lang)
            with patch.object(subprocess,'run',side_effect=FileNotFoundError()):
                try:director.source(opts,'input.wav')
                except ValueError as exc:assert msg in str(exc)
                else:raise AssertionError('Missing Whisper executable accepted')
print('PASS Whisper fallback, executable alias and launch failure')
