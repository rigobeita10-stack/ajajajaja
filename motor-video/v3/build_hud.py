"""Textos en pantalla (HyperFrames transparente), subtítulos palabra por palabra (libass) y marcas de efectos.

Lee bl/timeline.py: las etiquetas quedan pegadas a las piezas 3D porque usan la misma cámara que el render.
Escribe hud/index.html, build/captions.ass y build/cues.json.
"""
import sys, json, math, re
from pathlib import Path
P = Path(__file__).resolve().parent; sys.path.insert(0, str(P / "bl"))
import timeline as T
from timeline import W, WE, S, E, L, DUR, norm
NAVY, BLUE, YEL, RED, ORANGE, SKY = "#0a1f44", "#016ed7", "#ffe600", "#ee1400", "#ff7a14", "#5cc8ff"
FPS = T.FPS; js, CUES, H, ANCH = [], [], [], []; A = js.append
cue = lambda t, kind, gain=1.: CUES.append({"t": round(t, 3), "kind": kind, "gain": gain})


def el(id_, t0, t1, html, cls="", style="", inn="pop", rot=0, out=.14):
    """Elemento con entrada y salida propias. inn: pop | slam | up | left | right | none"""
    H.append(f'<div id="{id_}" class="e {cls}" style="{style}"><div id="{id_}i" class="ei">{html}</div></div>')
    A(f'tl.set("#{id_}", {{visibility:"visible"}}, {max(t0, 0):.3f}); tl.set("#{id_}", {{visibility:"hidden"}}, {t1:.3f});')
    fr = {"pop": f'{{scale:0, rotation:{rot - 14}}}', "slam": f'{{scale:2.5, opacity:0, rotation:{rot - 9}}}', "up": f'{{y:70, opacity:0, rotation:{rot}}}', "left": f'{{x:-1100, rotation:{rot}}}', "right": f'{{x:1100, rotation:{rot}}}'}
    if inn != "none":
        ez = {"pop": ("back.out(2.2)", .38), "slam": ("back.out(1.6)", .32), "up": ("power3.out", .28), "left": ("power3.out", .42), "right": ("power3.out", .42)}[inn]
        A(f'tl.fromTo("#{id_}i", {fr[inn]}, {{x:0, y:0, scale:1, opacity:1, rotation:{rot}, duration:{ez[1]}, ease:"{ez[0]}"}}, {t0:.3f});')
    if out: A(f'tl.to("#{id_}", {{opacity:0, scale:.92, duration:{out}, ease:"power1.in"}}, {t1 - out:.3f});')


def words(id_, items, t1, y, cls="big", first=False):
    """Título que entra palabra por palabra con la voz. items = [(texto, t, clase)] con '\\n' entre renglones"""
    h = ""
    for k, it in enumerate(items):
        if it == "\n": h += "<br>"; continue
        w, t, c = it; h += f'<span id="{id_}w{k}" class="w {c}">{w}</span> '
        if not (first and t <= 0): A(f'tl.fromTo("#{id_}w{k}", {{scale:.2, opacity:0, y:36}}, {{scale:1, opacity:1, y:0, duration:.26, ease:"back.out(2.4)"}}, {t:.3f});')
    t0 = min(i[1] for i in items if i != "\n"); el(id_, max(t0 - .02, 0), t1, h, cls + " ctr", f"top:{y}px", "none")


def label(id_, t0, t1, html, x, y, anchor, side="r", cls=""):
    """Etiqueta con línea guía hacia un punto 3D (se recalcula en cada cuadro)"""
    el(id_, t0, t1, html, "tag " + cls, f"left:{x}px;top:{y}px", "pop")
    f0, f1 = int(t0 * FPS), int(math.ceil(t1 * FPS)); pts = [[round(v, 1) for v in T.project(f / FPS + 1e-4, anchor(f / FPS))] for f in range(f0, f1 + 1)]
    H.append(f'<svg class="ld" width="1080" height="1920"><g id="{id_}g" style="visibility:hidden"><line stroke="{NAVY}" stroke-width="13" stroke-linecap="round"/><line stroke="#fff" stroke-width="6" stroke-linecap="round"/><circle r="15" fill="{YEL}" stroke="{NAVY}" stroke-width="6"/></g></svg>')
    ANCH.append(dict(id=id_, f0=f0, p=pts, t0=round(t0, 3), t1=round(t1, 3), side=side)); cue(t0, "pop", .7)


def shakeit(id_, t, a=12): A(f'tl.fromTo("#{id_}", {{x:0}}, {{x:{a}, duration:.03, yoyo:true, repeat:9, ease:"sine.inOut", immediateRender:false}}, {t:.3f}); tl.set("#{id_}", {{x:0}}, {t + .32:.3f});')


