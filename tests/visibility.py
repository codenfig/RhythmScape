"""Sample evaluated portrait geometry and test the sightline to each head."""
import bpy, os, sys, numpy as np
from mathutils import Vector
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.context.scene
bpy.data.objects.remove(s.objects['Cube'],do_unlink=True)
s['rs_shape']='TALL'
s['rs_outfit']='TRAIL'
grid=list(range(1,1351,15))
rs.stage.build(s,grid,1350,4,False,[1.]*1351,[.8]*1351,[1.]*len(grid),'BOUNCE','FALLS',character='FINN')
s.render.resolution_x,s.render.resolution_y=360,640
cam=s.camera
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=25
subjects={'Headliner':12,'Front row':12,'Final chorus':12,'Pink hoodie':7,'Drummer portrait':2,'Backbeat':1}
failures=[]
for shot,idx in subjects.items():
    actor=s.objects['Pop crew • %02d'%idx]
    group=actor.vertex_groups['Head'].index
    head=[v.index for v in actor.data.vertices if any(g.group==group for g in v.groups)]
    start=next(m.frame for m in s.timeline_markers if m.name==shot)
    stop=min(m.frame for m in s.timeline_markers if m.frame>start)
    blocked=[]
    margins=[]
    for f in range(start,stop):
        s.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=actor.evaluated_get(graph)
        camera=cam.evaluated_get(graph)
        matrix=camera.calc_matrix_camera(graph,x=360,y=640) @ camera.matrix_world.inverted() @ obj.matrix_world
        xyz=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',xyz)
        xyz=xyz.reshape(-1,3)
        target=obj.matrix_world @ Vector(xyz[head].mean(axis=0))
        origin=camera.matrix_world.translation
        hit=s.ray_cast(graph,origin,target-origin,distance=(target-origin).length)
        if hit[0] and hit[4]!=actor:blocked.append((f,hit[4].name))
        m=np.array(matrix)
        clip=(xyz if idx==12 else xyz[head]) @ m[:,:3].T + m[:,3]
        assert clip[:,3].min()>0
        uv=.5+.5*clip[:,:2]/clip[:,3:]
        margins.append([*uv.min(0),*(1-uv.max(0))])
    print(shot,len(margins),np.min(margins,0),'blocked',len(blocked),blocked[:2],flush=True)
    if blocked or np.min(margins)<.05:
        failures.append(shot)
assert not failures, failures
rs.unregister()
