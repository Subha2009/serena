"""Ovi: soft, rounded toddler built from the reference turnaround. 1.0 m tall, faces -Y."""
import bpy, os, tempfile, numpy as np
from PIL import Image, ImageDraw
import sdf as S, bl as B
from bl import sstep

SKIN = np.array(B.srgb('#f8c4a2')[:3])
BLUSH = np.array(B.srgb('#ee8371')[:3])
LIP = np.array(B.srgb('#d9705f')[:3])

SH, EL, WR = (.088, .004, .438), (.176, .010, .406), (.262, .002, .374)
HIP, KN, AN = (.060, .004, .200), (.063, -.004, .128), (.065, .006, .060)
AD = (np.array(WR) - np.array(SH)) / np.linalg.norm(np.array(WR) - np.array(SH))
C = np.array([0, .012, .705])          # head centre


def skin_mat():
    return B.mat('Skin', rough=.48, sss=.22, vcol=True, sheen=.06, spec=.3)


def m(p, s):
    return (p[0] * s, p[1], p[2])


def bones():
    b = [('root', (0, 0, 0), (0, .12, 0), None),
         ('hips', (0, 0, .215), (0, 0, .29), 'root'),
         ('spine', (0, 0, .29), (0, 0, .38), 'hips'),
         ('chest', (0, 0, .38), (0, 0, .475), 'spine'),
         ('neck', (0, 0, .475), (0, 0, .535), 'chest'),
         ('head', (0, 0, .535), (0, 0, .95), 'neck')]
    for s, t in ((1, 'L'), (-1, 'R')):
        tip = np.array(WR) + AD * .045
        b += [('upper_arm.' + t, m(SH, s), m(EL, s), 'chest'),
              ('forearm.' + t, m(EL, s), m(WR, s), 'upper_arm.' + t),
              ('hand.' + t, m(WR, s), m(tip, s), 'forearm.' + t)]
        for n, a, z in fingers():
            b += [(n + '1.' + t, m(a, s), m((a + z) / 2, s), 'hand.' + t),
                  (n + '2.' + t, m((a + z) / 2, s), m(z, s), n + '1.' + t)]
        b += [('thigh.' + t, m(HIP, s), m(KN, s), 'hips'),
              ('shin.' + t, m(KN, s), m(AN, s), 'thigh.' + t),
              ('foot.' + t, m(AN, s), m((AN[0] + .005, -.07, .02), s), 'shin.' + t)]
    return b


def fingers():
    w = np.array(WR)
    out = []
    for i, n in enumerate(('index', 'middle', 'ring', 'pinky')):
        y = -.0205 + i * .0138
        L = (.034, .037, .035, .029)[i]
        a = w + AD * .043 + np.array([0, y, 0])
        out.append((n, a, a + AD * L + np.array([0, y * .28, 0])))
    a = w + AD * .014 + np.array([0, -.020, -.002])
    out.append(('thumb', a, a + np.array([.020, -.027, -.008])))
    return out


# ------------------------------------------------------------------ head
def head_sdf():
    skull = S.ellipsoid((0, .018, .748), (.192, .178, .190))
    face = S.ellipsoid((0, -.008, .648), (.182, .155, .124))
    cheek = S.mirror(S.ellipsoid((.088, -.072, .612), (.082, .078, .070)))
    chin = S.ellipsoid((0, -.088, .562), (.062, .058, .040))
    return S.sunion(.05, skull, face, cheek, chin)


HEAD = head_sdf()
NOSE = S.sunion(.016, HEAD, S.ellipsoid((0, -.172, .634), (.021, .020, .017)))


def surf(d, f=HEAD):
    d = np.asarray(d, float)
    return S.ray(f, C, d / np.linalg.norm(d, axis=-1, keepdims=True), .5)


def at(x, z, f=HEAD):
    """Point on the face seen from the front."""
    y = S.front(f, x, z, -.4, .02)
    return np.stack([np.broadcast_to(x, y.shape), y, np.broadcast_to(z, y.shape)], -1)


MZ = .586


