# Studio 1.1 acceptance checklist

- [x] Export a packed soundtrack with a complete video. Reject corrupt cached frames, allow retry after failed encoding and preserve existing outputs.
- [ ] Test direct and resumable export on Blender 4.5 LTS EEVEE, including interruption, timing, audio sync and portrait output.
- [x] Add dependency checks and setup help and short preview.
- [x] Add progress and ETA for resumable frames.
- [x] Add opt-in Light and Automatic profiles and test their caps without mutating settings.
- [ ] Benchmark Intel Mac settings.
- [ ] Verify English and Swahili controls and thumbnails, wardrobe, character appearance, dance and lip sync in rendered clips.
- [ ] Test semantic lyric direction and multiple locations per song with manual overrides.
- [ ] Document code and asset redistribution rights, attribution and installation. Obtain real user test evidence before claiming readiness.
- [ ] Validate a single current Full ZIP on clean installations and check backward compatibility.

## Resume here

1.1.17 • Linux Blender 4.3.2 extracted installer passed tests/recovery.py (corruption, short streams, retry, no overwrite), tests/preview.py (including simulated Darwin modes), tests/timing.py and installer rollback. Direct Create MP4 remains separate. Next inspect direct render completion and cancellation handling without blocking the Blender UI. Test actual 4.5 EEVEE Intel Mac performance and long-track verification cost. Real music timing, visual review and 37 distribution checks remain open.

1.1.16 • Linux Blender 4.3.2 extracted installer passed four concurrent tests/preview.py runs alongside recovery and timing. Failed draft injection left existing files intact. Previous intermittent failure did not recur and its cause remains unknown. Next test final MP4 validation, device diagnostics and Swahili failure messages. Real song sync, visual review, Intel Mac 4.5 EEVEE evidence and 37 distribution checks remain open.

1.1.15 • Run python tests/timing.py and RS_AUDIO_TEST=1 blender -b --factory-startup --python-exit-code 1 -P tests/drums.py. Linux Blender 4.3.2 extracted build passed 200 MP3-driven hits. Synthetic WAV and MP3 tests reduced worst nearest beat error from nine frames to one. First concurrent preview failed after frame 91 with a generic error, then passed alone and in a concurrent rerun with improved diagnostics. Cause unknown. Next stress preview finalization and inspect real music timing and side views. No real song file available in checkout. Verify Blender 4.5 EEVEE and Intel Mac hardware, 37 documentation checks outstanding.

1.1.14 • Run blender -b --factory-startup --python-exit-code 1 -P tests/drums.py both normally and with RS_RIG=1. Linux Blender 4.3.2 extracted ZIP passed 50 strikes per mode with absolute palm-bottom ray distance under 0.11 mm and expected two-frame resonance. Synthetic beat grid only. Rigify, contact, recovery, preview and installer passed. Next inspect side views of claps and drum motion, check real music timing, and test Blender 4.5 EEVEE on Intel Mac. 37 distribution documentation checks pending.

1.1.13 • Run RS_STYLE=SHUFFLE blender -b --factory-startup --python-exit-code 1 -P tests/contact.py with CLAP, BOUNCE and STEP too. Linux Blender 4.3.2 passed all four 120-frame Lumi sequences without Rigify and CLAP with RS_RIG=1. Checks measure lateral hand extents and Fabric versus Thigh surface intersections. Rigify Journey, preview, recovery and installer passed. Next visually review fast hand orientation and side silhouettes, check drum strikes, and validate on 4.5 EEVEE Intel Mac. 37 distribution checks remain open.

1.1.12 • Run RS_LEAD=MIRA blender -b --factory-startup --python-exit-code 1 -P tests/rigify.py and repeat with FINN and LUMI. Linux Blender 4.3.2 extracted installer passed all three runs. Zero evaluated Gala Fabric versus Thigh triangle overlaps in 540 sampled frames. Prior Mira baseline had overlaps on 180 of 180 frames, including hidden seams. Preview, recovery and installer regression tests passed. Next check high-energy steps, hand contact, non-Rigify clothing and wardrobe transitions visually. Still need Blender 4.5 EEVEE and Intel Mac evidence and 37 distribution checks.

1.1.11 • RS_PORTRAITS=out blender -b --factory-startup --python-exit-code 1 -P tests/wardrobe.py renders isolated Finn at frame 18. Linux Blender 4.3.2 Cycles, 4 samples. Reviewed Trail sleeves, Gala thigh breakthrough corrected at that pose, custom Sport colors. Mock bilingual labels, preview, recovery and installer checks passed. Next check multiple poses, all leads and Rigify walking for clipping, then real 4.5 EEVEE and Intel Mac benchmarks. wardrobe.jpg contains these three test renders outside the installer. Asset permissions remain pending.

