"""Video: "¿Sabías cómo funciona el motor de tu auto?" + cierre de Gasotica con el logo animado.

Genera hf/index.html (HyperFrames + GSAP), build/captions.ass (subtítulos) y build/cues.json
(marcas de efectos y secciones para la música) a partir de data/timing.json.
Todo está dibujado en código: personajes, motor en corte, camioneta, íconos y el logo
(reconstruido en vectores por trace_logo.py -> data/logo.json).
"""
import json, math, random, re, unicodedata
from pathlib import Path

P = Path(__file__).parent
T = json.loads((P / "data" / "timing.json").read_text())
L = T["lines"]
DUR = T["duration"]
LG = json.loads((P / "data" / "logo.json").read_text())

NAVY, BLUE, DBLUE, YEL, RED, WHITE, ORANGE = "#0a1f44", "#016ed7", "#0b4fa3", "#fff200", "#ee1400", "#ffffff", "#ff8a00"
SKIN_M, SKIN_M2, SKIN_C, SKIN_C2, HAIR_M, HAIR_C = "#c68a5c", "#a86d43", "#f2c391", "#d9a273", "#2a1a10", "#3b2314"


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def _hit(i, word, nth):
    hits = [w for w in L[i]["words"] if norm(w["w"]).startswith(norm(word))]
    if len(hits) <= nth:
        raise KeyError(f"'{word}' no está en la línea {i}: {[w['w'] for w in L[i]['words']]}")
    return hits[nth]


def W(i, word, nth=0):
    return _hit(i, word, nth)["s"]


def WE(i, word, nth=0):
    return _hit(i, word, nth)["e"]


GROUPS = [(0, 4), (5, 11), (12, 14), (15, 15), (16, 16), (17, 18), (19, 19)]
_st = [0.0] + [L[a]["start"] - 0.2 for a, _ in GROUPS[1:]]
_en = _st[1:] + [L[19]["end"] + 0.15]
SC = list(zip(_st, _en)) + [(L[19]["end"] + 0.15, DUR)]
T0 = SC[7][0]  # inicio de la animación del logo

js, CUES = [], []
A = js.append


def cue(t, kind, gain=1.0):
    CUES.append({"t": round(t, 3), "kind": kind, "gain": gain})


# ------------------------------------------------------------------ utilidades de animación
def pop(sel, t, rot=0, dur=.42, s=2.4):
    A(f'tl.fromTo("{sel}", {{scale:0, rotation:{rot - 18}}}, {{scale:1, rotation:{rot}, duration:{dur}, ease:"back.out({s})"}}, {t:.3f});')


def slam(sel, t, rot=0, s0=2.6, dur=.4):
    A(f'tl.fromTo("{sel}", {{scale:{s0}, opacity:0, rotation:{rot - 12}}}, {{scale:1, opacity:1, rotation:{rot}, duration:{dur}, ease:"back.out(1.7)"}}, {t:.3f});')


def fin(sel, t, y=30, dur=.3, x=0):
    A(f'tl.from("{sel}", {{opacity:0, y:{y}, x:{x}, duration:{dur}, ease:"power2.out"}}, {t:.3f});')


def fout(sel, t, dur=.2):
    A(f'tl.to("{sel}", {{opacity:0, duration:{dur}}}, {t:.3f});')


def shake(k, t, amp=16):
    A(f'tl.fromTo("#in{k}", {{x:0}}, {{x:{amp}, duration:.035, yoyo:true, repeat:7, ease:"sine.inOut", immediateRender:false}}, {t:.3f});')


def center(y, html, cls="", id_="", style=""):
    ida = f' id="{id_}"' if id_ else ""
    return f'<div class="center" style="top:{y}px;{style}"><span class="{cls}"{ida}>{html}</span></div>'


def starburst(n, r1, r2, rot=0.0):
    pts = []
    for k in range(2 * n):
        r = r1 if k % 2 == 0 else r2
        a = math.pi * k / n + rot
        pts.append(f"{r * math.sin(a):.1f},{-r * math.cos(a):.1f}")
    return "M" + " L".join(pts) + "Z"


# ------------------------------------------------------------------ personajes
def mechanic(p, vb="0 0 400 480"):
    return f'''<svg viewBox="{vb}" width="100%" height="100%" style="overflow:visible">
<path d="M28 480 C36 392 104 346 200 346 C296 346 364 392 372 480 Z" fill="#1d5fc4"/>
<path d="M120 362 L200 452 L280 362 L254 352 L200 412 L146 352 Z" fill="{YEL}"/>
<path d="M146 352 L200 412 L254 352 Z" fill="{SKIN_M2}"/>
<circle cx="292" cy="432" r="24" fill="{YEL}"/><path d="M281 433 l11 -14 l11 14 a11 11 0 0 1 -22 0z" fill="{BLUE}"/>
<rect x="166" y="282" width="68" height="78" rx="22" fill="{SKIN_M2}"/>
<circle cx="95" cy="214" r="25" fill="{SKIN_M}"/><circle cx="305" cy="214" r="25" fill="{SKIN_M}"/>
<ellipse cx="200" cy="208" rx="106" ry="120" fill="{SKIN_M}"/>
<path d="M96 170 Q98 120 122 112 L122 178 Z M304 170 Q302 120 278 112 L278 178 Z" fill="{HAIR_M}"/>
<path d="M90 152 C90 58 310 58 310 152 Z" fill="#1d5fc4"/>
<path d="M200 74 L200 148" stroke="#16489a" stroke-width="6"/><circle cx="200" cy="68" r="9" fill="{YEL}"/>
<path d="M82 156 Q200 118 318 156 L326 176 Q200 140 74 176 Z" fill="{YEL}"/>
<g id="{p}b"><rect x="128" y="168" width="60" height="13" rx="6.5" fill="{HAIR_M}" transform="rotate(-5 158 174)"/><rect x="212" y="168" width="60" height="13" rx="6.5" fill="{HAIR_M}" transform="rotate(5 242 174)"/></g>
<g id="{p}e"><g id="{p}k">
<ellipse cx="158" cy="210" rx="21" ry="25" fill="#fff"/><circle cx="161" cy="213" r="11.5" fill="#1b1b1f"/><circle cx="165" cy="208" r="4" fill="#fff"/>
<ellipse cx="242" cy="210" rx="21" ry="25" fill="#fff"/><circle cx="245" cy="213" r="11.5" fill="#1b1b1f"/><circle cx="249" cy="208" r="4" fill="#fff"/>
</g></g>
<path d="M200 216 Q186 250 198 256 Q212 258 214 246" stroke="{SKIN_M2}" stroke-width="7" fill="none" stroke-linecap="round"/>
<g id="{p}m"><ellipse cx="200" cy="298" rx="30" ry="21" fill="#5a1414"/><ellipse cx="200" cy="310" rx="16" ry="7" fill="#e0606a"/></g>
<path d="M146 274 Q172 254 200 268 Q228 254 254 274 Q228 284 200 276 Q172 284 146 274 Z" fill="{HAIR_M}"/>
</svg>'''


def client(p, vb="0 0 400 480"):
    return f'''<svg viewBox="{vb}" width="100%" height="100%" style="overflow:visible">
<path d="M70 210 C56 40 344 40 330 210 L352 430 Q200 470 48 430 Z" fill="{HAIR_C}"/>
<path d="M36 480 C46 390 112 352 200 352 C288 352 354 390 364 480 Z" fill="{RED}"/>
<path d="M150 354 Q200 404 250 354 Z" fill="{SKIN_C2}"/>
<rect x="172" y="286" width="56" height="74" rx="20" fill="{SKIN_C2}"/>
<ellipse cx="200" cy="210" rx="100" ry="116" fill="{SKIN_C}"/>
<circle cx="104" cy="262" r="10" fill="{YEL}"/><circle cx="296" cy="262" r="10" fill="{YEL}"/>
<path d="M98 202 C84 60 310 50 306 198 C282 150 226 126 168 150 C140 162 116 178 98 202 Z" fill="{HAIR_C}"/>
<g id="{p}b"><path d="M132 174 Q158 160 184 170" stroke="{HAIR_C}" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M216 170 Q242 160 268 174" stroke="{HAIR_C}" stroke-width="8" fill="none" stroke-linecap="round"/></g>
<g id="{p}e"><g id="{p}k">
<ellipse cx="158" cy="212" rx="20" ry="24" fill="#fff"/><circle cx="160" cy="215" r="11" fill="#3a2a1e"/><circle cx="164" cy="210" r="4" fill="#fff"/>
<ellipse cx="242" cy="212" rx="20" ry="24" fill="#fff"/><circle cx="244" cy="215" r="11" fill="#3a2a1e"/><circle cx="248" cy="210" r="4" fill="#fff"/>
<path d="M140 198 l-11 -8 M147 191 l-6 -11 M260 198 l11 -8 M253 191 l6 -11" stroke="#1b1b1f" stroke-width="4" stroke-linecap="round"/>
</g></g>
<ellipse cx="134" cy="254" rx="20" ry="11" fill="#ff7a8a" opacity=".35"/><ellipse cx="266" cy="254" rx="20" ry="11" fill="#ff7a8a" opacity=".35"/>
<path d="M200 224 Q192 246 200 250 Q208 250 210 244" stroke="{SKIN_C2}" stroke-width="6" fill="none" stroke-linecap="round"/>
<g id="{p}m"><ellipse cx="200" cy="286" rx="26" ry="18" fill="#7a1f2b" stroke="#d64b5f" stroke-width="5"/><ellipse cx="200" cy="296" rx="13" ry="6" fill="#ff8a95"/></g>
</svg>'''


INST = []  # (prefijo, quién, escena)


def char(kind, p, x, y, w, scn):
    INST.append((p, kind, scn))
    svg = mechanic(p) if kind == "mec" else client(p)
    return f'<div class="char" id="{p}" style="left:{x}px;top:{y}px;width:{w}px;height:{w * 1.2:.0f}px">{svg}</div>'


def pip(kind, p, scn, x=40, y=1150):
    INST.append((p, kind, scn))
    svg = (mechanic if kind == "mec" else client)(p, vb="80 66 240 240")
    lab = "MECÁNICO" if kind == "mec" else "CLIENTA"
    return f'<div class="pip" id="{p}" style="left:{x}px;top:{y}px"><div class="pipc">{svg}</div><div class="pipl">{lab}</div></div>'


def talk(p, who, idx):
    for i in idx:
        if L[i]["who"] != who:
            continue
        for w in L[i]["words"]:
            d = max(.08, w["e"] - w["s"])
            n = max(1, round(d / .17))
            for k in range(n):
                a = w["s"] + k * d / n
                A(f'tl.to("#{p}m", {{scaleY:{1 if k % 2 == 0 else .72}, duration:.05}}, {a:.3f});')
                A(f'tl.to("#{p}m", {{scaleY:.18, duration:.06}}, {a + d / n * .6:.3f});')
        A(f'tl.fromTo("#{p}", {{y:0}}, {{y:-8, duration:.14, yoyo:true, repeat:1, ease:"sine.inOut", immediateRender:false}}, {L[i]["start"]:.3f});')


def blinks(p, t0, t1, seed=0):
    t = t0 + .6 + (seed % 5) * .27
    while t < t1 - .3:
        A(f'tl.to("#{p}k", {{scaleY:.08, duration:.06, yoyo:true, repeat:1, ease:"power1.inOut"}}, {t:.3f});')
        t += 2.5 + ((seed * 7 + int(t * 10)) % 13) / 10


def shock(p, t0, t1, jump=True):
    A(f'tl.to("#{p}b", {{y:-16, duration:.12}}, {t0:.3f});')
    A(f'tl.to("#{p}e", {{scale:1.2, duration:.12}}, {t0:.3f});')
    A(f'tl.to("#{p}b", {{y:0, duration:.25}}, {t1:.3f});')
    A(f'tl.to("#{p}e", {{scale:1, duration:.25}}, {t1:.3f});')
    if jump:
        A(f'tl.fromTo("#{p}", {{rotation:0}}, {{rotation:4, duration:.06, yoyo:true, repeat:5, ease:"sine.inOut", immediateRender:false}}, {t0:.3f});')


