"""Rangements du salon : meubles télé, buffets, bibliothèques. Ce qui fait vivre la pièce (piano, platine, poêle, paravent) est dans ambiance.py.

Objets de garniture partagés avec les tables : livres debout, penchés ou en pile, vases, cadres, bougies, boîtes, paniers, plantes.
Papier, reliures, cires et petits objets partagent « lib_paper », teinté par sommet : une étagère garnie ne coûte qu'un matériau.
"""
import math

from mathutils import Vector

from kit import at_z, bm_prism, piece, rounded_rect, smooth_path
from pieces.cuisine import tasse, verre
from pieces.cuisine_objets import feuille, melange
from pieces.salon import pieds

BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d"), ("blanc", "Blanc", "#efece5")]
LAQUES = [("blanc", "Blanc", "#f1efe9"), ("sauge", "Vert sauge", "#9dab92"), ("bleu", "Bleu nuit", "#3f5063"), ("sable", "Sable", "#cdbda4")]
RELIURES = ("#8d9a86", "#e6dcc6", "#b0674a", "#59697a", "#c7a05c", "#2f3b45", "#d3bfa6", "#7d4c3b", "#a7b3bc", "#efe8da", "#66735f", "#b98b78", "#43504a", "#ddd5c6")


# --------------------------------------------------------------------------- objets de garniture

def livre(k, at, ep, h, p, couleur, rot=(0, 0, 0), titre=None):
    """Livre debout, dos vers -Y : couverture en U, bloc de pages, étiquette. at = milieu du bas."""
    debut, e, a, b = len(k.parts), 0.0022, ep / 2, p / 2
    u = [(-a, b), (-a, 0.003 - b), (0.003 - a, -b), (a - 0.003, -b), (a, 0.003 - b), (a, b), (a - e, b), (a - e, e + 0.001 - b), (e - a, e + 0.001 - b), (e - a, b)]
    k.add(bm_prism(u, h, 0), "lib_paper", color=couleur)
    k.box((ep - 2 * e - 0.0004, p - 0.007, h - 0.007), (0, 0.0005, 0.0035), "lib_paper", r=0, color="#f3ecdc")
    if titre:
        x, y, z0, z1 = ep * 0.34, -b - 0.0004, h * 0.62, h * 0.8
        k.sheet([[(-x, y, z0), (x, y, z0)], [(-x, y, z1), (x, y, z1)]], "lib_paper", color=titre)
    k.group(debut, at, rot)


def rangee(k, x0, x1, y, z, haut, prof=0.17, penche=0, palette=RELIURES):
    """Livres serrés de x0 à x1, dos à y (vers -Y) ; penche = nombre de livres qui s'appuient au bout. Rend l'abscisse atteinte."""
    x, rng, dernier = x0, k.rng, haut * 0.85
    place = x1 - (0.075 + 0.03 * penche if penche else 0)
    couleur = None
    while True:
        ep = rng.choice((0.014, 0.018, 0.021, 0.026, 0.034))
        if x + ep > place:
            break
        dernier = haut * rng.uniform(0.74, 0.97)
        p = min(prof, dernier * rng.uniform(0.68, 0.76))
        couleur = rng.choice([c for c in palette if c != couleur])
        livre(k, (x + ep / 2, y + p / 2 + rng.uniform(0, 0.007), z), ep, dernier, p, couleur, titre=rng.choice(("#efe4c8", "#2c2f31", "#c9a55c", None)))
        x += ep + 0.0008
    for i in range(penche):
        ep, h, a = rng.choice((0.016, 0.021)), haut * rng.uniform(0.76, 0.9), math.radians(13 - 1.5 * i)
        base = x + (min(dernier, h) * math.tan(a) if i == 0 else 0.0012)
        p = min(prof, h * 0.7)
        livre(k, (base + ep / 2 * math.cos(a), y + p / 2, z + ep / 2 * math.sin(a)), ep, h, p, rng.choice(palette), (0, -math.degrees(a), 0), "#efe4c8")
        x, dernier = base + ep / math.cos(a), h
    return x


def pile(k, x, y, z, livres, cap=0.0):
    """Livres couchés, dos vers -Y. livres = [(long, profondeur, épaisseur, couleur), …] du bas vers le haut. Rend la hauteur atteinte."""
    for long, p, ep, couleur in livres:
        debut = len(k.parts)
        livre(k, (-long / 2, 0, ep / 2), ep, long, p, couleur, (0, 90, 0), "#efe4c8" if ep > 0.02 else None)
        k.group(debut, (x, y, z), (0, 0, cap + k.rng.uniform(-5, 5)))
        z += ep + 0.0006
    return z


VASES = {
    "soliflore": ((0.2, 0), (0.25, 0.02), (0.29, 0.14), (0.27, 0.32), (0.17, 0.5), (0.085, 0.66), (0.07, 0.86), (0.095, 1)),
    "boule": ((0.24, 0), (0.33, 0.04), (0.5, 0.26), (0.54, 0.46), (0.47, 0.68), (0.3, 0.86), (0.2, 0.93), (0.215, 1)),
    "jarre": ((0.2, 0), (0.25, 0.02), (0.36, 0.3), (0.4, 0.56), (0.35, 0.78), (0.22, 0.9), (0.2, 0.94), (0.25, 1)),
    "cylindre": ((0.27, 0), (0.29, 0.015), (0.3, 0.3), (0.3, 0.7), (0.29, 0.95), (0.295, 1)),
}


def vase(k, at, h, forme="soliflore", mat="lib_ceramic", color=None, seg=24, fin=0):
    """fin = pas de lissage du profil, en part de la hauteur (0 = profil simple) : pour un vase vu de près."""
    profil = [(p.x, p.y) for p in smooth_path([(r, z, 0) for r, z in VASES[forme]], fin)] if fin else VASES[forme]
    pts = [(r * h, z * h) for r, z in profil]
    col, bas = pts[-1][0], pts[-2]
    return k.lathe([(0, 0.001), *pts, (col - 0.0035, h), (max(0.004, bas[0] - 0.004), bas[1]), (max(0.003, bas[0] - 0.005), h * 0.8), (0, h * 0.79)], at, mat, seg, color=color)


def bougie(k, at, r, h, color="#f1e8d6"):
    k.lathe([(0, 0), (r, 0), (r, h - 0.003), (r - 0.003, h), (r * 0.7, h - 0.002), (0, h - 0.004)], at, "lib_paper", 20, color=color)
    k.tube([(at[0], at[1], at[2] + h - 0.005), (at[0] + 0.0012, at[1], at[2] + h + 0.008)], 0.0009, "lib_paper", seg=5, color="#3a322c")


def cadre(k, at, w, h, mat="lib_oak", rot=(0, 0, 0), motif=("#c98a62", "#7f8f7c", "#2f3b45"), color=None):
    """Petit cadre à passe-partout et dessin abstrait, face à -Y ; at = milieu du bas de la face."""
    debut, b = len(k.parts), 0.014
    k.front(w, h, (0, 0, 0), mat, 0.016, b, 0.006, 0.0015, color=color)
    k.box((w - 2 * b - 0.002, 0.0006, h - 2 * b - 0.002), (0, 0.0052, b + 0.001), "lib_paper", r=0)
    for i, (dx, dz, rr) in enumerate(((-0.08, 0.6, 0.17), (0.09, 0.44, 0.14), (-0.02, 0.31, 0.11))[:len(motif)]):
        k.disc(rr * 2 * w * 0.8, rr * 2 * h * 0.72, 0.0006, (dx * w, 0.0052 - 0.0006 * (i + 1), dz * h), "lib_paper", r=0, n=16, rot=(90, 0, 0), color=motif[i])
    k.group(debut, at, rot)


def boite(k, at, w, d, h, color, mat="lib_paper", etiquette=True):
    """Boîte de rangement à couvercle débordant."""
    x, y, z = at
    k.box((w - 0.006, d - 0.006, h - 0.03), (x, y, z), mat, r=0.0015, seg=1, color=color)
    k.box((w, d, 0.034), (x, y, z + h - 0.034), mat, r=0.002, seg=1, color=color)
    if etiquette:
        k.box((min(0.07, w * 0.3), 0.001, 0.034), (x, y - d / 2 + 0.0027, z + h * 0.3), "lib_paper", r=0)


