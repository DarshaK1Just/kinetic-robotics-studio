"""The welding cell and the fabrication hall around it."""
import math
import random
import bpy
from mathutils import Matrix, Vector as V
import geo, kinematics as K, materials as M

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
R = random.Random(7)
TABLE = (1.04, 0.0, K.SEAM_Z - .012)          # top surface of the fixture table


def beam(name, a, b, depth, width, mat, bevel=.004):
    """Steel I-section between two points."""
    a, b = V(a), V(b)
    d = b - a
    q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
    mid = (a + b) / 2
    for off, size in (((0, 0, depth / 2), (d.length, width, .016)), ((0, 0, -depth / 2), (d.length, width, .016)), ((0, 0, 0), (d.length, .012, depth))):
        geo.box(name, size, mid + q @ V(off), mat, bevel if max(size[1:]) > .03 else 0, q)


def hall(mats):
    floor, block, sheet, steel = mats['floor'], mats['block'], mats['sheet'], mats['structure']
    geo.box('floor', (22, 20, .1), (2, 0, -.05), floor, 0)
    for x, y, sx, sy in ((2, 9.6, 22, .25), (2, -9.6, 22, .25), (12.6, 0, .25, 19), (-8.6, 0, .25, 19)):
        geo.box('wall_low', (sx, sy, 2.6), (x, y, 1.3), block, .004)
        geo.box('wall_high', (sx * .999 if sx > 1 else .1, sy * .999 if sy > 1 else .1, 4.4), (x, y, 4.8), sheet, 0)
    for x in (-8.3, -4, 0.3, 4.6, 8.9, 12.3):
        for y in (-9.25, 9.25):
            geo.box('column', (.2, .016, 7), (x, y, 3.5), steel)
            for dy in (-.14, .14):
                geo.box('column_flange', (.22, .016, 7), (x, y + dy, 3.5), steel)
            geo.box('column_foot', (.36, .44, .025), (x, y, .012), steel)
        beam('rafter', (x, -9.4, 6.906), (x, 9.4, 6.906), .22, .14, steel)
        beam('tie', (x, -9.4, 5.5), (x, 9.4, 5.5), .1, .1, steel)
        for k in range(12):
            y0, y1 = -9.4 + 18.8 * k / 12, -9.4 + 18.8 * (k + 1) / 12
            geo.cyl('brace', (x, y0, 5.5 if k % 2 else 6.82), (x, y1, 6.82 if k % 2 else 5.5), .03, steel, 10, 0)
    for y in (-4.5, 0, 4.5):                                   # purlins that carry the lamps
        beam('purlin', (-8.4, y, 6.74), (12.4, y, 6.74), .1, .09, steel)
    for y in (-8.6, 8.6):
        beam('crane_rail', (-8.4, y, 4.7), (12.4, y, 4.7), .3, .16, mats['crane'])
    beam('bridge', (6.4, -8.6, 4.98), (6.4, 8.6, 4.98), .36, .2, mats['crane'])
    geo.box('trolley', (.6, .5, .3), (6.4, 2.2, 4.66), mats['crane'], .02)
    geo.cyl('hoist_chain', (6.4, 2.2, 4.5), (6.4, 2.2, 2.9), .012, mats['dark'], 8, 0)
    geo.lathe('hook_block', (6.4, 2.2, 2.9), -Z, [(.07, 0), (.09, .05), (.06, .16), (.02, .18), (.02, .26)], mats['yellow'], 20, bevel=.004)
    for y in (-6, -2, 2, 6):                                    # roof sheet with skylight slots
        geo.box('roof', (22, 2.6, .06), (2, y, 7.05), sheet, 0)
    for y in (-8.5, 8.5):
        geo.box('roof_edge', (22, 2.0, .06), (2, y, 7.05), sheet, 0)
    for x in (-5, .5, 6, 10.5):
        for y in (-4.5, 0, 4.5):
            geo.lathe('highbay', (x + .6, y, 5.38), -Z, [(.05, 0), (.07, .1), (.21, .24), (.23, .27)], mats['dark'], 32, cap=False, bevel=.002)
            geo.cyl('highbay_lens', (x + .6, y, 5.15), (x + .6, y, 5.135), .216, mats['lamp'], 32, 0)
            geo.cyl('highbay_hub', (x + .6, y, 5.35), (x + .6, y, 5.4), .052, mats['dark'], 24, 0)
            geo.cyl('highbay_rod', (x + .6, y, 5.38), (x + .6, y, 6.7), .008, mats['dark'], 8, 0)
    # Extraction main and drops.
    geo.cyl('duct_main', (-8, 3.4, 4.25), (12, 3.4, 4.25), .26, mats['duct'], 32, 0)
    for k in range(17):
        geo.lathe('duct_seam', (-7.5 + k * 1.2, 3.4, 4.25), X, [(.262, 0), (.275, .004), (.275, .026), (.262, .03)], mats['duct'], 32, cap=False, bevel=.002)
    for z in (3.0, 3.14):
        geo.cyl('service_pipe', (-8.4, 9.3, z), (12.4, 9.3, z), .04 if z < 3.1 else .025, mats['pipe_red' if z < 3.1 else 'pipe_yellow'], 12, 0)
        geo.cyl('service_pipe', (12.3, -9.4, z), (12.3, 9.3, z), .04, mats['pipe_red'], 12, 0)
    geo.box('cable_tray', (20, .3, .06), (2, 9.28, 2.85), mats['duct'], .004)
    # Floor paint: walkway and cell boundary.
    for x, y, sx, sy in ((2, -3.35, 16, .09), (2, -4.55, 16, .09), (-2.35, 0, .09, 5), (3.35, 0, .09, 5), (.5, 2.55, 5.8, .09)):
        geo.box('floor_line', (sx, sy, .004), (x, y, .002), mats['line'], 0)
    for k in range(260):                                        # slag, wire offcuts and grit
        at = V((R.uniform(-1.6, 2.6), R.uniform(-1.6, 1.6), .004))
        if at.xy.length < .45:
            continue
        if k % 3:
            o = geo.box('grit', (R.uniform(.004, .014), R.uniform(.004, .012), .004), at, mats['dark'], 0, Matrix.Rotation(R.uniform(0, 3), 4, 'Z'))
        else:
            d = V((R.uniform(-1, 1), R.uniform(-1, 1), 0)).normalized() * R.uniform(.015, .05)
            o = geo.cyl('offcut', at, at + d, .0008, mats['wire'], 5, 0)
        o['detail'] = True


