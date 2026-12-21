"""Scenic stages • image cyclorama, dimensional set dressing and water."""
import bpy
from . import waterflow
import math
import random
from pathlib import Path
from math import sin,cos,pi,tau

# title, image, atlas cell, water, direction, accent, lighting
WORLDS={
 'CRATER': ('Ngorongoro Dawn',13,None,'meadow',1,'ffb433','day'),
 'FALLS': ('Kilimanjaro Falls',14,None,'stream',-1,'32e2c4','forest'),
 'SAVANNA': ('Baobab Sunset',15,None,'meadow',-1,'ff9946','sunset'),
 'GOLDEN': ('Golden Valley Lookout',7,None,'meadow',-1,'ffb351','sunset'),
 'STONE': ('Stone Cottage Stream',8,None,'stream',1,'f985ac','forest'),
 'APPLE': ('Apple Orchard Valley',9,None,'meadow',-1,'e94453','day'),
 'VILLAGE': ('Turquoise Village',10,None,'lake',1,'47d5cf','cool'),
 'TRENTO': ('Trento Golden Sunset',11,None,'meadow',1,'ff886a','sunset'),
 'BRIDGE': ('Trento Alpine Bridge',12,None,'stream',-1,'ffc864','day'),
 'BROOK': ('Cottage Falls',6,None,'stream',1,'fbac55','day'),
 'LAKE': ('Emerald Lake',5,None,'lake',-1,'52dad1','cool'),
 'SEA': ('Golden Cliffs',4,None,'ocean',1,'ff9975','sunset'),
 'CASTLE': ('Castle Shore',3,None,'lake',-1,'b6a3fa','day'),
 'STAG': ('Deer Hollow',2,None,'stream',1,'ffc451','day'),
 'ALPS': ('Alpine Meadow',1,0,'meadow',-1,'fbd775','cool'),
 'HARBOR': ('Blossom Harbor',1,1,'lake',1,'fb6297','day'),
 'GLEN': ('Forest Rapids',1,2,'stream',-1,'aee776','forest'),
 'ARCH': ('White Cliffs',1,3,'ocean',-1,'75e5ec','day'),
 'DUSK': ('Lavender Sunset',1,4,'meadow',1,'c090fc','sunset'),
 'FJORD': ('Mountain Fjord',1,5,'lake',1,'80ccfe','cool')}
ITEMS=[(k,v[0]+(' • mini' if v[1]==1 else ''),v[3].title()+' / '+v[6]) for k,v in WORLDS.items()]
ITEMS.append(('CLASSIC','Original Pop Festival','The original procedural set'))

def image_path(key):
    return str(Path(__file__).parent/'views'/('%d.webp'%WORLDS[key][1]))

