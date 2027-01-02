"""Three jobs for heavy machines: the excavator of excavator.py loads a driverless dumper underground and clears
broken concrete, and the dumper backs to a quarry edge and tips. Metres, z up.
  blender -b -P workbench/tools/studio/heavy.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]
with SCENE=mine|rubble|haulage in the environment."""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import excavator as E, geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, rod, run, slab  # noqa: E402


def lump(name, mat, seed, jag=.45, squash=1.0):
    """A unit broken stone: a coarse sphere pushed about and left flat-shaded."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts:
        v.co *= 1 + jag * noise.noise(v.co * 1.7 + V((seed, 0, 0))) + jag * .5 * noise.noise(v.co * 4.1)
        v.co.z *= squash
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def shard(name, mat, seed):
    """A unit broken block: flat faces and sharp corners, as snapped concrete breaks."""
    R = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.7)
    for v in bm.verts:
        v.co += V((R.uniform(-.45, .45), R.uniform(-.45, .45), R.uniform(-.35, .35)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    for v in bm.verts:
        v.co += V((noise.noise(v.co * 2.6 + V((seed, 0, 0))), noise.noise(v.co * 2.6 + V((0, seed, 0))), noise.noise(v.co * 2.6 + V((0, 0, seed))))) * .17
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def sky(s, asset, turn, strength):
    N, L = s.world.node_tree.nodes, s.world.node_tree.links
    env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
    env.image = bpy.data.images.load(f'{M.LIB}/{asset}/env.hdr')
    mapping.inputs['Rotation'].default_value = (0, 0, math.radians(turn))
    L.new(tc.outputs['Generated'], mapping.inputs[0])
    L.new(mapping.outputs[0], env.inputs[0])
    L.new(env.outputs[0], N['Background'].inputs[0])
    N['Background'].inputs[1].default_value = strength


def plant_materials(soil, clod):
    plain = M.plain
    return dict(soil=soil, clod=clod,
                yellow=M.paint('plant_yellow', (.78, .38, .004), .34, wear=.8, grime=.9), dark=M.paint('dark_paint', (.018, .019, .021), .42, wear=.7),
                bucket=M.paint('bucket_paint', (.05, .045, .038), .55, wear=1.6, grime=1.2), track=M.metal('track_steel', (.09, .08, .07), .55, grime=1.2),
                steel=M.metal('pin_steel', (.35, .36, .37), .34, grime=.6), chrome=plain('chrome', (.7, .72, .74), .12, metallic=1.0),
                glass=plain('cab_glass', (.25, .34, .38), .02, transmission=1.0), glow=plain('glow', (1, 1, 1), .3, emit=(1, .95, .85), strength=3),
                amber=plain('amber', (.8, .25, .01), .2, emit=(1, .35, .02), strength=.8), white=plain('band', (.7, .7, .68), .5),
                rubber=plain('tyre', (.014, .014, .015), .82), red=plain('tail', (.3, .005, .002), .2, emit=(1, .02, .01), strength=2))


class Dumper:
    """A driverless four-wheel dumper, nose toward +x, its body hinged at the tail."""
    R, HALF_TRACK, HINGE_X, FLOOR, RIM, LENGTH, HALF_W = .44, .74, -1.12, .98, 1.4, 1.75, .74

    def __init__(self, m):
        self.root = geo.empty('dumper', (0, 0, 0))
        self.parts = []

        def add(o, parent=None):
            o.parent = parent or self.root
            o['machine'] = True
            self.parts.append(o)
            return o
        self.add = add
        for y in (-.3, .3):
            add(box('chassis_rail', (2.5, .14, .2), (0, y, .58), m['dark'], .02))
        add(box('nose', (.5, 1.25, .42), (1.08, 0, .8), m['yellow'], .12))
        add(box('power_pack', (.44, 1.1, .34), (.62, 0, .74), m['dark'], .06))
        add(box('bumper', (.14, 1.5, .16), (1.4, 0, .56), m['dark'], .04))
        for s in (-1, 1):
            add(box('head_lamp', (.02, .2, .07), (1.335, s * .42, .86), m['glow'], .006))
            add(box('tail_lamp', (.02, .12, .06), (-1.27, s * .3, .6), m['red'], .004))
            for i in range(5):
                add(box('grille', (.012, .26, .012), (1.336, 0, .74 + i * .03), m['dark'], .002))
        add(geo.cyl('mast', (1.0, 0, 1.0), (1.0, 0, 1.62), .03, m['dark'], 16, .004))
        add(geo.cyl('lidar', (1.0, 0, 1.62), (1.0, 0, 1.74), .09, m['dark'], 40, .01))
        add(geo.cyl('lidar_window', (1.0, 0, 1.65), (1.0, 0, 1.7), .092, m['glass'], 40, 0))
        add(geo.cyl('beacon', (1.18, .45, 1.01), (1.18, .45, 1.1), .045, m['amber'], 24, .012))
        for s in (-1, 1):
            add(geo.text('KINETIC  HD6', (1.08, s * .6265, .8), m['dark'], .07, (math.pi / 2, 0, 0 if s < 0 else math.pi)))
        self.wheels = []
        lug = box('lug', (.07, .33, .035), (0, 0, -9), m['rubber'], .008)
        lug_me = lug.data
        bpy.data.objects.remove(lug)
        for x in (-.74, .86):
            for s in (-1, 1):
                hub = add(geo.empty('wheel', (0, 0, 0)))
                hub.location = (x, s * self.HALF_TRACK, self.R)
                for o in (geo.lathe('tyre', (0, -.17, 0), Y, [(.24, 0), (.36, .01), (.405, .06), (.405, .28), (.36, .33), (.24, .34)], m['rubber'], 48, bevel=.006),
                          geo.cyl('rim_disc', (0, s * .1, 0), (0, s * .18, 0), .24, m['yellow'], 40, .012),
                          geo.cyl('hub_cap', (0, s * .18, 0), (0, s * .215, 0), .085, m['dark'], 24, .008)):
                    add(o, hub)
                for i in range(22):
                    a = i * math.tau / 22
                    o = add(link('lug', lug_me), hub)
                    o.location = (math.sin(a) * .42, .0, math.cos(a) * .42)
                    o.rotation_euler = (0, a, .0)
                for i in range(8):
                    a = i * math.tau / 8
                    add(geo.cyl('wheel_nut', (math.cos(a) * .15, s * .18, math.sin(a) * .15), (math.cos(a) * .15, s * .2, math.sin(a) * .15), .018, m['steel'], 10, .002), hub)
                self.wheels.append(hub)
        # the body, drawn about its hinge
        b = self.body = add(geo.empty('skip', (0, 0, 0)))
        b.location = (self.HINGE_X, 0, self.FLOOR - .08)
        L, W, H = self.LENGTH, self.HALF_W, self.RIM - self.FLOOR
        add(box('skip_floor', (L, W * 2, .06), (L / 2, 0, .05), m['bucket'], .008), b)
        for s in (-1, 1):
            add(box('skip_side', (L, .05, H), (L / 2, s * (W - .025), .08 + H / 2), m['yellow'], .01), b)
            add(box('skip_rim', (L + .02, .08, .05), (L / 2, s * (W - .02), .08 + H), m['yellow'], .012), b)
            for i in range(4):
                add(box('skip_rib', (.06, .02, H), (.22 + i * .45, s * (W + .008), .08 + H / 2), m['yellow'], .006), b)
        add(box('skip_front', (.05, W * 2, H + .14), (L, 0, .15 + H / 2), m['yellow'], .01), b)
        self.ram = (add(rod('ram_barrel', 1, .06, .06, m['dark'])), add(rod('ram_rod', 1, .034, .034, m['chrome'])))
        self.ram[0].parent = self.ram[1].parent = None

    def place(self, x, y, tip=0.0, rolled=0.0):
        self.root.location = (x, y, 0)
        self.body.rotation_euler = (0, -tip, 0)
        for w in self.wheels:
            w.rotation_euler = (0, rolled / self.R, 0)
        turn = Matrix.Rotation(-tip, 3, 'Y')
        a = V((x + .25, y, .62))
        c = V((x + self.HINGE_X, y, self.FLOOR - .08)) + turn @ V((1.25, 0, .01))
        d = (c - a).normalized()
        aim_rod(self.ram[0], a, a + d * .4)
        self.ram[0].scale = (1, 1, .36)
        aim_rod(self.ram[1], a + d * .25, c)
        self.ram[1].scale = (1, 1, max(.02, (c - a).length - .25))

    def bed_point(self, x, y, local, tip):
        """World position of a point given in the body's frame."""
        return V((x + self.HINGE_X, y, self.FLOOR - .08)) + Matrix.Rotation(-tip, 3, 'Y') @ V(local)


