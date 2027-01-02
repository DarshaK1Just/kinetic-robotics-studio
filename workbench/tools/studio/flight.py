"""Three inspection flights with the six-rotor drone of drone.py: a bridge pier's bearings, a power line
insulator string and a rooftop solar array. Metres, z up. No aerodynamics are simulated; distances are assumed rules.
  blender -b -P workbench/tools/studio/flight.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]
with SCENE=bridge|powerline|roof in the environment."""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402
import drone as D  # noqa: E402
from stage import X, Y, Z, Stage, area, box, ease, link, run, slab  # noqa: E402

REACH = D.ARM_R + D.ROTOR_R                                                 # rotor tips from the drone centre
SECONDS = 6.0


def drone_materials():
    plain = M.plain
    return dict(shell=M.paint('drone_shell', (.045, .048, .055), .3, wear=.4), dark=M.paint('graphite', (.028, .03, .034), .45),
                orange=M.paint('orange_paint', (.75, .17, .008), .34), white=M.paint('white_paint', (.7, .71, .7), .34),
                carbon=plain('carbon', (.012, .013, .015), .34), alu=M.metal('aluminium', (.55, .56, .57), .34),
                steel=M.metal('stainless', (.5, .51, .5), .3), copper=M.metal('winding', (.6, .22, .07), .35),
                glass=plain('coated_lens', (.015, .02, .045), .03), blur=plain('prop_blur', (.05, .055, .06), .4, alpha=.13),
                led_red=plain('led_red', (.3, .01, .01), .3, emit=(1, .03, .02), strength=6),
                led_green=plain('led_green', (.01, .3, .05), .3, emit=(.03, 1, .2), strength=6))


def strut(name, a, b, r, mat, seg=6):
    return geo.cyl(name, a, b, r, mat, seg, 0)


def streaks(mat, colours):
    """Run-off down a wall: noise stretched vertically in world space, mixed over the material's own colour."""
    N, L = mat.node_tree.nodes, mat.node_tree.links
    base = N['Principled BSDF'].inputs['Base Color']
    colour = base.links[0].from_socket
    geom = N.new('ShaderNodeNewGeometry')
    for i, tone in enumerate(colours):
        scale = N.new('ShaderNodeVectorMath')
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = (3.2 + 2 * i, 3.2 + 2 * i, .28 + .1 * i)
        L.new(geom.outputs['Position'], scale.inputs[0])
        n = N.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value, n.inputs['Roughness'].default_value = 1.0 + .3 * i, 9, .65
        L.new(scale.outputs[0], n.inputs['Vector'])
        colour = M._mix(N, L, colour, tone, M._ramp(N, L, n.outputs['Fac'], .52, .7, 0, .85))
    L.new(colour, base)


def ground_patches(mat):
    """Large irregular darker and greener patches so open ground does not read as one flat colour."""
    N, L = mat.node_tree.nodes, mat.node_tree.links
    base = N['Principled BSDF'].inputs['Base Color']
    colour = base.links[0].from_socket
    geom = N.new('ShaderNodeNewGeometry')
    for scale, tone, lo, hi in ((.035, (.07, .055, .03), .46, .62), (.17, (.045, .05, .022), .52, .64)):
        pos = N.new('ShaderNodeVectorMath')
        pos.operation = 'SCALE'
        pos.inputs['Scale'].default_value = scale
        L.new(geom.outputs['Position'], pos.inputs[0])
        n = N.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1.0, 11
        L.new(pos.outputs[0], n.inputs['Vector'])
        colour = M._mix(N, L, colour, tone, M._ramp(N, L, n.outputs['Fac'], lo, hi, 0, .75))
    L.new(colour, base)