def panier(k, at, w, d, h, mat="lib_rattan", coin=0.05, evase=0.06, color=None, anses=True):
    """Panier tressé ouvert, bord roulé et poignées."""
    c, (x, y, z) = rounded_rect(w, d, coin, 4), at
    q = 1 - evase
    k.loft([at_z(c, zz, k=s) for zz, s in ((0, q * 0.97), (0.006, q), (h * 0.5, (1 + q) / 2), (h, 1), (h, 1 - 0.012 / w), (h * 0.5, (1 + q) / 2 - 0.016 / w), (0.012, q - 0.02 / w))], mat, at, soft=True, color=color)
    k.tube(at_z(c, h, k=0.995), 0.0065, mat, at, 6, True, color=color)
    for s in (-1, 1) if anses else ():
        k.tube([(x + s * w / 2, y - 0.045, z + h * 0.86), (x + s * (w / 2 + 0.018), y - 0.032, z + h * 0.97), (x + s * (w / 2 + 0.02), y, z + h * 1.02), (x + s * (w / 2 + 0.018), y + 0.032, z + h * 0.97), (x + s * w / 2, y + 0.045, z + h * 0.86)],
               0.006, mat, seg=6, smooth=0.03, color=color)


def roulette(k, x, y, z, r=0.03, large=0.02, cap=0.0, chape="lib_metal_black", bande="lib_rubber", seg=20):
    """Roulette à chape, sous un meuble dont le dessous est à la hauteur z."""
    debut, d = len(k.parts), r * 0.35
    k.cyl(r, r, large, (-large / 2, d, r), bande, seg=seg, bevel=0.003, rot=(0, 90, 0))
    k.cyl(r * 0.45, r * 0.45, large + 0.008, (-large / 2 - 0.004, d, r), chape, seg=12, bevel=0.001, rot=(0, 90, 0))
    for s in (-1, 1):
        k.prism([(-r * 0.3, r * 0.15), (r * 0.3, r * 0.15), (r * 0.95, z - r - 0.006), (-r * 0.75, z - r - 0.006)], 0.0025, (s * (large / 2 + 0.0035) - 0.00125, d - 0.0, r * 0.85), chape, r=0, rot=(90, 0, 90))
    k.box((large + 0.012, r * 1.5, 0.004), (0, d * 0.9, z - 0.01), chape, r=0.0008, seg=1)
    k.cyl(r * 0.5, r * 0.5, 0.0065, (0, 0, z - 0.0065), chape, seg=14, bevel=0.001)
    k.group(debut, (x, y, 0), (0, 0, cap))


def cache_pot(k, at, r, h, mat="lib_stoneware", color=None, seg=26, terre="lib_soil"):
    """terre = "lib_paper" quand le meuble compte déjà ses six matériaux."""
    k.lathe([(0, 0), (r * 0.76, 0), (r * 0.8, 0.004), (r, h - 0.004), (r - 0.002, h), (r - 0.007, h), (r * 0.93, h * 0.84), (0, h * 0.86)], at, mat, seg, color=color)
    k.lathe([(r * 0.92, h * 0.87), (r * 0.5, h * 0.895), (0, h * 0.89)], at, terre, 16, color=None if terre == "lib_soil" else "#3a2c22")


def retombante(k, at, tiges=6, long=0.34, mat="lib_leaf", r=0.05, bord=None, taille=0.055, tige="lib_leaf"):
    """Pothos : tiges qui passent le bord du pot et retombent, feuilles en cœur. at = dessus de la terre.
    bord = y du chant de l'étagère : les tiges tombent devant, sans la traverser."""
    lignes, (x, y, z) = [], at
    for i in range(tiges):
        a = -math.pi / 2 + (i / (tiges - 1) - 0.5) * (5.6 if bord is None else 2.2) + k.rng.uniform(-0.12, 0.12)
        chute, c, s = long * k.rng.uniform(0.5, 1), math.cos(a), math.sin(a)
        yb = y + s * (r + 0.045) if bord is None else min(y + s * (r + 0.045), bord - 0.016)
        pts = smooth_path([(x + c * r * 0.2, y + s * r * 0.2, z), (x + c * r * 0.8, y + s * r * 0.8, z + 0.04), (x + c * (r + 0.03), (y + s * (r + 0.03) + yb) / 2, z + 0.012), (x + c * (r + 0.045), yb, z - chute * 0.45), (x + c * (r + 0.04), yb + 0.004, z - chute)], 0.056)
        lignes.append(pts)
        for j, p in enumerate(pts[1:]):
            feuille(k, p, math.degrees(a) + (55 if j % 2 else -55) + k.rng.uniform(-15, 15), 20 if j < 3 else -20, taille * k.rng.uniform(0.8, 1.1), taille * 0.75, mat, n=2, creux=0.12)
    for i in range(6):
        a = math.tau * i / 6 + 0.4
        feuille(k, (x + math.cos(a) * r * 0.25, y + math.sin(a) * r * 0.25, z), math.degrees(a), 62, taille * 1.5, taille * 0.85, mat, n=3, creux=0.12)
    k.strands(lignes, 0.0016, tige, 3)


def buche(k, a, b, r, fendue=0, n=10):
    """Bûche de a à b : écorce autour, bois de bout au cœur plus sombre. fendue = 1 ou -1 : quartier, faces de fente claires."""
    a, b = Vector(a), Vector(b)
    axe, tour = (b - a).normalized(), k.rng.uniform(0, math.tau)
    if fendue:
        arc = [tour + math.radians(-48 + 24 * i) for i in range(5)]
        coeur = (-0.55 * r * math.cos(tour), -0.55 * r * math.sin(tour))
        contour = [coeur] + [(r * math.cos(t), r * math.sin(t)) for t in arc]
        k.sweep([a, b], contour, "lib_paper", up=(0.05, 0.03, 1), tip=0, color="#d8b888")
        k.sweep([a + axe * 0.002, b - axe * 0.002], [(q * r * math.cos(t), q * r * math.sin(t)) for q, l in ((1.045, arc), (0.96, arc[::-1])) for t in l], "lib_bark", up=(0.05, 0.03, 1), tip=0)
        return
    contour = [(r * (1 + 0.07 * math.sin(3 * t + tour)) * math.cos(t), r * (1 + 0.05 * math.cos(2 * t + tour)) * math.sin(t)) for t in [math.tau * i / n for i in range(n)]]
    k.sweep([a, b], contour, "lib_bark", up=(0.05, 0.03, 1), tip=0)
    for p, s in ((a, -1), (b, 1)):
        bout = k.sweep([p + axe * s * e for e in (-0.004, 0.0012, 0.0015, 0.0017)], [(u * s * 0.9, v * 0.9) for u, v in contour], "lib_paper", up=(0.05, 0.03, 1), scale=[(1, 1), (1, 1), (0.64, 0.64), (0.2, 0.2)], tip=0)
        k.paint(bout, lambda x, y, z: melange("#a97a4b", "#e6d0a4", (Vector((x, y, z)) - p).cross(axe).length / (0.85 * r)))


# --------------------------------------------------------------------------- éléments de meubles

def corps(k, x0, x1, y0, y1, z0, z1, mat, ep=0.019, fond=None):
    """Caisse ouverte devant : dessus et dessous filants, côtés entre les deux, fond mince en retrait."""
    xc, yc, w, d, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, z1 - z0 - 2 * ep
    for z in (z0, z1 - ep):
        k.box((w, d, ep), (xc, yc, z), mat, r=0.002, seg=1, grain=0)
    for x in (x0 + ep / 2, x1 - ep / 2):
        k.box((ep, d, h), (x, yc, z0 + ep), mat, r=0.0015, seg=1, grain=2)
    k.box((w - 2 * ep, 0.005, h), (xc, y1 - 0.01, z0 + ep), fond or mat, r=0, grain=0)


def tablette(k, x0, x1, y0, y1, z, mat, ep=0.018):
    """Étagère ; z = dessus."""
    return k.box((x1 - x0, y1 - y0, ep), ((x0 + x1) / 2, (y0 + y1) / 2, z - ep), mat, r=0.0015, seg=1, grain=0)


def montant(k, x, y0, y1, z0, z1, mat, ep=0.018):
    """Séparation verticale, x = son milieu."""
    return k.box((ep, y1 - y0, z1 - z0), (x, (y0 + y1) / 2, z0), mat, r=0.0015, seg=1, grain=2)


def porte(k, x0, x1, z0, z1, y, mat, panneau=None, large=0.04, ep=0.02):
    """Porte à cadre et panneau rapporté (cannage, verre, grillage) : face avant à y, fil du bois dans le sens de chaque pièce."""
    w, h, xc = x1 - x0, z1 - z0, (x0 + x1) / 2
    for s in (-1, 1):
        k.box((large, ep, h), (xc + s * (w - large) / 2, y + ep / 2, z0), mat, r=0.002, seg=1, grain=2)
    for z in (z0, z1 - large):
        k.box((w - 2 * large, ep, large), (xc, y + ep / 2, z), mat, r=0.002, seg=1, grain=0)
    if panneau:
        k.box((w - 2 * large + 0.002, 0.004, h - 2 * large + 0.002), (xc, y + 0.009, z0 + large - 0.001), panneau, r=0)


