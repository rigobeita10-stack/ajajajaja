"""Motor de 4 cilindros en corte, en 3D: bloque, culata, válvulas, pistones, bielas, cigüeñal, bujía, gases y fuego."""
from lib import *
R, LR = 1.30, 3.60         # radio del cigüeñal y largo de biela (mismas proporciones de la v2)
BORE = 1.42                # radio del cilindro
CZ = 2.45                  # altura del eje del cigüeñal
ZD = CZ + 2 * R + 0        # referencia
PIN_TDC = CZ + R + LR
CROWN = .78                # corona sobre el bulón
DECK = PIN_TDC + CROWN + .28   # techo de la cámara
PITCH = 3.5                # distancia entre cilindros (eje y)
CUT = -.0                  # plano de corte del cilindro 1
WALL = .34
VX = .66                   # separación de válvulas


def kin(deg):
    a = math.radians(deg); s, c = math.sin(a), math.cos(a)
    pin = CZ + R * c + math.sqrt(LR * LR - (R * s) ** 2)
    return V(R * s, 0, CZ + R * c), pin, math.asin(R * s / LR)


PH = [0, 540, 180, 360]    # desfase del ciclo: orden 1-3-4-2


class Engine:
    def __init__(s, assets, loc=(0, 0, 0), scale=1.):
        s.root = empty("engine", None, loc); s.root.scale = (scale,) * 3; E = s.root
        iron = mat("iron", "#5f6a76", .42, .85, bump=.25, bscale=18, noise=.25, nscale=2)
        alu = mat("alu", "#b9c1ca", .3, .95, bump=.12, bscale=25)
        steel = mat("steel", "#cfd6de", .22, 1.); dark = mat("darkst", "#2a2f37", .35, .9)
        cutr = mat("cutred", "#e3261c", .42, coat=.5); cuty = mat("cutyel", "#ffc815", .42, coat=.5)
        brass = mat("brass", "#d79a2b", .28, 1.); cop = mat("copper", "#c9683a", .3, 1.)
        s.rear = empty("eng_rear", E)          # cilindros 2-4: se levantan en la toma del cigüeñal
        y0, y1 = CUT, PITCH * .5
        # ---------- bloque (cilindro 1, cortado) y camisa
        def block(p, a=y0, b=y1):
            x, y, z = p[..., 0], p[..., 1], p[..., 2]; m = (a + b) / 2; h = (b - a) / 2
            d = box(p, (0, m, (CZ + 1.35 + DECK) / 2), (BORE + WALL + .42, h, (DECK - CZ - 1.35) / 2), .06)
            d = smin(d, box(p, (0, m, CZ + .1), (BORE + WALL + .62, h, 1.62), .30), .25)
            for k in range(6):      # aletas / nervios
                d = np.minimum(d, box(p, (0, m, CZ + 2.6 + k * .5), (BORE + WALL + .62, h, .09), .04))
            return d

        def bores(p, cs=(0,)):
            q = 1e9
            for c in cs:
                q = np.minimum(q, np.maximum(np.hypot(p[..., 0], p[..., 1] - c) - BORE, -(p[..., 2] - CZ - 1.2)))
                q = np.minimum(q, cyl(p, (0, c, CZ), 1, BORE + .45, PITCH * .42, .1))
                for sd in (-1, 1):  # camisas de agua
                    q = np.minimum(q, box(p, (sd * (BORE + .47), c, DECK - 1.65), (.15, 1.0, 1.25), .1))
            return q
        fn = lambda p: smax(block(p), -bores(p), .02)
        s.block = sculpt("eng_block", fn, (-2.6, y0 - .1, .6), (2.6, y1 + .1, DECK + .1), .05, None, E, .045,
                         classify=lambda c, n: ((n[:, 1] < -.8) & (c[:, 1] < y0 + .05)).astype(int), mats=[iron, cutr])
        lin = lathe("eng_liner", [(BORE, CZ + 1.25), (BORE + .10, CZ + 1.25), (BORE + .10, DECK), (BORE, DECK)], steel, E, a0=0, a1=math.pi, seg=48)
        for sd in (-1, 1):
            prim(f"eng_lcut{sd}", "box", cuty, E, (sd * (BORE + .05), CUT - .012, (CZ + 1.25 + DECK) / 2), size=(.10, .03, DECK - CZ - 1.25), bevel=0)
        lathe("eng_liner_in", [(BORE - .005, CZ + 1.3), (BORE - .005, DECK)], mat("bore", "#8d97a3", .25, .95), E, a0=0, a1=math.pi, seg=48)
        # bloque trasero (2-4)
        ya, yb = y1 + .02, PITCH * 3.5; fr = lambda p: block(p, ya, yb)
        sculpt("eng_block2", fr, (-2.6, ya - .1, .6), (2.6, yb + .1, DECK + .1), .11, iron, s.rear, .045)
        # ---------- culata con lumbreras (cilindro 1)
        HZ = DECK + 1.35

        def port(p, sd):
            q = 1e9; pts = [V(sd * VX, 0, DECK - .1), V(sd * VX, .0, DECK + .30), V(sd * (VX + .42), 0, DECK + .66), V(sd * 2.7, 0, DECK + .80)]
            for a, b in zip(pts, pts[1:]):
                q = smin(q, cap(p, a, b, .36, .36), .08) if not np.isscalar(q) else cap(p, a, b, .36, .36)
            return q

        def head(p):
            m, h = (y0 + y1) / 2, (y1 - y0) / 2
            d = box(p, (0, m, (DECK + HZ) / 2), (BORE + WALL + .42, h, (HZ - DECK) / 2), .08)
            d = smin(d, cap(p, (-3.0, m, DECK + .80), (3.0, m, DECK + .80), .56), .12)
            d = smax(d, -(p[..., 1] - y0), .01)
            c = ell(p, (0, 0, DECK - .02), (BORE - .02, BORE - .02, .52))
            q = np.minimum(np.minimum(port(p, -1), port(p, 1)), c)
            q = np.minimum(q, np.hypot(p[..., 0], p[..., 1]) - .19)
            return smax(d, -q, .02)
        s.head = sculpt("eng_head", head, (-3.7, y0 - .1, DECK - .1), (3.7, y1 + .15, HZ + .1), .06, None, E, .045,
                        classify=lambda c, n: ((n[:, 1] < -.8) & (c[:, 1] < y0 + .05)).astype(int), mats=[alu, cuty])
        hr = lambda p: box(p, (0, (ya + yb) / 2, (DECK + HZ) / 2), (BORE + WALL + .42, (yb - ya) / 2, (HZ - DECK) / 2), .08)
        sculpt("eng_head2", hr, (-2.6, ya - .1, DECK - .1), (2.6, yb + .1, HZ + .1), .11, alu, s.rear, .045)
        # tapa de válvulas azul con el logo
        cov = lambda p: box(p, (0, (ya + yb) / 2, HZ + .52), (1.75, (yb - ya) / 2 - .05, .56), .3)
        sculpt("eng_cover", cov, (-2.2, ya - .1, HZ - .2), (2.2, yb + .1, HZ + 1.3), .09, mat("covblue", "#0d5fd0", .3, .2, coat=1.), s.rear, .045)
        # tubos de admisión (izquierda) y escape (derecha)
        s.pipeI = curve_tube("eng_pipeI", [(-3.5, .55, DECK + .8), (-4.3, .55, DECK + .95), (-4.9, .5, DECK + 1.7), (-5.0, .4, DECK + 2.7)], .62, alu, E, 16)
        s.pipeE = curve_tube("eng_pipeE", [(3.5, .55, DECK + .8), (4.4, .55, DECK + .62), (4.75, .4, DECK - .6), (4.75, .2, DECK - 2.4), (5.2, -.5, DECK - 3.4)], .55, cop, E, 16)
        prim("eng_pipeEtip", "cyl", mat("hole", "#050507", .9), E, (5.30, -.70, DECK - 3.55), (math.radians(128), 0, math.radians(26)), size=(.46, 0, .12), bevel=0)
        for sd, pm in ((-1, alu), (1, cop)):
            prim(f"eng_flange{sd}", "cyl", steel, E, (sd * 3.45, .55, DECK + .8), (0, math.pi / 2, 0), size=(.82, 0, .2), bevel=.04, ol=.035)
        # ---------- cárter y base
        pan = lambda p: smax(box(p, (0, PITCH * 1.5 - .0, .95), (2.05, PITCH * 2, .62), .35), -(p[..., 1] - y0 + .0), .02)
        pan2 = lambda p: smax(pan(p), -box(p, (0, PITCH * 1.5, 1.35), (1.85, PITCH * 1.95, .7), .25), .02)
        sculpt("eng_pan", pan2, (-2.3, -.2, .2), (2.3, PITCH * 3.6, 1.7), .10, None, E, .045,
               classify=lambda c, n: ((n[:, 1] < -.8) & (c[:, 1] < y0 + .06)).astype(int), mats=[dark, cutr])
        oil = prim("eng_oil", "box", mat("oil", "#c77a12", .08, coat=1.), E, (0, PITCH * 1.75 + .01, .72), size=(3.75, PITCH * 3.5, .36), bevel=.02)
        # ---------- piezas móviles
        s.cyl = []
        for i in range(4):
            y = i * PITCH; full = i > 0; g = {}
            half = dict(a0=0, a1=2 * math.pi)
            r = BORE - .025
            g["pis"] = empty(f"pis{i}", E, (0, y, 0))
            prof = [(0, .62), (r - .25, .62), (r - .18, .78), (r, .78), (r, .66), (r - .07, .66), (r - .07, .56), (r, .56), (r, .46), (r - .07, .46), (r - .07, .36), (r, .36), (r, .26), (r - .07, .26), (r - .07, .18), (r, .18), (r, -.62), (r - .14, -.62), (r - .14, .1), (0, .25)]
            lathe(f"pis{i}m", prof, alu, g["pis"], seg=72)
            for z in (.61, .41, .22):
                lathe(f"ring{i}{z}", [(r + .012, z - .042), (r + .012, z + .042), (r - .08, z + .042), (r - .08, z - .042), (r + .012, z - .042)], dark, g["pis"], seg=72)
            prim(f"pinb{i}", "cyl", steel, g["pis"], (0, 0, 0), (math.pi / 2, 0, 0), size=(.30, 0, 2 * r + .02), bevel=.03)
            prim(f"pinh{i}", "cyl", mat("hole", "#050507", .9), g["pis"], (0, -r - .012, 0), (math.pi / 2, 0, 0), size=(.17, 0, .02), bevel=0)

            def rodf(p):   # biela con perfil en I; origen en el bulón, hacia -z
                d = smin(cyl(p, (0, 0, 0), 1, .50, .28, .05), cyl(p, (0, 0, -LR), 1, .80, .30, .05), .12)
                w = .24 + .12 * np.clip(-p[..., 2] / LR, 0, 1)
                b = np.maximum(np.maximum(np.abs(p[..., 0]) - w, np.abs(p[..., 1]) - .2), np.abs(p[..., 2] + LR / 2) - LR / 2 + .2) - .02
                d = smin(d, b, .22)
                gr = np.maximum(np.maximum(np.abs(p[..., 0]) - w + .13, .1 - np.abs(p[..., 1])), np.abs(p[..., 2] + LR / 2 - .06) - LR / 2 + .95)
                d = smax(d, -gr, .05)
                for sx in (-1, 1):
                    d = smin(d, box(p, (sx * .82, 0, -LR), (.13, .22, .34), .05), .05)
                d = smax(d, -(np.hypot(p[..., 0], p[..., 2]) - .30), .02)
                return smax(d, -(np.hypot(p[..., 0], p[..., 2] + LR) - .52), .02)
            if i == 0:
                s.rodm = sculpt("rod0", rodf, (-1.1, -.4, -LR - 1), (1.1, .4, .7), .045, mat("rodst", "#aeb8c4", .26, 1.), E, .04)
                g["rod"] = s.rodm
            else:
                o = obj(f"rod{i}", s.rodm.data, E); o2 = obj(f"rod{i}_ink", bpy.data.objects["rod0_ink"].data, o); cam_only(o2); g["rod"] = o
            for sx in (-1, 1):
                prim(f"rbolt{i}{sx}", "cyl", brass, g["rod"], (sx * .82, 0, -LR - .38), size=(.09, 0, .16), bevel=.02, seg=6)
            # cigüeñal: contrapesos y muñequilla
            def web(p):
                d = smin(cyl(p, (0, 0, 0), 1, .62, .17, .05), cyl(p, (0, 0, R), 1, .60, .17, .05), .35)
                c = smax(cyl(p, (0, 0, 0), 1, 1.62, .17, .05), p[..., 2] + .12 - .25 * np.abs(p[..., 0]), .08)
                return smin(d, c, .15)
            g["crk"] = empty(f"crk{i}", E, (0, y, CZ))
            for j, dy in enumerate((-.52, .52)):
                if i == 0 and j == 0:
                    s.webm = sculpt("web", web, (-1.8, -.25, -1.8), (1.8, .25, 2.1), .05, mat("crank", "#8a95a2", .28, 1.), g["crk"], .04, loc=(0, dy, 0))
                else:
                    o = obj(f"web{i}{j}", s.webm.data, g["crk"], (0, dy, 0)); cam_only(obj(f"web{i}{j}_ink", bpy.data.objects["web_ink"].data, o))
            prim(f"cpin{i}", "cyl", steel, g["crk"], (0, 0, R), (math.pi / 2, 0, 0), size=(.50, 0, .9), bevel=.02)
            prim(f"cmain{i}", "cyl", steel, g["crk"], (0, PITCH / 2, 0), (math.pi / 2, 0, 0), size=(.44, 0, PITCH - 1.3), bevel=.02)
            s.cyl.append(g)
        # la cabeza del cigüeñal con tuerca y el volante de inercia atrás
        prim("cnose", "cyl", steel, s.cyl[0]["crk"], (0, -.86, 0), (math.pi / 2, 0, 0), size=(.34, 0, .4), bevel=.04, ol=.03)
        prim("cnut", "cyl", brass, s.cyl[0]["crk"], (0, -1.1, 0), (math.pi / 2, 0, 0), size=(.26, 0, .16), bevel=.03, seg=6, ol=.03)
        prim("cdot", "cyl", mat("cutred", "#e3261c"), s.cyl[0]["crk"], (0, -.74, R), (math.pi / 2, 0, 0), size=(.22, 0, .06), bevel=.02)
        fw = prim("flyw", "cyl", dark, s.cyl[3]["crk"], (0, 2.35, 0), (math.pi / 2, 0, 0), size=(2.5, 0, .45), bevel=.06, seg=96, ol=.045)
        for k in range(40):
            a = 2 * math.pi * k / 40; prim(f"ft{k}", "box", steel, s.cyl[3]["crk"], (2.53 * math.cos(a), 2.35, 2.53 * math.sin(a)), (0, -a, 0), size=(.18, .4, .2), bevel=.03)
        # ---------- válvulas, resortes y bujía
        s.valve = {}
        for nm, sd in (("in", -1), ("ex", 1)):
            e = empty("valve_" + nm, E, (sd * VX, 0, 0)); zt = DECK + .28
            lathe("vm_" + nm, [(0, 0), (.44, 0), (.46, .05), (.36, .13), (.13, .34), (.075, .55), (.075, 2.35), (0, 2.35)], steel if sd < 0 else mat("vex", "#c98d6b", .28, 1.), e, (0, -.02, zt - .02), seg=48)
            prim("vr_" + nm, "cyl", brass, e, (0, -.02, zt + 2.2), size=(.33, 0, .1), bevel=.03, ol=.025)
            pts = [(.27 * math.cos(t), -.02 + .27 * math.sin(t), t / (2 * math.pi * 5)) for t in np.linspace(0, 2 * math.pi * 5, 90)]
            sp = curve_tube("vs_" + nm, pts, .05, mat("spring", "#ffc62b" if sd < 0 else "#ff7a3c", .3, .7), E, kind="POLY"); sp.location = (sd * VX, 0, HZ)
            s.valve[nm] = (e, sp)
        s.HZ = HZ; s.vtop = zt + 2.15
        s.plug = empty("plug", E, (0, -.02, DECK + .40)); make_plug(s.plug, .62)
        # ---------- gas, chispa, fuego
        s.gas = lathe("gas", [(0, 0), (BORE - .03, 0), (BORE - .03, 1), (0, 1)], gas_mat(), E, seg=64, a0=0, a1=math.pi)
        s.gm = _gas_nodes; cam_only(s.gas); s.gas.location = (0, .02, 0)
        s.parts = Swarm("mix", 150, [mat("dropb", "#38c6ff", .15, emit=.8, coat=1.), mat("dropy", "#ffd21a", .15, emit=.7, coat=1.)], E, .085)
        s.flame = Swarm("flame", 60, FIRE(), E, .46)
        s.smoke = Swarm("smoke", 46, [mat("smk", "#8b8d98", .9, emit=.05), mat("smk2", "#b4b6c0", .9, emit=.05)], E, .30, ol=.035)
        s.light = point("firelight", (0, -.9, DECK - .8), 0, .5, "#ff8a2a", E)
        s.spark = empty("spark", E, (.05, -.16, DECK + .22)); rs = np.random.default_rng(8)
        wm, bm = mat("sparkw", "#000000", 1., emit=1.4, ecol="#f4fdff"), mat("sparkb", "#000000", 1., emit=1.1, ecol="#19b4ff"); s.bolts = []
        for v in range(3):                      # 3 destellos en estrella que se alternan (blanco con borde celeste)
            g = empty(f"boltg{v}", s.spark); s.bolts.append(g); n = 9; r = [rs.uniform(.50, .78) if i % 2 else rs.uniform(.36, .52) for i in range(n)]; a0 = v * .23
            for nm, y, k, ri, m_ in (("w", -.12, .72, .13, wm), ("b", -.06, 1., .22, bm)):
                P_ = [(0, y, 0)]
                for i in range(n):
                    a1, a2 = a0 + 2 * math.pi * i / n, a0 + 2 * math.pi * (i + .5) / n; P_ += [(r[i] * k * math.cos(a1), y, r[i] * k * math.sin(a1)), (ri * math.cos(a2), y, ri * math.sin(a2))]
                obj(f"bolt{v}{nm}", mesh(f"bolt{v}{nm}", P_, [(0, 1 + i, 1 + (i + 1) % (2 * n)) for i in range(2 * n)], m_, False), g)

    # ------------------------------------------------------------------ estado
    def apply(s, S):
        """S: th (ángulo en grados, 0 = PMS inicio de admisión), vin, vex (0-1), gas(color, alfa, emisión), fire 0-1, spark 0-1, mix/smoke = funciones de partículas"""
        th = S["th"]
        for i, g in enumerate(s.cyl):
            pinp, pin, al = kin(th + (0, 180, 180, 0)[i]); y = i * PITCH
            g["pis"].location = (0, y, pin); g["rod"].location = (0, y, pin); g["rod"].rotation_euler = (0, -al, 0)
            g["crk"].rotation_euler = (0, math.radians(th + (0, 180, 180, 0)[i]), 0)
        _, pin, _ = kin(th); top = pin + CROWN
        for nm in ("in", "ex"):
            e, sp = s.valve[nm]; o = S["v" + nm] * .42; e.location.z = -o; sp.scale = (1, 1, s.vtop - o - s.HZ)
        z1 = DECK + .02
        col, a, em = S["gas"]; s.gas.location.z = top; s.gas.scale = (1, 1, max(z1 - top, .02)); set_vis(s.gas, a > .01)
        s.gm["col"].default_value = (*col, 1); s.gm["a"].default_value = a; s.gm["em"].default_value = (*col, 1); s.gm["es"].default_value = em
        f = S["fire"]; s.light.data.energy = 2600 * f * (s.root.scale[0] ** 2); s.light.location.z = (top + z1) / 2
        sp = S["spark"]; set_vis(s.spark, sp > .02); s.spark.scale = (.4 + 1.1 * sp,) * 3; v = int(S.get("srot", 0)) % 3; [set_vis(g, sp > .02 and i == v) for i, g in enumerate(s.bolts)]
        s.parts.set(S["mix"]); s.flame.set(S["flame"]); s.smoke.set(S["smoke"])
        s.rear.location = (0, 0, S.get("lift", 0)); set_vis(s.rear, S.get("lift", 0) < 13)
        return top


