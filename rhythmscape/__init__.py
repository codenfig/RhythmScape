bl_info = {"name":"RhythmScape • MP3 to Music Video", "author":"scene_video",
           "version":(1,1,192), "blender":(4,3,0), "category":"Animation",
           "location":"3D View > Sidebar > RhythmScape"}
import bpy, os, uuid, shutil
import textwrap
from . import delivery, studio, progress, direct
from bpy.props import FloatVectorProperty, StringProperty, IntProperty, BoolProperty, EnumProperty
from . import stage, worlds


from .pulse import analyse
import bpy.utils.previews
_thumbs=None

BUNDLED = os.path.isfile(worlds.image_path("CRATER"))

LOCATION_ITEMS = [
        ('MANUAL','Manual / Kwa fremu',''),('Rain','Rain / Mvua',''),('Journey','Journey / Safari',''),
        ('Love','Love / Upendo',''),('Faith','Faith / Imani',''),('Dawn','Dawn / Alfajiri',''),
        ('Hope','Hope / Tumaini',''),('Play','Play / Michezo',''),('Unity','Unity / Umoja',''),
        ('Party','Party / Sherehe',''),('Heartbreak','Heartbreak / Maumivu ya moyo',''),
        ('Verse','Verse / Ubeti',''),('Instrumental','Instrumental / Ala','')]


def draw_ranges(layout, spans, sw, current=None):
    frames = sum(stop-start for start,stop in spans)
    layout.label(text=(f"Fremu {frames} · Sekunde {frames/30:.2f}" if sw else
                       f"{frames} frames · {frames/30:.2f} seconds"))
    first = 0
    if current is not None and len(spans)>4:
        focus = next((i for i,(_,stop) in enumerate(spans) if current<stop),len(spans)-1)
        first = min(max(0,focus-1),len(spans)-4)
    if len(spans)>4:
        layout.label(text=(f"Vipindi {first+1}–{first+4} kati ya {len(spans)}" if sw else
                           f"Ranges {first+1}–{first+4} of {len(spans)}"))
    for start,stop in spans[first:first+4]:
        active = current is not None and start<=current<stop
        layout.label(text=("Fremu " if sw else "Frames ")+f"{start}–{stop-1}",
                     icon='PLAY' if active else 'NONE')


def draw_transition(layout, scene, spans, sw):
    from .locations import transition_bounds, concert_strip
    frame, first, last = transition_bounds(scene, spans, sw)
    concert = concert_strip(scene,sw).frame_final_start
    if first < concert:
        layout.label(text=(f"Utangulizi {first}–{concert-1} · Onyesho {concert}" if sw else
                           f"Intro {first}–{concert-1} · Concert starts {concert}"),icon='INFO')
    for index,(start,stop) in enumerate(spans,1):
        if frame in (start,stop):
            action = (("Rudi" if sw else "Return") if frame==stop else
                      ("Badili" if sw else "Switch"))
            preview = "Hakiki" if sw else "Preview"
            layout.label(text=f"{action} {frame} · {index}/{len(spans)} · {preview} {first}–{last}")
            break


def draw_location_timing(layout, scene, opts, sw):
    from .locations import theme_schedule
    try:
        choices = theme_schedule(scene, sw)
    except ValueError as exc:
        layout.label(text=str(exc), icon='ERROR')
        choices = {}
    layout.label(text="Badili kwa" if sw else "Switch by")
    for key, label, _ in LOCATION_ITEMS:
        if key != 'MANUAL' and key not in choices:
            continue
        text = label.split(' / ')[int(sw)]
        if key in choices:
            count, _ = choices[key]
            text += f"  ({count})"
        layout.prop_enum(opts, "location_theme", key, text=text)
    if opts.location_theme == 'MANUAL':
        return True
    if opts.location_theme not in choices:
        layout.label(text="Chagua muda mwingine" if sw else "Choose another timing option", icon='INFO')
        return False
    count, spans = choices[opts.location_theme]
    first = spans[0][0]
    layout.label(text=(f"Vipande {count} · Fremu ya kwanza {first}" if sw else
                       f"Shots {count} · First frame {first}"))
    draw_ranges(layout,spans,sw,scene.frame_current)
    draw_transition(layout,scene,spans,sw)
    if len(spans)>1:
        row=layout.row(align=True)
        row.operator(JumpLocation.bl_idname,text="Iliyopita" if sw else "Previous range",icon="PREV_KEYFRAME").previous=True
        row.operator(JumpLocation.bl_idname,text="Inayofuata" if sw else "Next range",icon="NEXT_KEYFRAME").previous=False
    return True


