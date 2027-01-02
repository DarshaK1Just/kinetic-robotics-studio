"""Tenth benchmark: a four-legged inspection robot trots through a plant room, steps over a hose and reads a gauge.
It walks along +x; pipe racks run along both sides. Metres, z up.
  blender -b -P workbench/tools/studio/quadruped.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 6.0
PERIOD, DUTY, LIFT = .56, .6, .1
THIGH, SHANK, FOOT_R = .27, .27, .03
HEIGHT, HIP_X, HIP_Y, OFFSET = .43, .27, .11, .085
LEGS = dict(fl=(1, 1, 0.0), rr=(-1, -1, 0.0), fr=(1, -1, .5), rl=(-1, 1, .5))       # front, side, phase
HOSE_X, HOSE_R = 1.35, .032
WALK_END, ACCEL = 4.3, .7
V_MAX = .65


def travel(t):
    """Body distance: ease up to speed, cruise, ease to a stop."""
    def ramp(u):                                                                   # integral of a smooth speed step
        u = min(1.0, max(0.0, u))
        return u**3 - u**4 / 2
    t = min(t, WALK_END)
    a = ACCEL * V_MAX * ramp(t / ACCEL)
    b = V_MAX * max(0.0, min(t, WALK_END - ACCEL) - ACCEL)
    u = max(0.0, (t - (WALK_END - ACCEL)) / ACCEL)
    c = ACCEL * V_MAX * (u - ramp(u))
    return a + b + c


def foothold(leg, n):
    """Where foot n of a leg lands: under the hip at mid-stance, moved off the hose if needed."""
    front, side, phase = LEGS[leg]
    mid = (n - phase + DUTY / 2) * PERIOD
    x = travel(max(0, mid)) + front * HIP_X
    if abs(x - HOSE_X) < .1:
        x = HOSE_X + (.1 if x >= HOSE_X else -.1)
    return V((x, side * (HIP_Y + OFFSET), FOOT_R))


def foot(leg, t):
    """Foot centre and whether it is on the ground."""
    phase = LEGS[leg][2]
    s = t / PERIOD + phase
    n = math.floor(s)
    f = s - n
    if f < DUTY:
        return foothold(leg, n), True
    u = (f - DUTY) / (1 - DUTY)
    a, b = foothold(leg, n), foothold(leg, n + 1)
    if (b - a).length < .004:
        return a, True
    e = u * u * (3 - 2 * u)
    over = min(a.x, b.x) - .02 < HOSE_X < max(a.x, b.x) + .02
    height = (LIFT + (.06 if over else 0)) * math.sin(math.pi * u)**.8 * min(1, (b - a).length / .15)
    return a.lerp(b, e) + Z * height, False


def body(t):
    x = travel(t)
    walking = min(1.0, t / .5) * min(1.0, max(0.0, (WALK_END - t) / .5))
    look = min(1.0, max(0.0, (t - WALK_END - .25) / .8))
    look = look * look * (3 - 2 * look)
    z = HEIGHT + .008 * math.cos(t / PERIOD * math.tau * 2) * walking
    pitch = math.radians(-16) * look                                              # nose up toward the gauge
    return Matrix.Translation((x, 0, z)) @ Matrix.Rotation(pitch, 4, 'Y')


def leg_points(leg, t, frame):
    """Hip pivot, hip-to-thigh offset, knee and foot in the world, plus the knee's interior angle."""
    front, side, _ = LEGS[leg]
    hip = V((front * HIP_X, side * HIP_Y, 0))
    target = frame.inverted() @ foot(leg, t)[0] - hip
    lateral = math.sqrt(max(1e-6, target.y**2 + target.z**2 - OFFSET**2))
    roll = math.atan2(target.y, -target.z) - math.atan2(side * OFFSET, lateral)
    rot = Matrix.Rotation(roll, 3, 'X')
    off = rot @ V((0, side * OFFSET, 0))
    d = target - off
    r = min(d.length, THIGH + SHANK - .001)
    u = d.normalized()
    across = (rot @ Y).cross(u).normalized()
    if across.x > 0:
        across = -across                                                          # knees point backwards
    a = (THIGH**2 - SHANK**2 + r * r) / (2 * r)
    knee = off + u * a + across * math.sqrt(max(0, THIGH**2 - a * a))
    interior = math.degrees(math.acos(max(-1, min(1, (THIGH**2 + SHANK**2 - r * r) / (2 * THIGH * SHANK)))))
    w = lambda p: frame @ (hip + p)
    return w(V()), w(off), w(knee), w(off + u * r), interior, math.degrees(roll), d.length


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def box(name, size, at, mat, bevel=.004, turn=0.0, parent=None):
    o = geo.box(name, size, (0, 0, 0), mat, min(bevel, min(size) * .35))
    o.location, o.rotation_euler = at, (0, 0, turn)
    if parent:
        o.parent = parent
    return o


