"""Sixteenth benchmark: a collaborative arm picks screws from a feeder and drives them into a gearbox cover.
The arm stands at +y behind the part; the camera side is -y. Metres, z up.
  blender -b -P workbench/tools/studio/cobot.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, rod, run, slab  # noqa: E402

CYCLE, SCREWS = 2.9, 4
DURATION = CYCLE * SCREWS
TABLE = .9
BASE = V((0, .36, TABLE + .016))
SHOULDER_Z, UPPER, FORE = .16, .36, .32
OFF1, OFF2 = .11, .095                               # sideways offsets of the upper arm and forearm
TOOL, WRIST_UP = .2, .075                             # flange to bit tip, wrist-pitch axis above the flange
PART = V((-.09, .02, TABLE))
COVER_Z = TABLE + .105
HOLES = [PART + V((x, y, COVER_Z - TABLE)) for x, y in ((-.062, -.048), (.062, .048), (.062, -.048), (-.062, .048))]   # cross pattern
FEEDER = V((.2, -.03, TABLE + .083))
SCREW_LEN = .018
HOVER = .065


def tool(t):
    """Bit tip position, bit spin (rad), whether a screw is on the bit, and how many are seated."""
    n = min(SCREWS - 1, int(t / CYCLE))
    f = t / CYCLE - n
    hole = HOLES[n]
    seated_tip = hole + Z * .0045                                       # bit tip when the head is down
    engage = seated_tip + Z * (SCREW_LEN - .004)
    start = HOLES[n - 1] + Z * HOVER if n else V((.06, -.02, COVER_Z + .11))
    pick = FEEDER + Z * .002
    def arc(a, b, u):
        s = ease(u)
        return a.lerp(b, s) + Z * .035 * math.sin(math.pi * s)
    spin = n * 40.0
    if f < .2:
        p = arc(start, pick + Z * HOVER, f / .2)
    elif f < .32:
        p = (pick + Z * HOVER).lerp(pick, ease((f - .2) / .07)) if f < .27 else pick
    elif f < .38:
        p = pick.lerp(pick + Z * HOVER, ease((f - .32) / .06))
    elif f < .58:
        p = arc(pick + Z * HOVER, hole + Z * HOVER, (f - .38) / .2)
    elif f < .68:
        p = (hole + Z * HOVER).lerp(engage, ease((f - .58) / .1))
    elif f < .86:
        u = (f - .68) / .18
        p = engage.lerp(seated_tip, u)
        spin += u * (SCREW_LEN - .004) / .0008 * math.tau                   # one turn per 0.8 mm of pitch
    else:
        p = seated_tip.lerp(hole + Z * HOVER, ease((f - .86) / .14))
    return p, spin, .3 <= f < .86, n + (1 if f >= .86 else 0)


def solve(p):
    """Joint positions for a tool-down pose with its tip at p, and the joint angles (deg)."""
    flange = p + Z * TOOL
    wrist = flange + Z * WRIST_UP
    off = OFF1 - OFF2
    dx, dy = wrist.x - BASE.x, wrist.y - BASE.y
    r = math.hypot(dx, dy)
    yaw = math.atan2(dy, dx) - math.asin(max(-1, min(1, off / r)))
    ahead = V((math.cos(yaw), math.sin(yaw), 0))
    side = V((-ahead.y, ahead.x, 0))
    shoulder = BASE + Z * SHOULDER_Z
    reach = math.sqrt(r * r - off * off)
    d = V((reach, wrist.z - shoulder.z))
    dist = min(d.length, UPPER + FORE - .002)
    u = d.normalized()
    a = (UPPER**2 - FORE**2 + dist**2) / (2 * dist)
    h = math.sqrt(max(0, UPPER**2 - a * a))
    e = u * a + V((-u.y, u.x)) * h                                           # elbow up
    elbow = shoulder + ahead * e.x + Z * e.y
    end = shoulder + ahead * reach + Z * (wrist.z - shoulder.z)
    angles = (math.degrees(yaw), math.degrees(math.atan2(e.y, e.x)), math.degrees(math.atan2((end - elbow).z, (end - elbow).dot(ahead))))
    return shoulder, elbow, end, wrist, flange, side, ahead, angles, d.length / (UPPER + FORE)


class Cell(Stage):
    EXPOSURE = -.3
    WORLD = ((.42, .47, .55, 1), .45)

    def build(self):
        R = random.Random(4)
        plain = M.plain
        m = self.m = dict(
            floor=M.scanned('concrete_floor_painted', 2.4, value=.75), wall=M.scanned('brushed_concrete_2', 2.4, value=1.7),
            top=M.metal('bench_plate', (.3, .32, .34), .42, grime=.6), frame=M.paint('black_frame', (.02, .022, .026), .42, wear=.6),
            shell=M.paint('cobot_white', (.6, .62, .64), .25, wear=.12, grime=.2), joint=M.paint('joint_grey', (.06, .065, .072), .36, wear=.2),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.3), steel=plain('steel', (.55, .56, .58), .2, metallic=1.0),
            zinc=plain('zinc_screw', (.62, .64, .66), .28, metallic=1.0), housing=M.metal('cast_alu', (.34, .35, .36), .55, grime=.8),
            cover=M.metal('machined_alu', (.55, .56, .57), .28, grime=.15), black=plain('black', (.012, .012, .014), .45), rubber=plain('rubber', (.02, .02, .022), .7),
            yellow=M.paint('safety_yellow', (.7, .42, .008), .45, wear=.8), glow=plain('ring', (.1, .9, .35), .3, emit=(.05, 1, .3), strength=2),
            lamp=plain('lamp', (1, 1, 1), .3, emit=(1, .96, .9), strength=5), bin=M.paint('bin_blue', (.012, .09, .3), .45, wear=.6))
        slab('floor', -3, 3, -2.5, 2.5, m['floor'])
        box('wall', (6, .08, 2.8), (0, 1.35, 1.4), m['wall'], 0)
        box('bench', (.95, .74, .03), (0, .1, TABLE - .015), m['top'], .004)
        for x in (-.44, .44):
            for y in (-.23, .43):
                box('leg', (.05, .05, TABLE - .03), (x, y, (TABLE - .03) / 2), m['frame'], .004)
        for y in (-.23, .43):
            box('rail', (.88, .03, .05), (0, y, .25), m['frame'], .003)
        for x in (-.75, .75):
            box('floor_line', (.06, 1.9, .001), (x, -.1, .0006), m['yellow'], 0)
        # gearbox housing with its cover, on a locating fixture
        c = PART
        box('fixture', (.22, .19, .016), (c.x, c.y, TABLE + .008), m['frame'], .002)
        box('housing', (.17, .14, .07), (c.x, c.y, TABLE + .051), m['housing'], .018)
        box('flange', (.165, .135, .012), (c.x, c.y, TABLE + .086), m['housing'], .01)
        box('cover', (.16, .13, .012), (c.x, c.y, COVER_Z - .006), m['cover'], .006)
        geo.cyl('bearing_boss', (c.x, c.y, COVER_Z), (c.x, c.y, COVER_Z + .012), .036, m['cover'], 64, .003)
        geo.cyl('shaft', (c.x, c.y, COVER_Z + .012), (c.x, c.y, COVER_Z + .045), .011, m['steel'], 40, .002)
        box('key', (.004, .004, .024), (c.x + .0105, c.y, COVER_Z + .031), m['steel'], .0006)
        geo.cyl('side_boss', (c.x - .086, c.y, TABLE + .05), (c.x - .11, c.y, TABLE + .05), .028, m['housing'], 40, .004)
        for i in range(6):
            box('fin', (.006, .148, .045), (c.x - .06 + i * .024, c.y, TABLE + .048), m['housing'], .002)
        for h in HOLES:
            geo.cyl('counterbore', (h.x, h.y, h.z - .0004), (h.x, h.y, h.z + .0003), .0068, m['black'], 24, 0)
        geo.text('KX-GB40', (c.x, c.y - .052, COVER_Z + .0002), m['black'], .011, (0, 0, 0))
        # screw feeder: a vibratory rail presenting one screw at a time
        f = FEEDER
        box('feeder_body', (.09, .11, .055), (f.x + .01, f.y + .02, TABLE + .0275), m['joint'], .008)
        box('feeder_rail', (.018, .16, .012), (f.x, f.y + .055, TABLE + .061), m['steel'], .001)
        geo.lathe('feeder_bowl', (f.x + .015, f.y + .17, TABLE + .005), Z, [(.03, 0), (.065, .04), (.07, .07), (.066, .07), (.06, .043), (.028, .008)], m['steel'], 48, cap=False, bevel=.001)
        geo.cyl('pick_nest', (f.x, f.y, TABLE + .055), (f.x, f.y, f.z - SCREW_LEN), .0095, m['orange'], 32, .001)
        def screw(name):
            e = geo.empty(name, (0, 0, 0))
            for o in (geo.cyl('screw_head', (0, 0, -.0045), (0, 0, 0), .0058, m['zinc'], 24, .0006),
                      geo.cyl('screw_socket', (0, 0, -.0012), (0, 0, .0002), .0026, m['black'], 6, 0),
                      geo.cyl('screw_shank', (0, 0, -SCREW_LEN - .0045), (0, 0, -.0045), .0026, m['zinc'], 16, .0004)):
                o.parent = e
            return e
        self.screws = [screw(f'screw{i}') for i in range(SCREWS)]
        self.waiting = screw('waiting')
        for i in range(140):
            e = screw('loose')
            a, r = R.uniform(0, 6.28), math.sqrt(R.random()) * .028
            e.location = (f.x + .015 + r * math.cos(a), f.y + .17 + r * math.sin(a), TABLE + .033 + R.uniform(0, .012))
            e.rotation_euler = (R.uniform(1.45, 1.7), R.uniform(-.15, .15), R.uniform(0, 6.28))
        # parts bin, torque controller, task lamp
        box('bin', (.13, .17, .07), (-.33, .12, TABLE + .035), m['bin'], .008)
        box('controller', (.16, .1, .09), (.33, .3, TABLE + .045), m['frame'], .01)
        box('controller_screen', (.07, .002, .032), (.33, .249, TABLE + .058), M.plain('screen', (.01, .06, .1), .1, emit=(.03, .25, .35), strength=1.5), 0)
        geo.cyl('estop', (.38, .25, TABLE + .03), (.38, .232, TABLE + .03), .016, plain('red', (.5, .01, .008), .3), 24, .003)
        box('lamp_bar', (.55, .05, .02), (-.05, .18, TABLE + .78), m['lamp'], .005)
        # arm
        def mine(o):
            o['machine'] = True
            return o
        mine(geo.cyl('base_plate', (BASE.x, BASE.y, TABLE), (BASE.x, BASE.y, TABLE + .016), .085, m['steel'], 64, .003))
        mine(geo.cyl('base', (BASE.x, BASE.y, BASE.z), (BASE.x, BASE.y, BASE.z + .095), .064, m['joint'], 64, .01))
        mine(geo.cyl('base_ring', (BASE.x, BASE.y, BASE.z + .095), (BASE.x, BASE.y, BASE.z + .103), .066, m['glow'], 64, .001))
        def joint(name, radius, length):
            parts = [mine(geo.cyl(name, (0, 0, -length / 2), (0, 0, length / 2), radius, m['shell'], 56, radius * .22)),
                     mine(geo.cyl(name + '_cap', (0, 0, length / 2 - .001), (0, 0, length / 2 + .012), radius * .88, m['joint'], 56, .004)),
                     mine(geo.cyl(name + '_ring', (0, 0, length / 2 - .004), (0, 0, length / 2 + .001), radius * 1.012, m['orange'], 56, .0006))]
            e = geo.empty(name, (0, 0, 0))
            e.rotation_mode = 'QUATERNION'
            for o in parts:
                o.parent = e
            return e
        self.j = dict(turret=joint('turret', .062, .12), shoulder=joint('shoulder', .062, .13), elbow_a=joint('elbow_a', .05, .1), elbow_b=joint('elbow_b', .05, .1),
                      wrist1=joint('wrist1', .042, .085), wrist2=joint('wrist2', .04, .09), wrist3=joint('wrist3', .04, .06))
        self.upper = mine(rod('upper_arm', UPPER - .02, .047, .043, m['shell'], 48))
        self.fore = mine(rod('forearm', FORE - .02, .039, .034, m['shell'], 48))
        head = self.driver = geo.empty('driver', (0, 0, 0))
        for o in (geo.cyl('flange_ring', (0, 0, TOOL - .012), (0, 0, TOOL), .034, m['steel'], 48, .002),
                  box('driver_body', (.058, .058, .095), (0, 0, TOOL - .062), m['joint'], .014),
                  geo.cyl('driver_nose', (0, 0, .048), (0, 0, TOOL - .108), .016, m['steel'], 40, .002),
                  box('driver_trim', (.06, .002, .01), (0, -.0295, TOOL - .04), m['orange'], .0006)):
            mine(o).parent = head
        self.bit = geo.empty('bit', (0, 0, 0))
        self.bit.parent = head
        for o in (geo.cyl('bit_shaft', (0, 0, .001), (0, 0, .05), .0032, m['zinc'], 6, 0),
                  geo.cyl('bit_sleeve', (0, 0, .03), (0, 0, .05), .0075, m['joint'], 32, .001),
                  box('bit_mark', (.0016, .0152, .012), (0, 0, .04), m['yellow'], 0)):
            mine(o).parent = self.bit
        self.cable = [mine(geo.cyl('tool_cable', (0, 0, 0), (0, 0, 1), .0055, m['rubber'], 10, 0)) for _ in range(3)]
        for o in self.cable:
            o.rotation_mode = 'QUATERNION'
        area('key', (-.7, -.7, 1.9), 14, .4, tuple(PART))
        area('fill', (.9, -.5, 1.45), 5, .7, tuple(PART), (.9, .94, 1))
        area('rim', (.5, .85, 1.75), 16, .25, (0, .2, TABLE + .3), (.82, .9, 1))
        area('bar', (-.05, .18, TABLE + .75), 5, .5, (0, .05, TABLE))

    def pose(self, t):
        p, spin, on_bit, seated = tool(t)
        shoulder, elbow, end, wrist, flange, side, ahead, *_ = solve(p)
        s1 = shoulder + side * OFF1
        e1 = elbow + side * OFF1
        e2 = elbow + side * (OFF1 - OFF2)
        w1 = end + side * (OFF1 - OFF2)
        def put(name, at, axis):
            self.j[name].location = at
            self.j[name].rotation_quaternion = axis.to_track_quat('Z', 'Y')
        put('turret', V((BASE.x, BASE.y, shoulder.z - .01)), Z)
        put('shoulder', s1 - side * .01, side)
        put('elbow_a', e1, side)
        put('elbow_b', e2 + side * .004, -side)
        aim_rod(self.upper, s1 + (e1 - s1).normalized() * .03, e1)
        aim_rod(self.fore, e2 + (w1 - e2).normalized() * .025, w1)
        put('wrist1', w1 + side * .004, side)
        put('wrist2', flange + Z * (WRIST_UP - .012), Z)
        put('wrist3', flange + Z * .03, -Z)
        self.driver.location = p
        self.driver.rotation_euler = (0, 0, math.atan2(ahead.y, ahead.x) + math.pi / 2)
        self.bit.rotation_euler = (0, 0, spin)
        pts = [w1 + side * .055, w1 + side * .08 + Z * .01, flange + side * .085 - Z * .01, p + Z * (TOOL - .07) + self.driver.rotation_euler.to_matrix() @ V((0, .035, 0))]
        for o, u, v in zip(self.cable, pts, pts[1:]):                       # geo.cyl runs from z 0 to 1
            aim_rod(o, u, v)
            o.scale = (1, 1, (v - u).length)
        for i, screw in enumerate(self.screws):
            done = t >= (i + .86) * CYCLE
            carried = on_bit and i == int(t / CYCLE)
            screw.hide_render = screw.hide_viewport = False
            for o in screw.children:
                o.hide_render = o.hide_viewport = not (done or carried)
            if done:
                screw.location, screw.rotation_euler = HOLES[i] + Z * .0045, (0, 0, 0)
            elif carried:
                screw.location, screw.rotation_euler = p, (0, 0, spin)
        f = (t / CYCLE) % 1.0
        for o in self.waiting.children:
            o.hide_render = o.hide_viewport = .3 <= f < .5
        self.waiting.location = FEEDER

    def camera_at(self, s, t):
        s = ease(s)
        p = tool(t)[0]
        eye = V((.84, -.98, TABLE + .74)).lerp(V((-.64, -.98, TABLE + .64)), s)
        look = V((-.01, .14, TABLE + .25)).lerp(V((p.x, p.y, p.z + .08)), .15)
        return eye, look, 37

    def shots(self):
        return {'cell': ((1.05, -1.15, TABLE + .72), (-.02, .16, TABLE + .16), 45, 8, CYCLE * 1.55),
                'drive': (tuple(HOLES[2] + V((.16, -.2, .11))), tuple(HOLES[2] + V((-.005, 0, .028))), 65, 8, CYCLE * 2.77),
                'pick': (tuple(FEEDER + V((.13, -.22, .11))), tuple(FEEDER + V((0, .02, .02))), 60, 8, CYCLE * 1.29),
                'cover': ((PART.x - .16, -.27, COVER_Z + .19), (PART.x, PART.y, COVER_Z), 55, 11, DURATION - .001)}

    def qa(self):
        """Screw position, reach, joint and tool speeds, height over the part while travelling and visibility."""
        hz = 240
        prev = None
        speeds, tcp, reach, over = [0, 0, 0], 0, [], []
        for i in range(int(DURATION * hz)):
            t = i / hz
            p, *_ = tool(t)
            *_, angles, frac = solve(p)
            reach.append(frac)
            if prev:
                for k in range(3):
                    d = (angles[k] - prev[0][k] + 180) % 360 - 180
                    speeds[k] = max(speeds[k], abs(d) * hz)
                tcp = max(tcp, (p - prev[1]).length * hz)
            prev = (angles, p)
            if abs(p.x - PART.x) < .09 and abs(p.y - PART.y) < .075 and min(math.hypot(p.x - h.x, p.y - h.y) for h in HOLES) > .004:
                shaft = math.hypot(p.x - PART.x, p.y - PART.y) < .022
                over.append(p.z - (COVER_Z + (.045 if shaft else .012)) - (SCREW_LEN + .0045 if tool(t)[2] else 0))
        err = [(tool((n + .859) * CYCLE)[0] - Z * .0045 - HOLES[n]).length for n in range(SCREWS)]
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            p = tool(t)[0]
            name = self.first_hit(eye, p + Z * .02, through=('bit_shaft', 'bit_sleeve', 'bit_mark', 'driver_nose', 'screw_head', 'screw_shank', 'screw_socket', 'tool_cable'), stop_short=.014)
            if name:
                hidden.append((f, name))
        return dict(seconds=round(DURATION, 2), screws=SCREWS, cycle_s=CYCLE, screw_position_error_mm=round(max(err) * 1000, 3),
                    peak_reach_fraction=round(max(reach), 3), peak_base_shoulder_forearm_deg_s=[round(v) for v in speeds], assumed_joint_limit_deg_s=180,
                    peak_tool_speed_m_s=round(tcp, 2), assumed_tool_speed_limit_m_s=1.0, min_height_over_part_between_holes_mm=round(min(over) * 1000, 1) if over else None,
                    camera_frames_tool_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted inverse kinematics; no torque control, force limiting, person detection or safety rating')


if __name__ == '__main__':
    run(Cell, 'cobot', DURATION)
