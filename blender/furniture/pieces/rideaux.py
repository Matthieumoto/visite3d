"""Rideaux courts et stores : la suite de textiles.py, dont ils reprennent les pans plissés et les tringles.

La tringle est l'axe y = 0, le mur est à y = MUR. Les rideaux sont ouverts : la baie reste libre.
"""
import math

from kit import piece
from pieces.textiles import TEINTES, anneaux, doux, pan, tringle

UNIS = [("lin", "Lin naturel", "#dccdb3"), ("blanc", "Blanc cassé", "#f2ede2"), ("sauge", "Vert sauge", "#9aa88f"), ("nuit", "Bleu nuit", "#4a5b75")]
DEUX_TONS = "#c4beb2"                                         # bas des rideaux bicolores : multiplie la teinte choisie
BAGUETTES = ("#ffffff", "#f1ece2", "#e4dccd", "#f8f1e2", "#dcd3c4")


def deux_cotes(interieur, exterieur, evase):
    """place() des deux pans : du bord de la baie vers l'extérieur, un peu plus larges en bas."""
    def cote(s):
        def place(t):
            a, b = interieur - evase * (1 - t), exterieur + evase * (1 - t)
            return (a, b) if s > 0 else (-b, -a)
        return place
    return [cote(-1), cote(1)]


@piece("rideaux_courts_100", "Rideaux courts unis", "textile", "curtain", mount="wall", mount_height=0.8, styles=["scandinave", "japandi", "contemporain", "bord-de-mer"],
       variants=UNIS, tags=["rideaux", "courts", "lin", "anneaux", "fenêtre", "chambre", "cuisine", "bureau"])
def rideaux_courts_100(k) -> None:
    haut, tete, plis = 1.51, 1.482, 5
    tringle(k, 1.4, haut, 0.0105, "lib_metal_black", "cylindre", (-0.44, 0.44))
    for place in deux_cotes(0.445, 0.68, 0.012):
        pan(k, "tint_linen", tete, plis, place, lambda t: 0.014 + 0.02 * doux((1 - t) / 0.35) + 0.004 * (1 - t), ondule=0.011,
            etages=(0, 0.052, 0.056, 0.2, 0.42, 0.66, 0.85, 0.945, 0.98, 1), couleur=lambda t: "#d9d5cd" if 0.05 < t < 0.058 else None)  # couture de l'ourlet
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + 0.5) / plis for p in range(plis)], haut - 0.006, 0.019, 0.0019, "lib_metal_black")


@piece("rideaux_volant_100", "Rideaux courts à volant", "textile", "curtain", mount="wall", mount_height=0.8, styles=["classique", "mediterraneen"],
       variants=[("ecru", "Écru", "#efe5d3"), ("ciel", "Bleu ciel", "#a8bfcd"), ("rose", "Rose poudré", "#e0bcb0"), ("moutarde", "Moutarde", "#d1a654")],
       tags=["rideaux", "courts", "volant", "coton", "fenêtre", "chambre", "enfant", "cuisine", "campagne"])
def rideaux_volant_100(k) -> None:
    haut, couture = 1.505, 0.175
    tringle(k, 1.32, haut, 0.0095, "lib_wood_painted", "boule", (-0.44, 0.44))

    def prof(t):                                              # fronces serrées sur la tringle, tête en petit volant
        return 0.013 + 0.004 * doux((t - 0.975) / 0.02) + 0.021 * doux((0.955 - t) / 0.3)
    for place in deux_cotes(0.4, 0.645, 0.018):
        pan(k, "tint_cotton", 1.545 - couture, 6, place, prof, cols=6, z=couture, etages=(0, 0.15, 0.4, 0.65, 0.84, 0.945, 0.968, 0.985, 1))
        x0, x1 = place(0)
        pan(k, "tint_cotton", couture + 0.012, 10, lambda t, a=x0, b=x1: (a - 0.014 * (1 - t), b + 0.014 * (1 - t)), lambda t: 0.007 + 0.032 * doux((1 - t) / 0.75),
            cols=5, y=-0.012, etages=(0, 0.09, 0.45, 0.85, 1), libre=0.7)


@piece("rideaux_bicolores_150", "Rideaux bicolores", "textile", "curtain", mount="wall", mount_height=0.02, styles=["contemporain", "scandinave", "retro"],
       variants=[*TEINTES[:3], ("moutarde", "Moutarde", "#d1a654")], tags=["rideaux", "bicolores", "deux tons", "anneaux", "tringle", "baie", "salon", "chambre"])
def rideaux_bicolores_150(k) -> None:
    haut, tete, plis = 2.32, 2.292, 6
    tringle(k, 2.06, haut, 0.0125, "lib_oak", "boule", (-0.66, 0.66))
    for place in deux_cotes(0.695, 1.015, 0.014):
        pan(k, "tint_linen", tete, plis, place, lambda t: 0.013 + 0.026 * doux((1 - t) / 0.3) + 0.005 * (1 - t), ondule=0.013,
            etages=(0, 0.03, 0.16, 0.335, 0.338, 0.52, 0.7, 0.85, 0.945, 0.98, 1), couleur=lambda t: DEUX_TONS if t < 0.3365 else None)
        x0, x1 = place(1)
        anneaux(k, [x0 + (x1 - x0) * (p + 0.5) / plis for p in range(plis)], haut - 0.0065, 0.0215, 0.0023, "lib_oak")


