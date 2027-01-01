"""Eighteenth benchmark: a tabletop arm-rehabilitation robot guides its forearm cradle out to targets and back.
The patient's side is -y. No person is modelled. Metres, z up.
  blender -b -P workbench/tools/studio/rehab.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, run, slab  # noqa: E402

EACH, REACHES = 2.0, 4
DURATION = EACH * REACHES
TABLE = .74
L1, L2 = .27, .25
BASE = V((.02, .33, 0))
HOME = V((0, -.06, 0))
RADIUS = .14
ANGLES = [150, 105, 60, 20]                                        # directions of the four targets, from +x
TARGETS = [HOME + V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) * RADIUS for a in ANGLES]


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)                      # minimum-jerk profile


def hand(t):
    """Handle position and the index of the active target."""
    n = min(REACHES - 1, int(t / EACH))
    f = t / EACH - n
    if f < .45:
        u = smooth(f / .45)
    elif f < .55:
        u = 1.0
    else:
        u = 1 - smooth((f - .55) / .45)
    return HOME.lerp(TARGETS[n], u), n, f


def elbow_of(p):
    dx, dy = p.x - BASE.x, p.y - BASE.y
    r2 = dx * dx + dy * dy
    q2 = math.acos(max(-1, min(1, (r2 - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
    q1 = math.atan2(dy, dx) - math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2))
    return BASE + V((math.cos(q1) * L1, math.sin(q1) * L1, 0)), q1, q2


class Clinic(Stage):
    EXPOSURE = -.35
    WORLD = ((.6, .68, .78, 1), .55)

    def build(self):
        R = random.Random(12)
        plain = M.plain
        m = self.m = dict(
            floor=plain('vinyl', (.23, .27, .28), .35), wall=plain('clinic_wall', (.56, .6, .6), .75), top=plain('table_laminate', (.6, .52, .4), .32),
            mat=plain('therapy_mat', (.018, .04, .075), .75), white=M.paint('device_white', (.66, .68, .69), .24, wear=.08, grime=.08),
            grey=M.paint('device_grey', (.09, .1, .11), .36, wear=.15), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.15),
            steel=plain('steel', (.6, .62, .65), .18, metallic=1.0), pad=plain('gel_pad', (.012, .05, .1), .6), strap=plain('strap', (.015, .015, .018), .85),
            line=plain('guide_line', (.3, .33, .36), .6), idle=plain('target_idle', (.05, .2, .25), .4, emit=(.05, .3, .35), strength=.6),
            lit=plain('target_lit', (.9, .35, .02), .4, emit=(1, .38, .03), strength=4), screen=plain('screen', (.004, .012, .022), .08, emit=(.008, .03, .05), strength=1),
            dot=plain('cursor', (.8, .9, 1), .3, emit=(.8, .92, 1), strength=3), done=plain('done', (.02, .5, .15), .3, emit=(.05, 1, .3), strength=2),
            ui=plain('ui_text', (.6, .75, .85), .4, emit=(.6, .78, .9), strength=1.4), frame=plain('window_frame', (.75, .75, .73), .4),
            sky=plain('daylight', (.6, .7, .9), .5, emit=(.68, .78, 1), strength=1.8), curtain=plain('curtain', (.12, .3, .32), .9))
        slab('floor', -3, 3, -2.5, 2.5, m['floor'])
        box('wall', (6, .08, 2.6), (0, 1.25, 1.3), m['wall'], 0)
        box('window', (.9, .02, .9), (-.95, 1.2, 1.5), m['sky'], 0)
        for x in (-1.41, -.95, -.49):
            box('mullion', (.03, .03, .95), (x, 1.18, 1.5), m['frame'], .004)
        for i in range(14):
            x = .8 + i * .075
            geo.cyl('curtain_fold', (x, 1.15 + .035 * (i % 2), .35), (x, 1.15 + .035 * (i % 2), 2.25), .045, m['curtain'], 20, .004)
        geo.cyl('curtain_rail', (.72, 1.16, 2.27), (1.85, 1.16, 2.27), .012, m['steel'], 16, .001)
        box('table', (1.1, .78, .035), (0, .08, TABLE - .0175), m['top'], .012)
        for x in (-.48, .48):
            for y in (-.24, .4):
                geo.cyl('table_leg', (x, y, 0), (x, y, TABLE - .035), .028, m['steel'], 24, .002)
        z = TABLE
        box('mat', (.56, .4, .004), (0, .0, z + .002), m['mat'], .02)
        home = HOME + Z * (z + .0042)
        for i in range(48):
            a, b = i * math.tau / 48, (i + .55) * math.tau / 48
            geo.tube('ring', [home + V((math.cos(c) * RADIUS, math.sin(c) * RADIUS, 0)) for c in (a, (a + b) / 2, b)], .0012, m['line'], 6)
        for p in TARGETS:
            d = p - HOME
            for k in range(1, 9):
                q = home + d * (k / 9)
                geo.cyl('guide', q, q + Z * .0004, .0022, m['line'], 10, 0)
        geo.cyl('home_mark', home, home + Z * .0006, .016, m['idle'], 40, 0)
        self.targets = []
        for p in TARGETS:
            at = p + Z * (z + .0042)
            geo.cyl('target_rim', at, at + Z * .0012, .024, m['steel'], 48, .0004)
            on = geo.cyl('target_on', at + Z * .0012, at + Z * .0022, .018, m['lit'], 48, .0004)
            off = geo.cyl('target_off', at + Z * .0012, at + Z * .0022, .018, m['idle'], 48, .0004)
            self.targets.append((on, off))
        # robot: base column, two links, cradle
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o
        def soft(o):
            for p in o.data.polygons:
                p.use_smooth = True
            for mod in o.modifiers:
                if mod.type == 'BEVEL':
                    mod.segments, mod.harden_normals = 7, True
            return o
        soft(mine(box('base_housing', (.2, .13, .055), (BASE.x, BASE.y + .015, z + .0275), m['grey'], .025)))
        mine(geo.cyl('base_column', (BASE.x, BASE.y, z + .05), (BASE.x, BASE.y, z + .1), .052, m['white'], 64, .01))
        mine(geo.cyl('base_ring', (BASE.x, BASE.y, z + .1), (BASE.x, BASE.y, z + .106), .05, m['orange'], 64, .001))
        self.link1, self.link2 = geo.empty('link1', (0, 0, 0)), geo.empty('link2', (0, 0, 0))
        def capsule(name, length, r0, r1, z0, z1, mat, parent):
            loop = [(r0 * math.cos(a), r0 * math.sin(a)) for a in (math.pi / 2 + i * math.pi / 16 for i in range(17))]
            loop += [(length + r1 * math.cos(a), r1 * math.sin(a)) for a in (-math.pi / 2 + i * math.pi / 16 for i in range(17))]
            return mine(geo.rings(name, [[(x, y, z0) for x, y in loop], [(x, y, z1) for x, y in loop]], mat, True, bevel=.007), parent)
        capsule('arm1', L1, .045, .035, z + .108, z + .136, m['white'], self.link1)
        mine(geo.cyl('cap1', (0, 0, z + .136), (0, 0, z + .146), .032, m['grey'], 48, .002), self.link1)
        capsule('arm2', L2, .033, .027, z + .08, z + .106, m['white'], self.link2)
        mine(geo.cyl('elbow_post', (0, 0, z + .078), (0, 0, z + .14), .022, m['steel'], 40, .002), self.link2)
        mine(geo.cyl('elbow_cap', (0, 0, z + .14), (0, 0, z + .15), .03, m['grey'], 40, .002), self.link2)
        mine(box('stripe', (.1, .002, .007), (.12, -.031, z + .093), m['orange'], .0006), self.link2)
        c = self.cradle = geo.empty('cradle', (0, 0, 0))
        mine(geo.cyl('swivel', (0, 0, z + .072), (0, 0, z + .11), .016, m['steel'], 32, .002), c)
        mine(geo.cyl('sensor', (0, 0, z + .108), (0, 0, z + .128), .03, m['grey'], 48, .003), c)
        mine(geo.cyl('sensor_ring', (0, 0, z + .128), (0, 0, z + .132), .031, m['orange'], 48, .0006), c)
        soft(mine(box('tray', (.105, .22, .018), (0, -.085, z + .141), m['white'], .008), c))
        soft(mine(box('pad', (.085, .2, .016), (0, -.087, z + .157), m['pad'], .007), c))
        for x in (-.049, .049):
            soft(mine(box('side_rail', (.012, .18, .032), (x, -.088, z + .164), m['white'], .0055), c))
        for y in (-.135, -.04):
            mine(geo.tube('strap', [(-.05, y, z + .175), (-.032, y, z + .205), (0, y, z + .216), (.032, y, z + .205), (.05, y, z + .175)], .007, m['strap'], 12), c)
        mine(geo.cyl('grip', (0, .04, z + .13), (0, .04, z + .235), .019, m['strap'], 40, .008), c)
        mine(geo.cyl('grip_cap', (0, .04, z + .235), (0, .04, z + .246), .021, m['orange'], 40, .003), c)
        soft(mine(box('grip_mount', (.035, .05, .016), (0, .032, z + .132), m['grey'], .005), c))
        # screen showing the same targets
        soft(box('monitor', (.42, .025, .26), (.3, .43, z + .24), m['grey'], .008))
        box('screen_face', (.39, .002, .23), (.3, .4165, z + .24), m['screen'], 0)
        box('monitor_post', (.04, .03, .12), (.3, .44, z + .06), m['grey'], .005)
        box('monitor_foot', (.16, .12, .012), (.3, .43, z + .006), m['grey'], .004)
        face = .415
        def on_screen(p):
            return V((.3 + (p.x - HOME.x) * .62, face, z + .18 + (p.y - HOME.y) * .62))
        geo.text('REACH  TRAINING', (.3, face, z + .335), m['ui'], .017, (math.pi / 2, 0, 0))
        geo.text('demonstration only', (.3, face, z + .142), m['ui'], .01, (math.pi / 2, 0, 0))
        self.ui = []
        for p in TARGETS:
            q = on_screen(p)
            variants = [geo.cyl('ui_target', q, q - Y * .001, .011, m[k], 32, 0) for k in ('idle', 'lit', 'done')]
            self.ui.append(variants)
        self.cursor = geo.cyl('ui_cursor', (0, 0, 0), (0, -.0016, 0), .0055, m['dot'], 24, 0)
        self.to_screen = on_screen
        # a few things on the table and behind
        geo.lathe('bottle', (-.42, .33, z), Z, [(.03, 0), (.033, .01), (.033, .14), (.014, .17), (.014, .19)], plain('bottle', (.75, .85, .9), .05, transmission=.9), 40, bevel=.001)
        geo.cyl('bottle_cap', (-.42, .33, z + .188), (-.42, .33, z + .206), .017, m['orange'], 32, .002)
        for i, k in enumerate(('orange', 'pad', 'grey')):
            geo.cyl('therapy_ball', (-.41 + i * .001, .12 - i * .001, z + .03), (-.41 + i * .001, .12, z + .03), .001, m[k], 8, 0)
            ball = geo.lathe('ball', (-.43 + i * .062, .16 - (i % 2) * .06, z + .028), Z,
                             [(.028 * math.sin(a), -.028 * math.cos(a)) for a in (.001 + k2 * (math.pi - .002) / 12 for k2 in range(13))], m[k], 32, cap=False, bevel=0)
        box('towel', (.17, .22, .03), (.45, .03, z + .015), plain('towel', (.72, .7, .66), .95), .012, .12)
        area('window_light', (-.95, 1.05, 1.6), 22, .8, (0, 0, TABLE), (.85, .91, 1))
        area('key', (.9, -.85, 1.75), 11, .6, (0, .05, TABLE))
        area('fill', (-1.0, -.6, 1.3), 4, .9, (0, .05, TABLE), (1, .94, .86))
        area('top', (0, .1, 2.2), 9, 1.2, (0, .1, 0))

    def pose(self, t):
        p, n, f = hand(t)
        elbow, q1, q2 = elbow_of(p)
        self.link1.location, self.link1.rotation_euler = (BASE.x, BASE.y, 0), (0, 0, q1)
        self.link2.location, self.link2.rotation_euler = (elbow.x, elbow.y, 0), (0, 0, q1 + q2)
        self.cradle.location = (p.x, p.y, 0)
        # the cradle turns as a forearm would about an elbow resting behind the home mark
        d = p - (HOME + V((0, -.38, 0)))
        self.cradle.rotation_euler = (0, 0, math.atan2(d.y, d.x) - math.pi / 2)
        for i, (on, off) in enumerate(self.targets):
            active = i == n and f < .55
            on.hide_render = on.hide_viewport = not active
            off.hide_render = off.hide_viewport = active
        for i, variants in enumerate(self.ui):
            state = 2 if t >= (i + .45) * EACH else (1 if i == n else 0)
            for k, o in enumerate(variants):
                o.hide_render = o.hide_viewport = k != state
        self.cursor.location = self.to_screen(p) - V((0, .002, 0)) - V((0, 0, 0))

    def camera_at(self, s, t):
        s = ease(s)
        p = hand(t)[0]
        eye = V((.78, -.72, TABLE + .6)).lerp(V((-.5, -.8, TABLE + .56)), s)
        look = V((.05, .13, TABLE + .17)).lerp(V((p.x, p.y, TABLE + .15)), .18)
        return eye, look, 38

    def shots(self):
        return {'session': ((.95, -1.15, TABLE + .68), (.06, .14, TABLE + .08), 42, 8, EACH * .5),
                'cradle': ((.38, -.46, TABLE + .38), (-.03, -.02, TABLE + .15), 55, 6.3, EACH * 1.5),
                'mat': ((.02, -.48, TABLE + .76), (.01, .05, TABLE), 45, 11, EACH * 2.5),
                'screen': ((-.18, -.46, TABLE + .42), (.2, .36, TABLE + .17), 50, 8, EACH * 3.48)}

    def qa(self):
        """Target error, handle speed and acceleration, reach and visibility of the cradle."""
        hz = 240
        pts = [hand(i / hz)[0] for i in range(int(DURATION * hz) + 1)]
        vel = [(b - a) * hz for a, b in zip(pts, pts[1:])]
        acc = [((b - a) * hz).length for a, b in zip(vel, vel[1:])]
        reach = [(p - BASE).length / (L1 + L2) for p in pts]
        err = [(hand((n + .5) * EACH)[0] - TARGETS[n]).length for n in range(REACHES)]
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            p = hand(t)[0]
            name = self.first_hit(eye, V((p.x, p.y, TABLE + .19)), through=('grip', 'grip_cap', 'strap', 'sensor', 'sensor_ring'), stop_short=.06)
            if name:
                hidden.append((f, name))
        return dict(seconds=DURATION, reaches=REACHES, reach_distance_mm=RADIUS * 1000, target_error_mm=round(max(err) * 1000, 4),
                    peak_handle_speed_m_s=round(max(v.length for v in vel), 3), assumed_speed_limit_m_s=.3, peak_handle_acceleration_m_s2=round(max(acc), 2),
                    arm_extension=[round(min(reach), 3), round(max(reach), 3)], camera_frames_cradle_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    person_modelled=False, method='scripted minimum-jerk path; no force sensing, assist control, patient or clinical validation')


if __name__ == '__main__':
    run(Clinic, 'rehab', DURATION)
