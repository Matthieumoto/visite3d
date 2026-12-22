"""L'eau au jardin : piscines hors sol, spa, pataugeoire, douche solaire. (Ombre, assises et cuisine d'été : jardin_ete.py.)

Un bassin a deux peaux : le fond (matière « pool »), peint de plus en plus bleu avec la profondeur, où dansent les reflets, et l'eau (matière « water »),
transparente et à peine ridée. Les deux images viennent de jardin_ete_textures.py.
"""
import math

from mathutils import Vector, noise

from kit import Kit, at_z, bm_prism, linear, oval, piece, rounded_rect, smooth_path
from pieces.bains import serviette_pliee
from pieces.exterieur import METAUX, TECK, TECKS, nuance
from pieces.jardin_abris import lame
from pieces.repas import coudes, decoupe
from pieces.salon import semis

PVC, TUBE, INOX = "lib_plastic", "lib_lacquer", "lib_steel"
CORAIL, CREME, JAUNE = "#e8694f", "#fbf4e6", "#f3c02f"
HAUT = Vector((0, 0, 1))


# --------------------------------------------------------------------------- l'eau

def melange(a: tuple, b: tuple, t: float) -> tuple:
    """Entre deux couleurs linéaires, t de 0 à 1."""
    t = min(1.0, max(0.0, t))
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def fond(k: Kit, contour: list, z0: float, zo: float, z1: float, sec: str = "#a9d3e2", clair: str = "#b9f0ec", profond: str = "#4bb9cb", arrondi: float = 0.05) -> object:
    """Liner d'un bassin vu de dedans, du bord (z1) au fond (z0), eau à zo : clair sous la surface, de plus en plus bleu en descendant.
    z0 >= 0.11 : le site dessine l'ombre de contact au ras du sol, mais tirée vers l'œil ; de loin, elle noircirait un fond plus bas."""
    rayon = max(math.hypot(x, y) for x, y in contour)
    bas = 1 - arrondi / rayon
    anneaux = [at_z(contour, z1), at_z(contour, zo + 0.006), at_z(contour, zo - 0.002), at_z(contour, zo - 0.35 * (zo - z0)), at_z(contour, z0 + arrondi), at_z(contour, z0 + 0.2 * arrondi, k=0.4 + 0.6 * bas), at_z(contour, z0, k=bas)]
    o = k.loft([*anneaux, *(at_z(contour, z0, k=q) for q in (0.72, 0.4)), [(0, 0, z0)]], "lib_pool", caps=(False, False), grain=0, soft=True)
    a, b, c, d = linear(sec), linear(clair), linear(profond), Vector([k.rng.uniform(-9, 9) for _ in range(3)])

    def ton(x: float, y: float, z: float) -> tuple:
        if z > zo:
            return a
        t = ((zo - z) / (zo - z0)) ** 0.7
        return melange(b, c, t + 0.16 * noise.noise(Vector((x, y, 0)) * 0.9 + d))
    return k.paint(o, ton)


def eau(k: Kit, contour: list, z: float, couleur: str = "#1fa3b8", bord: str = "#6fd3d6", ample: float = 0.005, taille: float = 0.42, anneaux: tuple = (1, 0.86, 0.68, 0.48, 0.26)) -> object:
    """Surface de l'eau dans un contour convexe : rides douces, plate au bord, un peu plus claire contre la paroi."""
    d = Vector([k.rng.uniform(-9, 9) for _ in range(3)])

    def point(x: float, y: float, q: float) -> tuple:
        calme = min(1.0, (1 - q) * 5)
        return x * q, y * q, z + ample * calme * (noise.noise(Vector((x * q, y * q, 0)) / taille + d) + 0.5 * noise.noise(Vector((x * q, y * q, 3)) / taille * 2.2 + d))
    o = k.loft([*([point(x, y, q) for x, y in contour] for q in anneaux), [point(0, 0, 0)]], "lib_water", caps=(False, False), grain=0, soft=True)
    a, b, rayon = linear(couleur), linear(bord), max(math.hypot(x, y) for x, y in contour)
    return k.paint(o, lambda x, y, _: melange(b, a, (rayon - math.hypot(x, y)) / (0.3 * rayon)))


def cercle2(r: float, n: int) -> list:
    """Cercle de rayon r, en x et y."""
    return oval(2 * r, 2 * r, n)


# --------------------------------------------------------------------------- ce qui flotte

