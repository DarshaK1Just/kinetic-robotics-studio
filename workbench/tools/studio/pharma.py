"""Seventh benchmark: aseptic vial filling in an isolator. Four needles fill from the bottom up, a SCARA seats stoppers.
The vial line runs along x at y = 0 on a deck at z = DECK; the operator side is -y. Metres.
  blender -b -P workbench/tools/studio/pharma.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import sys
import time
import bmesh
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS, DURATION = 24, 7.2
CYCLE, INDEX = 3.6, .7                              # s per four vials, of which indexing
PITCH, DECK = .06, .9
VIAL_H, VIAL_R, BORE_R, INNER_R = .045, .012, .0063, .0108
NEEDLE_R, FILL_H, FLOOR_T = .0015, .0273, .0015     # 10 mL in this bore; vial floor thickness
TIP_UP = .072                                       # needle tip height above the deck when parked
L1, L2 = .22, .2
BASE = V((.48, .25, 0))
PICK = V((.355, .14, .058))
JOINT_LIMIT = 600                                    # deg/s, assumed for a small SCARA
Z_TRAVEL = .1
NEEDLE_SLOTS, STOPPER_SLOTS = range(0, 4), range(8, 12)


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def slot_x(s):
    return -.09 + PITCH * s


def state(t):
    n = int(t // CYCLE)
    return n, t - n * CYCLE


def slot(k, t):
    n, c = state(t)
    return k + 4 * (n + ease(c / INDEX))


def fill_fraction(c):
    return min(1.0, max(0.0, (c - .98) / 2.02))


def level(k, t):
    """Liquid height above the vial floor."""
    n, c = state(t)
    s = k + 4 * (n + 1)                              # slot after this cycle's index
    if s in NEEDLE_SLOTS:
        return FILL_H * fill_fraction(c) if c >= INDEX else 0.0
    return FILL_H if s >= 4 else 0.0


def needle_tip(t):
    """Height above the deck: dive to just over the floor, rise ahead of the liquid, park."""
    _, c = state(t)
    low = FLOOR_T + .004
    if c < INDEX:
        return TIP_UP
    if c < .98:
        return TIP_UP + (low - TIP_UP) * ease((c - INDEX) / (.98 - INDEX))
    follow = max(low, FLOOR_T + FILL_H * fill_fraction(c) + .005)
    if c < 3.0:
        return follow
    return follow + (TIP_UP - follow) * ease((c - 3.0) / .35)


def scara(t):
    """Tool position (z above deck), whether it holds a stopper, and which vial slot it is serving."""
    _, c = state(t)
    top = VIAL_H + .004
    hold = V((PICK.x, PICK.y, PICK.z))
    if c < INDEX:
        return hold, True, None
    span = (CYCLE - INDEX) / 4
    i = min(3, int((c - INDEX) / span))
    f = (c - INDEX - i * span) / span
    goal = V((slot_x(STOPPER_SLOTS[3 - i]), 0, top))
    up_a, up_b = V((PICK.x, PICK.y, Z_TRAVEL)), V((goal.x, 0, Z_TRAVEL))
    legs = ((0, .08, hold, up_a), (.08, .45, up_a, up_b), (.45, .56, up_b, goal), (.56, .62, goal, up_b), (.62, .96, up_b, up_a), (.96, 1.0, up_a, hold))
    for a, b, p, q in legs:
        if f <= b:
            return p.lerp(q, ease((f - a) / (b - a))), f < .56, STOPPER_SLOTS[3 - i]
    return hold, True, None


def stoppered(k, t):
    n, c = state(t)
    s = k + 4 * (n + 1)
    if s > STOPPER_SLOTS[-1]:
        return True
    if s in STOPPER_SLOTS and c >= INDEX:
        span = (CYCLE - INDEX) / 4
        order = STOPPER_SLOTS[-1] - s
        return c >= INDEX + (order + .56) * span
    return False


def solve(p):
    """Planar SCARA inverse kinematics: shoulder and elbow angles, and the reach used."""
    d = V((p.x - BASE.x, p.y - BASE.y, 0))
    r = d.length
    c = (r * r - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    elbow = math.acos(max(-1, min(1, c)))
    shoulder = math.atan2(d.y, d.x) - math.atan2(L2 * math.sin(elbow), L1 + L2 * math.cos(elbow))
    return shoulder, elbow, r / (L1 + L2)


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def proto(o):
    me = o.data
    bpy.data.objects.remove(o)
    return me


def box(name, size, at, mat, bevel=.002, rot=None):
    return geo.box(name, size, at, mat, min(bevel, min(size) * .3), rot)


def stopper_mesh(m):
    return proto(geo.lathe('stopper', (0, 0, 0), Z, [(.0001, -.007), (.0048, -.007), (.0061, -.005), (.0061, 0), (.0094, .0005), (.0094, .0036), (.007, .0046), (.0001, .004)], m['butyl'], 40, cap=False))


class Line:
    """The vials: glass, liquid and stopper for each, moved as pure functions of time."""
    def __init__(self, m):
        glass = geo.lathe('vial', (0, 0, 0), Z, [
            (.0001, 0), (.0105, 0), (.012, .0015), (.012, .031), (.0108, .0345), (.0083, .037), (.0083, .0405), (.0096, .0415), (.0096, .045),
            (.0063, .045), (.0063, .0368), (.0078, .0355), (.0108, .031), (.0108, .0022), (.0095, FLOOR_T), (.0001, FLOOR_T)], m['glass'], 48, cap=False)
        glass = proto(glass)
        liquid = proto(geo.lathe('liquid', (0, 0, 0), Z, [(.0001, 0), (.0106, 0), (.0106, 1.0), (.0001, 1.0)], m['liquid'], 48, cap=False))
        stop = stopper_mesh(m)
        self.vials = []
        for k in range(-16, 22):
            self.vials.append((k, link('vial', glass), link('liquid', liquid), link('stopper', stop)))

    def at(self, t):
        for k, glass, liquid, stop in self.vials:
            x = slot_x(slot(k, t))
            seen = -.62 < x < .82
            h = level(k, t)
            glass.location = (x, 0, DECK)
            liquid.location, liquid.scale = (x, 0, DECK + FLOOR_T), (1, 1, max(h, 1e-5))
            stop.location = (x, 0, DECK + VIAL_H)
            glass.hide_render = glass.hide_viewport = not seen
            liquid.hide_render = liquid.hide_viewport = not (seen and h > 2e-4)
            stop.hide_render = stop.hide_viewport = not (seen and stoppered(k, t))


class Cell:
    def __init__(self, m):
        self.m = m
        self._isolator()
        self._conveyor()
        self._filler()
        self._scara()
        self._room()

    def _isolator(self):
        m = self.m
        box('deck', (1.6, .72, .04), (.08, .04, DECK - .026), m['steel'], .006)
        for i in range(-13, 16):                                    # laminar-flow perforations along the back
            for j in range(3):
                geo.cyl('perf', (i * .05, .24 + j * .04 + .06, DECK - .0059), (i * .05, .24 + j * .04 + .06, DECK - .0056), .006, m['shadow'], 12, 0)
        box('back', (1.62, .03, .9), (.08, .415, DECK + .42), m['steel'], .004)
        for x in (-.73, .89):
            box('side_frame', (.035, .74, .035), (x, .04, DECK + .86), m['steel'], .006)
            for y in (-.31, .4):
                box('post', (.035, .035, .9), (x, y, DECK + .42), m['steel'], .006)
            box('side_glass', (.008, .68, .82), (x, .045, DECK + .43), m['pane'], .001)
        box('roof', (1.66, .76, .07), (.08, .04, DECK + .91), m['white'], .012)
        box('plenum_light', (1.4, .4, .006), (.08, .05, DECK + .872), m['tube'], .001)
        box('base', (1.62, .7, .78), (.08, .05, DECK - .45), m['white'], .02)
        box('plinth', (1.56, .64, .1), (.08, .05, .05), m['shadow'], .01)
        for x in (-.35, .51):
            box('door_seam', (.62, .002, .5), (x, -.3005, .45), m['steel'], .004)
            box('handle', (.14, .012, .016), (x, -.31, .66), m['shadow'], .004)
        box('panel', (.24, .03, .16), (.75, -.31, .72), m['shadow'], .008)
        box('screen', (.2, .002, .12), (.75, -.3262, .72), m['screen'], 0)
        geo.text('KINETIC  FS4', (-.55, -.302, .75), m['shadow'], .035, (math.pi / 2, 0, 0))
        front = [box('front_glass', (1.59, .01, .62), (.08, -.335, DECK + .45), m['pane'], .002)]
        for z in (DECK + .135, DECK + .765):
            front.append(box('front_rail', (1.64, .028, .028), (.08, -.335, z), m['steel'], .006))
        for x in (-.22, .42):                                        # glove ports and sleeves
            front.append(geo.lathe('port', (x, -.348, DECK + .34), Y, [(.105, 0), (.12, .004), (.12, .022), (.105, .026)], m['white'], 56, cap=False, bevel=.002))
            front.append(geo.tube('sleeve', [(x, -.33, DECK + .34), (x + .02, -.22, DECK + .3), (x + .03, -.15, DECK + .21), (x + .02, -.14, DECK + .13)], .048, m['glove'], 24))
            for i in range(4):
                front.append(geo.tube('finger', [(x - .012 + i * .022, -.14, DECK + .13), (x - .018 + i * .026, -.13, DECK + .06)], .0095, m['glove'], 10))
        self.front = front

    def _conveyor(self):
        m = self.m
        box('track', (1.5, .03, .006), (.08, 0, DECK - .003), m['white_plastic'], .001)
        for y in (-.017, .017):
            for z in (.01,):
                geo.cyl('guide_rail', (-.66, y, DECK + z), (.82, y, DECK + z), .003, m['steel'], 16, 0)
            for i in range(-5, 9):
                geo.cyl('rail_post', (i * .1, y * 1.5, DECK - .004), (i * .1, y * 1.5, DECK + .012), .0028, m['steel'], 10, 0)
                geo.cyl('rail_arm', (i * .1, y * 1.5, DECK + .01), (i * .1, y, DECK + .01), .0018, m['steel'], 8, 0)
        for x in (-.52, .72):                                       # accumulation turntables off the ends
            geo.lathe('turntable', (x + (-.16 if x < 0 else .12), .1, DECK - .008), Z, [(.1, 0), (.105, .004), (.105, .01), (.098, .012)], m['steel'], 64, bevel=.001)

    def _filler(self):
        m = self.m
        for x in (-.15, .15):
            geo.cyl('column', (x, .15, DECK), (x, .15, DECK + .34), .016, m['steel'], 28, .003)
            geo.lathe('column_foot', (x, .15, DECK), Z, [(.035, 0), (.035, .008), (.018, .014)], m['steel'], 32, bevel=.001)
        box('bridge', (.36, .05, .04), (0, .15, DECK + .34), m['steel'], .008)
        self.head = geo.empty('needle_head', (0, 0, 0))
        k = lambda o: (geo.keep(o, self.head), o.__setitem__('machine', True), o)[2]
        k(box('head_beam', (.26, .028, .024), (0, .012, DECK + TIP_UP + .112), m['steel'], .004))
        k(box('head_slide', (.06, .02, .09), (0, .037, DECK + TIP_UP + .14), m['steel'], .004))
        for i in NEEDLE_SLOTS:
            x = slot_x(i)
            base = DECK + TIP_UP
            k(geo.cyl('needle', (x, 0, base), (x, 0, base + .082), NEEDLE_R, m['needle'], 20, 0))
            k(geo.lathe('hub', (x, 0, base + .082), Z, [(.0025, 0), (.006, .004), (.006, .022), (.0045, .026)], m['white_plastic'], 24, bevel=.0005))
            k(geo.cyl('clamp', (x, .006, base + .112), (x, -.008, base + .112), .008, m['steel'], 24, .001))
            k(geo.tube('tube', [(x, 0, base + .108), (x, -.004, base + .19), (x * .8, .08, base + .235), (x * .55, .3, base + .19)], .0042, m['silicone'], 14))
        box('pump_block', (.24, .07, .1), (0, .36, DECK + .2), m['white'], .01)
        for i in NEEDLE_SLOTS:
            x = slot_x(i) * .9
            geo.cyl('pump_rotor', (x, .325, DECK + .2), (x, .313, DECK + .2), .022, m['shadow'], 36, .003)
            geo.cyl('pump_hub', (x, .313, DECK + .2), (x, .308, DECK + .2), .007, m['steel'], 20, .001)

    def _scara(self):
        m = self.m
        geo.lathe('scara_base', (BASE.x, BASE.y, DECK), Z, [(.07, 0), (.07, .02), (.055, .03), (.055, .15), (.045, .158)], m['white'], 56, bevel=.003)
        self.upper, self.fore = geo.empty('upper', (0, 0, 0)), geo.empty('fore', (0, 0, 0))
        self.quill = geo.empty('quill', (0, 0, 0))
        def k(o, parent):
            geo.keep(o, parent)
            o['machine'] = True
            return o
        for parent, length, z, w in ((self.upper, L1, .175, .07), (self.fore, L2, .215, .058)):
            k(box('arm', (length, w, .032), (length / 2, 0, DECK + z), m['white'], .012), parent)
            for x in (0, length):
                k(geo.cyl('joint', (x, 0, DECK + z - .017), (x, 0, DECK + z + .019), w / 2 + .002, m['white'], 40, .005), parent)
                k(geo.cyl('joint_cap', (x, 0, DECK + z + .019), (x, 0, DECK + z + .023), w / 2 - .01, m['steel'], 32, .001), parent)
        k(geo.cyl('wrist', (L2, 0, DECK + .2), (L2, 0, DECK + .26), .02, m['steel'], 28, .002), self.fore)
        k(geo.text('KINETIC SC4', (L1 * .5, -.0362, DECK + .175), m['shadow'], .017, (math.pi / 2, 0, 0)), self.upper)
        k(geo.cyl('spline', (0, 0, .012), (0, 0, .22), .0065, m['needle'], 20, 0), self.quill)
        k(geo.lathe('cup', (0, 0, .0045), Z, [(.0085, 0), (.007, .006), (.009, .012)], m['white_plastic'], 28, bevel=.0004), self.quill)
        self.held = link('held_stopper', stopper_mesh(m), self.quill)
        self.held.location = (0, 0, 0)
        self.held['machine'] = True
        # stopper feed: a bowl and a chute ending at the pick point
        bowl = V((.28, .29, DECK))
        geo.lathe('bowl', bowl, Z, [(.05, 0), (.06, .02), (.075, .06), (.078, .062), (.073, .062), (.058, .024), (.002, .014)], m['steel'], 56, cap=False, bevel=.001)
        end = V((PICK.x, PICK.y, DECK + PICK.z - .008))
        a = bowl + V((.05, -.04, .055))
        d = end - a
        box('chute', (d.length + .016, .022, .004), a + d / 2, m['steel'], .001, d.to_track_quat('X', 'Z').to_matrix().to_4x4())
        geo.cyl('chute_post', (end.x - .012, end.y + .02, DECK), (end.x - .012, end.y + .02, end.z - .004), .006, m['steel'], 16, .001)
        seed = stopper_mesh(m)
        import random
        r = random.Random(5)
        for i in range(90):
            o = link('bulk_stopper', seed)
            a_, rad = r.uniform(0, 6.28), .05 * math.sqrt(r.random())
            o.location = bowl + V((rad * math.cos(a_), rad * math.sin(a_), .03 + r.random() * .012))
            o.rotation_euler = (r.uniform(-.6, .6), r.uniform(-.6, .6), r.uniform(0, 6))
        for i in range(1, 5):
            o = link('queued_stopper', seed)
            o.location = end.lerp(a, i * .19) + Z * .007

    def _room(self):
        m = self.m
        box('floor', (9, 7, .05), (0, 0, -.026), m['epoxy'], 0)
        box('wall_back', (9, .1, 3.2), (0, 2.4, 1.6), m['wall'], 0)
        for x in (-3.4, 3.6):
            box('wall_side', (.1, 7, 3.2), (x, 0, 1.6), m['wall'], 0)
        for i in range(-6, 8):
            box('wall_seam', (.008, .004, 3.2), (i * .6, 2.348, 1.6), m['shadow'], 0)
        box('door_window', (.5, .02, .7), (-1.9, 2.34, 1.55), m['pane'], .004)
        box('door_frame', (1.0, .03, 2.2), (-1.9, 2.365, 1.1), m['steel'], .004)
        box('cabinet', (.7, .45, 1.5), (1.75, 2.05, .75), m['white'], .015)
        box('trolley_top', (.6, .4, .02), (-1.45, .7, .86), m['steel'], .004)
        for x in (-1.72, -1.18):
            for y in (.52, .88):
                geo.cyl('trolley_leg', (x, y, .05), (x, y, .86), .012, m['steel'], 16, .001)

    def at(self, t):
        self.head.location = (0, 0, needle_tip(t) - TIP_UP)
        p, holding, _ = scara(t)
        s, e, _reach = solve(p)
        self.upper.location, self.upper.rotation_euler = (BASE.x, BASE.y, 0), (0, 0, s)
        elbow = BASE + V((math.cos(s), math.sin(s), 0)) * L1
        self.fore.location, self.fore.rotation_euler = (elbow.x, elbow.y, 0), (0, 0, s + e)
        self.quill.location = (p.x, p.y, DECK + p.z)
        self.held.hide_render = self.held.hide_viewport = not holding


def area(name, at, energy, size, target, colour=(1, .98, .95)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.size, data.color = energy, size, colour
    o = link(name, data)
    o.location = at
    o.rotation_euler = (V(target) - V(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(steel=plain('isolator_steel', (.53, .54, .55), .27, metallic=1.0), needle=plain('needle', (.75, .76, .78), .18, metallic=1.0),
                    white=M.paint('clean_white', (.72, .74, .74), .3, wear=.05, grime=.1), white_plastic=plain('ptfe', (.75, .76, .74), .35),
                    shadow=plain('dark_trim', (.025, .027, .03), .4), glove=plain('glove', (.5, .56, .48), .55), butyl=plain('butyl', (.09, .095, .1), .55),
                    glass=plain('vial_glass', (.96, .98, .98), .01, transmission=1.0), pane=plain('isolator_pane', (.97, .99, .99), .0, transmission=1.0, alpha=.05),
                    liquid=plain('product', (.75, .88, 1.0), .02, transmission=1.0), silicone=plain('silicone_tube', (.9, .92, .93), .22, transmission=.75),
                    tube=plain('plenum', (1, 1, 1), .4, emit=(1, .98, .95), strength=1.6), screen=plain('hmi', (.02, .1, .16), .1, emit=(.05, .35, .6), strength=1.2),
                    epoxy=plain('epoxy_floor', (.28, .31, .33), .16), wall=plain('clean_wall', (.66, .69, .7), .55))
        self.mats = mats
        self.cell = Cell(mats)
        self.line = Line(mats)
        area('inside', (.05, -.22, DECK + .8), 8, .35, (.05, .03, DECK))
        area('rim', (-.55, .3, DECK + .5), 3, .25, (.05, 0, DECK + .05), (.85, .92, 1))
        area('front_fill', (.5, -.9, DECK + .45), 5, .6, (.1, 0, DECK + .05))
        for x in (-1.8, 0, 1.8):
            area('room', (x, .9, 3.0), 55, 1.0, (x, .9, 0))
            area('room_front', (x, -1.6, 2.9), 40, 1.0, (x, -.3, .8))
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .01
        world = s.world = bpy.data.worlds.new('room')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.5, .53, .56, 1), .35

    def at(self, t):
        self.cell.at(t)
        self.line.at(t)
        bpy.context.view_layer.update()

    def aim(self, eye, target, lens, fstop=None):
        c = self.cam
        c.location = eye
        c.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens = lens
        c.data.dof.use_dof = bool(fstop)
        if fstop:
            c.data.dof.aperture_fstop, c.data.dof.focus_distance = fstop, (V(target) - V(eye)).length
        inside = abs(eye[0] - .08) < .8 and -.33 < eye[1] < .4
        for o in self.cell.front:                                     # the close cameras work behind the front glass
            o.hide_render = o.hide_viewport = inside or eye[1] > -1.0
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
        c.max_bounces, c.transmission_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 14, 14, 24, 6
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -1.0))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def shots():
    """name: eye, target, lens, f-stop, time."""
    return {
        'isolator': ((1.05, -2.35, 1.62), (.08, 0, .98), 40, None, 2.0),
        'line': ((-.34, -.42, DECK + .25), (.14, .06, DECK + .06), 38, 5.6, 2.0),
        'needles': ((.14, -.27, DECK + .095), (-.015, 0, DECK + .04), 60, 5.6, 1.7),
        'stoppering': ((.76, -.44, DECK + .3), (.4, .09, DECK + .085), 42, 6.3, 2.59),
        'above': ((.12, -.3, DECK + .6), (.16, .09, DECK + .02), 32, 8, 2.0),
    }


def motion_frames():
    """7.2 s, two filling cycles: a slow arc from the needles out to take in the stoppering arm."""
    n = int(DURATION * FPS)
    for f in range(n):
        s = ease(f / (n - 1))
        eye = V((-.2, -.36, DECK + .17)).lerp(V((.62, -.5, DECK + .34)), s)
        look = V((-.01, .01, DECK + .05)).lerp(V((.23, .07, DECK + .06)), s)
        yield f, f / FPS, tuple(eye), tuple(look), 50 - 12 * s


def qa(sc):
    """Needle-in-neck geometry, indexing interlock, fill volume and SCARA reach at 240 Hz."""
    radial = BORE_R - NEEDLE_R
    clear_index, tip_over_liquid, off_centre, reach, joints, speed, prev = [], [], [], [], [[999, -999], [999, -999]], 0, None
    final = []
    for i in range(int(DURATION * 240) + 1):
        t = i / 240
        n, c = state(t)
        tip = needle_tip(t)
        if c < INDEX:
            clear_index.append(tip - VIAL_H)
        if tip < VIAL_H:
            for s in NEEDLE_SLOTS:
                k = s - 4 * (n + 1)
                off_centre.append(abs(slot_x(slot(k, t)) - slot_x(s)))
                tip_over_liquid.append(tip - (FLOOR_T + level(k, t)))
        p, _, _ = scara(t)
        sh, el, used = solve(p)
        reach.append(used)
        q = (math.degrees(sh), math.degrees(el))
        for j in range(2):
            joints[j] = [min(joints[j][0], q[j]), max(joints[j][1], q[j])]
        if prev:
            speed = max(speed, max(abs((a - b + 180) % 360 - 180) * 240 for a, b in zip(q, prev)))
        prev = q
        if abs(c - 3.5) < 1 / 480:
            final.append(level(-4 * (n + 1), t))
    hidden = []
    for f, t, eye, look, lens in motion_frames():
        sc.at(t)
        sc.aim(eye, look, lens)
        target = V((slot_x(1), 0, DECK + VIAL_H + .004))
        d = target - V(eye)
        p = V(eye)
        for _ in range(8):                                           # look through glass
            ok, loc, _n, _i, obj, _m = sc.s.ray_cast(bpy.context.evaluated_depsgraph_get(), p, d.normalized(), distance=(target - p).length - .01)
            name = obj.name.split('.')[0] if ok else None
            if name not in ('vial', 'liquid', 'front_glass', 'side_glass'):
                break
            p = loc + d.normalized() * .0005
        if name and name not in ('needle', 'stopper'):
            hidden.append((f, name))
    volume = math.pi * INNER_R**2 * (sum(final) / len(final)) * 1e6
    return dict(seconds=DURATION, vials_per_minute=round(4 * 60 / CYCLE), needle_to_neck_radial_clearance_mm=round((radial - max(off_centre)) * 1000, 2),
                needle_tip_above_vial_during_index_mm=round(min(clear_index) * 1000, 1), needle_tip_above_liquid_mm=round(min(tip_over_liquid) * 1000, 2),
                fill_volume_ml=round(volume, 2), scara_reach_fraction=round(max(reach), 3), shoulder_deg=[round(v, 1) for v in joints[0]],
                elbow_deg=[round(v, 1) for v in joints[1]], peak_joint_speed_deg_s=round(speed), assumed_joint_limit_deg_s=JOINT_LIMIT, within_joint_speed=speed <= JOINT_LIMIT, camera_frames_vial_neck_hidden=len(hidden),
                hidden_by=sorted({n for _, n in hidden}),
                method='scripted positions; no fluid, airflow, sterility, particle or force simulation, and the isolator is not engineered')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-pharma.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        frames = list(motion_frames())
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, len(frames))
        for f, t, eye, look, lens in frames:
            if first <= f < last:
                sc.at(t)
                sc.aim(eye, look, lens, 5.6)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 160) if full else (640, 360, 48)))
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
