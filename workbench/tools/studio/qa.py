"""Adversarial checks for the welding benchmark. No rendering.
  blender -b -P workbench/tools/studio/qa.py -- out.json [motion|collisions|static]
Limits of this check: overlaps are surface intersections (a part fully inside another is not seen), robot parts are
convex hulls (conservative), and payload, wrist moment, stiffness and heat are not checked at all."""
import json
import math
import os
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinematics as K, weld  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
OUT, ONLY = args[0], args[1] if len(args) > 1 else None
report = {}


def save():
    json.dump(report, open(OUT, 'w'), indent=1)


def motion(cycle):
    """Joint limits, speed, acceleration, continuity, wrist singularity and tool contact over the whole cycle."""
    dt = 1 / 96
    ts = np.arange(0, cycle.duration, dt)
    Q = np.array([cycle.pose(t) for t in ts])
    Vq = np.diff(Q, axis=0) / dt
    A = np.diff(Vq, axis=0) / dt
    line = [i for i, t in enumerate(ts) if cycle.leg(t)[0] in ('approach', 'preflow', 'weld', 'crater', 'retract')]
    tips = [K.fk(Q[i]) for i in range(len(Q))]
    angle = max(math.degrees(math.acos(min(1, float(np.dot(tips[i][1], K.DIRECTION))))) for i in line)
    off = [float(np.hypot(tips[i][0][0] - K.SEAM_X, tips[i][0][2] - K.SEAM_Z)) for i, t in enumerate(ts) if cycle.arc_on(t)]
    weld_i = [i for i, t in enumerate(ts) if cycle.leg(t)[0] == 'weld']
    speed = [float(np.linalg.norm(tips[i + 1][0] - tips[i][0]) / dt) for i in weld_i[:-1]]
    manip = [float(np.linalg.svd(K.jacobian(Q[i]), compute_uv=False)[-1]) for i in range(0, len(Q), 8)]
    j5_line = float(np.degrees(np.abs(Q[line, 4]).min()))
    return dict(samples=len(ts), hz=96, cycle_s=round(cycle.duration, 1),
                limit_margin_deg=[round(float(x), 1) for x in np.degrees(np.minimum(Q - K.LO, K.HI - Q).min(0))],
                peak_speed_pct=[round(float(x), 1) for x in np.abs(Vq).max(0) / K.VMAX * 100],
                peak_accel_deg_s2=[round(float(x)) for x in np.degrees(np.abs(A).max(0))],
                largest_step_deg=round(float(np.degrees(np.abs(np.diff(Q, axis=0)).max())), 3),
                min_abs_j5_on_straight_moves_deg=round(j5_line, 1), min_singular_value=round(min(manip), 4),
                torch_angle_error_deg=round(angle, 4), tip_off_seam_while_arc_on_mm=round(max(off) * 1000, 4),
                travel_speed_mm_s=dict(mean=round(float(np.mean(speed)) * 1000, 2), max=round(max(speed) * 1000, 2), target=round(K.TRAVEL * 1000, 2)))


