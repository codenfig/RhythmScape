"""Stylised quadrupeds, baked in local space. One stride advances one cycle."""
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V

HERDS={'CRATER':['Elephant','Zebra','Elephant'],
       'SAVANNA':['Giraffe','Zebra','Elephant'],
       'STAG':['Stag','Doe']}

def build(world,end,obj,finish,face,tube,orb,mat,motion,anim):
    dark=mat('Hooves','251c23')
    milk=mat('Ivory','fff4da')
    brown=mat('Cinnamon','854323')
    sand=mat('Honey','e9ae57')
    slate=mat('Slate','737487')
    ear=mat('Inner ear','ad7774')
    for index,name in enumerate(HERDS[world]):
        elephant=name=='Elephant'
        tall=name=='Giraffe'
        zebra=name=='Zebra'
        coat=slate if elephant else sand if tall else milk if zebra else brown
        size=(1.75 if elephant else 1.32 if tall else 1.1 if zebra else 1.03)
        if index==2 and world=='CRATER':size*=.68
        root=obj(name+' • crossing')
        root.scale=(size,)*3
        period=48 if elephant else 44 if tall else 39 if zebra else 36
        speed=.031
        stride=period*speed/size
        offset=[-3.4,-7.6,1.1][index]
        root.location=(offset,7.8,0)
        motion(root,'location',{1:(offset,7.8,0),end:(offset+speed*(end-1),7.8,0)})
        def part(title,parent):
            o=finish(name+' • '+title);o.parent=parent
            return o
        def cycle(o,path,fn):
            motion(o,path,{i+1:fn(i/period) for i in range(period+1)},True)
        def bob(t):return .022*sin(2*tau*t+index)
        def tilt(t):return .026*sin(tau*t+index)
        height=1.51 if tall else 1.04 if elephant else 1.08
        depth=.48 if elephant else .33
        # Elliptic torso with stripes tapering along the flanks.
        if zebra:
            def pt(j,k):
                a=pi*(j/32-.5);b=k*tau/16
                return (.79*sin(a)+.065*sin(2*b+j*.32)*cos(a),.298*cos(a)*cos(b),.36*cos(a)*sin(b))
            for j in range(32):
                for k in range(16):
                    face([pt(j,k),pt(j+1,k),pt(j+1,k+1),pt(j,k+1)],dark if j%2 else milk)
        else:
            orb((0,0,0),.83 if elephant else .72,depth*.87,depth,coat,16,10)
        if tall:
            for side in [-1,1]:
                for j in range(5):
                    x=(j-2)*.22
                    orb((x,side*(.269-.28*x*x),.06*cos(j*3)),.091,.037,.106,brown)
        if not elephant:
            collar=(.87,0,1.31 if tall else .56)
            tube((.37,0,.035),collar,.245,.131,coat,12)
            if zebra:
                tube((.28,0,.22),(.745,0,.66),.095,.042,dark)
                for j in range(5):
                    t=j/5
                    tube((.37+.5*t,0,.035+.525*t),(.40+.5*t,0,.067+.525*t),.25-.11*t,.245-.11*t,dark)
            if tall:
                for j in range(5):
                    for sign in [-1,1]:
                        orb((.5+j*.066,sign*(.192-.012*j),.33+j*.19),.065,.038,.084,brown)
        body=part('Torso',root)
        cycle(body,'location',lambda t:(0,0,height+bob(t)))
        cycle(body,'rotation_euler',lambda t:(0,tilt(t),.016*sin(tau*t)))
        headpos=(.68,0,.115) if elephant else collar
        if elephant:
            orb((.09,0,0),.34,.337,.355,coat,14,10)
            for side in (-1,1):
                orb((-.01,.32*side,.02),.186,.161,.343,coat,12,7)
                orb((.048,.438*side,.016),.111,.044,.235,ear)
                tube((.296,.136*side,-.148),(.57,.145*side,-.22),.043,.006,milk)
                orb((.331,.216*side,.03),.029,.026,.031,dark)
        else:
            orb((.09,0,0),.221,.149,.192,coat,14,8)
            tube((.133,0,-.033),(.39,0,-.17),.15,.096,coat)
            orb((.392,0,-.17),.096,.111,.086,dark if zebra else sand)
            for side in [-1,1]:
                orb((.173,.137*side,.026),.032,.021,.033,dark)
                orb((.184,.153*side,.037),.009,.008,.009,milk)
                orb((.458,.065*side,-.155),.019,.016,.013,dark)
                tube((.02,.081*side,.088),(-.073,.219*side,.244),.072,.014,coat)
                if tall:
                    tube((.06,.069*side,.119),(.04,.09*side,.283),.036,.022,coat)
                    orb((.04,.09*side,.284),.041,.041,.04,brown)
                if name=='Stag':
                    for j in range(4):
                        def antler(i):return (.033-.088*i,.083*side*(1+i*.58),.134+i*.134)
                        tube(antler(j),antler(j+1),.032-.005*j,.025-.005*j,sand,6)
                        if j:tube(antler(j),V(antler(j))+V((.09,side*.045,.18)),.021,.004,sand,6)
        head=part('Head',body);head.location=headpos
        cycle(head,'rotation_euler',lambda t:(0,.065*cos(2*tau*t+.6),.061*sin(t*tau)))
        if elephant:
            parent=head
            for j in range(7):
                tube((0,0,0),(0,0,-.133),.112-j*.009,.103-j*.009,slate)
                node=part('Trunk',parent)
                node.location=(.327,0,-.078) if not j else (0,0,-.126)
                cycle(node,'rotation_euler',lambda t:(.045*cos(tau*t-j*.33),(-.32 if j==0 else .049 if j<5 else -.36)+.087*sin(tau*t-j*.47),0))
                parent=node
        tube((0,0,0),(-.103,0,-.51),.033,.016,coat)
        orb((-.103,0,-.54),.045,.045,.114,dark)
        tail=part('Tail',body);tail.location=(-.687,0,.047)
        cycle(tail,'rotation_euler',lambda t:(.35*sin(tau*t),.13,0))
        # Four staggered contacts. Horizontal travel cancels during stance.
        # Solve the moving upper/lower leg joint from the fixed hoof target.
        for leg,(front,side,phase) in enumerate([(-1,-1,0),(1,-1,.25),(-1,1,.5),(1,1,.75)]):
            r=.132 if elephant else .076
            x=front*.462;y=side*(.215 if elephant else .157)
            l=(height-.145)*.522
            bones=[]
            for j in range(2):
                tube((0,0,0),(0,0,-l),r*(1.23 if not j else .82),r*(.83 if not j else .63),coat)
                orb((0,0,0),r,r,r,coat)
                bones.append(part('Leg %d.%d'%(leg,j),root))
            orb((.013,0,.056),r*.95+.022,r*.82+.015,.056,dark if not elephant else slate,10,6)
            foot=part('Foot %d'%leg,root)
            transforms=[{}, {}, {}, {}, {}]
            for i in range(period+1):
                t=i/period
                q=(t+phase+.12*index)%1
                stance=.64
                rise=max(0,(q-stance)/(1-stance))
                dx=stride*(stance*.5-q+rise**2*(3-2*rise))
                sole=V((x+dx,y,.118*sin(pi*rise)**2))
                hip=V((x,y,height-.065+bob(t)-tilt(t)*x))
                ankle=sole+V((0,0,.08))
                line=ankle-hip
                normal=V((-line.z,0,line.x)).normalized()
                joint=(ankle+hip)*.5+front*normal*sqrt(max(0,l*l-line.length_squared*.25))
                transforms[4][i+1]=sole
                for j,(a,b) in enumerate(((hip,joint),(joint,ankle))):
                    transforms[j*2][i+1]=a
                    transforms[j*2+1][i+1]=V((0,0,-1)).rotation_difference((b-a).normalized()).to_euler()
            for j,node in enumerate(bones):
                motion(node,'location',transforms[2*j],True)
                motion(node,'rotation_euler',transforms[2*j+1],True)
            motion(foot,'location',transforms[4],True)
