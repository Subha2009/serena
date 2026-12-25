"""Ovi's friends: Beep the little car, the duckling, the bunny and the smiling sun. All face -Y."""
import bpy, numpy as np
import sdf as S, bl as B
from bl import sstep
from ovi import verts, side_w


def decal(f, c, rx, rz, y0=-1., y1=.0, inset=.002, n=28, rings=5):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rows = [np.stack([c[0] + rx * q * np.cos(a), c[1] + rz * q * np.sin(a)], 1) for q in np.linspace(1, 0, rings + 1)[:-1]]
    p = np.vstack(rows + [[[c[0], c[1]]]])
    y = S.front(f, p[:, 0], p[:, 1], y0, y1)
    v = np.stack([p[:, 0], y - inset, p[:, 1]], 1)
    ff = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(rings - 1) for j in range(n)]
    ff += [((rings - 1) * n + j, (rings - 1) * n + (j + 1) % n, rings * n) for j in range(n)]
    return v, ff


def cheeks(name, f, x, z, rx, rz, r, bone, col, color='#ff8f8f', **k):
    ps = [decal(f, (s * x, z), rx, rz, **k) for s in (1, -1)]
    v, ff, _ = B.merge(ps)
    o = B.obj(name, v, ff, B.mat('Cheek_' + color, color, rough=.6), col)
    B.skin(o, r, {bone: 1})


def face_eyes(name, f, x, z, rad, iris, r, bone, col, lid, turn=.5, sink=.35, y0=-1., y1=0., **k):
    line = B.mat('Lash', '#2a140c', rough=.5)
    for s, t in ((1, 'L'), (-1, 'R')):
        y = float(S.front(f, s * x, z, y0, y1))
        p = np.array([s * x, y, z])
        n = S.normal(f, p) * [turn, 1, turn]
        n /= np.linalg.norm(n)
        B.eye(name + '_eye.' + t, p - n * rad[1] * sink, n, rad, iris, r, bone, col, lid, line, shift=-rad[0] * .10 * s, **k)


