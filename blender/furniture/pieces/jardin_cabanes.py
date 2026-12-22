"""Petites constructions du jardin : cabanon, serre, niche, poulailler et ses poules, ruche.

Bardages et toits sont des peaux (Facettes, jardin_abris) : une teinte par planche ou par bardeau, et rien derrière quand l'intérieur ne se voit pas.
"""
import math

from mathutils import Vector

from kit import LIB, bm_prism, linear, piece, preview_material
from pieces.exterieur import nuance
from pieces.jardin_abris import FER, MELES, PEINTS, Facettes, lame, loquet, penture
from pieces.jardin_jeux import cadre
from pieces.jardin_objets import beche
from pieces.plantations import terre, tomate
from pieces.salon import semis
from pieces.vegetation import AMANDE, LOSANGE, OVALE, Houppe
from pieces.vegetation import nuance as verdure

SERRES = [("vert", "Vert anglais", "#3f5c4b"), ("blanc", "Blanc", "#f0ede4"), ("noir", "Noir", "#2f3133"), ("sauge", "Vert sauge", "#93a58a")]
Y = (0, 1, 0)


# --------------------------------------------------------------------------- bardages

def clins(k, x0, x1, z0, z1, y, mat, trous=(), pas=0.12, saillie=0.013, bout=0.06, color="#ffffff"):
    """Bardage à clins vu de face, de z0 à z1. y = nu du mur ; le bas de chaque lame avance de `saillie`. trous = [(x0, x1, z0, z1), …].
    Des points près des bouts gardent l'ombre des angles dans les angles."""
    f, n, rng = Facettes(k), round((z1 - z0) / pas), k.rng
    pas, coupes = (z1 - z0) / n, sorted({x0, x1, *(x for t in trous for x in t[:2])})
    for i in range(n):
        bas, ton, du, dv = z0 + i * pas, linear(nuance(k, color)), 3 * rng.random(), 3 * rng.random()

        def nez(z, bas=bas):                                  # avancée de la lame à la hauteur z
            return y - saillie * (1 - (z - bas) / pas)
        for a, b in zip(coupes, coupes[1:]):
            c, morceaux = bas, []
            for t in sorted((t for t in trous if t[0] < (a + b) / 2 < t[1] and t[2] < bas + pas and t[3] > bas), key=lambda t: t[2]):
                morceaux += [(c, t[2])] if t[2] - c > 1e-3 else []
                c = t[3]
            morceaux += [(c, bas + pas)] if bas + pas - c > 1e-3 else []
            xs = [a, a + bout, b - bout, b] if b - a > 3 * bout else [a, b]
            for c, d in morceaux:
                for p, q in zip(xs, xs[1:]):
                    f.face([(p, nez(c), c), (q, nez(c), c), (q, nez(d), d), (p, nez(d), d)], [(p + du, c + dv), (q + du, c + dv), (q + du, d + dv), (p + du, d + dv)], ton)
                    f.face([(p, y, c), (q, y, c), (q, nez(c), c), (p, nez(c), c)], [(p + du, c + dv - 0.013), (q + du, c + dv - 0.013), (q + du, c + dv), (p + du, c + dv)], ton)
    return f.poser(mat)


def lambris(k, x0, x1, bas, haut, y, mat, pas=0.11, creux=0.005, marge=0.0, color="#ffffff", fin=1):
    """Planches verticales à rainures vues de face. bas, haut = hauteurs, ou fonctions de x ; marge = points en plus à cette distance des deux bouts ;
    fin = bandes par planche, pour suivre une courbe."""
    f, n = Facettes(k), max(1, round((x1 - x0) / pas))
    bas, haut = (h if callable(h) else (lambda _, h=h: h) for h in (bas, haut))
    for i in range(n):
        a, b, ton, du, dv = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, linear(nuance(k, color)), 3 * k.rng.random(), 3 * k.rng.random()
        g, d = 0.002 * (i > 0), 0.002 * (i < n - 1)
        plat = [a + g + (b - d - a - g) * j / fin for j in range(fin + 1)]
        for u, yu, v, yv in [(u, y, v, y) for u, v in zip(plat, plat[1:])] + ([(a, y + creux, a + g, y)] if g else []) + ([(b - d, y, b, y + creux)] if d else []):
            niveaux = [(bas(u), bas(v)), *([(bas(u) + marge, bas(v) + marge), (haut(u) - marge, haut(v) - marge)] if marge else []), (haut(u), haut(v))]
            for (zu, zv), (tu, tv) in zip(niveaux, niveaux[1:]):
                f.face([(u, yu, zu), (v, yv, zv), (v, yv, tv), (u, yu, tu)], [(zu + du, u + dv), (zv + du, v + dv), (tv + du, v + dv), (tu + du, u + dv)], ton)
    return f.poser(mat)


def tour_de_murs(k, debut, tours):
    """Tourne d'un bloc un mur construit de face (pièces créées depuis `debut`) : tours = 1 côté droit, 2 dos, 3 côté gauche."""
    k.group(debut, (0, 0, 0), (0, 0, 90 * tours))


# --------------------------------------------------------------------------- toits

def bardeaux(k, o, u, v, large, haut, rangs, bardeau, mat, teinte, ep=0.008, jeu=0.004, ecaille=False, force=0.22):
    """Pan de toit en bardeaux : o = coin bas gauche vu de dehors, u = le long de l'égout, v = vers le faîte (unitaires), large × haut = le pan.
    Chaque bardeau est épais en bas et mince sous le rang suivant ; les joints se croisent d'un rang à l'autre. ecaille = bout arrondi."""
    f, rng, o, u, v, lot = Facettes(k), k.rng, Vector(o), Vector(u), Vector(v), 0
    n, pas, dessous = u.cross(v), haut / rangs, 0.42 * bardeau + 0.008 if ecaille else 0.014      # dessous = part cachée par le rang suivant
    for j in range(rangs):
        x = -0.5 * bardeau * (j % 2)
        while x < large - 0.01:
            w = bardeau if ecaille else bardeau * rng.uniform(0.84, 1.16)
            a, b = max(0, x) + jeu / 2, min(large, x + w) - jeu / 2
            x, lot = x + w, lot + 1
            if b - a < 0.02:
                continue
            t0, t1, ton, du, dv = j * pas + rng.uniform(-0.002, 0.002), min(haut, (j + 1) * pas + dessous), linear(nuance(k, teinte, force)), 3 * rng.random(), 3 * rng.random()

            def pt(s, t, h, t0=t0, t1=t1):                    # h = part de l'épaisseur à cet endroit
                return o + u * s + v * t + n * (0.0008 + h * ep * (t1 - t) / (t1 - t0))
            bord = [(a + (b - a) * (1 - math.cos(math.pi * q / 5)) / 2, t0 + 0.42 * (b - a) * (1 - math.sin(math.pi * q / 5))) for q in range(6)] if ecaille else [(a, t0), (b, t0)]
            contour = [*bord, (b, t1), (a, t1)]
            f.face([pt(s, t, 1) for s, t in contour], [(t + du, s + dv) for s, t in contour], ton, lot)
            for p, q in zip(bord, bord[1:]):
                f.face([pt(*p, 0), pt(*q, 0), pt(*q, 1), pt(*p, 1)], [(p[1] + du, p[0] + dv), (q[1] + du, q[0] + dv), (q[1] + du - ep, q[0] + dv), (p[1] + du - ep, p[0] + dv)], [0.8 * c for c in ton], lot)
            f.face([pt(*bord[0], 0), pt(*bord[0], 1), pt(a, t1, 1)], [(0, 0)] * 3, [0.6 * c for c in ton], lot)
            f.face([pt(*bord[-1], 0), pt(b, t1, 1), pt(*bord[-1], 1)], [(0, 0)] * 3, [0.6 * c for c in ton], lot)
    return f.poser(mat)


