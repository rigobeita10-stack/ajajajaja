# Brunette Pastry web — Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Página de una sola vista larga para Brunette Pastry donde cada postre se desarma en sus ingredientes al bajar y se arma al subir, y todo lleva a pedir por WhatsApp.

**Architecture:** Sitio estático (HTML + CSS + JS, sin compilación). Las imágenes se preparan con scripts de Python en `tools/` (orientación, recorte sin fondo con rembg, corte por capas) y salen como WebP con transparencia en `assets/img/`. Un módulo `js/breakdown.js` arma, por cada sección marcada con `data-breakdown`, una línea de tiempo GSAP ScrollTrigger con `scrub`, así el estado depende solo de la posición del scroll.

**Tech Stack:** HTML/CSS/JS; GSAP 3.12 + ScrollTrigger + Lenis desde jsDelivr; Google Fonts (Playfair Display, Montserrat, Allura); Python 3 + Pillow + rembg para assets; Playwright (preinstalado) para pruebas.

**Spec:** `docs/superpowers/specs/2026-12-04-brunette-web-design.md`

## Global Constraints

- WhatsApp: `https://wa.me/50663431965?text=<mensaje codificado>`; ícono oficial de WhatsApp en cada botón de pedido.
- Instagram: `https://instagram.com/brunette_pastrycr`.
- Precios exactos: Torta chilena ₡2.000 · Pastel de zanahoria ₡2.000 · Flan (quesillo) ₡2.000 · Tarta vasca ₡2.500.
- Ingredientes exactos: los de la tabla del spec, sin agregar otros.
- Paleta: `#1E1A17`, `#F2E9DA`, `#F6DCC4`, `#684C37`, `#D9B98A`.
- Idioma: español de Costa Rica, tono del menú impreso.
- Sin carrito ni pagos.

## Review Focus

1. Celular de 375 px: sin scroll horizontal, secciones fijadas que no tapan el botón de pedido.
2. Saltar con el menú a una sección o hacer scroll muy rápido arriba/abajo: el postre queda en el estado que corresponde a la posición.
3. Si la CDN de GSAP falla: la página se lee completa y los postres se ven armados.
4. `prefers-reduced-motion: reduce`: sin animación, postres armados, ingredientes listados en texto.
5. Conexión lenta: la imagen del hero carga primero; el resto con `loading="lazy"`; ninguna imagen de más de 400 KB.

---

### Task 1: Assets de la Torta chilena

**Files:**
- Create: `tools/prepare_photos.py`, `tools/slice_layers.py`, `tools/layers.json`
- Create (salida): `assets/img/logo-dark.webp`, `assets/img/logo-light.webp`, `assets/img/photos/*.webp`, `assets/img/torta-chilena/{whole,layer-*}.webp`
- Test: `tests/assets.test.py`

**Interfaces:**
- Produces: `tools/layers.json` con, por postre, `{"source": str, "cutout": str, "layers": [{"name": str, "y0": float, "y1": float}]}` (y0/y1 en fracción de la altura del recorte); archivos `assets/img/<slug>/layer-<n>.webp` del mismo tamaño que `whole.webp`, cada uno con alfa solo en su franja.

- [ ] Test: `test_torta_chilena_layers` — existen `whole.webp` y ≥3 `layer-*.webp`, todos RGBA del mismo tamaño, ancho ≥ 900 px, peso < 400 KB; la suma de alfas de las capas ≈ alfa del entero (±2 %).
- [ ] Ejecutar: `python3 tests/assets.test.py` → FAIL (no hay archivos).
- [ ] `prepare_photos.py`: `exif_transpose`, quita fondo con rembg (`isnet-general-use`), recorta la mano con una máscara trapezoidal del vaso, recorta al contenido, guarda WebP.
- [ ] `slice_layers.py <slug>`: lee `layers.json`, corta por franjas con borde elíptico suave (sigue la perspectiva del vaso), guarda capas.
- [ ] Ejecutar test → PASS. Commit.

### Task 2: Página, contenido y estilos

**Files:**
- Create: `index.html`, `css/styles.css`, `js/main.js`, `assets/icons/whatsapp.svg`
- Test: `tests/site.test.mjs` (servidor `python3 -m http.server` + Playwright)

**Interfaces:**
- Produces: secciones `<section class="dessert" id="<slug>" data-breakdown="<slug>">` con hijos `.bd-stage > .bd-layer[data-depth]` y `.bd-ingredient[data-x][data-y][data-r]`, `.bd-label`; `a.wa[data-item="<nombre>"]`.

- [ ] Test `content`: 4 `.dessert`, precios y nombres exactos, cada ingrediente del spec presente en texto; todo `a.wa` apunta a `wa.me/50663431965` con `text` que incluye el postre; no hay errores de consola ni respuestas 404.
- [ ] Test `mobile`: a 375×812, `scrollWidth <= innerWidth`.
- [ ] Ejecutar → FAIL. Implementar estructura del spec (barra, hero CAPA/POR/CAPA, cinta, secciones, cómo pedir, galería, redes, pie, botón flotante). Ejecutar → PASS. Commit.

### Task 3: Motor breakdown

**Files:**
- Create: `js/breakdown.js`
- Modify: `index.html` (scripts CDN), `js/main.js`
- Test: `tests/site.test.mjs`

**Interfaces:**
- Produces: `initBreakdowns(root: Document): void` — por cada `[data-breakdown]` crea un ScrollTrigger `pin: true, scrub: 0.6`; capas se separan en Y según `data-depth`, ingredientes salen a `data-x/data-y` (vw/vh) con rotación `data-r`, escala y sombra; etiquetas aparecen al 60 %.
- Si `window.gsap` no existe o hay reduced-motion: agrega `html.no-motion` y no anima.

- [ ] Test `bidirectional`: al 0 % de la sección, la capa superior tiene `translateY≈0`; al 70 % se separó (>40 px); al volver al 0 %, otra vez ≈0.
- [ ] Test `reduced-motion`: con `reducedMotion: 'reduce'`, ninguna capa tiene transform y los ingredientes son visibles como lista.
- [ ] Test `no-cdn`: bloqueando `cdn.jsdelivr.net`, la página carga sin errores propios y muestra los 4 postres.
- [ ] Ejecutar → FAIL. Implementar. Ejecutar → PASS. Commit.

### Task 4: Prueba de la Torta chilena para la dueña (punto de control)

- [ ] Publicar vista previa privada (artifact) y push a `claude/eloquent-mendel-7qosik`.
- [ ] Mostrar a la dueña; ajustar según comentarios antes de seguir.

### Task 5: Los otros tres postres + ingredientes fotográficos

**Files:**
- Modify: `tools/layers.json`, `index.html`
- Create: `assets/img/{pastel-zanahoria,flan,tarta-vasca}/*`, `assets/img/ingredients/*.webp`
- Test: `tests/assets.test.py` (extender a los 4 postres y a cada ingrediente referenciado en `index.html`)

- [ ] Generar con Canva las fotos de ingredientes que no salen en las fotos reales; quitar fondo con rembg; igualar tono a la foto del postre.
- [ ] Extender tests → FAIL; generar capas y archivos → PASS. Commit.

### Task 6: Pulido final y publicación

- [ ] Todos los tests en verde; capturas en escritorio y celular revisadas.
- [ ] Republicar la vista previa y push.
