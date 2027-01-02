# RhythmScape Studio 1.1.196 Commercial Beta

If a strip driver input is missing, open the Drivers Editor and check the named variable. Restore its target property or set a fallback value. Choose New cache after changing input values. This check covers Single Property variables on active Sequencer strips.

Kigezo cha kiendeshi kikikosa sifa inayohitajika, fungua Drivers Editor na ukague kigezo kilichotajwa. Rejesha sifa hiyo au weka thamani mbadala. Chagua New cache baada ya kubadili thamani. Ukaguzi huu unahusu vigezo vya Single Property kwenye vipande vinavyotumika katika Sequencer.

New caches detect image position, rotation, crop, flip and opacity changes. Choose New cache after editing an older project if its frames predate these checks.

Hifadhi mpya hutambua mabadiliko ya nafasi, mzunguko, mipaka, uelekeo na uwazi wa picha. Chagua New cache ukihariri mradi wenye fremu zilizohifadhiwa kabla ya ukaguzi huu.

New frame caches detect replacement images and reversed image sequences. Restore the original files and playback direction to resume, or choose New cache for intentional changes. Older caches cannot verify image contents.

Hifadhi mpya hutambua picha zilizobadilishwa na mfululizo wa picha unaochezwa kinyume. Rejesha faili na mwelekeo wa awali ili kuendelea, au chagua New cache kwa mabadiliko ya makusudi. Hifadhi za zamani haziwezi kuthibitisha maudhui ya picha.

Blender checks each required Sequencer image before rendering. If it cannot read an image, restore or relink the file shown for that frame. Choose New cache after replacing an image. Long image sequences can take time to check.

Blender hukagua kila picha inayohitajika kwenye Sequencer kabla ya kutengeneza video. Ikiwa picha haisomeki, rejesha faili lililoonyeshwa kwa fremu hiyo au uunganishe tena. Chagua New cache baada ya kubadilisha picha. Kukagua mfululizo mrefu wa picha kunaweza kuchukua muda.

New caches check movie and group transforms and crops, including keyframes, curve modifiers, driver expressions, driver bindings and NLA control curves. Choose New cache after changing values behind driver targets or editing projects with older caches.

Hifadhi mpya hukagua nafasi, ukubwa na mipaka ya picha za video na vikundi, pamoja na fremu muhimu, virekebishaji vya mikunjo, fomula na malengo ya viendeshi na mikunjo ya udhibiti wa NLA. Chagua New cache baada ya kubadili thamani zinazotumiwa na viendeshi au kuhariri mradi wenye hifadhi ya zamani.

When moving a project, keep movie files in the same positions relative to the saved Blender file.

Unapohamisha mradi, dumisha mpangilio wa folda za video kulingana na faili la Blender.

If footage disconnects during verification, reconnect the drive and retry. An identical copy can be relinked.

Hifadhi ikikatika wakati wa ukaguzi, iunganishe tena kisha ujaribu tena. Unaweza kuunganisha nakala inayofanana kabisa.

Performance is the original audio-driven workflow. To direct a song from its words, select AI Story. Provide a UTF-8 .lrc file with one timestamp per line, measured from the start of the song. For example

    [00:00.00]Early in the morning
    [00:06.00]We crossed the bridge
    [00:12.00]We danced in the rain
    [00:18.00]Pamoja na rafiki

If Story lyrics is blank, the director uses an LRC from Voice and tempo or runs the optional OpenAI Whisper command locally. Install the whisper CLI separately and make it accessible to Blender. The multilingual small model may download on first use. An isolated vocal guide with the same timing can improve recognition. Choose English or Swahili for Whisper if auto detection struggles. Transcription may take several minutes and Blender may appear busy. No audio is sent to a transcription service.

Use Voice and tempo → Analyze music only for a full-song preview of up to eight cues. Build editable project to inspect the timeline markers. Intro footage is excluded from the generated performance. The dominant theme selects one environment, lead and VFX preset for continuity. Turn off Auto template, lead and VFX to choose your own. Custom images take precedence. Keep Dance set to Follow music for contextual gestures. Beat VFX controls rain as well as particle effects.

Direction uses English and Swahili keywords, repeated lines, timestamp gaps and music energy. Themes include dawn, journey, love, faith, hope, unity, rain, heartbreak, play and party. Unknown phrases use the existing dance routine. Repeated lines are estimates of refrains. This is a staged performance with mood lighting and camera changes, not a literal reconstruction of every lyric. Check ambiguous words and timestamps. Lip sync can use a separate mouth JSON in Voice and tempo.

## Beat VFX

Open Dance and effects, enable Beat VFX and choose Full show, Fireflies, Light trails or Festival. Rebuild the scene to apply changes. Light intensity controls the new emissive lights. Trails sweep over four beats, with brightness driven by song energy and accents. Fireflies drift with the wind. Festival keeps the original bursts on strong musical highlights. For lighter rendering use Fireflies alone or disable Beat VFX.

## Choose a lead

Select Mira, Finn, Lumi or Original lead in the RhythmScape sidebar. Toggle Pip to add a flying songbird. Choose Auto for music-driven choreography. Build a new scene to change performers. Existing projects keep their previous cast.

Voice and tempo supports audio analysis, a matching isolated vocal guide, timed LRC lyrics or a Rhubarb JSON mouth cue file in LRC or mouth JSON. Use full-song timestamps in seconds, including any intro. JSON overrides audio analysis for the mouth. Shapes A–H and X map to jaw opening and lip rounding. Mixed audio and LRC alone only estimate vocal shapes.

Body, hair and clothing controls baked spring motion on the new lead's locks and clothing. Set it to zero to disable it. For faster EEVEE previews reduce spectators and render samples.

## Wildlife in 0.9.7

Choose Baobab Sunset, Ngorongoro Dawn or Deer Hollow and generate a new scene to see the revised wildlife. Previously generated scenes keep their original meshes. The animals use procedural coat patterns, articulated limbs and species-specific walk cycles.

In the 3D Viewport press N → RhythmScape → Video template. Choose a landscape from the Template dropdown or press F3 and search for RhythmScape: Choose Video Template. Clear Custom image to use the bundled image. Build a new project to apply changes.
## Quick start

Select Song → Template → Save to → Resolution, then click **Create MP4**. Choose a new .mp4 filename. The magnifying glass searches all 21 templates.

- Voice and tempo includes lip sync, lyrics, a vocal guide and manual BPM.
- Dance and effects includes choreography, spectators, lighting, wind and body motion.
- Background and intro lets you add a custom image or an opening video.
- Render options includes aspect ratio, samples and Build project only for resumable workflows.

## Full installer

Install only one edition. To replace a preset backdrop, choose Custom image and select a 16:9 JPG, PNG or WebP without visible animals. The new image is packed into the generated project. Its lighting, foreground and wildlife follow the preset. Clear the field to restore bundled artwork in Full. Use only assets authorized for your intended distribution.

Build a 30 fps music video in Blender. Analysis runs locally. The scenic backgrounds combine panoramic artwork with animated 3D foregrounds. Test framing in the intended aspect ratio before committing to a long render.

## First video

1. Install FFmpeg with libx264 and AAC support. Make ffmpeg available on PATH and restart Blender. On macOS the add-on also checks common Homebrew and MacPorts paths.
2. Disable and remove previous RhythmScape versions. Restart Blender and use Preferences → Add-ons → Install from Disk with the intact ZIP. Enable RhythmScape. Save your current project and switch to Object Mode.
3. In the 3D Viewport press N and open RhythmScape. Select an MP3 or WAV of at least 10 seconds. Analysis runs automatically. For a separate check open Voice and tempo → Analyze music only. If tempo is doubled or halved, turn off Detect tempo and enter 60–200 BPM.
4. Choose a template and performance. Try a 360 draft with one sample and zero extra spectators. Choose a new MP4 filename in a writable folder. Optional intros require landscape 720p and 30 fps. Intro sound is ignored. Keep the source clip available and allow at least ten seconds of music after the intro.
5. Render options → Build project only creates a master with the packed song and a separate Festival scene for the rigs. Save a new .blend. Generation can temporarily block Blender. Changes to the setup panel apply to the next build. Each build creates new scenes.
6. For direct export choose Create MP4 instead. This starts a fresh build. Direct exports cannot resume. Never rerun Blender's standard animation command over an existing movie.

## Long renders

