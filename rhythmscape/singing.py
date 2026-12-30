"""Offline vowel cues from a vocal guide, mix or timed lyric file."""
import re
import subprocess
from pathlib import Path
import numpy as np
from .pulse import ffmpeg


def guide_text(path, sw):
    try:
        return Path(path).read_text(encoding='utf-8-sig')
    except UnicodeError as exc:
        raise ValueError('Hifadhi faili kwa UTF-8.' if sw else 'Save the guide as UTF-8.') from exc
    except OSError as exc:
        raise ValueError('Haiwezekani kusoma faili. Angalia njia na ruhusa.' if sw else
                         'Cannot read the guide. Check its path and permissions.') from exc


def lyric_lines(path, sw=False, *, with_shift=False):
    """Validate numeric timestamp tags while allowing metadata and plain text."""
    stamp=re.compile(r'[\[<](\d+):(\d+(?:\.\d+)?)[\]>]')
    lines=guide_text(path,sw).splitlines()
    shift=0
    for number,line in enumerate(lines,1):
        if re.match(r'\s*\[\s*offset\s*:',line,re.I):
            match=re.fullmatch(r'\s*\[\s*offset\s*:\s*([+-]?\d{1,9})\s*\]\s*',line,re.I)
            if not match:
                raise ValueError(f'LRC, mstari {number}. Tumia [offset:+250] kwa milisekunde.' if sw else
                                 f'LRC line {number}. Use [offset:+250] in milliseconds.')
            shift=-int(match[1])/1000
    for number,line in enumerate(lines,1):
        previous=None
        tags=[]
        for token in re.finditer(r'[\[<]\s*[+-]?\d+\s*:',line):
            tag=stamp.match(line,token.start())
            if (not tag or tag[0][-1]!=(']' if tag[0][0]=='[' else '>')
                    or len(tag[1])>9 or float(tag[2])>=60):
                raise ValueError(f'LRC, mstari {number}. Tumia [mm:ss.xx] au <mm:ss.xx>. Sekunde ziwe chini ya 60.'
                                 if sw else f'LRC line {number}. Use [mm:ss.xx] or <mm:ss.xx> with seconds below 60.')
            if tag[0].startswith('<'):
                if previous is not None and seconds(tag)<previous:
                    raise ValueError(f'LRC, mstari {number}. Panga muda wa maneno kwa mpangilio wa kuanzia mapema.' if sw else
                                     f'LRC line {number}. Word timestamps must be in chronological order.')
                previous=seconds(tag)
            else:
                previous=None
            tags.append(tag)
        if tags:
            yield (line,tags,shift) if with_shift else (line,tags)


def seconds(tag):
    return 60*int(tag[1])+float(tag[2])


def lyric_tick(time):
    """Round once at 30 fps, stabilizing decimal half-frame ties."""
    return round(round(time*30, 9))


def word_frames(line,tags,shift=0):
    """Replay a shared enhanced-LRC phrase relative to each line timestamp."""
    def frame(tag):
        return 1+lyric_tick(seconds(tag)+shift)

    leading=0
    for tag in tags:
        if not tag[0].startswith('['):
            break
        if leading and line[tags[leading-1].end():tag.start()].strip():
            break
        leading+=1
    if leading>1 and all(t[0].startswith('<') for t in tags[leading:]):
        phrase=tags[leading-1:]
        origin=seconds(tags[0])
        starts=dict.fromkeys(seconds(t) for t in tags[:leading])
        for start in starts:
            for j,tag in enumerate(phrase):
                elapsed=0 if j==0 else seconds(tag)-origin
                at=1+lyric_tick(start+elapsed+shift)
                yield at,line[tag.end():phrase[j+1].start() if j+1<len(phrase) else None].strip()
        return
    for j,tag in enumerate(tags):
        text=line[tag.end():tags[j+1].start() if j+1<len(tags) else None].strip()
        if not text and '<' not in line:
            text=line[tags[-1].end():].strip()
        yield frame(tag),text


