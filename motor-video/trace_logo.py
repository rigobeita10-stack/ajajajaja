"""Reconstruye el logo circular de Gasotica en vectores, pieza por pieza, para animarlo.

Entrada: hf/assets/logo-gasotica-circular.png (logo enviado por el cliente).
Salida:  data/logo.json (círculos + trazos SVG por pieza) y build/logo-preview.svg (para revisar).

Piezas: 3 círculos (azul, rojo, amarillo), pistola (silueta oscura, partes grises, cuerpo azul,
brillo blanco), "Grupo" (5 letras) y "GASOTICA" (8 letras + el halo amarillo de la G).
"""
import json
from pathlib import Path
import cv2
import numpy as np
import potrace
from PIL import Image

P = Path(__file__).parent
SRC = P / "hf" / "assets" / "logo-gasotica-circular.png"
OUT = P / "build"; OUT.mkdir(exist_ok=True)
UP = 3  # se trazan las máscaras a 3x para curvas más suaves

im = np.array(Image.open(SRC).convert("RGBA")).astype(np.int32)
H, W = im.shape[:2]
rgb, A = im[..., :3], im[..., 3]
opaque = A > 128

PAL = {"yellow": (248, 248, 0), "blue": (0, 100, 210), "red": (230, 20, 0), "gray": (178, 178, 178),
       "dark": (32, 18, 32), "white": (245, 245, 245)}
names = list(PAL)
d = np.stack([((rgb - np.array(PAL[n])) ** 2).sum(-1) for n in names], -1)
cls = np.where(opaque, np.argmin(d, -1), -1)
M = {n: cls == i for i, n in enumerate(names)}


def real_color(mask):
    px = rgb[mask & (np.abs(rgb - np.median(rgb[mask], 0)).sum(-1) < 40)]
    return "#%02x%02x%02x" % tuple(int(v) for v in np.median(px, 0))


COLORS = {n: real_color(M[n]) for n in names}


# ---------------------------------------------------------------- círculos
def edge_points(a, b):
    """Píxeles de la clase a que tocan la clase b (vecindad 4)."""
    k = np.zeros_like(a)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        k |= np.roll(np.roll(b, dy, 0), dx, 1)
    ys, xs = np.nonzero(a & k)
    return np.stack([xs + .5, ys + .5], 1).astype(float)


def fit_circle(pts):
    x, y = pts[:, 0], pts[:, 1]
    Am = np.stack([x, y, np.ones_like(x)], 1)
    c, *_ = np.linalg.lstsq(Am, x * x + y * y, rcond=None)
    cx, cy = c[0] / 2, c[1] / 2
    return cx, cy, np.sqrt(c[2] + cx * cx + cy * cy)


def ransac_circle(pts, it=600, tol=1.6, seed=3):
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(it):
        s = pts[rng.choice(len(pts), 3, replace=False)]
        try:
            cx, cy, r = fit_circle(s)
        except Exception:
            continue
        inl = np.abs(np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) - r) < tol
        if best is None or inl.sum() > best.sum():
            best = inl
    return fit_circle(pts[best]), best.mean()


circles = {}
(circles["blue"], f1) = ransac_circle(edge_points(opaque, ~opaque))
(circles["red"], f2) = ransac_circle(edge_points(M["red"], M["blue"]))
(circles["yellow"], f3) = ransac_circle(edge_points(M["yellow"], M["red"]))
print("círculos", {k: tuple(round(v, 1) for v in c) for k, c in circles.items()}, "inliers", round(f1, 2), round(f2, 2), round(f3, 2))


# ---------------------------------------------------------------- trazado
def trace(mask, close=0):
    m = mask.astype(np.uint8)
    if close:
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    big = cv2.resize(m.astype(np.float32), (W * UP, H * UP), interpolation=cv2.INTER_LINEAR)
    big = cv2.GaussianBlur(big, (0, 0), UP * 0.45) > 0.5
    plist = potrace.Bitmap(~big).trace(turdsize=6 * UP * UP, alphamax=1.0, opticurve=True, opttolerance=0.25)
    f = lambda p: f"{p.x / UP:.2f},{p.y / UP:.2f}"
    out = []
    for c in plist:
        s = [f"M{f(c.start_point)}"]
        for seg in c.segments:
            if seg.is_corner:
                s.append(f"L{f(seg.c)}L{f(seg.end_point)}")
            else:
                s.append(f"C{f(seg.c1)} {f(seg.c2)} {f(seg.end_point)}")
        out.append("".join(s) + "Z")
    return "".join(out)


