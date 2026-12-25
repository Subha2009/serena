"""Tiny signed-distance-field modelling kit: soft, rounded shapes -> Blender meshes."""
import numpy as np
from skimage.measure import marching_cubes


def V(*a):
    return np.array(a, float)


def ellipsoid(c, r, rot=None):
    c, r = V(*c), V(*r)

    def f(p):
        q = p - c
        if rot is not None:
            q = q @ rot          # rot columns = local axes
        k0 = np.linalg.norm(q / r, axis=-1)
        k1 = np.linalg.norm(q / (r * r), axis=-1)
        return np.where(k1 < 1e-9, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    return f


def sphere(c, r):
    c = V(*c)
    return lambda p: np.linalg.norm(p - c, axis=-1) - r


def capsule(a, b, ra, rb=None):
    a, b = V(*a), V(*b)
    rb = ra if rb is None else rb
    ab = b - a

    def f(p):
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    return f


def polyline(pts, radii):
    segs = [capsule(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(len(pts) - 1)]
    return union(*segs)


def box(c, h, r=0.0, rot=None):
    """Rounded box: h = half extents including the rounding radius r."""
    c, h = V(*c), V(*h) - r

    def f(p):
        q = p - c
        if rot is not None:
            q = q @ rot
        q = np.abs(q) - h
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
    return f


def torus(c, R, r, axis=2, sq=(1, 1)):
    c = V(*c)
    o = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        d = np.hypot(q[..., o[0]] / sq[0], q[..., o[1]] / sq[1]) - R
        return np.hypot(d, q[..., axis]) - r
    return f


def cyl(c, R, h, r=0.0, axis=2):
    """Rounded cylinder; h = half height."""
    c = V(*c)
    o = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        a = np.hypot(q[..., o[0]], q[..., o[1]]) - (R - r)
        b = np.abs(q[..., axis]) - (h - r)
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - r
    return f


def union(*fs):
    return lambda p: np.min([f(p) for f in fs], axis=0)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def sunion(k, *fs):
    def f(p):
        d = fs[0](p)
        for g in fs[1:]:
            d = smin(d, g(p), k)
        return d
    return f


def ssub(k, a, b):
    """a minus b, smooth."""
    return lambda p: -smin(-a(p), b(p), k)


def sinter(k, a, b):
    return lambda p: -smin(-a(p), -b(p), k)


def offset(f, d):
    return lambda p: f(p) - d


def half(n, d):
    """Half space n.p < d."""
    n = V(*n) / np.linalg.norm(n)
    return lambda p: p @ n - d


def mirror(f):
    def g(p):
        q = p.copy()
        q[..., 0] = np.abs(q[..., 0])
        return f(q)
    return g


def mesh(f, lo, hi, vox=0.004, relax=3):
    """Marching cubes + a few Taubin smoothing passes; returns verts, faces (outward)."""
    lo, hi = V(*lo) - 2 * vox, V(*hi) + 2 * vox
    n = np.ceil((hi - lo) / vox).astype(int) + 1
    ax = [lo[i] + np.arange(n[i]) * vox for i in range(3)]
    g = np.empty(n, np.float32)
    X, Y = np.meshgrid(ax[0], ax[1], indexing='ij')
    for k, z in enumerate(ax[2]):
        g[:, :, k] = f(np.stack([X, Y, np.full_like(X, z)], -1))
    v, fc, _, _ = marching_cubes(g, 0.0)
    v = v * vox + lo
    if relax:
        import scipy.sparse as sp
        e = np.concatenate([fc[:, [0, 1]], fc[:, [1, 2]], fc[:, [2, 0]]])
        A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2).tocsr()
        A = ((A + A.T) > 0).astype(float)
        D = sp.diags(1 / np.asarray(A.sum(1)).ravel())
        L = D @ A
        for _ in range(relax):
            v = v + 0.5 * (L @ v - v)
            v = v - 0.52 * (L @ v - v)
    # make sure faces point outward
    a, b, c = v[fc[:, 0]], v[fc[:, 1]], v[fc[:, 2]]
    if np.einsum('ij,ij->', a, np.cross(b, c)) < 0 and True:
        fc = fc[:, ::-1]
    return v, fc


def normal(f, p, e=1e-4):
    p = np.asarray(p, float)
    g = np.stack([f(p + e * np.eye(3)[i]) - f(p - e * np.eye(3)[i]) for i in range(3)], -1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-12)


def ray(f, o, d, tmax, n=40):
    """Largest-shell hit of a star-shaped solid: from inside point o along d."""
    o, d = np.asarray(o, float), np.asarray(d, float)
    lo = np.zeros(d.shape[:-1])
    hi = np.full(d.shape[:-1], float(tmax))
    for _ in range(n):
        m = (lo + hi) / 2
        ins = f(o + m[..., None] * d) < 0
        lo, hi = np.where(ins, m, lo), np.where(ins, hi, m)
    return o + ((lo + hi) / 2)[..., None] * d


def front(f, x, z, y0=-1.0, y1=0.0, steps=200):
    """First hit going +Y from y0 for each (x, z)."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    ys = np.linspace(y0, y1, steps)
    res = np.full(x.shape, np.nan)
    prev = np.full(x.shape, y0)
    for y in ys:
        ins = f(np.stack([x, np.full_like(x, y), z], -1)) < 0
        hit = ins & np.isnan(res)
        if hit.any():
            lo, hi = prev[hit], np.full(hit.sum(), y)
            for _ in range(25):
                m = (lo + hi) / 2
                i2 = f(np.stack([x[hit], m, z[hit]], -1)) < 0
                hi, lo = np.where(i2, m, hi), np.where(i2, lo, m)
            res[hit] = hi
        prev = np.full(x.shape, y)
    return res