From the generated master use the Resume saved frames panel. Save the .blend before starting. Render or resume frames writes RGB PNGs beside the MP4 in a unique folder. The disk estimate shows uncompressed RGB size. Leave additional room for the movie and temporary audio. Keep this folder and the original path intact.

Press Esc to interrupt rendering. Open the same saved master and choose Render or resume frames again. The add-on skips complete files and moves interrupted or wrong-size frames aside. It checks PNG signatures, dimensions and end markers. It cannot detect every form of corruption or scene change. After editing camera, animation or materials use New cache after edits and save again. Do not render two copies into one folder.

When frames are finished, choose Assemble MP4. This step blocks the UI while FFmpeg encodes H.264 and AAC at 48 kHz with a 320 kbps target. It uses the original packed song directly. For edited sound, fades or time changes use Blender's native movie export from a fresh master. If encoding is interrupted, move the partial MP4 before retrying. Check playback before manually deleting the cache.

## Canvas

Landscape is 16:9, portrait is 9:16 and square is 1:1. The resolution number sets the short edge. Portrait and square favor the center and may crop side performers. Use 1080 for a 1080 × 1920 vertical export. The original panoramic artwork has limited detail at UHD. For limited hardware start small. High sample counts and long songs may take hours.

The music tracker estimates local pulse, bass and intensity. Dance movement, alternating drum strokes, camera cuts, spins and color accents use that analysis. The add-on retains the original character designs, costumes and stage from scene_video. It does not interpret lyrics or copy choreography from a recording. Sparse, highly irregular or syncopated audio may need a manual tempo. FFmpeg decodes analysis audio locally. Blender packs the original sound and exports H.264/AAC at 30 fps.

## Video templates

Select a Video template before generation. Ngorongoro Dawn is the default. A thumbnail previews the source artwork. All twenty scenic templates use the supplied images on a curved distant backdrop, with animated 3D layers in front. Water-specific shaders animate selected parts of the bundled artwork. Buildings stay still. The selection applies to the concert for the duration of the track. An optional intro video plays before the concert. Choose Original Pop Festival for the original procedural environment. Generate again to switch settings. Existing projects are unaffected.

- Cottage Falls, Deer Hollow, Stone Cottage Stream, Trento Alpine Bridge and Forest Rapids add a dimensional cascade and moving spray.
- Emerald Lake, Golden Cliffs, Castle Shore, Blossom Harbor, White Cliffs, Turquoise Village and Mountain Fjord have travelling waves, ripples and moving sailboats.
- Alpine Meadow and Lavender Sunset have windblown flower beds. Lavender Sunset adds rows of lavender.
- Mini templates use lower-detail crops of the six-panel reference. The others use the individual 1672 × 941 images. The output size setting controls render dimensions, not the resolution of the distant artwork.
- The selected image is packed into the generated project. Install the ZIP via Blender so the image files are extracted alongside the scripts.
- Golden Valley Lookout, Apple Orchard Valley and Trento Golden Sunset include windborne petals. All six new valley stages include split rail fences.

## Tanzania series
Ngorongoro Dawn, Kilimanjaro Falls and Baobab Sunset feature the supplied artwork on a curved panorama, optional beat-lit stage edges, animated fireflies and original opening camera moves. Crater and savanna stages use animated grasses and umbrella trees. Falls adds moving tropical plants, foreground spray and stream ripples. The main waterfall has animated downward foam and water streaks. Clouds stay still. To change the view select a new template and generate a new scene.
Performer close-ups is on by default. It adds portrait framing, backlighting and depth of field. Turn it off before generating to use wider stage views and lower render overhead.

## Choreography and animals
Circular stage is off by default, including the rim lights. Enable it before generating if you want the decorated floor. Existing scenes are unchanged.

Follow music plans a performance every eight beats from the local tempo, bass, intensity and accents. The cast can pause, sway, step, bounce, clap, wave or alternate call-and-response gestures. The routine is stored on the Festival scene as the routine custom property. Manual dance modes are also available. This is musical analysis, not lyric interpretation. Similar sections can share moves.

Ngorongoro Dawn, Baobab Sunset and Deer Hollow use a reframed portion of the panoramic art to exclude the painted animals. The generated 3D herd walks across the clearing once near the beginning of the video. A brief tracking shot follows the lead animal. Walking uses staggered steps, planted feet, joint bending and secondary head and tail movement independent of the beat.

## Secondary motion in 0.9

Choose Body and clothing and Wind strength before building a project. Both default to 1. Try 0.6 for a gentle response. At zero body response the original choreography is used without garment or body springs. Zero wind holds vegetation still. Motion from the character still moves fabric. These settings affect newly generated scenes.

Jump height follows musical energy and available airtime. A gravity arc lifts both feet with the hips, followed by knee compression. The torso follows weight shifts through a damped spring. The drummers retain strike targets. Garment motion uses four baked shape keys per performer for tops, skirts or trousers, sleeves, cuffs and lace detail. Hard shoes, accessories and headgear stay rigged. The grass, wildflowers and tropical leaves use spatially varied gust and crosswind curves pinned at ground level.

These are reduced-order dynamics, without full cloth collisions, body contacts with grass or a ragdoll solver. Check intense poses for intersections. The generated curves and shape keys are editable on the Festival scene. No external physics cache is required. Increased sampling uses extra memory on long songs. To change settings rebuild the scene. After manual edits choose a new frame cache.

## Music and water in 0.9.2

Set Dance to Follow music for automatic eight-beat phrases. Tempo, intensity, bass and accents affect the ranking of gestures including Groove and Shuffle. Beat VFX adds sparks, wind-drift confetti and color plumes on strong highlights. Secondary motion controls the damped body and fabric response. These features are generated when you build a new project.

Lip sync defaults to the front singer. Choose All dancers for all eight dancers, or Off for instrumentals. Without lyrics the mouth follows frequency bands in the mix, including some instruments. For cleaner results use a separate isolated vocal guide of the same duration with exactly the same start and silence as the original song. Only Music is used for playback and final audio.

For lyric timing choose a UTF-8 .lrc file under Timed lyrics. Use timestamps from the beginning of the original song, even with an intro. Example

    [00:02.00]Hello <00:02.70>world
    [00:03.85]
    [00:07.10]Sing <00:07.80>along
    [00:09.40]

A blank timestamp ends a phrase. Inline tags time individual words. Vowels, lip closures and other letters are approximated within each cue using Latin spelling. Add extra timing tags for sustained sounds. This does not transcribe a song or detect phonemes. To refine the results, edit Sing • close and Sing • round on Pop crew • 12 in the Festival scene.

Full includes localized shader motion in 18 panoramas, including the main waterfall in Kilimanjaro Falls. The masks follow the bundled artwork, so custom photos skip this effect. The 3D water in front of scenic templates still animates separately. This is procedural motion rather than a fluid simulation. Older generated scenes need a fresh build.

## Wind in 0.9.3

Set Dance and effects → Wind strength before building. Try 1.2 for visible gusts, or 0 for still vegetation. Build a new scene to change the baked motion. Existing projects and already rendered frames do not update. Preview in the Festival scene with Space. Trees use separate sway, branch and flutter curves. Grass, daisy instances, reeds, lavender and flowering plants bend with the same gusts. Trees inside the panoramic image remain part of the photograph.

## Character update in 0.9.4

Build a new project for the updated cast. Existing scenes keep their original meshes. Performer close-ups enable a soft portrait light. The featured performers have higher-resolution faces, layered hair, new iris details, shaped hands and detailed shoes. The hand bones move the fingers together. The new character meshes keep the original rig names and generated singing and fabric controls.

## Export in 0.9.6

In the sidebar choose a new .mp4 filename and click Create MP4. Analysis is optional. Wait for Blender to finish building the scenes and rendering the animation. Build project only creates editable scenes without exporting. For a saved master with its original movie settings, use Render → Render Animation. If already rendering PNG frames, use Render or resume frames followed by Assemble MP4.

### Resuming in Studio 1.1

Save the generated master project. Use Render or resume frames, then Assemble MP4. The cache scan now reads complete PNG files to check their integrity, which can take time on a large project. Resume moves corrupt files aside with a .partial suffix and renders replacements. After a failed assembly, correct the error and retry Assemble MP4. Use a local filesystem supporting hard links for this workflow. After editing the scene, select a new cache before rendering.

### Studio 1.1.1 setup and preview

