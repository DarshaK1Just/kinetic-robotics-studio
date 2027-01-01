"""Fifteenth benchmark: a Cartesian lab robot fills a 96-well plate, eight wells at a time, from a reagent trough.
The head travels along x; the eight tips are spaced along y; the camera side is -y. Metres, z up.
  blender -b -P workbench/tools/studio/pipettor.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import sys
import bmesh
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

CYCLE, COLUMNS = 1.7, 4
DURATION = CYCLE * COLUMNS
TABLE = .9
DECK = TABLE + .03
PITCH, WELL_R, WELL_D = .009, .0034, .0109
PLATE_TOP = DECK + .0144
PLATE_X, TROUGH_X = .02, -.115
FIRST = 3                                            # columns already filled when the film starts
TROUGH_TOP = DECK + .03
LIQUID = DECK + .014                                 # reagent level in the trough
TRAVEL = DECK + .062                                 # tip height between the two
TIP_LEN = .052
TIPS_Y = [(i - 3.5) * PITCH for i in range(8)]
FILL = .0068                                         # liquid height left in a well


def column_x(c):
    return PLATE_X + (c - 5.5) * PITCH


def head(t):
    """Tip end position (x, z), how full the tips are (0-1), and how full each column is."""
    n = min(COLUMNS - 1, int(t / CYCLE))
    f = t / CYCLE - n
    target = column_x(FIRST + n)
    low_t, low_w = LIQUID - .007, PLATE_TOP - WELL_D + FILL + .0012
    before = column_x(FIRST + n - 1) if n else PLATE_X
    mix = lambda a, b, u0, u1: a + (b - a) * ease((f - u0) / (u1 - u0))
    if f < .16:
        x, z = mix(before, TROUGH_X, 0, .16), TRAVEL
    elif f < .50:
        x = TROUGH_X
        z = mix(TRAVEL, low_t, .16, .27) if f < .39 else mix(low_t, TRAVEL, .39, .50)
    elif f < .66:
        x, z = mix(TROUGH_X, target, .50, .66), TRAVEL
    else:
        x = target
        z = mix(TRAVEL, low_w, .66, .77) if f < .89 else mix(low_w, TRAVEL, .89, 1.0)
    full = ease((f - .27) / .12) * (1 - ease((f - .77) / .12))
    filled = [1.0 if c < FIRST + n else (ease((f - .77) / .12) if c == FIRST + n else 0.0) for c in range(12)]
    return x, z, full, filled


def well_cell():
    """One 9 mm square of the plate's top with its well: flat rim, wall and rounded bottom."""
    bm = bmesh.new()
    n, h = 32, PITCH / 2
    top = PLATE_TOP
    def square(a):
        c, s = math.cos(a), math.sin(a)
        k = h / max(abs(c), abs(s))
        return (c * k, s * k, top)
    angles = [i * math.tau / n for i in range(n)]
    loops = [[square(a) for a in angles], [((WELL_R + .0005) * math.cos(a), (WELL_R + .0005) * math.sin(a), top) for a in angles]]
    for r, d in ((WELL_R + .0004, .0009), (WELL_R + .0002, .0), (WELL_R, -.0004), (WELL_R * .93, -WELL_D + .0012), (WELL_R * .6, -WELL_D)):
        loops.append([(r * math.cos(a), r * math.sin(a), top + d) for a in angles])
    rows = [[bm.verts.new(p) for p in loop] for loop in loops]
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(rows[-1])
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7:
            e.smooth = False
    me = bpy.data.meshes.new('well')
    bm.to_mesh(me)
    bm.free()
    return me


def shared(o):
    me = o.data
    bpy.data.objects.remove(o)
    return me


