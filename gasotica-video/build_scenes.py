"""v2 · Genera la animación (hf/index.html), los subtítulos (build/captions.ass) y las
marcas de efectos de sonido (build/cues.json) desde data/timing.json.

Cada animación se ancla a la palabra exacta de la narración con W(línea, "palabra").
Fotos: galería pública de grupogasotica.com. Noticias: 88 Stereo (2020) y La Nación (2025).
"""
import json, re, unicodedata
from pathlib import Path

P = Path(__file__).parent
T = json.loads((P / "data" / "timing.json").read_text())
L = T["lines"]
DUR = T["duration"]

NAVY, BLUE, BRIGHT, YELLOW, WHITE, RED = "#0a1f44", "#1d4fa8", "#2f6fe0", "#ffd200", "#ffffff", "#e63946"
INK, PAPER, RUST = "#4a3423", "#efe1bf", "#b5532f"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def W(i, word, nth=0):
    hits = [w for w in L[i]["words"] if norm(w["w"]).startswith(norm(word))]
    if len(hits) <= nth:
        raise KeyError(f"'{word}' no está en la línea {i}: {[w['w'] for w in L[i]['words']]}")
    return hits[nth]["s"]


starts = [0.0] + [l["start"] - 0.2 for l in L[1:]]
ends = starts[1:] + [DUR]
SC = list(zip(starts, ends))

js, CUES = [], []
A = js.append


def cue(t, kind, gain=1.0):
    CUES.append({"t": round(t, 3), "kind": kind, "gain": gain})


# ---------------------------------------------------------------- piezas

def photo(id_, src, x, y, w, h, r=36, extra=""):
    return (f'<div class="photo" id="{id_}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;border-radius:{r}px;{extra}">'
            f'<img src="assets/photos/{src}.jpg" id="{id_}i"></div>')


def bleed(id_, src, extra_img=""):
    return f'<div class="photo bleed" id="{id_}"><img src="assets/photos/{src}.jpg" id="{id_}i" style="{extra_img}"></div>'


def polaroid(id_, src, label, x, y, w=720, h=500):
    return (f'<div class="pola" id="{id_}" style="left:{x}px;top:{y}px;width:{w + 40}px">'
            f'<div class="pimg" style="height:{h}px"><img src="assets/photos/{src}.jpg"></div>'
            f'<div class="plab">{label}</div></div>')


def pump(x, y, body=WHITE, screen=BLUE, cls="pump", s=1.0):
    return f'''<g transform="translate({x},{y}) scale({s})"><g class="{cls}">
  <rect x="-40" y="0" width="80" height="170" rx="16" fill="{body}"/>
  <rect x="-28" y="18" width="56" height="38" rx="7" fill="{screen}"/>
  <rect x="-22" y="74" width="44" height="10" rx="5" fill="{screen}" opacity=".35"/>
  <rect x="-34" y="160" width="68" height="16" rx="5" fill="rgba(0,0,0,.28)"/>
  <path d="M40 46 q34 10 30 64 l0 30" stroke="{body}" stroke-width="9" fill="none" stroke-linecap="round"/>
  <rect x="58" y="132" width="24" height="30" rx="6" fill="{body}"/>
</g></g>'''


def person(x, y, c, cls="pp", s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})"><g class="{cls}">'
            f'<circle cx="0" cy="-74" r="24" fill="{c}"/><rect x="-28" y="-46" width="56" height="70" rx="24" fill="{c}"/>'
            f'</g></g>')


def star(x, y, s, c=YELLOW, cls="spark"):
    return (f'<g transform="translate({x},{y}) scale({s})"><path class="{cls}" fill="{c}" '
            f'd="M0,-30 C4,-6 6,-4 30,0 C6,4 4,6 0,30 C-4,6 -6,4 -30,0 C-6,-4 -4,-6 0,-30Z"/></g>')


def center(y, html, cls="", id_="", style=""):
    idattr = f' id="{id_}"' if id_ else ""
    return f'<div class="center" style="top:{y}px;{style}"><span class="{cls}"{idattr}>{html}</span></div>'


def old_station(stroke=INK, canopy=RUST, body="#f7ecd2", cls="po"):
    return f'''
  <rect x="250" y="160" width="400" height="64" rx="10" fill="{canopy}"/>
  <rect x="285" y="224" width="16" height="320" fill="{stroke}"/><rect x="599" y="224" width="16" height="320" fill="{stroke}"/>
  {pump(390, 370, body=body, screen=stroke, cls=cls)}{pump(510, 370, body=body, screen=stroke, cls=cls)}
  <rect x="40" y="560" width="820" height="10" rx="5" fill="{stroke}" opacity=".5"/>'''


GRAIN = ('<svg class="abs" width="1080" height="1920" style="left:0;top:0;opacity:.22">'
         '<filter id="gr{n}"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/></filter>'
         '<rect width="1080" height="1920" filter="url(#gr{n})"/></svg>')

# ---------------------------------------------------------------- escenas

def scene(i, inner, bg=""):
    s, e = SC[i]
    return (f'<div id="s{i}" class="clip scene" data-start="{s:.3f}" data-duration="{e - s:.3f}" '
            f'data-track-index="{1 + i % 2}">{bg}<div class="inner" id="in{i}">{inner}</div></div>')