def mesh_of(o, deps, hull=False):
    e = o.evaluated_get(deps)
    me = e.to_mesh()
    if me is None or not me.polygons:
        e.to_mesh_clear()
        return None
    verts = [v.co.copy() for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    e.to_mesh_clear()
    if hull:
        bm = bmesh.new()
        for v in verts:
            bm.verts.new(v)
        res = bmesh.ops.convex_hull(bm, input=list(bm.verts))
        bmesh.ops.delete(bm, geom=res['geom_interior'], context='VERTS')
        bm.verts.index_update()
        verts = [v.co.copy() for v in bm.verts]
        polys = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
    return verts, polys


def world(o, data):
    m = o.matrix_world
    return [m @ v for v in data[0]], data[1]


def aabb(verts):
    return np.array([[min(v[i] for v in verts) for i in range(3)], [max(v[i] for v in verts) for i in range(3)]])


def near(a, b, gap=0.0):
    return bool(np.all(a[0] - gap <= b[1]) and np.all(b[0] - gap <= a[1]))


def scene_sets(sc):
    deps = bpy.context.evaluated_depsgraph_get()
    arm = set(sc.arm.parts)
    statics = []
    for o in sc.s.objects:
        if o.type in {'MESH', 'CURVE', 'FONT'} and o not in arm and not o.get('fx') and not o.get('detail'):
            data = mesh_of(o, deps)
            if data:
                verts, polys = world(o, data)
                statics.append((o.name, aabb(verts), verts, polys))
    parts = []
    for o in sc.arm.parts:
        if o.type != 'MESH' or o.get('wire') or o.get('detail') or o.get('hose'):
            continue
        data = mesh_of(o, deps, hull=True)
        parts.append((o, o['link'], o.name, data))
    return statics, parts


def collisions(sc):
    """Robot against itself, and robot and hoses against the cell, through the whole cycle."""
    sc.at(0)
    statics, parts = scene_sets(sc)
    stat = [(n, box, BVHTree.FromPolygons(v, p)) for n, box, v, p in statics]
    cycle = sc.cycle
    times = sorted(set(np.arange(0, cycle.duration, 1 / 12).round(5)) |
                   set(np.arange(cycle.time_of('weld') - 1.35, cycle.time_of('weld') + 2.65, 1 / 96).round(5)))
    found = {}

    def hit(kind, a, b, t):
        key = f'{kind}: {a} / {b}'
        e = found.setdefault(key, dict(first_s=round(float(t), 2), samples=0))
        e['samples'] += 1
    # Pairs that already touch at home are joints or mountings, not collisions.
    deps = bpy.context.evaluated_depsgraph_get()
    for t in times:
        sc.arm.set_pose(cycle.pose(t))
        deps.update()
        moved = []
        for o, link, name, data in parts:
            verts, polys = world(o, data)
            moved.append((link, name, aabb(verts), BVHTree.FromPolygons(verts, polys)))
        hoses = []
        for o, r, pitch, depth, anchors in sc.arm.hoses:
            verts = [v.co.copy() for v in o.data.vertices]
            polys = [list(p.vertices) for p in o.data.polygons]
            links = {a[0] for a in anchors if len(a) == 2} | {x[0] for a in anchors if len(a) == 3 for x in a[:2]}
            trim = 12 * 3                                   # the ends sit inside their own glands
            inner = [p for p in polys if min(p) >= trim and max(p) < len(verts) - trim]
            hoses.append((o.name, links, aabb(verts), BVHTree.FromPolygons(verts, inner), verts))
        for i, (la, na, ba, ta) in enumerate(moved):
            for lb, nb, bb, tb in moved[i + 1:]:
                if abs(la - lb) > 1 and near(ba, bb) and ta.overlap(tb):
                    hit('self', f'link{la} {na}', f'link{lb} {nb}', t)
            if la:
                for n, box, tree in stat:
                    if near(ba, box) and ta.overlap(tree):
                        hit('cell', f'link{la} {na}', n, t)
        for hn, links, hb, ht, hv in hoses:
            for la, na, ba, ta in moved:
                if la not in links and not any(abs(la - k) == 0 for k in links) and near(hb, ba) and ht.overlap(ta):
                    hit('hose-arm', hn, f'link{la} {na}', t)
            for n, box, tree in stat:
                if near(hb, box) and ht.overlap(tree):
                    hit('hose-cell', hn, n, t)
    return dict(times_checked=len(times), robot_parts=len(parts), cell_objects=len(stat), overlapping_pairs=len(found),
                pairs={k: v for k, v in sorted(found.items(), key=lambda kv: -kv[1]['samples'])[:60]})


def static(sc):
    """Unsupported objects in the cell, and the camera path of the motion shot."""
    sc.at(sc.cycle.time_of('weld') + 1)
    statics, _ = scene_sets(sc)
    trees = [BVHTree.FromPolygons(v, p) for _, _, v, p in statics]
    floating = []
    for i, (name, box, verts, polys) in enumerate(statics):
        touching = False
        for j, (n2, b2, v2, p2) in enumerate(statics):
            if i == j or not near(box, b2, .004):
                continue
            if trees[i].overlap(trees[j]) or any((trees[j].find_nearest(v, .004))[0] is not None for v in verts[::max(1, len(verts) // 160)]) \
                    or any((trees[i].find_nearest(v, .004))[0] is not None for v in v2[::max(1, len(v2) // 160)]):
                touching = True
                break
        if not touching:
            floating.append([name, [round(float(x), 3) for x in box[0]]])
    return dict(objects=len(statics), unsupported=len(floating), examples=floating[:25])


def camera(sc):
    """Clearance of the swept camera path, what it sees, and whether the torch tip stays visible."""
    sc.lighting('day')
    frames = list(weld.motion_frames(sc.cycle))
    sc.at(frames[0][1])
    statics, _ = scene_sets(sc)
    verts, polys = [], []
    for _, _, v, p in statics:
        base = len(verts)
        verts += v
        polys += [[base + i for i in q] for q in p]
    cell_tree = BVHTree.FromPolygons(verts, polys)
    per, sweep = [], []
    for k, (f, t, eye, target, lens, fstop) in enumerate(frames):
        sc.at(t)
        sc.camera(eye, target, lens, fstop, tuple(K.fk(sc.cycle.pose(t))[0]))
        deps = bpy.context.evaluated_depsgraph_get()
        nxt = eye if k + 1 in (weld.CUT, len(frames)) else frames[k + 1][2]      # the cut is not a movement
        for s in range(8):
            p = V(eye).lerp(V(nxt), s / 8)
            d = cell_tree.find_nearest(p)[3]
            arm = min(((o.matrix_world @ v.co - p).length for o in sc.arm.parts if o.type == 'MESH' for v in (o.data.vertices[i] for i in range(0, len(o.data.vertices), 7))), default=9)
            sweep.append(min(d, arm))
        frame = [sc.cam.matrix_world @ v for v in sc.cam.data.view_frame(scene=sc.s)]
        tr, br, bl, tl = frame
        origin = sc.cam.matrix_world.translation
        empty = arm_px = 0
        for j in range(27):
            for i in range(48):
                u, v = (i + .5) / 48, (j + .5) / 27
                d = (tl.lerp(tr, u).lerp(bl.lerp(br, u), v) - origin).normalized()
                ok, loc, _n, _i, o, _m = sc.s.ray_cast(deps, origin, d)
                empty += not ok
                arm_px += bool(ok and o.name in {q.name for q in sc.arm.parts})
        tip = V(K.fk(sc.cycle.pose(t))[0])
        d = tip - origin
        ok, loc, _n, _i, o, _m = sc.s.ray_cast(deps, origin, d.normalized(), distance=d.length - .02)
        blocker = o.name if ok and not o.get('fx') else None
        from bpy_extras.object_utils import world_to_camera_view as w2c
        uv = w2c(sc.s, sc.cam, tip)
        per.append(dict(frame=f, tip_in_frame=bool(.05 < uv.x < .95 and .05 < uv.y < .95), tip_blocked_by=blocker,
                        empty_pct=round(100 * empty / 1296, 1), robot_pct=round(100 * arm_px / 1296, 1)))
    step = [float((V(frames[i + 1][2]) - V(frames[i][2])).length) * weld.FPS for i in range(len(frames) - 1) if i + 1 != weld.CUT]
    return dict(cuts_at=[weld.CUT], frames=len(per), swept_samples=len(sweep), min_clearance_m=round(float(min(sweep)), 3), near_clip_m=sc.cam.data.clip_start,
                peak_camera_speed_m_s=round(max(step), 3), tip_out_of_frame=[p['frame'] for p in per if not p['tip_in_frame']],
                tip_blocked={p['frame']: p['tip_blocked_by'] for p in per if p['tip_blocked_by']},
                max_empty_pct=max(p['empty_pct'] for p in per), robot_pct=[min(p['robot_pct'] for p in per), max(p['robot_pct'] for p in per)])


sc = weld.Scene()
for name, fn in (('motion', lambda: motion(sc.cycle)), ('camera', lambda: camera(sc)), ('static', lambda: static(sc)), ('collisions', lambda: collisions(sc))):
    if ONLY and name != ONLY:
        continue
    report[name] = fn()
    save()
    print('QA', name, json.dumps(report[name])[:1500], flush=True)
