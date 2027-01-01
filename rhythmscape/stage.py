"""Adapted from scene_video/festival/festival.py."""
import bpy as b, math, random, bisect
from math import sin,cos,pi,tau,sqrt,atan2
from mathutils import Vector as V, Matrix

def build(s,grid,end,spectators,effects,energy=None,low=None,accents=None,style="AUTO",world="CLASSIC",spotlight=True,circle=False,singer="OFF",singing_track=None,character="CLASSIC",companion=False,vfx_mode="FESTIVAL",glow=1,story=None):
    from . import dynamics, stride
    energy=energy or [.8]*(end+1)
    gestures=('Love','Journey','Heartbreak','Hope')
    def gesture_pose(theme,h,t):
     if theme=='Love':return V((h*.085,-.26,.325+.018*cos(t*2)))
     if theme=='Journey':return V((h*.32,-.25-.17*h*cos(t),.12+.11*h*cos(t)))
     if theme=='Heartbreak':return V((h*.19,-.26,.28 if h==1 else .015))
     return V((h*(.475+.05*sin(t)),-.12,.88+.04*cos(t)))
    gesture_delta={}
    hope_frames=set()
    wrist_turn={}
    edge_mix={}
    clap_edges=set()
    bounce_edges=set()
    refrain_mix={}
    def bounce_pose(h,turn,power,spring):
     reach=(.24+.32*power)*(.88+.12*cos(turn))
     return V((h*reach,-.18+.16*h*sin(turn)*power,.12+power*(.47+.32*spring)))
    def clap_pose(h,t,power,phase,vocal_weight):
     rotation=(Matrix.Rotation(-.95,3,'X') @ Matrix.Rotation(h*pi/2,3,'Y')).to_quaternion()
     offset=V((h*(.041+.43*power*sin(t)**2),-.443+.145*sin(t)**2,.32+.16*power+.16*power*sin(t*.5+phase)))
     offset.z-=vocal_weight*max(0.,offset.z-.34)
     return offset,rotation
    if story:
     from . import director
     sections=story['sections']
     cuts=[r[0] for r in sections]
     # Crossfade directly instead of dropping to the base dance at the cut.
     if style=='AUTO':
      # Only fade to the base dance at the ends of a connected gesture run.
      # Average clap decisions across a ten-frame window. Clamp samples
      # to this refrain so unrelated lyric sections never affect its hands.
      for i,(start,theme,label) in enumerate(sections):
       if (theme,label)!=('Unity','Refrain'):continue
       stop=min(end+1,cuts[i+1] if i+1<len(cuts) else end+1)
       start=max(1,start)
       for frame in range(start,stop):
        count=sum(energy[max(start,min(stop-1,j))]<=.65 for j in range(frame-5,frame+5))
        if 0<count<10:refrain_mix[frame]=count/10
      spans={}
      first=0
      while first<len(sections):
       if sections[first][1] not in gestures:
        first+=1
        continue
       last=first+1
       while last<len(sections) and sections[last][1] in gestures:
        last+=1
       stop=cuts[last] if last<len(cuts) else end+13
       for i in range(first,last):
        spans[i]=(cuts[first],stop)
        if sections[i][1]=='Hope':
         for neighbor,edge in ((first-1,cuts[first]),(last,stop)):
          if not 0<=neighbor<len(sections) or sections[neighbor][1]!='Unity':continue
          # Match the first or last Unity frame, including quiet refrains.
          sample=max(1,min(end,edge-1 if neighbor<first else edge))
          verse=sections[neighbor][2]!='Refrain'
          edge_mix[edge]=1. if verse else refrain_mix.get(sample,float(energy[sample]<=.65))
          if verse or energy[sample]<=.65:
           clap_edges.add(edge)
          else:bounce_edges.add(edge)
          hope_frames.update(range(max(1,edge-12),min(end+1,edge+13)))
         if i==first:hope_frames.update(range(max(1,cuts[i]),min(end+1,cuts[i]+13)))
         if i==last-1:hope_frames.update(range(max(1,stop-12),min(end+1,stop+1)))
        if i==first or sections[i][1]==sections[i-1][1]:continue
        cut=cuts[i]
        before,after=sections[i-1][1],sections[i][1]
        # Replace each abrupt step with a smooth one. Overlapping ramps
        # add up to a shorter, smaller gesture without a hard reversal.
        for frame in range(max(1,cuts[first],cut-7),min(end+1,stop,cut+8)):
         correction=stride.smooth((frame-cut+7)/14)-int(frame>=cut)
         delta=gesture_delta.setdefault(frame,{})
         delta[before]=delta.get(before,0.)-correction
         delta[after]=delta.get(after,0.)+correction
       # Borrow adjacent frames for a short wrist turn without moving the lyric cut.
       begin=cuts[first]
       if (last==first+1 and sections[first][1]=='Hope' and stop-begin<8
           and edge_mix.get(begin)!=edge_mix.get(stop) and first>0 and last<len(cuts)
           and sections[first-1][1] in ('Unity','Rain') and sections[last][1] in ('Unity','Rain')):
        padding=8-(stop-begin)
        lo=max(cuts[first-1],begin-padding//2,1)
        hi=min(stop+padding-padding//2,end,cuts[last+1]-1 if last+1<len(cuts) else end)
        if hi>lo:
         for frame in range(lo,hi+1):
          fraction=(frame-lo)/(hi-lo)
          wrist_turn[frame]=(1-fraction)*edge_mix.get(begin,0.)+fraction*edge_mix.get(stop,0.)
       first=last
    travel=director.excursions(story,end) if story else {}
    route=sorted({k for f in travel for k in (f-1,f,f+1) if 1<=k<=end})
    # Hold the old shot through subframes instead of sliding the performer
    # across the stage between the final lookout and the performance cut.
    trail_cuts={f for f in route if 1<=f<end and (f in travel)!=(f+1 in travel)}
    articulated=s.get('rs_rigify',False)
    physics=s.get("rs_dynamics",1)
    wind_scale=s.get("rs_wind",1)
    s["circle"]=circle
    animals=world in ("STAG","CRATER","SAVANNA")
    scenic=world!="CLASSIC"
    low=low or [.7]*(end+1)
    accents=accents or [.8]*len(grid)
    strength=dict(zip(grid,accents))
    # Plan distinct eight-beat gestures from the dynamics of this recording.
    phrases=[]
    for i in range(0,len(grid),8):
     section=grid[i:i+8]
     level=sum(energy[k] for k in section)/len(section)
     bassline=sum(low[k] for k in section)/len(section)
     punch=sum(accents[i:i+8])/len(section)
     speed=1800/max(1,(section[-1]-section[0])/max(1,len(section)-1))
     if style!='AUTO':activity=style
     elif level<.16:activity='REST'
     elif level<.4:activity='SWAY'
     else:
      # Rank gestures by musical character, penalizing immediate repeats.
      scores={'REPLY':.35+.4*punch,'CLAP':.24+.77*punch,
              'WAVE':.49+.32*level if speed<103 else .34,
              'STEP':.44+.27*(speed>103)+.15*level,
              'BOUNCE':.64*bassline+.36*level+.12*(speed>118),
              'GROOVE':.47+.46*bassline+.13*(speed<115),
              'SHUFFLE':.37+.27*(speed>125)+.36*punch}
      for lag,prev in enumerate(reversed(phrases[-3:])):
       if prev in scores:scores[prev]-=(.58,.24,.11)[lag]
      activity=max(scores,key=scores.get)
     phrases.append(activity)
    s['routine']=' / '.join(phrases)
    # Pin the transfer between left and right feet to a renderable frame.
    # Split odd beat lengths into two unequal halves without moving song cues.
    shuffle_beats = {}
    for i,(begin,finish_beat) in enumerate(zip(grid,grid[1:])):
     if phrases[i//8]=='SHUFFLE' and finish_beat-begin>=2:
      shuffle_beats[i]=(begin,(begin+finish_beat)//2,finish_beat)
    transfers={mid for _,mid,_ in shuffle_beats.values() if 1<=mid<=end}
    def highlights(count,spacing):
     selected=[]
     for f in sorted(grid,key=lambda k:energy[k]+strength[k]*.5+low[k]*.25,reverse=True):
      if len(selected)>=count:break
      if f<45 or f>end-65 or energy[f]<.35:continue
      if all(abs(f-x)>spacing for x in selected):selected.append(f)
     return sorted(selected)
    spins=stride.spin_frames(grid,end,energy,low,strength) if style in ('AUTO','STEP','BOUNCE') else []
    vocal_spins=spins
    if spins and singing_track is not None:
     vocal_spins=stride.spin_frames(grid,end,energy,low,strength,vocals=singing_track,
                                    stagger=6 if singer=='GROUP' else 0)
    bursts=highlights(max(1,end//290),155)
    d=b.data; r=s.render
    r.engine='BLENDER_EEVEE_NEXT';r.resolution_x=3840;r.resolution_y=2160;r.resolution_percentage=100;r.fps=30
    s.frame_start=1;s.frame_end=end;s.eevee.taa_render_samples=64
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    s.world=d.worlds.new('Daybreak');s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.57,.95,1);bg.inputs[1].default_value=.55
    rng=random.Random(671);u=rng.uniform;pick=rng.choice
    col=None
    def at(frame):return 1+round((frame-1651)*(end-1)/2864)
    def rhythm(f):
     i=min(len(grid)-2,max(0,bisect.bisect_right(grid,f)-1))
     return i+(f-grid[i])/(grid[i+1]-grid[i])
    def group(n):
     nonlocal col
     col=d.collections.new(n);s.collection.children.link(col)
    def obj(n,data=None):
     ob=d.objects.new(n,data);col.objects.link(ob);return ob
    def anim(o,path,index,frames,values,cycle=False,holds=()):
     if not o.animation_data:o.animation_data_create()
     ad=o.animation_data
     if not ad.action:
      action=d.actions.new(o.name+' • baked')
      if hasattr(action,'slots'):
       slot=action.slots.new(id_type=o.id_type,name=o.name)
       ad.action=action
       ad.action_slot=slot
      else:ad.action=action
     fc=ad.action.fcurves.new(path,index=index)
     fc.keyframe_points.add(len(frames))
     fc.keyframe_points.foreach_set('co',[v for pair in zip(frames,values) for v in pair])
     for p,f in zip(fc.keyframe_points,frames):
      p.interpolation='CONSTANT' if f in holds else 'LINEAR'
     fc.update()
     if cycle:fc.modifiers.new('CYCLES')
    def motion(o,path,data,cycle=False,holds=()):
     frames=list(data)
     for axis in range(len(data[frames[0]])):anim(o,path,axis,frames,[data[f][axis] for f in frames],cycle,holds)
    def rgb(c):return tuple((int(c[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
    def mat(n,c,k=0):
     m=d.materials.new(n);m.diffuse_color=rgb(c);m.use_nodes=True
     p=m.node_tree.nodes.get('Principled BSDF')
     p.inputs['Base Color'].default_value=rgb(c);p.inputs['Roughness'].default_value=.8
     p.inputs['Specular IOR Level'].default_value=.13
     p.inputs['Emission Color'].default_value=rgb(c);p.inputs['Emission Strength'].default_value=k+.1
     return m
    def palette(string,name='Textile'):return [mat(name,x) for x in string.split()]
    red,gold,aqua,navy,rose,yellow,cream,orange,blue,violet,lime=palette('de2138 f5a916 00bea9 162048 ff4282 ffdf41 fff2cf f75418 1476cf 813baf a4ce28')
    bright=[red,aqua,rose,yellow,orange,blue,violet,lime]
    skin=palette('efaf86 f5c6a0 e39c77 ffd2ae d79770 f5b799','Skin')
    hair,umber,wood,rust,tan,shadow=palette('221721 48221a 945632 bb4822 e8a755 414e25','Timber')
    ivory,iris,ink,lip,coral=palette('fff6e8 743311 160e1a 542027 e66663','Portrait')
    glint=mat('Catchlight','ffffff',1.25)
    coils=palette('75432d d69243 211d31 aa4323 4a2a21 f0bd6c 522756','Curls')
    eyes=palette('335477 235243 654124 314a6e 573932','Iris')
    pop=palette('146fad e95870 16aba7 673fbd f78b1d 335ac0 d34985 14a08e','Varsity')
    streaks=palette('915237 ebad58 39314b cd6333 6b402d f8cf83 753a63','Hair ribbons')
    fleck=mat('Freckles','ae5940')
    limbal=mat('Iris border','24182b')
    for materials,rough,spec in ((skin,.52,.28),(eyes+[limbal,ink],.22,.42),(coils+streaks,.39,.35),(pop,.64,.24)):
     for material in materials:
      shader=material.node_tree.nodes.get('Principled BSDF')
      shader.inputs['Roughness'].default_value=rough
      shader.inputs['Specular IOR Level'].default_value=spec
      if material in pop:shader.inputs['Sheen Weight'].default_value=.19
      if material in skin:
       shader.inputs['Subsurface Weight'].default_value=.065
       shader.inputs['Subsurface Scale'].default_value=.012
    greens=palette('728f28 9abb33 4a811d 2b6228 124637 97b736 579536','Leaf')
    mint,water,foam,mtn,far,peak=palette('51d4bd 158ca6 d2ffff 50819a 87afca e9eded','Valley')
    lamp=mat('Golden paper','ffb833',2.5);sunmat=mat('Sun','ffcb69',7)
    verts=[];faces=[];colors=[];groups={}
    bone=None
    def face(points,m):
     start=len(verts);ids=tuple(range(start,start+len(points)));verts.extend(points);faces.append(ids);colors.append(m)
     if bone:groups.setdefault(bone,[]).extend(ids)
    def finish(name):
     me=d.meshes.new(name);me.from_pydata(verts,[],faces)
     ids=dict.fromkeys(colors)
     for i,m in enumerate(ids):me.materials.append(m);ids[m]=i
     me.polygons.foreach_set('material_index',[ids[m] for m in colors])
     for index in smooth_faces:me.polygons[index].use_smooth=True
     smooth_faces.clear()
     ob=obj(name,me)
     for n,ls in groups.items():ob.vertex_groups.new(name=n).add(ls,1,'REPLACE')
     verts.clear();faces.clear();colors.clear();groups.clear()
     return ob
    def ring(p,a,b,t):return V(p)+V((a*cos(t),b*sin(t),0))
    def tube(p,q,a,h,m,N=9,segments=1):
     p=V(p);q=V(q);v=(q-p).normalized()
     if v.length<.01:v=V((0,0,1))
     x=v.orthogonal().normalized();y=v.cross(x)
     vs=[x*cos(tau*i/N)+y*sin(tau*i/N) for i in range(N)]
     if bone:
      # Separate cap normals from the continuous side surface.
      start=len(verts)
      verts.extend(p+a*k for k in vs)
      for ring in range(1,segments):
       t=ring/segments
       center=p.lerp(q,t)
       radius=a+(h-a)*t
       verts.extend(center+radius*k for k in vs)
      verts.extend(q+h*k for k in vs)
      groups.setdefault(bone,[]).extend(range(start,start+(segments+1)*N))
      for base in range(start,start+segments*N,N):
       for i in range(N):
        j=(i+1)%N
        smooth_faces.append(len(faces))
        faces.append((base+i,base+j,base+j+N,base+i+N));colors.append(m)
     else:
      for i,k in enumerate(vs):face([p+a*vs[i-1],p+a*k,q+h*k,q+h*vs[i-1]],m)
     face([q+h*k for k in vs],m)
     face([p+a*k for k in reversed(vs)],m)
    smooth_faces=[]
    def orb(p,a,b,c,m,N=8,L=5):
     if bone:
      # Shared rings reduce vertex counts and allow smooth cheeks and curls.
      start=len(verts)
      verts.append((p[0],p[1],p[2]-c))
      for j in range(1,L):
       angle=pi*(j/L-.5)
       for i in range(N):
        t=tau*i/N
        verts.append((p[0]+a*cos(angle)*cos(t),p[1]+b*cos(angle)*sin(t),p[2]+c*sin(angle)))
      top=len(verts)
      verts.append((p[0],p[1],p[2]+c))
      groups.setdefault(bone,[]).extend(range(start,top+1))
      for i in range(N):
       lo=start+1+i;hi=start+1+(i+1)%N
       faces.append((start,hi,lo))
       for _ in range(L-2):
        faces.append((lo,hi,hi+N,lo+N))
        lo+=N;hi+=N
       faces.append((lo,hi,top))
      colors.extend([m]*(N*L))
      smooth_faces.extend(range(len(faces)-N*L,len(faces)))
      return
     rings=[[ring(V(p)+V((0,0,c*sin(t))),a*cos(t),b*cos(t),tau*i/N) for i in range(N)] for t in [pi*(j/L-.5) for j in range(L+1)]]
     for r1,r2 in zip(rings,rings[1:]):
      for i in range(N):face([r1[i-1],r1[i],r2[i],r2[i-1]],m)
    def lock(a,b,c,width,depth,m):
     # Quadratic sweep with smooth, tapering elliptical cross-sections.
     a,b,c=V(a),V(b),V(c)
     start=len(verts)
     n=10
     for j in range(11):
      t=j/10
      center=(1-t)**2*a+2*t*(1-t)*b+t*t*c
      tangent=((1-t)*(b-a)+t*(c-b)).normalized()
      side=tangent.cross(V((0,1,0))).normalized()
      front=tangent.cross(side)
      radius=.016+.984*sin(pi*(.18+.82*t))**.72
      for i in range(n):
       ang=tau*i/n
       verts.append(center+radius*(side*width*cos(ang)+front*depth*sin(ang)))
       if j:
        p=start+j*n+i;q=start+j*n+(i+1)%n
        smooth_faces.append(len(faces))
        faces.append((p-n,q-n,q,p));colors.append(m)
     groups.setdefault(bone,[]).extend(range(start,len(verts)))
     faces.append(tuple(reversed(range(start,start+n))));colors.append(m)
     faces.append(tuple(range(len(verts)-n,len(verts))));colors.append(m)
    def skirt(p,rows,N=16):
     if bone:
      for (z,a,h,m),(zz,aa,hh,_) in zip(rows,rows[1:]):
       start=len(verts)
       for level,rx,ry in ((z,a,h),(zz,aa,hh)):
        verts.extend(ring(V(p)+V((0,0,level)),rx,ry,tau*i/N) for i in range(N))
       groups.setdefault(bone,[]).extend(range(start,start+2*N))
       for i in range(N):
        j=(i+1)%N
        smooth_faces.append(len(faces))
        faces.append((start+i,start+j,start+j+N,start+i+N));colors.append(m)
      return
     for (z,a,h,m),(zz,aa,hh,_) in zip(rows,rows[1:]):
      for i in range(N):
       t=tau*i/N;v=t+tau/N
       face([ring(V(p)+V((0,0,z)),a,h,t),ring(V(p)+V((0,0,z)),a,h,v),ring(V(p)+V((0,0,zz)),aa,hh,v),ring(V(p)+V((0,0,zz)),aa,hh,t)],m)
    def band(p,z,a,h,m,n=14,w=.054):
     for i in range(n):
      t=tau*i/n
      face([ring(V(p)+V((0,0,z)),a,h,t-.18),ring(V(p)+V((0,0,z-w)),a,h,t),ring(V(p)+V((0,0,z)),a,h,t+.18),ring(V(p)+V((0,0,z+w)),a,h,t)],m)
    def pillar(p,z,a,m):tube(p,V(p)+V((0,0,z)),a,a,m)
    group('01 • Valley')
    def light(n,kind,p,power,color):
     ob=obj(n,d.lights.new(n,kind));ob.location=p;ob.data.energy=power;ob.data.color=color;return ob
    sun=light('Afternoon','SUN',(6,-9,12),3.3,(1,.83,.62))
    sun.rotation_euler=V((.52,.43,-.87)).to_track_quat('-Z','Y').to_euler();sun.data.angle=.14
    fill=light('Sky fill','SUN',(0,0,9),1.15,(.66,.8,1))
    fill.rotation_euler=V((-.38,-.2,-1)).to_track_quat('-Z','Y').to_euler();fill.data.use_shadow=False
    bounce=light('Warm portrait fill','SUN',(0,-5,4),.98,(1,.79,.67))
    bounce.rotation_euler=V((-.14,1,-.16)).to_track_quat('-Z','Y').to_euler()
    bounce.data.use_shadow=False
    for f,color,en in [(at(1651),(1,.86,.69),3.5),(at(3950),(1,.81,.58),3.5),(at(4515),(1,.45,.2),2.6)]:
     sun.data.color=color;sun.data.energy=en
     for path in ['color','energy']:sun.data.keyframe_insert(path,frame=f)
    for f,color in [(at(1651),(.28,.77,1.45,1)),(at(4020),(.28,.77,1.45,1)),(at(4515),(2,.57,.32,1))]:
     bg.inputs[0].default_value=color;bg.inputs[0].keyframe_insert('default_value',frame=f)
    if spotlight:
     edge=light('Sunset rim','SUN',(0,6,5),2.15,(1,.69,.43))
     edge.rotation_euler=V((.36,-1,-.28)).to_track_quat('-Z','Y').to_euler()
     edge.data.use_shadow=False
     bounce.data.energy=1.32
     keylight=light('Softbox • cast','AREA',(-2.3,-6,4.7),185,(1,.89,.77))
     keylight.data.shape='DISK';keylight.data.size=4.2
     keylight.rotation_euler=V((2.3,5,-3.2)).to_track_quat('-Z','Y').to_euler()
     keylight.data.use_shadow=False
    # Smooth river banks with a gap for water.
    def bank(y):return 15+2.8*sin(.17*y)+.042*y
    if not scenic:
     for y in range(-120,160,2):
      for x1,x2 in [(-200,0),(6,200)]:
       face([((bank(v) if abs(x)<10 else 0)+x,v,-.025) for x,v in [(x1,y),(x2,y),(x2,y+2),(x1,y+2)]],greens[0])
      face([(bank(v)+x,v,-.09) for x,v in [(0,y),(6,y),(6,y+2),(0,y+2)]],water)
     terrain=finish('Meadow and channel')
     if not circle:terrain.location.z=.025
     for i in range(240):
      y=u(-45,75);x=bank(y)+u(.3,5.4)
      orb((x,y,-.075),u(.025,.11),u(.08,.7),.012,pick([mint,foam]),5,2)
     rip=finish('River glints')
     motion(rip,'location',{1:(0,0,0),24:(.2,.84,0),48:(0,0,0)},True)
     for i in range(75):
      a=u(0,tau);rr=u(55,110);h=u(12,41);x,y=rr*cos(a),rr*sin(a)
      tube((x,y,-6),(x+2,y,h),u(15,35),.65,far if rr>77 else mtn,10)
      if h>30:tube((x+1.6,y,h*.79),(x+2,y,h+.35),5,.1,peak,9)
     for i in range(32):
      a=u(0,tau);rr=u(26,59);x,y=rr*cos(a),rr*sin(a)
      orb((x,y,-1),u(7,21),u(8,18),u(3,12),pick(greens[2:5]),11,6)
     finish('Highlands')
     for i in range(24):
      x=u(-85,85);y=u(50,84);z=u(15,37)
      for j in range(8):orb((x+u(-10,10),y+u(-2,2),z+u(-1,1)),u(3,8),4,u(1,3.2),peak,8,4)
     cloud=finish('Trade wind clouds')
     motion(cloud,'location',{at(1651):(-8,0,0),at(4515):(10,0,0)})
     orb((24,82,24),5,5,5,sunmat,18,10);disc=finish('Setting sun')
     motion(disc,'location',{at(1651):(0,0,9),at(3920):(0,0,5),at(4515):(0,0,-7)})
     for i,m in enumerate([rose,orange,yellow,lime,aqua,blue,violet]):
      for j in range(65):
       def arc(k,q):
        t=pi*k/65;rr=31-i*.55-q
        return (-18+rr*cos(t),73,rr*sin(t)-.4)
       face([arc(j,0),arc(j+1,0),arc(j+1,.58),arc(j,.58)],m)
     finish('Rainbow')
     group('02 • Orchard')
     for i in range(8):
      pillar((0,0,0),3.4,.23,umber)
      for j in range(8):
       a=j*2.4;t=(cos(a)*1.22,sin(a)*1.22,u(3.2,5.1))
       tube((0,0,1.8),t,.135,.041,wood,6)
       orb(t,u(1,1.65),1.25,u(.9,1.5),pick([rose,cream,rose]) if i%4==0 else pick(greens[1:]),7,4)
      tree=finish('Flowering almond')
      dynamics.canopy(tree,end,wind_scale,anim,i)
      for j in range(26):
       a=u(0,tau);radius=u(14,48)
       x=radius*cos(a);y=radius*sin(a)
       if bank(y)-1<x<bank(y)+7:x+=10
       if y< -8 and abs(x)<16:x+=24 if x>0 else -24
       if y>10 and abs(x)<12 and j%3:x+=17 if x>0 else -17
       o=tree if j==0 else obj('Orchard',tree.data);o.location=(x,y,0);q=u(.58,1.45);o.scale=(q,q,q)
       o.rotation_euler.z=.18*sin(a)
    else:
     from . import worlds
     group('02 • Scenic environment')
     s["accent_frames"]=grid[::2]
     worlds.build(world,s,end,obj,mat,face,finish,orb,tube,motion,anim,greens,wood,cream,rose,gold,sun)
     direction=worlds.WORLDS[world][4]
    # Flower clumps scattered along the edge of the dance ground.
    for i in range(2200):
     a=u(0,tau);rr=u(6.7,17);x=rr*cos(a);y=rr*sin(a)
     if x>bank(y)-.3 or (scenic and y>6.7):continue
     z=u(.11,.46)
     for j in range(3):
      dx=u(-.075,.075)
      face([(x+dx-.036,y,0),(x+dx+.04,y,0),(x+dx+.1,y+.1,z)],pick(greens[:3]))
     if i%4==0:
      m=pick([yellow,cream,rose,orange])
      for j in range(5):orb((x+.12+.085*cos(tau*j/5),y+.1+.085*sin(tau*j/5),z),.075,.073,.05,m,4,2)
      orb((x+.12,y+.1,z+.05),.064,.06,.04,gold,5,3)
    grass=finish('Wildflower bank')
    dynamics.vegetation(grass,end,.34,wind_scale,anim)
    group('03 • The gathering')
    if not scenic:
     for i in range(12):
      if i in [8,9,10]:continue
      a=tau*i/12
      x,y=9.3*cos(a),9.3*sin(a)
      pillar((x,y,0),5.2,.074,wood)
      for j in range(3):pillar((x,y,4.65+j*.18),.08,.082,pick(bright))
      orb((x,y,5.24),.14,.14,.2,gold)
     for i in range(12):
      if i in [7,8,9,10]:continue
      def post(t):return V((9.3*cos(tau*t/12),9.3*sin(tau*t/12),5.1))
      def line(t):return post(i).lerp(post(i+1),t)-V((0,0,.62*sin(t*pi)))
      for j in range(10):
       p=line(j/10);q=line((j+1)/10)
       tube(p,q,.014,.014,umber,4)
       if j==5:
        tube(p,p-V((0,0,.86)),.012,.012,wood)
        orb(p-V((0,0,1.07)),.25,.25,.34,lamp)
        continue
       face([p,q,(p+q)*.5-V((0,0,u(.35,.68)))],pick(bright))
     flags=finish('Garlands')
     flags.shape_key_add(name='Rest');flag=flags.shape_key_add(name='Flutter')
     for p in flag.data:
      if p.co.z>3.77 and p.co.z<4.78:p.co.y+=.13*sin(p.co.x*4)
     anim(flags.data.shape_keys,'key_blocks["Flutter"].value',0,[1,13,23,37],[0,1,.7,0],True)
    # Pop stage
    local=world in ('CRATER','FALLS','SAVANNA')
    if local:
     trim=mat('Enamel trim',{'CRATER':'23574b','FALLS':'0c6872','SAVANNA':'863828'}[world])
     tan=mat('Honey maple','cd904c' if world=='SAVANNA' else 'd3aa76')
    if animals:
     from . import wildlife
     group('03 • Wildlife trail')
     wildlife.build(world,end,obj,finish,face,tube,orb,mat,motion,anim)
     group('03 • Performance')
    if circle:
     for i in range(96):
      a=tau*i/96;q=tau*(i+1)/96
      for j,(start,outer_radius,m) in enumerate([(0,4.95,tan),(4.95,5.12,cream),(5.12,5.25,navy),(5.25,5.81,trim if local else blue if i%2 else violet),(5.81,5.92,navy),(5.92,6,cream)]):
       face([rad for rad in [ring((0,0,0),start,start,a),ring((0,0,0),outer_radius,outer_radius,a),ring((0,0,0),outer_radius,outer_radius,q),ring((0,0,0),start,start,q)]],m)
      if i%2==0:face([ring((0,0,.006),rr,rr,t) for rr,t in [(5.53,a-.055),(5.31,a),(5.53,a+.055),(5.75,a)]],yellow)
     finish('Dance circle')
    if not scenic:
     for i in range(19):
      x,y=pick([-1,1])*u(5.6,8),u(1,7)
      z=u(3.3,7)
      tube((0,0,0),(.25,0,z),.009,.009,cream,4)
      orb((.25,0,z),.31,.31,.42,pick(bright))
      o=finish('Balloon');o.location=(x,y,0)
      motion(o,'rotation_euler',{1:(0,-.11,0),45+i:(.06,.09,0),90+2*i:(0,-.11,0)},True)
    # Palm bottom projected onto the 22-sided membrane at full contact.
    # The triangle height interpolates between the vibrating centre and rim.
    drum_offset=.68
    palm_reach=.47
    strike_radius=V((.124,drum_offset-palm_reach+.014,0)).length/.331
    def strike_height(accent):
     centre=.93-.024*min(1,max(0,accent))
     return centre+(.928-centre)*strike_radius+.041
    def drum(x,y,q,style):
     p=(0,0,0)
     shell=blue if style else rose
     rows=[(.415,.35,.35,navy),(.45,.35,.35,ivory),(.47,.345,.345,shell),(.81,.345,.345,ivory),(.835,.35,.35,navy),(.915,.35,.35,ivory)]
     skirt(p,rows,32)
     for j in range(10):
      a=tau*j/10
      tube(ring((0,0,.45),.35,.35,a),ring((0,0,.87),.35,.35,a),.012,.012,ivory,6)
     for j in range(3):
      a=tau*j/3
      tube(ring((0,0,.02),.39,.39,a),ring((0,0,.53),.35,.35,a),.019,.019,navy)
     pillar((0,0,.883),.015,.337,cream)
     body=finish('Stage tom');body.location=(x,y,0);body.scale=(q,)*3
     for j in range(22):face([(0,0,.93),ring((0,0,.928),.331,.331,tau*j/22),ring((0,0,.928),.331,.331,tau*(j+1)/22)],cream)
     head=finish('Hide');head.location=(x,y,0);head.scale=(q,)*3
     head.shape_key_add(name='Rest');key=head.shape_key_add(name='Resonance')
     for p in key.data:
      if p.co.xy.length<.02:p.co.z-=.024
     times=[];values=[]
     for f in grid:
      times.extend([f-2,f,f+2,f+4]);values.extend([0,strength[f],.18*strength[f],0])
     anim(head.data.shape_keys,'key_blocks["Resonance"].value',0,times,values)
    def solve(a,b,normal,L):
     axis=b-a;mid=(a+b)/2
     v=axis.normalized();bend=normal-v*v.dot(normal)
     return mid+bend.normalized()*sqrt(max(.0002,L*L-(axis.length*.5)**2))
    # Bake inverse-kinematic two-link chains into named bones.
    def performer(idx,x,y,size,role,heading):
     nonlocal bone
     skincol=skin[idx%len(skin)];main=pop[idx%8];accent=[ivory,navy,ivory,cream,navy,ivory,cream,navy][idx%8]
     if idx==12:main=blue;accent=ivory
     if idx==8:main=aqua;accent=navy
     if idx==7:main=rose;accent=ivory
     if idx==2:main=aqua;accent=navy
     music=role=='drums';dress=idx%2 and not music
     lead=idx==12 and character!='CLASSIC'
     if lead:
      tone_id,look,eye_id,skincol,main,accent,dress={
       'MIRA':(3,3,1,skin[1],rose,yellow,True),
       'FINN':(2,2,0,skin[2],aqua,navy,False),
       'LUMI':(5,1,3,skin[0],pop[3],cream,False)}[character]
     outfit=s.get('rs_outfit','DEFAULT') if idx==12 else 'DEFAULT'
     if outfit=='TRAIL':main,accent,dress=orange,cream,False
     elif outfit=='GALA':main,accent,dress=pop[6],gold,True
     elif outfit=='SPORT':main,accent,dress=blue,aqua,False
     if idx==12 and 'rs_fabric' in s and 'rs_trim' in s:
      def dye(name,key):
       material=mat(name,'ffffff')
       color=tuple(s[key])+(1,)
       material.diffuse_color=color
       shader=material.node_tree.nodes.get('Principled BSDF')
       for slot in ('Base Color','Emission Color'):shader.inputs[slot].default_value=color
       return material
      main,accent=dye('Lead fabric','rs_fabric'),dye('Lead trim','rs_trim')
     root=obj(role+' • '+str(idx))
     root.location=(x,y,0);root.scale=(size,)*3;root.rotation_euler.z=heading
     before_cast=set(col.objects) if travel and idx!=12 else None
     if music:drum(x+drum_offset*size*sin(heading),y-drum_offset*size*cos(heading),size,idx%2)
     # All unposed parts use the same local origin and are attached to a bone.
     parts={}
     bone='Chest'
     skirt((0,0,0),[(-.08,.21,.166,navy),(-.06,.21,.166,ivory),(-.04,.211,.166,main),(.29,.237,.163,accent),(.314,.237,.163,main),(.435,.232,.149,main),(.5,.12,.11,accent),(.526,.106,.097,accent)],24)
     pillar((0,0,.45),.18,.084,skincol)
     skirt((0,0,0),[(.467,.19,.139,navy),(.484,.178,.133,accent),(.50,.148,.117,main),(.535,.114,.105,navy)],28)
     for side in (-1,1):
      for k in range(6):
       a=.048+k*.019
       def seam(t):return (side*t,-.169*sqrt(1-(t/.218)**2),.035+(t-.048)*.42)
       tube(seam(a),seam(a+.019),.005,.005,accent,6)
     if idx%2 or outfit=='TRAIL':
      orb((0,.067,.462),.215,.146,.092,main,16,8)
      for side in (-1,1):
       tube((side*.055,-.132,.479),(side*.068,-.171,.263),.007,.007,ivory)
       tube((side*.068,-.171,.263),(side*.068,-.172,.235),.008,.008,navy)
     else:
      tube((0,-.168,-.04),(0,-.155,.434),.008,.008,ivory)
      for j in range(5):
       orb((.018,-.168+.0028*j,.018+.086*j),.011,.009,.011,navy)
     for j in range(10):
      def point(k):
       a=pi/2+pi*k/5
       r=.05 if k%2==0 else .023
       return (.126+r*cos(a),-.172*sqrt(1-((.126+r*cos(a))/.229)**2),.185+r*sin(a))
      face([(.126,-.144,.185),point(j),point(j+1)],yellow if idx%2 else ivory)
     for h in [-1,1]:
      orb((h*.226,0,.39),.102,.118,.115,main,10,6)
     bone='Head'
     tone=tone_id if lead else 2 if idx==8 else idx%len(coils)
     haircol=coils[tone]
     detail=idx<13
     start=len(verts)
     orb((0,0,.004),.219,.207,.25,skincol,40 if detail else 24,26 if detail else 16)
     for pt in range(start,len(verts)):
      xh,yh,zh=verts[pt]
      verts[pt]=(xh*(1-.22*max(0,-zh/.25)**1.6),yh,zh)
     if detail and idx%3!=2:
      for side in (-1,1):
       for xx,zz in ((.099,-.063),(.116,-.051),(.133,-.059),(.108,-.077),(.142,-.044)):
        yy=-.207*sqrt(max(0,1-((zz-.004)/.25)**2-(xx/(.219*(1-.22*(-zz/.25)**1.6)))**2))
        orb((side*xx,yy-.0006,zz),.0035,.0027,.0031,fleck,7,4)

     for h in [-1,1]:
      orb((h*.21,-.007,-.019),.046,.042,.064,skincol,10,6)
      orb((h*.224,-.043,-.021),.02,.009,.032,coral)
      if dress:
       orb((h*.225,-.042,-.078),.017,.014,.019,gold)
       orb((h*.225,-.042,-.106),.018,.015,.025,accent)
     eyelids=len(verts)
     irises=[]
     for h in [-1,1]:
      cx=h*.083
      orb((cx,-.192,.017),.062,.027,.058,hair,16,10)
      orb((cx,-.196,.013),.059,.027,.054,ivory,16,10)
      iris_start=len(verts)
      orb((cx-h*.006,-.214,.012),.040,.015,.045,limbal,20,12)
      orb((cx-h*.006,-.217,.012),.036,.015,.041,eyes[eye_id if lead else idx%5],20,12)
      if detail:
       for j in range(10):
        angle=pi*(1.13+.74*j/9)
        orb((cx-h*.006+.029*cos(angle),-.226,.012+.033*sin(angle)),.0015,.0016,.0027,streaks[1],6,4)
      orb((cx-h*.006,-.226,.015),.025,.011,.031,ink,20,12)
      orb((cx-h*.006-.012,-.238,.033),.011,.005,.012,glint,8,5)
      orb((cx-h*.006+.012,-.238,.004),.004,.004,.005,glint,6,4)
      irises.extend(range(iris_start,len(verts)))
     eyeend=len(verts)
     if lead:
      for k in range(eyelids,eyeend):
       xx,yy,zz=verts[k]
       cx=.083 if xx>0 else -.083
       verts[k]=(cx+(xx-cx)*1.095,yy,.012+(zz-.012)*1.13)
     for h in [-1,1]:
      def brow(t):
       return (h*(.034+.105*t),-.203+.047*t,.094+.024*sin(t*pi)-.003*t)
      for j in range(5):
       tube(brow(j/5),brow((j+1)/5),.010-j*.0013,.009-j*.0013,haircol,8)
     brows=range(eyeend,len(verts))
     orb((0,-.205,-.033),.031,.026,.026,skincol,12,8)
     # Curved smile, ivory tooth line and a sliver of tongue.
     mouth_start=len(verts)
     def lip_point(t,u):
      z=-.103+.031*t*t-u*(.045+.011*(idx%3))*(1-t*t)**.75
      return (.083*t,-.212+.018*t*t+.42*(-z-.093),z)
     for j in range(16):
      a=j/8-1;z=a+.125
      for top,bottom,m in [(0,.09,lip),(.09,.44,ivory),(.44,.74,ink),(.74,1,coral)]:
       face([lip_point(a,top),lip_point(a,bottom),lip_point(z,bottom),lip_point(z,top)],m)
     mouth=range(mouth_start,len(verts))
     orb((0,.042,.152),.234,.221,.157,haircol,16,10)
     style_id=look if lead else 2 if idx==12 else idx%6
     # Side-swept fringe and layered temple locks
     for side in [-1,1]:
      orb((side*.197,.013,.089),.044,.141,.107,haircol,12,8)
     if style_id not in (0,5):
      flip=-1 if style_id in (1,4) or idx==8 else 1
      shine=streaks[tone]
      for j in range(5):
       h=flip if j<3 else -flip
       start=(-.083*flip,-.077,.236)
       peak=(h*(.09+.036*j),-.236+.009*j,.33-.032*j)
       endtip=(h*(.206-.046*(j%3)),-.114-.044*(j%3),.104+.018*(j%3))
       lock(start,peak,endtip,.056,.058,haircol if j%2==0 else shine)
      for h in (-1,1):
       lock((h*.11,-.09,.227),(h*.237,-.113,.175),(h*.198,-.085,.027),.043,.046,haircol)
      if style_id==3:
       for h in (-1,1):
        orb((h*.177,.049,.235),.103,.101,.104,haircol,16,10)
        orb((h*.158,.028,.19),.088,.091,.03,main,12,8)
     if lead and look==3:
      for h in (-1,1):
       for j in range(9):
        a=tau*j/9
        orb((h*.177+.078*cos(a),.029,.236+.078*sin(a)),.039,.069,.037,shine if j%3==0 else haircol,12,8)
       for j in range(5):
        a=tau*j/5
        orb((h*.206+.025*cos(a),-.062,.216+.025*sin(a)),.017,.012,.017,ivory,10,6)
       orb((h*.206,-.075,.216),.016,.013,.016,gold)
     if idx==8 or (lead and look==2):
      for j in range(7):
       q=(j-3)/3
       lock((q*.15,-.071,.185),(q*.21,-.196,.318),(q*.216+.063,-.104,.385-.096*q*q),.046,.054,haircol if j%3 else shine)
     if style_id in (1,3,4):
      orb((0,.134,.041),.23,.127,.239,haircol,16,10)
      for side in [-1,1]:
       orb((side*.197,.058,.021),.065,.123,.195 if style_id==3 else .155,haircol,12,8)
     if style_id==1:
      orb((0,.186,.252),.088,.092,.093,main)
      orb((0,.269,.132),.113,.114,.217,haircol,16,10)
      for side in (-1,1):
       orb((side*.061,-.011,.316),.078,.048,.05,main)
      orb((0,-.046,.315),.031,.024,.032,ivory)
     if style_id in (0,5):
      orb((0,.007,.213),.255,.255,.151,main,20,10)
      orb((0,-.203,.17),.224,.154,.019,accent,24,6)
      orb((0,.007,.351),.024,.024,.014,accent)
      orb((0,-.226,.242),.039,.011,.039,ivory)
     if style_id in (2,4):
      for j in range(14):
       def arc(k):
        return (.252*cos(pi*k/14),.012,.033+.307*sin(pi*k/14))
       tube(arc(j),arc(j+1),.023,.023,navy,8)
      for side in [-1,1]:
       orb((side*.247,0,.017),.061,.102,.104,navy,14,8)
       orb((side*.278,-.01,.017),.048,.088,.087,main,14,8)
       orb((side*.313,-.01,.017),.02,.052,.052,ivory,12,8)
       orb((side*.329,-.01,.017),.009,.034,.034,navy,12,8)
       orb((side*.337,-.01,.017),.005,.019,.019,accent if idx!=2 else aqua,12,8)
     locks=len(verts)
     if lead:
      for h in (-1,1):
       for j in range(3):
        length=(.26 if look==1 else .19 if look==3 else .076)-j*.014
        lock((h*.159,-.087,.171),(h*(.212+j*.007),-.151+j*.02,.093),
             (h*(.176+j*.014),-.117+j*.016,.13-length),.023,.022,shine if j==1 else haircol)
      if look==1:
       for j in range(9):
        a=tau*j/9
        lock((0,.19,.247),(.13*cos(a),.45+.08*sin(a),.221),(.105*cos(a),.36+.09*sin(a),-.188+.04*sin(a)),.061,.06,shine if j%3==0 else haircol)
     strands=range(locks,len(verts))
     bone='Fabric'
     if outfit=='GALA':
      skirt((0,0,0),[(-.392,.431,.46,navy),(-.378,.426,.452,accent),(-.358,.418,.446,main),
           (-.325,.407,.433,accent),(-.312,.4,.422,main),(-.17,.337,.335,main),
           (-.04,.276,.232,accent),(.03,.234,.186,main)],32)
     elif dress:
      skirt((0,0,0),[(-.397,.313,.272,navy),(-.374,.306,.265,ivory),(-.351,.299,.258,navy),(-.325,.294,.252,main),(.03,.192,.163,main)],24)
     else:orb((0,0,-.03),.216,.161,.14,navy)
     pivots={}
     for h in [-1,1]:
      for name,length,width,colr in [('Thigh',.46,.096,navy),('Calf',.46,.072,skincol),('Arm',.326,.069,skincol),('Forearm',.326,.055,skincol)]:
       bone=name+str(h)
       tube((0,0,0),(0,length,0),width,width*.83,colr)
       orb((0,0,0),width,width,width,colr)
       begin=len(verts)
       if outfit=='TRAIL' and name in ('Arm','Forearm'):
        if name=='Arm':
         tube((0,0,0),(0,.326,0),.092,.082,main,segments=4)
         sleeve_end=len(verts)
         orb((0,.326,0),.083,.084,.083,main)
        else:
         tube((0,0,0),(0,dynamics.TRAIL_TRIM_START,0),.081,.074,main)
         tube((0,dynamics.TRAIL_TRIM_START,0),(0,dynamics.TRAIL_TRIM_END,0),.074,.061,accent)
       elif name=='Forearm':
        tube((0,.244,0),(0,.282,0),.058,.058,main)
       elif name=='Arm':
        tube((0,0,0),(0,.128,0),.087,.08,main)
        tube((0,.105,0),(0,.129,0),.083,.082,accent)
        tube((0,.126,0),(0,.134,0),.083,.082,ivory)
       if name in ('Arm','Forearm'):
        stop=sleeve_end if outfit=='TRAIL' and name=='Arm' else len(verts)
        parts[('Sleeve' if name=='Arm' else 'Cuff')+str(h)]=range(begin,stop)
      bone='Hand'+str(h)
      orb((0,.014,0),.059,.065,.041,skincol,12,8)
      for finger in range(4):
       if articulated:
        bone=f'Finger{finger}.{h}'
        pivots[bone]=('Hand'+str(h),((finger-1.5)*.026,-.012,0),.075)
       orb(((finger-1.5)*.026,-.043,.002),.016,.047-.005*abs(finger-1),.022,skincol,8,6)
      if articulated:
       bone='Thumb'+str(h)
       pivots[bone]=('Hand'+str(h),(-h*.042,.008,0),.055)
      orb((-h*.052,-.013,.017),.025,.045,.026,skincol,10,6)
      bone='Shoe'+str(h)
      start_sole=len(verts)
      orb((0,-.051,-.055),.099,.16,.04,ivory,12,6)
      if articulated and idx==12 and h==1:
       sole_profile=set((y0,z0) for _,y0,z0 in verts[start_sole:])
      orb((0,-.064,-.013),.094,.148,.065,main,18,10)
      if articulated:
       bone='Toe'+str(h)
       pivots[bone]=('Shoe'+str(h),(0,-.109,-.026),.08)
      orb((0,-.16,-.026),.079,.061,.036,ivory,14,8)
      bone='Shoe'+str(h)
      orb((0,.003,.016),.092,.093,.044,accent,16,8)
      for side in (-1,1):
       tube((side*.091,-.053,-.026),(side*.087,-.016,.008),.009,.009,ivory,7)
      begin=len(verts)
      for lace in range(3):
       for side in (-1,1):tube((0,-.115+lace*.023,.043),(side*.045,-.115+lace*.023,.039),.006,.006,ivory,6)
      parts['Lace'+str(h)]=range(begin,len(verts))
     for part in ('Chest','Fabric','Thigh1','Thigh-1'):parts[part]=groups[part]
     bone=None
     names=[name for name in groups if name not in pivots]
     mesh=finish('Pop crew • %02d'%idx)
     if idx==12:mesh['outfit']=outfit
     mesh.shape_key_add(name='Rest')
     blink=mesh.shape_key_add(name='Blink')
     for point in range(eyelids,eyeend):
      v=blink.data[point].co
      v.z=.012+(v.z-.012)*.085
     delay=44+(idx*37)%80
     anim(mesh.data.shape_keys,'key_blocks["Blink"].value',0,[1,delay,delay+3,delay+5,delay+9,delay+45],[0,0,1,1,0,0],True)
     singing=singing_track is not None and (idx==12 or (singer=='GROUP' and role=='dance'))
     if singing:
      from .singing import bake
      bake(mesh,mouth,singing_track,anim)
     if lead:
      mesh['character']=character
      expression=mesh.shape_key_add(name='Bright eyes',from_mix=False)
      for k in brows:
       v=expression.data[k].co
       v.z+=.019 if v.x>0 else .013
       v.y+=.007
      from numpy import array,clip
      cues=array([.52*energy[f]+.32*low[f]+.15*sin(pi*rhythm(f)) for f in range(1,end+1)])
      anim(mesh.data.shape_keys,expression.path_from_id('value'),0,range(1,end+1),clip(dynamics.spring(cues,3,.78),0,1))
     if articulated:
      from . import expressions
      expressions.bake(mesh,irises,brows,mouth,idx,end,delay,grid,energy,story,travel,anim)
     rig=obj('Rig • %02d'%idx,d.armatures.new('Dance skeleton'))
     mesh.parent=root;rig.parent=root
     b.context.view_layer.objects.active=rig;rig.select_set(True)
     b.ops.object.mode_set(mode='EDIT')
     for name in names:
      bn=rig.data.edit_bones.new(name);bn.head=(0,0,0);bn.tail=(0,.15,0)
     for name,(parent,origin,length) in pivots.items():
      bn=rig.data.edit_bones.new(name)
      bn.parent=rig.data.edit_bones[parent]
      bn.head=origin
      bn.tail=V(origin)+V((0,length,0))
     b.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
     mod=mesh.modifiers.new('Articulation','ARMATURE');mod.object=rig
     # Contact shadows for the software pass.
     orb((x,y,.012),.47*size,.29*size,.009,shadow,12,3);ground=finish('Grounding')
     if before_cast is not None:
      for extra in set(col.objects)-before_cast:
       if extra.type!='MESH':continue
       for cut,theme,_ in story['shots']:
        extra.hide_render=theme=='Journey'
        extra.keyframe_insert('hide_render',frame=cut)
     phase=idx*1.94
     times=sorted(set(list(range(1,end+1,4))+[f for f in grid if 1<=f<=end]+[end]))
     if physics:
      times=sorted(set(times).union(range(1,end+1,2)))
     if (gesture_delta or hope_frames or refrain_mix) and role=='dance':
      times=sorted(set(times).union(gesture_delta,hope_frames,refrain_mix))
     if transfers and not music:times=sorted(transfers.union(times))
     # Sample the lead's fast shuffle on each frame so interpolated
     # forearm rotation tracks the hand through changes of direction.
     if idx==12 and 'SHUFFLE' in phrases:
      times=sorted(set(times).union(f for f in range(1,end+1)
                   if phrases[min(len(phrases)-1,int(max(0,rhythm(f))//8))]=='SHUFFLE'))
     hiking=idx==12 and bool(travel)
     turns={}
     planned_turns=vocal_spins if singing else spins
     if role=='dance' and not hiking and planned_turns:
      rotations={}
      offsets={}
      for j,beat_frame in enumerate(planned_turns):
       start=beat_frame+idx%3*3
       side=1 if (idx+j)%2 else -1
       # Rotate around the bottom vertex of the planted shoe. Keep the
       # contact shadow under the moving body, in world coordinates.
       pivot=V((side*.115,-.051,0))
       origin=Matrix.Rotation(heading,3,'Z')@pivot
       for k in range(-10,47):
        f=start+k
        weight=stride.smooth(min(k+10,46-k)/10)
        turns[f]=(side,weight)
        angle=heading+tau*(j+stride.smooth(k/36))
        rotations[f]=angle
        offsets[f]=(origin-Matrix.Rotation(angle,3,'Z')@pivot)*size
      times=sorted(set(times).union(turns))
      anim(root,'rotation_euler',2,list(rotations),list(rotations.values()))
      for axis,base in enumerate((x,y)):
       shifts=[v[axis] for v in offsets.values()]
       anim(root,'location',axis,list(offsets),[base+d for d in shifts])
       anim(ground,'location',axis,list(offsets),shifts)
     if hiking:
      times=sorted(set(times).union(route))
      ys=[travel[f][0] if f in travel else y for f in route]
      anim(root,'location',1,route,ys,holds=trail_cuts)
      anim(ground,'location',1,route,[v-y for v in ys],holds=trail_cuts)
     knee_drive=[]
     samples={name:[] for name in names}
     body=velocity=0.
     previous=1
     def pose(name,p,rot=None,stretch=1):
      if rot is None:rot=Matrix.Identity(3).to_quaternion()
      if samples[name] and sum(a*b for a,b in zip(samples[name][-1][3:7],rot))<0:rot.negate()
      samples[name].append((*p,*rot,stretch))
     def link(name,p,q,l):
      v=q-p;pose(name,p,V((0,1,0)).rotation_difference(v.normalized()),v.length/l)
     for f in times:
      beat=rhythm(f);t=pi*beat;turn=t+phase
      drive=energy[f]; bass=low[f]
      power=min(1,drive*1.18)
      # Phrase changes occur at planted feet. The group shares timing but
      # each dancer leads with a slightly different shoulder and arm phase.
      phrase=int(max(0,beat)//8)
      move=phrases[min(phrase,len(phrases)-1)]
      cue='';blend=0
      if story:
       ix=bisect.bisect_right(cuts,f)-1
       start,cue,label=sections[ix]
       blend=min(1,(f-start)/7,((cuts[ix+1] if ix+1<len(cuts) else end+8)-f)/7)
       if style=='AUTO' and cue in director.THEMES:
        move=director.THEMES[cue][1]
        if label=='Refrain' and cue in ('Unity','Party'):move='BOUNCE' if drive>.65 else 'CLAP'
      active=((idx+int(max(0,beat)//2))%2==0)
      if move=='REPLY' and not active:power*=.42
      if move=='SWAY':power*=.68
      if move=='REST':power*=.16
      spring=(.5-.5*cos(2*t))
      high=0 if music else spring**3*max(0,drive-.43)*(.32 if role=='dance' else .08)*(1 if move=="BOUNCE" else .06)
      compression=0
      if physics:
       high,compression=dynamics.flight(f,beat,grid,energy,role,move,size)
      sway=(.038 if music else .09)*sin(t+.17*sin(phase))*power
      if not music and move=='GROOVE':
       sway+=.047*power*sin(2*t)
      hips=V((sway,.006,.887+power*(.076*spring-.048)+high-physics*compression))
      turn_side,weight=turns.get(f,(0,0.))
      if weight:
       hips=hips.lerp(V((turn_side*.092,-.027,.931+.012*spring)),weight)
      if music:hips.z=.927+power*(.045*spring-.023)
      roll=.122*sin(t+.25*sin(phase))*power
      if physics:
       for tick in range(4*(f-previous)):
        velocity+=(210*(roll-body)-16*velocity)/120
        body+=velocity/120
       previous=f
       roll+=physics*.56*(body-roll)
      trek=travel.get(f) if hiking else None
      if trek:
       _,phase_walk,look,signed_steps=trek
       direction=1 if signed_steps>0 else -1
       steps=abs(signed_steps)
       # Look progresses linearly from zero to one. Its frame increment
       # gives the available settling time even on a reverse trail segment.
       blend=0.
       if look:
        intervals=1/(look-travel[f-1][2])
        blend=stride.smooth((intervals-15)/15)
       settle=min(1.,look*(1 if steps<=2 else 1.5+1.5*blend))
       gesture=stride.smooth((steps-1)/4) if steps<=2 else .5+.5*blend
       swing=direction*sin(pi*phase_walk)
       hips=V((.027*swing,.006,.853+.035*swing*swing))
       roll=.04*swing
      pose('Chest',hips,Matrix.Rotation(roll,3,'Y').to_quaternion())
      pose('Fabric',hips,Matrix.Rotation(.11*power*sin(turn-.55),3,'Y').to_quaternion())
      if trek:
       glance=(1-blend)*sin(pi*look)**2+blend*sin(look*pi*1.4)
       yaw=.12*sin(phase_walk*1.6)+.62*gesture*glance
       pose('Head',hips+V((0,0,.718)),(Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(-.13*gesture*look,3,'X')).to_quaternion())
      else:pose('Head',hips+V((roll*.55,0,.718+.023*power*sin(2*t))), (Matrix.Rotation(.21*power*sin(turn*.53),3,'Z')@Matrix.Rotation(.126*power*cos(t*2),3,'X')).to_quaternion())
      vocal_weight=0.
      if singing:
       # Keep the contact plane intact while easing claps down for vocals.
       jaw,lips=singing_track
       vocal_weight=max((1-abs(i+1-f)/6 for i in range(max(0,f-6),min(f+5,len(jaw),len(lips)))
                   if jaw[i]>=.1 or abs(lips[i])>=.09),default=0.)
      for h in [-1,1]:
       step=max(0,h*sin(t))**2*power*(.018 if music else .08+.116*bass)
       if not music and move=='SHUFFLE':
        foot_phase=2*t
        interval=shuffle_beats.get(int(beat))
        if interval and interval[0]<=f<interval[2]:
         start_beat,mid,end_beat=interval
         foot_phase=pi*((f-start_beat)/(mid-start_beat) if f<mid else 1+(f-mid)/(end_beat-mid))
        step=.145*power*max(0,h*sin(foot_phase))**2
       ankle=V((h*(.155+.29*step),(-.66 if phrase%2 else -.27)*step,.096+high+step))
       if weight:
        target=V((h*.115,0,.095)) if h==turn_side else V((h*.155,.135,.218+.035*spring))
        ankle=ankle.lerp(target,weight)
       if music:ankle.x=h*.225
       if trek:
        n=min(int(phase_walk),steps-1)
        q=phase_walk-n
        moving=(h==1)==(n%2==0)
        before=max(0,n-1)
        contact=before+(n+1-before)*q*q*(3-2*q) if moving else n
        if look and not moving:contact=n+stride.smooth(settle)
        ankle=V((h*.114,direction*(phase_walk-contact)*.46/size,.096+(.12*sin(pi*q)**2 if moving else .09*sin(pi*settle)**2)))
       foot_rot=None
       if trek and articulated:
        pitch=direction*stride.pitch(moving,q,n,steps,settle/3)
        clearance,shift=stride.support(sole_profile,pitch)
        ankle.z+=clearance-.096
        ankle.y+=shift
        foot_rot=Matrix.Rotation(pitch,3,'X').to_quaternion()
       hip=hips+V((h*.115,0,0));knee=solve(hip,ankle,V((h*(.52 if music else .24),-1,0)),.457)
       if outfit=='GALA':
        if h==-1:knee_drive.append(0.)
        knee_drive[-1]=max(knee_drive[-1],hip.y-knee.y)
       link('Thigh'+str(h),hip,knee,.46);link('Calf'+str(h),knee,ankle,.46);pose('Shoe'+str(h),ankle,foot_rot)
       shoulder=hips+V((h*.231+roll*.392,0,.395-h*roll*.21))
       palm=None
       if music:
        lift=(1-h*cos(t))*.5*(.12+.88*power)
        base=strike_height(strength[f]) if f in strength and lift<1e-6 else .971
        hand=V((h*(.124+.06*lift),-palm_reach+.112*lift,base+.47*lift))
       elif move=='GROOVE':
        hand=hips+V((h*.32+.16*sin(t),-.32,.32+h*.19*cos(t)))
       elif move=='SHUFFLE':
        hand=hips+V((h*.32,-.30-.12*h*sin(2*t),.26+h*.19*cos(2*t)))
       elif move in ('REST','SWAY'):
        hand=hips+V((h*(.29+.07*power),-.14+.05*h*sin(turn),-.12+.22*power+.09*power*cos(turn)))
       elif move=='WAVE' or (move=='REPLY' and active):
        raised=move=='REPLY' or h==(-1 if idx%2 else 1)
        hand=hips+V((h*(.41+.16*sin(2*t+.23*idx)),-.14,.86+.09*spring)) if raised else hips+V((h*.32,-.17,.11))
       elif move=='CLAP' or role=='clap' or move=='REPLY':
        # Turn the 41 mm half-depth palm inward, thumbs out of the contact plane.
        offset,palm=clap_pose(h,t,power,phase,vocal_weight)
        hand=hips+offset
       else:
        reach=(.24+.32*power)*(.88+.12*cos(turn))
        pump=(.18+.22*bass)*sin(t+h*.76+phase*.18)
        height=.03+power*(.51+pump)
        if move=="SWAY":height=.06+.34*power+.12*power*sin(turn)
        if move=="BOUNCE":height=.12+power*(.47+.32*spring)
        hand=hips+V((h*reach,-.18+.16*h*sin(turn)*power,height))
       if not music:
        if story and role=='dance' and style=='AUTO':
         if cue=='Unity' and f in refrain_mix:
          mix=refrain_mix[f]
          offset,rotation=clap_pose(h,t,power,phase,vocal_weight)
          hand=hips+bounce_pose(h,turn,power,spring).lerp(offset,mix)
          palm=Matrix.Identity(3).to_quaternion().slerp(rotation,mix)
         if cue in ('Dawn','Faith'):
          hand=hand.lerp(hips+gesture_pose(cue,h,t),blend)
         if cue in gestures:
          weights=gesture_delta.get(f,{}).copy()
          weights[cue]=weights.get(cue,0.)+1
          target=sum((gesture_pose(k,h,t)*w for k,w in weights.items()),V((0,0,0)))
          # Arc forward most at an even mix, including overlapping short cues.
          target.y-=.16*(1-sum(w*w for w in weights.values()))
          begin,stop=spans.get(ix,(start,end+8))
          blend=max(0.,min(1.,(f-begin)/7,(stop-f)/7))
          edge=begin if f-begin<=stop-f else stop
          if cue=='Hope' and stop-begin<14 and edge_mix.get(begin)!=edge_mix.get(stop):
           # Short cues cannot finish two separate ramps. Travel between
           # the two surrounding poses while lifting through the midpoint.
           progress=(f-begin)/(stop-begin)
           pose_power=min(1.,drive*1.18)
           offset,rotation=clap_pose(h,t,pose_power,phase,vocal_weight)
           bounce=bounce_pose(h,turn,pose_power,spring)
           sway=pose_power*.68
           rest=V((h*(.29+.07*sway),-.14+.05*h*sin(turn),-.12+.22*sway+.09*sway*cos(turn)))
           left=bounce.lerp(offset,edge_mix[begin]) if begin in edge_mix else rest
           right=bounce.lerp(offset,edge_mix[stop]) if stop in edge_mix else rest
           hand=hips+left.lerp(right,stride.smooth(progress))
           mix=(1-progress)*edge_mix.get(begin,0.)+progress*edge_mix.get(stop,0.)
           palm=Matrix.Identity(3).to_quaternion().slerp(rotation,mix)
           blend=min(.72,(stop-begin)/16)*sin(pi*progress)**2
           if begin not in edge_mix or stop not in edge_mix:
            rest_time=progress if stop not in edge_mix else 1-progress
            blend*=1-.95*rest_time
            hand.y-=min(.28,.035*(stop-begin))*sin(pi*progress)
          elif cue=='Hope' and begin in edge_mix and stop in edge_mix and f in hope_frames:
           # Carry the filtered Unity pose across the cut, including partial claps.
           mix=edge_mix[edge]
           pose_power=min(1.,drive*1.18)
           offset,rotation=clap_pose(h,t,pose_power,phase,vocal_weight)
           hand=hips+bounce_pose(h,turn,pose_power,spring).lerp(offset,mix)
           blend=stride.smooth(abs(f-edge)/(8+2*mix))
           palm=Matrix.Identity(3).to_quaternion().slerp(rotation,mix*(1-blend))
          elif cue=='Hope' and f in hope_frames and (begin in clap_edges)!=(stop in clap_edges):
           # Independent ramps keep the wrist continuous when the nearest
           # edge switches from a clap to a sway or vice versa.
           entering=begin in clap_edges
           clap_time,sway_time=(f-begin,stop-f) if entering else (stop-f,f-begin)
           clap=1-stride.smooth(min(1.,clap_time/10))
           relaxed=1-stride.smooth(min(1.,sway_time/12))
           total=clap+relaxed
           pose_power=min(1.,drive*1.18)
           offset,rotation=clap_pose(h,t,pose_power,phase,vocal_weight)
           sway=pose_power*.68
           rest=V((h*(.29+.07*sway),-.14+.05*h*sin(turn),-.12+.22*sway+.09*sway*cos(turn)))
           rest.y-=.95*relaxed*(1-relaxed)
           hand=hips+(offset*clap+rest*relaxed)/total if total else hips
           palm=rotation.slerp(Matrix.Identity(3).to_quaternion(),1-clap/max(1.,total))
           blend=max(0.,1-total)
          elif cue=='Hope' and edge in clap_edges and abs(f-edge)<=12:
           blend=stride.smooth(min(1.,abs(f-edge)/10))
           offset,rotation=clap_pose(h,t,min(1,drive*1.18),phase,vocal_weight)
           hand=hips+offset
           palm=rotation.slerp(Matrix.Identity(3).to_quaternion(),blend)
          elif cue=='Hope' and edge in bounce_edges and abs(f-edge)<=12:
           hand=hips+bounce_pose(h,turn,min(1.,drive*1.18),spring)
           blend=stride.smooth(abs(f-edge)/8)
           palm=None
          elif cue=="Hope" and f in hope_frames:
           blend=max(0.,min(1.,(f-begin)/12,(stop-f)/12))
           # Enter and leave raised arms from a relaxed sway. REPLY may
           # otherwise switch to an inward clap partway through the lift.
           sway=min(1,drive*1.18)*.68
           hand=hips+V((h*(.29+.07*sway),-.14+.05*h*sin(turn),-.12+.22*sway+.09*sway*cos(turn)))
           palm=None
           blend=stride.smooth(blend)
           hand.y-=.95*blend*(1-blend)
          hand=hand.lerp(hips+target,blend)
          if blend==1:palm=None
         if f in wrist_turn and not trek:
          rotation=(Matrix.Rotation(-.95,3,'X') @ Matrix.Rotation(h*pi/2,3,'Y')).to_quaternion()
          palm=Matrix.Identity(3).to_quaternion().slerp(rotation,wrist_turn[f])
        # Lower arms briefly across changes rather than popping to a new pose.
        boundary=beat%8
        neighbor=phrase+(-1 if boundary<4 else 1)
        adjacent=phrases[neighbor] if 0<=neighbor<len(phrases) else move
        wave_change={adjacent,move}=={'WAVE','SHUFFLE'}
        distance=min(boundary,8-boundary)
        amount=stride.smooth(distance) if wave_change else min(1,distance/.48)
        # Let sustained lyric gestures survive the underlying eight-beat reset.
        if role=='dance' and style=='AUTO' and cue in gestures:
         amount+=(1-amount)*blend
        target_height=hand.z-shoulder.z
        if amount<1 and adjacent!=move:
         hand=(hips+V((h*.355,-.23,.26))).lerp(hand,amount)
       if trek:
        hand=hips+V((h*.312,h*.27*swing-.09,-.12+.085*abs(swing)))
        if h==1:hand=hand.lerp(hips+V((.51,-.47,.66)),gesture*sin(pi*look)**2)
       elbow=solve(shoulder,hand,V((h*.7,.17,-1)),.325)
       if not music and not trek and move=='WAVE' and raised:
        lift=stride.smooth((hand.z-shoulder.z)/.35)
        if wave_change and distance<1:
         lift=stride.smooth(target_height/.35)*amount
        palm=(Matrix.Rotation(.26*h*lift*sin(2*t+.23*idx),3,'Y')@
              Matrix.Rotation(-1.32*lift,3,'X')).to_quaternion()
       link('Arm'+str(h),shoulder,elbow,.326);link('Forearm'+str(h),elbow,hand,.326);pose('Hand'+str(h),hand,palm)
     if outfit=='GALA':
      # Allow forward and lateral knee travel, tapering the flare toward the hem.
      panel=mesh.shape_key_add(name='Knee clearance',from_mix=False)
      for i in parts['Fabric']:
       v=panel.data[i].co
       v.x*=1+.28*max(0,1-abs(v.z+.15)/.26)
       if v.y<0:v.y*=1+.81*min(1,max(0,(.03-v.z)/.13))*min(1,(.56+v.z)/.245)
      anim(mesh.data.shape_keys,panel.path_from_id('value'),0,times,
           [min(1,max(0,(reach-.10)/.265)) for reach in knee_drive],holds=trail_cuts if hiking else ())
     pose_holds=trail_cuts if hiking else ()
     if physics:dynamics.clothing(mesh,parts,times,samples,idx,dress,wind_scale,physics,anim,holds=pose_holds)
     if lead and physics:
      import numpy as np
      frames=np.arange(1,end+1)
      track=np.interp(frames,times,[row[0] for row in samples['Head']])
      for axis,hz in [(0,2.5),(2,3.7)]:
       key=mesh.shape_key_add(name='Locks • '+('sway' if not axis else 'bounce'),from_mix=False)
       key.slider_min=-1
       for k in strands:
        v=key.data[k].co
        v[axis]+=(.046 if not axis else .024)*min(1,max(0,(.17-v.z)*4+max(0,v.y-.21)))
       source=track if not axis else np.interp(frames,times,[row[2] for row in samples['Head']])
       lag=dynamics.spring(source,hz,.51,pose_holds)-source
       values=physics*(lag*9+.25*wind_scale*dynamics.breeze(frames/30))
       anim(mesh.data.shape_keys,key.path_from_id('value'),0,frames,np.clip(values,-1,1),holds=pose_holds)
     # Keep bones and toes on the same side of the edit as the root.
     for name,rows in samples.items():
      prefix='pose.bones["'+name+'"].'
      for prop,count,start in [('location',3,0),('rotation_quaternion',4,3),('scale',1,7)]:
       for axis in range(count):
        values=[r[start+axis] for r in rows]
        if prop=='scale' and max(values)-min(values)<.0001:continue
        anim(rig,prefix+prop,1 if prop=='scale' else axis,times,values,holds=pose_holds)
     for name in pivots:
      pb=rig.pose.bones[name]
      pb.rotation_mode='XYZ'
      side=int(name.split('.')[-1]) if name.startswith('Finger') else int(name[-2:]) if '-' in name else 1
      values=[]
      for frame in times:
       angle=pi*rhythm(frame)
       if name.startswith('Toe'):
        value=-.14*max(0,side*sin(angle))**2 if frame not in travel else 0
       elif music:
        value=.26*(1-side*cos(angle))*.5
       else:
        value=.13+.23*energy[frame]*(.5+.5*sin(angle+idx*.4))
       if name.startswith('Thumb'):value*=.55
       values.append(value)
      anim(rig,pb.path_from_id('rotation_euler'),0,times,values,holds=pose_holds)
    group('04 • Percussion')
    for i in range(5):
     x=(i-2)*1.76
     performer(i,x,2.85-.098*x*x,1+.04*cos(i),'drums',-.11*x)
    group('05 • Dancers')
    for i,(x,y,size) in enumerate([(-2.95,-.38,1),(-1.41,-1.42,.73),(0,-.32,1.05),(1.51,-1.48,.76),(3,-.36,.98),(-3.54,-2.32,.85),(3.64,-2.28,1),(-.06,-3.01,.91)]):
     performer(i+5,x,y,size,'dance',-.09*x)
    if companion:
     group('05b • Pip')
     orb((0,0,0),.089,.136,.091,aqua,20,12)
     orb((0,-.049,-.021),.078,.102,.075,cream,18,10)
     for h in (-1,0,1):
      tube((0,.085,0),(.045*h,.233-.022*abs(h),.047),.026,.009,blue,10)
     bird=finish('Pip • flight')
     orb((0,0,0),.092,.087,.086,aqua,22,14)
     pip_eyes=[]
     for h in (-1,1):
      first_eye=len(verts)
      orb((.038*h,-.064,.006),.036,.023,.041,ivory,16,10)
      orb((.035*h,-.081,.007),.022,.013,.028,ink,16,10)
      orb((.035*h-.006,-.094,.017),.007,.005,.007,glint)
      pip_eyes.extend(range(first_eye,len(verts)))
      tube((0,0,.059),(.033*h,.04,.122-.018*h),.023,.003,blue,10)
     tube((0,-.079,-.016),(0,-.146,-.024),.025,.002,orange,12)
     head=finish('Pip • gaze');head.parent=bird;head.location=(0,-.079,.083)
     head.shape_key_add(name='Rest')
     blink=head.shape_key_add(name='Pip blink',from_mix=False)
     for i in pip_eyes:
      v=blink.data[i].co
      v.z=.006+(v.z-.006)*.07
     anim(head.data.shape_keys,blink.path_from_id('value'),0,[1,57,60,62,66,112],[0,0,1,1,0,0],True)
     for h in (-1,1):
      for j in range(6):
       tube((0,.012*j,0),(h*(.221-.017*j),.008+j*.022,.004*j),.024,.006,blue if j<4 else aqua,10)
      wing=finish('Pip • feathers');wing.parent=bird;wing.location=(h*.056,-.046,.029)
      anim(wing,'rotation_euler',1,list(range(7)),[h*.92*cos(tau*f/6) for f in range(7)],True)
     path={};gaze={};bird_bank={}
     for f in range(1,end+1,3):
      t=f/30;beat=rhythm(f)
      path[f]=(.69+.09*cos(t*1.6),-3.24+.09*sin(t*1.6),1.58+.16*sin(t*2)+.06*energy[f]*cos(tau*beat))
      gaze[f]=(.14*sin(pi*beat),.12*cos(t*3),-.43+.41*sin(t*1.7))
      bird_bank[f]=(.11*sin(t*2),.17*cos(t*1.6),-.47+.27*sin(t))
     if travel:
      for f in route:
       y=travel[f][0] if f in travel else -3.01
       path[f]=(.69+.09*cos(f*1.6/30),y-.23+.09*sin(f*1.6/30),1.58+.16*sin(f/15)+.06*energy[f]*cos(tau*rhythm(f)))
      path=dict(sorted(path.items()))
     motion(bird,'location',path,holds=trail_cuts);motion(head,'rotation_euler',gaze);motion(bird,'rotation_euler',bird_bank)
    group('06 • Chorus')
    for i in range(spectators):
     a=pi*(i-1)/10
     performer(i+13,5.6*cos(a),5.55*sin(a),pick([.75,.93,1,1.12]),'clap',a-pi/2)
    group('07 • Flower shower')
    # Bake one parabolic path per colored fragment using a linear velocity
    # shape key and a quadratic gravity key. Drift the entire cloud in wind.
    if effects:
     from . import vfx
     vfx.build(s,vfx_mode,glow,grid,energy,accents,wind_scale,group,obj,mat,orb,finish,anim)
     group('07c • Celebration')
    festival=effects and vfx_mode in ('SHOW','FESTIVAL')
    if festival:
     sparkle=mat('Amber sparks','ffda84',5)
     for i,cue in enumerate(bursts):
      for side in (-1,1):
       for j in range(18):
        # Local ballistic arcs. A shrinking radius removes spent sparks.
        a=tau*j/18
        r=.018+.022*(j%4)/3
        orb((cos(a)*1.25,sin(a),.32+(j%7)*.24),r,r,r*1.6,sparkle,5,3)
       sparks=finish('Beat sparks')
       motion(sparks,'scale',{cue-1:(0,)*3,cue+8:(.56,)*3,cue+23:(1,)*3,cue+40:(0,)*3})
       motion(sparks,'location',{cue+k:(side*(4.4-k*.038)+wind_scale*.008*k,1.7,.12+7.2*k/30-4.905*(k/30)**2) for k in range(0,41,2)})
    for index,cue in enumerate(bursts if festival else []):
     speeds=[]
     for j in range(280):
      x=pick([-1,1])*u(3.8,5.6);y=u(-2,3);p=V((x,y,.06))
      vel=V((-x*u(.07,.54),u(-1.4,1.4),u(5.3,10.5)))
      z=u(.02,.071);a=u(0,tau)
      face([p+V((dx*cos(a),dx*sin(a),dy)) for dx,dy in [(-z,-z),(z,-z),(z,z),(-z,z)]],pick(bright+[cream]))
      speeds.extend([vel]*4)
     ob=finish('Confetti %02d'%index)
     ob.shape_key_add(name='Launch');rise=ob.shape_key_add(name='Impulse');fall=ob.shape_key_add(name='Gravity')
     for p,q,v in zip(rise.data,fall.data,speeds):
      p.co+=v*2.4;q.co.z-=4.905*2.4**2
     frames=list(range(cue,cue+73,2))
     for name,power in [('Impulse',1),('Gravity',2)]:
      anim(ob.data.shape_keys,'key_blocks["'+name+'"].value',0,frames,[((f-cue)/72)**power for f in frames])
     motion(ob,'location',{cue:(0,0,0),cue+35:(.6*wind_scale,.3*wind_scale,0),cue+72:(1.65*wind_scale,-.2*wind_scale,0)})
     for f,flag in [(cue-1,True),(cue,False),(cue+72,False),(cue+73,True)]:
      ob.hide_render=flag;ob.keyframe_insert('hide_render',frame=f)
     for j in [-1,1]:
      m=pick([rose,orange,aqua,blue,violet])
      for k in range(22):
       h=u(.25,1.46);v=u(.13,.43)
       orb((u(-.4,.4),u(-.3,.3),h),v,v,v*1.23,m,6,4)
      o=finish('Color plume')
      motion(o,'scale',{cue-1:(0,0,0),cue+12:(.89,.77,1.83),cue+23:(1.12,.92,1.24),cue+40:(0,0,0)})
      motion(o,'location',{cue:(j*5.7,3,.01),cue+40:(j*5.5+.5,3.3,3)})
    for k in range(15):
     o=obj('Swallow')
     x=u(-33,2);y=u(18,42);z=u(7,14)
     motion(o,'location',{at(1651):(x,y,z),at(4515):(x+48,y-4,z+3)})
     for j in [-1,1]:
      face([(0,0,0),(.52*j,.18,.16),(.93*j,-.13,.02),(.44*j,-.1,.02),(0,-.13,0)],navy)
      wing=finish('Wing');wing.parent=o
      motion(wing,'rotation_euler',{1:(0,.55*j,0),9+k%3:(0,-.56*j,0),17+2*(k%3):(0,.55*j,0)},True)
    for k in range(24):
     a=tau*k/24
     o=obj('Butterfly')
     data={}
     for f in range(1,end+1,19):
      t=f/29+k
      data[f]=(6.85*cos(a)+.8*sin(t*.6),6.85*sin(a)+.9*cos(t*.7),.89+.42*sin(2*t)+.19*cos(.8*t))
     motion(o,'location',data)
     m=pick(bright)
     for side in [-1,1]:
      orb((.062*side,0,0),.07,.11,.014,m,6,3)
      part=finish('Flutter');part.parent=o
      motion(part,'rotation_euler',{1:(0,-side*.14,0),4:(0,-side*1.17,0),7:(0,-side*.14,0)},True)
    if not scenic:
     group('08 • Spring')
     for x in range(12,28):
      h=8+u(-.6,.6)
      tube((x,25,-.2),(x,25,h),2.5,1.2,mtn,7)
     for i in range(27):
      x=16+i*.21
      tube((x,23.45,8),(x,20.8,0),.14,.18,pick([water,mint,foam]),5)
      orb((x,20.8,.25),.55,.8,u(.35,.77),foam,6,4)
     finish('Waterfall')
     for j in range(5):
      for k in range(14):
       orb((u(16,21),u(-.1,.1),u(-.42,.42)),.054,.05,u(.13,.44),cream,4,3)
      o=finish('Falling foam')
      motion(o,'location',{1+j*5:(0,23.35,8),26+j*5:(0,20.78,.14)},True)
    # Instance extra meadow plants without realizing their geometry.
    group('08 • Botanical instances')
    dynamics.framing_trees(end,wind_scale,anim,tube,face,finish,wood,greens)
    for i in range(5):
     a=tau*i/5
     orb((.06*cos(a),.06*sin(a),.23),.056,.056,.033,cream,4,2)
    pillar((0,0,0),.23,.012,greens[2]);orb((0,0,.25),.05,.05,.04,yellow,5,2)
    flower=finish('Daisy specimen');flower.location.z=-14
    dynamics.vegetation(flower,end,.45,wind_scale,anim)
    points=[]
    for i in range(850):
     a=u(0,tau);radius=u(6.4,24);x=radius*cos(a);y=radius*sin(a)
     if x<bank(y)-.25 and (not scenic or y<6.7):points.append((x,y,0))
    me=d.meshes.new('Seed bed');me.from_pydata(points,[],[]);bed=obj('Daisies',me)
    ng=d.node_groups.new('Windflower scatter','GeometryNodeTree')
    for kind in ['INPUT','OUTPUT']:ng.interface.new_socket(name='Geometry',in_out=kind,socket_type='NodeSocketGeometry')
    src=ng.nodes.new('NodeGroupInput');dst=ng.nodes.new('NodeGroupOutput')
    ins=ng.nodes.new('GeometryNodeInstanceOnPoints');info=ng.nodes.new('GeometryNodeObjectInfo')
    info.inputs['Object'].default_value=flower
    src.location=(-360,110);info.location=(-350,-100);dst.location=(275,0)
    ng.links.new(src.outputs[0],ins.inputs['Points']);ng.links.new(info.outputs['Geometry'],ins.inputs['Instance']);ng.links.new(ins.outputs[0],dst.inputs[0])
    bed.modifiers.new('Botanical scatter','NODES').node_group=ng
    group('09 • Cameras')
    cam=obj('Concert',d.cameras.new('Concert lens'));s.camera=cam
    cam.data.clip_end=350
    shots=[
    (1651,1889,'Into the valley',(8,-32,19),(-4,-19,10),(0,0,2),(0,0,2),32),
    (1890,2100,'The clearing',(-6,-14,5),(0,-8.6,2.6),(0,1,1.5),(0,1,1.2),32),
    (2101,2320,'Drum circle',(-3.35,.06,2.06),(3.35,.06,1.92),(-2.25,2.4,1.12),(2.25,2.4,1.12),24),
    (2321,2550,'Hands',(1.13,1.16,1.66),(-.65,1.25,1.38),(0,2.4,1.06),(0,2.37,1.17),31),
    (2551,2770,'Call and response',(-3,-8,2.2),(3,-8,2.1),(0,-.6,1.12),(0,-.6,1.12),30),
    (2771,3000,'The ring',(1,-6,10),(-4,-5,8),(0,0,.45),(0,0,.65),30),
    (3001,3220,'Festival colors',(4,-11,2.35),(-3,-10,3.5),(0,0,1.82),(0,0,1.77),28),
    (3221,3450,'On the beat',(-2,-6.5,1.36),(2,-6.5,1.7),(0,-2.8,1),(0,-2.8,1.1),40),
    (3451,3650,'Friends',(-2.4,-4.3,1.2),(-2,-4,1.5),(-1.9,-1.15,1),(-1.92,-1,1.21),36),
    (3651,3900,'Melody',(-2.91,.27,1.65),(-1.65,.32,1.44),(-1.8,2.5,1.36),(-1.65,2.5,1.35),31),
    (3901,4140,'Together',(-3,-10,4),(3,-10,2.4),(0,0,1.3),(0,0,1.18),30),
    (4141,4350,'Final chorus',(3,-9,3),(-2,-9,5),(0,0,1.6),(0,0,1.3),28),
    (4351,4515,'Farewell',(-2,-10,4),(-8,-28,14),(0,0,1.3),(0,0,4),27)]
    if scenic:
     sign=direction
     shots[0]=(1651,1889,'Landscape reveal',(sign*4,-16,3.4),(-sign*1.8,-10,2.3),(0,2,3.45),(0,1,1.92),29)
     shots[1]=(1890,2100,'Arrive at the stage',(-sign*4,-11,2.9),(sign*1.3,-8.6,1.6),(0,1,2),(0,1,1.46),32)
     shots[-1]=(4351,4515,'Scenic finale',(-sign*2,-10,2.1),(sign*4,-19,4.1),(0,0,1.62),(0,2,4.36),32)
    if world=='CRATER':
     shots[0]=(1651,1889,'Across the caldera',(2,-19,4.6),(-3,-10,2.05),(0,1,4.65),(0,0,1.75),30)
    if world=='FALLS':
     shots[0]=(1651,1889,'Beside the pool',(-4,-14,2.8),(2,-9,1.6),(-1,1,3.18),(0,0,1.55),29)
    if world=='SAVANNA':
     shots[0]=(1651,1889,'Sunset sweep',(4,-15,2.45),(-3,-10,1.85),(1,1,3.05),(0,0,1.61),30)
     shots[-1]=(4351,4515,'Last light',(-2,-10,2.1),(0,-18,3.25),(0,0,1.62),(1,2,3.55),31)
    if spotlight:
     cam.data.dof.use_dof=True
     cam.data.dof.aperture_fstop=1.65
     cam.data.dof.aperture_blades=7
     shots[1]=(1890,2100,'Lead singer',(-.64,-5.51,1.48),(.44,-5.33,1.41),(-.06,-3.04,1.32),(-.06,-3.04,1.38),43)
     shots[2]=(2101,2320,'Percussion crew',(-1.41,-.06,1.57),(1.22,-.04,1.58),(0,2.68,1.35),(0,2.68,1.36),35)
     shots[3]=(2321,2550,'Drummer portrait',(.52,.42,1.58),(-.42,.54,1.66),(0,2.78,1.49),(0,2.78,1.51),42)
     shots[4]=(2551,2770,'Front row',(-1.8,-7,1.64),(1.4,-7,1.75),(-.06,-3,1),(-.06,-3,1.02),34)
     shots[7]=(3221,3450,'Headliner',(-.66,-5.7,1.42),(.88,-5.85,1.44),(-.06,-3,1.17),(-.06,-3,1.16),38)
     shots[8]=(3451,3650,'Pink hoodie',(-.34,-2.48,1.69),(.33,-2.37,1.72),(0,-.32,1.52),(0,-.32,1.55),38)
     shots[9]=(3651,3900,'Backbeat',(-2.26,.16,1.67),(-1.45,.12,1.62),(-1.76,2.55,1.46),(-1.76,2.55,1.41),39)
     shots[11]=(4141,4350,'Final chorus',(-1.55,-7.4,1.66),(1.41,-7.27,1.72),(0,-2.81,1.06),(0,-2.81,1.04),35)
    # Keep enough screen time to read a shot, even on short recordings.
    if end<1300:
     count=max(3,end//100)
     if spotlight:
      indices=sorted([0,1,12]+[4,3,8,6,9,10,2,5,11][:count-3])
      shots=[shots[i] for i in indices]
     else:shots=[shots[round(i*12/(count-1))] for i in range(count)]
    starts=[1]
    for i,row in enumerate(shots[1:],1):
     target=round(1+i*end/len(shots))
     starts.append(min(grid,key=lambda k:abs(k-target)-5*strength[k]))
    starts.append(end+1)
    shots=[(starts[i],starts[i+1]-1,*row[2:]) for i,row in enumerate(shots)]
    if animals:
     # Follow the lead animal during a short insert at the first musical break.
     start=min(grid,key=lambda g:abs(g-56))
     stop=min(grid,key=lambda g:abs(g-130))
     if stop-start>=27:
      z={'STAG':1.21,'CRATER':1.38,'SAVANNA':2.27}[world]
      def follow(f):
       x=-3.4+(f-1)*.031
       return (x+1,3.32,z+.84),(x+.28,7.8,z)
      p,a=follow(start);q,z2=follow(stop-1)
      original=shots[0]
      shots[0]=(1,start-1,original[2],original[3],original[4],original[5],original[6],original[7])
      shots=[shots[0],(start,stop-1,'Wildlife crossing',p,q,a,z2,17 if world=='SAVANNA' else 24)]+[(max(t,stop),last,*rest) for t,last,*rest in shots[1:] if last>=stop+12]
      if len(shots)>2 and shots[2][0]>stop:shots[2]=(stop,*shots[2][1:])
    if story:
     shots=director.camera(story,end,energy,spotlight,portrait=s.get('rs_shape')=='TALL',
                           vocal=singing_track is not None and singer!='OFF',articulation=singing_track,companion=companion)
     cool={'Rain','Heartbreak'}
     if effects and any(k=='Rain' for _,k,_ in sections):
      group('Story • showers')
      drops=mat('Silver rain','a1cce6',.42)
      rain_rng=random.Random(52)
      for layer in range(5):
       for _ in range(125):
        x=rain_rng.uniform(-8,8);y=rain_rng.uniform(-2.4,6);z=rain_rng.uniform(0,8)
        tube((x,y,z),(x+.017,y,z-.145),.005,.002,drops,4)
       rain=finish('Shower')
       phase=layer*5
       anim(rain,'location',2,[1-phase,30-phase,31-phase],[4,-8,4],True)
       for frame,k,_ in sections:
        rain.hide_render=rain.hide_viewport=k!='Rain'
        for prop in ('hide_render','hide_viewport'):rain.keyframe_insert(prop,frame=frame)
     for frame,k,label in sections:
      s.timeline_markers.new('Action • '+k,frame=frame)
      color=(.35,.57,1) if k in cool else (1,.58,.38) if k in ('Love','Dawn') else (.95,.89,.76)
      fill.data.color=color;fill.data.energy=.72 if k in cool else 1.4
      for prop in ('color','energy'):
       fill.data.keyframe_insert(prop,frame=frame)
       fill.data.keyframe_insert(prop,frame=min(frame+12,end))
    for first,last,title,p,q,a,z,lens in shots:
     if s.get('rs_shape')=='TALL' and title in ('Lead singer','Headliner','Front row','Final chorus'):
      # Leave room for the arm span and lifted feet in a 9:16 frame.
      # Shift both endpoints equally to preserve the original dolly motion.
      setback=max(0,max(p[1],q[1])+7.45)
      def portrait(position):
       x,y,h=position
       return (x,y-setback,h)
      p,q=portrait(p),portrait(q)
      a=z=(-.06,-3.01,1.03)
      lens={'Lead singer':32,'Headliner':30,'Front row':26,'Final chorus':24}[title]
     if s.get('rs_shape')=='TALL' and spotlight and not story:
      # Preserve the dolly path and leave room for hair and lateral head motion.
      if title=='Pink hoodie':
       lens=27
       a,z=(0,-.32,1.63),(0,-.32,1.66)
      elif title=='Drummer portrait':
       lens=29
      elif title=='Backbeat':
       lens=34
     s.timeline_markers.new(title,frame=first)
     if animals:
      cam.data.clip_start=3.05 if title=='Wildlife crossing' else .05
      for boundary in (first,last):cam.data.keyframe_insert('clip_start',frame=boundary)
     keys=[(first,p,a),(last,q,z)]
     if first in travel:
      # The walker reaches the lookout before the end of the shot.
      # Follow longitudinal motion up to that point, then finish the dolly.
      arrival=next((f for f in range(first,last) if travel[f][0]==travel[last][0]),last)
      if first<arrival<last:
       t=(arrival-first)/(last-first)
       loc=V(p).lerp(V(q),t)
       aim=V(a).lerp(V(z),t)
       loc.y+=travel[arrival][0]-aim.y
       aim.y=travel[arrival][0]
       keys.insert(1,(arrival,loc,aim))
     for f,loc,aim in keys:
      cam.location=loc;cam.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler()
      cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
      cam.data.dof.focus_distance=(V(aim)-V(loc)).length;cam.data.keyframe_insert('dof.focus_distance',frame=f)
      for prop in ('location','rotation_euler'):cam.keyframe_insert(prop,frame=f)
    shot_ends={shot[1] for shot in shots}
    for block in [cam,cam.data]:
     for fc in block.animation_data.action.fcurves:
      for k in fc.keyframe_points:k.interpolation='CONSTANT' if k.co.x in shot_ends else 'LINEAR'
    
    if articulated:
     from .rigs import upgrade
     upgrade(s)
    s.frame_set(1)
