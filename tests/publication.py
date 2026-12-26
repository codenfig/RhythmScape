"""Run in Blender. Exercise simultaneous publication and injected file loss."""
import os, sys, tempfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
sys.path.insert(0,os.getcwd())
from rhythmscape import studio

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    out = root/'music.mp4'
    out.write_bytes(b'original')
    reserved = root/'music-preview-1-000.mp4'
    reserved.write_bytes(b'keep')
    def publish(i):
        with tempfile.TemporaryDirectory(dir=root) as stage:
            movie = Path(stage)/'draft.mp4'
            movie.write_bytes(bytes([i])*4096)
            path, stamp = studio.publish_preview(movie,out,1)
        studio.confirm_preview(path,stamp)
        assert path.read_bytes()==bytes([i])*4096
        return path
    with ThreadPoolExecutor(max_workers=6) as pool:
        assert len(set(pool.map(publish,range(24))))==24
    movie=root/'verified.mp4'
    movie.write_bytes(b'good')
    link=os.link
    def replace(src,dest):
        link(src,dest)
        dest.unlink()
        dest.write_bytes(b'peer')
    with patch.object(studio.os,'link',replace):
        try:studio.publish_preview(movie,out,2)
        except ValueError as exc:assert 'changed' in str(exc)
        else:raise AssertionError('Accepted a replacement file')
    assert (root/'music-preview-2-000.mp4').read_bytes()==b'peer'
    def remove(src,dest):
        link(src,dest)
        dest.unlink()
    with patch.object(studio.os,'link',remove):
        try:studio.publish_preview(movie,out,3,True)
        except ValueError as exc:assert 'Onyesho' in str(exc)
        else:raise AssertionError('Accepted a missing preview')
    def once(src,dest):
        link(src,dest)
        if dest.name.endswith('-000.mp4'):
            dest.unlink()
    with patch.object(studio.os,'link',once):
        recovered,_=studio.publish_preview(movie,out,5)
        assert recovered.name=='music-preview-5-001.mp4' and recovered.read_bytes()==b'good'
    path,stamp=studio.publish_preview(movie,out,4)
    path.unlink()
    assert not studio.confirm_preview(path,stamp)
    assert out.read_bytes()==b'original' and reserved.read_bytes()==b'keep'
    print('PASS 24 concurrent publishers, replacements, disappearance and existing files')
