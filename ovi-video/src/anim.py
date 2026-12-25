"""Procedural character animation, baked to plain keyframes (no constraints needed)."""
import bpy, numpy as np
from mathutils import Matrix
import ovi as O

V = lambda *a: np.array(a, float)
unit = lambda v: v / max(np.linalg.norm(v), 1e-9)


def rot(axis, deg):
    a = np.radians(deg)
    k = unit(np.asarray(axis, float))
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


RX, RY, RZ = (lambda d: rot((1, 0, 0), d)), (lambda d: rot((0, 1, 0), d)), (lambda d: rot((0, 0, 1), d))


def arc(a, b):
    a, b = unit(a), unit(b)
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    if s < 1e-7:
        return np.eye(3)
    return rot(c, np.degrees(np.arctan2(s, a @ b)))


def ss(x, a=0., b=1.):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Poser:
    """Forward kinematics with rotations given as armature-space deltas from rest."""

    def __init__(self, rig):
        self.rig = rig
        self.bones = [b.name for b in rig.data.bones]          # parents first
        self.par = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
        self.B = {b.name: np.array(b.matrix_local.to_3x3()) for b in rig.data.bones}
        self.h = {b.name: np.array(b.head_local) for b in rig.data.bones}
        self.ch = {}
        self.frames = []
        self.lastq = {}

    def write(self, f, D, loc=None, scale=None, props=None, obj_loc=None, obj_rot=None):
        """D: global delta per bone (missing = follow the parent)."""
        self.frames.append(f)
        G = {}
        put = lambda k, i, v: self.ch.setdefault((k, i), []).append(float(v))
        for b in self.bones:
            p = self.par[b]
            Gp = G[p] if p else np.eye(3)
            G[b] = D.get(b, Gp)
            L = self.B[b].T @ Gp.T @ G[b] @ self.B[b]
            q = Matrix(L.tolist()).to_quaternion()
            if b in self.lastq and q.dot(self.lastq[b]) < 0:
                q.negate()
            self.lastq[b] = q
            for i in range(4):
                put('pose.bones["%s"].rotation_quaternion' % b, i, q[i])
        for b, l in (loc or {}).items():
            p = self.par[b]
            v = self.B[b].T @ l
            for i in range(3):
                put('pose.bones["%s"].location' % b, i, v[i])
        for b, s in (scale or {}).items():
            for i in range(3):
                put('pose.bones["%s"].scale' % b, i, s[i])
        for k, v in (props or {}).items():
            put('["%s"]' % k, 0, v)
        if obj_loc is not None:
            for i in range(3):
                put('location', i, obj_loc[i])
            put('rotation_euler', 2, obj_rot)

    def bake(self, name):
        act = bpy.data.actions.new(name)
        r = self.rig
        r.animation_data_create()
        slot = act.slots.new('OBJECT', r.name)
        r.animation_data.action = act
        r.animation_data.action_slot = slot
        bag = act.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
        fr = np.array(self.frames, float)
        for (path, i), v in self.ch.items():
            v = np.array(v)
            fc = bag.fcurves.new(path, index=i)
            if np.ptp(v) < 1e-6:
                x, v = fr[:1], v[:1]
            else:
                # drop keys that are not needed (flat runs)
                keep = np.ones(len(v), bool)
                keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > 1e-6) | (np.abs(v[1:-1] - v[2:]) > 1e-6)
                x, v = fr[keep], v[keep]
            fc.keyframe_points.add(len(x))
            fc.keyframe_points.foreach_set('co', np.stack([x, v], 1).ravel())
            fc.keyframe_points.foreach_set('interpolation', np.ones(len(x), np.int32))
            fc.update()
        return act


# ====================================================================== Ovi
def A(w, e, d, p, curl=(.15, .12, .14, .16, .2)):
    return dict(w=V(*w), e=V(*e), d=V(*d), p=V(*p), c=V(*curl))


