"""Check Analyze and Build against an actual capped intro and synthetic guides."""
import bpy, sys, json, subprocess, tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
rs.register()
ctx=bpy.context
o=ctx.window_manager.rhythmscape
o.size='720'
o.aspect='WIDE'
o.seconds=2
o.effects=False
o.crowd=0
o.world='FALLS'
reports=[]
op=SimpleNamespace(report=lambda level,msg: reports.append((level,msg)))
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    o.output=str(root/'out.mp4')
    o.song=str(root/'tone.wav')
    o.intro=str(root/'intro.mp4')
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=12',o.song],check=True)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=s=64x64:r=30:d=1',o.intro],check=True)
    grid=list(range(1,361,15))
    data=(360,120,grid,[.7]*361,[.5]*361,[.9]*len(grid))
    original=ctx.window.scene
    count=len(bpy.data.scenes)
    def run(action,expected):
        with patch.object(rs,'analyse',return_value=data):
            result=rs.run_build(op,ctx,action)
        assert result=={expected},(result,reports[-1])
        if action=='ANALYZE' or expected=='CANCELLED':
            assert len(bpy.data.scenes)==count and ctx.window.scene==original
        return reports[-1]
    assert rs.analyze_intro(o,360)==30
    o.lyrics=str(root/'mouth.json')
    for language in ('EN','SW'):
        o.ui_language=language
        for bad in ('missing','malformed','short'):
            if bad=='malformed':
                Path(o.lyrics).write_text('{"mouthCues":[{}]}')
            if bad=='short':
                data=(320,*data[1:])
            a=run('ANALYZE','CANCELLED')
            assert a==run('BUILD','CANCELLED')
            assert a[0]=={'ERROR'}
            data=(360,*data[1:])
        Path(o.lyrics).unlink()
    Path(o.lyrics).write_text(json.dumps(dict(mouthCues=[dict(start=0,end=.5,value='D')])))
    assert run('ANALYZE','FINISHED')[0]=={'WARNING'}
    assert '31' in o.result and 'mdomo' in o.result
    o.singing='OFF'
    o.mode='STORY'
    o.script_file=str(root/'story.lrc')
    Path(o.script_file).write_text('[00:00]rain\n[00:01]twende safari')
    Path(o.output).touch()
    assert run('ANALYZE','FINISHED')[0]=={'INFO'}
    assert 'Journey' in o.result and 'Rain' not in o.result
    Path(o.output).unlink()
    run('BUILD','FINISHED')
    assert json.loads(ctx.scene['storyboard'])['sections'][0][1]=='Journey'
    print('PASS intro timing, bilingual guide failures, analysis isolation and Story parity')
rs.unregister()
