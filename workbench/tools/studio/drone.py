"""Fifth benchmark: a hexacopter photographs the leading edge of a stopped wind turbine blade. Metres, z up.
The rotor faces -y; the inspected blade hangs straight down in front of the tower.
  blender -b -P workbench/tools/studio/drone.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 5.0
HUB = V((0, -4.6, 82.0))
TIP_R = 52.0
STANDOFF, SPEED = 4.6, .7                       # metres from the leading edge, descent speed along the blade
R0 = 34.0                                       # blade radius being photographed at t = 0
AWAY = V((-.92, -.39, 0)).normalized()          # from the leading edge to the drone
SENSOR_MM, SENSOR_PX, LENS_MM = 36.0, 8192, 85.0
GIMBAL = dict(pitch=(-90, 35), yaw=(-180, 180))
ROTOR_R, ARM_R = .27, .68
R = random.Random(23)


def section(r):
    """Chord, thickness ratio, twist and roundness of the blade at radius r."""
    k = min(1.0, max(0.0, (r - 3.0) / 8.0))
    chord = 2.5 + (4.3 - 2.5) * math.sin(k * math.pi / 2) if r <= 11 else 4.3 - 3.5 * ((r - 11) / (TIP_R - 11))**.9
    if r > TIP_R - 1.5:
        chord *= max(.06, math.sqrt(max(0, (TIP_R - r) / 1.5)))
    return chord, 1.0 + (.19 - 1.0) * k - .04 * min(1, max(0, (r - 25) / 25)), math.radians(13 * max(0, 1 - (r - 8) / 34)), 1 - k


def surface(r, u):
    """Point on the blade for span radius r and profile parameter u (0 and 1 trailing edge, .5 leading edge)."""
    chord, thick, twist, round_ = section(r)
    side = 1 if u < .5 else -1
    s = abs(1 - 2 * u)                                                     # 0 at the leading edge
    xf = 1 - math.cos(s * math.pi / 2)
    yt = 5 * thick * (.2969 * math.sqrt(xf) - .126 * xf - .3516 * xf**2 + .2843 * xf**3 - .1036 * xf**4)
    circle = math.sqrt(max(0, xf * (1 - xf)))
    x = (xf - (.3 * (1 - round_) + .5 * round_)) * chord
    y = side * chord * (yt * (1 - round_) + circle * round_)
    c, sn = math.cos(twist), math.sin(twist)
    return V((HUB.x + x * c - y * sn, HUB.y + x * sn + y * c, HUB.z - r))


def blade_mesh(mats):
    radii = [2 + i * .1 for i in range(280)] + [30 + i * .01 for i in range(1000)] + [40 + i * .08 for i in range(151)]
    nu = 241
    verts, damage, faces = [], [], []
    for r in radii:
        for k in range(nu):
            w = 2 * k / (nu - 1) - 1
            u = .5 + .5 * w * abs(w)                                          # vertices packed at the leading edge
            p = surface(r, u)
            edge = math.exp(-((u - .5) / .018)**2)                           # erosion sits on the leading edge
            span = min(1.0, max(0.0, (r - 31.5) / 2.0)) * min(1.0, max(0.0, (40 - r) / 2.0)) + .6 * min(1.0, max(0.0, (r - 44) / 4))
            n = noise.noise(V((r * 9, u * 55, 2))) + .6 * noise.noise(V((r * 33, u * 200, 7))) + .7 * noise.noise(V((r * 1.9, 0, 9)))
            pit = edge * span * max(0.0, n - .12) * 2.6
            crack = 1.0 if abs((r - 35.4) - (u - .47) * 14 - .05 * noise.noise(V((u * 300, 0, 0)))) < .012 and .44 < u < .497 else 0.0
            damage.append(min(1.0, max(pit, crack)))
            verts.append(p - V((AWAY.x, AWAY.y, 0)) * min(.006, pit * .006))
    for i in range(len(radii) - 1):
        for k in range(nu - 1):
            a = i * nu + k
            faces.append((a, a + nu, a + nu + 1, a + 1))
    me = bpy.data.meshes.new('blade')
    me.from_pydata(verts, [], faces)
    me.attributes.new('damage', 'FLOAT', 'POINT').data.foreach_set('value', np.array(damage, np.float32))
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mats['blade'])
    return me


def blade_material():
    """Aged white gelcoat with rain streaks; chipped to grey laminate where the attribute says so."""
    m, N, L, P = M._new('gelcoat', 1.0)
    coords = N.new('ShaderNodeNewGeometry')
    stretch = N.new('ShaderNodeVectorMath')
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (3.5, 3.5, .18)
    L.new(coords.outputs['Position'], stretch.inputs[0])
    streak = N.new('ShaderNodeTexNoise')
    streak.inputs['Scale'].default_value, streak.inputs['Detail'].default_value = 1.4, 9
    L.new(stretch.outputs[0], streak.inputs['Vector'])
    base = M._mix(N, L, (.66, .67, .66), (.42, .40, .35), M._ramp(N, L, streak.outputs['Fac'], .45, .75))
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'damage'
    chip = M._ramp(N, L, at.outputs['Fac'], .12, .45)
    L.new(M._mix(N, L, base, (.16, .125, .08), chip), P.inputs['Base Color'])
    L.new(M._math(N, L, 'ADD', M._math(N, L, 'MULTIPLY', chip, .45), .34), P.inputs['Roughness'])
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = 1.0, .006
    L.new(M._math(N, L, 'MULTIPLY', chip, -1), bump.inputs['Height'])
    L.new(bump.outputs[0], P.inputs['Normal'])
    P.inputs['Coat Weight'].default_value = .25
    return m


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def turbine(mats):
    """One full turbine at the origin; returns its parts so distant copies can share them."""
    before = set(bpy.data.objects)
    me = blade_mesh(mats)
    link('blade', me)
    for a in (120, 240):                                          # the two blades standing up
        o = link('blade_other', me)
        o.matrix_world = Matrix.Translation(HUB) @ Matrix.Rotation(math.radians(a), 4, 'Y') @ Matrix.Translation(-HUB)
    geo.lathe('tower', (0, 0, 0), Z, [(2.35, 0), (2.25, 20), (1.95, 50), (1.55, 80.4)], mats['tower'], 96, cap=False)
    for z in (20, 40, 60, 78):
        rr = 2.25 - max(0, z - 20) * .0117
        geo.lathe('flange', (0, 0, z), Z, [(rr, 0), (rr + .04, .02), (rr + .04, .16), (rr, .18)], mats['tower'], 72, cap=False)
    geo.box('door', (.9, .12, 2.1), (0, -2.34, 1.15), mats['dark'], .05)
    geo.box('nacelle', (3.9, 9.6, 3.9), (0, 1.4, HUB.z), mats['tower'], 1.1)
    geo.box('cooler', (3.0, 1.6, .8), (0, 4.4, HUB.z + 2.2), mats['tower'], .2)
    geo.cyl('main_bearing', (0, -3.4, HUB.z), (0, -3.9, HUB.z), 1.55, mats['dark'], 56, .05)
    geo.lathe('spinner', (HUB.x, HUB.y + .9, HUB.z), -Y, [(1.62, 0), (1.66, .8), (1.45, 1.6), (.95, 2.2), (.3, 2.5), (.001, 2.55)], mats['tower'], 56)
    for i in range(6):                                            # lightning receptors along the inspected blade
        r = TIP_R - .6 - i * 3.6
        p = surface(r, .25)
        geo.lathe('receptor', p, V((0, 1, 0)), [(.028, -.004), (.02, .006), (.001, .009)], mats['steel'], 16)
    bpy.context.view_layer.update()
    return [o for o in bpy.data.objects if o not in before]


def landscape(mats, parts):
    me = bpy.data.meshes.new('ground')
    s = 4000
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, co in enumerate(((-s, -s), (s, -s), (s, s), (-s, s))):
        uv.data[i].uv = co
    me.materials.append(mats['ground'])
    link('ground', me)
    pads = [(0, 0)] + [(-190, 260), (150, 420), (-430, 640), (330, 820), (-80, 1050), (620, 540)]
    for x, y in pads:
        geo.box('pad', (34, 26, .12), (x + 6, y - 2, .02), mats['gravel'], 0)
        geo.box('transformer', (2.4, 1.8, 2.0), (x + 9, y - 3, 1.05), mats['dark'], .08)
        if (x, y) != (0, 0):
            for o in parts:
                c = o.copy()
                bpy.context.scene.collection.objects.link(c)
                c.matrix_world = Matrix.Translation((x, y, 0)) @ o.matrix_world
    for a, b in zip(pads, pads[1:]):
        d = V((b[0] - a[0], b[1] - a[1], 0))
        q = d.to_track_quat('X', 'Z').to_matrix().to_4x4()
        geo.box('road', (d.length, 6, .06), V((a[0] + 14, a[1] - 10, .01)) + d / 2, mats['gravel'], 0, q)
    bush = geo.lathe('bush', (0, 0, 0), Z, [(.6, 0), (1, .35), (.75, .8), (.001, 1.0)], mats['scrub'], 9)
    for v in bush.data.vertices:
        v.co *= 1 + .6 * noise.noise(v.co * 2.5)
    for i in range(60000):
        x, y = R.gauss(0, 190), R.gauss(60, 240)
        if noise.noise(V((x * .03, y * .03, 11))) < .12 or R.random() < .4:
            continue
        o = link('scrub', bush.data)
        k = .12 + .8 * R.random()**2
        o.location, o.scale, o.rotation_euler = (x, y, 0), (k, k, k * R.uniform(.5, .9)), (0, 0, R.uniform(0, 6))
    bpy.data.objects.remove(bush)


def target_radius(t):
    return R0 + SPEED * t


def pose(t):
    """Drone position, body attitude and the leading-edge point its camera is on."""
    aim = surface(target_radius(t), .5)
    gust = V((.05 * math.sin(t * 1.9) + .02 * math.sin(t * 5.3), .04 * math.sin(t * 1.4 + 1), .035 * math.sin(t * 2.3 + 2)))
    p = aim + AWAY * STANDOFF + gust
    heading = math.atan2(-AWAY.y, -AWAY.x) - math.pi / 2                    # body +y faces the blade
    roll = math.radians(2.2 * math.sin(t * 1.9 + .4) + .8 * math.sin(t * 5.3))
    pitch = math.radians(-3.5 + 1.6 * math.sin(t * 1.4))                   # leaning into the wind
    body = Matrix.Translation(p) @ (Matrix.Rotation(heading, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y'))
    return body, aim


MOUNT = V((0, .16, -.2))                                                    # gimbal centre in the body frame


def gimbal(t):
    body, aim = pose(t)
    d = body.to_quaternion().inverted() @ (aim - body @ MOUNT).normalized()
    return math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), math.degrees(math.atan2(-d.x, d.y))


class Drone:
    def __init__(self, m):
        self.root = geo.empty('drone', (0, 0, 0))
        self.rotors = []
        def k(o, parent=None):
            geo.keep(o, parent or self.root)
            o['machine'] = True
            return o
        k(geo.lathe('body', (0, 0, -.065), Z, [(.05, 0), (.17, .012), (.2, .05), (.2, .085), (.16, .12), (.09, .14), (.001, .145)], m['shell'], 6, bevel=.012))
        k(geo.box('battery', (.16, .26, .075), (0, -.04, .11), m['orange'], .018))
        k(geo.box('strap', (.17, .03, .082), (0, -.04, .11), m['carbon'], .004))
        k(geo.lathe('lidar', (0, .09, .085), Z, [(.052, 0), (.055, .02), (.055, .06), (.045, .075), (.001, .08)], m['carbon'], 40, bevel=.003))
        k(geo.cyl('lidar_window', (0, .09, .115), (0, .09, .14), .0555, m['glass'], 40, 0))
        for x in (-.08, .08):
            k(geo.cyl('rtk_mast', (x, -.13, .06), (x, -.15, .23), .006, m['carbon'], 10, 0))
            k(geo.lathe('rtk', (x, -.15, .23), Z, [(.035, 0), (.037, .012), (.022, .03), (.001, .034)], m['white'], 28, bevel=.002))
        for a in (-30, 210):
            n = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
            k(geo.text('KINETIC AX6', n * .1755 + Z * .002, m['white'], .022, (math.pi / 2, 0, math.radians(a + 90))))
        for i in range(6):
            a = math.radians(60 * i)
            d = V((math.cos(a), math.sin(a), 0))
            end = d * ARM_R + Z * .02
            k(geo.cyl('arm', d * .16, end, .019, m['carbon'], 20, .002))
            k(geo.cyl('arm_clamp', d * .17, d * .25, .028, m['alu'], 20, .003))
            k(geo.cyl('motor', end - Z * .02, end + Z * .045, .045, m['dark'], 32, .005))
            k(geo.cyl('motor_bell', end + Z * .045, end + Z * .068, .039, m['alu'], 32, .004))
            k(geo.cyl('motor_shaft', end + Z * .068, end + Z * .092, .007, m['steel'], 12, 0))
            k(geo.box('led', (.018, .018, .01), end - Z * .028 + d * .02, m['led_green' if i in (0, 1, 5) else 'led_red'], .002))
            for j in range(10):
                b = a + j * .628
                k(geo.box('winding', (.007, .004, .03), end + V((math.cos(b) * .046, math.sin(b) * .046, .012)), m['copper'], 0, Matrix.Rotation(b, 4, 'Z')))
            hub = geo.empty('rotor', end + Z * .088, self.root)
            disc = geo.lathe('disc', end + Z * .088, Z, [(ROTOR_R, 0), (.03, .0004)], m['blur'], 64, cap=False)
            k(disc)
            k(geo.cyl('prop_hub', end + Z * .078, end + Z * .1, .018, m['carbon'], 20, .002), hub)
            for s in (-1, 1):
                verts, faces = [], []
                for n in range(12):
                    f = n / 11
                    rad = .025 + (ROTOR_R - .025) * f
                    w = .022 * math.sin(math.pi * min(.95, f * .8 + .12)) + .004
                    lift = .006 * (1 - f)
                    for side in (-1, 1):
                        verts.append(end + Z * .088 + V((s * rad, side * w - .006 * f * s, side * lift)))
                faces = [(2 * n, 2 * n + 2, 2 * n + 3, 2 * n + 1) for n in range(11)]
                me = bpy.data.meshes.new('prop')
                me.from_pydata(verts, [], faces)
                me.materials.append(m['carbon'])
                k(link('prop', me), hub)
            self.rotors.append(hub)
        for x in (-.2, .2):                                                  # landing gear
            k(geo.tube('leg', [(x * .6, .02, -.05), (x, .02, -.2), (x * 1.15, .02, -.37)], .011, m['carbon'], 12))
            k(geo.cyl('skid', (x * 1.15, -.2, -.37), (x * 1.15, .22, -.37), .014, m['carbon'], 16, .002))
        k(geo.cyl('gimbal_mount', (0, MOUNT.y, -.07), (0, MOUNT.y, -.11), .04, m['alu'], 24, .004))
        self.yaw = geo.empty('gimbal_yaw', MOUNT, self.root)
        self.pitch = geo.empty('gimbal_pitch', MOUNT, self.yaw)
        c = MOUNT
        k(geo.box('yoke_top', (.17, .03, .016), c + V((0, 0, .08)), m['dark'], .004), self.yaw)
        for s in (-1, 1):
            k(geo.box('yoke_side', (.016, .03, .1), c + V((s * .078, 0, .035)), m['dark'], .004), self.yaw)
            k(geo.cyl('pitch_motor', c + X * s * .07, c + X * s * .095, .022, m['alu'], 24, .003), self.yaw)
        k(geo.box('camera_body', (.13, .09, .09), c, m['carbon'], .016), self.pitch)
        k(geo.cyl('lens_barrel', c + Y * .045, c + Y * .11, .038, m['dark'], 36, .004), self.pitch)
        for j in range(4):
            k(geo.cyl('focus_ring', c + Y * (.062 + j * .008), c + Y * (.066 + j * .008), .0405, m['carbon'], 36, .001), self.pitch)
        k(geo.cyl('front_element', c + Y * .11, c + Y * .1125, .029, m['glass'], 36, 0), self.pitch)
        k(geo.tube('signal', [(.04, .12, -.09), (.09, .1, -.14), (.085, .15, -.19)], .004, m['carbon'], 8), self.yaw)

    def at(self, t):
        self.root.matrix_world = pose(t)[0]
        p, y = gimbal(t)
        self.yaw.rotation_euler = (0, 0, math.radians(y))
        self.pitch.rotation_euler = (math.radians(p), 0, 0)
        for i, hub in enumerate(self.rotors):
            hub.rotation_euler = (0, 0, (-1)**i * t * 437 + i)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(blade=blade_material(), tower=M.paint('turbine_white', (.64, .65, .64), .38, wear=.1, grime=.12),
                    ground=M.scanned('gravelly_sand', 22, tint=(.85, .8, .68), bump=.4), gravel=M.scanned('sandy_gravel_02', 5, value=1.2),
                    scrub=plain('scrub', (.12, .095, .045), .95), dark=M.paint('graphite', (.028, .03, .034), .45),
                    shell=M.paint('drone_shell', (.045, .048, .055), .3, wear=.4), orange=M.paint('orange_paint', (.75, .17, .008), .34),
                    white=M.paint('white_paint', (.7, .71, .7), .34), carbon=plain('carbon', (.012, .013, .015), .34), alu=M.metal('aluminium', (.55, .56, .57), .34),
                    steel=M.metal('stainless', (.5, .51, .5), .3), copper=M.metal('winding', (.6, .22, .07), .35), glass=plain('coated_lens', (.015, .02, .045), .03),
                    blur=plain('prop_blur', (.05, .055, .06), .4, alpha=.13), led_red=plain('led_red', (.3, .01, .01), .3, emit=(1, .03, .02), strength=6),
                    led_green=plain('led_green', (.01, .3, .05), .3, emit=(.03, 1, .2), strength=6))
        self.mats = mats
        g = mats['ground']
        N, L = g.node_tree.nodes, g.node_tree.links
        base = N['Principled BSDF'].inputs['Base Color']
        src = base.links[0].from_socket
        pos = N.new('ShaderNodeVectorMath')
        pos.operation = 'SCALE'
        pos.inputs['Scale'].default_value = .012
        L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], pos.inputs[0])
        patch = N.new('ShaderNodeTexNoise')
        patch.inputs['Scale'].default_value, patch.inputs['Detail'].default_value = 1.0, 11
        L.new(pos.outputs[0], patch.inputs['Vector'])
        L.new(M._mix(N, L, src, (.45, .42, .3), M._ramp(N, L, patch.outputs['Fac'], .42, .62), 'MULTIPLY'), base)
        landscape(mats, turbine(mats))
        self.drone = Drone(mats)
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start, self.cam.data.clip_end = 36, .05, 12000
        world = s.world = bpy.data.worlds.new('sky')
        world.use_nodes = True
        N, L = world.node_tree.nodes, world.node_tree.links
        env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
        env.image = bpy.data.images.load(f'{M.LIB}/goegap/env.hdr')
        mapping.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('SKY', 110))))
        L.new(tc.outputs['Generated'], mapping.inputs[0])
        L.new(mapping.outputs[0], env.inputs[0])
        L.new(env.outputs[0], N['Background'].inputs[0])

    def at(self, t):
        self.drone.at(t)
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
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -.6))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


T_STILL = 1.0


def shots():
    body, aim = pose(T_STILL)
    p = body.translation
    side = AWAY.cross(Z).normalized()                      # along the chord line, towards -trailing side
    return {
        'wide': ((-150, -225, 22), (-4, -3, 63), 36, None),
        'medium': (tuple(p + V((-3.2, -2.6, .7))), tuple(p.lerp(aim, .35) + V((0, 0, -.15))), 45, 4.0),
        'close': (tuple(p + V((.55, -2.0, .35))), tuple(p + V((.02, 0, -.06))), 70, 5.6),
        'below': (tuple(p + V((-1.6, -2.2, -2.4))), tuple(p.lerp(aim, .15) + V((0, 0, -.1))), 42, 5.6),
        'drone_camera': (tuple(body @ (MOUNT + V((0, 0, 0))) + (aim - body @ MOUNT).normalized() * .14), tuple(aim), LENS_MM, None),
    }


def motion_frames():
    """5 s: tracking beside the drone as it works down the leading edge, closing in."""
    n = int(DURATION * FPS)
    for f in range(n):
        s = f / (n - 1)
        s = s * s * (3 - 2 * s)
        t = f / FPS
        body, aim = pose(t)
        steady = surface(target_radius(t), .5) + AWAY * STANDOFF             # the camera does not copy the gusts
        eye = steady + V((-4.6, 3.0, -.7)).lerp(V((-3.7, 2.4, -1.1)), s)
        look = steady.lerp(aim, .32) + V((0, 0, -.1))
        yield f, t, tuple(eye), tuple(look), 40 + 2 * s


def qa(sc):
    """Rotor clearance to the blade, gimbal range, framing and image scale over the shot at 48 Hz."""
    blade = sc.s.objects['blade']
    verts = [blade.matrix_world @ v.co for v in blade.data.vertices]
    tree = KDTree(len(verts))
    for i, p in enumerate(verts):
        tree.insert(p, i)
    tree.balance()
    clear, standoff, pitches, yaws, aim_err, gsd = [], [], [], [], [], []
    for i in range(int(DURATION * 48) + 1):
        t = i / 48
        body, aim = pose(t)
        for k in range(6):
            a = math.radians(60 * k)
            for j in range(24):
                b = j * math.tau / 24
                rim = body @ V((ARM_R * math.cos(a) + ROTOR_R * math.cos(b), ARM_R * math.sin(a) + ROTOR_R * math.sin(b), .108))
                clear.append(tree.find(rim)[2])
        d = (aim - body @ MOUNT).length
        standoff.append(d)
        gsd.append(d * SENSOR_MM / (LENS_MM * SENSOR_PX) * 1000)
        p, y = gimbal(t)
        pitches.append(p)
        yaws.append(y)
        if i % 6 == 0:
            sc.at(t)
            fwd = (sc.drone.pitch.matrix_world.to_quaternion() @ Y).normalized()
            aim_err.append(math.degrees(fwd.angle((aim - sc.drone.pitch.matrix_world.translation).normalized())))
    blocked, near = [], []
    for f, t, eye, look, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, look, lens)
        near.append(tree.find(V(eye))[2])
        target = pose(t)[0].translation
        d = target - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), V(eye), d.normalized(), distance=d.length - .3)
        if ok and not obj.get('machine'):
            blocked.append(f)
    return dict(seconds=DURATION, metres_of_blade=round(SPEED * DURATION, 1), min_rotor_to_blade_m=round(min(clear), 2),
                camera_to_surface_m=[round(min(standoff), 2), round(max(standoff), 2)], image_scale_mm_per_px=[round(min(gsd), 3), round(max(gsd), 3)],
                gimbal_pitch_deg=[round(min(pitches), 1), round(max(pitches), 1)], gimbal_yaw_deg=[round(min(yaws), 1), round(max(yaws), 1)],
                within_gimbal_limits=GIMBAL['pitch'][0] <= min(pitches) and max(pitches) <= GIMBAL['pitch'][1],
                max_aim_error_deg=round(max(aim_err), 3), min_film_camera_to_blade_m=round(min(near), 2), frames_drone_hidden=len(blocked),
                method='rotor rim points against blade vertices; flight dynamics, wind load, GNSS error and rotor wash not modelled',
                camera_model=f'{LENS_MM:.0f} mm lens, {SENSOR_MM:.0f} mm sensor, {SENSOR_PX} px (assumed)')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    sc.at(T_STILL)
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-drone.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        frames = list(motion_frames())
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, len(frames))
        for f, t, eye, look, lens in frames:
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, look, lens, 4.0)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 128) if full else (640, 360, 40)))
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
