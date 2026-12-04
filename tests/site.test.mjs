// Pruebas de la página en un navegador real (Playwright preinstalado).
// Ejecutar: node tests/site.test.mjs [nombre-de-prueba ...]
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";
import assert from "node:assert/strict";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PORT = 8600 + Math.floor(Math.random() * 300);
const PAGE_URL = `http://127.0.0.1:${PORT}/index.html`;
const WA = "https://wa.me/50663431965";

const DESSERTS = [
  { slug: "torta-chilena", name: "Torta chilena", price: "₡2.000",
    ingredients: ["Merengue italiano", "Dulce de leche", "Galleta de masa quebrada"] },
  { slug: "pastel-zanahoria", name: "Pastel de zanahoria", price: "₡2.000",
    ingredients: ["Frosting de queso crema", "Bizcocho de zanahoria especiado", "Nueces pecanas"] },
  { slug: "flan", name: "Flan (quesillo)", price: "₡2.000",
    ingredients: ["Huevos", "Leche", "Leche condensada", "Caramelo"] },
  { slug: "tarta-vasca", name: "Tarta vasca", price: "₡2.500",
    ingredients: ["Queso crema", "Huevos", "Azúcar", "Crema", "Mermelada artesanal"] },
];

const norm = (s) => s.replace(/\s+/g, " ").trim().toLowerCase();

async function openPage(browser, opts = {}) {
  const context = await browser.newContext({
    viewport: opts.viewport || { width: 1440, height: 900 },
    reducedMotion: opts.reducedMotion || "no-preference",
  });
  const page = await context.newPage();
  const errors = [];
  const bad = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("response", (r) => { if (r.status() >= 400) bad.push(`${r.status()} ${r.url()}`); });
  if (opts.blockCdn) await context.route(/cdn\.jsdelivr\.net/, (route) => route.abort());
  await page.goto(PAGE_URL, { waitUntil: "networkidle" });
  return { page, context, errors, bad };
}

