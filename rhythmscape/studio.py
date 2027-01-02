"""Diagnostics and isolated draft renders for generated master scenes."""
from contextlib import contextmanager
import errno
import os
from pathlib import Path
import stat
import platform
import shutil
import subprocess
import tempfile

import bpy
from .pulse import ffmpeg, FFmpegPermissionError
from . import progress
from .director import whisper_path


def intel_mode():
    return platform.system() == 'Darwin' and platform.machine().lower() in ('x86_64','amd64')


def graphics_info(sw=False):
    """Report the current UI graphics context only when Blender exposes it."""
    try:
        import gpu
        renderer = gpu.platform.renderer_get()
        backend = gpu.platform.backend_type_get()
        if renderer:
            return f'{backend} • {renderer}'
    except (ImportError, AttributeError, RuntimeError, SystemError):
        pass
    return 'Taarifa za GPU hazipatikani' if sw else 'GPU information unavailable'


def _mp4_probe(exe, sw):
    """Test local H.264/AAC muxing and decoding without user media or lavfi."""
    stage = 'kuunda' if sw else 'encode'
    try:
        with tempfile.TemporaryDirectory(prefix='RhythmScape-test-') as folder:
            root = Path(folder)
            audio = root/'silence.pcm'
            audio.write_bytes(bytes(4800*2))
            movie = root/'check.mp4'
            common = [exe, '-nostdin', '-v', 'error', '-xerror']
            subprocess.run(common + [
                '-f','rawvideo','-pixel_format','yuv420p','-video_size','64x64',
                '-framerate','30','-i','pipe:0','-f','s16le','-ar','48000','-ac','1',
                '-i',str(audio),'-c:v','libx264','-threads','1','-crf','17',
                '-c:a','aac','-ar','48000','-movflags','+faststart',str(movie)],
                input=bytes([128])*(64*64*3//2*3), capture_output=True, check=True, timeout=10)
            stage = 'kusoma' if sw else 'decode'
            decoded = root/'decoded.pcm'
            result = subprocess.run(common + [
                '-threads','1','-i',str(movie),'-map','0:v:0','-f','rawvideo',
                '-threads','1','-pix_fmt','yuv420p','pipe:1','-map','0:a:0',
                '-f','s16le','-ar','48000','-ac','1',str(decoded)],
                capture_output=True, check=True, timeout=10)
            if len(result.stdout)!=64*64*3//2*3 or decoded.stat().st_size < 4800*2:
                raise ValueError('Incomplete output')
    except subprocess.TimeoutExpired:
        return (f'Muda wa jaribio la {stage} MP4 umeisha. Kagua FFmpeg.' if sw else
                f'MP4 {stage} test timed out. Check FFmpeg and retry.')
    except OSError:
        return ('Kagua ruhusa za FFmpeg na nafasi ya folda ya muda.' if sw else
                'MP4 test unavailable. Check FFmpeg permissions and temporary disk space.')
    except (subprocess.CalledProcessError, ValueError):
        return (f'Jaribio la {stage} MP4 limeshindwa. Tumia FFmpeg yenye H.264 na AAC.' if sw else
                f'MP4 {stage} test failed. Use FFmpeg with H.264 and AAC support.')
    return 'FFmpeg iko tayari (MP4 H.264/AAC)' if sw else 'FFmpeg ready (MP4 H.264/AAC)'


def checks(sw=False, *, shareable=False):
    lines = [f'Blender {bpy.app.version_string} • {platform.system()} {platform.machine()}']
    if shareable:
        # Keep driver strings, executable paths and OS exception details local.
        lines = [f'Blender {".".join(map(str,bpy.app.version))}']
        backend = graphics_info(sw).split(' • ',1)[0]
        lines.append(backend if backend in ('METAL','OPENGL','VULKAN') else
                     ('Taarifa za GPU hazipatikani' if sw else 'GPU information unavailable'))
    else:
        lines.append(graphics_info(sw))
    try:
        exe = ffmpeg()
        if not shareable:
            lines.append('FFmpeg ' + str(exe))
        result = subprocess.run([exe, '-hide_banner', '-encoders'], timeout=10,
                                capture_output=True, check=True)
        codecs = {parts[1] for row in result.stdout.splitlines()
                  if len(parts := row.split()) > 1}
        missing = [c for c in ('libx264','aac') if c.encode() not in codecs]
        if missing:
            lines.append(('FFmpeg inakosa ' if sw else 'FFmpeg missing ')+', '.join(missing) +
                         ('. Sakinisha FFmpeg yenye libx264 na AAC.' if sw else
                          '. Install FFmpeg with libx264 and AAC.'))
        else:
            lines.append(_mp4_probe(exe, sw))
        probe = Path(exe).with_name('ffprobe.exe' if os.name=='nt' else 'ffprobe')
        if (probe.is_file() and os.access(probe,os.X_OK)) or shutil.which('ffprobe'):
            lines.append('ffprobe imepatikana' if sw else 'ffprobe found')
        else:
            lines.append('ffprobe haipatikani (si lazima)' if sw else 'Optional ffprobe unavailable')
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        if isinstance(exc, subprocess.TimeoutExpired):
            lines.append('FFmpeg haikujibu ndani ya sekunde 10. Jaribu tena.' if sw else
                         'FFmpeg did not respond within 10 seconds. Retry setup.')
        elif isinstance(exc, (PermissionError, FFmpegPermissionError)):
            lines.append('Ruhusa ya kuendesha FFmpeg imekataliwa. Kagua ruhusa za faili.' if sw else
                         'Permission denied launching FFmpeg. Check executable permissions.')
        elif isinstance(exc, OSError) and intel_mode() and exc.errno in (8, 86):
            lines.append('Kagua kama FFmpeg inaoana na Intel Mac (x86_64).' if sw else
                         'Check that this FFmpeg build supports Intel Mac (x86_64).')
        elif isinstance(exc, subprocess.CalledProcessError):
            lines.append('FFmpeg imeshindwa kuorodhesha visimbaji.' if sw else
                         'FFmpeg failed to list encoders. Check the installation.')
        else:
            lines.append('FFmpeg haipatikani. Angalia usakinishaji.' if sw else
                         'FFmpeg unavailable. Check installation.' if shareable else 'FFmpeg unavailable. '+str(exc))
            if intel_mode() and not shareable:
                lines.append('Kagua /usr/local/bin/ffmpeg au PATH ya Blender. Anzisha Blender tena.' if sw else
                             'Check /usr/local/bin/ffmpeg or Blender’s PATH. Restart Blender.')
    if whisper_path():
        lines.append('Whisper CLI imepatikana' if sw else 'Whisper CLI found')
    else:
        lines.append('Whisper CLI haipo. Tumia LRC kwa Hadithi.' if sw else 'No Whisper CLI. Use LRC for Story.')
    if intel_mode():
        lines.append('Hali ya Intel. Jaribu 720p, sampuli 4 na watazamaji 4.' if sw else
                     'Intel mode. Try 720p, 4 samples and 4 spectators.')
    return ' • '.join(lines)


def setup_report(opts):
    """Generate diagnostics from controlled fields, never the UI result or file paths."""
    import sys
    bl_info = sys.modules[__package__].bl_info
    sw = opts.ui_language == 'SW'
    system = platform.system()
    arch = platform.machine().lower()
    samples,crowd = budget(opts)
    return dict(schema=1, language='SW' if sw else 'EN', rhythmscape=bl_info['version'],
                blender=bpy.app.version, system=system if system in ('Darwin','Windows','Linux') else 'other',
                architecture=arch if arch in ('x86_64','amd64','arm64','aarch64','i386','i686') else 'other',
                logical_cpus=os.cpu_count(), requested_profile=opts.budget,
                effective_profile=effective_profile(opts), samples=samples, spectators=crowd,
                diagnostics=checks(sw,shareable=True))


class ExportSetup(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = 'rhythmscape.export_setup'
    bl_label = 'Save setup report'
    bl_description = 'Run local checks and save a new JSON file without media or personal paths'
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default='*.json',options={'HIDDEN'})

    def invoke(self,ctx,event):
        self.filepath='RhythmScape-setup.json'
        ctx.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self,ctx):
        import json
        opts=ctx.window_manager.rhythmscape
        sw=opts.ui_language=='SW'
        if progress.wait_message(sw) or not self.filepath.strip():
            return {'CANCELLED'}
        created=None
        try:
            raw=bpy.path.abspath(self.filepath)
            path=Path(raw)
            if not os.path.basename(raw).strip() or path.is_dir():
                raise IsADirectoryError()
            if path.suffix.lower()!='.json':
                path=Path(str(path)+'.json')
            if not stat.S_ISDIR(path.parent.stat().st_mode):
                raise NotADirectoryError()
            if path.exists():
                raise FileExistsError()
            payload=json.dumps(setup_report(opts),indent=2,ensure_ascii=False)
            with path.open('x',encoding='utf8') as stream:
                created=os.fstat(stream.fileno())
                stream.write(payload+'\n')
                stream.flush()
                os.fsync(stream.fileno())
        except (OSError,ValueError) as exc:
            if created is not None:
                try:
                    if os.path.samestat(created,path.lstat()):
                        path.unlink()
                except OSError:
                    pass  # The drive may have disconnected during the write.
            code=getattr(exc,'errno',None)
            if isinstance(exc,(FileExistsError,IsADirectoryError)):
                message='Chagua jina jipya la ripoti.' if sw else 'Choose a new report filename.'
            elif isinstance(exc,(FileNotFoundError,NotADirectoryError)) or code in (errno.ENODEV,errno.EIO,errno.ENXIO):
                message='Unganisha diski au chagua folda iliyopo.' if sw else 'Reconnect the drive or choose an existing folder.'
            elif isinstance(exc,PermissionError) or code==errno.EROFS:
                message='Chagua folda yenye ruhusa ya kuandika.' if sw else 'Choose a writable folder for the report.'
            elif code in (errno.ENOSPC,getattr(errno,'EDQUOT',-1)):
                message='Ongeza nafasi kwenye diski au chagua diski nyingine.' if sw else 'Free disk space or choose another drive.'
            else:
                message='Imeshindikana kuhifadhi ripoti. Jaribu folda nyingine.' if sw else 'Could not save report. Try another folder.'
            self.report({'WARNING'},message)
            return {'CANCELLED'}
        self.report({'INFO'},'Ripoti imehifadhiwa kwenye kompyuta yako.' if sw else 'Setup report saved locally.')
        return {'FINISHED'}


class CheckSetup(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = 'rhythmscape.check_setup'
    bl_label = 'Check setup'

    def execute(self,ctx):
        opts=ctx.window_manager.rhythmscape
        from .delivery import output_path, check_publication, publication_error, check_destination
        sw = opts.ui_language == 'SW'
        dependencies = checks(sw)
        level = {'WARNING'}
        try:
            if not opts.output.strip():
                raise ValueError('Chagua njia ya MP4.' if sw else 'Choose an MP4 path.')
            selected = output_path(ctx.scene, opts.output, sw=sw)
            check_destination(selected, sw)
            folder = selected.parent
            check_publication(folder, sw)
            free = shutil.disk_usage(folder).free / (1024 ** 3)
            status = (f'Jaribio la folda limefaulu. Nafasi iliyobaki {free:.2f} GiB' if sw else
                      f'Output folder test passed. {free:.2f} GiB free')
            status += '\n' + ('MP4 iliyochaguliwa • ' if sw else 'Selected MP4 • ') + str(selected)
            if ctx.scene.get('rs_output'):
                master = output_path(ctx.scene, sw=sw)
                if os.path.realpath(master) != os.path.realpath(selected):
                    warning = ('Mradi ulioundwa unatumia njia tofauti. Folda iliyochaguliwa pekee imekaguliwa.'
                               if sw else 'Master uses a different path. Only the selected folder was tested.')
                    status = warning + '\n' + status + '\n' + ('Njia ya mradi • ' if sw else 'Master MP4 • ') + str(master)
                    level = {'WARNING'}
                else:
                    level = {'INFO'}
            else:
                level = {'INFO'}
        except ValueError as exc:
            status = str(exc)
        except OSError as exc:
            status = publication_error(exc, sw)
        opts.result = status + ' • ' + dependencies
        self.report(level, opts.result)
        return {'FINISHED'}


def native_audio_duration(movie, sw=False):
    """Read stream metadata on a private timeline with 1/120 s resolution."""
    probe = bpy.data.scenes.new('RhythmScape audio check')
    sound = None
    try:
        probe.render.fps = 120
        probe.render.fps_base = 1
        editor = probe.sequence_editor_create()
        strips = editor.strips if hasattr(editor, 'strips') else editor.sequences
        strip = strips.new_sound('Preview audio', str(movie), 1, 1)
        sound = strip.sound
        # A video without audio may still produce a one-frame SOUND strip.
        if not sound or sound.samplerate <= 0 or sound.channels == 'INVALID':
            raise ValueError('Missing audio')
        return strip.frame_duration / 120
    except (ValueError, RuntimeError, OSError) as exc:
        raise ValueError('Blender haikuweza kusoma sauti ya onyesho. Angalia FFmpeg.' if sw else
                         'Could not read preview audio in Blender. Check FFmpeg setup.') from exc
    finally:
        bpy.data.scenes.remove(probe)
        if sound and not sound.users:
            bpy.data.sounds.remove(sound)


def validate_preview(movie, expected, audio, *, through=None, fps=30, sw=False):
    """Check the private draft before exposing a numbered file to the user."""
    from .delivery import complete_mp4_boxes
    if not complete_mp4_boxes(movie):
        raise ValueError('Faili ya MP4 ya hakiki haijakamilika. Kagua nafasi ya diski na ujaribu tena.' if sw else
                         'Incomplete preview MP4. Check disk space and retry.')
    native = False
    try:
        exe = ffmpeg()
    except ValueError:
        native = True
        # A packed project can still render using Blender alone.
        try:
            clip = bpy.data.movieclips.load(str(movie), check_existing=False)
        except (RuntimeError, OSError) as exc:
            raise ValueError('Blender imeshindwa kusoma video ya hakiki.' if sw else
                             'Blender could not decode preview video.') from exc
        try:
            frames = clip.frame_duration
        finally:
            bpy.data.movieclips.remove(clip)
        if audio:
            duration = native_audio_duration(movie, sw)
    else:
        command = [exe, '-nostdin', '-v', 'error', '-xerror', '-threads', '1',
                   '-i', str(movie), '-map', '0:v:0']
        # Keep video progress separate from the short mono PCM sample stream.
        command.extend(['-vsync', '0', '-progress', 'pipe:2', '-f', 'null', '-'])
        if audio:
            command.extend(['-map', '0:a:0', '-ac', '1', '-ar', '8000',
                            '-t', str(expected/fps + .1), '-f', 's16le', 'pipe:1'])
        try:
            result = subprocess.run(command, capture_output=True, timeout=30)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('Muda wa kukagua hakiki umeisha. Jaribu tena kompyuta ikiwa haina shughuli nyingi.' if sw else
                             'Preview verification timed out. Retry when the computer is idle.') from exc
        counts = [line.split(b'=',1)[1].strip() for line in result.stderr.splitlines()
                  if line.startswith(b'frame=')]
        if result.returncode or not counts or not counts[-1].isdigit():
            if sw:
                media = 'video na sauti' if audio else 'video'
                raise ValueError(f'Imeshindikana kusoma {media} ya hakiki. Kagua faili na ujaribu tena.')
            reason = 'video and audio' if audio else 'video'
            raise ValueError('Could not decode preview ' + reason + '. Check the soundtrack and retry.')
        frames = int(counts[-1])
        if audio:
            duration = len(result.stdout)/16000
    if audio:
        required = expected if through is None else through
        # Allow Blender frame rounding and one AAC block, but never publish
        # a preview with a long audio-only tail after the picture ends.
        # Use the longer AAC block of the two common rates (44.1/48 kHz).
        # Blender's metadata probe rounds to a 120 Hz timeline.
        tolerance = 1/fps + 1024/44100 + (0.5/120 if native else 0)
        if duration > expected/fps + tolerance:
            raise ValueError('Sauti inaendelea baada ya mwisho wa video. Hakiki muda wa sauti na ujaribu tena.' if sw else
                             'Preview audio extends beyond the video. Check soundtrack timing and retry.')
        if duration + tolerance < required/fps:
            raise ValueError('Sauti ya onyesho imekatika mapema. Jaribu tena.' if sw else
                             'Incomplete preview audio. Check the soundtrack and retry.')
    if frames != expected:
        raise ValueError(f'Hakiki haijakamilika (fremu {frames} kati ya {expected}). Kagua nafasi ya diski na ujaribu tena.' if sw else
                         f'Incomplete preview ({frames} of {expected} frames). Check disk space and retry.')
    return native


def _active_strips(group, start, stop, *, bounds=False):
    """Yield visible timeline intervals clipped by every enclosing meta strip."""
    strips = group.strips if hasattr(group, 'strips') else group.sequences
    for strip in strips:
        if strip.mute or group.channels[strip.channel].mute:
            continue
        first = max(start, strip.frame_final_start)
        end = min(stop, strip.frame_final_end)
        if first >= end:
            continue
        yield (strip, first, end) if bounds else (strip, end)
        if strip.type == 'META':
            yield from _active_strips(strip, first, end, bounds=bounds)


def _movie_readable(source, frames=1):
    """Count decoded frames without synthesizing duplicates. Preserve Blender-only playback without a local CLI."""
    try:
        if not source.is_file() or not source.stat().st_size:
            return False
        with source.open('rb') as stream:
            if not stream.read(1):
                return False
    except OSError:
        return False
    try:
        exe = ffmpeg()
    except ValueError:
        return True
    try:
        result = subprocess.run(
            [exe, '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe',
             '-i', str(source), '-map', '0:V:0', '-frames:v', str(frames), '-vsync', '0', '-vf', 'scale=2:2',
             '-pix_fmt', 'gray', '-threads', '1', '-f', 'rawvideo', 'pipe:1'],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10)
    except subprocess.TimeoutExpired:
        # Distinguish an inconclusive probe from a confirmed decode failure.
        return None
    except OSError:
        # Preserve Blender-only playback when the CLI cannot launch.
        return True
    return result.returncode == 0 and len(result.stdout) == 4 * frames


class MissingOpening(ValueError):
    """An unavailable generated opening, distinct from other strip failures."""


def _check_driver_inputs(strip, curves, sw):
    """Resolve single-property inputs without evaluating driver expressions."""
    import re
    for curve in curves:
        driver = curve.driver
        for variable in driver.variables:
            if variable.type != 'SINGLE_PROP':
                continue
            if driver.type == 'SCRIPTED' and not re.search(
                    r'\b' + re.escape(variable.name) + r'\b', driver.expression):
                continue
            target = variable.targets[0]
            if getattr(target, 'use_fallback_value', False):
                continue
            if target.id and target.data_path:
                try:
                    target.id.path_resolve(target.data_path, False)
                    continue
                except (ValueError, AttributeError, TypeError, KeyError):
                    pass
            message = ('Rejesha sifa inayokosekana au rekebisha kigezo kwenye Drivers Editor.'
                       if sw else 'Restore the missing property or repair the variable in the Drivers Editor.')
            raise ValueError(f'{strip.name} / {variable.name} — {message}')


def check_movies(scene, sw=False, *, start=None, stop=None, cache=None, verified=None, notices=None, timed_out=None):
    """Check movies and image strips needed by the requested frame range."""
    from bpy import path as paths
    if not scene.sequence_editor or not scene.render.use_sequencer:
        return
    first = scene.frame_start if start is None else start
    end = scene.frame_end + 1 if stop is None else stop
    checked = {}
    if timed_out is None:
        timed_out = set()
    missing_opening = None
    decoded = set()
    animation = getattr(scene, 'animation_data', None)
    drivers = [c for c in animation.drivers if not c.mute and
               c.data_path.startswith('sequence_editor.')] if animation else []
    for strip, begin, limit in _active_strips(scene.sequence_editor, first, end, bounds=True):
        relevant = []
        if drivers:
            prefix = strip.path_from_id()
            relevant = [c for c in drivers if c.data_path.startswith((prefix + '.', prefix + '['))]
        if not relevant and strip.type not in {'MOVIE', 'IMAGE'}:
            continue
        if cache is not None:
            from .delivery import cached_frame
            render = scene.render
            # Only decode through the last frame Blender still needs to render.
            while limit > begin:
                path = cache / f'f{limit-1:06d}.png'
                if path.is_symlink() or not cached_frame(path, render.resolution_x, render.resolution_y, verified):
                    break
                limit -= 1
            if limit == begin:
                continue
        if relevant:
            _check_driver_inputs(strip, relevant, sw)
        if strip.type not in {'MOVIE', 'IMAGE'}:
            continue
        if strip.type == 'IMAGE':
            import imbuf
            directory = Path(paths.abspath(strip.directory, library=scene.library))
            message = ('Picha haipatikani au haisomeki. Rejesha faili au uunganishe tena kwenye Sequencer'
                       if sw else 'Image unavailable or unreadable. Restore the file or relink it in the Sequencer')
            # The last frame is known to be uncached. Earlier gaps can be sparse.
            frames = (limit-1,) if len(strip.elements) == 1 else range(begin, limit)
            for frame in frames:
                if cache is not None and frame < limit-1:
                    path = cache / f'f{frame:06d}.png'
                    if not path.is_symlink() and cached_frame(path, render.resolution_x, render.resolution_y, verified):
                        continue
                element = strip.strip_elem_from_frame(frame)
                if element is None:
                    raise ValueError(f'{message} — {strip.name} ({frame})')
                source = directory / element.filename
                if source in decoded:
                    continue
                try:
                    if source.is_file() and imbuf.load(str(source)):
                        decoded.add(source)
                        continue
                except (OSError, ValueError, RuntimeError):
                    pass
                raise ValueError(f'{message} — {source} ({frame})')
            continue
        source = Path(paths.abspath(strip.filepath, library=scene.library))
        # Generated 30 fps intros play one source frame per timeline frame.
        # Leave arbitrary user strips (including retimed footage) on the quick probe.
        frames = 1
        if (strip.name == 'Opening flight' and abs(strip.fps - 30) <= .01
                and not strip.use_reverse_frames and not getattr(strip, 'retiming_keys', ())):
            frames = max(1, min(1800, strip.frame_duration, limit - strip.frame_start))
        # A second strip of the same slow file should not stall this check again.
        identity = os.path.abspath(source)
        if identity in timed_out:
            continue
        key = (identity, frames)
        if key not in checked:
            checked[key] = _movie_readable(source, frames)
            if checked[key] is None:
                timed_out.add(identity)
                warning = (f'Ukaguzi wa {identity} ulizidi sekunde 10. Blender itajaribu kusoma video.' if sw else
                           f'Checking {identity} took over 10 seconds. Blender will try to read the video.')
                if notices is None:
                    print('RhythmScape', warning, flush=True)
                elif warning not in notices:
                    notices.append(warning)
        if checked[key] is None or checked[key]:
            continue
        message = ('Video haipatikani au haisomeki. Rejesha faili au uunganishe tena kwenye Sequencer' if sw else
                   'Video unavailable or unreadable. Restore the file or relink it in the Sequencer')
        if strip.name == 'Opening flight':
            # An optional intro must never hide a second missing movie.
            missing_opening = MissingOpening(f'{message} — {source}')
            continue
        raise ValueError(f'{message} — {source}')
    if missing_opening is not None:
        raise missing_opening


def audio_through(editor, start, stop):
    """Required audio extent from preview start, with exclusive strip ends."""
    return max((end - start for strip, end in _active_strips(editor, start, stop)
                if strip.type == 'SOUND'), default=0)


def _strip_curves(animation):
    action = animation.action
    slot = getattr(animation, 'action_slot', None)
    if slot and getattr(action, 'is_action_layered', False):
        for layer in action.layers:
            for strip in layer.strips:
                bag = strip.channelbag(slot)
                if bag:
                    yield from bag.fcurves
    else:
        yield from action.fcurves


def _bake_transforms(draft, paths, scale):
    """Sample the composed motion before changing the draft canvas."""
    frames = range(draft.frame_start, draft.frame_end + 1)
    values = {path: [] for path in paths}
    with bpy.context.temp_override(scene=draft, view_layer=draft.view_layers[0]):
        for frame in frames:
            draft.frame_set(frame)
            evaluated = draft.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for path in values:
                values[path].append(evaluated.path_resolve(path) * scale)
        draft.frame_set(frames.start)
    # A driver with frame as input maps each rendered frame to its sampled
    # value. Drivers belong to the draft, unlike shared NLA actions.
    for path, samples in values.items():
        draft.driver_remove(path)
        curve = draft.driver_add(path)
        curve.driver.expression = 'frame'
        for modifier in list(curve.modifiers):
            curve.modifiers.remove(modifier)
        for frame, value in zip(frames, samples):
            curve.keyframe_points.insert(frame, value, options={'FAST'})
        curve.update()


def _scale_animation(draft, strips, scale, temporary):
    animation = draft.animation_data
    if scale == 1 or not animation:
        return
    paths = set()
    for strip in strips:
        props = ['offset_x', 'offset_y']
        if strip.type == 'MOVIE':
            props.extend(('scale_x', 'scale_y'))
        paths.update(strip.transform.path_from_id(prop) for prop in props)
    from .delivery import _mix_curves
    active = [c for c in _mix_curves(animation) if c.data_path in paths and not c.mute]
    if not active:
        return
    if animation.nla_tracks or any(c.modifiers or c.driver for c in active):
        _bake_transforms(draft, {c.data_path for c in active}, scale)
        return
    if not animation.action:
        return

    # Scene.copy shares actions. Edit only an isolated copy of the active slot.
    slot = getattr(animation, 'action_slot', None)
    action = animation.action.copy()
    temporary.append(action)
    action.use_fake_user = False
    animation.action = action
    if slot:
        animation.action_slot = next(s for s in action.slots if s.identifier == slot.identifier)
    for curve in _strip_curves(animation):
        if curve.data_path not in paths:
            continue
        for key in curve.keyframe_points:
            left, right = key.handle_left.y, key.handle_right.y
            key.co.y *= scale
            key.handle_left.y = left * scale
            key.handle_right.y = right * scale
        for point in curve.sampled_points:
            point.co.y *= scale
        curve.update()


def _render_preview(draft, sw):
    """Keep render callbacks independent of the UI and the master export job."""
    from time import monotonic
    from .progress import eta
    started = monotonic()
    total = draft.frame_end - draft.frame_start + 1
    label = 'Onyesho' if sw else 'Preview'
    last = 0

    def report(scene, *_):
        nonlocal last
        if scene != draft:
            return
        done = scene.frame_current - scene.frame_start + 1
        if done <= last or (done not in (1, total) and done % 10):
            return
        last = done
        elapsed = monotonic() - started
        timing = f'{elapsed:.2f} s'
        if 1 < done < total:
            timing = eta(elapsed * (total-done)/done, sw)
        print(f'RhythmScape {label} {done}/{total} • {timing}', flush=True)

    handlers = bpy.app.handlers.render_post
    handlers.append(report)
    try:
        return bpy.ops.render.render('EXEC_DEFAULT', animation=True, scene=draft.name)
    finally:
        if report in handlers:
            handlers.remove(report)


def preview_bounds(source, frame, around=False):
    """Inclusive master frames for the preview panel and the renderer."""
    start=max(source.frame_start,min(frame,source.frame_end))
    if around:
        start=max(source.frame_start,start-30)
    return start,min(source.frame_end,start+59)


@contextmanager
def preview_folder(parent, sw, notices):
    folder=None
    try:
        folder=tempfile.mkdtemp(prefix='RhythmScape-preview-',dir=parent)
        yield folder
    except OSError as exc:
        if exc.errno in (errno.ENOSPC,getattr(errno,'EDQUOT',-1)):
            message='Ongeza nafasi kwenye diski ya video.' if sw else 'Free space on the preview drive.'
        elif isinstance(exc,PermissionError) or exc.errno==errno.EROFS:
            message='Chagua folda yenye ruhusa ya kuandika.' if sw else 'Choose a writable preview folder.'
        else:
            message='Unganisha tena diski au chagua folda nyingine.' if sw else 'Reconnect the preview drive or choose another folder.'
        raise ValueError(message) from exc
    finally:
        if folder:
            try:
                shutil.rmtree(folder)
            except FileNotFoundError:
                pass
            except OSError:
                warning=('Imeshindikana kufuta folda ya muda ya onyesho.' if sw else
                         'Could not remove the temporary preview folder.')
                print(warning,folder)
                if notices is not None:
                    notices.append(warning)


class PreviewNotices(list):
    """Carry the verified identity through both standard and transition previews."""
    identity = ''


def preview(source, sw=False, *, notices=None, around=False, concert_start=None):
    message = progress.wait_message(sw)
    if message:
        raise ValueError(message)
    from .delivery import output_path
    output = output_path(source, sw=sw)
    if not output.parent.is_dir():
        raise ValueError('Unganisha diski ya video kwanza.' if sw else 'Reconnect the output drive first')
    from .delivery import check_publication
    check_publication(output.parent, sw)
    copies=[]
    temporary_actions=[]
    try:
        draft=source.copy()
        copies.append(draft)
        draft.name='RhythmScape preview'
        # A copied job ID would let preview callbacks finish a pending export.
        if 'rs_id' in draft:
            del draft['rs_id']
        editor=draft.sequence_editor
        start,last=preview_bounds(source,source.frame_current,around)
        draft.use_preview_range=False
        draft.frame_start=start
        draft.frame_end=last
        draft.frame_step=1
        timed_out = set()
        try:
            check_movies(source, sw, start=start, stop=draft.frame_end+1, notices=notices, timed_out=timed_out)
        except MissingOpening as exc:
            # Only a transition preview may omit unavailable intro pre-roll.
            # Keep the original end so no additional footage is required.
            if notices is None or concert_start is None or not start < concert_start <= source.frame_current:
                raise
            check_movies(source, sw, start=concert_start, stop=draft.frame_end+1, notices=notices, timed_out=timed_out)
            start = draft.frame_start = concert_start
            notices.append((f'Hakiki imeanza fremu {start} bila utangulizi. ' if sw else
                            f'Preview starts at frame {start} without the intro. ') + str(exc))
        # Scene strips have an exclusive end. A return cut can reuse the
        # same isolated scene at a different point on the master timeline.
        concerts = {}
        strips = [strip for strip, _ in _active_strips(editor, start, draft.frame_end+1)
                  if strip.type in {'SCENE', 'MOVIE', 'META'}]
        for strip in strips:
            if strip.type != 'SCENE' or not strip.scene:
                continue
            original = strip.scene
            if original not in concerts:
                child = original.copy()
                copies.append(child)
                child.eevee.taa_render_samples = 1
                child.render.use_motion_blur = False
                concerts[original] = child
            strip.scene = concerts[original]
        r=draft.render
        scale=min(1,640/max(r.resolution_x,r.resolution_y))
        _scale_animation(draft, strips, scale, temporary_actions)
        # Offsets are output pixels at every level. Movie textures also
        # retain their source dimensions when the preview canvas shrinks.
        for strip in strips:
            transform = strip.transform
            if strip.type == "MOVIE":
                transform.scale_x *= scale
                transform.scale_y *= scale
            transform.offset_x *= scale
            transform.offset_y *= scale
        # Scene strips render at their own resolution. Keep the source-to-canvas
        # ratio intact and avoid rendering full-size concerts for small previews.
        for scene in copies:
            settings = scene.render
            settings.resolution_x = max(4, 2*round(settings.resolution_x*scale/2))
            settings.resolution_y = max(4, 2*round(settings.resolution_y*scale/2))
        r.resolution_percentage=100
        r.image_settings.file_format='FFMPEG'
        r.ffmpeg.format='MPEG4'
        r.ffmpeg.codec='H264'
        r.ffmpeg.audio_codec='AAC'
        r.ffmpeg.use_autosplit=False
        r.use_file_extension=True
        with preview_folder(output.parent,sw,notices) as folder:
            for attempt in range(2):
                movie=Path(folder)/f'preview-{attempt}.mp4'
                r.filepath=str(movie)
                if attempt:
                    for scene in copies:
                        scene.render.threads_mode='FIXED'
                        scene.render.threads=1
                result=_render_preview(draft, sw)
                if 'FINISHED' not in result:
                    message='Onyesho halikukamilika' if sw else 'Preview did not finish'
                    raise ValueError(message+' ('+', '.join(sorted(result))+')')
                # Avoid retrying a render if the destination disappeared.
                Path(folder).stat()
                if movie.is_file() and movie.stat().st_size:
                    break
                print(f'RhythmScape preview attempt {attempt+1}: {result}, '
                      f'frames {start}-{draft.frame_end}, no nonempty MP4', flush=True)
            else:
                raise ValueError('Hakuna MP4 baada ya majaribio mawili. Angalia nafasi ya diski na ujumbe wa Blender.'
                                 if sw else 'No preview MP4 after two attempts. Check disk space and Blender console.')
            through = audio_through(editor, start, draft.frame_end+1)
            rendered = movie.lstat()
            native = validate_preview(movie, draft.frame_end-start+1, through > 0,
                             through=through, fps=r.fps/r.fps_base, sw=sw)
            if native and notices is not None:
                notices.append('Blender imekagua muda pekee. Sakinisha FFmpeg kwa ukaguzi kamili.' if sw else
                               'Blender checked duration only. Install FFmpeg for full decoding.')
            target, stamp = publish_preview(movie, output, start, sw, rendered=rendered)
    finally:
        for scene in copies:
            bpy.data.scenes.remove(scene)
        for action in temporary_actions:
            if not action.users:
                bpy.data.actions.remove(action)
    if not confirm_preview(target, stamp, sw):
        raise missing_preview(sw)
    if isinstance(notices, PreviewNotices):
        from .delivery import export_identity
        notices.identity = export_identity(stamp)
    return target


def preview_save_error(exc, sw):
    if exc.errno in (errno.EIO,errno.ENODEV,errno.ENXIO,getattr(errno,'ESTALE',-1),
                     getattr(errno,'ENOTCONN',-1),errno.ETIMEDOUT):
        return ValueError('Unganisha tena diski na ukague folda ya video kabla ya kujaribu tena.' if sw else
                          'Reconnect the drive and check the output folder before retrying.')
    from .delivery import publication_error
    return ValueError(publication_error(exc, sw))


def confirm_preview(target, stamp, sw=False):
    """Compare identity and size without following a replacement symlink."""
    try:
        current = target.lstat()
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise preview_save_error(exc,sw) from exc
    if not os.path.samestat(current, stamp) or current.st_size != stamp.st_size or current.st_mtime_ns != stamp.st_mtime_ns:
        raise ValueError('Onyesho limebadilika. Chagua folda nyingine.' if sw else
                         'Preview changed during saving. Choose a different folder.')
    return True


def publish_preview(movie, output, start, sw=False, *, rendered=None):
    # Keep the identity observed before decoding across all publication attempts.
    stamp = movie.lstat() if rendered is None else rendered
    if not stat.S_ISREG(stamp.st_mode) or not stamp.st_size:
        raise missing_preview(sw)
    losses = 0
    for n in range(1000):
        target = output.with_name(f'{output.stem}-preview-{start}-{n:03}.mp4')
        if not confirm_preview(movie, stamp, sw):
            raise missing_preview(sw)
        try:
            os.link(movie, target)
        except FileExistsError:
            continue
        except OSError as exc:
            raise preview_save_error(exc,sw) from exc
        if confirm_preview(target, stamp, sw):
            return target, stamp
        losses += 1
        if losses == 2:
            break
    if losses:
        raise missing_preview(sw)
    raise ValueError('Hamisha maonyesho ya zamani kutoka kwenye folda.' if sw else
                     'Move older previews out of the output folder')


def missing_preview(sw):
    return ValueError('Onyesho halipatikani. Jaribu folda nyingine ya ndani.' if sw else
                      'Preview disappeared during saving. Try a different local folder.')


def next_cue(scene, *, previous=False):
    """Master action markers already include the intro offset."""
    first = scene.frame_start if previous else max(scene.frame_start, scene.frame_current + 1)
    last = min(scene.frame_end, scene.frame_current - 1) if previous else scene.frame_end
    points = {m.frame for m in scene.timeline_markers
              if m.name.startswith('Action • ') and first <= m.frame <= last}
    if scene.sequence_editor:
        for strip, end in _active_strips(scene.sequence_editor, scene.frame_start, last+1):
            if strip.type == 'SCENE' and first <= strip.frame_final_start < end:
                points.add(strip.frame_final_start)
    return (max if previous else min)(points, default=None)


class NextCue(progress.RequiresIdle, bpy.types.Operator):
    bl_idname='rhythmscape.next_cue'
    bl_label='Jump to action or location'
    previous: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})

    def execute(self, ctx):
        frame = next_cue(ctx.scene,previous=self.previous)
        if frame is None:
            sw = ctx.window_manager.rhythmscape.ui_language == 'SW'
            self.report({'INFO'}, 'Hakuna mabadiliko mengine' if sw else 'No more actions or locations')
            return {'CANCELLED'}
        ctx.scene.frame_set(frame)
        return {'FINISHED'}