def kenburns(id_, i, z0=1.18, z1=1.04, dx=30):
    s, e = SC[i]
    A(f'tl.fromTo("#{id_}i", {{scale:{z0}, x:{-dx}}}, {{scale:{z1}, x:{dx}, duration:{e - s + .3:.3f}, ease:"none", immediateRender:false}}, {s:.3f});')


def shake(i, t, amp=16):
    A(f'tl.fromTo("#in{i}", {{x:0}}, {{x:{amp}, duration:.035, yoyo:true, repeat:7, ease:"sine.inOut", immediateRender:false}}, {t:.3f});')


def slam(sel, t, rot=0, s0=2.6, dur=.4):
    A(f'tl.fromTo("{sel}", {{scale:{s0}, opacity:0, rotation:{rot - 14}}}, {{scale:1, opacity:1, rotation:{rot}, duration:{dur}, ease:"back.out(1.7)"}}, {t:.3f});')


def pop(sel, t, rot=0):
    A(f'tl.fromTo("{sel}", {{scale:0, rotation:{rot - 18}}}, {{scale:1, rotation:{rot}, duration:.42, ease:"back.out(2.6)"}}, {t:.3f});')


S = []

# 0 · gancho: fotos reales + título
S.append(scene(0, f'''
{bleed("h0a", "gas-si")}{bleed("h0b", "IMG_2553")}{bleed("h0c", "IMG_2735")}
<div class="shade"></div>
{center(190, "GASOTICA", "title", "t0")}
{center(660, "¿Solo 2 islas?", "sticker", "q0")}
'''))
for k in ("h0a", "h0b", "h0c"):
    kenburns(k, 0, 1.25, 1.08, 24)
t_b, t_c = W(0, "gasotica") - .08, W(0, "empezo") - .05
A(f'tl.set("#h0b", {{opacity:0}}, 0); tl.set("#h0b", {{opacity:1}}, {t_b:.3f});')
A(f'tl.set("#h0c", {{opacity:0}}, 0); tl.set("#h0c", {{opacity:1}}, {t_c:.3f});')
A(f'tl.fromTo("#h0b", {{scale:1.3}}, {{scale:1, duration:.5, ease:"expo.out", immediateRender:false}}, {t_b:.3f});')
A(f'tl.fromTo("#h0c", {{scale:1.3}}, {{scale:1, duration:.5, ease:"expo.out", immediateRender:false}}, {t_c:.3f});')
slam("#t0", W(0, "gasotica") - .12, 0, 3.2, .45); cue(W(0, "gasotica") - .12, "boom"); shake(0, W(0, "gasotica") + .1)
cue(t_c, "whoosh", .7)
A(f'tl.to("#h0ci", {{filter:"grayscale(1) brightness(.75)", duration:.4}}, {W(0, "dos") - .1:.3f});')
pop("#q0", W(0, "islas") - .1, -6); cue(W(0, "islas") - .1, "pop")

# 1 · años 70 (recreación ilustrada, sepia)
paper = f'<div class="paper"></div>{GRAIN.format(n=1)}<div class="vignette"></div><div class="flick" id="fk1"></div>'
S.append(scene(1, f'''
<div class="abs tagold" id="tg1" style="left:60px;top:150px">ANTES</div>
<div class="abs tiny ink" style="left:64px;top:240px">Recreación ilustrada</div>
{center(300, "Años 70", "ribbon", "r1")}
{center(520, "Zona Sur · Costa Rica", "label-s", "z1")}
<svg id="st1" class="abs" style="left:140px;top:560px" width="800" height="569" viewBox="0 0 900 640">{old_station(cls="p1")}</svg>
<div class="abs label-s" id="l1a" style="left:80px;top:610px">2 dispensadores</div>
<svg class="abs" style="left:240px;top:1060px" width="600" height="170" viewBox="0 0 600 170">
  {"".join(person(90 + k * 140, 150, RUST if k % 2 else INK, cls="pe1") for k in range(4))}
</svg>
{center(1250, "≈ 4 empleados", "label-s", "l1c")}
''', bg=paper))
A(f'tl.to("#fk1", {{opacity:.25, duration:.07, yoyo:true, repeat:{int((SC[1][1] - SC[1][0]) / .07)}, ease:"steps(1)"}}, {SC[1][0]:.3f});')
pop("#tg1", SC[1][0] + .1, -4)
A(f'tl.from("#r1", {{scaleX:0, duration:.4, ease:"power3.out"}}, {SC[1][0] + .05:.3f});')
A(f'tl.to("#r1", {{scrambleText:{{text:"Años 70", chars:"0123456789", speed:.6}}, duration:.5}}, {W(1, "anos") - .15:.3f});')
A(f'tl.from("#z1", {{opacity:0, y:20, duration:.3}}, {W(1, "zona") - .1:.3f});')
A(f'tl.from("#st1", {{y:120, opacity:0, duration:.45, ease:"power3.out"}}, {SC[1][0] + .25:.3f});')
A(f'tl.from("#st1 .p1", {{scale:0, transformOrigin:"50% 100%", stagger:.14, duration:.42, ease:"back.out(2.8)"}}, {W(1, "dos") - .08:.3f});')
cue(W(1, "dos") - .08, "pop", .7); cue(W(1, "dos") + .06, "pop", .7)
A(f'tl.from("#l1a", {{opacity:0, x:-40, duration:.3}}, {W(1, "dispensadores"):.3f});')
A(f'tl.from(".pe1", {{scale:0, transformOrigin:"50% 100%", stagger:.1, duration:.36, ease:"back.out(2.8)"}}, {W(1, "cuatro") - .2:.3f});')
A(f'tl.to(".pe1", {{y:-26, duration:.16, yoyo:true, repeat:3, stagger:.08, ease:"power1.out"}}, {W(1, "empleados") + .1:.3f});')
pop("#l1c", W(1, "empleados"), 4); cue(W(1, "empleados"), "pop", .6)

