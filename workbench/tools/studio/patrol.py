"""Four jobs on two existing machines: the quadruped of quadruped.py reading an instrument in a data hall and in an
outdoor substation, and the under-ride base of amr.py as a hospital courier and a station floor scrubber.
Metres, z up; both robots travel along +x.
  blender -b -P workbench/tools/studio/patrol.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]
with SCENE=serverroom|substation|hospital|cleaning in the environment."""
import json
import math
import os
import random
import sys
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import amr as A, cell, geo, materials as M, quadruped as Q  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

FPS = 24


def env_light(s, sky, turn, strength):
    world = s.world = bpy.data.worlds.new('sky')
    world.use_nodes = True
    N, L = world.node_tree.nodes, world.node_tree.links
    env, mapping, tc = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeMapping'), N.new('ShaderNodeTexCoord')
    env.image = bpy.data.images.load(f'{M.LIB}/{sky}/env.hdr')
    mapping.inputs['Rotation'].default_value = (0, 0, math.radians(turn))
    L.new(tc.outputs['Generated'], mapping.inputs[0])
    L.new(mapping.outputs[0], env.inputs[0])
    L.new(env.outputs[0], N['Background'].inputs[0])
    N['Background'].inputs[1].default_value = strength


def dial(m, c, unit, full, reading, step):
    """A 166 mm dial facing -x: ticks over 270 degrees, needle at reading."""
    geo.cyl('gauge_case', c, (c.x + .06, c.y, c.z), .095, m['steel'], 64, .006)
    geo.cyl('gauge_face', (c.x - .002, c.y, c.z), c, .083, m['dial'], 64, 0)
    for i in range(51):
        a = math.radians(225 - i * 5.4)
        r0 = .063 if i % 10 == 0 else .068 if i % 5 == 0 else .072
        mid = (r0 + .078) / 2
        o = box('tick', (.0006, .078 - r0, .0027 if i % 10 == 0 else .001), (0, 0, 0), m['black'], 0)
        o.matrix_world = Matrix.Translation((c.x - .0028, c.y - mid * math.cos(a), c.z + mid * math.sin(a))) @ Matrix.Rotation(a, 4, 'X').inverted()
        if i % 10 == 0:
            geo.text(str(i // 10 * step), (c.x - .003, c.y - .048 * math.cos(a), c.z + .048 * math.sin(a)), m['black'], .012, (math.pi / 2, 0, -math.pi / 2))
    geo.text(unit, (c.x - .003, c.y, c.z - .032), m['black'], .013, (math.pi / 2, 0, -math.pi / 2))
    a = math.radians(225 - reading / full * 270)
    geo.cyl('needle', (c.x - .005, c.y, c.z), (c.x - .005, c.y - .068 * math.cos(a), c.z + .068 * math.sin(a)), .0018, m['pipe_red'], 10, 0)
    geo.cyl('needle_hub', (c.x - .008, c.y, c.z), (c.x - .002, c.y, c.z), .008, m['black'], 20, .001)


# ---------------------------------------------------------------- the quadruped's rounds
class Patrol(Q.Scene):
    EXPOSURE = .2

    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        A._meshes.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        m = self.mats = dict(graphite=M.paint('graphite', (.04, .044, .05), .34, wear=.6), orange=M.paint('orange_paint', (.75, .17, .008), .32, wear=.8),
                             black=plain('black', (.012, .012, .014), .4), rubber=plain('rubber', (.016, .016, .018), .75), alu=M.metal('aluminium', (.55, .56, .57), .34),
                             steel=M.metal('stainless', (.45, .46, .46), .34, grime=.4), glass=plain('dark_glass', (.008, .012, .02), .03),
                             glow=plain('glow', (1, 1, 1), .3, emit=(1, .97, .92), strength=5), dial=plain('dial', (.75, .75, .72), .3),
                             pipe_red=M.paint('needle_red', (.3, .018, .012), .45), yellow=M.paint('safety_yellow', (.7, .42, .008), .45, wear=1))
        nose = Q.body(Q.DURATION) @ V((.354, 0, .022))
        self.gauge = nose + Q.body(Q.DURATION).to_quaternion() @ X * .62
        os.environ.setdefault('EXPOSURE', str(self.EXPOSURE))
        self.set(m, self.gauge)
        self.robot = Q.Robot(m)
        area('face', (self.gauge.x - .6, -.5, 1.4), 5, .3, tuple(self.gauge))
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .01

    def shots(self):
        mid, end = Q.travel(2.2), Q.travel(Q.DURATION)
        nose = Q.body(Q.DURATION) @ V((.358, 0, .022))
        return {'walk': ((mid + 1.35, -1.05, .62), (mid - .02, 0, .36), 40, 5.6, 2.2),
                'reading': ((end - 1.3, -1.08, 1.05), (end + .35, -.02, .55), 36, 5.6, Q.DURATION),
                'site': (self.SITE[0], self.SITE[1], self.SITE[2], None, 3.0),
                'robot_camera': (tuple(nose), tuple(self.gauge), 50, None, Q.DURATION)}


class ServerRoom(Patrol):
    EXPOSURE = .25
    SITE = ((-2.6, -.8, 1.75), (2.2, .1, .7), 26)

    def set(self, m, gauge):
        R, part = random.Random(11), A.part
        plain = M.plain
        tile = A.noisy('floor_tile', (.34, .36, .37), (.29, .31, .32), .32, .6)
        cab = M.paint('cabinet_black', (.014, .015, .018), .38, wear=.15, grime=.2)
        face = M.metal('server_face', (.16, .17, .18), .42, grime=.2)
        dark, hole = plain('vent_dark', (.004, .004, .005), .6), plain('tile_hole', (.01, .01, .012), .7)
        leds = [plain('led_g', (0, .2, .03), .3, emit=(.05, 1, .25), strength=7), plain('led_b', (0, .05, .2), .3, emit=(.1, .45, 1), strength=7),
                plain('led_a', (.2, .08, 0), .3, emit=(1, .42, .02), strength=9)]
        wall = M.paint('wall_white', (.55, .57, .58), .6, wear=.05, grime=.15)
        tray = M.paint('fibre_yellow', (.75, .45, .005), .4, wear=.2)
        part('subfloor', (16, 6, .05), (2, 0, -.056), dark, 0)
        for i in range(-14, 22):
            for j in range(-4, 4):
                x, y = i * .6 + .3, j * .6 + .3
                part('tile', (.594, .594, .03), (x, y, -.015), tile, .002)
                if abs(y) < .5 or abs(y) > 1.4:
                    continue
                for a in range(9):                                           # perforated tiles in front of the racks
                    for b in range(9):
                        part('hole', (.026, .026, .001), (x - .22 + a * .055, y - .22 + b * .055, .0002), hole, 0)
        end = gauge.x + .07
        for side in (-1, 1):
            front = side * 1.3
            for i in range(-9, 12):
                x = end - .34 - (11 - i) * .61
                if x < -5:
                    continue
                y = front + side * .5
                part('rack_back', (.6, .03, 2.1), (x, front + side * .99, 1.05), cab, .004)
                for dx in (-.29, .29):
                    part('rack_side', (.02, 1.0, 2.1), (x + dx, y, 1.05), cab, .003)
                    part('rack_post', (.028, .012, 2.0), (x + dx * .9, front + side * .004, 1.05), face, .002)
                part('rack_top', (.6, 1.0, .06), (x, y, 2.12), cab, .006)
                part('rack_plinth', (.6, 1.0, .08), (x, y, .04), cab, .004)
                z = .1
                while z < 2.0:
                    u = R.choice((1, 1, 1, 2, 2, 4))
                    h = u * .045
                    if z + h > 2.04:
                        break
                    if R.random() < .12:
                        part('blank', (.5, .008, h - .004), (x, front + side * .03, z + h / 2), cab, .001)
                    else:
                        part('server', (.5, .03, h - .004), (x, front + side * .04, z + h / 2), face, .002)
                        for k in range(u * 2 if u > 1 else 1):
                            zz = z + h * (k + .5) / (u * 2 if u > 1 else 1)
                            for c in range(9):
                                part('vent', (.019, .004, .012), (x - .17 + c * .027, front + side * .024, zz), dark, 0)
                        for c in range(3):
                            part('led', (.006, .003, .006), (x + .17 + c * .022, front + side * .023, z + h * .5), leds[0 if R.random() < .62 else 1] if R.random() < .96 else leds[2], 0)
                        part('ear', (.02, .006, h - .006), (x - .24, front + side * .022, z + h / 2), m['steel'], 0)
                    z += h
                geo.text(f'{"A" if side < 0 else "B"}{i + 10:02}', (x, front - side * .004, 2.12), m['glow'], .035, (math.pi / 2, 0, 0 if side > 0 else math.pi))
            part('tray', (13, .24, .03), (end - 6.5, side * 1.55, 2.45), tray, .004)
            for k in range(6):
                geo.cyl('cable', (end - 13, side * (1.47 + k * .032), 2.48), (end, side * (1.47 + k * .032), 2.48), .011, tray if k % 3 else m['black'], 8, 0)
            part('side_wall', (16, .1, 3.2), (2, side * 2.95, 1.6), wall, 0)
        # containment doors at the end of the aisle, the pressure gauge on the middle mullion
        for s in (-1, 1):
            part('door', (.05, .58, 2.1), (end + .06, s * .42, 1.05), wall, .006)
            part('window', (.012, .34, .8), (end + .03, s * .42, 1.45), m['glass'], .004)
            geo.cyl('handle', (end, s * .16, .95), (end, s * .16, 1.15), .012, m['steel'], 12, .002)
        part('mullion', (.07, .24, 2.1), (end + .045, 0, 1.05), cab, .006)
        for sy in (-1, 1):                                              # the doorway is set back from the rack fronts
            part('reveal', (.62, .03, 2.2), (end + .36, sy * .73, 1.1), cab, .004)
            part('jamb', (.09, .66, 2.2), (end + .68, sy * 1.05, 1.1), cab, .006)
        part('lintel', (.09, 2.6, .5), (end + .05, 0, 2.35), cab, .006)
        geo.text('COLD AISLE 3', (end - .002, 0, 2.28), m['glow'], .09, (math.pi / 2, 0, -math.pi / 2))
        dial(m, gauge, 'Pa', 50, 18, 10)
        geo.text('AISLE PRESSURE', (end + .006, 0, gauge.z + .13), m['glow'], .017, (math.pi / 2, 0, -math.pi / 2))
        for i in range(-2, 4):
            x = i * 1.8
            part('fitting', (1.1, .14, .05), (x, 0, 2.86), cab, .006)
            part('diffuser', (1.06, .1, .006), (x, 0, 2.832), m['glow'], 0)
            area('bay', (x, 0, 2.8), 38, .9, (x, 0, 0), (.9, .95, 1))
        part('ceiling', (16, 6, .05), (2, 0, 2.93), wall, 0)
        area('fill', (1.0, -1.1, 1.8), 8, .6, (2.4, 0, .4))
        env_light(self.s, 'empty_warehouse_01', 0, .08)


class Substation(Patrol):
    EXPOSURE = -.25
    SITE = ((-2.9, -2.6, 1.7), (2.2, 1.2, .85), 28)

    def set(self, m, gauge):
        R, part = random.Random(23), A.part
        gravel = M.scanned('sandy_gravel_02', 1.6, value=.62, saturation=.12, rough=(.6, .95), bump=1.0)
        path = M.scanned('concrete_floor_worn_001', 1.5, value=1.35, saturation=.4, rough=(.55, .85))
        porcelain = M.plain('porcelain_brown', (.09, .028, .012), .12)
        grey = M.paint('transformer_grey', (.24, .27, .29), .38, wear=.4, grime=.8)
        galv = M.metal('galvanised', (.42, .44, .45), .45, grime=.6)
        conductor = M.metal('conductor', (.5, .5, .5), .35)
        slab('ground', -40, 45, -30, 40, gravel, z=-.012)
        for i in range(-10, 9):
            x = i * .9
            if x < gauge.x + .1:
                part('path_slab', (.892, 1.25, .04), (x, 0, -.02), path, .006)
        for _ in range(2600):                                                   # loose stones beside the path
            x, y = R.uniform(-3.5, 7), R.choice((-1, 1)) * (R.uniform(.66, 2.2) ** 1.0)
            r = R.uniform(.008, .026)
            part('stone%d' % R.randrange(3), (r * 1.6, r * 1.2, r), (x, y, -.012 + r * .3), gravel, r * .3, R.uniform(0, 3))

        def insulator(at, height, radius=.07, sheds=9):
            x, y, z = at
            profile = [(radius * .45, 0)]
            for i in range(sheds):
                h = height * i / sheds
                profile += [(radius * .42, h + height / sheds * .15), (radius, h + height / sheds * .4), (radius * .95, h + height / sheds * .55), (radius * .42, h + height / sheds * .75)]
            profile += [(radius * .45, height)]
            geo.lathe('insulator', (x, y, z), Z, profile, porcelain, 32, bevel=.001)
            geo.cyl('cap', (x, y, z + height), (x, y, z + height + .06), radius * .55, galv, 24, .006)
            return V((x, y, z + height + .06))

        def wire(a, b, sag, r=.012):
            a, b = V(a), V(b)
            geo.tube('conductor', [a.lerp(b, i / 8) - Z * sag * 4 * (i / 8) * (1 - i / 8) for i in range(9)], r, conductor, 8)

        # the transformer: tank, radiators, conservator, three bushings
        tx, ty = 2.9, 3.6
        part('plinth', (2.6, 1.8, .18), (tx, ty, .08), path, .02)
        part('tank', (1.9, 1.15, 1.55), (tx, ty, .95), grey, .05)
        part('lid', (1.98, 1.23, .07), (tx, ty, 1.76), grey, .02)
        for k in range(22):
            x = tx - .85 + k * .081
            part('fin', (.014, .34, 1.25), (x, ty - .78, .95), grey, .004)
        for z in (.4, 1.5):
            geo.cyl('header', (tx - .9, ty - .68, z), (tx + .9, ty - .68, z), .04, grey, 20, .004)
        geo.cyl('conservator', (tx - .7, ty + .2, 2.35), (tx + .7, ty + .2, 2.35), .24, grey, 48, .02)
        for x in (-.55, .55):
            part('conservator_leg', (.08, .08, .4), (tx + x, ty + .2, 1.95), galv, .008)
        tops = [insulator((tx + dx, ty - .25, 1.8), .75, .11, 11) for dx in (-.6, 0, .6)]
        # a gantry with post insulators and a tubular busbar behind the path
        bus = []
        for x in (-3.6, -1.4, .8, 5.4, 7.6):
            for y in (2.45,):
                part('footing', (.42, .42, .14), (x, y, .06), path, .02)
                for dx, dy in ((-.1, -.1), (.1, -.1), (-.1, .1), (.1, .1)):
                    part('leg', (.035, .035, 1.7), (x + dx, y + dy, .95), galv, .003)
                for k in range(5):
                    z = .25 + k * .33
                    for dy in (-.1, .1):
                        geo.cyl('lattice', (x - .1, y + dy, z), (x + .1, y + dy, z + .33), .008, galv, 6, 0)
                part('cap_plate', (.3, .3, .03), (x, y, 1.82), galv, .004)
                bus.append(insulator((x, y, 1.84), .62, .085, 10))
        geo.cyl('busbar', bus[0] - X * .4, bus[-1] + X * .4, .034, conductor, 20, .004)
        for i, top in enumerate(tops):
            wire(top, (tx + (i - 1) * .6, 2.45, bus[0].z), .18)
        far = []
        for x in range(-12, 19, 5):
            for dz in (0, 1):
                part('mast', (.14, .14, 5.2), (x, 8.5 + dz * 1.6, 2.6), galv, .01)
            part('crossarm', (.12, 2.0, .12), (x, 9.3, 5.15), galv, .01)
            far.append(x)
        for a, b in zip(far, far[1:]):
            for y in (8.5, 9.3, 10.1):
                wire((a, y, 5.0), (b, y, 5.0), .35, .016)
        for x in [i * .16 - 14 for i in range(210)]:                              # palisade fence
            part('pale', (.04, .012, 2.1), (x, 11.5, 1.05), galv, .002)
        for z in (.35, 1.75):
            part('rail', (34, .04, .06), (2.8, 11.53, z), galv, .004)
        # the breaker cabinet the robot reads, at the end of the path
        cx = gauge.x + .06
        part('cab_footing', (.55, .95, .12), (cx + .2, 0, .04), path, .02)
        part('cabinet', (.34, .78, .95), (cx + .19, 0, .575), grey, .025)
        part('cab_roof', (.46, .88, .05), (cx + .17, 0, 1.075), grey, .012)
        for s in (-1, 1):
            part('door_edge', (.008, .01, .86), (cx + .018, s * .36, .575), m['black'], .001)
        part('door_seam', (.008, .008, .86), (cx + .018, .18, .575), m['black'], .001)
        part('latch', (.02, .03, .1), (cx + .012, .22, .6), m['black'], .004)
        part('plate', (.006, .24, .08), (cx + .016, -.18, .93), m['yellow'], .001)
        geo.text('CB-2  SF6', (cx + .011, -.18, .93), m['black'], .036, (math.pi / 2, 0, -math.pi / 2))
        dial(m, gauge, 'bar', 10, 6.3, 2)
        for i, y in enumerate((-.34, 0, .34)):                                     # breaker poles behind the cabinet
            part('pole_post', (.1, .1, 1.5), (cx + .75, y * 2.2, .75), galv, .008)
            insulator((cx + .75, y * 2.2, 1.5), .55, .08, 8)
            wire((cx + .75, y * 2.2, 2.11), (cx + .75 - .1, 2.45, bus[0].z), .1)
        sun = bpy.data.lights.new('sun', 'SUN')
        sun.energy, sun.angle, sun.color = 2.6, math.radians(.6), (1, .93, .84)
        link('sun', sun).rotation_euler = (math.radians(46), math.radians(-24), 0)
        env_light(self.s, 'meadow_2', 40, .55)


# ---------------------------------------------------------------- the mobile base at work
def keep_box(robot, name, size, at, mat, bevel=.01):
    return robot.keep(geo.box(name, size, at, mat, bevel), robot.pod)


def rounded(robot, name, size, at, mat, radius):
    o = keep_box(robot, name, size, at, mat, 0)
    mod = o.modifiers.new('round', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = radius, 10, 'NONE'
    for p in o.data.polygons:
        p.use_smooth = True
    mod.harden_normals = True
    return o


class Courier(A.Robot):
    def _pod(self, m, house):
        keep = lambda o: self.keep(o, self.pod)
        rounded(self, 'cabinet', (.82, .6, .86), (-.01, 0, .76), m['shell'], .07)
        keep_box(self, 'crown', (.78, .58, .05), (-.01, 0, 1.21), m['orange'], .02)
        keep_box(self, 'waist', (.826, .606, .025), (-.01, 0, .36), m['orange'], .006)
        for s in (-1, 1):
            for i, (z, h) in enumerate(((.5, .2), (.72, .2), (.99, .3))):
                keep_box(self, 'gap', (.62, .004, h), (-.01, s * .302, z), m['black'], .001)
                keep_box(self, 'drawer', (.6, .012, h - .016), (-.01, s * .303, z), m['shell'], .004)
                keep_box(self, 'pull', (.22, .012, .018), (-.01, s * .313, z + h / 2 - .045), m['steel'], .004)
                keep_box(self, 'lock', (.014, .006, .014), (.24, s * .311, z), m['status'], .002)
            keep(geo.text('PHARMACY  07', (-.01, s * .311, .99), m['black'], .038, (math.pi / 2, 0, 0 if s < 0 else math.pi)))
        keep_box(self, 'screen_bezel', (.02, .3, .19), (.405, 0, .99), m['black'], .008)
        keep_box(self, 'screen', (.006, .26, .15), (.416, 0, .99), m['screen'], .002)
        keep(geo.text('TO WARD 4B', (.4205, 0, 1.0), m['ink'], .028, (math.pi / 2, 0, math.pi / 2)))
        keep_box(self, 'depth_camera', (.015, .14, .04), (.405, 0, 1.15), m['glass'], .006)
        keep(geo.cyl('mast', (-.25, 0, 1.23), (-.25, 0, 1.33), .012, m['black'], 16, .002))
        keep(geo.cyl('lidar', (-.25, 0, 1.33), (-.25, 0, 1.39), .055, m['black'], 40, .006))
        keep(geo.cyl('lidar_ring', (-.25, 0, 1.345), (-.25, 0, 1.365), .056, m['status'], 40, 0))


class Scrubber(A.Robot):
    def _pod(self, m, house):
        keep = lambda o: self.keep(o, self.pod)
        rounded(self, 'tank', (.72, .58, .4), (-.08, 0, .52), m['shell'], .14)
        keep_box(self, 'tank_band', (.73, .59, .04), (-.08, 0, .4), m['orange'], .012)
        keep(geo.cyl('filler', (-.25, 0, .71), (-.25, 0, .75), .07, m['black'], 40, .008))
        rounded(self, 'head', (.2, .44, .24), (.3, 0, .82), m['graphite'], .08)
        keep_box(self, 'face', (.008, .34, .09), (.402, 0, .84), m['glass'], .003)
        keep_box(self, 'eyes', (.004, .2, .012), (.407, 0, .84), m['status'], .001)
        keep_box(self, 'neck', (.1, .22, .12), (.27, 0, .72), m['graphite'], .03)
        keep(geo.cyl('beacon', (-.36, .18, .72), (-.36, .18, .8), .035, m['safety'], 32, .012))
        for s in (-1, 1):
            keep(geo.text('KINETIC  FS2', (-.08, s * .2915, .55), m['black'], .05, (math.pi / 2, 0, 0 if s < 0 else math.pi)))
        keep(geo.tube('vacuum_hose', [(-.42, .12, .6), (-.52, .18, .42), (-.55, .2, .2), (-.57, .14, .07)], .028, m['rubber'], 14))
        keep_box(self, 'brush_deck', (.3, .74, .075), (.6, 0, .105), m['graphite'], .03)
        keep_box(self, 'brush_arm', (.14, .2, .04), (.45, 0, .11), m['graphite'], .012)
        self.brushes = []
        for s in (-1, 1):
            hub = geo.empty('brush', (.6, s * .19, .04), self.pod)
            bpy.context.view_layer.update()
            self.keep(geo.cyl('brush_disc', (.6, s * .19, .032), (.6, s * .19, .064), .18, m['black'], 48, .006), hub)
            for ring, n in ((.165, 44), (.13, 34), (.09, 24)):
                for i in range(n):
                    a = i * math.tau / n
                    p = V((.6 + ring * math.cos(a), s * .19 + ring * math.sin(a), 0))
                    self.keep(geo.cyl('bristle', p + Z * .006, p + Z * .034, .0035, m['safety'], 6, 0), hub)
            self.brushes.append(hub)
        keep_box(self, 'squeegee_bar', (.05, .72, .05), (-.58, 0, .07), m['alu'], .012)
        keep_box(self, 'squeegee_blade', (.014, .76, .05), (-.595, 0, .03), m['rubber'], .004)
        keep_box(self, 'squeegee_arm', (.18, .06, .035), (-.5, 0, .095), m['graphite'], .008)


class Rounds(Stage):
    """The base cruises, sees something in its path and stops short of it."""
    WORLD = ((.6, .65, .72, 1), .25)
    SPEED, DECEL, FIELD, DETECT = .8, .5, 1.0, 3.4
    OBSTACLE_HALF = .3

    def build(self):
        A._meshes.clear()
        A.SPEED, A.DECEL, A.FIELD, A.DETECT_T = self.SPEED, self.DECEL, self.FIELD, self.DETECT
        A.X_DETECT = -self.OBSTACLE_HALF - self.FIELD - A.HALF_POD
        self.end = A.motion(A.DURATION)[0]
        plain = M.plain
        m = self.mats = dict(graphite=M.paint('graphite', (.035, .038, .042), .34, wear=.4), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.4),
                             black=M.paint('black_paint', (.012, .012, .013), .45, wear=.3), safety=M.paint('scanner_yellow', (.75, .5, .01), .35),
                             red=M.paint('estop_red', (.45, .012, .008), .35), shell=M.paint('shell_white', (.62, .63, .62), .24, wear=.2, grime=.2),
                             alu=M.metal('aluminium', (.55, .56, .57), .36), steel=M.metal('stainless', (.5, .51, .5), .3), rubber=plain('rubber', (.012, .012, .013), .75),
                             glass=plain('dark_glass', (.008, .01, .016), .04), label=plain('label', (.72, .72, .68), .55), ink=plain('ink', (1, 1, 1), .4, emit=(1, 1, 1), strength=2),
                             screen=plain('screen', (.01, .03, .06), .1, emit=(.02, .12, .25), strength=1), status=plain('status_light', (.02, .4, .1), .3, emit=(.05, 1, .25), strength=5),
                             lamp=plain('lamp', (1, 1, 1), .4, emit=(1, .98, .94), strength=5))
        before = set(bpy.data.objects)
        self.robot = self.MACHINE(m, None)
        bpy.context.view_layer.update()
        self.parts = [o for o in bpy.data.objects if o not in before and o.type in ('MESH', 'FONT')]
        before = set(bpy.data.objects)
        self.obstacle()
        bpy.context.view_layer.update()
        self.blocker = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        self.scenery(m)

    def pose(self, t):
        self.robot.at(t)

    def camera_at(self, s, t):
        s = ease(s)
        eye = V((self.end + 3.9, -.8, 1.6)).lerp(V((self.end + 2.75, -1.05, 1.2)), s)
        look = V((A.motion(t)[0] * .75, 0, .62)).lerp(V((self.end + .45, 0, .58)), s)
        return eye, look, 30

    def shots(self):
        mid = A.motion(1.4)[0]
        return {'arrive': ((mid + 2.7, -1.15, 1.35), (mid + .15, 0, .68), 33, 5.6, 1.4),
                'stopped': ((self.end + 2.9, -1.18, 1.65), (self.end + .6, .05, .62), 30, 5.6, 5.8),
                'detail': ((mid + 1.25, -.95, .5), (mid + .2, -.1, .3), 42, 4.0, 1.4)}

    def qa(self):
        names = {o.name.split('.')[0] for o in self.parts}
        gap, half, ground, hidden = [], [], [], []
        for f in range(int(A.DURATION * FPS) + 1):
            self.at(f / FPS)
            lo, hi = A.bounds([o for o in self.parts if o.type == 'MESH'])
            gap.append(A.bounds(self.blocker)[0][0] - hi[0])
            half.append(max(-lo[1], hi[1]))
            ground.append(min((o.matrix_world @ v.co).z for o in self.parts if o.type == 'MESH' for v in o.data.vertices))
        n = int(A.DURATION * FPS)
        for f in range(n):
            t = f / FPS
            eye, look, lens = self.camera_at(f / (n - 1), t)
            name = self.first_hit(eye, (A.motion(t)[0] + .3, -.28, .6), through=names, stop_short=.08)
            if name:
                hidden.append((f, name))
        return dict(seconds=A.DURATION, speed_m_s=self.SPEED, deceleration_m_s2=self.DECEL, reaction_s=A.REACTION, detection_field_m=self.FIELD,
                    stopping_distance_m=round(self.SPEED * A.REACTION + self.SPEED**2 / (2 * self.DECEL), 3), remaining_gap_m=round(min(gap), 3),
                    side_clearance_m=round(self.HALF_WIDTH - max(half), 3), lowest_point_mm=round(min(ground) * 1000, 2),
                    camera_frames_robot_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted braking and bounding boxes; no physics, sensor model or navigation software')


class Hospital(Rounds):
    MACHINE, HALF_WIDTH, EXPOSURE, OBSTACLE_HALF = Courier, 1.35, -.1, .42

    def obstacle(self):
        cell.prop(M.LIB + '/wheelchair_01/model.gltf', (0, .1, 0), 2.35)

    def scenery(self, m):
        R, part, w = random.Random(4), A.part, self.HALF_WIDTH
        vinyl = A.noisy('vinyl', (.36, .4, .4), (.31, .36, .37), .16, .25)
        border = A.noisy('vinyl_border', (.06, .17, .2), (.05, .14, .17), .2, .25)
        wall = M.paint('wall_cream', (.62, .6, .55), .55, wear=.05, grime=.15)
        guard = M.paint('wall_guard', (.12, .3, .32), .4, wear=.2)
        wood = A.noisy('door_wood', (.32, .18, .08), (.25, .13, .055), .35, .18)
        slab('floor', -14, 10, -w, w, vinyl)
        for s in (-1, 1):
            part('floor_border', (24, .16, .002), (-2, s * (w - .08), .001), border, 0)
            part('wall', (24, .12, 3.0), (-2, s * (w + .06), 1.5), wall, 0)
            part('skirting', (24, .02, .11), (-2, s * (w - .008), .055), border, .004)
            part('bumper_rail', (24, .03, .16), (-2, s * (w - .012), .36), guard, .01)
            geo.cyl('handrail', (-14, s * (w - .06), .92), (10, s * (w - .06), .92), .022, m['steel'], 16, .002)
            for i in range(30):
                part('rail_bracket', (.025, .05, .025), (-13.5 + i * .8, s * (w - .03), .9), m['steel'], .004)
            for i, x in enumerate((-9.2, -5.4, -1.6, 2.2, 5.8)):
                x += .9 if s < 0 else 0
                part('frame', (1.18, .02, 2.2), (x, s * (w - .004), 1.1), m['alu'], .006)
                part('door', (1.06, .02, 2.12), (x, s * (w - .01), 1.06), wood, .008)
                part('vision', (.18, .008, .7), (x + .22, s * (w - .023), 1.5), m['glass'], .002)
                part('lever', (.14, .03, .025), (x - .38, s * (w - .04), 1.02), m['steel'], .008)
                part('kick', (1.0, .006, .24), (x, s * (w - .022), .14), m['steel'], .002)
                part('room_sign', (.3, .012, .14), (x + .82, s * (w - .01), 1.62), border, .004)
                geo.text(f'4B-{12 + i * 2 + (s > 0)}', (x + .82, s * (w - .018), 1.62), m['label'], .06, (math.pi / 2, 0, 0 if s > 0 else math.pi))
                part('dispenser', (.12, .09, .26), (x - .86, s * (w - .05), 1.25), m['shell'], .03)
        part('end_wall', (.12, 2 * w + .2, 3.0), (10, 0, 1.5), wall, 0)
        part('back_wall', (.12, 2 * w + .2, 3.0), (-14, 0, 1.5), wall, 0)
        part('ceiling', (24, 2 * w + .2, .05), (-2, 0, 3.02), wall, 0)
        for i in range(-7, 5):
            x = i * 1.9
            part('panel_frame', (.64, .64, .012), (x, 0, 2.99), m['alu'], .002)
            part('panel', (.6, .6, .004), (x, 0, 2.982), m['lamp'], 0)
            area('ceiling_light', (x, 0, 2.94), 22, .6, (x, 0, 0), (1, .97, .93))
        part('sign', (.06, 1.1, .26), (-2.6, 0, 2.6), border, .012)
        geo.text('WARD 4B  >', (-2.565, 0, 2.6), m['label'], .11, (math.pi / 2, 0, math.pi / 2))
        for x in (-2.95, -2.25):
            geo.cyl('sign_rod', (-2.6, x + 2.6, 2.72), (-2.6, x + 2.6, 3.0), .008, m['steel'], 8, 0)


class Cleaning(Rounds):
    MACHINE, HALF_WIDTH, EXPOSURE, OBSTACLE_HALF, SPEED, DECEL = Scrubber, 2.4, -.15, .2, .6, .4

    def obstacle(self):
        case = M.paint('suitcase_blue', (.012, .05, .16), .3, wear=.6)
        box('suitcase', (.38, .24, .56), (0, .05, .33), case, .06)
        for dx in (-.14, .14):
            box('case_rib', (.03, .246, .52), (dx, .05, .33), case, .012)
        for dx in (-.07, .07):
            geo.cyl('case_handle_post', (dx, .05, .6), (dx, .05, .86), .01, self.mats['alu'], 12, .002)
        box('case_grip', (.19, .035, .035), (0, .05, .87), self.mats['black'], .012)
        for dx in (-.15, .15):
            for dy in (-.08, .08):
                geo.cyl('case_wheel', (dx, .045 + dy, .03), (dx, .055 + dy, .03), .03, self.mats['rubber'], 16, .004)

    def scenery(self, m):
        R, part = random.Random(9), A.part
        stone = A.noisy('terrazzo', (.3, .28, .25), (.22, .21, .2), .14, 2.5)
        band = A.noisy('terrazzo_dark', (.07, .065, .06), (.05, .048, .045), .14, 2.5)
        clad = A.noisy('cladding', (.4, .39, .36), (.33, .32, .3), .5, .5)
        metal = M.metal('brushed', (.5, .51, .52), .3, brushed=2)
        seat = M.paint('bench_wood', (.28, .13, .045), .4, wear=.4)
        slab('floor', -16, 14, -7, 7, stone)
        for x in range(-15, 14, 3):
            part('floor_band', (.18, 14, .001), (x + .4, 0, .0004), band, 0)
        for s in (-1, 1):
            part('floor_band', (30, .18, .001), (-1, s * 1.9, .0006), band, 0)
        for x in range(-12, 13, 4):
            for y in (-3.2, 2.9):
                geo.cyl('column', (x + 1.1, y, 0), (x + 1.1, y, 4.6), .24, clad, 40, .006)
                geo.cyl('column_base', (x + 1.1, y, 0), (x + 1.1, y, .16), .265, metal, 40, .006)
        for x in (-10.5, -6.5, 5.5, 9.5):
            for k in range(5):
                part('slat', (1.8, .075, .03), (x, 2.55 + k * .095, .45), seat, .008)
            for dx in (-.75, .75):
                part('bench_leg', (.05, .48, .43), (x + dx, 2.74, .215), metal, .01)
        for x in (-4.6, -3.7, -2.8, -1.9):                                       # ticket barriers
            part('barrier', (1.1, .2, .95), (x * 1.0, 4.3, .475), metal, .05)
            part('barrier_lamp', (.06, .16, .02), (x + .45, 4.3, .962), m['status'], .004)
        for x in range(-16, 15, 2):                                              # glazed back wall
            part('mullion', (.08, .1, 4.6), (x, 6.2, 2.3), metal, .008)
        for z in (1.1, 2.4, 3.7):
            part('transom', (30, .09, .06), (-1, 6.2, z), metal, .006)
        part('glazing', (30, .02, 4.6), (-1, 6.26, 2.3), M.plain('night_glass', (.012, .022, .035), .04), 0)
        part('far_wall', (.2, 14, 4.8), (-16, 0, 2.4), clad, 0)
        part('near_wall', (30, .2, 4.8), (-1, -7, 2.4), clad, 0)
        part('ceiling', (30, 14, .1), (-1, 0, 4.85), clad, 0)
        part('board', (.12, 2.6, .9), (-6.0, .2, 2.35), m['black'], .02)
        for i, line in enumerate(('17:42  Ahmedabad Central   P2', '17:55  Vadodara            P1', '18:10  Surat                P4', '18:24  Rajkot               P3')):
            geo.text(line, (-5.935, .2, 2.63 - i * .18), m['safety'] if i else m['ink'], .11, (math.pi / 2, 0, math.pi / 2))
        for x in range(-12, 13, 3):
            for y in (-2.0, 1.6):
                part('fitting', (1.4, .22, .05), (x, y, 4.76), metal, .008)
                part('tube', (1.34, .17, .008), (x, y, 4.73), m['lamp'], 0)
                area('hall_light', (x, y, 4.65), 75, 1.2, (x, y, 0), (1, .96, .9))
        area('window_fill', (-1, 5.6, 2.6), 60, 3.0, (-1, 0, .5), (.72, .82, 1))
        for _ in range(140):                                                      # litter and grit ahead of the brushes
            x, y = R.uniform(self.end - .2, 1.6), R.uniform(-1.5, 1.5)
            part('grit', (R.uniform(.006, .022), R.uniform(.004, .014), .002), (x, y, .001), band if R.random() < .7 else m['label'], 0, R.uniform(0, 3))
        self.grit = [o for o in bpy.data.objects if o.name.split('.')[0] == 'grit']
        self.start = A.motion(0)[0]
        self.wet = A.part('wet_film', (1, .74, .0006), (0, 0, .0012), M.plain('wet', (.08, .09, .1), .008, alpha=.2), 0)

    def pose(self, t):
        self.robot.at(t)
        x = A.motion(t)[0]
        back = x - .6
        a = self.start - .6
        self.wet.scale.x = max(1e-3, back - a)
        self.wet.location.x = (a + back) / 2
        for i, hub in enumerate(self.robot.brushes):
            hub.rotation_euler.z = (x - self.start) * (9 if i else -9)
        for o in self.grit:                                                       # swept up once the deck has passed over it
            gone = abs(o.location.y) < .37 and o.location.x < x + .6
            o.hide_render = o.hide_viewport = gone


ROUNDS = {'hospital': Hospital, 'cleaning': Cleaning}
PATROLS = {'serverroom': ServerRoom, 'substation': Substation}


def patrol(name):
    Q.HOSE_X = -50.0                                                              # no hose to step over on these rounds
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = PATROLS[name]()
    stats = {}
    if mode == 'qa':
        res = Q.qa(sc)
        for k in ('foot_clearance_over_hose_mm',):
            res.pop(k)
        json.dump(res, open(f'{out}/qa-{name}.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    frames = list(Q.motion_frames(sc))
    if mode in ('motion', 'peek'):
        sc.engine(*((1920, 1080, 64) if mode == 'motion' else (640, 360, 40)))
        n = len(frames)
        pick = None if mode == 'motion' else {0, n // 3, 2 * n // 3, n - 1}
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, n)
        for f, t, eye, look, lens in frames:
            if first <= f < last and (not pick or f in pick):
                sc.at(t)
                sc.aim(eye, look, lens, 4.0)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 144) if full else (640, 360, 48)))
        for shot, (eye, target, lens, fstop, t) in sc.shots().items():
            if rest and shot not in rest:
                continue
            sc.at(t)
            sc.aim(eye, target, lens, fstop)
            stats[shot] = sc.render(f'{out}/{shot}.png')
            print('RENDERED', shot, stats[shot], flush=True)
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)


if __name__ == '__main__':
    scene = os.environ.get('SCENE', 'serverroom')
    if scene in PATROLS:
        patrol(scene)
    else:
        run(ROUNDS[scene], scene, A.DURATION)
