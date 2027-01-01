"""Damped secondary motion. All outputs are ordinary Blender animation curves."""
from math import sin, cos, pi, sqrt, exp
import numpy as np


# Keep the moving trim behind the knuckles even at maximum sleeve travel.
TRAIL_TRIM_START = .190
TRAIL_TRIM_END = .228


def spring(values, hz, damping, holds=()):
    # Unit mass, semi-implicit Euler at 120 Hz, 30 fps output.
    w = 2*pi*hz
    x = values[0]
    velocity = 0.
    result = []
    for index,target in enumerate(values):
        # Samples start at frame one. Index i follows a cut after frame i.
        if index in holds:
            x,velocity=target,0.
        for _ in range(4):
            velocity += (w*w*(target-x)-2*damping*w*velocity)/120
            x += velocity/120
        result.append(x)
    return np.array(result)


def breeze(t):
    return .27 + .35*np.sin(t*1.75)+.21*np.sin(t*3.26+.6)+.15*np.cos(t*5.2)


def vegetation(plant, end, amount, wind, anim):
    if not wind:
        return
    plant.shape_key_add(name='Rooted')
    t = np.arange(end)/30
    for j in range(3):
        key = plant.shape_key_add(name=('Gust','Crosswind','Tip flicker')[j],from_mix=False)
        key.slider_min = -1
        for point in key.data:
            x,y,z = point.co
            if z<=0:
                continue
            phase = .79*x+.46*y
            weight = (.72+.28*cos(phase)) if j==0 else sin(phase)
            bend = amount*wind*1.45*weight
            if j==2:
                bend=.31*amount*wind*sin(phase*3.1)
                point.co.z-=z*bend*.21
            point.co.x += z*bend
            point.co.y += z*bend*(.27 if j==0 else -.38)
        force = breeze(t) if not j else .46*np.cos(1.75*t)+.24*np.sin(4.4*t)
        if j==2:force=.61*np.sin(t*8.4)+.31*np.cos(t*13.1)
        values = spring(force,1.4+.36*j,.43)
        anim(plant.data.shape_keys,key.path_from_id('value'),0,range(1,end+1),np.clip(values,-1,1))


