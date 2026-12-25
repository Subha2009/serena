"""Three soft pastel sets: bedroom, garden, playground. Stage is around the origin, camera at -Y."""
import bpy, math, numpy as np
from mathutils import Vector
import sdf as S, bl as B


def place(o, loc, rz=0., s=1.):
    o.location = loc
    o.rotation_euler[2] = rz
    o.scale = (s, s, s) if np.isscalar(s) else s
    return o


def inst(src, col, loc, rz=0., s=1.):
    o = bpy.data.objects.new(src.name + '.i', src.data)
    col.objects.link(o)
    return place(o, loc, rz, s)


def rbox(name, c, h, r, m, col, vox=None):
    v = vox or max(min(h) / 5, .006)
    return B.sdf_obj(name, S.box(c, h, r), np.array(c) - h, np.array(c) + h, m, col, v, 1)


def light(col, name, kind, energy, loc, target=(0, 0, .5), color=(1, 1, 1), size=1., angle=8.):
    l = bpy.data.lights.new(name, kind)
    l.energy, l.color = energy, color
    if kind == 'AREA':
        l.size = size
    if kind == 'SUN':
        l.angle = math.radians(angle)
    o = bpy.data.objects.new(name, l)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def world(name, top, bottom, strength):
    w = bpy.data.worlds.new(name)
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    bg.inputs[1].default_value = strength
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sp = nt.nodes.new('ShaderNodeSeparateXYZ')
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = .0, B.srgb(bottom)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .42, B.srgb(top)
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    nt.links.new(sp.outputs['Z'], r.inputs[0])
    nt.links.new(r.outputs[0], bg.inputs[0])
    return w


