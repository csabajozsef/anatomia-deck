"""Csontok, nevek és ízületek (csak numpy). mm; a jobb oldal −x, elöl −y, fent +z."""
from __future__ import annotations

import os

import numpy as np

from deform import apply, rigid, rot

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.environ.get("BP3D_DIR", os.path.join(HERE, "bodyparts3d", "assets", "BodyParts3D_data", "stl"))


def fma(*ids):
    return [f"FMA{i}" for i in ids]


# kulcs -> (modellek, felirat-csoport)
BONES = {
    "sca": (fma(13395), "sca"), "cla": (fma(13322), "cla"), "hum": (fma(23130), "hum"), "rad": (fma(23464), "rad"), "uln": (fma(23467), "uln"),
    "hand": (fma(23725, 24435, 24437, 24439, 24441, 24443, 24446, 24448, *range(24450, 24465), 24466, 24468, 24470, 24472), "hand"),
    "man": (fma(7486), "ste"), "ste": (fma(7487), "ste"), "xip": (fma(7488), "ste"), "cc": (["BP28"], "cc"),
    "sac": (fma(16202), "sac"), "hip": (fma(16586), "hip"), "fem": (fma(24474), "fem"), "pat": (fma(24486), "pat"), "tib": (fma(24477), "tib"), "fib": (fma(24480), "fib"),
    "tal": (fma(24482), "tal"), "cal": (fma(24497), "cal"),
    "mt1": (fma(24507), "mt"), "mt5": (fma(24515), "mt"), "cun1": (fma(24521), "tars"),
    "foot": (fma(24500, 24523, 24525, 24528), "tars"), "mts": (fma(24509, 24511, 24513), "mt"),
    "toes": (fma(43253, 32634, 32636, 32638, 32640, 32642, 32644, 32646, 230986, 32650, 32652, 32654, 32656, 32658), "toes"),
    "occ": (fma(52735), "occ"),
}
for i, f in enumerate((7857, 7882, 7909, 7957, 8066, 8175, 8229, 8283, 8364, 8445, 8531, 8533), 1):
    BONES[f"r{i}"] = (fma(f), "ribs")
for i, f in enumerate((9165, 9187, 9209, 9248, 9922, 9945, 9968, 9991, 10014, 10037, 10059, 10081), 1):
    BONES[f"t{i}"] = (fma(f), "T")
for i in range(5):
    BONES[f"l{i + 1}"] = (fma(13072 + i), "L")
for i in range(7):
    BONES[f"c{i + 1}"] = (fma(12519 + i), "C")

LABELS = {
    "sca": ("lapocka", "scapula"), "cla": ("kulcscsont", "clavicula"), "hum": ("felkarcsont", "humerus"), "rad": ("orsócsont", "radius"), "uln": ("singcsont", "ulna"),
    "hand": ("kéz csontjai", "ossa manus"), "ste": ("szegycsont", "sternum"), "cc": ("bordaporcok", "cartilagines costales"), "ribs": ("bordák", "costae"),
    "T": ("hátcsigolyák", "vertebrae thoracicae"), "L": ("ágyékcsigolyák", "vertebrae lumbales"), "C": ("nyakcsigolyák", "vertebrae cervicales"), "occ": ("nyakszirtcsont", "os occipitale"),
    "sac": ("keresztcsont", "os sacrum"), "hip": ("medencecsont", "os coxae"), "fem": ("combcsont", "femur"), "pat": ("térdkalács", "patella"), "tib": ("sípcsont", "tibia"),
    "fib": ("szárkapocscsont", "fibula"), "tal": ("ugrócsont", "talus"), "cal": ("sarokcsont", "calcaneus"), "tars": ("lábtőcsontok", "ossa tarsi"), "mt": ("lábközépcsontok", "ossa metatarsi"), "toes": ("lábujjak csontjai", "phalanges pedis"),
}
SETS = {
    "ribs": [f"r{i}" for i in range(1, 13)], "T": [f"t{i}" for i in range(1, 13)], "L": [f"l{i}" for i in range(1, 6)], "C": [f"c{i}" for i in range(1, 8)],
    "sternum": ["man", "ste", "xip"], "forearm": ["rad", "uln"], "arm": ["hum", "rad", "uln", "hand"], "shank": ["tib", "fib"],
    "allfoot": ["tal", "cal", "mt1", "mt5", "cun1", "foot", "mts", "toes"],
}
SETS["thorax"] = SETS["ribs"] + SETS["sternum"] + ["cc"] + SETS["T"]
SETS["girdle"] = ["sca", "cla"]


def expand(names):
    out = []
    for n in names:
        for k in SETS.get(n, [n]):
            if k not in out:
                out.append(k)
    return out


def load_stl(fid):
    b = open(os.path.join(STL, fid + ".stl"), "rb").read()
    n = int.from_bytes(b[80:84], "little")
    if len(b) == 84 + 50 * n:
        v = np.frombuffer(b, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].reshape(-1, 3).astype(float)
    else:
        v = np.array([ln.split()[1:] for ln in b.decode().split("\n") if "vertex" in ln], float)
    u, i = np.unique(v.round(4), axis=0, return_inverse=True)
    f = i.reshape(-1, 3)
    return u, f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]


def load(ids):
    V, F, n = [], [], 0
    for i in ids:
        v, f = load_stl(i)
        V.append(v), F.append(f + n)
        n += len(v)
    return np.vstack(V), np.vstack(F)


def bone(key):
    return load(BONES[key][0])


def sphere(P):
    """Legkisebb négyzetes gömbillesztés: az ízületi fej középpontja."""
    A = np.c_[2 * P, np.ones(len(P))]
    x = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    return x[:3]