# 2 · 2001
S.append(scene(2, f'''
<div class="flash" id="fl2"></div>
<svg id="rays2" class="abs" style="left:-460px;top:-160px" width="2000" height="2000" viewBox="-1000 -1000 2000 2000">
  {"".join(f'<rect x="-14" y="-980" width="28" height="560" rx="14" fill="{YELLOW}" opacity=".18" transform="rotate({k * 30})"/>' for k in range(12))}
</svg>
{center(220, "1970", "year", "y2")}
{center(560, "La familia", "kicker", "k2")}
{center(650, "Fonseca Molina", "name", "n2")}
{center(970, "¡Nueva etapa!", "stamp", "sp2")}
'''))
A(f'tl.fromTo("#fl2", {{opacity:1}}, {{opacity:0, duration:.4, ease:"power2.out"}}, {SC[2][0]:.3f});'); cue(SC[2][0], "boom", .8)
A(f'tl.to("#rays2", {{rotation:40, duration:{SC[2][1] - SC[2][0]:.3f}, ease:"none"}}, {SC[2][0]:.3f});')
A(f'tl.to("#y2", {{scrambleText:{{text:"2001", chars:"0123456789", speed:.7}}, duration:.6}}, {W(2, "dos") - .2:.3f});')
A(f'tl.fromTo("#y2", {{scale:.6}}, {{scale:1, duration:.6, ease:"back.out(2)", immediateRender:false}}, {W(2, "dos") - .2:.3f});')
A(f'tl.from("#k2", {{opacity:0, y:20, duration:.25}}, {W(2, "familia") - .2:.3f});')
A('const n2 = SplitText.create("#n2", {type:"words"});')
A(f'tl.from(n2.words, {{y:110, opacity:0, rotation:6, stagger:.2, duration:.42, ease:"back.out(2.2)"}}, {W(2, "fonseca") - .2:.3f});')
slam("#sp2", W(2, "compro") - .05, -6, 3, .38); cue(W(2, "compro") - .05, "boom"); shake(2, W(2, "compro") + .2, 20)
A(f'tl.fromTo("#rays2", {{scale:.6}}, {{scale:1.25, duration:.6, ease:"expo.out", immediateRender:false}}, {W(2, "transformo") - .1:.3f});')
A(f'tl.to("#rays2 rect", {{opacity:.42, duration:.15, yoyo:true, repeat:1}}, {W(2, "transformo") - .1:.3f});')

# 3 · antes vs ahora
S.append(scene(3, f'''
{center(150, "Antes vs ahora", "kicker", "k3")}
<div class="abs ba" id="ba3">
  <img src="assets/photos/gas-si.jpg" id="ba3p" class="cover">
  <div class="baold" id="ba3o">{GRAIN.format(n=3)}<svg width="960" height="600" viewBox="0 0 900 600" style="position:absolute;left:0;top:0">{old_station(cls="po3")}</svg></div>
  <div class="bar" id="ba3b"><div class="knob">◀ ▶</div></div>
  <div class="balab" style="left:24px">ANTES</div><div class="balab yel" style="right:24px">AHORA</div>
</div>
<div class="abs badge big" id="x3" style="left:60px;top:880px">×3</div>
{photo("c3", "IMG_2585", 300, 900, 720, 380, 30, "box-shadow:0 18px 0 rgba(0,0,0,.3);")}
<div class="abs badge" id="b3" style="left:620px;top:1190px">5 islas</div>
<svg class="abs" style="left:240px;top:840px" width="820" height="480" viewBox="0 0 820 480">
  {"".join(star(x, y, s) for x, y, s in ((60, 90, 1.1), (790, 60, 1.3), (760, 440, .9), (420, 30, .8), (90, 420, .7)))}
</svg>
'''))
A(f'tl.from("#ba3", {{y:160, opacity:0, rotation:-3, duration:.4, ease:"power3.out"}}, {SC[3][0] + .02:.3f});')
A(f'tl.fromTo("#ba3o", {{clipPath:"inset(0% 0% 0% 0%)"}}, {{clipPath:"inset(0% 100% 0% 0%)", duration:.9, ease:"power2.inOut", immediateRender:false}}, {W(3, "triplicaron") - .05:.3f});')
A(f'tl.fromTo("#ba3b", {{x:0}}, {{x:-952, duration:.9, ease:"power2.inOut", immediateRender:false}}, {W(3, "triplicaron") - .05:.3f});')
A(f'tl.fromTo("#ba3p", {{scale:1.2}}, {{scale:1.0, duration:{SC[3][1] - SC[3][0]:.3f}, ease:"none", immediateRender:false}}, {SC[3][0]:.3f});')
cue(W(3, "triplicaron") - .05, "swipe")
pop("#x3", W(3, "espacio") - .05, -10); cue(W(3, "espacio") - .05, "pop"); shake(3, W(3, "espacio") + .1, 12)
A(f'tl.fromTo("#c3", {{y:1100, rotation:12}}, {{y:0, rotation:3, duration:.45, ease:"back.out(1.4)"}}, {W(3, "cinco") - .2:.3f});'); cue(W(3, "cinco") - .2, "whoosh", .8)
pop("#b3", W(3, "islas") - .05, 6); cue(W(3, "islas") - .05, "pop")
A(f'tl.fromTo("#c3i", {{scale:1}}, {{scale:1.22, duration:.35, ease:"expo.out", immediateRender:false}}, {W(3, "tecnologia") - .05:.3f});')
A(f'tl.from("#s3 .spark", {{scale:0, rotation:-120, transformOrigin:"50% 50%", stagger:.06, duration:.4, ease:"back.out(3)"}}, {W(3, "tecnologia"):.3f});')
cue(W(3, "tecnologia"), "sparkle")

