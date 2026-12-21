bl_info = {"name":"RhythmScape • MP3 to Music Video", "author":"scene_video",
           "version":(0,9,5), "blender":(4,3,0), "category":"Animation",
           "location":"3D View > Sidebar > RhythmScape"}
import bpy, os, uuid, shutil
from . import delivery
from bpy.props import StringProperty, IntProperty, BoolProperty, EnumProperty
from . import stage, worlds


from .pulse import analyse
import bpy.utils.previews
_thumbs=None

BUNDLED = os.path.isfile(worlds.image_path("CRATER"))

class Settings(bpy.types.PropertyGroup):
    dynamics: bpy.props.FloatProperty(name="Body and clothing",default=1,min=0,max=1.35,description="Spring response baked at generation. Zero restores the original choreography")
    wind: bpy.props.FloatProperty(name="Wind strength",default=1,min=0,max=1.5,description="Trees, grass, flowers and clothing")
    circle: BoolProperty(name="Circular stage",default=False)
    spotlight: BoolProperty(name="Performer close-ups",default=True)
    show_templates: BoolProperty(name="Show all templates",default=True)
    world: EnumProperty(name="Video template",items=worlds.ITEMS,default="CRATER" if BUNDLED else "CLASSIC")
    backdrop: StringProperty(name="Your landscape",subtype='FILE_PATH')
    singing: EnumProperty(name="Lip sync",items=[('LEAD','Lead singer','Front performer'),('GROUP','All dancers','Group vocals'),('OFF','Off','Instrumental')])
    vocals: StringProperty(name="Vocal guide",subtype='FILE_PATH')
    lyrics: StringProperty(name="Timed lyrics",subtype='FILE_PATH')
    song: StringProperty(name="Music",subtype='FILE_PATH')
    intro: StringProperty(name="Optional intro",subtype='FILE_PATH')
    seconds: IntProperty(name="Intro seconds",default=6,min=1,max=60)
    automatic: BoolProperty(name="Detect tempo",default=True)
    style: EnumProperty(name="Dance",items=[('AUTO','Follow music',''),('GROOVE','Groove',''),('SHUFFLE','Shuffle',''),('SWAY','Gentle sway',''),('STEP','Side steps',''),('BOUNCE','Bounce',''),('WAVE','Wave and cheer',''),('CLAP','Clap along',''),('REPLY','Call and response','')])
    bpm: IntProperty(name="BPM",default=110,min=60,max=200)
    crowd: IntProperty(name="Spectators",default=13,min=0,max=13)
    effects: BoolProperty(name="Beat VFX",default=True)
    aspect: EnumProperty(name="Canvas",items=[('WIDE','Landscape 16:9','YouTube'),('TALL','Portrait 9:16','Reels and Shorts'),('SQUARE','Square 1:1','Social feed')])
    size: EnumProperty(name="Resolution",items=[(str(h),str(h)+'p','') for h in (360,720,1080,1440,2160)],default="720")
    samples: EnumProperty(name="EEVEE samples",items=[(str(i),str(i),'') for i in (1,4,16,64)],default='4')
    output: StringProperty(name="MP4",subtype='FILE_PATH',default=os.path.expanduser("~/RhythmScape.mp4"))
    result: StringProperty()


def strips(editor):
    return editor.strips if hasattr(editor,'strips') else editor.sequences


