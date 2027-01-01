# An 8 second film: the walking robot surveys a concrete frame at sunrise.
#   blender -b -P tools/film_dog.py -- frames_dir all        (or a list: 12,80,170)
import bpy, bmesh, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE + '/../..'
OUT, WANT = sys.argv[-2], sys.argv[-1]
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
FPS, LENGTH, LEG, HIP, FOOT = 24, 8.0, 0.38, 0.62, 0.044

def P(x, y, z):  # y-up scene axes to Blender
    return Vector((x, -z, y))

def ease(t, a, b):
    u = max(0.0, min(1.0, (t - a) / (b - a)))
    return u * u * u * (u * (u * 6 - 15) + 10)

def mix(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))

def material(name, color, rough=0.5, metal=0.0, glow=None, strength=0.0, grain=0.0, scale=8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    n = nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    if glow:
        n.inputs['Emission Color'].default_value = (*glow, 1)
        n.inputs['Emission Strength'].default_value = strength
    if grain:
        geo = nodes.new('ShaderNodeNewGeometry')
        noise = nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = scale, 11
        shade = nodes.new('ShaderNodeMix'); shade.data_type = 'RGBA'
        shade.inputs['A'].default_value = (*[c * (1 - grain) for c in color], 1)
        shade.inputs['B'].default_value = (*[min(1, c * (1 + grain)) for c in color], 1)
        span = nodes.new('ShaderNodeMapRange')
        span.inputs['From Min'].default_value, span.inputs['From Max'].default_value = 0.35, 0.65
        bump = nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = 0.35 * grain, 0.03
        links.new(geo.outputs['Position'], noise.inputs['Vector'])
        links.new(noise.outputs['Fac'], span.inputs['Value'])
        links.new(span.outputs['Result'], shade.inputs['Factor'])
        links.new(shade.outputs['Result'], n.inputs['Base Color'])
        links.new(noise.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], n.inputs['Normal'])
    return m

# ---- The robot, as the site loads it, with paint wear added. ----
bpy.ops.import_scene.gltf(filepath=f'{ROOT}/assets/robots/quad.glb')
parts = {o.name: o for o in bpy.data.objects if o.type == 'EMPTY'}
looks = {
    'orange': material('p_orange', (0.9, 0.16, 0.008), 0.3, 0.2, grain=0.14),
    'black': material('p_black', (0.012, 0.013, 0.016), 0.45, 0.3, grain=0.5),
    'white': material('p_white', (0.75, 0.77, 0.8), 0.35, 0.1),
    'steel': material('p_steel', (0.42, 0.45, 0.49), 0.3, 0.9, grain=0.25, scale=30),
    'rubber': material('p_rubber', (0.008, 0.008, 0.009), 0.85, grain=0.6, scale=60),
    'glow': material('p_glow', (1, 0.3, 0.05), 0.5, 0, (1, 0.3, 0.05), 5),
    'yellow': material('p_yellow', (0.9, 0.45, 0.01), 0.45, 0.15),
    'visor': material('p_visor', (0.004, 0.006, 0.01), 0.05, 0.8),
}
for o in bpy.data.objects:
    if o.type == 'MESH':
        o.data.materials[0] = looks[o.data.materials[0].name.split('.')[0]]

body = parts['body']
legs = {}
for name, x, z, phase in (('FL', 0.33, -0.2, 0.0), ('FR', 0.33, 0.2, 0.5), ('RL', -0.33, -0.2, 0.5), ('RR', -0.33, 0.2, 0.0)):
    thigh, calf = parts['thigh_' + name], parts['calf_' + name]
    thigh.parent, calf.parent = body, thigh
    thigh.location = P(x, 0, z + math.copysign(0.06, z))
    calf.location = P(0, -LEG, 0)
    thigh.rotation_mode = calf.rotation_mode = 'XYZ'
    legs[name] = (thigh, calf, x, phase)

# ---- Gait: feet stay planted while the body travels over them. ----
STOP, CYCLE, DUTY, SPEED = 5.9, 0.64, 0.6, 0.55
STRIDE = SPEED * CYCLE * DUTY

def travelled(t):
    # Constant pace that eases to a halt.
    slow = STOP - 0.5
    if t <= slow:
        return SPEED * t
    u = min(1.0, (t - slow) / 0.9)
    return SPEED * (slow + 0.9 * (u - u * u / 2))

def body_x(t):
    return -2.4 + travelled(t)