class Flight(Stage):
    SKY, TURN, SUN = 'meadow_2', 0.0, 2.0
    FILM_LENS = 35

    def __init__(self):
        super().__init__()
        self.cam.data.clip_start, self.cam.data.clip_end = .05, 6000
        world = self.s.world
        N, L = world.node_tree.nodes, world.node_tree.links
        env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
        env.image = bpy.data.images.load(f'{M.LIB}/{self.SKY}/env.hdr')
        mapping.inputs['Rotation'].default_value = (0, 0, math.radians(self.TURN))
        L.new(tc.outputs['Generated'], mapping.inputs[0])
        L.new(mapping.outputs[0], env.inputs[0])
        L.new(env.outputs[0], N['Background'].inputs[0])
        N['Background'].inputs[1].default_value = self.WORLD[1]
        self.tree = None

    def build(self):
        self.scenery()
        before = set(bpy.context.scene.collection.objects)
        self.drone = D.Drone(drone_materials())
        self.own = {o.name.split('.')[0] for o in set(bpy.context.scene.collection.objects) - before}
        data = bpy.data.lights.new('sun', 'SUN')
        data.energy, data.angle, data.color = self.SUN, math.radians(.6), (1, .93, .82)
        link('sun', data).rotation_euler = tuple(math.radians(a) for a in self.SUN_ANGLE)

    # each scene gives path(t) -> (drone centre, inspected point, horizontal direction the drone faces)
    def state(self, t):
        p, aim, face = self.path(t)
        p = p + V((.025 * math.sin(t * 2.1) + .01 * math.sin(t * 5.3), .02 * math.sin(t * 1.4 + 1), .018 * math.sin(t * 2.6 + 2)))
        heading = math.atan2(face.y, face.x) - math.pi / 2
        body = Matrix.Translation(p) @ Matrix.Rotation(heading, 4, 'Z') @ Matrix.Rotation(math.radians(-2.5 + 1.2 * math.sin(t * 1.4)), 4, 'X') \
            @ Matrix.Rotation(math.radians(1.6 * math.sin(t * 1.9)), 4, 'Y')
        d = body.to_quaternion().inverted() @ (aim - body @ D.MOUNT).normalized()
        return body, aim, (math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), math.degrees(math.atan2(-d.x, d.y)))

    def pose(self, t):
        body, _, (pitch, yaw) = self.state(t)
        self.drone.root.matrix_world = body
        self.drone.yaw.rotation_euler = (0, 0, math.radians(yaw))
        self.drone.pitch.rotation_euler = (math.radians(pitch), 0, 0)
        for i, hub in enumerate(self.drone.rotors):
            hub.rotation_euler = (0, 0, (-1)**i * t * 437 + i)

    def camera_at(self, s, t):
        p, aim, _ = self.path(t)
        s = ease(s)
        eye = p + V(self.FILM_FROM).lerp(V(self.FILM_TO), s)
        return eye, p.lerp(aim, self.LOOK), self.FILM_LENS

    def structure(self):
        """One search tree over everything that is not the drone, ground or water."""
        verts, faces = [], []
        deps = bpy.context.evaluated_depsgraph_get()
        for o in self.s.objects:
            name = o.name.split('.')[0]
            if o.type != 'MESH' or name in self.own or name in ('ground', 'water', 'bank'):
                continue
            ob = o.evaluated_get(deps)
            me = ob.to_mesh()
            n = len(verts)
            verts += [o.matrix_world @ v.co for v in me.vertices]
            faces += [[n + i for i in p.vertices] for p in me.polygons]
            ob.to_mesh_clear()
        return BVHTree.FromPolygons(verts, faces)

    def qa(self):
        """Rotor clearance, gimbal range, line of sight from both cameras, pixel size and drone size in frame."""
        self.at(0)
        tree = self.structure()
        gap, pitches, yaws, dist, speed, prev = [], [], [], [], 0, None
        for k in range(int(SECONDS * 60) + 1):
            t = k / 60
            body, aim, (pitch, yaw) = self.state(t)
            p = body.translation
            gap.append(tree.find_nearest(p)[3] - REACH)
            pitches.append(pitch)
            yaws.append(yaw)
            dist.append((aim - body @ D.MOUNT).length)
            if prev:
                speed = max(speed, (p - prev).length * 60)
            prev = p.copy()
        blocked, hidden, share = [], [], []
        frames = int(SECONDS * 24)
        for f in range(frames):
            t = f / 24
            self.at(t)
            body, aim, _ = self.state(t)
            mount = body @ D.MOUNT
            name = self.first_hit(mount + (aim - mount).normalized() * .16, aim, through=self.own, stop_short=.18)
            if name:
                blocked.append((f, name))
            eye, look, lens = self.camera_at(f / (frames - 1), t)
            name = self.first_hit(eye, body.translation + Z * .03, through=self.own, stop_short=.3)
            if name:
                hidden.append((f, name))
            share.append(2 * REACH / ((body.translation - eye).length * 36 / lens))
        return dict(seconds=SECONDS, min_rotor_clearance_m=round(min(gap), 2), required_clearance_m=self.CLEAR,
                    peak_speed_m_s=round(speed, 2), gimbal_pitch_deg=[round(min(pitches)), round(max(pitches))],
                    gimbal_yaw_deg=[round(min(yaws)), round(max(yaws))], gimbal_limits=D.GIMBAL,
                    distance_to_target_m=[round(min(dist), 2), round(max(dist), 2)],
                    mm_per_pixel=round(max(dist) * 1000 * D.SENSOR_MM / (D.SENSOR_PX * D.LENS_MM), 3),
                    inspection_view_blocked_frames=len(blocked), blocked_by=sorted({n for _, n in blocked}),
                    film_camera_drone_hidden_frames=len(hidden), hidden_by=sorted({n for _, n in hidden}),
                    min_drone_width_share_of_frame=round(min(share), 2),
                    method='scripted flight; no wind, aerodynamics, positioning error, obstacle sensing or defect detection')


