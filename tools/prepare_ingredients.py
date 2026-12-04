"""Recorta las fotos de ingredientes sin fondo para la animación.

Uso: python3 tools/prepare_ingredients.py [nombre ...]
Lee tools/ingredients.json y escribe assets/img/ingredients/<nombre>.webp (RGBA, lado mayor ≤ 640 px).

Opciones por ingrediente (todas las coordenadas son de la foto original salvo que se diga):
  box            [x0, y0, x1, y1] recorte que se le pasa a rembg.
  fade           {"top"|"bottom"|"left"|"right": px} desvanece bordes cortados por el encuadre.
  keep_ellipses  [[cx, cy, rx, ry], ...] solo conserva el interior (p. ej. los huevos, sin el tazón).
  keep_polygons  [[[x, y], ...], ...] igual, con polígonos.
  min_sat        descarta lo gris (platos, vidrio): conserva píxeles con saturación mayor.
  fill_holes     rellena huecos internos de la máscara (nueces).
  open           radio en px de una apertura morfológica que borra restos finos.
  whiten         0..1 lleva amarillos hacia blanco (mantequilla → queso crema).
  tone           {"rgb": [r, g, b], "min_sat": s} recolorea lo saturado (caramelo → leche condensada).
  deblue         quita el tinte azul del fondo que se ve a través del vidrio.
  flip           espeja la imagen horizontalmente.
  compose        [{"box", "at": [x, y], "rot", "scale", "flip"}] arma varias piezas en un lienzo "canvas".
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "ingredients"
MAX_SIDE = 640

_session = None


def rembg_alpha(img: Image.Image) -> np.ndarray:
    """Máscara del objeto principal (0..1) con rembg."""
    global _session
    from rembg import new_session, remove

    if _session is None:
        _session = new_session("isnet-general-use")
    cut = remove(img, session=_session, post_process_mask=True)
    return np.asarray(cut.getchannel("A"), dtype=np.float32) / 255.0


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hsv(rgb: np.ndarray):
    f = rgb.astype(np.float32) / 255.0
    mx, mn = f.max(axis=2), f.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    d = np.maximum(mx - mn, 1e-6)
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return hue, sat, mx


def fade_edges(alpha: np.ndarray, fade: dict) -> np.ndarray:
    h, w = alpha.shape
    ramp = np.ones_like(alpha)
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    if fade.get("top"):
        ramp = ramp * np.clip(ys / fade["top"], 0, 1) ** 1.5
    if fade.get("bottom"):
        ramp = ramp * np.clip((h - 1 - ys) / fade["bottom"], 0, 1) ** 1.5
    if fade.get("left"):
        ramp = ramp * np.clip(xs / fade["left"], 0, 1) ** 1.5
    if fade.get("right"):
        ramp = ramp * np.clip((w - 1 - xs) / fade["right"], 0, 1) ** 1.5
    return alpha * ramp


def ellipses_mask(shape, ellipses, ox, oy) -> np.ndarray:
    h, w = shape
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.zeros(shape, np.float32)
    for cx, cy, rx, ry in ellipses:
        d = ((xs - (cx - ox)) / rx) ** 2 + ((ys - (cy - oy)) / ry) ** 2
        m = np.maximum(m, smoothstep(1.0, 0.97, d))  # borde suave de ~1.5 %
    return m


def polygons_mask(shape, polygons, ox, oy) -> np.ndarray:
    h, w = shape
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for poly in polygons:
        d.polygon([(x - ox, y - oy) for x, y in poly], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255.0


def drop_specks(alpha: np.ndarray, keep_ratio=0.02) -> np.ndarray:
    """Borra islas pequeñas (migas, reflejos) que no son el objeto."""
    lab, n = ndimage.label(alpha > 0.25)
    if n <= 1:
        return alpha
    sizes = ndimage.sum(np.ones_like(alpha), lab, index=np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= sizes.max() * keep_ratio
    grown = ndimage.binary_dilation(keep[lab], iterations=3)
    return alpha * grown


def whiten(rgb: np.ndarray, amount: float) -> np.ndarray:
    f = rgb.astype(np.float32)
    gray = f.mean(axis=2, keepdims=True)
    lifted = np.clip(gray * 1.02 + 18, 0, 255)
    neutral = np.concatenate([lifted, lifted * 0.993, lifted * 0.968], axis=2)
    return np.clip(f * (1 - amount) + neutral * amount, 0, 255).astype(np.uint8)


def tone(rgb: np.ndarray, target, min_sat: float) -> np.ndarray:
    f = rgb.astype(np.float32)
    _, sat, val = hsv(rgb)
    w = smoothstep(min_sat - 0.08, min_sat + 0.08, sat)[..., None]
    lum = (0.30 * f[..., 0] + 0.59 * f[..., 1] + 0.11 * f[..., 2])[..., None] / 255.0
    shade = np.clip(0.35 + lum * 1.25, 0, 1.08)  # el caramelo es oscuro: se aclara conservando el brillo
    toned = np.array(target, np.float32)[None, None, :] * shade
    return np.clip(f * (1 - w) + toned * w, 0, 255).astype(np.uint8)


def deblue(rgb: np.ndarray) -> np.ndarray:
    f = rgb.astype(np.float32)
    hue, sat, _ = hsv(rgb)
    w = (smoothstep(170, 195, hue) * (1 - smoothstep(235, 260, hue)) * smoothstep(0.08, 0.2, sat))[..., None]
    gray = f.mean(axis=2, keepdims=True) * np.array([1.0, 0.995, 0.985], np.float32)
    return np.clip(f * (1 - w) + gray * w, 0, 255).astype(np.uint8)


def cut(src: Image.Image, cfg: dict) -> Image.Image:
    """Un recorte RGBA a resolución de la foto, aún sin ajustar al contenido."""
    x0, y0, x1, y1 = cfg["box"]
    crop = src.crop((x0, y0, x1, y1))
    rgb = np.asarray(crop)
    alpha = rembg_alpha(crop)
    if cfg.get("keep_ellipses"):
        alpha = alpha * ellipses_mask(alpha.shape, cfg["keep_ellipses"], x0, y0)
    if cfg.get("keep_polygons"):
        alpha = alpha * polygons_mask(alpha.shape, cfg["keep_polygons"], x0, y0)
    if cfg.get("min_sat") is not None:
        _, sat, _ = hsv(rgb)
        alpha = alpha * smoothstep(cfg["min_sat"] - 0.04, cfg["min_sat"] + 0.04, sat)
    if cfg.get("open"):
        r = int(cfg["open"])
        a8 = Image.fromarray((alpha * 255).astype(np.uint8))
        opened = a8.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.MaxFilter(2 * r + 1))
        alpha = np.minimum(alpha, np.asarray(opened, np.float32) / 255.0)
    alpha = drop_specks(alpha)
    if cfg.get("fill_holes"):
        filled = ndimage.binary_fill_holes(alpha > 0.5)
        alpha = np.maximum(alpha, ndimage.gaussian_filter(filled.astype(np.float32), 0.8) * filled)
    if cfg.get("fade"):
        alpha = fade_edges(alpha, cfg["fade"])
    if cfg.get("whiten"):
        rgb = whiten(rgb, cfg["whiten"])
    if cfg.get("tone"):
        rgb = tone(rgb, cfg["tone"]["rgb"], cfg["tone"].get("min_sat", 0.3))
    if cfg.get("deblue"):
        rgb = deblue(rgb)
    a8 = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    rgba = Image.fromarray(rgb).convert("RGBA")
    rgba.putalpha(a8)
    if cfg.get("flip"):
        rgba = rgba.transpose(Image.FLIP_LEFT_RIGHT)
    return rgba


def trim(rgba: Image.Image, pad=6) -> Image.Image:
    a = np.asarray(rgba.getchannel("A"))
    ys, xs = np.where(a > 16)
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
           min(xs.max() + pad + 1, a.shape[1]), min(ys.max() + pad + 1, a.shape[0]))
    return rgba.crop(box)


def prepare(name: str, cfg: dict) -> Path:
    src = Image.open(ROOT / cfg["source"]).convert("RGB")
    if cfg.get("compose"):
        canvas = Image.new("RGBA", tuple(cfg["canvas"]), (0, 0, 0, 0))
        for part in cfg["compose"]:
            piece = trim(cut(src, {**cfg, **part, "compose": None}))
            if part.get("scale"):
                piece = piece.resize((round(piece.width * part["scale"]), round(piece.height * part["scale"])), Image.LANCZOS)
            if part.get("rot"):
                piece = piece.rotate(part["rot"], resample=Image.BICUBIC, expand=True)
            x, y = part["at"]
            canvas.alpha_composite(piece, (round(x - piece.width / 2), round(y - piece.height / 2)))
        rgba = canvas
    else:
        rgba = cut(src, cfg)
    rgba = trim(rgba)
    rgba.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.webp"
    rgba.save(out, "WEBP", quality=80, method=6)
    return out


def load_config() -> dict:
    data = json.loads((ROOT / "tools" / "ingredients.json").read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def main(argv):
    config = load_config()
    for name in argv or list(config):
        out = prepare(name, config[name])
        im = Image.open(out)
        print(f"{name}: {im.size[0]}x{im.size[1]} {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
