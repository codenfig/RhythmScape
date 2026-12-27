"""Decode the preview at the intro boundary, including the soundtrack."""
import bpy
import subprocess
import sys
import tempfile
from array import array
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd()))
import rhythmscape as rs

def ff(*args):
    return subprocess.check_output(['ffmpeg', '-v', 'error', *map(str, args)])

with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    intro = folder/'flight.mp4'
    tone = folder/'tone.wav'
    ff('-f','lavfi','-i','color=red:s=640x360:r=30:d=1,drawbox=x=160:y=0:w=320:h=360:c=blue:t=fill',intro)
    ff('-f','lavfi','-i','sine=duration=11:sample_rate=48000',tone)
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.fps = 30
    scene.frame_end = 330
    scene['rs_output'] = str(folder/'final.mp4')
    seq = rs.strips(scene.sequence_editor_create())
    seq.new_sound('Song', str(tone), 1, 1)
    assert rs.add_intro(seq,str(intro),SimpleNamespace(seconds=1,ui_language='EN'),330)==30
    seq.new_effect('Concert','COLOR',2,31,frame_end=331).color=(0,1,0)
    scene.frame_set(26)
    movie = rs.studio.preview(scene)
    assert seq['Opening flight'].transform.scale_x == 2
    rgb = ff('-i',movie,'-vf','scale=16:8','-pix_fmt','rgb24','-f','rawvideo','-')
    assert len(rgb)==60*16*8*3
    for i in range(60):
        for x in (1,6,10,14):
            j = ((i*8+4)*16+x)*3
            expected = (0 if x in (1,14) else 2) if i<5 else 1
            assert rgb[j+expected]>180, (i,x,list(rgb[j:j+3]))
    samples = array('h',ff('-i',movie,'-ac','1','-ar','48000','-f','s16le','-'))
    for start in range(0,96000,480):
        assert max(map(abs,samples[start:start+480]))>1000, start
