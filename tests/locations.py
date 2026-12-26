"""Exercise generated masters with distinct diagnostic colors for each camera cut."""
import bpy, sys, tempfile, subprocess, json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import locations
rs.register()
opts=bpy.context.window_manager.rhythmscape
opts.aspect='TALL'
opts.size='360'
opts.crowd=0
opts.effects=False
with tempfile.TemporaryDirectory() as folder:
    song=Path(folder)/'tone.wav'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=4',str(song)])
    scenes=[]
    for world,color in [('STAG',(1,0,0,1)),('CRATER',(0,0,1,1))]:
        opts.world=world
        opts.output=str(Path(folder)/(world+'.mp4'))
        master=rs.generate(bpy.context,opts,str(song),120,120,list(range(1,121,15)),[.8]*121,[.6]*121,[.7]*8)
        concert=locations.strips(master)['Live festival'].scene
        scenes.append((master,concert))
        assert concert.render.engine=='BLENDER_EEVEE_NEXT'
        # CPU-only cut test. Keep the generated camera and timing.
        concert.render.engine='CYCLES'
        concert.cycles.samples=1
        concert.cycles.use_denoising=False
        for obj in concert.objects:
            if obj.type!='CAMERA':obj.hide_render=True
        concert.world.use_nodes=False
        concert.world.color=color[:3]
    (master,a),(_,b)=scenes
    cuts={111:b.name,116:a.name}
    key=a['rs_sync']
    assert key==b['rs_sync']
    raw=song.read_bytes()
    beats=list(range(1,121,15))
    assert key==locations.sync_key(raw,0,beats)
    count=len(bpy.data.scenes)
    for payload,offset,grid in [(raw+b'x',0,beats),(raw,1,beats),(raw,0,beats[:-1])]:
        b['rs_sync']=locations.sync_key(payload,offset,grid)
        for sw in (True,False):
            try:locations.assemble(master,cuts=cuts,sw=sw)
            except ValueError as exc:assert ('Tumia' if sw else 'Rebuild') in str(exc)
            else:raise AssertionError('Accepted incompatible timeline')
        assert len(bpy.data.scenes)==count
    del b['rs_sync']
    legacy=locations.assemble(master,cuts=cuts)
    bpy.data.scenes.remove(legacy)
    b['rs_sync']=key
    print('PASS timing, intro and song rejection, legacy compatibility')
    edit=locations.assemble(master,cuts=cuts)
    assert edit['rs_id']!=master['rs_id']
    edit.frame_set(106)
    movie=rs.studio.preview(edit)
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)]))
    v,s=data['streams']
    assert (v['width'],v['height'],v['nb_frames'],s['codec_name'])==(360,640,'15','aac')
    def decode(*options):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),*options,'-'])
    rgb=decode('-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo')
    colors=''.join('R' if r>b+40 else 'B' if b>r+40 else '?' for r,g,b in zip(*[iter(rgb)]*3))
    assert colors=='RRRRRBBBBBRRRRR',colors
    audio=decode('-ar','8000','-ac','1','-f','s16le')
    assert len(audio)>=7900 and all(any(audio[i:i+320]) for i in range(0,7680,320))
    print('PASS portrait cuts, return and continuous test tone')
rs.unregister()
