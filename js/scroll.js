// Scroll suave (Lenis) y un leve movimiento del hero al bajar. Las fotos de los postres no se animan.
{
  const html = document.documentElement;
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const canAnimate = Boolean(window.gsap && window.ScrollTrigger) && !reduce;

  html.classList.add(canAnimate ? "motion" : "no-motion");

  if (canAnimate) {
    const { gsap, ScrollTrigger } = window;
    gsap.registerPlugin(ScrollTrigger);

    // Scroll suave sincronizado con ScrollTrigger; si Lenis no carga, queda el scroll nativo.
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

    window.addEventListener("load", () => ScrollTrigger.refresh());
  }
}
