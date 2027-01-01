# Kinematic check of the proposed welding arm, before any modelling.
# Numerical IK along the whole motion, then joint limits, speeds and accelerations.
#   <blender folder>/5.3/python/bin/python3.* workbench/tools/checks/weld_reach.py   (needs numpy)
# Link lengths, limits and speeds: ledger weld-001, weld-003. Joint zero convention is ours: lower arm up, forearm level.
# This proves reach and speed only. It is not a collision, load or accuracy check.
import numpy as np
LO = np.radians([-170, -90, -85, -190, -150, -450]); HI = np.radians([170, 155, 155, 190, 150, 450])
VMAX = np.radians([260, 235, 260, 430, 450, 700])
TOOL, NECK, TRAVEL, AIR, DT = .38, np.radians(22), .40 / 60, .60, 1 / 48   # m, rad, m/s weld, m/s peak air move (assumed), s

def rot(axis, a):
    c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])

def fk(q):
    """Torch tip and the direction the wire points."""
    R = rot('z', q[0]); p = R @ [.15, 0, .45]
    R = R @ rot('y', q[1]); p = p + R @ [0, 0, .615]
    R = R @ rot('y', q[2]); p = p + R @ [0, 0, .2] + R @ [.64, 0, 0]
    R = R @ rot('x', q[3]) @ rot('y', q[4]); p = p + R @ [.1, 0, 0]
    R = R @ rot('x', q[5]); p = p + R @ [.25, 0, 0]
    R = R @ rot('y', NECK)
    return p + R @ [TOOL - .25, 0, 0], R @ [1, 0, 0]

def solve(p, d, q, rest):
    for _ in range(80):
        a, b = fk(q); e = np.concatenate([p - a, .3 * (d - b)])
        if np.abs(e).max() < 1e-6: break
        J = np.zeros((6, 6))
        for k in range(6):
            h = q.copy(); h[k] += 1e-6; a2, b2 = fk(h); J[:, k] = np.concatenate([a2 - a, .3 * (b2 - b)]) / 1e-6
        Ji = J.T @ np.linalg.inv(J @ J.T + 1e-8 * np.eye(6))
        q = q + np.clip(Ji @ e + (np.eye(6) - Ji @ J) @ (rest - q) * .05, -.2, .2)
    return q, np.linalg.norm(p - fk(q)[0])

def ease(n): t = np.linspace(0, 1, n); return 10 * t**3 - 15 * t**4 + 6 * t**5
# Table top 0.80 m above the robot base plate's floor; base on a 0.30 m plinth, so the seam is at z = 0.55.
a, b = np.array([.95, -.15, .55]), np.array([.95, .15, .55]); up = np.array([-.10, 0, .18])
work = np.array([np.cos(np.pi / 4), 0, -np.sin(np.pi / 4)]); push = np.radians(10)
d = np.cos(push) * work + np.sin(push) * np.array([0, 1, 0])
home = np.array([.80, -.45, 1.05])
def leg(p, q, v): n = int(np.ceil(1.875 * np.linalg.norm(q - p) / v / DT)) + 2; return [p + (q - p) * s for s in ease(n)]
path = leg(home, a + up, AIR) + leg(a + up, a, .12) + [a] * 20
n = int(np.linalg.norm(b - a) / TRAVEL / DT); path += [a + (b - a) * i / n for i in range(n + 1)] + [b] * 20 + leg(b, b + up, .12) + leg(b + up, home, AIR)
rest = np.radians([0, 10, 20, 0, 30, 0]); q = rest.copy(); Q, worst = [], 0
for p in path: q, e = solve(p, d, q, rest); Q.append(q); worst = max(worst, e)
Q = np.array(Q); V = np.diff(Q, axis=0) / DT; A = np.diff(V, axis=0) / DT
print(f'steps {len(Q)}, whole move {len(Q) * DT:.1f} s of which weld {n * DT:.1f} s, worst tip error {worst * 1000:.4f} mm')
for k in range(6):
    print(f'J{k + 1} range {np.degrees(Q[:, k].min()):7.1f} to {np.degrees(Q[:, k].max()):7.1f}  room to limit {np.degrees(min((Q[:, k] - LO[k]).min(), (HI[k] - Q[:, k]).min())):6.1f} deg  peak {np.degrees(np.abs(V[:, k]).max()):6.1f} of {np.degrees(VMAX[k]):.0f} deg/s  accel {np.degrees(np.abs(A[:, k]).max()):7.0f} deg/s2')
ok = worst < 1e-4 and (Q > LO).all() and (Q < HI).all() and (np.abs(V).max(0) < VMAX).all()
print('PASS' if ok else 'FAIL')