def fence(x0, x1, y, mats, axis='x', height=2.1):
    """Welded wire mesh panels, 40 x 100 mm, with striped posts."""
    P = (lambda u, z: V((u, y, z))) if axis == 'x' else (lambda u, z: V((y, u, z)))
    n = max(1, round((x1 - x0) / 1.3))
    w = (x1 - x0) / n
    for i in range(n + 1):
        u = x0 + i * w
        geo.box('post', (.06, .06, height + .12), P(u, (height + .12) / 2), mats['yellow'], .006)
        geo.box('post_foot', (.16, .16, .012), P(u, .006), mats['dark'], .002)
        for k in range(3):
            geo.box('post_band', (.062, .062, .09), P(u, .14 + k * .18), mats['black'], .006)
    for i in range(n):
        a, b = x0 + i * w + .04, x0 + (i + 1) * w - .04
        for z in (.18, height):
            geo.cyl('rail', P(a, z), P(b, z), .016, mats['fence'], 8, 0)
        for u in (a, b):
            geo.cyl('stile', P(u, .18), P(u, height), .014, mats['fence'], 8, 0)
        u = a + .055
        while u < b - .02:
            geo.cyl('wire_v', P(u, .18), P(u, height), .0022, mats['fence'], 5, 0)
            u += .055
        z = .28
        while z < height:
            geo.cyl('wire_h', P(a, z), P(b, z), .0022, mats['fence'], 5, 0)
            z += .11


def curtain(x0, x1, y, mats):
    for x in (x0, (x0 + x1) / 2, x1):
        geo.box('curtain_post', (.05, .05, 2.25), (x, y + .04, 1.125), mats['dark'], .005)
    geo.cyl('curtain_rail', (x0, y, 2.2), (x1, y, 2.2), .018, mats['bright'], 12, 0)
    x, i = x0 + .02, 0
    while x < x1 - .18:                      # overlapping vinyl strips, each hanging a little differently
        lean = R.uniform(-.012, .012)
        loops = [[V((x + R.uniform(-.002, .002) + .2 * s + lean * (1 - z / 2.18), y + (i % 2) * .008 + .006 * math.sin(s * 3 + i) * (1 - z / 2.4), z))
                  for s in (0, .25, .5, .75, 1)] for z in (.06, .6, 1.2, 1.8, 2.18)]
        bm_name = f'strip{i}'
        import bmesh
        bm = bmesh.new()
        rows = [[bm.verts.new(p) for p in row] for row in loops]
        for a, b in zip(rows, rows[1:]):
            for k in range(4):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        geo.obj(bm_name, bm, mats['vinyl'], True)
        x += .17
        i += 1


