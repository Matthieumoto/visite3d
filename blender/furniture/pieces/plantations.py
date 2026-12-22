"""Plantations : ce qu'on plante en pot, en bac, contre un mur ou en massif. Feuillages, herbes et fleurs viennent de vegetation.py.

Dehors, un pot ou un bac se recolore ; la plante garde ses couleurs. Une plante de pleine terre se recolore par ses fleurs ou ses feuilles.
"""
import math

from mathutils import Vector, noise

from kit import linear, piece, smooth_path
from pieces.exterieur import TECKS
from pieces.exterieur import nuance as veinage
from pieces.plantes import OR, TERRES, pot
from pieces.vegetation import AMANDE, DELTA, HAUT, LOSANGE, Houppe, bois, charpente, epi, etoile, hasard, nuance

BACS = [*TECKS, ("blanc", "Blanc", "#efece5")]
BETONS = [("gris", "Gris béton", "#b9b6b0"), ("anthracite", "Anthracite", "#55575a"), ("blanc", "Blanc", "#efebe3"), ("sable", "Sable", "#cdb596")]


# --------------------------------------------------------------------------- feuilles découpées, feuilles composées

def decoupe(*bord, centre=None, image=(0.02, 0.96, 0.92)):
    """Forme de feuille symétrique (voir LOSANGE) : bord = une moitié du contour, de l'attache à la pointe, en part de la longueur et de la
    largeur. Triangles en éventail autour de l'attache, ou du point `centre` de la nervure quand les lobes repartent en arrière."""
    tour = ((0, 0), *((a, -b) for a, b in bord), (1, 0), *bord[::-1])
    n = len(tour)
    if centre is None:
        return tour, tuple((0, i, i + 1) for i in range(1, n - 1)), image
    return (*tour, (centre, 0)), tuple((n, i, (i + 1) % n) for i in range(n)), image


PALMEE = decoupe((0.08, 0.42), (0.3, 0.13), (0.62, 0.5), (0.53, 0.1), centre=0.32)       # érable du Japon : cinq lobes pointus
PENNE = decoupe((0.06, 0.5), (0.5, 0.36))                                                 # foliole de fougère : large au pied, longue pointe
PETALE = decoupe((0.55, 0.5), (0.95, 0.27))                                               # large, rond au bout


def le_long(axe, q):
    """Point et direction à la part q (0 à 1) d'une ligne lissée."""
    x = q * (len(axe) - 1)
    i = min(int(x), len(axe) - 2)
    return axe[i].lerp(axe[i + 1], x - i), (axe[min(i + 2, len(axe) - 1)] - axe[max(i - 1, 0)]).normalized()


def composee(h, axe, paires, long, large, ton, forme=LOSANGE, debut=0.2, ouvre=66, profil=lambda q: 1, tombe=0.12):
    """Feuille composée : folioles par paires de chaque côté de `axe`, une au bout. debut = pétiole nu ; ouvre = angle avec l'axe (degrés),
    refermé vers la pointe ; profil(q) = longueur des folioles de l'attache (0) au bout (1). Dressée, elle montre son dos ; couchée, son dessus."""
    rng, loin = h.k.rng, axe[-1] - axe[0]
    d = Vector((loin.x, loin.y, 0)).normalized()
    cote = d.cross(HAUT)
    for j in range(paires + 1):
        q = (j + 0.5) / (paires + 0.5)
        p, sens = le_long(axe, min(1, debut + (1 - debut) * q))
        penche = math.degrees(math.atan2(sens.dot(d), sens.z))
        couche = min(1, max(0, (penche - 25) / 45))
        lum = (d * (1 - 0.75 * couche) + HAUT * (0.1 + 0.9 * couche)).normalized()
        dessus = cote.cross(sens).normalized() * (1 if penche > 48 else -1)
        for s in (-1, 1) if j < paires else (0,):
            o = math.radians(ouvre - 22 * q + rng.uniform(-6, 6)) if s else 0
            vers = (sens * math.cos(o) + cote * s * math.sin(o) - HAUT * tombe).normalized()
            face = (dessus - vers * dessus.dot(vers)).normalized()
            h.feuille(p, vers, face, long * profil(q) * rng.uniform(0.92, 1.08), large * profil(q) ** 0.5, ton(HAUT), lum, forme, 0.1, 0.75)


# --------------------------------------------------------------------------- bacs, terre, fleurs, fruits

def rond(o):
    """Efface les arêtes vives d'une pièce à peu de pans (fruit, canne) : elle paraît ronde."""
    o.data.set_sharp_from_angle(angle=math.pi)
    return o


def bac(k, w, d, h, rangs, ep=0.02, chapeau=0.06, pied=0.02):
    """Bac en planches : `rangs` planches par face, 3 mm entre elles, sur deux patins ; chapeau à plat, coupé d'onglet. w, d, h hors tout.
    Rend la hauteur du dessus."""
    deb, haut = 0.008, h - ep
    p = (haut - pied + 0.003) / rangs

    def piece_de_bois(size, at, grain, color=None):
        k.box(size, at, "tint_oak", r=0.002, seg=1, color=color or veinage(k), grain=grain)
    for i in range(rangs):
        z = pied + p * i
        for s in (-1, 1):
            piece_de_bois((w - 2 * deb, ep, p - 0.003), (0, s * (d / 2 - deb - ep / 2), z), 0)
            piece_de_bois((ep, d - 2 * deb - 2 * ep - 0.002, p - 0.003), (s * (w / 2 - deb - ep / 2), 0, z), 1)
    a, b, c = w / 2, d / 2, chapeau
    for s in (-1, 1):                                         # onglets : 1 mm de jeu
        for coin in (((-a + 0.001, -b), (a - 0.001, -b), (a - c - 0.001, -b + c), (-a + c + 0.001, -b + c)),
                     ((a, -b + 0.001), (a, b - 0.001), (a - c, b - c - 0.001), (a - c, -b + c + 0.001))):
            k.prism([(s * x, s * y) for x, y in coin], ep, (0, 0, haut), "tint_oak", 0.002, color=veinage(k))
        piece_de_bois((0.06, d - 0.06, pied), (s * (w / 2 - 0.16), 0, 0), 1, "#8d8d8d")
    return h


