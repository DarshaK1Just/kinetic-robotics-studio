# Scene factory: one recipe per application, one hero picture each.
#   blender -b -P tools/factory.py -- out_dir preview|final [name,name]
import bpy, bmesh, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE + '/../..'
args = sys.argv[sys.argv.index('--') + 1:]
OUT, MODE, ONLY = args[0], args[1], args[2].split(',') if len(args) > 2 else None
dog = open(HERE + '/film_dog.py').read()
# Share the film's maths, material and geometry helpers.
exec('def P(' + dog.split('def P(')[1].split('# ---- The robot')[0])
exec('def link(o):' + dog.split('def link(o):')[1].split('concrete = material(')[0])
ASSETS = ROOT + '/assets/polyhaven'
SHOULDER, UPPER, FORE, FLANGE, LEG = 1.044, 1.218, 1.16, 0.365, 0.38

def palette():
    global M, scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    M = dict(
        orange=material('orange', (0.9, 0.16, 0.008), 0.3, 0.2, grain=0.14),
        black=material('black', (0.012, 0.013, 0.016), 0.45, 0.3, grain=0.5),
        white=material('white', (0.72, 0.74, 0.77), 0.35, 0.1, grain=0.05),
        steel=material('steel', (0.42, 0.45, 0.49), 0.3, 0.9, grain=0.25, scale=30),
        rubber=material('rubber', (0.008, 0.008, 0.009), 0.85, grain=0.6, scale=60),
        glow=material('glow', (1, 0.3, 0.05), 0.5, 0, (1, 0.3, 0.05), 5),
        yellow=material('yellow', (0.9, 0.45, 0.01), 0.45, 0.15, grain=0.1),
        visor=material('visor', (0.004, 0.006, 0.01), 0.05, 0.8),
        concrete=material('concrete', (0.34, 0.32, 0.29), 0.8, grain=0.3, scale=5),
        rust=material('rust', (0.17, 0.065, 0.028), 0.65, 0.7, grain=0.5, scale=40),
        cast=material('cast', (0.06, 0.068, 0.08), 0.5, 0.75, grain=0.3, scale=20),
        dirt=material('dirt', (0.13, 0.095, 0.062), 0.95, grain=0.6, scale=3),
        rock=material('rock', (0.1, 0.085, 0.07), 0.9, grain=0.7, scale=2.5),
        rubble=material('rubble', (0.17, 0.155, 0.135), 0.92, grain=0.65, scale=9),
        porcelain=material('porcelain', (0.22, 0.09, 0.05), 0.15, grain=0.1),
        cell=material('cell', (0.005, 0.012, 0.045), 0.08, 0.6, grain=0.2, scale=50),
        card=material('card', (0.36, 0.23, 0.11), 0.75, grain=0.18, scale=12),
        paint=material('paint', (0.02, 0.09, 0.3), 0.12, 0.5),
        glass=material('glass', (0.05, 0.09, 0.09), 0.02, 0.9),
        pcb=material('pcb', (0.006, 0.09, 0.035), 0.3, 0.2, grain=0.2, scale=90),
        copper=material('copper', (0.62, 0.27, 0.1), 0.28, 1, grain=0.1),
    )

def glow(color, strength):
    return material('e', (0, 0, 0), 1, 0, color, strength)

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def prop(name, at, turn=0.0, size=1.0):
    """A photographed-and-scanned object from Poly Haven (CC0)."""
    new = load(f'{ASSETS}/{name}/model.gltf')
    holder = link(bpy.data.objects.new(name, None))
    for o in new:
        if o.parent not in new:
            o.parent = holder
    holder.location, holder.rotation_euler, holder.scale = P(*at), (0, 0, turn), (size,) * 3
    return holder

def robot(kind):
    new = load(f'{ROOT}/assets/robots/{kind}.glb')
    for o in new:
        if o.type == 'MESH':
            o.data.materials[0] = M[o.data.materials[0].name.split('.')[0]]
    parts = {o.name.split('.')[0]: o for o in new if o.type == 'EMPTY'}
    for o in parts.values():
        o.rotation_mode = 'XYZ'
    return parts

