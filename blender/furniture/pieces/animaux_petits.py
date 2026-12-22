"""Petites bêtes et leur décor : lapin, poissons, herbes d'aquarium, foin. (Aucun meuble ici : voir animaux_bacs.py.)"""
import math
from collections.abc import Callable
from typing import NamedTuple

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

from kit import linear
from pieces.animaux_betes import CORNEE, oreille, solide, yeux
from pieces.animaux_formes import Axe, Glaise, coiffe_axes, moire, ovale, rampe, ton, vers_local
from pieces.plantes import Feuillage

EAU = "lib_foliage"                                          # poissons, herbes, décor du bac : une seule matière blanche, teintée aux sommets, visible des deux côtés


# --------------------------------------------------------------------------- lapin

def lapin(k, budget=1300, robe="#b09579", clair="#f3ece0"):
    """Lapin de compagnie assis, 28 cm, tourné vers -Y. Rend son pelage, à ombrer en dernier."""
    g = Glaise(0.0030, sol=0.0)
    g.boule((0, 0.052, 0.074), (0.066, 0.082, 0.074), 0.02)                                                 # croupe
    g.membre([(0, 0.030, 0.078), (0, -0.050, 0.068)], [0.062, 0.049], 0.03)
    g.boule((0.045, 0.030, 0.048), (0.031, 0.056, 0.047), 0.010, (0, 0, 6), paire=True)                     # cuisses
    g.membre([(0, -0.055, 0.082), (0, -0.088, 0.108)], [0.042, 0.033], 0.02)                                # cou
    g.membre([(0.049, 0.030, 0.013), (0.050, -0.040, 0.0115)], [0.0145, 0.0125], 0.006, paire=True)         # pattes arrière, longues
    g.membre([(0.022, -0.066, 0.048), (0.0205, -0.088, 0.0120)], [0.0180, 0.0115], 0.008, paire=True)
    g.boule((0.0205, -0.100, 0.0095), (0.0122, 0.0175, 0.0095), 0.005, paire=True)
    g.boule((0, 0.138, 0.058), 0.0230, 0.004)                                                               # queue
    with g.repere((0, -0.110, 0.124), (7, 0, -16)) as m:
        g.boule((0, 0.006, 0.003), (0.0300, 0.0390, 0.0320), 0.012)
        g.boule((0.0150, -0.010, -0.0110), (0.0180, 0.0250, 0.0200), 0.010, paire=True)                     # joues
        g.membre([(0, -0.018, 0.004), (0, -0.041, -0.0070)], [0.0215, 0.0135], 0.010)
        g.boule((0.0066, -0.0460, -0.0120), (0.0092, 0.0098, 0.0088), 0.004, paire=True)                    # babines
    fond, blanc_, dos = ton(robe), ton(clair), [(0, -0.16, 0.16), (0, -0.07, 0.10), (0, 0.03, 0.08), (0, 0.10, 0.06), (0, 0.18, 0.01)]

    def couleur(P, N):
        q, bord = vers_local(P, m), 0.10 * moire(P, 0.014)
        blanc = np.maximum.reduce([ovale(q, (0, -0.050, -0.016), (0.019, 0.022, 0.016)), ovale(P, (0, -0.112, 0.066), (0.030, 0.036, 0.040)), ovale(P, (0, 0.150, 0.054), (0.03, 0.022, 0.028)),
                                   (0.026 - P[:, 2]) / 0.02]) + bord
        t = rampe(-0.05, 0.12, blanc)[:, None]
        return (fond * (0.93 + 0.09 * moire(P, 0.03) + 0.10 * rampe(0, 1, N[:, 2]))[:, None]) * (1 - t) + blanc_ * t
    o = g.peau(k, budget, couleur, mat="lib_fur", detail=[(m.translation, 0.055, 1.9)], coiffe=coiffe_axes([Axe(dos, 0.05, 0.05)], (m, 0.040)), jeter=lambda P: P[:, 2] < 0.003)
    with g.dans(m):
        yeux(k, g, 0.0225, 0.0085, (1, -0.44, 0.10), 0.0088, ("#4a2d1e", "#24140d"), pupille=(34, 36), ouvert=(46, -42), coin=58, saillie=0.38, mat="lib_fur", poil=robe)
        oreille(k, m, (0.0035, 0.0100, 0.0290), (0.0185, 0.0160, 0.0230), (0.0230, 0.0420, 0.1120), 0.0060, ep=0.0030, bombe=(0.0055, 0.0075), tons=(robe, "#8a7360"), mat="lib_fur")
        p = g.toucher((0, -0.12, -0.0070), (0, 1, 0))
        nez = Glaise(0.0008)
        with nez.dans(m):
            nez.boule((0.0022, p.y + 0.0012, p.z + 0.0006), (0.0028, 0.0024, 0.0018), 0.002, paire=True)
        solide(k, nez, 60, CORNEE, "#d49a90")
        g.trait(k, [(0, p.y, p.z - 0.002), (0, p.y, -0.0150)], 0.0005, "#8a6a5e", leve=0.4)
        brins = []
        for s in (-1, 1):
            for h, monte in ((-0.0100, 0.10), (-0.0140, -0.12)):
                q = g.toucher((s * 0.0125, -0.12, h), (0, 1, 0))
                brins.append([m @ (q + Vector((s * t, 0.25 * t, monte * t - 0.1 * t * t)) * 0.042) for t in (0, 0.5, 1)])
        k.strands(brins, (0.0004, 0.0001), CORNEE, 3, color="#f6f1e6")
    return o