class Bridge(Flight):
    """Bearings on the downstream girder, seen from outside the deck edge."""
    SKY, TURN, SUN, SUN_ANGLE = 'meadow_2', 150.0, 2.6, (52, 10, -25)
    WORLD = ((0, 0, 0, 1), 1.0)
    EXPOSURE, CLEAR = .1, .7
    FILM_FROM, FILM_TO, LOOK = (-2.7, -2.6, .25), (1.4, -3.4, -.15), .42

    def scenery(self):
        R = random.Random(4)
        concrete = M.paint('bridge_concrete', (.33, .31, .27), .82, wear=0, grime=1, coat=0)
        girder = M.paint('girder_steel', (.07, .12, .11), .42, wear=1, grime=1)
        steel = M.metal('bearing_steel', (.28, .2, .15), .55, grime=1)
        rubber = M.plain('elastomer', (.012, .012, .012), .75)
        road = M.plain('asphalt', (.025, .026, .028), .85)
        line = M.plain('road_line', (.6, .6, .55), .6)
        girders = (-4.5, -1.5, 1.5, 4.5)
        for x in (-24, 0, 24):
            box('pier_cap', (1.8, 11, 1.1), (x, 0, 6.45), concrete, .06)
            for y in (-3.2, 3.2):
                geo.cyl('pier_column', (x, y, -.5), (x, y, 5.9), .65, concrete, 48, .03)
            for y in girders:
                box('plinth', (.62, .62, .07), (x, y, 7.035), concrete, .01)
                box('masonry_plate', (.5, .5, .025), (x, y, 7.0825), steel, .004)
                for k in range(4):
                    box('elastomer', (.4, .42, .022), (x, y, 7.106 + k * .03), rubber, .006)
                    box('shim', (.41, .43, .008), (x, y, 7.121 + k * .03), steel, .001)
                box('sole_plate', (.52, .46, .035), (x, y, 7.2325), steel, .004)
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        geo.cyl('anchor_bolt', (x + sx * .21, y + sy * .22, 7.09), (x + sx * .21, y + sy * .22, 7.15), .018, steel, 8, .002)
        for y in girders:
            box('bottom_flange', (60, .46, .045), (0, y, 7.2725), girder, .006)
            box('web', (60, .022, 1.35), (0, y, 7.97), girder, .002)
            box('top_flange', (60, .4, .04), (0, y, 8.665), girder, .004)
            for i in range(-29, 30, 3):
                for s in (-1, 1):
                    box('stiffener', (.018, .17, 1.35), (i + .05, y + s * .095, 7.97), girder, .002)
            for i in range(-36, 37):
                for s in (-1, 1):
                    at = V((i * .085, y + s * .0135, 7.34))
                    geo.cyl('rivet', at, at + Y * s * .01, .011, girder, 8, .002)
        for x in range(-28, 29, 6):
            for a, b in zip(girders, girders[1:]):
                strut('cross_brace', (x, a, 7.4), (x, b, 8.5), .035, girder, 8)
                strut('cross_brace', (x, a, 8.5), (x, b, 7.4), .035, girder, 8)
        box('deck', (60, 11.2, .3), (0, 0, 8.835), concrete, .03)
        box('surface', (60, 9.6, .02), (0, 0, 8.995), road, 0)
        for i in range(-29, 30, 3):
            box('lane_line', (1.4, .12, .004), (i, 0, 9.007), line, 0)
        for s in (-1, 1):
            box('parapet', (60, .22, .55), (0, s * 5.45, 9.26), concrete, .03)
            geo.cyl('handrail', (-30, s * 5.45, 9.92), (30, s * 5.45, 9.92), .04, steel, 12, 0)
            for i in range(-30, 31, 2):
                geo.cyl('rail_post', (i, s * 5.45, 9.5), (i, s * 5.45, 9.92), .025, steel, 8, 0)
        # traffic
        for x, y, colour, tall in ((-9, -2.4, (.35, .02, .015), 2.4), (4, 2.4, (.02, .08, .2), .75), (13, -2.3, (.5, .5, .5), .75)):
            paint = M.paint(f'vehicle_{x}', colour, .25, wear=.1)
            long = 5.6 if tall > 2 else 3.6
            box('truck_body', (long, 2.0, tall), (x, y, 9.5 + tall / 2), paint, .12)
            box('cab', (1.5, 2.0, 1.4 if tall > 2 else .55), (x + long / 2 - (.0 if tall > 2 else 1.6) + (.8 if tall > 2 else 0), y, 10.2 if tall > 2 else 10.5), paint, .2)
            for dx in (-long * .35, long * .35):
                for dy in (-1.0, 1.0):
                    geo.cyl('tyre', (x + dx, y + dy - .14, 9.44), (x + dx, y + dy + .14, 9.44), .43, rubber, 24, .04)
        streaks(concrete, ((.14, .05, .014), (.05, .043, .03)))
        slab('water', -400, 400, -400, 400, M.plain('river', (.018, .035, .028), .12), 0)
        bump = bpy.data.materials['river'] if 'river' in bpy.data.materials else bpy.context.scene.objects['water'].data.materials[0]
        N, L = bump.node_tree.nodes, bump.node_tree.links
        b = N.new('ShaderNodeBump')
        b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .35, .25
        pos = N.new('ShaderNodeNewGeometry')
        wave = N.new('ShaderNodeTexNoise')
        wave.inputs['Scale'].default_value, wave.inputs['Detail'].default_value = .6, 5
        L.new(pos.outputs['Position'], wave.inputs['Vector'])
        L.new(wave.outputs['Fac'], b.inputs['Height'])
        L.new(b.outputs[0], N['Principled BSDF'].inputs['Normal'])
        bank = M.scanned('brown_mud_02', 3, value=.9)
        for x0, x1 in ((-90, -34), (34, 90)):
            box('bank', (x1 - x0, 300, 2.4), ((x0 + x1) / 2, 0, .2), bank, .8)
        area('bounce', (-1.5, -8.5, 4.5), 90, 4, (0, -3, 7.5), (.92, .96, 1))

    def path(self, t):
        u = ease(t / SECONDS)
        p = V((-1.9 + 3.0 * u, -7.15, 7.62 - .1 * u))
        aim = V((-.12 + .24 * u, -4.73, 7.16))
        face = (aim - p)
        face.z = 0
        return p, aim, face.normalized()


