"""Guion técnico (sin Blender): tiempos por palabra, planos de cámara, ángulo del motor y proyección 3D -> pantalla."""
import json, math, re, unicodedata
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
TM = json.loads((ROOT / "data" / "timing.json").read_text()); L = TM["lines"]; DUR = TM["duration"]
FPS = 24


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def hit(i, w, n=0):
    w = norm(w); h = [x for x in L[i]["words"] if norm(x["w"]).startswith(w)]
    if len(h) <= n:
        raise KeyError(f"{w} no está en la línea {i}: {[x['w'] for x in L[i]['words']]}")
    return h[n]


W = lambda i, w, n=0: hit(i, w, n)["s"]
WE = lambda i, w, n=0: hit(i, w, n)["e"]
S = lambda i: L[i]["start"]
E = lambda i: L[i]["end"]
clamp = lambda x, a=0., b=1.: max(a, min(b, x))
ss = lambda x: clamp(x) ** 2 * (3 - 2 * clamp(x))
EZ = {"lin": lambda u: u, "io": lambda u: 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2, "out": lambda u: 1 - (1 - u) ** 3, "in": lambda u: u ** 3, "s": ss,
      "back": lambda u: 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2}
env = lambda t, a, b, fi=.12, fo=.25: ss((t - a) / fi) * (1 - ss((t - b) / fo))

T_LOGO = E(21) + .12
T_HALL = WE(4, "dentro") + .02
T_BOOM, T_IGN, T_PUNCH = W(2, "explosiones") - .02, W(8, "enciende") - .05, W(9, "empujon") - .02
T_TRUCK = W(19, "dos") - .10

