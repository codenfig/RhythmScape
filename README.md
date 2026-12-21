[Download RhythmScape 0.7.0 for Blender](https://github.com/codenfig/RhythmScape/raw/main/RhythmScape-0.7.0.zip)

# RhythmScape 0.7.0 — music-driven festival

Install the ZIP intact via Blender Preferences → Add-ons → Install from Disk. Disable or remove older RhythmScape versions first and restart Blender after upgrading. Requires Blender 4.3–4.5 and FFmpeg. Uses Blender's bundled NumPy. No online services, separate rigs or project files required.

1. Save your work and switch to Object Mode. In the 3D View press N and select RhythmScape.
2. Select a local MP3 or WAV of at least ten seconds. Analyze music estimates the tempo. For half-time or double-time errors, switch off Detect tempo and specify a steady BPM.
3. Choose Follow music, Gentle sway, Side steps or Bounce. Use 13 spectators for the complete cast including five drummers and eight dancers. Optional intro accepts 30 fps video at the 720p output setting. Its sound is ignored. Keep that file available. Leave ten seconds or more of music after the opening.
4. Choose a fresh writable MP4 path. For Intel Macs start with 720p, one sample, fewer spectators and a short track. Select Generate and render MP4 for direct export. Generation blocks Blender while it bakes poses. Rendering a full song can take hours. Esc interrupts rendering and direct MP4 export cannot resume.
5. For editing first, instead use Generate music video. Preview the master scene in Video Editing and edit rigs in the separate Festival scene. Save a new .blend. Return to the master before Render Animation. To change music or settings, generate a new project from the panel. Each generation creates new scenes. Check Blender output settings before rerendering to avoid overwriting existing movies.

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