def generate(ctx, opts, path, end, bpm, grid,energy,bass,accents):
    intro = os.path.abspath(bpy.path.abspath(opts.intro)) if opts.intro else None
    if intro and (not os.path.isfile(intro) or opts.size!='720' or opts.aspect!='WIDE'):
        raise ValueError("Use an existing intro clip and landscape 720p. Clear intro for higher resolutions.")
    output = os.path.abspath(bpy.path.abspath(opts.output))
    if os.path.exists(output):
        raise ValueError("Choose a new output filename to preserve the previous render")
    if not output.lower().endswith('.mp4') or os.path.realpath(output) in [
            os.path.realpath(p) for p in (path,intro) if p]:
        raise ValueError("Choose a separate .mp4 output")
    delivery.validate_output(output)
    if opts.world != 'CLASSIC' and (opts.backdrop or not BUNDLED):
        image = os.path.abspath(bpy.path.abspath(opts.backdrop))
        if not os.path.isfile(image) or not image.lower().endswith(('.jpg','.jpeg','.png','.webp')):
            raise ValueError('Select a landscape JPG, PNG or WebP for this stage')
    else:
        image = ''
    original_scene = ctx.window.scene
    master = bpy.data.scenes.new("RhythmScape • Music video")
    concert = bpy.data.scenes.new("RhythmScape • Festival")
    try:
        for scene in (master,concert):
            scene.render.fps = 30
            scene.render.fps_base = 1
        master.frame_end = end
        seq = strips(master.sequence_editor_create())
        offset = 0
        if intro:
            clip = seq.new_movie("Opening flight",intro,2,1)
            if abs(clip.fps-30)>.01:
                raise ValueError("Choose a 30 fps intro")
            offset = min(clip.frame_duration,opts.seconds*30)
            if end-offset<300:
                raise ValueError("Leave 10 seconds for the festival")
            clip.frame_final_duration = offset
            clip.transform.scale_x = clip.transform.scale_y = max(
                1280/clip.elements[0].orig_width,720/clip.elements[0].orig_height)
        ctx.window.scene = concert
        active=[(f-offset,a) for f,a in zip(grid,accents) if offset<f<=end]
        concert["rs_wind"]=opts.wind
        concert["rs_dynamics"]=opts.dynamics
        concert["rs_shape"] = opts.aspect
        if image: concert["rs_image"] = image
        singing_track=None
        if opts.singing!='OFF':
            from .singing import cues
            def local_file(value):
                name=os.path.abspath(bpy.path.abspath(value))
                if not os.path.isfile(name):raise ValueError("Missing file: "+name)
                return name
            singing_track=cues(local_file(opts.vocals) if opts.vocals else path,
                               local_file(opts.lyrics) if opts.lyrics else None,end,offset)
        stage.build(concert,[f for f,a in active],end-offset,opts.crowd,opts.effects,
                    energy[offset:],bass[offset:],[a for f,a in active],opts.style,opts.world,opts.spotlight,opts.circle,opts.singing,singing_track)
        for scene in (concert,master):
            r = scene.render
            r.engine = 'BLENDER_EEVEE_NEXT'
            r.resolution_x,r.resolution_y = dimensions(opts)
            r.resolution_percentage = 100
            scene.eevee.taa_render_samples = int(opts.samples)
        master["rs_id"] = str(uuid.uuid4())
        master["rs_output"] = output
        master["rs_end"] = end
        if opts.aspect!='WIDE':
            concert.camera.data.sensor_fit='VERTICAL'
            concert.camera.data.sensor_height=23 if opts.aspect=="SQUARE" else 25
        master.view_settings.view_transform = 'Standard'
        music = seq.new_sound("Original music",path,1,1)
        music.sound.pack()
        seq.new_scene("Live festival",concert,2,offset+1)
        for m in concert.timeline_markers:
            master.timeline_markers.new(m.name,frame=m.frame+offset)
        master["estimated_bpm"] = float(bpm)
        master["beat_frames"] = grid
        r = master.render
        r.use_sequencer = True
        r.image_settings.file_format = 'FFMPEG'
        r.ffmpeg.format = 'MPEG4'
        r.ffmpeg.codec = 'H264'
        r.ffmpeg.audio_codec = 'AAC'
        r.ffmpeg.audio_mixrate = 48000
        r.ffmpeg.audio_bitrate = 320
        r.ffmpeg.constant_rate_factor = 'HIGH'
        r.filepath = output
        ctx.window.scene = master
        master.frame_set(1)
        return master
    except Exception:
        ctx.window.scene = original_scene
        bpy.data.scenes.remove(master)
        bpy.data.scenes.remove(concert)
        raise


def dimensions(o):
    h=int(o.size)
    w=h*16//9
    return {'WIDE':(w,h),'TALL':(h,w),'SQUARE':(h,h)}[o.aspect]


