"""Pâte à modeler des animaux : des volumes fondus les uns dans les autres, puis une seule peau, légère et lisse. (Aucun meuble ici : voir animaux.py.)

`Glaise` reçoit des boules, des membres et des lames (oreilles). `peau` en tire le maillage, le taille le long des taches du pelage, colore, couche le poil dans
son sens et pose les vraies normales du volume : la lumière glisse sur l'animal au lieu d'accrocher les triangles. `ombrer`, tout à la fin, pose les ombres.
Un volume est décrit par la distance de chaque point à sa surface, négative dedans : fondre deux volumes, c'est mélanger leurs distances près du raccord.
"""
import math
from collections.abc import Callable
from contextlib import contextmanager
from itertools import product
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from kit import _hemisphere, linear, preview_material, smooth_path

BLOC = 8                                                     # mailles par côté d'un bloc : seuls les blocs que la peau traverse sont calculés


class Forme(NamedTuple):
    distance: Callable
    centre: np.ndarray                                       # boule qui l'enferme
    rayon: float
    fondu: float                                             # largeur du raccord avec ce qui est déjà là (m)
    creux: bool


# --------------------------------------------------------------------------- distances (P = tableau de points)

def fondre(a, b, k):
    """Le plus petit des deux, arrondi sur une largeur k."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def _boule(P, c, axes, r):
    q = (P - c) @ axes
    a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r ** 2, axis=1)
    return np.where(b > 1e-6, a * (a - 1) / np.maximum(b, 1e-6), -r.min())


def _troncon(P, a, b, ra, rb):
    """Cône à bouts ronds, de la boule (a, ra) à la boule (b, rb)."""
    ba, pa = b - a, P - a
    l2, rr = ba @ ba, ra - rb
    y = pa @ ba
    z = y - l2
    x2 = ((pa * l2 - y[:, None] * ba) ** 2).sum(1)
    y2, z2, a2 = y * y * l2, z * z * l2, l2 - rr * rr
    c = np.sign(rr) * rr * rr * x2
    corps = (np.sqrt(np.maximum(x2 * a2 / l2, 0)) + y * rr) / l2 - ra
    corps = np.where(np.sign(y) * a2 * y2 < c, np.sqrt(x2 + y2) / l2 - ra, corps)
    return np.where(np.sign(z) * a2 * z2 > c, np.sqrt(x2 + z2) / l2 - rb, corps)


def _chaine(P, points, rayons):
    return np.minimum.reduce([_troncon(P, a, b, ra, rb) for a, b, ra, rb in zip(points, points[1:], rayons, rayons[1:])])


def _lame(P, c, axes, points, rayons, ep, pli):
    q = (P - c) @ axes
    e = ep[0] + (ep[1] - ep[0]) * np.clip(q[:, 2] / points[-1][2], 0, 1)
    bord = _chaine(q * (1, 0, 1), points, rayons)
    return -fondre(-bord, e / 2 - np.abs(q[:, 1] - pli[0] * q[:, 0] ** 2 - pli[1] * q[:, 2] ** 2), 0.8 * e)


def placement(at=(0, 0, 0), rot=(0, 0, 0)):
    return Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


# --------------------------------------------------------------------------- couleurs (tableaux n × 3, linéaires)

def ton(couleur: str) -> np.ndarray:
    return np.array(linear(couleur))


def mele(a, b, t) -> np.ndarray:
    """De a (t = 0) à b (t = 1), point par point."""
    return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * np.clip(t, 0, 1)[:, None]


def rampe(a: float, b: float, x) -> np.ndarray:
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ovale(P, c, r) -> np.ndarray:
    """1 au centre d'une tache ovale, 0 sur son bord, négatif dehors."""
    return 1 - np.linalg.norm((P - np.array(c)) / np.array(r), axis=1)


def moire(P, taille: float, graine: float = 0.0) -> np.ndarray:
    """Ondulation irrégulière, entre -1 et 1 : bords de taches, rayures qui serpentent."""
    x, y, z = (P / taille + graine).T
    return (np.sin(x * 1.7 + 1.3 * np.sin(y * 1.1 + z * 0.7)) + np.sin(y * 1.9 + 1.2 * np.sin(z * 1.3 - x * 0.6)) + np.sin(z * 1.6 + 1.4 * np.sin(x * 0.9 + y))) / 3