def girder(at, turn, mats, detail=True, length=2.1):
    """Fabricated box girder: flanges, webs, stiffeners with finished fillets, bored bosses, lifting eyes.
    `at` is the middle of its top face; local y runs along it, local -x faces the welder."""
    M_ = Matrix.Translation(V(at)) @ Matrix.Rotation(turn, 4, 'Z')
    rot, P = M_.to_quaternion().to_matrix().to_4x4(), lambda x, y, z: M_ @ V((x, y, z))
    part = mats['part']
    def plate(name, size, c, mat=part, bevel=.0025):
        geo.box(name, size, P(*c), mat, bevel, rot)
    plate('flange_top', (.38, length, .016), (0, 0, -.008))
    plate('flange_bottom', (.38, length, .016), (0, 0, -.28))
    for x in (-.15, .15):
        plate('girder_web', (.014, length, .256), (x, 0, -.144))
        for y in (-length / 2 + .02, length / 2 - .02):
            plate('end_plate', (.34, .03, .3), (0, y, -.144))
    for y in (-.74, -.42, .42, .74):                      # stiffeners already welded
        if abs(y) > length / 2 - .1:
            continue
        plate('stiffener', (.19, .012, .105 if abs(y) < .5 else .075), (.08, y, .0525 if abs(y) < .5 else .0375))
        for dy in (-.008, .008):
            geo.tube('old_bead', [P(-.012, y + dy, .002), P(.07, y + dy * 1.04, .0024), P(.172, y + dy, .002)], .0042, mats['tack'], 8)
        plate('gusset', (.012, .09, .06), (.17, y + .05, .03))
    for y in (-.55, 0, .55):                              # bored bosses on the near web
        if abs(y) > length / 2 - .2:
            continue
        axis = rot @ V((-1, 0, 0))
        geo.lathe('boss', P(-.157, y, -.144), axis, [(.048, 0), (.085, 0), (.085, .03), (.07, .036), (.052, .036), (.048, .03)], part, 36, cap=False, bevel=.002)
        geo.cyl('bore', P(-.157, y, -.144), P(-.159, y, -.144), .048, mats['hole'], 28, 0)
        geo.bolt_circle(P(-.187, y, -.144), axis, .069, 6, mats['dark'], .006)
        for dz in (-.24, -.048):
            geo.tube('seam_bead', [P(-.159, y - .17, dz), P(-.159, y + .17, dz)], .0045, mats['tack'], 8)
    for y in (-length * .36, length * .36):
        geo.tube('lifting_eye', [P(.1, y - .045, 0), P(.1, y - .035, .05), P(.1, y, .07), P(.1, y + .035, .05), P(.1, y + .045, 0)], .011, mats['dark'], 10)
    if detail:
        geo.text('GB-2207  S355J2', P(-.1575, -.33, -.09), mats['chalk'], .028, (math.pi / 2, 0, turn - math.pi / 2))


def positioner(at_y, sign, mats, cx):
    """Headstock (sign -1) or tailstock (+1): column, drive housing and bolted faceplate."""
    y = at_y
    geo.box('pos_base', (.52, .36, .05), (cx, y + sign * .06, .025), mats['source'], .01)
    geo.box('pos_column', (.34, .22, .6), (cx, y + sign * .07, .34), mats['source'], .03)
    geo.cyl('pos_housing', (cx, y + sign * .18, .70), (cx, y - sign * .03, .70), .19, mats['source'], 48, .012)
    geo.cyl('pos_face', (cx, y - sign * .03, .70), (cx, y - sign * .085, .70), .215, mats['dark'], 56, .004)
    geo.bolt_circle(V((cx, y - sign * .086, .70)), V((0, -sign, 0)), .185, 10, mats['bright'], .011)
    if sign < 0:
        geo.cyl('pos_motor', (cx + .24, y - .2, .58), (cx + .24, y + .02, .58), .075, mats['black'], 28, .006)
        geo.box('pos_gearbox', (.16, .12, .18), (cx + .2, y - .04, .6), mats['source'], .02)
    for dx in (-.2, .2):
        for dy in (-.13, .13):
            geo.bolt((cx + dx, y + sign * .06 + dy, .052), Z, mats['bright'], .012)


