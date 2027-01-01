# Film-quality test still of the welding cell, path traced in Cycles.
#   blender -b -P tools/still.py -- out.png
# Uses the same models the site loads, so only the rendering differs.
import bpy, math, os, random, sys, time
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__)) + '/../..'
OUT = sys.argv[sys.argv.index('--') + 1]
SHOULDER, UPPER, FORE, FLANGE = 1.044, 1.218, 1.16, 0.365
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def P(x, y, z):  # web axes (y up) to Blender
    return Vector((x, -z, y))

def load(name):
    bpy.ops.import_scene.gltf(filepath=f'{ROOT}/assets/robots/{name}.glb')

load('arm'); load('cell')
parts = {o.name: o for o in bpy.data.objects if o.type == 'EMPTY'}

def chain(name, parent, at, angle=0.0):
    o = parts[name]
    o.parent = parts.get(parent)
    o.location = at
    o.rotation_mode = 'XYZ'
    o.rotation_euler = (0, angle, 0)

# Same pose as the site, half way along the seam.
x, tip = 1.0, 0.925
base = (-0.45, -0.174, 0.0)
r, dy = x - base[0], tip + 0.606 - 0.15 + FLANGE - base[1] - SHOULDER
bend = math.acos(max(-1, min(1, (r * r + dy * dy - UPPER ** 2 - FORE ** 2) / (2 * UPPER * FORE))))
lean = math.atan2(r, dy) - math.atan2(FORE * math.sin(bend), UPPER + FORE * math.cos(bend))
chain('base', None, P(*base))
chain('yaw', 'base', (0, 0, 0))
chain('shoulder', 'yaw', (0, 0, SHOULDER), lean)
chain('elbow', 'shoulder', (0, 0, UPPER), bend)
chain('wrist', 'elbow', (0, 0, FORE), math.pi - lean - bend)
parts['torch'].location = P(x, tip + 0.606, 0)
parts['table'].location = P(1, 0, 0)

