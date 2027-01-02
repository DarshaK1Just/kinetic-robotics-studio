"""Thirteenth benchmark: a tracked excavator digs a trench, swings and dumps on a spoil heap. The ground follows the bucket.
Tracks run along x, the arm digs toward +x and dumps toward +y. Metres, z up.
  blender -b -P workbench/tools/studio/excavator.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, rod, run, slab  # noqa: E402

DURATION = 11.4
PIVOT = V((.45, -.16, 1.02))                       # boom foot in the upper body's frame
BOOM, STICK, BUCKET, WIDTH = 2.3, 1.45, .62, .58
# time: tip radius, tip height, bucket direction (deg), swing (deg)
KEYS = [(0.0, 3.55, .55, -55, 0), (1.5, 3.72, -.1, -85, 0), (4.2, 2.75, -.5, -160, 0), (5.3, 2.5, .22, -212, 0),
        (7.5, 2.85, 1.45, -205, 76), (8.8, 3.1, 1.5, -95, 76), (9.2, 3.1, 1.5, -95, 76), (11.4, 3.5, .62, -55, 0)]
DUMP_T = (7.7, 8.8)
TRACK_X, TRACK_Y = 1.2, .9                         # half length and half outer width of the footprint
MASS = dict(carbody=1500, upper=1450, boom=230, stick=130, bucket=110, soil=110)


def state(t):
    """Catmull-style blend: positions flow through the keys without stopping at each one."""
    for i in range(len(KEYS) - 1):
        a, b = KEYS[i], KEYS[i + 1]
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            out = []
            for k in range(1, 5):
                def slope(j):
                    p, n = KEYS[max(0, j - 1)], KEYS[min(len(KEYS) - 1, j + 1)]
                    q = KEYS[j]
                    d0, d1 = q[k] - p[k], n[k] - q[k]
                    return 0.0 if d0 * d1 <= 0 or n[0] == p[0] else (n[k] - p[k]) / (n[0] - p[0])
                h = b[0] - a[0]
                m0, m1 = slope(i) * h, slope(i + 1) * h
                u2, u3 = u * u, u * u * u
                out.append((2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * m0 + (-2 * u3 + 3 * u2) * b[k] + (u3 - u2) * m1)
            return out
    return list(KEYS[-1][1:])


def planar(t):
    """Boom foot, boom end, stick end, tip in (radius, height) of the arm's vertical plane, plus the swing angle."""
    r, z, beta, swing = state(t)
    beta = math.radians(beta)
    a = V((PIVOT.x, PIVOT.z))
    tip = V((r, z))
    wrist = tip - V((math.cos(beta), math.sin(beta))) * BUCKET
    d = wrist - a
    dist = min(d.length, BOOM + STICK - .002)
    u = d.normalized()
    p = (BOOM**2 - STICK**2 + dist**2) / (2 * dist)
    h = math.sqrt(max(0, BOOM**2 - p * p))
    elbow = a + u * p + V((-u.y, u.x)) * h                                    # elbow above the line
    return a, elbow, a + u * dist, tip, beta, math.radians(swing), d.length / (BOOM + STICK)


def world(p, swing, y=PIVOT.y):
    return Matrix.Rotation(swing, 4, 'Z') @ V((p[0], y, p[1]))


def link_matrix(a, b, swing, y=PIVOT.y):
    d = b - a
    return Matrix.Rotation(swing, 4, 'Z') @ Matrix.Translation((a.x, y, a.y)) @ Matrix.Rotation(-math.atan2(d.y, d.x), 4, 'Y')


def cylinders(t):
    """Anchor pairs for the boom, stick and bucket rams, in world space."""
    a, e, w, tip, beta, swing, _ = planar(t)
    boom = link_matrix(a, e, swing)
    stick = link_matrix(e, w, swing)
    bucket = link_matrix(w, w + V((math.cos(beta), math.sin(beta))), swing)
    turn = Matrix.Rotation(swing, 4, 'Z')
    return dict(boom=(turn @ V((.85, PIVOT.y, .8)), boom @ V((1.35, 0, .05))),
                stick=(boom @ V((1.05, 0, .36)), stick @ V((-.32, 0, .07))),
                bucket=(stick @ V((.12, 0, .2)), bucket @ V((-.02, 0, .17))))


