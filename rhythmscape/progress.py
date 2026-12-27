"""In-memory progress for one resumable animation render."""
from time import monotonic
import bpy

_state = {}

def start(scene, missing, folder=None):
    _state.clear()
    _state.update(job=scene['rs_id'], total=scene.frame_end, pending=missing,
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

def current(scene):
    return _state.get('status')=='Rendering' and scene.get('rs_id')==_state['job']

def written(scene,*args):
    if current(scene):
        frame = scene.frame_current
        _state['written'].add(frame)
        folder = _state.get('folder')
        if folder:
            try:
                size = (folder / f'f{frame:06d}.png').stat().st_size
                if size:
                    _state['sizes'][frame] = size
            except OSError:
                pass


def remaining_bytes(scene):
    if not current(scene) or not _state['sizes']:
        return None
    remaining = max(0, _state['pending'] - len(_state['written']))
    return round(remaining * sum(_state['sizes'].values()) / len(_state['sizes']))

def cancelled(scene,*args):
    if current(scene):
        _state['status']='Stopped • resume to recheck'

def finished(scene,*args):
    if current(scene):
        _state['status']='Render ended • assemble to verify'

def eta(seconds, sw=False):
    seconds=max(1,round(seconds))
    return ('Muda uliobaki' if sw else 'ETA')+' %d:%02d:%02d'% (
        seconds//3600,seconds//60%60,seconds%60)


def summary(scene, sw=False):
    if not _state or scene.get('rs_id')!=_state['job']:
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