def ossature(k, x0, x1, z0, z1, trous, y, mat, ep=0.016):
    """Cadre de façade percé pour des portes et des tiroirs encastrés : trous = [(x0, x1, z0, z1), …], face avant à y."""
    def rect(a, b, c, d):
        return [(a, c), (b, c), (b, d), (a, d)]
    k.holes(rect(x0, x1, z0, z1), [rect(*t) for t in trous], ep, (0, y + ep, 0), mat, r=0.0015, rot=(90, 0, 0))


def lattes(k, x0, x1, z0, z1, y, mat, pas=0.02, creux=0.008, ep=0.018, jour=0.32):
    """Façade à lattes verticales, face avant à y : n lattes séparées par des rainures (jour = part du pas)."""
    n = max(2, round((x1 - x0) / pas))
    p = (x1 - x0) / n
    g, c = p * jour / 2, 0.0012
    poly = [(x1, y + ep), (x0, y + ep), (x0, y + creux)]
    for i in range(n):
        a, b = x0 + p * i + g, x0 + p * (i + 1) - g
        poly += [(a, y + creux), (a, y + c), (a + c, y), (b - c, y), (b, y + c), (b, y + creux)]
    return k.add(bm_prism([*poly, (x1, y + creux)], z1 - z0, 0), mat, (0, 0, z0), grain=2)


def cannelures(contour, pas, creux, n=4):
    """Contour fermé (trigo) habillé de demi-ronds de largeur `pas` : tambour cannelé de forme libre, une rainure sur le premier point."""
    P = [Vector(p) for p in contour]
    lon = [0.0]
    for a, b in zip(P, P[1:] + P[:1]):
        lon.append(lon[-1] + (b - a).length)
    m, j, out = round(lon[-1] / pas) * n, 0, []
    for i in range(m):
        s = lon[-1] * i / m
        while lon[j + 1] < s:
            j += 1
        t = (P[(j + 1) % len(P)] - P[j]).normalized()
        p = P[j] + t * (s - lon[j]) + Vector((t.y, -t.x)) * creux * abs(math.sin(math.pi * i / n)) ** 0.8
        out.append((p.x, p.y))
    return out


def plateau(k, w, d, coin, z, ep, mat, biseau=0.014, n=6, grain=0, color=None):
    """Plateau aux angles arrondis : chant adouci, dessous en biseau. z = dessous, ep = épaisseur.
    Le dernier rang, à plat, garde au dessus des normales bien verticales (reflets nets sur un plateau plan)."""
    rangs = [(2 * biseau, z), (0.003, z + ep * 0.5), (0, z + ep * 0.6), (0, z + ep - 0.004), (0.0025, z + ep - 0.0012), (0.008, z + ep), (0.014, z + ep)]
    return k.loft([at_z(rounded_rect(w - e, d - e, max(0.002, coin - e / 2), n), zz) for e, zz in rangs], mat, grain=grain, color=color)


def bouton(k, at, r=0.012, mat="lib_brass"):
    """Bouton de porte ou de tiroir, léger ; at = point de la façade (vers -Y)."""
    k.lathe([(0, 0), (r * 0.45, 0), (r * 0.4, 0.011), (r, 0.017), (r * 0.96, 0.024), (0, 0.0285)], at, mat, 12, rot=(90, 0, 0))


def dessus(k, w, d, z, mat, coin=0.012, x=0.0, y=0.0):
    """Plateau mouluré de style : doucine sous le chant, angle adouci. z = dessous, épaisseur 29 mm."""
    moulure = ((0.026, 0), (0.024, 0.005), (0.012, 0.01), (0.006, 0.016), (0.0055, 0.0185), (0.001, 0.02), (0, 0.024), (0.0015, 0.0275), (0.006, 0.029), (0.0095, 0.029))
    return k.loft([at_z(rounded_rect(w - 2 * e, d - 2 * e, max(0.002, coin - e / 2), 4), z + dz, x, y) for e, dz in moulure], mat, grain=0)


def grillage(k, x0, x1, z0, z1, y, mat="lib_metal_black", pas=0.03, r=0.0012):
    """Grillage losangé tendu dans un cadre."""
    w, h, lignes = x1 - x0, z1 - z0, []
    for i in range(1, int((w + h) / pas) + 1):
        t = i * pas
        (a, b), (c, d) = (min(t, w), max(0, t - w)), (max(0, t - h), min(t, h))
        lignes += [[(x0 + a, y, z0 + b), (x0 + c, y, z0 + d)], [(x1 - a, y + 0.002, z0 + b), (x1 - c, y + 0.002, z0 + d)]]
    return k.strands(lignes, r, mat, 3)


def boitier(k, at, w=0.32, d=0.22, h=0.045):
    """Box ou platine télé, témoin allumé."""
    x, y, z = at
    k.box((w, d, h - 0.004), (x, y, z + 0.004), "lib_plastic_dark", r=0.004)
    k.box((w - 0.04, d - 0.04, 0.005), (x, y, z), "lib_plastic_dark", r=0)
    k.box((0.007, 0.001, 0.0022), (x + w * 0.4, y - d / 2 - 0.0004, z + h * 0.5), "lib_paper", r=0, color="#8fd08a")


# --------------------------------------------------------------------------- meubles télé et télévisions

@piece("meuble_tv_lattes_160", "Meuble télé à lattes", "storage", "media", variants=BOIS, styles=["scandinave"], tags=["salon", "meuble télé", "lattes", "chêne", "portes coulissantes", "bas"])
def meuble_tv_lattes_160(k):
    b = "tint_oak"
    pieds(k, (-0.69, 0.69), (-0.135, 0.135), 0.155, b, r0=0.02, r1=0.0125, ecart=0.022)
    corps(k, -0.8, 0.8, -0.2, 0.2, 0.15, 0.5, b, ep=0.022)
    for s in (-1, 1):
        montant(k, s * 0.262, -0.168, 0.185, 0.172, 0.478, b)
        lattes(k, s * 0.5158 - 0.2598, s * 0.5158 + 0.2598, 0.1745, 0.4755, -0.194, b)
    tablette(k, -0.253, 0.253, -0.168, 0.185, 0.335, b)
    boitier(k, (-0.05, 0.02, 0.335))
    pile(k, -0.09, 0, 0.172, [(0.29, 0.22, 0.03, "#59697a"), (0.26, 0.19, 0.022, "#e6dcc6"), (0.24, 0.17, 0.018, "#b0674a")], cap=3)
    vase(k, (0.16, 0, 0.172), 0.125, "boule", "lib_stoneware", "#f0e9dd", fin=0.08)
    k.surface(0.5)


@piece("meuble_tv_laque_140", "Meuble télé laqué", "storage", "media", variants=LAQUES, tags=["salon", "meuble télé", "laqué", "tiroirs", "niche", "contemporain", "sans poignée"])
def meuble_tv_laque_140(k):
    m, o = "tint_lacquer", "lib_oak"
    k.box((1.26, 0.3, 0.06), (0, 0.02, 0), "lib_plastic_dark", r=0.002, seg=1)
    corps(k, -0.7, 0.7, -0.2, 0.2, 0.058, 0.45, m, ep=0.018)
    montant(k, 0.226, -0.1985, 0.189, 0.076, 0.432, m)
    k.box((0.899, 0.002, 0.356), (-0.2325, -0.176, 0.076), "lib_plastic_dark", r=0)     # noir dans les jeux et la prise de main
    for x, z, h in ((-0.45725, 0.0785, 0.1683), (-0.45725, 0.2497, 0.1683), (-0.00775, 0.0785, 0.3395)):
        k.front(0.4465, h, (x, -0.1985, z), m, r=0.0018)
    for z in (0.076, 0.426):                                 # niche doublée de chêne
        k.box((0.447, 0.384, 0.006), (0.4585, -0.005, z), o, r=0, grain=0)
    for x in (0.238, 0.679):
        k.box((0.006, 0.384, 0.344), (x, -0.005, 0.082), o, r=0, grain=2)
    k.box((0.435, 0.004, 0.344), (0.4585, 0.184, 0.082), o, r=0, grain=0)
    tablette(k, 0.241, 0.676, -0.188, 0.182, 0.272, o)
    boitier(k, (0.43, 0.02, 0.272), w=0.3)
    pile(k, 0.4, -0.01, 0.082, [(0.3, 0.23, 0.026, "#e6dcc6"), (0.27, 0.2, 0.02, "#8d9a86")], cap=-4)
    vase(k, (0.6, -0.02, 0.082), 0.13, "jarre", "lib_stoneware", "#c98f6c", fin=0.08)
    k.surface(0.45)


