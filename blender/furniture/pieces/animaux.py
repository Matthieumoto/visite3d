"""Animaux de la maison et leurs affaires : chats et chiens, paniers, coussins, gamelles, griffoirs.

Les bêtes sont modelées dans animaux_betes.py et animaux_chien.py ; elles se teintent par leur pelage. Aquarium, bocal et cage : animaux_bacs.py.
"""
import math

import numpy as np
from mathutils import Vector

from kit import at_z, ellipse, piece, rounded_rect, smooth_path
from pieces.animaux_betes import chat_assis_corps, chat_rond_corps, marques_chat, robe_chat_assis, robe_chat_rond, visage_chat
from pieces.animaux_chien import chien_assis_corps, chien_rond_corps, collier, griffes, robe_chien_assis, robe_chien_rond, visage_chien
from pieces.animaux_formes import Glaise, ombrer, ton
from pieces.rangements import BOIS
from pieces.salon import galette, semis

CHATS = [("roux", "Roux", "#e09a55"), ("gris", "Gris", "#a3a5a8"), ("creme", "Crème", "#ecdcc0"), ("noir", "Noir", "#35302e")]
CHIENS = [("fauve", "Fauve", "#cf9458"), ("chocolat", "Chocolat", "#7a4d30"), ("creme", "Crème", "#e8d6b7"), ("noir", "Noir", "#322d2b")]


def poil_blanc(P, N):
    """Blanc un peu crème des taches."""
    return np.tile(ton("#f7f1e8"), (len(P), 1))


# --------------------------------------------------------------------------- bêtes prêtes à poser (origine : sol, z = 0)

def chat_endormi(k, budget=2900, mat="tint_tabby"):
    """Chat tigré en rond. Rend son pelage, à ombrer en dernier."""
    g = Glaise(0.0026, sol=0.0)
    m = chat_rond_corps(g)
    o = g.peau(k, budget, clair=poil_blanc, **{**robe_chat_rond(g, m), "mat": mat})
    visage_chat(k, g, m, eveille=False, mat=mat, moustaches=0.034)
    marques_chat(k, g, m, mat)
    return o


def chien_endormi(k, budget=3300):
    g = Glaise(0.0038, sol=0.0)
    m = chien_rond_corps(g)
    o = g.peau(k, budget, clair=poil_blanc, **robe_chien_rond(g, m))
    visage_chien(k, g, m, eveille=False)
    return o


# --------------------------------------------------------------------------- couchages

def jonc(k, r, a, haut, de, vers, mat, color=None, creux=lambda t: 0.0, n=48, m=7, bosses=0.004):
    """Part du bourrelet d'un panier rond : section ovale (demi-largeur a) de rayon moyen r, de l'angle `de` à `vers` (degrés, 0 = dehors, 90 = dessus).
    creux(t) = abaissement du bord à l'angle t (radians) : l'entrée."""
    def point(f, t):
        c, s, h = math.cos(f), math.sin(f), haut - creux(t)
        x = r + a * math.copysign(abs(c) ** 0.8, c)
        return x * math.cos(t), x * math.sin(t), h / 2 + h / 2 * math.copysign(abs(s) ** 0.8, s)
    rangs = [[point(math.radians(de + (vers - de) * i / m), math.tau * j / n) for j in range(n)] for i in range(m + 1)]
    return k.rumple(k.loft(rangs, mat, caps=(False, False), soft=True, color=color), bosses, 0.11), rangs


@piece("panier_chien", "Chien dans son panier", "leisure", "decor", variants=CHIENS, budget=6400,
       tags=["animal", "chien", "panier", "couchage", "coussin", "dodo", "sieste", "compagnie", "salon", "chambre", "entrée"])
