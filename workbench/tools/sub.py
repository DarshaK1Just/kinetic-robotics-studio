# Builds Kinetic's underwater inspection robot and exports it for the web and films.
#   blender -b -P tools/sub.py
# Parts match makeSubmarine in app/robot-models.js: body, and a duct and rotor about y.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kit import *

start('body')
plate('orange', (.8, .17, .46), (0, .14, 0), .075)
plate('black', (.6, .012, .38), (-.02, .228, 0), .004)
for x in (-.22, -.08, .06, .2):
    turn('steel', [(.022, .228), (.022, .238), (.012, .242)], at=(x, 0, .13), bevel=.002)
    turn('steel', [(.022, .228), (.022, .238), (.012, .242)], at=(x, 0, -.13), bevel=.002)
plate('black', (.56, .2, .34), (-.03, -.03, 0), .065)
turn('steel', [(.102, -.1), (.108, -.08), (.102, -.06)], at=(.24, -.03, 0), axis=(1, 0, 0), bevel=.003)
turn('steel', [(.1, -.06), (.1, .1)], at=(.24, -.03, 0), axis=(1, 0, 0), bevel=.006)
turn('visor', [(.09, .1), (.084, .13), (.062, .155), (.03, .168), (.004, .172)], at=(.24, -.03, 0), axis=(1, 0, 0), bevel=.004)
turn('black', [(.108, .095), (.112, .11), (.104, .122)], at=(.24, -.03, 0), axis=(1, 0, 0), bevel=.003)
ring_of_bolts((.352, -.03, 0), (1, 0, 0), .1, 8, .007)
turn('black', [(.098, .1), (.098, -.3)], at=(0, -.03, 0), axis=(1, 0, 0), bevel=.008)
for s in (-1, 1):
    text('white', 'KINETIC', .06, (-.08, .145, s * .232), (0, 0, s))
    text('black', 'U2  ROV', .024, (.17, .13, s * .232), (0, 0, s))
    warning((-.3, .135, s * .232), (0, 0, s), .045)
    hose([(-.46, .2, s * .25), (-.5, -.1, s * .25), (-.34, -.23, s * .25), (.34, -.23, s * .25), (.5, -.1, s * .25), (.46, .2, s * .25)], .027)
    for x in (-.3, .3):
        hose([(x, -.23, s * .25), (x, .07, s * .22)], .016, False)
    turn('black', [(.056, -.05), (.06, .02), (.05, .045)], at=(.43, .13, s * .17), axis=(1, 0, 0), bevel=.005)
    turn('glow', [(.04, .045), (.028, .055)], at=(.43, .13, s * .17), axis=(1, 0, 0), bevel=.002)
    for i in range(12):
        a = i * TAU / 12
        plate('steel', (.06, .007, .007), (.41, .13 + .06 * math.sin(a), s * .17 + .06 * math.cos(a)), .001)
    # Manipulator: shoulder, two links and a two-finger claw.
    hose([(.37, -.13, s * .075), (.48, -.17, s * .08), (.58, -.205, s * .06)], .016, False)
    for x, y, z in ((.38, -.135, s * .076), (.48, -.17, s * .08)):
        turn('orange', [(.026, -.02), (.026, .02)], at=(x, y, z), axis=(0, 0, 1), bevel=.004)
    for t in (-1, 1):
        hose([(.575, -.205, s * .058), (.62, -.215 + t * .028, s * .054), (.66, -.22 + t * .006, s * .05)], .006, False)
hose([(-.38, .2, 0), (-.62, .36, .04), (-.82, .62, -.03), (-.9, 1.0, 0)], .016)
turn('yellow', [(.03, .22), (.032, .27), (.02, .28)], at=(-.38, 0, 0), bevel=.003)

start('duct')  # about y
def hoop(mat, r, y, thick):
    hose([(r * math.cos(k * TAU / 32), y, r * math.sin(k * TAU / 32)) for k in range(33)], thick, False)

hoop('black', .128, 0, .02)
for y in (-.02, .02):
    hoop('black', .132, y, .016)
hoop('glow', .128, .04, .0045)
for i in range(3):
    a = i * TAU / 3
    hose([(0, -.03, 0), (.115 * math.cos(a), -.03, .115 * math.sin(a))], .008, False)

start('rotor')
turn('steel', [(.028, -.035), (.032, .01), (.018, .04), (.003, .048)], bevel=.002)
for i in range(4):
    a = i * TAU / 4
    bm = bmesh.new()
    rows = []
    for k in range(7):
        u = k / 6
        r, half, pitch = .025 + u * .075, .018 + .018 * math.sin(math.pi * (.2 + u * .6)), .55 - .25 * u
        row = []
        for c, t in ((-1, 0), (0, .004), (1, 0), (0, -.002)):
            along = c * half * math.cos(pitch)
            row.append(bm.verts.new(P(r * math.cos(a) - along * math.sin(a), c * half * math.sin(pitch) + t, r * math.sin(a) + along * math.cos(a))))
        rows.append(row)
    for low, high in zip(rows, rows[1:]):
        for j in range(4):
            bm.faces.new((low[j], low[(j + 1) % 4], high[(j + 1) % 4], high[j]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish(bm, 'yellow', .001)

export('sub')
