"""Three dives with the vehicle of rov.py: a fish farm net with a torn mesh, a reef transect and a ship hull.
Metres, z up; the vehicle's camera looks along its +y. No hydrodynamics are simulated; distances are assumed rules.
  blender -b -P workbench/tools/studio/dive.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]
with SCENE=fishfarm|reef|hull in the environment."""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
import rov as U  # noqa: E402
from stage import X, Y, Z, Stage, ease, link, run, slab  # noqa: E402
from flight import strut  # noqa: E402

SECONDS = 6.0
ARM = dict(yaw=10, shoulder=15, elbow=-148, wrist=100)                     # folded for transit
HALF = (.5, .56, .45)                                                      # vehicle envelope


def rov_materials():
    plain = M.plain
    return dict(frame=plain('black_polymer', (.016, .017, .019), .5), foam=M.paint('rov_yellow', (.86, .47, .004), .34, wear=.8),
                steel=M.metal('stainless', (.5, .51, .5), .33, grime=.8), anodised=M.metal('black_anodised', (.045, .05, .058), .38, grime=.5),
                glass=plain('dome_glass', (.75, .85, .88), .02, transmission=1.0), prop=plain('propeller', (.05, .06, .07), .32),
                tether=plain('tether', (.75, .4, .01), .55), lamp=plain('lamp_face', (.9, .9, .85), .2, emit=(1, .95, .86), strength=11))


