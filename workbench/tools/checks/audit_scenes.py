# Geometry audit of the factory scenes. Renders nothing.
#   blender -b -P tools/checks/audit_scenes.py -- out.json [name,name]
# Reports facts per scene: camera clearance, what fills the frame, how much robot is visible,
# robot/prop intersections, feet below the floor and props with nothing under them.
import json, os, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[sys.argv.index('--') + 1:]
REPORT, ONLY_NAMES = args[0], args[1:2]
W, H = 64, 36
ROBOT = set()
results = {}

def world_mesh(objects, deps):
    """One BVH over evaluated geometry, and the owner of each polygon."""
    verts, polys, owner = [], [], []
    for o in objects:
        e = o.evaluated_get(deps)
        me = e.to_mesh()
        if me is None or not me.polygons:
            e.to_mesh_clear()
            continue
        base, mat = len(verts), e.matrix_world
        verts.extend(mat @ v.co for v in me.vertices)
        for p in me.polygons:
            polys.append([base + i for i in p.vertices])
            owner.append(o.name)
        e.to_mesh_clear()
    return (BVHTree.FromPolygons(verts, polys) if polys else None), owner

def audit(name, scene, camera):
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    solid = []
    for o in scene.objects:
        if o.type not in {'MESH', 'CURVE', 'FONT'} or o.hide_render:
            continue
        mats = [m for m in o.data.materials if m]
        if any(n.type == 'PRINCIPLED_VOLUME' or n.type == 'VOLUME_PRINCIPLED' for m in mats if m.use_nodes for n in m.node_tree.nodes):
            continue
        solid.append(o)
    tree, owner = world_mesh(solid, deps)
    eye = camera.matrix_world.translation
    near = tree.find_nearest(eye)
    frame = [camera.matrix_world @ v for v in camera.data.view_frame(scene=scene)]
    tr, br, bl, tl = frame
    sky = floor = robot = 0
    seen = set()
    for j in range(H):
        for i in range(W):
            u, v = (i + .5) / W, (j + .5) / H
            p = tl.lerp(tr, u).lerp(bl.lerp(br, u), v)
            hit, _, index, _ = tree.ray_cast(eye, (p - eye).normalized())
            if hit is None:
                sky += 1
                continue
            o = scene.objects[owner[index]]
            seen.add(o.name)
            robot += o.name in ROBOT
            floor += max(o.dimensions) > 50
    total = W * H
    # Props meeting the robot, and the floor under it.
    big = [o for o in solid if o.name not in ROBOT and .05 < max(o.dimensions) < 50]
    rtree, rowner = world_mesh([o for o in solid if o.name in ROBOT], deps)
    meets = set()
    ptree, powner = world_mesh(big, deps)
    if rtree and ptree:
        meets = {powner[b] for a, b in rtree.overlap(ptree)}
    low = 9.0
    for o in solid:
        if o.name in ROBOT and o.type == 'MESH':
            m = o.evaluated_get(deps).matrix_world
            low = min(low, min((m @ v.co).z for v in o.data.vertices))
    floating = []
    for o in big:
        box = [o.evaluated_get(deps).matrix_world @ Vector(c) for c in o.bound_box]
        bottom = min(p.z for p in box)
        mid = sum(box, Vector()) / 8
        if bottom < .03:
            continue
        below = tree.ray_cast(Vector((mid.x, mid.y, bottom - .002)), Vector((0, 0, -1)))
        touching = False
        if below[0] is None or bottom - below[0].z > .03:
            own, _ = world_mesh([o], deps)
            touching = any(owner[b] != o.name for _, b in own.overlap(tree)) if own else False
            if not touching:
                floating.append([round(d, 2) for d in o.dimensions] + [round(bottom - (below[0].z if below[0] else 0), 2)])
    mats = {m for o in solid for m in o.data.materials if m}
    textured = sum(any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes) for m in mats if m.use_nodes)
    results[name] = dict(camera_clearance_m=round(near[3], 3), sky_pct=round(100 * sky / total, 1), bare_floor_pct=round(100 * floor / total, 1),
                         robot_pct=round(100 * robot / total, 1), objects=len(solid), props_meeting_robot=len(meets), robot_lowest_m=round(low, 3),
                         floating_props=len(floating), floating_examples=floating[:3], nearest=owner[near[2]], materials=len(mats), textured_materials=textured)
    print('AUDIT', name, results[name], flush=True)
    json.dump(results, open(REPORT, 'w'), indent=1)

source = open(HERE + '/../factory.py').read()
source = source.replace("    bpy.ops.render.render(write_still=True)\n", "    AUDIT(recipe.__name__, scene, camera)\n")
source = source.replace("    return [o for o in bpy.data.objects if o not in before]",
                        "    new = [o for o in bpy.data.objects if o not in before]\n    if '/robots/' in path:\n        ROBOTS.update(o.name for o in new)\n    return new")
source = source.replace("        c = link(child.copy())\n", "        c = link(child.copy())\n        ROBOTS.add(c.name)\n")
source = source.replace("    palette()\n    at, look", "    ROBOTS.clear()\n    palette()\n    at, look")
sys.argv = ['x', '--', '/tmp', 'preview', *ONLY_NAMES]
exec(compile(source, 'factory.py', 'exec'), {'__file__': HERE + '/../factory.py', '__name__': 'factory', 'AUDIT': audit, 'ROBOTS': ROBOT})
