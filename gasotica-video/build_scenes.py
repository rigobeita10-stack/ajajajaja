"""Genera la animación (hf/index.html) y los subtítulos (build/captions.ass) desde data/timing.json.

Cada animación se ancla a la palabra exacta de la narración con W(línea, "palabra").
Todo es SVG/HTML dibujado en código y animado con GSAP (HyperFrames hace el render).
"""
import json, re, unicodedata
from pathlib import Path

P = Path(__file__).parent
T = json.loads((P / "data" / "timing.json").read_text())
L = T["lines"]
DUR = T["duration"]

GOLD, CORAL, MINT, WHITE = "#ffc93c", "#ff6b4a", "#3ddc97", "#ffffff"
INK, PAPER, RUST, MUSTARD = "#4a3423", "#efe1bf", "#b5532f", "#c9962b"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def W(i, word, nth=0):
    """Tiempo (s) en que se dice `word` en la línea i."""
    hits = [w for w in L[i]["words"] if norm(w["w"]).startswith(norm(word))]
    if len(hits) <= nth:
        raise KeyError(f"'{word}' no está en la línea {i}: {[w['w'] for w in L[i]['words']]}")
    return hits[nth]["s"]


# límites de escena: el corte cae un poco antes de que empiece cada línea
starts = [0.0] + [l["start"] - 0.25 for l in L[1:]]
ends = starts[1:] + [DUR]
SC = list(zip(starts, ends))

# ---------------------------------------------------------------- piezas SVG

def pump(x, y, body=WHITE, screen="#0f5257", cls="pump", s=1.0):
    return f'''<g transform="translate({x},{y}) scale({s})"><g class="{cls}">
  <rect x="-40" y="0" width="80" height="170" rx="16" fill="{body}"/>
  <rect x="-28" y="18" width="56" height="38" rx="7" fill="{screen}" class="screen"/>
  <rect x="-22" y="74" width="44" height="10" rx="5" fill="{screen}" opacity=".35"/>
  <rect x="-34" y="160" width="68" height="16" rx="5" fill="rgba(0,0,0,.28)"/>
  <path d="M40 46 q34 10 30 64 l0 30" stroke="{body}" stroke-width="9" fill="none" stroke-linecap="round"/>
  <rect x="58" y="132" width="24" height="30" rx="6" fill="{body}"/>
</g></g>'''


def person(x, y, c, cls="pp", s=1.0):
    return (f'<g transform="translate({x},{y}) scale({s})"><g class="{cls}">'
            f'<circle cx="0" cy="-74" r="24" fill="{c}"/><rect x="-28" y="-46" width="56" height="70" rx="24" fill="{c}"/>'
            f'</g></g>')


def star(x, y, s, c=GOLD, cls="spark"):
    return (f'<g transform="translate({x},{y}) scale({s})"><path class="{cls}" fill="{c}" '
            f'd="M0,-30 C4,-6 6,-4 30,0 C6,4 4,6 0,30 C-4,6 -6,4 -30,0 C-6,-4 -4,-6 0,-30Z"/></g>')


def pin(x, y, c, cls):
    return (f'<g transform="translate({x},{y})"><g class="{cls}">'
            f'<path d="M0 0 C-10 -18 -34 -40 -34 -64 a34 34 0 0 1 68 0 C34 -40 10 -18 0 0Z" fill="{c}"/>'
            f'<circle cx="0" cy="-64" r="13" fill="{WHITE}"/></g></g>')


ICONS = {
    "taller": f'''<g transform="rotate(-45 60 60)"><rect x="52" y="44" width="16" height="70" rx="8" fill="#2b4c5c"/>
        <circle cx="60" cy="36" r="26" fill="#2b4c5c"/><rect x="51" y="4" width="18" height="30" rx="3" fill="{WHITE}"/></g>''',
    "llantas": '''<circle cx="60" cy="60" r="52" fill="#23292e"/>
        <circle cx="60" cy="60" r="46" fill="none" stroke="#475259" stroke-width="10" stroke-dasharray="9 7"/>
        <circle cx="60" cy="60" r="26" fill="#c9d1d6"/><circle cx="60" cy="60" r="9" fill="#5d6a72"/>''',
    "aceite": f'''<path d="M60 6 C60 6 20 58 20 80 a40 40 0 0 0 80 0 C100 58 60 6 60 6Z" fill="{MUSTARD}"/>
        <ellipse cx="45" cy="80" rx="9" ry="15" fill="rgba(255,255,255,.5)"/>''',
    "repuestos": ''.join(f'<rect x="51" y="4" width="18" height="24" rx="4" fill="#ff6b4a" transform="rotate({45*k} 60 60)"/>'
                         for k in range(8)) + f'<circle cx="60" cy="60" r="38" fill="{CORAL}"/><circle cx="60" cy="60" r="15" fill="{WHITE}"/>',
    "soda": f'''<path d="M22 46 h64 v32 a32 32 0 0 1 -32 32 a32 32 0 0 1 -32 -32 z" fill="#8a5a3c"/>
        <path d="M86 56 a15 15 0 1 1 0 30" fill="none" stroke="#8a5a3c" stroke-width="9"/>
        <path d="M40 36 q-9 -11 0 -22 M58 36 q-9 -11 0 -22" stroke="#b9c3c8" stroke-width="6" fill="none" stroke-linecap="round"/>''',
}
LABEL = {"taller": "Taller", "llantas": "Llantas", "aceite": "Cambio de aceite", "repuestos": "Repuestos", "soda": "Soda"}