def timed(path,end,sw=False):
    by_frame={}
    for line,tags,shift in lyric_lines(path,sw,with_shift=True):
        for f,text in word_frames(line,tags,shift):
            # A trailing enhanced-LRC stop must not erase a simultaneous word.
            if text or f not in by_frame:
                by_frame[f]=text
    cues=sorted(by_frame.items())
    if not any(by_frame.values()):
        raise ValueError('Tumia [mm:ss.xx] kabla ya kila mstari wa LRC.' if sw else 'Use timed LRC lyrics with [mm:ss.xx] before each line')
    has_units=False
    jaw=np.zeros(end+1)
    lips=np.zeros(end+1)
    for i,(f,text) in enumerate(cues):
        if f>end or not text:continue
        stop=min(end+1,cues[i+1][0] if i+1<len(cues) else end+1)
        units=re.findall(r'[aeiou]+|[bmp]+|[^aeioubmp\W\d_]+|\s+',text.lower())
        if not units:continue
        stop=min(stop,f+max(21,len(units)*7))
        for frame in range(max(1,f),stop):
            unit=units[int((frame-f)*len(units)/(stop-f))][0]
            has_units=True
            jaw[frame]=0 if unit in 'bmp' or unit.isspace() else 1 if unit=='a' else .73 if unit in 'oeu' else .49 if unit=='i' else .34
            lips[frame]=.93 if unit in 'ou' else -.43 if unit in 'ie' else 0
    if not has_units:
        raise ValueError('Hakuna maneno ya LRC katika sehemu iliyochaguliwa. Kagua muda wa maneno na utangulizi.' if sw else
                         'No LRC words in the selected clip. Check timestamps and intro trim.')
    return jaw,lips


def cues(path,lyrics,end,offset,sw=False):
    if lyrics and Path(lyrics).suffix.lower()==".json":
        return mouth_cues(lyrics,end,offset,sw)
    result=subprocess.run([ffmpeg(),'-v','error','-nostdin','-i',path,'-map','0:a:0',
                           '-ac','1','-ar','12000','-f','f32le','-'],capture_output=True)
    if result.returncode or not result.stdout:raise ValueError('Sauti ya mwongozo haikusomeka.' if sw else 'Cannot decode the vocal guide')
    a=np.frombuffer(result.stdout,dtype='<f4')
    if abs(len(a)/400-end)>5:raise ValueError('Muda wa sauti ya mwongozo ulingane na wimbo mzima.' if sw else 'Vocal guide must match the complete song duration')
    # Each 30 fps frame spans 400 samples at 12 kHz. Center the FFT on
    # sample 200 of each interval and reserve index zero for the LRC timeline.
    a=np.pad(a[:end*400],(312,712+max(0,end*400-len(a))))
    frames=np.lib.stride_tricks.sliding_window_view(a,1024)[::400][:end]
    bands=[]
    for start in range(0,len(frames),1024):
        spec=np.abs(np.fft.rfft(frames[start:start+1024]*np.hanning(1024)))
        bands.extend(np.stack([np.linalg.norm(spec[:,lo:hi],axis=1) for lo,hi in ((19,78),(78,265),(265,460))],axis=1))
    low,mid,air=np.asarray(bands).T
    level=low+mid
    floor=np.percentile(level,14)*.65
    voice=np.clip((level-floor)/max(1e-5,np.percentile(level,92)-floor),0,1)**.65
    voice*=np.clip(1.2-air/(level+1e-6),.25,1)
    rounding=voice*np.clip((low-mid)/(level+1e-6),-.65,.82)
    voice,rounding=np.pad(voice,(1,0)),np.pad(rounding,(1,0))
    if lyrics:
        opening,rounding=timed(lyrics,end,sw)
        if not opening[offset+1:].any():
            return opening[offset+1:],rounding[offset+1:]
        voice=opening*(.36+.64*voice)
    def smooth(v):
        return np.convolve(v,[.2,.6,.2],'same')[offset+1:]
    jaw,lips=smooth(voice),smooth(rounding)
    if lyrics:
        # Keep smoothing from bleeding adjacent vowels into closed consonants.
        closed=opening[offset+1:]==0
        jaw[closed]=lips[closed]=0
    return jaw,lips


