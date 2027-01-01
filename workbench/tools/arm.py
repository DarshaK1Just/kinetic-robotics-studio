# Builds Kinetic's six-axis arm and exports it for the web.
#   blender -b -P tools/arm.py
# Joint distances must match SHOULDER, UPPER, FORE and FLANGE in app/robot-models.js.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

SHOULDER, UPPER, FORE, FLANGE = 1.044, 1.218, 1.16, 0.365

# Floor plate and pedestal.
start('base')
turn('black', [(.52, 0), (.52, .055), (.49, .085)], bevel=.012)
ring_of_bolts((0, .085, 0), (0, 1, 0), .455, 8, .03, .39)
turn('orange', [(.405, .085), (.41, .13), (.385, .19), (.31, .34), (.29, .52), (.315, .565), (.315, .598)], bevel=.014)
turn('black', [(.325, .598), (.325, .615)], bevel=.004)
plate('black', (.2, .19, .08), (-.34, .22, 0), .025)
for z in (-.09, 0, .09):
    cylinder('steel', .03, .07, (-.46, .22, z), (1, 0, 0))
    cylinder('black', .022, .05, (-.51, .22, z), (1, 0, 0))

# Turntable with shoulder forks and the base-axis motor.
start('yaw')
turn('orange', [(.32, .62), (.335, .65), (.33, .72), (.28, .75)], bevel=.012)
ring_of_bolts((0, .75, 0), (0, 1, 0), .25, 12, .016)
loft('orange', [(.72, -.02, .25, .25, 3.2), (.86, -.05, .24, .27, 3.6), (1.0, -.08, .17, .25, 3.0), (1.06, -.1, .1, .22, 2.4)])
for s in (-1, 1):
    loft('orange', [(.74, 0, .22, .045, 3), (.92, 0, .19, .05, 2.6), (SHOULDER, 0, .18, .05, 2.2), (1.18, 0, .1, .04, 2)]
         ).location = P(0, 0, s * .355)
motor((-.2, .93, -.16), (-1, .18, 0), .12, .2)
plate('steel', (.012, .06, .16), (-.3, .8, .14), .003)

# Nameplates, axis marks, hazard labels and panel seams.
for s in (-1, 1):
    plate('black', (.22, .095, .008), (-.02, .81, s * .405), .003)
    text('white', 'K6-1400', .036, (-.02, .825, s * .411), (0, 0, s))
    text('steel', 'PAYLOAD 10 kg  IP65', .015, (-.02, .785, s * .411), (0, 0, s))
    for dx in (-.115, .075):
        bolt((dx, .81, s * .409), (0, 0, s), .007)
    warning((.125, .93, s * .406), (0, 0, s), .05)

# Upper arm: a single cast link with a raised side rib and dress pack.
start('shoulder')
joint(.29, .62, 'orange')
loft('orange', [(0.02, 0, .2, .17, 2.4), (.2, -.012, .155, .14, 3.4), (.55, -.02, .118, .12, 4.2),
                (.9, -.008, .128, .128, 3.6), (UPPER, 0, .16, .15, 2.2)])
for s in (-1, 1):
    plate('black', (.085, UPPER * .46, .012), (-.014, UPPER * .52, s * .123), .005)
    for y in (.32, .86):
        bolt((-.014, y, s * .129), (0, 0, s), .011)
    text('white', 'KINETIC', .062, (-.014, .59, s * .131), (0, 0, s), (-s, 0, 0))
motor((.07, .06, .3), (0, 0, 1), .11, .15)
hose([(-.17, .1, .17), (-.29, .38, .18), (-.27, .8, .19), (-.2, 1.08, .21), (-.12, UPPER + .06, .25)], .036)
for y in (.42, .86):
    plate('black', (.13, .035, .05), (-.19, y, .165), .008)

# Forearm: counterweighted elbow, slim tube and wrist motors.
start('elbow')
joint(.225, .52, 'orange')
loft('orange', [(-.24, -.09, .09, .13, 2.6), (-.1, -.1, .15, .18, 3.6), (.12, -.06, .17, .18, 3.2),
                (.34, 0, .13, .135, 2.4), (.4, 0, .12, .12, 2)])
for s in (-1, 1):
    motor((-.16, -.04, s * .085), (-1, -.25, 0), .078, .15)
turn('black', [(.128, .38), (.135, .4), (.135, .45), (.128, .47)], bevel=.006)
ring_of_bolts((0, .47, 0), (0, 1, 0), .108, 10, .012)
turn('orange', [(.118, .45), (.125, .5), (.105, .82), (.096, .98), (.108, 1.02), (.108, 1.07), (.085, 1.1)], bevel=.008)
turn('glow', [(.1135, .73), (.1115, .752)])
for s in (-1, 1):
    loft('orange', [(.98, 0, .075, .022, 2.6), (1.08, 0, .085, .028, 2.4), (FORE, 0, .095, .03, 2), (1.24, 0, .06, .022, 2)]
         ).location = P(0, 0, s * .155)
hose([(-.13, -.02, .23), (-.24, .3, .17), (-.18, .66, .14), (-.14, .94, .15), (-.09, FORE - .02, .19)], .029)
plate('steel', (.13, .04, .06), (-.14, .66, .12), .007)

# Wrist and tool flange.
start('wrist')
joint(.128, .27, 'white')
loft('white', [(.04, 0, .095, .095, 2.4), (.16, 0, .085, .085, 2.6), (FLANGE - .07, 0, .072, .072, 2)])
turn('black', [(.08, FLANGE - .075), (.08, FLANGE - .055)], bevel=.004)
turn('steel', [(.098, FLANGE - .055), (.098, FLANGE - .012), (.07, FLANGE)], bevel=.006)
ring_of_bolts((0, FLANGE - .012, 0), (0, 1, 0), .078, 6, .01)

export('arm')
