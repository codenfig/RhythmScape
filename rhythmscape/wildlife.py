"""Procedural wildlife. Mesh coordinates are local to each moving part."""
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V
import bmesh

HERDS={'CRATER':['Elephant','Zebra','Elephant'],
       'SAVANNA':['Giraffe','Zebra','Elephant'],
       'STAG':['Stag','Doe']}


def hide(mat,kind):
    colors={'Elephant':('524941','908577'),'Zebra':('1d1918','eee3cf'),
            'Giraffe':('904021','ffe2a5'),'Deer':('6f3820','c88449')}
    def rgb(hexcode):
        return tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    a,b=colors['Zebra' if kind=='Stockings' else kind]
    m=mat(kind+' • hide',a)
    nt=m.node_tree
    link=nt.links.new
    new=nt.nodes.new
    p=nt.nodes.get('Principled BSDF')
    p.inputs['Roughness'].default_value=.69
    uv=new('ShaderNodeTexCoord').outputs['Object']
    def texture(tag,scale):
        n=new('ShaderNodeTex'+tag)
        n.inputs['Scale'].default_value=scale
        link(uv,n.inputs['Vector'])
        return n
    grain=texture('Noise',72 if kind=='Elephant' else 175)
    bump=new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.42 if kind=='Elephant' else .16
    bump.inputs['Distance'].default_value=.011
    link(grain.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],p.inputs['Normal'])
    ramp=new('ShaderNodeValToRGB')
    lo,hi=ramp.color_ramp.elements
    lo.color=rgb(a);hi.color=rgb(b)
    if kind=='Giraffe':
        n=texture('Voronoi',4.1)
        n.feature='DISTANCE_TO_EDGE'
        n.inputs['Randomness'].default_value=.84
        lo.color=rgb(b);hi.color=rgb(a)
        lo.position=.025;hi.position=.055
        mid=ramp.color_ramp.elements.new(.18);mid.color=rgb('672c14')
    elif kind in ('Zebra','Stockings'):
        n=texture('Wave',4.2 if kind=='Stockings' else 2.8)
        if kind=='Stockings':n.bands_direction='Z'
        n.inputs['Distortion'].default_value=3.7
        n.inputs['Detail Scale'].default_value=.72
        n.inputs['Detail'].default_value=1.5
        lo.position=.43;hi.position=.56
    else:
        n=texture('Noise',6);lo.position=.19;hi.position=.81
    link(n.outputs[0],ramp.inputs[0])
    for channel in ('Base Color','Emission Color'):link(ramp.outputs[0],p.inputs[channel])
    return m