class Lab(Stage):
    EXPOSURE = -.45
    WORLD = ((.55, .6, .68, 1), .55)

    def build(self):
        plain = M.plain
        m = self.m = dict(
            bench=plain('epoxy_bench', (.035, .04, .047), .35), wall=plain('lab_wall', (.5, .55, .57), .7), deck=M.metal('deck', (.42, .44, .46), .38, grime=.15),
            white=M.paint('instrument_white', (.65, .67, .68), .24, wear=.08, grime=.08), black=M.paint('black_anodised', (.02, .022, .026), .34, wear=.15),
            orange=M.paint('orange_paint', (.75, .17, .008), .3, wear=.2), steel=plain('ground_rail', (.6, .62, .65), .13, metallic=1.0),
            clear=plain('polystyrene', (.86, .9, .93), .06, transmission=.92), frost=plain('tip_plastic', (.9, .93, .95), .14, transmission=.94),
            dye=plain('reagent', (.01, .16, .75), .04, transmission=.55), dye2=plain('reagent_well', (.005, .1, .7), .15, emit=(.005, .09, .6), strength=.25), belt=plain('belt', (.012, .012, .013), .6),
            rack=plain('tip_rack', (.02, .17, .3), .35), label=plain('label', (.72, .73, .7), .5), ink=plain('ink', (.02, .02, .025), .5),
            cap=plain('bottle_cap', (.6, .14, .01), .4), glass=plain('bottle_glass', (.75, .85, .82), .03, transmission=.95),
            glow=plain('lamp', (1, 1, 1), .3, emit=(.95, .97, 1), strength=5), green=plain('status', (.02, .5, .1), .3, emit=(.05, 1, .25), strength=3))
        slab('floor', -2, 2, -1.5, 1.5, m['wall'])
        box('bench', (1.2, .8, .04), (0, .05, TABLE - .02), m['bench'], .006)
        box('wall', (3, .05, 1.8), (0, .55, 1.4), m['wall'], 0)
        box('deck', (.46, .28, .03), (-.02, 0, TABLE + .015), m['deck'], .004)
        for x in (-.2, -.06, .02 + .075, .02 - .075):
            box('slot_rail', (.004, .2, .003), (x, 0, DECK + .0015), m['black'], .0008)
        # plate: 96 wells, skirt and labels
        cell = well_cell()
        cell.materials.append(m['clear'])
        for c in range(12):
            for r in range(8):
                link('well', cell).location = (column_x(c), TIPS_Y[r], 0)
        w, d = 12 * PITCH + .012, 8 * PITCH + .01
        for s in (-1, 1):
            box('plate_skirt', (w, .0016, .0138), (PLATE_X, s * d / 2, DECK + .007), m['clear'], .0004)
            box('plate_skirt', (.0016, d, .0138), (PLATE_X + s * w / 2, 0, DECK + .007), m['clear'], .0004)
            box('plate_rim', (w, (d - 8 * PITCH) / 2, .001), (PLATE_X, s * (d + 8 * PITCH) / 4, PLATE_TOP - .0005), m['clear'], 0)
            box('plate_rim', (.006, 8 * PITCH, .001), (PLATE_X + s * (12 * PITCH + .006) / 2, 0, PLATE_TOP - .0005), m['clear'], 0)
            box('locator', (.012, .012, .01), (PLATE_X + s * (w / 2 + .006), -d / 2, DECK + .005), m['black'], .001)
            box('locator', (.012, .012, .01), (PLATE_X + s * (w / 2 + .006), d / 2, DECK + .005), m['black'], .001)
        for c in range(12):
            geo.text(str(c + 1), (column_x(c), d / 2 - .0026, PLATE_TOP + .0002), m['ink'], .0036, (0, 0, 0))
        for r in range(8):
            geo.text('ABCDEFGH'[7 - r], (PLATE_X - w / 2 + .003, TIPS_Y[r], PLATE_TOP + .0002), m['ink'], .0036, (0, 0, 0))
        disc = shared(geo.cyl('liquid', (0, 0, 0), (0, 0, 1), WELL_R * .93, m['dye2'], 32, 0))
        self.liquids = []
        for c in range(12):
            column = []
            for r in range(8):
                o = link('well_liquid', disc)
                o.location = (column_x(c), TIPS_Y[r], PLATE_TOP - WELL_D + .0002)
                column.append(o)
            self.liquids.append(column)
        # reagent trough
        for s in (-1, 1):
            box('trough_wall', (.05, .002, TROUGH_TOP - DECK), (TROUGH_X, s * .045, (TROUGH_TOP + DECK) / 2), m['clear'], .0006)
            box('trough_wall', (.002, .092, TROUGH_TOP - DECK), (TROUGH_X + s * .025, 0, (TROUGH_TOP + DECK) / 2), m['clear'], .0006)
        box('trough_floor', (.05, .092, .002), (TROUGH_X, 0, DECK + .001), m['clear'], .0004)
        box('reagent', (.047, .087, LIQUID - DECK - .002), (TROUGH_X, 0, (LIQUID + DECK + .002) / 2), m['dye'], .002)
        # gantry
        def mine(o, parent=None):
            if parent:
                o.parent = parent
            o['machine'] = True
            if o.type == 'MESH' and any(mod.type == 'BEVEL' and mod.width > .007 for mod in o.modifiers):
                for p in o.data.polygons:
                    p.use_smooth = True
                for mod in o.modifiers:
                    if mod.type == 'BEVEL':
                        mod.segments, mod.harden_normals = 6, True
            return o
        for x in (-.25, .21):
            mine(box('upright', (.035, .06, .27), (x, .15, TABLE + .165), m['white'], .008))
            mine(box('foot', (.06, .11, .03), (x, .14, TABLE + .015), m['black'], .005))
        mine(box('beam', (.5, .045, .085), (-.02, .155, TABLE + .29), m['white'], .01))
        for z in (.268, .312):
            mine(geo.cyl('x_rail', (-.25, .126, TABLE + z), (.21, .126, TABLE + z), .0065, m['steel'], 32, .0006))
        mine(box('belt', (.45, .003, .012), (-.02, .128, TABLE + .29), m['belt'], .0004))
        mine(geo.cyl('pulley', (-.235, .11, TABLE + .29), (-.235, .135, TABLE + .29), .014, m['black'], 32, .002))
        mine(geo.cyl('pulley', (.195, .11, TABLE + .29), (.195, .135, TABLE + .29), .014, m['black'], 32, .002))
        mine(geo.text('KINETIC  LH8', (.13, .1322, TABLE + .292), m['black'], .018, (math.pi / 2, 0, 0)))
        c = self.carriage = geo.empty('carriage', (0, 0, 0))
        mine(box('saddle', (.08, .022, .095), (0, .11, TABLE + .29), m['black'], .005), c)
        mine(box('arm', (.05, .095, .03), (0, .058, TABLE + .29), m['white'], .008), c)
        mine(box('z_guide', (.046, .016, .13), (0, .03, TABLE + .235), m['deck'], .002), c)
        h = self.head = geo.empty('head', (0, 0, 0))
        z0 = TIP_LEN                                                             # heights above the tip ends
        mine(box('manifold', (.022, 8 * PITCH + .008, .016), (0, 0, z0 + .012), m['black'], .003), h)
        mine(box('pipette_body', (.04, 8 * PITCH + .014, .055), (0, 0, z0 + .05), m['white'], .012), h)
        mine(box('pipette_motor', (.034, .045, .04), (0, .002, z0 + .097), m['black'], .01), h)
        mine(box('trim', (.002, .055, .007), (-.0208, 0, z0 + .055), m['orange'], .0006), h)
        mine(box('trim', (.002, .055, .007), (.0208, 0, z0 + .055), m['orange'], .0006), h)
        mine(geo.cyl('led', (0, -.047, z0 + .066), (0, -.0482, z0 + .066), .003, m['green'], 16, .0004), h)
        cone = [(.00042, 0), (.00052, .0), (.00115, .016), (.0026, .036), (.0033, .039), (.0033, TIP_LEN), (.0029, TIP_LEN)]
        tip_me = shared(geo.lathe('tip', (0, 0, 0), Z, cone, m['frost'], 32, cap=False, bevel=0))
        sleeve_me = shared(geo.cyl('nozzle', (0, 0, TIP_LEN - .006), (0, 0, TIP_LEN + .006), .0024, m['steel'], 24, .0003))
        core = shared(geo.lathe('tip_liquid', (0, 0, 0), Z, [(.00036, .0004), (.001, .016), (.0023, .034), (.0001, .0342)], m['dye'], 20, bevel=0))
        self.cores = []
        for y in TIPS_Y:
            for name, me in (('tip', tip_me), ('nozzle', sleeve_me), ('tip_liquid', core)):
                o = mine(link(name, me), h)
                o.location = (0, y, 0)
                if name == 'tip_liquid':
                    self.cores.append(o)
        mine(geo.tube('cable', [(0, .01, z0 + .118), (0, .035, z0 + .17), (.01, .09, z0 + .19), (.02, .12, z0 + .16)], .0045, m['belt'], 12), h)
        # tip rack, bottles and instrument lamp
        box('tip_rack', (.125, .085, .05), (.14, .02, TABLE + .055), m['rack'], .005)
        stub = shared(geo.cyl('stub', (0, 0, 0), (0, 0, .008), .0032, m['frost'], 20, .0003))
        for i in range(12):
            for j in range(8):
                link('rack_tip', stub).location = (.14 + (i - 5.5) * PITCH, .02 + (j - 3.5) * PITCH, TABLE + .08)
        for x, y, h_, liq in ((-.3, .24, .13, True), (-.23, .3, .16, False), (.32, .27, .12, True)):
            geo.lathe('bottle', (x, y, TABLE), Z, [(.034, 0), (.036, .006), (.036, h_ * .7), (.016, h_ * .88), (.016, h_)], m['glass'], 48, cap=False, bevel=.001)
            geo.cyl('bottle_cap', (x, y, TABLE + h_ - .002), (x, y, TABLE + h_ + .022), .02, m['cap'], 40, .002)
            box('bottle_label', (.04, .001, .045), (x, y - .0365, TABLE + h_ * .38), m['label'], 0)
            if liq:
                geo.cyl('bottle_liquid', (x, y, TABLE + .003), (x, y, TABLE + h_ * .45), .0335, m['dye'], 48, .001)
        box('lamp', (.5, .04, .012), (-.02, .11, TABLE + .42), m['glow'], .003)
        area('key', (-.4, -.35, 1.3), 2.6, .3, (0, 0, DECK))
        area('fill', (.45, -.25, 1.15), 1.4, .4, (0, 0, DECK), (.9, .94, 1))
        area('rim', (.15, .35, 1.28), 3.5, .15, (-.02, 0, DECK), (.85, .92, 1))
        area('wash', (0, .05, 1.38), 2.2, .4, (0, .4, 1.1))

    def pose(self, t):
        x, z, full, filled = head(t)
        self.carriage.location = (x, 0, 0)
        self.head.location = (x, 0, z)
        for o in self.cores:
            o.hide_render = o.hide_viewport = full < .03
            o.scale = (.5 + .5 * full, .5 + .5 * full, max(.02, full))
        for c, column in enumerate(self.liquids):
            for o in column:
                o.hide_render = o.hide_viewport = filled[c] < .02
                o.scale = (1, 1, max(.0001, FILL * filled[c]))

    def camera_at(self, s, t):
        s = ease(s)
        x = head(t)[0]
        eye = V((.19, -.33, DECK + .33)).lerp(V((-.13, -.31, DECK + .31)), s)
        look = V((-.035 + .16 * (x + .035), 0, DECK + .055))
        return eye, look, 50

    def shots(self):
        return {'deck': ((.34, -.55, DECK + .34), (-.03, .03, DECK + .06), 45, 11, CYCLE * 1.9),
                'dispense': ((column_x(FIRST + 1) + .06, -.125, PLATE_TOP + .045), (column_x(FIRST + 1), -.012, PLATE_TOP + .012), 70, 9, CYCLE * 1.86),
                'aspirate': ((TROUGH_X - .055, -.17, DECK + .07), (TROUGH_X, -.01, DECK + .03), 65, 9, CYCLE * 2.35),
                'plate': ((PLATE_X + .01, -.13, PLATE_TOP + .15), (PLATE_X, -.004, PLATE_TOP), 60, 14, DURATION - .001)}

    def qa(self):
        """Tip clearance in the wells, height over the plate and trough walls while moving, and volumes."""
        clear, over_plate, over_trough, speed, prev = [], [], [], 0, None
        hz = 480
        for i in range(int(DURATION * hz)):
            t = i / hz
            x, z, full, filled = head(t)
            if prev:
                speed = max(speed, abs(x - prev) * hz)
            prev = x
            if abs(x - PLATE_X) < 6 * PITCH:
                if z < PLATE_TOP:
                    d = min(abs(x - column_x(c)) for c in range(12))
                    r = .00052 + (.00115 - .00052) * min(1, (PLATE_TOP - z) / .016)
                    clear.append(WELL_R - d - r)
                over_plate.append(z - PLATE_TOP) if min(abs(x - column_x(c)) for c in range(12)) > .0002 else None
            if .02 < abs(x - TROUGH_X) < .03:
                over_trough.append(z - TROUGH_TOP)
        depth_trough = LIQUID - min(head((n + .35) * CYCLE)[1] for n in range(COLUMNS))
        volume = math.pi * (WELL_R * .93)**2 * FILL * 1e9
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye, look, lens = self.camera_at(f / (DURATION * 24 - 1), t)
            x, z, *_ = head(t)
            name = self.first_hit(eye, V((x, TIPS_Y[0], max(z + .006, DECK + .018))), through=('tip', 'tip_liquid', 'nozzle', 'well', 'well_liquid', 'plate_skirt', 'plate_rim', 'trough_wall', 'reagent', 'Text'), stop_short=.006)
            if name:
                hidden.append((f, name))
        return dict(seconds=round(DURATION, 2), columns_filled=COLUMNS, wells_filled=COLUMNS * 8, well_pitch_mm=PITCH * 1000, well_volume_ul=round(volume),
                    min_tip_to_well_wall_mm=round(min(clear) * 1000, 2), min_height_over_plate_while_off_column_mm=round(min(over_plate) * 1000, 1),
                    min_height_over_trough_wall_mm=round(min(over_trough) * 1000, 1), tip_depth_in_reagent_mm=round(depth_trough * 1000, 1),
                    peak_x_speed_m_s=round(speed, 2), camera_frames_tips_hidden=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    method='scripted axes and analytic clearances; liquid handling accuracy, surface tension, droplets and tip wetting not modelled')


if __name__ == '__main__':
    run(Lab, 'pipettor', DURATION)
