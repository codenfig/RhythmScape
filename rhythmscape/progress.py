"""In-memory progress for one resumable animation render."""
from time import monotonic
import shutil
import bpy

_state = {}

def start(scene, missing, folder=None, *, gaps=None):
    _state.clear()
    _state.update(owner=scene.session_uid, output=scene.get('rs_output'), job=scene['rs_id'], total=scene.frame_end, pending=missing, gaps=gaps,
                  folder=folder, sizes={}, written=set(), since=monotonic(), status='Rendering')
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
                and scene.get('rs_output') == _state['output'])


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
        _state['written'].add(frame)


def remaining_bytes(scene):
    if not current(scene) or not _state['sizes']:
        return None
    remaining = max(0, _state['pending'] - len(_state['written']))
    return round(remaining * sum(_state['sizes'].values()) / len(_state['sizes']))

def cancelled(scene,*args):
    if current(scene):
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
    if current(scene):
        if _state.get('folder') and len(_state['written']) < _state['pending']:
            return cancelled(scene)
        _state['status']='Render ended • assemble to verify'

def eta(seconds, sw=False):
    seconds=max(1,round(seconds))
    return ('Muda uliobaki' if sw else 'ETA')+' %d:%02d:%02d'% (
        seconds//3600,seconds//60%60,seconds%60)


def summary(scene, sw=False):
    if not matches(scene):
        return None
    n=len(_state['written'])
    left=max(0,_state['pending']-n)
    total=_state['total']
    title=f'Fremu {total-left}/{total}' if sw else f'{total-left}/{total} frames'
    status=_state['status']
    if status=='Rendering' and n and left:
        status=eta((monotonic()-_state['since'])*left/n,sw)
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
