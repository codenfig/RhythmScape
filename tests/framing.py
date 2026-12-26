"""Project animated lead vertices through two portrait cameras."""
import bpy, sys, os, numpy as np
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
for world,character in [('FALLS','MIRA'),('GOLDEN','LUMI')]:
    s=bpy.data.scenes.new(world)
    bpy.context.window.scene=s
    s['rs_shape']='TALL'
    s['rs_outfit']='GALA'
    grid=list(range(1,181,15))
    rs.stage.build(s,grid,180,0,False,[1.]*181,[1.]*181,[1.]*len(grid),'STEP',world,character=character)
    s.render.resolution_x,s.render.resolution_y=360,640
    cam=s.camera
    cam.data.sensor_fit='VERTICAL'
    cam.data.sensor_height=25
    actor=next(o for o in s.objects if o.name.startswith('Pop crew • 12'))
    start=next(m.frame for m in s.timeline_markers if m.name=='Lead singer')
    stop=min(m.frame for m in s.timeline_markers if m.frame>start)
    margins=[]
    for f in range(start,stop):
        s.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=actor.evaluated_get(graph)
        camera=cam.evaluated_get(graph)
        matrix=camera.calc_matrix_camera(graph,x=360,y=640) @ camera.matrix_world.inverted() @ obj.matrix_world
        xyz=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',xyz)
        m=np.array(matrix)
        clip=xyz.reshape(-1,3) @ m[:,:3].T + m[:,3]
        assert clip[:,3].min()>0
        uv=.5+.5*clip[:,:2]/clip[:,3:]
        margins.append([*uv.min(0),*(1-uv.max(0))])
    print(world,start,stop,'Margins',np.min(margins,0),'clipped',sum(min(row)<0 for row in margins),flush=True)
    assert len(margins)==60 and np.min(margins)>.05
rs.unregister()
