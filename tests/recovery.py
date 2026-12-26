"""Run from repository root with blender -b --factory-startup --python-exit-code 1 -P tests/recovery.py"""
import json
import sys
import subprocess
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch
import bpy

sys.path.insert(0, str(Path.cwd()))
import rhythmscape
from rhythmscape import delivery as d

rhythmscape.register()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    s = bpy.context.scene
    s.frame_end = s['rs_end'] = 30
    s['rs_output'] = str(root/'result.mp4')
    s['rs_id'] = str(uuid.uuid4())
    r = s.render
    r.resolution_x = r.resolution_y = 64
    r.resolution_percentage = 100
    r.fps = 30
    out, folder = d.job(s)
    wav = root/'sample.wav'
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i','sine=duration=1',str(wav)])
    ed = s.sequence_editor_create()
    strips = ed.strips if hasattr(ed,'strips') else ed.sequences
    strips.new_sound('test',str(wav),1,1).sound.pack()
    wav.unlink()
    subprocess.check_call([d.ffmpeg(),'-v','error','-f','lavfi','-i','testsrc=size=64x64:rate=30:duration=1',str(folder/'f%06d.png')])
    assert d.prepare(s,folder,False)==0
    f = folder/'f000005.png'
    good = f.read_bytes()
    bad = bytearray(good)
    bad[bad.index(b'IDAT')+5] ^= 1
    f.write_bytes(bad)
    assert d.prepare(s,folder,True)==1 and not f.exists()
    assert next(folder.glob('*.partial-*')).read_bytes()==bad
    f.write_bytes(good)
    def fail(args,**kwargs):
        Path(args[-1]).write_bytes(b'partial')
        return subprocess.CompletedProcess(args,1,stderr=b'failure')
    with patch.object(d.subprocess,'run',fail):
        try:d.encode(s,folder,out)
        except ValueError:pass
        else:raise AssertionError('Failure ignored')
    assert not out.exists()
    real_run = subprocess.run
    for case, expected in [('broken','Could not decode'), ('short','Expected 30'),
                           ('audio','Audio length'), ('sw','Fremu zimehifadhiwa')]:
        def faulty(args, **kwargs):
            if 'libx264' not in args:
                return real_run(args, **kwargs)
            if case=='broken':
                Path(args[-1]).write_bytes(b'partial')
                return subprocess.CompletedProcess(args,0,stdout=b'',stderr=b'')
            if case=='short':
                args[args.index('-t')+1]='0.5'
            else:
                args[-1:-1]=['-af','atrim=duration=0.4']
            return real_run(args, **kwargs)
        with patch.object(d.subprocess,'run',faulty):
            try:d.encode(s,folder,out,sw=case=='sw')
            except ValueError as exc:assert expected in str(exc), exc
            else:raise AssertionError(case)
        assert not out.exists() and d.prepare(s,folder,False)==0
    print('PASS invalid MP4, short video, short audio and Swahili recovery')
    link=d.os.link
    for mode in ('lost','replaced'):
        def interfere(src,dst):
            link(src,dst)
            dst.unlink()
            if mode=='replaced':dst.write_bytes(b'peer')
        with patch.object(d.os,'link',interfere):
            try:d.encode(s,folder,out,sw=True)
            except ValueError as exc:assert 'Fremu zimehifadhiwa' in str(exc)
            else:raise AssertionError(mode)
        assert d.prepare(s,folder,False)==0
        if mode=='replaced':
            assert out.read_bytes()==b'peer'
            out.unlink()
        else:assert not out.exists()
    print('PASS lost and replaced targets, cached frames retained')
    d.encode(s,folder,out)
    original=out.read_bytes()
    try:d.encode(s,folder,out)
    except ValueError:pass
    else:raise AssertionError('Overwrite allowed')
    assert out.read_bytes()==original
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(out)]))['streams']
    assert streams[0]['codec_name']=='h264' and streams[0]['nb_frames']=='30'
    assert streams[1]['codec_name']=='aac' and streams[1]['sample_rate']=='48000'
    print('PASS recovery, packed audio, no overwrite, H264/AAC')
rhythmscape.unregister()