def mesh_object(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(mat)
    return me


def blob(name, mat, detail, lumps, scale=1.0, groove=0.0):
    """A noise-displaced sphere; groove cuts meandering ridges like a brain coral."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    for v in bm.verts:
        q = v.co * 1.0
        k = 1 + sum(a * noise.noise(q * f + V((scale * 5, 0, 0))) for a, f in lumps)
        if groove:
            k += groove * (abs(math.sin(9 * noise.noise(q * 2.4 + V((scale, 3, 1))) + 4 * q.x)) - .5)
        v.co *= k
    return mesh_object(name, bm, mat)


def fish_mesh(name, mat, belly):
    """A salmon-shaped fish .5 m long pointing along +X, with tail and dorsal fins."""
    bm = bmesh.new()
    spec = [(-.25, .012, .016), (-.2, .02, .03), (-.1, .038, .062), (.02, .045, .076), (.13, .038, .062), (.21, .022, .038), (.25, .004, .008)]
    rings = [[bm.verts.new((x, math.cos(a) * w, math.sin(a) * h)) for a in (i * math.tau / 12 for i in range(12))] for x, w, h in spec]
    for a, b in zip(rings, rings[1:]):
        for i in range(12):
            f = bm.faces.new((a[i], a[(i + 1) % 12], b[(i + 1) % 12], b[i]))
            f.material_index = 1 if 7 <= i <= 10 else 0
    bm.faces.new(rings[-1])
    for pts in (((-.25, 0, 0), (-.34, 0, .07), (-.31, 0, 0), (-.34, 0, -.07)), ((-.04, 0, .07), (-.07, 0, .12), (.05, 0, .076)),
                ((.08, .04, -.03), (.02, .085, -.055), (.1, .04, -.045)), ((.08, -.04, -.03), (.02, -.085, -.055), (.1, -.04, -.045))):
        bm.faces.new([bm.verts.new(p) for p in pts])
    me = mesh_object(name, bm, mat)
    me.materials.append(belly)
    return me


class Dive(Stage):
    WORLD = ((.004, .036, .046, 1), 1.0)
    EXPOSURE = .35
    TURBID, SUN, FILM_LENS, LAMP = .075, 5.0, 30, 1.0

    def build(self):
        self.R = random.Random(31)
        self.scenery()
        mats = rov_materials()
        before = set(bpy.context.scene.collection.objects)
        self.rov = U.ROV(mats)
        self.rov.yaw.rotation_euler = (0, 0, math.radians(ARM['yaw']))
        for j, key in zip(self.rov.joints, ('shoulder', 'elbow', 'wrist')):
            j.rotation_euler = (math.radians(ARM[key]), 0, 0)
        self.own = {o.name.split('.')[0] for o in set(bpy.context.scene.collection.objects) - before}
        for o in bpy.context.scene.collection.objects:
            if o.type == 'LIGHT' and o.data.type == 'SPOT':
                o.data.energy *= self.LAMP
                o.data.spot_size, o.data.spot_blend = math.radians(105), 1.0
        self.water()
        self.flakes = [(V((self.R.uniform(-3.5, 3.5), self.R.uniform(-3, 2), self.R.uniform(-1.4, 1.8))), self.R.uniform(.0008, .003), self.R.random())
                       for _ in range(2600)]
        self.snow = link('snow', bpy.data.meshes.new('snow'))
        self.snow.data.materials.append(M.plain('marine_snow', (.6, .66, .6), .9))

    def water(self):
        box = geo.box('water', (60, 60, 14), (0, 0, 4.0), None, 0)
        m = bpy.data.materials.new('seawater')
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(N['Principled BSDF'])
        sc, ab, add = N.new('ShaderNodeVolumeScatter'), N.new('ShaderNodeVolumeAbsorption'), N.new('ShaderNodeAddShader')
        sc.inputs['Color'].default_value, sc.inputs['Density'].default_value = (.28, .72, .68, 1), self.TURBID
        sc.inputs['Anisotropy'].default_value = .6
        ab.inputs['Color'].default_value, ab.inputs['Density'].default_value = (.12, .78, .72, 1), self.TURBID * 1.4
        L.new(sc.outputs[0], add.inputs[0])
        L.new(ab.outputs[0], add.inputs[1])
        L.new(add.outputs[0], N['Material Output'].inputs['Volume'])
        box.data.materials.clear()
        box.data.materials.append(m)
        data = bpy.data.lights.new('surface_light', 'SUN')
        data.energy, data.color, data.angle = self.SUN, (.6, .88, .9), math.radians(12)
        link('surface_light', data).rotation_euler = (math.radians(24), math.radians(-18), 0)

    def engine(self, width, height, samples):
        super().engine(width, height, samples)
        self.s.cycles.volume_bounces, self.s.cycles.sample_clamp_indirect, self.s.cycles.adaptive_threshold = 1, 4, .02

    # each scene gives path(t) -> (vehicle centre, inspected point, horizontal direction the vehicle faces)
    def body(self, t):
        p, aim, face = self.path(t)
        p = p + V((.012 * math.sin(t * .9), .01 * math.sin(t * .63 + 1), .014 * math.sin(t * 1.17 + 2)))
        heading = math.atan2(face.y, face.x) - math.pi / 2
        return Matrix.Translation(p) @ Matrix.Rotation(heading, 4, 'Z') @ Matrix.Rotation(math.radians(1.0 * math.sin(t * 1.05)), 4, 'X') \
            @ Matrix.Rotation(math.radians(.8 * math.sin(t * .8)), 4, 'Y')

    def tether_points(self, m):
        back = m.to_quaternion() @ V((0, -1, 0))
        boot = m @ V((0, -.34, .46))
        return geo.spline([boot, boot + back * .2 + Z * .35, boot + back * .7 + Z * 1.4, boot + back * 1.2 + Z * 3.2, boot + back * 1.6 + Z * 6.5], .07)

    def pose(self, t):
        m = self.body(t)
        self.rov.root.matrix_world = m
        for i, (hub, base) in enumerate(self.rov.props):
            hub.rotation_quaternion = base @ Matrix.Rotation(t * (19 + i) * (-1)**i, 4, 'Z').to_quaternion()
        loops = geo.tube_loops(self.tether_points(m), .016, 10, 0, 0)
        verts = [p for loop in loops for p in loop]
        faces = [(i * 10 + k, i * 10 + (k + 1) % 10, (i + 1) * 10 + (k + 1) % 10, (i + 1) * 10 + k) for i in range(len(loops) - 1) for k in range(10)]
        self.rov.tether.data.clear_geometry()
        self.rov.tether.data.from_pydata(verts, [], faces)
        self.rov.tether.data.update()
        centre = m.translation
        sv, sf = [], []
        for off, r, ph in self.flakes:
            c = V((off.x, off.y, off.z)) + V((.0, .0, 0)) + self.path(0)[0] + V((.05 * t + .02 * math.sin(t + ph * 9), .012 * math.sin(t * .7 + ph * 5), -.02 * t))
            if (c - centre).length < .8:
                continue
            n = len(sv)
            sv += [c + V((r, 0, 0)), c + V((-r * .5, r * .8, 0)), c + V((-r * .5, -r * .8, 0)), c + V((0, 0, r * 1.2))]
            sf += [(n, n + 1, n + 3), (n + 1, n + 2, n + 3), (n + 2, n, n + 3), (n, n + 2, n + 1)]
        self.snow.data.clear_geometry()
        self.snow.data.from_pydata(sv, [], sf)
        self.snow.data.update()
        self.animate(t)

    def animate(self, t):
        pass

    def camera_at(self, s, t):
        p, aim, _ = self.path(t)
        eye = p + V(self.FILM_FROM).lerp(V(self.FILM_TO), ease(s))
        return eye, p.lerp(aim, self.LOOK), self.FILM_LENS

    def structure(self):
        from mathutils.bvhtree import BVHTree
        verts, faces = [], []
        deps = bpy.context.evaluated_depsgraph_get()
        skip = self.own | {'water', 'snow', 'tether', 'fish'}
        for inst in deps.object_instances:
            o = inst.object
            if o.type != 'MESH' or o.original.name.split('.')[0] in skip:
                continue
            me = o.to_mesh()
            n = len(verts)
            verts += [inst.matrix_world @ v.co for v in me.vertices]
            faces += [[n + i for i in p.vertices] for p in me.polygons]
            o.to_mesh_clear()
        return BVHTree.FromPolygons(verts, faces)

    def qa(self):
        """Envelope and tether clearance, camera view of the inspected point, film view of the vehicle and speed."""
        self.at(0)
        tree = self.structure()
        corners = [V((i * HALF[0], j * HALF[1], k * HALF[2])) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k]
        gap, tether, dist, speed, prev = [], [], [], 0, None
        for n in range(int(SECONDS * 12) + 1):
            t = n / 12
            m = self.body(t)
            gap.append(min(tree.find_nearest(m @ c)[3] for c in corners))
            tether.append(min(tree.find_nearest(q)[3] for q in self.tether_points(m)[::4]) - .016)
            p = m.translation
            dist.append((self.path(t)[1] - m @ V((0, .54, -.02))).length)
            if prev:
                speed = max(speed, (p - prev).length * 12)
            prev = p.copy()
        blocked, hidden, lost = [], [], []
        frames = int(SECONDS * 24)
        through = self.own | {'water', 'snow', 'tether'}
        for f in range(frames):
            t = f / 24
            self.at(t)
            m = self.body(t)
            aim = self.path(t)[1]
            lens_at = m @ V((0, .56, -.02))
            name = self.first_hit(lens_at, aim, through=through, stop_short=.12)
            if name:
                blocked.append((f, name))
            eye, look, lens = self.camera_at(f / (frames - 1), t)
            name = self.first_hit(eye, m.translation + Z * .28, through=through | {'fish'}, stop_short=.5)
            if name:
                hidden.append((f, name))
            name = self.first_hit(eye, aim, through=through | {'fish'}, stop_short=.3)
            if name:
                lost.append((f, name))
        return dict(seconds=SECONDS, min_envelope_clearance_m=round(min(gap), 2), required_clearance_m=self.CLEAR,
                    min_tether_clearance_m=round(min(tether), 2), peak_speed_m_s=round(speed, 2),
                    distance_to_target_m=[round(min(dist), 2), round(max(dist), 2)],
                    inspection_view_blocked_frames=len(blocked), blocked_by=sorted({n for _, n in blocked}),
                    film_camera_vehicle_hidden_frames=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    film_camera_target_hidden_frames=len(lost), target_hidden_by=sorted({n for _, n in lost}),
                    method='scripted path; no hydrodynamics, current, thrust, tether drag, sonar or defect detection')


class FishFarm(Dive):
    """A salmon pen's side net with one torn patch; the fish are inside the pen, the vehicle outside."""
    TURBID, SUN, CLEAR, EXPOSURE, LAMP = .07, 5.5, .4, .3, 2.2
    FILM_FROM, FILM_TO, LOOK = (-1.7, -2.0, 1.15), (.75, -2.25, 1.0), .52
    HOLE = V((.15, 0, .15))
    HOLE_R = .32

    @staticmethod
    def bulge(x, z):
        return .16 * noise.noise(V((x * .28, z * .33, 4))) + .03 * noise.noise(V((x * 1.4, z * 1.4, 8)))

    def point(self, x, z):
        return V((x, x * x / 32 + self.bulge(x, z), z))                      # the pen is round: 16 m radius

    def scenery(self):
        R = self.R
        twine = M.paint('net_twine', (.018, .02, .016), .7, wear=0, grime=.6, coat=0)
        rope = M.plain('rope', (.5, .47, .38), .85)
        pitch, half, step = .075, .0021, .065
        bm = bmesh.new()

        def segment(a, b):
            d = (b - a).normalized()
            u = d.orthogonal().normalized()
            w = d.cross(u)
            ring = [u * half, (w * .866 - u * .5) * half, (-w * .866 - u * .5) * half]
            va = [bm.verts.new(a + r) for r in ring]
            vb = [bm.verts.new(b + r) for r in ring]
            for i in range(3):
                bm.faces.new((va[i], va[(i + 1) % 3], vb[(i + 1) % 3], vb[i]))

        x0, x1, z0, z1 = -5.0, 5.0, -2.8, 4.2
        for slope in (1, -1):
            c = x0 - (z1 if slope > 0 else -z0)
            while c < x1 + (-z0 if slope > 0 else z1):
                z = z0
                while z < z1:
                    xa, xb, zb = c + slope * z, c + slope * (z + step), z + step
                    z = zb
                    if max(xa, xb) < x0 or min(xa, xb) > x1:
                        continue
                    mid = V(((xa + xb) / 2 - self.HOLE.x, 0, zb - step / 2 - self.HOLE.z))
                    ragged = self.HOLE_R * (1 + .45 * noise.noise(V((mid.x * 14, mid.z * 14, slope))))
                    if mid.length < ragged:
                        continue
                    segment(self.point(xa, zb - step), self.point(xb, zb))
                c += pitch * 1.414
        link('net', mesh_object('net', bm, twine, False))
        for x in (-3.3, -1.1, 1.1, 3.3):
            geo.tube('net_rope', [self.point(x, z0 + i * .35) + Y * -.012 for i in range(21)], .014, rope, 8)
        for z in (-1.9, 1.6):
            geo.tube('net_rope', [self.point(x0 + i * .4, z) + Y * -.012 for i in range(26)], .018, rope, 8)
        for _ in range(26):                                                 # torn ends curling from the hole
            a = R.uniform(0, 6.28)
            at = self.HOLE + V((math.cos(a), 0, math.sin(a))) * self.HOLE_R * R.uniform(.92, 1.08)
            at.y = self.point(at.x, at.z).y
            tip = at + V((-math.cos(a) * R.uniform(.02, .09), R.uniform(-.06, .02), -math.sin(a) * R.uniform(.02, .09) - R.uniform(0, .05)))
            geo.tube('torn_twine', [at, at.lerp(tip, .5) + Y * R.uniform(-.03, .03), tip], .0027, M.plain('frayed_twine', (.2, .22, .16), .9), 5)
        tufts = [blob(f'weed_{k}', U.growth(f'net_weed_{k}', (.02, .05, .012), (.09, .11, .03), .8, .02), 3, ((.7, 2.5), (.45, 6)), k) for k in range(3)]
        for _ in range(900):
            x, z = R.uniform(x0, x1), z0 + R.betavariate(1.4, 3.0) * (z1 - z0)
            if V((x - self.HOLE.x, 0, z - self.HOLE.z)).length < .45:
                continue
            o = link('fouling', R.choice(tufts))
            k = R.uniform(.006, .028)
            o.location, o.scale, o.rotation_euler = self.point(x, z), (k, k * .5, k * R.uniform(.8, 1.7)), (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6))
        skin = M.plain('salmon_back', (.055, .085, .095), .32, metallic=.55)
        belly = M.plain('salmon_belly', (.5, .52, .5), .3, metallic=.5)
        fish = fish_mesh('salmon', skin, belly)
        self.fish = []
        for i in range(210):
            base = V((R.uniform(-6, 6), R.uniform(.75, 5.5), R.uniform(-2.0, 3.4)))
            o = link('fish', fish)
            k = R.uniform(.75, 1.3)
            o.scale = (k, k, k)
            self.fish.append((o, base, R.uniform(.22, .42), R.uniform(0, 6.28)))

    def animate(self, t):
        for o, base, speed, ph in self.fish:
            x = (base.x - speed * t + 6) % 12 - 6
            o.location = (x, base.y + x * x / 32 + .05 * math.sin(t * .8 + ph), base.z + .05 * math.sin(t * 1.1 + ph))
            o.rotation_euler = (0, .06 * math.sin(t * .9 + ph), math.pi + math.atan2(x, 16) + .09 * math.sin(t * 6 * speed * 3 + ph))

    def path(self, t):
        u = ease(t / SECONDS)
        p = V((-.95 + 1.05 * u, -1.55 + .25 * u, -.4 - .05 * u))
        aim = self.point(self.HOLE.x - .35 * (1 - u), self.HOLE.z + .02)
        face = aim - p
        face.z = 0
        return p, aim, face.normalized()