class Settings(bpy.types.PropertyGroup):
    destination: StringProperty(name="Second concert")
    location_theme: EnumProperty(name="Location timing",default='MANUAL',items=LOCATION_ITEMS)
    cut_frame: IntProperty(name="Switch at frame", min=1, default=91)
    return_frame: IntProperty(name="Return frame", min=0, default=0)
    mode: EnumProperty(name="Video mode",items=[('LIVE','Performance','Use dance and audio settings'),('STORY','AI Story','Timed lyrics or local Whisper, then rule-based direction')])
    script_file: StringProperty(name="Story lyrics (.lrc)",subtype='FILE_PATH')
    language: EnumProperty(name="Whisper language",items=[('auto','Automatic',''),('en','English',''),('sw','Swahili','')])
    auto_scene: BoolProperty(name="Auto template, lead and VFX",default=True)
    dynamics: bpy.props.FloatProperty(name="Body, hair and clothing",default=1,min=0,max=1.35,description="Spring response baked at generation. Zero restores the original choreography")
    wind: bpy.props.FloatProperty(name="Wind strength",default=1,min=0,max=1.5,description="Trees, grass, flowers and clothing")
    circle: BoolProperty(name="Circular stage",default=False)
    spotlight: BoolProperty(name="Performer close-ups",default=True)
    music_open: BoolProperty(name="Voice and tempo",default=False)
    cast_open: BoolProperty(name="Dance and effects",default=False)
    scene_open: BoolProperty(name="Background and intro",default=False)
    render_open: BoolProperty(name="Render options",default=False)
    world: EnumProperty(name="Video template",items=worlds.ITEMS,default="CRATER" if BUNDLED else "CLASSIC")
    backdrop: StringProperty(name="Your landscape",subtype='FILE_PATH')
    singing: EnumProperty(name="Lip sync",items=[('LEAD','Lead singer','Front performer'),('GROUP','All dancers','Group vocals'),('OFF','Off','Instrumental')])
    vocals: StringProperty(name="Vocal guide",subtype='FILE_PATH')
    lyrics: StringProperty(name="LRC or mouth JSON",subtype='FILE_PATH')
    song: StringProperty(name="Music",subtype='FILE_PATH')
    intro: StringProperty(name="Optional intro",subtype='FILE_PATH')
    fit_intro: BoolProperty(name="Show entire intro", default=False)
    seconds: IntProperty(name="Intro seconds",default=6,min=1,max=60)
    automatic: BoolProperty(name="Detect tempo",default=True)
    style: EnumProperty(name="Dance",items=[('AUTO','Follow music',''),('GROOVE','Groove',''),('SHUFFLE','Shuffle',''),('SWAY','Gentle sway',''),('STEP','Side steps',''),('BOUNCE','Bounce',''),('WAVE','Wave and cheer',''),('CLAP','Clap along',''),('REPLY','Call and response','')])
    bpm: IntProperty(name="BPM",default=110,min=60,max=200)
    ui_language: EnumProperty(name="Interface / Lugha",items=[('EN','English',''),('SW','Kiswahili','')])
    rigify: BoolProperty(name="Rigify controls",default=False,description="Requires enabled Rigify. Generate shared raw-copy bones with finger and toe channels")
    custom_colors: BoolProperty(name="Custom outfit colors")
    fabric_color: FloatVectorProperty(name="Fabric",subtype='COLOR',size=3,min=0,max=1,default=(.23,.04,.62))
    trim_color: FloatVectorProperty(name="Trim",subtype='COLOR',size=3,min=0,max=1,default=(1,.52,.04))
    outfit: EnumProperty(name="Lead outfit",items=[('DEFAULT','Original',''),('TRAIL','Trail hoodie / Hoodie',''),('GALA','Sunset skirt / Sketi',''),('SPORT','Ocean jacket / Jaketi','')])
    character: EnumProperty(name="Lead character",items=[
        ('MIRA','Mira • Sunburst','Copper twin buns and gold flower pins'),
        ('FINN','Finn • Tide','Tousled midnight hair and turquoise headphones'),
        ('LUMI','Lumi • Orchid','Golden ponytail and a violet jacket'),
        ('CLASSIC','Original lead','Blue varsity look')])
    companion: BoolProperty(name="Pip • songbird",default=True)
    crowd: IntProperty(name="Spectators",default=13,min=0,max=13)
    vfx: EnumProperty(name="VFX",items=[
        ('SHOW','Full show','Festival bursts, fireflies and light trails'),
        ('DUSK','Fireflies','Warm drifting lights'),
        ('NEON','Light trails','Three-color light sweeps'),
        ('FESTIVAL','Festival','Original sparks, confetti and powder')])
    glow: bpy.props.FloatProperty(name="Light intensity",default=1,min=0,max=2)
    effects: BoolProperty(name="Beat VFX",default=True)
    aspect: EnumProperty(name="Canvas",items=[('WIDE','Landscape 16:9','YouTube'),('TALL','Portrait 9:16','Reels and Shorts'),('SQUARE','Square 1:1','Social feed')])
    size: EnumProperty(name="Resolution",items=[(str(h),str(h)+'p','') for h in (360,720,1080,1440,2160)],default="720")
    budget: EnumProperty(name="Render profile",default="CUSTOM",items=[
        ("CUSTOM","Custom","Keep selected samples and crowd"),
        ("AUTO","Automatic","Use Light on macOS x86_64, including Rosetta"),
        ("LIGHT","Light","Limit EEVEE to 4 samples and 4 spectators without changing resolution")])
    samples: EnumProperty(name="EEVEE samples",items=[(str(i),str(i),'') for i in (1,4,16,64)],default='4')
    output: StringProperty(name="MP4",subtype='FILE_PATH',default=os.path.expanduser("~/RhythmScape.mp4"))
    result: StringProperty()
    last_export_stamp: StringProperty(options={'SKIP_SAVE','HIDDEN'})
    last_export: StringProperty(options={'SKIP_SAVE','HIDDEN'})
    last_preview_stamp: StringProperty(options={'SKIP_SAVE','HIDDEN'})
    last_preview: StringProperty(options={'SKIP_SAVE','HIDDEN'})