# ------------------------------------------------------------------ planos: (inicio, escenario, cámara A, cámara B, curva, opciones)
# cámara = (posición, mira a, fov vertical). opts: mec/cli = (x, y, z, giro, escala), f = diafragma (desenfoque)
G2 = dict(mec=(-1.22, 0, 0, .16, 1), cli=(1.22, .1, 0, -.16, 1))
SHOTS = [
    (0, "garage", ((-.95, -9.4, 3.3), (-1.05, 0, 3.05), 38), ((0, -14.6, 3.5), (0, 0, 2.75), 38), "io", G2),
    (S(1) - .06, "garage", ((1.5, -8.6, 3.2), (1.25, 0, 2.95), 40), ((1.35, -7.9, 3.25), (1.22, 0, 3.0), 40), "lin", dict(cli=(1.22, .1, 0, -.02, 1), f=1.6)),
    (S(2) - .06, "garage", ((-3.4, -11.4, 2.6), (.55, 0, 2.9), 40), ((-3.0, -12.4, 2.8), (.75, 0, 3.0), 40), "out", dict(mec=(-1.15, 0, 0, -.12, 1), hot=1)),
    (S(3) - .04, "garage", ((1.0, -8.6, 2.7), (1.2, 0, 3.15), 42), ((1.12, -6.7, 2.9), (1.2, 0, 3.3), 42), "out", dict(cli=(1.22, .1, 0, -.02, 1), f=1.6, hot=1)),
    (S(4) - .05, "garage", ((0, -14.6, 3.5), (.2, 0, 2.75), 38), ((.3, -13.8, 3.6), (.5, 0, 2.8), 38), "lin", G2),
    (W(4, "dentro") - .22, "garage", ((.3, -13.8, 3.6), (.5, 0, 2.8), 38), ((3.58, .95, 3.05), (3.78, 2.3, 1.55), 48), "in", dict(G2, flash=1)),
    # ---- dentro del motor
    (T_HALL, "hall", ((9, -30, 17), (0, 0, 8), 44), ((0, -27.5, 6.2), (0, 0, 5.4), 38), "out", dict(mec=(-3.45, -2.4, 0, .42, .8), lift=1.2)),
    (W(6, "uno") - .08, "hall", ((0, -27.5, 6.2), (0, 0, 5.4), 38), ((-1.5, -15.6, 9.2), (-.55, 0, 7.55), 36), "io", dict(mec=(-3.45, -2.4, 0, .42, .8), lift=3.6, dur=1.0)),
    (S(7) - .05, "hall", ((3.4, -15.0, 7.6), (0, 0, 6.6), 36), ((2.2, -13.2, 8.0), (0, 0, 7.15), 36), "s", dict()),
    (S(8) - .05, "hall", ((0, -23, 4.6), (-.3, 0, 6.6), 38), ((-.2, -22.2, 4.8), (-.55, 0, 6.7), 38), "out", dict(mec=(-3.2, -2.4, 0, .42, .8), lift=2.4)),
    (W(8, "bujia") - .15, "hall", ((1.3, -7.6, 9.9), (0, 0, 9.05), 34), ((.45, -5.4, 9.0), (0, 0, 8.55), 34), "s", dict(f=2.2)),
    (T_IGN + .42, "hall", ((.3, -7.5, 8.0), (0, 0, 8.0), 40), ((-.4, -19.0, 6.6), (-.45, 0, 6.9), 38), "out", dict(mec=(-3.2, -2.4, 0, .42, .8), lift=2.4)),
    (S(9) - .04, "hall", ((3.0, -23.0, 2.4), (-.25, 0, 6.0), 40), ((2.2, -25.0, 3.0), (-.1, 0, 5.6), 40), "out", dict(mec=(-3.4, -2.4, 0, .42, .8), lift=1.6, car=1)),
    (S(10) - .05, "hall", ((2.2, -16.4, 9.2), (.25, 0, 7.8), 38), ((7.6, -18.5, 6.4), (2.85, 0, 5.75), 40), "io", dict(cli=(4.35, -2.6, 0, .1, .8))),
    (S(11) - .05, "hall", ((5.4, -20.5, 5.2), (1.05, 0, 5.75), 40), ((4.6, -19.0, 5.0), (1.05, 0, 5.75), 40), "lin", dict(cli=(3.55, -4.6, 0, .12, .92))),
    (S(12) - .05, "hall", ((-6, -24, 7.4), (0, 1, 5.2), 38), ((-19.5, -17.5, 8.2), (-.6, 3.1, 4.75), 38), "io", dict(mec=(-7.4, -1.2, 0, -.62, .8), lift=2.3, skel=1, dur=2.4)),
    # ---- eficiencia
    (S(13) - .06, "garage", ((0, -15.6, 3.6), (0, 0, 3.35), 40), ((0, -14.6, 3.6), (0, 0, 3.4), 40), "s", dict(G2, drops=1)),
    (S(15) - .04, "garage", ((1.0, -8.4, 2.8), (1.2, 0, 3.2), 42), ((1.12, -6.6, 2.9), (1.2, 0, 3.3), 42), "out", dict(cli=(1.22, .1, 0, -.02, 1), f=1.6)),
    # ---- diésel
    (S(16) - .05, "hall", ((-2.0, -20.5, 3.4), (0, 0, 4.7), 38), ((0, -18.6, 3.8), (0, 0, 4.6), 38), "out", dict(mec=(-1.95, -2.2, .04, .26, 1), plug=1)),
    (W(16, "como") - .06, "hall", ((.2, -11.0, 3.6), (0, -2.2, 3.15), 40), ((0, -10.2, 3.6), (0, -2.2, 3.2), 40), "out", dict(mec=(0, -2.2, .04, 0, 1), plug=1, f=2.8)),
    # ---- pregunta
    (S(17) - .05, "garage", ((2.1, -9.6, 3.1), (1.35, 0, 2.9), 40), ((1.55, -8.6, 3.2), (1.3, 0, 3.05), 40), "s", dict(cli=(1.22, .1, 0, .05, 1), f=2.0)),
    # ---- Gasotica
    (S(18) - .06, "station", ((0, -11, 11.4), (0, 5, 11.3), 40), ((0, -21, 4.6), (0, 0, 5.7), 40), "io", dict(mec=(0, -4.2, 0, 0, 1.12), dur=1.5)),
    (T_TRUCK - .12, "station", ((-1.2, -20.5, 2.2), (0, 0, 4.0), 42), ((.0, -22.6, 2.9), (0, 0, 4.6), 42), "out", dict(mec=(0, 4.4, 0, 0, 1.0), trucks=1)),
    (W(19, "isuzu") - .05, "station", ((-13.6, -11.8, 5.2), (-2.6, 1.2, 1.7), 42), ((-9.6, -17.0, 3.9), (-2.1, .6, 2.0), 42), "s", dict(trucks=1, f=4.)),
    (W(19, "muchos") - .12, "station", ((0, -22.0, 3.0), (0, 0, 4.7), 42), ((0, -23.8, 3.6), (0, 0, 5.0), 42), "out", dict(mec=(0, 4.4, 0, 0, 1.0), trucks=1, gifts=1)),
    (S(20) - .05, "station", ((.4, -15.2, 2.7), (0, -4, 3.3), 42), ((0, -13.6, 3.0), (0, -4, 3.4), 42), "out", dict(cli=(0, -4.6, 0, 0, 1), trucks=1, gifts=2, f=4.)),
    (S(21) - .05, "station", ((0, -20.4, 3.9), (0, -4, 4.4), 40), ((0, -19.2, 3.9), (0, -4, 4.4), 40), "s", dict(mec=(-1.3, -4.4, 0, .14, 1), cli=(1.3, -4.2, 0, -.14, 1), trucks=1, gifts=2)),
    (T_LOGO, "logo", ((-1.6, -15.0, -.6), (0, 0, .0), 46), ((0, -17.6, .1), (0, 0, -.35), 46), "out", dict()),
]
SHAKES = [(T_BOOM, .30, 5), (W(3, "que"), .12, 6), (T_IGN, .10, 5), (T_PUNCH, .55, 5), (W(15, "solo"), .12, 6), (W(16, "bujia") + .02, .22, 6), (T_TRUCK + .62, .14, 6), (W(20, "dos"), .10, 6), (T_LOGO + 1.98, .12, 6)]