# 4 · servicios en polaroids
SERV = [("taller", "IMG_6042", "Taller"), ("llantas", "IMG_2691", "Llantas"), ("repuestos", "IMG_2716", "Repuestos"),
        ("baterias", "IMG_3312", "Baterías"), ("cajero", "IMG_3320", "Cajero"), ("soda", "IMG_3371", "Soda"),
        ("reciclaje", "IMG_2560", "Reciclaje")]
ROT = [-7, 5, -4, 7, -5, 4, -2]
JIT = [(-40, 20), (40, 60), (-30, 90), (50, 40), (-50, 70), (30, 30), (0, 60)]
polas = "".join(polaroid(f"pl{k}", src, lab, 140 + JIT[k][0], 300 + JIT[k][1]) for k, (_, src, lab) in enumerate(SERV))
S.append(scene(4, f'''
{center(170, "Hoy tiene…", "kicker", "k4")}
{polas}
'''))
A(f'tl.from("#k4", {{opacity:0, y:20, duration:.25}}, {SC[4][0] + .05:.3f});')
for k, (word, _, _) in enumerate(SERV):
    t = W(4, word) - .1
    A(f'tl.fromTo("#pl{k}", {{scale:1.9, opacity:0, rotation:{ROT[k] + 22}}}, {{scale:1, opacity:1, rotation:{ROT[k]}, duration:.32, ease:"back.out(1.5)"}}, {t:.3f});')
    cue(t + .05, "shutter")
    if k:
        A(f'tl.to("#pl{k - 1}", {{filter:"brightness(.7)", duration:.25}}, {t:.3f});')
shake(4, W(4, "reciclaje") + .05, 10)

# 5 · cuarenta personas
grid = ""
for k in range(40):
    r, c = divmod(k, 8)
    grid += person(55 + c * 110, 112 + r * 124, YELLOW if k < 4 else WHITE, cls="pe5" if k >= 4 else "pe5o", s=0.72)
S.append(scene(5, f'''
{bleed("b5", "IMG_2609")}
<div class="tint"></div>
{center(160, "Hoy · San Isidro", "kicker", "k5")}
{center(250, '<span id="cnt5">4</span>', "count")}
{center(510, "personas trabajando", "sub", "sub5")}
<svg class="abs" style="left:100px;top:600px" width="880" height="640" viewBox="0 0 880 640">{grid}</svg>
'''))
kenburns("b5", 5, 1.2, 1.05, 20)
A(f'tl.from("#k5", {{opacity:0, y:20, duration:.25}}, {W(5, "san") - .2:.3f});')
A(f'tl.from(".pe5o", {{scale:0, transformOrigin:"50% 100%", stagger:.05, duration:.3, ease:"back.out(2.5)"}}, {SC[5][0] + .15:.3f});')
A(f'tl.fromTo("#cnt5", {{innerText:4}}, {{innerText:40, snap:{{innerText:1}}, duration:.8, ease:"power2.out", immediateRender:false}}, {W(5, "cuarenta") - .3:.3f});')
A(f'tl.from(".pe5", {{scale:0, transformOrigin:"50% 100%", stagger:.018, duration:.26, ease:"back.out(2.5)"}}, {W(5, "cuarenta") - .3:.3f});')
A(f'tl.fromTo("#cnt5", {{scale:1}}, {{scale:1.25, duration:.14, yoyo:true, repeat:1, ease:"power2.out", immediateRender:false}}, {W(5, "cuarenta") + .5:.3f});')
cue(W(5, "cuarenta") - .3, "riser", .6); cue(W(5, "cuarenta") + .5, "ding")
A(f'tl.from("#sub5", {{opacity:0, y:20, duration:.25}}, {W(5, "personas") - .1:.3f});')

# 6 · tres estaciones con fotos reales
ST = [("p6a", "IMG_2547", "San Isidro", "Pérez Zeledón", "san", -1), ("p6b", "gas-hf", "Fonseca Hnos.", "Zona Sur", "fonseca", 1),
      ("p6c", "gas-brunca", "Brunca", "Zona Sur", "brunca", -1)]
panels = ""
for k, (id_, src, name, place, _, _) in enumerate(ST):
    y = 330 + k * 320
    panels += (photo(id_, src, 60, y, 960, 290, 30) +
               f'<div class="abs stlab" id="{id_}l" style="left:90px;top:{y + 190}px"><b>{k + 1}</b>{name}<small>{place}</small></div>')