# ---------------------------------------------------------------- excavator jobs
class Catch:
    """Falling lumps land in the dumper's body where it is under them, otherwise on the ground."""
    def __init__(self, ground, centre):
        self.ground, self.c = ground, centre

    def height(self, x, y):
        if abs(x - self.c.x) < .82 and abs(y - self.c.y) < .68:
            return Dumper.FLOOR + .07 * math.exp(-((x - self.c.x)**2 + (y - self.c.y)**2) / .12)
        return self.ground.height(x, y)


def pile_height(x, y):
    h = .04 * noise.noise(V((x * 1.7, y * 1.7, 0))) + .015 * noise.noise(V((x * 7, y * 7, 3)))
    d = (x - 3.25)**2 / .55 + (y + .16)**2 / .5
    return h + .62 * math.exp(-d * d * .6 - d * .25) * (1 + .22 * noise.noise(V((x * 4, y * 4, 5))))


def machine_keys(dump_z):
    E.KEYS = [(0.0, 3.55, 1.15, -55, 0), (1.5, 3.74, .38, -85, 0), (4.2, 2.72, .1, -160, 0), (5.3, 2.5, .85, -212, 0), (6.35, 2.6, dump_z - .08, -212, 22),
              (7.5, 2.85, dump_z, -205, 76), (8.8, 3.1, dump_z, -95, 76), (9.2, 3.1, dump_z, -95, 76), (11.4, 3.55, 1.15, -55, 0)]
    E.base_height = pile_height