FIST, OPEN = (.9, 1, 1, 1, 1), (.0, .0, .0, .0, .0)
ARM = {   # x is "outwards" for either arm
    'side': A((.225, -.045, .335), (.3, .8, -.5), (.75, -.35, -.5), (-.4, -.3, -1)),
    'down': A((.190, -.040, .288), (.5, .8, -.2), (.25, -.3, -.92), (-.9, -.3, -.2)),
    'up': A((.225, -.050, .552), (.9, .2, -.4), (.45, -.15, .9), (-.1, -1, 0), OPEN),
    'wave': A((.246, -.070, .512), (.6, .3, -.9), (.30, -.15, .93), (0, -1, -.1), OPEN),
    'copen': A((.150, -.135, .400), (.8, .2, -.7), (.05, -.72, .65), (-1, 0, 0), OPEN),
    'cshut': A((.021, -.152, .405), (.9, .1, -.7), (-.10, -.72, .65), (-1, -.1, 0), OPEN),
    'count': A((.200, -.120, .468), (.7, .3, -.8), (.12, -.15, .97), (0, -1, -.1), FIST),
    'point': A((.235, -.110, .425), (.4, .6, -.7), (.80, -.55, .12), (0, -.2, -1), (.8, 0, 1, 1, 1)),
    'punch': A((.236, -.100, .535), (.8, .3, -.5), (.22, -.15, .97), (-.2, -1, 0), FIST),
    'chest': A((.115, -.130, .360), (.8, .4, -.6), (-.35, -.75, .4), (-.8, 0, -.5), FIST),
    'wide': A((.262, -.045, .465), (.2, .6, -.8), (.88, -.25, .35), (0, -.8, .6), OPEN),
    'run': A((.150, -.120, .375), (.4, .9, -.5), (.0, -.85, .45), (-1, 0, -.2), (.7, .8, .8, .8, .8)),
    'prop': A((.205, .010, .275), (.4, .9, .1), (.45, -.2, -.85), (-.4, .2, -1)),
}


def mix(a, b, t):
    return {k: a[k] * (1 - t) + b[k] * t for k in a}


def base():
    return dict(L=ARM['side'], R=ARM['side'], hip=V(0, 0, 0), pit=0., til=0., twi=0., nod=0., ht=0., hturn=0., sq=1., off=V(0, 0, 0),
                yaw=0., fL=V(0, 0, 0, 0), fR=V(0, 0, 0, 0), happy=0., brow=.15)


def pmix(a, b, t):
    out = {}
    for k in a:
        out[k] = mix(a[k], b[k], t) if isinstance(a[k], dict) else a[k] * (1 - t) + b[k] * t
    return out


def beat(n):
    """1 on the beat, 0 between."""
    return .5 + .5 * np.cos(2 * np.pi * n / 12)


def groove(p, n, amt=1.):
    b = beat(n)
    s = np.sin(2 * np.pi * n / 48)
    p['hip'] = p['hip'] + V(.014 * s, 0, -.026 * b) * amt
    p['til'] += 4.5 * s * amt
    p['ht'] += 5 * np.sin(2 * np.pi * (n - 3) / 48) * amt
    p['nod'] += 4 * beat(n - 1.5) * amt
    p['sq'] *= 1 + (.022 - .045 * b) * amt
    return p


def hop(n, hits, dur=6., h=.075):
    """returns (height, squash) for hops that take off on each hit."""
    z, sq = 0., 1.
    for t in hits:
        x = (n - t) / dur
        if 0 <= x < 1:
            z = h * 4 * x * (1 - x)
            sq = 1 + .07 * np.sin(np.pi * x)
        k = min(abs(n - t), abs(n - t - dur))
        if k < 2:
            sq = min(sq, 1 - .09 * (1 - k / 2)) if z < .02 else sq
    return z, sq