Open Render options → Check setup. Install FFmpeg with libx264 and AAC plus ffprobe in the same folder. On Macs with Homebrew use `brew install ffmpeg` and restart Blender. For Story, use a timed LRC file or install the optional OpenAI Whisper CLI. The setup check detects its executable only. It does not download models or test transcription.

Choose Build project only, move the master playhead to the desired frame and click Preview up to 2 seconds. Blender waits while rendering up to 60 frames with a 640-pixel maximum edge and one EEVEE sample for scene strips. Find the numbered MP4 next to the intended output on a local drive supporting hard links. Preview uses the built project, so rebuild after changing sidebar settings. Final quality and render time may differ substantially.

### Adventure shots in 1.1.2

Choose AI Story, supply timed lyrics and rebuild. Journey cues such as “We explore the forest” or “Twende safari” can trigger a tracking shot. The lead walks forward, pauses, scans the landscape and points. Pip travels alongside when enabled. Other performers leave the render until the next shot. Use a scenic template and allow several seconds per line. The director combines short cues and splits longer walks into separate shots. This is a staged walk in the selected setting with a cut back to the music performance. Performance mode keeps the original dance routine.

### Studio 1.1.3 beta

Build an editable project, save it, then choose Render or resume frames. Watch the sidebar for frame completion and estimated time remaining. The estimate starts after the first new frame and covers frame rendering only. Resume rechecks the cache. Choose Assemble MP4 to validate and encode. Direct export and preview use Blender’s own progress display.

This development build has outstanding rights checks and has not been cleared for commercial distribution.

### Render profiles in 1.1.4

Choose Render options → Render profile before building. Custom preserves the previous behavior. Light limits EEVEE to four samples and four spectators. Smaller settings stay unchanged. Automatic uses Light when Blender reports macOS x86_64 (including Rosetta) and Custom elsewhere. This detection does not measure the GPU. Resolution, duration, lead performers and audio are unchanged. Expect fewer background characters and potentially more edge shimmer. The sidebar shows the effective settings. Rebuild to apply a profile, and use a new output name.

### Studio 1.1.5 • Interface / Lugha

Switch between English and Kiswahili at the top of the sidebar. This changes the main control and action labels. Dropdown values, diagnostics and some status messages remain in English. Whisper language is independent. Choose Lead outfit before building. Original keeps the default costume. Trail adds an orange hoodie, Sunset adds a pink skirt with gold trim, and Ocean uses a blue jacket with turquoise accents. Your selection follows the lead chosen by AI Story.

Chagua Kiswahili juu ya paneli, kisha chagua Mavazi kabla ya kuunda mradi. Ili kuona mabadiliko kwenye video, unda mradi mpya. Lugha ya paneli haiathiri lugha ya wimbo.

### Rigify controls • 1.1.6 beta

Enable Rigify in Blender Preferences, then turn on Dance and effects → Rigify controls before building a new project. The original rig remains the default. The optional generated layout uses Rigify basic.raw_copy with individual pose actions, four finger controls and one thumb per hand, and a toe-cap control per shoe. Select the performer armature in the concert scene and use Pose Mode. Edit pose keys independently. Editing the shared rest skeleton affects the cast. The hidden template and generator target are retained for inspection. Avoid regenerating in place.

This first integration retains the segmented meshes, baked limb solutions and facial shape keys. It does not provide the standard human metarig, live IK/FK switches or full foot roll.

### Walking in 1.1.7

Enable Rigify controls and build an AI Story with a Journey cue. The lead rolls through heel contact, flat stance and toe-off before settling at the lookout. Shoe pitch and ankle height are baked from the sole geometry on flat ground. Existing scenes, other performers and Performance mode retain their previous motion. This does not add terrain collision or live IK/FK switching.

### Facial expressions in 1.1.8

Enable Rigify controls and rebuild. Select a Pop crew mesh in the performance scene, then open Object Data Properties → Shape Keys. Gaze horizontal and Gaze vertical control both eyes. Brow L and Brow R lift independently. Smile corners responds to AI Story themes while the singing channels continue to control vowel rounding and jaw opening. Edit the baked curves in the Graph Editor. These controls animate the face mesh independently of the armature. They do not track arbitrary scene objects.

### Change location in 1.1.9

Build two projects in the same file with identical music, timing, intro length and aspect. Use different templates. Activate the first Music video master. Under Change location choose the second Festival scene (avoid selecting a Music video master). Enter an absolute switch frame and optional later return frame. Zero keeps the second location through the end. Create location edit makes a separate master with a new MP4 path and cache. Use its resume controls to render. Both concerts remain shared with the original projects.

Starting with 1.1.30, Change location compares the packed audio bytes, intro duration and beat frames recorded at build time. Use the same source file for both builds. Re-encoding a song changes its bytes. Older concerts without this information still open. Check their timing manually, especially after editing a soundtrack.

### Multi-location previews in 1.1.10

Place the playhead near a switch and run Preview from the edited master. The draft includes up to 60 frames starting at that frame. Repeated appearances of a concert share one temporary scene. Muted and out-of-range scene strips do not create extra copies. Original concert render settings stay unchanged.

### Lead styling in 1.1.11

Choose a lead outfit and enable **Custom outfit colors** (**Chagua rangi za mavazi**). Pick Fabric / Kitambaa and Trim / Mapambo, then build a new project. The two swatches control the lead's coordinated clothing and accessories. Individual accents such as laces remain fixed. Disable the option to restore preset colors on the next build. Existing projects keep their materials. Match both swatches when building a second location.

### Gala movement in 1.1.12

Rebuild with the Gala outfit to generate the lead's editable Knee clearance shape key. Its animation follows forward knee travel, including walking and dance steps. This is a pose-based adjustment. Inspect extreme poses after manual changes to the rig.

### Fast choreography in 1.1.13

Select Clap along and rebuild to turn the palms inward on the beat. Gala now allows more room for high knee travel during fast steps. Existing baked projects retain their original motion. Inspect custom poses and transitions before a full render.

### Drum contact in 1.1.14

Rebuild a concert to update the five percussionists. Alternating hands now follow the membrane at each detected beat, with deeper travel on stronger accents. The motion uses the beat grid and does not isolate individual percussion instruments.

### Beat alignment in 1.1.15

Reanalyse and rebuild to use the updated timing. The tracker checks for recurring beats around each candidate so a loud pickup is less likely to shift the performance. Manual BPM fixes the tempo while the audio still determines beat placement. Preview a clear rhythmic passage before rendering the full track. Syncopation and tempo changes can still confuse the estimator.

### Preview verification in 1.1.16

Before saving a numbered preview, RhythmScape uses FFmpeg to decode the draft and count video frames. It requires an audio stream when an unmuted sound strip overlaps the preview. This check cannot tell whether the track sounds right or is synchronized. Without external FFmpeg, Blender checks the reported frame count and the duration of required audio streams. A warning identifies this metadata check because it can miss damaged samples. Incomplete drafts are discarded. If verification fails, check free space, confirm the soundtrack is available and retry with other renders stopped.

### Verified assembly in 1.1.17

Assemble MP4 now decodes the temporary export before publishing it. This adds a full decoding pass. It checks the frame count and decoded audio length, allowing one frame plus one AAC packet for rounding. On failure the PNG cache stays available. Verify the original soundtrack and disk space before retrying.

Check setup reports Blender version, OS and process architecture in English or Swahili. Intel mode reflects how Blender is running, including translated x86 processes. It does not benchmark the GPU.

### Direct MP4 verification in 1.1.18

Create MP4 renders into a private RhythmScape folder beside the destination. Keep the project open until verification finishes and the sidebar reports Saved. Saving during export records the intended output path. A saved project does not resume a direct render. Blender's interactive workflow runs FFmpeg verification separately. Background renders wait for verification. The check decodes the video and audio, compares frame count and audio duration, and requires a local drive supporting hard links for final publication.

Cancellation discards the unfinished movie. If another file appears at the destination, that file is preserved and the status gives the verified movie's temporary path. A failed verification can leave a draft in the temporary folder. Inspect it before removing it. Direct export cannot resume. Choose Build project only and the frame cache workflow for long renders.

### Verification progress in 1.1.20

After a direct render in the Blender interface, the active master sidebar shows decoded frames and estimated time remaining for the verification pass. The estimate uses observed decoding speed and can fluctuate. A full bar means the video frames were counted. Wait for Saved or Imehifadhiwa before closing the file. Short checks may finish before an estimate appears. Background export and Assemble MP4 remain synchronous.

