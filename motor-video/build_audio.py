"""Diálogo a dos voces naturales -> data/narration.wav + data/timing.json

1. Voces de referencia con acento costarricense (edge-tts es-CR-JuanNeural / es-CR-MariaNeural, solo como
   "muestra de timbre", data/ref/*.wav).
2. Cada línea se genera con Chatterbox Multilingual (modelo abierto, licencia MIT) clonando ese timbre,
   con más o menos emoción por línea ("exaggeration").
3. Whisper revisa que se dijo el texto completo (si no, se repite con otra semilla) y da el tiempo de
   cada palabra para sincronizar animaciones y subtítulos.

Se ejecuta con el entorno /root/tts-venv (torch + chatterbox-tts + faster-whisper + edge-tts).
"""
import asyncio, difflib, hashlib, json, os, re, ssl, subprocess, unicodedata
from pathlib import Path
import numpy as np

P = Path(os.environ.get("MV_ROOT", Path(__file__).parent))   # v3/ reutiliza este script con su propia carpeta
S = json.loads((P / "script.json").read_text())
B = P / "build"; B.mkdir(exist_ok=True)
REF = P / "data" / "ref"; REF.mkdir(parents=True, exist_ok=True)
SAY = S.get("say", {})
SR = 48000
TT = S["tts"]

REF_TEXT = {
    "mec": "Mirá, aquí en el taller lo vemos todos los días. Un motor bien cuidado dura muchísimos años, y la verdad es que no es tan complicado entenderlo.",
    "cli": "Ay, yo siempre he tenido curiosidad de saber qué pasa debajo del capó. Mi carro hace ruidos raros y nunca entiendo nada, ¿me explicás?",
}


def make_refs():
    import edge_tts.communicate as communicate
    ca = "/root/.ccr/ca-bundle.crt"
    if os.path.exists(ca):
        communicate.SSL_CTX = ssl.create_default_context(cafile=ca)

    async def go():
        for who, voice in TT["ref"].items():
            out = REF / f"{who}.wav"
            if out.exists():
                continue
            mp3 = REF / f"{who}.mp3"
            await communicate.Communicate(REF_TEXT[who], voice, rate="+0%").save(str(mp3))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "24000", "-ac", "1", str(out)], check=True)
            mp3.unlink()
    asyncio.run(go())


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn"))


_U = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece",
      "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós",
      "veintitrés", "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
_D = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}
_C = {1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos", 6: "seiscientos",
      7: "setecientos", 8: "ochocientos", 9: "novecientos"}