FLAG = ''.join(f'<rect x="0" y="{y}" width="60" height="{h}" fill="{c}"/>' for y, h, c in
               ((0, 7, "#002b7f"), (7, 6, "#fff"), (13, 14, "#ce1126"), (27, 6, "#fff"), (33, 7, "#002b7f")))

# ---------------------------------------------------------------- escenas (HTML)

def scene(i, inner, bg=""):
    s, e = SC[i]
    return (f'<div id="s{i}" class="clip scene" data-start="{s:.3f}" data-duration="{e - s:.3f}" '
            f'data-track-index="{1 + i % 2}">{bg}<div class="inner" id="in{i}">{inner}</div></div>')


def center(y, html, cls="", id_=""):
    return f'<div class="center" style="top:{y}px"><span class="{cls}" id="{id_}">{html}</span></div>'


S = []

# 0 · gancho
S.append(scene(0, f'''
{center(170, "La historia de", "kicker", "k0")}
{center(250, "GASOTICA", "title", "t0")}
<div class="center" style="top:470px"><span class="pill" id="zona"><svg width="60" height="40" viewBox="0 0 60 40" style="border-radius:6px;vertical-align:middle;margin-right:18px">{FLAG}</svg>Zona Sur · Costa Rica</span></div>
<svg id="st0" class="abs" style="left:90px;top:600px" width="900" height="640" viewBox="0 0 900 640">
  <rect x="40" y="560" width="820" height="14" rx="7" fill="rgba(255,255,255,.16)"/>
  <rect x="230" y="150" width="440" height="70" rx="16" fill="{CORAL}"/>
  <rect x="270" y="220" width="20" height="340" fill="#d9e2e6"/><rect x="610" y="220" width="20" height="340" fill="#d9e2e6"/>
  {pump(380, 390, cls="p0")}{pump(520, 390, cls="p0")}
</svg>
<div class="abs badge" id="b0" style="left:735px;top:930px">2 islas</div>
'''))

# 1 · años 70 (sepia)
paper = (f'<div class="paper"></div><svg class="abs" width="1080" height="1920" style="left:0;top:0;opacity:.22">'
         f'<filter id="gr"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="4"/></filter>'
         f'<rect width="1080" height="1920" filter="url(#gr)"/></svg><div class="vignette"></div>')
S.append(scene(1, f'''
<div class="center" style="top:190px"><span class="ribbon" id="r1">Años 70</span></div>
<svg id="st1" class="abs" style="left:140px;top:400px" width="800" height="569" viewBox="0 0 900 640">
  <rect id="plot1" x="150" y="120" width="600" height="470" rx="10" fill="none" stroke="{INK}" stroke-width="7"/>
  <rect x="250" y="160" width="400" height="64" rx="10" fill="{RUST}"/>
  <rect x="285" y="224" width="16" height="320" fill="{INK}"/><rect x="599" y="224" width="16" height="320" fill="{INK}"/>
  {pump(390, 370, body="#f7ecd2", screen=INK, cls="p1")}{pump(510, 370, body="#f7ecd2", screen=INK, cls="p1")}
  <rect x="40" y="560" width="820" height="10" rx="5" fill="{INK}" opacity=".5"/>
</svg>
<div class="abs label-s" id="l1a" style="left:90px;top:420px">2 dispensadores</div>
<div class="abs label-s" id="l1b" style="left:575px;top:420px">terreno pequeño</div>
<svg class="abs" style="left:240px;top:985px" width="600" height="160" viewBox="0 0 600 160">
  {"".join(person(90 + k * 140, 140, RUST if k % 2 else INK, cls="pe1") for k in range(4))}
</svg>
<div class="center" style="top:1165px"><span class="label-s" id="l1c">≈ 4 empleados</span></div>
''', bg=paper))

