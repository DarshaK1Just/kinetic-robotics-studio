# Builds Kinetic's field robot: the rugged outdoor carrier.
#   blender -b -P tools/field.py
# Same reference size as rover.py so makeRover can use either.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

L, W, R, WX, WZ = 1.16, 0.786, 0.151, 0.34, 0.383
H = 0.478 - R * 0.55

def side_body(mat, outline, z0, z1, bevel=.014):
    """A side profile of (x, y) points pushed across from z0 to z1."""
    bm = bmesh.new()
    a = [bm.verts.new(P(x, y, z0)) for x, y in outline]
    b = [bm.verts.new(P(x, y, z1)) for x, y in outline]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(a)))
    bm.faces.new(b)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, mat, bevel)

start('body')
side_body('black', [(-.55, .03), (.5, .03), (.58, .12), (.55, .2), (-.57, .2), (-.6, .1)], -.3, .3, .02)
side_body('orange', [(-.57, .17), (.55, .17), (.5, H - .06), (.36, H - .012), (-.5, H - .012), (-.58, H - .1)], -.31, .31, .03)
plate('black', (.86, .016, .56), (-.06, H - .006, 0), .004)
for x in (-.42, -.26, -.1, .06, .22):
    plate('steel', (.05, .008, .52), (x, H + .002, 0), .002)
for s in (-1, 1):
    text('white', 'KINETIC', .06, (-.1, .245, s * .313), (0, 0, s))
    text('black', 'F4  FIELD', .025, (.25, .235, s * .313), (0, 0, s))
    warning((-.38, .235, s * .313), (0, 0, s), .05)
    hose([(-.56, .21, s * .33), (-.5, H - .01, s * .34), (.34, H - .01, s * .34), (.52, .21, s * .33)], .017, False)
    for x in (-.5, -.2, .1, .4):
        bolt((x, .13, s * .303), (0, 0, s), .01)
    for i in range(6):
        plate('black', (.014, .07, .008), (.34 + i * .024, .11, s * .305), .002)
    # Headlights and tail lights.
    turn('black', [(.045, 0), (.048, .035), (.038, .045)], at=(.525, .235, s * .19), axis=(1, 0, 0), bevel=.003)
    turn('white', [(.032, .045), (.022, .053)], at=(.525, .235, s * .19), axis=(1, 0, 0), bevel=.002)
    plate('glow', (.01, .03, .08), (-.582, .24, s * .2), .003)
hose([(.6, .05, -.28), (.66, .09, -.2), (.66, .09, .2), (.6, .05, .28)], .022, False)
turn('yellow', [(.03, 0), (.03, .02), (.018, .03)], at=(-.55, H - .1, 0), axis=(-1, 0, 0), bevel=.003)

start('wheel')
turn('rubber', [(R * .62, -.062), (R * .82, -.072), (R * .9, -.055), (R * .9, .055), (R * .82, .072), (R * .62, .062)], axis=(0, 0, 1), bevel=.004)
for i in range(16):  # chevron lugs
    a = i * TAU / 16
    for s in (-1, 1):
        hose([(R * .93 * math.cos(a), R * .93 * math.sin(a), s * .066), (R * .96 * math.cos(a + .2), R * .96 * math.sin(a + .2), 0)], .0105, False)
turn('black', [(R * .62, -.062), (R * .56, -.066), (R * .56, .066), (R * .62, .062)], axis=(0, 0, 1), bevel=.002)
for s in (-1, 1):
    turn('orange', [(R * .52, .06), (R * .52, .072), (R * .3, .078), (R * .22, .064)], axis=(0, 0, s), bevel=.003)
    turn('steel', [(R * .19, .07), (R * .16, .09), (R * .06, .095)], axis=(0, 0, s), bevel=.003)
    ring_of_bolts((0, 0, s * .077), (0, 0, s), R * .39, 8, .007)

start('arches')  # mudguards and sensor mast, for films
for x in (-WX, WX):
    for s in (-1, 1):
        for a in (-.055, -.02, .015, .05):
            hose([(x + R * 1.2 * math.cos(math.pi * (.08 + .84 * i / 14)), R + R * 1.2 * math.sin(math.pi * (.08 + .84 * i / 14)), s * (WZ + a)) for i in range(15)], .019, False)
turn('steel', [(.022, H), (.018, H + .42)], at=(-.48, 0, 0), bevel=.002)
plate('black', (.09, .07, .2), (-.48, H + .45, 0), .02)
for z in (-.06, .06):
    turn('visor', [(.022, 0), (.022, .012), (.014, .018)], at=(-.432, H + .45, z), axis=(1, 0, 0), bevel=.002)
turn('black', [(.05, H + .49), (.052, H + .53), (.04, H + .55)], at=(-.48, 0, 0), bevel=.004)
turn('glow', [(.054, H + .505), (.054, H + .512)], at=(-.48, 0, 0))

export('field')