# ---------------------------------------------------------------- 0-3 · gancho
words("hk", [("¿SABÍAS", 0, ""), ("CÓMO", 0, ""), "\n", ("FUNCIONA", 0, ""), ("EL", W(0, "el"), ""), ("MOTOR", W(0, "motor") - .05, "y"), "\n", ("DE", W(0, "de") - .05, ""), ("TU", W(0, "un") - .05, ""), ("AUTO?", W(0, "auto") - .05, "y")], S(1) - .10, 145, "big hk", True)
cue(.02, "boom", .5); [cue(W(0, w) - .05, "pop", .6) for w in ("motor", "auto")]
for k, (x, y, r, s) in enumerate(((90, 300, -16, 190), (470, 150, 6, 240), (850, 320, 18, 170))):
    el(f"q{k}", S(1) + .10 + k * .16, S(2) - .10, "?", "qm", f"left:{x}px;top:{y}px;font-size:{s}px", "pop", r); cue(S(1) + .10 + k * .16, "pop", .5)
el("bm", T.T_BOOM, W(2, "unas") + .02, "¡BOOM!", "comic ctr", "top:250px;font-size:215px", "slam", -5); shakeit("bm", T.T_BOOM + .1, 16); cue(T.T_BOOM, "boom", 1.); cue(T.T_BOOM + .05, "puff", 1)
t = W(2, "cien") - .06
el("cn", t, S(3) - .08, f'<b id="cnn">0</b><small>EXPLOSIONES POR SEGUNDO</small><i>4 cilindros a 3.000 rpm</i>', "num ctr", "top:140px", "pop")
A(f'tl.fromTo({{v:0}}, {{v:0}}, {{v:100, duration:.55, ease:"power2.out", onUpdate:function(){{document.getElementById("cnn").textContent=Math.round(this.targets()[0].v)}}}}, {t + .05:.3f});')
for k in range(7): cue(W(2, "cien") + k * .26, "thump", .55)
el("qe", S(3) - .02, W(3, "voy") - .02, "¡¿QUÉ?!", "comic ctr", "top:190px;font-size:235px", "slam", -4); shakeit("qe", S(3) + .1, 14); cue(S(3) - .02, "boom", .55)
words("yv", [("¿VOY", W(3, "voy") - .03, ""), ("SENTADA", W(3, "sentada") - .05, "r"), "\n", ("ENCIMA", W(3, "encima") - .05, ""), ("DE", W(3, "de") - .03, ""), ("ESO?", W(3, "eso") - .05, "r")], S(4) - .08, 170)
# ---------------------------------------------------------------- entrada al motor + 4 palabras
el("fl0", T.T_HALL - .10, T.T_HALL + .42, "", "flash", "", "none", out=0); A(f'tl.fromTo("#fl0i", {{opacity:0}}, {{opacity:1, duration:.09}}, {T.T_HALL - .10:.3f}); tl.to("#fl0i", {{opacity:0, duration:.38, ease:"power2.out"}}, {T.T_HALL + .02:.3f});'); cue(T.T_HALL - .6, "riser", 1.1); cue(T.T_HALL - .1, "whoosh", 1.4); cue(T.T_HALL, "thump", .8)
SL = [("CHUPA", "admisión", SKY, W(6, "chupa")), ("APRIETA", "compresión", "#7f8cff", W(7, "aprieta")), ("EXPLOTA", "combustión", ORANGE, W(8, "explota")), ("SOPLA", "escape", "#c9d2e0", W(10, "sopla"))]
t1 = S(12) + .15
for k, (w, tec, col, tf) in enumerate(SL):
    x = 48 + k * 248; ti = W(4, "cuatro") - .05 + k * .09
    el(f"s{k}", ti, t1 + k * .03, f'<div class="sl"><span class="sq" id="s{k}q">{k + 1}</span><div class="sf" id="s{k}f" style="background:{col}"><b>{w}</b><small>{tec}</small></div></div>', "", f"left:{x}px;top:150px", "pop"); cue(ti, "slot", .8)
    A(f'tl.set("#s{k}q", {{opacity:0}}, {tf - .02:.3f}); tl.fromTo("#s{k}f", {{scale:2.3, opacity:0, rotation:-10}}, {{scale:1, opacity:1, rotation:0, duration:.34, ease:"back.out(1.8)"}}, {tf - .05:.3f});'); cue(tf - .02, "slot", 1.4)
    if tf < t1 - 5: A(f'tl.to("#s{k}i", {{y:-6, scale:1.07, duration:.12, yoyo:true, repeat:1}}, {tf + .3:.3f});')
    tr = W(11, w); A(f'tl.to("#s{k}i", {{scale:1.17, y:22, duration:.15, ease:"back.out(3)"}}, {tr - .03:.3f}); tl.to("#s{k}i", {{scale:1, y:0, duration:.2}}, {tr + .42:.3f});'); cue(tr - .03, "ding" if k == 3 else "pop", 1.)
