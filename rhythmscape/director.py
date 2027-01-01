"""Offline direction from timed text. Frame numbers are one-based at 30 fps."""
import json, math, os, re, shutil, subprocess, tempfile
from collections import Counter
from pathlib import Path

# theme -> setting, choreography, lights, performer, keywords
THEMES = {
 'Rain':('GLEN','SWAY','DUSK','LUMI','rain raining rains storm thunder mvua radi dhoruba'),
 'Heartbreak':('LAKE','REST','DUSK','LUMI','alone lonely heartbreak broken tears cry crying goodbye sad huzuni machozi upweke kwaheri nalia'),
 'Faith':('GOLDEN','WAVE','DUSK','MIRA','god jesus lord praise worship amen grace prayer pray mungu yesu bwana sifa neema omba'),
 'Love':('DUSK','SWAY','DUSK','LUMI','love darling kiss sweetheart heart forever romance nakupenda ninakupenda mapenzi upendo mpenzi moyo'),
 'Journey':('BRIDGE','STEP','NEON','FINN','bridge bridges road roads journey travel travelling mountain cross bags adventure walking walk explore exploring hiking trail hike forest river discover discovery wander trekking traveling running run travel safari msitu mto kutembea tunatembea twende njia safari daraja mlima barabara tembea'),
 'Dawn':('CRATER','WAVE','DUSK','LUMI','morning dawn sunrise sun light sunshine asubuhi alfajiri jua mwanga'),
 'Play':('STAG','BOUNCE','SHOW','MIRA','children kids toys playground play watoto kucheza mchezo'),
 'Unity':('APPLE','CLAP','FESTIVAL','MIRA','friends friend friendship together unity family ours united rafiki pamoja umoja familia yetu'),
 'Hope':('ALPS','REPLY','NEON','FINN','rise rising climb win dream dreams stronger strength courage hope tumaini ndoto nguvu ushindi'),
 'Party':('HARBOR','BOUNCE','SHOW','FINN','dance danced dancing party celebrate celebration drums beat sherehe ngoma cheza tucheze furaha')
}

def timed(path,sw=False):
    from .singing import lyric_lines, seconds
    rows=[]
    for line,tags,shift in lyric_lines(path,sw,with_shift=True):
        text=line
        for tag in reversed(tags):
            text=text[:tag.start()]+text[tag.end():]
        starts=[seconds(tag) for tag in tags if tag[0].startswith('[')]
        duration=None
        if starts and tags[-1][0].startswith('<') and not line[tags[-1].end():].strip():
            elapsed=seconds(tags[-1])-starts[0]
            if elapsed>0:
                duration=elapsed
        for start in starts:
            rows.append((start+shift,start+duration+shift if duration else None,text.strip()))
    return rows

def whisper_path():
    candidates = (shutil.which('whisper'), Path.home()/'.local/bin/whisper',
                  '/opt/homebrew/bin/whisper', '/usr/local/bin/whisper')
    return next((str(p) for p in candidates if p and os.path.isfile(p)
                 and os.access(p, os.X_OK)), None)


def source(opts,path):
    import bpy
    if opts.script_file or opts.lyrics.lower().endswith('.lrc'):
        return timed(bpy.path.abspath(opts.script_file or opts.lyrics),getattr(opts,'ui_language','EN')=='SW')
    sw = getattr(opts,'ui_language','EN') == 'SW'
    exe=whisper_path()
    if not exe:raise ValueError('Tumia faili ya LRC yenye muda au sakinisha Whisper. Kwa sauti pekee, chagua Performance.' if sw else 'Story needs timed .lrc lyrics or the local OpenAI Whisper CLI. Use Performance for audio only.')
    with tempfile.TemporaryDirectory() as folder:
        audio=bpy.path.abspath(opts.vocals) if opts.vocals else path
        args=[exe,audio,'--model','small','--output_dir',folder,'--output_format','json','--fp16','False']
        if opts.language!='auto':args.extend(['--language',opts.language])
        try:
            result=subprocess.run(args,capture_output=True)
        except OSError as exc:
            raise ValueError('Whisper haikuanza. Kagua usakinishaji au tumia LRC.' if sw else
                             'Cannot launch Whisper. Check the installation or use LRC.') from exc
        if result.returncode:raise ValueError('Whisper imeshindwa. Kagua FFmpeg na modeli ya small au tumia LRC.' if sw else 'Local Whisper failed. Check FFmpeg and the small model, or choose an LRC file.')
        return transcript(Path(folder)/(Path(audio).stem+'.json'), sw)


