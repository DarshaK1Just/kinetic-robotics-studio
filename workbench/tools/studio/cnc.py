"""Eleventh benchmark: a gantry router mills a pocket into an aluminium plate. The removed material follows the cutter.
Gantry travels along y, carriage along x, the operator side is -y. Metres, z up.
  blender -b -P workbench/tools/studio/cnc.py -- preview|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

DURATION = 6.0
TABLE = .9
STOCK = dict(x=.34, y=.22, t=.03)
TOP = TABLE + .02 + STOCK['t']
POCKET = dict(x=.24, y=.13, depth=.006)
TOOL_R, STEPOVER = .006, .0078
RPM, FLUTES = 18000, 3
CELL = .0015                                          # surface grid spacing
R = random.Random(9)


def toolpath():
    """Back-and-forth passes that clear the pocket, as a polyline of tool centres."""
    hx, hy = POCKET['x'] / 2 - TOOL_R, POCKET['y'] / 2 - TOOL_R
    n = math.ceil(2 * hy / STEPOVER)
    pts = []
    for i in range(n + 1):
        y = -hy + 2 * hy * i / n
        row = [V((-hx, y, 0)), V((hx, y, 0))]
        pts += row if i % 2 == 0 else row[::-1]
    pts += [V((-hx, -hy, 0)), V((hx, -hy, 0)), V((hx, hy, 0)), V((-hx, hy, 0)), V((-hx, -hy, 0))]     # finishing lap
    return pts


PATH = toolpath()
LENGTHS = [(b - a).length for a, b in zip(PATH, PATH[1:])]
TOTAL = sum(LENGTHS)
START, SPAN = .55, .42                                # the film shows this part of the job, compressed in time


def along(s):
    for (a, b), d in zip(zip(PATH, PATH[1:]), LENGTHS):
        if s <= d:
            return a.lerp(b, s / d if d else 0)
        s -= d
    return PATH[-1].copy()


def cut_length(t):
    return TOTAL * (START + SPAN * t / DURATION)


class Surface:
    """The top of the stock as a height grid; cells under the cutter's track are lowered."""
    def __init__(self, mat_raw, mat_cut):
        nx, ny = int(STOCK['x'] / CELL) + 1, int(STOCK['y'] / CELL) + 1
        self.xs = [-STOCK['x'] / 2 + STOCK['x'] * i / (nx - 1) for i in range(nx)]
        self.ys = [-STOCK['y'] / 2 + STOCK['y'] * j / (ny - 1) for j in range(ny)]
        self.nx, self.ny = nx, ny
        verts = [(x, y, TOP) for y in self.ys for x in self.xs]
        faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
        me = self.me = bpy.data.meshes.new('work_top')
        me.from_pydata(verts, [], faces)
        uv = me.uv_layers.new(name='UVMap')
        for li, loop in enumerate(me.loops):
            co = verts[loop.vertex_index]
            uv.data[li].uv = (co[0], co[1])
        me.materials.append(mat_raw)
        me.materials.append(mat_cut)
        link('work_top', me)
        self.depth = [0.0] * len(verts)
        self.done = 0.0
        self.owner = faces

    def cut_to(self, length):
        if length < self.done - 1e-9:
            self.depth, self.done = [0.0] * len(self.depth), 0.0
        dx, dy = self.xs[1] - self.xs[0], self.ys[1] - self.ys[0]
        s = self.done
        while s < length:
            p = along(s)
            i0, i1 = int((p.x - TOOL_R - self.xs[0]) / dx), int((p.x + TOOL_R - self.xs[0]) / dx) + 2
            j0, j1 = int((p.y - TOOL_R - self.ys[0]) / dy), int((p.y + TOOL_R - self.ys[0]) / dy) + 2
            for j in range(max(0, j0), min(self.ny, j1)):
                for i in range(max(0, i0), min(self.nx, i1)):
                    if math.hypot(self.xs[i] - p.x, self.ys[j] - p.y) <= TOOL_R + .0002:
                        self.depth[j * self.nx + i] = POCKET['depth']
            s += TOOL_R * .25
        self.done = length
        for k, v in enumerate(self.me.vertices):
            v.co.z = TOP - self.depth[k]
        cut = self.depth
        for p, f in zip(self.me.polygons, self.owner):
            p.material_index = int(cut[f[0]] > 0 or cut[f[2]] > 0)
        self.me.update()