# ---------------------------------------------------------------- piezas
import importlib
CZ, R, LR, DECK = 2.45, 1.30, 3.60, 8.41
def pin(t):
    a = math.radians(T.theta(t)); return CZ + R * math.cos(a) + math.sqrt(LR * LR - (R * math.sin(a)) ** 2)
label("t_p", W(5, "pistones") - .05, E(5) + .02, "PISTÓN", 40, 700, lambda t: (-1.05, -.35, pin(t) + .12), "r")
label("t_a", W(6, "aire") - .05, E(6) + .06, "AIRE + GASOLINA", 40, 400, lambda t: (-1.0, -.05, DECK + .62), "b", "sky")
el("x10", W(7, "diez") - .05, E(7) + .06, "<b>10×</b><small>MÁS CHICO</small>", "bdg", "left:690px;top:370px;background:#7f8cff", "slam", 4); cue(W(7, "diez") - .05, "boom", .45)
label("t_b", W(8, "bujia") - .02, W(8, "mezcla"), "BUJÍA", 740, 420, lambda t: (.12, -.1, DECK + 1.25), "l", "yel")
cue(W(8, "chispa") - .06, "zap", 1.2); cue(W(8, "chispa") + .24, "zap", .8); cue(W(8, "chispa") + .54, "zap", .8)
el("fl1", T.T_IGN - .03, T.T_IGN + .34, "", "flash", "background:#fff3c4", "none", out=0); A(f'tl.fromTo("#fl1i", {{opacity:0}}, {{opacity:.95, duration:.05}}, {T.T_IGN - .03:.3f}); tl.to("#fl1i", {{opacity:0, duration:.28, ease:"power2.out"}}, {T.T_IGN + .03:.3f});'); cue(T.T_IGN - .55, "riser", .8); cue(T.T_IGN, "boom", 1.25)
t = W(8, "mas") - .05
el("gr", t, S(9) - .02, '+<span id="grn">0</span> °C', "comic hot ctr", "top:300px;font-size:190px", "slam", -3)
A(f'tl.fromTo({{v:0}}, {{v:0}}, {{v:2000, duration:.7, ease:"power1.out", onUpdate:function(){{const n=Math.round(this.targets()[0].v/10)*10; document.getElementById("grn").textContent=n>=1000?Math.floor(n/1000)+"."+String(n%1000).padStart(3,"0"):n}}}}, {t + .02:.3f});'); shakeit("gr", W(8, "grados"), 10); cue(t, "riser", .6)
words("mv", [("ESO", S(9) + .02, ""), ("MUEVE", W(9, "mueve") - .05, "y"), "\n", ("TU", W(9, "tu") - .05, ""), ("AUTO", W(9, "auto") - .05, "y")], S(10) - .06, 300); cue(T.T_PUNCH, "boom", 1.1); cue(W(9, "mueve") - .15, "whoosh", 1.5)
label("t_g", W(10, "gases") - .04, E(10) + .04, "GASES", 790, 640, lambda t: (4.45, 0, 7.3), "b", "gry"); cue(W(10, "sube"), "hiss", 1.); cue(W(10, "gases"), "puff", 1.2); cue(W(10, "escape"), "puff", 1.2)
for w, k in (("chupa", "hiss"), ("aprieta", "thump"), ("explota", "boom"), ("sopla", "puff")): cue(W(11, w), k, .8)
cue(W(6, "chupa"), "hiss", 1.1); cue(W(6, "baja"), "hiss", 1.); cue(W(7, "sube"), "riser", .5); cue(E(7) - .2, "thump", .8)
# ---------------------------------------------------------------- cigüeñal / bici
label("t_c", W(12, "ciguenal") + .55, W(12, "como") - .02, "CIGÜEÑAL", 395, 985, lambda t: (0, -.75, CZ), "b", "yel")
def bike():
    whl = lambda i, x: f'<g id="{i}" ><circle cx="{x}" cy="150" r="68" fill="none" stroke="#fff" stroke-width="13"/>' + "".join(f'<line x1="{x}" y1="150" x2="{x + 62 * math.cos(a):.1f}" y2="{150 + 62 * math.sin(a):.1f}" stroke="#fff" stroke-width="4"/>' for a in [math.pi * j / 4 for j in range(8)]) + '</g>'
    return (f'<svg viewBox="0 0 430 235" width="560" height="306" style="overflow:visible;filter:drop-shadow(0 8px 0 rgba(0,0,0,.45))">{whl("bw0", 80)}{whl("bw1", 350)}'
            f'<path d="M80 150 L150 62 L280 62 L205 150 Z M150 62 L205 150 M136 40 L158 72 M350 150 L276 40 L306 34" fill="none" stroke="{YEL}" stroke-width="14" stroke-linejoin="round" stroke-linecap="round"/><path d="M112 38 H164" stroke="#fff" stroke-width="14" stroke-linecap="round"/>'
            f'<g id="bpd"><circle cx="205" cy="150" r="24" fill="none" stroke="{RED}" stroke-width="10"/><path d="M205 150 L205 196 M188 200 H222 M205 150 L205 104 M188 100 H222" stroke="{RED}" stroke-width="11" stroke-linecap="round"/></g></svg>')
