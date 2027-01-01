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

def load_file(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

def prop(name, at, turn=0.0, size=1.0):
    """A photographed-and-scanned object from Poly Haven (CC0)."""
    new = load_file(f'{ASSETS}/{name}/model.gltf')
    holder = link(bpy.data.objects.new(name, None))
    for o in new:
        if o.parent not in new:
            o.parent = holder
    holder.location, holder.rotation_euler, holder.scale = P(*at), (0, 0, turn), (size,) * 3
    return holder

def robot(kind):
    new = load_file(f'{ROOT}/assets/robots/{kind}.glb')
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

# ---- Mobile-robot and drone helpers ----
def paint_meshes(new):
    for o in new:
        if o.type == 'MESH':
            o.data.materials[0] = M[o.data.materials[0].name.split('.')[0]]
    return {o.name.split('.')[0]: o for o in new if o.type == 'EMPTY'}

def copy_part(part, parent=None):
    holder = link(bpy.data.objects.new(part.name + '_c', None))
    for child in part.children:
        c = link(child.copy())
        c.parent = holder
    holder.parent = parent
    return holder

def rover(x=0.0, z=0.0, heading=0.0, load=None):
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/rover.glb'))
    root = link(bpy.data.objects.new('rover', None))
    root.location, root.rotation_euler = P(x, 0, z), (0, 0, heading)
    p['body'].parent, p['body'].location = root, P(0, 0.083, 0)
    p['arches'].parent = root
    for i, (wx, wz) in enumerate(((-0.34, -0.383), (-0.34, 0.383), (0.34, -0.383), (0.34, 0.383))):
        w = p['wheel'] if i == 0 else copy_part(p['wheel'])
        w.parent, w.location = root, P(wx, 0.151, wz)
        w.rotation_mode, w.rotation_euler = 'XYZ', (0, 0.4 * i, 0)
    if load:
        load(root)
    return root

def drone(x, y, z, heading=0.0, tilt=0.06):
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/drone.glb'))
    root = link(bpy.data.objects.new('drone', None))
    root.location, root.rotation_euler = P(x, y, z), (0, tilt, heading)
    p['body'].parent = root
    first, blur = True, material('blur', (0.02, 0.02, 0.025), 0.4)
    blur.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.13
    for sx in (-1, 1):
        for sz in (-1, 1):
            start, end = Vector(P(sx * 0.16, 0.02, sz * 0.09)), Vector(P(sx * 0.46, 0.075, sz * 0.42))
            boom = p['boom'] if first else copy_part(p['boom'])
            pod = p['pod'] if first else copy_part(p['pod'])
            rotor = p['rotor'] if first else copy_part(p['rotor'])
            first = False
            boom.parent, boom.location = root, start
            boom.rotation_mode, boom.rotation_quaternion = 'QUATERNION', Vector((1, 0, 0)).rotation_difference((end - start).normalized())
            boom.scale = ((end - start).length, 1, 1)
            pod.parent, pod.location = root, end
            rotor.parent, rotor.location = root, P(sx * 0.46, 0.16, sz * 0.42)
            rotor.rotation_mode, rotor.rotation_euler = 'XYZ', (0, 0, random.random() * 3)
            disc = rod(blur, (0, 0, 0), (0, 0.002, 0), 0.263)  # the spinning blur
            disc.data.bevel_resolution = 16
            disc.parent, disc.location = root, P(sx * 0.46, 0.168, sz * 0.42)
            rod(M['glow'] if sx > 0 else M['steel'], (0, 0, 0), (0, 0.007, 0), 0.07).parent = root
            ring = scene.collection.objects[-1]
            ring.location = P(sx * 0.46, 0.04, sz * 0.42)
    return root

def racks(z, first=-2, last=7, depth_sign=1, crates=True):
    for i in range(first, last):
        x = i * 1.55
        for dx in (-0.72, 0.72):
            for dz in (-0.3, 0.3):
                box(M['paint'], (0.05, 2.9, 0.05), (x + dx, 1.45, z + dz), 0.006)
        for level, y in enumerate((0.12, 1.05, 1.98, 2.9)):
            box(M['orange'], (1.5, 0.07, 0.05), (x, y, z + 0.3 * depth_sign), 0.006)
            box(M['steel'], (1.46, 0.02, 0.6), (x, y + 0.02, z), 0.003)
            used = -0.65
            while crates and level < 3 and used < 0.45:
                w, h = random.uniform(0.22, 0.46), random.uniform(0.22, 0.6)
                box(M['card'], (w, h, random.uniform(0.34, 0.52)), (x + used + w / 2, y + 0.04 + h / 2, z), 0.01, random.uniform(-0.08, 0.08))
                box(M['white'], (0.09, 0.06, 0.004), (x + used + w / 2, y + h / 2, z + 0.28 * depth_sign), 0)
                used += w + 0.04

def indoor(strength=0.35, turn=4.4, glossy=False, tint=None):
    ground(material('vinyl', tint or (0.42, 0.44, 0.45), 0.18, grain=0.06, scale=3) if glossy else floor_texture())
    hdri('empty_warehouse_01', strength, turn)
    for i in range(6):
        box(glow((0.85, 0.92, 1.0), 6), (0.9, 0.03, 0.12), (-3 + i * 2.2, 3.6, -0.6), 0.005)
        lamp((-3 + i * 2.2, 3.5, -0.2), 55, (0.88, 0.94, 1.0), 0.9, (-3 + i * 2.2, 0, -0.2))

def tote(root, at, mat='paint', size=(0.46, 0.2, 0.34)):
    o = box(M[mat], size, at, 0.02)
    o.parent = root
    for dz in (-size[2] / 2, size[2] / 2):
        box(M[mat], (size[0] + 0.02, 0.025, 0.02), (at[0], at[1] + size[1] / 2, at[2] + dz), 0.005).parent = root

# ---- Mobile-robot applications ----
def fulfilment():
    indoor()
    racks(-1.9)
    racks(2.9, depth_sign=-1)
    def load(root):
        for i, h in enumerate((0.58, 0.8)):
            tote(root, (-0.05, h, 0))
            box(M['card'], (0.3, 0.12, 0.22), (-0.08, h + 0.09, 0.02), 0.006).parent = root
    rover(0, 0.35, 0.18, load)
    for z in (-0.9, 1.6):
        box(M['yellow'], (14, 0.006, 0.07), (3, 0.004, z), 0)
    return (2.6, 1.25, 2.4), (-0.15, 0.5, 0.25), 44, 3.0

def hospital_delivery():
    ground(material('vinyl', (0.46, 0.5, 0.5), 0.16, grain=0.05, scale=3))
    hdri('hospital_room', 0.35, 1.2)
    wall = material('wall', (0.72, 0.74, 0.73), 0.7, grain=0.04)
    box(wall, (16, 3.2, 0.2), (3, 1.6, -1.6), 0.01)
    box(M['steel'], (16, 0.09, 0.06), (3, 0.9, -1.47), 0.02)
    box(material('teal', (0.03, 0.24, 0.26), 0.4), (16, 0.35, 0.03), (3, 0.18, -1.48), 0)
    for x in (-1.6, 2.4, 6.4):
        box(material('door', (0.25, 0.36, 0.4), 0.35), (1.1, 2.3, 0.05), (x, 1.15, -1.48), 0.012)
        box(M['glass'], (0.35, 0.6, 0.02), (x, 1.6, -1.45), 0.006)
        box(M['steel'], (0.04, 0.3, 0.05), (x + 0.42, 1.1, -1.43), 0.012)
        box(glow((0.1, 0.85, 0.35), 3), (0.28, 0.12, 0.02), (x + 0.75, 2.2, -1.47), 0.004)
    for i in range(5):
        box(glow((0.95, 0.97, 1.0), 5), (0.6, 0.02, 0.6), (-2 + i * 2.2, 3.15, 0), 0)
        lamp((-2 + i * 2.2, 3.05, 0.2), 45, (0.95, 0.97, 1.0), 0.7, (-2 + i * 2.2, 0, 0.2))
    def load(root):
        box(M['white'], (0.74, 0.62, 0.52), (-0.08, 0.8, 0), 0.05).parent = root
        for y in (0.64, 0.84, 1.04):
            box(M['steel'], (0.5, 0.012, 0.012), (-0.08, y, 0.266), 0.003).parent = root
        box(glow((0.1, 0.7, 0.95), 2.5), (0.16, 0.08, 0.01), (0.08, 1.02, 0.265), 0.004).parent = root
    rover(0, 0.1, 0.12, load)
    prop('wheelchair_01', (2.6, 0, -0.95), -0.5)
    return (2.7, 1.35, 2.5), (-0.05, 0.62, 0), 42, 3.2

def line_feeding():
    hall(1.4)
    for i in range(24):
        rod(M['steel'], (-1.4 + i * 0.22, 0.78, -1.75), (-1.4 + i * 0.22, 0.78, -1.15), 0.045)
    for z in (-1.78, -1.12):
        box(M['cast'], (5.3, 0.1, 0.05), (1.1, 0.76, z), 0.008)
        for x in (-1.4, 0.3, 2.0, 3.7):
            box(M['cast'], (0.07, 0.72, 0.07), (x, 0.36, z), 0.008)
    for x in (-0.6, 1.0, 2.7):
        tote(None, (x, 0.93, -1.45))
    def load(root):
        for dx in (-0.25, 0.25):
            for h in (0.58, 0.8):
                tote(root, (dx, h, 0), 'yellow', (0.44, 0.19, 0.5))
    rover(0.1, 0.1, -0.15, load)
    return (2.5, 1.5, 2.6), (0, 0.6, -0.3), 40, 3.5

def greenhouse():
    ground(M['dirt'])
    sky((0.72, 0.78, 0.72), (0.25, 0.45, 0.75), 0.75)
    leaves = [material(f'leaf{i}', c, 0.55) for i, c in enumerate(((0.03, 0.16, 0.025), (0.07, 0.25, 0.03), (0.02, 0.09, 0.02)))]
    mesh = []
    for m in leaves:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bmesh.ops.scale(bm, vec=(0.06, 0.035, 0.008), verts=bm.verts)
        me = bpy.data.meshes.new('leaf'); bm.to_mesh(me); bm.free(); me.materials.append(m); mesh.append(me)
    fruit = material('fruit', (0.55, 0.012, 0.006), 0.22)
    for z in (-1.15, 2.7, -3.0):
        box(M['white'], (9, 0.16, 0.34), (2, 0.5, z), 0.02)
        for x in (-2, 0, 2, 4, 6):
            box(M['steel'], (0.06, 0.44, 0.06), (x, 0.22, z), 0.006)
        plants = 500 if z > 0 else 2600
        for i in range(plants):
            o = link(bpy.data.objects.new('l', mesh[i % 3]))
            top = 0.35 if z > 0 else 1.15
            o.location = P(random.uniform(-2.5, 6.5), 0.58 + random.random() ** 1.3 * top, z + random.gauss(0, 0.11))
            o.rotation_euler = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 6))
        for i in range(130):
            ball(fruit, (random.uniform(-2, 6), random.uniform(0.6, 0.95), z + (0.2 if z < 0 else -0.2) + random.gauss(0, 0.04)), random.uniform(0.022, 0.036))
    for x in range(-3, 8, 2):
        for z in (-3.8, 2.2):
            rod(M['steel'], (x, 0, z), (x, 2.6, z), 0.03)
        rod(M['steel'], (x, 2.6, -3.8), (x, 3.3, -0.8), 0.025)
        rod(M['steel'], (x, 3.3, -0.8), (x, 2.6, 2.2), 0.025)
    def load(root):
        for dx in (-0.25, 0.25):
            tote(root, (dx, 0.57, 0), 'black', (0.44, 0.16, 0.5))
            for i in range(40):
                ball(fruit, (dx + random.uniform(-0.17, 0.17), 0.65 + random.uniform(0, 0.04), random.uniform(-0.2, 0.2)), 0.03).parent = root
    rover(0, 0.12, 0.08, load)
    sun((3, 4, 2.5), 4.5, (1.0, 0.9, 0.72), 2)
    return (2.6, 1.3, 2.1), (-0.1, 0.6, -0.2), 40, 3.0