def bake(mesh,indices,track,anim):
    jaw,rounded=track
    close=mesh.shape_key_add(name='Sing • close',from_mix=False)
    round_key=mesh.shape_key_add(name='Sing • round',from_mix=False)
    round_key.slider_min=-1
    # The lip, teeth, mouth interior and tongue share a curved outline.
    # At full closure retain the lip band and fold the other bands to its edge.
    depth=max((-.103+.031*(close.data[i].co.x/.083)**2-close.data[i].co.z
               for i in indices),default=0.)
    for i in indices:
        v=close.data[i].co
        top=-.103+.031*(v.x/.083)**2
        edge=.09*depth*max(0.,1-(v.x/.083)**2)**.75
        dz=max(0.,top-v.z-edge)
        v.z+=dz
        v.y-=dz*.42
        v=round_key.data[i].co
        v.x*=.58
        v.y-=.012
    for key,data in ((close,1-jaw),(round_key,rounded)):
        anim(mesh.data.shape_keys,key.path_from_id('value'),0,range(1,len(data)+1),data)


def mouth_cues(path,end,offset,sw=False):
    """Read full-song Rhubarb JSON, preserving closed shapes during smoothing."""
    import json
    shapes={'X':(0,0),'A':(0,.1),'B':(.22,-.25),'C':(.59,-.35),
            'D':(1,0),'E':(.62,.55),'F':(.32,1),'G':(.16,-.1),'H':(.44,.04)}
    try:
        doc=json.loads(guide_text(path,sw))
    except json.JSONDecodeError as exc:
        raise ValueError(f'JSON, mstari {exc.lineno}, safu {exc.colno}. Rekebisha faili.' if sw else
                         f'Invalid JSON at line {exc.lineno}, column {exc.colno}.') from exc
    rows=doc.get('mouthCues') if isinstance(doc,dict) else None
    if not isinstance(rows,list):
        raise ValueError('JSON inahitaji orodha ya mouthCues.' if sw else 'Expected a Rhubarb mouthCues array.')
    values=np.zeros((2,end+1))
    last=0
    for number,cue in enumerate(rows,1):
        try:
            if any(isinstance(cue[key],bool) for key in ('start','end')):
                raise ValueError
            start,stop=float(cue['start']),float(cue['end'])
            shape=cue['value']
            if not last<=start<stop or not np.isfinite(stop*30) or shape not in shapes:
                raise ValueError
        except (KeyError,TypeError,ValueError,OverflowError) as exc:
            raise ValueError(f'mouthCues namba {number}. Hakiki muda wa start na end bila kuingiliana na value A–H au X.'
                             if sw else f'mouthCues entry {number}. Check non-overlapping start and end times and value A–H or X.') from exc
        last=stop
        lo,hi=lyric_tick(start),lyric_tick(stop)
        values[:,lo:hi]=np.asarray(shapes[shape])[:,None]
    if not rows or not values[0,:end].any():
        raise ValueError('Hakuna ishara za mdomo katika sehemu iliyochaguliwa. Kagua muda na utangulizi.' if sw else 'No active mouth cues in the selected clip. Check timestamps and intro trim.')
    if not values[:,offset:end].any():
        return tuple(values[:,offset:end])
    # Smooth open vowels only. Even a one-frame A, X or gap must stay closed.
    closed=values[0,offset:end]==0
    result=[]
    for row in values:
        smooth=np.convolve(row,[.12,.76,.12],'same')[offset:end]
        smooth[closed]=row[offset:end][closed]
        result.append(smooth)
    return tuple(result)