el("bk", W(12, "como") - .02, S(13) - .06, bike(), "ctr", "top:180px", "pop", 0); cue(W(12, "como") - .02, "swipe")
A(f'tl.fromTo("#bw0", {{rotation:0, svgOrigin:"80 150"}}, {{rotation:540, svgOrigin:"80 150", duration:1.9, ease:"none"}}, {W(12, "como"):.3f}); tl.fromTo("#bw1", {{rotation:0, svgOrigin:"350 150"}}, {{rotation:540, svgOrigin:"350 150", duration:1.9, ease:"none"}}, {W(12, "como"):.3f}); tl.fromTo("#bpd", {{rotation:0, svgOrigin:"205 150"}}, {{rotation:400, svgOrigin:"205 150", duration:1.9, ease:"none"}}, {W(12, "como"):.3f});')
words("gi", [("SUBE", W(12, "sube") - .05, ""), ("Y", W(12, "y", 1) - .03, ""), ("BAJA", W(12, "baja") - .05, ""), "\n", ("→ GIRO", W(12, "giro") - .05, "y")], W(12, "como") - .04, 170, "big sm"); cue(W(12, "giro") - .05, "whoosh")
# ---------------------------------------------------------------- eficiencia
words("ef", [("DE", S(13) + .05, ""), ("CADA", S(13) + .1, ""), ("10", S(13) + .18, "y"), ("GOTAS…", S(13) + .26, "y")], W(14, "treinta") - .12, 190, "big xs")
for k in range(10): cue(W(13, "gasolina") - .1 + k * .045, "plop", .45)
el("p3", W(14, "treinta") - .08, S(15) - .06, "<b>30 %</b><small>MOVIMIENTO</small>", "bdg", f"left:95px;top:128px;background:{BLUE};color:#fff", "slam", -3); cue(W(14, "treinta") - .08, "slot", 1.4)
el("p7", W(14, "resto") - .04, S(15) - .06, "<b>70 %</b><small>PURO CALOR</small>", "bdg", f"left:575px;top:128px;background:{ORANGE};color:#fff", "slam", 3); cue(W(14, "resto") - .04, "slot", 1.4); cue(W(14, "resto"), "puff", 1.)
el("se", S(15) - .02, E(15) + .10, "¿¡SOLO ESO!?", "comic ctr", "top:200px;font-size:150px", "slam", -4); shakeit("se", W(15, "eso"), 12); cue(S(15), "boom", .5)
# ---------------------------------------------------------------- diésel
words("di", [("¿Y", S(16) + .02, ""), ("LOS", S(16) + .1, ""), ("DIÉSEL?", W(16, "diesel") - .05, "y")], W(16, "bujia") - .06, 200)
el("sb", W(16, "bujia") - .02, W(16, "como") - .08, "SIN BUJÍA", "comic ctr", "top:190px;font-size:175px", "slam", -4); cue(W(16, "bujia") + .04, "puff", 1.5); cue(W(16, "bujia") + .02, "pop", 1.2)
words("cx", [("¿CÓMO", W(16, "como") - .03, ""), ("EXPLOTAN", W(16, "explotan") - .05, "y"), "\n", ("SIN", W(16, "sin") - .04, ""), ("CHISPA?", W(16, "chispa") - .05, "y")], S(17) - .08, 165)
txt = "parte 2"; tc = W(16, "comenta") - .06
el("cm", tc, S(17) - .08, '<div class="av"></div><div><small>Agregar comentario</small><span id="cmt"></span><i id="cur"></i></div>', "cmt", "left:150px;top:1090px", "up"); cue(tc, "swipe")
for k in range(1, len(txt) + 1):
    ta = W(16, "parte") - .12 + (k - 1) * .07; A(f'tl.set("#cmt", {{textContent:"{txt[:k]}"}}, {ta:.3f});'); cue(ta, "type", 1.1)
