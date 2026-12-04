// Efecto "breakdown": al bajar, los ingredientes vuelan al escenario, se funden y cada capa real
// del postre cae en su lugar hasta formarlo; al subir, el postre se separa y los ingredientes
// vuelven a su sitio. La línea de tiempo va atada a la posición del scroll (scrub), así que el
// estado depende solo de dónde está la página, no de la dirección ni de la velocidad.
{
  const html = document.documentElement;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canAnimate = Boolean(window.gsap && window.ScrollTrigger) && !reduce;

  html.classList.remove("js-motion");
  html.classList.add(canAnimate ? "motion" : "no-motion");

  if (canAnimate) {
    const { gsap, ScrollTrigger } = window;
    gsap.registerPlugin(ScrollTrigger);
    const isPhone = () => window.innerWidth < 600;

    // Scroll suave (Lenis) sincronizado con ScrollTrigger; si no carga, scroll nativo.
    if (window.Lenis) {
      const lenis = new window.Lenis({ lerp: 0.11 });
      window.lenis = lenis;
      lenis.on("scroll", ScrollTrigger.update);
      gsap.ticker.add((time) => lenis.raf(time * 1000));
      gsap.ticker.lagSmoothing(0);
      for (const a of document.querySelectorAll('a[href^="#"]')) {
        a.addEventListener("click", (e) => {
          const target = document.querySelector(a.getAttribute("href"));
          if (!target) return;
          e.preventDefault();
          lenis.scrollTo(target, { offset: 0, duration: 1.2 });
        });
      }
    }

    // Hero: las letras se quedan atrás y el postre sube un poco al salir.
    const heroScroll = { trigger: ".hero", start: "top top", end: "bottom top", scrub: true };
    gsap.to(".hero-dessert", { yPercent: -10, scale: 1.05, ease: "none", scrollTrigger: heroScroll });
    gsap.to(".mega", { yPercent: 16, opacity: 0.3, ease: "none", scrollTrigger: { ...heroScroll } });

    const FLIGHT = 0.7; // duración del vuelo de cada ingrediente (unidades de la línea de tiempo)
    const STAGGER = 0.18; // separación entre ingredientes del mismo paso
    const norm = (s) => s.replace(/\s+/g, " ").trim().toLowerCase();

    for (const section of document.querySelectorAll("[data-breakdown]")) {
      const stage = section.querySelector(".bd-stage");
      const layers = [...section.querySelectorAll(".bd-layer")];
      const items = [...section.querySelectorAll(".bd-ing")];
      if (!stage || !layers.length) continue;

      const shadow = section.querySelector(".bd-shadow");
      const hint = section.querySelector(".bd-hint");
      const chips = [...section.querySelectorAll(".d-ings li")];
      const stepOf = (el) => Number(el.dataset.step || 1);
      const steps = [...new Set([...layers, ...items].map(stepOf))].sort((a, b) => a - b);

      // Medidas en px del escenario, recalculadas en cada refresh (cambio de tamaño de ventana).
      // El centro de cada ingrediente es su left/top: se centra con xPercent/yPercent -50.
      const W = () => stage.offsetWidth;
      const H = () => stage.offsetHeight;
      const toward = (el, px, py) => ({
        x: () => (W() * px) / 100 - el.offsetLeft,
        y: () => (H() * py) / 100 - el.offsetTop,
      });

      gsap.set(items, {
        xPercent: -50, yPercent: -50, transformOrigin: "50% 50%",
        rotation: (i, el) => Number(el.dataset.r || 0),
      });
      gsap.set(chips, { opacity: 0.42 });
      // Las etiquetas se leen derechas aunque el ingrediente esté girado.
      for (const el of items) {
        const cap = el.querySelector("figcaption");
        if (cap) gsap.set(cap, { rotation: -Number(el.dataset.r || 0), transformOrigin: "50% 0" });
      }

      const tl = gsap.timeline({ paused: true, defaults: { ease: "none" } });
      if (hint) tl.to(hint, { opacity: 0, duration: 0.12 }, 0.02);

      let t = 0.15; // un respiro con los ingredientes a la vista antes de que vuelen
      for (const step of steps) {
        const flying = items.filter((el) => stepOf(el) === step);
        const landing = layers.filter((el) => stepOf(el) === step);
        let done = t;

        flying.forEach((el, k) => {
          const at = t + k * STAGGER;
          const cap = el.querySelector("figcaption");
          if (cap) tl.to(cap, { opacity: 0, duration: 0.14 }, at);
          if (el.dataset.side) {
            // Acompañamiento (p. ej. la mermelada): llega junto al postre y se queda a la vista.
            const [sx, sy, sw, sr] = el.dataset.side.split(/\s+/).map(Number);
            const w = parseFloat(el.style.getPropertyValue("--w")) || sw;
            tl.to(el, { ...toward(el, sx, sy), rotation: sr, scale: sw / w, duration: FLIGHT, ease: "power2.inOut" }, at);
            if (cap) {
              tl.set(cap, { rotation: -sr }, at + FLIGHT - 0.1);
              tl.to(cap, { opacity: 1, duration: 0.16 }, at + FLIGHT - 0.1);
            }
          } else {
            const ty = Number(el.dataset.ty || 55);
            tl.to(el, { ...toward(el, 50, ty), rotation: 0, scale: 0.2, duration: FLIGHT, ease: "power2.in" }, at);
            tl.to(el, { opacity: 0, duration: 0.2, ease: "power1.in" }, at + FLIGHT - 0.2);
          }
          const chip = cap && chips.find((li) => norm(li.textContent) === norm(cap.textContent));
          if (chip) tl.to(chip, { opacity: 1, duration: 0.16 }, at + FLIGHT - 0.12);
          done = Math.max(done, at + FLIGHT);
        });

        if (landing.length) {
          // Un destello cálido donde se funden los ingredientes, y la capa cae en su lugar.
          const ty = Number(flying.find((el) => el.dataset.ty)?.dataset.ty || 55);
          const glow = document.createElement("div");
          glow.className = "bd-glow";
          glow.style.top = `${ty}%`;
          stage.appendChild(glow);
          tl.fromTo(glow, { opacity: 0, scale: 0.35 }, { opacity: 0.95, scale: 1.15, duration: 0.22, ease: "power1.out" }, done - 0.18);
          tl.to(glow, { opacity: 0, scale: 1.45, duration: 0.3, ease: "power1.in" }, done + 0.04);
          landing.forEach((el, k) => {
            tl.fromTo(el,
              { opacity: 0, y: () => -H() * 0.14, scale: 1.04 },
              { opacity: 1, y: 0, scale: 1, duration: 0.45, ease: "power2.out", immediateRender: true },
              done - 0.12 + k * 0.12);
          });
          if (shadow && step === steps[0]) tl.fromTo(shadow, { opacity: 0 }, { opacity: 1, duration: 0.4 }, done - 0.12);
          done += 0.12 * (landing.length - 1) + 0.45;
        }
        t = done + 0.22;
      }
      tl.to({}, { duration: 0.35 }); // el postre queda armado un momento antes de seguir

      ScrollTrigger.create({
        id: `bd-${section.dataset.breakdown}`,
        trigger: section,
        start: "top top",
        end: () => `+=${window.innerHeight * tl.duration() * (isPhone() ? 0.42 : 0.5)}`,
        pin: true,
        scrub: 0.6,
        anticipatePin: 1,
        invalidateOnRefresh: true,
        animation: tl,
      });
    }

    // Las imágenes cambian la altura de las secciones: recalcular cuando terminan de cargar.
    window.addEventListener("load", () => ScrollTrigger.refresh());
  }
}