# ------------------------------------------------------------------ car
def build_car(parent):
    col = B.coll('CAR', parent)
    W = [(s, e, s * .185, y) for s in (1, -1) for e, y in (('F', -.195), ('B', .200))]
    bones = [('root', (0, 0, 0), (0, .1, 0), None), ('body', (0, 0, .09), (0, 0, .3), 'root'), ('antenna', (.10, .10, .46), (.10, .10, .56), 'body')]
    bones += [('wheel.%s%s' % (e, 'L' if s > 0 else 'R'), (x, y, .088), (x + s * .05, y, .088), 'root') for s, e, x, y in W]
    r = B.rig('Car_rig', bones, col, B.FACE_PROPS)
    low = S.box((0, 0, .195), (.212, .345, .118), .105)
    nose = S.ellipsoid((0, -.20, .215), (.200, .165, .115))
    cab = S.box((0, .055, .335), (.182, .215, .155), .135)
    body = S.sunion(.055, low, nose, cab)
    arch = S.union(*[S.cyl((s * .22, y, .088), .108, .085, .02, 0) for s, e, x, y in W])
    shell = S.ssub(.018, body, arch)
    paint = B.mat('CarPaint', '#3f93ee', rough=.28, coat=.6, sss=.04)
    o = B.sdf_obj('Car_body', shell, (-.24, -.40, .05), (.24, .38, .52), paint, col, .0058, 3)
    B.skin(o, r, {'body': 1})
    glass = B.mat('CarGlass', '#86cdf6', rough=.12, coat=.7)
    # windscreen + side/back windows: thin rounded shells floating on the body
    ws = S.sinter(.012, S.offset(body, .004), S.box((0, -.16, .360), (.150, .16, .082), .055))
    sw = S.sinter(.010, S.offset(body, .004), S.union(S.box((0, -.015, .365), (.3, .072, .060), .035), S.box((0, .145, .365), (.3, .066, .060), .035)))
    bw = S.sinter(.012, S.offset(body, .004), S.box((0, .28, .365), (.125, .10, .065), .045))
    o = B.sdf_obj('Car_glass', S.union(ws, sw, bw), (-.22, -.32, .24), (.22, .32, .48), glass, col, .0055, 3)
    B.skin(o, r, {'body': 1})
    wht = B.mat('CarTrim', '#fdfaf2', rough=.35, coat=.3)
    bump = S.sinter(.01, S.offset(body, .012), S.box((0, 0, .118), (.4, .6, .020), .018))
    bump = S.ssub(.015, bump, arch)
    o = B.sdf_obj('Car_bumper', bump, (-.26, -.40, .09), (.26, .40, .15), wht, col, .0055, 3)
    B.skin(o, r, {'body': 1})
    # wheels
    tyre = B.mat('Tyre', '#39414f', rough=.7)
    hub = B.mat('Hub', '#ffd84d', rough=.35, coat=.3)
    for s, e, x, y in W:
        bn = 'wheel.%s%s' % (e, 'L' if s > 0 else 'R')
        lo, hi = (x - .06, y - .1, -.01), (x + .06, y + .1, .19)
        o = B.sdf_obj('Car_tyre.' + bn[6:], S.cyl((x, y, .088), .088, .040, .030, 0), lo, hi, tyre, col, .0055, 2)
        B.skin(o, r, {bn: 1})
        star = [S.sphere((x + s * .041, y + .030 * np.cos(q), .088 + .030 * np.sin(q)), .009) for q in np.arange(5) * 2 * np.pi / 5]
        o = B.sdf_obj('Car_hub.' + bn[6:], S.cyl((x + s * .022, y, .088), .050, .022, .012, 0), lo, hi, hub, col, .004, 2)
        B.skin(o, r, {bn: 1})
        o = B.sdf_obj('Car_nuts.' + bn[6:], S.union(*star), lo, hi, wht, col, .003, 1)
        B.skin(o, r, {bn: 1})
    # headlights, antenna, spoiler dots
    hl = []
    for s in (1, -1):
        y = float(S.front(body, s * .150, .235, -.6, 0))
        hl.append(S.ellipsoid((s * .150, y + .012, .235), (.032, .022, .034)))
    o = B.sdf_obj('Car_lights', S.union(*hl), (-.2, -.42, .18), (.2, -.2, .29), B.mat('Lamp', '#fff0a8', rough=.2, coat=.6, emit=.35), col, .004, 2)
    B.skin(o, r, {'body': 1})
    o = B.sdf_obj('Car_antenna', S.capsule((.10, .10, .45), (.10, .10, .555), .005), (.08, .08, .44), (.12, .12, .57), wht, col, .003, 1)
    B.skin(o, r, {'antenna': 1})
    o = B.sdf_obj('Car_ball', S.sphere((.10, .10, .572), .026), (.07, .07, .54), (.13, .13, .61), B.mat('Red', '#ff5a5f', rough=.3, coat=.4), col, .004, 1)
    B.skin(o, r, {'antenna': 1})
    lid = B.mat('CarLid', '#3585e0', rough=.35, coat=.4)
    face_eyes('Car', S.offset(body, .004), .073, .365, (.064, .030, .070), .043, r, 'body', col, lid, y0=-.6, y1=.1)
    B.decal_mouth('Car_mouth', S.offset(body, .001), (0, .212), 1.55, r, 'body', col, -.6, 0, inset=.0025)
    cheeks('Car_cheeks', body, .098, .196, .024, .016, r, 'body', col, '#ff9aa8', y0=-.6)
    return r