def tore(k: Kit, R: float, r: float, z: float, mat: str, color: str | None = None, a0: float = 0.0, a1: float = math.tau, n: int = 40, m: int = 9, plat: float = 1.0, plis: float = 0.0) -> object:
    """Boudin gonflé couché autour de Z, de l'angle a0 à a1 ; plat = hauteur / largeur ; plis = fronces de la soudure, du côté de l'axe."""
    tour, anneaux = a1 - a0 >= math.tau - 1e-6, []
    for i in range(n if tour else n + 1):
        a = a0 + (a1 - a0) * i / n
        section = []
        for j in range(m):
            b = math.tau * j / m
            e = r * (1 - (plis * (0.5 + 0.5 * math.sin(math.tau * i / 2.02)) * max(0.0, -math.sin(b)) ** 2 if plis else 0))
            section.append(((R + e * math.sin(b)) * math.cos(a), (R + e * math.sin(b)) * math.sin(a), z + plat * r * math.cos(b)))
        anneaux.append(section)
    if tour:
        anneaux.append(anneaux[0])
    return k.loft(anneaux, mat, caps=(False, False), soft=True, color=color)


def bouee(k: Kit, x: float, y: float, z: float, R: float, r: float, tons: tuple, penche: tuple, n: int = 8, pas: int = 3) -> None:
    """Bouée rayée qui flotte, le tiers dans l'eau : n quartiers de couleur (`pas` facettes chacun) et la valve."""
    debut = len(k.parts)
    for i in range(n):
        tore(k, R, r, 0, PVC, tons[i % len(tons)], math.tau * i / n, math.tau * (i + 1) / n, pas, 10, 0.92)
    k.lathe([(0.011, 0), (0.011, 0.007), (0.008, 0.01), (0, 0.0105)], (R * 0.92, R * 0.38, 0.9 * r), PVC, 10, color=CREME)
    k.group(debut, (x, y, z), penche)


def matelas(k: Kit, at: tuple, rot: tuple, tons: tuple, long: float = 1.72, n: int = 5, r: float = 0.066) -> None:
    """Matelas pneumatique : boudins dans la longueur, oreiller en travers. at = centre, au milieu de l'épaisseur."""
    debut = len(k.parts)
    for i in range(n):
        y0 = (i - (n - 1) / 2) * 1.86 * r
        stations = ((-0.5, 0.25), (-0.492, 0.62), (-0.47, 0.92), (-0.43, 1), (-0.15, 1.01), (0.15, 1.01), (0.43, 1), (0.47, 0.92), (0.492, 0.62), (0.5, 0.25))
        k.loft([[(long * t, y0 + q * r * math.cos(b), 0.86 * q * r * math.sin(b)) for b in (math.tau * j / 8 for j in range(8))] for t, q in stations], PVC, soft=True, color=tons[i % len(tons)])
    large = n * 0.93 * r
    k.loft([[(0.462 * long + 0.088 * q * math.cos(b), t * large, 0.036 + 0.066 * q * math.sin(b)) for b in (math.tau * j / 9 for j in range(9))] for t, q in ((1, 0.3), (0.985, 0.7), (0.94, 0.97), (0.4, 1.02), (-0.4, 1.02), (-0.94, 0.97), (-0.985, 0.7), (-1, 0.3))],
           PVC, soft=True, color=tons[0])
    k.group(debut, at, rot)


def canard(k: Kit, x: float, y: float, z: float, cap: float, e: float = 1.0, ton: str = JAUNE) -> None:
    """Canard de bain qui flotte ; z = la ligne d'eau, cap = où il regarde (degrés), e = échelle."""
    debut = len(k.parts)
    corps = k.sphere(0.06, (0, 0, -0.022), PVC, scale=(1.22, 0.94, 0.8), sub=3, color=ton)
    for v in corps.data.vertices:                             # queue relevée, poitrail rond
        if v.co.x < -0.02:
            q = -v.co.x - 0.02
            v.co.z += 9 * q * q
            v.co.y *= 1 - 7 * q
    k.sphere(0.0385, (0.036, 0, 0.055), PVC, sub=3, scale=(1, 0.96, 0.98), color=ton)
    for s in (-1, 1):
        aile = k.sphere(0.034, (-0.012, s * 0.05, 0.004), PVC, scale=(1.25, 0.34, 0.68), sub=2, color=ton, rot=(0, 12, 0))
        for v in aile.data.vertices:
            v.co.z += 6 * max(0, -v.co.x) ** 2
    k.loft([[(px, w * math.cos(b), 0.088 + pz + h * math.sin(b)) for b in (math.tau * j / 8 for j in range(8))] for px, pz, w, h in ((0.066, 0, 0.013, 0.0095), (0.078, 0.0005, 0.0155, 0.0075), (0.09, 0.003, 0.0135, 0.005), (0.096, 0.005, 0.007, 0.003))],
           PVC, soft=True, color="#ea7a24")
    semis(k, [(Vector((0.063, s * 0.0215, 0.105)), Vector((0.75, s * 0.6, 0.28)).normalized()) for s in (-1, 1)], 0.0052, 0.0022, PVC, 9, "#1c1b1b")
    k.group(debut, (0, 0, 0), (0, 0, 0), e)
    k.group(debut, (x, y, z), (0, 0, cap))


