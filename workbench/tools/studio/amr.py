"""Sixth benchmark: an under-ride warehouse robot carries a shelving unit down an aisle and stops for a fallen carton.
The aisle runs along x, the carton sits at x = 0. Metres, z up.
  blender -b -P workbench/tools/studio/amr.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bmesh
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 6.0
SPEED, DECEL, REACTION, FIELD = 1.5, 1.0, .1, 2.0    # m/s, m/s2, s, m of protective field ahead of the load
DETECT_T = 2.0
HALF_POD, CARTON_HALF = .5, .25
X_DETECT = -CARTON_HALF - FIELD - HALF_POD
AISLE = 1.2                                          # half width between rack faces
WHEEL_R, TRACK = .085, .56
MASS = dict(robot=(145, .15), frame=(38, 1.15), load=(190, 1.2))   # kg and centre height, assumed
R = random.Random(31)


def motion(t):
    """Distance along x, speed and acceleration: cruise, react, brake, stand."""
    brake = DETECT_T + REACTION
    stop = brake + SPEED / DECEL
    if t <= brake:
        return X_DETECT + SPEED * (t - DETECT_T), SPEED, 0.0
    x0 = X_DETECT + SPEED * REACTION
    if t < stop:
        d = t - brake
        return x0 + SPEED * d - DECEL * d * d / 2, SPEED - DECEL * d, -DECEL
    return x0 + SPEED * SPEED / (2 * DECEL), 0.0, 0.0


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


_meshes = {}


def part(name, size, at, mat, bevel=.003, turn=0.0):
    """A box whose mesh, bevel included, is shared by every copy of the same size: thousands stay cheap."""
    key = (name, tuple(round(v, 4) for v in size), mat.name, bevel)
    if key not in _meshes:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=V(size), verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', profile=.5)
        o = geo.obj(name, bm, mat, False, 0.0)
        _meshes[key] = o.data
        bpy.data.objects.remove(o)
    o = link(name, _meshes[key])
    o.location = at
    o.rotation_euler = (0, 0, turn)
    return o


def noisy(name, colour, other, rough, scale=.5):
    m, N, L, P = M._new(name, scale)
    L.new(M._mix(N, L, colour, other, M._ramp(N, L, M._noise(N, L, 3, 7), .4, .65)), P.inputs['Base Color'])
    P.inputs['Roughness'].default_value = rough
    return m


def light(name, at, energy, size, colour=(1, .97, .92), rot=None):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.size, data.color = energy, size, colour
    o = link(name, data)
    o.location = at
    if rot:
        o.rotation_euler = rot
    return o


class Warehouse:
    def __init__(self, m):
        self.m = m
        self._floor()
        for side in (-1, 1):
            self._rack(side * (AISLE + .55), side, True)
        for y in (-5.2, -4.1, 4.1, 5.2):
            self._rack(y, 1 if y > 0 else -1, False)
        self._shell()

    def carton(self, size, at, turn=0.0, tag='stock', parent=None):
        sx, sy, sz = size
        spin, at = Matrix.Rotation(turn, 3, 'Z'), V(at)
        made = [part(tag, size, at, self.m['card'], .008, turn), part(tag, (sx + .002, .055, sz + .002), at, self.m['tape'], .001, turn),
                part(tag, (.002, .1, .075), at + spin @ V((-sx / 2 - .0015, sy * .18, sz * .1)), self.m['label'], 0, turn)]
        if parent:
            for o in made:
                o.parent, o['machine'] = parent, True
        return made

    def pallet(self, x, y, z):
        for dy in (-.36, 0, .36):
            part('pallet_block', (1.1, .1, .09), (x, y + dy, z + .055), self.m['wood'], .004)
        for i in range(6):
            part('pallet_board', (.14, .9, .022), (x - .48 + i * .192, y, z + .111), self.m['wood'], .003)

    def _floor(self):
        me = bpy.data.meshes.new('floor')
        me.from_pydata([(-40, -14, 0), (40, -14, 0), (40, 14, 0), (-40, 14, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(name='UVMap')
        for i, co in enumerate(((-40, -14), (40, -14), (40, 14), (-40, 14))):
            uv.data[i].uv = co
        me.materials.append(self.m['floor'])
        link('floor', me)
        for y in (-AISLE + .12, AISLE - .12):                         # painted aisle edges
            part('aisle_line', (60, .07, .001), (0, y, .0006), self.m['yellow'], 0)
        for i in range(-24, 25):                                     # floor codes the robot reads
            part('floor_code', (.11, .11, .0006), (i * 1.0, 0, .0004), self.m['black'], 0)
            for j in range(12):
                part('floor_code_bit', (.018, .018, .0004), (i * 1.0 + R.randrange(-2, 3) * .019, R.randrange(-2, 3) * .019, .001), self.m['label'], 0)
        for i in range(46):                                          # tyre scuffs
            x, y = R.uniform(-14, 8), R.choice((-.28, .28)) + R.gauss(0, .04)
            part('scuff', (R.uniform(.3, 1.4), R.uniform(.025, .06), .0002), (x, y, .0002), self.m['scuff'], 0)

    def _rack(self, y, side, detail):
        m = self.m
        bay, depth = 2.8, 1.05
        xs = [i * bay - 19.6 for i in range(15)]
        for x in xs:
            for dy in (-depth / 2, depth / 2):
                part('upright', (.09, .07, 6.2), (x, y + dy, 3.1), m['rack_blue'], .006)
                part('foot', (.16, .14, .012), (x, y + dy, .006), m['rack_blue'], .002)
                if detail and abs(x) < 9:
                    for k in range(24):
                        part('slot', (.018, .004, .03), (x, y - side * (depth / 2 + .036) if dy * side < 0 else y + dy, .25 + k * .24), m['black'], 0)
            for z in (.5, 1.7, 2.9, 4.1, 5.3):
                geo.cyl('brace', (x, y - depth / 2, z), (x, y + depth / 2, z + .55), .012, m['rack_blue'], 8, 0)
            part('guard', (.16, .16, .42), (x, y - side * (depth / 2 + .06), .21), m['yellow'], .02)
        for x in xs[:-1]:
            for level, z in enumerate((.02, 1.55, 3.1, 4.65)):
                if level:
                    for dy in (-depth / 2, depth / 2):
                        part('beam', (bay - .09, .05, .11), (x + bay / 2, y + dy, z), m['rack_orange'], .006)
                    if detail and abs(x) < 10:
                        part('bay_label', (.26, .004, .07), (x + bay / 2, y - side * (depth / 2 + .028), z), m['label'], 0)
                        geo.text(f'{chr(65 + (side > 0))}-{int(x / bay) + 12:02}-{level}', (x + bay / 2, y - side * (depth / 2 + .032), z), m['black'], .045,
                                 (math.pi / 2, 0, 0 if side > 0 else math.pi))
                base = z + (.056 if level else 0)
                for px in (x + .72, x + bay - .72):
                    if R.random() < .1:
                        continue
                    self.pallet(px, y, base)
                    sx, sy, sz = R.choice(((.52, .42, .34), (.36, .44, .3), (.52, .44, .46), (.35, .3, .26)))
                    nx, ny = int(1.08 / sx), int(.9 / sy)
                    tall = R.randint(1, max(1, int(1.25 / sz)))
                    for i in range(nx):
                        for j in range(ny):
                            for k in range(tall - (R.random() < .25)):
                                self.carton((sx - .012, sy - .012, sz - .006), (px + (i - (nx - 1) / 2) * sx + R.gauss(0, .006),
                                            y + (j - (ny - 1) / 2) * sy, base + .122 + sz / 2 + k * sz), R.gauss(0, .015))

    def _shell(self):
        m = self.m
        for x in (-22, 22):
            part('end_wall', (.2, 28, 9), (x, 0, 4.5), m['sheet'], 0)
        for y in (-13, 13):
            part('side_wall', (44, .2, 9), (0, y, 4.5), m['sheet'], 0)
        part('roof', (44, 26, .1), (0, 0, 9.0), m['sheet'], 0)
        for x in range(-20, 21, 5):
            part('truss', (.16, 26, .35), (x, 0, 8.7), m['structure'], .01)
            for y in (-2.9, 0, 2.9):
                part('fitting', (1.2, .22, .08), (x + 2.5, y, 7.9), m['black'], .01)
                part('diffuser', (1.14, .17, .01), (x + 2.5, y, 7.855), m['tube'], 0)
                light('bay', (x + 2.5, y, 7.8), 420 if y == 0 else 300, 1.1)


class Robot:
    def __init__(self, m, house):
        self.m = m
        self.root = geo.empty('amr', (0, 0, 0))
        self.deck = geo.empty('amr_body', (0, 0, 0), self.root)
        self.wheels, self.pod = [], geo.empty('pod', (0, 0, 0), self.deck)
        self._body(m)
        self._pod(m, house)

    def keep(self, o, parent):
        geo.keep(o, parent)
        o['machine'] = True
        return o

    def _body(self, m):
        k = lambda o: self.keep(o, self.deck)
        k(geo.box('chassis', (.9, .64, .17), (0, 0, .135), m['graphite'], .07))
        k(geo.box('cover', (.86, .6, .045), (0, 0, .241), m['orange'], .02))
        k(geo.box('bumper', (.93, .67, .035), (0, 0, .066), m['rubber'], .016))
        for s in (-1, 1):
            k(geo.box('light_strip', (.5, .006, .018), (0, s * .321, .18), m['status'], .002))
            k(geo.text('KINETIC  WR5', (0, s * .3215, .128), m['label'], .036, (math.pi / 2, 0, 0 if s < 0 else math.pi)))
            k(geo.box('vent', (.12, .006, .04), (-s * .3, s * .3205, .13), m['black'], .001))
            for i in range(6):
                k(geo.box('louvre', (.11, .004, .003), (-s * .3, s * .324, .115 + i * .006), m['steel'], 0))
        k(geo.box('face_light', (.006, .3, .018), (.451, 0, .18), m['status'], .002))
        for x, y in ((.42, -.29), (-.42, .29)):                        # safety scanners on opposite corners
            k(geo.cyl('scanner', (x, y, .092), (x, y, .148), .052, m['black'], 40, .006))
            k(geo.cyl('scanner_window', (x, y, .106), (x, y, .134), .0535, m['glass'], 40, 0))
            k(geo.cyl('scanner_cap', (x, y, .148), (x, y, .162), .054, m['safety'], 40, .004))
        k(geo.box('camera_bar', (.008, .12, .03), (.453, 0, .13), m['glass'], .003))
        k(geo.cyl('estop_base', (-.454, .18, .17), (-.462, .18, .17), .035, m['safety'], 28, .002))
        k(geo.cyl('estop', (-.462, .18, .17), (-.485, .18, .17), .024, m['red'], 28, .006))
        k(geo.cyl('lift_plate', (0, 0, .262), (0, 0, .3), .27, m['alu'], 56, .008))
        for i in range(8):
            a = i * math.tau / 8
            k(geo.cyl('plate_screw', (.22 * math.cos(a), .22 * math.sin(a), .3), (.22 * math.cos(a), .22 * math.sin(a), .304), .011, m['black'], 12, .001))
        for x, y in ((.2, .2), (-.2, .2), (.2, -.2), (-.2, -.2)):
            k(geo.box('lift_pad', (.09, .09, .016), (x, y, .316), m['rubber'], .004))
        for s in (-1, 1):                                              # drive wheels
            hub = geo.empty('wheel', (0, s * TRACK / 2, WHEEL_R), self.root)
            self.keep(geo.cyl('tyre', (0, s * (TRACK / 2 - .025), WHEEL_R), (0, s * (TRACK / 2 + .025), WHEEL_R), WHEEL_R, m['rubber'], 48, .008), hub)
            self.keep(geo.cyl('hub_face', (0, s * (TRACK / 2 + .025), WHEEL_R), (0, s * (TRACK / 2 + .031), WHEEL_R), .05, m['alu'], 32, .002), hub)
            for i in range(5):
                a = i * math.tau / 5
                self.keep(geo.cyl('hub_screw', (.032 * math.cos(a), s * (TRACK / 2 + .03), WHEEL_R + .032 * math.sin(a)),
                                  (.032 * math.cos(a), s * (TRACK / 2 + .035), WHEEL_R + .032 * math.sin(a)), .007, m['black'], 10, 0), hub)
            self.wheels.append(hub)
            for x in (-.34, .34):
                self.keep(geo.cyl('caster', (x, s * .2 - .016, .032), (x, s * .2 + .016, .032), .032, m['rubber'], 24, .004), self.root)

    def _pod(self, m, house):
        k = lambda o: self.keep(o, self.pod)
        h = HALF_POD - .025
        for x in (-h, h):
            for y in (-h, h):
                k(geo.box('pod_leg', (.045, .045, 2.14), (x, y, 1.105), m['pod_steel'], .006))
                k(geo.box('pod_foot', (.07, .07, .012), (x, y, .04), m['black'], .002))
        for i, z in enumerate((.335, .82, 1.3, 1.78, 2.16)):
            k(geo.box('pod_deck', (1.0, 1.0, .022), (0, 0, z), m['pod_steel'] if i == 0 else m['ply'], .004))
            for s in (-1, 1):
                k(geo.box('pod_lip', (1.0, .016, .055), (0, s * .492, z + .022), m['pod_steel'], .003))
        for z, top in ((.335, .82), (.82, 1.3), (1.3, 1.78), (1.78, 2.16)):
            for s in (-1, 1):
                if s < 0:
                    k(geo.box('divider', (.95, .012, top - z - .03), (0, 0, (z + top) / 2), m['ply'], .002))
                for x in (-.31, 0, .31):
                    height = R.uniform(.16, min(.34, top - z - .08))
                    if R.random() < .45:
                        k(geo.box('tote', (.27, .4, height), (x, s * .25, z + .013 + height / 2), m['tote'], .03))
                        k(geo.box('tote_label', (.09, .003, .045), (x, s * .452, z + .013 + height * .55), m['label'], 0))
                    else:
                        house.carton((.25, R.uniform(.3, .4), height), (x, s * .25, z + .013 + height / 2), R.gauss(0, .06), 'load', self.pod)

    def at(self, t):
        x, v, a = motion(t)
        self.root.location = (x, 0, 0)
        stop = DETECT_T + REACTION + SPEED / DECEL
        rock = math.radians(.35) * -a / DECEL if t < stop else math.radians(-.3) * math.exp(-(t - stop) * 5) * math.cos((t - stop) * 14)
        self.deck.rotation_euler = (0, rock if t > DETECT_T + REACTION else 0, 0)
        for hub in self.wheels:                                        # turn about the axle through the hub
            hub.rotation_euler = (0, x / WHEEL_R, 0)                     # the empty sits on the axle
        colour = (.05, 1, .25) if t < DETECT_T else (1, .42, .0) if v > 0 else (1, .03, .02)
        bsdf = self.m['status'].node_tree.nodes['Principled BSDF']
        bsdf.inputs['Emission Color'].default_value = (*colour, 1)
        bsdf.inputs['Base Color'].default_value = (*(c * .4 for c in colour), 1)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        _meshes.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(floor=M.scanned('concrete_floor_worn_001', 2.6, value=.8, rough=(.18, .65), bump=.5), sheet=M.scanned('box_profile_metal_sheet', 2.2, metallic=.4, value=1.5, saturation=0),
                    structure=M.scanned('blue_metal_plate', 1.2, tint=(.55, .6, .62), metallic=.4), wood=noisy('pallet_wood', (.36, .22, .1), (.19, .11, .05), .75, .15),
                    card=noisy('cardboard', (.36, .22, .095), (.29, .17, .07), .82), tape=plain('tape', (.16, .09, .03), .24), label=plain('label', (.72, .72, .68), .55),
                    ply=noisy('plywood', (.5, .35, .18), (.38, .25, .12), .6, .3), rack_blue=M.paint('rack_blue', (.012, .05, .17), .42), rack_orange=M.paint('rack_orange', (.72, .16, .006), .42),
                    yellow=M.paint('safety_yellow', (.7, .42, .008), .45, wear=1), black=M.paint('black_paint', (.012, .012, .013), .45, wear=.5),
                    graphite=M.paint('graphite', (.035, .038, .042), .34, wear=.5), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.5),
                    safety=M.paint('scanner_yellow', (.75, .5, .01), .35), red=M.paint('estop_red', (.45, .012, .008), .35), pod_steel=M.paint('pod_grey', (.23, .25, .27), .4),
                    tote=M.paint('tote_blue', (.012, .07, .2), .36, wear=.3), alu=M.metal('aluminium', (.55, .56, .57), .36), steel=M.metal('stainless', (.5, .51, .5), .3),
                    rubber=plain('rubber', (.012, .012, .013), .75), glass=plain('dark_glass', (.008, .01, .016), .04), scuff=plain('scuff', (.03, .03, .032), .3, alpha=.08),
                    tube=plain('tube', (1, 1, 1), .4, emit=(1, .97, .92), strength=6), status=plain('status_light', (.02, .4, .1), .3, emit=(.05, 1, .25), strength=5))
        self.mats = mats
        self.house = Warehouse(mats)
        self.robot = Robot(mats, self.house)
        self.house.carton((.5, .42, .36), (0, -.04, .18), math.radians(24), 'fallen')
        self.house.carton((.34, .26, .2), (.42, .34, .1), math.radians(-40), 'fallen')
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .03
        world = s.world = bpy.data.worlds.new('indoor')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.35, .38, .42, 1), .8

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
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .02, True, 'OPENIMAGEDENOISE'
        c.sample_clamp_indirect = 4
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', .3))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


T_STILL = 5.0
END = motion(DURATION)[0]


def shots():
    """name: eye, target, lens, f-stop, time."""
    mid = motion(1.0)[0]
    return {
        'aisle': ((END + 4.2, -.55, 1.75), (END - .5, .05, .75), 30, None, T_STILL),
        'stopped': ((END + 1.75, -1.0, .85), (END + .55, .05, .42), 30, 4.0, T_STILL),
        'robot': ((mid + 1.25, -1.02, .42), (mid + .05, -.1, .24), 38, 5.6, 1.0),
        'pod': ((mid + 2.3, -1.05, 1.45), (mid, .02, 1.02), 34, 5.6, 1.0),
        'above': ((END - 3.6, .35, 4.4), (END + .9, 0, .35), 32, None, T_STILL),
    }


def motion_frames():
    """6 s: the camera waits beyond the carton and eases lower as the robot arrives and stops."""
    n = int(DURATION * FPS)
    for f in range(n):
        s = f / (n - 1)
        s = s * s * (3 - 2 * s)
        t = f / FPS
        x = motion(t)[0]
        eye = V((END + 3.9, -.8, 1.55)).lerp(V((END + 2.7, -1.0, 1.05)), s)
        look = V((x * .75, 0, .75)).lerp(V((END + .55, 0, .6)), s)
        yield f, t, tuple(eye), tuple(look), 30


def bounds(objects):
    pts = [o.matrix_world @ V(c) for o in objects for c in o.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def qa(sc):
    """Stopping distance, tipping margin, clearances from bounding boxes at 24 Hz and the camera's view."""
    moving = [o for o in sc.s.objects if o.type == 'MESH' and o.get('machine')]
    carton = [o for o in sc.s.objects if o.type == 'MESH' and o.name.split('.')[0] == 'fallen']
    racks = [o for o in sc.s.objects if o.type == 'MESH' and o.name.split('.')[0] in ('upright', 'guard', 'beam', 'stock')]
    sc.at(0)
    near_face = {s: min((abs((o.matrix_world @ V(c)).y) for o in racks for c in o.bound_box if s * (o.matrix_world @ V(c)).y > 0), default=9) for s in (-1, 1)}
    gap, side, wheels, blocked, travel = [], [], [], [], []
    for f in range(int(DURATION * FPS) + 1):
        sc.at(f / FPS)
        lo, hi = bounds(moving)
        gap.append(bounds(carton)[0][0] - hi[0])
        side.append(min(near_face[-1] + lo[1], near_face[1] - hi[1]))
        wheels += [min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in moving if o.name.split('.')[0] in ('tyre', 'caster')]
        travel.append(motion(f / FPS)[0])
    for f, t, eye, look, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, look, lens)
        target = V((motion(t)[0] + .52, 0, .75))
        d = target - V(eye)
        if d.length > .3:
            ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), V(eye), d.normalized(), distance=d.length - .1)
            if ok and not obj.get('machine'):
                blocked.append((f, obj.name))
    total = sum(m for m, _ in MASS.values())
    height = sum(m * h for m, h in MASS.values()) / total
    braking = SPEED * REACTION + SPEED**2 / (2 * DECEL)
    return dict(seconds=DURATION, speed_m_s=SPEED, deceleration_m_s2=DECEL, reaction_s=REACTION, protective_field_m=FIELD,
                stopping_distance_m=round(braking, 3), remaining_gap_to_carton_m=round(min(gap), 3),
                side_clearance_to_rack_m=round(min(side), 3), wheel_lowest_point_mm=[round(min(wheels) * 1000, 2), round(max(wheels) * 1000, 2)],
                combined_centre_of_mass_m=round(height, 2), tipping_deceleration_m_s2=round(9.81 * (HALF_POD - .025) / height, 2),
                camera_frames_load_blocked=len(blocked), blocked_by=sorted({n for _, n in blocked}),
                assumed_masses_kg={k: v[0] for k, v in MASS.items()},
                method='scripted braking, bounding boxes and a static tipping estimate; no physics simulation, scanner model or control software')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-amr.json', 'w'), indent=1)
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
        sc.engine(*((1920, 1080, 144) if full else (640, 360, 40)))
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