def faitage(k, y0, y1, z, pente, mat, teinte, aile=0.1, pas=0.17, ep=0.008):
    """Bardeaux de faîtage à cheval sur l'arête, le long de Y : le bout avant de chacun coiffe le précédent."""
    f, n, c, s = Facettes(k), round((y1 - y0) / pas), math.cos(pente), math.sin(pente)
    for i in range(n):
        a, ton = y0 + (y1 - y0) * i / n, linear(nuance(k, teinte, 0.2))
        b = min(y1, a + (y1 - y0) / n + 0.02)

        def pt(q, y, h):                                      # q = -1, 0, 1 : aile gauche, arête, aile droite
            return q * aile * c, y, z + h * ep - abs(q) * aile * s
        for p, q in ((-1, 0), (0, 1)):
            f.face([pt(p, a, 1), pt(q, a, 1), pt(q, b, 0.1), pt(p, b, 0.1)], [(a, 0), (a, aile), (b, aile), (b, 0)], ton, i)
            f.face([pt(p, a, 0), pt(q, a, 0), pt(q, a, 1), pt(p, a, 1)], [(0, 0)] * 4, [0.8 * v for v in ton], i)
        f.face([pt(1, a, 0), pt(1, b, 0), pt(1, b, 0.1), pt(1, a, 1)], [(0, 0)] * 4, [0.7 * v for v in ton], i)
        f.face([pt(-1, b, 0), pt(-1, a, 0), pt(-1, a, 1), pt(-1, b, 0.1)], [(0, 0)] * 4, [0.7 * v for v in ton], i)
    return f.poser(mat)


def toit(k, l, p, faite, pente, bois, rangs, bardeau, mat, teinte, rive=0.085, ep=0.018, ecaille=False, epais=0.008, aile=0.1):
    """Toit à deux pans, faîte le long de Y : voligeage, planches de rive, bandeaux d'égout, bardeaux et faîtage. l, p = demi-cotes, faite = dessous du
    faîte, aile = largeur d'un côté du faîtage."""
    c, s, e = math.cos(pente), math.sin(pente), ep / math.cos(pente)

    def dessous(x):
        return faite - math.tan(pente) * abs(x)
    k.add(bm_prism([(-l, dessous(l)), (0, faite), (l, dessous(l)), (l, dessous(l) + e), (0, faite + e), (-l, dessous(l) + e)], 2 * p, 0), bois, (0, p, 0), (90, 0, 0), nuance(k, "#e2d5c2"), grain=2)
    for q in (-1, 1):
        planche = [(0, faite + e - rive), (q * l, dessous(l) + e - rive), (q * l, dessous(l) + e), (0, faite + e)]
        for y in (-p, p + 0.018):
            k.add(bm_prism(planche, 0.018, 0.002, 1), bois, (0, y, 0), (90, 0, 0), nuance(k))
        lame(k, (q * (l - 0.0095), -p, dessous(l) - 0.024), (q * (l - 0.0095), p, dessous(l) - 0.024), 0.075, 0.018, bois, up=(1, 0, 0))
        o = (q * (l + 0.012), -q * (p + 0.026), dessous(l + 0.012) + e + 0.0006)
        bardeaux(k, o, (0, q, 0), (-q * c, 0, s), 2 * p + 0.052, (l + 0.012) / c, rangs, bardeau, mat, teinte, epais, ecaille=ecaille)
    faitage(k, -p - 0.028, p + 0.028, faite + e + epais * 0.7, pente, mat, teinte, aile, 1.7 * aile, epais)


# --------------------------------------------------------------------------- cabanon

def meme_matiere(k, debut, mat="lib_foliage"):
    """Passe les pièces créées depuis `debut` dans une matière blanche et unie en gardant leur couleur : autant de matières en moins à charger."""
    for o in k.parts[debut:]:
        base = linear(LIB["materials"][o.data.materials[0].name.partition("_")[2]]["color"])
        for q in o.data.attributes["tone"].data:
            q.color = (*(a * b for a, b in zip(q.color, base)), 1)
        o.data.materials[0] = preview_material(mat, k.tint)


def pot_terre(k, terreau, x, y, z, r, h, seg=10):
    """Pot de terre cuite à bourrelet ; terreau = Facettes qui reçoit la terre (None : pot vide)."""
    k.lathe([(0, 0), (0.66 * r, 0), (0.86 * r, 0.76 * h), (0.98 * r, 0.76 * h), (r, h), (0.87 * r, h), (0.8 * r, 0.8 * h)], (x, y, z), "lib_terracotta", seg, color=nuance(k, "#ffffff", 0.16))
    if terreau:
        tour = [(x + 0.83 * r * math.cos(math.tau * i / seg), y + 0.83 * r * math.sin(math.tau * i / seg), z + 0.86 * h) for i in range(seg)]
        terreau.face(tour, [p[:2] for p in tour], (0.9, 0.9, 0.9), (x, y))


@piece("abri_jardin_200", "Cabanon de jardin", "outdoor", "outdoor_decor", variants=MELES, styles=["jardin", "scandinave", "classique"],
       tags=["jardin", "cabanon", "abri de jardin", "cabane", "remise", "chalet", "outils", "rangement", "bois", "porte", "fenêtre"])