def terre(k, w, d, z, bosse=0.016, pas=0.075):
    """Terre d'un bac : surface grumeleuse, plate contre les planches."""
    nx, ny, graine = round(w / pas), round(d / pas), k.rng.uniform(0, 50)

    def relief(i, j):
        x, y = w * (i / nx - 0.5), d * (j / ny - 0.5)
        bord = min(1, 3 * min(i / nx, 1 - i / nx, j / ny, 1 - j / ny) + 0.1)
        return x, y, z + bosse * bord * (0.5 + 1.3 * noise.noise(Vector((x * 11, y * 11, graine))))
    return k.sheet([[relief(i, j) for i in range(nx + 1)] for j in range(ny + 1)], "lib_soil", soft=True)


def marguerite(f, x, tiges, pied, bout, face, r, coeur="#e0a83a"):
    """Marguerite : tige, pétales en étoile (f), cœur bombé (x)."""
    tiges.append([pied, bout])
    q = f.k.rng.uniform(0.88, 1)
    f.corolle(bout, face, r, 10, (q, q, q), 0.42, f.k.rng.uniform(-0.12, 0.16))
    x.corolle(bout + face * 0.003, face, r * 0.3, 5, linear(coeur), 1.0, 0.6, DELTA)


def rose(f, p, face, r, ton):
    """Rose ouverte : trois rangs de pétales, de plus en plus dressés et sombres autour du cœur."""
    rng, face = f.k.rng, face.normalized()
    u = face.orthogonal().normalized()
    v, a0 = face.cross(u), rng.uniform(0, math.tau)
    rangs = ((5, 1.0, 1.05, 16, 1.0, PETALE), (4, 0.76, 0.9, 44, 0.8, PETALE), (3, 0.52, 0.56, 72, 0.58, LOSANGE))
    for rang, (n, long, large, monte, clair, forme) in enumerate(rangs):
        for i in range(n):
            a, m, q = a0 + math.tau * (i + 0.5 * rang) / n, math.radians(monte + rng.uniform(-7, 7)), clair * rng.uniform(0.92, 1)
            loin = u * math.cos(a) + v * math.sin(a)
            axe, dessus = loin * math.cos(m) + face * math.sin(m), face * math.cos(m) - loin * math.sin(m)
            f.feuille(p + face * 0.002 * rang, axe, dessus, r * long, r * large, tuple(q * c for c in ton), (face * 0.8 + loin * 0.4).normalized(), forme, 0.2, 0.6)


def fruit(k, p, r, couleur, haut=1.0, pointe=0.0, seg=7, rot=(0, 0, 0)):
    """Fruit rond pendu sous p : haut = hauteur en part du diamètre ; pointe = bout étiré (citron)."""
    b = 2 * r * haut
    tour = [(0.3 * r, 0), (0.8 * r, 0.2 * b), (r, 0.5 * b), (0.66 * r, 0.84 * b)] if pointe else [(0.62 * r, 0.1 * b), (r, 0.46 * b), (0.8 * r, 0.82 * b)]
    profil = [(0, -pointe * r), *tour, (0, b if pointe else 0.96 * b)]
    o = rond(k.lathe(profil, (0, 0, 0), "lib_wax", seg, rot=rot, color=couleur))
    o.matrix_world.translation = Vector(p) - o.matrix_world.to_3x3() @ Vector((0, 0, b))
    return o


# --------------------------------------------------------------------------- pots et bacs plantés

@piece("jardiniere_120", "Jardinière en bois fleurie", "outdoor", "outdoor_decor", variants=BACS, styles=["contemporain", "jardin", "scandinave", "bord-de-mer"],
       tags=["jardin", "terrasse", "balcon", "jardinière", "bac", "bois", "fleurs", "graminées", "marguerites"])
