"""Two outdoor crop and timber scenes. SCENE=orchard: the picking cart of harvest.py takes apples from a trellised
row. SCENE=forestry: a driverless forwarder loads a log from beside the track onto its bunk. Metres, z up.
  SCENE=... blender -b -P workbench/tools/studio/grove.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M, harvest as H, heavy, wheelchair as W  # noqa: E402
from stage import X, Y, Z, Stage, aim_rod, area, box, ease, link, rod, run, slab  # noqa: E402


def mesh_from(name, verts, faces, mats, index=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for mat in mats:
        me.materials.append(mat)
    for i, p in enumerate(me.polygons):
        p.use_smooth = smooth
        if index:
            p.material_index = index[i]
    return me


def rough(name, colour, scale, bump, second=None, rough_=.85):
    """A grained surface: colour mottled by noise, with noise bump."""
    m = M.plain(name, colour, rough_)
    N, L = m.node_tree.nodes, m.node_tree.links
    P = N['Principled BSDF']
    tc, mp = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale * .25)
    L.new(tc.outputs['Object'], mp.inputs[0])
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1.0, 6
    L.new(mp.outputs[0], n.inputs['Vector'])
    L.new(M._mix(N, L, colour, second or tuple(c * 2.2 for c in colour), M._ramp(N, L, n.outputs[0], .4, .62, 0, 1), 'MIX'), P.inputs['Base Color'])
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .8, bump
    L.new(n.outputs[0], b.inputs['Height'])
    L.new(b.outputs[0], P.inputs['Normal'])
    return m


def blades(name, mat, count, length, seed):
    """A tuft of grass."""
    R = random.Random(seed)
    verts, faces = [], []
    for i in range(count):
        a, r = R.uniform(0, 6.28), R.uniform(0, .05)
        root = V((r * math.cos(a), r * math.sin(a), 0))
        lean = V((math.cos(a), math.sin(a), 0)) * R.uniform(.1, .6)
        h = length * R.uniform(.5, 1.2)
        side = V((-math.sin(a), math.cos(a), 0)) * .004
        mid, tip = root + Z * h * .6 + lean * h * .3, root + Z * h * .85 + lean * h
        k = len(verts)
        verts += [root - side, root + side, mid + side * .7, mid - side * .7, tip]
        faces += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 4)]
    return mesh_from(name, verts, faces, [mat])


def strew(name, mesh, n, region, z, R, lo=.7, hi=1.3):
    for _ in range(n):
        x, y = region(R)
        o = link(name, mesh)
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, R.uniform(0, 6.28))
        o.scale = (R.uniform(lo, hi),) * 3


# ------------------------------------------------------------------ orchard
H.RIPE[:] = [V((-.08, .43, 1.06)), V((.17, .45, .93)), V((.07, .44, 1.17))]
H.FRUIT_R = APPLE = .036
H.CRATE[:] = [V((-.35, -.06, .732 + APPLE)), V((-.39, .02, .732 + APPLE)), V((-.31, .035, .732 + APPLE))]
WIRES, TREES = (.62, .95, 1.31, 1.68), [-2.75 + .62 * i for i in range(10)]


class Orchard(H.Glasshouse):
    EXPOSURE = -.35

    def __init__(self):
        super().__init__()
        heavy.sky(self.s, 'meadow_2', 200, .8)

    def build(self):
        R = random.Random(31)
        plain = M.plain
        m = self.m = dict(
            soil=M.scanned('brown_mud_dry', 1.6, value=.36, saturation=1.0), bark=rough('apple_bark', (.07, .045, .03), 60, .006),
            post=rough('trellis_post', (.16, .11, .065), 30, .004), wire=plain('wire', (.35, .36, .37), .3, metallic=1.0),
            white=M.paint('cart_white', (.62, .64, .64), .26, wear=.3, grime=1.0), black=M.paint('black_anodised', (.022, .024, .028), .36, wear=.5),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.5), soft=plain('soft_finger', (.55, .56, .55), .55), lens=plain('lens', (.006, .01, .02), .03),
            steel=plain('steel', (.55, .57, .6), .22, metallic=1.0), crate=M.paint('bin_green', (.02, .06, .025), .5, wear=.8, grime=1.2), tyre=plain('tyre', (.016, .016, .018), .75),
            stem=plain('stem', (.07, .05, .02), .7), calyx=plain('calyx', (.05, .03, .012), .7),
            ripe=rough('apple_red', (.3, .006, .004), 22, .0002, (.62, .1, .01), .25), turning=rough('apple_blush', (.48, .1, .01), 18, .0002, (.4, .36, .03), .28),
            green=rough('apple_green', (.22, .33, .03), 20, .0002, (.4, .42, .05), .3))
        grass = H.leaf_material('grass_blade', (.06, .13, .015))
        leaves = [H.leaf_material('apple_leaf_a', (.025, .08, .012)), H.leaf_material('apple_leaf_b', (.05, .12, .018))]
        for leaf_mat in leaves:
            leaf_mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .68
        m['soil'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08
        slab('ground', -14, 14, -12, 14, m['soil'])
        tufts = [blades('tuft', grass, 26, .07, i) for i in range(5)]
        for i, mesh in enumerate(tufts):                                  # grass alley either side of a bare strip
            strew('grass', mesh, 900, lambda R: (R.uniform(-5, 5), R.choice((R.uniform(-3.2, -.42), R.uniform(.95, 1.9), R.uniform(-.14, .14), R.uniform(2.8, 3.9)))), 0, R)
        apple = {k: H.tomato_mesh(k, m[k], 5) for k in ('ripe', 'turning', 'green')}
        for me in apple.values():
            for v in me.vertices:
                r = math.hypot(v.co.x, v.co.y)
                v.co.z = v.co.z * 1.08 - (.16 * max(0, 1 - r * 2.4) * (1 if v.co.z > 0 else -.6))      # stem and eye hollows
                v.co.xy *= 1 + .07 * v.co.z
        blade = [H.leaflet_mesh(l) for l in leaves]
        for me in blade:
            for v in me.vertices:
                v.co.y *= 1.75

        def fruit(at, kind, r, name='fruit'):
            o = link(name, apple[kind])
            o.location, o.scale = at, (r, r, r)
            o.rotation_euler = (R.uniform(-.25, .25), R.uniform(-.25, .25), R.uniform(0, 6.28))
            return o

        def stalk(name, at, r):
            e = geo.empty(name, at)
            geo.tube('stalk', [(0, 0, r * .8), (.002, .004, r + .012), (.004, .012, r + .024)], .0022, m['stem'], 6).parent = e
            return e

        def leaf(at, aim, size):
            """A leaf on its stalk: the petiole starts on the wood and the blade starts where it ends."""
            end = at + aim * .028
            geo.tube('petiole', [at, end], .0015, m['stem'], 5)
            o = link('leaflet', R.choice(blade))
            o.location = end
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = (aim - Z * R.uniform(.1, .6)).normalized().to_track_quat('X', 'Z')
            o.scale = (size,) * 3

        def clear(p):
            return not (-.36 < p.x < .44 and .82 < p.z < 1.32 and p.y < H.ROW_Y - .01)

        def limb(pts, r0, r1, n_leaves):
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                f = i / (len(pts) - 1)
                geo.cyl('branch', a, b, r0 + (r1 - r0) * f, m['bark'], 8, 0)
            for _ in range(n_leaves):
                i = R.randrange(len(pts) - 1)
                at = pts[i].lerp(pts[i + 1], R.random())
                aim = V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.4, .9))).normalized()
                if clear(at + aim * .09):
                    leaf(at, aim, R.uniform(.055, .085))

        for row_y, dense in ((H.ROW_Y + .04, True), (2.35, False), (4.3, False), (-3.4, False)):
            for i in range(-4, 5):
                geo.cyl('trellis_post', (i * 1.25 + .5, row_y + .05, 0), (i * 1.25 + .5, row_y + .05, 2.25), .035, m['post'], 14, .004)
            for z in WIRES:
                geo.cyl('wire', (-5, row_y + .012, z), (5, row_y + .012, z), .0018, m['wire'], 6, 0)
            for x in TREES:
                x += R.uniform(-.04, .04)
                trunk = [V((x + .018 * math.sin(k * 2.1 + x * 7), row_y + R.uniform(-.008, .008), k * .29)) for k in range(8)]
                limb(trunk, .027, .008, 40 if dense else 20)
                for z in WIRES:
                    for s in (-1, 1):                                    # scaffold branches trained along each wire
                        base = V((x, row_y, z - .06))
                        pts = [base] + [V((x + s * .3 * u, row_y + R.uniform(-.02, .02), z - .06 + .06 * min(1, u * 2) + R.uniform(-.012, .012))) for u in (.3, .65, 1.0)]
                        limb(pts, .011, .004, 34 if dense else 14)
                        for _ in range(3 if dense else 1):               # short fruiting spurs, some with an apple
                            a = pts[1].lerp(pts[3], R.random())
                            tip = a + V((R.uniform(-.05, .05), R.uniform(-.07, .01), R.uniform(-.06, .07)))
                            if not clear(tip):
                                tip.y = row_y + .04
                            limb([a, tip], .004, .002, 7 if dense else 2)
                            if R.random() < .55 and clear(tip):
                                r = R.uniform(.026, .036)
                                at = tip - Z * (r + .02)
                                if clear(at):
                                    fruit(at, R.choice(('ripe', 'turning', 'ripe')), r)
                                    stalk('sprig', at, r)
        # the picking window: three ripe apples on spurs, with unripe ones behind them
        self.fruit, self.sprigs, self.green = [], [], []
        for p in H.RIPE:
            self.fruit.append(fruit(p, 'ripe', APPLE, 'target'))
            self.sprigs.append(stalk('sprig', p, APPLE))
            knot = p + V((.01, .06, APPLE + .045))
            geo.tube('spur', [p + V((.004, .012, APPLE + .024)), knot, V((p.x + .05, H.ROW_Y + .04, p.z + .07)), V((.115, H.ROW_Y + .04, p.z + .02))], .005, m['bark'], 8)
            for _ in range(7):
                leaf(V((p.x + .05, H.ROW_Y + .03, p.z + .07)), V((R.uniform(-1, 1), R.uniform(-.1, 1), R.uniform(-.2, 1))).normalized(), .07)
            for dx, dy, dz, kind in ((.085, .085, -.03, 'green'), (-.08, .095, .02, 'turning')):
                at, r = p + V((dx, dy, dz)), R.uniform(.026, .031)
                fruit(at, kind, r)
                stalk('sprig', at, r)
                geo.tube('spur', [at + V((.004, .012, r + .024)), V((at.x + .02, H.ROW_Y + .04, at.z + .08))], .0035, m['bark'], 6)
                self.green.append((at, r))
        self.cart(m, fruit, R)
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 3.2, math.radians(.8), (1, .9, .74)
        link('sun', data).rotation_euler = (math.radians(46), math.radians(-34), math.radians(12))
        area('fill', (.6, -1.4, 1.5), 7, 1.0, (0, .3, 1.0), (.9, .94, 1))

    def cart(self, m, fruit, R):
        """The picking cart of harvest.py on ground wheels."""
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o

        def soft(o):
            for poly in o.data.polygons:
                poly.use_smooth = True
            return o
        for x in (-.4, .26):
            for y in (-.27, .27):
                mine(geo.cyl('wheel', (x, y - .045, .15), (x, y + .045, .15), .15, m['tyre'], 48, .03))
                mine(geo.cyl('wheel_hub', (x, y - .052, .15), (x, y + .052, .15), .075, m['orange'], 32, .006))
                mine(geo.cyl('wheel_cap', (x, y - .058, .15), (x, y + .058, .15), .028, m['steel'], 24, .003))
                for k in range(22):
                    a = k * math.tau / 22
                    mine(geo.box('tread', (.028, .096, .02), (x + .148 * math.cos(a), y, .15 + .148 * math.sin(a)), m['tyre'], .004, Matrix.Rotation(-a + math.pi / 2, 4, 'Y')))
        soft(mine(box('chassis', (.9, .38, .17), (-.08, 0, .34), m['white'], .045)))
        mine(box('chassis_trim', (.6, .004, .02), (-.08, -.1925, .35), m['orange'], .001))
        mine(geo.text('KINETIC  OV1', (-.08, -.193, .3), m['black'], .032, (math.pi / 2, 0, 0)))
        soft(mine(box('column', (.11, .11, .38), (.0, -.05, .6), m['white'], .025)))
        soft(mine(box('deck', (.34, .3, .025), (-.35, 0, .712), m['black'], .008)))
        mine(geo.cyl('deck_post', (-.35, 0, .42), (-.35, 0, .71), .03, m['black'], 24, .004))
        for s in (-1, 1):
            mine(box('crate_side', (.2, .012, .09), (-.35, s * .11, .775), m['crate'], .003))
            mine(box('crate_end', (.012, .22, .09), (-.35 + s * .1, 0, .775), m['crate'], .003))
        mine(box('crate_floor', (.2, .22, .008), (-.35, 0, .728), m['crate'], .002))
        for _ in range(16):
            at = V((-.35 + R.uniform(-.06, .06), R.uniform(-.068, .068), .757 + R.uniform(0, .008)))
            if min((at - c).xy.length for c in H.CRATE) > .06:
                mine(fruit(at, 'ripe', R.uniform(.022, .028), 'crated'))
        soft(mine(box('shoulder_base', (.1, .1, .1), (0, -.03, .84), m['black'], .02)))
        mine(geo.cyl('shoulder_column', (0, .0, .87), (0, H.SHOULDER.y, H.SHOULDER.z - .02), .036, m['white'], 40, .005))
        mine(geo.cyl('mast', (.24, -.13, .42), (.24, -.13, 1.42), .017, m['black'], 24, .002))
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
        self.upper = mine(rod('upper_arm', H.UPPER - .045, .034, .029, m['white'], 40))
        self.fore = mine(rod('forearm', H.FORE - .04, .029, .023, m['white'], 40))
        hand = self.hand = geo.empty('hand', (0, 0, 0))
        mine(geo.cyl('wrist_roll', (-H.TOOL + .02, 0, 0), (-.08, 0, 0), .025, m['black'], 40, .004), hand)
        mine(geo.cyl('gripper_body', (-.082, 0, 0), (-.045, 0, 0), .043, m['white'], 48, .01), hand)
        mine(geo.cyl('gripper_ring', (-.06, 0, 0), (-.053, 0, 0), .0438, m['orange'], 48, .0006), hand)
        self.fingers = []
        for k in range(3):
            root = geo.empty('finger_root', (0, 0, 0))
            root.parent = hand
            root.rotation_euler = (k * math.tau / 3 + math.pi / 2, 0, 0)
            bend = geo.empty('finger_bend', (-.05, 0, .034))
            bend.parent = root
            mine(geo.tube('finger', [(0, 0, 0), (.028, 0, .013), (.055, 0, .013), (.075, 0, .002)], .0075, m['soft'], 14), bend)
            mine(geo.tube('fingertip', [(.073, 0, .003), (.084, 0, -.007)], .008, m['soft'], 12), bend)
            self.fingers.append(bend)
        mine(geo.tube('arm_cable', [(-.03, -.08, .9), (-.07, -.1, 1.04), (-.04, -.05, 1.12)], .006, m['tyre'], 10))

    def camera_at(self, s, t):
        s = ease(s)
        p = H.state(t)[0]
        eye = V((-1.36, -1.0, 1.64)).lerp(V((-1.06, -.74, 1.54)), s)
        return eye, V((-.1, .22, .92)).lerp(p, .2), 40

    def shots(self):
        return {'row': ((2.3, -1.65, 1.55), (-.35, .35, .9), 35, 8, H.CYCLE * .3),
                'pick': (tuple(H.RIPE[0] + V((.34, -.27, .1))), tuple(H.RIPE[0] + V((0, -.03, 0))), 55, 5.6, H.CYCLE * .45),
                'bin': ((-.02, -.62, 1.24), (-.32, 0, .82), 50, 5.6, H.CYCLE * 1.9)}


def weather(mat, mud=0.0, dust=0.0, chips=0.0, mud_colour=(.06, .038, .02)):
    """Wear laid over a finished material: mud thrown up from the ground, dust on top faces, paint chipped to steel."""
    N, L = mat.node_tree.nodes, mat.node_tree.links
    P = N['Principled BSDF']

    def layer(socket, value, fac):
        inp = P.inputs[socket]
        a = inp.links[0].from_socket if inp.is_linked else (tuple(inp.default_value)[:3] if socket == 'Base Color' else inp.default_value)
        if socket == 'Base Color':
            L.new(M._mix(N, L, a, value, fac), inp)
        else:
            n = N.new('ShaderNodeMix')
            n.data_type = 'FLOAT'
            L.new(fac, n.inputs[0])
            if inp.is_linked:
                L.new(a, n.inputs[2])
            else:
                n.inputs[2].default_value = a
            n.inputs[3].default_value = value
            L.new(n.outputs[0], inp)

    def times(a, b):
        n = N.new('ShaderNodeMath')
        n.operation = 'MULTIPLY'
        L.new(a, n.inputs[0])
        L.new(b, n.inputs[1])
        return n.outputs[0]
    geom = N.new('ShaderNodeNewGeometry')
    pos, nor = N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeSeparateXYZ')
    L.new(geom.outputs['Position'], pos.inputs[0])
    L.new(geom.outputs['Normal'], nor.inputs[0])
    if chips:
        f = M._ramp(N, L, M._noise(N, L, 17, 9, .72), .64 - .05 * chips, .67 - .05 * chips)
        layer('Base Color', (.09, .055, .035), f)
        layer('Roughness', .55, f)
    if dust:
        f = times(M._ramp(N, L, nor.outputs['Z'], .55, .95, 0, dust), M._ramp(N, L, M._noise(N, L, 3.5, 8, .7), .35, .7))
        layer('Base Color', (.23, .17, .1), f)
        layer('Roughness', .85, f)
    if mud:
        low = M._ramp(N, L, pos.outputs['Z'], .15, mud, 1.0, 0.0)
        splash = N.new('ShaderNodeMath')
        splash.operation = 'ADD'
        L.new(low, splash.inputs[0])
        L.new(M._ramp(N, L, M._noise(N, L, 9, 10, .75), .38, .68, -.7, .55), splash.inputs[1])
        f = M._ramp(N, L, splash.outputs[0], .35, .62)
        layer('Base Color', mud_colour, f)
        layer('Roughness', .7, f)


def sawn_end(name):
    """A sawn face: growth rings round the pith, uneven colour and drying cracks."""
    mat = M.plain(name, (.5, .3, .12), .75)
    N, L = mat.node_tree.nodes, mat.node_tree.links
    P = N['Principled BSDF']
    tc, sep = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Object'], sep.inputs[0])

    def math_(op, a, b=None):
        n = N.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if hasattr(v, 'node'):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]
    y, z = sep.outputs['Y'], sep.outputs['Z']
    r = math_('SQRT', math_('ADD', math_('POWER', y, 2.0), math_('POWER', z, 2.0)))
    r = math_('ADD', r, math_('MULTIPLY', M._noise(N, L, 16, 5), .05))
    rings = M._ramp(N, L, math_('SINE', math_('MULTIPLY', r, 430.0)), .2, 1.0, 0, .7)
    base = M._mix(N, L, (.52, .34, .15), (.24, .12, .045), rings)
    base = M._mix(N, L, base, (.2, .11, .05), M._ramp(N, L, r, .015, .05, 1, 0))       # heartwood
    base = M._mix(N, L, base, (.16, .12, .08), M._ramp(N, L, M._noise(N, L, 14, 6), .5, .7, 0, .8))
    angle = math_('ARCTAN2', z, y)
    cracks = math_('MULTIPLY', M._ramp(N, L, math_('SINE', math_('MULTIPLY', angle, 5.0)), .985, 1.0), M._ramp(N, L, r, .02, .09, 1, 0))
    L.new(M._mix(N, L, base, (.05, .03, .015), cracks), P.inputs['Base Color'])
    return mat


# ------------------------------------------------------------------ forestry
LOG_L, LOG_R, WOOD_KG_M3 = 2.4, .11, 800
PIVOT, BOOM, STICK, HANG = V((.25, 0, 2.15)), 1.85, 1.65, .5
PILE, SET = V((-1.25, -2.1, LOG_R + .19)), V((-1.25, 0, 1.396))
FT = 12.0


def polar(p):
    d = p - PIVOT
    return V((math.hypot(d.x, d.y), math.atan2(d.y, d.x) % math.tau, p.z))


def log_keys():
    a, b = polar(PILE), polar(SET)
    lift_a, lift_b = V((a.x, a.y, 2.45)), V((b.x, b.y, 2.45))
    return [(0.0, V((a.x - .25, a.y + .12, 1.2)), 1), (1.6, a, 1), (2.4, a, 0), (4.0, lift_a, 0), (7.4, lift_b, 0), (9.0, b, 0), (9.7, b, 1), (10.6, lift_b, 1), (FT, V((b.x + .1, b.y - .45, 2.55)), 1)]


def grapple(t):
    """Centre of the held log (or of the jaws) and how far they are open."""
    keys = log_keys()
    t = min(max(t, 0), FT)
    for (t0, a, oa), (t1, b, ob) in zip(keys, keys[1:]):
        if t <= t1:
            u = ease((t - t0) / (t1 - t0))
            c = a.lerp(b, u)
            return V((PIVOT.x + c.x * math.cos(c.y), PIVOT.y + c.x * math.sin(c.y), c.z)), oa + (ob - oa) * u
    return SET.copy(), 1.0


def log_at(t):
    if t < 2.4:
        return PILE.copy()
    return grapple(min(t, 9.0))[0]


def crane(t):
    p = grapple(t)[0]
    wrist = p + Z * HANG
    yaw = math.atan2(wrist.y - PIVOT.y, wrist.x - PIVOT.x)
    elbow, _, frac = W.two_link(PIVOT, wrist, BOOM, STICK, Z)
    return yaw, elbow, wrist, frac


class Forwarder(Stage):
    EXPOSURE = -.2
    WORLD = ((.5, .6, .75, 1), .6)

    def __init__(self):
        super().__init__()
        heavy.sky(self.s, 'meadow_2', 60, .75)
        haze = M.plain('haze', (0, 0, 0), 1)
        N, L = haze.node_tree.nodes, haze.node_tree.links
        N.remove(N['Principled BSDF'])
        vol = N.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = (.8, .8, .74, 1)
        vol.inputs['Density'].default_value, vol.inputs['Anisotropy'].default_value = .0065, .55
        L.new(vol.outputs[0], N['Material Output'].inputs['Volume'])
        box('forest_haze', (60, 60, 9), (0, 0, 4.4), haze, 0)

    def build(self):
        R = random.Random(12)
        plain = M.plain
        m = self.m = dict(
            soil=M.scanned('brown_mud_02', 2.2, value=.5, saturation=.95), bark=rough('spruce_bark', (.035, .022, .014), 34, .03, (.16, .11, .07)),
            end=sawn_end('cut_end'), peeled=rough('peeled_wood', (.3, .17, .07), 40, .004, (.52, .34, .15), .65), moss=rough('mossy_bark', (.025, .03, .008), 45, .03, (.09, .12, .02)),
            needles=plain('needle_litter', (.16, .08, .025), .9), stone=rough('stone', (.08, .075, .065), 14, .02), fern=H.leaf_material('fern', (.04, .1, .015)),
            green=M.paint('forwarder_paint', (.72, .36, .008), .34, wear=.9, grime=1.2), dark=M.paint('dark_paint', (.018, .019, .021), .42, wear=.8),
            steel=M.metal('crane_steel', (.28, .29, .3), .4, grime=1.0), chrome=plain('chrome', (.7, .72, .74), .12, metallic=1.0),
            rubber=plain('tyre', (.012, .012, .013), .85), glass=plain('cab_glass', (.25, .34, .38), .02, transmission=1.0),
            glow=plain('glow', (1, 1, 1), .3, emit=(1, .95, .85), strength=3), amber=plain('amber', (.8, .25, .01), .2, emit=(1, .35, .02), strength=1))
        needle = [H.leaf_material('needle_a', (.012, .045, .014)), H.leaf_material('needle_b', (.022, .065, .018))]
        grass = H.leaf_material('forest_grass', (.07, .11, .018))
        log_bark = m['log_bark'] = rough('log_bark', (.04, .025, .015), 34, .03, (.17, .115, .07))
        N, L = log_bark.node_tree.nodes, log_bark.node_tree.links
        colour = N['Principled BSDF'].inputs['Base Color']
        next(n for n in N if n.bl_idname == 'ShaderNodeMapping').inputs['Scale'].default_value = (7, 42, 42)      # furrows run along the stem
        torn = M._ramp(N, L, M._noise(N, L, 5.5, 11, .74), .6, .635)                # ragged patches where bark tore away
        L.new(M._mix(N, L, colour.links[0].from_socket, (.4, .24, .1), torn), colour)
        self.ground(m)
        tufts = [blades('tuft', grass, 22, .16, i) for i in range(4)]
        for mesh in tufts:
            strew('grass', mesh, 650, lambda R: (R.uniform(-11, 9), R.choice((R.uniform(-9, -3.0), R.uniform(1.7, 9)))), 0, R, .45, 1.5)
        ferns = [self.fern(m['fern'], i) for i in range(3)]
        for mesh in ferns:
            strew('fern', mesh, 70, lambda R: (R.uniform(-13, 9), R.choice((R.uniform(-9, -3.4), R.uniform(2.0, 9)))), 0, R, .6, 1.3)
        self.litter(m, R)
        # spruces: branches with needles, set in whorls on tapered trunks
        boughs = [self.bough(needle[i % 2], m['bark'], i) for i in range(5)]
        spots = []
        while len(spots) < 95:
            x, y = R.uniform(-26, 18), R.uniform(2.9, 26)
            if all(math.hypot(x - a, y - b) > 1.5 for a, b in spots):
                spots.append((x, y))
        trunk = self.log_mesh(1.0, 1.0, m['bark'], m['end'], taper=.12)
        mossy = self.log_mesh(1.0, 1.0, m['moss'], m['end'], taper=.14)
        for x, y in spots:
            h = R.uniform(5, 11.5)
            o = link('trunk', mossy if R.random() < .3 else trunk)
            fat = h * .019 * R.uniform(.7, 1.35)
            o.location, o.scale = (x, y, h / 2), (h, fat, fat)
            o.rotation_euler = (0, -math.pi / 2 + R.uniform(-.035, .035), R.uniform(0, 6.28))
            for _ in range(R.randint(5, 12)):                                  # dead stubs below the green crown
                a, zz, ln = R.uniform(0, 6.28), h * R.uniform(.04, .3), R.uniform(.12, .55)
                geo.cyl('dead_limb', (x, y, zz), (x + ln * math.cos(a), y + ln * math.sin(a), zz - ln * R.uniform(-.1, .45)), R.uniform(.006, .016), m['bark'], 5, 0)
            z = h * R.uniform(.18, .3)
            while z < h - .2:
                size = (h - z) * .3 + .25
                turn = R.uniform(0, 6.28)
                for k in range(5):
                    b = link('bough', R.choice(boughs))
                    b.location = (x, y, z + R.uniform(-.07, .07))
                    b.rotation_euler = (0, R.uniform(.05, .35), turn + k * 1.257 + R.uniform(-.25, .25))
                    b.scale = (size * R.uniform(.8, 1.15),) * 3
                z += .22 + size * .08
        # cut wood: stumps, brash and the pile beside the track
        stump = self.log_mesh(1.0, 1.0, m['bark'], m['end'], taper=.1)
        for _ in range(60):
            x, y = R.uniform(-12, 9), R.choice((R.uniform(-9, -3.4), R.uniform(1.8, 2.7)))
            h, r = R.uniform(.12, .34), R.uniform(.09, .19)
            o = link('stump', stump)
            o.location, o.scale, o.rotation_euler = (x, y, h / 2), (h, r, r), (0, -math.pi / 2, 0)
        for _ in range(420):
            x, y = R.uniform(-9, 7), R.choice((R.uniform(-6, -2.8), R.uniform(-1.6, 2.6)))
            a, ln = R.uniform(0, 6.28), R.uniform(.12, .55)
            geo.cyl('brash', (x, y, .012), (x + ln * math.cos(a), y + ln * math.sin(a), .012 + R.uniform(0, .05)), R.uniform(.005, .018), m['bark'], 5, 0)
        stems = [self.stem(m, LOG_R * k, i) for i, k in enumerate((1.0, .92, 1.07, .86, 1.03, .95, 1.1))]

        def log(name, at):
            o = link(name, stems[0] if name == 'held_log' else R.choice(stems))
            o.location = at
            o.rotation_euler = (R.uniform(0, 6.28), 0, 0 if name == 'held_log' else R.choice((0, math.pi)))
            return o
        for x in (-2.0, -.5):
            geo.cyl('bearer', (x, -2.75, .095), (x, -1.4, .095), .095, m['bark'], 16, .01)
        for dy in (-.5, -.27):
            log('pile_log', (PILE.x + R.uniform(-.12, .12), PILE.y + dy, PILE.z))
        log('pile_log', (PILE.x + .08, PILE.y - .39, PILE.z + .19))
        self.log = log('held_log', PILE)
        self.load = []
        for row, ys in enumerate(((-.48, -.24, 0, .24, .48), (-.36, -.12, .12, .36), (-.48, .48))):
            for y in ys:
                self.load.append(log('load_log', (-1.25 + R.uniform(-.1, .1), y, 1.01 + row * .2)))
        self.vehicle(m)
        self.grab(m)
        for _ in range(240):                                                   # bark and chips caught in the bunk
            at = (R.uniform(-2.0, -.5), R.uniform(-.7, .7), .905 + R.uniform(0, .02))
            box('chip', (R.uniform(.02, .09), R.uniform(.008, .025), .006), at, m[R.choice(('bark', 'bark', 'peeled'))], .001, R.uniform(0, 3))
        weather(m['green'], mud=1.35, dust=.75, chips=.8)
        weather(m['dark'], mud=1.25, dust=.8, chips=.5)
        weather(m['steel'], mud=1.15, dust=.5)
        weather(m['rubber'], mud=1.0, dust=.6)
        weather(m['glass'], mud=1.35)
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = 3.4, math.radians(.8), (1, .88, .7)
        link('sun', data).rotation_euler = (math.radians(50), math.radians(-30), math.radians(-8))
        area('fill', (-1.0, -6, 3.0), 60, 3.0, (-1, 0, 1.4), (.85, .92, 1))

    def ground(self, m):
        """Churned forest floor with two ruts running back from the wheels."""
        x0, x1, y0, y1, cell = -16.0, 11.0, -11.0, 10.0, .045
        nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1

        def height(x, y):
            z = .035 * noise.noise(V((x * 1.3, y * 1.3, 0))) + .016 * noise.noise(V((x * 5, y * 5, 2)))
            edge = min(1.0, min(x - x0, x1 - x, y - y0, y1 - y) / 1.5)
            rut = abs(abs(y) - .82)
            behind = ease(min(1.0, max(0.0, (-2.6 - x) / .6)))
            z -= behind * (.085 * math.exp(-(rut / .24)**2) - .04 * math.exp(-((rut - .36) / .09)**2))
            if behind and rut < .22:
                z += behind * .012 * (1 if int(x * 7 + rut * 5) % 2 else -1)       # tread print
            under = max(0.0, 1 - rut / .3) * (1 if -2.8 < x < 2.1 else 0)
            return (z * (1 - under) - .012 * under) * edge
        verts = [(x0 + i * cell, y0 + j * cell, height(x0 + i * cell, y0 + j * cell)) for j in range(ny) for i in range(nx)]
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
        me = mesh_from('ground', verts, faces, [m['soil']])
        uv = me.uv_layers.new(name='UVMap')                               # in metres, as slab() lays it
        for loop in me.loops:
            uv.data[loop.index].uv = verts[loop.vertex_index][:2]
        link('ground', me)
        for a, b, c, d in ((-60, x0, -60, 60), (x1, 60, -60, 60), (x0, x1, -60, y0), (x0, x1, y1, 60)):
            slab('ground_far', a, b, c, d, m['soil'])

    def litter(self, m, R):
        needle = mesh_from('dry_needle', [(-.035, -.002, 0), (.035, 0, .004), (-.035, .002, 0)], [(0, 1, 2)], [m['needles']])
        for _ in range(9000):
            o = link('needle', needle)
            o.location = (R.gauss(-1, 3.6), R.gauss(-1.2, 3.0), R.uniform(.004, .035))
            o.rotation_euler = (R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 6.28))
            o.scale = (R.uniform(.6, 1.6),) * 3
        stones = [heavy.shard('stone', m['stone'], 70 + i) for i in range(4)]
        for _ in range(700):
            o = link('stone', R.choice(stones))
            o.location = (R.gauss(-1, 4), R.gauss(-1, 3.6), R.uniform(-.005, .012))
            o.rotation_euler = (R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6))
            s = R.uniform(.008, .028) * (2.6 if R.random() < .03 else 1)
            o.scale = (s, s * R.uniform(.7, 1.3), s * .6)

    def fern(self, mat, seed):
        R = random.Random(90 + seed)
        verts, faces = [], []
        for k in range(11):
            a = k * math.tau / 11 + R.uniform(-.2, .2)
            d, side = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            length, rise = R.uniform(.25, .45), R.uniform(.5, 1.1)
            for i in range(1, 14):
                u = i / 14
                p = d * length * u + Z * length * rise * (u - u * u * .9)
                w = length * .2 * (1 - u)
                for s in (-1, 1):
                    n = len(verts)
                    verts += [p, p + side * s * w + d * .035 - Z * .012, p + d * length * .055]
                    faces.append((n, n + 1, n + 2))
        return mesh_from('fern', verts, faces, [mat], smooth=False)

    def stem(self, m, radius, seed, seg=36, rings=60):
        """A felled stem: slight sweep, knots, branch stubs and patches where the bark has been torn off."""
        R = random.Random(200 + seed)
        bend = (R.uniform(-.012, .012), R.uniform(-.012, .012))
        knots = [(R.uniform(-1.1, 1.1), R.uniform(0, 6.28), R.uniform(.012, .03)) for _ in range(7)]
        verts, faces, index = [], [], []
        for i in range(rings + 1):
            x = -LOG_L / 2 + LOG_L * i / rings
            u = i / rings
            r = radius * (1 - .09 * (u - .5) * 2)
            for k in range(seg):
                a = math.tau * k / seg
                p = V((math.cos(a) * 3, math.sin(a) * 3, x * 4))
                n = 1 + .07 * noise.noise(p + V((seed, 0, 0))) + .035 * noise.noise(p * 3.1)
                bump = sum(h * math.exp(-(((x - kx) / .035)**2 + (math.atan2(math.sin(a - ka), math.cos(a - ka)) / .25)**2)) for kx, ka, h in knots)
                rr = r * n + bump
                off = math.sin(math.pi * u)
                verts.append(V((x, rr * math.cos(a) + bend[0] * off, rr * math.sin(a) + bend[1] * off)))
        for i in range(rings):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))
                index.append(0)
        faces += [tuple(range(seg - 1, -1, -1)), tuple(rings * seg + k for k in range(seg))]
        index += [1, 1]
        return mesh_from(f'stem_{seed}', verts, faces, [m['log_bark'], m['end']], index, smooth=False)

    def log_mesh(self, length, radius, bark, end, taper=0.0, seg=28, rings=14):
        """A stem along x, centred, with ragged bark and sawn ends."""
        verts, faces, index = [], [], []
        for i in range(rings + 1):
            x = -length / 2 + length * i / rings
            r = radius * (1 - taper * (i / rings - .5) * 2)
            for k in range(seg):
                a = math.tau * k / seg
                n = 1 + .07 * noise.noise(V((math.cos(a) * 4, math.sin(a) * 4, x * 5 / max(length, 1))))
                verts.append(V((x, r * n * math.cos(a), r * n * math.sin(a))))
        for i in range(rings):
            for k in range(seg):
                a, b = i * seg + k, i * seg + (k + 1) % seg
                faces.append((a, b, b + seg, a + seg))
                index.append(0)
        faces += [tuple(range(seg - 1, -1, -1)), tuple(rings * seg + k for k in range(seg))]
        index += [1, 1]
        return mesh_from('log', verts, faces, [bark, end], index, smooth=False)

    def bough(self, needle, bark, seed):
        """A drooping branch one unit long with side shoots clothed in needles."""
        R = random.Random(40 + seed)
        verts, faces, index = [], [], []

        def stick(a, b, r):
            side = (b - a).orthogonal().normalized()
            up = (b - a).normalized().cross(side)
            k = len(verts)
            for p, s in ((a, 1), (b, .45)):
                verts.extend(p + (side * math.cos(j * 2.094) + up * math.sin(j * 2.094)) * r * s for j in range(3))
            for j in range(3):
                faces.append((k + j, k + (j + 1) % 3, k + 3 + (j + 1) % 3, k + 3 + j))
                index.append(0)

        def clothe(a, b, n):
            d = (b - a).normalized()
            for i in range(n):
                p = a.lerp(b, (i + R.random()) / n)
                q = d.orthogonal().normalized()
                q.rotate(Matrix.Rotation(R.uniform(0, 6.28), 3, d))
                tip = p + (d * .6 + q * .9 - Z * .25).normalized() * R.uniform(.035, .065)
                w = d.cross(tip - p).normalized() * .0042
                k = len(verts)
                verts.extend((p - w, p + w, tip))
                faces.append((k, k + 1, k + 2))
                index.append(1)
        spine = [V((u, 0, -.22 * u * u + .06 * u**4)) for u in (0, .25, .5, .75, 1)]
        for a, b in zip(spine, spine[1:]):
            stick(a, b, .016)
            clothe(a, b, 55)
        for i in range(16):
            u = .12 + .8 * i / 16
            a = V((u, 0, -.22 * u * u + .06 * u**4))
            s = -1 if i % 2 else 1
            b = a + V((R.uniform(.08, .17), s * R.uniform(.12, .3) * (1.1 - u), -R.uniform(.02, .09)))
            stick(a, b, .006)
            clothe(a, b, 60)
        return mesh_from('bough', verts, faces, [bark, needle], index, smooth=False)

    def vehicle(self, m):
        def mine(o):
            o['machine'] = True
            return o

        def wheel(x, y):
            s = 1 if y > 0 else -1
            mine(geo.cyl('wheel', (x, y - .2, .46), (x, y + .2, .46), .43, m['rubber'], 48, .07))
            mine(geo.cyl('rim', (x, y + s * .19, .46), (x, y + s * .215, .46), .23, m['green'], 40, .01))
            mine(geo.cyl('hub', (x, y + s * .2, .46), (x, y + s * .26, .46), .09, m['dark'], 24, .008))
            for k in range(8):
                a = k * math.tau / 8
                mine(geo.cyl('nut', (x + .16 * math.cos(a), y + s * .215, .46 + .16 * math.sin(a)), (x + .16 * math.cos(a), y + s * .235, .46 + .16 * math.sin(a)), .018, m['steel'], 10, .002))
            for k in range(18):
                a = k * math.tau / 18
                mine(geo.box('lug', (.07, .43, .055), (x + .425 * math.cos(a), y, .46 + .425 * math.sin(a)), m['rubber'], .012, Matrix.Rotation(-a + math.pi / 2, 4, 'Y')))
        for x in (-2.35, -1.38, .62, 1.6):
            for y in (-.82, .82):
                wheel(x, y)
        mine(box('frame', (4.6, .7, .24), (-.35, 0, .68), m['dark'], .03))
        for x in (-1.86, 1.11):
            mine(box('bogie', (1.25, 1.2, .17), (x, 0, .5), m['dark'], .03))
        mine(box('engine', (.95, 1.15, .6), (1.75, 0, 1.14), m['green'], .09))
        mine(box('counterweight', (.2, 1.2, .35), (2.27, 0, 1.0), m['dark'], .05))
        for i in range(7):
            mine(box('vent', (.05, .012, .34), (1.55 + i * .08, -.58, 1.17), m['dark'], .002))
        mine(geo.text('KINETIC  FW8', (1.75, -.589, .92), m['dark'], .09, (math.pi / 2, 0, 0)))
        mine(box('cab_base', (.7, 1.25, .22), (.92, 0, .95), m['green'], .04))
        mine(box('cab_glass_box', (.66, 1.18, .66), (.92, 0, 1.4), m['glass'], .05))
        for x in (.6, 1.24):
            for y in (-.59, .59):
                mine(geo.cyl('cab_post', (x, y, 1.05), (x, y, 1.76), .03, m['dark'], 12, .004))
        mine(box('cab_roof', (.82, 1.34, .1), (.92, 0, 1.8), m['green'], .04))
        for y in (-.4, .4):
            mine(box('work_lamp', (.05, .16, .08), (1.34, y, 1.8), m['glow'], .01))
        mine(geo.cyl('beacon', (.8, 0, 1.85), (.8, 0, 1.94), .05, m['amber'], 20, .01))
        mine(geo.cyl('exhaust', (1.45, .45, 1.4), (1.45, .45, 2.25), .05, m['steel'], 20, .006))
        # bunk: headboard, cross beams and stakes
        mine(box('headboard', (.08, 1.5, .75), (.06, 0, 1.22), m['dark'], .012))
        for x in (-.55, -1.95):
            mine(box('bunk_beam', (.16, 1.55, .1), (x, 0, .85), m['dark'], .015))
            for y in (-.72, .72):
                mine(geo.cyl('stake', (x, y, .85), (x, y * 1.06, 1.98), .038, m['steel'], 16, .006))
        mine(geo.cyl('pedestal', (PIVOT.x, 0, .8), (PIVOT.x, 0, PIVOT.z - .12), .12, m['green'], 32, .015))

    def grab(self, m):
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            return o
        self.turret = geo.empty('turret', (PIVOT.x, PIVOT.y, 0))
        mine(geo.cyl('slew', (0, 0, PIVOT.z - .14), (0, 0, PIVOT.z - .02), .19, m['dark'], 40, .02), self.turret)
        mine(box('king_post', (.2, .28, .28), (0, 0, PIVOT.z), m['green'], .04), self.turret)
        self.boom = mine(rod('boom', BOOM, .095, .07, m['green'], 16))
        self.stick = mine(rod('stick_arm', STICK, .07, .05, m['green'], 16))
        self.pins = [mine(geo.cyl('pin', (0, -.13, 0), (0, .13, 0), .055, m['steel'], 24, .006)) for _ in range(3)]
        self.rams = [(mine(rod('barrel', 1.0, .045, .045, m['dark'], 16)), mine(rod('piston', 1.0, .024, .024, m['chrome'], 12))) for _ in range(2)]
        self.hoses = [mine(rod('hose', 1.0, .0095, .0095, m['rubber'], 10)) for _ in range(8)]
        hang = self.hang = geo.empty('grapple', (0, 0, 0))                    # origin at the centre of the held log
        mine(geo.cyl('link', (0, 0, .33), (0, 0, HANG), .032, m['steel'], 16, .004), hang)
        mine(geo.cyl('rotator', (0, 0, .24), (0, 0, .34), .085, m['dark'], 32, .012), hang)
        mine(box('grapple_head', (.2, .24, .09), (0, 0, .21), m['green'], .02), hang)
        self.jaws = []
        for s in (-1, 1):
            j = geo.empty('jaw_pivot', (0, s * .075, .2))
            j.parent = hang
            for x in (-.09, .09):
                mine(geo.tube('jaw', [(x, 0, 0), (x, s * .09, -.07), (x, s * .085, -.2), (x, s * .03, -.29), (x, -s * .05, -.325)], .019, m['steel'], 10), j)
            mine(geo.cyl('jaw_bar', (-.1, s * .087, -.19), (.1, s * .087, -.19), .016, m['dark'], 12, .002), j)
            self.jaws.append((j, s))

    def pose(self, t):
        yaw, elbow, wrist, _ = crane(t)
        p, opening = grapple(t)
        self.turret.rotation_euler = (0, 0, yaw)
        aim_rod(self.boom, PIVOT, elbow)
        aim_rod(self.stick, elbow, wrist)
        across = Matrix.Rotation(yaw, 3, 'Z')
        for pin, at in zip(self.pins, (PIVOT, elbow, wrist)):
            pin.location, pin.rotation_euler = at, (0, 0, yaw)
        for (barrel, piston), (a, b) in zip(self.rams, ((PIVOT + across @ V((.24, 0, -.22)), PIVOT.lerp(elbow, .45)), (PIVOT.lerp(elbow, .62) + Z * .17, elbow.lerp(wrist, .2)))):
            d = b - a
            for o, start, end in ((barrel, a, a + d * .62), (piston, a + d * .35, b)):
                aim_rod(o, start, end)
                o.scale = (1, 1, (end - start).length)
        for i, hose in enumerate(self.hoses):
            side = across @ V((0, (-.082 if i % 2 else .082) + (.022 if i % 4 > 1 else 0), 0))
            a, b = ((PIVOT, elbow), (elbow, wrist))[i // 4]
            a, b = a.lerp(b, .06) + side + Z * .045, a.lerp(b, .93) + side + Z * .045
            aim_rod(hose, a, b)
            hose.scale = (1, 1, (b - a).length)
        self.hang.location = p
        for j, s in self.jaws:
            j.rotation_euler = (s * .6 * opening, 0, 0)
        self.log.location = log_at(t)

    def camera_at(self, s, t):
        s = ease(s)
        p = grapple(t)[0]
        eye = V((-5.6, -5.6, 2.9)).lerp(V((-3.4, -6.5, 2.6)), s)
        return eye, V((-.6, -.6, 1.35)).lerp(p, .25), 42

    def shots(self):
        return {'clearing': ((-6.8, -7.4, 3.6), (-.3, -.2, 1.5), 40, 8, 5.6), 'grab': ((-4.7, -2.9, 1.35), (-1.6, -2.1, .45), 55, 5.6, 2.4),
                'bunk': ((-4.9, -2.2, 2.9), (-1.1, -.1, 1.65), 50, 5.6, 8.9)}

    def qa(self):
        """Clearance of the log over the stakes and load, crane reach, tipping estimate, grapple speed and visibility."""
        frac, over_stake, speed, prev = [], [], 0, None
        tops = [V((x, y * 1.06, 1.98)) for x in (-.55, -1.95) for y in (-.72, .72)]
        for i in range(int(FT * 60) + 1):
            t = i / 60
            p = grapple(t)[0]
            frac.append(crane(t)[3])
            if prev is not None:
                speed = max(speed, (p - prev).length * 60)
            prev = p.copy()
            q = log_at(t)
            for s in tops:
                if abs(s.x - q.x) < LOG_L / 2 and abs(s.y - q.y) < LOG_R + .04 and t >= 2.4:
                    over_stake.append(q.z - LOG_R - s.z)
        landing = min((V((0, o.location.y - SET.y, o.location.z - SET.z))).length for o in self.load) - 2 * LOG_R
        mass = math.pi * LOG_R**2 * LOG_L * WOOD_KG_M3
        reach = max((log_at(i / 10) - PIVOT).xy.length for i in range(int(FT * 10)))
        margin = 1 - mass * 9.81 * max(0, reach - .82) / (3500 * 9.81 * .82)
        hidden = []
        for f in range(int(FT * 24)):
            t = f / 24
            self.at(t)
            eye = self.camera_at(f / (FT * 24 - 1), t)[0]
            name = self.first_hit(eye, grapple(t)[0] + Z * .22, through=('rotator', 'grapple_head', 'jaw', 'jaw_bar', 'link', 'held_log', 'forest_haze'), stop_short=.16)
            if name:
                hidden.append((f, name))
        return dict(seconds=FT, log_kg=round(mass), peak_crane_extension=round(max(frac), 3), max_load_radius_m=round(reach, 2),
                    min_log_over_stake_tops_mm=round(min(over_stake) * 1000) if over_stake else None, log_to_load_gap_on_landing_mm=round(landing * 1000),
                    static_tipping_margin=round(margin, 2), assumed_vehicle_kg=3500, peak_grapple_speed_m_s=round(speed, 2),
                    camera_frames_grapple_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted crane; log position is known; no detection, grip force, hydraulics, terrain or ground pressure modelled')


SCENES = {'orchard': (Orchard, H.DURATION), 'forestry': (Forwarder, FT)}

if __name__ == '__main__':
    cls, seconds = SCENES[os.environ.get('SCENE', 'orchard')]
    run(cls, os.environ.get('SCENE', 'orchard'), seconds)
