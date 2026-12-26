"""Run with system Python from the add-on root. Four Blender workers, one destination."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import tempfile

worker = """
import bpy, sys, os
sys.path.insert(0,os.getcwd())
from rhythmscape import studio
scene=bpy.context.scene
scene.render.resolution_x=360
scene.render.resolution_y=640
scene.render.fps=30
scene.frame_end=30
scene['rs_output']=os.environ['RS_TEST_OUT']
editor=scene.sequence_editor_create()
tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
tracks.new_effect('color','COLOR',1,1,frame_end=31)
tracks.new_sound('tone',os.environ['RS_TEST_AUDIO'],2,1)
for i in range(2):
    path=studio.preview(scene)
    assert path.is_file()
"""
with tempfile.TemporaryDirectory() as folder:
    out=Path(folder)/'shared.mp4'
    out.write_bytes(b'keep')
    tone=Path(folder)/'tone.wav'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=1',str(tone)],check=True)
    def run(index):
        subprocess.run(['blender','-t','2','-b','--factory-startup','--python-exit-code','1',
                        '--python-expr',worker],check=True,timeout=180,
                       env=dict(os.environ,RS_TEST_OUT=str(out),RS_TEST_AUDIO=str(tone)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run,range(4)))
    movies=list(out.parent.glob('shared-preview-*.mp4'))
    assert len(movies)==8 and out.read_bytes()==b'keep'
    for movie in movies:
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(movie),'-map','0:v:0',
                        '-map','0:a:0','-f','null','-'],check=True)
    print('PASS eight decoded previews from four Blender workers sharing one destination')