def abri_jardin_200(k):
    m, l, p, bas, haut, pente, k.net = "tint_oak", 0.885, 0.68, 0.07, 1.72, math.radians(24), True
    faite, porte, fen = haut + 0.02 + l * math.tan(pente), (-0.68, 0.04, 0, 1.685), (0.31, 0.75, 1.02, 1.46)

    def sous(x):
        return faite - math.tan(pente) * abs(x)
    for tours, w, y, trous in ((0, l, p, (porte, fen)), (1, p, l, ()), (2, l, p, ()), (3, p, l, ())):
        debut = len(k.parts)
        clins(k, -w, w, bas, haut, -y, m, trous, color="#f2eadf")
        if tours % 2 == 0:                                    # pignon et frise ; les coins portent deux planches d'angle
            lambris(k, -w, w, haut - 0.01, sous, -y - 0.006, m)
            lame(k, (-w + 0.034, -y - 0.0205, haut - 0.005), (w - 0.034, -y - 0.0205, haut - 0.005), 0.06, 0.018, m)
        for s in (-1, 1):
            x = s * (w - 0.004) if tours % 2 == 0 else s * (w - 0.022)
            lame(k, (x, -y - 0.022, 0.05), (x, -y - 0.022, haut + 0.012 if tours % 2 == 0 else haut - 0.002), 0.07, 0.018, m, bas=0.84)
        tour_de_murs(k, debut, tours)
    for x in (-0.72, 0, 0.72):                                # lambourdes et plancher
        k.box((0.09, 2 * p - 0.03, 0.055), (x, 0, 0), m, r=0, color="#8d7f6c")
    k.box((2 * l - 0.012, 2 * p - 0.012, 0.025), (0, 0, 0.05), m, r=0, color="#a89a86")

    x0, x1, _, z1 = porte                                     # porte : tableau, seuil, planches, ferrures
    lame(k, (x0, -p - 0.012, 0.064), (x1, -p - 0.012, 0.064), 0.05, 0.022, m, up=(0, 0, 1))
    for x in (x0 - 0.0275, x1 + 0.0275):
        lame(k, (x, -p - 0.0215, 0.05), (x, -p - 0.0215, z1), 0.055, 0.024, m, bas=0.86)
    lambris(k, x0 - 0.003, x1 + 0.003, 0.07, z1 + 0.003, -p - 0.0085, m, pas=0.1, marge=0.12)
    for z in (0.34, 1.42):
        penture(k, x0 + 0.01, -p - 0.0085, z, 0.54, haut=0.04)
    loquet(k, x1 - 0.07, -p - 0.0085, 0.92, clenche=False)
    debut = len(k.parts)                                      # bêche appuyée au mur, à l'abri du toit
    beche(k, FER)
    k.group(debut, (0.178, -p - 0.107, 0), (-4.6, 0, 4))
    meme_matiere(k, debut)

    a, b, c, d = fen                                          # fenêtre : tablette éclairée devant un fond sombre
    niche, y0, y1, brun = Facettes(k), -p - 0.013, -p + 0.26, linear("#5a4c3c")
    for pts in (((a, y1, c), (b, y1, c), (b, y1, d), (a, y1, d)), ((a, y0, c), (b, y0, c), (b, y1, c), (a, y1, c)), ((a, y0, c), (a, y1, c), (a, y1, d), (a, y0, d)),
                ((b, y1, c), (b, y0, c), (b, y0, d), (b, y1, d)), ((a, y1, d), (b, y1, d), (b, y0, d), (a, y0, d))):
        niche.face(pts, [(q[0] + q[1], q[2] + q[1]) for q in pts], brun)
    niche.poser(m)
    pot_terre(k, None, a + 0.12, -p + 0.1, c, 0.055, 0.1)
    pot_terre(k, None, b - 0.11, -p + 0.11, c, 0.05, 0.085)
    pot_terre(k, None, b - 0.11, -p + 0.11, c + 0.028, 0.05, 0.085)
    h = Houppe(k)
    h.gerbe((a + 0.12, -p + 0.1, c + 0.08), 22, 0.2, 0.016, verdure(k, 0.2, couleur="#8fb468"), base=0.03, couche=62, segs=2)
    h.poser("lib_foliage", 0.001)
    k.box((b - a, 0.004, d - c), ((a + b) / 2, -p - 0.002, c), "lib_glass", r=0)
    cadre(k, *fen, -p - 0.0125, m, large=0.05, ep=0.02, croix=True)
    lame(k, (a - 0.07, -p - 0.036, c - 0.056), (b + 0.07, -p - 0.036, c - 0.056), 0.062, 0.02, m, up=(0, -0.12, 1))
    toit(k, 0.985, 0.775, faite, pente, m, 8, 0.24, "lib_concrete", "#63656a")


# --------------------------------------------------------------------------- serre

@piece("serre_jardin_200", "Serre de jardin", "outdoor", "outdoor_decor", variants=SERRES, styles=["jardin", "classique", "contemporain"], budget=8000,
       tags=["jardin", "potager", "serre", "verre", "vitrée", "tomates", "semis", "terrines", "plantes", "métal"])
