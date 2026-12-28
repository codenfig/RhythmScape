"""Run in Blender with the original RhythmScape master active. See LOCATIONS.md."""
import hashlib
import json
import uuid

import bpy


def strips(scene):
    editor = scene.sequence_editor
    return editor.strips if hasattr(editor, 'strips') else editor.sequences


def sync_key(audio, offset, grid):
    """Identify the exact packed recording, intro length and beat map."""
    digest = hashlib.sha256(audio)
    digest.update(json.dumps([int(offset), list(map(int, grid))]).encode('ascii'))
    return digest.hexdigest()


def _replace_actions(edit, original, scene, start, first, end):
    """Keep master annotations and replace only matching concert action cues."""
    if scene == original:
        return

    def actions(concert):
        for marker in concert.timeline_markers:
            frame = start + marker.frame - 1
            if first <= frame < end and marker.name.startswith('Action • '):
                yield frame, marker.name

    markers = edit.timeline_markers
    inherited = set(actions(original))
    for marker in list(markers):
        key = (marker.frame, marker.name)
        if key in inherited and not marker.camera:
            markers.remove(marker)
            inherited.remove(key)
    existing = {(m.frame, m.name) for m in markers}
    for frame, name in sorted(set(actions(scene)) - existing):
        markers.new(name, frame=frame)


def assemble(master, themes=None, cuts=None, *, sw=False):
    """Map storyboard themes and absolute frame overrides to concert scene names."""
    themes = themes or {}
    cuts = cuts or {}
    if not master.sequence_editor or master.get('rs_end') != master.frame_end:
        raise ValueError('Select an unedited RhythmScape master')
    source, = [s for s in strips(master) if s.type == 'SCENE']
    start = source.frame_final_start
    stop = master.frame_end + 1
    if source.frame_start != start or source.frame_final_end != stop or source.channel != 2:
        raise ValueError('Use the original concert strip')
    original = source.scene
    # Concerts can still match each other after the master audio was replaced.
    if original.get('rs_sync') and 'beat_frames' in master:
        tracks = [strip for strip in strips(master) if strip.type == 'SOUND']
        track = tracks[0] if len(tracks) == 1 else None
        packed = track.sound.packed_file if track and track.sound else None
        if (not packed or track.frame_start != 1 or track.frame_offset_start or
                sync_key(packed.data, start - 1, master['beat_frames']) != original['rs_sync']):
            raise ValueError('Tumia mradi asili wenye sauti iliyopakiwa na midundo ya awali.' if sw else
                             'Use the original master with its packed soundtrack and beat timing.')
    timeline = {start: original.name}
    if themes:
        if 'storyboard' not in master:
            raise ValueError('Theme mapping requires a Story master')
        for local, theme, _ in json.loads(master['storyboard'])['shots']:
            if theme in themes:
                timeline[start + local - 1] = themes[theme]
    timeline.update(cuts)
    if any(type(f) is not int or not start <= f < stop for f in timeline):
        raise ValueError('Cuts must use integer master frames inside the concert')
    shots = []
    for frame, name in sorted(timeline.items()):
        scene = bpy.data.scenes.get(name)
        if (not scene or not scene.camera or scene.sequence_editor or
                scene.frame_start != 1 or scene.frame_end != stop - start or
                scene.render.fps != 30 or scene.render.fps_base != 1 or
                scene.get('rs_shape') != original.get('rs_shape')):
            raise ValueError('Expected matching concert duration, camera, aspect and 30 fps: ' + name)
        if original.get('rs_sync') and scene.get('rs_sync') and original['rs_sync'] != scene['rs_sync']:
            raise ValueError('Tumia faili ileile ya sauti, muda uleule wa utangulizi na midundo ileile.' if sw else
                             'Rebuild both concerts with the same audio file, intro duration and beat timing.')
        if not shots or shots[-1][1] != scene:
            shots.append((frame, scene))
    if len(shots) < 2:
        raise ValueError('Select at least two different locations')
    edit = master.copy()
    # Retain an inactive edit even when another scene is active at save time.
    edit.use_fake_user = True
    try:
        edit.name = master.name + ' • Locations'
        edit['rs_id'] = str(uuid.uuid4())
        from .delivery import output_path, stored_path
        path = output_path(master, sw=sw)
        edit['rs_output'] = stored_path(master, path.with_name(path.stem + '-locations-' + edit['rs_id'][:8] + '.mp4'))
        edit.render.filepath = edit["rs_output"]
        seq = strips(edit)
        seq.remove(seq[source.name])
        for i, (frame, scene) in enumerate(shots):
            end = shots[i+1][0] if i+1 < len(shots) else stop
            strip = seq.new_scene('Location ' + str(i+1), scene, 2, start)
            strip.frame_final_start = frame
            strip.frame_final_end = end
            strip.channel = 2
            if (strip.frame_start, strip.frame_final_start, strip.frame_final_end, strip.channel) != (start, frame, end, 2):
                raise RuntimeError('Unexpected strip overlap')
            _replace_actions(edit, original, scene, start, frame, end)
            edit.timeline_markers.new(scene.name, frame=frame)
        edit.frame_set(1)
        return edit
    except Exception:
        bpy.data.scenes.remove(edit)
        raise