### Verification storage in 1.1.21

Direct and resumable exports check whether FFmpeg supports compact audio verification. When supported, FFmpeg writes one record per second of decoded sound plus a final partial record. RhythmScape counts samples and checks video frames independently. Other builds use the original temporary mono audio file (about 16 KB per second). Both paths leave the exported soundtrack untouched. No extra setup is needed.

### Percussion stance in 1.1.22

Rebuild to place the drums farther from the knees and give the percussionists a wider stance. The palm targets account for the new strike position on the moving membrane. Existing baked performances stay unchanged.

### Shuffle timing in 1.1.23

Rebuild to add a weight-transfer key halfway between beats during Shuffle phrases. Odd-length beats use the earlier of the two middle frames. The original beat grid, soundtrack and intentional vertical bounce remain in place.

### Spin footwork in 1.1.24

Rebuild the performance to use the new turns. Dancers shift weight onto one foot, lift the other shoe and pivot around the supporting sole. Existing saved animations retain their original keys.

In 1.1.25, rebuild the performance for a ten-frame weight transfer before and after each spin. The turn itself still takes 36 frames.

In 1.1.26, rebuild an Auto, Step or Bounce performance to distribute turns across longer recordings. Quiet sections can remain free of turns.

In 1.1.27, if Blender reports a finished preview but leaves a missing or empty file, the add-on retries once with one render thread on isolated scene copies. Cancellation stops immediately. Check disk space and the Blender console if both attempts fail.

In 1.1.28, FFmpeg checks that preview audio lasts through the last overlapping unmuted master sound strip, allowing for frame rounding and AAC padding. This measures decoded duration. It cannot identify silence within a full-length track.

In 1.1.31, rebuild a portrait Performance video with Performer close-ups enabled for wider framing on Lead singer, Headliner, Front row and Final chorus shots. Saved camera keys, square and landscape compositions and Story shots are unchanged.

In 1.1.32, rebuild portrait Performance videos with Performer close-ups enabled to apply wider Pink hoodie, Drummer portrait and Backbeat shots. Existing camera keys are preserved.

In 1.1.33, rebuild portrait AI Story projects for wider vocal shots and Journey shots that follow the walker to the lookout. The camera leaves room for Pip. Existing projects, landscape and square shots keep their framing.

In 1.1.34, preview saving checks the numbered file immediately and again after temporary scene cleanup. If the first link disappears immediately, RhythmScape tries another available number once. For repeated losses use a persistent local folder outside temporary or synchronized storage.

In 1.1.35, both export modes check file identity, size and modification time before reporting success. If saving fails, check the destination before retrying. Direct export reports a recovery path when the verified render survives a failed link. For resumable export, keep the frame folder and retry Assemble MP4 after resolving the conflict.

In 1.1.37, Check setup includes the graphics backend and renderer when Blender exposes them. Background sessions can report unavailable graphics information even if rendering works.

In 1.1.38, rebuild with Lead singer or All dancers to place singing performers’ spins in breaks in the mouth animation. When no suitable beat fits, singers continue their dance without a full turn. A busy full mix can suppress turns even during instrumental passages. For finer control use a vocal guide or timed mouth cues. Off keeps the original spin schedule.

In 1.1.39, rebuild for frame-centered vocal analysis. Supply guides and LRC or Rhubarb JSON cues relative to the complete song, including any opening video. The opening is removed from the animation cues automatically. A guide up to five frames short or long is padded or trimmed at the end.

In 1.1.40, Story and lip sync check numeric LRC timestamp tags and report the affected line. Save as UTF-8. Use [mm:ss.xx] for lines and <mm:ss.xx> for words, with seconds below 60. For Rhubarb JSON, count mouthCues entries from one. Each needs non-overlapping start and end times in seconds and a value from A through H or X.

In 1.1.41, Analyze music only checks the selected opening clip and enabled lip-sync guides. Story suggestions now cover the concert after the intro. The displayed concert start uses the shorter of the clip duration and the selected intro length. A warning about little mouth movement is informational. Check the guide timing or turn Lip sync off for an instrumental performance. Analysis does not require a free MP4 filename.

To review an opening clip, choose landscape 720p and a 30 fps intro. Start Preview five frames before the first concert frame to check framing and sound across the cut. The preview scales movie strips on a temporary copy.

Under Background and intro, select a clip and enable **Show entire intro** to preserve all edges with black bars as needed. Leave it off to fill the frame with a centered crop. Rebuild after changing framing.

Washa **Onyesha picha nzima ya utangulizi** ili kuona picha yote yenye nafasi nyeusi pembeni inapohitajika. Tengeneza video upya baada ya kubadili mpangilio.

Resumable export uses the original packed song. Use direct export for edited audio, including keyframed mixing. Resume and Assemble check trims, volume, pan and master volume. They also look for audio keyframes, drivers and NLA clips even at neutral playhead values. Muted curves, drivers, NLA strips and tracks are skipped. Current audio values must still match the original. Use direct export to keep the Blender mix.

Use direct export for muted soundtrack channels or audio grouped inside meta strips. Resume and Assemble use the packed original, so they stop before discarding these edits. This includes muted nested sound strips.

Preview checks audio duration through the last active sound strip in the preview range, including sound inside trimmed meta strips. Muted strips, groups and channels do not extend that requirement. Duration checks cannot detect silence within an audio stream.

Preview follows movie and concert strips inside meta groups. It respects group trims and mutes, scales movies on the draft and reuses a temporary concert copy for repeated shots.

Preview scales temporary concert render dimensions with the draft canvas. Position offsets on movies, concerts and enclosing groups scale together. Preview copies the active action to scale position and movie zoom keyframes. For driven, modified or NLA position and movie zoom curves, Preview samples the temporary scene at each output frame. This can add setup time for complex scenes. Check custom rigs on your target Blender version.

Preview reports frame progress in the Blender system console after the first frame, every ten frames and at completion. Estimates cover rendering only, excluding setup and final MP4 checks. Preview remains synchronous.

Wait for the saved-file confirmation before starting another export, preview or location edit. The controls stay disabled while the MP4 is being verified, even if Blender has finished rendering.

Subiri uthibitisho wa kuhifadhi faili kabla ya kuanza kazi nyingine. Vitufe vitatumika tena baada ya ukaguzi wa MP4 kukamilika.

If interactive MP4 verification goes 120 seconds without advancing the video frame count or audio check file, RhythmScape stops the verifier and unlocks the controls. If the render is unchanged, the status shows its private path. Keep this unverified copy separate. Check FFmpeg and the output drive before retrying. This timeout applies only to verification after an interactive direct render.

Ukaguzi wa MP4 ukikwama kwa dakika mbili bila maendeleo ya video au sauti, vitufe vitafunguliwa tena. Hifadhi nakala ambayo haijathibitishwa kando. Kagua FFmpeg na diski kabla ya kujaribu tena.

### Retry a failed MP4 check

After an interactive verification failure, stay in the same Blender session and return to the original master. Fix the FFmpeg or drive issue and choose **Recheck MP4 without rendering**. This verifies the retained file against the original frame count and publishes to the original destination. It excludes later scene edits. Existing outputs are never replaced. Loading another file or disabling the add-on clears the retry button. Keep the reported recovery path.

Ukaguzi ukishindikana, rudi kwenye mradi wa awali bila kufunga Blender. Rekebisha tatizo kisha chagua **Kagua MP4 tena bila kuunda upya**. Video itahifadhiwa mahali palipochaguliwa awali bila kuandika juu ya faili iliyopo.

If another file occupies the destination, choose **Recheck and save numbered copy** on the original master. RhythmScape checks the retained MP4 again and saves to the first free name from `-recovered-001.mp4` through `-recovered-1000.mp4` in the same folder. A collision during publication leaves the retained file available to retry. Reopening the project clears the session action and keeps the file on disk.

Ikiwa jina la faili tayari linatumika, chagua **Kagua na uhifadhi kwa jina jipya** kwenye mradi wa awali. Nakala itahifadhiwa katika folda ileile bila kufuta faili zilizopo.

If the retained file becomes inaccessible, reconnect the drive at its original path or restore file permissions. Stay in the same Blender session and retry from the original master. Missing files keep the retry option because the drive may be offline. A confirmed mismatch in file identity, size or modification time cancels recovery. A remounted drive can report a different identity.

