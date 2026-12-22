"""Le chien : tête aux oreilles tombantes, corps assis ou couché en rond, robe à manteau foncé et poitrail blanc, collier. (Aucun meuble ici : voir animaux.py.)

Chien moyen, 60 cm assis. La tête est modelée tournée vers -Y, autour du milieu du crâne, comme celle du chat (animaux_betes.py).
"""
import math

import numpy as np
from mathutils import Matrix, Vector

from kit import smooth_path
from pieces.animaux_betes import CORNEE, MIROIR, clos, dehors, en_rond, nappe, solide, yeux
from pieces.animaux_formes import Axe, Glaise, coiffe_axes, moire, ovale, rampe, suivre, tour, vers_local

MANTEAU = np.array((0.42, 0.35, 0.31))                       # part de la teinte sur le dos et les oreilles
GRIFFE = "#3a302a"


def doigts(g: Glaise, x, y, z=0.0125, ecart=0.0155, r=(0.0094, 0.0140, 0.0118), paire=True):
    """Quatre doigts au bout d'une patte tournée vers -Y."""
    for u in (-1, -0.36, 0.36, 1):
        g.boule((x + u * ecart, y + abs(u) ** 1.5 * 0.009, z), r, 0.004, (0, 0, -9 * u), paire=paire)


def griffes(k, pattes, z=0.010, ecart=0.0155, avance=0.0125):
    brins = [[(x + u * ecart, y + abs(u) ** 1.5 * 0.009 - avance, z), (x + u * ecart, y + abs(u) ** 1.5 * 0.009 - avance - 0.0065, z - 0.0055)] for x, y in pattes for u in (-1, -0.36, 0.36, 1)]
    k.strands([[Vector(p) for p in b] for b in brins], (0.0030, 0.0010), "lib_fur", 4, color=GRIFFE, caps=True)


def tete_chien(g: Glaise, at, rot=(0, 0, 0), taille=1.0) -> Matrix:
    with g.repere(at, rot, taille) as m:
        g.boule((0, 0.004, 0.006), (0.0590, 0.0680, 0.0590), 0.02)                                          # crâne
        g.boule((0.0330, -0.014, -0.016), (0.0260, 0.0380, 0.0300), 0.018, paire=True)                      # joues
        g.membre([(0, -0.040, 0.002), (0, -0.086, -0.012), (0, -0.128, -0.0165)], [0.0350, 0.0265, 0.0215], 0.016)     # museau
        g.boule((0.0145, -0.112, -0.0300), (0.0165, 0.0290, 0.0190), 0.008, (0, 0, -5), paire=True)         # babines
        g.boule((0.0200, -0.070, -0.0320), (0.0170, 0.0340, 0.0190), 0.012, (0, 0, -9), paire=True)
        g.membre([(0, -0.025, -0.036), (0, -0.112, -0.0500)], [0.0280, 0.0120], 0.007)                      # mâchoire
        g.boule((0.0270, -0.046, 0.0240), (0.0170, 0.0140, 0.0105), 0.014, (0, 0, 16), paire=True)          # arcades
        g.boule((0, -0.066, 0.0420), (0.0060, 0.0260, 0.0120), 0.016, creux=True)                           # sillon du front
        g.membre([(0.0400, 0.018, 0.0360), (0.0600, 0.012, 0.0320)], [0.0150, 0.0110], 0.012, paire=True)   # pli des oreilles
        g.lame([(0, 0, 0.0190), (0.0050, -0.032, 0.0300), (0.0040, -0.072, 0.0300), (-0.0060, -0.108, 0.0165)], (0.0125, 0.0065), (0.0650, 0.0080, 0.0320), (-5, 14, 60),
               pli=(6.0, 0.7), fondu=0.006, paire=True)
    return m