# ------------------------------------------------------------------ duck
def build_duck(parent):
    col = B.coll('DUCK', parent)
    b = [('root', (0, 0, 0), (0, .1, 0), None), ('body', (0, 0, .06), (0, 0, .16), 'root'), ('head', (0, -.015, .175), (0, -.015, .33), 'body'),
         ('jaw', (0, -.085, .232), (0, -.14, .225), 'head')]
    for s, t in ((1, 'L'), (-1, 'R')):
        b += [('wing.' + t, (s * .078, .0, .150), (s * .125, .03, .10), 'body'), ('leg.' + t, (s * .040, .0, .055), (s * .040, .0, .012), 'root')]
    r = B.rig('Duck_rig', b, col, B.FACE_PROPS)
    yel = B.mat('Duck', '#ffd637', rough=.75, sss=.15, sheen=.5, sss_color=(1, .7, .1), noise=.2, noise_scale=45)
    org = B.mat('Beak', '#ff9a2e', rough=.4, sss=.15, coat=.15)
    trunk = S.sunion(.03, S.ellipsoid((0, .012, .112), (.092, .104, .078)), S.ellipsoid((0, -.045, .125), (.066, .055, .062)),
                     S.capsule((0, .08, .125), (0, .135, .175), .034, .012))
    head = S.sunion(.02, S.ellipsoid((0, -.018, .248), (.086, .080, .078)), S.mirror(S.ellipsoid((.040, -.045, .225), (.042, .042, .036))))
    tuft = S.sunion(.008, S.polyline([(0, -.01, .315), (.004, .0, .347), (.018, .008, .366)], [.012, .010, .004]),
                    S.polyline([(0, .004, .315), (-.006, .018, .340), (-.022, .028, .352)], [.011, .009, .004]))
    o = B.sdf_obj('Duck_body', S.sunion(.03, trunk, head, tuft), (-.12, -.13, .02), (.12, .16, .38), yel, col, .0036, 3)
    v = verts(o)
    k = sstep(v[:, 2], .155, .205)
    B.skin(o, r, {'body': 1 - k, 'head': k})
    wing = S.mirror(S.sunion(.02, S.ellipsoid((.096, .018, .118), (.022, .052, .040)), S.capsule((.10, .05, .105), (.112, .088, .112), .018, .007)))
    o = B.sdf_obj('Duck_wings', wing, (-.14, -.05, .06), (.14, .11, .17), B.mat('DuckWing', '#ffc81f', rough=.75, sss=.15, sheen=.5, sss_color=(1, .7, .1)), col, .0034, 3)
    B.skin(o, r, side_w(verts(o), {'wing.': 1}))
    ub = S.sunion(.012, S.ellipsoid((0, -.108, .240), (.036, .042, .0125)), S.ellipsoid((0, -.092, .247), (.022, .026, .016)))
    o = B.sdf_obj('Duck_beak', ub, (-.05, -.16, .21), (.05, -.05, .28), org, col, .0024, 2)
    B.skin(o, r, {'head': 1})
    o = B.sdf_obj('Duck_jaw', S.ellipsoid((0, -.102, .2265), (.029, .035, .0085)), (-.05, -.15, .21), (.05, -.05, .25), B.mat('BeakLow', '#f58420', rough=.4, sss=.15), col, .0022, 2)
    B.skin(o, r, {'jaw': 1})
    o = B.sdf_obj('Duck_tongue', S.ellipsoid((0, -.100, .2325), (.019, .026, .0055)), (-.04, -.15, .22), (.04, -.05, .25), B.mat('Tongue', '#f0767c', rough=.4, sss=.2), col, .002, 2)
    B.skin(o, r, {'jaw': 1})
    ft = S.mirror(S.sunion(.008, S.capsule((.040, 0, .055), (.040, 0, .014), .011), S.capsule((.040, 0, .009), (.018, -.050, .008), .009, .011),
                           S.capsule((.040, 0, .009), (.042, -.058, .008), .009, .011), S.capsule((.040, 0, .009), (.066, -.048, .008), .009, .011),
                           S.half((0, 0, 1), -.5)))
    o = B.sdf_obj('Duck_feet', ft, (-.09, -.08, -.004), (.09, .03, .07), org, col, .003, 2)
    B.skin(o, r, side_w(verts(o), {'leg.': 1}))
    face_eyes('Duck', head, .036, .272, (.0205, .0115, .0245), .0165, r, 'head', col, B.mat('DuckLid', '#ffcf2e', rough=.7), y0=-.2, y1=0)
    cheeks('Duck_cheeks', head, .058, .234, .014, .010, r, 'head', col, '#ff9d5c', y0=-.2, inset=.001)
    return r