class Reef(Dive):
    """A transect over a patch reef, following a laid tape. Coral forms are procedural, not scanned."""
    TURBID, SUN, CLEAR, EXPOSURE = .05, 6.5, .25, .3
    FILM_FROM, FILM_TO, LOOK = (-2.0, -1.9, .75), (.9, -2.3, .55), .4

    @staticmethod
    def floor(x, y):
        return -.6 + .28 * noise.noise(V((x * .33, y * .33, 1))) + .07 * noise.noise(V((x * 1.7, y * 1.7, 6))) + .012 * math.sin(x * 9 + 3 * noise.noise(V((x, y, 0))))

    def scenery(self):
        R = self.R
        g = U.growth
        xs = [i * .09 - 10 for i in range(223)]
        U.grid('ground', xs, [i * .09 - 6 for i in range(178)], lambda x, y: (x, y, self.floor(x, y)), M.scanned('gravelly_sand', 1.4, tint=(.95, .9, .72), bump=1.2))
        tones = dict(brain=((.23, .2, .07), (.5, .43, .17)), massive=((.11, .09, .05), (.28, .22, .13)), violet=((.13, .04, .16), (.38, .17, .36)),
                     rust=((.3, .07, .02), (.58, .24, .07)), green=((.04, .16, .07), (.18, .36, .14)), pale=((.45, .38, .27), (.72, .65, .5)))
        mats = {k: g(f'coral_{k}', a, b, .8, .03) for k, (a, b) in tones.items()}
        rock = g('reef_rock', (.07, .065, .045), (.22, .19, .12), .9, .25)
        rocks = [blob(f'rock_{k}', rock, 5, ((.35, 1.5), (.22, 4), (.1, 11)), k) for k in range(3)]
        brains = [blob(f'brain_{k}', mats[c], 6, ((.12, 1.6),), k, .075) for k, c in enumerate(('brain', 'green', 'massive'))]

        def branching(k, colour):
            bm = bmesh.new()
            def limb(a, d, length, r, depth):
                b = a + d * length
                u = d.orthogonal().normalized()
                w = d.cross(u)
                ra = [bm.verts.new(a + (u * math.cos(i * math.tau / 7) + w * math.sin(i * math.tau / 7)) * r) for i in range(7)]
                rb = [bm.verts.new(b + (u * math.cos(i * math.tau / 7) + w * math.sin(i * math.tau / 7)) * r * .72) for i in range(7)]
                for i in range(7):
                    bm.faces.new((ra[i], ra[(i + 1) % 7], rb[(i + 1) % 7], rb[i]))
                if depth:
                    for _ in range(R.randint(2, 3)):
                        nd = (d + V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.2, .9))) * .75).normalized()
                        limb(b, nd, length * R.uniform(.7, .92), r * .72, depth - 1)
                else:
                    bm.faces.new(rb)
            for _ in range(7):
                limb(V((R.uniform(-.25, .25), R.uniform(-.25, .25), 0)), V((R.uniform(-.5, .5), R.uniform(-.5, .5), 1)).normalized(), .36, .085, 3)
            return mesh_object(f'branch_{k}', bm, mats[colour])

        branches = [branching(k, c) for k, c in enumerate(('violet', 'rust', 'pale', 'green'))]
        tables = []
        for k, c in enumerate(('brain', 'pale', 'rust')):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
            for v in bm.verts:
                edge = 1 + .22 * noise.noise(V((v.co.x * 3, v.co.y * 3, k))) + .07 * noise.noise(v.co * 11)
                bumps = .05 * abs(noise.noise(v.co * 16))
                v.co = V((v.co.x * edge, v.co.y * edge, v.co.z * .09 + (v.co.x**2 + v.co.y**2) * .12 + .55 + (bumps if v.co.z > 0 else 0)))
            bmesh.ops.create_cone(bm, cap_ends=False, segments=14, radius1=.22, radius2=.14, depth=.56, matrix=Matrix.Translation((0, 0, .28)))
            tables.append(mesh_object(f'table_{k}', bm, mats[c]))
        clusters = [(R.gauss(0, 3.2), R.gauss(.3, 1.8)) for _ in range(46)] + [(x * .42 - 1.9 + R.gauss(0, .12), R.uniform(.15, 1.25)) for x in range(13)] + [(1.0, .55), (1.25, .75)]
        def place(mesh, x, y, k, sink, squash=1.0, name='coral'):
            o = link(name, mesh)
            o.location, o.scale, o.rotation_euler = (x, y, self.floor(x, y) - sink), (k, k, k * squash), (R.uniform(-.1, .1), R.uniform(-.1, .1), R.uniform(0, 6.28))
        for cx, cy in clusters:
            place(R.choice(rocks), cx, cy, R.uniform(.16, .42), .06, R.uniform(.45, .8), 'rock')
            for _ in range(R.randint(6, 11)):
                x, y = cx + R.gauss(0, .38), cy + R.gauss(0, .38)
                kind = R.random()
                if kind < .45:
                    place(R.choice(branches), x, y, R.uniform(.09, .24), .02)
                elif kind < .72:
                    place(R.choice(brains), x, y, R.uniform(.06, .19), .02, .7)
                elif kind < .84:
                    place(R.choice(tables), x, y, R.uniform(.13, .3), .03)
                else:
                    place(R.choice(rocks), x, y, R.uniform(.04, .13), .02, .6, 'rock')
        for _ in range(1400):
            place(R.choice(rocks), R.uniform(-9, 9), R.uniform(-4, 6), R.uniform(.012, .05), 0, .55, 'rubble')
        tape = M.plain('transect_tape', (.75, .68, .03), .6)
        geo.tube('tape', [(x, .18 * math.sin(x * .8), self.floor(x, .18 * math.sin(x * .8)) + .22) for x in (i * .15 - 5 for i in range(68))], .008, tape, 6)
        fish = fish_mesh('reef_fish', M.plain('fish_blue', (.015, .1, .45), .35), M.plain('fish_yellow', (.85, .55, .02), .4))
        self.fish = []
        for i in range(130):
            home = clusters[i % 12]
            base = V((home[0] + R.gauss(0, .5), home[1] + R.gauss(0, .5), self.floor(*home) + R.uniform(.35, 1.1)))
            o = link('fish', fish)
            k = R.uniform(.13, .3)
            o.scale = (k, k, k * 1.35)
            self.fish.append((o, base, R.uniform(.12, .35), R.uniform(0, 6.28)))

    def animate(self, t):
        for o, base, r, ph in self.fish:
            a = ph + t * .5
            o.location = base + V((math.cos(a) * r, math.sin(a) * r, .04 * math.sin(a * 2)))
            o.rotation_euler = (0, 0, a + math.pi / 2 + .12 * math.sin(t * 9 + ph))

    def path(self, t):
        u = ease(t / SECONDS)
        x = -1.7 + 2.9 * u
        p = V((x, -.55, .62))
        aim = V((x + .55, .05, self.floor(x + .55, .05) + .25))
        face = aim - p
        face.z = 0
        return p, aim, face.normalized()


