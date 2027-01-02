"""Checkpointed rendering for the original generated master."""
import os
import hashlib
import json
import errno
import shutil
import stat
import struct
from functools import lru_cache
import zlib
import subprocess
import tempfile
import uuid
from pathlib import Path
import bpy
from .pulse import ffmpeg
from . import progress


def check_destination(out, sw=False):
    """Inspect the name without creating, following or replacing the target."""
    try:
        current = out.lstat()
    except FileNotFoundError:
        current = None
    except OSError as exc:
        raise ValueError(publication_error(exc, sw)) from exc
    if current and stat.S_ISDIR(current.st_mode):
        raise ValueError('Umechagua folda. Weka jina la faili la .mp4.' if sw else
                         'Folder selected. Enter an .mp4 filename.')
    if out.suffix.lower() != '.mp4' or not out.stem.strip():
        raise ValueError('Chagua jina la faili linaloishia kwa .mp4.' if sw else
                         'Choose a filename ending in .mp4.')
    if current:
        raise ValueError('Jina hili tayari linatumika. Chagua jina jipya la MP4.' if sw else
                         'Name already in use. Choose a new MP4 filename.')
    if not out.parent.is_dir():
        raise ValueError('Chagua folda iliyopo kwa MP4.' if sw else
                         'Select an MP4 in an existing folder')


def validate_output(path, sw=False):
    out = Path(path)
    check_destination(out, sw)
    try:
        with tempfile.TemporaryFile(dir=out.parent):
            pass
    except OSError as exc:
        raise ValueError(publication_error(exc, sw)) from exc
    return out


def output_path(scene, path=None, *, sw=None):
    # Resolve Blender's // prefix against the owning project before comparing paths.
    value = scene['rs_output'] if path is None else path
    # Reject malformed selections before Blender or abspath can normalize them.
    if sw is not None and (not value.strip() or '\x00' in value or
                           value.endswith((os.sep, os.altsep or os.sep))):
        raise ValueError('Weka njia kamili yenye jina la faili la MP4.' if sw else
                         'Enter an output path including an MP4 filename.')
    library = getattr(scene, 'library', None)
    # UI comparisons can run before the first save. Writes need a real base.
    if sw is not None and value.startswith('//') and not library and not bpy.data.filepath:
        raise ValueError('Hifadhi mradi wa Blender kwanza au tumia njia kamili ya MP4.' if sw else
                         'Save the Blender project first or choose an absolute MP4 path.')
    return Path(os.path.abspath(bpy.path.abspath(value, library=library)))


def stored_path(scene, destination):
    """Keep derived paths portable when the local master uses Blender-relative paths."""
    if scene.get('rs_output', '').startswith('//') and not scene.library and bpy.data.filepath:
        return bpy.path.relpath(str(destination))
    return str(destination)


def job(scene, sw=False, *, numbered=False, resume=False):
    original = output_path(scene, sw=sw)
    out = copy_destination(original, sw) if numbered else validate_output(original, sw)
    r = scene.render
    if (scene.frame_start, scene.frame_end, scene.frame_step, r.fps, r.fps_base,
        r.resolution_percentage, scene.use_preview_range) != (1, scene['rs_end'], 1, 30, 1, 100, False):
        raise ValueError('Restore original timing and 100% resolution before resuming')
    folder = original.parent / (original.stem + '.frames-' + str(uuid.UUID(scene['rs_id'])))
    if folder.is_symlink():
        raise ValueError('Use a local frame folder')
    if numbered and not resume and not folder.is_dir():
        raise ValueError('Hakuna fremu zilizohifadhiwa.' if sw else 'No saved frame folder.')
    folder.mkdir(exist_ok=True)
    return out, folder


def _media_sources(scene, images, mismatch):
    from .studio import _active_strips
    if not scene.render.use_sequencer:
        return
    for strip, first, stop in _active_strips(scene.sequence_editor, 1, scene.frame_end+1, bounds=True):
        if not images and strip.type == 'MOVIE':
            yield strip, first, stop, Path(bpy.path.abspath(strip.filepath, library=scene.library))
        elif images and strip.type == 'IMAGE':
            directory = Path(bpy.path.abspath(strip.directory, library=scene.library))
            if len(strip.elements) == 1:
                yield strip, first, stop, directory / strip.elements[0].filename
                continue
            for frame in range(first, stop):
                element = strip.strip_elem_from_frame(frame)
                if element is None:
                    raise ValueError(mismatch)
                yield strip, frame, frame+1, directory / element.filename


