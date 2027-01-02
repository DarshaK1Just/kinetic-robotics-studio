"""Four jobs for the six-axis arm of robot.py: palletising cartons, tending a machining centre, grinding a weld
seam and spraying a panel. Arm at the origin, metres, z up. Tool poses are scripted and solved by damped
least squares; no dynamics, cutting or spray physics.
  blender -b -P workbench/tools/studio/handling.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]
with SCENE=palletise|tending|grind|paint in the environment."""
import math
import os
import random
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell, geo, kinematics as K, materials as M, robot, weld  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

FLANGE = robot.Z0[6]


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * u * (u * (6 * u - 15) + 10)


class Arm(robot.Robot):
    """The same arm with the welding torch and its conduits left off and another tool on the flange."""
    def __init__(self, tool):
        self.tool_builder = tool
        super().__init__()

    def _torch(self):
        self.tool_builder(self)

    def _cables(self):
        self.hoses = []


def frame(direction, side):
    """Tool rotation: x along the tool, y as near to side as possible."""
    x = np.array(direction, float)
    x /= np.linalg.norm(x)
    y = np.array(side, float)
    y -= x * (x @ y)
    y /= np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


def solve(p, R, q, reach, limit=200):
    def state(q):
        r, o = K.frames(q)[-1]
        return o + r @ np.array([reach, 0, 0]), r

    def error(a, C):
        return np.concatenate([p - a, .15 * sum(np.cross(C[:, i], R[:, i]) for i in range(3))])
    for _ in range(limit):
        a, C = state(q)
        e = error(a, C)
        if np.abs(e).max() < 1e-6:
            break
        J = np.zeros((6, 6))
        for k in range(6):
            h = q.copy()
            h[k] += 1e-6
            a2, C2 = state(h)
            J[:, k] = np.concatenate([a2 - a, .15 * sum(np.cross(C[:, i], C2[:, i]) for i in range(3))]) / 1e-6
        q = q + np.clip(np.linalg.solve(J.T @ J + 2e-6 * np.eye(6), J.T @ e), -.2, .2)
    return q, float(np.linalg.norm(p - state(q)[0]))


def keyed(keys, t):
    """Keys (time, value): minimum-jerk between neighbours."""
    if t <= keys[0][0]:
        return np.array(keys[0][1], float)
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0))
            return np.array(a, float) * (1 - u) + np.array(b, float) * u
    return np.array(keys[-1][1], float)


