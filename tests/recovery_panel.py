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
        if kw.get('text') in ('Assemble MP4 copy','Unganisha nakala ya MP4','Resume frames for copy','Endelea na fremu za nakala'):
            assert key==rs.delivery.Delivery.bl_idname
            copies.append(SimpleNamespace(text=kw['text']))
            return copies[-1]
        if key==direct.ForgetRecovery.bl_idname: captions.append(kw["text"])
        return self
ctx=SimpleNamespace(window_manager=bpy.context.window_manager,scene=s,region=SimpleNamespace(width=600))
with tempfile.TemporaryDirectory() as folder:
    s['rs_output']=str(Path(folder)/'out.mp4')
    for lang in ('EN','SW'):
        o.ui_language=lang
        for incomplete in (True,False):
            movie=Path(folder)/'pending.mp4'
            movie.write_bytes(b'keep')
            prior=dict(id=s['rs_id'],out=Path(folder)/'out-recovered-001.mp4',movie=Path(folder)/'older.mp4')
            direct._retained[s.session_uid]=dict(id=s['rs_id'],out=Path(s['rs_output']),incomplete=incomplete,
                                                 movie=movie,previous=prior)
            assert next(direct._numbered_outputs(Path(s['rs_output']))).name=='out-recovered-002.mp4'
            seen,buttons,captions,copies=[],[],[],[]
            rs.Panel.draw(SimpleNamespace(layout=Capture()),ctx)
            assert not copies
            output=Path(s['rs_output'])
            output.write_bytes(b'existing')
            rs.Panel.draw(SimpleNamespace(layout=Capture()),ctx)
            output.unlink()
            resume,copy=copies
            assert resume.numbered and not getattr(resume,'finish',False)
            assert resume.text==('Endelea na fremu za nakala' if lang=='SW' else 'Resume frames for copy')
            assert copy.finish and copy.numbered
            assert copy.text==('Unganisha nakala ya MP4' if lang=='SW' else 'Assemble MP4 copy')
            seen,buttons,captions,copies=[],[],[],[]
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
            assert ('Video 2 · Mpya kwanza' if sw else '2 renders · Newest first') in seen
            assert bpy.ops.rhythmscape.forget_recovery()=={'FINISHED'}
            assert direct.retained(s) is prior and movie.read_bytes()==b'keep'
            assert str(movie) in o.result
            if not incomplete:
                assert ('Chaguo limeondolewa' if sw else 'Recovery dismissed') in o.result
            print('PASS',lang,incomplete)
rs.unregister()
