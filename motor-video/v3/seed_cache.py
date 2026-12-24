"""Copia a la caché de v3 las líneas de voz que no cambiaron respecto a la v2 (evita regrabarlas)."""
import hashlib, json
from pathlib import Path
import numpy as np, soundfile as sf
P = Path(__file__).parent
S = json.loads((P / "script.json").read_text()); S["tts"]["level"] = .11
(P / "script.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
old = json.loads((P.parent / "data" / "timing.json").read_text())["lines"]; by = {l["text"]: l for l in old}
x, sr = sf.read(str(P.parent / "data" / "narration.wav"))
for i, l in enumerate(S["lines"]):
    o = by.get(l["text"])
    if not o: print("nueva", i, l["text"]); continue
    text = l["text"]
    for k, v in S.get("say", {}).items(): text = text.replace(k, v)
    ex = l.get("exaggeration", S["tts"]["exaggeration"][l["who"]])
    key = hashlib.sha1(json.dumps([text, l["who"], ex, S["tts"], S.get("say")], sort_keys=True).encode()).hexdigest()[:16]
    c = P / "build" / "tts_cache" / f"{i:02d}-{key}"
    np.save(c.with_suffix(".npy"), x[round(o["start"] * sr):round(o["end"] * sr)])
    c.with_suffix(".json").write_text(json.dumps([[w["s"] - o["start"], w["e"] - o["start"]] for w in o["words"]]))
