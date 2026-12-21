# RhythmScape 0.9.1 beta

[Download Core 0.9.0](https://github.com/codenfig/RhythmScape/raw/main/RhythmScape-Core-0.9.0.zip) · [Download Full 0.9.1](https://github.com/codenfig/RhythmScape/raw/main/RhythmScape-Full-0.9.1.zip)

In Full 0.9.1, open the 3D Viewport sidebar with N and choose RhythmScape → Video template. Select a landscape from the list or press F3 and search for RhythmScape: Choose Video Template. Clear Your landscape to restore the bundled image, then build a new project.

All 21 template selections were tested in Blender 4.3.2 in background mode. Blender 4.5 compatibility and full-song performance still need verification.

## Choose one installer

Core includes the procedural festival and requires your own image for scenic presets. Full includes 20 scenic presets with artwork. Both install as RhythmScape. Use only one at a time. To replace a preset backdrop, choose Your landscape and select a 16:9 JPG, PNG or WebP without visible animals. The new image is packed into the generated project. Its lighting, foreground and wildlife follow the preset. Clear the field to restore bundled artwork in Full. Use only assets authorized for your intended distribution.

Build a 30 fps music video in Blender. Analysis runs locally. The scenic backgrounds combine panoramic artwork with animated 3D foregrounds. Test framing in the intended aspect ratio before committing to a long render.

## First video

1. Install FFmpeg with libx264 and AAC support. Make ffmpeg available on PATH and restart Blender. On macOS the add-on also checks common Homebrew and MacPorts paths.
2. Disable and remove previous RhythmScape versions. Restart Blender and use Preferences → Add-ons → Install from Disk with the intact ZIP. Enable RhythmScape. Save your current project and switch to Object Mode.
3. In the 3D Viewport press N and open RhythmScape. Select an MP3 or WAV of at least 10 seconds. Choose Analyze music. If tempo is doubled or halved, turn off Detect tempo and enter 60–200 BPM.
4. Choose a template and performance. Try a 360 draft with one sample and zero extra spectators. Choose a new MP4 filename in a writable folder. Optional intros require landscape 720p and 30 fps. Intro sound is ignored. Keep the source clip available and allow at least ten seconds of music after the intro.
5. Build editable project creates a master with the packed song and a separate Festival scene for the rigs. Save a new .blend. Generation can temporarily block Blender. Changes to the setup panel apply to the next build. Each build creates new scenes.
6. For direct export choose Build + direct MP4 instead. This starts a fresh build. Direct exports cannot resume. Never rerun Blender's standard animation command over an existing movie.

## Long renders

From the generated master use the Active project panel. Save the .blend before starting. Render or resume frames writes RGB PNGs beside the MP4 in a unique folder. The disk estimate shows uncompressed RGB size. Leave additional room for the movie and temporary audio. Keep this folder and the original path intact.

Press Esc to interrupt rendering. Open the same saved master and choose Render or resume frames again. The add-on skips complete files and moves interrupted or wrong-size frames aside. It checks PNG signatures, dimensions and end markers. It cannot detect every form of corruption or scene change. After editing camera, animation or materials use New cache after edits and save again. Do not render two copies into one folder.

When frames are finished, choose Assemble MP4. This step blocks the UI while FFmpeg encodes H.264 and AAC at 48 kHz with a 320 kbps target. It uses the original packed song directly. For edited sound, fades or time changes use Blender's native movie export from a fresh master. If encoding is interrupted, move the partial MP4 before retrying. Check playback before manually deleting the cache.

## Canvas

Landscape is 16:9, portrait is 9:16 and square is 1:1. The resolution number sets the short edge. Portrait and square favor the center and may crop side performers. Use 1080 for a 1080 × 1920 vertical export. The original panoramic artwork has limited detail at UHD. For limited hardware start small. High sample counts and long songs may take hours.

The music tracker estimates local pulse, bass and intensity. Dance movement, alternating drum strokes, camera cuts, spins and color accents use that analysis. The add-on retains the original character designs, costumes and stage from scene_video. It does not interpret lyrics or copy choreography from a recording. Sparse, highly irregular or syncopated audio may need a manual tempo. FFmpeg decodes analysis audio locally. Blender packs the original sound and exports H.264/AAC at 30 fps.

## Video templates

Select a Video template before generation. Ngorongoro Dawn is the default. A thumbnail previews the source artwork. All twenty scenic templates use the supplied images on a curved distant backdrop, with animated 3D layers in front. Buildings and distant waterfalls in the artwork stay still. The selection applies to the concert for the duration of the track. An optional intro video plays before the concert. Choose Original Pop Festival for the original procedural environment. Generate again to switch settings. Existing projects are unaffected.

- Cottage Falls, Deer Hollow, Stone Cottage Stream, Trento Alpine Bridge and Forest Rapids add a dimensional cascade and moving spray.
- Emerald Lake, Golden Cliffs, Castle Shore, Blossom Harbor, White Cliffs, Turquoise Village and Mountain Fjord have travelling waves, ripples and moving sailboats.
- Alpine Meadow and Lavender Sunset have windblown flower beds. Lavender Sunset adds rows of lavender.
- Mini templates use lower-detail crops of the six-panel reference. The others use the individual 1672 × 941 images. The output size setting controls render dimensions, not the resolution of the distant artwork.
- The selected image is packed into the generated project. Install the ZIP via Blender so the image files are extracted alongside the scripts.
- Golden Valley Lookout, Apple Orchard Valley and Trento Golden Sunset include windborne petals. All six new valley stages include split rail fences.

## Tanzania series
Ngorongoro Dawn, Kilimanjaro Falls and Baobab Sunset feature the supplied artwork on a curved panorama, optional beat-lit stage edges, animated fireflies and original opening camera moves. Crater and savanna stages use animated grasses and umbrella trees. Falls adds moving tropical plants, foreground spray and stream ripples. Clouds and the main waterfall belong to the fixed artwork. To change the view select a new template and generate a new scene.
Performer close-ups is on by default. It adds portrait framing, backlighting and depth of field. Turn it off before generating to use wider stage views and lower render overhead.

## Choreography and animals
Circular stage is off by default, including the rim lights. Enable it before generating if you want the decorated floor. Existing scenes are unchanged.

Follow music plans a performance every eight beats from the local tempo, bass, intensity and accents. The cast can pause, sway, step, bounce, clap, wave or alternate call-and-response gestures. The routine is stored on the Festival scene as the routine custom property. Manual dance modes are also available. This is musical analysis, not lyric interpretation. Similar sections can share moves.

Ngorongoro Dawn, Baobab Sunset and Deer Hollow use a reframed portion of the panoramic art to exclude the painted animals. The generated 3D herd walks across the clearing once near the beginning of the video. A brief tracking shot follows the lead animal. Walking uses staggered steps, planted feet, joint bending and secondary head and tail movement independent of the beat.

## Secondary motion in 0.9

Choose Body and clothing and Wind strength before building a project. Both default to 1. Try 0.6 for a gentle response. At zero body response the original choreography is used without garment or body springs. Zero wind holds vegetation still. Motion from the character still moves fabric. These settings affect newly generated scenes.

Jump height follows musical energy and available airtime. A gravity arc lifts both feet with the hips, followed by knee compression. The torso follows weight shifts through a damped spring. The drummers retain strike targets. Garment motion uses four baked shape keys per performer for tops, skirts or trousers, sleeves, cuffs and lace detail. Hard shoes, accessories and headgear stay rigged. The grass, wildflowers and tropical leaves use spatially varied gust and crosswind curves pinned at ground level.

These are reduced-order dynamics, without full cloth collisions, body contacts with grass or a ragdoll solver. Check intense poses for intersections. The generated curves and shape keys are editable on the Festival scene. No external physics cache is required. Increased sampling uses extra memory on long songs. To change settings rebuild the scene. After manual edits choose a new frame cache.
