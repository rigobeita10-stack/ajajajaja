// Scroll suave (Lenis), un leve movimiento del hero y las hojas y utensilios que asoman detrás de
// cada postre. Las fotos de los postres no se mueven.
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

    // Hojas y utensilios: salen de detrás de cada postre al llegar a él y se vuelven a esconder al
    // seguir bajando (o subiendo). Van atados al scroll, sin fijar la sección.
    const num = (el, name) => Number(el.style.getPropertyValue(name)) || 0;
    for (const stage of document.querySelectorAll(".d-stage")) {
      const props = [...stage.querySelectorAll(".d-prop")];
      if (!props.length) continue;
      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: {
          id: `props-${stage.closest("section")?.id || ""}`,
          trigger: stage.closest("section") || stage,
          start: "top bottom",
          end: "bottom top",
          scrub: 0.8,
          invalidateOnRefresh: true,
        },
      });
      props.forEach((el, i) => {
        const [x, y, r] = [num(el, "--x"), num(el, "--y"), num(el, "--r")];
        const flip = el.hasAttribute("data-flip") ? -1 : 1;
        // Escondido: corrido hacia el centro del postre, más chico y girado hacia adentro.
        const hidden = {
          x: () => ((50 - x) / 100) * stage.offsetWidth * 0.6,
          y: () => ((50 - y) / 100) * stage.offsetHeight * 0.6,
          rotation: r + (x < 50 ? 16 : -16),
          scaleX: flip * 0.7,
          scaleY: 0.7,
          opacity: 0,
        };
        const shown = { x: 0, y: 0, rotation: r, scaleX: flip, scaleY: 1, opacity: 1 };
        gsap.set(el, { xPercent: -50, yPercent: -50, transformOrigin: "50% 50%" });
        tl.fromTo(el, hidden, { ...shown, duration: 0.4, ease: "power2.out", immediateRender: true }, 0.02 + i * 0.04);
        tl.to(el, { ...hidden, duration: 0.34, ease: "power2.in" }, 0.64 + i * 0.02);
      });
    }

    window.addEventListener("load", () => ScrollTrigger.refresh());
  }
}
