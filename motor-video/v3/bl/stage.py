"""Director 3D en Blender: arma un escenario y pone cada cuadro (personajes, motor, camionetas, logo) como función pura de t."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from lib import *
import timeline as T
from timeline import W, WE, S, E, ss, env, clamp, EZ
from chars import Char, P
import sets, engine, json
from pathlib import Path
A = (T.ROOT.parent / "hf" / "assets").resolve(); FONT = A / "fonts" / "InterDisplay-Black.otf"
h01 = lambda n: (math.sin(n * 12.9898 + 78.233) * 43758.5453) % 1

# ------------------------------------------------------------------ habla: visemas por sílaba
VIS = {"a": (.95, .60), "e": (.58, .68), "i": (.32, .74), "o": (.78, .42), "u": (.42, .32)}


def visemes():
    out = {"mec": [], "cli": []}
    for l in T.L:
        for w in l["words"]:
            n = T.norm(w["w"]); vs = []; i = 0
            while i < len(n):
                c = n[i]
                if c in "aeiou" or (c == "y" and i == len(n) - 1):
                    if c in "iu" and i + 1 < len(n) and n[i + 1] in "aeo":
                        i += 1; continue
                    if c == "u" and i and n[i - 1] in "qg" and i + 1 < len(n) and n[i + 1] in "ei":
                        i += 1; continue
                    vs.append((c if c != "y" else "i", i > 0 and n[i - 1] in "mbp"))
                    if i + 1 < len(n) and n[i + 1] in "iu":
                        i += 1
                i += 1
            vs = vs or [("e", False)]; d = (w["e"] - w["s"]) / len(vs)
            for k, (v, lab) in enumerate(vs):
                out[l["who"]].append((w["s"] + k * d, w["s"] + (k + 1) * d, VIS[v], lab))
    return out


VI = visemes()


def mouth_at(who, t):
    o, w, tot = 0., 0., 0.
    for a, b, (vo, vw), lab in VI[who]:
        if a - .06 < t < b + .08:
            u = (t - a) / max(b - a, .05); e = ss((u + .18) / .38) * (1 - ss((u - .72) / .38)); 
            o = max(o, vo * e); w += vw * e; tot += e
    return o, (w / tot if tot > .05 else None)


def speaking(who, t):
    return max([env(t, l["start"] - .1, l["end"], .18, .3) for l in T.L if l["who"] == who] + [0])


# ------------------------------------------------------------------ actuación: (t, brazo derecho [x<0], brazo izquierdo [x>0])
ARMS = {
    "mec": [(0, "explain", "hold"), (W(0, "funciona") - .1, "hip", "point"), (W(0, "combustion") - .1, "explain", "explain"), (E(0), "rest", "side"),
            (S(2), "explain", "explain2"), (T.T_BOOM - .10, "side", "sideup"), (W(2, "cien") - .15, "hip", "point"), (S(4), "rest", "explain2"), (W(4, "enseño") - .1, "hip", "side"),
            (T.T_HALL, "hip", "explain"), (W(5, "suben") - .15, "hip", "sideup"), (W(5, "como") - .1, "explain", "explain2"), (W(6, "uno") - .1, "hip", "point"), (W(6, "baja") - .1, "hip", "sideup"),
            (S(8), "hip", "point"), (T.T_IGN - .05, "cheer", "cheer"), (W(8, "grados"), "shrug", "shrug"), (T.T_PUNCH - .02, "cheer", "cheer"), (W(9, "mueve") - .1, "hip", "side"),
            (S(12) - .05, "thumb", "hip"), (W(12, "ciguenal") - .12, "sideup", "hip"), (W(12, "sube") - .1, "explain", "explain"), (W(12, "como") - .1, "explain", "explain2"),
            (S(13), "rest", "hip"), (S(14), "explain", "hip"), (W(14, "treinta") - .15, "pointup", "hip"), (W(14, "resto") - .1, "hip", "sideup"), (S(16) - .1, "hip", "side"), (W(16, "bujia") + .1, "shrug", "shrug"),
            (W(16, "como"), "chin", "hip"), (W(16, "chispa"), "shrug", "shrug"), (W(16, "comenta") - .12, "hip", "point"), (W(16, "parte") - .1, "explain", "explain2"),
            (S(18) - .1, "cheer", "cheer"), (W(18, "ahi") - .1, "side", "side"), (W(18, "mejor") - .1, "hip", "thumb"), (T.T_TRUCK, "sideup", "sideup"), (W(19, "muchos") - .1, "cheer", "cheer"),
            (S(21) - .1, "wave", "hip"), (W(21, "facebook") - .1, "pointup", "hip"), (W(21, "perderte") - .1, "wave", "thumb")],
    "cli": [(0, "rest", "rest"), (S(1) - .1, "chin", "hip"), (W(1, "con") - .12, "shrug", "shrug"), (S(3) - .1, "face", "face"), (W(3, "y") - .05, "explain", "side"), (E(3) + .05, "rest", "hip"),
            (S(10) - .1, "rest", "rest"), (W(10, "gases") + .1, "cover", "shrug"), (S(11) - .1, "explain", "hip"), (W(11, "chupa") - .08, "point", "hip"), (W(11, "aprieta") - .08, "hold", "hip"), (W(11, "explota") - .08, "open_", "open_"), (W(11, "sopla") - .08, "explain2", "hip"),
            (S(13) - .1, "explain", "hip"), (W(13, "movimiento") - .1, "shrug", "shrug"), (S(14), "rest", "hip"), (S(15) - .1, "face", "face"), (S(17) - .1, "thumb", "hip"), (W(17, "donde") - .15, "chin", "hip"), (W(17, "merece") - .1, "explain", "explain"),
            (S(20) - .1, "face", "face"), (W(20, "ya") - .1, "cheer", "cheer"), (S(21) - .1, "hip", "wave"), (W(21, "instagram") - .1, "hip", "pointup"), (W(21, "perderte") - .1, "hip", "wave")],
}
P["open_"] = ((1.35, -.6, 2.6), (.3, .1, -.4), (.5, -.3, 1), (0, -1, .1), "open")
# ánimo: cejas(alto, ángulo, asimetría), ojo, feliz, sonrisa, boca mínima, (mirada x,y), (cabeza pitch,yaw,roll)
MOOD = {
    "norm": ((.02, .05, 0), 1., 0, .55, 0, (0, 0), (0, 0, 0)), "smug": ((.02, .12, .35), 1., 0, .8, 0, (0, 0), (0, 0, .06)), "joy": ((.08, .02, 0), 1.03, 0, .95, 0, (0, .1), (-.04, 0, 0)),
    "laugh": ((.10, .02, 0), 1., 1, 1., .55, (0, 0), (-.08, 0, .03)), "shock": ((.17, .02, 0), 1.20, 0, -.25, .85, (0, 0), (-.07, 0, 0)), "worry": ((.10, -.45, 0), 1.06, 0, -.35, 0, (.6, -.2), (.03, .35, .04)),
    "think": ((.08, .05, .55), 1., 0, -.1, 0, (-.6, .75), (-.05, -.18, .10)), "doubt": ((.06, -.15, .4), 1.02, 0, .1, 0, (.4, .3), (0, .1, .10)), "up": ((.08, .02, 0), 1.05, 0, .6, 0, (.7, .7), (-.12, .40, 0)),
    "side": ((.05, .1, 0), 1., 0, .6, 0, (.8, .1), (0, .38, 0)), "sideL": ((.05, .02, 0), 1., 0, .5, 0, (-.8, .1), (0, -.38, 0)), "hero": ((.0, .42, 0), 1., 0, .75, 0, (0, 0), (.03, 0, 0)), "ouch": ((.05, -.5, 0), .9, .0, -.6, .3, (-.4, .3), (.05, -.25, -.08)),
}
FACE = {
    "mec": [(0, "smug"), (W(0, "combustion") - .1, "joy"), (E(0), "side"), (S(2), "hero"), (T.T_BOOM + .05, "joy"), (W(2, "cien") - .1, "smug"), (S(4), "side"), (W(4, "enseño"), "joy"),
            (T.T_HALL, "joy"), (W(5, "suben") - .1, "up"), (W(5, "como"), "joy"), (W(6, "uno"), "hero"), (W(6, "baja") - .1, "up"), (S(8), "hero"), (T.T_IGN, "shock"), (W(8, "grados"), "joy"), (T.T_PUNCH, "laugh"), (W(9, "mueve"), "joy"),
            (S(12) - .05, "laugh"), (W(12, "ciguenal") - .1, "joy"), (W(12, "como"), "smug"), (S(13), "side"), (S(14), "smug"), (W(14, "treinta") - .1, "up"), (W(14, "resto") - .1, "doubt"), (S(16), "smug"), (W(16, "bujia"), "shock"), (W(16, "bujia") + .55, "doubt"),
            (W(16, "como"), "think"), (W(16, "chispa"), "doubt"), (W(16, "comenta") - .1, "hero"), (W(16, "parte") - .1, "joy"), (S(18) - .1, "joy"), (W(18, "mejor") - .1, "laugh"), (T.T_TRUCK, "joy"), (W(19, "muchos"), "laugh"), (S(21) - .1, "joy"), (W(21, "perderte"), "laugh")],
    "cli": [(0, "sideL"), (S(1) - .1, "think"), (W(1, "con") - .1, "doubt"), (T.T_BOOM, "shock"), (S(3) - .1, "shock"), (W(3, "y") + .1, "worry"), (S(4), "sideL"), (S(10), "sideL"), (W(10, "gases") + .1, "ouch"), (S(11) - .1, "joy"), (W(11, "sopla"), "laugh"),
            (S(13) - .1, "doubt"), (S(14), "sideL"), (W(14, "calor"), "worry"), (S(15) - .1, "shock"), (S(17) - .1, "joy"), (W(17, "donde") - .15, "think"), (W(17, "merece") - .1, "doubt"), (S(20) - .1, "shock"), (W(20, "ya") - .08, "laugh"), (S(21) - .1, "joy"), (W(21, "perderte"), "laugh")],
}
JUMP = {"mec": [(T.T_IGN, .30), (T.T_PUNCH, .5), (S(12), .3), (S(18), .4), (W(19, "muchos"), .5), (W(19, "premios"), .4)],
        "cli": [(S(3), .55), (W(11, "explota"), .4), (S(15), .5), (S(20), .5), (W(20, "ya"), .75), (W(20, "voy") + .22, .7), (W(20, "alla") - .02, .7), (W(21, "instagram"), .3)]}


def key(tr, t):
    k = 0
    while k + 1 < len(tr) and tr[k + 1][0] <= t:
        k += 1
    return tr[max(k - 1, 0)], tr[k]


mixv = lambda a, b, u: tuple(x + (y - x) * u for x, y in zip(a, b))


def arm_mix(a, b, u, u2):
    A_, B = P[a], P[b]
    return dict(pos=mixv(A_[0], B[0], u), bend=mixv(A_[1], B[1], u), d=mixv(A_[2], B[2], u2) if abs(sum(x * y for x, y in zip(A_[2], B[2]))) < 5 else B[2], n=mixv(A_[3], B[3], u2), shape=(B if u2 > .45 else A_)[4])


def char_state(who, t, place):
    x, y, z, ry, sc = place; sp = speaking(who, t); o, w = mouth_at(who, t); seed = 1.7 if who == "mec" else 4.1
    a, b = key(ARMS[who], t); u = (t - b[0]) / .34; ub = EZ["back"](clamp(u)) if u < 1 else 1; us = ss(u)
    arms = []
    for i, sd in enumerate((-1, 1)):
        m = arm_mix(a[1 + i], b[1 + i], ub, us); nm = b[1 + i]
        k = sp * (1. if nm not in ("rest", "hip", "chin") else .25); e = o * k
        m["pos"] = (m["pos"][0] + .05 * k * math.sin(t * 5.3 + i * 2 + seed), m["pos"][1] - .05 * e, m["pos"][2] + .03 * math.sin(t * 2.1 + i + seed) + .10 * e * (1 if i else .7))
        if nm == "wave":
            q = math.sin(t * 10.5) * us; m["pos"] = (m["pos"][0] + .18 * q, m["pos"][1], m["pos"][2]); m["d"] = (m["d"][0] + .45 * q, m["d"][1], m["d"][2])
        if nm == "cheer":
            m["pos"] = (m["pos"][0], m["pos"][1], m["pos"][2] + .14 * math.sin(t * 13 + i * .7))
        arms.append(m)
    fa, fb = key(FACE[who], t); u = ss((t - fb[0]) / .20); F, G = MOOD[fa[1]], MOOD[fb[1]]; mx = lambda i: F[i] + (G[i] - F[i]) * u; mv = lambda i: mixv(F[i], G[i], u)
    br, ey, hp, sm, mn, lk, hd = mv(0), mx(1), mx(2), mx(3), mx(4), mv(5), mv(6)
    # parpadeo
    per = 2.6; c = math.floor((t + seed) / per); bt = (t + seed) - c * per - .4 - h01(c * 3 + seed) * 1.7; bl = math.sin(math.pi * bt / .19) if 0 < bt < .19 else 0
    turn = max(0, math.sin(math.pi * clamp((t - fb[0]) / .22))) if fa[1] != fb[1] and fb[0] - T.SHOTS[T.shot_i(t)][0] > .3 else 0      # parpadea al cambiar de ánimo (no en los cortes)
    bl = max(bl, .8 * turn) if ey < 1.12 and hp < .3 else 0
    jump, sq = 0, 0
    for tj, h in JUMP[who]:
        d = .42 * math.sqrt(h / .45); q = t - tj
        if -.10 < q < 0: sq = max(sq, ss((q + .10) / .10))
        elif 0 <= q < d: jump = max(jump, h * 4 * (q / d) * (1 - q / d)); sq = min(sq, -.5 * math.sin(math.pi * q / d))
        elif d <= q < d + .22: sq = max(sq, math.sin(math.pi * (q - d) / .22) * .9)
    bob = .5 + .5 * math.sin(t * 5.2 + seed); sway = .45 * math.sin(t * 1.7 + seed) * (0.5 + .5 * sp)
    sq += .14 * bob * sp + .10 * math.sin(t * 2.2 + seed)
    blip = o * sp
    head = (hd[0] - .07 * blip + .03 * math.sin(t * 2.9 + seed) + (.05 * math.sin(t * 6.1) * (1 - sp) if h01(math.floor(t / 1.4) + seed) > .62 else 0), hd[1] - ry * .7 + .06 * math.sin(t * 1.3 + seed) * (.4 + sp), hd[2] + .05 * math.sin(t * 2.3 + seed) * (.4 + sp))
    op = max(o, mn * (1 if o < .1 else .5)); wd = (w if w else (.62 if sm > 0 else .46)); wd = .55 * wd + .45 * (.68 if sm > .3 else .50) if w else (.66 if sm > .4 else .46)
    if mn > .6 and o < .1: wd = .42
    return dict(loc=(x, y, z), ry=ry, jump=jump, lean=.03 * math.sin(t * 1.9 + seed) + .05 * blip, sway=sway, squash=sq, head=head, arms=arms, look=(clamp(lk[0], -1, 1), clamp(lk[1], -1, 1)), blink=clamp(bl), eye=ey, happy=hp, brow=(br[0] + .05 * blip, br[1], br[2]), mouth=(op, wd, sm, 0))


# ------------------------------------------------------------------ gases del motor (función del ángulo)
RS = np.random.default_rng(11); RP = RS.uniform(0, 1, (170, 6))
CY = hexc("#2fb4ff"); DB = hexc("#1b6cff"); OR = hexc("#ff7a14"); GR = hexc("#8a8c96")


def path(pts, s):
    s = clamp(s) * (len(pts) - 1); i = min(int(s), len(pts) - 2); u = s - i; p = [np.array(pts[max(0, min(len(pts) - 1, j))], float) for j in (i - 1, i, i + 1, i + 2)]
    return .5 * (2 * p[1] + (p[2] - p[0]) * u + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * u * u + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * u ** 3)


def engine_state(t, skel=False):
    D = engine.DECK; th = T.theta(t); ph = (th % 720) / 180; _, pin, _ = engine.kin(th); top = pin + engine.CROWN; Bz = engine.BORE
    st = dict(th=th, vin=0, vex=0, gas=(CY, 0, 0), fire=0, spark=0, mix=[], flame=[], smoke=[], lift=0)
    st["vin"] = ss(ph / .12) * (1 - ss((ph - .92) / .14)) if ph < 2 else 0; st["vex"] = ss((ph - 2.95) / .12) * (1 - ss((ph - 3.88) / .12)) if ph > 2.9 else 0
    if 0 < T.W(6, "chupa") - .1 < t < T.W(6, "baja"): st["vin"] = ss((t - T.W(6, "chupa") + .1) / .2)
    H = max(D - top, .05); IN = [(-4.95, .45, D + 2.2), (-4.3, .55, D + .95), (-3.2, .5, D + .8), (-2.4, .05, D + .8), (-1.1, 0, D + .62), (-.66, -.02, D + .1)]
    def spot(r, k=1.):
        a = math.pi * r[1]; q = (Bz - .16) * math.sqrt(r[0]); return np.array([q * math.cos(a), .12 + q * math.sin(a) * .8 * k, top + .12 + (H - .15) * r[2]])
    if ph < 2:
        for k in range(150):
            r = RP[k]; born = r[3] * .80; q = (ph - born + .28) / .28 if ph < 1.08 else 2
            if q <= 0: continue
            j = .05 * np.array([math.sin(t * 7 + k), 0, math.cos(t * 6 + k * 2)])
            if q < 1: p = path(IN, q); p = p + np.array([0, (r[4] - .5) * .3, (r[5] - .5) * .4]) * (1 - q * .5); s = .95
            else:
                u = ss((q - 1) * 1.6); p = np.array(IN[-1]) * (1 - u) + spot(r) * u + j; s = .95 if ph < 1 else .95 - .30 * (ph - 1)
            st["mix"].append((*p, s))
        a = .10 + .16 * clamp(ph); st["gas"] = (CY if ph < 1 else tuple(c + (d - c) * (ph - 1) for c, d in zip(CY, DB)), a if ph < 1 else .26 + .30 * (ph - 1), .55 + .7 * max(0, ph - 1))
    if 2 <= ph < 3.05:
        q = clamp(ph - 2); hot = 1 - .72 * ss(q * 1.05); fl = .85 + .15 * math.sin(t * 41) * math.sin(t * 23)
        st["fire"] = hot * fl; st["gas"] = (OR, .42 * hot + .12, 1.5 * hot + .35); n = 60
        for k in range(n):
            r = RP[k]; p = spot((r[0], r[1], .15 + .8 * r[2]), .7); s = (.55 + .70 * r[4]) * (hot ** .8) * (.85 + .25 * math.sin(t * 19 + k * 2)) * min(1.5, .55 + H * .45)
            st["flame"].append((*p, s))
    if ph >= 3 or ph < 1.2:
        q = ph - 3 if ph >= 3 else ph + 1; EX = [(.1, .1, top + .5 * H), (.66, 0, D + .05), (1.1, 0, D + .62), (2.4, .05, D + .8), (3.4, .55, D + .8), (4.4, .55, D + .62), (4.75, .4, D - .6), (4.75, .2, D - 2.4), (5.25, -.7, D - 3.5)]
        if T.W(6, "uno") > t: q = 9
        if q < 2.3:
            if ph >= 3: st["gas"] = (GR, .34 * (1 - q) + .02, .35)
            for k in range(46):
                r = RP[k]; s = q * 2.1 - r[3] * 1.05
                if s <= 0: continue
                if s < 1: p = path(EX, s) + np.array([(r[4] - .5), 0, (r[5] - .5)]) * (1.5 * max(0, 1 - s * 7) + .28); z = .75 + .5 * r[1]
                else:
                    v = s - 1; p = np.array(EX[-1]) + np.array([.2 + (r[4] - .3) * 1.4 * v, -2.6 * v * (.6 + r[2]), -1.2 * v + 2.4 * v * v * r[5]]); z = (.7 + 2.4 * v) * (1 - ss((v - .45) / .75)) * (.7 + .5 * r[1])
                st["smoke"].append((*p, z))
    # chispa: ráfaga larga cuando la nombra, un destello en los demás ciclos
    tc = T.W(8, "chispa") - .06
    if tc < t < T.T_IGN + .05: st["spark"] = (.55 + .45 * h01(math.floor(t * 24))) * (1 if (t - tc) % .30 < .20 else .0); st["srot"] = math.floor(t * 12)
    elif ph >= 1.93 and ph < 2.12 and t > T.S(11): st["spark"] = 1; st["srot"] = 1.
    return st


# ------------------------------------------------------------------ escenario
class Stage:
    def __init__(s, scn):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.sc = bpy.context.scene; s.scn = scn; COL[0] = s.sc.collection
        s.C = {}
        if scn == "garage":
            s.X = sets.make_garage(A, FONT); s.chars(); s.boom = engine.Swarm("boom", 44, engine.FIRE() + [mat("smk", "#8b8d98", .9, emit=.05)], None, .5, ol=.03)
            s.bl = point("boomL", (3.4, 1.4, 3.2), 0, .6, "#ff8a2a"); s.drops()
        if scn == "hall":
            s.X = sets.make_hall(A); s.E = engine.Engine(A); s.chars(); s.car, h = sets.make_car(); h.rotation_euler = (0, 0, 0); s.car.scale = (.95,) * 3; bpy.data.objects["car_rod"].hide_render = True
            s.plug = empty("bigplug", None, (1.35, .6, .75)); engine.make_plug(s.plug, 3.1); s.poof = engine.Swarm("poof", 30, [mat("puf1", "#f4f6fa", .9, emit=.12), mat("puf2", "#d5dbe6", .9, emit=.1)], None, .55, ol=.03); s.syringe()
        if scn == "station":
            s.X = sets.make_station(A, FONT); s.chars()
        if scn == "logo":
            s.X = sets.make_logo(json.loads((T.ROOT / "data" / "logo.json").read_text()), None)
        s.cam = obj("cam", bpy.data.cameras.new("cam")); s.cam.data.sensor_fit = "VERTICAL"; s.cam.data.sensor_height = 24; s.sc.camera = s.cam; s.cam.data.clip_end = 300

    def chars(s):
        s.C = {k: Char(k, A) for k in ("mec", "cli")}; w = s.C["mec"].wrench; w.parent = s.C["mec"].hands[1][0]; w.location = (0, -.13, .2); w.rotation_euler = (0, 1.35, 0); s.wr = w

    def drops(s):
        """10 gotas de gasolina: 3 se vuelven movimiento, 7 se van en calor"""
        dr = lambda p: smin(ell(p, (0, 0, 0), (.25, .25, .25)), cap(p, (0, 0, .05), (0, 0, .46), .20, .01), .12)
        def fl(p):
            q = p + V(.05, 0, 0) * np.sin(p[..., 2:3] * 8); d = smin(ell(q, (0, 0, -.02), (.24, .20, .24)), cap(q, (0, 0, 0), (.02, 0, .55), .18, .02), .1)
            return smin(d, smin(cap(q, (-.13, 0, 0), (-.21, 0, .34), .11, .02), cap(q, (.13, 0, .02), (.20, 0, .28), .10, .02), .05), .05)
        s.D = []; b = {}
        for n, f, m in (("o", dr, mat("dgas", "#ffab0f", .08, coat=1., emit=.25)), ("b", dr, mat("dblu", "#1684ff", .08, coat=1., emit=.5)), ("f", fl, mat("dfl", "#000000", .5, emit=1., ecol="#ff4a08")), ("g", fl, mat("dfl2", "#000000", .5, emit=1., ecol="#ffd23a"))):
            b[n] = sculpt("d_" + n, f, (-.45, -.4, -.4), (.45, .4, .75), .03, m, None, .028 if n != "g" else 0); b[n].hide_render = True; b[n].location = (0, 0, -60)
        for i in range(10):
            e = empty(f"drop{i}", None, ((i % 5 - 2) * .88, -.3, 6.15 - (i // 5) * 1.02)); d = {}
            for n in b:
                o = obj(f"dr{i}{n}", b[n].data, e); 
                if n == "g": o.scale = (.6, .7, .6); o.location = (0, -.10, -.03)
                if n != "g": cam_only(obj(f"dr{i}{n}k", bpy.data.objects[f"d_{n}_ink"].data, o))
                d[n] = o
            s.D.append((e, d))

    def syringe(s):
        g = s.syr = empty("syr", None, (3.55, -2.6, 4.0)); gl = mat("sglass", "#cfeaff", .05, alpha=.28, coat=1.); lathe("sy_b", [(.12, 0), (.12, .25), (.62, .35), (.62, 3.0), (.80, 3.0), (.80, 3.12), (.56, 3.12), (.56, .42), (.10, .30)], gl, g); lathe("sy_n", [(0, -1.0), (.03, -1.0), (.035, 0), (.12, 0), (.12, .06), (0, .06)], mat("steel", "#cfd6de"), g)
        s.syp = empty("syp", g); prim("sy_p", "cyl", mat("rub", "#15161a"), s.syp, (0, 0, 0), size=(.54, 0, .26), bevel=.05); prim("sy_r", "cyl", mat("canw", "#fbfbf6"), s.syp, (0, 0, 1.55), size=(.11, 0, 3.0), bevel=.02, ol=.03); prim("sy_t", "cyl", mat("yel", "#ffd21a"), s.syp, (0, 0, 3.1), size=(.62, 0, .16), bevel=.05, ol=.04)
        s.syl = lathe("sy_l", [(0, 0), (.53, 0), (.53, 1), (0, 1)], mat("sliq", "#2fa8ff", .1, coat=1., emit=.5), g, (0, 0, .42))
        for k in range(6): prim(f"sy_m{k}", "box", mat("frame", "#20304e"), g, (0, -.625, .7 + k * .38), size=(.34 if k % 2 else .55, .02, .045), bevel=0)

    # -------------------------------------------------------------- un cuadro
    def pose(s, t):
        pos, look, fov, scn, o, k = T.camera(t); assert scn == s.scn, (t, scn, s.scn)
        c = s.cam; c.location = tuple(pos); c.rotation_euler = (Vector(look) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); c.data.angle_y = math.radians(fov)
        f = o.get("f"); c.data.dof.use_dof = bool(f)
        if f:
            tgt = Vector(o["cli"][:3] if "cli" in o else o["mec"][:3] if "mec" in o else look) + Vector((0, -.8, 3.0 if "cli" in o or "mec" in o else 0)) if k != 10 else Vector((0, 0, 8.5)); c.data.dof.focus_distance = (tgt - Vector(pos)).length; c.data.dof.aperture_fstop = f * (.35 if s.scn != "hall" or k != 10 else .25) * 1.0
        for n, C in s.C.items():
            on = n in o; set_vis(C.root, on)
            if on:
                pl = list(o[n])
                if n == "mec" and "lift" in o: pl[2] = o["lift"] + .10 * math.sin(t * 1.4)
                C.root.scale = (pl[4],) * 3; C.apply(char_state(n, t, pl))
        if s.C: set_vis(s.wr, "mec" in o and t < W(0, "funciona"))
        getattr(s, "p_" + s.scn)(t, o, k)

    def p_garage(s, t, o, k):
        b = []; e = 0; O = np.array([3.62, 2.35, 2.2])
        for i, (tb, a) in enumerate([(T.T_BOOM, 1.)] + [(W(2, "cien") + j * .26, .48) for j in range(7)] + [(W(3, "y") + .5, .4)]):
            u = t - tb
            if 0 <= u < 1.3:
                e = max(e, a * math.exp(-u * 7))
                for j in range(44 if a == 1 else 9):
                    r = RP[(j * 3 + i * 7) % 170]; th = 6.283 * r[0]; el = .15 + 1.3 * r[1]; v = (.8 + 1.5 * r[2]) * a; x = 1 - math.exp(-u * 5.5)
                    p = O + x * v * 1.15 * np.array([math.cos(th) * math.cos(el), -abs(math.sin(th)) * math.cos(el), math.sin(el)]) + np.array([0, 0, .8 * u * u])
                    z = a * (.55 + .9 * r[3]) * ss(u / .06) * (1 - ss((u - .18 - .5 * r[4]) / (.45 if j % 4 != 3 else .8)))
                    if len(b) < 44: b.append((*p, z))
        s.boom.set(sorted(b, key=lambda q: 0)); s.bl.data.energy = 1500 * e; s.X["hood"].rotation_euler.x = math.radians(-58 - 16 * e)
        on = bool(o.get("drops")); 
        for i, (en, d) in enumerate(s.D):
            t0 = W(13, "gasolina") - .1 + i * .045; q = EZ["back"](clamp((t - t0) / .35)) if t > t0 else 0; col, row = i % 5, i // 5
            blue = i in (0, 1, 2); tb = W(14, "treinta") - .10 + i * .12; tf = W(14, "resto") + .02 + (i - 3) * .09 
            B = blue and t > tb; Fl = (not blue) and t > tf; u = t - (tb if blue else tf); pk = 1 + .45 * math.exp(-u * 6) * (1 if u > 0 else 0)
            for n, ob in d.items(): set_vis(ob, on and q > .01 and ((n == "o" and not B and not Fl) or (n == "b" and B) or (n in "fg" and Fl)))
            x0 = (col - 2) * .88; z0 = 6.15 - row * 1.02; hop = .16 * abs(math.sin((t - tb) * 7 + i)) * math.exp(-max(0, t - tb - 1.6)) if B else 0
            fz = (1 + .10 * math.sin(t * 17 + i * 1.9), 1, 1 + .16 * math.sin(t * 21 + i * 2.3)) if Fl else (1, 1, 1)
            en.location = (x0, -.3, z0 + hop + .05 * math.sin(t * 2.4 + i * .8)); en.scale = tuple(1.18 * max(q, .001) * pk * v for v in fz); en.rotation_euler = (0, .10 * math.sin(t * 2 + i), .5 * math.sin(t * 1.3 + i))

    def p_hall(s, t, o, k):
        eng = "plug" not in o; set_vis(s.E.root, eng); st = None
        if eng:
            st = engine_state(t)
            if o.get("skel"): st["lift"] = 14 * EZ["in"](clamp((t - W(12, "ciguenal") + .25) / .75)); 
            set_vis(s.E.pipeE, True); s.E.apply(st)
            for m in (s.E.parts, s.E.flame, s.E.smoke): pass
        for i, (g, w) in enumerate(s.X["gears"]): g.rotation_euler = (0, 0, (t - 14) * w * 3.0)
        L = "mec" in o and "lift" in o; set_vis(s.X["lift"], L); set_vis(s.X["base"], L); z = (o.get("lift", 0) + .10 * math.sin(t * 1.4)) if L else 1
        if L: x, y = o["mec"][:2]; s.X["lift"].location = (x, y, z); s.X["base"].location = (x, y, .18)
        h = max(z - .5, .05) / 3; an = math.asin(clamp(h / 2.75, 0, .98))
        for kk, yo, sl, b in s.X["arms"]:
            set_vis(b, L)
            if L: b.location = (x, y + yo, .34 + h * (kk + .5)); b.rotation_euler = (0, sl * an, 0); b.scale = (1, 1, 1)
        con = bool(o.get("car")); set_vis(s.car, con); bpy.data.objects["car_rod"].hide_render = True
        if con:
            u = clamp((t - W(9, "mueve") + .30) / 1.35); s.car.location = (-13 + 27 * EZ["io"](u) if u < 1 else 14, -7.2, .05 * abs(math.sin(t * 16))); s.car.rotation_euler = (0, 0, math.radians(90))
            for ob in bpy.data.objects:
                if ob.name.startswith("car_wh") and ob.name.endswith("x"): ob.rotation_euler = (0, math.pi / 2, 0)
        pg = "plug" in o; tb = W(16, "bujia") + .04; set_vis(s.plug, pg and t < tb + .04)
        if pg: s.plug.rotation_euler = (0, .06 * math.sin(t * 2), t * 1.1); s.plug.scale = (1 + .10 * ss((t - tb + .1) / .12),) * 3
        b = []
        if pg and 0 <= t - tb < 1.4:
            u = t - tb
            for j in range(30):
                r = RP[j]; x = 1 - math.exp(-u * 5); a = 6.283 * r[0]; b.append((1.35 + x * 2.2 * r[1] * math.cos(a), .4 - 1.2 * x * r[2], .8 + 6.6 * r[3] + x * .8 * r[4], (.9 + 1.3 * r[5]) * ss(u / .06) * (1 - ss((u - .15 - .35 * r[2]) / .5))))
        s.poof.set(b)
        q = EZ["back"](clamp((t - W(5, "como") + .20) / .35)) * (1 - ss((t - E(5) - .02) / .15)) if t < S(6) + .3 else 0; set_vis(s.syr, q > .02)
        if q > .02:
            top = engine.kin(T.theta(t))[1] - engine.CZ; v = (top - (engine.LR - engine.R)) / (2 * engine.R); s.syr.scale = (max(q, .01) * 1.18,) * 3; s.syp.location.z = .62 + 1.75 * (1 - v); s.syl.scale = (1, 1, max(.08 + 1.75 * (1 - v), .02))

    def p_station(s, t, o, k):
        a, b = s.X["trucks"]; on = bool(o.get("trucks")); set_vis(a, on); set_vis(b, on)
        for i, tk in enumerate((a, b)):
            sd = -1 if i == 0 else 1; t0 = T.T_TRUCK + i * .10; u = clamp((t - t0) / .75); e = EZ["out"](u); br = t - t0 - .60
            x, y = sd * (2.75 + 15 * (1 - e)), 1.2 - 4.5 * (1 - e) * 0; yaw = sd * -.30 * 1 + sd * -1.0 * (1 - ss((u - .35) / .65)) * (1 if u < 1 else 0)
            tk.location = (x, y + (1.0 if o.get("gifts") == 2 else 0), 0); pit = .035 * math.exp(-br * 6) * math.sin(br * 17) if br > 0 else -.02 * (1 - u); tk.rotation_euler = (pit, 0, -sd * .32 * 1 if True else yaw)
        g = o.get("gifts", 0); t0 = W(19, "muchos") - .05
        for i, e in enumerate(s.X["gifts"]):
            u = t - t0 - i * .10; set_vis(e, bool(g) and u > 0); x, y = ((-1.0, -2.6), (1.15, -3.2), (-3.9, -3.4), (3.95, -3.0))[i]
            z = max(0, 8 * (1 - (u / .36) ** 2)) if u < .36 else .55 * abs(math.sin((u - .36) * 9)) * math.exp(-(u - .36) * 5); q = math.exp(-max(0, u - .36) * 9) * .22 * math.cos((u - .36) * 22) if u > .36 else 0
            if g == 2: x *= 1.25; y += 2.2
            b_ = ((RED1 := .95), .8, .72, .82)[i]; e.location = (x, y, z); e.scale = (b_ * (1 + q), b_ * (1 + q), b_ * (1 - q)); e.rotation_euler = (0, 0, (-.2, .25, .35, -.3)[i])
        tc = [W(18, "gasotica") - .05, W(19, "muchos") - .05, W(20, "ya") - .1, W(21, "perderte")]
        for ob, x, y, r, sp, ph, w in s.X["conf"]:
            on2 = False
            for t1 in tc:
                u = t - t1 - r * .9
                if 0 < u < 12 / sp: z = 12 - sp * u; on2 = True; break
            set_vis(ob, on2)
            if on2: ob.location = (x + .5 * math.sin(t * 2 + ph), y - 1.5, z); ob.rotation_euler = (t * w + ph, t * w * .7, ph)

    def p_logo(s, t, o, k):
        P_ = s.X["P"]; t0 = T.T_LOGO + .05; R = lambda a, d, e="back": EZ[e](clamp((t - t0 - a) / d))
        def put(n, sc, rot=(0, 0, 0), dy=0, dx=0, dz=0):
            e = P_[n]
            if "o" not in e: e["o"] = tuple(e.location)
            x, y, z = e["o"]; e.location = (x + dx, y + dy, z + dz); e.scale = (max(sc, .001),) * 3; e.rotation_euler = rot; set_vis(e, sc > .01)
        u = R(0, .55); put("blue", u); q = R(.18, .7, "out"); put("red", q, (0, 3.6 * (1 - q), 0), -3 * (1 - q)); q = R(.30, .75, "out"); put("yellow", q, (0, 4.6 * (1 - q), 0), -5 * (1 - q))
        x = t - t0 - .62; q = clamp(x / .22); el = 1 - math.exp(-max(x, 0) * 5.5) * math.cos(max(x, 0) * 13)
        for j, n in enumerate(("sil", "ngray", "nbody")): put(n, q * (.4 + .6 * el) if x > 0 else 0, (0, -1.3 * (1 - el), 0), -2.5 * (1 - el) * (j + 1) * .4)
        put("nwhite", R(2.35, .3) if t > t0 + 2.35 else 0)
        d = P_["drop"]; u = t - t0 - 1.02; set_vis(d, 0 < u < .44); d.location = (-2.88, -.95, -.30 - 6.5 * max(0, u - .14) ** 2 * 2.2); q = ss(u / .13) * 1.15; d.scale = (max(q, .01),) * 3
        for j in range(1, 8):
            u = t - t0 - 1.15 - j * .075; q = EZ["back"](clamp(u / .38)) if u > 0 else 0; put(f"L{j}", q, (0, 0, 0), -1.6 * (1 - ss(u / .3)), 0, -.9 * (1 - ss(u / .3)))
        u = t - t0 - 1.80; q = EZ["out"](clamp(u / .26)); 
        for n in ("L0", "halo"): put(n, (2.9 - 1.9 * q) * (1 + .10 * math.exp(-max(0, u - .26) * 8) * math.sin(max(0, u - .26) * 24)) if u > 0 else 0, (0, .35 * (1 - q), 0), -7 * (1 - q))
        for j in range(5):
            u = t - t0 - 2.12 - j * .06; q = ss(u / .24); put(f"P{j}", q, (0, 0, 0), -2 * (1 - q), 0, .8 * (1 - q))
        s.X["rays"].rotation_euler = (0, (t - t0) * .16, 0); u = t - t0 - 2.3
        s.X["root"].rotation_euler = (.05 * math.sin(t * 1.3), 0, (.32 * math.sin(u * 1.55) * math.exp(-max(u, 0) * .35) if u > 0 else 0) + .05 * math.sin(t)); s.X["root"].location = (0, 0, .35 + .05 * math.sin(t * 2))
        for ob in bpy.data.objects:
            if ob.name in ("k", "f") and ob.type == "LIGHT": ob.visible_glossy = False
            if ob.name == "strip" and u > 0: ob.location.x = -9 + 11 * ss(u / 1.3)
