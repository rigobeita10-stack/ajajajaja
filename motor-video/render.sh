#!/usr/bin/env bash
# Construye el video completo: voz -> logo en vectores -> escenas/subtítulos/marcas -> música y efectos -> render -> mezcla.
set -euo pipefail
cd "$(dirname "$0")"
PY=/root/videotools/bin/python
TTS_PY=/root/tts-venv/bin/python   # torch + Chatterbox + faster-whisper (voces)
mkdir -p build renders
[ "${SKIP_AUDIO:-0}" = 1 ] || $TTS_PY -I build_audio.py
[ -f data/logo.json ] || $PY trace_logo.py
$PY build_scenes.py
$PY build_music.py
# Render por partes (el 3D por software es lento): cada parte queda guardada y no se repite si el
# HTML/JS no cambió, así un render cortado se puede retomar.
H=$(cat hf/index.html hf/js/*.js | sha1sum | cut -c1-10)
DUR=$(python3 -c "import json; print(json.load(open('data/timing.json'))['duration'])")
mkdir -p build/parts; : > build/parts/list.txt
for a in 0 25 50 75; do
  b=$((a + 25)); [ "$a" = 75 ] && b=$DUR
  part=build/parts/$H-$a.mp4
  [ -s "$part" ] || (cd hf && npx -y hyperframes@0.10.15 render . --start $a --end $b -o ../$part.tmp.mp4 --quiet && mv ../$part.tmp.mp4 ../$part)
  echo "file '$(basename $part)'" >> build/parts/list.txt
done
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i build/parts/list.txt -c copy build/visual.mp4
ffmpeg -hide_banner -loglevel error -y -i build/visual.mp4 -i data/narration.wav -i data/music.wav -i data/sfx.wav -filter_complex "
[1:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][sc];
[2:a]volume=0.32[mus];
[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=400[duck];
[3:a]volume=0.85[fx];
[voice][duck][fx]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11[a];
[0:v]ass=build/captions.ass[v]" -map "[v]" -map "[a]" -c:v libx264 -crf 19 -preset medium -pix_fmt yuv420p \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart renders/motor-gasotica.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height -of compact renders/motor-gasotica.mp4