S.append(scene(6, f'''
{center(130, "3 estaciones", "title2", "t6")}
{panels}
'''))
slam("#t6", W(6, "tres") - .12, 0, 2.4, .38); cue(W(6, "tres") - .12, "boom", .7)
for k, (id_, _, _, _, word, side) in enumerate(ST):
    t = W(6, word) - .15
    A(f'tl.fromTo("#{id_}", {{x:{side * 1100}}}, {{x:0, duration:.4, ease:"power4.out"}}, {t:.3f});')
    A(f'tl.fromTo("#{id_}i", {{scale:1.3}}, {{scale:1.05, duration:{SC[6][1] - t:.3f}, ease:"power1.out", immediateRender:false}}, {t:.3f});')
    A(f'tl.from("#{id_}l", {{opacity:0, y:30, duration:.25}}, {t + .25:.3f});')
    cue(t, "whoosh")

# 7 · noticia 1: #LlenosDeEsperanza (88 Stereo, 2020)
S.append(scene(7, f'''
{bleed("b7", "IMG_2568", "filter:blur(6px) brightness(.55)")}
<div class="abs live" id="lv7"><i></i>En las noticias</div>
<div class="abs news" id="nw7">
  <div class="src">88 Stereo · 10 de agosto de 2020</div>
  <div class="hl" id="hl7">Empresas generaleñas crean campaña de esperanza ante el COVID-19</div>
  <div class="tagchip" id="tc7">#LlenosDeEsperanza</div>
  <div class="det" id="dt7">Grupo Gasotica apoyó la colocación de <b>lavamanos</b> y <b>alcohol en gel</b> en San Isidro</div>
</div>
'''))
kenburns("b7", 7, 1.15, 1.05, 15)
A(f'tl.from("#lv7", {{opacity:0, x:-60, duration:.3}}, {SC[7][0] + .05:.3f});')
A(f'tl.to("#lv7 i", {{opacity:.2, duration:.3, yoyo:true, repeat:{int((SC[7][1] - SC[7][0]) / .3)}, ease:"steps(1)"}}, {SC[7][0]:.3f});')
A(f'tl.from("#nw7", {{y:400, rotation:6, opacity:0, duration:.45, ease:"back.out(1.3)"}}, {SC[7][0] + .1:.3f});'); cue(SC[7][0] + .1, "whoosh")
A('const hl7 = SplitText.create("#hl7", {type:"words"});')
A(f'tl.from(hl7.words, {{opacity:0, y:24, stagger:.06, duration:.2}}, {SC[7][0] + .45:.3f});')
for k in range(8):
    cue(SC[7][0] + .45 + k * .12, "tick", .6)
pop("#tc7", W(7, "llenos") - .1, -3); cue(W(7, "llenos") - .1, "pop")
A(f'tl.from("#dt7", {{opacity:0, y:24, duration:.3}}, {W(7, "apoyo") - .1:.3f});')

# 8 · noticia 2: punto de cierre del MOPT (La Nación, 2025)
S.append(scene(8, f'''
{bleed("b8", "IMG_1575", "filter:blur(6px) brightness(.5)")}
{center(170, "Punto de referencia", "sticker blue", "rf8")}
<div class="abs news" id="nw8" style="top:360px">
  <div class="src">La Nación · 28 de octubre de 2025</div>
  <div class="hl">MOPT suspenderá de forma preventiva el paso por el Cerro de la Muerte</div>
  <div class="quote8">“…los cierres se aplicarán en <span class="mark"><i id="mk8"></i><b>Gasotica</b></span>…”</div>
</div>
<svg id="mt8" class="abs" style="left:640px;top:1040px" width="340" height="230" viewBox="0 0 340 230">
  <path d="M10 220 L120 60 L170 120 L220 40 L330 220 Z" fill="#5b7a99"/><path d="M220 40 L245 80 L200 80 Z M120 60 L140 90 L100 90 Z" fill="#fff"/>
  <g id="bar8"><rect x="60" y="170" width="220" height="34" rx="8" fill="#fff"/>
  {"".join(f'<rect x="{70 + k * 44}" y="170" width="22" height="34" fill="{RED}" transform="skewX(-20)"/>' for k in range(5))}
  <rect x="80" y="204" width="12" height="20" fill="#ccc"/><rect x="248" y="204" width="12" height="20" fill="#ccc"/></g>
</svg>
'''))
kenburns("b8", 8, 1.15, 1.05, 15)
pop("#rf8", W(8, "referencia") - .15, -4); cue(W(8, "referencia") - .15, "pop")
A(f'tl.from("#nw8", {{y:420, rotation:-6, opacity:0, duration:.45, ease:"back.out(1.3)"}}, {SC[8][0] + .1:.3f});'); cue(SC[8][0] + .1, "whoosh")
A(f'tl.from("#mk8", {{scaleX:0, transformOrigin:"0% 50%", duration:.4, ease:"power2.out"}}, {W(8, "cierre") - .1:.3f});')
A(f'tl.fromTo("#nw8 .quote8", {{scale:1}}, {{scale:1.06, duration:.16, yoyo:true, repeat:1, immediateRender:false}}, {W(8, "cierre") + .2:.3f});')
cue(W(8, "cierre") - .1, "swipe", .6)
A(f'tl.from("#mt8", {{y:200, opacity:0, duration:.4, ease:"back.out(1.6)"}}, {W(8, "cerro") - .2:.3f});')
A(f'tl.from("#bar8", {{scaleX:0, transformOrigin:"50% 50%", duration:.3, ease:"back.out(2)"}}, {W(8, "muerte") - .05:.3f});')
cue(W(8, "muerte") - .05, "pop")

