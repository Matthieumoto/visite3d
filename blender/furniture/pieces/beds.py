"""Lits habillés : couette et plaid simulés, oreillers gonflés."""
from kit import piece

FABRICS = [("lin", "Lin naturel", "#dccfb8"), ("sauge", "Vert sauge", "#a3ad93"), ("bleu", "Bleu gris", "#8c9bab"), ("terracotta", "Terracotta", "#c08463")]


def bedding(k, w, length, z, head_y, mat="tint_linen", throw="lib_wool", throw_color=None, pillows=2, throw_side=1):
    """Matelas, couette simulée, oreillers, coussins et plaid sur un sommier dont le dessus est à z."""
    mattress = k.cushion(w - 0.04, length - 0.04, 0.2, (0, 0, z), "lib_cotton", r=0.05, crown=0.008, res=0.3)
    top = z + 0.2
    duvet_len = length * 0.74
    duvet = k.drape(w + 0.44, duvet_len + 0.12, (0, head_y - length + duvet_len / 2 - 0.05, top + 0.1), mat, [mattress], res=0.05,
                    frames=55, thick=0.03, stiffness=6, budget=4200, wrinkle=0.02)
    fold_y = head_y - length + duvet_len - 0.02
    k.cushion(w + 0.06, 0.34, 0.06, (0, fold_y - 0.12, top + 0.035), "lib_cotton", r=0.028, crown=0.012, res=0.14)
    pw = 0.62 if w > 1.2 else 0.6
    xs = [-(w / 4), w / 4] if pillows == 2 else [0]
    for x in xs:
        k.pillow(pw, 0.44, (x, head_y - 0.2, top + 0.09), "lib_cotton", puff=0.17, rot=(38, 0, k.rng.uniform(-3, 3)))
        k.pillow(pw * 0.94, 0.42, (x * 0.96, head_y - 0.36, top + 0.09), mat, puff=0.16, rot=(30, 0, k.rng.uniform(-5, 5)))
    if throw:
        k.drape(0.72, w + 0.5, (0, head_y - length + 0.42, top + 0.2), throw, [duvet, mattress], res=0.05, frames=50, thick=0.012,
                stiffness=5, rot=90 + 4 * throw_side, budget=2000, color=throw_color)
    return duvet


@piece("lit_double_tete_lin", "Lit 140 tête rembourrée", "bed", "bed", variants=FABRICS, styles=["scandinave", "classique"], tags=["chambre", "lit double", "couette"], budget=12000)
def lit_double_tete_lin(k):
    w, length = 1.44, 1.94
    k.box((w + 0.06, length + 0.02, 0.17), (0, 0, 0.12), "tint_linen", r=0.025, seg=3)
    for sx in (-1, 1):
        for y in (-0.85, 0.85):
            k.cyl(0.018, 0.024, 0.12, (sx * (w / 2 - 0.1), y, 0), "lib_oak")
    k.cushion(w + 0.1, 0.11, 0.98, (0, length / 2 + 0.05, 0.12), "tint_linen", r=0.045, crown=0, res=0.4)
    for i in range(4):
        k.cushion((w + 0.02) / 4, 0.07, 0.56, (-(w + 0.02) * 3 / 8 + i * (w + 0.02) / 4, length / 2 - 0.02, 0.5), "tint_linen", r=0.032, crown=0.006, res=0.16)
    bedding(k, w, length, 0.27, length / 2 - 0.03, throw_color="#e9dfcd")
