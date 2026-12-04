// Efecto "breakdown": cada postre se separa en sus capas al bajar y se arma al subir.
// La línea de tiempo va atada a la posición del scroll (scrub), así que el estado nunca depende
// de la dirección ni de la velocidad: solo de dónde está la página.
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

    for (const section of document.querySelectorAll("[data-breakdown]")) {
      const stage = section.querySelector(".bd-stage");
      const layers = [...section.querySelectorAll(".bd-layer")];
      if (!stage || !layers.length) continue;

      const labels = [...section.querySelectorAll(".bd-label")];
      const ingredients = [...section.querySelectorAll(".bd-ingredient")];
      const shadow = section.querySelector(".bd-shadow");
      const middle = (layers.length - 1) / 2;
      // Separación vertical de cada capa respecto del centro, proporcional al tamaño del postre.
      const offset = (i) => (i - middle) * stage.offsetHeight * (isPhone() ? 0.13 : 0.16);
      const drift = (i) => (i % 2 ? 1 : -1) * stage.offsetWidth * 0.012;
      const tilt = (i) => (i % 2 ? 1.4 : -1.4) * (i === 0 ? 0.4 : 1);

      gsap.set(labels, { opacity: 0 });

      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: {
          id: `bd-${section.dataset.breakdown}`,
          trigger: section,
          start: "top top",
          end: () => `+=${window.innerHeight * (isPhone() ? 1.1 : 1.4)}`,
          pin: true,
          scrub: 0.6,
          anticipatePin: 1,
          invalidateOnRefresh: true,
        },
      });

      const OPEN = 0.12; // un respiro con el postre entero antes de abrirlo
      tl.to({}, { duration: OPEN });
      layers.forEach((el, i) => {
        tl.to(el, { y: () => offset(i), x: () => drift(i), rotation: tilt(i), duration: 0.5, ease: "power2.inOut" }, OPEN);
      });
      if (shadow) tl.to(shadow, { y: () => offset(layers.length - 1), scaleX: 1.3, opacity: 0.55, duration: 0.5, ease: "power2.inOut" }, OPEN);
      labels.forEach((el, k) => {
        const i = Number(el.dataset.for);
        tl.to(el, { y: () => offset(i), duration: 0.5, ease: "power2.inOut" }, OPEN);
        tl.to(el, { opacity: 1, duration: 0.14 }, 0.48 + k * 0.04);
      });
      ingredients.forEach((el, k) => {
        const d = el.dataset;
        tl.fromTo(el,
          { opacity: 0, scale: 0.35, xPercent: 0, yPercent: 0, rotation: 0 },
          {
            opacity: 1, scale: Number(d.s || 1), rotation: Number(d.r || 0),
            x: () => stage.offsetWidth * Number(d.x) / 100,
            y: () => stage.offsetHeight * Number(d.y) / 100,
            duration: 0.5, ease: "power3.out",
          },
          OPEN + 0.08 + k * 0.04);
      });
      tl.to({}, { duration: 0.25 }); // el postre queda abierto un momento antes de seguir
    }

    // Las imágenes cambian la altura de las secciones: recalcular cuando terminan de cargar.
    window.addEventListener("load", () => ScrollTrigger.refresh());
  }
}
