"""Water-only material layers in the UV space of the bundled panoramas."""
import bpy
import numpy as np

# Hand-traced shorelines. Coordinates use a 240 by 135 reference canvas.
# First group contains open water, second group contains vertical falls.
REGIONS={
'FALLS':(['89 88 151 88 137 94 102 96','114 103 171 98 208 107 219 135 152 135 144 119'],
         ['84 17 91 18 99 24 105 82 100 87 87 84 87 44','104 46 108 49 113 83 108 84']),
'BROOK':(['88 84 105 81 126 89 116 91 161 96 161 100 211 108 240 108 240 135 189 135 170 118 141 112 122 104'],
         ['39 39 46 40 52 61 42 60']),
'STAG':(['100 66 159 66 140 75 98 73','116 90 144 87 177 103 150 107 223 125 180 135 101 127 131 116 100 103'],
        ['212 21 217 20 211 46 206 48','121 81 137 80 132 88 119 88']),
'STONE':(['127 95 144 92 147 104 161 103 199 112 213 110 240 119 240 135 151 135 155 119 127 107'],
         ['128 86 161 86 154 95 128 95']),
'LAKE':(['101 69 240 68 240 109 215 109 174 95 129 94 117 83 79 77'],['198 45 201 44 198 68 193 68']),
'CASTLE':(['118 67 240 66 240 82 213 83 164 79 143 83 128 77','128 101 148 98 164 104 143 109 213 129 190 135 125 118'],[]),
'SEA':(['54 51 123 43 95 55 66 59','204 39 240 38 240 135 146 135 155 105 183 96 200 93 213 86 215 72 199 66'],[]),
'VILLAGE':(['79 71 125 70 188 79 240 79 240 135 183 135 149 117 134 100 110 94 107 87 82 83'],[]),
'APPLE':(['149 91 169 91 191 101 225 111 240 111 240 128 207 112 179 106'],[]),
'TRENTO':(['158 81 172 81 185 92 229 104 240 104 240 125 203 108 166 99'],[]),
'BRIDGE':(['100 87 135 86 189 97 223 100 240 105 240 135 162 135 116 113 165 107 123 98'],[]),
'CRATER':(['146 61 200 61 218 68 196 74 125 73 109 69'],[]),
'GOLDEN':(['141 79 148 79 140 87 145 92 141 94 135 87'],[]),
'ALPS':(['63 86 153 77 240 76 240 112 161 109 107 99'],[]),
'HARBOR':(['106 81 183 78 196 71 240 71 240 135 155 135 92 113'],[]),
'GLEN':(['126 81 194 75 177 85 227 91 199 102 240 112 240 135 191 135 159 112 110 98'],
        ['146 70 181 69 176 80 145 80','175 104 214 102 205 111 179 112']),
'ARCH':(['142 72 204 70 219 46 240 46 240 124 113 100'],[]),
'FJORD':(['49 74 170 73 240 75 240 135 166 129 140 117 87 98'],['224 36 228 36 215 63 210 64'])}


def mask(key):
    # Feather boundaries and pack only the selected template into the project.
    width,height=960,540
    y,x=np.ogrid[height-1:-1:-1,0:width]
    data=np.zeros((height,width,4),dtype='f')
    data[:,:,3]=1
    for channel,polys in enumerate(REGIONS[key]):
        layer=data[:,:,channel]
        for polygon in polys:
            points=np.fromstring(polygon,sep=' ').reshape(-1,2)*4
            inside=np.zeros(layer.shape,bool)
            a,b=points[-1]
            for c,d in points:
                if b!=d:
                    inside ^= ((b>y)!=(d>y)) & (x < a+(y-b)*(c-a)/(d-b))
                a,b=c,d
            layer[inside]=1
        for _ in range(4):
            for axis in (0,1):
                pad=np.pad(layer,((3,3),(3,3)),mode='edge')
                layer[:]=sum(np.roll(pad,i,axis)[3:-3,3:-3] for i in range(-3,4))/7
    im=bpy.data.images.new(key+' • Water zones',width,height,alpha=True)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(data.ravel())
    im.update()
    im.pack()
    return im


def current(nt,vector,speed,end):
    offset=nt.nodes.new('ShaderNodeVectorMath')
    offset.operation='ADD'
    offset.label='Current • 30 fps'
    nt.links.new(vector,offset.inputs[0])
    for frame in (1,end):
        offset.inputs[1].default_value=tuple(v*(frame-1)/30 for v in speed)
        offset.inputs[1].keyframe_insert('default_value',frame=frame)
    for fc in nt.animation_data.action.fcurves:
        if fc.data_path==offset.inputs[1].path_from_id('default_value'):
            for pt in fc.keyframe_points:pt.interpolation='LINEAR'
    return offset.outputs[0]


def animate(key,nt,tex,em,cell,end):
    if key not in REGIONS:return
    new=nt.nodes.new
    link=nt.links.new
    uv=new('ShaderNodeTexCoord').outputs['UV']
    def vector(socket,op,xyz):
        n=new('ShaderNodeVectorMath');n.operation=op
        link(socket,n.inputs[0]);n.inputs[1].default_value=xyz
        return n.outputs[0]
    if cell is not None:
        uv=vector(uv,'SUBTRACT',(cell%3/3+.007,(1-cell//3)/2+.012,0))
        uv=vector(uv,'MULTIPLY',(1/(1/3-.014),1/.476,1))
    zones=new('ShaderNodeTexImage');zones.image=mask(key);zones.extension='EXTEND'
    link(uv,zones.inputs[0])
    channels=new('ShaderNodeSeparateColor');link(zones.outputs[0],channels.inputs[0])
    base=tex.outputs[0]
    for i,regions in enumerate(REGIONS[key]):
        if not regions:continue
        # Positive sampling offset in V makes a feature descend on the wall.
        stream=key in ('BROOK','STONE','GLEN','BRIDGE','TRENTO','APPLE','FALLS','STAG')
        speed=(0,.39,0) if i else ((-.028,.055,0) if stream else (-.013,.009,0))
        moving=current(nt,uv,speed,end)
        coords=vector(moving,'MULTIPLY',(195,19,1) if i else (38,280,1))
        noise=new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1
        noise.inputs['Detail'].default_value=3
        link(coords,noise.inputs['Vector'])
        ramp=new('ShaderNodeValToRGB')
        low,high=ramp.color_ramp.elements
        low.position=.29;low.color=(.07,.17,.24,1) if i else (.025,.095,.115,1)
        high.position=.69;high.color=(1.7,1.9,2,1) if i else (.8,1,1.1,1)
        link(noise.outputs[0],ramp.inputs[0])
        weight=new('ShaderNodeMath');weight.operation='MULTIPLY'
        weight.inputs[1].default_value=.61 if i else (.26 if stream else .16)
        link(channels.outputs[i],weight.inputs[0])
        mix=new('ShaderNodeMixRGB');mix.label='Descending spray' if i else 'Surface ripples'
        link(weight.outputs[0],mix.inputs[0]);link(base,mix.inputs[1]);link(ramp.outputs[0],mix.inputs[2])
        base=mix.outputs[0]
    link(base,em.inputs[0])
