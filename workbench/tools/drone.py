# Builds Kinetic's inspection drone and exports it for the web and films.
#   blender -b -P tools/drone.py
# Parts match makeDrone in app/robot-models.js: body, boom (1 unit along x), pod and rotor.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

def shell(mat, sections, steps=40, bevel=.006):
    """A cast body along x through rounded sections: (x, centre y, half y, half z, squareness)."""
    bm = bmesh.new()
    rings = []
    for x, cy, hy, hz, n in sections:
        ring = []
        for i in range(steps):
            c, s = math.cos(i * TAU / steps), math.sin(i * TAU / steps)
            ring.append(bm.verts.new(P(x, cy + hy * math.copysign(abs(c) ** (2 / n), c), hz * math.copysign(abs(s) ** (2 / n), s))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finish(bm, mat, bevel)

start('body')
shell('orange', [(-.31, .04, .025, .07, 2.5), (-.24, .05, .058, .14, 3), (-.05, .056, .072, .17, 3.5), (.14, .05, .064, .155, 3.5), (.28, .032, .036, .1, 3), (.32, .022, .018, .06, 2.5)])
shell('black', [(-.29, -.01, .03, .09, 3), (-.18, -.035, .055, .165, 4), (.14, -.035, .055, .165, 4), (.27, -.012, .032, .09, 3)])
plate('black', (.22, .05, .16), (-.05, .14, 0), .02)
for i in range(5):
    plate('rubber', (.018, .006, .12), (-.12 + i * .034, .167, 0), .002)
turn('white', [(.04, .135), (.04, .165), (.028, .175)], at=(.11, 0, 0), bevel=.004)
for s in (-1, 1):
    turn('black', [(.005, .13), (.004, .25), (.009, .26)], at=(-.2, 0, s * .06), bevel=.001)
    text('white', 'KINETIC', .038, (-.02, .058, s * .172), (0, 0, s))
    warning((-.18, .045, s * .152), (0, 0, s), .028)
    # Landing skids.
    hose([(-.2, -.2, s * .17), (.2, -.2, s * .17)], .012, False)
    for x in (-.12, .12):
        hose([(x, -.06, s * .11), (x * 1.08, -.2, s * .17)], .009, False)
# Nose sensors and the gimbal camera underneath.
plate('visor', (.03, .05, .12), (.315, .025, 0), .012)
for z in (-.035, .035):
    turn('black', [(.018, 0), (.019, .012), (.012, .016)], at=(.322, .025, z), axis=(1, 0, 0), bevel=.001)
    turn('visor', [(.011, .016), (.009, .019)], at=(.322, .025, z), axis=(1, 0, 0))
turn('black', [(.035, -.09), (.035, -.115), (.018, -.125)], at=(.13, 0, 0), bevel=.003)
plate('black', (.018, .075, .014), (.13, -.15, .052), .004)
plate('white', (.09, .08, .082), (.14, -.165, 0), .028)
turn('black', [(.034, 0), (.036, .022), (.028, .028)], at=(.184, -.165, 0), axis=(1, 0, 0), bevel=.002)
turn('visor', [(.025, .028), (.018, .034)], at=(.184, -.165, 0), axis=(1, 0, 0), bevel=.002)

start('boom')
turn('black', [(.022, 0), (.019, .5), (.017, 1)], axis=(1, 0, 0), bevel=.002)
for x in (.08, .9):
    turn('steel', [(.025, x), (.025, x + .03)], axis=(1, 0, 0), bevel=.002)

start('pod')
turn('black', [(.034, -.05), (.058, -.044), (.068, -.012), (.066, .03), (.052, .046)], bevel=.005)
turn('steel', [(.05, .046), (.05, .062), (.022, .07)], bevel=.003)
for i in range(18):
    a = i * TAU / 18
    plate('steel', (.006, .03, .006), (.066 * math.cos(a), .008, .066 * math.sin(a)), .001)

start('rotor')
turn('steel', [(.022, -.018), (.022, .014), (.008, .026)], bevel=.002)
for s in (-1, 1):
    bm = bmesh.new()
    rings = []
    for i in range(13):
        u = i / 12
        r = .018 + u * .245
        chord = .016 + .036 * math.sin(math.pi * min(1, u * .82 + .1))
        pitch = .42 - .3 * u
        ring = []
        for j, (c, t) in enumerate(((-.5, 0), (-.1, .0045), (.5, 0), (-.1, -.0025))):
            ring.append(bm.verts.new(P(s * r, .008 + c * chord * math.sin(pitch) + t, s * c * chord * math.cos(pitch))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish(bm, 'black', .001)

export('drone')