def build(key,s,end,obj,mat,face,finish,orb,tube,motion,anim,greens,wood,cream,rose,gold,sun):
    title,num,cell,kind,side,tint,tone=WORLDS[key]
    s['video_template']=title
    rng=random.Random(301+(list(WORLDS).index(key)-9)%17)
    u=rng.uniform
    accent=mat('Stage trim',tint,.24)
    if tone=='sunset':
        sun.data.color=(1,.59,.31);sun.data.keyframe_insert('color',frame=1)
        sun.data.color=(1,.42,.22);sun.data.keyframe_insert('color',frame=end)
    elif tone in ('cool','forest'):
        sun.data.color=(.82,.94,1);sun.data.keyframe_insert('color',frame=1)
        sun.data.color=(1,.8,.63);sun.data.keyframe_insert('color',frame=end)
    # A curved panorama stays in world space. The camera passes through
    # physical depth layers without moving the mountains with the performers.
    custom=s.get('rs_image')
    image=bpy.data.images.load(custom or image_path(key),check_existing=not bool(custom))
    if not image.size[0]:raise ValueError("Cannot decode this landscape image")
    if not image.packed_file:image.pack()
    panorama=bpy.data.materials.new(title+' • horizon')
    panorama.use_nodes=True
    nt=panorama.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='EXTEND'
    em=nt.nodes.new('ShaderNodeEmission')
    nt.links.new(tex.outputs[0],em.inputs[0])
    if not custom:waterflow.animate(key,nt,tex,em,cell,end)
    nt.links.new(em.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
    for f,v in [(1,1.1),(max(2,int(.7*end)),1.28),(end,.89)]:
        em.inputs[1].default_value=v
        em.inputs[1].keyframe_insert('default_value',frame=f)
    x0,y0,w,h=0,0,1,1
    if cell is not None:
        x0=(cell%3)/3+.007;y0=(1-cell//3)/2+.012
        w=1/3-.014;h=.476
    # The painted animals fall outside these panoramic windows.
    if key=='CRATER':y0,h=.54,.46
    if key=='SAVANNA':y0,h=.49,.51
    if key=='STAG':x0,w=.365,.635
    if custom:x0,y0,w,h=0,0,1,1
    uv=[]
    def column(i):
        a=i*pi/72
        x,y=74*sin(a),74*cos(a)
        # Mirror only the lateral extensions outside the main shot.
        k=1-abs((.5+i/42)%2-1)
        return x,y,x0+w*k
    for i in range(-72,72):
        x,y,v=column(i);xx,yy,vv=column(i+1)
        bottom=-3 if key in ('CRATER','SAVANNA') else -27
        top=37 if s.get("rs_shape","WIDE")=="WIDE" else 56
        face([(x,y,bottom),(xx,yy,bottom),(xx,yy,top),(x,y,top)],panorama)
        uv.extend([(v,y0),(vv,y0),(vv,y0+h),(v,y0+h)])
    wall=finish(title+' • curved scenery')
    wall.visible_shadow=False
    layer=wall.data.uv_layers.new(name='Scenery')
    for loop,coord in zip(layer.data,uv):loop.uv=coord
    # Ground, sloping banks and water surface
    meadow=mat('Moss','77953b' if tone!='forest' else '426535')
    if key=='SAVANNA':
        meadow=mat('Amber plain','b68d43')
    def feather(material,near,far):
        material.surface_render_method='BLENDED'
        nt=material.node_tree
        pos=nt.nodes.new('ShaderNodeNewGeometry')
        sep=nt.nodes.new('ShaderNodeSeparateXYZ')
        ramp=nt.nodes.new('ShaderNodeMapRange')
        ramp.inputs[1].default_value=near
        ramp.inputs[2].default_value=far
        ramp.inputs[3].default_value=1
        ramp.inputs[4].default_value=0
        ramp.clamp=True
        nt.links.new(pos.outputs['Position'],sep.inputs[0])
        nt.links.new(sep.outputs['Y'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],nt.nodes.get('Principled BSDF').inputs['Alpha'])
    distant=mat('Far meadow','5b812d')
    if key in ('CRATER','SAVANNA'):
        distant=meadow.copy()
    elif num>=13:
        distant=meadow.copy()
        feather(distant,10,17)
    else:feather(distant,14,25)
    pine=mat('Pine needles','1e5243')
    stone=mat('Weathered stone','788379')
    lake=kind in ('lake','ocean')
    def bank(x):
        return (7.9 if lake else 9.5)+.52*sin(x*.58)+.25*cos(x*.9)
    for x in range(-70,70):
        a,b=bank(x),bank(x+1)
        face([(x,-66,-.04),(x+1,-66,-.04),(x+1,b,-.04),(x,a,-.04)],meadow)
        face([(x,a,-.04),(x+1,b,-.04),(x+1,b+.65,-.61),(x,a+.65,-.61)],stone)
        if not lake:
            dy=3.6 if kind=='stream' else 0
            face([(x,a+dy,-.11),(x+1,b+dy,-.11),(x+1,66,-.16),(x,66,-.16)],distant)
    terrain=finish('Shoreline')
    if not s.get('circle',False):terrain.location.z=.04
    if kind!='meadow':
        water=mat('Wind ripples','157ba5' if kind=='ocean' else '178b8b')
        if lake:feather(water,11,27)
        nt=water.node_tree;nodes=nt.nodes;links=nt.links
        p=nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.21
        p.inputs['Metallic'].default_value=.36
        noise=nodes.new('ShaderNodeTexNoise');noise.noise_dimensions='4D'
        noise.inputs['Scale'].default_value=1.9
        mapping=nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY'
        mapping.inputs[1].default_value=(.39,1.85,1)
        links.new(nodes.new('ShaderNodeTexCoord').outputs['Object'],mapping.inputs[0])
        links.new(waterflow.current(nt,mapping.outputs[0],(-.48,.18,0) if not lake else (-.065,.25,0),end),noise.inputs['Vector'])
        for f in (1,end):
            noise.inputs['W'].default_value=f*.024;noise.inputs['W'].keyframe_insert('default_value',frame=f)
        bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.39
        bump.inputs['Distance'].default_value=.14
        links.new(noise.outputs[0],bump.inputs['Height']);links.new(bump.outputs[0],p.inputs['Normal'])
        # Shared grid with two independent travelling wave components
        nx,ny=161,101
        def point(i,j):
            x=(i-80)*.66
            return (x,bank(x)+.1+j*(.56 if lake else .039),-.29)
        me=bpy.data.meshes.new('Ripple grid')
        me.from_pydata([point(i,j) for j in range(ny) for i in range(nx)],[],[(a,a+1,a+1+nx,a+nx) for j in range(ny-1) for i in range(nx-1) for a in [j*nx+i]])
        me.materials.append(water)
        wave=obj('Moving water',me);wave.shape_key_add(name='Calm')
        for n in range(2):
            shape=wave.shape_key_add(name='Swell '+str(n));shape.slider_min=-1
            for pt in shape.data:
                x,y,z=pt.co
                pt.co.z+=(.082 if kind=='ocean' else .036)*sin(x*.87+y*2.8+n*pi/2)
            anim(me.shape_keys,'key_blocks["'+shape.name+'"].value',0,[1,21,41,61,81],[sin((i+n)*pi/2) for i in range(5)],True)
        for i in range(100):
            x=u(-19,19);y=bank(x)+u(.6,3.4 if not lake else 11)
            orb((x,y,-.234),u(.062,.27),.017,.009,cream,5,3)
        glints=finish('Drifting light')
        motion(glints,'location',{1:(-.48,0,0),48:(.48,0,.038),95:(-.48,0,0)},True)
        if lake:
            for i in range(2):
                x=(-1 if i else 1)*(8+i*3);y=17+i*4
                tube((-1,0,.14),(1,0,.14),.19,.1,wood)
                tube((0,0,.14),(0,0,2.5),.027,.027,wood)
                face([(-.9,0,.42),(-.08,0,.42),(-.08,0,2.4)],cream)
                face([(.05,0,.42),(.86,0,.42),(.05,0,2.1)],accent)
                boat=finish('Sailing skiff')
                motion(boat,'location',{1:(x,y,-.26),end:(x-side*10,y+1,-.26)})
                motion(boat,'rotation_euler',{1:(0,.055,0),45:(0,-.05,0),89:(0,.055,0)},True)
    # Layered flower beds and individual reeds along the rim.
    for i in range(220):
        x=u(-18,18);y=bank(x)-.15
        orb((x,y,-.11),u(.1,.44),u(.17,.37),u(.13,.39),stone,7,4)
    finish('Bank stones')
    for i in range(560):
        x=u(-13,13);y=u(6.2,bank(x)-.5)
        if kind=='meadow':y+=u(0,6)
        if key in ('CRATER','SAVANNA','STAG') and 6.7<y<8.45:continue
        z=u(.18,.57)
        face([(x-.04,y,0),(x+.04,y,0),(x+.065,y,z)],rng.choice(greens))
        if i%3==0:orb((x+.065,y,z),.057,.048,.085,rng.choice([rose,accent,cream,gold]),5,3)
    plants=finish('Wildflower drift')
    from .dynamics import vegetation,canopy
    vegetation(plants,end,.35,s.get("rs_wind",1),anim)
    # Trees at the edges frame the stage while leaving a view through the center.
    for sign in ([-1,1] if num<13 else []):
        for j in range(6 if tone=='forest' else 3):
            x=sign*(9.8+j*1.38);y=u(2.5,6)
            height=u(3.2,6.6)
            tube((x,y,0),(x,y,height),.2,.04,wood)
            for level in range(5):
                z=height*(.18+level*.15)
                tube((x,y,z),(x,y,z+height*.35),height*(.155-level*.024),.025,pine,10)
                for j in range(12):
                    t=tau*j/12+level*.35
                    length=height*(.21-level*.032)*u(.82,1.13)
                    tube((x,y,z+height*.16),(x+length*cos(t),y+length*sin(t),z-u(0,.22)),height*.078,.018,rng.choice([greens[3],pine,greens[4]]),6)
    if num<13:canopy(finish('Fir grove'),end,s.get('rs_wind',1),anim)
    for i in range(3):
        for j in range(26):
            orb((u(-10,10),u(3,7),u(.4,3.8)),.016,.016,.016,accent,5,3)
        pollen=finish('Pollen')
        motion(pollen,'location',{1:(0,0,0),75+i*16:(.65,.45,.5),149+i*32:(0,0,0)},True)
    if kind=='stream':
        # Separate dimensional spillway on the near bank, beyond the performers.
        x=side*(5.8 if key=='FALLS' else 6.2);y=bank(x)+3.45
        for j in range(26):
            xx=x+u(-2.1,2.1)
            orb((xx,y+u(.3,1.7),.47),u(.42,.97),.94,u(.72,1.6),stone,8,6)
        finish('Cascade • boulders')
        sheet=mat('Descending sheet','91d7e7')
        net=sheet.node_tree
        shader=net.nodes.get('Principled BSDF')
        coords=net.nodes.new('ShaderNodeTexCoord').outputs['Object']
        flow=waterflow.current(net,coords,(0,1.6,3.3),end)
        noise=net.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=4
        net.links.new(flow,noise.inputs['Vector'])
        foam=net.nodes.new('ShaderNodeValToRGB')
        foam.color_ramp.elements[0].position=.32
        foam.color_ramp.elements[0].color=(.015,.22,.31,1)
        foam.color_ramp.elements[1].position=.65
        net.links.new(noise.outputs[0],foam.inputs[0])
        for channel in ('Base Color','Emission Color'):
            net.links.new(foam.outputs[0],shader.inputs[channel])
        shader.inputs['Emission Strength'].default_value=.52
        shader.inputs['Roughness'].default_value=.19
        for j in range(22):
            xx=x+(j-10.5)*.082
            for i in range(12):
                def fall(t,dx):
                    return (xx+dx,y-1.35*t-.06*sin(3*j),1.93-2.2*t*t)
                face([fall(i/12,0),fall((i+1)/12,0),fall((i+1)/12,.091),fall(i/12,.091)],sheet)
            orb((xx,y-1.34,-.17),.17,.27,u(.07,.17),cream,6,3)
        finish('Cascade • spillway')
        for k in range(6):
            for j in range(14):
                orb((u(-.88,.88),-.11,u(-.075,.075)),.022,.024,u(.032,.14),cream,5,3)
            drops=finish('Cascade • spray')
            # Retract below the surface before resetting to the lip.
            start=1+k*4
            motion(drops,'location',{start+i*4:(x,y-1.35*i/6,1.93-2.24*(i/6)**2) for i in range(7)},True)
            motion(drops,'scale',{start:(0,)*3,start+2:(1,)*3,start+21:(1,)*3,start+24:(0,)*3},True)
    if key=='DUSK':
        purple=mat('Lavender','8543bb')
        for i in range(-10,11):
            for j in range(22):
                y=9+j*.53
                orb((i*(1.1+j*.028),y,.09),.51,.55,u(.32,.62),purple if i%2 else accent,7,4)
        rows=finish('Lavender rows')
        vegetation(rows,end,.27,s.get('rs_wind',1),anim)
    if 7<=num<=12:
        # Flanking railings leave the central valley view open.
        for side in [-1,1]:
            for i in range(6):
                x=side*(5.35+1.55*i)
                tube((x,6.38,0),(x,6.38,1.04),.068,.058,wood)
                if i<5:
                    for z in (.42,.89):
                        tube((x,6.38,z),(x+1.55*side,6.38,z),.042,.042,wood)
            for j in range(10):
                x=side*(5.35+.775*j)
                orb((x,6.34,.98),.065,.065,.069,accent)
        finish('Valley • split rail fence')
        if key in ('APPLE','TRENTO','GOLDEN'):
            for j in range(5):
                for i in range(12):
                    x=u(-11,11);y=u(2.7,6.1)
                    orb((x,y,u(0,1.2)),.055,.028,.012,rng.choice([gold,accent,cream]),6,3)
                group=finish('Drifting petals')
                motion(group,'location',{1+j*36+i*30:(i*.37+.42*sin(i*1.7),.23*sin(i),5-i*1.12) for i in range(7)},True)
    if num<13:return
    # Wind moves leaf tips and seed heads, leaving the bases fixed.
    def wind(name,amount):
        plant=finish(name)
        vegetation(plant,end,amount,s.get("rs_wind",1),anim)
    ochre=mat('Seed heads','efb74f')
    reed=mat('Reeds','b88136' if key=='SAVANNA' else '78882c')
    bark=mat('Acacia bark','543421')
    if key!='FALLS':
        for side in (-1,1):
            x=side*10.6;y=6.9;height=4.35 if side==1 else 5.4
            tube((x,y,-.1),(x+.3,y,height*.56),.32,.185,bark)
            for k in range(8):
                a=tau*k/8
                tip=(x+cos(a)*u(1.4,2.65),y+sin(a)*1.6,height+u(-.48,.21))
                middle=((x+tip[0])*.5,y,height*.72)
                tube((x+.3,y,height*.53),middle,.143,.095,bark,7)
                tube(middle,tip,.095,.031,bark,7)
                for j in range(5):
                    orb((tip[0]+u(-.68,.68),tip[1]+u(-.75,.75),tip[2]+u(-.15,.15)),u(.62,1.18),.8,u(.2,.43),rng.choice([pine,greens[3],greens[4]]),8,5)
        canopy(finish('Umbrella acacias'),end,s.get('rs_wind',1),anim)
        for i in range(1400):
            x=u(-15,15);y=u(8.6,12.6);h=u(.28,.82)
            face([(x-.021,y,0),(x+.023,y,0),(x+.16,y,h)],reed)
            if i%4==0:orb((x+.16,y,h),.022,.02,.091,ochre,4,3)
        wind('Rolling grass',.28)
    else:
        hibiscus=mat('Hibiscus','ff3b28')
        for i in range(80):
            x=rng.choice([-1,1])*u(6.45,10.25);y=u(-1,7)
            for k in range(6):
                a=k*2.4;h=u(.43,1.7)
                def leaf(t,side):
                    r=t*t*.82;w=side*.147*sin(pi*t)
                    return (x+cos(a)*r-sin(a)*w,y+sin(a)*r+cos(a)*w,h*sin(t*1.92))
                for j in range(6):
                    face([leaf(j/6,-1),leaf(j/6,1),leaf((j+1)/6,1),leaf((j+1)/6,-1)],greens[2+k%3])
            for j in range(5):
                a=tau*j/5
                orb((x+.098*cos(a),y,1+.098*sin(a)),.078,.045,.082,hibiscus,6,4)
            orb((x,y-.04,1),.05,.05,.05,gold)
        wind('Heliconia grove',.226)
    # Ribbons of warm light following the detected drum accents.
    glow=mat('Beat lamps',tint,1.3)
    socket=glow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f in s['accent_frames']:
        for t,v in ((f-2,.6),(f,3.8),(f+4,.6)):
            socket.default_value=v;socket.keyframe_insert('default_value',frame=t)
    for i in range(54 if s.get("circle",False) else 0):
        a=tau*i/54
        orb((5.93*cos(a),5.93*sin(a),.02),.044,.044,.028,glow,7,4)
    if s.get('circle',False):finish('Pulse • stage rim')
    for i in range(6):
        for j in range(16):
            orb((u(-11,11),u(4,9),u(.3,3.65)),.018,.018,.018,glow,5,3)
        fly=finish('Fireflies')
        motion(fly,'location',{1+j*(24+i):(sin(j*pi/4+i)*.44,cos(j*pi/4)*.22,.22*sin(j*pi/2)) for j in range(9)},True)
