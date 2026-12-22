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
