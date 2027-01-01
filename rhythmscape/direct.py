"""Direct MP4 lifecycle. Render callbacks only signal, the UI timer owns publication."""
import os
from pathlib import Path
import subprocess
import tempfile
import time

import bpy
from . import delivery, progress

_job = {}
_retained = {}


def retained(scene):
    item = _retained.get(scene.session_uid)
    if item and item['id'] == scene.get('rs_id'):
        return item


def recoveries(item):
    """Newest first, scoped to a single scene and project identity."""
    while item:
        yield item
        item = item.get('previous')


def _remove_current(scene, movie):
    item = retained(scene)
    if item and item['movie'] == movie:
        if item.get('previous'):
            _retained[scene.session_uid] = item['previous']
        else:
            del _retained[scene.session_uid]


def cache_warning(item, sw):
    if item.get('incomplete'):
        return 'Ondoa taarifa kabla ya kubadili hifadhi.' if sw else 'Dismiss the warning before changing caches.'
    return ('Kagua MP4 tena au ondoa chaguo la kurejesha kwanza.' if sw else
            'Recheck the MP4 or dismiss recovery before changing caches.')


def render_warning(sw):
    return ('MP4 haijakamilika. Kagua nafasi ya diski na uunde video tena.' if sw else
            'Incomplete MP4. Check disk space and render again.')


def _unavailable(sw):
    return ('Unganisha diski tena au kagua ruhusa za faili, kisha jaribu tena.' if sw else
            'Reconnect the drive or check file permissions, then retry.')


def _check_retained(item, scene, sw):
    status = delivery.movie_status(item['movie'], item['stamp'])
    if status is None:
        raise ValueError(_unavailable(sw))
    if not status:
        _remove_current(scene, item['movie'])
        raise ValueError('Video imebadilika.' if sw else 'Retained render changed.')


def _numbered_outputs(original):
    used = delivery.reserved_outputs()
    used.update(delivery.destination_key(record['out']) for top in _retained.values() for record in recoveries(top))
    for index in range(1, 1001):
        candidate = original.with_name(f'{original.stem}-recovered-{index:03}.mp4')
        if delivery.destination_key(candidate) not in used and not os.path.lexists(candidate):
            yield candidate


def retry(scene, opts, *, numbered=False):
    sw = opts.ui_language == 'SW'
    message = progress.wait_message(sw)
    if message:
        raise ValueError(message)
    item = retained(scene)
    if not item:
        raise ValueError('Hakuna video ya kukagua.' if sw else 'No retained render to check.')
    if item.get("incomplete"):
        raise ValueError(render_warning(sw))
    _check_retained(item, scene, sw)
    out = item['out']
    if numbered:
        out = next(_numbered_outputs(out), None)
        if out is None:
            raise ValueError('Hakuna jina la bure.' if sw else 'No free recovery filename.')
    if os.path.lexists(out):
        raise ValueError('Faili tayari ipo. Chagua kuhifadhi nakala yenye nambari.' if sw else
                         'Output already exists. Choose Recheck and save numbered copy.')
    delivery.validate_output(out, sw)
    scratch = Path(tempfile.mkdtemp(prefix='RhythmScape-check-', dir=item['out'].parent))
    _job.update(item, out=out, numbered_base=item['out'] if numbered else None, master=scene, opts=opts, sw=sw, status='done', scratch=scratch)
    try:
        opts.result = _message('Rechecking MP4…', 'Inakagua MP4 tena…')
        bpy.app.timers.register(poll, first_interval=.1)
    except Exception:
        reset()
        raise


