"""Our own 6-axis welding arm, modelled at zero pose in world metres and parented to its joints."""
import math
import bpy
import numpy as np
from mathutils import Vector as V
import geo, kinematics as K, materials as M

AXIS = {'x': V((1, 0, 0)), 'y': V((0, 1, 0)), 'z': V((0, 0, 1))}
Z0 = [V(p) for _, p in K.frames(np.zeros(6))]          # joint origins at zero pose
X, Y, Z = AXIS['x'], AXIS['y'], AXIS['z']


class Robot:
    def __init__(self, at=(0, 0, 0), name='arm', detail=True):
        self.orange = M.paint('robot_orange', (.55, .135, .012), .34)
        self.dark = M.paint('robot_graphite', (.028, .030, .033), .42, wear=.6)
        self.steel = M.metal('bright_steel', (.52, .51, .49), .3)
        self.black = M.metal('black_oxide', (.045, .043, .04), .38, grime=.3)
        self.rubber = M.plain('conduit', (.011, .011, .012), .46)
        self.copper = M.metal('copper_nozzle', (.72, .38, .2), .34, grime=.9)
        self.brass = M.metal('brass_tip', (.68, .5, .22), .3)
        self.white = M.plain('label_white', (.75, .74, .7), .5)
        self.yellow = M.plain('label_yellow', (.85, .55, .02), .45)
        self.detail = detail
        self.parts = []
        before = set(bpy.data.objects)
        self.root = geo.empty(name, (0, 0, 0))
        self.joints = []
        parent = self.root
        for k in range(6):
            parent = geo.empty(f'{name}_J{k + 1}', Z0[k + 1], parent)
            parent.rotation_mode = 'XYZ'
            self.joints.append(parent)
        self.hoses = []
        self._build()
        self.parts = [o for o in bpy.data.objects if o not in before and o.type != 'EMPTY']
        self.root.location = at
        self.set_pose(np.zeros(6))

    def _on(self, k, *objects):
        for o in objects:
            if o is None:
                continue
            o['link'] = k
            geo.keep(o, self.root if k == 0 else self.joints[k - 1])

    def _bolts(self, k, at, axis, r, n, size=.0065, phase=0.0):
        if not self.detail:
            return
        before = set(bpy.data.objects)
        geo.bolt_circle(at, axis, r, n, self.black, size, phase=phase)
        self._on(k, *[o for o in bpy.data.objects if o not in before])

    def _drum(self, k, c, axis, r, half, mat=None, n=10):
        """Joint housing: stepped drum with a recessed, bolted cover on each face."""
        c, a = V(c), V(axis).normalized()
        self._on(k, geo.lathe('drum', c, a, [(r * .93, -half), (r, -half + .012), (r, half - .012), (r * .93, half)], mat or self.orange, 72, bevel=.004))
        for s in (-1, 1):
            f = c + a * (s * half)
            self._on(k, geo.lathe('seam', f, a * s, [(r * .88, -.002), (r * .88, .002)], self.black, 72),
                     geo.lathe('cover', f, a * s, [(r * .84, .002), (r * .84, .012), (r * .78, .017), (r * .3, .017), (r * .27, .024), (.004, .024)], self.dark, 72, bevel=.0015))
            self._bolts(k, f + a * s * .017, a * s, r * .64, n)

    def _motor(self, k, at, axis, r, length):
        """Servo motor: finned barrel, end cap, connector and gland."""
        a = V(axis).normalized()
        prof = [(r * 1.12, 0), (r * 1.12, .018), (r * .96, .02)]
        h = .028
        while h < length - .05:
            prof += [(r * .96, h), (r * .88, h + .003), (r * .88, h + .008), (r * .96, h + .011)]
            h += .014
        prof += [(r * .96, length - .045), (r, length - .042), (r, length - .004), (r * .9, length)]
        self._on(k, geo.lathe('motor', at, a, prof, self.black, 48, bevel=.0012))
        end = V(at) + a * length
        self._bolts(k, end, a, r * .68, 4, .005, math.pi / 4)
        side = a.orthogonal().normalized()
        plug = end - a * .025 + side * r
        self._on(k, geo.lathe('plug', plug, side, [(.017, 0), (.017, .02), (.021, .022), (.021, .034), (.012, .038)], self.steel, 24, bevel=.001))
        return plug + side * .036

    def _loft(self, k, sections, mat=None, name='casting', bevel=.006):
        self._on(k, geo.loft(name, sections, mat or self.orange, bevel=bevel, angle=50))

    def _build(self):
        s, d = self.steel, self.dark
        # Plinth and base.
        self._on(0, geo.box('plinth', (.52, .52, .27), (0, 0, .135), d, .012), geo.box('plate', (.40, .40, .03), (0, 0, .285), s, .004))
        for x in (-.16, .16):
            for y in (-.16, .16):
                if self.detail:
                    self._on(0, geo.bolt((x, y, .30), Z, self.black, .016))
        self._on(0, geo.lathe('base', (0, 0, .30), Z, [(.19, 0), (.19, .02), (.165, .03), (.158, .11), (.165, .115), (.165, .13)], self.orange, 80, bevel=.004))
        self._bolts(0, (0, 0, .33), Z, .177, 12, .008)
        self._on(0, geo.box('junction', (.07, .17, .09), (-.19, 0, .36), d, .006))
        for y in (-.05, 0, .05):
            self._on(0, geo.lathe('gland', (-.225, y, .355), -X, [(.019, 0), (.019, .014), (.014, .016), (.012, .03)], s, 24, bevel=.001))
        # J1 turret and shoulder.
        o, p2 = Z0[1], Z0[2]
        self._on(1, geo.lathe('turret_seam', o, Z, [(.15, .131), (.15, .136)], self.black, 80),
                 geo.lathe('turret', o, Z, [(.165, .136), (.165, .175), (.15, .19)], self.orange, 80, bevel=.004))
        self._bolts(1, o + Z * .19, Z, .128, 14, .007)
        self._loft(1, [(o + Z * .18, X, Y, .135, .12, 2.6), (o + V((.04, -.01, .27)), X, Y, .11, .105, 3.2),
                       (V((p2.x - .02, -.01, p2.z - .09)), X, Y, .10, .10, 3.4), (V((p2.x, -.01, p2.z)), X, Y, .112, .098, 2.6),
                       (V((p2.x, -.01, p2.z + .07)), X, Y, .075, .07, 2.4)])
        self._drum(1, p2 + Y * .01, Y, .118, .10)
        self._motor(1, p2 + Y * -.09, -Y, .072, .17)
        self._motor(1, o + V((-.095, .02, .19)), Z, .062, .22)
        # J2 lower arm, beside the shoulder.
        p3 = Z0[3]
        side = .155
        up = lambda z, w, t, n=3.6: (V((p2.x, side, z)), X, Y, w, t, n)
        self._loft(2, [up(p2.z - .105, .07, .036, 2.4), up(p2.z, .112, .044, 2.6), up(p2.z + .14, .078, .040), up(p2.z + .36, .060, .038),
                       up(p3.z - .06, .072, .042, 3.0), up(p3.z + .04, .086, .042, 2.5), up(p3.z + .092, .045, .03, 2.2)])
        for z in (p2.z, p3.z):
            self._drum(2, V((p2.x, side + .012, z)), Y, .097 if z == p2.z else .082, .045)
        self._on(2, geo.box('rib', (.05, .008, .32), (p2.x, side + .043, p2.z + .30), self.orange, .003))
        for z in (.17, .46):
            if self.detail:
                for x in (-.018, .018):
                    self._on(2, geo.bolt((p2.x + x, side + .047, p2.z + z), Y, self.black, .005))
        if self.detail:
            self._on(2, geo.text('KINETIC', (p2.x, side + .048, p2.z + .31), self.white, .052, (math.pi / 2, -math.pi / 2, math.pi)))
        # J3 elbow and the rear of the forearm.
        p4 = Z0[4]
        self._drum(3, p3 + Y * .012, Y, .092, .092)
        self._loft(3, [(V((p3.x - .02, -.005, p3.z + .02)), X, Y, .095, .082, 3.0), (V((p3.x - .03, -.005, p3.z + .11)), X, Y, .12, .085, 4),
                       (V((p3.x - .03, -.005, p4.z)), X, Y, .125, .086, 4), (V((p3.x - .02, -.005, p4.z + .075)), X, Y, .095, .07, 3)])
        self._motor(3, p3 + Y * -.08, -Y, .064, .15)
        self._motor(3, V((p3.x - .14, -.03, p4.z)), -X, .056, .16)
        self._on(3, geo.box('cover_plate', (.15, .008, .11), (p3.x - .035, -.094, p4.z - .005), d, .002))
        if self.detail:
            for x in (-.062, .062):
                for z in (-.042, .042):
                    self._on(3, geo.bolt((p3.x - .035 + x, -.098, p4.z - .005 + z), -Y, self.black, .005))
            self._on(3, geo.text('KX6 / 1440', (p3.x - .035, -.0995, p4.z + .012), self.white, .025),
                     geo.text('6 kg   IP54', (p3.x - .035, -.0995, p4.z - .022), self.white, .012))
        # Wire feeder carried behind the elbow.
        f = V((p3.x - .06, 0, p4.z + .165))
        self._on(3, geo.box('feeder_bracket', (.10, .09, .03), f - Z * .08, s, .003),
                 geo.box('feeder', (.24, .15, .13), f, d, .02), geo.box('feeder_lid', (.17, .008, .09), f - Y * .078, self.orange, .003),
                 geo.lathe('inlet', f - X * .12, -X, [(.026, 0), (.026, .018), (.02, .022), (.016, .04)], self.brass, 28, bevel=.001),
                 geo.lathe('outlet', f + X * .12, X, [(.028, 0), (.028, .016), (.022, .02), (.019, .036)], self.black, 28, bevel=.001),
                 geo.cyl('dial', f - Y * .08 + X * .06, f - Y * .095 + X * .06, .016, self.black, 24))
        # J4 forearm.
        p5 = Z0[5]
        fa = lambda x, ry, rz, n=2.5: (V((x, 0, p4.z)), Y, Z, ry, rz, n)
        self._on(4, geo.lathe('j4_seam', (p4.x + .092, 0, p4.z), X, [(.07, 0), (.07, .005)], self.black, 64))
        self._drum_x(4, p4.x + .097, p4.z, .079, .045)
        self._loft(4, [fa(p4.x + .14, .072, .072), fa(p4.x + .24, .064, .066, 3), fa(p4.x + .45, .05, .055, 3), fa(p5.x - .085, .047, .05, 2.6)])
        for s_ in (-1, 1):
            self._loft(4, [(V((x, s_ * .056, p4.z)), Y, Z, t, h, 2.8) for x, t, h in
                           ((p5.x - .11, .016, .048), (p5.x - .04, .018, .05), (p5.x + .015, .018, .048), (p5.x + .045, .012, .026))], name='yoke', bevel=.003)
            self._on(4, geo.lathe('yoke_cap', (p5.x, s_ * .074, p4.z), Y * s_, [(.04, 0), (.04, .008), (.034, .012), (.012, .012), (.01, .017)], d, 48, bevel=.001))
            self._bolts(4, V((p5.x, s_ * .086, p4.z)), Y * s_, .025, 6, .0045)
        # J5 wrist and J6 flange.
        p6 = Z0[6]
        self._on(5, geo.cyl('knuckle', (p5.x, -.036, p5.z), (p5.x, .036, p5.z), .045, self.orange, 48, .004),
                 geo.lathe('wrist', (p5.x, 0, p5.z), X, [(.043, 0), (.043, .055), (.047, .06), (.047, .092), (.043, .096)], self.orange, 56, bevel=.002))
        self._on(6, geo.lathe('flange', p6, X, [(.044, -.003), (.05, 0), (.05, .02), (.046, .023)], s, 64, bevel=.0015))
        self._bolts(6, p6 + X * .023, X, .036, 8, .0048)
        self._torch()
        self._cables()

    def _drum_x(self, k, x, z, r, half):
        self._on(k, geo.lathe('roll', (x, 0, z), X, [(r * .93, -half), (r, -half + .01), (r, half - .01), (r * .9, half)], self.orange, 72, bevel=.003))
        self._bolts(k, V((x + half, 0, z)), X, r * .8, 12, .005)

    def _torch(self):
        p, s, black = Z0[6], self.steel, self.black
        a = p + X * .023
        self._on(6, geo.lathe('clutch', a, X, [(.036, 0), (.036, .03), (.031, .032), (.031, .038), (.034, .04), (.034, .062), (.026, .068)], black, 56, bevel=.0015),
                 geo.lathe('clutch_ring', a + X * .033, X, [(.033, 0), (.033, .005)], self.orange, 56),
                 geo.lathe('torch_body', p + X * .09, X, [(.019, 0), (.022, .008), (.022, .085), (.018, .095), (.018, .16)], self.rubber, 40, bevel=.0015))
        for x in (.105, .165):
            self._on(6, geo.lathe('band', p + X * x, X, [(.0235, 0), (.0235, .012)], s, 40, bevel=.001))
        bend = p + X * K.STRAIGHT
        d = V((math.cos(K.NECK), 0, -math.sin(K.NECK)))
        neck = [bend - X * .002, bend + X * .006 + V((0, 0, -.001)), bend + d * .016, bend + d * .04]
        self._on(6, geo.tube('neck', neck, .0135, black, 24))
        tip = bend + d * K.REACH
        self._on(6, geo.lathe('neck_nut', bend + d * .04, d, [(.015, 0), (.019, .004), (.019, .018), (.015, .022)], s, 10, bevel=.001),
                 geo.lathe('insulator', bend + d * .062, d, [(.0165, 0), (.0165, .008)], self.rubber, 32))
        nozzle = geo.lathe('nozzle', bend + d * .07, d, [(.0165, 0), (.0165, .022), (.0115, .044), (.0095, .045), (.0095, .02)], self.copper, 48, cap=False, bevel=.0006)
        tipo = geo.lathe('contact_tip', bend + d * .075, d, [(.0045, 0), (.0045, .036), (.0025, .043)], self.brass, 20)
        wire = geo.cyl('wire', bend + d * .11, tip, .0006, self.steel, 8, 0)
        wire['wire'] = True
        self._on(6, nozzle, tipo, wire)

    def _cables(self):
        p3, p4, p2, p6 = Z0[3], Z0[4], Z0[2], Z0[6]
        f = V((p3.x - .06, 0, p4.z + .165))
        self._on(3, geo.box('clip', (.035, .05, .018), (f.x + .2, -.1, f.z + .06), self.steel, .002))
        # Where the conduit meets the torch is chosen in the welding pose, on the side of the forearm facing away from it.
        ref = K.frames(K.solve(K.A, K.REST.copy()))
        R4, (R6, o6) = ref[4][0], ref[6]
        side, up, ahead = R4 @ [0, -1, 0], R4 @ [0, 0, 1], R6[:, 0]
        away = side - ahead * np.dot(side, ahead)
        away /= np.linalg.norm(away)

        def on_torch(world):
            return p6 + V(R6.T @ (world - o6))
        loop = on_torch(o6 + ahead * .05 + side * .15 + up * .10)
        entry = on_torch(o6 + ahead * .13 + away * .024)
        # (link, point) anchors; a list entry of two anchors is their midpoint plus a lift.
        self.hose_defs = [
            ('conduit', .019, .011, .0022, self.rubber, [(3, f + V((.155, 0, 0))), (3, f + V((.22, -.07, .055))),
                                                        ((3, V((p4.x + .36, -.19, p4.z + .20))), (6, loop), .05),
                                                        (6, loop), (6, entry)]),
            ('supply', .017, .010, .002, self.rubber, [(3, f - V((.155, 0, 0))), (3, f + V((-.27, .02, .10))), (3, f + V((-.30, .06, .38))),
                                                       (0, V((-.55, .36, 2.35))), (0, V((-.95, .62, 2.05))), (0, V((-1.05, .70, 1.06)))]),
            ('motor_a', .009, 0, 0, self.rubber, [(0, V((-.24, .05, .355))), (0, V((-.31, .07, .42))), (1, V((-.17, .09, .56))), (1, V((-.04, .135, .70))),
                                                  (2, V((p2.x - .095, .15, p2.z + .06))), (2, V((p2.x - .08, .19, p2.z + .36))), (2, V((p2.x - .09, .17, p3.z - .04))),
                                                  (3, V((p3.x - .15, .09, p3.z + .06))), (3, V((p3.x - .17, .02, p4.z - .02)))]),
            ('motor_b', .007, 0, 0, self.rubber, [(0, V((-.24, -.05, .355))), (0, V((-.31, -.09, .43))), (1, V((-.15, -.13, .54))), (1, V((p2.x - .16, -.17, p2.z - .06))),
                                                  (1, V((p2.x - .03, -.285, p2.z)))]),
        ]
        for name, r, pitch, depth, mat, anchors in self.hose_defs:
            o = geo.obj(name, _empty_bm(), mat, True)
            o['hose'] = True
            self.hoses.append((o, r, pitch, depth, anchors))

    def set_pose(self, q):
        for k, j in enumerate(self.joints):
            e = [0, 0, 0]
            e['xyz'.index(K.AXES[k])] = float(q[k])
            j.rotation_euler = e
        frames = K.frames(q)
        shift = V(self.root.location)

        def world(a):
            if len(a) == 3:
                return (world(a[0]) + world(a[1])) / 2 + Z * a[2]
            k, point = a
            R, p = frames[k]
            return V(p + R @ np.array(point - Z0[k])) + shift

        for o, r, pitch, depth, anchors in self.hoses:
            pts = geo.spline([world(a) for a in anchors], pitch / 5 if pitch else .02)
            loops = geo.tube_loops(pts, r, 12, pitch, depth)
            n = 12
            verts = [p for loop in loops for p in loop]
            faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
                     for i in range(len(loops) - 1) for k in range(n)]
            o.data.clear_geometry()
            o.data.from_pydata(verts, [], faces)
            o.data.update()
        bpy.context.view_layer.update()


def _empty_bm():
    import bmesh
    return bmesh.new()