def ovi_action(name, n, a, z, song):
    p = base()
    u = n - a
    N = z - a
    b = beat(n)
    s4 = np.sin(2 * np.pi * n / 48)
    s2 = np.sin(2 * np.pi * n / 24)
    if name == 'idle_bounce':
        groove(p, n)
        up = V(0, 0, .018) * b
        p['L'], p['R'] = dict(ARM['run']), dict(ARM['run'])
        p['L']['w'] = p['L']['w'] + up + V(0, -.012 * s2, .02 * s2)
        p['R']['w'] = p['R']['w'] + up + V(0, .012 * s2, -.02 * s2)
    elif name == 'wave':
        groove(p, n, .8)
        w = np.sin(2 * np.pi * u / 12)
        r = dict(ARM['wave'])
        r['w'] = r['w'] + V(.012 * w, 0, 0)
        r['d'] = V(.30 + .45 * w, -.15, .93)
        p['R'] = mix(ARM['side'], r, ss(u, 0, 6))
        p['ht'] += -5
        p['brow'] = .6
    elif name == 'wave_both':
        groove(p, n, .9)
        w = np.sin(2 * np.pi * u / 12)
        for k in 'LR':
            r = dict(ARM['wave'])
            r['w'] = r['w'] + V(.012 * w, 0, .01)
            r['d'] = V(.30 + .45 * w, -.15, .93)
            p[k] = mix(ARM['side'], r, ss(u, 0, 6))
        p['brow'] = .6
        p['happy'] = .8 * ss(u, 56, 66)
    elif name == 'clap':
        hits = song.hits('clap', a - 4, z)
        groove(p, n, .8)
        first = hits[0] if hits else a + 24
        d = min([abs(n - h) for h in hits] + [9])
        c = 1 - ss(d, .2, 3.)
        k = mix(ARM['copen'], ARM['cshut'], c)
        lift = ss(u, 2, 10) * (1 - ss(n, first - 6, first - 2))
        p['L'] = p['R'] = mix(mix(ARM['side'], ARM['copen'], ss(u, 0, 5)), ARM['up'], lift)
        t = ss(n, first - 6, first - 2)
        p['L'] = p['R'] = mix(p['L'], k, t)
        p['nod'] += 4 * c - 6 * lift
        p['brow'] = .2 + .6 * lift
        p['happy'] = .5 * t
    elif name == 'stretch':
        t = ss(u, 4, 20) * (1 - ss(u, 34, 46))
        groove(p, n, .4)
        up = mix(ARM['side'], ARM['up'], t)
        p['L'], p['R'] = up, up
        p['sq'] *= 1 + .05 * t
        p['nod'] += -10 * t
        p['til'] += 7 * np.sin(2 * np.pi * u / 30) * t
        p['happy'] = t
        p['hip'] = p['hip'] * (1 - .7 * t)
    elif name == 'shake_head':
        groove(p, n, .9)
        k = ss(n, a + 20, a + 24)
        p['hturn'] = 20 * np.sin(2 * np.pi * u / 12) * k
        wag = dict(ARM['count'])
        wag['c'] = V(.9, 0, 1, 1, 1)
        wag['d'] = V(.12 + .4 * np.sin(2 * np.pi * u / 12), -.15, .95)
        c = 1 - ss(min(u % 12, 12 - u % 12), .2, 4)
        clap = mix(ARM['copen'], ARM['cshut'], c)
        p['R'] = mix(clap, wag, k)
        p['L'] = mix(clap, ARM['chest'], k)
        p['brow'] = .4
    elif name in ('jump', 'clap_jump_spin'):
        if name == 'jump':
            hits = song.hits('jump', a - 2, z)
            first, hits = hits[0], hits[1:]
            groove(p, n, .5 * (1 - ss(n, hits[0] - 5, hits[0] - 1)))
            H, sq = hop(n, hits)
            two = dict(ARM['count'])
            two['c'] = V(.9, 0, 0, 1, 1)
            t = ss(u, 1, 6) * (1 - ss(n, hits[0] - 6, hits[0]))
            crouch = ss(n, hits[0] - 6, hits[0] - 1.5) * (1 - ss(n, hits[0] - 1.5, hits[0] + 1))
            sw = mix(ARM['run'], ARM['up'], np.clip(H / .06, 0, 1))
            bk = mix(ARM['side'], sw, ss(n, hits[0] - 5, hits[0]))
            p['R'], p['L'] = mix(bk, two, t), bk
        else:
            c1, j1, s1 = [song.hits(w, a - 2, z)[0] for w in ('clap', 'jump', 'spin')]
            groove(p, n, .5)
            H, sq = hop(n, [j1], 9, .085)
            c = 1 - ss(min(abs(n - c1 - 1), abs(n - c1 - 7)), .2, 3)
            t2 = ss(n, j1 - 2, j1 + 1)
            t3 = ss(n, s1 - 2, s1 + 2)
            p['L'] = p['R'] = mix(mix(mix(ARM['copen'], ARM['cshut'], c), ARM['up'], t2), ARM['wide'], t3)
            x = ss(n, s1 - 1, s1 + 19)
            p['yaw'] = 360 * x
            crouch = 0
        p['off'] = V(0, 0, H)
        p['sq'] *= sq
        p['hip'] = p['hip'] + V(0, 0, -.05 * crouch)
        k = np.clip(H / .06, 0, 1)
        p['fL'] = p['fR'] = V(.006 * k, .02 * k, .012 * k, 22 * k)
        p['brow'] = .2 + .6 * k
        p['happy'] = .5 * k
    elif name == 'bump_sit':
        hits = song.hits('bump', a - 2, z)
        t = ss(n, hits[0] - 9, hits[0])
        up = np.sin(np.pi * ss(n, hits[0] - 11, hits[0] - 1)) * .05
        groove(p, n, .6 * (1 - t))
        bz = 0.
        for h in hits[:-1]:
            x = (n - h) / 6
            if 0 <= x < 1:
                bz = .035 * 4 * x * (1 - x)
        d = min([abs(n - h) for h in hits])
        p['hip'] = p['hip'] * (1 - t) + V(0, .03, -.146) * t + V(0, 0, bz)
        p['off'] = V(0, 0, up)
        p['fL'] = V(.028, -.118, -.012, -70) * t
        p['fR'] = V(.028, -.118, -.012, -70) * t
        p['pit'] = -4 * t + 10 * np.sin(np.pi * t)
        p['sq'] *= 1 - .06 * max(0, 1 - d / 2.) * t
        sw = mix(ARM['wide'], ARM['up'], np.clip(bz / .03, 0, 1) * .6)
        p['L'] = p['R'] = mix(ARM['side'], sw, t)
        p['ht'] += 6 * np.sin(2 * np.pi * u / 24) * t
        p['happy'] = .7 * ss(n, hits[-1], hits[-1] + 4)
        p['brow'] = .6
    elif name == 'run_fast_slow':
        sl = ss(u, 22, 26)
        ph = 2 * np.pi * (min(u, 24) / 7. + max(u - 24, 0) / 20.)
        p['pit'] = 7 - 3 * sl
        for k, q in (('L', 0), ('R', np.pi)):
            l = max(0, np.sin(ph + q))
            p['f' + k] = V(0, .035 * np.cos(ph + q) - .01, .055 * l, 35 * l * (np.cos(ph + q) < .3) + 8 * l)
            r = dict(ARM['run'])
            r['w'] = r['w'] + V(.01, -.045 * np.sin(ph + q + np.pi), .045 * np.sin(ph + q + np.pi))
            p[k] = r
        p['hip'] = V(0, 0, -.012 - .012 * np.cos(2 * ph))
        p['twi'] = 7 * np.sin(ph)
        p['ht'] = (4 + 5 * sl) * np.sin(ph)
        p['brow'] = .2 + .5 * sl
    elif name == 'hey_punch':
        hits = song.hits('hey', a - 2, z)
        groove(p, n, .9)
        for i, h in enumerate(hits):
            t = ss(n, h - 3, h + .5) * (1 - ss(n, h + 4, h + 7)) if i < len(hits) - 1 else ss(n, h - 3, h + .5)
            k = 'RL'[i % 2]
            p[k] = mix(p[k] if p[k] is not ARM['side'] else ARM['chest'], ARM['punch'], t)
            p['sq'] *= 1 + .04 * t * (n < h + 6)
            p['til'] += (4 if k == 'R' else -4) * t
        pre = ss(u, 0, 6) * (1 - ss(n, hits[0] - 4, hits[0]))
        for k in 'LR':
            c = dict(ARM['run'])
            c['w'] = c['w'] + V(0, 0, .02 * b)
            p[k] = mix(p[k], c, pre) if p[k] is not ARM['side'] else c
        p['brow'] = .5
        p['happy'] = .3
    elif name == 'arms_wide_dance':
        groove(p, n, 1.35)
        for k, sg in (('L', 1), ('R', -1)):
            t = .5 + .5 * sg * s2
            r = mix(ARM['wide'], ARM['up'], t * .8)
            p[k] = mix(ARM['side'], r, ss(u, 0, 5))
        p['twi'] = 9 * s4
        l = max(0, np.sin(2 * np.pi * n / 24)) ** 1.5
        r = max(0, -np.sin(2 * np.pi * n / 24)) ** 1.5
        p['fL'], p['fR'] = V(.012 * l, 0, .035 * l, -14 * l), V(.012 * r, 0, .035 * r, -14 * r)
        p['happy'] = .45
        p['brow'] = .5
    elif name == 'spin':
        groove(p, n, .6)
        t = ss(u, 1, 6)
        wb = 1 - ss(u, 0, 40)
        p['L'] = p['R'] = mix(ARM['side'], ARM['wide'], t)
        x = np.clip((u - 6) / 38, 0, 1)
        x = x + .5 / np.pi * np.sin(2 * np.pi * x) * -.5
        p['yaw'] = 720 * x
        l = max(0, np.sin(2 * np.pi * n / 12)) * (0 < x < 1)
        r = max(0, -np.sin(2 * np.pi * n / 12)) * (0 < x < 1)
        p['fL'], p['fR'] = V(0, 0, .028 * l, 12 * l), V(0, 0, .028 * r, 12 * r)
        p['til'] += 5 * np.sin(2 * np.pi * u / 10) * ss(u, 42, 46)
        p['brow'] = .5
    elif name == 'point_finger':
        groove(p, n, .8)
        h = song.hits('one', a, z)
        h = h[0] if h else a + 24
        t = ss(n, h - 5, h)
        pt = dict(ARM['point'])
        pt['w'] = pt['w'] + V(.0, 0, .012 * b)
        p['L'] = mix(mix(ARM['side'], pt, ss(u, 0, 6)), ARM['side'], t)
        one = dict(ARM['count'])
        one['c'] = V(.9, 0, 1, 1, 1)
        one['w'] = one['w'] + V(0, 0, .012 * b)
        p['R'] = mix(ARM['side'], one, t)
        p['hturn'] = 12 * (1 - t)
        p['brow'] = .3 + .5 * t
    elif name == 'count_123':
        groove(p, n, .8)
        ev = sorted([(h, k) for k, w in ((1, 'one'), (2, 'two'), (3, 'three')) for h in song.hits(w, a - 2, z)])
        c = V(.9, 1, 1, 1, 1)
        for i, (h, k) in enumerate(ev):
            tgt = V(.9, 0, 0 if k > 1 else 1, 0 if k > 2 else 1, 1)
            c = c + (tgt - c) * ss(n, h - 2.5, h + .5)
        d = min([abs(n - h) for h, _ in ev])
        r = dict(ARM['count'])
        r['c'] = c
        r['w'] = r['w'] + V(0, -.012, .014) * (1 - ss(d, 0, 4))
        p['R'] = mix(ARM['side'], r, ss(u, -3, 2))
        p['L'] = ARM['chest']
        p['ht'] += -4
        p['brow'] = .4 + .3 * (1 - ss(d, 0, 4))
    else:
        raise KeyError(name)
    return p


