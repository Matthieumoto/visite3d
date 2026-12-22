"""Grands tableaux : un par ambiance, assez larges pour tenir seuls au-dessus d'un canapé ou d'un lit.

Au mur, le dos est à y = 0, la face vers -Y, le bas à z = 0. Les images viennent de tableaux.py (matières lib_art_*).
"""
from kit import piece
from pieces.deco import ARRONDIE, BAGUETTE, BOIS, FINE, IMAGES, PENTE, cadre, image, moulure

IMAGES.update({
    "brume": ("lib_art_brume", (0, 0, 1, 1), 768 / 304), "velo": ("lib_art_velo", (0, 0, 1, 1), 704 / 480), "regate": ("lib_art_regate", (0, 0, 1, 1), 704 / 480),
    "ondes": ("lib_art_ondes", (0, 0, 1, 1), 720 / 480), "jungle": ("lib_art_jungle", (0, 0, 1, 1), 720 / 480),
    **{f"herbier{i}": ("lib_art_herbier", (i / 3, 0, (i + 1) / 3, 1), 256 / 366) for i in range(3)},
})


def bois(premier: str) -> list[tuple[str, str, str]]:
    """Les teintes de cadre, celle qui va le mieux à l'image en premier."""
    return sorted(BOIS, key=lambda teinte: teinte[0] != premier)


@piece("trio_herbier", "Trio d’herbiers", "decor", "wall_art", mount="wall", mount_height=1.2, variants=bois("chene"), styles=["scandinave", "jardin", "classique"],
       tags=["cadre", "trio", "herbier", "botanique", "fougère", "fleurs séchées", "canapé", "tête de lit", "salon", "chambre"])
def trio_herbier(k) -> None:
    for i in range(3):
        cadre(k, f"herbier{i}", 0.4, 0.55, ((i - 1) * 0.45, 0, 0), profil=BAGUETTE, marge=0.028)


@piece("panorama_brume", "Panorama montagnes dans la brume", "decor", "wall_art", mount="wall", mount_height=1.25, variants=bois("noyer"), styles=["japandi", "contemporain"],
       tags=["tableau", "panorama", "encre", "montagnes", "brume", "zen", "japonais", "canapé", "tête de lit", "salon", "chambre"])
def panorama_brume(k) -> None:
    cadre(k, "brume", 1.4, 0.58, profil=FINE, marge=0)


@piece("plan_velo", "Plan bleu d’un vélo", "decor", "wall_art", mount="wall", mount_height=1.1, variants=bois("noir"), styles=["industriel", "retro"],
       tags=["affiche", "plan", "blueprint", "vélo", "dessin technique", "bleu", "bureau", "salon", "garage"])
def plan_velo(k) -> None:
    cadre(k, "velo", 1.1, 0.76, profil=ARRONDIE, marge=0)


@piece("tableau_regate", "Tableau jour de régate", "decor", "wall_art", mount="wall", mount_height=1.1, variants=bois("blanc"), styles=["bord-de-mer", "scandinave"],
       tags=["tableau", "voiliers", "mer", "phare", "bateaux", "vacances", "salon", "chambre", "chambre d’enfant"])
def tableau_regate(k) -> None:
    cadre(k, "regate", 1.1, 0.78, profil=PENTE, marge=0.03)


@piece("affiche_ondes", "Affiche ondes années 70", "decor", "wall_art", mount="wall", mount_height=1.1, variants=bois("noyer"), styles=["retro"],
       tags=["affiche", "années 70", "vintage", "rayures", "soleil", "orange", "salon", "chambre", "bureau"])
def affiche_ondes(k) -> None:
    cadre(k, "ondes", 1.15, 0.78, profil=BAGUETTE, marge=0)


@piece("toile_jungle", "Grande toile jungle au toucan", "decor", "wall_art", mount="wall", mount_height=1.05, variants=bois("chene"), styles=["jardin", "mediterraneen"],
       tags=["tableau", "toile", "jungle", "toucan", "feuilles", "tropical", "plantes", "salon", "chambre", "chambre d’enfant"])
def toile_jungle(k) -> None:
    w, h, e, jeu, p = 1.2, 0.8, 0.009, 0.008, 0.038           # toile sur châssis dans une caisse américaine, comme le tableau abstrait
    moulure(k, w + 2 * (e + jeu), h + 2 * (e + jeu), [(0, 0), (0, 0.0445), (0.0012, 0.046), (e - 0.0012, 0.046), (e, 0.0445), (e, 0.003), (e + jeu + 0.004, 0.003)], "tint_oak")
    moulure(k, w, h, [(0, 0.002), (0, p - 0.0015), (0.0018, p)], "lib_cotton", z=e + jeu, color="#29483b")
    image(k, "jungle", w - 0.0036, h - 0.0036, (0, -p, e + jeu + 0.0018))