def movie_inputs(scene, saved, mismatch, *, images=False):
    """Hash each visible source once per check without recording absolute paths."""
    movies = []
    digests = {}
    for strip, first, stop, path in _media_sources(scene, images, mismatch):
        before = None
        try:
            before = path.stat()
            if not stat.S_ISREG(before.st_mode):
                raise ValueError(mismatch)
            # Reuse only within this scan, including aliases in meta strips.
            key = (before.st_dev, before.st_ino, before.st_size,
                   before.st_mtime_ns, before.st_ctime_ns) if before.st_ino else path
            if key not in digests:
                digest = hashlib.sha256()
                with path.open('rb') as stream:
                    if not os.path.samestat(before, os.fstat(stream.fileno())):
                        raise ValueError(mismatch)
                    for chunk in iter(lambda: stream.read(1024*1024), b''):
                        digest.update(chunk)
                after = path.stat()
                if (not os.path.samestat(before, after) or before.st_size != after.st_size
                        or before.st_mtime_ns != after.st_mtime_ns
                        or before.st_ctime_ns != after.st_ctime_ns):
                    raise ValueError(mismatch)
                digests[key] = digest.hexdigest()
        except FileNotFoundError:
            # Resume separately checks sources for missing frames. Assembly
            # requires a complete PNG sequence even when footage is offline.
            # A source lost mid-check cannot be treated as already offline.
            if before is not None or saved is None:
                raise ValueError(mismatch) from None
            key = path
            digests[key] = None
        value = digests[key]
        if value is None:
            i = len(movies)
            if (not isinstance(saved, list) or i >= len(saved)
                    or not isinstance(saved[i], list) or len(saved[i]) != 6):
                raise ValueError(mismatch)
            value = saved[i][-1]
            if not isinstance(value, str) or len(value) != 64 or any(c not in '0123456789abcdef' for c in value):
                raise ValueError(mismatch)
        movies.append([strip.channel, first, stop, strip.frame_start, strip.use_reverse_frames, value])
    return movies


def modifier_settings(modifier):
    """Read modifier parameters without editor selection and expansion state."""
    settings = {'type': modifier.type}
    for prop in modifier.bl_rna.properties:
        name = prop.identifier
        if name in {'name', 'active', 'show_expanded', 'is_valid', 'rna_type'}:
            continue
        if prop.type in {'BOOLEAN', 'INT', 'FLOAT', 'ENUM', 'STRING'}:
            value = getattr(modifier, name)
            settings[name] = list(value) if getattr(prop, 'is_array', False) else value
    if modifier.type == 'ENVELOPE':
        settings['points'] = [(p.frame, p.min, p.max) for p in modifier.control_points]
    return settings


def clip_settings(strips):
    for clip in strips:
        if clip.mute:
            continue
        yield [clip.type, clip.frame_start, clip.frame_end, clip.action_frame_start,
               clip.action_frame_end, clip.scale, clip.repeat, clip.use_reverse,
               clip.blend_type, clip.extrapolation, clip.blend_in, clip.blend_out,
               [modifier_settings(m) for m in clip.modifiers]]
        if clip.type == 'META':
            yield from clip_settings(clip.strips)


def animation_controls(scene):
    """Record bindings and NLA controls, never their playhead-dependent outputs."""
    rows = []
    def clips(strips):
        for clip in strips:
            if clip.mute:
                continue
            rows.append([clip.type, clip.use_animated_influence, clip.use_animated_time,
                         clip.use_animated_time_cyclic,
                         [(c.data_path, curve_digest(c)) for c in clip.fcurves]])
            if clip.type == 'META':
                clips(clip.strips)

    animation = scene.animation_data
    if animation and scene.render.use_sequencer:
        for curve in animation.drivers:
            if not curve.data_path.startswith('sequence_editor.'):
                continue
            variables = []
            for var in curve.driver.variables:
                targets = []
                for target in var.targets:
                    ident = target.id
                    targets.append([target.id_type, ident.name_full if ident else None,
                                    target.data_path, target.bone_target, target.transform_type,
                                    target.transform_space, target.rotation_mode,
                                    getattr(target, 'context_property', None),
                                    getattr(target, 'use_fallback_value', False),
                                    getattr(target, 'fallback_value', None)])
                variables.append([var.name, var.type, targets])
            rows.append([curve.data_path, curve.array_index, variables])
        for track in animation.nla_tracks:
            if not track.mute:
                clips(track.strips)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def curve_digest(curve, effects=True):
    """Stream curve data so long baked animations do not expand the cache marker."""
    digest = hashlib.sha256()
    def add(values):
        digest.update(json.dumps(values, separators=(',', ':')).encode())

    add([curve.array_index, curve.mute, curve.extrapolation, curve.auto_smoothing])
    if effects:
        for modifier in curve.modifiers:
            add(modifier_settings(modifier))
        driver = curve.driver
        if driver:
            add([driver.type, driver.expression, driver.use_self])
    for key in curve.keyframe_points:
        add([list(key.co), key.interpolation, key.easing, key.amplitude, key.back,
             key.period, key.handle_left_type, list(key.handle_left),
             key.handle_right_type, list(key.handle_right)])
    for sample in curve.sampled_points:
        add(list(sample.co))
    return digest.hexdigest()