def build_head(r, col):
    na, no, ni = 144, 104, 7
    ph = np.linspace(0, 2 * np.pi, na, endpoint=False)
    mp = at(np.array(0.), np.array(MZ))
    M = (mp - C) / np.linalg.norm(mp - C)
    D = np.linalg.norm(mp - C)
    Ex = np.array([1., 0, 0])
    Ez = np.cross(Ex, M)
    if Ez[2] < 0:
        Ez = -Ez
    r0, R = .10, .80
    s = np.linspace(0, 1, no)
    cj = r0 + (np.pi - r0) * (.50 * s + .50 * s ** 2.4)

    def build(vis):
        x, z = B.lip(vis, ph)
        pk = B.VIS[vis][4]
        L = np.stack([x, z], 1) / D
        ring = np.stack([np.cos(ph), np.sin(ph)], 1)
        rows = []
        jaw = B.VIS[vis][2]
        for c in cj:
            t = np.clip((c - r0) / (R - r0), 0, 1)
            w = c * ring + (1 - t) ** 2.2 * (L - r0 * ring)
            rho = np.linalg.norm(w, axis=1)
            u = w / np.maximum(rho[:, None], 1e-9)
            d = np.cos(rho)[:, None] * M + np.sin(rho)[:, None] * (u[:, :1] * Ex + u[:, 1:] * Ez)
            p = surf(d, NOSE)
            n = S.normal(NOSE, p)
            g = c - r0
            puff = .0035 * np.exp(-(g / .035) ** 2) + pk * np.exp(-(g / .11) ** 2)
            p = p + n * puff
            # jaw drop
            k = jaw * .30 * sstep(MZ + .005 - p[:, 2], 0, .05) * sstep(-p[:, 1], .0, .10)
            p[:, 2] -= k
            p[:, 1] += k * .25
            rows.append(p)
        lipc = rows[0]
        ctr = lipc.mean(0)
        inner = []
        for q, (sh, dp) in enumerate([(.97, .003), (1.0, .009), (1.02, .02), (.98, .034), (.8, .046), (.45, .052), (.0, .054)]):
            p = ctr + (lipc - ctr) * sh
            p[:, 1] += dp
            inner.append(p)
        return np.vstack(inner[::-1] + rows)
    base = build('rest')
    nr = ni + no
    f, fm = [], []
    for i in range(nr - 1):
        for j in range(na):
            k = (j + 1) % na
            f.append((i * na + j, i * na + k, (i + 1) * na + k, (i + 1) * na + j))
            fm.append(1 if i < ni - 2 else 0)
    f = [q[::-1] for q in f]
    v = base
    colr = np.tile(SKIN, (len(v), 1))

    def mix(w, c):
        nonlocal colr
        colr = colr * (1 - w[:, None]) + c * w[:, None]
    for sx in (1, -1):
        q = np.linalg.norm((v - at(np.array(.112 * sx), np.array(.612))) / [.046, .05, .036], axis=1)
        mix(.62 * np.exp(-q ** 2 * 1.1), BLUSH)
    q = np.linalg.norm((v - [0, -.188, .634]) / [.022, .02, .018], axis=1)
    mix(.38 * np.exp(-q ** 2), BLUSH)
    lw = np.zeros(nr)
    lw[ni - 2:ni + 5] = [.75, .8, .8, .62, .4, .2, .08]
    mix(np.repeat(lw, na), LIP)
    skin = skin_mat()
    o = B.obj('Ovi_head', v, f, [skin, B.mat('MouthIn', '#6d1a22', rough=.6)], col, face_mat=fm, colors=colr)
    B.keys(o, {k: build(k) for k in B.VKEYS})
    for k in B.VKEYS:
        B.drive(o, k, r, 'v', v='v' + k)
    B.skin(o, r, {'head': 1})
    # teeth and tongue live behind the lips, so they vanish when the mouth closes
    a = np.linspace(-.046, .046, 25)
    pt = at(a, np.full_like(a, MZ + .004))
    pt[:, 1] += .0135
    pt[:, 2] = MZ - .0015 + 3.6 * a ** 2
    v2, f2, _ = B.tube(pt, np.full(25, .0078) * np.sqrt(np.clip(1.02 - (a / .046) ** 4, .05, 1)), np.full(25, .004),
                       np.tile([0, -1., 0], (25, 1)), 12)
    t = B.obj('Ovi_teeth', v2, f2, B.mat('Teeth', '#fffdf6', rough=.2, coat=.4), col)
    B.skin(t, r, {'head': 1})
    ty = at(np.array(0.), np.array(MZ - .02))[1]
    tongue = B.sdf_obj('Ovi_tongue', S.ellipsoid((0, ty + .034, MZ - .036), (.030, .026, .0155)),
                       (-.04, ty, MZ - .06), (.04, ty + .07, MZ - .01), B.mat('Tongue', '#f0767c', rough=.4, sss=.2), col, .0025)
    base_t = np.array([q.co for q in tongue.data.vertices])
    dn, up = base_t.copy(), base_t.copy()
    dn[:, 2] -= .010
    up[:, 2] += .012
    B.keys(tongue, {'down': dn, 'up': up})
    B.drive(tongue, 'down', r, 'v', v='vA')
    B.drive(tongue, 'up', r, 'max(a,b)', a='vL', b='vE')
    B.skin(tongue, r, {'head': 1})


