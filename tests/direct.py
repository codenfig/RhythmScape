"""Background render and simulated UI completion/cancellation. Run from the ZIP root."""
import bpy
from pathlib import Path
import shutil, subprocess, sys, tempfile, time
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
    for lang,word in [('SW','Hifadhi'),('EN','Save')]:
        opts.ui_language=lang
        r.filepath='//unsaved.mp4'
        try:direct.start(s,opts)
        except ValueError as exc:assert word in str(exc),exc
        else:raise AssertionError('Unsaved relative export accepted')
        assert not direct.busy()
    out=root/'first.mp4'
    r.filepath=str(out)
    s['rs_output']=str(out)
    import errno
    before=set(root.iterdir())
    for lang,word in [('SW','ruhusa'),('EN','hard link')]:
        opts.ui_language=lang
        for operation in (lambda:direct.start(s,opts),lambda:rs.studio.preview(s,lang=='SW')):
            with patch.object(rs.delivery.os,'link',side_effect=OSError(errno.ENOTSUP,'unsupported')):
                try:operation()
                except ValueError as exc:assert word in str(exc),exc
                else:raise AssertionError('Unsupported destination accepted')
            assert not direct.busy() and r.filepath==str(out) and set(root.iterdir())==before
    reports=[]
    setup=SimpleNamespace(report=lambda level,msg: reports.append((level,msg)))
    settings=SimpleNamespace(output=str(out))
    context=SimpleNamespace(scene=s,window_manager=SimpleNamespace(rhythmscape=settings))
    with patch.object(rs.studio,'checks',return_value='FFmpeg'):
        for sw in (False,True):
            settings.ui_language='SW' if sw else 'EN'
            rs.studio.CheckSetup.execute(setup,context)
            assert reports[-1][0]=={'INFO'} and 'GiB' in settings.result
            with tempfile.TemporaryDirectory(dir=root) as work:
                base=Path(work)
                occupied=base/'keep.mp4'
                occupied.write_bytes(b'original')
                directory=base/'folder.mp4'
                directory.mkdir()
                broken=base/'broken.mp4'
                broken.symlink_to(base/'missing')
                for target,en,kis in [(base/'bad.mov','ending','linaloishia'),
                                      (directory,'Folder','folda'),
                                      (occupied,'already','tayari'),(broken,'already','tayari')]:
                    settings.output=str(target)
                    with patch.object(rs.delivery,'check_publication') as probe:
                        rs.studio.CheckSetup.execute(setup,context)
                        probe.assert_not_called()
                    assert reports[-1][0]=={'WARNING'} and (kis if sw else en) in settings.result
                    assert 'FFmpeg' in settings.result
                loop=base/'loop'
                loop.symlink_to(loop)
                for raw,en,kis in [(str(occupied/'clip.mp4'),'existing','iliyopo'),
                                   (str(loop/'clip.mp4'),'loop','mzunguko'),
                                   (str(base/('a'*300+'.mp4')),'Shorten','Fupisha'),
                                   (str(base/'clip.mp4')+'/', 'filename','jina'),
                                   ('bad\x00path.mp4','filename','jina')]:
                    settings.output=raw
                    rs.studio.CheckSetup.execute(setup,context)
                    assert reports[-1][0]=={'WARNING'} and (kis if sw else en) in settings.result,settings.result
                    try:rs.delivery.validate_output(rs.delivery.output_path(None,raw,sw=sw),sw)
                    except ValueError as exc:assert str(exc) in settings.result
                    else:raise AssertionError('Generation accepted invalid path')
                settings.output=str(base/'denied.mp4')
                with patch.object(Path,'lstat',side_effect=PermissionError('denied')):
                    rs.studio.CheckSetup.execute(setup,context)
                    assert ('ruhusa' if sw else 'permissions') in settings.result
                with patch.object(tempfile,'TemporaryFile',side_effect=PermissionError('denied')):
                    try:rs.delivery.validate_output(settings.output,sw)
                    except ValueError as exc:assert str(exc) in settings.result
                    else:raise AssertionError('Ignored denied write')
                assert occupied.read_bytes()==b'original' and broken.is_symlink() and directory.is_dir()
                rs.delivery.validate_output(base/'Kijiji.MP4',sw)
            settings.output='//unsaved.mp4'
            with patch.object(rs.delivery,'check_publication') as probe:
                rs.studio.CheckSetup.execute(setup,context)
                probe.assert_not_called()
            assert reports[-1][0]=={'WARNING'} and ('Hifadhi' if sw else 'Save') in settings.result
            settings.output=str(out)
            for code,word in [(errno.EACCES,'ruhusa' if sw else 'permissions'),
                              (errno.EROFS,'ruhusa' if sw else 'permissions'),
                              (errno.ENOSPC,'nafasi' if sw else 'quota'),
                              (getattr(errno,'EDQUOT',errno.ENOSPC),'nafasi' if sw else 'quota'),
                              (errno.ENOENT,'iliyopo' if sw else 'existing')]:
                with patch.object(rs.delivery.os,'link',side_effect=OSError(code,'test')):
                    rs.studio.CheckSetup.execute(setup,context)
                    assert reports[-1][0]=={'WARNING'} and word in settings.result and 'FFmpeg' in settings.result
                    try:rs.studio.publish_preview(wav,out,1,sw)
                    except ValueError as exc:assert word in str(exc),exc
                    else:raise AssertionError('Failed publication reported success')
                assert set(root.iterdir())==before
    direct.start(s,opts)
    assert out.stat().st_size and not direct.busy() and r.filepath==str(out)
    assert opts.result.startswith('Saved ')
    assert opts.last_export==str(out)
    manager=SimpleNamespace(rhythmscape=opts,clipboard='')
    ctx=SimpleNamespace(window_manager=manager)
    button=SimpleNamespace(exported=True,report=lambda *_:None)
    opts.last_preview=str(root/'preview.mp4')
    assert rs.studio.CopyPreviewPath.execute(button,ctx)=={'FINISHED'}
    assert manager.clipboard==str(out)
    launches=[]
    def launch(filepath):
        launches.append(filepath)
        return {'FINISHED'}
    with patch.object(rs.studio,'bpy',SimpleNamespace(ops=SimpleNamespace(wm=SimpleNamespace(path_open=launch)))):
        assert rs.studio.PreviewFolder.execute(button,ctx)=={'FINISHED'}
        assert launches==[str(out.parent)]
        original=out.rename(root/'moved.mp4')
        reports=[]
        button.report=lambda level,msg:reports.append((level,msg))
        for lang,absent,changed in [('SW','haipatikani','imebadilika'),('EN','unavailable','changed')]:
            opts.ui_language=lang
            assert rs.studio.CopyPreviewPath.execute(button,ctx)=={'FINISHED'}
            assert reports[-1][0]=={'WARNING'} and absent in reports[-1][1]
            assert manager.clipboard==str(out)
            with patch.object(rs.studio.bpy.ops.wm,'path_open',return_value={'CANCELLED'}):
                assert rs.studio.PreviewFolder.execute(button,ctx)=={'CANCELLED'}
                assert ('Nakili njia ya MP4' if lang=='SW' else 'Copy MP4 path') in reports[-1][1]
                assert opts.last_export==manager.clipboard==str(out)
            button.exported=False
            preview=Path(opts.last_preview)
            for data,level in [(None,'WARNING'),(b'','WARNING'),(b'content','INFO')]:
                if data is not None:
                    preview.write_bytes(data)
                assert rs.studio.CopyPreviewPath.execute(button,ctx)=={'FINISHED'}
                assert manager.clipboard==str(preview) and reports[-1][0]=={level}
            preview.unlink()
            button.exported=True
            shutil.copy2(original,out)
            for action in (rs.studio.CopyPreviewPath,rs.studio.PreviewFolder):
                assert action.execute(button,ctx)=={'FINISHED'}
                assert reports[-1][0]=={'WARNING'} and changed in reports[-1][1]
            out.unlink()
            out.symlink_to(original)
            assert changed in rs.delivery.export_warning(opts,lang=='SW')
            out.unlink()
        original.rename(out)
        assert not rs.delivery.export_warning(opts)
    sample=root/'edited.mp4'
    history=SimpleNamespace(last_export=str(sample))
    for sw in (True,False):
        sample.write_bytes(b"abcd")
        missing="hazipo" if sw else "data missing"
        for stamp in (None,""):
            if stamp is None:
                history=SimpleNamespace(last_export=str(sample))
            else:
                history.last_export_stamp=stamp
            assert missing in rs.delivery.export_warning(history,sw)
        for error,word in [(PermissionError(),"Ruhusa" if sw else "denied"),
                           (OSError("offline"),"haipatikani" if sw else "unavailable")]:
            with patch.object(Path,"lstat",side_effect=error):
                assert word in rs.delivery.export_warning(history,sw)
        before=sample.stat()
        history.last_export_stamp=rs.delivery.export_identity(before)
        for data,delta in [(b"dcba",4000000000),(b"",0)]:
            sample.write_bytes(data)
            import os
            os.utime(sample,ns=(before.st_atime_ns,before.st_mtime_ns+delta))
            assert sample.stat().st_ino==before.st_ino
            assert ("imebadilika" if sw else "changed") in rs.delivery.export_warning(history,sw)
    print('PASS direct Blender video and audio')
    # Reopen a moved project and render from its packed sound.
    original_folder=root/'original project'
    original_folder.mkdir()
    moved=root/'moved project'
    r.filepath=s['rs_output']='//local.mp4'
    bpy.ops.wm.save_as_mainfile(filepath=str(original_folder/'demo.blend'),relative_remap=False)
    original_folder.rename(moved)
    bpy.ops.wm.open_mainfile(filepath=str(moved/'demo.blend'))
    s=bpy.context.scene
    r=s.render
    seq=rs.strips(s.sequence_editor)
    opts=bpy.context.window_manager.rhythmscape
    assert not opts.last_export and not opts.last_preview and not opts.last_export_stamp
    s.frame_set(1)
    context.scene=s
    with patch.object(rs.studio,'checks',return_value='FFmpeg'):
        for sw in (False,True):
            settings.ui_language='SW' if sw else 'EN'
            for path in ('//local.mp4',str(moved/'local.mp4'),'//different.mp4'):
                settings.output=path
                rs.studio.CheckSetup.execute(setup,context)
                assert str(moved/'local.mp4') in settings.result and str(original_folder) not in settings.result
                if path=='//different.mp4':
                    assert reports[-1][0]=={'WARNING'} and ('tofauti' if sw else 'different path') in settings.result
                    assert str(moved/'different.mp4') in settings.result
                else:assert reports[-1][0]=={'INFO'}
                assert r.filepath==s['rs_output']=='//local.mp4'
    preview=rs.studio.preview(s)
    assert preview.parent==moved and preview.stat().st_size
    direct.start(s,opts)
    assert (moved/'local.mp4').stat().st_size and not original_folder.exists()
    assert r.filepath==s['rs_output']=='//local.mp4'
    r.filepath=s['rs_output']=str(out)
    print('PASS moved relative preview and direct MP4')

    from array import array
    from rhythmscape import delivery
    track = seq['audio']
    seq['color'].keyframe_insert(data_path='color',frame=1)
    assert delivery.original_audio(s)==track.sound

    def blocked():
        try:
            delivery.original_audio(s)
        except ValueError as exc:
            assert 'export directly' in str(exc)
        else:
            raise AssertionError('Animated mix accepted at neutral playhead')
    channel = s.sequence_editor.channels[track.channel]
    channel.mute = True
    blocked()
    channel.mute = False
    assert delivery.original_audio(s)==track.sound
    meta = seq.new_meta('Additional mix',3,1)
    alt = root/'additional.wav'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i',
                           'sine=frequency=880:duration=1',str(alt)])
    second = seq.new_sound('Second track',str(alt),4,1)
    second.move_to_meta(meta)
    meta.frame_final_duration = 30
    blocked()
    channel.mute = True
    nested = root/'nested.mp4'
    r.filepath = str(nested)
    direct.start(s,opts)
    audio = array('h',subprocess.check_output(['ffmpeg','-v','error','-i',str(nested),
                 '-ac','1','-ar','48000','-f','s16le','-']))
    import numpy as np
    spectrum = abs(np.fft.rfft(audio[4800:28800]))
    assert spectrum[440] > 100000 and spectrum[440] > 20*spectrum[220], spectrum.argmax()
    # The only audible strip is inside a trimmed group.
    meta.frame_final_duration = 20
    s.frame_set(4)
    s['rs_output'] = str(nested)
    with patch.object(rs.studio,'validate_preview',wraps=rs.studio.validate_preview) as check:
        sample = rs.studio.preview(s)
        assert check.call_args.args[2] and check.call_args.kwargs['through']==17, check.call_args
    pcm = array('h',subprocess.check_output(['ffmpeg','-v','error','-i',str(sample),
                 '-ac','1','-ar','48000','-f','s16le','-']))
    assert abs(np.fft.rfft(pcm[:24000])).argmax()==440
    editor = s.sequence_editor
    for control in (second,meta,meta.channels[second.channel],editor.channels[meta.channel]):
        control.mute = True
        assert rs.studio.audio_through(editor,4,31)==0
        control.mute = False
        assert rs.studio.audio_through(editor,4,31)==17
    assert rs.studio.audio_through(editor,21,31)==0
    assert rs.studio.audio_through(editor,4,9)==5
    s.frame_set(1)
    channel.mute = False
    seq.remove(meta)
    assert delivery.original_audio(s)==track.sound

    driver = track.driver_add('pan')
    driver.driver.expression = '0.0'
    blocked()
    driver.mute = True
    assert delivery.original_audio(s)==track.sound
    track.driver_remove('pan')
    for frame,level in [(1,1),(10,1),(13,.2),(30,.2)]:
        track.volume = level
        track.keyframe_insert(data_path='volume',frame=frame)
    s.frame_set(1)
    assert track.volume==1
    blocked()
    volume = next(c for c in delivery._mix_curves(s.animation_data)
                  if c.data_path == track.path_from_id('volume'))
    # Simulate the layered Action API on versions with legacy Actions.
    slot = object()
    layer_strip = SimpleNamespace(channelbag=lambda key: SimpleNamespace(fcurves=[volume]) if key is slot else None)
    layered = SimpleNamespace(is_action_layered=True, layers=[SimpleNamespace(strips=[layer_strip])])
    anim = SimpleNamespace(action=layered, action_slot=slot, drivers=[], nla_tracks=[])
    assert list(delivery._mix_curves(anim)) == [volume]
    anim.action_slot = object()
    assert not list(delivery._mix_curves(anim))
    volume.mute = True
    assert delivery.original_audio(s)==track.sound
    track.volume = .5
    blocked()
    track.volume = 1
    volume.mute = False
    blocked()
    mixed = root/'mixed.mp4'
    r.filepath = str(mixed)
    direct.start(s,opts)
    samples = array('h',subprocess.check_output(['ffmpeg','-v','error','-i',str(mixed),
                     '-ac','1','-ar','48000','-f','s16le','-']))
    loud = sum(map(abs,samples[4800:14400]))
    quiet = sum(map(abs,samples[28800:38400]))
    assert loud and .14 < quiet/loud < .26, (loud,quiet)
    print('PASS direct volume ratio',quiet/loud)
    s['rs_output'] = str(mixed)
    s.frame_set(4)
    preview = rs.studio.preview(s)
    pcm = array('h',subprocess.check_output(['ffmpeg','-v','error','-i',str(preview),
                 '-ac','1','-ar','48000','-f','s16le','-']))
    # Frame 4 starts 4800 samples into the full movie.
    for start in (2400,24000):
        reference = sum(map(abs,samples[start+4800:start+14400]))
        actual = sum(map(abs,pcm[start:start+9600]))
        assert reference and .95 < actual/reference < 1.05, (start,actual,reference)
    s.frame_set(1)
    nla = s.animation_data.nla_tracks.new()
    nla.strips.new('mix',1,s.animation_data.action)
    s.animation_data.action = None
    assert track.volume == 1
    assert delivery._animated_mix(s,track)
    blocked()
    nla.mute = True
    assert delivery.original_audio(s)==track.sound
    nla.mute = False
    nla.strips[0].mute = True
    assert delivery.original_audio(s)==track.sound
    nla.strips[0].mute = False
    blocked()
    s.animation_data_clear()
    track.volume = 1
    assert delivery.original_audio(s)==track.sound
    r.filepath = str(out)
    for mode in ('cancel','stall','exit','success','race','lost','replaced','changed','truncated','broken'):
        opts.ui_language='SW'
        target=root/(mode+'.mp4')
        r.filepath=str(target)
        def launch(*args,**kwargs):
            data=out.read_bytes()
            Path(r.filepath).write_bytes(b'bad' if mode=='broken' else data[:-1] if mode=='truncated' else data)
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
            if mode in ('stall','exit'):
                cmd = 'import time; time.sleep(30)' if mode=='stall' else 'raise SystemExit(17)'
                with patch.object(delivery,'verification_command',return_value=[shutil.which("python3") or "python",'-c',cmd]):
                    assert direct.poll()
                proc = direct._job['proc']
                retained = direct._job['movie']
                if mode=='stall':
                    with patch.object(direct,'time',SimpleNamespace(monotonic=lambda:direct._job['since']+121)):
                        (retained.parent/'progress').write_text('frame=5\n')
                        assert direct.poll() and direct._job['decoded']==5
                    direct._job['activity'] = time.monotonic()-121
                    direct._job['audio_check'].write_bytes(b'audio')
                    assert direct.poll()
                    direct._job['activity'] = time.monotonic()-121
                    assert direct.poll() is None
                else:
                    assert proc.wait(timeout=5)==17
                    # The first verification can lose access before it records recovery.
                    with patch.object(Path,'lstat',side_effect=OSError('offline')):
                        assert direct.poll() is None
                    assert 'Unganisha' in opts.result and direct.retained(s)

            if mode=='success':
                assert direct.poll() and direct.summary(s)
                saved = (s['rs_id'], r.filepath, opts.result, set(bpy.data.scenes))
                for language, phrase in [('EN','verification'),('SW','uthibitishaji')]:
                    opts.ui_language = language
                    for name in ('preview','delivery','generate','analyze','export_video','change_location'):
                        assert not getattr(bpy.ops.rhythmscape,name).poll(), name
                    try:
                        rs.studio.preview(s,sw=language=='SW')
                    except ValueError as exc:
                        assert phrase in str(exc), exc
                    else:
                        raise AssertionError('Preview during MP4 verification')
                    assert saved == (s['rs_id'], r.filepath, opts.result, set(bpy.data.scenes))
            if mode=='changed':
                assert direct.poll()
                direct._job['proc'].wait(timeout=10)
                direct._job['movie'].write_bytes(b'changed')
            while direct.poll():
                assert time.monotonic()<limit
                time.sleep(.02)
        assert not direct.busy() and r.filepath==str(target)
        assert bpy.ops.rhythmscape.preview.poll() and bpy.ops.rhythmscape.delivery.poll()
        if mode in ('stall','exit'):
            assert proc.poll() is not None and not target.exists()
            assert str(retained) in opts.result and retained.read_bytes()==out.read_bytes()
            assert list(retained.parent.iterdir())==[retained]
            if mode=='stall': assert 'umekwama' in opts.result
            assert direct.retained(s)['movie']==retained
            if mode=='stall':
                # Simulate a disconnected mount by taking the render folder offline.
                hidden = retained.parent.with_name('offline')
                retained.parent.rename(hidden)
                try:
                    for language,word in [('EN','Reconnect'),('SW','Unganisha')]:
                        opts.ui_language = language
                        try:
                            direct.retry(s,opts,numbered=True)
                        except ValueError as exc:
                            assert word in str(exc), exc
                        else:
                            raise AssertionError('Offline render accepted')
                        assert direct.retained(s) and not direct.busy()
                finally:
                    hidden.rename(retained.parent)
                with patch.object(Path,'lstat',side_effect=PermissionError('drive busy')):
                    try:
                        direct.retry(s,opts)
                    except ValueError as exc:
                        assert 'Unganisha' in str(exc)
                    else:
                        raise AssertionError('Unreadable render accepted')
                with patch.object(direct,'bpy',SimpleNamespace(app=api.app)):
                    direct.retry(s,opts)
                    retained.parent.rename(hidden)
                    try:
                        assert direct.poll() is None
                        assert 'Unganisha' in opts.result and not direct.busy()
                        assert direct.retained(s)['movie']==retained and not target.exists()
                    finally:
                        hidden.rename(retained.parent)
                target.write_bytes(b'peer')
                try:
                    direct.retry(s,opts)
                except ValueError:
                    assert target.read_bytes()==b'peer' and not direct.busy()
                else:
                    raise AssertionError('Occupied output accepted')
                target.unlink()
                with patch.object(direct,'bpy', SimpleNamespace(app=api.app)):
                    cmd = [shutil.which('python3') or 'python', '-c',
                           "import sys; sys.exit('No space left on device')"]
                    with patch.object(delivery,'verification_command',return_value=cmd):
                        direct.retry(s,opts)
                        assert direct.poll()
                        direct._job['proc'].wait(timeout=5)
                        assert direct.poll() is None
                    assert 'Nafasi' in opts.result, opts.result
                    assert not target.exists() and retained.read_bytes()==out.read_bytes()
                    direct.retry(s,opts)
                    assert direct.poll()
                    target.write_bytes(b'late peer')
                    while direct.poll():
                        assert time.monotonic()<limit
                        time.sleep(.02)
                    assert target.read_bytes()==b'late peer' and retained.exists()
                    target.unlink()
                    direct.retry(s,opts)
                    assert direct.poll()
                    while direct.poll():
                        assert time.monotonic()<limit
                        time.sleep(.02)
                assert not direct.retained(s) and not direct.busy()
                assert target.read_bytes()==out.read_bytes() and not retained.exists()
                assert not list(root.glob('RhythmScape-check-*'))
            else:
                retained.write_bytes(b'changed')
                try:
                    direct.retry(s,opts)
                except ValueError as exc:
                    assert 'imebadilika' in str(exc)
                else:
                    raise AssertionError('Changed file accepted')
                assert not target.exists() and not direct.busy()
            if mode=='exit':
                assert not direct.retained(s)
        elif mode=='race':
            assert bpy.ops.rhythmscape.retry_verification.poll()
            sibling = s.copy()
            bpy.context.window.scene = sibling
            assert not bpy.ops.rhythmscape.retry_verification.poll()
            bpy.context.window.scene = s
            bpy.data.scenes.remove(sibling)
            assert bpy.ops.rhythmscape.retry_verification.poll()
            assert target.read_bytes()==b'keep'
            assert any(p.read_bytes()==out.read_bytes() for p in root.glob('RhythmScape-*/render.mp4'))
            first = root/'race-recovered-001.mp4'
            first.write_bytes(b'prior')
            with patch.object(direct,'bpy', SimpleNamespace(app=api.app)):
                direct.retry(s,opts,numbered=True)
                while direct.poll():
                    assert time.monotonic()<limit
                    time.sleep(.02)
            assert target.read_bytes()==b'keep' and first.read_bytes()==b'prior'
            assert (root/'race-recovered-002.mp4').read_bytes()==out.read_bytes()
            assert not bpy.ops.rhythmscape.retry_verification.poll()
        elif mode in ('lost','replaced'):
            assert 'iliyothibitishwa ipo' in opts.result
            assert Path(opts.result.split('ipo ',1)[1]).read_bytes()==out.read_bytes()
            assert target.read_bytes()==b'peer' if mode=='replaced' else not target.exists()
        elif mode=='changed':
            assert not target.exists() and 'imebadilika' in opts.result
        elif mode=='truncated':
            assert not target.exists() and 'haijakamilika' in opts.result,opts.result
            item=direct.retained(s)
            assert item['incomplete'] and item['movie'].read_bytes()==out.read_bytes()[:-1]
            assert not bpy.ops.rhythmscape.retry_verification.poll()
            assert bpy.ops.rhythmscape.forget_recovery.poll()
            for language,phrase in [('EN','render again'),('SW','uunde video tena')]:
                opts.ui_language=language
                for numbered in (False,True):
                    try:direct.retry(s,opts,numbered=numbered)
                    except ValueError as exc:assert phrase in str(exc),exc
                    else:raise AssertionError('Retried an incomplete file')
            assert not direct.busy() and not target.exists()
        elif mode=='success':
            assert target.read_bytes()==out.read_bytes() and opts.result.startswith('Imehifadhiwa')
        else:
            assert not target.exists() and 'Imehifadhiwa' not in opts.result
        print('PASS',mode,opts.result)
    pending = direct.retained(s)['movie']
    stack=list(direct.recoveries(direct.retained(s)))
    assert [item['out'].stem for item in stack[:2]]==['broken','truncated']
    # A new successful render must not consume an unrelated retained file.
    r.filepath=str(root/'another.mp4')
    direct.start(s,opts)
    assert Path(r.filepath).is_file()
    assert list(direct.recoveries(direct.retained(s)))==stack
    assert all(item['movie'].exists() for item in stack)
    r.filepath=str(target)
    # A second master's dismissal must not affect the original recovery.
    dismiss = bpy.ops.rhythmscape.forget_recovery
    assert dismiss.poll()
    for lang in ('EN','SW'):
        opts.ui_language = lang
        other = s.copy()
        bpy.context.window.scene = other
        assert not dismiss.poll()
        direct._retained[other.session_uid] = direct.retained(s).copy()
        with patch.object(direct,'busy',return_value=True):
            assert not dismiss.poll()
        def cancel_dialog(operator,event,**kwargs):
            assert kwargs['confirm_text']==('Ondoa taarifa' if lang=='SW' else 'Dismiss warning')
            return {'CANCELLED'}
        ctx = SimpleNamespace(scene=other,window_manager=SimpleNamespace(rhythmscape=opts,invoke_confirm=cancel_dialog))
        assert direct.ForgetRecovery.invoke(None,ctx,None)=={'CANCELLED'}
        assert dismiss.poll() and direct.retained(other)['movie']==pending
        contents = {p:p.read_bytes() for p in root.rglob('*.mp4')}
        with patch.object(Path,'lstat',side_effect=PermissionError('offline')):
            assert dismiss()=={'FINISHED'}
        assert str(pending) in opts.result
        assert ('Taarifa' if lang=='SW' else 'Warning dismissed') in opts.result
        for entry in stack[1:]:
            assert dismiss.poll() and direct.retained(other) is entry
            assert dismiss()=={"FINISHED"}
        assert not dismiss.poll() and not direct.retained(other)
        assert contents == {p:p.read_bytes() for p in root.rglob('*.mp4')}
        bpy.context.window.scene = s
        bpy.data.scenes.remove(other)
        assert dismiss.poll() and direct.retained(s)['movie']==pending
    print('PASS offline dismissal, bilingual status, busy and scene isolation')
    project=str(root/'output.blend')
    bpy.ops.wm.save_as_mainfile(filepath=project,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=project)
    assert bpy.context.scene.render.filepath==str(target)
    assert pending.exists() and not direct._retained
    assert not bpy.ops.rhythmscape.retry_verification.poll()
    print('PASS reopened output path and session recovery cleanup')
rs.unregister()
