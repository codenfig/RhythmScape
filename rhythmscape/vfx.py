"""Stage lighting effects baked into ordinary Blender curves."""
from math import sin, cos, tau, pi
from random import Random

def build(scene, mode, strength, grid, energy, accents, wind, group, obj, mat, orb, finish, anim):
    import bpy
    if mode not in ('DUSK','NEON','SHOW') or strength <= 0:
        return
    group('07b • Music lights')
    rng=Random(902)
    colors=('ffba50','fff1a4','ff724a') if mode=='DUSK' else ('25efff','ff388c','ffba40')
    lights=[mat('Glow • '+c,c,5*strength) for c in colors]
    beats=[(f,min(1,.65*energy[f]+.35*a)) for f,a in zip(grid,accents) if 1<=f<=scene.frame_end]
    for j,m in enumerate(lights):
        shader=m.node_tree.nodes.get('Principled BSDF')
        socket=shader.inputs['Emission Strength']
        keys={1:strength}
        for i,(f,power) in enumerate(beats):
            gap=beats[i+1][0]-f if i+1<len(beats) else 16
            keys[f]=strength*(2+power*(9 if i%3==j else 4))
            keys[f+max(1,int(gap*.73))]=strength*(1.3+power)
        frames=sorted(keys)
        anim(m.node_tree,socket.path_from_id('default_value'),0,frames,[keys[f] for f in frames])
    if mode in ('DUSK','SHOW'):
        for i in range(10):
            for j in range(16):
                x=rng.uniform(-5.8,5.8)
                z=rng.uniform(.45,4.1)
                r=rng.uniform(.008,.026)
                m=rng.choice(lights)
                orb((x,rng.uniform(-1.7,3.4),z),r,r,r,m,8,5)
            cloud=finish('Fireflies')
            frames=[1+k*(9+i) for k in range(17)]
            for axis in range(3):
                values=[(.32*wind*sin(tau*k/16+i),.17*cos(tau*k/16+i),.22*sin(tau*k/8+i))[axis] for k in range(17)]
                anim(cloud,'location',axis,frames,values,True)
            for axis in range(3):
                # Vary visibility without pulling the swarm toward the origin.
                anim(cloud,'rotation_euler',axis,frames,[.024*sin(tau*k/16+i+axis) for k in range(17)],True)
    if mode in ('NEON','SHOW'):
        for side in (-1,1):
            for j,m in enumerate(lights):
                curve=bpy.data.curves.new('Ribbon path','CURVE')
                curve.dimensions='3D'
                curve.bevel_depth=.018
                curve.bevel_resolution=2
                curve.materials.append(m)
                line=curve.splines.new('POLY')
                line.points.add(80)
                for k,pt in enumerate(line.points):
                    t=k/80
                    a=2*tau*t+j*tau/3
                    pt.co=(side*(4.9-3.96*t+.23*cos(a)),.3+2*t+.3*sin(a),.12+3.55*t+.33*sin(pi*t)+.17*cos(a),1)
                    pt.radius=.18+.82*sin(pi*t)**.55
                obj('Light trail',curve)
                first={1:0};last={1:0}
                for i in range(0,len(beats),4):
                    f,power=beats[i]
                    if power<.12:continue
                    span=max(8,(beats[i+4][0]-f) if i+4<len(beats) else 4*(grid[-1]-grid[-2]))
                    start=f+int(span*.046*j)
                    stop=f+int(span*.95)
                    first.update({start:0,start+int(span*.25):0,stop:1})
                    last.update({start:0,start+int(span*.68):1,stop:1})
                for name,keys in [('bevel_factor_start',first),('bevel_factor_end',last)]:
                    # Collapse to an empty interval before the next sweep.
                    for i in range(0,len(beats),4):
                        f,power=beats[i]
                        if power>=.12 and f>1:keys[f-1]=1 if any(v==1 for k,v in keys.items() if k<f) else 0
                    frames=sorted(keys)
                    anim(curve,name,0,frames,[keys[k] for k in frames])