def build_ears(r, col):
    def one(p):
        a = np.radians(24)
        R = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1.]]).T
        c = np.array([.203, .022, .640])
        out = S.ellipsoid(c, (.036, .020, .050), R)
        dish = S.ellipsoid(c + R @ np.array([.006, -.020, .003]), (.021, .013, .033), R)
        lobe = S.ellipsoid(c + np.array([-.012, -.004, -.032]), (.020, .015, .020), R)
        return S.ssub(.008, S.sunion(.012, out, lobe), dish)(p)
    f = S.mirror(one)

    def color(v):
        c = np.array([.206, .004, .642])
        q = np.linalg.norm((np.abs(v * [1, 0, 0]) + v * [0, 1, 1] - c) / [.024, .02, .034], axis=1)
        w = (.5 * np.exp(-q ** 2))[:, None]
        return SKIN * (1 - w) + BLUSH * w
    o = B.sdf_obj('Ovi_ears', f, (-.26, -.04, .56), (.26, .08, .71), skin_mat(), col, .003, color=color)
    B.skin(o, r, {'head': 1})


def build_face(r, col):
    line = B.mat('Lash', '#2a140c', rough=.5)
    lid = B.mat('Lid', '#f0b08b', rough=.5, sss=.2)
    for s, t in ((1, 'L'), (-1, 'R')):
        p = at(np.array(.077 * s), np.array(.690))
        n = S.normal(HEAD, p)
        n = n * [.75, 1, .35]
        n /= np.linalg.norm(n)
        B.eye('Ovi_eye.' + t, p - n * .0165, n, (.050, .0265, .056), .0385, r, 'head', col, lid, line,
              open_t=60, low_t=-66, shift=-.004 * s)
        # brow: soft tapered curve following the forehead
        a = np.linspace(-1, 1, 15)
        bx = s * (.080 + a * .036)
        bz = .775 + .009 * (1 - a ** 2) - .004 * a
        bp = at(bx, bz)
        bn = S.normal(HEAD, bp)
        w = .0068 * np.sqrt(np.clip(1.03 - np.abs(a) ** 2.6, .02, 1)) * (1 - .18 * a)
        v, f, _ = B.tube(bp + bn * .002, w, w * .55, bn, 10)
        o = B.obj('Ovi_brow.' + t, v, f, B.mat('Brow', '#3a2016', rough=.7), col)
        B.keys(o, {'up': v + [0, .003, .016]})
        o.data.shape_keys.key_blocks['up'].slider_min = -1
        B.drive(o, 'up', r, 'v', v='brow')
        B.subsurf(o)
        B.skin(o, r, {'head': 1})


# ------------------------------------------------------------------ hair
def hair_mat():
    h = bpy.data.materials.get('Hair')
    if h:
        return h
    h = B.mat('Hair', '#4a2a1b', rough=.42, spec=.35, sheen=.15, sss=.05, sss_color=(.6, .25, .12))
    nt = h.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = nt.nodes.new('ShaderNodeUVMap')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (12, 1.0, 1)
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 2.2
    n.inputs['Detail'].default_value = 3
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = .16
    bp.inputs['Distance'].default_value = .003
    rp = nt.nodes.new('ShaderNodeValToRGB')
    e = rp.color_ramp.elements
    e[0].position, e[0].color = .3, B.srgb('#38200f')
    e[1].position, e[1].color = .75, B.srgb('#59341f')
    nt.links.new(uv.outputs[0], mp.inputs[0])
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    nt.links.new(n.outputs[0], bp.inputs['Height'])
    nt.links.new(n.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return h


def sph(az, el):
    """az: 0 = front, + = character left (+X). el from horizontal (deg)."""
    a, e = np.radians(az), np.radians(el)
    return np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])


def lock(start, end, W, T, lift=.03, tip=.012, bend=0.0, flick=0.0, n=26, base=.35, wave=0.0):
    """One plump hair lock running over the scalp between two directions."""
    a, b = sph(*start), sph(*end)
    om = np.arccos(np.clip(a @ b, -1, 1))
    t = np.linspace(0, 1, n)
    d = (np.sin((1 - t) * om)[:, None] * a + np.sin(t * om)[:, None] * b) / np.sin(om)
    side = np.cross(a, b)
    side /= np.linalg.norm(side)
    d = d + side * (bend * np.sin(np.pi * t ** 1.15) + wave * np.sin(2 * np.pi * t ** 1.3) * t)[:, None]
    p = surf(d)
    nn = S.normal(HEAD, p)
    h = lift * (1 - t) ** .5 * 0 + lift + (tip - lift) * t ** 2.2 + .010 * np.sin(np.pi * t) + flick * t ** 5
    p = p + nn * h[:, None]
    w = W * (base + (1 - base) * np.sin(np.pi * np.clip(t * .9 + .05, 0, 1)) ** .75) * np.sqrt(np.clip(1 - t ** 3.2, .0, 1))
    w = np.maximum(w, .0012)
    k = np.clip(w / W, .1, 1)
    return B.tube(p, w, T * k ** .8, nn, 14)


