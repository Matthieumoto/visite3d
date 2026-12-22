"""Feuillages serrés, calculés ici (aucune image tierce) : public/textures/lib/leaves_*.webp (feuilles) et needles_*.webp (aiguilles de pin).

    /usr/bin/python3 blender/furniture/pieces/feuillage_textures.py        (numpy + Pillow ; environ 15 s)

C'est la peau du cœur des haies, des buissons et des houppes (matières « leaves » et « needles »), vue entre les feuilles en relief de
vegetation.py. L'image se répète sans raccord et reste presque blanche : la couleur vient de la matière et des sommets. Une feuille entière,
couchée sur la ligne médiane, habille les feuilles en relief : nervure et pliure. Sur cette ligne, l'image retournée par le site montre la même.
"""
import os
import sys

import numpy as np

# Côté de l'image sur la plante (m), le « tileM » de la matière : 1 / côté doit rester entier.
TUILE = {"leaves": 0.25, "needles": 0.5}
# Feuille entière : point d'attache, d'où elle va vers u croissant, puis longueur et largeur (en part de l'image).
MODELE = {"leaves": (0.36, 0.5, 0.2, 0.108), "needles": (0.3, 0.5, 0.32, 0.012)}
CALCUL, IMAGE = 1024, 512    # côté calculé, puis réduit (pixels)
FOND = 0.16                  # ton du fond, entre les feuilles


def flou(z: np.ndarray, px: float) -> np.ndarray:
    """Flou gaussien d'une image qui se répète."""
    f = np.fft.fftfreq(z.shape[0])
    return np.real(np.fft.ifft2(np.fft.fft2(z) * np.exp(-2 * (np.pi * px) ** 2 * (f[None, :] ** 2 + f[:, None] ** 2))))


def ovale(a: np.ndarray) -> np.ndarray:
    """Demi-contour d'une feuille à pointe fine, de l'attache (0) à la pointe (1) ; 1 au plus large."""
    a = np.clip(a, 0, 1)
    return a ** 0.6 * (1 - a) ** 0.85 / 0.3742


def aiguille(a: np.ndarray) -> np.ndarray:
    return np.sqrt(np.clip((1 - a) * 4, 0, 1)) * np.clip(0.6 + 5 * a, 0, 1)


class Lit:
    """Feuilles posées une à une dans un tampon de profondeur : hauteur, pente et ton de la plus haute en chaque point."""

    def __init__(self, n: int = CALCUL) -> None:
        self.n = n
        self.haut = np.full((n, n), -0.05)
        self.pente = np.zeros((n, n, 2))
        self.ton = np.full((n, n, 3), FOND)

    def poser(self, attache, angle: float, long: float, large: float, base: float, nuance, contour=ovale, monte: float = 0.0, roule: float = 0.0,
              pli: float = 0.35, tombe: float = 0.2, dessus: bool = False) -> None:
        """monte, roule = pente le long de la nervure et en travers ; pli = V de part et d'autre ; tombe = pointe qui retombe."""
        n, co, si, nervee = self.n, np.cos(angle), np.sin(angle), contour is ovale
        bout = (attache[0] + long * co, attache[1] + long * si)
        cadre = [np.arange(int((min(a, b) - large) * n) - 1, int((max(a, b) + large) * n) + 2) for a, b in zip(attache, bout)]
        x, y = np.meshgrid((cadre[0] + 0.5) / n - attache[0], (cadre[1] + 0.5) / n - attache[1])
        p, q = x * co + y * si, -x * si + y * co
        demi = contour(p / long) * large / 2
        dans = (p > 0) & (p < long) & (np.abs(q) < demi)

        def nervures(p, q):
            travers = np.abs(q) / (large / 2)
            cotes = np.abs((p / long * 7 - travers * 0.95) % 1 - 0.5) * 2
            return nervee * np.exp(-(travers / 0.09) ** 2), nervee * np.clip((cotes - 0.8) / 0.2, 0, 1) * np.clip(1.1 - travers, 0, 1)

        def relief(p, q):
            milieu, cotes = nervures(p, q)
            return base + monte * p + roule * q - pli * np.abs(q) - tombe * p * p / long - 0.012 * long * (milieu + 0.45 * cotes)
        z, e = relief(p, q), 0.5 / n
        dp, dq = (relief(p + e, q) - relief(p - e, q)) / (2 * e), (relief(p, q + e) - relief(p, q - e)) / (2 * e)
        ligne, colonne = np.meshgrid(cadre[1] % n, cadre[0] % n, indexing="ij")
        vu = dans if dessus else dans & (z > self.haut[ligne, colonne])
        milieu, cotes = nervures(p, q)
        bord = np.clip((np.abs(q) / np.maximum(demi, 1e-6) - 0.72) / 0.28, 0, 1)
        clair = (0.86 + 0.14 * milieu + 0.05 * cotes - 0.1 * bord) * (0.82 + 0.18 * np.clip(p / long * 1.6, 0, 1))
        j, i = ligne[vu], colonne[vu]
        self.haut[j, i] = z[vu]
        self.pente[j, i] = np.stack([dp * co - dq * si, dp * si + dq * co], -1)[vu]
        self.ton[j, i] = clair[vu][:, None] * np.asarray(nuance)

    def images(self) -> tuple:
        """Couleur (ombre des creux comprise, en sRGB) et normales, réduites à la taille finale."""
        ombre = np.ones_like(self.haut)
        for px, creux, force in ((6, 0.02, 0.5), (18, 0.045, 0.5), (48, 0.08, 0.35)):
            ombre *= 1 - force * np.clip((flou(self.haut, px) - self.haut) / creux, 0, 1)
        normales = np.dstack([-self.pente, np.ones_like(self.haut)])
        normales /= np.linalg.norm(normales, axis=2, keepdims=True)
        pas = self.n // IMAGE
        couleur, normales = (im.reshape(IMAGE, pas, IMAGE, pas, 3).mean((1, 3)) for im in (self.ton * ombre[..., None], normales))
        srgb = np.where(couleur <= 0.0031308, couleur * 12.92, 1.055 * np.maximum(couleur, 1e-9) ** (1 / 2.4) - 0.055)
        return srgb[::-1], (normales / np.linalg.norm(normales, axis=2, keepdims=True) * 0.5 + 0.5)[::-1]


