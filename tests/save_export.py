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