class Dig(E.Site):
    PIECE = staticmethod(lambda name, mat, seed: lump(name, mat, seed, .55))

    def scatter(self, mat, count, x0, x1, y0, y1, lo, hi, seed):
        """Loose lumps lying on the ground; those on the pile sink with it as the bucket takes it."""
        R = random.Random(seed)
        meshes = [self.PIECE('scatter', mat, seed * 7 + i) for i in range(6)]
        for _ in range(count):
            x, y = R.uniform(x0, x1), R.uniform(y0, y1)
            if abs(y) < 1.0 and abs(x) < 1.5:
                continue
            o = link('stone', R.choice(meshes))
            s = R.uniform(lo, hi)
            o.scale = (s, s * R.uniform(.7, 1.3), s * R.uniform(.5, .9))
            o.rotation_euler = (R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(0, 6))
            o.location = (x, y, E.base_height(x, y) + s * .3)
            self.lumps.append((o, s))

    def pose(self, t):
        self.ground.update(t)
        for o, s in self.lumps:
            o.location.z = self.ground.height(o.location.x, o.location.y) + s * .3
        self.rig.at(t, self.floor)

    def machine(self, m):
        self.lumps = []
        self.ground = E.Ground(m['soil'])
        self.rig = E.Excavator(m)
        self.rig.loose.materials[0] = m['clod']
        self.floor = self.ground