class Hull(Dive):
    """The underside of a moored ship at the turn of the bilge, with fouling, weld seams and anodes."""
    TURBID, SUN, CLEAR, EXPOSURE, LAMP = .085, 2.2, .4, .45, 1.8
    FILM_FROM, FILM_TO, LOOK = (-2.1, -1.5, -.35), (1.2, -2.2, -.55), .4
    BILGE = 1.8

    def skin(self, x, s, lift=0.0):
        """Hull point: s metres up the girth from the flat bottom's edge; s < 0 lies on the bottom."""
        r = self.BILGE
        if s < 0:
            y, z, n = -s, .55, V((0, 0, -1))
        elif s < r * math.pi / 2:
            a = s / r
            y, z = -r * math.sin(a), .55 + r * (1 - math.cos(a))
            n = V((0, -math.sin(a), -math.cos(a)))
        else:
            y, z, n = -r, .55 + r + (s - r * math.pi / 2), V((0, -1, 0))
        return V((x, y, z)) + n * lift, n

    def scenery(self):
        R = self.R
        red = U.growth('antifouling', (.19, .018, .01), (.3, .045, .018), .72, .5)
        N, L = red.node_tree.nodes, red.node_tree.links
        P = N['Principled BSDF']
        colour = P.inputs['Base Color'].links[0].from_socket
        geom = N.new('ShaderNodeNewGeometry')
        for scale, tone, lo, hi in ((.9, (.035, .055, .012), .5, .66), (3.5, (.13, .09, .035), .55, .68), (11, (.2, .17, .11), .62, .72)):
            pos = N.new('ShaderNodeVectorMath')
            pos.operation = 'SCALE'
            pos.inputs['Scale'].default_value = scale
            L.new(geom.outputs['Position'], pos.inputs[0])
            n = N.new('ShaderNodeTexNoise')
            n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1.0, 10
            L.new(pos.outputs[0], n.inputs['Vector'])
            colour = M._mix(N, L, colour, tone, M._ramp(N, L, n.outputs['Fac'], lo, hi))
        L.new(colour, P.inputs['Base Color'])
        xs = [i * .1 - 9 for i in range(181)]
        girth = [i * .08 - 5 for i in range(138)]
        verts = [self.skin(x, s)[0] for s in girth for x in xs]
        n = len(xs)
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in verts]
        for j in range(len(girth) - 1):
            for i in range(n - 1):
                bm.faces.new((vs[j * n + i], vs[j * n + i + 1], vs[(j + 1) * n + i + 1], vs[(j + 1) * n + i]))
        link('hull', mesh_object('hull', bm, red))
        seam = U.growth('weld_seam', (.09, .025, .016), (.2, .1, .06), .6, .05)
        for s in (-1.4, .55, 1.95, 3.35):
            geo.tube('seam', [self.skin(x * .25 - 8.5, s + .006 * math.sin(x * 3), .002)[0] for x in range(69)], .011, seam, 8)
        for k, x in enumerate((-6.5, -2.6, 1.3, 5.2)):
            for lo, hi in ((-1.4, .55), (.55, 1.95), (1.95, 3.35)):
                geo.tube('seam', [self.skin(x + (lo + 2) * .3 % 1.1, lo + (hi - lo) * i / 12, .002)[0] for i in range(13)], .01, seam, 8)
        shell = U.growth('hull_barnacle', (.32, .29, .22), (.66, .62, .5), .75, .02)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, segments=9, radius1=1.0, radius2=.38, depth=1.0, matrix=Matrix.Translation((0, 0, .5)))
        for v in bm.verts:
            v.co *= 1 + .2 * noise.noise(v.co * 5)
        barnacle = mesh_object('barnacle', bm, shell, False)
        weed = blob('hull_weed', U.growth('hull_slime', (.02, .06, .01), (.1, .15, .03), .6, .02), 4, ((.6, 2.5), (.4, 7)), 2)
        patches = [(R.uniform(-5, 5), R.uniform(-.6, 2.8)) for _ in range(110)]
        for cx, cs in patches:
            for _ in range(R.randint(12, 70)):
                at, normal = self.skin(cx + R.gauss(0, .13), cs + R.gauss(0, .1))
                o = link('barnacle', barnacle)
                k = R.uniform(.005, .019)
                o.location, o.scale = at, (k, k, k * R.uniform(.5, 1.0))
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = normal.to_track_quat('Z', 'Y')
        for _ in range(2600):
            at, normal = self.skin(R.uniform(-6, 6), R.uniform(1.4, 3.4) if R.random() < .7 else R.uniform(-1, 1.4))
            o = link('slime', weed)
            k = .005 + .028 * R.random()**2.5
            o.location, o.scale = at, (k * R.uniform(.7, 1.8), k, k * .12)
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = normal.to_track_quat('Z', 'Y')
        zinc = U.growth('zinc_anode', (.2, .22, .22), (.45, .47, .45), .6, .05)
        for x in (-2.0, .9, 3.8):
            at, normal = self.skin(x, 1.15, .03)
            o = geo.box('zinc', (.46, .12, .05), (0, 0, 0), zinc, .02)
            o.location = at
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = normal.to_track_quat('Z', 'Y')
        keel = [self.skin(x * .5 - 7, self.BILGE * math.pi / 4, 0) for x in range(29)]
        for (a, na), (b, nb) in zip(keel, keel[1:]):
            mid = (a + b) / 2 + na * .14
            o = geo.box('bilge_keel', (.52, .025, .3), (0, 0, 0), red, .006)
            o.location = mid
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = (-na).to_track_quat('Z', 'Y')
        xs2 = [i * .25 - 12 for i in range(97)]
        U.grid('ground', xs2, [i * .25 - 12 for i in range(97)],
               lambda x, y: (x, y, -2.4 + .2 * noise.noise(V((x * .4, y * .4, 0)))), M.scanned('brown_mud_02', 2.5, value=.6))

    def path(self, t):
        u = ease(t / SECONDS)
        x = -1.2 + 2.2 * u
        aim, n = self.skin(x + .15, 2.35)
        p = V((x, aim.y - 1.75, aim.z - .05))
        return p, aim, V((.08, 1, 0)).normalized()