def serre_jardin_200(k):
    m, verre, l, p, h, f, jamb, rng, k.net = "tint_lacquer", "lib_glass", 0.985, 0.735, 1.32, 2.05, 0.345, k.rng, True
    pente = math.atan2(f - h, l)

    def sous(x):
        return f - math.tan(pente) * abs(x)

    def barre(a, b, large=0.028, ep=0.028):                   # profilé de métal
        a, b = Vector(a), Vector(b)
        return lame(k, a, b, large, ep, m, up=(0, 0, 1) if abs((b - a).normalized().y) > 0.9 else Y, color="#ffffff", coin=0.003)

    def vitre(contour, y, ep=0.004):                          # contour (x, z), debout en y
        k.add(bm_prism(contour, ep, 0), verre, (0, y + ep / 2, 0), (90, 0, 0))

    def pan(x0, x1, y0, y1, leve=0.0165):                     # vitre d'un pan de toit, posée sur les chevrons
        k.add(bm_prism([(x0, sous(x0) + leve), (x1, sous(x1) + leve), (x1, sous(x1) + leve + 0.005), (x0, sous(x0) + leve + 0.005)], y1 - y0, 0), verre, (0, y1, 0), (90, 0, 0))
    for s in (-1, 1):
        lame(k, (s * l, -p, 0.08), (s * l, p, 0.08), 0.16, 0.034, m, up=(1, 0, 0), color="#ffffff")                            # soubassement
        lame(k, (s * jamb, -p, 0.08), (s * (l - 0.017), -p, 0.08), 0.16, 0.034, m, color="#ffffff")
        for y in (-p, p):
            barre((s * l, y, 0.16), (s * l, y, h), 0.034, 0.034)
        barre((s * l, -p, h), (s * l, p, h), 0.045, 0.036)    # égout
        barre((s * l, -p, 0.74), (s * l, p, 0.74), 0.022, 0.022)
        barre((s * l / 2, -p, sous(l / 2) - 0.004), (s * l / 2, p, sous(l / 2) - 0.004), 0.022, 0.022)
        for y in (-p, -p / 3, p / 3, p):
            barre((s * l, y, h), (0, y, f))
        for y in (-p / 3, p / 3):
            barre((s * l, y, 0.16), (s * l, y, h), 0.022, 0.022)
        barre((s * jamb, -p, 0), (s * jamb, -p, sous(jamb)))
        barre((s * jamb, p, 0.16), (s * jamb, p, sous(jamb)), 0.022, 0.022)
        for z in (0.74, h):
            barre((s * jamb, -p, z), (s * l, -p, z), 0.022, 0.022)
        k.box((0.004, 2 * p, h - 0.16), (s * l, 0, 0.16), verre, r=0)
        vitre([(s * jamb, 0.16), (s * l, 0.16), (s * l, h), (s * jamb, sous(jamb))], -p)
        k.lathe([(0.013, 0), (0.013, 0.012), (0.006, 0.018), (0.015, 0.036), (0.006, 0.056), (0.0045, 0.08), (0, 0.11)], (0, s * p, f + 0.012), m, 8)                       # épi
    lame(k, (-l + 0.017, p, 0.08), (l - 0.017, p, 0.08), 0.16, 0.034, m, color="#ffffff")
    for z in (0.74, h):
        barre((-l, p, z), (l, p, z), 0.022, 0.022)
    barre((0, -p, f), (0, p, f), 0.036, 0.036)
    barre((-jamb, -p, 1.745), (jamb, -p, 1.745))
    vitre([(-jamb, 1.745), (jamb, 1.745), (jamb, sous(jamb)), (0, f), (-jamb, sous(jamb))], -p)
    vitre([(-l, 0.16), (l, 0.16), (l, h), (0, f), (-l, h)], p)
    pan(-l, 0, -p, p)
    pan(l / 2, l, -p, p)
    pan(0, l / 2, -p, -p / 3)
    pan(0, l / 2, p / 3, p)
    ouvre, long = pente - math.radians(24), l / 2 / math.cos(pente) + 0.03                                                   # lucarne levée, tenue par une béquille
    a, d = Vector((0.03, 0, f + 0.016)), Vector((math.cos(ouvre), 0, -math.sin(ouvre)))
    b, n = a + d * long, Vector((math.sin(ouvre), 0, math.cos(ouvre)))
    for q in (-1, 1):
        barre(a + Vector((0, q * 0.232, 0)), b + Vector((0, q * 0.232, 0)), 0.024, 0.02)
    for c in (a, b):
        barre(c + Vector((0, -0.22, 0)), c + Vector((0, 0.22, 0)), 0.024, 0.02)
    k.add(bm_prism([(c.x, c.z) for c in (a, b, b + n * 0.004, a + n * 0.004)], 0.44, 0), verre, (0, 0.22, 0), (90, 0, 0))
    k.tube([b, (l / 2, 0, sous(l / 2))], 0.0045, m, seg=5)

    debut, w = len(k.parts), 2 * jamb - 0.034                 # porte entrouverte, gonds à droite
    for x in (-0.014, -w + 0.014):
        barre((x, 0, 0.03), (x, 0, 1.725))
    for z in (0.044, 0.74, 1.711):
        barre((-w + 0.028, 0, z), (-0.028, 0, z))
    k.box((w - 0.05, 0.004, 1.66), (-w / 2, 0, 0.05), verre, r=0)
    k.tube([(-w + 0.014, -0.014, 0.94), (-w + 0.014, -0.045, 0.94), (-w + 0.022, -0.05, 0.94), (-w + 0.1, -0.05, 0.94)], 0.0065, m, seg=7)
    k.group(debut, (jamb - 0.017, -p - 0.016, 0), (0, 0, 34))

    sol = terre(k, l + jamb - 0.02, 2 * p - 0.036, 0.004, 0.004, 0.2)                                                         # allée de briques entre une planche de culture et une tablette
    sol.matrix_world.translation.x = (l - jamb) / 2
    briques = Facettes(k)
    for j in range(13):
        y, x = -p + 0.022 + 0.1093 * j, -0.335 - 0.108 * (j % 2)
        while x < 0.33:
            u, v, ton = max(-0.335, x) + 0.003, min(0.335, x + 0.216) - 0.003, linear(nuance(k, rng.choice(("#ffffff", "#e6cdbd", "#d3b8a8")), 0.12))
            if v - u > 0.03:
                briques.face([(u, y, 0.016), (v, y, 0.016), (v, y + 0.103, 0.016), (u, y + 0.103, 0.016)], [(u, y), (v, y), (v, y + 0.1), (u, y + 0.1)], ton)
            x += 0.216
    briques.poser("lib_terracotta")
    lame(k, (-jamb - 0.012, -p + 0.018, 0.09), (-jamb - 0.012, p - 0.018, 0.09), 0.18, 0.02, m, up=(1, 0, 0), color="#ffffff")
    terre(k, 0.6, 2 * p - 0.036, 0.135, 0.03, 0.1).matrix_world.translation.x = -0.667

    plants, brins, tiges, debut = Houppe(k), Houppe(k), [], len(k.parts)
    for y, haut in ((-0.46, 1.18), (0.0, 1.32), (0.45, 1.12)):
        tomate(k, plants, (-0.64, y, 0.145), haut, tiges)
    meme_matiere(k, debut)                                    # tuteurs et tomates

    for y in (-0.6, 0.6):                                     # tablette à claire-voie, étagère dessous
        for x in (0.44, 0.92):
            k.box((0.024, 0.024, 0.725), (x, y, 0.004), m, r=0)
        for z in (0.288, 0.704):
            k.box((0.456, 0.024, 0.024), (0.68, y, z), m, r=0)
    for i in range(5):
        k.box((0.088, 2 * p - 0.1, 0.016), (0.468 + 0.106 * i, 0, 0.728), m, r=0)
        if i % 4:
            k.box((0.088, 2 * p - 0.16, 0.016), (0.468 + 0.106 * i, 0, 0.312), m, r=0)
    terreau, z = Facettes(k), 0.744
    for x, y, r, haut in ((0.66, -0.5, 0.135, 0.085), (0.7, -0.19, 0.14, 0.085), (0.57, 0.1, 0.07, 0.125), (0.79, 0.12, 0.075, 0.135), (0.65, 0.33, 0.088, 0.15), (0.83, 0.5, 0.072, 0.125), (0.58, 0.57, 0.066, 0.115)):
        pot_terre(k, terreau, x, y, z, r, haut, 12 if r > 0.1 else 10)
    for x, y, r, haut, dz in ((0.68, -0.4, 0.1, 0.17, 0), (0.68, -0.4, 0.1, 0.17, 0.05), (0.7, 0.02, 0.085, 0.145, 0), (0.7, 0.02, 0.085, 0.145, 0.045), (0.7, 0.02, 0.085, 0.145, 0.09)):
        pot_terre(k, None, x, y, 0.328 + dz, r, haut)         # pots vides empilés
    terreau.poser("lib_soil")
    vert = verdure(k, 0.2, couleur="#94bd62")
    brins.gerbe((0.66, -0.5, z + 0.07), 44, 0.12, 0.011, vert, base=0.1, couche=34, segs=2)                                    # ciboulette
    for i in range(34):                                       # jeunes salades
        t, a = 0.11 * math.sqrt((i // 2 + 0.5) / 17), 2.4 * (i // 2)
        c, cap = Vector((0.7 + t * math.cos(a), -0.19 + t * math.sin(a), z + 0.074)), a + math.pi * (i % 2)
        plants.feuille(c, Vector((math.cos(cap), math.sin(cap), 0.7)), Vector((0, 0, 1)), 0.05, 0.032, linear("#a9cd6c"), forme=LOSANGE)
    for x, y, r in ((0.57, 0.1, 0.085), (0.79, 0.12, 0.09), (0.65, 0.33, 0.115), (0.83, 0.5, 0.085), (0.58, 0.57, 0.08)):
        plants.touffe((x, y, z + 0.125 + 0.75 * r), (r, r, 0.95 * r))
    plants.coeur(0.8, 0.5, 1, couleur="#7f9f62")
    plants.feuiller(210, 0.062, 0.036, verdure(k, 0.17, couleur="#86a865"), rentre=0.2, bas=-0.4, ouvre=(10, 65), pend=0.25, vent=0.6, eclat=0.25)
    for i, (x, y, r) in enumerate(((0.65, 0.33, 0.115), (0.83, 0.5, 0.085))):                                                 # deux pots fleurissent
        for j in range(9):
            a, t = 2.4 * j, 0.3 + 0.6 * j / 9
            face = Vector((t * math.cos(a), t * math.sin(a), 1 - 0.5 * t)).normalized()
            brins.corolle(Vector((x, y, z + 0.125 + 0.75 * r)) + face * 1.05 * r, face, 0.017, 5, linear("#d8553f" if i else "#f2ead9"), 0.75, 0.2)
    plants.poser("lib_leaves", 0.001)
    brins.poser("lib_foliage", 0.001)
    k.strands(tiges, (0.0036, 0.002), "lib_foliage", 3, color="#8fa560")


# --------------------------------------------------------------------------- niche

def dedans(k, x0, x1, y0, y1, z0, dessous, mat, teinte="#7d6b55"):
    """Intérieur visible par une ouverture : sol, trois murs et plafond tournés vers le dedans. dessous(x) = plafond, plié en x = 0."""
    f, ton = Facettes(k), linear(teinte)
    f.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(y0, x0), (y0, x1), (y1, x1), (y1, x0)], ton, 1)
    f.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, dessous(x1)), (0, y1, dessous(0)), (x0, y1, dessous(x0))], [(z0, x0), (z0, x1), (0.4, x1), (0.6, 0), (0.4, x0)], ton, 2)
    f.face([(x0, y0, z0), (x0, y1, z0), (x0, y1, dessous(x0)), (x0, y0, dessous(x0))], [(y0, z0), (y1, z0), (y1, 0.4), (y0, 0.4)], ton, 3)
    f.face([(x1, y1, z0), (x1, y0, z0), (x1, y0, dessous(x1)), (x1, y1, dessous(x1))], [(y1, z0), (y0, z0), (y0, 0.4), (y1, 0.4)], ton, 4)
    for a, b in ((x0, 0), (0, x1)):
        f.face([(a, y1, dessous(a)), (b, y1, dessous(b)), (b, y0, dessous(b)), (a, y0, dessous(a))], [(y1, a), (y1, b), (y0, b), (y0, a)], ton, 5)
    return f.poser(mat)


