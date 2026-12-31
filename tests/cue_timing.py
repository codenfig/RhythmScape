"""Check full-song versus trimmed cues with synthetic audio and timed guides."""
import json, sys, tempfile, wave
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from rhythmscape.singing import cues

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    audio=root/'guide.wav'
    lrc=root/'guide.lrc'
    lrc.write_text('[00:01.00]<00:01.00>a<00:01.50>u<00:02.00>\n',encoding='utf8')
    mouth=root/'mouth.json'
    mouth.write_text(json.dumps({'mouthCues':[
        dict(start=1,end=1.5,value='D'),dict(start=1.5,end=2,value='F')]}))
    for length in (86,90,94):
        samples=np.zeros(400*length,dtype='<i2')
        samples[30*400+200]=30000
        with wave.open(str(audio),'wb') as file:
            file.setparams((1,2,12000,0,'NONE',''))
            file.writeframes(samples.tobytes())
        for guide in (None,lrc,mouth):
            full=np.asarray(cues(str(audio),guide,90,0))
            trimmed=np.asarray(cues(str(audio),guide,90,30))
            assert full.shape==(2,90) and trimmed.shape==(2,60)
            assert np.allclose(full[:,30:],trimmed)
            if guide is None:
                assert full[0].argmax()==30, full[0].argmax()
            else:
                assert trimmed[0,0]>.2 and trimmed[1,18]>.8
                assert not trimmed[:,32:].any()
    for consonant in 'bmp':
        lrc.write_text('[00:00]a'+consonant+'u',encoding='utf8')
        sample=np.asarray(cues(str(audio),lrc,90,0))
        assert sample[0,5]>0 and sample[0,14]>0 and not sample[:,7:14].any(),sample[:,:21]
    print('PASS audio center, short and long guides, LRC and Rhubarb offsets')

from rhythmscape import singing, director
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'guide.lrc'
    path.write_text('[ar:Example]\n[00:00][00:01]Twende\n[00:02]<00:02.1>a',encoding='utf-8-sig')
    assert director.timed(path)==[(0,None,'Twende'),(1,None,'Twende'),(2,None,'a')]
    assert singing.timed(path,90)[0].any()
    def reject(fn, text):
        try:fn()
        except ValueError as exc:assert text in str(exc), exc
        else:raise AssertionError('Invalid guide accepted')
    for sw in (False,True):
        for bad in ('[00:60]', '[00:03>', '<01:xx>', '[-1:10]', '[00:00'):
            path.write_text('[00:00]a\n'+bad+'b')
            for fn in (lambda:director.timed(path,sw), lambda:singing.timed(path,90,sw)):
                reject(fn,'mstari 2' if sw else 'line 2')
        path.write_bytes(b'\xff')
        reject(lambda:director.timed(path,sw),'UTF-8')
        path=Path(folder)/'guide.json'
        def check():
            return cues(None,path,90,0,sw=sw)
        path.write_text('{\n "mouthCues": ]')
        reject(check,'mstari 2' if sw else 'line 2')
        for obj in ([],None,{},dict(mouthCues='bad')):
            path.write_text(json.dumps(obj))
            reject(check,'orodha' if sw else 'array')
        good=dict(start=0,end=1,value='D')
        for bad in (None,{},good,dict(start=True,end=2,value='F'),
                    dict(start=1,end=2,value=[]),dict(start=1,end='inf',value='X')):
            path.write_text(json.dumps(dict(mouthCues=[good,bad])))
            reject(check,'namba 2' if sw else 'entry 2')
    print('PASS bilingual guide diagnostics, BOM, metadata, repeated and enhanced timestamps')

from rhythmscape import director
from types import SimpleNamespace
from unittest.mock import patch

def read_story(payload, lang):
    def run(args, **kwargs):
        folder=Path(args[args.index('--output_dir')+1])
        if payload is not None:
            (folder/'guide.json').write_bytes(payload)
        return SimpleNamespace(returncode=0)
    opts=SimpleNamespace(script_file='', lyrics='', vocals='', language='auto', ui_language=lang)
    with patch.object(director,'whisper_path',return_value='whisper'), patch.object(director.subprocess,'run',run):
        return director.source(opts,'guide.wav')

valid=dict(start=0,end=12,text='mvua')
def encode(*items):
    return json.dumps(dict(segments=items)).encode()