def server_room():
    ground(material('tile', (0.35, 0.37, 0.4), 0.14, grain=0.08, scale=2))
    sky((0.002, 0.004, 0.008), (0, 0, 0), 1)
    leds = (glow((0.05, 0.9, 0.3), 8), glow((0.05, 0.4, 1.0), 10), glow((1.0, 0.45, 0.02), 8))
    for z, face in ((-1.5, 1), (1.9, -1)):
        for i in range(-3, 11):
            x = i * 0.64
            box(M['black'], (0.61, 2.2, 0.7), (x, 1.1, z), 0.015)
            for u in range(20):
                y = 0.16 + u * 0.1
                box(M['cast'], (0.52, 0.08, 0.012), (x, y, z + 0.355 * face), 0.002)
                for k in range(random.randint(1, 5)):
                    box(leds[random.choice((0, 0, 1, 1, 2))], (0.01, 0.01, 0.006), (x - 0.22 + k * 0.03, y, z + 0.364 * face), 0)
    for i in range(6):
        lamp((-1.5 + i * 1.3, 2.9, 0.2), 28, (0.5, 0.7, 1.0), 0.5, (-1.5 + i * 1.3, 0, 0.2))
        box(glow((0.6, 0.78, 1.0), 4), (0.7, 0.02, 0.08), (-1.5 + i * 1.3, 2.95, 0.2), 0)
    def load(root):
        rod(M['steel'], (-0.1, 0.48, 0), (-0.1, 1.5, 0), 0.035)
        scene.collection.objects[-1].parent = root
        box(M['white'], (0.16, 0.12, 0.3), (-0.1, 1.56, 0), 0.04).parent = root
        for dz in (-0.08, 0.08):
            ball(M['visor'], (-0.015, 1.56, dz), 0.035).parent = root
        box(glow((1, 0.3, 0.05), 5), (0.17, 0.012, 0.31), (-0.1, 1.49, 0), 0).parent = root
    rover(0, 0.15, 0.06, load)
    lamp((1.8, 1.4, 1.1), 35, (1.0, 0.75, 0.55), 1.0, (0, 0.6, 0))
    return (2.5, 1.2, 1.15), (-0.5, 0.75, 0.05), 32, 3.0

def cleaning():
    ground(material('marble', (0.4, 0.37, 0.33), 0.07, grain=0.25, scale=1.2))
    sky((0.9, 0.75, 0.55), (0.3, 0.5, 0.8), 0.7)
    for i in range(-4, 9):
        box(M['white'], (0.35, 4.2, 0.35), (i * 2.0, 2.1, -3.6), 0.04)
        box(M['steel'], (1.65, 0.06, 0.06), (i * 2.0 + 1.0, 1.1, -3.6), 0.01)
    box(M['white'], (28, 0.5, 0.8), (3, 4.4, -3.6), 0.03)
    for x in (-1.5, 2.6):
        box(M['porcelain'], (1.5, 0.08, 0.45), (x, 0.45, -2.5), 0.02)
        for dx in (-0.65, 0.65):
            box(M['black'], (0.08, 0.42, 0.4), (x + dx, 0.21, -2.5), 0.015)
    def load(root):
        box(M['white'], (0.8, 0.3, 0.6), (-0.06, 0.62, 0), 0.12).parent = root
        box(glow((0.1, 0.8, 0.9), 4), (0.5, 0.012, 0.61), (-0.06, 0.6, 0), 0).parent = root
    rover(0.1, 0.1, 0.1, load)
    wet = material('wet', (0.35, 0.4, 0.42), 0.01, 0.6)
    box(wet, (2.6, 0.002, 0.85), (-1.9, 0.002, 0.0), 0)
    sun((-3, 2.2, 3.5), 4.0, (1.0, 0.82, 0.6), 1.5)
    return (2.7, 1.0, 2.4), (-0.35, 0.48, 0), 38, 3.5