@piece("meuble_tv_indus_160", "Meuble télé atelier", "storage", "media", variants=[BOIS[0], BOIS[1], BOIS[2]], styles=["industriel"], tags=["salon", "meuble télé", "métal", "grillage", "bois", "atelier"], budget=6500)
def meuble_tv_indus_160(k):
    b, f, t = "tint_oak", "lib_metal_black", 0.025
    for x in (-0.775, 0.775):
        for y in (-0.175, 0.175):
            k.box((t, t, 0.52), (x, y, 0), f, r=0.002, seg=1)
        for z in (0.08, 0.495):
            k.box((t, 0.325, t), (x, 0, z), f, r=0.002, seg=1)
        k.box((0.012, 0.325, 0.39), (x, 0, 0.105), b, r=0.001, seg=1, grain=1)
    for x in (-0.27, 0.27):
        k.box((t, t, 0.39), (x, -0.175, 0.105), f, r=0.002, seg=1)
        k.box((0.016, 0.332, 0.374), (x, 0.0035, 0.122), b, r=0.001, seg=1, grain=1)
    for y in (-0.175, 0.175):
        for z in (0.08, 0.495):
            k.box((1.525, t, t), (0, y, z), f, r=0.002, seg=1)
    for i in range(3):
        k.box((1.6, 0.1325, 0.03), (0, -0.1338 + 0.1338 * i, 0.52), b, r=0.003, seg=1, color=("#ffffff", "#ece3d6", "#f7f1e8")[i])
    k.box((1.525, 0.342, 0.0195), (0, 0, 0.1035), b, r=0.001, seg=1, grain=0)      # repose sur le cadre, passe sous le fond : aucun jour
    k.box((1.525, 0.01, 0.374), (0, 0.171, 0.122), b, r=0, grain=0)
    tablette(k, -0.262, 0.262, -0.155, 0.166, 0.318, b)
    for s in (-1, 1):                                        # portes grillagées
        x0, x1 = sorted((s * 0.2855, s * 0.7595))
        for x in (x0 + 0.011, x1 - 0.011):
            k.box((0.022, 0.012, 0.384), (x, -0.179, 0.108), f, r=0.001, seg=1)
        for z in (0.108, 0.47):
            k.box((x1 - x0 - 0.044, 0.012, 0.022), ((x0 + x1) / 2, -0.179, z), f, r=0.001, seg=1)
        grillage(k, x0 + 0.02, x1 - 0.02, 0.128, 0.472, -0.178)
        k.handle((s * 0.297, -0.185, 0.3), length=0.1, vertical=True, r=0.0045, stand=0.022)
        for z in (0.15, 0.42):
            k.cyl(0.0055, 0.0055, 0.045, (s * 0.7625, -0.189, z), f, seg=10)
    panier(k, (-0.52, 0, 0.123), 0.38, 0.27, 0.2, coin=0.04)
    boite(k, (0.42, 0.01, 0.123), 0.24, 0.28, 0.16, "#b9a888")
    boite(k, (0.42, 0.01, 0.2834), 0.23, 0.27, 0.1, "#efe6d6")
    rangee(k, 0.565, 0.74, 0, 0.123, 0.27, prof=0.17, penche=0)
    boitier(k, (0.03, 0, 0.318), w=0.36, h=0.06)
    fin = rangee(k, -0.255, 0.05, -0.05, 0.123, 0.172, prof=0.14, penche=1)
    bougie(k, (max(0.14, fin + 0.06), -0.02, 0.123), 0.036, 0.07)
    k.surface(0.55)


STYLES_LAQUE = [("lin", "Blanc lin", "#ece6da"), ("gris", "Gris perle", "#c3c3bd"), ("sauge", "Vert sauge", "#9dab92"), ("bleu", "Bleu ardoise", "#64788a")]


def chantourne(k, demi, h, y, mat, ep=0.018, pied=0.12, haut=0.035):
    """Plinthe à pieds découpés en accolade, face avant à y."""
    arc = []
    for i in range(17):
        t = i / 16
        x = -(demi - pied) + 2 * (demi - pied) * t
        q = min(1, min(t, 1 - t) * 2 * (demi - pied) / 0.09)
        arc.append((x, (h - haut) * q * q * (3 - 2 * q)))
    k.prism([(-demi, 0), (-(demi - pied), 0), *arc[1:-1], (demi - pied, 0), (demi, 0), (demi, h), (-demi, h)], ep, (0, y + ep, 0), mat, r=0.0015, rot=(90, 0, 0))


@piece("meuble_tv_classique_150", "Meuble télé à moulures", "storage", "media", variants=STYLES_LAQUE, styles=["classique"], tags=["salon", "meuble télé", "moulures", "classique", "tiroir", "portes"])
def meuble_tv_classique_150(k):
    m, z0, z1 = "tint_lacquer", 0.08, 0.521
    chantourne(k, 0.735, z0, -0.197, m)
    for s in (-1, 1):
        k.box((0.018, 0.375, z0), (s * 0.726, 0.0125, 0), m, r=0.001, seg=1)
    corps(k, -0.72, 0.72, -0.175, 0.205, z0, z1, m, ep=0.02)
    baies = [(-0.675, -0.28, 0.115, 0.49), (0.28, 0.675, 0.115, 0.49), (-0.245, 0.245, 0.115, 0.235), (-0.245, 0.245, 0.262, 0.49)]
    ossature(k, -0.72, 0.72, z0, z1, baies, -0.191, m)
    k.box((1.476, 0.02, 0.012), (0, -0.19, z0 - 0.004), m, r=0.004)             # quart-de-rond au-dessus de la plinthe
    for x0, x1, a, b in baies[:3]:
        k.front(x1 - x0 - 0.005, b - a - 0.005, ((x0 + x1) / 2, -0.1885, a + 0.0025), m, t=0.016, frame=0.055 if b > 0.3 else 0.016, depth=0.007, r=0.0015)
    for x, z in ((-0.305, 0.31), (0.305, 0.31), (-0.12, 0.175), (0.12, 0.175)):
        bouton(k, (x, -0.1885 + (0.0 if z > 0.2 else 0.007), z))
    for s in (-1, 1):
        montant(k, s * 0.2625, -0.175, 0.194, 0.1, 0.501, m)
    tablette(k, -0.2535, 0.2535, -0.175, 0.194, 0.262, m)
    boitier(k, (-0.06, 0, 0.262), w=0.3)
    pile(k, -0.05, 0, 0.3075, [(0.24, 0.18, 0.02, "#7d4c3b"), (0.22, 0.16, 0.016, "#d3bfa6")], cap=2)
    vase(k, (0.17, 0, 0.262), 0.15, "soliflore", "lib_ceramic", fin=0.08)
    dessus(k, 1.5, 0.42, z1, "lib_oak")
    k.surface(0.55)


def ecran(k, z, y=0.0, w=1.23, h=0.71):
    """Téléviseur 55 pouces éteint : dalle de 9 mm à liseré fin, bloc électronique derrière. z = bas de la dalle."""
    k.box((w, 0.009, h), (0, y, z), "lib_metal_black", r=0.0025, seg=1)
    k.box((w - 0.008, 0.001, h - 0.02), (0, y - 0.0048, z + 0.0155), "lib_screen", r=0)
    k.loft([at_z(rounded_rect(w * 0.88 * q, h * 0.6 * q, 0.03, 4), t) for q, t in ((1, 0.003), (1, 0.014), (0.975, 0.03), (0.9, 0.044), (0.86, 0.046))], "lib_plastic_dark", (0, y, z + h * 0.4), rot=(-90, 0, 0))
    for i in range(7):                                       # ouïes d'aération
        k.box((0.3, 0.002, 0.003), (0, y + 0.0462, z + h * 0.48 + 0.012 * i), "lib_metal_black", r=0)
    k.box((0.012, 0.001, 0.002), (0, y - 0.0052, z + 0.0065), "lib_paper", r=0, color="#b8493c")


@piece("television_55", "Télévision sur pied", "decor", "decor", mount="surface", tags=["salon", "télévision", "télé", "écran", "55 pouces"])
def television_55(k):
    k.plate(0.52, 0.25, 0.008, (0, 0.01, 0), "lib_metal_black", corner=0.035, r=0.0025)
    k.box((0.15, 0.012, 0.3), (0, 0.054, 0.007), "lib_metal_black", r=0.003, rot=(1.5, 0, 0))
    k.box((0.22, 0.03, 0.05), (0, 0.045, 0.2), "lib_plastic_dark", r=0.004)
    ecran(k, 0.075)
    k.tube([(0.2, 0.046, 0.2), (0.17, 0.075, 0.1), (0.05, 0.095, 0.02), (0.02, 0.13, 0.004)], 0.003, "lib_plastic_dark", seg=6, smooth=0.03)


