"""Nineteenth benchmark: a greenhouse cart on pipe rails picks ripe tomatoes into a crate and leaves the green ones.
The rails run along x; the crop row is at +y. Metres, z up.
  blender -b -P workbench/tools/studio/harvest.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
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

CYCLE, PICKS = 3.6, 3
DURATION = CYCLE * PICKS
SHOULDER = V((0, .03, 1.02))
UPPER, FORE, TOOL = .34, .3, .15
FRUIT_R = .031
RIPE = [V((-.08, .43, 1.06)), V((.17, .45, .93)), V((.07, .44, 1.17))]
DROPS = [V((-.35, -.06, .93)), V((-.38, .01, .93)), V((-.32, .02, .93))]
CRATE = [V((-.35, -.06, .732 + FRUIT_R)), V((-.39, .02, .732 + FRUIT_R)), V((-.31, .035, .732 + FRUIT_R))]
ROW_Y = .52
IN, OUT = V((0, 1, 0)), V((-1, -.1, 0)).normalized()


def state(t):
    """Fruit-grip point, tool direction, finger opening and the index of the fruit being handled."""
    n = min(PICKS - 1, int(t / CYCLE))
    f = t / CYCLE - n
    fruit = RIPE[n]
    before = DROPS[n - 1] if n else V((-.12, .2, 1.12))
    d0 = OUT if n else IN
    near = fruit - IN * .11
    def turn(a, b, u):
        return a.lerp(b, ease(u)).normalized()
    if f < .24:
        u = ease(f / .24)
        p = before.lerp(near, u) + Z * .05 * math.sin(math.pi * u) - IN * .05 * math.sin(math.pi * u)
        return p, turn(d0, IN, f / .18), 1.0, n
    if f < .36:
        return near.lerp(fruit, ease((f - .24) / .12)), IN, 1.0, n
    if f < .44:
        return fruit, IN, 1 - ease((f - .36) / .08), n
    if f < .54:
        u = ease((f - .44) / .10)
        return fruit - IN * .09 * u - Z * .018 * u, IN, 0.0, n
    if f < .86:
        u = ease((f - .54) / .32)
        a = fruit - IN * .09 - Z * .018
        p = a.lerp(DROPS[n], u) - IN * .06 * math.sin(math.pi * u) + Z * .03 * math.sin(math.pi * u)
        return p, turn(IN, OUT, (f - .56) / .26), 0.0, n
    return DROPS[n], OUT, ease((f - .86) / .06), n


def fruit_at(i, t):
    """Where ripe fruit i is."""
    start, release = (i + .42) * CYCLE, (i + .88) * CYCLE
    if t < start:
        return RIPE[i]
    if t < release:
        return state(t)[0]
    fall = min(1.0, ((t - release) / .22)**2)
    return DROPS[i].lerp(CRATE[i], fall)


def joints(t):
    p, d, *_ = state(t)
    wrist = p - d * TOOL
    r = wrist - SHOULDER
    dist = max(abs(UPPER - FORE) + .002, min(r.length, UPPER + FORE - .001))
    u = r.normalized()
    hint = V((0, -.35, 1))
    side = (hint - u * hint.dot(u)).normalized()
    a = (UPPER**2 - FORE**2 + dist**2) / (2 * dist)
    return SHOULDER + u * a + side * math.sqrt(max(0, UPPER**2 - a * a)), wrist, p, d, r.length / (UPPER + FORE)


def tomato_mesh(name, mat, lobes):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x)
        k = 1 + .035 * math.cos(a * lobes) * (1 - v.co.z**2) + .012 * noise.noise(v.co * 3)
        v.co = V((v.co.x * k, v.co.y * k, v.co.z * .86 - .06 * max(0, v.co.z)**8))
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def leaflet_mesh(mat):
    """A toothed leaflet, cupped along its midrib, pointing along +X."""
    bm = bmesh.new()
    n = 14
    mid = [bm.verts.new((i / n, 0, .02 * math.sin(math.pi * i / n) - .12 * (i / n)**2)) for i in range(n + 1)]
    for s in (-1, 1):
        edge = []
        for i in range(n + 1):
            u = i / n
            w = .3 * math.sin(math.pi * min(1, u * .95 + .03))**.8 * (1 + (.22 if i % 2 else -.1))
            edge.append(bm.verts.new((u + (.03 if i % 2 else 0), s * w if 0 < i < n else 0, .09 * w / .3 - .12 * u * u)))
        for i in range(n):
            try:
                bm.faces.new((mid[i], mid[i + 1], edge[i + 1], edge[i]) if s < 0 else (edge[i], edge[i + 1], mid[i + 1], mid[i]))
            except ValueError:
                pass
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new('leaflet')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def leaf_material(name, colour):
    m = M.plain(name, colour, .45)
    N, L = m.node_tree.nodes, m.node_tree.links
    P = N['Principled BSDF']
    P.inputs['Subsurface Weight'].default_value = 0
    P.inputs['Transmission Weight'].default_value = .18
    L.new(M._mix(N, L, colour, tuple(c * 1.9 for c in colour), M._ramp(N, L, M._noise(N, L, 22, 4), .35, .65, 0, 1), 'MIX'), P.inputs['Base Color'])
    return m


class Glasshouse(Stage):
    EXPOSURE = -.15
    WORLD = ((.75, .82, .95, 1), .9)

    def build(self):
        R = random.Random(15)
        plain = M.plain
        m = self.m = dict(
            ground=plain('ground_cover', (.5, .51, .49), .6), seam=plain('cover_seam', (.25, .26, .25), .7), pipe=M.paint('rail_pipe', (.5, .52, .53), .3, wear=.8, grime=.8),
            white=M.paint('cart_white', (.62, .64, .64), .26, wear=.2, grime=.4), black=M.paint('black_anodised', (.022, .024, .028), .36, wear=.3),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.3), soft=plain('soft_finger', (.55, .56, .55), .55), lens=plain('lens', (.006, .01, .02), .03),
            steel=plain('steel', (.55, .57, .6), .22, metallic=1.0), crate=plain('crate', (.012, .03, .012), .45), slab=plain('grow_slab', (.6, .6, .58), .55),
            gutter=M.paint('gutter', (.4, .42, .42), .35, grime=1), stem=plain('stem', (.045, .11, .018), .6), string=plain('twine', (.6, .58, .5), .8),
            ripe=plain('ripe', (.5, .012, .004), .2), turning=plain('turning', (.6, .17, .005), .25), green=plain('unripe', (.14, .25, .02), .28),
            calyx=plain('calyx', (.04, .13, .015), .6), tyre=plain('tyre', (.016, .016, .018), .7))
        leaves = [leaf_material('leaf_a', (.022, .085, .01)), leaf_material('leaf_b', (.04, .12, .012))]
        slab('ground', -6, 6, -3, 3, m['ground'])
        for i in range(-6, 7):
            box('ground_seam', (.004, 6, .0006), (i * .9 + .2, 0, .0004), m['seam'], 0)
        for y in (-.22, .22):                                                # heating pipes that double as rails
            geo.cyl('rail', (-5, y, .055), (5, y, .055), .0255, m['pipe'], 32, 0)
            for x in range(-5, 6):
                box('rail_foot', (.04, .12, .03), (x * .8 + .1, y, .015), m['black'], .003)
        # meshes shared by the crop
        fruit = {k: tomato_mesh(k, m[k], 5 + i) for i, k in enumerate(('ripe', 'turning', 'green'))}
        leaflets = [leaflet_mesh(l) for l in leaves]
        def tomato(at, kind, r, name='fruit'):
            o = link(name, fruit[kind])
            o.location, o.scale = at, (r, r, r)
            o.rotation_euler = (R.uniform(-.25, .25), R.uniform(-.25, .25), R.uniform(0, 6.28))
            return o
        def sprig(name, at):
            e = geo.empty(name, at)
            for k in range(5):
                a = k * math.tau / 5
                p = [(0, 0, .027), (math.cos(a) * .012, math.sin(a) * .012, .03), (math.cos(a) * .024, math.sin(a) * .024, .024)]
                geo.tube('calyx', p, .0019, m['calyx'], 6).parent = e
            geo.tube('stalk', [(0, 0, .026), (0, .012, .045), (0, .035, .058)], .0027, m['calyx'], 6).parent = e
            return e
        def leaf(at, direction, size, mesh):
            """A compound leaf: a rib with leaflets either side and one at the end."""
            d = direction.normalized()
            side = d.cross(Z).normalized()
            rib = [at + d * size * u - Z * size * .35 * u * u for u in (0, .35, .7, 1)]
            geo.tube('rib', rib, .0026, m['stem'], 6)
            for u, s, k in ((.3, 1, .34), (.3, -1, .34), (.6, 1, .42), (.6, -1, .42), (1.0, 0, .5)):
                p = at + d * size * u - Z * size * .35 * u * u
                aim = (d * (.55 if s else 1) + side * s * .85 - Z * R.uniform(.05, .45)).normalized()
                o = link('leaflet', mesh)
                o.location = p
                o.rotation_mode = 'QUATERNION'
                o.rotation_quaternion = aim.to_track_quat('X', 'Z')
                o.scale = (size * k * R.uniform(.85, 1.15),) * 3
        for row_y, dense in ((ROW_Y + .06, True), (-1.25, False), (1.75, False)):
            box('gutter', (9, .19, .05), (0, row_y, .52), m['gutter'], .006)
            box('grow_slab', (9, .14, .07), (0, row_y, .58), m['slab'], .02)
            for x in range(-9, 10):
                geo.cyl('gutter_post', (x * .5 + .13, row_y, 0), (x * .5 + .13, row_y, .5), .012, m['steel'], 10, 0)
            geo.cyl('crop_wire', (-4.5, row_y, 2.45), (4.5, row_y, 2.45), .003, m['steel'], 6, 0)
            plants = [i * .27 - 2.0 for i in range(16)] if dense else [i * .3 - 3.0 for i in range(21)]
            for px in plants:
                sway = R.uniform(-.03, .03)
                stem = [V((px + R.uniform(-.02, .02) + sway * math.sin(k * 1.3), row_y + R.uniform(-.015, .015), .6 + k * .31)) for k in range(7)]
                geo.tube('stem', stem, .007, m['stem'], 8)
                geo.cyl('twine', stem[-1], (px, row_y, 2.45), .0016, m['string'], 6, 0)
                for k in range(15 if dense else 8):
                    h = R.uniform(.7, 2.3) if k > 2 else R.uniform(1.25, 1.75)
                    at = V((px, row_y, h))
                    a = R.uniform(0, 6.28)
                    direction = V((math.cos(a), math.sin(a), R.uniform(.1, .5)))
                    if dense and h < 1.35 and -.35 < px < .45 and direction.y < .25:
                        direction.y = abs(direction.y) + .35                   # pruned clear of the picking window
                    leaf(at, direction, R.uniform(.17, .28), R.choice(leaflets))
                if not dense or not -.3 < px < .38:
                    z = R.uniform(.82, 1.2)
                    for k in range(R.randint(4, 6)):
                        at = V((px + R.uniform(-.05, .05), row_y - .06 + R.uniform(-.03, .02), z - k * .028))
                        kind = R.choice(('ripe', 'turning', 'green', 'green'))
                        tomato(at, kind, R.uniform(.024, .032))
                        sprig('sprig', at).scale = (.9, .9, .9)
        # the picking window: three ripe fruit with unripe neighbours behind and beside them
        self.fruit, self.sprigs, self.green = [], [], []
        for p in RIPE:
            self.fruit.append(tomato(p, 'ripe', FRUIT_R, 'target'))
            self.sprigs.append(sprig('sprig', p))
            for dx, dy, dz, kind in ((.078, .074, -.022, 'green'), (-.074, .086, .016, 'turning'), (.014, .104, -.068, 'green')):
                at = p + V((dx, dy, dz))
                r = R.uniform(.024, .029)
                tomato(at, kind, r)
                sprig('sprig', at)
                self.green.append((at, r))
            geo.tube('truss', [p + V((0, .035, .058)), p + V((.01, .07, .075)), V((p.x + .02, ROW_Y + .05, p.z + .1))], .004, m['calyx'], 8)
        # cart
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o
        def soft(o):
            for poly in o.data.polygons:
                poly.use_smooth = True
            for mod in o.modifiers:
                if mod.type == 'BEVEL':
                    mod.segments, mod.harden_normals = 6, True
            return o
        for x in (-.4, .26):
            for y in (-.22, .22):
                mine(geo.cyl('wheel', (x, y - .022, .14), (x, y + .022, .14), .062, m['tyre'], 40, .008))
                mine(geo.cyl('wheel_hub', (x, y - .026, .14), (x, y + .026, .14), .024, m['steel'], 24, .002))
        soft(mine(box('chassis', (.86, .4, .16), (-.08, 0, .25), m['white'], .04)))
        mine(box('chassis_trim', (.6, .004, .02), (-.08, -.2015, .26), m['orange'], .001))
        mine(geo.text('KINETIC  HV1', (-.08, -.2018, .215), m['black'], .032, (math.pi / 2, 0, 0)))
        soft(mine(box('column', (.11, .11, .46), (.0, -.05, .56), m['white'], .025)))
        soft(mine(box('deck', (.34, .3, .025), (-.35, 0, .712), m['black'], .008)))
        for s in (-1, 1):
            mine(box('crate_side', (.2, .012, .09), (-.35, s * .11, .775), m['crate'], .003))
            mine(box('crate_end', (.012, .22, .09), (-.35 + s * .1, 0, .775), m['crate'], .003))
        mine(box('crate_floor', (.2, .22, .008), (-.35, 0, .728), m['crate'], .002))
        for i in range(16):
            at = V((-.35 + R.uniform(-.065, .065), R.uniform(-.075, .075), .748 + R.uniform(0, .008)))
            if min((at - c).xy.length for c in CRATE) > .055:
                mine(tomato(at, 'ripe', R.uniform(.019, .026), 'crated'))
        soft(mine(box('shoulder_base', (.1, .1, .1), (0, -.03, .84), m['black'], .02)))
        mine(geo.cyl('shoulder_column', (0, .0, .87), (0, SHOULDER.y, SHOULDER.z - .02), .036, m['white'], 40, .005))
        mine(geo.cyl('mast', (.24, -.13, .33), (.24, -.13, 1.42), .017, m['black'], 24, .002))
        soft(mine(box('camera_head', (.16, .055, .055), (.22, -.12, 1.45), m['white'], .016)))
        for x in (.175, .265):
            mine(geo.cyl('camera_lens', (x, -.096, 1.45), (x, -.088, 1.45), .014, m['lens'], 24, .001))
        def joint(name, r, length):
            e = geo.empty(name, (0, 0, 0))
            e.rotation_mode = 'QUATERNION'
            mine(geo.cyl(name, (0, 0, -length / 2), (0, 0, length / 2), r, m['black'], 48, r * .25), e)
            mine(geo.cyl(name + '_cap', (0, 0, length / 2 - .001), (0, 0, length / 2 + .006), r * .72, m['orange'], 40, .002), e)
            return e
        self.j = [joint('shoulder_joint', .044, .1), joint('elbow_joint', .037, .088), joint('wrist_joint', .029, .07)]
        self.upper = mine(rod('upper_arm', UPPER - .045, .034, .029, m['white'], 40))
        self.fore = mine(rod('forearm', FORE - .04, .029, .023, m['white'], 40))
        hand = self.hand = geo.empty('hand', (0, 0, 0))                            # +X is the approach direction
        mine(geo.cyl('wrist_roll', (-TOOL + .02, 0, 0), (-.08, 0, 0), .025, m['black'], 40, .004), hand)
        mine(geo.cyl('gripper_body', (-.082, 0, 0), (-.045, 0, 0), .04, m['white'], 48, .01), hand)
        mine(geo.cyl('gripper_ring', (-.06, 0, 0), (-.053, 0, 0), .0408, m['orange'], 48, .0006), hand)
        self.fingers = []
        for k in range(3):
            root = geo.empty('finger_root', (0, 0, 0))
            root.parent = hand
            root.rotation_euler = (k * math.tau / 3 + math.pi / 2, 0, 0)
            bend = geo.empty('finger_bend', (-.05, 0, .029))
            bend.parent = root
            mine(geo.tube('finger', [(0, 0, 0), (.027, 0, .012), (.052, 0, .012), (.07, 0, .001)], .0072, m['soft'], 14), bend)
            mine(geo.tube('fingertip', [(.068, 0, .002), (.078, 0, -.007)], .0078, m['soft'], 12), bend)
            self.fingers.append(bend)
        mine(geo.tube('arm_cable', [(-.03, -.08, .9), (-.07, -.1, 1.04), (-.04, -.05, 1.12)], .006, m['tyre'], 10))
        # glasshouse frame overhead and behind
        for x in (-3.0, -.75, 1.5, 3.75):
            for y in (-2.1, 2.4):
                box('house_post', (.07, .07, 3.2), (x, y, 1.6), m['white'], .006)
            box('truss_beam', (.05, 4.6, .07), (x, .15, 3.15), m['white'], .004)
        for y in (-2.1, -.6, .9, 2.4):
            box('glazing_bar', (7.2, .03, .04), (.4, y, 3.45), m['white'], .003)
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 2.6, math.radians(3), (1, .95, .86)
        link('sun', data).rotation_euler = (math.radians(38), math.radians(-18), math.radians(20))
        area('fill', (.6, -1.1, 1.5), 8, .9, (0, .3, 1.0), (.92, .95, 1))
        area('bounce', (0, -.3, .25), 3, 1.2, (0, .5, 1.1))

    def pose(self, t):
        elbow, wrist, p, d, _ = joints(t)
        bend = (elbow - SHOULDER).cross(wrist - elbow).normalized()
        for o, at in zip(self.j, (SHOULDER, elbow, wrist)):
            o.location, o.rotation_quaternion = at, bend.to_track_quat('Z', 'Y')
        aim_rod(self.upper, SHOULDER.lerp(elbow, .08), elbow)
        aim_rod(self.fore, elbow.lerp(wrist, .09), wrist)
        self.hand.location = p
        self.hand.rotation_euler = (0, 0, math.atan2(d.y, d.x))
        opening = state(t)[2]
        for o in self.fingers:
            o.rotation_euler = (0, -.36 * opening, 0)
        for i, (fruit, sprig) in enumerate(zip(self.fruit, self.sprigs)):
            fruit.location = sprig.location = fruit_at(i, t)

    def camera_at(self, s, t):
        s = ease(s)
        p = state(t)[0]
        eye = V((-1.42, -.72, 1.6)).lerp(V((-1.12, -.42, 1.52)), s)
        look = V((-.12, .2, .93)).lerp(V((p.x, p.y, p.z)), .18)
        return eye, look, 40

    def shots(self):
        return {'aisle': ((1.65, -.92, 1.55), (-.25, .25, .9), 35, 8, CYCLE * .3),
                'pick': (tuple(RIPE[0] + V((.36, -.2, .09))), tuple(RIPE[0] + V((0, -.03, 0))), 55, 5.6, CYCLE * .45),
                'crate': ((-.06, -.55, 1.22), (-.33, 0, .83), 50, 5.6, CYCLE * 1.9),
                'cart': ((1.15, -.9, 1.3), (-.15, .08, .82), 42, 8, CYCLE * 1.32)}

    def qa(self):
        """Grasp error, distance from fingers to unripe fruit, reach, speed and visibility of the ripe target."""
        err = [(state((i + .4) * CYCLE)[0] - RIPE[i]).length for i in range(PICKS)]
        hz = 120
        reach, gap, speed, prev = [], [], 0, None
        for k in range(int(DURATION * hz)):
            t = k / hz
            elbow, wrist, p, d, frac = joints(t)
            reach.append(frac)
            if prev:
                speed = max(speed, (p - prev).length * hz)
            prev = p.copy()
            side = d.cross(Z).normalized()
            up = side.cross(d)
            spread = .029 + .012 + state(t)[2] * .03
            points = [p + d * x + (side * math.cos(a) + up * math.sin(a)) * spread for x in (-.05, 0, .025) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
            for at, r in self.green:
                gap.append(min((q - at).length for q in points) - r - .008)
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            p = state(t)[0]
            name = self.first_hit(eye, p, through=('target', 'calyx', 'stalk', 'finger', 'fingertip', 'gripper_body', 'gripper_ring'), stop_short=.04)
            if name:
                hidden.append((f, name))
        return dict(seconds=round(DURATION, 2), picks=PICKS, cycle_s=CYCLE, grasp_error_mm=round(max(err) * 1000, 3), ripe_only=True,
                    min_finger_to_unripe_fruit_mm=round(min(gap) * 1000, 1), peak_arm_extension=round(max(reach), 3), peak_tool_speed_m_s=round(speed, 2),
                    camera_frames_target_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted picking; fruit positions are known in advance; no vision, ripeness sensing, stem cutting force or leaf contact modelled')


if __name__ == '__main__':
    run(Glasshouse, 'harvest', DURATION)
