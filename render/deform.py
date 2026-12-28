"""Izom-alakváltozás rostonként (csak numpy/scipy, Blender nélkül tesztelhető).

1. Az eredési és a tapadási folt az izommodell csonthoz érő pontjaiból adódik.
2. A két folt között harmonikus mező (0…1) adja a rostirányt; minden pont megkapja a saját rostjának két végpontját.
3. Mozgáskor a végpontok a saját csontjukkal mennek, a rost közben egyenletesen rövidül vagy nyúlik:
   az ín hossza állandó, az izomhas a rövidüléssel arányosan vastagszik (térfogatmegtartás).
4. Ami a csontba érne, azt a csont felszínére toljuk vissza.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix, diags, identity
from scipy.sparse.linalg import cg
from scipy.spatial import cKDTree


def rigid(R, c):
    """Forgatás a c pont körül, 4x4."""
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.asarray(c) - R @ np.asarray(c)
    return M


def apply(M, V):
    if callable(M):             # nem csonthoz kötött vég (pl. fehér vonal): saját leképezés
        return M(V)
    return V @ M[:3, :3].T + M[:3, 3]


def rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def rot_between_apply(a, b, r):
    """Soronként: az a->b irányt vivő legkisebb forgatás az r vektorra (a, b egységvektorok)."""
    v = np.cross(a, b)
    c = np.einsum("ij,ij->i", a, b)[:, None]
    vr = np.cross(v, r)
    return r + vr + np.cross(v, vr) / np.maximum(1 + c, 0.15)


def vertex_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    out = np.zeros_like(V)
    for k in range(3):
        np.add.at(out, F[:, k], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


class Bone:
    def __init__(self, V, F):
        self.V, self.N, self.tree = V, vertex_normals(V, F), cKDTree(V)
        self.lo, self.hi = V.min(0) - 6, V.max(0) + 6


class Points(Bone):
    """Felszín nélküli ponthalmaz (fehér vonal, ínvég)."""

    def __init__(self, V):
        self.V, self.tree = V, cKDTree(V)


class Muscle:
    """bones: {név: Bone}; origin/insertion: csontnevek listája; limits: opcionális z-határok a foltokhoz."""

    def __init__(self, V, F, bones, origin, insertion, tol=4.0, tendon=(0.0, 1.0), limits=None, bulge=1.0, extra=None, grip=0.18):
        self.V, self.F, self.bones, self.tendon, self.bulge = V, F, bones, tendon, bulge
        self.grip = grip            # az izom ekkora vége mozog mereven a csonttal
        self.N = vertex_normals(V, F)
        self.ends = {**bones, **(extra or {})}      # extra: nem csontos végek (Bone-szerű pontfelhők)
        limits = limits or {}
        do, bo = self._nearest(origin)
        di, bi = self._nearest(insertion)
        self.near_o, self.near_i = bo, bi
        zo, zi = limits.get("origin_z", (-1e9, 1e9)), limits.get("insertion_z", (-1e9, 1e9))
        z, x = V[:, 2], V[:, 0]
        xo, xi = limits.get("origin_x", (-1e9, 1e9)), limits.get("insertion_x", (-1e9, 1e9))
        O = self._pick(np.where((z >= zo[0]) & (z <= zo[1]) & (x >= xo[0]) & (x <= xo[1]), do, np.inf), tol)
        I = self._pick(np.where((z >= zi[0]) & (z <= zi[1]) & (x >= xi[0]) & (x <= xi[1]), di, np.inf), tol)
        both = O & I
        O[both & (di < do)] = False
        I[both & (do <= di)] = False
        self.origin, self.insertion = np.flatnonzero(O), np.flatnonzero(I)
        self.G = self._graph()
        self.s = self._harmonic(O, I)
        po, pi = self._trace(-1, O), self._trace(1, I)
        self.po, self.pi, self.bo, self.bi = po, pi, bo[po], bi[pi]
        n = len(V)
        self.S = diags(1 / np.asarray(self.G.sum(1)).ravel()) @ self.G
        self.S = 0.5 * identity(n) + 0.5 * self.S
        self.names = (origin, insertion)
        self.O0, self.I0 = self._smooth(V[po]), self._smooth(V[pi])
        A = self.I0 - self.O0
        self.L0 = np.maximum(np.linalg.norm(A, axis=1), 1e-6)
        self.a0 = A / self.L0[:, None]
        self.t = np.clip(np.einsum("ij,ij->i", V - self.O0, self.a0) / self.L0, 0, 1)
        self.r = V - (self.O0 + (self.t * self.L0)[:, None] * self.a0)
        self.half = self._half_thickness()
        # a nyugalmi távolság a csontoktól: ami eleve a csonthoz simul, azt nem toljuk el
        self.rest_gap = {k: self._gap(b, V)[0] for k, b in bones.items()}

    def _nearest(self, names):
        d = np.stack([self.ends[n].tree.query(self.V)[0] for n in names])
        return d.min(0), d.argmin(0)

    def _pick(self, d, tol):
        while (d < tol).sum() < 30:
            tol *= 1.3
            if tol > 80:
                raise ValueError("nem található eredési vagy tapadási folt")
        return d < tol

    def _graph(self):
        n = len(self.V)
        F = self.F
        i = np.concatenate([F[:, 0], F[:, 1], F[:, 2]])
        j = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
        d, k = cKDTree(self.V).query(self.V, 7)          # a szomszédos felszínek és különálló darabok összekötése
        i = np.concatenate([i, np.repeat(np.arange(n), 6)])
        j = np.concatenate([j, k[:, 1:].ravel()])
        A = coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)).tocsr()
        A = A + A.T
        A.data[:] = 1.0
        # a leszakadt darabokat a legközelebbi pontjaikkal a fő darabhoz kötjük
        from scipy.sparse.csgraph import connected_components
        nc, lab = connected_components(A)
        if nc > 1:
            main = np.bincount(lab).argmax()
            tr = np.flatnonzero(lab == main)
            tree = cKDTree(self.V[tr])
            ei, ej = [], []
            for c in range(nc):
                if c == main:
                    continue
                m = np.flatnonzero(lab == c)
                dd, kk = tree.query(self.V[m])
                o = np.argsort(dd)[:8]
                ei.append(m[o]), ej.append(tr[kk[o]])
            ei, ej = np.concatenate(ei), np.concatenate(ej)
            B = coo_matrix((np.ones(len(ei)), (ei, ej)), shape=(n, n)).tocsr()
            A = A + B + B.T
            A.data[:] = 1.0
        return A

    def _harmonic(self, O, I):
        A = self.G.tocoo()
        w = 1 / np.maximum(np.linalg.norm(self.V[A.row] - self.V[A.col], axis=1), 0.3)
        W = coo_matrix((w, (A.row, A.col)), shape=A.shape).tocsr()
        L = diags(np.asarray(W.sum(1)).ravel()) - W
        free = ~(O | I)
        x = np.where(I, 1.0, 0.0)
        Lf = L[free]
        M = Lf[:, free]
        c0 = (O * 1.0) @ self.V / O.sum()
        c1 = (I * 1.0) @ self.V / I.sum()
        g = np.clip((self.V[free] - c0) @ (c1 - c0) / max(((c1 - c0) ** 2).sum(), 1e-6), 0, 1)
        y, _ = cg(M, -Lf[:, ~free] @ x[~free], x0=g, rtol=1e-6, maxiter=4000, M=diags(1 / M.diagonal()))
        x[free] = np.clip(y, 0, 1)
        return x

    def _trace(self, sign, stop):
        """Minden pontból a mező mentén a legmeredekebb szomszédon át a foltig."""
        A = self.G.tocoo()
        ds = sign * (self.s[A.col] - self.s[A.row]) / np.maximum(np.linalg.norm(self.V[A.row] - self.V[A.col], axis=1), 0.3)
        order = np.lexsort((ds, A.row))
        last = np.r_[np.flatnonzero(np.diff(A.row[order])), len(order) - 1]
        nxt = np.arange(len(self.V))
        r, c, d = A.row[order][last], A.col[order][last], ds[order][last]
        nxt[r[d > 0]] = c[d > 0]
        nxt[stop] = np.flatnonzero(stop)
        for _ in range(16):
            nxt = nxt[nxt]
        bad = ~stop[nxt]
        if bad.any():
            t = np.flatnonzero(stop)
            nxt[bad] = t[cKDTree(self.V[t]).query(self.V[bad])[1]]
        return nxt

    def _smooth(self, X, it=25):
        for _ in range(it):
            X = self.S @ X
        return X

    def _half_thickness(self):
        """A szemközti felszín távolsága befelé, durva mintavétellel (a vastagodás ehhez arányos)."""
        n = len(self.V)
        tree = cKDTree(self.V)
        best = np.full(n, 25.0)
        found = np.zeros(n, bool)
        for d in (2, 4, 7, 11, 16, 23, 32, 44):
            q = self.V - self.N * d
            dist, k = tree.query(q)
            opp = np.einsum("ij,ij->i", self.N[k], self.N) < -0.2
            hit = ~found & opp & (dist < max(2.5, d * 0.45))
            best[hit] = d / 2
            found |= hit
        return self._smooth(best[:, None], 40).ravel()

    @staticmethod
    def _gap(b, P):
        # csak a csont befoglaló dobozába eső pontok számítanak
        out, d, k = np.full(len(P), 40.0), np.full(len(P), np.inf), np.zeros(len(P), int)
        near = np.flatnonzero(((P > b.lo) & (P < b.hi)).all(1))
        if len(near):
            d[near], k[near] = b.tree.query(P[near], distance_upper_bound=40)
        ok = np.isfinite(d)
        out[ok] = np.einsum("ij,ij->i", P[ok] - b.V[k[ok]], b.N[k[ok]])
        return out, np.where(ok, k, 0), ok

    def pose(self, M):
        """M: {csontnév: 4x4}. Visszaadja az új pontokat."""
        def ends(ptr, b, names):
            P = self.V[ptr]
            out = P.copy()
            for i, nm in enumerate(names):
                m = b == i
                if m.any():
                    out[m] = apply(M[nm], P[m])
            return self._smooth(out)
        O = ends(self.po, self.bo, self.names[0])
        I = ends(self.pi, self.bi, self.names[1])
        A = I - O
        L = np.maximum(np.linalg.norm(A, axis=1), 1e-6)
        a = A / L[:, None]
        lo, hi = self.tendon
        T1, T2 = lo * self.L0, (1 - hi) * self.L0
        Lb0 = self.L0 - T1 - T2
        Lb = np.maximum(L - T1 - T2, 0.3 * Lb0)
        p, t = self.t * self.L0, self.t
        q = np.where(t < lo, p, np.where(t > hi, T1 + Lb + (p - T1 - Lb0), T1 + (p - T1) * Lb / np.maximum(Lb0, 1e-6)))
        r = rot_between_apply(self.a0, a, self.r)
        X = O + (q * L / (T1 + Lb + T2))[:, None] * a + r
        # vastagodás: az izomhas rövidülésével, a két vég felé elfogyva
        k = np.clip(np.sqrt(Lb0 / Lb), 0.8, 1.5) - 1
        prof = np.sin(np.pi * np.clip((self.s - lo) / max(hi - lo, 1e-6), 0, 1)) ** 0.7
        n = rot_between_apply(self.a0, a, self.N)
        X = X + n * (k * prof * self.half * self.bulge)[:, None]
        # a két végén az izom pontosan a csontjával mozog
        for w, b, names in ((np.maximum(1 - self.s, 1 - self.t), self.bo, self.names[0]), (np.maximum(self.s, self.t), self.bi, self.names[1])):
            w = np.clip((w - 1 + self.grip) / self.grip, 0, 1)
            w = self._smooth((w * w * (3 - 2 * w))[:, None], 3)
            Y = np.empty_like(X)
            for i, nm in enumerate(names):
                m = b == i
                if m.any():
                    Y[m] = apply(M[nm], self.V[m])
            X = X * (1 - w) + self._smooth(Y - self.V, 6) * w + self.V * w
        return self._collide(X, M)

    def _collide(self, X, M):
        for _ in range(2):
            push = np.zeros_like(X)
            for k, b in self.bones.items():
                Mi = np.linalg.inv(M[k])
                P = apply(Mi, X)
                gap, idx, ok = self._gap(b, P)
                want = np.minimum(np.maximum(self.rest_gap[k], -2), 1.5)
                m = ok & (gap < want) & (gap > -30)
                if m.any():
                    push[m] += (b.N[idx[m]] * (want - gap)[m, None]) @ M[k][:3, :3].T
            if not np.abs(push).any():
                break
            X = X + self._smooth(push, 4)
        return X