@piece("television_murale", "Télévision murale", "decor", "decor", mount="wall", mount_height=0.95, tags=["salon", "chambre", "télévision", "télé", "écran", "55 pouces", "barre de son"])
def television_murale(k):
    ecran(k, 0.085)
    k.box((0.42, 0.018, 0.3), (0, 0.054, 0.23), "lib_metal_black", r=0.002, seg=1)                 # patte murale
    c = rounded_rect(0.074, 0.052, 0.017, 4)                 # barre de son, face en tissu
    for x0, x1, mat, q, t in ((-0.462, 0.462, "lib_weave", 1.0, "#34363a"), (-0.475, -0.462, "lib_plastic_dark", 1.02, None), (0.462, 0.475, "lib_plastic_dark", 1.02, None)):
        k.loft([[(x, y * q, z * q) for y, z in c] for x in (x0, x1)], mat, (0, 0.024, 0.026), color=t)
    for x in (-0.3, 0.3):
        k.box((0.05, 0.012, 0.03), (x, 0.0605, 0.011), "lib_metal_black", r=0.001, seg=1)


# --------------------------------------------------------------------------- buffets

@piece("buffet_cannage_160", "Buffet en cannage", "storage", "sideboard", variants=BOIS, styles=["scandinave"], tags=["salon", "salle à manger", "buffet", "enfilade", "cannage", "chêne", "portes"])
def buffet_cannage_160(k):
    b = "tint_oak"
    corps(k, -0.8, 0.8, -0.21, 0.21, 0.16, 0.78, b, ep=0.024)
    montant(k, 0, -0.184, 0.195, 0.184, 0.756, b)
    for i in range(4):
        x = -0.776 + 0.388 * i
        porte(k, x + 0.0015, x + 0.3865, 0.1865, 0.7535, -0.2075, b, "lib_cane", large=0.038)
        bouton(k, (x + (0.3665 if i % 2 == 0 else 0.0215), -0.2075, 0.5), r=0.0095)
    for s in (-1, 1):                                        # piètement traîneau
        for y in (-0.165, 0.165):
            k.box((0.034, 0.034, 0.131), (s * 0.62, y, 0.0295), b, r=0.003, grain=2)
        k.box((0.034, 0.39, 0.03), (s * 0.62, 0, 0), b, r=0.004, grain=1)
    k.box((1.206, 0.022, 0.03), (0, 0, 0.115), b, r=0.003, seg=1)
    for s in (-1, 1):
        k.box((0.034, 0.296, 0.022), (s * 0.62, 0, 0.137), b, r=0.002, seg=1, grain=1)
    k.surface(0.78)


@piece("buffet_laque_140", "Buffet arrondi cannelé", "storage", "sideboard", variants=[LAQUES[1], LAQUES[0], LAQUES[2], ("terracotta", "Terracotta", "#b9785c")], styles=["classique", "scandinave"], tags=["salon", "salle à manger", "buffet", "laqué", "cannelé", "arrondi", "laiton"])
def buffet_laque_140(k):
    m, r, demi = "tint_lacquer", 0.198, 0.49
    arc = [math.pi * i / 16 for i in range(17)]
    contour = [(0, -r)] + [(demi + r * math.sin(a), -r * math.cos(a)) for a in arc] + [(-demi - r * math.sin(a), r * math.cos(a)) for a in arc]
    tambour = cannelures(contour, 0.0265, 0.0075)
    k.add(bm_prism(tambour, 0.6, 0), m, (0, 0, 0.158), grain=2)
    for z, ep in ((0.14, 0.02), (0.756, 0.024)):
        k.loft([at_z(rounded_rect(1.4 - 2 * e, 0.42 - 2 * e, 0.21 - e, 14), z + dz) for e, dz in ((0.005, 0), (0.0008, 0.0025), (0, 0.006), (0, ep - 0.006), (0.0008, ep - 0.0025), (0.005, ep), (0.0085, ep))], m)
    pas = (4 * demi + math.tau * r) / round((4 * demi + math.tau * r) / 0.0265)
    for x in (-18 * pas, 0, 18 * pas):                       # jeux des portes, au creux des cannelures
        k.box((0.003, 0.004, 0.594), (x, -r + 0.0005, 0.161), "lib_plastic_dark", r=0)
    demi_lune = [(0.052 * math.sin(math.pi * i / 14), 0.052 * math.cos(math.pi * i / 14)) for i in range(15)]
    for s in (-1, 1):
        k.prism([(s * (x + 0.0022), z) for x, z in demi_lune][::s], 0.007, (0, -r - 0.0065, 0.47), "lib_brass", r=0.0015, rot=(90, 0, 0))
        for y in (-0.115, 0.115):
            k.tube([(s * 0.565, y * 1.12, 0), (s * 0.545, y, 0.142)], [0.0085, 0.015], "lib_brass", seg=14)
    k.surface(0.78)


def plat(k, r, at, mat="lib_ceramic", color=None, rot=(0, 0, 0), seg=22):
    """Assiette simple, peu de facettes : pour les piles et les vitrines."""
    return k.lathe([(0, 0), (r * 0.58, 0), (r, 0.017), (r, 0.0195), (r * 0.6, 0.0055), (0, 0.005)], at, mat, seg, rot=rot, color=color)


def coupe(k, at, h=0.17, r=0.036, mat="lib_glass"):
    """Verre à pied."""
    return k.lathe([(0, 0), (r * 0.9, 0), (r * 0.9, 0.0015), (0.0045, 0.007), (0.0035, h * 0.42), (r * 0.72, h * 0.53), (r, h * 0.7), (r * 0.86, h), (r * 0.86 - 0.0015, h), (r - 0.002, h * 0.7), (0, h * 0.48)], at, mat, 12)


@piece("vaisselier", "Vaisselier vitré", "storage", "sideboard", variants=STYLES_LAQUE, styles=["classique"], tags=["salle à manger", "salon", "vaisselier", "vitrine", "vaisselle", "buffet haut", "classique"], budget=8000)
def vaisselier(k):
    m = "tint_lacquer"
    chantourne(k, 0.52, 0.08, -0.205, m, pied=0.1)
    for s in (-1, 1):
        k.box((0.018, 0.385, 0.08), (s * 0.511, 0.0125, 0), m, r=0.001, seg=1)
    corps(k, -0.505, 0.505, -0.185, 0.205, 0.08, 0.86, m, ep=0.02)
    bas = [(-0.468, -0.016, 0.115, 0.64), (0.016, 0.468, 0.115, 0.64), (-0.468, -0.016, 0.672, 0.828), (0.016, 0.468, 0.672, 0.828)]
    ossature(k, -0.505, 0.505, 0.08, 0.86, bas, -0.201, m)
    k.box((1.046, 0.02, 0.012), (0, -0.2, 0.076), m, r=0.004)
    for x0, x1, a, b in bas:
        k.front(x1 - x0 - 0.005, b - a - 0.005, ((x0 + x1) / 2, -0.1985, a + 0.0025), m, t=0.016, frame=0.062 if b - a > 0.3 else 0.018, depth=0.007, r=0.0015)
    for x, y, z in ((-0.045, -0.1985, 0.42), (0.045, -0.1985, 0.42), (-0.242, -0.1915, 0.75), (0.242, -0.1915, 0.75)):
        bouton(k, (x, y, z), r=0.0135)
    dessus(k, 1.06, 0.435, 0.86, "lib_oak")
    for s in (-1, 1):                                        # vitrine
        k.box((0.02, 0.295, 1.011), (s * 0.485, 0.0575, 0.889), m, r=0.0015, seg=1)
    lattes(k, -0.475, 0.475, 0.889, 1.9, 0.186, m, pas=0.079, creux=0.003, ep=0.012, jour=0.05)
    k.box((0.99, 0.295, 0.02), (0, 0.0575, 1.88), m, r=0.0015, seg=1)
    for z in (1.225, 1.55):
        tablette(k, -0.475, 0.475, -0.07, 0.185, z, m, ep=0.016)
    ossature(k, -0.495, 0.495, 0.889, 1.9, [(-0.46, 0.46, 0.918, 1.868)], -0.105, m)
    for s in (-1, 1):
        x0, x1 = sorted((s * 0.0015, s * 0.4575))
        porte(k, x0, x1, 0.9205, 1.8655, -0.1035, m, "lib_glass", large=0.042, ep=0.018)
        for z in (1.21, 1.535):
            k.box((x1 - x0 - 0.084, 0.012, 0.016), ((x0 + x1) / 2, -0.1, z), m, r=0.0015, seg=1)
        bouton(k, (s * 0.023, -0.1035, 1.36), r=0.009)
    corniche = ((0.495, 0.106, 1.9), (0.498, 0.109, 1.905), (0.5, 0.111, 1.915), (0.512, 0.123, 1.924), (0.526, 0.137, 1.934), (0.53, 0.141, 1.938), (0.53, 0.141, 1.95), (0.526, 0.137, 1.954))
    k.loft([[(-a, -b, z), (a, -b, z), (a, 0.205, z), (-a, 0.205, z)] for a, b, z in corniche], m)
    creme, bleu = "#f7f2e6", "#8fa3b3"
    for i, x in enumerate((-0.355, -0.12, 0.12, 0.355)):     # assiettes debout contre le fond
        plat(k, 0.108, (x, 0.166, 1.225 + 0.107), color=creme if i % 2 else bleu, rot=(80, 0, 0), seg=20)
    piles_plats = ((-0.33, 7, 0.125, creme), (0.33, 5, 0.105, bleu))
    for x, n, r, c in piles_plats:
        rebords = [(r - e, 0.017 + 0.0065 * i + dz) for i in range(n) for e, dz in ((0, 0), (0.005, 0.0035))]
        k.lathe([(0, 0), (r * 0.58, 0), *rebords, (r * 0.6, 0.0065 * n), (0, 0.0065 * n - 0.001)], (x, 0.05, 0.9), "lib_ceramic", 20, color=c)
    k.lathe([(0, 0), (0.05, 0), (0.044, 0.02), (0.1, 0.05), (0.118, 0.09), (0.112, 0.125), (0.118, 0.13), (0.075, 0.158), (0.012, 0.176), (0.02, 0.192), (0.012, 0.204), (0, 0.206)], (0, 0.05, 0.9), "lib_ceramic", 18, color=creme)
    for s in (-1, 1):
        k.tube([(s * 0.108, 0.05, 0.965), (s * 0.142, 0.05, 0.985), (s * 0.142, 0.05, 1.01), (s * 0.108, 0.05, 1.02)], 0.006, "lib_ceramic", seg=6, color=creme)
    for i, x in enumerate((-0.4, -0.31, -0.22)):
        coupe(k, (x, 0.03 + 0.05 * (i % 2), 1.55))
    for x, c in ((0.24, bleu), (0.36, creme)):
        tasse(k, (x, 0.05, 1.55), "lib_ceramic", c, r=0.038, h=0.07, seg=14)
    vase(k, (0, 0.06, 1.55), 0.22, "soliflore", "lib_ceramic", creme, seg=16)