def strips(editor):
    return editor.strips if hasattr(editor,'strips') else editor.sequences


def intro_path(opts):
    if not opts.intro:
        return None
    intro = os.path.abspath(bpy.path.abspath(opts.intro))
    if not os.path.isfile(intro) or opts.size!='720' or opts.aspect!='WIDE':
        raise ValueError('Chagua video ya utangulizi na mpangilio wa mlalo wa 720p.' if opts.ui_language=='SW'
                         else 'Use an existing intro clip and landscape 720p. Clear intro for higher resolutions.')
    return intro


def add_intro(seq, intro, opts, end):
    if not intro:
        return 0
    sw = opts.ui_language=='SW'
    clip = seq.new_movie("Opening flight",intro,2,1)
    if abs(clip.fps-30)>.01:
        raise ValueError('Chagua utangulizi wa fremu 30 kwa sekunde.' if sw else 'Choose a 30 fps intro')
    offset = min(clip.frame_duration,opts.seconds*30)
    if end-offset<300:
        raise ValueError('Acha angalau sekunde 10 baada ya utangulizi.' if sw else 'Leave 10 seconds for the festival')
    clip.frame_final_duration = offset
    resize = min if getattr(opts, "fit_intro", False) else max
    clip.transform.scale_x = clip.transform.scale_y = resize(
        1280/clip.elements[0].orig_width,720/clip.elements[0].orig_height)
    return offset


def analyze_intro(opts,end):
    intro = intro_path(opts)
    if not intro:
        return 0
    probe = bpy.data.scenes.new('RhythmScape intro check')
    try:
        probe.render.fps = 30
        probe.render.fps_base = 1
        return add_intro(strips(probe.sequence_editor_create()),intro,opts,end)
    finally:
        bpy.data.scenes.remove(probe)


def performance(opts,path,end,offset,active,energy,*,analyzing=False):
    sw = opts.ui_language=='SW'
    track = story = None
    guide = opts.lyrics or (opts.script_file if opts.mode=='STORY' else '')
    # The mix was already decoded by tempo analysis. Only decode again
    # during Analyze when a separate guide needs validation.
    if opts.singing!='OFF' and (not analyzing or guide or opts.vocals):
        from .singing import cues
        def local_file(value):
            name=os.path.abspath(bpy.path.abspath(value))
            if not os.path.isfile(name):
                raise ValueError(('Faili haipo: ' if sw else 'Missing file: ')+name)
            return name
        track=cues(local_file(opts.vocals) if opts.vocals else path,
                   local_file(guide) if guide else None,end,offset,sw=sw)
    if opts.mode=='STORY':
        from . import director
        story=director.plan(director.source(opts,path),offset,end-offset,
                            [f for f,a in active],energy[offset:],sw=sw)
    return track,story