# 2 · 2001, la familia Fonseca Molina
S.append(scene(2, f'''
<div class="flash" id="fl2"></div>
{center(190, "1970", "year", "y2")}
{center(530, "La familia", "kicker", "k2")}
{center(610, "Fonseca Molina", "name", "n2")}
<svg id="key2" class="abs" style="left:150px;top:900px" width="280" height="240" viewBox="0 0 140 120">
  <circle cx="40" cy="60" r="27" fill="none" stroke="{GOLD}" stroke-width="14"/>
  <rect x="64" y="53" width="70" height="14" rx="6" fill="{GOLD}"/><rect x="112" y="64" width="12" height="22" fill="{GOLD}"/>
  <rect x="94" y="64" width="10" height="15" fill="{GOLD}"/>
</svg>
<svg id="ch2" class="abs" style="left:470px;top:860px" width="480" height="360" viewBox="0 0 480 360">
  <path id="arrow2" d="M40 320 L170 220 L270 260 L430 70" stroke="{MINT}" stroke-width="26" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
  <path id="head2" d="M390 50 L455 45 L448 112 Z" fill="{MINT}"/>
</svg>
'''))

# 3 · expansión
pumps3 = "".join(pump(150 + k * 175, 300, cls="p3") for k in range(5))
sparks3 = "".join(star(x, y, s) for x, y, s in ((110, 250, .9), (880, 230, 1.1), (300, 560, .6), (720, 600, .8), (500, 230, .7)))
S.append(scene(3, f'''
{center(170, "La expansión", "kicker", "k3")}
<svg id="st3" class="abs" style="left:40px;top:420px" width="1000" height="760" viewBox="0 0 1000 760">
  <g id="plot3"><rect x="20" y="520" width="960" height="70" rx="20" fill="rgba(255,255,255,.14)"/>
    <rect x="20" y="520" width="960" height="70" rx="20" fill="none" stroke="{GOLD}" stroke-width="5" stroke-dasharray="20 14"/></g>
  <g id="roof3"><rect x="40" y="130" width="920" height="96" rx="22" fill="{CORAL}"/>
    <rect x="40" y="200" width="920" height="26" rx="10" fill="{GOLD}"/>
    <text x="500" y="196" text-anchor="middle" font-family="Inter Display" font-weight="900" font-size="58" fill="{WHITE}" letter-spacing="6">GASOTICA</text>
    {"".join(f'<rect x="{x}" y="226" width="20" height="300" fill="#d9e2e6"/>' for x in (100, 880))}</g>
  {pumps3}
  {sparks3}
</svg>
<div class="abs badge big" id="x3" style="left:70px;top:330px">×3</div>
<div class="abs badge" id="b3" style="left:700px;top:1050px">5 islas</div>
'''))

# 4 · servicios
cards = ""
for k, (key, (x, y)) in enumerate(zip(ICONS, ((70, 380), (560, 380), (70, 640), (560, 640), (315, 900)))):
    cards += (f'<div class="card abs" id="c4{key}" style="left:{x}px;top:{y}px">'
              f'<svg width="130" height="130" viewBox="0 0 120 120">{ICONS[key]}</svg><span>{LABEL[key]}</span></div>')
S.append(scene(4, f'''
{center(190, "Y llegó mucho más", "kicker", "k4")}
{cards}
'''))

# 5 · cuarenta personas
grid = ""
for k in range(40):
    r, c = divmod(k, 8)
    col = GOLD if k < 4 else WHITE
    grid += person(55 + c * 110, 112 + r * 124, col, cls="pe5" if k >= 4 else "pe5o", s=0.72)
S.append(scene(5, f'''
<div class="center" style="top:170px"><span class="kicker" id="k5">Hoy · San Isidro</span></div>
{center(260, '<span id="cnt5">4</span>', "count", "")}
{center(520, "personas trabajando", "sub", "sub5")}
<svg class="abs" style="left:100px;top:600px" width="880" height="640" viewBox="0 0 880 640">{grid}</svg>
'''))

