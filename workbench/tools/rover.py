# Builds Kinetic's autonomous mobile robot and exports it for the web and films.
#   blender -b -P tools/rover.py
# Reference size, scaled by makeRover in app/robot-models.js:
#   length 1.16, width 0.786, top 0.478, wheel radius 0.151. The hull's origin is its underside.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

L, W, R, WX, WZ = 1.16, 0.786, 0.151, 0.34, 0.383
BOTTOM = R * 0.55
H = 0.478 - BOTTOM

def slab(mat, y0, y1, length, width, corner=.09, bevel=.014, steps=10):
    """A body layer: a rectangle with round plan corners, extruded upwards."""
    bm = bmesh.new()
    outline = []
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            outline.append((cx * (length / 2 - corner) + corner * math.cos(a), cz * (width / 2 - corner) + corner * math.sin(a)))
    low = [bm.verts.new(P(x, y0, z)) for x, z in outline]
    high = [bm.verts.new(P(x, y1, z)) for x, z in outline]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(low)))
    bm.faces.new(high)
    return finish(bm, mat, bevel)

start('body')
slab('black', 0, H * .4, L * .985, W * .85, .07, .025)
slab('orange', H * .42, H - .045, L, W * .83, .1, .035)
slab('black', H - .05, H - .018, L * .93, W * .79, .085, .006)
slab('steel', H - .018, H - .004, L * .84, W * .66, .06, .004)
for x in (-.36, -.12, .12, .36):
    for z in (-.18, .18):
        turn('black', [(.018, H - .006), (.018, H - .001), (.012, H)], at=(x, 0, z), bevel=.001)
for end in (-1, 1):
    plate('visor', (.02, H * .3, W * .56), (end * (L / 2 - .002), H * .56, 0), .008)
    for z in (-.2, .2):
        plate('glow' if end > 0 else 'white', (.008, .02, .12), (end * (L / 2 + .01), H * .56, z * W), .003)
    plate('rubber', (.05, .05, W * .74), (end * (L / 2 - .008), .03, 0), .02)
    turn('black', [(.018, 0), (.018, .008), (.01, .012)], at=(end * (L / 2 + .008), H * .56, 0), axis=(end, 0, 0), bevel=.001)
for s in (-1, 1):
    z = s * W * .417
    plate('glow', (L * .3, .01, .006), (0, H * .46, z), .002)
    text('white', 'KINETIC', .052, (-.02, H * .7, s * (W * .415 + .002)), (0, 0, s))
    text('black', 'M3  AMR', .022, (.22, H * .68, s * (W * .415 + .002)), (0, 0, s))
    warning((-.24, H * .68, s * (W * .415 + .002)), (0, 0, s), .045)
    turn('yellow', [(.034, 0), (.034, .012), (.022, .016)], at=(-.4, H * .68, z), axis=(0, 0, s), bevel=.002)
    turn('orange', [(.022, .012), (.026, .03), (.018, .036)], at=(-.4, H * .68, z), axis=(0, 0, s), bevel=.003)
    for i in range(7):
        plate('black', (.012, .06, .006), (.34 + i * .022, H * .2, s * (W * .425)), .002)
    for x in (-.52, -.18, .18, .52):
        bolt((x, H * .5, s * W * .416), (0, 0, s), .007)
# Lidar on the front corner, camera pair on the nose, e-stop and status beacon at the rear.
lx, lz = L / 2 - .05, W / 2 - .06
turn('black', [(.062, -.005), (.062, .02), (.048, .028)], at=(lx, .03, lz), bevel=.004)
turn('visor', [(.05, .028), (.052, .07), (.044, .078)], at=(lx, .03, lz), bevel=.004)
turn('glow', [(.054, .046), (.054, .052)], at=(lx, .03, lz))
turn('black', [(.052, .078), (.052, .092), (.03, .1)], at=(lx, .03, lz), bevel=.004)
plate('black', (.03, .045, .13), (L / 2 + .002, H * .8, 0), .01)
for z in (-.035, .035):
    turn('visor', [(.014, 0), (.015, .008), (.009, .012)], at=(L / 2 + .016, H * .8, z), axis=(1, 0, 0), bevel=.001)

# A wheel that reads the same from both sides; makeRover scales it to each radius.
start('wheel')
turn('rubber', [(R * .64, -.052), (R * .86, -.06), (R * .98, -.045), (R, -.02), (R, .02), (R * .98, .045), (R * .86, .06), (R * .64, .052)], axis=(0, 0, 1), bevel=.004)
for i in range(22):
    a = i * TAU / 22
    hose([(R * .99 * math.cos(a), R * .99 * math.sin(a), -.046), (R * 1.015 * math.cos(a + .07), R * 1.015 * math.sin(a + .07), 0),
          (R * .99 * math.cos(a), R * .99 * math.sin(a), .046)], .006, False)
turn('black', [(R * .64, -.052), (R * .6, -.056), (R * .6, .056), (R * .64, .052)], axis=(0, 0, 1), bevel=.002)
for s in (-1, 1):
    turn('steel', [(R * .56, .05), (R * .56, .06), (R * .3, .064), (R * .24, .056)], axis=(0, 0, s), bevel=.002)
    turn('orange', [(R * .2, .06), (R * .18, .074), (R * .07, .078)], axis=(0, 0, s), bevel=.003)
    ring_of_bolts((0, 0, s * .063), (0, 0, s), R * .4, 6, .007)

# Wheel arches, used by films only; the site keeps its own.
start('arches')
for x in (-WX, WX):
    for s in (-1, 1):
        for a in (-.01, .022):
            hose([(x + R * 1.17 * math.cos(math.pi * i / 16), R + R * 1.17 * math.sin(math.pi * i / 16), s * (WZ + a)) for i in range(17)], .02, False)

export('rover')