def bouteille(k, at, h=0.29, r=0.038, mat="lib_glass_amber", color=None, etiquette="#efe6d0", bouchon="#2b2c2e"):
    """Bouteille sans marque : épaule ronde, étiquette unie, capsule."""
    x, y, z = at
    k.lathe([(0, 0.004), (r * 0.7, 0), (r, 0.004), (r, h * 0.56), (r * 0.86, h * 0.65), (r * 0.42, h * 0.74), (r * 0.34, h * 0.8), (r * 0.34, h * 0.94), (0, h * 0.94)], at, mat, 14, color=color)
    k.cyl(r * 0.4, r * 0.4, h * 0.1, (x, y, z + h * 0.9), "lib_paper", seg=12, color=bouchon)
    k.loft([[(x + (r + 0.0006) * math.sin(a), y - (r + 0.0006) * math.cos(a), z + h * q) for a in [math.radians(-70 + 20 * i) for i in range(8)]] for q in (0.18, 0.46)], "lib_paper", caps=(False, False), closed=False, color=etiquette)


@piece("bar_roulant", "Chariot bar", "storage", "sideboard", variants=[BOIS[1], BOIS[0], BOIS[2]], styles=["classique", "industriel"], tags=["salon", "salle à manger", "bar", "chariot", "roulettes", "laiton", "bouteilles", "verres"], budget=7000)
def bar_roulant(k):
    f, b = "lib_brass", "tint_oak"
    for y in (-0.18, 0.18):                                  # deux cadres tubulaires, poignées aux bouts
        for s, bas in ((-1, 0.1), (1, 0.045)):
            k.tube([(s * 0.33, y, bas), (s * 0.33, y, 0.73), (s * 0.337, y, 0.768), (s * 0.358, y, 0.8), (s * 0.385, y, 0.816), (s * 0.41, y, 0.82)], 0.009, f, seg=8)
    for x in (-0.41, 0.41):
        k.tube([(x, -0.186, 0.82), (x, 0.186, 0.82)], 0.0105, f, seg=9)
    for z in (0.2, 0.655):
        plateau(k, 0.7, 0.4, 0.03, z, 0.018, b, biseau=0.004, n=4)
        k.tube([(x, y, z + 0.062) for x, y in rounded_rect(0.678, 0.378, 0.03, 3)], 0.0045, f, seg=6, closed=True)
        k.strands([[(x, y, z + 0.017), (x, y, z + 0.062)] for x in (-0.18, 0.18) for y in (-0.189, 0.189)], 0.0035, f, 6)
    for y in (-0.2, 0.2):                                    # grandes roues à rayons
        for r, ep, mat, seg in ((0.1, 0.0085, "lib_rubber", 6), (0.09, 0.0045, f, 5)):
            k.tube([(-0.33 + r * math.cos(math.tau * i / 26), y, 0.1 + r * math.sin(math.tau * i / 26)) for i in range(26)], ep, mat, seg=seg, closed=True)
        k.strands([[(-0.33, y, 0.1), (-0.33 + 0.09 * math.cos(math.tau * i / 8), y, 0.1 + 0.09 * math.sin(math.tau * i / 8))] for i in range(8)], 0.0028, f, 4)
        k.cyl(0.018, 0.018, 0.026, (-0.33, y + 0.013, 0.1), f, seg=12, rot=(90, 0, 0))
        roulette(k, 0.33, y * 0.9, 0.052, r=0.021, large=0.016, chape=f, seg=12)
    k.tube([(-0.33, -0.2, 0.1), (-0.33, 0.2, 0.1)], 0.006, f, seg=7)
    z = 0.673
    bouteille(k, (-0.25, 0.09, z), 0.3, 0.038)
    bouteille(k, (-0.155, 0.115, z), 0.25, 0.044, color="#ffd9a0", etiquette="#2f3b45", bouchon="#c7a05c")
    bouteille(k, (-0.06, 0.1, z), 0.31, 0.036, mat="lib_glass", color="#dfeee6", etiquette="#e9e2d0", bouchon="#c9c9c4")
    k.lathe([(0, 0.001), (0.055, 0.001), (0.062, 0.006), (0.078, 0.14), (0.082, 0.146), (0.078, 0.147), (0.072, 0.138), (0.058, 0.02), (0, 0.018)], (0.22, 0.06, z), f, 20)
    for i in range(7):                                       # glaçons
        a = 137.5 * i
        k.box((0.026, 0.026, 0.024), (0.22 + 0.034 * math.cos(math.radians(a)) * (i > 0), 0.06 + 0.034 * math.sin(math.radians(a)) * (i > 0), z + 0.105 + 0.007 * (i % 3)), "lib_glass", r=0, rot=(20 * i, 13 * i, 31 * i))
    for x, y in ((-0.22, -0.09), (-0.12, -0.1), (-0.02, -0.085)):
        verre(k, (x, y, z), 0.035, 0.085, 14)
    for i, (x, y, c) in enumerate(((0.13, -0.1, "#e3c33e"), (0.185, -0.115, "#e8cd55"), (0.17, -0.07, "#dcbb3a"))):
        k.sphere(0.024, (x, y, z), "lib_paper", (1.18, 1, 0.95), sub=2, color=c, rot=(0, 0, 40 * i))
    z = 0.218
    for x, y in ((-0.25, 0.08), (-0.16, 0.1), (-0.21, -0.02), (-0.11, 0.01)):
        coupe(k, (x, y, z), 0.19, 0.038)
    pile(k, 0.15, 0.03, z, [(0.27, 0.2, 0.026, "#2f3b45"), (0.24, 0.17, 0.02, "#b0674a")], cap=-6)
    vase(k, (0.17, 0.03, z + 0.0475), 0.12, "boule", "lib_paper", "#efe6d6", seg=16)
    k.surface(0.673)


# --------------------------------------------------------------------------- bibliothèques et étagères

def vinyles(k, x0, x1, y, z, pas=0.0078):
    """Rangée de disques 33 tours, tranches vers -Y."""
    n = int((x1 - x0) / pas)
    for i in range(n):
        k.box((0.0036, 0.312, 0.311), (x0 + pas * (i + 0.5), y + 0.156 + k.rng.uniform(0, 0.006), z), "lib_paper", r=0, rot=(0, k.rng.uniform(-0.4, 0.9), 0), color=k.rng.choice(RELIURES))


