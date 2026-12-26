"""Run from the repository root or extracted installer with FFmpeg available."""
import sys
import tempfile
import wave
import subprocess
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd() / 'rhythmscape'))
from pulse import analyse, ffmpeg

def fixture(folder, bpm, offset, distractor, codec):
    audio=np.zeros(8000*20,dtype='<i2')
    times=np.arange(offset,19.95,60/bpm)
    for t in times:
        audio[round(t*8000)]=1400
    if distractor:
        audio[round((offset+30/bpm)*8000)]=31000
    path=folder/'probe.wav'
    with wave.open(str(path),'wb') as stream:
        stream.setparams((1,2,8000,0,'NONE',''))
        stream.writeframes(audio.tobytes())
    if codec=='mp3':
        subprocess.run([ffmpeg(),'-y','-v','error','-i',str(path),'-ar','44100',str(path.with_suffix('.mp3'))],check=True)
        path=path.with_suffix('.mp3')
    return path,times

def check(folder,bpm,offset,distractor,codec):
    path,times=fixture(folder,bpm,offset,distractor,codec)
    for override in (0,bpm):
        end,tempo,grid,energy,bass,accents=analyse(str(path),override)
        errors=[min(abs(1+round(t*30)-f) for f in grid) for t in times]
        print(codec,bpm,offset,distractor,override,round(tempo,2),end,len(grid),max(errors))
        assert end==600 and len(energy)==len(bass)==601
        assert len(grid)==len(accents) and sorted(set(grid))==grid
        assert min(grid)>=1 and max(grid)<=end
        assert max(errors)<=1 and abs(tempo-bpm)<2

if __name__ == '__main__':
    for invalid in (-1, 1, 201):
        try:
            analyse('unused',invalid)
        except ValueError as error:
            assert 'BPM' in str(error)
        else:
            raise AssertionError(invalid)
    with tempfile.TemporaryDirectory() as td:
        for codec in ('wav','mp3'):
            for bpm,offset,noise in [(120,.1,True),(100,.21,False),(150,.08,True),(110,.19,True)]:
                check(Path(td),bpm,offset,noise,codec)
