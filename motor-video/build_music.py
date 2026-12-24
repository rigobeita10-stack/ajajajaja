"""Música y efectos sintetizados en código (sin derechos de autor) -> data/music.wav, data/sfx.wav

Lee build/cues.json (lo escribe build_scenes.py) para que cada efecto caiga en su animación.
El tempo se ajusta para que DOS golpes caigan justo en el compás: "¡explota!" y "¡En Gasotica!".
Estructura: gancho con ritmo -> motor (sube) -> DROP en "explota" -> eficiencia (media) ->
diésel (misterio, sin batería) -> pregunta (subida) -> DROP en "Gasotica" -> promo y redes ->
sting del logo (subida + golpe + acorde final).
"""
import json, os, subprocess
from pathlib import Path
import numpy as np

P = Path(os.environ.get("MV_ROOT", Path(__file__).parent))
C = json.loads((P / "build" / "cues.json").read_text())
SR = 48000
DUR = C["duration"]
N = int(DUR * SR)
SC = C["scenes"]
SEC = C["sections"]
rng = np.random.default_rng(7)

T_EXP, T_GAS = SEC["explota"], SEC["gasotica"]
T_LOGO, T_HIT = SEC["logo"], SEC["logo_hit"] + 0.1   # +0.1: el golpe visual de la G llega un poco después
# tempo cercano a 118 BPM con un número entero de compases entre los dos drops
bars = round((T_GAS - T_EXP) / (4 * 60 / 118))
BAR = (T_GAS - T_EXP) / bars
BEAT = BAR / 4
BPM = 60 / BEAT
ORIGIN = T_EXP - np.ceil(T_EXP / BAR) * BAR

# Em - C - G - D
CHORDS = [(82.41, [329.63, 392.00, 493.88]),
          (65.41, [329.63, 392.00, 523.25]),
          (98.00, [293.66, 392.00, 493.88]),
          (73.42, [293.66, 369.99, 440.00])]

music = np.zeros(N)
sfx = np.zeros(N)


def add(buf, start, sig, gain=1.0):
    i = int(round(start * SR))
    if i >= len(buf) or i + len(sig) <= 0:
        return
    j = min(len(buf), i + len(sig))
    buf[max(i, 0):j] += gain * sig[max(0, -i):j - i]


def tone(freq, length, harmonics=(1.0, 0.35, 0.12), detune=0.0):
    t = np.arange(int(length * SR)) / SR
    s = np.zeros_like(t)
    for k, a in enumerate(harmonics, start=1):
        s += a * np.sin(2 * np.pi * freq * k * (1 + detune) * t)
    return s


def env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def band(sig, lo=None, hi=None):
    """Filtro por FFT (suficiente para efectos cortos y segmentos)."""
    F = np.fft.rfft(sig)
    f = np.fft.rfftfreq(len(sig), 1 / SR)
    m = np.ones_like(f)
    if lo:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(F * m, len(sig))


def kick():
    n = int(0.32 * SR); t = np.arange(n) / SR
    f = 46 + 115 * np.exp(-t / 0.025)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.14) + 0.3 * np.exp(-t / 0.004) * rng.standard_normal(n)


def clap():
    n = int(0.22 * SR); t = np.arange(n) / SR
    e = sum(np.exp(-np.maximum(t - d, 0) / 0.012) * (t >= d) for d in (0, 0.011, 0.022)) + 0.6 * np.exp(-t / 0.07)
    return band(rng.standard_normal(n), 900, 6000) * e


def hat(open_=False):
    n = int((0.16 if open_ else 0.04) * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 7000) * np.exp(-t / (0.05 if open_ else 0.01))


KICK, CLAP, HATC, HATO = kick(), clap(), hat(), hat(True)
S0, S1, S2, S3, S4, S5 = (SC[k][0] for k in range(6))

