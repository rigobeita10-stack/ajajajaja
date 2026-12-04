// Brunette Pastry: enlaces de pedido y galería. El scroll suave y el hero viven en js/scroll.js.
{
  const WA_NUMBER = "50663431965";

  // Cada botón de un postre abre WhatsApp con el pedido ya escrito.
  for (const a of document.querySelectorAll("a.wa[data-item]")) {
    const msg = `Hola Brunette Pastry, quiero pedir: ${a.dataset.item} (${a.dataset.price}).`;
    a.href = `https://wa.me/${WA_NUMBER}?text=${encodeURIComponent(msg)}`;
  }

  // Galería: botones y flechas del teclado mueven una foto a la vez.
  const track = document.querySelector(".g-track");
  if (track) {
    const step = (dir) => {
      const fig = track.querySelector("figure");
      const gap = parseFloat(getComputedStyle(track).columnGap) || 20;
      track.scrollBy({ left: dir * (fig.getBoundingClientRect().width + gap), behavior: "smooth" });
    };
    for (const b of document.querySelectorAll(".g-btn")) {
      b.addEventListener("click", () => step(Number(b.dataset.dir)));
    }
    track.addEventListener("keydown", (e) => {
      if (e.key === "ArrowRight") { e.preventDefault(); step(1); }
      if (e.key === "ArrowLeft") { e.preventDefault(); step(-1); }
    });
  }
}
