"""Checkpointed rendering for the original generated master."""
import os
import struct
import subprocess
import tempfile
import uuid
from pathlib import Path
import bpy
from .pulse import ffmpeg


def validate_output(path):
    out = Path(path)
    if out.suffix.lower() != '.mp4' or not out.parent.is_dir():
        raise ValueError('Select an MP4 in an existing folder')
    if os.path.lexists(out):
        raise ValueError('Choose a new filename to keep the existing movie')
    with tempfile.TemporaryFile(dir=out.parent):
        pass
    return out


def job(scene):
    out = validate_output(scene['rs_output'])
    r = scene.render
    if (scene.frame_start, scene.frame_end, scene.frame_step, r.fps, r.fps_base,
        r.resolution_percentage, scene.use_preview_range) != (1, scene['rs_end'], 1, 30, 1, 100, False):
        raise ValueError('Restore original timing and 100% resolution before resuming')
    folder = out.parent / (out.stem + '.frames-' + str(uuid.UUID(scene['rs_id'])))
    if folder.is_symlink():
        raise ValueError('Use a local frame folder')
    folder.mkdir(exist_ok=True)
    return out, folder


def complete(path, width, height):
    if not path.is_file() or path.stat().st_size < 45:
        return False
    with path.open('rb') as f:
        header = f.read(24)
        f.seek(-12, 2)
        return (header[:8] == b'\x89PNG\r\n\x1a\n' and
                header[16:] == struct.pack('>II', width, height) and
                f.read() == b'\0\0\0\0IEND\xaeB`\x82')


def prepare(scene, folder, repair):
    r = scene.render
    missing = 0
    for i in range(1, scene.frame_end + 1):
        path = folder / f'f{i:06d}.png'
        if path.is_symlink():
            raise ValueError('Unexpected frame link')
        if not complete(path, r.resolution_x, r.resolution_y):
            missing += 1
            if repair and path.is_file():
                path.rename(folder / (path.name + '.partial-' + uuid.uuid4().hex))
    if repair:
        r.image_settings.file_format = 'PNG'
        r.image_settings.color_mode = 'RGB'
        r.image_settings.color_depth = '8'
        r.use_file_extension = True
        r.use_overwrite = r.use_placeholder = False
        r.filepath = str(folder / 'f######')
    return missing


def encode(scene, folder, out):
    editor = scene.sequence_editor
    strips = editor.strips if hasattr(editor,'strips') else editor.sequences
    audio = [s for s in strips if s.type == 'SOUND']
    if len(audio)!=1 or audio[0].mute or audio[0].frame_start!=1 or not audio[0].sound.packed_file:
        raise ValueError('Use the original packed soundtrack or render directly')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        src = Path(temp)/'sound'
        src.write_bytes(audio[0].sound.packed_file.data)
        result = subprocess.run([ffmpeg(), '-nostdin','-v','error','-xerror','-n',
            '-framerate','30','-start_number','1','-i',str(folder).replace('%','%%')+'/f%06d.png',
            '-i',str(src),'-map','0:v:0','-map','1:a:0','-t',str(scene.frame_end/30),
            '-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-ar','48000',
            '-b:a','320k','-movflags','+faststart',str(out)],capture_output=True)
        if result.returncode:
            raise ValueError('Encoding failed. Check disk space and FFmpeg. '+result.stderr.decode(errors='replace')[-240:])


class Delivery(bpy.types.Operator):
    bl_idname = 'rhythmscape.delivery'
    bl_label = 'Render or resume frames'
    finish: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    fresh: bpy.props.BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})

    def execute(self, ctx):
        s = ctx.scene
        try:
            if bpy.app.is_job_running('RENDER'):
                raise ValueError('Wait for the active render')
            if self.fresh:
                s['rs_id'] = str(uuid.uuid4())
                self.report({'INFO'}, 'New cache selected. Save the project before rendering.')
                return {'FINISHED'}
            out, folder = job(s)
            missing = prepare(s,folder,not self.finish)
            if self.finish:
                if missing:
                    raise ValueError(f'{missing} frames missing or incomplete. Resume first.')
                encode(s,folder,out)
                self.report({'INFO'}, 'Saved '+str(out))
            elif missing:
                self.report({'INFO'},f'{missing} frames remaining')
                result = bpy.ops.render.render('INVOKE_DEFAULT', animation=True)
                if 'CANCELLED' in result:
                    raise ValueError('Blender could not start the render')
            else:
                self.report({'INFO'},'All frames ready. Choose Assemble MP4.')
            return {'FINISHED'}
        except Exception as exc:
            self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