def suivre(P, points):
    """Au plus près d'une ligne : abscisse (m), distance, point de la ligne et direction de celle-ci, adoucie aux angles."""
    Q = [np.array(p, float) for p in points]
    sens = [(b - a) / np.linalg.norm(b - a) for a, b in zip(Q, Q[1:])]
    noeuds = [sens[0], *[(a + b) / 2 for a, b in zip(sens, sens[1:])], sens[-1]]
    s, d, pied, dirs, fait = np.zeros(len(P)), np.full(len(P), 1e3), np.zeros((len(P), 3)), np.zeros((len(P), 3)), 0.0
    for i, (a, b) in enumerate(zip(Q, Q[1:])):
        long = np.linalg.norm(b - a)
        t = np.clip((P - a) @ (b - a) / long ** 2, 0, 1)
        q = a + t[:, None] * (b - a)
        e = np.linalg.norm(P - q, axis=1)
        m = e < d
        s[m], d[m], pied[m], dirs[m] = fait + t[m] * long, e[m], q[m], mele(noeuds[i], noeuds[i + 1], t[m])
        fait += long
    return s, d, pied, dirs / np.linalg.norm(dirs, axis=1, keepdims=True)


def tour(P, points, dos):
    """Abscisse le long d'une ligne et angle autour d'elle (radians, 0 du côté `dos`, pi à l'opposé). dos = direction, ou fonction des points de la ligne."""
    s, _, pied, d = suivre(P, points)
    D = dos(pied) if callable(dos) else np.array(dos, float)
    haut = D - (d * D).sum(1)[:, None] * d
    r = P - pied
    return s, np.arctan2(np.abs((r * np.cross(d, haut)).sum(1)), (r * haut).sum(1))


def vers_local(P, m):
    """Points du monde dans un repère rendu par `Glaise.repere`."""
    i = np.array(m.inverted())
    return P @ i[:3, :3].T + i[:3, 3]


# --------------------------------------------------------------------------- poil couché (U = sens du poil, comme le fil du bois)

def coiffe_droite(coins, nf):
    """De la tête vers la queue sur le dessus, vers le bas sur les côtés (animal tourné vers -Y)."""
    axe = (np.abs(nf) * (1, 1, 0.85)).argmax(1)[:, None]
    return np.stack([np.where(axe == 2, coins[..., 1], -coins[..., 2]), np.where(axe == 0, coins[..., 1], coins[..., 0])], -1)


class Axe(NamedTuple):
    """Ligne que suit le poil : l'échine, une patte, la queue. Prolongée au-delà du corps à ses deux bouts."""
    points: list
    portee: float                                            # épaisseur du corps autour d'elle : chaque triangle suit l'axe dont la peau est la plus proche
    rayon: float                                             # un tour complet mesure 2 pi × rayon sur l'image
    dos: tuple | Callable = (0, 0, 1)                        # côté où V = v0
    v0: float = 0.0


UNI = 0.125                                                  # V où le pelage tigré n'a pas de rayures


def coiffe_axes(axes, tete=None):
    """Poil couché le long de l'échine, des pattes et de la queue ; V s'écarte du dos des deux côtés. tete = (repère, rayon) : poil uni, du nez vers la nuque."""
    def coiffe(coins, nf):
        C = coins.mean(1)
        loin = [suivre(C, a.points)[1] - a.portee for a in axes]
        if tete:
            loin.append(np.linalg.norm(vers_local(C, tete[0]), axis=1) - tete[1])
        choix, uv = np.argmin(loin, 0), np.zeros(coins.shape[:2] + (2,))
        for i, a in enumerate(axes):
            m = choix == i
            s, angle = tour(coins[m].reshape(-1, 3), a.points, a.dos)
            uv[m] = np.stack([s, a.v0 + angle * a.rayon], -1).reshape(-1, 3, 2)
        if tete:
            m = choix == len(axes)
            q = vers_local(coins[m].reshape(-1, 3), tete[0]).reshape(-1, 3, 3)
            n = np.abs(nf[m] @ np.array(tete[0].to_3x3()))
            axe = (n * (1, 1, 0.8)).argmax(1)[:, None]
            uv[m] = np.stack([np.where(axe == 1, q[..., 2], q[..., 1]), UNI + np.where(axe == 0, q[..., 2], q[..., 0])], -1)
        return uv
    return coiffe


# --------------------------------------------------------------------------- maillage