def panier_chien(k):
    def entree(t):
        d = (t - math.radians(248) + math.pi) % math.tau - math.pi
        return 0.055 * math.exp(-(d / 0.62) ** 2)
    _, bas = jonc(k, 0.300, 0.070, 0.146, -78, 96, "lib_linen", "#a9a196", entree)
    jonc(k, 0.300, 0.070, 0.146, 96, 232, "lib_boucle", None, entree)
    k.tube(bas[-1], 0.0050, "lib_linen", seg=5, closed=True, color="#8d857a")
    galette(k, ellipse(0.50, 0.50, 26), 0.006, 0.064, "lib_boucle", r=0.03, creme=0.010, passepoil=False)
    debut = len(k.parts)
    o = chien_endormi(k)
    k.group(debut, (0, 0.010, 0.073), (0, 0, 14))
    ombrer(k, o)


@piece("coussin_chat", "Chat endormi sur son coussin", "leisure", "decor", variants=CHATS, budget=6000,
       tags=["animal", "chat", "coussin", "couchage", "dodo", "sieste", "tigré", "compagnie", "salon", "chambre", "bureau"])
def coussin_chat(k):
    k.boxed(0.50, 0.46, 0.055, (0, 0, 0.004), "lib_weave", soft=0.3, res=0.075, bow=0.03, piping=0.0042, color="#5f7787", corner=0.15)
    debut = len(k.parts)
    o = chat_endormi(k)
    k.group(debut, (0.004, 0.012, 0.068), (0, 0, 10))
    ombrer(k, o)


# --------------------------------------------------------------------------- assis

@piece("chat_assis", "Chat assis", "leisure", "decor", variants=CHATS, budget=6000,
       tags=["animal", "chat", "tigré", "assis", "compagnie", "salon", "chambre", "entrée", "cuisine", "terrasse"])
def chat_assis(k):
    g = Glaise(0.0026, sol=0.0)
    m = chat_assis_corps(g)
    o = g.peau(k, 3300, clair=poil_blanc, **robe_chat_assis(g, m))
    visage_chat(k, g, m, mat="tint_tabby")
    marques_chat(k, g, m)
    ombrer(k, o)


@piece("chien_assis", "Chien assis", "leisure", "decor", variants=CHIENS, budget=6000,
       tags=["animal", "chien", "assis", "collier", "compagnie", "salon", "entrée", "terrasse"])
def chien_assis(k):
    g = Glaise(0.0042, sol=0.0)
    m = chien_assis_corps(g)
    o = g.peau(k, 3700, clair=poil_blanc, **robe_chien_assis(g, m))
    visage_chien(k, g, m)
    griffes(k, [(s * x, y) for x, y in ((0.056, -0.128), (0.104, -0.076)) for s in (-1, 1)])
    collier(k, g, (0, -0.030, 0.400), (0, -0.062, 0.462))
    ombrer(k, o)


# --------------------------------------------------------------------------- repas

@piece("gamelles", "Gamelles sur support", "leisure", "decor", variants=BOIS, budget=5000, styles=["scandinave", "japandi", "contemporain"],
       tags=["animal", "chien", "chat", "gamelle", "gamelles", "croquettes", "eau", "bol", "repas", "cuisine", "entrée"])
