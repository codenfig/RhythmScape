"""Interrupt a real render, relocate the project and resume in another Blender."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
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
    assert (folder / 'inputs-v1.json').is_file()
    out.write_bytes(b'occupied')
    def rejected(message, **kwargs):
        try:
            bpy.ops.rhythmscape.delivery(numbered=True, **kwargs)
        except RuntimeError as exc:
            assert message in str(exc), exc
        else:
            raise AssertionError('Unsafe reuse accepted')
        assert out.read_bytes() == b'occupied'
        assert d.prepare(s, folder, False) == 23

    rejected('23 frames missing', finish=True)
    from types import SimpleNamespace
    different = SimpleNamespace(packed_file=SimpleNamespace(data=b'changed soundtrack'))
    try:
        d.check_cache_inputs(s, different, folder, False)
    except ValueError as exc:
        assert 'does not match' in str(exc)
    else:
        raise AssertionError('Changed audio accepted')
    s.render.resolution_x = 128
    try:
        d.check_cache_inputs(s, d.original_audio(s), folder, True)
    except ValueError as exc:
        assert 'Fremu' in str(exc)
    else:
        raise AssertionError('Changed resolution accepted')
    s.render.resolution_x = 64
    editor = s.sequence_editor
    strips = editor.strips if hasattr(editor, 'strips') else editor.sequences
    strips['Color'].frame_final_end = 28
    rejected('does not match')
    strips['Color'].frame_final_end = 31
    assert bpy.ops.rhythmscape.delivery(numbered=True) == {'FINISHED'}
    assert out.read_bytes() == b'occupied'
    out.unlink()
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
    def interrupt_encoder(cmd, **kwargs):
        if Path(cmd[-1]).name != 'finished.mp4':
            return run(cmd, **kwargs)
        # Pace input to observe a real, unfinished MP4 before abrupt exit.
        paced = list(cmd)
        paced.insert(paced.index('-i'), '-re')
        with subprocess.Popen(paced, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
            deadline = time.monotonic() + 15
            while proc.poll() is None and time.monotonic() < deadline:
                if Path(cmd[-1]).is_file():
                    proc.kill()
                    proc.wait(timeout=5)
                    os._exit(74)
                time.sleep(.005)
            if proc.poll() is None:
                proc.kill()
            raise AssertionError('Did not observe an active encoder')

    with patch.object(d.subprocess, 'run', interrupt_encoder):
        d.encode(s, folder, out)


def retry(project):
    rs.register()
    bpy.ops.wm.open_mainfile(filepath=str(project))
    s = bpy.context.scene
    out, folder = d.job(s)
    original = s['rs_output'], s['rs_id'], s.render.filepath
    assert d.prepare(s, folder, False) == 0
    assert bpy.ops.rhythmscape.delivery(finish=True) == {'FINISHED'}
    d.verify_movie(out, 30)
    published = out.read_bytes()
    peer = out.with_name('movie-copy-001.mp4')
    peer.write_bytes(b'other project')
    other = bpy.data.scenes.new('Reserved')
    other['rs_output'] = '//output/movie-copy-002.mp4'
    try:
        d.job(s)
    except ValueError:
        pass
    else:
        raise AssertionError('Occupied MP4 accepted')
    claimed = out.with_name('movie-copy-003.mp4')
    run = subprocess.run
    def competing_writer(cmd, **kwargs):
        if Path(cmd[-1]).name == 'finished.mp4':
            claimed.write_bytes(b'late writer')
        return run(cmd, **kwargs)

    with patch.object(d.subprocess, 'run', competing_writer):
        try:
            bpy.ops.rhythmscape.delivery(finish=True, numbered=True)
        except RuntimeError as exc:
            assert 'appeared' in str(exc), exc
        else:
            raise AssertionError('Overwrote concurrent export')
    assert claimed.read_bytes() == b'late writer'
    assert bpy.context.window_manager.rhythmscape.last_export == str(out)
    assert bpy.ops.rhythmscape.delivery(finish=True, numbered=True) == {'FINISHED'}
    copy = out.with_name('movie-copy-004.mp4')
    d.verify_movie(copy, 30)
    assert bpy.context.window_manager.rhythmscape.last_export == str(copy)
    assert out.read_bytes() == published and peer.read_bytes() == b'other project'
    assert original == (s['rs_output'], s['rs_id'], s.render.filepath)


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
        result = subprocess.run(cmd + ['resume', str(moved / 'test.blend')], timeout=120)
        assert result.returncode == 74, result
        assert not (moved / 'output/movie.mp4').exists()
        abandoned, = moved.glob('output/movie.frames-*/RhythmScape-assembly-*/finished.mp4')
        partial = abandoned.read_bytes()
        frames = list(moved.glob('output/movie.frames-*/*.png'))
        assert len(frames) == 30
        stamps = {p:p.stat().st_mtime_ns for p in frames}
        subprocess.run(cmd + ['retry', str(moved / 'test.blend')], check=True, timeout=120)
        assert abandoned.read_bytes() == partial
        assert all(p.stat().st_mtime_ns == stamp for p,stamp in stamps.items())
        assert all((p.stat().st_mtime_ns, p.read_bytes()) == v for p,v in saved.items())
        assert not original.exists()
        print('PASS interrupted render, relocation, disk-full retry, assembly interruption and numbered copy')


if '--' in sys.argv:
    action, path = sys.argv[sys.argv.index('--')+1:]
    {'interrupt': interrupt, 'resume': resume, 'retry': retry}[action](Path(path))
else:
    exercise()