class Mine(Dig):
    EXPOSURE = .1
    WORLD = ((.25, .28, .34, 1), .15)

    def __init__(self):
        Stage.__init__(self)

    def build(self):
        machine_keys(2.2)
        E.PILE = V((100, 100, 0))                                               # the load goes in the dumper, not on the floor
        R = random.Random(8)
        rock = M.scanned('brown_mud_dry', 1.3, tint=(.55, .6, .68), value=1.1, saturation=.25, bump=2.0, rough=(.55, .9))
        broken = M.scanned('brown_mud_02', .45, tint=(.75, .78, .85), value=1.4, saturation=.2, bump=1.2, rough=(.5, .85))
        m = self.m = plant_materials(rock, broken)
        M.weather_plant(m, (.03, .028, .026), (.17, .16, .15))
        self.machine(m)
        p = E.planar((E.DUMP_T[0] + E.DUMP_T[1]) / 2)
        self.load_at = E.world((p[3].x - .25, 0), p[5])
        self.dumper = Dumper(m)
        self.dumper.place(self.load_at.x - (Dumper.HINGE_X + Dumper.LENGTH / 2), self.load_at.y)
        self.floor = Catch(self.ground, self.load_at)
        self.scatter(broken, 330, 2.3, 4.6, -1.4, 1.1, .035, .12, 3)
        self.scatter(broken, 420, -4.5, 5.6, -3.2, 4.4, .015, .07, 4)
        for x0, x1, y0, y1 in ((-14, -3.0, -6, 7), (6.0, 7.5, -6, 7), (-3.0, 6.0, -6, -3.6), (-3.0, 6.0, 4.98, 7)):
            slab('far', x0, x1, y0, y1, m['soil'], -.015)

        # the drift: an arched heading with a rough face at its end
        def sheet(name, nu, nv, point):
            verts = []
            for j in range(nv + 1):
                for i in range(nu + 1):
                    q, out = point(i / nu, j / nv)
                    k = .24 * noise.noise(q * 1.25) + .1 * noise.noise(q * 4) + .04 * noise.noise(q * 13)
                    verts.append(q + out * k)
            faces = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], faces)
            uv = me.uv_layers.new(name='UVMap')
            for loop in me.loops:
                i, j = loop.vertex_index % (nu + 1), loop.vertex_index // (nu + 1)
                uv.data[loop.index].uv = (i / nu * 13, j / nv * 10)
            me.materials.append(rock)
            link(name, me)

        def arch(u, v):
            x = -10 + u * 16.4
            a = math.pi * v
            c, s = math.cos(a), math.sin(a)
            y = .6 + 4.5 * math.copysign(abs(c)**.6, c)
            z = -.2 + 4.7 * s**.65
            return V((x, y, z)), V((0, c, s))
        sheet('rock_wall', 240, 170, arch)
        sheet('rock_face', 150, 90, lambda u, v: (V((6.5, -4.2 + u * 9.6, -.2 + v * 4.9)), V((1, 0, 0))))
        sheet('rock_back', 90, 60, lambda u, v: (V((-9.9, -4.2 + u * 9.6, -.2 + v * 4.9)), V((-1, 0, 0))))
        geo.tube('vent_duct', [(x, 2.9, 3.75 + .03 * math.sin(x * 3)) for x in range(-9, 6)], .3, M.paint('duct_yellow', (.65, .4, .01), .55, grime=1), 24)
        for x in range(-8, 7, 2):
            geo.cyl('duct_band', (x - .03, 2.9, 3.75), (x + .03, 2.9, 3.75), .315, m['steel'], 32, .004)
        for i in range(140):                                                       # rock bolts
            x, a = R.uniform(-8, 6), R.uniform(.12, .88) * math.pi
            q, out = arch((x + 10) / 16.4, a / math.pi)
            geo.cyl('rock_bolt', q - out * .24, q - out * .36, .012, m['steel'], 8, 0)
            geo.cyl('bolt_plate', q - out * .26, q - out * .285, .075, m['steel'], 6, .002)
        tube = M.plain('mine_lamp', (1, 1, 1), .4, emit=(1, .95, .85), strength=14)
        for x, y, z in ((-2.5, -2.9, 3.2), (2.0, -2.9, 3.2), (.5, 4.2, 3.0), (4.8, 3.6, 3.1)):
            box('lamp', (.6, .12, .09), (x, y, z), tube, .01)
            area('lamp_light', (x, y * .93, z - .1), 110, .6, (1.8, .4, .2), (1, .94, .82))
        area('key', (3.6, -2.7, 3.3), 130, 1.0, (1.8, .6, .5), (.96, .97, 1))
        area('face_light', (4.9, -1.0, 3.0), 55, .6, (3.2, 0, .3), (1, .93, .8))
        area('rim', (-3.0, 2.0, 3.4), 110, .8, (1.5, .4, .8), (.65, .75, 1))

    def camera_at(self, s, t):
        s = ease(s)
        eye = V((5.5, -3.0, 2.5)).lerp(V((4.4, -3.15, 2.75)), s)
        look = V((2.0, .15, .8)).lerp(V((.9, 1.3, 1.15)), ease((t - 5.3) / 2.2))
        return eye, look, 28

    def shots(self):
        return {'dig': ((5.4, -2.75, 1.55), (2.8, -.1, .55), 40, 8, 2.9), 'heading': ((-2.9, -2.7, 2.6), (2.2, .9, .85), 28, None, 7.4),
                'load': ((3.9, -1.2, 2.5), (self.load_at.x, self.load_at.y, 1.35), 38, 8, 8.3)}

    def qa(self):
        res = E.Site.qa(self)
        res.pop('dig_depth_mm')
        bucket = [o for o in self.s.objects if o.type == 'MESH' and o.name.split('.')[0] in ('bucket_side', 'bucket_shell', 'tooth', 'cutting_edge', 'bucket_ear')]
        truck = [o for o in self.dumper.parts if o.type == 'MESH' and o.name.split('.')[0].startswith('skip')]

        def tree(objects):
            verts, faces = [], []
            for o in objects:
                n = len(verts)
                verts += [o.matrix_world @ v.co for v in o.data.vertices]
                faces += [[n + i for i in p.vertices] for p in o.data.polygons]
            return BVHTree.FromPolygons(verts, faces)
        hits, clear = [], 9.0
        for k in range(int(E.DURATION * 12) + 1):
            self.at(k / 12)
            body = tree(truck)
            if tree(bucket).overlap(body):
                hits.append(round(k / 12, 2))
            for o in bucket:
                for v in o.data.vertices:
                    q = o.matrix_world @ v.co
                    if abs(q.x - self.load_at.x) < 1.0 and abs(q.y - self.load_at.y) < .85:
                        clear = min(clear, q.z - Dumper.RIM)
        res.update(bucket_dumper_intersections=len(hits), first_intersections=hits[:5], lowest_bucket_point_above_dumper_rim_mm=round(clear * 1000))
        return res


