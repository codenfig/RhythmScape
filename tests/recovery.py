"""Run from repository root with blender -b --factory-startup --python-exit-code 1 -P tests/recovery.py"""
import json
import sys
import subprocess
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch
import bpy

sys.path.insert(0, str(Path.cwd()))
import rhythmscape
from rhythmscape import delivery as d

rhythmscape.register()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    s = bpy.context.scene
    s.frame_end = s['rs_end'] = 30
    s['rs_output'] = str(root/'result.mp4')
    s['rs_id'] = str(uuid.uuid4())
    r = s.render
    r.resolution_x = r.resolution_y = 64
    r.resolution_percentage = 100
    r.fps = 30
    out, folder = d.job(s)
    wav = root/'sample.wav'
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i','sine=duration=1',str(wav)])
    ed = s.sequence_editor_create()
    strips = ed.strips if hasattr(ed,'strips') else ed.sequences
    strips.new_sound('test',str(wav),1,1).sound.pack()
    wav.unlink()
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i','testsrc=size=64x64:rate=30:duration=1',str(folder/'f%06d.png')])
    assert d.prepare(s,folder,False)==0
    f = folder/'f000005.png'
    good = f.read_bytes()
    bad = bytearray(good)
    bad[bad.index(b'IDAT')+5] ^= 1
    f.write_bytes(bad)
    snapshot = {p:p.read_bytes() for p in folder.iterdir()}
    settings = (r.filepath, r.image_settings.file_format, r.use_overwrite)
    d.check_assembly(d.original_audio(s),folder)
    assert snapshot == {p:p.read_bytes() for p in folder.iterdir()}
    for failure,word,lang in [(subprocess.CalledProcessError(1,'ffmpeg'),'PNG','EN'),
                              (subprocess.TimeoutExpired('ffmpeg',15),'Muda','SW'),
                              (PermissionError('link'),'hard link','EN')]:
        bpy.context.window_manager.rhythmscape.ui_language = lang
        d.progress.start(s,1)
        d.progress.cancelled(s)
        assert d.progress.summary(s)
        module, name = (d.os,'link') if isinstance(failure,PermissionError) else (d.subprocess,'run')
        with patch.object(module,name,side_effect=failure), patch.object(d,'prepare') as prepare:
            try:
                bpy.ops.rhythmscape.delivery()
            except RuntimeError as exc:
                assert word in str(exc), exc
            else:
                raise AssertionError('Preflight error ignored')
            prepare.assert_not_called()
            assert d.progress.summary(s) is None
        assert snapshot == {p:p.read_bytes() for p in folder.iterdir()}
        assert settings == (r.filepath, r.image_settings.file_format, r.use_overwrite)
        assert not out.exists()
    with patch.object(d.shutil,'disk_usage') as usage:
        usage.return_value.free = 1
        for action,word in [(lambda:d.check_assembly(d.original_audio(s),folder),'Free space'),
                            (lambda:d.encode(s,folder,out,True),'Nafasi')]:
            try:action()
            except ValueError as exc:assert word in str(exc),exc
            else:raise AssertionError('No space check')
    with patch.object(Path,'write_bytes',side_effect=OSError(d.errno.ENOSPC,'full')):
        try:bpy.ops.rhythmscape.delivery()
        except RuntimeError as exc:assert 'Free space' in str(exc),exc
        else:raise AssertionError('Write failure ignored')
    assert snapshot == {p:p.read_bytes() for p in folder.iterdir()}
    d.progress.start(s,3,folder)
    for _ in range(2):d.progress.written(s)
    assert d.progress.remaining_bytes(s)==2*(folder/'f000001.png').stat().st_size
    s.frame_set(5)
    f.write_bytes(good[:-6])
    d.progress.written(s)
    assert d.progress.summary(s)[1]=='28/30 frames'
    with patch.object(d.shutil,'disk_usage') as usage:
        usage.return_value.free=0
        d.progress.cancelled(s)
        assert 'Low space' in d.progress.summary(s)[2]
        assert 'Nafasi' in d.progress.summary(s,True)[2]
        assert f.read_bytes()==good[:-6]
        d.progress.start(s,1,folder)
        usage.side_effect=OSError('offline')
        d.progress.finished(s)
        assert 'Check output drive' in d.progress.summary(s)[2]
    f.write_bytes(bad)
    s.frame_set(1)
    d.progress.reset()
    print('PASS PNG assembly probe and non-destructive setup failures')
    blocked=folder/'f000029.png'
    saved_frame=blocked.read_bytes()
    blocked.unlink()
    blocked.mkdir()
    for sw,word in ((False,'blocking'),(True,'kinachozuia')):
        try:
            d.prepare(s,folder,True,sw=sw)
        except ValueError as exc:
            assert word in str(exc) and blocked.name in str(exc),exc
        else:
            raise AssertionError('directory accepted as a render target')
        assert blocked.is_dir() and f.read_bytes()==bad
    blocked.rmdir()
    blocked.write_bytes(saved_frame)
    # A second render completes the PNG during validation or at rename.
    real_complete,real_rename=d.complete,Path.rename
    def replace_frame():
        fresh=folder/'replacement.png'
        fresh.write_bytes(good)
        fresh.replace(f)
    def during_check(path,*args):
        valid=real_complete(path,*args)
        if path==f:replace_frame()
        return valid
    def during_rename(path,destination):
        if path==f:replace_frame()
        return real_rename(path,destination)
    for owner,method,replacement in ((d,'complete',during_check),(Path,'rename',during_rename)):
        with patch.object(owner,method,replacement):
            try:d.prepare(s,folder,True)
            except ValueError as exc:assert 'changed' in str(exc),exc
            else:raise AssertionError('replacement quarantined during '+method)
        assert f.read_bytes()==good
        f.write_bytes(bad)
    def competing_write(path,destination):
        result=during_rename(path,destination)
        if path==f:path.write_bytes(b'new write in progress')
        return result
    with patch.object(Path,'rename',competing_write):
        try:d.prepare(s,folder,True,sw=True)
        except ValueError as exc:
            retained_png=next(folder.glob('*.partial-*'))
            assert 'imebadilika' in str(exc) and str(retained_png) in str(exc)
            assert retained_png.read_bytes()==good
            assert f.read_bytes()==b'new write in progress'
            retained_png.unlink()
            f.write_bytes(bad)
        else:raise AssertionError('concurrent writer overwritten')
    print('PASS replacement during validation, quarantine and exclusive restore')
    assert d.prepare(s,folder,True)==1 and not f.exists()
    assert next(folder.glob('*.partial-*')).read_bytes()==bad
    f.write_bytes(good)
    def fail(args,**kwargs):
        Path(args[-1]).write_bytes(b'partial')
        return subprocess.CompletedProcess(args,1,stderr=b'failure')
    with patch.object(d.subprocess,'run',fail):
        try:d.encode(s,folder,out)
        except ValueError:pass
        else:raise AssertionError('Failure ignored')
    assert not out.exists()
    with patch.object(d.subprocess,'run',return_value=subprocess.CompletedProcess([],1,stderr=b'Disk quota exceeded')):
        try:d.encode(s,folder,out,True)
        except ValueError as exc:assert 'Nafasi' in str(exc),exc
        else:raise AssertionError('Quota ignored')
    assert not out.exists() and f.read_bytes()==good
    real_run = subprocess.run
    for case, expected in [('broken','Could not decode'), ('truncated','Frames retained'), ('short','Expected 30'),
                           ('audio','Audio length'), ('sw','Fremu zimehifadhiwa')]:
        def faulty(args, **kwargs):
            if 'libx264' not in args:
                return real_run(args, **kwargs)
            if case=='broken':
                Path(args[-1]).write_bytes(b'partial')
                return subprocess.CompletedProcess(args,0,stdout=b'',stderr=b'')
            if case=='truncated':
                result=real_run(args,**kwargs)
                movie=Path(args[-1])
                assert result.returncode==0 and d.complete_mp4_boxes(movie)
                movie.write_bytes(movie.read_bytes()[:-1])
                return result
            if case=='short':
                args[args.index('-t')+1]='0.5'
            else:
                args[-1:-1]=['-af','atrim=duration=0.4']
            return real_run(args, **kwargs)
        with patch.object(d.subprocess,'run',faulty):
            try:d.encode(s,folder,out,sw=case=='sw')
            except ValueError as exc:assert expected in str(exc), exc
            else:raise AssertionError(case)
        assert not out.exists() and d.prepare(s,folder,False)==0
    print('PASS invalid MP4, short video, short audio and Swahili recovery')
    link=d.os.link
    for mode in ('lost','replaced'):
        def interfere(src,dst):
            link(src,dst)
            dst.unlink()
            if mode=='replaced':dst.write_bytes(b'peer')
        with patch.object(d.os,'link',interfere):
            try:d.encode(s,folder,out,sw=True)
            except ValueError as exc:assert 'Fremu zimehifadhiwa' in str(exc)
            else:raise AssertionError(mode)
        assert d.prepare(s,folder,False)==0
        if mode=='replaced':
            assert out.read_bytes()==b'peer'
            out.unlink()
        else:assert not out.exists()
    print('PASS lost and replaced targets, cached frames retained')
    d.encode(s,folder,out)
    original=out.read_bytes()
    try:d.encode(s,folder,out)
    except ValueError:pass
    else:raise AssertionError('Overwrite allowed')
    assert out.read_bytes()==original
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))['streams']
    assert streams[0]['codec_name']=='h264' and streams[0]['nb_frames']=='30'
    assert streams[1]['codec_name']=='aac' and streams[1]['sample_rate']=='48000'
    print('PASS recovery, packed audio, no overwrite, H264/AAC')
    # Render a real tail first, then resume the missing prefix via the operator.
    s['rs_output']=str(root/'resumed.mp4')
    s['rs_id']=str(uuid.uuid4())
    target,cache=d.job(s)
    intro=root/'opening.mp4'
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i',
        'color=red:s=64x64:r=30:d=1,drawbox=color=blue:t=fill:enable=gte(n\\,8)',str(intro)])
    opening=strips.new_movie('Opening flight',str(intro),2,1)
    # Same frame count and filename, different footage.
    sound=d.original_audio(s)
    marked=root/'marked'
    marked.mkdir()
    marker=marked/'inputs-v1.json'
    d.check_cache_inputs(s,sound,marked,False,initialize=True)
    record=marker.read_bytes()
    def reject_cache():
        try:d.check_cache_inputs(s,sound,marked,False)
        except ValueError as exc:assert 'cache' in str(exc),exc
        else:raise AssertionError('Stale or malformed record accepted')
    alternate=root/'alternate.mp4'
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i',
        'color=green:s=64x64:r=30:d=1',str(alternate)])
    original_movie=intro.read_bytes()
    relocated=root/'relocated.mp4'
    relocated.write_bytes(original_movie)
    opening.filepath=str(relocated)
    d.check_cache_inputs(s,sound,marked,False)
    relocated.write_bytes(alternate.read_bytes())
    reject_cache()
    opening.filepath=str(intro)
    real_open=Path.open
    def lose_source(path,*args,**kwargs):
        stream=real_open(path,*args,**kwargs)
        if path==intro:
            intro.rename(relocated)
        return stream
    try:
        with patch.object(Path,'open',lose_source):
            reject_cache()
    finally:
        if not intro.exists():
            relocated.rename(intro)
    assert marker.read_bytes()==record
    intro.write_bytes(alternate.read_bytes())
    reject_cache()
    intro.write_bytes(original_movie)
    d.check_cache_inputs(s,sound,marked,False)
    for damaged in (b'{',b'null',b'[]',record[:-1],b'x'*len(record)):
        marker.write_bytes(damaged)
        reject_cache()
        assert marker.read_bytes()==damaged
    marker.unlink()
    def competitor(source,destination):
        destination.write_bytes(b'competing record')
        raise FileExistsError()
    with patch.object(d.os,'link',competitor):
        try:d.check_cache_inputs(s,sound,marked,False,initialize=True)
        except ValueError:pass
        else:raise AssertionError('Competing record ignored')
    assert marker.read_bytes()==b'competing record'
    marker.unlink()
    def matching_writer(source,destination):
        destination.write_bytes(record)
        raise FileExistsError()
    with patch.object(d.os,'link',matching_writer):
        d.check_cache_inputs(s,sound,marked,False,initialize=True)
    assert marker.read_bytes()==record
    marker.unlink()
    (marked/'f000001.png').write_bytes(good)
    d.check_cache_inputs(s,sound,marked,False,initialize=True)
    assert not marker.exists()
    legacy=json.loads(record)
    del legacy["controls"]
    del legacy["images"]
    del legacy['geometry_v4']
    legacy['geometry']=d.strip_geometry(s,legacy=True)
    marker.write_bytes(json.dumps(legacy,sort_keys=True).encode())
    d.check_cache_inputs(s,sound,marked,False)
    del legacy['geometry']
    marker.write_bytes(json.dumps(legacy,sort_keys=True).encode())
    d.check_cache_inputs(s,sound,marked,False)
    del legacy['movies']
    marker.write_bytes(json.dumps(legacy,sort_keys=True).encode())
    d.check_cache_inputs(s,sound,marked,False)
    print('PASS movie replacement, malformed markers, concurrent creation and legacy caches')
    d.check_cache_inputs(s,sound,cache,False,initialize=True)
    assert d.prepare(s,cache,True)==30
    s.frame_start=9
    bpy.ops.render.render(animation=True)
    s.frame_start=1
    tail={p:(p.stat().st_mtime_ns,p.read_bytes()) for p in cache.glob('*.png')}
    assert len(tail)==22
    offline=root/'offline.mp4'
    intro.rename(offline)
    try:
        bpy.ops.rhythmscape.delivery()
    except RuntimeError as exc:
        assert 'Video unavailable' in str(exc),exc
    else:
        raise AssertionError('Missing source accepted for incomplete render')
    offline.rename(intro)
    with patch.object(d,'complete',wraps=d.complete) as checks:
        assert bpy.ops.rhythmscape.delivery()=={'FINISHED'}
        for path in tail:
            assert sum(c.args[0]==path for c in checks.call_args_list)==1
    assert all((p.stat().st_mtime_ns,p.read_bytes())==v for p,v in tail.items())
    # Model a slow first write, redraws, skipped cached frames and a long pause.
    with patch.object(d.progress,'monotonic',return_value=0) as clock:
        d.progress.start(s,5,gaps={1,3,4,5,6})
        def record(frame,when):
            clock.return_value=when
            s.frame_set(frame)
            d.progress.written(s)
        clock.return_value=59
        assert d.progress.summary(s)[2]=='Waiting for frame 1 • elapsed 0:00:59'
        record(1,60)
        assert d.progress.summary(s)[2]=='ETA 0:04:00 • initial estimate'
        record(2,61)
        record(1,62)
        record(3,64)
        assert d.progress.summary(s)[2]=='ETA 0:00:12'
        clock.return_value=65
        assert d.progress.summary(s,True)[2]=='Muda uliobaki 0:00:11'
        clock.return_value=75
        assert d.progress.summary(s)[2]=='ETA 0:00:08 • frame taking longer'
        d.progress.cancelled(s)
        clock.return_value=500
        d.progress.start(s,3,gaps={4,5,6})
        record(4,502)
        assert d.progress.summary(s)[2].startswith('ETA 0:00:04')
        d.progress.cancelled(s)
        # One slow startup, twelve cheap frames, then a heavier environment.
        clock.return_value=600
        d.progress.start(s,30)
        record(1,700)
        for frame in range(2,14):
            record(frame,699+frame)
        assert d.progress.summary(s)[2]=='ETA 0:00:17'
        for frame in range(14,17):
            record(frame,712+9*(frame-13))
        assert d.progress.summary(s)[2]=='ETA 0:01:01'
        for frame in range(17,26):
            record(frame,712+9*(frame-13))
        assert d.progress.summary(s)[2]=='ETA 0:00:45'
        for frame in range(26,30):
            record(frame,820+frame-25)
        assert d.progress.summary(s)[2]=='ETA 0:00:05'
        clock.return_value=889
        assert d.progress.summary(s)[2]=='Final frame • elapsed 0:01:05'
        assert d.progress.summary(s,True)[2]=='Fremu ya mwisho • muda uliopita 0:01:05'
        record(30,890)
        assert d.progress.summary(s)[0]==1
        d.progress.finished(s)
        assert 'assemble' in d.progress.summary(s)[2]
        d.progress.start(s,2)
        record(1,891)
        clock.return_value=893
        assert d.progress.summary(s)[2].startswith('Final frame')
        d.progress.cancelled(s)
        d.progress.start(s,1,gaps={17})
        record(3,900)
        clock.return_value=4554
        assert d.progress.summary(s)==(29/30,'29/30 frames','Waiting for frame 17 • elapsed 1:01:01')
        assert d.progress.summary(s,True)[2]=='Inasubiri fremu 17 • muda uliopita 1:01:01'
        d.progress.cancelled(s)
        assert 'Stopped' in d.progress.summary(s)[2]
        d.progress.start(s,1,gaps={17})
        assert d.progress.summary(s)[2].endswith('0:00:00')
        record(17,4560)
        d.progress.finished(s)
        assert d.progress.summary(s)[0]==1 and 'assemble' in d.progress.summary(s)[2]
    # Simulate cancellation after one write, then actually render the other gaps.
    paths={i:cache/f'f{i:06d}.png' for i in range(1,31)}
    saved={i:path.read_bytes() for i,path in paths.items()}
    holes={1,2,12,13,29,30}
    for i in holes:paths[i].unlink()
    gaps=set()
    assert d.prepare(s,cache,True,gaps=gaps)==6 and gaps==holes
    d.progress.start(s,6,cache,gaps=gaps)
    s.frame_set(8)
    d.progress.written(s)
    assert d.progress.summary(s)[1]=='24/30 frames'
    assert d.progress.remaining_bytes(s) is None
    paths[12].write_bytes(saved[12])
    s.frame_set(12)
    for _ in range(2):d.progress.written(s)
    assert d.progress.summary(s)[1]=='25/30 frames'
    assert d.progress.summary(s)[2].startswith('ETA')
    d.progress.cancelled(s)
    assert d.progress.summary(s,True)[1]=='Fremu 25/30'
    assert d.progress.summary(s,True)[2].startswith('Imesimama')
    project=root/'interrupted.blend'
    assert bpy.ops.wm.save_as_mainfile(filepath=str(project))=={'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(project))=={'FINISHED'}
    s=bpy.context.scene
    assert d.job(s)==(target,cache)
    assert d.prepare(s,cache,False)==5
    retained={i:p.stat().st_mtime_ns for i,p in paths.items() if p.exists()}
    assert bpy.ops.rhythmscape.delivery()=={'FINISHED'}
    assert d.progress.summary(s)[1]=='30/30 frames',d.progress.summary(s)
    assert all(paths[i].stat().st_mtime_ns==stamp for i,stamp in retained.items())
    assert all(paths[i].read_bytes()==saved[i] for i in retained)
    print('PASS reopened saved project, scattered gaps, cached callback, duplicate write and cancellation')
    intro.rename(offline)
    assert bpy.ops.rhythmscape.delivery(finish=True)=={'FINISHED'}
    print('PASS offline assembly only after all movie frames are cached')
    settings=bpy.context.window_manager.rhythmscape
    assert not d.export_warning(settings)
    assert settings.last_export==str(target) and str(target) in settings.result
    rgb=subprocess.check_output([d.ffmpeg(),'-v','error','-i',str(target),'-vf',
        'scale=2:2','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert len(rgb)==360
    assert all(rgb[i+(0 if i<96 else 2)]>150 for i in range(0,360,12)),rgb[::12]
    memo={}
    last=cache/'f000030.png'
    assert d.cached_frame(last,64,64,memo)
    last.write_bytes(last.read_bytes()[:-5])
    assert not d.cached_frame(last,64,64,memo)
    print('PASS resumed eight frames, retained 22, decoded 30 and invalidated changed cache')

    offline.rename(intro)
    alias=root/'second.mp4'
    alias.hardlink_to(intro)
    def timeline():
        editor=bpy.context.scene.sequence_editor
        return editor.strips if hasattr(editor,'strips') else editor.sequences
    cuts=timeline()
    cuts['Opening flight'].filepath='//opening.mp4'
    repeat=cuts.new_movie('Repeat',str(alias),4,1)
    repeat.filepath='//second.mp4'
    group=cuts.new_meta('Nested',5,1)
    repeat.move_to_meta(group)
    group.frame_final_duration=20
    nested=root/'nested'
    nested.mkdir()
    d.check_cache_inputs(s,d.original_audio(s),nested,False,initialize=True)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(project))=={'FINISHED'}
    moved=root/'moved'
    moved.mkdir()
    for item in (project,intro,alias):
        item.rename(moved/item.name)
    assert bpy.ops.wm.open_mainfile(filepath=str(moved/project.name))=={'FINISHED'}
    s=bpy.context.scene
    reads=[]
    def count_reads(path,*args,**kwargs):
        if path.suffix=='.mp4':
            reads.append(path)
        return real_open(path,*args,**kwargs)
    with patch.object(Path,'open',count_reads):
        d.check_cache_inputs(s,d.original_audio(s),nested,False)
    assert len(reads)==1,reads
    assert len(d.movie_inputs(s,None,'missing'))==2
    parent=timeline()['Nested']
    child=(parent.strips if hasattr(parent,'strips') else parent.sequences)['Repeat']
    for owner,prop in ((parent.transform,'offset_x'),(child.transform,'scale_y'),
                       (child.crop,'min_x'),(parent,'frame_final_duration')):
        old=getattr(owner,prop)
        setattr(owner,prop,old-1 if owner==parent else old+1)
        try:d.check_cache_inputs(s,d.original_audio(s),nested,False)
        except ValueError as exc:assert 'cache' in str(exc)
        else:raise AssertionError('Stale nested edit accepted: '+prop)
        setattr(owner,prop,old)
        d.check_cache_inputs(s,d.original_audio(s),nested,False)
    timeline()['Nested'].mute=True
    assert len(d.movie_inputs(s,None,'missing'))==1
    timeline()['Nested'].mute=False
    (moved/alias.name).unlink()
    (moved/alias.name).write_bytes(alternate.read_bytes())
    try:d.check_cache_inputs(s,d.original_audio(s),nested,False)
    except ValueError as exc:assert 'cache' in str(exc)
    else:raise AssertionError('Changed nested movie accepted')
    child.transform.offset_x=0
    child.transform.keyframe_insert(data_path="offset_x",frame=1)
    child.transform.offset_x=20
    child.transform.keyframe_insert(data_path="offset_x",frame=10)
    s.frame_set(1)
    geometry=d.strip_geometry(s)
    s.frame_set(10)
    assert child.transform.offset_x==20 and d.strip_geometry(s)==geometry
    animated=root/'animated'
    animated.mkdir()
    d.check_cache_inputs(s,d.original_audio(s),animated,False,initialize=True)
    s.frame_set(4)
    d.check_cache_inputs(s,d.original_audio(s),animated,False)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(moved/project.name))=={'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(moved/project.name))=={'FINISHED'}
    s=bpy.context.scene
    d.check_cache_inputs(s,d.original_audio(s),animated,False)
    curve=next(c for c in d._mix_curves(s.animation_data) if c.data_path.endswith('transform.offset_x'))
    key=curve.keyframe_points[0]
    for owner,field,new in ((key,'interpolation','CONSTANT'),(key.co,'y',8.0),
                            (key.handle_right,'x',2.5),(curve,'mute',True)):
        old=getattr(owner,field)
        setattr(owner,field,new)
        try:d.check_cache_inputs(s,d.original_audio(s),animated,False)
        except ValueError as exc:assert 'cache' in str(exc)
        else:raise AssertionError('Stale animation accepted: '+field)
        setattr(owner,field,old)
        d.check_cache_inputs(s,d.original_audio(s),animated,False)
    noise=curve.modifiers.new('NOISE')
    try:d.check_cache_inputs(s,d.original_audio(s),animated,False)
    except ValueError as exc:assert 'cache' in str(exc)
    else:raise AssertionError('New noise modifier accepted')
    parent=timeline()['Nested']
    driver=parent.transform.driver_add('offset_y').driver
    driver.expression='frame * 2'
    anim=s.animation_data
    action=anim.action
    anim.action=None
    clip=anim.nla_tracks.new().strips.new('Move',1,action)
    variable=driver.variables.new()
    variable.name='distance'
    variable.type='SINGLE_PROP'
    source=variable.targets[0]
    source.id_type='SCENE'
    source.id=s
    source.data_path='frame_start'
    driver.expression='frame * distance'
    clip.use_animated_influence=True
    clip.influence=0.2
    clip.keyframe_insert(data_path='influence',frame=1)
    clip.influence=0.8
    clip.keyframe_insert(data_path='influence',frame=10)
    influence=clip.fcurves.find('influence')
    generator=curve.modifiers.new('GENERATOR')
    effects=root/'effects'
    effects.mkdir()
    d.check_cache_inputs(s,d.original_audio(s),effects,False,initialize=True)
    s.frame_set(7)
    for owner,field,new in ((noise,'strength',5.0),(driver,'expression','frame * 3'),
                            (clip,'scale',2.0),(source,'data_path','frame_end'),
                            (influence.keyframe_points[0].co,'y',0.6),
                            (generator,'coefficients',(3.0,4.0))):
        old=getattr(owner,field)
        if field=='coefficients':old=tuple(old)
        setattr(owner,field,new)
        try:d.check_cache_inputs(s,d.original_audio(s),effects,False)
        except ValueError as exc:assert 'cache' in str(exc)
        else:raise AssertionError('Stale effects accepted: '+field)
        setattr(owner,field,old)
        d.check_cache_inputs(s,d.original_audio(s),effects,False)
    old_marker=animated/"inputs-v1.json"
    data=json.loads(old_marker.read_bytes())
    del data["controls"]
    del data["images"]
    del data["geometry_v4"]
    data["geometry_v3"]=d.strip_geometry(s)
    old_marker.write_bytes(json.dumps(data,sort_keys=True).encode())
    d.check_cache_inputs(s,d.original_audio(s),animated,False)
    del data["geometry_v3"]
    data["geometry_v2"]=d.strip_geometry(s,effects=False)
    old_marker.write_bytes(json.dumps(data,sort_keys=True).encode())
    d.check_cache_inputs(s,d.original_audio(s),animated,False)
    del data["geometry_v2"]
    data["geometry"]=d.strip_geometry(s,legacy=True)
    old_marker.write_bytes(json.dumps(data,sort_keys=True).encode())
    d.check_cache_inputs(s,d.original_audio(s),animated,False)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(moved/project.name))=={"FINISHED"}
    assert bpy.ops.wm.open_mainfile(filepath=str(moved/project.name))=={"FINISHED"}
    s=bpy.context.scene
    d.check_cache_inputs(s,d.original_audio(s),effects,False)
    print('PASS nested movies, relative relocation and single read per linked file')
rhythmscape.unregister()