def strip_geometry(scene, *, legacy=False, effects=True, visuals=False):
    """Fingerprint strip settings independently of the playhead."""
    from .studio import _active_strips
    animation = scene.animation_data
    animated = {}
    if animation:
        for curve in _mix_curves(animation):
            animated.setdefault(curve.data_path, []).append(curve)
    rows = []
    if scene.render.use_sequencer:
        for strip, end in _active_strips(scene.sequence_editor, 1, scene.frame_end+1):
            if strip.type not in {'MOVIE', 'META'} and not (visuals and strip.type == 'IMAGE'):
                continue
            row = [strip.type, strip.channel, strip.frame_start, end]
            for owner, fields in (
                (strip.transform, ('offset_x', 'offset_y', 'scale_x', 'scale_y', 'rotation', 'origin')),
                (strip.crop, ('min_x', 'max_x', 'min_y', 'max_y')),
                (strip, ('blend_alpha', 'blend_type', 'color_multiply', 'color_saturation') if visuals else ()),
                (strip, ('use_flip_x', 'use_flip_y', 'animation_offset_start', 'animation_offset_end')),
            ):
                for field in fields:
                    if not hasattr(owner, field):
                        row.append(None)
                    elif (curves := animated.get(owner.path_from_id(field))):
                        row.append(None if legacy else [curve_digest(c, effects) for c in curves])
                    else:
                        value = getattr(owner, field)
                        row.append(list(value) if field == 'origin' else value)
            rows.append(row)
    if rows and animation and effects and not legacy:
        for track in animation.nla_tracks:
            if not track.mute:
                rows.append([track.is_solo, list(clip_settings(track.strips))])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def check_cache_inputs(scene, sound, folder, sw, *, initialize=False):
    """Bind new caches to stable inputs. Older unmarked frames remain usable."""
    marker = folder / 'inputs-v1.json'
    present = os.path.lexists(marker)
    if not present and (not initialize or any(folder.glob('f*.png'))):
        return
    mismatch = ('Fremu hazilingani na mradi. Rejesha mipangilio au chagua hifadhi mpya ya fremu.' if sw else
                'Frame cache does not match this project. Restore the inputs or choose New cache after edits.')
    editor = scene.sequence_editor
    strips = editor.strips_all if hasattr(editor, 'strips_all') else editor.sequences_all
    layout = sorted((strip.type, strip.channel, strip.frame_final_start, strip.frame_final_end)
                    for strip in strips)
    inputs = dict(resolution=[scene.render.resolution_x, scene.render.resolution_y],
                  frames=scene.frame_end, strips=layout,
                  audio=hashlib.sha256(sound.packed_file.data).hexdigest())
    legacy = json.dumps(inputs, sort_keys=True).encode()
    if not present:
        inputs['movies'] = movie_inputs(scene, None, mismatch)
        inputs['images'] = movie_inputs(scene, None, mismatch, images=True)
        inputs['geometry_v4'] = strip_geometry(scene, visuals=True)
        inputs["controls"] = animation_controls(scene)
        signature = json.dumps(inputs, sort_keys=True).encode()
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            staging = Path(tmp) / marker.name
            staging.write_bytes(signature)
            try:
                os.link(staging, marker)
                return
            except FileExistsError:
                pass
    if marker.is_symlink() or not marker.is_file():
        raise ValueError(mismatch)
    limit = len(legacy) + 256 + len(layout)*256
    # Multi-image strips record one digest per visible timeline frame.
    limit += sum(160 * max(0, min(scene.frame_end+1, strip.frame_final_end)
                           - max(1, strip.frame_final_start))
                 for strip in strips if strip.type == 'IMAGE' and len(strip.elements) > 1)
    with marker.open('rb') as stream:
        raw = stream.read(limit+1)
    if present and raw == legacy:
        return
    if len(raw)>limit:
        raise ValueError(mismatch)
    try:
        record = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError(mismatch) from None
    if not isinstance(record, dict) or 'movies' not in record:
        raise ValueError(mismatch)
    inputs['movies'] = movie_inputs(scene, record['movies'], mismatch)
    if 'images' in record:
        inputs['images'] = movie_inputs(scene, record['images'], mismatch, images=True)
    if 'geometry' in record:
        inputs['geometry'] = strip_geometry(scene, legacy=True)
    elif 'geometry_v2' in record:
        inputs['geometry_v2'] = strip_geometry(scene, effects=False)
    elif 'geometry_v4' in record:
        inputs['geometry_v4'] = strip_geometry(scene, visuals=True)
    elif 'geometry_v3' in record:
        inputs['geometry_v3'] = strip_geometry(scene)
    if "controls" in record:
        inputs["controls"] = animation_controls(scene)
    if raw != json.dumps(inputs, sort_keys=True).encode():
        raise ValueError(mismatch)


def complete(path, width, height):
    if not path.is_file() or path.stat().st_size < 45:
        return False
    with path.open('rb') as f:
        if f.read(8) != b'\x89PNG\r\n\x1a\n':
            return False
        first = True
        pixels = False
        while True:
            header = f.read(8)
            if len(header) != 8:
                return False
            size, kind = struct.unpack('>I4s', header)
            if first != (kind == b'IHDR'):
                return False
            if first and size != 13:
                return False
            crc = zlib.crc32(kind)
            remaining = size
            while remaining:
                chunk = f.read(min(remaining, 262144))
                if not chunk:
                    return False
                if first and chunk[:8] != struct.pack('>II', width, height):
                    return False
                crc = zlib.crc32(chunk, crc)
                remaining -= len(chunk)
            if f.read(4) != struct.pack('>I', crc):
                return False
            first = False
            if kind == b'IDAT' and size:
                pixels = True
            if kind == b'IEND':
                return pixels and not size and not f.read(1)