class Mill(Stage):
    EXPOSURE = -.35

    def build(self):
        plain = M.plain
        m = self.m = dict(
            floor=M.scanned('concrete_floor_worn_001', 2.6, value=.75), wall=M.scanned('brushed_concrete_2', 2.4, value=.8),
            stock=M.metal('aluminium_stock', (.55, .56, .57), .42, brushed=1.2, grime=.15), cut=plain('fresh_cut', (.62, .63, .64), .34, metallic=1.0),
            plate=M.metal('tooling_plate', (.32, .33, .34), .38, grime=.5), black=M.paint('black_anodised', (.025, .027, .03), .38, wear=.4),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.5), white=M.paint('machine_white', (.6, .62, .62), .3, wear=.2, grime=.4),
            steel=plain('ground_rail', (.55, .56, .58), .16, metallic=1.0), tool=plain('carbide', (.3, .31, .33), .24, metallic=1.0),
            chip=plain('chip', (.62, .63, .65), .38, metallic=1.0), hose=plain('hose', (.015, .017, .02), .5), blue=plain('coolant_line', (.01, .1, .4), .35),
            glow=plain('lamp', (1, 1, 1), .3, emit=(1, .97, .92), strength=7), red=plain('estop', (.5, .01, .008), .3), screen=plain('screen', (.01, .06, .1), .1, emit=(.03, .22, .3), strength=1.2))
        slab('floor', -4, 4, -3, 3, m['floor'])
        box('wall', (8, .1, 3), (0, 2.2, 1.5), m['wall'], 0)
        box('stand', (1.1, .9, .06), (0, 0, TABLE - .13), m['black'], .012)
        for x in (-.5, .5):
            for y in (-.4, .4):
                box('stand_leg', (.08, .08, TABLE - .16), (x, y, (TABLE - .16) / 2), m['black'], .012)
        box('bed', (.92, .74, .08), (0, 0, TABLE - .06), m['plate'], .006)
        box('plate', (.66, .5, .02), (0, 0, TABLE), m['plate'], .003)
        for i in range(-5, 6):
            for j in range(-3, 4):
                geo.cyl('grid_hole', (i * .055, j * .065, TABLE + .0098), (i * .055, j * .065, TABLE + .0102), .0045, m['hose'], 14, 0)
        sx, sy = STOCK['x'] / 2, STOCK['y'] / 2
        # stock sides and underside; the top is the height grid
        for name, size, at in (('stock_side', (STOCK['x'], .0016, STOCK['t']), (0, -sy + .0008, TOP - STOCK['t'] / 2)),
                               ('stock_side', (STOCK['x'], .0016, STOCK['t']), (0, sy - .0008, TOP - STOCK['t'] / 2)),
                               ('stock_side', (.0016, STOCK['y'], STOCK['t']), (-sx + .0008, 0, TOP - STOCK['t'] / 2)),
                               ('stock_side', (.0016, STOCK['y'], STOCK['t']), (sx - .0008, 0, TOP - STOCK['t'] / 2))):
            box(name, size, at, m['stock'], 0)
        self.surface = Surface(m['stock'], m['cut'])
        self.clamps = []
        for x in (-sx - .02, sx + .02):
            for y in (-.06, .06):
                self.clamps.append(box('clamp', (.06, .032, .014), (x, y, TOP - .004), m['black'], .003))
                self.clamps.append(box('clamp_heel', (.022, .032, .03), (x + math.copysign(.025, x), y, TABLE + .025), m['black'], .002))
                geo.cyl('clamp_screw', (x + math.copysign(.006, x), y, TOP), (x + math.copysign(.006, x), y, TOP + .012), .008, m['steel'], 6, .001)
        for x in (-.41, .41):
            box('y_rail_base', (.05, .82, .05), (x, 0, TABLE + .0), m['black'], .006)
            geo.cyl('y_rail', (x, -.39, TABLE + .038), (x, .39, TABLE + .038), .011, m['steel'], 24, .001)
            geo.cyl('y_screw', (x * .93, -.39, TABLE + .005), (x * .93, .39, TABLE + .005), .007, m['tool'], 20, 0)
        g = self.gantry = geo.empty('gantry', (0, 0, 0))
        def on(parent, o):
            o.parent = parent
            o['machine'] = True
            return o
        for x in (-.43, .43):
            on(g, box('upright', (.06, .14, .3), (x, .06, TABLE + .16), m['white'], .012))
            on(g, box('truck', (.075, .16, .05), (x * .955, .06, TABLE + .045), m['black'], .008))
        on(g, box('beam', (.92, .075, .15), (0, .09, TABLE + .33), m['white'], .01))
        for z in (.29, .37):
            on(g, geo.cyl('x_rail', (-.43, .046, TABLE + z), (.43, .046, TABLE + z), .01, m['steel'], 24, .001))
        on(g, geo.cyl('x_screw', (-.43, .046, TABLE + .33), (.43, .046, TABLE + .33), .007, m['tool'], 20, 0))
        on(g, geo.text('KINETIC  GX2', (.25, .0515, TABLE + .394), m['black'], .017, (math.pi / 2, 0, 0)))
        on(g, box('chain_tray', (.9, .05, .012), (0, .11, TABLE + .415), m['black'], .002))
        c = self.carriage = geo.empty('carriage', (0, 0, 0))
        on(c, box('saddle', (.13, .03, .17), (0, .025, TABLE + .33), m['black'], .006))
        z = self.z_slide = geo.empty('z_slide', (0, 0, 0))
        on(z, box('z_plate', (.1, .018, .2), (0, .004, .125), m['plate'], .003))
        on(z, geo.cyl('spindle', (0, -.035, .045), (0, -.035, .2), .038, m['orange'], 48, .005))
        on(z, geo.cyl('spindle_top', (0, -.035, .2), (0, -.035, .232), .031, m['black'], 40, .004))
        for h in (.07, .16):
            on(z, box('spindle_clamp', (.094, .062, .028), (0, -.02, h), m['black'], .006))
        on(z, geo.cyl('collet_nut', (0, -.035, .03), (0, -.035, .046), .017, m['steel'], 6, .001))
        on(z, geo.cyl('collet', (0, -.035, .022), (0, -.035, .032), .01, m['steel'], 32, .001))
        self.cutter = geo.empty('cutter', (0, -.035, 0))
        self.cutter.parent = z
        on(self.cutter, geo.cyl('shank', (0, 0, .018), (0, 0, .03), TOOL_R, m['tool'], 32, 0))
        for k in range(FLUTES):
            pts = []
            for i in range(15):
                f = i / 14
                a = k * math.tau / FLUTES + f * 2.1
                pts.append((TOOL_R * .68 * math.cos(a), TOOL_R * .68 * math.sin(a), f * .019))
            on(self.cutter, geo.tube('flute', pts, TOOL_R * .36, m['tool'], 8))
        on(z, geo.tube('coolant', [(.045, -.02, .18), (.065, -.06, .09), (.03, -.06, .035), (.012, -.047, .012)], .004, m['blue'], 10))
        self.hoses = [on(z, geo.tube('power', [(0, -.02, .225), (.02, .02, .3), (.06, .08, .29)], .012, m['hose'], 12))]
        # chips: a standing drift behind the cutter plus a thrown spray recomputed each frame
        flake = box('chip', (.0022, .0008, .0002), (0, 0, -5), m['chip'], 0)
        mesh = flake.data
        bpy.data.objects.remove(flake)
        self.spray = [(link('flying_chip', mesh), R.random(), R.uniform(0, 6.28), R.uniform(.25, .95), R.uniform(.2, 1)) for _ in range(130)]
        self.laid = []
        for i in range(520):
            f = START + SPAN * R.random() - R.uniform(0, .5)
            if f < 0:
                f = R.random() * START
            p = along(TOTAL * f)
            o = link('chip', mesh)
            a, r = R.uniform(0, 6.28), R.uniform(.008, .05)
            o.location = (p.x + math.cos(a) * r, p.y + math.sin(a) * r, TOP + .0004)
            o.rotation_euler = (R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(0, 6.28))
            self.laid.append((o, TOTAL * f))
        box('lamp_bar', (.7, .03, .018), (0, .05, TABLE + .245), m['glow'], .004).parent = g
        box('pendant', (.15, .05, .22), (.62, -.3, 1.18), m['black'], .012)
        box('pendant_screen', (.12, .002, .085), (.62, -.3265, 1.22), m['screen'], 0)
        geo.cyl('estop', (.62, -.325, 1.11), (.62, -.345, 1.11), .02, m['red'], 24, .004)
        geo.cyl('pendant_arm', (.62, -.3, 1.07), (.54, -.28, .8), .012, m['black'], 16, .002)
        area('key', (-.9, -.8, 1.9), 24, .5, (0, 0, TOP))
        area('fill', (1.0, -.9, 1.35), 9, .8, (0, 0, TOP), (.9, .95, 1))
        area('rim', (.5, .7, 1.7), 18, .3, (0, 0, TOP), (.85, .92, 1))
        area('top', (0, -.2, 1.85), 8, .9, (0, 0, TOP))

    def tip(self, t):
        p = along(cut_length(t))
        return V((p.x, p.y, TOP - POCKET['depth']))

    def pose(self, t):
        p = self.tip(t)
        self.gantry.location = (0, p.y, 0)
        self.carriage.location = (p.x, p.y, 0)
        self.z_slide.location = (p.x, p.y + .035, p.z)
        self.cutter.rotation_euler = (0, 0, -(t * 211.3) % math.tau)
        self.surface.cut_to(cut_length(t))
        for o, at in self.laid:
            o.hide_render = o.hide_viewport = at > cut_length(t) - .01
        head = (along(cut_length(t)) - along(max(0, cut_length(t) - .004)))
        back = math.atan2(-head.y, -head.x)
        for o, phase, a, speed, up in self.spray:
            age = ((t * 3.1 + phase) % 1.0) * .16
            d = back + (a - 3.14) * .5
            h = .006 + up * speed * 1.2 * age - 4.9 * age * age
            o.location = (p.x + math.cos(d) * speed * .55 * age, p.y + math.sin(d) * speed * .55 * age, TOP + h)
            o.rotation_euler = (a * 3 + t * 30, phase * 9 + t * 21, a)
            o.hide_render = o.hide_viewport = h < 0

    def camera_at(self, s, t):
        s = ease(s)
        p = self.tip(t)
        eye = V((-.34, -.42, TOP + .2)).lerp(V((.16, -.3, TOP + .11)), s)
        return eye, V((p.x * .55, p.y * .5, TOP + .02)), 50 + 6 * s

    def shots(self):
        p = self.tip(3.0)
        return {'machine': ((1.15, -1.55, 1.75), (0, 0, 1.05), 40, None, 3.0), 'gantry': ((-.62, -.72, 1.3), (0, .02, 1.04), 45, 5.6, 3.0),
                'cutting': (tuple(p + V((-.11, -.17, .075))), tuple(p + V((0, 0, .012))), 60, 5.6, 3.0)}

    def qa(self):
        """Cutter stays inside the pocket, never meets a clamp, rigid parts clear the work, travel limits and feed."""
        inside, clamp_gap, rigid = [], [], []
        length = 0
        while length <= TOTAL:
            p = along(length)
            inside.append(min(POCKET['x'] / 2 - abs(p.x) - TOOL_R, POCKET['y'] / 2 - abs(p.y) - TOOL_R))
            length += .001
        self.at(0)
        clamps = [(o.location, o.dimensions) for o in self.clamps]
        parts = [o for o in self.s.objects if o.type == 'MESH' and o.get('machine') and o.name.split('.')[0] not in ('shank', 'flute')]
        travel = [[9, -9], [9, -9]]
        for i in range(int(DURATION * 24) + 1):
            self.at(i / 24)
            p = self.tip(i / 24)
            for k in range(2):
                travel[k] = [min(travel[k][0], p[k]), max(travel[k][1], p[k])]
            for at, dim in clamps:
                clamp_gap.append(math.hypot(max(0, abs(p.x - at.x) - dim.x / 2), max(0, abs(p.y - at.y) - dim.y / 2)) - TOOL_R)
            rigid.append(min((o.matrix_world @ V(c)).z for o in parts if o.name.split('.')[0] in ('collet', 'collet_nut', 'spindle', 'spindle_clamp') for c in o.bound_box) - TOP)
        self.at(DURATION)
        cut = [d > 0 for d in self.surface.depth]
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            name = self.first_hit(eye, self.tip(t) + Z * .012, through=('flying_chip', 'chip', 'shank', 'flute', 'coolant'), stop_short=.014)
            if name:
                hidden.append((f, name))
        shown_feed = TOTAL * SPAN / DURATION
        feed = RPM * FLUTES * .00005 / 60                              # 0.05 mm per tooth
        return dict(seconds=DURATION, tool_diameter_mm=TOOL_R * 2000, stepover_mm=STEPOVER * 1000, depth_mm=POCKET['depth'] * 1000,
                    cutter_margin_inside_pocket_mm=round(min(inside) * 1000, 3), cutter_to_clamp_mm=round(min(clamp_gap) * 1000, 1),
                    spindle_and_collet_above_stock_mm=round(min(rigid) * 1000, 1), x_travel_mm=[round(v * 1000) for v in travel[0]], y_travel_mm=[round(v * 1000) for v in travel[1]],
                    feed_shown_mm_s=round(shown_feed * 1000, 1), realistic_feed_mm_s=round(feed * 1000, 1), time_compression=round(shown_feed / feed, 1),
                    pocket_cells_cut=sum(cut), camera_frames_cutter_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='height-field material removal and bounding boxes; cutting forces, deflection, chatter, heat and chip physics not modelled')


if __name__ == '__main__':
    run(Mill, 'cnc', DURATION)