def transcript(path, sw=False):
    """Validate the complete Whisper result before it drives scene changes."""
    try:
        data = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError('Imeshindikana kusoma matokeo ya Whisper. Jaribu tena au tumia LRC.' if sw else
                         'Cannot read Whisper output. Retry or choose a timed LRC file.') from exc
    segments = data.get('segments') if isinstance(data, dict) else None
    if not isinstance(segments, list) or not segments:
        raise ValueError('Whisper haikutoa vipande vya maneno. Kagua sauti au tumia LRC.' if sw else
                         'Whisper returned no usable segments. Check vocals or choose a timed LRC file.')
    rows = []
    for number, segment in enumerate(segments, 1):
        try:
            start, stop, text = segment['start'], segment['end'], segment['text']
            if not isinstance(text, str) or not text.strip():
                raise ValueError
            if not all(type(t) in (int, float) and math.isfinite(t*30) for t in (start, stop)):
                raise ValueError
            if not 0 <= start < stop:
                raise ValueError
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f'Kipande cha Whisper namba {number} kina muda au maandishi yasiyofaa. Tumia LRC.' if sw else
                             f'Invalid timing or text in Whisper segment {number}. Retry or choose a timed LRC file.') from exc
        rows.append((start, stop, text))
    return rows


# Explicit forms avoid stripping -ni from unrelated words such as huzuni.
_LOCATIVES = {
    'msituni': 'msitu', 'misituni': 'msitu', 'mtoni': 'mto',
    'mlimani': 'mlima', 'milimani': 'mlima', 'darajani': 'daraja',
    'barabarani': 'barabara', 'njiani': 'njia', 'safarini': 'safari',
    'mvuani': 'mvua', 'juani': 'jua', 'moyoni': 'moyo',
}


_COMMANDS = {
    'tembeeni': 'tembea', 'tutembee': 'tembea', 'kimbia': 'run',
    'kimbieni': 'run', 'tukimbie': 'run', 'kukimbia': 'run',
    'chezani': 'cheza', 'tuchezeni': 'cheza', 'kulia': 'cry',
}


def story_terms(text):
    """Exclude a directly negated cue without altering timing or refrain text."""
    tokens = re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?|[,;:.!?—]", text.casefold().replace("’", "'"))
    terms = set()
    skip = False
    for index, token in enumerate(tokens):
        # Only invert immediately following activities. A stop on a road
        # or a pause to dance still describes the setting or action.
        if token in ('stop', 'quit', 'acha', 'acheni', 'usiache', 'msiache') and index + 1 < len(tokens):
            if tokens[index + 1] in ('dancing', 'walking', 'running', 'exploring',
                                     'hiking', 'travelling', 'traveling', 'crying',
                                     'playing', 'kucheza', 'kutembea', 'kukimbia', 'kulia'):
                skip = token not in ('usiache', 'msiache') and not skip
                continue
        if token in ('usitembee', 'msitembee', 'usikimbie', 'msikimbie',
                     'usicheze', 'msicheze', 'usilie', 'msilie'):
            skip = index + 1 < len(tokens) and tokens[index + 1] in _LOCATIVES
            continue
        if token in ('not', 'no', 'never', 'without', 'si', 'sio', 'siyo', 'bila', 'hakuna') or token.endswith("n't"):
            skip = True
            continue
        if skip and token in ('only', 'tu'):
            skip = False
            continue
        if skip and token in ('i', 'we', 'you', 'he', 'she', 'they', 'it',
                              'my', 'your', 'our', 'their', 'his', 'her',
                              'ever', 'really', 'feel', 'feeling', 'be', 'want'):
            continue
        if skip and token in ('a', 'the', 'any', 'more', 'longer', 'in', 'to', 'kwa', 'ya', 'na', 'tena'):
            continue
        if not skip:
            for word in re.findall(r"[^\W\d_]+", token):
                terms.add(_COMMANDS.get(word, _LOCATIVES.get(word, word)))
        skip = False
    return terms


# Explicit time shifts only. Bare "but" can introduce a qualification.
_TIME_SHIFT = re.compile(r"\b(?:(?:but|and)\s+now|(?:lakini|ila|na)\s+sasa)\b", re.I)
_THEME_WORDS = {key: frozenset(row[4].split()) for key,row in THEMES.items()}


def line_theme(text):
    """Prefer the latest recognizable scene without splitting a timed line."""
    for clause in reversed(_TIME_SHIFT.split(text)):
        terms = story_terms(clause)
        best, score = 'Verse', 0
        for key, words in _THEME_WORDS.items():
            matches = len(terms & words)
            if matches > score:
                best, score = key, matches
        if score:
            return best
    return 'Verse'