class Powerline(Flight):
    """One suspension insulator string at a lattice tower."""
    SKY, TURN, SUN, SUN_ANGLE = 'goegap', 40.0, 2.4, (48, -20, 35)
    WORLD = ((0, 0, 0, 1), .95)
    EXPOSURE, CLEAR = -.15, 2.0
    FILM_FROM, FILM_TO, LOOK = (2.9, -2.9, -.7), (-.6, -3.9, -1.25), .35
    ARMS = ((20.0, 5.0), (23.4, 4.2), (26.8, 3.4))
    STRING, SPAN, SAG = 1.75, 110.0, 3.6

    def scenery(self):
        R = random.Random(9)
        zinc = M.metal('galvanised', (.42, .44, .45), .52, brushed=0, grime=1)
        porcelain = M.paint('insulator_glaze', (.09, .035, .018), .12, wear=.15, grime=.7, coat=.6)
        alu = M.metal('conductor_alu', (.38, .39, .4), .42, grime=.8)
        concrete = M.paint('footing', (.35, .33, .29), .85, wear=0, coat=0)
        soil = M.scanned('gravelly_sand', 7, tint=(.62, .55, .42), bump=1.0)
        ground_patches(soil)
        box('ground', (3000, 3000, .1), (0, 0, -.05), soil, 0)
        track = M.scanned('sandy_gravel_02', 3, value=1.25)
        for y in (-1.0, 1.0):
            box('ground', (700, .75, .012), (0, -15 + y, .006), track, 0)

        def tower(x0, full):
            def corner(z, sx, sy):
                k = min(1.0, z / 19.0)
                half = 3.0 - 2.25 * k
                return V((x0 + sx * half, sy * half, z))
            levels = [0, 3.4, 6.6, 9.4, 12.0, 14.3, 16.4, 18.2, 20.0, 21.7, 23.4, 25.1, 26.8, 28.4]
            r = 1.0 if full else 2.2
            for a, b in zip(levels, levels[1:]):
                for sx, sy in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                    strut('leg', corner(a, sx, sy), corner(b, sx, sy), .055 * r, zinc)
                ring = ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))
                for (ax, ay), (bx, by) in zip(ring, ring[1:]):
                    strut('brace', corner(a, ax, ay), corner(b, bx, by), .022 * r, zinc)
                    strut('brace', corner(a, bx, by), corner(b, ax, ay), .022 * r, zinc)
                    strut('tie', corner(b, ax, ay), corner(b, bx, by), .025 * r, zinc)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    geo.cyl('footing', corner(0, sx, sy) + V((0, 0, -.2)), corner(0, sx, sy) + V((0, 0, .35)), .35, concrete, 24, .02)
            geo.cyl('peak', (x0, 0, 28.4), (x0, 0, 29.6), .04 * r, zinc, 6, 0)
            for z, reach in self.ARMS:
                for s in (-1, 1):
                    tip = V((x0, s * reach, z))
                    for sx in (-1, 1):
                        root_low, root_high = corner(z, sx, s), corner(z + 1.15, sx, s)
                        strut('arm_chord', root_low, tip, .04 * r, zinc)
                        strut('arm_tie', root_high, tip, .028 * r, zinc)
                        for k in (1, 2, 3):
                            a = root_low.lerp(tip, k / 4)
                            strut('arm_web', a, root_high.lerp(tip, k / 4), .016 * r, zinc)
                            strut('arm_web', a, root_high.lerp(tip, (k - 1) / 4), .016 * r, zinc)
                    string(tip, full)

        def string(tip, full):
            geo.cyl('shackle', tip, tip - Z * .14, .022, zinc, 10, .002)
            if full:
                for k in range(14):
                    z = tip.z - .16 - k * .102
                    profile = [(.028, 0), (.05, -.008), (.127, -.044), (.118, -.058), (.07, -.05), (.06, -.066), (.022, -.072), (.022, -.102)]
                    geo.lathe('disc', (tip.x, tip.y, z), Z, profile, porcelain, 40, cap=False)
                    geo.cyl('pin_cap', (tip.x, tip.y, z + .002), (tip.x, tip.y, z + .03), .036, zinc, 16, .003)
            else:
                geo.cyl('string', tip, tip - Z * self.STRING, .11, porcelain, 10, 0)
            end = tip - Z * self.STRING
            geo.cyl('clamp_link', end + Z * .16, end, .018, zinc, 10, .002)
            geo.cyl('clamp', end - X * .19, end + X * .19, .032, zinc, 16, .004)

        tower(0, True)
        tower(self.SPAN, False)
        tower(-self.SPAN, False)
        for z, reach in self.ARMS:
            for s in (-1, 1):
                for x0, x1 in ((-self.SPAN, 0), (0, self.SPAN)):
                    pts = []
                    for i in range(61):
                        u = i / 60
                        pts.append((x0 + (x1 - x0) * u, s * reach, z - self.STRING - self.SAG * 4 * u * (1 - u)))
                    geo.tube('conductor', pts, .018, alu, 8)
                    for u in (.012, .988):
                        at = V((x0 + (x1 - x0) * u, s * reach, z - self.STRING - self.SAG * 4 * u * (1 - u)))
                        geo.cyl('damper_wire', at - X * .2 - Z * .09, at + X * .2 - Z * .09, .006, zinc, 8, 0)
                        geo.cyl('damper_clip', at, at - Z * .09, .014, zinc, 8, 0)
                        for d in (-.2, .2):
                            geo.cyl('damper', at + X * (d - .06) - Z * .09, at + X * (d + .06) - Z * .09, .035, zinc, 12, .008)
        stone = M.scanned('rust_coarse_01', 14, tint=(.85, .66, .42), value=1.1, metallic=0.0, rough=(.8, 1.0), saturation=.5)
        rocks = []
        for k in range(3):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
            for v in bm.verts:
                q = v.co + V((k * 7.3, 0, 0))
                v.co *= 1 + .55 * noise.noise(q * 1.7) + .28 * noise.noise(q * 4.5) + .12 * noise.noise(q * 12)
            me = bpy.data.meshes.new('ridge_rock')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(stone)
            rocks.append(me)
        for i in range(520):
            a, r = R.uniform(0, 6.28), R.uniform(330, 620)
            o = link('ground', R.choice(rocks))
            k = R.uniform(5, 22)
            o.location, o.scale, o.rotation_euler = (math.cos(a) * r, math.sin(a) * r, -k * .25), (k * R.uniform(1.0, 2.0), k, k * R.uniform(.3, .75)), (0, 0, R.uniform(0, 6))
        tufts = []
        for k in range(4):
            bm = bmesh.new()
            for _ in range(420):
                a, r, h = R.uniform(0, 6.28), abs(R.gauss(0, .35)), R.uniform(.25, .8)
                base = V((math.cos(a) * r, math.sin(a) * r, 0))
                tip = base * R.uniform(1.4, 2.0) + V((R.uniform(-.15, .15), R.uniform(-.15, .15), h))
                side = V((-math.sin(a), math.cos(a), 0)) * .022
                bm.faces.new([bm.verts.new(base - side), bm.verts.new(base + side), bm.verts.new(tip)])
            me = bpy.data.meshes.new('tuft')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(M.plain(f'scrub_{k}', ((.085, .075, .032), (.05, .062, .022), (.14, .11, .05), (.04, .048, .02))[k], .95))
            tufts.append(me)
        for i in range(16000):
            x, y = R.gauss(0, 80), R.gauss(20, 100)
            if noise.noise(V((x * .05, y * .05, 3))) < .02 or abs(y + 15) < 2.2:
                continue
            o = link('shrub', R.choice(tufts))
            k = .25 + 1.6 * R.random()**3
            o.location, o.scale, o.rotation_euler = (x, y, 0), (k, k, k * R.uniform(.6, 1.1)), (0, 0, R.uniform(0, 6))

    def path(self, t):
        u = ease(t / SECONDS)
        z, reach = self.ARMS[0]
        aim = V((0, -reach, z - .25 - 1.35 * u))
        p = V((.9 - .5 * u, -reach - 3.6, z + .35 - 1.25 * u))
        face = aim - p
        face.z = 0
        return p, aim, face.normalized()