def table_and_part(mats):
    tz = TABLE[2]
    cx = 1.08
    girder((cx, 0, tz), 0, mats, length=2.16)
    for sign in (-1, 1):
        positioner(sign * 1.165, sign, mats, cx)
    geo.box('pos_bed', (.22, 2.5, .1), (cx, 0, .06), mats['structure'], .008)
    geo.box('part_base', (.2, .38, .012), (K.SEAM_X + .03, 0, K.SEAM_Z - .006), mats['part'], .0012)
    geo.box('part_web', (.012, .36, .12), (K.SEAM_X + .006, 0, K.SEAM_Z + .06), mats['part'], .0012)
    for y in (-.172, .172):                      # tack welds
        geo.lathe('tack', (K.SEAM_X - .002, y, K.SEAM_Z + .002), (-1, 0, 1), [(.006, -.002), (.005, .002), (.002, .004)], mats['tack'], 12)
    geo.text('12', (K.SEAM_X - .045, .09, K.SEAM_Z + .0004), mats['chalk'], .022, (0, 0, 1.4))
    geo.text('417', (K.SEAM_X + .0125, .06, K.SEAM_Z + .06), mats['chalk'], .03, (math.pi / 2, 0, math.pi / 2))


def trestle(at, turn, mats, h=.45):
    rot = Matrix.Rotation(turn, 4, 'Z')
    P = lambda x, z: V(at) + rot @ V((x, 0, z))
    geo.box('trestle_top', (.6, .09, .07), P(0, h - .035), mats['yellow'], .008, rot)
    for x in (-.24, .24):
        for s in (-1, 1):
            geo.cyl('trestle_leg', P(x, h - .06), P(x + s * .09, 0), .025, mats['yellow'], 10, .003)


def stock(mats):
    """Work in progress around the cell: finished girders on trestles, plate stacks, offcut bins, leaning sections."""
    for x, y, turn, level in ((3.7, -.1, .06, .74), (4.5, .25, -.04, .74), (-3.4, .3, .3, .74), (1.4, 3.9, math.pi / 2, .74), (4.4, -3.2, 1.25, .74)):
        girder((x, y, level), turn, mats, detail=False, length=1.7)
        d = Matrix.Rotation(turn, 4, 'Z') @ V((0, .6, 0))
        for s in (-1, 1):
            trestle(V((x, y, 0)) + d * s, turn, mats, level - .288)
    for x, y in ((3.3, 1.5), (-2.9, -1.3), (5.2, 1.9)):   # offcut bins
        geo.box('bin_floor', (.7, .55, .04), (x, y, .02), mats['drum'], .006)
        for dx, dy, sx, sy in ((-.35, 0, .03, .55), (.35, 0, .03, .55), (0, -.275, .7, .03), (0, .275, .7, .03)):
            geo.box('bin_wall', (sx, sy, .45), (x + dx, y + dy, .25), mats['drum'], .006)
        geo.box('scrap_fill', (.68, .53, .24), (x, y, .16), mats['dark'], 0)
        for k in range(40):
            a = V((x + R.uniform(-.22, .22), y + R.uniform(-.17, .17), .283 + k % 5 * .002))
            geo.box('scrap', (R.uniform(.08, .24), R.uniform(.02, .08), .008), a, mats['part'], .001,
                    Matrix.Rotation(R.uniform(0, 3), 4, 'Z') @ Matrix.Rotation(R.uniform(-.25, .25), 4, 'X'))
    for k in range(22):                                   # sections leaning on the far wall rack
        x = -7.6 + k * .2 + R.uniform(-.03, .03)
        h = R.uniform(2.2, 3.2)
        geo.box('leaning', (R.uniform(.03, .08), .012, h), (x, 9.15 - R.uniform(0, .12), h / 2 - .004), mats['part'], .001,
                Matrix.Rotation(R.uniform(-.05, .05), 4, 'Y'))


