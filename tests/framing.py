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
from rhythmscape import director
plan=dict(shots=[(1,'Love','Verse'),(61,'Faith','Verse')])
silent=director.camera(plan,120,[1.]*121,True,True)
for cue,expected in [(59,[40,27]),(60,[27,40])]:
    lips=np.zeros(120)
    lips[cue]=-.3
    rows=director.camera(plan,120,[1.]*121,True,True,vocal=True,articulation=(np.zeros(120),lips))
    assert [row[-1] for row in rows]==expected
    assert rows[expected.index(27)]==silent[expected.index(27)]
for character in ('FINN','LUMI','CLASSIC'):
    s=bpy.data.scenes.new(character)
    bpy.context.window.scene=s
    s['rs_shape']='TALL'
    grid=list(range(1,121,15))
    track=(np.r_[np.ones(60),np.zeros(60)],np.zeros(120))
    rs.stage.build(s,grid,120,0,False,[1.]*121,[1.]*121,[1.]*len(grid),'CLAP','FALLS',
                   character=character,singer='LEAD',singing_track=track,
                   story=dict(plan,sections=plan['shots']))
    cam=s.camera
    cam.data.sensor_fit='VERTICAL'
    cam.data.sensor_height=25
    actor=next(o for o in s.objects if o.name.startswith('Pop crew • 12'))
    head=actor.vertex_groups['Head'].index
    ids=[v.index for v in actor.data.vertices if any(g.group==head for g in v.groups)]
    close=actor.data.shape_keys.key_blocks['Sing • close']
    mouth=[i for i in ids if (close.data[i].co-actor.data.vertices[i].co).length>.0001]
    assert mouth
    widths=[]
    blocked=[]
    for f in [*range(1,61),61,75,90,105,120]:
        s.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=actor.evaluated_get(graph)
        camera=cam.evaluated_get(graph)
        assert camera.data.lens==(40 if f<=60 else 27)
        m=np.array(camera.calc_matrix_camera(graph,x=360,y=640) @ camera.matrix_world.inverted() @ obj.matrix_world)
        xyz=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
        obj.data.vertices.foreach_get('co',xyz)
        clip=xyz.reshape(-1,3) @ m[:,:3].T + m[:,3]
        assert clip[ids,3].min()>0
        uv=.5+.5*clip[:,:2]/clip[:,3:]
        assert min(uv[ids].min(),1-uv[ids].max())>.05,(character,f)
        if f<=60:
            origin=camera.matrix_world.translation
            for fraction in (.25,.5,.75):
                center=np.quantile(xyz.reshape(-1,3)[mouth],.5,axis=0)
                center[0]=np.quantile(xyz.reshape(-1,3)[mouth,0],fraction)
                from mathutils import Vector
                ray=obj.matrix_world @ Vector(center)-origin
                hit,point,normal,index,source,_=s.ray_cast(graph,origin,ray.normalized(),distance=ray.length+.05)
                if not hit or source!=actor or not any(v in ids for v in obj.data.polygons[index].vertices):
                    blocked.append((f,source.name if source else 'miss',index))
        widths.append(np.ptp(uv[mouth,0]))
    assert not blocked,(character,blocked[:8])
    assert min(widths[:60])>max(widths[60:]),(character,widths)
import addon_utils
addon_utils.enable('rigify',default_set=True)
s=bpy.data.scenes.new('Mira group')
bpy.context.window.scene=s
s['rs_shape']='TALL'
s['rs_rigify']=True
s['rs_outfit']='GALA'
grid=list(range(1,91,15))
track=(np.r_[np.ones(75)*.55,np.zeros(15)],np.repeat([-.5,-1.,1.],30))
plan=dict(shots=[(1,'Love','Verse')])
rs.stage.build(s,grid,90,0,False,[1.]*91,[1.]*91,[1.]*6,'CLAP','FALLS',character='MIRA',singer='GROUP',singing_track=track,companion=True,story=dict(plan,sections=plan['shots']))
cam=s.camera
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=25
actor=next(o for o in s.objects if o.name.startswith('Pop crew • 12'))
keys=actor.data.shape_keys.key_blocks
singers=[o.name for o in s.objects if o.type=='MESH' and o.data.shape_keys and 'Sing • round' in o.data.shape_keys.key_blocks]
assert len(singers)==8 and s['rs_rigify']
mouth={i for i,v in enumerate(keys['Sing • round'].data) if abs(v.co.y-actor.data.vertices[i].co.y)>.001}
faces=[p.index for p in actor.data.polygons if all(i in mouth for i in p.vertices)]
assert len(faces)==64
sway=[]
blocked=[]
for f in range(1,91):
    s.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    obj=actor.evaluated_get(graph)
    sway.append(keys['Locks • sway'].value)
    if f>75:
        # Measure the actual separation of opposing edges. Polygon area
        # is numerically unstable on collapsed quads after rig transforms.
        assert keys['Sing • close'].value>.999
        for i,idx in enumerate(faces):
            if i%4:
                a,b,c,d=(obj.data.vertices[v].co for v in obj.data.polygons[idx].vertices)
                gap=max((a-b).length,(c-d).length)
                assert gap<1e-5,(f,idx,gap)
        assert obj.data.polygons[faces[32]].area>1e-6
    origin=cam.evaluated_get(graph).matrix_world.translation
    for idx in (faces[4:-4] if f<=75 else faces[4:-4:4]):
        ray=obj.matrix_world @ obj.data.polygons[idx].center-origin
        hit,pt,normal,face,source,_=s.ray_cast(graph,origin,ray.normalized(),distance=ray.length+.01)
        if not hit or source!=actor or face not in faces:
            blocked.append((f,idx,face,source.name if source else 'miss'))
assert not blocked,blocked[:5]
assert max(sway)>min(sway)

rs.unregister()
