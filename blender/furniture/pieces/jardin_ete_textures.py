"""Eau de piscine, calculée ici (aucune image tierce) : public/textures/lib/water_normal.webp et water_color.webp.

    /usr/bin/python3 blender/furniture/pieces/jardin_ete_textures.py        (numpy + Pillow ; environ 3 s)

Une même surface ridée donne les deux images : son relief (matière « water ») et la dentelle de lumière qu'elle dessine au fond du bassin
(matière « pool »), obtenue en suivant quatre millions de rayons déviés par les rides. Une image couvre 1,7 × 1,7 m et se répète sans raccord.
"""
import os
import sys

import numpy as np

N = 512                                                     # côté des images (pixels)
RAYONS = 2048                                               # rayons de lumière par côté
VAGUES = (3.4, 7.6)                                         # nombre de vagues sur un côté d'image : rides de 22 à 50 cm
TAU = 2 * np.pi


def rides(n: int, graine: int, bas: float, haut: float, nombre: int = 42) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Somme de petites vagues périodiques de toutes directions, `bas` à `haut` par côté d'image. Rend hauteur et pentes (écart de la hauteur = 1)."""
    rng = np.random.default_rng(graine)
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n
    h, px, py = (np.zeros((n, n)) for _ in range(3))
    for _ in range(nombre):
        k, a = rng.uniform(bas, haut), rng.uniform(0, TAU)
        kx, ky, phase = round(k * np.cos(a)), round(k * np.sin(a)), rng.uniform(0, TAU)
        ample = 1 / max(1.0, np.hypot(kx, ky)) ** 1.25
        arg = TAU * (kx * u + ky * v) + phase
        h += ample * np.cos(arg)
        px -= ample * TAU * kx * np.sin(arg)
        py -= ample * TAU * ky * np.sin(arg)
    e = h.std()
    return h / e, px / e, py / e


def reseau(graine: int, distance: float) -> np.ndarray:
    """Lumière au fond : chaque rayon tombe un peu à côté, selon la pente de l'eau ; on compte les rayons par pixel (moyenne 1)."""
    _, px, py = rides(RAYONS, graine, *VAGUES)
    v, u = (np.mgrid[0:RAYONS, 0:RAYONS] + 0.5) / RAYONS
    i, j = (np.floor(((x - distance * p) % 1.0) * N).astype(int) % N for x, p in ((u, px), (v, py)))
    return np.bincount((j * N + i).ravel(), minlength=N * N).reshape(N, N) * (N / RAYONS) ** 2


def adoucir(z: np.ndarray, px: float) -> np.ndarray:
    """Flou périodique de `px` pixels."""
    f = np.fft.fftfreq(N)
    return np.real(np.fft.ifft2(np.fft.fft2(z) * np.exp(-2 * (np.pi * px) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))))


def main() -> None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import textures                                         # Pillow : absent de Blender, qui importe aussi ce fichier
    filet = 1 - np.exp(-0.62 * np.maximum(adoucir(reseau(12, 0.00115), 1.2) - 0.5, 0))       # mailles de lumière, sans blanc brûlé
    t = np.clip(0.8 * filet + 0.55 * adoucir(filet, 10), 0, 1)
    textures.save("water_color", np.dstack([0.62 + 0.38 * t, 0.77 + 0.23 * t, 0.81 + 0.19 * t]), 80)
    grandes, petites = rides(N, 12, *VAGUES)[0], rides(N, 5, 9, 17)[0]
    textures.save("water_normal", textures.normal_map(grandes + 0.2 * petites, 5.0), 82)


if __name__ == "__main__":
    main()
