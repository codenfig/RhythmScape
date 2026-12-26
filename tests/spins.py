"""Measure the planted sole in world space during each staggered spin."""
import bpy, sys, os
from math import tau
sys.path.insert(0, os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.context.scene
s['rs_outfit']=os.getenv('RS_OUTFIT','GALA')
s['rs_rigify']=bool(os.getenv('RS_RIG'))
if s['rs_rigify']:
    import addon_utils
    addon_utils.enable('rigify',default_set=True)
s['rs_dynamics']=float(os.getenv('RS_DYNAMICS','1'))
period=int(os.getenv('RS_PERIOD','10'))
grid=list(range(1,121,period))
start_beat=next(f for f in grid if 45<=f<=55)
energy=[1.]*121
rs.stage.build(s,grid,120,0,False,energy,energy,[1.]*len(grid),os.getenv('RS_STYLE','STEP'),'STAG',character='LUMI')
actors=[]
for i in range(5,13):
    actor=s.objects['Pop crew • %02d'%i]
    soles=[]
    for h in (-1,1):
        group=actor.vertex_groups['Shoe'+str(h)].index
        soles.append(min((v for v in actor.data.vertices if any(g.group==group for g in v.groups)),
                         key=lambda v:v.co.z).index)
    actors.append((actor,soles,start_beat+i%3*3,[],[]))
for f in range(start_beat-12,start_beat+55):
    s.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    for actor,soles,start,points,angles in actors:
        if start-12<=f<=start+48:
            ev=actor.evaluated_get(graph)
            points.append([ev.matrix_world @ ev.data.vertices[i].co for i in soles])
            angles.append(actor.parent.rotation_euler.z)
drift=[]
height=[]
for actor,soles,start,points,angles in actors:
    speeds=[[b[i]-a[i] for a,b in zip(points,points[1:])] for i in range(2)]
    # Second difference in metres per frame squared across both transitions.
    peak=max((v[k]-v[k-1]).length for v in speeds for k in (*range(1,13),*range(48,60)))
    print('Peak',actor.name,peak)
    if (period,s['rs_outfit']) in ((10,'GALA'),(15,'SPORT'),(25,'TRAIL')):
        assert peak < (.016 if period==25 else .065)
    points,angles=points[12:-12],angles[12:-12]
    assert len(points)==37 and abs(angles[-1]-angles[0]-tau)<.001
    def error(side):
        return max((p[side].xy-points[0][side].xy).length for p in points)
    side=min((0,1),key=error)
    drift.append(error(side))
    height.append(max(abs(p[side].z) for p in points))
print('Worst pivot drift',max(drift),'height',max(height),flush=True)
assert max(drift)<.001 and max(height)<.002
rs.unregister()
