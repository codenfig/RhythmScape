# RhythmScape Studio

## 1.1.0 Commercial Beta • 2026-12-22

- Verify PNG chunk checksums and dimensions before resuming or assembling cached frames.
- Encode the resumable export in a temporary directory. Publish the finished movie without replacing a file that appeared during encoding.
- Add a Blender integration test covering damaged cache recovery, failed encodes, retries, packed sound and output collisions.
- Commercial review is pending. See CHECKPOINT.md for acceptance checks and remaining work.
