"""Measure verification on a 180-second synthetic stream, independent of rendering."""
import sys, subprocess, time, tempfile
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from rhythmscape import delivery as d

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    movie=root/'three minutes.mp4'
    subprocess.run([d.ffmpeg(),'-v','error','-f','lavfi','-i','color=size=64x64:rate=30',
        '-f','lavfi','-i','anullsrc=r=48000','-t','180','-threads','2',
        '-c:v','libx264','-preset','ultrafast','-c:a','aac',str(movie)],check=True)
    from unittest.mock import patch
    with patch.object(d,"compact_supported",return_value=False):
        assert d.audio_check_path(root).suffix==".pcm"
    for i in range(3):
        scratch=d.audio_check_path(root) if i else root/'check.pcm'
        start=time.monotonic()
        result=subprocess.run(d.verification_command(movie,scratch),capture_output=True)
        d.check_decode(result.returncode,result.stdout,scratch,5400)
        print('PASS 5400 frames',scratch.name,scratch.stat().st_size,'scratch bytes',round(time.monotonic()-start,3),'seconds')
        if scratch.suffix=='.framecrc':
            assert scratch.stat().st_size < 30000
            with scratch.open('ab') as bad:
                bad.write(b'0,0,0,777,42,invalid\n')
            try:d.check_decode(result.returncode,result.stdout,scratch,5400)
            except ValueError:pass
            else:raise AssertionError('Malformed sample record accepted')
        scratch.unlink()
