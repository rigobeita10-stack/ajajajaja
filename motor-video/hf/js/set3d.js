// Escenarios 3D: taller (piso, pared azul con franja amarilla, panel de herramientas, llantas, estañones)
// y camioneta doble cabina estilizada (ilustrativa, sin logos).
(function () {
  const T = THREE;
  const std = (c, r = 0.6, m = 0, extra = {}) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, extra));

  // aleatorio con semilla: cada worker del render debe dibujar exactamente la misma textura
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

  function canvasTex(w, h, draw, repeat) {
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    draw(c.getContext("2d"), w, h);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4;
    if (repeat) { t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
    return t;
  }

  window.makeGarage = function () {
    const g = new T.Group();
    // piso: baldosas grises con juntas
    const floorTex = canvasTex(512, 512, (x, w, h) => {
      x.fillStyle = "#7d8592"; x.fillRect(0, 0, w, h);
      for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) {
        const v = 118 + ((i + j) % 2) * 10;
        x.fillStyle = `rgb(${v},${v + 6},${v + 16})`; x.fillRect(i * 256 + 4, j * 256 + 4, 248, 248);
      }
      x.globalAlpha = 0.08;
      for (let k = 0; k < 900; k++) { x.fillStyle = k % 2 ? "#000" : "#fff"; x.fillRect(rnd() * w, rnd() * h, 3, 3); }
    }, [10, 10]);
    const floor = new T.Mesh(new T.PlaneGeometry(40, 40), std(0xffffff, 0.35, 0.05, { map: floorTex }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; g.add(floor);
    // pared del fondo
    const wallTex = canvasTex(1024, 512, (x, w, h) => {
      const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, "#0f3d8a"); gr.addColorStop(1, "#0a2c66");
      x.fillStyle = gr; x.fillRect(0, 0, w, h);
      x.fillStyle = "#ffd400"; x.fillRect(0, h * 0.62, w, h * 0.06);
      x.fillStyle = "#e9eef5"; x.fillRect(0, h * 0.68, w, h * 0.32);
      x.fillStyle = "rgba(0,0,0,.12)"; for (let i = 0; i < w; i += 128) x.fillRect(i, h * 0.68, 3, h * 0.32);
    });
    const wall = new T.Mesh(new T.PlaneGeometry(30, 12), std(0xffffff, 0.8, 0, { map: wallTex }));
    wall.position.set(0, 5.4, -6); wall.receiveShadow = true; g.add(wall);
    // panel de herramientas (siluetas)
    const pegTex = canvasTex(1024, 512, (x, w, h) => {
      x.fillStyle = "#c79a5a"; x.fillRect(0, 0, w, h);
      x.fillStyle = "rgba(0,0,0,.22)";
      for (let i = 16; i < w; i += 32) for (let j = 16; j < h; j += 32) { x.beginPath(); x.arc(i, j, 4, 0, 7); x.fill(); }
      x.fillStyle = "#2b2f36"; x.strokeStyle = "#2b2f36"; x.lineCap = "round";
      const wrench = (cx, cy, s, a) => { x.save(); x.translate(cx, cy); x.rotate(a); x.lineWidth = 18 * s; x.beginPath(); x.moveTo(0, -120 * s); x.lineTo(0, 110 * s); x.stroke();
        x.beginPath(); x.arc(0, -140 * s, 38 * s, 0, 7); x.fill(); x.fillStyle = "#c79a5a"; x.fillRect(-12 * s, -190 * s, 24 * s, 50 * s); x.fillStyle = "#2b2f36"; x.restore(); };
      const hammer = (cx, cy, s) => { x.save(); x.translate(cx, cy); x.lineWidth = 20 * s; x.beginPath(); x.moveTo(0, -80 * s); x.lineTo(0, 150 * s); x.stroke(); x.fillRect(-70 * s, -120 * s, 140 * s, 50 * s); x.restore(); };
      const driver = (cx, cy, s, col) => { x.save(); x.translate(cx, cy); x.fillStyle = col; x.fillRect(-18 * s, -130 * s, 36 * s, 110 * s); x.fillStyle = "#9aa3ad"; x.fillRect(-6 * s, -20 * s, 12 * s, 150 * s); x.restore(); };
      wrench(110, 260, 1, 0.2); wrench(210, 250, 0.8, -0.15); hammer(330, 240, 1);
      driver(460, 250, 1, "#d8282b"); driver(530, 250, 1, "#ffd400"); driver(600, 250, 1, "#1559c9");
      wrench(730, 250, 0.9, 0.1); hammer(860, 250, 0.9);
      x.beginPath(); x.lineWidth = 16; x.arc(960, 250, 40, 0, 7); x.stroke();
    });
    const peg = new T.Mesh(new T.BoxGeometry(9, 3.6, 0.12), [std(0x8c6a3c), std(0x8c6a3c), std(0x8c6a3c), std(0x8c6a3c), std(0xffffff, 0.8, 0, { map: pegTex }), std(0x8c6a3c)]);
    peg.position.set(0, 6.2, -5.9); peg.castShadow = true; peg.receiveShadow = true; g.add(peg);
    // llantas apiladas
    const tireM = std(0x1d1f24, 0.85), rimM = std(0xb9c2cc, 0.3, 0.8);
    for (let k = 0; k < 4; k++) {
      const t = new T.Mesh(new T.TorusGeometry(0.62, 0.3, 20, 40), tireM); t.rotation.x = Math.PI / 2; t.position.set(-5.4, 0.3 + k * 0.58, -4.2);
      t.castShadow = t.receiveShadow = true; g.add(t);
    }
    // estañones de aceite azules con franjas amarillas
    for (const [x, z, s] of [[5.2, -4.4, 1], [6.5, -3.6, 0.95], [5.8, -2.6, 1]]) {
      const d = new T.Group(); d.position.set(x, 0, z); d.scale.setScalar(s);
      const body = new T.Mesh(new T.CylinderGeometry(0.62, 0.62, 1.9, 40), std(0x1559c9, 0.45, 0.3)); body.position.y = 0.95; d.add(body);
      for (const y of [0.45, 1.45]) { const b = new T.Mesh(new T.TorusGeometry(0.63, 0.05, 8, 40), std(0xffd400, 0.4)); b.rotation.x = Math.PI / 2; b.position.y = y; d.add(b); }
      const lid = new T.Mesh(new T.CylinderGeometry(0.6, 0.6, 0.04, 40), std(0x1a4fae, 0.4, 0.3)); lid.position.y = 1.91; d.add(lid);
      d.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      g.add(d);
    }
    // carrito de herramientas rojo
    const cart = new T.Group(); cart.position.set(-3.2, 0, -4.8);
    const cb = new T.Mesh(new T.BoxGeometry(1.8, 1.6, 0.9), std(0xd8282b, 0.4, 0.2)); cb.position.y = 0.95; cart.add(cb);
    for (let k = 0; k < 4; k++) { const dr = new T.Mesh(new T.BoxGeometry(1.6, 0.05, 0.05), std(0xd0d6de, 0.3, 0.8)); dr.position.set(0, 0.45 + k * 0.38, 0.46); cart.add(dr); }
    cart.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    g.add(cart);
    // lámparas de techo (paneles que brillan)
    for (const x of [-4, 0, 4]) {
      const l = new T.Mesh(new T.BoxGeometry(2.4, 0.08, 0.5), new T.MeshBasicMaterial({ color: 0xfff8e6 })); l.position.set(x, 10.5, -2); g.add(l);
    }
    return g;
  };

  window.makeLights = function (scene, opts = {}) {
    scene.add(new T.HemisphereLight(0xe3ecff, 0x3a3040, opts.hemi ?? 1.0));
    const key = new T.DirectionalLight(0xfff0dc, opts.key ?? 2.2); key.position.set(4, 9, 7); key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -3, near: 1, far: 40 });
    key.shadow.bias = -0.0008; key.shadow.normalBias = 0.03; key.shadow.radius = 3; scene.add(key);
    const rim = new T.DirectionalLight(0x8fb6ff, opts.rim ?? 1.6); rim.position.set(-6, 5, -7); scene.add(rim);
    const fill = new T.DirectionalLight(0xffffff, opts.fill ?? 0.35); fill.position.set(-6, 3, 8); scene.add(fill);
    return { key, rim };
  };

  // ------------------------------------------------------------ camioneta doble cabina (ilustrativa)
  window.makePickup = function (paint = 0xf4f6f8) {
    const g = new T.Group();
    const W = 1.85, L = 5.3;
    const sh = new T.Shape();
    sh.moveTo(0, 0.5);
    sh.lineTo(0, 1.25); sh.lineTo(1.72, 1.25); sh.lineTo(1.78, 1.9); sh.quadraticCurveTo(1.82, 2.0, 1.98, 2.0);
    sh.lineTo(3.3, 2.0); sh.quadraticCurveTo(3.42, 1.99, 3.5, 1.9); sh.lineTo(4.02, 1.36); sh.lineTo(4.95, 1.27);
    sh.quadraticCurveTo(5.3, 1.24, 5.32, 1.0); sh.lineTo(5.32, 0.62); sh.quadraticCurveTo(5.3, 0.5, 5.15, 0.5);
    sh.lineTo(4.84, 0.5); sh.absarc(4.2, 0.5, 0.64, 0, Math.PI, false);
    sh.lineTo(1.54, 0.5); sh.absarc(0.9, 0.5, 0.64, 0, Math.PI, false);
    sh.lineTo(0, 0.5);
    const geo = new T.ExtrudeGeometry(sh, { depth: W - 0.16, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.08, bevelSegments: 5, curveSegments: 24 });
    geo.translate(-L / 2, 0, -(W - 0.16) / 2);
    const paintM = new T.MeshPhysicalMaterial({ color: paint, roughness: 0.25, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.08 });
    const bodyM = new T.Mesh(geo, paintM); bodyM.castShadow = true; bodyM.receiveShadow = true; g.add(bodyM);
    // ventanas laterales (vidrio oscuro) con poste B
    const glass = new T.MeshPhysicalMaterial({ color: 0x0d1624, roughness: 0.08, metalness: 0.3, clearcoat: 1 });
    const win = new T.Shape();
    win.moveTo(1.92, 1.36); win.lineTo(1.95, 1.86); win.lineTo(3.28, 1.86); win.lineTo(3.84, 1.38); win.lineTo(1.92, 1.36);
    const wg = new T.ExtrudeGeometry(win, { depth: W + 0.02, bevelEnabled: false }); wg.translate(-L / 2, 0, -(W + 0.02) / 2);
    g.add(new T.Mesh(wg, glass));
    const post = new T.Mesh(new T.BoxGeometry(0.1, 0.55, W + 0.05), paintM); post.position.set(2.62 - L / 2, 1.62, 0); g.add(post);
    // parabrisas
    const ws = new T.Mesh(new T.BoxGeometry(0.03, 0.66, W - 0.3), glass);
    ws.position.set(3.835 - L / 2, 1.70, 0); ws.rotation.z = 0.766; g.add(ws);
    // cajón (interior oscuro)
    const bed = new T.Mesh(new T.BoxGeometry(1.6, 0.06, W - 0.35), std(0x22262d, 0.8)); bed.position.set(0.86 - L / 2, 1.36, 0); g.add(bed);
    // frente: parrilla oscura, barra cromada que une los focos, focos delgados, protector inferior
    const chrome = std(0xdfe6ee, 0.15, 1);
    const grille = new T.Mesh(new T.BoxGeometry(0.06, 0.46, 1.34), std(0x0f1114, 0.45, 0.3)); grille.position.set(L / 2 + 0.08, 0.93, 0); g.add(grille);
    for (const y of [0.8, 0.93]) { const sl = new T.Mesh(new T.BoxGeometry(0.07, 0.03, 1.2), std(0x3a3f47, 0.3, 0.8)); sl.position.set(L / 2 + 0.1, y, 0); g.add(sl); }
    const wing = new T.Mesh(new T.BoxGeometry(0.08, 0.08, 1.7), chrome); wing.position.set(L / 2 + 0.11, 1.08, 0); g.add(wing);
    const skid = new T.Mesh(new T.BoxGeometry(0.1, 0.09, 1.0), chrome); skid.position.set(L / 2 + 0.17, 0.5, 0); g.add(skid);
    for (const s of [-1, 1]) {
      const hl = new T.Mesh(new T.BoxGeometry(0.07, 0.13, 0.4), new T.MeshBasicMaterial({ color: 0xf4fbff })); hl.position.set(L / 2 + 0.08, 1.1, 0.74 * s); hl.rotation.x = -0.18 * s; g.add(hl);
      const drl = new T.Mesh(new T.BoxGeometry(0.07, 0.03, 0.36), new T.MeshBasicMaterial({ color: 0x9fd8ff })); drl.position.set(L / 2 + 0.09, 1.02, 0.74 * s); g.add(drl);
      const fog = new T.Mesh(new T.CylinderGeometry(0.06, 0.06, 0.05, 16), new T.MeshBasicMaterial({ color: 0xfff2c0 })); fog.rotation.z = Math.PI / 2; fog.position.set(L / 2 + 0.17, 0.6, 0.66 * s); g.add(fog);
      const tl = new T.Mesh(new T.BoxGeometry(0.06, 0.4, 0.14), new T.MeshBasicMaterial({ color: 0xd81b2a })); tl.position.set(-L / 2 - 0.07, 0.95, 0.82 * s); g.add(tl);
      const mir = new T.Mesh(new T.BoxGeometry(0.16, 0.16, 0.14), paintM); mir.position.set(3.75 - L / 2, 1.42, (W / 2 + 0.1) * s); g.add(mir);
      // moldura lateral oscura
      const cl = new T.Mesh(new T.BoxGeometry(2.0, 0.12, 0.03), std(0x24272d, 0.5)); cl.position.set(2.55 - L / 2, 0.62, (W / 2 - 0.0) * s); g.add(cl);
    }
    const bump = new T.Mesh(new T.BoxGeometry(0.22, 0.26, W - 0.05), std(0x2a2d33, 0.5, 0.3)); bump.position.set(L / 2 + 0.05, 0.58, 0); g.add(bump);
    const step = new T.Mesh(new T.BoxGeometry(2.2, 0.06, 0.22), std(0x2a2d33, 0.5));
    for (const s of [-1, 1]) { const st = step.clone(); st.position.set(2.55 - L / 2, 0.42, (W / 2 + 0.06) * s); g.add(st); }
    // guardabarros negros sobre los arcos
    for (const x of [0.9, 4.2]) for (const s of [-1, 1]) {
      const fl = new T.Mesh(new T.TorusGeometry(0.7, 0.07, 10, 28, Math.PI), std(0x24272d, 0.6)); fl.position.set(x - L / 2, 0.5, (W / 2 - 0.02) * s); g.add(fl);
    }
    // ruedas
    const tireM = std(0x17181b, 0.85), rimM = std(0xc9d2dc, 0.2, 0.9), hubM = std(0x3a3f47, 0.4, 0.6);
    g.userData.wheels = [];
    for (const x of [0.9, 4.2]) for (const s of [-1, 1]) {
      const wh = new T.Group(); wh.position.set(x - L / 2, 0.5, (W / 2 - 0.12) * s);
      const tire = new T.Mesh(new T.CylinderGeometry(0.5, 0.5, 0.34, 40), tireM); tire.rotation.x = Math.PI / 2; wh.add(tire);
      const rim = new T.Mesh(new T.CylinderGeometry(0.32, 0.32, 0.36, 32), rimM); rim.rotation.x = Math.PI / 2; wh.add(rim);
      for (let k = 0; k < 6; k++) { const sp = new T.Mesh(new T.BoxGeometry(0.07, 0.5, 0.05), hubM); sp.rotation.z = k * Math.PI / 6 * 2; sp.position.z = 0.17 * s; wh.add(sp); }
      const hub = new T.Mesh(new T.CylinderGeometry(0.1, 0.1, 0.38, 20), hubM); hub.rotation.x = Math.PI / 2; wh.add(hub);
      wh.traverse(o => { if (o.isMesh) o.castShadow = true; });
      g.add(wh); g.userData.wheels.push(wh);
    }
    // moño rojo de regalo: cintas sobre el techo + lazo
    const rib = std(0xe0142a, 0.35, 0.1, { emissive: 0x2a0005 });
    const r1 = new T.Mesh(new T.BoxGeometry(0.18, 0.05, W + 0.2), rib); r1.position.set(2.65 - L / 2, 2.06, 0); g.add(r1);
    const r2 = new T.Mesh(new T.BoxGeometry(1.4, 0.05, 0.18), rib); r2.position.set(2.65 - L / 2, 2.06, 0); g.add(r2);
    const bow = new T.Group(); bow.position.set(2.65 - L / 2, 2.2, 0); g.add(bow);
    for (const s of [-1, 1]) { const loop = new T.Mesh(new T.TorusGeometry(0.28, 0.08, 12, 28), rib); loop.scale.set(1, 0.7, 1); loop.position.set(0, 0.12, 0.28 * s); loop.rotation.set(0, Math.PI / 2, 0.5 * s); bow.add(loop); }
    const knot = new T.Mesh(new T.SphereGeometry(0.13, 20, 16), rib); knot.position.y = 0.08; bow.add(knot);
    g.traverse(o => { if (o.isMesh) { o.castShadow = true; } });
    return g;
  };
})();
