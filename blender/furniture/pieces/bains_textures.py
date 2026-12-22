"""Carrelages de salle de bains, calculés ici (aucune image tierce) : public/textures/lib/metro_*.webp et zellige_*.webp.

    /usr/bin/python3 blender/furniture/pieces/bains_textures.py        (numpy + Pillow ; environ 2 s)

« metro » : carreaux biseautés 15 × 7,5 cm posés en quinconce. « zellige » : carreaux émaillés à la main, 10 × 10 cm, chacun un peu
penché et d'un ton à lui. Une image couvre 60 × 60 cm (le « tileM » des matières) et se répète sans raccord ; elle est presque blanche,
la couleur vient de la matière.
"""
import os
import sys

import numpy as np

N = 512                                                     # côté des images (pixels)
JOINT = 0.79                                                # ton du joint


def carreaux(u: np.ndarray, v: np.ndarray, nx: int, ny: int, decale: float = 0.0):
    """Distance au joint (m), place dans le carreau (0 à 1) et numéro du carreau, pour nx × ny carreaux sur 60 cm."""
    rang = np.floor(v * ny).astype(int) % ny
    x = u * nx + decale * (rang % 2)
    fx, fy = x % 1.0, (v * ny) % 1.0
    bord = np.minimum(np.minimum(fx, 1 - fx) * 0.6 / nx, np.minimum(fy, 1 - fy) * 0.6 / ny)
    return bord, fx, fy, (rang, np.floor(x).astype(int) % nx)


def metro(t):
    """Biseau plat de 9 mm tout autour, émail lisse."""
    bord, _, _, no = carreaux(*t.grid(N, N), 4, 8, 0.5)
    ton = np.random.default_rng(31).normal(0, 1, (8, 4))[no]
    email = 0.965 + 0.008 * ton + 0.004 * t.noise(N, N, 8, 8, 32)
    plein = t.smooth(0.0007, 0.0018, bord)
    biseau = np.clip((bord - 0.001) / 0.009, 0, 1)
    return email * plein + JOINT * (1 - plein), t.normal_map(biseau + 0.35 * t.smooth(0.0002, 0.0016, bord) + 0.012 * t.noise(N, N, 7, 7, 33), 1.7)


def zellige(t):
    """Bords coupés à la main, émail nuagé, petits éclats sur les arêtes ; chaque carreau a son inclinaison : il accroche la lumière à sa façon."""
    u, v = t.grid(N, N)
    bord, fx, fy, no = carreaux(u + 0.0011 * t.noise(N, N, 16, 16, 41), v + 0.0011 * t.noise(N, N, 16, 16, 42), 6, 6)
    rng = np.random.default_rng(43)
    ton, chaud, pente_x, pente_y = (rng.normal(0, 1, (6, 6))[no] for _ in range(4))
    nuage = 0.02 * t.noise(N, N, 9, 9, 44) + 0.012 * t.noise(N, N, 40, 40, 45)
    eclats = t.smooth(1.3, 2.2, t.noise(N, N, 70, 70, 46)) * t.smooth(0.009, 0.0025, bord)
    email = 0.925 + 0.036 * np.clip(ton, -2, 2) + nuage - 0.13 * eclats
    plein = t.smooth(0.0005, 0.0015, bord)
    gris = email * plein + JOINT * (1 - plein)
    teinte = 0.012 * np.clip(chaud, -2, 2) * plein
    relief = 0.95 * t.smooth(0.0002, 0.0042, bord) + 0.42 * (pente_x * (fx - 0.5) + pente_y * (fy - 0.5)) + 0.1 * t.noise(N, N, 11, 11, 47) - 0.25 * eclats
    return np.dstack([gris * (1 + teinte), gris, gris * (1 - teinte)]), t.normal_map(relief, 1.5)


def main() -> None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import textures                                         # Pillow : absent de Blender, qui importe aussi ce fichier
    for nom, fait in (("metro", metro), ("zellige", zellige)):
        couleur, normales = fait(textures)
        textures.save(f"{nom}_color", couleur, 80)
        textures.save(f"{nom}_normal", normales, 82)


if __name__ == "__main__":
    main()