Diski ikikatika, iunganishe tena kwenye njia ya awali au rekebisha ruhusa za faili. Usifunge Blender. Jaribu kukagua video tena kwenye mradi wa awali.

For an incomplete MP4, choose **Dismiss warning**. The file stays on disk. Check free space and render again.

Ikiwa MP4 haijakamilika, chagua **Ondoa taarifa**. Faili itabaki kwenye diski. Kagua nafasi ya diski na uunde video tena.

Pending direct renders appear newest first in this session. Recover or dismiss the top entry to reveal the previous one. A successful new render leaves pending entries intact.

Video zinazosubiri zitaonekana kuanzia mpya zaidi. Rejesha video au ondoa taarifa ya kwanza ili kuona iliyotangulia.

Choose **Dismiss recovery** only when you no longer need to retry that scene’s export. Confirming removes the session entry even if the drive is offline. The status shows the last known render path. Files and other scenes are unchanged. You cannot undo dismissal.

Chagua **Ondoa chaguo la kujaribu tena** ikiwa huhitaji tena kukagua video ya mandhari hii. Ukithibitisha, huwezi kurejesha chaguo hilo. Faili zako zitabaki salama.

### Check setup before rendering

**Check setup** checks for libx264 and AAC, then uses FFmpeg to encode and decode a temporary three-frame MP4 with silent audio. It checks the decoded frame and sample counts without reading your song. Each FFmpeg command has a 10-second timeout. If the test fails, check temporary folder access, available space and codec support. Restart Blender after changing FFmpeg. This small test does not measure 4K performance.

**Kagua mfumo** hujaribu kuunda na kusoma video fupi ya MP4 bila kutumia wimbo wako. Jaribio likishindwa, kagua nafasi ya diski, ruhusa za folda ya muda na usaidizi wa libx264 na AAC. Anzisha Blender upya baada ya kubadilisha FFmpeg.

### Before rendering saved frames

Render or resume frames first tests the output drive with three temporary RGB PNGs and a local copy of the packed soundtrack. FFmpeg assembles 0.1 seconds of H.264/AAC video, checks decoded frame and audio counts and tests hard link support. Allow temporary space for the soundtrack. Each encode and decode test has a 15-second timeout. If the test fails, saved frames and render settings remain unchanged. Check setup, the soundtrack and drive permissions before retrying. This short check cannot predict free space for the entire sequence or detect damage later in the song.

Kabla ya kuunda au kuendelea kuunda fremu, programu hujaribu kuunganisha picha tatu za PNG na sauti ya mradi kwenye diski uliyochagua. Jaribio likishindwa, fremu zilizohifadhiwa hazitabadilika. Kagua FFmpeg, sauti na ruhusa za diski kisha ujaribu tena.

During resumable rendering, the PNG estimate uses the average size of frames written this run. Allow extra space for more detailed scenes, extracted audio and MP4 assembly. If space runs low, stop rendering, free space without deleting the cache and resume saved frames.
If a render stops, check the output drive and available space. Resume to validate cached images before assembly. The progress counter checks PNG endings only.

Use Next action or location to move the master playhead to the next generated action marker or active scene start. Choose Preview to inspect up to two seconds there. Camera markers are skipped.

After jumping to a cue, choose Preview before and after to include up to 30 preceding frames in the 60-frame preview without moving the playhead.

Use Previous action or location to revisit the preceding cue, then Preview before and after to check sound and picture across the transition.

New location edits use the visible concert’s action markers from the cut through the frame before the return. Recreate an older edit from the original master to refresh these cues. Custom notes should use names distinct from generated action markers.

When creating a location edit from a master with synchronization metadata, keep the original packed audio, start frame and beat map. Rebuild concerts for a replacement recording. Save the edited project as a .blend to preserve packed audio and cues. External video files still need to remain accessible.
New location edits use Blender’s Fake User setting so an inactive edit survives saving. Keep this setting enabled for edits you want to retain.

Keep scene when unused enables Blender’s Fake User flag for the selected local RhythmScape scene. New masters and location edits enable it by default. For an older project, enable it on each master you want to retain and save the .blend. This does not save the file automatically or embed external videos.

If a movie is unavailable, restore it at the reported path or relink its movie strip in the Sequencer. Previews check only the selected range. Resume can reuse complete cached intro frames. Select a new cache if you change the footage.

With FFmpeg available, standard Opening flight intros are checked for enough decoded frames through the requested range, up to 60 seconds. Other movie strips receive a first-frame check. Damage that still produces frames may go undetected. If FFmpeg is unavailable or the probe times out, Blender can still attempt a readable file.

Resume checks the cached ending of each active movie strip. A fully cached strip skips the video probe. If the end of a standard intro is cached, the source only needs to decode through the last uncached frame. Always use a new cache after changing the edit or replacing footage.

Resume reuses successful PNG integrity checks within a single attempt while file metadata remains unchanged. Assemble MP4 independently validates the frame sequence again.

Resume starts progress with the validated cached frame count. Only new writes for identified gaps contribute to progress, ETA and storage estimates. After stopping, resume again to rescan the cache.

Progress belongs to the rendering scene. Duplicating a scene still copies its cache identifier and output path. On the duplicate, choose Separate MP4 and frame cache when the shared MP4 warning appears. Save the project before rendering. The new numbered output stays in the same folder. This does not duplicate linked concert assets. Starting a retry clears the previous status for that scene.

Save the .blend before using Blender-relative // paths. Shared-output warnings normalize relative paths and parent segments and compare names without regard to case. Symlink aliases are not detected. Separate MP4 and frame cache places the numbered output beside the original.

For a portable master, save the Blender project first and enter //local.mp4 as the output. New masters keep that relative path when you move the project folder. Move any external footage with it. Absolute outputs stay fixed. New numbered copies, location edits and PNG render paths inherit the local master’s relative path setting. Move the .blend and its frame folders together, preserving their layout. Existing absolute destinations are unchanged.

Save As in another folder can change where // paths point. RhythmScape hides stale progress and shows the previous frame folder during the current session. Save Copy leaves the active project unchanged. A pending MP4 recovery still uses its original destination. Save As does not move caches.

If an MP4 is awaiting recovery, recheck it or dismiss recovery before changing the cache or separating a copy. Dismissal removes the retry option and leaves the retained file on disk. After Save As, check the original destination shown before retrying.

When the original MP4 already exists, use Recheck and save numbered copy. Recovery stays in the original folder after Save As and skips existing files, project scene output names and pending recovery destinations. Dismiss recovery leaves the files on disk.

Numbered recovery checks scene and recovery reservations again after verification. If another writer takes the filename during publication, RhythmScape tries the next free number through 1000 without repeating verification. Check the saved path in the result. Ordinary exports still stop on collisions.

On Intel Macs, run Check setup and inspect the FFmpeg path. If missing, check /usr/local/bin/ffmpeg or the PATH available to Blender and restart Blender. Verify that the executable supports x86_64, lists encoders and can launch. A publication permission failure concerns the output folder. Restore write access and retry the retained MP4 before closing the project.

### FFmpeg discovery

Setup uses the first executable FFmpeg on Blender’s PATH, then checks /usr/local/bin, /opt/homebrew/bin and /opt/local/bin in order. Directories and non-executable files are skipped. If Setup shows an incompatible executable, correct PATH and restart Blender.

Story checks Whisper on PATH, then ~/.local/bin, /opt/homebrew/bin and /usr/local/bin. Use timed LRC files to skip transcription. Output reservations also compare symbolic links to avoid selecting another scene’s destination.

If Story reports an invalid Whisper segment, retry with a clear vocal track or choose a timed LRC file. Story checks the entire transcript before planning scenes. An explicit final timestamp now controls when the outro begins.

When several LRC entries share a 30 fps frame, the last nonempty entry wins. Story switches at the next segment start during overlaps. Intro-only mouth guides produce a warning and allow analysis to finish. Story needs timed words in the selected clip.

For repeated enhanced LRC lines, put all line timestamps first. In `[00:00][00:02]<00:00.20>a<00:00.50>u<00:01.00>`, both repetitions start singing after 0.20 seconds. The final empty word tag marks the end for mouth animation and Story. Use full-song timestamps even when trimming the intro.

### LRC timing correction

Put `[offset:+500]` on its own line to advance Story and lip-sync by half a second. Use `[offset:-500]` to delay them. The last offset applies to the entire file before intro trimming. Keep word tags in chronological order within each phrase.

