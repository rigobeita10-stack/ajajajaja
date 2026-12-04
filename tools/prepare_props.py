"""Recorta los objetos que asoman detrás de cada postre (hojas, utensilios, especias).

Uso: python3 tools/prepare_props.py [nombre ...]
Lee tools/props.json y escribe assets/img/props/<nombre>.webp (RGBA, lado mayor ≤ max_side).

Opciones por objeto (coordenadas en píxeles de la foto original):
  source         foto en src-photos/props/.
  box            [x0, y0, x1, y1] recorte de la foto.
  rembg          false para no usar rembg (fondos lisos que se quitan solo por color).
  keys           lista de llaves de color; cada una multiplica el alfa:
                   {"type": "blue_sky", "lo", "hi"}  quita cielo azul pálido y nubes (b - (r+g)/2).
                   {"type": "red", "lo", "hi"}       quita un fondo rojo (r - max(g, b)).
                   {"type": "cool_bg", "lo", "hi"}   quita un fondo gris azulado frente a algo cálido (b - r).
                   {"type": "dark", "lo", "hi", "polygon"?}  quita lo oscuro (luminancia), solo dentro
                                                     del polígono si se da (el fondo entre alambres).
                   {"type": "sat", "min"}            conserva lo saturado (madera, no el plato gris).
                   {"type": "hue", "range": [a, b]}  conserva un rango de tono (madera, no la pintura).
  keep_polygons  [[[x, y], ...], ...] solo conserva el interior.
  despill        "red": quita el reflejo rojo del fondo en los bordes.
  fade           {"top"|"bottom"|"left"|"right": px} desvanece un borde cortado por el encuadre.
  flip           espeja horizontalmente.
  max_side       lado mayor de la salida (por defecto 900).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img" / "props"

_session = None


def rembg_alpha(img: Image.Image) -> np.ndarray:
    global _session
    from rembg import new_session, remove

    if _session is None:
        _session = new_session("isnet-general-use")
    cut = remove(img, session=_session, post_process_mask=True)
    return np.asarray(cut.getchannel("A"), dtype=np.float32) / 255.0


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def hsv(f: np.ndarray):
    """f: RGB en 0..1. Devuelve tono (grados), saturación y valor."""
    mx, mn = f.max(axis=2), f.min(axis=2)
    d = np.maximum(mx - mn, 1e-6)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    hue = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return hue, sat, mx


def polygons_mask(shape, polygons, ox, oy, blur=1.5) -> np.ndarray:
    h, w = shape
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for poly in polygons:
        d.polygon([(x - ox, y - oy) for x, y in poly], fill=255)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255.0


def key_alpha(rgb: np.ndarray, key: dict, ox: int, oy: int) -> np.ndarray:
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    kind = key["type"]
    if kind == "blue_sky":
        return 1 - smoothstep(key["lo"], key["hi"], b - (r + g) / 2)
    if kind == "red":
        return 1 - smoothstep(key["lo"], key["hi"], r - np.maximum(g, b))
    if kind == "cool_bg":
        return 1 - smoothstep(key["lo"], key["hi"], b - r)
    if kind == "dark":
        lum = 0.3 * r + 0.59 * g + 0.11 * b
        a = smoothstep(key["lo"], key["hi"], lum)
        if key.get("polygon"):
            inside = polygons_mask(lum.shape, [key["polygon"]], ox, oy, blur=3)
            a = 1 - inside * (1 - a)
        return a
    hue, sat, _ = hsv(f / 255.0)
    if kind == "sat":
        return smoothstep(key["min"] - 0.05, key["min"] + 0.05, sat)
    if kind == "hue":
        lo, hi = key["range"]
        return smoothstep(lo - 5, lo + 5, hue) * (1 - smoothstep(hi - 5, hi + 5, hue))
    raise ValueError(f"llave desconocida: {kind}")


def fade_edges(alpha: np.ndarray, fade: dict) -> np.ndarray:
    h, w = alpha.shape
    ys = np.arange(h, dtype=np.float32)[:, None]
    xs = np.arange(w, dtype=np.float32)[None, :]
    ramp = np.ones_like(alpha)
    if fade.get("top"):
        ramp = ramp * np.clip(ys / fade["top"], 0, 1) ** 1.5
    if fade.get("bottom"):
        ramp = ramp * np.clip((h - 1 - ys) / fade["bottom"], 0, 1) ** 1.5
    if fade.get("left"):
        ramp = ramp * np.clip(xs / fade["left"], 0, 1) ** 1.5
    if fade.get("right"):
        ramp = ramp * np.clip((w - 1 - xs) / fade["right"], 0, 1) ** 1.5
    return alpha * ramp


def drop_specks(alpha: np.ndarray, keep_ratio=0.01) -> np.ndarray:
    """Borra islas pequeñas (migas, motas del fondo) que no son el objeto."""
    lab, n = ndimage.label(alpha > 0.25)
    if n <= 1:
        return alpha
    sizes = ndimage.sum(np.ones_like(alpha), lab, index=np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes >= sizes.max() * keep_ratio
    return alpha * ndimage.binary_dilation(keep[lab], iterations=3)


def trim(rgba: Image.Image, pad=4) -> Image.Image:
    a = np.asarray(rgba.getchannel("A"))
    ys, xs = np.where(a > 12)
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
           min(xs.max() + pad + 1, a.shape[1]), min(ys.max() + pad + 1, a.shape[0]))
    return rgba.crop(box)


def prepare(name: str, cfg: dict) -> Path:
    src = Image.open(ROOT / cfg["source"]).convert("RGB")
    x0, y0, x1, y1 = cfg.get("box", [0, 0, src.width, src.height])
    crop = src.crop((x0, y0, x1, y1))
    rgb = np.asarray(crop).copy()
    alpha = rembg_alpha(crop) if cfg.get("rembg", True) else np.ones(rgb.shape[:2], np.float32)
    for key in cfg.get("keys", []):
        alpha = alpha * key_alpha(rgb, key, x0, y0)
    if cfg.get("keep_polygons"):
        alpha = alpha * polygons_mask(alpha.shape, cfg["keep_polygons"], x0, y0)
    alpha = drop_specks(alpha)
    if cfg.get("fade"):
        alpha = fade_edges(alpha, cfg["fade"])
    if cfg.get("despill") == "red":
        f = rgb.astype(np.float32)
        cap = np.maximum(f[..., 1], f[..., 2]) + 12
        f[..., 0] = np.minimum(f[..., 0], cap)
        rgb = f.astype(np.uint8)
    a8 = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    rgba = Image.fromarray(rgb).convert("RGBA")
    rgba.putalpha(a8)
    if cfg.get("flip"):
        rgba = rgba.transpose(Image.FLIP_LEFT_RIGHT)
    rgba = trim(rgba)
    side = cfg.get("max_side", 900)
    rgba.thumbnail((side, side), Image.LANCZOS)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.webp"
    rgba.save(out, "WEBP", quality=78, method=6)
    return out


def load_config() -> dict:
    data = json.loads((ROOT / "tools" / "props.json").read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


def main(argv):
    config = load_config()
    for name in argv or list(config):
        out = prepare(name, config[name])
        im = Image.open(out)
        print(f"{name}: {im.size[0]}x{im.size[1]} {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1:])