A(f'tl.set("#cmt", {{textContent:""}}, 0);')
# ---------------------------------------------------------------- pregunta -> Gasotica
words("dn", [("¿Y", W(17, "y") - .03, ""), ("DÓNDE", W(17, "donde") - .05, "y"), "\n", ("LO", W(17, "lo") - .03, ""), ("ATIENDEN?", W(17, "atienden") - .05, "")], S(18) - .08, 170); cue(S(18) - .85, "riser", 1.2)
cue(W(18, "gasotica") - .1, "boom", 1.1); cue(W(18, "gasotica") - .05, "sparkle", 1.2)
el("at", W(18, "mejor") - .08, W(19, "participas") - .06, '<span class="st">★★★★★</span>LA MEJOR ATENCIÓN', "chip ctr", "top:160px", "pop"); [cue(W(18, "mejor") - .05 + k * .07, "tick", .8) for k in range(5)]
el("pt", W(19, "participas") - .05, S(20) - .08, "PARTICIPA POR", "kick ctr", "top:140px", "pop"); cue(W(19, "participas") - .05, "pop")
el("dm", T.T_TRUCK + .02, S(20) - .08, '<b>2 ISUZU D-MAX</b><em id="yr">2027</em>', "prize ctr", "top:222px", "slam", -1); cue(T.T_TRUCK - .05, "whoosh", 1.6); cue(T.T_TRUCK + .55, "thump", 1.2); cue(T.T_TRUCK + .1, "boom", .5)
A(f'tl.fromTo("#yr", {{scale:0, rotation:-30}}, {{scale:1, rotation:7, duration:.4, ease:"back.out(2.6)"}}, {W(19, "dos", 1) - .06:.3f});'); cue(W(19, "dos", 1) - .06, "slot", 1.4)
el("mp", W(19, "muchos") - .06, S(20) - .08, "+ MUCHOS PREMIOS MÁS", "chip red ctr", "top:408px", "pop", 1); cue(W(19, "muchos") - .06, "pop", 1.2); cue(W(19, "muchos"), "sparkle", 1.3)
for k in range(4): cue(W(19, "muchos") + .30 + k * .10, "thump", .7)
el("fn", W(19, "isuzu") - .05, S(20) - .08, "*Imágenes ilustrativas. Aplican condiciones: consulta el reglamento<br>de la promoción en tu estación Gasotica.", "fine ctr", "top:1282px", "up")
el("d2", S(20) - .02, W(20, "ya") - .06, "¿¡DOS!?", "comic ctr", "top:170px;font-size:235px", "slam", -4); shakeit("d2", S(20) + .1, 14); cue(S(20), "boom", .6)
el("vy", W(20, "ya") - .04, S(21) - .08, "¡YA VOY!", "comic ctr", "top:150px;font-size:215px", "slam", 3); cue(W(20, "ya") - .04, "sparkle", 1.); cue(W(20, "ya"), "swipe")
# ---------------------------------------------------------------- síguenos
exec(re.search(r"def fb_icon.*?(?=\nHEART)", (P.parent / "build_scenes.py").read_text(), re.S)[0])
CUR = '<svg viewBox="0 0 50 76" width="64" height="98"><path d="M2 2 L2 62 L17 48 L29 74 L40 69 L28 43 L48 43 Z" fill="#fff" stroke="#111" stroke-width="4" stroke-linejoin="round"/></svg>'
el("sg", S(21) - .04, T.T_LOGO - .04, "¡SÍGUENOS!", "comic ctr", "top:140px;font-size:150px", "slam", -3); cue(S(21), "boom", .5)
card = lambda n, ic, nm: f'{ic}<div class="ci"><small>{nm}</small><b>@gasotica</b></div><div class="fo" id="{n}b"><span id="{n}1">Seguir</span><span id="{n}2" style="opacity:0">✓ Siguiendo</span></div>'
for n, ic, nm, y, tt, sd in (("fb", fb_icon(120), "Facebook", 345, W(21, "facebook") - .16, "left"), ("ig", ig_icon(120), "Instagram", 545, W(21, "instagram") - .16, "right")):
    el(n, tt, T.T_LOGO - .04, card(n, ic, nm), "card", f"left:80px;top:{y}px", sd); cue(tt, "swipe")
c1, c2 = W(21, "perderte") - .12, W(21, "perderte") + .42
el("cs", c1 - .4, T.T_LOGO - .04, CUR, "", "left:850px;top:420px", "none"); A(f'tl.fromTo("#csi", {{x:260, y:900}}, {{x:0, y:0, duration:.36, ease:"power2.out"}}, {c1 - .4:.3f}); tl.to("#csi", {{y:200, duration:.26, ease:"power2.inOut"}}, {c2 - .3:.3f});')
for n, c in (("fb", c1), ("ig", c2)):
    A(f'tl.to("#cs", {{scale:.8, duration:.05, yoyo:true, repeat:1}}, {c:.3f}); tl.set("#{n}1", {{opacity:0}}, {c + .05:.3f}); tl.set("#{n}2", {{opacity:1}}, {c + .05:.3f}); tl.to("#{n}b", {{backgroundColor:"#22b35e", scale:1.12, duration:.09, yoyo:false}}, {c + .05:.3f}); tl.to("#{n}b", {{scale:1, duration:.15}}, {c + .15:.3f});'); cue(c, "click", 1.3); cue(c + .06, "ding", .7)