Repeated lyric cues combine word timing and the global offset before rounding to 30 fps. Story actions follow lyric frames. Camera and mapped location cuts may snap to a beat within six frames.

### Switch locations by theme

Build two compatible concerts with the same song, intro, beat timing and aspect. In the original Story master, open Change location, select the second concert and choose a theme under Switch by. Create location edit uses that concert for matching Story shots and returns to the original for other shots. Choose a theme present in some but not all shots. Manual remains the default for exact frame control.

Switch by lists only themes that can change the location. Counts refer to Story shots, including adjacent shots in the same location. Select a theme to see its first frame on the master timeline. If a previous selection is unavailable, choose another theme or Manual.

Change location previews the second concert’s total duration at 30 fps and up to four inclusive master frame ranges. Consecutive shots with the same theme share a range. In Manual mode the return frame belongs to the original concert. Set return to zero to stay through the last frame.

For themes with multiple ranges, use Previous range and Next range to jump between start frames on the original master. Navigation wraps at either end. The four-row list follows the playhead and marks the active range. Create the location edit to see the second concert.

Choose Preview nearest switch in Change location to render up to two seconds around the location change closest to the master playhead. A return counts as a switch. The preview MP4 stays on disk. Blender removes the temporary edit and leaves the master selected. Use Create location edit to keep the new timeline.

The Switch label shows the closest change and the inclusive preview frame range. Equal distances select the earlier change. The intro boundary itself is excluded, although the preview can include intro footage. Near the end the preview stops at the final master frame.

If the Opening flight movie is unavailable, Preview nearest switch can start at the first concert frame and keep the predicted end. The warning gives the actual start and missing path. Restore or relink the opening in the Sequencer before full export. The original timeline stays intact.

When an intro and another active movie are both unavailable, restore the other movie first. Transition preview skips only the opening. It checks overlapping movies even within the opening frames.

If an FFmpeg movie check exceeds ten seconds, preview reports the filename and lets Blender try reading the footage. Export logs the warning in the Blender console. Check playback and consider moving slow footage to local storage. Muting an overlay, its parent group or an enclosing channel excludes it from checks.

Slow movie warnings show the absolute source path so files with the same name can be distinguished. After a timeout, repeated strips of that path skip additional probes during the same check. A new check retries the file.

Preview results show the saved MP4 path first, followed by warnings. Open last preview folder opens the directory of the latest successful preview in this session. A transition retry after an unavailable opening skips any source that already timed out. The next independent check retries it.

A failed preview keeps the previous successful folder shortcut. Opening another Blender file clears the shortcut. If the folder has moved, reconnect the drive or create a new preview. If only the MP4 has moved, the folder still opens with a warning.

Use Copy preview path (Nakili njia ya hakiki) to copy the full filename of the last successful preview. It works from the saved path even when the drive is disconnected. A failed folder launch leaves your clipboard untouched.

Last verified MP4 shows the most recent confirmed direct export, assembled video or numbered recovery. Open MP4 folder and Copy MP4 path use that published filename independently of preview results. Failed exports keep the previous shortcut. Loading a project clears both shortcuts.

MP4 shortcuts compare the file identity, size and modification time with the verified export. If the file has moved or changed, Copy MP4 path still copies the recorded path and shows a warning. This quick metadata check does not decode the movie again or detect every possible content change.

MP4 shortcuts retain the saved path even if a drive goes offline. Check folder permissions after an access warning. When verification data is missing, play and inspect the file before sharing. The shortcut compares file identity, size and modification time. Edits preserving all these fields can go undetected.

Copy preview path keeps the historical location available even when the drive is offline. A warning indicates an inaccessible, missing, empty or nonregular file. This shortcut does not decode the video.

If a preview changes during verification, retry in a stable local folder. RhythmScape compares identity, size and modification time before publishing a numbered draft. Normal cancellation discards temporary renders and keeps earlier drafts. A process crash may leave temporary files.

Before rendering a preview or direct MP4, RhythmScape tests hard link creation in a temporary folder. If the drive rejects it, choose a writable local output folder with hard link support. Verify the finished MP4 before copying it to your external drive.

Use Check setup after selecting an MP4 path. It tests temporary file creation and hard links in the selected folder and reports available GiB alongside dependency checks. Free space is a snapshot. Long renders and cached frames may need more.

Check setup shows the resolved MP4 selection and warns if the active master stores another destination. Only the selected folder is tested. Save your Blender project before choosing a // relative path. After moving a project, reopen it and check both paths before rendering. Setup leaves the master unchanged.

Select an unused .mp4 filename in an existing folder. Check setup warns about occupied names, including directories and broken symbolic links, before probing the folder. A successful check does not reserve the name.

If setup reports a long path, shorten the MP4 filename or move the output closer to the drive root. Select a writable folder without circular symbolic links and include the filename without a trailing slash.

Resumable render ETA covers outstanding frames only. The first estimate includes startup. After the second new frame it uses up to 12 recent intervals, excluding startup. Resume starts a fresh estimate. A slow current frame can exceed the estimate. Assembly and verification take additional time.

Recent frame times carry more weight when scene complexity changes. If the last pending frame exceeds its estimate, the panel shows elapsed time since the previous write until rendering finishes or stops.

Before the first new frame is written, the resumable render panel shows the first missing frame number and elapsed time since this attempt began. Cached frames count toward progress. A single missing frame needs no ETA and the timer resets on resume.

Story uses keyword rules for timed lyrics. In “no rain, safari” the Journey cue remains active. In “bila mvua, morning” Dawn remains active. This handles simple nearby negation and can miss idioms or longer clauses. Lyric timing stays unchanged. Use a manual location cut to override a Story cut at the same frame.

Story recognizes Swahili forms such as msituni, mtoni and milimani as Journey cues. It can skip pronouns in short negative phrases such as “don’t you cry”. These rules affect theme selection only. Repeated timed lines retain their lyric timestamps while camera cuts can align to nearby beats.

Story distinguishes “stop dancing” from “don’t stop dancing” for a limited list of activities. Consecutive identical refrain lines keep separate action cues. Camera cuts remain spaced at least 55 frames apart.

Adjacent Journey cues share a walking route and camera path while keeping separate lyric events. Long routes still use multiple shots. Story recognizes selected Swahili commands including kimbieni, chezani and msiache kukimbia.

Long Journey sequences share an eight-step trail across pairs of camera shots. The second shot continues from the first lookout. Longer sequences backstep along the trail while facing the camera, then advance again. Pip follows in flight.

Journey entrances and exits use hard cuts. The lead, ground marker and flying companion hold their previous positions until the cut frame, including fractional frames.

Journey camera framing uses a wider lens and more distance in landscape and square formats. The camera follows the walker to the lookout before completing its move. Check the preview with your chosen wardrobe and aspect ratio.

For vertical Story videos, enable spotlight and a singing track to frame the lead more closely during vocal shots. Journey shots keep the wider walking composition. Preview the transition with your chosen character.

Portrait Story close-ups use the singing track’s jaw and lip cues within each shot. Shots without active articulation keep the wider composition. This rule uses animation cues and does not detect vocals directly from the mix.

During active mouth cues, singers ease high claps down toward chest level. Portrait vocal close-ups keep the 40 mm lens with extra room for hair and movement. Preview custom outfits and props for obstructions.

Newly generated singing characters close the visible lip band over the teeth and tongue at full closure. Existing animation keys remain unchanged in saved projects.

### Instrumental locations / Mandhari ya ala

For new Story projects with gaps of at least 1.5 seconds in the timed lyrics, location changes follow section boundaries. Choose Instrumental to change scenes during the gap. Camera timing stays independent. Rebuild an older Story to use this timing.

Katika miradi mipya ya Story yenye mapumziko ya angalau sekunde 1.5 kati ya maneno yaliyowekewa muda, chagua Ala ili kubadili mandhari wakati wa mapumziko. Unda upya mradi wa zamani ili kutumia mpangilio huu.


### Verification on slower machines

Run `RS_TEST_JOBS=1 RS_TEST_THREADS=3 RS_TEST_TIMEOUT=900 python3 build.py --verify` from a macOS or Linux terminal to allow one Blender process, three Blender threads and 15 minutes per suite. These settings affect testing only. Benchmark the Intel Mac before choosing production settings.

