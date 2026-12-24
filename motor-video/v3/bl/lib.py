"""Caja de herramientas de modelado para Blender (bpy): esculpido con SDF, tubos y cintas animables, contorno de tinta."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector
from skimage.measure import marching_cubes

V = lambda *a: np.array(a, float)


# ------------------------------------------------------------------ materiales
_M = {}


def hexc(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def mat(name, col="#ffffff", rough=.5, metal=0., emit=0., coat=0., alpha=1., trans=0., ecol=None, bump=0., bscale=40., ior=1.45, noise=0., nscale=4.):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = hexc(col) if isinstance(col, str) else col
    I = b.inputs
    I["Base Color"].default_value = (*c, 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal
    I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .06; I["Alpha"].default_value = alpha
    I["Transmission Weight"].default_value = trans; I["IOR"].default_value = ior
    if emit:
        I["Emission Color"].default_value = (*(hexc(ecol) if ecol else c), 1); I["Emission Strength"].default_value = emit
    if bump or noise:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Detail"].default_value = 4
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if bump:
            n.inputs["Scale"].default_value = bscale
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .02
            nt.links.new(n.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], I["Normal"])
        if noise:
            n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = nscale; n2.inputs["Detail"].default_value = 5
            nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1
            cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = .3; cr.inputs["From Max"].default_value = .7
            cr.inputs["To Min"].default_value = 1 - noise; cr.inputs["To Max"].default_value = 1.
            nt.links.new(n2.outputs["Fac"], cr.inputs["Value"])
            mx.inputs["A"].default_value = (*c, 1); nt.links.new(cr.outputs["Result"], mx.inputs["B"]); nt.links.new(mx.outputs["Result"], I["Base Color"])
    _M[name] = m
    return m


def img_mat(name, path, rough=.5, emit=0., alpha=True):
    if name in _M:
        return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(path)); t.extension = "CLIP"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    _M[name] = m
    return m


def ink():
    """Tinta negra solo visible por la cara trasera: casco invertido para el contorno."""
    if "ink" in _M:
        return _M["ink"]
    m = bpy.data.materials.new("ink"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (.006, .006, .012, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.outputs["Backfacing"], mx.inputs[0]); nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], o.inputs[0]); _M["ink"] = m
    return m


# ------------------------------------------------------------------ objetos
COL = [None]


def collection(name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COL[0] = c
    return c


def obj(name, data, parent=None, loc=None, rot=None):
    o = bpy.data.objects.new(name, data); (COL[0] or bpy.context.scene.collection).objects.link(o)
    if parent is not None:
        o.parent = parent
    if loc is not None:
        o.location = tuple(loc)
    if rot is not None:
        o.rotation_euler = tuple(rot)
    return o


def empty(name, parent=None, loc=None, rot=None):
    return obj(name, None, parent, loc, rot)


def mesh(name, v, f, m=None, smooth=True, normals=None):
    me = bpy.data.meshes.new(name)
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(f), smooth))
    me.update(calc_edges=True)
    if normals is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(normals, np.float32))
    if m is not None:
        me.materials.append(m)
    return me


def hull(o, v, n, f, w):
    """Contorno de tinta: copia inflada con caras invertidas que solo ve la cámara."""
    h = obj(o.name + "_ink", mesh(o.name + "_ink", v + n * w, f[:, ::-1], ink()), o)
    cam_only(h)
    return h


def cam_only(h):
    for a in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(h, a, False)


# ------------------------------------------------------------------ SDF
L2 = lambda q: np.sqrt((q * q).sum(-1))
smin = lambda a, b, k: np.minimum(a, b) - np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
smax = lambda a, b, k: -smin(-a, -b, k)


def sph(p, c, r):
    return L2(p - np.asarray(c)) - r


def ell(p, c, r):
    q = p - np.asarray(c); r = np.asarray(r, float)
    k0 = L2(q / r); k1 = L2(q / (r * r))
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def sell(p, c, r, n=2.6):
    """superelipsoide (redondeado pero más cuadrado)"""
    q = np.abs(p - np.asarray(c)) / np.asarray(r, float)
    return ((q ** n).sum(-1) ** (1 / n) - 1) * min(r)


def cap(p, a, b, r1, r2=None):
    a, b = np.asarray(a, float), np.asarray(b, float); r2 = r1 if r2 is None else r2
    ba = b - a; h = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1)
    return L2(p - a - h[..., None] * ba) - (r1 + (r2 - r1) * h)


def box(p, c, h, r=.02):
    q = np.abs(p - np.asarray(c)) - (np.asarray(h, float) - r)
    return L2(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def cyl(p, c, ax, r, h, rd=.01):
    q = p - np.asarray(c); o = [i for i in range(3) if i != ax]
    d = np.stack([np.hypot(q[..., o[0]], q[..., o[1]]) - r + rd, np.abs(q[..., ax]) - h + rd], -1)
    return np.minimum(d.max(-1), 0) + L2(np.maximum(d, 0)) - rd


def torus(p, c, ax, R, r):
    q = p - np.asarray(c); o = [i for i in range(3) if i != ax]
    return np.hypot(np.hypot(q[..., o[0]], q[..., o[1]]) - R, q[..., ax]) - r


def grad(fn, v, e=.004):
    n = np.stack([fn(v + V(e, 0, 0)) - fn(v - V(e, 0, 0)), fn(v + V(0, e, 0)) - fn(v - V(0, e, 0)), fn(v + V(0, 0, e)) - fn(v - V(0, 0, e))], -1)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def polygonize(fn, lo, hi, res):
    lo, hi = V(*lo), V(*hi); n = np.ceil((hi - lo) / res).astype(int) + 1
    ax = [lo[i] + res * np.arange(n[i]) for i in range(3)]
    d = np.empty(n, np.float32)
    for s in range(0, n[0], 24):   # por tajadas para no gastar memoria
        G = np.stack(np.meshgrid(ax[0][s:s + 24], ax[1], ax[2], indexing="ij"), -1)
        d[s:s + 24] = fn(G)
    v, f, _, _ = marching_cubes(d, 0, spacing=(res,) * 3)
    v = v + lo
    for _ in range(2):   # pegar los vértices a la superficie exacta
        n_ = grad(fn, v, res * .5); v = v - n_ * np.clip(fn(v), -res, res)[:, None] * .8
    return v, f[:, ::-1] if False else f


def sculpt(name, fn, lo, hi, res, m, parent=None, ol=0., loc=None, rot=None, classify=None, mats=None, ne=None):
    v, f = polygonize(fn, lo, hi, res)
    n = grad(fn, v, ne or res * .35)
    # orientación de caras coherente con la normal
    a = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (a * n[f[:, 0]]).sum(-1).mean() < 0:
        f = f[:, ::-1]
    me = mesh(name, v, f, m, normals=n)
    if classify is not None:
        me.materials.clear()
        for x in mats:
            me.materials.append(x)
        c = v[f].mean(1); me.polygons.foreach_set("material_index", classify(c, grad(fn, c, res * .5)).astype(np.int32))
    o = obj(name, me, parent, loc, rot)
    if ol:
        o["ink"] = hull(o, v, n, f, ol).name
    return o


# ------------------------------------------------------------------ mallas animables (topología fija)
class Dyn:
    def __init__(s, name, nv, f, m, parent=None):
        s.me = mesh(name, np.zeros((nv, 3)), f, m); s.o = obj(name, s.me, parent)

    def set(s, v):
        s.me.vertices.foreach_set("co", np.asarray(v, np.float32).ravel()); s.me.update()


def grid_faces(n, m, close=False):
    f = []
    for i in range(n - 1):
        for j in range(m if close else m - 1):
            a, b = i * m + j, i * m + (j + 1) % m
            f.append((a, b, b + m, a + m))
    return np.array(f)


class Tube:
    """Manguera (brazos, piernas, mangas) por una curva, con tapas redondas y su contorno."""
    def __init__(s, name, m, parent=None, ol=.03, n=18, k=18):
        s.n, s.k, s.ol = n, k, ol
        f = grid_faces(n, k, True)
        s.a = Dyn(name, n * k, f, m, parent)
        if ol:
            s.b = Dyn(name + "_ink", n * k, f[:, ::-1], ink(), parent); cam_only(s.b.o)

    def set(s, P, R):
        P = np.asarray(P, float); R = np.asarray(R, float)
        T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        u = V(0, 1, 0.01) - T[0] * (V(0, 1, 0.01) @ T[0]); u /= np.linalg.norm(u)
        th = np.linspace(0, 2 * np.pi, s.k, endpoint=False); C, S = np.cos(th)[:, None], np.sin(th)[:, None]
        va, vb = [], []
        for i in range(s.n):
            u = u - T[i] * (u @ T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u)
            d = C * u + S * w
            va.append(P[i] + d * R[i]); vb.append(P[i] + d * (R[i] + s.ol if R[i] > 0 else 0))
        s.a.set(np.concatenate(va))
        if s.ol:
            vb = np.array(vb); vb[0] -= T[0] * s.ol; vb[-1] += T[-1] * s.ol
            s.b.set(vb.reshape(-1, 3))


def bez(a, b, c, n, t0=0., t1=1.):
    t = np.linspace(t0, t1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(a) + 2 * t * (1 - t) * np.asarray(b) + t * t * np.asarray(c)


def capr(n, r0, r1, e0=2, e1=2):
    """radios con tapas redondas en los extremos"""
    r = np.linspace(r0, r1, n)
    for i in range(e0):
        r[i] *= math.sqrt(max(0, 1 - (1 - i / e0) ** 2))
    for i in range(e1):
        r[-1 - i] *= math.sqrt(max(0, 1 - (1 - i / e1) ** 2))
    return r


def curve_tube(name, pts, r, m, parent=None, res=6, cyclic=False, kind="BEZIER"):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 5; c.resolution_u = res; c.use_fill_caps = True
    s = c.splines.new("BEZIER" if kind == "BEZIER" else "POLY")
    if kind == "BEZIER":
        s.bezier_points.add(len(pts) - 1)
        for p, q in zip(s.bezier_points, pts):
            p.co = tuple(q); p.handle_left_type = p.handle_right_type = "AUTO"
    else:
        s.points.add(len(pts) - 1)
        for p, q in zip(s.points, pts):
            p.co = (*q, 1)
    s.use_cyclic_u = cyclic
    c.materials.append(m)
    return obj(name, c, parent)


# ------------------------------------------------------------------ primitivas rápidas
def prim(name, kind, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), size=(1, 1, 1), bevel=.02, seg=48, r2=None, ol=0., sub=2):
    import bmesh
    bm = bmesh.new()
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=min(bevel, min(size) * .45), segments=3, profile=.5, affect="EDGES")
    elif kind == "cyl":   # size = (r, _, alto), eje z
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=size[0], radius2=size[0] if r2 is None else r2, depth=size[2])
        if bevel:
            es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .8]
            bmesh.ops.bevel(bm, geom=es, offset=min(bevel, size[0] * .4, size[2] * .4), segments=3, profile=.5, affect="EDGES")
    elif kind == "sph":
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    elif kind == "ico":
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    elif kind == "plane":
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5, calc_uvs=True); bmesh.ops.scale(bm, vec=(size[0], size[1], 1), verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if kind == "plane":
        uv = me.uv_layers.new() if not me.uv_layers else me.uv_layers[0]
        for lo in me.loops:
            c = me.vertices[lo.vertex_index].co; uv.data[lo.index].uv = (c.x / size[0] + .5, c.y / size[1] + .5)
    for p in me.polygons:
        p.use_smooth = kind != "plane"
    if kind in ("box", "cyl"):
        me.set_sharp_from_angle(angle=math.radians(40))
    if m is not None:
        me.materials.append(m)
    o = obj(name, me, parent, loc, rot)
    if ol:
        v = np.array([x.co for x in me.vertices]); n = np.array([x.normal for x in me.vertices])
        h = bpy.data.meshes.new(name + "_ink"); h.from_pydata(v + n * ol, [], [tuple(p.vertices)[::-1] for p in me.polygons]); h.materials.append(ink())
        cam_only(obj(name + "_ink", h, o))
    return o


def lathe(name, prof, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=64, a0=0., a1=2 * math.pi):
    """Sólido de revolución: prof = [(r, z), ...]"""
    prof = np.asarray(prof, float); full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    th = np.linspace(a0, a1, seg, endpoint=not full)
    v = np.concatenate([np.stack([prof[:, 0] * math.cos(t), prof[:, 0] * math.sin(t), prof[:, 1]], -1) for t in th])
    k = len(prof); f = []
    for i in range(seg if full else seg - 1):
        for j in range(k - 1):
            a, b = i * k + j, ((i + 1) % seg) * k + j
            f.append((a, b, b + 1, a + 1))
    me = mesh(name, v, f, m); me.set_sharp_from_angle(angle=math.radians(35))
    return obj(name, me, parent, loc, rot)


def text(name, s, m, size=1., ext=.05, bevel=.01, parent=None, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), font=None, side=None, align="CENTER", space=1.):
    c = bpy.data.curves.new(name, "FONT"); c.body = s; c.size = size; c.extrude = ext; c.bevel_depth = bevel; c.bevel_resolution = 2
    c.align_x = align; c.align_y = "CENTER"; c.space_character = space
    if font:
        c.font = bpy.data.fonts.load(str(font), check_existing=True)
    c.materials.append(m)
    return obj(name, c, parent, loc, rot)


def area(name, loc, target, energy, size, col="#ffffff", parent=None, size_y=None):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = hexc(col)
    if size_y:
        l.shape = "RECTANGLE"; l.size_y = size_y
    o = obj(name, l, parent, loc); o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def point(name, loc, energy, r=.2, col="#ffffff", parent=None):
    l = bpy.data.lights.new(name, "POINT"); l.energy = energy; l.shadow_soft_size = r; l.color = hexc(col)
    return obj(name, l, parent, loc)


def look_matrix(d, n):
    """Matriz con +Z hacia d y -Y hacia n (la palma)."""
    d = np.asarray(d, float); d = d / np.linalg.norm(d); n = np.asarray(n, float); n = n - d * (n @ d); n /= np.linalg.norm(n)
    y = -n; x = np.cross(y, d)
    return np.stack([x, y, d], 1)


def set_vis(o, on):
    if o.hide_render == on:
        o.hide_render = not on
        for c in o.children:
            set_vis(c, on)
