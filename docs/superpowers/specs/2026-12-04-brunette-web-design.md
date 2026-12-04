# Brunette Pastry: página web con efecto "breakdown"

Fecha: 2026-12-04 · Estado: aprobado en conversación

## Intención

Brunette Pastry (Costa Rica, @brunette_pastrycr) vende cuatro postres en porción individual.
Quiere una página de una sola pantalla larga que enamore con los postres y lleve a
pedir por WhatsApp. El sello de la página es el efecto **breakdown**: al hacer scroll hacia abajo,
cada postre se desarma en sus ingredientes; al subir, se vuelve a armar. Todo ultra realista.

Referencias de estilo (vistas y capturadas el 2026-12-04):
- **hgtconcepts.com**: fondo oscuro, titulares gigantes en mayúsculas que mezclan palabras
  rellenas, solo contorno y en color de acento; cinta de texto en movimiento; tarjetas de redes con flecha;
  botón con brillo.
- **academiadelvalle.com**: estructura de conversión: hero con dos botones, tarjetas de 3 columnas,
  llamado final a la acción, botón flotante de WhatsApp.

## Objetivos

- Que el visitante vea los 4 postres de cerca, con el efecto breakdown, y pida por WhatsApp.
- Que se vea fotográfico, no ilustrado.
- Funcionar bien en celular (la mayoría del tráfico vendrá de Instagram).

## Fuera de alcance

- Carrito, pagos o sistema de pedidos: el pedido es un chat de WhatsApp con mensaje prellenado.
- Varias páginas, blog, panel de administración.

## Lo que la haría fracasar aunque funcione

- Que los postres dejen de parecerse a los reales (deformados por IA, recortes sucios).
- Que el scroll se sienta trabado o que en celular cargue lento.
- Ingredientes incorrectos.

## Contenido confirmado por la dueña

| Postre | Precio | Ingredientes que aparecen |
|---|---|---|
| Torta chilena | ₡2.000 | merengue italiano, dulce de leche, galleta de masa quebrada |
| Pastel de zanahoria | ₡2.000 | frosting de queso crema, bizcocho de zanahoria especiado, nueces pecanas |
| Flan (quesillo) | ₡2.000 | huevos, leche, leche condensada, caramelo |
| Tarta vasca | ₡2.500 | queso crema, huevos, azúcar, crema, mermelada artesanal |

Descripciones: las del menú impreso.
WhatsApp: 6343 1965 → `https://wa.me/50663431965`, con el logo de WhatsApp en los botones.
Instagram: @brunette_pastrycr.

## Enfoques considerados

1. **Composición fotográfica + animación por scroll (elegido).** Cada postre se recorta de la foto real
   (sin las hojas ni la mano) y se divide en sus capas reales. Los ingredientes que no se ven en la
   foto son fotos realistas generadas con IA en el Canva de la dueña, con el fondo quitado. El scroll
   mueve capas e ingredientes con profundidad, sombra y desenfoque.
   Se eligió porque usa los postres reales, se puede ajustar al detalle y es liviano.
2. **Video generado por IA, avanzado y retrocedido con el scroll.** Descartado: la IA tiende a deformar el
   postre, gasta mucho del límite de IA y no se puede corregir después.
3. **3D por código o ingredientes ilustrados.** Descartados: no se ven como los postres reales.

## Decisiones de diseño

- **Paleta (tomada del logo):** espresso `#1E1A17` de fondo; crema `#F2E9DA`; crema rosado del logo
  `#F6DCC4` para textos sobre oscuro; café `#684C37`; dorado caramelo `#D9B98A` de acento.
- **Tipografía:** serif de alto contraste para titulares (Playfair Display), sans geométrica con mucho
  espaciado para etiquetas (Montserrat), script para acentos ("Menú").
- **Titular estilo HGT:** "CAPA / POR / CAPA" con relleno / contorno / dorado.
- **Estructura:**
  1. Barra: logo · Menú · Cómo pedir · Instagram · botón WhatsApp.
  2. Hero oscuro: titular gigante + Torta chilena entera que se desarma con el primer scroll.
  3. Cinta en movimiento con los nombres de los postres.
  4. Una sección fijada por postre: nombre, descripción, precio, etiquetas de ingredientes que aparecen
     al desarmarse, botón "Pedir por WhatsApp" con mensaje prellenado con ese postre.
  5. Cómo pedir: 3 pasos en tarjetas.
  6. Galería con las fotos originales entre las hojas.
  7. Redes: tarjetas con flecha (WhatsApp, Instagram).
  8. Pie "Hecho con amor" + botón flotante de WhatsApp siempre visible.
