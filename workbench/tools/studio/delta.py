"""Ninth benchmark: a delta robot lifts off-colour packets from a moving belt into collecting trays.
The belt runs along +x, trays are at +y, the operator side is -y. Metres, z up.
  blender -b -P workbench/tools/studio/delta.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 6.0
BELT, SPEED = .9, .3                                  # belt top height, m/s
CYCLE, FIRST = .5, .55                                # one pick every half second
BASE = V((0, .08, 1.545))                              # motor plane
RB, RE, LU, LL = .2, .05, .3, .66                     # motor radius, effector radius, upper arm, forearm
PACK = (.085, .055, .024)
TRAY_Y, TRAY_Z = .37, .875
JOINT_LIMIT = 900                                     # deg/s, assumed
R = random.Random(41)
COLOURS = ('red', 'blue')                             # what gets removed; 'good' stays on the belt


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * s * (s * (6 * s - 15) + 10)


def grab_time(k):
    return FIRST + CYCLE * k


PICKS = []
for k in range(11):
    colour = R.choice(COLOURS)
    x, y = R.uniform(-.14, 0), R.uniform(-.13, .07)
    PICKS.append(dict(k=k, colour=colour, x=x, y=y, turn=R.uniform(-.7, .7)))
_count = {c: 0 for c in COLOURS}
for p in PICKS:
    n = _count[p['colour']]
    _count[p['colour']] += 1
    p['place'] = V(((-.17 if p['colour'] == 'red' else .17) + (n % 3 - 1) * .095, TRAY_Y + (n // 3 - .5) * .065, TRAY_Z + PACK[2]))
REST = V((-.05, .05, BELT + .17))


def item_top(p, t):
    """Where a packet's top face is while it rides the belt."""
    return V((p['x'] + SPEED * (t - grab_time(p['k'])), p['y'], BELT + PACK[2]))


def tool(t):
    """Suction cup face position: approach the moving packet, take it, carry it, release."""
    for p in PICKS:
        tg = grab_time(p['k'])
        start = PICKS[p['k'] - 1]['place'] if p['k'] else REST
        a, b, c = tg - .25, tg + .02, tg + .23                # leave previous tray, on packet, over tray
        if t < a:
            return start, False, None
        if t <= tg:
            u = ease((t - a) / (tg - a))
            return start.lerp(item_top(p, t), u) + Z * .075 * math.sin(math.pi * u), False, None
        if t <= b:
            return item_top(p, t), True, p
        if t <= c:
            u = ease((t - b) / (c - b))
            return item_top(p, t).lerp(p['place'], u) + Z * .08 * math.sin(math.pi * u), True, p
        if p['k'] + 1 == len(PICKS) or t < grab_time(p['k'] + 1) - .25:
            return p['place'], False, None
    return PICKS[-1]['place'], False, None


def solve(tip):
    """Delta inverse kinematics: upper-arm angles below horizontal, and elbow and wrist points."""
    p = tip + Z * .055 - BASE                                # effector plate centre
    out = []
    for i in range(3):
        phi = math.radians(90 + 120 * i)
        rot = Matrix.Rotation(-phi, 3, 'Z')
        q = rot @ p
        a = q.x + RE - RB
        A, B, C = 2 * a * LU, -2 * q.z * LU, a * a + LU * LU + q.y * q.y + q.z * q.z - LL * LL
        h = math.hypot(A, B)
        base = math.atan2(B, A)
        d = math.acos(max(-1, min(1, C / h)))
        th = max((base + d, base - d), key=math.cos)
        back = rot.transposed()
        elbow = BASE + back @ V((RB + LU * math.cos(th), 0, -LU * math.sin(th)))
        wrist = BASE + p + back @ V((RE, 0, 0))
        out.append((th, elbow, wrist, back @ Y))
    return out


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def box(name, size, at, mat, bevel=.004, turn=0.0):
    o = geo.box(name, size, (0, 0, 0), mat, min(bevel, min(size) * .35))
    o.location, o.rotation_euler = at, (0, 0, turn)
    return o


def rod(name, length, radius, mat, seg=24):
    o = geo.lathe(name, (0, 0, 0), Z, [(radius * .6, 0), (radius, radius), (radius, length - radius), (radius * .6, length)], mat, seg, bevel=.001)
    o.rotation_mode = 'QUATERNION'
    return o


