"""Exercise vocal protection on the same portrait cut as the EEVEE smoke test."""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
grid=list(range(1,181,15))
for mode in ('LEAD','GROUP'):
    scene=bpy.data.scenes.new(mode)
    bpy.context.window.scene=scene
    scene['rs_shape']='TALL'
    scene['rs_outfit']='TRAIL'
    jaw=np.zeros(180)
    jaw[45:90 if mode=='LEAD' else 180]=.75
    track=(jaw,jaw*.5)
    rs.stage.build(scene,grid,180,0,False,[.8]*181,[.6]*181,[.7]*len(grid),
                   'STEP','FALLS',character='MIRA',singer=mode,singing_track=track)
    actors=[next(o for o in scene.objects if o.name.startswith('Pop crew • %02d'%i)) for i in range(5,13)]
    initial=[actor.parent.rotation_euler.z for actor in actors]
    lead=actors[-1]
    facing=[]
    for f in range(61,91):
        scene.frame_set(f)
        rig=lead.modifiers['Articulation'].object
        head=rig.matrix_world @ rig.pose.bones['Head'].matrix
        direction=(scene.camera.matrix_world.translation-head.translation).normalized()
        facing.append(direction.dot(head.to_quaternion() @ Vector((0,-1,0))))
        keys=lead.data.shape_keys.key_blocks
        assert abs(keys['Sing • close'].value-.25)<.001
        assert abs(keys['Sing • round'].value-.375)<.001
    print(mode,'Minimum facing cosine',min(facing),flush=True)
    assert min(facing)>.65
    if mode=='LEAD':
        assert abs(actors[0].parent.rotation_euler.z-initial[0]-math.tau)<.001
        assert abs(lead.parent.rotation_euler.z-initial[-1])<.001
    scene.frame_set(180)
    for actor,angle in zip(actors,initial):
        assert abs(actor.parent.rotation_euler.z-angle-(math.tau if mode=='LEAD' else 0))<.001
rs.unregister()

# A rounded cue on the last staggered frame still blocks the group.
from rhythmscape.stride import spin_frames
energy=[1.]*181
for cue in (45,46,82,83,88,89):
    track=([0.]*180,[0.]*180)
    track[1][cue-1]=-.3
    for stagger in (0,6):
        beats=spin_frames([46,106],180,energy,energy,{46:1.,106:1.},
                          vocals=track,stagger=stagger)
        assert beats==([106] if 46<=cue<=82+stagger else [46])
