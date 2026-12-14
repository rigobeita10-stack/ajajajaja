// Director 3D: un solo WebGLRenderer fuera de pantalla dibuja cada "vista" y la copia a su <canvas>.
// Todo es función pura del tiempo t (boca, parpadeos, gestos, cámara), así cualquier worker del render
// produce el mismo cuadro. Los datos (palabras, actos, vistas, tomas) vienen de build_scenes.py en window.STAGE.
(function () {
  const T = THREE, D = window.STAGE;
  const GW = 1080, GH = 1920;
  const glc = document.createElement("canvas"); glc.width = GW; glc.height = GH;
  const R = new T.WebGLRenderer({ canvas: glc, antialias: true, alpha: true, preserveDrawingBuffer: true });
  R.setPixelRatio(1); R.setSize(GW, GH, false); R.setScissorTest(true);
  R.outputColorSpace = T.SRGBColorSpace; R.toneMapping = T.ACESFilmicToneMapping;
  R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;

  // ------------------------------------------------------------------ utilidades
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const ss = x => { x = clamp(x); return x * x * (3 - 2 * x); };
  const lerp = (a, b, k) => a + (b - a) * k;
  const hash = n => { const x = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return x - Math.floor(x); };
  const env = (t, t0, t1, fi = 0.15, fo = 0.25) => ss((t - t0) / fi) * (1 - ss((t - t1) / fo));
  const V = a => new T.Vector3(a[0], a[1], a[2]);

  // ------------------------------------------------------------------ escenas
  const SCN = {}, CH = {};
  {
    const s = new T.Scene(); s.background = new T.Color(0x0a2c66); s.fog = new T.Fog(0x0a2c66, 24, 48);
    makeLights(s, { fill: 0.6 }); s.add(makeGarage());
    const mec = makeMechanic(); mec.root.position.set(-1.3, 0, 0); mec.ry = 0.3; s.add(mec.root);
    const cli = makeClient(); cli.root.position.set(1.35, 0, 0.25); cli.ry = -0.32; s.add(cli.root);
    mec.other = cli; cli.other = mec;
    SCN.garage = s; CH.mec = mec; CH.cli = cli;
  }
  const TRUCKS = [];
  {
    const s = new T.Scene(); makeLights(s, { key: 2.5, fill: 0.7 });
    const gr = new T.Mesh(new T.PlaneGeometry(40, 40), new T.ShadowMaterial({ opacity: 0.5 }));
    gr.rotation.x = -Math.PI / 2; gr.receiveShadow = true; s.add(gr);
    for (const [x, z, ry] of D.trucks) {
      const tk = makePickup(); tk.position.set(x, 0, z); tk.rotation.y = ry; tk.userData.base = { x, z, ry }; s.add(tk); TRUCKS.push(tk);
    }
    SCN.trucks = s;
  }
  {
    const s = new T.Scene(); makeLights(s, { fill: 0.7 });
    const cli2 = makeClient(); cli2.ry = 0; s.add(cli2.root); cli2.solo = true;
    SCN.cheer = s; CH.cli2 = cli2;
  }
  for (const k in CH) { CH[k].name = k; CH[k].who = CH[k].kind; CH[k].root.rotation.y = CH[k].ry; }

  // ------------------------------------------------------------------ habla
  const WORDS = D.speech;  // {mec:[[s,e],...], cli:[...]}
  function mouthAt(who, t) {
    const ws = WORDS[who];
    let lo = 0, hi = ws.length - 1, k = -1;
    while (lo <= hi) { const m = (lo + hi) >> 1; if (ws[m][0] <= t) { k = m; lo = m + 1; } else hi = m - 1; }
    if (k < 0) return 0;
    const [s, e] = ws[k];
    if (t > e + 0.04) return 0;
    const d = Math.max(0.08, e - s), n = Math.max(1, Math.round(d / 0.16));
    const ph = clamp((t - s) / d) * n, j = Math.min(n - 1, Math.floor(ph)), loc = clamp(ph - j);
    return (0.5 + 0.5 * hash(k * 7 + j)) * Math.pow(Math.sin(Math.PI * loc), 0.8);
  }
  function lineAt(who, t, pad = 0.12) {
    for (let i = 0; i < D.lines.length; i++) { const l = D.lines[i]; if (l[0] === who && t >= l[1] - pad && t <= l[2] + pad) return i; }
    return -1;
  }
  const speaking = (who, t) => { let v = 0; for (const l of D.lines) if (l[0] === who) v = Math.max(v, env(t, l[1] - 0.15, l[2] + 0.05, 0.2, 0.35)); return v; };

  // ------------------------------------------------------------------ poses
  const AP = ARM_POSES;
  const GEST = {
    mec: [["rest", "explain"], ["explain", "explain"], ["hip", "explain"], ["rest", "point"], ["shrug", "shrug"], ["hip", "thumb"]],
    cli: [["explain", "rest"], ["explain", "explain"], ["shrug", "shrug"], ["explain", "hip"]],
  };
  const IDLE = { mec: ["hip", "rest"], cli: ["rest", "rest"] };
  const PRESET = {
    shock: { arms: ["shrug", "shrug"], brows: [0.14, 0.26], eye: 1.22, mouth: 0.75, hop: 0.45, lean: -0.08 },
    cheer: { arms: ["wave", "wave"], brows: [0.12, 0.2], eye: 1.1, mouth: 0.55, hops: 0.32, happy: 1 },
    think: { arms: ["chin", "hip"], brows: [0.1, 0.18], look: [0.5, 0.6], tilt: 0.12, flip: true },
    wave: { arms: [null, "wave"], brows: [0.08, 0.12], happy: 1 },
    thumb: { arms: [null, "thumb"], brows: [0.08, 0.12], happy: 1 },
    point: { arms: [null, "point"], brows: [0.06, 0.1] },
    happy: { brows: [0.08, 0.12], happy: 1 },
  };
  const ACTS = {};
  for (const k in D.acts) ACTS[k] = D.acts[k].map(a => Object.assign({}, PRESET[a.a] || {}, a));

  function armPose(name, t, k, side) {
    const p = AP[name];
    if (name === "wave") return Object.assign({}, p, { wave: t * 11 + side * 1.7 + k });
    return p;
  }
  function blendArms(a, b, w) { return [mixArm(a[0], b[0], w), mixArm(a[1], b[1], w)].map((p, i) => Object.assign(p, { wave: (b[i].wave || 0) * w > 0 ? b[i].wave : a[i].wave })); }

  function stateAt(C, t) {
    const who = C.who, sp = C.solo ? 0 : speaking(who, t);
    const m = C.solo ? 0 : mouthAt(who, t);
    // brazos: gesto por "compás" de la línea al hablar, pose de reposo al escuchar
    const li = C.solo ? -1 : lineAt(who, t, 0.3);
    let arms = IDLE[who].map((n, i) => armPose(n, t, 0, i));
    if (li >= 0) {
      const ln = D.lines[li], G = GEST[who], beat = Math.max(0, Math.floor((t - ln[1] + 0.3) / 1.4));
      const g = G[(li * 3 + beat) % G.length], gp = beat > 0 ? G[(li * 3 + beat - 1) % G.length] : IDLE[who];
      const bt = ln[1] - 0.3 + beat * 1.4;
      const cur = blendArms(gp.map((n, i) => armPose(n, t, 0, i)), g.map((n, i) => armPose(n, t, 0, i)), ss((t - bt) / 0.35));
      arms = blendArms(arms, cur, sp);
    }
    // gesto vivo mientras habla
    arms = arms.map((p, i) => Object.assign({}, p, { sx: p.sx + 0.07 * sp * Math.sin(t * 4.3 + i * 2), ez: p.ez + 0.05 * sp * Math.sin(t * 5.1 + i) }));
    let brows = [0.03 * sp + 0.06 * m * sp, 0.06 * sp];
    const toward = C.other ? (C.other.root.position.x > C.root.position.x ? 1 : -1) : 0;
    let yaw = lerp(0.32 * toward, -C.ry * 0.75, C.solo ? 1 : sp);
    let look = [lerp(0.55 * toward, 0, sp), 0];
    let rx = -0.03 + 0.08 * m * sp + 0.025 * Math.sin(t * 2.7 + C.ry * 9), rz = 0.05 * Math.sin(t * 1.6 + C.ry * 5);
    let eye = 1, mouth = m, jump = 0, lean = 0.02 * Math.sin(t * 1.9), tilt = 0, happy = 0, flip = false;
    // escuchar: asiente de vez en cuando
    const other = C.other && !C.solo ? speaking(C.other.who, t) : 0;
    rx += 0.06 * other * Math.max(0, Math.sin(t * 3.2)) * (hash(Math.floor(t / 1.7) + C.ry) > 0.5 ? 1 : 0);
    // actos (sustos, celebrar, pensar...)
    for (const a of ACTS[C.name] || []) {
      if (t < a.t0 - 0.2 || t > a.t1 + 0.4) continue;
      const w = env(t, a.t0, a.t1, a.fi || 0.12, a.fo || 0.3), u = t - a.t0;
      if (a.arms) {
        const tgt = a.arms.map((n, i) => n ? armPose(n, t, a.t0, i) : arms[i]);
        arms = blendArms(arms, tgt, w);
      }
      if (a.brows) brows = [lerp(brows[0], a.brows[0], w), lerp(brows[1], a.brows[1], w)];
      if (a.eye) eye = lerp(eye, a.eye, w);
      if (a.mouth) mouth = Math.max(mouth, a.mouth * w);
      if (a.look) { look = [lerp(look[0], a.look[0], w), lerp(look[1], a.look[1], w)]; }
      if (a.yaw !== undefined) yaw = lerp(yaw, a.yaw, w);
      if (a.tilt) tilt += a.tilt * w;
      if (a.lean) lean += a.lean * w;
      if (a.happy) happy = Math.max(happy, a.happy * w);
      if (a.flip) flip = w > 0.5;
      if (a.hop) jump += a.hop * Math.sin(Math.PI * clamp(u / 0.38));
      if (a.hops) jump += a.hops * w * Math.abs(Math.sin(Math.PI * u / 0.42));
      if (a.a === "shock") rz += 0.06 * w * Math.sin(u * 40) * Math.exp(-u * 3);
    }
    // parpadeo con semilla por personaje
    let blink = 0;
    const per = 2.9, cyc = Math.floor(t / per), off = 0.3 + hash(cyc * 3 + C.ry * 17) * (per - 0.6), bu = t - cyc * per - off;
    if (bu > 0 && bu < 0.17) blink = Math.sin(Math.PI * bu / 0.17);
    if (eye > 1.12) blink *= 0.3;
    return { arms, brows, look, blink, mouth, eye, happy, browFlip: flip, head: [rx, yaw, rz + tilt], lean, twist: 0, tilt: 0, jump };
  }

  // ------------------------------------------------------------------ cámaras
  // una toma = {pos, look, fov} o una toma relativa a un personaje {on, dist, h, side, fov, ty}
  function shotParams(name) {
    const S = D.shots[name];
    if (!S.on) return S;
    const C = CH[S.on], p = C.root.position, ry = C.ry + (S.side || 0);
    const head = new T.Vector3(p.x, p.y + (S.ty ?? 3.1), p.z);
    const pos = head.clone().add(new T.Vector3(Math.sin(ry) * S.dist, S.h || 0, Math.cos(ry) * S.dist));
    return { pos: pos.toArray(), look: [head.x + (S.lx || 0), head.y + (S.ly || 0), head.z], fov: S.fov };
  }
  const eio = k => k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  function camAt(view, t) {
    const keys = view.shots;
    let k = 0; while (k + 1 < keys.length && keys[k + 1][0] <= t) k++;
    let A = shotParams(keys[k][1]);
    const dur = keys[k][2];
    if (k > 0 && dur > 0 && t < keys[k][0] + dur) {
      const P0 = shotParams(keys[k - 1][1]), w = eio(clamp((t - keys[k][0]) / dur));
      A = { pos: A.pos.map((v, i) => lerp(P0.pos[i], v, w)), look: A.look.map((v, i) => lerp(P0.look[i], v, w)), fov: lerp(P0.fov, A.fov, w) };
    }
    const dr = view.drift ?? 1;
    const pos = V(A.pos).add(new T.Vector3(0.18 * Math.sin(t * 0.31) * dr, 0.1 * Math.sin(t * 0.23 + 1) * dr, -0.25 * Math.sin(t * 0.17) * dr));
    return { pos, look: V(A.look), fov: A.fov };
  }

  // ------------------------------------------------------------------ vistas
  const cams = {};
  const VIEWS = D.views.map(v => {
    const el = document.getElementById(v.c);
    const cam = new T.PerspectiveCamera(30, v.w / v.h, 0.1, 120);
    return Object.assign({}, v, { el, ctx: el.getContext("2d", { willReadFrequently: true }), cam });
  });

  function poseScene(name, t) {
    if (name === "garage") { applyState(CH.mec, stateAt(CH.mec, t)); applyState(CH.cli, stateAt(CH.cli, t)); }
    if (name === "cheer") applyState(CH.cli2, stateAt(CH.cli2, t));
    if (name === "trucks") {
      const tk = D.truckAnim;
      TRUCKS.forEach((m, i) => {
        const b = m.userData.base;
        // giro lento de exhibición + rebote al frenar
        m.rotation.y = b.ry + 0.12 * Math.sin((t - tk.t0) * 0.6 + i * 0.5);
        const u = t - tk.t0 - 0.55 - i * 0.12;
        m.position.y = u > 0 ? 0.06 * Math.sin(u * 14) * Math.exp(-u * 5) : 0;
        const spin = -14 * (1 - Math.exp(-Math.max(0, t - tk.t0) * 3.5)) * 1.6;
        for (const w of m.userData.wheels) w.rotation.z = spin;
      });
    }
  }

  let last = -1;
  function renderAt(t) {
    if (Math.abs(t - last) < 1e-6) return;
    last = t;
    for (const v of VIEWS) {
      if (t < v.t0 || t > v.t1) continue;
      poseScene(v.scene, t);
      const c = camAt(v, t);
      v.cam.fov = c.fov; v.cam.aspect = v.w / v.h; v.cam.position.copy(c.pos); v.cam.lookAt(c.look); v.cam.updateProjectionMatrix();
      R.setViewport(0, 0, v.w, v.h); R.setScissor(0, 0, v.w, v.h);
      R.setClearColor(0x000000, 0); R.clear();
      R.render(SCN[v.scene], v.cam);
      v.ctx.clearRect(0, 0, v.w, v.h);
      v.ctx.drawImage(glc, 0, GH - v.h, v.w, v.h, 0, 0, v.w, v.h);
    }
  }
  window.STAGE3D = { renderAt, CH, SCN };
  // el timeline de GSAP mueve este proxy: cada seek redibuja las vistas 3D
  window.stageDriver = { _t: -1, get t() { return this._t; }, set t(v) { this._t = v; renderAt(v); } };
})();