def base_height(x, y):
    h = .035 * noise.noise(V((x * 1.7, y * 1.7, 0))) + .012 * noise.noise(V((x * 7, y * 7, 3)))
    # trench already started in front of the machine
    inx = min(1.0, max(0.0, (x - 2.25) / .25)) * min(1.0, max(0.0, (4.25 - x) / .3))
    iny = min(1.0, max(0.0, (.38 - abs(y - PIVOT.y)) / .1))
    return h - .36 * inx * iny * (1 + .12 * noise.noise(V((x * 5, y * 5, 9))))


def dump_point():
    p = planar((DUMP_T[0] + DUMP_T[1]) / 2)
    return world((p[3].x - .25, 0), p[5])


PILE = dump_point()


class Ground:
    CELL = .045

    def __init__(self, mat):
        self.x0, self.y0 = -3.0, -3.6
        self.nx, self.ny = int(9.0 / self.CELL) + 1, int(8.6 / self.CELL) + 1
        verts, self.base, self.mound = [], [], []
        for j in range(self.ny):
            for i in range(self.nx):
                x, y = self.x0 + i * self.CELL, self.y0 + j * self.CELL
                d2 = (x - PILE.x)**2 + (y - PILE.y)**2
                z = base_height(x, y) + .34 * math.exp(-d2 / .22) * (1 + .25 * noise.noise(V((x * 6, y * 6, 1))))
                self.base.append(z)
                self.mound.append(math.exp(-d2 / .09) * (1 + .5 * noise.noise(V((x * 11, y * 11, 2)))))
                verts.append((x, y, z))
        nx = self.nx
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(self.ny - 1) for i in range(nx - 1)]
        me = self.me = bpy.data.meshes.new('ground')
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new(name='UVMap')
        for loop in me.loops:
            co = verts[loop.vertex_index]
            uv.data[loop.index].uv = (co[0], co[1])
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        link('ground', me)
        self.z, self.done = list(self.base), 0.0

    def height(self, x, y):
        i, j = int((x - self.x0) / self.CELL), int((y - self.y0) / self.CELL)
        if 0 <= i < self.nx - 1 and 0 <= j < self.ny - 1:
            return self.z[j * self.nx + i]
        return 0.0

    def update(self, t):
        if t < self.done:
            self.z, self.done = list(self.base), 0.0
        s = self.done
        while s < min(t, 5.0):                                             # cut along the teeth while digging
            s += 1 / 96
            _, _, _, tip, _, swing, _ = planar(s)
            turn = Matrix.Rotation(swing, 4, 'Z')
            for k in range(-6, 7):
                p = turn @ V((tip.x, PIVOT.y + k * WIDTH / 13, tip.y))
                ci, cj = int((p.x - self.x0) / self.CELL), int((p.y - self.y0) / self.CELL)
                for j in range(max(0, cj - 1), min(self.ny, cj + 2)):
                    for i in range(max(0, ci - 2), min(self.nx, ci + 3)):
                        n = j * self.nx + i
                        self.z[n] = min(self.z[n], p.z + .004 * noise.noise(V((i * .4, j * .4, 0))))
        self.done = t
        grow = ease((t - DUMP_T[0] - .25) / (DUMP_T[1] - DUMP_T[0]))
        for n, v in enumerate(self.me.vertices):
            v.co.z = self.z[n] + .17 * grow * self.mound[n]
        self.me.update()


def plate(name, profile, width, mat, bevel=.012, offset=0.0):
    """A solid from a side profile (x, z), `width` thick across y."""
    bm = bmesh.new()
    a = [bm.verts.new((x, offset - width / 2, z)) for x, z in profile]
    b = [bm.verts.new((x, offset + width / 2, z)) for x, z in profile]
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    n = len(profile)
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    return geo.obj(name, bm, mat, False, bevel)