def two_tone(name, c1, c2, scale, rough=.9, sheen=.3, bump=.3):
    """Soft blotchy colour, good for grass and carpets."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = B.mat(name, c1, rough=rough, sheen=sheen)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = .35, B.srgb(c1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .68, B.srgb(c2)
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value = 55
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = .02
        nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        nt.links.new(n2.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


def star(name, R, m, col, depth=.02):
    a = np.arange(10) * np.pi / 5 + np.pi / 2
    r = np.where(np.arange(10) % 2, R * .52, R)
    pts = [(r[i] * np.cos(a[i]), 0, r[i] * np.sin(a[i])) for i in range(10)]
    v = [(x, -depth, z) for x, _, z in pts] + [(x, depth, z) for x, _, z in pts] + [(0, -depth * 1.6, 0), (0, depth, 0)]
    f = [(i, (i + 1) % 10, 20) for i in range(10)] + [((i + 1) % 10 + 10, i + 10, 21) for i in range(10)]
    f += [(i + 10, (i + 1) % 10 + 10, (i + 1) % 10, i) for i in range(10)]
    o = B.obj(name, v, f, m, col)
    B.subsurf(o, 2)
    return o


def ball(name, r, col, cols=('#ff6b6b', '#fff6e6')):
    """Beach ball with coloured wedges."""
    nu, nv = 48, 24
    v = [(r * math.sin(t) * math.cos(p), r * math.sin(t) * math.sin(p), r * math.cos(t))
         for t in np.linspace(0, math.pi, nv) for p in np.linspace(0, 2 * math.pi, nu, endpoint=False)]
    f, fm = [], []
    for i in range(nv - 1):
        for j in range(nu):
            f.append((i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu))
            fm.append((j // 8) % len(cols))
    return B.obj(name, v, f, [B.mat('Ball' + c, c, rough=.3, coat=.5) for c in cols], col, face_mat=fm)


# =================================================================== bedroom
def bedroom(root):
    c = B.coll('SET_bedroom', root)
    wall = B.mat('Wall', '#ffe3c2', rough=.95)
    dado = B.mat('Dado', '#a9e0dc', rough=.9)
    wht = B.mat('WoodWhite', '#fffaf0', rough=.5)
    # floor planks
    fl = B.mat('FloorWood', '#e9b984', rough=.55, coat=.1)
    nt = fl.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tc, br = nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Color1'].default_value, br.inputs['Color2'].default_value = B.srgb('#edc08d'), B.srgb('#e2ae78')
    br.inputs['Mortar'].default_value = B.srgb('#c98f5a')
    for k, x in (('Scale', 1.), ('Mortar Size', .004), ('Brick Width', 1.5), ('Row Height', .24)):
        br.inputs[k].default_value = x
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    B.obj('Floor', [(-4, -4.4, 0), (4, -4.4, 0), (4, 2.05, 0), (-4, 2.05, 0)], [(0, 1, 2, 3)], fl, c, smooth=False)
    B.obj('Wall_back', [(-4, 2, 0), (4, 2, 0), (4, 2, 3.4), (-4, 2, 3.4)], [(0, 1, 2, 3)], wall, c, smooth=False)
    for s in (1, -1):
        B.obj('Wall_side', [(3.8 * s, 2, 0), (3.8 * s, -2.2, 0), (3.8 * s, -2.2, 3.4), (3.8 * s, 2, 3.4)], [(0, 1, 2, 3)], wall, c, smooth=False)
    rbox('Dado', (0, 1.985, .36), np.array([3.8, .03, .36]), .015, dado, c, .02)
    rbox('Rail', (0, 1.96, .74), np.array([3.8, .04, .035]), .025, wht, c, .012)
    rbox('Skirting', (0, 1.96, .06), np.array([3.8, .045, .06]), .025, wht, c, .015)
    # polka dots on the wall
    dot = B.mat('WallDot', '#ffd3a3', rough=.95)
    vs = []
    for i in range(-9, 10):
        for j in range(6):
            a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
            x, z = i * .42 + (j % 2) * .21, .98 + j * .36
            vs.append((np.stack([x + .045 * np.cos(a), np.full(20, 1.996), z + .045 * np.sin(a)], 1), [tuple(range(20))]))
    v, f, _ = B.merge(vs)
    B.obj('Dots', v, f, dot, c, smooth=False)
    # window with sky
    wx, wz = -1.15, 1.42
    im_m = B.mat('Sky_card', '#9fdcff', emit=1.1, rough=1)
    B.obj('Win_sky', [(wx - .55, 1.99, wz - .5), (wx + .55, 1.99, wz - .5), (wx + .55, 1.99, wz + .5), (wx - .55, 1.99, wz + .5)], [(0, 1, 2, 3)], im_m, c, smooth=False)
    a = np.linspace(0, np.pi, 24)
    hill = [(wx - .1 + .62 * math.cos(t) * .72, 1.985, wz - .5 + .36 * math.sin(t)) for t in a]
    B.obj('Win_hill', hill, [tuple(range(24))], B.mat('HillCard', '#8fdc7a', emit=.7, rough=1), c, smooth=False)
    cl = S.union(*[S.ellipsoid((wx + x, 1.985, wz + z), (r, .004, r * .8)) for x, z, r in ((.12, .22, .11), (.24, .2, .09), (.02, .2, .08))])
    B.sdf_obj('Win_cloud', cl, (wx - .1, 1.97, wz + .08), (wx + .36, 2.0, wz + .36), B.mat('CloudCard', '#ffffff', emit=.9), c, .004 * 2, 0)
    for q, h in (((wx, 1.95, wz + .52), (.62, .05, .045)), ((wx, 1.95, wz - .52), (.68, .09, .045)), ((wx - .57, 1.95, wz), (.045, .05, .55)),
                 ((wx + .57, 1.95, wz), (.045, .05, .55)), ((wx, 1.96, wz), (.022, .03, .5)), ((wx, 1.96, wz), (.55, .03, .022))):
        rbox('Win_frame', q, np.array(h), .02, wht, c, .011)
    cur = B.mat('Curtain', '#7cc4f5', rough=.9, sheen=.4, sss=.05)
    for s in (1, -1):
        n = 60
        x = np.linspace(0, .36, n)
        z = np.linspace(wz + .66, wz - .72, 14)
        P = np.array([[wx + s * (.50 + (q * (1 - .22 * math.sin(math.pi * k / 13)))), 1.86 + .028 * math.sin(q * 62), zz] for k, zz in enumerate(z) for q in x])
        f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(13) for j in range(n - 1)]
        o = B.obj('Curtain', P, f, cur, c)
        o.modifiers.new('s', 'SOLIDIFY').thickness = .012
    B.sdf_obj('Rod', S.sunion(.01, S.capsule((wx - .95, 1.86, wz + .68), (wx + .95, 1.86, wz + .68), .016), S.sphere((wx - .96, 1.86, wz + .68), .04),
                              S.sphere((wx + .96, 1.86, wz + .68), .04)), (wx - 1.02, 1.8, wz + .62), (wx + 1.02, 1.92, wz + .74), B.mat('Gold', '#ffc94d', rough=.35, coat=.3), c, .01, 1)
    # rug
    for i, (r, col) in enumerate(((1.55, '#ff9fb0'), (1.28, '#fff3dc'), (1.02, '#8fd3f7'), (.74, '#fff3dc'), (.46, '#ffd86b'))):
        a = np.linspace(0, 2 * np.pi, 96, endpoint=False)
        z = .006 + .004 * i
        B.obj('Rug%d' % i, np.stack([r * np.cos(a), r * .78 * np.sin(a) + .1, np.full(96, z)], 1), [tuple(range(96))], two_tone('Rug' + col, col, col, 20, bump=.8), c, smooth=False)
    # bed
    fr = B.mat('BedFrame', '#5aa9f0', rough=.4, coat=.25)
    rbox('Bed_base', (2.35, 1.05, .24), np.array([.62, .85, .12]), .06, fr, c, .02)
    rbox('Bed_head', (2.35, 1.86, .55), np.array([.66, .07, .50]), .065, fr, c, .018)
    rbox('Bed_foot', (2.35, .20, .34), np.array([.66, .07, .30]), .065, fr, c, .018)
    rbox('Mattress', (2.35, 1.03, .42), np.array([.56, .76, .12]), .09, wht, c, .02)
    bl = S.sunion(.05, S.box((2.35, .78, .47), (.62, .56, .13), .11), S.ellipsoid((2.3, .75, .56), (.42, .36, .10)))
    B.sdf_obj('Blanket', bl, (1.7, .18, .3), (3.0, 1.38, .7), two_tone('Blanket', '#ffd95e', '#ffd04a', 5, bump=.4), c, .018, 3)
    B.sdf_obj('Pillow', S.ellipsoid((2.35, 1.55, .60), (.40, .20, .13)), (1.9, 1.3, .45), (2.8, 1.8, .75), B.mat('Pillow', '#ffffff', rough=.9, sheen=.4), c, .015, 1)
    st = star('BedStar', .13, B.mat('StarBlue', '#5aa9f0', rough=.6), c)
    place(st, (2.35, .13, .40))
    # shelf with toys
    wood = B.mat('Shelf', '#ffb870', rough=.5)
    rbox('Shelf', (.75, 1.83, 1.36), np.array([.62, .15, .03]), .025, wood, c, .01)
    for x, h, w, cc in ((.24, .15, .030, '#ff7a7a'), (.31, .17, .032, '#5ac8a8'), (.385, .14, .034, '#7aa8ff'), (.46, .16, .030, '#ffcf4d')):
        rbox('Book', (x, 1.82, 1.39 + h), np.array([w, .10, h]), .012, B.mat('Book' + cc, cc, rough=.6), c, .009)
    place(ball('ShelfBall', .12, c), (.72, 1.82, 1.51), .3)
    ted = S.sunion(.02, S.ellipsoid((1.08, 1.80, 1.50), (.10, .085, .11)), S.sphere((1.08, 1.78, 1.665), .085), S.sphere((1.015, 1.79, 1.735), .032),
                   S.sphere((1.145, 1.79, 1.735), .032), S.sphere((1.02, 1.70, 1.43), .04), S.sphere((1.14, 1.70, 1.43), .04))
    B.sdf_obj('Teddy', ted, (.9, 1.6, 1.38), (1.28, 1.92, 1.8), B.mat('Teddy', '#c98a55', rough=.9, sheen=.5), c, .009, 2)
    B.sdf_obj('Teddy_nose', S.union(S.ellipsoid((1.08, 1.695, 1.655), (.022, .014, .016)), S.sphere((1.047, 1.70, 1.69), .010), S.sphere((1.113, 1.70, 1.69), .010)),
              (1.02, 1.67, 1.63), (1.14, 1.72, 1.71), B.mat('Lash', '#2a140c', rough=.5), c, .003, 1)
    # toy blocks
    bc = ('#ff7a7a', '#ffd04d', '#66c7f2', '#7ed98a', '#c79bf2')
    for i, (x, y, z, r) in enumerate(((-2.05, 1.35, .15, .2), (-1.70, 1.42, .15, -.1), (-1.88, 1.38, .45, .35), (-2.40, 1.15, .15, .5), (1.40, 1.55, .15, -.3))):
        o = rbox('Block%d' % i, (0, 0, 0), np.array([.15, .15, .15]), .035, B.mat('Block' + bc[i], bc[i], rough=.45, coat=.2), c, .014)
        place(o, (x, y, z), r)
        s = star('BlockStar%d' % i, .085, wht, c, .008)
        s.parent, s.location = o, (0, -.150, 0)
    # bunting
    x = np.linspace(-3.4, 3.4, 25)
    zz = lambda q: 2.28 - .16 * abs(math.sin(q * math.pi / 2.27)) * 1.0
    B.obj('Bunting_rope', *B.tube([(q, 1.93, zz(q)) for q in np.linspace(-3.4, 3.4, 90)], np.full(90, .007), np.full(90, .007), np.tile([0, -1., 0], (90, 1)), 6)[:2], wht, c)
    for i, q in enumerate(x):
        z = zz(q)
        B.obj('Flag', [(q - .095, 1.925, z), (q + .095, 1.925, z), (q, 1.92, z - .22)], [(0, 2, 1)], B.mat('Flag' + bc[i % 5], bc[i % 5], rough=.8), c, smooth=False)
    # lamp
    lx = -2.95
    B.sdf_obj('Lamp_post', S.sunion(.03, S.cyl((lx, 1.3, .03), .17, .03, .02), S.capsule((lx, 1.3, .03), (lx, 1.3, 1.2), .022)), (lx - .2, 1.1, 0), (lx + .2, 1.5, 1.25), wht, c, .012, 1)
    z = np.linspace(0, 1, 8)
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    v = [(lx + (.27 - .11 * k) * math.cos(t), 1.3 + (.27 - .11 * k) * math.sin(t), 1.05 + .32 * k) for k in z for t in a]
    f = [(i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j) for i in range(7) for j in range(40)]
    B.obj('Lamp_shade', v, f, B.mat('Shade', '#ffe08a', rough=.8, emit=.7), c)
    # lights: big soft window glow and gentle front fill
    light(c, 'Key', 'AREA', 105, (-2.6, -2.6, 3.0), (0, .2, .5), (1, .93, .84), 2.4)
    light(c, 'Fill', 'AREA', 60, (2.4, -3.8, 1.5), (0, .3, .6), (.88, .94, 1), 2.6)
    light(c, 'Top', 'AREA', 48, (0, .7, 3.3), (0, .9, 0), (1, .96, .9), 3.0)
    light(c, 'Rim', 'AREA', 24, (1.4, 1.7, 2.7), (0, 0, .6), (1, .9, .8), .9)
    return c, world('W_bedroom', '#dfeaff', '#fff0df', .55)


# =================================================================== outdoors
def tree_mesh(col, seed, leaf):
    r = np.random.default_rng(seed)
    fs = [S.sphere((0, 0, 1.45), .52)]
    for i in range(8):
        a = i * 2 * np.pi / 8 + r.uniform(-.2, .2)
        z = r.uniform(1.15, 1.7)
        fs.append(S.sphere((.40 * math.cos(a), .40 * math.sin(a), z), r.uniform(.28, .36)))
    fs.append(S.sphere((0, 0, 1.86), .32))
    m = two_tone('Leaf' + leaf[0], leaf[0], leaf[1], 3., bump=.6)
    a = B.sdf_obj('Tree_top%d' % seed, S.sunion(.09, *fs), (-.85, -.85, .75), (.85, .85, 2.25), m, col, .038, 2)
    t = B.sdf_obj('Tree_trunk%d' % seed, S.sunion(.06, S.capsule((0, 0, 0), (.02, 0, 1.1), .13, .085), S.capsule((0, 0, .02), (.15, -.06, 0), .07, .04), S.capsule((0, 0, .02), (-.14, -.08, 0), .07, .04)),
                  (-.25, -.2, -.05), (.25, .2, 1.2), B.mat('Trunk', '#b9794a', rough=.8), col, .022, 2)
    t.parent = a
    return a


def add_tree(src, col, loc, rz, s):
    o = inst(src, col, loc, rz, s)
    t = bpy.data.objects.new(src.children[0].name + '.i', src.children[0].data)
    col.objects.link(t)
    t.parent = o
    return o


def flower(col, name, petal, centre):
    n = 6
    ps = [S.ellipsoid((.040 * math.cos(a), .040 * math.sin(a), .0), (.027, .027, .010)) for a in np.arange(n) * 2 * np.pi / n]
    tilt = lambda f: (lambda p: f(np.stack([p[..., 0], (p[..., 1]) * .5 + (p[..., 2] - .17) * .866, -(p[..., 1]) * .866 + (p[..., 2] - .17) * .5], -1)))
    v1, f1 = S.mesh(tilt(S.sunion(.008, *ps)), (-.08, -.08, .09), (.08, .08, .25), .006, 2)
    v2, f2 = S.mesh(tilt(S.ellipsoid((0, 0, .008), (.021, .021, .013))), (-.04, -.05, .13), (.04, .04, .21), .005, 2)
    v3, f3 = S.mesh(S.sunion(.01, S.capsule((0, 0, 0), (0, .004, .165), .007), S.ellipsoid((.028, 0, .06), (.030, .010, .012))), (-.02, -.02, -.01), (.07, .02, .18), .005, 1)
    v, f, _ = B.merge([(v1, f1), (v2, f2), (v3, f3)])
    return B.obj(name, v, f, [B.mat('Petal' + petal, petal, rough=.6, sss=.15), B.mat('Petal' + centre, centre, rough=.6), B.mat('Stem', '#5fbf57', rough=.7)], col,
                 face_mat=[0] * len(f1) + [1] * len(f2) + [2] * len(f3))


def grass_tuft(col, seed):
    r = np.random.default_rng(seed)
    ps = []
    for _ in range(7):
        a, L = r.uniform(0, 6.28), r.uniform(.06, .12)
        t = np.linspace(0, 1, 6)
        d = np.array([math.cos(a), math.sin(a), 0])
        p = d * .015 + np.outer(t ** 1.8 * L * .55, d) + np.outer(t * L, [0, 0, 1])
        ps.append(B.tube(p, .0085 * (1 - t ** 2 * .9), .004 * (1 - t ** 2 * .9), np.tile(d, (6, 1)), 6))
    v, f, _ = B.merge(ps)
    return B.obj('Tuft%d' % seed, v, f, B.mat('Tuft', '#74c94f', rough=.75, sss=.1, sss_color=(.4, 1, .2)), col)


def cloud(col, seed):
    r = np.random.default_rng(seed)
    fs = [S.ellipsoid((x, 0, 0 + z), (q, q * .7, q * .85)) for x, z, q in
          ((0, .18, .55), (-.55, 0, .42), (.58, .02, .44), (-1.0, -.12, .28), (1.02, -.1, .30), (.25 * r.uniform(-1, 1), .35, .40))]
    o = B.sdf_obj('Cloud%d' % seed, S.sinter(.10, S.sunion(.10, *fs), S.half((0, 0, -1), .30)), (-1.4, -.5, -.5), (1.45, .5, .95), B.mat('Cloud', '#ffffff', rough=1, emit=.35, sss=.1), col, .06, 2)
    return o


def outdoors(root, name, seed, fence, path):
    c = B.coll('SET_' + name, root)
    rng = np.random.default_rng(seed)
    g = two_tone('Grass', '#7ccf55', '#a6e06a', 1.1, bump=.8)
    n = 90
    x = np.linspace(-14, 14, n)
    y = np.linspace(-6, 14, n)
    X, Y = np.meshgrid(x, y)
    Z = .10 * B.sstep(np.hypot(X / 1.5, Y - .2), 2.6, 7) * (np.sin(X * .9 + seed) + np.cos(Y * .8)) - .02 * B.sstep(np.hypot(X, Y), 4, 8)
    v = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]
    B.obj('Ground', v, f, g, c)
    hills = [((-6.5, 11.5, -1.1), (5.2, 3.6, 2.6), '#7fd46a', '#93dd74'), ((.2, 13.5, -1.4), (6.2, 3.6, 2.5), '#93dd7c', '#a9e78b'),
             ((7.8, 12.0, -1.3), (5.6, 3.4, 2.45), '#84d86e', '#9ae27c'), ((-13, 15, -1), (7, 4, 4.2), '#a8e6a0', '#b6ebac'), ((14, 16, -1), (8, 4, 4.0), '#a8e6a0', '#b6ebac')]
    for i, (p, r, a, b) in enumerate(hills):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1)
        o = bpy.context.object
        for k in list(o.users_collection):
            k.objects.unlink(o)
        c.objects.link(o)
        o.name, o.location, o.scale = 'Hill%d' % i, p, r
        o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
        o.data.materials.append(two_tone('Hill' + a, a, b, 1.2, bump=0))
    if path:
        t = np.linspace(0, 1, 60)
        cx, cy = .35 * np.sin(t * 5.5) * (1 + t), -5 + t * 11.5
        w = .62 - .22 * t
        v = np.concatenate([np.stack([cx - w, cy, np.full(60, -.006)], 1), np.stack([cx - w * .5, cy, np.full(60, .008)], 1), np.stack([cx + w * .5, cy, np.full(60, .008)], 1), np.stack([cx + w, cy, np.full(60, -.006)], 1)])
        f = [(k * 60 + i, (k + 1) * 60 + i, (k + 1) * 60 + i + 1, k * 60 + i + 1) for k in range(3) for i in range(59)]
        B.obj('Path', v, f, two_tone('Path', '#ffe2ad', '#ffd89a', 4, bump=.5), c)
    # trees
    lib = B.coll('LIB_' + name, root)
    T = [tree_mesh(lib, seed + i, l) for i, l in enumerate((('#5fc95a', '#7edb68'), ('#46bd74', '#66d088'), ('#ffb3cf', '#ffc9dd')))]
    for x, y, s, k in ((-3.0, 3.9, 1.05, 0), (3.5, 4.4, 1.10, 1), (-4.9, 5.4, 1.35, 1), (5.6, 5.2, 1.2, 2), (-1.7, 6.4, .95, 2), (1.75, 6.3, .8, 0), (-7.5, 7.5, 1.6, 0), (8.5, 7.5, 1.5, 0)):
        if name == 'playground' and k == 2 and x < 0:
            k = 0
        if x == 1.75 and name == 'garden':
            continue
        add_tree(T[k], c, (x, y, 0), rng.uniform(0, 6), s)
    # bushes
    bm = two_tone('Bush', '#4fc062', '#6bd277', 3., bump=.6)
    bush = B.sdf_obj('Bush', S.sunion(.06, S.sphere((0, 0, .16), .26), S.sphere((.28, .02, .12), .21), S.sphere((-.27, 0, .11), .20), S.sphere((.08, -.1, .10), .20)), (-.55, -.35, -.05), (.55, .3, .48), bm, lib, .026, 2)
    for x, y, s in ((-2.3, 2.9, 1.), (2.6, 3.1, 1.15), (-3.9, 3.2, 1.2), (4.3, 3.3, 1.1)):
        inst(bush, c, (x, y, 0), rng.uniform(0, 6), s)
    # flowers and grass
    F = [flower(lib, 'Flower%d_%s' % (i, name), p, q) for i, (p, q) in enumerate((('#ff8fb1', '#ffe066'), ('#ffffff', '#ffc93c'), ('#ffd84d', '#ff9a3c'), ('#b99cff', '#fff2a8'), ('#ff7b6b', '#ffe066')))]
    G = [grass_tuft(lib, seed * 10 + i) for i in range(4)]
    ok = lambda x, y: not (abs(x) < 2.1 and -1.3 < y < 1.0) and not (path and abs(x - .35 * math.sin((y + 5) / 11.5 * 5.5)) < .72)
    k = 0
    while k < 105:
        x, y = rng.uniform(-5, 5), rng.uniform(-1.6, 5)
        if ok(x, y) and y > -1 + .0 * x:
            inst(F[rng.integers(5)], c, (x, y, 0), rng.uniform(-.5, .5), rng.uniform(.85, 1.35))
            k += 1
    k = 0
    while k < 1500:
        x, y = rng.uniform(-5.5, 5.5), rng.uniform(-3, 5.5)
        if ok(x, y) or (rng.random() < .5 and not (path and abs(x) < 1.1)):
            inst(G[rng.integers(4)], c, (x, y, 0), rng.uniform(0, 6), rng.uniform(.45, 1.1))
            k += 1
    # clouds
    C = [cloud(lib, seed + i) for i in range(2)]
    for x, y, z, s in ((-6.8, 19, 6.2, 1.5), (-1.0, 21, 7.3, 1.25), (9.6, 20, 6.8, 1.4), (-12, 22, 8.5, 1.7), (4.4, 24, 9.4, 1.4)):
        inst(C[rng.integers(2)], c, (x, y, z), 0, s)
    if fence:
        wf = B.mat('Fence', '#fffdf7', rough=.6)
        pk = B.sdf_obj('Picket', S.sunion(.02, S.box((0, 0, .27), (.055, .022, .27), .02), S.cyl((0, 0, .54), .055, .022, .018, 1)), (-.07, -.03, 0), (.07, .03, .62), wf, lib, .011, 1)
        for i in range(-26, 27):
            if abs(i * .19 - .0) > .62:
                inst(pk, c, (i * .19, 2.35, 0))
        for s in (1, -1):
            for z in (.18, .42):
                rbox('Rail', (s * 2.85, 2.385, z), np.array([2.2, .018, .034]), .014, wf, c, .012)
    light(c, 'Sunlight', 'SUN', 3.0, (-3.2, -6.5, 4.6), (0, 0, 0), (1, .95, .85), angle=9)
    light(c, 'SkyFill', 'AREA', 95, (2.6, -5.2, 1.9), (0, 0, .6), (1, .93, .88), 3.4)
    return c, lib, world('W_' + name, '#3da5f2', '#cdefff', 1.0)


def garden(root):
    c, lib, w = outdoors(root, 'garden', 3, True, True)
    lib.hide_render = lib.hide_viewport = True
    return c, w


def playground(root):
    c, lib, wld = outdoors(root, 'playground', 8, False, False)
    # rainbow
    for i, col in enumerate(('#ff7f7f', '#ffb15c', '#ffe066', '#86dd7f', '#74c4ff', '#b79cff')):
        R = 6.6 - i * .42
        a = np.linspace(0, np.pi, 80)
        p = np.stack([-3.2 + R * np.cos(a), np.full(80, 17.), -.6 + R * np.sin(a)], 1)
        v, f, _ = B.tube(p, np.full(80, .215), np.full(80, .215), np.tile([0, -1., 0], (80, 1)), 12)
        B.obj('Rainbow%d' % i, v, f, B.mat('Rainbow' + col, col, rough=.9, emit=.45), c)
    # slide
    sx, sy = -2.95, 2.3
    red, yel, blu = B.mat('PlayRed', '#ff6b6b', rough=.35, coat=.4), B.mat('PlayYellow', '#ffd23f', rough=.35, coat=.4), B.mat('PlayBlue', '#4aa8f5', rough=.35, coat=.4)
    n = 40
    t = np.linspace(0, 1, n)
    P = np.stack([sx + .45 + 1.35 * t, sy - .55 * t, 1.02 - .96 * B.sstep(t, -.08, 1.02) + .02], 1)
    w = np.linspace(-1, 1, 13)
    side = np.cross(np.gradient(P, axis=0), [0, 0, 1])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    v = np.array([p + s * .24 * q + np.array([0, 0, .15 * abs(q) ** 5]) for p, s in zip(P, side) for q in w])
    f = [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(n - 1) for j in range(12)]
    o = B.obj('Slide', v, f, yel, c)
    o.modifiers.new('s', 'SOLIDIFY').thickness = .035
    B.subsurf(o)
    rbox('Slide_deck', (sx + .15, sy, 1.02), np.array([.34, .34, .05]), .04, blu, c, .016)
    posts = [S.capsule((sx + .15 + a * .29, sy + b * .29, 0), (sx + .15 + a * .29, sy + b * .29, 1.62), .04) for a in (1, -1) for b in (1, -1)]
    B.sdf_obj('Slide_posts', S.union(*posts), (sx - .3, sy - .4, 0), (sx + .6, sy + .4, 1.7), red, c, .017, 1)
    z = np.linspace(0, 1, 10)
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    v = [(sx + .15 + .56 * (1 - k) ** .85 * math.cos(q), sy + .56 * (1 - k) ** .85 * math.sin(q), 1.60 + .50 * k) for k in z for q in a]
    f = [(i * 48 + j, i * 48 + (j + 1) % 48, (i + 1) * 48 + (j + 1) % 48, (i + 1) * 48 + j) for i in range(9) for j in range(48)]
    B.obj('Slide_roof', v, f, [blu, B.mat('PlayWhite', '#fffdf7', rough=.4)], c, face_mat=[(k % 48) // 6 % 2 for k in range(len(f))])
    rungs = [S.capsule((sx - .19, sy - .18, .2 + .2 * i), (sx - .19, sy + .18, .2 + .2 * i), .022) for i in range(4)]
    B.sdf_obj('Slide_rungs', S.union(*rungs), (sx - .25, sy - .25, .1), (sx - .1, sy + .25, .9), yel, c, .012, 1)
    # balls
    for i, (x, y, r, cc) in enumerate(((2.35, 1.55, .24, ('#ff6b6b', '#fff6e6')), (1.65, 2.25, .18, ('#4aa8f5', '#ffe066')), (2.95, 2.2, .30, ('#7ed98a', '#fff6e6', '#ffd23f')),
                                       (-1.45, 1.75, .17, ('#b79cff', '#fff6e6')), (.62, 2.7, .20, ('#ff9f4a', '#fff6e6')))):
        o = ball('Ball%d' % i, r, c, cc)
        o.location = (x, y, r)
        o.rotation_euler = (.5, .4 * i, i)
    # balloons: gentle sway
    cols = ('#ff6b8a', '#ffd23f', '#5cc3ff', '#7ed98a', '#c08bff', '#ff9f4a')
    for i, (x, y, z) in enumerate(((2.75, 2.9, 1.75), (3.05, 2.8, 2.05), (2.45, 2.95, 2.10), (-1.62, 2.9, 1.80), (-1.35, 3.0, 2.12), (-1.92, 3.0, 2.15))):
        bx = 2.75 if x > 0 else -1.62
        bm = B.mat('Balloon' + cols[i], cols[i], rough=.18, coat=.7, sss=.12)
        o = B.sdf_obj('Balloon%d' % i, S.sunion(.05, S.ellipsoid((0, 0, 0), (.185, .185, .215)), S.capsule((0, 0, -.17), (0, 0, -.235), .035, .016)), (-.2, -.2, -.27), (.2, .2, .23), bm, c, .015, 2)
        e = bpy.data.objects.new('BalloonPivot%d' % i, None)
        c.objects.link(e)
        e.location = (bx, y, 0)
        o.parent, o.location = e, (x - bx, 0, z)
        t = np.linspace(0, 1, 14)
        p = np.stack([(x - bx) * t ** 1.4, 0 * t, .02 + (z - .25) * t], 1)
        s = B.obj('String%d' % i, *B.tube(p, np.full(14, .0045), np.full(14, .0045), np.tile([0, -1., 0], (14, 1)), 5)[:2], B.mat('String', '#fffdf7', rough=.8), c)
        s.parent = e
        for ax in (0, 1):
            e.rotation_euler[ax] = 0
            fc = e.driver_add('rotation_euler', ax).driver
            fc.type = 'SCRIPTED'
            fc.expression = '%.3f*sin(frame*%.3f+%.2f)' % (.035, .065 + .01 * i, i * 1.3 + ax)
    lib.hide_render = lib.hide_viewport = True
    return c, wld