def quiet_guide(opts,track,offset):
    if offset and track is not None and not any(max(abs(j),abs(l))>=.09 for j,l in zip(*track)):
        return ('Hakuna mwendo dhahiri wa mdomo baada ya utangulizi.' if opts.ui_language=='SW'
                else 'No clear mouth movement after the intro.')
    return ''


def generate(ctx, opts, path, end, bpm, grid,energy,bass,accents):
    if opts.rigify and not hasattr(bpy.types.PoseBone, "rigify_type"):
        raise ValueError("Enable Rigify in Blender Preferences or turn off Rigify controls.")
    intro = intro_path(opts)
    output = str(delivery.output_path(None, opts.output, sw=opts.ui_language=='SW'))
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
        offset = add_intro(seq, intro, opts, end)
        ctx.window.scene = concert
        active=[(f-offset,a) for f,a in zip(grid,accents) if offset<f<=end]
        concert["rs_wind"]=opts.wind
        concert["rs_dynamics"]=opts.dynamics
        concert["rs_shape"] = opts.aspect
        if image: concert["rs_image"] = image
        singing_track, story = performance(opts,path,end,offset,active,energy)
        notice=quiet_guide(opts,singing_track,offset)
        if notice:
            master['rs_guide_notice']=notice
        world,actor,fx=opts.world,opts.character,opts.vfx
        if story:
            import json
            from . import director
            if opts.auto_scene and story['theme'] in director.THEMES:
                world,_,fx,actor,_=director.THEMES[story['theme']]
                if image:world=opts.world
            master['storyboard']=json.dumps(story)
            master['direction']=story['theme']+' / '+world+' / '+actor
        concert['rs_rigify']=opts.rigify
        concert['rs_outfit']=opts.outfit
        if getattr(opts, 'custom_colors', False):
            concert['rs_fabric'] = tuple(opts.fabric_color)
            concert['rs_trim'] = tuple(opts.trim_color)
        samples,crowd=studio.budget(opts)
        stage.build(concert,[f for f,a in active],end-offset,crowd,opts.effects,
                    energy[offset:],bass[offset:],[a for f,a in active],opts.style,world,opts.spotlight,opts.circle,opts.singing,singing_track,actor,opts.companion,fx,opts.glow,story)
        for scene in (concert,master):
            r = scene.render
            r.engine = 'BLENDER_EEVEE_NEXT'
            r.resolution_x,r.resolution_y = dimensions(opts)
            r.resolution_percentage = 100
            scene.eevee.taa_render_samples = samples
        master["rs_id"] = str(uuid.uuid4())
        master["rs_output"] = opts.output if opts.output.startswith("//") else output
        master["rs_end"] = end
        if opts.aspect!='WIDE':
            concert.camera.data.sensor_fit='VERTICAL'
            concert.camera.data.sensor_height=23 if opts.aspect=="SQUARE" else 25
        master.view_settings.view_transform = 'Standard'
        music = seq.new_sound("Original music",path,1,1)
        music.sound.pack()
        from .locations import sync_key
        concert['rs_sync'] = sync_key(music.sound.packed_file.data, offset, grid)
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
        r.filepath = master["rs_output"]
        ctx.window.scene = master
        master.frame_set(1)
        master.use_fake_user = True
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
    message = progress.wait_message(opts.ui_language == 'SW')
    if message:
        operator.report({'WARNING'}, message)
        return {'CANCELLED'}
    try:
        path=os.path.abspath(bpy.path.abspath(opts.song))
        if not os.path.isfile(path):
            raise ValueError("Select an audio file first")
        if action!='ANALYZE':
            delivery.validate_output(delivery.output_path(None, opts.output, sw=opts.ui_language=='SW'), sw=opts.ui_language=='SW')
        data=analyse(path,0 if opts.automatic else opts.bpm)
        end,bpm,grid=data[:3]
        stats=f"{bpm:.1f} BPM • {end} frames • {len(grid)} beats"
        if action=='ANALYZE':
            sw=opts.ui_language=='SW'
            offset=analyze_intro(opts,end)
            active=[(f-offset,a) for f,a in zip(grid,data[5]) if offset<f<=end]
            track,plan=performance(opts,path,end,offset,active,data[3],analyzing=True)
            notice=quiet_guide(opts,track,offset)
            opts.result=(f'Uchambuzi • {bpm:.1f} BPM • fremu {end} • midundo {len(grid)}'
                         if sw else 'Analysis only • '+stats)
            if offset:
                opts.result+=(' • Fremu ya kwanza ya onyesho ' if sw else ' • Concert starts at frame ')+str(offset+1)
            if plan:
                opts.result+=' • '+' → '.join(k for f,k,label in plan['sections'][:8])
        else:
            master=generate(ctx,opts,path,*data)
            notice=master.get('rs_guide_notice','')
            opts.result=master.get("direction","Mradi umeundwa" if opts.ui_language=="SW" else "Project built")+(" • MP4 bado haijaundwa" if opts.ui_language=="SW" else " • no MP4 yet")
            if action=='EXPORT':
                direct.start(master,opts)
        if notice:
            opts.result=notice+' • '+opts.result
        operator.report({'WARNING'} if notice else {'INFO'},opts.result)
        return {'FINISHED'}
    except Exception as exc:
        import traceback
        traceback.print_exc()
        opts.result=("Hitilafu • " if opts.ui_language=="SW" else "Error • ")+str(exc)
        operator.report({'ERROR'},str(exc))
        return {'CANCELLED'}