def run_build(operator,ctx,action):
    opts=ctx.window_manager.rhythmscape
    try:
        if bpy.app.is_job_running('RENDER'):
            raise ValueError("A render is already running")
        path=os.path.abspath(bpy.path.abspath(opts.song))
        if not os.path.isfile(path):
            raise ValueError("Select an audio file first")
        if action!='ANALYZE':
            delivery.validate_output(os.path.abspath(bpy.path.abspath(opts.output)))
        data=analyse(path,0 if opts.automatic else opts.bpm)
        end,bpm,grid=data[:3]
        stats=f"{bpm:.1f} BPM • {end} frames • {len(grid)} beats"
        if action=='ANALYZE':
            opts.result="Analysis only • "+stats
        else:
            master=generate(ctx,opts,path,*data)
            opts.result="Project built • no MP4 yet"
            if action=='EXPORT':
                opts.result="Starting MP4 • "+os.path.basename(master.render.filepath)
                result=bpy.ops.render.render('EXEC_DEFAULT' if bpy.app.background else 'INVOKE_DEFAULT',
                                             animation=True,scene=master.name)
                if 'CANCELLED' in result:
                    raise ValueError("Render cancelled or could not start. Check Blender's render window.")
                if 'FINISHED' in result:
                    if not os.path.isfile(master.render.filepath):
                        raise ValueError('Render returned without the requested MP4. Check Output Properties.')
                    opts.result="Saved "+master.render.filepath
                else:
                    opts.result="Render requested • see Render window"
        operator.report({'INFO'},opts.result)
        return {'FINISHED'}
    except Exception as exc:
        import traceback
        traceback.print_exc()
        opts.result="Error • "+str(exc)
        operator.report({'ERROR'},str(exc))
        return {'CANCELLED'}


class Analyze(bpy.types.Operator):
    bl_idname="rhythmscape.analyze"
    bl_label="Analyze music only"
    def execute(self,ctx):
        return run_build(self,ctx,'ANALYZE')


class Export(bpy.types.Operator):
    bl_idname="rhythmscape.export_video"
    bl_label="Generate and render MP4"
    bl_description="Build a new project and start rendering to the selected MP4 file"
    def execute(self,ctx):
        return run_build(self,ctx,'EXPORT')


class Build(bpy.types.Operator):
    bl_idname="rhythmscape.generate"
    bl_label="Build editable project"
    # Keep older scripts working without persisting their flags across invocations.
    export_now: BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    analyze_only: BoolProperty(default=False,options={'SKIP_SAVE','HIDDEN'})
    def execute(self,ctx):
        return run_build(self,ctx,'ANALYZE' if self.analyze_only else 'EXPORT' if self.export_now else 'BUILD')


class ChooseTemplate(bpy.types.Operator):
    bl_idname = 'rhythmscape.choose_template'
    bl_label = 'RhythmScape: Choose Video Template'
    bl_property = 'template'
    template: EnumProperty(name="Video template",items=worlds.ITEMS)

    def invoke(self,context,event):
        context.window_manager.invoke_search_popup(self)
        return {'RUNNING_MODAL'}

    def execute(self,context):
        o=context.window_manager.rhythmscape
        o.world=self.template
        o.show_templates=False
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type=='VIEW_3D':
                    area.tag_redraw()
        self.report({'INFO'},'Selected '+dict((k,n) for k,n,_ in worlds.ITEMS)[o.world])
        return {'FINISHED'}