def jardiniere_120(k):
    bord = bac(k, 1.2, 0.4, 0.45, 4)
    z, rng = bord - 0.05, k.rng
    terre(k, 1.146, 0.346, z)
    vert, blond, violet = nuance(k, 0.14, couleur="#8db463"), nuance(k, 0.2, 0.08, couleur="#a5bb68"), nuance(k, 0.13, 0.05, couleur="#9a83ca")
    gris, h, x, f, tiges = nuance(k, 0.12, 0.05, couleur="#b3c1a8"), Houppe(k, (0, 0, z)), Houppe(k), Houppe(k), []
    for px, long in ((-0.36, 0.45), (0.02, 0.5), (0.37, 0.44)):      # graminées : brins fins qui retombent, blonds au bout
        x.gerbe((px, 0.0, z), 92, long, 0.0075, blond, base=0.04, couche=43, segs=4, chute=0.36, bout=linear("#d8d09a"))
    for px, py, r in ((-0.2, -0.03, 0.115), (0.22, -0.04, 0.12), (-0.5, -0.05, 0.085), (0.51, -0.05, 0.08), (0.01, -0.1, 0.085)):
        h.touffe((px, py, z + 0.05), (r, 0.09, 0.1))
    h.coeur(0.84, 0.6, 1, couleur="#86ac5c")
    h.feuiller(280, 0.07, 0.03, vert, rentre=0.2, bas=-0.2, ouvre=(14, 74), pend=0.1, vent=0.6, eclat=0.25)
    for i in range(27):                                       # marguerites au-dessus de leur feuillage
        c = (-0.2, 0.22)[i % 2] if i < 21 else (-0.49, 0.5, 0.0)[i % 3]
        a, t = OR * i, math.sqrt((i % 13 + 0.5) / 13)
        pied = Vector((c + 0.03 * math.cos(a), -0.03, z + 0.05))
        bout = Vector((c + 0.13 * t * math.cos(a), -0.06 + 0.09 * t * math.sin(a), z + rng.uniform(0.14, 0.27)))
        face = (HAUT + Vector((0.4 * t * math.cos(a) + rng.uniform(-0.2, 0.2), rng.uniform(-0.9, -0.2), 0))).normalized()
        marguerite(f, x, tiges, pied, bout, face, rng.uniform(0.025, 0.031))
    for i in range(15):                                       # sauges violettes au fond
        a, c = OR * i, (-0.19, 0.2)[i % 2]
        pied = Vector((c, 0.1, z))
        bout = pied + Vector((0.11 * math.cos(a), 0.04 * math.sin(a), rng.uniform(0.34, 0.45)))
        tiges.append([pied, bout])
        epi(x, bout - (bout - pied).normalized() * rng.uniform(0.17, 0.23), bout, 0.0165, violet, 7)
    for i in range(17):                                       # dichondra argenté qui passe par-dessus le bord, en trois rideaux
        px, bas = (-0.36, 0.08, 0.44)[i % 3] + rng.gauss(0, 0.055), rng.uniform(0.07, 0.3)
        ligne = smooth_path([(px, -0.13, z + 0.02), (px, -0.185, bord + 0.014), (px, -0.216, bord - 0.03), (px + rng.uniform(-0.04, 0.04), -0.216, bord - bas)], 0.026)
        for p in ligne:
            n0 = Vector((rng.uniform(-0.5, 0.5), -0.9, 0.35 + max(0, 12 * (p.z - bord + 0.01)))).normalized()
            h.ecaille(p + n0 * 0.004, n0, 0.034, 0.035, gris(HAUT), AMANDE, ouvre=(5, 50), vent=1.1)
        tiges.append([*ligne[2:-1:4], ligne[-1]])
    h.poser("lib_leaves", 0.001)
    x.poser("lib_foliage", 0.001)
    f.poser("lib_petal", 0.001)
    k.strands(tiges, 0.0013, "lib_foliage", 3, color="#93a566")


@piece("pot_grand", "Érable du Japon en grand pot", "outdoor", "outdoor_decor", variants=BETONS, styles=["japandi", "contemporain"],
       tags=["jardin", "terrasse", "entrée", "pot", "grand", "érable du japon", "arbuste", "béton"])
def pot_grand(k):
    z = pot(k, [(0.2, 0), (0.212, 0.008), (0.274, 0.43), (0.278, 0.446), (0.278, 0.46)], "tint_concrete", ep=0.026, terre=0.045, seg=36)
    h = Houppe(k, (0, 0, 1.08), 0.12)
    for cap, loin, haut, r in ((20, 0.3, 0.86, 0.2), (95, 0.31, 0.98, 0.21), (170, 0.34, 0.84, 0.2), (240, 0.3, 0.95, 0.21), (310, 0.33, 1.02, 0.2), (50, 0.18, 1.18, 0.2),
                               (140, 0.2, 1.24, 0.2), (215, 0.2, 1.16, 0.2), (290, 0.17, 1.3, 0.19), (0, 0.03, 1.44, 0.17)):
        h.touffe((loin * math.cos(math.radians(cap)), loin * math.sin(math.radians(cap)), haut), (r, r, 0.42 * r))      # étages plats, comme taillés en nuages
    for j, cap in enumerate((70, 190, 310)):                  # trois troncs, chacun porte les étages de son côté
        d = Vector((math.cos(math.radians(cap)), math.sin(math.radians(cap)), 0))
        axe = [d * 0.025 + HAUT * (z - 0.02), d * 0.06 + HAUT * (z + 0.16), d * 0.055 + Vector((0.015, -0.01, z + 0.36)), d * 0.09 + HAUT * (z + 0.6), d * 0.07 + HAUT * 1.3]
        bois(k, axe, 0.016, 0.006, 6, "lib_foliage", 0.09, noeuds=0.003, color="#8f7867")
        charpente(k, axe[1:], [t for i, t in enumerate(h.touffes) if i % 3 == j], (0.15, 0.95), 0.008, 0.003, 4, "lib_foliage", color="#8f7867")
    rouge = nuance(k, 0.16, 0.12, couleur="#c2583f")
    h.coeur(0.62, 0.36, 1, couleur="#a5483a")
    h.feuiller(270, 0.08, 0.08, rouge, PALMEE, rentre=0.12, bas=-0.55, fond=0.75, ouvre=(-12, 30), pend=0.5, vent=0.6, eclat=0.25)
    h.feuiller(1100, 0.07, 0.05, rouge, DELTA, rentre=0.6, bas=-0.9, fond=0.5, ouvre=(-12, 40), pend=0.5, vent=0.7, eclat=0.2)
    h.poser("lib_leaves", 0.002)
    m = Houppe(k, (0, 0, z - 0.3), 0.3)                       # coussin de mousse au pied
    m.touffe((0, 0, z - 0.012), (0.205, 0.205, 0.034))
    m.coeur(1, 0.9, 3, maille=0.16, couleur="#93ad5c")
    m.poser("lib_leaves", 0.001)


@piece("pot_agrume", "Citronnier en pot", "outdoor", "outdoor_decor", variants=TERRES, styles=["mediterraneen", "classique"],
       tags=["jardin", "terrasse", "entrée", "pot", "citronnier", "agrume", "fruits", "terre cuite", "méditerranée"])