def shot_i(t):
    k = 0
    while k + 1 < len(SHOTS) and SHOTS[k + 1][0] <= t + 1e-6:
        k += 1
    return k


def camera(t):
    k = shot_i(t); t0, scn, A, B, ez, o = SHOTS[k]; t1 = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR
    u = EZ[ez](clamp((t - t0) / (o.get("dur") or max(t1 - t0, .01))))
    pos, look, fov = [np.array(A[j]) + (np.array(B[j]) - np.array(A[j])) * u for j in (0, 1, 2)]
    d = np.linalg.norm(look - pos); q = d * .004
    pos = pos + q * np.array([math.sin(t * 1.1), 0, math.sin(t * .9 + 1)])
    for ts, amp, dec in SHAKES:
        x = t - ts
        if 0 <= x < 1:
            a = amp * math.exp(-x * dec) * d / 14; v = a * np.array([math.sin(x * 71), 0, math.sin(x * 57 + 1)]); pos = pos + v; look = look + v * .55
    return pos, look, float(fov), scn, o, k


def project(t, p):
    """punto 3D -> pixel en 1080x1920"""
    pos, look, fov, *_ = camera(t); f = look - pos; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
    q = np.asarray(p, float) - pos; z = q @ f; s = 960 / math.tan(math.radians(fov) / 2)
    return 540 + (q @ r) / z * s, 960 - (q @ u) / z * s


# ------------------------------------------------------------------ motor: ángulo del cigüeñal (0 = arriba, empieza admisión)
_w11 = [W(11, "chupa"), W(11, "aprieta"), W(11, "explota"), W(11, "sopla"), WE(11, "sopla") + .12]
TH = [(T_HALL - 1, -720, "lin"), (W(5, "suben") - .10, -520, "lin"), (WE(5, "bajan") + .05, -180, "lin"), (E(5), 0, "s"), (W(6, "baja") - .12, 0, "lin"), (WE(6, "gasolina") + .05, 180, "s"), (W(7, "sube") - .08, 180, "lin"),
      (W(7, "aprieta", 1) + .35, 352, "s"), (T_IGN, 359.6, "lin"), (T_IGN + .05, 361, "lin"), (S(9), 372, "lin"), (T_PUNCH, 374, "lin"), (T_PUNCH + .42, 540, "out"), (W(10, "sube") - .10, 540, "lin"), (WE(10, "escape") - .15, 716, "s"), (_w11[0] - .05, 720, "lin")]
for _k in range(4):
    TH.append((_w11[_k + 1] - .05, 720 + 180 * (_k + 1), "s"))
_c = W(12, "convierte") - .1
TH += [(_c, 1440, "lin"), (_c + .8, 1580, "in"), (SHOTS[16][0] + .2, 1580 + 430 * (SHOTS[16][0] + .2 - _c - .8), "lin")]


def theta(t):
    for (a, x, _), (b, y, e) in zip(TH, TH[1:]):
        if t < b:
            return x + (y - x) * EZ[e](clamp((t - a) / max(b - a, 1e-3)))
    return TH[-1][1]
