# Builds Kinetic's assistive arm: soft-cornered, slow and made to sit beside a person.
#   blender -b -P tools/assist.py
# base: shoulder axis 0.429 above its origin. upper: 0.986 along +x. fore: 0.96 along +x.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

def tube(mat, sections, steps=36, bevel=.006):
    """A padded link along x: (x, half y, half z)."""
    bm = bmesh.new()
    rings = []
    for x, hy, hz in sections:
        ring = []
        for i in range(steps):
            c, s = math.cos(i * TAU / steps), math.sin(i * TAU / steps)
            ring.append(bm.verts.new(P(x, hy * math.copysign(abs(c) ** .75, c), hz * math.copysign(abs(s) ** .75, s))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, mat, bevel)

def hinge(r, half):
    turn('white', [(r, -half), (r * 1.05, -half * .4), (r * 1.05, half * .4), (r, half)], axis=(0, 0, 1), bevel=.016)
    for s in (-1, 1):
        turn('orange', [(r * .82, half), (r * .78, half + .012), (r * .62, half + .013)], axis=(0, 0, s), bevel=.002)
        turn('black', [(r * .62, half + .004), (r * .58, half + .018), (r * .2, half + .022)], axis=(0, 0, s), bevel=.004)

start('base')
turn('black', [(.34, 0), (.34, .03), (.3, .055)], bevel=.008)
turn('white', [(.28, .05), (.27, .15), (.2, .21), (.13, .25), (.115, .36)], bevel=.01)
turn('glow', [(.283, .07), (.283, .082)])
turn('orange', [(.138, .235), (.135, .265), (.118, .27)], bevel=.004)
text('black', 'KINETIC', .04, (0, .13, .276), (0, 0, 1))
turn('yellow', [(.05, .2), (.052, .235), (.03, .248)], at=(.17, 0, .12), bevel=.006)

for name, length, thick in (('upper', .986, .1), ('fore', .96, .086)):
    start(name)
    hinge(thick * 1.6, thick * 1.35)
    tube('white', [(.08, thick * .78, thick * .82), (.2, thick, thick), (length * .55, thick * 1.08, thick * .96), (length - .2, thick * .86, thick * .9), (length - .08, thick * .7, thick * .74)], bevel=.012)
    tube('rubber', [(length * .34, thick * 1.1, thick * 1.02), (length * .38, thick * 1.14, thick * 1.05), (length * .68, thick * 1.08, thick), (length * .72, thick * 1.02, thick * .95)], bevel=.008)
    for s in (-1, 1):
        text('black', 'KINETIC CARE' if name == 'upper' else 'A2', thick * .42, (length * .24, 0, s * thick * 1.02), (0, 0, s))
    turn('orange', [(thick * .9, 0), (thick * .88, .018)], at=(length - .14, 0, 0), axis=(1, 0, 0), bevel=.002)

start('wrist')
hinge(.095, .09)
turn('white', [(.062, .05), (.058, .13)], axis=(0, -1, 0), bevel=.012)
turn('glow', [(.064, .1), (.064, .108)], axis=(0, -1, 0))

start('post')
turn('black', [(.3, 0), (.3, .03), (.24, .05)], bevel=.008)
turn('white', [(.19, .045), (.15, .1), (.14, .32), (.2, .35)], bevel=.012)
turn('orange', [(.153, .2), (.151, .225), (.14, .23)], bevel=.003)

export('assist')