def pot_agrume(k):
    debut = len(k.parts)
    z = pot(k, [(0.135, 0), (0.146, 0.004), (0.177, 0.15), (0.186, 0.157), (0.187, 0.172), (0.181, 0.179), (0.2, 0.272), (0.222, 0.279), (0.229, 0.288), (0.231, 0.336), (0.225, 0.347)],
            "tint_terracotta", ep=0.02, terre=0.045, seg=28)
    k.group(debut, (0, 0, 0.022))
    for i in range(3):                                        # cales en terre cuite
        a = math.radians(30 + 120 * i)
        k.box((0.07, 0.04, 0.022), (0.112 * math.cos(a), 0.112 * math.sin(a), 0), "tint_terracotta", r=0.004, seg=1, rot=(0, 0, 30 + 120 * i))
    z += 0.022
    h, rng, vert = Houppe(k, (0, 0, 1.2), 0.14), k.rng, nuance(k, 0.14, couleur="#7fab58")
    profil = [(0.92, 0.18), (1.03, 0.32), (1.2, 0.38), (1.38, 0.3), (1.5, 0.12)]
    h.ramure(profil, 13, 0.15, plat=0.9)
    tronc = [(0.01, 0.0, z - 0.02), (0.016, 0.004, z + 0.2), (-0.006, 0.01, z + 0.42), (0, 0, 1.02), (0, 0, 1.25)]
    bois(k, tronc, 0.017, 0.009, 7, "lib_foliage", 0.08, noeuds=0.002, color="#9c8b70")
    charpente(k, tronc[2:], h.touffes[::2], (0.1, 0.9), 0.007, 0.003, 4, "lib_foliage", color="#93905f")
    k.tube([(-0.03, 0.03, z - 0.02), (-0.018, 0.02, 1.08)], 0.0055, "lib_foliage", seg=5, color="#c9b27c")       # tuteur et ses deux liens
    for q in (z + 0.18, z + 0.42):
        lien = [(0.022 * math.cos(math.tau * i / 8) - 0.004, 0.018 * math.sin(math.tau * i / 8) + 0.012, q + 0.004 * math.sin(math.tau * i / 8)) for i in range(8)]
        k.tube(lien, 0.0028, "lib_foliage", seg=4, closed=True, color="#d8c7a0")
    h.tapisser(h.masse(profil, 0.62, 0.4, maille=0.9, couleur="#7ca557"), 260, 0.085, 0.045, vert)
    h.feuiller(440, 0.09, 0.047, vert, AMANDE, rentre=0.2, bas=-0.85, fond=0.65, ouvre=(5, 55), pend=0.55, vent=0.7, eclat=0.25)
    h.feuiller(460, 0.09, 0.047, vert, DELTA, rentre=0.55, bas=-0.9, fond=0.5, ouvre=(0, 50), eclat=0.2)
    h.poser("lib_leaves", 0.002)
    for i, d in h.sites(68, -0.75)[1::4]:                     # citrons, un peu verts à l'attache
        r, q = rng.uniform(0.029, 0.034), rng.uniform(0.9, 1)
        o = fruit(k, h.peau(i, d) + d * 0.03 + HAUT * 0.01, r, None, 1.2, 0.22, 8, (rng.uniform(-22, 22), rng.uniform(-22, 22), rng.uniform(0, 90)))
        k.paint(o, lambda x, y, zz, q=q, r=r: tuple(q * (a + (b - a) * min(1, max(0, zz / (2.4 * r)) ** 3)) for a, b in zip(linear("#f9e04c"), linear("#c5c952"))))
    f = Houppe(k)
    for i, d in h.sites(60, -0.2)[2::6]:                      # fleurs blanches par deux ou trois
        for _ in range(rng.choice((2, 3))):
            n0 = (d + hasard(rng) * 0.3).normalized()
            f.corolle(h.peau(i, d) + n0 * 0.02 + hasard(rng) * 0.008, n0, 0.018, 5, (1, 0.99, 0.95), 0.5, 0.35)
    f.poser("lib_petal", 0.001)


def laitue(h, c, r, coeur, bord):
    """Laitue pommée : une couronne étalée, une autre à demi dressée, puis des feuilles rabattues en boule. coeur, bord = couleurs linéaires."""
    rng, c = h.k.rng, Vector(c)
    a0 = rng.uniform(0, math.tau)

    def mele(q, part):
        return [q * ((1 - part) * x + part * y) for x, y in zip(coeur, bord)]

    def cap(a):
        return Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
    for n, leve, long, tour, part in ((6, 8, r, 0, 1), (5, 33, 0.78 * r, 0.5, 0.75)):
        for i in range(n):
            (d, cote), monte = cap(a0 + tour + math.tau * i / n + rng.uniform(-0.12, 0.12)), math.radians(leve + rng.uniform(-3, 3))
            axe, dos, lum = d * math.cos(monte) + HAUT * math.sin(monte), HAUT * math.cos(monte) - d * math.sin(monte), (HAUT + d * 0.35).normalized()
            q, g = rng.uniform(0.86, 1.04), long * rng.uniform(0.94, 1.06)

            def place(u, b, plis=0.0):                        # bords relevés, l'un par-dessus la voisine, l'autre dessous
                return c + g * (axe * u + cote * b + dos * (0.32 * b * b + 0.16 * b - 0.14 * u * u + plis))
            pied = h.point(place(0.08, 0), lum, mele(0.7 * q, 0))
            rang = [h.point(place(0.52, b), lum, mele(q, 0.35 * part)) for b in (-0.3, 0, 0.3)]
            frise = [h.point(place(u, b, (0.08 if j % 2 else -0.05) * rng.uniform(0.6, 1.3)), lum, mele(q, part))
                     for j, (u, b) in enumerate(((0.4, -0.46), (0.7, -0.52), (0.93, -0.3), (1.0, 0.0), (0.93, 0.3), (0.7, 0.52), (0.4, 0.46)))]
            for tri in ((pied, rang[0], rang[1]), (pied, rang[1], rang[2]), (rang[0], frise[0], frise[1]), (rang[0], frise[1], frise[2]), (rang[0], frise[2], rang[1]),
                        (rang[1], frise[2], frise[3]), (rang[1], frise[3], frise[4]), (rang[1], frise[4], rang[2]), (rang[2], frise[4], frise[5]), (rang[2], frise[5], frise[6])):
                h.bm.faces.new(tri)
    for i in range(4):                                        # la boule : chaque feuille passe le sommet et couvre un peu la précédente
        (d, cote), g, q = cap(a0 + 1.7 * i), 0.41 * r * (1 + 0.05 * i), rng.uniform(0.92, 1.04)

        def bombe(monte, tourne, ecart=1.0):
            m, t = math.radians(monte), math.radians(tourne)
            n0 = (d * math.cos(t) + cote * math.sin(t)) * math.cos(m) + HAUT * math.sin(m)
            return c + HAUT * 0.16 * r + n0 * g * ecart, (n0 + HAUT * 0.5).normalized()
        bas, haut, bout = [[h.point(*bombe(m, t, e), mele(q * clair, p)) for m, t, e, clair, p in rang] for rang in (
            [(-12, -48, 1, 0.66, 0.1), (-12, 0, 1, 0.72, 0.1), (-12, 48, 1, 0.66, 0.1)],
            [(38, -66, 1.03, 0.95, 0.4), (42, 0, 1, 0.9, 0.1), (38, 66, 1.03, 0.95, 0.4)],
            [(68, -84, 1.03, 1, 0.45), (104, 0, 1.03, 1.06, 0.45), (68, 84, 1.03, 1, 0.45)])]
        for x, y in ((bas, haut), (haut, bout)):
            for j in (0, 1):
                h.bm.faces.new((x[j], x[j + 1], y[j + 1]))
                h.bm.faces.new((x[j], y[j + 1], y[j]))


