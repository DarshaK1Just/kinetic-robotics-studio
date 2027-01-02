"""Two gantry machines. SCENE=printing: a large-format pellet printer lays beads on a fluted planter.
SCENE=waterjet: an abrasive waterjet cuts sprockets from plate over a water tank. Metres, z up.
  SCENE=... blender -b -P workbench/tools/studio/gantry.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import bisect
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402


class Path:
    """A polyline addressed by distance."""
    def __init__(self, points):
        self.p = [V(q) for q in points]
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.total = self.s[-1]

    def at(self, s):
        s = min(max(s, 0), self.total)
        i = min(bisect.bisect_right(self.s, s), len(self.p) - 1)
        d = self.s[i] - self.s[i - 1]
        return self.p[i - 1].lerp(self.p[i], (s - self.s[i - 1]) / d if d else 0)


def line(name, points, radius, mat, caps=True):
    """A bead or kerf as a curve that can be drawn part way with bevel_factor_end."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for q, co in zip(sp.points, points):
        q.co = (*co, 1)
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radius, 3, caps
    cu.bevel_factor_mapping_end = 'SPLINE'
    cu.materials.append(mat)
    return link(name, cu)


def machine(o, parent=None):
    if parent:
        o.parent = parent
    o['machine'] = True
    return o


def common(m):
    plain = M.plain
    m.update(floor=M.scanned('concrete_floor_worn_001', 2.6, value=.7), wall=M.scanned('brushed_concrete_2', 2.4, value=.75),
             black=M.paint('black_anodised', (.022, .024, .028), .38, wear=.4), orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.4),
             white=M.paint('machine_white', (.6, .62, .62), .3, wear=.25, grime=.6), steel=plain('ground_rail', (.55, .56, .58), .17, metallic=1.0),
             brass=plain('brass', (.55, .36, .09), .25, metallic=1.0), hose=plain('hose', (.015, .017, .02), .5),
             glow=plain('lamp', (1, 1, 1), .3, emit=(1, .96, .9), strength=5), red=plain('estop', (.5, .01, .008), .3),
             screen=plain('screen', (.01, .06, .1), .1, emit=(.03, .22, .3), strength=1.2))
    return m


def room(m):
    slab('floor', -5, 5, -4, 4, m['floor'])
    box('wall', (10, .1, 3.4), (0, 2.1, 1.7), m['wall'], 0)
    box('wall_stripe', (10, .004, .09), (0, 2.048, 1.05), m['orange'], 0)
    for x in (-1.6, 1.2):
        box('wall_lamp', (.9, .04, .05), (x, 2.03, 2.25), m['glow'], .006)


# ------------------------------------------------------------------ printing
LAYER, BEAD, LAYERS = .0045, .0041, 92
BED = .52
PRINT_T = 9.0
FIRST, SHOWN = 62.15, 1.55                                  # layers already laid at the start, and laid during the film


def ring(k, n=240):
    """Centre line of layer k: a twelve-flute planter that widens, narrows and twists as it rises."""
    f = k / LAYERS
    r0 = .17 + .055 * math.sin(math.pi * min(1, f * 1.15)) - .02 * f
    z = BED + (k + .5) * LAYER
    pts = []
    for i in range(n + 1):
        a = math.tau * i / n
        r = r0 * (1 + .085 * math.cos(12 * (a + 1.1 * f)))
        pts.append(V((r * math.cos(a), r * math.sin(a), z)))
    return pts