LAYERS = {   # pad, pluck, bass, kick, clap, hat, ohat, sixteen, pump
    "hook":  dict(pad=.5, pluck=.8, bass=.8, kick=.9, clap=0., hat=.7, ohat=0., sixteen=0, pump=.5),
    "build": dict(pad=.7, pluck=.8, bass=.7, kick=1., clap=0., hat=.8, ohat=0., sixteen=1, pump=.6),
    "full":  dict(pad=.7, pluck=.9, bass=1., kick=1., clap=.8, hat=.8, ohat=.6, sixteen=1, pump=1.),
    "half":  dict(pad=1., pluck=.7, bass=.6, kick=.6, clap=0., hat=0., ohat=0., sixteen=0, pump=.3),
    "light": dict(pad=1., pluck=.6, bass=0., kick=0., clap=0., hat=.4, ohat=0., sixteen=0, pump=0.),
    "rise":  dict(pad=.8, pluck=.8, bass=.8, kick=1., clap=0., hat=.8, ohat=0., sixteen=1, pump=.6),
    "logo":  dict(pad=0., pluck=0., bass=0., kick=0., clap=0., hat=0., ohat=0., sixteen=0, pump=0.),
}


def section(t):
    if t < S1:
        return "hook"
    if t < T_EXP:
        return "build"
    if t < S2:
        return "full"
    if t < S3:
        return "half"
    if t < S4:
        return "light"
    if t < T_GAS:
        return "rise"
    if t < T_LOGO:
        return "full"
    return "logo"


pump_env = np.ones(N)
bar = 0
while ORIGIN + bar * BAR < DUR:
    t0 = ORIGIN + bar * BAR
    bass_f, notes = CHORDS[bar % 4]
    for b in range(4):
        tb = t0 + b * BEAT
        if tb + BEAT < 0:
            continue
        g = LAYERS[section(max(tb, 0))]
        for f in notes:   # pad
            for d in (-0.004, 0.004):
                s = tone(f / 2, BEAT + 0.25, (1.0, 0.3, 0.1), d) * env(int((BEAT + 0.25) * SR), 0.08, 1.2)
                add(music, tb, s, 0.035 * g["pad"])
        if g["bass"]:     # bajo en corcheas
            for h in (0, 0.5):
                s = tone(bass_f, BEAT * 0.45, (1.0, 0.6, 0.3, 0.15)) * env(int(BEAT * 0.45 * SR), 0.005, 0.12)
                add(music, tb + h * BEAT, s, 0.13 * g["bass"] * (0.7 if h == 0 else 1.0))
        arp = [notes[0] * 2, notes[1] * 2, notes[2] * 2, notes[1] * 2]
        steps = 4 if g["sixteen"] else 2
        for e in range(steps):
            f = arp[(b * steps + e) % 4]
            s = tone(f, 0.3, (1.0, 0.5, 0.25, 0.1)) * env(int(0.3 * SR), 0.002, 0.09)
            add(music, tb + e * BEAT / steps, s, 0.05 * g["pluck"])
        if g["kick"]:
            add(music, tb, KICK, 0.55 * g["kick"])
        if g["clap"] and b in (1, 3):
            add(music, tb, CLAP, 0.16 * g["clap"])
        if g["hat"]:
            add(music, tb + BEAT / 2, HATC, 0.05 * g["hat"])
            if g["sixteen"]:
                for q in (0.25, 0.75):
                    add(music, tb + q * BEAT, HATC, 0.02 * g["hat"])
        if g["ohat"]:
            add(music, tb + BEAT / 2, HATO, 0.03 * g["ohat"])
        if g["pump"] and tb >= 0:
            n = int(BEAT * SR); i = int(tb * SR)
            pe = 1 - g["pump"] * 0.55 * np.exp(-np.arange(n) / SR / 0.09)
            j = min(N, i + n)
            pump_env[i:j] = np.minimum(pump_env[i:j], pe[:j - i])
    bar += 1


def roll_and_rise(t_drop, length, gain=1.0):
    """Redoble de clap que acelera + ruido que sube, terminando en t_drop."""
    n_roll = 16
    for k in range(n_roll):
        add(music, t_drop - length + k * length / n_roll, CLAP, (0.04 + 0.12 * k / n_roll) * gain)
    n = int(length * SR); t = np.arange(n) / SR
    add(music, t_drop - length, band(rng.standard_normal(n), 400) * (t / t[-1]) ** 2.5, 0.07 * gain)


roll_and_rise(T_EXP, BAR)
roll_and_rise(T_GAS, BAR)
music *= pump_env