def tong(k: Kit, x: float, y: float, z: float, cap: float, pied: int, semelle: str, bride: str) -> None:
    """Tong posée : semelle de mousse, bride en V. pied = 1 à droite, -1 à gauche ; cap = 0 : la pointe vers -Y."""
    debut = len(k.parts)
    demi = [(-0.036, -0.118), (0.0, -0.135), (0.034, -0.117), (0.047, -0.075), (0.043, -0.025), (0.034, 0.03), (0.036, 0.09), (0.02, 0.125), (0.0, 0.131), (-0.02, 0.125), (-0.036, 0.09), (-0.034, 0.03), (-0.041, -0.03), (-0.047, -0.08)]
    k.add(bm_prism([(pied * px, py) for px, py in demi][::pied], 0.017, 0.004, 1), PVC, color=semelle)
    for s in (-1, 1):
        k.tube([(pied * -0.006, -0.083, 0.016), (pied * -0.004, -0.076, 0.03), (pied * -0.004 + s * 0.022, -0.045, 0.043), (s * 0.041, 0.0, 0.032), (s * 0.041, 0.02, 0.013)], [0.0035, 0.004, 0.006, 0.0055, 0.004], PVC, seg=6, color=bride)
    k.group(debut, (x, y, z), (0, 0, cap))


# --------------------------------------------------------------------------- piscines

@piece("piscine_ronde_360", "Piscine ronde tubulaire", "outdoor", "outdoor_decor", variants=[("bleu", "Bleu", "#3f86b4"), ("gris", "Gris clair", "#b7bcbd"), ("sable", "Sable", "#cbb592"), ("anthracite", "Anthracite", "#4a5054")], styles=["bord-de-mer", "contemporain"],
       tags=["jardin", "piscine", "hors sol", "tubulaire", "ronde", "eau", "baignade", "été", "bouée", "échelle", "terrasse"])
def piscine_ronde_360(k: Kit) -> None:
    m, R, zr, zo, n = "tint_plastic", 1.745, 0.866, 0.79, 60      # rayon de la toile, axe du tube haut, niveau de l'eau, points du tour

    def toile(i: int, z: float, gonfle: float = 1.0) -> tuple:      # l'eau pousse la toile entre deux montants
        t, a = ((i % 5) / 5), math.radians(15 + 6 * i)
        r = R + gonfle * 0.034 * math.sin(math.pi * t) ** 1.2 * math.sin(math.pi * min(1, (z + 0.03) / 0.87)) ** 0.7
        return r * math.cos(a), r * math.sin(a), z
    peau = k.loft([[toile(i, z, g) for i in range(n)] for z, g in ((0, 0.4), (0.05, 1.3), (0.18, 1.15), (0.36, 1), (0.56, 0.9), (0.74, 0.7), (0.85, 0.2))], m, caps=(False, False), soft=True)
    k.paint(peau, lambda x, y, z: (0.8 + 0.2 * min(1, z / 0.12),) * 3)
    sangle = [[tuple(q * c for q, c in zip((1.0016, 1.0016, 1), toile(i, z, 1.13))) for i in range(n)] for z in (0.2, 0.238)]
    k.loft(sangle, "lib_plastic", caps=(False, False), color="#e9ecec")
    for i in range(12):
        a = math.radians(15 + 30 * i)
        c, s = math.cos(a), math.sin(a)
        tore(k, R + 0.004, 0.0345, zr, m, None, a + math.radians(2.7), a + math.radians(27.3), 3, 8)          # fourreau : la toile enroulée sur le tube
        k.lathe([(0.034, 0), (0.036, 0.02), (0.0215, 0.036), (0.0215, 0.775), (0.0275, 0.778), (0.0275, 0.862)], ((R + 0.031) * c, (R + 0.031) * s, 0), TUBE, 8, color="#e4e7e7")
        k.tube([((R + 0.006) * math.cos(a + d), (R + 0.006) * math.sin(a + d), zr) for d in (-0.05, 0.05)], 0.0305, TUBE, seg=9, color="#e4e7e7")
    fond(k, cercle2(R - 0.012, 40), 0.12, zo, zr)
    eau(k, cercle2(R - 0.013, 40), zo)

    for s in (-1, 1):                                         # échelle à cheval sur le bord
        x = s * 0.225
        ligne = coudes([(x * 1.13, -R - 0.44, 0.0), (x, -R - 0.13, 1.03), (x, -R - 0.09, 1.2), (x, -R + 0.13, 1.2), (x, -R + 0.17, 1.03), (x * 1.116, -R + 0.394, 0.135)], 0.085, 3)
        k.tube(ligne, 0.0165, TUBE, seg=8, color="#e4e7e7")
        k.cyl(0.024, 0.022, 0.035, (x * 1.13, -R - 0.44, 0), "lib_plastic", seg=12, color="#5b6468")
    for z in (0.26, 0.52, 0.78):
        for cote, bas in ((-1, 0.44), (1, 0.42)):
            y = -R + cote * (0.13 + (bas - 0.13) * (1 - z / 1.03)) + (0 if cote < 0 else 0.03 * (1 - z))
            k.box((0.47, 0.085, 0.026), (0, y, z - 0.026), "lib_plastic", r=0.006, seg=1, color="#5b6468")
    bouee(k, 0.42, 0.38, zo + 0.045, 0.335, 0.108, (CORAIL, CREME), (3, -4, 20))
    bouee(k, -0.72, 0.62, zo + 0.03, 0.2, 0.07, (JAUNE, JAUNE), (-3, 2, 0), 4, 4)


