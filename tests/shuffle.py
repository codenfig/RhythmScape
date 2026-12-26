"""Evaluate shoe contact across a changing beat grid in Blender."""
import bpy, sys, os
from math import sin, pi
sys.path.insert(0, os.getcwd())
import rhythmscape as rs
rs.register()
s=bpy.context.scene
s['rs_outfit']='GALA'
s['rs_rigify']=bool(os.getenv('RS_RIG'))
if s['rs_rigify']:
    import addon_utils
    addon_utils.enable('rigify',default_set=True)
from rhythmscape import dynamics
s['rs_dynamics']=float(os.getenv('RS_DYNAMICS','1'))
grid=[1]
for length in [30,24,20,17,16,15,14,13,12,11,10,9]:
    grid.append(grid[-1]+length)
end=grid[-1]
energy=[1.]*(end+1)
rs.stage.build(s,grid,end,0,False,energy,energy,[1.]*len(grid),'SHUFFLE','STAG',character='LUMI')
feet=[]
for index in range(5,13):
    dancer=s.objects['Pop crew • %02d'%index]
    for side in ('1','-1'):
        group=dancer.vertex_groups['Shoe'+side].index
        ids=[v.index for v in dancer.data.vertices if any(g.group==group for g in v.groups)]
        assert ids
        feet.append((dancer,ids))
errors=[]
for i,(a,b) in enumerate(zip(grid,grid[1:])):
    frame=(a+b)//2
    s.frame_set(frame)
    graph=bpy.context.evaluated_depsgraph_get()
    for dancer,ids in feet:
        ev=dancer.evaluated_get(graph)
        size=ev.matrix_world.to_scale().x
        high=dynamics.flight(frame,i+.5,grid,energy,'dance','SHUFFLE',size)[0] if s['rs_dynamics'] else .57*.32*.06*sin(pi*(frame-a)/(b-a))**6
        errors.append(abs(min((ev.matrix_world @ ev.data.vertices[j].co).z for j in ids)-size*high))
print('Checks',len(errors),'Midpoint error',max(errors),'over 2mm',sum(e>.002 for e in errors),flush=True)
assert max(errors)<.002
rs.unregister()
