"""High-energy concert test at 180 BPM. Run from checkout or extracted ZIP."""
import bpy, sys, os
sys.path.insert(0, os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.context.scene
s['rs_outfit']='GALA'
s['rs_rigify']=bool(os.getenv('RS_RIG'))
if s['rs_rigify']:
    import addon_utils
    addon_utils.enable('rigify',default_set=True)
grid=list(range(1,121,10))
energy=[1.0]*121
style=os.getenv('RS_STYLE','CLAP')
rs.stage.build(s,grid,120,0,False,energy,energy,[1.0]*12,style,'STAG',character='LUMI')
lead=s.objects['Pop crew • 12']
from mathutils.bvhtree import BVHTree
def surface(names):
    ids={lead.vertex_groups[n].index for n in names}
    idx=[v.index for v in lead.data.vertices if any(g.group in ids for g in v.groups)]
    lookup={v:i for i,v in enumerate(idx)}
    faces=[[lookup[i] for i in p.vertices] for p in lead.data.polygons if all(i in lookup for i in p.vertices)]
    assert faces
    return lambda mesh: BVHTree.FromPolygons([mesh.vertices[i].co for i in idx],faces)
cloth=surface(['Fabric'])
legs=surface(['Thigh1','Thigh-1'])
hits={}
hands=[]
for side in (-1,1):
    group=lead.vertex_groups['Hand'+str(side)].index
    hands.append([v.index for v in lead.data.vertices if any(g.group==group for g in v.groups)])
gaps=[]
for f in range(1,121):
    s.frame_set(f)
    mesh=lead.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    pairs=cloth(mesh).overlap(legs(mesh))
    if pairs:hits[f]=set(i//32 for i,j in pairs)
    gap=min(mesh.vertices[i].co.x for i in hands[1])-max(mesh.vertices[i].co.x for i in hands[0])
    gaps.append(gap)
print('skirt overlaps',len(hits),list(hits.items())[:12])
assert not hits, hits
if style=="CLAP":
    assert all(abs(gaps[f-1])<.001 for f in grid), gaps
    assert all(gaps[f+4]>.5 for f in grid)
    assert min(gaps)>-.001
print("PASS",style,"Rigify",s["rs_rigify"])

# Inspect both palms through a tempo change at the phrase boundary.
from math import acos, degrees
import addon_utils
addon_utils.enable('rigify',default_set=True)
for reverse,cue in ((True,'Dynamic'),(True,'Portrait'),(True,'Mixed'),(False,'Love'),(True,'Journey'),(False,None),(True,None)):
    # Hold the camera on stage so Journey tests the dance pose, not a trail walk.
    story=dict(shots=[(1,'Love','Verse')],sections=[(1,cue,'Verse')]) if cue else None
    if cue=='Journey':
        story['sections']=[(1,'Love','Verse'),(49,'Journey','Verse'),(133,'Love','Verse'),
                           (163,'Love','Refrain'),(185,'Journey','Verse'),(191,'Love','Verse')]
    if cue=='Mixed':
        story['sections']=[(f,key,'Verse') for f,key in (
            (1,'Journey'),(42,'Love'),(48,'Journey'),(76,'Heartbreak'),
            (110,'Hope'),(150,'Love'),(188,'Heartbreak'),(217,'Journey'))]
    levels=[.1]*8+[.75]*8
    expected='WAVE / SHUFFLE'
    if reverse:
        levels.reverse()
        expected='SHUFFLE / WAVE'
    s=bpy.data.scenes.new('Transition')
    bpy.context.window.scene=s
    if cue in ('Portrait','Dynamic'):
        s['rs_shape']='TALL'
        s.render.resolution_x,s.render.resolution_y=360,640
        shots=[(1,'Rain','Verse'),(27,'Hope','Verse'),(80,'Rain','Verse'),
               (89,'Hope','Verse'),(105,'Unity','Verse'),(135,'Hope','Verse'),(151,'Unity','Verse'),
               (169,'Hope','Verse'),(185,'Rain','Verse'),(204,'Hope','Verse'),(220,'Unity','Refrain')]
        if cue=='Dynamic':
            shots=[(1,'Rain','Verse'),(12,'Hope','Verse'),(18,'Unity','Verse'),
                   (35,'Hope','Verse'),(41,'Unity','Refrain'),(60,'Hope','Verse'),(68,'Unity','Refrain'),
                   (163,'Hope','Verse'),(179,'Unity','Refrain'),
                   (202,'Hope','Verse'),(210,'Unity','Verse'),
                   (216,'Hope','Verse'),(224,'Rain','Verse')]
        story=dict(shots=shots,sections=shots)
        bounds=[]
    s['rs_rigify']=reverse
    s['rs_outfit']='TRAIL'
    s['rs_wind']=1.5
    s['rs_dynamics']=1.35
    grid=[1,20,41,59,79,101,121,140,151,161,173,182,193,203,215,225]
    if reverse:
        grid=[1,11,23,32,43,53,65,75,86,105,126,144,164,186,206,225]
    vocals=None
    energy=[.8]*241
    if cue=='Dynamic':
        energy[90:96]=[.64,.66]*3
        energy[96:120]=[.6]*24
        energy[161:163]=[.6]*2
        energy[181:194]=[.6]*13
        import numpy as np
        vocals=(np.full(240,.4),np.full(240,.15))
    if cue=="Portrait":energy[220:]=[.6]*21
    rs.stage.build(s,grid,240,0,False,energy,[.2]*241,levels,'AUTO','STAG',character='FINN',story=story,singing_track=vocals)
    assert s['routine']==expected,s['routine']
    lead=next(o for o in s.objects if o.get('outfit')=='TRAIL')
    rig=next(m.object for m in lead.modifiers if m.type=='ARMATURE')
    names=['Hand-1','Hand1']
    from mathutils import Vector
    palms=[]
    cuffs=[]
    for side in ('-1','1'):
        groups=['Hand'+side]
        if reverse:
            groups+=['Thumb'+side]+['Finger%d.%s'%(i,side) for i in range(4)]
        palms.append(surface(groups))
        def members(labels):
            ids={lead.vertex_groups[n].index for n in labels}
            return [v.index for v in lead.data.vertices if any(g.group in ids for g in v.groups)]
        arm=members(['Forearm'+side])
        def ring(y):
            return [i for i in arm if abs(lead.data.vertices[i].co.y-y)<1e-5]
        cuffs.append((ring(0),ring(rs.dynamics.TRAIL_TRIM_END),members(groups)))
    gaps=[]
    torso=surface(['Chest','Fabric'])
    previous={}
    angles=[]
    offsets=[]
    ticks=range(148,199) if reverse else range(278,329)
    if cue=='Journey':
        ticks=[*range(78,119),*ticks,*range(246,287),*range(306,405)]
    if cue=='Mixed':
        ticks=range(60,461)
    if cue in ('Portrait','Dynamic'):
        ticks=range(40,461) if cue=='Portrait' else range(10,471)
        lifts=[]
    for tick in ticks:
        s.frame_set(tick//2,subframe=(tick%2)*.5)
        graph=bpy.context.evaluated_depsgraph_get()
        mesh=lead.evaluated_get(graph).data
        left,right=[make(mesh) for make in palms]
        body=torso(mesh)
        assert not (left.overlap(body) or right.overlap(body)),tick
        if (cue=='Portrait' and tick in (210,252,328,450)) or (cue=='Dynamic' and tick in (46,64,210,372)):
            # Unity palms meet on the sampled beats without passing through.
            gap=min(mesh.vertices[i].co.x for i in cuffs[1][2])-max(mesh.vertices[i].co.x for i in cuffs[0][2])
            assert abs(gap)<.001,(tick,gap)
        else:
            assert not left.overlap(right),tick
        def center(ids):
            return sum((mesh.vertices[i].co for i in ids),Vector())/len(ids)
        for elbow,rim,hand in cuffs:
            origin=center(rim)
            axis=(origin-center(elbow)).normalized()
            gaps.append(min((mesh.vertices[i].co-origin).dot(axis) for i in hand))
        if cue in ('Portrait','Dynamic'):
            cam=s.camera.evaluated_get(graph)
            view=cam.calc_matrix_camera(graph,x=360,y=640) @ cam.matrix_world.inverted() @ lead.evaluated_get(graph).matrix_world
            for _,_,hand in cuffs:
                for i in hand:
                    point=view @ mesh.vertices[i].co.to_4d()
                    assert point.w>0
                    bounds.append(max(abs(point.x),abs(point.y))/point.w)
        bones=rig.evaluated_get(graph).pose.bones
        if cue:
            offsets.append(abs(bones['Hand1'].head.x-bones['Chest'].head.x))
        if cue=='Dynamic' or (cue=='Portrait' and tick>=238):
            lifts.append(bones['Hand1'].head.z-bones['Chest'].head.z)
        for name in names:
            q=rig.evaluated_get(graph).pose.bones[name].matrix.to_quaternion()
            if name in previous:
                angles.append((degrees(2*acos(min(1,abs(previous[name].dot(q))))),tick,name))
            previous[name]=q
    if cue=='Dynamic':
        print("dynamic",max(bounds),max(angles),min(gaps),lifts[322],lifts[350],flush=True)
        assert 6<max(a for a,t,_ in angles if t<90)<6.5
        offsets=offsets[80:]
        lifts=lifts[80:]
        # Hope reaches up at frame 171. The vocal clap stays below the face at 186.
        assert lifts[252]>.80 and abs(lifts[282]-.34)<.002
        assert max(a for a,t,_ in angles if 310<=t<=370)<6
        assert max(bounds)<.95 and lifts[38]>.70
        assert 4<max(a for a,t,_ in angles if 90<=t<=400)<6
        assert lifts[322]>.65 and lifts[350]>.35
        for start in (404,432):
            assert max(a for a,t,_ in angles if start<t<=start+16)<6.5
        assert offsets[0]>.30 and offsets[310]>.30 and abs(offsets[120]-.041)<.001
    elif cue=='Portrait':
        print('portrait',max(bounds),max(angles),min(gaps),flush=True)
        assert lifts[48]>.78
        for start,stop in ((89,105),(135,151),(169,185),(204,220)):
            assert max(a for a,t,_ in angles if start*2<t<=stop*2)>5
        assert max(bounds)<.95 and max(a for a,t,_ in angles if t<178)<1
        assert max(offsets)>.48 and offsets[0]<.38 and offsets[136]<.38
    elif cue=='Mixed':
        # Frames 45, 90, 130 and 170 sample brief Love, Heartbreak, Hope and Love.
        assert .17<offsets[30]<.19 and abs(offsets[120]-.19)<.002
        assert .42<offsets[200]<.53 and abs(offsets[280]-.085)<.002
        assert max(abs(a-b) for a,b in zip(offsets,offsets[1:]))<.022
    elif cue:
        print(cue,'offset',min(offsets),max(offsets),flush=True)
        if cue=='Journey':
            motion=offsets[-99:]
            offsets=offsets[:-99]
            assert max(abs(x-.085) for x in motion[:41])<.002
            assert .22<motion[70]<.23 and abs(motion[-1]-.085)<.002
            assert max(abs(a-b) for a,b in zip(motion,motion[1:]))<.014
            for segment in (offsets[:41],offsets[-41:][::-1]):
                assert abs(segment[0]-.085)<.002 and abs(segment[-1]-.32)<.002
                assert abs(segment[20]-.2025)<.002
                steps=[y-x for x,y in zip(segment,segment[1:])]
                assert min(steps)>-.0001 and max(steps)<.014,steps
            offsets=offsets[41:-41]
        target=.085 if cue=='Love' else .32
        assert max(abs(x-target) for x in offsets)<.002
    print(expected,'minimum clearance',min(gaps))
    assert min(gaps)>.005
    print('Peak half-frame palm rotation',max(angles))
    assert max(angles)[0]<8,max(angles)
rs.unregister()
