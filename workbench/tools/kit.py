# Shared modelling helpers for Kinetic's Blender scripts.
# Points are written in the web scene's axes (y up); P() converts them.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

TAU = math.tau
bpy.ops.wm.read_factory_settings(use_empty=True)

def P(x, y, z):
    return Vector((x, -z, y))

MATS = {}
for name, color in dict(orange=(1, .13, .01), white=(.8, .82, .84), black=(.008, .009, .011),
                        steel=(.43, .46, .5), yellow=(.9, .45, .01), visor=(.004, .006, .01), rubber=(.004, .004, .005), glow=(1, .2, .02)).items():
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

def text(mat, body, size, at, normal=(0, 0, 1), up=(0, 1, 0)):
    """Raised lettering on a flat face."""
    curve = bpy.data.curves.new('text', 'FONT')
    curve.body, curve.size, curve.extrude = body, size, .0012
    curve.align_x = curve.align_y = 'CENTER'
    curve.resolution_u = 3
    temp = bpy.data.objects.new('text', curve)
    bpy.context.collection.objects.link(temp)
    mesh = bpy.data.meshes.new_from_object(temp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(temp)
    z, y = P(*normal).normalized(), P(*up).normalized()
    frame3 = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    mesh.transform(Matrix.Translation(P(*at)) @ frame3)
    mesh.materials.clear()
    mesh.materials.append(MATS[mat])
    o = bpy.data.objects.new(mat, mesh)
    bpy.context.collection.objects.link(o)
    PARTS[part].append(o)

def warning(at, normal, size=.07):
    """A yellow hazard triangle with its exclamation mark."""
    n = P(*normal).normalized()
    y = P(0, 1, 0)
    x = y.cross(n)
    bm = bmesh.new()
    c = P(*at)
    pts = [c + y * size * .62, c - y * size * .38 - x * size * .58, c - y * size * .38 + x * size * .58]
    low = [bm.verts.new(p) for p in pts]
    high = [bm.verts.new(p + n * .002) for p in pts]
    bm.faces.new(high)
    for i in range(3):
        bm.faces.new((low[i], low[(i + 1) % 3], high[(i + 1) % 3], high[i]))
    finish(bm, 'yellow')
    text('black', '!', size * .6, (at[0] + normal[0] * .0032, at[1] - size * .06, at[2] + normal[2] * .0032), normal)

def export(asset):
    """One mesh per material in each part keeps drawing cheap."""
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

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'robots', asset + '.glb')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_apply=True,
                              export_texcoords=False, export_animations=False)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print('exported', os.path.getsize(out) // 1024, 'KB', tris, 'triangles')
