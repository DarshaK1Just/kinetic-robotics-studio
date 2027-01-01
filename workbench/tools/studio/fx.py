"""Welding effects, each a pure function of time so any frame can be rendered alone:
arc and light, molten pool, bead with cooling glow, heat stain, spatter, sparks and fume."""
import math
import random
import bmesh
import bpy
import numpy as np
from mathutils import Vector as V
import geo, kinematics as K, materials as M

G = 9.81


def _mesh(name, mat):
    o = geo.obj(name, bmesh.new(), mat, True)
    o['fx'] = True
    return o


def _fill(o, verts, faces, attr=None):
    o.data.clear_geometry()
    o.data.from_pydata(verts, [], faces)
    for p in o.data.polygons:
        p.use_smooth = True
    if attr is not None:
        a = o.data.attributes.new('heat', 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.array(attr, np.float32))
    o.data.update()


def _hot_material(name, base, rough, metallic, colours, strength, mottled=False):
    """Emission driven by the per-vertex 'heat' attribute (0 cold, 1 molten)."""
    m, N, L, P = M._new(name)
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'heat'
    ramp = N.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0, (*colours[0], 1)
    e[1].position, e[1].color = 1, (*colours[-1], 1)
    for i, c in enumerate(colours[1:-1], 1):
        ramp.color_ramp.elements.new(i / (len(colours) - 1)).color = (*c, 1)
    L.new(at.outputs['Fac'], ramp.inputs[0])
    L.new(ramp.outputs[0], P.inputs['Emission Color'])
    L.new(M._math(N, L, 'MULTIPLY', M._math(N, L, 'POWER', at.outputs['Fac'], 2.4), strength), P.inputs['Emission Strength'])
    if mottled:   # silver weld metal with darker islands of silica slag
        n = M._noise(N, L, 260, 4)
        island = M._ramp(N, L, n, .56, .62)
        L.new(M._mix(N, L, base, (.045, .038, .03), island), P.inputs['Base Color'])
        L.new(M._ramp(N, L, M._noise(N, L, 500, 3), .3, .7, rough * .7, rough * 1.4), P.inputs['Roughness'])
    else:
        P.inputs['Base Color'].default_value = (*base, 1)
        P.inputs['Roughness'].default_value = rough
    P.inputs['Metallic'].default_value = metallic
    return m


def _stain_material(name, colour, alpha):
    m, N, L, P = M._new(name)
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'heat'
    a = M._math(N, L, 'MULTIPLY', at.outputs['Fac'], M._ramp(N, L, M._noise(N, L, 90, 5), .25, .75))
    L.new(M._math(N, L, 'MULTIPLY', a, alpha), P.inputs['Alpha'])
    P.inputs['Base Color'].default_value = (*colour, 1)
    P.inputs['Roughness'].default_value = .42
    P.inputs['Metallic'].default_value = .7
    return m


