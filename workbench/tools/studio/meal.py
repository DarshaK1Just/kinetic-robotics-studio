"""Meal assistance with the wheelchair arm of wheelchair.py: it scoops from a bowl with a spoon and holds the
spoon, level, at mouth height. No person is modelled. Metres, z up.
  blender -b -P workbench/tools/studio/meal.py -- preview|peek|stills|motion|qa <out_dir> [names | first last]"""
import math
import os
import random
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector as V

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo, materials as M, wheelchair as W  # noqa: E402
from stage import X, Y, Z, box, ease, link, run  # noqa: E402

DURATION = 10.0
BOWL_AT = V((.74, -.53, W.TABLE_TOP))
REACH, DROP = .14, .052                          # spoon bowl ahead of and below the grip
RIM_R, RIM_H, FOOD_Z = .085, .052, .027
MOUTH = V((.2, -.06, 1.12))                      # where the spoon is offered
FORWARD, INWARD = V((1, -.1, 0)).normalized(), V((.15, 1, 0)).normalized()
SCOOP_END, OFFERED = 3.9, 8.8


def path(points, t):
    """Keys (time, point); smooth between neighbours."""
    if t <= points[0][0]:
        return points[0][1].copy()
    for (t0, a), (t1, b) in zip(points, points[1:]):
        if t <= t1:
            return a.lerp(b, ease((t - t0) / (t1 - t0)))
    return points[-1][1].copy()


def spoon_at(t):
    """Centre of the spoon's bowl and the approach direction."""
    c = BOWL_AT
    keys = [(0.0, c + Z * .2), (1.2, c - FORWARD * .04 + Z * .09), (2.0, c - FORWARD * .035 + Z * (FOOD_Z - .006)),
            (2.9, c + FORWARD * .025 + Z * (FOOD_Z - .006)), (SCOOP_END, c + FORWARD * .02 + Z * .17),
            (5.6, V((.62, -.36, 1.08))), (OFFERED, MOUTH)]
    d = FORWARD.lerp(INWARD, ease((t - 4.0) / 3.6)).normalized()
    return path(keys, t), d


def grip(t):
    b, d = spoon_at(t)
    return b - d * REACH + Z * DROP, d