def walk(t):
    gait = travelled(t) / (SPEED * CYCLE)
    moving = 1 - ease(t, STOP - 0.3, STOP + 0.4)
    bob = 0.008 * math.sin(gait * math.tau * 2) * moving
    body.location = P(body_x(t), HIP + bob, 0)
    body.rotation_mode = 'XYZ'
    # Once stopped, it tips up to aim the scanner at the frame.
    body.rotation_euler = (0, -0.1 * ease(t, 6.1, 6.7), 0)
    for thigh, calf, x, phase in legs.values():
        u = (gait + phase) % 1
        if u < DUTY:
            fx, lift = STRIDE * (0.5 - u / DUTY), 0.0
        else:
            v = (u - DUTY) / (1 - DUTY)
            fx, lift = STRIDE * (-0.5 + v * v * (3 - 2 * v)), 0.09 * math.sin(math.pi * v)
        fx, lift = fx * moving, lift * moving
        h = HIP + bob - FOOT - lift
        d = min(2 * LEG - 0.002, math.hypot(fx, h))
        bend = math.acos(d / (2 * LEG))
        thigh.rotation_euler = (0, math.atan2(-fx, h) + bend, 0)
        calf.rotation_euler = (0, -2 * bend, 0)

# ---- The site: a concrete frame going up. ----
def link(o):
    scene.collection.objects.link(o)
    return o

def box(mat, size, at, bevel=0.01, turn=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(size[0], size[2], size[1]), verts=bm.verts)
    mesh = bpy.data.meshes.new('b'); bm.to_mesh(mesh); bm.free()
    mesh.materials.append(mat)
    o = link(bpy.data.objects.new('b', mesh))
    o.location = P(*at)
    o.rotation_euler = (0, 0, turn)
    if bevel:
        mod = o.modifiers.new('bevel', 'BEVEL'); mod.width, mod.segments = bevel, 2
    return o

def rod(mat, a, b, r):
    curve = bpy.data.curves.new('r', 'CURVE')
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = '3D', r, 3, True
    s = curve.splines.new('POLY'); s.points.add(1)
    s.points[0].co, s.points[1].co = (*P(*a), 1), (*P(*b), 1)
    curve.materials.append(mat)
    return link(bpy.data.objects.new('r', curve))

concrete = material('concrete', (0.36, 0.34, 0.31), 0.8, grain=0.22, scale=5)
rust = material('rust', (0.17, 0.065, 0.028), 0.65, 0.7, grain=0.45, scale=40)
galv = material('galv', (0.45, 0.47, 0.49), 0.42, 0.85, grain=0.15, scale=25)
ply = material('ply', (0.35, 0.2, 0.08), 0.7, grain=0.3, scale=14)
hazard = material('hazard', (0.9, 0.35, 0.01), 0.5, grain=0.1)

ground = box(concrete, (60, 0.2, 60), (0, -0.1, 0), 0)
tex = ROOT + '/assets/polyhaven/concrete_floor_worn_001'
files = [f for f in os.listdir(tex) if 'diff' in f.lower()]
if files:
    slab = material('slab', (0.3, 0.28, 0.25), 0.65)
    nodes, links = slab.node_tree.nodes, slab.node_tree.links
    img = nodes.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(f'{tex}/{files[0]}')
    img.projection, img.projection_blend = 'BOX', 0.2
    geo = nodes.new('ShaderNodeNewGeometry')
    scale = nodes.new('ShaderNodeVectorMath'); scale.operation = 'SCALE'; scale.inputs['Scale'].default_value = 0.4
    links.new(geo.outputs['Position'], scale.inputs[0])
    links.new(scale.outputs[0], img.inputs['Vector'])
    links.new(img.outputs['Color'], nodes['Principled BSDF'].inputs['Base Color'])
    ground.data.materials[0] = slab

columns = [(x, z) for x in (-4.8, -1.6, 1.6, 4.8) for z in (-2.2, -6.2)]
for x, z in columns:
    box(concrete, (0.42, 3.3, 0.42), (x, 1.65, z), 0.018)
    for dx in (-0.13, 0.13):
        for dz in (-0.13, 0.13):
            rod(rust, (x + dx, 3.3, z + dz), (x + dx + random.uniform(-0.03, 0.03), 4.0 + random.random() * 0.25, z + dz), 0.012)
    for y in (0.9, 1.8, 2.7):
        for dx in (-0.12, 0.12):
            rod(galv, (x + dx, y, z + 0.212), (x + dx, y, z + 0.216), 0.012)
for z in (-2.2, -6.2):
    box(concrete, (10.1, 0.34, 0.46), (0, 3.4, z), 0.02)
