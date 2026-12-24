#!/usr/bin/env bash
# Render 3D completo, 4 procesos de 1 hilo. Se puede cortar y retomar: solo hace los cuadros que falten.
cd "$(dirname "$0")/bl"; O=../build/frames; mkdir -p $O; N=${N:-4}
for i in $(seq 0 $((N-1))); do nice -n 5 /root/bl-venv/bin/python render.py --out $O --part $i/$N --threads 1 > ../build/r$i.log 2>&1 & done; wait
echo "$(ls $O/*.jpg | grep -vc tmp) cuadros"
