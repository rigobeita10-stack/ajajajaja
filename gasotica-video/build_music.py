"""v2 · Música y efectos sintetizados en código (sin derechos de autor) -> data/music.wav, data/sfx.wav

Lee build/cues.json (lo escribe build_scenes.py) para que cada efecto caiga en su animación.
Estructura: gancho con ritmo -> años 70 "de disco viejo" (filtrado y con chasquidos) ->
subida en 2001 -> "drop" justo en "la transformó" -> ritmo completo, respiro en la noticia
de la pandemia -> golpe final en "Gasotica" y cierre suave.
"""
import json, subprocess
from pathlib import Path
import numpy as np

P = Path(__file__).parent
C = json.loads((P / "build" / "cues.json").read_text())
SR = 48000
DUR = C["duration"]
N = int(DUR * SR)
SC = C["scenes"]
SEC = C["sections"]
rng = np.random.default_rng(11)

BPM = 116
BEAT = 60 / BPM
BAR = 4 * BEAT
DROP = SEC["drop"]
T_VIN0, T_VIN1 = SEC["vintage"]
T_HALF0, T_HALF1 = SC[7][0], SC[8][0]      # noticia de la pandemia: más calma
T_FINAL = SEC["final_hit"]
T_END = SEC["end"]
ORIGIN = DROP - np.ceil(DROP / BAR) * BAR   # rejilla alineada para que el drop caiga en un compás

# D - A - Bm - G
CHORDS = [(73.42, [293.66, 369.99, 440.00]),
          (55.00 * 2, [277.18, 329.63, 440.00]),
          (61.74 * 2, [293.66, 369.99, 493.88]),
          (49.00 * 2, [293.66, 392.00, 493.88])]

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
    f = 48 + 110 * np.exp(-t / 0.025)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.14) + 0.3 * np.exp(-t / 0.004) * rng.standard_normal(n)


def clap():
    n = int(0.22 * SR); t = np.arange(n) / SR
    e = sum(np.exp(-np.maximum(t - d, 0) / 0.012) * (t >= d) for d in (0, 0.011, 0.022)) + 0.6 * np.exp(-t / 0.07)
    return band(rng.standard_normal(n), 900, 6000) * e


def hat(open_=False):
    n = int((0.16 if open_ else 0.04) * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 7000) * np.exp(-t / (0.05 if open_ else 0.01))


KICK, CLAP, HATC, HATO = kick(), clap(), hat(), hat(True)


def section(t):
    """Ganancia de cada capa según el momento de la historia."""
    if t < T_VIN0:      # gancho
        return dict(pad=.5, pluck=.8, bass=.8, kick=.9, clap=.0, hat=.6, ohat=0, sixteen=0, pump=.5)
    if t < T_VIN1:      # años 70
        return dict(pad=.9, pluck=.7, bass=.0, kick=.0, clap=.0, hat=.0, ohat=0, sixteen=0, pump=0)
    if t < DROP:        # 2001, subida
        return dict(pad=.8, pluck=.8, bass=.7, kick=1., clap=.0, hat=.7, ohat=0, sixteen=0, pump=.6)
    if T_HALF0 <= t < T_HALF1:
        return dict(pad=1., pluck=.7, bass=.6, kick=.6, clap=.0, hat=.0, ohat=0, sixteen=0, pump=.3)
    if t >= T_FINAL:
        return dict(pad=1., pluck=.0, bass=.0, kick=.0, clap=.0, hat=.0, ohat=0, sixteen=0, pump=0)
    return dict(pad=.7, pluck=.9, bass=1., kick=1., clap=.8, hat=.8, ohat=.6, sixteen=1, pump=1.)