def aim_rod(o, a, b):
    o.location, o.rotation_quaternion = a, (b - a).to_track_quat('Z', 'Y')


def pillow(mat, band, name):
    """A flow-wrapped packet: pillow shape with crimped ends, origin on its base."""
    sx, sy, sz = PACK
    n, m = 48, 24
    verts, faces = [], []
    for side in (1, -1):
        base = len(verts)
        for j in range(m + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / m * 2 - 1
                end = max(0, (abs(u) - .82) / .18)
                swell = max(0, 1 - abs(v)**3) ** .5 * (1 - end**1.5)
                z = sz / 2 + side * (sz / 2 * swell + .0006) + .0009 * noise.noise(V((u * 5, v * 5, side * 3))) * swell
                crimp = .0008 * math.sin(v * 40) * end
                verts.append((u * sx / 2, v * sy / 2 * (1 - .06 * (1 - abs(u))**4), z + crimp))
        for j in range(m):
            for i in range(n):
                a = base + j * (n + 1) + i
                q = (a, a + 1, a + n + 2, a + n + 1)
                faces.append(q if side > 0 else q[::-1])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    me.materials.append(band)
    for f in me.polygons:
        f.use_smooth = True
        f.material_index = int(abs(sum(verts[v][0] for v in f.vertices) / 4 - .008) < .016)
    return me


class Plant:
    def __init__(self, m):
        self.m = m
        box('floor', (9, 7, .05), (0, 0, -.026), m['floor'], 0)
        box('wall', (9, .1, 3.4), (0, 2.6, 1.7), m['wall'], 0)
        for x in range(-7, 8):
            box('wall_joint', (.008, .004, 3.4), (x * .6, 2.548, 1.7), m['dark'], 0)
        box('belt', (3.2, .36, .012), (0, -.02, BELT - .006), m['belt'], .002)
        for i in range(-40, 41):
            box('belt_seam', (.0015, .358, .0004), (i * .04, -.02, BELT + .0001), m['belt_seam'], 0)
        self.seams = [o for o in bpy.data.objects if o.name.split('.')[0] == 'belt_seam']
        self.seam_x = [o.location.x for o in self.seams]
        for y in (-.215, .175):
            box('belt_side', (3.2, .02, .09), (0, y, BELT - .03), m['steel'], .004)
            geo.cyl('belt_rail', (-1.6, y, BELT + .03), (1.6, y, BELT + .03), .008, m['steel'], 20, .001)
            for i in range(-5, 6):
                geo.cyl('rail_post', (i * .3, y, BELT), (i * .3, y, BELT + .03), .005, m['steel'], 12, 0)
        for x in (-1.3, -.45, .45, 1.3):
            for y in (-.2, .16):
                box('leg', (.05, .05, .84), (x, y, .42), m['steel'], .008)
                geo.lathe('foot', (x, y, 0), Z, [(.045, 0), (.045, .012), (.015, .03)], m['dark'], 28, bevel=.001)
        geo.cyl('drum', (1.62, -.2, BELT - .06), (1.62, .16, BELT - .06), .06, m['steel'], 40, .004)
        box('gearmotor', (.16, .14, .13), (1.62, -.3, BELT - .06), m['blue'], .02)
        for x, mat in ((-.17, 'tray_red'), (.17, 'tray_blue')):
            box('tray', (.32, .17, .012), (x, TRAY_Y, TRAY_Z - .006), m[mat], .004)
            for s in (-1, 1):
                box('tray_wall', (.32, .008, .04), (x, TRAY_Y + s * .085, TRAY_Z + .012), m[mat], .003)
                box('tray_end', (.008, .17, .04), (x + s * .16, TRAY_Y, TRAY_Z + .012), m[mat], .003)
        box('tray_shelf', (.72, .22, .02), (0, TRAY_Y, TRAY_Z - .03), m['steel'], .005)
        for x in (-.34, .34):
            box('shelf_leg', (.03, .03, .85), (x, TRAY_Y + .08, .43), m['steel'], .005)
        # portal frame and guard
        for x in (-.72, .72):
            for y in (-.34, .55):
                box('frame_post', (.07, .07, 2.0), (x, y, 1.0), m['steel'], .012)
        for y in (-.34, .55):
            box('frame_top', (1.51, .07, .07), (0, y, 1.97), m['steel'], .012)
        for x in (-.72, -.24, .24, .72):
            box('frame_cross', (.06, .89, .06), (x, .105, 1.97), m['steel'], .01)
        for x in (-.72, .72):
            box('guard_pane', (.006, .82, .6), (x, .105, 1.45), m['pane'], .001)
        box('hmi', (.26, .05, .19), (.86, -.34, 1.35), m['dark'], .012)
        box('hmi_screen', (.22, .002, .15), (.86, -.3665, 1.35), m['screen'], 0)
        box('beacon_post', (.03, .03, .1), (.72, -.34, 2.05), m['dark'], .004)
        for i, c in enumerate(('lamp_green', 'lamp_amber', 'lamp_red')):
            geo.cyl('beacon', (.72, -.34, 2.1 + i * .045), (.72, -.34, 2.14 + i * .045), .028, m[c], 28, .003)
        box('vision_hood', (.24, .42, .14), (-.52, -.02, 1.36), m['white'], .02)
        box('vision_light', (.2, .36, .008), (-.52, -.02, 1.287), m['glow'], .001)
        geo.cyl('vision_arm', (-.52, .17, 1.4), (-.52, .52, 1.9), .018, m['steel'], 20, .003)
        # robot base
        geo.lathe('robot_base', (BASE.x, BASE.y, BASE.z + .02), Z, [(.17, 0), (.2, .02), (.2, .12), (.15, .17), (.06, .18)], m['white'], 64, bevel=.006)
        box('mount_plate', (.52, .5, .03), (0, BASE.y, 1.92), m['steel'], .008)
        for i in range(3):
            a = math.radians(30 + 120 * i)
            geo.cyl('stand_off', (.17 * math.cos(a), BASE.y + .17 * math.sin(a), BASE.z + .14), (.17 * math.cos(a), BASE.y + .17 * math.sin(a), 1.91), .018, m['steel'], 24, .003)
        for i in range(3):
            phi = math.radians(90 + 120 * i)
            d = V((math.cos(phi), math.sin(phi), 0))
            t_ = V((-d.y, d.x, 0))
            c = BASE + d * RB
            geo.cyl('motor', c - t_ * .09, c + t_ * .09, .055, m['white'], 40, .008)
            for s in (-1, 1):
                geo.cyl('motor_cap', c + t_ * s * .09, c + t_ * s * .105, .038, m['dark'], 32, .003)
        geo.text('KINETIC  DP3', (0, BASE.y - .201, BASE.z + .09), m['dark'], .035, (math.pi / 2, 0, 0))

    def at(self, t):
        for o, x in zip(self.seams, self.seam_x):
            o.location.x = (x + SPEED * t + 1.6) % 3.2 - 1.6


class Robot:
    def __init__(self, m):
        self.upper, self.rods, self.pins = [], [], []
        for i in range(3):
            self.upper.append(rod('upper_arm', LU, .022, m['carbon']))
            self.rods.append([rod('forearm', LL, .0075, m['carbon'], 20) for _ in range(2)])
            self.pins.append([rod('pin', .11, .009, m['steel'], 20) for _ in range(2)])
        self.head = geo.empty('effector', (0, 0, 0))
        parts = [geo.lathe('plate', (0, 0, 0), Z, [(.04, -.01), (.058, -.006), (.058, .008), (.03, .016)], m['alu'], 48, bevel=.002),
                 geo.cyl('neck', (0, 0, -.03), (0, 0, -.008), .012, m['steel'], 28, .002),
                 geo.lathe('cup', (0, 0, -.055), Z, [(.019, 0), (.0155, .004), (.012, .01), (.015, .016), (.01, .022), (.011, .027)], m['rubber'], 36, bevel=.0006),
                 geo.tube('air_line', [(0, 0, .016), (.02, .02, .08), (.05, .05, .2)], .005, m['blue_hose'], 10)]
        for o in parts:
            o.parent = self.head

    def at(self, tip):
        self.head.location = tip + Z * .055
        for i, (th, elbow, wrist, side) in enumerate(solve(tip)):
            phi = math.radians(90 + 120 * i)
            shoulder = BASE + V((math.cos(phi), math.sin(phi), 0)) * RB
            aim_rod(self.upper[i], shoulder, elbow)
            for r, s in zip(self.rods[i], (-1, 1)):
                aim_rod(r, elbow + side * s * .045, wrist + side * s * .045)
            for pin, p in zip(self.pins[i], (elbow, wrist)):
                aim_rod(pin, p - side * .055, p + side * .055)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(steel=M.metal('food_steel', (.5, .51, .52), .3, brushed=.5, grime=0), alu=M.metal('aluminium', (.6, .61, .62), .34),
                    white=M.paint('clean_white', (.72, .74, .74), .3, wear=.1, grime=.15), blue=M.paint('motor_blue', (.015, .07, .22), .4),
                    carbon=plain('carbon', (.018, .02, .023), .28), dark=plain('dark_trim', (.022, .025, .028), .4), rubber=plain('cup', (.03, .11, .35), .55),
                    blue_hose=plain('air_hose', (.01, .12, .45), .35), belt=plain('belt', (.62, .7, .72), .38), belt_seam=plain('seam', (.4, .48, .52), .45),
                    good=plain('film_silver', (.62, .6, .55), .24, metallic=.85), red=plain('film_red', (.55, .012, .008), .22, metallic=.5),
                    blue_film=plain('film_blue', (.008, .08, .5), .22, metallic=.5), band=plain('print_band', (.75, .72, .62), .35),
                    tray_red=plain('tray_red', (.3, .02, .015), .45), tray_blue=plain('tray_blue', (.015, .06, .26), .45),
                    pane=plain('guard', (.97, .99, .99), .0, transmission=1.0, alpha=.06), floor=plain('epoxy', (.16, .18, .19), .2),
                    wall=plain('wall', (.55, .58, .58), .6), screen=plain('screen', (.02, .1, .14), .08, emit=(.05, .3, .4), strength=1.2),
                    glow=plain('vision_glow', (1, 1, 1), .3, emit=(1, 1, 1), strength=4), lamp_green=plain('lg', (.02, .4, .08), .2, emit=(.05, 1, .2), strength=3),
                    lamp_amber=plain('la', (.4, .2, .01), .2), lamp_red=plain('lr', (.3, .02, .01), .2))
        self.mats = mats
        self.plant = Plant(mats)
        self.robot = Robot(mats)
        meshes = {'red': pillow(mats['red'], mats['band'], 'pack_red'), 'blue': pillow(mats['blue_film'], mats['band'], 'pack_blue'),
                  'good': pillow(mats['good'], mats['band'], 'pack_good')}
        self.picked = [link('packet', meshes[p['colour']]) for p in PICKS]
        self.good = []
        r = random.Random(8)
        placed = []
        for i in range(150):                                     # packets that stay: never within reach of a picked one
            x0, y = -3.6 + i * .031 + r.uniform(-.008, .008), r.uniform(-.16, .11)
            if any(math.hypot(x0 - (p['x'] - SPEED * grab_time(p['k'])), y - p['y']) < .105 for p in PICKS) or any(math.hypot(x0 - a, y - b) < .095 for a, b in placed):
                continue
            placed.append((x0, y))
            self.good.append((link('packet_good', meshes['good']), x0, y, r.uniform(-.5, .5)))
        for name, at, energy, size, target in (('key', (-.9, -1.1, 2.4), 45, .6, (0, 0, BELT)), ('fill', (1.2, -1.3, 1.7), 18, 1.0, (0, 0, BELT)),
                                               ('rim', (.6, .9, 2.3), 35, .5, (0, 0, 1.2)), ('top', (0, -.1, 1.93), 7, .5, (0, 0, BELT)),
                                               ('room', (0, -.5, 3.3), 110, 2.5, (0, .5, 0))):
            data = bpy.data.lights.new(name, 'AREA')
            data.energy, data.size, data.color = energy, size, (.92, .96, 1) if name == 'rim' else (1, .97, .93)
            o = link(name, data)
            o.location, o.rotation_euler = at, (V(target) - V(at)).to_track_quat('-Z', 'Y').to_euler()
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .01
        world = s.world = bpy.data.worlds.new('plant')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.4, .45, .5, 1), .5

    def at(self, t):
        self.plant.at(t)
        tip, holding, current = tool(t)
        self.robot.at(tip)
        for p, o in zip(PICKS, self.picked):
            tg = grab_time(p['k'])
            if t <= tg:
                o.location, turn = item_top(p, t) - Z * PACK[2], p['turn']
            elif holding and current is p:
                u = ease((t - tg - .02) / .21)
                o.location, turn = tip - Z * PACK[2], p['turn'] * (1 - u)       # squared up on the way to the tray
            else:
                o.location, turn = p['place'] - Z * PACK[2], 0.0
            o.rotation_euler = (0, 0, turn)
        for o, x0, y, turn in self.good:
            o.location, o.rotation_euler = (x0 + SPEED * t, y, BELT), (0, 0, turn)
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
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .012, True, 'OPENIMAGEDENOISE'
        c.sample_clamp_indirect = 5
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -.25))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def shots():
    """name: eye, target, lens, f-stop, time."""
    return {
        'cell': ((1.55, -2.0, 1.8), (.08, .05, 1.25), 40, None, 2.55),
        'robot': ((-.6, -1.05, 1.42), (0, .07, 1.26), 38, 5.6, 2.55),
        'pick': ((.22, -.52, 1.13), (-.04, -.01, BELT + .04), 55, 4.0, 2.55),
        'belt': ((-.5, -.72, 1.22), (.02, .06, BELT + .04), 45, 4.0, 3.3),
        'above': ((.05, -.5, 1.95), (0, .12, BELT), 35, 7, 5.6),
    }


