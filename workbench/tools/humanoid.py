# Builds Kinetic's humanoid and exports it for the web and films.
#   blender -b -P tools/humanoid.py
# Joint positions match mountHumanoid in app/robot-models.js: shoulders (+-0.34, 1.6),
# elbows 0.37 below, facing +z, soles on the floor.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

def lofted(mat, sections, x=0.0, z=0.0, steps=36, bevel=.004):
    """A shell along y through rounded sections: (y, half x, half z, squareness, z shift)."""
    bm = bmesh.new()
    rings = []
    for y, hx, hz, n, dz in sections:
        ring = []
        for i in range(steps):
            c, s = math.cos(i * TAU / steps), math.sin(i * TAU / steps)
            ring.append(bm.verts.new(P(x + hx * math.copysign(abs(c) ** (2 / n), c), y, z + dz + hz * math.copysign(abs(s) ** (2 / n), s))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(bm, mat, bevel)

def knuckle(x, y, z, r, length, cap='orange'):
    """A motor joint lying along x."""
    turn('black', [(r, -length / 2), (r, length / 2)], at=(x, y, z), axis=(1, 0, 0), bevel=.008)
    for s in (-1, 1):
        turn('steel', [(r * .72, length / 2), (r * .7, length / 2 + .008), (r * .3, length / 2 + .012)], at=(x, y, z), axis=(s, 0, 0), bevel=.002)
        turn(cap, [(r * .86, length / 2 - .002), (r * .84, length / 2 + .004), (r * .72, length / 2 + .005)], at=(x, y, z), axis=(s, 0, 0), bevel=.001)

start('body')
for s in (-1, 1):
    x = s * .16
    plate('white', (.17, .085, .31), (x, .078, .04), .04)
    plate('rubber', (.182, .036, .33), (x, .019, .04), .014)
    knuckle(x, .16, 0, .058, .11)
    lofted('white', [(.19, .05, .052, 2.4, 0), (.3, .058, .066, 2.6, -.006), (.44, .082, .086, 2.8, -.012), (.55, .072, .076, 2.6, 0), (.6, .055, .058, 2.4, 0)], x)
    hose([(x, .2, -.07), (x, .36, -.11), (x, .56, -.085)], .016, False)
    plate('black', (.05, .17, .012), (x, .4, .081), .005)
    knuckle(x, .62, 0, .075, .14)
    lofted('white', [(.66, .062, .066, 2.4, 0), (.76, .082, .09, 2.8, .006), (.93, .102, .108, 2.8, .004), (1.02, .09, .095, 2.6, 0), (1.06, .066, .07, 2.4, 0)], x)
    turn('glow', [(.1, .945), (.1, .952)], at=(x, 0, .004))
    knuckle(x, 1.08, 0, .085, .14, 'black')
    turn('black', [(.06, 0), (.062, .04), (.04, .06)], at=(s * .255, 1.6, 0), axis=(s, 0, 0), bevel=.006)
plate('black', (.34, .14, .21), (0, 1.115, 0), .055)
lofted('black', [(1.17, .11, .085, 2.4, 0), (1.21, .09, .072, 2.2, 0), (1.24, .112, .088, 2.4, 0), (1.27, .095, .075, 2.2, 0), (1.31, .12, .09, 2.4, 0)])
lofted('white', [(1.29, .135, .095, 2.6, 0), (1.38, .18, .115, 3, .004), (1.52, .245, .15, 3.4, .008), (1.63, .255, .148, 3.6, .004), (1.69, .2, .115, 3, 0), (1.715, .09, .07, 2.4, 0)], bevel=.008)
plate('black', (.2, .125, .03), (0, 1.5, .158), .012)
turn('glow', [(.032, 0), (.028, .006)], at=(0, 1.5, .172), axis=(0, 0, 1), bevel=.001)
turn('steel', [(.042, .006), (.046, .009), (.04, .011)], at=(0, 1.5, .17), axis=(0, 0, 1), bevel=.001)
text('black', 'KINETIC', .036, (0, 1.61, .154), (0, 0, 1))
text('white', 'H1', .03, (0, 1.455, .175), (0, 0, 1))
plate('black', (.22, .25, .05), (0, 1.52, -.15), .02)
for i in range(6):
    plate('rubber', (.15, .012, .008), (0, 1.45 + i * .027, -.177), .003)
turn('black', [(.072, 1.69), (.056, 1.76), (.066, 1.82)], bevel=.004)
for s in (-1, 1):
    hose([(s * .07, 1.68, .05), (s * .095, 1.76, .02), (s * .06, 1.84, -.01)], .012, False)
lofted('white', [(1.76, .05, .052, 2.2, -.012), (1.82, .12, .128, 2.3, -.012), (1.92, .15, .165, 2.3, -.012), (2.03, .128, .14, 2.2, -.014), (2.1, .055, .062, 2, -.016)], bevel=.01)
lofted('visor', [(1.86, .092, .045, 2.6, .112), (1.9, .128, .052, 3, .116), (1.97, .128, .05, 3, .112), (2.0, .1, .04, 2.6, .108)], bevel=.012)
for s in (-1, 1):
    turn('black', [(.062, 0), (.058, .022), (.044, .028)], at=(s * .138, 1.93, -.01), axis=(s, 0, 0), bevel=.004)
    turn('glow', [(.046, .028), (.046, .032)], at=(s * .138, 1.93, -.01), axis=(s, 0, 0))

for side, s in (('l', 1), ('r', -1)):
    start('upper_' + side)  # origin at the shoulder
    turn('orange', [(.096, -.09), (.108, -.03), (.108, .04), (.085, .095)], at=(s * .015, 0, 0), axis=(1, 0, 0), bevel=.012)
    turn('black', [(.06, .095), (.055, .11), (.02, .115)], at=(s * .015, 0, 0), axis=(s, 0, 0), bevel=.003)
    lofted('white', [(-.32, .048, .048, 2.4, 0), (-.25, .055, .058, 2.6, 0), (-.13, .068, .07, 2.8, 0), (-.07, .055, .056, 2.4, 0)])
    plate('black', (.012, .15, .05), (s * .062, -.17, 0), .005)
    start('fore_' + side)  # origin at the elbow
    knuckle(0, 0, 0, .05, .11)
    lofted('white', [(-.3, .036, .038, 2.4, 0), (-.2, .044, .046, 2.6, 0), (-.08, .058, .058, 2.8, 0), (-.04, .046, .048, 2.4, 0)])
    turn('black', [(.038, -.345), (.04, -.31), (.03, -.3)], bevel=.003)
    plate('black', (.078, .085, .036), (0, -.385, 0), .016)
    for f in range(4):
        fx = (f - 1.5) * .019
        for y, h in ((-.447, .038), (-.488, .034), (-.522, .026)):
            plate('white', (.015, h, .02), (fx, y, .003 if y > -.5 else .008), .006)
        turn('black', [(.006, -.468), (.006, -.464)], at=(fx, 0, .004))
    hose([(-s * .036, -.37, .008), (-s * .058, -.405, .022), (-s * .062, -.44, .03)], .011, False)

export('humanoid')