class Excavator:
    def __init__(self, m):
        R = random.Random(11)
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            if o.type == 'MESH' and any(mod.type == 'BEVEL' and mod.width > .035 for mod in o.modifiers):
                for p in o.data.polygons:
                    p.use_smooth = True
                for mod in o.modifiers:
                    if mod.type == 'BEVEL':
                        mod.segments, mod.harden_normals = 6, True
            return o
        # undercarriage
        flat, radius = 1.9, .27
        length = 2 * flat + math.tau * radius
        shoe = box('shoe', (.1, .36, .045), (0, 0, -5), m['track'], .006)
        grouser = box('grouser', (.026, .36, .03), (0, 0, -5), m['track'], .004)
        shoe_me, grouser_me = shoe.data, grouser.data
        for o in (shoe, grouser):
            bpy.data.objects.remove(o)
        n = 44
        for side in (-1, 1):
            for i in range(n):
                s = i * length / n
                if s < flat:
                    p, a = V((-flat / 2 + s, 0, .03)), 0
                elif s < flat + math.pi * radius:
                    q = (s - flat) / radius
                    p, a = V((flat / 2 + radius * math.sin(q), 0, .03 + radius - radius * math.cos(q))), q
                elif s < 2 * flat + math.pi * radius:
                    p, a = V((flat / 2 - (s - flat - math.pi * radius), 0, .03 + 2 * radius)), math.pi
                else:
                    q = (s - 2 * flat - math.pi * radius) / radius
                    p, a = V((-flat / 2 - radius * math.sin(q), 0, .03 + radius + radius * math.cos(q))), math.pi + q
                rot = Matrix.Rotation(-a, 4, 'Y')
                for name, me, at in (('shoe', shoe_me, p), ('grouser', grouser_me, p + rot @ V((0, 0, -.03)))):
                    o = mine(link(name, me))
                    o.matrix_world = Matrix.Translation((at.x, side * .72, at.z)) @ rot
            for x, r in ((-.95, .23), (.95, .23), (-.45, .1), (0, .1), (.45, .1)):
                z = .3 if r > .2 else .15
                mine(geo.cyl('wheel', (x, side * .6, z), (x, side * .84, z), r, m['dark'], 32, .008))
                mine(geo.cyl('hub', (x, side * .84, z), (x, side * .86, z), r * .45, m['steel'], 20, .004))
            mine(box('side_frame', (1.75, .24, .2), (0, side * .72, .3), m['dark'], .03))
        mine(box('carbody', (1.0, 1.1, .22), (0, 0, .36), m['dark'], .04))
        mine(geo.cyl('slew_ring', (0, 0, .47), (0, 0, .64), .52, m['steel'], 64, .008))
        # upper structure
        u = self.upper = geo.empty('upper', (0, 0, 0))
        def up(o):
            return mine(o, u)
        up(box('deck', (2.05, 1.5, .14), (-.18, 0, .71), m['dark'], .03))
        up(box('counterweight', (.46, 1.52, .62), (-1.3, 0, .98), m['yellow'], .2))
        up(box('engine_cover', (1.05, .54, .52), (-.62, -.48, 1.04), m['yellow'], .09))
        up(box('tank', (.5, .42, .46), (.25, -.54, 1.01), m['yellow'], .06))
        for i in range(9):
            up(box('louvre', (.5, .006, .018), (-.7, -.752, .9 + i * .035), m['dark'], .002))
        # cab: frame posts, roof and glass
        cx, cy = .18, .45
        up(box('cab_floor', (1.06, .62, .24), (cx, cy, .9), m['yellow'], .05))
        for x in (-.34, .16, .68):
            for y in (.16, .74):
                up(box('cab_post', (.055, .055, .86), (x, y, 1.45), m['dark'], .012))
        up(box('cab_roof', (1.13, .69, .09), (cx - .01, cy, 1.92), m['yellow'], .04))
        for name, size, at in (('glass', (.006, .53, .8), (.69, cy, 1.45)), ('glass', (.006, .53, .8), (-.345, cy, 1.45)),
                               ('glass', (.96, .006, .8), (cx, .745, 1.45)), ('glass', (.96, .006, .8), (cx, .155, 1.45))):
            up(box(name, size, at, m['glass'], 0))
        up(box('seat', (.25, .32, .1), (-.06, cy, 1.15), m['dark'], .03))
        up(box('seat_back', (.09, .32, .4), (-.2, cy, 1.38), m['dark'], .035))
        up(box('console', (.22, .09, .18), (.22, cy - .22, 1.18), m['dark'], .02))
        up(box('work_lamp', (.08, .12, .06), (.74, cy, 1.9), m['dark'], .012))
        up(box('work_lens', (.004, .09, .04), (.783, cy, 1.9), m['glow'], 0))
        up(geo.cyl('beacon', (-.2, cy, 1.965), (-.2, cy, 2.05), .04, m['amber'], 24, .012))
        up(geo.tube('handrail', [(-1.05, -.76, 1.3), (-1.05, -.77, 1.52), (-.2, -.77, 1.52), (-.2, -.76, 1.3)], .016, m['dark'], 12))
        up(geo.cyl('exhaust', (-.95, -.45, 1.3), (-.95, -.45, 1.62), .045, m['dark'], 24, .004))
        up(geo.text('KINETIC  EX35', (-.62, -.7525, 1.2), m['dark'], .095, (math.pi / 2, 0, 0)))
        for y in (PIVOT.y - .15, PIVOT.y + .15):
            up(box('boom_foot', (.28, .05, .42), (PIVOT.x - .02, y, .94), m['yellow'], .02))
        up(geo.cyl('foot_pin', (PIVOT.x, PIVOT.y - .19, PIVOT.z), (PIVOT.x, PIVOT.y + .19, PIVOT.z), .055, m['steel'], 32, .006))
        # arm
        self.boom = geo.empty('boom', (0, 0, 0))
        self.stick = geo.empty('stick', (0, 0, 0))
        self.bucket = geo.empty('bucket', (0, 0, 0))
        mine(plate('boom_beam', [(-.1, -.1), (.35, -.12), (1.05, .06), (1.75, -.03), (BOOM + .06, -.09), (BOOM + .06, .09), (1.65, .2), (1.08, .34), (.45, .17), (-.1, .11)], .2, m['yellow'], .025), self.boom)
        mine(plate('stick_beam', [(-.42, .02), (-.3, .13), (.18, .17), (STICK + .03, .055), (STICK + .03, -.06), (.05, -.12), (-.38, -.03)], .15, m['yellow'], .02), self.stick)
        for parent, points, w in ((self.boom, ((0, 0), (1.35, .05), (1.05, .36), (BOOM, 0)), .24), (self.stick, ((0, 0), (-.32, .07), (.12, .2), (STICK, 0)), .2)):
            for x, z in points:
                mine(geo.cyl('pin', (x, -w / 2 - .025, z), (x, w / 2 + .025, z), .04, m['steel'], 28, .005), parent)
        shell = [(-.03, -.045), (.01, .13), (.12, .245), (.27, .28), (.43, .21), (.62, .004), (.6, -.014), (.42, .18), (.27, .25), (.13, .217), (.035, .115), (.0, -.04)]
        for y in (-WIDTH / 2, WIDTH / 2):
            mine(plate('bucket_side', [(-.03, -.045), (.01, .13), (.12, .245), (.27, .28), (.43, .21), (.62, .004), (.4, .0)], .018, m['bucket'], .004, y), self.bucket)
        mine(plate('bucket_shell', shell, WIDTH, m['bucket'], .003), self.bucket)
        mine(box('cutting_edge', (.08, WIDTH + .03, .022), (.6, 0, .004), m['steel'], .004), self.bucket)
        for i in range(4):
            y = -WIDTH / 2 + .06 + i * (WIDTH - .12) / 3
            mine(plate('tooth', [(.62, -.016), (.74, -.002), (.62, .022)], .05, m['steel'], .003, y), self.bucket)
        for y in (-.09, .09):
            mine(plate('bucket_ear', [(-.07, -.01), (.0, .22), (.09, .19), (.1, .02)], .024, m['bucket'], .006, y), self.bucket)
        mine(geo.cyl('bucket_pin', (0, -.14, 0), (0, .14, 0), .036, m['steel'], 24, .004), self.bucket)
        self.rams = {k: (rod('ram_barrel', 1, .055, .055, m['dark']), rod('ram_rod', 1, .03, .03, m['chrome'])) for k in ('boom', 'stick', 'bucket')}
        for a, b in self.rams.values():
            mine(a), mine(b)
        self.barrel = {}
        for k in self.rams:
            lengths = [(q - p).length for p, q in (cylinders(i * DURATION / 240)[k] for i in range(241))]
            self.barrel[k] = min(lengths) * .93
        # soil heaped in the bucket, and clods that fall when it empties
        clod = bmesh.new()
        bmesh.ops.create_icosphere(clod, subdivisions=2, radius=1)
        for v in clod.verts:
            v.co *= 1 + .4 * noise.noise(v.co * 2.3)
        me = bpy.data.meshes.new('clod')
        clod.to_mesh(me)
        clod.free()
        me.materials.append(m['clod'])
        self.load = geo.empty('load', (0, 0, 0))
        self.load.parent = self.bucket
        for i in range(150):
            o = mine(link('load_clod', me), self.load)
            x = R.uniform(.08, .5)
            o.location = (x, R.uniform(-.25, .25), R.uniform(-.06, .17) * (1 - abs(x - .29) / .3))
            o.scale = (R.uniform(.025, .065),) * 3
            o.rotation_euler = (R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3))
        self.falling = []
        for i in range(240):
            o = link('falling_clod', me)
            o.scale = (R.uniform(.012, .05),) * 3
            self.falling.append((o, DUMP_T[0] + (i / 240) * (DUMP_T[1] - DUMP_T[0] - .1), V((R.uniform(-.2, .2), R.uniform(-.25, .25), 0)), R.uniform(0, 6)))
        self.loose = me

    def at(self, t, ground):
        a, e, w, tip, beta, swing, _ = planar(t)
        self.upper.rotation_euler = (0, 0, swing)
        self.boom.matrix_world = link_matrix(a, e, swing)
        self.stick.matrix_world = link_matrix(e, w, swing)
        self.bucket.matrix_world = link_matrix(w, w + V((math.cos(beta), math.sin(beta))), swing)
        for k, (p, q) in cylinders(t).items():
            barrel, shaft = self.rams[k]
            d = (q - p).normalized()
            aim_rod(barrel, p, p + d * .9)
            barrel.scale = (1, 1, self.barrel[k])
            aim_rod(barrel, p, q)
            aim_rod(shaft, p + d * self.barrel[k] * .6, q)
            shaft.scale = (1, 1, max(.02, (q - p).length - self.barrel[k] * .6))
        fill = ease((t - 2.2) / 2.4) * (1 - ease((t - DUMP_T[0] - .1) / .65))
        self.load.scale = (1, 1, max(.01, fill))
        for o in self.load.children:
            o.hide_render = o.hide_viewport = fill < .04
        lip = world((w.x + math.cos(beta) * .35, w.y + math.sin(beta) * .35), swing)
        for o, born, jitter, spin in self.falling:
            age = t - born
            if age < 0:
                o.hide_render = o.hide_viewport = True
                continue
            o.hide_render = o.hide_viewport = False
            p0, p1, p2, p3, b0, sw0, _ = planar(born)
            start = world((p2.x + math.cos(b0) * .38, p2.y + math.sin(b0) * .38), sw0) + jitter * .5
            p = start + jitter * age * .7 - Z * (4.9 * age * age)
            floor = ground.height(p.x, p.y) + o.scale.x * .5
            if p.z < floor:
                q = start + jitter * .7 * math.sqrt(max(0, start.z - floor) / 4.9) + jitter * .6
                p = V((q.x, q.y, ground.height(q.x, q.y) + o.scale.x * .5))
                d2 = (p.x - PILE.x)**2 + (p.y - PILE.y)**2
                p.z += .17 * ease((t - DUMP_T[0] - .25) / (DUMP_T[1] - DUMP_T[0])) * math.exp(-d2 / .09)
            o.location = p
            o.rotation_euler = (spin + min(age, .6) * 5, spin * 2, 0)