# ------------------------------------------------------------------ íconos y dibujos
def pump_icon(w=120, c=RED):
    return f'''<svg viewBox="0 0 120 150" width="{w}" height="{w * 1.25:.0f}"><rect x="10" y="10" width="70" height="130" rx="12" fill="{c}"/>
<rect x="22" y="24" width="46" height="34" rx="6" fill="#fff"/><rect x="4" y="132" width="82" height="14" rx="5" fill="#333"/>
<path d="M80 50 q30 6 28 44 l0 26 q0 10 -10 10" stroke="#333" stroke-width="8" fill="none" stroke-linecap="round"/></svg>'''


def plug_icon(w=200):
    return f'''<svg viewBox="0 0 100 240" width="{w}" height="{w * 2.4:.0f}">
<rect x="38" y="0" width="24" height="22" rx="4" fill="#9aa5b1"/><rect x="26" y="20" width="48" height="96" rx="14" fill="#f3f4f6"/>
<path d="M28 44 H72 M28 62 H72 M28 80 H72" stroke="#cfd5dc" stroke-width="5"/>
<rect x="14" y="114" width="72" height="38" rx="6" fill="#8d99a6" stroke="#5b6773" stroke-width="4"/>
<rect x="34" y="150" width="32" height="64" fill="#6b7785"/><path d="M34 160 L66 166 M34 174 L66 180 M34 188 L66 194 M34 202 L66 208" stroke="#4b5866" stroke-width="4"/>
<path d="M50 214 L50 230 L64 230" stroke="#c9d1d9" stroke-width="7" fill="none"/></svg>'''


def car_icon(w=240, body="#ffffff"):
    return f'''<svg viewBox="0 0 240 120" width="{w}" height="{w / 2:.0f}">
<path d="M10 86 L12 62 Q14 52 26 50 L64 46 L92 22 Q100 16 112 16 L164 16 Q176 16 184 26 L204 48 L222 52 Q232 56 232 68 L232 86 Z" fill="{body}"/>
<path d="M98 26 L74 48 L134 48 L134 26 Z M142 26 L142 48 L194 48 L178 30 Q172 26 164 26 Z" fill="#2c3e50"/>
<circle class="cw" cx="60" cy="90" r="22" fill="#1b1b1f"/><circle cx="60" cy="90" r="10" fill="#c9d1d9"/>
<circle class="cw" cx="186" cy="90" r="22" fill="#1b1b1f"/><circle cx="186" cy="90" r="10" fill="#c9d1d9"/></svg>'''


def truck_svg():
    wheel = lambda cx, i: (f'<g id="tkw{i}"><circle cx="{cx}" cy="262" r="58" fill="#1b1b1f"/><circle cx="{cx}" cy="262" r="36" fill="#c9d1d9"/>'
                           + "".join(f'<rect x="{cx - 5}" y="230" width="10" height="64" rx="4" fill="#8d99a6" transform="rotate({a} {cx} 262)"/>' for a in (0, 60, 120))
                           + f'<circle cx="{cx}" cy="262" r="10" fill="#5b6773"/></g>')
    return f'''<svg viewBox="0 0 760 340" width="760" height="340" style="overflow:visible">
<ellipse cx="380" cy="322" rx="360" ry="16" fill="rgba(0,0,0,.35)"/>
<path d="M30 252 L30 178 Q30 166 44 166 L258 160 L322 86 Q334 74 352 74 L528 74 Q548 74 560 88 L616 158 L700 166 Q732 170 738 200 L742 252 Z" fill="#f2f5f8" stroke="#8d99a6" stroke-width="4"/>
<rect x="30" y="158" width="232" height="14" rx="5" fill="#c9d1d9"/>
<path d="M340 92 L300 160 L424 160 L424 92 Z" fill="#22303f"/><path d="M436 92 L436 160 L596 160 L546 96 Q540 92 530 92 Z" fill="#22303f"/>
<path d="M430 92 L430 250 M298 160 L298 250 M30 206 L742 206" stroke="#c4ccd4" stroke-width="3"/>
<path d="M704 184 L738 190 L736 210 L702 206 Z" fill="#ffe680"/><rect x="732" y="212" width="12" height="30" fill="#5b6773"/>
<rect x="688" y="242" width="62" height="18" rx="7" fill="#8d99a6"/><rect x="18" y="242" width="46" height="18" rx="7" fill="#8d99a6"/>
<path d="M116 252 A74 74 0 0 1 264 252 Z M548 252 A74 74 0 0 1 696 252 Z" fill="#2a2f36"/>
{wheel(190, 0)}{wheel(622, 1)}
<g transform="translate(440 70)"><ellipse cx="-34" cy="-18" rx="36" ry="20" fill="{RED}" transform="rotate(-20 -34 -18)"/><ellipse cx="34" cy="-18" rx="36" ry="20" fill="{RED}" transform="rotate(20 34 -18)"/>
<circle cx="0" cy="-8" r="16" fill="#b30f00"/><path d="M-6 0 L-30 40 M6 0 L30 40" stroke="{RED}" stroke-width="12" stroke-linecap="round"/></g>
</svg>'''


def gift_svg(c1, c2, w=130):
    return f'''<svg viewBox="0 0 130 140" width="{w}" height="{w * 140 / 130:.0f}"><rect x="10" y="50" width="110" height="86" rx="8" fill="{c1}"/>
<rect x="2" y="34" width="126" height="26" rx="6" fill="{c1}" stroke="rgba(0,0,0,.15)" stroke-width="3"/><rect x="56" y="34" width="18" height="102" fill="{c2}"/>
<ellipse cx="46" cy="24" rx="22" ry="13" fill="{c2}" transform="rotate(-25 46 24)"/><ellipse cx="84" cy="24" rx="22" ry="13" fill="{c2}" transform="rotate(25 84 24)"/>
<circle cx="65" cy="32" r="9" fill="{c2}"/></svg>'''


def fb_icon(w=100):
    return (f'<svg viewBox="0 0 100 100" width="{w}" height="{w}"><rect width="100" height="100" rx="22" fill="#1877f2"/>'
            '<path d="M56 84 V55 H66 L68 43 H56 V36 Q56 30 63 30 H69 V20 Q64 19 58 19 Q43 19 43 35 V43 H33 V55 H43 V84 Z" fill="#fff"/></svg>')


IGN = [0]


def ig_icon(w=100):
    IGN[0] += 1
    g = f"igg{IGN[0]}"
    return (f'<svg viewBox="0 0 100 100" width="{w}" height="{w}"><defs><radialGradient id="{g}" cx="30%" cy="107%" r="150%">'
            '<stop offset="0" stop-color="#fdf497"/><stop offset=".05" stop-color="#fdf497"/><stop offset=".45" stop-color="#fd5949"/>'
            '<stop offset=".6" stop-color="#d6249f"/><stop offset=".9" stop-color="#285aeb"/></radialGradient></defs>'
            f'<rect width="100" height="100" rx="24" fill="url(#{g})"/><rect x="22" y="22" width="56" height="56" rx="17" fill="none" stroke="#fff" stroke-width="7"/>'
            '<circle cx="50" cy="50" r="13" fill="none" stroke="#fff" stroke-width="7"/><circle cx="66.5" cy="33.5" r="4.5" fill="#fff"/></svg>')


HEART = '<svg viewBox="0 0 100 90" width="{w}" height="{h}"><path d="M50 86 L10 46 Q-6 26 10 10 Q30 -6 50 18 Q70 -6 90 10 Q106 26 90 46 Z" fill="#ff2d55"/></svg>'
CURSOR = '<svg viewBox="0 0 50 76" width="70" height="106"><path d="M2 2 L2 62 L17 48 L29 74 L40 69 L28 43 L48 43 Z" fill="#fff" stroke="#111" stroke-width="4" stroke-linejoin="round"/></svg>'
STAR5 = '<svg viewBox="-50 -50 100 100" width="{w}" height="{w}"><path d="' + " ".join(
    f"{'M' if k == 0 else 'L'}{(40 if k % 2 == 0 else 17) * math.sin(math.pi * k / 5):.1f},{-(40 if k % 2 == 0 else 17) * math.cos(math.pi * k / 5):.1f}"
    for k in range(10)) + 'Z" fill="' + YEL + '"/></svg>'
SPARK = '<svg viewBox="-50 -50 100 100" width="{w}" height="{w}"><path d="' + starburst(8, 48, 12) + '" fill="#fff9c4"/><circle r="12" fill="#fff"/></svg>'

S = []


def scene(k, inner, bg=""):
    s, e = SC[k]
    return (f'<div id="s{k}" class="clip scene" data-start="{s:.3f}" data-duration="{e - s:.3f}" '
            f'data-track-index="{1 + k % 2}">{bg}<div class="inner" id="in{k}">{inner}</div></div>')


def slots_row(pfx, y, words):
    html = ""
    for k, (w, sub) in enumerate(words):
        x = 30 + k * 258
        html += (f'<div class="slot" id="{pfx}{k}" style="left:{x}px;top:{y}px"><span class="sq" id="{pfx}{k}q">?</span>'
                 f'<span class="sw" id="{pfx}{k}w"><b>{w}</b><small>{sub}</small></span></div>')
    return html


WORDS4 = [("CHUPA", "1 · ADMISIÓN"), ("APRIETA", "2 · COMPRESIÓN"), ("EXPLOTA", "3 · COMBUSTIÓN"), ("SOPLA", "4 · ESCAPE")]


def fill_slot(pfx, k, t):
    A(f'tl.to("#{pfx}{k}q", {{scale:0, opacity:0, duration:.15}}, {t - .05:.3f});')
    A(f'tl.fromTo("#{pfx}{k}w", {{scale:2.4, opacity:0}}, {{scale:1, opacity:1, duration:.35, ease:"back.out(2)"}}, {t:.3f});')
    A(f'tl.to("#{pfx}{k}", {{backgroundColor:"{YEL}", borderColor:"{YEL}", duration:.2}}, {t:.3f});')
    cue(t, "slot")


def pulse(sel, t, s=1.15):
    A(f'tl.fromTo("{sel}", {{scale:1}}, {{scale:{s}, duration:.12, yoyo:true, repeat:1, ease:"power2.out", immediateRender:false}}, {t:.3f});')


# ================================================================== 0 · GANCHO
HOOK = [("¿Sabías", "sabias"), ("cómo", "como"), ("funciona", "funciona"), ("el", "el"), ("MOTOR", "motor"),
        ("de", "de"), ("tu", "un"), ("auto?", "auto")]
hook_html = " ".join(f'<span class="hw{" yel" if w == "MOTOR" else ""}" id="hw{k}">{w}</span>' for k, (w, _) in enumerate(HOOK))
S.append(scene(0, f'''
<svg class="abs" style="left:0;top:0;opacity:.10" width="1080" height="1920">
  <g fill="#fff">{"".join(f'<rect x="{60 + 170 * (k % 6)}" y="{860 + 200 * (k // 6)}" width="22" height="120" rx="11" transform="rotate({(-25 + 13 * k) % 50 - 25} {71 + 170 * (k % 6)} {920 + 200 * (k // 6)})"/>' for k in range(12))}</g>
</svg>
<div class="abs hook" id="hk">{hook_html}</div>
<svg id="bu0" class="abs" style="left:240px;top:420px" width="600" height="600" viewBox="-300 -300 600 600">
  <path d="{starburst(14, 290, 190)}" fill="{YEL}"/><path d="{starburst(14, 220, 140, .1)}" fill="{ORANGE}"/><path d="{starburst(10, 140, 90, .2)}" fill="{RED}"/>
</svg>
<div class="abs burstnum" id="bn0"><b id="cnt0">0</b><small>POR SEGUNDO</small></div>
<div class="abs bubble" id="bb0">{pump_icon(90)}<span>?</span></div>
<div class="abs comic" id="qu0">¡¿QUÉ?!</div>
{slots_row("hs", 560, [("", "")] * 4)}
<div class="center" style="top:480px"><span class="kick" id="k4p">4 PALABRAS</span></div>
{char("mec", "h_mec", 10, 760, 480, 0)}
{char("cli", "h_cli", 590, 760, 480, 0)}
'''))
for k, (_, key) in enumerate(HOOK):
    t = W(0, key) - .05
    A(f'tl.fromTo("#hw{k}", {{opacity:0, y:40, scale:.7}}, {{opacity:1, y:0, scale:1, duration:.25, ease:"back.out(2)"}}, {t:.3f});')
