"""Fourth benchmark: a work-class-style inspection ROV takes a cathodic-protection reading on a fouled subsea pipeline.
The pipe lies along x on the seabed; the vehicle faces +y. Metres.
  blender -b -P workbench/tools/studio/rov.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bpy
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 5.0
PIPE_R, PIPE_Z, ANODE_R = .33, .27, .372           # pipe part buried; anode bracelet proud of it
HOLD = V((0.0, -1.4, 1.06))                        # where the vehicle hovers, arm well inside its limits
SHOULDER = V((.24, .46, -.2))                      # manipulator base in the vehicle frame
L1, L2, TOOL = .38, .36, .22
CONTACT = V((.22, 0, 0))                           # x of the reading; y, z filled from the anode surface
_a = math.radians(128)                             # near upper side of the anode, facing the vehicle
CONTACT.y, CONTACT.z = ANODE_R * math.cos(_a), PIPE_Z + ANODE_R * math.sin(_a)
NORMAL = V((0, math.cos(_a), math.sin(_a)))
LIMITS = dict(yaw=(-75, 75), shoulder=(-80, 75), elbow=(-150, -5), wrist=(-120, 120))
R = random.Random(17)


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def vehicle(t):
    """Station keeping: small heave, sway and attitude drift that the arm has to take out."""
    p = HOLD + V((.012 * math.sin(t * .9), .008 * math.sin(t * .63 + 1), .014 * math.sin(t * 1.17 + 2)))
    roll, pitch, yaw = (math.radians(a) for a in (.8 * math.sin(t * .8), 1.0 * math.sin(t * 1.05 + .5), .9 * math.sin(t * .55 + 2)))
    return Matrix.Translation(p) @ (Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y'))


def probe_target(t):
    """Ready pose, then a straight approach along the surface normal, contact by 3.2 s."""
    return CONTACT + NORMAL * (.24 * (1 - ease((t - .4) / 2.8)))


def solve(t):
    """Analytic arm IK in the moving vehicle frame. Returns degrees and the reach used."""
    inv = vehicle(t).inverted()
    tip = inv @ probe_target(t)
    axis = (inv.to_quaternion() @ -NORMAL).normalized()              # the probe meets the surface square on
    rel = tip - SHOULDER
    yaw = math.atan2(-rel.x, rel.y)
    r = math.hypot(rel.x, rel.y)
    pitch_tool = math.atan2(axis.z, math.hypot(axis.x, axis.y))
    wr, wz = r - TOOL * math.cos(pitch_tool), rel.z - TOOL * math.sin(pitch_tool)
    d = math.hypot(wr, wz)
    c = (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    elbow = -math.acos(max(-1, min(1, c)))
    shoulder = math.atan2(wz, wr) - math.atan2(L2 * math.sin(elbow), L1 + L2 * math.cos(elbow))
    q = dict(yaw=yaw, shoulder=shoulder, elbow=elbow, wrist=pitch_tool - shoulder - elbow)
    return {k: math.degrees(v) for k, v in q.items()}, d / (L1 + L2)


def arm_points(q):
    yaw, s, e, w = (math.radians(q[k]) for k in ('yaw', 'shoulder', 'elbow', 'wrist'))
    fwd = V((-math.sin(yaw), math.cos(yaw), 0))
    step = lambda length, a: (fwd * math.cos(a) + Z * math.sin(a)) * length
    p1 = SHOULDER + step(L1, s)
    p2 = p1 + step(L2, s + e)
    return SHOULDER, p1, p2, p2 + step(TOOL, s + e + w)


def growth(name, colour, pale, rough=.85, scale=.12):
    m, N, L, P = M._new(name, scale)
    L.new(M._mix(N, L, colour, pale, M._ramp(N, L, M._noise(N, L, 2.2, 6), .38, .66)), P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = rough
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = .8, .012
    L.new(M._noise(N, L, 9, 8), bump.inputs['Height'])
    L.new(bump.outputs[0], P.inputs['Normal'])
    return m


def pipe_radius(x, a):
    r = ANODE_R if abs(x - .2) < .32 or abs(x + 5.9) < .32 or abs(x - 6.3) < .32 else PIPE_R
    return r + .004 * noise.noise(V((x * 9, a * 3, 1))) + .011 * max(0, noise.noise(V((x * 2.6, a * 1.4, 4))))


def seabed(x, y):
    ripple = .025 * math.sin(y * 11 + x * 2.2 + 2.5 * noise.noise(V((x * .7, y * .7, 2))))
    return -.02 + .11 * noise.noise(V((x * .35, y * .35, 0))) + ripple + .05 * math.exp(-((abs(y) - .34) / .18)**2)


def grid(name, xs, ys, fn, mat):
    n = len(xs)
    verts = [fn(x, y) for y in ys for x in xs]
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for li, loop in enumerate(me.loops):
        co = verts[loop.vertex_index]
        uv.data[li].uv = (co[0], co[1])
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def scatter(source, count, place):
    for _ in range(count):
        o = source.copy()
        bpy.context.scene.collection.objects.link(o)
        place(o)


def world_scene(mats):
    spread = lambda n, half, p: [math.copysign(abs(i / (n - 1) * 2 - 1)**p * half, i / (n - 1) * 2 - 1) for i in range(n)]
    grid('seabed', spread(420, 30, 2), spread(420, 30, 2), lambda x, y: (x, y, seabed(x, y)), mats['sand'])

    # Pipeline with weld beads, anode bracelets and their straps.
    xs, around = [i * .02 - 12 for i in range(1201)], 72
    verts = []
    for x in xs:
        for k in range(around):
            a = k * math.tau / around
            r = pipe_radius(x, a) + (.012 if min(abs((x - 2.4) % 6.1), 6.1 - abs((x - 2.4) % 6.1)) < .04 else 0)
            verts.append((x, r * math.cos(a), PIPE_Z + r * math.sin(a)))
    faces = [(i * around + k, (i + 1) * around + k, (i + 1) * around + (k + 1) % around, i * around + (k + 1) % around)
             for i in range(len(xs) - 1) for k in range(around)]
    me = bpy.data.meshes.new('pipe')
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        p.use_smooth = True
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x, math.atan2(co.z - PIPE_Z, co.y) * PIPE_R)
    me.materials.append(mats['coating'])
    me.materials.append(mats['anode'])
    for p in me.polygons:
        x = me.vertices[p.vertices[0]].co.x
        p.material_index = int(any(abs(x - c) < .31 for c in (.2, -5.9, 6.3)))
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('pipe', me))

    barnacle = geo.lathe('barnacle', (0, 0, 0), Z, [(.011, 0), (.009, .006), (.005, .011), (.0032, .009), (.001, .005)], mats['shell'], 10)
    verts, faces = [], []
    for i in range(26):                                             # one clump of hydroid / weed filaments
        a, lean, h = R.uniform(0, math.tau), R.uniform(.1, .7), R.uniform(.03, .095)
        base = V((R.uniform(-.012, .012), R.uniform(-.012, .012), 0))
        d = V((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        side = d.orthogonal().normalized() * .0016
        prev = len(verts)
        for s in range(5):
            f = s / 4
            p = base + d * h * f + V((math.sin(f * 3 + i) * .01 * f, math.cos(f * 2 + i) * .01 * f, 0))
            verts += [p - side * (1 - f * .8), p + side * (1 - f * .8)]
        faces += [(prev + 2 * s, prev + 2 * s + 1, prev + 2 * s + 3, prev + 2 * s + 2) for s in range(4)]
    clumps = []
    for name, mat in (('tuft_red', 'algae_red'), ('tuft_green', 'algae_green'), ('tuft_pale', 'hydroid')):
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.materials.append(mats[mat])
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        clumps.append(o)
    sponge = geo.lathe('sponge', (0, 0, 0), Z, [(.018, 0), (.034, .02), (.03, .045), (.014, .052), (.008, .03)], mats['sponge'], 12)

    def on_pipe(low, high, sink=0.0, span=7.0):
        def place(o):
            while True:
                x = R.gauss(0, span / 3)
                a = R.uniform(0, math.pi)
                patch = noise.noise(V((x * 1.7, a * 1.3, 9)))
                if patch > .02 and math.hypot(x - CONTACT.x, (a - _a) * PIPE_R) > .16:
                    break
            r = pipe_radius(x, a) - sink
            n = V((0, math.cos(a), math.sin(a)))
            o.location = V((x, 0, PIPE_Z)) + n * r
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = n.to_track_quat('Z', 'Y') @ Matrix.Rotation(R.uniform(0, 6), 4, 'Z').to_quaternion()
            o.scale = (R.uniform(low, high),) * 3
        return place
    scatter(barnacle, 9000, on_pipe(.35, 1.5, .002))
    for c in clumps:
        scatter(c, 520, on_pipe(.4, 1.5, .004))
    scatter(sponge, 240, on_pipe(.35, 1.2, .008))
    for o in (barnacle, sponge, *clumps):               # prototypes sit at the origin; only the copies stay
        bpy.data.objects.remove(o)

    rocks = []
    for k in range(6):
        o = geo.lathe(f'rock{k}', (0, 0, 0), Z, [(.001, -.55), (.75, -.3), (1, .08), (.68, .5), (.001, .66)], mats['rock'], 14)
        for v in o.data.vertices:
            v.co *= 1 + .55 * noise.noise(v.co * 2.2 + V((k, 5, 0)))
        rocks.append(o)
    for i in range(1700):
        x, y = R.gauss(0, 4), R.gauss(.4, 3)
        if abs(y) < .42:
            continue
        r = .012 + .16 * R.random()**5 + (.35 if i % 160 == 0 and abs(y) > 2 else 0)
        o = R.choice(rocks).copy()
        bpy.context.scene.collection.objects.link(o)
        o.location, o.scale = (x, y, seabed(x, y) + r * .12), (r, r * R.uniform(.7, 1.3), r * R.uniform(.55, 1.15))
        o.rotation_euler = (R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 6))
    for o in rocks:
        bpy.data.objects.remove(o)


class ROV:
    def __init__(self, mats):
        self.m = mats
        self.root = geo.empty('rov', (0, 0, 0))
        self.props = []
        self._hull(mats)
        self._arm(mats)
        self.tether = geo.obj('tether', __import__('bmesh').new(), mats['tether'], True)

    def keep(self, o, parent=None):
        geo.keep(o, parent or self.root)
        o['machine'] = True
        return o

    def _hull(self, m):
        k = self.keep
        for x in (-.4, .4):                                          # polymer side frames
            for size, at in (((.035, .98, .06), (x, 0, -.34)), ((.035, .86, .06), (x, 0, .14)), ((.035, .06, .5), (x, -.4, -.1)),
                             ((.035, .06, .5), (x, .4, -.1)), ((.035, .06, .5), (x, .02, -.1))):
                k(geo.box('frame', size, at, m['frame'], .012))
            k(geo.cyl('skid', (x, -.52, -.39), (x, .52, -.39), .028, m['frame'], 20, .006))
            for y in (-.4, .02, .4):
                for z in (-.34, .14):
                    geo.bolt((x + math.copysign(.019, x), y, z), X * math.copysign(1, x), m['steel'], .009, parent=None).parent = self.root
        for y in (-.4, .4):
            for z in (-.34, .14):
                k(geo.cyl('rail', (-.4, y, z), (.4, y, z), .016, m['steel'], 16, .002))
        k(geo.box('float', (.86, .92, .2), (0, -.01, .28), m['foam'], .055))        # syntactic foam
        for x in (-.2, .2):
            k(geo.box('float_slot', (.012, .7, .006), (x, -.01, .381), m['frame'], .001))
            k(geo.lathe('lift_eye', (x, -.01, .38), Z, [(.03, 0), (.028, .03), (.014, .03), (.014, 0)], m['steel'], 24, bevel=.002))
        k(geo.text('KINETIC  SR4', (-.432, -.02, .28), m['frame'], .08, (math.pi / 2, 0, -math.pi / 2)))
        k(geo.text('KINETIC  SR4', (0, -.472, .28), m['frame'], .08, (math.pi / 2, 0, 0)))
        for z, r in ((-.06, .1), (-.24, .075)):                      # pressure housings
            k(geo.cyl('housing', (-.28, -.08, z), (.2, -.08, z), r, m['anodised'], 40, .012))
            for x in (-.3, .22):
                k(geo.cyl('end_cap', (x - .022, -.08, z), (x + .022, -.08, z), r + .012, m['steel'], 40, .004))
                geo.bolt_circle(V((x + math.copysign(.023, x), -.08, z)), X * math.copysign(1, x), r - .012, 8, m['frame'], .006, parent=self.root)
        k(geo.cyl('camera_body', (0, .28, -.02), (0, .45, -.02), .068, m['anodised'], 32, .006))
        k(geo.cyl('dome_ring', (0, .45, -.02), (0, .47, -.02), .082, m['steel'], 40, .003))
        k(geo.lathe('dome', (0, .47, -.02), Y, [(.07, 0), (.064, .03), (.046, .053), (.022, .066), (.001, .07)], m['glass'], 40, cap=False))
        k(geo.cyl('lens', (0, .45, -.02), (0, .485, -.02), .03, m['frame'], 24, .004))
        self.lamps = []
        for x, z in ((-.33, .14), (.33, .14), (-.33, -.3), (.35, -.34)):
            k(geo.cyl('lamp_can', (x, .38, z), (x, .49, z), .048, m['anodised'], 28, .008))
            k(geo.cyl('lamp_face', (x, .49, z), (x, .496, z), .036, m['lamp'], 28, 0))
            for i in range(6):
                k(geo.box('lamp_fin', (.108, .006, .012), (x, .395 + i * .012, z), m['frame'], .001))
            light = bpy.data.lights.new('lamp', 'SPOT')
            light.energy, light.spot_size, light.spot_blend = 30, math.radians(82), .6
            light.color, light.shadow_soft_size = (1, .95, .86), .03
            o = bpy.data.objects.new('lamp', light)
            bpy.context.scene.collection.objects.link(o)
            o.location = (x, .53, z)
            o.rotation_euler = (math.radians(70), 0, math.copysign(math.radians(6), x))
            o.parent = self.root
        spots = [((x * .43, y * .43, -.12), Matrix.Rotation(math.radians(45 * x * y), 3, 'Z') @ Y) for x in (-1, 1) for y in (-1, 1)]
        spots += [((x * .25, y * .27, .09), Z) for x in (-1, 1) for y in (-1, 1)]
        for at, axis in spots:
            at = V(at)
            axis = V(axis)
            k(geo.lathe('nozzle', at - axis * .045, axis, [(.086, 0), (.1, .012), (.096, .08), (.082, .09), (.078, .08), (.078, .01)], m['frame'], 40, cap=False, bevel=.002))
            k(geo.cyl('thruster_motor', at - axis * .05, at + axis * .02, .03, m['anodised'], 24, .005))
            for a in range(3):
                side = axis.orthogonal().normalized()
                side.rotate(Matrix.Rotation(a * math.tau / 3, 3, axis))
                k(geo.cyl('strut', at - axis * .035, at - axis * .035 + side * .086, .007, m['steel'], 10, 0))
            hub = geo.empty('prop_hub', at + axis * .035, self.root)
            hub.rotation_mode = 'QUATERNION'
            hub.rotation_quaternion = axis.to_track_quat('Z', 'Y')
            bpy.context.view_layer.update()
            for a in range(4):
                o = geo.box('blade', (.062, .03, .004), (0, 0, 0), m['prop'], .001)
                o.parent = hub
                spin = Matrix.Rotation(a * math.pi / 2, 4, 'Z')
                o.location = spin @ V((.043, 0, 0))
                o.rotation_euler = (math.radians(28), 0, a * math.pi / 2)
                o['machine'] = True
            self.props.append((hub, hub.rotation_quaternion.copy()))
        for x, y, z in ((-.24, -.34, .14), (.22, .3, .16)):
            k(geo.cyl('sonar', (x, y, z), (x, y, z + .09), .045, m['anodised'], 28, .01))
        for s in (-1, 1):
            k(geo.tube('loom', [(s * .2, -.08, .04), (s * .33, -.2, .1), (s * .36, -.38, -.02), (s * .42, -.43, -.12)], .011, m['frame'], 10))
            k(geo.tube('loom', [(s * .15, -.08, -.3), (s * .3, .18, -.34), (s * .33, .38, -.3)], .009, m['frame'], 10))
        k(geo.cyl('tether_boot', (0, -.3, .38), (0, -.34, .46), .032, m['frame'], 20, .008))

    def _arm(self, m):
        self.joints = []
        k = self.keep
        k(geo.box('arm_mount', (.12, .14, .08), (SHOULDER.x, SHOULDER.y - .04, SHOULDER.z - .06), m['steel'], .012))
        k(geo.cyl('rotary_base', SHOULDER - Z * .07, SHOULDER - Z * .02, .055, m['anodised'], 32, .006))
        yaw = geo.empty('arm_yaw', SHOULDER, self.root)
        parent, x = yaw, 0.0
        for i, (length, r) in enumerate(((L1, .028), (L2, .024), (TOOL, .012))):
            j = geo.empty(f'arm_j{i}', SHOULDER + Y * x, parent)
            a, b = SHOULDER + Y * x, SHOULDER + Y * (x + length)
            k(geo.cyl('joint_pin', a - X * .05, a + X * .05, r + .016, m['anodised'], 28, .005), j)
            for s in (-1, 1):
                k(geo.cyl('joint_cap', a + X * s * .05, a + X * s * .058, r + .002, m['steel'], 24, .002), j)
            if i < 2:
                k(geo.cyl('link', a, b, r, m['steel'], 28, .004), j)
                k(geo.cyl('ram', a + Y * .06 + Z * (r + .022), a + Y * length * .55 + Z * (r + .012), .014, m['anodised'], 18, .003), j)
                k(geo.cyl('ram_rod', a + Y * length * .55 + Z * (r + .012), b - Y * .04 + Z * (r + .004), .007, m['steel'], 12, .001), j)
                k(geo.tube('hose', [a + Y * .03 - Z * (r + .01), a + Y * length * .5 - Z * (r + .04), b - Y * .03 - Z * (r + .012)], .007, m['frame'], 8), j)
            else:                                                   # the probe, held in a two-jaw gripper
                k(geo.box('wrist_block', (.07, .06, .06), a + Y * .045, m['anodised'], .012), j)
                for s in (-1, 1):
                    k(geo.box('jaw', (.014, .07, .022), a + Y * .1 + X * s * .025, m['steel'], .003), j)
                k(geo.cyl('probe_handle', a + Y * .07, a + Y * .16, .019, m['foam'], 24, .003), j)
                k(geo.cyl('probe_shaft', a + Y * .16, b - Y * .018, .008, m['steel'], 16, .001), j)
                k(geo.lathe('probe_tip', b - Y * .018, Y, [(.006, 0), (.0001, .018)], m['steel'], 16), j)
            parent, x = j, x + length
            self.joints.append(j)
        self.yaw = yaw

    def pose(self, t):
        m = vehicle(t)
        self.root.matrix_world = m
        q, _ = solve(t)
        self.yaw.rotation_euler = (0, 0, math.radians(q['yaw']))
        for j, key in zip(self.joints, ('shoulder', 'elbow', 'wrist')):
            j.rotation_euler = (math.radians(q[key]), 0, 0)
        for i, (hub, base) in enumerate(self.props):
            hub.rotation_quaternion = base @ Matrix.Rotation(t * (19 + i) * (-1)**i, 4, 'Z').to_quaternion()
        boot = m @ V((0, -.34, .46))
        pts = geo.spline([boot, boot + V((-.05, -.25, .35)), V((-.65 + .03 * math.sin(t * .7), -2.25, 2.35)), V((-1.5, -2.7, 3.6)), V((-2.6, -3.0, 6.2))], .05)
        loops = geo.tube_loops(pts, .016, 10, 0, 0)
        verts = [p for loop in loops for p in loop]
        faces = [(i * 10 + k, i * 10 + (k + 1) % 10, (i + 1) * 10 + (k + 1) % 10, (i + 1) * 10 + k) for i in range(len(loops) - 1) for k in range(10)]
        self.tether.data.clear_geometry()
        self.tether.data.from_pydata(verts, [], faces)
        self.tether.data.update()


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(sand=M.scanned('gravelly_sand', 1.6, tint=(.72, .72, .6), bump=1.2), rock=growth('rock', (.1, .09, .055), (.3, .25, .15), scale=.35),
                    coating=M.scanned('rust_coarse_01', 1.1, tint=(.42, .5, .36), bump=1.0, rough=(.6, .95)), anode=growth('anode', (.06, .075, .062), (.17, .17, .13), .7, .2),
                    shell=growth('barnacle_shell', (.28, .25, .19), (.6, .57, .47), .75, .03), algae_red=growth('algae_red', (.11, .012, .012), (.3, .06, .03), .6, .03),
                    algae_green=growth('algae_green', (.02, .07, .018), (.12, .19, .04), .6, .03), hydroid=growth('hydroid', (.32, .25, .14), (.62, .55, .38), .6, .03),
                    sponge=growth('sponge', (.35, .09, .008), (.55, .24, .02), .9, .04),
                    frame=plain('black_polymer', (.016, .017, .019), .5), foam=M.paint('rov_yellow', (.86, .47, .004), .34, wear=.8), steel=M.metal('stainless', (.5, .51, .5), .33, grime=.8),
                    anodised=M.metal('black_anodised', (.045, .05, .058), .38, grime=.5), glass=plain('dome_glass', (.75, .85, .88), .02, transmission=1.0, alpha=1.0),
                    prop=plain('propeller', (.05, .06, .07), .32), tether=plain('tether', (.75, .4, .01), .55), lamp=plain('lamp_face', (.9, .9, .85), .2, emit=(1, .95, .86), strength=11),
                    snow=plain('marine_snow', (.6, .66, .6), .9))
        self.mats = mats
        world_scene(mats)
        self.rov = ROV(mats)
        self._water()
        self.snow = self._snow()
        self.cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        s.collection.objects.link(self.cam)
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .02

    def _water(self):
        s = self.s
        world = s.world = bpy.data.worlds.new('deep')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.003, .03, .038, 1), 1.0
        box = geo.box('water', (60, 60, 7.5), (0, 0, 3.0), None, 0)
        m = bpy.data.materials.new('seawater')
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(N['Principled BSDF'])
        scatter_, absorb, add = N.new('ShaderNodeVolumeScatter'), N.new('ShaderNodeVolumeAbsorption'), N.new('ShaderNodeAddShader')
        scatter_.inputs['Color'].default_value, scatter_.inputs['Density'].default_value = (.28, .72, .68, 1), float(os.environ.get('TURBID', .075))
        scatter_.inputs['Anisotropy'].default_value = .6
        absorb.inputs['Color'].default_value, absorb.inputs['Density'].default_value = (.12, .78, .72, 1), .13
        L.new(scatter_.outputs[0], add.inputs[0])
        L.new(absorb.outputs[0], add.inputs[1])
        L.new(add.outputs[0], N['Material Output'].inputs['Volume'])
        box.data.materials.clear()
        box.data.materials.append(m)
        sun = bpy.data.lights.new('surface_light', 'SUN')
        sun.energy, sun.color, sun.angle = 5.0, (.6, .88, .9), math.radians(12)
        o = bpy.data.objects.new('surface_light', sun)
        s.collection.objects.link(o)
        o.rotation_euler = (math.radians(24), math.radians(-18), 0)

    def _snow(self):
        o = bpy.data.objects.new('snow', bpy.data.meshes.new('snow'))
        self.s.collection.objects.link(o)
        o.data.materials.append(self.mats['snow'])
        self.flakes = [(V((R.uniform(-3, 3), R.uniform(-4, 1.5), R.uniform(0, 2.8))), R.uniform(.0008, .0032), R.random()) for _ in range(2400)]
        return o

    def at(self, t):
        self.rov.pose(t)
        verts, faces = [], []
        for p, r, ph in self.flakes:
            c = p + V((.05 * t + .02 * math.sin(t + ph * 9), .012 * math.sin(t * .7 + ph * 5), -.02 * t))
            n = len(verts)
            verts += [c + V((r, 0, 0)), c + V((-r * .5, r * .8, 0)), c + V((-r * .5, -r * .8, 0)), c + V((0, 0, r * 1.2))]
            faces += [(n, n + 1, n + 3), (n + 1, n + 2, n + 3), (n + 2, n, n + 3), (n, n + 2, n + 1)]
        self.snow.data.clear_geometry()
        self.snow.data.from_pydata(verts, [], faces)
        self.snow.data.update()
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
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .02, True, 'OPENIMAGEDENOISE'
        c.volume_bounces, c.sample_clamp_indirect = 1, 4
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', .35))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


T_STILL = 4.2


def shots():
    return {
        'wide': ((2.5, -3.45, 1.55), (-.15, -.65, .72), 32, None),
        'side': ((2.15, -1.25, .95), (0, -.7, .72), 38, 5.6),
        'contact': (tuple(CONTACT + V((.62, -.34, .2))), tuple(CONTACT + V((-.02, -.05, .02))), 55, 5.6),
        'front': ((.75, .95, 1.35), (0, -.95, .85), 32, None),
        'survey': ((-3.4, -2.1, 1.35), (.3, -.5, .55), 40, None),
    }


def motion_frames():
    """5 s: a slow push from three-quarter view to the probe meeting the anode."""
    n = int(DURATION * FPS)
    for f in range(n):
        s = ease(f / (n - 1))
        a = (V((2.7, -3.1, 1.55)), V((-.1, -.95, .82)), 34)
        b = (V((2.55, -.52, 1.18)), V((0, -.9, .85)), 34)
        yield f, f / FPS, tuple(a[0].lerp(b[0], s)), tuple(a[1].lerp(b[1], s)), a[2] + (b[2] - a[2]) * s


def qa(sc):
    """Arm limits, probe accuracy and the vehicle's clearance to pipe and seabed over the shot, at 96 Hz."""
    ranges = {k: [999, -999] for k in LIMITS}
    reach, err, speed, prev = 0, [], 0, None
    for i in range(int(DURATION * 96) + 1):
        t = i / 96
        q, used = solve(t)
        reach = max(reach, used)
        for k, v in q.items():
            ranges[k] = [min(ranges[k][0], v), max(ranges[k][1], v)]
        if prev:
            speed = max(speed, max(abs(q[k] - prev[k]) * 96 for k in q))
        prev = q
        tip = vehicle(t) @ arm_points(q)[3]
        err.append((tip - probe_target(t)).length)
    clear, mesh_err = [], []
    for i in range(41):
        t = i / 8
        sc.at(t)
        deps = bpy.context.evaluated_depsgraph_get()
        for o in sc.s.objects:
            if o.type != 'MESH' or not o.get('machine'):
                continue
            me = o.evaluated_get(deps).to_mesh()
            pts = [o.matrix_world @ v.co for v in me.vertices]
            name = o.name.split('.')[0]
            if name == 'probe_tip':
                mesh_err.append(min((p - probe_target(t)).length for p in pts))
                continue
            if name == 'probe_shaft':
                continue
            for p in pts:
                a = math.atan2(p.z - PIPE_Z, p.y)
                clear.append((min(math.hypot(p.y, p.z - PIPE_Z) - pipe_radius(p.x, a), p.z - seabed(p.x, p.y)), name))
    blocked, near = {}, 9.0
    for f, t, eye, target, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, target, lens)
        deps = bpy.context.evaluated_depsgraph_get()
        tip = vehicle(t) @ arm_points(solve(t)[0])[3]
        d = tip - V(eye)
        p, hit = V(eye), None
        for _ in range(6):                                          # look through the water box and snow
            ok, loc, _n, _i, obj, _m = sc.s.ray_cast(deps, p, d.normalized(), distance=(tip - p).length - .03)
            if not ok or obj.name not in ('water', 'snow'):
                hit = obj.name if ok else None
                break
            p = loc + d.normalized() * .002
        if hit and hit not in ('probe_tip', 'probe_shaft'):
            blocked[f] = hit
        near = min(near, (V(eye) - vehicle(t).translation).length)
    low = min(clear)
    return dict(seconds=DURATION, arm_deg={k: [round(v, 1) for v in ranges[k]] for k in ranges}, limits_deg=LIMITS,
                within_limits=all(LIMITS[k][0] <= ranges[k][0] and ranges[k][1] <= LIMITS[k][1] for k in LIMITS),
                peak_reach_fraction=round(reach, 3), peak_joint_speed_deg_s=round(speed, 1), probe_ik_error_mm=round(max(err) * 1000, 3),
                probe_tip_mesh_to_target_mm=round(max(mesh_err) * 1000, 2), closest_vehicle_or_arm_to_pipe_or_seabed_mm=round(low[0] * 1000, 1),
                closest_part=low[1], camera_frames_probe_hidden=len(blocked), hidden_by=blocked,
                method='analytic IK and mesh vertices against analytic pipe and seabed; growth, rocks, tether, thrust, buoyancy and part overlap not tested')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    sc.at(T_STILL)
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-rov.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        fill = bpy.data.objects.new('camera_fill', bpy.data.lights.new('camera_fill', 'AREA'))   # light from the filming vehicle
        fill.data.energy, fill.data.size, fill.data.color = 22, .35, (.92, .97, 1)
        sc.s.collection.objects.link(fill)
        fill.parent, fill.location = sc.cam, (.35, .25, 0)
        frames = list(motion_frames())
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, len(frames))
        for f, t, eye, target, lens in frames:
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, target, lens, 5.6)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 160) if full else (640, 360, 48)))
        for name, (eye, target, lens, fstop) in shots().items():
            if rest and name not in rest:
                continue
            sc.aim(eye, target, lens, fstop)
            stats[name] = sc.render(f'{out}/{name}.png')
            print('RENDERED', name, stats[name], flush=True)
    stats['_scene'] = dict(objects=len(sc.s.objects))
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)


if __name__ == '__main__':
    main()