# 6 · tres estaciones (mapa ilustrativo)
S.append(scene(6, f'''
{center(170, "3 estaciones", "title2", "t6")}
<svg id="map6" class="abs" style="left:40px;top:420px" width="1000" height="820" viewBox="0 0 1000 820">
  <path d="M120,120 C260,40 520,60 640,150 C760,240 900,330 920,480 C940,640 820,780 640,760 C470,740 420,650 300,610 C170,570 60,480 70,330 C75,240 80,160 120,120 Z" fill="#1f7a5a"/>
  <path d="M120,120 C260,40 520,60 640,150 C760,240 900,330 920,480 C940,640 820,780 640,760 C470,740 420,650 300,610 C170,570 60,480 70,330 C75,240 80,160 120,120 Z" fill="none" stroke="#3ddc97" stroke-width="6" opacity=".6"/>
  <path id="road6" d="M330,270 C420,340 520,390 590,470 S680,560 690,590 L800,670" stroke="{GOLD}" stroke-width="12" fill="none" stroke-linecap="round"/>
  {pin(330, 270, CORAL, "pin6a")}{pin(690, 590, CORAL, "pin6b")}{pin(800, 670, CORAL, "pin6c")}
</svg>
<div class="abs maplabel" id="m6a" style="left:120px;top:540px">San Isidro<small>de El General</small></div>
<div class="abs maplabel" id="m6b" style="left:300px;top:990px">Fonseca Hnos.<small>Buenos Aires</small></div>
<div class="abs maplabel" id="m6c" style="left:620px;top:1130px">Brunca<small>Buenos Aires</small></div>
<div class="abs tiny" style="left:70px;top:1215px">Mapa ilustrativo</div>
'''))

# 7 · testimonio
S.append(scene(7, f'''
{center(170, "Lo que dicen los clientes", "kicker", "k7")}
<div class="abs quote" id="q7">
  <div class="qm">“</div>
  <svg id="truck7" width="220" height="132" viewBox="0 0 200 120" style="position:absolute;right:60px;top:60px">
    <rect x="0" y="22" width="122" height="68" rx="8" fill="{GOLD}"/><path d="M122 40 H166 L192 66 V90 H122 Z" fill="{CORAL}"/>
    <path d="M132 48 H162 L180 66 H132 Z" fill="#cfe9f2"/><circle cx="38" cy="96" r="16" fill="#23292e"/><circle cx="160" cy="96" r="16" fill="#23292e"/>
  </svg>
  <div class="qt" id="qt7">…me siento<br><b>de la familia</b>.</div>
  <div class="qa">Cliente con camión</div>
  <div class="chip" id="chip7">10 años</div>
  <svg id="heart7" width="150" height="150" viewBox="0 0 120 120" style="position:absolute;right:70px;bottom:70px">
    <path d="M60 106 L14 60 A26 26 0 0 1 60 22 A26 26 0 0 1 106 60 Z" fill="{CORAL}"/></svg>
</div>
'''))

# 8 · cierre
S.append(scene(8, f'''
<div class="abs" style="left:0;top:180px;width:1080px;text-align:center">
  <span class="chip2" id="a8">2 islas</span><span class="arrow8" id="ar8">→</span><span class="chip2 gold" id="b8">3 estaciones</span>
</div>
<svg id="ic8" class="abs" style="left:390px;top:420px" width="300" height="220" viewBox="0 0 900 640">
  <rect x="160" y="150" width="580" height="80" rx="18" fill="{CORAL}"/>
  <rect x="230" y="230" width="22" height="330" fill="#d9e2e6"/><rect x="648" y="230" width="22" height="330" fill="#d9e2e6"/>
  {pump(360, 390, cls="p8")}{pump(450, 390, cls="p8")}{pump(540, 390, cls="p8")}
  <rect x="80" y="560" width="740" height="16" rx="8" fill="rgba(255,255,255,.25)"/>
</svg>
{center(660, "GASOTICA", "title", "t8")}
<svg class="abs" style="left:240px;top:880px" width="600" height="30" viewBox="0 0 600 30"><path id="ul8" d="M10 15 H590" stroke="{GOLD}" stroke-width="14" stroke-linecap="round"/></svg>
{center(940, "Encuéntrenos en la Zona Sur<br>de Costa Rica", "sub", "tag8")}
<div class="abs bubble" id="bb8">¡Cuéntanos en los comentarios!</div>
'''))

# ---------------------------------------------------------------- animación (GSAP)

js = []
A = js.append


