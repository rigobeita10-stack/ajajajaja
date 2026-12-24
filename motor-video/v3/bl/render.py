"""Render por cuadros (se puede retomar): python render.py --out DIR [--frames a,b,c | --part i/n] [--res 720] [--spp 8] [--threads 4]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *
ap = argparse.ArgumentParser(); ap.add_argument("--out"); ap.add_argument("--times"); ap.add_argument("--scene"); ap.add_argument("--part", default="0/1"); ap.add_argument("--res", type=int, default=720); ap.add_argument("--spp", type=int, default=4); ap.add_argument("--step", type=int, default=1); ap.add_argument("--threads", type=int, default=0)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); N = round(T.DUR * T.FPS)
if a.times: J = [(float(x), f"{a.out}/t{float(x):06.2f}.jpg") for x in a.times.split(",")]
else:
    i, n = map(int, a.part.split("/")); J = [(f / T.FPS + 1e-4, f"{a.out}/{f:05d}.jpg") for f in range(0, N, a.step)]; J = J[len(J) * i // n: len(J) * (i + 1) // n]
J = [(t, p) for t, p in J if not os.path.exists(p)]
order = []
for t, p in J:
    sc = T.SHOTS[T.shot_i(t)][1]
    if a.scene and sc != a.scene: continue
    if not order or order[-1][0] != sc: order.append((sc, []))
    order[-1][1].append((t, p))
order.sort(key=lambda x: ["garage", "hall", "station", "logo"].index(x[0]))
st = None
for sc, js in order:
    if st is None or st.scn != sc:
        import lib; lib._M.clear(); sets._MG.clear(); __import__("chars").HANDS.clear(); engine._gas_nodes.clear(); t0 = time.time(); st = Stage(sc); print("escenario", sc, round(time.time() - t0, 1), flush=True)
        r = st.sc.render; r.engine = "CYCLES"; c = st.sc.cycles; c.samples = a.spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoising_quality = "FAST"; c.denoising_prefilter = "FAST"
        c.max_bounces = 3; c.diffuse_bounces = 1; c.use_light_tree = False; c.sampling_pattern = "BLUE_NOISE"; c.glossy_bounces = 2; c.transmission_bounces = 2; c.transparent_max_bounces = 8; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 12; c.caustics_reflective = c.caustics_refractive = False; c.seed = 1
        r.resolution_x = a.res; r.resolution_y = a.res * 16 // 9; r.use_persistent_data = True; r.image_settings.file_format = "JPEG"; r.image_settings.quality = 97
        if a.threads: r.threads_mode = "FIXED"; r.threads = a.threads
        st.sc.view_settings.view_transform = "Khronos PBR Neutral"
    for t, p in js:
        t0 = time.time(); st.pose(t); t1 = time.time(); st.sc.render.filepath = p + ".tmp.jpg"; bpy.ops.render.render(write_still=True); os.replace(p + ".tmp.jpg", p); print(f"{t:.2f} {t1 - t0:.2f} {time.time() - t1:.2f}", flush=True)