for lang, messages in [('EN',('Cannot read','no usable','segment 2')),
                       ('SW',('kusoma','vipande','namba 2'))]:
    cases=[(raw,0) for raw in (None,b'{',b'\xff')]
    cases.extend((raw,1) for raw in (b'null',b'{}',encode(),b'{"segments":true}'))
    cases.extend((encode(valid,item),2) for item in [
        None,{},dict(valid,text=' '),dict(valid,text=3),dict(valid,start=-1),
        dict(valid,start=True),dict(valid,end=0),dict(valid,end='5'),
        dict(valid,end=float('nan')),dict(valid,end=float('inf')),dict(valid,end=1e308)])
    for payload,index in cases:
        try:read_story(payload,lang)
        except ValueError as exc:assert messages[index] in str(exc) and 'LRC' in str(exc),exc
        else:raise AssertionError('Invalid transcript accepted')
    rows=read_story(b'\xef\xbb\xbf'+encode(valid),lang)
    story=director.plan(rows,30,420,[],[])
    assert story['sections']==[(1,'Rain','Verse'),(331,'Instrumental','Break')],story
    assert director.plan([(0,None,'mvua')],0,420,[],[])['sections'][-1][0]==241
print('PASS bilingual Whisper validation and final segment duration')

with tempfile.TemporaryDirectory() as folder:
    lyric=Path(folder)/'duplicate.lrc'
    lyric.write_text('[00:00]u\n[00:00.01]a\n[00:00]\n[00:01]mvua\n[00:01]\n')
    jaw,lips=singing.timed(lyric,90)
    assert jaw[1]==1 and lips[1]==0
    assert director.plan(director.timed(lyric),0,90,[],[])['theme']=='Rain'
    overlap=director.plan([(0,4,'mvua'),(1,3,'love')],0,180,[],[])
    assert overlap['sections'][1][0]==31 and overlap['sections'][-1][0]==91
    mouth=Path(folder)/'trim.json'
    for sw in (False,True):
        hint='sehemu iliyochaguliwa' if sw else 'selected clip'
        for start,stop in [(0,1),(3,4)]:
            lyric.write_text(f'[00:0{start}]a')
            mouth.write_text(json.dumps(dict(mouthCues=[dict(start=start,end=stop,value='D')])))
            if start==0:
                assert not np.asarray(cues(None,mouth,90,30,sw)).any()
                assert not singing.timed(lyric,90,sw)[0][31:].any()
            else:
                reject(lambda:singing.timed(lyric,90,sw),hint)
                reject(lambda:cues(None,mouth,90,30,sw),hint)
            reject(lambda:director.plan([(start,stop,'a')],30,60,[],[],sw),hint)
    mouth.write_text(json.dumps(dict(mouthCues=[dict(start=0,end=1.1,value='D')])))
    assert cues(None,mouth,90,30)[0][0]>.9
print('PASS duplicate LRC frames, overlapping Story segments and trimmed guide boundaries')

with tempfile.TemporaryDirectory() as folder:
    guide=Path(folder)/'repeat.lrc'
    guide.write_text('[00:00][00:02]<00:00.20>a<00:00.50>u<00:01.00>\n')
    rows=director.timed(guide)
    assert rows==[(0,1,'au'),(2,3,'au')],rows
    assert director.plan(rows,60,120,[],[])['sections'][-1]==(31,'Instrumental','Break')
    raw=np.asarray(singing.timed(guide,120))
    assert np.array_equal(raw[:,1:61],raw[:,61:])
    assert raw[0,67]==1 and raw[1,76]>.9 and not raw[:,91:].any()
    audio=Path(folder)/'silence.wav'
    with wave.open(str(audio),'wb') as out:
        out.setparams((1,2,12000,0,'NONE',''))
        out.writeframes(bytes(96000))
    full=np.asarray(cues(str(audio),guide,120,0))
    trimmed=np.asarray(cues(str(audio),guide,120,69))
    assert np.allclose(full[:,69:],trimmed) and trimmed[1,10]>.9
    guide.write_text('[00:00][00:02]a<00:00.50>u<00:01.00>\n')
    jaw,lips=singing.timed(guide,120)
    assert jaw[61]==1 and lips[76]>.9 and not jaw[91:].any()
print('PASS repeated enhanced LRC, explicit stops, delayed first words and mid-word trims')

with tempfile.TemporaryDirectory() as folder:
    guide=Path(folder)/'offset.lrc'
    phrase='[00:01][00:03]<00:01>a<00:01.50>u<00:02>\n'
    for value,shift in [('+500',-15),('-500',15),('0',0)]:
        guide.write_text(phrase+f'[OFFSET:{value}]\n')
        jaw,lips=singing.timed(guide,150)
        rows=director.timed(guide)
        for index,frame in enumerate((31+shift,91+shift)):
            assert rows[index][:2]==((frame-1)/30,(frame+29)/30)
            assert jaw[frame]==1 and lips[frame+15]>.9 and not jaw[frame+30]
    guide.write_text('[offset:+1250]\n'+phrase)
    jaw,lips=singing.timed(guide,150)
    assert jaw[1]==1 and lips[12]>.9 and not jaw[-1] and not jaw[0]
    assert director.plan(director.timed(guide),0,150,[],[])['sections'][0][0]==1
    for sw in (False,True):
        for bad in ('[offset:abc]', '[offset:1.2]', '[00:01]<00:02>a<00:01>u'):
            guide.write_text(phrase+bad)
            for fn in (lambda:director.timed(guide,sw),lambda:singing.timed(guide,150,sw)):
                reject(fn,'mstari 2' if sw else 'line 2')