@piece("bibliotheque_haute_80", "Bibliothèque haute garnie", "storage", "shelf", variants=BOIS, styles=["scandinave", "classique"], tags=["salon", "bureau", "bibliothèque", "livres", "étagères", "plante"], budget=7000)
def bibliotheque_haute_80(k):
    b, y0 = "tint_oak", -0.15
    k.box((0.76, 0.25, 0.062), (0, 0.015, 0), b, r=0.001, seg=1, grain=0)
    corps(k, -0.4, 0.4, y0, 0.15, 0.06, 2.02, b, ep=0.022)
    for z in (0.455, 0.82, 1.17, 1.49, 1.77):
        tablette(k, -0.3775, 0.3775, y0 + 0.003, 0.139, z, b, ep=0.02)
    panier(k, (-0.18, -0.005, 0.082), 0.34, 0.24, 0.21, coin=0.04)
    pile(k, 0.195, -0.01, 0.082, [(0.32, 0.235, 0.034, "#59697a"), (0.3, 0.22, 0.026, "#e6dcc6"), (0.28, 0.2, 0.032, "#b0674a"), (0.25, 0.18, 0.02, "#a7b3bc")])
    rangee(k, -0.365, 0.12, -0.105, 0.455, 0.315, 0.2, 1)
    vase(k, (0.26, 0, 0.455), 0.25, "jarre", "lib_stoneware", "#efe4d0", seg=20)
    rangee(k, -0.365, -0.04, -0.1, 0.82, 0.275, 0.19, 1)
    cadre(k, (0.2, 0.02, 0.8215), 0.18, 0.24, "lib_paper", (-9, 0, 0), color="#2c2f31")
    rangee(k, -0.365, 0.365, -0.095, 1.17, 0.255, 0.18, 2)
    haut = pile(k, -0.2, -0.02, 1.49, [(0.25, 0.18, 0.028, "#7d4c3b"), (0.23, 0.17, 0.02, "#efe8da"), (0.21, 0.15, 0.024, "#66735f")], cap=5)
    bougie(k, (-0.2, -0.02, haut), 0.03, 0.075)
    cache_pot(k, (0.2, -0.055, 1.49), 0.064, 0.115, color="#c98f6c", seg=18)
    retombante(k, (0.2, -0.055, 1.592), 6, 0.46, r=0.055, bord=y0)
    boite(k, (-0.22, 0, 1.77), 0.26, 0.23, 0.14, "#c9b796")
    boite(k, (0.06, 0, 1.77), 0.24, 0.23, 0.12, "#e9dfcb")
    vase(k, (0.28, -0.02, 1.77), 0.12, "boule", "lib_stoneware", "#d8cbb6", seg=18)
    k.surface(2.02)


@piece("bibliotheque_basse_120", "Bibliothèque basse à tiroirs", "storage", "shelf", variants=[BOIS[1], BOIS[0], BOIS[2], BOIS[3]], styles=["scandinave", "classique"], tags=["salon", "chambre", "bureau", "bibliothèque", "basse", "livres", "tiroirs"], budget=6500)
def bibliotheque_basse_120(k):
    b, y0 = "tint_oak", -0.165
    pieds(k, (-0.5, 0.5), (-0.105, 0.105), 0.135, b, r0=0.02, r1=0.012, ecart=0.02)
    corps(k, -0.6, 0.6, y0, 0.165, 0.13, 0.84, b, ep=0.022)
    tablette(k, -0.5775, 0.5775, y0 + 0.003, 0.154, 0.5, b, ep=0.02)
    montant(k, -0.12, y0 + 0.004, 0.154, 0.5, 0.818, b)
    montant(k, 0.17, y0 + 0.004, 0.154, 0.152, 0.48, b)
    k.box((0.398, 0.002, 0.327), (0.3785, y0 + 0.022, 0.1525), "lib_paper", r=0, color="#1d1b1a")
    for z in (0.1545, 0.3185):
        k.front(0.3945, 0.1605, (0.3785, y0 + 0.002, z), b, r=0.002)
        for s in (-1, 1):
            bouton(k, (0.3785 + s * 0.095, y0 + 0.002, z + 0.08), r=0.0095)
    fin = rangee(k, -0.57, -0.08, y0 + 0.045, 0.152, 0.295, 0.2, 1)
    boite(k, (max(0.055, fin + 0.11), 0, 0.152), 0.19, 0.24, 0.15, "#d9c9ad")
    rangee(k, -0.57, -0.16, y0 + 0.05, 0.5, 0.275, 0.19, 2)
    haut = pile(k, 0.05, 0, 0.5, [(0.28, 0.21, 0.028, "#e6dcc6"), (0.26, 0.19, 0.022, "#59697a"), (0.23, 0.17, 0.026, "#c7a05c")], cap=-3)
    bougie(k, (0.05, 0, haut), 0.034, 0.08)
    cadre(k, (0.27, 0.04, 0.5015), 0.15, 0.2, "lib_paper", (-9, 0, 0), ("#7f8f7c", "#c98a62"), color="#e9e0cf")
    vase(k, (0.46, 0, 0.5), 0.23, "soliflore", "lib_stoneware", "#f0e9dd", seg=24, fin=0.07)
    k.surface(0.84)


@piece("etagere_echelle", "Étagère échelle", "storage", "shelf", variants=BOIS, styles=["scandinave"], tags=["salon", "bureau", "salle de bains", "étagère", "échelle", "légère", "plante"], budget=6500)
def etagere_echelle(k):
    b = "tint_oak"

    def avant(z):                                            # montants avant penchés, pieds arrière droits
        return -0.2 + 0.27 * z / 1.8
    for s in (-1, 1):
        k.sweep([(s * 0.285, -0.2, 0), (s * 0.285, avant(1.8), 1.8)], (0.02, 0.038), b, up=(0, 1, 0), corner=0.005, n=1)
        k.box((0.02, 0.028, 1.74), (s * 0.285, 0.176, 0), b, r=0.004, seg=1, grain=2)
    for z in (0.24, 0.64, 1.02, 1.38, 1.71):
        y0 = avant(z) - 0.012
        tablette(k, -0.274, 0.274, y0, 0.189, z, b)
        k.box((0.548, 0.012, 0.03), (0, 0.183, z + 0.0002), b, r=0.002, seg=1, grain=0)
        for s in (-1, 1):
            k.box((0.012, 0.15 - y0, 0.022), (s * 0.268, (y0 + 0.17) / 2, z - 0.0402), b, r=0.001, seg=1, grain=1)
    panier(k, (-0.085, 0.005, 0.24), 0.33, 0.27, 0.21, coin=0.05)
    rangee(k, 0.105, 0.268, -0.06, 0.24, 0.3, 0.2)
    rangee(k, -0.262, 0.03, -0.02, 0.64, 0.26, 0.18, 1)
    vase(k, (0.155, 0.03, 0.64), 0.2, "jarre", "lib_stoneware", "#d8cbb6", seg=24, fin=0.08)
    pile(k, -0.12, 0.06, 1.02, [(0.24, 0.17, 0.026, "#8d9a86"), (0.22, 0.16, 0.02, "#e6dcc6")], cap=4)
    cadre(k, (0.13, 0.1, 1.0215), 0.16, 0.21, "lib_paper", (-9, 0, 0), color="#2c2f31")
    cache_pot(k, (0.12, 0.06, 1.38), 0.06, 0.105, color="#efe6d6", seg=18)
    retombante(k, (0.12, 0.06, 1.473), 6, 0.42, r=0.052, bord=avant(1.38) - 0.02)
    boite(k, (-0.13, 0.09, 1.38), 0.22, 0.16, 0.11, "#c9b796")
    bougie(k, (-0.09, 0.12, 1.71), 0.032, 0.09)
    bougie(k, (-0.17, 0.12, 1.71), 0.026, 0.06, "#c98f6c")
    vase(k, (0.12, 0.12, 1.71), 0.13, "boule", "lib_stoneware", "#c98f6c", seg=18)


