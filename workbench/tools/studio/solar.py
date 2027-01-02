"""Second benchmark: a waterless cleaning robot that rides the frame edges of a tilted PV row in the desert.
Local table frame: u along the row, v up the slope, w out of the glass. Metres.
  blender -b -P workbench/tools/studio/solar.py -- stills|motion|qa <out_dir> [names | first last]"""
import json
import math
import os
import random
import sys
import time
import bpy
import numpy as np
from mathutils import Matrix, Vector as V, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
TILT, AXIS_Z = math.radians(22), 1.38
MOD_U, MOD_V, PITCH = 1.134, 2.278, 1.154          # one 72-cell portrait module and its spacing
GLASS_W, FRAME_W = 0.0, .004                        # glass plane and the top of the aluminium frame
WHEEL_R, BRUSH_R, BRUSH_CORE = .055, .085, .045
BRUSH_AXIS_W = GLASS_W + BRUSH_R - .006             # bristle tips press 6 mm into their free length
BEAM_W = .19
EDGE_V = MOD_V / 2 - .012                           # wheels run on the two long frame edges
SPEED, START_U, FPS = .22, -1.2, 24
R = random.Random(5)


def robot_u(t):
    return START_U + SPEED * t


def cells_image():
    w, h = 768, 1536
    px = np.zeros((h, w, 4), np.float32)
    px[...] = (.62, .64, .66, 1)                                     # white backsheet shows in the gaps
    cw, ch = (w - 24) // 6, (h - 40) // 24
    rng = np.random.default_rng(2)
    for i in range(6):
        for j in range(24):
            x, y = 12 + i * cw, 14 + j * ch + (12 if j >= 12 else 0)
            tone = rng.uniform(.9, 1.12)
            px[y + 2:y + ch - 1, x + 2:x + cw - 2, :3] = np.array((.018, .028, .062)) * tone
            for k in range(1, 10):                                    # busbars
                c = x + 2 + k * (cw - 4) // 10
                px[y + 2:y + ch - 1, c:c + 1, :3] = (.16, .18, .22)
    img = bpy.data.images.new('pv_cells', w, h, alpha=True)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def glass_material(img):
    """Cells under glass, with dust wherever the robot has not yet passed (world x greater than the brush)."""
    m, N, L, P = M._new('pv_glass')
    uv, tex = N.new('ShaderNodeUVMap'), N.new('ShaderNodeTexImage')
    tex.image = img
    L.new(uv.outputs[0], tex.inputs[0])
    pos = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], pos.inputs[0])
    front = N.new('ShaderNodeValue')
    front.name = 'front'
    ahead = M._math(N, L, 'SUBTRACT', pos.outputs['X'], front.outputs[0])
    ahead = M._math(N, L, 'MINIMUM', M._math(N, L, 'MAXIMUM', M._math(N, L, 'MULTIPLY', ahead, 25), 0), 1)
    blotch = M._ramp(N, L, M._noise(N, L, 2.2, 8, .7), .3, .75, .45, 1.0)
    grain = M._ramp(N, L, M._noise(N, L, 260, 3), .35, .7, .6, 1.0)
    dust = M._math(N, L, 'MULTIPLY', M._math(N, L, 'MULTIPLY', blotch, grain), M._math(N, L, 'ADD', M._math(N, L, 'MULTIPLY', ahead, .68), .04))
    L.new(M._mix(N, L, tex.outputs[0], (.34, .24, .14), dust), P.inputs['Base Color'])
    L.new(M._math(N, L, 'ADD', M._math(N, L, 'MULTIPLY', dust, .75), .045), P.inputs['Roughness'])
    P.inputs['IOR'].default_value = 1.5
    return m


def module_mesh(mats):
    """One module as linked data: glass with UVs, four frame extrusions, junction box."""
    parts = []
    glass = geo.box('glass', (MOD_U - .03, MOD_V - .03, .004), (0, 0, GLASS_W - .002), mats['glass'], 0)
    bpy.context.view_layer.update()
    uv = glass.data.uv_layers[0] if glass.data.uv_layers else glass.data.uv_layers.new()
    for poly in glass.data.polygons:
        for li in poly.loop_indices:
            co = glass.data.vertices[glass.data.loops[li].vertex_index].co
            w = glass.matrix_world @ co
            uv.data[li].uv = (w.x / (MOD_U - .03) + .5, w.y / (MOD_V - .03) + .5)
    parts.append(glass)
    for size, at in (((MOD_U, .022, .035), (0, MOD_V / 2 - .011, -.0135)), ((MOD_U, .022, .035), (0, -MOD_V / 2 + .011, -.0135)),
                     ((.018, MOD_V - .044, .035), (MOD_U / 2 - .009, 0, -.0135)), ((.018, MOD_V - .044, .035), (-MOD_U / 2 + .009, 0, -.0135))):
        parts.append(geo.box('frame', size, at, mats['alu'], .0018))
    parts.append(geo.box('junction', (.16, .09, .025), (0, .5, -.02), mats['black'], .004))
    return parts