@piece("niche_chien", "Niche pour chien", "outdoor", "outdoor_decor", variants=MELES, styles=["jardin", "classique", "scandinave"],
       tags=["jardin", "terrasse", "niche", "chien", "animaux", "animal", "coussin", "gamelle", "ardoise", "bois", "os"])
def niche_chien(k):
    m, l, p, bas, haut, pente, r, k.net = "tint_oak", 0.31, 0.38, 0.055, 0.47, math.radians(40), 0.15, True
    faite, naissance = haut + 0.012 + l * math.tan(pente), 0.3

    def sous(x):
        return faite - math.tan(pente) * abs(x)

    def arc(x):                                               # haut de l'entrée, en plein cintre
        return naissance + math.sqrt(max(0, r * r - x * x))
    for x0, x1, dessous, fin in ((-l, -r, bas, 1), (-r, r, arc, 5), (r, l, bas, 1)):
        lambris(k, x0, x1, dessous, sous, -p, m, pas=0.1 if fin > 1 else 0.08, fin=fin)
    lame(k, (-r - 0.03, -p - 0.006, bas + 0.02), (r + 0.03, -p - 0.006, bas + 0.02), 0.042, 0.024, m)                         # seuil, puis encadrement cintré
    tour = [(-r - 0.017, bas + 0.03), *((-(r + 0.017) * math.cos(math.pi * i / 10), naissance + (r + 0.017) * math.sin(math.pi * i / 10)) for i in range(11)), (r + 0.017, bas + 0.03)]
    k.sweep([(x, -p - 0.005, z) for x, z in tour], (0.036, 0.026), m, up=Y, corner=0.004, tip=0, n=1, color=nuance(k))
    for tours, w, y in ((1, p, l), (2, l, p), (3, p, l)):
        debut = len(k.parts)
        clins(k, -w, w, bas, haut, -y, m, pas=0.083, saillie=0.011, bout=0.05, color="#f2eadf")
        if tours == 2:
            lambris(k, -w, w, haut - 0.006, sous, -y - 0.004, m, pas=0.1033)
        tour_de_murs(k, debut, tours)
    for s in (-1, 1):                                         # cornières, patins
        for q in (-1, 1):
            lame(k, (s * (l - 0.012), q * (p + 0.017), 0.04), (s * (l - 0.012), q * (p + 0.017), haut + 0.01), 0.05, 0.014, m)
            lame(k, (s * (l + 0.017), q * (p - 0.002), 0.04), (s * (l + 0.017), q * (p - 0.002), haut - 0.012), 0.052, 0.014, m, up=(1, 0, 0))
        lame(k, (s * 0.24, -p + 0.02, 0.022), (s * 0.24, p - 0.02, 0.022), 0.05, 0.044, m, up=(0, 0, 1), color="#9a8b77")
    k.box((2 * l - 0.01, 2 * p - 0.01, 0.018), (0, 0, 0.042), m, r=0, color="#a89a86")
    dedans(k, -l + 0.004, l - 0.004, -p + 0.0055, p - 0.004, 0.0605, lambda x: sous(x) - 0.002, m)
    toit(k, l + 0.075, p + 0.075, faite, pente, m, 7, 0.105, "lib_concrete", "#6a727c", rive=0.07, ep=0.016, ecaille=True, epais=0.007, aile=0.07)

    k.cushion(0.54, 0.62, 0.1, (0, 0.01, 0.061), "lib_cotton", r=0.045, crown=0.03, res=0.13, color="#e9d9bd")
    k.add(bm_prism(contour_os(0.052, 0.0145, 0.0195), 0.011, 0.002, 1), "lib_wood_painted", (0, -p - 0.001, 0.585), (90, 0, 0))
    gamelle(k, 0.2, -p - 0.2)
    k.sphere(0.033, (-0.23, -p - 0.17, 0), "lib_foliage", sub=2, color="#c3d049")


