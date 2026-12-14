# "¿Sabías cómo funciona el motor a combustión de un auto?" · video vertical (9:16, 93 s)

Resultado: `renders/motor-gasotica.mp4` · portada: `renders/portada.jpg`

Diálogo estilo TikTok entre un **mecánico** y una **clienta** en 3D (cabeza blanca redonda, ojos grandes,
cejas gruesas, contorno oscuro), con voces naturales y la pregunta como gancho al inicio,
el motor de cuatro tiempos explicado con cuatro palabras (**chupa, aprieta, explota, sopla**) y un
cierre de Gasotica: la mejor atención, la promoción de **dos Isuzu D-Max 2027**, invitación a seguir
@gasotica en Facebook e Instagram y el logo animado.

## Escenas
| # | Tiempo | Qué pasa |
|---|---|---|
| 0 | 0–16 s | Gancho en el taller 3D: la pregunta palabra por palabra, "100 por segundo", "¡¿QUÉ?!" con acercamiento a la clienta, 4 casillas vacías |
| 1 | 16–54 s | Motor en corte animado: pistón, biela, cigüeñal, válvulas, bujía, gotas de mezcla y humo. Cada tiempo llena su casilla. Drop musical en "¡explota!" |
| 2 | 54–64 s | Eficiencia (taller 3D): gota de 100 % que se parte en 30 % movimiento y 70 % calor |
| 3 | 64–71 s | Diésel sin bujía y "Comenta: parte 2" (comentario que se escribe solo) |
| 4 | 71–75 s | La clienta (3D, pensando): "¿Y dónde lo atienden como se merece?" |
| 5 | 75–85 s | "¡En Gasotica!": foto de la estación, la mejor atención, dos camionetas 3D con moño, regalos, confeti y la clienta celebrando. Drop en "Gasotica" |
| 6 | 85–89 s | Síguenos: tarjetas de Facebook e Instagram (@gasotica) con el botón Seguir; el mecánico saluda |
| 7 | 89–93 s | Logo armado pieza por pieza |

## El logo animado
`trace_logo.py` reconstruye el logo en vectores a partir de la imagen: los 3 círculos
(azul, rojo y amarillo) se ajustan con RANSAC y la pistola, las 5 letras de "Grupo", las 8 de
"GASOTICA" y el halo amarillo de la G se vectorizan por separado con potrace
(`data/logo.json`, vista previa en `build/logo-preview.svg`). Con eso cada pieza se anima por su
cuenta: el círculo azul aparece, el rojo y el amarillo entran girando, la pistola entra con
rebote y suelta una gota, las letras saltan una por una, la G cae con un golpe, "Grupo" baja,
brillo diagonal, destellos y @gasotica.

## Personajes 3D
Hechos en código con Three.js (`hf/js/chars3d.js`: mecánico con gorra y bigote, clienta con cabello
y aretes; `hf/js/set3d.js`: taller y camionetas). `hf/js/stage3d.js` es el "director": un solo
renderizador WebGL dibuja cada vista (taller a pantalla completa, retratos circulares, camionetas,
clienta celebrando) y la copia a su `<canvas>`. Todo depende solo del tiempo, sincronizado con
`data/timing.json`: la boca se abre por sílabas de cada palabra, parpadeos, gestos de manos al hablar,
asentir al escuchar, sustos con salto, pose de pensar, saludo, celebración con saltos y movimientos
de cámara. El timeline de GSAP mueve un objeto `stageDriver`, así el render de HyperFrames redibuja
el 3D en cada cuadro (WebGL por software, SwiftShader).

## Cómo se hace
| Paso | Archivo | Herramienta |
|---|---|---|
| Guion y fuentes | `script.json` | ver `sources` |
| Voces naturales con tiempos por palabra | `build_audio.py` → `data/narration.wav`, `data/timing.json` | Chatterbox Multilingual (abierto, MIT) clonando el timbre de `es-CR-JuanNeural` / `es-CR-MariaNeural` (edge-tts), con emoción por línea; Whisper revisa cada línea y da los tiempos. Entorno `/root/tts-venv`, caché por línea en `build/tts_cache` |
| Logo en vectores | `trace_logo.py` → `data/logo.json` | OpenCV + potracer |
| Escenas, subtítulos y marcas de efectos | `build_scenes.py` → `hf/index.html`, `build/captions.ass`, `build/cues.json` | HTML/SVG + GSAP + Three.js |
| Música y efectos | `build_music.py` → `data/music.wav`, `data/sfx.wav` | sintetizados con numpy (sin derechos de autor), 117 BPM con drops en "explota" y "Gasotica" |
| Render y mezcla | `render.sh` | HyperFrames + FFmpeg/libass, audio a -14 LUFS |

Portada: `node cover/cover3d.cjs renders/portada.jpg` (los mismos personajes 3D, sin depender del video).

Reconstruir todo: `./render.sh` (sin regenerar las voces: `SKIP_AUDIO=1 ./render.sh`). Las voces tardan
unos 30–40 minutos en CPU la primera vez; las líneas que no cambian salen de la caché.
Para cambiar el texto, edita `script.json` y vuelve a correr `./render.sh`: las animaciones se
re-sincronizan con las palabras nuevas si las palabras clave siguen en la misma línea.

## Datos técnicos usados
- Ciclo de cuatro tiempos: admisión, compresión, combustión/expansión y escape.
- ~100 combustiones por segundo: 4 cilindros a 3.000 rpm (cada cilindro enciende una vez cada 2 vueltas).
- Compresión típica de un motor de gasolina: 9:1 a 12:1 ("diez veces más chico").
- La combustión supera los 2.000 °C dentro del cilindro.
- Eficiencia térmica típica: 20 % a 35 % ("como un treinta por ciento").

## Antes de publicar
- **Promoción:** confirmar que se rifan dos Isuzu D-Max 2027, que la promoción sigue vigente, quién
  puede participar y cómo; ajustar el texto pequeño "*Imágenes ilustrativas. Aplican condiciones.
  Consulta el reglamento de la promoción en tu estación Gasotica." si tiene otro nombre o reglamento.
- Las camionetas son **modelos 3D genéricos e ilustrativos** (no son fotos ni llevan el logo de Isuzu).
  "Isuzu D-Max" se menciona solo como el premio; para usar la imagen oficial del vehículo, pedirla a
  quien organiza la rifa.
- Los usuarios @gasotica de Facebook e Instagram salen de los enlaces de grupogasotica.com.
- Las voces y los personajes son generados por computadora (voces de IA): TikTok, YouTube e Instagram
  piden marcar el contenido generado con IA.
- "Comenta: parte dos" promete un segundo video (el motor diésel); conviene tenerlo listo.