class OviAnim(Poser):
    def __init__(self, rig):
        super().__init__(rig)
        self.fing = [f[0] for f in O.fingers()]

    def pose(self, f, p, props, loc, rz):
        h = self.h
        D, pos = {}, {}
        Dh = RZ(p['twi'] * -.4) @ RY(p['til'] * .6) @ RX(p['pit'] * .5)
        pos['hips'] = h['hips'] + p['hip']
        D['hips'] = Dh
        D['spine'] = Dh @ RY(p['til'] * -.5) @ RX(p['pit'] * .5) @ RZ(p['twi'] * .8)
        D['chest'] = D['spine'] @ RY(p['til'] * -.35) @ RZ(p['twi'] * .6)
        D['neck'] = D['chest'] @ RY(p['ht'] * .3)
        D['head'] = RY(p['ht']) @ RZ(p['hturn'] + p['twi'] * .3) @ RX(p['nod'] + p['pit'] * .2)
        for a, b in (('spine', 'hips'), ('chest', 'spine'), ('neck', 'chest')):
            pos[a] = pos[b] + D[b] @ (h[a] - h[b])
        for s, t in ((1, 'L'), (-1, 'R')):
            m = V(s, 1, 1)
            q = p[t]
            Dc = D['chest']
            sh = pos['chest'] + Dc @ (h['upper_arm.' + t] - h['chest'])
            w = pos['chest'] + Dc @ (q['w'] * m - h['chest'])
            l1 = np.linalg.norm(h['forearm.' + t] - h['upper_arm.' + t])
            l2 = np.linalg.norm(h['hand.' + t] - h['forearm.' + t])
            u, fd = self.ik(sh, w, Dc @ (q['e'] * m), l1, l2)
            r1 = unit(h['forearm.' + t] - h['upper_arm.' + t])
            r2 = unit(h['hand.' + t] - h['forearm.' + t])
            Du = Dc @ arc(r1, Dc.T @ u)
            D['upper_arm.' + t] = Du
            Df = arc(Du @ r2, fd) @ Du
            # hand
            d0 = unit(h['index1.' + t] * 0 + (self.rig_tail('hand.' + t) - h['hand.' + t]))
            n0 = unit(V(0, 0, -1) - (V(0, 0, -1) @ d0) * d0)
            d = unit(Dc @ (q['d'] * m))
            nn = Dc @ (q['p'] * m)
            nn = unit(nn - (nn @ d) * d)
            F0 = np.stack([d0, n0, np.cross(d0, n0)], 1)
            F1 = np.stack([d, nn, np.cross(d, nn)], 1)
            Dw = F1 @ F0.T
            # share half of the wrist twist with the forearm so the skin stays smooth
            cur, tgt = Df @ n0, Dw @ n0
            cur, tgt = unit(cur - (cur @ fd) * fd), unit(tgt - (tgt @ fd) * fd)
            tw = np.degrees(np.arctan2(np.cross(cur, tgt) @ fd, cur @ tgt))
            D['forearm.' + t] = rot(fd, tw * .55) @ Df
            D['hand.' + t] = Dw
            ax = np.cross(d0, n0)
            for i, g in enumerate(['thumb', 'index', 'middle', 'ring', 'pinky']):
                c = float(np.clip(q['c'][i], 0, 1))
                if g == 'thumb':
                    R1 = rot(d0, s * 0) @ rot(np.cross(unit(h['thumb2.' + t] - h['thumb1.' + t]), n0 + V(0, .9, 0)), 48 * c)
                    R2 = R1 @ rot(np.cross(unit(h['thumb2.' + t] - h['thumb1.' + t]), n0 + V(0, .9, 0)), 40 * c)
                else:
                    R1 = rot(ax, 86 * c)
                    R2 = rot(ax, 86 * c + 92 * c)
                D[g + '1.' + t] = Dw @ R1
                D[g + '2.' + t] = Dw @ R2
            # leg
            hp = pos['hips'] + Dh @ (h['thigh.' + t] - h['hips'])
            ft = p['f' + t]
            an = h['foot.' + t] + ft[:3] * m
            l1 = np.linalg.norm(h['shin.' + t] - h['thigh.' + t])
            l2 = np.linalg.norm(h['foot.' + t] - h['shin.' + t])
            u, fd = self.ik(hp, an, V(s * .25, -1, .15), l1, l2)
            r1, r2 = unit(h['shin.' + t] - h['thigh.' + t]), unit(h['foot.' + t] - h['shin.' + t])
            D['thigh.' + t] = arc(r1, u)
            D['shin.' + t] = arc(D['thigh.' + t] @ r2, fd) @ D['thigh.' + t]
            D['foot.' + t] = RX(ft[3])
        D['root'] = RZ(p['yaw'])
        for k in D:
            if k != 'root':
                D[k] = D['root'] @ D[k]
        k = p['sq']
        self.write(f, D, {'root': p['off'], 'hips': p['hip']}, {'root': (k ** -.5, k ** -.5, k)}, props, loc, rz)

    def rig_tail(self, b):
        return np.array(self.rig.data.bones[b].tail_local)

    @staticmethod
    def ik(a, t, hint, l1, l2):
        v = t - a
        L = np.clip(np.linalg.norm(v), abs(l1 - l2) + .01, (l1 + l2) * .995)
        v = unit(v)
        hint = hint - (hint @ v) * v
        hint = unit(hint)
        c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L)
        e = a + v * l1 * c + hint * l1 * np.sqrt(max(0, 1 - c * c))
        w = a + v * L
        return unit(e - a), unit(w - e)