# ---------------------------------------------------------------- logo
t = T.T_LOGO + .05
el("fl2", T.T_LOGO - .06, T.T_LOGO + .3, "", "flash", "", "none", out=0); A(f'tl.fromTo("#fl2i", {{opacity:0}}, {{opacity:.9, duration:.05}}, {T.T_LOGO - .06:.3f}); tl.to("#fl2i", {{opacity:0, duration:.26}}, {T.T_LOGO:.3f});')
cue(t, "whoosh"); cue(t + .25, "pop"); cue(t + .3, "swipe", .8); cue(t + .62, "whoosh", .7); cue(t + 1.4, "plop", 1.2); [cue(t + 1.2 + j * .075, "tick", .9) for j in range(1, 8)]
cue(t + 1.98, "boom", 1.2); cue(t + 2.45, "sparkle", 1.2); cue(t + 2.7, "chime", 1.)
el("hd", t + 2.55, DUR + .1, f'{fb_icon(78)}{ig_icon(78)}<b>@gasotica</b>', "hnd ctr", "top:1435px", "up", out=0)
H.append('<div id="prog"></div>'); A(f'tl.fromTo("#prog", {{scaleX:0}}, {{scaleX:1, duration:{DUR:.3f}, ease:"none"}}, 0);')
SH = [(0, .8), (T.T_HALL, .45), (S(13) - .06, .8), (S(16) - .05, .45), (S(17) - .05, .8), (S(18) - .06, .30), (T.T_TRUCK, .5), (S(21) - .05, .75), (T.T_LOGO, 0)]
H.insert(0, '<div id="shade"></div>'); [A(f'tl.set("#shade", {{opacity:{o}}}, {t:.3f});') for t, o in SH]
for k, (t0, *_r) in enumerate(T.SHOTS):
    if k in (6, 10, 11, 16, 18, 21): cue(t0 - .12, "whoosh", .8)