def condyle_axis(V, h):
    s = V[V[:, 2] < V[:, 2].min() + h]
    c = s.mean(0)
    ax = np.linalg.svd(s[:, :2] - c[:2])[2][0]
    ax = np.array([ax[0], ax[1], 0.0])
    return c, ax * np.sign(ax[0])       # +x irányba mutat


class Skeleton:
    """Az ízületi középpontok a csontmodellekből számolódnak; a mozgást szögek szótára írja le."""

    def __init__(self):
        H, F = bone("hum")[0], bone("fem")[0]
        top = H[(H[:, 2] > H[:, 2].max() - 38)]
        top = top[top[:, 0] > np.median(top[:, 0])]         # a fej a test felé néző fele
        self.shoulder = sphere(top)
        self.elbow, self.elbow_ax = condyle_axis(H, 22)
        self.elbow = self.elbow + [0, 0, 4]
        top = F[(F[:, 2] > F[:, 2].max() - 40) & (F[:, 0] > F[:, 0].max() - 32)]
        self.hip = sphere(top)
        self.knee, self.knee_ax = condyle_axis(F, 32)
        self.knee = self.knee + [0, 0, 6]
        T = bone("tal")[0]
        self.ankle = T.mean(0) + [0, 4, 6]
        self.subtalar = T.mean(0)
        self.discs = [bone(k)[0] for k in ("l5", "l4", "l3", "l2", "l1")]
        self.discs = [np.array([v[:, 0].mean(), np.percentile(v[:, 1], 30), v[:, 2].min() + 4]) for v in self.discs]
        self.thorax = np.array([0.0, -95.0, 1250.0])
        S, C = bone("sca")[0], bone("cla")[0]
        self.sca_c = S.mean(0)
        self.cla_in = C[C[:, 0] > C[:, 0].max() - 12].mean(0)
        self.cla_out = C[C[:, 0] < C[:, 0].min() + 12].mean(0)

    def transforms(self, a):
        """a: szögek (fok) és eltolások (mm); a hiányzó 0. Vissza: {csont: 4x4}."""
        g = lambda k: float(a.get(k, 0))
        M = {k: np.eye(4) for k in BONES}
        # gerinc: az ágyékszakasz öt lépésben hajlik, a mellkas egyben követi
        cum = np.eye(4)
        for k, c in zip(("l5", "l4", "l3", "l2", "l1"), self.discs):
            step = rot([0, 0, 1], -g("spine_rot") / 5) @ rot([0, 1, 0], -g("spine_lat") / 5) @ rot([1, 0, 0], g("spine_flex") / 5)
            cum = cum @ rigid(step, c)
            M[k] = cum
        neck = cum
        for k in SETS["thorax"]:
            M[k] = cum
        for k in reversed(SETS["C"]):
            c = bone_center(k)
            neck = neck @ rigid(rot([0, 1, 0], -g("neck_lat") / 7) @ rot([1, 0, 0], g("neck_flex") / 7), c)
            M[k] = neck
        M["occ"] = neck
        # lapocka: emelés, hátra-/előrehúzás a mellkas körül, kifordulás
        tr = np.eye(4)
        tr[2, 3] = g("scap_elev")
        local = tr @ rigid(rot([0, 0, 1], g("scap_pro")), self.thorax) @ rigid(rot([0, 1, 0], g("scap_up")), self.sca_c)
        M["sca"] = cum @ local
        d0, d1 = self.cla_out - self.cla_in, apply(local, self.cla_out[None])[0] - self.cla_in
        d0, d1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1)
        ax = np.cross(d0, d1)
        ang = np.degrees(np.arctan2(np.linalg.norm(ax), d0 @ d1))
        M["cla"] = cum @ rigid(rot(ax, ang) if ang > 1e-6 else np.eye(3), self.cla_in)
        # váll
        Rs = rot([0, 0, 1], g("sh_hor")) @ rot([0, 1, 0], g("sh_abd")) @ rot([1, 0, 0], -g("sh_flex")) @ rot([0, 0, 1], -g("sh_ext"))
        M["hum"] = M["sca"] @ rigid(Rs, self.shoulder)
        if g("scap_only"):      # a kar függőleges marad, csak a vállal együtt mozdul
            T = np.eye(4)
            T[:3, 3] = apply(M["sca"], self.shoulder[None])[0] - self.shoulder
            M["hum"] = T
        fore = M["hum"] @ rigid(rot(self.elbow_ax, -g("elbow")), self.elbow)
        M["rad"] = M["uln"] = M["hand"] = fore
        # csípő, térd, boka
        Rh = rot([0, 1, 0], g("hip_abd")) @ rot([1, 0, 0], -g("hip_flex")) @ rot([0, 0, 1], -g("hip_ext"))
        M["fem"] = rigid(Rh, self.hip)
        M["pat"] = M["fem"] @ rigid(rot(self.knee_ax, 0.62 * g("knee")), self.knee)
        M["tib"] = M["fib"] = M["fem"] @ rigid(rot(self.knee_ax, g("knee")), self.knee)
        ft = M["tib"] @ rigid(rot([1, 0, 0], g("plantar")), self.ankle)
        M["tal"] = ft
        sub = ft @ rigid(rot([0, 1, 0], g("supin")), self.subtalar)
        for k in SETS["allfoot"][1:]:
            M[k] = sub
        return M


_centers = {}


def bone_center(k):
    if k not in _centers:
        _centers[k] = bone(k)[0].mean(0)
    return _centers[k]