def arm(target):
    """Put the arm's tool flange at a point, tool pointing down. Returns the tool holder."""
    p = robot('arm')
    for child, parent, up in (('yaw', 'base', 0), ('shoulder', 'yaw', SHOULDER), ('elbow', 'shoulder', UPPER), ('wrist', 'elbow', FORE)):
        p[child].parent, p[child].location = p[parent], (0, 0, up)
    x, y, z = target
    r, dy = math.hypot(x, z), y + FLANGE - SHOULDER
    bend = math.acos(max(-1, min(1, (r * r + dy * dy - UPPER ** 2 - FORE ** 2) / (2 * UPPER * FORE))))
    lean = math.atan2(r, dy) - math.atan2(FORE * math.sin(bend), UPPER + FORE * math.cos(bend))
    p['yaw'].rotation_euler = (0, 0, math.atan2(-z, x))
    p['shoulder'].rotation_euler = (0, lean, 0)
    p['elbow'].rotation_euler = (0, bend, 0)
    p['wrist'].rotation_euler = (0, math.pi - lean - bend, 0)

def quad(x=0.0, z=0.0, heading=0.0, phase=0.15, ground=0.0, pitch=0.0):
    p = robot('quad')
    root = p['body']
    root.location, root.rotation_euler = P(x, 0.62 + ground, z), (0, pitch, heading)
    for name, lx, lz, off in (('FL', 0.33, -0.2, 0), ('FR', 0.33, 0.2, 0.5), ('RL', -0.33, -0.2, 0.5), ('RR', -0.33, 0.2, 0)):
        thigh, calf = p['thigh_' + name], p['calf_' + name]
        thigh.parent, calf.parent = root, thigh
        thigh.location, calf.location = P(lx, 0, lz + math.copysign(0.06, lz)), (0, 0, -LEG)
        u = (phase + off) % 1
        fx = 0.1 * math.cos(u * math.tau)
        h = 0.62 - 0.044 - max(0, math.sin(u * math.tau)) * 0.09
        bend = math.acos(min(0.999, math.hypot(fx, h) / (2 * LEG)))
        thigh.rotation_euler = (0, math.atan2(-fx, h) + bend, 0)
        calf.rotation_euler = (0, -2 * bend, 0)

# ---- Light and setting ----
def floor_texture(tint=1.0):
    m = material('floor', (0.25, 0.23, 0.2), 0.45)
    nodes, links = m.node_tree.nodes, m.node_tree.links
    geo = nodes.new('ShaderNodeNewGeometry')
    size = nodes.new('ShaderNodeVectorMath'); size.operation = 'SCALE'; size.inputs['Scale'].default_value = 0.33
    links.new(geo.outputs['Position'], size.inputs[0])
    for file, socket in (('color', 'Base Color'), ('rough', 'Roughness')):
        img = nodes.new('ShaderNodeTexImage')
        img.image = bpy.data.images.load(f'{ASSETS}/concrete_floor_worn_001/{file}.jpg')
        if file == 'rough':
            img.image.colorspace_settings.name = 'Non-Color'
        links.new(size.outputs[0], img.inputs['Vector'])
        links.new(img.outputs['Color'], nodes['Principled BSDF'].inputs[socket])
    return m

def ground(mat, y=0.0):
    return box(mat, (120, 0.2, 120), (0, y - 0.1, 0), 0)

def hdri(name, strength, turn=0.0):
    """A real photographed room as light and background."""
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    env = nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{ASSETS}/{name}/env.hdr')
    coords, spin = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeMapping')
    spin.inputs['Rotation'].default_value = (0, 0, turn)
    links.new(coords.outputs['Generated'], spin.inputs['Vector'])
    links.new(spin.outputs['Vector'], env.inputs['Vector'])
    links.new(env.outputs['Color'], nodes['Background'].inputs['Color'])
    nodes['Background'].inputs['Strength'].default_value = strength

def sky(horizon, zenith, strength=0.8):
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    coords, split, ramp = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeSeparateXYZ'), nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*horizon, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.45, (*zenith, 1)
    links.new(coords.outputs['Generated'], split.inputs[0])
    links.new(split.outputs['Z'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], nodes['Background'].inputs['Color'])
    nodes['Background'].inputs['Strength'].default_value = strength

def sun(direction, energy, color, angle=1.0):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy, l.color, l.angle = energy, color, math.radians(angle)
    o = link(bpy.data.objects.new('sun', l))
    o.rotation_euler = (-P(*direction)).to_track_quat('-Z', 'Y').to_euler()

def lamp(at, energy, color, size=1.0, look=(0, 0.8, 0), kind='AREA'):
    l = bpy.data.lights.new('l', kind); l.energy, l.color = energy, color
    if kind == 'AREA':
        l.size = size
    elif kind == 'SPOT':
        l.spot_size, l.spot_blend, l.shadow_soft_size = math.radians(size), 0.5, 0.03
    else:
        l.shadow_soft_size = size
    o = link(bpy.data.objects.new('l', l)); o.location = P(*at)
    o.rotation_euler = (P(*look) - o.location).to_track_quat('-Z', 'Y').to_euler()

