"""In-memory progress for one resumable animation render."""
from time import monotonic
from collections import deque
import shutil
import bpy

_state = {}

def _destination(scene):
    from .delivery import output_path
    return output_path(scene) if scene.get('rs_output') else None


def start(scene, missing, folder=None, *, gaps=None):
    _state.clear()
    _state.update(owner=scene.session_uid, output=_destination(scene), job=scene['rs_id'], total=scene.frame_end, pending=missing, gaps=gaps,
                  first_pending=min(gaps) if gaps else None,
                  folder=folder, sizes={}, written=set(), last_write=monotonic(), intervals=deque(maxlen=12), status='Rendering')
    if not bpy.app.background and not bpy.app.timers.is_registered(refresh):
        bpy.app.timers.register(refresh, first_interval=.5)

def refresh():
    for window in bpy.context.window_manager.windows:
        if not window.screen:
            continue
        for area in window.screen.areas:
            if area.type=='VIEW_3D':
                area.tag_redraw()
    return .5 if _state.get('status')=='Rendering' else None

def matches(scene):
    # Scene copies inherit custom properties, including the cache UUID.
    return bool(_state and scene.session_uid == _state['owner']
                and scene.get('rs_id') == _state['job']
                and _destination(scene) == _state['output'])


def previous_folder(scene):
    """Save As can change the resolved cache even when // text stays identical."""
    if (_state and _state['owner'] == scene.session_uid and
            _state['job'] == scene.get('rs_id') and not matches(scene)):
        return _state['folder']
    return None


def clear_scene(scene):
    if _state and scene.session_uid == _state['owner']:
        reset()


def current(scene):
    return _state.get('status')=='Rendering' and matches(scene)

def written(scene,*args):
    if current(scene):
        frame = scene.frame_current
        # Existing PNGs are already included in the initial progress count.
        gaps = _state['gaps']
        if frame in _state['written'] or (gaps is not None and frame not in gaps):
            return
        folder = _state.get('folder')
        if folder:
            try:
                # Cheap truncation check only. Resume still checks every PNG chunk.
                with (folder / f'f{frame:06d}.png').open('rb') as stream:
                    stream.seek(-12, 2)
                    if stream.read() != bytes.fromhex('0000000049454e44ae426082'):
                        return
                    _state['sizes'][frame] = stream.tell()
            except OSError:
                return
        if gaps is not None:
            gaps.discard(frame)
        now = monotonic()
        _state['intervals'].append(max(0.0, now - _state['last_write']))
        _state['last_write'] = now
        _state['written'].add(frame)


def remaining_bytes(scene):
    if not current(scene) or not _state['sizes']:
        return None
    remaining = max(0, _state['pending'] - len(_state['written']))
    return round(remaining * sum(_state['sizes'].values()) / len(_state['sizes']))

def cancelled(scene,*args):
    if previous_folder(scene):
        _state['status']='Stopped • resume to recheck'
    elif current(scene):
        estimate = remaining_bytes(scene)
        _state['status']='Stopped • resume to recheck'
        folder = _state.get('folder')
        if folder:
            try:
                if shutil.disk_usage(folder).free < max(1, estimate or 0):
                    _state['status']='Low space • free space and resume'
            except OSError:
                _state['status']='Check output drive and resume'

def finished(scene,*args):
    if previous_folder(scene):
        return cancelled(scene)
    if current(scene):
        if _state.get('folder') and len(_state['written']) < _state['pending']:
            return cancelled(scene)
        _state['status']='Render ended • assemble to verify'

def eta(seconds, sw=False):
    seconds=max(1,round(seconds))
    return ('Muda uliobaki' if sw else 'ETA')+' %d:%02d:%02d'% (
        seconds//3600,seconds//60%60,seconds%60)


def elapsed_label(label, seconds, sw):
    minutes, secs = divmod(int(max(0, seconds)), 60)
    prefix = 'muda uliopita' if sw else 'elapsed'
    return f'{label} • {prefix} {minutes//60}:{minutes%60:02d}:{secs:02d}'


def summary(scene, sw=False):
    if not matches(scene):
        return None
    n=len(_state['written'])
    left=max(0,_state['pending']-n)
    total=_state['total']
    title=f'Fremu {total-left}/{total}' if sw else f'{total-left}/{total} frames'
    status=_state['status']
    if status=='Rendering' and not n and left:
        elapsed = monotonic() - _state['last_write']
        first = _state['first_pending']
        if first is not None:
            label = f'Inasubiri fremu {first}' if sw else f'Waiting for frame {first}'
            status = elapsed_label(label, elapsed, sw)
        elif elapsed >= 1:
            status = elapsed_label('Inaunda fremu' if sw else 'Rendering', elapsed, sw)
        elif sw:
            status = 'Inaunda fremu'
    elif status=='Rendering' and n and left:
        # First write includes shader compilation and startup. Retire it once
        # we have a complete frame-to-frame interval, even after a restart.
        samples = list(_state['intervals'])
        if 1 < n <= len(samples):
            samples = samples[1:]
        # Linear recency weights adapt to a scene cut without discarding
        # the entire history for a single expensive frame.
        weight = len(samples) * (len(samples) + 1) // 2
        seconds = sum(i * duration for i, duration in enumerate(samples, 1)) / weight
        elapsed = max(0.0, monotonic() - _state['last_write'])
        remaining = seconds * (left - 1) + max(0.0, seconds - elapsed)
        if left == 1 and elapsed >= seconds:
            status = elapsed_label('Fremu ya mwisho' if sw else 'Final frame', elapsed, sw)
            return (total-left)/total, title, status
        status = eta(remaining, sw)
        if n == 1:
            status += ' • makadirio ya awali' if sw else ' • initial estimate'
        elif elapsed > seconds:
            status += ' • fremu imechukua muda zaidi' if sw else ' • frame taking longer'
    elif sw:
        status={'Rendering':'Inaunda fremu',
                'Low space • free space and resume':'Nafasi haitoshi • ongeza nafasi kisha endelea',
                'Check output drive and resume':'Kagua diski kisha endelea',
                'Stopped • resume to recheck':'Imesimama • endelea ili kukagua tena',
                'Render ended • assemble to verify':'Imekamilika • unganisha MP4 ili kuthibitisha'}.get(status,status)
    return (total-left)/total,title,status

def reset(*args):
    _state.clear()

def install(enable):
    handlers=bpy.app.handlers
    for events,fn in ((handlers.render_write,written),(handlers.render_complete,finished),
                      (handlers.render_cancel,cancelled),(handlers.load_pre,reset)):
        if enable and fn not in events:
            events.append(bpy.app.handlers.persistent(fn))
        if not enable and fn in events:
            events.remove(fn)
    if not enable:
        reset()
        if bpy.app.timers.is_registered(refresh):
            bpy.app.timers.unregister(refresh)


def wait_message(sw=False):
    """A render can end before the direct export finishes checking its MP4."""
    from . import direct
    if direct.verifying():
        return 'Subiri uthibitishaji wa MP4 ukamilike.' if sw else 'Wait for MP4 verification to finish.'
    if direct.busy():
        return 'Subiri uhamishaji wa MP4 ukamilike.' if sw else 'Wait for the current MP4 export.'
    if bpy.app.is_job_running('RENDER'):
        return 'Subiri uundaji wa video ukamilike.' if sw else 'Wait for the active render.'
    return None


class RequiresIdle:
    @classmethod
    def poll(cls, context):
        message = wait_message(context.window_manager.rhythmscape.ui_language == 'SW')
        if message:
            cls.poll_message_set(message)
            return False
        return True