def gamelles(k):
    w, d, h, x = 0.46, 0.235, 0.112, 0.1085
    trous = [[(s * x + 0.0765 * math.cos(math.tau * i / 28), 0.0765 * math.sin(math.tau * i / 28)) for i in range(28)] for s in (-1, 1)]
    k.holes(rounded_rect(w, d, 0.022, 5), trous, 0.018, (0, 0, h - 0.018), "tint_oak", r=0.0025, seg=2)
    for s in (-1, 1):
        k.box((0.018, d - 0.030, h - 0.0225), (s * (w / 2 - 0.034), 0, 0.004), "tint_oak", r=0.003, grain=1)
        for y in (-0.080, 0.080):
            k.cyl(0.0075, 0.0070, 0.004, (s * (w / 2 - 0.034), y, 0), "lib_foliage", seg=10, bevel=0, color="#3a3431")
    for y in (-0.080, 0.080):
        k.box((w - 0.086, 0.015, 0.052), (0, y, h - 0.018 - 0.0525), "tint_oak", r=0.002, seg=1, grain=0)
    for u, v, a, b in ((0, 0, 0.0100, 0.0082), (-0.0125, 0.0105, 0.0037, 0.0050), (-0.0044, 0.0160, 0.0039, 0.0053), (0.0044, 0.0160, 0.0039, 0.0053), (0.0125, 0.0105, 0.0037, 0.0050)):
        k.disc(2 * a, 2 * b, 0.0012, (u, -0.0874, h - 0.052 + v), "lib_foliage", r=0, n=12, rot=(90, 0, 0), color="#43352b")      # patte incrustée
    for s in (-1, 1):                                        # bols d'inox à bord roulé, posés dans la planche
        k.lathe([(0, -0.052), (0.054, -0.052), (0.061, -0.049), (0.0735, -0.004), (0.0750, 0.0012), (0.0890, 0.0012), (0.0905, 0.0030), (0.0888, 0.0050), (0.0760, 0.0058), (0.0722, 0.0030),
                 (0.0600, -0.0440), (0.0530, -0.0480), (0, -0.0485)], (s * x, 0, h), "lib_steel", 30)
    k.disc(0.1330, 0.1330, 0.002, (x, 0, h - 0.017), "lib_water", r=0, n=30, color="#d5eef3")
    k.disc(0.1300, 0.1300, 0.003, (-x, 0, h - 0.022), "lib_foliage", r=0, n=18, color="#5f3d25")
    lots = {"#a5693c": [], "#8b5630": [], "#bb7f4b": []}
    for i in range(96):
        a, t = 2.4 * i, math.sqrt((i + 0.5) / 96)
        lots[k.rng.choice(tuple(lots))].append((Vector((-x + 0.0585 * t * math.cos(a), 0.0585 * t * math.sin(a), h - 0.0185 + 0.013 * (1 - t * t) + 0.004 * k.rng.random())),
                                                Vector((k.rng.uniform(-0.5, 0.5), k.rng.uniform(-0.5, 0.5), 1)).normalized()))
    for ton_, points in lots.items():
        semis(k, points, 0.0074, 0.0062, "lib_foliage", n=6, color=ton_)
    k.fit(w, d, h + 0.006)


# --------------------------------------------------------------------------- griffoirs

def corde(k, points, r, mat="lib_cord", bout=0.0, seg=16, pas=0.02, color=None):
    """Poteau ou bras entouré de corde ; bout = hauteur du dôme qui le termine (0 = coupé net)."""
    ligne = [Vector(p) for p in smooth_path(points, pas)]
    R = [r] * len(ligne)
    if bout:
        cime, d = ligne[-1], (ligne[-1] - ligne[-2]).normalized()
        for t in (0.35, 0.65, 0.86, 0.97):
            ligne.append(cime + d * bout * t)
            R.append(r * math.sqrt(1 - t * t))
    return k.tube(ligne, R, mat, seg=seg, color=color)


CORDES = [("cactus", "Vert cactus", "#6f9163"), ("naturel", "Corde naturelle", "#d3b78a"), ("terracotta", "Terracotta", "#c07650"), ("gris", "Gris", "#a09f9a")]


@piece("griffoir", "Griffoir cactus", "leisure", "decor", variants=CORDES, budget=6000, styles=["contemporain", "scandinave", "retro"],
       tags=["animal", "chat", "griffoir", "cactus", "corde", "sisal", "jeu de chat", "salon", "chambre", "bureau"])