class Rubble(Dig):
    EXPOSURE = -.3
    PIECE = staticmethod(shard)

    def __init__(self):
        E.Site.__init__(self)                                                     # the meadow sky

    def build(self):
        machine_keys(1.6)
        E.PILE = E.dump_point()
        R = random.Random(12)
        dust = M.scanned('sandy_gravel_02', 1.4, value=.38, saturation=.3, bump=1.4, rough=(.7, 1.0))
        conc = M.scanned('concrete_floor_worn_001', .7, value=1.15, saturation=.4, bump=1.6, rough=(.65, .95))
        brick = M.plain('brick', (.28, .085, .04), .85)
        bar = M.metal('rebar', (.11, .055, .03), .6, grime=1.2)
        plaster = M.paint('old_plaster', (.3, .23, .15), .8, wear=1.8, grime=2.0)
        m = self.m = plant_materials(dust, conc)
        M.weather_plant(m, (.13, .11, .085), (.42, .38, .31))
        self.machine(m)
        self.scatter(conc, 260, 2.3, 4.6, -1.3, 1.0, .05, .17, 5)
        self.scatter(conc, 520, -2.8, 5.8, -3.4, 4.7, .02, .11, 6)
        self.scatter(brick, 420, -2.8, 5.8, -3.4, 4.7, .02, .06, 7)
        for name, x0, x1, y0, y1 in (('far', -600, -3.0, -600, 600), ('far', 6.0, 600, -600, 600), ('far', -3.0, 6.0, -600, -3.6), ('far', -3.0, 6.0, 4.98, 600)):
            slab(name, x0, x1, y0, y1, m['soil'], -.012)

        def rebar(at, direction, length):
            pts = [V(at)]
            d = V(direction).normalized()
            for i in range(5):
                d = (d + V((R.uniform(-.35, .35), R.uniform(-.35, .35), R.uniform(-.45, .15)))).normalized()
                pts.append(pts[-1] + d * length / 5)
            geo.tube('rebar', pts, .009, bar, 8)

        for i in range(46):                                                          # fallen slabs around the work area
            x, y = R.uniform(-5.5, 7.5), R.uniform(-5.0, 7.0)
            if -2.4 < x < 5.2 and -2.9 < y < 3.9:
                continue
            w, d, t = R.uniform(.5, 1.7), R.uniform(.4, 1.1), R.uniform(.09, .18)
            tilt = Matrix.Rotation(R.uniform(0, 6), 4, 'Z') @ Matrix.Rotation(R.uniform(-.55, .55), 4, 'X')
            z = t / 2 + R.uniform(0, .25)
            geo.box('slab_piece', (w, d, t), (x, y, z), conc, .02, tilt)
            for k in range(R.randint(2, 5)):
                end = V((x, y, z)) + tilt @ V((w / 2, R.uniform(-d / 2, d / 2), R.uniform(-t / 4, t / 4)))
                rebar(end, tilt @ V((1, 0, 0)), R.uniform(.2, .6))
        # what is left of the building behind
        inside = M.paint('ruin_inside', (.035, .028, .022), .9, grime=1.5)

        def wall(x, y, turn, floors, width):
            rot = Matrix.Rotation(turn, 4, 'Z')
            for f in range(floors):
                z = f * 2.7
                bays = int(width / 1.6)
                for b in range(bays):
                    if f == floors - 1 and R.random() < .45:
                        continue
                    u = -width / 2 + b * 1.6 + .8
                    geo.box('ruin_back', (1.6, .08, 2.5 if f < floors - 1 else R.uniform(.8, 1.8)), V((x, y, 0)) + rot @ V((u, 1.25, z + 1.2)), inside, .004, rot)
                    for dx, dz, sx, sz in ((-.6, 1.35, .4, 2.5), (.6, 1.35, .4, 2.5), (0, .45, .8, .9), (0, 2.35, .8, .5)):
                        top = sz if f < floors - 1 else sz * R.uniform(.45, 1.0)
                        geo.box('ruin_wall', (sx, .24, top), V((x, y, 0)) + rot @ V((u + dx, 0, z + dz - (sz - top) / 2)), plaster, .012, rot)
                geo.box('ruin_floor', (width * (1 if f < floors - 2 else .65), 1.3, .17), V((x, y, 0)) + rot @ V((0, .7, z + 2.72)), conc, .02, rot)
                for k in range(14):
                    end = V((x, y, 0)) + rot @ V((R.uniform(-width / 2, width / 2), .1, z + 2.7))
                    rebar(end, (R.uniform(-1, 1), -1, -.3), R.uniform(.25, .8))
        wall(-2.0, 9.5, 0, 3, 9.6)
        wall(-10.5, 2.0, math.pi / 2, 3, 8.0)
        wall(9.5, 8.0, -.5, 2, 6.4)
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 3.0, math.radians(.6), (1, .92, .8)
        link('sun', data).rotation_euler = (math.radians(50), math.radians(8), math.radians(38))

    def shots(self):
        return {'clear': ((5.4, -3.2, 1.5), (2.7, -.1, .5), 45, 8, 3.2), 'site': ((6.6, -6.0, 3.3), (.6, .8, 1.0), 34, None, 5.9),
                'dump': ((4.6, 5.0, 2.2), (E.PILE.x - .1, E.PILE.y - .5, .85), 45, 8, 8.35)}

    def qa(self):
        res = E.Site.qa(self)
        res.pop('dig_depth_mm')
        return res


