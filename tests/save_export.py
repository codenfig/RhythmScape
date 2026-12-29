"""Use real Blender save/load handlers and simulate a pending UI render."""
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import direct

rs.register()
scene = bpy.context.scene
scene['rs_id'] = 'save-test'
opts = bpy.context.window_manager.rhythmscape
stub = SimpleNamespace(
    app=SimpleNamespace(background=False, timers=SimpleNamespace(register=lambda *a, **k: None)),
    ops=SimpleNamespace(render=SimpleNamespace(render=lambda *a, **k: {'RUNNING_MODAL'})))

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    original = root/'original.mp4'
    scene.render.filepath = str(original)
    with patch.object(direct, 'bpy', stub):
        direct.start(scene, opts)
    private = scene.render.filepath
    assert private != str(original)
    direct.before_save()
    assert scene.render.filepath == str(original)
    direct.after_save()
    assert scene.render.filepath == private
    blocked = root/"not-a-directory"
    blocked.write_text("occupied")
    try:
        result=bpy.ops.wm.save_as_mainfile(filepath=str(blocked/"failed.blend"))
        assert "CANCELLED" in result
    except RuntimeError:
        pass
    assert scene.render.filepath == private and direct.busy()
    print("PASS failed Save As retained active path")
    changed = str(root/'new-choice.mp4')
    scene.render.filepath = changed
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'custom.blend'), copy=True)
    assert scene.render.filepath == changed
    scene.render.filepath = private
    for index in range(2):
        project = root/f'active-{index}.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(project), relative_remap=False)
        assert scene.render.filepath == private and direct.busy()
    bpy.ops.wm.open_mainfile(filepath=str(project))
    assert not direct.busy()
    assert bpy.context.scene.render.filepath == str(original), bpy.context.scene.render.filepath
    assert not original.exists()
    bpy.ops.wm.open_mainfile(filepath=str(root/'custom.blend'))
    assert bpy.context.scene.render.filepath == changed
    assert not Path(private).parent.exists()
    print('PASS reopened active export, no stale job')
    import uuid
    scene=bpy.context.scene
    scene['rs_id']=str(uuid.uuid4())
    scene['rs_end']=scene.frame_end=2
    scene.render.fps=30
    scene.render.resolution_percentage=100
    scene.render.resolution_x=scene.render.resolution_y=64
    scene.render.filepath=scene['rs_output']='//relative.mp4'
    out,cache=rs.delivery.job(scene)
    png=cache/'f000001.png'
    png.write_bytes(rs.delivery._probe_png())
    assert rs.delivery.prepare(scene,cache,True)==1
    rs.progress.start(scene,1,cache)
    rs.progress.cancelled(scene)
    import subprocess,time
    pending=root/'retained'/'pending.mp4'
    pending.parent.mkdir()
    subprocess.check_call([rs.delivery.ffmpeg(),'-v','error','-f','lavfi','-i',
        'color=size=64x64:rate=30:duration=1','-f','lavfi','-i','sine=duration=1',
        '-c:v','libx264','-c:a','aac',str(pending)])
    payload=pending.read_bytes()
    uid=scene['rs_id']
    direct._retained[scene.session_uid]=dict(id=uid,frames=30,out=out,movie=pending,stamp=pending.stat())
    relocated=root/'new base'
    relocated.mkdir()
    other=relocated/'other.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(other),copy=True)
    assert rs.progress.summary(scene)[1]=='1/2 frames'
    bpy.ops.wm.save_as_mainfile(filepath=str(other),relative_remap=True)
    assert rs.progress.summary(scene) is None
    assert rs.progress.previous_folder(scene)==cache
    assert rs.delivery.output_path(scene)==relocated/'relative.mp4'
    assert Path(bpy.path.abspath(scene.render.filepath)).parent==relocated/cache.name
    class Layout:
        def __getattr__(self,key):
            return lambda *args,**kwargs:self
        def label(self,**kwargs):
            labels.append(kwargs.get('text'))
    opts=bpy.context.window_manager.rhythmscape
    ctx=SimpleNamespace(scene=scene,window_manager=bpy.context.window_manager,region=SimpleNamespace(width=4096))
    for lang,warning,frames in [('EN','Retry uses the original folder','Frame folder changed'),
                                ('SW','Jaribio litatumia folda ya awali','Folda ya fremu imebadilika')]:
        opts.ui_language=lang
        labels=[]
        rs.Panel.draw(SimpleNamespace(layout=Layout()),ctx)
        assert {warning,frames,str(root),str(cache)} <= set(labels),labels
        for flags in [dict(fresh=True),dict(separate=True)]:
            assert bpy.ops.rhythmscape.delivery(**flags)=={'CANCELLED'}
            assert scene['rs_id']==uid and direct.retained(scene) and rs.progress.previous_folder(scene)==cache
    peer=relocated/'relative.mp4'
    peer.write_bytes(b'keep')
    with patch.object(direct,'bpy',stub):
        direct.retry(scene,opts)
    deadline=time.monotonic()+15
    while direct.poll():
        assert time.monotonic()<deadline
        time.sleep(.02)
    assert out.read_bytes()==payload and peer.read_bytes()==b'keep'
    assert not direct.retained(scene) and not pending.exists()
    def retain_again():
        pending.parent.mkdir(exist_ok=True)
        pending.write_bytes(payload)
        direct._retained[scene.session_uid]=dict(id=uid,frames=30,out=out,movie=pending,stamp=pending.stat())
    retain_again()
    occupied=root/'relative-recovered-001.mp4'
    occupied.write_bytes(b'occupied')
    reserved=bpy.data.scenes.new('Reserved')
    reserved['rs_output']='//../relative-recovered-002.mp4'
    for lang,word in [('EN','numbered'),('SW','nambari')]:
        opts.ui_language=lang
        labels=[]
        rs.Panel.draw(SimpleNamespace(layout=Layout()),ctx)
        assert any(word in (label or '') for label in labels)
        try:direct.retry(scene,opts)
        except ValueError as exc:assert word in str(exc),exc
        else:raise AssertionError('Existing destination accepted')
        assert direct.retained(scene) and not direct.busy()
    second=bpy.data.scenes.new('Other recovery')
    second['rs_id']='other-job'
    second_movie=root/'other-pending.mp4'
    second_movie.write_bytes(payload)
    alias=root/'linked-output'
    alias.symlink_to(root,target_is_directory=True)
    second['rs_output']=str(alias/relocated.name/out.name)
    assert rs.delivery.shared_destination(scene)
    del second['rs_output']
    second_out=alias/'relative-recovered-003.mp4'
    direct._retained[second.session_uid]=dict(id=second['rs_id'],frames=30,out=second_out,
                                              movie=second_movie,stamp=second_movie.stat())
    with patch.object(direct,'bpy',stub):
        direct.retry(scene,opts,numbered=True)
    assert direct._job['out']==root/'relative-recovered-004.mp4'
    late=bpy.data.scenes.new('Late reservation')
    late['rs_output']=str(direct._job['out'])
    race=root/'relative-recovered-005.mp4'
    real_link=rs.delivery.os.link
    def competing_link(src,dst):
        if dst==race:
            dst.write_bytes(b'late writer')
        real_link(src,dst)
    deadline=time.monotonic()+15
    with patch.object(rs.delivery.os,'link',side_effect=competing_link):
        while direct.poll():
            assert time.monotonic()<deadline
            time.sleep(.02)
    recovered=root/'relative-recovered-006.mp4'
    assert not rs.delivery.export_warning(opts)
    assert opts.last_export==str(recovered)
    assert recovered.read_bytes()==payload and str(recovered) in opts.result
    assert race.read_bytes()==b'late writer' and not Path(late['rs_output']).exists()
    assert direct.retained(second) and second_movie.read_bytes()==payload and not second_out.exists()
    with patch.object(direct,'bpy',stub):
        direct.retry(second,opts)
    while direct.poll():
        assert time.monotonic()<deadline
        time.sleep(.02)
    assert second_out.read_bytes()==payload and not direct.retained(second)
    print('PASS concurrent reservations and atomic numbered retry collision')
    assert not (root/'relative-recovered-002.mp4').exists()
    assert occupied.read_bytes()==b'occupied' and out.read_bytes()==payload
    assert peer.read_bytes()==b'keep' and not direct.retained(scene)
    retain_again()
    for language,word in [('EN','permissions'),('SW','ruhusa')]:
        opts.ui_language=language
        with patch.object(direct,'bpy',stub):
            direct.retry(scene,opts,numbered=True)
        with patch.object(rs.delivery.os,'link',side_effect=PermissionError('denied')):
            deadline=time.monotonic()+15
            while direct.poll():
                assert time.monotonic()<deadline
                time.sleep(.02)
        assert opts.last_export==str(second_out)
        assert word in opts.result and str(pending) in opts.result,opts.result
        assert direct.retained(scene) and pending.read_bytes()==payload
    used={rs.delivery.destination_key(root/f'relative-recovered-{i:03}.mp4') for i in range(1,1001)}
    with patch.object(rs.delivery,'reserved_outputs',return_value=used):
        try:direct.retry(scene,opts,numbered=True)
        except ValueError as exc:assert 'Hakuna jina' in str(exc)
        else:raise AssertionError('Exhausted names accepted')
    with patch.object(direct,'bpy',stub):
        direct.retry(scene,opts,numbered=True)
    with patch.object(rs.delivery,'reserved_outputs',return_value=used):
        deadline=time.monotonic()+15
        while direct.poll():
            assert time.monotonic()<deadline
            time.sleep(.02)
    assert 'Hakuna jina' in opts.result and direct.retained(scene)
    assert pending.read_bytes()==payload and not direct.busy()
    print('PASS exhausted numbering and denied publication preserve recovery')
    snapshot={p:p.read_bytes() for p in root.rglob('*.mp4')}
    assert bpy.ops.rhythmscape.forget_recovery()=={'FINISHED'}
    assert not direct.retained(scene) and str(pending) in opts.result
    assert snapshot=={p:p.read_bytes() for p in root.rglob('*.mp4')}
    print('PASS occupied Save As numbered retry, relative scene reservation and dismissal')
    peer.unlink()
    print('PASS bilingual warnings and original-folder MP4 recovery after Save As')
    bpy.ops.wm.open_mainfile(filepath=str(other))
    scene=bpy.context.scene
    new_out,new_cache=rs.delivery.job(scene)
    assert new_out==relocated/'relative.mp4' and new_cache==relocated/cache.name
    assert rs.delivery.prepare(scene,new_cache,False)==2
    assert png.read_bytes()==rs.delivery._probe_png()
    print('PASS Save As cache isolation and Save Copy status retention')
rs.unregister()
assert direct.before_save not in bpy.app.handlers.save_pre
assert direct.after_save not in bpy.app.handlers.save_post
assert direct.after_save not in bpy.app.handlers.save_post_fail