# ------------------------------------------------------------------ bunny
def build_bunny(parent):
    col = B.coll('BUNNY', parent)
    b = [('root', (0, 0, 0), (0, .1, 0), None), ('body', (0, 0, .07), (0, 0, .20), 'root'), ('head', (0, 0, .245), (0, 0, .44), 'body')]
    for s, t in ((1, 'L'), (-1, 'R')):
        b += [('ear1.' + t, (s * .046, .008, .435), (s * .060, .010, .545), 'head'), ('ear2.' + t, (s * .060, .010, .545), (s * .072, .008, .66), 'ear1.' + t),
              ('arm.' + t, (s * .078, -.012, .215), (s * .135, -.045, .165), 'body'), ('leg.' + t, (s * .055, .0, .065), (s * .055, -.05, .02), 'root')]
    r = B.rig('Bunny_rig', b, col, B.FACE_PROPS)
    fur = B.mat('Fur', '#fffaf4', rough=.85, sss=.2, sheen=.7, sss_color=(1, .7, .6), noise=.25, noise_scale=40)
    pink = B.mat('Pink', '#ffb3c1', rough=.7, sss=.15, sheen=.3)
    body = S.sunion(.03, S.ellipsoid((0, .010, .135), (.106, .096, .108)), S.ellipsoid((0, .0, .205), (.074, .066, .070)))
    head = S.sunion(.03, S.ellipsoid((0, -.005, .355), (.128, .112, .106)), S.mirror(S.ellipsoid((.045, -.062, .322), (.054, .050, .042))))
    ear = S.mirror(lambda p: S.polyline([(.046, .010, .43), (.060, .012, .545), (.072, .010, .65)], [.026, .037, .024])(
        np.stack([p[..., 0], (p[..., 1] - .010) * 1.7 + .010, p[..., 2]], -1)) * .62)
    o = B.sdf_obj('Bunny_body', S.sunion(.02, S.sunion(.02, body, head), ear), (-.15, -.14, .01), (.15, .13, .70), fur, col, .0042, 3)
    v = verts(o)
    k = sstep(v[:, 2], .225, .285)
    e1 = sstep(v[:, 2], .435, .475)
    e2 = sstep(v[:, 2], .515, .585)
    B.skin(o, r, side_w(v, {'body': 1 - k, 'head': k * (1 - e1), 'ear1.': e1 * (1 - e2), 'ear2.': e2}))
    inn = S.mirror(lambda p: S.polyline([(.049, -.012, .47), (.060, -.014, .545), (.070, -.010, .635)], [.013, .022, .012])(
        np.stack([p[..., 0], (p[..., 1] + .012) * 2.4 - .012, p[..., 2]], -1)) * .45)
    o = B.sdf_obj('Bunny_earpink', inn, (-.11, -.035, .44), (.11, .01, .66), pink, col, .003, 2)
    v = verts(o)
    e2 = sstep(v[:, 2], .515, .585)
    B.skin(o, r, side_w(v, {'ear1.': 1 - e2, 'ear2.': e2}))
    tum, tf = decal(body, (0, .150), .060, .070, y0=-.3, inset=.0015)
    o = B.obj('Bunny_tummy', tum, tf, B.mat('Tummy', '#ffe3e2', rough=.85, sheen=.4), col)
    B.skin(o, r, {'body': 1})
    o = B.sdf_obj('Bunny_tail', S.sphere((0, .112, .10), .038), (-.05, .06, .05), (.05, .16, .15), fur, col, .004, 2)
    B.skin(o, r, {'body': 1})
    arms = S.mirror(S.capsule((.076, -.010, .215), (.132, -.044, .165), .026, .029))
    o = B.sdf_obj('Bunny_arms', arms, (-.17, -.09, .12), (.17, .03, .26), fur, col, .004, 2)
    B.skin(o, r, side_w(verts(o), {'arm.': 1}))
    legs = S.mirror(S.sunion(.02, S.ellipsoid((.058, -.040, .030), (.036, .062, .030)), S.ellipsoid((.062, .0, .06), (.045, .05, .045))))
    o = B.sdf_obj('Bunny_legs', legs, (-.12, -.12, -.002), (.12, .07, .12), fur, col, .004, 2)
    B.skin(o, r, side_w(verts(o), {'leg.': 1}))
    pads = S.mirror(S.ellipsoid((.058, -.098, .030), (.017, .006, .015)))
    o = B.sdf_obj('Bunny_pads', pads, (-.09, -.11, .01), (.09, -.08, .05), pink, col, .0028, 1)
    B.skin(o, r, side_w(verts(o), {'leg.': 1}))
    y = float(S.front(head, 0., .352, -.3, 0))
    o = B.sdf_obj('Bunny_nose', S.ellipsoid((0, y - .002, .352), (.0135, .009, .0095)), (-.03, y - .02, .33), (.03, y + .02, .37), B.mat('Nose', '#ff7f96', rough=.3, coat=.5), col, .002, 2)
    B.skin(o, r, {'head': 1})
    B.decal_mouth('Bunny_mouth', head, (0, .322), .60, r, 'head', col, -.3, 0, inset=.004)
    tt = S.mirror(S.box((.0056, float(S.front(head, 0., .318, -.3, 0)) - .002, .3165), (.0052, .0035, .0075), .0025))
    o = B.sdf_obj('Bunny_teeth', tt, (-.015, -.16, .30), (.015, -.08, .33), B.mat('Teeth', '#fffdf6', rough=.2, coat=.4), col, .0014, 1)
    B.skin(o, r, {'head': 1})
    face_eyes('Bunny', head, .054, .380, (.029, .0155, .034), .0235, r, 'head', col, B.mat('BunnyLid', '#fbeee8', rough=.8), y0=-.3, y1=0)
    cheeks('Bunny_cheeks', head, .080, .332, .020, .014, r, 'head', col, '#ffb0ba', y0=-.3, inset=.001)
    return r


