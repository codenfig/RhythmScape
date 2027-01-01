"""Interrupt a real render, relocate the project and resume in another Blender."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import wave
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path.cwd()))
import rhythmscape as rs
from rhythmscape import delivery as d


def interrupt(project):
    rs.register()
    s = bpy.context.scene
    s.frame_end = s['rs_end'] = 30
    s['rs_id'] = str(uuid.uuid4())
    s['rs_output'] = '//output/movie.mp4'
    s.render.resolution_x = s.render.resolution_y = 64
    s.render.resolution_percentage = 100
    s.render.fps = 30
    wav = project.with_suffix('.wav')
    with wave.open(str(wav), 'wb') as audio:
        audio.setparams((1, 2, 48000, 0, 'NONE', ''))
        audio.writeframes(bytes(96000))
    editor = s.sequence_editor_create()
    strips = editor.strips if hasattr(editor, 'strips') else editor.sequences
    strips.new_sound('Audio', str(wav), 1, 1).sound.pack()
    wav.unlink()
    strips.new_effect('Color', 'COLOR', 2, 1, frame_end=31).color = (.1, .3, .8)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(project)) == {'FINISHED'}

    def stop(scene, *args):
        if scene.frame_current == 7:
            os._exit(73)

    bpy.app.handlers.render_write.append(stop)
    bpy.ops.rhythmscape.delivery()
    raise AssertionError('Render did not reach the interruption handler')


def resume(project):
    rs.register()
    bpy.ops.wm.open_mainfile(filepath=str(project))
    s = bpy.context.scene
    out, folder = d.job(s)
    assert out == project.parent / 'output/movie.mp4'
    assert d.prepare(s, folder, False) == 23
    assert bpy.ops.rhythmscape.delivery() == {'FINISHED'}
    assert d.prepare(s, folder, False) == 0
    assert s.render.filepath.startswith('//')
    run = subprocess.run

    def disk_full(cmd, **kwargs):
        if '-progress' in cmd:
            return subprocess.CompletedProcess(cmd, 1, b'', b'No space left on device')
        return run(cmd, **kwargs)

    with patch.object(d.subprocess, 'run', disk_full):
        for sw, message in [(False, 'Free space'), (True, 'Nafasi')]:
            try:
                d.encode(s, folder, out, sw)
            except ValueError as exc:
                assert message in str(exc), exc
            else:
                raise AssertionError('Published an unverified movie')
            assert not out.exists() and d.prepare(s, folder, False) == 0
    assert bpy.ops.rhythmscape.delivery(finish=True) == {'FINISHED'}
    d.verify_movie(out, 30)


def exercise():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        original = root / 'original'
        (original / 'output').mkdir(parents=True)
        cmd = [bpy.app.binary_path, '-b', '--factory-startup', '-t', '2',
               '--python-exit-code', '1', '-P', str(Path(__file__).resolve()), '--']
        result = subprocess.run(cmd + ['interrupt', str(original / 'test.blend')], timeout=120)
        assert result.returncode == 73, result
        moved = root / 'moved project'
        original.rename(moved)
        frames = list(moved.glob('output/movie.frames-*/*.png'))
        assert len(frames) == 7
        saved = {p:(p.stat().st_mtime_ns, p.read_bytes()) for p in frames}
        subprocess.run(cmd + ['resume', str(moved / 'test.blend')], check=True, timeout=120)
        assert all((p.stat().st_mtime_ns, p.read_bytes()) == v for p,v in saved.items())
        assert not original.exists()
        print('PASS interrupted render, relocation, disk-full retry and 30-frame verification')


if '--' in sys.argv:
    action, path = sys.argv[sys.argv.index('--')+1:]
    {'interrupt': interrupt, 'resume': resume}[action](Path(path))
else:
    exercise()