# ---- Drone applications ----
def turbine():
    sky((0.75, 0.55, 0.42), (0.08, 0.22, 0.5), 0.9)
    ground(material('sea', (0.015, 0.05, 0.07), 0.12, 0.3, grain=0.3, scale=0.5), -22)
    white = material('gel', (0.72, 0.74, 0.76), 0.35, grain=0.12, scale=2)
    def blade(angle, hub):
        bm = bmesh.new()
        rings = []
        for i in range(30):
            u = i / 29
            chord, thick = 1.9 * (1 - u * 0.82) * min(1, 0.45 + u * 5), 0.38 * (1 - u) + 0.03
            rings.append([bm.verts.new((chord * 0.5 * math.cos(k * math.tau / 20) + 0.3 * u, thick * 0.5 * math.sin(k * math.tau / 20), u * 17)) for k in range(20)])
        for a, b in zip(rings, rings[1:]):
            for i in range(20):
                f = bm.faces.new((a[i], a[(i + 1) % 20], b[(i + 1) % 20], b[i])); f.smooth = True
        mesh = bpy.data.meshes.new('blade'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(white)
        o = link(bpy.data.objects.new('blade', mesh)); o.location = P(*hub); o.rotation_euler = (0, angle, 0)
    hub = (2.5, 2.2, -8)
    for k in range(3):
        blade(k * math.tau / 3 - 2.1, hub)
    ball(white, hub, 0.85, 1, 4)
    box(white, (1.6, 1.5, 3.2), (2.5, 2.2, -9.8), 0.5)
    rod(white, (2.5, -22, -10), (2.5, 2.0, -10), 0.75)
    drone(0, 1.15, 0, 0.85)
    sun((-5, 2.5, 3), 5.0, (1.0, 0.72, 0.45), 1)
    return (-1.5, 0.95, 2.3), (0.35, 1.25, -0.6), 40, 4.0

def bridge():
    sky((0.62, 0.68, 0.75), (0.12, 0.28, 0.55), 0.85)
    ground(material('river', (0.02, 0.06, 0.05), 0.05, 0.4, grain=0.3, scale=0.7), -9)
    box(M['concrete'], (40, 0.8, 7), (6, 3.6, -5), 0.03)
    for z in (-2.2, -4.2, -6.2):
        box(M['rust'], (40, 0.75, 0.14), (6, 2.85, z), 0.01)
        box(M['rust'], (40, 0.06, 0.4), (6, 2.48, z), 0.008)
        for i in range(-10, 30):
            box(M['rust'], (0.05, 0.7, 0.24), (i * 0.8, 2.85, z), 0.004)
            for y in (2.62, 3.08):
                for dx in (-0.07, 0.07):
                    ball(M['rust'], (i * 0.8 + dx, y, z + 0.085), 0.022, 1, 1)
    for x in (-4, 7, 18):
        box(M['concrete'], (1.6, 12, 5.5), (x, -2.8, -5), 0.4)
    drone(0.2, 2.15, -0.9, 0.5, -0.05)
    lamp((0.6, 2.2, -1.05), 40, (0.9, 0.95, 1.0), 60, (1.2, 2.8, -2.2), 'SPOT')
    sun((3, 2.0, 4), 4.5, (1.0, 0.86, 0.65), 1)
    return (-1.8, 1.55, 1.5), (0.45, 2.3, -1.2), 34, 4.0

def powerline():
    sky((0.95, 0.5, 0.22), (0.05, 0.12, 0.32), 0.9)
    ground(M['dirt'], -14)
    for x, z in ((6, -9), (-16, -28)):
        for s in (-1, 1):
            for t in (-1, 1):
                rod(M['steel'], (x + s * 2.2, -14, z + t * 2.2), (x + s * 0.5, 5, z + t * 0.5), 0.09)
        for i in range(12):
            y, w = -14 + i * 1.55, 2.2 - i * 0.13
            for s in (-1, 1):
                rod(M['steel'], (x - w, y, z + s * w), (x + w, y + 1.55, z + s * (w - 0.13)), 0.045)
                rod(M['steel'], (x + w, y, z + s * w), (x - w, y + 1.55, z + s * (w - 0.13)), 0.045)
        for y in (2.2, 4.4):
            rod(M['steel'], (x - 3.4, y, z), (x + 3.4, y, z), 0.08)
    for y, z in ((2.4, -1.6), (1.4, -2.4), (3.4, -2.6)):
        points = [(-12 + i * 1.0, y - 0.55 * (1 - ((i - 12) / 12) ** 2), z - i * 0.12) for i in range(25)]
        for a, b in zip(points, points[1:]):
            rod(M['cast'], a, b, 0.018)
        for i in range(9):
            ball(M['porcelain'], (points[15][0] + i * 0.07, points[15][1] - i * 0.008, points[15][2] - i * 0.008), 0.065 if i % 2 else 0.045)
    drone(-0.2, 1.35, 0, 0.75)
    sun((-6, 1.6, 2.5), 5.5, (1.0, 0.6, 0.28), 1)
    lamp((1.5, 2.5, 2.5), 30, (0.5, 0.65, 1.0), 2, (0, 1.2, 0))
    return (-1.9, 1.15, 2.3), (0.25, 1.35, -0.7), 38, 3.5

def stockcount():
    indoor(0.2)
    racks(-1.25, -3, 8)
    racks(2.4, -3, 8, -1)
    drone(0, 1.55, 0.35, 1.2)
    beam = glow((1.0, 0.08, 0.02), 14)
    rod(beam, (0.06, 1.38, 0.18), (-0.25, 1.3, -0.95), 0.003)
    box(beam, (0.34, 0.006, 0.004), (-0.25, 1.3, -0.95), 0)
    return (-1.7, 1.75, 1.75), (0.15, 1.45, 0), 34, 3.0

def crop_scout():
    sky((0.8, 0.72, 0.55), (0.12, 0.33, 0.7), 0.9)
    ground(M['dirt'])
    green = [material(f'crop{i}', c, 0.6) for i, c in enumerate(((0.05, 0.2, 0.02), (0.12, 0.3, 0.03), (0.22, 0.34, 0.05)))]
    tufts = []
    for m in green:
        bm = bmesh.new()
        for i in range(14):
            a, lean, h = random.random() * 6.3, random.uniform(0.04, 0.16), random.uniform(0.16, 0.34)
            base = Vector((random.gauss(0, 0.03), random.gauss(0, 0.03), 0))
            tip = base + Vector((math.cos(a) * lean, math.sin(a) * lean, h))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.018
            mid = base.lerp(tip, 0.55) + Vector((0, 0, 0.04))
            bm.faces.new([bm.verts.new(v) for v in (base - side * 0.4, base + side * 0.4, mid + side, tip, mid - side)])
        me = bpy.data.meshes.new('tuft'); bm.to_mesh(me); bm.free(); me.materials.append(m); tufts.append(me)
    for row in range(-14, 12):
        for i in range(150):
            o = link(bpy.data.objects.new('t', tufts[(i * 7 + row) % 3]))
            o.location = P(-9 + i * 0.14 + random.uniform(-0.03, 0.03), 0, row * 0.55 + random.uniform(-0.03, 0.03))
            o.rotation_euler = (0, 0, random.random() * 6.3)
            o.scale = (random.uniform(0.8, 1.2),) * 3
    drone(0, 1.15, 0, 0.7)
    sun((-4, 2.6, 3), 5.5, (1.0, 0.78, 0.48), 1)
    return (-1.9, 1.9, 2.2), (0.3, 0.85, -0.3), 36, 3.0

def roof_survey():
    sky((0.6, 0.7, 0.82), (0.07, 0.25, 0.6), 0.9)
    ground(M['concrete'], -12)
    roof = material('membrane', (0.16, 0.16, 0.17), 0.75, grain=0.25, scale=6)
    box(roof, (13, 12, 9), (1.5, -6.05, -2), 0.05)
    for x in (-5, 8):
        box(M['concrete'], (0.3, 0.45, 9), (x, 0.2, -2), 0.02)
    for z in (-6.5, 2.5):
        box(M['concrete'], (13.3, 0.45, 0.3), (1.5, 0.2, z), 0.02)
    for row in range(3):
        for i in range(6):
            panel = box(M['cell'], (1.1, 0.04, 0.72), (-2.4 + i * 1.2, 0.28, -0.9 - row * 1.35), 0.006)
            panel.rotation_euler = (math.radians(18), 0, 0)
    for x, z in ((5.6, -1.0), (5.8, -3.6)):
        box(M['white'], (1.4, 0.75, 1.1), (x, 0.4, z), 0.06)
        rod(M['black'], (x, 0.78, z), (x, 0.82, z), 0.42)
    for i in range(24):
        h = random.uniform(-9, 2)
        box(M['white'] if i % 3 else M['porcelain'], (random.uniform(2, 4), 12 + h, 3), (-34 + i * 3.4, -12 + (12 + h) / 2, -24 - random.random() * 14), 0.02)
    drone(0.1, 1.25, 0.5, 0.9, 0.08)
    sun((4, 3.2, 3), 4.5, (1.0, 0.88, 0.7), 1)
    return (-2.0, 2.3, 2.9), (0.2, 0.85, -0.3), 34, 4.0

# ---- Gantry and field-robot helpers ----
def gantry(x, y, z, base=True):
    """Gantry over a bed, its ram ending at (x, y, z). Returns nothing; tools hang below."""
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/gantry.glb'))
    p['carriage'].location = P(x, 2.29, 0)
    p['column'].location = P(x, y, z)
    if base:
        box(M['cast'], (3.9, 0.09, 1.25), (0, 0.65, 0), 0.015)
        for dx in (-1.8, 0, 1.8):
            for dz in (-0.52, 0.52):
                box(M['black'], (0.11, 0.6, 0.11), (dx, 0.3, dz), 0.015)
        box(M['yellow'], (3.92, 0.035, 1.27), (0, 0.6, 0), 0.006)

def field(x=0.0, z=0.0, heading=0.0, size=1.35, load=None):
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/field.glb'))
    root = link(bpy.data.objects.new('field', None))
    root.location, root.rotation_euler, root.scale = P(x, 0, z), (0, 0, heading), (size,) * 3
    p['body'].parent, p['body'].location = root, P(0, 0.083, 0)
    p['arches'].parent = root
    for i, (wx, wz) in enumerate(((-0.34, -0.383), (-0.34, 0.383), (0.34, -0.383), (0.34, 0.383))):
        w = p['wheel'] if i == 0 else copy_part(p['wheel'])
        w.parent, w.location = root, P(wx, 0.151, wz)
        w.rotation_mode, w.rotation_euler = 'XYZ', (0, 0.5 * i, 0)
    if load:
        load(root)
    return root

def part(root, mat, size, at, bevel=0.01):
    o = box(mat, size, at, bevel)
    o.parent = root
    if bevel >= 0.04:
        o.modifiers['bevel'].segments = 8
        for f in o.data.polygons:
            f.use_smooth = True
    return o

def tufts(rows, gap, length, skip=0.0, height=(0.1, 0.24)):
    meshes = []
    for i, c in enumerate(((0.05, 0.2, 0.02), (0.12, 0.3, 0.03), (0.2, 0.33, 0.05))):
        m = material(f'crop{i}', c, 0.6)
        bm = bmesh.new()
        for _ in range(14):
            a, lean, h = random.random() * 6.3, random.uniform(0.03, 0.12), random.uniform(*height)
            base = Vector((random.gauss(0, 0.025), random.gauss(0, 0.025), 0))
            tip = base + Vector((math.cos(a) * lean, math.sin(a) * lean, h))
            side = Vector((-math.sin(a), math.cos(a), 0)) * 0.016
            mid = base.lerp(tip, 0.55) + Vector((0, 0, 0.03))
            bm.faces.new([bm.verts.new(v) for v in (base - side * 0.4, base + side * 0.4, mid + side, tip, mid - side)])
        me = bpy.data.meshes.new('tuft'); bm.to_mesh(me); bm.free(); me.materials.append(m); meshes.append(me)
    for row in rows:
        for i in range(int(length / gap)):
            if abs(row) < skip:
                continue
            o = link(bpy.data.objects.new('t', meshes[(i * 7 + int(row * 10)) % 3]))
            o.location = P(-length / 2 + i * gap + random.uniform(-0.02, 0.02), 0, row + random.uniform(-0.03, 0.03))
            o.rotation_euler = (0, 0, random.random() * 6.3)
            o.scale = (random.uniform(0.8, 1.2),) * 3

def gantry_room(turn=2.6):
    ground(floor_texture())
    hdri('empty_warehouse_01', 0.5, turn)
    lamp((-2.5, 4, 2.5), 170, (1.0, 0.9, 0.76), 2)
    lamp((3.5, 3, 1), 90, (0.6, 0.74, 1.0), 1.5)
    box(material('wall', (0.06, 0.07, 0.08), 0.6, grain=0.2, scale=4), (14, 4, 0.2), (0, 2, -2.6), 0.01)
    prop('metal_tool_chest', (-2.9, 0, -1.6), 0.5)
    prop('steel_frame_shelves_01', (2.9, 0, -2.1), -0.2, 0.1)

# ---- Gantry applications ----
def printing():
    gantry_room()
    at = (0.35, 1.42, 0.05)
    gantry(*at)
    clay = material('print', (0.85, 0.32, 0.04), 0.35, grain=0.08, scale=60)
    for i in range(40):  # a vase built up layer by layer
        y = 0.72 + i * 0.016
        r = 0.27 + 0.07 * math.sin(i * 0.17)
        pts = [(0.35 + r * (1 + 0.07 * math.cos(6 * a + i * 0.12)) * math.cos(a), y, 0.05 + r * (1 + 0.07 * math.cos(6 * a + i * 0.12)) * math.sin(a)) for a in [k * math.tau / 72 for k in range(73)]]
        for a, b in zip(pts, pts[1:]):
            rod(clay, a, b, 0.0095)
    rod(M['steel'], (0.35, 1.42, 0.31), (0.35, 1.38, 0.31), 0.001)
    rod(M['steel'], at, (0.35, 1.42, 0.31), 0.022)
    rod(M['cast'], (0.35, 1.46, 0.31), (0.35, 1.38, 0.31), 0.045)
    rod(M['copper'], (0.35, 1.38, 0.31), (0.35, 1.345, 0.31), 0.016)
    rod(clay, (0.35, 1.345, 0.31), (0.35, 1.335, 0.31), 0.008)
    return (3.0, 2.25, 4.1), (0.05, 1.45, 0), 40, 4.5

def routing():
    gantry_room(1.0)
    at = (-0.25, 1.12, 0.05)
    gantry(*at)
    wood = material('wood', (0.38, 0.19, 0.065), 0.55, grain=0.45, scale=7)
    box(wood, (2.2, 0.09, 0.9), (0.1, 0.74, 0), 0.006)
    groove = material('groove', (0.12, 0.055, 0.02), 0.8, grain=0.3)
    for r in (0.12, 0.2, 0.28):
        pts = [(0.45 + r * math.cos(k / 48 * math.tau), 0.786, r * math.sin(k / 48 * math.tau)) for k in range(49)]
        for a, b in zip(pts, pts[1:]):
            rod(groove, a, b, 0.008)
    rod(M['black'], (-0.25, 1.14, 0.05), (-0.25, 0.9, 0.05), 0.08)
    rod(M['steel'], (-0.25, 0.9, 0.05), (-0.25, 0.86, 0.05), 0.04)
    rod(M['steel'], (-0.25, 0.86, 0.05), (-0.25, 0.775, 0.05), 0.011)
    for i in range(2600):
        a, r = random.random() * 6.3, random.random() ** 0.6 * 0.3
        chunk(wood, (-0.25 + math.cos(a) * r + 0.06, 0.79 + random.random() ** 4 * 0.09, 0.05 + math.sin(a) * r), (random.uniform(0.004, 0.014), 0.0025, random.uniform(0.003, 0.007)))
    for x in (-0.9, 1.1):
        for z in (-0.42, 0.42):
            box(M['orange'], (0.14, 0.05, 0.08), (x, 0.8, z), 0.012)
            rod(M['steel'], (x, 0.82, z), (x, 0.87, z), 0.018)
    return (2.2, 2.05, 3.1), (-0.15, 1.28, 0), 44, 3.5

def waterjet():
    gantry_room(4.0)
    at = (0.1, 1.12, 0.12)
    gantry(*at)
    for i in range(34):
        box(M['rust'], (0.012, 0.07, 1.1), (-1.6 + i * 0.097, 0.72, 0), 0)
    box(M['steel'], (2.3, 0.03, 0.9), (0.05, 0.775, 0), 0.004)
    cut = glow((1.0, 0.42, 0.05), 5)
    pts = [(0.1 + 0.3 * math.cos(k / 40 * math.tau), 0.793, -0.18 + 0.3 * math.sin(k / 40 * math.tau)) for k in range(11)]
    for a, b in zip(pts, pts[1:]):
        rod(cut, a, b, 0.004)
    rod(M['cast'], (0.1, 1.14, 0.12), (0.1, 0.92, 0.12), 0.04)
    rod(M['copper'], (0.1, 0.92, 0.12), (0.1, 0.84, 0.12), 0.018)
    rod(glow((0.5, 0.8, 1.0), 6), (0.1, 0.84, 0.12), (0.1, 0.79, 0.12), 0.004)
    water = material('drop', (0.5, 0.68, 0.85), 0.05, 0.4, (0.35, 0.55, 0.8), 0.7)
    for i in range(1100):
        a, s = random.random() * 6.3, random.random() ** 2
        ball(water, (0.1 + math.cos(a) * s * 0.42, 0.793 + math.sin(s * 3.1) * random.random() * 0.14, 0.12 + math.sin(a) * s * 0.42), 0.0028, 1, 1)
    haze((0.1, 0.88, 0.12), (0.8, 0.28, 0.7), 5, wisps=4)
    return (1.35, 1.5, 1.7), (0.08, 0.95, 0), 55, 3.0

def transplanting():
    ground(M['concrete'])
    sky((0.8, 0.82, 0.75), (0.25, 0.45, 0.75), 0.85)
    at = (-0.3, 1.2, -0.1)
    gantry(*at)
    soil = material('soil', (0.045, 0.028, 0.017), 0.95, grain=0.7, scale=35)
    leaf = [material(f'seed{i}', c, 0.5) for i, c in enumerate(((0.06, 0.26, 0.03), (0.14, 0.36, 0.05)))]
    for i in range(20):
        for j in range(7):
            x, z = -1.5 + i * 0.16, -0.48 + j * 0.16
            box(M['black'], (0.14, 0.09, 0.14), (x, 0.74, z), 0.012)
            box(soil, (0.115, 0.02, 0.115), (x, 0.788, z), 0.004)
            if i < 12 or (i == 12 and j < 3):
                for k in range(4):
                    a = k * 1.57 + random.random()
                    o = ball(leaf[k % 2], (x + math.cos(a) * 0.028, 0.825 + random.random() * 0.02, z + math.sin(a) * 0.028), 0.028, 0.25, 2)
                    o.scale = (1, 0.55, 0.18); o.rotation_euler = (0, random.uniform(-0.5, 0.1), -a)
                rod(leaf[0], (x, 0.79, z), (x, 0.825, z), 0.004)
    rod(M['steel'], (-0.3, 1.2, -0.1), (-0.3, 1.08, -0.1), 0.035)
    box(M['orange'], (0.2, 0.06, 0.09), (-0.3, 1.07, -0.1), 0.015)
    for dx in (-0.06, 0.06):
        rod(M['steel'], (-0.3 + dx, 1.04, -0.1), (-0.3 + dx * 0.4, 0.9, -0.1), 0.009)
    box(soil, (0.07, 0.07, 0.07), (-0.3, 0.9, -0.1), 0.014)
    for k in range(4):
        o = ball(leaf[k % 2], (-0.3 + math.cos(k * 1.57) * 0.03, 0.96, -0.1 + math.sin(k * 1.57) * 0.03), 0.034, 0.25, 2)
        o.scale = (1, 0.55, 0.18); o.rotation_euler = (0, -0.3, -k * 1.57)
    sun((-3, 4, 2.5), 4.0, (1.0, 0.92, 0.75), 2)
    return (2.8, 2.5, 4.0), (-0.1, 1.4, 0), 40, 4.5

def lab_gantry():
    ground(material('vinyl', (0.55, 0.57, 0.58), 0.15, grain=0.05, scale=3))
    hdri('hospital_room', 0.55, 2.0)
    at = (0.1, 1.28, 0.02)
    gantry(*at)
    box(M['white'], (3.2, 0.03, 1.05), (0, 0.71, 0), 0.006)
    glass = material('vial', (0.75, 0.85, 0.9), 0.03)
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.92
    liquids = [material(f'liq{i}', c, 0.1, 0, c, 0.25) for i, c in enumerate(((0.02, 0.25, 0.9), (0.9, 0.08, 0.04), (0.95, 0.6, 0.02), (0.05, 0.6, 0.2)))]
    for rack in range(-3, 4):
        box(M['paint'], (0.34, 0.07, 0.62), (rack * 0.42, 0.76, 0), 0.012)
        for i in range(4):
            for j in range(8):
                x, z = rack * 0.42 - 0.12 + i * 0.08, -0.25 + j * 0.072
                if rack == 0 and i == 1 and j == 4:
                    continue
                rod(liquids[(rack + j // 3) % 4], (x, 0.8, z), (x, 0.83 + random.random() * 0.03, z), 0.018)
                rod(glass, (x, 0.795, z), (x, 0.89, z), 0.023)
                rod(M['black'], (x, 0.89, z), (x, 0.908, z), 0.025)
    box(M['white'], (0.22, 0.12, 0.14), (0.1, 1.24, 0.02), 0.03)
    for dx in (-0.035, 0.035):
        box(M['steel'], (0.01, 0.16, 0.025), (0.1 + dx, 1.12, 0.02), 0.003)
    rod(liquids[0], (0.1, 1.02, 0.02), (0.1, 1.08, 0.02), 0.018)
    rod(glass, (0.1, 1.01, 0.02), (0.1, 1.12, 0.02), 0.023)
    rod(M['black'], (0.1, 1.12, 0.02), (0.1, 1.14, 0.02), 0.025)
    return (1.15, 1.55, 1.55), (0.05, 0.98, 0), 58, 2.8

def sorting():
    gantry_room(5.2)
    at = (0.2, 1.35, 0.0)
    gantry(*at)
    box(M['rubber'], (3.6, 0.03, 0.8), (0, 0.72, 0), 0.006)
    for z in (-0.43, 0.43):
        box(M['steel'], (3.7, 0.08, 0.04), (0, 0.74, z), 0.008)
    colours = [material(f'fruit{i}', c, 0.28, 0, grain=0.25, scale=14) for i, c in enumerate(((0.85, 0.25, 0.01), (0.6, 0.02, 0.01), (0.35, 0.5, 0.02)))]
    for i in range(34):
        x, z = -1.65 + i * 0.1, random.uniform(-0.3, 0.3)
        if abs(x - 0.2) > 0.12:
            ball(colours[i % 3], (x, 0.79, z), random.uniform(0.045, 0.058), 0.92, 4)
    rod(M['white'], (0.2, 1.35, 0), (0.2, 1.24, 0), 0.06)
    for k in range(4):
        a = k * 1.57 + 0.6
        rod(M['steel'], (0.2 + math.cos(a) * 0.05, 1.25, math.sin(a) * 0.05), (0.2 + math.cos(a) * 0.1, 1.15, math.sin(a) * 0.1), 0.01)
        rod(M['rubber'], (0.2 + math.cos(a) * 0.1, 1.15, math.sin(a) * 0.1), (0.2 + math.cos(a) * 0.052, 1.07, math.sin(a) * 0.052), 0.014)
    ball(colours[0], (0.2, 1.08, 0), 0.056, 0.95, 4)
    for x in (-1.0, 1.3):
        box(M['card'], (0.5, 0.22, 0.36), (x, 0.82, -0.85), 0.012)
    return (2.9, 2.2, 4.1), (0.05, 1.42, 0), 40, 4.0

# ---- Field-robot applications ----
def weeding():
    sky((0.85, 0.7, 0.48), (0.14, 0.34, 0.7), 0.9)
    ground(M['dirt'])
    tufts([z * 0.62 + 0.31 for z in range(-14, 10)], 0.17, 18, skip=0.15)
    def load(root):
        part(root, M['white'], (0.5, 0.2, 0.44), (-0.1, 0.59, 0), 0.06)
        part(root, M['cell'], (0.7, 0.02, 0.6), (-0.08, 0.72, 0), 0.006)
    field(0, 0, 0.12, 1.3, load)
    for i in range(240):
        chunk(M['dirt'], (random.uniform(-2, 2), 0.02, random.gauss(0, 0.16)), (random.uniform(0.02, 0.07),) * 3)
    sun((3.5, 2.2, 3), 5.0, (1.0, 0.78, 0.5), 1)
    return (2.5, 1.15, 2.3), (-0.1, 0.38, 0), 42, 3.2

def orchard():
    sky((0.72, 0.8, 0.85), (0.18, 0.4, 0.75), 0.85)
    ground(M['dirt'])
    tufts([z * 0.14 for z in range(-6, 7)], 0.15, 14, skip=0.55, height=(0.04, 0.1))
    bark = material('bark', (0.07, 0.04, 0.022), 0.9, grain=0.5, scale=25)
    leaves = []
    for i, c in enumerate(((0.035, 0.17, 0.025), (0.08, 0.27, 0.035), (0.02, 0.1, 0.02))):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bmesh.ops.scale(bm, vec=(0.06, 0.035, 0.008), verts=bm.verts)
        me = bpy.data.meshes.new('leaf'); bm.to_mesh(me); bm.free(); me.materials.append(material(f'ol{i}', c, 0.55)); leaves.append(me)
    apple = material('apple', (0.6, 0.03, 0.01), 0.25, grain=0.3, scale=18)
    for z in (-1.55, 1.85):
        for x in [i * 1.5 - 4.5 for i in range(9)]:
            if z > 0 and -0.5 < x < 4:
                continue
            rod(bark, (x, 0, z), (x, 0.9, z), 0.06)
            for k in range(5):
                rod(bark, (x, 0.65 + k * 0.08, z), (x + random.uniform(-0.4, 0.4), 1.2 + random.random() * 0.4, z + random.uniform(-0.25, 0.25)), 0.022)
            for i in range(750):
                o = link(bpy.data.objects.new('l', leaves[i % 3]))
                o.location = P(x + random.gauss(0, 0.28), 1.25 + random.gauss(0, 0.27), z + random.gauss(0, 0.22))
                o.rotation_euler = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 6))
            for i in range(16):
                ball(apple, (x + random.gauss(0, 0.3), 1.15 + random.gauss(0, 0.22), z + (0.3 if z < 0 else -0.3)), 0.042, 0.92, 3)
    def load(root):
        part(root, M['white'], (0.56, 0.3, 0.46), (-0.12, 0.65, 0), 0.12)
        part(root, M['black'], (0.09, 0.07, 0.09), (-0.12, 0.83, 0), 0.02)
        for s in (-1, 1):
            part(root, M['steel'], (0.04, 0.55, 0.04), (-0.48, 0.74, s * 0.28), 0.008)
    field(0, 0.1, 0.06, 1.25, load)
    for s in (-1, 1):
        for i in range(800):
            d = random.random() ** 0.7
            ball(material('spray', (0.8, 0.88, 0.92), 0.4, 0, (0.75, 0.85, 0.95), 0.25) if i == 0 and s == -1 else bpy.data.materials['spray'],
                 (-0.62 - d * 0.25 + random.gauss(0, 0.05 + d * 0.12), 0.8 + random.gauss(0, 0.04 + d * 0.2), 0.1 + s * (0.34 + d * 0.75)), 0.0035, 1, 1)
    sun((4, 3, 3), 4.5, (1.0, 0.88, 0.66), 1.5)
    return (2.8, 1.25, 2.2), (-0.25, 0.65, -0.1), 40, 3.5

def haulage():
    sky((0.72, 0.52, 0.34), (0.16, 0.3, 0.55), 0.85)
    ground(M['dirt'])
    for z, h in ((-7, 3.4), (-12, 6.5)):
        rockwall(0, z, 0, 34, h)
    for i in range(700):
        x, z = random.uniform(-7, 7), random.uniform(-5, 3)
        if abs(z) > 0.9 or abs(x) > 1.6:
            chunk(M['rock'], (x, 0.02, z), (random.random() ** 3 * 0.34 + 0.02,) * 3)
    for z in (-0.5, 0.5):
        box(M['rock'], (9, 0.012, 0.2), (-5.4, 0.006, z), 0)
    def load(root):
        for s in (-1, 1):
            o = part(root, M['orange'], (0.92, 0.26, 0.05), (-0.1, 0.6, s * 0.34), 0.012)
        for x in (-0.57, 0.37):
            part(root, M['orange'], (0.05, 0.26, 0.72), (x, 0.6, 0), 0.012)
        for i in range(190):
            chunk(M['rock'], (0, 0, 0), (random.uniform(0.06, 0.15),) * 3).parent = root
            o = scene.collection.objects[-1]
            o.location = P(random.uniform(-0.5, 0.3), 0.55 + random.random() * 0.24, random.uniform(-0.26, 0.26))
    field(0, 0, 0.18, 1.5, load)
    haze((-2.1, 0.5, 0.35), (2.8, 1.2, 1.8), 2.2, (0.75, 0.55, 0.38), 3)
    sun((3.5, 2.0, 3.5), 5.5, (1.0, 0.75, 0.48), 1.5)
    return (3.2, 1.35, 2.9), (-0.35, 0.6, 0), 42, 4.0

def snow():
    sky((0.38, 0.45, 0.58), (0.06, 0.1, 0.22), 0.9)
    white = material('snow', (0.8, 0.84, 0.9), 0.45, grain=0.08, scale=8)
    ground(white)
    path = material('path', (0.07, 0.075, 0.085), 0.25, grain=0.35, scale=6)
    box(path, (6, 0.012, 1.5), (-2.6, 0.006, 0), 0)
    for i in range(520):
        x, z = random.uniform(-5, 5), random.choice((-1, 1)) * random.uniform(0.85, 1.5)
        chunk(white, (x, random.uniform(0, 0.06), z), (random.uniform(0.1, 0.3), random.uniform(0.05, 0.14), random.uniform(0.1, 0.26)), 0.35)
    for i in range(420):
        chunk(white, (random.gauss(0.95, 0.1), abs(random.gauss(0, 0.1)), random.gauss(0, 0.4)), (random.uniform(0.02, 0.11),) * 3, 0.35)
    blade = []
    def load(root):
        for i in range(11):
            k = (i - 5) / 5
            o = part(root, M['orange'], (0.05, 0.26, 0.105), (0.72 - k * k * 0.07, 0.17, k * 0.46), 0.008)
        part(root, M['steel'], (0.05, 0.03, 1.0), (0.69, 0.045, 0), 0.004)
        for s in (-1, 1):
            part(root, M['black'], (0.2, 0.05, 0.05), (0.62, 0.17, s * 0.22), 0.008)
        part(root, M['yellow'], (0.07, 0.07, 0.07), (-0.2, 0.54, 0), 0.02)
    field(0, 0, 0.05, 1.3, load)
    for x in (-3, 1.5, 5):
        rod(M['black'], (x, 0, -2.4), (x, 2.6, -2.4), 0.045)
        ball(glow((1.0, 0.72, 0.35), 12), (x, 2.68, -2.4), 0.11)
        lamp((x, 2.5, -2.3), 90, (1.0, 0.7, 0.34), 0.12, (x, 0, -2), 'POINT')
    for i in range(2600):
        ball(white, (random.uniform(-3.5, 3.5), random.uniform(0, 2.6), random.uniform(-2.5, 2.8)), random.uniform(0.002, 0.007), 1, 1)
    sun((3, 2.5, 3), 1.8, (0.75, 0.84, 1.0), 3)
    return (2.9, 1.1, 2.3), (0.05, 0.4, 0), 42, 3.0

def line_marking():
    sky((0.9, 0.62, 0.4), (0.12, 0.3, 0.66), 0.9)
    ground(material('turf', (0.035, 0.11, 0.018), 0.85, grain=0.6, scale=45))
    tufts([z * 0.09 for z in range(-28, 24)], 0.11, 7, height=(0.012, 0.04))
    paint = material('line', (0.82, 0.84, 0.8), 0.6, grain=0.15, scale=30)
    box(paint, (6, 0.046, 0.11), (-3.45, 0.022, 0), 0)
    pts = [(1.8 + 2.4 * math.cos(k / 40 * math.pi + math.pi / 2), 0.03, -2.4 + 2.4 * math.sin(k / 40 * math.pi + math.pi / 2)) for k in range(41)]
    for a, b in zip(pts, pts[1:]):
        rod(paint, a, b, 0.03)
    def load(root):
        part(root, M['white'], (0.36, 0.26, 0.36), (-0.22, 0.63, 0), 0.08)
        part(root, M['black'], (0.07, 0.3, 0.07), (-0.56, 0.24, 0), 0.01)
        part(root, M['steel'], (0.11, 0.05, 0.16), (-0.58, 0.095, 0), 0.012)
    field(0.1, 0, 0.0, 1.25, load)
    for i in range(700):
        ball(paint, (-0.64 + random.gauss(0, 0.03), random.uniform(0.03, 0.11), random.gauss(0, 0.035)), 0.003, 1, 1)
    for x in range(-8, 12, 4):
        for row in range(5):
            box(M['concrete'], (3.8, 0.35, 0.7), (x, 0.2 + row * 0.42, -9 - row * 0.7), 0.02)
    for x in (-7, 9):
        rod(M['steel'], (x, 0, -12), (x, 8, -12), 0.12)
        box(glow((1, 0.95, 0.85), 8), (1.4, 0.6, 0.15), (x, 8, -11.9), 0.02)
    sun((-4, 1.8, 3), 5.5, (1.0, 0.72, 0.42), 1)
    return (-2.9, 1.2, 2.4), (-0.1, 0.32, 0), 40, 3.2

def forestry():
    sky((0.6, 0.72, 0.66), (0.2, 0.34, 0.5), 0.7)
    ground(material('litter', (0.07, 0.048, 0.022), 0.95, grain=0.7, scale=7))
    bark = material('bark', (0.065, 0.038, 0.022), 0.9, grain=0.65, scale=16)
    trunks = []
    for i in range(150):
        x, z = random.uniform(-14, 14), random.uniform(-18, 3)
        if (abs(x) < 2.6 and z > -2.4) or (x > 0 and z > -1):
            continue
        r = random.uniform(0.07, 0.24)
        top = x + random.uniform(-0.25, 0.25)
        rod(bark, (x, 0, z), (top, 9, z), r)
        for k in range(5):
            y = random.uniform(1.6, 6)
            rod(bark, (x, y, z), (x + random.uniform(-1.1, 1.1), y + random.uniform(0.1, 0.7), z + random.uniform(-0.6, 0.6)), r * 0.16)
        trunks.append((x, z, r))
    tufts([z * 0.23 - 3 for z in range(26)], 0.21, 12, height=(0.06, 0.3))
    def load(root):
        part(root, M['white'], (0.3, 0.18, 0.3), (-0.12, 0.6, 0), 0.06)
        scene_rod = rod(M['steel'], (-0.12, 0.66, 0), (-0.12, 0.98, 0), 0.02); scene_rod.parent = root
        part(root, M['black'], (0.13, 0.12, 0.13), (-0.12, 1.04, 0), 0.04)
    field(0, 0.1, 0.25, 1.3, load)
    beam = glow((0.1, 0.9, 0.4), 10)
    near = sorted((t for t in trunks if -4 < t[0] < 1.5 and -6 < t[1] < -2), key=lambda t: -t[1])[:4]
    for x, z, r in near:
        for i in range(520):
            a = random.uniform(0.15, 2.99)
            ball(beam, (x + math.cos(a) * (r + 0.012), random.uniform(0.1, 2.6), z + math.sin(a) * (r + 0.012)), 0.006, 1, 1)
    sprig = []
    for i, c in enumerate(((0.03, 0.14, 0.02), (0.07, 0.22, 0.03))):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        bmesh.ops.scale(bm, vec=(0.13, 0.07, 0.015), verts=bm.verts)
        me = bpy.data.meshes.new('sprig'); bm.to_mesh(me); bm.free(); me.materials.append(material(f'sprig{i}', c, 0.6)); sprig.append(me)
    for x, z, r in trunks:
        if z < -3:
            for i in range(60):
                o = link(bpy.data.objects.new('s', sprig[i % 2]))
                o.location = P(x + random.gauss(0, 0.6), random.uniform(1.9, 4.2), z + random.gauss(0, 0.5))
                o.rotation_euler = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 6))
    haze((0, 2.0, -6), (26, 5, 10), 0.16, (0.72, 0.82, 0.74), 2)
    sun((-2.5, 4.5, 1.5), 6.5, (1.0, 0.86, 0.6), 0.8)
    return (2.7, 1.15, 2.5), (-0.3, 0.6, -0.2), 38, 3.2