# 9 · cierre con logo
tiles = ""
for k, src in enumerate(["gas-si", "IMG_2735", "IMG_6042", "IMG_3371", "IMG_6587", "IMG_2593"]):
    r, c = divmod(k, 2)
    tiles += photo(f"g9t{k}", src, c * 540, r * 640, 540, 640, 0)
S.append(scene(9, f'''
<div class="abs" style="left:0;top:0;width:1080px;height:1920px">{tiles}</div>
<div class="tint dark"></div>
<div class="abs" style="left:0;top:190px;width:1080px;text-align:center">
  <span class="chip2" id="a9">2 islas</span><span class="arrow9" id="ar9">→</span><span class="chip2 gold" id="b9">3 estaciones</span>
</div>
<img id="logo9" class="abs" src="assets/photos/logo-gasotica.png" style="left:160px;top:400px;width:760px">
{center(830, "Encuéntrenos en la Zona Sur<br>de Costa Rica", "sub", "tag9")}
<div class="abs bubble" id="bb9">¿Ya la conocías? ¡Cuéntanos en los comentarios!</div>
'''))
A(f'tl.from("#s9 .photo", {{scale:0, opacity:0, stagger:.06, duration:.35, ease:"back.out(1.6)"}}, {SC[9][0] + .02:.3f});')
pop("#a9", W(9, "dos") - .1); cue(W(9, "dos") - .1, "pop", .7)
A(f'tl.from("#ar9", {{opacity:0, x:-40, duration:.25}}, {W(9, "tres") - .3:.3f});')
pop("#b9", W(9, "tres") - .1); cue(W(9, "tres") - .1, "pop", .7)
slam("#logo9", W(9, "gasotica") - .15, 0, 2.8, .45); cue(W(9, "gasotica") - .15, "boom"); shake(9, W(9, "gasotica") + .1, 18)
A(f'tl.from("#tag9", {{opacity:0, y:20, duration:.35}}, {W(9, "gasotica") + .5:.3f});')
pop("#bb9", W(9, "conocias") - .2, -2); cue(W(9, "conocias") - .2, "ding")
A(f'tl.to("#in9", {{opacity:0, duration:.5}}, {DUR - .5:.3f});')

# entradas de escena, movimiento lento y "whoosh" en cada corte
for i in range(len(SC)):
    s, e = SC[i]
    A(f'tl.from("#in{i}", {{opacity:0, scale:1.08, duration:.22, ease:"power2.out"}}, {s:.3f});')
    A(f'tl.fromTo("#in{i}", {{scale:1}}, {{scale:1.03, duration:{e - s:.3f}, ease:"none", immediateRender:false}}, {s + .22:.3f});')
    if i:
        cue(s - .18, "whoosh", .9)

# fondo: franjas en movimiento + barra de progreso
A(f'tl.fromTo("#stripes", {{x:0}}, {{x:-700, duration:{DUR:.3f}, ease:"none"}}, 0);')
A(f'tl.fromTo("#prog", {{scaleX:0}}, {{scaleX:1, duration:{DUR:.3f}, ease:"none"}}, 0);')

