# "¿Sabías cómo funciona el motor a combustión de un auto?" · video vertical (9:16, 93 s)

Resultado: `renders/motor-gasotica.mp4` · portada: `renders/portada.jpg`

Diálogo estilo TikTok entre un **mecánico** y una **clienta**, con la pregunta como gancho al inicio,
el motor de cuatro tiempos explicado con cuatro palabras (**chupa, aprieta, explota, sopla**) y un
cierre de Gasotica: la mejor atención, la promoción de la Isuzu D-Max, invitación a seguir
@gasotica en Facebook e Instagram y el logo animado.

## Escenas
| # | Tiempo | Qué pasa |
|---|---|---|
| 0 | 0–16 s | Gancho: la pregunta palabra por palabra, "100 por segundo", "¡¿QUÉ?!", 4 casillas vacías |
| 1 | 16–54 s | Motor en corte animado: pistón, biela, cigüeñal, válvulas, bujía, gotas de mezcla y humo. Cada tiempo llena su casilla. Drop musical en "¡explota!" |
| 2 | 54–64 s | Eficiencia: gota de 100 % que se parte en 30 % movimiento y 70 % calor |
| 3 | 64–71 s | Diésel sin bujía y "Comenta: parte 2" (comentario que se escribe solo) |
| 4 | 71–75 s | "¿Y dónde lo atienden como se merece?" |
| 5 | 75–85 s | "¡En Gasotica!": foto de la estación, la mejor atención, Isuzu D-Max, regalos y confeti. Drop en "Gasotica" |
| 6 | 85–89 s | Síguenos: tarjetas de Facebook e Instagram (@gasotica) con el botón Seguir |
| 7 | 89–93 s | Logo armado pieza por pieza |

## El logo animado
`trace_logo.py` reconstruye el logo en vectores a partir de la imagen: los 3 círculos
(azul, rojo y amarillo) se ajustan con RANSAC y la pistola, las 5 letras de "Grupo", las 8 de
"GASOTICA" y el halo amarillo de la G se vectorizan por separado con potrace
(`data/logo.json`, vista previa en `build/logo-preview.svg`). Con eso cada pieza se anima por su
cuenta: el círculo azul aparece, el rojo y el amarillo entran girando, la pistola entra con
rebote y suelta una gota, las letras saltan una por una, la G cae con un golpe, "Grupo" baja,
brillo diagonal, destellos y @gasotica.

## Cómo se hace
| Paso | Archivo | Herramienta |
|---|---|---|
| Guion y fuentes | `script.json` | ver `sources` |
| Voces con tiempos por palabra | `build_audio.py` → `data/narration.wav`, `data/timing.json` | edge-tts: `es-CR-JuanNeural` (mecánico), `es-CR-MariaNeural` (clienta) |
| Logo en vectores | `trace_logo.py` → `data/logo.json` | OpenCV + potracer |
| Escenas, subtítulos y marcas de efectos | `build_scenes.py` → `hf/index.html`, `build/captions.ass`, `build/cues.json` | HTML/SVG + GSAP |
| Música y efectos | `build_music.py` → `data/music.wav`, `data/sfx.wav` | sintetizados con numpy (sin derechos de autor), 117 BPM con drops en "explota" y "Gasotica" |
| Render y mezcla | `render.sh` | HyperFrames + FFmpeg/libass, audio a -14 LUFS |

Reconstruir todo: `./render.sh` (sin regenerar las voces: `SKIP_AUDIO=1 ./render.sh`; unos 7 minutos).
Para cambiar el texto, edita `script.json` y vuelve a correr `./render.sh`: las animaciones se
re-sincronizan con las palabras nuevas si las palabras clave siguen en la misma línea.

## Datos técnicos usados
- Ciclo de cuatro tiempos: admisión, compresión, combustión/expansión y escape.
- ~100 combustiones por segundo: 4 cilindros a 3.000 rpm (cada cilindro enciende una vez cada 2 vueltas).
- Compresión típica de un motor de gasolina: 9:1 a 12:1 ("diez veces más chico").
- La combustión supera los 2.000 °C dentro del cilindro.
- Eficiencia térmica típica: 20 % a 35 % ("como un treinta por ciento").

## Antes de publicar
- **Promoción:** confirmar que la rifa de la Isuzu D-Max sigue vigente, quién puede participar y
  cómo; ajustar el texto pequeño "*Aplican condiciones. Consulta el reglamento de la promoción en
  tu estación Gasotica." si la promoción tiene otro nombre o reglamento.
- La camioneta está **dibujada** (no es una foto ni el logo de Isuzu). "Isuzu D-Max" se menciona solo
  como el premio; si se quiere usar la imagen oficial del vehículo, pedirla a quien organiza la rifa.
- Los usuarios @gasotica de Facebook e Instagram salen de los enlaces de grupogasotica.com.
- Las voces son sintéticas: TikTok, YouTube e Instagram piden marcar el contenido generado con IA.
- "Comenta: parte dos" promete un segundo video (el motor diésel); conviene tenerlo listo.