class Analyze(progress.RequiresIdle, bpy.types.Operator):
    bl_idname="rhythmscape.analyze"
    bl_label="Analyze music only"
    def execute(self,ctx):
        return run_build(self,ctx,'ANALYZE')


class Export(progress.RequiresIdle, bpy.types.Operator):
    bl_idname="rhythmscape.export_video"
    bl_label="Create MP4"
    bl_description="Build a new project and start rendering to the selected MP4 file"
    def execute(self,ctx):
        return run_build(self,ctx,'EXPORT')


class Build(progress.RequiresIdle, bpy.types.Operator):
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
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                if area.type=='VIEW_3D':
                    area.tag_redraw()
        self.report({'INFO'},'Selected '+dict((k,n) for k,n,_ in worlds.ITEMS)[o.world])
        return {'FINISHED'}


class JumpLocation(progress.RequiresIdle, bpy.types.Operator):
    """Move to a matching range start, wrapping at either end"""
    bl_idname = "rhythmscape.jump_location"
    bl_label = "Jump to location range"
    previous: BoolProperty(default=False, options={'SKIP_SAVE'})

    def execute(self, ctx):
        from .locations import theme_schedule
        opts = ctx.window_manager.rhythmscape
        sw = opts.ui_language == 'SW'
        scene = ctx.scene
        try:
            _, spans = theme_schedule(scene, sw)[opts.location_theme]
        except (ValueError, KeyError):
            self.report({'WARNING'}, 'Chagua mada inayopatikana.' if sw else 'Select an available Story theme.')
            return {'CANCELLED'}
        frame = scene.frame_current
        if self.previous:
            target = next((a for a,_ in reversed(spans) if a<frame), spans[-1][0])
        else:
            target = next((a for a,_ in spans if a>frame), spans[0][0])
        scene.frame_set(target)
        return {'FINISHED'}


