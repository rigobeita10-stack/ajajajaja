# La historia de Gasotica: video animado vertical (9:16, 54 s) · versión 2

Resultado: `renders/gasotica-historia.mp4` · portada: `renders/portada.jpg`

## Qué trae la versión 2
- Fotos reales de las estaciones y los servicios (galería pública de grupogasotica.com) con
  zoom lento, entradas de golpe, sacudidas y cortes cada 4–5 s.
- "Antes vs ahora": la estación de los años 70 (una **recreación ilustrada**, porque no hay fotos
  antiguas publicadas) se convierte con una cortina en la foto actual de San Isidro.
- Servicios en polaroids que caen una por palabra (taller, llantas, repuestos, baterías, cajero,
  soda, reciclaje), conteo de 4 a 40 personas y las 3 estaciones con foto.
- Dos noticias verificadas:
  - 88 Stereo, 10/08/2020: Grupo Gasotica apoyó la campaña #LlenosDeEsperanza (lavamanos y
    alcohol en gel en San Isidro).
  - La Nación, 28/10/2025: el MOPT usó Gasotica como punto de cierre del paso por el Cerro de la Muerte.
- Colores de la marca (azul y amarillo), logo oficial al cierre y barra de progreso arriba.
- Música más enérgica (116 BPM) con un "drop" en "la transformó" y unos 50 efectos (golpes,
  obturador de cámara, pops, barridos) colocados por `build_scenes.py` en `build/cues.json`.

## Cómo se hace
| Paso | Archivo | Herramienta |
|---|---|---|
| Guion y fuentes | `script.json` | grupogasotica.com, 88 Stereo, La Nación (ver `sources`) |
| Voz con tiempos por palabra | `build_audio.py` → `data/narration.wav`, `data/timing.json` | edge-tts, voz `es-CR-JuanNeural` |
| Escenas, subtítulos y marcas de efectos | `build_scenes.py` → `hf/index.html`, `build/captions.ass`, `build/cues.json` | HTML/SVG + GSAP (SplitText, ScrambleText) |
| Música y efectos | `build_music.py` → `data/music.wav`, `data/sfx.wav` | sintetizados con numpy (sin derechos de autor) |
| Render y mezcla | `render.sh` | HyperFrames + FFmpeg/libass, audio normalizado a -14 LUFS |

Fotos: `hf/assets/photos/` (reducidas a 1400 px de ancho como máximo).

Reconstruir todo: `bash ../tools/setup_video_tools.sh && ./render.sh`
(sin regenerar la voz: `SKIP_AUDIO=1 ./render.sh`; tarda unos 4 minutos).

Para cambiar el texto, edita `script.json` y vuelve a correr `./render.sh`: las animaciones se
re-sincronizan solas con las palabras nuevas, si las palabras clave siguen en la misma línea.

## Pendiente: material que no está publicado en internet
Las rifas, la participación en la Teletón y las fotos de cómo eran antes las estaciones no
aparecen en ninguna fuente pública accesible; Facebook e Instagram piden iniciar sesión. Con
fotos y datos de la familia se pueden agregar escenas nuevas.

## Antes de publicar, verificar con la familia
- Permiso para usar las fotos y el logo si quien publica no es la empresa.
- Que la cifra de 40 personas en San Isidro siga vigente (la web es de 2018–2019).
- Que las tres estaciones sigan siendo San Isidro, Fonseca Hnos. y Brunca.
- La compra en 2001 por la familia Fonseca Molina y el inicio en los años 70.
- La narración es una voz sintética: TikTok, YouTube e Instagram piden marcar el contenido generado con IA.
