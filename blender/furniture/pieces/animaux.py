"""Animaux de la maison et leurs affaires : chats et chiens, paniers, coussins, gamelles, griffoirs.

Les bêtes sont modelées dans animaux_betes.py et animaux_chien.py ; elles se teintent par leur pelage. Aquarium, bocal et cage : animaux_bacs.py.
"""
import math

import numpy as np

from kit import ellipse, piece
from pieces.animaux_betes import chat_assis_corps, chat_rond_corps, marques_chat, robe_chat_assis, robe_chat_rond, visage_chat
from pieces.animaux_chien import chien_assis_corps, chien_rond_corps, collier, griffes, robe_chien_assis, robe_chien_rond, visage_chien
from pieces.animaux_formes import Glaise, ombrer, ton
from pieces.salon import galette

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
       tags=["animal", "chat", "tigré", "assis", "compagnie", "salon", "chambre", "entrée", "cuisine"])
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
