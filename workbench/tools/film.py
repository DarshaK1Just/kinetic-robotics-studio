# A 15 second film of the weld, path traced in Cycles.
#   blender -b -P tools/film.py -- frames_dir all        (or a list: 12,120,200)
# Shots: drone drop, macro push-in on the arc, low tracking, crane pull-out.
import bpy, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
WANT = sys.argv[-1]
# Models, wear, floor and helpers are shared with the still.
exec(open(HERE + '/still.py').read().split('def streak(')[0])

FPS, LENGTH = 24, 15.0
ARC_ON, WELD_FROM, WELD_TO, ARC_OFF = 3.5, 3.9, 11.4, 12.0
PUSH = math.radians(12)          # torch leans into the direction of travel
DIR = Vector((-math.sin(PUSH), 0, math.cos(PUSH)))  # web x, web z unused, web y

def ease(t, a, b):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)

def mix(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))

def tip_at(t):
    """Wire tip in web axes: approach, pre-flow, weld, crater fill, retract."""
    x, y = 0.32, 0.927
    if t < 3.4:
        e = ease(t, 0.9, 3.4)
        return (0.32 - 0.22 * (1 - e), 0.927 + 0.5 * (1 - e), 0.0)
    if t > WELD_FROM:
        x = 0.32 + 1.36 * max(0.0, min(1.0, (t - WELD_FROM) / (WELD_TO - WELD_FROM)))
    if t > ARC_OFF:
        y += 0.42 * ease(t, ARC_OFF + 0.15, 14.0)
    if t > ARC_OFF:
        x -= 0.5 * ease(t, ARC_OFF + 0.15, 14.0)
    return (x, y, 0.0)

def pose(t):
    tip = tip_at(t)
    top = (tip[0] - math.sin(PUSH) * 0.606, tip[1] + math.cos(PUSH) * 0.606)
    pivot = (tip[0] - math.sin(PUSH) * 0.456, tip[1] + math.cos(PUSH) * 0.456)
    torch = parts['torch']
    torch.rotation_mode = 'XYZ'
    torch.rotation_euler = (0, -PUSH, 0)
    torch.location = P(top[0], top[1], 0)
    r, dy = pivot[0] - base[0], pivot[1] + FLANGE - base[1] - SHOULDER
    bend = math.acos(max(-1, min(1, (r * r + dy * dy - UPPER ** 2 - FORE ** 2) / (2 * UPPER * FORE))))
    lean = math.atan2(r, dy) - math.atan2(FORE * math.sin(bend), UPPER + FORE * math.cos(bend))
    parts['shoulder'].rotation_euler = (0, lean, 0)
    parts['elbow'].rotation_euler = (0, bend, 0)
    parts['wrist'].rotation_euler = (0, math.pi - lean - bend, 0)

# Close-up detail: safety lines on the floor, grooves and caked spatter on the nozzle.
paint_line = material('line', (0.75, 0.38, 0.01), 0.55)
for at, size in (((0, 0.003, 1.15), (5.0, 0.045)), ((0, 0.003, -1.1), (5.0, 0.045)), ((-2.5, 0.003, 0), (0.045, 2.3)), ((2.5, 0.003, 0), (0.045, 2.3))):
    o = add(bpy.ops.mesh.primitive_cube_add, paint_line, at, size=1)
    o.scale = (size[0], size[1], 0.004)
groove = material('groove', (0.05, 0.035, 0.025), 0.45, 0.9)
crust = material('crust', (0.09, 0.075, 0.06), 0.35, 1.0)

def on_torch(mesh_op, mat, at, **kw):
    mesh_op(location=P(*at), **kw)
    o = bpy.context.object
    o.data.materials.append(mat)
    o.parent = parts['torch']
    return o

for y in (-0.492, -0.5, -0.536):
    on_torch(bpy.ops.mesh.primitive_torus_add, groove, (0, y, 0), major_radius=0.0478, minor_radius=0.0013, major_segments=96)
for i in range(230):
    a, h = random.uniform(0, math.tau), random.random() ** 2.5
    y = -0.572 + 0.055 * h
    r = 0.033 + 0.012 * min(1, (y + 0.575) / 0.03)
    on_torch(bpy.ops.mesh.primitive_ico_sphere_add, crust, (math.cos(a) * r, y, math.sin(a) * r),
             radius=random.uniform(0.0007, 0.0024) * (1 - 0.5 * h), subdivisions=2)