def row(parent, mats, first, last, template):
    for i in range(first, last):
        for src in template:
            o = src.copy()
            bpy.context.scene.collection.objects.link(o)
            o.parent = parent
            o.location = src.location + V((i * PITCH, 0, 0))
    u0, u1 = first * PITCH - MOD_U / 2, (last - 1) * PITCH + MOD_U / 2
    for v in (-.62, .62):
        geo.box('purlin', (u1 - u0, .06, .06), ((u0 + u1) / 2, v, -.062), mats['galv'], .004, parent=None).parent = parent
    geo.cyl('torque_tube', (u0, 0, -.165), (u1, 0, -.165), .065, mats['galv'], 24, .003).parent = parent
    u = u0 + .5
    while u < u1:
        for name, size, at in (('rafter', (.06, 1.7, .05), (u, 0, -.115)), ('saddle', (.14, .16, .05), (u, 0, -.17))):
            geo.box(name, size, at, mats['galv'], .004).parent = parent
        u += 1.75


def table(mats, y, first, last, template):
    e = geo.empty(f'table{y}', (0, y, AXIS_Z))
    e.rotation_euler = (TILT, 0, 0)
    row(e, mats, first, last, template)
    top = AXIS_Z - .22
    u = first * PITCH
    while u < (last - 1) * PITCH:
        for off in (-.035, .035):
            geo.box('pile_flange', (.012, .11, top), (u + off, y, top / 2), mats['galv'], .002)
        geo.box('pile_web', (.07, .008, top), (u, y, top / 2), mats['galv'], 0)
        geo.box('pile_cap', (.16, .15, .03), (u, y, top), mats['galv'], .004)
        u += 3.5
    return e


def cleaning_robot(mats):
    root = geo.empty('cleaner', (0, 0, 0))
    def keep(o):
        o.parent = root
        o['robot'] = True
        return o
    span = MOD_V + .16
    keep(geo.box('beam', (.15, span - .24, .075), (-.02, 0, BEAM_W), mats['white'], .018))
    keep(geo.box('beam_rail', (.024, span - .3, .02), (-.098, 0, BEAM_W + .02), mats['alu'], .003))
    for k in range(9):
        keep(geo.box('rib', (.154, .008, .079), (-.02, -1.0 + k * .25, BEAM_W), mats['dark'], .002))
    keep(geo.box('hood', (.115, span - .3, .016), (.085, 0, BRUSH_AXIS_W + BRUSH_R + .016), mats['dark'], .006))
    spin = geo.empty('brush_spin', (.085, 0, BRUSH_AXIS_W), root)
    core = geo.cyl('brush_core', (.085, -EDGE_V + .075, BRUSH_AXIS_W), (.085, EDGE_V - .075, BRUSH_AXIS_W), BRUSH_CORE, mats['black'], 32, .002)
    core['robot'] = True
    geo.keep(core, spin)
    verts, faces = [], []
    half = EDGE_V - .085
    for i in range(34000):                                           # microfibre tufts in a double helix
        v = R.uniform(-half, half)
        a = v * 9 + (i % 2) * math.pi + R.gauss(0, .75)
        d = V((math.cos(a), 0, math.sin(a)))
        side = d.cross(Y).normalized() * .0011
        base = V((.085, v, BRUSH_AXIS_W)) + d * BRUSH_CORE
        tip = V((.085, v + R.uniform(-.008, .008), BRUSH_AXIS_W)) + d * (BRUSH_R * R.uniform(.93, 1.0))
        n = len(verts)
        verts += [base - side, base + side, tip + side * .25, tip - side * .25]
        faces.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new('bristles')
    me.from_pydata(verts, [], faces)
    me.materials.append(mats['bristle'])
    b = bpy.data.objects.new('bristles', me)
    bpy.context.scene.collection.objects.link(b)
    b['robot'] = True
    geo.keep(b, spin)
    wheels = []
    for s in (-1, 1):                                               # two end drives
        v = s * EDGE_V
        out = v + s * .075
        keep(geo.box('drive_body', (.46, .11, .15), (0, out, .115), mats['orange'], .028))
        keep(geo.box('drive_cover', (.3, .012, .1), (0, out + s * .06, .115), mats['dark'], .006))
        keep(geo.box('lamp', (.03, .008, .012), (.17, out + s * .068, .15), mats['led'], .002))
        for du in (-.17, .17):
            w = geo.empty('wheel_axis', (du, v, FRAME_W + WHEEL_R), root)
            tyre = geo.cyl('tyre', (du, v - .02, FRAME_W + WHEEL_R), (du, v + .02, FRAME_W + WHEEL_R), WHEEL_R, mats['rubber'], 36, .008)
            hub = geo.cyl('hub', (du, v - .023, FRAME_W + WHEEL_R), (du, v + .023, FRAME_W + WHEEL_R), .024, mats['alu'], 24, .002)
            spoke = geo.box('spoke', (.07, .047, .008), (du, v, FRAME_W + WHEEL_R), mats['alu'], .001)
            for o in (tyre, hub, spoke):
                o['robot'] = True
                geo.keep(o, w)
            wheels.append(w)
            keep(geo.box('axle_arm', (.05, .075, .03), (du, v + s * .045, FRAME_W + WHEEL_R), mats['dark'], .006))
            guide_v = s * (MOD_V / 2 + .02)                          # side roller against the outer frame face
            keep(geo.cyl('guide', (du * .7, guide_v, -.026), (du * .7, guide_v, .002), .02, mats['rubber'], 20, .003))
            keep(geo.box('guide_arm', (.035, .014, .1), (du * .7, guide_v + s * .027, .035), mats['dark'], .003))
        for du in (-.18, -.06, .06, .18):
            geo.bolt((du, out + s * .066, .075), Y * s, mats['alu'], .007, parent=None).parent = root
        keep(geo.tube('cable', [(-.06, out - s * .05, .19), (-.075, s * (EDGE_V - .12), .255), (-.06, s * (EDGE_V - .3), BEAM_W + .05)], .008, mats['black'], 10))
    keep(geo.box('battery', (.2, .42, .085), (-.04, .35, BEAM_W + .08), mats['orange'], .016))
    keep(geo.box('controller', (.17, .26, .06), (-.03, -.42, BEAM_W + .067), mats['dark'], .012))
    keep(geo.cyl('antenna', (-.03, -.52, BEAM_W + .09), (-.03, -.52, BEAM_W + .3), .006, mats['black'], 8, 0))
    keep(geo.text('KINETIC  SL2', (-.097, -.08, BEAM_W), mats['dark'], .05, (math.pi / 2, 0, -math.pi / 2)))
    return root, spin, wheels