class Roof(Flight):
    """A survey pass over a pitched roof carrying panels on rails; one panel is soiled and one cracked."""
    SKY, TURN, SUN, SUN_ANGLE = 'meadow_2', 20.0, 2.2, (38, -25, 15)
    WORLD = ((0, 0, 0, 1), .9)
    EXPOSURE, CLEAR = -.25, 1.5
    FILM_FROM, FILM_TO, LOOK = (-2.6, -3.0, 1.5), (1.2, -3.6, 1.25), .34
    PITCH, EAVE = math.radians(16), 3.4
    FILM_LENS = 32

    def roof_point(self, x, s, lift=0.0):
        """Point on the front roof plane: s metres up the slope from the eave."""
        up = V((0, math.cos(self.PITCH), math.sin(self.PITCH)))
        n = V((0, -math.sin(self.PITCH), math.cos(self.PITCH)))
        return V((x, -4.2, self.EAVE)) + up * s + n * lift

    def scenery(self):
        R = random.Random(21)
        sheet = M.scanned('box_profile_metal_sheet', 2.0, metallic=.35, value=.85, rough=(.4, .75), saturation=.6)
        wall = M.scanned('rough_block_wall', 2.2, value=1.1)
        alu = M.metal('rail_alu', (.55, .57, .59), .3, grime=.5)
        dark = M.plain('frame_alu', (.5, .52, .54), .25, metallic=1.0)
        cell = M.plain('pv_cell', (.006, .012, .04), .09)
        grid = M.plain('pv_busbar', (.4, .42, .45), .3, metallic=.8)
        dirt = M.plain('bird_dropping', (.55, .54, .47), .75)
        crack = M.plain('crack', (.55, .6, .65), .25)
        black = M.plain('cable_black', (.012, .012, .012), .55)
        tilt = Matrix.Rotation(self.PITCH, 4, 'X')

        def on(name, size, x, s, lift, mat, bevel=.003, turn=0.0):
            m = tilt @ Matrix.Rotation(turn, 4, 'Z')
            return geo.box(name, size, self.roof_point(x, s, lift), mat, min(bevel, min(size) * .35), m)

        depth = 4.2 / math.cos(self.PITCH)
        on('roof_front', (12.4, depth + .25, .05), 0, depth / 2 - .1, -.03, sheet, .004)
        ridge = self.roof_point(0, depth)
        back = geo.box('roof_back', (12.4, depth + .25, .05), V((0, 4.2 / 2, ridge.z - 4.2 / 2 * math.tan(self.PITCH) - .03)), sheet, .004,
                       Matrix.Rotation(-self.PITCH, 4, 'X'))
        geo.cyl('ridge_cap', (-6.2, ridge.y, ridge.z), (6.2, ridge.y, ridge.z), .07, alu, 12, 0)
        geo.cyl('gutter', self.roof_point(-6.2, -.14, -.07), self.roof_point(6.2, -.14, -.07), .075, alu, 20, .002)
        geo.cyl('downpipe', (6.0, -4.28, 0), (6.0, -4.28, self.EAVE - .15), .05, alu, 20, .002)
        box('house', (11.8, 8.0, self.EAVE), (0, 0, self.EAVE / 2 - .09), wall, .02)
        for x in (-4.2, -1.4, 1.4, 4.2):
            box('window_frame', (1.3, .08, 1.15), (x, -4.0, 1.7), dark, .01)
            box('window_glass', (1.16, .02, 1.02), (x, -4.045, 1.7), M.plain('glass_dark', (.01, .014, .02), .04), 0)
        # two rows of six panels, each on two rails held by L feet
        W, H = 1.65, 1.0
        self.bad = (2, 1)
        for row, s0 in enumerate((.75, 2.05)):
            for dy in (-.3, .3):
                on('rail', (6 * (W + .02) + .2, .045, .045), 0, s0 + dy, .095, alu)
                for i in range(9):
                    x = -4.9 + i * 1.225
                    on('l_foot', (.05, .09, .01), x, s0 + dy - .02, .008, alu)
                    on('l_foot_web', (.05, .01, .075), x, s0 + dy - .036, .045, alu)
                    geo.cyl('roof_screw', self.roof_point(x, s0 + dy + .005, .01), self.roof_point(x, s0 + dy + .005, .026), .012, dark, 8, .001)
            for k in range(6):
                x = (k - 2.5) * (W + .02)
                on('panel_back', (W, H, .03), x, s0, .135, dark, .004)
                on('pv_glass', (W - .05, H - .05, .004), x, s0, .152, cell, 0)
                for c in range(1, 10):
                    on('cell_gap', (.004, H - .06, .001), x - (W - .06) / 2 + c * (W - .06) / 10, s0, .155, grid, 0)
                for c in range(1, 6):
                    on('cell_gap', (W - .06, .004, .001), x, s0 - (H - .06) / 2 + c * (H - .06) / 6, .155, grid, 0)
                for c in range(20):
                    on('busbar', (.0012, H - .07, .001), x - (W - .07) / 2 + (c + .5) * (W - .07) / 20, s0, .1548, grid, 0)
                for dy in (-.3, .3):
                    on('clamp', (.028, .05, .012), x + W / 2 + .008, s0 + dy, .16, alu)
                if (k, row) == self.bad:
                    for i in range(140):
                        core = i < 5
                        px, ps = x + R.gauss(0, .035 if core else .13), s0 + R.gauss(0, .035 if core else .11)
                        r0 = R.uniform(.035, .06) if core else R.uniform(.003, .014)
                        bm = bmesh.new()
                        ring = [bm.verts.new((math.cos(a) * r, math.sin(a) * r, 0))
                                for a, r in ((j * math.tau / 14, r0 * R.uniform(.55, 1.35)) for j in range(14))]
                        bm.faces.new(ring)
                        o = geo.obj('soiling', bm, dirt, False)
                        o.location, o.rotation_euler = self.roof_point(px, ps, .1575 + i * 2e-6), (self.PITCH, 0, 0)
                    self.target = (x, s0)
                if (k, row) == (4, 0):
                    def split(px, ps, a, steps, width):
                        for i in range(steps):
                            a += R.gauss(0, .38)
                            length = R.uniform(.016, .04)
                            nx, ns = px + math.cos(a) * length, ps + math.sin(a) * length
                            if abs(nx - x) > W / 2 - .05 or abs(ns - s0) > H / 2 - .05:
                                return
                            on('crack_line', (length * 1.08, width, .001), (px + nx) / 2, (ps + ns) / 2, .1575, crack, 0, a)
                            px, ps = nx, ns
                            if width > .0011 and R.random() < .2:
                                split(px, ps, a + R.choice((-1, 1)) * R.uniform(.6, 1.3), steps // 2, width * .6)
                    for a in (.2, 1.4, 2.5, 3.6, 5.0):
                        split(x + .15, s0 - .05, a + R.uniform(-.3, .3), 13, .0022)
        geo.tube('pv_cable', [self.roof_point(x, 1.4 + .03 * math.sin(x * 9), .03) for x in (i * .25 - 5 for i in range(41))], .008, black, 8)
        geo.cyl('vent', self.roof_point(5.4, 2.6), self.roof_point(5.4, 2.6) + Z * .35, .11, alu, 20, .004)
        turf = M.scanned('brown_mud_dry', 3, tint=(.55, .72, .3), bump=1.0)
        ground_patches(turf)
        box('ground', (600, 600, .1), (0, 0, -.05), turf, 0)
        box('ground', (13.5, 2.6, .012), (0, -5.5, .006), M.scanned('concrete_floor_worn_001', 4, value=.8), 0)
        blades = bmesh.new()
        for _ in range(140):
            a, r, h = R.uniform(0, 6.28), R.random()**.5 * .22, R.uniform(.05, .14)
            at = V((math.cos(a) * r, math.sin(a) * r, 0))
            side = V((-math.sin(a), math.cos(a), 0)) * .006
            blades.faces.new([blades.verts.new(at - side), blades.verts.new(at + side), blades.verts.new(at + V((R.uniform(-.04, .04), R.uniform(-.04, .04), h)))])
        grass = bpy.data.meshes.new('grass')
        blades.to_mesh(grass)
        blades.free()
        grass.materials.append(M.plain('grass_blade', (.07, .11, .022), .8))
        for i in range(5000):
            x, y = R.uniform(-22, 22), R.uniform(-18, 16)
            if (abs(x) < 7 and -6.9 < y < 4.2):
                continue
            o = link('shrub', grass)
            k = R.uniform(.6, 1.7)
            o.location, o.scale, o.rotation_euler = (x, y, 0), (k, k, k), (0, 0, R.uniform(0, 6))
        bark = M.plain('bark', (.06, .04, .025), .9)
        crowns = []
        for k in range(3):
            bm = bmesh.new()
            clumps = [V((R.uniform(-.75, .75), R.uniform(-.75, .75), R.uniform(-.55, .75))) for _ in range(38)]
            for c in clumps:
                for _ in range(170):
                    d = V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized()
                    at = c + d * .3 * R.random()**.3
                    u = d.orthogonal().normalized()
                    w = d.cross(u)
                    bm.faces.new([bm.verts.new(at + u * .055), bm.verts.new(at + w * .028), bm.verts.new(at - u * .055), bm.verts.new(at - w * .028)])
            me = bpy.data.meshes.new('crown')
            bm.to_mesh(me)
            bm.free()
            me.materials.append(M.plain(f'foliage_{k}', ((.04, .085, .018), (.065, .1, .025), (.028, .065, .02))[k], .7))
            crowns.append(me)
        for i in range(90):
            x, y = R.uniform(-48, 48), R.uniform(9, 46)
            k = R.uniform(1.4, 2.8)
            z = k * .6 + R.uniform(.9, 1.8)
            o = link('tree_crown', R.choice(crowns))
            o.location, o.scale, o.rotation_euler = (x, y, z), (k, k, k * R.uniform(.8, 1.2)), (0, 0, R.uniform(0, 6))
            geo.cyl('trunk', (x, y, 0), (x, y, z), .13, bark, 8, 0)
            for _ in range(4):
                geo.cyl('branch', (x, y, z - k * .7), (x + R.uniform(-.6, .6) * k, y + R.uniform(-.6, .6) * k, z + R.uniform(-.1, .4) * k), .045, bark, 6, 0)

    def path(self, t):
        u = ease(t / SECONDS)
        x = -3.4 + 5.6 * u
        aim = self.roof_point(x, 1.9, .16)
        p = aim + V((-.75, -.35, 2.75))
        return p, aim, V((1, .35, 0)).normalized()


SCENES = {'bridge': Bridge, 'powerline': Powerline, 'roof': Roof}

if __name__ == '__main__':
    name = os.environ.get('SCENE', 'bridge')
    cls = SCENES[name]
    if name == 'bridge':
        cls.shots = lambda s: {'site': ((-13, -19, 8.6), (-.5, -2, 7.6), 35, 9, 3.0), 'bearing': ((-1.55, -6.2, 7.5), (0, -4.5, 7.14), 55, 5.6, 5.9),
                               'drone': ((-3.1, -9.6, 8.1), (-.35, -6.4, 7.45), 45, 5.6, 2.4)}
    elif name == 'powerline':
        cls.shots = lambda s: {'site': ((21, -30, 15), (0, -1, 19.5), 40, 11, 3.0), 'string': ((1.5, -7.1, 19.6), (0, -5, 18.9), 55, 5.6, 5.9),
                               'drone': ((3.6, -11.9, 20.5), (.1, -6.9, 19.35), 45, 5.6, 2.4)}
    else:
        cls.shots = lambda s: {'site': ((-10.5, -13.5, 8.2), (0, -1, 3.8), 40, 11, 3.0), 'fault': (tuple(s.roof_point(-.35, .75, 1.6)), tuple(s.roof_point(*s.target, .15)), 50, 5.6, 5.9),
                               'crack': (tuple(s.roof_point(2.2, .1, 1.3)), tuple(s.roof_point(2.55, .72, .15)), 55, 5.6, 5.9),
                               'drone': ((-5.0, -6.4, 7.5), (-2.2, -2.2, 6.0), 42, 5.6, 2.4)}
    run(cls, name, SECONDS)