# ---- Humanoid, underwater and assistive helpers ----
def humanoid(x=0.0, z=0.0, heading=0.0, left=(0.08, 0.05, 0.2), right=(0.08, 0.05, 0.2)):
    """left and right are (reach forward, roll outward, elbow bend) in radians."""
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/humanoid.glb'))
    root = link(bpy.data.objects.new('humanoid', None))
    root.location, root.rotation_euler = P(x, 0, z), (0, 0, heading)
    p['body'].parent = root
    for side, s, (reach, roll, bend) in (('l', 1, left), ('r', -1, right)):
        upper, fore = p['upper_' + side], p['fore_' + side]
        upper.parent, upper.location = root, P(s * 0.34, 1.6, 0)
        fore.parent, fore.location = upper, P(0, -0.37, 0)
        upper.rotation_mode = fore.rotation_mode = 'XYZ'
        upper.rotation_euler, fore.rotation_euler = (-reach, -s * roll, 0), (-bend, 0, 0)
    return root

def submarine(x, y, z, heading=0.0, tilt=0.0):
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/sub.glb'))
    root = link(bpy.data.objects.new('sub', None))
    root.location, root.rotation_euler = P(x, y, z), (0, tilt, heading)
    p['body'].parent = root
    first = True
    for sx in (-1, 1):
        for sz in (-1, 1):
            duct = p['duct'] if first else copy_part(p['duct'])
            rotor = p['rotor'] if first else copy_part(p['rotor'])
            first = False
            for o in (duct, rotor):
                o.parent, o.location = root, P(sx * 0.47, 0, sz * 0.396)
                o.rotation_mode, o.rotation_euler = 'XYZ', (math.pi / 2, 0, 0)
            rod(M['black'], (sx * 0.24, 0, sz * 0.32), (sx * 0.45, 0, sz * 0.33), 0.018).parent = root
    return root

