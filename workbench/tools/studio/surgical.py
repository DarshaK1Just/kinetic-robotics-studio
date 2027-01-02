"""Eighth benchmark: a three-arm teleoperated surgical robot passes a ring between instruments on a training phantom.
Each instrument pivots about its port. Metres, z up, operator side -y.
  blender -b -P workbench/tools/studio/surgical.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import sys
import time
import bmesh
import bpy
from mathutils import Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 6.0
BOARD = 1.02                                          # top of the peg board above the floor
DOME = (.24, .18, .19)
SHAFT, SCOPE = .48, .44
RING_R, TUBE_R, PEG_R, PEG_H = .011, .0028, .0035, .028
L1, L2, LINK_R = .46, .42, .034


def dome_z(x, y):
    a, b, c = DOME
    return BOARD - .01 + c * math.sqrt(max(0, 1 - (x / a)**2 - (y / b)**2))


PORTS = {k: V((x, y, dome_z(x, y))) for k, (x, y) in dict(left=(-.15, .015), right=(.15, .015), scope=(0, .075)).items()}
SHOULDERS = dict(left=V((-.5, .42, 1.78)), right=V((.5, .42, 1.78)), scope=V((0, .62, 1.9)))
PEGS = [V((sx * x, y, BOARD)) for sx in (-1, 1) for x in (.03, .055) for y in (-.032, 0, .032)]
PEG_A, PEG_B = V((-.055, 0, BOARD)), V((.055, 0, BOARD))
SCOPE_TIP = V((0, .03, BOARD + .11))


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def keyed(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if t <= b:
            u = ease((t - a) / (b - a))
            return p.lerp(q, u) if isinstance(p, V) else p + (q - p) * u
    return keys[-1][1]


REST = V((PEG_A.x, 0, BOARD + TUBE_R))
UP_A = REST + Z * .045
MID = V((0, -.012, BOARD + .062))
UP_B = V((PEG_B.x, 0, BOARD + .048))
DOWN = V((PEG_B.x, 0, BOARD + TUBE_R))
GL, GR = V((-RING_R, 0, 0)), V((RING_R, 0, 0))            # where each instrument grips the ring


def ring_at(t):
    return keyed(t, [(1.0, REST), (1.7, UP_A), (2.55, MID), (3.3, MID), (4.4, UP_B), (5.2, DOWN)])


def tips(t):
    """Grasp points of the two instruments and their jaw openings in degrees."""
    left = keyed(t, [(0, REST + GL + V((-.012, 0, .05))), (.8, REST + GL), (1.0, REST + GL)]) if t < 1.0 else (
        ring_at(t) + GL if t <= 3.1 else keyed(t, [(3.1, MID + GL), (3.7, MID + GL + V((-.04, .004, .012)))]))
    right = keyed(t, [(0, V((.06, 0, BOARD + .07))), (1.7, V((.045, -.006, BOARD + .07))), (2.55, MID + GR)]) if t < 2.55 else (
        ring_at(t) + GR if t <= 5.4 else keyed(t, [(5.4, DOWN + GR), (6.0, DOWN + GR + V((.015, 0, .055)))]))
    jaw_l = keyed(t, [(.8, 28.0), (1.0, 7.0), (2.9, 7.0), (3.1, 28.0)])
    jaw_r = keyed(t, [(2.6, 28.0), (2.9, 7.0), (5.2, 7.0), (5.4, 28.0)])
    return dict(left=left, right=right, scope=SCOPE_TIP), dict(left=jaw_l, right=jaw_r)


def arm_pose(name, tip):
    """Carriage position on the line through the port, and the two-link arm that holds it."""
    port = PORTS[name]
    back = (port - tip).normalized()                       # from the tip out through the port
    length = SCOPE if name == 'scope' else SHAFT
    wrist = tip + back * (length + .07) + Y * .06
    s = SHOULDERS[name]
    d = wrist - s
    r = d.length
    u = d / r
    a = (L1 * L1 - L2 * L2 + r * r) / (2 * r)
    h = math.sqrt(max(0, L1 * L1 - a * a))
    pole = V((math.copysign(1, s.x) if s.x else 0, .35, .8))
    pole = (pole - u * pole.dot(u)).normalized()
    return back, length, s, s + u * a + pole * h, wrist, r / (L1 + L2)


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def box(name, size, at, mat, bevel=.004, parent=None):
    o = geo.box(name, size, at, mat, min(bevel, min(size) * .3))
    if parent:
        o.parent = parent
    return o


def cloth(name, sx, sy, at, fall, mat, seed=0):
    """A draped sheet: flat over the top, folding down past the edges sx, sy (half sizes)."""
    n, m = 140, 110
    wx, wy = sx + fall, sy + fall
    verts, faces = [], []
    for j in range(m + 1):
        for i in range(n + 1):
            x, y = -wx + 2 * wx * i / n, -wy + 2 * wy * j / m
            ox, oy = max(0, abs(x) - sx), max(0, abs(y) - sy)
            drop = max(ox, oy)
            fold = .022 * math.sin((x if oy > ox else y) * 38 + 2 * noise.noise(V((x * 4, y * 4, seed)))) * min(1, drop / .1)
            px = math.copysign(min(abs(x), sx + .012 + .12 * ox), x) + (fold if ox >= oy else 0) * math.copysign(1, x)
            py = math.copysign(min(abs(y), sy + .012 + .12 * oy), y) + (fold if oy > ox else 0) * math.copysign(1, y)
            wrinkle = .004 * noise.noise(V((x * 14, y * 14, seed + 3)))
            verts.append((at[0] + px, at[1] + py, at[2] - drop + wrinkle))
    for j in range(m):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return link(name, me)


class Theatre:
    def __init__(self, m):
        box('floor', (10, 8, .05), (0, 0, -.026), m['floor'], 0)
        box('wall', (10, .1, 3.4), (0, 2.6, 1.7), m['wall'], 0)
        for x in (-3.6, 3.6):
            box('wall_side', (.1, 8, 3.4), (x, 0, 1.7), m['wall'], 0)
        for i in range(-12, 13):
            box('tile_v', (.005, .004, 3.4), (i * .3, 2.548, 1.7), m['grout'], 0)
        for j in range(1, 11):
            box('tile_h', (7.2, .004, .005), (0, 2.548, j * .3), m['grout'], 0)
        box('table_column', (.28, .34, .72), (0, .04, .36), m['steel'], .03)
        box('table_foot', (.62, .9, .06), (0, .04, .03), m['dark'], .02)
        box('table_top', (1.5, .58, .07), (0, .02, BOARD - .1), m['dark'], .02)
        cloth('drape', .77, .31, (0, .02, BOARD - .055), .52, m['drape'])
        for x, y, z, tilt in ((-.75, .35, 2.25, .45), (.8, .2, 2.4, -.5)):       # operating lights
            geo.lathe('lamp_head', (x, y, z), Z, [(.001, .09), (.2, .075), (.29, .02), (.29, 0), (.27, -.004)], m['white'], 64, bevel=.003)
            geo.lathe('lamp_lens', (x, y, z - .006), Z, [(.001, 0), (.26, 0)], m['glow'], 64, cap=False)
            geo.tube('lamp_arm', [(x, y, z + .09), (x, y + .1, z + .34), (x * 1.3, y + .5, z + .5), (x * 1.3, y + .9, 3.4)], .028, m['white'], 16)
        box('monitor', (.62, .04, .37), (-1.25, .75, 1.55), m['dark'], .012)
        box('screen', (.58, .002, .33), (-1.25, .7285, 1.55), m['screen'], 0)
        geo.cyl('monitor_post', (-1.25, .77, 0), (-1.25, .77, 1.38), .025, m['steel'], 20, .002)
        box('trolley', (.6, .4, .02), (1.2, -.05, .88), m['steel'], .004)
        cloth('trolley_drape', .3, .2, (1.2, -.05, .896), .24, m['drape'], 7)
        for x in (.94, 1.46):
            for y in (-.22, .12):
                geo.cyl('trolley_leg', (x, y, 0), (x, y, .88), .012, m['steel'], 16, .001)
        for i in range(9):
            geo.cyl('spare', (1.02 + i * .045, -.18, .905), (1.02 + i * .045, .06, .905), .005, m['steel'], 14, .001)
        box('anaesthesia', (.55, .5, 1.05), (1.55, 1.5, .55), m['white'], .03)
        box('anaesthesia_screen', (.34, .01, .24), (1.55, 1.245, 1.3), m['screen'], .002)
        box('cart_column', (.2, .2, 1.9), (0, .9, .95), m['white'], .05)
        box('cart_base', (.8, .7, .16), (0, .95, .08), m['white'], .06)
        box('boom', (1.15, .16, .14), (0, .6, 1.93), m['white'], .05)
        box('boom_neck', (.18, .4, .12), (0, .75, 1.93), m['white'], .04)
        geo.text('KINETIC  SG3', (0, .7985, 1.4), m['dark'], .05, (math.pi / 2, 0, 0))


class Phantom:
    def __init__(self, m):
        a, b, c = DOME
        bm_verts, faces = [], []
        nu, nv = 120, 48
        for j in range(nv + 1):
            el = (j / nv) * math.pi / 2
            for i in range(nu + 1):
                az = i / nu * math.tau
                bm_verts.append((a * math.cos(el) * math.cos(az), b * math.cos(el) * math.sin(az), BOARD - .01 + c * math.sin(el)))
        for j in range(nv):
            for i in range(nu):
                q = (j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)
                mid = sum((V(bm_verts[k]) for k in q), V()) / 4
                if not (mid.y < -.015 and mid.z > BOARD + .012):          # cut away toward the viewer
                    faces.append(q)
        me = bpy.data.meshes.new('phantom')
        me.from_pydata(bm_verts, [], faces)
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(m['skin'])
        o = link('phantom', me)
        mod = o.modifiers.new('thick', 'SOLIDIFY')
        mod.thickness, mod.offset = .006, -1
        box('tray', (.2, .14, .012), (0, 0, BOARD - .006), m['board'], .004)
        box('tray_base', (.24, .18, .02), (0, 0, BOARD - .022), m['dark'], .006)
        for p in PEGS:
            geo.lathe('peg', p, Z, [(.007, 0), (PEG_R, .004), (PEG_R, PEG_H - .003), (.0001, PEG_H)], m['peg'], 28, bevel=.0005)
        for k, port in PORTS.items():
            axis = ((SCOPE_TIP if k == 'scope' else V((port.x * .2, 0, BOARD + .04))) - port).normalized()
            geo.lathe('trocar', port - axis * .03, axis, [(.019, -.012), (.019, .004), (.009, .012), (.0085, .07), (.0068, .07), (.0068, -.012)], m['trocar'], 36, cap=False, bevel=.0008)
        spare = [(-.03, -.032, 'ring_blue'), (-.055, .032, 'ring_red'), (.03, .032, 'ring_blue')]
        for x, y, mat in spare:
            self.ring(m[mat], 'spare_ring').location = (x, y, BOARD + TUBE_R)

    @staticmethod
    def ring(mat, name):
        pts = [(RING_R * math.cos(a), RING_R * math.sin(a), 0) for a in (i * math.tau / 48 for i in range(48))]
        verts, faces = [], []
        n = 16
        for i, p in enumerate(pts):
            out = V(p).normalized()
            verts += [V(p) + (out * math.cos(b) + Z * math.sin(b)) * TUBE_R for b in (k * math.tau / n for k in range(n))]
        for i in range(48):
            for k in range(n):
                j = (i + 1) % 48
                faces.append((i * n + k, j * n + k, j * n + (k + 1) % n, i * n + (k + 1) % n))
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        return link(name, me)


def along(name, length, radius, mat, seg=32):
    """A rod from the origin along +Z, for parts that are aimed each frame."""
    o = geo.lathe(name, (0, 0, 0), Z, [(radius * .7, 0), (radius, radius * .4), (radius, length - radius * .4), (radius * .7, length)], mat, seg, bevel=.002)
    o.rotation_mode = 'QUATERNION'
    return o


class Arm:
    def __init__(self, name, m):
        self.name = name
        length = SCOPE if name == 'scope' else SHAFT
        s = SHOULDERS[name]
        self.upper = along('upper', L1, LINK_R, m['white'])
        self.fore = along('fore', L2, LINK_R * .85, m['white'])
        self.joints = [geo.cyl('joint', (-.055, 0, 0), (.055, 0, 0), r, m['grey'], 40, .008) for r in (.05, .044, .036)]
        self.bracket = along('bracket', 1.0, .018, m['grey'], 24)
        for o in (self.upper, self.fore, self.bracket, *self.joints):
            o['machine'] = True
        geo.cyl('stem', (s.x, s.y, 1.92), (s.x, s.y, s.z), .035, m['white'], 28, .006)
        geo.cyl('boom_joint', (s.x, s.y, 1.88), (s.x, s.y, 1.98), .058, m['grey'], 40, .01)
        box('boom_reach', (abs(s.x) + .06, .09, .08), (s.x / 2, (s.y + .6) / 2, 1.94), m['white'], .03)
        self.tool = geo.empty('tool_' + name, (0, 0, 0))
        self.tool.rotation_mode = 'QUATERNION'
        def k(o, parent=None):
            o.parent = parent or self.tool
            o['machine'] = True
            return o
        r = .006 if name == 'scope' else .004
        start = 0 if name == 'scope' else .02
        k(geo.cyl('shaft', (0, 0, start), (0, 0, length), r, m['carbon'], 24, .0005))
        k(box('drive', (.056, .046, .13), (0, 0, length + .065), m['white'], .014))
        k(box('drive_cap', (.058, .048, .02), (0, 0, length + .14), m['grey'], .006))
        k(box('rail', (.022, .014, .2), (0, .028, length + .03), m['grey'], .003))
        k(box('band', (.058, .048, .012), (0, 0, length + .02), m['orange'], .002))
        self.jaws = []
        if name == 'scope':
            k(geo.cyl('lens_ring', (0, 0, -.002), (0, 0, .012), .0068, m['steel'], 32, .0008))
        else:
            k(geo.cyl('wrist', (0, 0, .012), (0, 0, .024), .0046, m['steel'], 20, .0008))
            for side in (-1, 1):
                pivot = geo.empty('jaw_pivot', (0, 0, .013))
                pivot.parent = self.tool
                j = box('jaw', (.0022, .0036, .02), (side * .0013, 0, -.0085), m['steel'], .0005, pivot)
                j['machine'] = True
                self.jaws.append((pivot, side))

    def at(self, tip, jaw):
        back, length, s, elbow, wrist, _ = arm_pose(self.name, tip)
        for o, a, b in ((self.upper, s, elbow), (self.fore, elbow, wrist)):
            o.location, o.rotation_quaternion = a, (b - a).to_track_quat('Z', 'Y')
        for o, p in zip(self.joints, (s, elbow, wrist)):
            o.location = p
        self.tool.location, self.tool.rotation_quaternion = tip, back.to_track_quat('Z', 'Y')
        drive = tip + back * (length + .05)
        self.bracket.location, self.bracket.rotation_quaternion = drive, (wrist - drive).to_track_quat('Z', 'Y')
        self.bracket.scale = (1, 1, (wrist - drive).length)
        for pivot, side in self.jaws:
            pivot.rotation_euler = (0, -side * math.radians(jaw / 2), 0)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(white=M.paint('medical_white', (.68, .7, .71), .28, wear=.04, grime=.08), grey=M.paint('medical_grey', (.17, .19, .21), .34, wear=.1, grime=.2),
                    orange=plain('accent', (.75, .17, .008), .35), dark=plain('dark_trim', (.022, .025, .028), .4), carbon=plain('shaft', (.015, .016, .018), .28),
                    steel=plain('surgical_steel', (.5, .51, .52), .24, metallic=1.0), skin=plain('phantom_silicone', (.48, .22, .17), .42),
                    board=plain('peg_board', (.05, .09, .1), .5), peg=plain('peg_white', (.7, .72, .68), .35), trocar=plain('trocar', (.55, .6, .62), .18, transmission=.6),
                    ring_orange=plain('ring_orange', (.9, .2, .005), .35), ring_blue=plain('ring_blue', (.01, .16, .6), .35), ring_red=plain('ring_red', (.5, .01, .015), .35),
                    drape=plain('drape', (.012, .13, .2), .85), floor=plain('theatre_floor', (.12, .16, .18), .18), wall=plain('theatre_tile', (.3, .42, .42), .35),
                    grout=plain('grout', (.12, .17, .17), .7), glow=plain('lamp_glow', (1, 1, 1), .3, emit=(1, .97, .93), strength=14),
                    screen=plain('screen', (.01, .04, .06), .08, emit=(.03, .17, .24), strength=1.0))
        self.mats = mats
        Theatre(mats)
        Phantom(mats)
        self.arms = {k: Arm(k, mats) for k in PORTS}
        self.ring = Phantom.ring(mats['ring_orange'], 'ring')
        self.lamps = []
        for name, at, energy, size, target in (('key', (-.6, -.45, 1.9), 14, .35, (0, 0, BOARD)), ('fill', (.75, -.9, 1.5), 9, .7, (0, 0, BOARD)),
                                               ('rim', (.6, .7, 1.75), 12, .3, (0, 0, BOARD + .2)), ('room', (0, -.4, 3.2), 60, 2.2, (0, .3, 0)),
                                               ('back', (-1.6, 1.4, 2.8), 30, 1.0, (0, 2.4, 1.0)), ('cavity', (0, -.1, BOARD + .14), .35, .06, (0, 0, BOARD))):
            data = bpy.data.lights.new(name, 'AREA')
            data.energy, data.size, data.color = energy, size, (.9, .96, 1) if name in ('rim', 'back') else (1, .97, .94)
            o = link(name, data)
            o.location, o.rotation_euler = at, (V(target) - V(at)).to_track_quat('-Z', 'Y').to_euler()
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .005
        world = s.world = bpy.data.worlds.new('theatre')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.2, .27, .3, 1), .4

    def at(self, t):
        points, jaws = tips(t)
        for k, arm in self.arms.items():
            arm.at(points[k], jaws.get(k, 0))
        self.ring.location = ring_at(t)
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
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -.2))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def shots():
    """name: eye, target, lens, f-stop, time."""
    scope_dir = (V((0, -.004, BOARD + .02)) - SCOPE_TIP).normalized()
    return {
        'theatre': ((1.25, -2.15, 1.95), (0, .25, 1.25), 38, None, 2.75),
        'arms': ((-.62, -.92, 1.62), (.02, .12, 1.28), 38, 5.6, 2.75),
        'handover': ((.1, -.36, BOARD + .17), (0, -.005, BOARD + .045), 55, 5.6, 2.8),
        'ports': ((-.52, -.5, BOARD + .36), (-.07, .02, BOARD + .13), 45, 5.6, 1.5),
        'endoscope': (tuple(SCOPE_TIP + scope_dir * .004), (0, -.004, BOARD + .02), 20, None, 2.8),
    }


def motion_frames():
    """6 s: one ring transfer, the camera easing in on the handover and out again."""
    n = int(DURATION * FPS)
    for f in range(n):
        t = f / FPS
        s = math.sin(math.pi * f / (n - 1))
        drift = f / (n - 1)
        eye = V((-.2, -.58, BOARD + .3)).lerp(V((.05, -.34, BOARD + .18)), s) + X * .14 * drift
        look = V((0, 0, BOARD + .075)).lerp(V((0, -.005, BOARD + .045)), s)
        yield f, t, tuple(eye), tuple(look), 42 + 10 * s


def seg_distance(p1, q1, p2, q2):
    """Closest approach of two segments, sampled finely enough for millimetre reporting."""
    n = 60
    a = [p1.lerp(q1, i / n) for i in range(n + 1)]
    b = [p2.lerp(q2, i / n) for i in range(n + 1)]
    return min((x - y).length for x in a for y in b)


def qa(sc):
    """Port pivot error, clearances between arms and shafts, ring on peg, ring versus pegs and arm reach."""
    port_err, arm_gap, shaft_gap, ring_peg, tip_floor, reach = [], [], [], [], [], []
    for i in range(int(DURATION * 24) + 1):
        t = i / 24
        sc.at(t)
        points, _ = tips(t)
        poses = {k: arm_pose(k, points[k]) for k in PORTS}
        for k, arm in sc.arms.items():
            mw = arm.tool.matrix_world
            a, b = mw @ V((0, 0, 0)), mw @ V((0, 0, .4))
            u = (b - a).normalized()
            port_err.append(((PORTS[k] - a) - u * (PORTS[k] - a).dot(u)).length)
            reach.append(poses[k][5])
            if k != 'scope':
                tip_floor.append(points[k].z - BOARD)
        for x, y in (('left', 'right'), ('left', 'scope'), ('right', 'scope')):
            px, py = poses[x], poses[y]
            arm_gap.append(min(seg_distance(a, b, c, d) for a, b in ((px[2], px[3]), (px[3], px[4])) for c, d in ((py[2], py[3]), (py[3], py[4]))) - 2 * LINK_R)
            if i % 4 == 0:
                shaft_gap.append(seg_distance(points[x] + px[0] * .03, points[x] + px[0] * .3, points[y] + py[0] * .03, points[y] + py[0] * .3) - .01)
        ring = ring_at(t)
        for peg in PEGS:
            d = math.hypot(ring.x - peg.x, ring.y - peg.y)
            if ring.z - TUBE_R < BOARD + PEG_H and d < RING_R + TUBE_R + PEG_R:
                ring_peg.append(RING_R - TUBE_R - PEG_R - d)
    blocked = []
    for f, t, eye, look, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, look, lens)
        target = ring_at(t) + V((0, -RING_R, 0))
        d = target - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), V(eye), d.normalized(), distance=d.length - .006)
        if ok and obj.name.split('.')[0] not in ('ring', 'peg', 'jaw'):
            blocked.append((f, obj.name.split('.')[0]))
    return dict(seconds=DURATION, port_pivot_error_mm=round(max(port_err) * 1000, 3), closest_arm_links_mm=round(min(arm_gap) * 1000, 1),
                closest_shafts_mm=round(min(shaft_gap) * 1000, 1), ring_on_peg_radial_margin_mm=round(min(ring_peg) * 1000, 2),
                lowest_instrument_tip_above_board_mm=round(min(tip_floor) * 1000, 1), arm_reach_fraction=round(max(reach), 3),
                camera_frames_ring_hidden=len(blocked), hidden_by=sorted({n for _, n in blocked}),
                method='scripted instrument paths; no tissue, grip force, cable drive, control software or teleoperation modelled; training phantom, not a patient')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-surgical.json', 'w'), indent=1)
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