# ---------------------------------------------------------------- haulage
class Haulage(Stage):
    EXPOSURE = -.4
    SECONDS = 10.0
    STOP, START = -.55, 6.2
    EDGE = -2.15
    MAX_TIP = math.radians(52)

    def __init__(self):
        super().__init__()
        sky(self.s, 'meadow_2', 200, .9)

    def x_at(self, t):
        u = min(1.0, t / 4.6)
        return self.START + (self.STOP - self.START) * (u * u * u * (u * (6 * u - 15) + 10))

    def tip_at(self, t):
        return self.MAX_TIP * (ease((t - 5.0) / 2.3) - ease((t - 8.3) / 1.6))

    def height(self, x, y):
        bumps = .025 * noise.noise(V((x * 1.4, y * 1.4, 0))) * (0 if abs(abs(y) - .74) < .35 else 1)
        if x > self.EDGE - .25:
            return bumps
        return bumps - min(3.2, (self.EDGE - .25 - x) * 1.35)                        # the tipping face

    def build(self):
        R = random.Random(14)
        road = M.scanned('sandy_gravel_02', 1.8, value=.85, saturation=.45, bump=1.2, rough=(.75, 1.0))
        stone = M.scanned('brown_mud_02', .5, value=1.6, saturation=.35, bump=1.2, rough=(.75, 1.0))
        bench = M.scanned('brown_mud_dry', 2.5, value=1.25, saturation=.55, bump=2.2, rough=(.8, 1.0))
        m = self.m = plant_materials(road, stone)
        M.weather_plant(m, (.1, .072, .045), (.34, .27, .18))
        CELL = .12
        nx, ny = int(30 / CELL) + 1, int(56 / CELL) + 1
        verts = []
        for j in range(ny):
            for i in range(nx):
                x, y = -12 + i * CELL, -28 + j * CELL
                verts.append((x, y, self.height(x, y)))
        me = bpy.data.meshes.new('ground')
        me.from_pydata(verts, [], [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)])
        uv = me.uv_layers.new(name='UVMap')
        for loop in me.loops:
            uv.data[loop.index].uv = verts[loop.vertex_index][:2]
        me.materials.append(road)
        me.materials.append(bench)
        for p in me.polygons:                                                    # bare rock below the tip edge
            p.material_index = int(sum(verts[i][2] for i in p.vertices) / 4 < -.12)
        link('ground', me)
        for x0, x1, y0, y1, z in ((18, 300, -300, 300, -.01), (-2.4, 18, -300, -28, -.03), (-2.4, 18, 28, 300, -.03), (-12, -2.4, -300, -28, -3.2), (-12, -2.4, 28, 300, -3.2), (-300, -12, -300, 300, -3.2)):
            slab('far', x0, x1, y0, y1, road if z > -1 else bench, z)
        meshes = [lump('rock', stone, i) for i in range(6)]
        for _ in range(2400):                                                          # gravel, thicker off the wheel tracks
            x, y = R.uniform(-7, 12), R.uniform(-6, 6)
            if abs(abs(y) - .74) < .3 and x > self.EDGE:
                continue
            o = link('stone', R.choice(meshes))
            s = R.uniform(.008, .03) if x > self.EDGE else R.uniform(.04, .16)
            o.scale, o.location = (s, s, s * .7), (x, y, self.height(x, y) + s * .2)
        for i in range(70):                                                            # the stop berm, either side of the tip point
            y = R.uniform(-5.5, 5.5)
            if abs(y) < 1.25:
                continue
            for k in range(3):
                o = link('stone', R.choice(meshes))
                s = R.uniform(.09, .24)
                o.scale, o.location = (s, s, s * .8), (self.EDGE + R.uniform(-.1, .35), y + R.uniform(-.2, .2), s * .35 + k * .05)
        geo.box('tip_block', (.22, 1.9, .16), (self.EDGE + .06, 0, .07), m['dark'], .03)
        for i in range(6):
            geo.box('block_band', (.226, .14, .03), (self.EDGE + .06, -.75 + i * .3, .14), m['amber'], .006)

        def face(u, v):
            q = V((16 - 2.0 * v, -22 + u * 44, -.1 + v * 5.5 + .001))
            k = .7 * noise.noise(q * .55) + .25 * noise.noise(q * 2)
            return q + V((k, 0, .15 * k))
        nu, nv = 220, 40
        fv = [face(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        me = bpy.data.meshes.new('bench_face')
        me.from_pydata(fv, [], [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)])
        uv = me.uv_layers.new(name='UVMap')
        for loop in me.loops:
            co = fv[loop.vertex_index]
            uv.data[loop.index].uv = (co.y, co.z)
        me.materials.append(bench)
        link('bench_face', me)
        self.truck = Dumper(m)
        self.rocks = []
        for i in range(420):
            o = link('load_rock', R.choice(meshes))
            s = R.uniform(.035, .1)
            o.scale = (s, s, s * .75)
            o.rotation_euler = (R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3))
            x = R.uniform(.12, Dumper.LENGTH - .16)
            y = R.uniform(-.6, .6)
            z = .1 + R.uniform(0, 1) * .42 * max(0, 1 - ((x - .9) / 1.0)**2 - (y / .8)**2)
            # lumps nearest the tail leave first
            leave = 5.75 + 1.75 * x / Dumper.LENGTH + R.uniform(-.2, .2)
            self.rocks.append((o, V((x, y, z + s * .3)), leave, R.uniform(-.25, .25), R.random()))
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 3.4, math.radians(.6), (1, .9, .76)
        link('sun', data).rotation_euler = (math.radians(46), math.radians(-18), math.radians(-30))

    def pose(self, t):
        x, tip = self.x_at(t), self.tip_at(t)
        self.truck.place(x, 0, tip, x - self.START)
        for o, local, leave, drift, r in self.rocks:
            start = leave - (.25 + .5 * local.x / Dumper.LENGTH)
            if t < leave:
                slide = max(0.0, min(1.0, (t - start) / (leave - start)))
                p = local.copy()
                p.x *= 1 - slide * slide
                o.location = self.truck.bed_point(self.x_at(t), 0, p, self.tip_at(t))
                continue
            tip0 = self.tip_at(leave)
            begin = self.truck.bed_point(self.x_at(leave), 0, (0, local.y, local.z), tip0)
            vel = Matrix.Rotation(-tip0, 3, 'Y') @ V((-1.35 - .8 * r, drift, 0))
            age = t - leave
            p = begin + vel * age + Z * (-4.9 * age * age)
            floor = self.height(p.x, p.y) + o.scale.z * .6
            if p.z < floor:
                # landed: found once, by stepping along the fall
                a = 0.0
                while a < age and (begin + vel * a + Z * (-4.9 * a * a)).z > self.height((begin + vel * a).x, (begin + vel * a).y) + o.scale.z * .6:
                    a += .02
                q = begin + vel * (a + .18 * r * min(1.0, (age - a) * 2))
                p = V((q.x, q.y, self.height(q.x, q.y) + o.scale.z * .6))
            o.location = p

    def camera_at(self, s, t):
        s = ease(s)
        eye = V((1.6, -6.4, 2.35)).lerp(V((-3.6, -4.9, 2.1)), s)
        look = V((self.x_at(t) * .8, 0, 1.0)).lerp(V((-1.5, 0, .75)), ease((t - 4.4) / 2.0))
        return eye, look, 36

    def shots(self):
        return {'road': ((6.4, -4.8, 1.8), (1.6, 0, .95), 40, 8, 2.9), 'tip': ((-2.7, -4.6, 1.75), (-1.5, 0, .75), 42, 8, 7.0),
                'quarry': ((-5.5, -6.5, 3.4), (1.0, .6, .6), 30, None, 7.4)}

    def qa(self):
        low, back, hidden, speed = [], [], [], []
        wheels = [o for o in self.truck.parts if o.type == 'MESH' and o.name.split('.')[0] in ('tyre', 'lug')]
        names = {o.name.split('.')[0] for o in self.truck.parts} | {'load_rock', 'ram_barrel', 'ram_rod'}
        n = int(self.SECONDS * 24)
        for f in range(n):
            t = f / 24
            self.at(t)
            if f % 2 == 0:
                pts = [o.matrix_world @ v.co for o in wheels for v in o.data.vertices]
                low.append(min(q.z for q in pts))
                back.append(min(q.x for q in pts) - self.EDGE)
            eye = self.camera_at(f / (n - 1), t)[0]
            name = self.first_hit(eye, (self.x_at(t) - .3, -.72, 1.2), through=names, stop_short=.1)
            if name:
                hidden.append((f, name))
            speed.append(abs(self.x_at(t + 1 / 24) - self.x_at(t)) * 24)
        self.at(self.SECONDS)
        gone = sum(1 for o, *_ in self.rocks if o.location.x < self.EDGE)
        return dict(seconds=self.SECONDS, reverse_distance_m=self.START - self.STOP, peak_speed_m_s=round(max(speed), 2), tip_angle_deg=round(math.degrees(self.MAX_TIP)),
                    closest_tyre_to_edge_m=round(min(back), 3), tyre_lowest_mm=round(min(low) * 1000, 1), lumps_over_the_edge=[gone, len(self.rocks)],
                    camera_frames_truck_hidden=len(hidden), hidden_by=sorted({x for _, x in hidden}),
                    method='scripted drive and tip; lumps follow set paths, with no granular, tyre, ground strength or navigation model')


SCENES = {'mine': (Mine, E.DURATION), 'rubble': (Rubble, E.DURATION), 'haulage': (Haulage, Haulage.SECONDS)}

if __name__ == '__main__':
    name = os.environ.get('SCENE', 'mine')
    cls, seconds = SCENES[name]
    run(cls, name, seconds)
