"""Pelages, calculés ici (aucune image tierce) : public/textures/lib/fur_*.webp (poil court uni, matière « fur ») et tabby_*.webp (chat tigré, matière « tabby »).

    /usr/bin/python3 blender/furniture/pieces/animaux_textures.py        (numpy + Pillow ; environ 5 s)

Le poil est couché le long de U, pointe vers les u croissants, comme le fil du bois. Les images se répètent sans raccord et restent presque blanches :
la couleur vient de la matière et des sommets. « fur » couvre 14 × 14 cm. « tabby » couvre 25 × 25 cm : U suit l'échine de la tête à la queue et V descend de
l'échine (0) vers le ventre ; raie sombre sur le dos, rayures jusqu'à 9 cm, puis poil uni vers 12,5 cm (tête, poitrail). Le site retourne les images en V : le motif
est donc symétrique, et 1 / 0,25 est entier.
"""
import os
import sys

import numpy as np

N = 512                                                     # côté des images (pixels)
RAYURES = 7                                                 # sur 25 cm


def lire(z: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Valeur d'une image qui se répète, entre ses pixels."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    a, b = x - i, y - j
    i0, i1, j0, j1 = i % N, (i + 1) % N, j % N, (j + 1) % N
    return (z[j0, i0] * (1 - a) + z[j0, i1] * a) * (1 - b) + (z[j1, i0] * (1 - a) + z[j1, i1] * a) * b


def meches(textures, graine: int, long: int, epais: float, serre: float, ondule: float) -> np.ndarray:
    """Une couche de poils : chaque grain est une pointe, claire et nette, dont le poil s'efface vers la racine en suivant une ondulation douce."""
    grains = np.clip(textures.noise(N, N, N / epais / 3.2, N / epais, graine) - serre, 0, None)
    angle = ondule * textures.noise(N, N, 2.2, 3.0, graine + 1)
    dx, dy = np.cos(angle), np.sin(angle)
    y, x = np.mgrid[0:N, 0:N].astype(float)
    total, poids = np.zeros((N, N)), 0.0
    for pas in range(long):
        p = np.exp(-2.6 * pas / long)
        total += p * lire(grains, x, y)
        poids += p
        vx, vy = lire(dx, x, y), lire(dy, x, y)
        x, y = x + vx, y + vy                               # la pointe est devant : on remonte vers elle
    z = total / poids
    return z / np.percentile(z, 99)


def rayures(textures, poil: np.ndarray) -> np.ndarray:
    """Force des rayures (0 à 1) : traits qui partent du dos, ondulent, s'amincissent et se rompent vers le ventre ; bords peignés par le poil."""
    rng = np.random.default_rng(7)
    u, v = textures.grid(N, N)
    v = np.minimum(v, 1 - v)                                # 0 sur l'échine, 0.5 sous le ventre
    onde = 0.012 * textures.noise(N, N, 2.5, 5, 41) + 0.022 * (poil - poil.mean())
    fort = np.zeros((N, N))
    for i in range(RAYURES):
        pente, demi, bout = rng.uniform(-0.14, 0.04), rng.uniform(0.021, 0.029), rng.uniform(0.28, 0.40)
        centre = (i + 0.5 + rng.uniform(-0.12, 0.12)) / RAYURES + pente * v
        d = np.abs((u + onde - centre + 0.5) % 1 - 0.5)
        large = demi * np.clip((bout - v) / 0.15, 0, 1) ** 0.6 * (0.80 + 0.34 * np.sin(v * rng.uniform(30, 48) + rng.uniform(0, 6)))
        fort = np.maximum(fort, textures.smooth(0.006, -0.006, d - large) * (large > 0.002))
        if i % 2:                                           # trait court entre deux rayures
            centre, debut = centre + 0.5 / RAYURES, rng.uniform(0.06, 0.16)
            d = np.abs((u + onde - centre + 0.5) % 1 - 0.5)
            large = 0.011 * np.sqrt(np.clip(1 - ((v - debut - 0.08) / 0.08) ** 2, 0, 1))
            fort = np.maximum(fort, 0.7 * textures.smooth(0.005, -0.005, d - large) * (large > 0.001))
    return np.maximum(fort, 0.85 * textures.smooth(0.036, 0.020, v + 0.6 * onde))


def reduire(z: np.ndarray) -> np.ndarray:
    """Même poil, deux fois plus petit, quatre fois dans l'image."""
    return np.tile(z.reshape(N // 2, 2, N // 2, 2).mean((1, 3)), (2, 2))


def teinter(ton: np.ndarray) -> np.ndarray:
    return np.dstack([ton, ton * (0.985 + 0.015 * ton), ton * (0.965 + 0.035 * ton)])


def main() -> None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import textures                                         # Pillow : absent de Blender, qui importe aussi ce fichier
    fin, moyen, large = meches(textures, 71, 46, 3.4, 0.5, 0.3), meches(textures, 81, 62, 5.5, 0.7, 0.34), meches(textures, 91, 90, 11, 0.4, 0.4)
    z = np.clip(np.maximum(0.8 * fin, moyen) * 0.72 + 0.4 * large, 0, 1.15)
    ton = 0.8 + 0.2 * np.clip(z, 0, 1) ** 0.75 + 0.012 * textures.noise(N, N, 5, 5, 95)
    textures.save("fur_color", teinter(ton), 74)
    textures.save("fur_normal", textures.normal_map(z, 1.5), 64)
    petit = reduire(z)
    fort = rayures(textures, petit)[..., None]
    textures.save("tabby_color", teinter(reduire(ton)) * (1 - fort * (0.30, 0.36, 0.41)), 74)
    textures.save("tabby_normal", textures.normal_map(petit, 1.0), 46)


if __name__ == "__main__":
    main()