def plan(rows,offset,end,grid,energy,sw=False):
    from .singing import lyric_tick
    # Match mouth animation at 30 fps, keeping empty boundaries for breaks.
    by_frame={}
    for row in rows:
        frame=lyric_tick(row[0])
        if row[2].strip() or frame not in by_frame:
            by_frame[frame]=row
    rows=[by_frame[key] for key in sorted(by_frame)]
    cleaned=[]
    for i,(start,stop,text) in enumerate(rows):
        a=1+lyric_tick(start)-offset
        next_time=rows[i+1][0] if i+1<len(rows) else (stop if stop is not None else start+8)
        b=1+lyric_tick(min(next_time,stop if stop is not None else start+9))-offset
        words=re.findall(r"[^\W\d_]+",text.lower())
        if not words or a>end or b<=max(1,a):continue
        cleaned.append((max(1,a),min(end+1,b),' '.join(words),line_theme(text)))
    if not cleaned:raise ValueError('Hakuna maneno yenye muda katika sehemu iliyochaguliwa. Kagua muda na utangulizi.' if sw else 'No timed words in the selected clip. Check lyric timestamps and intro trim.')
    counts=Counter(t for _,_,t,_ in cleaned)
    main=Counter(k for *_,k in cleaned if k!='Verse')
    dominant=main.most_common(1)[0][0] if main else 'Verse'
    sections=[]
    def add(frame,theme,section,repeat=False):
        if frame>end:return
        if not repeat and sections and sections[-1][1:]==(theme,section):return
        sections.append((frame,theme,section))
    cursor=1
    previous=None
    for a,b,text,k in cleaned:
        # Preserve a trimmed lead-in before the first walking cue. Avoid
        # flashing a separate opening shot for less than half a second.
        minimum_gap = 15 if not sections and k=='Journey' else 45
        if a-cursor>=minimum_gap:add(cursor,'Instrumental','Break')
        chorus=counts[text]>1 and len(text.split())>=3
        add(a,'Unity' if chorus and k=='Verse' else k,'Refrain' if chorus else 'Verse',
            repeat=chorus and previous==text)
        previous=text
        cursor=b
    if end+1-cursor>=45:add(cursor,'Instrumental','Break')
    sections[0]=(1,*sections[0][1:])
    # Keep action timing exact. Snap camera cuts only when a beat is nearby.
    shots=[]
    for index,(f,k,label) in enumerate(sections):
        # Travel, ensemble visibility and camera all consume the same shots.
        # Keep both sides of a trail break even when shorter than a camera hold.
        if index:
            previous_theme=sections[index-1][1]
            trail_break = (k=='Instrumental' and
                           (previous_theme=='Journey' or shots[-1][1]=='Journey' or
                            (index+1<len(sections) and sections[index+1][1]=='Journey')))
            trail_return = previous_theme=='Instrumental' and (
                k=='Journey' or (index>=2 and sections[index-2][1]=='Journey'))
            # The first vocal entry should not disappear behind the 55-frame
            # camera hold or move to an earlier beat in the intro.
            vocal_entry = index==1 and previous_theme=='Instrumental'
            if trail_break or trail_return or vocal_entry:
                # A beat before a short ending cannot extend its actual duration.
                if trail_break or trail_return or end-f>=30:
                    shots.append((f,k,label))
                continue
            # A short opening phrase can otherwise hide the entire walk or
            # keep the lead walking through the following vocal scene.
            if (index==2 and sections[0][1]=='Instrumental'
                    and (k=='Journey') != (previous_theme=='Journey')
                    and 15<=f-shots[-1][0]<55 and end-f>=30):
                shots.append((f,k,label))
                continue
        cut=min(grid,key=lambda x:abs(x-f)) if grid else f
        if abs(cut-f)>6:cut=f
        if shots and (cut-shots[-1][0]<55 or end-cut<30):continue
        shots.append((1 if not shots else cut,k,label))
    result=dict(theme=dominant,sections=sections,shots=shots)
    # A camera can hold through a break, but the chosen location must return
    # when the next lyric starts. Keep legacy shot timing for continuous songs.
    if any(theme=='Instrumental' for _,theme,_ in sections):
        result['location_sections']=sections
    return result

