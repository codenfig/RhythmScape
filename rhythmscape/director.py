"""Offline direction from timed text. Frame numbers are one-based at 30 fps."""
import json, os, re, shutil, subprocess, tempfile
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
    from .singing import lyric_lines
    rows=[]
    for line,tags in lyric_lines(path,sw):
        text=line
        for tag in reversed(tags):
            text=text[:tag.start()]+text[tag.end():]
        for tag in tags:
            if tag[0].startswith('['):
                rows.append((60*int(tag[1])+float(tag[2]),None,text.strip()))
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
        data=json.loads((Path(folder)/(Path(audio).stem+'.json')).read_text())
        return [(r['start'],r['end'],r['text']) for r in data['segments']]

def plan(rows,offset,end,grid,energy,sw=False):
    rows=sorted(rows,key=lambda r:r[0])
    cleaned=[]
    for i,(start,stop,text) in enumerate(rows):
        a=1+round(start*30)-offset
        next_time=rows[i+1][0] if i+1<len(rows) else start+8
        b=1+round(min(next_time,stop if stop is not None else start+9)*30)-offset
        words=re.findall(r"[^\W\d_]+",text.lower())
        if not words or a>end or b<=max(1,a):continue
        scores={k:len(set(words).intersection(row[4].split())) for k,row in THEMES.items()}
        theme=max(scores,key=scores.get)
        cleaned.append((max(1,a),min(end+1,b),' '.join(words),theme if scores[theme] else 'Verse'))
    if not cleaned:raise ValueError('Hakuna maneno yenye muda baada ya utangulizi. Hakiki muda wa maneno.' if sw else 'No timed words after the intro. Check lyric timestamps.')
    counts=Counter(t for _,_,t,_ in cleaned)
    main=Counter(k for *_,k in cleaned if k!='Verse')
    dominant=main.most_common(1)[0][0] if main else 'Verse'
    sections=[]
    def add(frame,theme,section):
        if frame>end:return
        if sections and sections[-1][1:]==(theme,section):return
        sections.append((frame,theme,section))
    cursor=1
    for a,b,text,k in cleaned:
        if a-cursor>=45:add(cursor,'Instrumental','Break')
        chorus=counts[text]>1 and len(text.split())>=3
        add(a,'Unity' if chorus and k=='Verse' else k,'Refrain' if chorus else 'Verse')
        cursor=b
    if end-cursor>=45:add(cursor,'Instrumental','Break')
    sections[0]=(1,*sections[0][1:])
    # Keep action timing exact. Snap camera cuts only when a beat is nearby.
    shots=[]
    for f,k,label in sections:
        cut=min(grid,key=lambda x:abs(x-f)) if grid else f
        if abs(cut-f)>6:cut=f
        if shots and (cut-shots[-1][0]<55 or end-cut<30):continue
        shots.append((1 if not shots else cut,k,label))
    return dict(theme=dominant,sections=sections,shots=shots)

def camera(plan,end,energy,close,portrait=False):
    travel=excursions(plan,end)
    rows=[]
    for i,(start,theme,label) in enumerate(plan['shots']):
        stop=plan['shots'][i+1][0]-1 if i+1<len(plan['shots']) else end
        while start<=stop:
            last=start+209 if stop-start>270 else stop
            j=len(rows);side=1 if j%2 else -1
            wide=theme in ('Dawn','Journey','Hope','Instrumental') or label=='Refrain'
            if theme=='Journey':
                last=start
                while last<stop and travel[last+1][1]>0:last+=1
                y=travel[start][0]
                dest=travel[last][0]
                shot=((side*2,y-3.7,1.23),(side*.87,dest-3.45,1.51),
                      (0,y,1.02),(.15,dest,1.04),32)
                if portrait:
                    shot=((side*1.4,y-4.8,1.28),(side*.75,dest-4.5,1.46),
                          (.16,y,1.06),(.16,dest,1.08),27)
            elif wide and (j%2==0 or theme!='Instrumental'):
                shot=((side*4,-15,3.6),(-side*1.7,-10,2.3),(0,1,3.28),(0,1,1.52),30)
            elif close and (theme in ('Heartbreak','Love','Rain','Faith') or (not wide and j%3==1)):
                shot=((side*.62,-5.8,1.56),(-side*.52,-5.43,1.44),(-.06,-3,1.28),(-.06,-3,1.35),39)
                if portrait:
                    shot=((side*.62,-7.8,1.56),(-side*.52,-7.45,1.44),
                          (.13,-3,1.06),(.13,-3,1.11),27)
            else:
                distance=9+2*energy[start]
                shot=((side*2,-distance,1.83),(-side*2,-8.8,1.69),(0,0,1.26),(0,0,1.31),32)
            rows.append((start,last,theme+' • '+label,*shot))
            start=last+1
    return rows


def excursions(plan,end):
    """Map adventure frames to distance, stride phase and lookout progress."""
    travel={}
    for i,(start,theme,_) in enumerate(plan['shots']):
        if theme!='Journey':
            continue
        stop=plan['shots'][i+1][0]-1 if i+1<len(plan['shots']) else end
        while start<=stop:
            length=stop-start+1
            duration=length if length<=195 else length//((length+194)//195)
            steps=max(2,min(8,round(duration*.75/14)))
            walking=max(1,int(duration*.76))
            for k in range(duration):
                phase=steps*min(1,k/walking)
                look=max(0,(k-walking)/max(1,duration-1-walking))
                travel[start+k]=(-1.94-.46*phase,phase,look,steps)
            start+=duration
    return travel