def build(world,end,obj,finish,face,tube,orb,mat,motion,anim):
    dark=mat('Keratin','302721')
    milk=mat('Ivory','f3e5c5')
    sand=mat('Velvet','a37647')
    chestnut=mat('Mane','572d19')
    ear=mat('Inner ear','996454')
    iris=mat('Amber iris','633117')
    pupil=mat('Wet eye','100d09')
    pupil.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.14
    light=mat('Eye reflection','fff9ed',1.2)
    hides={}
    # Cross sections through the body or down the length of a limb.
    def loft(rows,m,vertical=False):
        last=None
        for pos,center,width,depth in rows:
            def point(a):
                u=width*cos(a);v=depth*sin(a)
                return (center+v,u,pos) if vertical else (pos,u,center+v)
            ring=[point(tau*k/20) for k in range(20)]
            if last is None:face(ring,m)
            else:
                for i in range(20):face((last[i-1],last[i],ring[i],ring[i-1]),m)
            last=ring
        face(last[::-1],m)

    for index,name in enumerate(HERDS[world]):
        elephant=name=='Elephant'
        tall=name=='Giraffe'
        zebra=name=='Zebra'
        deer=name in ('Stag','Doe')
        species='Deer' if deer else name
        if species not in hides:hides[species]=hide(mat,species)
        coat=hides[species]
        if zebra:stockings=hide(mat,'Stockings')
        size=(1.75 if elephant else 1.38 if tall else 1.1 if zebra else 1.03)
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
            bm=bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00001)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            for f in bm.faces:f.smooth=True
            bm.to_mesh(o.data);bm.free()
            o.data.update()
            return o
        def cycle(o,path,fn):
            motion(o,path,{i+1:fn(i/period) for i in range(period+1)},True)
        def bob(t):return .022*sin(2*tau*t+index)
        def tilt(t):return .026*sin(tau*t+index)
        height=1.53 if tall else 1.055 if elephant else 1.04 if zebra else .98
        # Rump, ribs, withers, brisket.
        for_body=[(-.83,0,.034,.052),(-.78,.005,.20,.24),(-.66,.016,.31,.35),
                  (-.49,.02,.34,.388),(-.28,-.016,.324,.37),(-.04,-.04,.347,.38),
                  (.19,-.025,.346,.379),(.39,.007,.323,.406),(.53,.014,.28,.384),
                  (.65,.015,.226,.31),(.74,.03,.134,.18),(.76,.06,.024,.045)]
        scale=1.27 if elephant else .84 if deer else .96
        loft([(x,z*scale+(.21*x if tall else 0),w*scale,d*scale) for x,z,w,d in for_body],coat)
        if not elephant:
            top=1.51 if tall else .61 if zebra else .69
            collar=(.96 if tall else .81,0,top)
            loft([(.015,.44,.265,.284),(.18,.47,.255,.31),(.32,.48,.223,.285),
                  (top*.63,.64 if not tall else .72,.172,.21),
                  (top*.88,collar[0]-.074,.127,.15),(top+.045,collar[0],.111,.106)],coat,True)
            if not deer:
                for i in range(46):
                    q=i/45
                    x=.225+q*(collar[0]-.34)
                    z=.32+q*(top-.26)
                    tube((x,0,z-.064),(x-.06,0,z+.064),.032,.009,dark if zebra else chestnut,6)
            if deer:orb((-.72,0,-.025),.117,.21,.182,milk,16,10)
        body=part('Torso',root)
        cycle(body,'location',lambda t:(0,0,height+bob(t)))
        cycle(body,'rotation_euler',lambda t:(0,tilt(t),.016*sin(tau*t)))
        headpos=(.71,0,.11) if elephant else collar
        if elephant:
            loft([(-.23,0,.08,.17),(-.12,.04,.29,.34),(.08,.052,.355,.404),
                  (.222,.071,.321,.355),(.335,.05,.239,.276),(.419,-.004,.123,.16)],coat)
            for side in (-1,1):
                tube((.283,.133*side,-.123),(.41,.155*side,-.236),.054,.04,milk)
                tube((.41,.155*side,-.236),(.557,.184*side,-.268),.04,.025,milk)
                tube((.557,.184*side,-.268),(.695,.19*side,-.214),.025,.002,milk)
                orb((.285,.28*side,.056),.065,.033,.042,coat,14,8)
                orb((.308,.272*side,.023),.029,.022,.023,pupil,16,8)
                orb((.316,.292*side,.03),.005,.004,.005,light)
        else:
            loft([(-.122,.01,.035,.058),(-.072,0,.103,.129),(.04,0,.139,.166),
                  (.135,-.014,.137,.151),(.208,-.038,.111,.113),(.293,-.098,.087,.086),
                  (.388,-.162,.083,.082),(.43,-.18,.065,.054)],sand if tall else coat)
            muzzle=dark if zebra or deer else sand
            orb((.399,0,-.168),.066,.09,.063,muzzle,18,12)
            orb((.359,0,-.215),.074,.071,.032,chestnut if not zebra else dark,16,8)
            for side in (-1,1):
                orb((.421,.069*side,-.141),.023,.012,.013,pupil,12,8)
                tube((.432,.066*side,-.194),(.318,.079*side,-.186),.004,.003,dark)
                orb((.122,.129*side,.018),.049,.022,.038,chestnut,16,10)
                orb((.125,.143*side,.019),.033,.017,.029,iris,14,8)
                orb((.129,.153*side,.019),.023,.012,.021,pupil,16,10)
                orb((.137,.164*side,.027),.005,.004,.005,light)
                tube((.079,.142*side,.041),(.17,.128*side,.056),.012,.006,chestnut)
                if tall:
                    tube((.027,.069*side,.091),(.008,.079*side,.263),.039,.022,sand)
                    orb((.008,.079*side,.263),.031,.03,.03,chestnut)
                if name=='Stag':
                    beam=[(.025,.075,.12),(.061,.13,.236),(-.065,.215,.35),(-.24,.302,.44),(-.31,.35,.59),(-.34,.38,.72)]
                    for j,(p,q) in enumerate(zip(beam,beam[1:])):
                        a=V((p[0],side*p[1],p[2]));b=V((q[0],side*q[1],q[2]))
                        tube(a,b,.031-.005*j,.026-.005*j,sand,10)
                        if j:
                            orb(a,.029-j*.004,.029-j*.004,.029-j*.004,sand)
                            tip=a+V((.113+.024*sin(j),side*.043,.165+.037*j))
                            tube(a,tip,.022-.002*j,.002,sand)
        head=part('Head',body);head.location=headpos
        cycle(head,'rotation_euler',lambda t:(0,.038*cos(2*tau*t+.6)+(.14 if name=='Doe' else 0),.052*sin(t*tau)))
        for side in (-1,1):
            if elephant:
                # Scalloped fan, attached by its forward edge.
                outline=[(.085,.22),(.018,.34),(-.21,.414),(-.43,.364),(-.53,.21),(-.5,.045),(-.44,-.10),(-.39,-.126),(-.392,-.157),(-.27,-.32),(-.19,-.39),(-.088,-.276),(.013,-.075)]
                last=None
                for factor in (.01,.42,.78,1):
                    edge=[(-.18+(x+.18)*factor,side*(.173-.12*factor*factor-.18*x+.014*sin(i*2)),z*factor) for i,(x,z) in enumerate(outline)]
                    if last:
                        for k in range(len(edge)):face((last[k-1],last[k],edge[k],edge[k-1]),coat)
                    last=edge
                anchor=(.189,side*.204,.012)
            else:
                length=.18 if zebra else .24
                for k in range(10):
                    def edge(t,h):
                        return (-.088*t+.042*h*sin(pi*t),side*(length*t+.035*h*sin(pi*t)),(.195 if zebra else .114)*t-.068*h*sin(pi*t))
                    for h in (-1,1):
                        face([edge(k/10,0),edge((k+1)/10,0),edge((k+1)/10,h),edge(k/10,h)],ear if h<0 else coat)
                anchor=(0,side*.074,.085)
            flap=part('Ear',head);flap.location=anchor
            cycle(flap,'rotation_euler',lambda t:(side*.07*sin(tau*t),0,side*(.16 if elephant else .23)*sin(tau*t+side)))
        if elephant:
            parent=head
            for j in range(9):
                tube((0,0,0),(0,0,-.139),.118-j*.009,.108-j*.009,coat,16)
                orb((0,0,-.119),.110-j*.009,.110-j*.009,.091,coat,14,7)
                node=part('Trunk',parent)
                node.location=(.338,0,-.05) if not j else (0,0,-.126)
                cycle(node,'rotation_euler',lambda t:(.045*cos(tau*t-j*.33),(-.32 if j==0 else .049 if j<5 else -.23)+.046*sin(tau*t-j*.47),0))
                parent=node
        tube((0,0,0),(-.103,0,-.21 if deer else -.65),.033,.016,coat)
        orb((-.103,0,-.19 if deer else -.65),.052,.05,.106,milk if deer else dark)
        tail=part('Tail',body);tail.location=(-.77,0,-.05 if tall else .102)
        cycle(tail,'rotation_euler',lambda t:(.24*sin(tau*t),-.13+.09*cos(tau*t),0))
        # Four staggered contacts. Horizontal travel cancels during stance.
        # Solve the moving upper/lower leg joint from the fixed hoof target.
        for leg,(front,side,phase) in enumerate([(-1,-1,0),(1,-1,.25),(-1,1,.5),(1,1,.75)]):
            r=.149 if elephant else .068 if tall else .072 if zebra else .062
            x=front*(.477 if elephant else .49);y=side*(.205 if elephant else .145)
            l=(height-.145)*.515
            bones=[]
            for j in range(2):
                if elephant:
                    profile=[(0,1.32),(.32,1.23),(.78,1), (1,.92)] if not j else [(0,.95),(.48,.84),(.85,.88),(1,.99)]
                elif not j:
                    profile=[(-.19,1.3),(0,2.32),(.26,2.08),(.67,1.18),(.94,.87),(1,.87)]
                else:
                    profile=[(0,.9),(.23,.73),(.7,.52),(.89,.65),(1,.6)]
                hidepart=stockings if zebra else sand if j and tall else coat
                loft([(-l*t,0,r*m,r*m*(1 if elephant else 1.12)) for t,m in profile],hidepart,True)
                orb((0,0,0),r*(1.1 if elephant else 1) if j else r*1.86,r if j else r*1.77,r if j else r*2.3,hidepart,14,8)
                bones.append(part('Leg %d.%d'%(leg,j),root))
            if elephant:
                loft([(.136,0,.126,.135),(.075,.015,.146,.159),(.014,.023,.144,.164),(0,.023,.132,.157)],coat,True)
                for toe in (-1,0,1):
                    orb((.177-.03*abs(toe),.08*toe,.036),.016,.033,.029,sand,10,6)
            else:
                loft([(.114,0,.046,.051),(.081,.007,.054,.064),(.016,.031,.062,.09),(0,.032,.06,.089)],dark,True)
            foot=part('Foot %d'%leg,root)
            transforms=[{} for _ in range(7)]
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
                bend=min(.054 if elephant else .21,sqrt(max(.0005,l*l-line.length_squared*.25)))
                joint=(ankle+hip)*.5+front*normal*bend
                transforms[4][i+1]=sole
                for j,(a,b) in enumerate(((hip,joint),(joint,ankle))):
                    transforms[5+j][i+1]=(1,1,(b-a).length/l)
                    transforms[j*2][i+1]=a
                    transforms[j*2+1][i+1]=V((0,0,-1)).rotation_difference((b-a).normalized()).to_euler()
            for j,node in enumerate(bones):
                motion(node,'location',transforms[2*j],True)
                motion(node,'scale',transforms[5+j],True)
                motion(node,'rotation_euler',transforms[2*j+1],True)
            motion(foot,'location',transforms[4],True)
