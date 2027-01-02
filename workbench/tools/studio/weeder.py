"""Third benchmark: a bed-straddling autonomous weeder in young lettuce. Travel is +x, y crosses the bed, metres.
Side knives in each row open round every plant and close between them; weeds they reach are left lying.
  blender -b -P workbench/tools/studio/weeder.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
ROWS, SPACE = (-.4, 0.0, .4), .33                    # lettuce rows on the bed, plant spacing in the row
BED_PITCH, BED_HALF, FURROW = 1.75, .64, -.12
TRACK, WHEEL_R, WHEEL_W = .875, .33, .15
SPEED, START_X, FPS = .2, 0.0, 24
KNIFE_X, SWEEP_X = -.46, -.72                        # tool positions behind the machine centre
KNIFE_SHUT, KNIFE_OPEN, KEEP_OUT, RAMP = .008, .088, .065, .045
DEPTH = -.002
R = random.Random(9)
CANOPY = .125


def machine_x(t):
    return START_X + SPEED * t


def plant_offset(row):
    return (.07, .19, .25)[ROWS.index(row)]


def knife_gap(x, row):
    """Half-opening of the knife pair at position x along a row."""
    d = abs((x - plant_offset(row) + SPACE / 2) % SPACE - SPACE / 2)
    s = min(1.0, max(0.0, (KEEP_OUT + RAMP - d) / RAMP))
    return KNIFE_SHUT + (KNIFE_OPEN - KNIFE_SHUT) * s * s * (3 - 2 * s)


def height(x, y):
    """Ground: flat beds with sloping shoulders down to the wheel furrows, then clod-scale roughness."""
    d = abs((y + BED_PITCH / 2) % BED_PITCH - BED_PITCH / 2)
    s = min(1.0, max(0.0, (d - BED_HALF) / .13))
    rough = .0028 * noise.noise(V((x * 14, y * 14, 0))) + .005 * noise.noise(V((x * 3, y * 3, 5)))
    flat = 1.0 if d < BED_HALF else .5
    return FURROW * s * s * (3 - 2 * s) + rough * flat


def soil_material():
    """Dry crusted soil, turned dark and loose behind the blades."""
    m = M.scanned('brown_mud_dry', 1.4, value=1.0, bump=1.4)
    N, L = m.node_tree.nodes, m.node_tree.links
    P = N['Principled BSDF']
    base = P.inputs['Base Color']
    dry = base.links[0].from_socket
    pos = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], pos.inputs[0])
    front = N.new('ShaderNodeValue')
    front.name = 'front'
    clamp = lambda v: M._math(N, L, 'MINIMUM', M._math(N, L, 'MAXIMUM', v, 0), 1)
    behind = clamp(M._math(N, L, 'MULTIPLY', M._math(N, L, 'SUBTRACT', front.outputs[0], pos.outputs['X']), 30))
    y = M._math(N, L, 'ABSOLUTE', pos.outputs['Y'], 0)
    inside = clamp(M._math(N, L, 'MULTIPLY', M._math(N, L, 'SUBTRACT', .6, y), 30))
    near = y
    for row in (.0, .4):
        near = M._math(N, L, 'MINIMUM', near, M._math(N, L, 'ABSOLUTE', M._math(N, L, 'SUBTRACT', y, row), 0))
    clear = clamp(M._math(N, L, 'MULTIPLY', M._math(N, L, 'SUBTRACT', near, .035), 60))       # the strip under each crop row is left
    wobble = M._ramp(N, L, M._noise(N, L, 9, 5), .35, .65, .65, 1.0)
    worked = M._math(N, L, 'MULTIPLY', M._math(N, L, 'MULTIPLY', M._math(N, L, 'MULTIPLY', behind, inside), clear), wobble)
    L.new(M._mix(N, L, dry, (.38, .3, .26), worked, 'MULTIPLY'), base)
    return m


def leaf_material(name, colour, pale):
    m, N, L, P = M._new(name, .04)
    col = M._mix(N, L, colour, pale, M._ramp(N, L, M._noise(N, L, 1.6, 5), .4, .68))
    L.new(col, P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = .48
    P.inputs['Subsurface Weight'].default_value = .25
    P.inputs['Subsurface Scale'].default_value = .012
    return m


def rosette(name, mat, leaves, radius, width, ruffle, upright, seed):
    rng = random.Random(seed)
    verts, faces = [], []
    for k in range(leaves):
        f = k / leaves                                   # inner leaves are young, small and upright
        a = k * 2.399 + rng.uniform(-.2, .2)
        length = radius * (.35 + .65 * f) * rng.uniform(.85, 1.15)
        lift = upright * (1.1 - .75 * f) + rng.uniform(-.1, .1)
        u = V((math.cos(a), math.sin(a), 0))
        side = V((-u.y, u.x, 0))
        n, nu, nv = len(verts), 16, 13
        for i in range(nu):
            s = i / (nu - 1)
            w = width * length * math.sin(math.pi * min(.97, s * .86 + .07))**.6
            for j in range(nv):
                v = j / (nv - 1) * 2 - 1
                edge = abs(v)**3 * ruffle * length * (math.sin(s * 11 + v * 4 + k) * .8 + math.sin(s * 23 + v * 9) * .3) * s
                p = u * (length * s * math.cos(lift * (1 - .5 * s)) * (1 - .12 * v * v * s)) + side * (v * w)
                p.z = length * s * math.sin(lift * (1 - .45 * s)) + .18 * w * v * v + edge + .004 - .02 * w * math.exp(-(v * 5)**2) + .05 * w * math.sin(v * 7) * math.sin(s * 9)
                verts.append(p)
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = n + i * nv + j
                faces.append((q, q + nv, q + nv + 1, q + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return me


def instance(me, name, at, scale=1.0, turn=0.0):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.scale, o.rotation_euler = at, (scale,) * 3, (0, 0, turn)
    return o


def field(mats):
    def axis(n, half, power):
        return np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n))**power * half
    xs, ys = axis(700, 45, 2.2), axis(640, 35, 2.0)
    verts = [(x, y, height(x, y)) for y in ys for x in xs]
    n = len(xs)
    faces = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(ys) - 1) for i in range(n - 1)]
    me = bpy.data.meshes.new('ground')
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for li, loop in enumerate(me.loops):
        co = verts[loop.vertex_index]
        uv.data[li].uv = (co[0], co[1])
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mats['soil'])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('ground', me))

    crops = [rosette(f'lettuce{i}', mats['lettuce'], 18, .115, .42, .13, 1.15, i) for i in range(6)]
    weeds = [rosette(f'broadleaf{i}', mats['weed'], 7 + i, .038, .25, .04, .75, 20 + i) for i in range(3)]
    weeds += [rosette(f'grass{i}', mats['grass'], 9, .07, .045, 0, 1.25, 30 + i) for i in range(2)]
    crop_at, weed_list = [], []
    for bed in range(-7, 8):
        for row in ROWS:
            x = -24 + plant_offset(row)
            x = plant_offset(row) + math.floor((-24 - plant_offset(row)) / SPACE) * SPACE
            far = 26 if abs(bed) < 3 else 20
            while x < far:
                if abs(x) < far and R.random() > .04:                     # a few seeds never came up
                    y = bed * BED_PITCH + row + R.gauss(0, .006 if bed == 0 else .018)
                    px = x + (R.gauss(0, .004) if bed == 0 else R.gauss(0, .02))
                    instance(R.choice(crops), 'crop', (px, y, height(px, y) - .004), R.uniform(.78, 1.12), R.uniform(0, 6.3))
                    if bed == 0:
                        crop_at.append((px, y, row))
                x += SPACE
    for i in range(5200):
        bed = 0 if i < 2600 else R.choice((-2, -1, 1, 2))
        x, y = R.uniform(-9, 11), bed * BED_PITCH + R.uniform(-.66, .66)
        if any(abs(x - px) < .06 and abs(y - py) < .06 for px, py, _ in crop_at) and R.random() < .85:
            continue
        o = instance(R.choice(weeds), 'weed', (x, y, height(x, y) - .002), R.uniform(.35, 1.25), R.uniform(0, 6.3))
        if bed == 0:
            weed_list.append((o, x, y))

    clods = []
    for k in range(6):
        o = geo.lathe(f'clod{k}', (0, 0, 0), Z, [(.001, -.55), (.75, -.3), (1, .1), (.62, .5), (.001, .6)], mats['clod'], 8)
        for v in o.data.vertices:
            v.co *= 1 + .5 * noise.noise(v.co * 2.6 + V((k, 2, 0)))
        clods.append(o)
    for i in range(22000):
        x, y = R.gauss(0, 2.6), R.gauss(0, 1.5)
        r = .002 + .02 * R.random()**4
        o = R.choice(clods).copy()
        bpy.context.scene.collection.objects.link(o)
        o.location, o.scale = (x, y, height(x, y) + r * .1), (r, r * R.uniform(.7, 1.3), r * R.uniform(.5, .85))
        o.rotation_euler = (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6))
    for o in clods:
        bpy.data.objects.remove(o)
    geo.tube('irrigation_main', [(x, -4.38 + .03 * math.sin(x), height(x, -4.38) + .04) for x in range(-30, 31, 3)], .04, mats['pipe'], 10)
    return crop_at, weed_list


class Machine:
    def __init__(self, mats):
        self.mats = mats
        self.root = geo.empty('weeder', (0, 0, 0))
        self.body = geo.empty('body', (0, 0, 0), self.root)
        self.wheels, self.knives = [], []
        self._chassis(mats)
        self._tools(mats)

    def keep(self, o, parent=None):
        geo.keep(o, parent or self.body)
        o['machine'] = True
        return o

    def _chassis(self, m):
        k = self.keep
        for s in (-1, 1):
            y = s * TRACK
            k(geo.box('side_beam', (1.9, .12, .14), (-.02, y - s * .03, .72), m['white'], .03))
            k(geo.box('side_skirt', (1.2, .02, .2), (-.02, y + s * .05, .68), m['orange'], .008))
            k(geo.text('KINETIC  WD3', (-.05, y + s * .063, .68), m['dark'], .085, (math.pi / 2, 0, 0 if s < 0 else math.pi)))
            for x in (-.86, .86):
                k(geo.cyl('steer_motor', (x, y, .74), (x, y, .92), .085, m['dark'], 32, .012))
                k(geo.cyl('steer_cap', (x, y, .92), (x, y, .95), .055, m['alu'], 24, .004))
                k(geo.cyl('leg', (x, y + s * .115, .36), (x, y + s * .115, .72), .038, m['alu'], 24, .004), self.root)
                k(geo.box('knuckle', (.12, .2, .07), (x, y + s * .05, .72), m['dark'], .016))
                k(geo.box('fork', (.08, .04, .09), (x, y + s * .115, .345), m['dark'], .01), self.root)
                z = FURROW + WHEEL_R
                hub = geo.empty('wheel', (x, y, z), self.root)
                k(geo.lathe('tyre', (x, y - WHEEL_W / 2, z), Y, [(.2, 0), (.29, .002), (.31, .02), (.31, WHEEL_W - .02), (.29, WHEEL_W - .002), (.2, WHEEL_W)], m['rubber'], 56, cap=False), hub)
                for i in range(22):                           # agricultural lugs in a herringbone
                    a = i * math.tau / 22
                    for side in (-1, 1):
                        b = a + (0 if side < 0 else math.pi / 22)
                        rot = Matrix.Rotation(-b, 4, 'Y') @ Matrix.Rotation(side * .6, 4, 'X')
                        k(geo.box('lug', (.03, .095, .03), (x + math.cos(b) * (WHEEL_R - .017), y + side * .036, z + math.sin(b) * (WHEEL_R - .017)), m['rubber'], .005,
                                  Matrix.Rotation(-b + math.pi / 2, 4, 'Y') @ Matrix.Rotation(side * .6, 4, 'Z')), hub)
                k(geo.cyl('rim', (x, y - .05, z), (x, y + .05, z), .205, m['orange'], 48, .01), hub)
                k(geo.cyl('hub_motor', (x, y - .075, z), (x, y + .09, z), .085, m['dark'], 32, .012), hub)
                k(geo.cyl('axle', (x, y, z), (x, y + s * .13, z), .03, m['alu'], 20, .003), self.root)
                for i in range(6):
                    a = i * math.tau / 6
                    k(geo.cyl('wheel_nut', (x + .14 * math.cos(a), y + s * .05, z + .14 * math.sin(a)), (x + .14 * math.cos(a), y + s * .064, z + .14 * math.sin(a)), .013, m['alu'], 8, .001), hub)
                self.wheels.append(hub)
        for x in (-.72, -.22, .3, .8):
            k(geo.box('cross_member', (.08, 1.7, .08), (x, 0, .74), m['dark'], .012))
        k(geo.box('battery_box', (.72, .86, .24), (.12, 0, .91), m['orange'], .05))
        k(geo.box('lid', (.6, .74, .03), (.12, 0, 1.045), m['white'], .012))
        k(geo.box('electronics', (.34, .6, .18), (-.52, 0, .87), m['white'], .03))
        for i in range(9):
            k(geo.box('cooling_fin', (.012, .5, .05), (-.66 + i * .03, 0, .98), m['alu'], .002))
        for s in (-1, 1):                                          # canopy carrying solar laminate
            for x in (-.55, .55):
                k(geo.cyl('canopy_post', (x, s * .78, .78), (x, s * .78, 1.3), .022, m['alu'], 16, .002))
        k(geo.box('canopy', (1.5, 1.86, .035), (0, 0, 1.31), m['white'], .014))
        for x in (-.37, .37):
            k(geo.box('laminate', (.68, 1.72, .008), (x, 0, 1.332), m['pv'], .001))
            for i in range(1, 10):
                k(geo.box('busbar', (.68, .004, .002), (x, -.86 + i * .172, 1.337), m['alu'], 0))
        for s in (-1, 1):
            k(geo.cyl('antenna_mast', (-.6, s * .7, 1.33), (-.6, s * .7, 1.52), .012, m['dark'], 12, .001))
            k(geo.lathe('gnss', (-.6, s * .7, 1.52), Z, [(.075, 0), (.08, .015), (.06, .04), (.001, .055)], m['white'], 32, bevel=.002))
            k(geo.box('work_light', (.035, .14, .05), (.765, s * .55, 1.27), m['dark'], .01))
            k(geo.box('work_lens', (.006, .12, .034), (.786, s * .55, 1.27), m['lamp'], .002))
            k(geo.cyl('estop', (-.92, s * .845, .82), (-.975, s * .845, .82), .032, m['red'], 24, .006))
        k(geo.cyl('beacon', (.62, 0, 1.33), (.62, 0, 1.4), .04, m['amber'], 24, .008))
        k(geo.tube('bumper', [(.9, -.95, .42), (1.18, -.85, .42), (1.24, 0, .42), (1.18, .85, .42), (.9, .95, .42)], .028, m['dark'], 14))
        for s in (-1, 1):
            k(geo.tube('bumper_arm', [(.92, s * .87, .68), (1.08, s * .89, .56), (1.17, s * .84, .42)], .018, m['dark'], 10))
        for y in ROWS:                                             # crop camera and lamp bar ahead of each row's tools
            k(geo.box('camera_body', (.07, .11, .07), (.06, y, .62), m['dark'], .016))
            k(geo.cyl('camera_lens', (.06, y, .585), (.06, y, .565), .024, m['glass'], 24, .003))
            k(geo.box('camera_stay', (.03, .03, .1), (.06, y, .69), m['alu'], .004))
        for y in ROWS:                                             # shaded-crop work lamps over the tools
            lamp = bpy.data.lights.new('tool_lamp', 'AREA')
            lamp.energy, lamp.size, lamp.color = 2.6, .18, (1, .96, .9)
            o = bpy.data.objects.new('tool_lamp', lamp)
            bpy.context.scene.collection.objects.link(o)
            o.location = (-.3, y, .52)
            o.rotation_euler = (0, math.radians(20), 0)
            o.parent = self.root
        k(geo.box('lamp_bar', (.05, 1.15, .03), (.18, 0, .64), m['dark'], .008))
        k(geo.box('lamp_strip', (.03, 1.1, .006), (.18, 0, .622), m['lamp'], .001))
        for y in (-.62, .62):
            k(geo.box('curtain', (.62, .008, .3), (.12, y, .53), m['rubber'], .003))
        for s in (-1, 1):
            k(geo.tube('harness', [(-.4, s * .3, .96), (-.2, s * .55, .86), (-.5, s * .72, .8), (-.84, s * .82, .93)], .011, m['rubber'], 10))

    def _tools(self, m):
        k = self.keep
        k(geo.box('toolbar', (.07, 1.5, .07), (-.22, 0, .45), m['orange'], .01), self.root)
        for s in (-1, 1):
            k(geo.box('toolbar_hanger', (.05, .05, .3), (-.22, s * .7, .58), m['dark'], .008))
        for row in ROWS:
            for z in (.43, .31):                                   # parallelogram links with a spring
                for dy in (-.05, .05):
                    k(geo.cyl('link', (-.24, row + dy, z + .03), (-.5, row + dy, z - .05), .012, m['alu'], 12, .001), self.root)
            k(geo.tube('spring', [(-.24 - .24 * i / 60, row + .018 * math.cos(i), .47 - .18 * i / 60 + .018 * math.sin(i)) for i in range(61)], .004, m['dark'], 6), self.root)
            k(geo.box('unit_block', (.09, .16, .18), (-.52, row, .3), m['dark'], .02), self.root)
            k(geo.box('slide', (.03, .36, .025), (KNIFE_X, row, .235), m['alu'], .004), self.root)
            k(geo.cyl('gauge_wheel', (-.6, row + .135, .075), (-.6, row + .165, .075), .075, m['rubber'], 32, .008), self.root)
            k(geo.cyl('gauge_axle', (-.59, row + .11, .075), (-.6, row + .15, .075), .01, m['alu'], 10, 0), self.root)
            k(geo.box('gauge_stay', (.03, .11, .03), (-.55, row + .065, .24), m['dark'], .006), self.root)
            k(geo.box('gauge_arm', (.03, .05, .17), (-.59, row + .115, .165), m['dark'], .006), self.root)
            for s in (-1, 1):
                car = geo.empty('carriage', (0, row, 0), self.root)
                y = row + s * .082
                k(geo.box('carriage_block', (.05, .055, .05), (KNIFE_X, y, .235), m['orange'], .01), car)
                k(geo.box('shank', (.014, .012, .23), (KNIFE_X, y, .11), m['dark'], .002), car)
                tip = row                                          # built shut at the row centre, then moved by the gap
                blade = geo.box('blade', (.026, .082, .008), (KNIFE_X, (y + tip) / 2, DEPTH), m['steel'], .001)
                k(blade, car)
                for i in range(26):                              # soil riding up and off the blade
                    r = R.uniform(.003, .009)
                    o = geo.lathe('crumb', (KNIFE_X + R.uniform(-.05, .02), tip + s * R.uniform(.0, .085), r * .4 + R.uniform(0, .006)), Z,
                                  [(.0001, -r), (r, 0), (r * .6, r * .7), (.0001, r * .8)], m['clod'], 6)
                    k(o, car)
                for dz in (.06, .14):
                    geo.bolt((KNIFE_X + .008, y, dz), X, m['alu'], .005, parent=None).parent = car
                self.knives.append((car, row, s))
        for y in (-.6, -.2, .2, .6):                               # fixed sweeps clean between the rows
            k(geo.tube('sweep_shank', [(-.22, y, .45), (-.5, y, .36), (-.68, y, .2), (SWEEP_X, y, DEPTH)], .012, m['dark'], 10), self.root)
            for s in (-1, 1):
                k(geo.box('sweep_wing', (.032, .085, .004), (SWEEP_X - .025, y + s * .035, DEPTH), m['steel'], .001, Matrix.Rotation(s * .55, 4, 'Z')), self.root)

    def at(self, t):
        x = machine_x(t)
        self.root.location = (x, 0, 0)
        self.body.rotation_euler = (math.radians(.35) * math.sin(t * 2.1), math.radians(.45) * math.sin(t * 1.4 + 1), 0)
        for w in self.wheels:
            w.rotation_euler = (0, SPEED * t / WHEEL_R, 0)
        for car, row, s in self.knives:
            car.location = (0, row + s * knife_gap(x + KNIFE_X, row), 0)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(soil=soil_material(), clod=M.scanned('brown_mud_02', .5, bump=.6, value=.8),
                    lettuce=leaf_material('lettuce', (.09, .24, .025), (.24, .42, .06)), weed=leaf_material('weed', (.035, .13, .02), (.09, .2, .03)),
                    grass=leaf_material('grass_blade', (.1, .19, .03), (.27, .3, .08)),
                    white=M.paint('white_paint', (.7, .71, .7), .34, wear=.5), orange=M.paint('orange_paint', (.72, .16, .008), .36, wear=.7),
                    dark=M.paint('graphite', (.028, .03, .034), .45), alu=M.metal('aluminium', (.55, .56, .57), .36, grime=.7), steel=M.metal('blade_steel', (.4, .39, .37), .3, grime=.9),
                    rubber=plain('tyre', (.014, .013, .012), .82), glass=plain('lens', (.01, .015, .02), .05), lamp=plain('led_white', (.8, .82, .85), .3, emit=(1, .97, .92), strength=4),
                    red=M.paint('estop_red', (.45, .012, .008), .35), amber=plain('beacon', (.5, .22, .01), .2, emit=(1, .45, .02), strength=2),
                    pv=plain('pv_dark', (.008, .014, .04), .08), pipe=plain('lay_flat', (.02, .03, .06), .55))
        self.mats = mats
        self.crop_at, self.weeds = field(mats)
        self.machine = Machine(mats)
        self.cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        s.collection.objects.link(self.cam)
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .02
        world = s.world = bpy.data.worlds.new('meadow')
        world.use_nodes = True
        N, L = world.node_tree.nodes, world.node_tree.links
        env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
        env.image = bpy.data.images.load(f'{M.LIB}/meadow_2/env.hdr')
        mapping.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('SKY', 40))))
        L.new(tc.outputs['Generated'], mapping.inputs[0])
        L.new(mapping.outputs[0], env.inputs[0])
        L.new(env.outputs[0], N['Background'].inputs[0])

    def at(self, t):
        self.machine.at(t)
        x = machine_x(t) + KNIFE_X
        self.mats['soil'].node_tree.nodes['front'].outputs[0].default_value = x
        for o, wx, wy in self.weeds:                                 # weeds the tools have reached lie uprooted
            near = min(abs(wy - row) for row in ROWS)
            row = min(ROWS, key=lambda r: abs(wy - r))
            cut = wx < x and abs(wy) < .6 and (near > .03 or knife_gap(wx, row) < .02)
            o.rotation_euler = (1.45 if cut else 0, 0, o.rotation_euler.z)
            o.location.z = height(wx, wy) + (.006 if cut else -.002)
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

    def engine(self, width, height_, samples):
        s = self.s
        s.render.engine = 'CYCLES'
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        c = s.cycles
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .015, True, 'OPENIMAGEDENOISE'
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height_
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -.1))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


T_STILL = 8.47


def shots():
    x = machine_x(T_STILL)
    return {
        'wide': ((x + 4.6, -4.4, 1.75), (x - .2, 0, .55), 40, 5.6),
        'track': ((x + 1.5, -3.2, .55), (x - .1, -.2, .58), 35, 4.0),
        'macro': ((x + KNIFE_X + .34, -.31, .33), (x + KNIFE_X - .03, -.01, .015), 55, 7.0),
        'under': ((x + .15, -.56, .4), (x + KNIFE_X - .06, .08, .06), 28, 5.6),
        'behind': ((x - 2.7, -.55, 1.15), (x - .4, 0, .2), 35, 5.6),
    }


def motion_frames():
    """4 s tracking at wheel height beside the machine, easing closer to the tools."""
    for f in range(4 * FPS):
        s = f / (4 * FPS - 1)
        s = s * s * (3 - 2 * s)
        t = 7.0 + f / FPS
        x = machine_x(t)
        a = (V((x + 2.4, -3.4, 1.05)), V((x - .1, -.1, .55)), 35)
        b = (V((x - .18, -1.72, .34)), V((x + KNIFE_X, -.2, .15)), 36)
        yield f, t, tuple(a[0].lerp(b[0], s)), tuple(a[1].lerp(b[1], s)), a[2] + (b[2] - a[2]) * s


def qa(sc):
    """30 s of travel at 48 Hz for the knives against plant stems, plus wheel, canopy and camera checks."""
    stem, slip_free = [], []
    for k in range(30 * 48):
        t = k / 48
        sc.machine.at(t)
        x = machine_x(t) + KNIFE_X
        for car, row, s in sc.machine.knives:
            tip = car.location.y                                    # blade tip in the row frame
            reach = [(x, tip + s * d) for d in (0, .01, .03, .06)]
            near = [(px, py) for px, py, r in sc.crop_at if r == row and abs(px - x) < .2]
            stem += [math.hypot(px - bx, py - by) for px, py in near for bx, by in reach]
    contact, inner, over = [], [], []
    through = []                                                     # any tool part inside the leaf canopy
    stems = np.array([(px, py) for px, py, _ in sc.crop_at])
    for k in range(60):
        sc.machine.at(k * .25)
        bpy.context.view_layer.update()
        for o in sc.s.objects:
            name = o.name.split('.')[0]
            if name not in ('shank', 'gauge_wheel', 'gauge_arm', 'gauge_axle', 'sweep_shank', 'sweep_wing', 'blade'):
                continue
            pts = np.array([o.matrix_world @ v.co for v in o.data.vertices])
            low = pts[(pts[:, 2] < CANOPY) & (pts[:, 2] > .01)]
            if len(low):
                near = stems[np.abs(stems[:, 0] - low[:, 0].mean()) < .25]
                if len(near):
                    d = np.sqrt(((low[:, None, :2] - near[None])**2).sum(-1)).min()
                    through.append((float(d), name))
    for k in range(13):
        sc.at(k * 2.5)
        deps = bpy.context.evaluated_depsgraph_get()
        for o in sc.s.objects:
            if o.type != 'MESH' or not o.get('machine'):
                continue
            me = o.evaluated_get(deps).to_mesh()
            pts = [o.matrix_world @ v.co for v in me.vertices]
            name = o.name.split('.')[0]
            if name == 'lug':
                contact.append(min(p.z - height(p.x, p.y) for p in pts))
                inner.append(min(abs(p.y) for p in pts))
            elif name not in ('gauge_axle', 'crumb', 'blade', 'shank', 'sweep_wing', 'sweep_shank', 'gauge_wheel', 'gauge_arm', 'tyre', 'rim'):
                low = [p.z for p in pts if abs(p.y) < .56]
                if low:
                    over.append((min(low) - CANOPY, name))
    wheel = []
    for i in range(0, len(contact), len(contact) // 13):
        block = contact[i:i + len(contact) // 13]
        wheel.append(min(block))
    blocked = 0
    for f, t, eye, target, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, target, lens)
        deps = bpy.context.evaluated_depsgraph_get()
        d = V(target) - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(deps, V(eye), d.normalized(), distance=d.length - .15)
        blocked += bool(ok and obj.name == 'ground')
    low = min(over)
    closest = min(through)
    return dict(seconds=30, travel_m=SPEED * 30, crop_plants_in_rows=len(sc.crop_at),
                min_knife_to_stem_mm=round(min(stem) * 1000, 1), knife_speed_peak_m_s=round((KNIFE_OPEN - KNIFE_SHUT) * 1.5 / RAMP * SPEED, 2),
                blade_underside_below_soil_mm=round((.004 - DEPTH) * 1000), tyre_lowest_point_to_ground_mm=[round(min(wheel) * 1000, 1), round(max(wheel) * 1000, 1)],
                tyre_clear_of_bed_edge_mm=round((min(inner) - BED_HALF) * 1000, 1), lowest_rigid_part_above_canopy_mm=round(low[0] * 1000, 1), lowest_part=low[1],
                closest_tool_part_to_a_stem_inside_canopy_height_mm=round(closest[0] * 1000, 1), closest_part=closest[1],
                camera_frames_into_ground=blocked,
                method='knife tips against stem points and mesh vertices against the height field; leaf contact, soil forces and part overlap not tested')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    sc.at(T_STILL)
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-weeder.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, 4 * FPS)
        for f, t, eye, target, lens in motion_frames():
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, target, lens, 4.0)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 160) if full else (640, 360, 40)))
        for name, (eye, target, lens, fstop) in shots().items():
            if rest and name not in rest:
                continue
            sc.aim(eye, target, lens, fstop)
            stats[name] = sc.render(f'{out}/{name}.png')
            print('RENDERED', name, stats[name], flush=True)
    deps = bpy.context.evaluated_depsgraph_get()
    stats['_scene'] = dict(objects=len(sc.s.objects), triangles=sum(sum(len(p.vertices) - 2 for p in i.object.data.polygons)
                                                                 for i in deps.object_instances if i.object.type == 'MESH'))
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)


if __name__ == '__main__':
    main()