- **Animación:** GSAP + ScrollTrigger con `scrub` para que el estado dependa solo de la posición del
  scroll (bajar desarma, subir arma). Lenis para scroll suave. Con `prefers-reduced-motion` se muestran
  los postres armados, sin animación.
- **Tecnología:** HTML, CSS y JS estáticos, sin paso de compilación; librerías desde CDN. Imágenes
  en WebP con transparencia.

## Lo que queda a criterio de quien construye

- El corte exacto de las capas en cada foto y las trayectorias de los ingredientes.
- Textos de apoyo cortos (pasos para pedir, frases de sección), en el tono del menú.
- Cuántos ingredientes extra decorativos acompañan cada postre, siempre de la lista confirmada.

## Primer entregable

Una prueba de la Torta chilena con el efecto completo, para validar la sensación antes de hacer el resto.

## Revisión 2026-12-04 (después de ver la prueba)

La dueña vio la prueba (capas que se separan con etiquetas) y dijo que no era lo que quería:
"Usa imágenes animadas que se incorporen y creen el postre final". Nuevo comportamiento:

- **Al bajar:** fotos realistas de los ingredientes entran desde los lados, giran y caen hacia el
  centro; al llegar se "funden" en su capa, y las capas reales del postre se apilan de abajo hacia
  arriba hasta formar el postre terminado. Al final aparecen nombre, precio y botón de pedido.
- **Al subir:** el mismo camino al revés: el postre se separa y los ingredientes vuelven a salir.
- Los ingredientes son fotos generadas en el Canva de la dueña, recortadas sin fondo; las capas
  del postre siguen siendo sus fotos reales.
- Las etiquetas con líneas doradas se mantienen, pero acompañan a cada ingrediente en vuelo.

### Cómo quedó (2026-12-04)

- Cada escena empieza con el escenario vacío y los ingredientes alrededor, con su etiqueta dorada.
  Al bajar vuelan por pasos: se encogen y se funden con un destello, y la capa real del postre cae
  en su lugar (de abajo hacia arriba). Al final el postre queda armado; los chips de ingredientes
  del texto se encienden a medida que cada uno entra.
- Pasos: torta chilena (galleta → base; dulce de leche → capa de dulce; merengue → tope);
  pastel de zanahoria (bizcocho, zanahoria y canela → base; frosting → capa media; pecanas → tope);
  flan (huevos, leche, leche condensada → flan; caramelo → superficie); tarta vasca (queso crema,
  huevos, crema → tarta; azúcar → superficie tostada; la mermelada llega al lado y se queda).
- Se acabaron los créditos de IA de Canva después de cinco imágenes. Huevos, leche, crema y
  mermelada son fotos de dominio público (CC0); la leche condensada es el frasco de dulce de leche
  recoloreado y el queso crema es el bloque de mantequilla blanqueado. Fuentes en
  `src-photos/ingredients/FUENTES.md`. Si la dueña quiere, se cambian por fotos propias sin tocar el código.

### Cambio: solo fotos (2026-12-04)

- A la dueña no le gustó el efecto de armar y desarmar. Cada sección muestra ahora solo la foto
  recortada del postre entero (`assets/img/<postre>/whole.webp`), quieta, en un halo cálido con su
  sombra. No se fijan secciones al hacer scroll. Quedan el scroll suave (Lenis) y el leve movimiento
  del hero (`js/scroll.js`).
- Se borraron las imágenes de ingredientes, las capas cortadas, sus fuentes y las herramientas
  `prepare_ingredients.py` y `slice_layers.py`. La configuración de los recortes pasó a
  `tools/desserts.json`. Todo sigue en el historial de git (commit 7166be5) si se quiere recuperar.

### Objetos de fondo (2026-12-04)

- Detrás de cada postre asoman hojas y utensilios reales recortados, distintos para cada uno:
  torta chilena (palmera dorada, espátulas de madera), pastel de zanahoria (zanahorias, canela),
  flan (helecho, cuchara de madera), tarta vasca (monstera verde y monstera seca).
- Salen de detrás del postre al llegar a cada sección y se vuelven a esconder al seguir; van
  atados al scroll sin fijar la sección. Con movimiento reducido o sin GSAP se ven quietos.
- Fotos CC0 de StockSnap, WordPress Photo Directory y Flickr (créditos en
  `src-photos/props/FUENTES.md`), recortadas con `tools/prepare_props.py` según `tools/props.json`.
  La posición de cada objeto va en el HTML: `--x`/`--y` (centro en % del postre), `--w`, `--r`.