# --------------------------------------------------------------------------- poissons (museau en x = 0, queue vers +x, plan xz)

class Espece(NamedTuple):
    long: float                                              # corps sans la queue (m)
    profil: tuple                                            # (x, dessus, dessous, demi-épaisseur), en parts de la longueur
    nageoires: tuple                                         # (pivot, contour…) : éventails de triangles dans le plan du poisson
    ton: Callable                                            # (x, h) → couleur ; h = -1 sous le ventre, 1 sur le dos
    voile: str                                               # nageoires
    oeil: tuple                                              # (x, z, rayon)


def _rouge(x, h):
    return "#f0641a" if h > 0.3 else "#fb8a2c" if h > -0.45 else "#ffc878"


def _scalaire(x, h):
    return "#2d2f33" if min(abs(x - 0.135), abs(x - 0.415), abs(x - 0.75)) < 0.052 else "#d9c27a" if h > 0.6 else "#e6e9e2"


def _neon(x, h):
    return "#33443d" if h > 0.55 else "#27b4e6" if h > -0.05 else "#e23a2c" if x > 0.42 else "#dfe6e2"


QUEUE_FOURCHUE = ((0.97, 0), (0.98, 0.06), (1.22, 0.27), (1.52, 0.35), (1.34, 0.12), (1.30, 0), (1.34, -0.12), (1.52, -0.35), (1.22, -0.27), (0.98, -0.06))
ROUGE = Espece(0.062, ((0, 0.02, -0.03, 0.018), (0.08, 0.10, -0.10, 0.070), (0.22, 0.205, -0.19, 0.130), (0.40, 0.265, -0.26, 0.158), (0.58, 0.240, -0.25, 0.140), (0.76, 0.150, -0.16, 0.085),
                       (0.92, 0.085, -0.085, 0.040), (1.0, 0.075, -0.075, 0.018)),
               (QUEUE_FOURCHUE, ((0.50, 0.20), (0.27, 0.235), (0.34, 0.43), (0.52, 0.42), (0.70, 0.29), (0.79, 0.13)), ((0.45, -0.21), (0.38, -0.24), (0.47, -0.42), (0.60, -0.25)),
                ((0.76, -0.13), (0.68, -0.19), (0.80, -0.34), (0.88, -0.10))), _rouge, "#ffa552", (0.135, 0.045, 0.036))
CORAIL = ROUGE._replace(long=0.036, voile="#f0b26a", ton=lambda x, h: "#e8542e" if h > -0.3 else "#f4a35c")
SCALAIRE = Espece(0.058, ((0, 0.03, -0.03, 0.020), (0.085, 0.13, -0.11, 0.050), (0.185, 0.235, -0.21, 0.072), (0.365, 0.350, -0.33, 0.085), (0.465, 0.365, -0.35, 0.082), (0.70, 0.250, -0.25, 0.055),
                          (0.80, 0.150, -0.15, 0.038), (1.0, 0.08, -0.08, 0.016)),
                  (((0.98, 0), (1.0, 0.07), (1.34, 0.27), (1.46, 0.24), (1.40, 0), (1.46, -0.24), (1.34, -0.27), (1.0, -0.07)), ((0.60, 0.25), (0.36, 0.34), (0.62, 0.86), (1.02, 1.16), (0.90, 0.55), (0.84, 0.12)),
                   ((0.60, -0.25), (0.36, -0.33), (0.62, -0.88), (1.00, -1.20), (0.90, -0.55), (0.84, -0.12)), ((0.33, -0.28), (0.30, -0.31), (0.46, -0.98), (0.37, -0.31))), _scalaire, "#cfd3cb", (0.125, 0.045, 0.040))
