# Builds Kinetic's four-legged inspection robot and exports it for the web and films.
#   blender -b -P tools/quad.py
# Joint positions must match mountQuadruped in app/robot-models.js (LEG 0.38).
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

LEG = 0.38

def shell(mat, sections, steps=44, bevel=.008):
    """A cast body along x through rounded-rectangle sections: (x, centre y, half y, half z, squareness)."""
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

def moved(offset, build):
    before = len(PARTS[part_name])
    build()
    for o in PARTS[part_name][before:]:
        o.location = P(*offset)

part_name = 'body'
start(part_name)
shell('orange', [(-.45, .045, .055, .11, 3), (-.41, .045, .095, .16, 4), (-.2, .05, .11, .172, 5), (.2, .05, .11, .172, 5),
                 (.38, .045, .095, .16, 4), (.43, .04, .06, .12, 3)])
shell('black', [(-.34, -.045, .04, .13, 3), (-.29, -.05, .062, .182, 5), (.27, -.05, .062, .182, 5), (.32, -.045, .04, .13, 3)])
plate('black', (.46, .045, .22), (-.05, .17, 0), .018)
for x in (-.24, -.18, -.12, -.06, 0):
    plate('rubber', (.022, .008, .16), (x, .195, 0), .003)
shell('orange', [(.42, .06, .075, .105, 3), (.47, .065, .1, .14, 4), (.58, .065, .092, .132, 4), (.615, .065, .07, .11, 3)])
plate('visor', (.018, .095, .215), (.617, .072, 0), .008)
for z in (-.06, .06):
    turn('black', [(.026, 0), (.028, .012), (.02, .018)], at=(.622, .072, z), axis=(1, 0, 0), bevel=.002)
    turn('glow', [(.013, .018), (.012, .021)], at=(.622, .072, z), axis=(1, 0, 0))
turn('black', [(.085, .19), (.085, .225), (.062, .235)], at=(-.22, 0, 0), bevel=.005)
turn('visor', [(.064, .235), (.066, .285), (.055, .29)], at=(-.22, 0, 0), bevel=.004)
turn('steel', [(.068, .29), (.068, .308), (.04, .318)], at=(-.22, 0, 0), bevel=.005)
ring_of_bolts((-.22, .226, 0), (0, 1, 0), .073, 8, .006)
turn('black', [(.04, .19), (.042, .24), (.03, .252)], at=(.17, 0, 0), bevel=.004)
turn('visor', [(.028, .252), (.022, .27)], at=(.17, 0, 0), bevel=.003)
for s in (-1, 1):
    text('white', 'KINETIC', .058, (-.02, .072, s * .1735), (0, 0, s))
    text('black', 'Q4  INSPECTION', .02, (-.02, .022, s * .1735), (0, 0, s))
    warning((.22, .05, s * .1735), (0, 0, s), .045)
    for x in (-.17, .16):
        bolt((x, .105, s * .165), (0, 0, s), .008)
    for i in range(6):
        plate('black', (.012, .055, .006), (-.3 + i * .022, .05, s * .17), .002)
    hose([(-.3, .15, s * .11), (-.2, .215, s * .125), (.12, .215, s * .125), (.25, .15, s * .11)], .01, False)
    hose([(.4, .1, s * .1), (.44, .175, s * .08), (.5, .15, s * .06)], .007)
    for x in (.33, -.33):
        moved((x, 0, s * .19), lambda: joint(.1, .11, 'black'))

for name, x, z in (('FL', .33, -.2), ('FR', .33, .2), ('RL', -.33, -.2), ('RR', -.33, .2)):
    side = 1 if z > 0 else -1
    part_name = 'thigh_' + name
    start(part_name)
    joint(.085, .1, 'orange')
    loft('orange', [(-LEG, 0, .036, .028, 2.4), (-.29, .004, .04, .03, 3), (-.14, .008, .062, .043, 3.4), (-.03, 0, .068, .046, 2.6), (0, 0, .05, .04, 2)], 32)
    plate('black', (.035, .2, .012), (.012, -.18, side * .045), .005)
    bolt((.012, -.1, side * .052), (0, 0, side), .008)
    bolt((.012, -.26, side * .052), (0, 0, side), .008)
    part_name = 'calf_' + name
    start(part_name)
    joint(.052, .09, 'black')
    loft('black', [(-LEG + .04, 0, .018, .018, 2), (-.24, -.006, .022, .02, 2.6), (-.1, -.012, .036, .027, 3), (0, 0, .034, .03, 2)], 28)
    hose([(-.045, -.01, side * .03), (-.052, -.15, side * .026), (-.026, -.3, side * .022)], .006, False)
    turn('steel', [(.027, -LEG + .045), (.03, -LEG + .065), (.022, -LEG + .075)], bevel=.003)
    turn('rubber', [(.012, -LEG - .032), (.032, -LEG - .024), (.046, -LEG + .008), (.038, -LEG + .038), (.022, -LEG + .048)], bevel=.006)

export('quad')
