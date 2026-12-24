#!/usr/bin/env bash
# Render 3D completo (un proceso con todos los núcleos: ~3,5-4 s por cuadro en 4 núcleos).
# Se puede cortar y retomar: solo hace los cuadros que falten.
cd "$(dirname "$0")/bl"; O=../build/frames; mkdir -p $O
/root/bl-venv/bin/python render.py --out $O > ../build/render.log 2>&1; r=$?
echo "salida $r · $(ls $O/?????.jpg | wc -l) cuadros"; exit $r