class Weld:
    def __init__(self, cycle):
        self.cycle = cycle
        self.t0, self.t1 = cycle.time_of('weld'), cycle.time_of('retract')
        self.bead = _mesh('bead', _hot_material('weld_metal', (.36, .35, .34), .34, 1, [(0, 0, 0), (.22, .004, 0), (1, .09, .004), (1, .42, .08)], 16, True))
        self.stain_tan = _mesh('stain_tan', _stain_material('stain_tan', (.17, .095, .03), .75))
        self.stain_blue = _mesh('stain_blue', _stain_material('stain_blue', (.045, .065, .11), .6))
        self.sparks = _mesh('sparks', _hot_material('spark', (0, 0, 0), .5, 0, [(.25, .015, 0), (1, .15, .006), (1, .38, .05), (1, .72, .3)], 55))
        spat = _mesh('spatter', M.metal('spatter_ball', (.2, .17, .13), .36))
        self.spatter = spat
        rng = random.Random(3)
        self.balls = [(rng.uniform(0, .3), rng.choice((0, 1)), rng.uniform(.006, .03), rng.uniform(.00025, .0008)) for _ in range(110)]
        self.arc = geo.lathe('arc_core', (0, 0, -.0025), (0, 0, 1), [(.0001, 0), (.002, .0008), (.0027, .0025), (.002, .0042), (.0001, .005)],
                             M.plain('arc_plasma', (0, 0, 0), 1, emit=(.72, .84, 1), strength=2600), 20)
        self.pool = geo.lathe('pool', (0, 0, -.0015), (0, 0, 1), [(.0045, 0), (.004, .0015), (.0018, .003)],
                              M.plain('molten', (.05, .01, 0), .15, emit=(1, .36, .05), strength=22), 24)
        self.light = bpy.data.objects.new('arc_light', bpy.data.lights.new('arc_light', 'POINT'))
        bpy.context.scene.collection.objects.link(self.light)
        self.light.data.color, self.light.data.shadow_soft_size = (.52, .66, 1), .004
        self.warm = bpy.data.objects.new('pool_light', bpy.data.lights.new('pool_light', 'POINT'))
        bpy.context.scene.collection.objects.link(self.warm)
        self.warm.data.color, self.warm.data.shadow_soft_size = (1, .45, .12), .006
        for o in (self.arc, self.pool):
            o['fx'] = True
        self.fume, self.fume_map = self._fume()
        self.rate, rng = 300, random.Random(11)
        self.seeds = [(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.random(), rng.uniform(.14, .6), rng.uniform(.00028, .0006)) for _ in range(4096)]
        self.seeds = [(a, b, c, life * (2.2 if i % 13 == 0 else 1), r * (2.1 if i % 13 == 0 else 1)) for i, (a, b, c, life, r) in enumerate(self.seeds)]

    def _fume(self):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        o = geo.obj('fume', bm, None, False)
        o['fx'] = True
        m = bpy.data.materials.new('fume')
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        N.remove(N['Principled BSDF'])
        vol = N.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = (.62, .64, .68, 1)
        vol.inputs['Anisotropy'].default_value = .35
        tc, mapping, noise = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping'), N.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = 3.6, 5
        noise.inputs['Distortion'].default_value = 1.4
        L.new(tc.outputs['Object'], mapping.inputs[0])
        L.new(mapping.outputs[0], noise.inputs['Vector'])
        sep = N.new('ShaderNodeSeparateXYZ')
        L.new(tc.outputs['Object'], sep.inputs[0])
        h = M._math(N, L, 'ADD', sep.outputs['Z'], .5)                      # 0 at the weld, 1 at the top
        width = M._math(N, L, 'ADD', M._math(N, L, 'MULTIPLY', h, .36), .05)
        radius = M._math(N, L, 'SQRT', M._math(N, L, 'ADD', M._math(N, L, 'POWER', sep.outputs['X'], 2), M._math(N, L, 'POWER', sep.outputs['Y'], 2)), 0)
        core = M._ramp(N, L, M._math(N, L, 'DIVIDE', radius, width), 1.0, .2)
        top = M._ramp(N, L, h, 1.0, .35)
        wisps = M._ramp(N, L, noise.outputs['Fac'], .48, .68)
        d = M._math(N, L, 'MULTIPLY', M._math(N, L, 'MULTIPLY', core, top), wisps)
        L.new(M._math(N, L, 'MULTIPLY', d, 30), vol.inputs['Density'])
        L.new(vol.outputs[0], N['Material Output'].inputs['Volume'])
        o.data.materials.append(m)
        o.scale = (.46, .46, .8)
        return o, mapping

    def update(self, t):
        on = self.cycle.arc_on(t)
        tip, _ = K.fk(self.cycle.pose(t))
        length = self.cycle.welded(t)
        self._bead(t, length)
        self._spatter(length)
        self._sparks(t)
        for o in (self.arc, self.pool, self.light, self.warm):
            o.hide_render = o.hide_viewport = not on
        f = random.Random(int(round(t * 96)))
        p = V(tip)
        self.arc.location = p + V((-.001, 0, .001))
        self.arc.scale = (f.uniform(.75, 1.25),) * 3
        self.pool.location = p + V((0, -.004, 0))
        self.light.location = p + V((-.012, 0, .014))
        self.light.data.energy = 60 * f.uniform(.6, 1.35)
        self.warm.location = p + V((-.008, -.012, .006))
        self.warm.data.energy = 1.6
        age = t - self.t0
        self.fume.hide_render = self.fume.hide_viewport = not (0 < age and t < self.t1 + 1.2)
        self.fume.location = p + V((.02, 0, .39))
        self.fume_map.inputs['Location'].default_value = (.35 * math.sin(t * .9), .2 * math.cos(t * 1.3), -t * 1.25)

    def _bead(self, t, length):
        if length <= 0:
            for o in (self.bead, self.stain_tan, self.stain_blue):
                _fill(o, [], [])
            return
        x0, z0, leg = K.SEAM_X, K.SEAM_Z, .0062
        n_s, n_c = max(3, int(length / .0005) + 1), 14
        verts, heat, faces = [], [], []
        rng = np.random.default_rng(5)
        wobble = rng.normal(0, 1, 700)
        head = K.A[1] + length
        since = max(0.0, t - self.t1) if t > self.t1 else 0.0
        for i in range(n_s):
            y = K.A[1] + length * i / (n_s - 1)
            j = min(699, int((y - K.A[1]) / .0009))
            size = 1 + .045 * wobble[j]
            end = min(1.0, .45 + (head - y) / .006)                    # the pool tapers at the front
            behind = head - y + since * .012
            h = math.exp(-behind / .022) if since == 0 else math.exp(-behind / .02) * math.exp(-since / 1.3)
            for k in range(n_c):
                s = k / (n_c - 1)                                       # 0 on the base plate, 1 on the web
                ripple = .0005 * (.5 + .5 * math.cos(2 * math.pi * (y - .0022 * math.sin(math.pi * s)) / .0027))**2
                bulge = (math.sin(math.pi * s) * .0019 + ripple * math.sin(math.pi * s)**.5) * size * end
                bx, bz = x0 - leg * (1 - s) * size * end, z0 + leg * s * size * end
                verts.append((bx - bulge * .707, y, bz + bulge * .707))
                heat.append(h)
        for i in range(n_s - 1):
            for k in range(n_c - 1):
                a = i * n_c + k
                faces.append((a, a + 1, a + n_c + 1, a + n_c))
        _fill(self.bead, verts, faces, heat)
        for o, inner, outer, peak in ((self.stain_tan, .005, .019, 1.0), (self.stain_blue, .016, .031, .9)):
            verts, heat, faces = [], [], []
            n = max(2, int(length / .004) + 1)
            widths = (0, .3, .65, 1)
            for i in range(n):
                y = K.A[1] + length * i / (n - 1)
                fade = min(1.0, max(0.0, (head - y - .012) / .03)) * peak
                for side in (0, 1):
                    for w, a in zip(widths, (0, 1, .7, 0)):
                        d = inner + (outer - inner) * w
                        verts.append((x0 - d, y, z0 + .00012) if side == 0 else (x0 - .00012, y, z0 + d))
                        heat.append(a * fade)
            for i in range(n - 1):
                for side in (0, 1):
                    for k in range(3):
                        a = i * 8 + side * 4 + k
                        faces.append((a, a + 1, a + 9, a + 8))
            _fill(o, verts, faces, heat)

    def _spatter(self, length):
        verts, faces = [], []
        for along, side, off, r in self.balls:
            if along > length - .01:
                continue
            y = K.A[1] + along
            c = V((K.SEAM_X - off, y, K.SEAM_Z + r * .2)) if side == 0 else V((K.SEAM_X - r * .2, y, K.SEAM_Z + off))
            flat = V((1, 1, .45)) if side == 0 else V((.45, 1, 1))
            n = len(verts)
            for lat in (-.55, .55):
                for k in range(6):
                    a = k * math.pi / 3
                    verts.append(c + V((math.cos(a) * .83, math.sin(a) * .83, lat)) * r * flat)
            verts += [c + V((0, 0, r)) * flat, c - V((0, 0, r)) * flat]
            for k in range(6):
                j = (k + 1) % 6
                faces += [(n + k, n + j, n + 6 + j, n + 6 + k), (n + 6 + k, n + 6 + j, n + 12), (n + j, n + k, n + 13)]
        _fill(self.spatter, verts, faces)

    def _fly(self, birth, t, seed):
        """Position and velocity of one spark, with drag and bounces."""
        a, b, c, life, _ = seed
        origin, _d = K.fk(self.cycle.pose(birth))
        speed = .35 + 2.9 * c ** 3
        v = np.array([-.75 + a * .8, b * 1.0, .1 + .9 * (1 - abs(a)) * c + .25])
        v = v / np.linalg.norm(v) * speed
        p = origin + np.array([-.003, 0, .003])
        dt = 1 / 240
        steps = int((t - birth) / dt)
        tail = p.copy()
        tail_n = 2 + int(abs(b * 97) % 1 * 5)            # uneven streak lengths
        for i in range(steps):
            if i == steps - tail_n:
                tail = p.copy()
            v = v * (1 - .9 * dt) - np.array([0, 0, G]) * dt
            p = p + v * dt
            ground = K.SEAM_Z if (.88 < p[0] < 1.08 and abs(p[1]) < .19) else K.SEAM_Z - .012 if (.89 < p[0] < 1.27 and abs(p[1]) < 1.08) else 0.0
            if p[2] < ground:
                p[2], v[2], v[:2] = ground, -v[2] * .36, v[:2] * .62
            if p[0] > K.SEAM_X and p[2] < K.SEAM_Z + .12 and abs(p[1]) < .18:
                p[0], v[0] = K.SEAM_X, -abs(v[0]) * .4
        return p, (tail if steps >= tail_n else origin)

    def _sparks(self, t):
        verts, faces, heat = [], [], []
        first, last = int(max(0, (t - .6 - self.t0) * self.rate)), int((min(t, self.t1) - self.t0) * self.rate)
        for i in range(first, max(first, last)):
            seed = self.seeds[i % len(self.seeds)]
            birth = self.t0 + i / self.rate
            age, life, r = t - birth, seed[3], seed[4]
            if age < 0 or age > life:
                continue
            p, q = self._fly(birth, t, seed)
            d = V(p) - V(q)
            if d.length < 1e-4:
                d = V((0, 0, .001))
            if d.length > .06:
                d = d.normalized() * .06
            u = d.orthogonal().normalized()
            w = d.normalized().cross(u)
            n = len(verts)
            hot = max(.05, 1 - age / life)
            for c, rr, h in ((V(p) - d, r * .35, hot * .6), (V(p), r, hot)):
                for k in range(4):
                    a = k * math.pi / 2
                    verts.append(c + (u * math.cos(a) + w * math.sin(a)) * rr)
                    heat.append(h)
            faces += [(n + k, n + (k + 1) % 4, n + 4 + (k + 1) % 4, n + 4 + k) for k in range(4)]
            faces += [(n + 7, n + 6, n + 5, n + 4), (n, n + 1, n + 2, n + 3)]
        _fill(self.sparks, verts, faces, heat)
