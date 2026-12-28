"""3D-s izomábra egy beállítófájlból (BodyParts3D-modellek, Blender Cycles + Freestyle).

  render/.venv/bin/python render/scene.py render/muscles/deltoideus.json              # teljes: site/frames/<slug>/
  render/.venv/bin/python render/scene.py --preview render/muscles/deltoideus.json    # 3 kocka: render/out/<slug>/
A csontmodellek helye: BP3D_DIR (alapból render/bodyparts3d/…/stl). A beállítófájl mezői: render/README.md.
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy                                                        # noqa: E402
from bpy_extras.object_utils import world_to_camera_view          # noqa: E402
from mathutils import Matrix, Vector                              # noqa: E402
from PIL import Image                                             # noqa: E402

import skeleton as sk                                             # noqa: E402
from deform import Bone, Muscle, Points, apply                            # noqa: E402

RES = 720


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def material(name, col):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(col), 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.05
    return m


def fiber(m, col):
    """Rostcsíkok: a rostra merőleges koordináta (fib attribútum) váltakozó sötétítése."""
    nt, b = m.node_tree, m.node_tree.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "fib"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    c = srgb(col)
    mx.inputs[6].default_value = (*[x * 0.62 for x in c], 1)
    mx.inputs[7].default_value = (*c, 1)
    nt.links.new(at.outputs["Fac"], mx.inputs["Factor"])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])


def mesh_object(name, V, F, mats):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.reshape(-1))
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.reshape(-1).astype(np.int32))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def paint(o, F, mask, idx):
    cur = np.zeros(len(F), np.int32)
    o.data.polygons.foreach_get("material_index", cur)
    cur[mask[F].sum(1) >= 2] = idx
    o.data.polygons.foreach_set("material_index", cur)


def fiber_attr(mu):
    """A rost sorszáma: az eredési végpont helye az eredési folt leghosszabb iránya mentén, finom csíkokká törve."""
    P = mu.O0 - mu.O0.mean(0) + (mu.I0 - mu.I0.mean(0))
    ax = np.linalg.svd(P[:: max(1, len(P) // 4000)], full_matrices=False)[2][0]
    u = P @ ax
    x = 0.5 + 0.5 * np.sin(u / 1.1)
    return np.clip(0.35 + 0.9 * x, 0, 1)


class Scene:
    def __init__(self, cfg, preview):
        self.cfg, self.preview = cfg, preview
        self.n = 1 if cfg.get("static") else cfg.get("frames", 17)
        self.skel = sk.Skeleton()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = bpy.context.scene
        self.mats = {k: material(k, c) for k, c in dict(bone="#F2F0EA", rib="#E9E7E1", mus="#C9564A", ten="#EDC2B6", org="#0072B2", ins="#E69F00").items()}
        fiber(self.mats["mus"], "#C9564A")
        self.keys = sk.expand(cfg["bones"])
        self.geo = {k: sk.bone(k) for k in self.keys}
        self.bones = {k: Bone(*g) for k, g in self.geo.items()}
        self.obj = {}
        for k, (V, F) in self.geo.items():
            soft = sk.BONES[k][1] in ("ribs", "cc", "ste", "T", "L", "C")
            self.obj[k] = mesh_object(k, V, F, [self.mats["rib" if soft else "bone"], self.mats["org"], self.mats["ins"]])
        self.muscles = []
        for h in cfg["heads"]:
            V, F = sk.load(h["models"])
            org, ins = sk.expand(h["origin"]), sk.expand(h["insertion"])
            avoid = {k: self.bones[k] for k in (self.keys if h.get("marker", True) else org + ins) if k[0] != "@"}
            extra = {k: Points(self.free_end(k, V)) for k in org + ins if k[0] == "@"}
            mu = Muscle(V, F, avoid, org, ins, tol=h.get("tol", 4.0), tendon=tuple(h.get("tendon", (0.0, 1.0))), limits=h.get("limits"), bulge=h.get("bulge", 1.0), extra=extra, grip=h.get("grip", 0.18))
            o = mesh_object("izom", V, F, [self.mats["mus"], self.mats["ten"]])
            at = o.data.attributes.new("fib", "FLOAT", "POINT")
            at.data.foreach_set("value", fiber_attr(mu).astype(np.float32))
            lo, hi = mu.tendon
            ten = (mu.s < lo) | (mu.s > hi)
            if h.get("tendon_models"):
                ten |= (V[:, None, 2] <= 1e9).ravel() & (np.arange(len(V)) >= len(sk.load([m for m in h["models"] if m not in h["tendon_models"]])[0]))
            paint(o, F, ten, 1)
            self.muscles.append((h, mu, o))
        self.patches()
        self.camera()
        self.lights_and_render()

    # nem csonton végződő izmok: "@linea" = a hasfal középvonala, "@low:<csont>" = az izom alsó vége a csonttal
    # együtt, "@low:<csont>~" = csak a csont elmozdulásával (forgás nélkül)
    @staticmethod
    def free_end(k, V):
        if k == "@linea":
            return V[(V[:, 0] > V[:, 0].max() - 14) & (V[:, 1] < np.median(V[:, 1]))]
        return V[V[:, 2] < V[:, 2].min() + 10]

    def end_maps(self, h):
        out = {}
        for k in h["origin"] + h["insertion"]:
            if k == "@linea":
                top, A, B = self.M["t10"], 815.0, 1180.0
                def f(P, top=top, A=A, B=B):
                    w = np.clip((P[:, 2] - A) / (B - A), 0, 1)[:, None]
                    return P * (1 - w) + apply(top, P) * w
                out[k] = f
            elif k.startswith("@low:"):
                b = k[5:].rstrip("~")
                if k.endswith("~"):
                    V = self.geo[b][0]
                    q = V[np.argmax(V[:, 1] + 0.5 * V[:, 2])][None]
                    out[k] = lambda P, d=apply(self.M[b], q) - q: P + d
                else:
                    out[k] = self.M[b]
        return out

    # a jelölőfolt ott van, ahol az izommodell a csonthoz ér
    def patches(self):
        from scipy.spatial import cKDTree
        for h, mu, _ in self.muscles:
            for idx, names, ptr, col in ((mu.origin, mu.names[0], mu.bo, 1), (mu.insertion, mu.names[1], mu.bi, 2)):
                tree = cKDTree(mu.V[idx])
                for k in names:
                    if k[0] == "@":
                        continue
                    V, F = self.geo[k]
                    d = tree.query(V, distance_upper_bound=h.get("patch", 4.5))[0]
                    m = np.isfinite(d)
                    if m.any():
                        paint(self.obj[k], F, m, col)

    def angles(self, t):
        mv = {**{k: [v, v] for k, v in self.cfg.get("pose", {}).items()}, **self.cfg.get("motion", {})}
        return {k: v[0] + (v[1] - v[0]) * t for k, v in mv.items()}

    def pose(self, t):
        self.M = self.skel.transforms(self.angles(t))
        for k, o in self.obj.items():
            o.matrix_world = Matrix(self.M[k].tolist())
        self.posed = []
        for h, mu, o in self.muscles:
            X = mu.pose({**{k: self.M[k] for k in self.keys}, **self.end_maps(h)})
            self.posed.append(X)
            o.data.vertices.foreach_set("co", X.reshape(-1))
            o.data.update()
        bpy.context.view_layer.update()

    def camera(self):
        c = self.cfg["camera"]
        az, el = math.radians(c["az"]), math.radians(c.get("el", 12))
        d = np.array([-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
        cam_d = bpy.data.cameras.new("cam")
        cam_d.lens, cam_d.sensor_width, cam_d.clip_start, cam_d.clip_end = 66, 36, 5, 20000
        self.cam = bpy.data.objects.new("cam", cam_d)
        self.sc.collection.objects.link(self.cam)
        self.sc.camera = self.cam
        # a kivágás az izom és a „focus” csontok minden helyzetét tartalmazza
        P = []
        for t in ((0,) if self.n == 1 else (0, 0.5, 1)):
            self.pose(t)
            P += [x[::20] for x in self.posed]
            P += [apply(self.M[k], self.geo[k][0][::15]) for k in sk.expand(c.get("focus", []))]
        P = np.vstack(P)
        right = np.array([-math.cos(az), math.sin(az), 0]) * -1
        up = np.cross(right, -d)
        x, y = P @ right, P @ up
        cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
        w = max(x.max() - x.min(), (y.max() - y.min())) / c.get("fill", 0.72)
        depth = P @ d
        tgt = right * cx + up * cy + d * (depth.min() + depth.max()) / 2
        dist = w * 66 / 36
        self.cam.location = Vector(tgt + d * dist)
        self.cam.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler()
        cam_d.shift_x, cam_d.shift_y = c.get("shift", (0, 0))
        self.scale = w

    def lights_and_render(self):
        sc, turn = self.sc, -math.radians(self.cfg["camera"]["az"] - 46.7)
        w = bpy.data.worlds.new("w")
        sc.world = w
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
        for nm, e, ang, r in (("key", 2.6, 25, (50, -25, -35)), ("fill", 0.8, 60, (70, 30, 140))):
            L = bpy.data.lights.new(nm, "SUN")
            L.energy, L.angle = e, math.radians(ang)
            o = bpy.data.objects.new(nm, L)
            sc.collection.objects.link(o)
            o.rotation_euler = (math.radians(r[0]), math.radians(r[1]), math.radians(r[2]) + turn)
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = 8 if self.preview else 24
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 2
        sc.render.use_persistent_data = True
        sc.render.resolution_x = sc.render.resolution_y = RES
        sc.render.resolution_percentage = 60 if self.preview else 100
        sc.render.film_transparent = True
        sc.view_settings.view_transform = "Standard"
        sc.render.use_freestyle = True
        sc.render.line_thickness_mode = "ABSOLUTE"
        sc.render.line_thickness = 1.15
        fs = sc.view_layers[0].freestyle_settings
        fs.crease_angle = math.radians(128)
        # csontok: minden él; izom: csak a külső körvonal (a háló apró egyenetlenségei zajos vonalakat adnának)
        col = bpy.data.collections.new("izmok")
        sc.collection.children.link(col)
        for _, _, o in self.muscles:
            sc.collection.objects.unlink(o)
            col.objects.link(o)
        for old in list(fs.linesets):
            fs.linesets.remove(old)
        for nm, neg in (("csont", "EXCLUSIVE"), ("izom", "INCLUSIVE")):
            ls = fs.linesets.new(nm)
            ls.linestyle = bpy.data.linestyles.new(nm)
            ls.select_by_collection, ls.collection, ls.collection_negation = True, col, neg
            ls.select_silhouette = ls.select_border = ls.select_crease = nm == "csont"
            ls.select_external_contour = nm == "izom"
            ls.linestyle.color = (0.17, 0.17, 0.18) if nm == "csont" else (0.3, 0.07, 0.05)
            ls.linestyle.thickness = 1.15
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"

    def px(self, p):
        v = world_to_camera_view(self.sc, self.cam, Vector(p))
        return [round(v.x * RES, 1), round((1 - v.y) * RES, 1)]

    def render(self, path):
        self.sc.render.filepath = path + ".png"
        bpy.ops.render.render(write_still=True)
        im = Image.open(path + ".png").convert("RGBA")
        os.remove(path + ".png")
        a = np.asarray(im)[:, :, 3]
        bg = Image.new("RGBA", im.size, "white")
        bg.alpha_composite(im)
        bg.convert("RGB").save(path + ".webp", quality=84, method=6)
        return a

    def visible(self, P, name):
        """A P pontok közül melyik látszik a kamerából (az első eltalált tárgy a name nevű)."""
        dg = bpy.context.evaluated_depsgraph_get()
        o = self.cam.location
        out = []
        for i, p in enumerate(P):
            x, y = self.px(p)
            if not (12 < x < RES - 12 and 12 < y < RES - 12):
                continue
            d = Vector(p) - o
            hit, loc, _, _, ob, _ = self.sc.ray_cast(dg, o, d.normalized(), distance=d.length + 5)
            if hit and ob.name.split(".")[0] == name and (loc - Vector(p)).length < 4:
                out.append(i)
        return out

    def anchors(self):
        """Minden látható csontcsoporthoz egy horgonypont: a látható rész közepéhez legközelebbi látható pont."""
        rng = np.random.default_rng(1)
        self.pose(0.5 if self.n > 1 else 0)
        groups = {}
        for k in self.keys:
            V = self.geo[k][0]
            S = V[rng.choice(len(V), min(len(V), 160), replace=False)]
            W = apply(self.M[k], S)
            for i in self.visible(W, k):
                groups.setdefault(sk.BONES[k][1], []).append((k, S[i], self.px(W[i])))
        out = {}
        for g, pts in groups.items():
            if len(pts) < 5:
                continue
            q = np.array([p[2] for p in pts])
            i = np.argmin(np.linalg.norm(q - np.median(q, axis=0), axis=1))
            out[g] = (pts[i][0], pts[i][1])
        # izom: a has látható közepe
        best = None
        for j, ((h, mu, o), X) in enumerate(zip(self.muscles, self.posed)):
            c = np.flatnonzero((mu.s > 0.3) & (mu.s < 0.7))
            c = c[rng.choice(len(c), min(len(c), 200), replace=False)]
            v = c[self.visible(X[c], "izom")]
            if len(v) and (best is None or len(v) > best[0]):
                q = np.array([self.px(p) for p in X[v]])
                best = (len(v), j, v[np.argmin(np.linalg.norm(q - np.median(q, axis=0), axis=1))])
        return out, best


def marker_vertex(S, X, mu, idx, near=None, names=(), b=None):
    """A folt közepéhez legközelebbi pont."""
    if near:                     # csak a megadott csont(ok) melletti pontok számítanak
        want = [i for i, n in enumerate(names) if n in sk.expand(near)]
        sub = idx[np.isin(b[idx], want)]
        idx = sub if len(sub) else idx
    c = np.median(mu.V[idx], axis=0)
    order = idx[np.argsort(np.linalg.norm(mu.V[idx] - c, axis=1))]
    # amit egy másik csontrész eltakar, arra ne kerüljön jelölő
    dg, o = bpy.context.evaluated_depsgraph_get(), S.cam.location
    for v in order[:: max(1, len(order) // 300)]:
        d = Vector(X[v]) - o
        hit, loc, _, _, ob, _ = S.sc.ray_cast(dg, o, d.normalized(), distance=d.length + 1)
        if not hit or ob.name.startswith("izom") or (loc - Vector(X[v])).length < 7:
            return v
    return order[0]


def corner(alpha, f):
    """A kis figura helye: az a sarok, ahová a legkevesebb rajz esik (a figura kb. 120×190 képpont)."""
    a = np.asarray(alpha) > 20
    w, h = int(125 / f), int(200 / f)
    H, W = a.shape
    spots = {(655, 100): a[:h, W - w:], (65, 100): a[:h, :w], (655, 620): a[H - h:, W - w:], (65, 620): a[H - h:, :w]}
    return min(spots, key=lambda k: spots[k].mean())


def compress(p):
    return [p[0]] if all(q == p[0] for q in p) else p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    slug = os.path.basename(a.config)[:-5]
    out = a.out or os.path.join(HERE, "out", slug) if a.preview else a.out or os.path.join(HERE, "..", "site", "frames", slug)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    S = Scene(cfg, a.preview)
    print(slug, "felépítve", round(time.time() - t0, 1), "s", {h["hu"]: (len(m.origin), len(m.insertion)) for h, m, _ in S.muscles}, flush=True)
    anch, belly = S.anchors()
    n = S.n
    ts = [i / (n - 1) if n > 1 else 0 for i in range(n)]
    show = sorted({0, n // 2, n - 1}) if a.preview else range(n)
    org, ins, lab, mus, alpha = [[] for _ in S.muscles], [[] for _ in S.muscles], {k: [] for k in anch}, [], None
    S.pose(0)
    mk = [(marker_vertex(S, X, m, m.origin, h.get("origin_mark"), m.names[0], m.near_o), marker_vertex(S, X, m, m.insertion, h.get("insertion_mark"), m.names[1], m.near_i)) for (h, m, _), X in zip(S.muscles, S.posed)]
    for i, t in enumerate(ts):
        S.pose(t)
        for j, X in enumerate(S.posed):
            org[j].append(S.px(X[mk[j][0]]))
            ins[j].append(S.px(X[mk[j][1]]))
        for g, (k, p) in anch.items():
            lab[g].append(S.px(apply(S.M[k], p[None])[0]))
        if belly:
            mus.append(S.px(S.posed[belly[1]][belly[2]]))
        if i in show:
            al = S.render(os.path.join(out, f"f{i:02d}"))
            alpha = al if alpha is None else np.maximum(alpha, al)
    # izom és jelölőfoltok nélkül: a „bökd meg” kártyához
    S.pose(0)
    for _, _, o in S.muscles:
        o.hide_render = True
    for o in S.obj.values():
        o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))
        o.data.update()
    S.render(os.path.join(out, "bare"))

    f = RES / alpha.shape[0]
    mini = None
    if cfg.get("mini_on"):
        x, y = corner(alpha, f)
        ang = {**{k: [v, v] for k, v in cfg.get("pose", {}).items() if k != "scap_only"}, **cfg.get("motion", {})}
        mini = {"x": x, "y": y, "on": cfg["mini_on"], "angles": ang}
    area = []
    S.pose(0)
    for (_, m, _), X in zip(S.muscles, S.posed):
        idx = m.origin[np.linspace(0, len(m.origin) - 1, min(len(m.origin), 400)).astype(int)]
        q = np.unique((np.array([S.px(p) for p in X[idx]]) / 18).round().astype(int), axis=0) * 18
        area.append([[int(a), int(b)] for a, b in q if 0 <= a <= RES and 0 <= b <= RES])
    def spot(p):
        """A felirat helye: a sziluetten kívül, a közelebbi oldalon, ha van ott hely; különben a pont mellett."""
        row = np.flatnonzero(alpha[min(int(p[1] / f), len(alpha) - 1)] > 20) * f
        if not len(row):
            return [p[0] + 60, p[1]]
        L, R = row.min() - 24, row.max() + 24
        left, right = p[0] - L, R - p[0]
        if left <= right and L > 150 or (R > RES - 150 and L > 150):
            return [round(L, 1), round(p[1], 1)]
        if R < RES - 150:
            return [round(R, 1), round(p[1], 1)]
        return [round(p[0] + (70 if p[0] < RES / 2 else -70), 1), round(p[1] - 20, 1)]
    labels = []
    order = sorted(lab, key=lambda g: np.mean([q[1] for q in lab[g]]))
    for g in order:
        pts = compress(lab[g])
        L = {"key": g, "hu": sk.LABELS[g][0], "la": sk.LABELS[g][1], "pts": pts}
        s = spot(pts[0])
        L.update({"pos": s} if len(pts) == 1 else {"d": [round(s[0] - pts[0][0], 1), round(s[1] - pts[0][1], 1)]})
        labels.append(L)
    if mus:
        labels.insert(0, {"key": "mus", "hu": cfg["hu"].lower(), "la": cfg["muscle"], "pts": compress(mus), "d": [70, -10] if mus[0][0] < 400 else [-70, -10]})
    seen, insertion = set(), []
    for j, (h, _, _) in enumerate(S.muscles):
        if h.get("marker", True) and h["ins_hu"] not in seen:
            seen.add(h["ins_hu"])
            insertion.append({"hu": h["ins_hu"], "la": h["ins_la"], "pts": compress(ins[j])})
    fig = {"muscle": cfg["muscle"], "hu": cfg["hu"], "motion": cfg.get("motion_hu", ""), "view": cfg["camera"].get("name", ""), "n": n, "res": RES, "static": n == 1,
           "origin": [{"hu": h.get("org_hu", h["hu"]), "la": h.get("org_la", h["la"]), "anchor": "end" if org[j][0][0] < 360 else "start", "pts": compress(org[j]), "area": area[j]} for j, (h, _, _) in enumerate(S.muscles) if h.get("marker", True)],
           "insertion": insertion, "labels": labels, "mini": mini, "tendon": any(m.tendon != (0.0, 1.0) and m.tendon != [0, 1] or h.get("tendon_models") for h, m, _ in S.muscles),
           "parts": [[cfg["hu"].lower() + (": " + h["hu"] if len(S.muscles) > 1 else ""), h["la"]] for h, _, _ in S.muscles if h.get("marker", True)] + [list(sk.LABELS[g]) for g in order]}
    json.dump(fig, open(os.path.join(out, "figure.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(slug, "kész", round(time.time() - t0, 1), "s", flush=True)


if __name__ == "__main__":
    main()