def build_hair(r, col):
    rng = np.random.default_rng(4)

    def line(az):     # hairline height as z
        a = np.abs((az + 180) % 360 - 180)
        return np.interp(a, [0, 40, 62, 78, 96, 118, 180], [.860, .835, .775, .690, .690, .585, .560])

    def cap(p):
        q = p - C
        az = np.degrees(np.arctan2(q[..., 0], -q[..., 1]))
        lim = (line(az) + .012 - p[..., 2]) * .75
        up = .021 + .026 * sstep(p[..., 2], .84, .93)
        return S.sinter(.02, lambda q_: HEAD(q_) - up, lambda _: lim)(p)
    v, f = S.mesh(cap, (-.25, -.24, .52), (.25, .25, .99), .005, 4)
    o = B.obj('Ovi_hair_cap', v, f, B.mat('HairCap', '#432418', rough=.6), col)
    B.skin(o, r, {'head': 1})

    def el_for(az, z):
        """elevation whose scalp point has height z."""
        e = np.linspace(-60, 80, 141)
        p = surf(np.array([sph(az, q) for q in e]))
        return float(np.interp(z, p[:, 2], e))
    L = []
    G = .010                     # extra volume everywhere
    # back and sides: three overlapping layers falling from the crown, tips flicking out
    for lay, (cnt, drop, lift, W) in enumerate([(15, .000, .026, .050), (12, .065, .038, .052), (9, .145, .049, .052)]):
        for i in range(cnt):
            az = 76 + (284 - 76) * (i + .5 * (lay % 2)) / (cnt - 1)
            if az > 286:
                continue
            az += rng.uniform(-4, 4)
            z = line(az) - .012 + drop + rng.uniform(-.016, .016)
            st = (az * .6 + 180 * .4 + rng.uniform(-10, 10), rng.uniform(56, 70))
            L.append(lock(st, (az, el_for(az, z)), W * rng.uniform(.85, 1.15), .024, lift + G, .016,
                          bend=rng.uniform(-.16, .16), wave=rng.uniform(-.10, .10), flick=rng.uniform(.004, .026), base=.5))
    # top: big soft waves from the parting over to each side
    for az, z, W, bd, st, wv in [(-100, .775, .054, .06, (-150, 70), .10), (-74, .80, .054, .12, (-170, 76), .08),
                                 (100, .775, .054, -.06, (150, 70), -.10), (74, .80, .052, -.14, (120, 76), -.08),
                                 (-54, .815, .054, .20, (150, 80), .06), (50, .84, .048, -.12, (90, 78), -.05)]:
        L.append(lock(st, (az, el_for(az, z)), W, .027, .056 + G, .034, bend=bd, wave=wv, flick=.014, base=.5))
    # sweeping fringe: parted on the character's left, chunky pointed curls across the forehead
    for az, z, W, bd, lf, fl, st, wv in [
            (-70, .735, .046, .16, .044, .022, (10, 66), .09), (-52, .800, .044, .24, .050, .014, (20, 64), .10),
            (-37, .792, .044, .26, .054, .018, (26, 62), .11), (-20, .818, .043, .26, .056, .008, (32, 60), .09),
            (-5, .815, .040, .22, .057, .014, (36, 58), .10), (13, .838, .034, .12, .054, .010, (38, 57), .06),
            (66, .750, .044, -.18, .050, .024, (36, 62), -.09), (50, .800, .040, -.18, .053, .014, (36, 60), -.08),
            (35, .826, .032, -.10, .053, .010, (37, 59), -.05),
            (-84, .700, .040, .08, .040, .020, (-40, 66), .08), (84, .700, .040, -.08, .040, .020, (52, 66), -.08)]:
        L.append(lock(st, (az, el_for(az, z)), W, .026, lf + G, .024, bend=bd, flick=fl, base=.55, wave=wv))
    # sideburns
    for s in (1, -1):
        L.append(lock((s * 82, 40), (s * 74, el_for(s * 74, .665)), .026, .012, .020, .008, bend=0))
        L.append(lock((s * 96, 40), (s * 100, el_for(s * 100, .665)), .032, .014, .026, .012, bend=0))
    v, f, uv = B.merge(L)
    rn = np.concatenate([np.full(len(q[0]), rng.uniform(0, 9)) for q in L])
    uv = uv + np.stack([rn * 0, rn], 1)
    o = B.obj('Ovi_hair', v, f, hair_mat(), col, uvs={'UVMap': uv})
    B.subsurf(o)
    B.skin(o, r, {'head': 1})
    # cowlick curls on the crown (own weights so they can wobble with the head)
    T = []
    top = surf(np.array(sph(160, 74)))
    for dx, dy, h, w in [(-.075, .020, .085, .026), (-.030, -.035, .066, .023), (.050, .035, .062, .023), (.015, .075, .050, .022)]:
        t = np.linspace(0, 1, 18)[:, None]
        a = top + [0, 0, .020]
        p = a + np.array([dx, dy, 0]) * t ** 1.7 * 1.3 + np.array([0, 0, h]) * np.sin(t * 2.1) + np.array([-dy, dx, 0]) * t ** 2 * .3
        t = t[:, 0]
        T.append(B.tube(p, np.maximum(w * np.sqrt(np.clip(1 - t ** 2.2, 0, 1)), .001), np.maximum(w * .7 * np.sqrt(np.clip(1 - t ** 2.2, 0, 1)), .001),
                        np.tile([dx, dy, .001], (18, 1)) + 1e-4, 12))
    v, f, uv = B.merge(T)
    o = B.obj('Ovi_hair_tuft', v, f, hair_mat(), col, uvs={'UVMap': uv})
    B.subsurf(o)
    B.skin(o, r, {'head': 1})