@bpy.app.handlers.persistent
def clear_preview_history(*args):
    for manager in bpy.data.window_managers:
        opts = manager.rhythmscape
        if any(path and path in opts.result for path in (opts.last_preview, opts.last_export)):
            opts.result = ''
        opts.last_preview_stamp = ''
        opts.last_preview = opts.last_export = opts.last_export_stamp = ''


def preview_warning(movie, sw, identity=''):
    try:
        info = movie.lstat()
    except PermissionError:
        return 'Kagua ruhusa za folda ya hakiki.' if sw else 'Check preview folder permissions.'
    except OSError:
        return (f'Hakiki haipatikani. Kagua diski au unda hakiki mpya. {movie.name}' if sw else
                f'Preview unavailable. Check the drive or make a new preview. {movie.name}')
    if not stat.S_ISREG(info.st_mode) or not info.st_size:
        return 'Faili ya hakiki si halali. Unda nyingine.' if sw else 'Invalid preview file. Make a new preview.'
    if identity:
        from .delivery import export_identity
        if export_identity(info) != identity:
            return ('Faili ya hakiki imebadilika. Ikague kabla ya kuitumia.' if sw else
                    'Preview file changed since verification. Check it before use.')
    return ''


def open_preview_folder(filename, sw=False, *, exported=False, identity=''):
    """Check on click to avoid polling removable drives on every panel redraw."""
    movie = Path(filename)
    folder = movie.parent
    if not movie.is_absolute() or not folder.is_dir():
        if exported:
            raise ValueError(f'Unganisha diski ya MP4. {folder}' if sw else f'Reconnect the MP4 drive. {folder}')
        raise ValueError((f'Folda haipatikani. Unganisha diski au unda hakiki mpya. {folder}' if sw else
                          f'Folder unavailable. Reconnect the drive or make a new preview. {folder}'))
    try:
        if 'FINISHED' not in bpy.ops.wm.path_open(filepath=str(folder)):
            raise RuntimeError('Folder launch cancelled')
    except (OSError, RuntimeError) as exc:
        if exported:
            raise ValueError('Tumia Nakili njia ya MP4.' if sw else 'Cannot open folder. Use Copy MP4 path.') from exc
        raise ValueError(f'Imeshindikana kufungua folda. Tumia Nakili njia ya hakiki. {folder}' if sw else
                         f'Cannot open folder. Use Copy preview path. {folder}') from exc
    if not exported:
        return preview_warning(movie, sw, identity)
    # The operator checks the published MP4 identity after launch.