_gas_nodes = {}


def gas_mat():
    m = bpy.data.materials.new("gas"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); mx = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    _gas_nodes.update(col=em.inputs[0], a=mx.inputs[0], em=tr.inputs[0], es=em.inputs[1])
    return m


def FIRE():
    """Fuego de caricatura: emisión con centro amarillo y borde rojo (las bolas se funden en una sola llamarada)"""
    out = []
    for n, cs in (("fl1", ("#ffb01c", "#ff7a00", "#f23c00", "#c81800")), ("fl2", ("#ffe15a", "#ffb01c", "#ff6a00", "#ea2c00")), ("fl3", ("#fff3a8", "#ffdd45", "#ff9a10", "#ff4a00"))):
        m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission"); r = nt.nodes.new("ShaderNodeValToRGB"); w = nt.nodes.new("ShaderNodeLayerWeight"); w.inputs[0].default_value = .35
        nt.links.new(w.outputs["Facing"], r.inputs[0]); nt.links.new(r.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); e.inputs[1].default_value = 1.
        el = r.color_ramp.elements; el[0].color = (*hexc(cs[0]), 1); el[1].color = (*hexc(cs[3]), 1); el[1].position = .92
        for p, c in ((.22, cs[1]), (.55, cs[2])):
            q = el.new(p); q.color = (*hexc(c), 1)
        out.append(m)
    return out