def ground(mats):
    n, size = 360, 90.0
    xs = np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n))**1.8 * size / 2
    verts, faces = [], []
    for y in xs:
        for x in xs:
            h = .09 * noise.noise(V((x * .35, y * .35, 0))) + .022 * noise.noise(V((x * 2.1, y * 2.1, 3)))
            for lane in (-2.5, -2.05):                              # two service-vehicle ruts
                h -= .022 * math.exp(-((y - lane - .05 * noise.noise(V((x * .6, 0, 7)))) / .09)**2)
            verts.append((x, y, h))
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new('ground')
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name='UVMap')
    for li, loop in enumerate(me.loops):
        co = verts[loop.vertex_index]
        uv.data[li].uv = (co[0], co[1])
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mats['sand'])
    bpy.context.scene.collection.objects.link(bpy.data.objects.new('ground', me))
    stones = []
    for k in range(5):
        o = geo.lathe(f'stone{k}', (0, 0, 0), Z, [(.001, -.5), (.75, -.25), (1, .1), (.6, .45), (.001, .55)], mats['stone'], 7)
        for v in o.data.vertices:
            v.co *= 1 + .35 * noise.noise(v.co * 3 + V((k, 0, 0)))
        stones.append(o)
    for i in range(16000):
        x, y = R.gauss(0, 7), R.gauss(-1, 5)
        o = R.choice(stones).copy()
        bpy.context.scene.collection.objects.link(o)
        r = R.uniform(.012, .045) * (3 if i % 90 == 0 else 1)
        o.location, o.scale = (x, y, r * .15), (r, r * R.uniform(.7, 1.4), r * R.uniform(.5, .9))
        o.rotation_euler = (R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 6))
    for o in stones:
        bpy.data.objects.remove(o)


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        plain = M.plain
        mats = dict(glass=glass_material(cells_image()), alu=M.metal('aluminium', (.6, .61, .62), .32, grime=.5), galv=M.metal('galv_steel', (.38, .4, .41), .46),
                    white=M.paint('white_paint', (.72, .72, .7), .34, wear=.5), orange=M.paint('orange_paint', (.75, .17, .008), .36, wear=.6),
                    dark=M.paint('graphite', (.03, .032, .035), .45), black=plain('black_plastic', (.012, .012, .013), .7), rubber=plain('tyre', (.015, .015, .016), .75),
                    bristle=plain('microfibre', (.09, .17, .36), .95), led=plain('led', (.02, .3, .08), .3, emit=(.05, 1, .25), strength=5),
                    sand=M.scanned('sandy_gravel_02', 1.7, tint=(1.0, .95, .88), bump=1.6), stone=M.scanned('gravelly_sand', .6, bump=.5, value=.75))
        self.mats = mats
        m = mats['sand']                                             # broad colour patches so the ground is not one tone
        N, L = m.node_tree.nodes, m.node_tree.links
        base = N['Principled BSDF'].inputs['Base Color']
        src = base.links[0].from_socket
        patch = M._ramp(N, L, M._noise(N, L, .16, 9, .68), .36, .66)
        L.new(M._mix(N, L, src, (.5, .38, .27), patch, 'MULTIPLY'), base)
        template = module_mesh(mats)
        for o in template:
            o.hide_render = o.hide_viewport = True
        copies = [o.copy() for o in template]                        # keep visible clones: sources stay hidden
        for o in copies:
            bpy.context.scene.collection.objects.link(o)
            o.hide_render = o.hide_viewport = False
        self.main = table(mats, 0, -9, 14, copies)
        for y in (6.2, 12.4, 18.6, 24.8, 31, -13):
            table(mats, y, -16, 22, copies)
        for o in copies:
            bpy.data.objects.remove(o)
        self.robot, self.spin, self.wheels = cleaning_robot(mats)
        self.robot.parent = self.main
        ground(mats)
        self.dust = self._dust()
        self.cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        s.collection.objects.link(self.cam)
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .03
        world = s.world = bpy.data.worlds.new('goegap')
        world.use_nodes = True
        N, L = world.node_tree.nodes, world.node_tree.links
        env, tc, mapping = N.new('ShaderNodeTexEnvironment'), N.new('ShaderNodeTexCoord'), N.new('ShaderNodeMapping')
        env.image = bpy.data.images.load(f'{M.LIB}/goegap/env.hdr')
        mapping.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('SKY', 20))))
        L.new(tc.outputs['Generated'], mapping.inputs[0])
        L.new(mapping.outputs[0], env.inputs[0])
        L.new(env.outputs[0], N['Background'].inputs[0])

    def _dust(self):
        """Specks thrown off the brush; positions are a pure function of time."""
        o = bpy.data.objects.new('dust', bpy.data.meshes.new('dust'))
        self.s.collection.objects.link(o)
        o.parent = self.main
        m = M.plain('dust_speck', (.55, .42, .28), 1, alpha=.55)
        o.data.materials.append(m)
        self.seeds = [(R.random(), R.uniform(-1, 1), R.random(), R.random(), R.random()) for _ in range(2600)]
        return o

    def at(self, t):
        u = robot_u(t)
        self.robot.location = (u, 0, 0)
        self.spin.rotation_euler = (0, t * 2 * math.pi * 3.5, 0)
        for w in self.wheels:
            w.rotation_euler = (0, SPEED * t / WHEEL_R, 0)
        self.mats['glass'].node_tree.nodes['front'].outputs[0].default_value = u + .085
        verts, faces = [], []
        for a, side, b, c, d in self.seeds:
            age = (t * 1.3 + a) % 1.0
            p = V((u + .14 + age * (.12 + .45 * b), side * (EDGE_V - .1) + (d - .5) * .12 * age, .02 + math.sin(age * math.pi * .8) * (.03 + .22 * c * c)))
            r = .0005 + .0017 * d * (1 - age)
            n = len(verts)
            verts += [p + V((r, 0, 0)), p + V((-r * .5, r * .86, 0)), p + V((-r * .5, -r * .86, 0)), p + V((0, 0, r * 1.3))]
            faces += [(n, n + 1, n + 3), (n + 1, n + 2, n + 3), (n + 2, n, n + 3), (n, n + 2, n + 1)]
        o = self.dust
        o.data.clear_geometry()
        o.data.from_pydata(verts, [], faces)
        o.data.update()
        bpy.context.view_layer.update()

    def world(self, u, v, w):
        return self.main.matrix_world @ V((u, v, w))

    def camera(self, eye, target, lens, fstop=None):
        c = self.cam
        c.location = eye
        c.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens = lens
        c.data.dof.use_dof = bool(fstop)
        if fstop:
            c.data.dof.aperture_fstop, c.data.dof.focus_distance = fstop, (V(target) - V(eye)).length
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
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .015, True, 'OPENIMAGEDENOISE'
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', -.35))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


