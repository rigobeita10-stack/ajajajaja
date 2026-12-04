"""Prepara las fotos y logos de Brunette Pastry para la web.

- Logos: versión WebP y un wordmark crema con transparencia.
- Galería: fotos originales orientadas (EXIF) y livianas.
- Recortes: cada postre sin fondo ni mano (rembg + máscara de forma definida en layers.json).

Uso: python3 tools/prepare_photos.py [slug ...]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
CONFIG = json.loads((ROOT / "tools" / "layers.json").read_text())

_session = None


def rembg_alpha(rgb: Image.Image) -> np.ndarray:
    """Alfa 0..1 del primer plano según rembg."""
    global _session
    from rembg import new_session, remove

    if _session is None:
        _session = new_session("isnet-general-use")
    cut = remove(rgb, session=_session, post_process_mask=True)
    return np.asarray(cut.split()[-1], dtype=np.float32) / 255.0


def save_webp(im: Image.Image, path: Path, quality=86):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=quality, method=6)


def prepare_logos():
    dark = Image.open(ROOT / "src-photos" / "logo-dark.jpg").convert("RGB")
    light = Image.open(ROOT / "src-photos" / "logo-light.jpg").convert("RGB")
    save_webp(ImageOps.contain(dark, (900, 900)), OUT / "logo-dark.webp", 84)
    save_webp(ImageOps.contain(light, (1100, 900)), OUT / "logo-light.webp", 84)

    # Wordmark crema con transparencia, tomado del logo oscuro (fondo liso #1E1A17).
    a = np.asarray(dark, dtype=np.float32)
    bg = np.array([30, 26, 23], dtype=np.float32)
    dist = np.sqrt(((a - bg) ** 2).sum(axis=2))
    alpha = np.clip((dist - 100) / (180 - 100), 0, 1)  # descarta los íconos tenues del fondo
    rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    im = im.crop(im.getbbox())
    save_webp(ImageOps.contain(im, (900, 900)), OUT / "logo-wordmark.webp", 90)


def prepare_gallery(slug: str, cfg: dict):
    im = ImageOps.exif_transpose(Image.open(ROOT / cfg["source"])).convert("RGB")
    im = ImageOps.contain(im, (900, 1400))
    save_webp(im, OUT / "photos" / f"{slug}.webp", 78)


def keep_mask(cfg: dict, size, offset) -> np.ndarray:
    """Máscara 0..1 de la zona del postre, en coordenadas del recorte."""
    ox, oy = offset
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for shape in cfg["keep"]:
        if "ellipse" in shape:
            cx, cy, ax, by = shape["ellipse"]
            d.ellipse([cx - ax - ox, cy - by - oy, cx + ax - ox, cy + by - oy], fill=255)
        if "polygon" in shape:
            d.polygon([(x - ox, y - oy) for x, y in shape["polygon"]], fill=255)
    arr = np.asarray(m.filter(ImageFilter.GaussianBlur(1.4)), dtype=np.float32) / 255.0

    if "bottom" in cfg:  # borde inferior curvo (fondo del vaso visto en perspectiva)
        b = cfg["bottom"]
        xs = np.arange(size[0]) + ox
        t = np.clip((xs - b["cx"]) / b["hw"], -1, 1)
        curve = b["y"] + b["sag"] * np.sqrt(1 - t**2) - oy
        ys = np.arange(size[1])[:, None]
        arr = arr * np.clip(curve[None, :] - ys + 0.5, 0, 1)
    return arr


def mirror_fill(rgb: np.ndarray, alpha: np.ndarray, cfg: dict, offset):
    """Tapa zonas con dedos copiando el lado opuesto del vaso (simétrico)."""
    ox, oy = offset
    for mf in cfg.get("mirror_fill", []):
        x0, y0, x1, y1 = mf["box"]
        ys = np.arange(y0, y1)[:, None]
        xs = np.arange(x0, x1)[None, :]
        sx, sy = 2 * mf["axis_x"] - xs, ys + mf["dy"]
        src_rgb = rgb[sy - oy, sx - ox].astype(np.float32)
        src_a = alpha[sy - oy, sx - ox]
        # Borde difuminado hacia el lado interior (x1) y arriba/abajo, para que no se vea el parche.
        f = mf.get("feather", 0)
        w = np.ones((y1 - y0, x1 - x0), np.float32)
        if f:
            w = w * np.clip((x1 - xs) / f, 0, 1) * np.clip((ys - y0) / f, 0, 1) * np.clip((y1 - ys) / f, 0, 1)
        dst = rgb[y0 - oy:y1 - oy, x0 - ox:x1 - ox].astype(np.float32)
        rgb[y0 - oy:y1 - oy, x0 - ox:x1 - ox] = (dst * (1 - w[..., None]) + src_rgb * w[..., None]).astype(np.uint8)
        da = alpha[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
        alpha[y0 - oy:y1 - oy, x0 - ox:x1 - ox] = da * (1 - w) + src_a * w


def fix_skin(rgb: np.ndarray, from_row: int):
    """Lleva al tono galleta los píxeles rosados (dedos vistos a través del vaso).

    Piel: rojo bastante mayor que verde y verde casi igual a azul. Galleta y dulce de leche
    tienen el azul muy por debajo del verde, así que no se tocan.
    """
    part = rgb[max(from_row, 0):].astype(np.float32)
    r, g, b = part[..., 0], part[..., 1], part[..., 2]
    skin = np.clip((r - g - 22) / 18, 0, 1) * np.clip((30 - (g - b)) / 14, 0, 1)
    target_g = r * 0.80
    target_b = r * 0.58
    part[..., 1] = g + (target_g - g) * skin
    part[..., 2] = b + (target_b - b) * skin
    part[..., 0] = r - 10 * skin
    rgb[max(from_row, 0):] = np.clip(part, 0, 255).astype(np.uint8)


def prepare_cutout(slug: str, cfg: dict):
    src = ImageOps.exif_transpose(Image.open(ROOT / cfg["source"])).convert("RGB")
    x0, y0, x1, y1 = cfg["crop"]
    crop = src.crop((x0, y0, x1, y1))
    rgb = np.array(crop)
    alpha = rembg_alpha(crop)
    mirror_fill(rgb, alpha, cfg, (x0, y0))

    if "skin_fix_below" in cfg:
        fix_skin(rgb, cfg["skin_fix_below"] - y0)

    keep = keep_mask(cfg, crop.size, (x0, y0))
    trust_below = cfg.get("trust_mask_below", 10**9) - y0
    rows = np.arange(crop.size[1])[:, None]
    final = np.where(rows < trust_below, np.minimum(alpha, keep), keep)

    rgba = np.dstack([rgb, (final * 255).round()]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    bx0, by0, bx1, by1 = im.getbbox()
    pad = 6
    box = (max(bx0 - pad, 0), max(by0 - pad, 0), min(bx1 + pad, im.width), min(by1 + pad, im.height))
    im = im.crop(box)
    save_webp(im, OUT / slug / "whole.webp", 86)
    meta = {"offset": [x0 + box[0], y0 + box[1]], "size": list(im.size)}
    (OUT / slug / "meta.json").write_text(json.dumps(meta))


def main(slugs):
    prepare_logos()
    for slug in slugs:
        cfg = CONFIG[slug]
        prepare_gallery(slug, cfg)
        if "keep" in cfg:  # sin forma definida todavía: solo foto de galería
            prepare_cutout(slug, cfg)
        print("ok", slug)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CONFIG.keys()))