def _filet(D, origine, pas):
    """Un point par maille que la surface traverse, une facette par arête traversée."""
    S = D < 0
    coins = [np.array(c) for c in product((0, 1), repeat=3)]
    somme = sum(S[c[0]:S.shape[0] - 1 + c[0], c[1]:S.shape[1] - 1 + c[1], c[2]:S.shape[2] - 1 + c[2]].astype(np.uint8) for c in coins)
    mailles = np.argwhere((somme > 0) & (somme < 8))
    numero = np.full(somme.shape, -1)
    numero[tuple(mailles.T)] = np.arange(len(mailles))
    P, n = np.zeros((len(mailles), 3)), np.zeros(len(mailles))
    for a, b in product(coins, coins):
        if (b - a).sum() != 1 or (b < a).any():
            continue
        da, db = D[tuple((mailles + a).T)], D[tuple((mailles + b).T)]
        m = (da < 0) != (db < 0)
        P[m] += a + (da[m] / (da[m] - db[m]))[:, None] * (b - a)
        n[m] += 1
    V = origine + (mailles + P / n[:, None]) * pas
    T = []
    for axe in range(3):
        eb, ec = np.eye(3, dtype=int)[(axe + 1) % 3], np.eye(3, dtype=int)[(axe + 2) % 3]
        avant, apres = np.delete(S, -1, axe), np.delete(S, 0, axe)
        J = np.argwhere(avant != apres)
        J = J[((J > 0) | (np.arange(3) == axe)).all(1) & (J < np.array(somme.shape)).all(1)]
        q = np.stack([numero[tuple((J - d).T)] for d in (0 * eb, eb, eb + ec, ec)], 1)
        q = np.where(avant[tuple(J.T)][:, None], q, q[:, ::-1])
        T += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return V, np.concatenate(T)


def _nettoyer(V, T):
    """Retire les triangles sans surface et les points inutiles."""
    aire = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    T = T[aire > 2e-9]
    garde, inverse = np.unique(T, return_inverse=True)
    return V[garde], inverse.reshape(-1, 3)


