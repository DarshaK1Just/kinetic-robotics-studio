"""Web version of the welding cell: modifiers applied, meshes merged per joint and material, 1K textures,
the weld cycle baked onto the joints. Also writes the expected torch-tip positions for the parity check.
  blender -b -P workbench/tools/studio/export.py -- <out_dir>"""
import json
import os
import sys
import bpy
import numpy as np
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinematics as K, materials as M, robot, weld  # noqa: E402

out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
sc = weld.Scene()
sc.at(0)
arm = sc.arm


def flat(mat, cache={}):
    if mat is None or mat.name in cache:
        return cache.get(mat.name) if mat else None
    m = bpy.data.materials.new('web_' + mat.name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    P = N['Principled BSDF']
    if 'web' in mat:
        r, g, b, rough, metal = mat['web']
        P.inputs['Base Color'].default_value = (r, g, b, 1)
    elif 'web_scan' in mat:
        asset, (r, g, b, rough, metal, sat) = mat['web_scan'], mat['web_values']
        for name, socket, data in (('color.jpg', 'Base Color', False), ('normal.jpg', 'Normal', True)):
            path = f'{out}/{mat.name if name == "color.jpg" else asset}_{name}'
            if not os.path.exists(path):
                img = bpy.data.images.load(f'{M.LIB}/{asset}/{name}')
                img.scale(1024, 1024)
                if name == 'color.jpg':            # bake in the tint and desaturation the render shader applies
                    px = np.empty(1024 * 1024 * 4, np.float32)
                    img.pixels.foreach_get(px)
                    px = px.reshape(-1, 4)
                    grey = px[:, :3] @ np.array((.21, .72, .07), np.float32)
                    rgb = grey[:, None] + (px[:, :3] - grey[:, None]) * sat
                    px[:, :3] = np.clip(rgb * np.array((r, g, b), np.float32) ** (1 / 2.2), 0, 1)
                    img.pixels.foreach_set(px.ravel())
                img.filepath_raw, img.file_format = path, 'JPEG'
                img.save()
            tex = N.new('ShaderNodeTexImage')
            tex.image = bpy.data.images.load(path, check_existing=True)
            if data:
                tex.image.colorspace_settings.name = 'Non-Color'
                nm = N.new('ShaderNodeNormalMap')
                L.new(tex.outputs[0], nm.inputs['Color'])
                L.new(nm.outputs[0], P.inputs[socket])
            else:
                L.new(tex.outputs[0], P.inputs[socket])
    else:
        src = mat.node_tree.nodes.get('Principled BSDF')
        for key in ('Base Color', 'Alpha', 'Emission Color', 'Emission Strength'):
            P.inputs[key].default_value = src.inputs[key].default_value
        rough, metal = src.inputs['Roughness'].default_value, src.inputs['Metallic'].default_value
        if src.inputs['Alpha'].default_value < 1:
            m.surface_render_method = 'BLENDED'
    P.inputs['Roughness'].default_value, P.inputs['Metallic'].default_value = rough, metal
    cache[mat.name] = m
    return m


# Freeze every mesh, then merge by (joint, material).
deps = bpy.context.evaluated_depsgraph_get()
groups, drop = {}, []
joints = {j.name: j for j in arm.joints}
skip = {o.name for o in sc.other.parts}
for o in list(sc.s.objects):
    if o.type not in {'MESH', 'CURVE', 'FONT'}:
        continue
    if o.get('fx') or o.get('hose') or o.name in skip or o.name.startswith(('grit', 'offcut', 'wire_offcut', 'stain')):
        drop.append(o)
        continue
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))
    if not me.polygons:
        drop.append(o)
        continue
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    else:
        me.uv_layers[0].name = 'UVMap'
    link = o.get('link')
    parent = arm.root if link == 0 else arm.joints[link - 1] if link else None
    material = flat(me.materials[0] if me.materials else None)
    me.materials.clear()
    if material:
        me.materials.append(material)
    n = bpy.data.objects.new(o.name + '_w', me)
    sc.s.collection.objects.link(n)
    n.matrix_world = o.matrix_world
    groups.setdefault((parent.name if parent else '', material.name if material else ''), []).append(n)
    drop.append(o)
world = {n.name: n.matrix_world.copy() for g in groups.values() for n in g}
for o in drop:
    bpy.data.objects.remove(o)
merged = []
for (parent, material), objs in groups.items():
    for o in objs:
        o.matrix_world = world[o.name]
    with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs):
        bpy.ops.object.join()
    o = objs[0]
    o.name = f'{parent or "cell"}__{material}'
    merged.append((o, parent))
bpy.context.view_layer.update()
for o, parent in merged:
    if parent:
        m = o.matrix_world.copy()
        o.parent = bpy.data.objects[parent]
        o.matrix_parent_inverse = o.parent.matrix_world.inverted()
        o.matrix_world = m
for o in [o for o in sc.s.objects if o.type not in {'MESH', 'EMPTY'} or o.name.startswith('arm2')]:
    bpy.data.objects.remove(o)

# Bake the weld cycle onto the joints.
fps = sc.s.render.fps = 30
cycle = sc.cycle
sc.s.frame_start, sc.s.frame_end = 0, int(cycle.duration * fps)
for f in range(0, sc.s.frame_end + 1, 2):
    q = cycle.pose(f / fps)
    for k, j in enumerate(arm.joints):
        e = [0, 0, 0]
        e['xyz'.index(K.AXES[k])] = float(q[k])
        j.rotation_euler = e
        j.keyframe_insert('rotation_euler', frame=f)
bpy.ops.export_scene.gltf(filepath=f'{out}/weld-cell.glb', export_format='GLB', export_apply=False, export_animations=True,
                          export_animation_mode='SCENE', export_force_sampling=True, export_frame_range=True,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6, export_cameras=False, export_lights=False)
tips = [dict(t=round(f / fps, 4), tip=[float(x) for x in K.fk(cycle.pose(f / fps))[0]]) for f in range(0, sc.s.frame_end + 1, 60)]
tool = (K.STRAIGHT + K.REACH * float(__import__('math').cos(K.NECK)), 0, -K.REACH * float(__import__('math').sin(K.NECK)))
def anchor(a):                       # conduit anchor in the local frame of its joint
    if len(a) == 3:
        return [anchor(a[0]), anchor(a[1]), a[2]]
    return [a[0], [float(x) for x in V(a[1]) - V(robot.Z0[a[0]])]]


hoses = [dict(name=n, r=r, points=[anchor(a) for a in anchors]) for n, r, _p, _d, _m, anchors in arm.hose_defs]
weld_times = dict(on=cycle.time_of('weld'), off=cycle.time_of('retract'), a=[K.SEAM_X, float(K.A[1]), K.SEAM_Z], speed=.40 / 60)
json.dump(dict(tool=tool, tips=tips, meshes=len(merged), hoses=hoses, weld=weld_times), open(f'{out}/expected.json', 'w'))
print('EXPORTED', os.path.getsize(f'{out}/weld-cell.glb') // 1024, 'KB', len(merged), 'meshes')
