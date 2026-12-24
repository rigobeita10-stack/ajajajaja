"""Escenarios: taller al atardecer, sala del motor, estación Gasotica al anochecer, camionetas (ilustrativas), carrito y logo 3D."""
from lib import *
import json
from pathlib import Path
from engine import make_plug
YEL, BLU, RED = "#ffd21a", "#0d5fd0", "#e3261c"


def world(top, hor, strength=1., sun=None):
    """Cielo en degradado (ilumina y se refleja en los metales)"""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); r = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs["Z"], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
    e = r.color_ramp.elements; e[0].position = 0.; e[0].color = (*hexc(hor), 1); e[1].position = .55; e[1].color = (*hexc(top), 1)
    if sun:
        m = e.new(.16); m.color = (*hexc(sun), 1)


def flat(name, c, s=1.):
    return mat(name, "#000000", 1., emit=s, ecol=c)


def grad_mat(name, stops, z0, z1, s=1.):
    """Emisión en degradado vertical (telones pintados)"""
    if name in _MG:
        return _MG[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); r = nt.nodes.new("ShaderNodeValToRGB"); g = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = z0; mr.inputs["From Max"].default_value = z1
    nt.links.new(g.outputs["Position"], sp.inputs[0]); nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o.inputs[0])
    em.inputs[1].default_value = s; e = r.color_ramp.elements
    e[0].position, e[0].color = stops[0][0], (*hexc(stops[0][1]), 1); e[1].position, e[1].color = stops[-1][0], (*hexc(stops[-1][1]), 1)
    for p, c in stops[1:-1]:
        q = e.new(p); q.color = (*hexc(c), 1)
    _MG[name] = m
    return m


_MG = {}


def ridge(name, y, base, amp, seed, m, w=60, n=120, x0=0, ol=.0):
    """Silueta de montañas"""
    rs = np.random.default_rng(seed); x = np.linspace(-w / 2, w / 2, n); z = np.zeros(n)
    for k in range(1, 6):
        z += amp / k ** 1.3 * np.sin(x * .16 * k * rs.uniform(.7, 1.3) + rs.uniform(0, 6))
    v = np.concatenate([np.stack([x + x0, np.full(n, y), np.full(n, -3.)], -1), np.stack([x + x0, np.full(n, y), base + z], -1)])
    f = np.array([(i, i + 1, n + i + 1, n + i) for i in range(n - 1)])
    return obj(name, mesh(name, v, f, m, smooth=False))


def palm(name, loc, h, m, mt, seed=0, s=1.):
    rs = np.random.default_rng(seed); e = empty(name, None, loc); e.scale = (s,) * 3; b = rs.uniform(-.6, .6)
    curve_tube(name + "t", [(0, 0, 0), (b * .5, 0, h * .5), (b, 0, h)], .16, mt, e)
    for k in range(9):
        a = 2 * math.pi * k / 9 + rs.uniform(-.2, .2); n = 14; L = rs.uniform(1.9, 2.4); u = np.linspace(0, 1, n)
        c = np.stack([b + math.cos(a) * L * u, math.sin(a) * L * u, h + .75 * u - 1.75 * u ** 2], -1)
        wd = .34 * np.sin(np.pi * np.clip(u * .92 + .08, 0, 1)) ** .7 * (1 - .25 * (np.arange(n) % 2)); s_ = V(-math.sin(a), math.cos(a), 0)
        v = np.stack([c - s_ * wd[:, None] - V(0, 0, 1) * wd[:, None] * .5, c, c + s_ * wd[:, None] - V(0, 0, 1) * wd[:, None] * .5], 1).reshape(-1, 3)
        obj(f"{name}l{k}", mesh(f"{name}l{k}", v, grid_faces(n, 3), m, smooth=False), e)


# ================================================================== carrito de la clienta (con el capó abierto)
def make_car(paint="#19b9a6"):
    g = empty("car"); pm = mat("carp", paint, .28, .1, coat=1.); blk = mat("rub", "#15161a", .75); gl = mat("glass", "#16283c", .04, .3, coat=1.); ch = mat("chrome", "#dfe5ec", .12, 1.)
    cab0 = lambda p: box(p * V(1 + .10 * 0, 1, 1), (0, .55, 1.72), (1.02 - 0, 1.28, .62), .36) + .10 * np.clip(p[..., 2] - 1.4, 0, 1) * 1.0

    def body(p):
        d = box(p, (0, 0, .92), (1.24, 2.45, .50), .30); d = smin(d, cab0(p), .18)
        for y in (-1.5, 1.5):
            d = smax(d, -cyl(p, (0, y, .52), 0, .62, 3, .02), .04); d = smin(d, smax(torus(p * V(.0, 1, 1) + V(1.22, 0, 0) * 0, (0, y, .52), 0, .66, .07), np.abs(np.abs(p[..., 0]) - 1.22) - .08, .04), .05)
        d = smax(d, -box(p, (0, -1.62, 1.45), (.92, .66, .55), .12), .03)     # hueco del motor
        d = smax(d, -box(p, (0, -2.5, .98), (.62, .08, .13), .05), .02)
        for y in (-.62, .72):
            d = smax(d, -np.maximum(np.maximum(np.abs(p[..., 1] - y) - .014, np.abs(p[..., 2] - 1.15) - .55), 1.15 - np.abs(p[..., 0])), .01)
        return d
    sculpt("car_body", body, (-1.5, -2.7, .2), (1.5, 2.7, 2.6), .055, pm, g, .045)
    gz = lambda reg: (lambda p: smax(cab0(p) - .02, reg(p), .05))
    sculpt("car_ws", gz(lambda p: np.maximum(np.maximum(np.abs(p[..., 0]) - .80, np.abs(p[..., 2] - 1.84) - .30), p[..., 1] + .35)), (-1.2, -1, 1.3), (1.2, 0, 2.4), .035, gl, g, .02)
    for sd in (-1, 1):
        for a, b in ((-.32, .56), (.72, 1.42)):
            sculpt(f"car_w{sd}{a}", gz(lambda p, sd=sd, a=a, b=b: np.maximum(np.maximum(np.abs(p[..., 1] - (a + b) / 2) - (b - a) / 2, np.abs(p[..., 2] - 1.84) - .27), .6 - sd * p[..., 0])), (-1.25 if sd < 0 else .5, -.6, 1.4), (-.5 if sd < 0 else 1.25, 1.7, 2.4), .035, gl, g, .02)
        prim(f"car_hl{sd}", "sph", mat("hlamp", "#fff6da", .1, emit=2.2, coat=1.), g, (sd * .86, -2.42, 1.02), size=(.25, .10, .25), ol=.045)
        prim(f"car_mir{sd}", "sph", pm, g, (sd * 1.24, -.50, 1.62), size=(.16, .10, .13), ol=.03)
    prim("car_bump", "box", ch, g, (0, -2.47, .58), size=(2.2, .2, .2), bevel=.09, ol=.035)
    prim("car_plate", "box", mat("plate", "#f4f4f4", .5), g, (0, -2.59, .60), size=(.6, .03, .2), bevel=.02, ol=.015)
    text("car_ptx", "GAS·TICA", mat("blue", BLU), .13, .004, 0, g, (0, -2.61, .60))
    for sd in (-1, 1):
        for y in (-1.5, 1.5):
            make_wheel(f"car_wh{sd}{y}", g, (sd * 1.12, y, .50), .50, .32, sd)
    # vano del motor: motorcito, tapa azul, batería y mangueras
    prim("bay_f", "box", mat("bay", "#23262c", .7), g, (0, -1.62, .95), size=(1.8, 1.3, .1), bevel=0)
    prim("bay_e", "box", mat("alu", "#b9c1ca", .3, .95), g, (.05, -1.62, 1.18), size=(1.05, .75, .4), bevel=.06, ol=.02)
    prim("bay_c", "box", mat("covblue", BLU, .3, .2, coat=1.), g, (.05, -1.62, 1.42), size=(.9, .5, .14), bevel=.06, ol=.02)
    prim("bay_b", "box", mat("rub", "#15161a"), g, (-.70, -1.45, 1.22), size=(.32, .42, .42), bevel=.04, ol=.02)
    prim("bay_o", "cyl", mat("yel", YEL), g, (.42, -1.75, 1.52), size=(.09, 0, .1), bevel=.02, ol=.02)
    curve_tube("bay_h", [(.5, -1.3, 1.3), (.75, -1.5, 1.45), (.7, -2.0, 1.2)], .06, mat("rub", "#15161a"), g)
    hd = empty("car_hood", g, (0, -.92, 1.42), (math.radians(-58), 0, 0))
    hf = lambda p: smax(box(p, (0, -.70, 0), (1.0, .72, .05), .045), -box(p, (0, -.70, -.06), (.8, .54, .05), .03), .03)
    sculpt("car_hoodm", hf, (-1.1, -1.55, -.2), (1.1, .15, .2), .035, pm, hd, .035)
    curve_tube("car_rod", [(.85, -2.15, 1.4), (.86, -1.72, 2.35)], .025, ch, g)
    return g, hd


