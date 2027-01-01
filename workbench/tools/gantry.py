# Builds Kinetic's Cartesian gantry and exports it for the web and films.
#   blender -b -P tools/gantry.py
# Matches the gantry bench in app/field.js: uprights at x +-1.78 rising from y 0.69,
# rails at y 2.42, carriage origin at y 2.29, and a ram centred 0.44 above the tool mount.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

start('frame')
for x in (-1.78, 1.78):
    s = 1 if x > 0 else -1
    for z in (-.46, .46):
        plate('black', (.12, 1.74, .1), (x, 1.56, z), .014)
        plate('cast' if False else 'black', (.2, .05, .18), (x, .715, z), .008)
        for dx in (-.07, .07):
            for dz in (-.06, .06):
                bolt((x + dx, .742, z + dz), (0, 1, 0), .012)
        plate('steel', (.012, 1.5, .03), (x + s * .063, 1.54, z), .002)
    for y in (1.05, 2.34):
        plate('black', (.085, .08, .86), (x, y, 0), .012)
    hose([(x, 1.1, -.42), (x, 2.3, .42)], .018, False)
    plate('orange', (.17, .2, .98), (x, 2.44, 0), .03)
    for z in (-.38, .38):
        turn('steel', [(.06, 0), (.062, .03), (.03, .04)], at=(x + s * .085, 2.42, z), axis=(s, 0, 0), bevel=.004)
        ring_of_bolts((x + s * .11, 2.42, z), (s, 0, 0), .043, 6, .007)
    warning((x, 1.7, .515), (0, 0, 1), .07)
for z in (-.38, .38):
    plate('steel', (3.5, .115, .11), (0, 2.42, z), .012)
    plate('black', (3.4, .022, .05), (0, 2.49, z), .004)
    for i in range(110):
        plate('steel', (.015, .014, .036), (-1.68 + i * .031, 2.506, z), .002)
# The cable chain that feeds the carriage.
plate('black', (3.3, .02, .12), (0, 2.52, -.52), .004)
for i in range(64):
    plate('rubber', (.04, .06, .1), (-1.6 + i * .045, 2.56, -.52), .008)
text('white', 'KINETIC', .075, (-1.78, 2.44, .5), (0, 0, 1))
text('white', 'G3  GANTRY', .03, (1.78, 2.44, .5), (0, 0, 1))

start('carriage')  # origin 2.29 above the floor
plate('orange', (.42, .19, 1.04), (0, 0, 0), .045)
for z in (-.38, .38):
    for x in (-.17, .17):
        plate('black', (.09, .11, .15), (x, .13, z), .015)
turn('black', [(.085, .095), (.085, .27), (.06, .29)], at=(-.08, 0, .16), bevel=.008)
turn('steel', [(.05, .29), (.05, .33), (.02, .34)], at=(-.08, 0, .16), bevel=.004)
for i in range(8):
    turn('black', [(.094, .12 + i * .018), (.094, .128 + i * .018)], at=(-.08, 0, .16), bevel=.001)
plate('black', (.2, .22, .26), (.08, .09, -.18), .03)
hose([(.08, .2, -.18), (.02, .34, -.38), (0, .3, -.52)], .02)
for z in (-.522, .522):
    text('black', 'X / Y DRIVE', .03, (0, .0, z), (0, 0, 1 if z > 0 else -1))
    for x in (-.17, .17):
        for y in (-.06, .06):
            bolt((x, y, z), (0, 0, 1 if z > 0 else -1), .01)

start('column')  # origin at the tool mount
plate('steel', (.094, .92, .108), (0, .44, 0), .012)
for z in (-.058, .058):
    plate('black', (.03, .86, .01), (0, .45, z), .002)
turn('black', [(.032, .9), (.034, .99), (.018, 1.0)], bevel=.003)
plate('orange', (.15, .12, .15), (0, .03, 0), .025)
hose([(.06, .06, 0), (.13, .4, 0), (.08, .86, 0)], .013)