def enter(i):
    s, e = SC[i]
    A(f'tl.from("#in{i}", {{opacity:0, y:46, duration:.32, ease:"power3.out"}}, {s:.3f});')
    A(f'tl.fromTo("#in{i}", {{scale:1}}, {{scale:1.035, duration:{e - s:.3f}, ease:"none", immediateRender:false}}, {s:.3f});')


for i in range(len(SC)):
    enter(i)

# fondo vivo: círculos que flotan
for k in range(9):
    A(f'tl.to("#o{k}", {{y:{-80 - 25 * (k % 4)}, x:{(k % 3 - 1) * 50}, duration:{4 + k % 3}, yoyo:true, repeat:{int(DUR // (4 + k % 3)) + 1}, ease:"sine.inOut"}}, 0);')

# 0
A(f'tl.from("#k0", {{opacity:0, y:30, duration:.4}}, .05);')
A('const t0 = SplitText.create("#t0", {type:"chars"});')
A(f'tl.from(t0.chars, {{y:160, opacity:0, rotation:8, stagger:.05, duration:.55, ease:"back.out(2)"}}, {W(0, "gasotica") - .55:.3f});')
A(f'tl.from("#zona", {{scale:0, opacity:0, duration:.45, ease:"back.out(2.2)"}}, {W(0, "zona") - .1:.3f});')
A(f'tl.from("#st0", {{y:220, opacity:0, duration:.6, ease:"power3.out"}}, {W(0, "empezo") - .3:.3f});')
A(f'tl.from("#st0 .p0", {{scale:0, transformOrigin:"50% 100%", stagger:.18, duration:.45, ease:"back.out(2.5)"}}, {W(0, "dos") - .05:.3f});')
A(f'tl.from("#b0", {{scale:0, rotation:-12, duration:.45, ease:"back.out(2.5)"}}, {W(0, "islas") - .05:.3f});')

# 1
A(f'tl.from("#r1", {{scaleX:0, duration:.45, ease:"power3.out"}}, {SC[1][0] + .1:.3f});')
A(f'tl.to("#r1", {{scrambleText:{{text:"Años 70", chars:"0123456789", speed:.5}}, duration:.6}}, {W(1, "anos") - .2:.3f});')
A(f'tl.from("#st1 .p1", {{scale:0, transformOrigin:"50% 100%", stagger:.15, duration:.45, ease:"back.out(2.5)"}}, {W(1, "dos") - .05:.3f});')
A(f'tl.from("#l1a", {{opacity:0, x:-40, duration:.35}}, {W(1, "dispensadores"):.3f});')
A(f'tl.from("#plot1", {{drawSVG:"0%", duration:.7, ease:"power2.inOut"}}, {W(1, "terreno") - .1:.3f});')
A(f'tl.from("#l1b", {{opacity:0, x:40, duration:.35}}, {W(1, "pequeno") - .1:.3f});')
A(f'tl.from(".pe1", {{scale:0, transformOrigin:"50% 100%", stagger:.12, duration:.4, ease:"back.out(2.5)"}}, {W(1, "cuatro") - .15:.3f});')
A(f'tl.from("#l1c", {{opacity:0, y:20, duration:.35}}, {W(1, "empleados"):.3f});')

# 2
A(f'tl.fromTo("#fl2", {{opacity:1}}, {{opacity:0, duration:.45, ease:"power2.out"}}, {SC[2][0]:.3f});')
A(f'tl.to("#y2", {{scrambleText:{{text:"2001", chars:"0123456789", speed:.6}}, duration:.75}}, {W(2, "dos") - .2:.3f});')
A(f'tl.from("#y2", {{scale:.7, duration:.75, ease:"back.out(1.8)"}}, {W(2, "dos") - .2:.3f});')
A(f'tl.from("#k2", {{opacity:0, y:20, duration:.3}}, {W(2, "familia") - .2:.3f});')
A('const n2 = SplitText.create("#n2", {type:"words"});')
A(f'tl.from(n2.words, {{y:90, opacity:0, stagger:.22, duration:.5, ease:"back.out(2)"}}, {W(2, "fonseca") - .2:.3f});')
A(f'tl.from("#key2", {{rotation:-90, scale:0, transformOrigin:"30% 50%", duration:.55, ease:"back.out(2)"}}, {W(2, "compro") - .15:.3f});')
A(f'tl.from("#arrow2", {{drawSVG:"0%", duration:.6, ease:"power2.out"}}, {W(2, "apostar") - .1:.3f});')
A(f'tl.from("#head2", {{scale:0, transformOrigin:"50% 50%", duration:.3, ease:"back.out(3)"}}, {W(2, "apostar") + .45:.3f});')
A(f'tl.to("#ch2", {{scale:1.15, transformOrigin:"50% 100%", duration:.25, yoyo:true, repeat:1, ease:"power2.out"}}, {W(2, "grande") - .05:.3f});')

