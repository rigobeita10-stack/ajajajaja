#!/usr/bin/env bash
# Vista previa de cuadros sueltos (4 procesos de 1 hilo) -> hoja de contacto. Uso: prev.sh DIR "t1,t2 ..." (un grupo por proceso)
cd "$(dirname "$0")"; O=$1; shift; rm -rf "$O"; mkdir -p "$O"; i=0
for g in "$@"; do i=$((i+1)); /root/bl-venv/bin/python render.py --out "$O" --times "$g" --res ${RES:-405} --spp ${SPP:-5} --threads 1 > "$O/$i.log" 2>&1 & done; wait
grep -hE "Error|, line [0-9]+, in" "$O"/*.log | sort | uniq -c | head -20
n=$(ls "$O"/*.jpg 2>/dev/null | wc -l); echo "$n cuadros"; [ "$n" -gt 0 ] && ffmpeg -v error -y -pattern_type glob -i "$O/*.jpg" -vf "scale=${W:-300}:-1,tile=${TILE:-8x4}:padding=4" -frames:v 1 -q:v 2 "$O/sheet.jpeg"