def num_es(n):
    """Número -> palabras en español (Whisper escribe "30%" o "2027" donde el guion dice las palabras)."""
    if n < 30:
        return _U[n]
    if n < 100:
        return _D[n // 10] + ("" if n % 10 == 0 else " y " + _U[n % 10])
    if n == 100:
        return "cien"
    if n < 1000:
        return _C[n // 100] + ("" if n % 100 == 0 else " " + num_es(n % 100))
    if n < 1000000:
        k = n // 1000
        return ("mil" if k == 1 else num_es(k) + " mil") + ("" if n % 1000 == 0 else " " + num_es(n % 1000))
    return str(n)


def expand_heard(heard):
    """Separa los números que oyó Whisper en sus palabras, repartiendo el tiempo de la palabra."""
    out = []
    for w, s, e in heard:
        m = re.fullmatch(r"[^\d]*(\d+)(%?)[^\d]*", w.replace(".", "").replace(",", ""))
        if not m:
            out.append((w, s, e)); continue
        ws = num_es(int(m.group(1))).split() + (["por", "ciento"] if m.group(2) else [])
        d = (e - s) / len(ws)
        out += [(x, s + k * d, s + (k + 1) * d) for k, x in enumerate(ws)]
    return out


def say(text):
    for k, v in SAY.items():
        text = text.replace(k, v)
    return text


def trim(x, sr, thr_db=-42, pad=0.06):
    """Quita silencios al inicio y al final."""
    n = int(0.02 * sr)
    frames = np.array([np.sqrt(np.mean(x[i:i + n] ** 2) + 1e-12) for i in range(0, max(len(x) - n, 1), n)])
    db = 20 * np.log10(frames + 1e-9)
    on = np.nonzero(db > db.max() + thr_db)[0]
    if not len(on):
        return x
    a = max(0, on[0] * n - int(pad * sr)); b = min(len(x), (on[-1] + 1) * n + int(pad * sr))
    return x[a:b]


def tighten(x, T, sr, gap, tempo):
    """Recorta los silencios internos a `gap` segundos y acelera un poco sin cambiar el tono."""
    n = int(.01 * sr); m = len(x) // n
    db = 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-9); q = db < db.max() - 36
    keep, i = [], 0
    while i < m:
        j = i
        while j < m and q[j] == q[i]:
            j += 1
        if q[i] and (j - i) * .01 > gap and i > 0 and j < m:
            h = int(gap * 50); keep += [(i, i + h), (j - h, j)]
        else:
            keep.append((i, j))
        i = j
    out, mp, f = [], [], int(.004 * sr)
    for a, b in keep:
        s = x[a * n:b * n].copy(); w = np.minimum(1, np.minimum(np.arange(len(s)), np.arange(len(s))[::-1]) / f) if q[a] else 1
        mp.append((a * .01, sum(map(len, out)) / sr)); out.append(s * w)
    y = np.concatenate(out); ends = [b * .01 for _, b in keep]

    def tm(t):
        for (a, o), e in zip(mp, ends):
            if t <= e:
                return o + max(0, t - a)
        return len(y) / sr
    if tempo != 1:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f64le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"rubberband=tempo={tempo}:pitchq=quality", "-f", "f64le", "-"], input=y.tobytes(), capture_output=True)
        if r.returncode:
            r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f64le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af", f"atempo={tempo}", "-f", "f64le", "-"], input=y.tobytes(), capture_output=True, check=True)
        y = np.frombuffer(r.stdout, np.float64).copy()
    return y, [(tm(a) / tempo, tm(b) / tempo) for a, b in T]