@piece("piscine_bois_500", "Piscine en bois", "outdoor", "outdoor_decor", variants=[*TECKS, ("miel", "Pin miel", "#cf9f63")], styles=["jardin", "scandinave", "contemporain", "bord-de-mer"], budget=7000,
       tags=["jardin", "piscine", "hors sol", "bois", "rectangulaire", "eau", "baignade", "été", "margelle", "escalier", "terrasse"])
def piscine_bois_500(k: Kit) -> None:
    m, a, b, haut, zo, k.net = "tint_oak", 2.38, 1.38, 1.122, 1.0, True          # demi-longueur et demi-largeur des murs, dessous de margelle, niveau de l'eau
    rang = (haut - 0.012) / 8
    for i in range(8):                                        # madriers croisés aux angles
        z, ton = 0.012 + rang * (i + 0.5), "#e4dccf" if i == 0 else "#ffffff"
        for s in (-1, 1):
            for q in (-1, 1):
                lame(k, (0.0015 * q, s * b, z), (q * (a + 0.075), s * b, z), rang - 0.004, 0.044, m, coin=0.004, color=nuance(k, ton, 0.16), coupes=(0.96,))
            lame(k, (s * a, -b - 0.075, z), (s * a, b + 0.075, z), rang - 0.006, 0.0445, m, up=(1, 0, 0), coin=0.004, color=nuance(k, ton, 0.16), coupes=(0.05, 0.95))
    vis = []
    for s in (-1, 1):                                         # raidisseurs et leurs tirefonds
        for x in (-1.25, 0, 1.25):
            lame(k, (x, s * (b + 0.057), 0), (x, s * (b + 0.057), haut), 0.095, 0.07, m, bas=0.82, coin=0.005)
            vis += [(Vector((x, s * (b + 0.092), z)), Vector((0, s, 0))) for z in (0.16, 0.55, 0.94)]
        lame(k, (s * (a + 0.057), 0, 0), (s * (a + 0.057), 0, haut), 0.095, 0.07, m, up=(1, 0, 0), bas=0.82, coin=0.005)
        vis += [(Vector((s * (a + 0.092), 0, z)), Vector((s, 0, 0))) for z in (0.16, 0.55, 0.94)]
    semis(k, vis, 0.013, 0.006, INOX, 8)
    for c0, c1 in ((0, 0.148), (0.153, 0.3)):                 # margelle : deux planches côte à côte, coupées d'onglet
        for s in (-1, 1):
            x0, y0, x1, y1 = 2.5 - c0, 1.5 - c0, 2.5 - c1, 1.5 - c1
            for coin in (((-x0 + 0.002, -y0), (x0 - 0.002, -y0), (x1 - 0.002, -y1), (-x1 + 0.002, -y1)), ((x0, -y0 + 0.002), (x0, y0 - 0.002), (x1, y1 - 0.002), (x1, -y1 + 0.002))):
                k.prism([(s * x, s * y) for x, y in coin], 0.028, (0, 0, haut), m, 0.004, color=nuance(k, force=0.1))

    paroi = decoupe([(-a + 0.026, -b + 0.026), (a - 0.026, -b + 0.026), (a - 0.026, b - 0.026), (-a + 0.026, b - 0.026)], 0.48)
    fond(k, paroi, 0.12, zo, haut + 0.004, sec="#bcd9de")
    eau(k, paroi, zo, ample=0.007, taille=0.5)

    xe, l = 1.25, 0.36                                        # escalier de bois : limons, quatre marches, mains courantes
    pied, tete = Vector((0, -2.5, 0.0)), Vector((0, -1.5, 1.12))
    for s in (-1, 1):
        x = xe + s * (l + 0.018)
        k.add(bm_prism([(-2.52, 0), (-2.24, 0), (-1.503, 0.86), (-1.503, 1.115), (-1.6, 1.115), (-2.52, 0.13)], 0.034, 0.003, 1), m, (x - 0.017, 0, 0), (90, 0, 90), nuance(k), grain=0)
        for t in (0.13, 0.86):
            p = pied.lerp(tete, t)
            lame(k, (x + s * 0.034, p.y, p.z - 0.08), (x + s * 0.034, p.y, p.z + 0.78), 0.062, 0.034, m, up=(1, 0, 0), coin=0.004)
        p, q = pied.lerp(tete, 0.04) + Vector((x + s * 0.034, 0, 0.8)), pied.lerp(tete, 0.95) + Vector((x + s * 0.034, 0, 0.8))
        lame(k, p, q, 0.05, 0.075, m, up=(0, -0.75, 0.67), coin=0.01)
    for i in range(4):
        z, y = 0.225 * (i + 1), -2.38 + 0.2025 * i
        for dy in (-0.058, 0.058):
            lame(k, (xe - l, y + dy, z - 0.014), (xe + l, y + dy, z - 0.014), 0.111, 0.028, m, up=(0, 0, 1), coin=0.004)

    for s in (-1, 1):                                         # échelle d'inox dans l'eau
        x = xe + s * 0.21
        k.tube(coudes([(x, -b + 0.0, haut + 0.028), (x, -b + 0.0, haut + 0.62), (x, -b + 0.28, haut + 0.62), (x, -b + 0.28, 0.16)], 0.13, 6), 0.019, INOX, seg=9)
        k.lathe([(0.042, 0), (0.042, 0.004), (0.022, 0.012)], (x, -b, haut + 0.028), INOX, 14)
    for z in (0.3, 0.55, 0.8):
        k.box((0.42, 0.075, 0.022), (xe, -b + 0.28, z), INOX, r=0.006, seg=1)
    matelas(k, (-0.75, 0.25, zo + 0.028), (0, 1.0, 24), (CORAIL, CREME))
    serviette_pliee(k, 0.4, 0.25, 0.062, (-2.02, -1.345, haut + 0.028), "lib_terry", "#f0b49a", 6, 3)


