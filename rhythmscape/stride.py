"""Walking roll in shoe space. Local forward is negative Y."""
from math import cos, sin, pi


def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)


def pitch(moving,q,n,steps,look):
    # Positive X rotation lifts the heel. Settle both feet at the lookout.
    if look:
        return 0. if moving else .26*(1-smooth(look*4))
    if moving:
        lift=.26 if n else 0.
        strike=-.14 if n<steps-1 else 0.
        return lift+(.32-lift)*smooth(q/.22)+(strike-.32)*smooth((q-.22)/.64)
    return (-.14 if n else 0.)*(1-smooth(q/.27))+.26*smooth((q-.59)/.41)


def support(profile,angle):
    """Ground clearance and rolling offset from the actual sole outline."""
    c,s=cos(angle),sin(angle)
    height=-min(y*s+z*c for y,z in profile)
    # Trapezoidal integration of the contact radius limits planted-foot drift.
    offset=-angle*(height+.095)*.5
    return height,offset


def spin_frames(grid, end, energy, low, strength, *, vocals=None, stagger=0):
    """Prefer one musical peak per time window, skipping quiet passages."""
    count = max(1, end // 720)
    peaks = {}
    for f in grid:
        # Reserve 6 frames of stagger, 36 of rotation and 10 of landing.
        if f < 45 or f > end - 65 or energy[f] < .35:
            continue
        if vocals is not None:
            # Mouth arrays start at frame one. Keep the full 36-frame
            # rotation and any group stagger clear of active articulation.
            jaw, lips = vocals
            stop = f + 36 + stagger
            if stop > min(len(jaw), len(lips)):
                continue
            if any(jaw[i] >= .1 or abs(lips[i]) >= .09 for i in range(f-1, stop)):
                continue
        window = (f - 1) * count // end
        score = energy[f] + .5 * strength[f] + .25 * low[f]
        peaks.setdefault(window, []).append((score, f))
    selected = []
    # Resolve competing beats near a boundary in favour of the stronger one.
    for candidates in sorted(peaks.values(), key=lambda rows: max(rows)[0], reverse=True):
        for _, f in sorted(candidates, key=lambda row: -row[0]):
            if all(abs(f - other) > 320 for other in selected):
                selected.append(f)
                break
    return sorted(selected)
