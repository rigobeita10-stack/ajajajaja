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
PROP_MAX_BYTES = 250 * 1024
# La porción de tarta vasca mide ~810 px en la foto original: es el máximo que da la fuente.
MIN_WHOLE_WIDTH = 780

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


def load_rgba(path):
    im = Image.open(path)
    return im, np.asarray(im.convert("RGBA"))


def dessert_slugs():
    return list(json.loads((ROOT / "tools" / "desserts.json").read_text()).keys())


def test_logos():
    for name in ("logo-dark.webp", "logo-light.webp"):
        p = IMG / name
        check(p.exists(), f"falta {name}")
        if p.exists():
            check(p.stat().st_size < MAX_BYTES, f"{name} pesa más de 400 KB")


def test_dessert_cutout(slug):
    whole = IMG / slug / "whole.webp"
    check(whole.exists(), f"{slug}: falta whole.webp")
    if not whole.exists():
        return
    wim, wa = load_rgba(whole)
    check(wim.mode == "RGBA", f"{slug}: whole.webp no tiene alfa")
    check(wim.width >= MIN_WHOLE_WIDTH, f"{slug}: whole.webp mide {wim.width}px de ancho (<{MIN_WHOLE_WIDTH})")
    check(whole.stat().st_size < MAX_BYTES, f"{slug}: whole.webp pesa más de 400 KB")
    # El fondo (hojas) debe haberse quitado: las esquinas son transparentes.
    corners = [wa[0, 0, 3], wa[0, -1, 3], wa[-1, 0, 3], wa[-1, -1, 3]]
    check(max(corners) == 0, f"{slug}: las esquinas de whole.webp no son transparentes")


def test_props():
    config = json.loads((ROOT / "tools" / "props.json").read_text())
    names = [k for k in config if not k.startswith("_")]
    check(len(names) >= 8, f"hay {len(names)} objetos de fondo configurados (se esperan ≥8)")
    for name in names:
        p = IMG / "props" / f"{name}.webp"
        check(p.exists(), f"falta props/{name}.webp")
        if not p.exists():
            continue
        im, a = load_rgba(p)
        check(im.mode == "RGBA", f"props/{name}.webp no tiene alfa")
        check(p.stat().st_size < PROP_MAX_BYTES, f"props/{name}.webp pesa más de 250 KB")
        check(max(im.size) <= 1000, f"props/{name}.webp mide más de 1000 px")
        check(min(im.size) >= 100, f"props/{name}.webp es muy pequeña ({im.size})")
        check(a[..., 3].mean() > 20, f"props/{name}.webp casi vacía")
        check((a[..., 3] < 10).mean() > 0.1, f"props/{name}.webp no tiene fondo transparente")


def test_photos():
    for slug in dessert_slugs():
        p = IMG / "photos" / f"{slug}.webp"
        check(p.exists(), f"falta foto de galería {slug}.webp")
        if p.exists():
            check(p.stat().st_size < MAX_BYTES, f"photos/{slug}.webp pesa más de 400 KB")
            im = Image.open(p)
            check(im.height > im.width, f"photos/{slug}.webp no quedó vertical (orientación EXIF)")


if __name__ == "__main__":
    if not (ROOT / "tools" / "desserts.json").exists():
        print("FAIL: falta tools/desserts.json")
        sys.exit(1)
    test_logos()
    for slug in dessert_slugs():
        test_dessert_cutout(slug)
    test_props()
    test_photos()
    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"PASS ({len(dessert_slugs())} postres)")