class Printer(Stage):
    EXPOSURE = -.3

    def build(self):
        R = random.Random(21)
        m = self.m = common({})
        plain = M.plain
        poly = m['polymer'] = plain('polymer_orange', (.82, .2, .006), .33)
        m['sage'] = plain('polymer_sage', (.22, .33, .25), .4)
        m['bed'] = M.metal('build_plate', (.09, .095, .1), .45, grime=.4)
        m['pellet'] = plain('pellet', (.8, .24, .02), .3)
        m['clear'] = plain('hopper_clear', (.9, .93, .95), .06, transmission=1.0)
        room(m)
        box('cabinet', (1.16, .96, BED - .09), (0, 0, (BED - .09) / 2 + .03), m['white'], .02)
        box('cabinet_door', (.52, .005, .3), (-.28, -.482, .24), m['black'], .002)
        box('cabinet_screen', (.2, .004, .11), (.3, -.483, .3), m['screen'], 0)
        geo.text('KINETIC  LF4', (.3, -.486, .18), m['black'], .035, (math.pi / 2, 0, 0))
        geo.cyl('estop', (.47, -.48, .3), (.47, -.505, .3), .022, m['red'], 24, .004)
        box('bed_frame', (1.02, .82, .04), (0, 0, BED - .04), m['black'], .006)
        box('bed', (.96, .76, .02), (0, 0, BED - .01), m['bed'], .002)
        for x in (-.55, .55):
            for y in (-.46, .46):
                box('post', (.06, .06, 1.25), (x, y, .65), m['black'], .006)
                geo.cyl('lead_screw', (x * .93, y * .93, .45), (x * .93, y * .93, 1.26), .008, m['steel'], 12, 0)
            box('top_rail', (.07, .99, .06), (x, 0, 1.3), m['black'], .008)
        box('top_back', (1.17, .06, .06), (0, .46, 1.3), m['black'], .008)
        # layers
        self.rings = [ring(k) for k in range(LAYERS)]
        last = int(FIRST + SHOWN) + 1
        self.beads = [line('bead', self.rings[k], BEAD, poly) for k in range(last)]
        self.paths = [Path(r) for r in self.rings[:last]]
        # finished prints on a bench behind
        box('bench', (1.4, .5, .05), (-1.35, 1.5, .62), m['black'], .01)
        for x in (-2.0, -.7):
            box('bench_leg', (.05, .4, .6), (x, 1.5, .3), m['black'], .006)
        for at, mat in (((-1.75, 1.5), m['sage']), ((-1.15, 1.45), poly)):
            for k in range(0, 74):
                o = line('stock_bead', [p + V((at[0], at[1], .645 - BED)) for p in ring(k, 120)], BEAD, mat)
        # gantry: a beam along x riding y on two side carriages, all at the height of the layer
        g = self.gantry = geo.empty('gantry', (0, 0, 0))
        for x in (-.55, .55):
            machine(box('side_carriage', (.1, .16, .1), (x, 0, .27), m['orange'], .012), g)
        machine(box('beam', (1.12, .07, .09), (0, .075, .27), m['white'], .01), g)
        machine(geo.cyl('beam_rail', (-.52, .036, .27), (.52, .036, .27), .012, m['steel'], 24, .001), g)
        h = self.head = geo.empty('head', (0, 0, 0))                         # origin at the nozzle tip
        machine(geo.cyl('nozzle_tip', (0, 0, 0), (0, 0, .012), .0055, m['brass'], 24, .0006), h)
        machine(geo.lathe('nozzle', (0, 0, .012), Z, [(.0055, 0), (.017, .02), (.017, .03)], m['brass'], 48), h)
        for i, z in enumerate((.046, .082, .118)):
            machine(geo.cyl('heater_band', (0, 0, z), (0, 0, z + .026), .031, m['steel'], 40, .002), h)
            machine(geo.cyl('heater_clip', (.028, -.012, z + .013), (.04, -.017, z + .013), .005, m['black'], 12, .001), h)
        machine(geo.cyl('barrel', (0, 0, .03), (0, 0, .2), .022, m['black'], 32, .002), h)
        machine(box('head_block', (.13, .09, .12), (0, .004, .24), m['black'], .012), h)
        machine(box('head_plate', (.09, .012, .2), (0, .035, .25), m['white'], .004), h)
        machine(geo.cyl('drive_motor', (0, -.01, .3), (0, -.01, .39), .045, m['orange'], 48, .006), h)
        machine(geo.lathe('hopper', (.085, -.005, .25), Z, [(.018, 0), (.052, .09), (.052, .15)], m['clear'], 48, cap=False), h)
        for _ in range(260):
            a, z = R.uniform(0, 6.28), R.random()
            r = (.018 + .028 * min(1, z * 1.6)) * math.sqrt(R.random())
            machine(geo.cyl('pellet', (.085 + r * math.cos(a), -.005 + r * math.sin(a), .265 + z * .09), (.085 + r * math.cos(a) + .003, -.005 + r * math.sin(a), .268 + z * .09), .0045, m['pellet'], 8, 0), h)
        machine(geo.tube('feed', [(.02, -.01, .25), (.06, -.008, .235), (.085, -.005, .255)], .011, m['hose'], 12), h)
        for s in (-1, 1):                                                   # part cooling
            machine(geo.tube('cooling', [(s * .06, -.02, .17), (s * .07, -.02, .07), (s * .035, -.01, .025)], .009, m['black'], 12), h)
        machine(box('head_led', (.08, .006, .008), (0, -.043, .19), m['glow'], .001), h)
        self.cable = machine(geo.tube('cable', [(0, .01, .38), (.05, .1, .52), (.2, .11, .45)], .016, m['hose'], 12), h)
        area('key', (-1.1, -1.0, 1.9), 30, .6, (0, 0, BED + .15))
        area('fill', (1.2, -.9, 1.2), 10, .9, (0, 0, BED + .15), (.88, .93, 1))
        area('rim', (.4, .9, 1.4), 24, .3, (0, 0, BED + .2), (1, .9, .8))
        area('top', (0, -.3, 2.2), 14, 1.4, (0, 0, BED))

    def progress(self, t):
        return FIRST + SHOWN * t / PRINT_T

    def tip(self, t):
        p = self.progress(t)
        k = int(p)
        return self.paths[k].at((p - k) * self.paths[k].total)

    def pose(self, t):
        p = self.progress(t)
        k, f = int(p), p - int(p)
        for i, o in enumerate(self.beads):
            o.hide_render = o.hide_viewport = i > k
            o.data.bevel_factor_end = f if i == k else 1.0
        q = self.tip(t) + Z * BEAD
        self.head.location = q
        self.gantry.location = (0, q.y, q.z)

    def camera_at(self, s, t):
        s = ease(s)
        q = self.tip(t)
        eye = V((-.38, -1.02, 1.12)).lerp(V((.1, -1.04, 1.03)), s)
        return eye, V((q.x * .3, q.y * .3, BED + .22)), 52

    def shots(self):
        q = self.tip(4.0)
        return {'machine': ((1.65, -2.1, 1.55), (-.1, 0, .72), 42, 8, 4.0), 'nozzle': (tuple(q + V((-.14, -.28, .11))), tuple(q + V((0, 0, .03))), 70, 5.6, 4.0),
                'part': ((-.6, -.72, .98), (0, 0, .68), 60, 5.6, 7.0)}

    def qa(self):
        """Nozzle speed, clearance of everything but the nozzle above the print, travel, and visibility of the nozzle."""
        speed, prev = 0, None
        for i in range(int(PRINT_T * 120)):
            t = i / 120
            q = self.tip(t)
            if prev is not None and abs(q.z - prev.z) < 1e-6:
                speed = max(speed, (q - prev).length * 120)
            prev = q
        low = []
        for i in range(0, int(PRINT_T * 24), 6):
            t = i / 24
            self.at(t)
            top = BED + (int(self.progress(t)) + 1) * LAYER
            parts = [o for o in self.s.objects if o.type == 'MESH' and o.get('machine') and o.name.split('.')[0] not in ('nozzle_tip', 'nozzle')]
            low.append(min((o.matrix_world @ V(c)).z for o in parts for c in o.bound_box) - top)
        hidden = []
        for f in range(int(PRINT_T * 24)):
            t = f / 24
            self.at(t)
            eye = self.camera_at(f / (PRINT_T * 24 - 1), t)[0]
            name = self.first_hit(eye, self.tip(t) + Z * .008, through=('nozzle_tip', 'bead'), stop_short=.012)
            if name:
                hidden.append((f, name))
        return dict(seconds=PRINT_T, layer_mm=LAYER * 1000, bead_mm=BEAD * 2000, layers_shown=SHOWN, layers_total=LAYERS, peak_nozzle_speed_mm_s=round(speed * 1000),
                    time_compression=1.0, height_so_far_mm=round((FIRST + SHOWN) * LAYER * 1000), lowest_non_nozzle_part_above_print_mm=round(min(low) * 1000, 1),
                    camera_frames_nozzle_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='layers drawn along the programmed path; extrusion, cooling, adhesion, warping and support not modelled')