HTML = f'''<!doctype html>
<html lang="es" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="vendor/gsap.min.js"></script>
<script src="vendor/SplitText.min.js"></script>
<script src="vendor/ScrambleTextPlugin.min.js"></script>
<script src="vendor/DrawSVGPlugin.min.js"></script>
<style>
@font-face {{ font-family:"Inter Display"; font-weight:900; src:url("assets/fonts/InterDisplay-Black.otf") format("opentype"); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; background:{NAVY}; }}
#root {{ position:relative; width:1080px; height:1920px; font-family:"Inter", sans-serif; color:{WHITE}; }}
.clip {{ position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; }}
#bg {{ background: radial-gradient(120% 80% at 50% 25%, {BLUE} 0%, {NAVY} 65%, #050f24 100%); z-index:0; }}
#stripes {{ position:absolute; left:-600px; top:-600px; width:3000px; height:3200px; transform:rotate(-24deg);
  background: repeating-linear-gradient(90deg, rgba(255,255,255,.045) 0 70px, transparent 70px 160px); }}
#progc {{ z-index:20; height:14px; }}
#prog {{ position:absolute; left:0; top:0; width:1080px; height:12px; background:{YELLOW}; transform-origin:0 50%; }}
.scene {{ z-index:2; }}
.inner {{ position:absolute; inset:0; transform-origin:50% 40%; }}
.abs {{ position:absolute; }}
.center {{ position:absolute; left:0; width:1080px; text-align:center; }}
.center > span {{ display:inline-block; }}
.photo {{ position:absolute; overflow:hidden; background:#000; }}
.photo img, img.cover {{ width:100%; height:100%; object-fit:cover; display:block; }}
.bleed {{ left:0; top:0; width:1080px; height:1920px; border-radius:0; }}
.shade {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(5,15,36,.85) 0%, rgba(5,15,36,.1) 32%, rgba(5,15,36,.15) 60%, rgba(5,15,36,.85) 100%); }}
.tint {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(10,31,68,.88), rgba(10,31,68,.62) 45%, rgba(10,31,68,.9)); }}
.tint.dark {{ background:rgba(5,15,36,.72); }}
.kicker {{ font-weight:800; font-size:40px; letter-spacing:.16em; text-transform:uppercase; color:{NAVY};
  background:{YELLOW}; padding:14px 34px; border-radius:999px; box-shadow:0 8px 0 rgba(0,0,0,.25); }}
.title {{ font-family:"Inter Display"; font-weight:900; font-size:176px; letter-spacing:-.01em; line-height:1;
  color:{WHITE}; text-shadow:6px 6px 0 {BLUE}, 12px 12px 0 rgba(0,0,0,.35); }}
.title2 {{ font-family:"Inter Display"; font-weight:900; font-size:150px; color:{YELLOW}; letter-spacing:-.02em; line-height:1.1;
  text-shadow:8px 8px 0 rgba(0,0,0,.3); }}
.sticker {{ font-family:"Inter Display"; font-weight:900; font-size:96px; background:{YELLOW}; color:{NAVY}; padding:18px 44px;
  border-radius:30px; box-shadow:10px 12px 0 rgba(0,0,0,.35); white-space:nowrap; }}
.sticker.blue {{ background:{BRIGHT}; color:{WHITE}; font-size:72px; }}
.badge {{ font-family:"Inter Display"; font-weight:900; font-size:76px; background:{YELLOW}; color:{NAVY}; padding:14px 38px;
  border-radius:28px; box-shadow:0 12px 0 rgba(0,0,0,.3); z-index:3; }}
.badge.big {{ font-size:140px; padding:6px 40px; }}
.paper {{ position:absolute; inset:0; background:{PAPER}; }}
.vignette {{ position:absolute; inset:0; background:radial-gradient(90% 70% at 50% 45%, transparent 55%, rgba(74,52,35,.6) 100%); }}
.flick {{ position:absolute; inset:0; background:#2a1c10; opacity:0; z-index:4; pointer-events:none; }}
.tagold {{ font-family:"Inter Display"; font-weight:900; font-size:64px; color:{PAPER}; background:{INK}; padding:6px 28px; border-radius:14px; z-index:5; }}
.tiny {{ font-size:28px; font-weight:700; opacity:.7; z-index:5; }}
.ink {{ color:{INK}; }}
.ribbon {{ font-family:"Inter Display"; font-weight:900; font-size:150px; color:{PAPER}; background:{RUST}; padding:6px 56px;
  border-radius:18px; box-shadow:10px 12px 0 {INK}; }}
.label-s {{ white-space:nowrap; font-weight:800; font-size:46px; color:{INK}; background:rgba(255,255,255,.6); padding:8px 22px; border-radius:14px; }}
.year {{ font-family:"Inter Display"; font-weight:900; font-size:300px; color:{YELLOW}; line-height:1; letter-spacing:-.03em;
  text-shadow:0 16px 0 rgba(0,0,0,.3); }}
.name {{ font-family:"Inter Display"; font-weight:900; font-size:130px; line-height:1.05; }}
.stamp {{ font-family:"Inter Display"; font-weight:900; font-size:88px; color:{YELLOW}; border:12px solid {YELLOW}; border-radius:30px;
  padding:6px 40px; text-transform:uppercase; white-space:nowrap; background:rgba(10,31,68,.5); }}
.flash {{ position:absolute; inset:0; background:#fff7e0; z-index:6; pointer-events:none; }}
.ba {{ left:60px; top:260px; width:960px; height:600px; border-radius:40px; overflow:hidden; background:#000;
  box-shadow:0 18px 0 rgba(0,0,0,.3); }}
.baold {{ position:absolute; inset:0; background:{PAPER}; }}
.bar {{ position:absolute; top:0; left:952px; width:8px; height:600px; background:{WHITE}; }}
.knob {{ position:absolute; top:260px; left:-46px; width:100px; height:80px; border-radius:40px; background:{WHITE}; color:{NAVY};
  font-size:30px; font-weight:900; display:flex; align-items:center; justify-content:center; }}
.balab {{ position:absolute; top:22px; font-weight:900; font-size:40px; background:{NAVY}; color:{WHITE}; padding:8px 22px; border-radius:14px; }}
.balab.yel {{ background:{YELLOW}; color:{NAVY}; }}
.pola {{ position:absolute; background:{WHITE}; padding:20px 20px 0; border-radius:14px; box-shadow:0 22px 40px rgba(0,0,0,.45); }}
.pimg {{ overflow:hidden; border-radius:6px; }}
.pimg img {{ width:100%; height:100%; object-fit:cover; display:block; }}
.plab {{ font-family:"Inter Display"; font-weight:900; font-size:66px; color:{NAVY}; text-align:center; padding:10px 0 16px;
  text-transform:uppercase; letter-spacing:.02em; }}
.count {{ font-family:"Inter Display"; font-weight:900; font-size:250px; color:{YELLOW}; line-height:1; text-shadow:0 14px 0 rgba(0,0,0,.35); }}
.sub {{ font-weight:800; font-size:56px; line-height:1.2; text-shadow:0 4px 0 rgba(0,0,0,.4); }}
.stlab {{ font-family:"Inter Display"; font-weight:900; font-size:60px; background:rgba(10,31,68,.85); padding:10px 26px 12px;
  border-radius:20px; line-height:1; display:flex; align-items:center; gap:18px; white-space:nowrap; }}
.stlab b {{ background:{YELLOW}; color:{NAVY}; width:64px; height:64px; border-radius:50%; display:inline-flex; align-items:center;
  justify-content:center; font-size:42px; }}
.stlab small {{ font-family:"Inter"; font-weight:700; font-size:32px; color:{YELLOW}; }}
.live {{ left:70px; top:200px; font-weight:900; font-size:44px; letter-spacing:.12em; text-transform:uppercase; background:{RED};
  padding:12px 30px; border-radius:14px; display:flex; align-items:center; gap:16px; }}
.live i {{ width:22px; height:22px; border-radius:50%; background:{WHITE}; display:inline-block; }}
.news {{ left:70px; top:330px; width:940px; background:{WHITE}; color:{NAVY}; border-radius:36px; padding:44px 48px 50px;
  box-shadow:0 22px 0 rgba(0,0,0,.3); }}
.src {{ font-weight:800; font-size:34px; color:#5d6a72; text-transform:uppercase; letter-spacing:.06em; }}
.hl {{ font-family:"Inter Display"; font-weight:900; font-size:70px; line-height:1.06; margin-top:20px; }}
.tagchip {{ display:inline-block; margin-top:30px; font-weight:900; font-size:52px; background:{BRIGHT}; color:{WHITE}; padding:10px 28px; border-radius:18px; }}
.det {{ margin-top:28px; font-weight:700; font-size:44px; line-height:1.25; color:#24324a; }}
.det b {{ color:{BLUE}; }}
.quote8 {{ margin-top:32px; font-weight:800; font-size:56px; line-height:1.2; color:#24324a; transform-origin:0 50%; }}
.mark {{ position:relative; display:inline-block; padding:0 8px; }}
.mark i {{ position:absolute; left:0; right:0; top:8%; bottom:4%; background:{YELLOW}; z-index:0; border-radius:8px; }}
.mark b {{ position:relative; z-index:1; }}
.chip2 {{ display:inline-block; font-family:"Inter Display"; font-weight:900; font-size:60px; background:rgba(255,255,255,.16);
  padding:14px 28px; border-radius:24px; }}
.chip2.gold {{ background:{YELLOW}; color:{NAVY}; }}
.arrow9 {{ display:inline-block; font-weight:900; font-size:76px; margin:0 16px; color:{YELLOW}; }}
.bubble {{ left:110px; top:1060px; width:860px; text-align:center; font-weight:900; font-size:46px; background:{BRIGHT};
  padding:24px 30px; border-radius:36px; box-shadow:0 12px 0 rgba(0,0,0,.3); }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="1080" data-height="1920">
<div id="bg" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="0"><div id="stripes"></div></div>
{"".join(S)}
<div id="progc" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="3"><div id="prog"></div></div>
</div>
<script>
gsap.registerPlugin(SplitText, ScrambleTextPlugin, DrawSVGPlugin);
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
'''
(P / "hf" / "index.html").write_text(HTML)
(P / "build").mkdir(exist_ok=True)
(P / "build" / "cues.json").write_text(json.dumps({
    "duration": DUR, "scenes": SC,
    "sections": {"vintage": [SC[1][0], SC[2][0]], "drop": W(2, "transformo") - .1,
                 "end": L[-1]["end"], "final_hit": W(9, "gasotica") - .15},
    "cues": sorted(CUES, key=lambda c: c["t"])}, indent=1))