def assist(target, base):
    p = paint_meshes(load_file(f'{ROOT}/assets/robots/assist.glb'))
    x, y, z = target
    bx, by, bz = base
    dx, dz = x - bx, z - bz
    r, dy = math.hypot(dx, dz), y - by - 0.429
    a = -math.acos(max(-1, min(1, (r * r + dy * dy - 0.986 ** 2 - 0.96 ** 2) / (2 * 0.986 * 0.96))))
    b = math.atan2(dy, r) - math.atan2(0.96 * math.sin(a), 0.986 + 0.96 * math.cos(a))
    p['base'].location = P(*base)
    for o in (p['upper'], p['fore'], p['wrist']):
        o.rotation_mode = 'XYZ'
    p['upper'].parent, p['upper'].location = p['base'], P(0, 0.429, 0)
    p['fore'].parent, p['fore'].location = p['upper'], P(0.986, 0, 0)
    p['wrist'].parent, p['wrist'].location = p['fore'], P(0.96, 0, 0)
    p['base'].rotation_mode, p['base'].rotation_euler = 'XYZ', (0, 0, -math.atan2(dz, dx))
    p['upper'].rotation_euler, p['fore'].rotation_euler = (0, -b, 0), (0, -a, 0)
    p['wrist'].rotation_euler = (0, a + b, 0)

