"""Placards intégrés : ils ferment un renfoncement du plan, d'un mur à l'autre et du sol au plafond."""
from kit import piece
from pieces.chambre import facade, vantail

LAQUES = [("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a2ad94"), ("sable", "Sable", "#d8ccb8"), ("bleu", "Bleu nuit", "#46566a")]
TAGS = ["chambre", "entrée", "placard", "penderie", "portes coulissantes", "sur mesure", "intégré", "grand rangement"]
JAMBAGE, BANDEAU, RECOUVRE, EPAIS = 0.03, 0.05, 0.034, 0.092


def devanture(k, w, h, y, vantaux):
    """Face d'un placard : jambages, bandeau, deux rails et ses vantaux. vantaux = « p » pour un panneau laqué, « m » pour un miroir ; y = face avant."""
    m, metal, li = "tint_lacquer", "lib_steel", w - 2 * JAMBAGE
    for s in (-1, 1):
        k.box((JAMBAGE, EPAIS, h), (s * (w - JAMBAGE) / 2, y + EPAIS / 2, 0), m, r=0.002, seg=1)
    k.box((li, EPAIS, BANDEAU), (0, y + EPAIS / 2, h - BANDEAU), m, r=0.002, seg=1)
    k.box((li, 0.004, h - BANDEAU), (0, y + EPAIS - 0.002, 0), m, r=0, color="#5d564d")
    k.box((li, 0.068, 0.012), (0, y + 0.042, 0), metal, r=0.001, seg=1)
    k.box((li, 0.07, 0.03), (0, y + 0.043, h - BANDEAU - 0.03), metal, r=0.001, seg=1)
    n, z0 = len(vantaux), 0.014
    lv, hv = (li + (n - 1) * RECOUVRE) / n, h - BANDEAU - 0.02 - z0

    def panneau(x, lw, z, hh, yf):
        facade(k, lw, hh, (x, yf + 0.003, z), m, t=0.008, r=0.0004, nx=3, nz=6)

    def glace(x, lw, z, hh, yf):
        k.box((lw, 0.005, hh), (x, yf + 0.0045, z), "lib_mirror", r=0)["sans_reflet"] = True

    for i, sorte in enumerate(vantaux):
        x = (i - (n - 1) / 2) * (lv - RECOUVRE)
        vantail(k, x, lv, z0, hv, y + (0.013 if i % 2 else 0.043), metal, glace if sorte == "m" else panneau, montant=0.028)


def placard(k, w, d, h, vantaux):
    """Placard entier : sa devanture, un caisson derrière, fermé dessus pour la vue sans toit."""
    y, m = -d / 2, "tint_lacquer"
    devanture(k, w, h, y, vantaux)
    for s in (-1, 1):
        k.box((0.016, d - EPAIS, h - 0.02), (s * (w - 0.016) / 2, EPAIS / 2, 0), m, r=0)
    k.box((w, d - EPAIS, 0.018), (0, EPAIS / 2, h - 0.018), m, r=0)
    k.surface(h)


@piece("placard_coulissant_300", "Placard coulissant à trois vantaux", "storage", "wardrobe", variants=LAQUES, tags=[*TAGS, "miroir", "3 mètres"])
def placard_coulissant_300(k):
    placard(k, 2.95, 0.525, 2.385, "pmp")


@piece("placard_coulissant_150", "Placard coulissant à deux vantaux", "storage", "wardrobe", variants=LAQUES, tags=[*TAGS, "1,5 mètre"])
def placard_coulissant_150(k):
    placard(k, 1.47, 0.655, 2.385, "pp")


@piece("facade_placard_110", "Devanture de placard", "storage", "wardrobe", variants=LAQUES, tags=[*TAGS, "palier", "couloir", "peu profond"])
def facade_placard_110(k):
    devanture(k, 1.1, 2.06, -EPAIS / 2, "pp")