# ---------------------------------------------------------------- subtítulos (libass)
KEY = {"gasotica", "dos", "setenta", "cuatro", "mil", "uno", "fonseca", "molina", "transformo", "triplicaron", "cinco",
       "taller", "llantas", "repuestos", "baterias", "cajero", "soda", "reciclaje", "cuarenta", "tres", "brunca", "isidro",
       "esperanza", "llenos", "mopt", "cierre", "muerte", "referencia", "pandemia"}


def ts(x):
    x = max(0.0, x)
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


chunks = []
for ln in L:
    toks = ln["text"].split()
    words = ln["words"]
    disp = toks if len(toks) == len(words) else [w["w"] for w in words]
    cur = []
    for k, (w, d) in enumerate(zip(words, disp)):
        if cur and (len(cur) >= 3 or sum(len(x[1]) + 1 for x in cur) + len(d) > 16):
            chunks.append(cur); cur = []
        cur.append((w, d))
        brk = re.search(r"[,.:;?!]$", d) or (k + 1 < len(words) and words[k + 1]["s"] - w["e"] > 0.3)
        if brk or k == len(words) - 1:
            chunks.append(cur); cur = []

ev = []
for n, ch in enumerate(chunks):
    s = ch[0][0]["s"] - 0.04
    nxt = chunks[n + 1][0][0]["s"] - 0.04 if n + 1 < len(chunks) else DUR
    e = min(nxt, ch[-1][0]["e"] + 0.45)
    parts = []
    for w, d in ch:
        d2 = re.sub(r"[,.:;]$", "", d).upper()
        parts.append(r"{\c&H0000D2FF&}" + d2 + r"{\c&H00FFFFFF&}" if norm(w["w"]) in KEY else d2)
    ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\pos(540,1415)\\fscx78\\fscy78\\t(0,100,\\fscx104\\fscy104)\\t(100,170,\\fscx100\\fscy100)}}" + " ".join(parts))

ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,98,&H00FFFFFF,&H00FFFFFF,&H00140A05,&H96000000,-1,0,0,0,100,100,0,0,1,9,5,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
(P / "build" / "captions.ass").write_text(ASS)
print(f"hf/index.html ({len(HTML) // 1024} KB, {len(js)} animaciones) · {len(ev)} subtítulos · {len(CUES)} efectos · {DUR:.2f}s")