box(concrete, (10.1, 0.18, 4.4), (0, 3.66, -4.2), 0.02)
# Rebar bundles, plywood stacks, scaffold and a barrier.
for i in range(46):
    x, z = 2.4 + random.uniform(-0.25, 0.25), 1.2 + random.uniform(-0.18, 0.18)
    rod(rust, (x - 1.1, 0.04 + random.random() * 0.13, z), (x + 1.1, 0.04 + random.random() * 0.13, z + random.uniform(-0.1, 0.1)), 0.009)
for x in (1.6, 3.2):
    box(ply, (0.09, 0.05, 0.7), (x, 0.025, 1.2), 0.004)
for i in range(9):
    box(ply, (1.22, 0.022, 0.62), (-3.9 + random.uniform(-0.03, 0.03), 0.06 + i * 0.026, -0.9), 0.003, random.uniform(-0.04, 0.04))
for x in (3.0, 4.4, 5.8):
    for z in (-0.9, -1.7):
        rod(galv, (x, 0, z), (x, 3.0, z), 0.024)
        box(galv, (0.14, 0.015, 0.14), (x, 0.008, z), 0.002)
for y in (1.0, 2.0, 3.0):
    for z in (-0.9, -1.7):
        rod(galv, (3.0, y, z), (5.8, y, z), 0.02)
    for x in (3.0, 4.4, 5.8):
        rod(galv, (x, y, -0.9), (x, y, -1.7), 0.02)
    box(ply, (2.9, 0.04, 0.72), (4.4, y + 0.04, -1.3), 0.004)
rod(galv, (3.0, 0, -0.9), (4.4, 2.0, -0.9), 0.015)
for x in (-1.8, 0.2, 2.2):
    rod(hazard, (x - 0.8, 0.9, -1.45), (x + 0.8, 0.9, -1.45), 0.03)
    for dx in (-0.8, 0.8):
        rod(galv, (x + dx, 0, -1.45), (x + dx, 0.95, -1.45), 0.018)
for i in range(1500):  # grit underfoot catches the low sun
    r = random.uniform(0.003, 0.016) * random.random() + 0.002
    box(concrete, (r * 2, r, r * 1.6), (random.uniform(-4, 4), r * 0.4, random.uniform(-1.3, 2.6)), 0, random.random() * 3)
# Far blocks and a tower crane against the dawn.
haze = material('haze', (0.09, 0.085, 0.1), 0.9)
window = material('window', (0, 0, 0), 1, 0, (1, 0.72, 0.4), 1.6)
for i in range(26):
    h = random.uniform(3, 11)
    wide, bx, bz = random.uniform(1.5, 4), -34 + i * 2.7 + random.random(), -26 - random.random() * 8
    box(haze, (wide, h, 2), (bx, h / 2, bz), 0)
    for row in range(1, int(h / 0.6)):
        for col in range(int(wide / 0.45)):
            if random.random() < 0.22:
                box(window, (0.16, 0.22, 0.02), (bx - wide / 2 + 0.3 + col * 0.45, row * 0.6, bz + 1.02), 0)
rod(hazard, (9, 0, -16), (9, 12, -16), 0.18)
rod(hazard, (2, 11.6, -16), (13, 11.6, -16), 0.12)
rod(galv, (3, 11.6, -16), (3, 7, -16), 0.015)

# ---- Scan: a fan of light and the points it leaves behind. ----
dot = material('dot', (0, 0, 0), 1, 0, (0.15, 0.75, 1), 7)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.009)
point = bpy.data.meshes.new('pt'); bm.to_mesh(point); bm.free(); point.materials.append(dot)
cloud = []
for x, z in columns:
    if z > -3 and -2 < x < 5:
        for i in range(520):
            at = (x + random.uniform(-0.21, 0.21), random.uniform(0.05, 3.25), z + 0.225)
            o = link(bpy.data.objects.new('pt', point)); o.location = P(*at)
            cloud.append((5.9 + at[1] / 3.25 * 1.5 + random.random() * 0.15, o))
beam_mat = material('beam', (0, 0, 0), 1, 0, (0.15, 0.75, 1), 12)
beam = rod(beam_mat, (0, 0, 0), (1, 0, 0), 0.004)