# ---- Arc, bead, spatter, fume and lights ----
arc = add(bpy.ops.mesh.primitive_uv_sphere_add, material('arc', (1, 1, 1), 1, 0, (0.62, 0.8, 1), 420), (0, 1, 0), radius=0.0085)

def light(kind, at, energy, color, size, target=None):
    l = bpy.data.lights.new('light', kind)
    l.energy, l.color = energy, color
    if kind == 'AREA':
        l.size = size
    else:
        l.shadow_soft_size = size
    o = bpy.data.objects.new('light', l)
    scene.collection.objects.link(o)
    o.location = P(*at)
    if target:
        o.rotation_euler = (P(*target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o

blue = light('POINT', (0, 1, 0), 0, (0.48, 0.7, 1.0), 0.012)
warm = light('POINT', (0, 1, 0), 0, (1.0, 0.4, 0.08), 0.03)
light('AREA', (-3, 4.2, 3), 170, (1.0, 0.86, 0.7), 2.2, (0, 1, 0))
light('AREA', (4, 3.2, 1.5), 85, (0.5, 0.66, 1.0), 1.4, (1, 1, 0))
light('AREA', (0, 3.4, -3), 70, (1.0, 0.95, 0.9), 5, (0, 0, -1))
light('AREA', (1.0, 2.6, -1.6), 35, (1.0, 0.55, 0.25), 0.7, (1, 0.9, 0))
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.015, 0.022, 1)

# The bead: one ripple every few millimetres, coloured by how long ago it froze.
AGES = 24
heat_mats = []
for i in range(AGES):
    h = (1 - i / (AGES - 1)) ** 1.6
    heat_mats.append(material(f'bead{i}', (0.11, 0.095, 0.085), 0.34, 0.9,
                              (1, 0.06 + 0.5 * h ** 3, 0.003 + 0.25 * h ** 6), 11 * h ** 2.4))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0155, segments=32, ring_count=16)
proto = bpy.context.object
bpy.ops.object.shade_smooth()
ripple = proto.data
ripple.materials.append(heat_mats[-1])
bpy.data.objects.remove(proto)
dimes = []
for i in range(210):
    at = 0.32 + i * 0.0065
    o = bpy.data.objects.new('dime', ripple)
    scene.collection.objects.link(o)
    o.location = P(at, 0.9195, random.uniform(-0.0012, 0.0012))
    o.scale = (0.4, 1 + 0.12 * random.random(), 0.36 + 0.12 * random.random())
    o.material_slots[0].link = 'OBJECT'
    dimes.append((at, o))
spat_mat = material('spatter', (0.16, 0.14, 0.12), 0.3, 1.0)
spatter = []
for i in range(150):
    at = random.uniform(0.33, 1.68)
    side = random.choice((-1, 1)) * (0.025 + abs(random.gauss(0, 0.07)))
    o = add(bpy.ops.mesh.primitive_ico_sphere_add, spat_mat, (at, 0.921, side), radius=random.uniform(0.0008, 0.0026), subdivisions=2)
    o.scale.z = 0.6
    spatter.append((at, o))

def arrival(x):
    return WELD_FROM + (x - 0.32) / 1.36 * (WELD_TO - WELD_FROM)

hot = [material(f'spark{i}', (0, 0, 0), 1, 0, c, s) for i, (c, s) in enumerate(
    (((1, 0.84, 0.55), 55), ((1, 0.46, 0.1), 30), ((1, 0.15, 0.015), 12)))]
curves = []
for i, m in enumerate(hot):
    curve = bpy.data.curves.new(f'sparks{i}', 'CURVE')
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = '3D', 0.00115, 1
    curve.materials.append(m)
    o = bpy.data.objects.new(f'sparks{i}', curve)
    scene.collection.objects.link(o)
    curves.append(curve)

RATE = 620

def plate_height(x, z):
    if abs(x - 1) < 0.9 and abs(z) < 0.32:
        return 0.92
    if abs(x - 1) < 1.05 and abs(z) < 0.62:
        return 0.79
    return 0.004

