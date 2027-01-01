"""Project evaluated meshes during both directions of travel and a vocal shot."""
import bpy, sys, os, numpy as np
sys.path.insert(0,os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.data.scenes.new('Story')
bpy.context.window.scene=s
import addon_utils
addon_utils.enable('rigify',default_set=True)
s['rs_rigify']=True
s['rs_shape']='TALL'
s['rs_outfit']='TRAIL'
grid=list(range(1,391,15))
shots=[(1,'Journey','Verse'),(301,'Love','Verse')]
from rhythmscape import director
for lyric,expected in [('kimbieni','Journey'),('chezani','Party'),('msiache kukimbia','Journey'),
                       ('acheni kukimbia, chezani','Party'),('usilie, tucheze','Party'),('usilie tucheze','Party'),
                       ('usitembee mtoni, cheza','Party'),('usikimbie','Verse')]:
    assert director.plan([(0,3,lyric)],0,90,grid,[])['theme']==expected,lyric
continuous=director.excursions(dict(shots=shots),390)
assert continuous[150][0]==continuous[151][0]
assert all(-5.63<=value[0]<=-1.94 for value in continuous.values())
assert all(continuous[f][0]<=continuous[f-1][0] for f in range(2,301))
shots.insert(1,(76,'Journey','Refrain'))
shots.insert(2,(226,'Journey','Refrain'))
assert director.excursions(dict(shots=shots),390)==continuous
for frame in (76,226):
    assert abs(continuous[frame][0]-continuous[frame-1][0])<.06
assert [r[0] for r in director.camera(dict(shots=shots),390,[1.]*391,True,True)]==[1,151,301]
shots[-1]=(601,'Love','Verse')
grid=list(range(1,691,15))
extended=director.excursions(dict(shots=shots),690)
assert all(abs(extended[f][0]-extended[f-1][0])<.06 for f in range(2,601))
assert extended[600][0]==extended[1][0] and extended[301][3]<0
for length in range(15,55):
    route=director.excursions(dict(shots=[(1,'Journey','Verse')]),length)
    assert max(abs(route[f][0]-route[f-1][0]) for f in range(2,length+1))<.06
    assert route[length][2]==1 and route[length-6][0]==route[length][0]
    assert route[length][1]==route[length][3]
shots.extend([(616,'Journey','Verse'),(631,'Love','Verse'),(637,'Journey','Verse')])
rs.stage.build(s,grid,690,0,False,[1.]*691,[1.]*691,[1.]*len(grid),'STEP','FALLS',
               character='MIRA',companion=True,story=dict(shots=shots,sections=shots))
s.render.resolution_x,s.render.resolution_y=360,640
cam=s.camera
cam.data.sensor_fit='VERTICAL'
cam.data.sensor_height=25
lead=s.objects['Pop crew • 12']
pip=[o for o in s.objects if o.name.startswith('Pip •')]
assert len(pip)==4
root=s.objects['dance • 12']
curve=root.animation_data.action.fcurves.find('location',index=1)
assert curve.evaluate(600.75)==curve.evaluate(600)
assert abs(curve.evaluate(601)+3.01)<.001
groups={lead.vertex_groups['Shoe'+str(h)].index for h in (-1,1)}
sole_ids=[v.index for v in lead.data.vertices if any(g.group in groups for g in v.groups)]
assert sole_ids
right=lead.vertex_groups['Shoe1'].index
trailing=[v.index for v in lead.data.vertices if any(g.group==right for g in v.groups)]

def shoe_points(frame,sub=0.):
    s.frame_set(frame,subframe=sub)
    obj=lead.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([obj.matrix_world @ obj.data.vertices[i].co for i in trailing])

for cut in (600,615,630,636):
    delta=np.linalg.norm(shoe_points(cut,.75)-shoe_points(cut),axis=1).max()
    assert delta<.004,(cut,delta)
for arrival in (415,565):
    heights=[shoe_points(f)[:,2].min() for f in range(arrival,arrival+15)]
    assert abs(heights[0])<.003 and min(heights)>-.003
    assert .07<max(heights)<.1 and max(map(abs,heights[-3:]))<.003
    assert max(np.abs(np.diff(heights)))<.025
for start,stop in [(1,151),(151,301),(301,451),(451,601),(601,691)]:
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
            if actor==lead and (301<=f<=600 or 616<=f<=630 or f>=637):
                floor=(xyz.reshape(-1,3)[sole_ids] @ np.array(obj.matrix_world)[2,:3]).min()+obj.matrix_world[2][3]
                assert abs(floor)<.003,(f,floor)
            clip=xyz.reshape(-1,3) @ m[:,:3].T + m[:,3]
            assert clip[:,3].min()>0
            uv=.5+.5*clip[:,:2]/clip[:,3:]
            row.append(min(uv.min(),1-uv.max()))
        margins.append(row)
    print(start,stop,np.min(margins,0),'clipped',sum(min(row)<0 for row in margins),flush=True)
    assert np.min(margins)>.05
def stop_metrics(first,last,shoe='Shoe1'):
    samples=[]
    ids=[]
    for name in (shoe,'Head','Hand1'):
        group=lead.vertex_groups[name].index
        ids.append([v.index for v in lead.data.vertices if any(g.group==group for g in v.groups)])
    for frame in range(first,last+1):
        s.frame_set(frame)
        obj=lead.evaluated_get(bpy.context.evaluated_depsgraph_get())
        samples.append([np.array([obj.matrix_world @ obj.data.vertices[i].co for i in group]).mean(0) for group in ids])
    return np.linalg.norm(np.diff(samples,axis=0),axis=2).max(axis=0)

# The leading right shoe stays planted during both one- and three-step stops.
for first,last in ((624,630),(678,690)):
    drift,head_speed,hand_speed=stop_metrics(first,last)
    print('Stop displacement per frame',first,drift,head_speed,hand_speed,flush=True)
    assert drift<.001 and head_speed<.011 and hand_speed<.12
    if first==678:
        assert head_speed>.001 and hand_speed>.04

# Compare the same 15-interval pause on either side of the step threshold.
s=bpy.data.scenes.new('Short stops')
bpy.context.window.scene=s
s['rs_rigify']=True
s['rs_shape']='TALL'
s['rs_outfit']='TRAIL'
shots=[(1,'Journey','Verse'),(37,'Love','Verse'),(61,'Journey','Verse'),(126,'Love','Verse'),(151,'Journey','Verse'),(217,'Love','Verse')]
rs.stage.build(s,list(range(1,241,15)),240,0,False,[1.]*241,[1.]*241,[1.]*16,'STEP','FALLS',character='MIRA',companion=True,story=dict(shots=shots,sections=shots))
lead=next(o for o in s.objects if o.name.startswith('Pop crew • 12'))
speeds=[]
for first,last,shoe in [(28,36,'Shoe-1'),(110,125,'Shoe1'),(201,216,'Shoe-1')]:
    drift,head_speed,hand_speed=stop_metrics(first,last,shoe)
    assert drift<.001 and .001<head_speed<.011 and .02<hand_speed<.12
    speeds.append((head_speed,hand_speed))
assert np.allclose(speeds[1],speeds[2],rtol=.1),speeds

def break_sequence(length,bird):
    shots=[(1,'Journey','Verse'),(61,'Instrumental','Break'),(61+length,'Journey','Verse')]
    return director.camera(dict(shots=shots),120+length,[1.]*(121+length),True,True,companion=bird)

def break_shot(length,bird):
    return break_sequence(length,bird)[1]

for bird in (False,True):
    reference=break_sequence(271,bird)
    for duration in (271,272,481,482,900):
        sequence=break_sequence(duration,bird)
        assert [(r[0],r[1]) for r in sequence]==[(1,60),(61,60+duration),(61+duration,120+duration)]
        assert sequence[1][3:]==reference[1][3:]
        assert sequence[2][3:]==reference[2][3:]
    short=break_shot(90,bird)
    longer=break_shot(91,bird)
    assert short[5][0]==(.13 if bird else 0.)
    assert np.max(np.abs(np.array(short[3:7])-np.array(longer[3:7])))<.001
    assert break_shot(180,bird)[3][1]<longer[3][1]<short[3][1]

# A new pose must not inherit velocity or displacement from the last shot.
from rhythmscape.dynamics import spring
signal=np.array([0.,1.,2.,-3.,-2.,0.])
assert np.allclose(spring(signal,2,.48,{3}),
                   np.concatenate([spring(part,2,.48) for part in np.split(signal,[3])]))

# Check the actual subframe transforms on both sides of a Journey sequence.
for shape,width,height,outfit,pause,bird in [
        ('WIDE',640,360,'GALA',0,True),('TALL',360,640,'TRAIL',48,True),
        ('TALL',360,640,'GALA',90,False),('TALL',360,640,'SPORT',91,True),
        ('TALL',360,640,'SPORT',271,False),('TALL',360,640,'TRAIL',272,True),
        ('SQUARE',480,480,'SPORT',0,True)]:
    scene=bpy.data.scenes.new(shape)
    bpy.context.window.scene=scene
    scene['rs_shape']=shape
    scene['rs_outfit']=outfit
    cues=[(1,'Love','Verse'),(61,'Journey','Verse'),(661,'Love','Verse')]
    boundaries=(60,660)
    if shape=='TALL':
        cues[2:2]=[(301,'Instrumental','Break'),(301+pause,'Journey','Refrain')]
        boundaries=(60,300,300+pause,660)
    rs.stage.build(scene,list(range(1,721,15)),720,0,False,[1.]*721,[1.]*721,[1.]*48,
                   'STEP','FALLS',character='MIRA',companion=bird,singer='LEAD',
                   singing_track=(np.linspace(0,1,720),np.linspace(0,.4,720)),story=dict(shots=cues,sections=cues))
    camera=scene.camera
    if shape!='WIDE':
        camera.data.sensor_fit='VERTICAL'
        camera.data.sensor_height=23 if shape=='SQUARE' else 25
    def find(name):
        return next(o for o in scene.objects if o.name.startswith(name))
    actors=[find('Pop crew • 12')]+[o for o in scene.objects if o.name.startswith('Pip •')]
    assert len(actors)==(5 if bird else 1)
    for obj in [find('dance • 12'),camera,camera.data]+([find('Pip • flight')] if bird else []):
        for curve in obj.animation_data.action.fcurves:
            if obj not in (camera,camera.data) and curve.data_path!='location':continue
            for cut in boundaries:
                assert abs(curve.evaluate(cut+.75)-curve.evaluate(cut))<1e-5,(shape,obj.name,cut)
    if outfit=='GALA':
        mesh=actors[0]
        for name in ('Shoe-1','Fabric'):
            group=mesh.vertex_groups[name].index
            ids=[v.index for v in mesh.data.vertices if any(g.group==group for g in v.groups)]
            assert ids
            def points(frame,sub):
                scene.frame_set(frame,subframe=sub)
                obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
                return np.array([obj.matrix_world @ obj.data.vertices[i].co for i in ids])
            for cut in boundaries:
                delta=np.linalg.norm(points(cut,.75)-points(cut,0),axis=1).max()
                assert delta<.0001,(shape,name,cut,delta)
        keys=mesh.data.shape_keys
        for label in ('Fabric drift','Hem lift','Locks • sway','Locks • bounce'):
            curve=keys.animation_data.action.fcurves.find(keys.key_blocks[label].path_from_id('value'))
            assert any(abs(curve.evaluate(f)-curve.evaluate(f+1))>.0001 for f in range(70,90))
            for cut in boundaries:
                assert curve.evaluate(cut)==curve.evaluate(cut+.75)
    if pause>=271:
        for curve in camera.animation_data.action.fcurves:
            assert abs(curve.evaluate(511)-curve.evaluate(510))<.01
        root=find('dance • 12').animation_data.action.fcurves.find('location',index=1)
        assert abs(root.evaluate(301+pause)+1.94)<.001
        assert root.evaluate(302+pause)<root.evaluate(301+pause)
    margin=1
    head=actors[0].vertex_groups['Head'].index
    ids=[v.index for v in actors[0].data.vertices if any(g.group==head for g in v.groups)]
    face_margin=1
    for f in sorted(set(range(1,721,4)) | {60,61,210,211,360,361,510,511,660,661,720,300,301,300+pause,301+pause}):
        singing=f<=60 or f>=661
        scene.frame_set(f,subframe=.75)
        graph=bpy.context.evaluated_depsgraph_get()
        cam=camera.evaluated_get(graph)
        view=cam.calc_matrix_camera(graph,x=width,y=height) @ cam.matrix_world.inverted()
        if shape=='TALL' and 301<=f<=300+pause:
            assert cam.data.lens==26
            lead_y=find('dance • 12').evaluated_get(graph).matrix_world.translation.y
            assert abs(lead_y+3.01)<.001
            if bird:
                bird_y=find('Pip • flight').evaluated_get(graph).matrix_world.translation.y
                assert abs(bird_y+3.24)<.10,(f,bird_y)
        for actor in (actors[:1] if singing else actors):
            obj=actor.evaluated_get(graph)
            xyz=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
            obj.data.vertices.foreach_get('co',xyz)
            m=np.array(view @ obj.matrix_world)
            clip=xyz.reshape(-1,3) @ m[:,:3].T + m[:,3]
            assert clip[:,3].min()>0
            uv=.5+.5*clip[:,:2]/clip[:,3:]
            if singing:
                if shape=="TALL":assert cam.data.lens==(27 if f<=60 else 40)
                face_margin=min(face_margin,uv[ids].min(),1-uv[ids].max())
            else:
                margin=min(margin,uv.min(),1-uv.max())
    print('Singer head margin',shape,face_margin,flush=True)
    assert face_margin>.05
    print('Journey subframe margin',shape,margin,flush=True)
    assert margin>.05
rs.unregister()