class Swarm:
    """Enjambre de bolitas (gotas, llamas, humo). set([(x,y,z,escala), ...])"""
    def __init__(s, name, n, mats, parent, r, ol=0.):
        s.o = []; base = [prim(f"{name}_b{i}", "ico", m, parent, (0, 0, -50), size=(r, r, r), ol=ol, sub=3 if r > .2 else 2) for i, m in enumerate(mats)]
        for i in range(n):
            b = base[i % len(mats)]
            if i < len(mats):
                s.o.append(b); continue
            o = obj(f"{name}{i}", b.data, parent)
            for c in b.children:
                cam_only(obj(f"{name}{i}_ink", c.data, o))
            s.o.append(o)

    def set(s, P):
        for i, o in enumerate(s.o):
            on = i < len(P) and P[i][3] > .02; set_vis(o, on)
            if on:
                o.location = P[i][:3]; o.scale = (P[i][3],) * 3


def make_plug(par, k=1.):
    """Bujía: electrodo abajo (z=0), sube"""
    cer = mat("ceramic", "#fbfbf7", .12, coat=1.); st = mat("steel", "#cfd6de", .22, 1.); br = mat("brass", "#d79a2b", .28, 1.)
    g = empty("plugm", par); g.scale = (k,) * 3
    lathe("pl_thr", [(0, 0)] + [(.27 + (.035 if j % 2 else 0), .02 + j * .045) for j in range(17)] + [(.24, .78)], st, g, seg=40)
    prim("pl_hex", "cyl", st, g, (0, 0, .98), size=(.46, 0, .34), bevel=.05, seg=6, ol=.03)
    lathe("pl_shell", [(.36, .78), (.38, .82), (.38, .84)], st, g)
    lathe("pl_cer", [(.34, 1.12), (.34, 1.25), (.27, 1.33), (.27, 1.42), (.30, 1.46), (.27, 1.5), (.27, 1.56), (.30, 1.6), (.27, 1.64), (.27, 1.70), (.30, 1.74), (.27, 1.78), (.24, 2.15), (.16, 2.22), (0, 2.22)], cer, g)
    lathe("pl_band", [(.262, 1.88), (.268, 1.90), (.262, 2.02), (.25, 2.03)], mat("blue", "#0d5fd0"), g)
    prim("pl_term", "cyl", br, g, (0, 0, 2.32), size=(.12, 0, .24), bevel=.03)
    prim("pl_c", "cyl", br, g, (0, 0, -.05), size=(.055, 0, .16), bevel=.01)
    curve_tube("pl_g", [(.22, 0, .02), (.22, 0, -.14), (.17, 0, -.20), (-.03, 0, -.20)], .04, st, g)
    return g