# --------------------------------------------------------------------------- spa

@piece("spa_190", "Spa carré à remous", "outdoor", "outdoor_decor", variants=[*TECKS, ("blanc", "Blanc", "#efece5")], styles=["contemporain", "japandi", "scandinave"],
       tags=["jardin", "terrasse", "spa", "jacuzzi", "bain à remous", "bulles", "eau", "détente", "baignade", "bois", "marchepied"])
def spa_190(k: Kit) -> None:
    m, coque, n, zo, k.net = "tint_oak", "lib_ceramic", 48, 0.725, True
    k.plate(1.7, 1.7, 0.05, (0, 0, 0), "lib_plastic_dark", corner=0.1, r=0.004)
    for t in range(4):                                        # habillage : lames à plat, montants d'angle arrondis
        debut = len(k.parts)
        for i in range(7):
            z = 0.095 + 0.0985 * i
            lame(k, (-0.8, -0.874, z), (0.8, -0.874, z), 0.0945, 0.022, m, color=nuance(k, force=0.15))
        k.add(bm_prism([(-0.795, -0.885), *((-0.795 + 0.09 * math.sin(-u), -0.795 - 0.09 * math.cos(u)) for u in (math.radians(15 * i) for i in range(1, 6))), (-0.885, -0.795), (-0.8, -0.8)][::-1], 0.69, 0.002, 1), "lib_plastic_dark", (0, 0, 0.05))
        k.group(debut, (0, 0, 0), (0, 0, 90 * t))
    k.loft([at_z(rounded_rect(1.72, 1.72, 0.05, 2), z) for z in (0.045, 0.76)], "lib_plastic_dark", caps=(False, False))

    def bosse(a: float) -> float:                             # accoudoirs moulés au milieu de chaque côté : quatre places d'angle
        return max(0.0, math.cos(4 * a)) ** 6

    def tour(w: float, p: float, z: float, creux: float = 0.0, leve: float = 0.0) -> list:
        return [(x * (1 - creux * bosse(math.atan2(y, x))), y * (1 - creux * bosse(math.atan2(y, x))), z + leve * bosse(math.atan2(y, x))) for x, y in oval(w, w, n, p)]
    peau = k.loft([tour(1.84, 11, 0.752), tour(1.9, 11, 0.762), tour(1.9, 11, 0.795), tour(1.875, 10.5, 0.815), tour(1.61, 5.8, 0.818), tour(1.565, 5.2, 0.8), tour(1.545, 5, zo + 0.004), tour(1.543, 5, zo - 0.004),
                   tour(1.52, 5, 0.6, 0.02), tour(1.44, 4.6, 0.45, 0.06, 0.05), tour(1.32, 4.2, 0.395, 0.1, 0.12), tour(0.98, 3.2, 0.385, 0.04, 0.1), tour(0.88, 3, 0.34), tour(0.76, 3, 0.125), [(0, 0, 0.115)]], coque, caps=(False, False), soft=True)
    blanc, clair, profond = linear("#ffffff"), linear("#a8e4e6"), linear("#3f9fb4")
    k.paint(peau, lambda x, y, z: blanc if z > zo else melange(clair, profond, (zo - z) / 0.5))

    jets = [(math.radians(45 + 90 * i), 0.8) for i in range(4)]      # l'eau bouillonne devant chaque dossier et au milieu
    bouillons = [(q * math.cos(a), q * math.sin(a), 0.3) for a, q in jets] + [(0.05, -0.04, 0.34)]
    d = Vector([k.rng.uniform(-9, 9) for _ in range(3)])

    def remous(x: float, y: float) -> float:                  # force du bouillon, de 0 (calme) à 1
        f = max(math.exp(-((x - a) ** 2 + (y - b) ** 2) / (0.42 * r * r)) for a, b, r in bouillons)
        return min(1, max(0, f * (1.05 + 0.75 * noise.noise(Vector((x, y, 0)) / 0.11 + d))))

    def surface(x: float, y: float) -> tuple:
        return x, y, zo + 0.02 * remous(x, y) + 0.007 * noise.noise(Vector((x, y, 5)) / 0.16 + d)
    bord = oval(1.542, 1.542, 44, 5)
    nappe = k.loft([*([surface(x * q, y * q) if q < 1 else (x, y, zo) for x, y in bord] for q in (1, 0.92, 0.81, 0.69, 0.56, 0.42, 0.27, 0.12)), [surface(0, 0)]], "lib_water", caps=(False, False), grain=0, soft=True)
    bleu, mousse = linear("#3cb4c4"), linear("#ffffff")
    k.paint(nappe, lambda x, y, _: melange(bleu, mousse, 1.25 * remous(x, y)))
    for r, nombre in ((0.017, 40), (0.011, 80), (0.0065, 90)):        # bulles à la surface, serrées là où ça bouillonne
        points = []
        while len(points) < nombre:
            a, b, l = k.rng.choice(bouillons)
            x, y = k.rng.gauss(a, 0.38 * l), k.rng.gauss(b, 0.38 * l)
            if max(abs(x), abs(y)) < 0.7 and remous(x, y) > 0.3:
                points.append((Vector(surface(x, y)) - HAUT * 0.002, HAUT))
        semis(k, points, r, 0.62 * r, coque, 6)

    vis = []
    for i in range(4):                                        # appuie-tête, buses dans les dossiers
        a = math.radians(45 + 90 * i)
        c, s = math.cos(a), math.sin(a)
        debut = len(k.parts)
        k.loft([[(x, y, z) for x, z in rounded_rect(0.24 * q, 0.095 * q, 0.03 * q, 3)] for y, q in ((0, 0.9), (0.01, 1), (0.03, 0.98), (0.042, 0.84))], "lib_plastic_dark", soft=True)
        k.group(debut, (0.925 * c, 0.925 * s, 0.772), (-14, 0, math.degrees(a) + 90))
        for t in (-0.18, -0.06, 0.06, 0.18):
            p = Vector((c * (0.905 - 0.25 * abs(t)) - s * t, s * (0.905 - 0.25 * abs(t)) + c * t, 0.6))
            vis.append((p, Vector((-c, -s, 0.12)).normalized()))
    semis(k, vis, 0.02, 0.007, INOX, 10)
    k.plate(0.19, 0.075, 0.006, (0, -0.873, 0.8165), "lib_plastic_dark", corner=0.02, r=0.002)      # commandes
    semis(k, [(Vector((x, -0.873, 0.8225)), HAUT) for x in (-0.06, -0.03, 0.03, 0.06)], 0.008, 0.002, INOX, 8)

    for y, h in ((-1.32, 0.2), (-1.08, 0.4)):                 # marchepied à deux marches
        for dy in (-0.056, 0.056):
            lame(k, (-0.36, y + dy, h - 0.014), (0.36, y + dy, h - 0.014), 0.108, 0.028, m, up=(0, 0, 1), coin=0.004)
        for i in range(2 if h > 0.3 else 1):
            lame(k, (-0.33, y - 0.09, h - 0.075 - 0.1 * i), (0.33, y - 0.09, h - 0.075 - 0.1 * i), 0.09, 0.02, m, color=nuance(k, "#e6ddd0"))
    for s in (-1, 1):
        k.add(bm_prism([(-1.42, 0), (-0.975, 0), (-0.975, 0.371), (-1.18, 0.371), (-1.18, 0.171), (-1.42, 0.171)], 0.028, 0.003, 1), m, (s * 0.316 - 0.014, 0, 0), (90, 0, 90), nuance(k), grain=0)