@piece("store_enrouleur_90", "Store enrouleur", "textile", "curtain", mount="wall", mount_height=1.5, styles=["contemporain", "scandinave", "japandi"],
       variants=[("blanc", "Blanc cassé", "#f2ede2"), ("sable", "Sable", "#d8c9ae"), ("ardoise", "Gris ardoise", "#6f757b"), ("sauge", "Vert sauge", "#9aa88f")],
       tags=["store", "enrouleur", "tamisant", "fenêtre", "bureau", "cuisine", "chambre", "salle de bain"])
def store_enrouleur_90(k) -> None:
    w, h, r = 0.95, 0.76, 0.021
    k.cyl(r, r, w - 0.05, (-(w - 0.05) / 2, 0.02, h - 0.03), "tint_cotton", seg=22, bevel=0.0008, rot=(0, 90, 0))
    for s in (-1, 1):                                         # équerres de pose
        k.box((0.004, 0.056, 0.058), (s * (w / 2 - 0.012), 0.022, h - 0.059), "lib_plastic", r=0.0015)
        k.cyl(0.013, 0.013, 0.012, (s * (w / 2 - 0.024) - 0.006, 0.02, h - 0.03), "lib_plastic", seg=14, bevel=0.001, rot=(0, 90, 0))
    y = 0.02 - r - 0.0004
    k.sheet([[(x, y + 0.0015 * math.sin(3.1 * x + z), z) for x in (-w / 2 + 0.03, -w / 4, 0, w / 4, w / 2 - 0.03)] for z in (0.012, 0.25, 0.5, h - 0.03)], "tint_cotton", thick=0.0009, soft=True)
    k.box((w - 0.058, 0.009, 0.024), (0, y, 0), "lib_plastic", r=0.003)
    boucle = [(math.cos(a) * 0.012, math.sin(a) * 0.28) for a in (math.tau * i / 22 for i in range(22))]
    k.tube([(w / 2 - 0.006, 0.02 + u, h - 0.31 + v) for u, v in boucle], 0.0018, "lib_plastic", seg=6, closed=True)


@piece("store_bambou_90", "Store en bambou", "textile", "curtain", mount="wall", mount_height=1.45, styles=["japandi", "jardin", "mediterraneen", "bord-de-mer"],
       variants=[("naturel", "Bambou naturel", "#c9a56f"), ("miel", "Miel", "#a97a45"), ("fume", "Bambou fumé", "#6d4f36"), ("blanchi", "Blanchi", "#dfd3bd")],
       tags=["store", "bambou", "bois", "naturel", "roulé", "fenêtre", "véranda", "cuisine", "chambre"])
def store_bambou_90(k) -> None:
    w, h, rouleau, pas = 0.94, 0.82, 0.032, 0.0112
    k.box((w, 0.022, 0.03), (0, 0.03, h - 0.03), "tint_oak", r=0.002, grain=0)
    for i in range(int((h - 0.03 - 1.25 * rouleau) / pas)):      # baguettes fendues, jamais tout à fait de la même teinte
        k.cyl(0.0043, 0.0043, w - 0.01, (-(w - 0.01) / 2, 0.014 + k.rng.uniform(-0.0006, 0.0006), h - 0.036 - i * pas), "tint_oak", seg=5, bevel=0, rot=(0, 90, 0),
              color=k.rng.choice(BAGUETTES))
    axe = 0.018 - rouleau
    k.cyl(rouleau, rouleau, w - 0.01, (-(w - 0.01) / 2, axe, rouleau), "tint_oak", seg=16, bevel=0.001, rot=(0, 90, 0), color=BAGUETTES[4])
    for x in (-0.33, 0.33):                                   # rubans de levage, qui passent sous le rouleau
        rayon = rouleau + 0.0025
        tour = [(0.0205, h - 0.02), (axe + rayon, rouleau)] + [(axe + rayon * math.cos(a), rouleau + rayon * math.sin(a)) for a in (-math.pi * i / 10 for i in range(1, 11))]
        tour += [(axe - rayon * 0.8, rouleau + 0.024), (0.0075, rouleau + 0.09), (0.0075, h - 0.03)]
        k.sheet([[(x + e, y, z) for e in (-0.011, 0.011)] for y, z in tour], "lib_weave", thick=0.0011, soft=True, color="#e6dcc8")
    for x in (w / 2 - 0.05, w / 2 - 0.035):
        k.tube([(x, 0.004, h - 0.03), (x + 0.002, 0.003, 0.3)], 0.0014, "lib_cotton", seg=5)
    k.lathe([(0, 0), (0.0065, 0.002), (0.0075, 0.012), (0.0035, 0.03), (0.002, 0.036), (0, 0.037)], (w / 2 - 0.0405, 0.003, 0.265), "tint_oak", seg=10)