def contour_os(demi, ecart, r, n=6):
    """Silhouette d'un os couché : quatre bosses aux bouts d'une barre."""
    out = []
    for s, q, a0 in ((1, -1, -193), (1, 1, -35), (-1, 1, -13), (-1, -1, 145)):
        out += [(s * demi + r * math.cos(math.radians(a0 + 228 * i / n)), q * ecart + r * math.sin(math.radians(a0 + 228 * i / n))) for i in range(n + 1)]
    return out


def gamelle(k, x, y):
    """Gamelle d'inox évasée du bas, pleine de croquettes."""
    k.lathe([(0.078, 0), (0.104, 0), (0.105, 0.003), (0.086, 0.054), (0.083, 0.058), (0.079, 0.056), (0.07, 0.03)], (x, y, 0), "lib_steel", 24)
    croquettes = Houppe(k)
    k.disc(0.142, 0.142, 0.003, (x, y, 0.03), "lib_foliage", r=0, n=14, color="#6b4428")
    for i in range(46):
        a, t = 2.4 * i, 0.066 * math.sqrt((i + 0.5) / 46)
        c, q = Vector((x + t * math.cos(a), y + t * math.sin(a), 0.0345 + 0.004 * k.rng.random())), k.rng.uniform(0, 3)
        bord = [c + Vector((0.0078 * math.cos(q + 1.5708 * j), 0.0078 * math.sin(q + 1.5708 * j), 0)) for j in range(4)]
        croquettes.face(bord, Vector((0.5 * math.cos(q), 0.5 * math.sin(q), 1)).normalized(), linear(k.rng.choice(("#9a6238", "#b0733f", "#84522f"))))
    croquettes.poser("lib_foliage", 0.001)


# --------------------------------------------------------------------------- poules

# Silhouette vue de côté, bec vers +x : (dessus, dessous, demi-largeur) de la queue au cou ; la tête est décrite autour de son centre.
CORPS = [((-0.165, 0.318), (-0.175, 0.285), 0.012), ((-0.135, 0.325), (-0.155, 0.235), 0.04), ((-0.095, 0.312), (-0.125, 0.185), 0.066), ((-0.045, 0.297), (-0.07, 0.145), 0.083),
         ((0.0, 0.294), (-0.005, 0.125), 0.09), ((0.04, 0.302), (0.06, 0.135), 0.086)]
COU = {False: [((0.07, 0.325), (0.115, 0.17), 0.073), ((0.085, 0.355), (0.145, 0.225), 0.055), ((0.098, 0.385), (0.15, 0.285), 0.041), ((0.112, 0.41), (0.155, 0.335), 0.03)],
       True: [((0.112, 0.255), (0.085, 0.118), 0.072), ((0.15, 0.218), (0.115, 0.112), 0.055), ((0.18, 0.176), (0.137, 0.097), 0.04), ((0.199, 0.137), (0.151, 0.077), 0.03)]}
TETE = [((-0.038, 0.01), (0.003, -0.048), 0.0255), ((-0.022, 0.027), (0.015, -0.033), 0.024), ((-0.002, 0.03), (0.028, -0.022), 0.0215), ((0.018, 0.022), (0.035, -0.01), 0.015), ((0.03, 0.01), (0.037, -0.002), 0.007)]
AILE = [((0.066, 0.282), (0.07, 0.25), 0.004, 0.071), ((0.04, 0.293), (0.045, 0.213), 0.012, 0.084), ((-0.01, 0.288), (-0.01, 0.192), 0.013, 0.088), ((-0.07, 0.283), (-0.08, 0.203), 0.012, 0.077),
        ((-0.12, 0.278), (-0.135, 0.226), 0.009, 0.057), ((-0.168, 0.266), (-0.172, 0.25), 0.003, 0.038)]
CRETE = [(0.03, 0.017), (0.033, 0.036), (0.024, 0.031), (0.019, 0.053), (0.009, 0.039), (0.002, 0.061), (-0.008, 0.042), (-0.018, 0.057), (-0.023, 0.038), (-0.038, 0.043), (-0.03, 0.02)]
ROUSSE = dict(corps="#a85a2a", ventre="#bf8152", cou="#c98443", raie="#8f4a20", aile="#9a5026", bout="#5c3420", queue="#432c21")
BLANCHE = dict(corps="#f0ebdf", ventre="#e6dfd0", cou="#f2ede2", raie="#35322f", aile="#f0eade", bout="#57524d", queue="#33302e")


def peau(anneaux, i, t):
    """Point et normale sur un corps décrit par anneaux (dessus, dessous, demi-largeur, axe en y) : i = rang, décimal permis ; t = degrés, 0 dessus, 90 flanc +y."""
    j = min(int(i), len(anneaux) - 2)
    a, b, (w, cy) = (Vector(p).lerp(Vector(q), i - j) for p, q in zip(*((r[0], r[1], r[2:]) for r in anneaux[j:j + 2])))
    c, h, t = (a + b) / 2, (a - b) / 2, math.radians(t)
    u = h.normalized() * math.cos(t) / h.length
    return Vector((c.x + h.x * math.cos(t), cy + w * math.sin(t), c.y + h.y * math.cos(t))), Vector((u.x, math.sin(t) / w, u.y)).normalized()


def plumer(h, anneaux, i0, i1, angles, large, teinte, leve=0.001, forme=AMANDE, ouvre=0.06):
    """Rang de plumes couchées sur un corps (voir peau), de l'anneau i0 à l'anneau i1, une par angle."""
    for t in angles:
        (p, n), (q, _) = peau(anneaux, i0, t), peau(anneaux, i1, t)
        axe = (q - p).normalized()
        face = (n - axe * n.dot(axe)).normalized()
        h.feuille(p + face * leve, (axe + face * ouvre).normalized(), face, (q - p).length, large, linear(nuance(h.k, teinte, 0.16)), forme=forme, creux=-0.12, pied=0.8)