pump_env = np.ones(N)
bar = 0
while ORIGIN + bar * BAR < DUR:
    t0 = ORIGIN + bar * BAR
    bass_f, notes = CHORDS[bar % 4]
    for b in range(4):
        tb = t0 + b * BEAT
        if tb + BEAT < 0:
            continue
        g = section(max(tb, 0))
        # pad (por tiempo, para poder cambiar de sección a mitad de compás)
        for f in notes:
            for d in (-0.004, 0.004):
                s = tone(f / 2, BEAT + 0.25, (1.0, 0.3, 0.1), d) * env(int((BEAT + 0.25) * SR), 0.08, 1.2)
                add(music, tb, s, 0.035 * g["pad"])
        # bajo en corcheas a contratiempo (empuje "pop")
        if g["bass"]:
            for h in (0, 0.5):
                s = tone(bass_f, BEAT * 0.45, (1.0, 0.6, 0.3, 0.15)) * env(int(BEAT * 0.45 * SR), 0.005, 0.12)
                add(music, tb + h * BEAT, s, 0.13 * g["bass"] * (0.7 if h == 0 else 1.0))
        # arpegio
        arp = [notes[0] * 2, notes[1] * 2, notes[2] * 2, notes[1] * 2]
        steps = 4 if g["sixteen"] else 2
        for e in range(steps):
            f = arp[(b * steps + e) % 4]
            s = tone(f, 0.3, (1.0, 0.5, 0.25, 0.1)) * env(int(0.3 * SR), 0.002, 0.09)
            add(music, tb + e * BEAT / steps, s, 0.05 * g["pluck"])
        # batería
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
        # "sidechain": la música respira con el bombo
        if g["pump"] and tb >= 0:
            n = int(BEAT * SR); i = int(tb * SR)
            pe = 1 - g["pump"] * 0.55 * np.exp(-np.arange(n) / SR / 0.09)
            j = min(N, i + n)
            pump_env[i:j] = np.minimum(pump_env[i:j], pe[:j - i])
    bar += 1

# subida antes del drop: redoble de clap que acelera + ruido que sube
n_roll = 16
for k in range(n_roll):
    tk = DROP - BAR + k * BAR / n_roll
    add(music, tk, CLAP, 0.04 + 0.12 * k / n_roll)
n = int(BAR * SR); t = np.arange(n) / SR
riser = band(rng.standard_normal(n), 400) * (t / t[-1]) ** 2.5
add(music, DROP - BAR, riser, 0.07)
music *= pump_env

# años 70: filtro de radio vieja + chasquidos de disco
i0, i1 = int(T_VIN0 * SR), int(T_VIN1 * SR)
seg = band(music[i0:i1], 250, 2600) * 1.6
fade = np.ones(i1 - i0); r = int(0.15 * SR)
fade[:r] = np.linspace(0, 1, r); fade[-r:] = np.linspace(1, 0, r)
music[i0:i1] = music[i0:i1] * (1 - fade) + seg * fade
for _ in range(int((T_VIN1 - T_VIN0) * 14)):
    nn = int(0.004 * SR)
    add(music, rng.uniform(T_VIN0, T_VIN1), rng.standard_normal(nn) * np.hanning(nn), 0.06 * rng.uniform(.3, 1))

# cierre: acorde final largo y fundido
for f in CHORDS[0][1]:
    add(music, T_FINAL, tone(f / 2, 3.5, (1.0, 0.3, 0.1)) * env(int(3.5 * SR), 0.01, 1.6), 0.06)
k0 = int((T_END + 0.3) * SR)
if k0 < N:
    music[k0:] *= np.linspace(1, 0, N - k0) ** 2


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


def popfx():
    n = int(0.09 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * np.cumsum(300 + 900 * np.exp(-t / 0.012)) / SR) * np.exp(-t / 0.028)


def shutter():
    out = np.zeros(int(0.16 * SR))
    for d, a in ((0.0, 1.0), (0.075, 0.7)):
        n = int(0.025 * SR); t = np.arange(n) / SR
        c = band(rng.standard_normal(n), 2000, 10000) * np.exp(-t / 0.004)
        i = int(d * SR); out[i:i + n] += a * c
    return out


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
        s = tone(f, 1.6, (1.0, 0.15)) * env(int(1.6 * SR), 0.002, 0.45)
        out[:len(s)] += a * s
    return out


def tick():
    n = int(0.018 * SR); t = np.arange(n) / SR
    return band(rng.standard_normal(n), 2500) * np.exp(-t / 0.003)


FX = {"whoosh": (lambda: whoosh(), 0.10), "swipe": (lambda: whoosh(0.32, True), 0.10), "boom": (boom, 0.32),
      "pop": (popfx, 0.12), "shutter": (shutter, 0.22), "sparkle": (sparkle, 0.05), "riser": (riser_fx, 0.07),
      "ding": (ding, 0.06), "tick": (tick, 0.10)}
OFFSET = {"riser": 0.0, "whoosh": -0.05}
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
print(f"{len(C['cues'])} efectos · drop en {DROP:.2f}s · {BPM} BPM")
