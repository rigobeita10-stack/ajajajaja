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

  // Bajar desarma, subir arma: el estado depende solo de la posición del scroll.
  async bidirectional(browser) {
    for (const viewport of [{ width: 1440, height: 900 }, { width: 390, height: 844 }]) {
      const { page, context, errors } = await openPage(browser, { viewport });
      await page.waitForFunction(() => window.ScrollTrigger?.getById("bd-torta-chilena"), null, { timeout: 8000 });
      const go = (p) => page.evaluate((p) => {
        const st = window.ScrollTrigger.getById("bd-torta-chilena");
        const y = st.start + (st.end - st.start) * p;
        if (window.lenis) window.lenis.scrollTo(y, { immediate: true, force: true });
        else window.scrollTo(0, y);
      }, p);
      const topLayerY = () => page.$eval('#torta-chilena .bd-layer[data-i="0"]', (el) => new DOMMatrix(getComputedStyle(el).transform).m42);
      const labelOpacity = () => page.$eval('#torta-chilena .bd-label', (el) => Number(getComputedStyle(el).opacity));
      await go(0); await page.waitForTimeout(1500);
      assert.ok(Math.abs(await topLayerY()) < 2, `${viewport.width}px: armado al inicio (y=${await topLayerY()})`);
      assert.ok(await labelOpacity() < 0.05, `${viewport.width}px: etiquetas ocultas al inicio`);
      await go(0.75); await page.waitForTimeout(1500);
      const apart = await topLayerY();
      assert.ok(apart < -25, `${viewport.width}px: la capa de arriba no se separó (y=${apart})`);
      assert.ok(await labelOpacity() > 0.95, `${viewport.width}px: etiquetas no visibles al desarmarse`);
      await go(0); await page.waitForTimeout(1500);
      assert.ok(Math.abs(await topLayerY()) < 2, `${viewport.width}px: no se volvió a armar al subir (y=${await topLayerY()})`);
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
      pinned: document.querySelectorAll(".pin-spacer").length,
      listVisible: [...document.querySelectorAll(".d-ings")].every((el) => el.offsetParent !== null),
    }));
    assert.ok(state.noMotion, "falta html.no-motion");
    assert.ok(state.transforms.every((t) => t === "none"), `capas movidas: ${state.transforms.join(", ")}`);
    assert.equal(state.pinned, 0, "no debe fijar secciones sin movimiento");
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
