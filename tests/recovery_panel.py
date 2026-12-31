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
        if key==direct.ForgetRecovery.bl_idname: captions.append(kw["text"])
        return self
ctx=SimpleNamespace(window_manager=bpy.context.window_manager,scene=s,region=SimpleNamespace(width=600))
with tempfile.TemporaryDirectory() as folder:
    s['rs_output']=str(Path(folder)/'out.mp4')
    for lang in ('EN','SW'):
        o.ui_language=lang
        for incomplete in (True,False):
            direct._retained[s.session_uid]=dict(id=s['rs_id'],out=Path(s['rs_output']),incomplete=incomplete)
            seen,buttons,captions=[],[],[]
            rs.Panel.draw(SimpleNamespace(layout=Capture()),ctx)
            assert buttons.count(direct.Retry.bl_idname)==(0 if incomplete else 2),buttons
            assert direct.ForgetRecovery.bl_idname in buttons
            if incomplete:assert direct.render_warning(lang=='SW') in seen,seen
            sw=lang=='SW'
            label=(('Ondoa taarifa' if sw else 'Dismiss warning') if incomplete else
                   ('Ondoa chaguo' if sw else 'Dismiss recovery'))
            assert captions==[label]
            def cancel(operator,event,**dialog):
                assert dialog['confirm_text']==label
                phrase=(('Unda video tena' if sw else 'render again') if incomplete else
                        ('kujaribu tena' if sw else 'retry option'))
                assert phrase in dialog['message']
                return {'CANCELLED'}
            dialog_ctx=SimpleNamespace(scene=s,window_manager=SimpleNamespace(rhythmscape=o,invoke_confirm=cancel))
            assert direct.ForgetRecovery.invoke(None,dialog_ctx,None)=={'CANCELLED'}
            assert direct.retained(s)['incomplete']==incomplete
            print('PASS',lang,incomplete)
rs.unregister()
