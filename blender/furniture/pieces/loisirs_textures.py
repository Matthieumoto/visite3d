"""Image du puzzle, dessinée ici (aucune image tierce), et sa découpe : public/textures/lib/puzzle.webp.

    /usr/bin/python3 blender/furniture/pieces/loisirs_textures.py        (numpy + Pillow ; environ 2 s)

Des montgolfières au-dessus d'une vallée. La découpe (`coupe`, `contour_piece`, `contours`) sert deux fois : ici pour tracer le joint des
pièces sur l'image, dans loisirs.py pour tailler les vraies pièces. Les deux tombent donc toujours l'une sur l'autre.
Unités de la découpe : la case, origine en haut à gauche, comme l'image.
"""
import os
import random
import sys

COLONNES, RANGEES = 20, 14                                  # 280 pièces
TENON = ((0.39, 0.0), (0.355, 0.13), (0.43, 0.24), (0.57, 0.24), (0.645, 0.13), (0.61, 0.0))


# --------------------------------------------------------------------------- découpe

def coupe(couchee: bool, c: int, r: int) -> list[tuple[float, float]]:
    """Joint entre deux pièces, du coin (c, r) vers la droite (couchee) ou vers le bas ; droit sur le bord du puzzle."""
    bout = (c + 1, r) if couchee else (c, r + 1)
    if (r in (0, RANGEES)) if couchee else (c in (0, COLONNES)):
        return [(c, r), bout]
    hasard = random.Random(1000 * c + 10 * r + couchee)
    sens, glisse, taille = hasard.choice((-1, 1)), hasard.uniform(-0.06, 0.06), hasard.uniform(0.9, 1.1)
    ligne = [(0.5 + glisse + taille * (t - 0.5), sens * taille * d) for t, d in TENON]
    return [(c, r)] + [(c + t, r + d) if couchee else (c + d, r + t) for t, d in ligne] + [bout]


def cotes(c: int, r: int) -> list[tuple[tuple[int, int], list]]:
    """Les quatre côtés d'une pièce, dans l'ordre : (case voisine, joint)."""
    return [((c, r - 1), coupe(True, c, r)), ((c + 1, r), coupe(False, c + 1, r)), ((c, r + 1), coupe(True, c, r + 1)[::-1]), ((c - 1, r), coupe(False, c, r)[::-1])]


def contour_piece(c: int, r: int) -> list[tuple[float, float]]:
    return [p for _, ligne in cotes(c, r) for p in ligne[:-1]]


def contours(cases: set[tuple[int, int]]) -> list[list[tuple[float, float]]]:
    """Contours d'un groupe de pièces emboîtées, le plus long d'abord. Deux pièces ne doivent pas se toucher par un seul coin."""
    suite = {ligne[0]: ligne for case in sorted(cases) for voisine, ligne in cotes(*case) if voisine not in cases}
    tours = []
    while suite:
        depart = p = next(iter(suite))
        tour = []
        while p in suite:
            ligne = suite.pop(p)
            tour += ligne[:-1]
            p = ligne[-1]
        assert p == depart, "deux pièces se touchent par un coin"
        tours.append(tour)
    return sorted(tours, key=len, reverse=True)


# --------------------------------------------------------------------------- image

def montgolfiere(images, np, d, x: float, y: float, r: float, couleurs) -> None:
    """Ballon à fuseaux et sa nacelle ; (x, y) = milieu de l'enveloppe."""
    h = np.linspace(-1, 1.25, 30)
    demi = np.interp(h, (-1, -0.95, -0.8, -0.5, -0.2, 0.05, 0.3, 0.55, 0.8, 1.05, 1.25), (0, 0.31, 0.6, 0.87, 0.98, 1, 0.95, 0.82, 0.61, 0.38, 0.22))
    bords = np.sin(np.linspace(-np.pi / 2, np.pi / 2, 10))
    for i, (a, b) in enumerate(zip(bords, bords[1:])):
        d.aplat([*zip(x + r * demi * a, y + r * h), *zip(x + r * demi[::-1] * b, y + r * h[::-1])], couleurs[i % len(couleurs)])
    for a in (-0.2, 0.2):
        d.trait([(x + r * a, y + 1.25 * r), (x + 0.62 * r * a, y + 1.6 * r)], "#5b4636", 0.03 * r)
    d.rect(x - 0.15 * r, y + 1.58 * r, x + 0.15 * r, y + 1.8 * r, "#8a5a36")