const tests = {
  async content(browser) {
    const { page, context, errors, bad } = await openPage(browser);
    const sections = await page.$$eval("section.dessert", (els) =>
      els.map((el) => ({ id: el.id, text: el.innerText })));
    assert.equal(sections.length, 4, "debe haber 4 secciones de postre");
    for (const d of DESSERTS) {
      const s = sections.find((x) => x.id === d.slug);
      assert.ok(s, `falta la sección #${d.slug}`);
      assert.ok(norm(s.text).includes(norm(d.name)), `#${d.slug}: falta el nombre`);
      assert.ok(s.text.includes(d.price), `#${d.slug}: falta el precio ${d.price}`);
      for (const ing of d.ingredients) {
        assert.ok(norm(s.text).includes(norm(ing)), `#${d.slug}: falta el ingrediente "${ing}"`);
      }
    }
    for (const d of DESSERTS) {
      const imgs = await page.$$eval(`#${d.slug} .d-photo .d-dessert`, (els) => els.map((e) => ({ src: e.getAttribute("src"), alt: e.alt })));
      assert.equal(imgs.length, 1, `#${d.slug}: debe tener una sola foto del postre (hay ${imgs.length})`);
      assert.equal(imgs[0].src, `assets/img/${d.slug}/whole.webp`, `#${d.slug}: foto incorrecta`);
      assert.ok(norm(imgs[0].alt).includes(norm(d.name.split(" (")[0])), `#${d.slug}: el texto alternativo no nombra el postre`);
    }
    // Detrás de cada postre asoman hojas y utensilios propios: ninguno se repite entre postres.
    const sets = {};
    for (const d of DESSERTS) {
      const props = await page.$$eval(`#${d.slug} .d-stage .d-prop`, (els) => els.map((e) => ({
        src: e.getAttribute("src"), alt: e.getAttribute("alt"), hidden: e.getAttribute("aria-hidden"),
      })));
      assert.ok(props.length >= 2, `#${d.slug}: deben asomar al menos 2 objetos detrás (hay ${props.length})`);
      for (const pr of props) {
        assert.equal(pr.alt, "", `#${d.slug}: ${pr.src} es decorativo y debe tener alt vacío`);
        assert.equal(pr.hidden, "true", `#${d.slug}: ${pr.src} debe tener aria-hidden`);
      }
      sets[d.slug] = new Set(props.map((pr) => pr.src));
    }
    for (const a of DESSERTS) for (const b of DESSERTS) {
      if (a.slug >= b.slug) continue;
      const shared = [...sets[a.slug]].filter((src) => sets[b.slug].has(src));
      assert.deepEqual(shared, [], `${a.slug} y ${b.slug} repiten objetos de fondo: ${shared}`);
    }
    const leftovers = await page.$$eval(".bd-ing, .bd-layer, .bd-hint, [data-breakdown]", (els) => els.length);
    assert.equal(leftovers, 0, "no deben quedar ingredientes ni capas del efecto de armar");
    const links = await page.$$eval("a.wa", (els) => els.map((a) => ({
      href: a.href, item: a.dataset.item || "", icon: !!a.querySelector("svg.wa-icon"),
    })));
    assert.ok(links.length >= 6, `hay ${links.length} botones de WhatsApp (se esperan ≥6)`);
    for (const l of links) {
      assert.ok(l.href.startsWith(`${WA}?text=`), `enlace de WhatsApp incorrecto: ${l.href}`);
      assert.ok(l.icon, `botón de WhatsApp sin ícono: ${l.href}`);
      if (l.item) {
        const text = decodeURIComponent(new URL(l.href).searchParams.get("text"));
        assert.ok(text.includes(l.item), `el mensaje no menciona ${l.item}`);
      }
    }
    for (const d of DESSERTS) {
      assert.ok(links.some((l) => l.item === d.name), `no hay botón de pedido para ${d.name}`);
    }
    const ig = await page.$$eval('a[href*="instagram.com/brunette_pastrycr"]', (e) => e.length);
    assert.ok(ig >= 1, "falta el enlace a Instagram");
    assert.deepEqual(bad, [], `respuestas con error:\n${bad.join("\n")}`);
    assert.deepEqual(errors, [], `errores en consola:\n${errors.join("\n")}`);
    await context.close();
  },

  async mobile(browser) {
    const { page, context } = await openPage(browser, { viewport: { width: 375, height: 812 } });
    const { sw, iw } = await page.evaluate(() => ({
      sw: document.documentElement.scrollWidth, iw: window.innerWidth,
    }));
    assert.ok(sw <= iw, `scroll horizontal en celular: ${sw}px > ${iw}px`);
    await context.close();
  },

  // Cada postre se ve entero y quieto: nada se arma, se fija ni se mueve al hacer scroll.
  async static(browser) {
    for (const viewport of [{ width: 1440, height: 900 }, { width: 1185, height: 800 }, { width: 390, height: 844 }]) {
      const { page, context, errors } = await openPage(browser, { viewport });
      await page.waitForFunction(() => /\b(motion|no-motion)\b/.test(document.documentElement.className), null, { timeout: 8000 });
      assert.equal(await page.$$eval(".pin-spacer", (e) => e.length), 0, `${viewport.width}px: no debe fijar secciones`);
      for (const d of DESSERTS) {
        const tag = `${viewport.width}px ${d.slug}`;
        await page.evaluate((slug) => {
          const y = document.getElementById(slug).getBoundingClientRect().top + window.scrollY;
          if (window.lenis) window.lenis.scrollTo(y, { immediate: true, force: true });
          else window.scrollTo(0, y);
        }, d.slug);
        await page.waitForTimeout(700);
        const s = await page.evaluate((slug) => {
          const img = document.querySelector(`#${slug} .d-photo .d-dessert`);
          const r = img.getBoundingClientRect();
          const cs = getComputedStyle(img);
          return { loaded: img.complete && img.naturalWidth > 0, op: cs.opacity, transform: cs.transform,
            w: r.width, left: r.left, right: r.right, iw: window.innerWidth,
            chips: [...document.querySelectorAll(`#${slug} .d-ings li`)].filter((li) => li.offsetParent !== null).length };
        }, d.slug);
        assert.ok(s.loaded, `${tag}: la foto no cargó`);
        assert.equal(s.op, "1", `${tag}: la foto debe verse completa (opacidad ${s.op})`);
        assert.equal(s.transform, "none", `${tag}: la foto no debe moverse (${s.transform})`);
        assert.ok(s.w >= 200, `${tag}: la foto es muy pequeña (${Math.round(s.w)}px)`);
        assert.ok(s.left >= 0 && s.right <= s.iw, `${tag}: la foto se sale de la pantalla`);
        assert.equal(s.chips, d.ingredients.length, `${tag}: deben verse los ingredientes en texto`);
      }
      assert.deepEqual(errors, [], `errores en consola:\n${errors.join("\n")}`);
      await context.close();
    }
  },

  // Los objetos de fondo salen de detrás del postre al llegar a él y se esconden al seguir; al volver, salen otra vez.
  async props(browser) {
    for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
      const { page, context, errors } = await openPage(browser, { viewport });
      await page.waitForFunction(() => window.ScrollTrigger?.getById("props-tarta-vasca"), null, { timeout: 8000 });
      for (const d of DESSERTS) {
        const tag = `${viewport.width}px ${d.slug}`;
        const go = (where) => page.evaluate(({ slug, where }) => {
          const sec = document.getElementById(slug);
          const top = sec.getBoundingClientRect().top + window.scrollY;
          const y = where === "before" ? top - window.innerHeight + 4 : where === "after" ? top + sec.offsetHeight - 4 : top;
          if (window.lenis) window.lenis.scrollTo(y, { immediate: true, force: true });
          else window.scrollTo(0, y);
        }, { slug: d.slug, where });
        const ops = () => page.$$eval(`#${d.slug} .d-prop`, (els) => els.map((e) => Number(getComputedStyle(e).opacity)));
        await go("before"); await page.waitForTimeout(1300);
        let o = await ops();
        assert.ok(o.every((v) => v < 0.05), `${tag}: antes de llegar, los objetos deben estar escondidos (${o})`);
        await go("at"); await page.waitForTimeout(1300);
        o = await ops();
        assert.ok(o.every((v) => v > 0.95), `${tag}: al llegar al postre deben asomar los objetos (${o})`);
        const placed = await page.$$eval(`#${d.slug} .d-prop`, (els) => els.map((e) => {
          const m = new DOMMatrix(getComputedStyle(e).transform);
          return Math.hypot(m.e + e.offsetWidth / 2, m.f + e.offsetHeight / 2);
        }));
        assert.ok(placed.every((v) => v < 3), `${tag}: los objetos no quedaron en su lugar (${placed.map(Math.round)})`);
        await go("after"); await page.waitForTimeout(1300);
        o = await ops();
        assert.ok(o.every((v) => v < 0.05), `${tag}: al pasar el postre, los objetos deben esconderse (${o})`);
        await go("at"); await page.waitForTimeout(1300);
        o = await ops();
        assert.ok(o.every((v) => v > 0.95), `${tag}: al volver deben asomar otra vez (${o})`);
      }
      assert.deepEqual(errors, [], `errores en consola:\n${errors.join("\n")}`);
      await context.close();
    }
  },

  async "reduced-motion"(browser) {
    const { page, context, errors } = await openPage(browser, { reducedMotion: "reduce" });
    await page.waitForTimeout(500);
    const state = await page.evaluate(() => ({
      noMotion: document.documentElement.classList.contains("no-motion"),
      photosVisible: [...document.querySelectorAll(".d-photo .d-dessert")].every((el) => getComputedStyle(el).opacity === "1"),
      pinned: document.querySelectorAll(".pin-spacer").length,
      listVisible: [...document.querySelectorAll(".d-ings")].every((el) => el.offsetParent !== null),
      propsAtRest: [...document.querySelectorAll(".d-prop")].every((el) => getComputedStyle(el).opacity === "1" && getComputedStyle(el).transform !== "none"),
    }));
    assert.ok(state.noMotion, "falta html.no-motion");
    assert.ok(state.propsAtRest, "sin movimiento, los objetos de fondo deben verse quietos en su lugar");
    assert.equal(state.pinned, 0, "no debe fijar secciones sin movimiento");
    assert.ok(state.photosVisible, "deben verse las fotos de los postres");
    assert.ok(state.listVisible, "la lista de ingredientes debe verse");
    assert.deepEqual(errors, [], `errores en consola:\n${errors.join("\n")}`);
    await context.close();
  },

  async "no-cdn"(browser) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await context.route(/cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net/, (route) => route.abort());
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    await page.goto(PAGE_URL, { waitUntil: "networkidle" });
    const state = await page.evaluate(() => ({
      noMotion: document.documentElement.classList.contains("no-motion"),
      desserts: [...document.querySelectorAll("section.dessert")].filter((s) => s.offsetHeight > 200).length,
      photosVisible: [...document.querySelectorAll(".d-photo .d-dessert")].every((el) => getComputedStyle(el).opacity === "1"),
      propsVisible: [...document.querySelectorAll(".d-prop")].every((el) => getComputedStyle(el).opacity === "1"),
    }));
    assert.deepEqual(errors, [], `errores de script:\n${errors.join("\n")}`);
    assert.ok(state.propsVisible, "sin GSAP los objetos de fondo deben verse");
    assert.ok(state.noMotion, "sin GSAP debe quedar en modo sin movimiento");
    assert.equal(state.desserts, 4, "deben verse los 4 postres");
    assert.ok(state.photosVisible, "deben verse las fotos de los postres");
    await context.close();
  },
};

async function main() {
  const only = process.argv.slice(2);
  const server = spawn("python3", ["-m", "http.server", String(PORT), "--bind", "127.0.0.1"], {
    cwd: ROOT, stdio: "ignore",
  });
  await new Promise((r) => setTimeout(r, 700));
  const browser = await chromium.launch();
  let failed = 0;
  try {
    for (const [name, fn] of Object.entries(tests)) {
      if (only.length && !only.includes(name)) continue;
      try {
        await fn(browser);
        console.log(`PASS ${name}`);
      } catch (e) {
        failed++;
        console.log(`FAIL ${name}: ${e.message}`);
      }
    }
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failed ? `${failed} prueba(s) fallaron` : "todas las pruebas pasaron");
  process.exit(failed ? 1 : 0);
}

main();
