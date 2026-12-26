"""Project evaluated meshes during both directions of travel and a vocal shot."""
import bpy, sys, os, numpy as np
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.data.scenes.new('Story')
bpy.context.window.scene=s
s['rs_shape']='TALL'
s['rs_outfit']='TRAIL'
grid=list(range(1,391,15))
shots=[(1,'Journey','Verse'),(301,'Love','Verse')]
rs.stage.build(s,grid,390,0,False,[1.]*391,[1.]*391,[1.]*len(grid),'STEP','FALLS',
               character='MIRA',companion=True,story=dict(shots=shots,sections=shots))
s.render.resolution_x,s.render.resolution_y=360,640
cam=s.camera
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=25
lead=s.objects['Pop crew • 12']
pip=[o for o in s.objects if o.name.startswith('Pip •')]
assert len(pip)==4
for start,stop in [(1,151),(151,301),(301,391)]:
    margins=[]
    for f in range(start,stop):
        s.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        camera=cam.evaluated_get(graph)
        view=camera.calc_matrix_camera(graph,x=360,y=640) @ camera.matrix_world.inverted()
        row=[]
        for actor in [lead]+pip:
            obj=actor.evaluated_get(graph)
            xyz=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
            obj.data.vertices.foreach_get('co',xyz)
            m=np.array(view @ obj.matrix_world)
            clip=xyz.reshape(-1,3) @ m[:,:3].T + m[:,3]
            assert clip[:,3].min()>0
            uv=.5+.5*clip[:,:2]/clip[:,3:]
            row.append(min(uv.min(),1-uv.max()))
        margins.append(row)
    print(start,stop,np.min(margins,0),'clipped',sum(min(row)<0 for row in margins),flush=True)
    assert np.min(margins)>.05
rs.unregister()
