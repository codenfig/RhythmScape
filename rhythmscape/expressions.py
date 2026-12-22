"""Editable, additive face channels for the articulated cast."""
from math import sin, cos, pi


def bake(mesh, irises, brows, mouth, idx, end, delay, grid, energy, story, travel, anim):
    def channel(name):
        key = mesh.shape_key_add(name=name, from_mix=False)
        key.slider_min = -1
        return key

    horizontal = channel('Gaze horizontal')
    vertical = channel('Gaze vertical')
    left = channel('Brow L')
    right = channel('Brow R')
    corners = channel('Smile corners')
    for i in irises:
        horizontal.data[i].co.x += .011
        vertical.data[i].co.z += .007
    for i in brows:
        v = (left if left.data[i].co.x > 0 else right).data[i].co
        v.z += .011
        v.y += .004
    for i in mouth:
        v = corners.data[i].co
        rise = .017*(v.x/.083)**2
        v.z += rise
        v.y -= .42*rise

    # Hold the eyes steady between short glances. Recenter during each blink.
    events = {1, end}
    for f in grid[idx%3::4]:
        events.update((f-3, f, f+12, f+16))
    for blink in range(delay,end+1,delay+44):
        events.update((blink,blink+3,blink+5,blink+9))
    sections = story['sections'] if story else []
    for f,_,_ in sections:
        events.update((f-4,f+5))
    if idx==12:
        events.update(f for f in travel if f%3==0)
    frames=sorted(f for f in events if 1<=f<=end)
    values=[[],[],[],[],[]]
    focus=grid[idx%3::4]
    beat=section=-1
    for f in frames:
        while beat+1<len(focus) and focus[beat+1]-3<=f:
            beat+=1
        while section+1<len(sections) and sections[section+1][0]<=f:
            section+=1
        theme=sections[section][1] if section>=0 else ''
        glance=0
        if beat>=0:
            age=f-focus[beat]
            glance=max(0,min(1,(age+3)/3,(16-age)/4))
        x=.65*glance*sin(beat*2.3+idx+.8)
        z=.4*glance*cos(beat+idx)
        if idx==12 and f in travel:
            look=travel[f][2]
            x=.75*sin(look*pi*1.4+.25)
            z=.45*look
        phase=(f-1)%(delay+44)+1
        visible=max(0,min(1,(delay+3-phase)/3)) if phase<=delay+5 else min(1,(phase-delay-5)/4)
        mood={'Heartbreak':-1,'Rain':-.6,'Love':.7,'Party':1,'Unity':.9}.get(theme,.32)
        lift=.35*energy[f]+(.38 if theme in ('Hope','Dawn') else 0)
        for series,v in zip(values,(visible*x,visible*z,lift+.24*x,lift-.24*x,mood)):
            series.append(v)
    for key,series in zip((horizontal,vertical,left,right,corners),values):
        anim(mesh.data.shape_keys,key.path_from_id('value'),0,frames,series)
