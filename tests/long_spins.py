"""Check late-song turns and staggered landing on an even 120 BPM grid."""
import math
import os
import sys
import bpy

sys.path.insert(0, os.getcwd())
import rhythmscape as rs
from rhythmscape.stride import spin_frames

rs.register()
end = 2160
grid = list(range(1, end+1, 15))
energy = [1.] * (end+1)
strength = dict.fromkeys(grid, 1.)
assert spin_frames(grid, end, energy, energy, strength) == [46, 721, 1441]
assert spin_frames(grid, end, [.1]*(end+1), energy, strength) == []
assert spin_frames([44,45,2095,2096], end, energy, energy,
                   dict.fromkeys([44,45,2095,2096], 1.)) == [45,2095]
strength.update({706:1.5, 721:2., 2086:2., 2101:3.})
assert spin_frames(grid, end, energy, energy, strength) == [46,721,2086]
s = bpy.context.scene
rs.stage.build(s, grid, end, 0, False, energy, energy, list(strength.values()),
               'STEP','STAG',character='LUMI')
roots = [s.objects['Pop crew • %02d'%i].parent for i in range(5,13)]
def angles(frame):
    s.frame_set(frame)
    return [r.rotation_euler.z for r in roots]
base = angles(1)
for n, cue in enumerate((46,721,2086)):
    for frame, turns in ((cue-10,n),(cue+52,n+1),(cue+59,n+1)):
        assert all(abs(a-b-turns*math.tau)<.001 for a,b in zip(angles(frame),base)), frame
assert all(abs(a-b-3*math.tau)<.001 for a,b in zip(angles(end),base))
print('PASS 24 turns, quiet passages, boundary conflicts and final headings')
rs.unregister()
