# Builds the welding cell around the arm: torch, fixture table and surroundings.
#   blender -b -P tools/cell.py
# Positions must match app/welding.js: the weld seam sits at y 0.92 above the
# table at x 1, and the torch tip is 0.606 below the wrist point.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *
import random

random.seed(7)

def material(name, color, rough, metal=0.0, glow=0.0):
    m = MATS.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    if glow:
        n.inputs['Emission Color'].default_value = (*color, 1)
        n.inputs['Emission Strength'].default_value = glow
    MATS[name] = m

material('orange', (.9, .14, .008), .32, .2)
material('white', (.75, .77, .8), .35, .1)
material('black', (.012, .013, .016), .45, .3)
material('steel', (.42, .45, .49), .3, .9)
material('rubber', (.006, .006, .007), .85)
material('glow', (1, .22, .02), .5, 0, 2.0)
material('cast', (.06, .068, .08), .52, .75)
material('milled', (.52, .54, .57), .42, .85)
material('copper', (.62, .27, .1), .28, 1)
material('brass', (.65, .45, .13), .3, 1)
material('red', (.42, .012, .008), .38, .25)
material('yellow', (.9, .45, .01), .45, .15)
material('curtain', (.11, .014, .007), .33)
material('wall', (.022, .026, .033), .7, .35)
material('argon', (.018, .09, .055), .35, .4)
material('lamp', (.8, .9, 1), .5, 0, 3.0)
material('screen', (.02, .35, .45), .2, 0, 1.4)

def slot(mat, x, y, z, w, d):
    plate(mat, (w, .004, d), (x, y, z), 0)

def sheet(mat, x0, x1, y0, y1, z, depth, folds):
    """A hanging curtain: a pleated sheet that flares towards the floor."""
    nx, ny = int(folds * 10), 10
    bm = bmesh.new()
    rows = []
    for j in range(ny + 1):
        v = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx
            wave = math.sin(u * folds * TAU) * depth * (1.15 - .45 * v) + math.sin(u * folds * 2.3 + v * 3) * depth * .25
            row.append(bm.verts.new(P(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + wave)))
        rows.append(row)
    for low, high in zip(rows, rows[1:]):
        for i in range(nx):
            bm.faces.new((low[i], low[i + 1], high[i + 1], high[i]))
    finish(bm, mat)

# ---- Torch, in wrist coordinates (tip at y -0.606). ----
start('torch')
turn('black', [(.104, -.115), (.112, -.13), (.112, -.17), (.096, -.185)], bevel=.005)
ring_of_bolts((0, -.118, 0), (0, 1, 0), .088, 6, .009)
turn('steel', [(.082, -.185), (.088, -.2), (.088, -.225), (.07, -.236)], bevel=.004)
turn('black', [(.07, -.236), (.076, -.25), (.076, -.31), (.058, -.345)], bevel=.006)
for y in (-.262, -.28, -.298):
    turn('rubber', [(.08, y - .005), (.08, y + .005)], bevel=.002)
turn('brass', [(.05, -.345), (.052, -.36), (.036, -.375), (.03, -.43)], bevel=.004)
turn('black', [(.034, -.43), (.036, -.445), (.03, -.47)], bevel=.003)
turn('copper', [(.046, -.47), (.048, -.485), (.046, -.545), (.03, -.575), (.024, -.575), (.022, -.55)], bevel=.003)
turn('brass', [(.012, -.545), (.009, -.592)], bevel=.001)
cylinder('milled', .0028, .018, (0, -.598, 0), (0, 1, 0))
hose([(-.08, .1, -.1), (-.22, .06, -.11), (-.25, -.16, -.07), (-.16, -.28, -.02), (-.06, -.33, 0)], .022, False)
hose([(-.05, .1, .11), (-.18, .02, .12), (-.17, -.18, .07), (-.07, -.23, .02)], .012)

# ---- Fixture table, in table coordinates. ----
start('table')
# Thick machined top with a hole grid, side apron and levelling feet.
plate('cast', (2.1, .09, 1.25), (0, .742, 0), .012)
plate('cast', (2.04, .11, .05), (0, .645, .59), .008)
plate('cast', (2.04, .11, .05), (0, .645, -.59), .008)
for s in (-1, 1):
    plate('cast', (.05, .11, 1.13), (s * .995, .645, 0), .008)