def motion_frames():
    """6 s: a low pass along the belt that rises slightly as the trays fill."""
    n = int(DURATION * FPS)
    for f in range(n):
        s = f / (n - 1)
        s = s * s * (3 - 2 * s)
        eye = V((-.85, -.82, 1.24)).lerp(V((.5, -.98, 1.45)), s)
        look = V((-.04, .04, 1.07)).lerp(V((.01, .12, 1.03)), s)
        yield f, f / FPS, tuple(eye), tuple(look), 40


def qa(sc):
    """Pick accuracy on the moving belt, linkage closure, joint range and speed, acceleration and visibility."""
    hz = 480
    rod_err, angles, speeds, prev, pts = [], [], [0], None, []
    for i in range(int(DURATION * hz) + 1):
        t = i / hz
        tip = tool(t)[0]
        sol = solve(tip)
        for th, elbow, wrist, side in sol:
            rod_err.append(abs((wrist - elbow).length - LL))
        a = [math.degrees(s[0]) for s in sol]
        angles += a
        if prev:
            speeds.append(max(abs(x - y) * hz for x, y in zip(a, prev)))
        prev = a
        pts.append(tip)
    accel = max(((pts[i + 2] - pts[i + 1] * 2 + pts[i]).length * hz * hz for i in range(len(pts) - 2)), default=0)
    miss, relv = [], []
    for p in PICKS:
        tg = grab_time(p['k'])
        miss.append((tool(tg)[0] - item_top(p, tg)).length)
        relv.append(((tool(tg + .002)[0] - tool(tg - .002)[0]) / .004 - V((SPEED, 0, 0))).length)
    hidden = []
    for f, t, eye, look, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, look, lens)
        target = tool(t)[0] + Z * .002
        d = target - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), V(eye), d.normalized(), distance=d.length - .02)
        name = obj.name.split('.')[0] if ok else None
        if name and name not in ('packet', 'packet_good', 'cup', 'neck', 'forearm', 'plate'):
            hidden.append((f, name))
    return dict(seconds=DURATION, picks=len(PICKS), picks_per_minute=round(60 / CYCLE), belt_m_s=SPEED, pick_position_error_mm=round(max(miss) * 1000, 3),
                relative_speed_at_grab_mm_s=round(max(relv) * 1000, 1), forearm_length_error_mm=round(max(rod_err) * 1000, 4),
                upper_arm_deg=[round(min(angles), 1), round(max(angles), 1)], peak_joint_speed_deg_s=round(max(speeds)),
                assumed_joint_limit_deg_s=JOINT_LIMIT, within_joint_speed=max(speeds) <= JOINT_LIMIT, peak_tool_acceleration_m_s2=round(accel, 1), assumed_upper_arm_range_deg=[-45, 95], within_arm_range=-45 <= min(angles) and max(angles) <= 95,
                camera_frames_cup_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                method='scripted tool path with analytic delta kinematics; no vision, vacuum, payload dynamics or hygiene design assessed')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-delta.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        frames = list(motion_frames())
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, len(frames))
        for f, t, eye, look, lens in frames:
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, look, lens, 5.6)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 144) if full else (640, 360, 48)))
        for name, (eye, target, lens, fstop, t) in shots().items():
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
