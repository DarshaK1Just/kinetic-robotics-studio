"""Shared base for the later benchmarks: scene reset, camera, render settings and the preview/stills/motion/qa runner."""
import json
import os
import sys
import time
import bpy
from mathutils import Vector as V

import geo, materials as M  # noqa: E402

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
FPS = 24


def ease(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


def link(name, me, parent=None):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    return o


def box(name, size, at, mat, bevel=.004, turn=0.0, parent=None):
    o = geo.box(name, size, (0, 0, 0), mat, min(bevel, min(size) * .35))
    o.location, o.rotation_euler = at, (0, 0, turn)
    if parent:
        o.parent = parent
    return o


def rod(name, length, r0, r1, mat, seg=28):
    """A tapered part from the origin along +Z, aimed each frame with aim_rod."""
    o = geo.lathe(name, (0, 0, 0), Z, [(r0 * .6, -r0 * .4), (r0, r0 * .2), (r0 * .94, length * .4), (r1, length - r1 * .4), (r1 * .6, length)], mat, seg, bevel=.002)
    o.rotation_mode = 'QUATERNION'
    return o


def aim_rod(o, a, b):
    o.location, o.rotation_quaternion = a, (b - a).to_track_quat('Z', 'Y')


def area(name, at, energy, size, target, colour=(1, .97, .93)):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.size, data.color = energy, size, colour
    o = link(name, data)
    o.location, o.rotation_euler = at, (V(target) - V(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def slab(name, x0, x1, y0, y1, mat, z=0.0):
    """A flat floor with UVs in metres."""
    me = bpy.data.meshes.new(name)
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    me.from_pydata([(x, y, z) for x, y in pts], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, co in enumerate(pts):
        uv.data[i].uv = co
    me.materials.append(mat)
    return link(name, me)


class Stage:
    EXPOSURE = 0.0
    WORLD = ((.35, .4, .46, 1), .4)
    MOTION_FSTOP = 5.6

    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        s = self.s = bpy.context.scene
        self.build()
        self.cam = link('camera', bpy.data.cameras.new('camera'))
        s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .005
        world = s.world = bpy.data.worlds.new('room')
        world.use_nodes = True
        bg = world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = self.WORLD

    def at(self, t):
        self.pose(t)
        bpy.context.view_layer.update()

    def aim(self, eye, target, lens, fstop=None):
        c = self.cam
        c.location = eye
        c.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens = lens
        c.data.dof.use_dof = bool(fstop)
        if fstop:
            c.data.dof.aperture_fstop, c.data.dof.focus_distance = fstop, (V(target) - V(eye)).length
        bpy.context.view_layer.update()

    def first_hit(self, eye, target, through=(), stop_short=.01):
        """Name of whatever blocks the line from eye to target, looking through the named objects."""
        eye, target = V(eye), V(target)
        d = (target - eye).normalized()
        p, deps = eye, bpy.context.evaluated_depsgraph_get()
        for _ in range(10):
            if (target - p).length <= stop_short:
                return None
            ok, loc, _n, _i, obj, _m = self.s.ray_cast(deps, p, d, distance=(target - p).length - stop_short)
            if not ok:
                return None
            name = obj.name.split('.')[0]
            if name not in through:
                return name
            p = loc + d * .0005
        return None

    def engine(self, width, height, samples):
        s = self.s
        s.render.engine = 'CYCLES'
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        c = s.cycles
        c.device, c.samples, c.adaptive_threshold, c.use_denoising, c.denoiser = 'GPU', samples, .013, True, 'OPENIMAGEDENOISE'
        c.sample_clamp_indirect = 5
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
        s.view_settings.exposure = float(os.environ.get('EXPOSURE', self.EXPOSURE))

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def run(cls, name, duration):
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = cls()
    stats = {}
    if mode == 'qa':
        res = sc.qa()
        json.dump(res, open(f'{out}/qa-{name}.json', 'w'), indent=1)
        print('QA', json.dumps(res))
        return
    if mode in ('motion', 'peek'):
        n = int(duration * FPS)
        pick = None if mode == 'motion' else {0, n // 3, 2 * n // 3, n - 1}
        sc.engine(*((1920, 1080, 64) if mode == 'motion' else (640, 360, 40)))
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, n)
        for f in range(first, last):
            if pick and f not in pick:
                continue
            sc.at(f / FPS)
            eye, look, lens = sc.camera_at(f / (n - 1), f / FPS)
            sc.aim(eye, look, lens, sc.MOTION_FSTOP)
            stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 144) if full else (640, 360, 48)))
        for shot, (eye, target, lens, fstop, t) in sc.shots().items():
            if rest and shot not in rest:
                continue
            sc.at(t)
            sc.aim(eye, target, lens, fstop)
            stats[shot] = sc.render(f'{out}/{shot}.png')
            print('RENDERED', shot, stats[shot], flush=True)
    stats['_scene'] = dict(objects=len(sc.s.objects))
    json.dump(stats, open(f'{out}/stats_{mode}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)