for i in range(21):
    for z in (-.53, -.43, .43, .53):
        x = -.975 + i * .0975
        turn('steel', [(.022, .785), (.022, .789)], at=(x, 0, z), steps=20)
        turn('rubber', [(.015, .788), (.015, .7905)], at=(x, 0, z), steps=20)
    turn('rubber', [(.016, -.002), (.016, .002)], at=(-.975 + i * .0975, .645, .616), axis=(0, 0, 1), steps=16)
for x in (-.88, .88):
    for z in (-.48, .48):
        plate('black', (.12, .52, .12), (x, .44, z), .014)
        plate('cast', (.17, .03, .17), (x, .69, z), .006)
        turn('steel', [(.032, .075), (.032, .18)], at=(x, 0, z))
        turn('black', [(.06, .165), (.06, .19)], at=(x, 0, z), steps=6, bevel=.004)
        turn('rubber', [(.105, 0), (.11, .025), (.07, .075)], at=(x, 0, z), bevel=.006)
for z in (-.48, .48):
    plate('black', (1.66, .07, .06), (0, .27, z), .01)
for x in (-.88, .88):
    plate('black', (.06, .07, .9), (x, .27, 0), .01)
plate('cast', (1.64, .025, .84), (0, .315, 0), .005)
for i in range(9):
    slot('rubber', -.68 + i * .17, .33, 0, .06, .62)
# The two plates being welded, on parallels, with run-off tabs and tack welds.
for s in (-1, 1):
    plate('milled', (1.76, .132, .312), (0, .854, s * .164), .02)
    for x in (-.5, 0, .5):
        plate('steel', (.09, .02, .34), (x, .777, s * .17), .003)
    plate('milled', (.09, .05, .1), (s * .93, .895, 0), .006)
for x in (-.86, .86):
    for i in range(5):
        turn('steel', [(.014 - i * .0012, .914), (.008, .928 - i * .001)], at=(x - .012 * i * (1 if x > 0 else -1), 0, 0), steps=16, bevel=.002)
# Four horizontal-handle toggle clamps.
for s in (-1, 1):
    for x in (-.73, .73):
        plate('steel', (.19, .022, .16), (x, .797, s * .47), .004)
        for dx in (-.065, .065):
            for dz in (-.048, .048):
                bolt((x + dx, .808, s * .47 + dz), (0, 1, 0), .011)
        for dx in (-.045, .045):
            plate('milled', (.014, .2, .09), (x + dx, .91, s * .455), .004)
            plate('milled', (.012, .05, .24), (x + dx * .72, .99, s * .365), .012)
            cylinder('black', .016, .02, (x + dx * 1.18, .985, s * .45), (1, 0, 0))
        cylinder('steel', .012, .14, (x, .985, s * .45), (1, 0, 0))
        plate('milled', (.06, .038, .11), (x, .995, s * .225), .008)
        turn('steel', [(.011, .925), (.011, 1.05)], at=(x, 0, s * .215), steps=20)
        for y in (.972, 1.018):
            turn('black', [(.025, y), (.025, y + .016)], at=(x, 0, s * .215), steps=6, bevel=.002)
        turn('rubber', [(.026, .92), (.03, .935), (.022, .95)], at=(x, 0, s * .215), bevel=.003)
        plate('milled', (.04, .03, .12), (x, 1.03, s * .47), .006)
        hose([(x, 1.03, s * .5), (x, 1.075, s * .56), (x, 1.085, s * .6)], .012, False)
        hose([(x, 1.083, s * .595), (x, 1.09, s * .65), (x, 1.095, s * .71)], .026, False)
        turn('black', [(.012, -.005), (.012, .005)], at=(x, 1.095, s * .715), axis=(0, 0, s))