def puzzle() -> None:
    import numpy as np
    import images                                           # Pillow : absent de Blender, qui importe aussi ce fichier
    nx, ny, haut = 512, round(512 * RANGEES / COLONNES), 1.0
    large = haut * COLONNES / RANGEES
    img = images.horizon(nx, ny, large, haut, ("#7fb3cf", "#f6e3c4"), (1.12, 0.47, 0.085, "#fdf0c6", "#f6cf8d"), [
        ([(-0.1, 0.6), (0.1, 0.52), (0.26, 0.44), (0.4, 0.53), (0.6, 0.47), (0.78, 0.56), (1.0, 0.5), (1.24, 0.57), (1.6, 0.5)], "#93a9bd", "#dfe0d6", 0.2, 0.01, 8),
        ([(-0.1, 0.62), (0.2, 0.66), (0.42, 0.58), (0.7, 0.64), (0.96, 0.6), (1.2, 0.66), (1.6, 0.6)], "#7f9d86", "#c9d3b4", 0.2, 0.007, 7),
        ([(-0.1, 0.72), (0.18, 0.7), (0.46, 0.76), (0.8, 0.7), (1.1, 0.77), (1.6, 0.7)], "#87a35f", "#c2c98a", 0.18, 0.005, 5),
        ([(-0.1, 0.84), (0.26, 0.8), (0.56, 0.87), (0.9, 0.82), (1.2, 0.88), (1.6, 0.8)], "#d6b45c", "#e5cc85", 0.16, 0.004, 4),
        ([(-0.1, 0.93), (0.3, 0.96), (0.7, 0.92), (1.0, 0.96), (1.6, 0.91)], "#4f7a4c", "#7f9f5e", 0.12, 0.004, 4)], 611, 0.2)
    d = images.Dessin(nx, ny, large, haut)
    for x, y, h in ((0.05, 0.93, 0.17), (0.105, 0.94, 0.12), (0.155, 0.945, 0.15), (1.2, 0.94, 0.14), (1.26, 0.93, 0.19), (1.33, 0.935, 0.13), (0.62, 0.935, 0.08), (0.655, 0.935, 0.1)):
        d.aplat(images.courbe([(x, y), (x - 0.022, y - 0.02), (x - 0.02, y - h * 0.42), (x - 0.007, y - h * 0.8), (x, y - h), (x + 0.008, y - h * 0.8), (x + 0.019, y - h * 0.42), (x + 0.022, y - 0.02)], 8, True), "#2f5644")
    for x, y, e, mur in ((0.4, 0.765, 0.03, "#f3e7cf"), (0.45, 0.772, 0.024, "#ecd9b8"), (0.49, 0.768, 0.02, "#f3e7cf"), (0.93, 0.74, 0.026, "#f3e7cf"), (0.975, 0.746, 0.02, "#ecd9b8")):    # village
        d.rect(x - e, y - e, x + e, y + 0.4 * e, mur)
        d.aplat([(x - 1.25 * e, y - 0.95 * e), (x, y - 1.9 * e), (x + 1.25 * e, y - 0.95 * e)], "#b5533c")
        d.rect(x - 0.25 * e, y - 0.5 * e, x + 0.2 * e, y + 0.4 * e, "#6d5242")
    d.aplat([(0.425, 0.745), (0.425, 0.66), (0.435, 0.63), (0.445, 0.66), (0.445, 0.745)], "#e7d6b5")
    for x, y, r, couleurs in ((0.33, 0.27, 0.165, ("#c8452f", "#f3e3bd", "#e2a63a")), (0.86, 0.2, 0.12, ("#2f6f93", "#f1e6cb")), (0.62, 0.46, 0.066, ("#e2a63a", "#c8452f")), (1.24, 0.24, 0.088, ("#4f8a62", "#f3e3bd", "#d9743a")),
                              (0.09, 0.5, 0.05, ("#7c4f86", "#efd9b2")), (1.03, 0.45, 0.036, ("#c8452f", "#f1e6cb"))):
        montgolfiere(images, np, d, x, y, r, couleurs)
    calque = d.pixels()
    img = images.papier(images.fondre(img, calque[..., :3], calque[..., 3]), 617, 0.01)
    for decale, encre, force in ((0.012, "#ffffff", 0.3), (0.0, "#1f2a30", 0.5)):      # joint des pièces : un filet clair, un filet sombre
        trait = images.Dessin(nx, ny, COLONNES, RANGEES)
        for r in range(RANGEES + 1):
            for c in range(COLONNES + 1):
                for couchee in (True, False):
                    if (0 < r < RANGEES and c < COLONNES) if couchee else (0 < c < COLONNES and r < RANGEES):
                        trait.trait(images.courbe([(x + 2.6 * decale, y + 2.6 * decale) for x, y in coupe(couchee, c, r)], 3), encre, 0.05)
        joint = trait.pixels()
        img = images.fondre(img, joint[..., :3], joint[..., 3] * force)
    images.garder("puzzle", img, 74)


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    puzzle()
