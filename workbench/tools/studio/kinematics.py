"""Six-axis welding arm: forward and inverse kinematics and the timed weld cycle. Pure numpy.
Link lengths, limits, speeds: ledger weld-001 and weld-003. Zero pose is ours: lower arm up, forearm level."""
import numpy as np

LO = np.radians([-170, -90, -85, -190, -150, -450])
HI = np.radians([170, 155, 155, 190, 150, 450])
VMAX = np.radians([260, 235, 260, 430, 450, 700])
AXES = 'zyyxyx'
PLINTH = .30                                   # m, robot base plate above the floor
# Translation from each joint frame to the next, then the tool.
LINKS = [(0, 0, PLINTH), (.15, 0, .45), (0, 0, .615), (0, 0, .20), (.64, 0, 0), (.10, 0, 0)]
STRAIGHT, NECK, REACH = .25, np.radians(22), .13      # torch: straight length, bend, nozzle-to-wire-tip
SEAM_Z, SEAM_X = .85, .95                      # weld seam in the world
A, B = np.array([SEAM_X, -.15, SEAM_Z]), np.array([SEAM_X, .15, SEAM_Z])
WORK, PUSH = np.radians(45), np.radians(10)
DIRECTION = np.array([np.cos(WORK) * np.cos(PUSH), np.sin(PUSH), -np.sin(WORK) * np.cos(PUSH)])
TRAVEL = .40 / 60                              # m/s, 0.40 m/min (ledger weld-027)
REST = np.radians([0, 5, 15, 0, 35, 0])
UP = np.array([-.10, 0, .16])                  # approach and retract offset from the seam
ROLL = np.radians(-150)                         # torch roll about the wire, chosen by best_roll()


def rot(axis, a):
    c, s = np.cos(a), np.sin(a)
    return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]],
                     'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]],
                     'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])


def frames(q):
    """World (rotation, origin) of the floor frame and of each of the six joints."""
    R, p, out = np.eye(3), np.zeros(3), [(np.eye(3), np.zeros(3))]
    for k in range(6):
        p = p + R @ LINKS[k]
        R = R @ rot(AXES[k], q[k])
        out.append((R, p))
    return out


def fk(q):
    """Wire tip and the direction the wire points."""
    R, p = frames(q)[-1]
    p = p + R @ [STRAIGHT, 0, 0]
    R = R @ rot('y', NECK)
    return p + R @ [REACH, 0, 0], R @ [1, 0, 0]


def tool_rotation(q):
    return frames(q)[-1][0] @ rot('y', NECK)


def target_rotation(roll):
    """Wire along DIRECTION; roll turns the torch (and its neck) about the wire."""
    x = DIRECTION
    z = np.array([0, 0, 1.]) - x * x[2]
    z /= np.linalg.norm(z)
    return np.column_stack([x, np.cross(z, x), z]) @ rot('x', roll)


def _error(q, p, R):
    a, _ = fk(q)
    C = tool_rotation(q)
    return np.concatenate([p - a, .3 * .5 * sum(np.cross(C[:, i], R[:, i]) for i in range(3))])


def jacobian(q):
    a, C = fk(q)[0], tool_rotation(q)
    J = np.zeros((6, 6))
    for k in range(6):
        h = q.copy()
        h[k] += 1e-6
        C2 = tool_rotation(h)
        J[:, k] = np.concatenate([fk(h)[0] - a, .3 * .5 * sum(np.cross(C[:, i], C2[:, i]) for i in range(3))]) / 1e-6
    return J


def solve(p, q, roll=None):
    """Damped least squares to the full torch pose (position, wire direction and roll)."""
    R = target_rotation(ROLL if roll is None else roll)
    for _ in range(100):
        e = _error(q, p, R)
        if np.abs(e).max() < 1e-9:
            break
        J = jacobian(q)
        q = q + np.clip(np.linalg.solve(J.T @ J + 1e-8 * np.eye(6), J.T @ e), -.25, .25)
    return q


def ease(s):
    return 10 * s**3 - 15 * s**4 + 6 * s**5


class Cycle:
    """Home, joint move in, straight approach, weld, straight retract, joint move home."""

    def __init__(self):
        up = UP
        qa = solve(A + up, REST.copy())
        home = qa + np.radians([-32, -8, -10, 0, 6, 0])
        qs = solve(A, qa.copy())
        qe = solve(B, qs.copy())
        qu = solve(B + up, qe.copy())
        weld = np.linalg.norm(B - A) / TRAVEL
        self.legs = []
        t = 0
        for name, kind, dur, x, y in (('move in', 'joint', 1.6, home, qa), ('approach', 'line', 1.8, A + up, A),
                                      ('preflow', 'hold', .35, qs, None), ('weld', 'weld', weld, A, B),
                                      ('crater', 'hold', 1.2, qe, None), ('retract', 'line', 1.6, B, B + up),
                                      ('move out', 'joint', 1.6, qu, home)):
            self.legs.append((name, kind, t, dur, x, y))
            t += dur
        self.duration, self.home, self._seed = t, home, {'approach': qa, 'weld': qs, 'retract': qe}

    def leg(self, t):
        for l in self.legs:
            if t < l[2] + l[3]:
                return l
        return self.legs[-1]

    def time_of(self, name):
        return next(l[2] for l in self.legs if l[0] == name)

    def pose(self, t):
        name, kind, start, dur, x, y = self.leg(t)
        s = np.clip((t - start) / dur, 0, 1)
        if kind == 'joint':
            return x + (y - x) * ease(s)
        if kind == 'hold':
            return x.copy()
        if kind == 'weld':                     # constant travel speed with short smooth ends
            r = .25 / dur
            s = (s * s / (2 * r) if s < r else 1 - r - (1 - s)**2 / (2 * r) if s > 1 - r else s - r / 2) / (1 - r)
        else:
            s = ease(s)
        return solve(x + (y - x) * s, self._seed[name].copy())

    def arc_on(self, t):
        return self.leg(t)[0] in ('weld', 'crater')

    def welded(self, t):
        """Length of finished bead in metres."""
        if t < self.time_of('weld'):
            return 0.
        return float(np.clip(fk(self.pose(min(t, self.time_of('crater'))))[0][1] - A[1], 0, B[1] - A[1]))


def best_roll(step=5):
    """Roll angles that keep every straight move inside the limits and farthest from the wrist singularity."""
    out = []
    pts = [A + UP, A, (A + B) / 2, B, B + UP]
    for deg in range(-180, 180, step):
        best = None
        for seed in (REST, np.radians([0, 20, 0, 180, -40, -180]), np.radians([0, 0, 0, 0, 60, 0])):
            q, Q, ok = seed.copy(), [], True
            for p in pts:
                q = solve(p, q, np.radians(deg))
                ok &= np.abs(_error(q, p, target_rotation(np.radians(deg)))).max() < 1e-6 and (q > LO).all() and (q < HI).all()
                Q.append(q)
            Q = np.array(Q)
            if ok and (np.all(Q[:, 4] > 0) or np.all(Q[:, 4] < 0)) and np.degrees(np.abs(np.diff(Q, axis=0)).max()) < 40:
                score = (float(np.degrees(np.abs(Q[:, 4]).min())), float(np.degrees(np.minimum(Q - LO, HI - Q).min())))
                if best is None or score > best[0]:
                    best = (score, deg, np.round(np.degrees(Q[0]), 1).tolist())
        if best:
            out.append(best)
    return sorted(out, reverse=True)
