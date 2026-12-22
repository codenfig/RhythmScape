# Studio 1.1 acceptance checklist

- [x] Export a packed soundtrack with a complete video. Reject corrupt cached frames, allow retry after failed encoding and preserve existing outputs.
- [ ] Test direct and resumable export on Blender 4.5 LTS EEVEE, including interruption, timing, audio sync and portrait output.
- [x] Add dependency checks and setup help and short preview.
- [x] Add progress and ETA for resumable frames.
- [ ] Benchmark Intel Mac settings.
- [ ] Verify English and Swahili controls and thumbnails, wardrobe, character appearance, dance and lip sync in rendered clips.
- [ ] Test semantic lyric direction and multiple locations per song with manual overrides.
- [ ] Document code and asset redistribution rights, attribution and installation. Obtain real user test evidence before claiming readiness.
- [ ] Validate a single current Full ZIP on clean installations and check backward compatibility.

## Resume here

Start from current main. Next verify the progress UI on Blender 4.5 EEVEE and benchmark Intel Mac settings. tests/progress.py verified Blender 4.3.2 frame writes, resume and simulated cancellation. Run tests/preview.py in Blender background mode like recovery.py. Its portrait encode uses a sequencer color strip and packed audio. Nested scene cancellation is simulated. Actual nested EEVEE rendering and Whisper transcription remain unverified. Run tests/recovery.py as described in its docstring with FFmpeg and ffprobe available. The first check covers a synthetic frame sequence and packed WAV in Blender 4.3.2, including a simulated FFmpeg failure. It does not establish EEVEE compatibility. Test direct export separately.

## Distribution review

The 1.0.0 package contained Python sources, documentation, 15 WebP backgrounds and 20 thumbnails. No license file or per-image provenance record was found in the archive. Establish authorship, source, license, attribution and redistribution permission for each asset, including thumbnail derivatives. Verify rights to adapted festival code and packaging terms before sale. External programs and model weights need their own review. No customer testing evidence recorded. Seek feedback on installation, first export and recovery from users of Intel Macs and Blender 4.5.

Run python release_check.py before a sale. ASSETS.csv records one digest per bundled image. Review each creator, source, license, evidence reference and attribution before marking its status reviewed. Keep private contracts outside Git. Include the applicable code license and notices under rhythmscape/LICENSE and rhythmscape/NOTICE.md after authorization. python build.py --commercial enforces this documentation check only. It cannot establish legal rights, product quality or platform compatibility. The ordinary build remains for development.