For an existing ZIP, use `python3 run_tests.py --full --threads 3 --timeout 900`. Explicit thread and timeout options override the environment. Defaults are automatic Blender threading and 300 seconds per suite. A timeout fails verification and leaves the previous installer in place.


### Compare EEVEE profiles

Run the following from the repository root on a Mac with BLENDER set to the Blender 4.5 executable.

```sh
python3 run_tests.py --eevee45 --profile ALL --repeat 3 --threads 3 --timeout 900 --report mac-run-1.json
```

Custom, Light and Automatic run sequentially in fresh Blender processes. The JSON report records the installer SHA-256, platform, effective settings, scene build and both frame measurements. Use a new report name each time. An unsuccessful render stops the comparison and skips report creation. The three rounds rotate profile order so each profile runs first once. The summaries show the first observation, median of all rounds, median after the first round (null for a single round), minimum and maximum for scene setup and each frame separately. The first observation can include shader compilation. The runner does not clear caches. Omit --repeat for a single round. Timings include PNG writing and exclude pixel validation. Each profile requests 16 samples and 13 spectators for the same 180 × 320 scene. Light caps both at four. Automatic selects Light on macOS x86_64 including Rosetta. Without --profile the smoke test keeps two samples and no spectators. Record the Mac model, memory and GPU manually if unavailable. These measurements do not predict full-song export time.

The runner stops before writing a comparison if the reported platform, graphics, Blender version, thread count or requested workload changes. It checks both frames against the profile and compares scene object counts within each effective profile. Read the JSON notes for resolution and GPU limitations.


### Save setup report / Hifadhi ripoti ya mfumo

Open the render settings in the RhythmScape sidebar and choose **Save setup report**. Pick a new JSON filename. The local report includes software versions, system architecture, logical CPU count, render profile, graphics backend when available and dependency checks. It excludes filenames, paths, raw driver strings, media and output folder details. Review the file before sharing. Use **Check setup** separately to test the output folder.

Fungua mipangilio ya uundaji wa video na uchague **Hifadhi ripoti ya mfumo**. Tumia jina jipya la faili la JSON. Ripoti inabaki kwenye kompyuta yako bila majina ya faili, njia za folda au maudhui ya wimbo. Isome kabla ya kuishiriki.

### Saving setup reports / Kuhifadhi ripoti za usanidi

Choose a new JSON filename in an existing writable folder. If a drive disconnects, reconnect it and retry. If a partial file remains, choose a new name.

Chagua jina jipya la faili la JSON katika folda yenye ruhusa ya kuandika. Diski ikikatika, iunganishe tena kisha ujaribu tena. Faili lisilokamilika likibaki, chagua jina jipya.

### Interrupted previews / Onyesho lililokatizwa

Reconnect the output drive or select a writable folder and retry. If cleanup fails, check the console for the temporary folder name after the render stops.

Unganisha tena diski au chagua folda yenye ruhusa ya kuandika kisha ujaribu tena. Ikiwa ufutaji umeshindikana, angalia jina la folda ya muda kwenye dashibodi ya Blender baada ya uonyeshaji kusimama.

If the drive disconnects during the final check, a new MP4 may already exist. Reconnect and check the folder before retrying. The previous confirmed preview stays selected.

Diski ikikatika wakati wa ukaguzi wa mwisho, faili jipya la MP4 linaweza kuwa limehifadhiwa. Unganisha tena diski na ukague folda kabla ya kujaribu tena. Onyesho la awali lililothibitishwa litaendelea kuchaguliwa.

After reconnecting a drive, click the preview folder or copy shortcut again. RhythmScape compares file metadata with the verified preview for this session. If it changed, check the clip before sharing. You can still copy the offline path.

Baada ya kuunganisha diski tena, fungua folda ya hakiki au nakili njia tena. RhythmScape hukagua taarifa za faili. Ukipata onyo la mabadiliko, kagua video kabla ya kuisambaza. Unaweza kunakili njia hata diski ikiwa haijaunganishwa.

### Scene changes within a lyric line / Mabadiliko ya mandhari

Story uses the last recognized theme across phrases separated by “but now”, “and now”, “lakini sasa”, “ila sasa” or “na sasa”. For example, “rain and thunder but now we walk” selects Journey. The whole line keeps its timestamp. Use separate timed lines for a mid-line switch or set a manual cut.

Katika Story, “mvua na radi lakini sasa safarini” huchagua mada ya safari. Mstari mzima hutumia muda wake wa kuanza. Ili kubadili mandhari katikati ya mstari, gawanya mstari na uweke muda wa kila sehemu au uchague fremu ya kubadilisha mandhari mwenyewe.

Journey shots follow timed instrumental breaks of at least 45 frames at 30 fps. Mark the end of a sung line with an enhanced LRC timestamp to distinguish silence from a sustained word.

Katika mandhari ya safari, weka muda wa mwisho wa mstari katika LRC ili kutofautisha neno linalovutwa na pumziko la angalau sekunde 1.5.

In portrait Story videos, instrumental breaks of up to three seconds beside a Journey shot use a gentle camera move centered on the lead and companion.

Katika video wima za Story, kamera husogea taratibu ikimlenga mhusika mkuu na mwenzake wakati wa mapumziko ya muziki ya hadi sekunde tatu kabla au baada ya mandhari ya safari.

For longer breaks the camera gradually widens the shot. With the companion disabled, the camera centers on the lead.

Kwa mapumziko marefu, kamera huonyesha eneo pana zaidi hatua kwa hatua. Mwenza akizimwa, kamera humweka mhusika mkuu katikati.

Long instrumental breaks next to a Journey scene use one continuous portrait camera move until the next scene.

Katika video wima, kamera husogea bila kukatiza picha wakati wa pumziko refu la ala kabla au baada ya mandhari ya safari.

Story preserves an opening of at least half a second before the first Journey lyric after trimming. Shorter openings start in motion. For other themes, allow 1.5 seconds of opening and at least 31 frames from the first lyric for a separate vocal shot.

Baada ya kupunguza mwanzo wa wimbo, Story huhifadhi utangulizi wa angalau nusu sekunde kabla ya maneno ya kwanza ya safari. Utangulizi mfupi zaidi huanza na mwendo. Kwa mada nyingine, acha utangulizi wa sekunde 1.5 na angalau fremu 31 kuanzia maneno ya kwanza ili kamera ibadili picha.

After an instrumental opening, a first phrase of 15–54 frames can switch directly into or out of Journey on the second lyric when at least 31 frames remain. Manual location cuts still take priority.

Baada ya utangulizi wa ala, ikiwa mstari wa kwanza una fremu 15–54 na zimebaki angalau fremu 31, safari inaweza kuanza au kuisha kwenye mstari wa pili. Mabadiliko ya mandhari uliyoweka mwenyewe yana kipaumbele.

Short Journey shots use fewer steps and a smaller lookout gesture. Allow a longer shot for the full hand gesture.

Katika safari fupi, mhusika hupiga hatua chache na hupunguza ishara ya kutazama mbali. Tumia muda mrefu zaidi ili kuona ishara kamili ya mkono.

During two- and three-step stops, the lead glances to one side and returns with a smaller hand movement. Longer walks retain the full lookout gesture.

Baada ya hatua mbili au tatu, mhusika mkuu hutazama pembeni kwa muda mfupi na kurejea huku akisogeza mkono kidogo. Safari ndefu hubaki na ishara kamili ya kutazama mbali.

After three or more steps, the length of the pause controls how far the performer looks around and raises a hand.

Baada ya hatua tatu au zaidi, muda wa kusimama huamua kiasi ambacho mhusika anageuza kichwa na kuinua mkono.

At cuts between walking and dancing, the lead holds the previous pose until the camera switches. This applies when rebuilding a Story scene.

Wakati wa kubadili kati ya kutembea na kucheza, mhusika mkuu hudumisha mkao wake hadi kamera ibadili picha. Unda tena mandhari ya Story ili kutumia mabadiliko haya.

Rebuild Story scenes to apply the new hair and clothing timing. At a cut between walking and dancing, the lead’s hair and clothing start from the new pose without carrying momentum from the old shot. Wind continues within each shot.

Unda tena mandhari ya Story ili kusasisha mwendo wa nywele na mavazi. Kamera inapobadilika kati ya kutembea na kucheza, nywele na mavazi ya mhusika mkuu hufuata mkao mpya. Upepo unaendelea ndani ya kila picha.

Rebuild a Trail character with clothing dynamics enabled to see fabric bend between the shoulder and elbow. Setting dynamics to zero skips the sleeve simulation.

