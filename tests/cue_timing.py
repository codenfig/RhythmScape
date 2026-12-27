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
    print('PASS audio center, short and long guides, LRC and Rhubarb offsets')