class Panel(bpy.types.Panel):
    bl_idname = "RHYTHMSCAPE_PT_music"
    bl_label = "RhythmScape 0.9.5"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'RhythmScape'
    def draw(self,ctx):
        ui = self.layout
        o = ctx.window_manager.rhythmscape
        box=ui.box()
        box.label(text="01   Video template")
        box.prop(o,'world',text="Template")
        box.operator(ChooseTemplate.bl_idname,text="Search 21 templates",icon='VIEWZOOM')
        box.prop(o,'show_templates',toggle=True)
        if o.show_templates:
            options=box.column(align=True)
            options.operator_context='EXEC_DEFAULT'
            for key,title,_ in worlds.ITEMS:
                options.operator(ChooseTemplate.bl_idname,text=title,depress=o.world==key).template=key
        if o.world!='CLASSIC' and o.backdrop:
            box.label(text="Custom image overrides scenery",icon='INFO')
        if o.world!='CLASSIC':
            scene=worlds.WORLDS[o.world]
            box.prop(o,'backdrop')
            if not BUNDLED and not o.backdrop:
                box.label(text="Choose your own 16:9 image",icon='INFO')
            if not o.backdrop and _thumbs and o.world in _thumbs:
                box.template_icon(icon_value=_thumbs[o.world].icon_id,scale=6)
            box.label(text=scene[3].title()+'  /  '+scene[6].title())
        ui.label(text="02   Soundtrack",icon='SOUND')
        ui.prop(o,'song')
        ui.prop(o,'singing')
        if o.singing!='OFF':
            ui.prop(o,'vocals')
            ui.prop(o,'lyrics')
            ui.label(text='Optional vocal track and .lrc')

        ui.prop(o,'automatic')
        if not o.automatic:ui.prop(o,'bpm')
        ui.label(text='03   Performance',icon='ARMATURE_DATA')
        ui.prop(o,'circle')
        ui.prop(o,'spotlight')
        ui.prop(o,'style')
        ui.operator(Analyze.bl_idname,icon='SOUND')
        if o.result: ui.label(text=o.result)
        ui.prop(o,'intro')
        if o.intro: ui.prop(o,'seconds')
        physics=ui.box()
        physics.label(text="Secondary motion",icon='PHYSICS')
        physics.prop(o,'dynamics',slider=True)
        physics.prop(o,'wind',slider=True)
        for key in ('crowd','effects'):
            ui.prop(o,key)
        box=ui.box()
        box.label(text="04   Delivery",icon='OUTPUT')
        for key in ('aspect','size','samples','output'):
            box.prop(o,key)
        w,h=dimensions(o)
        box.label(text=f"{w} × {h}  •  30 fps")
        if o.intro and (o.aspect!='WIDE' or o.size!='720'):
            box.label(text="Intro requires landscape 720p",icon='ERROR')
        if o.size=='360':
            box.label(text="Draft size • try 1 sample")
        row=box.row()
        row.scale_y=1.5
        row.operator(Export.bl_idname,icon='RENDER_ANIMATION')
        box.operator(Build.bl_idname,text="Build project only",icon='ARMATURE_DATA')
        if o.result:box.label(text=o.result)
        if 'rs_id' in ctx.scene:
            s=ctx.scene
            box=ui.box()
            box.label(text="Active project • resumable",icon='FILE_MOVIE')
            box.label(text=os.path.basename(s['rs_output']))
            box.label(text=f"{s.render.resolution_x} × {s.render.resolution_y} • {s.frame_end} frames")
            try:
                free=shutil.disk_usage(os.path.dirname(s['rs_output'])).free/2**30
                raw=s.render.resolution_x*s.render.resolution_y*3*s.frame_end/2**30
                box.label(text=f"{free:.1f} GiB free • {raw:.1f} GiB raw RGB",icon='ERROR' if free<raw else 'INFO')
            except OSError:
                box.label(text="Check output drive",icon='ERROR')
            box.label(text="Save .blend before rendering")
            box.operator(delivery.Delivery.bl_idname,icon='RENDER_ANIMATION')
            box.operator(delivery.Delivery.bl_idname,text='Assemble MP4',icon='FILE_MOVIE').finish=True
            box.operator(delivery.Delivery.bl_idname,text='New cache after edits').fresh=True


classes = (Settings,ChooseTemplate,Analyze,Export,Build,delivery.Delivery,Panel)
def register():
    global _thumbs
    if BUNDLED and not bpy.app.background:
        _thumbs=bpy.utils.previews.new()
        for key,(_,image,cell,*_) in worlds.WORLDS.items():
            filename=(str(image) if cell is None else 'm'+str(cell))+'.jpg'
            try:
                _thumbs.load(key,os.path.join(os.path.dirname(__file__),'thumbs',filename),'IMAGE')
            except Exception as error:
                print('RhythmScape thumbnail unavailable:',filename,error)
    for cls in classes: bpy.utils.register_class(cls)
    bpy.types.WindowManager.rhythmscape = bpy.props.PointerProperty(type=Settings)

def unregister():
    global _thumbs
    if _thumbs is not None:
        bpy.utils.previews.remove(_thumbs)
        _thumbs=None
    del bpy.types.WindowManager.rhythmscape
    for cls in reversed(classes): bpy.utils.unregister_class(cls)