SCENES = {'fishfarm': FishFarm, 'reef': Reef, 'hull': Hull}

if __name__ == '__main__':
    name = os.environ.get('SCENE', 'fishfarm')
    cls = SCENES[name]
    if name == 'fishfarm':
        cls.shots = lambda s: {'pen': ((-3.1, -3.3, 1.5), (.1, -.1, .25), 30, None, 4.0), 'tear': ((-.28, -.95, .3), (.15, .02, .14), 45, 5.6, 5.9),
                               'vehicle': ((1.35, -2.75, .25), (-.3, -1.05, -.2), 38, 5.6, 2.6)}
    elif name == 'reef':
        cls.shots = lambda s: {'transect': ((-3.0, -3.1, 1.5), (0, 0, -.1), 30, None, 3.0), 'coral': ((.4, -.25, s.floor(.4, -.25) + .55), (1.05, .6, s.floor(1.05, .6) + .12), 45, 5.6, 1.0),
                               'vehicle': ((1.6, -2.3, .85), (-.15, -.45, .35), 40, 5.6, 2.6)}
    else:
        cls.shots = lambda s: {'hull': ((-3.4, -5.2, .5), (.1, -1.6, 1.9), 28, None, 3.0), 'fouling': (tuple(s.skin(.4, 2.25, .75)[0] + V((-.35, 0, 0))), tuple(s.skin(.55, 2.35)[0]), 45, 5.6, 5.9),
                               'vehicle': ((1.7, -5.0, 1.75), (-.1, -2.9, 2.2), 38, 5.6, 2.6)}
    run(cls, name, SECONDS)