# ====================================================================== friends
def friend_action(who, name, n, a, z, song):
    """-> dict(off, sq, yaw, til, pit, head(nod,tilt,turn), limb, limb2, ear, wheel, slide)"""
    u, N = n - a, z - a
    b = beat(n)
    s4 = np.sin(2 * np.pi * n / 48)
    s2 = np.sin(2 * np.pi * n / 24)
    q = dict(z=0., sq=1 - .05 * b + .02, yaw=0., til=4 * s4, pit=0., nod=4 * b, ht=6 * np.sin(2 * np.pi * (n - 3) / 48), limb=10 * s2, limbR=None,
             leg=0., ear=8 * np.sin(2 * np.pi * (n - 4) / 12), wheel=0., dx=0., tail=0., happy=0.)
    size = {'car': .055, 'duck': .06, 'bunny': .085, 'sun': .05}[who]
    if name == 'roll_in':
        x = ss(u, 0, N)
        x = 1 - (1 - np.clip(u / N, 0, 1)) ** 2.4
        q['dx'] = 2.6 * (1 - x)
        q['wheel'] = -q['dx'] / .088 * 57.3
        q['pit'] = -5 * np.sin(np.pi * np.clip((u - N * .55) / (N * .45), 0, 1)) * -1
        q['sq'] = 1 + .015 * np.sin(u * 1.6)
    elif name == 'enter':
        x = 1 - (1 - np.clip(u / N, 0, 1)) ** 1.6
        q['dx'] = -2.2 * (1 - x)
        st = 8. if who == 'duck' else 12.
        h = abs(np.sin(np.pi * u / st)) * (1 if u < N else 0)
        q['z'] = h * (.02 if who == 'duck' else .12)
        q['til'] = 11 * np.sin(np.pi * u / st) if who == 'duck' else 0
        q['leg'] = 28 * np.sin(np.pi * u / st)
        q['sq'] = 1 + .06 * h - .03
        q['walk'] = 60 * (1 - ss(u, N - 9, N))
        q['ear'] = -18 * h
        q['limb'] = 20 * h
    elif name in ('bounce', 'jump'):
        hits = song.hits('jump', a - 2, z)[1:] if (name == 'jump' and song.hits('jump', a - 2, z)) else np.arange(a, z, 12) + 0.
        d = 6. if len(hits) == 3 else 9.
        H, sq = hop(n, hits, d, size)
        q['z'], q['sq'] = H, sq
        q['limb'] = 55 * H / size
        q['ear'] = -20 * H / size + 8
        q['leg'] = 18 * H / size
        q['happy'] = .3
    elif name == 'bump_sit':
        hits = song.hits('bump', a - 2, z)
        t = ss(n, hits[0] - 8, hits[0])
        H, sq = hop(n, hits, 6, .03)
        q['z'] = H - (.028 if who == 'duck' else .02) * t + .05 * np.sin(np.pi * ss(n, hits[0] - 10, hits[0]))
        q['sq'], q['leg'], q['limb'] = sq, -75 * t, 40 * t
        q['pit'] = -6 * t
    elif name == 'spin':
        if N > 60 or who != 'car':
            q['yaw'] = 360 * ss(u, 2, N - 6) * (2 if N > 60 else 1)
        else:
            q['yaw'] = 360 * ss(u, 3, N - 6)
        q['limb'] = 60
        q['z'] = size * .3 * abs(np.sin(2 * np.pi * n / 24))
        q['wheel'] = q['yaw'] * 2
    elif name == 'rev_fast_slow':
        sl = ss(u, 22, 26)
        ph = min(u, 24) / 4. + max(u - 24, 0) / 20.
        q['z'] = (.012 + .012 * sl) * abs(np.sin(np.pi * ph))
        q['sq'] = 1 + (.03 + .02 * sl) * np.sin(2 * np.pi * ph)
        q['wheel'] = 360 * (min(u, 24) / 9. + max(u - 24, 0) / 60.)
        q['pit'] = 4 * np.sin(2 * np.pi * ph)
        q['til'] = 5 * sl * np.sin(2 * np.pi * u / 24)
    elif name == 'flap':
        sl = ss(u, 22, 26) if N > 30 else 0
        ph = min(u, 24) / 5. + max(u - 24, 0) / 18. if N > 30 else u / 6.
        q['limb'] = 45 + 40 * np.sin(2 * np.pi * ph)
        q['z'] = .018 * (.5 + .5 * np.sin(2 * np.pi * ph))
    elif name == 'wave':
        q['limb'] = 15
        q['limbR'] = 115 + 28 * np.sin(2 * np.pi * u / 12)
        q['ht'] += 6
    elif name == 'rise':
        x = ss(u, 40, N)
        q['z'] = -2.6 * (1 - x) + .12 * np.sin(np.pi * ss(u, N - 16, N))
        q['sq'] = 1.
        q['happy'] = .4 * x
    elif name != 'idle_bounce':
        raise KeyError(name)
    return q