def main():
    import torch, torchaudio
    import soundfile as sf
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    torch.set_num_threads(os.cpu_count() or 4)
    make_refs()
    lazy = {}   # los modelos solo se cargan si hay líneas nuevas

    def load():
        if not lazy:
            lazy.update(tts=ChatterboxMultilingualTTS.from_pretrained(device="cpu"), asr=WhisperModel("small", device="cpu", compute_type="int8"))
        return lazy

    def gen(text, who, ex, seed):
        tts = load()["tts"]
        torch.manual_seed(seed); np.random.seed(seed)
        wav = tts.generate(text, language_id="es", audio_prompt_path=str(REF / f"{who}.wav"),
                           exaggeration=ex, cfg_weight=TT["cfg_weight"], temperature=0.75)
        x = torchaudio.functional.resample(wav, tts.sr, SR)[0].numpy().astype(np.float64)
        x = trim(x, SR)
        if TT.get("tempo", 1.0) != 1.0:
            tmp_in, tmp_out = B / "tmp_in.wav", B / "tmp_out.wav"
            sf.write(str(tmp_in), x.astype(np.float32), SR)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_in), "-af", f"atempo={TT['tempo']}", str(tmp_out)], check=True)
            x = sf.read(str(tmp_out))[0].astype(np.float64)
        return x

    def words_of(x):
        asr = load()["asr"]
        f = B / "tmp_asr.wav"
        sf.write(str(f), x.astype(np.float32), SR)
        segs, _ = asr.transcribe(str(f), language="es", word_timestamps=True, beam_size=5)
        return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]

    def align(tokens, heard, total):
        """Tiempos para cada token esperado a partir de las palabras que oyó Whisper."""
        a = [norm(t) for t in tokens]; b = [norm(h[0]) for h in heard]
        sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
        T = [None] * len(tokens)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                T[blk.a + k] = (heard[blk.b + k][1], heard[blk.b + k][2])
        # huecos: repartir por número de letras entre los vecinos conocidos
        k = 0
        while k < len(T):
            if T[k] is not None:
                k += 1; continue
            j = k
            while j < len(T) and T[j] is None:
                j += 1
            s0 = T[k - 1][1] if k > 0 else 0.05
            s1 = T[j][0] if j < len(T) else total - 0.05
            w = [max(len(a[q]), 1) for q in range(k, j)]
            acc = s0
            for q, ww in zip(range(k, j), w):
                d = (s1 - s0) * ww / sum(w)
                T[q] = (acc, acc + d); acc += d
            k = j
        return T, sm.ratio()

    lines, parts = [], []
    t = S["lead"]
    parts.append(np.zeros(int(S["lead"] * SR)))
    n = len(S["lines"])
    for i, line in enumerate(S["lines"]):
        text = say(line["text"])
        tokens = [w for w in text.split() if norm(w)]
        ex = line.get("exaggeration", TT["exaggeration"][line["who"]])
        key = hashlib.sha1(json.dumps([text, line["who"], ex, TT, S.get("say")], sort_keys=True).encode()).hexdigest()[:16]
        cache = B / "tts_cache" / f"{i:02d}-{key}"
        if cache.with_suffix(".npy").exists():
            x = np.load(cache.with_suffix(".npy")); T = json.loads(cache.with_suffix(".json").read_text())
            print(f"  línea {i:2d}: caché", flush=True)
            best = (1, x, T)
        else:
            best = None
        for attempt in range(0 if best else 4):
            x = gen(text, line["who"], ex, seed=1000 * i + attempt)
            heard = expand_heard(words_of(x))
            T, ratio = align(tokens, heard, len(x) / SR)
            dur_ok = len(x) / SR < 1.0 + 0.6 * len(tokens)
            score = ratio if dur_ok else ratio - 1
            print(f"  línea {i:2d} intento {attempt}: {ratio:.2f} · {len(x) / SR:.2f}s · oyó: {' '.join(h[0] for h in heard)}", flush=True)
            if best is None or score > best[0]:
                best = (score, x, T)
            if ratio >= 0.93 and dur_ok:
                break
        _, x, T = best
        cache.parent.mkdir(exist_ok=True)
        np.save(cache.with_suffix(".npy"), x); cache.with_suffix(".json").write_text(json.dumps([list(t) for t in T]))
        if S.get("tight"):
            x, T = tighten(x, T, SR, *S["tight"])
        if TT.get("level"):   # mismo volumen de voz en todas las líneas
            f = x[:len(x) // 960 * 960].reshape(-1, 960); r = np.sqrt((f ** 2).mean(1)); x = x * TT["level"] / np.sqrt((r[r > r.max() * .15] ** 2).mean())
        d = len(x) / SR
        lines.append({"i": i, "who": line["who"], "text": line["text"], "start": round(t, 3), "end": round(t + d, 3),
                      "words": [{"w": w, "s": round(t + s, 3), "e": round(t + e, 3)} for w, (s, e) in zip(tokens, T)]})
        parts.append(x); t += d
        g = S["outro"] if i == n - 1 else line.get("pause", S["gap"])
        parts.append(np.zeros(int(g * SR))); t += g

    y = np.concatenate(parts)
    y = y / (np.abs(y).max() + 1e-9) * 0.9
    out = P / "data" / "narration.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", str(out)],
                   input=y.astype(np.float64).tobytes(), check=True)
    total = len(y) / SR
    (P / "data" / "timing.json").write_text(json.dumps({"duration": round(total, 3), "lines": lines}, ensure_ascii=False, indent=1))
    for l in lines:
        print(f"{l['i']:2d} {l['who']} [{l['start']:6.2f}-{l['end']:6.2f}] {len(l['words']):2d}w  {l['text']}")
    print(f"total {total:.2f}s")


if __name__ == "__main__":
    main()