def _alleger(V, T, cible, detail=()):
    """Réduit à `cible` triangles. detail = [(centre, rayon, force)…] : zones gonflées le temps du calcul, donc gardées plus fines (la tête)."""
    def gonfler(P, sens):
        for c, r, f in detail if sens > 0 else reversed(detail):
            d = P - c
            rho = np.linalg.norm(d, axis=1)
            neuf = np.where(rho < r, rho * f, rho + (f - 1) * r) if sens > 0 else np.where(rho < r * f, rho / f, rho - (f - 1) * r)
            P = c + d * (neuf / np.maximum(rho, 1e-9))[:, None]
        return P
    detail = [(np.array(c), r, f) for c, r, f in detail]
    me = bpy.data.meshes.new("dense")
    me.from_pydata(gonfler(V, 1).tolist(), [], T.tolist())
    o = bpy.data.objects.new("dense", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("alleger", "DECIMATE")
    md.ratio, md.use_collapse_triangulate = min(1.0, cible / len(T)), True
    fin = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    fin.calc_loop_triangles()
    co, tri = np.empty(len(fin.vertices) * 3), np.empty(len(fin.loop_triangles) * 3, dtype=np.int32)
    fin.vertices.foreach_get("co", co)
    fin.loop_triangles.foreach_get("vertices", tri)
    bpy.data.objects.remove(o)
    for m in (me, fin):
        bpy.data.meshes.remove(m)
    return _nettoyer(gonfler(co.reshape(-1, 3), -1), tri.reshape(-1, 3).astype(int))


# --------------------------------------------------------------------------- la glaise

class Glaise:
    """pas = finesse du modelage (m) ; sol = hauteur où l'animal est aplati par son poids. Les points se donnent dans le repère courant (`repere`)."""

    def __init__(self, pas: float = 0.0028, sol: float | None = None):
        self.pas, self.sol = pas, sol
        self.m = Matrix.Identity(4)
        self.formes: list[Forme] = []

    # ---- modeler
    @contextmanager
    def repere(self, at=(0, 0, 0), rot=(0, 0, 0), taille=1.0):
        """Tout ce qui est modelé ici suit un repère déplacé, tourné, agrandi : la tête, une patte."""
        with self.dans(self.m @ placement(at, rot) @ Matrix.Scale(taille, 4)) as m:
            yield m

    @contextmanager
    def dans(self, m):
        """Reprend un repère déjà rendu par `repere` : poser des yeux une fois le corps entier modelé."""
        avant, self.m = self.m, m
        yield m
        self.m = avant

    @property
    def taille(self) -> float:
        return self.m.col[0].length

    def _cotes(self, paire):
        return [self.m, self.m @ Matrix.Diagonal((-1, 1, 1, 1))] if paire else [self.m]

    def boule(self, c, r, fondu=0.015, rot=(0, 0, 0), paire=False, creux=False):
        e = self.taille
        r = np.array([r] * 3 if isinstance(r, (int, float)) else r, float) * e
        for m in self._cotes(paire):
            t = m @ placement(c, rot)
            centre, axes = np.array(t.translation), np.array(t.to_3x3()) / e
            self.formes.append(Forme(lambda P, c=centre, a=axes: _boule(P, c, a, r), centre, float(r.max()), fondu * e, creux))

    def membre(self, points, rayons, fondu=0.012, paire=False, creux=False, lisse=None):
        """Suite de cônes à bouts ronds. lisse = pas (m) d'une ligne adoucie : une queue."""
        if lisse:
            fin = smooth_path(points, lisse)
            pos = np.array([min(range(len(fin)), key=lambda i: (fin[i] - Vector(p)).length) for p in points])
            points, rayons = fin, np.interp(range(len(fin)), pos, rayons)
        rayons = [r * self.taille for r in rayons]
        for m in self._cotes(paire):
            W = [np.array(m @ Vector(p)) for p in points]
            centre = np.mean(W, 0)
            rayon = max(np.linalg.norm(p - centre) + r for p, r in zip(W, rayons))
            self.formes.append(Forme(lambda P, W=W: _chaine(P, W, rayons), centre, rayon, fondu * self.taille, creux))

    def lame(self, contour, ep, at, rot=(0, 0, 0), pli=(0.0, 0.0), fondu=0.006, paire=False):
        """Feuille souple : contour = disques (x, z, r) de la base au bout, ep = épaisseur (base, bout), pli = courbure en travers et en long, vers +y."""
        e = self.taille
        points, rayons, ep, pli = [np.array((x, 0, z), float) * e for x, z, _ in contour], [r * e for *_, r in contour], [v * e for v in ep], [v / e for v in pli]
        large, long = max(abs(p[0]) + r for p, r in zip(points, rayons)), max(abs(p[2]) + r for p, r in zip(points, rayons))
        for m in self._cotes(paire):
            t = m @ placement(at, rot)
            c, axes = np.array(t.translation), np.array(t.to_3x3()) / e
            rayon = math.hypot(large, long) + abs(pli[0]) * large ** 2 + abs(pli[1]) * long ** 2 + max(ep)
            self.formes.append(Forme(lambda P, c=c, a=axes: _lame(P, c, a, points, rayons, ep, pli), c, rayon, fondu * e, False))

    # ---- mesurer (points du monde, sauf mention)
    def valeur(self, P) -> np.ndarray:
        D = np.full(len(P), 1e3)
        for f in self.formes:
            loin = np.linalg.norm(P - f.centre, axis=1) - f.rayon
            ici = loin < (f.fondu - D if f.creux else D + f.fondu)
            if ici.any():
                d = f.distance(P[ici])
                D[ici] = -fondre(-D[ici], d, f.fondu) if f.creux else fondre(D[ici], d, f.fondu)
        return D if self.sol is None else -fondre(-D, P[:, 2] - self.sol, 0.004)

    def pente(self, P, e=0.0006) -> np.ndarray:
        return np.stack([self.valeur(P + d) - self.valeur(P - d) for d in np.eye(3) * e], 1) / (2 * e)

    def normale(self, P) -> np.ndarray:
        g = self.pente(P)
        return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def coller(self, P, fois=2) -> np.ndarray:
        """Ramène des points voisins sur la peau."""
        P = np.asarray(P, float)
        for _ in range(fois):
            g = self.pente(P)
            P = P - np.clip(self.valeur(P), -0.006, 0.006)[:, None] * g / np.maximum((g * g).sum(1, keepdims=True), 0.2)
        return P

    def toucher(self, depart, vers) -> Vector:
        """Premier point de la peau rencontré en partant de `depart` dans la direction `vers` (repère courant)."""
        p, d = self.m @ Vector(depart), (self.m.to_3x3() @ Vector(vers)).normalized()
        for _ in range(200):
            v = self.valeur(np.array([p]))[0]
            if v < 1e-5:
                break
            p = p + d * min(max(v, 1e-5), 0.05) * 0.9
        return self.m.inverted() @ p

    def sortir(self, depart, vers) -> Vector:
        """Point où l'on quitte le corps en partant de l'intérieur (monde)."""
        p, d = Vector(depart), Vector(vers).normalized()
        for _ in range(200):
            v = -self.valeur(np.array([p]))[0]
            if v < 1e-5:
                break
            p = p + d * min(max(v, 1e-5), 0.05) * 0.9
        return p

    # ---- la peau
    def maille(self):
        lo = np.min([f.centre - f.rayon for f in self.formes if not f.creux], 0) - 3 * self.pas
        hi = np.max([f.centre + f.rayon for f in self.formes if not f.creux], 0) + 3 * self.pas
        if self.sol is not None:
            lo[2] = max(lo[2], self.sol - 3 * self.pas)
        cote = BLOC * self.pas
        n = np.ceil((hi - lo) / cote).astype(int)
        blocs = np.argwhere(np.ones(n, bool))
        d = self.valeur(lo + (blocs + 0.5) * cote)
        D = np.where(d < 0, -1.0, 1.0).reshape(n)
        for axe in range(3):
            D = np.repeat(D, BLOC, axe)
        actifs = blocs[np.abs(d) < cote * 1.1 + 0.004]
        noeuds = (actifs[:, None] * BLOC + np.argwhere(np.ones((BLOC,) * 3, bool))).reshape(-1, 3)
        D[tuple(noeuds.T)] = self.valeur(lo + noeuds * self.pas)
        return _filet(D, lo, self.pas)

    def tailler(self, V, T, bord, colle=0.2):
        """Coupe les triangles le long de la ligne bord(P) = 0. Un point presque dessus y glisse : pas d'éclats."""
        f = bord(V)
        aretes = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
        a, b = aretes[f[aretes[:, 0]] * f[aretes[:, 1]] < 0].T
        t = f[a] / (f[a] - f[b])
        glisse: dict[int, tuple] = {}
        for i, j, s in [*zip(a, b, t), *zip(b, a, 1 - t)]:
            if s < colle and s < glisse.get(i, (1,))[0]:
                glisse[i] = (s, j)
        V = V.copy()
        if glisse:
            i, (s, j) = np.array(list(glisse)), np.array(list(glisse.values())).T
            V[i] = self.coller(V[i] + s[:, None] * (V[j.astype(int)] - V[i]))
            f[i] = 0
        coupe = f[a] * f[b] < 0
        a, b = a[coupe], b[coupe]
        t = f[a] / (f[a] - f[b])
        milieu = {(i, j): len(V) + n for n, (i, j) in enumerate(zip(a.tolist(), b.tolist()))}
        if len(a):
            V = np.concatenate([V, self.coller(V[a] + t[:, None] * (V[b] - V[a]))])
        sortie = []
        for tri in T.tolist():
            m = [milieu.get((min(i, j), max(i, j))) for i, j in zip(tri, tri[1:] + tri[:1])]
            if m == [None] * 3:
                sortie.append(tri)
                continue
            r = next(r for r in range(3) if m[r] is not None and m[r - 1] is not None or m.count(None) == 2 and m[r] is not None)
            (i, j, l), (p, _, q) = tri[r:] + tri[:r], m[r:] + m[:r]
            sortie += [[i, p, q], [p, j, l], [p, l, q]] if q is not None else [[i, p, l], [p, j, l]]
        return _nettoyer(V, np.array(sortie))

    def peau(self, k, budget, couleur, clair=None, blanc=None, coupes=(), jeter=None, detail=(), coiffe=coiffe_droite, mat="tint_fur", fixe="lib_fur"):
        """Pelage d'une pièce. couleur(P, N) = ton des poils teintés ; blanc(P) > 0 = taches dans la matière `fixe`, de ton clair(P, N) ;
        coupes = autres lignes nettes (marques) ; jeter(P) = parties cachées à retirer ; detail : voir _alleger."""
        V, T = self.maille()
        if jeter is not None:
            T = T[~jeter(V[T].mean(1))]
        V, T = _alleger(*_nettoyer(self.coller(V), T), budget, detail)
        V = self.coller(V)
        for bord in ([blanc] if blanc else []) + list(coupes):
            V, T = self.tailler(V, T, bord)
        N, C = self.normale(V), V[T].mean(1)
        nf = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        nf /= np.linalg.norm(nf, axis=1, keepdims=True)
        coins, nc = (V[T] * 0.96 + C[:, None] * 0.04).reshape(-1, 3), N[T].reshape(-1, 3)      # juste en dedans : chaque côté d'un bord garde son ton
        tons = np.ones((len(coins), 4))
        tons[:, :3] = couleur(coins, nc)
        tache = blanc(C) > 0 if blanc else np.zeros(len(T), bool)
        if tache.any():
            m = np.repeat(tache, 3)
            tons[m, :3] = clair(coins[m], nc[m]) if clair else 1.0
        me = bpy.data.meshes.new("pelage")
        me.from_pydata(V.tolist(), [], T.tolist())
        uv = np.where(tache[:, None, None], coiffe_droite(V[T], nf), coiffe(V[T], nf))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        o = k.add_mesh(me, mat, name="pelage")
        me.attributes["tone"].data.foreach_set("color", np.clip(tons, 0, 1).ravel())
        if tache.any():
            me.materials.append(preview_material(fixe, k.tint))
            me.polygons.foreach_set("material_index", tache.astype(np.int32))
        return k.halo(o, N)

    def trait(self, k, points, r, couleur, mat="lib_fur", leve=0.15, pas=0.003, bouts=0.35, seg=4):
        """Trait fin posé sur la peau, qui la suit : paupière close, bouche, doigts d'une patte. bouts = finesse des extrémités."""
        r *= self.taille
        P = self.coller([self.m @ Vector(p) for p in smooth_path(points, pas)], 3)
        P = P + self.normale(P) * r * leve
        n = len(P) - 1
        return k.tube([Vector(p) for p in P], [r * (bouts + (1 - bouts) * math.sin(math.pi * i / n) ** 0.6) for i in range(n + 1)], mat, seg=seg, color=couleur)


# --------------------------------------------------------------------------- ombres

def ombrer(k, *peaux, force=0.85, pres=0.07, loin=0.42):
    """Ombres de coin des pelages (leurs normales imposées les privent de celles de l'assemblage) : même calcul, tout le meuble compris. À appeler en dernier."""
    points, faces = [], []
    for o in k.parts:
        noms = [m.name.partition("_")[2] for m in o.data.materials]
        n = len(points)
        points += [o.matrix_world @ v.co for v in o.data.vertices]
        faces += [[n + i for i in p.vertices] for p in o.data.polygons if noms[p.material_index] not in k.sheer]
    arbre, dirs = BVHTree.FromPolygons(points, faces), _hemisphere()
    for o in peaux:
        me, tour = o.data, o.matrix_world.to_3x3()
        N = np.zeros((len(me.vertices), 3))
        for boucle, n in zip(me.loops, me.corner_normals):
            N[boucle.vertex_index] = n.vector
        jour = np.ones(len(N))
        for i, v in enumerate(me.vertices):
            n = (tour @ Vector(N[i])).normalized()
            t = n.orthogonal().normalized()
            b, depart, perte = n.cross(t), o.matrix_world @ v.co + n * 0.004, 0.0
            for d in dirs:
                rayon = t * d.x + b * d.y + n * d.z
                _, hn, _, dist = arbre.ray_cast(depart, rayon, loin)
                if dist is not None and not (dist < 0.02 and hn.dot(rayon) > 0):
                    perte += 0.55 * max(0.0, 1 - dist / pres) + 0.45 * (1 - dist / loin)
            jour[i] = 1 - perte / len(dirs)
        E = np.array([e.vertices[:] for e in me.edges])
        for _ in range(2):
            somme, n = np.zeros(len(N)), np.zeros(len(N))
            for a, b in ((0, 1), (1, 0)):
                np.add.at(somme, E[:, a], jour[E[:, b]])
                np.add.at(n, E[:, a], 1)
            jour = 0.5 * jour + 0.5 * somme / np.maximum(n, 1)
        tons, coin = np.empty(len(me.loops) * 4), np.empty(len(me.loops), dtype=np.int32)
        me.attributes["tone"].data.foreach_get("color", tons)
        me.loops.foreach_get("vertex_index", coin)
        tons = tons.reshape(-1, 4)
        tons[:, :3] *= (1 - force * (1 - np.clip(jour, 0, 1)))[coin][:, None]
        me.attributes["tone"].data.foreach_set("color", tons.ravel())