def dressing(mats):
    # Capture hood on a swing arm, clear of the arm's path.
    geo.box('hood_post', (.09, .09, 2.6), (1.85, .95, 1.3), mats['structure'], .006)
    geo.tube('hood_duct', [(1.4, .42, 1.6), (1.55, .6, 1.9), (1.85, .95, 2.2), (1.9, 1.5, 3.1), (1.9, 2.6, 3.9), (1.9, 3.35, 4.2)],
             .095, mats['duct_flex'], 24, pitch=.034, depth=.007)
    geo.lathe('hood', (1.4, .42, 1.6), V((-.3, -.28, -.5)), [(.095, -.02), (.1, .04), (.2, .17), (.21, .19)], mats['duct'], 40, cap=False, bevel=.003)
    # Controller, welding power source, wire drum.
    geo.box('controller', (.62, .5, .9), (-1.55, 1.5, .49), mats['cabinet'], .015)
    geo.box('controller_door', (.01, .42, .7), (-1.235, 1.5, .52), mats['cabinet'], .004)
    geo.cyl('isolator', (-1.23, 1.38, .74), (-1.2, 1.38, .74), .035, mats['red'], 24)
    for k, mat in enumerate(('lamp_green', 'lamp_amber', 'lamp_off')):
        geo.cyl('pilot', (-1.23, 1.5 + k * .06, .82), (-1.218, 1.5 + k * .06, .82), .014, mats[mat], 16, 0)
    for k in range(9):
        geo.box('louvre', (.012, .3, .012), (-1.231, 1.5, .2 + k * .03), mats['black'], .002)
    geo.box('power_source', (.38, .62, .55), (-.85, 1.62, .42), mats['source'], .02)
    geo.box('source_panel', (.26, .008, .16), (-.85, 1.307, .52), mats['black'], .003)
    geo.text('K-ARC 400', (-.85, 1.302, .56), mats['white'], .035)
    for x in (-.99, -.71):
        for y in (1.4, 1.84):
            geo.cyl('castor', (x - .03, y, .07), (x + .03, y, .07), .07, mats['black'], 20, .004)
    geo.lathe('wire_drum', (-1.05, .7, 0), Z, [(.24, 0), (.25, .02), (.25, .06), (.235, .07), (.235, .82), (.25, .83), (.25, .87), (.23, .9),
                                              (.1, 1.0), (.04, 1.04)], mats['drum'], 48, bevel=.004)
    geo.text('SG2  1.2 mm  250 kg', (-1.05, .461, .45), mats['black'], .036)
    for z in (.2, .65):
        geo.lathe('drum_band', (-1.05, .7, z), Z, [(.238, 0), (.238, .035)], mats['black'], 48, cap=False)
    # Gas cylinders chained to the back fence.
    for k in range(3):
        x = 2.25 + k * .26
        geo.lathe('cylinder', (x, 2.15, 0), Z, [(.105, 0), (.115, .02), (.115, 1.22), (.1, 1.29), (.045, 1.36), (.035, 1.4)], mats['gas'], 32, bevel=.004)
        geo.lathe('shoulder', (x, 2.15, 1.22), Z, [(.1165, 0), (.1012, .07), (.047, .14)], mats['gas_top'], 32, cap=False)
        geo.cyl('valve', (x, 2.15, 1.4), (x, 2.15, 1.48), .022, mats['brass'], 12)
        geo.cyl('wheel', (x, 2.15, 1.48), (x, 2.15, 1.5), .035, mats['black'], 12)
    geo.tube('chain', [(2.08, 2.06, .95), (2.35, 1.99, .9), (2.62, 1.99, .91), (2.9, 2.06, .95)], .007, mats['bright'], 8)
    # Torch cleaning station.
    geo.box('reamer_post', (.08, .08, .74), (-.45, -1.2, .37), mats['structure'], .004)
    geo.box('reamer_foot', (.26, .26, .016), (-.45, -1.2, .008), mats['dark'], .002)
    geo.box('reamer', (.18, .14, .19), (-.45, -1.2, .84), mats['source'], .014)
    geo.cyl('reamer_socket', (-.49, -1.2, .93), (-.49, -1.2, .965), .03, mats['bright'], 24)
    geo.lathe('spray_can', (-.38, -1.2, .93), Z, [(.028, 0), (.03, .01), (.03, .11), (.012, .14)], mats['white'], 24)
    # Cable cover on the floor from cabinet to robot.
    for a, b in (((-1.5, 1.22, 0), (-.75, .42, 0)), ((-.75, .42, 0), (-.28, .04, 0))):
        d = V(b) - V(a)
        q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
        geo.box('ramp', (d.length, .24, .035), (V(a) + V(b)) / 2 + Z * .018, mats['black'], .014, q)
        geo.box('ramp_stripe', (d.length, .07, .004), (V(a) + V(b)) / 2 + Z * .038, mats['yellow'], 0, q)
    # Stack light and teach pendant on the front corner post.
    for k, mat in enumerate(('lamp_green', 'lamp_off', 'lamp_off')):
        geo.cyl('stack', (2.7, -1.9, 2.22 + k * .08), (2.7, -1.9, 2.3 + k * .08), .035, mats[mat], 24)
    geo.box('pendant', (.05, .27, .2), (-1.93, -1.25, 1.22), mats['dark'], .02, Matrix.Rotation(-.15, 4, 'Y'))
    geo.box('pendant_screen', (.004, .18, .12), (-1.902, -1.25, 1.23), mats['screen'], 0, Matrix.Rotation(-.15, 4, 'Y'))
    geo.cyl('estop', (-1.915, -1.16, 1.3), (-1.872, -1.16, 1.303), .018, mats['red'], 20)
    geo.tube('pendant_cable', [(-1.93, -1.25, 1.12), (-1.93, -1.22, .6), (-1.9, -1.0, .1), (-1.7, .6, .02), (-1.55, 1.25, .2)], .008, mats['black'], 10)
    # Finished parts and stock.
    for k in range(3):                               # pallets with cut plate
        bx, by = 3.9 + .02 * k, -1.2 + k * .06
        z = k * .19
        for dy in (-.35, 0, .35):
            geo.box('bearer', (1.0, .09, .09), (bx, by + dy, z + .045), mats['wood'], .004)
        for dx in (-.42, -.21, 0, .21, .42):
            geo.box('deck', (.15, .85, .022), (bx + dx, by, z + .1), mats['wood'], .003)
        if k < 2:
            continue
        for i in range(9):
            geo.box('blank', (.7 + R.uniform(-.02, .02), .5, .012), (bx + R.uniform(-.02, .02), by, z + .12 + i * .0125), mats['part'], .0015,
                    Matrix.Rotation(R.uniform(-.03, .03), 4, 'Z'))
    for i in range(14):                              # bar stock rack
        geo.cyl('bar', (-.6 + R.uniform(-.1, .1), 8.9 - (i % 4) * .09, .35 + (i // 4) * .12), (2.9 + R.uniform(-.2, .2), 8.9 - (i % 4) * .09, .35 + (i // 4) * .12),
                .028, mats['part'], 10, 0)
    for x in (-.3, 1.2, 2.7):
        geo.box('rack_post', (.08, .5, 1.1), (x, 8.75, .55), mats['crane'], .005)


def prop(path, at, turn=0.0, scale=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    root = geo.empty('prop', (0, 0, 0))
    for o in new:
        if o.parent is None:
            o.parent = root
    root.location, root.rotation_euler, root.scale = at, (0, 0, turn), (scale,) * 3
    return root


def props():
    lib = M.LIB
    for x in (4.2, 5.4, 6.6):
        prop(lib + '/steel_frame_shelves_01/model.gltf', (x, 8.9, 0), math.pi)
    prop(lib + '/metal_tool_chest/model.gltf', (-3.2, 2.9, 0), -1.2)
    prop(lib + '/metal_tool_chest/model.gltf', (7.8, -6.5, 0), 2.2)
    for x, y in ((4.6, 7.9), (5.2, 8.0), (-4.5, 5.0)):
        prop(lib + '/cardboard_box_01/model.gltf', (x, y, 0), x)


def grime(mats):
    """Oil, scale and scorch on the floor, and much more slag around the positioner."""
    for k in range(70):
        big = k < 30
        x, y = (R.uniform(-3.5, 5.5), R.uniform(-4.5, 3)) if big else (R.uniform(.2, 2.2), R.uniform(-1.6, 1.6))
        r = R.uniform(.12, .55) if big else R.uniform(.03, .16)
        geo.lathe('stain', (x, y, .0006 + k * 1e-5), Z, [(r, 0), (r * .6, .0001)], mats['oil' if k % 3 else 'scorch'], 22)
    for k in range(900):
        x, y = R.gauss(.95, .45), R.gauss(0, .8)
        o = geo.box('grit', (R.uniform(.003, .016), R.uniform(.003, .01), .003), (x, y, .0035), mats['dark' if k % 4 else 'bright'], 0,
                    Matrix.Rotation(R.uniform(0, 3), 4, 'Z'))
        o['detail'] = True


def library():
    plain = M.plain
    return dict(
        floor=M.scanned('concrete_floor_worn_001', 2.6, value=.85, rough=(.25, .8), bump=.6), block=M.scanned('brushed_concrete_2', 2.4, tint=(.92, .95, .9), bump=.5),
        sheet=M.scanned('box_profile_metal_sheet', 2.2, metallic=.7, value=.8), structure=M.scanned('blue_metal_plate', 1.2, tint=(.55, .6, .62), metallic=.4),
        table=M.metal('ground_steel', (.11, .108, .105), .4, brushed=2, grime=.9), part=M.scanned('rusty_metal_02', .55, tint=(.3, .34, .4), metallic=.75, rough=(.34, .72), bump=.45, saturation=.45),
        wood=M.scanned('rust_coarse_01', .8, tint=(1.15, 1.05, .85), bump=.6, value=.85),
        crane=M.paint('crane_yellow', (.5, .27, .01), .5), yellow=M.paint('safety_yellow', (.7, .42, .008), .42), black=M.paint('black_paint', (.012, .012, .013), .45, wear=.5),
        fence=M.paint('fence_black', (.01, .01, .011), .4, wear=.15, grime=.2), cabinet=M.paint('cabinet_grey', (.35, .37, .36), .4), source=M.paint('source_blue', (.015, .055, .11), .4),
        drum=M.paint('drum_paint', (.05, .09, .06), .55), gas=M.paint('gas_grey', (.16, .17, .16), .42), gas_top=M.paint('gas_green', (.02, .17, .08), .42),
        red=M.paint('estop_red', (.45, .012, .008), .35), dark=M.paint('dark_steel', (.02, .022, .024), .55), line=M.paint('floor_paint', (.62, .38, .01), .65, wear=1),
        duct=M.metal('galvanised', (.42, .44, .45), .42), duct_flex=M.metal('flex_duct', (.3, .31, .32), .38), bright=M.metal('bright', (.55, .55, .53), .28),
        brass=M.metal('brass_valve', (.6, .42, .16), .35), wire=M.metal('wire_offcut', (.5, .3, .15), .35), tack=M.metal('tack_weld', (.16, .15, .15), .5),
        pipe_red=M.paint('pipe_red', (.25, .015, .01), .45), pipe_yellow=M.paint('pipe_ochre', (.4, .25, .02), .45),
        hole=plain('hole', (.004, .004, .004), .9), vinyl=plain('red_vinyl', (.11, .006, .003), .22, alpha=.8), white=plain('ink_white', (.7, .7, .68), .55), chalk=plain('chalk', (.24, .26, .23), .95, alpha=.4),
        lamp=plain('lamp_glass', (.8, .8, .75), .3, emit=(1, .93, .82), strength=14), lamp_green=plain('lamp_green', (.02, .3, .08), .3, emit=(.05, 1, .25), strength=3),
        lamp_amber=plain('lamp_amber', (.4, .2, .01), .3, emit=(1, .5, .02), strength=1.5), lamp_off=plain('lamp_dim', (.08, .02, .02), .25),
        oil=M.stain('oil_stain', (.018, .014, .01), .6, .25), scorch=M.stain('scorch_stain', (.05, .035, .022), .55, .8),
        screen=plain('pendant_glass', (.01, .02, .03), .12, emit=(.1, .25, .4), strength=1.2))


def build():
    mats = library()
    hall(mats)
    table_and_part(mats)
    dressing(mats)
    stock(mats)
    grime(mats)
    fence(-2.0, 2.7, -1.9, mats)                 # front, the one the wide shot looks through
    fence(-1.9, 1.9, 3.0, mats, 'y')             # far end
    fence(-2.0, -.1, 2.0, mats)
    curtain(.1, 2.6, 1.95, mats)
    props()
    return mats