class CopyPreviewPath(bpy.types.Operator):
    exported: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})
    bl_idname = 'rhythmscape.copy_preview_path'
    bl_label = 'Copy preview path'
    bl_description = 'Copy the full file path, even if the drive is offline'

    def execute(self, ctx):
        manager = ctx.window_manager
        opts = manager.rhythmscape
        sw = opts.ui_language == 'SW'
        exported = getattr(self,'exported',False)
        filename = opts.last_export if exported else opts.last_preview
        if exported and not filename:
            self.report({'WARNING'}, 'Unda MP4 kwanza.' if sw else 'Export an MP4 first.')
            return {'CANCELLED'}
        if not filename:
            self.report({'WARNING'}, 'Unda hakiki kwanza.' if sw else 'Make a preview first.')
            return {'CANCELLED'}
        try:
            manager.clipboard = filename
            if manager.clipboard != filename:
                raise RuntimeError('Clipboard unavailable')
        except (OSError, RuntimeError, AttributeError, TypeError, ValueError):
            self.report({'WARNING'}, ('Imeshindikana kunakili. ' if sw else 'Could not copy. ')+filename)
            return {'CANCELLED'}
        if exported:
            from .delivery import export_warning
            warning = export_warning(opts, sw)
            message = 'Njia ya MP4 imenakiliwa.' if sw else 'MP4 path copied.'
            self.report({'WARNING'} if warning else {'INFO'}, (message+' '+warning).strip())
        else:
            warning = preview_warning(Path(filename), sw, getattr(opts,'last_preview_stamp',''))
            message = 'Njia ya hakiki imenakiliwa.' if sw else 'Preview path copied.'
            self.report({'WARNING'} if warning else {'INFO'}, (message+' '+warning).strip())
        return {'FINISHED'}