class Job(Stage):
    EXPOSURE = .3
    REACH = .2
    SEED_Q = np.radians([0, 20, 10, 0, 60, 0])

    def build(self):
        self.R = random.Random(5)
        self.mats = cell.library()
        before = set(bpy.data.objects)
        self.arm = Arm(self.tool)
        self.arm_parts = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        self.scenery()
        self.times = np.linspace(0, self.SECONDS, int(self.SECONDS * 48) + 1)
        q = self.SEED_Q.copy()
        pos, R0 = self.tool_pose(0)
        for seed in (self.SEED_Q, np.radians([0, 40, -10, 0, 60, 0]), np.radians([60, 30, 0, 0, 60, 0])):
            q, e = solve(pos, R0, seed.copy(), self.REACH, 400)
            if e < 1e-4:
                break
        self.q, self.err = [], []
        for t in self.times:
            pos, Rt = self.tool_pose(t)
            q, e = solve(pos, Rt, q, self.REACH)
            self.q.append(q)
            self.err.append(e)
        self.q = np.array(self.q)

    def joints(self, t):
        return np.array([np.interp(t, self.times, self.q[:, k]) for k in range(6)])

    def pose(self, t):
        self.arm.set_pose(self.joints(t))
        self.animate(t)

    def animate(self, t):
        pass

    def camera_at(self, s, t):
        s = ease(s)
        return V(self.EYE[0]).lerp(V(self.EYE[1]), s), V(self.LOOK[0]).lerp(V(self.LOOK[1]), s), self.LENS

    def tcp(self, t):
        R, o = K.frames(self.joints(t))[-1]
        return V(o + R @ np.array([self.REACH, 0, 0]))

    def hall_light(self, direction='day'):
        cell.hall(self.mats)
        self.lights = []
        self.world = bpy.data.worlds.new('sky')
        self.s = bpy.context.scene
        self.s.world = self.world
        self.world.use_nodes = True
        weld.Scene.lighting(self, direction)

    def __init__(self):
        super().__init__()
        # Stage gives every scene a new world; hand the hall's sky back to it.
        if hasattr(self, 'world'):
            self.s.world = self.world

    # --- checks -------------------------------------------------------------------------------------------------
    def tree(self, objects):
        verts, faces = [], []
        deps = bpy.context.evaluated_depsgraph_get()
        for o in objects:
            if o.type != 'MESH' or o.hide_render:
                continue
            ob = o.evaluated_get(deps)
            me = ob.to_mesh()
            n = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            faces += [[n + i for i in p.vertices] for p in me.polygons]
            ob.to_mesh_clear()
        return BVHTree.FromPolygons(verts, faces) if verts else None

    def qa(self):
        """Solver error, joint limits and speed, real mesh intersections with the cell and what the camera loses."""
        q = self.q
        rate = np.abs(np.diff(q, axis=0)) / np.diff(self.times)[:, None]
        margin = np.minimum(q - K.LO, K.HI - q)
        moving = [o for o in self.arm_parts if o.get('link', 0) >= 2]
        arm_names = {o.name.split('.')[0] for o in self.arm_parts}
        obstacles = [o for o in self.obstacles if o.name not in {p.name for p in self.arm_parts}]
        self.at(0)
        still = self.tree([o for o in obstacles if not o.get('moves')])
        hits, hidden = [], []
        for k in range(0, int(self.SECONDS * 8) + 1):
            t = k / 8
            self.at(t)
            a = self.tree(moving)
            n = len(a.overlap(still))
            if n:
                hits.append((round(t, 2), n))
        frames = int(self.SECONDS * 24)
        for f in range(0, frames, 2):
            t = f / 24
            self.at(t)
            eye = self.camera_at(f / (frames - 1), t)[0]
            name = self.first_hit(eye, self.tcp(t), through=arm_names | set(self.see_through), stop_short=.14)
            if name:
                hidden.append((f, name))
        return dict(seconds=self.SECONDS, max_tool_error_mm=round(max(self.err) * 1000, 3),
                    min_joint_limit_margin_deg=round(float(np.degrees(margin.min())), 1),
                    peak_joint_speed_share_of_max=round(float((rate / K.VMAX).max()), 2),
                    arm_intersection_samples=len(hits), first_intersections=hits[:6], samples=int(self.SECONDS * 8) + 1,
                    film_camera_tool_hidden_of_sampled=[len(hidden), frames // 2], hidden_by=sorted({n for _, n in hidden}),
                    method='scripted tool path solved kinematically; no dynamics, payload, gripping force, cutting or spray physics',
                    **self.extra())

    def extra(self):
        return {}


def held(o):
    o['moves'] = True
    return o


# ---------------------------------------------------------------- palletising
class Palletise(Job):
    SECONDS, REACH = 14.4, .24
    CYCLE = 4.8
    BOX = V((.38, .28, .24))
    PICK = V((1.08, -.42, .74))                                            # carton bottom on the conveyor
    SLOTS = (V((.22, .94, .386)), V((-.18, .94, .386)), V((.22, 1.23, .386)))
    EYE, LOOK, LENS = ((-1.9, -2.1, 2.25), (-1.45, -2.45, 1.95)), ((.35, .3, .75), (.3, .35, .7)), 32
    see_through = ('carton', 'tape', 'label')

    def tool(self, arm):
        s, d, o = arm.steel, arm.dark, arm.orange
        p = FLANGE + X * .023
        arm._on(6, geo.lathe('adaptor', p, X, [(.05, 0), (.05, .03), (.03, .04), (.03, .11)], d, 40, bevel=.002),
                geo.box('vac_manifold', (.05, .16, .24), p + X * .135, s, .01),
                geo.box('vac_plate', (.022, .24, .32), p + X * .17, d, .006),
                geo.box('vac_trim', (.006, .242, .025), p + X * .17, o, .001))
        for y in (-.075, 0, .075):
            for z in (-.11, -.035, .035, .11):
                at = FLANGE + V((.2, y, z))
                arm._on(6, geo.lathe('cup', at, X, [(.012, 0), (.016, .008), (.012, .012), (.026, .03), (.028, .033)], arm.rubber, 24, bevel=.001))

    # the cups' face is .233 beyond the flange origin, REACH is rounded to it
    def tool_pose(self, t):
        n = min(2, int(t / self.CYCLE))
        f = t / self.CYCLE - n
        top = V((0, 0, self.BOX.z))
        pick, place = self.PICK + top, self.SLOTS[n] + top

        def cyl(p):
            return (math.hypot(p.x, p.y), math.atan2(p.y, p.x), p.z)
        a, b = cyl(pick), cyl(place)
        high = 1.12
        keys = [(0, (a[0], a[1], high)), (.14, a), (.19, a), (.32, (a[0], a[1], high)), (.54, (b[0], b[1], high - .06)),
                (.67, b), (.72, b), (.81, (b[0], b[1], b[2] + .24)), (1.0, (a[0], a[1], high))]
        r, ang, z = keyed(keys, f)
        return np.array([r * math.cos(ang), r * math.sin(ang), z]), frame((0, 0, -1), (0, 1, 0))

    def carton(self, name='carton'):
        e = geo.empty(name + '_root', (0, 0, 0))
        parts = [box(name, tuple(self.BOX), (0, 0, self.BOX.z / 2), self.card, .008, parent=e),
                 box('tape', (self.BOX.x + .002, .05, .003), (0, 0, self.BOX.z + .001), self.tape_mat, .0005, parent=e),
                 box('label', (.11, .002, .07), (.07, -self.BOX.y / 2 - .001, .14), self.mats['white'], .0004, parent=e)]
        return e, parts

    def scenery(self):
        m = self.mats
        self.hall_light()
        cell.fence(-2.2, 2.4, 2.25, m)
        cell.fence(-2.2, 2.2, -2.2, m, 'y')
        before = set(bpy.data.objects)
        self.card = M.plain('cardboard', (.28, .16, .065), .8)
        self.tape_mat = M.plain('tape', (.45, .33, .18), .25)
        wood = m['wood']
        # pallet: three top boards, nine blocks, bottom boards
        px, py = .02, 1.08
        for dx in (-.53, -.27, 0, .27, .53):
            box('deck_board', (.13, .8, .022), (px + dx, py, .133), wood, .003)
        for dy in (-.35, 0, .35):
            box('stringer', (1.2, .1, .022), (px, py + dy, .111), wood, .003)
            for dx in (-.55, 0, .55):
                box('block', (.1, .1, .078), (px + dx, py + dy, .061), wood, .003)
            box('bottom_board', (1.2, .1, .022), (px, py + dy, .011), wood, .003)
        for dx in (-.4, 0, .4):
            for dy in (-.15, .15):
                root, _ = self.carton('stacked')
                root.location = (px + dx * 1.0, py + dy * 1.0 - .0, .144)
                root.scale = (.99, .99, .99)
        # conveyor
        x0, x1, cy = .86, 2.9, self.PICK.y
        for side in (-.2, .2):
            box('conveyor_side', (x1 - x0, .03, .1), ((x0 + x1) / 2, cy + side, self.PICK.z - .045), m['structure'], .004)
        for i in range(int((x1 - x0) / .085)):
            geo.cyl('roller', (x0 + .06 + i * .085, cy - .185, self.PICK.z - .026), (x0 + .06 + i * .085, cy + .185, self.PICK.z - .026), .026, m['bright'], 20, .002)
        for x in (x0 + .08, (x0 + x1) / 2, x1 - .08):
            for side in (-.19, .19):
                box('conveyor_leg', (.05, .05, self.PICK.z - .09), (x, cy + side, (self.PICK.z - .09) / 2), m['dark'], .004)
        box('end_stop', (.02, .36, .06), (x0 - .005, cy, self.PICK.z + .03), m['yellow'], .004)
        box('sensor', (.04, .03, .05), (1.32, cy + .235, self.PICK.z + .04), m['black'], .004)
        self.obstacles = [o for o in bpy.data.objects if o not in before]
        self.loads = []
        for i in range(4):
            root, parts = self.carton()
            self.loads.append(root)
            for o in parts:
                held(o)
        cell.prop(M.LIB + '/metal_tool_chest/model.gltf', (-2.9, 1.2, 0), -1.4)

    def animate(self, t):
        for i, root in enumerate(self.loads):
            start, release = (i + .16) * self.CYCLE, (i + .70) * self.CYCLE
            if i >= 3 or t < start:
                # every pick lets the queue behind it move up by one place
                moved = sum(smooth((t - (j + .3) * self.CYCLE) / (.55 * self.CYCLE)) for j in range(min(i, 3)))
                root.location = (self.PICK.x + .52 * (i - moved), self.PICK.y, self.PICK.z)
            elif t < release:
                p = self.tcp(t)
                root.location = p - V((0, 0, self.BOX.z + .001))
            else:
                root.location = self.SLOTS[i]
        bpy.context.view_layer.update()

    def extra(self):
        err = [(self.tcp((n + .7) * self.CYCLE) - (s + V((0, 0, self.BOX.z)))).length for n, s in enumerate(self.SLOTS)]
        return dict(cartons_placed=3, cycle_s=self.CYCLE, placement_error_mm=round(max(err) * 1000, 2))

    def shots(self):
        return {'cell': ((-1.8, -2.0, 2.7), (.45, .25, .65), 28, 8, self.CYCLE * .45),
                'pick': ((2.05, -1.75, 1.55), (1.05, -.35, 1.0), 45, 5.6, self.CYCLE * .17),
                'place': ((-1.35, .0, 1.5), (.15, 1.1, .6), 40, 5.6, self.CYCLE * 1.68)}


# ---------------------------------------------------------------- machine tending
class Tending(Job):
    SECONDS, REACH = 12.0, .30
    VISE = V((.98, .1, .98))                                              # part bottom in the vise
    OUT = V((.28, -1.02, .86))
    RAW = V((.62, -.92, .86))
    PART_H, PART_R = .085, .045
    EYE, LOOK, LENS = ((-.75, -2.05, 2.15), (-.25, -1.85, 1.8)), ((.6, -.15, 1.05), (.65, -.1, 1.0)), 32
    see_through = ('part', 'finger', 'gripper', 'glass')

    def tool(self, arm):
        p = FLANGE + X * .023
        arm._on(6, geo.lathe('adaptor', p, X, [(.05, 0), (.05, .03), (.036, .04), (.036, .07)], arm.dark, 40, bevel=.002),
                geo.lathe('gripper', p + X * .07, X, [(.055, 0), (.062, .012), (.062, .075), (.052, .09)], arm.steel, 48, bevel=.003),
                geo.lathe('gripper_band', p + X * .1, X, [(.0635, 0), (.0635, .012)], arm.orange, 48))
        for s in (-1, 1):
            arm._on(6, geo.box('finger_base', (.03, .034, .034), p + X * .173 + Y * s * .052, arm.dark, .004),
                    geo.box('finger', (.095, .016, .026), p + X * .225 + Y * s * (self.PART_R + .008), arm.steel, .002),
                    geo.box('finger_pad', (.04, .006, .028), p + X * .25 + Y * s * (self.PART_R + .002), arm.rubber, .001))

    # key poses of the tool tip (the part's mid-height) over one unload and load
    def tool_pose(self, t):
        h = Z * (self.PART_H / 2)
        vise, out, raw = self.VISE + h, self.OUT + h, self.RAW + h
        front = V((.5, .1, 1.32))
        keys = [(0, front), (1.4, vise + Z * .17), (2.1, vise), (2.6, vise), (3.3, vise + Z * .17), (4.4, front), (5.7, out + Z * .22), (6.4, out),
                (6.9, out), (7.5, out + Z * .22), (8.1, raw + Z * .22), (8.7, raw), (9.2, raw), (9.8, raw + Z * .22), (10.35, V((.36, -.5, 1.3))), (10.95, front), (12.0, vise + Z * .17)]
        return np.array(keyed(keys, t)), frame((0, 0, -1), (1, 0, 0))

    def part(self, name, mat, bore):
        e = geo.empty(name + '_root', (0, 0, 0))
        o = geo.lathe('part', (0, 0, 0), Z, [(self.PART_R * .96, 0), (self.PART_R, .006), (self.PART_R, self.PART_H - .006), (self.PART_R * .96, self.PART_H),
                                             (.018, self.PART_H), (.018, self.PART_H - (.04 if bore else .001))], mat, 56, bevel=.001)
        o.parent = e
        if bore:
            for i in range(6):
                a = i * math.tau / 6
                geo.cyl('part', (math.cos(a) * .031, math.sin(a) * .031, self.PART_H - .004), (math.cos(a) * .031, math.sin(a) * .031, self.PART_H + .0006), .0055,
                        self.mats['hole'], 16, 0).parent = e
        for c in [e] + list(e.children):
            held(c)
        return e

    def scenery(self):
        m, R = self.mats, self.R
        self.hall_light()
        cell.fence(-2.0, 2.6, 2.1, m)
        cell.fence(-2.1, 1.6, -2.3, m, 'y')
        before = set(bpy.data.objects)
        body = M.paint('machine_cream', (.46, .47, .45), .32, wear=.35, grime=.6)
        trim = M.paint('machine_navy', (.012, .025, .06), .35)
        inside = M.metal('splash_steel', (.4, .42, .43), .36, brushed=1.2, grime=.9)
        # enclosure open toward the arm (-x), door slid to +y; built 0.2 m out, then moved into reach
        shell = set(bpy.data.objects)
        x0, x1, y0, y1 = .82, 2.15, -.52, .72
        box('machine_base', (x1 - x0, y1 - y0, .72), ((x0 + x1) / 2, .1, .36), body, .02)
        box('machine_plinth', (x1 - x0 + .03, y1 - y0 + .03, .09), ((x0 + x1) / 2, .1, .045), trim, .008)
        for y in (y0 + .02, y1 - .02):
            box('side_wall', (x1 - x0, .045, 1.35), ((x0 + x1) / 2, y, 1.39), inside, .006)
            box('front_post', (.07, .08, 1.35), (x0 + .03, y, 1.39), body, .012)
        box('back_wall', (.05, y1 - y0, 1.35), (x1 - .02, .1, 1.39), inside, .006)
        box('roof', (x1 - x0 + .04, y1 - y0 + .04, .1), ((x0 + x1) / 2, .1, 2.12), body, .03)
        box('header', (.07, y1 - y0, .14), (x0 + .03, .1, 2.0), trim, .012)
        box('sill', (.07, y1 - y0, .05), (x0 + .02, .1, .74), trim, .006)
        box('door', (.035, .62, 1.24), (x0 - .03, y1 + .3, 1.36), body, .012)
        box('door_glass', (.012, .42, .6), (x0 - .05, y1 + .3, 1.55), M.plain('glass_smoked', (.02, .03, .035), .03, alpha=.6), .004)
        geo.cyl('door_handle', (x0 - .075, y1 + .04, 1.15), (x0 - .075, y1 + .04, 1.55), .012, m['bright'], 16, .002)
        geo.cyl('door_rail', (x0 - .03, y0, 2.07), (x0 - .03, y1 + .62, 2.07), .018, m['bright'], 12, .002)
        # table with T slots, vise, spindle head, coolant
        box('work_table', (.5, .8, .09), (1.3, .1, .77), m['table'], .006)
        for dx in (-.15, -.05, .05, .15):
            box('t_slot', (.016, .78, .004), (1.3 + dx, .1, .8165), m['hole'], 0)
        v = self.VISE + V((.2, 0, 0))
        box('vise_bed', (.16, .34, .07), (v.x, v.y, .85), m['bright'], .006)
        for s in (-1, 1):
            box('vise_jaw', (.15, .05, .11), (v.x, v.y + s * (self.PART_R + .028), .935), M.metal('vise_black', (.08, .085, .09), .35), .006)
        box('parallel', (.1, .09, .095), (v.x, v.y, .9325), m['bright'], .002)
        box('spindle_carriage', (.34, .3, .42), (1.75, .1, 1.74), body, .04)
        box('spindle_arm', (.34, .2, .2), (1.5, .1, 1.72), body, .03)
        geo.cyl('spindle', (1.42, .1, 1.78), (1.42, .1, 1.5), .085, m['bright'], 48, .008)
        geo.cyl('tool_holder', (1.42, .1, 1.5), (1.42, .1, 1.41), .036, m['dark'], 32, .004)
        geo.cyl('end_mill', (1.42, .1, 1.41), (1.42, .1, 1.32), .01, m['bright'], 16, .001)
        for s in (-1, 1):
            geo.tube('coolant_hose', [(1.52, .1 + s * .09, 1.68), (1.49, .1 + s * .13, 1.5), (1.44, .1 + s * .07, 1.38)], .012, m['duct_flex'], 14)
        for i in range(700):
            p = V((R.uniform(1.07, 1.55), R.uniform(-.3, .5), .817))
            o = geo.box('chip', (R.uniform(.004, .014), R.uniform(.001, .003), .0012), p, m['bright'], 0, Matrix.Rotation(R.uniform(0, 3), 4, 'Z'))
        box('work_light', (.04, .7, .02), (1.0, .1, 2.04), M.plain('machine_lamp', (.9, .9, .9), .3, emit=(.95, .97, 1), strength=8), .004)
        area('inside_light', (1.3, .1, 2.0), 14, .5, (1.3, .1, .8), (.95, .97, 1))
        # control panel and stack light
        box('panel', (.34, .1, .46), (x0 + .36, y0 - .05, 1.45), trim, .02)
        box('panel_screen', (.26, .006, .18), (x0 + .36, y0 - .103, 1.55), M.plain('cnc_screen', (.01, .02, .03), .1, emit=(.05, .25, .35), strength=1.5), .002)
        for i in range(12):
            box('key', (.035, .008, .025), (x0 + .27 + (i % 4) * .06, y0 - .103, 1.39 - (i // 4) * .045), m['cabinet'], .003)
        geo.cyl('estop', (x0 + .36, y0 - .1, 1.27), (x0 + .36, y0 - .13, 1.27), .028, m['red'], 24, .004)
        for i, k in enumerate(('lamp_green', 'lamp_off', 'lamp_off')):
            geo.cyl('stack_light', (1.9, -.35, 2.17 + i * .07), (1.9, -.35, 2.235 + i * .07), .035, m[k], 24, .004)
        bpy.context.view_layer.update()
        for o in set(bpy.data.objects) - shell:
            if o.parent is None:
                o.location.x -= .2
        # tray table with blanks and finished parts
        box('tray_table', (.86, .4, .035), (.45, -1.02, .82), m['table'], .006)
        for x in (.07, .83):
            for y in (-1.18, -.86):
                box('table_leg', (.05, .05, .8), (x, y, .4), m['structure'], .004)
        box('tray', (.78, .32, .012), (.45, -1.02, .844), m['dark'], .003)
        self.obstacles = [o for o in bpy.data.objects if o not in before]
        blank = M.metal('sawn_blank', (.2, .19, .18), .55, grime=1)
        finished = M.metal('machined', (.6, .61, .62), .2, brushed=2, grime=.15)
        self.finished = self.part('finished', finished, True)
        self.blank = self.part('blank', blank, False)
        for x, y, done in ((.76, -.92, False), (.76, -1.1, False), (.62, -1.1, False), (.14, -1.02, True), (.14, -1.14, True), (.28, -1.14, True)):
            self.part('stock', finished if done else blank, done).location = (x, y, .85)

    def animate(self, t):
        h = Z * (self.PART_H / 2)
        self.finished.location = self.VISE if t < 2.35 else (self.tcp(t) - h if t < 6.65 else self.OUT)
        self.blank.location = self.RAW if t < 8.95 else self.tcp(t) - h
        bpy.context.view_layer.update()

    def extra(self):
        return dict(pick_error_mm=round((self.tcp(2.35) - (self.VISE + Z * self.PART_H / 2)).length * 1000, 2),
                    place_error_mm=round((self.tcp(6.65) - (self.OUT + Z * self.PART_H / 2)).length * 1000, 2))

    def shots(self):
        return {'cell': ((-1.65, -2.5, 2.25), (.65, -.15, 1.05), 32, 8, 3.6),
                'vise': ((.15, -.72, 1.62), (.97, .1, 1.07), 45, 5.6, 2.25),
                'tray': ((-.35, -1.85, 1.5), (.45, -.95, .95), 45, 5.6, 6.5)}


# ---------------------------------------------------------------- grinding
class Grind(Job):
    SECONDS, REACH = 7.0, .27
    TOP = .86                                                              # plate surface
    SEAM_X, Y0, Y1 = .98, -.3, .3
    TILT = math.radians(14)
    DISC = .062
    EYE, LOOK, LENS = ((-.05, -1.28, 1.5), (.28, -.98, 1.32)), ((.95, -.02, .93), (.98, .06, .9)), 45
    see_through = ('disc', 'guard', 'spark', 'flap')
    SPEED = .08

    def tool(self, arm):
        p = FLANGE + X * .023
        arm._on(6, geo.lathe('adaptor', p, X, [(.05, 0), (.05, .025), (.035, .035)], arm.dark, 40, bevel=.002),
                geo.box('compliance', (.075, .11, .11), p + X * .07, arm.steel, .012),
                geo.cyl('motor_housing', p + X * .14 + Z * -.15, p + X * .14 + Z * .02, .052, arm.dark, 48, .01),
                geo.cyl('motor_band', p + X * .14 + Z * -.07, p + X * .14 + Z * -.045, .0535, arm.orange, 48, .001),
                geo.cyl('gear_head', p + X * .1 + Z * .0, p + X * .19 + Z * .0, .045, arm.steel, 40, .008),
                geo.cyl('spindle_nut', p + X * .19, p + X * .227, .014, arm.black, 12, .001))
        disc = geo.cyl('disc', p + X * .227, p + X * .237, self.DISC, M.paint('abrasive', (.05, .022, .012), .85, wear=0, grime=1, coat=0), 56, .002)
        hub = geo.cyl('disc_hub', p + X * .237, p + X * .241, .018, arm.steel, 24, .001)
        arm._on(6, disc, hub)
        for i in range(36):
            a = i * math.tau / 36
            flap = geo.box('flap', (.003, .02, .03), p + X * .2385 + V((0, math.cos(a), math.sin(a))) * self.DISC * .72,
                           M.paint('flap_cloth', (.09, .045, .02), .9, wear=0, coat=0), .0004, Matrix.Rotation(a, 4, 'X'))
            arm._on(6, flap)

    def contact(self, t):
        u = min(1.0, max(0.0, (t - .8) / (self.SECONDS - 1.6)))
        y = self.Y0 + (self.Y1 - self.Y0) * u + .022 * math.sin(t * 9) * (1 if .8 < t < self.SECONDS - .8 else 0)
        return y, u

    def tool_pose(self, t):
        y, _ = self.contact(t)
        lift = .09 * (1 - smooth(t / .8)) + .09 * smooth((t - (self.SECONDS - .8)) / .8)
        # the disc leans back so that only its trailing edge touches
        axis = np.array([math.sin(self.TILT) * .0, math.sin(self.TILT), -math.cos(self.TILT)])
        side = (1, 0, 0)
        rim = np.array([0, math.cos(self.TILT), math.sin(self.TILT)]) * self.DISC
        face = np.array([self.SEAM_X, y, self.TOP + .001 + lift])
        return face + rim + axis * .007, frame(axis, side)

    def scenery(self):
        m, R = self.mats, self.R
        self.hall_light()
        cell.fence(-2.0, 2.6, 2.1, m)
        cell.fence(-1.9, 1.9, 2.7, m, 'y')
        cell.curtain(.1, 2.6, 1.95, m)
        before = set(bpy.data.objects)
        x = self.SEAM_X
        box('bench_top', (.75, 1.1, .05), (x + .06, 0, self.TOP - .07), m['table'], .006)
        for dx in (-.28, .4):
            for y in (-.48, .48):
                box('bench_leg', (.08, .08, self.TOP - .095), (x + dx, y, (self.TOP - .095) / 2), m['structure'], .006)
        plate = M.scanned('rusty_metal_02', .5, tint=(.35, .37, .4), metallic=.8, rough=(.4, .7), bump=.3, saturation=.3)
        for s in (-1, 1):
            box('plate', (.2, .74, .045), (x + s * .1006, 0, self.TOP - .0225), plate, .002)
        for s in (-1, 1):
            for y in (-.34, .34):
                box('clamp_bar', (.14, .045, .03), (x + s * .17, y, self.TOP + .03), m['dark'], .006)
                geo.cyl('clamp_bolt', (x + s * .2, y, self.TOP), (x + s * .2, y, self.TOP + .07), .011, m['bright'], 12, .002)
        self.obstacles = [o for o in bpy.data.objects if o not in before]
        scale = M.metal('weld_scale', (.09, .075, .065), .55, grime=1)
        bright = M.metal('ground_bright', (.62, .61, .59), .24, brushed=3, grime=.1)
        self.bead, self.ground = [], []
        n = 120
        for i in range(n):
            y = self.Y0 - .06 + (self.Y1 - self.Y0 + .12) * (i + .5) / n
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
            for v in bm.verts:
                k = 1 + .22 * noise.noise(v.co * 2.5 + V((i, 0, 0)))
                v.co = V((v.co.x * .011 * k, v.co.y * .006 * k, v.co.z * .006 * k))
            me = bpy.data.meshes.new('bead')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(scale)
            o = link('bead', me)
            o.location = (x, y, self.TOP)
            self.bead.append(o)
            g = box('ground_strip', (.032, (self.Y1 - self.Y0 + .12) / n * 1.05, .0012), (x + R.uniform(-.0015, .0015), y, self.TOP + .0004), bright, 0)
            self.ground.append(g)
        hot = M.plain('spark', (1, .45, .08), .4, emit=(1, .42, .06), strength=28)
        self.sparks = link('spark', bpy.data.meshes.new('spark'))
        self.sparks.data.materials.append(hot)
        self.seeds = [(R.random(), R.gauss(0, .24), R.gauss(.18, .22), R.uniform(2.0, 4.6), R.uniform(.14, .34)) for _ in range(900)]
        self.glow = area('spark_glow', (x, 0, self.TOP + .08), 0, .05, (x, 0, 0), (1, .45, .1))
        cell.prop(M.LIB + '/metal_tool_chest/model.gltf', (2.5, 1.2, 0), 2.5)

    def animate(self, t):
        y, u = self.contact(t)
        working = .8 <= t <= self.SECONDS - .8
        front = self.Y0 + (self.Y1 - self.Y0) * u
        for i, (b, g) in enumerate(zip(self.bead, self.ground)):
            done = b.location.y < front and t > .8 and b.location.y > self.Y0 - .005
            b.hide_render = b.hide_viewport = done
            g.hide_render = g.hide_viewport = not done
        verts, faces = [], []
        if working:
            origin = V((self.SEAM_X, y, self.TOP + .004))
            for ph, side, up, speed, life in self.seeds:
                age = (t + ph * life) % life
                born = self.contact(t - age)[0]
                vel = V((side * speed, speed * .95, abs(up) * speed))        # thrown off ahead of the disc
                p = V((self.SEAM_X, born, self.TOP + .004)) + vel * age + Z * (-4.9 * age * age)
                if p.z < self.TOP - .002 and abs(p.x - self.SEAM_X) < .22 and abs(p.y) < .38:
                    continue
                if p.z < .01:
                    continue
                v = vel + Z * (-9.8 * age)
                tail = p - v.normalized() * min(.045, v.length * .011)
                w = .0011 * (1 - age / life) + .0003
                n = len(verts)
                a = v.normalized().orthogonal().normalized() * w
                b2 = v.normalized().cross(a)
                verts += [p + a, p - a, p + b2, tail]
                faces += [(n, n + 2, n + 3), (n + 2, n + 1, n + 3), (n + 1, n, n + 3), (n, n + 1, n + 2)]
        self.sparks.data.clear_geometry()
        self.sparks.data.from_pydata(verts, [], faces)
        self.sparks.data.update()
        self.glow.location = (self.SEAM_X, y + .04, self.TOP + .07)
        self.glow.data.energy = 1.6 * (1 + .35 * math.sin(t * 83)) if working else 0
        bpy.context.view_layer.update()

    def extra(self):
        gap = []
        for t in np.linspace(1.0, self.SECONDS - 1.0, 60):
            R, o = K.frames(self.joints(t))[-1]
            centre = o + R @ np.array([self.REACH - .007, 0, 0])                # middle of the abrasive face
            x = R[:, 0]
            down = np.array([0, 0, -1.]) + x * x[2]
            gap.append((centre + down / np.linalg.norm(down) * self.DISC)[2] - self.TOP)
        return dict(seam_mm=int((self.Y1 - self.Y0) * 1000), feed_mm_per_s=round((self.Y1 - self.Y0) / (self.SECONDS - 1.6) * 1000), disc_lean_deg=14,
                    disc_edge_above_plate_mm=[round(min(gap) * 1000, 2), round(max(gap) * 1000, 2)])

    def shots(self):
        return {'cell': ((-1.55, -2.25, 2.1), (.75, .0, .95), 35, 8, 3.2),
                'grinding': ((.35, -.72, 1.17), (.98, -.05, .9), 60, 5.6, 3.5),
                'finish': ((.62, -.62, 1.3), (.98, -.14, .86), 70, 5.6, 4.6)}


# ---------------------------------------------------------------- spray painting
class Paint(Job):
    SECONDS, REACH = 8.0, .33
    PANEL_X = 1.42
    ROWS = (1.36, 1.14, .92, .70)
    Y_SPAN = .52
    STANDOFF = .22
    EYE, LOOK, LENS = ((-.95, -1.85, 1.7), (-.35, -2.05, 1.55)), ((.9, .02, 1.0), (1.0, .0, 1.0)), 32
    see_through = ('mist', 'gun', 'cup')
    EXPOSURE = -.15
    SEED_Q = np.radians([-34, 10, 7, -67, -38, 61])                          # wrist the other way up, inside its limits
    WORLD = ((.75, .78, .82, 1), .35)

    def tool(self, arm):
        p = FLANGE + X * .023
        silver = M.metal('gun_alu', (.62, .63, .65), .22, grime=.2)
        arm._on(6, geo.lathe('adaptor', p, X, [(.048, 0), (.048, .02), (.022, .03), (.022, .09)], arm.dark, 40, bevel=.002),
                geo.lathe('gun_body', p + X * .09, X, [(.03, 0), (.038, .012), (.038, .1), (.03, .112), (.03, .13)], silver, 48, bevel=.003),
                geo.lathe('gun_cap', p + X * .22, X, [(.03, 0), (.036, .006), (.036, .02), (.014, .026), (.008, .03)], arm.brass, 48, bevel=.001),
                geo.cyl('gun_cup', p + X * .13 + Z * .035, p + X * .13 + Z * .12, .036, M.plain('cup_plastic', (.7, .75, .8), .1, transmission=.85), 32, .004),
                geo.cyl('gun_cup_lid', p + X * .13 + Z * .12, p + X * .13 + Z * .135, .039, arm.dark, 32, .003),
                geo.tube('gun_hose', [p + X * .1 + Z * -.03, p + X * .06 + Z * -.09, p + X * -.02 + Z * -.095, p + X * -.09 + Z * -.075, p + X * -.12 + Z * -.02], .007, arm.rubber, 10))

    def row_state(self, t):
        """(row, y of the fan, spraying) for a raster of four passes."""
        lead, per = .5, (self.SECONDS - 1.0) / len(self.ROWS)
        u = (t - lead) / per
        n = min(len(self.ROWS) - 1, max(0, int(u)))
        f = min(1.0, max(0.0, u - n))
        sweep = smooth(min(1.0, f / .82))
        a, b = (-self.Y_SPAN, self.Y_SPAN) if n % 2 == 0 else (self.Y_SPAN, -self.Y_SPAN)
        y = a + (b - a) * sweep
        z = self.ROWS[n]
        if f > .82 and n < len(self.ROWS) - 1:
            z += (self.ROWS[n + 1] - z) * smooth((f - .82) / .18)
        return n, y, z, lead <= t <= self.SECONDS - .5 and .02 < f < .82, sweep

    def surface(self, y):
        return self.PANEL_X + .055 * (y / .45) ** 2                        # the panel's crown

    def tool_pose(self, t):
        n, y, z, _, _ = self.row_state(t)
        return np.array([self.surface(y) - self.STANDOFF, y, z]), frame((1, 0, 0), (0, 1, 0))

    def scenery(self):
        m, R = self.mats, self.R
        wall = M.paint('booth_white', (.62, .64, .65), .45, wear=.15, grime=.5)
        floor = M.scanned('metal_grate_rusty', 1.2, metallic=.7, value=.75, saturation=.05, rough=(.35, .7))
        slab('floor', -3.2, 2.6, -3.2, 2.6, floor)
        for x, y, sx, sy in ((2.6, -.3, .08, 5.8), (-.3, 2.6, 5.8, .08)):
            box('booth_wall', (sx, sy, 3.0), (x, y, 1.5), wall, .004)
        before = set(bpy.data.objects)
        filt = M.plain('filter_media', (.35, .34, .3), 1.0)
        frame_mat = M.metal('filter_frame', (.5, .52, .54), .35)
        for i in range(5):
            for k in range(3):
                y, z = -1.6 + i * .68, .45 + k * .68
                box('filter', (.03, .6, .6), (2.54, y, z), filt, .004)
                for s in (-1, 1):
                    box('filter_frame', (.04, .63, .025), (2.52, y, z + s * .31), frame_mat, .002)
                    box('filter_frame', (.04, .025, .63), (2.52, y + s * .31, z), frame_mat, .002)
                for _ in range(26):
                    at = V((2.52, y + R.uniform(-.27, .27), z + R.uniform(-.27, .27)))
                    geo.cyl('fibre', at, at + V((0, R.uniform(-.05, .05), R.uniform(-.05, .05))), .002, filt, 4, 0)
        tube = M.plain('booth_tube', (.95, .96, 1), .4, emit=(.93, .96, 1), strength=7)
        for x in (-1.4, .3, 1.9):
            box('lamp_strip', (.22, 1.6, .03), (x, 2.52, 2.55), tube, .004)
            box('lamp_strip', (.22, 2.4, .03), (x, -.2, 2.98), tube, .004)
        box('booth_door', (1.0, .03, 2.2), (-1.5, 2.54, 1.1), m['cabinet'], .004)
        box('booth_window', (.5, .02, .6), (-1.5, 2.52, 1.55), M.plain('glass_dark', (.01, .014, .02), .04), .002)
        area('ceiling', (.2, -.4, 2.9), 75, 2.4, (.6, 0, .8), (.97, .98, 1))
        area('side', (-1.9, -1.9, 2.0), 30, 1.4, (1.2, 0, 1.0))
        area('rim', (1.2, 2.1, 2.2), 18, 1.0, (1.3, 0, 1.0))
        # the panel on a trestle: a gently crowned cabinet door
        paint = M.plain('panel_paint', (.22, .23, .25), .55)
        N, L = paint.node_tree.nodes, paint.node_tree.links
        P = N['Principled BSDF']
        sep = N.new('ShaderNodeSeparateXYZ')
        L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], sep.inputs[0])

        def value(v):
            node = N.new('ShaderNodeValue')
            node.outputs[0].default_value = v
            return node
        self.done_z, self.band_z, self.front, self.way = value(9), value(9), value(0), value(1)

        def op(name, a, b):
            node = N.new('ShaderNodeMath')
            node.operation = name
            for i, src in enumerate((a, b)):
                if isinstance(src, (int, float)):
                    node.inputs[i].default_value = src
                else:
                    L.new(src, node.inputs[i])
            return node.outputs[0]
        z = sep.outputs['Z']

        def feather(d, width):
            return op('MINIMUM', 1, op('MAXIMUM', 0, op('ADD', op('DIVIDE', d, width), .5)))
        finished = feather(op('SUBTRACT', z, self.done_z.outputs[0]), .06)       # the fan leaves a soft edge, not a step
        in_band = feather(op('SUBTRACT', z, self.band_z.outputs[0]), .06)
        behind = feather(op('MULTIPLY', op('SUBTRACT', self.front.outputs[0], sep.outputs['Y']), self.way.outputs[0]), .09)
        wet = op('MAXIMUM', finished, op('MULTIPLY', in_band, behind))
        L.new(M._mix(N, L, (.22, .23, .25), (.62, .11, .006), wet), P.inputs['Base Color'])
        L.new(op('SUBTRACT', .55, op('MULTIPLY', wet, .43)), P.inputs['Roughness'])
        cols, rows = 48, 40
        bm = bmesh.new()
        vs = []
        for j in range(rows + 1):
            for i in range(cols + 1):
                y = -.45 + .9 * i / cols
                zz = .6 + .86 * j / rows
                x = self.surface(y)
                vs.append(bm.verts.new((x, y, zz)))
        for j in range(rows):
            for i in range(cols):
                a = j * (cols + 1) + i
                bm.faces.new((vs[a], vs[a + cols + 1], vs[a + cols + 2], vs[a + 1]))
        me = bpy.data.meshes.new('panel')
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(paint)
        panel = link('panel', me)
        mod = panel.modifiers.new('solid', 'SOLIDIFY')
        mod.thickness, mod.offset = .012, -1
        for y in (-.3, .3):
            geo.cyl('hanger', (self.PANEL_X + .06, y, 1.455), (self.PANEL_X + .06, y, 1.9), .006, frame_mat, 8, 0)
            geo.cyl('stand_post', (self.PANEL_X + .16, y, 0), (self.PANEL_X + .16, y, 1.9), .025, m['dark'], 16, .002)
        geo.cyl('stand_bar', (self.PANEL_X + .1, -.5, 1.9), (self.PANEL_X + .1, .5, 1.9), .022, m['dark'], 16, .002)
        for y in (-.3, .3):
            box('stand_foot', (.5, .06, .04), (self.PANEL_X + .16, y, .02), m['dark'], .006)
        self.obstacles = [o for o in bpy.data.objects if o not in before]
        self.mist = link('mist', bpy.data.meshes.new('mist'))
        self.mist.data.materials.append(M.plain('paint_mist', (.75, .15, .01), .6, emit=(.5, .09, .004), strength=.35, alpha=.26))
        self.seeds = [(R.random(), R.random()**.5, R.uniform(0, math.tau), R.uniform(.6, 1.25)) for _ in range(22000)]
        for x, y in ((1.9, -1.9), (2.15, -1.75)):
            geo.cyl('paint_drum', (x, y, 0), (x, y, .34), .15, m['drum'], 40, .01)

    def animate(self, t):
        n, y, z, spraying, sweep = self.row_state(t)
        per = (self.SECONDS - 1.0) / len(self.ROWS)
        u = (t - .5) / per
        finished_rows = min(len(self.ROWS), max(0, int(u) + (1 if u - int(u) > .82 else 0))) if u > 0 else 0
        half = .11
        self.done_z.outputs[0].default_value = 9 if finished_rows == 0 else self.ROWS[finished_rows - 1] - half
        active = finished_rows < len(self.ROWS) and t > .5 and finished_rows == n
        self.band_z.outputs[0].default_value = self.ROWS[n] - half if active else 9
        self.front.outputs[0].default_value = y
        self.way.outputs[0].default_value = 1 if n % 2 == 0 else -1
        verts, faces = [], []
        if spraying:
            nozzle = V((self.surface(y) - self.STANDOFF, y, z))
            for ph, r, a, speed in self.seeds:
                s = (t * 5.5 * speed + ph) % 1.0
                wide = .02 + .095 * s
                p = nozzle + V((s * self.STANDOFF * .99, math.cos(a) * r * wide * .55, math.sin(a) * r * wide * 1.25))
                size = .00045 + .0008 * s
                k = len(verts)
                verts += [p + V((0, size, 0)), p + V((0, -size * .5, size * .8)), p + V((0, -size * .5, -size * .8)), p + V((size * 2.5, 0, 0))]
                faces += [(k, k + 1, k + 3), (k + 1, k + 2, k + 3), (k + 2, k, k + 3), (k, k + 2, k + 1)]
        self.mist.data.clear_geometry()
        self.mist.data.from_pydata(verts, [], faces)
        self.mist.data.update()
        bpy.context.view_layer.update()

    def extra(self):
        gaps = []
        for t in np.linspace(.5, self.SECONDS - .5, 80):
            p = self.tcp(t)
            gaps.append(self.surface(p.y) - p.x)
        return dict(passes=len(self.ROWS), row_pitch_mm=220, nozzle_to_panel_mm=[round(min(gaps) * 1000), round(max(gaps) * 1000)],
                    peak_gun_speed_m_s=round(max((self.tcp(t + .02) - self.tcp(t)).length / .02 for t in np.linspace(.5, self.SECONDS - .6, 200)), 2))

    def shots(self):
        return {'booth': ((-1.8, -2.5, 1.9), (.95, 0, 1.0), 32, 8, 3.1),
                'gun': ((.45, -.95, 1.35), (1.22, -.05, 1.12), 50, 5.6, 3.1),
                'panel': ((-.2, -.75, 1.55), (1.42, .05, 1.0), 45, 8, 5.0)}


SCENES = {'palletise': Palletise, 'tending': Tending, 'grind': Grind, 'paint': Paint}

if __name__ == '__main__':
    name = os.environ.get('SCENE', 'palletise')
    if name == 'paint':
        class Painted(Paint):
            def build(self):
                M.paint('robot_orange', (.6, .62, .63), .3)                   # paint robots are usually pale
                super().build()
        run(Painted, name, Painted.SECONDS)
    else:
        run(SCENES[name], name, SCENES[name].SECONDS)