# diésel: misterio -> filtro paso bajo suave
i0, i1 = int(S3 * SR), int(S4 * SR)
seg = band(music[i0:i1], None, 1400) * 1.3
fade = np.ones(i1 - i0); r = int(0.2 * SR)
fade[:r] = np.linspace(0, 1, r); fade[-r:] = np.linspace(1, 0, r)
music[i0:i1] = music[i0:i1] * (1 - fade) + seg * fade

# logo: la música se corta, sube hacia el golpe y cierra con un acorde largo
k0 = int(T_LOGO * SR)
music[k0:k0 + int(.25 * SR)] *= np.linspace(1, 0, int(.25 * SR))[: len(music[k0:k0 + int(.25 * SR)])]
music[k0 + int(.25 * SR):] = 0
L = T_HIT - T_LOGO
n = int(L * SR); t = np.arange(n) / SR; k = t / L
add(music, T_LOGO, (0.45 * np.sin(2 * np.pi * np.cumsum(110 + 330 * k ** 2) / SR)
                    + band(rng.standard_normal(n), 600, 8000) * 0.5) * k ** 2.2, 0.12)
add(music, T_HIT, KICK, 0.9)
for f in CHORDS[0][1] + [CHORDS[0][1][0] * 2]:
    for d in (-0.003, 0.003):
        add(music, T_HIT, tone(f / 2, DUR - T_HIT, (1.0, 0.3, 0.1), d) * env(int((DUR - T_HIT) * SR), 0.01, 1.6), 0.05)
add(music, T_HIT, tone(CHORDS[0][0], DUR - T_HIT, (1.0, 0.5, 0.2)) * env(int((DUR - T_HIT) * SR), 0.005, 0.9), 0.16)
for j, f in enumerate([659.25, 783.99, 987.77, 1318.5]):  # arpegio brillante tras el golpe
    add(music, T_HIT + .12 + j * BEAT / 2, tone(f, .5, (1.0, .4)) * env(int(.5 * SR), .002, .16), 0.05)
k1 = int((DUR - 1.2) * SR)
music[k1:] *= np.linspace(1, 0, N - k1) ** 2


# ---------------------------------------------------------------- efectos
def whoosh(length=0.42, bright=False):
    n = int(length * SR); t = np.arange(n) / SR; k = t / length
    noise = rng.standard_normal(n)
    lo = band(noise, 150, 1500) * 2.2
    hi = band(noise, 1500, 9000 if bright else 6000)
    return (lo * (1 - k) + hi * k * 0.8) * np.sin(np.pi * k) ** 2


def boom():
    n = int(1.1 * SR); t = np.arange(n) / SR
    f = 36 + 90 * np.exp(-t / 0.06)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.35)
    crack = band(rng.standard_normal(n), 60, 3000) * np.exp(-t / 0.05)
    return body + 0.5 * crack


def popfx(f0=300, f1=900):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(f0 + f1 * np.exp(-t / 0.012)) / SR) * np.exp(-t / 0.028)


def sparkle():
    out = np.zeros(int(0.8 * SR))
    for k in range(7):
        f = rng.uniform(2200, 5200); d = k * 0.06 + rng.uniform(0, 0.02)
        s = tone(f, 0.35, (1.0,)) * env(int(0.35 * SR), 0.001, 0.07)
        i = int(d * SR); out[i:i + len(s)] += s * (1 - k / 9)
    return out


def riser_fx(length=0.8):
    n = int(length * SR); t = np.arange(n) / SR; k = t / length
    sweep = np.sin(2 * np.pi * np.cumsum(220 + 700 * k ** 2) / SR)
    return (0.5 * sweep + band(rng.standard_normal(n), 800, 7000) * 0.6) * k ** 2


def ding():
    out = np.zeros(int(1.6 * SR))
    for f, a in ((1318.5, 1.0), (1975.5, 0.5), (2637.0, 0.3)):
        out += a * tone(f, 1.6, (1.0, 0.15)) * env(int(1.6 * SR), 0.002, 0.45)
    return out


def tick():
    n = int(0.018 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 2500) * np.exp(-t / 0.003)


def slot():
    """'Clac' de ficha que encaja: clic seco + golpecito grave + blip."""
    out = np.zeros(int(0.25 * SR))
    c = tick(); out[:len(c)] += 1.2 * c
    n = int(0.12 * SR); t = np.arange(n) / SR
    out[int(.012 * SR):int(.012 * SR) + n] += 0.9 * np.sin(2 * np.pi * np.cumsum(90 + 140 * np.exp(-t / .02)) / SR) * np.exp(-t / .04)
    b = popfx(700, 1400); out[int(.03 * SR):int(.03 * SR) + len(b)] += 0.6 * b
    return out