# 3
A(f'tl.from("#plot3", {{scaleX:.34, transformOrigin:"50% 50%", duration:.8, ease:"power3.inOut"}}, {W(3, "triplicaron"):.3f});')
A(f'tl.from("#x3", {{scale:0, rotation:-20, duration:.45, ease:"back.out(2.5)"}}, {W(3, "triplicaron") + .35:.3f});')
A(f'tl.from("#roof3", {{y:-700, duration:.6, ease:"bounce.out"}}, {W(3, "techo") - .25:.3f});')
A(f'tl.from("#st3 .p3", {{scale:0, transformOrigin:"50% 100%", stagger:.11, duration:.42, ease:"back.out(2.5)"}}, {W(3, "cinco") - .1:.3f});')
A(f'tl.from("#b3", {{scale:0, rotation:12, duration:.45, ease:"back.out(2.5)"}}, {W(3, "islas"):.3f});')
A(f'tl.to("#st3 .screen", {{fill:"{GOLD}", duration:.2, stagger:.05}}, {W(3, "tecnologia") - .1:.3f});')
A(f'tl.from("#st3 .spark", {{scale:0, rotation:-90, transformOrigin:"50% 50%", stagger:.07, duration:.4, ease:"back.out(3)"}}, {W(3, "tecnologia"):.3f});')

# 4
A(f'tl.from("#k4", {{opacity:0, y:20, duration:.3}}, {SC[4][0] + .1:.3f});')
for key, word in (("taller", "taller"), ("llantas", "llantas"), ("aceite", "aceite"), ("repuestos", "repuestos"), ("soda", "soda")):
    A(f'tl.from("#c4{key}", {{scale:.86, opacity:.14, duration:.42, ease:"back.out(2.2)"}}, {W(4, word) - .12:.3f});')
    A(f'tl.from("#c4{key} svg", {{rotation:-25, duration:.5, ease:"back.out(3)"}}, {W(4, word) - .05:.3f});')

# 5
A(f'tl.from("#k5", {{opacity:0, y:20, duration:.3}}, {W(5, "san") - .2:.3f});')
A(f'tl.from(".pe5o", {{scale:0, transformOrigin:"50% 100%", stagger:.06, duration:.35, ease:"back.out(2.5)"}}, {SC[5][0] + .2:.3f});')
A(f'tl.fromTo("#cnt5", {{innerText:4}}, {{innerText:40, snap:{{innerText:1}}, duration:.9, ease:"power2.out", immediateRender:false}}, {W(5, "cuarenta") - .35:.3f});')
A(f'tl.from(".pe5", {{scale:0, transformOrigin:"50% 100%", stagger:.022, duration:.3, ease:"back.out(2.5)"}}, {W(5, "cuarenta") - .35:.3f});')
A(f'tl.from("#sub5", {{opacity:0, y:20, duration:.3}}, {W(5, "personas") - .1:.3f});')

# 6
A(f'tl.from("#t6", {{scale:0, duration:.45, ease:"back.out(2.2)"}}, {W(6, "tres") - .15:.3f});')
A(f'tl.from("#map6", {{opacity:0, scale:.9, transformOrigin:"50% 50%", duration:.5}}, {SC[6][0] + .05:.3f});')
A(f'tl.from("#road6", {{drawSVG:"0%", duration:{W(6, "brunca") - W(6, "san"):.3f}, ease:"none"}}, {W(6, "san"):.3f});')
for c, w in (("a", "san"), ("b", "fonseca"), ("c", "brunca")):
    A(f'tl.from(".pin6{c}", {{y:-260, opacity:0, duration:.5, ease:"bounce.out"}}, {W(6, w) - .2:.3f});')
    A(f'tl.from("#m6{c}", {{opacity:0, y:20, duration:.3}}, {W(6, w) + .1:.3f});')