def griffoir(k):
    k.lathe([(0, 0), (0.170, 0), (0.178, 0.006), (0.180, 0.018), (0.176, 0.030), (0.164, 0.036), (0.08, 0.039), (0, 0.040)], (0, 0, 0), "lib_boucle", 40, color="#e3cfa8")
    arc = [(-0.040, 0, 0.225), (-0.090, 0, 0.228), (-0.122, 0, 0.245), (-0.134, 0, 0.282), (-0.134, 0, 0.375)]
    corde(k, [(0, 0, 0.034), (0, 0, 0.060), (0, 0, 0.500)], 0.0520, "tint_cord", bout=0.056, seg=22, pas=0.05)
    corde(k, arc, 0.0330, "tint_cord", bout=0.036, seg=16, pas=0.018)
    corde(k, [(0.040, 0, 0.318), (0.082, 0, 0.321), (0.108, 0, 0.336), (0.118, 0, 0.366), (0.118, 0, 0.435)], 0.0290, "tint_cord", bout=0.032, seg=16, pas=0.018)
    croix = []                                               # épines : petites croix brodées
    for i in range(38):
        a, z = 2.4 * i, 0.075 + 0.430 * (i + 0.5) / 38
        c, s = math.cos(a), math.sin(a)
        for u, v in ((0.006, 0.006), (0.006, -0.006)):
            croix.append([Vector((0.0528 * c + q * u * s, 0.0528 * s - q * u * c, z + q * v)) for q in (-1, 1)])
    for x0, z0, z1, r in ((-0.134, 0.290, 0.390, 0.0338), (0.118, 0.372, 0.448, 0.0298)):
        for i in range(9):
            a, z = 2.4 * i, z0 + (z1 - z0) * (i + 0.5) / 9
            c, s = math.cos(a), math.sin(a)
            for u, v in ((0.005, 0.005), (0.005, -0.005)):
                croix.append([Vector((x0 + r * c + q * u * s, r * s - q * u * c, z + q * v)) for q in (-1, 1)])
    k.strands(croix, 0.0010, "lib_foliage", 3, color="#f6efdd")
    for (x, y, z), r, n in (((0, 0, 0.556), 0.024, 9), ((0.118, 0, 0.466), 0.014, 7)):                       # fleurs de feutrine
        for etage, (monte, long) in enumerate(((22, 1.5), (52, 1.15))):
            for i in range(n):
                petale(k, (x, y, z - 0.004), 360 * (i + 0.5 * etage) / n, monte, r * long, r * 0.85, "#e58fa0" if etage == 0 else "#f2b3bc")
        k.sphere(r * 0.30, (x, y, z + r * 0.18), "lib_foliage", sub=2, color="#f0c65c")
    k.tube([(-0.134, 0, 0.252), (-0.134, 0, 0.112)], 0.0012, "lib_foliage", seg=5, color="#efe6d2")
    k.sphere(0.0200, (-0.134, 0, 0.094), "lib_boucle", sub=3, color="#e58f5a")


def petale(k, at, cap, monte, long, large, color):
    """Pétale arrondi, creusé en cuillère."""
    c, m = math.radians(cap), math.radians(monte)
    u, s = Vector((math.cos(c) * math.cos(m), math.sin(c) * math.cos(m), math.sin(m))), Vector((-math.sin(c), math.cos(c), 0))
    h = u.cross(s)
    pts = [[Vector(at) + u * long * t + s * (v * large * w) - h * long * (0.35 * t * t - 0.18 * v * v) * -1 for v in (-1, 0, 1)] for t, w in ((0.05, 0.12), (0.4, 0.42), (0.75, 0.5), (1.0, 0.22))]
    return k.sheet(pts, "lib_foliage", color=color, soft=True)


def poteau(k, x, y, z0, z1, r=0.045):
    return k.tube([(x, y, z0), (x, y, z1)], r, "lib_cord", seg=16)


def rondelle(k, r, h, at, mat, bord=0.003, n=30):
    """Disque de bois ou de peluche, arêtes adoucies."""
    return k.lathe([(0, 0), (r - bord, 0), (r, bord), (r, h - bord), (r - bord, h), (0, h)], at, mat, n)


def plaid(k, w, d, h, at, mat="lib_boucle", coin=0.045):
    """Petit matelas de peluche, léger : bords ronds, dessus un peu bombé."""
    c, q = rounded_rect(w, d, coin, 4), min(w, d)
    k.loft([at_z(c, z, k=1 - 2 * e / q) for z, e in ((0, 0.010), (h * 0.35, 0), (h * 0.7, 0.002), (h, 0.014), (h * 1.12, 0.055))], mat, at, soft=True, grain=0)


def teindre(k, debut, mat, couleur):
    """Teinte fixe donnée à une bête posée sur un meuble : la couleur au choix reste celle du meuble."""
    for o in k.parts[debut:]:
        noms = [m.name for m in o.data.materials]
        for p in o.data.polygons:
            if noms[p.material_index] == mat:
                for i in p.loop_indices:
                    t = o.data.attributes["tone"].data[i]
                    t.color = (*(a * b for a, b in zip(t.color, ton(couleur))), 1)