def poule(k, x, y, cap, plumes, picore=False):
    """Poule de 45 cm posée au sol en (x, y), bec vers +x avant de tourner de `cap` degrés. picore = corps penché, bec au sol."""
    debut, m, seg, h = len(k.parts), "lib_accent", 14, Houppe(k)

    def autour(p, a, c, vers):                                # tourne de a degrés (nez vers le bas) autour de c, puis porte c en `vers`
        u, w, a = p[0] - c[0], p[1] - c[1], math.radians(a)
        return vers[0] + u * math.cos(a) + w * math.sin(a), vers[1] - u * math.sin(a) + w * math.cos(a)

    def buste(p):
        return autour(p, 19 if picore else 0, (0, 0.2), (0, 0.2))

    def tete(p):
        return autour(p, 80 if picore else 0, (0, 0), (0.205, 0.064) if picore else (0.16, 0.42))
    anneaux = [(buste(a), buste(b), w, 0) for a, b, w in CORPS] + [(*r, 0) for r in COU[picore]] + [(tete(a), tete(b), w, 0) for a, b, w in TETE]

    def contours(rangs, n):
        return [[peau(rangs, i, 360 * j / n)[0] for j in range(n)] for i in range(len(rangs))]
    corps = k.loft(contours(anneaux, seg), m, soft=True)
    for loop, d in zip(corps.data.loops, corps.data.attributes["tone"].data):
        i, j = divmod(loop.vertex_index, seg)
        d.color = (*linear(plumes["cou"] if i > 6 else plumes["ventre"] if math.cos(math.tau * j / seg) < -0.4 else plumes["corps"]), 1)
    dos = (-75, -45, -15, 15, 45, 75)
    plumer(h, anneaux, 2.6, 0.7, dos, 0.05, plumes["corps"])                                                                  # reins, puis camail : plumes claires à tige sombre
    for i0, i1, leve in ((8.1, 6.0, 0.001), (9.4, 7.0, 0.003)):
        tour = [a + 15 * (i0 > 9) for a in range(-135, 136, 30)]
        plumer(h, anneaux, i0, i1, tour, 0.026, plumes["cou"], leve, LOSANGE)
        plumer(h, anneaux, i0 - 0.25, i1 + 0.35, tour, 0.0095, plumes["raie"], leve + 0.0012, LOSANGE)
    for s in (-1, 1):                                         # ailes repliées, de la pointe vers l'épaule
        aile = [(buste(a), buste(b), w, s * cy) for a, b, w, cy in AILE]
        k.loft(contours(aile, 8), m, soft=True, color=plumes["aile"])
        for i0, i1, angles, large, c, leve in ((2.5, 4.95, (40, 66, 92, 118, 144), 0.03, "bout", 0.001), (1.6, 3.5, (34, 60, 86, 112, 138), 0.036, "aile", 0.003), (0.5, 2.2, (48, 78, 108, 134), 0.038, "aile", 0.005)):
            plumer(h, aile, i0, i1, [s * a for a in angles], large, plumes[c], leve)
        for i in range(6):                                    # queue en toit : six rectrices de chaque côté
            e = math.radians(24 + 11 * i)
            u, w = buste((-0.118 + 0.003 * i, 0.27 + 0.008 * i))
            du, dw = buste((-math.cos(e), 0.2 + math.sin(e)))
            axe, travers = Vector((du, s * (0.26 - 0.035 * i), dw - 0.2)).normalized(), Vector((0, s, 0.25))
            h.feuille(Vector((u, s * (0.016 - 0.002 * i), w)), axe, (travers - axe * travers.dot(axe)).normalized(), 0.15 + 0.007 * i, 0.05, linear(nuance(k, plumes["queue"], 0.3)), forme=OVALE, creux=-0.1, pied=0.8)
    h.poser("lib_foliage", 0.0005)
    crete = [tete(p) for p in CRETE]
    k.add(bm_prism(crete, 0.006, 0), m, (0, 0.003, 0), (90, 0, 0), color="#c23a2c")
    bec = [tete(p) for p in ((0.031, 0.004), (0.047, 0.002), (0.06, -0.006))]
    k.tube([(u, 0, w) for u, w in bec], [0.0075, 0.005, 0.0008], m, seg=6, color="#d9a441")
    yeux = []
    for s in (-1, 1):
        u, w = tete((0.012, -0.036))
        k.sphere(0.0085, (u, s * 0.008, w - 0.0085), m, scale=(0.8, 0.5, 1.7), sub=1, color="#c23a2c")                         # barbillons
        u, w = tete((0.013, 0.006))
        yeux.append((Vector((u, s * 0.0185, w)), Vector((0.35, s, 0.1)).normalized()))
        hanche, jarret, pied = Vector((*buste((-0.01, 0.17))[:1], s * 0.045, 0.165)), Vector((-0.012, s * 0.043, 0.088)), Vector((0.006, s * 0.045, 0.007))
        k.tube([hanche, hanche.lerp(jarret, 0.55), jarret], [0.042, 0.03, 0.011], m, seg=8, color=plumes["ventre"])
        k.strands([[jarret + Vector((0, 0, 0.01)), pied], *([pied, pied + Vector((d * math.cos(q), d * math.sin(q), -0.003))] for q, d in ((-0.5, 0.05), (0, 0.058), (0.5, 0.05), (math.pi, 0.026)))], (0.0062, 0.0042), m, seg=5, color="#cda04a", caps=True)
    semis(k, yeux, 0.0105, 0.0022, m, 8, color="#c23a2c")
    semis(k, [(p + n * 0.0012, n) for p, n in yeux], 0.0042, 0.0022, m, 6, color="#1c1815")
    k.group(debut, (x, y, 0), (0, 0, cap))


# --------------------------------------------------------------------------- poulailler

@piece("poulailler", "Poulailler et ses deux poules", "outdoor", "outdoor_decor", variants=[("rouge", "Rouge de Suède", "#93402f"), PEINTS[1], PEINTS[2], PEINTS[3]], budget=8000,
       styles=["jardin", "scandinave", "classique"], tags=["jardin", "potager", "poulailler", "poules", "poule", "animaux", "œufs", "pondoir", "rampe", "ferme", "bois"])