def cached_frame(path, width, height, verified=None):
    """Reuse successful CRC checks only within this resume attempt."""
    if verified is None:
        return complete(path, width, height)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode):
        return False
    stamp = (width, height, info.st_dev, info.st_ino, info.st_size,
             info.st_mtime_ns, info.st_ctime_ns)
    if verified.get(path) == stamp:
        return True
    if not complete(path, width, height):
        return False
    verified[path] = stamp
    return True


def prepare(scene, folder, repair, verified=None, *, gaps=None, sw=False):
    r = scene.render
    missing = 0
    damaged = []
    changed = 'Fremu imebadilika. Jaribu tena.' if sw else 'Cached frame changed. Retry resume.'

    def identity(info):
        # Rename can update ctime even when the contents are unchanged.
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns

    for i in range(1, scene.frame_end + 1):
        path = folder / f'f{i:06d}.png'
        try:
            info = path.lstat()
        except FileNotFoundError:
            info = None
        if info is not None:
            if stat.S_ISLNK(info.st_mode):
                raise ValueError('Unexpected frame link')
            if not stat.S_ISREG(info.st_mode):
                raise ValueError((f'Hamisha kipengee kinachozuia fremu {path.name} kisha uendelee. ' if sw else
                                  f'Move the item blocking frame {path.name}, then resume. ') + str(folder))
            memo = verified if verified and path in verified else None
            if cached_frame(path, r.resolution_x, r.resolution_y, memo):
                continue
            if repair:
                damaged.append((path, info))
        missing += 1
        if gaps is not None:
            gaps.add(i)
    if repair:
        # Finish scanning before quarantining any incomplete PNGs.
        for path, info in damaged:
            current = path.lstat()
            if identity(current) != identity(info) or current.st_ctime_ns != info.st_ctime_ns:
                raise ValueError(changed)
            partial = folder / (path.name + '.partial-' + uuid.uuid4().hex)
            path.rename(partial)
            moved = partial.lstat()
            if identity(moved) != identity(info):
                # A writer won the check-to-rename race. Restore exclusively,
                # leaving the moved file recoverable if the name is taken.
                if stat.S_ISREG(moved.st_mode):
                    try:
                        os.link(partial, path)
                    except OSError:
                        raise ValueError(f'{changed} {partial}') from None
                    partial.unlink()
                raise ValueError(changed)
        r.image_settings.file_format = 'PNG'
        r.image_settings.color_mode = 'RGB'
        r.image_settings.color_depth = '8'
        r.use_file_extension = True
        r.use_overwrite = r.use_placeholder = False
        r.filepath = stored_path(scene, folder / 'f######')
    return missing


_BLOCKS = ['-af', 'aresample=8000,asetnsamples=n=8000:p=0', '-ac', '1',
           '-c:a', 'pcm_s16le', '-f', 'framecrc']


def sample_count(rows):
    # One record per second plus a possible short tail. Sum decoded samples,
    # never timestamps, so an audio track with missing samples stays short.
    total = 0
    for row in rows:
        if row.startswith(b'#') or not row.strip():
            continue
        fields = row.split(b',')
        if len(fields) < 6 or fields[0].strip() != b'0':
            raise ValueError('Invalid audio record')
        count = int(fields[3])
        if not 0 < count <= 8000 or int(fields[4]) != 2*count:
            raise ValueError('Invalid decoded sample count')
        total += count
    return total


@lru_cache(maxsize=4)
def compact_supported(exe):
    # Exercise both filters, the muxer and partial-block handling once.
    try:
        result = subprocess.run([exe, '-nostdin', '-v', 'error', '-f', 'lavfi',
            '-i', 'anullsrc=r=8000:cl=mono:d=0.01', *_BLOCKS, '-'],
            capture_output=True, timeout=2)
        return result.returncode == 0 and sample_count(result.stdout.splitlines()) == 80
    except (OSError, subprocess.SubprocessError, ValueError):
        return False


def audio_check_path(folder):
    return folder / ('check.framecrc' if compact_supported(ffmpeg()) else 'check.pcm')


def verification_command(movie, pcm):
    output = _BLOCKS if pcm.suffix == '.framecrc' else ['-ac', '1', '-ar', '8000', '-f', 's16le']
    return [
            ffmpeg(), '-nostdin', '-v', 'error', '-xerror', '-threads', '2',
            '-progress', 'pipe:1', '-i', str(movie),
            '-map', '0:v:0', '-vsync', '0', '-f', 'null', '-',
            '-map', '0:a:0', *output, str(pcm)
        ]