def hiss(length=0.55):
    n = int(length * SR); t = np.arange(n) / SR; k = t / length
    return band(rng.standard_normal(n), 2200, 9000) * np.minimum(1, k / .15) * (1 - k) ** 1.5


def thump():
    n = int(0.28 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(55 + 70 * np.exp(-t / .03)) / SR) * np.exp(-t / .08) \
        + 0.25 * band(rng.standard_normal(n), 100, 900) * np.exp(-t / .02)


def puff():
    n = int(0.38 * SR); t = np.arange(n) / SR; k = t / t[-1]
    return band(rng.standard_normal(n), 180, 1600) * np.sin(np.pi * k ** .6) ** 2 * (1 - k)


def zap():
    """Chispa eléctrica: crepitar + zumbido agudo."""
    n = int(0.3 * SR); t = np.arange(n) / SR
    buzz = np.sign(np.sin(2 * np.pi * 1800 * t + 6 * np.sin(2 * np.pi * 60 * t))) * 0.25
    crackle = band(rng.standard_normal(n), 3000) * (rng.random(n) < .02).astype(float) * 6
    crackle = np.convolve(crackle, np.exp(-np.arange(80) / 12), "same")
    return (buzz + crackle) * np.exp(-t / .09)


def typefx():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 1800, 7000) * np.exp(-t / .004) + 0.3 * np.sin(2 * np.pi * 1100 * t) * np.exp(-t / .006)


def click():
    out = np.zeros(int(0.09 * SR))
    for d, a in ((0, 1.0), (0.045, 0.6)):
        n = int(0.012 * SR); t = np.arange(n) / SR
        i = int(d * SR); out[i:i + n] += a * band(rng.standard_normal(n), 1500, 8000) * np.exp(-t / .002)
    return out


def plop():
    n = int(0.16 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(380 + 1100 * (1 - np.exp(-t / .03))) / SR) * np.exp(-t / .045)


def chime():
    out = np.zeros(int(1.4 * SR))
    for j, f in enumerate((1318.5, 1567.98, 1975.53, 2637.0)):
        s = tone(f, 1.0, (1.0, 0.2)) * env(int(1.0 * SR), 0.002, 0.3)
        i = int(j * 0.09 * SR); out[i:i + len(s)] += s * (1 - j * .12)
    return out


FX = {"whoosh": (lambda: whoosh(), 0.10), "swipe": (lambda: whoosh(0.32, True), 0.10), "boom": (boom, 0.32),
      "pop": (popfx, 0.12), "sparkle": (sparkle, 0.05), "riser": (riser_fx, 0.07), "ding": (ding, 0.06),
      "tick": (tick, 0.10), "slot": (slot, 0.12), "hiss": (hiss, 0.05), "thump": (thump, 0.22),
      "puff": (puff, 0.10), "zap": (zap, 0.10), "type": (typefx, 0.07), "click": (click, 0.12),
      "plop": (plop, 0.12), "chime": (chime, 0.06)}
OFFSET = {"riser": 0.0, "whoosh": -0.05}
missing = sorted({c["kind"] for c in C["cues"]} - FX.keys())
assert not missing, f"efectos sin sintetizar: {missing}"
for c in C["cues"]:
    make, g = FX[c["kind"]]
    add(sfx, c["t"] + OFFSET.get(c["kind"], 0), make(), g * c["gain"])


def save(buf, name, peak):
    buf = buf / (np.abs(buf).max() + 1e-9) * peak
    stereo = np.repeat(buf.astype(np.float32)[:, None], 2, axis=1)
    out = P / "data" / name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(out)],
                   input=stereo.tobytes(), check=True)
    print(out, f"{len(buf) / SR:.2f}s")


save(music, "music.wav", 0.8)
save(sfx, "sfx.wav", 0.7)
print(f"{len(C['cues'])} efectos · {BPM:.1f} BPM · drops en {T_EXP:.2f}s y {T_GAS:.2f}s · golpe del logo {T_HIT:.2f}s")
