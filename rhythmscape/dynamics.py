"""Damped secondary motion. All outputs are ordinary Blender animation curves."""
from math import sin, cos, pi, sqrt, exp
import numpy as np


def spring(values, hz, damping):
    # Unit mass, semi-implicit Euler at 120 Hz, 30 fps output.
    w = 2*pi*hz
    x = values[0]
    velocity = 0.
    result = []
    for target in values:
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
    for j in range(2):
        key = plant.shape_key_add(name=('Gust','Crosswind')[j])
        key.slider_min = -1
        for point in key.data:
            x,y,z = point.co
            if z<=0:
                continue
            phase = .79*x+.46*y
            weight = (.72+.28*cos(phase)) if j==0 else sin(phase)
            bend = amount*wind*weight
            point.co.x += z*bend
            point.co.y += z*bend*(.27 if j==0 else -.38)
        force = breeze(t) if not j else .46*np.cos(1.75*t)+.24*np.sin(4.4*t)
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


def clothing(mesh, parts, times, samples, idx, dress, wind, strength, anim):
    # Each garment is in its bone's local coordinates, before armature deformation.
    # Modal shapes keep buttons, trim and laces attached to the underlying fabric.
    frames=np.arange(1,times[-1]+1)
    def track(bone,axis):
        return np.interp(frames,times,[p[axis] for p in samples[bone]])
    def inertia(signal,frequency):
        return spring(signal,frequency,.48)-signal
    hip=track('Chest',0)
    lift=track('Chest',2)
    gust=wind*breeze(frames/30+.08*sin(idx))
    lateral=12*inertia(hip,2.05)+.35*gust
    vertical=10*inertia(lift,2.55)+.15*gust
    def bake(label,values,displace):
        key=mesh.shape_key_add(name=label)
        key.slider_min=-1
        for name,indices in parts.items():
            for i in indices:
                displace(name,key.data[i].co)
        anim(mesh.data.shape_keys,key.path_from_id('value'),0,frames,np.clip(values*strength,-1,1))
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
    for side in ('-1','1'):
        arm=track('Hand'+side,2)-lift
        def cuff(name,v):
            if name=='Sleeve'+side:
                v.y+=.014*max(0,v.y/.134)
            elif name=='Cuff'+side:
                v.y+=.009
        bake('Sleeve '+side,3*inertia(arm,2.9)+.18*gust,cuff)
