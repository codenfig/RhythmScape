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


def concert_strip(master, sw=False):
    sources = [s for s in strips(master) if s.type == 'SCENE'] if master.sequence_editor else []
    if master.get('rs_end') != master.frame_end or len(sources) != 1 or not sources[0].scene:
        raise ValueError('Chagua mradi asili wa RhythmScape.' if sw else 'Select an unedited RhythmScape master.')
    source = sources[0]
    if source.frame_start != source.frame_final_start or source.frame_final_end != master.frame_end+1 or source.channel != 2:
        raise ValueError('Tumia kipande asili cha onyesho.' if sw else 'Use the original concert strip.')
    return source


def story_frames(master, start, stop, sw=False):
    """Use the same master frame boundaries for preview and assembly."""
    try:
        story = json.loads(master['storyboard'])
        rows = story['location_sections'] if 'location_sections' in story else story['shots']
        if not isinstance(rows, list) or not rows:
            raise ValueError
        frames = {}
        for local, theme, _ in rows:
            if type(local) is not int or not 1 <= local <= stop-start or not isinstance(theme, str):
                raise ValueError
            frames[start + local - 1] = theme
        return sorted(frames.items())
    except (KeyError, ValueError, TypeError, RecursionError) as exc:
        raise ValueError('Unda upya mradi katika hali ya Story.' if sw else
                         'Rebuild the master in Story mode.') from exc


def theme_schedule(master, sw=False):
    """Return counts and half-open master ranges, merging adjacent shots."""
    source = concert_strip(master, sw)
    start = source.frame_final_start
    frames = story_frames(master, start, master.frame_end+1, sw)
    counts, ranges = {}, {}
    for i, (frame, theme) in enumerate(frames):
        stop = frames[i+1][0] if i+1 < len(frames) else master.frame_end+1
        counts[theme] = counts.get(theme, 0)+1
        spans = ranges.setdefault(theme, [])
        if spans and spans[-1][1] == frame:
            spans[-1] = (spans[-1][0], stop)
        else:
            spans.append((frame, stop))
    if len(counts)==1 and frames[0][0]==start:
        return {}
    return {key:(counts[key], spans) for key, spans in ranges.items()}


def theme_preview(master, sw=False):
    """Keep the original summary available to scripts."""
    return {key:(count, spans[0][0]) for key,(count,spans) in theme_schedule(master,sw).items()}


def manual_range(source, switch, back, sw=False):
    if not source.frame_final_start < switch < source.frame_final_end:
        raise ValueError("Chagua fremu ndani ya onyesho baada ya mwanzo" if sw else "Switch after the concert starts and before it ends")
    if back and not switch < back < source.frame_final_end:
        raise ValueError("Rudi baada ya kubadili na kabla ya mwisho" if sw else "Return after the switch and before the end")
    return switch, back or source.frame_final_end


def selected_edit(master, opts, sw=False):
    """Use identical location selection for a preview and a persistent edit."""
    source = concert_strip(master, sw)
    if not bpy.data.scenes.get(opts.destination) or opts.destination == source.scene.name:
        raise ValueError("Chagua onyesho jingine" if sw else "Select a different concert.")
    if 'storyboard' in master and opts.location_theme != 'MANUAL':
        return assemble(master, themes={opts.location_theme:opts.destination}, follow=True, sw=sw)
    manual_range(source, opts.cut_frame, opts.return_frame, sw)
    cuts = {opts.cut_frame:opts.destination}
    if opts.return_frame:
        cuts[opts.return_frame] = source.scene.name
    return assemble(master, cuts=cuts, sw=sw)


def nearest_switch(current, boundaries):
    """An exact tie goes to the earlier transition."""
    return min(boundaries, key=lambda frame:(abs(frame-current),frame))


def transition_bounds(master, spans, sw=False):
    from .studio import preview_bounds
    start = concert_strip(master,sw).frame_final_start
    # Neither the intro boundary nor the exclusive end is a concert switch.
    cuts = (f for pair in spans for f in pair if start < f <= master.frame_end)
    frame = nearest_switch(master.frame_current, cuts)
    return frame, *preview_bounds(master,frame,around=True)


def preview_transition(master, opts, sw=False, notices=None):
    """Render around the nearest actual switch without retaining the edit."""
    from . import studio
    edit = selected_edit(master, opts, sw)
    try:
        starts = sorted(s.frame_final_start for s in strips(edit) if s.type=='SCENE')
        frame = nearest_switch(master.frame_current, starts[1:])
        edit.frame_set(frame)
        return studio.preview(edit, sw, notices=notices, around=True, concert_start=starts[0])
    finally:
        bpy.data.scenes.remove(edit)


def assemble(master, themes=None, cuts=None, *, sw=False, follow=False):
    """Manual master frames override Story shots. Follow returns on other themes."""
    themes = themes or {}
    cuts = cuts or {}
    source = concert_strip(master, sw)
    start = source.frame_final_start
    stop = master.frame_end + 1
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
        for frame, theme in story_frames(master, start, stop, sw):
            if theme in themes or follow:
                timeline[frame] = themes.get(theme, original.name)
    if any(type(f) is not int or not start <= f < stop for f in cuts):
        raise ValueError(f'Chagua fremu kamili kati ya {start} na {stop-1}.' if sw else
                         f'Choose an integer frame from {start} to {stop-1}.')
    timeline.update(cuts)
    shots = []
    for frame, name in sorted(timeline.items()):
        scene = bpy.data.scenes.get(name)
        if (not scene or not scene.camera or scene.sequence_editor or
                scene.frame_start != 1 or scene.frame_end != stop - start or
                scene.render.fps != 30 or scene.render.fps_base != 1 or
                scene.get('rs_shape') != original.get('rs_shape')):
            raise ValueError(f'Kagua kamera, muda, uwiano wa picha na fps 30 katika {name}.' if sw else
                             f'Check camera, duration, aspect and 30 fps for {name}.')
        if original.get('rs_sync') and scene.get('rs_sync') and original['rs_sync'] != scene['rs_sync']:
            raise ValueError('Tumia faili ileile ya sauti, muda uleule wa utangulizi na midundo ileile.' if sw else
                             'Rebuild both concerts with the same audio file, intro duration and beat timing.')
        if not shots or shots[-1][1] != scene:
            shots.append((frame, scene))
    if len(shots) < 2:
        if follow:
            raise ValueError('Chagua mada inayopatikana katika baadhi ya sehemu tu.' if sw else
                             'Choose a theme present in some but not all shots.')
        raise ValueError('Chagua mandhari mbili tofauti.' if sw else 'Select at least two different locations.')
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