def semis(i: int, rng: np.random.Generator) -> np.ndarray:
    """Point i d'une suite R2 un peu secouée : autant de feuilles partout, sans trou."""
    return np.array([i * 0.7548777, i * 0.5698403]) % 1 + rng.normal(0, 0.02, 2)


def feuilles(nombre: int = 450, graine: int = 5) -> Lit:
    """Feuilles jetées dans tous les sens, les dernières au-dessus et plus claires, puis la feuille entière."""
    rng, lit = np.random.default_rng(graine), Lit()
    for i in range(nombre):
        t, long = i / nombre, 0.165 * rng.uniform(0.75, 1.15)
        ton = (0.48 + 0.52 * t) * rng.uniform(0.84, 1.04)
        nuance = ton * np.array([1 + rng.normal(0, 0.05), 1, 1 + rng.normal(-0.02, 0.06)])
        angle = rng.uniform(0, 2 * np.pi)
        lit.poser(semis(i, rng) - 0.45 * long * np.array([np.cos(angle), np.sin(angle)]), angle, long, long * rng.uniform(0.46, 0.56), 0.12 * t, nuance,
                  monte=rng.uniform(-0.1, 0.45), roule=rng.normal(0, 0.28), pli=rng.uniform(0.2, 0.5), tombe=rng.uniform(0.2, 0.55))
    u, v, *taille = MODELE["leaves"]
    lit.poser((u, v), 0.0, *taille, 0.15, (1.0, 1.0, 0.97), monte=0.1, pli=0.3, tombe=0.3, dessus=True)
    return lit


def aiguilles(nombre: int = 110, graine: int = 8) -> Lit:
    """Pousses de pin vues du dessus : des étoiles d'aiguilles sur deux rangs, les plus hautes devant, puis l'aiguille entière."""
    rng, lit = np.random.default_rng(graine), Lit()
    for i in range(nombre):
        t, centre, long, phase = i / nombre, semis(i, rng), 0.15 * rng.uniform(0.8, 1.15), rng.uniform(0, 2 * np.pi)
        for rang, (n, monte) in enumerate(((17, 0.15), (13, 0.55))):
            for j in range(n):
                ton = (0.42 + 0.58 * t) * rng.uniform(0.8, 1.05) * (0.92 + 0.08 * rang)
                nuance = (ton * (1 + rng.normal(0, 0.05)), ton, ton * (1 + rng.normal(0, 0.05)))
                lit.poser(centre, phase + rang + 2 * np.pi * (j + rng.uniform(-0.35, 0.35)) / n, long * rng.uniform(0.85, 1.1) * (1 - 0.25 * rang), 0.0095,
                          0.16 * t + 0.01 * rang, nuance, aiguille, monte=monte + rng.uniform(-0.1, 0.1), pli=0.9, tombe=0.35)
    u, v, *taille = MODELE["needles"]
    lit.poser((u, v), 0.0, *taille, 0.3, (1.0, 1.0, 1.0), aiguille, pli=0.5, tombe=0.1, dessus=True)
    return lit


def main() -> None:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from textures import save                                # Pillow : absent de Blender, qui importe aussi ce fichier
    for nom, lit, qualite in (("leaves", feuilles(), 74), ("needles", aiguilles(), 60)):
        couleur, normales = lit.images()
        save(f"{nom}_color", couleur, qualite)
        save(f"{nom}_normal", normales, qualite)


if __name__ == "__main__":
    main()
