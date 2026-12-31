"""Decode the preview at the intro boundary, including the soundtrack."""
import bpy
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd()))
import rhythmscape as rs

def ff(*args):
    return subprocess.check_output(['ffmpeg', '-v', 'error', *map(str, args)])

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    intro = folder/'flight.mp4'
    tone = folder/'tone.wav'
    ff('-f','lavfi','-i','color=red:s=640x360:r=30:d=1,drawbox=x=160:y=0:w=320:h=360:c=blue:t=fill',intro)
    ff('-f','lavfi','-i','sine=duration=11:sample_rate=48000',tone)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.fps = 30
    scene.frame_end = 330
    scene['rs_output'] = str(folder/'final.mp4')
    seq = rs.strips(scene.sequence_editor_create())
    seq.new_sound('Song', str(tone), 1, 1)
    assert rs.add_intro(seq,str(intro),SimpleNamespace(seconds=1,ui_language='EN'),330)==30
    seq.new_effect('Concert','COLOR',2,31,frame_end=331).color=(0,1,0)
    scene.frame_set(26)
    movie = rs.studio.preview(scene)
    assert seq['Opening flight'].transform.scale_x == 2
    rgb = ff('-i',movie,'-vf','scale=16:8','-pix_fmt','rgb24','-f','rawvideo','-')
    assert len(rgb)==60*16*8*3
    for i in range(60):
        for x in (1,6,10,14):
            j = ((i*8+4)*16+x)*3
            expected = (0 if x in (1,14) else 2) if i<5 else 1
            assert rgb[j+expected]>180, (i,x,list(rgb[j:j+3]))
    samples = array('h',ff('-i',movie,'-ac','1','-ar','48000','-f','s16le','-'))
    for start in range(0,96000,480):
        assert max(map(abs,samples[start:start+480]))>1000, start

    # A square clip should leave side bars when the user requests full framing.
    rs.register()
    opts = bpy.context.window_manager.rhythmscape
    # Exercise the real preview operator and encoder. Only the input probes time out.
    from unittest.mock import patch
    other = folder/'second folder'/'flight.mp4'
    other.parent.mkdir()
    other.write_bytes(intro.read_bytes())
    duplicate = seq.new_movie('Repeated opening',str(intro),3,1)
    overlay = seq.new_movie('Other opening',str(other),4,1)
    run = subprocess.run
    def slow_inputs(args,**kwargs):
        if '-protocol_whitelist' in args and '-i' in args:
            path = args[args.index('-i')+1]
            if path in (str(intro),str(other)):
                seen.append(path)
                raise subprocess.TimeoutExpired(args,10)
        return run(args,**kwargs)
    for lang,warning,saved in [('EN','10 seconds','Saved '),('SW','sekunde 10','Imehifadhiwa ')]:
        opts.ui_language=lang
        seen=[]
        with patch.object(subprocess,'run',side_effect=slow_inputs):
            assert bpy.ops.rhythmscape.preview()=={'FINISHED'}
        assert sorted(seen)==sorted([str(intro),str(other)]),seen
        assert opts.result.count(warning)==2 and all(opts.result.count(p)==1 for p in seen),opts.result
        output=Path(opts.last_preview)
        assert opts.result.splitlines()[0]==saved+str(output)
        assert len(ff('-i',output,'-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'))==180
        assert len(ff('-i',output,'-ac','1','-ar','8000','-f','s16le','-'))>=32000
        with patch.object(rs.studio,'preview',side_effect=ValueError('failed render')):
            reporter=SimpleNamespace(report=lambda *_:None, location_switch=False, around=False)
            assert rs.studio.Preview.execute(reporter,bpy.context)=={'CANCELLED'}
        assert opts.last_preview==str(output)
        launches=[]
        def launch(filepath):
            launches.append(filepath)
            return {'FINISHED'}
        with patch.object(rs.studio,'bpy',SimpleNamespace(ops=SimpleNamespace(wm=SimpleNamespace(path_open=launch)))):
            assert not rs.studio.open_preview_folder(opts.last_preview,lang=='SW')
            assert launches==[str(output.parent)]
            assert opts.last_preview_stamp==rs.delivery.export_identity(output.lstat())
            reports=[]
            button=SimpleNamespace(report=lambda level,msg:reports.append((level,msg)))
            wm=SimpleNamespace(rhythmscape=opts,clipboard='')
            ctx=SimpleNamespace(window_manager=wm)
            original=output.rename(output.with_suffix('.offline'))
            assert rs.studio.CopyPreviewPath.execute(button,ctx)=={'FINISHED'}
            assert reports[-1][0]=={'WARNING'} and wm.clipboard==str(output)
            output.write_bytes(b'replacement')
            for action in (rs.studio.CopyPreviewPath,rs.studio.PreviewFolder):
                assert action.execute(button,ctx)=={'FINISHED'}
                assert ('imebadilika' if lang=='SW' else 'changed') in reports[-1][1]
            original.replace(output)
            reports.clear()
            assert rs.studio.PreviewFolder.execute(button,ctx)=={'FINISHED'}
            assert not reports
            assert rs.studio.CopyPreviewPath.execute(button,ctx)=={'FINISHED'}
            assert reports[-1][0]=={'INFO'}
            output.unlink()
            assert output.name in rs.studio.open_preview_folder(opts.last_preview,lang=='SW')
            moved=folder/'moved'
            moved.mkdir()
            renamed=moved.rename(folder/'renamed')
            try:rs.studio.open_preview_folder(str(moved/'draft.mp4'),lang=='SW')
            except ValueError as exc:assert ('Unganisha' if lang=='SW' else 'Reconnect') in str(exc)
            else:raise AssertionError('Moved folder opened')
            assert len(launches)==4
            renamed.rmdir()
        messages=[]
        reporter=SimpleNamespace(report=lambda level,msg:messages.append((level,msg)))
        manager=SimpleNamespace(rhythmscape=opts,clipboard='unchanged')
        context=SimpleNamespace(window_manager=manager)
        for failure in ({'CANCELLED'},OSError('file manager'),RuntimeError('launcher')):
            def unavailable(filepath):
                if isinstance(failure,Exception):raise failure
                return failure
            with patch.object(rs.studio,'bpy',SimpleNamespace(ops=SimpleNamespace(wm=SimpleNamespace(path_open=unavailable)))):
                assert rs.studio.PreviewFolder.execute(reporter,context)=={'CANCELLED'}
            assert ('Nakili njia' if lang=='SW' else 'Copy preview path') in messages[-1][1]
            assert manager.clipboard=='unchanged' and opts.last_preview==str(output)
        prior=opts.result
        opts.last_preview=str(folder/'Muziki na café'/'clip 01.mp4')
        assert rs.studio.CopyPreviewPath.execute(reporter,context)=={'FINISHED'}
        assert manager.clipboard==opts.last_preview and opts.result==prior
        assert ('imenakiliwa' if lang=='SW' else 'copied') in messages[-1][1]
        class Blocked:
            rhythmscape=opts
            clipboard=property(lambda self:'')
        assert rs.studio.CopyPreviewPath.execute(reporter,SimpleNamespace(window_manager=Blocked()))=={'CANCELLED'}
        assert opts.last_preview in messages[-1][1]
        opts.last_preview=''
        assert rs.studio.CopyPreviewPath.execute(reporter,context)=={'CANCELLED'}
        assert manager.clipboard.endswith('clip 01.mp4')
        opts.last_preview=str(output)
    seq.remove(overlay)
    seq.remove(duplicate)
    opts.ui_language='EN'
    print('PASS rendered bilingual timeout warnings for distinct paths and a repeated source')
    opts.size, opts.aspect, opts.world = '720', 'WIDE', 'STAG'
    opts.crowd, opts.effects = 0, False
    opts.output = str(folder/'square.mp4')
    opts.intro = str(folder/'square-in.mp4')
    assert not opts.fit_intro
    opts.fit_intro = True
    ff('-f','lavfi','-i','color=red:s=360x360:r=30:d=1',opts.intro)
    pulse = folder/'pulse.wav'
    ff('-f','lavfi','-i','sine=duration=0.05:sample_rate=48000','-af','adelay=1000,apad=whole_dur=11',pulse)
    master = rs.generate(bpy.context,opts,str(pulse),330,120,list(range(1,331,15)),
                         [.8]*331,[.6]*331,[.7]*22)
    cuts = rs.strips(master.sequence_editor)
    concert = cuts['Live festival'].scene
    concert.render.engine = 'CYCLES'
    concert.cycles.samples = 1
    concert.cycles.use_denoising = False
    for obj in concert.objects:
        if obj.type != 'CAMERA':
            obj.hide_render = True
    concert.world.use_nodes = False
    concert.world.color = (0,1,0)
    master.frame_end = 33
    master.frame_set(26)
    clip = rs.studio.preview(master)
    pixels = ff('-i',clip,'-vf','scale=16:8','-pix_fmt','rgb24','-f','rawvideo','-')
    for i in range(8):
        row = pixels[(8*i+4)*48:(8*i+5)*48]
        if i < 5:
            assert max(row[:3]+row[-3:])<30 and row[24]>180, row
        else:
            assert row[25]>150, row
    pcm = array('h',ff('-i',clip,'-ac','1','-ar','48000','-f','s16le','-'))
    onset = next(i for i,v in enumerate(pcm) if abs(v)>1000)
    assert abs(onset-8000)<800, onset

    from rhythmscape import delivery, direct
    cuts.remove(cuts['Opening flight'])
    opts.intro = str(folder/'portrait.mp4')
    ff('-f','lavfi','-i','color=red:s=360x640:r=30:d=1',opts.intro)
    assert rs.add_intro(cuts,opts.intro,opts,330)==30
    master['rs_end'] = 33
    master['rs_output'] = str(folder/'resume.mp4')
    master.frame_set(1)
    bpy.context.window.scene = master
    master.render.filepath = opts.output
    direct.start(master,opts)
    out, cache = delivery.job(master)
    assert delivery.prepare(master,cache,True)==33
    bpy.ops.render.render(animation=True)
    assert delivery.prepare(master,cache,False)==0
    track = cuts['Original music']
    for key,value in [('frame_offset_start',1),('frame_offset_end',1),('volume',.5),('pan',.5)]:
        old = getattr(track,key)
        setattr(track,key,value)
        try:
            delivery.encode(master,cache,out,True)
        except ValueError as error:
            assert 'Tumia sauti' in str(error), error
        else:
            raise AssertionError(key)
        setattr(track,key,old)
    delivery.encode(master,cache,out)
    for movie in (opts.output,out):
        rgb = ff('-i',movie,'-vf','scale=32:18','-pix_fmt','rgb24','-f','rawvideo','-')
        assert len(rgb)==33*32*18*3
        for i in range(33):
            row = rgb[(18*i+9)*96:(18*i+10)*96]
            if i<30:
                assert max(row[:24]+row[-24:])<30 and row[48]>180, row
            else:
                assert row[49]>150, row
        audio = array('h',ff('-i',movie,'-ac','1','-ar','48000','-f','s16le','-'))
        onset = next(i for i,v in enumerate(audio) if abs(v)>1000)
        assert abs(onset-48000)<800, onset

    # Group both shots and inspect the temporary scene during rendering.
    group = cuts.new_meta('Shots',3,1)
    opening = cuts['Opening flight']
    live = cuts['Live festival']
    opening.move_to_meta(group)
    live.move_to_meta(group)
    # Recalculate the new meta strip from its children before trimming.
    live.frame_final_end = 34
    group.frame_final_duration = 33
    assert group.frame_offset_end == 0
    master.frame_set(26)
    original_scale = opening.transform.scale_x
    concert.eevee.taa_render_samples = 16
    seen = []
    def observe(draft,*args):
        if draft.name.startswith('RhythmScape preview') and draft.sequence_editor:
            nested = rs.strips(rs.strips(draft.sequence_editor)['Shots'])
            child = nested['Live festival'].scene
            seen.append((child != concert,child.render.resolution_x,child.eevee.taa_render_samples,
                         nested['Opening flight'].transform.scale_x))
    before = set(bpy.data.scenes)
    bpy.app.handlers.render_pre.append(observe)
    try:
        grouped = rs.studio.preview(master)
    finally:
        bpy.app.handlers.render_pre.remove(observe)
    assert seen and all(item == (True,640,1,original_scale/2) for item in seen),seen
    assert before == set(bpy.data.scenes)
    assert opening.transform.scale_x == original_scale and live.scene == concert
    assert concert.eevee.taa_render_samples == 16
    assert concert.render.resolution_x == 1280
    frames = ff('-i',grouped,'-vf','scale=32:18','-pix_fmt','rgb24','-f','rawvideo','-')
    assert len(frames)==8*32*18*3
    for i in range(8):
        row = frames[(18*i+9)*96:(18*i+10)*96]
        if i < 5:
            assert max(row[:24]+row[-24:])<30 and row[48]>180, row
        else:
            assert row[49]>150, row

    # Compare translated shots against the full-size master, including group offsets.
    import numpy as np
    group.transform.offset_x = 80
    opening.transform.offset_x = 120
    live.transform.offset_y = 120
    master.frame_start = 30
    master.frame_end = 31
    master.frame_set(30)
    full = folder/'offset-reference.mp4'
    master.render.image_settings.file_format = 'FFMPEG'
    master.render.filepath = str(full)
    master.render.use_overwrite = True
    bpy.ops.render.render(animation=True,scene=master.name)
    master.frame_set(30)
    translated = rs.studio.preview(master)
    def bounds(path):
        raw = ff('-i',path,'-vf','scale=320:180','-pix_fmt','rgb24','-f','rawvideo','-')
        images = np.frombuffer(raw,dtype=np.uint8).reshape(-1,180,320,3)
        boxes = []
        for index,image in enumerate(images):
            y,x = np.where(image[:,:,int(index>=len(images)//2)]>140)
            boxes.append((x.min(),y.min(),x.max(),y.max()))
        return np.array(boxes)
    reference, draft = bounds(full), bounds(translated)
    assert np.max(np.abs(reference-draft))<=2,(reference,draft)
    assert (group.transform.offset_x, opening.transform.offset_x, live.transform.offset_y)==(80,120,120)

    # Animated group translation, movie zoom and concert movement.
    for frame,dx,zoom,dy in [(27,-120,.65,40),(33,120,1.35,200)]:
        for transform,prop,value in [(group.transform,'offset_x',dx),
                                     (opening.transform,'scale_x',zoom),
                                     (live.transform,'offset_y',dy)]:
            setattr(transform,prop,value)
            transform.keyframe_insert(data_path=prop,frame=frame)
    master.frame_start,master.frame_end = 28,33
    master.frame_set(28)
    animated = folder/'animated-reference.mp4'
    master.render.filepath = str(animated)
    bpy.ops.render.render(animation=True,scene=master.name)
    master.frame_set(28)
    original = master.animation_data.action
    def keys():
        return [(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right))
                for c in original.fcurves for k in c.keyframe_points]
    saved = keys()
    actions = set(bpy.data.actions)
    motion = rs.studio.preview(master)
    assert master.animation_data.action==original and saved==keys()
    assert set(bpy.data.actions)==actions
    reference, draft = bounds(animated), bounds(motion)
    assert len(reference)==6 and len(draft)==6
    assert np.max(np.abs(reference-draft))<=2,(reference,draft)

    # An interrupted preview must release the temporary action too.
    from unittest.mock import patch
    with patch.object(rs.studio, 'bpy', SimpleNamespace(
            app=bpy.app, data=bpy.data, ops=SimpleNamespace(render=SimpleNamespace(
                render=lambda *args,**kwargs: {'CANCELLED'})))):
        try:
            rs.studio.preview(master)
        except ValueError as exc:
            assert 'CANCELLED' in str(exc), exc
        else:
            raise AssertionError('Cancelled preview succeeded')
    assert set(bpy.data.actions)==actions and set(bpy.data.scenes)==before
    assert master.animation_data.action==original and saved==keys()

    # Combine NLA zoom, an additive offset modifier and a frame-driven pan.
    curve = original.fcurves.find(group.transform.path_from_id('offset_x'))
    modifier = curve.modifiers.new('GENERATOR')
    modifier.use_additive = True
    modifier.coefficients = (48,0)
    lane = master.animation_data.nla_tracks.new()
    clip = lane.strips.new('Moving shots',27,original)
    master.animation_data.action = None
    driver = opening.transform.driver_add('offset_x')
    driver.driver.expression = '60 + (frame - 28) * 25'
    master.frame_set(28)
    composite = folder/'composite-reference.mp4'
    master.render.filepath = str(composite)
    bpy.ops.render.render(animation=True,scene=master.name)
    master.frame_set(28)
    motion = rs.studio.preview(master)
    reference, draft = bounds(composite), bounds(motion)
    assert np.max(np.abs(reference-draft))<=2,(reference,draft)
    assert clip.action == original and saved == keys()
    assert set(bpy.data.actions)==actions and set(bpy.data.scenes)==before
    assert driver.driver.expression == '60 + (frame - 28) * 25'
    assert tuple(modifier.coefficients)==(48,0)

    # Reopen with an offline relative video inside a meta strip.
    name = master.name
    source = Path(bpy.path.abspath(opening.filepath))
    opening.filepath = '//' + source.name
    assert opts.last_preview
    project = folder/'offline.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(project), relative_remap=False)
    offline = source.rename(folder/'offline.mp4')
    bpy.ops.wm.open_mainfile(filepath=str(project))
    master = bpy.data.scenes[name]
    opts = bpy.context.window_manager.rhythmscape
    assert not opts.last_preview and not opts.last_preview_stamp
    opts.ui_language='SW'
    before = set(bpy.data.scenes)
    for call,word in [(lambda:rs.studio.preview(master),'Restore'),
                      (lambda:rs.direct.start(master,opts),'Rejesha')]:
        try:call()
        except ValueError as exc:assert word in str(exc) and source.name in str(exc),exc
        else:raise AssertionError('Missing external footage accepted')
    assert not rs.direct.busy() and set(bpy.data.scenes)==before
    rs.studio.check_movies(master,start=31,stop=34)
    size = f'{master.render.resolution_x}x{master.render.resolution_y}'
    ff('-f','lavfi','-i',f'color=blue:s={size}:r=30','-frames:v','30',
       '-threads','1',folder/'f%06d.png')
    rs.studio.check_movies(master,start=1,cache=folder)
    last=folder/'f000030.png'
    good=last.read_bytes()
    for damaged in (None,good[:-8],good[:40]+bytes([good[40]^1])+good[41:]):
        if damaged is None:
            last.unlink()
        else:
            last.write_bytes(damaged)
        try:rs.studio.check_movies(master,start=1,cache=folder)
        except ValueError as exc:assert 'Restore' in str(exc)
        else:raise AssertionError('Invalid cache accepted')
    last.write_bytes(good)
    source.write_bytes(offline.read_bytes()[:32])
    for sw,word in [(False,'unreadable'),(True,'haisomeki')]:
        try:rs.studio.check_movies(master,sw)
        except ValueError as exc:assert word in str(exc),exc
        else:raise AssertionError('Truncated video accepted')
    rs.studio.check_movies(master,start=1,cache=folder)
    source.unlink()
    offline.rename(source)
    rs.studio.check_movies(master)
    print('PASS offline intro, cached frames, range and relink after reload')

    # A fast-start MP4 retains its stream index after losing the final packets.
    source.rename(offline)
    ff('-f','lavfi','-i','testsrc2=size=360x360:rate=30:duration=1',
       '-c:v','libx264','-g','1','-movflags','+faststart',source)
    encoded=source.read_bytes()
    source.write_bytes(encoded[:len(encoded)*2//3])
    assert rs.studio._movie_readable(source)
    rs.studio.check_movies(master,start=1,stop=5)
    try:rs.studio.check_movies(master,start=1)
    except ValueError as exc:assert 'unreadable' in str(exc)
    else:raise AssertionError('Damaged tail accepted')
    rs.studio.check_movies(master,start=1,cache=folder)
    with patch.object(rs.studio,'_movie_readable',side_effect=AssertionError('Unneeded probe')):
        rs.studio.check_movies(master,start=1,cache=folder)
    for i in range(1,9):
        (folder/f'f{i:06d}.png').unlink()
    with patch.object(rs.studio,'_movie_readable',wraps=rs.studio._movie_readable) as probe:
        rs.studio.check_movies(master,start=1,cache=folder)
        probe.assert_called_once_with(source,8)
    gap=folder/'f000029.png'
    gap.write_bytes(good[:-8])
    try:rs.studio.check_movies(master,start=1,cache=folder)
    except ValueError as exc:assert 'Restore' in str(exc)
    else:raise AssertionError('Damaged frame in cached ending accepted')
    gap.write_bytes(good)
    source.write_bytes(encoded)
    rs.studio.check_movies(master,start=1)
    with patch.object(rs.studio,'ffmpeg',side_effect=ValueError('missing')):
        rs.studio.check_movies(master,start=1)
    with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('ffmpeg',10)) as probe:
        rs.studio.check_movies(master,start=1)
        assert probe.called
        for sw,phrase in [(False,'10 seconds'),(True,'sekunde 10')]:
            notices=[]
            for repeat in range(2):
                rs.studio.check_movies(master,sw,start=1,notices=notices)
            assert len(notices)==1 and source.name in notices[0] and phrase in notices[0],notices
    print('PASS damaged tail, early range, complete cache, no CLI and timeout')