# ------------------------------------------------------------------ clothes and body
X0, X1, Z0, Z1 = -.27, .27, .21, .52


def shirt_image():
    s = 3600 / (X1 - X0)
    W, H = 3600, int((Z1 - Z0) * s)
    P = lambda x, z: ((x - X0) * s, (Z1 - z) * s)
    blue, cream = '#3f86dc', '#fbf6ee'
    out = {}
    for side in ('front', 'back'):
        im = Image.new('RGB', (W, H), cream)
        d = ImageDraw.Draw(im)
        for q in (1, -1):
            ln = [(.046, .53), (.058, .470), (.078, .430), (.102, .395), (.116, .355)]
            d.polygon([P(q * a, b) for a, b in ln + [(.28, .355), (.28, .53)]], fill=blue)
            for k in range(len(ln) - 1):     # stitching
                (a0, b0), (a1, b1) = ln[k], ln[k + 1]
                d.line([P(q * (a0 - .0025), b0), P(q * (a1 - .0025), b1)], fill='#d9d2c6', width=5)
        d.line([P(-.2, .2585), P(.2, .2585)], fill='#e4ddd0', width=6)
        if side == 'front':
            car(d, P, s, .0, .352)
        p = os.path.join(tempfile.gettempdir(), 'ovi_shirt_%s.png' % side)
        im.resize((W // 2, H // 2), Image.LANCZOS).save(p)
        i = bpy.data.images.load(p)
        i.name = 'ovi_shirt_' + side
        i.pack()
        out[side] = i
    return out


def car(d, P, s, cx, cz):
    """Little blue car badge."""
    k = 1.0
    q = lambda x, z: P(cx + x * k, cz + z * k)

    def rr(x0, z0, x1, z1, r, **kw):
        a, b = q(x0, z1), q(x1, z0)
        d.rounded_rectangle([a, b], radius=r * s, **kw)
    dark, blue, glass = '#1f4f94', '#3b82d8', '#bfe6f5'
    a, b = q(-.031, .037), q(.029, -.028)
    d.pieslice([a, b], 180, 360, fill=dark)
    a, b = q(-.0285, .0345), q(.0265, -.0255)
    d.pieslice([a, b], 180, 360, fill=blue)
    a, b = q(-.0235, .0295), q(.0215, -.0205)
    d.pieslice([a, b], 180, 360, fill=glass)
    rr(-.003, .002, .001, .033, .001, fill=blue)
    rr(-.047, -.022, .047, .009, .013, fill=dark)
    rr(-.0445, -.0195, .0445, .0065, .011, fill=blue)
    rr(-.040, -.001, .040, .001, .001, fill='#6aa6ea')
    rr(.036, -.007, .044, .001, .003, fill='#ffd66b')
    rr(-.045, -.007, -.039, .001, .002, fill='#f0726a')
    for x in (-.025, .025):
        for r, c in ((.0125, '#26303f'), (.0068, '#f4f4f2'), (.0025, '#8fa0b5')):
            a, b = q(x - r, -.0195 + r), q(x + r, -.0195 - r)
            d.ellipse([a, b], fill=c)


def ell_col(prof):
    """Elliptical column from a (z, rx, ry) profile."""
    z, rx, ry = np.array(prof).T

    def f(p):
        a, b = np.interp(p[..., 2], z, rx), np.interp(p[..., 2], z, ry)
        k = np.hypot(p[..., 0] / a, p[..., 1] / b)
        side = (k - 1) * np.minimum(a, b)
        cap = np.maximum(p[..., 2] - z[-1], z[0] - p[..., 2])
        return S.smin(np.maximum(side, cap), 9, .001)
    return f


def arm_t(v):
    q = np.abs(v[:, 0:1]) * [1, 0, 0] + v * [0, 1, 1]
    return (q - np.array(SH)) @ AD


LU, LF = np.linalg.norm(np.array(EL) - SH), np.linalg.norm(np.array(WR) - EL)


def side_w(v, w):
    """split a dict of limb weights onto L/R bones."""
    out = {}
    for k, x in w.items():
        if k.endswith('.'):
            out[k + 'L'] = np.where(v[:, 0] > 0, x, 0)
            out[k + 'R'] = np.where(v[:, 0] <= 0, x, 0)
        else:
            out[k] = x
    return out


def verts(o):
    a = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get('co', a)
    return a.reshape(-1, 3)


def build_body(r, col):
    # ---- shirt
    torso = ell_col([(.247, .130, .104), (.29, .124, .099), (.34, .115, .092), (.39, .106, .083), (.43, .096, .073),
                     (.46, .076, .061), (.482, .055, .050)])
    SE = np.array(SH) + AD * .118
    sleeve = S.mirror(S.capsule((.060, .002, .446), SE - AD * .03, .046, .0545))
    end = S.mirror(lambda p: (p - SE) @ AD)
    body = S.sunion(.030, S.offset(torso, 0), S.sinter(.010, sleeve, end))
    tors_in = ell_col([(.20, .122, .096), (.262, .122, .096), (.268, .05, .04), (.27, .001, .001)])
    slv_in = S.mirror(S.capsule(SE - AD * .012, SE + AD * .06, .046, .050))
    shirt = S.ssub(.006, S.ssub(.006, body, tors_in), slv_in)
    im = shirt_image()
    fm = lambda c: (c[:, 1] > .002).astype(int)
    mats = [B.mat('Shirt_' + k, '#ffffff', rough=.85, sheen=.35, sss=.05, noise=.12, noise_scale=140, image=im[k], uv='proj') for k in ('front', 'back')]
    o = B.sdf_obj('Ovi_shirt', shirt, (-.27, -.13, .235), (.27, .13, .495), mats, col, .0034, 4, face_mat=fm,
                  uv=lambda v: {'proj': np.stack([(v[:, 0] - X0) / (X1 - X0), (v[:, 2] - Z0) / (Z1 - Z0)], 1)})
    v = verts(o)
    t = arm_t(v)
    arm = sstep(t, -.022, .052) * np.maximum(sstep(v[:, 2], .335, .395), sstep(np.abs(v[:, 0]), .118, .142) * sstep(v[:, 2], .305, .335))
    fore = arm * sstep(t, LU - .02, LU + .05) * .5
    hw = 1 - sstep(v[:, 2], .255, .315)
    cw = sstep(v[:, 2], .325, .415)
    sp = np.clip(1 - hw - cw, 0, 1)
    W = {'hips': hw * (1 - arm), 'spine': sp * (1 - arm), 'chest': cw * (1 - arm), 'upper_arm.': arm - fore, 'forearm.': fore}
    B.skin(o, r, side_w(v, W))
    blue = B.mat('ShirtBlue', '#3f86dc', rough=.85, sheen=.35, sss=.05)
    col_o = B.sdf_obj('Ovi_collar', S.torus((0, .000, .482), .0495, .0095, sq=(1.06, 1)), (-.08, -.08, .46), (.08, .08, .50), blue, col, .003)
    B.skin(col_o, r, {'chest': 1})
    # sleeve hems
    q = SE - AD * .004
    e1 = np.cross(AD, [0, 1., 0])
    a = np.linspace(0, 2 * np.pi, 49)
    parts = []
    for s in (1, -1):
        pt = q + .0505 * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * np.array([0, 1., 0]))
        nn = pt - q
        pt, nn = pt * [s, 1, 1], nn * [s, 1, 1]
        parts.append(B.tube(pt, np.full(49, .0085), np.full(49, .0052), nn, 12, False))
    v, f, _ = B.merge(parts)
    h = B.obj('Ovi_sleeve_hem', v, f, blue, col)
    B.skin(h, r, side_w(v, {'upper_arm.': .62, 'forearm.': .38}))

    # ---- shorts
    waist = ell_col([(.196, .112, .092), (.235, .119, .096), (.275, .112, .088)])
    leg = S.mirror(S.capsule((.058, .002, .225), (.0675, 0, .172), .060, .062))
    cut = S.half((0, 0, -1), -.1555)
    crotch = S.sinter(.008, S.sunion(.022, waist, leg), cut)
    hole = S.mirror(S.capsule((.0675, 0, .10), (.0675, 0, .168), .0525, .0515))
    sh = S.ssub(.006, crotch, hole)
    m2 = B.mat('Shorts', '#2f6fc6', rough=.85, sheen=.3, noise=.15, noise_scale=150)
    o = B.sdf_obj('Ovi_shorts', sh, (-.14, -.12, .15), (.14, .12, .285), m2, col, .0034, 4)
    v = verts(o)
    th = (1 - sstep(v[:, 2], .170, .242)) * .92
    x = sstep(v[:, 0], -.018, .018)
    B.skin(o, r, {'hips': 1 - th, 'thigh.L': th * x, 'thigh.R': th * (1 - x)})
    cu = B.sdf_obj('Ovi_cuffs', S.mirror(S.torus((.0675, 0, .1655), .0575, .0082)), (-.14, -.08, .15), (.14, .08, .18),
                   B.mat('ShortsCuff', '#3d7fd6', rough=.85, sheen=.3), col, .003)
    B.skin(cu, r, side_w(verts(cu), {'thigh.': 1}))

    # ---- skin: neck, arms, hands, legs
    fg = fingers()
    w = np.array(WR)
    arm_f = S.polyline([SH, tuple(np.array(SH) * .4 + np.array(EL) * .6), EL, tuple(w - AD * .02), tuple(w + AD * .008)],
                       [.034, .0375, .0335, .0285, .0225])
    R = np.stack([AD, [0, 1, 0], np.cross(AD, [0, 1., 0])], 1)
    palm = S.ellipsoid(w + AD * .028, (.030, .0285, .0165), R)
    fs = []
    for n, a, b in fg:
        fs.append(S.capsule(tuple(a - (b - a) * .25), tuple(b), .0088 if n != 'thumb' else .0092, .0076))
    fing = S.sunion(.0035, *fs[:4])
    hand = S.sunion(.010, S.sunion(.008, palm, fing), fs[4])
    arms = S.mirror(S.sunion(.016, arm_f, hand))
    skin = skin_mat()

    def acol(v):
        q = np.abs(v[:, 0:1]) * [1, 0, 0] + v * [0, 1, 1]
        t = arm_t(v)
        k = .26 * sstep(t, LU + LF + .045, LU + LF + .10) + .20 * np.exp(-(((t - LU) / .018) ** 2)) * (v[:, 1] > .015)
        return SKIN * (1 - k[:, None]) + BLUSH * k[:, None]
    o = B.sdf_obj('Ovi_arms', arms, (-.37, -.075, .30), (.37, .05, .49), skin, col, .0026, 3, color=acol)
    v = verts(o)
    q = np.abs(v[:, 0:1]) * [1, 0, 0] + v * [0, 1, 1]
    t = arm_t(v)
    fw = sstep(t, LU - .022, LU + .022)
    hw = sstep(t, LU + LF - .016, LU + LF + .012)
    W = {'upper_arm.': 1 - fw, 'forearm.': fw * (1 - hw)}
    dist = np.stack([S.capsule(tuple(a), tuple(b), 0)(q) for _, a, b in fg], 1)
    near = dist.argmin(1)
    tot = np.zeros(len(v))
    for i, (n, a, b) in enumerate(fg):
        ax = (b - a) / np.linalg.norm(b - a)
        L = np.linalg.norm(b - a)
        s = (q - a) @ ax
        k = sstep(s, -.006, .008) * (near == i) * (dist[:, i] < .0135)
        k2 = k * sstep(s, L / 2 - .006, L / 2 + .006)
        W[n + '1.'], W[n + '2.'] = (k - k2) * hw, k2 * hw
        tot += k * hw
    W['hand.'] = hw - tot
    B.skin(o, r, side_w(v, W))

    legs = S.mirror(S.polyline([(.060, .004, .205), KN, (.064, .000, .112), (.0645, .003, .075)], [.043, .0385, .0325, .0290]))

    def lcol(v):
        q = np.linalg.norm((np.abs(v * [1, 0, 0]) + v * [0, 1, 1] - np.array([.063, -.04, .132])) / [.026, .02, .018], axis=1)
        k = .35 * np.exp(-q ** 2)[:, None]
        return SKIN * (1 - k) + BLUSH * k
    o = B.sdf_obj('Ovi_legs', legs, (-.12, -.05, .04), (.12, .06, .25), skin, col, .0035, color=lcol)
    v = verts(o)
    k = 1 - sstep(v[:, 2], KN[2] - .025, KN[2] + .025)
    B.skin(o, r, side_w(v, {'thigh.': 1 - k, 'shin.': k}))
    nk = B.sdf_obj('Ovi_neck', S.capsule((0, .006, .44), (0, .006, .58), .043, .046), (-.05, -.05, .40), (.05, .06, .63), skin, col, .004,
                   color=lambda v: np.tile(SKIN * .97, (len(v), 1)))
    v = verts(nk)
    k = sstep(v[:, 2], .47, .54)
    B.skin(nk, r, {'chest': 1 - k, 'head': k})

    # ---- socks and shoes
    ribs = lambda f: (lambda p: f(p) - .0009 * np.cos(p[..., 2] * 2 * np.pi / .0075))
    sock = S.mirror(S.sunion(.004, ribs(S.cyl((.0645, .003, .083), .0385, .028, .006)), S.torus((.0643, .002, .110), .0360, .0072)))
    o = B.sdf_obj('Ovi_socks', sock, (-.115, -.05, .045), (.115, .055, .125), B.mat('Sock', '#fdfbf7', rough=.9, sheen=.3), col, .0024, 2)
    v = verts(o)
    k = sstep(v[:, 2], .055, .085)
    B.skin(o, r, side_w(v, {'shin.': k, 'foot.': 1 - k}))

    fx = .068
    up = S.sunion(.030, S.ellipsoid((fx, .012, .047), (.0475, .052, .044)), S.ellipsoid((fx + .002, -.040, .036), (.0485, .060, .033)))
    flat = S.half((0, 0, -1), -.014)
    upper = S.sinter(.006, up, flat)
    collar = S.ellipsoid((fx - .003, .010, .098), (.040, .040, .030))
    upper = S.ssub(.008, upper, collar)
    toe = S.sinter(.006, S.sinter(.004, S.offset(up, .0025), S.half((0, 1, .25), -.0445)), flat)
    foot = S.sunion(.02, S.capsule((fx, .022, .012), (fx + .002, -.055, .012), .046, .0505))
    sole = S.sinter(.006, S.sinter(.006, foot, S.half((0, 0, 1), .0235)), S.half((0, 0, -1), 0))
    pad = S.torus((fx, .012, .076), .0385, .0085, sq=(1.0, 1.05))
    box = [(-.13, -.12, -.005), (.13, .075, .11)]
    blu = B.mat('Shoe', '#3a7fd6', rough=.55, sheen=.15, coat=.1)
    wht = B.mat('ShoeWhite', '#fbfaf6', rough=.45, coat=.15)
    for n, f, mt in (('upper', S.sunion(.006, upper, pad), blu), ('toe', toe, wht), ('sole', sole, wht)):
        o = B.sdf_obj('Ovi_shoe_' + n, S.mirror(f), *box, mt, col, .0032)
        B.skin(o, r, side_w(verts(o), {'foot.': 1}))
    parts = []
    for s in (1, -1):
        for y0, wd in ((-.018, .0085), (.0, .0)):
            if not wd:
                continue
            a = np.radians(np.linspace(-84, 84, 21))
            d = np.stack([np.sin(a), np.zeros(21), np.cos(a)], 1)
            c = np.array([fx, y0, .025])
            p = S.ray(up, c, d, .12)
            nn = S.normal(up, p)
            p = p + nn * .0028
            parts.append(B.tube(p * [s, 1, 1], np.full(21, wd), np.full(21, .0032), nn * [s, 1, 1], 12))
    v, f, _ = B.merge(parts)
    o = B.obj('Ovi_shoe_strap', v, f, wht, col)
    B.skin(o, r, side_w(v, {'foot.': 1}))


def build(parent=None):
    col = B.coll('OVI', parent or bpy.context.scene.collection)
    r = B.rig('Ovi_rig', bones(), col, B.FACE_PROPS)
    build_body(r, col)
    build_head(r, col)
    build_ears(r, col)
    build_face(r, col)
    build_hair(r, col)
    return r


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