class ChangeLocation(progress.RequiresIdle, bpy.types.Operator):
    bl_idname = "rhythmscape.change_location"
    bl_label = "Create location edit"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, ctx):
        from .locations import selected_edit
        o = ctx.window_manager.rhythmscape
        try:
            ctx.window.scene = selected_edit(ctx.scene, o, o.ui_language == 'SW')
        except (ValueError, RuntimeError, KeyError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class Panel(bpy.types.Panel):
    bl_idname = "RHYTHMSCAPE_PT_music"
    bl_label = "RhythmScape Studio " + ".".join(map(str, bl_info["version"]))
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'RhythmScape'
    def draw(self,ctx):
        ui = self.layout
        o = ctx.window_manager.rhythmscape
        ui.use_property_decorate=False
        ui.prop(o,'ui_language',expand=True)
        from .labels import fields,buttons
        sw=o.ui_language=='SW'
        def tr(label):
            return buttons.get(label,label) if sw else label
        def field(layout,key,**kwargs):
            if sw and key in fields:
                kwargs['text']=fields[key]
            layout.prop(o,key,**kwargs)
        field(ui,'song',text=tr('Song'))
        field(ui,'mode')
        if o.mode=='STORY':
            field(ui,'script_file')
            if not o.script_file and not o.lyrics.lower().endswith('.lrc'):
                ui.label(text=tr('Uses local Whisper small model'))
                field(ui,'language')
            field(ui,'auto_scene')
            if o.auto_scene:ui.label(text=tr('Selections below are fallbacks'))
        row=ui.row(align=True)
        field(row,'world',text=tr('Template'))
        row.operator_context='INVOKE_DEFAULT'
        row.operator(ChooseTemplate.bl_idname,text='',icon='VIEWZOOM')
        if o.world!='CLASSIC':
            if o.backdrop:
                field(ui,'backdrop',text=tr('Custom image'))
            elif not BUNDLED:
                field(ui,'backdrop',text=tr('Landscape'))
            elif _thumbs and o.world in _thumbs:
                row=ui.row()
                row.alignment='CENTER'
                row.template_icon(icon_value=_thumbs[o.world].icon_id,scale=4)
        field(ui,'character')
        field(ui,'outfit')
        field(ui,'custom_colors',text='Chagua rangi za mavazi' if sw else 'Custom outfit colors')
        if o.custom_colors:
            row=ui.row()
            field(row,'fabric_color',text='Kitambaa' if sw else 'Fabric')
            field(row,'trim_color',text='Mapambo' if sw else 'Trim')
        field(ui,'companion')
        field(ui,'output',text=tr('Save to'))
        field(ui,'size',text=tr('Resolution'))
        w,h=dimensions(o)
        ui.label(text=f"{w} × {h}  •  30 fps")
        if o.budget!="CUSTOM":
            if o.budget=="AUTO":
                ui.label(text=studio.profile_label(o,sw))
            samples,crowd=studio.budget(o)
            ui.label(text=f"Sampuli {samples} • watazamaji {crowd}" if sw else f"{samples} samples • {crowd} spectators")
        if o.intro and (o.aspect!='WIDE' or o.size!='720'):
            ui.label(text=tr('Intro needs landscape 720p'),icon='ERROR')
        row=ui.row()
        row.scale_y=1.5
        row.operator(Export.bl_idname,text=tr(Export.bl_label),icon='RENDER_ANIMATION')
        verification=direct.summary(ctx.scene,sw)
        if verification:
            ui.label(text='Inathibitisha MP4' if sw else 'Verifying MP4')
            ui.progress(factor=verification[0],text=verification[1])
            ui.label(text=verification[2])
        elif direct.busy():
            for line in textwrap.wrap(progress.wait_message(sw),width=max(18,int(ctx.region.width/8))):
                ui.label(text=line)
        elif o.result or o.last_preview or o.last_export:
            if o.last_export:
                box = ui.box()
                if getattr(o, "last_export_stamp", ""):
                    box.label(text="MP4 ya mwisho iliyothibitishwa" if sw else "Last verified MP4", icon="FILE_MOVIE")
                else:
                    box.label(text="MP4 ya mwisho • Hakiki faili" if sw else "Last MP4 • Check file", icon="ERROR")
                box.label(text=os.path.basename(o.last_export))
                box.operator(studio.PreviewFolder.bl_idname, text="Fungua folda ya MP4" if sw else
                             "Open MP4 folder", icon='FILE_FOLDER').exported=True
                box.operator(studio.CopyPreviewPath.bl_idname, text="Nakili njia ya MP4" if sw else
                             "Copy MP4 path", icon='COPYDOWN').exported=True
            if o.last_preview:
                ui.operator(studio.PreviewFolder.bl_idname, text="Fungua folda ya hakiki ya mwisho" if sw else
                            "Open last preview folder", icon='FILE_FOLDER')
                ui.operator(studio.CopyPreviewPath.bl_idname, text="Nakili njia ya hakiki" if sw else
                            "Copy preview path", icon='COPYDOWN')
            for paragraph in o.result.splitlines():
                for line in textwrap.wrap(paragraph,width=max(18,int(ctx.region.width/8))):
                    ui.label(text=line)
        recovery = direct.retained(ctx.scene)
        if recovery and not direct.busy():
            box = ui.box()
            count = sum(1 for _ in direct.recoveries(recovery))
            if count > 1:
                box.label(text=(f"Video {count} · Mpya kwanza" if sw else
                                f"{count} renders · Newest first"),icon='INFO')
            box.label(text=recovery['out'].name, icon='FILE_MOVIE')
            if recovery.get('incomplete'):
                for line in textwrap.wrap(direct.render_warning(sw),width=max(18,int(ctx.region.width/8))):
                    box.label(text=line, icon='ERROR')
                box.label(text='Faili itabaki kwenye diski.' if sw else 'The file stays on disk.')
            else:
                if ctx.scene.get('rs_output') and delivery.output_path(ctx.scene) != recovery['out']:
                    box.label(text='Jaribio litatumia folda ya awali' if sw else 'Retry uses the original folder',icon='ERROR')
                    for line in textwrap.wrap(str(recovery['out'].parent),width=max(18,int(ctx.region.width/8))):
                        box.label(text=line)
                if os.path.lexists(recovery['out']):
                    box.label(text='Faili ipo. Hifadhi nakala yenye nambari.' if sw else 'File exists. Save a numbered copy.',icon='INFO')
                else:
                    box.operator(direct.Retry.bl_idname, text='Kagua MP4 tena bila kuunda upya' if sw
                                 else direct.Retry.bl_label, icon='FILE_REFRESH').numbered = False
                box.operator(direct.Retry.bl_idname, text='Kagua na uhifadhi nakala yenye nambari' if sw
                             else 'Recheck and save numbered copy', icon='DUPLICATE').numbered = True
            box.operator(direct.ForgetRecovery.bl_idname, icon='X',
                         text=direct.dismiss_label(recovery, sw))
        ui.separator()

        def expand(key):
            opened=getattr(o,key)
            field(ui,key,emboss=False,icon='TRIA_DOWN' if opened else 'TRIA_RIGHT')
            return opened

        if expand('music_open'):
            box=ui.box()
            field(box,'singing')
            if o.singing!='OFF':
                field(box,'vocals')
                field(box,'lyrics')
            field(box,'automatic')
            if not o.automatic:field(box,'bpm')
            box.operator(Analyze.bl_idname,text=tr(Analyze.bl_label),icon='SOUND')
        if expand('cast_open'):
            box=ui.box()
            for key in ('style','crowd','rigify','effects','circle','spotlight','dynamics','wind'):
                field(box,key)
                if key=='effects' and o.effects:
                    field(box,'vfx')
                    if o.vfx!='FESTIVAL':field(box,'glow')
        if expand('scene_open'):
            box=ui.box()
            if o.world!='CLASSIC' and BUNDLED and not o.backdrop:
                field(box,'backdrop',text=tr('Custom image'))
            field(box,'intro')
            if o.intro:
                field(box,"seconds")
                field(box,"fit_intro")
        if expand('render_open'):
            box=ui.box()
            field(box,'aspect')
            field(box,"budget")
            field(box,'samples')
            box.operator(studio.CheckSetup.bl_idname,text=tr(studio.CheckSetup.bl_label),icon="INFO")
            box.operator(studio.ExportSetup.bl_idname,text="Hifadhi ripoti ya mfumo" if sw else "Save setup report",icon="EXPORT")
            box.operator(Build.bl_idname,text=tr('Build project only'),icon='ARMATURE_DATA')
        if 'rs_id' in ctx.scene:
            s=ctx.scene
            box=ui.box()
            if not s.library:
                box.prop(s, "use_fake_user", text="Hifadhi hata lisipotumika" if sw else "Keep scene when unused", toggle=True)
            if s.sequence_editor and sum(x.type == 'SCENE' for x in strips(s.sequence_editor)) == 1:
                loc = ui.box()
                loc.label(text="Badili mandhari" if sw else "Change location")
                loc.prop_search(o, "destination", bpy.data, "scenes", text="Onyesho la pili" if sw else "Second concert")
                ready = 'storyboard' not in s or draw_location_timing(loc,s,o,sw)
                if 'storyboard' not in s or o.location_theme == 'MANUAL':
                    field(loc, "cut_frame", text="Fremu ya kubadili" if sw else "Switch at frame")
                    field(loc, "return_frame", text="Rudi (0 = usirudi)" if sw else "Return (0 = stay)")
                    from .locations import concert_strip, manual_range
                    try:
                        span = manual_range(concert_strip(s,sw),o.cut_frame,o.return_frame,sw)
                        draw_ranges(loc,[span],sw)
                        draw_transition(loc,s,[span],sw)
                    except ValueError as exc:
                        loc.label(text=str(exc),icon='INFO')
                        ready=False
                if ready:
                    loc.operator(studio.Preview.bl_idname, text="Hakiki badiliko la karibu" if sw else "Preview nearest switch", icon='PREVIEW_RANGE').location_switch=True
                    loc.operator(ChangeLocation.bl_idname, text="Unda toleo jipya" if sw else "Create location edit")
            box.operator(studio.NextCue.bl_idname,text="Kitendo au mandhari iliyopita" if sw else "Previous action or location",icon="PREV_KEYFRAME").previous=True
            box.operator(studio.NextCue.bl_idname,text="Kitendo au mandhari inayofuata" if sw else "Next action or location",icon="NEXT_KEYFRAME")
            box.operator(studio.Preview.bl_idname,text=tr(studio.Preview.bl_label),icon="RENDER_ANIMATION")
            box.operator(studio.Preview.bl_idname,text="Onyesha kabla na baada" if sw else "Preview before and after",icon="PREVIEW_RANGE").around=True
            box.label(text=tr('Resume saved frames'),icon='FILE_MOVIE')
            box.label(text=os.path.basename(s['rs_output']))
            if delivery.shared_destination(s):
                box.label(text="MP4 inatumiwa na mandhari nyingine" if sw else "Another scene shares this MP4",icon='ERROR')
                if not recovery:
                    box.operator(delivery.Delivery.bl_idname,text="Tenga MP4 na hifadhi ya fremu" if sw else "Separate MP4 and frame cache",icon='DUPLICATE').separate=True
            box.label(text=f"{s.render.resolution_x} × {s.render.resolution_y} • {s.frame_end} frames")
            try:
                free=shutil.disk_usage(delivery.output_path(s).parent).free/2**30
                raw=s.render.resolution_x*s.render.resolution_y*3*s.frame_end/2**30
                estimate=progress.remaining_bytes(s)
                available=f"{free:.2f} GiB " + ("wazi" if sw else "free")
                if estimate is None:
                    box.label(text=available+f" • {raw:.1f} GiB RGB",icon='INFO')
                else:
                    need=estimate/2**30
                    label="PNG zilizobaki" if sw else "PNG left"
                    box.label(text=available+f" • {label} ~{need:.2f} GiB",icon='INFO')
                    if free<need:
                        box.label(text="Ongeza nafasi kisha endelea" if sw else "Free space and resume",icon='ERROR')
            except OSError:
                box.label(text=tr('Check output drive'),icon='ERROR')
            box.label(text=tr('Save .blend before rendering'))
            previous=progress.previous_folder(s)
            if previous:
                box.label(text='Folda ya fremu imebadilika' if sw else 'Frame folder changed',icon='ERROR')
                box.label(text='Fremu za awali' if sw else 'Previous frames')
                for line in textwrap.wrap(str(previous),width=max(18,int(ctx.region.width/8))):
                    box.label(text=line)
            info=progress.summary(s,sw)
            if info:
                box.progress(factor=info[0],text=info[1])
                for line in textwrap.wrap(info[2],width=max(18,int(ctx.region.width/8))):
                    box.label(text=line)
            box.operator(delivery.Delivery.bl_idname,text=tr(delivery.Delivery.bl_label),icon='RENDER_ANIMATION')
            box.operator(delivery.Delivery.bl_idname,text=tr('Assemble MP4'),icon='FILE_MOVIE').finish=True
            if os.path.lexists(delivery.output_path(s)) or delivery.shared_destination(s):
                box.operator(delivery.Delivery.bl_idname,
                    text='Endelea na fremu za nakala' if sw else 'Resume frames for copy',
                    icon='RENDER_ANIMATION').numbered = True
                copy = box.operator(delivery.Delivery.bl_idname,
                    text='Unganisha nakala ya MP4' if sw else 'Assemble MP4 copy', icon='DUPLICATE')
                copy.finish = True
                copy.numbered = True
            if recovery:
                box.label(text=direct.cache_warning(recovery, sw),icon='INFO')
            else:
                box.operator(delivery.Delivery.bl_idname,text=tr('New cache after edits')).fresh=True


classes = (Settings,direct.Retry,direct.ForgetRecovery,JumpLocation,ChangeLocation,ChooseTemplate,Analyze,Export,Build,delivery.Delivery,studio.CheckSetup,studio.ExportSetup,studio.NextCue,studio.PreviewFolder,studio.CopyPreviewPath,studio.Preview,Panel)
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
    bpy.app.handlers.load_post.append(studio.clear_preview_history)
    progress.install(True)
    direct.install(True)

def unregister():
    if studio.clear_preview_history in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(studio.clear_preview_history)
    direct.install(False)
    progress.install(False)
    global _thumbs
    if _thumbs is not None:
        bpy.utils.previews.remove(_thumbs)
        _thumbs=None
    del bpy.types.WindowManager.rhythmscape
    for cls in reversed(classes): bpy.utils.unregister_class(cls)
