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
      els.map((el) => ({ id: el.id, bd: el.dataset.breakdown, text: el.innerText })));
    assert.equal(sections.length, 4, "debe haber 4 secciones de postre");
    for (const d of DESSERTS) {
      const s = sections.find((x) => x.id === d.slug);
      assert.ok(s, `falta la sección #${d.slug}`);
      assert.equal(s.bd, d.slug, `#${d.slug} sin data-breakdown`);
      assert.ok(norm(s.text).includes(norm(d.name)), `#${d.slug}: falta el nombre`);
      assert.ok(s.text.includes(d.price), `#${d.slug}: falta el precio ${d.price}`);
      for (const ing of d.ingredients) {
        assert.ok(norm(s.text).includes(norm(ing)), `#${d.slug}: falta el ingrediente "${ing}"`);
      }
    }
    for (const d of DESSERTS) {
      const caps = await page.$$eval(`#${d.slug} .bd-ing figcaption`, (els) => els.map((e) => e.textContent));
      for (const ing of d.ingredients) {
        assert.ok(caps.some((c) => norm(c) === norm(ing)), `#${d.slug}: falta la imagen animada de "${ing}"`);
      }
      const layers = await page.$$eval(`#${d.slug} .bd-layer`, (els) => els.length);
      assert.ok(layers >= 2, `#${d.slug}: el postre necesita ≥2 capas (hay ${layers})`);
    }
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

  // Bajar arma el postre con sus ingredientes; subir lo vuelve a separar.
  // El estado depende solo de la posición del scroll, en los cuatro postres.
  async bidirectional(browser) {
    for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
      const { page, context, errors } = await openPage(browser, { viewport });
      await page.waitForFunction(() => window.ScrollTrigger?.getById("bd-tarta-vasca"), null, { timeout: 8000 });
      for (const d of DESSERTS) {
        const go = (p) => page.evaluate(({ slug, p }) => {
          const st = window.ScrollTrigger.getById(`bd-${slug}`);
          const y = st.start + (st.end - st.start) * p;
          if (window.lenis) window.lenis.scrollTo(y, { immediate: true, force: true });
          else window.scrollTo(0, y);
        }, { slug: d.slug, p });
        const state = () => page.evaluate((slug) => {
          const sec = document.getElementById(slug);
          const op = (el) => Number(getComputedStyle(el).opacity);
          const ty = (el) => new DOMMatrix(getComputedStyle(el).transform).m42;
          const layers = [...sec.querySelectorAll(".bd-layer")];
          const flying = [...sec.querySelectorAll(".bd-ing:not([data-side])")];
          return {
            layerOp: layers.map(op),
            layerY: layers.map(ty),
            ingOp: flying.map(op),
            sideOp: [...sec.querySelectorAll(".bd-ing[data-side]")].map(op),
          };
        }, d.slug);
        const tag = `${viewport.width}px ${d.slug}`;
        await go(0); await page.waitForTimeout(1200);
        let s = await state();
        assert.ok(s.layerOp.every((o) => o < 0.05), `${tag}: al inicio el postre no debe estar armado (${s.layerOp})`);
        assert.ok(s.ingOp.length + s.sideOp.length >= d.ingredients.length, `${tag}: faltan ingredientes animados`);
        assert.ok(s.ingOp.every((o) => o > 0.95), `${tag}: al inicio deben verse los ingredientes (${s.ingOp})`);
        await go(1); await page.waitForTimeout(1200);
        s = await state();
        assert.ok(s.layerOp.every((o) => o > 0.95), `${tag}: al final el postre debe estar armado (${s.layerOp})`);
        assert.ok(s.layerY.every((y) => Math.abs(y) < 2), `${tag}: capas fuera de lugar al final (${s.layerY})`);
        assert.ok(s.ingOp.every((o) => o < 0.05), `${tag}: los ingredientes deben fundirse en el postre (${s.ingOp})`);
        assert.ok(s.sideOp.every((o) => o > 0.95), `${tag}: el acompañamiento debe quedar a la vista`);
        await go(0); await page.waitForTimeout(1200);
        s = await state();
        assert.ok(s.layerOp.every((o) => o < 0.05), `${tag}: al subir el postre debe separarse otra vez (${s.layerOp})`);
        assert.ok(s.ingOp.every((o) => o > 0.95), `${tag}: al subir deben volver los ingredientes (${s.ingOp})`);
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
      transforms: [...document.querySelectorAll(".bd-layer")].map((el) => getComputedStyle(el).transform),
      layersVisible: [...document.querySelectorAll(".bd-layer")].every((el) => getComputedStyle(el).opacity === "1"),
      flyingShown: [...document.querySelectorAll(".bd-ing:not([data-side])")].filter((el) => el.offsetParent !== null).length,
      pinned: document.querySelectorAll(".pin-spacer").length,
      listVisible: [...document.querySelectorAll(".d-ings")].every((el) => el.offsetParent !== null),
    }));
    assert.ok(state.noMotion, "falta html.no-motion");
    assert.ok(state.transforms.every((t) => t === "none"), `capas movidas: ${state.transforms.join(", ")}`);
    assert.equal(state.pinned, 0, "no debe fijar secciones sin movimiento");
    assert.ok(state.layersVisible, "sin movimiento los postres deben verse armados");
    assert.equal(state.flyingShown, 0, "sin movimiento no se muestran los ingredientes sueltos");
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
      layersVisible: [...document.querySelectorAll(".bd-layer")].every((el) => getComputedStyle(el).opacity !== "0"),
    }));
    assert.deepEqual(errors, [], `errores de script:\n${errors.join("\n")}`);
    assert.ok(state.noMotion, "sin GSAP debe quedar en modo sin movimiento");
    assert.equal(state.desserts, 4, "deben verse los 4 postres");
    assert.ok(state.layersVisible, "las capas deben verse");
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