# ------------------------------------------------------------------ sun
def build_sun(parent):
    col = B.coll('SUN', parent)
    r = B.rig('Sun_rig', [('root', (0, 0, 0), (0, .3, 0), None), ('body', (0, 0, -.3), (0, 0, .3), 'root'), ('rays', (0, .05, 0), (0, .35, 0), 'body')], col, B.FACE_PROPS)
    ball = S.ellipsoid((0, 0, 0), (.56, .40, .56))
    yel = B.mat('Sun', '#ffcf33', rough=.6, sss=.1, emit=.42)
    o = B.sdf_obj('Sun_ball', ball, (-.58, -.42, -.58), (.58, .42, .58), yel, col, .022, 3)
    B.skin(o, r, {'body': 1})
    ry = []
    for i in range(14):
        a = i * 2 * np.pi / 14
        d = np.array([np.cos(a), 0, np.sin(a)])
        L = .80 if i % 2 == 0 else .72
        ry.append(S.capsule(tuple(d * .56 + [0, .08, 0]), tuple(d * (L - .045) + [0, .08, 0]), .088, .040))
    o = B.sdf_obj('Sun_rays', S.union(*ry), (-.86, -.05, -.86), (.86, .22, .86), B.mat('SunRay', '#ffae2b', rough=.6, emit=.42), col, .016, 3)
    B.skin(o, r, {'rays': 1})
    face_eyes('Sun', ball, .175, .10, (.115, .055, .130), .080, r, 'body', col, B.mat('SunLid', '#ffc526', rough=.6, emit=.3), y0=-.6, y1=0)
    B.decal_mouth('Sun_mouth', ball, (0, -.13), 2.9, r, 'body', col, -.6, 0, inset=.0022)
    cheeks('Sun_cheeks', ball, .30, -.10, .070, .050, r, 'body', col, '#ff9355', y0=-.6, inset=.004)
    return r
