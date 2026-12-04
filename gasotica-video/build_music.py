"""Música y efectos sintetizados en código (sin derechos de autor) -> data/music.wav, data/sfx.wav

La música sigue la historia: suave y "de época" en los años 70, crece con la compra de 2001
y suena completa desde la expansión. Los "whoosh" marcan cada cambio de escena.
"""
import json, subprocess
from pathlib import Path
import numpy as np

P = Path(__file__).parent
T = json.loads((P / "data" / "timing.json").read_text())
SR = 48000
DUR = T["duration"]
N = int(DUR * SR)
L = T["lines"]
rng = np.random.default_rng(7)

BPM = 100
BEAT = 60 / BPM
BAR = 4 * BEAT
# G - D - Em - C   (bajo, notas del acorde)
CHORDS = [(98.00, [196.00, 246.94, 293.66]),
          (73.42, [220.00, 293.66, 369.99]),
          (82.41, [196.00, 246.94, 329.63]),
          (65.41, [196.00, 261.63, 329.63])]

t_build = L[2]["start"]          # "En el dos mil uno..."
t_full = L[3]["start"]           # "Triplicaron el espacio..."
t_end = L[-1]["end"]

music = np.zeros(N)
sfx = np.zeros(N)


def add(buf, start, sig, gain=1.0):
    i = int(start * SR)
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


def env_ad(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def section_gain(t):
    """0..1 por capa según el momento de la historia."""
    if t < t_build:
        return dict(pad=0.8, pluck=0.55, bass=0.0, kick=0.0, snare=0.0, hat=0.0, crackle=1.0)
    if t < t_full:
        return dict(pad=0.9, pluck=0.7, bass=0.7, kick=0.8, snare=0.0, hat=0.0, crackle=0.3)
    return dict(pad=0.85, pluck=0.8, bass=0.85, kick=1.0, snare=0.7, hat=0.8, crackle=0.0)


# --- capas por compás ---
bar = 0
while bar * BAR < DUR:
    t0 = bar * BAR
    bass_f, notes = CHORDS[bar % 4]
    g = section_gain(t0)
    # pad: notas largas, ataque suave, leve coro
    for f in notes:
        for d in (-0.003, 0.003):
            s = tone(f, BAR + 0.3, (1.0, 0.25), d) * env_ad(int((BAR + 0.3) * SR), 0.5, 3.0)
            add(music, t0, s, 0.045 * g["pad"])
    # bajo: negras
    for b in range(4):
        if g["bass"]:
            s = tone(bass_f, BEAT * 0.9, (1.0, 0.5, 0.2)) * env_ad(int(BEAT * 0.9 * SR), 0.01, 0.35)
            add(music, t0 + b * BEAT, s, 0.16 * g["bass"])
    # arpegio "pluck" en corcheas
    arp = [notes[0] * 2, notes[1] * 2, notes[2] * 2, notes[1] * 2]
    for e in range(8):
        f = arp[e % 4]
        s = tone(f, 0.5, (1.0, 0.45, 0.2, 0.08)) * env_ad(int(0.5 * SR), 0.003, 0.16)
        add(music, t0 + e * BEAT / 2, s, 0.07 * g["pluck"])
    # batería
    for b in range(4):
        tb = t0 + b * BEAT
        if g["kick"] and b in (0, 2):
            n = int(0.35 * SR); t = np.arange(n) / SR
            f = 45 + 75 * np.exp(-t / 0.03)
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.12)
            add(music, tb, s, 0.5 * g["kick"])
        if g["snare"] and b in (1, 3):
            n = int(0.25 * SR)
            s = np.diff(rng.standard_normal(n + 1)) * np.exp(-np.arange(n) / SR / 0.06)
            add(music, tb, s, 0.06 * g["snare"])
        if g["hat"]:
            for h in (0.5,):
                n = int(0.06 * SR)
                s = np.diff(np.diff(rng.standard_normal(n + 2))) * np.exp(-np.arange(n) / SR / 0.012)
                add(music, tb + h * BEAT, s, 0.025 * g["hat"])
    bar += 1

# chasquidos de disco viejo en la parte de los años 70
for _ in range(int(t_build * 9)):
    tc = rng.uniform(0, t_build)
    n = int(0.004 * SR)
    add(music, tc, rng.standard_normal(n) * np.hanning(n), 0.05 * rng.uniform(0.3, 1.0))

# subida (riser) antes de la parte completa
n = int(1.4 * SR); t = np.arange(n) / SR
riser = rng.standard_normal(n)
riser = np.convolve(riser, np.ones(6) / 6, mode="same") * (t / t[-1]) ** 2
add(music, t_full - 1.4, riser, 0.05)

# final: fundido de la música
fade_start = t_end + 0.2
i0 = int(fade_start * SR)
if i0 < N:
    music[i0:] *= np.linspace(1, 0, N - i0) ** 2


# --- efectos ---
def whoosh(length=0.45):
    n = int(length * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # barrido: mezcla de ruido suavizado (grave) a ruido crudo (agudo)
    k = np.clip(t / length, 0, 1)
    smooth = np.convolve(noise, np.ones(24) / 24, mode="same") * 3
    s = smooth * (1 - k) + noise * k * 0.35
    return s * np.sin(np.pi * k) ** 2


for ln in L[1:]:
    add(sfx, ln["start"] - 0.25, whoosh(), 0.10)

# campanita final en "Gasotica" de la última línea
last = L[-1]
w = next((w for w in last["words"] if "Gasotica" in w["w"]), last["words"][-1])
for f, d, a in ((1318.5, 1.6, 1.0), (1975.5, 1.2, 0.5), (2637.0, 0.9, 0.3)):
    s = tone(f, d, (1.0, 0.2)) * env_ad(int(d * SR), 0.002, 0.45)
    add(sfx, w["s"], s, 0.05 * a)
# "pops" suaves cuando aparecen los íconos de servicios
for ww in L[4]["words"]:
    if any(k in ww["w"].lower() for k in ("taller", "llantas", "aceite", "repuestos", "soda")):
        n = int(0.09 * SR); t = np.arange(n) / SR
        s = np.sin(2 * np.pi * (500 + 900 * np.exp(-t / 0.015)) * t) * np.exp(-t / 0.03)
        add(sfx, ww["s"], s, 0.12)


def save(buf, name, peak):
    buf = buf / (np.abs(buf).max() + 1e-9) * peak
    stereo = np.repeat(buf.astype(np.float32)[:, None], 2, axis=1)
    out = P / "data" / name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", str(out)],
                   input=stereo.tobytes(), check=True)
    print(out, f"{len(buf) / SR:.2f}s")


save(music, "music.wav", 0.8)
save(sfx, "sfx.wav", 0.6)