@piece("arbre_chat", "Arbre à chat et son chat", "leisure", "decor", variants=BOIS, budget=6000, styles=["scandinave", "japandi", "contemporain"],
       tags=["animal", "chat", "arbre à chat", "griffoir", "niche", "corde", "sisal", "perchoir", "couchage", "salon", "chambre"])
def arbre_chat(k):
    k.plate(0.64, 0.48, 0.028, (0, 0, 0), "tint_oak", corner=0.045, r=0.003)
    nx, ny, nw, nd, nh, e = 0.115, 0.010, 0.370, 0.370, 0.330, 0.016                                        # niche
    z = 0.028
    rond = [(0.093 * math.cos(math.tau * i / 32), 0.172 + 0.093 * math.sin(math.tau * i / 32)) for i in range(32)]
    k.holes([(-nw / 2, 0), (nw / 2, 0), (nw / 2, nh), (-nw / 2, nh)], [rond], e, (nx, ny - nd / 2 + e, z), "tint_oak", r=0.002, rot=(90, 0, 0))
    for s in (-1, 1):
        k.box((e, nd - 2 * e, nh), (nx + s * (nw - e) / 2, ny, z), "tint_oak", r=0.001, seg=1, grain=2)
    k.box((nw, e, nh), (nx, ny + (nd - e) / 2, z), "tint_oak", r=0.001, seg=1, grain=2)
    k.box((nw + 0.012, nd + 0.012, e), (nx, ny, z + nh), "tint_oak", r=0.002, seg=1, grain=0)
    plaid(k, nw - 0.05, nd - 0.05, 0.045, (nx, ny, z))
    toit = z + nh + e
    plaid(k, 0.300, 0.230, 0.034, (nx - 0.010, ny - 0.045, toit))
    ax, ay, bx, by, haut = -0.185, 0.090, 0.215, 0.120, 1.150
    poteau(k, ax, ay, z, 0.520)
    poteau(k, ax, ay, 0.538, 0.830)
    poteau(k, ax, ay, 0.848, haut)
    poteau(k, bx, by, toit, 0.830)
    rondelle(k, 0.145, 0.018, (ax, ay - 0.075, 0.520), "tint_oak")                                             # marche
    rondelle(k, 0.128, 0.016, (ax, ay - 0.075, 0.538), "lib_boucle", 0.006, 22)
    k.plate(0.590, 0.330, 0.018, (0.020, 0.040, 0.830), "tint_oak", corner=0.05, r=0.003)                       # plate-forme
    plaid(k, 0.330, 0.270, 0.036, (0.125, 0.020, 0.848))
    k.tube([(-0.045, -0.095, 0.830), (-0.045, -0.095, 0.690)], 0.0011, "lib_boucle", seg=4)
    k.sphere(0.0240, (-0.045, -0.095, 0.668), "lib_boucle", sub=2, color="#d8895a")
    cx, cy = ax + 0.055, ay - 0.060                          # nid du haut
    rondelle(k, 0.220, 0.018, (cx, cy, haut), "tint_oak", n=32)
    debut = len(k.parts)

    def bord(t):
        d = (t - math.radians(240) + math.pi) % math.tau - math.pi
        return 0.034 * math.exp(-(d / 0.6) ** 2)
    jonc(k, 0.176, 0.040, 0.085, -70, 232, "lib_boucle", None, bord, n=32, m=7, bosses=0.003)
    rondelle(k, 0.150, 0.036, (0, 0, 0.001), "lib_boucle", 0.010, 20)
    chat = len(k.parts)
    o = chat_endormi(k, 1400, "lib_tabby")
    teindre(k, chat, "lib_tabby", "#a9a6a2")
    k.group(chat, (0.002, 0.004, 0.034), (0, 0, 8), 0.90)
    k.group(debut, (cx, cy, haut + 0.018))
    ombrer(k, o)