T_STILL = 6.0


def shots(sc):
    u = robot_u(T_STILL)
    return {
        'wide': ((u - 5.2, -5.0, 2.75), (u + .4, .1, 1.25), 34, None),
        'medium': (tuple(sc.world(u - 1.5, -2.3, 1.15)), tuple(sc.world(u + .1, -.35, .08)), 38, 4.0),
        'macro': (tuple(sc.world(u + .75, -.62, .27)), tuple(sc.world(u + .085, -.86, .055)), 70, 5.6),
        'along': (tuple(sc.world(u + 2.9, -.35, .78)), tuple(sc.world(u, .05, .08)), 55, 5.6),
    }


def motion_frames(sc):
    """4 s from the dusty side: the camera comes down toward the brush while the robot drives at it."""
    for f in range(4 * FPS):
        s = f / (4 * FPS - 1)
        s = s * s * (3 - 2 * s)
        t = 3.0 + f / FPS
        u = robot_u(t)
        a = (sc.world(u + 4.2, -3.9, 2.1), sc.world(u, -.1, .05), 40)
        b = (sc.world(u + 2.3, -2.5, .85), sc.world(u + .1, -.55, .06), 46)
        yield f, t, tuple(a[0].lerp(b[0], s)), tuple(a[1].lerp(b[1], s)), a[2] + (b[2] - a[2]) * s


