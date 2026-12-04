"""Corta el recorte de un postre en sus capas reales.

Cada límite entre capas es una curva "sonrisa" (más baja al centro), como se ven las capas
de un vaso o una porción en perspectiva. Las capas se reparten el alfa del postre entero sin
huecos ni solapes: la suma de todas es exactamente el postre.

Uso: python3 tools/slice_layers.py [slug ...]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
CONFIG = json.loads((ROOT / "tools" / "layers.json").read_text())


def boundary(cfg: dict, to: dict, width: int, offset) -> np.ndarray:
    """Altura (en px de la imagen) del límite inferior de una capa, por columna."""
    ox, oy = offset
    xs = np.arange(width) + ox
    t = np.clip((xs - cfg["layer_cx"]) / cfg["layer_hw"], -1, 1)
    return to["yc"] - to["sag"] * t**2 - oy


def polygon_share(poly, size, offset, grow=0.0) -> np.ndarray:
    """Fracción 0..1 de cada píxel dentro de un polígono (coordenadas de la foto)."""
    from PIL import ImageDraw, ImageFilter

    ox, oy = offset
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).polygon([(x - ox, y - oy) for x, y in poly], fill=255)
    if grow:
        m = m.filter(ImageFilter.MaxFilter(int(grow) * 2 + 1))
    return np.asarray(m.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0


def slice_faces(slug: str, cfg: dict):
    """Porciones (cuñas): cada capa es una cara del postre definida por un polígono.

    La primera cara se dibuja con 2 px de más hacia la siguiente para tapar la costura;
    la última es el resto del postre.
    """
    meta = json.loads((OUT / slug / "meta.json").read_text())
    whole = Image.open(OUT / slug / "whole.webp").convert("RGBA")
    arr = np.asarray(whole).astype(np.float32)
    taken = np.zeros(arr.shape[:2], np.float32)
    for old in (OUT / slug).glob("layer-*.webp"):
        old.unlink()
    faces = cfg["faces"]
    for i, face in enumerate(faces):
        if "polygon" in face:
            share = polygon_share(face["polygon"], whole.size, meta["offset"], grow=2)
            exact = polygon_share(face["polygon"], whole.size, meta["offset"])
            share = np.clip(share - taken, 0, 1)
            taken = np.clip(taken + exact, 0, 1)
        else:
            share = np.clip(1 - taken, 0, 1)
        out = arr.copy()
        out[..., 3] = arr[..., 3] * share
        Image.fromarray(out.round().astype(np.uint8), "RGBA").save(
            OUT / slug / f"layer-{i + 1}.webp", "WEBP", quality=86, method=6
        )
    print("ok", slug, len(faces), "caras")


def slice_dessert(slug: str):
    cfg = CONFIG[slug]
    if "faces" in cfg:
        return slice_faces(slug, cfg)
    meta = json.loads((OUT / slug / "meta.json").read_text())
    whole = Image.open(OUT / slug / "whole.webp").convert("RGBA")
    arr = np.asarray(whole).astype(np.float32)
    h, w = arr.shape[:2]
    ys = np.arange(h, dtype=np.float32)[:, None]

    # above[i] = fracción de cada píxel que queda por encima del límite i (1 arriba, 0 abajo).
    # La capa i ocupa lo que está sobre su límite inferior y bajo el límite de la capa anterior.
    limits = [l["to"] for l in cfg["layers"] if "to" in l]
    above = [np.clip(boundary(cfg, to, w, meta["offset"])[None, :] - ys + 0.5, 0, 1) for to in limits]
    edges = [np.zeros((h, w), np.float32)] + above + [np.ones((h, w), np.float32)]

    for old in (OUT / slug).glob("layer-*.webp"):
        old.unlink()
    # Cada capa se extiende 1,5 px bajo su límite: armadas, el traslape tapa la costura que
    # deja sumar dos bordes semitransparentes; separadas, no se nota.
    grown = [np.zeros((h, w), np.float32)] + [
        np.clip(boundary(cfg, to, w, meta["offset"])[None, :] - ys + 2.0, 0, 1) for to in limits
    ] + [np.ones((h, w), np.float32)]
    for i, layer in enumerate(cfg["layers"]):
        share = np.clip(grown[i + 1] - edges[i], 0, 1)
        out = arr.copy()
        out[..., 3] = arr[..., 3] * share
        Image.fromarray(out.round().astype(np.uint8), "RGBA").save(
            OUT / slug / f"layer-{i + 1}.webp", "WEBP", quality=86, method=6
        )
    print("ok", slug, len(cfg["layers"]), "capas")


if __name__ == "__main__":
    for s in sys.argv[1:] or [k for k, v in CONFIG.items() if "layers" in v or "faces" in v]:
        slice_dessert(s)