print('PASS signed global offsets, pre-roll clipping and bilingual reversed word errors')

with tempfile.TemporaryDirectory() as folder:
    guide=Path(folder)/'fractional.lrc'
    guide.write_text('[00:00.014][00:02.020]<00:00.020>a<00:00.53>u<00:00.63>\n')
    jaw,lips=singing.timed(guide,150)
    # The repeated word begins at 2.026 s and ends at 2.636 s.
    assert jaw[62]==1 and lips[77]==.93 and not jaw[80]
    plan=director.plan(director.timed(guide),0,150,[],[])
    assert plan['sections'][-1]==(80,'Instrumental','Break'),plan
    assert singing.lyric_tick(.05+.1)==singing.lyric_tick(.15)==4
print('PASS single rounding for fractional repeats and decimal half-frame ties')

with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'closures.json'
    for shape in ('A','X',None):
        rows=[dict(start=0,end=.3,value='F'),dict(start=10/30,end=.8,value='D')]
        if shape:
            rows.insert(1,dict(start=.3,end=10/30,value=shape))
        path.write_text(json.dumps(dict(mouthCues=rows)))
        full=np.asarray(cues(None,path,30,0))
        assert np.allclose(full[:,9],(0,.1 if shape=='A' else 0)),(shape,full[:,9])
        assert full[1,8]>.7 and full[0,10]>.7 and not full[:,24:].any()
        for offset in (8,9,10,24):
            assert np.array_equal(full[:,offset:],np.asarray(cues(None,path,30,offset)))
    path.write_text(json.dumps(dict(mouthCues=[dict(start=0,end=4.15,value='D')])))
    assert np.array_equal(np.flatnonzero(cues(None,path,130,0)[0]),np.arange(124))
    print('PASS single-frame Rhubarb closures, gaps, trim equivalence and half-frame timing')

with tempfile.TemporaryDirectory() as folder:
    guide=Path(folder)/'trail.lrc'
    guide.write_text('[00:00.00][00:04.00]Adventure msituni together walk<00:02.40>\n',encoding='utf8')
    for sw in (False,True):
        story=director.plan(director.timed(guide,sw),0,192,list(range(1,193,15)),[],sw)
        jaw,lips=singing.timed(guide,192,sw)
        assert story['shots']==story['sections']==[
            (1,'Journey','Refrain'),(73,'Instrumental','Break'),(121,'Journey','Refrain')],story
        travel=director.excursions(story,192)
        assert set(travel)==set(range(1,73))|set(range(121,193))
        assert travel[1]==travel[121] and travel[72]==travel[192]
        assert jaw[1]==jaw[121]==1 and not jaw[73:121].any() and not lips[73:121].any()
        camera=director.camera(story,192,[.8]*193,True,True)
        assert [(r[0],r[1]) for r in camera]==[(1,72),(73,120),(121,192)]
print('PASS bilingual refrain, adventure restart, camera cuts and closed mouth during break')

with tempfile.TemporaryDirectory() as folder:
    guide=Path(folder)/'entrance.lrc'
    for sw,journey,love in [(False,'Adventure on the road','Always love'),(True,'Acha mvua lakini sasa safari','Upendo moyoni')]:
        for text,theme,gaps in [(journey,'Journey',(15,31,44,45,54,62)),(love,'Love',(45,51,54,62))]:
            guide.write_text('[00:03.00]'+text+'\n',encoding='utf8')
            rows=director.timed(guide,sw)
            jaw,lips=singing.timed(guide,180,sw)
            for gap in gaps:
                offset=90-gap
                end=180-offset
                track=jaw[offset+1:],lips[offset+1:]
                assert not track[0][:gap].any() and track[0][gap]>0
                story=director.plan(rows,offset,end,list(range(1,end+1,15)),[],sw)
                assert story['shots']==[(1,'Instrumental','Break'),(gap+1,theme,'Verse')],story
                motion=director.excursions(story,end)
                assert (min(motion) if motion else None)==(gap+1 if theme=='Journey' else None)
                camera=director.camera(story,end,[.7]*(end+1),True,True,vocal=True,articulation=track)
                assert camera[0][1]==gap and camera[1][0]==gap+1
                assert camera[1][-1]==(27 if theme=='Journey' else 40)
        assert director.plan([(3,None,journey)],76,104,[],[],sw)['shots']==[(1,'Journey','Verse')]
print('PASS trimmed bilingual walking and vocal entrances align with articulation and portrait cuts')