# Earth clamp and its cable down to the floor.
plate('copper', (.1, .022, .05), (1.01, .8, .3), .004)
plate('yellow', (.14, .03, .055), (1.08, .835, .3), .012)
hose([(1.12, .82, .3), (1.22, .6, .34), (1.2, .12, .42), (1.45, .03, .3), (1.9, .03, -.5), (2.3, .04, -1.4)], .022, False)

# ---- Surroundings, in scene coordinates. ----
start('cell')
# Back wall panels, steel frame and extraction duct.
for i in range(-6, 7):
    x = i * 1.24
    plate('wall', (1.22, 4.6, .08), (x, 2.3, -4.04), .02)
    plate('black', (.11, 4.6, .16), (x - .62, 2.3, -3.94), .012)
    plate('cast', (.2, .02, .2), (x - .62, .012, -3.94), .004)
    for dx in (-.065, .065):
        bolt((x - .62 + dx, .024, -3.87), (0, 1, 0), .013)
for h in (.14, 3.5):
    plate('cast', (16, .12, .1), (0, h, -3.92), .015)
turn('milled', [(.19, -7.6), (.19, 7.6)], at=(0, 3.92, -3.62), axis=(1, 0, 0))
for i in range(-6, 7):
    turn('steel', [(.205, -.025), (.205, .025)], at=(i * 1.24, 3.92, -3.62), axis=(1, 0, 0), bevel=.005)
# Welding curtains on rings along a rail, open behind the table.
cylinder('steel', .024, 15.4, (0, 2.92, -3.62), (1, 0, 0))
for x0, x1, folds in ((-6.2, -4.15, 7), (-2.75, -1.05, 6), (1.15, 2.75, 6), (4.15, 6.2, 7)):
    sheet('curtain', x0, x1, .09, 2.86, -3.62, .052, folds)
    for i in range(folds + 1):
        turn('steel', [(.036, -.006), (.04, 0), (.036, .006)], at=(x0 + (x1 - x0) * i / folds, 2.9, -3.62), axis=(1, 0, 0), steps=24)
# Light battens.
for x in (-4.96, -2.48, 0, 2.48, 4.96):
    plate('black', (1.06, .11, .17), (x, 3.28, -3.78), .025)
    plate('lamp', (.96, .03, .02), (x, 3.25, -3.69), .008)
# Welding power source on a trolley, with panel, dials and coiled leads.
def power(x):
    plate('black', (.86, .07, .62), (x, .16, -2.3), .02)
    for dx in (-.34, .34):
        for dz in (-.27, .27):
            turn('rubber', [(.085, -.035), (.095, -.02), (.095, .02), (.085, .035)], at=(x + dx, .095, -2.3 + dz), axis=(1, 0, 0), bevel=.005)
    plate('red', (.72, .96, .56), (x, .69, -2.3), .06)
    plate('black', (.62, .34, .025), (x, .95, -2.015), .012)
    plate('screen', (.2, .09, .008), (x - .14, 1.01, -1.998), .004)
    for dx, y in ((.09, 1.01), (.21, 1.01), (-.16, .87), (0, .87), (.16, .87)):
        turn('milled', [(.034, 0), (.032, .028), (.018, .036)], at=(x + dx, y, -2.002), axis=(0, 0, 1), bevel=.004)
        plate('rubber', (.006, .03, .004), (x + dx, y + .014, -1.964), 0)
    for i in range(9):
        plate('black', (.46, .022, .02), (x, .32 + i * .042, -2.015), .007)
    for dx in (-.24, .24):
        turn('brass', [(.038, 0), (.038, .04), (.022, .05)], at=(x + dx, .74, -2.02), axis=(0, 0, 1), bevel=.004)
    hose([(x - .34, 1.18, -2.3), (x - .34, 1.3, -2.3), (x, 1.34, -2.3), (x + .34, 1.3, -2.3), (x + .34, 1.18, -2.3)], .024, False)
    # Wire spool on top.
    for dz in (-.09, .09):
        turn('black', [(.17, -.012), (.17, .012)], at=(x, 1.52, -2.38 + dz), axis=(0, 0, 1), bevel=.004)
    turn('copper', [(.135, -.08), (.14, 0), (.135, .08)], at=(x, 1.52, -2.38), axis=(0, 0, 1))
    turn('steel', [(.04, -.11), (.04, .11)], at=(x, 1.52, -2.38), axis=(0, 0, 1), bevel=.006)
    plate('cast', (.06, .22, .04), (x, 1.27, -2.5), .008)