# --------------------------------------------------------------------------- petites eaux

@piece("pataugeoire", "Pataugeoire et ses canards", "outdoor", "outdoor_decor", variants=[("turquoise", "Turquoise", "#4fb3bd"), ("corail", "Corail", "#ea7d66"), ("jaune", "Jaune", "#f0c24d"), ("bleu", "Bleu", "#4f86bd")], styles=["jardin", "bord-de-mer"],
       tags=["jardin", "terrasse", "pataugeoire", "piscine", "gonflable", "enfant", "bébé", "jeux", "eau", "canard", "été"])
def pataugeoire(k: Kit) -> None:
    m, R, r, pas, zf, zo = "tint_plastic", 0.645, 0.062, 0.1, 0.11, 0.205          # zf = dessus du fond gonflé, zo = niveau de l'eau
    for i, mat in enumerate((m, PVC, m)):                     # trois boudins soudés, froncés du côté de l'eau
        tore(k, R, r, r + pas * i, mat, None, n=44, m=9, plis=0.05)
    pois = []
    for i in range(22):                                       # pois de couleur sur le boudin blanc
        a = math.tau * i / 22
        n0 = Vector((math.cos(a), math.sin(a), 0.0))
        pois.append((n0 * (R + r - 0.0006) + HAUT * (r + pas), n0))
    for j, ton in enumerate((CORAIL, JAUNE, "#3f8fb0")):
        semis(k, pois[j::3], 0.021, 0.0022, PVC, 12, ton)
    fond(k, cercle2(R - 0.012, 40), zf, zo, zo + 0.022, sec="#eaf7f4", clair="#d6f5ee", profond="#8fdcdc", arrondi=0.03)
    bosses = [(Vector((q * math.cos(a), q * math.sin(a), zf + 0.0005)), HAUT) for q, n in ((0.12, 5), (0.27, 10), (0.42, 16)) for a in (math.tau * (i + 0.5) / n for i in range(n))]
    semis(k, bosses, 0.05, 0.02, "lib_pool", 9, "#c3efe9")    # fond gonflé, à petits coussins
    eau(k, cercle2(R - 0.03, 40), zo, "#4cc1cc", "#a6e8e4", 0.004, 0.16, (1, 0.8, 0.55, 0.28))
    k.lathe([(0.012, 0), (0.012, 0.006), (0.009, 0.01), (0, 0.0105)], ((R + 0.02) * 0.94, (R + 0.02) * 0.34, 2 * r + 2 * pas - 0.004), PVC, 10, color=CREME)      # valve
    canard(k, -0.17, -0.13, zo, -58, 1.12)
    canard(k, 0.2, 0.12, zo, -120, 0.84)