def poulailler(k):
    m, blanc, pin, use, l, p, bas, haut, pente, rng, k.net = "tint_wood_painted", "lib_wood_painted", "lib_pine", "#b9a994", 0.46, 0.29, 0.48, 0.94, math.radians(35), k.rng, True
    faite, porte, fen = haut + 0.012 + p * math.tan(pente), (-0.33, -0.1, 0.5, 0.8), (0.215, 0.385, 0.62, 0.83)

    def sous(y):
        return faite - math.tan(pente) * abs(y)
    f0 = -p                                                   # façade : planches autour de la trappe et de la fenêtre
    for x0, x1, z0, z1 in ((-l, porte[0], bas, haut), (porte[0], porte[1], porte[3], haut), (porte[0], porte[1], bas, porte[2]), (porte[1], fen[0], bas, haut), (fen[0], fen[1], bas, fen[2]), (fen[0], fen[1], fen[3], haut), (fen[1], l, bas, haut)):
        lambris(k, x0, x1, z0, z1, f0, m, pas=0.08)
    debut = len(k.parts)
    lambris(k, -l, l, bas, haut, f0, m, pas=0.084)
    tour_de_murs(k, debut, 2)
    for tours in (1, 3):                                      # pignons
        debut = len(k.parts)
        lambris(k, -p, p, bas, sous, -l, m, pas=0.0725)
        tour_de_murs(k, debut, tours)
    for s in (-1, 1):                                         # quatre pieds qui montent jusqu'au toit, contrefiches
        for q in (-1, 1):
            lame(k, (s * l, q * p, 0), (s * l, q * p, haut + 0.005), 0.052, 0.052, blanc, bas=0.8, coin=0.003, color="#ffffff")
            lame(k, (s * (l - 0.022), q * p, bas - 0.17), (s * (l - 0.17), q * p, bas - 0.022), 0.04, 0.03, pin, color=nuance(k, use))
    k.box((2 * l - 0.054, 2 * p + 0.03, 0.03), (0, 0, bas - 0.024), pin, r=0.002, seg=1, color=nuance(k, use))
    debut = len(k.parts)                                      # intérieur sombre, faîte le long de X
    dedans(k, -p + 0.0055, p - 0.0055, -l + 0.0055, l - 0.0055, bas + 0.012, lambda y: sous(y) - 0.002, pin, "#6f604c")
    toit(k, p + 0.095, l + 0.09, faite, pente, pin, 4, 0.1, pin, "#a4988a", rive=0.07, ep=0.016, epais=0.01, aile=0.075)
    k.group(debut, (0, 0, 0), (0, 0, 90))

    cadre(k, *porte, f0, blanc, large=0.03, ep=0.012)
    cadre(k, *fen, f0, blanc, large=0.03, ep=0.012, croix=True)
    grillage_droit(k, *fen, f0 + 0.012)
    for z in (porte[2] - 0.034, porte[3] + 0.018):            # trappe à glissière, garée à droite de l'entrée
        k.box((0.52, 0.016, 0.016), (-0.09, f0 - 0.02, z), blanc, r=0.002, seg=1)
    k.box((0.212, 0.012, 0.316), (0.045, f0 - 0.0195, porte[2] - 0.017), blanc, r=0.002, seg=1, color="#f3efe6")
    for z in (0.545, 0.73):
        k.box((0.18, 0.01, 0.03), (0.045, f0 - 0.0305, z), blanc, r=0.002, seg=1)
    k.lathe([(0.006, 0), (0.0055, 0.012), (0.012, 0.016), (0.013, 0.021), (0.0095, 0.026), (0, 0.0275)], (-0.03, f0 - 0.0255, 0.655), "lib_zinc", 10, rot=(90, 0, 0))

    a, b = Vector((-0.215, f0 - 0.03, bas + 0.004)), Vector((-0.215, f0 - 0.66, 0.012))                                       # rampe à tasseaux
    pente_r = (b - a).normalized()
    dessus = Vector((0, 0, 1)) - pente_r * pente_r.z
    dessus.normalize()
    lame(k, a, b, 0.2, 0.018, pin, up=dessus, color=nuance(k, "#d8c7ad"), coupes=(0.2,))
    for i in range(7):
        c = a.lerp(b, (i + 0.7) / 7.3) + dessus * 0.0145
        lame(k, c - Vector((0.095, 0, 0)), c + Vector((0.095, 0, 0)), 0.02, 0.013, pin, up=dessus, color=nuance(k, use))

    pondoir(k, -l - 0.004, m, blanc, pin, use)
    paille = Houppe(k)                                        # paille : sur le plancher, un peu sur le seuil et sous la rampe
    for i in range(90):
        dehors, a = i % 5 == 0, rng.uniform(0, math.pi)
        c = Vector((rng.uniform(-0.36, -0.06), f0 - rng.uniform(0.35, 0.75), 0.004)) if dehors else Vector((rng.uniform(-0.33, -0.1), f0 + rng.uniform(-0.028, 0.16), bas + 0.018 + rng.uniform(0, 0.02)))
        axe = Vector((math.cos(a), math.sin(a), rng.uniform(-0.1, 0.25) * (not dehors)))
        paille.feuille(c - axe * 0.05, axe, Vector((0, -0.2, 1)), rng.uniform(0.07, 0.12), 0.006, linear(rng.choice(("#e0c273", "#cfac5a", "#ead594"))))
    grains = []
    for i in range(26):
        a, t = 2.4 * i, 0.09 * math.sqrt((i + 0.5) / 26)
        grains.append((Vector((0.21 + t * math.cos(a), f0 - 0.53 + t * math.sin(a), 0)), Vector((0, 0, 1))))
    paille.poser("lib_foliage", 0.001)
    semis(k, grains, 0.0045, 0.004, "lib_foliage", 5, color="#dba744")
    poule(k, 0.31, f0 - 0.37, -118, ROUSSE, picore=True)
    poule(k, -0.44, f0 - 0.42, -52, BLANCHE)


def grillage_droit(k, x0, x1, z0, z1, y, pas=0.024, r=0.0013):
    """Grillage à mailles carrées tendu dans un cadre."""
    nx, nz = round((x1 - x0) / pas), round((z1 - z0) / pas)
    lignes = [[(x0 + (x1 - x0) * i / nx, y, z0), (x0 + (x1 - x0) * i / nx, y, z1)] for i in range(1, nx)] + [[(x0, y + r, z0 + (z1 - z0) * i / nz), (x1, y + r, z0 + (z1 - z0) * i / nz)] for i in range(1, nz)]
    return k.strands(lignes, r, "lib_zinc", 3)


def pondoir(k, x, m, blanc, pin, use):
    """Pondoir accolé au pignon gauche (x), couvercle en pente à charnières de zinc."""
    d, w, z0, z1, z2 = 0.23, 0.23, 0.5, 0.71, 0.8              # profondeur, demi-largeur, dessous, bord bas et bord haut du couvercle

    def dessus(u):                                            # u = distance au bord extérieur
        return z1 + (z2 - z1) * u / d
    lambris(k, x - d, x, z0, lambda u: dessus(u - x + d), -w, m, pas=0.08)
    debut = len(k.parts)
    lambris(k, -x, -x + d, z0, lambda u: dessus(-u - x + d), -w, m, pas=0.08)
    tour_de_murs(k, debut, 2)
    debut = len(k.parts)
    lambris(k, -w, w, z0, z1, x - d, m, pas=0.08)
    tour_de_murs(k, debut, 3)
    k.box((d, 2 * w, 0.018), (x - d / 2, 0, z0 - 0.016), pin, r=0.002, seg=1, color=nuance(k, use))
    for s in (-1, 1):
        lame(k, (x - d, s * w, z0 - 0.004), (x - d, s * w, z1 - 0.004), 0.036, 0.036, blanc, coin=0.003, color="#ffffff")
    monte = Vector((d, 0, z2 - z1)).normalized()
    dehors = Vector((-monte.z, 0, monte.x))
    o = Vector((x - d, 0, z1)) + dehors * 0.011
    lame(k, o - monte * 0.045, o + monte * 0.243, 2 * w + 0.09, 0.02, pin, up=dehors, color=nuance(k, "#a4988a"))
    for y in (-0.15, 0.15):
        lame(k, o + monte * 0.13 + dehors * 0.0115 + Vector((0, y, 0)), o + monte * 0.236 + dehors * 0.0115 + Vector((0, y, 0)), 0.028, 0.003, "lib_zinc", up=dehors, coin=0.001)