pulse("#hw4", W(0, "motor") + .2, 1.25)
# L1 ¿con gasolina?
pop("#bb0", W(1, "diai") - .05, -4); cue(W(1, "diai") - .05, "pop")
A(f'tl.to("#bb0", {{scale:0, opacity:0, duration:.2}}, {L[2]["start"] - .05:.3f});')
# L2 explosiones · cien por segundo
t = W(2, "explosiones") - .05
A(f'tl.fromTo("#bu0", {{scale:0, rotation:-40}}, {{scale:1, rotation:0, duration:.45, ease:"back.out(2.2)"}}, {t:.3f});')
A(f'tl.to("#bu0", {{rotation:30, duration:{W(3, "que") - t:.3f}, ease:"none"}}, {t + .45:.3f});')
cue(t, "boom"); shake(0, t + .05, 22)
A(f'tl.to("#hk", {{opacity:.25, duration:.2}}, {t:.3f});')
shock("h_cli", t, t + .8, jump=False)
pop("#bn0", W(2, "cien") - .25, -6)
A(f'tl.fromTo("#cnt0", {{innerText:0}}, {{innerText:100, snap:{{innerText:1}}, duration:.6, ease:"power2.out", immediateRender:false}}, {W(2, "cien") - .25:.3f});')
cue(W(2, "cien") - .25, "riser", .5); cue(W(2, "cien") + .35, "pop")
for kk in range(3):
    pulse("#bu0", W(2, "segundo") + kk * .26, 1.08)
# L3 ¿¡Qué!?
A(f'tl.to(["#bu0", "#bn0"], {{scale:0, opacity:0, duration:.18}}, {W(3, "que") - .1:.3f});')
slam("#qu0", W(3, "que") - .05, 8, 3); cue(W(3, "que") - .05, "boom", .7); shake(0, W(3, "que"), 14)
shock("h_cli", W(3, "que") - .05, L[3]["end"])
A(f'tl.to("#hk", {{opacity:1, duration:.2}}, {L[4]["start"] - .2:.3f});')
fout("#qu0", L[4]["start"] - .1)
# L4 cuatro palabras
pop("#k4p", W(4, "cuatro") - .15); cue(W(4, "cuatro") - .15, "pop", .7)
for k in range(4):
    pop(f"#hs{k}", W(4, "palabras") - .1 + k * .1, (-1) ** k * 3, .35)
    cue(W(4, "palabras") - .1 + k * .1, "tick")

# ================================================================== 1 · MOTOR
CX, CY, R, LR = 540, 1065, 130, 360
HEAD_Y, BL, BR = 490, 400, 680
PIN_TDC = CY - R - LR
CROWN_OFF = 70
CROWN_TDC = PIN_TDC - CROWN_OFF
GAS_H = (CY - (LR - R) - CROWN_OFF) - HEAD_Y
MIX, DENSE, FIRE, SMOKE, NONE = "rgba(70,200,255,.55)", "rgba(30,130,255,.92)", "rgba(255,120,0,.95)", "rgba(150,150,160,.8)", "rgba(120,170,220,.14)"

eng_back = f'''<svg class="abs" style="left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">
<defs>
 <linearGradient id="egW" x1="0" x2="1"><stop offset="0" stop-color="#55626f"/><stop offset=".5" stop-color="#c3ccd6"/><stop offset="1" stop-color="#55626f"/></linearGradient>
 <linearGradient id="egH" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8391a0"/><stop offset="1" stop-color="#4b5866"/></linearGradient>
 <linearGradient id="egB" x1="0" x2="1"><stop offset="0" stop-color="#0b1219"/><stop offset=".5" stop-color="#1c2836"/><stop offset="1" stop-color="#0b1219"/></linearGradient>
</defs>
<path d="M{BL - 60} 940 L{BR + 60} 940 L{BR + 92} 1000 L{BR + 92} 1192 Q{BR + 92} 1258 {BR + 26} 1258 L{BL - 26} 1258 Q{BL - 92} 1258 {BL - 92} 1192 L{BL - 92} 1000 Z" fill="#141d27" stroke="#5b6773" stroke-width="6"/>
<rect x="{BL}" y="{HEAD_Y}" width="{BR - BL}" height="460" fill="url(#egB)"/>
</svg>'''
fins = "".join(f'<rect x="{BL - 64}" y="{y}" width="30" height="14" rx="4" fill="#6b7785"/><rect x="{BR + 34}" y="{y}" width="30" height="14" rx="4" fill="#6b7785"/>'
               for y in range(520, 940, 44))
eng_front = f'''<svg class="abs" style="left:0;top:0" width="1080" height="1920" viewBox="0 0 1080 1920">
{fins}
<rect x="{BL - 34}" y="{HEAD_Y}" width="34" height="460" fill="url(#egW)"/><rect x="{BR}" y="{HEAD_Y}" width="34" height="460" fill="url(#egW)"/>
<rect x="206" y="362" width="128" height="80" rx="10" fill="url(#egH)" stroke="#2c3640" stroke-width="4"/>
<rect x="746" y="362" width="128" height="80" rx="10" fill="url(#egH)" stroke="#2c3640" stroke-width="4"/>
<path d="M330 {HEAD_Y} L330 360 Q330 330 360 330 L720 330 Q750 330 750 360 L750 {HEAD_Y} Z" fill="url(#egH)" stroke="#2c3640" stroke-width="4"/>
<path id="prI0" d="M440 {HEAD_Y} C440 450 405 434 206 434 L206 372 C445 372 500 405 500 {HEAD_Y} Z" fill="#0d151d"/>
<path id="prE0" d="M640 {HEAD_Y} C640 450 675 434 874 434 L874 372 C635 372 580 405 580 {HEAD_Y} Z" fill="#0d151d"/>
<path id="prI" d="M440 {HEAD_Y} C440 450 405 434 206 434 L206 372 C445 372 500 405 500 {HEAD_Y} Z" fill="{MIX}" opacity="0"/>
<path id="prE" d="M640 {HEAD_Y} C640 450 675 434 874 434 L874 372 C635 372 580 405 580 {HEAD_Y} Z" fill="{SMOKE}" opacity="0"/>
<rect x="531" y="300" width="18" height="16" rx="3" fill="#9aa5b1"/>
<g id="plg"><rect x="522" y="314" width="36" height="88" rx="10" fill="#f3f4f6"/><path d="M524 336 H556 M524 354 H556 M524 372 H556" stroke="#cfd5dc" stroke-width="4"/></g>
<rect x="512" y="400" width="56" height="28" rx="4" fill="#8d99a6" stroke="#5b6773" stroke-width="3"/>
<rect x="528" y="428" width="24" height="58" fill="#6b7785"/><path d="M528 438 L552 444 M528 452 L552 458 M528 466 L552 472" stroke="#4b5866" stroke-width="3"/>
<rect x="536" y="484" width="8" height="10" fill="#c9d1d9"/>
</svg>'''


def valve(id_, x):
    return (f'<div class="abs" id="{id_}" style="left:{x - 40}px;top:280px;width:80px;height:220px">'
            '<svg viewBox="0 0 80 220" width="80" height="220" style="overflow:visible">'
            '<path d="M24 14 l32 0 M22 22 l36 8 M22 32 l36 8 M22 42 l36 8 M24 52 l32 0" stroke="#d0a23a" stroke-width="5" stroke-linecap="round" fill="none"/>'
            '<rect x="34" y="0" width="12" height="204" rx="4" fill="#c9d1d9"/><rect x="22" y="6" width="36" height="8" rx="3" fill="#8d99a6"/>'
            '<path d="M2 210 L78 210 L54 196 L26 196 Z" fill="#c9d1d9" stroke="#5b6773" stroke-width="3"/></svg></div>')


piston = (f'<div class="abs" id="pis" style="left:405px;top:{CROWN_TDC}px;width:270px;height:160px">'
          '<svg viewBox="0 0 270 160" width="270" height="160"><path d="M0 8 Q0 0 8 0 L262 0 Q270 0 270 8 L270 150 Q270 160 258 160 L12 160 Q0 160 0 150 Z" fill="#aab4bf"/>'
          '<rect x="0" y="0" width="270" height="10" fill="#d5dce3"/><rect x="0" y="18" width="270" height="5" fill="#4b5866"/><rect x="0" y="32" width="270" height="5" fill="#4b5866"/>'
          '<rect x="0" y="46" width="270" height="5" fill="#4b5866"/><rect x="22" y="60" width="226" height="94" rx="10" fill="#97a2ae"/>'
          '<circle cx="135" cy="70" r="26" fill="#6b7785"/><circle cx="135" cy="70" r="12" fill="#2c3640"/></svg></div>')
rod = (f'<div class="abs" id="rod" style="left:510px;top:{PIN_TDC - 400}px;width:60px;height:800px">'
       '<svg viewBox="0 0 60 800" width="60" height="800" style="overflow:visible"><path d="M14 400 L46 400 L52 760 L8 760 Z" fill="#8d99a6"/>'
       '<rect x="24" y="424" width="12" height="310" rx="6" fill="#6b7785"/><circle cx="30" cy="400" r="22" fill="#b8c2cc"/><circle cx="30" cy="400" r="10" fill="#2c3640"/>'
       '<circle cx="30" cy="760" r="40" fill="#b8c2cc"/><circle cx="30" cy="760" r="24" fill="#4b5866"/><circle cx="2" cy="760" r="5" fill="#5b6773"/><circle cx="58" cy="760" r="5" fill="#5b6773"/></svg></div>')
crank = (f'<div class="abs" id="crk" style="left:{CX - 200}px;top:{CY - 200}px;width:400px;height:400px">'
         '<svg viewBox="-200 -200 400 400" width="400" height="400"><path d="M-125 10 A125 125 0 0 0 125 10 L70 -20 L-70 -20 Z" fill="#4b5866" stroke="#2c3640" stroke-width="4"/>'
         '<path d="M-48 -18 L-42 -150 Q0 -178 42 -150 L48 -18 Z" fill="#6b7785" stroke="#2c3640" stroke-width="3"/>'
         f'<circle cx="0" cy="-{R}" r="30" fill="#c9d1d9"/><circle cx="0" cy="0" r="42" fill="#8d99a6" stroke="#2c3640" stroke-width="4"/><circle r="13" fill="#2c3640"/></svg></div>')
drops = "".join(f'<div class="drop" id="dr{k}" style="left:{232 + (k % 3) * 8}px;top:{384 + (k % 4) * 9}px"></div>' for k in range(12))
puffs = "".join(f'<div class="puff" id="pf{k}" style="left:830px;top:{360 + (k % 3) * 10}px"></div>' for k in range(10))


def tag(id_, html, x, y, cls=""):
    return f'<div class="abs tag {cls}" id="{id_}" style="left:{x}px;top:{y}px">{html}</div>'


LINES = {"lnP": (262, 640, 404, 640), "lnB": (232, 872, 512, 872), "lnC": (300, 1068, 440, 1068), "lnA": (210, 330, 240, 372)}
lines_svg = ('<svg class="abs" style="left:0;top:0" width="1080" height="1920">' + "".join(
    f'<line id="{k}" x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{YEL}" stroke-width="5" stroke-linecap="round" opacity="0"/>'
    for k, (a, b, c, d) in LINES.items()) + "</svg>")
chainring = ('<svg viewBox="-110 -110 220 220" width="220" height="220"><path d="' + starburst(24, 96, 82) + f'" fill="{YEL}"/>'
             '<circle r="70" fill="#1b2a44"/><circle r="22" fill="#8d99a6"/><rect x="-9" y="-100" width="18" height="200" rx="8" fill="#c9d1d9"/>'
             '<rect x="-30" y="-112" width="60" height="16" rx="5" fill="#333"/><rect x="-30" y="96" width="60" height="16" rx="5" fill="#333"/></svg>')