def bbox(mask):
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


# componentes azules: anillo, cuerpo de la pistola, letras
n, lab, st, cen = cv2.connectedComponentsWithStats(M["blue"].astype(np.uint8), connectivity=8)
order = np.argsort(-st[1:, cv2.CC_STAT_AREA]) + 1
ring = order[0]
noz_parts = M["gray"] | M["dark"] | M["white"]
nb = bbox(cv2.morphologyEx(noz_parts.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0)
body, grupo, gas = [], [], []
for i in order[1:]:
    x, y, w, h, area = st[i]
    if area < 40:
        continue
    comp = (lab[max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3] == i).astype(np.uint8)
    ring_px = cv2.dilate(comp, np.ones((5, 5), np.uint8)) > comp
    touches_dark = M["dark"][max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3][ring_px].mean()
    if touches_dark > 0.3:  # el cuerpo de la pistola está rodeado por el contorno oscuro; las letras no
        body.append(i)
    elif h > 110:
        gas.append(i)
    else:
        grupo.append(i)
gas.sort(key=lambda i: cen[i][0]); grupo.sort(key=lambda i: cen[i][0])
print("pistola", len(body), "· Grupo", len(grupo), "· GASOTICA", len(gas))

body_mask = np.isin(lab, body)
noz_sil = noz_parts | body_mask
# solo la pistola: los bordes antialias de las letras también caen en "oscuro"/"gris" y dejarían
# líneas finas sobre el amarillo mientras las letras aún no han aparecido
_closed = cv2.morphologyEx(noz_sil.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
_n, _lab, _st, _ = cv2.connectedComponentsWithStats(_closed, connectivity=8)
noz_only = cv2.dilate((_lab == 1 + int(np.argmax(_st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
noz_sil &= noz_only
M["gray"] = M["gray"] & noz_only
white_noz = M["white"] & (np.arange(W)[None, :] >= nb[0]) & (np.arange(H)[:, None] <= nb[3])

# halo amarillo de la G: grosor medido donde el halo pisa el anillo rojo/azul
cxy, cyy, ry = circles["yellow"]
yy, xx = np.mgrid[0:H, 0:W]
outside_y = np.hypot(xx + .5 - cxy, yy + .5 - cyy) > ry + 1.5
G = lab == gas[0]
dist = cv2.distanceTransform((~G).astype(np.uint8), cv2.DIST_L2, 5)
halo_px = M["yellow"] & outside_y & (dist < 25)
thick = float(np.percentile(dist[halo_px], 97)) if halo_px.any() else 5.0
halo = dist <= thick
print(f"halo de la G: {thick:.1f}px")

logo = {
    "size": [W, H], "colors": COLORS,
    "circles": {k: [round(v, 2) for v in c] for k, c in circles.items()},
    "nozzle": {"sil": trace(noz_sil, close=3), "gray": trace(M["gray"]), "body": trace(body_mask),
               "white": trace(white_noz), "bbox": nb},
    "grupo": [{"d": trace(lab == i), "bbox": [int(v) for v in st[i][:4]]} for i in grupo],
    "gas": [{"d": trace(lab == i), "bbox": [int(v) for v in st[i][:4]]} for i in gas],
    "halo": trace(halo),
}
(P / "data" / "logo.json").write_text(json.dumps(logo))

C = COLORS
circ = "".join(f'<circle cx="{c[0]}" cy="{c[1]}" r="{c[2]}" fill="{C[k]}"/>' for k, c in logo["circles"].items())
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">{circ}'
       f'<path d="{logo["nozzle"]["sil"]}" fill="{C["dark"]}" fill-rule="evenodd"/>'
       f'<path d="{logo["nozzle"]["gray"]}" fill="{C["gray"]}" fill-rule="evenodd"/>'
       f'<path d="{logo["nozzle"]["body"]}" fill="{C["blue"]}" fill-rule="evenodd"/>'
       f'<path d="{logo["nozzle"]["white"]}" fill="{C["white"]}" fill-rule="evenodd"/>'
       f'<path d="{logo["halo"]}" fill="{C["yellow"]}" fill-rule="evenodd"/>'
       + "".join(f'<path d="{g["d"]}" fill="{C["blue"]}" fill-rule="evenodd"/>' for g in logo["gas"] + logo["grupo"])
       + "</svg>")
(OUT / "logo-preview.svg").write_text(svg)
print("colores", COLORS)
print("listo:", P / "data" / "logo.json", f"{len(json.dumps(logo)) // 1024} KB")