# ---- Sunrise. ----
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
nodes, links = world.node_tree.nodes, world.node_tree.links
coords = nodes.new('ShaderNodeTexCoord')
split = nodes.new('ShaderNodeSeparateXYZ')
ramp = nodes.new('ShaderNodeValToRGB')
cr = ramp.color_ramp
cr.elements[0].position, cr.elements[0].color = 0.0, (0.85, 0.38, 0.16, 1)
cr.elements[1].position, cr.elements[1].color = 0.55, (0.04, 0.09, 0.22, 1)
mid = cr.elements.new(0.16); mid.color = (0.42, 0.3, 0.32, 1)
links.new(coords.outputs['Generated'], split.inputs[0])
links.new(split.outputs['Z'], ramp.inputs['Fac'])
links.new(ramp.outputs['Color'], nodes['Background'].inputs['Color'])
nodes['Background'].inputs['Strength'].default_value = 0.75
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy, sun.color, sun.angle = 5.5, (1.0, 0.62, 0.32), math.radians(1.2)
o = link(bpy.data.objects.new('sun', sun))
o.rotation_euler = (-P(-5, 2.1, 3.2)).to_track_quat('-Z', 'Y').to_euler()
rim = bpy.data.lights.new('rim', 'AREA'); rim.energy, rim.color, rim.size = 90, (0.5, 0.68, 1.0), 3
o = link(bpy.data.objects.new('rim', rim)); o.location = P(3, 3, 3.5)
o.rotation_euler = (P(0, 0.5, 0) - o.location).to_track_quat('-Z', 'Y').to_euler()
# Dust hanging in the sunlight.
mote = material('mote', (1, 0.8, 0.55), 1, 0, (1, 0.7, 0.4), 0.9)
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.0022)
speck = bpy.data.meshes.new('mote'); bm.to_mesh(speck); bm.free(); speck.materials.append(mote)
motes = []
for i in range(700):
    at = (random.uniform(-4, 4), random.uniform(0.05, 2.4), random.uniform(-2, 3))
    o = link(bpy.data.objects.new('mote', speck)); motes.append((at, random.random() * 6, o))

cam = bpy.data.cameras.new('cam'); cam.dof.use_dof = True
camera = link(bpy.data.objects.new('cam', cam)); scene.camera = camera

def shot(t):
    """Camera position, target, lens and aperture."""
    x = body_x(t)
    if t < 2.0:   # drone drop
        u = 1 - (1 - t / 2.0) ** 3
        return (mix((3.6, 7.2, 6.4), (x + 2.6, 1.15, 2.7), u), mix((-1.2, 0.2, -1.5), (x, 0.55, 0), u), 32 + 16 * u, 4.0)
    if t < 3.9:   # low walk-in, robot coming at the lens
        u = (t - 2.0) / 1.9
        return ((x + 1.9 - 0.35 * u, 0.3, 1.05), (x + 0.1, 0.52, 0), 55, 2.8)
    if t < 5.6:   # ground-level macro on the feet
        u = (t - 3.9) / 1.7
        return ((x + 0.95, 0.2, 1.45 - 0.15 * u), (x + 0.08, 0.2, 0), 58, 2.4)
    u = ease(t, 5.6, 8.0)  # rise behind it to show what it scanned
    return (mix((x - 1.9, 0.85, 1.9), (x - 2.9, 2.3, 4.3), u), mix((x + 0.3, 0.7, -0.4), (1.0, 1.25, -2.2), u), 46 - 14 * u, 4.0)

def frame(n):
    t = n / FPS
    walk(t)
    for when, o in cloud:
        o.hide_render = t < when
    scanning = 5.9 <= t
    beam.hide_render = not scanning
    if scanning:
        sweep = ((t - 5.9) / 1.5) % 1
        spline = beam.data.splines[0]
        spline.points[0].co = (*P(body_x(t) - 0.22, HIP + 0.27, 0), 1)
        spline.points[1].co = (*P(-1.6 + 3.2 * (0.5 + 0.5 * math.sin(t * 9)), 0.05 + 3.2 * sweep, -1.98), 1)
    for at, phase, o in motes:
        o.location = P(at[0] + 0.06 * math.sin(t * 0.5 + phase), at[1] + 0.04 * math.sin(t * 0.8 + phase * 2), at[2])
    at, look, lens, stop = shot(t)
    camera.location = P(*at)
    camera.rotation_euler = (P(*look) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    cam.lens, cam.dof.aperture_fstop = lens, stop
    cam.dof.focus_distance = (P(*look) - camera.location).length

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

for n in (range(int(LENGTH * FPS)) if WANT == 'all' else [int(v) for v in WANT.split(',')]):
    path = os.path.join(OUT, f'{n:04d}.png')
    if WANT == 'all' and os.path.exists(path):
        continue
    frame(n)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('frame', n, flush=True)