NEON = Espece(0.030, ((0, 0.02, -0.02, 0.020), (0.16, 0.12, -0.13, 0.070), (0.44, 0.150, -0.165, 0.080), (0.74, 0.105, -0.11, 0.050), (1.0, 0.045, -0.045, 0.014)),
              (((0.97, 0), (1.0, 0.045), (1.30, 0.20), (1.20, 0), (1.30, -0.20), (1.0, -0.045)), ((0.50, 0.13), (0.42, 0.14), (0.52, 0.29), (0.66, 0.11))), _neon, "#c6d8d6", (0.13, 0.02, 0.045))


def poisson(k, espece: Espece, at, cap=0.0, pique=0.0, courbe=0.10, taille=1.0, n=8):
    """Un poisson. cap = direction de la tête (degrés, 0 = vers -x) ; pique = tête baissée ; courbe = coup de queue."""
    m = Matrix.Translation(at) @ Euler((0, math.radians(-pique), math.radians(cap))).to_matrix().to_4x4() @ Matrix.Scale(espece.long * taille, 4) @ Matrix.Translation((-0.45, 0, 0))

    def onde(x):
        return courbe * (x - 0.25) * abs(x - 0.25)
    sommets, faces, tons = [], [], []

    def point(x, y, z):
        sommets.append(m @ Vector((x, y + onde(x), z)))
        return len(sommets) - 1

    def face(ids, couleur):
        faces.append(ids)
        tons.extend([(*linear(couleur), 1)] * len(ids))
    anneaux = []
    for x, haut, bas, ep in espece.profil:
        anneaux.append([point(x, ep * math.cos(a), (haut + bas) / 2 + (haut - bas) / 2 * math.sin(a)) for a in (math.tau * (j + 0.5) / n for j in range(n))])
    for (a, A), (b, B) in zip(zip(espece.profil, anneaux), zip(espece.profil[1:], anneaux[1:])):
        for j in range(n):
            h = math.sin(math.tau * (j + 1) / n)
            face([A[j], A[(j + 1) % n], B[(j + 1) % n], B[j]], espece.ton((a[0] + b[0]) / 2, h))
    face(anneaux[0][::-1], espece.ton(0, 0))
    for pivot, *contour in espece.nageoires:
        c, tour = point(pivot[0], 0, pivot[1]), [point(x, 0.02 * math.sin(9 * x + 5 * z), z) for x, z in contour]
        for p, q in zip(tour, tour[1:]):
            face([c, p, q], espece.voile)
    x, z, r = espece.oeil
    profil = list(zip(*espece.profil))
    ep, haut, bas = (np.interp(x, profil[0], profil[i]) for i in (3, 1, 2))
    y = ep * math.sqrt(max(0.0, 1 - ((z - (haut + bas) / 2) / ((haut - bas) / 2)) ** 2))
    for s in (-1, 1):
        for rayon, recul, couleur in ((r, 0.012, "#f2e7c4"), (0.62 * r, 0.022, "#17181a")):
            ids = [point(x + rayon * math.cos(a), s * (y + recul), z + rayon * math.sin(a)) for a in (math.tau * i / 6 for i in range(6))]
            face(ids if s < 0 else ids[::-1], couleur)
    me = bpy.data.meshes.new("poisson")
    me.from_pydata(sommets, [], faces)
    me.uv_layers.new(name="UVMap")
    o = k.add_mesh(me, EAU, name="poisson")
    me.attributes["tone"].data.foreach_set("color", np.array(tons, float).ravel())
    return o


# --------------------------------------------------------------------------- galets, herbes d'aquarium, foin

GALET = ((-0.25, 0.92), (0.30, 1.0), (0.78, 0.64))            # (hauteur, largeur) des étages d'une pierre, avant sa pointe arrondie


