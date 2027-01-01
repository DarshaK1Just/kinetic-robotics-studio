"""Twelfth benchmark: a humanoid lifts a tote from a low stand, turns at the waist and sets it on a roller conveyor.
It faces +x; the conveyor is on +y. Feet never move. Metres, z up.
  blender -b -P workbench/tools/studio/humanoid.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, rod, run, slab  # noqa: E402

DURATION = 6.5
THIGH, SHANK, ANKLE_Z = .42, .42, .085
UPPER, FORE, HAND = .3, .27, .085
HIP_Y, SHOULDER_Y, TORSO = .11, .235, .5
TOTE = dict(depth=.32, width=.4, height=.22, grip_z=.18)
STAND_TOP, BELT_TOP = .42, .86
# time: hip height, hip x, torso pitch (deg), waist yaw (deg), tote reach, tote base height
KEYS = [(0.0, .9, 0, 3, 0, .47, STAND_TOP), (1.4, .62, -.16, 45, 0, .47, STAND_TOP), (1.8, .62, -.16, 45, 0, .47, STAND_TOP),
        (3.0, .88, 0, 5, 0, .37, .96), (4.3, .88, 0, 5, 90, .37, .96), (5.1, .85, -.03, 15, 90, .55, BELT_TOP),
        (5.45, .85, -.03, 15, 90, .55, BELT_TOP), (6.5, .9, 0, 3, 90, .55, BELT_TOP)]
GRIP, RELEASE = 1.6, 5.3
MASS = dict(torso=22, head=4, pelvis=11, upper=2.4, fore=2.1, thigh=6.5, shank=3.8, foot=1.2, tote=6)
FOOT = dict(back=-.075, front=.175, inner=.055, outer=.175)


def state(t):
    for a, b in zip(KEYS, KEYS[1:]):
        if t <= b[0]:
            s = ease((t - a[0]) / (b[0] - a[0]))
            return [x + (y - x) * s for x, y in zip(a[1:], b[1:])]
    return list(KEYS[-1][1:])


def frames(t):
    h, hx, pitch, yaw, reach, base = state(t)
    pelvis = V((hx, 0, h))
    turn = Matrix.Rotation(math.radians(yaw), 4, 'Z')
    torso = Matrix.Translation(pelvis) @ turn @ Matrix.Rotation(math.radians(pitch), 4, 'Y')
    return pelvis, turn, torso


def tote_frame(t):
    """Origin at the middle of the tote's base."""
    if t < GRIP:
        return Matrix.Translation((KEYS[0][5], 0, STAND_TOP))
    if t >= RELEASE:
        *_, yaw, reach, base = state(RELEASE)
        return Matrix.Translation((.24 * max(0, t - RELEASE - .25), 0, 0)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation((reach, 0, base))
    *_, yaw, reach, base = state(t)
    return Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation((reach, 0, base))


def two_link(a, c, l1, l2, hint):
    d = c - a
    r = max(abs(l1 - l2) + .002, min(d.length, l1 + l2 - .001))
    u = d.normalized()
    side = (hint - u * hint.dot(u)).normalized()
    p = (l1**2 - l2**2 + r * r) / (2 * r)
    return a + u * p + side * math.sqrt(max(0, l1**2 - p * p)), a + u * r, d.length / (l1 + l2)


def arm(t, s):
    """Shoulder, elbow, wrist, hand centre and reach fraction for the arm on side s (+1 left, -1 right)."""
    pelvis, turn, torso = frames(t)
    shoulder = torso @ V((0, s * SHOULDER_Y, TORSO - .05))
    rest = pelvis + turn @ V((.05, s * .3, -.06))
    held = tote_frame(min(max(t, GRIP), RELEASE - .001)) @ V((0, s * (TOTE['width'] / 2 + .028), TOTE['grip_z']))
    if t < GRIP:
        w = ease(t / (GRIP - .15))
        out = turn @ Y * s * .12 * math.sin(math.pi * w)
        hand = rest.lerp(held, w) + out
    elif t < RELEASE:
        hand = held
    else:
        w = ease((t - RELEASE) / (DURATION - RELEASE))
        hand = held.lerp(rest, w) + turn @ Y * s * .14 * math.sin(math.pi * min(1, w * 1.6))
    wrist = hand + Z * HAND
    elbow, wrist2, frac = two_link(shoulder, wrist, UPPER, FORE, turn @ V((-.55, s, -.15)))
    return shoulder, elbow, wrist2, wrist2 - Z * HAND, frac, (wrist2 - wrist).length


def leg(t, s):
    pelvis, _, _ = frames(t)
    hip = pelvis + V((0, s * HIP_Y, -.04))
    ankle = V((0, s * HIP_Y * 1.05, ANKLE_Z))
    knee, a2, frac = two_link(hip, ankle, THIGH, SHANK, X)
    interior = math.degrees(math.acos(max(-1, min(1, (THIGH**2 + SHANK**2 - (a2 - hip).length**2) / (2 * THIGH * SHANK)))))
    return hip, knee, ankle, interior


def centre_of_mass(t):
    pelvis, turn, torso = frames(t)
    parts = [(MASS['torso'], torso @ V((-.01, 0, .27))), (MASS['head'], torso @ V((0, 0, TORSO + .17))), (MASS['pelvis'], pelvis)]
    for s in (-1, 1):
        sh, el, wr, *_ = arm(t, s)
        hip, knee, ankle, _ = leg(t, s)
        parts += [(MASS['upper'], (sh + el) / 2), (MASS['fore'], el.lerp(wr, .65)), (MASS['thigh'], hip.lerp(knee, .45)),
                  (MASS['shank'], knee.lerp(ankle, .45)), (MASS['foot'], ankle + V((.045, 0, -.05)))]
    if GRIP <= t < RELEASE:
        parts.append((MASS['tote'], tote_frame(t) @ V((0, 0, .11))))
    total = sum(m for m, _ in parts)
    return sum((p * m for m, p in parts), V()) / total, total


def shell(o):
    """Round a heavily bevelled box properly: many bevel segments, smooth shading, flat faces kept flat."""
    for p in o.data.polygons:
        p.use_smooth = True
    for mod in o.modifiers:
        if mod.type == 'BEVEL':
            mod.segments, mod.harden_normals = 8, True
    return o


class Humanoid:
    def __init__(self, m):
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            if o.type == 'MESH' and any(mod.type == 'BEVEL' and mod.width > .012 for mod in o.modifiers):
                shell(o)
            return o
        self.pelvis = geo.empty('pelvis', (0, 0, 0))
        self.chest = geo.empty('chest', (0, 0, 0))
        mine(box('hips', (.17, .22, .11), (0, 0, -.01), m['black'], .035), self.pelvis)
        mine(box('hip_shell', (.185, .14, .075), (.002, 0, .005), m['white'], .025), self.pelvis)
        mine(geo.cyl('waist', (0, 0, .03), (0, 0, .12), .072, m['black'], 48, .004), self.pelvis)
        for z in (.07, .09, .11):
            mine(geo.cyl('waist_ring', (0, 0, z), (0, 0, z + .006), .077, m['alu'], 48, .001), self.chest)
        c = self.chest
        mine(box('abdomen', (.13, .19, .12), (0, 0, .16), m['black'], .04), c)
        mine(box('chest_shell', (.21, .34, .25), (0, 0, .35), m['white'], .075), c)
        mine(box('chest_plate', (.012, .2, .12), (.104, 0, .36), m['black'], .005), c)
        mine(box('chest_light', (.004, .11, .008), (.1115, 0, .40), m['glow'], .001), c)
        mine(geo.text('KINETIC H1', (.1112, 0, .35), m['white'], .022, (math.pi / 2, 0, math.pi / 2)), c)
        mine(box('backpack', (.085, .25, .24), (-.14, 0, .34), m['black'], .025), c)
        mine(box('battery_trim', (.01, .16, .03), (-.186, 0, .36), m['orange'], .004), c)
        for s in (-1, 1):
            mine(geo.cyl('shoulder_motor', (0, s * .165, TORSO - .05), (0, s * .212, TORSO - .05), .058, m['black'], 40, .006), c)
            mine(geo.cyl('shoulder_ring', (0, s * .196, TORSO - .05), (0, s * .204, TORSO - .05), .061, m['orange'], 40, .001), c)
        mine(geo.cyl('neck', (0, 0, .47), (0, 0, .54), .032, m['black'], 32, .002), c)
        mine(box('head', (.15, .15, .17), (.005, 0, .62), m['white'], .065), c)
        mine(box('visor', (.03, .128, .085), (.072, 0, .63), m['glass'], .014), c)
        mine(box('brow', (.004, .06, .004), (.0885, 0, .64), m['glow'], .001), c)
        for s in (-1, 1):
            mine(geo.cyl('ear', (0, s * .072, .62), (0, s * .088, .62), .035, m['black'], 32, .004), c)
        self.limbs = {}
        for s in (-1, 1):
            p = dict(upper=rod('upper_arm', UPPER - .05, .044, .033, m['white']), fore=rod('forearm', FORE - .04, .038, .025, m['white']),
                     shoulder=geo.cyl('shoulder_ball', (0, 0, -.045), (0, 0, .045), .047, m['black'], 36, .012),
                     elbow=geo.cyl('elbow', (0, 0, -.043), (0, 0, .043), .034, m['black'], 32, .005), elbow_cap=geo.cyl('elbow_cap', (0, 0, -.046), (0, 0, .046), .016, m['orange'], 24, .001),
                     wrist=geo.cyl('wrist', (0, 0, -.028), (0, 0, .028), .026, m['black'], 24, .003),
                     thigh=rod('thigh', THIGH - .09, .068, .048, m['white'], 40), shank=rod('shank', SHANK - .09, .052, .032, m['white'], 40),
                     hip=geo.cyl('hip_motor', (0, -.052, 0), (0, .052, 0), .062, m['black'], 40, .006), knee=geo.cyl('knee_motor', (0, -.055, 0), (0, .055, 0), .047, m['black'], 40, .006),
                     knee_cap=geo.cyl('knee_cap', (0, -.059, 0), (0, .059, 0), .022, m['orange'], 28, .001), ankle=geo.cyl('ankle', (0, -.042, 0), (0, .042, 0), .032, m['black'], 28, .004),
                     hand=geo.empty('hand', (0, 0, 0)))
            p['shoulder'].rotation_mode = p['elbow'].rotation_mode = p['elbow_cap'].rotation_mode = p['wrist'].rotation_mode = 'QUATERNION'
            h = p['hand']
            mine(box('palm', (.075, .022, .085), (0, s * .004, .012), m['black'], .009), h)
            mine(box('palm_shell', (.06, .006, .055), (0, s * .017, .022), m['white'], .003), h)
            for k in range(4):
                x = -.027 + k * .018
                mine(geo.tube('finger', [(x, s * .002, -.025), (x, -s * .004, -.052), (x, -s * .022, -.064), (x, -s * .034, -.056)], .0072, m['rubber'], 10), h)
            mine(geo.tube('thumb', [(.036, -s * .004, .03), (.052, -s * .02, .012), (.048, -s * .03, -.008)], .0085, m['rubber'], 10), h)
            ankle = V((0, s * HIP_Y * 1.05, ANKLE_Z))
            mine(box('sole', (FOOT['front'] - FOOT['back'], .115, .022), (ankle.x + (FOOT['front'] + FOOT['back']) / 2, s * .115, .011), m['rubber'], .008))
            mine(box('foot_shell', (.2, .1, .042), (.04, s * .115, .042), m['white'], .018))
            mine(box('toe_trim', (.035, .092, .012), (.13, s * .115, .055), m['orange'], .004))
            for o in p.values():
                o['machine'] = True
            self.limbs[s] = p

    def at(self, t):
        pelvis, turn, torso = frames(t)
        self.pelvis.location = pelvis
        self.chest.matrix_world = torso
        for s, p in self.limbs.items():
            sh, el, wr, hand, *_ = arm(t, s)
            bend = (el - sh).cross(wr - el).normalized()
            aim_rod(p['upper'], sh.lerp(el, .08), el)
            aim_rod(p['fore'], el.lerp(wr, .1), wr)
            for name, at in (('shoulder', sh), ('elbow', el), ('elbow_cap', el), ('wrist', wr)):
                p[name].location = at
                p[name].rotation_quaternion = (bend if name != 'shoulder' else turn @ Y).to_track_quat('Z', 'Y')
            p['hand'].location = hand
            p['hand'].rotation_euler = turn.to_euler()
            hip, knee, ankle, _ = leg(t, s)
            aim_rod(p['thigh'], hip.lerp(knee, .11), hip.lerp(knee, .94))
            aim_rod(p['shank'], knee.lerp(ankle, .1), knee.lerp(ankle, .97))
            p['hip'].location, p['knee'].location, p['knee_cap'].location, p['ankle'].location = hip, knee, knee, ankle


def tote(m, name, colour, parent):
    d, w, h = TOTE['depth'], TOTE['width'], TOTE['height']
    parts = [box(name, (d, w, .016), (0, 0, .008), colour, .004)]
    for s in (-1, 1):
        parts.append(box(name, (.014, w, h - .01), (s * (d / 2 - .007), 0, h / 2), colour, .004))
        parts.append(box(name, (d - .028, .014, h - .01), (0, s * (w / 2 - .007), h / 2), colour, .004))
        parts.append(box(name, (d + .016, .03, .018), (0, s * (w / 2), TOTE['grip_z']), colour, .005))
        parts.append(box(name, (.03, w, .018), (s * d / 2, 0, h - .008), colour, .005))
        for i in range(-3, 4):
            parts.append(box(name, (.005, .012, h - .06), (s * (d / 2 + .001), i * .05, h / 2 - .005), colour, .002))
    parts.append(box(name, (.004, .14, .07), (d / 2 + .004, 0, .095), m['label'], 0))
    for o in parts:
        o.parent = parent
    return parts


class Depot(Stage):
    EXPOSURE = -.1
    WORLD = ((.4, .46, .55, 1), .45)

    def build(self):
        R = random.Random(5)
        plain = M.plain
        m = self.m = dict(
            floor=M.scanned('concrete_floor_worn_001', 2.6, value=.95), wall=M.scanned('brushed_concrete_2', 2.4, value=.9),
            white=M.paint('robot_white', (.55, .57, .58), .27, wear=.25, grime=.35), black=M.paint('robot_black', (.015, .017, .02), .38, wear=.3),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.5), alu=M.metal('aluminium', (.5, .52, .54), .3), rubber=plain('rubber', (.018, .018, .02), .7),
            glass=plain('visor', (.004, .007, .012), .02), glow=plain('glow', (1, 1, 1), .3, emit=(.5, .8, 1), strength=5),
            tote=M.paint('tote_blue', (.012, .09, .3), .45, wear=.8), tote2=M.paint('tote_grey', (.14, .15, .16), .5, wear=.8), label=plain('label', (.65, .65, .6), .6),
            steel=M.metal('roller_steel', (.42, .43, .44), .32, grime=.6), frame=M.paint('frame_blue', (.02, .05, .12), .45, wear=1),
            upright=M.paint('rack_orange', (.5, .12, .008), .45, wear=1), card=plain('cardboard', (.3, .18, .08), .85), tape=plain('tape', (.45, .3, .13), .35),
            ply=plain('ply', (.33, .21, .09), .6), yellow=M.paint('safety_yellow', (.7, .42, .008), .45, wear=1), lamp=plain('lamp', (1, 1, 1), .3, emit=(1, .97, .92), strength=6))
        slab('floor', -6, 6, -5, 5, m['floor'])
        box('wall', (.14, 10, 4), (-3.6, 0, 2), m['wall'], 0)
        box('wall', (12, .14, 4), (0, 4.2, 2), m['wall'], 0)
        for x in (-1.3, 1.5):
            box('floor_line', (.07, 3.2, .001), (x, -.2, .0006), m['yellow'], 0)
        # low stand the tote starts on
        box('stand_top', (.4, .56, .025), (.5, 0, STAND_TOP - .0125), m['ply'], .004)
        for x in (.33, .67):
            for y in (-.24, .24):
                box('stand_leg', (.035, .035, STAND_TOP - .025), (x, y, (STAND_TOP - .025) / 2), m['frame'], .004)
        for y in (-.24, .24):
            box('stand_rail', (.34, .025, .025), (.5, y, .14), m['frame'], .003)
        # roller conveyor on +y, running along x
        for i in range(-16, 27):
            x = i * .08
            geo.cyl('roller', (x, .36, BELT_TOP - .025), (x, .82, BELT_TOP - .025), .025, m['steel'], 24, .002)
        for y in (.345, .835):
            box('conveyor_side', (3.5, .025, .09), (.4, y, BELT_TOP - .045), m['frame'], .004)
        for x in (-1.1, -.2, .7, 1.6):
            for y in (.36, .82):
                box('conveyor_leg', (.045, .045, BELT_TOP - .09), (x, y, (BELT_TOP - .09) / 2), m['frame'], .004)
        self.tote = geo.empty('tote', (0, 0, 0))
        tote(m, 'tote', m['tote'], self.tote)
        for x, colour in ((1.05, m['tote2']), (1.6, m['tote'])):
            e = geo.empty('parked', (x, .6, BELT_TOP))
            e.rotation_euler = (0, 0, math.pi / 2 + R.uniform(-.05, .05))
            tote(m, 'parked_tote', colour, e)
        # racking with cartons behind
        for rack_x, rack_y, turn in ((-2.9, -1.6, 0), (-2.9, .9, 0), (-1.5, 3.4, math.pi / 2), (1.2, 3.4, math.pi / 2), (3.6, 3.4, math.pi / 2)):
            e = geo.empty('rack', (rack_x, rack_y, 0))
            e.rotation_euler = (0, 0, turn)
            for y in (-1.15, 1.15):
                for x in (-.35, .35):
                    box('rack_upright', (.06, .06, 2.9), (x, y, 1.45), m['frame'], .004, parent=e)
            for z in (.15, 1.0, 1.85, 2.7):
                for x in (-.35, .35):
                    box('rack_beam', (.05, 2.3, .085), (x, 0, z), m['upright'], .004, parent=e)
                box('deck', (.72, 2.24, .018), (0, 0, z + .05), m['ply'], 0, parent=e)
                y = -1.05
                while y < .9 and z < 2.5:
                    w, h, d = R.uniform(.24, .46), R.uniform(.2, .55), R.uniform(.4, .65)
                    if R.random() < .84:
                        bx = R.uniform(-.05, .05)
                        box('carton', (d, w, h), (bx, y + w / 2, z + .06 + h / 2), m['card'], .008, R.uniform(-.04, .04), parent=e)
                        box('carton_tape', (d + .004, .05, h + .004), (bx, y + w / 2, z + .06 + h / 2), m['tape'], 0, parent=e)
                        box('carton_label', (.002, .11, .08), (bx + d / 2 + .004, y + w * .35, z + .06 + h * .5), m['label'], 0, parent=e)
                    y += w + R.uniform(.03, .12)
        for x in (-1.8, .6, 3.0):
            for y in (-1.6, 1.4):
                box('fitting', (1.1, .14, .06), (x, y, 3.5), m['black'], .008)
                box('diffuser', (1.05, .1, .008), (x, y, 3.467), m['lamp'], 0)
                area('bay', (x, y, 3.4), 45, .9, (x, y, 0))
        area('key', (1.8, -1.8, 2.4), 45, .8, (.2, .2, .9))
        area('fill', (1.9, 1.0, 1.5), 12, 1.0, (0, .1, .9), (.9, .94, 1))
        area('rim', (-1.5, 1.6, 2.2), 55, .4, (0, 0, 1.1), (.8, .88, 1))
        self.robot = Humanoid(m)

    def pose(self, t):
        self.robot.at(t)
        self.tote.matrix_world = tote_frame(t)

    def camera_at(self, s, t):
        k = ease(s)
        a = math.radians(-52 + 38 * k)                                        # orbit from front-right toward the front
        radius = 3.5 - .25 * k
        eye = V((radius * math.cos(a), radius * math.sin(a), 1.25 + .35 * k))
        look = V((.14, .1 + .12 * ease((t - 3.0) / 2.0), .82 + .06 * ease((t - 2.0) / 1.2)))
        return eye, look, 40

    def shots(self):
        return {'squat': ((2.1, -2.2, 1.15), (.14, 0, .72), 45, 5.6, 1.7), 'carry': ((2.9, -1.35, 1.4), (.1, .03, .95), 45, 5.6, 3.05),
                'place': ((2.6, -1.1, 1.75), (.02, .3, .98), 42, 5.6, 5.1), 'hall': ((3.6, -2.7, 2.1), (-.3, .6, .9), 30, None, 2.4),
                'hands': ((.95, -.75, 1.22), (.37, -.1, 1.08), 65, 4.0, 3.05)}

    def qa(self):
        """Balance, reach, hands on the handles, knee range, and clearances of the tote and knees."""
        margin, reach, miss, knee, elbow_gap, belt_gap, knee_gap, speed = [], [], [], [], [], [], [], 0
        hz = 120
        prev = None
        for i in range(int(DURATION * hz) + 1):
            t = i / hz
            com, mass = centre_of_mass(t)
            margin.append(min(com.x - FOOT['back'], FOOT['front'] - com.x, FOOT['outer'] - abs(com.y)))
            pelvis, turn, torso = frames(t)
            inv = torso.inverted()
            for s in (-1, 1):
                sh, el, wr, hand, frac, err = arm(t, s)
                reach.append(frac)
                if GRIP <= t < RELEASE:
                    miss.append(err)
                local = inv @ el
                elbow_gap.append(abs(local.y) - .17 - .034 if .2 < local.z < .48 and abs(local.x) < .12 else .1)
                hip, k, ankle, interior = leg(t, s)
                knee.append(interior)
                if k.z + .047 > STAND_TOP - .025 and abs(k.y) < .3:
                    knee_gap.append(.33 - .018 - (k.x + .055))
                if prev:
                    speed = max(speed, (hand - prev[s]).length * hz)
            prev = {s: arm(t, s)[3] for s in (-1, 1)}
            f = tote_frame(t)
            corners = [f @ V((x, y, 0)) for x in (-TOTE['depth'] / 2, TOTE['depth'] / 2) for y in (-TOTE['width'] / 2, TOTE['width'] / 2)]
            over = [c.z - BELT_TOP for c in corners if .345 - .012 < c.y < .848]
            if over and t >= GRIP:
                belt_gap.append(min(over))
        hidden = []
        for i in range(int(DURATION * 24)):
            t = i / 24
            self.at(t)
            eye, look, lens = self.camera_at(i / (DURATION * 24 - 1), t)
            name = self.first_hit(eye, tote_frame(t) @ V((0, 0, .12)), through=('tote', 'palm', 'finger', 'thumb', 'upper_arm', 'forearm', 'elbow', 'elbow_cap', 'wrist', 'palm_shell', 'thigh', 'knee_motor', 'knee_cap', 'hips', 'hip_shell', 'hip_motor'), stop_short=.2)
            if name:
                hidden.append((i, name))
        return dict(seconds=DURATION, tote_kg=MASS['tote'], robot_kg_assumed=round(centre_of_mass(0)[1], 1),
                    min_balance_margin_mm=round(min(margin) * 1000, 1), hand_to_handle_error_mm=round(max(miss) * 1000, 2), peak_arm_extension=round(max(reach), 3),
                    knee_interior_deg=[round(min(knee), 1), round(max(knee), 1)], elbow_to_chest_mm=round(min(elbow_gap) * 1000, 1),
                    tote_base_above_conveyor_mm=round(min(belt_gap) * 1000, 1), knee_to_stand_mm=round(min(knee_gap) * 1000, 1) if knee_gap else None,
                    peak_hand_speed_m_s=round(speed, 2), camera_frames_tote_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted kinematics; balance is the static centre of mass over the foot rectangle with assumed masses; no dynamics, grip force or joint torque model')


if __name__ == '__main__':
    run(Depot, 'humanoid', DURATION)