Unda tena mhusika wa Trail huku mwendo wa mavazi umewashwa ili kuona kitambaa kikikunja kati ya bega na kiwiko. Weka thamani ya mwendo kuwa sifuri ili kuzima uigaji wa mwendo wa mikono ya vazi.

Rebuild the Trail outfit to use the shorter sleeves. The cuffs leave more room for wrist and finger movement during claps and walking.

Unda upya vazi la Trail ili kutumia mikono mifupi zaidi ya vazi. Nafasi ya ziada huruhusu vifundo vya mikono na vidole kusogea wakati wa kupiga makofi na kutembea.

Rebuild Wave and Shuffle performances to use the new wrist motion. The raised palm follows the wave, and the lead uses denser animation keys during shuffles.

Unda tena mitindo ya Wave na Shuffle ili kuona mwendo mpya wa vifundo vya mikono. Kiganja huinuka wakati wa kupunga mkono, na mwendo wa mhusika mkuu huhifadhiwa katika kila fremu wakati wa Shuffle.

In Auto, preview the last beat of Wave and the first beat of Shuffle to check the smoother hand motion.
Katika hali ya Auto, hakiki mpigo wa mwisho wa Wave na mpigo wa kwanza wa Shuffle ili kuona jinsi mikono inavyobadilisha mwendo taratibu.

In AI Story with Auto choreography, Love and Journey gestures continue through eight-beat changes while the lyric cue stays active on stage.
Katika AI Story, chagua Auto ili ishara za mikono za Love na Journey ziendelee jukwaani hata baada ya mipigo minane ikiwa mada ya wimbo haijabadilika.

Auto keeps repeated Love and Journey gestures continuous on stage. Changes blend over seven frames on either side of the cue. Brief cues use smaller movements.
Katika hali ya Auto, ishara za Love na Journey zinaendelea bila kukatika mada inapojirudia jukwaani. Mikono hubadili mkao taratibu kwa fremu saba kabla na baada ya badiliko. Mada fupi huambatana na miondoko midogo.

Auto also blends Heartbreak and Hope with Love and Journey on stage. Preview the raised hands during Hope to check framing.
Katika hali ya Auto, ishara za Heartbreak na Hope pia huunganishwa taratibu na za Love na Journey. Hakiki sehemu ya Hope ili kuhakikisha mikono iliyoinuliwa inaonekana kwenye picha.

Preview Rain → Hope → Rain in portrait to check both hands as they rise and lower.
Hakiki Rain → Hope → Rain kwa video ya wima ili kuona mikono yote miwili inapoinuka na kushuka.

In Auto, preview a short Hope cue between two Unity verses. Watch the palms turn as the hands rise, then meet on the next clap.
Katika hali ya Auto, hakiki sehemu fupi ya Hope kati ya beti mbili za Unity. Angalia jinsi viganja vinavyogeuka mikono inapoinuka na kukutana tena wakati wa kupiga makofi.

Preview Rain → Hope → Unity and the reverse in Auto. A quiet Unity refrain uses claps while a high-energy refrain uses a bounce.
Katika hali ya Auto, hakiki Rain → Hope → Unity na kisha mpangilio wa kinyume. Katika kiitikio cha Unity, wahusika hupiga makofi muziki ukiwa mtulivu na kurukaruka ukichangamka.

In Auto, Unity refrain hands blend between bouncing and clapping over a ten-frame window. Preview short Hope lifts between energetic refrains.
Katika hali ya Auto, mikono hubadilika taratibu kati ya kurukaruka na kupiga makofi katika kiitikio cha Unity kwa muda wa fremu kumi. Hakiki sehemu fupi ya Hope kati ya viitikio vyenye nguvu.

When previewing a singer, check that the hands stay below the face during Unity claps, including changes in energy near Hope.
Unapohakiki mwimbaji, angalia kama mikono inabaki chini ya uso wakati wa kupiga makofi katika Unity, hata nguvu ya muziki inapobadilika karibu na sehemu ya Hope.

For a short Hope cue between different Unity poses or between Unity and Rain, preview the wrist turn through the entire cue.
Kwa sehemu fupi ya Hope kati ya mikao tofauti ya Unity au kati ya Unity na Rain, hakiki mzunguko wa vifundo vya mikono katika sehemu nzima.

If a folder occupies a frame filename, move that folder out of the frame cache and choose Resume. Keep completed PNGs in place.
Ikiwa folda ina jina la faili ya fremu, ihamishe nje ya hifadhi ya fremu kisha uchague Endelea. Acha faili za PNG zilizokamilika mahali pake.

If a cached frame changes during repair, wait for the other render to stop before choosing Resume. If a .partial- path appears, keep that file until you verify the finished MP4. Another writer may have claimed the original frame name.

Fremu ikibadilika wakati wa ukarabati, subiri kazi nyingine ya kuunda video ikome kabla ya kuchagua Endelea. Ukiona njia ya faili yenye .partial-, hifadhi faili hiyo hadi uhakiki MP4 iliyokamilika. Kazi nyingine inaweza kuwa imetumia jina la fremu ya awali.

If verification runs out of space, free space on the output drive. For cached exports choose Assemble MP4 again. For a retained direct render retry verification before closing Blender. When moving a project with a relative output path, move the output folder and frame cache with the .blend file.

Ikiwa nafasi haitoshi wakati wa uhakiki, ongeza nafasi kwenye diski ya video. Kwa fremu zilizohifadhiwa, chagua Unganisha MP4 tena. Kwa video ya moja kwa moja iliyohifadhiwa kwa muda, rudia uhakiki kabla ya kufunga Blender. Ukihamisha mradi unaotumia njia inayotegemea eneo la mradi, hamisha folda ya video na fremu pamoja na faili la .blend.

After an interruption during assembly, reopen the saved project and choose Assemble MP4. If the output name is occupied or shared, choose Assemble MP4 copy to reuse the completed frames under a free numbered filename. The project still points to the original output. Check that the frames match your edits before reuse. An interrupted RhythmScape-assembly- folder may contain audio and an incomplete movie. Keep it private and check that no export is running before reviewing it.

Baada ya kukatika kwa kazi ya kuunganisha video, fungua tena mradi uliohifadhiwa kisha chagua Unganisha MP4. Ikiwa jina tayari linatumika, chagua Unganisha nakala ya MP4 ili kutumia fremu zilizokamilika na kuhifadhi nakala yenye nambari. Jina la awali la video katika mradi halibadiliki. Hakikisha fremu zinaendana na mabadiliko yako. Folda ya RhythmScape-assembly- inaweza kuwa na sauti na video isiyokamilika. Ilinde na uhakikishe kuwa hakuna kazi ya kuunda video inayoendelea kabla ya kuikagua.

If the output name is taken, choose Resume frames for copy, then Assemble MP4 copy. If another export takes that number, retry assembly to select the next available number. New frame caches record the packed audio digest, dimensions, frame count and strip types, channels and timing. Older caches lack these checks. Choose New cache after edits for changes to animation, camera, appearance or source visuals. These checks cannot detect every edit.

Jina la video likiwa linatumika, chagua Endelea na fremu za nakala kisha Unganisha nakala ya MP4. Nambari ikichukuliwa, rudia kuunganisha ili kupata nambari nyingine. Hifadhi mpya hukagua sauti, vipimo, idadi ya fremu na mpangilio wa vipande. Hifadhi za zamani hazina ukaguzi huu. Tumia hifadhi mpya ukibadili miondoko, kamera, mwonekano au picha za awali.

New caches check the contents of active Sequencer movie strips. A large source can take time to read. If a movie changes, restore the original or choose New cache after edits. When the source is offline, completed PNGs still support assembly. Restore the movie to render missing frames from it. Older caches cannot verify movie contents. Camera, animation, effects and still-image edits still require a new cache.

Hifadhi mpya hukagua maudhui ya video zinazotumika kwenye Sequencer. Kusoma faili kubwa kunaweza kuchukua muda. Video ikibadilika, rejesha ya awali au chagua hifadhi mpya ya fremu. Video isipatikane, unaweza kuunganisha fremu zote za PNG zilizokamilika. Rejesha video ili kuunda fremu zake zinazokosekana. Hifadhi za zamani haziwezi kukagua maudhui ya video. Tumia hifadhi mpya ukibadili kamera, miondoko, madoido au picha tuli.