def check_decode(returncode, stdout, pcm, expected, sw=False, cached=True):
    def reject(reason, sababu):
        if sw:
            raise ValueError(sababu + (' Fremu zimehifadhiwa. Jaribu Unganisha MP4 tena.' if cached else ''))
        raise ValueError(reason + (' Frames retained. Retry Assemble MP4.' if cached else ''))

    counts = [line.split(b'=', 1)[1].strip() for line in stdout.splitlines()
              if line.startswith(b'frame=')]
    if returncode or not counts or not counts[-1].isdigit() or not pcm.is_file():
        reject('Could not decode MP4 video and audio.', 'Video au sauti ya MP4 haikuweza kusomwa.')
    frames = int(counts[-1])
    if frames != expected:
        reject(f'Expected {expected} frames, found {frames}.',
               f'Zilitarajiwa fremu {expected}, zimepatikana {frames}.')
    # Allow one video frame of rounding plus an AAC packet of padding.
    if pcm.suffix == '.framecrc':
        try:
            with pcm.open('rb') as stream:
                samples = sample_count(stream)
        except ValueError:
            reject('Invalid audio verification data.', 'Taarifa za ukaguzi wa sauti si sahihi.')
    else:
        samples = pcm.stat().st_size // 2
    if abs(samples / 8000 - expected / 30) > 1/30 + 1024/48000:
        reject('Audio length does not match the timeline.',
               'Urefu wa sauti haulingani na muda wa video.')


def complete_mp4_boxes(movie):
    """Walk top-level MP4 boxes without reading the media payload."""
    with open(movie, 'rb') as stream:
        end = stream.seek(0, os.SEEK_END)
        offset = 0
        found = set()
        while offset < end:
            stream.seek(offset)
            header = stream.read(8)
            if len(header) != 8:
                return False
            size = int.from_bytes(header[:4], 'big')
            minimum = 8
            if size == 1:
                extended = stream.read(8)
                if len(extended) != 8:
                    return False
                size = int.from_bytes(extended, 'big')
                minimum = 16
            elif size == 0:
                size = end - offset
            if not minimum <= size <= end - offset:
                return False
            if size > minimum and header[4:] in (b'moov', b'mdat'):
                found.add(header[4:])
            offset += size
        return len(found) == 2


class IncompleteMP4(ValueError):
    """A structural failure that rechecking the same bytes cannot fix."""


def check_container(movie, sw=False, cached=True):
    if complete_mp4_boxes(movie):
        return
    if sw:
        reason = 'Faili ya MP4 haijakamilika. '
        action = 'Fremu zimehifadhiwa. Jaribu Unganisha MP4 tena.' if cached else 'Kagua nafasi ya diski na uunde video tena.'
    else:
        reason = 'Could not decode incomplete MP4. '
        action = 'Frames retained. Retry Assemble MP4.' if cached else 'Check disk space and render again.'
    raise IncompleteMP4(reason + action)


def check_verification(result, pcm, expected, sw, cached):
    # A full scratch volume can stop the audio check even for a valid MP4.
    if result.returncode and getattr(result, 'stderr', None) and storage_error(result, sw):
        if cached:
            raise ValueError('Nafasi haitoshi kwa uhakiki. Fremu zimehifadhiwa. Ongeza nafasi kisha ujaribu Unganisha MP4 tena.' if sw else
                             'Insufficient space for verification. Frames retained. Free space and retry Assemble MP4.')
        raise ValueError('Nafasi haitoshi kwa uhakiki. Ongeza nafasi kwenye diski ya video.' if sw else
                         'Insufficient space for verification. Free space on the output drive.')
    check_decode(result.returncode, result.stdout, pcm, expected, sw, cached)


def verify_movie(movie, expected, sw=False, cached=True):
    check_container(movie, sw, cached)
    with tempfile.TemporaryDirectory(dir=movie.parent) as folder:
        pcm = audio_check_path(Path(folder))
        result = subprocess.run(verification_command(movie, pcm), capture_output=True)
        check_verification(result, pcm, expected, sw, cached)


def movie_status(path, stamp):
    """True for a match, False for a mismatch, None when inaccessible."""
    try:
        current = path.lstat()
    except OSError:
        return None
    return (stat.S_ISREG(current.st_mode) and os.path.samestat(current, stamp)
            and current.st_size == stamp.st_size > 0
            and current.st_mtime_ns == stamp.st_mtime_ns)


def matches_movie(path, stamp):
    return movie_status(path, stamp) is True


def publication_error(exc, sw):
    if exc.errno == errno.ENAMETOOLONG or getattr(exc, 'winerror', None) == 206:
        return ('Fupisha jina la MP4 au njia ya folda.' if sw else
                'Shorten the MP4 filename or folder path.')
    if exc.errno == errno.ELOOP:
        return ('Chagua folda bila mzunguko wa viungo.' if sw else
                'Choose a folder without a symbolic link loop.')
    if isinstance(exc, (FileNotFoundError, NotADirectoryError)):
        return ('Unganisha diski au chagua folda iliyopo.' if sw else
                'Reconnect the drive or choose an existing output folder.')
    if isinstance(exc, PermissionError) or exc.errno == errno.EROFS:
        return ('Kagua ruhusa au chagua folda inayoruhusu kuandika.' if sw else
                'Check write permissions or choose a writable output folder.')
    if storage_error(exc, sw):
        return ('Ongeza nafasi kwenye diski ya video.' if sw else
                'Free space on the output drive or check your quota.')
    return ('Kagua ruhusa za folda au chagua folda ya ndani inayoruhusu hard links.' if sw else
            'Check folder permissions or choose a local folder with hard link support.')


