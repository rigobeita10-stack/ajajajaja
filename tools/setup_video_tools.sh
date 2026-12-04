#!/usr/bin/env bash
# Instala las herramientas de video probadas en esta sesión (Ubuntu 24.04, cloud).
# FFmpeg con libass ya viene en la imagen. Remotion y HyperFrames se usan con npx/npm por proyecto.
set -euo pipefail
VENV="${VENV:-/root/videotools}"
[ -d "$VENV" ] || uv venv "$VENV" --python 3.12 -q
uv pip install --python "$VENV/bin/python" -q faster-whisper yt-dlp edge-tts moviepy auto-editor pillow piper-tts
# faster-whisper 1.2.x no funciona con PyAV >= 15
uv pip install --python "$VENV/bin/python" -q --only-binary :all: "av>=14,<15"
"$VENV/bin/python" -c "import faster_whisper, yt_dlp, edge_tts, moviepy, piper; print('videotools OK')"