@piece("etagere_cubes", "Étagère à cases", "storage", "shelf", variants=[BOIS[3], BOIS[0], BOIS[1], BOIS[2]], styles=["scandinave", "industriel"], tags=["salon", "chambre", "bureau", "étagère", "cases", "cubes", "vinyles", "paniers"], budget=6500)
def etagere_cubes(k):
    b, y0, y1, pas = "tint_oak", -0.195, 0.195, 0.351
    corps(k, -0.3815, 0.3815, y0, y1, 0, 1.464, b, ep=0.038)
    montant(k, 0, y0 + 0.001, 0.184, 0.038, 1.426, b, ep=0.016)
    for i in (1, 2, 3):
        for s in (-1, 1):
            tablette(k, *sorted((s * 0.008, s * 0.3435)), y0 + 0.001, 0.184, 0.0375 + pas * i, b, ep=0.016)
    bas = [0.038] + [0.0375 + pas * i for i in (1, 2, 3)]
    g, d = -0.176, 0.176                                     # milieux des deux colonnes
    vinyles(k, g - 0.163, g + 0.15, -0.15, bas[0] + 0.001)
    panier(k, (d, 0, bas[0]), 0.31, 0.34, 0.25, coin=0.035, evase=0.03)
    rangee(k, d - 0.163, d + 0.16, -0.12, bas[1], 0.285, 0.21, 1)
    panier(k, (g, 0, bas[1]), 0.31, 0.34, 0.25, coin=0.035, evase=0.03)
    haut = pile(k, g, 0, bas[2], [(0.3, 0.22, 0.03, "#59697a"), (0.27, 0.2, 0.024, "#e6dcc6"), (0.25, 0.18, 0.028, "#b0674a")], cap=-4)
    vase(k, (g, 0, haut), 0.13, "boule", "lib_stoneware", "#efe4d0", seg=22, fin=0.08)
    boite(k, (d, 0, bas[2]), 0.3, 0.32, 0.17, "#c9b796")
    boite(k, (d, 0, bas[2] + 0.1705), 0.28, 0.3, 0.11, "#e9dfcb")
    rangee(k, g - 0.163, g + 0.02, -0.11, bas[3], 0.27, 0.19, 1)
    bougie(k, (g + 0.1, -0.04, bas[3]), 0.036, 0.11)
    cache_pot(k, (d, -0.1, bas[3]), 0.066, 0.115, color="#c98f6c", seg=18)
    retombante(k, (d, -0.1, bas[3] + 0.102), 6, 0.36, r=0.056, bord=y0)
    k.surface(1.464)


def tuyau(k, pts, r=0.0125, mat="lib_metal_black", seg=9):
    return k.tube(pts, r, mat, seg=seg)


@piece("etagere_indus_tubes", "Étagère en tubes d'acier", "storage", "shelf", variants=[BOIS[0], BOIS[1], BOIS[2]], styles=["industriel"], tags=["salon", "bureau", "cuisine", "étagère", "tuyaux", "acier", "planches épaisses", "atelier"], budget=6500)
def etagere_indus_tubes(k):
    b, f, zs = "tint_oak", "lib_metal_black", (0.36, 0.82, 1.28, 1.72)
    for x in (-0.44, 0.44):
        coude = [(x, -0.105 + 0.035 * (1 - math.cos(a)), 1.925 + 0.035 * math.sin(a)) for a in (0, 0.5, 1.05, math.pi / 2)]
        arr = [(x, -y, z) for _, y, z in coude[::-1]]
        tuyau(k, [(x, -0.105, 0.006), *coude, *arr, (x, 0.105, 0.006)])
        for y in (-0.105, 0.105):
            k.lathe([(0.038, 0), (0.037, 0.006), (0.0185, 0.0075), (0.0168, 0.028), (0.0125, 0.0285)], (x, y, 0), f, 16)
            for z in (1.929, *zs):                           # raccords
                tuyau(k, [(x, y, z - 0.034), (x, y, z - 0.0002)], 0.0173)
        for z in zs:
            tuyau(k, [(x, -0.105, z - 0.017), (x, 0.105, z - 0.017)], 0.0105, seg=7)
    tons = ("#ffffff", "#ece3d6", "#f7f1e8", "#e6dccd")
    for i, z in enumerate(zs):
        k.box((1.12, 0.29, 0.036), (0, 0, z), b, r=0.004, color=tons[i], grain=0)
    z1, z2, z3, z4 = (z + 0.036 for z in zs)
    panier(k, (-0.16, 0, 0), 0.42, 0.28, 0.24, coin=0.05)
    fin = rangee(k, -0.39, -0.05, -0.1, z1, 0.32, 0.2, 1)
    boite(k, (max(0.17, fin + 0.17), 0, z1), 0.3, 0.24, 0.17, "#8f7a5e")
    haut = pile(k, -0.26, 0, z2, [(0.3, 0.22, 0.03, "#2f3b45"), (0.27, 0.2, 0.024, "#c7a05c"), (0.24, 0.18, 0.02, "#e6dcc6")], cap=-5)
    bougie(k, (-0.26, 0, haut), 0.034, 0.085)
    rangee(k, 0.06, 0.4, -0.1, z2, 0.29, 0.19, 2)
    cache_pot(k, (0.23, -0.07, z3), 0.07, 0.125, color="#8d8a84", seg=18, terre="lib_paper")
    retombante(k, (0.23, -0.07, z3 + 0.111), 6, 0.5, r=0.06, bord=-0.145)
    rangee(k, -0.39, -0.12, -0.1, z3, 0.26, 0.18, 1)
    boite(k, (-0.24, 0, z4), 0.32, 0.22, 0.14, "#b9a888")
    vase(k, (0.12, 0, z4), 0.19, "jarre", "lib_stoneware", "#c98f6c", seg=16)
    vase(k, (0.28, 0.01, z4), 0.12, "boule", "lib_stoneware", "#efe4d0", seg=16)


@piece("bibliotheque_murale", "Étagères murales garnies", "storage", "shelf", mount="wall", mount_height=0.9, variants=BOIS, styles=["scandinave", "industriel"], tags=["salon", "bureau", "bibliothèque", "murale", "suspendue", "crémaillère", "livres"], budget=6500)
def bibliotheque_murale(k):
    b, f = "tint_oak", "lib_metal_black"
    for x in (-0.6, 0, 0.6):                                 # crémaillères
        k.box((0.026, 0.011, 1.2), (x, 0.119, 0), f, r=0.001, seg=1)
        for i in range(24):
            z = 0.03 + 0.05 * i
            k.sheet([[(x - 0.003, 0.1132, z), (x + 0.003, 0.1132, z)], [(x - 0.003, 0.1132, z + 0.018), (x + 0.003, 0.1132, z + 0.018)]], "lib_paper", color="#0c0c0d")
    planches =[(-0.76, 0.76, 0.07, 0.24, (-0.6, 0, 0.6)), (-0.76, 0.1, 0.45, 0.24, (-0.6, 0)), (0.0, 0.76, 0.55, 0.22, (0, 0.6)), (-0.72, 0.12, 0.83, 0.2, (-0.6, 0)), (-0.08, 0.72, 0.95, 0.2, (0, 0.6))]
    for i, (x0, x1, z, p, appuis) in enumerate(planches):
        tablette(k, x0, x1, 0.112 - p, 0.112, z, b, ep=0.022)
        for x in appuis:                                     # consoles en tôle
            k.prism([(0.113, 0), (0.113 - p * 0.86, 0), (0.113 - p * 0.86, -0.011), (0.075, -0.05), (0.113, -0.06)], 0.003, (x - 0.0015 + (0.006 if i in (2, 4) else -0.006), 0, z - 0.0225), f, r=0, rot=(90, 0, 90))
    fin = rangee(k, -0.74, -0.2, -0.1, 0.07, 0.3, 0.19, 1)
    haut = pile(k, max(0.06, fin + 0.17), 0, 0.07, [(0.29, 0.2, 0.03, "#e6dcc6"), (0.26, 0.18, 0.024, "#59697a")], cap=3)
    bougie(k, (max(0.06, fin + 0.17), 0, haut), 0.032, 0.08)
    boite(k, (0.42, 0, 0.07), 0.3, 0.2, 0.17, "#c9b796")
    rangee(k, 0.6, 0.75, -0.1, 0.07, 0.3, 0.19)
    cadre(k, (-0.62, 0.03, 0.4515), 0.18, 0.24, "lib_paper", (-9, 0, 0), color="#2c2f31")
    rangee(k, -0.46, -0.05, -0.09, 0.45, 0.26, 0.18, 1)
    vase(k, (0.17, 0.0, 0.55), 0.2, "soliflore", "lib_stoneware", "#efe4d0", seg=20)
    rangee(k, 0.3, 0.74, -0.08, 0.55, 0.26, 0.17, 1)
    cache_pot(k, (-0.52, -0.02, 0.83), 0.06, 0.105, color="#c98f6c", seg=18)
    retombante(k, (-0.52, -0.02, 0.922), 6, 0.4, r=0.052, bord=-0.088)
    haut = pile(k, -0.2, 0.01, 0.83, [(0.24, 0.17, 0.026, "#8d9a86"), (0.21, 0.15, 0.02, "#c7a05c")], cap=-4)
    vase(k, (0.12, 0, 0.95), 0.15, "boule", "lib_stoneware", "#d8cbb6", seg=18)
    rangee(k, 0.3, 0.7, -0.07, 0.95, 0.23, 0.16, 1)
