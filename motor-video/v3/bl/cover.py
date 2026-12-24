"""Imagen base de la portada: motor en explosión con el mecánico y la clienta. python cover.py SALIDA.jpg [t] [res] [spp]"""
import os, sys
out, t, res, spp = sys.argv[1], *(float(x) for x in (sys.argv[2:] + ["36.67", "1080", "48"][len(sys.argv) - 2:]))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as T
k = T.shot_i(t); cam = ((-.1, -25.5, 6.2), (.1, 0, 7.6), 42)
T.SHOTS[k] = (T.SHOTS[k][0], "hall", cam, cam, "lin", dict(mec=(-2.75, -5.2, 0, .25, .98), cli=(2.8, -5.4, 0, -.25, .98), lift=.6)); T.SHAKES.clear()
d = out + ".d"; sys.argv = ["render.py", "--out", d, "--times", str(t), "--res", str(int(res)), "--spp", str(int(spp))]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render.py")).read())
os.replace(f"{d}/t{t:06.2f}.jpg", out); os.rmdir(d)