# The two other gantry layouts on the site: portal() in industrial.js and the bridge in service.js.
def upright(x, z, y0, y1, foot=True):
    plate('black', (.15, y1 - y0, .14), (x, (y0 + y1) / 2, z), .016)
    face = 1 if x > 0 else -1
    plate('steel', (.012, (y1 - y0) * .84, .04), (x + face * .08, (y0 + y1) / 2, z), .002)
    if foot:
        plate('black', (.33, .06, .31), (x, y0 + .04, z), .012)
        for dx in (-.12, .12):
            for dz in (-.11, .11):
                bolt((x + dx, y0 + .072, z + dz), (0, 1, 0), .016)

def beam(y, z, length, size=.2):
    plate('steel', (length, size, size), (0, y, z), .018)
    plate('black', (length - .16, .022, .07), (0, y + size / 2 + .012, z), .004)
    for i in range(int(length / .034)):
        plate('steel', (.016, .016, .05), (-length / 2 + .02 + i * .034, y + size / 2 + .03, z), .002)

start('portal')
for x in (-2.03, 2.03):
    for z in (-.64, 1.02):
        upright(x, z, 0, 2.59)
        turn('yellow', [(.012, 0), (.012, .001)], at=(x, .1, z))
    for y in (.5, 2.5):
        plate('black' if y < 1 else 'orange', (.12 if y < 1 else .29, .1 if y < 1 else .2, 1.9 if y < 1 else 2.13), (x, y, .18), .025)
    hose([(x, .55, -.58), (x, 2.4, .96)], .02, False)
    warning((x, 1.5, 1.095), (0, 0, 1), .08)

start('cross')  # origin at floor level; the beam sits 2.626 up
beam(2.626, 0, 4.36, .21)
for s in (-1, 1):
    plate('orange', (.25, .31, .44), (s * 2.07, 2.68, 0), .04)
    text('white', 'KINETIC', .05, (s * 2.07, 2.68, .226), (0, 0, 1))
    ring_of_bolts((s * 2.07, 2.76, .222), (0, 0, 1), .045, 6, .008)
plate('black', (3.8, .02, .11), (0, 2.76, -.16), .004)
for i in range(70):
    plate('rubber', (.045, .06, .095), (-1.76 + i * .051, 2.8, -.16), .008)

start('head')
plate('orange', (.47, .46, .42), (0, 2.566, .096), .055)
plate('black', (.23, .33, .03), (0, 2.55, .31), .012)
text('white', 'X DRIVE', .035, (0, 2.62, .33), (0, 0, 1))
turn('black', [(.08, 2.8), (.08, 2.96), (.055, 2.98)], at=(-.1, 0, .1), bevel=.008)
for i in range(7):
    turn('black', [(.09, 2.82 + i * .018), (.09, 2.828 + i * .018)], at=(-.1, 0, .1), bevel=.001)
for x in (-.18, .18):
    for y in (2.39, 2.74):
        bolt((x, y, .31), (0, 0, 1), .012)

start('sframe')
for x in (-1.972, 1.972):
    upright(x, -.42, .63, 2.31, False)
    plate('black', (.2, .06, .2), (x, .66, -.42), .01)
    plate('orange', (.33, .25, 1.0), (x, 2.3, -.19), .045)
    warning((x, 1.5, -.34), (0, 0, 1), .06)
for z in (-.42, .236):
    beam(2.31, z, 3.986, .13)
text('white', 'KINETIC', .065, (-1.972, 2.3, .312), (0, 0, 1))

start('slide')  # origin at floor level
plate('orange', (.44, .21, .94), (0, 2.267, -.105), .05)
turn('black', [(.075, 2.37), (.075, 2.52), (.05, 2.54)], at=(-.09, 0, -.05), bevel=.008)
plate('black', (.18, .14, .22), (.08, 2.43, -.28), .025)
for x in (-.18, .18):
    for y in (2.2, 2.33):
        bolt((x, y, .366), (0, 0, 1), .011)

export('gantry')