def qa(sc):
    """Contact and clearance over 60 s of travel, measured in the table frame from evaluated meshes."""
    wheel_gap, brush_press, clear, posts = [], [], [], []
    for k in range(121):
        t = k * .5
        sc.at(t)
        inv = sc.main.matrix_world.inverted()
        deps = bpy.context.evaluated_depsgraph_get()
        for o in sc.s.objects:
            if o.type != 'MESH' or not o.get('robot'):
                continue
            me = o.evaluated_get(deps).to_mesh()
            pts = [inv @ (o.matrix_world @ v.co) for v in me.vertices]
            low = min(p.z for p in pts)
            name = o.name.split('.')[0]
            if name == 'tyre':
                wheel_gap.append(low - FRAME_W)
            elif name == 'bristles':
                brush_press.append(GLASS_W - low)
            else:                                                    # only parts hanging outside the module may sit below the frame
                inside = [p.z for p in pts if abs(p.y) < MOD_V / 2 - .001]
                if inside:
                    clear.append((min(inside) - FRAME_W, name))
    for f, t, eye, target, lens in motion_frames(sc):
        sc.at(t)
        sc.camera(eye, target, lens)
        deps = bpy.context.evaluated_depsgraph_get()
        aim = sc.world(robot_u(t), -.6, .15)
        d = aim - V(eye)
        ok, loc, _n, _i, obj, _m = sc.s.ray_cast(deps, V(eye), d.normalized(), distance=d.length)
        posts.append(bool(ok and not obj.get('robot') and obj.name != 'dust'))
    low = min(clear)
    return dict(samples=121, seconds=60, travel_m=round(SPEED * 60, 2),
                wheel_to_frame_mm=[round(min(wheel_gap) * 1000, 2), round(max(wheel_gap) * 1000, 2)],
                bristle_press_mm=[round(min(brush_press) * 1000, 2), round(max(brush_press) * 1000, 2)],
                lowest_rigid_part_over_module_mm=round(low[0] * 1000, 1), lowest_part=low[1],
                camera_frames_with_subject_blocked=sum(posts),
                method='vertex positions; does not test part-against-part overlap inside the robot or loads')


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    sc.at(T_STILL)
    stats = {}
    if mode == 'qa':
        res = qa(sc)
        json.dump(res, open(f'{out}/qa-solar.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode == 'motion':
        sc.engine(1920, 1080, 64)
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, 4 * FPS)
        for f, t, eye, target, lens in motion_frames(sc):
            if first <= f < last:
                sc.at(t)
                sc.camera(eye, target, lens, 4.0)
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 160) if full else (640, 360, 40)))
        for name, (eye, target, lens, fstop) in shots(sc).items():
            if rest and name not in rest:
                continue
            sc.camera(eye, target, lens, fstop)
            stats[name] = sc.render(f'{out}/{name}.png')
            print('RENDERED', name, stats[name], flush=True)
    deps = bpy.context.evaluated_depsgraph_get()
    stats['_scene'] = dict(objects=len(sc.s.objects), triangles=sum(sum(len(p.vertices) - 2 for p in i.object.data.polygons)
                                                                 for i in deps.object_instances if i.object.type == 'MESH'))
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)


if __name__ == '__main__':
    main()