def sparks(t):
    """Droplets thrown from the pool: gravity, drag, bounce, then cooling."""
    for c in curves:
        c.splines.clear()
    for k in range(int(max(0, t - 0.75) * RATE), int(t * RATE)):
        born = k / RATE
        if not ARC_ON <= born <= ARC_OFF:
            continue
        rng = random.Random(k)
        # A short shower when the arc strikes, then a steady spatter.
        life = min(0.72, rng.lognormvariate(-1.65, 0.7))
        age = t - born
        if age > life:
            continue
        origin = tip_at(born)
        a, climb = rng.uniform(0, math.tau), rng.uniform(0.04, 1.15)
        speed = rng.lognormvariate(-0.1, 0.5) * (1.35 if born < ARC_ON + 0.25 else 1)
        v = [math.cos(a) * math.cos(climb) * speed, math.sin(climb) * speed, math.sin(a) * math.cos(climb) * speed]
        p = [origin[0], 0.927, 0.0]
        s, path = 0.0, []
        while s < age:
            step = min(0.005, age - s)
            v = [v[0] * (1 - 1.6 * step), v[1] - 5.6 * step, v[2] * (1 - 1.6 * step)]
            p = [p[i] + v[i] * step for i in range(3)]
            floor_y = plate_height(p[0], p[2])
            if p[1] < floor_y and v[1] < 0:
                p[1] = floor_y
                v = [v[0] * 0.6, -v[1] * 0.4, v[2] * 0.6]
            s += step
            if s > age - 1 / 55:
                path.append(tuple(p))
        if len(path) < 2:
            continue
        cool = age / life
        spline = curves[0 if cool < 0.3 else 1 if cool < 0.72 else 2].splines.new('POLY')
        spline.points.add(len(path) - 1)
        thick = rng.uniform(0.45, 1.25)
        for i, q in enumerate(path):
            spline.points[i].co = (*P(*q), 1)
            spline.points[i].radius = thick * (0.15 + 0.85 * i / (len(path) - 1))

# Fume: a noisy column of density that drifts up from the pool.
bpy.ops.mesh.primitive_cube_add()
fume = bpy.context.object
fume.scale = (0.4, 0.4, 0.58)
m = bpy.data.materials.new('fume'); m.use_nodes = True
nodes, links = m.node_tree.nodes, m.node_tree.links
nodes.remove(nodes['Principled BSDF'])
volume = nodes.new('ShaderNodeVolumePrincipled')
volume.inputs['Color'].default_value = (0.75, 0.77, 0.8, 1)
coords = nodes.new('ShaderNodeTexCoord')
drift = nodes.new('ShaderNodeMapping')
noise = nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 2.8; noise.inputs['Detail'].default_value = 8
noise.inputs['Distortion'].default_value = 1.2
length = nodes.new('ShaderNodeVectorMath'); length.operation = 'LENGTH'
squash = nodes.new('ShaderNodeVectorMath'); squash.operation = 'MULTIPLY'; squash.inputs[1].default_value = (1.9, 1.9, 0.9)
fall = nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 1; fall.inputs['From Max'].default_value = 0.2
wisp = nodes.new('ShaderNodeMapRange'); wisp.inputs['From Min'].default_value = 0.5; wisp.inputs['From Max'].default_value = 0.74
density = nodes.new('ShaderNodeMath'); density.operation = 'MULTIPLY'
amount = nodes.new('ShaderNodeMath'); amount.operation = 'MULTIPLY'
links.new(coords.outputs['Object'], drift.inputs['Vector'])
links.new(drift.outputs['Vector'], noise.inputs['Vector'])
links.new(coords.outputs['Object'], squash.inputs[0])
links.new(squash.outputs[0], length.inputs[0])
links.new(length.outputs['Value'], fall.inputs['Value'])
links.new(noise.outputs['Fac'], wisp.inputs['Value'])
links.new(fall.outputs['Result'], density.inputs[0])
links.new(wisp.outputs['Result'], density.inputs[1])
links.new(density.outputs[0], amount.inputs[0])
links.new(amount.outputs[0], volume.inputs['Density'])
links.new(volume.outputs[0], nodes['Material Output'].inputs['Volume'])
fume.data.materials.append(m)