class PreviewFolder(bpy.types.Operator):
    exported: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})
    bl_idname = 'rhythmscape.preview_folder'
    bl_label = 'Open last preview folder'

    def execute(self, ctx):
        opts = ctx.window_manager.rhythmscape
        try:
            exported = getattr(self,'exported',False)
            path = opts.last_export if exported else opts.last_preview
            warning = open_preview_folder(path, opts.ui_language=='SW', exported=exported,
                                          identity=getattr(opts,'last_preview_stamp',''))
            if exported and not warning:
                from .delivery import export_warning
                warning = export_warning(opts, opts.ui_language=='SW')
        except (OSError, RuntimeError, ValueError) as exc:
            self.report({'WARNING'},str(exc))
            return {'CANCELLED'}
        if warning:
            self.report({'WARNING'},warning)
        return {'FINISHED'}


class Preview(progress.RequiresIdle, bpy.types.Operator):
    bl_idname='rhythmscape.preview'
    location_switch: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})
    around: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})
    bl_label='Preview up to 2 seconds'
    bl_description='Render a master timeline preview at up to 640 pixels. Blender waits for completion'

    def execute(self,ctx):
        try:
            opts=ctx.window_manager.rhythmscape
            sw=opts.ui_language=='SW'
            notices=PreviewNotices()
            if self.location_switch:
                from .locations import preview_transition
                target=preview_transition(ctx.scene,opts,sw,notices)
            else:
                target=preview(ctx.scene,sw,notices=notices,around=self.around)
        except Exception as exc:
            opts.result=str(exc)
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        opts.last_preview_stamp = notices.identity
        opts.last_preview = str(target)
        saved = ('Imehifadhiwa ' if sw else 'Saved ')+str(target)
        opts.result = '\n'.join([saved, *notices])
        self.report({'WARNING'} if notices else {'INFO'},opts.result)
        return {'FINISHED'}


def effective_profile(options):
    mode=getattr(options,'budget','CUSTOM')
    if mode=='AUTO':
        return 'LIGHT' if intel_mode() else 'CUSTOM'
    return mode


def profile_label(options, sw=False):
    if effective_profile(options)=='LIGHT':
        return 'Otomatiki · Nyepesi' if sw else 'Automatic · Light'
    return 'Otomatiki · Mipangilio yako' if sw else 'Automatic · Your settings'


def budget(options):
    """Resolve caps without modifying the artist's requested settings."""
    light=effective_profile(options)=='LIGHT'
    samples=int(options.samples)
    if light:
        return min(samples,4),min(options.crowd,4)
    return samples,options.crowd
