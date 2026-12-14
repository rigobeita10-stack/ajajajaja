"""Diálogo a dos voces con edge-tts (tiempos por palabra) -> data/narration.wav + data/timing.json"""
import asyncio, json, os, ssl, subprocess
from pathlib import Path
import edge_tts.communicate as communicate

CA = "/root/.ccr/ca-bundle.crt"
if os.path.exists(CA):
    communicate.SSL_CTX = ssl.create_default_context(cafile=CA)

P = Path(__file__).parent
S = json.loads((P / "script.json").read_text())
B = P / "build"; B.mkdir(exist_ok=True)
(P / "data").mkdir(exist_ok=True)
SAY = {"D-Max": "Di Max", "Diay": "Diai", "diésel": "dísel"}  # cómo debe pronunciarlo la voz


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True, check=True).stdout)


def sil(d, n):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                    "-t", f"{d:.3f}", str(B / n)], check=True)
    return B / n


async def tts(i, line):
    text = line["text"]
    for k, v in SAY.items():
        text = text.replace(k, v)
    c = communicate.Communicate(text, S["voices"][line["who"]], rate=S["rate"], boundary="WordBoundary")
    audio, words = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "s": ch["offset"] / 1e7, "e": (ch["offset"] + ch["duration"]) / 1e7})
    mp3 = B / f"line{i:02d}.mp3"; mp3.write_bytes(audio)
    wav = B / f"line{i:02d}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", "48000", str(wav)], check=True)
    return wav, words


async def main():
    t = S["lead"]; parts = [sil(S["lead"], "sil_lead.wav")]; lines = []
    n = len(S["lines"])
    for i, line in enumerate(S["lines"]):
        wav, words = await tts(i, line)
        d = dur(wav)
        lines.append({"i": i, "who": line["who"], "text": line["text"], "start": round(t, 3), "end": round(t + d, 3),
                      "words": [{"w": w["w"], "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in words]})
        parts.append(wav); t += d
        g = S["outro"] if i == n - 1 else line.get("pause", S["gap"])
        parts.append(sil(g, f"sil{i:02d}.wav")); t += g
    lst = B / "concat.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    out = P / "data" / "narration.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    total = dur(out)
    (P / "data" / "timing.json").write_text(json.dumps({"duration": round(total, 3), "lines": lines}, ensure_ascii=False, indent=1))
    for l in lines:
        print(f"{l['i']:2d} {l['who']} [{l['start']:6.2f}-{l['end']:6.2f}] {len(l['words']):2d}w  {l['text']}")
    print(f"total {total:.2f}s")

asyncio.run(main())