1.1.10 • Linux Blender 4.3.2. tests/preview.py checks a 60-frame portrait draft and simulated cancellation with five scene strips, one temporary concert copy. tests/locations.py decodes six synthetic Cycles frames spanning both cuts. tests/recovery.py verifies H.264/AAC retry. Next measure peak RAM with actual two-concert projects on Intel Mac 4.5 EEVEE, inspect wardrobe continuity, and verify bilingual UI. No wall-time or RAM savings measured. 37 documentation checks still pending.

1.1.9 • Tested the extracted Full ZIP with tests/locations.py on Linux Blender 4.3.2 using synthetic Cycles frames. Installer rollback passed. Next check the panel visually and test actual two-concert EEVEE playback and preview memory on 4.5. Confirm both projects use identical music and wardrobe manually. The selector validates timing and aspect but does not compare sound files. Keep locations.py companion and rhythmscape/locations.py assembly logic aligned. Rights review still open.

2026-12-23 • See LOCATIONS.md for the optional companion. Blender 4.3.2 Linux Cycles synthetic frame checks at 5–8 cover intro offset, themed switch, manual return and continuous local animation. Mock panel and three outfit meshes passed. Full 1.1.8 rebuilt locally. Next verify real multi-concert playback and preview memory, matching wardrobes, rendered appearance and export on Blender 4.5 EEVEE before integrating into the panel.

2026-12-23 • Packaging checkpoint. Run python tests/installer.py and python build.py from a full checkout. A local 1.1.8 rebuild from GitHub files passed archive checks and extracted add-on registration on Linux Blender 4.3.2. Recovery passed. All 35 image digests matched but rights reviews, LICENSE and NOTICE.md remain open. Commercial build correctly refused. No runtime change or remote ZIP replacement. Next run the wardrobe and multi-location checks below on 4.5 EEVEE.

Start from current main. Next verify wardrobe renders and panel layout visually, localize remaining status and dropdown text, and test multiple environments. tests/wardrobe.py checks the panel with a mock layout and builds the three outfit meshes. Blender 4.5 EEVEE progress UI and Intel Mac benchmarking remain open.

Run tests/profile.py with Blender background mode and factory defaults. In one sequential Blender 4.3.2 Linux run with a synthetic six-second portrait project, Custom (16 samples, 13 spectators) had 543564 mesh vertices and Light (4 samples, 4 spectators) had 462851. Build times were 54.04 and 116.57 seconds respectively in the same process with both projects retained. This is not a render speed measurement. No speedup established.

For hardware validation save separate masters from the same song and seed, one per profile, with identical resolution. On Blender 4.5 LTS on an Intel Mac run each in a fresh process with blender -b project.blend --python-exit-code 1 -P tests/benchmark.py. Compare repeated runs in alternating order. Record Mac model, GPU, RAM, OS, Blender version, timing, visible aliasing and errors. The script measures concert frames without encoding. Verify complete MP4 playback, progress UI and cancellation separately.
 tests/progress.py verified Blender 4.3.2 frame writes, resume and simulated cancellation. Run tests/preview.py in Blender background mode like recovery.py. Its portrait encode uses a sequencer color strip and packed audio. Nested scene cancellation is simulated. Actual nested EEVEE rendering and Whisper transcription remain unverified. Run tests/recovery.py as described in its docstring with FFmpeg and ffprobe available. The first check covers a synthetic frame sequence and packed WAV in Blender 4.3.2, including a simulated FFmpeg failure. It does not establish EEVEE compatibility. Test direct export separately.

## Distribution review

The 1.0.0 package contained Python sources, documentation, 15 WebP backgrounds and 20 thumbnails. No license file or per-image provenance record was found in the archive. Establish authorship, source, license, attribution and redistribution permission for each asset, including thumbnail derivatives. Verify rights to adapted festival code and packaging terms before sale. External programs and model weights need their own review. No customer testing evidence recorded. Seek feedback on installation, first export and recovery from users of Intel Macs and Blender 4.5.

Run python release_check.py before a sale. ASSETS.csv records one digest per bundled image. Review each creator, source, license, evidence reference and attribution before marking its status reviewed. Keep private contracts outside Git. Include the applicable code license and notices under rhythmscape/LICENSE and rhythmscape/NOTICE.md after authorization. python build.py --commercial enforces this documentation check only. It cannot establish legal rights, product quality or platform compatibility. The ordinary build remains for development.