# ---- Humanoid applications ----
def human_factory():
    hall(1.2)
    work_table(0, 0.92, 1.3, 0.7)
    scene.collection.objects[-1]
    humanoid(0, -0.72, 0, (0.75, 0.1, 0.85), (0.75, 0.1, 0.85))
    box(M['paint'], (0.5, 0.2, 0.34), (0, 1.12, -0.12), 0.03)
    for i in range(14):
        rod(M['steel'], (-0.32 + i * 0.05, 1.215, -0.2), (-0.32 + i * 0.05, 1.255, -0.06), 0.012)
    for x in (-0.45, 0.45):
        box(M['card'], (0.24, 0.16, 0.24), (x, 1.0, 0.12), 0.01)
    return (2.2, 1.9, 3.3), (0, 1.43, -0.4), 52, 3.5

def reception():
    ground(material('marble', (0.42, 0.39, 0.35), 0.08, grain=0.22, scale=1.3))
    hdri('hospital_room', 0.3, 0.6)
    wall = material('walnut', (0.09, 0.045, 0.02), 0.4, grain=0.5, scale=3)
    box(wall, (12, 3.6, 0.2), (0, 1.8, -2.2), 0.01)
    for i in range(-24, 25):
        box(wall, (0.07, 3.5, 0.06), (i * 0.19, 1.75, -2.07), 0.012)
    text_glow = glow((1.0, 0.65, 0.3), 5)
    box(text_glow, (2.6, 0.025, 0.02), (0.3, 2.55, -2.0), 0)
    box(M['white'], (1.9, 1.05, 0.6), (1.55, 0.52, -0.9), 0.08)
    box(M['orange'], (1.94, 0.06, 0.64), (1.55, 1.08, -0.9), 0.02)
    box(text_glow, (1.7, 0.02, 0.015), (1.55, 0.14, -0.59), 0)
    humanoid(-0.25, 0, 0.18, (0.05, 0.08, 0.2), (0.45, 1.25, 1.5))
    for x in (-2.2, 3.0):
        lamp((x, 3.0, 1.0), 90, (1.0, 0.82, 0.6), 0.8, (x * 0.3, 1.0, -1))
    return (1.0, 1.6, 4.3), (0.25, 1.38, -0.3), 52, 3.5

def museum():
    ground(material('oak', (0.22, 0.12, 0.05), 0.18, grain=0.4, scale=2))
    sky((0.02, 0.02, 0.022), (0.005, 0.005, 0.008), 1)
    wall = material('gallery', (0.05, 0.06, 0.075), 0.8, grain=0.06)
    box(wall, (14, 4, 0.2), (0, 2, -1.7), 0.01)
    gold = material('gilt', (0.55, 0.36, 0.08), 0.3, 1, grain=0.2, scale=40)
    for x, c in ((-1.7, (0.5, 0.08, 0.04)), (0.55, (0.05, 0.2, 0.42)), (2.8, (0.42, 0.3, 0.05))):
        box(gold, (1.28, 0.98, 0.07), (x, 1.75, -1.57), 0.025)
        box(material('art', c, 0.7, grain=0.9, scale=5), (1.12, 0.82, 0.02), (x, 1.75, -1.525), 0)
        lamp((x, 3.2, -0.5), 55, (1.0, 0.88, 0.68), 42, (x, 1.7, -1.6), 'SPOT')
        box(M['black'], (0.24, 0.1, 0.01), (x + 0.85, 1.3, -1.57), 0.002)
    humanoid(-0.55, -0.6, 0.55, (0.08, 0.06, 0.2), (0.35, 1.05, 0.5))
    for x in (-2.4, 1.4, 3.4):
        rod(gold, (x, 0, -0.55), (x, 0.9, -0.55), 0.025)
        ball(gold, (x, 0.92, -0.55), 0.045)
    rod(material('rope', (0.25, 0.01, 0.012), 0.8), (1.4, 0.88, -0.55), (3.4, 0.88, -0.55), 0.028)
    lamp((-1.5, 2.8, 2.0), 110, (1.0, 0.86, 0.7), 1.0, (-0.5, 1.2, -0.5))
    return (1.3, 1.6, 3.5), (0, 1.43, -0.8), 45, 3.2

def classroom():
    ground(material('vinyl', (0.4, 0.33, 0.24), 0.3, grain=0.1, scale=3))
    hdri('hospital_room', 0.5, 3.6)
    box(material('wall', (0.62, 0.64, 0.6), 0.8), (12, 3.4, 0.2), (0, 1.7, -1.9), 0.01)
    box(material('board', (0.012, 0.07, 0.05), 0.35, grain=0.15), (2.4, 1.15, 0.04), (0.1, 1.75, -1.78), 0.008)
    chalk = material('chalk', (0.8, 0.82, 0.78), 0.9)
    text(chalk, 'HOW ROBOTS SEE', 0.13, (0.1, 2.08, -1.755))
    text(chalk, 'sense  >  plan  >  act', 0.1, (0.1, 1.72, -1.755))
    wood = material('wood', (0.4, 0.22, 0.09), 0.35, grain=0.35, scale=6)
    for row, z in enumerate((0.7, 1.9)):
        for x in (-1.5, 0.9):
            if row == 1 and x < 0:
                continue
            box(wood, (0.9, 0.04, 0.55), (x, 0.72, z), 0.012)
            for dx in (-0.4, 0.4):
                for dz in (-0.22, 0.22):
                    rod(M['steel'], (x + dx, 0, z + dz), (x + dx, 0.7, z + dz), 0.016)
            box(M['paint'], (0.24, 0.035, 0.3), (x - 0.15, 0.76, z), 0.006)
    humanoid(-0.9, -0.9, 0.35, (0.1, 0.06, 0.2), (1.0, 0.75, 0.9))
    lamp((2, 3.0, 1.5), 120, (1.0, 0.92, 0.8), 1.5, (0, 1.0, -1))
    return (1.8, 1.75, 3.9), (-0.15, 1.38, -0.7), 46, 3.5

def text(mat, body, size, at):
    curve = bpy.data.curves.new('t', 'FONT')
    curve.body, curve.size, curve.align_x, curve.align_y, curve.extrude = body, size, 'CENTER', 'CENTER', 0.002
    curve.materials.append(mat)
    o = link(bpy.data.objects.new('t', curve)); o.location = P(*at); o.rotation_euler = (math.pi / 2, 0, 0)

def shelf_stocking():
    indoor(0.3, 2.0, True)
    racks(-1.05, -3, 7)
    humanoid(0.15, -0.28, math.pi - 0.15, (1.35, 0.12, 0.45), (1.35, 0.12, 0.45))
    box(M['card'], (0.46, 0.28, 0.34), (0.08, 1.52, -0.78), 0.012)
    box(M['white'], (0.12, 0.08, 0.004), (0.08, 1.52, -0.605), 0)
    for i in range(3):
        box(M['card'], (0.5, 0.3, 0.4), (1.15 + random.uniform(-0.03, 0.03), 0.16 + i * 0.31, 0.2), 0.012, random.uniform(-0.2, 0.2))
    return (2.7, 1.9, 2.4), (0.05, 1.4, -0.55), 45, 3.5