def check_publication(folder, sw=False):
    """Exercise actual link creation before spending time rendering."""
    try:
        with tempfile.TemporaryDirectory(dir=folder) as scratch:
            sample = Path(scratch) / 'sample'
            sample.write_bytes(b'RS')
            os.link(sample, Path(scratch) / 'linked')
    except OSError as exc:
        raise ValueError(publication_error(exc, sw)) from exc


def publish_movie(movie, out, stamp):
    if not matches_movie(movie, stamp):
        raise OSError('Render changed during verification')
    os.link(movie, out)
    if not matches_movie(out, stamp):
        raise OSError('Destination disappeared or changed')


def export_identity(stamp):
    return f'{stamp.st_dev}:{stamp.st_ino}:{stamp.st_size}:{stamp.st_mtime_ns}'


def export_warning(opts, sw=False):
    """Check the publication metadata only when a shortcut is invoked."""
    path = Path(opts.last_export)
    try:
        current = path.lstat()
    except PermissionError:
        return ('Ruhusa imekataliwa. Kagua ruhusa za folda ya MP4.' if sw else
                'Access denied. Check MP4 folder permissions.')
    except OSError:
        return ('MP4 haipatikani. Kagua diski au njia iliyohifadhiwa.' if sw else
                'MP4 unavailable. Check the drive or saved path.')
    stamp = getattr(opts, "last_export_stamp", "")
    if stat.S_ISREG(current.st_mode) and not stamp:
        return ('Taarifa za uthibitishaji hazipo. Kagua MP4 kabla ya kuitumia.' if sw else
                'Verification data missing. Check the MP4 before using it.')
    if not stat.S_ISREG(current.st_mode) or export_identity(current) != stamp:
        return ('Faili imebadilika tangu ukaguzi. Kagua MP4 kabla ya kuitumia.' if sw else
                'File changed since verification. Check the MP4 before using it.')
    return ''


def record_export(opts, out, sw, stamp=None):
    """Remember only confirmed publications, including numbered recoveries."""
    opts.last_export_stamp = export_identity(stamp) if stamp is not None else ""
    opts.last_export = str(out)
    opts.result = ('Imehifadhiwa ' if sw else 'Saved ') + str(out)


def confirm_output(out, stamp, sw, cached):
    if matches_movie(out, stamp):
        return
    if cached:
        raise ValueError('MP4 haijathibitishwa. Fremu zimehifadhiwa. Jaribu Unganisha MP4 tena.' if sw else
                         'Could not confirm saved MP4. Frames retained. Retry Assemble MP4.')
    raise ValueError('MP4 haijathibitishwa. Angalia folda ya video.' if sw else
                     'Could not confirm saved MP4. Check the output folder.')


def _mix_curves(animation):
    yield from animation.drivers

    def action_curves(owner):
        action = owner.action
        if not action:
            return
        slot = getattr(owner, 'action_slot', None)
        if slot and getattr(action, 'is_action_layered', False):
            for layer in action.layers:
                for strip in layer.strips:
                    bag = strip.channelbag(slot)
                    if bag:
                        yield from bag.fcurves
        else:
            yield from action.fcurves

    def clips(strips):
        for strip in strips:
            if strip.mute:
                continue
            if strip.type == 'META':
                yield from clips(strip.strips)
            elif strip.type == 'CLIP':
                yield from action_curves(strip)

    yield from action_curves(animation)
    for lane in animation.nla_tracks:
        if not lane.mute:
            yield from clips(lane.strips)


def _animated_mix(scene, track):
    if not scene.animation_data:
        return False
    paths = {track.path_from_id(prop) for prop in ('volume', 'pan', 'mute')}
    paths.add('audio_volume')
    return any(curve.data_path in paths and not curve.mute
               for curve in _mix_curves(scene.animation_data))


def original_audio(scene, sw=False):
    editor = scene.sequence_editor
    strips = editor.strips if hasattr(editor,'strips') else getattr(editor, "sequences", ())
    audio = [s for s in (strips or ()) if s.type == 'SOUND']
    track = audio[0] if len(audio) == 1 else None
    if track and editor.channels[track.channel].mute:
        raise ValueError("Washa kituo cha sauti au hamisha video moja kwa moja." if sw else
                         "Unmute the soundtrack channel or export directly.")
    all_strips = editor.strips_all if hasattr(editor, "strips_all") else getattr(editor, "sequences_all", ())
    if sum(strip.type == "SOUND" for strip in all_strips) > len(audio):
        raise ValueError("Hamisha video moja kwa moja ili kuhifadhi sauti ndani ya vikundi." if sw else
                         "For audio inside meta strips, export directly to preserve the mix.")
    if (not track or track.mute or track.frame_start != 1 or not track.sound
            or not track.sound.packed_file or track.frame_offset_start
            or track.frame_offset_end or track.volume != 1 or track.pan != 0
            or scene.audio_volume != 1 or _animated_mix(scene, track)):
        raise ValueError('Tumia sauti asili iliyopakiwa au hamisha video moja kwa moja ili kuhifadhi mabadiliko.'
                         if sw else 'Use the original packed soundtrack or export directly to preserve audio edits.')
    return track.sound