def _motion_shots(plan):
    # Keep lyric events intact but avoid restarting the trail at each refrain.
    shots = []
    for shot in plan['shots']:
        if shot[1] == 'Journey' and shots and shots[-1][1] == 'Journey':
            continue
        shots.append(shot)
    return shots


def camera(plan,end,energy,close,portrait=False,*,vocal=False, articulation=None, companion=True):
    travel=excursions(plan,end)
    rows=[]
    shots = _motion_shots(plan)
    for i,(start,theme,label) in enumerate(shots):
        stop=shots[i+1][0]-1 if i+1<len(shots) else end
        while start<=stop:
            last=start+209 if stop-start>270 else stop
            j=len(rows);side=1 if j%2 else -1
            wide=theme in ('Dawn','Journey','Hope','Instrumental') or label=='Refrain'
            if theme=='Journey':
                last=start
                while last<stop and travel[last+1][1]>0:last+=1
                y=travel[start][0]
                dest=travel[last][0]
                shot=((side*2,y-4.3,1.23),(side*.87,dest-4.05,1.51),
                      (0,y,1.02),(.15,dest,1.04),26)
                if portrait:
                    shot=((side*1.4,y-4.8,1.28),(side*.75,dest-4.5,1.46),
                          (.16,y,1.06),(.16,dest,1.08),27)
            elif (portrait and theme=='Instrumental'
                  and ((i and shots[i-1][1]=='Journey') or
                       (i+1<len(shots) and shots[i+1][1]=='Journey'))):
                # One continuous dolly keeps the return angle independent of
                # the generic 210-frame cut and uses the full break for easing.
                last=stop
                widen = min(1., max(0., (last-start+1-90)/90))
                widen = widen*widen*(3-2*widen)
                center = .13 if companion else 0.
                shot=((side*(.38+.48*widen),-8.15-1.4*widen,1.43+.28*widen),
                      (side*(.12-.48*widen),-7.95-.65*widen,1.38),
                      (center,-3.01,1.07),(center,-3.01,1.09),26)
            elif wide and (j%2==0 or theme!='Instrumental'):
                shot=((side*4,-15,3.6),(-side*1.7,-10,2.3),(0,1,3.28),(0,1,1.52),30)
            elif close and (theme in ('Heartbreak','Love','Rain','Faith') or (not wide and j%3==1)):
                shot=((side*.62,-5.8,1.56),(-side*.52,-5.43,1.44),(-.06,-3,1.28),(-.06,-3,1.35),39)
                # Mouth arrays are zero-based, shot endpoints are inclusive.
                active = portrait and vocal
                if active and articulation is not None:
                    jaw, lips = articulation
                    active = any(jaw[i] >= .1 or abs(lips[i]) >= .09
                                 for i in range(start-1, min(last, len(jaw), len(lips))))
                if active:
                    # Center the singer for vertical lyrics and lip articulation.
                    shot=((side*.38,-6.70,1.62),(-side*.32,-6.43,1.55),
                          (0,-3,1.48),(0,-3,1.53),40)
                elif portrait:
                    shot=((side*.62,-7.8,1.56),(-side*.52,-7.45,1.44),
                          (.13,-3,1.06),(.13,-3,1.11),27)
            else:
                distance=9+2*energy[start]
                shot=((side*2,-distance,1.83),(-side*2,-8.8,1.69),(0,0,1.26),(0,0,1.31),32)
            rows.append((start,last,theme+' • '+label,*shot))
            start=last+1
    return rows


def excursions(plan,end):
    """Map adventure frames to distance, phase, lookout progress and signed step count."""
    travel={}
    shots = _motion_shots(plan)
    for i,(start,theme,_) in enumerate(shots):
        if theme!='Journey':
            continue
        stop=shots[i+1][0]-1 if i+1<len(shots) else end
        # Pair consecutive camera shots on the same eight-step stage.
        # The second shot starts where the performer and bird stopped.
        offset = 0
        direction = 1
        while start<=stop:
            length=stop-start+1
            duration=length if length<=195 else length//((length+194)//195)
            steps=max(1,min(8,round(duration*.75/14)))
            if offset or length > duration:
                steps = min(4, steps)
            # Reserve six frame intervals for bringing the rear foot forward.
            walking=max(1,min(int(duration*.76),max(duration-7,duration//2)))
            for k in range(duration):
                phase=steps*min(1,k/walking)
                look=max(0,(k-walking)/max(1,duration-1-walking))
                travel[start+k]=(-1.94-.46*(offset+direction*phase),phase,look,direction*steps)
            offset += direction*steps
            if offset in (0, 8):
                direction = -direction
            start+=duration
    return travel
