"""Blender helpers: meshes, materials, rigs, eyes, mouths."""
import bpy, numpy as np
from mathutils import Matrix, Vector
import sdf as S


def srgb(h, a=1.0):
    if isinstance(h, str):
        h = h.lstrip('#')
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    else:
        c = list(h)
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (a,)


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        if parent:
            parent.children.link(c)
    return c


# ---------------------------------------------------------------- materials
def mat(name, color='#ffffff', rough=0.5, sss=0.0, sheen=0.0, coat=0.0, emit=0.0, vcol=False,
        noise=0.0, noise_scale=60, alpha=1.0, sss_color=(1, .35, .2), spec=0.35, image=None, uv=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    col = srgb(color)
    m.diffuse_color = col
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = sss_color
        b.inputs['Subsurface Scale'].default_value = 0.012
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
        b.inputs['Sheen Roughness'].default_value = 0.4
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.08
    if emit:
        b.inputs['Emission Color'].default_value = col
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
    if vcol:
        n = nt.nodes.new('ShaderNodeVertexColor')
        n.layer_name = 'Col'
        nt.links.new(n.outputs['Color'], b.inputs['Base Color'])
        if emit:
            nt.links.new(n.outputs['Color'], b.inputs['Emission Color'])
    if image:
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = image
        n.interpolation = 'Cubic'
        if uv:
            u = nt.nodes.new('ShaderNodeUVMap')
            u.uv_map = uv
            nt.links.new(u.outputs[0], n.inputs[0])
        nt.links.new(n.outputs['Color'], b.inputs['Base Color'])
    if noise:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = noise_scale
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = noise
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(tc.outputs['Generated'], n.inputs['Vector'])
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- meshes
def obj(name, v, f, mats, c, face_mat=None, smooth=True, colors=None, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(v, float).tolist(), [], [list(map(int, q)) for q in f])
    me.validate()
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        me.materials.append(m)
    if face_mat is not None:
        me.polygons.foreach_set('material_index', np.asarray(face_mat, np.int32))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if colors is not None:
        a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        cc = np.ones((len(v), 4), np.float32)
        cc[:, :3] = colors
        a.data.foreach_set('color', cc.ravel())
    if uvs is not None:
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', li)
        for n, uv in uvs.items():
            l = me.uv_layers.new(name=n)
            l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    me.update()
    o = bpy.data.objects.new(name, me)
    c.objects.link(o)
    return o


def sdf_obj(name, f, lo, hi, m, c, vox=0.004, relax=3, color=None, face_mat=None, uv=None):
    v, fc = S.mesh(f, lo, hi, vox, relax)
    return obj(name, v, fc, m, c, colors=None if color is None else color(v),
               face_mat=None if face_mat is None else face_mat(v[fc].mean(1)),
               uvs=None if uv is None else uv(v))


def keys(o, d):
    """Add shape keys {name: Nx3 array} on top of the basis."""
    o.shape_key_add(name='Basis', from_mix=False)
    for n, v in d.items():
        k = o.shape_key_add(name=n, from_mix=False)
        k.value = 0
        k.data.foreach_set('co', np.asarray(v, np.float32).ravel())


def drive(o, key, rig, expr, **props):
    """Drive a shape key from custom properties on the rig (simple expressions only)."""
    d = o.data.shape_keys.key_blocks[key].driver_add('value').driver
    d.type = 'SCRIPTED'
    for var, p in props.items():
        w = d.variables.new()
        w.name = var
        w.targets[0].id = rig
        w.targets[0].data_path = '["%s"]' % p
    d.expression = expr


def tube(path, wid, thk, nrm, seg=10, closed_ends=True):
    """Sweep an elliptical section. path Nx3, wid/thk N, nrm Nx3 (thickness direction)."""
    path, nrm = np.asarray(path, float), np.asarray(nrm, float)
    N = len(path)
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    n = nrm - (nrm * t).sum(1, keepdims=True) * t
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    b = np.cross(t, n)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = (path[:, None] + np.asarray(wid)[:, None, None] * np.cos(a)[None, :, None] * b[:, None]
         + np.asarray(thk)[:, None, None] * np.sin(a)[None, :, None] * n[:, None]).reshape(-1, 3)
    f = []
    for i in range(N - 1):
        for j in range(seg):
            k = (j + 1) % seg
            f.append((i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j))
    uv = np.stack([np.tile(a / (2 * np.pi), N), np.repeat(np.linspace(0, 1, N), seg)], 1)
    if closed_ends:
        v = np.vstack([v, path[0], path[-1]])
        uv = np.vstack([uv, [0, 0], [0, 1]])
        for j in range(seg):
            k = (j + 1) % seg
            f.append((N * seg, k, j))
            f.append((N * seg + 1, (N - 1) * seg + j, (N - 1) * seg + k))
    return v, f, uv


def merge(parts):
    vs, fs, us, n = [], [], [], 0
    for p in parts:
        vs.append(p[0])
        fs += [tuple(i + n for i in q) for q in p[1]]
        if len(p) > 2:
            us.append(p[2])
        n += len(p[0])
    return np.vstack(vs), fs, (np.vstack(us) if us else None)


def subsurf(o, lv=1):
    m = o.modifiers.new('Subsurf', 'SUBSURF')
    m.levels = m.render_levels = lv
    return m


# ---------------------------------------------------------------- rigs
def rig(name, bones, c, props=None):
    """bones: list of (name, head, tail, parent)."""
    a = bpy.data.armatures.new(name)
    o = bpy.data.objects.new(name, a)
    c.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in bones:
        b = a.edit_bones.new(n)
        b.head, b.tail = h, t
        if p:
            b.parent = a.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    a.display_type = 'STICK'
    o.show_in_front = True
    for pb in o.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    for k, v in (props or {}).items():
        o[k] = float(v)
        o.id_properties_ui(k).update(min=-1.0, max=1.0, soft_min=-1.0, soft_max=1.0)
    return o


def skin(o, r, w):
    """w: bone name -> scalar or per-vertex weights. Weights are normalised."""
    n = len(o.data.vertices)
    W = {k: np.broadcast_to(np.asarray(x, float), (n,)) for k, x in w.items()}
    tot = np.maximum(sum(W.values()), 1e-9)
    for k, x in W.items():
        g = o.vertex_groups.new(name=k)
        x = x / tot
        if np.ptp(x) < 1e-6:
            if x[0] > 1e-4:
                g.add(list(range(n)), float(x[0]), 'REPLACE')
            continue
        q = np.round(x * 200).astype(int)
        for lv in np.unique(q):
            if lv:
                g.add(np.nonzero(q == lv)[0].tolist(), lv / 200, 'REPLACE')
    o.parent = r
    m = o.modifiers.new('Rig', 'ARMATURE')
    m.object = r
    # armature must run before subdivision
    if len(o.modifiers) > 1:
        o.modifiers.move(len(o.modifiers) - 1, 0)


def sstep(x, a, b):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- eyes
def iris_mat():
    m = bpy.data.materials.get('Iris')
    if m:
        return m
    m = mat('Iris', '#3b1d10', rough=0.25, coat=.35)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    uv = nt.nodes.new('ShaderNodeUVMap')
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    r = nt.nodes.new('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.0, srgb('#0a0504')
    e[1].position, e[1].color = 1.0, srgb('#1c0c06')
    for p, c in ((.56, '#0a0504'), (.62, '#4a2412'), (.86, '#5e2f17')):
        x = e.new(p)
        x.color = srgb(c)
    nt.links.new(uv.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs['Value'], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs['Base Color'])
    return m


def eye(name, c, N, rad, iris_r, r, bone, col, lid_mat, line_mat, open_t=62, low_t=-70, shift=0.0, lids=True):
    """Big glossy cartoon eye. c centre, N outward normal, rad=(rx, ry, rz)."""
    N = np.asarray(N, float) / np.linalg.norm(N)
    X = np.cross(N, [0, 0, 1])
    X = -X / np.linalg.norm(X)
    if X[0] < 0:
        X = -X
    Z = np.cross(N, X)
    if Z[2] < 0:
        Z = -Z
    c = np.asarray(c, float)
    rx, ry, rz = rad

    def world(l):
        l = np.asarray(l, float)
        return c + l[..., :1] * X + l[..., 1:2] * N + l[..., 2:] * Z
    out = []
    # white
    nu, nv = 40, 24
    th = np.linspace(0, np.pi, nv)
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    l = np.array([[rx * np.sin(t) * np.cos(p), ry * np.cos(t), rz * np.sin(t) * np.sin(p)] for t in th for p in ph])
    f = [(i * nu + j, i * nu + (j + 1) % nu, (i + 1) * nu + (j + 1) % nu, (i + 1) * nu + j)
         for i in range(nv - 1) for j in range(nu)]
    w = obj(name + '_white', world(l), f, mat('EyeWhite', '#fbf8f4', rough=.18, coat=.6, sss=.15), col)
    out.append(w)

    def project(x, z, k):
        q = np.clip(1 - (x / (rx * k)) ** 2 - (z / (rz * k)) ** 2, 1e-4, None)
        return np.stack([x, ry * k * np.sqrt(q), z], -1)

    def disc(cx, cz, rr, k, nr, na=36):
        R = np.concatenate([[0], np.linspace(0, 1, nr + 1)[1:]])
        a = np.linspace(0, 2 * np.pi, na, endpoint=False)
        x = np.concatenate([[0]] + [q * np.cos(a) for q in R[1:]])
        z = np.concatenate([[0]] + [q * np.sin(a) for q in R[1:]])
        ff = [(0, 1 + j, 1 + (j + 1) % na) for j in range(na)]
        for i in range(nr - 1):
            for j in range(na):
                p, q = 1 + i * na, 1 + (i + 1) * na
                ff.append((p + j, q + j, q + (j + 1) % na, p + (j + 1) % na))
        return x, z, ff, (cx, cz, rr, k)
    parts = [disc(shift, 0, iris_r, 1.05, 9),
             disc(shift - iris_r * .30, iris_r * .40, iris_r * .27, 1.085, 3, 24),
             disc(shift + iris_r * .32, -iris_r * .36, iris_r * .12, 1.085, 2, 16)]

    def build(dx, dz):
        vv = []
        for x, z, _, (cx, cz, rr, k) in parts:
            vv.append(project(cx + dx + x * rr, cz + dz + z * rr, k))
        return world(np.vstack(vv))
    fs, fm, n = [], [], 0
    for i, (x, z, ff, _) in enumerate(parts):
        fs += [tuple(a + n for a in q) for q in ff]
        fm += [min(i, 1)] * len(ff)
        n += len(x)
    uv = np.vstack([np.stack([x, z], 1) for x, z, _, _ in parts])
    ir = obj(name + '_iris', build(0, 0), fs, [iris_mat(), mat('EyeSpark', '#ffffff', emit=1.2, rough=.3)], col,
             face_mat=fm, uvs={'UVMap': uv})
    s = rx * .30
    keys(ir, {'look_x': build(s, 0), 'look_z': build(0, rz * .25)})
    k = ir.data.shape_keys.key_blocks
    for q in ('look_x', 'look_z'):
        k[q].slider_min = -1
        drive(ir, q, r, 'v', v=q)
    out.append(ir)
    # lids
    if lids:
        na, nt = 33, 11
        a = np.linspace(0, np.pi, na)

        def lid(t0, t1, k):
            t = np.radians(np.linspace(t0, t1, nt))
            # last two rows make the soft dark lash line
            return np.array([[-rx * k * np.cos(p), ry * k * 1.05 * np.sin(p) * np.cos(q), rz * k * np.sin(p) * np.sin(q)]
                             for q in t for p in a])

        def both(b, hp=0.0):
            up = open_t + (-38 - open_t) * b
            lo = low_t + (-46 - low_t) * max(b, 0) + hp
            return world(np.vstack([lid(130, up, 1.10), lid(-130, lo, 1.09)]))
        ff, fm = [], []
        for part in range(2):
            for i in range(nt - 1):
                for j in range(na - 1):
                    p = part * na * nt + i * na + j
                    ff.append((p, p + 1, p + na + 1, p + na))
                    fm.append(1 if (part == 0 and i == nt - 2) else 0)
        L = obj(name + '_lids', both(0), ff, [lid_mat, line_mat], col, face_mat=fm)
        # lash row should stay thin: pull the second to last row close to the edge
        def thin(v, b=0.):
            v = v.copy()
            i0 = (nt - 2) * na
            up = open_t + (-38 - open_t) * b
            q, k = np.radians(up + 4.5 + 3.5 * b), 1.10 + .02 * b
            for r_, qq in ((i0, q), (i0 + na, np.radians(up))):
                v[r_:r_ + na] = world(np.stack([-rx * k * np.cos(a), ry * k * 1.08 * np.sin(a) * np.cos(qq), rz * k * np.sin(a) * np.sin(qq)], 1))
            return v
        L.data.vertices.foreach_set('co', thin(both(0)).astype(np.float32).ravel())
        keys(L, {'half': thin(both(.5), .5), 'full': thin(both(1), 1.), 'happy': thin(both(0, 26))})
        drive(L, 'half', r, '1-abs(2*b-1)', b='blink')
        drive(L, 'full', r, 'max(0,2*b-1)', b='blink')
        drive(L, 'happy', r, 'max(0,h*(1-b))', b='blink', h='happy')
        so = L.modifiers.new('Solid', 'SOLIDIFY')
        so.thickness = rx * .05
        so.offset = 1
        out.append(L)
    for o in out:
        skin(o, r, {bone: 1})
    return out


# ---------------------------------------------------------------- mouths
VIS = {  # half width, up, down, smile curve, pucker   (unit: metres on a 1 m character)
    'rest': (.036, .0004, .0004, .012, 0),
    'smile': (.049, .006, .027, .013, 0),
    'A': (.043, .012, .044, .006, 0),
    'E': (.055, .008, .022, .013, 0),
    'O': (.029, .020, .030, .000, .004),
    'U': (.018, .013, .015, .000, .008),
    'M': (.034, .0004, .0004, .003, .002),
    'L': (.040, .009, .017, .006, 0),
}
VKEYS = [k for k in VIS if k != 'rest']


def lip(vis, ph, scale=1.0):
    w, u, d, s, _ = [q * scale for q in VIS[vis]]
    x = w * np.cos(ph)
    sn = np.sin(ph)
    z = s * (x / w) ** 2 + np.where(sn >= 0, u * np.abs(sn) ** .9, -d * np.abs(sn) ** .85)
    return x, z - s * .35


def decal_mouth(name, f, c, scale, r, bone, col, y0=-1.0, y1=0.0, inset=.004):
    """Mouth for the round friends: conforms to the body surface, same visemes as the boy."""
    na, nr = 40, 6
    ph = np.linspace(0, 2 * np.pi, na, endpoint=False)

    def build(vis):
        x, z = lip(vis, ph, scale)
        zc = (z.max() + z.min()) / 2
        rows = []
        for q in np.linspace(1, 0, nr + 1)[:-1]:
            rows.append(np.stack([c[0] + x * q, c[1] + zc + (z - zc) * q], 1))
        rows.append(np.array([[c[0], c[1] + zc]]))
        p = np.vstack(rows)
        y = S.front(f, p[:, 0], p[:, 1], y0, y1)
        return np.stack([p[:, 0], y - inset * scale, p[:, 1]], 1)

    def tongue(vis):
        w, u, d, s, _ = [q * scale for q in VIS[vis]]
        x, z = lip(vis, ph, scale)
        tx = c[0] + w * .62 * np.cos(ph)
        tz = c[1] - s * .35 - d * .62 + d * .34 * np.sin(ph)
        tx, tz = np.append(tx, c[0]), np.append(tz, c[1] - s * .35 - d * .62)
        y = S.front(f, tx, tz, y0, y1)
        return np.stack([tx, y - inset * scale * 1.35, tz], 1)
    ff = []
    for i in range(nr - 1):
        for j in range(na):
            ff.append((i * na + j, i * na + (j + 1) % na, (i + 1) * na + (j + 1) % na, (i + 1) * na + j))
    for j in range(na):
        ff.append(((nr - 1) * na + j, (nr - 1) * na + (j + 1) % na, nr * na))
    n0 = nr * na + 1
    tf = [(n0 + j, n0 + (j + 1) % na, n0 + na) for j in range(na)]
    full = lambda v: np.vstack([build(v), tongue(v)])
    o = obj(name, full('rest'), ff + tf, [mat('MouthIn', '#6d1a22', rough=.6), mat('Tongue', '#f0767c', rough=.4, sss=.2)],
            col, face_mat=[0] * len(ff) + [1] * len(tf))
    keys(o, {k: full(k) for k in VKEYS})
    for k in VKEYS:
        drive(o, k, r, 'v', v='v' + k)
    skin(o, r, {bone: 1})
    return o


FACE_PROPS = dict(blink=0, happy=0, look_x=0, look_z=0, brow=0, **{'v' + k: 0 for k in VKEYS})
