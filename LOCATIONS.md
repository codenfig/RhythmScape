# Multiple locations in one song

Full 1.1.9 includes Change location in the master panel. For a single switch and optional return, choose the second Festival scene there and click Create location edit. Use the companion below for theme mapping or additional cuts.
This optional Blender script runs alongside Full 1.1.8. It needs prepared scenes in one project. Save a backup first.

1. Build two videos using the same audio, intro length, aspect and performance settings. Choose different templates. In Story mode turn off automatic template selection to keep your choices. Rename the two **Festival** scenes Lake and Town. Keep both in the file. Use the same character and wardrobe on each if continuity matters.
2. Activate the first **Music video** master. In Blender's Text Editor create a text called `locations.json`. Paste the following example for a song longer than 30 seconds with no intro.

```json
{"themes":{"Rain":"Lake","Love":"Town"},"cuts":{"601":"Town","901":"Lake"}}
```

3. Remove the themes entry for a non-Story project. Cuts are one-based master frames including the intro. Theme changes follow storyboard shots. A manual cut wins at the same frame and lasts until the next mapped shot or cut. Unmapped passages continue in the current scene. Use at least two distinct locations.
4. Open locations.py in the Text Editor and run it. Inspect the new Locations master and scrub across each marker. Save the project. Use the generated master's export controls. Rebuilding from song settings makes a separate single-location video.

The new master shares concert scenes and audio with the originals. It has a separate output path and recovery ID. Changes inside a shared concert affect every edit using it. Cuts preserve local song time but cannot guarantee matching poses or lighting. Check playback and available memory before a long render.