class Meal(W.Home):
    EXPOSURE = -.2

    def build(self):
        super().build()
        for o in [self.cup] + list(self.cup.children):
            o.hide_render = o.hide_viewport = True
        R = random.Random(4)
        m = self.m
        steel = M.metal('cutlery', (.62, .63, .64), .16, grime=.1)
        china = M.plain('bowl_china', (.06, .13, .22), .12)
        inner = M.plain('bowl_glaze', (.7, .69, .64), .1)
        rice = M.plain('khichdi', (.72, .46, .06), .45)
        pea = M.plain('pea', (.12, .28, .02), .4)
        carrot = M.plain('carrot', (.8, .18, .01), .4)
        mat = M.plain('place_mat', (.1, .13, .16), .9)
        box('place_mat', (.34, .32, .004), (BOWL_AT.x, BOWL_AT.y, W.TABLE_TOP + .002), mat, .001)
        geo.lathe('dish', tuple(BOWL_AT + Z * .004), Z, [(.001, 0), (.05, 0), (.057, .008), (RIM_R + .004, RIM_H), (RIM_R - .004, RIM_H + .002)], china, 72, cap=False, bevel=.001)
        geo.lathe('dish_inside', tuple(BOWL_AT + Z * .004), Z, [(RIM_R - .004, RIM_H + .002), (.06, .014), (.04, .008), (.001, .008)], inner, 72, cap=False, bevel=.0008)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        grain = {}
        for name, material in (('rice', rice), ('pea', pea), ('carrot', carrot)):
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            me.materials.append(material)
            grain[name] = me
        bm.free()

        def heap(n, centre, radius, height, parent=None):
            made = []
            for _ in range(n):
                a, r = R.uniform(0, math.tau), radius * math.sqrt(R.random())
                kind = 'pea' if R.random() < .04 else 'carrot' if R.random() < .03 else 'rice'
                s = R.uniform(.0035, .006) * (1.3 if kind != 'rice' else 1)
                o = link('food', grain[kind])
                o.scale = (s * R.uniform(1, 1.6), s, s * .8)
                o.rotation_euler = (R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 6))
                o.location = V(centre) + V((r * math.cos(a), r * math.sin(a), height * (1 - (r / radius)**2) * R.uniform(.6, 1)))
                if parent:
                    o.parent = parent
                made.append(o)
            return made
        heap(900, BOWL_AT + Z * .022, .054, .012)
        heap(500, BOWL_AT + Z * .018, .042, .012)
        # the spoon, drawn about the grip: +x forward
        spoon = self.spoon = geo.empty('spoon', (0, 0, 0))

        def held(o):
            o.parent = spoon
            o['machine'] = True
            return o
        held(geo.tube('spoon_handle', [(-.035, 0, 0), (.045, 0, 0), (.08, 0, -.016), (.108, 0, -.046), (REACH - .018, 0, -DROP - .001)], .0052, steel, 16))
        held(geo.cyl('spoon_grip', (-.04, 0, 0), (.03, 0, 0), .0105, m['carbon'], 24, .004))
        scoop = held(geo.lathe('spoon_bowl', (0, 0, 0), Z, [(.001, -.008), (.012, -.0065), (.019, -.002), (.022, .002), (.0205, .002), (.017, -.0015), (.011, -.0052), (.001, -.0065)], steel, 48, cap=False, bevel=.0004))
        scoop.location = (REACH, 0, -DROP)
        scoop.scale = (1.25, 1, 1)
        self.load = heap(110, (REACH, 0, -DROP - .004), .017, .009, spoon)
        for o in self.load:
            o['machine'] = True

    def pose(self, t):
        p, d = grip(t)
        sh = W.SHOULDER
        wr = p - d * W.REACH_IN
        el, _, _ = W.two_link(sh, wr, W.UPPER, W.FORE, V((-.2, -1, .35)))
        bend = (el - sh).cross(wr - el).normalized()
        for o, at in zip(self.j, (sh, el, wr)):
            o.location, o.rotation_quaternion = at, bend.to_track_quat('Z', 'Y')
        W.aim_rod(self.upper, sh.lerp(el, .08), el)
        W.aim_rod(self.fore, el.lerp(wr, .09), wr)
        yaw = math.atan2(d.y, d.x)
        for o in (self.hand, self.spoon):
            o.location, o.rotation_euler = p, (0, 0, yaw)
        for root, side in self.fingers:
            root.rotation_euler = (0, 0, side * -.06)                             # closed on the slim spoon grip
        for o in self.load:
            o.hide_render = o.hide_viewport = t < 2.6

    def camera_at(self, s, t):
        s = ease(s)
        b = spoon_at(t)[0]
        eye = V((1.6, -1.3, 1.5)).lerp(V((1.4, -.5, 1.46)), s)
        look = V((.42, -.36, .88)).lerp(b, .55)
        return eye, look, 50

    def shots(self):
        return {'room': ((2.4, -2.0, 1.75), (.2, -.15, .68), 40, 8, 5.2), 'scoop': ((1.1, -.9, 1.06), (.72, -.52, .8), 70, 5.6, 2.9),
                'offer': ((.95, -.5, 1.38), (.22, -.12, 1.1), 60, 5.6, 9.4)}

    def qa(self):
        """Spoon speed, arm reach, distance from chair, table and dish, and visibility of the spoon."""
        speed, prev, reach, chair, dish = 0, None, [], [], []
        hz = 60
        for i in range(int(DURATION * hz) + 1):
            t = i / hz
            p, d = grip(t)
            b = spoon_at(t)[0]
            wr = p - d * W.REACH_IN
            el, _, frac = W.two_link(W.SHOULDER, wr, W.UPPER, W.FORE, V((-.2, -1, .35)))
            reach.append(frac)
            if prev is not None:
                speed = max(speed, (b - prev).length * hz)
            prev = b.copy()
            samples = [(el.lerp(W.SHOULDER, k / 8), .034) for k in range(0, 6)] + [(el.lerp(wr, k / 8), .03) for k in range(9)]
            samples += [(wr.lerp(p, k / 4), .03) for k in range(1, 4)]
            for q, r in samples:
                chair.append(self.tree.find_nearest(q)[3] - r)
            flat = math.hypot(b.x - BOWL_AT.x, b.y - BOWL_AT.y)
            if b.z - .008 < BOWL_AT.z + RIM_H + .006:                             # the spoon is down at rim height
                dish.append(RIM_R - .008 - flat - .028)
        hidden = []
        for f in range(int(DURATION * 24)):
            t = f / 24
            self.at(t)
            eye = self.camera_at(f / (DURATION * 24 - 1), t)[0]
            name = self.first_hit(eye, spoon_at(t)[0] + Z * .006, through=('food', 'spoon_bowl', 'spoon_handle'), stop_short=.03)
            if name:
                hidden.append((f, name))
        return dict(seconds=DURATION, spoon_tilt_deg=0.0, peak_spoon_speed_m_s=round(speed, 3), assumed_assistive_speed_limit_m_s=.3, peak_arm_extension=round(max(reach), 3),
                    min_arm_to_chair_mm=round(min(chair) * 1000), min_spoon_to_dish_wall_mm=round(min(dish) * 1000, 1), camera_frames_spoon_hidden=len(hidden),
                    hidden_by=sorted({n for _, n in hidden}), person_modelled=False,
                    method='scripted kinematics; no person, mouth detection, force limiting, user input or food physics modelled')


if __name__ == '__main__':
    run(Meal, 'meal', DURATION)