def ball(mat, at, r, squash=1.0, sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    mesh = bpy.data.meshes.new('s'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(mat)
    o = link(bpy.data.objects.new('s', mesh)); o.location = P(*at); o.scale.z = squash
    return o

def cloud(mat, centre, spread, count, size):
    for i in range(count):
        ball(mat, tuple(c + random.gauss(0, s) for c, s in zip(centre, spread)), size * random.uniform(0.3, 1), 1, 1)

def chunk(mat, at, size, rough=0.28):
    """A broken lump: a cube with every corner and face knocked about."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    for v in bm.verts:
        v.co = [(v.co[k] + random.uniform(-rough, rough) * 0.5) * size[(0, 2, 1)[k]] for k in range(3)]
    mesh = bpy.data.meshes.new('c'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(mat)
    o = link(bpy.data.objects.new('c', mesh)); o.location = P(*at)
    o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6))
    mod = o.modifiers.new('bevel', 'BEVEL'); mod.width, mod.segments, mod.limit_method = min(size) * 0.08, 2, 'ANGLE'
    return o

def haze(at, size, density, color=(0.8, 0.84, 0.9), wisps=3.0):
    """Real volumetric smoke, steam or dust with soft broken edges."""
    m = bpy.data.materials.new('haze'); m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.remove(nodes['Principled BSDF'])
    vol = nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (*color, 1)
    coords, noise = nodes.new('ShaderNodeTexCoord'), nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value, noise.inputs['Detail'].default_value = wisps, 6
    length = nodes.new('ShaderNodeVectorMath'); length.operation = 'LENGTH'
    edge = nodes.new('ShaderNodeMapRange')
    edge.inputs['From Min'].default_value, edge.inputs['From Max'].default_value = 0.5, 0.12
    thick = nodes.new('ShaderNodeMapRange')
    thick.inputs['From Min'].default_value, thick.inputs['From Max'].default_value = 0.46, 0.68
    thick.inputs['To Max'].default_value = density
    mul = nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    links.new(coords.outputs['Object'], length.inputs[0])
    links.new(length.outputs['Value'], edge.inputs['Value'])
    links.new(coords.outputs['Object'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], thick.inputs['Value'])
    links.new(thick.outputs['Result'], mul.inputs[0])
    links.new(edge.outputs['Result'], mul.inputs[1])
    links.new(mul.outputs[0], vol.inputs['Density'])
    links.new(vol.outputs['Volume'], nodes['Material Output'].inputs['Volume'])
    o = box(m, (1, 1, 1), at, 0)
    o.scale = (size[0], size[2], size[1])

def sparks(origin, direction, count, reach=0.5):
    hot = (glow((1, 0.8, 0.45), 45), glow((1, 0.4, 0.06), 22), glow((1, 0.14, 0.01), 9))
    for i in range(count):
        d = Vector([direction[k] + random.gauss(0, 0.45) for k in range(3)]).normalized()
        far = random.random() ** 2 * reach
        drop = lambda s: (origin[0] + d.x * s, origin[1] + d.y * s - s * s * 0.8, origin[2] + d.z * s)
        rod(hot[min(2, int(far / reach * 3))], drop(far), drop(far + 0.015 + random.random() * 0.06), 0.0011)

# ---- Arm applications ----
def work_table(x, top=0.8, w=1.2, d=0.9):
    box(M['cast'], (w, 0.08, d), (x, top - 0.04, 0), 0.012)
    for dx in (-w / 2 + 0.07, w / 2 - 0.07):
        for dz in (-d / 2 + 0.07, d / 2 - 0.07):
            box(M['black'], (0.09, top - 0.08, 0.09), (x + dx, (top - 0.08) / 2, dz), 0.012)

def hall(turn=2.2):
    ground(floor_texture())
    hdri('empty_warehouse_01', 0.75, turn)
    lamp((-2.5, 4, 2.5), 160, (1.0, 0.88, 0.72), 2)
    lamp((3.5, 2.8, -1), 110, (0.6, 0.74, 1.0), 1.5)
    for z in (-1.5, 1.5):
        box(M['yellow'], (5, 0.006, 0.06), (0.6, 0.004, z), 0)
    prop('steel_frame_shelves_01', (-2.6, 0, -2.4), 0.3, 0.1)
    prop('Barrel_01', (3.4, 0, -1.9), 0.8)
    prop('metal_tool_chest', (-2.9, 0, 0.4), 1.4)

def palletising():
    hall(1.0)
    at = (1.5, 1.52, 0.25)
    arm(at)
    box(M['black'], (0.34, 0.08, 0.34), (at[0], at[1] - 0.06, at[2]))
    box(M['card'], (0.46, 0.3, 0.4), (at[0], at[1] - 0.26, at[2]), 0.008)
    box(M['card'], (0.47, 0.02, 0.07), (at[0], at[1] - 0.108, at[2]), 0.002)
    for i in range(5):
        box(M['card'], (1.3, 0.03, 0.16), (1.5, 0.14, -0.5 + i * 0.25), 0.004)
    for row in range(2):
        for i in range(3):
            for j in range(2):
                if not (row == 1 and i == 2):
                    bx, by, bz, spin = 1.08 + i * 0.42, 0.31 + row * 0.31, -0.24 + j * 0.46, random.uniform(-0.03, 0.03)
                    box(M['card'], (0.4, 0.3, 0.44), (bx, by, bz), 0.01, spin)
                    box(M['porcelain'], (0.405, 0.004, 0.06), (bx, by + 0.151, bz), 0, spin)
                    box(M['white'], (0.11, 0.07, 0.003), (bx, by + 0.03, bz + 0.222), 0, spin)
    return (4.3, 2.1, 3.9), (0.85, 1.25, 0), 45, 4.5

def grinding():
    hall(3.4)
    work_table(1.35)
    box(M['steel'], (0.7, 0.14, 0.36), (1.35, 0.87, 0), 0.03)
    at = (1.3, 1.25, 0)
    arm(at)
    rod(M['cast'], (1.3, 1.25, 0), (1.3, 1.13, 0), 0.06)
    rod(M['black'], (1.3, 1.1, -0.085), (1.3, 1.1, 0.03), 0.055)
    rod(M['cast'], (1.3, 1.06, 0.035), (1.3, 1.06, 0.075), 0.12)
    rod(material('disc', (0.09, 0.075, 0.07), 0.95, grain=0.8, scale=220), (1.3, 1.06, 0.05), (1.3, 1.06, 0.062), 0.135)
    rod(M['steel'], (1.3, 1.06, 0.06), (1.3, 1.06, 0.085), 0.03)
    for o in scene.collection.objects:
        if o.type == 'CURVE':
            o.data.bevel_resolution = 14
    for i in range(6):
        k = i * math.tau / 6
        rod(M['black'], (1.3 + 0.05 * math.cos(k), 1.06 + 0.05 * math.sin(k), 0.06), (1.3 + 0.05 * math.cos(k), 1.06 + 0.05 * math.sin(k), 0.066), 0.007)
    sparks((1.38, 0.945, 0), (1, 0.25, 0.2), 500, 1.3)
    lamp((1.42, 1.0, 0.05), 9, (1.0, 0.5, 0.12), 0.05, (1.3, 0.8, 0), 'POINT')
    return (2.9, 1.65, 2.9), (0.95, 1.18, 0), 52, 3.5

def painting():
    hall(5.0)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=80, y_segments=60, size=0.5)
    for v in bm.verts:
        u, w = v.co.x * 2, v.co.y * 2
        crease = 0.035 * math.exp(-((abs(w) - 0.55) / 0.09) ** 2)
        v.co = (u * 0.92 * (1 - 0.1 * w * w * (u > 0)), w * 0.68, 0.93 - u * u * 0.2 - w ** 4 * 0.1 + crease)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new('hood'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(M['paint'])
    hood = link(bpy.data.objects.new('hood', mesh)); hood.location = (1.55, 0, 0)
    mod = hood.modifiers.new('t', 'SOLIDIFY'); mod.thickness = 0.012
    for x in (0.85, 2.25):
        rod(M['steel'], (x, 0, 0), (x, 0.8, 0), 0.03)
    at = (1.4, 1.55, 0.1)
    arm(at)
    rod(M['steel'], at, (1.4, 1.4, 0.1), 0.05)
    rod(M['cast'], (1.4, 1.4, 0.1), (1.48, 1.32, 0.1), 0.035)
    mist = material('mist', (0.05, 0.2, 0.55), 0.3, 0.2, (0.08, 0.28, 0.8), 0.5)
    for i in range(2600):
        s = random.random() ** 0.7 * 0.36
        ball(mist, (1.48 + s * 0.35 + random.gauss(0, s * 0.3), 1.32 - s, 0.1 + random.gauss(0, s * 0.45)), 0.0025, 1, 1)
    return (3.9, 2.2, 3.3), (0.95, 1.22, 0), 48, 4.5

def tending():
    hall(0.2)
    box(M['white'], (1.3, 1.9, 1.1), (2.35, 0.95, -0.1), 0.05)
    box(M['black'], (0.08, 0.85, 0.75), (1.7, 1.2, -0.05), 0.02)
    box(M['cast'], (1.36, 0.22, 1.16), (2.35, 0.11, -0.1), 0.02)
    box(M['orange'], (1.31, 0.09, 1.11), (2.35, 1.86, -0.1), 0.012)
    for z in (-0.46, 0.36):
        box(M['steel'], (0.05, 0.97, 0.05), (1.665, 1.2, z), 0.008)
    for y in (0.72, 1.68):
        box(M['steel'], (0.05, 0.05, 0.87), (1.665, y, -0.05), 0.008)
    rod(M['steel'], (1.63, 1.0, 0.31), (1.63, 1.4, 0.31), 0.012)
    for i in range(9):
        box(M['black'], (0.012, 0.012, 0.5), (1.695, 0.34 + i * 0.035, -0.1), 0.002)
    for i, c in enumerate(((0.05, 0.9, 0.15), (1, 0.55, 0.02), (1, 0.05, 0.02))):
        rod(glow(c, 4 if i == 0 else 0.4), (2.0, 1.93 + i * 0.07, 0.25), (2.0, 1.98 + i * 0.07, 0.25), 0.035)
    box(M['glass'], (0.02, 0.6, 0.3), (1.69, 1.28, 0.42), 0.01)
    box(glow((0.1, 0.65, 0.9), 2.5), (0.02, 0.2, 0.22), (1.68, 1.45, 0.52), 0.004)
    rod(M['steel'], (1.75, 1.05, -0.1), (1.55, 1.05, -0.1), 0.16)
    rod(M['cast'], (1.56, 1.05, -0.1), (1.48, 1.05, -0.1), 0.05)
    at = (1.3, 1.35, -0.1)
    arm(at)
    rod(M['cast'], at, (1.3, 1.24, -0.1), 0.07)
    for dx in (-0.075, 0.075):
        box(M['steel'], (0.03, 0.2, 0.06), (1.3 + dx, 1.14, -0.1), 0.006)
    rod(M['copper'], (1.23, 1.07, -0.1), (1.37, 1.07, -0.1), 0.055)
    return (-0.4, 2.0, 4.3), (1.2, 1.15, 0), 50, 4.5

def bonding():
    hall(4.0)
    work_table(1.4, 0.8, 1.3, 1.0)
    box(M['glass'], (1.05, 0.018, 0.75), (1.4, 0.815, 0), 0.004)
    bead = material('bead', (0.01, 0.01, 0.012), 0.12, 0.1)
    path = [(0.95, 0.832, -0.3), (1.85, 0.832, -0.3), (1.85, 0.832, 0.3), (1.35, 0.832, 0.3)]
    for a, b in zip(path, path[1:]):
        rod(bead, a, b, 0.012)
    at = (1.35, 1.1, 0.3)
    arm(at)
    rod(M['steel'], at, (1.35, 0.97, 0.3), 0.05)
    rod(M['orange'], (1.35, 0.97, 0.3), (1.35, 0.9, 0.3), 0.032)
    rod(M['copper'], (1.35, 0.9, 0.3), (1.35, 0.835, 0.3), 0.008)
    return (2.6, 1.4, 1.7), (1.33, 0.95, 0.15), 65, 2.8

def electronics():
    hall(2.8)
    work_table(1.3, 0.86, 1.0, 0.8)
    box(M['pcb'], (0.62, 0.018, 0.44), (1.3, 0.877, 0), 0.002)
    for i in range(190):
        x, z = 1.03 + (i % 16) * 0.036 + random.uniform(-0.004, 0.004), -0.19 + (i // 16) * 0.034
        if any((i - c) % 16 in (1, 15) or i - c in (16, -16, 15, 17, -15, -17) for c in range(0, 190, 45)):
            continue
        if i % 45 == 0:
            box(M['black'], (0.06, 0.018, 0.06), (x, 0.893, z), 0.003)
        elif i % 3 == 0:
            rod(M['steel'], (x, 0.886, z), (x, 0.915, z), 0.01)
        else:
            box(M['cast'] if i % 2 else M['copper'], (0.018, 0.008, 0.01), (x, 0.89, z), 0.001)
    for i in range(70):
        box(M['copper'], (0.002, 0.0005, random.uniform(0.04, 0.16)), (1.02 + i * 0.008, 0.8866, random.uniform(-0.1, 0.1)), 0)
    at = (1.28, 1.14, 0.02)
    arm(at)
    rod(M['white'], at, (1.28, 1.03, 0.02), 0.045)
    rod(M['steel'], (1.28, 1.03, 0.02), (1.28, 0.93, 0.02), 0.008)
    box(M['black'], (0.07, 0.012, 0.07), (1.28, 0.924, 0.02), 0.002)
    return (2.25, 1.4, 1.0), (1.25, 0.99, 0), 65, 2.8

# ---- Walking-robot applications ----
def substation():
    ground(M['dirt'])
    sky((0.03, 0.06, 0.12), (0.002, 0.004, 0.015), 1.0)
    for i in range(2600):
        ball(M['concrete'], (random.uniform(-5, 5), 0.006, random.uniform(-4, 3)), random.uniform(0.006, 0.022), 0.6, 1)
    for x in (-3, 0.2, 3.4):
        box(M['cast'], (1.9, 1.5, 1.2), (x, 0.9, -3), 0.05)
        for i in range(13):
            box(M['cast'], (0.05, 1.2, 0.28), (x - 0.8 + i * 0.133, 0.9, -2.3), 0.01)
        for dx in (-0.6, 0, 0.6):
            for i in range(9):
                rod(M['porcelain'], (x + dx, 1.7 + i * 0.1, -3), (x + dx, 1.74 + i * 0.1, -3), 0.11 - i * 0.004)
            rod(M['copper'], (x + dx, 1.65, -3), (x + dx, 2.75, -3), 0.025)
            rod(M['steel'], (x + dx, 2.75, -3), (x + dx + 0.3, 3.3, -6), 0.01)
    for x in range(-7, 8):
        rod(M['steel'], (x * 0.9, 0, -4.6), (x * 0.9, 2.1, -4.6), 0.02)
    for y in (0.4, 0.9, 1.4, 1.9):
        rod(M['steel'], (-6.3, y, -4.6), (6.3, y, -4.6), 0.008)
    quad(0, 0, 0.35, 0.12)
    lamp((0, 3.2, -4.0), 260, (0.5, 0.7, 1.0), 4, (0, 1, -2.5))
    for x in (-4, 4):
        lamp((x, 4.5, -1), 650, (1.0, 0.62, 0.25), 0.25, (x * 0.4, 0, -2), 'POINT')
        box(M['steel'], (0.09, 4.6, 0.09), (x * 1.04, 2.3, -1.05), 0.01)
    lamp((1.5, 2.5, 2.5), 110, (0.55, 0.7, 1.0), 2, (0, 0.6, 0))
    lamp((0.75, 0.75, 0.25), 60, (0.8, 0.9, 1.0), 55, (1.5, 0.9, -3), 'SPOT')
    return (2.4, 1.0, 2.4), (0.1, 0.75, -0.5), 42, 3.2

def rockwall(x, z, turn, w, h):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=90, y_segments=70, size=0.5)
    for v in bm.verts:
        a, b = v.co.x * w, v.co.y * h
        depth = sum(math.sin(a * f + math.cos(b * f * 1.3)) * math.cos(b * f * 0.9) / f for f in (1.1, 2.7, 6.3, 13)) * 0.45
        v.co = (a, depth + random.uniform(-0.02, 0.02), b + h / 2)
    mesh = bpy.data.meshes.new('rock'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(M['rock'])
    o = link(bpy.data.objects.new('rock', mesh)); o.location = P(x, 0, z); o.rotation_euler = (0, 0, turn)

def mine():
    ground(M['dirt'])
    sky((0.001, 0.001, 0.001), (0, 0, 0), 1.0)
    rockwall(0, -1.9, 0, 16, 4.2)
    rockwall(0, 2.9, 0, 16, 4.2)
    rockwall(6, 0, math.pi / 2, 6, 4.2)
    for i in range(1500):
        ball(M['rock'], (random.uniform(-4, 5), 0.01, random.uniform(-1.8, 2.6)), random.random() ** 3 * 0.09 + 0.008, 0.6, 1)
    for x in (-1.5, 1.8, 4.6):
        rod(M['rust'], (x, 0, -1.4), (x, 2.5, -1.4), 0.07)
        rod(M['rust'], (x, 2.5, -1.4), (x, 2.5, 2), 0.06)
    quad(0, 0.2, -0.25, 0.3)
    lamp((0.65, 0.73, 0.06), 520, (0.85, 0.93, 1.0), 72, (4, 0.4, -0.8), 'SPOT')
    lamp((-2.2, 2.2, 1.6), 120, (1.0, 0.55, 0.2), 0.8, (0, 0.5, 0))
    lamp((3.2, 1.6, 1.8), 30, (0.35, 0.55, 1.0), 1, (0, 0.6, -1))
    haze((2.1, 0.8, 0.1), (3.2, 1.7, 2.0), 0.35)
    lamp((0.5, 1.9, 2.2), 45, (0.8, 0.85, 1.0), 1.2, (0.2, 0.6, 0))
    return (-2.1, 1.05, 1.9), (0.55, 0.65, -0.1), 38, 2.8

def plant():
    ground(floor_texture())
    hdri('empty_warehouse_01', 0.35, 1.7)
    for x in (-2.6, 0.4, 3.2):
        prop('modular_industrial_pipes_01', (x, 0.32, -1.7), 0, 1)
    for y, r, m in ((2.5, 0.17, 'white'), (2.95, 0.11, 'yellow')):
        rod(M[m], (-6, y, -2.1), (6, y, -2.1), r)
        for x in range(-5, 6, 2):
            rod(M['steel'], (x, y, -2.1), (x + 0.06, y, -2.1), r * 1.18)
    prop('Barrel_01', (2.6, 0, -0.9), 2.0)
    for x in (-2.6, 0.4, 3.2):
        box(M['concrete'], (2.2, 0.3, 0.5), (x, 0.15, -1.78), 0.02)
        box(M['yellow'], (2.22, 0.06, 0.52), (x, 0.3, -1.78), 0.006)
    quad(-0.1, 0.1, 0.15, 0.4, 0, -0.12)
    lamp((-2, 3, 2), 130, (1.0, 0.75, 0.48), 1.2)
    lamp((3, 2.5, -0.5), 90, (0.4, 0.65, 1.0), 1.0)
    haze((0.95, 1.75, -1.45), (0.8, 1.5, 0.6), 28, wisps=3)
    return (1.9, 0.95, 2.6), (0.05, 0.85, -0.5), 45, 2.8

def rubble():
    ground(M['dirt'])
    sky((0.23, 0.17, 0.12), (0.06, 0.07, 0.09), 0.9)
    for i in range(620):
        x, z = random.uniform(-6, 6), random.uniform(-5, 2.8)
        if abs(x) < 0.9 and abs(z) < 0.7:
            continue
        s = random.random() ** 2 * 0.75 + 0.04
        chunk(M['rubble'], (x, s * 0.18 + max(0, -z - 2) * 0.25 * random.random(), z), (s * random.uniform(0.7, 1.8), s * random.uniform(0.35, 0.75), s * random.uniform(0.6, 1.2)), 0.2)
        if i % 6 == 0:
            rod(M['rust'], (x, s * 0.3, z), (x + random.uniform(-0.6, 0.6), s * 0.3 + random.random(), z + random.uniform(-0.6, 0.6)), 0.011)
    for x, h in ((-4, 3.4), (-1.2, 2.2), (3.4, 4.1)):
        box(M['concrete'], (0.4, h, 0.4), (x, h / 2, -4.4), 0.04, random.random())
        box(M['concrete'], (2.6, 0.22, 1.4), (x + 0.9, h - 0.2, -4.6), 0.03).rotation_euler = (0, 0.22, 0.1)
    quad(0, 0, 0.5, 0.2, 0.02, -0.06)
    sun((4.5, 2.0, 2.4), 7.0, (1.0, 0.68, 0.4), 2)
    lamp((0.75, 0.78, -0.3), 45, (0.85, 0.93, 1.0), 60, (2.5, 0.1, -1.5), 'SPOT')
    haze((-0.5, 1.1, -2.6), (7, 2.6, 2.4), 0.4, (0.75, 0.62, 0.5), 2.5)
    for i in range(900):
        chunk(M['concrete'], (random.uniform(-3, 3), 0.012, random.uniform(-1.5, 2.5)), (random.uniform(0.015, 0.06),) * 3)
    return (2.7, 1.25, 2.5), (-0.1, 0.65, -0.5), 40, 3.2

def warehouse():
    ground(floor_texture())
    hdri('empty_warehouse_01', 0.22, 4.4)
    for row, z in ((0, -1.9), (1, 2.9)):
        for i in range(-2, 7):
            x = i * 1.55
            for dx in (-0.72, 0.72):
                for dz in (-0.3, 0.3):
                    box(M['paint'], (0.05, 2.9, 0.05), (x + dx, 1.45, z + dz), 0.006)
            for level, y in enumerate((0.12, 1.05, 1.98, 2.9)):
                box(M['orange'], (1.5, 0.07, 0.05), (x, y, z + (0.3 if z < 0 else -0.3)), 0.006)
                box(M['steel'], (1.46, 0.02, 0.6), (x, y + 0.02, z), 0.003)
                used = -0.65
                while level < 3 and used < 0.45:
                    w, h = random.uniform(0.22, 0.46), random.uniform(0.22, 0.6)
                    box(M['card'], (w, h, random.uniform(0.34, 0.52)), (x + used + w / 2, y + 0.04 + h / 2, z), 0.01, random.uniform(-0.08, 0.08))
                    box(M['white'], (0.09, 0.06, 0.004), (x + used + w / 2, y + h / 2, z + (0.28 if z < 0 else -0.28)), 0)
                    used += w + 0.04
    for i in range(6):
        box(M['white'], (0.9, 0.03, 0.1), (-2 + i * 2.2, 3.5, 0.4), 0.01)
        lamp((-2 + i * 2.2, 3.4, 0.4), 45, (0.85, 0.92, 1.0), 0.8, (-2 + i * 2.2, 0, 0.4))
    for z in (-0.9, 1.9):
        box(M['yellow'], (14, 0.006, 0.07), (3, 0.004, z), 0)
    quad(0, 0.35, -0.12, 0.1)
    return (2.5, 0.95, 2.0), (-0.15, 0.62, 0.15), 40, 3.2

def solar():
    ground(M['dirt'])
    sky((0.95, 0.46, 0.18), (0.06, 0.14, 0.34), 0.85)
    for row in range(9):
        z = -1.9 - row * 2.6 if row < 7 else 2.6 + (row - 7) * 2.6
        for i in range(-5, 12):
            x = i * 1.32
            panel = box(M['cell'], (1.26, 0.05, 1.1), (x, 0.95, z), 0.006)
            panel.rotation_euler = (math.radians(28), 0, 0)
            for k in (-0.31, 0, 0.31):
                line = box(M['steel'], (0.008, 0.004, 1.08), (x + k, 0.978, z), 0)
                line.rotation_euler = (math.radians(28), 0, 0)
            rod(M['steel'], (x, 0, z), (x, 0.93, z), 0.03)
    for i in range(2400):
        x, z = random.uniform(-4, 5), random.uniform(-1.4, 2.0)
        rod(material('grass', (0.16, 0.14, 0.035), 0.8) if i == 0 else bpy.data.materials['grass'],
            (x, 0, z), (x + random.uniform(-0.04, 0.04), random.uniform(0.04, 0.13), z + random.uniform(-0.04, 0.04)), 0.0025)
    quad(0, 0.2, 0.2, 0.35)
    sun((3.5, 1.4, 3.0), 6.0, (1.0, 0.58, 0.26), 1.5)
    lamp((3, 2.5, 2.5), 40, (0.55, 0.7, 1.0), 2, (0, 0.6, 0))
    return (2.3, 0.85, 2.5), (-0.1, 0.62, 0), 42, 3.2

RECIPES = [palletising, grinding, painting, tending, bonding, electronics,
           substation, mine, plant, rubble, warehouse, solar]

for number, recipe in enumerate(RECIPES):
    if ONLY and recipe.__name__ not in ONLY:
        continue
    random.seed(number + 5)
    palette()
    at, look, lens, stop = recipe()
    cam = bpy.data.cameras.new('cam'); cam.lens = lens
    cam.dof.use_dof, cam.dof.aperture_fstop = True, stop
    camera = link(bpy.data.objects.new('cam', cam)); scene.camera = camera
    camera.location = P(*at)
    camera.rotation_euler = (P(*look) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    cam.dof.focus_distance = (P(*look) - camera.location).length
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    scene.cycles.device = 'GPU'
    preview = MODE == 'preview'
    scene.cycles.samples = 32 if preview else 256
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = (640, 360) if preview else (2560, 1440)
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.render.filepath = os.path.join(OUT, recipe.__name__ + '.png')
    bpy.ops.render.render(write_still=True)
    print('done', recipe.__name__, flush=True)