# Worn paint and metal: noise breaks up the perfectly even surfaces.
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = nodes.get('Principled BSDF')
    if not shader or shader.inputs['Emission Strength'].default_value:
        continue
    rough = shader.inputs['Roughness'].default_value
    coords = nodes.new('ShaderNodeNewGeometry')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 7
    noise.inputs['Detail'].default_value = 12
    noise.inputs['Roughness'].default_value = 0.7
    span = nodes.new('ShaderNodeMapRange')
    span.inputs['From Min'].default_value = 0.3
    span.inputs['From Max'].default_value = 0.7
    span.inputs['To Min'].default_value = max(0.05, rough - 0.16)
    span.inputs['To Max'].default_value = min(1, rough + 0.22)
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.01
    links.new(coords.outputs['Position'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], span.inputs['Value'])
    links.new(span.outputs['Result'], shader.inputs['Roughness'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    # Paint and oxide rub off on exposed edges, showing bright metal underneath.
    if m.name.split('.')[0] in ('orange', 'white', 'red', 'black', 'cast', 'milled', 'steel'):
        colour = shader.inputs['Base Color'].default_value[:]
        soft = nodes.new('ShaderNodeBevel'); soft.inputs['Radius'].default_value = 0.012
        turn = nodes.new('ShaderNodeVectorMath'); turn.operation = 'DOT_PRODUCT'
        links.new(soft.outputs['Normal'], turn.inputs[0])
        links.new(coords.outputs['True Normal'], turn.inputs[1])
        fleck = nodes.new('ShaderNodeTexNoise'); fleck.inputs['Scale'].default_value = 55; fleck.inputs['Detail'].default_value = 6
        links.new(coords.outputs['Position'], fleck.inputs['Vector'])
        edge = nodes.new('ShaderNodeMapRange'); edge.inputs['From Min'].default_value = 0.985; edge.inputs['From Max'].default_value = 0.9
        chip = nodes.new('ShaderNodeMapRange'); chip.inputs['From Min'].default_value = 0.5; chip.inputs['From Max'].default_value = 0.6
        amount = nodes.new('ShaderNodeMath'); amount.operation = 'MULTIPLY'
        links.new(turn.outputs['Value'], edge.inputs['Value'])
        links.new(fleck.outputs['Fac'], chip.inputs['Value'])
        links.new(edge.outputs['Result'], amount.inputs[0])
        links.new(chip.outputs['Result'], amount.inputs[1])
        blend = nodes.new('ShaderNodeMix'); blend.data_type = 'RGBA'
        blend.inputs['A'].default_value = colour
        blend.inputs['B'].default_value = (0.42, 0.4, 0.37, 1)
        links.new(amount.outputs[0], blend.inputs['Factor'])
        links.new(blend.outputs['Result'], shader.inputs['Base Color'])

def material(name, color, rough=0.5, metal=0.0, glow=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes['Principled BSDF']
    n.inputs['Base Color'].default_value = (*color, 1)
    n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    if glow:
        n.inputs['Emission Color'].default_value = (*glow, 1)
        n.inputs['Emission Strength'].default_value = strength
    return m

def add(mesh_op, mat, at, **kw):
    mesh_op(location=P(*at), **kw)
    o = bpy.context.object
    o.data.materials.append(mat)
    return o

# Concrete floor with the site's photographed texture.
tex = ROOT + '/assets/polyhaven/concrete_floor_worn_001'
floor = add(bpy.ops.mesh.primitive_plane_add, material('floor', (0.2, 0.19, 0.17), 0.6), (0, 0, 0), size=40)
files = [f for f in os.listdir(tex) if 'diff' in f.lower()]
if files:
    m = floor.data.materials[0]
    img = m.node_tree.nodes.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(f'{tex}/{files[0]}')
    uv = m.node_tree.nodes.new('ShaderNodeTexCoord')
    scale = m.node_tree.nodes.new('ShaderNodeMapping')
    scale.inputs['Scale'].default_value = (13, 13, 13)
    m.node_tree.links.new(uv.outputs['UV'], scale.inputs['Vector'])
    m.node_tree.links.new(scale.outputs['Vector'], img.inputs['Vector'])
    m.node_tree.links.new(img.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])

def streak(points, radius, mat):
    """A tapered glowing path: how a fast spark looks during one exposure."""
    curve = bpy.data.curves.new('spark', 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 1
    spline = curve.splines.new('POLY')
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (*P(*p), 1)
        spline.points[i].radius = 0.15 + 0.85 * i / (len(points) - 1)
    curve.materials.append(mat)
    o = bpy.data.objects.new('spark', curve)
    scene.collection.objects.link(o)

# Sparks: ballistic, bouncing off the plate, cooling from white-yellow to red.
hot = [material(f'spark{i}', (0, 0, 0), 1, 0, c, s) for i, (c, s) in enumerate(
    (((1, 0.82, 0.5), 60), ((1, 0.45, 0.1), 35), ((1, 0.17, 0.02), 14)))]
origin = (x, tip + 0.004, 0)
for _ in range(420):
    a = random.uniform(0, math.tau)
    speed = random.lognormvariate(-0.15, 0.55)
    climb = random.uniform(0.05, 1.2)
    v = [math.cos(a) * speed, math.sin(climb) * speed, math.sin(a) * speed * 0.8]
    p, path, age = list(origin), [], random.uniform(0.01, 0.55)
    t, step = 0.0, 0.006
    while t < age:
        v[1] -= 9.8 * step * 0.55
        p = [p[k] + v[k] * step for k in range(3)]
        ground = 0.92 if abs(p[0] - 1) < 0.9 and abs(p[2]) < 0.32 else 0.79 if abs(p[0] - 1) < 1.05 and abs(p[2]) < 0.62 else 0.004
        if p[1] < ground and v[1] < 0:
            p[1] = ground
            v = [v[0] * 0.55, -v[1] * 0.38, v[2] * 0.55]
        t += step
        if t > age - 0.028:
            path.append(tuple(p))
    if len(path) > 1:
        streak(path, random.uniform(0.0007, 0.0019), hot[0 if age < 0.12 else 1 if age < 0.33 else 2])

# The arc, the molten pool and the bead cooling behind it.
add(bpy.ops.mesh.primitive_uv_sphere_add, material('arc', (1, 1, 1), 1, 0, (0.62, 0.8, 1), 450), origin, radius=0.013)
for i in range(110):
    back = i * 0.0065
    heat = max(0, 1 - back / 0.24)
    m = material(f'bead{i}', (0.09, 0.08, 0.075), 0.38, 0.85, (1, 0.12 + 0.65 * heat ** 3, 0.01 + 0.4 * heat ** 5), 30 * heat ** 2.2)
    o = add(bpy.ops.mesh.primitive_uv_sphere_add, m, (x - back, 0.919, random.uniform(-0.0012, 0.0012)), radius=0.0155, segments=32, ring_count=16)
    o.scale = (0.55, 1, 0.42 + 0.06 * random.random())
    bpy.ops.object.shade_smooth()

# Thin fume rising from the pool.
bpy.ops.mesh.primitive_cube_add(location=P(x - 0.05, 1.5, 0))
fume = bpy.context.object
fume.scale = (0.4, 0.4, 0.58)
m = bpy.data.materials.new('fume'); m.use_nodes = True
nodes, links = m.node_tree.nodes, m.node_tree.links
nodes.remove(nodes['Principled BSDF'])
volume = nodes.new('ShaderNodeVolumePrincipled')
volume.inputs['Color'].default_value = (0.75, 0.77, 0.8, 1)
coords = nodes.new('ShaderNodeTexCoord')
noise = nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 2.6; noise.inputs['Detail'].default_value = 8
length = nodes.new('ShaderNodeVectorMath'); length.operation = 'LENGTH'
squash = nodes.new('ShaderNodeVectorMath'); squash.operation = 'MULTIPLY'; squash.inputs[1].default_value = (1.7, 1.7, 0.9)
fall = nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 1; fall.inputs['From Max'].default_value = 0.2
wisp = nodes.new('ShaderNodeMapRange'); wisp.inputs['From Min'].default_value = 0.47; wisp.inputs['From Max'].default_value = 0.72; wisp.inputs['To Max'].default_value = 1.1
density = nodes.new('ShaderNodeMath'); density.operation = 'MULTIPLY'
links.new(coords.outputs['Object'], noise.inputs['Vector'])
links.new(coords.outputs['Object'], squash.inputs[0])
links.new(squash.outputs[0], length.inputs[0])
links.new(length.outputs['Value'], fall.inputs['Value'])
links.new(noise.outputs['Fac'], wisp.inputs['Value'])
links.new(fall.outputs['Result'], density.inputs[0])
links.new(wisp.outputs['Result'], density.inputs[1])
links.new(density.outputs[0], volume.inputs['Density'])
links.new(volume.outputs[0], nodes['Material Output'].inputs['Volume'])
fume.data.materials.append(m)

def light(kind, at, energy, color, size=1.0, target=None):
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

# The arc is the key light; the workshop stays dim so it reads as welding.
light('POINT', (x, tip + 0.05, 0.02), 75, (0.5, 0.72, 1.0), 0.012)
light('POINT', (x - 0.14, tip + 0.04, 0.05), 9, (1.0, 0.4, 0.08), 0.03)
light('AREA', (-3, 4.2, 3), 150, (1.0, 0.86, 0.7), 2.2, (0, 1, 0))
light('AREA', (4, 3.2, 1.5), 60, (0.55, 0.68, 1.0), 1.5, (1, 1, 0))
light('AREA', (0, 3.4, -3), 55, (1.0, 0.95, 0.9), 5, (0, 0, -1))
world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.015, 0.022, 1)

cam = bpy.data.cameras.new('cam'); cam.lens = 58
cam.dof.use_dof = True; cam.dof.aperture_fstop = 4.0
cam.dof.focus_distance = (P(*origin) - P(3.1, 1.95, 3.7)).length
o = bpy.data.objects.new('cam', cam); scene.collection.objects.link(o); scene.camera = o
o.location = P(3.1, 1.95, 3.7)
o.rotation_euler = (P(0.25, 1.12, 0) - o.location).to_track_quat('-Z', 'Y').to_euler()

scene.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
scene.cycles.samples = 384
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 3840, 2160
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.filepath = OUT
start = time.time()
bpy.ops.render.render(write_still=True)
print('rendered in', round(time.time() - start, 1), 's')