# 7
A(f'tl.from("#k7", {{opacity:0, y:20, duration:.3}}, {SC[7][0] + .1:.3f});')
A(f'tl.from("#q7", {{y:120, opacity:0, rotation:-3, duration:.5, ease:"power3.out"}}, {SC[7][0] + .1:.3f});')
A(f'tl.from("#truck7", {{x:-500, duration:.7, ease:"power3.out"}}, {SC[7][0] + .3:.3f});')
A(f'tl.from("#chip7", {{scale:0, duration:.4, ease:"back.out(2.5)"}}, {W(7, "diez") - .1:.3f});')
A(f'tl.from("#qt7 b", {{color:"#9aa7ad", duration:.3}}, {W(7, "familia") - .3:.3f});')
A(f'tl.from("#heart7", {{scale:0, transformOrigin:"50% 50%", duration:.5, ease:"back.out(3)"}}, {W(7, "familia") - .1:.3f});')
A(f'tl.to("#heart7", {{scale:1.18, transformOrigin:"50% 50%", duration:.3, yoyo:true, repeat:3, ease:"sine.inOut"}}, {W(7, "familia") + .45:.3f});')

# 8
A(f'tl.from("#a8", {{scale:0, duration:.4, ease:"back.out(2.5)"}}, {W(8, "dos") - .1:.3f});')
A(f'tl.from("#ar8", {{opacity:0, x:-40, duration:.3}}, {W(8, "tres") - .3:.3f});')
A(f'tl.from("#b8", {{scale:0, duration:.4, ease:"back.out(2.5)"}}, {W(8, "tres") - .1:.3f});')
A(f'tl.from("#ic8", {{y:80, opacity:0, duration:.5, ease:"power3.out"}}, {W(8, "gasotica") - .6:.3f});')
A('const t8 = SplitText.create("#t8", {type:"chars"});')
A(f'tl.from(t8.chars, {{y:140, opacity:0, stagger:.045, duration:.5, ease:"back.out(2)"}}, {W(8, "gasotica") - .3:.3f});')
A(f'tl.from("#ul8", {{drawSVG:"50% 50%", duration:.6, ease:"power3.out"}}, {W(8, "gasotica") + .2:.3f});')
A(f'tl.from("#tag8", {{opacity:0, y:20, duration:.4}}, {W(8, "gasotica") + .5:.3f});')
A(f'tl.from("#bb8", {{scale:0, transformOrigin:"20% 100%", duration:.5, ease:"back.out(2.5)"}}, {W(8, "conocias") - .1:.3f});')
A(f'tl.to("#in8", {{opacity:0, duration:.5}}, {DUR - .5:.3f});')