syringe = f'''<svg viewBox="0 0 180 440" width="180" height="440" style="overflow:visible">
<g id="syrp"><rect x="30" y="0" width="120" height="16" rx="6" fill="#c9d1d9"/><rect x="82" y="10" width="16" height="140" fill="#c9d1d9"/><rect x="50" y="146" width="80" height="22" rx="4" fill="#5b6773"/></g>
<rect x="44" y="110" width="92" height="270" rx="12" fill="rgba(160,220,255,.22)" stroke="#e8f4ff" stroke-width="6"/>
<path d="M50 330 H130 M50 290 H100 M50 250 H130 M50 210 H100" stroke="#e8f4ff" stroke-width="4"/>
<rect x="20" y="104" width="140" height="12" rx="5" fill="#e8f4ff"/><rect x="82" y="380" width="16" height="30" fill="#e8f4ff"/><rect x="88" y="408" width="4" height="32" fill="#c9d1d9"/></svg>'''

S.append(scene(1, f'''
{slots_row("sl", 130, WORDS4)}
{eng_back}
<div class="abs gas" id="gas" style="left:{BL}px;top:{HEAD_Y}px;width:{BR - BL}px;height:{GAS_H}px"><div class="fire" id="fire"></div></div>
{crank}{rod}{piston}
<div class="abs glowring" id="crg" style="left:{CX - 185}px;top:{CY - 185}px"></div>
{eng_front}
{valve("vin", 470)}{valve("vex", 610)}
{drops}{puffs}
<div class="abs" id="spk" style="left:500px;top:460px">{SPARK.format(w=80)}</div>
{lines_svg}
{tag("tgP", "PISTÓN", 40, 612)}
{tag("tgA", "ADMISIÓN<small>aire + gasolina</small>", 30, 250)}
{tag("tgE", "ESCAPE", 800, 452)}
{tag("tgJ", "BUJÍA", 470, 244, "yel")}
{tag("tgB", "BIELA", 40, 844)}
{tag("tgC", "CIGÜEÑAL", 40, 1040, "yel")}
<div class="abs badge" id="bx10" style="left:760px;top:560px"><b>10×</b><small>más chico</small></div>
<div class="abs badge hot" id="btc" style="left:690px;top:690px"><b>+2.000 °C</b><small>dentro del cilindro</small></div>
<div class="abs force" id="frz" style="left:480px;top:590px"><svg viewBox="0 0 120 150" width="120" height="150"><path d="M40 0 H80 V80 H112 L60 146 L8 80 H40 Z" fill="{YEL}" stroke="{NAVY}" stroke-width="6"/></svg><span>FUERZA</span></div>
<div class="abs" id="car1" style="left:780px;top:1010px">{car_icon(240)}</div>
<div class="abs" id="syr" style="left:830px;top:470px">{syringe}<div class="slab">JERINGA</div></div>
<div class="abs" id="bike" style="left:800px;top:960px">{chainring}<div class="slab">BICI</div></div>
<svg id="giro" class="abs" style="left:{CX - 230}px;top:{CY - 230}px" width="460" height="460" viewBox="-230 -230 460 460">
  <path d="M -205 0 A205 205 0 1 1 0 205" fill="none" stroke="{YEL}" stroke-width="14" stroke-linecap="round"/><path d="M -30 205 L 18 182 L 14 232 Z" fill="{YEL}"/></svg>
{pip("mec", "e_mec", 1)}{pip("cli", "e_cli", 1)}
'''))

E_S = SC[1][0]
A(f'tl.set("#gas", {{scaleY:{(CROWN_TDC - HEAD_Y) / GAS_H:.4f}, transformOrigin:"50% 0%", backgroundColor:"{NONE}"}}, 0);')
A('tl.set(["#crk", "#bike svg"], {transformOrigin:"50% 50%"}, 0); tl.set("#rod", {transformOrigin:"50% 50%"}, 0);')
A('tl.set("#e_cli", {scaleX:0}, 0); tl.set(["#spk", "#fire", "#crg", "#giro", "#frz"], {opacity:0}, 0);')
A('tl.set(["#dr0","#dr1","#dr2","#dr3","#dr4","#dr5","#dr6","#dr7","#dr8","#dr9","#dr10","#dr11"], {opacity:0}, 0);')
A('tl.set(["#pf0","#pf1","#pf2","#pf3","#pf4","#pf5","#pf6","#pf7","#pf8","#pf9"], {opacity:0}, 0);')
# entrada del motor por piezas
A(f'tl.from("#in1 > svg:not(#giro), #pis, #rod, #crk, #vin, #vex", {{y:-60, opacity:0, stagger:.04, duration:.35, ease:"back.out(1.6)"}}, {E_S + .05:.3f});')
A(f'tl.from(".slot", {{y:-40, opacity:0, stagger:.06, duration:.3}}, {E_S + .1:.3f});')

TH = [0.0]


def kin(th):
    r = math.radians(th)
    s, c = math.sin(r), math.cos(r)
    pin = CY - (R * c + math.sqrt(LR * LR - (R * s) ** 2))
    return pin, pin - CROWN_OFF, -math.degrees(math.asin(R * s / LR))


EASE = {"inout": (lambda u: .5 - .5 * math.cos(math.pi * u), "sine.inOut"), "none": (lambda u: u, "none"),
        "out": (lambda u: 1 - (1 - u) ** 2, "power1.out"), "in": (lambda u: u * u, "power1.in")}


def move(t0, t1, th1, ease="inout", step=12, extra=()):
    th0 = TH[0]
    fe, gsap_ease = EASE[ease]
    A(f'tl.fromTo("#crk", {{rotation:{th0:.1f}}}, {{rotation:{th1:.1f}, duration:{t1 - t0:.3f}, ease:"{gsap_ease}", immediateRender:false}}, {t0:.3f});')
    n = max(2, math.ceil(abs(th1 - th0) / step))
    prev = t0
    for k in range(1, n + 1):
        u = k / n
        tk = t0 + (t1 - t0) * u
        pin, crown, al = kin(th0 + (th1 - th0) * fe(u))
        d = tk - prev
        A(f'tl.to("#pis", {{y:{crown - CROWN_TDC:.2f}, duration:{d:.4f}, ease:"none"}}, {prev:.4f});'
          f'tl.to("#rod", {{y:{pin - PIN_TDC:.2f}, rotation:{al:.2f}, duration:{d:.4f}, ease:"none"}}, {prev:.4f});'
          f'tl.to("#gas", {{scaleY:{(crown - HEAD_Y) / GAS_H:.4f}, duration:{d:.4f}, ease:"none"}}, {prev:.4f});')
        for sel, sc in extra:
            A(f'tl.to("{sel}", {{y:{(crown - CROWN_TDC) * sc:.2f}, duration:{d:.4f}, ease:"none"}}, {prev:.4f});')
        prev = tk
    TH[0] = th1


POOL = {"dr": [0, 12], "pf": [0, 10]}


def nxt(kind):
    i, n = POOL[kind]
    POOL[kind][0] = (i + 1) % n
    return f"#{kind}{i}"


def gas(t, color, d=.15):
    A(f'tl.to("#gas", {{backgroundColor:"{color}", duration:{d}}}, {t:.3f});')


def valve_to(v, t, open_, d=.14):
    A(f'tl.to("#{v}", {{y:{32 if open_ else 0}, duration:{d}, ease:"power2.inOut"}}, {t:.3f});')


def intake_flow(t0, t1, every=.16):
    A(f'tl.to("#prI", {{opacity:1, duration:.15}}, {t0:.3f}); tl.to("#prI", {{opacity:0, duration:.2}}, {t1:.3f});')
    t = t0
    while t < t1 - .2:
        A(f'tl.fromTo("{nxt("dr")}", {{x:0, y:0, opacity:1, scale:1}}, {{x:250, y:{140 + (int(t * 37) % 4) * 12}, opacity:0, scale:.5, duration:.5, ease:"power1.in", immediateRender:false}}, {t:.3f});')
        t += every


def exhaust_flow(t0, t1, every=.2):
    A(f'tl.to("#prE", {{opacity:1, duration:.15}}, {t0:.3f}); tl.to("#prE", {{opacity:0, duration:.25}}, {t1:.3f});')
    t = t0
    while t < t1:
        A(f'tl.fromTo("{nxt("pf")}", {{x:0, y:0, opacity:.9, scale:.4}}, {{x:{150 + (int(t * 53) % 3) * 20}, y:-{60 + (int(t * 31) % 3) * 25}, opacity:0, scale:1.8, duration:.9, ease:"power1.out", immediateRender:false}}, {t:.3f});')
        t += every


def spark(t, n=1):
    for k in range(n):
        A(f'tl.fromTo("#spk", {{opacity:1, scale:1.5, rotation:{k * 25}}}, {{opacity:0, scale:.5, duration:.16, immediateRender:false}}, {t + k * .2:.3f});')


def fire(t, peak=1, hold=.25):
    A(f'tl.fromTo("#fire", {{opacity:0}}, {{opacity:{peak}, duration:.08, immediateRender:false}}, {t:.3f});')
    A(f'tl.to("#fire", {{opacity:0, duration:.35}}, {t + hold:.3f});')


def phase_state(ph, t, dur):
    """Estado de válvulas, color y efectos al empezar cada tiempo en los ciclos rápidos."""
    if ph == 0:
        valve_to("vex", t, False, min(.12, dur / 3)); valve_to("vin", t, True, min(.12, dur / 3))
        gas(t, MIX, .08); intake_flow(t, t + dur, .12); cue(t, "hiss", .5)
    elif ph == 1:
        valve_to("vin", t, False, min(.12, dur / 3)); gas(t, DENSE, .08)
    elif ph == 2:
        spark(t); gas(t, FIRE, .05); fire(t, 1, dur * .5); cue(t, "thump")
    else:
        valve_to("vex", t, True, min(.12, dur / 3)); gas(t, SMOKE, .08); exhaust_flow(t, t + dur * .9, .18); cue(t, "puff", .6)


