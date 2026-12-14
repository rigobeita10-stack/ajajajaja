// Personajes 3D estilo "stickman": cabeza blanca redonda, ojos grandes, cejas gruesas, contorno oscuro.
(function () {
  const T = THREE;
  const OUT = new T.MeshBasicMaterial({ color: 0x15171c, side: T.BackSide });
  const std = (c, r = 0.55, m = 0.0, extra = {}) => new T.MeshStandardMaterial(Object.assign({ color: c, roughness: r, metalness: m }, extra));
  const SKINMAT = () => std(0xffffff, 0.42, 0, { emissive: 0x2e2e33 });

  function shell(geo, w) {
    const og = geo.clone();
    const pos = og.attributes.position, nor = og.attributes.normal;
    for (let i = 0; i < pos.count; i++) pos.setXYZ(i, pos.getX(i) + nor.getX(i) * w, pos.getY(i) + nor.getY(i) * w, pos.getZ(i) + nor.getZ(i) * w);
    return og;
  }
  // malla con contorno de grosor constante (casco invertido)
  function ol(geo, mat, w = 0.03, parent) {
    const g = new T.Group();
    const m = new T.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true; g.add(m);
    if (w > 0) g.add(new T.Mesh(shell(geo, w), OUT));
    if (parent) parent.add(g);
    g.userData.mesh = m;
    return g;
  }
  const sphere = (r, ws = 48, hs = 32) => new T.SphereGeometry(r, ws, hs);
  const capsule = (r, l) => new T.CapsuleGeometry(r, l, 12, 32);
  const lathe = (pts, n = 48) => new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), n);

  function face(head, o) {
    const P = { eyes: [], brows: [] };
    for (const s of [-1, 1]) {
      const eye = new T.Group(); eye.position.set(0.34 * s, 0.1, 0.84); eye.rotation.set(-0.08, 0.36 * s, 0); head.add(eye);
      const white = ol(sphere(0.25), new T.MeshBasicMaterial({ color: 0xf7f7f7 }), 0.03, eye); white.scale.set(0.82, 1.08, 0.42);
      const pup = new T.Group(); pup.position.set(0, -0.02, 0.085); eye.add(pup);
      const iris = new T.Mesh(sphere(0.135), std(o.iris || 0x16110d, 0.25)); iris.scale.set(1, 1.1, 0.5); pup.add(iris);
      const hl = new T.Mesh(sphere(0.045), new T.MeshBasicMaterial({ color: 0xffffff })); hl.position.set(0.045, 0.058, 0.065); pup.add(hl);
      const hl2 = new T.Mesh(sphere(0.02), new T.MeshBasicMaterial({ color: 0xffffff })); hl2.position.set(-0.045, -0.05, 0.065); pup.add(hl2);
      // párpado para parpadear: una cáscara del color de la piel que cubre el ojo desde arriba
      const lid = new T.Mesh(new T.SphereGeometry(0.262, 40, 20, 0, Math.PI * 2, 0, Math.PI), SKINMAT());
      lid.scale.set(0.86, 1.12, 0.47); lid.visible = false; eye.add(lid);
      if (o.lashes) {
        const c = new T.EllipseCurve(0, 0, 0.215, 0.27, Math.PI * 0.1, Math.PI * 0.9, false);
        const pts = c.getPoints(24).map(p => new T.Vector3(p.x, p.y, 0.1));
        const line = new T.Mesh(new T.TubeGeometry(new T.CatmullRomCurve3(pts), 32, 0.026, 8), std(0x111111, 0.5)); eye.add(line);
        const flick = new T.Mesh(capsule(0.024, 0.09), std(0x111111, 0.5));
        flick.position.set(0.21 * s, 0.13, 0.1); flick.rotation.z = -0.9 * s; eye.add(flick);
      }
      P.eyes.push({ eye, pup, lid });
    }
    for (const s of [-1, 1]) {
      const bw = o.browW || 0.052;
      const curve = new T.QuadraticBezierCurve3(new T.Vector3(-0.17, -0.02, 0), new T.Vector3(0, 0.06, 0), new T.Vector3(0.17, -0.01, 0));
      const b = new T.Group(); b.position.set(0.34 * s, 0.45, 0.85); b.rotation.set(0, 0.36 * s, (o.browTilt || 0.12) * -s);
      b.add(new T.Mesh(new T.TubeGeometry(curve, 24, bw, 12, false), std(0x141414, 0.5)));
      for (const [ex, ey] of [[-0.17, -0.02], [0.17, -0.01]]) { const cp = new T.Mesh(sphere(bw, 16, 12), std(0x141414, 0.5)); cp.position.set(ex, ey, 0); b.add(cp); }
      b.userData.base = { y: 0.45, rz: (o.browTilt || 0.12) * -s, s };
      head.add(b); P.brows.push(b);
    }
    // boca abierta
    const mouth = new T.Group(); mouth.position.set(0, -0.37, 0.9); mouth.rotation.x = 0.25; head.add(mouth);
    const mo = new T.Mesh(sphere(0.16), std(0x4a0f18, 0.6)); mo.scale.set(1.25, 0.8, 0.3); mouth.add(mo);
    const tongue = new T.Mesh(sphere(0.09), std(0xe2606f, 0.6)); tongue.scale.set(1.3, 0.6, 0.5); tongue.position.set(0, -0.06, 0.02); mouth.add(tongue);
    const teeth = new T.Mesh(sphere(0.1), std(0xffffff, 0.3, 0, { emissive: 0x555555 })); teeth.scale.set(1.5, 0.3, 0.4); teeth.position.set(0, 0.085, 0.012); mouth.add(teeth);
    P.mouth = mouth;
    // boca cerrada: sonrisa (arco)
    const smile = new T.Group(); smile.position.set(0, -0.34, 0.93); smile.rotation.x = 0.25; head.add(smile);
    const arc = new T.Mesh(new T.TorusGeometry(0.15, 0.03, 10, 32, Math.PI * 0.75), std(o.lip || 0x2a0c10, 0.6));
    arc.rotation.z = Math.PI + Math.PI * 0.125; smile.add(arc);
    P.smile = smile;
    if (o.mustache) {
      const mu = new T.Group(); mu.position.set(0, -0.2, 0.95); mu.rotation.x = 0.2; head.add(mu);
      for (const s of [-1, 1]) { const c = new T.Mesh(capsule(0.058, 0.17), std(0x161616, 0.6)); c.rotation.z = Math.PI / 2 + 0.32 * s; c.position.set(0.11 * s, -0.02, 0); mu.add(c); }
      P.mustache = mu;
    }
    if (o.cheeks) {
      for (const s of [-1, 1]) {
        const ch = new T.Mesh(sphere(0.1), new T.MeshStandardMaterial({ color: 0xff7d92, roughness: 0.8, transparent: true, opacity: 0.5 }));
        ch.scale.set(1.3, 0.75, 0.3); ch.position.set(0.56 * s, -0.17, 0.72); ch.rotation.y = 0.62 * s; head.add(ch);
      }
    }
    return P;
  }

  function limb(parent, len, r, mat) {
    const piv = new T.Group(); parent.add(piv);
    const seg = ol(capsule(r, len), mat, 0.028, piv); seg.position.y = -len / 2 - r * 0.2;
    return piv;
  }

  function hand(parent, y) {
    const h = new T.Group(); h.position.y = y; parent.add(h);
    const palm = ol(sphere(0.17), SKINMAT(), 0.025, h); palm.scale.set(1, 1.05, 0.85);
    const th = new T.Group(); th.position.set(0.12, 0.03, 0.05); h.add(th);
    ol(capsule(0.06, 0.09), SKINMAT(), 0.02, th).rotation.z = -0.8;
    return { h, th };
  }

  function body(root, C) {
    const P = {};
    const hipsY = 1.0;
    const torso = new T.Group(); torso.position.y = hipsY + 0.62; root.add(torso); P.torso = torso;
    const prof = C.dress
      ? [[0, -0.62], [0.5, -0.6], [0.52, -0.3], [0.44, 0.05], [0.5, 0.36], [0.44, 0.56], [0.22, 0.68], [0, 0.7]]
      : [[0, -0.62], [0.47, -0.6], [0.5, -0.32], [0.46, 0.0], [0.52, 0.34], [0.46, 0.56], [0.22, 0.69], [0, 0.71]];
    const tb = ol(lathe(prof), std(C.shirt, 0.7), 0.03, torso); tb.scale.set(1, 1, 0.78);
    if (C.trim) {
      const col = new T.Mesh(new T.TorusGeometry(0.3, 0.055, 12, 40, Math.PI), std(C.trim, 0.5));
      col.rotation.set(Math.PI * 0.6, 0, Math.PI); col.position.set(0, 0.6, 0.1); torso.add(col);
      const zip = new T.Mesh(new T.BoxGeometry(0.05, 0.9, 0.05), std(C.trim, 0.5)); zip.position.set(0, 0.0, 0.37); zip.rotation.x = 0.02; torso.add(zip);
      const pk = new T.Mesh(new T.BoxGeometry(0.26, 0.05, 0.05), std(C.trim, 0.5)); pk.position.set(-0.22, 0.3, 0.37); torso.add(pk);
      const belt = new T.Mesh(new T.CylinderGeometry(0.515, 0.515, 0.1, 40), std(0x1d2a44, 0.6)); belt.scale.set(1, 1, 0.79); belt.position.y = -0.4; torso.add(belt);
      const drop = new T.Mesh(sphere(0.075), std(C.trim, 0.4, 0, { emissive: 0x332b00 })); drop.scale.set(1, 1.25, 0.4); drop.position.set(0.23, 0.24, 0.37); torso.add(drop);
    }
    if (C.neckline) {
      const nl = new T.Mesh(sphere(0.24, 32, 16), SKINMAT()); nl.scale.set(1.0, 0.55, 0.5); nl.position.set(0, 0.6, 0.2); torso.add(nl);
    }
    const neck = new T.Mesh(new T.CylinderGeometry(0.16, 0.18, 0.3, 24), SKINMAT()); neck.position.y = 0.8; torso.add(neck);
    P.arms = [];
    for (const s of [-1, 1]) {
      const sh = new T.Group(); sh.position.set(0.5 * s, 0.47, 0); torso.add(sh);
      const up = limb(sh, 0.42, 0.14, std(C.sleeve || C.shirt, 0.7));
      const el = new T.Group(); el.position.y = -0.62; up.add(el);
      const lo = limb(el, 0.36, 0.125, std(C.sleeve2 || C.sleeve || C.shirt, 0.7));
      if (C.cuff) { const cf = new T.Mesh(new T.TorusGeometry(0.13, 0.035, 8, 24), std(C.cuff, 0.5)); cf.rotation.x = Math.PI / 2; cf.position.y = -0.56; lo.add(cf); }
      const hd = hand(lo, -0.66);
      P.arms.push({ s, sh: up, el: lo, hand: hd.h, thumb: hd.th });
    }
    const hips = new T.Group(); hips.position.y = hipsY; root.add(hips); P.hips = hips;
    P.legs = [];
    for (const s of [-1, 1]) {
      const hp = new T.Group(); hp.position.set(0.22 * s, 0, 0); hips.add(hp);
      const leg = limb(hp, 0.62, 0.17, std(C.pants, 0.75));
      const shoe = ol(sphere(0.2), std(C.shoes, 0.45), 0.028, leg); shoe.scale.set(1.0, 0.62, 1.45); shoe.position.set(0, -0.93, 0.1);
      P.legs.push(leg);
    }
    return P;
  }

  function headOn(B) {
    const neckP = new T.Group(); neckP.position.y = 0.95; B.torso.add(neckP);
    const head = new T.Group(); head.position.y = 0.55; neckP.add(head);
    return { neckP, head };
  }

  window.makeMechanic = function () {
    const root = new T.Group();
    const B = body(root, { shirt: 0x1559c9, trim: 0xffd400, pants: 0x1450b8, shoes: 0x1a1a1a, cuff: 0xffd400 });
    const { neckP, head } = headOn(B);
    ol(sphere(1, 64, 48), SKINMAT(), 0.035, head).scale.set(1, 1, 0.95);
    const F = face(head, { mustache: true, browW: 0.062, browTilt: 0.1 });
    const cap = new T.Group(); cap.position.set(0, 0.4, -0.04); cap.rotation.x = -0.3; head.add(cap);
    ol(new T.SphereGeometry(1.0, 56, 28, 0, Math.PI * 2, 0, Math.PI * 0.5), std(0x1559c9, 0.6), 0.03, cap).scale.set(1.05, 0.78, 1.03);
    const band = new T.Mesh(new T.CylinderGeometry(1.055, 1.055, 0.13, 56, 1, true), std(0xffd400, 0.5)); band.position.y = 0.05; band.scale.z = 0.985; cap.add(band);
    const brim = ol(new T.CylinderGeometry(0.72, 0.72, 0.07, 40, 1, false, -Math.PI / 2, Math.PI), std(0xffd400, 0.45), 0.025, cap);
    brim.position.set(0, -0.02, 0.7); brim.scale.set(1.1, 1, 1.4); brim.rotation.x = 0.36;
    const btn = new T.Mesh(sphere(0.08), std(0xffd400, 0.5)); btn.position.y = 0.78; cap.add(btn);
    const rag = new T.Mesh(new T.BoxGeometry(0.22, 0.32, 0.05), std(0xd8282b, 0.8)); rag.position.set(0.25, -0.62, -0.38); rag.rotation.z = 0.2; B.torso.add(rag);
    return { kind: "mec", root, neck: neckP, head, F, B };
  };

  window.makeClient = function () {
    const root = new T.Group();
    const B = body(root, { shirt: 0xe62424, sleeve: 0xe62424, sleeve2: 0xffffff, pants: 0x27406e, shoes: 0xf2f2f2, neckline: true, dress: true });
    const { neckP, head } = headOn(B);
    const HAIR = std(0x4a2a17, 0.5);
    const back = ol(capsule(0.88, 0.85), HAIR, 0.03, head); back.position.set(0, -0.5, -0.32); back.scale.set(1.08, 1, 0.55);
    ol(sphere(1, 64, 48), SKINMAT(), 0.035, head).scale.set(1, 1, 0.95);
    const top = ol(new T.SphereGeometry(1.065, 56, 28, 0, Math.PI * 2, 0, Math.PI * 0.5), HAIR, 0.025, head);
    top.rotation.x = -0.62; top.position.set(0, 0.02, -0.03);
    const bang = ol(sphere(0.62, 40, 24), HAIR, 0.025, head);
    bang.scale.set(1.0, 0.42, 0.42); bang.position.set(-0.28, 0.66, 0.62); bang.rotation.set(-0.55, -0.25, 0.42);
    for (const s of [-1, 1]) {
      const lock = ol(capsule(0.2, 1.15), HAIR, 0.025, head); lock.position.set(0.9 * s, -0.5, 0.02); lock.rotation.z = 0.07 * s;
      const ear = new T.Mesh(sphere(0.075), std(0xffc61a, 0.25, 0.5)); ear.position.set(0.985 * s, -0.27, 0.1); head.add(ear);
    }
    const F = face(head, { lashes: true, browW: 0.042, browTilt: 0.16, cheeks: true, iris: 0x3b2314, lip: 0xb3243a });
    return { kind: "cli", root, neck: neckP, head, F, B };
  };

  // ------------------------------------------------------------ poses y expresiones
  const A = {  // ángulos por brazo: sx (adelante), sz (afuera), sy (giro), ex (codo adelante), ez (codo afuera)
    rest:    { sx: 0.05, sz: 0.16, sy: 0, ex: -0.18, ez: 0 },
    hip:     { sx: 0.15, sz: 0.55, sy: 0, ex: -0.4, ez: -1.6 },
    explain: { sx: -1.0, sz: 0.25, sy: 0.3, ex: -0.75, ez: 0.1 },
    point:   { sx: -0.35, sz: 2.55, sy: 0, ex: 0, ez: 0.25 },
    chin:    { sx: -1.25, sz: -0.35, sy: 0, ex: -2.3, ez: 0 },
    up:      { sx: -0.3, sz: 1.9, sy: 0, ex: 0, ez: 0.9 },
    wave:    { sx: -0.2, sz: 1.85, sy: 0, ex: 0, ez: 1.05 },
    shrug:   { sx: -0.45, sz: 0.75, sy: 0, ex: -1.35, ez: 0.4 },
    thumb:   { sx: -1.2, sz: 0.35, sy: 0, ex: -1.0, ez: 0 },
    cover:   { sx: -1.35, sz: -0.25, sy: 0, ex: -2.05, ez: 0 },
  };
  window.ARM_POSES = A;
  const BROWS = { neutral: [0, 0], up: [0.09, 0.12], down: [-0.05, -0.2], worried: [0.06, -0.3], one: [0.11, 0.18] };
  window.BROWS = BROWS;

  const lerp = (a, b, k) => a + (b - a) * k;
  function mixArm(a, b, k) { const o = {}; for (const key in a) o[key] = lerp(a[key], b[key], k); return o; }
  window.mixArm = mixArm;

  // estado: { arms:[poseIdx o objeto, ...], brows:[dy, drot], look:[x,y], blink:0..1, mouth:0..1, head:[rx,ry,rz], lean, jump }
  window.applyState = function (C, st) {
    C.B.arms.forEach((arm, k) => {
      const p = st.arms[k];
      const s = arm.s;
      arm.sh.rotation.set(p.sx, p.sy * s, p.sz * s);
      arm.el.rotation.set(p.ex, 0, p.ez * s);
      if (p.wave) arm.el.rotation.z += Math.sin(p.wave) * 0.45 * s;
    });
    const [dy, dr] = st.brows;
    C.F.brows.forEach(b => { const u = b.userData.base; b.position.y = u.y + dy; b.rotation.z = u.rz + dr * -u.s * (st.browFlip && u.s > 0 ? -1 : 1); });
    C.F.eyes.forEach(e => {
      e.eye.scale.setScalar(st.eye || 1);
      e.pup.position.x = st.look[0] * 0.06; e.pup.position.y = -0.02 + st.look[1] * 0.05;
      e.lid.visible = st.blink > 0.02;
      e.lid.scale.y = 1.12 * Math.max(0.02, st.blink);
      e.lid.position.y = 0.27 * (1 - st.blink);
    });
    const m = Math.max(0, Math.min(1, st.mouth));
    C.F.mouth.visible = m > 0.06;
    C.F.mouth.scale.set(0.8 + 0.25 * m, Math.max(0.15, m), 1);
    C.F.smile.visible = m <= 0.06;
    C.F.smile.scale.setScalar(1 + 0.35 * (st.happy || 0));
    C.head.rotation.set(st.head[0], st.head[1], st.head[2]);
    C.B.torso.rotation.set(st.lean || 0, (st.twist || 0), st.tilt || 0);
    C.root.position.y = st.jump || 0;
  };
})();
