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
    base=Path(folder)/'original'
    base.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'locations.blend'))
    song=Path(folder)/'tone.wav'
    import wave
    import numpy as np
    signal=np.random.default_rng(21).integers(-6000,6000,4*48000,dtype='<i2')
    with wave.open(str(song),'wb') as audio_file:
        audio_file.setparams((1,2,48000,0,'NONE',''))
        audio_file.writeframes(signal.tobytes())
    scenes=[]
    for world,color in [('SAVANNA',(0,1,0,1)),('STAG',(1,0,0,1)),('CRATER',(0,0,1,1))]:
        opts.world=world
        opts.output='//'+world+'.mp4'
        master=rs.generate(bpy.context,opts,str(song),120,120,list(range(1,121,15)),[.8]*121,[.6]*121,[.7]*8)
        concert=locations.strips(master)['Live festival'].scene
        if world!='SAVANNA':scenes.append((master,concert))
        assert concert.render.engine=='BLENDER_EEVEE_NEXT'
        # Evaluate baked root and hoof curves together across two gait cycles.
        feet=[o for o in concert.objects if ' • Foot ' in o.name and o.parent and 'crossing' in o.parent.name]
        assert len(feet)==(8 if world=='STAG' else 12),world
        for foot in feet:
            animal=foot.parent
            def curve(node,axis):
                return node.animation_data.action.fcurves.find('location',index=axis)
            root_x=curve(animal,0)
            local_x,local_z=curve(foot,0),curve(foot,2)
            planted=[]
            previous=None
            for frame in range(1,101):
                height=local_z.evaluate(frame)*animal.scale.z
                assert height>=-1e-6
                x=root_x.evaluate(frame)+local_x.evaluate(frame)*animal.scale.x
                if height<1e-9:
                    if previous is not None:planted.append(abs(x-previous))
                    previous=x
                else:previous=None
            assert len(planted)>=45 and max(planted)<1e-5,(foot.name,len(planted),max(planted,default=0))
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
    from rhythmscape import director
    for lyric,expected in [('no more rain, safari','Journey'),('bila mvua, morning','Dawn'),
                           ('si huzuni bali upendo','Love'),('don’t dance','Verse'),
                           ('not only rain','Rain'),('hakuna mvua','Verse'),
                           ('no rain, then rain','Rain'),('not alone, pamoja','Unity')]:
        assert director.plan([(0,4,lyric)],0,120,beats,[])['theme']==expected,lyric
    for lyric,expected in [('msituni','Journey'),('mtoni','Journey'),('milimani','Journey'),
                           ('moyoni','Love'),('huzuni','Heartbreak'),('si mvuani, njiani','Journey'),
                           ("don't you cry, pamoja",'Unity'),('won’t you ever dance','Verse'),
                           ("I don't feel lonely, juani",'Dawn'),("don't you worry, dance",'Party')]:
        assert director.plan([(0,4,lyric)],0,120,beats,[])['theme']==expected,lyric
    for line,expected in [('rain and thunder, BUT NOW we walk','Journey'),
                          ('mvua na radi lakini sasa safarini','Journey'),
                          ('mvua ila sasa hakuna safari','Rain'),
                          ('rain and now no more rain, love','Love'),
                          ('storm and now silence','Rain'),
                          ('rain lakini sasa safari and now sunrise','Dawn'),
                          ('rain but nowhere','Rain'),('lakini sasa','Verse')]:
        assert director.line_theme(line)==expected,line
    repeated=Path(folder)/'repeated.lrc'
    repeated.write_text('[00:00.00][00:04.10]si mvuani, njiani\n[00:02.10]moyoni\n',encoding='utf8')
    repeat=director.plan(director.timed(repeated),0,180,list(range(1,181,15)),[])
    assert repeat['sections']==[(1,'Journey','Refrain'),(64,'Love','Verse'),(124,'Journey','Refrain')],repeat
    assert [shot[0] for shot in repeat['shots']]==[1,61,121],repeat
    for phrase,theme in [('stop dancing, dawn','Dawn'),("don't stop dancing",'Party'),
                         ('never quit walking','Journey'),('quit walking, dance','Party'),
                         ('acha kutembea, tucheze','Party'),('stop to dance','Party'),
                         ('stop on the road','Journey'),('stop crying, together','Unity')]:
        assert director.plan([(0,4,phrase)],0,120,beats,[])['theme']==theme,phrase
    repeated.write_text("[00:00.00][00:01.00][00:03.10]don't stop dancing\n",encoding='utf8')
    adjacent=director.plan(director.timed(repeated),0,150,list(range(1,151,15)),[])
    assert adjacent['sections']==[(f,'Party','Refrain') for f in (1,31,94)],adjacent
    assert [shot[0] for shot in adjacent['shots']]==[1,91],adjacent
    # A 45-frame break is shorter than the camera's minimum shot spacing.
    pause=director.plan([(0,1,'mvua'),(2.5,4,'safari')],0,120,beats,[])
    master['storyboard']=json.dumps(pause)
    assert locations.theme_schedule(master)=={'Rain':(1,[(1,31)]),'Instrumental':(1,[(31,76)]),'Journey':(1,[(76,121)])}
    for overrides,expected in [({},31),({31:a.name,41:b.name},41)]:
        edit=locations.assemble(master,themes={'Instrumental':b.name},cuts=overrides,follow=True)
        strips=locations.strips(edit)
        assert strips['Location 2'].scene==b and strips['Location 2'].frame_final_start==expected
        assert strips['Location 3'].scene==a and strips['Location 3'].frame_final_start==76
        bpy.data.scenes.remove(edit)
    # A nearby beat must not create an early close-up before the voice.
    for love,walk in [('love','walk'),('upendo','safari')]:
        for entry in (90,91):
            ending=director.plan([((entry-1)/30,4,love)],0,120,[1,86],[])
            assert [r[0] for r in ending['shots']]==([1,90] if entry==90 else [1]),ending
            master['storyboard']=json.dumps(ending)
            assert locations.theme_schedule(master)['Love'][1]==[(entry,121)]
            edit=locations.assemble(master,themes={'Love':b.name},cuts={entry:a.name,99:b.name},follow=True)
            assert locations.strips(edit)['Location 2'].frame_final_start==99
            bpy.data.scenes.remove(edit)
        for first,second in [(love,walk),(walk,love)]:
            rapid=director.plan([(1.5,2.2,first),(2.2,4,second)],0,120,beats,[])
            assert [r[0] for r in rapid['shots']]==[1,46,67],rapid
            travel=director.excursions(rapid,120)
            assert set(travel)==set(range(46,67) if first==walk else range(67,121))
            master['storyboard']=json.dumps(rapid)
            theme=rapid['shots'][-1][1]
            edit=locations.assemble(master,themes={theme:b.name},cuts={67:a.name,75:b.name},follow=True)
            assert locations.strips(edit)['Location 2'].frame_final_start==75
            bpy.data.scenes.remove(edit)
    tail=director.plan([(0,2.5,'rain')],0,120,beats,[])
    assert tail['location_sections'][-1]==(76,'Instrumental','Break')
    assert 'location_sections' not in director.plan([(0,2.5,'rain')],0,119,beats,[])
    guide=Path(folder)/'story.lrc'
    guide.write_text('[offset:+500]\n[00:00.50]mvua\n[00:02.61]no rain, safari\n')
    story=director.plan(director.timed(guide),0,120,beats,[])
    assert story['sections'][1][0]==64 and story['shots'][1][0]==61,story
    master['storyboard']=json.dumps(story)
    mapped=locations.assemble(master,themes={'Journey':b.name})
    cut=locations.strips(mapped)['Location 2']
    assert cut.scene==b and cut.frame_final_start==61
    bpy.data.scenes.remove(mapped)
    assert opts.location_theme=='MANUAL'
    story['shots'].append([91,'Rain','Verse'])
    master['storyboard']=json.dumps(story)
    previous=bpy.context.window.scene
    bpy.context.window.scene=master
    opts.destination=b.name
    opts.location_theme='Journey'
    assert locations.theme_preview(master)=={'Rain':(2,1),'Journey':(1,61)}
    class Preview:
        def prop_enum(self,opts,prop,key,text):buttons[key]=text
        def label(self,text,**kwargs):labels.append(text)
    for sw in (False,True):
        buttons,labels={},[]
        assert rs.draw_location_timing(Preview(),master,opts,sw)
        assert set(buttons)=={'MANUAL','Rain','Journey'}
        assert buttons['Rain']==('Mvua  (2)' if sw else 'Rain  (2)')
        assert any('61–90' in text for text in labels)
        assert any('1.00' in text for text in labels)
    # Trim 30 intro frames from timed lyrics. Two complete breaks remain.
    repeated=director.plan([(1,40/30,'rain'),(85/30,95/30,'safari'),(140/30,5,'rain')],30,120,beats,[])
    master['storyboard']=json.dumps(repeated)
    opts.location_theme='Instrumental'
    spans=locations.theme_schedule(master)['Instrumental'][1]
    assert spans==[(11,56),(66,111)],spans
    for frame,expected,sw in [(56,'B'*30+'R'*10+'B'*20,False),(111,'B'*30+'R'*10,True)]:
        master.frame_set(frame)
        labels=[]
        rs.draw_transition(Preview(),master,spans,sw)
        assert labels[0].startswith('Rudi 111 · 2/2' if sw else 'Return 56 · 1/2'),labels
        before=set(bpy.data.scenes)
        movie=locations.preview_transition(master,opts,sw)
        assert set(bpy.data.scenes)==before and master.frame_current==frame
        rgb=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
        colors=''.join('RGB'[pixel.index(max(pixel))] for pixel in zip(*[iter(rgb)]*3))
        assert colors==expected,colors
        decoded=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-ar','48000','-ac','1','-f','f32le','-']),dtype='<f4')
        assert rs.delivery.original_audio(master).packed_file.data==raw
        expected_samples=len(expected)*1600
        padding=len(decoded)-expected_samples
        print('Return preview',frame,len(expected),'frames, padding',padding,flush=True)
        assert 0<=padding<=1024,padding
        for sample in (42000,50000,expected_samples-6400):
            origin=(frame-31)*1600+sample
            reference=signal[origin:origin+4096].astype(float)
            lag=np.argmax(np.correlate(decoded[sample-2000:sample+6096],reference,'valid'))-2000
            assert abs(lag)<=2,(frame,sample,lag)
        movie.unlink()
    master.frame_set(1)
    opts.location_theme='Journey'
    master['storyboard']=json.dumps(story)
    source=locations.concert_strip(master)
    assert locations.manual_range(source,111,116)==(111,116)
    assert locations.manual_range(source,120,0)==(120,121)
    shifted=master.copy()
    shifted.frame_end=shifted['rs_end']=130
    del shifted['beat_frames']  # Exercise legacy scene timing with a ten-frame intro.
    locations.strips(shifted)['Live festival'].frame_start=11
    shifted['storyboard']=json.dumps({'shots':[[1,'Rain','Verse'],[21,'Rain','Verse'],
        [61,'Journey','Verse'],[91,'Rain','Verse']]})
    count,spans=locations.theme_schedule(shifted)['Rain']
    assert count==3 and spans==[(11,71),(101,131)],spans
    rs.draw_ranges(Preview(),spans,False)
    assert '90 frames · 3.00 seconds' in labels
    shifted.frame_set(1)
    assert locations.transition_bounds(shifted,spans)==(71,41,100)
    shifted.frame_set(86)
    assert locations.transition_bounds(shifted,spans)==(71,41,100)
    shifted.frame_set(87)
    assert locations.transition_bounds(shifted,spans)==(101,71,130)
    for sw in (False,True):
        rs.draw_transition(Preview(),shifted,[(12,131)],sw)
        assert ('Hakiki 1–60' if sw else 'Preview 1–60') in labels[-1]
    assert locations.nearest_switch(86,[101,71])==71
    checked=locations.assemble(shifted,themes={'Rain':b.name},follow=True)
    actual=sorted((x.frame_final_start,x.frame_final_end) for x in locations.strips(checked)
                  if x.type=='SCENE' and x.scene==b)
    assert actual==spans,actual
    bpy.data.scenes.remove(checked)
    shifted['storyboard']=json.dumps({'shots':[[1+i*10,'Rain' if i%2==0 else 'Journey','Verse']
                                               for i in range(12)]})
    bpy.context.window.scene=shifted
    opening=base/'intro.mp4'
    subprocess.check_call(['ffmpeg','-v','error','-f','lavfi','-i','color=lime:s=360x640:r=30',
                           '-frames:v','10',str(opening)])
    intro=locations.strips(shifted).new_movie('Opening flight',str(opening),2,1)
    assert intro.frame_final_end==11
    shifted.frame_set(21)
    def check_transition(expected,offline,slow=False,frame=21):
        notices=[]
        before=set(bpy.data.scenes)
        movie=locations.preview_transition(shifted,opts,sw=offline,notices=notices)
        assert set(bpy.data.scenes)==before and shifted.frame_current==frame
        assert bool(notices)==offline,notices
        if offline:assert 'fremu 11' in notices[-1] and 'intro.mp4' in notices[-1]
        if slow:assert len(notices)==2 and 'sekunde 10' in notices[0],notices
        rgb=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-vf','scale=1:1',
                                     '-pix_fmt','rgb24','-f','rawvideo','-'])
        colors=''.join('RGB'[pixel.index(max(pixel))] for pixel in zip(*[iter(rgb)]*3))
        assert colors==expected,colors
        audio=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-ar','8000',
                                       '-ac','1','-f','s16le','-'])
        assert len(audio)>=len(expected)*520 and all(any(audio[i:i+320]) for i in range(0,len(expected)*500,320))
        decoded=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),
            '-ar','48000','-ac','1','-f','f32le','-']),dtype='<f4')
        for sample in (12000,66000):
            origin=sample+1600*(10 if offline else max(0,frame-31))
            reference=signal[origin:origin+4096].astype(float)
            window=decoded[sample-2000:sample+6096]
            lag=int(np.argmax(np.correlate(window,reference,'valid')))-2000
            print('Measured preview lag',offline,sample,lag,flush=True)
            assert abs(lag)<=2,lag
        movie.unlink()
    check_transition('G'*10+'R'*10+'B'*10+'R'*10+'B'*10+'R'*10,False)
    original_story=shifted['storyboard']
    shifted['storyboard']=json.dumps(repeated)
    opts.location_theme='Instrumental'
    spans=locations.theme_schedule(shifted)['Instrumental'][1]
    assert spans==[(21,66),(76,121)]
    for sw in (False,True):
        labels=[]
        rs.draw_transition(Preview(),shifted,spans,sw)
        assert labels[0]==('Utangulizi 1–10 · Onyesho 11' if sw else 'Intro 1–10 · Concert starts 11')
    check_transition('G'*10+'R'*10+'B'*40,False)
    shifted.frame_set(66)
    labels=[]
    rs.draw_transition(Preview(),shifted,spans,False)
    assert len(labels)==1 and labels[0].startswith('Return 66')
    check_transition('B'*30+'R'*10+'B'*20,False,frame=66)
    shifted.frame_set(21)
    opts.location_theme='Journey'
    shifted['storyboard']=original_story
    opening.rename(base/'offline.mp4')
    from unittest.mock import patch
    slow_path=base/'offline.mp4'
    # A separate active strip spans the retained part of the transition.
    layer=locations.strips(shifted).new_movie('Slow layer',str(slow_path),4,11)
    layer.blend_type='ALPHA_OVER'
    layer.blend_alpha=0
    real_probe=rs.studio._movie_readable
    probes=[]
    def probe(path,frames):
        if path==slow_path:
            probes.append(path)
            return None
        return real_probe(path,frames)
    with patch.object(rs.studio,'_movie_readable',side_effect=probe):
        check_transition('R'*10+'B'*10+'R'*10+'B'*10+'R'*10,True,slow=True)
        assert probes==[slow_path],probes
        rs.studio.check_movies(shifted,start=11,notices=[])
        assert probes==[slow_path,slow_path]
    locations.strips(shifted).remove(layer)
    try:rs.studio.check_movies(shifted)
    except ValueError as exc:assert 'Restore' in str(exc)
    else:raise AssertionError('Full export must still require the opening')
    original=base/'offline.mp4'
    opening.write_bytes(original.read_bytes()[:32])
    check_transition('R'*10+'B'*10+'R'*10+'B'*10+'R'*10,True)
    overlay=base/'overlay.mp4'
    overlay.write_bytes(original.read_bytes())
    extra=locations.strips(shifted).new_movie('Overlay',str(overlay),4,1)
    overlay.unlink()
    before=set(bpy.data.scenes)
    for sw in (False,True):
        notices=[]
        try:locations.preview_transition(shifted,opts,sw,notices)
        except ValueError as exc:
            assert 'overlay.mp4' in str(exc) and ('Rejesha' if sw else 'Restore') in str(exc),exc
        else:raise AssertionError('Opening fallback hid a missing overlay')
        assert not notices and set(bpy.data.scenes)==before
    group=locations.strips(shifted).new_meta('Overlay group',5,1)
    extra.move_to_meta(group)
    outer=locations.strips(shifted).new_meta('Outer group',6,1)
    group.move_to_meta(outer)
    def expected_missing(filename):
        try:rs.studio.check_movies(shifted)
        except ValueError as exc:assert filename in str(exc),exc
        else:raise AssertionError('Expected missing movie')
    expected_missing('overlay.mp4')
    for item in (extra,group,outer,group.channels[extra.channel],
                 outer.channels[group.channel],shifted.sequence_editor.channels[outer.channel]):
        item.mute=True
        expected_missing('intro.mp4')
        item.mute=False
        expected_missing('overlay.mp4')
    rs.studio.check_movies(shifted,start=11)
    locations.strips(shifted).remove(outer)
    print('PASS nested overlay, parent mute, channel mute and exclusive range end')
    original.replace(opening)
    rs.studio.check_movies(shifted)
    print('PASS decoded intro across location cuts, warned preview fallback and strict export')
    shifted.frame_set(1)
    for backwards,expected in [(False,21),(False,41),(False,61),(False,81),(False,101),
                               (False,121),(False,21),(True,121)]:
        assert bpy.ops.rhythmscape.jump_location(previous=backwards)=={'FINISHED'}
        assert shifted.frame_current==expected
    for sw in (False,True):
        labels.clear()
        rs.draw_ranges(Preview(),locations.theme_schedule(shifted)['Journey'][1],sw,121)
        assert len(labels)==6 and '3–6' in labels[1] and '121–130' in labels[-1]
    shifted.frame_set(124)
    bpy.ops.rhythmscape.jump_location(previous=True)
    assert shifted.frame_current==121
    bpy.context.window.scene=master
    bpy.data.scenes.remove(shifted)
    print('PASS location ranges match merged strips with intro and final frame')
    for invalid in ('{',json.dumps({'shots':[[1,'Rain','Verse']]})):
        master['storyboard']=invalid
        buttons.clear()
        assert not rs.draw_location_timing(Preview(),master,opts,False)
        assert list(buttons)==['MANUAL']
    master['storyboard']=json.dumps(story)
    from unittest.mock import patch
    master.frame_set(89)
    before=set(bpy.data.scenes)
    def fail_preview(scene,sw,*,notices,around,concert_start):
        assert scene!=master and scene.frame_current==91 and around
        raise RuntimeError('test interruption')
    with patch.object(rs.studio,'preview',side_effect=fail_preview):
        try:locations.preview_transition(master,opts)
        except RuntimeError as exc:assert str(exc)=='test interruption'
        else:raise AssertionError('Missing interruption')
    assert set(bpy.data.scenes)==before and master.frame_current==89
    import os, errno
    from types import SimpleNamespace
    from unittest.mock import Mock
    movie=locations.preview_transition(master,opts)
    opts.last_preview=str(movie)
    prior=movie.read_bytes()
    link=os.link
    lstat=Path.lstat
    ctx=SimpleNamespace(scene=master,window_manager=bpy.context.window_manager)
    for language,word in [('EN','Reconnect'),('SW','Unganisha')]:
        opts.ui_language=language
        published=[]
        def save(src,dst,*args,**kwargs):
            if '-preview-' in Path(dst).name and str(dst).endswith('.mp4'):
                if language=='EN':
                    raise OSError(errno.EIO,'offline')
                published.append(Path(dst))
            return link(src,dst,*args,**kwargs)
        def inspect_target(path):
            if path in published:
                raise OSError(errno.ENODEV,'offline')
            return lstat(path)
        op=Mock(location_switch=True)
        with patch.object(os,'link',save),patch.object(Path,'lstat',inspect_target):
            assert rs.studio.Preview.execute(op,ctx)=={'CANCELLED'}
        assert word in opts.result,opts.result
        assert opts.last_preview==str(movie) and movie.read_bytes()==prior
        assert set(bpy.data.scenes)==before and master.frame_current==89
        if language=='SW':
            assert len(published)==1 and published[0].stat().st_size
    opts.ui_language='EN'
    assert bpy.ops.rhythmscape.change_location()=={'FINISHED'}
    mapped=bpy.context.window.scene
    assert mapped!=master and locations.strips(mapped)['Location 2'].scene==b
    bpy.context.window.scene=previous
    opts.location_theme='MANUAL'
    assert locations.strips(mapped)['Location 3'].frame_final_start==91
    bpy.data.scenes.remove(mapped)
    bpy.context.window.scene=master
    opts.cut_frame=111
    opts.return_frame=116
    opts.ui_language='EN'
    master.frame_set(110)
    assert locations.transition_bounds(master,[(111,116)])==(111,81,120)
    before=set(bpy.data.scenes)
    assert bpy.ops.rhythmscape.preview(location_switch=True)=={'FINISHED'}
    assert set(bpy.data.scenes)==before and bpy.context.scene==master and master.frame_current==110
    draft=Path(opts.result.split('Saved ',1)[1])
    rgb=subprocess.check_output(['ffmpeg','-v','error','-i',str(draft),'-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
    colors=''.join('R' if r>b+40 else 'B' if b>r+40 else '?' for r,g,b in zip(*[iter(rgb)]*3))
    assert colors=='R'*30+'B'*5+'R'*5,colors
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(draft),'-ar','8000','-ac','1','-f','s16le','-'])
    assert len(pcm)>=21000 and all(any(pcm[i:i+320]) for i in range(0,20800,320))
    draft.unlink()
    bpy.context.window.scene=previous
    print('PASS temporary transition preview, audio and cleanup on success and failure')
    for line in ('rain and thunder but now we walk','mvua na radi lakini sasa safarini'):
        switch=director.plan([(0,2.1,'rain'),(2.1,4,line)],0,120,beats,[])
        assert switch['sections'][1][:2]==(64,'Journey')
        assert switch['shots'][1][:2]==(61,'Journey')
        master['storyboard']=json.dumps(switch)
        for overrides,frame in [({},61),({61:a.name,71:b.name},71)]:
            edit=locations.assemble(master,themes={'Journey':b.name},cuts=overrides,follow=True)
            scene_cut=locations.strips(edit)['Location 2']
            assert scene_cut.scene==b and scene_cut.frame_final_start==frame
            bpy.data.scenes.remove(edit)
    master['storyboard']=json.dumps(story)
    manual=locations.assemble(master,themes={'Journey':b.name},cuts={61:a.name,71:b.name},follow=True)
    assert locations.strips(manual)['Location 2'].frame_final_start==71
    bpy.data.scenes.remove(manual)
    count=len(bpy.data.scenes)
    for sw in (False,True):
        for args,word in [({'cuts':{True:b.name}},'fremu' if sw else 'integer'),
                          ({'themes':{'Hope':b.name},'follow':True},'mada' if sw else 'theme'),
                          ({'cuts':{121:b.name}},'fremu' if sw else 'integer')]:
            try:locations.assemble(master,sw=sw,**args)
            except ValueError as exc:assert word in str(exc),exc
            else:raise AssertionError(args)
    assert len(bpy.data.scenes)==count
    del master['storyboard']
    print('PASS shifted lyrics, exact action timing and beat-aligned location change')
    count=len(bpy.data.scenes)
    for payload,offset,grid in [(raw+b'x',0,beats),(raw,1,beats),(raw,0,beats[:-1])]:
        b['rs_sync']=locations.sync_key(payload,offset,grid)
        for sw in (True,False):
            try:locations.assemble(master,cuts=cuts,sw=sw)
            except ValueError as exc:assert ('Tumia' if sw else 'Rebuild') in str(exc)
            else:raise AssertionError('Accepted incompatible timeline')
        assert len(bpy.data.scenes)==count
    track=locations.strips(master)['Original music']
    saved=track.sound
    replacement=Path(folder)/'replacement.wav'
    replacement.write_bytes(raw+b'changed!')
    track.sound=bpy.data.sounds.load(str(replacement))
    track.sound.pack()
    for sw in (True,False):
        try:locations.assemble(master,cuts=cuts,sw=sw)
        except ValueError as exc:assert ('sauti' if sw else 'packed soundtrack') in str(exc),exc
        else:raise AssertionError('Replaced soundtrack accepted')
    assert len(bpy.data.scenes)==count
    track.sound=saved
    del b['rs_sync']
    legacy=locations.assemble(master,cuts=cuts)
    bpy.data.scenes.remove(legacy)
    b['rs_sync']=key
    print('PASS timing, intro and song rejection, legacy compatibility')
    for target in (a,master):
        target.timeline_markers.new('Action • Rain',frame=112)
        target.timeline_markers.new('Action • Dawn',frame=116)
    master.timeline_markers.new('Manual note',frame=112)
    for frame in (110,111,114,116):
        b.timeline_markers.new('Action • Love',frame=frame)
    edit=locations.assemble(master,cuts=cuts)
    def markers(scene):
        return {(m.frame,m.name) for m in scene.timeline_markers}
    assert (112,'Action • Rain') in markers(master)
    assert (112,'Action • Rain') not in markers(edit)
    assert {(112,'Manual note'),(116,'Action • Dawn')} <= markers(edit)
    assert {f for f,n in markers(edit) if n=='Action • Love'}=={111,114}
    edit.frame_set(111)
    assert rs.studio.next_cue(edit)==114
    edit.frame_set(116)
    assert rs.studio.next_cue(edit,previous=True)==114
    # An intro shifts local concert cues on the master timeline.
    shifted=bpy.data.scenes.new('Offset')
    shifted.timeline_markers.new('Action • Rain',frame=122)
    locations._replace_actions(shifted,a,b,11,121,126)
    assert (122,'Action • Rain') not in markers(shifted)
    assert (124,'Action • Love') in markers(shifted)
    bpy.data.scenes.remove(shifted)
    print('PASS location-specific action cues, return, annotations and intro offset')
    assert edit['rs_id']!=master['rs_id']
    originals=[(m.name,m['rs_id'],m['rs_output'],c.name) for m,c in scenes]
    bpy.context.window.scene=bpy.data.scenes.new('Unrelated scene')
    edit_name=edit.name
    expected=(edit['rs_id'],edit['rs_output'],markers(edit))
    assert edit['rs_output'].startswith('//STAG-locations-')
    project=str(base/'locations.blend')
    bpy.ops.wm.save_as_mainfile(filepath=project)
    song.unlink()
    moved=base.rename(Path(folder)/'moved project')
    bpy.ops.wm.open_mainfile(filepath=str(moved/'locations.blend'))
    for name,job,output,concert in originals:
        restored=bpy.data.scenes[name]
        assert restored.use_fake_user
        assert output.startswith('//') and rs.delivery.output_path(restored).parent==moved
        assert (restored['rs_id'],restored['rs_output'])==(job,output)
        assert rs.delivery.original_audio(restored).packed_file.data==raw
        linked=locations.strips(restored)['Live festival'].scene
        assert linked.name==concert and linked['rs_sync']==key and linked.camera
    rebuilt=locations.assemble(bpy.data.scenes[originals[0][0]],cuts=cuts)
    assert rebuilt['rs_id']!=expected[0] and markers(rebuilt)==expected[2]
    bpy.data.scenes.remove(rebuilt)
    print('PASS inactive masters, linked concerts and fresh edit after reload')
    edit=bpy.data.scenes[edit_name]
    assert edit.use_fake_user
    assert expected==(edit['rs_id'],edit['rs_output'],markers(edit))
    assert rs.delivery.original_audio(edit).packed_file.data==raw
    edit.frame_set(111)
    assert rs.studio.next_cue(edit)==114
    edit.frame_set(116)
    assert rs.studio.next_cue(edit,previous=True)==114
    print('PASS reload without source WAV, packed audio and cue navigation')
    edit.frame_set(106)
    movie=rs.studio.preview(edit)
    assert movie.parent==moved and not base.exists()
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
    print('PASS portrait cuts, return and continuous test signal')
rs.unregister()