def rod(name, length, radii, mat, seg=28):
    r0, r1 = radii
    o = geo.lathe(name, (0, 0, 0), Z, [(r0 * .6, -r0 * .4), (r0, r0 * .2), (r0 * .92, length * .35), (r1, length - r1 * .4), (r1 * .6, length)], mat, seg, bevel=.002)
    o.rotation_mode = 'QUATERNION'
    return o


def aim_rod(o, a, b):
    o.location, o.rotation_quaternion = a, (b - a).to_track_quat('Z', 'Y')


class Robot:
    def __init__(self, m):
        self.root = geo.empty('body', (0, 0, 0))
        def k(o):
            o.parent = self.root
            o['machine'] = True
            return o
        k(box('torso', (.52, .17, .12), (0, 0, .005), m['graphite'], .035))
        k(box('top', (.46, .19, .045), (0, 0, .07), m['orange'], .018))
        k(box('belly', (.4, .15, .02), (0, 0, -.062), m['black'], .008))
        for s in (-1, 1):
            k(box('side_panel', (.3, .012, .075), (0, s * .09, .005), m['orange'], .006))
            k(box('strip', (.16, .004, .01), (.02, s * .0975, .022), m['glow'], .001))
            text = geo.text('KINETIC  Q4', (0, s * .0972, -.012), m['black'], .026, (math.pi / 2, 0, 0 if s < 0 else math.pi))
            k(text)
            for i in range(7):
                k(box('vent', (.006, .004, .05), (-.11 - i * .012, s * .0965, .0), m['black'], .001))
        k(box('head', (.085, .15, .09), (.3, 0, .02), m['graphite'], .028))
        k(box('face', (.006, .12, .05), (.343, 0, .022), m['glass'], .003))
        for y in (-.035, .035):
            k(geo.cyl('eye', (.344, y, .022), (.352, y, .022), .014, m['black'], 28, .002))
            k(geo.cyl('eye_glass', (.352, y, .022), (.354, y, .022), .009, m['glass'], 28, 0))
        k(geo.cyl('mast', (.1, 0, .09), (.1, 0, .135), .014, m['black'], 20, .002))
        k(geo.cyl('lidar', (.1, 0, .135), (.1, 0, .185), .05, m['black'], 48, .008))
        k(geo.cyl('lidar_window', (.1, 0, .148), (.1, 0, .17), .0508, m['glass'], 48, 0))
        k(box('payload', (.16, .13, .05), (-.11, 0, .115), m['graphite'], .012))
        k(geo.cyl('thermal', (-.03, 0, .12), (-.012, 0, .12), .024, m['black'], 32, .003))
        k(box('handle', (.2, .018, .012), (-.1, 0, .152), m['black'], .005))
        for s in (-1, 1):
            k(geo.cyl('antenna', (-.23, s * .06, .09), (-.25, s * .07, .2), .004, m['black'], 10, 0))
        self.legs = {}
        for leg, (front, side, _) in LEGS.items():
            parts = dict(abductor=rod('abductor', OFFSET, (.052, .05), m['graphite']), hip=rod('hip_motor', .075, (.058, .058), m['black']),
                         hip_cap=rod('hip_cap', .012, (.04, .04), m['alu']), thigh=rod('thigh', THIGH, (.04, .026), m['orange']),
                         knee=rod('knee', .062, (.032, .032), m['black']), knee_cap=rod('knee_cap', .068, (.014, .014), m['alu']),
                         shank=rod('shank', SHANK - .01, (.022, .014), m['graphite']),
                         pad=geo.lathe('foot', (0, 0, -FOOT_R), Z, [(.018, 0), (FOOT_R, .012), (FOOT_R, .035), (.022, .052), (.001, .058)], m['rubber'], 28, bevel=.002),
                         cable=geo.empty('cable', (0, 0, 0)))
            for o in parts.values():
                o['machine'] = True
            self.legs[leg] = parts

    def at(self, t):
        frame = body(t)
        self.root.matrix_world = frame
        for leg, p in self.legs.items():
            hip, off, knee, toe, *_ = leg_points(leg, t, frame)
            axis = (off - hip).normalized()
            aim_rod(p['abductor'], hip, off)
            aim_rod(p['hip'], off - axis * .035, off + axis * .04)
            aim_rod(p['hip_cap'], off + axis * .038, off + axis * .05)
            aim_rod(p['thigh'], off, knee)
            aim_rod(p['knee'], knee - axis * .031, knee + axis * .031)
            aim_rod(p['knee_cap'], knee - axis * .034, knee + axis * .034)
            aim_rod(p['shank'], knee, toe)
            p['pad'].location = toe