st = lambda c, w: f"-webkit-text-stroke:{w}px {c};paint-order:stroke fill"
CSS = f'''
@font-face {{ font-family:"Inter Display"; font-weight:900; src:url("assets/fonts/InterDisplay-Black.otf") format("opentype"); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; background:transparent; }}
#root {{ position:relative; width:1080px; height:1920px; overflow:hidden; font-family:"Inter Display"; font-weight:900; color:#fff; }}
#hud {{ position:absolute; inset:0; }}
.e {{ position:absolute; visibility:hidden; }} .ctr {{ left:0; width:1080px; text-align:center; }} .ctr > .ei {{ display:inline-block; }}
#shade {{ position:absolute; left:0; top:0; width:1080px; height:760px; background:linear-gradient(180deg, rgba(5,14,38,.85), rgba(5,14,38,.55) 45%, rgba(5,14,38,0)); }}
#prog {{ position:absolute; left:0; top:0; width:1080px; height:10px; background:{YEL}; transform-origin:0 50%; }}
.flash {{ left:0; top:0; }} .flash > .ei {{ width:1080px; height:1920px; background:#fff; opacity:0; }} #fl1 {{ background:none !important; }} #fl1i {{ background:#fff3c4; }}
.big {{ font-size:122px; line-height:1.02; letter-spacing:-.025em; }} .big.sm {{ font-size:108px; }} .big.xs {{ font-size:96px; }} .big.hk {{ font-size:104px; white-space:nowrap; }} .w {{ display:inline-block; margin:0 .035em; {st(NAVY, 20)}; filter:drop-shadow(0 9px 0 rgba(0,0,0,.45)); }}
.y {{ color:{YEL}; }} .r {{ color:#ff5a45; }}
.comic {{ line-height:1; letter-spacing:-.03em; white-space:nowrap; color:{YEL}; {st(RED, 30)}; filter:drop-shadow(0 13px 0 rgba(0,0,0,.45)); }} .comic.hot {{ color:#fff; {st("#ff5a00", 28)}; }}
.qm {{ line-height:1; color:{YEL}; {st(NAVY, 22)}; filter:drop-shadow(0 9px 0 rgba(0,0,0,.45)); }}
.num b {{ display:block; font-size:250px; line-height:.95; letter-spacing:-.05em; color:{YEL}; {st(NAVY, 26)}; filter:drop-shadow(0 11px 0 rgba(0,0,0,.45)); }}
.num small {{ display:block; font-size:54px; line-height:1.1; {st(NAVY, 14)}; }} .num i {{ display:block; font-style:normal; font-size:30px; margin-top:10px; opacity:.9; {st(NAVY, 9)}; }}
.sl {{ position:relative; width:236px; height:122px; border-radius:26px; border:5px dashed rgba(255,255,255,.6); background:rgba(6,18,48,.55); }}
.sq {{ position:absolute; inset:0; line-height:112px; text-align:center; font-size:74px; color:rgba(255,255,255,.75); }}
.sf {{ position:absolute; inset:-7px; border-radius:28px; border:6px solid #fff; color:{NAVY}; text-align:center; padding-top:20px; line-height:1; opacity:0; box-shadow:0 10px 0 rgba(0,0,0,.4); }}
.sf b {{ display:block; font-size:45px; letter-spacing:-.03em; }} .sf small {{ display:block; font-size:25px; margin-top:7px; }}
.tag > .ei {{ background:#fff; color:{NAVY}; font-size:46px; line-height:1; padding:16px 26px 18px; border-radius:20px; border:6px solid {NAVY}; box-shadow:0 9px 0 rgba(0,0,0,.4); white-space:nowrap; }}
.tag.yel > .ei {{ background:{YEL}; }} .tag.sky > .ei {{ background:{SKY}; }} .tag.gry > .ei {{ background:#c9d2e0; }} .ld {{ position:absolute; left:0; top:0; }}
.bdg > .ei {{ border:7px solid #fff; border-radius:32px; padding:10px 32px 15px; text-align:center; line-height:1; color:#fff; background:inherit; box-shadow:0 13px 0 rgba(0,0,0,.42); white-space:nowrap; }} .bdg {{ border-radius:32px; }}
.bdg b {{ display:block; font-size:118px; letter-spacing:-.05em; }} .bdg small {{ display:block; font-size:43px; margin-top:4px; }}
.kick > .ei {{ background:#fff; color:{NAVY}; font-size:52px; line-height:1; padding:12px 34px 15px; border-radius:99px; }}
.prize > .ei {{ position:relative; background:{YEL}; color:{NAVY}; border:8px solid {NAVY}; border-radius:34px; padding:10px 34px 20px; line-height:1; box-shadow:0 14px 0 rgba(0,0,0,.42); white-space:nowrap; }}
.prize b {{ word-spacing:.12em; font-size:108px; letter-spacing:-.045em; }} .prize em {{ position:absolute; right:-26px; bottom:-52px; font-style:normal; font-size:72px; color:#fff; background:{RED}; border:7px solid #fff; border-radius:20px; padding:3px 20px 9px; z-index:3; }}
.chip > .ei {{ background:#fff; color:{NAVY}; font-size:64px; line-height:1; padding:22px 38px 26px; border-radius:34px; box-shadow:0 12px 0 rgba(0,0,0,.4); white-space:nowrap; }} .chip .st {{ display:block; color:#ffb400; font-size:70px; letter-spacing:.06em; margin-bottom:8px; }}
.chip.red > .ei {{ background:{RED}; color:#fff; font-size:56px; padding:16px 34px 20px; }}
.fine {{ font-family:"Inter", sans-serif; font-weight:700; font-size:26px; line-height:1.3; }} .fine > .ei {{ background:rgba(5,14,38,.72); padding:10px 22px; border-radius:14px; }}
.cmt > .ei {{ width:780px; height:176px; background:#fff; color:#111; border-radius:36px; display:flex; align-items:center; gap:26px; padding:0 34px; box-shadow:0 14px 0 rgba(0,0,0,.4); }}
.av {{ width:104px; height:104px; border-radius:50%; background:linear-gradient(135deg, {BLUE}, {YEL}); }} .cmt small {{ display:block; font-size:29px; color:#767d88; }} .cmt span {{ font-size:78px; line-height:1; }} .cmt i {{ display:inline-block; width:7px; height:66px; background:{BLUE}; margin-left:8px; vertical-align:-8px; }}
.card > .ei {{ width:900px; height:172px; background:#fff; border-radius:40px; display:flex; align-items:center; gap:26px; padding:0 28px; color:{NAVY}; box-shadow:0 13px 0 rgba(0,0,0,.4); }} .ci {{ flex:1; line-height:1.05; }} .ci small {{ display:block; font-size:32px; color:#6b7785; }} .ci b {{ font-size:66px; letter-spacing:-.03em; }}
.fo {{ position:relative; width:256px; height:92px; border-radius:24px; background:{BLUE}; color:#fff; font-size:37px; }} .fo span {{ position:absolute; inset:0; line-height:88px; text-align:center; white-space:nowrap; }}
.hnd > .ei {{ background:rgba(5,14,38,.82); border-radius:99px; padding:18px 44px; }} .hnd svg {{ vertical-align:middle; margin-right:18px; }} .hnd b {{ font-size:72px; vertical-align:middle; letter-spacing:-.02em; }}
'''
JS = '''
const AN = __AN__, FPS = __FPS__;
const hud = { _t:0, get t(){return this._t}, set t(v){ this._t=v; for(const a of AN){ const g=document.getElementById(a.id+"g"), on=v>=a.t0&&v<a.t1-.12; g.style.visibility=on?"visible":"hidden"; if(!on) continue;
  const x=Math.min(Math.max(v*FPS-a.f0,0),a.p.length-1.001), i=Math.floor(x), u=x-i, p=a.p[i], q=a.p[i+1]||p, X=p[0]+(q[0]-p[0])*u, Y=p[1]+(q[1]-p[1])*u;
  const b=document.getElementById(a.id), l=b.offsetLeft, t=b.offsetTop, w=b.offsetWidth, h=b.offsetHeight; let sx=l+w/2, sy=t+h/2; if(a.side=="r")sx=l+w-14; if(a.side=="l")sx=l+14; if(a.side=="b")sy=t+h-10; if(a.side=="t")sy=t+10;
  const k=Math.min(1,Math.max(0,(v-a.t0-.10)/.18)), ex=sx+(X-sx)*k, ey=sy+(Y-sy)*k; g.querySelectorAll("line").forEach(e=>{e.setAttribute("x1",sx);e.setAttribute("y1",sy);e.setAttribute("x2",ex);e.setAttribute("y2",ey)}); const c=g.querySelector("circle"); c.setAttribute("cx",ex); c.setAttribute("cy",ey); } } };
'''.replace("__AN__", json.dumps(ANCH, separators=(",", ":"))).replace("__FPS__", str(FPS))
bg = "" if "--bg" not in sys.argv else f'<video id="bgv" class="clip" src="bg.mp4" muted playsinline data-start="0" data-duration="{DUR:.3f}" data-track-index="0" style="position:absolute;left:0;top:0;width:1080px;height:1920px"></video>'
(P / "hud" / "index.html").write_text(f'''<!doctype html>
<html lang="es" data-resolution="portrait"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="vendor/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="1080" data-height="1920" data-fps="{FPS}">{bg}
<div id="hud" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="1">
{chr(10).join(H)}
</div></div>
<script>{JS}
const tl = gsap.timeline({{ paused:true }});
tl.fromTo(hud, {{t:0}}, {{t:{DUR:.3f}, duration:{DUR:.3f}, ease:"none", immediateRender:true}}, 0);
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl; tl.seek(0);
</script></body></html>''')
sc = [T.SHOTS[k][0] for k in (0, 6, 16, 18, 20, 21, 27)] + [DUR]
(P / "build" / "cues.json").write_text(json.dumps({"duration": DUR, "scenes": list(zip(sc, sc[1:])), "sections": {"explota": T.T_IGN, "gasotica": W(18, "gasotica") - .1, "promo_start": S(18), "logo": T.T_LOGO, "logo_hit": T.T_LOGO + 1.98, "end": E(21)}, "cues": sorted(CUES, key=lambda c: c["t"])}, indent=1))