power(-3.45)
hose([(-3.21, .74, -1.94), (-3.0, .2, -1.6), (-2.5, .035, -1.4), (-1.9, .035, -1.7), (-1.35, .2, -1.35), (-1.3, .1, -.7)], .028, False)
hose([(-3.69, .74, -1.94), (-3.9, .15, -1.5), (-3.4, .035, -.9), (-2.2, .035, -.75), (-1.5, .07, -.35)], .02, False)
# Shielding gas cylinders with regulators, on a chained stand.
for x in (3.28, 3.72):
    turn('argon', [(.15, .03), (.17, .07), (.17, 1.28), (.15, 1.38), (.09, 1.45), (.05, 1.47), (.05, 1.52)], at=(x, 0, -2.45), bevel=.008)
    turn('white', [(.172, 1.13), (.172, 1.27)], at=(x, 0, -2.45), bevel=.003)
    turn('brass', [(.035, 1.52), (.035, 1.6), (.02, 1.62)], at=(x, 0, -2.45), bevel=.004)
    for dx in (-.065, .065):
        turn('milled', [(.048, -.02), (.052, 0), (.048, .022)], at=(x + dx, 1.57, -2.44), axis=(0, 0, 1), bevel=.004)
        turn('white', [(.038, .022), (.038, .025)], at=(x + dx, 1.57, -2.44), axis=(0, 0, 1))
hose([(3.28, 1.58, -2.39), (3.1, 1.3, -2.1), (2.9, .3, -2.0), (2.4, .04, -1.7)], .011, False)
plate('black', (.98, .05, .46), (3.5, .025, -2.45), .012)
for h in (.62, 1.06):
    hose([(3.06, h, -2.62), (3.1, h, -2.3), (3.5, h - .05, -2.25), (3.9, h, -2.3), (3.94, h, -2.62)], .012, False)
for x in (3.06, 3.94):
    plate('cast', (.05, 1.18, .05), (x, .61, -2.64), .01)
# Fume extraction arm reaching over the back of the table.
turn('cast', [(.16, 0), (.16, .05), (.09, .08), (.08, 1.5)], at=(2.25, 0, -1.55), bevel=.012)
def flex(points, r):
    hose(points, r, True)
flex([(2.25, 1.55, -1.55), (2.22, 2.0, -1.5), (2.08, 2.35, -1.35)], .09)
turn('milled', [(.12, -.07), (.12, .07)], at=(2.08, 2.38, -1.33), axis=(1, 0, 1), bevel=.012)
flex([(2.02, 2.4, -1.28), (1.7, 2.34, -.98), (1.45, 2.12, -.82)], .085)
turn('orange', [(.31, 1.86), (.29, 1.9), (.15, 2.02), (.1, 2.12), (.09, 2.16)], at=(1.4, 0, -.78), bevel=.012)
turn('rubber', [(.31, 1.845), (.325, 1.86), (.31, 1.875)], at=(1.4, 0, -.78))
# Safety light tower and a hazard-striped kick rail.
turn('black', [(.035, 0), (.035, 1.75)], at=(-2.62, 0, -1.72), bevel=.004)
turn('black', [(.12, 0), (.12, .03)], at=(-2.62, 0, -1.72), bevel=.006)
for i, mat in enumerate(('red', 'yellow', 'glow')):
    turn(mat, [(.062, 1.75 + i * .095), (.062, 1.835 + i * .095)], at=(-2.62, 0, -1.72), bevel=.01)
turn('black', [(.066, 2.035), (.04, 2.07)], at=(-2.62, 0, -1.72), bevel=.006)
plate('black', (5.4, .11, .05), (0, .07, -3.05), .01)
for i in range(27):
    plate('yellow', (.1, .112, .052), (-2.6 + i * .2, .07, -3.05), .004)

export('cell')