# ------------------------------------------------------------------ waterjet
TOPW, WATER, PLATE_T = .82, .803, .006
JET_T = 9.0
CUT_FROM, CUT_SPAN = .34, .26                               # fraction of the current outline done at the start, and in the film


def sprocket(cx, cy, n=600):
    pts = []
    for i in range(n + 1):
        a = math.tau * i / n
        tooth = (a * 18 / math.tau) % 1
        r = .118 + .016 * max(0, min(1, 2.2 * math.sin(math.pi * tooth) - .6))
        pts.append(V((cx + r * math.cos(a), cy + r * math.sin(a), TOPW)))
    return pts


def holes(cx, cy):
    def circle(x, y, r, n=90):
        return [V((x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), TOPW)) for i in range(n + 1)]
    return [circle(cx, cy, .03)] + [circle(cx + .07 * math.cos(math.tau * k / 5), cy + .07 * math.sin(math.tau * k / 5), .017) for k in range(5)]


class Waterjet(Stage):
    EXPOSURE = -.6

    def build(self):
        R = random.Random(8)
        m = self.m = common({})
        plain = M.plain
        m['plate'] = M.metal('mild_steel_plate', (.11, .105, .1), .55, grime=1.4)
        m['slat'] = M.metal('slat_rust', (.16, .09, .05), .6, grime=1.6)
        m['kerf'] = plain('kerf', (.004, .004, .004), .6)
        m['water'] = plain('tank_water', (.28, .36, .34), .04, transmission=.92)
        m['tank'] = M.paint('tank_paint', (.06, .13, .2), .4, wear=.8, grime=1.2)
        m['jet'] = plain('jet', (.9, .95, 1), .05, emit=(.7, .85, 1), strength=1.1)
        m['drop'] = plain('drop', (.8, .88, .95), .08, transmission=.7, emit=(.7, .84, 1), strength=.35)
        m['garnet'] = plain('abrasive', (.2, .04, .03), .5)
        room(m)
        # tank
        for y in (-.5, .5):
            box('tank_wall', (1.5, .05, .36), (0, y, .67), m['tank'], .008)
        for x in (-.75, .75):
            box('tank_wall', (.05, 1.05, .36), (x, 0, .67), m['tank'], .008)
        box('tank_floor', (1.5, 1.05, .04), (0, 0, .5), m['tank'], .004)
        for x in (-.68, .68):
            for y in (-.42, .42):
                box('tank_leg', (.09, .09, .5), (x, y, .25), m['black'], .008)
        geo.text('KINETIC  WJ3', (.38, -.527, .66), m['white'], .06, (math.pi / 2, 0, 0))
        # water with a light ripple
        n, k = 150, 100
        verts = [V((-.72 + 1.44 * i / n, -.47 + .94 * j / k, 0)) for j in range(k + 1) for i in range(n + 1)]
        for v in verts:
            v.z = WATER + .0022 * noise.noise(v * 22) + .001 * noise.noise(v * 61)
        me = bpy.data.meshes.new('water')
        me.from_pydata(verts, [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)])
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(m['water'])
        link('water', me)
        for i in range(25):                                                 # sacrificial slats with worn tops
            x = -.69 + i * .0575
            pts = [(-.46, .64)] + [(-.46 + .92 * j / 60, .8135 - R.uniform(0, .008) * (j % 2)) for j in range(61)] + [(.46, .64)]
            me = bpy.data.meshes.new('slat')
            bm = bmesh.new()
            face = bm.faces.new([bm.verts.new((x, y, z)) for y, z in pts])
            bmesh.ops.solidify(bm, geom=[face], thickness=.004)
            bm.to_mesh(me)
            bm.free()
            me.materials.append(m['slat'])
            link('slat', me)
        box('plate', (1.0, .6, PLATE_T), (0, 0, TOPW - PLATE_T / 2), m['plate'], .0012)
        for x in (-.52, .52):
            for y in (-.2, .2):
                box('clamp', (.07, .045, .018), (x, y, TOPW + .002), m['orange'], .003)
        # kerfs: two finished parts and one being cut
        for cx in (-.31, .31):
            for path in holes(cx, .06) + [sprocket(cx, .06)]:
                line('kerf', path, .0011, m['kerf'])
        for path in holes(0, -.04):
            line('kerf', path, .0011, m['kerf'])
        outline = sprocket(0, -.04)
        self.path = Path(outline)
        self.kerf = line('kerf_live', outline, .0011, m['kerf'])
        # gantry on rails along the long sides of the tank
        for x in (-.8, .8):
            box('y_rail_cover', (.08, 1.1, .07), (x, 0, .89), m['black'], .012)
            geo.cyl('y_rail', (x, -.52, .935), (x, .52, .935), .012, m['steel'], 24, .001)
        g = self.gantry = geo.empty('gantry', (0, 0, 0))
        for x in (-.8, .8):
            machine(box('upright', (.09, .15, .22), (x, .1, 1.05), m['white'], .016), g)
        machine(box('beam', (1.68, .09, .11), (0, .12, 1.18), m['white'], .012), g)
        for z in (1.15, 1.21):
            machine(geo.cyl('x_rail', (-.78, .07, z), (.78, .07, z), .009, m['steel'], 24, .001), g)
        machine(geo.text('KINETIC', (.5, .072, 1.25), m['orange'], .035, (math.pi / 2, 0, 0)), g)
        h = self.head = geo.empty('head', (0, 0, 0))                        # origin where the jet meets the plate
        machine(geo.cyl('mixing_tube', (0, 0, .0025), (0, 0, .075), .0048, m['steel'], 24, .0004), h)
        machine(geo.cyl('tube_holder', (0, 0, .062), (0, 0, .11), .017, m['brass'], 6, .002), h)
        machine(geo.cyl('mixing_chamber', (0, 0, .11), (0, 0, .17), .028, m['steel'], 40, .003), h)
        machine(geo.cyl('valve_body', (0, 0, .17), (0, 0, .25), .034, m['black'], 40, .005), h)
        machine(geo.cyl('valve_cap', (0, 0, .25), (0, 0, .29), .026, m['orange'], 40, .004), h)
        machine(box('z_plate', (.1, .02, .24), (0, .045, .27), m['white'], .004), h)
        machine(geo.cyl('z_motor', (0, .04, .39), (0, .04, .47), .032, m['black'], 32, .004), h)
        machine(geo.tube('high_pressure', [(0, 0, .29), (0, 0, .36), (-.05, .01, .42), (-.11, .05, .45), (-.14, .09, .43)], .006, m['steel'], 12), h)
        machine(geo.tube('abrasive_hose', [(.026, 0, .13), (.08, -.005, .16), (.12, .02, .28), (.1, .08, .42)], .008, m['hose'], 12), h)
        machine(geo.cyl('splash_collar', (0, 0, .045), (0, 0, .055), .02, m['black'], 32, .002), h)
        self.jet = machine(geo.cyl('jet_stream', (0, 0, -.001), (0, 0, .003), .0011, m['jet'], 12, 0), h)
        flake = geo.lathe('drop', (0, 0, 0), Z, [(.0001, -.0012), (.00062, -.0004), (.00055, .0006), (.0001, .0013)], m['drop'], 8)
        mesh = flake.data
        bpy.data.objects.remove(flake)
        self.spray = [(link('drop', mesh), R.random(), R.uniform(0, 6.28), R.uniform(.06, .42), R.uniform(.1, .8), R.uniform(.5, 1.3)) for _ in range(900)]
        for _ in range(900):                                                # spent abrasive on the plate
            p = self.path.at(self.path.total * R.uniform(0, CUT_FROM + CUT_SPAN * .5))
            box('grit', (.0012, .001, .0006), (p.x + R.gauss(0, .012), p.y + R.gauss(0, .012), TOPW + .0003), m['garnet'], 0, R.uniform(0, 3))
        # pendant
        box('pendant', (.22, .06, .17), (1.02, -.4, 1.12), m['black'], .012)
        box('pendant_screen', (.18, .004, .11), (1.02, -.432, 1.135), m['screen'], 0)
        geo.cyl('pendant_post', (1.02, -.39, 0), (1.02, -.39, 1.05), .022, m['black'], 16, .003)
        area('key', (-1.1, -.9, 1.9), 26, .5, (0, 0, TOPW))
        area('fill', (1.1, -1.0, 1.4), 9, .8, (0, 0, TOPW), (.88, .93, 1))
        area('rim', (.3, .9, 1.35), 26, .25, (0, 0, TOPW + .05), (.85, .92, 1))
        area('top', (0, -.2, 2.2), 12, 1.5, (0, 0, TOPW))

    def length(self, t):
        return self.path.total * (CUT_FROM + CUT_SPAN * t / JET_T)

    def tip(self, t):
        return self.path.at(self.length(t))

    def pose(self, t):
        p = self.tip(t)
        self.kerf.data.bevel_factor_end = self.length(t) / self.path.total
        self.head.location = p
        self.gantry.location = (0, p.y, 0)
        for o, phase, a, speed, up, life in self.spray:
            age = ((t * 2.7 * life + phase) % 1.0) * .14
            vz = up * speed * 1.5
            h = .002 + vz * age - 4.9 * age * age
            d = speed * .45 * age + .003
            o.location = (p.x + math.cos(a) * d, p.y + math.sin(a) * d, TOPW + h)
            v = V((math.cos(a) * speed * .45, math.sin(a) * speed * .45, vz - 9.8 * age))
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = v.to_track_quat('Z', 'Y')
            o.scale = (1, 1, 1 + v.length * 3)
            o.hide_render = o.hide_viewport = h < 0

    def camera_at(self, s, t):
        s = ease(s)
        p = self.tip(t)
        eye = V((-.5, -.66, 1.24)).lerp(V((-.08, -.72, 1.2)), s)
        return eye, V((p.x * .45, p.y * .45 - .02, TOPW + .04)), 55

    def shots(self):
        p = self.tip(4.0)
        return {'machine': ((1.55, -1.85, 1.9), (0, 0, .82), 42, 8, 4.0), 'jet': (tuple(p + V((-.13, -.25, .11))), tuple(p + V((0, 0, .022))), 65, 5.6, 4.0),
                'parts': ((-.62, -.5, 1.42), (-.06, .02, TOPW), 45, 8, 7.5)}

    def qa(self):
        """Path inside the plate and clear of clamps, standoff, feed against a realistic rate, and visibility of the jet."""
        paths = [sprocket(cx, cy) for cx, cy in ((-.31, .06), (.31, .06), (0, -.04))]
        inside = min(min(.5 - abs(p.x), .3 - abs(p.y)) for path in paths for p in path)
        clamp = min(math.hypot(max(0, abs(p.x - x) - .035), max(0, abs(p.y - y) - .0225)) for p in self.path.p for x in (-.52, .52) for y in (-.2, .2))
        apart = min((a - b).length for i, u in enumerate(paths) for v in paths[i + 1:] for a in u[::3] for b in v[::3])
        hidden = []
        for f in range(int(JET_T * 24)):
            t = f / 24
            self.at(t)
            eye = self.camera_at(f / (JET_T * 24 - 1), t)[0]
            name = self.first_hit(eye, self.tip(t) + Z * .012, through=('drop', 'jet_stream', 'mixing_tube', 'grit'), stop_short=.01)
            if name:
                hidden.append((f, name))
        shown = self.path.total * CUT_SPAN / JET_T
        return dict(seconds=JET_T, plate_mm=PLATE_T * 1000, standoff_mm=2.5, path_margin_inside_plate_mm=round(inside * 1000), gap_between_parts_mm=round(apart * 1000),
                    nearest_clamp_mm=round(clamp * 1000), feed_shown_mm_s=round(shown * 1000, 1), assumed_real_feed_mm_s=5.0, time_compression=round(shown / .005, 1),
                    camera_frames_jet_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='programmed path only; jet taper, lag, pressure, abrasive flow and part drop-out not modelled')


SCENES = {'printing': (Printer, PRINT_T), 'waterjet': (Waterjet, JET_T)}

if __name__ == '__main__':
    cls, seconds = SCENES[os.environ.get('SCENE', 'printing')]
    run(cls, os.environ.get('SCENE', 'printing'), seconds)
