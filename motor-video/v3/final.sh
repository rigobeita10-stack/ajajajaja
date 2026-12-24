#!/usr/bin/env bash
# Montaje v3: cuadros 3D (render3d.sh) + textos (HyperFrames con transparencia) + subtítulos + voz, música y efectos.
set -euo pipefail
cd "$(dirname "$0")"; PY=/root/videotools/bin/python; mkdir -p renders build
[ -f data/narration.wav ] || MV_ROOT=$PWD /root/tts-venv/bin/python -I ../build_audio.py
$PY build_hud.py
[ "${SKIP_MUSIC:-0}" = 1 ] || MV_ROOT=$PWD $PY ../build_music.py
H=$(cat hud/index.html | sha1sum | cut -c1-10); [ -s build/hud-$H.mov ] || (cd hud && npx -y hyperframes@0.10.15 render . --format mov --fps 24 -o ../build/hud-$H.tmp.mov --quiet && mv ../build/hud-$H.tmp.mov ../build/hud-$H.mov)
N=$($PY -c "import sys; sys.path.insert(0,'bl'); import timeline as T; print(round(T.DUR*T.FPS))")
[ "$(ls build/frames/?????.jpg | wc -l)" = "$N" ] || { echo "faltan cuadros 3D"; exit 1; }
ffmpeg -hide_banner -loglevel error -y -framerate 24 -i build/frames/%05d.jpg -i build/hud-$H.mov -i data/narration.wav -i data/music.wav -i data/sfx.wav -filter_complex "
[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.45:5:5:0,format=gbrp[bg];[bg][1:v]overlay=format=gbrp:eof_action=repeat,format=yuv420p,ass=build/captions.ass[v];
[2:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][sc];[3:a]volume=0.32[mus];[mus][sc]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=400[duck];[4:a]volume=1.3[fx];
[voice][duck][fx]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 21 -preset slow -maxrate 9M -bufsize 18M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -ar 48000 -movflags +faststart renders/motor-gasotica-v3.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate -of compact renders/motor-gasotica-v3.mp4