def visage_chien(k, g: Glaise, m: Matrix, eveille=True, truffe="#2a2321", iris=("#7a4f2b", "#321d11"), mat="tint_fur", poil="#ffffff"):
    """Yeux, truffe et bouche, une fois tout le corps modelé. poil = ton autour des yeux."""
    with g.dans(m):
        if eveille:
            yeux(k, g, 0.0300, 0.0095, (0.44, -1, 0.10), 0.0140, iris, pupille=(27, 29), ouvert=(38, -32), coin=54, bascule=-6, mat=mat, poil=poil)
        else:
            clos(k, g, 0.0300, 0.0060, (0.50, -1, 0.10), 0.0125, 0.0042, r=0.0014, bascule=-0.12)
        p = g.toucher((0, -0.24, -0.0100), (0, 1, 0))
        nez = Glaise(0.0011)
        with nez.dans(m):
            nez.boule((0.0062, p.y + 0.0035, p.z + 0.0030), (0.0092, 0.0088, 0.0078), 0.006, paire=True)
            nez.boule((0, p.y + 0.0022, p.z - 0.0048), (0.0062, 0.0070, 0.0062), 0.006)
            nez.boule((0.0082, p.y - 0.0050, p.z + 0.0006), (0.0029, 0.0042, 0.0026), 0.002, (0, 20, 0), paire=True, creux=True)
        solide(k, nez, 200, CORNEE, truffe)
        g.trait(k, [(0, p.y + 0.002, p.z - 0.010), (0, p.y + 0.004, -0.036)], 0.0009, "#3c2c26", leve=0.35)
        for s in (-1, 1):
            g.trait(k, [(0, p.y + 0.004, -0.036), (s * 0.010, -0.136, -0.0445), (s * 0.022, -0.110, -0.0475), (s * 0.031, -0.076, -0.0455), (s * 0.036, -0.048, -0.0370)], 0.0011, "#3c2c26",
                    leve=0.35, pas=0.006)


