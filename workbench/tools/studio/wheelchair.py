"""Seventeenth benchmark: an arm mounted on a wheelchair fetches a cup from a table and holds it at drinking height, level.
The chair faces +x; the arm is on its right side (-y). No person is modelled. Metres, z up.
  blender -b -P workbench/tools/studio/wheelchair.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, rod, run, slab  # noqa: E402

DURATION = 9.0
TABLE_TOP = .74
CUP_AT = V((.76, -.53, TABLE_TOP))                   # cup base on the table
MOUTH = V((.2, -.06, 1.07))                          # cup base when offered
MOUNT = V((.24, -.44, .62))
SHOULDER = MOUNT + V((0, -.02, .16))
UPPER, FORE, REACH_IN = .38, .34, .13
CUP_R, CUP_H, GRIP_Z = .038, .1, .052
CLOSE = 2.5


def bezier(p, u):
    while len(p) > 1:
        p = [a.lerp(b, u) for a, b in zip(p, p[1:])]
    return p[0]


def state(t):
    """Cup grip point, approach direction, finger opening (0 closed) and whether the cup is held."""
    at_table = CUP_AT + Z * GRIP_Z
    offer = MOUTH + Z * GRIP_Z
    forward, inward = V((1, -.1, 0)).normalized(), V((.15, 1, 0)).normalized()
    if t < 2.2:
        u = ease(t / 2.2)
        rest = V((.52, -.56, 1.02))
        p = bezier([rest, at_table - forward * .16 + Z * .12, at_table - forward * .08, at_table], u)
        return p, forward, 1.0, False
    if t < 2.9:
        return at_table, forward, 1 - ease((t - 2.2) / .5), t >= CLOSE
    lifted = at_table + Z * .17
    if t < 3.9:
        return at_table.lerp(lifted, ease((t - 2.9) / 1.0)), forward, 0.0, True
    u = ease((t - 3.9) / 4.5)
    p = bezier([lifted, V((.62, -.38, 1.1)), V((.38, -.1, 1.13)), offer], u)
    d = forward.lerp(inward, ease((t - 3.9) / 3.8)).normalized()
    if t > 8.4:
        p = p + V((.012 * ease((t - 8.4) / .6), 0, 0))
    return p, d, 0.0, True


def two_link(a, c, l1, l2, hint):
    d = c - a
    r = max(abs(l1 - l2) + .002, min(d.length, l1 + l2 - .001))
    u = d.normalized()
    side = (hint - u * hint.dot(u)).normalized()
    p = (l1**2 - l2**2 + r * r) / (2 * r)
    return a + u * p + side * math.sqrt(max(0, l1**2 - p * p)), a + u * r, d.length / (l1 + l2)


def joints(t):
    p, d, *_ = state(t)
    wrist = p - d * REACH_IN
    elbow, _, frac = two_link(SHOULDER, wrist, UPPER, FORE, V((-.2, -1, .35)))
    return SHOULDER, elbow, wrist, p, d, frac


class Home(Stage):
    EXPOSURE = -.2
    WORLD = ((.6, .66, .75, 1), .6)

    def build(self):
        R = random.Random(6)
        plain = M.plain
        m = self.m = dict(
            wall=plain('warm_wall', (.52, .47, .4), .8), floor=plain('oak', (.23, .12, .05), .35), seam=plain('seam', (.08, .04, .018), .5),
            wood=plain('walnut', (.15, .07, .028), .3), carbon=M.paint('carbon', (.017, .019, .023), .3, wear=.15, grime=.15),
            alu=M.metal('aluminium', (.52, .54, .56), .28), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.2), rubber=plain('grip_rubber', (.022, .022, .025), .65),
            ceramic=plain('ceramic', (.72, .7, .66), .12), tea=plain('tea', (.12, .035, .005), .05), straw=plain('straw', (.75, .1, .03), .3),
            rug=plain('rug', (.06, .09, .12), .95), leaf=plain('leaf', (.025, .13, .025), .5), pot=plain('terracotta', (.32, .1, .04), .7),
            paper=plain('paper', (.72, .7, .64), .8), frame=plain('white_frame', (.7, .7, .68), .4), sky=plain('daylight', (.5, .65, .9), .5, emit=(.62, .74, 1.0), strength=2.2),
            glow=plain('status', (.05, .35, .9), .3, emit=(.08, .45, 1), strength=3), shade=plain('lamp_shade', (.8, .6, .35), .7, emit=(1, .68, .35), strength=1.4))
        slab('floor', -3, 3.5, -3, 3, m['floor'])
        for i in range(-22, 23):
            box('plank_seam', (6.5, .0025, .0006), (.25, i * .135, .0003), m['seam'], 0)
            for k in range(3):
                box('plank_end', (.0025, .135, .0006), (-2.5 + k * 1.9 + R.uniform(0, 1.4), i * .135 + .067, .0003), m['seam'], 0)
        box('wall', (.1, 6, 2.7), (-1.25, 0, 1.35), m['wall'], 0)
        box('wall', (6, .1, 2.7), (.5, 1.75, 1.35), m['wall'], 0)
        box('window', (1.1, .02, 1.15), (.35, 1.69, 1.5), m['sky'], 0)
        for x in (-.22, .35, .92):
            box('mullion', (.035, .03, 1.2), (x, 1.67, 1.5), m['frame'], .004)
        for z in (.92, 2.08):
            box('window_rail', (1.18, .05, .045), (.35, 1.66, z), m['frame'], .004)
        box('rug', (1.7, 1.9, .008), (.25, -.15, .004), m['rug'], .003)
        # table with cup, book and lamp
        box('table_top', (.48, .56, .032), (.89, -.58, TABLE_TOP - .016), m['wood'], .006)
        for x in (.69, 1.09):
            for y in (-.82, -.34):
                box('table_leg', (.035, .035, TABLE_TOP - .03), (x, y, (TABLE_TOP - .03) / 2), m['wood'], .005)
        box('book', (.15, .2, .028), (.99, -.72, TABLE_TOP + .014), m['orange'], .004, .3)
        box('book_pages', (.142, .19, .02), (.992, -.72, TABLE_TOP + .014), m['paper'], .002, .3)
        cup = self.cup = geo.empty('cup', (0, 0, 0))
        def held(o):
            o.parent = cup
            o['machine'] = True
            return o
        held(geo.lathe('cup_body', (0, 0, 0), Z, [(.001, 0), (CUP_R * .86, 0), (CUP_R * .95, .006), (CUP_R, CUP_H), (CUP_R - .004, CUP_H), (CUP_R - .007, .012), (.001, .01)], m['ceramic'], 64, cap=False, bevel=.001))
        held(geo.cyl('tea', (0, 0, CUP_H - .022), (0, 0, CUP_H - .018), CUP_R - .0045, m['tea'], 48, 0))
        held(geo.tube('straw', [(-.012, .004, .016), (.006, -.004, CUP_H), (.016, -.008, CUP_H + .06), (.032, .004, CUP_H + .078)], .0038, m['straw'], 14))
        # room dressing
        box('side_unit', (.42, 1.1, .6), (-.98, -.75, .3), m['wood'], .01)
        geo.lathe('lamp_base', (-.98, -.95, .6), Z, [(.08, 0), (.07, .02), (.012, .04), (.01, .34)], m['alu'], 32, bevel=.002)
        geo.lathe('lamp_shade', (-.98, -.95, .93), Z, [(.15, 0), (.1, .18)], m['shade'], 48, cap=False, bevel=.001)
        for i in range(11):
            h = R.uniform(.18, .26)
            box('spine', (.15, R.uniform(.025, .045), h), (-.98, -.62 + i * .044, .6 + h / 2), R.choice((m['paper'], m['orange'], m['carbon'], m['rug'])), .003)
        geo.lathe('plant_pot', (-.75, 1.25, 0), Z, [(.13, 0), (.18, .32), (.165, .34), (.15, .3)], m['pot'], 40, bevel=.004)
        leaf = box('leaf', (.09, .045, .003), (0, 0, -5), m['leaf'], .0012)
        mesh = leaf.data
        bpy.data.objects.remove(leaf)
        for i in range(260):
            o = link('leaf', mesh)
            a, r, h = R.uniform(0, 6.28), R.uniform(.02, .26), R.uniform(.4, 1.05)
            r *= 1 - abs(h - .72) / .5
            o.location = (-.75 + r * math.cos(a), 1.25 + r * math.sin(a), h)
            o.rotation_euler = (R.uniform(-.7, .7), R.uniform(-.7, .7), a)
        # the wheelchair
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=f'{M.LIB}/wheelchair_01/model.gltf')
        turn = Matrix.Rotation(math.pi / 2, 4, 'Z')
        bpy.context.view_layer.update()
        self.chair = [o for o in set(bpy.data.objects) - before]
        for o in self.chair:
            if not o.parent:
                o.matrix_world = turn @ o.matrix_world
        bpy.context.view_layer.update()
        verts, faces = [], []
        for o in self.chair:
            if o.type == 'MESH':
                o.name = 'chair'
                base = len(verts)
                verts += [o.matrix_world @ v.co for v in o.data.vertices]
                faces += [[base + i for i in p.vertices] for p in o.data.polygons]
        self.tree = BVHTree.FromPolygons(verts, faces)
        # arm, mount and gripper
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o
        mine(box('clamp', (.08, .07, .09), (MOUNT.x, MOUNT.y + .045, MOUNT.z - .05), m['carbon'], .012))
        mine(box('bracket', (.06, .09, .025), (MOUNT.x, MOUNT.y + .015, MOUNT.z), m['alu'], .004))
        mine(geo.cyl('column', (MOUNT.x, SHOULDER.y, MOUNT.z - .02), (MOUNT.x, SHOULDER.y, SHOULDER.z - .04), .044, m['carbon'], 48, .008))
        mine(geo.cyl('column_ring', (MOUNT.x, SHOULDER.y, SHOULDER.z - .052), (MOUNT.x, SHOULDER.y, SHOULDER.z - .04), .047, m['orange'], 48, .001))
        def joint(name, r, length):
            e = geo.empty(name, (0, 0, 0))
            e.rotation_mode = 'QUATERNION'
            mine(geo.cyl(name, (0, 0, -length / 2), (0, 0, length / 2), r, m['carbon'], 48, r * .25), e)
            mine(geo.cyl(name + '_cap', (0, 0, length / 2 - .001), (0, 0, length / 2 + .006), r * .74, m['alu'], 40, .002), e)
            mine(geo.cyl(name + '_ring', (0, 0, length / 2 - .007), (0, 0, length / 2 - .002), r * 1.02, m['orange'], 40, .0006), e)
            return e
        self.j = [joint('shoulder', .043, .095), joint('elbow', .037, .086), joint('wrist', .032, .072)]
        self.upper = mine(rod('upper_arm', UPPER - .05, .034, .029, m['carbon'], 40))
        self.fore = mine(rod('forearm', FORE - .045, .03, .024, m['carbon'], 40))
        hand = self.hand = geo.empty('hand', (0, 0, 0))                            # +X is the approach direction
        mine(geo.cyl('wrist_roll', (-REACH_IN + .02, 0, 0), (-.072, 0, 0), .028, m['carbon'], 40, .004), hand)
        mine(geo.cyl('status', (-.084, 0, 0), (-.079, 0, 0), .0288, m['glow'], 40, .0006), hand)
        mine(box('palm', (.026, .095, .05), (-.062, 0, 0), m['carbon'], .01), hand)
        self.fingers = []
        for side, z in ((1, .016), (1, -.016), (-1, 0.0)):
            root = geo.empty('finger', (-.052, side * .04, z))
            root.parent = hand
            mine(geo.tube('finger', [(0, 0, 0), (.028, side * .013, 0), (.052, side * .008, 0)], .0085, m['alu'], 14), root)
            mine(geo.tube('fingertip', [(.052, side * .008, 0), (.068, -side * .002, 0), (.076, -side * .012, 0)], .0078, m['rubber'], 14), root)
            self.fingers.append((root, side))
        mine(geo.tube('cable', [(MOUNT.x - .04, SHOULDER.y, MOUNT.z), (MOUNT.x - .08, SHOULDER.y + .02, MOUNT.z - .12), (MOUNT.x - .15, -.37, .42), (-.1, -.33, .4)], .007, m['rubber'], 10))
        area('window_light', (.35, 1.55, 1.6), 30, 1.0, (.4, -.3, .8), (.85, .91, 1))
        area('key', (1.7, -1.5, 2.0), 22, .7, (.3, -.3, .8))
        area('lamp_light', (-.9, -.95, 1.0), 3, .2, (0, -.6, .6), (1, .7, .42))
        area('top', (.2, -.2, 2.4), 10, 1.4, (.2, -.2, 0))

    def pose(self, t):
        sh, el, wr, p, d, _ = joints(t)
        bend = (el - sh).cross(wr - el).normalized()
        for o, at in zip(self.j, (sh, el, wr)):
            o.location, o.rotation_quaternion = at, bend.to_track_quat('Z', 'Y')
        aim_rod(self.upper, sh.lerp(el, .08), el)
        aim_rod(self.fore, el.lerp(wr, .09), wr)
        self.hand.location = p
        self.hand.rotation_euler = (0, 0, math.atan2(d.y, d.x))
        _, _, opening, held = state(t)
        for root, side in self.fingers:
            root.rotation_euler = (0, 0, side * .34 * opening)
        self.cup.location = p - Z * GRIP_Z if held else CUP_AT

    def camera_at(self, s, t):
        s = ease(s)
        p = state(t)[0]
        eye = V((1.95, -1.45, 1.52)).lerp(V((1.85, -.45, 1.45)), s)
        look = V((.38, -.34, .82)).lerp(V((p.x, p.y, p.z + .04)), .42)
        return eye, look, 45

    def shots(self):
        return {'room': ((2.4, -2.0, 1.75), (.2, -.15, .68), 40, 8, 5.2), 'grasp': ((1.22, -1.08, 1.08), (.7, -.53, .82), 55, 5.6, 2.75),
                'offer': ((1.15, -.72, 1.32), (.18, -.14, 1.06), 55, 5.6, 7.6), 'mount': ((.95, -1.2, .98), (.22, -.44, .72), 55, 6.3, 4.6)}

    def qa(self):
        """Cup speed and tilt, arm reach, distance from chair and table, and visibility of the cup."""
        speed, prev, reach, chair, table, own = 0, None, [], [], [], []
        hz = 60
        for i in range(int(DURATION * hz) + 1):
            t = i / hz
            sh, el, wr, p, d, frac = joints(t)
            reach.append(frac)
            if state(t)[3]:
                if prev is not None:
                    speed = max(speed, (p - prev).length * hz)
                prev = p.copy()
            samples = [(el.lerp(sh, k / 8) if k else el, .034) for k in range(0, 6)] + [(el.lerp(wr, k / 8), .03) for k in range(9)]
            samples += [(wr.lerp(p, k / 4), .03) for k in range(1, 4)]
            if state(t)[3]:
                samples += [(p + V((math.cos(a) * CUP_R, math.sin(a) * CUP_R, z)), 0) for a in (0, 1.57, 3.14, 4.71) for z in (-GRIP_Z, CUP_H - GRIP_Z)]
            for q, r in samples:
                hit = self.tree.find_nearest(q)
                chair.append(hit[3] - r)
                if .65 < q.x < 1.13 and -.86 < q.y < -.3:
                    table.append(q.z - r - TABLE_TOP)
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            target = self.cup.location + Z * .06
            name = self.first_hit(eye, target, through=('cup_body', 'tea', 'straw', 'finger', 'fingertip'), stop_short=.05)
            if name:
                hidden.append((f, name))
        return dict(seconds=DURATION, cup_tilt_deg=0.0, peak_cup_speed_m_s=round(speed, 3), assumed_assistive_speed_limit_m_s=.3, peak_arm_extension=round(max(reach), 3),
                    min_arm_or_cup_to_chair_mm=round(min(chair) * 1000), min_height_over_table_mm=round(min(table) * 1000, 1), camera_frames_cup_hidden=len(hidden),
                    hidden_by=sorted({n for _, n in hidden}), person_modelled=False,
                    method='scripted kinematics; no person, force limiting, user input or spill physics modelled')


if __name__ == '__main__':
    run(Home, 'wheelchair', DURATION)