def make_wheel(name, par, loc, r, w, sd):
    e = empty(name, par, loc, (0, 0, 0 if sd > 0 else math.pi)); rub, rim, dk = mat("rub", "#15161a", .75), mat("rimm", "#c3cad3", .22, 1.), mat("rimd", "#2a2e35", .4, .8)
    ax = empty(name + "x", e, rot=(0, math.pi / 2, 0)); k = r
    lathe(name + "t", [(k * .60, -w * .42), (k * .80, -w * .5), (k * .95, -w * .46), (k, -w * .32), (k, w * .32), (k * .95, w * .46), (k * .80, w * .5), (k * .60, w * .42)], rub, ax, seg=56)
    lathe(name + "r", [(k * .62, w * .44), (k * .57, w * .44), (k * .53, w * .1), (0, w * .1)], dk, ax, seg=40)
    lathe(name + "l", [(k * .64, w * .42), (k * .62, w * .48), (k * .56, w * .46), (k * .55, w * .3)], rim, ax, seg=56)
    for j in range(6):
        a = 2 * math.pi * j / 6
        for q in (-.13, .13):
            prim(f"{name}s{j}{q}", "box", rim, ax, (math.cos(a + q) * k * .32, math.sin(a + q) * k * .32, w * .34), (0, 0, a + q * .4), size=(k * .52, k * .10, w * .12), bevel=.012)
    prim(name + "h", "cyl", rim, ax, (0, 0, w * .38), size=(k * .15, 0, w * .16), bevel=.02)
    hullp = lathe(name + "_ink", [(0, w * .5 + .03), (k * .8, w * .5 + .03), (k + .035, w * .34), (k + .035, -w * .34), (k * .8, -w * .5 - .03), (0, -w * .5 - .03)], ink(), ax, seg=56); cam_only(hullp)
    return ax


