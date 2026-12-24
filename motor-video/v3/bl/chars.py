"""Personajes originales: el mecánico y la clienta. Cabeza blanca, ojos negros "de tinta", contorno grueso, manos esculpidas."""
from lib import *

HR, HN = V(.99, .9, .97), 2.55       # radios de la cabeza y "cuadratura"
HC = V(0, 0, .86)                    # centro de la cabeza respecto al cuello
SKIN = lambda: mat("skin", "#f7f3ee", .55, emit=.05)
INKF = lambda: mat("inkf", "#08080c", .32)


def head_y(x, z):
    q = 1 - np.abs(x / HR[0]) ** HN - np.abs(z / HR[2]) ** HN
    return -HR[1] * np.maximum(q, 1e-3) ** (1 / HN)


def on_head(x, z, eps):
    """(x, z) en la cara -> punto 3D pegado a la cabeza"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    return np.stack([x * (1 + eps * .3), head_y(x, z) - eps, z * (1 + eps * .3)], -1) + HC


class Ribbon:
    """Trazo de tinta sobre la cara"""
    def __init__(s, name, n, m, parent, eps):
        s.n, s.eps = n, eps; s.d = Dyn(name, n * 3, grid_faces(n, 3), m, parent)

    def set(s, x, z, w):
        P = np.stack([x, z], -1); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        N = np.stack([-T[:, 1], T[:, 0]], -1); w = np.broadcast_to(w, (s.n,))[:, None]
        rows = [on_head(*(P + N * w * k).T, s.eps + (.018 if k == 0 else 0)) for k in (-1, 0, 1)]
        s.d.set(np.stack(rows, 1).reshape(-1, 3))


class Fill:
    """Relleno entre dos curvas z=f1(x), z=f2(x)"""
    def __init__(s, name, n, k, m, parent, eps):
        s.n, s.k, s.eps = n, k, eps; s.d = Dyn(name, n * k, grid_faces(n, k), m, parent)

    def set(s, x, z0, z1):
        u = np.linspace(0, 1, s.k)[None]; X = np.repeat(x[:, None], s.k, 1); Z = z0[:, None] * (1 - u) + z1[:, None] * u
        s.d.set(on_head(X, Z, s.eps).reshape(-1, 3))


class Eye:
    NA, NR = 72, 7

    def __init__(s, name, m, parent, side):
        f = grid_faces(s.NR, s.NA, True); s.side = side
        s.d = Dyn(name, s.NA * s.NR, f, m, parent)
        s.hl = Dyn(name + "_hl", 24 * 3, grid_faces(3, 24, True), mat("hl", "#ffffff", .3, emit=.6), parent)

    def set(s, look, blink, scale, happy, rx=.185, rz=.33, x0=.36, z0=.06):
        th = np.linspace(0, 2 * np.pi, s.NA, endpoint=False)
        # corte "pastel" que apunta hacia donde mira
        a0 = math.atan2(look[1] + .75, look[0] + .55 * (1 if look[0] >= -.12 else -1))
        d = np.abs((th - a0 + np.pi) % (2 * np.pi) - np.pi); cut = np.clip((.36 - d) / .05, 0, 1) * (1 - happy) * (1 - blink)
        r = 1 - .74 * cut
        q = np.linspace(.02, 1, s.NR)[:, None] * r[None]
        X, Z = q * np.cos(th), q * np.sin(th)
        k = max(blink, happy)
        sz = scale * (1 - .86 * k); sx = scale * (1 + .12 * k)
        bow = (.62 * happy - .25 * blink * (1 - happy)) * rz
        cx = s.side * x0 + .11 * look[0]; cz = z0 + .10 * look[1]
        s.d.set(on_head(cx + X * rx * sx, cz + Z * rz * sz + bow * (1 - X ** 2) - .35 * bow, .012).reshape(-1, 3))
        q = np.linspace(.02, 1, 3)[:, None]; th = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        g = (1 - k) if k < .4 else 0
        s.hl.set(on_head(cx - .06 + q * np.cos(th) * .032 * g, cz - .15 + q * np.sin(th) * .045 * g, .024 if g else -.2).reshape(-1, 3))


# ------------------------------------------------------------------ manos (esculpidas una vez por forma)
def hand_sdf(shape):
    F = {   # dedos: (base x, dirección, largo); pulgar aparte
        "open":  ([(-.16, (-.22, -.05, 1), .27), (-.0, (0, -.05, 1), .31), (.15, (.2, -.05, 1), .27)], ((.17, -.05, .10), (.42, -.12, .26))),
        "flat":  ([(-.16, (-.12, -.25, 1), .27), (-.0, (0, -.25, 1), .31), (.15, (.12, -.25, 1), .27)], ((.17, -.05, .10), (.40, -.10, .22))),
        "relax": ([(-.14, (-.05, -.55, 1), .2), (.0, (0, -.5, 1), .23), (.14, (.05, -.45, 1), .2)], ((.15, -.08, .10), (.26, -.26, .26))),
        "point": ([(.13, (.05, -.04, 1), .36)], ((.12, -.18, .12), (-.02, -.27, .22))),
        "fist":  ([], ((.12, -.18, .12), (-.04, -.27, .22))),
        "thumb": ([], ((.10, -.02, .16), (.44, -.02, .24))),
    }[shape]

    def fn(p):
        d = ell(p, (0, 0, .16), (.235, .15, .22))
        d = smin(d, cap(p, (0, 0, -.12), (0, 0, .05), .115, .15), .08)
        for bx, dr, ln in F[0]:
            dr = np.array(dr, float); dr /= np.linalg.norm(dr); a = V(bx, 0, .24)
            d = smin(d, cap(p, a, a + dr * ln, .092, .082), .035)
        if shape in ("fist", "point", "thumb"):   # dedos doblados
            for i, bx in enumerate((-.15, -.0, .14)):
                if shape == "point" and i == 2:
                    continue
                d = smin(d, cap(p, (bx, -.02, .32), (bx, -.17, .2), .088, .085), .022)
                d = smin(d, cap(p, (bx, -.17, .2), (bx * .9, -.12, .1), .08, .075), .022)
        a, b = F[1]
        return smin(d, cap(p, a, b, .088, .082), .03)
    return fn


HANDS = {}


def hand_mesh(shape):
    if shape not in HANDS:
        fn = hand_sdf(shape); v, f = polygonize(fn, (-.5, -.5, -.3), (.7, .35, .8), .022); n = grad(fn, v, .012)
        a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        HANDS[shape] = (v, f[:, ::-1] if (a * n[f[:, 0]]).sum(-1).mean() < 0 else f, n)
    return HANDS[shape]


# ------------------------------------------------------------------ poses de brazo (lado s=+1 izquierda del personaje, x>0)
# pos de la mano, codo (desvío), dedos hacia, palma hacia, forma
P = {
    "rest":    ((.98, -.12, 1.02), (.26, .1, .05), (.12, -.15, -1), (-.9, -.2, 0), "relax"),
    "hip":     ((.72, -.22, 1.28), (.72, .15, -.05), (-.8, -.35, -.35), (0, .3, -1), "fist"),
    "explain": ((1.18, -.72, 1.75), (.18, .1, -.42), (.55, -.6, .45), (-.15, -.5, 1), "flat"),
    "explain2": ((.86, -.98, 1.92), (.35, .1, -.42), (.1, -.65, .75), (-.7, -.3, .6), "open"),
    "point":   ((.72, -1.05, 2.18), (.42, .1, -.42), (-.08, -.55, 1), (-.3, -1, -.2), "point"),
    "pointup": ((1.08, -.55, 2.75), (.35, .1, -.35), (.12, -.1, 1), (0, -1, 0), "point"),
    "side":    ((1.45, -.45, 2.05), (.1, .1, -.3), (1, -.35, .2), (0, -.5, 1), "flat"),
    "sideup":  ((1.42, -.35, 2.75), (.2, .1, -.38), (.75, -.1, .8), (0, -1, .1), "point"),
    "thumb":   ((.95, -.92, 2.02), (.35, .1, -.42), (-1, -.15, .1), (-.1, 1, 0), "thumb"),
    "chin":    ((.40, -.98, 2.12), (.62, .1, -.48), (-.35, .1, 1), (0, 1, .1), "point"),
    "shrug":   ((1.42, -.45, 2.02), (.12, .15, -.52), (.85, -.35, .3), (0, -.35, 1), "flat"),
    "wave":    ((1.32, -.3, 2.95), (.32, .1, -.42), (.25, -.1, 1), (0, -1, 0), "open"),
    "cheer":   ((1.22, -.15, 3.75), (.42, .1, -.1), (.12, -.05, 1), (0, -1, 0), "fist"),
    "face":    ((1.02, -.72, 2.9), (.5, .1, -.45), (-.3, .1, 1), (-1, .3, 0), "open"),
    "hold":    ((.92, -.75, 1.95), (.35, .1, -.42), (-.25, -.7, .55), (-1, 0, 0), "fist"),
    "cover":   ((.42, -1.0, 2.95), (.72, .1, -.4), (-.6, .1, .8), (0, 1, 0), "open"),
}


def torso_mec(p):
    d = cap(p, (0, .02, 1.38), (0, 0, 2.0), .60, .55)
    d = smin(d, cap(p, (-.3, 0, 2.14), (.3, 0, 2.14), .32), .22)
    return smin(d, box(p, (0, .02, 1.16), (.48, .36, .16), .14), .12) * 1.0


def torso_cli(p):
    d = cap(p, (0, .02, 1.5), (0, 0, 2.02), .47, .44)
    d = smin(d, cap(p, (-.25, 0, 2.13), (.25, 0, 2.13), .28), .2)
    return smin(d, ell(p, (0, .02, 1.22), (.58, .48, .34)), .16)


def shell(base, z0, z1, off, rd=.015):
    return lambda p: smax(base(p) - off, np.abs(p[..., 2] - (z0 + z1) / 2) - (z1 - z0) / 2, rd * 2)


def decal(name, fn, cx, cz, r, m, parent, n=28, eps=.012, y0=-3.):
    """Calcomanía redonda pegada sobre una superficie SDF mirando hacia -Y"""
    g = np.linspace(-1, 1, n); X, Z = np.meshgrid(g, g, indexing="ij"); p = np.stack([cx + X * r, np.full_like(X, y0), cz + Z * r], -1)
    for _ in range(40):
        p[..., 1] += np.clip(fn(p), -.2, .3) * .9
    p[..., 1] -= eps
    me = mesh(name, p.reshape(-1, 3), grid_faces(n, n), m); uv = me.uv_layers.new()
    idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", idx)
    U = np.stack([(X + 1) / 2, (Z + 1) / 2], -1).reshape(-1, 2)[idx]; uv.data.foreach_set("uv", U.astype(np.float32).ravel())
    o = obj(name, me, parent); return o


class Char:
    def __init__(s, kind, assets, scale=1.):
        s.kind = kind; k = kind; mec = kind == "mec"
        s.root = empty(k + "_root"); s.root.scale = (scale,) * 3
        s.body = empty(k + "_body", s.root); s.head = empty(k + "_head", s.body, (0, 0, 2.5))
        OL = .034
        sk = SKIN()
        fh = lambda p: sell(p, HC, HR, HN)
        sculpt(k + "_skull", fh, (-1.1, -1.05, -.25), (1.1, 1.05, 1.95), .05, sk, s.head, OL)
        ear = lambda p: smax(ell(p, (.98, .05, .8), (.13, .1, .2)), -ell(p, (1.03, -.06, .8), (.07, .07, .12)), .03)
        for sd in ((1, -1) if mec else ()):
            sculpt(k + f"_ear{sd}", lambda p, sd=sd: ear(p * V(sd, 1, 1)), (-1.3, -.2, .5) if sd < 0 else (.7, -.2, .5), (-.7, .3, 1.1) if sd < 0 else (1.3, .3, 1.1), .03, sk, s.head, .026)
        # cara
        ik = INKF()
        s.eyes = [Eye(k + f"_eye{i}", ik, s.head, sd) for i, sd in enumerate((-1, 1))]
        s.brows = [Ribbon(k + f"_brow{i}", 14, ik, s.head, .02) for i in range(2)]
        s.mo = Fill(k + "_mouth", 30, 9, mat("mouth", "#3a0a12", .5), s.head, .008)
        s.tg = Fill(k + "_tongue", 30, 6, mat("tongue", "#ef5a66", .4), s.head, .016)
        s.te = Fill(k + "_teeth", 30, 5, mat("teeth", "#ffffff", .25, emit=.12), s.head, .016)
        lip = ik if mec else mat("lip", "#8f0f22", .35)
        s.lu = Ribbon(k + "_lipu", 30, lip, s.head, .024); s.ll = Ribbon(k + "_lipl", 30, lip, s.head, .024)
        s.lash = []
        if not mec:
            s.lash = [Ribbon(k + f"_lash{i}", 8, ik, s.head, .014) for i in range(4)]
            for sd in (-1, 1):
                th = np.linspace(0, 2 * np.pi, 36, endpoint=False); q = np.linspace(.02, 1, 4)[:, None]
                d = Dyn(k + f"_blush{sd}", 36 * 4, grid_faces(4, 36, True), mat("blush", "#ffb3ad", .6, emit=.05), s.head)
                d.set(on_head(sd * .60 + q * np.cos(th) * .15, -.33 + q * np.sin(th) * .085, .006).reshape(-1, 3))
        getattr(s, "dress_" + k)(assets, OL)
        # brazos, piernas, manos
        s.arm = [Tube(k + f"_arm{i}", sk, s.body, OL, 22, 18) for i in range(2)]
        slm = mat("blue", "#0d5fd0", .55, bump=.12, bscale=60) if mec else mat("redc", "#e01b22", .55, bump=.1, bscale=60)
        s.slv = [Tube(k + f"_slv{i}", slm, s.body, OL, 14, 22) for i in range(2)]
        s.cuff = [Tube(k + f"_cuff{i}", mat("yel", "#ffd21a", .5) if mec else mat("cream", "#fff1dc", .55), s.body, OL * .8, 8, 22) for i in range(2)]
        legm = slm if mec else sk
        s.leg = [Tube(k + f"_leg{i}", legm, s.root, OL, 14, 20) for i in range(2)]
        s.hands = []
        for i, sd in enumerate((-1, 1)):
            e = empty(k + f"_hand{i}", s.body); H = {}
            for sh in ("open", "flat", "relax", "point", "fist", "thumb"):
                v, f, n = hand_mesh(sh)
                if sd > 0:      # la malla base tiene el pulgar en +x
                    v, f, n = v * V(-1, 1, 1), f[:, ::-1], n * V(-1, 1, 1)
                o = obj(k + f"_h{i}{sh}", mesh(k + f"_h{i}{sh}", v, f, sk, normals=n), e); hull(o, v, n, f, OL * .85); set_vis(o, False); H[sh] = o
            s.hands.append((e, H))
        s.shoes(mec, OL)
        s.root_loc = V(0, 0, 0); s.ry = 0.

    # -------------------------------------------------------------- vestuario
    def shoes(s, mec, OL):
        def sh(p):
            d = ell(p, (0, -.17, .17), (.215, .36, .19)); d = smin(d, cap(p, (0, .03, .2), (0, .03, .42), .19, .185), .1)
            return smax(d, -(p[..., 2] - .05), .04)
        sole = lambda p: smax(smax(sh(p) - .035, p[..., 2] - .1, .02), -(p[..., 2] - .0), .02)
        for sd in (-1, 1):
            e = empty(s.kind + f"_foot{sd}", s.root, (sd * .31, 0, 0), (0, 0, sd * .16))
            m = mat("boot", "#3b2416", .45, coat=.3) if mec else mat("snk", "#f4f4f4", .5)
            sculpt(s.kind + f"_shoe{sd}", sh, (-.35, -.65, -.02), (.35, .35, .7), .03, m, e, OL)
            sculpt(s.kind + f"_sole{sd}", sole, (-.35, -.65, -.03), (.35, .35, .2), .025, mat("sole", "#14141a", .7) if mec else mat("solec", "#e01b22", .6), e, OL * .8)
            for j in range(3):
                z = .30 - j * .055; y = -.20 - j * .09
                curve_tube(s.kind + f"_lace{sd}{j}", [(-.10, y + .03, z), (0, y - .02, z + .035), (.10, y + .03, z)], .016, mat("lace", "#ffd21a", .5) if mec else mat("lacec", "#e01b22", .5), e)

    def dress_mec(s, A, OL):
        B = s.body; t = torso_mec
        blue, yel, br = mat("blue", "#0d5fd0", .55, bump=.12, bscale=60), mat("yel", "#ffd21a", .5), mat("leather", "#7a451c", .5, bump=.3, bscale=30)
        met = mat("steel", "#cfd6de", .22, 1.)
        lo, hi = (-1, -.9, .8), (1, .9, 2.7)
        sculpt("mec_torso", t, lo, hi, .045, blue, B, OL)
        sculpt("mec_belt", shell(t, 1.30, 1.47, .045), lo, hi, .035, br, B, OL * .8)
        sculpt("mec_stripe", shell(t, 1.70, 1.80, .012), lo, hi, .03, yel, B, OL * .5)
        prim("mec_buckle", "box", met, B, (0, -.665, 1.385), size=(.24, .06, .2), bevel=.03, ol=.018)
        # cierre, solapas y cuello
        zip_ = lambda p: smax(t(p) - .02, np.maximum(np.abs(p[..., 0]) - .022, np.maximum(p[..., 1], np.abs(p[..., 2] - 1.95) - .5)), .01)
        sculpt("mec_zip", zip_, (-.1, -.8, 1.4), (.1, 0, 2.6), .018, met, B)
        for sd in (-1, 1):
            c = lambda p, sd=sd: smax(torso_mec(p) - .055, box(p * V(sd, 1, 1) @ np.array([[.82, 0, -.57], [0, 1, 0], [.57, 0, .82]]), (.80 * .2 + 1.36 - .02, -.3, 2.36 * .82 - .2 * .57 - .10), (.17, .4, .11), .03), .02)
            col = lambda p, sd=sd: smax(cap(p, (sd * .05, -.30, 2.36), (sd * .36, -.02, 2.52), .16), -cap(p, (0, 0, 2.3), (0, 0, 3), .26), .03)
            sculpt(f"mec_col{sd}", col, (-.7, -.7, 2.0), (.7, .4, 2.8), .03, yel, B, OL * .7)
        pk = lambda p: smax(t(p) - .035, box(p, (.31, -.5, 1.98), (.17, .4, .13), .04), .02)
        sculpt("mec_pocket", pk, (0, -.9, 1.7), (.7, 0, 2.25), .025, mat("blue2", "#0a4db0", .55), B, OL * .6)
        for j, c in enumerate(("#ee1400", "#ffd21a")):   # lapicero y destornillador en el bolsillo
            prim(f"mec_pen{j}", "cyl", mat(f"pen{j}", c, .35), B, (.25 + j * .11, -.60, 2.14), (.12, 0, 0), size=(.026, 0, .2), bevel=.01, ol=.014)
        decal("mec_badge", lambda p: t(p) - .012, -.30, 1.99, .165, img_mat("logo", A / "logo-gasotica-circular.png", .4), B, eps=.02)
        # bolsa de herramientas y llave
        pouch = lambda p: smin(box(p, (-.60, -.18, 1.16), (.13, .2, .2), .06), box(p, (-.60, -.18, 1.32), (.15, .22, .05), .03), .02)
        sculpt("mec_pouch", pouch, (-.9, -.6, .8), (-.3, .3, 1.5), .03, br, B, OL * .8)
        # llave inglesa de la mano (se muestra según el plano)
        def wr(p):
            d = box(p, (0, 0, .1), (.055, .035, .42), .03); q = cyl(p, (0, 0, .62), 1, .17, .045, .02)
            q = smax(q, -box(p, (0, 0, .74), (.075, .2, .14), .01), .015); r = smax(cyl(p, (0, 0, -.42), 1, .14, .045, .02), -cyl(p, (0, 0, -.42), 1, .075, .2, .005), .015)
            return smin(smin(d, q, .05), r, .05)
        s.wrench = sculpt("mec_wrench", wr, (-.3, -.12, -.7), (.3, .12, .95), .018, met, None, .022)
        # bigote y patillas
        mu = lambda p: smin(*[cap(p, V(sd * .06, 0, .02) + V(0, -.98, .60), V(sd * .27, 0, -.045) + V(0, -.90, .60), .085, .05) for sd in (-1, 1)], .03)
        mu2 = lambda p: smin(mu(p), smin(*[cap(p, V(sd * .27, -.90, .555), V(sd * .40, -.83, .63), .05, .02) for sd in (-1, 1)], .001), .03)
        s.must = sculpt("mec_must", mu2, (-.55, -1.2, .4), (.55, -.6, .85), .02, mat("hairb", "#1a100c", .5), s.head)
        hair = lambda p: smax(smax(sell(p, HC, HR + .055, HN), -(p[..., 1] - .02 - .35 * np.maximum(0, .95 - p[..., 2])), .05), -(p[..., 2] - .42), .06)
        sculpt("mec_hair", hair, (-1.2, -.3, .2), (1.2, 1.1, 2.0), .045, mat("hairb", "#1a100c", .5), s.head, OL * .8)
        # gorra
        tilt = lambda p: p[..., 2] - 1.36 + .10 * p[..., 1]
        dome = lambda p: smax(ell(p, HC + V(0, .03, .12), (1.09, 1.02, 1.06)), -tilt(p), .05)
        band = lambda p: smax(ell(p, HC + V(0, .03, .12), (1.125, 1.055, 1.10)), np.abs(tilt(p) - .06) - .085, .03)

        def brim(p):
            x, y, z = p[..., 0], p[..., 1], p[..., 2]
            zc = 1.45 - .20 * (x / .9) ** 2 - .16 * np.clip(-y - .85, 0, 1)
            d = np.abs(z - zc) - .03; e = np.sqrt((x / .86) ** 2 + ((y + .72) / .86) ** 2) - 1
            return smax(smax(d, e * .6, .05), y + .55, .03)
        sculpt("mec_cap", dome, (-1.25, -1.2, 1.0), (1.25, 1.2, 2.25), .045, blue, s.head, OL)
        sculpt("mec_band", band, (-1.3, -1.3, 1.0), (1.3, 1.3, 1.7), .035, yel, s.head, OL * .7)
        sculpt("mec_brim", brim, (-1, -1.7, 1.0), (1, -.4, 1.62), .028, mat("blue2", "#0a4db0", .55), s.head, OL)
        prim("mec_button", "sph", yel, s.head, (0, .03, 2.05), size=(.09, .09, .05), ol=.02)
        decal("mec_logo", dome, 0, 1.77, .24, img_mat("logo", A / "logo-gasotica-circular.png", .4), s.head, eps=.02)

    def dress_cli(s, A, OL):
        B = s.body; t = torso_cli
        red, jean = mat("redc", "#e01b22", .55, bump=.1, bscale=60), mat("jean", "#2a4d86", .75, bump=.25, bscale=90)
        gold, cream = mat("gold", "#ffc62b", .25, 1.), mat("cream", "#fff1dc", .55)
        lo, hi = (-1, -.9, .7), (1, .9, 2.7)
        sculpt("cli_torso", t, lo, hi, .045, red, B, OL)

        def skirt(p):
            r = .50 + .20 * np.clip((1.52 - p[..., 2]) / .6, 0, 1); a = np.arctan2(p[..., 1], p[..., 0])
            q = np.hypot(p[..., 0], (p[..., 1] - .02) * 1.12) - r - .018 * np.sin(a * 11) * np.clip((1.45 - p[..., 2]) / .5, 0, 1)
            return smax(q * .85, np.abs(p[..., 2] - 1.18) - .32, .05)
        sculpt("cli_skirt", skirt, (-1, -.9, .75), (1, .9, 1.6), .035, jean, B, OL)
        sculpt("cli_belt", shell(lambda p: smin(t(p), skirt(p), .02), 1.42, 1.53, .035), lo, hi, .032, mat("belt", "#5d2c12", .5), B, OL * .7)
        prim("cli_buckle", "cyl", gold, B, (0, -.60, 1.475), (math.pi / 2, 0, 0), size=(.09, 0, .05), bevel=.015, ol=.015)
        nk = lambda p: smax(torus(p, (0, -.03, 2.42), 2, .30, .06), t(p) - .12, .02)
        sculpt("cli_neck", nk, (-.6, -.6, 2.2), (.6, .5, 2.6), .025, cream, B, OL * .6)
        # bolso cruzado
        st = [(.40, -.30, 2.36), (.18, -.50, 2.05), (-.15, -.56, 1.72), (-.50, -.42, 1.38)]
        curve_tube("cli_strap", st, .035, mat("belt", "#5d2c12", .5), B)
        bag = lambda p: smin(box(p, (-.72, -.12, 1.10), (.13, .26, .22), .08), box(p, (-.77, -.12, 1.2), (.11, .27, .12), .06), .02)
        sculpt("cli_bag", bag, (-1.05, -.55, .75), (-.4, .35, 1.5), .03, mat("bag", "#ffb01f", .5), B, OL * .8)
        # pelo: casquete + flequillo + melena con mechones
        hm = mat("hairc", "#4a2110", .36, coat=.25)

        def strands(p):
            a = np.arctan2(p[..., 0], p[..., 1] + .001)
            return .022 * np.sin(a * 13 + 2.2 * np.sin(p[..., 2] * 1.6)) + .012 * np.sin(a * 29 + p[..., 2] * 2.)

        def hair(p):
            x, y, z = p[..., 0], p[..., 1], p[..., 2]
            sk = sell(p, HC + V(0, .05, .06), HR + V(.11, .11, .13), 2.35)
            face = smin(ell(p, V(.02, -1.0, .60), (.86, .62, .86)), ell(p, V(-.12, -1.05, 1.06), (.70, .6, .52)), .1)
            d = smax(sk, -face, .06)
            d = smax(d, -(y + .12 + .0 * z) - 2.2 * np.clip(z - .62, 0, 1), .08)   # nada de pelo bajo la barbilla
            wav = .09 * np.sin(z * 3.1 + 1.) * np.clip((1. - z), 0, 1.2)
            q = p - np.stack([wav * np.sign(x), 0 * x, 0 * x], -1)
            back = ell(q, (0, .48, .0), (1.04, .52, 1.45))
            for sd in (-1, 1):
                back = smin(back, cap(q, (sd * .98, .02, .95), (sd * 1.0, -.10, -.55), .20, .15), .12)
            d = smin(d, smax(back, -(z + 1.02 + .12 * np.sin(x * 9)), .08), .12)
            return (d + strands(p)) * .8
        sculpt("cli_hair", hair, (-1.5, -1.25, -1.3), (1.5, 1.3, 2.2), .045, hm, s.head, OL)

        def fringe(p):
            d = cap(p, (-.42, -.80, 1.62), (.52, -.98, 1.36), .17, .12)
            d = smin(d, cap(p, (.45, -.97, 1.38), (.90, -.62, 1.08), .12, .06), .08)
            d = smin(d, cap(p, (-.42, -.80, 1.60), (-.88, -.58, 1.18), .14, .06), .08)
            return (d + .018 * np.sin((p[..., 2] * 1.0 + p[..., 0] * .28) * 42)) * .85
        sculpt("cli_fringe", fringe, (-1.2, -1.3, .9), (1.2, -.3, 1.95), .032, hm, s.head, OL * .8)
        hb = lambda p: smax(sell(p, HC + V(0, .05, .06), HR + V(.15, .15, .175), 2.35), np.abs(p[..., 1] * .96 + (p[..., 2] - 1.7) * .28 + .12) - .075, .02)
        hb2 = lambda p: smax(hb(p), -(p[..., 2] - .75), .02)
        sculpt("cli_band", hb2, (-1.4, -.7, .6), (1.4, .9, 2.3), .035, mat("yel", "#ffd21a", .5), s.head, OL * .7)
        for sd in (-1, 1):
            prim(f"cli_ear{sd}", "sph", gold, s.head, (sd * .93, -.36, .42), size=(.075, .075, .075), ol=.018)

    # -------------------------------------------------------------- estado -> geometría
    def apply(s, S):
        """S: loc, ry, jump, lean, sway, squash, head(rx,ry,rz), arms[2]=dict(pos,bend,d,n,shape), look, blink, eye, happy, brow(h, ang, asym), mouth(o,w,sm,asym)"""
        s.root.location = tuple(S["loc"]); s.root.rotation_euler = (0, 0, S["ry"])
        J, sq = S["jump"], S["squash"]
        s.body.location = (S["sway"] * .10, 0, J - .10 * sq); s.body.rotation_euler = (S["lean"], S["sway"] * .08, S.get("twist", 0))
        s.body.scale = (1 + .05 * sq, 1 + .05 * sq, 1 - .05 * sq)
        rx, ry, rz = S["head"]; s.head.rotation_euler = (rx, rz, ry); s.head.location = (0, -.03, 2.5 - .05 * sq)
        for i, sd in enumerate((-1, 1)):
            a = S["arms"][i]; sh = V(sd * .40, .0, 2.18) if s.kind == "mec" else V(sd * .32, 0, 2.16)
            h = V(*a["pos"]) * V(sd, 1, 1); b = (sh + h) / 2 + V(*a["bend"]) * V(sd, 1, 1) * 1.25
            d, n = V(*a["d"]) * V(sd, 1, 1), V(*a["n"]) * V(sd, 1, 1)
            wr = h - d / np.linalg.norm(d) * .10
            s.arm[i].set(bez(sh, b, wr, 22), np.linspace(.15, .125, 22))
            L = .60 if s.kind == "mec" else .50
            c = bez(sh, b, wr, 14, 0, L); s.slv[i].set(c, capr(14, .24, .255 if s.kind == "mec" else .27, 4, 1))
            s.cuff[i].set(bez(sh, b, wr, 8, L - .07, L + .045), capr(8, .275, .275, 1, 1))
            e, H = s.hands[i]; M = Matrix.Identity(4); R = look_matrix(d, n)
            for r in range(3):
                for q in range(3):
                    M[r][q] = R[r, q]
            M.translation = Vector(h); e.matrix_basis = M @ Matrix.Scale(1.12, 4)
            for k, o in H.items():
                set_vis(o, k == a["shape"])
            hip = V(sd * .27, .02, 1.12 + J - .10 * sq); ft = V(sd * .31, .03, .38 + max(0, J) * .82)
            mid = (hip + ft) / 2 + V(sd * .06 * sq, -.30 * max(sq, 0), 0)
            s.leg[i].set(bez(hip, mid, ft, 14), np.linspace(.27, .225, 14) if s.kind == "mec" else np.linspace(.19, .16, 14))
            bpy.data.objects[f"{s.kind}_foot{sd}"].location = (sd * .31, 0, max(0, J) * .82)
        # cara
        for e in s.eyes:
            e.set(S["look"], S["blink"], S["eye"], S["happy"], *((.185, .30, .35, .01) if s.kind == "mec" else (.195, .36)))
        bh, ba, asy = S["brow"]; u = np.linspace(-1, 1, 14)
        for i, sd in enumerate((-1, 1)):
            z0 = (.40 if s.kind == "mec" else .56) + bh + asy * sd * .10 + .05 * (S["eye"] - 1); w = (.052 if s.kind == "mec" else .032) * np.sqrt(np.maximum(1 - (u * .96) ** 2, .02))
            zz = z0 + ba * sd * u * .5 + .05 * (1 - u * u)
            s.brows[i].set(sd * .37 + .05 * S["look"][0] + u * .19, np.minimum(zz, .52 if s.kind == "mec" else .80), w)
        o, wd, sm, asm = S["mouth"]; u = np.linspace(-1, 1, 30); hw = wd * .5; zc = -.40 if s.kind == "mec" else -.42
        cur = sm * .16 * (u * u) - sm * .06 + asm * .05 * u; op = np.sqrt(np.maximum(1 - u ** 2, 0)) ** .85 * o * .42
        up, lw = zc + cur + op * .30, zc + cur - op * .70
        X = u * hw; ev = 0 if o > .04 else -.3
        s.mo.eps = .008 + ev; s.mo.set(X, lw, up)
        tt = np.minimum(up, np.maximum(lw, zc + cur + (.30 - .28) * o * .42)); s.te.eps = .016 if o > .22 else -.3
        k = np.clip(1 - np.abs(u) * 1.02, 0, 1) ** .3; s.te.set(X * .93, up + (np.maximum(up - .075, lw) - up) * k, up)
        s.tg.eps = .014 if o > .25 else -.3
        tz = zc + cur.min() - o * .42 * .30 - .35 * o * .42 * (u * 1.15) ** 2; s.tg.set(X * .86, lw * .97 + zc * .03, np.maximum(lw * .97 + zc * .03, tz))
        lwid = (.030 if s.kind == "mec" else .028) * (1 + .15 * o); en = np.sqrt(np.maximum(1 - (u * .985) ** 2, .03)) ** .5
        s.lu.set(X, up, lwid * en); s.ll.set(X, lw, lwid * en)
        if s.lash:
            hp = max(S["blink"], S["happy"])
            for j, r in enumerate(s.lash):
                sd = -1 if j < 2 else 1; k = j % 2; t = np.linspace(0, 1, 8); e = S["eye"]
                x0 = sd * (.36 + .175 * e * (1 - .10 * k) * (1 + .1 * hp)) + .11 * S["look"][0]; z0 = .06 + .10 * S["look"][1] + (.13 + .13 * k) * e * (1 - hp) - .02 * hp
                r.set(x0 + sd * t * .12, z0 + t * (.03 + .075 * k) + .05 * t * t, .026 * (1 - t * .8))
        if s.kind == "mec":   # el bigote sube con la boca
            s.must.location = (0, 0, .035 * o + .02 * max(sm, 0)); 
