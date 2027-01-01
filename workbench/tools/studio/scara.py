"""Fourteenth benchmark: a SCARA places chips from a tray onto a circuit board on a fixture.
The arm's base is at +y, the camera side is -y. Metres, z up.
  blender -b -P workbench/tools/studio/scara.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

CYCLE, PICKS = 1.4, 5
DURATION = CYCLE * PICKS
L1, L2 = .22, .18
BASE = V((.02, .27, 0))
TABLE = .9
BOARD_TOP = TABLE + .0266
CHIP = .017, .017, .0024
BOARD = V((-.075, 0, 0))                                   # centre of the board
TRAY = V((.15, .02, 0))
SITES = [BOARD + V((x, y, BOARD_TOP)) for x, y in ((-.052, -.028), (-.008, -.028), (.036, -.028), (-.03, .022), (.022, .022))]
FEED = [TRAY + V((x, y, TABLE + .019)) for x, y in ((-.022, -.022), (.022, -.022), (-.022, .022), (.022, .022), (-.022, .066))]
HIGH = .045


def move(a, b, u):
    """Up, across, down: the shape of a real pick-and-place move."""
    lift = V((0, 0, HIGH))
    if u < .28:
        return a.lerp(a + lift, ease(u / .28))
    if u > .72:
        return (b + lift).lerp(b, ease((u - .72) / .28))
    s = ease((u - .28) / .44)
    return (a + lift).lerp(b + lift, s)


def tool(t):
    """Suction tip position, its rotation, and which chip (if any) it carries."""
    n = min(PICKS - 1, int(t / CYCLE))
    f = t / CYCLE - n
    pick = FEED[n] + Z * CHIP[2]
    place = SITES[n] + Z * CHIP[2]
    before = (SITES[n - 1] + Z * CHIP[2]) if n else V((.05, -.03, TABLE + .085))
    skew = math.radians((-9, 7, -5, 11, -7)[n])                               # chips sit slightly turned in the tray
    if f < .34:
        return move(before, pick, f / .34), skew, None
    if f < .42:
        return pick, skew, n if f > .38 else None
    if f < .86:
        u = (f - .42) / .44
        return move(pick, place, u), skew * (1 - ease((u - .3) / .4)), n
    return place, 0.0, n if f < .93 else None


def joints(p):
    """Shoulder and elbow angles (radians) for a tool point, and the elbow position."""
    dx, dy = p.x - BASE.x, p.y - BASE.y
    r2 = dx * dx + dy * dy
    c = (r2 - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    q2 = math.acos(max(-1, min(1, c)))
    q1 = math.atan2(dy, dx) - math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2))
    return q1, q2, BASE + V((math.cos(q1) * L1, math.sin(q1) * L1, 0))


def chip(m, name, parent=None):
    e = geo.empty(name, (0, 0, 0))
    parts = [box('chip_body', (CHIP[0], CHIP[1], CHIP[2]), (0, 0, CHIP[2] / 2), m['epoxy'], .0004),
             geo.cyl('chip_dot', (-.005, -.005, CHIP[2]), (-.005, -.005, CHIP[2] + .00008), .0011, m['mark'], 16, 0),
             geo.text('KX7', (.001, .001, CHIP[2] + .00006), m['mark'], .0042, (0, 0, 0))]
    for i in range(8):
        v = -.0063 + i * .0018
        for at, size in (((v, CHIP[1] / 2 + .0013, .0006), (.0007, .0028, .0003)), ((v, -CHIP[1] / 2 - .0013, .0006), (.0007, .0028, .0003)),
                         ((CHIP[0] / 2 + .0013, v, .0006), (.0028, .0007, .0003)), ((-CHIP[0] / 2 - .0013, v, .0006), (.0028, .0007, .0003))):
            parts.append(box('lead', size, at, m['tin'], 0))
    for o in parts:
        o.parent = e
    return e


class Bench(Stage):
    EXPOSURE = -.25
    WORLD = ((.45, .5, .58, 1), .5)

    def build(self):
        R = random.Random(8)
        plain = M.plain
        m = self.m = dict(
            floor=M.scanned('concrete_floor_painted', 2.4, value=.7), mat=plain('esd_mat', (.018, .05, .075), .62),
            plate=M.metal('fixture_alu', (.5, .52, .54), .34, grime=.25), black=M.paint('black_anodised', (.022, .024, .028), .36, wear=.25),
            white=M.paint('arm_white', (.62, .64, .65), .26, wear=.15, grime=.2), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.3),
            steel=plain('ground_steel', (.6, .62, .65), .14, metallic=1.0), pcb=plain('solder_mask', (.008, .11, .045), .24),
            trace=plain('trace', (.015, .19, .075), .24), gold=plain('gold', (.85, .58, .2), .25, metallic=1.0), tin=plain('tin', (.7, .71, .72), .28, metallic=1.0),
            epoxy=plain('epoxy', (.012, .012, .013), .38), mark=plain('marking', (.38, .39, .4), .5), silk=plain('silk', (.75, .76, .72), .55),
            tan=plain('tantalum', (.6, .33, .04), .35), cer=plain('ceramic', (.34, .21, .1), .42), alucap=plain('cap_can', (.65, .66, .68), .22, metallic=1.0),
            tray=plain('jedec', (.03, .03, .034), .5), hose=plain('air_line', (.01, .12, .45), .3), wire=plain('cable', (.015, .015, .017), .5),
            lamp=plain('lamp', (1, 1, 1), .3, emit=(1, .96, .9), strength=5), green=plain('status', (.02, .5, .1), .3, emit=(.05, 1, .2), strength=2.5))
        slab('floor', -3, 3, -2, 2.5, m['floor'])
        box('bench', (1.1, .8, .045), (0, .08, TABLE - .0225), m['mat'], .008)
        for x in (-.5, .5):
            for y in (-.28, .44):
                box('bench_leg', (.05, .05, TABLE - .045), (x, y, (TABLE - .045) / 2), m['black'], .006)
        box('wall', (4, .08, 2.6), (0, .95, 1.3), M.scanned('brushed_concrete_2', 2.4, value=.85), 0)
        # fixture and circuit board
        box('fixture', (.25, .17, .012), (BOARD.x, 0, TABLE + .006), m['plate'], .002)
        top = TABLE + .012
        for x in (-.105, .105):
            for y in (-.065, .065):
                geo.cyl('standoff', (BOARD.x + x, y, top), (BOARD.x + x, y, TABLE + .025), .0045, m['tin'], 6, .0004)
        box('board', (.225, .145, .0016), (BOARD.x, 0, BOARD_TOP - .0008), m['pcb'], .0003)
        for x in (-.105, .105):
            for y in (-.065, .065):
                geo.cyl('screw', (BOARD.x + x, y, BOARD_TOP), (BOARD.x + x, y, BOARD_TOP + .0022), .004, m['steel'], 20, .0005)
        z = BOARD_TOP
        for i, s in enumerate(SITES):
            for k in range(8):                                                   # pads under the leads
                v = -.0063 + k * .0018
                for at, size in (((v, CHIP[1] / 2 + .0017), (.0009, .0032)), ((v, -CHIP[1] / 2 - .0017), (.0009, .0032)),
                                 ((CHIP[0] / 2 + .0017, v), (.0032, .0009)), ((-CHIP[0] / 2 - .0017, v), (.0032, .0009))):
                    box('pad', (*size, .0001), (s.x + at[0], s.y + at[1], z + .00005), m['gold'], 0)
            geo.text(f'U{i + 1}', (s.x, s.y - .0158, z + .0001), m['silk'], .0045, (0, 0, 0))
        for _ in range(90):                                                      # routed traces
            x, y = BOARD.x + R.uniform(-.095, .06), R.uniform(-.06, .06)
            a, b = R.uniform(.01, .05), R.uniform(.004, .016)
            box('trace', (a, .0006, .00006), (x + a / 2, y, z + .00003), m['trace'], 0)
            box('trace', (b * 1.41, .0006, .00006), (x + a + b / 2, y + b / 2, z + .00003), m['trace'], 0, math.radians(45))
            geo.cyl('via', (x, y, z), (x, y, z + .00012), .0009, m['gold'], 10, 0)
        def clear_of_sites(x, y, r=.018):
            return all(abs(x - s.x) > r or abs(y - s.y) > r for s in SITES)
        placed = 0
        while placed < 120:
            x, y = BOARD.x + R.uniform(-.095, .085), R.uniform(-.058, .058)
            if not clear_of_sites(x, y):
                continue
            placed += 1
            turn = R.choice((0, math.pi / 2))
            body = m['cer'] if R.random() < .6 else m['epoxy']
            box('passive', (.0032, .0016, .0009), (x, y, z + .00045), body, .0001, turn)
            for e in (-.0017, .0017):
                d = V((math.cos(turn) * e, math.sin(turn) * e, 0))
                box('terminal', (.0007, .0017, .001), V((x, y, z + .0005)) + d, m['tin'], .0001, turn)
        for x, y in ((.07, .045), (.07, .012), (.07, -.021)):
            geo.cyl('electrolytic', (BOARD.x + x, y, z), (BOARD.x + x, y, z + .011), .006, m['alucap'], 32, .001)
            geo.cyl('cap_base', (BOARD.x + x, y, z), (BOARD.x + x, y, z + .0012), .0068, m['epoxy'], 32, .0002)
        box('connector', (.012, .07, .011), (BOARD.x - .104, 0, z + .0055), m['epoxy'], .0008)
        for i in range(12):
            box('pin', (.001, .0012, .012), (BOARD.x - .104, -.028 + i * .0051, z + .012), m['gold'], .0002)
        geo.text('KINETIC  CTRL-A  REV 3', (BOARD.x - .02, -.065, z + .0001), m['silk'], .006, (0, 0, 0))
        # tray of chips
        box('tray', (.1, .14, .012), (TRAY.x, .04, TABLE + .006), m['tray'], .002)
        self.chips = [chip(m, f'chip{i}') for i in range(PICKS)]
        for i in range(3):
            for j in range(4):
                p = TRAY + V((-.022 + i * .044 - (0 if i < 2 else .022), -.022 + j * .044, 0))
                if p.y < .1:
                    box('pocket', (.022, .022, .007), (p.x, p.y, TABLE + .0155), m['tray'], .001)
        # robot
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o
        mine(box('robot_plate', (.16, .16, .016), (BASE.x, BASE.y, TABLE + .008), m['plate'], .004))
        mine(geo.cyl('pedestal', (BASE.x, BASE.y, TABLE + .016), (BASE.x, BASE.y, TABLE + .13), .058, m['white'], 64, .01))
        mine(geo.cyl('pedestal_ring', (BASE.x, BASE.y, TABLE + .13), (BASE.x, BASE.y, TABLE + .138), .055, m['orange'], 64, .002))
        self.arm1, self.arm2, self.quill = geo.empty('arm1', (0, 0, 0)), geo.empty('arm2', (0, 0, 0)), geo.empty('quill', (0, 0, 0))
        def capsule(name, length, r0, r1, z0, z1, mat, parent):
            loop = [(r0 * math.cos(a), r0 * math.sin(a)) for a in (math.pi / 2 + i * math.pi / 16 for i in range(17))]
            loop += [(length + r1 * math.cos(a), r1 * math.sin(a)) for a in (-math.pi / 2 + i * math.pi / 16 for i in range(17))]
            rows = [[(x, y, z0) for x, y in loop], [(x, y, z1) for x, y in loop]]
            return mine(geo.rings(name, rows, mat, True, bevel=.008), parent)
        capsule('link1', L1, .056, .043, TABLE + .138, TABLE + .182, m['white'], self.arm1)
        mine(geo.cyl('cap1', (0, 0, .0), (0, 0, TABLE + .196), .001, m['black'], 12, 0), self.arm1).hide_render = True
        mine(geo.cyl('shoulder_cap', (0, 0, TABLE + .182), (0, 0, TABLE + .194), .04, m['black'], 48, .003), self.arm1)
        capsule('link2', L2, .044, .036, TABLE + .184, TABLE + .234, m['white'], self.arm2)
        mine(box('motor_cover', (.1, .07, .04), (.03, 0, TABLE + .254), m['black'], .018), self.arm2)
        mine(box('stripe', (.08, .002, .008), (.09, -.043, TABLE + .21), m['orange'], .0008), self.arm2)
        mine(geo.text('KINETIC  S4', (.085, -.0433, TABLE + .225), m['black'], .012, (math.pi / 2, 0, 0)), self.arm2)
        mine(geo.cyl('status_led', (.07, 0, TABLE + .274), (.07, 0, TABLE + .279), .006, m['green'], 20, .001), self.arm2)
        mine(geo.cyl('quill_bearing', (L2, 0, TABLE + .234), (L2, 0, TABLE + .25), .022, m['black'], 40, .002), self.arm2)
        q = self.quill
        mine(geo.cyl('spline', (0, 0, .03), (0, 0, .29), .0085, m['steel'], 40, .001), q)
        mine(geo.cyl('stop_collar', (0, 0, .275), (0, 0, .292), .015, m['black'], 40, .002), q)
        mine(geo.cyl('tool_holder', (0, 0, .018), (0, 0, .034), .0125, m['plate'], 40, .001), q)
        mine(geo.cyl('nozzle', (0, 0, .005), (0, 0, .018), .005, m['steel'], 32, .0004), q)
        mine(geo.cyl('tip', (0, 0, 0), (0, 0, .005), .0068, m['wire'], 32, .0006), q)
        mine(geo.tube('air_line', [(.006, 0, .03), (.024, -.012, .06), (.028, -.006, .14), (.01, .002, .19)], .003, m['hose'], 10), q)
        mine(geo.tube('dress', [(0, .03, TABLE + .27), (.03, .075, TABLE + .34), (.12, .06, TABLE + .33), (.17, .01, TABLE + .262)], .009, m['wire'], 12), self.arm2)
        # up-looking camera, ring light and bench lamp
        geo.cyl('vision_body', (.06, -.085, TABLE), (.06, -.085, TABLE + .03), .022, m['black'], 40, .003)
        geo.cyl('vision_lens', (.06, -.085, TABLE + .03), (.06, -.085, TABLE + .034), .015, plain('lens', (.01, .015, .03), .02), 40, .001)
        for i in range(24):
            a = i * math.tau / 24
            geo.cyl('ring_led', (.06 + .019 * math.cos(a), -.085 + .019 * math.sin(a), TABLE + .03), (.06 + .019 * math.cos(a), -.085 + .019 * math.sin(a), TABLE + .0315), .0018, m['lamp'], 8, 0)
        for i in range(2):
            x = -.32 - i * .11
            box('bin', (.09, .14, .06), (x, .2, TABLE + .03), m['orange'] if i == 0 else m['black'], .006)
            box('bin_label', (.055, .002, .022), (x, .129, TABLE + .035), m['silk'], 0)
        box('lamp_bar', (.62, .05, .025), (-.02, .16, TABLE + .52), m['lamp'], .006)
        for x in (-.34, .3):
            geo.cyl('lamp_post', (x, .42, TABLE), (x, .17, TABLE + .52), .009, m['black'], 16, .001)
        area('key', (-.45, -.4, 1.45), 5, .35, (0, 0, TABLE))
        area('fill', (.6, -.3, 1.25), 2.5, .5, (0, 0, TABLE), (.88, .93, 1))
        area('rim', (.35, .6, 1.4), 6, .2, (0, .05, TABLE), (.82, .9, 1))
        area('bar', (-.02, .16, TABLE + .49), 2.5, .4, (0, 0, TABLE))

    def pose(self, t):
        p, turn, carried = tool(t)
        q1, q2, elbow = joints(p)
        self.arm1.location, self.arm1.rotation_euler = (BASE.x, BASE.y, 0), (0, 0, q1)
        self.arm2.location, self.arm2.rotation_euler = (elbow.x, elbow.y, 0), (0, 0, q1 + q2)
        self.quill.location, self.quill.rotation_euler = p, (0, 0, turn)
        for i, c in enumerate(self.chips):
            done = t >= (i + .93) * CYCLE
            if carried == i:
                c.location, c.rotation_euler = p - Z * CHIP[2], (0, 0, turn)
            elif done:
                c.location, c.rotation_euler = SITES[i], (0, 0, 0)
            else:
                c.location, c.rotation_euler = FEED[i], (0, 0, math.radians((-9, 7, -5, 11, -7)[i]))

    def camera_at(self, s, t):
        s = ease(s)
        p, *_ = tool(t)
        eye = V((.46, -.5, TABLE + .39)).lerp(V((-.36, -.46, TABLE + .33)), s)
        look = V((.015, .07, TABLE + .09)).lerp(V((-.04, .06, TABLE + .075)), s).lerp(V((p.x, p.y, TABLE + .075)), .25)
        return eye, look, 42

    def shots(self):
        return {'cell': ((.62, -.78, TABLE + .52), (-.01, .08, TABLE + .1), 45, 8, 1.6),
                'place': (tuple(SITES[1] + V((.075, -.11, .065))), tuple(SITES[1] + V((0, 0, .012))), 60, 7, CYCLE * 1.9),
                'pick': (tuple(FEED[2] + V((.09, -.15, .085))), tuple(FEED[2] + V((0, 0, .015))), 60, 7, CYCLE * 2.40),
                'board': ((BOARD.x - .01, -.17, TABLE + .22), (BOARD.x, -.005, BOARD_TOP), 55, 11, DURATION)}

    def qa(self):
        """Placement, reach, joint speeds, carried-chip clearance and visibility of the placement."""
        hz = 480
        prev, speed1, speed2, reach, gap = None, 0, 0, [], []
        tall = [(V((BOARD.x + .07, y, 0)), .006, BOARD_TOP + .011) for y in (.045, .012, -.021)] + [(V((BOARD.x - .104, 0, 0)), .035, BOARD_TOP + .018)]
        for i in range(int(DURATION * hz)):
            t = i / hz
            p, turn, carried = tool(t)
            q1, q2, _ = joints(p)
            reach.append(math.hypot(p.x - BASE.x, p.y - BASE.y) / (L1 + L2))
            if prev:
                d1 = (q1 - prev[0] + math.pi) % math.tau - math.pi
                speed1, speed2 = max(speed1, abs(d1) * hz), max(speed2, abs(q2 - prev[1]) * hz)
            prev = (q1, q2)
            bottom = p.z - (CHIP[2] if carried is not None else 0)
            for at, r, top in tall:
                if math.hypot(p.x - at.x, p.y - at.y) < r + CHIP[0] / 2:
                    gap.append(bottom - top)
        errors = [(tool((n + .9) * CYCLE)[0] - Z * CHIP[2] - SITES[n]).length for n in range(PICKS)]
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            p = tool(t)[0]
            name = self.first_hit(eye, p + Z * .003, through=('tip', 'nozzle', 'chip_body', 'chip_dot', 'lead', 'Text', 'tool_holder'), stop_short=.012)
            if name:
                hidden.append((f, name))
        return dict(seconds=round(DURATION, 2), placements=PICKS, cycle_s=CYCLE, placement_error_mm=round(max(errors) * 1000, 4),
                    peak_reach_fraction=round(max(reach), 3), peak_shoulder_deg_s=round(math.degrees(speed1)), peak_elbow_deg_s=round(math.degrees(speed2)),
                    assumed_joint_limits_deg_s=[450, 700], lowest_pass_over_tall_parts_mm=round(min(gap) * 1000, 1) if gap else None,
                    camera_frames_tool_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted inverse kinematics; no vision system, vacuum, solder paste or placement force modelled')


if __name__ == '__main__':
    run(Bench, 'scara', DURATION)