class Plant:
    def __init__(self, m, gauge):
        R = random.Random(3)
        me = bpy.data.meshes.new('floor')
        pts = [(-8, -4), (12, -4), (12, 4), (-8, 4)]
        me.from_pydata([(x, y, 0) for x, y in pts], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for i, co in enumerate(pts):
            uv.data[i].uv = co
        me.materials.append(m['floor'])
        link('floor', me)
        for y in (-.62, .62):
            box('walk_line', (18, .06, .001), (2, y, .0006), m['yellow'], 0)
        geo.tube('hose', [(HOSE_X - .02, -1.5, HOSE_R), (HOSE_X + .01, -.5, HOSE_R), (HOSE_X - .01, .35, HOSE_R), (HOSE_X + .02, 1.4, HOSE_R)], HOSE_R, m['hose'], 24)
        end = gauge.x + .5
        box('end_wall', (.16, 6, 3.6), (end + .25, 0, 1.8), m['block'], 0)
        for side in (-1, 1):
            box('side_wall', (20, .16, 3.6), (2, side * 2.6, 1.8), m['block'], 0)
            for x in range(-6, 12, 2):
                box('column', (.14, .14, 3.4), (x, side * 1.75, 1.7), m['structure'], .008)
                box('plinth', (.3, .3, .06), (x, side * 1.75, .03), m['concrete'], .01)
            for i, (z, r, mat) in enumerate(((.28, .09, 'pipe_red'), (.62, .06, 'pipe_ochre'), (1.35, .12, 'pipe_grey'), (2.1, .075, 'pipe_green'), (2.45, .05, 'pipe_ochre'))):
                y = side * (1.42 + .05 * (i % 2))
                geo.cyl('pipe', (-7, y, z), (end + .17, y, z), r, m[mat], 32, 0)
                for k in range(-5, 9):
                    x = k * 1.35 + i * .31 + side * .2
                    if x > end:
                        continue
                    geo.cyl('flange', (x - .025, y, z), (x + .025, y, z), r + .035, m[mat], 32, .004)
                    for b in range(8):
                        a = b * math.tau / 8
                        geo.cyl('bolt', (x - .036, y + (r + .018) * math.cos(a), z + (r + .018) * math.sin(a)),
                                (x + .036, y + (r + .018) * math.cos(a), z + (r + .018) * math.sin(a)), .009, m['steel'], 8, 0)
            for x in (-1.4, 2.6, 4.9):                                       # hand valves
                y = side * 1.47
                geo.cyl('valve_stem', (x, y, .62), (x, side * 1.22, .62), .018, m['steel'], 16, .002)
                wheel = [(x + .11 * math.cos(a), side * 1.21, .62 + .11 * math.sin(a)) for a in (i * math.tau / 24 for i in range(25))]
                geo.tube('valve_wheel', wheel, .011, m['pipe_red'], 10)
                for a in range(3):
                    d = V((math.cos(a * math.pi / 3), 0, math.sin(a * math.pi / 3))) * .11
                    geo.cyl('spoke', V((x, side * 1.21, .62)) - d, V((x, side * 1.21, .62)) + d, .006, m['pipe_red'], 10, 0)
            for x in (-.2, 3.5):
                geo.lathe('tank', (x, side * 2.1, 0), Z, [(.42, 0), (.42, 1.5), (.3, 1.72), (.001, 1.8)], m['tank'], 48, bevel=.01)
            box('tray', (20, .3, .05), (2, side * 1.5, 2.85), m['structure'], .006)
            for k in range(5):
                geo.cyl('cable', (-7, side * (1.4 + k * .045), 2.9), (end, side * (1.4 + k * .045), 2.9), .014, m['black'], 10, 0)
        for x in range(-4, 11, 3):
            box('beam', (.12, 5.2, .18), (x, 0, 3.35), m['structure'], .008)
            box('fitting', (.9, .16, .07), (x + 1.2, 0, 3.22), m['black'], .01)
            box('diffuser', (.86, .12, .008), (x + 1.2, 0, 3.182), m['glow'], 0)
            data = bpy.data.lights.new('bay', 'AREA')
            data.energy, data.size, data.color = 75, .8, (1, .96, .9)
            link('bay', data).location = (x + 1.2, 0, 3.15)
        # the gauge the robot reads, on a pipe stub from the end wall
        c = gauge
        geo.cyl('stub', (c.x + .05, c.y, c.z - .02), (end + .17, c.y, c.z - .02), .03, m['pipe_grey'], 24, .002)
        geo.cyl('riser', (end + .02, c.y, 0), (end + .02, c.y, 2.9), .07, m['pipe_grey'], 32, 0)
        geo.cyl('gauge_case', (c.x, c.y, c.z), (c.x + .06, c.y, c.z), .095, m['steel'], 64, .006)
        geo.cyl('gauge_face', (c.x - .002, c.y, c.z), (c.x, c.y, c.z), .083, m['dial'], 64, 0)
        for i in range(51):                                                     # 0 to 10 bar over 270 degrees
            a = math.radians(225 - i * 5.4)
            r0 = .063 if i % 10 == 0 else .068 if i % 5 == 0 else .072
            mid = (r0 + .078) / 2
            o = box('tick', (.0006, .078 - r0, .0027 if i % 10 == 0 else .001), (0, 0, 0), m['black'], 0)
            o.matrix_world = Matrix.Translation((c.x - .0028, c.y - mid * math.cos(a), c.z + mid * math.sin(a))) @ Matrix.Rotation(a, 4, 'X').inverted()
            if i % 10 == 0:
                geo.text(str(i // 5), (c.x - .003, c.y - .05 * math.cos(a), c.z + .05 * math.sin(a)), m['black'], .012, (math.pi / 2, 0, -math.pi / 2))
        geo.text('bar', (c.x - .003, c.y, c.z - .032), m['black'], .013, (math.pi / 2, 0, -math.pi / 2))
        a = math.radians(225 - .63 * 270)                                       # reads 6.3 bar
        tip = V((c.x - .005, c.y - .068 * math.cos(a), c.z + .068 * math.sin(a)))
        geo.cyl('needle', (c.x - .005, c.y, c.z), tip, .0018, m['pipe_red'], 10, 0)
        geo.cyl('needle_hub', (c.x - .008, c.y, c.z), (c.x - .002, c.y, c.z), .008, m['black'], 20, .001)
        for i in range(60):                                                     # small debris and stains
            box('grit', (R.uniform(.006, .02), R.uniform(.006, .02), .003), (R.uniform(-2, 5), R.uniform(-1.1, 1.1), .0015), m['concrete'], 0, R.uniform(0, 3))


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(floor=M.scanned('concrete_floor_painted', 2.4, value=.75, rough=(.25, .7), bump=.5), block=M.scanned('brushed_concrete_2', 2.4, tint=(.8, .84, .82), bump=.5),
                    concrete=M.scanned('concrete_floor_worn_001', 1.5, value=.8), structure=M.scanned('blue_metal_plate', 1.2, tint=(.5, .55, .58), metallic=.4),
                    graphite=M.paint('graphite', (.04, .044, .05), .34, wear=.6), orange=M.paint('orange_paint', (.75, .17, .008), .32, wear=.8),
                    black=plain('black', (.012, .012, .014), .4), rubber=plain('rubber', (.016, .016, .018), .75), alu=M.metal('aluminium', (.55, .56, .57), .34),
                    steel=M.metal('stainless', (.45, .46, .46), .34, grime=.6), glass=plain('dark_glass', (.008, .012, .02), .03),
                    glow=plain('glow', (1, 1, 1), .3, emit=(1, .97, .92), strength=5), hose=plain('hose', (.015, .06, .1), .45), dial=plain('dial', (.75, .75, .72), .3),
                    yellow=M.paint('safety_yellow', (.7, .42, .008), .45, wear=1), pipe_red=M.paint('pipe_red', (.3, .018, .012), .45, grime=1),
                    pipe_ochre=M.paint('pipe_ochre', (.45, .27, .015), .45, grime=1), pipe_grey=M.paint('pipe_grey', (.23, .25, .26), .4, grime=1),
                    pipe_green=M.paint('pipe_green', (.02, .17, .08), .42, grime=1), tank=M.paint('tank_paint', (.3, .33, .34), .38, grime=1))
        self.mats = mats
        nose = body(DURATION) @ V((.354, 0, .022))
        axis = body(DURATION).to_quaternion() @ X
        self.gauge = nose + axis * .62
        Plant(mats, self.gauge)
        self.robot = Robot(mats)
        for name, at, energy, size, target in (('key', (-.5, -1.4, 2.2), 30, .5, (1.6, 0, .35)), ('rim', (4.2, 1.1, 2.0), 35, .35, (2.2, 0, .4)),
                                               ('face', (self.gauge.x - .6, -.5, 1.4), 6, .3, tuple(self.gauge))):
            data = bpy.data.lights.new(name, 'AREA')
            data.energy, data.size, data.color = energy, size, (.85, .92, 1) if name == 'rim' else (1, .95, .88)
            o = link(name, data)
            o.location, o.rotation_euler = at, (V(target) - V(at)).to_track_quat('-Z', 'Y').to_euler()
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .01
        world = s.world = bpy.data.worlds.new('plant')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.25, .3, .36, 1), .4

    def at(self, t):
        self.robot.at(t)
        bpy.context.view_layer.update()

    def aim(self, eye, target, lens, fstop=None):
        c = self.cam
        c.location = eye
        c.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens = lens
        c.data.dof.use_dof = bool(fstop)
        if fstop:
            c.data.dof.aperture_fstop, c.data.dof.focus_distance = fstop, (V(target) - V(eye)).length
        bpy.context.view_layer.update()

    def engine(self, width, height, samples):
        s = self.s
        s.render.engine = 'CYCLES'
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        c = s.cycles
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .015, True, 'OPENIMAGEDENOISE'
        c.sample_clamp_indirect = 5
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', .3))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def shots(sc):
    """name: eye, target, lens, f-stop, time."""
    mid, end = travel(2.2), travel(DURATION)
    g = sc.gauge
    frame = body(DURATION)
    nose = frame @ V((.358, 0, .022))
    return {
        'walk': ((mid + 1.35, -1.05, .62), (mid - .02, 0, .36), 40, 5.6, 2.2),
        'step': ((HOSE_X + .35, -1.25, .3), (HOSE_X - .02, 0, .26), 45, 5.6, 2.05),
        'gauge': ((end - .75, -1.0, .95), (end + .55, 0, .66), 38, 5.6, DURATION),
        'robot_camera': (tuple(nose), tuple(g), 50, None, DURATION),
        'aisle': ((-2.4, -.75, 1.55), (2.0, .05, .5), 30, None, 3.0),
    }


def motion_frames(sc):
    """6 s: track beside and ahead of the robot, then settle behind it as it looks up at the gauge."""
    n = int(DURATION * FPS)
    for f in range(n):
        t = f / FPS
        x = travel(t)
        s = min(1.0, max(0.0, (t - 3.6) / 1.8))
        s = s * s * (3 - 2 * s)
        drift = max(0.0, t - 4.2) / (DURATION - 4.2)                          # keep creeping forward after the stop
        eye = V((x + 1.25, -1.1, .68)).lerp(V((travel(DURATION) - 1.55 + .16 * drift, -1.15, 1.08 - .05 * drift)), s) - Y * .12 * math.sin(math.pi * s)
        look = V((x + .05, 0, .34)).lerp(V((travel(DURATION) + .36, 0, .54)), s)
        yield f, t, tuple(eye), tuple(look), 36


def qa(sc):
    """Foot slip, support, knee range, clearance over the hose and from the floor, and the gauge in the robot's view."""
    slip, support, knee, roll, reach, hose, sink, prev = 0, [], [], [], [], [], [], {}
    hz = 240
    for i in range(int(DURATION * hz) + 1):
        t = i / hz
        frame = body(t)
        down = 0
        for leg in LEGS:
            p, on = foot(leg, t)
            *_, interior, r, length = leg_points(leg, t, frame)
            knee.append(interior)
            roll.append(r)
            reach.append(length / (THIGH + SHANK))
            down += on
            sink.append(p.z - FOOT_R)
            if on and leg in prev and prev[leg][1]:
                slip = max(slip, (p - prev[leg][0]).length)
            prev[leg] = (p, on)
            if abs(p.x - HOSE_X) < HOSE_R + FOOT_R:
                hose.append(math.hypot(p.x - HOSE_X, p.z - HOSE_R) - HOSE_R - FOOT_R)
        support.append(down)
    sc.at(DURATION)
    nose = body(DURATION) @ V((.358, 0, .022))
    d = sc.gauge - nose
    off_axis = math.degrees((body(DURATION).to_quaternion() @ X).angle(d.normalized()))
    px = .166 / (d.length * 36 / 50) * 1920
    hidden = []
    for f, t, eye, look, lens in motion_frames(sc):
        sc.at(t)
        sc.aim(eye, look, lens)
        target = body(t) @ V((0, -.1, .03))
        v = target - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), V(eye), v.normalized(), distance=v.length - .05)
        if ok and not obj.get('machine'):
            hidden.append((f, obj.name.split('.')[0]))
    return dict(seconds=DURATION, distance_m=round(travel(DURATION), 2), speed_m_s=V_MAX, stance_foot_slip_mm=round(slip * 1000, 3),
                min_feet_down=min(support), foot_lowest_mm=round(min(sink) * 1000, 2), foot_clearance_over_hose_mm=round(min(hose) * 1000, 1) if hose else None,
                knee_interior_deg=[round(min(knee), 1), round(max(knee), 1)], hip_roll_deg=[round(min(roll), 1), round(max(roll), 1)],
                peak_leg_extension=round(max(reach), 3), gauge_off_camera_axis_deg=round(off_axis, 2), gauge_width_px_at_1920=round(px),
                camera_frames_body_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                method='kinematic trot; two-foot support phases are not dynamically balanced or simulated, and no controller or terrain sensing is modelled')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-quadruped.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        frames = list(motion_frames(sc))
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, len(frames))
        for f, t, eye, look, lens in frames:
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, look, lens, 4.0)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 144) if full else (640, 360, 48)))
        for name, (eye, target, lens, fstop, t) in shots(sc).items():
            if rest and name not in rest:
                continue
            sc.at(t)
            sc.aim(eye, target, lens, fstop)
            stats[name] = sc.render(f'{out}/{name}.png')
            print('RENDERED', name, stats[name], flush=True)
    stats['_scene'] = dict(objects=len(sc.s.objects))
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)


if __name__ == '__main__':
    main()