def flight(f, beat, grid, energy, role, move, size):
    # Each jump starts and finishes within the same local beat interval.
    i = int(beat)
    if role=='drums' or not (0<=beat<len(grid)-1):
        return 0.,0.
    a,b=grid[i:i+2]
    drive=max(0,energy[(a+b)//2]-.43)
    height=drive*(.32 if role=='dance' else .08)*(1 if move=='BOUNCE' else .06)
    g=9.81/size
    half=min(sqrt(2*height/g),.42*(b-a)/30)
    dt=(f-(a+b)*.5)/30
    z=max(0,.5*g*(half*half-dt*dt))
    after=dt-half
    compression=0 if after<0 else min(.046,g*half*.034)*exp(-16*after)*sin(25*after)
    return z,compression


def clothing(mesh, parts, times, samples, idx, dress, wind, strength, anim, holds=()):
    # Each garment is in its bone's local coordinates, before armature deformation.
    # Modal shapes keep buttons, trim and laces attached to the underlying fabric.
    frames=np.arange(1,times[-1]+1)
    def track(bone,axis):
        return np.interp(frames,times,[p[axis] for p in samples[bone]])
    def inertia(signal,frequency):
        return spring(signal,frequency,.48,holds)-signal
    hip=track('Chest',0)
    lift=track('Chest',2)
    gust=wind*breeze(frames/30+.08*sin(idx))
    lateral=12*inertia(hip,2.05)+.35*gust
    vertical=10*inertia(lift,2.55)+.15*gust
    def bake(label,values,displace):
        key=mesh.shape_key_add(name=label,from_mix=False)
        key.slider_min=-1
        for name,indices in parts.items():
            for i in indices:
                displace(name,key.data[i].co)
        anim(mesh.data.shape_keys,key.path_from_id('value'),0,frames,np.clip(values*strength,-1,1),holds=holds)
    def swing(name,v):
        if name=='Chest':
            v.x+=.016*max(0,(.44-v.z)/.52)**2
        elif name=='Fabric':
            v.x+=(.065 if dress else .012)*max(0,-v.z/(.4 if dress else .17))**2
        elif name.startswith('Thigh'):
            v.x+=.009*sin(pi*min(1,max(0,v.y/.46)))
    def flutter(name,v):
        if name=='Chest':
            v.z+=.014*max(0,(.44-v.z)/.52)**2
        elif name=='Fabric':
            w=max(0,-v.z/(.4 if dress else .17))
            v.z+=w*w*(.037 if dress else .009)*(.75+.25*sin(v.x*16))
            v.x*=1+.07*w*w
            v.y*=1+.07*w*w
        elif name.startswith('Thigh'):
            w=sin(pi*min(1,max(0,v.y/.46)))
            v.x*=1+.08*w
            v.z*=1+.08*w
        elif name.startswith('Lace'):
            v.z+=.006*(1-min(1,abs(v.x)/.045))
    bake('Fabric drift',lateral,swing)
    bake('Hem lift',vertical,flutter)
    long_sleeve=mesh.get('outfit')=='TRAIL'
    for side in ('-1','1'):
        arm=track('Hand'+side,2)-lift
        def cuff(name,v):
            if name=='Sleeve'+side:
                if long_sleeve:
                    # Leave the elbow cap and shoulder fixed.
                    v.z+=.008*sin(pi*v.y/.326)**2
                else:
                    v.y+=.014*max(0,v.y/.134)
            elif name=='Cuff'+side:
                t=min(1.,max(0.,v.y/TRAIL_TRIM_START)) if long_sleeve else 1.
                v.y+=.009*t*t*(3-2*t)
        bake('Sleeve '+side,3*inertia(arm,2.9)+.18*gust,cuff)


def canopy(tree,end,wind,anim,seed=0):
    """Three spatial modes share the meadow wind, with different inertia."""
    if not wind:return
    tree.shape_key_add(name='Rooted')
    t=np.arange(end)/30
    delay=.17*sin(seed*2.41)
    forces=(spring(breeze(t+delay),.77,.52),
            spring(breeze(t+delay-.2)+.18*np.sin(t*6.1),1.32,.46),
            spring(.55*np.sin(t*9.8+seed)+.29*np.sin(t*15.3)+.13*np.sin(t*23),3.4,.53))
    for mode,(name,force) in enumerate(zip(('Trunk sway','Branch follow','Leaf flutter'),forces)):
        key=tree.shape_key_add(name=name,from_mix=False)
        key.slider_min=-1
        for p in key.data:
            x,y,z=p.co
            if z<=0:continue
            h=min(z/4,1.35)
            phase=1.9*x+.7*y+seed
            if mode==0:
                p.co.x+=wind*.36*h*h
                p.co.y+=wind*.086*h*h
            elif mode==1:
                bend=wind*h*h*(.14+.08*sin(phase))
                p.co.x+=bend
                p.co.z-=bend*.53*cos(phase)
            elif z>1.45:
                flutter=wind*min(1,(z-1.45)*.65)*.048
                p.co.z+=flutter*sin(phase*3+z*5)
                p.co.x+=flutter*cos(phase*2-z*4)
        anim(tree.data.shape_keys,key.path_from_id('value'),0,range(1,end+1),np.clip(force,-1,1))


def framing_trees(end,wind,anim,tube,face,finish,wood,greens):
    """Leaf sprays supported by branching twigs at the sides of the performance."""
    import random
    from mathutils import Vector as V
    rng=random.Random(2718)
    u=rng.uniform
    for sign in (-1,1):
        root=V((sign*6.85,5.65,0))
        fork=root+V((-.16*sign,.04,1.68))
        tube(root,fork,.215,.124,wood,10)
        crown=fork+V((.28*sign,.15,2.19))
        tube(fork,crown,.138,.04,wood,9)
        for k in range(11):
            a=k*2.4
            base=fork.lerp(crown,k/12)
            radius=1.92-.073*k
            elbow=base+V((cos(a)*radius*.47,sin(a)*radius*.47,.58))
            tip=base+V((cos(a)*radius,sin(a)*radius,1.18))
            tube(base,elbow,.079,.048,wood,7)
            tube(elbow,tip,.048,.022,wood,6)
            for j in range(7):
                b=a+j*2.4
                twig=elbow.lerp(tip,.3+j*.11)
                bud=twig+V((.58*cos(b),.58*sin(b),u(.13,.66)))
                tube(twig,bud,.023,.006,wood,5)
                for branch in range(5):
                    angle=b+branch*2.4
                    start=twig.lerp(bud,.48+.13*branch)
                    shoot=start+V((.44*cos(angle),.44*sin(angle),u(-.19,.37)))
                    tube(start,shoot,.009,.003,wood,3)
                    for n in range(8):
                        origin=start.lerp(shoot,(n+1)/8)
                        az=angle+(-1 if n%2 else 1)*u(.45,1.44)
                        direction=V((cos(az),sin(az),u(-.85,.53)))*u(.16,.31)
                        width=V((-sin(az),cos(az),u(-.68,.68)))*u(.05,.094)
                        mid=origin+direction*.46+V((0,0,.033))
                        leaf=rng.choice(greens[:4])
                        face([origin,mid-width,origin+direction,mid+width],leaf)
        canopy(finish('Wind • leafy tree'),end,wind,anim,sign)