def inspection_panel():
    ground(floor_texture())
    hdri('empty_warehouse_01', 0.3, 5.6)
    for i in range(-2, 4):
        x = i * 0.95
        box(M['cast'], (0.92, 2.1, 0.45), (x, 1.05, -1.25), 0.02)
        box(M['white'], (0.8, 1.9, 0.02), (x, 1.05, -1.01), 0.008)
        for row in range(4):
            box(M['black'], (0.6, 0.22, 0.03), (x, 0.45 + row * 0.42, -0.99), 0.008)
            for k in range(6):
                rod(glow((0.05, 0.9, 0.25), 5) if random.random() < 0.75 else glow((1, 0.4, 0.02), 5), (x - 0.24 + k * 0.095, 0.45 + row * 0.42, -0.97), (x - 0.24 + k * 0.095, 0.45 + row * 0.42, -0.955), 0.016)
        warning_plate = box(M['yellow'], (0.18, 0.14, 0.006), (x, 1.93, -0.995), 0.003)
    humanoid(0.15, -0.3, math.pi + 0.1, (0.12, 0.08, 0.25), (1.2, 0.02, 0.35))
    for z in (0.35,):
        box(M['yellow'], (7, 0.006, 0.09), (0.5, 0.004, z), 0)
    lamp((-2, 3, 1.5), 130, (1.0, 0.86, 0.68), 1.2, (0, 1.2, -1))
    lamp((3, 2.6, 0.5), 70, (0.5, 0.68, 1.0), 1.0, (0, 1.2, -1))
    return (2.7, 1.9, 2.4), (0, 1.43, -0.75), 44, 3.5

# ---- Underwater applications ----
def sea(floor=-1.7):
    world = bpy.data.worlds.new('w'); scene.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value, bg.inputs['Strength'].default_value = (0.004, 0.05, 0.08, 1), 1.0
    ground(material('seabed', (0.12, 0.11, 0.075), 0.95, grain=0.6, scale=4), floor)
    for i in range(520):
        x, z = random.uniform(-6, 6), random.uniform(-6, 3)
        s = random.random() ** 3 * 0.35 + 0.02
        chunk(M['rock'], (x, floor + s * 0.2, z), (s, s * 0.6, s), 0.4)
    speck = material('snowfall', (0.6, 0.75, 0.75), 1, 0, (0.4, 0.65, 0.7), 0.35)
    for i in range(1600):
        ball(speck, (random.uniform(-4, 4), random.uniform(floor, 2.5), random.uniform(-4, 3)), random.uniform(0.0012, 0.0045), 1, 1)
    sun((1.0, 4.0, 1.5), 3.2, (0.45, 0.82, 0.95), 8)
    lamp((-2.5, 1.5, 2.5), 45, (0.2, 0.55, 0.9), 2.0, (0, 0, 0))
    lamp((-1.0, 1.1, 1.3), 28, (0.85, 0.95, 1.0), 1.0, (0, 0, 0))
    m = bpy.data.materials.new('water'); m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.remove(nodes['Principled BSDF'])
    vol = nodes.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value, vol.inputs['Density'].default_value = (0.2, 0.62, 0.75, 1), 0.045
    links.new(vol.outputs['Volume'], nodes['Material Output'].inputs['Volume'])
    box(m, (24, 12, 22), (0, 2, -3), 0)

def beams(at, aim):
    for side in (-1, 1):
        lamp((at[0], at[1], at[2] + side * 0.17), 45, (0.85, 0.95, 1.0), 55, (aim[0], aim[1], aim[2] + side * 0.2), 'SPOT')

def hull():
    sea(-3.0)
    steel = material('hullpaint', (0.16, 0.035, 0.025), 0.55, 0.5, grain=0.35, scale=2.5)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=80, y_segments=60, size=0.5)
    for v in bm.verts:
        a, b = v.co.x * 11, v.co.y * 5.5
        v.co = (a, 1.15 + max(0, -b) ** 2 * 0.13 + max(0, a - 3) ** 2 * 0.12, b + 0.6)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new('hull'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(steel)
    o = link(bpy.data.objects.new('hull', mesh)); o.location = P(0.5, 0, 0)
    for x in (-2.4, -0.4, 1.6, 3.6):
        rod(steel, (x, -0.4, -1.13), (x, 3.2, -1.13), 0.014)
    for i in range(1500):
        x, y = random.gauss(0.6, 1.5), random.gauss(-0.25, 0.4)
        ball(M['concrete'], (x, y, -1.15 - max(0, 0.6 - y) ** 2 * 0.13 + 0.015), random.random() ** 2 * 0.035 + 0.006, 0.6, 1)
    submarine(0, 0, 0, 0.75)
    beams((0.35, 0.1, -0.35), (1.0, -0.2, -1.2))
    return (-1.35, 0.35, 1.6), (0.1, -0.02, -0.25), 35, 3.5

def pipeline():
    sea(-1.0)
    pipe = material('pipe', (0.07, 0.09, 0.07), 0.6, 0.6, grain=0.55, scale=6)
    rod(pipe, (-8, -0.66, -0.6), (9, -0.66, -0.6), 0.3)
    for x in range(-7, 9, 2):
        rod(M['rust'], (x, -0.66, -0.6), (x + 0.09, -0.66, -0.6), 0.345)
        for k in range(10):
            a = k * math.tau / 10
            ball(M['rust'], (x - 0.015, -0.66 + 0.325 * math.cos(a), -0.6 + 0.325 * math.sin(a)), 0.028, 1, 1)
        box(M['concrete'], (0.4, 0.22, 0.8), (x + 0.9, -0.95, -0.6), 0.04)
    submarine(0, 0.22, 0, 0.3, 0.12)
    beams((0.45, 0.25, -0.1), (1.1, -0.65, -0.6))
    return (-1.5, 0.65, 1.7), (0.2, -0.1, -0.3), 34, 3.5

def fishfarm():
    sea(-3.2)
    net = material('net', (0.05, 0.07, 0.06), 0.8)
    for i in range(-24, 30):
        rod(net, (i * 0.17, -2.5, -1.5), (i * 0.17 + 1.7, 2.6, -1.5), 0.005)
        rod(net, (i * 0.17 + 1.7, -2.5, -1.5), (i * 0.17, 2.6, -1.5), 0.005)
    skin = material('fish', (0.18, 0.25, 0.28), 0.22, 0.75, grain=0.4, scale=25)
    for i in range(110):
        x, y, z = random.uniform(-4, 5), random.uniform(-1.2, 1.8), random.uniform(-4.5, -1.9)
        o = ball(skin, (x, y, z), 0.11, 1, 3); o.scale = (1.55, 0.32, 0.55)
        bm = bmesh.new()
        tail = [bm.verts.new(v) for v in ((-0.14, 0, 0), (-0.25, 0, 0.065), (-0.22, 0, 0), (-0.25, 0, -0.065))]
        bm.faces.new(tail)
        mesh = bpy.data.meshes.new('tail'); bm.to_mesh(mesh); bm.free(); mesh.materials.append(skin)
        t = link(bpy.data.objects.new('tail', mesh)); t.location = P(x, y, z)
    submarine(0, 0.1, 0, 1.25)
    beams((0.15, 0.15, -0.45), (0.4, 0.1, -1.6))
    return (-1.5, 0.5, 1.5), (0.1, 0.05, -0.35), 34, 3.2

def dam():
    sea(-2.2)
    box(M['concrete'], (14, 7, 0.5), (0, 1, -1.5), 0.02)
    for x in (-3.2, -0.4, 2.4):
        box(M['black'], (0.035, 6.8, 0.02), (x, 1, -1.24), 0)
    for y in (-1.1, 0.4, 1.9):
        box(M['black'], (14, 0.025, 0.02), (0, y, -1.24), 0)
    crack = material('crack', (0.006, 0.006, 0.005), 1)
    at = (0.55, 1.0)
    for i in range(46):
        nxt = (at[0] + random.uniform(-0.01, 0.075), at[1] - random.uniform(0.0, 0.07))
        rod(crack, (at[0], at[1], -1.238), (nxt[0], nxt[1], -1.238), 0.007)
        at = nxt
    weed = material('weed', (0.02, 0.1, 0.03), 0.7)
    for i in range(600):
        x = random.uniform(-4, 4)
        rod(weed, (x, -2.2 + random.random() * 0.15, -1.22), (x + random.uniform(-0.08, 0.08), -1.9 + random.random() ** 2 * 0.5, -1.18), 0.006)
    submarine(-0.15, 0.25, 0, 0.95)
    beams((0.15, 0.3, -0.35), (1.0, 0.4, -1.3))
    return (-1.55, 0.55, 1.45), (0.25, 0.2, -0.45), 34, 3.5

def reef():
    sea(-0.85)
    shades = ((0.6, 0.08, 0.05), (0.7, 0.35, 0.03), (0.32, 0.05, 0.28), (0.05, 0.3, 0.2), (0.75, 0.55, 0.25))
    corals = [material(f'coral{i}', c, 0.6, grain=0.35, scale=22) for i, c in enumerate(shades)]
    def branch(m, x, y, z, r, h, depth):
        tip = (x + random.uniform(-h, h) * 0.6, y + h, z + random.uniform(-h, h) * 0.6)
        rod(m, (x, y, z), tip, r)
        ball(m, tip, r * 1.25, 1, 1)
        if depth:
            for _ in range(3):
                branch(m, *tip, r * 0.68, h * 0.78, depth - 1)
    for i in range(90):
        x, z = random.uniform(-2.8, 3.5), random.uniform(-2.6, 0.9)
        m = corals[i % 5]
        if i % 3 == 0:
            ball(m, (x, -0.82, z), random.uniform(0.08, 0.22), 0.65, 3)
        else:
            branch(m, x, -0.88, z, random.uniform(0.018, 0.03), random.uniform(0.09, 0.16), 2)
    submarine(0, 0.3, 0.1, 0.45, 0.1)
    return (-1.4, 0.75, 1.8), (0.15, -0.12, -0.25), 34, 3.5

def jacket():
    sea(-3.5)
    coat = material('jacketpaint', (0.4, 0.24, 0.02), 0.6, 0.4, grain=0.5, scale=5)
    for x in (0.7, 3.6):
        rod(coat, (x, -3.5, -1.3 - x * 0.2), (x - 0.35, 5, -1.3 - x * 0.2), 0.3)
    for y in (-2.3, 0.9):
        rod(coat, (0.6, y, -1.45), (3.5, y, -2.0), 0.15)
    rod(coat, (0.6, -2.3, -1.45), (3.4, 0.9, -2.0), 0.13)
    growth = material('growth', (0.09, 0.14, 0.08), 0.8, grain=0.7, scale=12)
    for i in range(2600):
        y = random.uniform(-1.6, 1.6)
        a = random.uniform(-0.3, 3.4)
        x = 0.7 - 0.35 * (y + 3.5) / 8.5
        ball(growth if i % 5 else M['concrete'], (x + math.cos(a) * 0.3, y, -1.44 + math.sin(a) * 0.3), random.random() ** 2 * 0.032 + 0.008, 1, 1)
    submarine(-0.5, 0.05, -0.15, 0.55)
    beams((-0.15, 0.1, -0.4), (0.55, 0.0, -1.35))
    return (-1.9, 0.4, 1.3), (0.15, 0.05, -0.55), 34, 3.5

# ---- Assisted-device applications ----
def home(turn=0.4):
    ground(material('parquet', (0.24, 0.13, 0.055), 0.28, grain=0.45, scale=4))
    hdri('hospital_room', 0.35, turn)
    wall = material('warm', (0.55, 0.45, 0.34), 0.85, grain=0.05)
    box(wall, (10, 3.4, 0.2), (0, 1.7, -2.0), 0.01)
    box(glow((0.85, 0.92, 1.0), 2.2), (1.2, 1.3, 0.02), (1.5, 1.75, -1.89), 0)
    for dx in (-0.62, 0, 0.62):
        box(M['white'], (0.045, 1.36, 0.05), (1.5 + dx, 1.75, -1.87), 0.008)
    for dy in (-0.68, 0.68):
        box(M['white'], (1.29, 0.05, 0.05), (1.5, 1.75 + dy, -1.87), 0.008)
    pot = material('pot', (0.45, 0.13, 0.05), 0.6, grain=0.2)
    rod(pot, (-1.7, 0, -1.5), (-1.7, 0.45, -1.5), 0.2)
    leaf = material('house', (0.03, 0.17, 0.035), 0.5)
    for i in range(160):
        o = ball(leaf, (-1.7 + random.gauss(0, 0.17), 0.75 + random.gauss(0, 0.2), -1.5 + random.gauss(0, 0.14)), 0.08, 1, 2)
        o.scale = (1.1, 0.55, 0.12); o.rotation_euler = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0, 6))
    sun((3, 2.5, 2.5), 2.2, (1.0, 0.78, 0.52), 3)
    lamp((-2, 2.6, 1.5), 60, (1.0, 0.8, 0.6), 1.2, (0, 0.8, 0))