def _assembly_command(folder, src, movie, frames):
    return [ffmpeg(), '-nostdin','-v','error','-xerror','-n',
            '-framerate','30','-start_number','1','-i',str(folder).replace('%','%%')+'/f%06d.png',
            '-i',str(src),'-map','0:v:0','-map','1:a:0','-t',str(frames/30),
            '-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-ar','48000',
            '-b:a','320k','-movflags','+faststart',str(movie)]


def _probe_png():
    # Generate RGB8 frames independently of FFmpeg's optional PNG encoder.
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data +
                struct.pack('>I', zlib.crc32(kind + data)))
    header = struct.pack('>IIBBBBB', 64, 64, 8, 2, 0, 0, 0)
    pixels = (b'\0' + b'\x33\x99\xcc' * 64) * 64
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
            chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b''))


def storage_error(exc, sw):
    detail = str(getattr(exc, 'stderr', '') or exc).lower()
    if (getattr(exc, 'errno', None) in (errno.ENOSPC, getattr(errno, 'EDQUOT', -1))
            or 'no space left on device' in detail or 'disk quota exceeded' in detail):
        return ('Nafasi haitoshi. Ongeza nafasi kwenye diski kisha endelea na fremu zilizohifadhiwa.' if sw else
                'Insufficient space or quota. Free space on the output drive and resume saved frames.')
    return None


def check_space(sound, folder, sw):
    # The extracted soundtrack alone is a known minimum. PNG sizes vary.
    try:
        free = shutil.disk_usage(folder).free
    except OSError:
        return
    if free < sound.packed_file.size:
        raise ValueError(storage_error(OSError(errno.ENOSPC, 'sound'), sw))


def check_assembly(sound, folder, sw=False):
    """Exercise the production sequence reader and muxer before touching saved frames."""
    check_space(sound, folder, sw)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        root = Path(temp)
        image = _probe_png()
        for i in range(1, 4):
            (root / f'f{i:06d}.png').write_bytes(image)
        src = root / 'sound'
        src.write_bytes(sound.packed_file.data)
        movie = root / 'probe.mp4'
        try:
            subprocess.run(_assembly_command(root, src, movie, 3),
                           capture_output=True, check=True, timeout=15)
            pcm = audio_check_path(root)
            result = subprocess.run(verification_command(movie, pcm),
                                    capture_output=True, timeout=15)
            if result.returncode and storage_error(result, sw):
                raise subprocess.CalledProcessError(result.returncode, result.args, stderr=result.stderr)
            check_decode(result.returncode, result.stdout, pcm, 3, sw, cached=False)
        except subprocess.TimeoutExpired as exc:
            raise ValueError('Muda wa jaribio la MP4 umeisha. Kagua FFmpeg na diski.' if sw else
                             'MP4 assembly test timed out. Check FFmpeg and the drive.') from exc
        except (OSError, subprocess.CalledProcessError, ValueError) as exc:
            if message := storage_error(exc, sw):
                raise ValueError(message) from exc
            raise ValueError('Jaribio la PNG hadi MP4 limeshindwa. Kagua FFmpeg, libx264, AAC na sauti.' if sw else
                             'PNG to MP4 test failed. Run Check setup and check PNG decoding, libx264, AAC and the soundtrack.') from exc
        try:
            publish_movie(movie, root/'published.mp4', movie.lstat())
        except OSError as exc:
            if message := storage_error(exc, sw):
                raise ValueError(message) from exc
            raise ValueError('Chagua diski inayoruhusu viungo vya faili (hard links).' if sw else
                             'Choose an output drive with hard link support for safe MP4 publication.') from exc


def encode(scene, folder, out, sw=False):
    sound = original_audio(scene, sw)
    check_space(sound, folder, sw)
    with tempfile.TemporaryDirectory(prefix='RhythmScape-assembly-', dir=folder) as temp:
        src = Path(temp)/'sound'
        src.write_bytes(sound.packed_file.data)
        movie = Path(temp)/"finished.mp4"
        result = subprocess.run(_assembly_command(folder, src, movie, scene.frame_end),
                                capture_output=True)
        if result.returncode or not movie.is_file() or not movie.stat().st_size:
            if message := storage_error(result, sw):
                raise ValueError(message)
            raise ValueError('Encoding failed. Check disk space and FFmpeg. '+result.stderr.decode(errors='replace')[-240:])

        stamp = movie.lstat()
        verify_movie(movie, scene.frame_end, sw)
        # Publish only after FFmpeg closes the file. Never replace a competing output.
        try:
            publish_movie(movie, out, stamp)
        except FileExistsError as exc:
            raise ValueError('Faili tayari ipo. Chagua jina jipya.' if sw else
                             'Output appeared during encoding. Choose a new filename.') from exc
        except OSError as exc:
            if message := storage_error(exc, sw):
                raise ValueError(message) from exc
            raise ValueError('MP4 haijathibitishwa. Fremu zimehifadhiwa. Angalia folda.' if sw else
                             'Cannot confirm MP4. Frames retained. Check the folder and hard link support. '+str(exc)) from exc
    confirm_output(out, stamp, sw, cached=True)
    return stamp