@piece("douche_jardin", "Douche solaire de jardin", "outdoor", "outdoor_decor", variants=[METAUX[3], ("blanc", "Blanc", "#f0eee8"), METAUX[0], ("petrole", "Bleu pétrole", "#2f6478")], styles=["contemporain", "bord-de-mer", "jardin"],
       tags=["jardin", "terrasse", "douche", "solaire", "extérieure", "piscine", "caillebotis", "teck", "eau", "serviette", "tongs", "été"])
def douche_jardin(k: Kit) -> None:
    b, m, ch, z0, k.net = "lib_oak", "tint_lacquer", "lib_chrome", 0.046, True
    for y in (-0.33, 0, 0.33):                                # caillebotis : trois tasseaux, neuf lames
        k.box((0.76, 0.045, 0.024), (0, y, 0), b, r=0.002, seg=1, color=nuance(k, "#c9ad8c"))
    vis = []
    for i in range(9):
        x = -0.36 + 0.09 * i
        lame(k, (x, -0.4, z0 - 0.011), (x, 0.4, z0 - 0.011), 0.081, 0.022, b, up=(0, 0, 1), coin=0.003, color=nuance(k, TECK, 0.16))
        vis += [(Vector((x + e, y, z0)), HAUT) for y in (-0.33, 0.33) for e in (-0.02, 0.02)]
    semis(k, vis, 0.0042, 0.0006, ch, 6)

    yc = 0.27                                                 # colonne : réservoir en deux coques, col penché vers l'avant
    k.plate(0.24, 0.2, 0.006, (0, yc, z0), ch, corner=0.03, r=0.002)
    semis(k, [(Vector((sx * 0.1, yc + sy * 0.08, z0 + 0.006)), HAUT) for sx in (-1, 1) for sy in (-1, 1)], 0.009, 0.006, ch, 6)
    coupe = oval(0.17, 0.135, 24, 2.7)
    col = smooth_path([(0, yc, 1.45), (0, yc - 0.008, 1.72), (0, yc - 0.05, 1.96), (0, yc - 0.135, 2.115), (0, yc - 0.275, 2.18)], 0.05)
    axe = [Vector((0, yc, z)) for z in (z0 + 0.006, 0.45, 0.95)] + col
    fin = [max(0, i - len(axe) + len(col)) / (len(col) - 1) for i in range(len(axe))]            # il s'affine en montant
    k.sweep(axe, coupe, m, up=(0, -1, 0.001), scale=[(1 - 0.16 * t * t, 1 - 0.52 * t ** 1.7) for t in fin], tip=0.014, soft=True)
    for z in (0.075, 1.09):                                   # joints des coques
        k.loft([at_z(coupe, z + dz, 0, yc, q) for dz, q in ((0, 1.0), (0.001, 1.012), (0.007, 1.012), (0.008, 1.0))], "lib_plastic_dark", caps=(False, False))
    pomme = Vector((0, yc - 0.238, 2.1))
    k.tube([pomme + Vector((0, 0, 0.055)), pomme], 0.012, ch, seg=10)
    k.lathe([(0, 0), (0.086, 0), (0.09, 0.003), (0.09, 0.009), (0.082, 0.012), (0.03, 0.018), (0.018, 0.03), (0, 0.03)], pomme - Vector((0, 0, 0.024)), ch, 32)
    semis(k, [(pomme + Vector((q * math.cos(a), q * math.sin(a), -0.024)), -HAUT) for q, n in ((0.02, 6), (0.043, 12), (0.066, 18)) for a in (math.tau * i / n for i in range(n))], 0.0032, 0.002, "lib_plastic_dark", 5)
    y = yc - 0.066                                            # mitigeur et robinet rince-pieds
    k.lathe([(0.034, 0), (0.034, 0.004), (0.026, 0.008), (0.026, 0.036), (0.021, 0.042), (0, 0.043)], (0, y, 1.2), ch, 24, rot=(90, 0, 0))
    k.tube([(0, y - 0.036, 1.2), (0, y - 0.05, 1.235), (0, y - 0.052, 1.285)], [0.008, 0.007, 0.0055], ch, seg=8)
    k.lathe([(0.02, 0), (0.02, 0.004), (0.014, 0.007), (0.014, 0.03), (0, 0.031)], (0, y, 0.42), ch, 16, rot=(90, 0, 0))
    k.tube([(0, y - 0.018, 0.42), (0, y - 0.075, 0.418), (0, y - 0.095, 0.405), (0, y - 0.1, 0.38)], 0.0095, ch, seg=8, smooth=0.02)
    k.box((0.034, 0.009, 0.01), (0, y - 0.036, 0.415), ch, r=0.003, seg=1)

    k.tube(coudes([(0.075, yc, 1.52), (0.372, yc, 1.52), (0.372, yc, 1.545)], 0.02, 4), 0.0075, ch, seg=8)      # barre et serviette
    k.lathe([(0.02, 0), (0.02, 0.004), (0.01, 0.008)], (0.078, yc, 1.52), ch, 14, rot=(0, 90, 0))
    k.hung(0.25, 0.62, 0.55, (0.222, yc, 1.52), "lib_terry", bar=0.008, thick=0.012, wave=0.011, color="#f3e9d5", nx=7, bands=((0.05, 0.075, CORAIL), (0.095, 0.105, CORAIL)))
    tong(k, -0.235, -0.18, z0, 14, -1, "#f0e2c8", CORAIL)
    tong(k, -0.12, -0.2, z0, -4, 1, "#f0e2c8", CORAIL)