cam = bpy.data.cameras.new('cam'); cam.dof.use_dof = True
camera = bpy.data.objects.new('cam', cam); scene.collection.objects.link(camera); scene.camera = camera

def shot(t):
    """Camera position, target, lens (mm), aperture and exposure."""
    x = tip_at(t)[0]
    if t < 3.5:   # drone drop from the roof, settling in front of the cell
        u = 1 - (1 - min(1, t / 3.4)) ** 3
        swing = (1 - u) * 1.1
        at = mix((0.6, 6.6, 4.2), (2.7, 1.95, 3.3), u)
        return ((at[0] - swing, at[1], at[2] + swing * 0.4), mix((0.5, 0.6, 0), (0.15, 1.12, 0), u), 34 + 20 * u, 4.5, 0.0)
    if t < 7.4:   # macro push-in as the arc strikes
        u = ease(t, 3.5, 7.4)
        off = mix((0.62, 0.38, 0.92), (0.34, 0.2, 0.52), u)
        return ((x + off[0], 0.927 + off[1], off[2]), (x - 0.03, 0.985 - 0.03 * u, 0), 70, 3.2, -1.35)
    if t < 10.9:  # low tracking shot, looking back along the hot bead
        u = ease(t, 7.4, 10.9)
        lift = ease(t, 9.2, 10.6)
        return ((x + 0.7 - 0.2 * u - 0.3 * lift, 1.36 + 0.06 * u + 0.34 * lift, 0.86 + 0.12 * u), (x - 0.12, 0.94, 0), 60, 3.5, -1.0)
    u = ease(t, 10.9, 15.0)  # crane up and out as the torch lifts away
    return (mix((1.95, 1.9, 1.55), (3.7, 2.75, 4.5), u), mix((1.35, 0.94, 0), (0.25, 1.02, 0), u), 58 - 18 * u, 4.0, -0.4 + 0.4 * u)

def frame(n):
    t = n / FPS
    tip = tip_at(t)
    pose(t)
    lit = ARC_ON <= t <= ARC_OFF
    rng = random.Random(n)
    flicker = rng.uniform(0.7, 1.25)
    strike = 1 + 1.6 * max(0, 1 - (t - ARC_ON) / 0.2) if lit else 0
    arc.hide_render = not lit
    arc.location = P(tip[0], 0.927, 0)
    blue.location = P(tip[0], 0.975, 0.02)
    warm.location = P(tip[0] - 0.14, 0.965, 0.05)
    blue.data.energy = 38 * flicker * strike if lit else 0
    warm.data.energy = 6 * flicker if lit else 7 * max(0, 1 - (t - ARC_OFF) / 1.6) if t > ARC_OFF else 0
    for at, o in dimes:
        when = arrival(at)
        o.hide_render = t < ARC_ON or when > t or at > tip[0] + 0.005
        age = max(0.0, t - when)
        o.material_slots[0].material = heat_mats[min(AGES - 1, int(age / 3.2 * (AGES - 1)))]
    for at, o in spatter:
        o.hide_render = t < arrival(at) + 0.2
    sparks(t)
    smoke = ease(t, ARC_ON, ARC_ON + 1.2) * (1 - ease(t, ARC_OFF, ARC_OFF + 2.2))
    fume.hide_render = smoke <= 0.01
    fume.location = P(tip[0] - 0.06, 1.54, 0)
    drift.inputs['Location'].default_value = (0, 0, -t * 0.7)
    amount.inputs[1].default_value = 0.9 * smoke
    at, look, lens, stop, exposure = shot(t)
    camera.location = P(*at)
    camera.rotation_euler = (P(*look) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    cam.lens, cam.dof.aperture_fstop = lens, stop
    # Focus on the weld itself once it is the subject.
    focus = (tip[0], 0.93, 0) if t >= 3.5 else look
    cam.dof.focus_distance = (P(*focus) - camera.location).length
    scene.view_settings.exposure = exposure

scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
scene.cycles.samples = 96
scene.cycles.adaptive_threshold = 0.015
scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

frames = range(int(LENGTH * FPS)) if WANT == 'all' else [int(v) for v in WANT.split(',')]
for n in frames:
    path = os.path.join(OUT, f'{n:04d}.png')
    if WANT == 'all' and os.path.exists(path):
        continue
    frame(n)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('frame', n, flush=True)