def run(t0, t1, th1, ease="none", step=18):
    th0 = TH[0]
    fe = EASE[ease][0]
    k0, k1 = math.ceil(th0 / 180 - 1e-6), math.floor((th1 - 1e-6) / 180)
    for b in range(k0, k1 + 1):
        target = (b * 180 - th0) / (th1 - th0)
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fe(mid) < target else (lo, mid)
        tb = t0 + (t1 - t0) * lo
        tnext = t0 + (t1 - t0) * min(1, ((b + 1) * 180 - th0) / (th1 - th0))
        phase_state(((b * 180 - 720) // 180) % 4, tb, max(.12, tnext - tb))
    move(t0, t1, th1, ease, step)


# L5 · pistones que suben y bajan, como una jeringa
fin("#tgP", W(5, "pistones") - .1, x=-30); A(f'tl.to("#lnP", {{opacity:1, duration:.2}}, {W(5, "pistones"):.3f});'); cue(W(5, "pistones") - .1, "pop", .6)
move(W(5, "suben") - .05, WE(5, "bajan") + .1, 360, "inout", 15)
A(f'tl.fromTo("#syr", {{x:300, opacity:0}}, {{x:0, opacity:1, duration:.35, ease:"back.out(1.5)"}}, {W(5, "como") - .3:.3f});'); cue(W(5, "como") - .3, "whoosh", .6)
move(W(5, "como") - .05, WE(5, "jeringa") + .25, 720, "inout", 15, extra=[("#syrp", .55)])
A(f'tl.to("#syr", {{x:300, opacity:0, duration:.3}}, {L[6]["start"] - .1:.3f});')
A(f'tl.to(["#tgP", "#lnP"], {{opacity:0, duration:.2}}, {W(6, "chupa") - .2:.3f});')
# L6 · CHUPA (admisión)
fill_slot("sl", 0, W(6, "chupa"))
t_a, t_b = W(6, "baja") - .12, WE(6, "gasolina") + .05
valve_to("vin", t_a - .1, True); gas(t_a, MIX, .3); cue(t_a, "hiss")
move(t_a, t_b, 900, "inout")
intake_flow(t_a, t_b + .1)
fin("#tgA", W(6, "aire") - .15, x=-30); cue(W(6, "aire") - .15, "pop", .6)
valve_to("vin", t_b + .1, False)
A(f'tl.to("#tgA", {{opacity:0, duration:.2}}, {L[7]["start"]:.3f});')
# L7 · APRIETA (compresión)
fill_slot("sl", 1, W(7, "aprieta"))
t_a, t_b = W(7, "sube") - .08, W(7, "aprieta", 1) + .4
gas(t_a, DENSE, (t_b - t_a))
move(t_a, t_b, 1080, "inout")
pop("#bx10", W(7, "diez") - .12, -4); cue(W(7, "diez") - .12, "pop")
pulse("#bx10", W(7, "chico"), 1.1)
A(f'tl.to("#bx10", {{opacity:0, duration:.2}}, {L[8]["start"]:.3f});')
# L8 · EXPLOTA (combustión)
fill_slot("sl", 2, W(8, "explota"))
pop("#tgJ", W(8, "bujia") - .12); cue(W(8, "bujia") - .12, "pop", .6)
A(f'tl.to("#plg rect", {{fill:"#fff59d", duration:.2, yoyo:true, repeat:3}}, {W(8, "bujia"):.3f});')
spark(W(8, "chispa") - .08, 3); cue(W(8, "chispa") - .08, "zap")
t_f = W(8, "enciende") - .08
gas(t_f, FIRE, .06); fire(t_f, 1, .9); cue(t_f, "boom", .7); shake(1, t_f + .02, 10)
A(f'tl.to("#fire", {{opacity:.55, duration:.08, yoyo:true, repeat:5}}, {t_f + .12:.3f});')
pop("#btc", W(8, "dos") - .15, 3); cue(W(8, "dos") - .15, "pop")
t_p = W(8, "empuja") - .06
A(f'tl.fromTo("#frz", {{y:0, opacity:0, scale:.6}}, {{y:30, opacity:1, scale:1, duration:.15, immediateRender:false}}, {t_p - .05:.3f});')
A(f'tl.to("#frz", {{y:260, opacity:0, duration:.55, ease:"power2.in"}}, {t_p + .12:.3f});')
fire(t_p, 1, .3); cue(t_p, "boom"); shake(1, t_p + .05, 22)
move(t_p, t_p + .55, 1260, "out")
gas(t_p + .55, "rgba(255,150,40,.72)", .4)
A(f'tl.to(["#tgJ", "#btc"], {{opacity:0, duration:.2}}, {W(8, "ese") - .2:.3f});')
A(f'tl.fromTo("#car1", {{x:340}}, {{x:0, duration:.5, ease:"power3.out"}}, {W(8, "mueve") - .25:.3f});'); cue(W(8, "mueve") - .25, "swipe")
A(f'tl.to("#car1 .cw", {{rotation:720, transformOrigin:"50% 50%", duration:.9, ease:"power2.out"}}, {W(8, "mueve") - .25:.3f});')
A(f'tl.to("#car1", {{x:-1150, duration:.45, ease:"power2.in"}}, {L[9]["start"] - .15:.3f});')
# L9 · SOPLA (escape)
fill_slot("sl", 3, W(9, "sopla"))
t_a, t_b = W(9, "sube") - .1, W(9, "escape") + .35
valve_to("vex", t_a - .1, True); gas(t_a, SMOKE, .3)
move(t_a, t_b, 1440, "inout")
exhaust_flow(W(9, "gases") - .2, t_b + .2, .16); cue(W(9, "gases") - .2, "puff")
fin("#tgE", W(9, "escape") - .15, x=30); cue(W(9, "escape") - .15, "pop", .6)
valve_to("vex", t_b + .15, False); gas(t_b + .2, NONE, .3)
A(f'tl.to("#tgE", {{opacity:0, duration:.2}}, {L[10]["start"]:.3f});')
# L10 · la clienta lo repite y el motor hace un ciclo completo
t_sw = L[10]["start"] - .12
A(f'tl.to("#e_mec", {{scaleX:0, duration:.12}}, {t_sw:.3f}); tl.to("#e_cli", {{scaleX:1, duration:.14}}, {t_sw + .12:.3f});')
ws = [W(10, "chupa"), W(10, "aprieta"), W(10, "explota"), W(10, "sopla"), WE(10, "sopla") + .15]
for k in range(4):
    pulse(f"#sl{k}", ws[k] - .02, 1.18); cue(ws[k] - .02, "tick", .8)
    a, b = ws[k] - .05, ws[k + 1] - .05
    phase_state(k, a, b - a)
    move(a, b, TH[0] + 180, "inout", 15)
A(f'tl.to("#e_cli", {{scaleX:0, duration:.12}}, {L[11]["start"] - .15:.3f}); tl.to("#e_mec", {{scaleX:1, duration:.14}}, {L[11]["start"] - .03:.3f});')
# L11 · el cigüeñal convierte el sube y baja en giro (como una bici)
fin("#tgC", W(11, "ciguenal") - .12, x=-30); A(f'tl.to("#lnC", {{opacity:1, duration:.2}}, {W(11, "ciguenal"):.3f});')
A(f'tl.to("#crg", {{opacity:1, duration:.2}}, {W(11, "ciguenal") - .1:.3f});')
A(f'tl.to("#crg", {{scale:1.08, duration:.25, yoyo:true, repeat:5}}, {W(11, "ciguenal"):.3f});'); cue(W(11, "ciguenal") - .12, "pop")
fin("#tgB", W(11, "sube") - .12, x=-30); A(f'tl.to("#lnB", {{opacity:1, duration:.2}}, {W(11, "sube"):.3f});')
t_r0 = W(11, "convierte") - .05
t_end = SC[1][1] - .05
run(t_r0, t_r0 + .6, TH[0] + 180, "in", 15)
speed = 400.0
th_end = TH[0] + speed * (t_end - (t_r0 + .6))
th_at_bike = TH[0] + speed * (W(11, "piernas") - .3 - (t_r0 + .6))
run(t_r0 + .6, t_end, th_end, "none", 20)
A(f'tl.to("#giro", {{opacity:1, duration:.2}}, {W(11, "giro") - .1:.3f});')
A(f'tl.fromTo("#giro", {{rotation:-60, scale:.8}}, {{rotation:300, scale:1, duration:{t_end - W(11, "giro"):.3f}, ease:"none", immediateRender:false}}, {W(11, "giro") - .1:.3f});')
cue(W(11, "giro") - .1, "swipe")
A(f'tl.fromTo("#bike", {{x:300, opacity:0}}, {{x:0, opacity:1, duration:.35, ease:"back.out(1.5)"}}, {W(11, "piernas") - .3:.3f});')
A(f'tl.fromTo("#bike svg", {{rotation:0}}, {{rotation:{th_end - th_at_bike:.1f}, duration:{t_end - (W(11, "piernas") - .3):.3f}, ease:"none", immediateRender:false}}, {W(11, "piernas") - .3:.3f});')

# ================================================================== 2 · EFICIENCIA
TQ = [("¿Y", "y"), ("toda", "toda"), ("la", "la"), ("gasolina", "gasolina"), ("se", "se"), ("vuelve", "vuelve"), ("movimiento?", "movimiento")]
tq_html = " ".join(f'<span class="qw{" yel" if w.startswith("gas") else ""}" id="qw{k}">{w}</span>' for k, (w, _) in enumerate(TQ))
S.append(scene(2, f'''
<div class="abs qtitle" id="qt2">{tq_html}</div>
<div class="abs" id="drop2" style="left:400px;top:340px"><svg viewBox="-120 -170 240 300" width="280" height="350"><path d="M0 -160 C60 -70 112 -6 112 50 A112 112 0 0 1 -112 50 C-112 -6 -60 -70 0 -160 Z" fill="#ffb300"/>
<path d="M-62 30 Q-60 -10 -30 -50" stroke="#fff3c4" stroke-width="14" fill="none" stroke-linecap="round"/><text x="0" y="78" text-anchor="middle" font-family="Inter Display" font-weight="900" font-size="64" fill="{NAVY}">100%</text></svg></div>
<div class="abs barbox" id="bar2"><div class="seg blu" id="sgB"><span>30%</span></div><div class="seg hot" id="sgR"><span>70%</span></div></div>
<div class="abs barlab" id="lbB" style="left:90px">MOVIMIENTO</div><div class="abs barlab hot" id="lbR" style="left:520px">CALOR</div>
<svg id="heat2" class="abs" style="left:420px;top:560px" width="520" height="170" viewBox="0 0 520 170">{"".join(f'<path class="hw2" d="M{40 + 110 * k} 160 q-22 -30 0 -60 q22 -30 0 -60 q-22 -20 0 -40" stroke="#ff6a00" stroke-width="10" fill="none" stroke-linecap="round" opacity=".8"/>' for k in range(5))}</svg>
<div class="abs comic small" id="so2">¿¡SOLO ESO!?</div>
{char("mec", "f_mec", 20, 920, 370, 2)}
{char("cli", "f_cli", 690, 920, 370, 2)}
'''))
for k, (_, key) in enumerate(TQ):
    t = W(12, key) - .05
    A(f'tl.fromTo("#qw{k}", {{opacity:0, y:30}}, {{opacity:1, y:0, duration:.2, ease:"back.out(2)"}}, {t:.3f});')
pop("#drop2", W(12, "gasolina") - .1); cue(W(12, "gasolina") - .1, "pop")
A(f'tl.to("#drop2", {{scale:.62, y:-40, duration:.35, ease:"power2.inOut"}}, {W(13, "mitad") - .2:.3f});')
fin("#bar2", W(13, "mitad") - .15, 20); cue(W(13, "mitad") - .15, "whoosh", .6)
A(f'tl.set(["#sgB", "#sgR"], {{transformOrigin:"0% 50%"}}, 0);')
A(f'tl.fromTo("#sgB", {{scaleX:0}}, {{scaleX:1, duration:.5, ease:"power3.out", immediateRender:true}}, {W(13, "treinta") - .15:.3f});')
fin("#lbB", W(13, "treinta"), 15); cue(W(13, "treinta") - .15, "riser", .4); cue(W(13, "ciento"), "ding")
A(f'tl.fromTo("#sgR", {{scaleX:0}}, {{scaleX:1, duration:.6, ease:"power3.out", immediateRender:true}}, {W(13, "resto") - .1:.3f});')
fin("#lbR", W(13, "calor") - .1, 15); cue(W(13, "calor") - .1, "boom", .5)
A(f'tl.fromTo("#heat2 .hw2", {{y:40, opacity:0}}, {{y:-40, opacity:.85, duration:.7, stagger:.1, repeat:3, ease:"sine.out", immediateRender:true}}, {W(13, "calor") - .05:.3f});')
slam("#so2", W(14, "solo") - .08, -7, 2.6); cue(W(14, "solo") - .08, "boom", .6); shake(2, W(14, "solo"), 12)
shock("f_cli", W(14, "solo") - .08, L[14]["end"] + .2)

# ================================================================== 3 · DIÉSEL + "COMENTA PARTE 2"
typed = "".join(f'<span class="ch" id="ch{k}">{c if c != " " else "&nbsp;"}</span>' for k, c in enumerate("parte 2"))
S.append(scene(3, f'''
{center(170, "¿Y LOS DIÉSEL?", "kick big", "k3")}
<div class="abs" id="plug3" style="left:430px;top:300px">{plug_icon(220)}</div>
<svg id="no3" class="abs" style="left:300px;top:330px" width="480" height="480" viewBox="0 0 480 480"><circle cx="240" cy="240" r="200" fill="none" stroke="{RED}" stroke-width="36"/><path d="M100 100 L380 380" stroke="{RED}" stroke-width="36" stroke-linecap="round"/></svg>
{center(840, '¿CÓMO EXPLOTAN<br><span class="yel">SIN CHISPA?</span>', "q3", "q3")}
<div class="abs cmt" id="cm3"><div class="av"></div><div><b>Tú</b><div class="ctx">{typed}<i id="car3"></i></div></div><div class="abs" id="ht3" style="right:28px;top:40px">{HEART.format(w=70, h=63)}</div></div>
<div class="abs cmtarrow" id="ar3">COMENTA ➜</div>
{pip("mec", "d_mec", 3)}
'''))
pop("#k3", W(15, "disel") - .15); cue(W(15, "disel") - .15, "pop")
fin("#plug3", W(15, "siquiera") - .2, -40); cue(W(15, "siquiera") - .2, "whoosh", .6)
slam("#no3", W(15, "bujia") - .02, 0, 2.2); cue(W(15, "bujia") - .02, "boom", .7); shake(3, W(15, "bujia") + .05, 14)
pop("#q3", W(15, "como") - .1, 0); cue(W(15, "como") - .1, "pop")
A(f'tl.to(["#plug3", "#no3"], {{scale:.7, y:-60, duration:.35}}, {W(15, "como") - .1:.3f});')
A(f'tl.to(["#plug3", "#no3"], {{scale:.55, y:-110, duration:.35, ease:"power2.inOut"}}, {W(15, "comenta") - .2:.3f}); tl.to("#q3", {{y:-150, scale:.9, duration:.35, ease:"power2.inOut"}}, {W(15, "comenta") - .2:.3f});')
A(f'tl.fromTo("#cm3", {{y:300, opacity:0}}, {{y:0, opacity:1, duration:.4, ease:"back.out(1.4)"}}, {W(15, "comenta") - .15:.3f});'); cue(W(15, "comenta") - .15, "whoosh")
for k in range(7):
    t = W(15, "parte") + k * .085
    A(f'tl.from("#ch{k}", {{opacity:0, duration:.01}}, {t:.3f});'); cue(t, "type", .7)
A(f'tl.to("#car3", {{opacity:0, duration:.01, yoyo:true, repeat:9, repeatDelay:.25}}, {W(15, "comenta"):.3f});')
pop("#ht3", WE(15, "dos") + .05); cue(WE(15, "dos") + .05, "pop")
pop("#ar3", W(15, "comenta"), 0); A(f'tl.to("#ar3", {{x:24, duration:.25, yoyo:true, repeat:5}}, {W(15, "comenta") + .4:.3f});')

# ================================================================== 4 · ¿DÓNDE LO ATIENDEN?
TW = [("¿Y", "y"), ("DÓNDE", "donde"), ("LO", "lo"), ("ATIENDEN", "atienden"), ("COMO", "como"), ("SE", "se"), ("MERECE?", "merece")]
tw_html = " ".join(f'<span class="qw{" yel" if w in ("DÓNDE", "MERECE?") else ""}" id="tw{k}">{w}</span>' for k, (w, _) in enumerate(TW))
S.append(scene(4, f'''
<div class="center" style="top:200px"><span class="chip ok" id="ok4">✓ YA ENTENDÍ MI MOTOR</span></div>
<div class="abs qtitle big" id="qt4" style="top:330px">{tw_html}</div>
<div class="abs" id="tb4" style="left:700px;top:590px"><svg viewBox="0 0 240 200" width="240" height="200"><ellipse cx="120" cy="90" rx="115" ry="80" fill="#fff"/><circle cx="40" cy="178" r="14" fill="#fff"/><circle cx="18" cy="196" r="7" fill="#fff"/>
<g transform="translate(64 52) scale(.5)">{car_icon(220, BLUE)[car_icon(220, BLUE).index(">") + 1:-6]}</g><path d="M178 78 a14 14 0 0 1 24 -12 a14 14 0 0 1 24 12 l-24 26 z" fill="#ff2d55" transform="translate(-24 4)"/></svg></div>
{char("cli", "q_cli", 250, 660, 580, 4)}
'''))
pop("#ok4", W(16, "entendi") - .15); cue(W(16, "entendi") - .15, "ding", .7)
for k, (_, key) in enumerate(TW):
    t = W(16, key) - .05
    A(f'tl.fromTo("#tw{k}", {{opacity:0, y:30, scale:.8}}, {{opacity:1, y:0, scale:1, duration:.22, ease:"back.out(2)"}}, {t:.3f});')
pop("#tb4", W(16, "atienden") - .1, 4); cue(W(16, "atienden") - .1, "pop")
cue(L[16]["end"] - .9, "riser", .8)

# ================================================================== 5 · PROMO GASOTICA
rng = random.Random(5)
confetti = "".join(
    f'<div class="cf" id="cf{k}" style="left:{rng.randint(20, 1040)}px;top:-60px;background:{rng.choice([YEL, RED, WHITE, BLUE, ORANGE])};'
    f'width:{rng.randint(14, 26)}px;height:{rng.randint(22, 40)}px"></div>' for k in range(46))
S.append(scene(5, f'''
<div class="photo bleed" id="ph5"><img src="assets/photos/gas-si.jpg" id="ph5i"></div><div class="tint"></div>
{center(190, "¡EN GASOTICA!", "brand", "en5")}
<div class="center" style="top:400px"><span class="chip stars" id="st5">{"".join(STAR5.format(w=46) for _ in range(5))}<b>LA MEJOR ATENCIÓN</b></span></div>
<div class="abs prize" id="pz5"><span id="pz5a">PARTICIPA POR UNA</span><b id="pz5b">ISUZU D-MAX</b></div>
<div class="abs" id="tk5" style="left:160px;top:780px">{truck_svg()}</div>
<div class="abs" id="gf0" style="left:30px;top:960px">{gift_svg(RED, YEL, 140)}</div>
<div class="abs" id="gf1" style="left:900px;top:930px">{gift_svg(BLUE, YEL, 130)}</div>
<div class="abs" id="gf2" style="left:820px;top:1040px">{gift_svg(YEL, RED, 110)}</div>
<div class="center" style="top:1180px"><span class="chip more" id="mp5">+ MUCHOS PREMIOS MÁS</span></div>
<div class="abs fine" id="fn5">*Aplican condiciones. Consulta el reglamento de la promoción en tu estación Gasotica.</div>
{confetti}
{char("cli", "p_cli", 300, 1500, 480, 5)}
<div class="abs comic small" id="vy5" style="left:600px;top:930px">¡VOY YA!</div>
'''))
S5 = SC[5][0]
A(f'tl.fromTo("#ph5i", {{scale:1.25}}, {{scale:1.05, duration:{SC[5][1] - S5:.3f}, ease:"none", immediateRender:false}}, {S5:.3f});')
slam("#en5", W(17, "gasotica") - .1, -3, 3); cue(W(17, "gasotica") - .1, "boom"); shake(5, W(17, "gasotica"), 16)
pop("#st5", W(17, "mejor") - .15); cue(W(17, "mejor") - .15, "sparkle")
A(f'tl.from("#st5 svg", {{scale:0, rotation:-90, stagger:.07, duration:.3, ease:"back.out(3)"}}, {W(17, "mejor"):.3f});')
fin("#pz5a", W(17, "participas") - .1, 20)
slam("#pz5b", W(17, "isuzu") - .1, -2, 2.4); cue(W(17, "isuzu") - .1, "boom", .8)
A(f'tl.fromTo("#tk5", {{x:1100}}, {{x:0, duration:.7, ease:"power3.out"}}, {W(17, "participas"):.3f});'); cue(W(17, "participas"), "swipe")
A(f'tl.set(["#tkw0", "#tkw1"], {{transformOrigin:"50% 50%"}}, 0);')
A(f'tl.fromTo(["#tkw0", "#tkw1"], {{rotation:-720}}, {{rotation:0, duration:.7, ease:"power3.out", immediateRender:false}}, {W(17, "participas"):.3f});')
for k in range(3):
    pop(f"#gf{k}", W(17, "premios") - .15 + k * .1, (-1) ** k * 8); cue(W(17, "premios") - .15 + k * .1, "pop")
pop("#mp5", W(17, "muchos") - .1); fin("#fn5", W(17, "isuzu"), 10)
for k in range(46):
    A(f'tl.fromTo("#cf{k}", {{y:0, rotation:0}}, {{y:{1500 + (k * 37) % 400}, rotation:{(k * 97) % 720 - 360}, x:{(k * 53) % 160 - 80}, duration:{1.8 + (k % 7) * .15:.2f}, ease:"power1.in", immediateRender:false}}, {W(17, "premios") - .1 + (k % 9) * .05:.3f});')
cue(W(17, "premios") - .1, "sparkle")
# L18 · ¿¡Una D-Max!? ¡Voy ya!
t18 = L[18]["start"] - .15
A(f'tl.to(["#en5", "#st5", "#mp5", "#gf0", "#gf1", "#gf2"], {{opacity:0, duration:.2}}, {t18:.3f});')
A(f'tl.to("#pz5", {{y:-250, duration:.35, ease:"power2.inOut"}}, {t18:.3f});')
A(f'tl.to("#tk5", {{y:-300, scale:.82, duration:.35, ease:"power2.inOut"}}, {t18:.3f});')
A(f'tl.to("#p_cli", {{y:-760, duration:.4, ease:"back.out(1.4)"}}, {t18:.3f});'); cue(t18, "whoosh")
shock("p_cli", W(18, "una") - .05, W(18, "voy") - .1)
A(f'tl.fromTo("#tk5", {{rotation:0}}, {{rotation:-2, duration:.08, yoyo:true, repeat:5, immediateRender:false}}, {W(18, "di"):.3f});')
slam("#vy5", W(18, "voy") - .08, 8, 2.6); cue(W(18, "voy") - .08, "boom", .6)

# ================================================================== 6 · SÍGUENOS
S.append(scene(6, f'''
{center(190, "¡SÍGUENOS!", "brand", "sg6")}
<div class="abs card" id="fb6" style="top:420px">{fb_icon(170)}<div class="cinfo"><small>Facebook</small><b>@gasotica</b></div><div class="follow" id="fbb"><span id="fbb1">Seguir</span><span id="fbb2">Siguiendo ✓</span></div></div>
<div class="abs card" id="ig6" style="top:740px">{ig_icon(170)}<div class="cinfo"><small>Instagram</small><b>@gasotica</b></div><div class="follow" id="igb"><span id="igb1">Seguir</span><span id="igb2">Siguiendo ✓</span></div></div>
<div class="abs" id="cur6" style="left:1100px;top:1200px">{CURSOR}</div>
<div class="center" style="top:1080px"><span class="sub6" id="pt6">para no perderte la <b>PARTE 2</b></span></div>
{pip("mec", "s_mec", 6)}
'''))
slam("#sg6", W(19, "siguenos") - .08, -2, 2.4); cue(W(19, "siguenos") - .08, "boom", .6)
A(f'tl.fromTo("#fb6", {{x:-1100}}, {{x:0, duration:.45, ease:"power3.out"}}, {W(19, "facebook") - .15:.3f});'); cue(W(19, "facebook") - .15, "swipe")
A(f'tl.fromTo("#ig6", {{x:1100}}, {{x:0, duration:.45, ease:"power3.out"}}, {W(19, "instagram") - .15:.3f});'); cue(W(19, "instagram") - .15, "swipe")
A(f'tl.set(["#fbb2", "#igb2"], {{opacity:0}}, 0);')
c1, c2 = W(19, "perderte") - .1, W(19, "parte") - .05
A(f'tl.to("#cur6", {{x:-390, y:-690, duration:.35, ease:"power2.out"}}, {c1 - .35:.3f});')
A(f'tl.to("#cur6", {{scale:.85, duration:.06, yoyo:true, repeat:1}}, {c1:.3f});')
A(f'tl.to("#fbb1", {{opacity:0, duration:.08}}, {c1 + .06:.3f}); tl.to("#fbb2", {{opacity:1, duration:.08}}, {c1 + .06:.3f}); tl.to("#fbb", {{backgroundColor:"#e4e6eb", color:"{NAVY}", duration:.1}}, {c1 + .06:.3f});')
cue(c1, "click")
A(f'tl.to("#cur6", {{y:-370, duration:.3, ease:"power2.inOut"}}, {c2 - .3:.3f});')
A(f'tl.to("#cur6", {{scale:.85, duration:.06, yoyo:true, repeat:1}}, {c2:.3f});')
A(f'tl.to("#igb1", {{opacity:0, duration:.08}}, {c2 + .06:.3f}); tl.to("#igb2", {{opacity:1, duration:.08}}, {c2 + .06:.3f}); tl.to("#igb", {{backgroundColor:"#e4e6eb", color:"{NAVY}", duration:.1}}, {c2 + .06:.3f});')
cue(c2, "click")
fin("#pt6", W(19, "parte") - .1, 20)

# ================================================================== 7 · LOGO ANIMADO (reconstruido pieza por pieza)
C = LG["colors"]
cb, cr, cy_ = LG["circles"]["blue"], LG["circles"]["red"], LG["circles"]["yellow"]
bbox_c = f'<circle cx="{cb[0]}" cy="{cb[1]}" r="{cb[2] + .5}" fill="none"/>'
letters = "".join(f'<path class="lgL" id="lgL{k}" d="{g["d"]}" fill="{C["blue"]}" fill-rule="evenodd"/>' for k, g in enumerate(LG["gas"]))
grupo = "".join(f'<path class="lgP" id="lgP{k}" d="{g["d"]}" fill="{C["blue"]}" fill-rule="evenodd"/>' for k, g in enumerate(LG["grupo"]))
nb = LG["nozzle"]["bbox"]
logo_svg = f'''<svg id="lgs" viewBox="0 0 751 751" width="760" height="760" style="overflow:visible">
<defs><clipPath id="lgclip"><circle cx="{cb[0]}" cy="{cb[1]}" r="{cb[2]}"/></clipPath>
<linearGradient id="lgsh" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>
<circle id="lgring" cx="{cb[0]}" cy="{cb[1]}" r="{cb[2]}" fill="none" stroke="{YEL}" stroke-width="10"/>
<circle id="lgb" cx="{cb[0]}" cy="{cb[1]}" r="{cb[2]}" fill="{C["blue"]}"/>
<g id="lgrg">{bbox_c}<circle cx="{cr[0]}" cy="{cr[1]}" r="{cr[2]}" fill="{C["red"]}"/></g>
<g id="lgyg">{bbox_c}<circle cx="{cy_[0]}" cy="{cy_[1]}" r="{cy_[2]}" fill="{C["yellow"]}"/></g>
<g id="lgn"><path d="{LG["nozzle"]["sil"]}" fill="{C["dark"]}" fill-rule="evenodd"/><path d="{LG["nozzle"]["gray"]}" fill="{C["gray"]}" fill-rule="evenodd"/>
<path d="{LG["nozzle"]["body"]}" fill="{C["blue"]}" fill-rule="evenodd"/><path id="lgnw" d="{LG["nozzle"]["white"]}" fill="#fff" fill-rule="evenodd"/></g>
<circle id="lgdrop" cx="{nb[0] + 18}" cy="{nb[3] - 40}" r="13" fill="{C["blue"]}"/>
<path id="lgh" d="{LG["halo"]}" fill="{C["yellow"]}" fill-rule="evenodd"/>
<g id="lgg">{letters}</g><g id="lgp">{grupo}</g>
<g clip-path="url(#lgclip)"><g id="lgshine"><rect x="-420" y="-200" width="190" height="1200" fill="url(#lgsh)" transform="rotate(18 375 375)"/></g></g>
</svg>'''
sparks7 = "".join(f'<div class="abs sp7" id="sp7{k}" style="left:{x}px;top:{y}px">{SPARK.format(w=s)}</div>'
                  for k, (x, y, s) in enumerate([(130, 400, 90), (880, 470, 70), (900, 1010, 100), (120, 1050, 70), (520, 320, 60)]))
S.append(scene(7, f'''
<svg id="rays7" class="abs" style="left:-460px;top:-160px" width="2000" height="2000" viewBox="-1000 -1000 2000 2000">
  {"".join(f'<rect x="-18" y="-980" width="36" height="640" rx="18" fill="{YEL}" opacity=".10" transform="rotate({k * 22.5})"/>' for k in range(16))}
</svg>
<div class="abs" id="lgw" style="left:160px;top:380px;width:760px;height:760px">{logo_svg}</div>
{sparks7}
<div class="center" style="top:1205px"><span class="handles" id="hd7">{fb_icon(64)}{ig_icon(64)}<b>@gasotica</b></span></div>
'''))
A(f'tl.to("#rays7", {{rotation:45, duration:{DUR - T0:.3f}, ease:"none"}}, {T0:.3f});')
# svgOrigin = punto fijo en coordenadas del viewBox (no depende de getBBox ni de transformaciones previas)
ORG = {"lgb": cb[:2], "lgring": cb[:2], "lgrg": cb[:2], "lgyg": cb[:2], "lgn": (568, 252), "lgnw": (275, 148),
       "lgdrop": (nb[0] + 18, nb[3] - 40)}
g0 = LG["gas"][0]["bbox"]
ORG["lgh"] = ORG["lgL0"] = (g0[0] + g0[2] / 2, g0[1] + g0[3] / 2)
for k in range(1, 8):
    bx = LG["gas"][k]["bbox"]; ORG[f"lgL{k}"] = (bx[0] + bx[2] / 2, bx[1] + bx[3])
for k, (ox, oy) in ORG.items():
    A(f'gsap.set("#{k}", {{svgOrigin:"{ox:.1f} {oy:.1f}"}});')
A('tl.set(".sp7", {opacity:0}, 0);')
t = T0 + .05
A(f'tl.fromTo("#lgb", {{scale:0}}, {{scale:1, duration:.55, ease:"back.out(1.8)"}}, {t:.3f});'); cue(t, "whoosh"); cue(t + .25, "pop")
A(f'tl.fromTo("#lgring", {{scale:.95, opacity:.9}}, {{scale:1.35, opacity:0, duration:.8, ease:"power2.out"}}, {t + .3:.3f});')
A(f'tl.fromTo("#lgrg", {{rotation:-200, scale:.4}}, {{rotation:0, scale:1, duration:.8, ease:"power3.out"}}, {t + .2:.3f});')
A(f'tl.fromTo("#lgyg", {{rotation:-260, scale:.3}}, {{rotation:0, scale:1, duration:.85, ease:"power3.out"}}, {t + .32:.3f});'); cue(t + .3, "swipe", .8)
A(f'tl.fromTo("#lgn", {{rotation:-75, scale:.4, opacity:0}}, {{rotation:0, scale:1, opacity:1, duration:1.0, ease:"elastic.out(1,.55)"}}, {t + .62:.3f});'); cue(t + .62, "whoosh", .7)
A(f'tl.fromTo("#lgdrop", {{y:0, opacity:0, scale:.4}}, {{y:0, opacity:1, scale:1, duration:.12, immediateRender:true}}, {t + 1.05:.3f});')
A(f'tl.to("#lgdrop", {{y:150, duration:.3, ease:"power2.in"}}, {t + 1.17:.3f}); tl.to("#lgdrop", {{opacity:0, scale:2.2, duration:.12}}, {t + 1.45:.3f});'); cue(t + 1.45, "plop")
for k in range(1, 8):
    A(f'tl.fromTo("#lgL{k}", {{y:90, scale:0, opacity:0}}, {{y:0, scale:1, opacity:1, duration:.42, ease:"back.out(2.4)"}}, {t + 1.2 + k * .07:.3f});')
    cue(t + 1.2 + k * .07, "tick", .7)
tg = t + 1.82
A(f'tl.fromTo(["#lgL0", "#lgh"], {{scale:2.8, opacity:0, rotation:-16}}, {{scale:1, opacity:1, rotation:0, duration:.42, ease:"back.out(1.7)"}}, {tg:.3f});')
cue(tg + .1, "boom"); shake(7, tg + .2, 14)
A(f'tl.fromTo(".lgP", {{y:-70, opacity:0}}, {{y:0, opacity:1, stagger:.06, duration:.35, ease:"back.out(2)"}}, {tg + .25:.3f});')
A(f'tl.fromTo("#lgnw", {{scaleX:0}}, {{scaleX:1, duration:.3, ease:"power2.out"}}, {tg + .5:.3f});')
A(f'tl.fromTo("#lgshine", {{x:0}}, {{x:1300, duration:.8, ease:"power2.inOut"}}, {tg + .65:.3f});'); cue(tg + .65, "sparkle")
for k in range(5):
    A(f'tl.fromTo("#sp7{k}", {{opacity:0, scale:0, rotation:0}}, {{opacity:1, scale:1, rotation:90, duration:.3, yoyo:true, repeat:1, immediateRender:false}}, {tg + .7 + k * .09:.3f});')
fin("#hd7", tg + .8, 30); cue(tg + .9, "chime")
A(f'tl.fromTo("#lgw", {{y:0}}, {{y:-12, duration:1, yoyo:true, repeat:3, ease:"sine.inOut", immediateRender:false}}, {tg + .6:.3f});')

# ------------------------------------------------------------------ personajes: labios, parpadeos
LINES_BY_SCN = {k: list(range(a, b + 1)) for k, (a, b) in enumerate(GROUPS)}
for p, kind, scn in INST:
    A(f'tl.set("#{p}m", {{scaleY:.18, transformOrigin:"50% 50%"}}, 0); tl.set(["#{p}e", "#{p}k", "#{p}b"], {{transformOrigin:"50% 50%"}}, 0);')
    talk(p, kind, LINES_BY_SCN[scn])
    blinks(p, SC[scn][0], SC[scn][1], seed=len(p) + scn)

# ------------------------------------------------------------------ cortes, barra de progreso
for k in range(len(SC)):
    s, e = SC[k]
    A(f'tl.from("#in{k}", {{opacity:0, scale:1.06, duration:.2, ease:"power2.out"}}, {s:.3f});')
    if k:
        cue(s - .15, "whoosh", .9)
A(f'tl.fromTo("#stripes", {{x:0}}, {{x:-900, duration:{DUR:.3f}, ease:"none"}}, 0);')
A(f'tl.fromTo("#prog", {{scaleX:0}}, {{scaleX:1, duration:{DUR:.3f}, ease:"none"}}, 0);')

CSS = f'''
@font-face {{ font-family:"Inter Display"; font-weight:900; src:url("assets/fonts/InterDisplay-Black.otf") format("opentype"); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; overflow:hidden; background:{NAVY}; }}
#root {{ position:relative; width:1080px; height:1920px; font-family:"Inter", sans-serif; color:{WHITE}; }}
.clip {{ position:absolute; left:0; top:0; width:1080px; height:1920px; overflow:hidden; }}
#bg {{ background: radial-gradient(120% 80% at 50% 30%, #12407e 0%, {NAVY} 60%, #050f24 100%); z-index:0; }}
#stripes {{ position:absolute; left:-600px; top:-600px; width:3200px; height:3200px; transform:rotate(-24deg);
  background: repeating-linear-gradient(90deg, rgba(255,255,255,.04) 0 70px, transparent 70px 160px); }}
#progc {{ z-index:20; height:12px; }}
#prog {{ position:absolute; left:0; top:0; width:1080px; height:10px; background:{YEL}; transform-origin:0 50%; }}
.scene {{ z-index:2; }}
.inner {{ position:absolute; inset:0; transform-origin:50% 45%; }}
.abs {{ position:absolute; }}
.center {{ position:absolute; left:0; width:1080px; text-align:center; }}
.center > span {{ display:inline-block; }}
.yel {{ color:{YEL}; }}
.char {{ position:absolute; transform-origin:50% 100%; }}
.pip {{ position:absolute; width:190px; z-index:6; transform-origin:50% 50%; }}
.pipc {{ width:190px; height:190px; border-radius:50%; overflow:hidden; border:7px solid {YEL}; background:#6fb7ff; box-shadow:0 10px 0 rgba(0,0,0,.3); }}
.pipl {{ margin:10px auto 0; width:max-content; font-weight:900; font-size:24px; letter-spacing:.08em; background:{NAVY}; padding:5px 14px; border-radius:10px; }}
.hook {{ left:40px; top:130px; width:1000px; text-align:center; font-family:"Inter Display"; font-weight:900; font-size:104px; line-height:1.0;
  text-shadow:0 8px 0 rgba(0,0,0,.35); }}
.hook .hw {{ display:inline-block; }}
.burstnum {{ left:240px; top:610px; width:600px; text-align:center; color:{NAVY}; }}
.burstnum b {{ display:block; font-family:"Inter Display"; font-weight:900; font-size:170px; line-height:.9; }}
.burstnum small {{ display:block; font-weight:900; font-size:40px; letter-spacing:.08em; }}
.bubble {{ left:650px; top:520px; width:300px; height:190px; background:#fff; border-radius:40px; display:flex; align-items:center; justify-content:center; gap:20px;
  box-shadow:0 12px 0 rgba(0,0,0,.25); }}
.bubble span {{ font-family:"Inter Display"; font-weight:900; font-size:120px; color:{BLUE}; }}
.comic {{ left:560px; top:500px; font-family:"Inter Display"; font-weight:900; font-size:140px; color:{YEL}; white-space:nowrap;
  text-shadow: 6px 6px 0 {RED}, -6px -6px 0 {RED}, 6px -6px 0 {RED}, -6px 6px 0 {RED}, 0 14px 0 rgba(0,0,0,.35); }}
.comic.small {{ font-size:92px; left:560px; top:430px; }}
.kick {{ font-weight:900; font-size:40px; letter-spacing:.14em; color:{NAVY}; background:{YEL}; padding:12px 32px; border-radius:999px; box-shadow:0 8px 0 rgba(0,0,0,.25); }}
.kick.big {{ font-size:56px; }}
.slot {{ position:absolute; width:246px; height:100px; border-radius:22px; border:5px dashed rgba(255,255,255,.55); background:rgba(255,255,255,.08);
  display:flex; align-items:center; justify-content:center; }}
.sq {{ position:absolute; font-family:"Inter Display"; font-weight:900; font-size:64px; color:rgba(255,255,255,.8); }}
.sw {{ position:absolute; opacity:0; display:flex; flex-direction:column; align-items:center; color:{NAVY}; line-height:1; }}
.sw b {{ font-family:"Inter Display"; font-weight:900; font-size:48px; }}
.sw small {{ font-weight:800; font-size:19px; margin-top:6px; letter-spacing:.03em; }}
.gas {{ overflow:hidden; }}
.fire {{ position:absolute; inset:0; background: radial-gradient(circle at 50% 8%, #fffbe0 0%, #ffd000 30%, rgba(255,90,0,.7) 60%, rgba(255,60,0,0) 85%); }}
.drop {{ position:absolute; width:16px; height:16px; border-radius:50%; background:#7fe0ff; box-shadow:0 0 0 3px rgba(255,230,0,.6); z-index:5; }}
.puff {{ position:absolute; width:80px; height:80px; border-radius:50%; background: radial-gradient(circle, rgba(200,200,210,.95), rgba(140,140,150,0) 70%); z-index:5; }}
.tag {{ font-family:"Inter Display"; font-weight:900; font-size:38px; color:{NAVY}; background:#fff; padding:8px 20px; border-radius:14px; box-shadow:0 8px 0 rgba(0,0,0,.3);
  white-space:nowrap; line-height:1.05; z-index:7; }}
.tag small {{ display:block; font-family:"Inter"; font-weight:800; font-size:24px; color:{BLUE}; }}
.tag.yel {{ background:{YEL}; }}
.badge {{ background:{YEL}; color:{NAVY}; border-radius:22px; padding:12px 24px; text-align:center; line-height:1; box-shadow:0 10px 0 rgba(0,0,0,.3); z-index:7; }}
.badge b {{ display:block; white-space:nowrap; font-family:"Inter Display"; font-weight:900; font-size:72px; }}
.badge small {{ display:block; font-weight:900; font-size:26px; margin-top:4px; }}
.badge.hot {{ background:{ORANGE}; color:#fff; }}
.badge.hot b {{ font-size:58px; }}
.force {{ z-index:8; text-align:center; }}
.force span {{ display:block; font-weight:900; font-size:30px; color:{YEL}; text-shadow:0 3px 0 {NAVY}; }}
.glowring {{ width:370px; height:370px; border-radius:50%; border:8px solid {YEL}; box-shadow:0 0 40px {YEL}; }}
.slab {{ text-align:center; font-weight:900; font-size:26px; letter-spacing:.1em; margin-top:6px; }}
.qtitle {{ left:50px; top:160px; width:980px; text-align:center; font-family:"Inter Display"; font-weight:900; font-size:76px; line-height:1.04; }}
.qtitle.big {{ font-size:92px; }}
.qtitle span {{ display:inline-block; }}
.barbox {{ left:90px; top:720px; width:900px; height:120px; border-radius:26px; background:rgba(255,255,255,.12); overflow:hidden; }}
.seg {{ position:absolute; top:0; height:120px; display:flex; align-items:center; justify-content:center; font-family:"Inter Display"; font-weight:900; font-size:64px; }}
.seg.blu {{ left:0; width:270px; background:{BLUE}; }}
.seg.hot {{ left:270px; width:630px; background:linear-gradient(90deg, {ORANGE}, {RED}); }}
.barlab {{ top:852px; font-weight:900; font-size:36px; letter-spacing:.06em; color:#9fd0ff; }}
.barlab.hot {{ color:#ffb27a; }}
.q3 {{ font-family:"Inter Display"; font-weight:900; font-size:96px; line-height:1.02; text-shadow:0 8px 0 rgba(0,0,0,.3); }}
.cmt {{ left:250px; top:1000px; width:700px; height:160px; background:#fff; color:#111; border-radius:28px; display:flex; align-items:center; gap:22px; padding:0 28px;
  box-shadow:0 14px 0 rgba(0,0,0,.3); }}
.cmt .av {{ width:96px; height:96px; border-radius:50%; background:linear-gradient(135deg, {BLUE}, {YEL}); flex:none; }}
.cmt b {{ font-size:30px; color:#666; }}
.ctx {{ font-family:"Inter Display"; font-weight:900; font-size:64px; display:flex; align-items:center; }}
.ctx i {{ display:inline-block; width:6px; height:62px; background:{BLUE}; margin-left:6px; }}
.cmtarrow {{ left:640px; top:915px; font-weight:900; font-size:44px; color:{YEL}; text-shadow:0 4px 0 rgba(0,0,0,.4); }}
.chip {{ display:inline-flex; align-items:center; gap:10px; font-weight:900; font-size:44px; padding:14px 30px; border-radius:999px; background:#fff; color:{NAVY};
  box-shadow:0 10px 0 rgba(0,0,0,.3); }}
.chip.ok {{ background:#2ecc71; color:#fff; }}
.chip.stars b {{ margin-left:10px; }}
.chip.more {{ background:{RED}; color:#fff; font-size:48px; }}
.photo {{ position:absolute; overflow:hidden; }}
.photo img {{ width:100%; height:100%; object-fit:cover; display:block; }}
.bleed {{ left:0; top:0; width:1080px; height:1920px; }}
.tint {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(10,31,68,.92), rgba(10,31,68,.55) 45%, rgba(10,31,68,.92)); }}
.brand {{ font-family:"Inter Display"; font-weight:900; font-size:128px; color:{YEL}; text-shadow:8px 8px 0 {BLUE}, 14px 14px 0 rgba(0,0,0,.35); white-space:nowrap; }}
.prize {{ left:0; top:520px; width:1080px; text-align:center; line-height:1; }}
.prize span {{ display:inline-block; font-weight:900; font-size:56px; letter-spacing:.06em; }}
.prize b {{ display:block; margin:12px auto 0; width:max-content; font-family:"Inter Display"; font-weight:900; font-size:132px; color:{NAVY}; background:{YEL};
  padding:6px 40px 14px; border-radius:30px; box-shadow:0 14px 0 rgba(0,0,0,.35); }}
.fine {{ left:60px; top:1290px; width:960px; text-align:center; font-size:26px; font-weight:600; color:rgba(255,255,255,.85); }}
.cf {{ position:absolute; border-radius:4px; z-index:9; }}
.card {{ left:70px; width:880px; height:260px; background:#fff; border-radius:40px; display:flex; align-items:center; gap:34px; padding:0 40px;
  box-shadow:0 16px 0 rgba(0,0,0,.3); color:{NAVY}; }}
.cinfo {{ flex:1; line-height:1.1; }}
.cinfo small {{ display:block; font-weight:800; font-size:32px; color:#6b7785; }}
.cinfo b {{ display:block; font-family:"Inter Display"; font-weight:900; font-size:66px; }}
.follow {{ position:relative; width:210px; height:76px; border-radius:18px; background:{BLUE}; color:#fff; font-weight:900; font-size:30px; }}
.follow span {{ position:absolute; inset:0; display:flex; align-items:center; justify-content:center; white-space:nowrap; }}
.sub6 {{ font-weight:800; font-size:50px; }}
.sub6 b {{ color:{YEL}; }}
.handles {{ display:inline-flex; align-items:center; gap:18px; background:rgba(255,255,255,.12); padding:14px 30px; border-radius:999px; }}
.handles b {{ font-family:"Inter Display"; font-weight:900; font-size:58px; margin-left:8px; }}
'''

HTML = f'''<!doctype html>
<html lang="es" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="vendor/gsap.min.js"></script>
<script src="vendor/SplitText.min.js"></script>
<script src="vendor/ScrambleTextPlugin.min.js"></script>
<style>{CSS}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR:.3f}" data-width="1080" data-height="1920">
<div id="bg" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="0"><div id="stripes"></div></div>
{"".join(S)}
<div id="progc" class="clip" data-start="0" data-duration="{DUR:.3f}" data-track-index="3"><div id="prog"></div></div>
</div>
<script>
gsap.registerPlugin(SplitText, ScrambleTextPlugin);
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
(P / "build" / "cues.json").write_text(json.dumps({
    "duration": DUR, "scenes": SC,
    "sections": {"explota": W(8, "empuja") - .06, "gasotica": W(17, "gasotica") - .1, "promo_start": SC[5][0],
                 "logo": T0, "logo_hit": T0 + 1.87, "end": L[-1]["end"]},
    "cues": sorted(CUES, key=lambda c: c["t"])}, indent=1))

# ------------------------------------------------------------------ subtítulos (libass)
SAY = {"D-Max": "Di Max", "Diay": "Diai", "diésel": "dísel"}
KEY = {"motor", "combustion", "explosiones", "cien", "que", "cuatro", "palabras", "pistones", "jeringa", "chupa", "aprieta",
       "explota", "sopla", "diez", "bujia", "chispa", "dos", "mil", "grados", "empujon", "escape", "gases", "ciguenal", "giro",
       "bici", "mitad", "treinta", "ciento", "calor", "solo", "diesel", "parte", "gasotica", "mejor", "atencion", "isuzu",
       "dmax", "premios", "facebook", "instagram", "voy"}
CAP_BASE = {"mec": "&H00FFFFFF&", "cli": "&H00FFE08A&"}


def ts(x):
    x = max(0.0, x)
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"


def groups_for(ln):
    words = ln["words"]
    out, wi = [], 0
    for tok in ln["text"].split():
        say = tok
        for k, v in SAY.items():
            say = say.replace(k, v)
        n = len([x for x in say.split() if norm(x)])
        if n == 0:
            continue
        if wi + n > len(words):
            break
        out.append((tok, words[wi]["s"], words[wi + n - 1]["e"]))
        wi += n
    if wi != len(words):
        out = [(w["w"], w["s"], w["e"]) for w in words]
    return out


ev = []
for ln in L:
    g = groups_for(ln)
    chunks, cur = [], []
    for k, (tok, s, e) in enumerate(g):
        if cur and (len(cur) >= 3 or sum(len(x[0]) + 1 for x in cur) + len(tok) > 16):
            chunks.append(cur); cur = []
        cur.append((tok, s, e))
        if re.search(r"[,.:;?!…]$", tok) or k == len(g) - 1 or (g[k + 1][1] - e > .3):
            chunks.append(cur); cur = []
    base = CAP_BASE[ln["who"]]
    for n, ch in enumerate(chunks):
        s = ch[0][1] - .04
        nxt = chunks[n + 1][0][1] - .04 if n + 1 < len(chunks) else ln["end"] + .1
        e = min(nxt, ch[-1][2] + .45)
        parts = []
        for tok, _, _ in ch:
            d = re.sub(r"[,.:;…]+$", "", tok).upper()
            parts.append(r"{\c&H0000F2FF&}" + d + "{\\c" + base + "}" if norm(tok) in KEY else d)
        ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\pos(540,1440)\\c{base}\\fscx78\\fscy78\\t(0,100,\\fscx104\\fscy104)\\t(100,170,\\fscx100\\fscy100)}}" + " ".join(parts))

ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,92,&H00FFFFFF,&H00FFFFFF,&H00140A05,&H96000000,-1,0,0,0,100,100,0,0,1,9,5,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
(P / "build" / "captions.ass").write_text(ASS)
print(f"hf/index.html ({len(HTML) // 1024} KB, {len(js)} animaciones) · {len(ev)} subtítulos · {len(CUES)} efectos · {DUR:.2f}s")
