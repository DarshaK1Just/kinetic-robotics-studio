# Builds Kinetic's six-axis arm and exports it for the web.
#   blender -b -P tools/arm.py
# Points are written in the web scene's axes (y up); P() converts them.
# Joint distances must match SHOULDER, UPPER, FORE and FLANGE in app/robot-models.js.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

SHOULDER, UPPER, FORE, FLANGE = 1.044, 1.218, 1.16, 0.365
TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)

def P(x, y, z):
    return Vector((x, -z, y))

MATS = {}
for name, color in dict(orange=(1, .13, .01), white=(.8, .82, .84), black=(.008, .009, .011),
                        steel=(.43, .46, .5), rubber=(.004, .004, .005), glow=(1, .2, .02)).items():
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    MATS[name] = m

part = None
PARTS = {}

def finish(bm, mat, bevel=0.0, segments=2):
    mesh = bpy.data.meshes.new(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(MATS[mat])
    for f in mesh.polygons:
        f.use_smooth = True
    mesh.set_sharp_from_angle(angle=math.radians(38))
    o = bpy.data.objects.new(mat, mesh)
    bpy.context.collection.objects.link(o)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, segments, 'ANGLE', math.radians(38)
        b.harden_normals = True
    PARTS[part].append(o)
    return o

def frame(axis):
    a = P(*axis).normalized()
    u = a.orthogonal().normalized()
    return a, u, a.cross(u)

def turn(mat, profile, at=(0, 0, 0), axis=(0, 1, 0), steps=48, bevel=0.0):
    """Lathe a [(radius, along)] outline around an axis."""
    a, u, v = frame(axis)
    o = P(*at)
    bm = bmesh.new()
    rings = [[bm.verts.new(o + a * h + (u * math.cos(i * TAU / steps) + v * math.sin(i * TAU / steps)) * max(r, 1e-4))
              for i in range(steps)] for r, h in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finish(bm, mat, bevel)

def cylinder(mat, r, length, at, axis=(0, 0, 1), bevel=None, steps=48):
    h = length / 2
    return turn(mat, [(r, -h), (r, h)], at, axis, steps, min(r, length) * .12 if bevel is None else bevel)

def loft(mat, sections, steps=44):
    """A cast shell through rounded-rectangle sections: (height, centre x, half x, half z, squareness)."""
    # Catmull-Rom between sections gives one continuous surface.
    rows = []
    for i in range(len(sections) - 1):
        p0, p1, p2, p3 = (sections[max(0, min(len(sections) - 1, i + k))] for k in (-1, 0, 1, 2))
        for s in range(4):
            t = s / 4
            rows.append([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3)])
    rows.append(list(sections[-1]))
    bm = bmesh.new()
    rings = []
    for y, cx, hx, hz, n in rows:
        ring = []
        for i in range(steps):
            c, s = math.cos(i * TAU / steps), math.sin(i * TAU / steps)
            ring.append(bm.verts.new(P(cx + hx * math.copysign(abs(c) ** (2 / n), c), y,
                                       hz * math.copysign(abs(s) ** (2 / n), s))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finish(bm, mat, .012)

def plate(mat, size, at, bevel=.012):
    bm = bmesh.new()
    sx, sy, sz = size
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sz, sy), verts=bm.verts)
    bmesh.ops.translate(bm, vec=P(*at), verts=bm.verts)
    return finish(bm, mat, bevel)

def bolt(at, axis, r=.017):
    """A socket-head screw: washer, head and hex recess."""
    a = Vector(axis).normalized()
    p = Vector(at)
    turn('steel', [(r * 1.45, 0), (r * 1.45, r * .25)], at, axis, 12)
    turn('steel', [(r, r * .2), (r, r * .95), (r * .55, r * 1.0), (r * .5, r * .55)], at, axis, 12)
    turn('black', [(r * .48, r * .55), (r * .48, r * .6)], tuple(p), axis, 6)

def ring_of_bolts(centre, axis, radius, count, size=.017, phase=0.0):
    a, u, v = frame(axis)
    for i in range(count):
        k = i * TAU / count + phase
        off = (u * math.cos(k) + v * math.sin(k)) * radius
        bolt((centre[0] + off.x, centre[1] + off.z, centre[2] - off.y), axis, size)

def hose(points, r, ribs=True):
    """Corrugated cable conduit with a clamp fitting at each end."""
    pts = [P(*p) for p in points]
    path = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = (pts[max(0, min(len(pts) - 1, i + k))] for k in (-1, 0, 1, 2))
        for s in range(18):
            t = s / 18
            path.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    path.append(pts[-1])
    bm = bmesh.new()
    steps, length, normal, rings = 10, 0.0, None, []
    for i, p in enumerate(path):
        tangent = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        normal = tangent.orthogonal() if normal is None else normal - tangent * normal.dot(tangent)
        normal.normalize()
        side = tangent.cross(normal)
        if i:
            length += (p - path[i - 1]).length
        radius = r * (1 + (.11 * math.sin(length * TAU / (r * .9)) if ribs else 0))
        rings.append([bm.verts.new(p + (normal * math.cos(k * TAU / steps) + side * math.sin(k * TAU / steps)) * radius)
                      for k in range(steps)])
    for low, high in zip(rings, rings[1:]):
        for i in range(steps):
            j = (i + 1) % steps
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    finish(bm, 'rubber')
    for end, near in ((0, 1), (-1, -2)):
        d = points[near], points[end]
        axis = tuple(b - a for a, b in zip(*d))
        turn('steel', [(r * 1.35, -r * 1.2), (r * 1.35, r * .4), (r * 1.1, r * .8)], points[end], axis, 24, r * .1)

def motor(at, axis, r, length):
    """Servo motor: finned barrel, end cap, encoder and connector."""
    a = Vector(axis).normalized()
    along = lambda d: tuple(Vector(at) + a * d)
    turn('black', [(r * .8, 0), (r * .8, length)], at, axis, 40, .006)
    for i in range(7):
        turn('black', [(r, length * (.1 + i * .105)), (r, length * (.15 + i * .105))], at, axis, 40, .004)
    turn('steel', [(r * .88, length), (r * .88, length + .02), (r * .55, length + .035)], at, axis, 40, .006)
    cylinder('black', r * .28, .05, along(length + .055), axis)

def joint(r, width, shell):
    """Joint housing along z: recessed seam, machined caps, bolt circles and status ring."""
    h = width / 2
    turn(shell, [(r * .9, -h * .74), (r, -h * .66), (r, -h * .08), (r * .965, -h * .05), (r * .965, h * .05),
                 (r, h * .08), (r, h * .66), (r * .9, h * .74)], axis=(0, 0, 1), bevel=.012)
    for s in (-1, 1):
        turn('black', [(r * .93, h * .72), (r * .93, h * .8)], axis=(0, 0, s), bevel=.006)
        turn(shell, [(r * .88, h * .8), (r * .86, h * .94), (r * .72, h)], axis=(0, 0, s), bevel=.01)
        turn('steel', [(r * .46, h), (r * .46, h * 1.06), (r * .34, h * 1.09)], axis=(0, 0, s), bevel=.007)
        turn('glow', [(r * .6, h * .995), (r * .6, h * 1.012), (r * .555, h * 1.012), (r * .555, h * .995)], axis=(0, 0, s))
        ring_of_bolts((0, 0, s * h), (0, 0, s), r * .73, 10, r * .05)
        ring_of_bolts((0, 0, s * h * 1.09), (0, 0, s), r * .22, 4, r * .04, .4)

def start(name, height=0.0):
    global part
    part = name
    PARTS[name] = []

# Floor plate and pedestal.
start('base')
turn('black', [(.52, 0), (.52, .055), (.49, .085)], bevel=.012)
ring_of_bolts((0, .085, 0), (0, 1, 0), .455, 8, .03, .39)
turn('orange', [(.405, .085), (.41, .13), (.385, .19), (.31, .34), (.29, .52), (.315, .565), (.315, .598)], bevel=.014)
turn('black', [(.325, .598), (.325, .615)], bevel=.004)
plate('black', (.2, .19, .08), (-.34, .22, 0), .025)
for z in (-.09, 0, .09):
    cylinder('steel', .03, .07, (-.46, .22, z), (1, 0, 0))
    cylinder('black', .022, .05, (-.51, .22, z), (1, 0, 0))

# Turntable with shoulder forks and the base-axis motor.
start('yaw')
turn('orange', [(.32, .62), (.335, .65), (.33, .72), (.28, .75)], bevel=.012)
ring_of_bolts((0, .75, 0), (0, 1, 0), .25, 12, .016)
loft('orange', [(.72, -.02, .25, .25, 3.2), (.86, -.05, .24, .27, 3.6), (1.0, -.08, .17, .25, 3.0), (1.06, -.1, .1, .22, 2.4)])
for s in (-1, 1):
    loft('orange', [(.74, 0, .22, .045, 3), (.92, 0, .19, .05, 2.6), (SHOULDER, 0, .18, .05, 2.2), (1.18, 0, .1, .04, 2)]
         ).location = P(0, 0, s * .355)
motor((-.2, .93, -.16), (-1, .18, 0), .12, .2)
plate('steel', (.012, .06, .16), (-.3, .8, .14), .003)

# Upper arm: a single cast link with a raised side rib and dress pack.
start('shoulder')
joint(.29, .62, 'orange')
loft('orange', [(0.02, 0, .2, .17, 2.4), (.2, -.012, .155, .14, 3.4), (.55, -.02, .118, .12, 4.2),
                (.9, -.008, .128, .128, 3.6), (UPPER, 0, .16, .15, 2.2)])
for s in (-1, 1):
    plate('black', (.085, UPPER * .46, .012), (-.014, UPPER * .52, s * .123), .005)
    for y in (.34, .52, .70, .86):
        bolt((-.014, y, s * .129), (0, 0, s), .011)
motor((.07, .06, .3), (0, 0, 1), .11, .15)
hose([(-.17, .1, .17), (-.29, .38, .18), (-.27, .8, .19), (-.2, 1.08, .21), (-.12, UPPER + .06, .25)], .036)
for y in (.42, .86):
    plate('black', (.13, .035, .05), (-.19, y, .165), .008)

# Forearm: counterweighted elbow, slim tube and wrist motors.
start('elbow')
joint(.225, .52, 'orange')
loft('orange', [(-.24, -.09, .09, .13, 2.6), (-.1, -.1, .15, .18, 3.6), (.12, -.06, .17, .18, 3.2),
                (.34, 0, .13, .135, 2.4), (.4, 0, .12, .12, 2)])
for s in (-1, 1):
    motor((-.16, -.04, s * .085), (-1, -.25, 0), .078, .15)
turn('black', [(.128, .38), (.135, .4), (.135, .45), (.128, .47)], bevel=.006)
ring_of_bolts((0, .47, 0), (0, 1, 0), .108, 10, .012)
turn('orange', [(.118, .45), (.125, .5), (.105, .82), (.096, .98), (.108, 1.02), (.108, 1.07), (.085, 1.1)], bevel=.008)
turn('glow', [(.1135, .73), (.1115, .752)])
for s in (-1, 1):
    loft('orange', [(.98, 0, .075, .022, 2.6), (1.08, 0, .085, .028, 2.4), (FORE, 0, .095, .03, 2), (1.24, 0, .06, .022, 2)]
         ).location = P(0, 0, s * .155)
hose([(-.13, -.02, .23), (-.24, .3, .17), (-.18, .66, .14), (-.14, .94, .15), (-.09, FORE - .02, .19)], .029)
plate('steel', (.13, .04, .06), (-.14, .66, .12), .007)

# Wrist and tool flange.
start('wrist')
joint(.128, .27, 'white')
loft('white', [(.04, 0, .095, .095, 2.4), (.16, 0, .085, .085, 2.6), (FLANGE - .07, 0, .072, .072, 2)])
turn('black', [(.08, FLANGE - .075), (.08, FLANGE - .055)], bevel=.004)
turn('steel', [(.098, FLANGE - .055), (.098, FLANGE - .012), (.07, FLANGE)], bevel=.006)
ring_of_bolts((0, FLANGE - .012, 0), (0, 1, 0), .078, 6, .01)

# One mesh per material in each moving part keeps drawing cheap.
deps = bpy.context.evaluated_depsgraph_get()
for name, objects in PARTS.items():
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    by_mat = {}
    for o in objects:
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        mesh.transform(Matrix.Translation(o.location))
        clone = bpy.data.objects.new(o.name, mesh)
        bpy.context.collection.objects.link(clone)
        by_mat.setdefault(mesh.materials[0].name, []).append(clone)
    for o in objects:
        bpy.data.objects.remove(o)
    for mat, clones in by_mat.items():
        with bpy.context.temp_override(active_object=clones[0], selected_editable_objects=clones):
            bpy.ops.object.join()
        clones[0].name = f'{name}_{mat}'
        clones[0].parent = root

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'robots', 'arm.glb')
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True,
                          export_texcoords=False, export_animations=False)
tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
print('exported', os.path.getsize(out) // 1024, 'KB', tris, 'triangles')
