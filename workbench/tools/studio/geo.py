"""Modelling helpers. Everything is built in world metres (Z up) with box-projected UVs in metres,
so the same image textures work in Cycles and in the exported GLB."""
import math
import bmesh
import bpy
from mathutils import Matrix, Vector

V = Vector


def obj(name, bm, mat, smooth=True, bevel=0.0, angle=32, parent=None):
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('UVMap')
    tile = mat.get('tile', 1.0) if mat else 1.0
    for f in bm.faces:
        n = f.normal
        i = max(range(3), key=lambda k: abs(n[k]))
        a, b = [(1, 2), (0, 2), (0, 1)][i]
        for l in f.loops:
            l[uv].uv = (l.vert.co[a] / tile, l.vert.co[b] / tile)
        f.smooth = smooth
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle):
            e.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if bevel:
        m = o.modifiers.new('bevel', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 2, 'ANGLE', math.radians(40)
        m.harden_normals = False
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    if parent:
        keep(o, parent)
    return o


def keep(o, parent):
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()


def box(name, size, at, mat, bevel=.003, rot=None, parent=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    m = Matrix.Translation(at) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*size, 1))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return obj(name, bm, mat, False, bevel, parent=parent)


def basis(d):
    d = V(d).normalized()
    u = d.orthogonal().normalized()
    return u, d.cross(u), d


def rings(name, loops, mat, cap=True, **kw):
    """Skin a list of equal-length vertex loops."""
    bm = bmesh.new()
    rows = [[bm.verts.new(p) for p in loop] for loop in loops]
    n = len(rows[0])
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap:
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
    return obj(name, bm, mat, **kw)


def lathe(name, origin, axis, profile, mat, seg=48, **kw):
    """Profile is (radius, height along axis)."""
    u, v, d = basis(axis)
    o = V(origin)
    loops = [[o + d * h + (u * math.cos(t) + v * math.sin(t)) * max(r, 1e-4) for t in (2 * math.pi * i / seg for i in range(seg))]
             for r, h in profile]
    return rings(name, loops, mat, **kw)


def cyl(name, p0, p1, r, mat, seg=32, bevel=.002, **kw):
    d = V(p1) - V(p0)
    return lathe(name, p0, d, [(r, 0), (r, d.length)], mat, seg, bevel=bevel, **kw)


def superellipse(c, u, v, a, b, n=3.0, seg=48):
    out = []
    for i in range(seg):
        t = 2 * math.pi * i / seg
        x, y = math.cos(t), math.sin(t)
        out.append(V(c) + V(u) * (a * math.copysign(abs(x)**(2 / n), x)) + V(v) * (b * math.copysign(abs(y)**(2 / n), y)))
    return out


def loft(name, sections, mat, **kw):
    """Cast-looking housing: sections of (centre, u, v, half width, half height[, squareness])."""
    return rings(name, [superellipse(*s) for s in sections], mat, **kw)


def spline(pts, step=.012):
    pts = [V(p) for p in pts]
    ext = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        n = max(2, int((p2 - p1).length / step))
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t**3))
    out.append(pts[-1])
    return out


def tube_loops(points, r, seg=14, pitch=0.0, depth=0.0):
    loops, run, u = [], 0.0, None
    for i, p in enumerate(points):
        d = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        u = d.orthogonal().normalized() if u is None else (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        if i:
            run += (p - points[i - 1]).length
        rr = r + (depth * math.cos(2 * math.pi * run / pitch) if pitch else 0)
        loops.append([p + (u * math.cos(t) + v * math.sin(t)) * rr for t in (2 * math.pi * k / seg for k in range(seg))])
    return loops


def tube(name, pts, r, mat, seg=14, pitch=0.0, depth=0.0, **kw):
    step = pitch / 5 if pitch else max(r, .01)
    return rings(name, tube_loops(spline(pts, step), r, seg, pitch, depth), mat, angle=60, **kw)


_bolts = {}


def bolt(at, normal, mat, r=.007, parent=None):
    """Socket-head screw with washer; one mesh shared by all of a size."""
    key = (round(r, 4), mat.name)
    if key not in _bolts:
        o = lathe('bolt', (0, 0, 0), (0, 0, 1), [(r * 1.45, 0), (r * 1.45, r * .22), (r, r * .24), (r, r * .95), (r * .86, r * 1.1),
                                                 (r * .52, r * 1.1), (r * .5, r * .55)], mat, seg=18)
        _bolts[key] = o.data
        bpy.data.objects.remove(o)
    o = bpy.data.objects.new('bolt', _bolts[key])
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = V(normal).normalized().to_track_quat('Z', 'Y')
    o['detail'] = True
    bpy.context.view_layer.update()
    if parent:
        keep(o, parent)
    return o


def bolt_circle(at, axis, radius, count, mat, r=.006, parent=None, phase=0.0):
    u, v, d = basis(axis)
    for i in range(count):
        t = 2 * math.pi * i / count + phase
        bolt(V(at) + (u * math.cos(t) + v * math.sin(t)) * radius, d, mat, r, parent)


def text(body, at, mat, size=.04, rot=(math.pi / 2, 0, 0), parent=None):
    c = bpy.data.curves.new('label', 'FONT')
    c.body, c.size, c.align_x, c.align_y = body, size, 'CENTER', 'CENTER'
    o = bpy.data.objects.new('label', c)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = at, rot
    c.materials.append(mat)
    o['detail'] = True
    bpy.context.view_layer.update()
    if parent:
        keep(o, parent)
    return o


def empty(name, at, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    bpy.context.view_layer.update()
    if parent:
        keep(o, parent)
        bpy.context.view_layer.update()
    return o