def tip_margin(t):
    """Distance of the combined centre of mass inside the track rectangle."""
    a, e, w, tip, beta, swing, _ = planar(t)
    turn = Matrix.Rotation(swing, 4, 'Z')
    fill = ease((t - 2.2) / 2.4) * (1 - ease((t - DUMP_T[0] - .1) / .65))
    centre = w + V((math.cos(beta), math.sin(beta))) * .3
    parts = [(MASS['carbody'], V((0, 0, .35))), (MASS['upper'], turn @ V((-.55, 0, 1.05))), (MASS['boom'], world((a + e) / 2, swing)),
             (MASS['stick'], world((e + w) / 2, swing)), (MASS['bucket'] + MASS['soil'] * fill, world(centre, swing))]
    com = sum((p * m for m, p in parts), V()) / sum(m for m, _ in parts)
    return min(TRACK_X - abs(com.x), TRACK_Y - abs(com.y))


class Site(Stage):
    EXPOSURE = -.35
    MOTION_FSTOP = 8

    def __init__(self):
        super().__init__()
        N, L = self.s.world.node_tree.nodes, self.s.world.node_tree.links
        env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
        env.image = bpy.data.images.load(f'{M.LIB}/meadow_2/env.hdr')
        mapping.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('SKY', 130))))
        L.new(tc.outputs['Generated'], mapping.inputs[0])
        L.new(mapping.outputs[0], env.inputs[0])
        L.new(env.outputs[0], N['Background'].inputs[0])
        N['Background'].inputs[1].default_value = 1.0

    def build(self):
        R = random.Random(2)
        plain = M.plain
        m = self.m = dict(
            soil=M.scanned('brown_mud_dry', 1.5, bump=1.5, rough=(.75, 1.0)), clod=M.scanned('brown_mud_02', .5, value=1.5, bump=.8, rough=(.8, 1.0)),
            yellow=M.paint('plant_yellow', (.78, .38, .004), .34, wear=.8, grime=.9), dark=M.paint('dark_paint', (.018, .019, .021), .42, wear=.7),
            bucket=M.paint('bucket_paint', (.05, .045, .038), .55, wear=1.6, grime=1.2), track=M.metal('track_steel', (.09, .08, .07), .55, grime=1.2),
            steel=M.metal('pin_steel', (.35, .36, .37), .34, grime=.6), chrome=plain('chrome', (.7, .72, .74), .12, metallic=1.0),
            glass=plain('cab_glass', (.25, .34, .38), .02, transmission=1.0), glow=plain('glow', (1, 1, 1), .3, emit=(1, .95, .85), strength=3),
            amber=plain('amber', (.8, .25, .01), .2, emit=(1, .35, .02), strength=.8), pipe=M.paint('site_pipe', (.35, .08, .02), .6, grime=1),
            barrier=M.paint('barrier', (.75, .11, .01), .5, grime=.8), white=plain('band', (.7, .7, .68), .5))
        M.weather_plant(m, (.09, .055, .03), (.3, .22, .13))
        self.ground = Ground(m['soil'])
        # ground out to the horizon around the dug patch
        for name, x0, x1, y0, y1 in (('far', -600, -3.0, -600, 600), ('far', 6.0, 600, -600, 600), ('far', -3.0, 6.0, -600, -3.6), ('far', -3.0, 6.0, 4.98, 600)):
            slab(name, x0, x1, y0, y1, m['soil'], -.012)
        self.rig = Excavator(m)
        for i in range(380):
            x, y = R.uniform(-2.8, 5.8), R.uniform(-3.4, 4.7)
            if abs(y) < 1.0 and abs(x) < 1.5:
                continue
            o = link('stone', self.rig.loose)
            s = R.uniform(.01, .038) * (1.8 if R.random() < .05 else 1)
            o.location, o.scale = (x, y, base_height(x, y) + s * .25), (s, s, s * .7)
        for i in range(4):
            geo.cyl('drain_pipe', (1.2, -2.55 - i * .24, .11), (3.9, -2.55 - i * .24, .11), .11, m['pipe'], 32, .008)
        for i in range(7):
            x = -2.2 + i * 1.15
            box('barrier_board', (.9, .03, .2), (x, 4.55, .55), m['barrier'], .01)
            box('barrier_band', (.3, .034, .2), (x, 4.55, .55), m['white'], .004)
            for dx in (-.38, .38):
                box('barrier_leg', (.035, .035, .5), (x + dx, 4.55, .25), m['white'], .004)
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 3.2, math.radians(.6), (1, .93, .83)
        link('sun', data).rotation_euler = (math.radians(48), math.radians(6), math.radians(35))

    def pose(self, t):
        self.ground.update(t)
        self.rig.at(t, self.ground)

    def camera_at(self, s, t):
        s = ease(s)
        a = math.radians(-40 + 24 * s)
        eye = V((.9 + 7.4 * math.cos(a), 7.4 * math.sin(a), 2.45 + .35 * s))
        look = V((1.75 - .35 * ease((t - 5.3) / 2.2), .2 + .8 * ease((t - 5.3) / 2.2), .75))
        return eye, look, 42

    def shots(self):
        return {'dig': ((5.6, -3.3, 1.45), (2.3, -.1, .35), 50, 8, 3.4), 'machine': ((5.8, -5.2, 2.6), (1.1, .2, .8), 40, None, 5.9),
                'dump': ((4.6, 5.0, 2.1), (PILE.x - .1, PILE.y - .5, .8), 45, 8, 8.35), 'bucket': ((4.9, -2.3, 1.0), (3.05, -.16, .2), 60, 5.6, 2.4)}

    def qa(self):
        """Arm reach, ram stroke ratios, stick and bucket clearance, dig depth, and static tipping margin."""
        reach, margin, depth, clear_tracks, stick_ground = [], [], [], [], []
        rams = {'boom': [], 'stick': [], 'bucket': []}
        tip_speed, prev = 0, None
        hz = 60
        for i in range(int(DURATION * hz) + 1):
            t = i / hz
            a, e, w, tip, beta, swing, frac = planar(t)
            reach.append(frac)
            margin.append(tip_margin(t))
            depth.append(tip.y)
            for k, (p, q) in cylinders(t).items():
                rams[k].append((q - p).length)
            self.ground.update(t)
            mid = w + (e - w) * .15
            p = world(mid, swing)
            stick_ground.append(p.z - .09 - self.ground.height(p.x, p.y))
            for q in (tip, w, w + V((math.cos(beta), math.sin(beta))) * .3):
                p = world(q, swing)
                dx, dy = abs(p.x) - TRACK_X, abs(p.y) - TRACK_Y
                if p.z < .62:
                    clear_tracks.append(max(dx, dy))
            now = world(tip, swing)
            if prev:
                tip_speed = max(tip_speed, (now - prev).length * hz)
            prev = now
        hidden = []
        for i in range(int(DURATION * 24)):
            t = i / 24
            self.at(t)
            eye, look, lens = self.camera_at(i / (DURATION * 24 - 1), t)
            a, e, w, tip, beta, swing, _ = planar(t)
            centre = world(w + V((math.cos(beta), math.sin(beta))) * .3, swing)
            name = self.first_hit(eye, centre, through=('load_clod', 'falling_clod', 'bucket_side', 'bucket_shell', 'bucket_ear', 'bucket_pin', 'cutting_edge', 'tooth', 'ground', 'stone', 'ram_barrel', 'ram_rod', 'stick_beam', 'pin'), stop_short=.3)
            if name:
                hidden.append((i, name))
        stroke = {k: dict(min_mm=round(min(v) * 1000), max_mm=round(max(v) * 1000), ratio=round(max(v) / min(v), 2)) for k, v in rams.items()}
        return dict(seconds=DURATION, peak_arm_extension=round(max(reach), 3), dig_depth_mm=round(-min(depth) * 1000), rams=stroke,
                    bucket_to_tracks_mm=round(min(clear_tracks) * 1000) if clear_tracks else None, stick_end_above_ground_mm=round(min(stick_ground) * 1000),
                    min_tipping_margin_mm=round(min(margin) * 1000), assumed_masses_kg=MASS, peak_tip_speed_m_s=round(tip_speed, 2),
                    camera_frames_bucket_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted kinematics on a height-field ground; static tipping only with assumed masses; no soil mechanics, hydraulic pressure or track contact')


if __name__ == '__main__':
    run(Site, 'excavator', DURATION)