class Retry(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = 'rhythmscape.retry_verification'
    bl_label = 'Recheck MP4 without rendering'
    numbered: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE','HIDDEN'})

    @classmethod
    def poll(cls, context):
        item = retained(context.scene) if super().poll(context) else None
        return item is not None and not item.get("incomplete", False)

    def execute(self, ctx):
        try:
            retry(ctx.scene, ctx.window_manager.rhythmscape, numbered=self.numbered)
        except (OSError, ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def dismiss_label(item, sw):
    if item.get('incomplete'):
        return 'Ondoa taarifa' if sw else 'Dismiss warning'
    return 'Ondoa chaguo' if sw else 'Dismiss recovery'


class ForgetRecovery(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = 'rhythmscape.forget_recovery'
    bl_label = 'Dismiss recovery'
    bl_description = 'Clear this scene’s recovery message and leave all files untouched'
    bl_options = {'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return super().poll(context) and retained(context.scene) is not None

    def invoke(self, ctx, event):
        sw = ctx.window_manager.rhythmscape.ui_language == 'SW'
        item = retained(ctx.scene)
        if not item:
            return {'CANCELLED'}
        if item.get('incomplete'):
            title = 'Ondoa taarifa ya MP4 isiyokamilika?' if sw else 'Dismiss incomplete MP4 warning?'
            message = ('Faili itabaki kwenye diski. Unda video tena baada ya kukagua nafasi ya diski.' if sw else
                       'The incomplete file stays on disk. Check free space and render again.')
        else:
            title = 'Ondoa chaguo la kujaribu tena?' if sw else 'Dismiss recovery?'
            message = ('Hutaweza kujaribu tena hapa. Faili zitabaki kwenye diski.' if sw else
                       'This removes the retry option for this scene. Files stay on disk.')
        return ctx.window_manager.invoke_confirm(
            self, event, title=title, message=message, confirm_text=dismiss_label(item, sw))

    def execute(self, ctx):
        item = retained(ctx.scene)
        if not item or progress.wait_message():
            return {'CANCELLED'}
        opts = ctx.window_manager.rhythmscape
        _remove_current(ctx.scene, item['movie'])
        sw = opts.ui_language == 'SW'
        if item.get('incomplete'):
            message = 'Taarifa imeondolewa. MP4 isiyokamilika iko ' if sw else 'Warning dismissed. Incomplete MP4 at '
        else:
            message = 'Chaguo limeondolewa. Njia ya video ni ' if sw else 'Recovery dismissed. Render path '
        opts.result = message + str(item['movie'])
        self.report({'INFO'}, opts.result)
        return {'FINISHED'}


def verifying():
    return "proc" in _job


def busy():
    return bool(_job)


def _matches_scene(scene):
    return bool(_job and scene.get('rs_id') == _job['id']
                and ('master' not in _job or scene == _job['master']))


def _signal(scene, status):
    if _matches_scene(scene) and not _job['status']:
        _job['status'] = status


def complete(scene, *_):
    _signal(scene, 'done')


def cancel(scene, *_):
    _signal(scene, 'cancel')


def _message(en, sw):
    return sw if _job['sw'] else en


def _restore():
    if 'scratch' in _job:
        return
    try:
        render = _job['master'].render
        if render.filepath == str(_job['movie']):
            render.filepath = _job.get('public', str(_job['out']))
    except ReferenceError:
        pass


def before_save(*_):
    """Serialize the public destination without changing an artist's edits."""
    if not _job or _job.get('saving'):
        return
    try:
        render = _job['master'].render
        if render.filepath == str(_job['movie']):
            render.filepath = _job.get('public', str(_job['out']))
            _job['saving'] = True
    except ReferenceError:
        pass


def after_save(*_):
    # A failed Save As must leave the running render on its private path too.
    if not _job.pop('saving', False):
        return
    try:
        render = _job['master'].render
        if render.filepath == _job.get('public') or bpy.path.abspath(render.filepath) == str(_job['out']):
            render.filepath = str(_job['movie'])
    except ReferenceError:
        pass


def reset(*_):
    if not _job:
        return
    _restore()
    proc = _job.get('proc')
    if proc and proc.poll() is None:
        try:
            proc.kill()
            proc.wait(timeout=1)
        except (OSError, subprocess.TimeoutExpired) as exc:
            print('RhythmScape verifier cleanup:', exc)
    folder = _job.get('scratch', _job['movie'].parent)
    _job.clear()
    for path in (folder/'check.pcm', folder/'check.framecrc', folder/'progress'):
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        folder.rmdir()
    except OSError:
        pass  # Keep a completed movie if publication failed.


def _publish():
    movie = _job['movie']
    out = _job['out']
    try:
        base = _job.get('numbered_base')
        if base is None:
            delivery.publish_movie(movie, out, _job['stamp'])
        else:
            # Recheck scene reservations after decoding. The atomic link is
            # authoritative if another writer wins between lookup and publish.
            for candidate in _numbered_outputs(base):
                try:
                    delivery.publish_movie(movie, candidate, _job['stamp'])
                except FileExistsError:
                    continue
                out = _job['out'] = candidate
                break
            else:
                raise ValueError(_message('No free recovery filename. Render retained at ',
                                          'Hakuna jina la bure. Video ipo ') + str(movie))
    except OSError as exc:
        if not delivery.matches_movie(movie, _job['stamp']):
            raise ValueError(_message('Render changed or disappeared. Check the output folder.',
                                      'Video imebadilika au haipo. Angalia folda ya video.')) from exc
        if isinstance(exc, PermissionError):
            raise ValueError(_message('Check output folder write permissions and retry. MP4 retained at ',
                                      'Kagua ruhusa za kuandika kwenye folda kisha jaribu tena. MP4 ipo ') + str(movie)) from exc
        raise ValueError(_message('Cannot publish. Verified MP4 retained at ',
                                  'Imeshindikana kuhifadhi. MP4 iliyothibitishwa ipo ') + str(movie)) from exc
    movie.unlink()
    _job["published"] = True
    delivery.confirm_output(out, _job['stamp'], _job['sw'], cached=False)
    if 'scratch' in _job:
        _remove_current(_job['master'], movie)
        try:
            movie.parent.rmdir()
        except OSError:
            pass
    delivery.record_export(_job['opts'], out, _job['sw'], _job['stamp'])


def _ready():
    _restore()
    movie = _job['movie']
    if _job['status'] == 'cancel':
        movie.unlink(missing_ok=True)
        raise ValueError(_message('Render canceled. No MP4 published.', 'Uundaji umesitishwa. MP4 haijahifadhiwa.'))
    if not movie.is_file() or not movie.stat().st_size:
        raise ValueError(_message('No MP4 produced. Check disk space.', 'MP4 haikuundwa. Angalia nafasi ya diski.'))
    _job['stamp'] = movie.lstat()
    _job['opts'].result = _message('Verifying MP4…', 'Inathibitisha MP4…')


def decoded_frames(log):
    """Read only complete lines from the tail while FFmpeg is writing."""
    try:
        with log.open('rb') as stream:
            stream.seek(max(0, stream.seek(0, os.SEEK_END)-8192))
            rows = stream.read(8192).split(b'\n')[:-1]
    except OSError:
        return 0
    for row in reversed(rows):
        value = row[6:].strip()
        if row.startswith(b'frame=') and value.isdigit() and len(value)<=12:
            return int(value)
    return 0


def summary(scene, sw=False):
    if 'proc' not in _job or not _matches_scene(scene):
        return None
    total = _job['frames']
    n = min(total, _job.get('decoded', 0))
    title = f'Fremu {n}/{total}' if sw else f'{n}/{total} frames'
    elapsed = time.monotonic() - _job['since']
    status = 'Inakagua faili' if sw else 'Checking file'
    if n == total:
        status = 'Inakagua sauti' if sw else 'Checking audio'
    elif n and elapsed >= 1:
        status = progress.eta(elapsed*(total-n)/n, sw)
    return n/total, title, status


# Idle time, not total elapsed time. Slow machines may keep decoding for hours.
VERIFY_IDLE_SECONDS = 120


def _check_activity(log, pcm):
    frames = decoded_frames(log)
    try:
        size = pcm.stat().st_size
    except FileNotFoundError:
        size = 0
    now = time.monotonic()
    if frames > _job.get('decoded', 0) or size > _job.get('audio_bytes', 0):
        _job['activity'] = now
        _job['decoded'] = max(_job.get('decoded', 0), frames)
        _job['audio_bytes'] = max(_job.get('audio_bytes', 0), size)
    elif now - _job.get('activity', _job['since']) >= VERIFY_IDLE_SECONDS:
        raise TimeoutError(_message('MP4 verification stalled. Check FFmpeg and the output drive.',
                                    'Uthibitishaji wa MP4 umekwama. Kagua FFmpeg na diski ya kuhifadhi.'))


def poll():
    if not _job:
        return None
    try:
        movie = _job['movie']
        pcm = _job.get('audio_check')
        folder = _job.get('scratch', movie.parent)
        log = folder/'progress'
        proc = _job.get('proc')
        if proc is None:
            if bpy.app.is_job_running('RENDER'):
                return .3
            if not _job['status']:
                if time.monotonic() < _job['deadline']:
                    return .3
                raise ValueError(_message('Render stopped without confirmation.', 'Uundaji umesimama bila uthibitisho.'))
            if 'scratch' in _job:
                _check_retained(_job, _job['master'], _job['sw'])
            else:
                _ready()
            delivery.check_container(movie, _job['sw'], cached=False)
            pcm = _job['audio_check'] = delivery.audio_check_path(folder)
            _job['since'] = time.monotonic()
            with log.open('wb') as stream:
                _job['proc'] = subprocess.Popen(delivery.verification_command(movie, pcm),
                    stdout=stream, stderr=subprocess.STDOUT)
            return .3
        if proc.poll() is None:
            _check_activity(log, pcm)
            progress.refresh()
            return .3
        data = log.read_bytes()
        result = subprocess.CompletedProcess(proc.args, proc.returncode, data, data if proc.returncode else None)
        delivery.check_verification(result, pcm, _job['frames'], _job['sw'], False)
        _job['verified'] = True
        _publish()
    except Exception as exc:
        try:
            message = str(exc)
            status = (delivery.movie_status(movie, _job['stamp'])
                      if 'stamp' in _job and not _job.get('published') else False)
            if status is not False:
                if 'scratch' not in _job:
                    previous = retained(_job['master'])
                    _retained[_job['master'].session_uid] = {
                        k: _job[k] for k in ('id', 'frames', 'out', 'movie', 'stamp')}
                    if previous:
                        _retained[_job['master'].session_uid]['previous'] = previous
                if isinstance(exc, delivery.IncompleteMP4):
                    _retained[_job['master'].session_uid]['incomplete'] = True
                if status is None:
                    message = _unavailable(_job['sw']) + ' ' + str(movie)
                elif not _job.get('verified'):
                    message += _message(' Unverified render retained at ',
                                        ' Video ambayo haijathibitishwa ipo ') + str(movie)
            _job['opts'].result = message
        except ReferenceError:
            print('RhythmScape export:', exc)
    reset()
    progress.refresh()
    return None


def start(master, opts):
    if busy():
        raise ValueError('Wait for the current MP4 export')
    from .studio import check_movies
    check_movies(master, opts.ui_language=='SW')
    out = delivery.validate_output(delivery.output_path(master, master.render.filepath, sw=opts.ui_language=='SW'), sw=opts.ui_language=='SW')
    delivery.check_publication(out.parent, opts.ui_language=='SW')
    movie = Path(tempfile.mkdtemp(prefix='RhythmScape-', dir=out.parent))/'render.mp4'
    _job.update(master=master, id=master['rs_id'], frames=master.frame_end, opts=opts,
                out=out, public=master.render.filepath, movie=movie, status='', sw=opts.ui_language=='SW',
                deadline=time.monotonic()+5)
    try:
        master.render.filepath = str(movie)
        opts.result = _message('Rendering ', 'Inaunda ') + out.name
        result = bpy.ops.render.render('EXEC_DEFAULT' if bpy.app.background else 'INVOKE_DEFAULT',
                                       animation=True, scene=master.name)
        if 'RUNNING_MODAL' in result:
            bpy.app.timers.register(poll, first_interval=.3)
            return
        if 'FINISHED' not in result:
            _job['status'] = 'cancel'
        _ready()
        delivery.verify_movie(movie, master.frame_end, _job['sw'], cached=False)
        _publish()
    except Exception:
        reset()
        raise
    reset()


def _unload(*_):
    _retained.clear()
    reset()


def install(enable):
    handlers = bpy.app.handlers
    for events, fn in ((handlers.render_complete, complete), (handlers.render_cancel, cancel),
                       (handlers.load_pre, _unload), (handlers.save_pre, before_save),
                       (handlers.save_post, after_save), (handlers.save_post_fail, after_save)):
        if enable and fn not in events:
            events.append(handlers.persistent(fn))
        elif not enable and fn in events:
            events.remove(fn)
    if not enable:
        if bpy.app.timers.is_registered(poll):
            bpy.app.timers.unregister(poll)
        _unload()
