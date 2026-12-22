import bpy,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import progress as p
rs.register()
s=bpy.context.scene
s['rs_id']='test'
s.frame_end=6
s.render.resolution_x=s.render.resolution_y=64
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
editor=s.sequence_editor_create()
strips=editor.strips if hasattr(editor,'strips') else editor.sequences
strips.new_effect('test','COLOR',1,1,frame_end=7)
with tempfile.TemporaryDirectory() as folder:
    s.render.filepath=folder+'/f######'
    s.render.use_overwrite=False
    p.start(s,4)
    assert p.summary(s)[1]=='2/6 frames'
    p.written(s)
    p.written(s)
    assert p.summary(s)[1]=='3/6 frames' and 'ETA' in p.summary(s)[2]
    p.cancelled(s)
    assert 'Stopped' in p.summary(s)[2]
    p.start(s,6)
    bpy.ops.render.render(animation=True)
    print(p.summary(s))
    assert p.summary(s)[0]==1 and 'ended' in p.summary(s)[2]
    Path(folder,'f000003.png').unlink()
    p.start(s,1)
    bpy.ops.render.render(animation=True)
    assert p._state['written']=={3},p._state
rs.unregister()
assert p.written not in bpy.app.handlers.render_write
print('PASS')