# ================================================================== camioneta doble cabina (ilustrativa, sin emblemas)
def make_truck(tag, paint="#f3f5f7"):
    g = empty("tk" + tag); s = 1.42; g.scale = (s,) * 3
    pm = mat("tkp", paint, .22, .05, coat=1.); blk = mat("tkb", "#1a1c20", .55, .1); gl = mat("glass", "#16283c", .04, .3, coat=1.); ch = mat("chrome", "#dfe5ec", .12, 1.); gun = mat("gun", "#6a727c", .3, .9)
    if "tk_body" in bpy.data.objects:      # la segunda camioneta comparte las mallas de la primera
        def cp(o, par):
            q = obj(o.name + tag, o.data, par); q.matrix_basis = o.matrix_basis.copy()
            if o.name.endswith("_ink"):
                cam_only(q)
            for c in o.children:
                cp(c, q)
        for c in bpy.data.objects["tkA"].children:
            if not c.name.startswith("bow"):
                cp(c, g)
        make_bow(tag, g); return g
    ax_, ay, wr = .80, 1.58, .42

    def cab(p):
        z = p[..., 2]; w = .84 - .20 * np.clip(z - 1.18, 0, 1)
        d = np.maximum(np.abs(p[..., 0]) - w, np.abs(z - 1.40) - .43)
        ws = (-(p[..., 1] + 1.28) * .60 + (z - 1.12) * .80)      # parabrisas inclinado
        rw = ((p[..., 1] - .92) * .94 + (z - 1.12) * .34)
        return smax(smax(d, ws, .14), rw, .12)

    def low(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        top = 1.16 + .03 * np.clip(y / 2.6, -1, 1) - .10 * np.clip((-y - 2.0) / .6, 0, 1) ** 2
        w = .93 - .05 * np.abs(z - .85) - .10 * np.clip((-y - 2.05) / .6, 0, 1) ** 2
        d = smax(smax(np.abs(x) - w, np.abs(y) - 2.62, .16), smax(z - top, .46 - z, .10), .09)
        return smax(d, -(np.hypot(x * 0 + 1, 0) * 0 + (.0 + d * 0 + 1e3 * 0 + (z - .46) + .0)), .02)

    def body(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        d = smin(low(p), cab(p), .05)
        hb = smax(np.abs(x) - .60, smax(np.abs(y + 1.95) - .60, z - 1.20 + .10 * np.clip((-y - 2.0) / .6, 0, 1) ** 2, .05), .06)   # nervio del capó
        d = smin(d, smax(hb, .8 - z, .02), .05)
        d = smax(d, -box(p, (0, 1.78, 1.25), (.76, .74, .52), .04), .025)
        for yy in (-ay, ay):
            d = smax(d, -cyl(p, (0, yy, .44), 0, .52, 3, .02), .03)
        d = smax(d, -box(p, (0, -2.66, .90), (.66, .12, .15), .05), .02)
        for yy, z0, z1 in ((-1.02, .52, 1.14), (-.05, .52, 1.75), (.80, .52, 1.14), (1.0, .5, 1.3)):
            d = smax(d, -np.maximum(np.maximum(np.abs(y - yy) - .009, np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2), .66 - np.abs(x)), .008)
        gr = np.abs(z - .98) - .010
        return smax(d, -np.maximum(np.maximum(gr, .905 - np.abs(x)), np.abs(y) - 1.0), .02)
    sculpt("tk_body", body, (-1.1, -2.8, .35), (1.1, 2.8, 1.95), .036, pm, g, .026)
    G = lambda reg: (lambda p: smax(cab(p) - .012, reg(p), .04))
    sculpt("tk_ws", G(lambda p: np.maximum(np.maximum(np.abs(p[..., 0]) - .68, np.abs(p[..., 2] - 1.46) - .24), p[..., 1] + .55)), (-.9, -1.5, 1.1), (.9, -.4, 1.9), .026, gl, g, .012)
    sculpt("tk_rw", G(lambda p: np.maximum(np.maximum(np.abs(p[..., 0]) - .62, np.abs(p[..., 2] - 1.48) - .2), .55 - p[..., 1])), (-.9, .5, 1.1), (.9, 1.1, 1.9), .03, gl, g)
    for sd in (-1, 1):
        for a, b in ((-.92, -.10), (.0, .70)):
            sculpt(f"tk_sw{sd}{a}", G(lambda p, sd=sd, a=a, b=b: np.maximum(np.maximum(np.abs(p[..., 1] - (a + b) / 2) - (b - a) / 2, np.abs(p[..., 2] - 1.465) - .215), .45 - sd * p[..., 0])), (-1 if sd < 0 else .4, -1.1, 1.15), (-.4 if sd < 0 else 1, .9, 1.8), .026, gl, g, .012)
        for yy in (-ay, ay):    # guardabarros negros
            ar = lambda p, sd=sd, yy=yy: smax(smax(np.abs(np.hypot(p[..., 1] - yy, p[..., 2] - .44) - .555) - .055, np.abs(sd * p[..., 0] - .90) - .085, .03), .40 - p[..., 2], .02)
            sculpt(f"tk_ar{sd}{yy}", ar, (-1.1 if sd < 0 else .7, yy - .7, .3), (-.7 if sd < 0 else 1.1, yy + .7, 1.15), .03, blk, g, .014)
            make_wheel(f"tk_wh{sd}{yy}", g, (sd * .82, yy, wr), wr, .27, sd)
        prim(f"tk_mir{sd}", "box", pm, g, (sd * 1.03, -.98, 1.28), (0, 0, sd * .15), size=(.22, .12, .17), bevel=.05, ol=.016)
        prim(f"tk_mia{sd}", "box", blk, g, (sd * .90, -.96, 1.22), size=(.14, .06, .05), bevel=.01)
        prim(f"tk_step{sd}", "box", gun, g, (sd * .92, 0, .42), size=(.17, 1.9, .06), bevel=.025, ol=.012)
        for yy in (-.22, .60):
            prim(f"tk_hd{sd}{yy}", "box", ch, g, (sd * .925, yy, 1.05), size=(.045, .19, .04), bevel=.015)
        prim(f"tk_rail{sd}", "box", gun, g, (sd * .58, -.05, 1.845), size=(.04, 1.3, .04), bevel=.015)
        # faros en L con luz diurna
        prim(f"tk_hl{sd}", "box", mat("lens", "#2b3540", .05, .4, coat=1.), g, (sd * .76, -2.56, 1.00), (0, 0, sd * .34), size=(.34, .10, .15), bevel=.03, ol=.012)
        prim(f"tk_dr{sd}", "box", flat("drl", "#ffffff", 9.), g, (sd * .765, -2.612, 1.055), (0, 0, sd * .34), size=(.32, .03, .025), bevel=.008)
        prim(f"tk_pr{sd}", "sph", flat("hlamp2", "#fff3d6", 5.), g, (sd * .72, -2.605, .985), size=(.05, .03, .045))
        prim(f"tk_fog{sd}", "box", blk, g, (sd * .74, -2.60, .66), (0, 0, sd * .3), size=(.26, .10, .16), bevel=.03)
        prim(f"tk_fl{sd}", "sph", flat("hlamp2", "#fff3d6", 5.), g, (sd * .74, -2.66, .66), size=(.05, .02, .05))
        prim(f"tk_tl{sd}", "box", flat("tl", "#ff2a1a", 2.5), g, (sd * .84, 2.61, .98), size=(.13, .05, .34), bevel=.02)
    # parrilla y defensa
    prim("tk_gb", "box", blk, g, (0, -2.56, .90), size=(1.28, .06, .29), bevel=.02)
    for z in (.82, .90, .98):
        prim(f"tk_g{z}", "box", gun, g, (0, -2.605, z), size=(1.20, .04, .034), bevel=.012)
    for sd in (-1, 1):
        prim(f"tk_gc{sd}", "box", ch, g, (sd * .53, -2.62, .90), (0, sd * .28, 0), size=(.05, .05, .29), bevel=.015)
    prim("tk_bp", "box", blk, g, (0, -2.62, .63), size=(1.3, .16, .17), bevel=.05, ol=.014)
    prim("tk_skid", "box", ch, g, (0, -2.66, .53), (.35, 0, 0), size=(.72, .10, .07), bevel=.025)
    prim("tk_plate", "box", mat("plate", "#f4f4f4", .5), g, (0, -2.71, .645), size=(.36, .015, .12), bevel=.01)
    text("tk_ptx", "2027", mat("blue", BLU), .11, .003, 0, g, (0, -2.722, .645))
    # barra deportiva
    curve_tube("tk_bar", [(-.74, 1.12, 1.16), (-.68, 1.10, 1.62), (-.55, 1.10, 1.70), (.55, 1.10, 1.70), (.68, 1.10, 1.62), (.74, 1.12, 1.16)], .04, blk, g)
    prim("tk_bedf", "box", blk, g, (0, 1.78, .78), size=(1.5, 1.46, .04), bevel=0)
    make_bow(tag, g)
    return g


def make_bow(tag, g):
    """Moño rojo de regalo sobre el techo + cinta"""
    r = mat("bow", "#e3141c", .30, coat=.8); b = empty("bow" + tag, g, (0, -.10, 1.86))

    def bow(p):
        d = 1e9
        for sd in (-1, 1):
            q = p - V(sd * .36, 0, .20); a = sd * .42; x = q[..., 0] * math.cos(a) + q[..., 2] * math.sin(a); z = -q[..., 0] * math.sin(a) + q[..., 2] * math.cos(a); y = q[..., 1]
            rr = np.hypot(x / 1.55, z / .85)
            lo = smax(np.abs(rr - .17) - .035, np.abs(y) - .16 - .04 * np.abs(x), .03)
            d = np.minimum(d, lo) if not np.isscalar(d) else lo
            d = smin(d, smax(np.abs(p[..., 2] - .10 + .5 * np.clip(np.abs(p[..., 0]) - .1, 0, 1) ** 1.2) - .022, smax(np.abs(p[..., 1] + .26 - sd * .0) - .10, np.abs(p[..., 0] - sd * .30) - .26, .02), .02), .03)
        return smin(d, ell(p, (0, -.02, .15), (.12, .19, .12)), .04)
    if "bowmA" in bpy.data.objects:
        o = obj("bowm" + tag, bpy.data.objects["bowmA"].data, b); cam_only(obj("bowm" + tag + "_ink", bpy.data.objects["bowmA_ink"].data, o))
    else:
        sculpt("bowmA", bow, (-.95, -.5, -.2), (.95, .4, .7), .024, r, b, .016)
    b.scale = (1.15,) * 3


# ================================================================== taller
def make_garage(A, font):
    world("#1b3a7a", "#ffb27a", .75, "#ff8f5a")
    fl = mat("gfloor", "#8a7f7c", .22, coat=.25, noise=.30, nscale=.7); prim("g_floor", "plane", fl, size=(60, 60, 1))
    for i in range(-5, 6):    # juntas del piso
        prim(f"g_jx{i}", "box", mat("joint", "#574f4e", .7), loc=(i * 3, 0, .003), size=(.05, 50, .006), bevel=0)
        prim(f"g_jy{i}", "box", mat("joint", "#574f4e", .7), loc=(0, i * 3 - 1.4, .003), size=(50, .05, .006), bevel=0)
    YW = 7.5; wl = mat("gwall", "#1c57b8", .75, noise=.18, nscale=.8); wh = mat("gwainsc", "#f0e6d6", .7, noise=.12, nscale=1.2); ye = mat("yel", YEL, .5); dk = mat("frame", "#20304e", .5)
    # pared con portón abierto a la derecha (x 1.6..8.4, z 0..7.2)
    prim("g_w1", "box", wl, loc=(-6.7, YW + .2, 6), size=(16.6, .4, 12), bevel=0); prim("g_w2", "box", wl, loc=(5., YW + .2, 9.8), size=(6.9, .4, 4.8), bevel=0); prim("g_w3", "box", wl, loc=(12.4, YW + .2, 6), size=(8, .4, 12), bevel=0)
    prim("g_v1", "box", wh, loc=(-6.7, YW - .03, 1.5), size=(16.6, .1, 3.0), bevel=0); prim("g_y1", "box", ye, loc=(-6.7, YW - .06, 3.1), size=(16.6, .14, .24), bevel=.03, ol=.03)
    prim("g_v3", "box", wh, loc=(12.4, YW - .03, 1.5), size=(8, .1, 3.0), bevel=0); prim("g_y3", "box", ye, loc=(12.4, YW - .06, 3.1), size=(8, .14, .24), bevel=.03, ol=.03)
    prim("g_side", "box", wl, loc=(-9.2, 0, 6), size=(.4, 30, 12), bevel=0)
    for x in (1.6, 8.4):
        prim(f"g_f{x}", "box", dk, loc=(x, YW, 3.7), size=(.4, .7, 7.6), bevel=.05, ol=.04)
    prim("g_ft", "box", dk, loc=(5, YW, 7.5), size=(7.2, .7, .5), bevel=.05, ol=.04)
    for k in range(4):        # portón enrollado
        prim(f"g_ro{k}", "box", mat("roll", "#c9d2dc", .4, .6), loc=(5, YW - .1, 6.95 - k * .24), size=(6.5, .12, .2), bevel=.05)
    # paisaje de la Zona Sur al atardecer
    o = prim("g_sky", "plane", grad_mat("gsky", [(0, "#ffd08a"), (.22, "#ff9a5c"), (.45, "#e0628a"), (.75, "#6a4bb0"), (1, "#2a3d92")], 0, 13, 1.25), loc=(8, 40, 8), rot=(math.pi / 2, 0, 0), size=(80, 34, 1))
    prim("g_sun", "cyl", flat("sun", "#fff0b8", 3.2), loc=(8.0, 39, 5.1), rot=(math.pi / 2, 0, 0), size=(1.9, 0, .1), bevel=0)
    ridge("g_r1", 37, 3.6, 1.2, 4, flat("rd1", "#b0588f", .9), x0=10); ridge("g_r2", 34, 2.2, .9, 9, flat("rd2", "#6b3d86", .8), x0=10); ridge("g_r3", 30, .9, .5, 12, flat("rd3", "#33296a", .7), x0=10)
    pg, pt = mat("palmg", "#1f7a4a", .6, emit=.12), mat("palmt", "#6a4326", .8)
    palm("g_p1", (7.6, 15, 0), 5.2, pg, pt, 1, 1.1); palm("g_p2", (4.3, 20, 0), 6.0, pg, pt, 2, 1.); palm("g_p3", (10.5, 22, 0), 6.5, pg, pt, 5, 1.1)
    prim("g_yard", "plane", mat("yard", "#c98a5c", .9), loc=(8, 25, .01), size=(60, 34, 1))
    # estante con botellas de aceite
    wd = mat("wood", "#a4683a", .6, noise=.3, nscale=3)
    for z in (4.35, 6.05):
        prim(f"g_sh{z}", "box", wd, loc=(-3.6, YW - .55, z), size=(7.0, 1.0, .14), bevel=.03, ol=.03)
        rs = np.random.default_rng(int(z * 10)); x = -6.8
        while x < -.4:
            c = rs.choice(["#ffd21a", "#e3261c", "#0d5fd0", "#f4f4f4", "#1fa86a", "#ff8a1f"]); h = rs.uniform(.65, 1.1); w = rs.uniform(.36, .52); k = rs.integers(3)
            mm = mat("bt" + c, c, .3, coat=.6); zz = z + .07
            if k < 2:
                prim(f"g_b{z}{x:.2f}", "box", mm, loc=(x, YW - .5, zz + h / 2), size=(w, .34, h), bevel=.08, ol=.028)
                prim(f"g_bl{z}{x:.2f}", "box", mat("plate", "#f4f4f4", .5), loc=(x, YW - .675, zz + h * .45), size=(w * .7, .02, h * .4), bevel=0)
                prim(f"g_bc{z}{x:.2f}", "cyl", mat("rub", "#15161a"), loc=(x + w * .2, YW - .5, zz + h + .07), size=(.08, 0, .16), bevel=.02, ol=.02)
            else:
                prim(f"g_c{z}{x:.2f}", "cyl", mm, loc=(x, YW - .5, zz + h * .4), size=(w * .5, 0, h * .8), bevel=.03, ol=.028)
            x += w + rs.uniform(.10, .3)
    # herramientas en la pared
    st = mat("steel", "#cfd6de", .22, 1.)
    for i, x in enumerate((-8.4, -7.7)):
        curve_tube(f"g_tl{i}", [(x, YW - .15, 4.2), (x, YW - .15, 5.8)], .09, st if i else mat("redc", "#e01b22"), None)
        prim(f"g_tlh{i}", "cyl", st, loc=(x, YW - .15, 5.95), rot=(math.pi / 2, 0, 0), size=(.24, 0, .12), bevel=.03, ol=.03)
    # llantas apiladas, estañones, gaveta roja, lámparas
    for k in range(4):
        t = make_wheel(f"g_t{k}", None, (-7.3 + (k % 2) * .08, 4.6, .32 + k * .60), .95, .60, 1); t.parent.rotation_euler = (0, -math.pi / 2, 0)
    for x, y, c in ((-5.1, 5.6, BLU), (-4.0, 6.2, "#e3261c")):
        prim(f"g_d{x}", "cyl", mat("drum" + c, c, .35, .2, coat=.5), loc=(x, y, 1.05), size=(.68, 0, 2.1), bevel=.05, ol=.04)
        for z in (.7, 1.4):
            r = lathe(f"g_dr{x}{z}", [(.68, -.05), (.73, 0), (.68, .05)], ye, None, (x, y, z))
    cart = empty("g_cart", None, (-1.7, 6.0, 0)); rd = mat("redc2", "#d81e25", .32, .1, coat=.6)
    prim("g_cb", "box", rd, cart, (0, 0, 1.15), size=(1.9, 1.0, 1.8), bevel=.06, ol=.04)
    for k in range(4):
        prim(f"g_cd{k}", "box", mat("redd", "#b3151b", .35), cart, (0, -.51, .55 + k * .42), size=(1.7, .06, .34), bevel=.02); prim(f"g_ch{k}", "box", st, cart, (0, -.57, .62 + k * .42), size=(.9, .05, .05), bevel=.02)
    for i, (x, y) in enumerate(((-4.2, 1.5), (3.6, 2.0))):
        curve_tube(f"g_lc{i}", [(x, y, 9.2), (x, y, 14)], .03, dk, None)
        lathe(f"g_ls{i}", [(.12, .55), (.2, .5), (.85, 0), (.80, 0), (.15, .45)], ye, None, (x, y, 8.6)); prim(f"g_lb{i}", "sph", flat("bulb", "#fff0c4", 14.), loc=(x, y, 8.62), size=(.26, .26, .26))
    car, hood = make_car(); car.location = (4.4, 4.0, 0); car.rotation_euler = (0, 0, math.radians(-24)); car.scale = (1.12,) * 3
    area("k", (-5.5, -8, 8.5), (0, 0, 2.8), 1050, 3, "#ffe6c8"); area("sunl", (10, 12, 8), (0, 1, 1.5), 3400, 3.5, "#ff9a4d"); area("f", (7, -8, 3.5), (0, 0, 2.5), 300, 6, "#a9c8ff"); area("wl", (-3, 2.5, 11), (-3.5, 7.5, 4.5), 420, 4, "#ffd9a0")
    return dict(car=car, hood=hood)


# ================================================================== sala del motor
def gear(name, r, t, n, m, par, hole=.3):
    k = 8; a = []
    for i in range(n):
        for j, (u, rr) in enumerate(((0, .90), (.12, .90), (.22, 1.), (.5, 1.), (.6, .90), (.99, .90))):
            a.append(((i + u) / n * 2 * math.pi, rr * r))
    a = np.array(a); N = len(a); o = np.stack([a[:, 1] * np.cos(a[:, 0]), a[:, 1] * np.sin(a[:, 0])], -1); q = np.stack([r * hole * np.cos(a[:, 0]), r * hole * np.sin(a[:, 0])], -1)
    v = np.concatenate([np.c_[o, np.full(N, t / 2)], np.c_[q, np.full(N, t / 2)], np.c_[o, np.full(N, -t / 2)], np.c_[q, np.full(N, -t / 2)]])
    f = []
    for i in range(N):
        j = (i + 1) % N; f += [(i, j, N + j, N + i), (2 * N + i, 2 * N + j, j, i), (N + i, N + j, 3 * N + j, 3 * N + i)]
    ob = obj(name, mesh(name, v, np.array(f), m, smooth=False), par); return ob


def make_hall(A):
    world("#0b1f4e", "#24499a", .7, "#17357c")
    prim("h_floor", "plane", mat("hfloor", "#12305f", .16, .1, coat=.4, noise=.2, nscale=.5), size=(120, 120, 1))
    prim("h_ped", "cyl", mat("hped", "#e9eef5", .35, coat=.5), loc=(0, 4.5, -.32), size=(9.6, 0, .7), bevel=.08, seg=96); prim("h_ring", "cyl", flat("hring", "#ffd21a", 2.6), loc=(0, 4.5, -.12), size=(9.75, 0, .10), bevel=.02, seg=96)
    prim("h_ped2", "cyl", mat("blue", BLU), loc=(0, 4.5, -.5), size=(10.1, 0, .9), bevel=.08, seg=96)
    prim("h_wall", "plane", grad_mat("hwall", [(0, "#143c8c"), (.4, "#0f3278"), (1, "#081a45")], 0, 24, .8), loc=(0, 26, 14), rot=(math.pi / 2, 0, 0), size=(140, 50, 1))
    gears = []
    for i, (x, z, r, n, c, y, w) in enumerate(((-8.6, 12.5, 4.6, 18, "#1c56b4", 24, .10), (6.9, 16.2, 5.2, 20, "#184a9e", 24.4, -.09), (9.6, 7.2, 3.6, 14, "#ffc81a", 23.4, .13), (-9.6, 4.6, 3.0, 12, "#e3261c", 23.6, -.15), (0, 22, 3.4, 14, "#ffc81a", 23.2, .13))):
        e = empty(f"h_ge{i}", None, (x, y, z), (math.pi / 2, 0, 0)); g = gear(f"h_g{i}", r, .8, n, mat("gear" + c, c, .45, .2, coat=.3), e); gears.append((g, w))
    # plataforma hidráulica del mecánico
    pl = empty("h_lift"); ye, dk = mat("yel", YEL, .5), mat("frame", "#20304e", .5)
    prim("h_lp", "box", ye, pl, (0, 0, -.12), size=(3.3, 2.6, .24), bevel=.05, ol=.04); prim("h_lpb", "box", mat("rub", "#15161a"), pl, (0, -1.31, -.12), size=(3.1, .02, .10), bevel=0)
    arms = []
    for k in range(3):
        for sd in (-1, 1):
            for sl in (-1, 1):
                arms.append((k, sd * (1.02 if sl > 0 else .84), sl, prim(f"h_la{k}{sd}{sl}", "box", mat("frame2", "#5d7396", .4, .3), None, size=(2.8, .13, .20), bevel=.04, ol=.03)))
    prim("h_lb", "box", dk, None, (0, 0, .15), size=(3.0, 2.3, .3), bevel=.05, ol=.04).name = "h_lbase"
    area("k", (-9, -14, 15), (0, 0, 6), 5200, 5, "#ffe9cf"); area("r", (12, 9, 14), (0, 0, 6), 4200, 5, "#ff9d4a"); area("r2", (-12, 10, 10), (0, 1, 6), 2600, 5, "#4d8dff"); area("f", (12, -15, 6), (0, 0, 5), 1900, 9, "#b4d0ff")
    return dict(gears=gears, lift=pl, arms=arms, base=bpy.data.objects["h_lbase"])


# ================================================================== estación Gasotica
def make_station(A, font):
    world("#20408c", "#ffb884", .8, "#ff9a70")
    prim("s_floor", "plane", mat("asph", "#6f7079", .30, coat=.35, noise=.35, nscale=.9), size=(140, 140, 1))
    prim("s_sky", "plane", grad_mat("ssky", [(0, "#ffd79a"), (.16, "#ffa36a"), (.36, "#ee6f8c"), (.62, "#7a55bb"), (1, "#23398f")], 0, 34, 1.25), loc=(0, 60, 18), rot=(math.pi / 2, 0, 0), size=(160, 60, 1))
    prim("s_sun", "cyl", flat("sun", "#fff0b8", 3.0), loc=(-11.5, 59, 11.5), rot=(math.pi / 2, 0, 0), size=(3.4, 0, .1), bevel=0)
    ridge("s_r1", 56, 7.4, 2.4, 4, flat("rd1", "#b0588f", .9), 110); ridge("s_r2", 50, 4.6, 1.6, 9, flat("rd2", "#6b3d86", .8), 110); ridge("s_r3", 44, 2.4, .8, 12, flat("rd3", "#33296a", .7), 110)
    pg, pt = mat("palmg", "#1f7a4a", .6, emit=.12), mat("palmt", "#6a4326", .8)
    for i, (x, y, h, s) in enumerate(((-10.5, 14, 7, 1.5), (11, 16, 7.6, 1.5), (-13, 22, 8, 1.6), (14, 24, 8, 1.7), (8.2, 28, 7.5, 1.5))):
        palm(f"s_p{i}", (x, y, 0), h, pg, pt, i, s)
    # toldo como el de las estaciones: franja azul, línea amarilla, borde blanco; letras azules con canto amarillo
    CH, Y0 = 9.4, 5.2; bl, wh, ye = mat("canb", "#1560c8", .35, coat=.4), mat("canw", "#fbfbf6", .45), mat("yel", YEL, .5)
    prim("s_c1", "box", wh, loc=(0, Y0 + 6, CH + 1.45), size=(19, 12, 2.6), bevel=.05, ol=.06); prim("s_c2", "box", ye, loc=(0, Y0 + 6, CH + .22), size=(19.15, 12.15, .22), bevel=.03, ol=.04); prim("s_c3", "box", bl, loc=(0, Y0 + 6, CH - .10), size=(19.1, 12.1, .44), bevel=.03, ol=.05)
    prim("s_c4", "box", bl, loc=(0, Y0 + 6, CH + 2.85), size=(19.1, 12.1, .34), bevel=.03, ol=.05)
    prim("s_ceil", "plane", mat("ceil", "#f6f1e4", .6), loc=(0, Y0 + 6, CH - .33), size=(18.6, 11.6, 1))
    L = text("s_name", "GASOTICA", mat("letb", "#0f62d6", .25, coat=1., emit=.25), 2.15, .16, .03, None, (0, Y0 - .20, CH + 1.52), font=font, space=1.04); L2_ = text("s_name2", "GASOTICA", mat("lety", "#ffc81a", .4, emit=.35), 2.15, .10, .075, None, (.07, Y0 - .02, CH + 1.46), font=font, space=1.04)
    for x in (-6, -2, 2, 6):
        for y in (2.5, 7):
            prim(f"s_l{x}{y}", "box", flat("cl", "#fff6df", 7.), loc=(x, Y0 + y, CH - .36), size=(1.5, .7, .05), bevel=0)
    for x in (-6.4, 6.4):
        for y in (Y0 + 2.6, Y0 + 9):
            prim(f"s_co{x}{y}", "box", wh, loc=(x, y, CH / 2), size=(.95, .95, CH), bevel=.06, ol=.05); prim(f"s_cb{x}{y}", "box", bl, loc=(x, y, .9), size=(1.02, 1.02, 1.8), bevel=.06, ol=.04); prim(f"s_cy{x}{y}", "box", ye, loc=(x, y, 1.9), size=(1.04, 1.04, .2), bevel=.04)
        make_pump(f"s_pu{x}", (x * .62, Y0 + 3.0, 0), A)
        prim(f"s_isl{x}", "box", mat("curb", "#ffd21a", .6), loc=(x * .8, Y0 + 3, .12), size=(5.6, 2.2, .24), bevel=.08, ol=.04)
    # local de servicios al fondo
    prim("s_shop", "box", wh, loc=(0, Y0 + 15, 3), size=(26, 3, 6), bevel=.05); prim("s_shb", "box", bl, loc=(0, Y0 + 13.4, 5.2), size=(26.2, .3, 1.3), bevel=.05, ol=.05)
    for i, w in enumerate(("LLANTAS", "ACEITE", "FRENOS")):
        text(f"s_sv{i}", w, mat("canw", "#fbfbf6"), .85, .03, .01, None, ((i - 1) * 5.6, Y0 + 13.2, 5.2), font=font)
    prim("s_glow", "box", flat("shopw", "#ffcf85", .9), loc=(0, Y0 + 13.45, 2.2), size=(20, .1, 3.6), bevel=0)
    for i in range(6):
        prim(f"s_mul{i}", "box", bl, loc=(-10 + i * 4, Y0 + 13.3, 2.2), size=(.25, .2, 4), bevel=.03)
    for i in range(7):    # paso peatonal
        prim(f"s_z{i}", "box", mat("zeb", "#f4f1e6", .5), loc=(-9 + i * 3, -7.2, .012), size=(1.5, 3.4, .02), bevel=0)
    # banderines
    cs = [YEL, RED, "#1560c8", "#ffffff"]; k = 0
    for row, (y, z, sag) in enumerate(((Y0 - .6, CH - .5, 1.1), (Y0 - 1.2, CH + .1, 1.5))):
        pts = [(x, y, z - sag * (1 - (x / 9.5) ** 2)) for x in np.linspace(-9.5, 9.5, 24)]
        if row:
            continue
        curve_tube(f"s_bl{row}", pts, .025, mat("frame", "#20304e"), None)
        for x, yy, zz in pts[1:-1]:
            v = np.array([(-.30, 0, 0), (.30, 0, 0), (0, -.04, -.62)]); obj(f"s_fl{k}", mesh(f"s_fl{k}", v, np.array([(0, 1, 2)]), mat("flag" + cs[k % 4], cs[k % 4], .6, emit=.15), smooth=False), None, (x, yy, zz)); k += 1
    a, b = make_truck("A"), make_truck("B")
    rs = np.random.default_rng(5); C = []
    for i in range(110):
        c = [YEL, RED, "#2f8bff", "#ffffff", "#ff8a1f"][i % 5]
        o = prim(f"s_cf{i}", "box", mat("cf" + c, c, .5, emit=.35), size=(.16, .02, .26), bevel=0) if i < 5 else obj(f"s_cf{i}", bpy.data.objects[f"s_cf{i % 5}"].data); C.append((o, rs.uniform(-6.5, 6.5), rs.uniform(-6, 3), rs.uniform(0, 1), rs.uniform(2.6, 4.2), rs.uniform(0, 6), rs.uniform(2, 7)))
    gifts = []
    for i, (c1, c2, s) in enumerate(((RED, YEL, .95), (BLU, YEL, .8), (YEL, RED, .7), ("#1fa86a", "#ffffff", .85))):
        e = empty(f"s_g{i}"); e.scale = (s,) * 3; m1, m2 = mat("g1" + c1, c1, .4, coat=.6), mat("g2" + c2, c2, .35, coat=.6)
        prim(f"s_ga{i}", "box", m1, e, (0, 0, .55), size=(1.2, 1.2, 1.1), bevel=.05, ol=.04); prim(f"s_gb{i}", "box", m1, e, (0, 0, 1.18), size=(1.36, 1.36, .28), bevel=.05, ol=.04)
        prim(f"s_gc{i}", "box", m2, e, (0, 0, .62), size=(.26, 1.24, 1.42), bevel=.02); prim(f"s_gd{i}", "box", m2, e, (0, 0, .62), size=(1.24, .26, 1.42), bevel=.02); prim(f"s_ge{i}", "box", m2, e, (0, -.05, 1.19), size=(.28, 1.42, .30), bevel=.02); prim(f"s_gf{i}", "box", m2, e, (0, 0, 1.19), size=(1.42, .28, .30), bevel=.02)
        for sd in (-1, 1):
            curve_tube(f"s_gl{i}{sd}", [(0, 0, 1.34), (sd * .42, 0, 1.80), (sd * .55, 0, 1.52), (0, 0, 1.36)], .09, m2, e)
        gifts.append(e)
    area("k", (-8, -14, 11), (0, 0, 2.5), 3600, 4.5, "#ffe9cf"); area("r", (12, 14, 9), (0, 2, 2), 3400, 4, "#ff9d4a"); area("f", (10, -14, 5), (0, 0, 2.5), 1200, 8, "#a9c8ff"); area("cn", (0, 8.5, 8.6), (0, 6, 0), 900, 8, "#fff1d2"); area("cf", (0, -2.5, 7), (0, 5, 11), 900, 5, "#fff1d2")
    return dict(trucks=(a, b), conf=C, gifts=gifts)


def make_pump(n, loc, A):
    e = empty(n, None, loc); bl, wh, st, rb = mat("canb", "#1560c8"), mat("canw", "#fbfbf6"), mat("steel", "#cfd6de"), mat("rub", "#15161a")
    prim(n + "b", "box", bl, e, (0, 0, 1.9), size=(1.7, 1.0, 3.4), bevel=.12, ol=.045); prim(n + "w", "box", wh, e, (0, -.48, 2.45), size=(1.4, .10, 1.7), bevel=.05); prim(n + "s", "box", flat("scr", "#9ff0d8", 1.6), e, (0, -.55, 2.85), size=(1.0, .04, .5), bevel=.02)
    prim(n + "t", "box", mat("yel", YEL), e, (0, 0, 3.72), size=(1.8, 1.1, .3), bevel=.08, ol=.04)
    d = prim(n + "l", "plane", img_mat("logo", A / "logo-gasotica-circular.png", .4), e, (0, -.56, 2.1), (math.pi / 2, 0, 0), size=(.8, .8, 1))
    for i, c in enumerate(("#e3261c", "#1fa86a")):
        sd = -1 if i == 0 else 1; m = mat("noz" + c, c, .35, coat=.5)
        prim(f"{n}n{i}", "box", m, e, (sd * .98, -.1, 2.35), (0, sd * .35, 0), size=(.20, .22, .55), bevel=.06, ol=.03)
        curve_tube(f"{n}h{i}", [(sd * .98, -.1, 2.1), (sd * 1.45, -.3, 1.2), (sd * 1.2, -.2, .55), (sd * .8, 0, .7)], .06, rb, e)
    return e


def path_mask(d, n, K):
    """Rasteriza un path SVG (M, L, C, Z absolutos) con regla par-impar"""
    import re
    from PIL import Image, ImageDraw
    tok = re.findall(r"[MLCZ]|-?\d*\.?\d+", d); i = 0; subs, cur, pt, cmd = [], [], None, None
    def num(k):
        nonlocal i
        v = [float(x) for x in tok[i:i + k]]; i += k
        return v
    while i < len(tok):
        if tok[i] in "MLCZ":
            cmd = tok[i]; i += 1
            if cmd == "Z":
                subs.append(cur); cur = []; continue
        if cmd == "M":
            if cur:
                subs.append(cur)
            pt = num(2); cur = [pt]; cmd = "L"
        elif cmd == "L":
            pt = num(2); cur.append(pt)
        elif cmd == "C":
            v = num(6); p = [np.array(pt), np.array(v[:2]), np.array(v[2:4]), np.array(v[4:])]
            for t in (.25, .5, .75, 1.):
                cur.append(list((1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]))
            pt = v[4:]
    if cur:
        subs.append(cur)
    M = np.zeros((n * K, n * K), bool)
    for q in subs:
        if len(q) > 2:
            im = Image.new("1", (n * K, n * K)); ImageDraw.Draw(im).polygon([(x * K, y * K) for x, y in q], fill=1); M ^= np.array(im)
    return M


# ================================================================== logo 3D (mismas piezas vectoriales de data/logo.json)
def make_logo(J, tmp):
    world("#0d3a86", "#0a2a66", .9, "#1a55b0")
    C = J["colors"]; S = 1 / 100; root = empty("logo"); P = {}
    bm, rm, ym = mat("lgb", C["blue"], .28, coat=1.), mat("lgr", C["red"], .28, coat=1.), mat("lgy", C["yellow"], .30, coat=1.)
    def disc(n, c, z, h, m):
        e = empty("lg_" + n, root, ((c[0] - 375.5) * S, -z, (375.5 - c[1]) * S)); prim("lgd_" + n, "cyl", m, e, (0, 0, 0), (math.pi / 2, 0, 0), size=(c[2] * S, 0, h), bevel=.05, seg=128); P[n] = e
    c = J["circles"]; disc("blue", c["blue"], 0, .34, bm); disc("red", c["red"], .16, .26, rm); disc("yellow", c["yellow"], .30, .22, ym)

    def svg(n, d, z, ext, m, org, bev=.02, ol=0.):
        """Pieza del logo: contorno vectorial -> campo de distancia -> relieve con cantos redondeados"""
        from scipy.ndimage import distance_transform_edt, map_coordinates
        K = 2; mask = path_mask(d, 751, K); sd = (distance_transform_edt(~mask) - distance_transform_edt(mask)) / K * S
        ys, xs = np.nonzero(mask); x0, x1, y0, y1 = xs.min() / K, xs.max() / K, ys.min() / K, ys.max() / K
        fn = lambda p: smax(map_coordinates(sd, [np.clip((org[1] - p[..., 2] / S) * K, 0, 751 * K - 1), np.clip((p[..., 0] / S + org[0]) * K, 0, 751 * K - 1)], order=1), np.abs(p[..., 1]) - ext, bev * 2)
        e = empty("lg_" + n, root, ((org[0] - 375.5) * S, -z, (375.5 - org[1]) * S)); P[n] = e
        sculpt("lgm_" + n, fn, ((x0 - org[0]) * S - .06, -ext - .04, (org[1] - y1) * S - .06), ((x1 - org[0]) * S + .06, ext + .04, (org[1] - y0) * S + .06), .022, m, e, ol, ne=.012)
        return e
    N = J["nozzle"]; dk, gr, wh = mat("lgdk", C["dark"], .4), mat("lgg", C["gray"], .25, .6), mat("lgw", "#ffffff", .35)
    no = (568, 252)
    svg("sil", N["sil"], .44, .03, dk, no); svg("ngray", N["gray"], .50, .05, gr, no); svg("nbody", N["body"], .54, .07, bm, no); svg("nwhite", N["white"], .62, .05, wh, no)
    g0 = J["gas"][0]["bbox"]; svg("halo", J["halo"], .62, .04, ym, (g0[0] + g0[2] / 2, g0[1] + g0[3] / 2))
    for k, g in enumerate(J["gas"]):
        b = g["bbox"]; svg(f"L{k}", g["d"], .74, .10, bm, (b[0] + b[2] / 2, b[1] + (b[3] if k else b[3] / 2)), .016)
    for k, g in enumerate(J["grupo"]):
        b = g["bbox"]; svg(f"P{k}", g["d"], .66, .07, bm, (b[0] + b[2] / 2, b[1] + b[3] / 2))
    # fondo: rayos y piso de luz
    rays = empty("lg_rays", None, (0, 7, 0)); rm_ = flat("ray", "#2f7bea", .55); prim("lg_bg", "plane", flat("lbg", "#0d3f93", .55), loc=(0, 7.6, 0), rot=(math.pi / 2, 0, 0), size=(80, 80, 1))
    for k in range(14):
        a = 2 * math.pi * k / 14; w = .11; v = np.array([(0, 0, 0), (30 * math.cos(a - w), 0, 30 * math.sin(a - w)), (30 * math.cos(a + w), 0, 30 * math.sin(a + w))]); obj(f"lg_ray{k}", mesh(f"lg_ray{k}", v, np.array([(0, 1, 2)]), rm_, smooth=False), rays)
    drop = lathe("lg_drop", [(0, -.16)] + [(.16 * math.sin(t) * (1 if t < 1.7 else .9), -.16 * math.cos(t) + (0 if t < 1.7 else .12 * (t - 1.7))) for t in np.linspace(.2, 2.9, 14)] + [(0, .36)], bm, root); P["drop"] = drop
    area("k", (-7, -12, 9), (0, 0, 0), 2400, 4, "#fff2e0"); area("r", (9, 4, 7), (0, 0, 0), 1500, 3, "#ffb066"); area("f", (8, -12, -3), (0, 0, 0), 700, 8, "#b4d0ff"); area("strip", (-3, -9, 6), (0, 0, 0), 500, .6, "#ffffff", size_y=8)
    return dict(root=root, P=P, rays=rays)

