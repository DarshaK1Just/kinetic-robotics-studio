"""Welding benchmark: builds the scene and renders stills, direction tests or the motion preview.
  blender -b -P workbench/tools/studio/weld.py -- directions|stills|motion|frame <out_dir> [names or first last]"""
import json
import math
import os
import sys
import time
import bpy
from mathutils import Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cell, fx, geo, kinematics as K, materials as M, robot  # noqa: E402

FPS = 24


class Scene:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M._cache.clear()
        geo._bolts.clear()
        self.s = bpy.context.scene
        self.mats = cell.build()
        self.cycle = K.Cycle()
        self.arm = robot.Robot()
        # A second, idle cell further down the hall gives the building its depth.
        self.other = robot.Robot(at=(6.6, 3.9, 0), name='arm2', detail=False)
        self.other.set_pose(self.cycle.home)
        geo.box('table2', (.8, .9, .05), (7.64, 3.9, .81), self.mats['table'], .004)
        for x in (7.34, 7.94):
            for y in (3.55, 4.25):
                geo.box('table2_leg', (.07, .07, .79), (x, y, .395), self.mats['structure'], .004)
        cell.fence(5.4, 8.8, 2.6, self.mats)
        self.weld = fx.Weld(self.cycle)
        self.lights = []
        self.cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
        self.s.collection.objects.link(self.cam)
        self.s.camera = self.cam
        self.cam.data.sensor_width, self.cam.data.clip_start = 36, .03
        self.world = bpy.data.worlds.new('sky')
        self.s.world = self.world
        self.world.use_nodes = True

    def at(self, t):
        self.arm.set_pose(self.cycle.pose(t))
        self.weld.update(t)
        bpy.context.view_layer.update()

    def pose_keys(self, t, frame):
        self.arm.set_pose(self.cycle.pose(t))
        for j in self.arm.joints:
            j.keyframe_insert('rotation_euler', frame=frame)

    def lighting(self, direction):
        for o in self.lights:
            bpy.data.objects.remove(o)
        self.lights = []
        sky, sky_w, bay_w, key_w, lamp, exposure = dict(
            night=((.012, .02, .045), 6, 14, 0, 2.5, .35),
            day=((.62, .72, .9), 120, 48, 190, 14, .35),
            engineering=((.75, .78, .82), 240, 90, 160, 12, -.25),
            neutral=((.8, .8, .8), 160, 110, 130, 2, -.35))[direction]
        bg = self.world.node_tree.nodes['Background']
        bg.inputs[0].default_value, bg.inputs[1].default_value = (*sky, 1), 1.0
        self.mats['lamp'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = lamp
        self.s.view_settings.exposure = exposure

        def area(at, power, colour, size, aim=None):
            l = bpy.data.lights.new('area', 'AREA')
            l.energy, l.color, l.size = power, colour, size
            o = bpy.data.objects.new('area', l)
            self.s.collection.objects.link(o)
            o.location = at
            o.rotation_euler = (V(aim or (at[0], at[1], 0)) - V(at)).to_track_quat('-Z', 'Y').to_euler()
            self.lights.append(o)
        for x in (-3, 3, 9):
            for y in (-4, 0, 4):
                area((x, y, 6.9), sky_w, (.8, .88, 1), 1.3)
        for x in (-4.4, 1.1, 6.6):
            for y in (-4.5, 0, 4.5):
                area((x, y, 5.05), bay_w, (1, .9, .76), .4)
        if key_w:
            area((-2.6, -3.0, 3.6), key_w, (1, .95, .88), 1.6, (.8, 0, .9))
            area((3.6, 1.2, 2.9), key_w * .55, (.75, .85, 1), .9, (.8, 0, .9))   # cool rim from the back

    def camera(self, eye, target, lens, fstop=None, focus=None):
        c = self.cam
        c.location = eye
        c.rotation_euler = (V(target) - V(eye)).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens = lens
        c.data.dof.use_dof = bool(fstop)
        if fstop:
            c.data.dof.aperture_fstop = fstop
            c.data.dof.focus_distance = (V(focus or target) - V(eye)).length
        bpy.context.view_layer.update()

    def engine(self, width, height, samples, noise=.012):
        s = self.s
        s.render.engine = 'CYCLES'
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        c = s.cycles
        c.device, c.samples, c.adaptive_threshold, c.use_denoising = 'GPU', samples, noise, True
        c.denoiser = 'OPENIMAGEDENOISE'
        c.sample_clamp_indirect, c.max_bounces, c.volume_step_rate, c.volume_max_steps = 6, 8, .5, 256
        s.render.use_persistent_data = True
        s.render.resolution_x, s.render.resolution_y = width, height
        s.render.image_settings.file_format, s.render.image_settings.color_depth = 'PNG', '8'
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'

    def render(self, path):
        self.s.render.filepath = path
        start = time.time()
        bpy.ops.render.render(write_still=True)
        return round(time.time() - start, 1)


def shots(sc):
    """name: (light, weld time offset, eye, target, lens, f-stop)"""
    tip = tuple(K.fk(sc.cycle.pose(sc.cycle.time_of('weld') + 16))[0])
    return {
        'wide': ('day', 16, (-1.62, -1.76, 2.15), (.95, .12, .82), 26, 4.0),
        'medium': ('day', 16, (-.28, -1.7, 1.55), (.74, -.02, 1.07), 40, 2.8),
        'macro': ('day', 16, (.66, -.42, 1.05), (tip[0] - .012, tip[1], tip[2] + .012), 100, 8.0),
        'alternate': ('day', 16, (2.35, -1.45, 2.05), (.55, .15, .95), 32, None),
        'neutral': ('neutral', None, (-.85, -1.7, 1.8), (.55, -.02, .98), 35, None),
    }


DIRECTIONS = {
    'A_night_arc': ('night', 16, (-.55, -1.35, .92), (.8, 0, 1.08), 35, 2.8),
    'B_day_documentary': ('day', 16, (-2.5, -3.25, 1.62), (.75, .05, 1.0), 40, 3.2),
    'C_engineering_overhead': ('engineering', 16, (-2.0, -1.75, 3.6), (.55, .15, .6), 32, None),
}


MOTION, CUT = 5 * FPS, 84


def motion_frames(cycle):
    """Two takes. 3.5 s: the torch comes down and the arc strikes. Cut to 13 s later, 1.5 s close on the growing bead."""
    weld_at = cycle.time_of('weld')
    for f in range(MOTION):
        if f < CUT:
            s = K.ease(f / (CUT - 1))
            eye = V((-.3, -1.75, 1.55)).lerp(V((.55, -.85, 1.2)), s)
            target = V((.74, -.1, 1.07)).lerp(V((.93, -.12, .9)), s)
            yield f, weld_at - 2.2 + f / FPS, tuple(eye), tuple(target), 42 + 22 * s, 3.5
        else:
            s = (f - CUT) / (MOTION - 1 - CUT)
            t = weld_at + 16 + (f - CUT) / FPS
            tip = V(K.fk(cycle.pose(t))[0])
            eye = V((.64, -.44, 1.07)).lerp(V((.67, -.40, 1.045)), s)
            yield f, t, tuple(eye), tuple(tip + V((-.014, -.012, .014))), 85, 8.0


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    mode, out, rest = args[0], args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    sc = Scene()
    stats = {}
    if mode == 'motion':
        sc.engine(1920, 1080, 64, .02)
        sc.lighting('day')
        first, last = (int(rest[0]), int(rest[1])) if rest else (0, MOTION)
        frames = list(motion_frames(sc.cycle))
        sc.s.render.use_motion_blur, sc.s.render.motion_blur_shutter = True, .5
        for f, t, eye, target, lens, fstop in frames:
            if first <= f < last:
                lo, hi = (CUT, MOTION - 1) if f >= CUT else (0, CUT - 1)
                for n in (max(f - 1, lo), f, min(f + 1, hi)):              # neighbours give Cycles the blur
                    _, tn, e, g, ln, _f = frames[n]
                    sc.pose_keys(tn, n)
                    sc.camera(e, g, ln)
                    for path, owner in (('location', sc.cam), ('rotation_euler', sc.cam), ('lens', sc.cam.data)):
                        owner.keyframe_insert(path, frame=n)
                sc.s.frame_set(f)
                sc.at(t)
                sc.camera(eye, target, lens, fstop, tuple(K.fk(sc.cycle.pose(t))[0]))
                stats[f'{f:04}'] = sc.render(f'{out}/{f:04}.png')
    else:
        full = mode == 'stills'
        sc.engine(*((1920, 1080, 192) if full else (960, 540, 64)))
        table = shots(sc) if full else DIRECTIONS
        for name, (light, offset, eye, target, lens, fstop) in table.items():
            if rest and name not in rest:
                continue
            sc.lighting(light)
            t = sc.cycle.time_of('weld') + offset if offset is not None else sc.cycle.time_of('approach') + 1.2
            sc.at(t)
            sc.camera(eye, target, lens, fstop, tuple(K.fk(sc.cycle.pose(t))[0]) if name != 'wide' else None)
            stats[name] = sc.render(f'{out}/{name}.png')
            print('RENDERED', name, stats[name], flush=True)
    tris = 0
    deps = bpy.context.evaluated_depsgraph_get()
    for inst in deps.object_instances:
        if inst.object.type == 'MESH':
            tris += sum(len(p.vertices) - 2 for p in inst.object.data.polygons)
    images = [i for i in bpy.data.images if i.size[0] and i.source == 'FILE']
    stats['_scene'] = dict(objects=len(sc.s.objects), triangles=tris, textures=len(images),
                           texture_mb=round(sum(i.size[0] * i.size[1] * 4 * 1.33 for i in images) / 1e6))
    json.dump(stats, open(f'{out}/stats_{mode}_{rest[0] if rest else "all"}.json', 'w'), indent=1)
    print('STATS', stats['_scene'], flush=True)


if __name__ == '__main__':
    main()