def destination_key(path):
    """Compare aliases without changing where Blender writes."""
    return os.path.realpath(path).casefold()


def shared_destination(scene):
    key = destination_key(output_path(scene))
    return any(other != scene and isinstance(other.get('rs_output'), str)
               and destination_key(output_path(other)) == key for other in bpy.data.scenes)


def reserved_outputs():
    return {destination_key(output_path(other)) for other in bpy.data.scenes
            if isinstance(other.get('rs_output'), str)}


def copy_destination(old, sw):
    if old.suffix.lower() != '.mp4' or not old.stem.strip():
        raise ValueError('Chagua jina la MP4.' if sw else 'Choose an MP4 filename.')
    used = reserved_outputs()
    for number in range(1, 10000):
        out = old.with_name(f'{old.stem}-copy-{number:03}.mp4')
        if destination_key(out) not in used and not os.path.lexists(out):
            break
    else:
        raise ValueError('Hakuna jina la bure.' if sw else 'No free copy filename.')
    validate_output(out, sw)
    return out


def separate_destination(scene, sw=False):
    """Reserve a distinct name within this project without touching existing files."""
    from . import direct
    if direct.retained(scene):
        raise ValueError('Rejesha MP4 kwanza.' if sw else 'Recover the retained MP4 first.')
    old = output_path(scene, sw=sw)
    out = copy_destination(old, sw)
    uid = str(uuid.uuid4())
    folder = out.parent / (out.stem + '.frames-' + uid)
    if os.path.lexists(folder):
        raise ValueError('Hifadhi tayari ipo.' if sw else 'Cache already exists.')
    render = scene.render
    destination = out if render.image_settings.file_format == 'FFMPEG' else folder / 'f######'
    destination = stored_path(scene, destination)
    previous = (scene['rs_output'], scene['rs_id'], render.filepath)
    try:
        render.filepath = str(destination)
        if render.filepath != str(destination):
            raise ValueError('Njia ni ndefu sana.' if sw else 'Output path too long.')
        scene['rs_output'], scene['rs_id'] = stored_path(scene, out), uid
    except Exception:
        scene['rs_output'], scene['rs_id'], render.filepath = previous
        raise
    return out


class Delivery(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = 'rhythmscape.delivery'
    bl_label = 'Render or resume frames'
    numbered: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    finish: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    separate: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    fresh: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})

    def execute(self, ctx):
        s = ctx.scene
        sw = ctx.window_manager.rhythmscape.ui_language == "SW"
        message = progress.wait_message(sw)
        if message:
            self.report({'WARNING'}, message)
            return {'CANCELLED'}
        if self.fresh or self.separate:
            from . import direct
            if direct.retained(s):
                self.report({'WARNING'}, direct.cache_warning(direct.retained(s), sw))
                return {'CANCELLED'}
        progress.clear_scene(s)
        try:
            if self.separate:
                out = separate_destination(s, sw)
                self.report({'INFO'}, ('Hifadhi mradi. MP4 mpya — ' if sw else 'Save the project. New MP4 — ')+out.name)
                return {'FINISHED'}
            if self.fresh:
                s['rs_id'] = str(uuid.uuid4())
                self.report({'INFO'}, 'Hifadhi mpya ya fremu imechaguliwa. Hifadhi mradi kabla ya kuanza.' if sw else 'New cache selected. Save the project before rendering.')
                return {'FINISHED'}
            sound = original_audio(s, sw)
            out, folder = job(s, sw, numbered=self.numbered, resume=not self.finish)
            check_cache_inputs(s, sound, folder, sw)
            verified = None
            if not self.finish:
                from .studio import check_movies
                verified = {}
                check_movies(s, sw, start=1, cache=folder, verified=verified)
                check_assembly(sound, folder, sw)
            gaps = None if self.finish else set()
            missing = prepare(s,folder,not self.finish,verified,gaps=gaps,sw=sw)
            if self.finish:
                if missing:
                    raise ValueError(f'Fremu {missing} hazipo au hazijakamilika. Endelea kuziunda kwanza.' if sw else f'{missing} frames missing or incomplete. Resume first.')
                stamp = encode(s,folder,out,sw)
                opts = ctx.window_manager.rhythmscape
                record_export(opts, out, sw, stamp)
                self.report({'INFO'}, opts.result)
            elif missing:
                if missing == s.frame_end:
                    check_cache_inputs(s, sound, folder, sw, initialize=True)
                self.report({'INFO'},f'Zimebaki fremu {missing}' if sw else f'{missing} frames remaining')
                progress.start(s,missing,folder,gaps=gaps)
                result = bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
                if 'CANCELLED' in result:
                    raise ValueError('Blender imeshindwa kuanza kuunda fremu' if sw else 'Blender could not start the render')
            else:
                self.report({'INFO'},'Fremu zote ziko tayari. Chagua Unganisha MP4.' if sw else 'All frames ready. Choose Assemble MP4.')
            return {'FINISHED'}
        except Exception as exc:
            if not bpy.app.is_job_running("RENDER"):progress.cancelled(s)
            self.report({'ERROR'},storage_error(exc, sw) or str(exc))
            return {'CANCELLED'}