# ---------------------------------------------------------------- subtítulos: grupos cortos y la palabra que suena en color
SAY = json.loads((P / "script.json").read_text())["say"]
HI = {"mec": "&H0000E6FF&", "cli": "&H00FFC85C&"}
ts = lambda x: f"{int(max(x, 0) // 3600)}:{int(max(x, 0) % 3600 // 60):02d}:{max(x, 0) % 60:05.2f}"; ev = []
for l in L:
    toks, wi = [], 0
    for tok in l["text"].split():
        say = tok
        for a, b in SAY.items(): say = say.replace(a, b)
        n = len([x for x in say.split() if norm(x)])
        if n: toks.append((tok, l["words"][wi]["s"], l["words"][wi + n - 1]["e"])); wi += n
    assert wi == len(l["words"]), l["text"]
    G, cur = [], []; STOP = set('a de un una el la lo los las en y e que te se su tu mi por con como al mas'.split())
    for k, tk in enumerate(toks):
        n = sum(len(x[0]) + 1 for x in cur) + len(tk[0])
        if cur and (n > 17 or (len(cur) >= 3 and n > 14)):
            carry = []
            while len(cur) > 1 and norm(cur[-1][0]) in STOP and not all(norm(x[0]) in STOP for x in cur): carry.insert(0, cur.pop())   # no dejar "a", "de", "un"... colgando
            G.append(cur); cur = carry
        cur.append(tk)
        if re.search(r"[,.:;?!…]$", tk[0]) or k == len(toks) - 1: G.append(cur); cur = []
    for n, g in enumerate(G):
        end = min(G[n + 1][0][1] - .03 if n + 1 < len(G) else l["end"] + .1, g[-1][2] + .45)
        for j, (_, s, e) in enumerate(g):
            a = s - .03; b = g[j + 1][1] - .03 if j + 1 < len(g) else end
            cl = [re.sub(r"[,.:;…]+$", "", w).upper() for w, _, _ in g]
            tx = " ".join("{\\c%s\\fscx108\\fscy108}%s{\\c&H00FFFFFF&\\fscx100\\fscy100}" % (HI[l["who"]], w) if i == j else w for i, w in enumerate(cl))
            ev.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\pos(540,1450)}}{tx}")
(P / "build" / "captions.ass").write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,88,&H00FFFFFF,&H00FFFFFF,&H00301204,&H96000000,-1,0,0,0,100,100,-1,0,1,9,5,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")
print(f"{len(H)} elementos · {len(js)} animaciones · {len(ev)} subtítulos · {len(CUES)} efectos · {DUR:.2f}s")