class FriendAnim(Poser):
    def __init__(self, rig, who):
        super().__init__(rig)
        self.who = who

    def pose(self, f, q, props, loc, rz, n, rate=1.):
        w = self.who
        R = RZ(q['yaw'] + q.get('walk', 0.))
        D = {'root': R}
        body = R @ RY(q['til']) @ RX(q['pit'])
        D['body'] = body
        if w == 'car':
            for b in self.bones:
                if b.startswith('wheel'):
                    D[b] = R @ RX(q['wheel'])
            D['antenna'] = body @ RY(16 * np.sin(2 * np.pi * (n - 2) / 12)) @ RX(-q['pit'] * 2)
        elif w == 'sun':
            D['rays'] = body @ RY(n * 1.1)
        else:
            head = R @ RY(q['ht']) @ RX(q['nod'] + q['pit'] * .4)
            D['head'] = head
            for s, t in ((1, 'L'), (-1, 'R')):
                L = q['limb'] if (t == 'L' or q['limbR'] is None) else q['limbR']
                if w == 'duck':
                    D['wing.' + t] = body @ RY(-s * L)
                else:
                    D['arm.' + t] = body @ RY(-s * L)
                    D['ear1.' + t] = head @ RX(-q['ear'] * .8) @ RY(s * (3 + q['ear'] * .35))
                    D['ear2.' + t] = D['ear1.' + t] @ RX(-q['ear'] * 1.3) @ RY(s * q['ear'] * .4)
                k = q['leg'] if abs(q['leg']) > 60 else q['leg'] * (s if w == 'duck' else 1)
                D['leg.' + t] = R @ RX(k)
            if w == 'duck':
                op = props['vA'] * 26 + props['vE'] * 15 + props['vO'] * 20 + props['vU'] * 11 + props['vL'] * 11 + props['vsmile'] * 10
                D['jaw'] = head @ RX(op)
        k = q['sq']
        l = np.array(loc, float) + V(q['dx'], 0, 0)
        self.write(f, D, {'root': V(0, 0, q['z'])}, {'root': (k ** -.5, k ** -.5, k)}, props, l, rz)