def tomate(k, h, pied, haut, tiges):
    """Pied de tomates : tige menée le long d'un tuteur, feuilles composées, plus grandes en bas, grappes de fruits plus mûres en bas."""
    rng, vert = k.rng, nuance(k, 0.15, couleur="#86ab5a")
    c, sommet = Vector(pied), haut * 0.93
    k.tube([c + Vector((0.012, 0.012, -0.03)), c + Vector((0.012, 0.012, haut))], 0.0065, "lib_pine", seg=5, color="#e6d3a4")
    tige = smooth_path([c + Vector((0.012 * math.cos(9 * t), 0.012 * math.sin(9 * t), t * sommet)) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)], 0.12)
    tiges.append(tige)
    for _ in range(46):                                       # petites feuilles serrées le long de la tige
        p, o = le_long(tige, rng.uniform(0.2, 0.97))[0], hasard(rng).normalized()
        n0 = Vector((o.x, o.y, 0.5)).normalized()
        h.ecaille(p + o * rng.uniform(0.03, 0.1), n0, 0.085, 0.055, tuple(0.72 * x for x in vert(n0)), DELTA, ouvre=(0, 45), vent=0.7)
    for i in range(17):
        t, a = 0.12 + 0.88 * i / 16, OR * i + pied[0] * 7
        p, _ = le_long(tige, t)
        d = Vector((math.cos(a), math.sin(a), 0))
        long = (0.21 - 0.09 * t) * rng.uniform(0.88, 1.1) * (1 - 0.45 * max(0, d.y))       # plus court derrière, vers le bord du bac
        axe = smooth_path([p, p + d * long * 0.5 + HAUT * long * 0.24, p + d * long - HAUT * long * 0.16], 0.04)
        composee(h, axe, 2, long * 0.55, long * 0.36, vert, AMANDE, 0.26, 72, lambda q: 0.75 + 0.35 * q, 0.35)
        tiges.append([axe[0], axe[len(axe) // 2], axe[-1]])
    for g, t in enumerate((0.24, 0.42, 0.6)):
        a, (p, _) = OR * g * 2 + pied[0] * 5 - 1.6, le_long(tige, t)
        d = Vector((math.cos(a), -abs(math.sin(a)), 0))
        bout = p + d * 0.085 - HAUT * 0.04
        tiges.append([p, bout])
        for j in range(4 - g % 2):
            r = rng.uniform(0.021, 0.027) * (1 - 0.18 * g)
            couleur = rng.choice(("#cf3a26", "#d9482b")) if g + j / 3 < 1.9 else rng.choice(("#e08a3a", "#a9b552"))
            fruit(k, bout + Vector((0.026 * math.cos(2.1 * j), 0.022 * math.sin(2.1 * j), 0.02 - 0.026 * j)), r, couleur, 0.86, 0, 6)


@piece("bac_potager", "Carré potager", "outdoor", "outdoor_decor", variants=BACS, styles=["jardin", "scandinave"],
       tags=["jardin", "potager", "bac", "bois", "légumes", "tomates", "salades", "aromates", "surélevé"])
def bac_potager(k):
    bord = bac(k, 1.2, 0.8, 0.4, 2, ep=0.027, chapeau=0.075)
    z, rng = bord - 0.05, k.rng
    terre(k, 1.128, 0.728, z, 0.02, 0.1)
    h, x, tiges = Houppe(k, (0, 0, z - 0.3)), Houppe(k, (0, 0, z)), []
    for px, haut in ((-0.36, 1.12), (0.0, 1.22), (0.36, 1.08)):
        tomate(k, h, (px, 0.185, z), haut, tiges)
    for i, (px, py) in enumerate(((-0.385, -0.185), (-0.15, -0.18), (0.08, -0.19), (-0.39, 0.045), (-0.16, 0.05), (0.07, 0.04))):
        laitue(x, (px, py, z + 0.012), rng.uniform(0.112, 0.125), linear("#b1c274"), linear("#7c3b3a" if i in (1, 3, 5) else "#759d49"))
    tiges += aromates(k, x, z)
    for px, py in ((-0.27, -0.3), (0.175, -0.305), (0.39, -0.3)):        # étiquettes en bois
        k.box((0.022, 0.003, 0.11), (px, py, z - 0.02), "lib_pine", r=0, rot=(-8, 0, rng.uniform(-9, 9)), color="#fff4dc", grain=2)
    h.poser("lib_leaves", 0.001)
    x.poser("lib_foliage", 0.001)
    k.strands(tiges, (0.0036, 0.002), "lib_foliage", 3, color="#8fa560")


def aromates(k, x, z):
    """Coin des aromates : basilic, sauge argentée, ciboulette et ses pompons mauves. Rend les tiges à poser."""
    basilic, sauge, tiges = Houppe(k, (0.36, -0.2, z - 0.05)), Houppe(k, (0.44, -0.02, z - 0.05)), []
    basilic.touffe((0.27, -0.21, z + 0.075), (0.09, 0.09, 0.09))
    basilic.touffe((0.23, -0.27, z + 0.05), (0.06, 0.055, 0.06))
    basilic.coeur(0.8, 0.6, 1, maille=0.7, couleur="#86b54c")
    basilic.feuiller(100, 0.052, 0.036, nuance(k, 0.14, couleur="#8fbf4f"), AMANDE, rentre=0.2, bas=-0.4, ouvre=(0, 50), eclat=0.25)
    sauge.touffe((0.4, 0.0, z + 0.03), (0.12, 0.08, 0.075))
    sauge.coeur(0.85, 0.55, 1, maille=0.4, couleur="#9dad8a")
    sauge.feuiller(170, 0.045, 0.018, nuance(k, 0.12, 0.05, couleur="#aebc9c"), LOSANGE, rentre=0.15, bas=-0.2, ouvre=(20, 75), pend=-0.4, vent=0.6, eclat=0.25)
    for plante in (basilic, sauge):
        plante.poser("lib_leaves", 0.001)
    pied = Vector((0.46, -0.24, z))
    x.gerbe(pied, 64, 0.27, 0.006, nuance(k, 0.14, couleur="#84ad58"), base=0.035, couche=30, segs=2, chute=0.12)
    for i in range(7):
        a = OR * i
        bout = pied + Vector((0.05 * math.cos(a), 0.045 * math.sin(a), k.rng.uniform(0.22, 0.28)))
        tiges.append([pied, bout])
        for j in range(9):
            n0 = Vector((math.cos(OR * j) * math.sqrt(1 - (j / 9) ** 2), math.sin(OR * j) * math.sqrt(1 - (j / 9) ** 2), j / 9 + 0.1)).normalized()
            etoile(x, bout + n0 * 0.008, n0, 0.0085, linear("#b993c9"))
    return tiges


# --------------------------------------------------------------------------- contre un mur

def treillage(k, w, h, nx, nz, ecart=0.025, teinte="#e3cfb2"):
    """Treillage de lattes à `ecart` du mur (y = 0) : montants derrière, traverses devant, quatre cales. Rend le y de sa face avant."""
    lat, ep = 0.034, 0.012
    for i in range(nx):
        k.box((lat, ep, h - 0.04), (-w / 2 + 0.03 + (w - 0.06) * i / (nx - 1), -ecart - ep / 2, 0.04), "lib_oak", r=0.0015, seg=1, color=veinage(k, teinte), grain=2)
    for j in range(nz):
        k.box((w, ep, lat), (0, -ecart - 1.5 * ep - 0.0002, 0.16 + (h - 0.24) * j / (nz - 1)), "lib_oak", r=0.0015, seg=1, color=veinage(k, teinte), grain=0)
    for sx in (-1, 1):
        for z in (0.3 * h, 0.85 * h):
            k.box((lat, ecart, 0.05), (sx * (w / 2 - 0.03), -ecart / 2, z), "lib_oak", r=0, color="#a58f76")
    return -ecart - 2 * ep


@piece("rosier_grimpant", "Rosier grimpant sur treillage", "outdoor", "outdoor_decor", mount="wall", mount_height=0, styles=["jardin", "classique", "mediterraneen"],
       variants=[("rose", "Rose ancien", "#e8a6b2"), ("blanc", "Blanc", "#f6f0e3"), ("rouge", "Rouge", "#b53342"), ("abricot", "Abricot", "#f0bb8c")],
       tags=["jardin", "façade", "mur", "treillage", "rosier", "roses", "fleurs", "grimpant", "terrasse"])
def rosier_grimpant(k):
    rng, devant = k.rng, treillage(k, 1.14, 2.1, 6, 9)
    cannes = [smooth_path([(x0, -0.14, 0), (x1, -0.1, 0.45), (x2, -0.075, 1.0), (x3, -0.075, 1.55), (x4, -0.08, zz)], 0.1)
              for x0, x1, x2, x3, x4, zz in ((0.05, -0.12, -0.36, -0.42, -0.28, 1.95), (0.07, 0.02, -0.12, -0.2, 0.0, 2.0), (0.09, 0.14, 0.2, 0.12, 0.28, 2.0),
                                             (0.11, 0.26, 0.42, 0.45, 0.38, 1.75), (0.04, -0.2, -0.45, -0.5, -0.46, 1.35))]
    for ligne in cannes:
        n = len(ligne[::2]) - 1
        rond(k.tube(ligne[::2], [0.012 - 0.0085 * (i / n) ** 0.8 for i in range(n + 1)], "lib_foliage", seg=5, color="#8a8f5c"))
    h, f, vert = Houppe(k), Houppe(k), nuance(k, 0.16, couleur="#87b05f")

    def autour(ligne, q, ecart):
        """Point au hasard près d'une canne, plus loin d'elle vers le haut ; sa lumière ; sa clarté, plus faible contre le treillage."""
        p, e = le_long(ligne, q)[0], ecart * (0.5 + 0.7 * q)
        o = Vector([max(-1.7 * e, min(1.7 * e, rng.gauss(0, e))) for _ in range(2)])
        saillie = min(0.1, abs(rng.gauss(0, 0.05))) * (1.2 - 0.8 * min(1, o.length / (2.2 * e)))
        p = Vector((max(-0.62, min(0.62, p.x + o.x)), min(devant - 0.012, p.y + 0.03 - saillie), min(2.06, p.z + o.y)))
        return p, Vector((3 * o.x, -0.55, 0.35 + 2.5 * o.y)).normalized(), min(1, 0.5 + 7 * saillie)
    for n, forme, ouvre in ((590, AMANDE, (5, 55)), (800, DELTA, (0, 45))):
        for _ in range(n):
            p, n0, clair = autour(rng.choice(cannes), 0.2 + 0.8 * rng.random() ** 0.8, 0.088)
            h.ecaille(p, n0, 0.072, 0.05, tuple(clair * (1 if forme is AMANDE else 0.75) * c for c in vert(n0)), forme, ouvre=ouvre, pend=0.7, vent=0.8, eclat=0.3)
    rameaux = []
    for i in range(42):                                       # roses en avant du feuillage, au bout de rameaux fins ; un bouton toutes les quatre
        ligne, q = cannes[i % 5], 0.32 + 0.68 * (i * 0.618 % 1)
        p, n0, _ = autour(ligne, q, 0.1)
        p.y = min(p.y, -0.1) - rng.uniform(0.03, 0.07)
        face, clair = (n0 + Vector((0, -0.6, 0)) + hasard(rng) * 0.25).normalized(), rng.uniform(0.88, 1)
        rameaux.append([le_long(ligne, q - 0.07)[0], p])
        if i % 4:
            rose(f, p, face, rng.uniform(0.038, 0.05), (clair,) * 3)
        else:
            f.corolle(p, face, 0.03, 4, (0.85 * clair,) * 3, 0.5, 2.0)
    k.strands(rameaux, 0.0022, "lib_foliage", 3, color="#7f8c52")
    h.poser("lib_leaves", 0.002)
    f.poser("tint_petal", 0.001)


# --------------------------------------------------------------------------- pleine terre

@piece("fougere_jardin", "Fougère", "outdoor", "hedge", styles=["japandi", "jardin"],
       variants=[("tendre", "Vert tendre", "#a3c566"), ("vert", "Vert", "#7aa75a"), ("cuivre", "Cuivrée", "#cd9258")],
       tags=["jardin", "fougère", "sous-bois", "ombre", "massif", "naturel"])
def fougere_jardin(k):
    h, rng, ton = Houppe(k), k.rng, nuance(k, 0.12, 0.08)
    axes = []
    for i in range(29):                                       # frondes en entonnoir : dressées au cœur, arquées au bord ; les 7 dernières, basses, cachent le pied
        basse, t, a = i > 21, min(1, math.sqrt((i + 0.5) / 22)), OR * i
        d, g = Vector((math.cos(a), math.sin(a), 0)), rng.uniform(0.88, 1.08)
        haut, loin = (0.17 * g, 0.44 * g) if basse else (g * (0.72 - 0.34 * t), g * (0.24 + 0.33 * t))
        axe = smooth_path([d * 0.03, d * (0.03 + 0.2 * loin) + HAUT * 0.52 * haut, d * 0.62 * loin + HAUT * 0.95 * haut, d * loin + HAUT * haut * (1 - 0.32 * t)], 0.03)
        axes.append([*axe[:-3:4], axe[-2]])
        composee(h, axe, 14 if basse else 20, 0.11, 0.03, ton, PENNE, 0.12, 76, lambda q: max(0.2, math.sin(math.pi * (0.1 + 0.86 * q)) ** 0.8), 0.1)
    h.poser("tint_leaves", 0.001)
    for i in range(3):                                        # crosses qui se déroulent
        a = OR * i + 0.8
        d, haut = Vector((math.cos(a), math.sin(a), 0)), 0.26 + 0.05 * i
        boucle = [d * (0.075 - (0.03 - 0.0022 * j) * math.cos(0.7 * j)) + HAUT * (haut + (0.03 - 0.0022 * j) * math.sin(0.7 * j)) for j in range(12)]
        axes.append([d * 0.02, d * 0.035 + HAUT * 0.6 * haut, *boucle])
    k.strands(axes, (0.0042, 0.0014), "lib_foliage", 3, color="#9a8a56")


def hibiscus(f, x, p, face, r, q):
    """Fleur d'hibiscus : cinq larges pétales (f), cœur pourpre et étamines crème (x)."""
    f.corolle(p, face, r, 5, (q, q, q), 0.62, 0.3, PETALE)
    x.corolle(p + face * 0.003, face, 0.42 * r, 5, [q * c for c in linear("#8e2c48")], 0.5, 0.34, LOSANGE)
    x.corolle(p + face * 0.004, face, 0.5 * r, 3, linear("#f3e3b4"), 0.16, 2.6, DELTA)


@piece("arbuste_fleuri", "Hibiscus de jardin", "outdoor", "hedge", styles=["jardin", "mediterraneen", "classique"],
       variants=[("mauve", "Mauve", "#c3a6da"), ("rose", "Rose", "#e9a9bc"), ("blanc", "Blanc", "#f6f1e8"), ("bleu", "Bleu", "#9aa9de")],
       tags=["jardin", "arbuste", "fleurs", "hibiscus", "althéa", "massif", "haie fleurie", "terrasse"])
def arbuste_fleuri(k):
    h, rng, vert = Houppe(k, (0, 0, 0.8), 0.16), k.rng, nuance(k, 0.15, couleur="#8ab05f")
    profil = [(0.26, 0.24), (0.55, 0.42), (0.95, 0.52), (1.22, 0.44), (1.42, 0.24)]
    h.ramure(profil, 19, 0.19, plat=1.0)
    for i in range(6):                                        # rameaux dressés, en gerbe depuis le pied
        d = Vector((math.cos(OR * i), math.sin(OR * i), 0))
        bois(k, [d * 0.03, d * 0.09 + HAUT * 0.4, d * 0.18 + HAUT * 0.8], 0.013, 0.007, 5, "lib_foliage", 0.3, color="#9a8a72")
    h.tapisser(h.masse(profil, 0.62, 0.42, maille=1.1, couleur="#85aa5b"), 380, 0.08, 0.055, vert)
    h.feuiller(600, 0.08, 0.054, vert, AMANDE, rentre=0.2, bas=-0.9, fond=0.65, ouvre=(5, 55), pend=0.6, vent=0.7, eclat=0.28)
    h.feuiller(1000, 0.078, 0.054, vert, DELTA, rentre=0.55, bas=-0.9, fond=0.45, ouvre=(0, 55), eclat=0.22)
    h.poser("lib_leaves", 0.002)
    f, x = Houppe(k), Houppe(k)
    for i, d in h.sites(150, -0.45)[::3]:
        face = (Vector((d.x, d.y, 0.35 * d.z + 0.15)) + hasard(rng) * 0.2).normalized()
        hibiscus(f, x, h.peau(i, d) + d * 0.026, face, rng.uniform(0.045, 0.056), rng.uniform(0.88, 1))
    f.poser("tint_petal", 0.001)
    x.poser("lib_petal", 0.001)


def canne(k, x, y, haut, r, penche):
    """Canne de bambou : un bourrelet clair puis une bague sombre à chaque nœud visible, lisse dans le feuillage. Rend sa ligne d'axe."""
    rng, z, rangs = k.rng, 0.1, [(0, 1.05, 0.7)]
    while z < 0.62 * haut:                                   # hauteur, rayon, clarté
        rangs += [(z, 1.2, 1.0), (z + 0.011, 0.95, 0.66)]
        z += rng.uniform(0.2, 0.26)
    rangs += [(0.8 * haut, 0.75, 0.95), (haut, 0.12, 0.95)]
    axe = [Vector((x, y, h)) + penche * (h / haut) ** 2 for h, _, _ in rangs]
    o, seg, ton = rond(k.tube(axe, [r * e * (1 - 0.35 * h / haut) for h, e, _ in rangs], "tint_wax", seg=5)), 5, rng.uniform(0.88, 1)
    for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
        d.color = (*(ton * rangs[loop.vertex_index // seg][2],) * 3, 1)
    return smooth_path(axe[:: max(1, len(axe) // 5)] + [axe[-1]], 0.1)


@piece("bambous_160", "Écran de bambous", "outdoor", "hedge", styles=["japandi", "contemporain"],
       variants=[("dore", "Bambou doré", "#d9c36d"), ("vert", "Bambou vert", "#9db365"), ("noir", "Bambou noir", "#4a403a")],
       tags=["jardin", "bambou", "brise-vue", "clôture", "haie", "terrasse", "haut", "persistant"])
def bambous_160(k):
    rng, h, vert, rameaux = k.rng, Houppe(k), nuance(k, 0.16, 0.12, couleur="#a4c465"), []
    contour = [(0.74 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), 0.19 * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a))) for a in (math.tau * i / 26 for i in range(26))]
    k.rumple(k.loft([[(s * x, s * y, z) for x, y in contour] for s, z in ((1, 0), (0.96, 0.02), (0.72, 0.045), (0.1, 0.05))], "lib_soil", caps=(False, True), soft=True), 0.014, 0.08)
    for i in range(18):
        x, y = -0.67 + 1.34 * (i + 0.5) / 18 + rng.uniform(-0.025, 0.025), (0.08, -0.07, 0.01)[i % 3] + rng.uniform(-0.02, 0.02)
        haut = rng.uniform(2.0, 2.36)
        axe = canne(k, x, y, haut, rng.uniform(0.011, 0.0155), Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.04, 0.04), 0)))
        for _ in range(3):
            p, _ = le_long(axe, rng.uniform(0.4, 0.85))
            a = rng.uniform(0, math.tau)
            d = Vector((math.cos(a), 0.7 * math.sin(a), 0.9))
            rameaux.append([p, p + d * rng.uniform(0.12, 0.2)])
        for j in range(160):                                  # feuilles pointues qui pendent autour de la canne, plus loin d'elle à mi-hauteur
            t, a = 0.3 + 0.7 * ((j + rng.random()) / 160) ** 0.8, rng.uniform(0, math.tau)
            p, _ = le_long(axe, t)
            large = 0.05 + 0.17 * math.sin(math.pi * min(1, (t - 0.24) / 0.8)) ** 0.7
            loin = large * math.sqrt(rng.random())
            d = Vector((math.cos(a), math.sin(a), 0))
            p = Vector((max(-0.7, min(0.7, p.x + d.x * loin)), p.y + 0.7 * d.y * loin, p.z + rng.uniform(-0.04, 0.04)))
            n0 = Vector((0.4 * d.x, d.y + 0.5 * math.copysign(1, d.y), 0.45)).normalized()
            clair = 0.5 + 0.5 * loin / large
            h.ecaille(p, n0, 0.14, 0.026, tuple(clair * c for c in vert(n0)), DELTA, ouvre=(-10, 45), pend=0.85, vent=0.7, roule=30, eclat=0.3)
    h.poser("lib_leaves", 0.002)
    k.strands(rameaux, 0.0018, "lib_foliage", 3, color="#a3ad63")