orbs = "".join(f'<div class="orb" id="o{k}" style="left:{(k * 137) % 1000 - 80}px;top:{(k * 263) % 1800}px;'
               f'width:{220 + (k % 3) * 120}px;height:{220 + (k % 3) * 120}px;'
               f'background:{(GOLD, MINT, CORAL)[k % 3]}"></div>' for k in range(9))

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
html, body {{ width:1080px; height:1920px; overflow:hidden; background:#0b2a3a; }}
#root {{ position:relative; width:1080px; height:1920px; font-family:"Inter", sans-serif; color:{WHITE}; }}
.clip {{ position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; }}
#bg {{ background: radial-gradient(120% 80% at 50% 25%, #11586b 0%, #0b2a3a 60%, #071c27 100%); z-index:0; }}
.orb {{ position:absolute; border-radius:50%; filter:blur(70px); opacity:.16; }}
.scene {{ z-index:2; }}
.inner {{ position:absolute; inset:0; transform-origin:50% 40%; }}
.abs {{ position:absolute; }}
.center {{ position:absolute; left:0; width:1080px; text-align:center; }}
.center > span {{ display:inline-block; }}
.kicker {{ font-weight:800; font-size:40px; letter-spacing:.16em; text-transform:uppercase; color:{GOLD};
  background:rgba(255,255,255,.08); padding:14px 34px; border-radius:999px; }}
.title {{ font-family:"Inter Display"; font-weight:900; font-size:166px; letter-spacing:-.01em; line-height:1;
  text-shadow:0 14px 0 rgba(0,0,0,.25); }}
.title2 {{ font-family:"Inter Display"; font-weight:900; font-size:150px; color:{GOLD}; letter-spacing:-.02em; }}
.pill {{ font-weight:800; font-size:44px; background:{WHITE}; color:#0b2a3a; padding:18px 36px; border-radius:999px; }}
.badge {{ font-family:"Inter Display"; font-weight:900; font-size:72px; background:{GOLD}; color:#0b2a3a; padding:16px 38px;
  border-radius:28px; box-shadow:0 12px 0 rgba(0,0,0,.25); }}
.badge.big {{ font-size:130px; padding:10px 40px; }}
.paper {{ position:absolute; inset:0; background:{PAPER}; }}
.vignette {{ position:absolute; inset:0; background:radial-gradient(90% 70% at 50% 45%, transparent 55%, rgba(74,52,35,.55) 100%); }}
.ribbon {{ font-family:"Inter Display"; font-weight:900; font-size:150px; color:{PAPER}; background:{RUST}; padding:10px 56px;
  border-radius:18px; letter-spacing:.02em; box-shadow:10px 12px 0 {INK}; }}
.label-s {{ white-space:nowrap; font-weight:800; font-size:46px; color:{INK}; background:rgba(255,255,255,.55); padding:8px 22px; border-radius:14px; }}
.year {{ font-family:"Inter Display"; font-weight:900; font-size:300px; color:{GOLD}; line-height:1; letter-spacing:-.03em;
  text-shadow:0 16px 0 rgba(0,0,0,.25); }}
.name {{ font-family:"Inter Display"; font-weight:900; font-size:132px; line-height:1.05; }}
.flash {{ position:absolute; inset:0; background:#fff7e0; z-index:5; pointer-events:none; }}
.card {{ width:450px; height:220px; background:{WHITE}; border-radius:40px; display:flex; align-items:center; gap:22px;
  padding:0 30px; color:#0b2a3a; box-shadow:0 14px 0 rgba(0,0,0,.22); }}
.card span {{ font-weight:900; font-size:50px; line-height:1.05; }}
.count {{ font-family:"Inter Display"; font-weight:900; font-size:250px; color:{GOLD}; line-height:1; }}
.sub {{ font-weight:800; font-size:56px; line-height:1.2; }}
.maplabel {{ font-weight:900; font-size:52px; line-height:1.05; text-shadow:0 4px 0 rgba(0,0,0,.35); }}
.maplabel small {{ display:block; font-weight:700; font-size:34px; color:{GOLD}; }}
.tiny {{ font-size:26px; font-weight:600; opacity:.55; }}
.quote {{ left:90px; top:330px; width:900px; height:860px; background:{WHITE}; border-radius:56px; color:#0b2a3a;
  padding:200px 70px 0; box-shadow:0 18px 0 rgba(0,0,0,.22); }}
.qm {{ position:absolute; left:50px; top:-40px; font-family:"Inter Display"; font-weight:900; font-size:340px; color:{GOLD}; line-height:1; }}
.qt {{ font-family:"Inter Display"; font-weight:900; font-size:96px; line-height:1.08; margin-top:40px; }}
.qt b {{ color:{CORAL}; }}
.qa {{ font-weight:700; font-size:44px; color:#5d6a72; margin-top:40px; }}
.chip {{ display:inline-block; margin-top:30px; font-weight:900; font-size:52px; background:{GOLD}; padding:12px 30px; border-radius:20px; }}
.chip2 {{ display:inline-block; font-family:"Inter Display"; font-weight:900; font-size:66px; background:rgba(255,255,255,.12);
  padding:14px 30px; border-radius:24px; }}
.chip2.gold {{ background:{GOLD}; color:#0b2a3a; }}
.arrow8 {{ display:inline-block; font-weight:900; font-size:80px; margin:0 18px; color:{GOLD}; }}
.bubble {{ left:170px; top:1110px; width:740px; text-align:center; font-weight:900; font-size:46px; background:{CORAL};
  padding:22px 30px; border-radius:36px; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="1080" data-height="1920">
<div id="bg" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="0">{orbs}</div>
{"".join(S)}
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

# ---------------------------------------------------------------- subtítulos (libass)

KEY = {"gasotica", "dos", "setenta", "cuatro", "mil", "uno", "fonseca", "molina", "grande", "triplicaron", "cinco",
       "taller", "llantas", "aceite", "repuestos", "soda", "cuarenta", "tres", "diez", "familia", "brunca", "isidro"}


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
        # una sola línea: máximo 3 palabras y ~16 letras por subtítulo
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
        if norm(w["w"]) in KEY:
            parts.append(r"{\c&H003CC9FF&}" + d2 + r"{\c&H00FFFFFF&}")
        else:
            parts.append(d2)
    ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\pos(540,1415)\\fscx82\\fscy82\\t(0,110,\\fscx100\\fscy100)}}" + " ".join(parts))

ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,98,&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,8,5,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
(P / "build").mkdir(exist_ok=True)
(P / "build" / "captions.ass").write_text(ASS)
print(f"hf/index.html ({len(HTML)//1024} KB, {len(js)} tweens) · build/captions.ass ({len(ev)} subtítulos) · {DUR:.2f}s")
