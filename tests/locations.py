"""blender -b --factory-startup --python-exit-code 1 -P tests/locations.py"""
import json
import sys
import tempfile
from pathlib import Path
import bpy

sys.path.insert(0, str(Path.cwd()))
import rhythmscape as rs
rs.register()
from rhythmscape.locations import assemble, strips

master = bpy.context.scene
master.frame_end = master['rs_end'] = 10
master['rs_output'] = '/tmp/song.mp4'
master['rs_id'] = 'original'
master['storyboard'] = json.dumps({'shots': [[1,'Rain','Verse'],[4,'Love','Verse']]})
master.sequence_editor_create()
for scene in (master, bpy.data.scenes.new('Lake'), bpy.data.scenes.new('Town')):
    r = scene.render
    r.fps = 30
    r.resolution_x = r.resolution_y = 32
    r.resolution_percentage = 100
    r.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Standard'
    if scene == master:
        continue
    scene.frame_end = 8
    scene.camera = master.camera
    scene.collection.objects.link(master.camera)
    scene.world = bpy.data.worlds.new(scene.name)
    scene.world.use_nodes = True
    color = scene.world.node_tree.nodes['Background'].inputs[0]
    color.default_value = (1,0,0,1)
    if scene.name == 'Town':
        color.keyframe_insert('default_value',frame=3)
        color.default_value = (0,1,0,1)
        color.keyframe_insert('default_value',frame=4)
seq = strips(master)
import wave
with tempfile.TemporaryDirectory() as audio:
    path = str(Path(audio)/"beat.wav")
    with wave.open(path,"wb") as wav:
        wav.setparams((1,2,48000,0,"NONE",""))
        wav.writeframes(bytes(32000))
    sound = seq.new_sound("Song",path,1,1)
    sound.sound.pack()
seq.new_effect('Intro','COLOR',2,1,frame_end=3)
seq.new_scene('Concert',bpy.data.scenes['Lake'],2,3)
for cuts in ({2:'Town'}, {6:'missing'}, {11:'Town'}):
    try:
        assemble(master, cuts=cuts)
    except ValueError:
        continue
    raise AssertionError(cuts)
edit = assemble(master, {'Love':'Town'}, {8:'Lake'})
assert edit['rs_id'] != master['rs_id'] and edit['rs_output'] != master['rs_output']
assert len(seq)==3 and seq['Concert'].frame_final_end==11
assert len(strips(edit))==5
assert strips(edit)["Song"].sound == sound.sound and sound.sound.packed_file
assert strips(edit)["Song"].frame_final_start == 1
for s in strips(edit): print(s.name,s.channel,s.frame_start,s.frame_final_start,s.frame_final_end,getattr(s,"scene_input",""),flush=True)
o = bpy.context.window_manager.rhythmscape
o.destination, o.cut_frame, o.return_frame = 'Town', 6, 8
o.ui_language = 'SW'
assert bpy.ops.rhythmscape.change_location() == {'FINISHED'}
edit = bpy.context.scene
assert edit.render.filepath == edit['rs_output'] != master.render.filepath
assert len(strips(edit)) == 5
with tempfile.TemporaryDirectory() as folder:
    for frame, channel in [(5,0),(6,1),(7,1),(8,0)]:
        edit.frame_set(frame)
        edit.render.filepath = str(Path(folder)/'check.png')
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(edit.render.filepath, check_existing=False)
        pixel = image.pixels[:3]
        bpy.data.images.remove(image)
        assert pixel[channel] > .9 and pixel[1-channel] < .1, (frame,pixel)
    import subprocess
    edit['rs_output'] = str(Path(folder)/'locations.mp4')
    edit.frame_set(5)
    count = len(bpy.data.scenes)
    movie = rs.studio.preview(edit)
    assert len(bpy.data.scenes) == count and edit.frame_current == 5
    raw = subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),
        '-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
    assert len(raw)==18, raw
    assert [r>g for r,g in zip(raw[::3],raw[1::3])] == [True,False,False,True,True,True], raw
    print('PASS decoded location preview')
print('PASS location cuts and continuous animation')

rs.unregister()
