"""Pruebas de los assets generados por tools/.

Ejecutar: python3 tests/assets.test.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "img"
MAX_BYTES = 400 * 1024

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


def load_rgba(path):
    im = Image.open(path)
    return im, np.asarray(im.convert("RGBA"))


def dessert_slugs():
    layers = json.loads((ROOT / "tools" / "layers.json").read_text())
    return list(layers.keys())


def test_logos():
    for name in ("logo-dark.webp", "logo-light.webp"):
        p = IMG / name
        check(p.exists(), f"falta {name}")
        if p.exists():
            check(p.stat().st_size < MAX_BYTES, f"{name} pesa más de 400 KB")


def test_dessert_layers(slug):
    folder = IMG / slug
    whole = folder / "whole.webp"
    check(whole.exists(), f"{slug}: falta whole.webp")
    if not whole.exists():
        return
    wim, wa = load_rgba(whole)
    check(wim.mode == "RGBA", f"{slug}: whole.webp no tiene alfa")
    check(wim.width >= 900, f"{slug}: whole.webp mide {wim.width}px de ancho (<900)")
    check(whole.stat().st_size < MAX_BYTES, f"{slug}: whole.webp pesa más de 400 KB")
    # El fondo (hojas) debe haberse quitado: las esquinas son transparentes.
    corners = [wa[0, 0, 3], wa[0, -1, 3], wa[-1, 0, 3], wa[-1, -1, 3]]
    check(max(corners) == 0, f"{slug}: las esquinas de whole.webp no son transparentes")

    layers = sorted(folder.glob("layer-*.webp"))
    check(len(layers) >= 2, f"{slug}: hay {len(layers)} capas (se esperan ≥2)")
    total = np.zeros(wa.shape[:2], dtype=np.float64)
    for lp in layers:
        lim, la = load_rgba(lp)
        check(lim.size == wim.size, f"{slug}: {lp.name} tiene otro tamaño que whole.webp")
        check(lim.mode == "RGBA", f"{slug}: {lp.name} no tiene alfa")
        check(lp.stat().st_size < MAX_BYTES, f"{slug}: {lp.name} pesa más de 400 KB")
        check(la[..., 3].max() > 0, f"{slug}: {lp.name} está vacía")
        if lim.size == wim.size:
            total += la[..., 3]
    whole_alpha = wa[..., 3].astype(np.float64).sum()
    if whole_alpha and layers:
        diff = abs(total.sum() - whole_alpha) / whole_alpha
        check(diff <= 0.02, f"{slug}: las capas no suman el postre entero (dif {diff:.1%})")


def test_photos():
    for slug in dessert_slugs():
        p = IMG / "photos" / f"{slug}.webp"
        check(p.exists(), f"falta foto de galería {slug}.webp")
        if p.exists():
            check(p.stat().st_size < MAX_BYTES, f"photos/{slug}.webp pesa más de 400 KB")
            im = Image.open(p)
            check(im.height > im.width, f"photos/{slug}.webp no quedó vertical (orientación EXIF)")


if __name__ == "__main__":
    if not (ROOT / "tools" / "layers.json").exists():
        print("FAIL: falta tools/layers.json")
        sys.exit(1)
    test_logos()
    layers = json.loads((ROOT / "tools" / "layers.json").read_text())
    for slug in dessert_slugs():
        if "keep" in layers[slug]:
            test_dessert_layers(slug)
    test_photos()
    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"PASS ({len(dessert_slugs())} postres)")
