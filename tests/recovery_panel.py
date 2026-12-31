"""Check recovery actions in both languages using a headless Blender layout."""
import bpy, sys, tempfile
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import direct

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

class Capture(Layout):
    def operator(self,key,**kw):
        buttons.append(key)
        return self
ctx=SimpleNamespace(window_manager=bpy.context.window_manager,scene=s,region=SimpleNamespace(width=600))
with tempfile.TemporaryDirectory() as folder:
    s['rs_output']=str(Path(folder)/'out.mp4')
    for lang in ('EN','SW'):
        o.ui_language=lang
        for incomplete in (True,False):
            direct._retained[s.session_uid]=dict(id=s['rs_id'],out=Path(s['rs_output']),incomplete=incomplete)
            seen,buttons=[],[]
            rs.Panel.draw(SimpleNamespace(layout=Capture()),ctx)
            assert buttons.count(direct.Retry.bl_idname)==(0 if incomplete else 2),buttons
            assert direct.ForgetRecovery.bl_idname in buttons
            if incomplete:assert direct.render_warning(lang=='SW') in seen,seen
            print('PASS',lang,incomplete)
rs.unregister()