def galets(k, poses: list, mat: str, tons=("#ffffff", "#e6e6e6", "#d0d0d0", "#f4f4f4"), n=7):
    """Pierres roulées, lisses et irrégulières, en une seule peau. poses = [(centre, dessus, rayon), …]."""
    sommets, faces, couleurs = [], [], []
    for centre, dessus, r in poses:
        w = Vector(dessus).normalized()
        u = Matrix.Rotation(k.rng.uniform(0, math.tau), 3, w) @ w.orthogonal().normalized()
        v, c, base = w.cross(u), Vector(centre), len(sommets)
        a, b, h = r * k.rng.uniform(1.0, 1.25), r * k.rng.uniform(0.82, 1.0), r * k.rng.uniform(0.62, 0.82)
        for t, large in GALET:
            for i in range(n):
                q, angle = large * k.rng.uniform(0.93, 1.05), math.tau * i / n
                sommets.append(c + u * (a * q * math.cos(angle)) + v * (b * q * math.sin(angle)) + w * (h * t))
        sommets.append(c + w * h)
        for j in range(len(GALET)):
            for i in range(n):
                bas, suivant = base + j * n + i, base + j * n + (i + 1) % n
                faces.append([bas, suivant, suivant + n, bas + n] if j < len(GALET) - 1 else [bas, suivant, base + len(GALET) * n])
        couleurs += [(*linear(k.rng.choice(tons)), 1)] * (n * (4 * (len(GALET) - 1) + 3))
    me = bpy.data.meshes.new("galets")
    me.from_pydata(sommets, [], faces)
    uv = me.uv_layers.new(name="UVMap").data
    for boucle, coin in zip(me.loops, uv):
        coin.uv = sommets[boucle.vertex_index].xy
    o = k.add_mesh(me, mat, name="galets")
    me.attributes["tone"].data.foreach_set("color", np.array(couleurs, float).ravel())
    return o

def rubans(k, f: Feuillage, x, y, z, n, haut, large=0.011, vert="#3f7d3c", clair="#86b65a", ecart=0.018):
    """Vallisnérie : longues lames souples qui montent et se couchent près de la surface."""
    for i in range(n):
        a = 2.4 * i
        f.feuille((x + ecart * math.sqrt(i / n) * math.cos(a), y + ecart * math.sqrt(i / n) * math.sin(a), z), math.degrees(a) + k.rng.uniform(-30, 30), k.rng.uniform(80, 88),
                  haut * k.rng.uniform(0.7, 1.05), large, profil=lambda t: min(1.0, 6 * t + 0.35) * (1 - max(0.0, (t - 0.8) / 0.2) ** 2), vert=vert, clair=clair, n=6, travers=0,
                  tombe=k.rng.uniform(0.15, 0.5), creux=0, vrille=k.rng.uniform(-1.3, 1.3))


def touffe(k, f: Feuillage, x, y, z, tiges, haut, vert="#8f3b34", clair="#d0674f", long=0.030, ecart=0.022):
    """Plante à tiges et petites feuilles en étages (rotala, ludwigia)."""
    for i in range(tiges):
        a, h = 2.4 * i, haut * k.rng.uniform(0.65, 1.0)
        px, py = x + ecart * math.sqrt(i / tiges) * math.cos(a), y + ecart * math.sqrt(i / tiges) * math.sin(a)
        etages = max(3, round(h / 0.016))
        for j in range(etages):
            t = (j + 0.6) / etages
            for q in range(3):
                f.losange((px + 0.10 * h * t * t * math.cos(a), py + 0.10 * h * t * t * math.sin(a), z + h * t), 120 * q + 63 * j + 40 * i, 22 + 45 * t * t, long * (1.05 - 0.5 * t), long * 0.42, vert, clair)


def larges(k, f: Feuillage, x, y, z, n, long, vert="#2f6a3a", clair="#6fa552"):
    """Anubias : feuilles larges et arrondies en rosette."""
    for i in range(n):
        f.feuille((x, y, z), 137.5 * i, k.rng.uniform(35, 75), long * k.rng.uniform(0.75, 1.1), long * 0.44, vert=vert, clair=clair, n=5, tombe=0.8, creux=0.35)


def foin(k, x, y, z, rx, ry, n, haut=0.03, mat="lib_foliage", color="#d6bd78", long=0.10, r=0.0011):
    """Brins de foin en litière ou en brassée : ovale rx × ry, épaisseur haut."""
    lots = ([], [])
    for i in range(n):
        a, t, cap = 2.4 * i, math.sqrt((i + 0.5) / n), k.rng.uniform(0, math.tau)
        c = Vector((x + rx * t * math.cos(a), y + ry * t * math.sin(a), z + haut * (1 - 0.7 * t * t) * k.rng.uniform(0.35, 1)))
        d, monte, l = Vector((math.cos(cap), math.sin(cap), 0)), k.rng.uniform(-0.12, 0.22), long * k.rng.uniform(0.6, 1.2) / 2
        lots[i % 2].append([c - d * l + Vector((0, 0, -0.006)), c + Vector((0, 0, 0.006)), c + d * l + Vector((0, 0, monte * l))])
    for lot, q in zip(lots, (1.0, 0.82)):
        k.strands(lot, (r, r * 0.6), mat, 3, color="#" + "".join(f"{round(int(color[i:i + 2], 16) * q):02x}" for i in (1, 3, 5)))