def collier(k, g: Glaise, bas, haut, large=0.020, ep=0.0034, couleur="#a93c2e", mat="lib_accent", n=30):
    """Bande qui épouse le cou, perpendiculaire à l'axe bas → haut (monde), boucle et médaille devant."""
    A, B = Vector(bas), Vector(haut)
    axe, c = (B - A).normalized(), (A + B) / 2
    devant = Vector((0, -1, 0)) - axe * axe.dot(Vector((0, -1, 0)))
    devant.normalize()
    cote = axe.cross(devant)
    dirs = [devant * math.cos(math.tau * i / n) + cote * math.sin(math.tau * i / n) for i in range(n)]
    r = np.array([[(g.sortir(c + axe * h, d) - c - axe * h).length for d in dirs] for h in (-large / 2, large / 2)])
    r = np.maximum(np.maximum(r, (r + np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 3), (np.roll(r, 1, 1) + np.roll(r, -1, 1)) / 2) + 0.0015
    rangs = [[c + axe * s * large / 2 + d * (r[j][i] + e) for i, d in enumerate(dirs)] for j, s, e in ((0, -1, -0.002), (0, -1, ep), (1, 1, ep), (1, 1, -0.002))]
    o = nappe(k, rangs, [(couleur, couleur)] * 3, mat, ferme=True)
    k.halo(o, [d * 0.9 + axe * 0.45 * s for s in (-1, -1, 1, 1) for d in dirs])             # bords arrondis, pas d'ombre de contact sur la bande
    p = c - axe * (large / 2 + 0.004) + devant * (r[0][0] + ep)
    k.tube([p + cote * 0.007 * math.cos(a) + axe * 0.007 * math.sin(a) for a in (math.tau * i / 10 for i in range(10))], 0.0012, "lib_brass", seg=4, closed=True)
    q = p - Vector((0, 0, 0.018)) + devant * 0.006
    k.cyl(0.0125, 0.0125, 0.0018, (q.x, q.y, q.z), "lib_brass", seg=18, bevel=0.0004, rot=(90, 0, math.degrees(math.atan2(devant.x, -devant.y))))


def museau_blanc(P, m):
    """Museau et liste du front (> 0 dedans)."""
    q = vers_local(P, m)
    return np.maximum(ovale(q, (0, -0.125, -0.030), (0.044, 0.058, 0.042)), ovale(q, (0, -0.070, 0.028), (0.0120, 0.074, 0.048))) + 0.05 * moire(P, 0.022)


def oreilles_foncees(P, m):
    q = vers_local(P, m)
    return rampe(0.046, 0.054, np.abs(q[:, 0])) * rampe(-0.056, -0.046, q[:, 1]) * (np.linalg.norm(q, axis=1) < 0.135)


# --------------------------------------------------------------------------- assis

PATTE = [(0.0630, -0.044, 0.285), (0.0600, -0.048, 0.195), (0.0560, -0.072, 0.080), (0.0560, -0.082, 0.036)]
ECHINE = [(0, -0.145, 0.640), (0, -0.070, 0.490), (0, -0.012, 0.390), (0, 0.055, 0.300), (0, 0.125, 0.190), (0, 0.180, 0.100), (0, 0.240, 0.040), (0, 0.360, -0.030)]
QUEUE = [(0, 0.225, 0.050), (-0.055, 0.272, 0.032), (-0.130, 0.262, 0.027), (-0.188, 0.205, 0.024), (-0.208, 0.130, 0.020)]


def chien_assis_corps(g: Glaise, tete=((-0.004, -0.098, 0.530), (3, 11, -15))) -> Matrix:
    """Chien assis, tête un peu penchée, queue ramenée sur le côté."""
    g.boule((0, 0.135, 0.118), (0.092, 0.115, 0.108), 0.03)                                                 # bassin
    g.membre([(0, 0.125, 0.170), (0, 0.045, 0.262), (0, -0.028, 0.335)], [0.092, 0.084, 0.080], 0.05)       # tronc
    g.boule((0, -0.052, 0.312), (0.077, 0.078, 0.108), 0.03)                                                # cage
    g.boule((0, -0.108, 0.330), (0.044, 0.042, 0.070), 0.03)                                                # poitrail
    g.boule((0.0640, -0.040, 0.310), (0.0340, 0.058, 0.088), 0.025, (12, 0, 0), paire=True)                 # épaules
    g.membre([(0, -0.018, 0.375), (0, -0.068, 0.470)], [0.0740, 0.0570], 0.035)                             # cou
    g.boule((0.0820, 0.085, 0.106), (0.0460, 0.112, 0.092), 0.018, (14, 0, 8), paire=True)                  # cuisses
    g.membre([(0.0920, 0.140, 0.026), (0.1040, 0.030, 0.024), (0.1040, -0.034, 0.021)], [0.0260, 0.0225, 0.0215], 0.012, paire=True)
    g.boule((0.1040, -0.050, 0.0190), (0.0235, 0.0340, 0.0180), 0.008, paire=True)
    g.membre(PATTE, [0.0410, 0.0305, 0.0215, 0.0215], 0.014, paire=True)
    g.boule((0.0560, -0.104, 0.0200), (0.0240, 0.0330, 0.0195), 0.010, paire=True)
    doigts(g, 0.0560, -0.128)
    doigts(g, 0.1040, -0.076)
    g.membre(QUEUE, [0.0290, 0.0270, 0.0265, 0.0230, 0.0120], 0.012, lisse=0.02)
    return tete_chien(g, *tete)


def robe_chien_assis(g: Glaise, m: Matrix) -> dict:
    queue = smooth_path(QUEUE, 0.02)
    patte = [(0.0660, -0.040, 0.370), *PATTE, (0.0560, -0.170, 0.004)]
    pied = [(0.0950, 0.180, 0.020), (0.1040, 0.030, 0.022), (0.1040, -0.130, 0.010)]

    def blanc(P):
        (x, y, z), bord = P.T, moire(P, 0.022)
        x = np.abs(x)
        poitrail = np.maximum(ovale(P, (0, -0.155, 0.325), (0.060, 0.092, 0.135)), ovale(P, (0, -0.140, 0.440), (0.050, 0.080, 0.090))) + 0.08 * bord - 3 * oreilles_foncees(P, m)
        gants = np.minimum((0.100 + 0.010 * bord - z) / 0.08, np.minimum((-0.036 - y) / 0.04, (0.0805 - x) / 0.03))
        chaussons = np.minimum((0.046 - z) / 0.04, np.minimum((-0.018 + 0.006 * bord - y) / 0.04, (x - 0.0805) / 0.03))
        s, d = suivre(P, queue)[:2]
        return np.maximum.reduce([museau_blanc(P, m), poitrail, gants, chaussons, np.minimum((s - 0.265 + 0.010 * bord) / 0.06, (0.034 - d) / 0.01)])

    def couleur(P, N):
        s, angle = tour(P, ECHINE, (0, 1, 0.6))
        bord = moire(P, 0.040)
        manteau = rampe(1.18, 0.80, angle + 0.22 * bord) * rampe(0.10, 0.20, s) * rampe(0.145, 0.175, np.linalg.norm(vers_local(P, m) - (0, -0.075, 0), axis=1))
        fonce = np.maximum(manteau, 0.92 * oreilles_foncees(P, m))
        return (0.95 + 0.05 * moire(P, 0.06))[:, None] * (1 - fonce[:, None] * (1 - MANTEAU))
    axes = [Axe(ECHINE, 0.085, 0.080, (0, 1, 0.6)), Axe([*queue, Vector((-0.200, 0.060, 0.016))], 0.025, 0.026)]
    for ligne in (patte, pied):
        axes += [Axe(ligne, 0.022, 0.022, (0, -1, 0.2)), Axe([Vector(p) @ MIROIR.to_3x3() for p in ligne], 0.022, 0.022, (0, -1, 0.2))]
    return dict(couleur=couleur, blanc=blanc, coiffe=coiffe_axes(axes, (m, 0.070)), detail=[(Vector(m.translation) + Vector((0, -0.04, 0)), 0.150, 1.7)])


# --------------------------------------------------------------------------- couché en rond

ROND = [(214, 0.112, 0.060, 0.062), (184, 0.120, 0.069, 0.073), (140, 0.126, 0.076, 0.078), (95, 0.128, 0.081, 0.082), (50, 0.127, 0.083, 0.083), (8, 0.122, 0.081, 0.078),
        (-26, 0.122, 0.078, 0.067), (-54, 0.128, 0.083, 0.053)]
QUEUE_RONDE = [(206, 0.160, 0.040), (226, 0.190, 0.030), (248, 0.206, 0.026), (270, 0.208, 0.025), (291, 0.198, 0.022)]
PATTE_RONDE = [(-30, 0.165, 0.030), (-62, 0.184, 0.024), (-84, 0.186, 0.019)]
TAILLE_COUCHE = 0.86


def chien_rond_corps(g: Glaise, tete=((0.012, -0.136, 0.088), (9, 9, -66))) -> Matrix:
    """Chien endormi en boule, museau sur les pattes, queue ramenée devant."""
    g.membre(en_rond([p[:3] for p in ROND]), [p[3] for p in ROND], 0.03, lisse=0.03)
    g.boule((0.005, 0, 0.048), (0.100, 0.092, 0.046), 0.04)                                                 # ventre et pattes repliées
    x, y, _ = en_rond([(210, 0.134, 0)])[0]
    g.boule((x, y, 0.060), (0.078, 0.050, 0.058), 0.010, (0, 0, 300))                                       # cuisse
    g.membre(en_rond(PATTE_RONDE), [0.0230, 0.0195, 0.0190], 0.012)
    g.membre(en_rond([(226, 0.165, 0.024), (250, 0.172, 0.020)]), [0.0230, 0.0200], 0.010)
    g.membre(en_rond(QUEUE_RONDE), [0.0270, 0.0260, 0.0250, 0.0220, 0.0120], 0.010, lisse=0.02)
    return tete_chien(g, *tete, TAILLE_COUCHE)


def robe_chien_rond(g: Glaise, m: Matrix) -> dict:
    queue, echine = smooth_path(en_rond(QUEUE_RONDE), 0.02), smooth_path(en_rond([(240, 0.100, 0.050), *[p[:3] for p in ROND]]), 0.03)
    patte = en_rond([(-14, 0.150, 0.036), *PATTE_RONDE, (-100, 0.188, 0.016)])

    def blanc(P):
        bord = moire(P, 0.022)
        s, d = suivre(P, patte)[:2]
        t, e = suivre(P, queue)[:2]
        gant = np.minimum((s - 0.140 + 0.008 * bord) / 0.05, (0.026 - d) / 0.008) - 1.5 * rampe(0.034, 0.028, e)
        return np.maximum.reduce([museau_blanc(P, m), gant, np.minimum((t - 0.236 + 0.010 * bord) / 0.06, (0.034 - e) / 0.01)])

    def couleur(P, N):
        s, angle = tour(P, echine, dehors)
        tete = np.linalg.norm((vers_local(P, m) - (0, -0.060, 0)) * TAILLE_COUCHE, axis=1)
        manteau = rampe(1.05, 0.68, angle + 0.22 * moire(P, 0.040)) * rampe(0.05, 0.12, s) * rampe(0.105, 0.130, tete)
        fonce = np.maximum(manteau, 0.92 * oreilles_foncees(P, m))
        return (0.95 + 0.05 * moire(P, 0.06))[:, None] * (1 - fonce[:, None] * (1 - MANTEAU))
    axes = [Axe(echine, 0.080, 0.075, dehors), Axe([*queue, *[Vector(p) for p in en_rond([(308, 0.19, 0.018)])]], 0.024, 0.026), Axe(patte, 0.020, 0.020)]
    return dict(couleur=couleur, blanc=blanc, coiffe=coiffe_axes(axes, (m, 0.062)), detail=[(Vector(m.translation) + m.to_3x3() @ Vector((0, -0.04, 0)), 0.125, 1.7)],
                jeter=lambda P: P[:, 2] < 0.004)
