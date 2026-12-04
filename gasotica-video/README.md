# La historia de Gasotica: video animado vertical (9:16, 54 s)

Resultado: `renders/gasotica-historia.mp4` · portada: `renders/portada.jpg`

## Cómo se hace
| Paso | Archivo | Herramienta |
|---|---|---|
| Guion y datos | `script.json` | solo datos de grupogasotica.com (ver `sources`) |
| Voz con tiempos por palabra | `build_audio.py` → `data/narration.wav`, `data/timing.json` | edge-tts, voz `es-CR-JuanNeural` |
| Música y efectos | `build_music.py` → `data/music.wav`, `data/sfx.wav` | sintetizados con numpy (sin derechos de autor) |
| Escenas y subtítulos | `build_scenes.py` → `hf/index.html`, `build/captions.ass` | HTML/SVG + GSAP (SplitText, ScrambleText, DrawSVG) |
| Render y mezcla | `render.sh` | HyperFrames + FFmpeg/libass, audio normalizado a -14 LUFS |

Reconstruir todo: `bash ../tools/setup_video_tools.sh && ./render.sh`
(sin regenerar la voz: `SKIP_AUDIO=1 ./render.sh`; tarda unos 4 minutos).

Para cambiar el texto, edita `script.json` y vuelve a correr `./render.sh`: las animaciones se
re-sincronizan solas con las palabras nuevas, si las palabras clave siguen en la misma línea.

## Antes de publicar, verificar con la familia
- Que la cifra de 40 personas en San Isidro siga vigente (la web es de 2018).
- Que las tres estaciones sigan siendo San Isidro, Fonseca Hnos. y Brunca.
- La compra en 2001 por la familia Fonseca Molina y el inicio en los años 70.
- El mapa es ilustrativo, no geográfico.
- La narración es una voz sintética: TikTok, YouTube e Instagram piden marcar el contenido generado con IA.