# ====================================================================== everything
def blink_curve(frames, seed, extra=()):
    rng = np.random.default_rng(seed)
    t, times = 20., list(extra)
    while t < frames[-1]:
        times.append(t)
        t += rng.uniform(38, 80)
    x = np.zeros(len(frames))
    for i, f in enumerate(frames):
        for q in times:
            d = f - round(q)
            if 0 <= d <= 5:
                x[i] = max(x[i], (.5, 1, 1, .75, .4, .15)[d])
    return x


def animate(rigs, shots, song):
    frames = np.arange(1, song.last + 1)
    nom = np.array([song.nom_of_frame(f) for f in frames])
    who = {'ovi': 'boy', 'car': 'car', 'duck': 'duck', 'bunny': 'bunny', 'sun': 'sun'}
    rate = {'ovi': 1, 'car': 2, 'duck': 3, 'bunny': 4, 'sun': 5}
    for c, rig in rigs.items():
        P = OviAnim(rig) if c == 'ovi' else FriendAnim(rig, c)
        mouth = song.curves(who[c], frames, 'smile', .8 if c != 'duck' else .3)
        bl = blink_curve(frames, rate[c])
        for sh in shots:
            if c not in sh['cast']:
                continue
            info = sh['cast'][c]
            acts = info['actions']
            for i in range(song.frame(sh['start'] - 1), song.frame(sh['end'])):
                if i > song.last:
                    break
                n = nom[i - 1]
                k = max([j for j, a in enumerate(acts) if a['start'] - 1 <= n + .01] or [0])
                a = acts[k]
                fn = (lambda x, m: ovi_action(x['name'], m, x['start'] - 1, x['end'], song)) if c == 'ovi' else \
                     (lambda x, m: friend_action(c, x['name'], m, x['start'] - 1, x['end'], song))
                p = fn(a, n)
                if k and n - (a['start'] - 1) < 6:           # soft hand-over between actions
                    t = ss(n - (a['start'] - 1), 0, 6)
                    o = fn(acts[k - 1], n)
                    if c == 'ovi':
                        o['yaw'] = o['yaw'] % 360 if o['yaw'] % 360 < 180 else o['yaw'] % 360 - 360
                        p = pmix(o, p, t)
                    else:
                        for key in ('z', 'sq', 'til', 'pit', 'nod', 'ht', 'limb', 'leg', 'ear'):
                            p[key] = o[key] * (1 - t) + p[key] * t
                props = {'v' + q: mouth[q][i - 1] for q in mouth}
                rz = np.radians(info['rot_z_deg'])
                loc = V(*info['pos'])
                # eyes: look at whoever sings, otherwise at the camera
                cam = V(*sh['camera']['from'])
                s = song.singers(n)
                tgt = cam
                for o_, w_ in who.items():
                    if w_ == s and o_ != c and o_ in sh['cast'] and s != 'boy':
                        tgt = V(*sh['cast'][o_]['pos']) + V(0, -.3, .4)
                d = tgt - loc
                ang = np.degrees(np.arctan2(d[0], -d[1])) - info['rot_z_deg']
                props['look_x'] = float(np.clip(ang / 38, -.75, .75))
                props['look_z'] = float(np.clip((d[2] - .68) * .3, -.4, .4)) if c == 'ovi' else .12
                if c == 'sun':
                    props['look_x'], props['look_z'] = -.45, -.45
                hp = float(p['happy'])
                props['blink'] = bl[i - 1]
                props['happy'] = hp
                props['brow'] = float(p.get('brow', .2))
                if c == 'ovi':
                    p['hturn'] += float(np.clip(ang * .35, -14, 14))
                    P.pose(i, p, props, loc, rz)
                else:
                    P.pose(i, p, props, loc, rz, n)
        P.bake(rig.name.replace('_rig', '') + '_song')