def dining_table():
    wood = material('table', (0.42, 0.24, 0.1), 0.25, grain=0.4, scale=7)
    box(wood, (1.9, 0.06, 1.15), (0, 0.72, 0), 0.02)
    for dx in (-0.85, 0.85):
        for dz in (-0.48, 0.48):
            box(wood, (0.08, 0.69, 0.08), (dx, 0.345, dz), 0.015)

def crockery(x, z):
    china = material('china', (0.8, 0.79, 0.75), 0.08)
    rod(china, (x, 0.752, z), (x, 0.768, z), 0.17)
    rod(china, (x, 0.768, z), (x, 0.8, z), 0.11)
    food = material('soup', (0.6, 0.22, 0.02), 0.2, grain=0.3, scale=40)
    rod(food, (x, 0.8, z), (x, 0.804, z), 0.098)
    for o in (scene.collection.objects[-1], scene.collection.objects[-2], scene.collection.objects[-3]):
        o.data.bevel_resolution = 16

def care_meal():
    home()
    dining_table()
    crockery(0.25, 0.1)
    at = (0.3, 1.12, 0.14)
    assist(at, (-0.65, 0.75, -0.2))
    rod(M['steel'], (0.3, 1.02, 0.14), (0.28, 0.9, 0.22), 0.008)
    o = ball(M['steel'], (0.27, 0.87, 0.245), 0.04, 1, 3); o.scale = (0.8, 1.25, 0.3)
    rod(material('napkin', (0.25, 0.04, 0.02), 0.85), (-0.3, 0.755, 0.2), (-0.3, 0.765, 0.2), 0.12)
    return (0.85, 1.85, 3.0), (-0.12, 1.44, -0.05), 39, 3.5

def care_drink():
    home(2.2)
    dining_table()
    china = material('mug', (0.02, 0.18, 0.32), 0.1)
    at = (0.35, 1.22, 0.15)
    assist(at, (-0.6, 0.75, -0.2))
    rod(china, (0.35, 0.98, 0.15), (0.35, 1.11, 0.15), 0.055)
    rod(M['white'], (0.35, 1.06, 0.15), (0.39, 1.3, 0.2), 0.007)
    for s in (-1, 1):
        box(M['rubber'], (0.018, 0.13, 0.04), (0.35 + s * 0.064, 1.07, 0.15), 0.006)
    box(M['white'], (0.15, 0.025, 0.07), (0.35, 1.135, 0.15), 0.008)
    crockery(-0.4, 0.15)
    return (0.85, 1.9, 3.0), (-0.1, 1.48, -0.05), 39, 3.5

def care_reading():
    home(1.3)
    dining_table()
    paper = material('paper', (0.75, 0.72, 0.62), 0.8, grain=0.06)
    ink = material('ink', (0.03, 0.03, 0.035), 0.8)
    for s in (-1, 1):
        box(paper, (0.34, 0.03, 0.44), (0.2 + s * 0.17, 0.77, 0.12), 0.006)
        for i in range(17):
            box(ink, (random.uniform(0.17, 0.27), 0.001, 0.008), (0.2 + s * 0.17, 0.786, -0.06 + i * 0.022), 0)
    box(material('cover', (0.18, 0.02, 0.015), 0.5), (0.72, 0.012, 0.47), (0.2, 0.756, 0.12), 0.004)
    o = box(paper, (0.3, 0.004, 0.43), (0.32, 0.87, 0.12), 0)
    o.rotation_euler = (0, -0.65, 0)
    assist((0.44, 1.12, 0.12), (-0.6, 0.75, -0.22))
    rod(M['steel'], (0.44, 1.02, 0.12), (0.44, 0.97, 0.12), 0.012)
    ball(M['rubber'], (0.44, 0.96, 0.12), 0.022)
    return (0.7, 2.15, 2.8), (-0.1, 1.37, 0), 39, 3.5

def care_rehab():
    home(4.6)
    dining_table()
    rail = glow((1.0, 0.3, 0.05), 2.5)
    pts = [(0.45 * math.cos(k / 40 * math.pi * 1.3 - 0.4), 1.12 + 0.17 * math.sin(k / 40 * math.pi * 1.3 - 0.4), 0.16) for k in range(41)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if i % 2 == 0:
            rod(rail, a, b, 0.007)
    at = pts[24]
    assist((at[0], at[1] + 0.14, at[2]), (-0.75, 0.75, -0.2))
    rod(M['black'], (at[0] - 0.09, at[1], at[2]), (at[0] + 0.09, at[1], at[2]), 0.03)
    rod(M['steel'], (at[0], at[1], at[2]), (at[0], at[1] + 0.05, at[2]), 0.02)
    for x, c in ((-0.6, 'paint'), (-0.38, 'orange'), (0.55, 'yellow')):
        box(M[c], (0.11, 0.11, 0.11), (x, 0.805, 0.25), 0.015)
    return (0.75, 1.95, 3.1), (-0.17, 1.49, -0.02), 39, 3.5

def care_kitchen():
    home(3.0)
    body_ = material('cabinet', (0.28, 0.35, 0.3), 0.4, grain=0.08)
    box(body_, (2.4, 0.72, 0.65), (0.25, 0.36, -0.1), 0.015)
    top = material('stone', (0.18, 0.17, 0.16), 0.12, grain=0.6, scale=14)
    box(top, (2.46, 0.05, 0.7), (0.25, 0.745, -0.1), 0.01)
    for x in (-0.55, 0.25, 1.05):
        box(body_, (0.76, 0.3, 0.02), (x, 0.53, 0.235), 0.008)
        rod(M['steel'], (x - 0.14, 0.58, 0.28), (x + 0.14, 0.58, 0.28), 0.014)
    glass = material('jar', (0.85, 0.9, 0.9), 0.03)
    glass.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 0.92
    for x, c in ((-0.75, (0.5, 0.2, 0.03)), (-0.52, (0.6, 0.55, 0.4)), (1.15, (0.15, 0.05, 0.02))):
        rod(material('dry', c, 0.8, grain=0.6, scale=60), (x, 0.775, -0.25), (x, 0.9, -0.25), 0.067)
        rod(glass, (x, 0.772, -0.25), (x, 0.97, -0.25), 0.075)
        rod(M['copper'], (x, 0.97, -0.25), (x, 0.995, -0.25), 0.078)
    at = (0.45, 1.2, 0.1)
    assist(at, (-0.6, 0.77, -0.12))
    for s in (-1, 1):
        box(M['rubber'], (0.02, 0.13, 0.045), (0.45 + s * 0.084, 1.06, 0.1), 0.006)
    box(M['white'], (0.2, 0.03, 0.08), (0.45, 1.115, 0.1), 0.01)
    rod(glass, (0.45, 0.98, 0.1), (0.45, 1.1, 0.1), 0.072)
    rod(M['orange'], (0.45, 1.1, 0.1), (0.45, 1.125, 0.1), 0.074)
    return (0.95, 1.85, 3.1), (-0.05, 1.46, -0.08), 39, 3.5

def care_workshop():
    hall(0.7)
    work_table(0.25, 0.75, 1.6, 0.9)
    at = (0.45, 1.15, 0.08)
    assist(at, (-0.6, 0.75, -0.18))
    box(M['cast'], (0.42, 0.14, 0.26), (0.45, 0.82, 0.08), 0.03)
    for x in (0.34, 0.56):
        rod(M['steel'], (x, 0.89, 0.08), (x, 0.9, 0.08), 0.045)
        rod(M['black'], (x, 0.9, 0.08), (x, 0.902, 0.08), 0.022)
    rod(M['black'], (0.45, 1.06, 0.08), (0.45, 0.98, 0.08), 0.034)
    rod(M['steel'], (0.45, 0.98, 0.08), (0.45, 0.9, 0.08), 0.01)
    prop('Drill_01', (-0.3, 0.75, 0.22), 2.1)
    for i in range(16):
        x, z = random.uniform(0.75, 0.98), random.uniform(0.02, 0.32)
        rod(M['steel'], (x, 0.756, z), (x + 0.05, 0.756, z + random.uniform(-0.03, 0.03)), 0.006)
    return (1.0, 1.95, 3.1), (-0.02, 1.46, -0.06), 39, 3.5

RECIPES = [palletising, grinding, painting, tending, bonding, electronics,
           substation, mine, plant, rubble, warehouse, solar,
           fulfilment, hospital_delivery, line_feeding, greenhouse, server_room, cleaning,
           turbine, bridge, powerline, stockcount, crop_scout, roof_survey,
           printing, routing, waterjet, transplanting, lab_gantry, sorting,
           weeding, orchard, haulage, snow, line_marking, forestry,
           human_factory, reception, museum, classroom, shelf_stocking, inspection_panel,
           hull, pipeline, fishfarm, dam, reef, jacket,
           care_meal, care_drink, care_reading, care_rehab, care_kitchen, care_workshop]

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
