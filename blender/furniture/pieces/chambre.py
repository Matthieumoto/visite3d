"""Chambre : chevets, commodes, coiffeuse, miroirs sur pied, bancs, poufs, armoires et dressing garni.

Les premiers outils (livres, tirages, caisses, moulures) servent aussi aux lits, au bureau et à la chambre d'enfant.
"""
import math

import bmesh

from kit import LIB, linear, oval, piece, rounded_rect

STYLES = ["scandinave", "industriel", "classique"]
BOIS = [("chene", "Chêne", "#c8a06f"), ("noyer", "Noyer", "#74492d"), ("noir", "Noir", "#322f2d"), ("blanc", "Blanc", "#efece5")]
LAQUES = [("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a2ad94"), ("sable", "Sable", "#d8ccb8"), ("bleu", "Bleu nuit", "#46566a")]
CADRES = [("noir", "Noir", "#26272a"), ("dore", "Doré", "#b8945a"), ("blanc", "Blanc", "#efece5"), ("sauge", "Vert sauge", "#93a089")]
BOUCLES = [("ecru", "Écru", "#ece5d8"), ("camel", "Camel", "#b98a5e"), ("sauge", "Vert sauge", "#a2ab93"), ("gris", "Gris chiné", "#a8a59f")]
RELIURES = ("#8d9a86", "#e6dcc6", "#b56a4c", "#59697a", "#d9b67a", "#3f4a45", "#c9a79a", "#efe9dc", "#7b4a3a", "#9fb0bb")


# --------------------------------------------------------------------------- couleurs et contours

def ton(mat, cible):
    """Couleur de sommet qui donne la teinte `cible` sur une matière commune (elle multiplie celle de la matière)."""
    def srgb(c):
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    base = linear(LIB["materials"][mat.partition("_")[2]]["color"])
    return "#" + "".join(f"{round(255 * srgb(min(1.0, b / max(1e-4, a)))):02x}" for a, b in zip(base, linear(cible)))


def panneau(w, h, coins=(0, 0, 0, 0), n=5, encoche=0.0):
    """Contour (x, z) d'un panneau debout sur z = 0. coins = rayons bas droit, haut droit, haut gauche, bas gauche ;
    encoche = rayon d'une prise de main creusée en haut."""
    pts = []
    for i, ((x, z, sx, sz), r) in enumerate(zip(((w / 2, 0, -1, 1), (w / 2, h, -1, -1), (-w / 2, h, 1, -1), (-w / 2, 0, 1, 1)), coins)):
        if r < 1e-4:
            pts.append((x, z))
        else:
            pts += [(x + sx * r + r * math.cos(a), z + sz * r + r * math.sin(a)) for a in (math.radians(90 * (i - 1) + 90 * j / n) for j in range(n + 1))]
        if i == 1 and encoche:
            pts += [(encoche * math.cos(math.pi * j / 10), h - 0.72 * encoche * math.sin(math.pi * j / 10)) for j in range(11)]
    return pts


# --------------------------------------------------------------------------- petits objets

def livre(k, at, ep, p, h, color, rot=(0, 0, 0), titre="#efe6d2"):
    """Livre relié debout, dos vers -Y : deux plats, dos, tranche crème en retrait, étiquette de titre. at = milieu du bas du dos."""
    debut = len(k.parts)
    e = 0.0022
    for s in (-1, 1):
        k.box((e, p, h), (s * (ep - e) / 2, p / 2, 0), "lib_paper", r=0, color=color)
    k.box((ep - 0.0003, e, h - 0.0003), (0, e / 2 - 0.0008, 0.00015), "lib_paper", r=0, color=color)
    k.box((ep - 2 * e, p - 0.007, h - 0.007), (0, p / 2 - 0.001, 0.0035), "lib_paper", r=0, color="#f5efe1")
    if titre:
        k.box((ep * 0.62, 0.0008, h * 0.17), (0, -0.0009, h * 0.66), "lib_paper", r=0, color=titre)
    k.group(debut, at, rot)


def rangee_livres(k, x, y, z, n=6, h=0.21, p=0.15, sens=1, decalage=0, penche=True):
    """Livres debout côte à côte à partir de x (sens = 1 vers la droite) ; le dernier s'appuie sur les autres. Rend l'abscisse de fin."""
    for i in range(n):
        ep = 0.016 + 0.0055 * ((i * 2 + decalage) % 4)
        hi, pi = h * (1 - 0.055 * ((i * 3 + decalage) % 4)), p * (1 - 0.04 * ((i + decalage) % 3))
        couleur = RELIURES[(i * 3 + decalage) % len(RELIURES)]
        if penche and i == n - 1:
            a = 10
            livre(k, (x + sens * (ep / 2 + math.sin(math.radians(a)) * hi + 0.0012), y, z + 0.0004), ep, pi, hi, couleur, (0, -a * sens, 0))
            return x + sens * (ep + math.sin(math.radians(a)) * hi + 0.004)
        livre(k, (x + sens * ep / 2, y + 0.004 * ((i + decalage) % 2), z), ep, pi, hi, couleur)
        x += sens * (ep + 0.0008)
    return x


def pile_livres(k, x, y, z, n=3, w=0.21, d=0.15, cap=0.0, decalage=0):
    """Livres posés à plat, dos vers l'avant, un peu de travers. (x, y) = centre de la pile. Rend la hauteur du dessus."""
    for i in range(n):
        ep = 0.018 + 0.006 * ((i + decalage) % 3)
        wi, di = w * (1 - 0.07 * i), d * (1 - 0.05 * i)
        debut = len(k.parts)
        livre(k, (0, 0, 0), ep, di, wi, RELIURES[(i * 3 + decalage) % len(RELIURES)], titre="#efe6d2" if i % 2 else None)
        k.group(debut, (0, 0, 0), (0, 90, 0))                # couché sur le côté : la hauteur passe le long de X
        k.group(debut, (-wi / 2, -di / 2, ep / 2))
        k.group(debut, (x, y, z), (0, 0, cap + 5 * (-1) ** (i + decalage)))
        z += ep + 0.0003
    return z


def linge_plie(k, x, y, z, w=0.26, d=0.3, couleurs=("#efe6d6",), ep=0.03, mat="lib_weave", cap=0.0):
    """Pile de linge plié, plis ronds vers l'avant, pièces jamais tout à fait alignées. Rend la hauteur du dessus."""
    for i, c in enumerate(couleurs):
        e = ep * k.rng.uniform(0.88, 1.12)
        o = k.box((w * k.rng.uniform(0.95, 1), d * k.rng.uniform(0.95, 1), e), (x + k.rng.uniform(-0.005, 0.005), y + k.rng.uniform(-0.005, 0.005), z), mat, r=e * 0.46, seg=2, rot=(0, 0, cap + k.rng.uniform(-1.6, 1.6)), color=c)
        k.rumple(o, e * 0.12, 0.09)
        z += e - 0.0008
    return z


# --------------------------------------------------------------------------- tirages

def tirette(k, at, color=None, l=0.046, w=0.019):
    """Languette de cuir pliée et vissée sur une façade ; at = point d'attache."""
    s = l / 0.046
    profil = [(-0.0005, 0.006), (-0.0045, 0.0045), (-0.0095, -0.003), (-0.0135, -0.015), (-0.0148, -0.03), (-0.0128, -0.0405), (-0.009, -0.044), (-0.0062, -0.038), (-0.0058, -0.022), (-0.0045, -0.008), (-0.002, -0.001)]
    k.sheet([[(sx * w / 2, y, z * s) for sx in (-1, 1)] for y, z in profil], "lib_leather", at, thick=0.0016, flip=True, color=color)
    k.cyl(0.0036, 0.0032, 0.0022, (at[0], at[1] - 0.0098, at[2] - 0.0045), "lib_brass", seg=10, rot=(68, 0, 0), bevel=0.0006)


def coquille(k, at, mat="lib_brass", w=0.088, h=0.034, p=0.022):
    """Poignée coquille : demi-coque creuse, ouverte vers le bas ; at = milieu du bas, sur la façade."""
    rangs = []
    for j in range(4):
        f = math.radians(29 * j)
        rangs.append([(w / 2 * math.sin(t) * math.cos(f) ** 0.6, -p * math.cos(t) * math.cos(f) ** 0.8, h * math.sin(f)) for t in (math.radians(-90 + 22.5 * i) for i in range(9))])
    return k.sheet(rangs, mat, at, thick=0.0014, soft=True)


# --------------------------------------------------------------------------- caisses et moulures

def caisse(k, w, d, h, at, mat, ep=0.018, r=0.0025, dos="lib_pine", dessus=True, bas=True):
    """Caisse ouverte vers l'avant : dessus posé sur les côtés, fond entre eux, dos en retrait. at = centre de la base."""
    x, y, z = at
    hc = h - ep if dessus else h
    if dessus:
        k.box((w, d, ep), (x, y, z + hc), mat, r=r)
    for s in (-1, 1):
        k.box((ep, d, hc - 0.0002), (x + s * (w - ep) / 2, y, z), mat, r=r, grain=2)
    if bas:
        k.box((w - 2 * ep, d - 0.004, ep), (x, y + 0.002, z + 0.001), mat, r=r)
    k.box((w - 2 * ep, 0.004, hc - ep), (x, y + d / 2 - 0.012, z + ep), dos, r=0, grain=2)


def moulure(k, w, d, z, profil, mat, x=0.0, y=0.0):
    """Corniche, socle ou plateau mouluré : le rectangle w × d s'élargit à chaque étage (débord, hauteur) à gauche, à droite et devant ; dos plat."""
    tours = []
    for debord, dz in profil:
        a, y0, y1 = w / 2 + debord, y - d / 2 - debord, y + d / 2
        tours.append([(x - a, y0, z + dz), (x + a, y0, z + dz), (x + a, y1, z + dz), (x - a, y1, z + dz)])
    return k.loft(tours, mat, grain=0)


def bandeau(k, w, h, at, mat, t=0.018, rot=(90, 0, 0)):
    """Bandeau de socle chantourné : deux pieds en console et un arc très tendu entre eux ; at = milieu du bas, face arrière."""
    a, b = w / 2, h / 0.085
    arc = [(0.045, 0), (0.05, 0.016 * b), (0.062, 0.031 * b), (0.084, 0.041 * b), (0.115, 0.046 * b)]
    pts = [(-a, 0), *[(-a + x, z) for x, z in arc], *[(a - x, z) for x, z in arc[::-1]], (a, 0), (a, h), (-a, h)]
    return k.prism(pts, t, at, mat, r=0.0015, rot=rot)


def facade(k, w, h, at, mat, t=0.019, rot=(0, 0, 0), nx=3, nz=3, r=0.0018, debout=False, creux=None, color=None, nc=5):
    """Porte ou tiroir lisse aux arêtes cassées ; face quadrillée pour que les ombres de coin restent régulières sur un grand panneau.
    at = milieu du bas de la face avant ; debout = fil du bois vertical ; creux = (largeur, profondeur) d'une prise de main en haut."""
    xs = [-w / 2, -w / 2 + r, *(w * (i / nx - 0.5) for i in range(1, nx)), w / 2 - r, w / 2]
    if creux:
        xs = sorted([x for x in xs if abs(x) > creux[0] / 2 + 0.012] + [creux[0] / 2 * i / nc for i in range(-nc, nc + 1)])
    zs = [0, r, *(h * i / nz for i in range(1, nz)), h - r, h]

    def point(x, z):
        bas = creux[1] * math.cos(math.pi * x / creux[0]) ** 0.7 if creux and abs(x) < creux[0] / 2 - 1e-6 else 0
        return (x, r if x in (xs[0], xs[-1]) or z in (0, h) else 0.0, z * (h - bas) / h)
    points = [[point(x, z) for z in zs] for x in xs] if debout else [[point(x, z) for x in xs] for z in zs]
    o = k.sheet(points, mat, at, thick=t - r, flip=debout, rot=rot, color=color)
    du, dv = k.rng.random() * 3, k.rng.random() * 3          # deux façades voisines n'ont pas le même veinage
    for d in o.data.uv_layers[0].data:
        d.uv = (d.uv[0] + du, d.uv[1] + dv)
    return o


def cannelee(k, w, h, at, mat, pas=0.026, saillie=0.008, t=0.016):
    """Façade à joncs verticaux, demi-ronds côte à côte ; at = milieu du bas de la face avant."""
    n = round(w / pas)
    p = w / n
    ligne = [(-w / 2 + p * (i + 0.5 - 0.5 * math.cos(a)), saillie * (1 - math.sin(a))) for i in range(n) for a in (0, math.pi / 3, 2 * math.pi / 3)] + [(w / 2, saillie)]
    k.sheet([[(x, y, 0), (x, y, h)] for x, y in ligne], mat, at, flip=True)
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, h)) for x, y in [*ligne, (w / 2, saillie + 0.002), (-w / 2, saillie + 0.002)]])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    k.add(bm, mat, at, grain=0)
    k.box((w, t, h), (at[0], at[1] + saillie + 0.001 + t / 2, at[2]), mat, r=0, grain=2)


# --------------------------------------------------------------------------- chevets

@piece("chevet_tiroir", "Chevet à tiroir", "storage", "nightstand", variants=BOIS, styles=["scandinave"], tags=["chambre", "chevet", "table de nuit", "tiroir", "bois", "niche"])
def chevet_tiroir(k):
    m, w, d, z, h, e = "tint_oak", 0.45, 0.38, 0.19, 0.345, 0.018
    caisse(k, w, d, h, (0, 0, z), m)
    ht = 0.132                                               # ouverture du tiroir, sous le plateau
    zt = z + h - e - ht
    k.box((w - 2 * e, d - 0.016, 0.016), (0, 0.004, zt - 0.016), m, r=0.002)
    k.front(w - 2 * e - 0.005, ht - 0.005, (0, -d / 2 + 0.001, zt + 0.0025), m, t=0.018)
    tirette(k, (0, -d / 2 + 0.001, zt + 0.082))
    k.legs(w, d, z + 0.003, m, 0.0165, 0.0105, splay=10, inset=0.045)
    pile_livres(k, -0.075, -0.03, z + e + 0.001, 3, 0.2, 0.145, cap=4)
    k.lathe([(0, 0), (0.03, 0), (0.038, 0.012), (0.04, 0.034), (0.0375, 0.034), (0.034, 0.012), (0, 0.006)], (0.115, -0.03, z + e + 0.001), "lib_stoneware", 24)
    k.surface(z + h)


@piece("chevet_rond", "Chevet rond à deux plateaux", "storage", "nightstand", variants=BOIS, styles=["industriel", "scandinave"],
       tags=["chambre", "chevet", "table de nuit", "rond", "métal", "guéridon"])
def chevet_rond(k):
    m, noir, r = "tint_oak", "lib_metal_black", 0.21
    cercle = [(r * math.cos(math.tau * i / 44), r * math.sin(math.tau * i / 44)) for i in range(44)]
    dedans = [(x * (1 - 0.003 / r), y * (1 - 0.003 / r)) for x, y in cercle]
    for z in (0.15, 0.505):                                  # plateaux de bois cerclés de fer plat
        k.disc(2 * r - 0.007, 2 * r - 0.007, 0.016, (0, 0, z), m, r=0.0015, n=44)
        k.loft([[(x, y, zz) for x, y in c] for c, zz in ((cercle, z - 0.004), (cercle, z + 0.026), (dedans, z + 0.026), (dedans, z - 0.004), (cercle, z - 0.004))], noir, caps=(False, False))
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube([(c * q, s * q, z) for q, z in ((r + 0.045, 0.004), (r + 0.024, 0.06), (r + 0.0065, 0.13), (r + 0.0055, 0.2), (r + 0.0055, 0.4), (r + 0.0055, 0.531))], 0.0056, noir, seg=10, smooth=0.03)
        k.cyl(0.0095, 0.0085, 0.006, (c * (r + 0.045), s * (r + 0.045), 0), "lib_rubber", seg=12)
    pile_livres(k, -0.03, 0.01, 0.1668, 2, 0.2, 0.15, cap=16, decalage=4)
    k.surface(0.521)


@piece("chevet_suspendu", "Chevet suspendu", "storage", "nightstand", mount="wall", mount_height=0.42, variants=BOIS, styles=["scandinave", "industriel"],
       tags=["chambre", "chevet", "table de nuit", "mural", "suspendu", "tiroir"])
def chevet_suspendu(k):
    m, w, d, h, e = "tint_oak", 0.44, 0.3, 0.2, 0.018
    dehors = [(x, z + h / 2) for x, z in rounded_rect(w, h, 0.045, 6)]
    dedans = [(x, z + h / 2) for x, z in rounded_rect(w - 2 * e, h - 2 * e, 0.027, 6)]
    k.holes(dehors, [dedans], d, (0, d / 2, 0), m, r=0.003, rot=(90, 0, 0))
    k.box((w - 1.3 * e, 0.005, h - 1.3 * e), (0, d / 2 - 0.02, 0.65 * e), "lib_pine", r=0)
    zt = e + 0.0935                                          # tiroir en bas, tablette, fente ouverte au-dessus
    k.box((w - 2 * e, d - 0.03, 0.012), (0, 0.005, zt), m, r=0.0015)
    k.prism(panneau(w - 2 * e - 0.005, 0.0885, (0.0245, 0, 0, 0.0245), encoche=0.03), 0.018, (0, -d / 2 + 0.0205, e + 0.0025), m, r=0.0015, rot=(90, 0, 0))
    k.box((0.1, 0.004, 0.07), (0, -d / 2 + 0.05, e + 0.004), m, r=0, color="#b9ae9e")
    pile_livres(k, -0.075, -0.02, zt + 0.0125, 2, 0.18, 0.13, cap=-6, decalage=3)
    k.surface(h)


@piece("chevet_cannage", "Chevet arrondi en cannage", "storage", "nightstand", variants=BOIS, styles=["scandinave", "classique"],
       tags=["chambre", "chevet", "table de nuit", "cannage", "rotin", "arrondi", "portes"])
def chevet_cannage(k):
    m, w, d, zb, h, p = "tint_oak", 0.46, 0.35, 0.13, 0.52, 2.3
    a, b, dy = w / 2 - 0.013, d / 2 - 0.013, 0.0065          # demi-axes du corps, un peu en retrait des plateaux

    def face(u, e=0.0):
        """Point de la façade cintrée : u de -1 (bord gauche) à 1, e = décalage vers l'avant."""
        x = a * math.sin(u * math.pi / 2)
        return x * (1 + e / a), -b * (1 - abs(x / a) ** p) ** (1 / p) + dy - e

    plan, corps = oval(w, d, 60, 14, pf=p), oval(2 * a, 2 * b, 60, 14, pf=p)
    k.prism(plan, 0.022, (0, 0, h - 0.022), m, r=0.007)
    k.prism(plan, 0.018, (0, 0, zb), m, r=0.006)
    z0, z1 = zb + 0.018, h - 0.022
    k.loft([[(x, y + dy, z) for x, y in corps] for z in (z0, z1)], m, caps=(False, False), grain=2)
    e, zc0, zc1 = 0.0065, z0 + 0.038, z1 - 0.038
    for s in (-1, 1):
        us = [s * u for u in (0.006, 0.075, 0.2, 0.34, 0.48, 0.6, 0.69, 0.76)][::s]
        n = len(us)

        def nappe(i0, i1, za, zh, mat, saillie, ep):
            pts = [face(u, saillie) for u in us[i0:i1]]
            k.sheet([[(x, y, z) for x, y in pts] for z in (za, zh)], mat, thick=ep)
        nappe(0, 2, z0 + 0.0025, z1 - 0.0025, m, e, e)        # montants, puis traverses, puis cannage en retrait
        nappe(n - 2, n, z0 + 0.0025, z1 - 0.0025, m, e, e)
        nappe(1, n - 1, z0 + 0.0025, zc0, m, e - 0.0003, e)
        nappe(1, n - 1, zc1, z1 - 0.0025, m, e - 0.0003, e)
        nappe(1, n - 1, zc0 - 0.004, zc1 + 0.004, "lib_cane", 0.0015, 0)
        x, y = face(s * 0.045, e)
        k.knob((x, y, (z0 + z1) / 2 + 0.03), r=0.0095)
        k.tube([(s * 0.165, 0.12, 0), (s * 0.15, 0.108, zb + 0.004)], [0.01, 0.0165], m, seg=14)
        k.tube([(s * 0.14, -0.105, 0), (s * 0.128, -0.088, zb + 0.004)], [0.01, 0.0165], m, seg=14)
    k.surface(h)


@piece("chevet_laque_2_tiroirs", "Chevet laqué à deux tiroirs", "storage", "nightstand", variants=LAQUES, styles=["classique"],
       tags=["chambre", "chevet", "table de nuit", "laqué", "tiroirs", "mouluré"])
def chevet_laque_2_tiroirs(k):
    m, w, d, zb, h = "tint_lacquer", 0.44, 0.37, 0.085, 0.6
    k.box((w, d, h - zb - 0.024), (0, 0, zb), m, r=0.003)
    moulure(k, w, d, h - 0.03, [(0.001, 0), (0.004, 0.002), (0.0065, 0.0075), (0.013, 0.0105), (0.0195, 0.0115), (0.022, 0.0145), (0.022, 0.0265), (0.019, 0.03)], m)
    moulure(k, w, d, zb - 0.004, [(0.012, 0), (0.012, 0.012), (0.0085, 0.0175), (0.002, 0.021), (0.0005, 0.025)], m)
    bandeau(k, w + 0.018, zb - 0.002, (0, -d / 2 + 0.009, 0), m)
    for s in (-1, 1):
        bandeau(k, d + 0.006, zb - 0.002, (s * (w / 2) - (0.0095 if s > 0 else 0.0085), 0.0025, 0), m, rot=(90, 0, 90))
    ht = (h - 0.03 - zb - 0.021 - 0.024) / 2
    for i in range(2):
        z = zb + 0.029 + i * (ht + 0.008)
        k.front(w - 0.034, ht, (0, -d / 2 - 0.0125, z), m, t=0.0135, frame=0.026, depth=0.005)
        k.knob((0, -d / 2 - 0.008, z + ht / 2), r=0.0135)
    k.surface(h)


# --------------------------------------------------------------------------- commodes

@piece("commode_3_tiroirs", "Commode à trois tiroirs", "storage", "dresser", variants=BOIS, styles=["scandinave"], tags=["chambre", "commode", "tiroirs", "bois", "rangement linge"])
def commode_3_tiroirs(k):
    m, w, d, z, h, e, jeu = "tint_oak", 0.8, 0.42, 0.17, 0.63, 0.02, 0.003
    caisse(k, w, d, h, (0, 0, z), m, ep=e, r=0.005)
    ht = (h - 2 * e - 4 * jeu) / 3
    for i in range(3):
        zi = z + e + jeu + i * (ht + jeu)
        k.prism(panneau(w - 2 * e - 2 * jeu, ht, encoche=0.042), 0.019, (0, -d / 2 + 0.021, zi), m, r=0.0018, rot=(90, 0, 0))
        k.box((0.16, 0.004, ht - 0.03), (0, -d / 2 + 0.062, zi + 0.012), m, r=0, color="#a89c8b")
    k.legs(w, d, z + 0.004, m, 0.021, 0.0125, splay=11, inset=0.075)
    for y in (-0.13, 0.13):
        k.box((w - 0.13, 0.03, 0.022), (0, y, z - 0.0215), m, r=0.003)
    k.surface(z + h)


@piece("commode_haute_5_tiroirs", "Commode haute à cinq tiroirs", "storage", "dresser", variants=LAQUES, styles=["classique", "scandinave"],
       tags=["chambre", "commode", "chiffonnier", "tiroirs", "laqué", "rangement linge"])
def commode_haute_5_tiroirs(k):
    m, w, d, h, zb = "tint_lacquer", 0.55, 0.42, 1.18, 0.09
    k.box((w, d, h - zb - 0.026), (0, 0, zb), m, r=0.003)
    moulure(k, w, d, h - 0.032, [(0.001, 0), (0.0045, 0.0025), (0.0065, 0.0085), (0.014, 0.0115), (0.019, 0.013), (0.021, 0.0165), (0.021, 0.0275), (0.0175, 0.032)], m)
    moulure(k, w, d, 0, [(0.013, 0), (0.013, 0.071), (0.0095, 0.078), (0.004, 0.083), (0.001, 0.092)], m)
    z, dispo = zb + 0.012, h - 0.032 - zb - 0.02 - 4 * 0.004
    for part in (0.232, 0.216, 0.2, 0.183, 0.169):            # tiroirs de plus en plus bas vers le haut
        ht = dispo * part
        k.front(w - 0.026, ht, (0, -d / 2 - 0.0155, z), m, t=0.017, r=0.0035)
        coquille(k, (0, -d / 2 - 0.0152, z + ht / 2 - 0.012))
        z += ht + 0.004
    k.surface(h)


@piece("commode_6_tiroirs", "Commode cannelée à six tiroirs", "storage", "dresser", variants=BOIS, styles=["classique", "scandinave"],
       tags=["chambre", "commode", "tiroirs", "cannelé", "laiton", "rangement linge"])
def commode_6_tiroirs(k):
    m, w, d, z, h, e = "tint_oak", 1.4, 0.45, 0.15, 0.64, 0.022
    k.plate(w, d, e, (0, 0, z + h - e), m, corner=0.012, r=0.004, n=3)
    for s in (-1, 1):
        k.box((e, d, h - e - 0.0002), (s * (w - e) / 2, 0, z), m, r=0.004, grain=2)
    k.box((w - 2 * e, d - 0.004, e), (0, 0.002, z + 0.0005), m, r=0.002)
    k.box((w - 2 * e, d - 0.07, h - 2 * e), (0, 0.029, z + e), m, r=0, color="#6d655b")
    k.box((w - 2 * e, 0.004, h - 2 * e), (0, d / 2 - 0.0035, z + e), m, r=0)
    lw, ht, creux = (w - 2 * e - 0.018) / 2, (h - 2 * e - 0.012 - 2 * 0.016) / 3, 0.016
    k.box((0.012, 0.02, h - 2 * e), (0, -d / 2 + 0.013, z + e), m, r=0.001, grain=2)
    for i in range(3):                                       # le vide entre deux façades sert de prise
        for s in (-1, 1):
            cannelee(k, lw, ht, (s * (lw / 2 + 0.0075), -d / 2 + 0.002, z + e + 0.004 + i * (ht + creux)), m, pas=0.0305)
    for s in (-1, 1):                                        # piètement traîneau en laiton
        x = s * (w / 2 - 0.13)
        k.tube([(x, -d / 2 + 0.05, z), (x, -d / 2 + 0.05, 0.03), (x, -d / 2 + 0.053, 0.016), (x, -d / 2 + 0.066, 0.0095), (x, d / 2 - 0.066, 0.0095), (x, d / 2 - 0.053, 0.016), (x, d / 2 - 0.05, 0.03), (x, d / 2 - 0.05, z)], 0.0095, "lib_brass", seg=12)
    k.surface(z + h)


@piece("coiffeuse_miroir", "Coiffeuse à miroir ovale", "storage", "dresser", variants=[("blanc", "Blanc", "#f2f1ec"), ("rose", "Rose poudré", "#d9b5a8"), ("sauge", "Vert sauge", "#a2ad94"), ("nuit", "Bleu nuit", "#46566a")],
       styles=["classique", "scandinave"], tags=["chambre", "coiffeuse", "miroir", "maquillage", "tiroirs"])
def coiffeuse_miroir(k):
    m, laiton, w, d, h = "tint_lacquer", "lib_brass", 0.96, 0.42, 0.76
    k.plate(w, d, 0.02, (0, 0, h - 0.02), m, corner=0.03, r=0.006)
    k.box((w - 0.07, d - 0.05, 0.12), (0, 0.006, h - 0.1398), m, r=0.003)
    lt = (w - 0.07 - 0.036) / 2
    for s in (-1, 1):
        k.front(lt, 0.098, (s * (lt / 2 + 0.004), -d / 2 + 0.0195, h - 0.129), m, t=0.013, frame=0.018, depth=0.004)
        k.knob((s * (lt / 2 + 0.004), -d / 2 + 0.023, h - 0.08), r=0.011)
        for sy in (-1, 1):                                   # pieds fuselés à sabot de laiton
            x, y = s * (w / 2 - 0.066), 0.006 + sy * (d / 2 - 0.054)
            k.tube([(x + s * 0.022, y + sy * 0.012, 0.055), (x, y, h - 0.138)], [0.0112, 0.019], m, seg=16)
            k.tube([(x + s * 0.0243, y + sy * 0.0133, 0), (x + s * 0.0219, y + sy * 0.012, 0.0555)], [0.0092, 0.0118], laiton, seg=16)
    cy, cz, a, b = d / 2 - 0.045, h + 0.35, 0.215, 0.29       # miroir ovale entre deux tiges
    tour = [(a * math.cos(math.tau * i / 48), cy - 0.006, cz + b * math.sin(math.tau * i / 48)) for i in range(48)]
    k.tube(tour, 0.0085, laiton, closed=True, seg=10)
    k.prism([(x, z - cz) for x, _, z in tour], 0.004, (0, cy - 0.002, cz), "lib_mirror", r=0, rot=(90, 0, 0))["sans_reflet"] = True
    k.prism([(x * 0.985, (z - cz) * 0.985) for x, _, z in tour], 0.004, (0, cy + 0.005, cz), m, r=0, rot=(90, 0, 0))
    for s in (-1, 1):
        k.tube([(s * 0.245, cy, h - 0.002), (s * 0.245, cy, cz - 0.05), (s * 0.244, cy, cz + 0.022)], 0.0065, laiton, seg=10)
        k.cyl(0.0175, 0.0155, 0.008, (s * 0.245, cy, h), laiton, seg=20)
        k.sphere(0.0105, (s * 0.244, cy, cz + 0.02), laiton, sub=2)
        k.tube([(s * 0.246, cy, cz), (s * 0.208, cy - 0.004, cz)], 0.0048, laiton, seg=8)
    x = -0.33                                                # plateau de flacons, à gauche ; le reste est libre
    k.disc(0.2, 0.13, 0.006, (x, 0.05, h), laiton, r=0.002, n=32)
    k.lathe([(0, 0), (0.021, 0), (0.0225, 0.003), (0.0225, 0.05), (0.018, 0.058), (0.0075, 0.061), (0.0075, 0.067), (0, 0.067)], (x - 0.05, 0.055, h + 0.0062), "lib_glass_amber", 18)
    k.cyl(0.0095, 0.0095, 0.021, (x - 0.05, 0.055, h + 0.0725), laiton, seg=14)
    k.box((0.04, 0.024, 0.052), (x + 0.008, 0.066, h + 0.0062), "lib_accent", r=0.005, color="#e2b9a9")
    k.cyl(0.0085, 0.0085, 0.017, (x + 0.008, 0.066, h + 0.0575), laiton, seg=14)
    k.cyl(0.024, 0.024, 0.026, (x + 0.055, 0.04, h + 0.0062), "lib_accent", seg=22, bevel=0.004, color="#f1e7dc")
    k.cyl(0.0246, 0.0246, 0.013, (x + 0.055, 0.04, h + 0.0322), laiton, seg=22)
    k.surface(h)


# --------------------------------------------------------------------------- miroirs sur pied

@piece("miroir_pied", "Miroir psyché sur pied", "decor", "mirror", variants=BOIS, styles=["scandinave", "classique"], tags=["chambre", "miroir", "psyché", "inclinable", "sur pied"])
def miroir_pied(k):
    m, w, h, e, zp = "tint_oak", 0.46, 1.46, 0.034, 0.95
    dehors, dedans = panneau(w, h, (0.05, 0.23, 0.23, 0.05), 9), [(x, z + e) for x, z in panneau(w - 2 * e, h - 2 * e, (0.022, 0.196, 0.196, 0.022), 9)]
    debut = len(k.parts)
    k.holes(dehors, [dedans], 0.024, (0, 0.012, 0), m, r=0.004, seg=2, rot=(90, 0, 0))
    k.prism(dedans, 0.003, (0, 0.0015, 0), "lib_mirror", r=0, rot=(90, 0, 0))["sans_reflet"] = True
    k.prism([(x * 1.03, (z - h / 2) * 1.01 + h / 2) for x, z in dedans], 0.004, (0, 0.0095, 0), "lib_pine", r=0, rot=(90, 0, 0))
    k.group(debut, (0, 0, -zp + 0.19))
    k.group(debut, (0, 0, zp), (-7, 0, 0))
    for s in (-1, 1):
        x = s * (w / 2 + 0.026)
        k.sweep([(x, 0, 0.045), (x, 0, 0.5), (x, 0, zp + 0.07)], (0.026, 0.036), m, up=(0, 1, 0), corner=0.009, scale=[(1, 1), (1, 1), (0.8, 0.72)], tip=0.006)
        k.sweep([(x, -0.225, 0.012), (x, -0.15, 0.022), (x, 0, 0.052), (x, 0.15, 0.022), (x, 0.225, 0.012)], (0.028, 0.026), m, smooth=0.04, corner=0.008, tip=0.007)
        k.cyl(0.0125, 0.011, 0.012, (s * (w / 2 + 0.0375), 0, zp), "lib_brass", seg=20, rot=(0, 90 * s, 0))
        k.cyl(0.0055, 0.0055, 0.02, (s * (w / 2 - 0.004), 0, zp), "lib_brass", seg=12, rot=(0, 90 * s, 0))
    k.box((w + 0.03, 0.022, 0.034), (0, 0, 0.082), m, r=0.004)


@piece("miroir_arche", "Grand miroir arche à poser", "decor", "mirror", variants=CADRES, styles=STYLES, tags=["chambre", "entrée", "miroir", "arche", "grand miroir", "métal"])
def miroir_arche(k):
    m, w, h = "tint_lacquer", 0.8, 1.8
    tour = panneau(w, h, (0.012, w / 2 - 0.0002, w / 2 - 0.0002, 0.012), 16)
    dedans = [(x * (w - 0.022) / w, z * (h - 0.022) / h + 0.011) for x, z in tour]
    debut = len(k.parts)
    k.holes(tour, [dedans], 0.028, (0, 0.014, 0), m, r=0.0025, seg=2, rot=(90, 0, 0))
    k.prism([(x * 1.008, (z - h / 2) * 1.004 + h / 2) for x, z in dedans], 0.004, (0, 0.0, 0), "lib_mirror", r=0, rot=(90, 0, 0))["sans_reflet"] = True
    k.prism([(x * 1.008, (z - h / 2) * 1.004 + h / 2) for x, z in dedans], 0.005, (0, 0.009, 0), "lib_pine", r=0, rot=(90, 0, 0), color="#6b6257")
    k.group(debut, (0, 0, 0), (-4.5, 0, 0))
    for s in (-1, 1):
        k.box((0.05, 0.03, 0.004), (s * 0.28, 0, -0.0025), "lib_rubber", r=0.001, seg=1)


# --------------------------------------------------------------------------- assises

def galet(k, w, d, h, at, mat, r=0.05, coin=None, n=10, dessus=0.02):
    """Assise d'un seul tenant aux bouts ronds : flancs bombés, dessus à peine creusé vers la couture."""
    c = coin or d / 2 - 0.001
    etages = [(0.03, 0.0), (0.009, 0.008), (0.001, 0.03), (0.0, h * 0.5), (0.003, h - r), (0.012, h - 0.5 * r), (0.032, h - 0.16 * r), (0.065, h), (0.115, h + 0.4 * dessus), (d / 2 - 0.02, h + dessus)]
    tours = [[(x, y, z) for x, y in rounded_rect(w - 2 * e, d - 2 * e, max(0.004, c - e), n)] for e, z in etages]
    return k.loft(tours, mat, at, soft=True)


@piece("banc_bout_de_lit", "Banc de bout de lit bouclé", "seating", "bench", variants=BOUCLES, styles=["scandinave", "classique"], tags=["chambre", "banc", "bout de lit", "bouclé", "bouclette", "assise"])
def banc_bout_de_lit(k):
    w, d, bois = 1.25, 0.42, "lib_oak"
    galet(k, w, d, 0.165, (0, 0, 0.275), "tint_boucle", r=0.07)
    k.tube([(x, y, 0.352) for x, y in rounded_rect(w + 0.002, d + 0.002, d / 2, 12)], 0.0042, "tint_boucle", closed=True, seg=6)
    k.plate(w - 0.16, d - 0.14, 0.02, (0, 0, 0.257), bois, corner=0.13, r=0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube([(sx * 0.475, sy * 0.15, 0), (sx * 0.43, sy * 0.115, 0.262)], [0.0135, 0.026], bois, seg=18)


@piece("coffre_bout_de_lit", "Coffre de bout de lit", "seating", "bench", variants=BOIS, styles=["classique", "industriel", "scandinave"],
       tags=["chambre", "coffre", "malle", "bout de lit", "banc", "rangement linge"])
def coffre_bout_de_lit(k):
    m, w, d, z, h = "tint_oak", 1.1, 0.42, 0.055, 0.335
    durs = [k.box((w - 0.05, d - 0.05, h), (0, 0, z), m, r=0.002)]
    for sy in (-1, 1):                                       # façades à cadre : montants, traverses, trois panneaux en retrait
        for x in (-w / 2 + 0.03, -0.176, 0.176, w / 2 - 0.03):
            k.box((0.06, 0.02, h - 0.1204), (x, sy * (d / 2 - 0.0125), z + 0.0602), m, r=0.002, grain=2)
        for zz in (z, z + h - 0.06):
            durs.append(k.box((w, 0.0205, 0.06), (0, sy * (d / 2 - 0.0125), zz), m, r=0.002))
    for sx in (-1, 1):
        for y in (-d / 2 + 0.052, d / 2 - 0.052):
            k.box((0.02, 0.058, h - 0.1204), (sx * (w / 2 - 0.0125), y, z + 0.0602), m, r=0.002, grain=2)
        for zz in (z, z + h - 0.06):
            k.box((0.0205, d - 0.046, 0.0598), (sx * (w / 2 - 0.0125), 0, zz + 0.0001), m, r=0.002)
        k.tube([(sx * (w / 2 - 0.0005), -0.06, z + 0.2), (sx * (w / 2 + 0.014), -0.056, z + 0.19), (sx * (w / 2 + 0.02), -0.035, z + 0.165), (sx * (w / 2 + 0.02), 0.035, z + 0.165), (sx * (w / 2 + 0.014), 0.056, z + 0.19), (sx * (w / 2 - 0.0005), 0.06, z + 0.2)],
               0.0062, "lib_leather", seg=8, smooth=0.012)
        for y in (-0.06, 0.06):
            k.cyl(0.013, 0.011, 0.005, (sx * (w / 2 - 0.0026), y, z + 0.2), "lib_brass", seg=16, rot=(0, 90 * sx, 0))
        for y in (-0.15, 0.15):
            k.cyl(0.022, 0.026, z + 0.001, (sx * (w / 2 - 0.07), y, 0), m, seg=18, bevel=0.004)
    durs.append(k.box((w + 0.024, d + 0.02, 0.022), (0, 0, z + h + 0.002), m, r=0.006, seg=3))
    durs.append(k.boxed(w - 0.02, d - 0.012, 0.055, (0, 0, z + h + 0.0245), "lib_linen", soft=0.22, res=0.09, bow=0.02, piping=0.0036))
    k.drape(0.42, 0.98, (0.27, -0.03, 0.6), "lib_wool", durs, res=0.035, frames=60, thick=0.01, stiffness=5, budget=1200, color="#c98f6d")


@piece("pouf_boucle", "Pouf champignon bouclé", "seating", "stool", variants=BOUCLES, styles=["scandinave", "classique"], tags=["chambre", "salon", "pouf", "bouclé", "bouclette", "rond", "tabouret"])
def pouf_boucle(k):
    r = 0.235
    k.lathe([(0, 0), (0.152, 0), (0.156, 0.004), (0.156, 0.02), (0.152, 0.024), (0, 0.024)], (0, 0, 0), "lib_oak", 40)
    pied = [(0, 0.0245), (0.158, 0.0245), (0.166, 0.034), (0.17, 0.06), (0.168, 0.12), (0.163, 0.19), (0.165, 0.225)]
    tete = [(0.18, 0.226), (0.212, 0.236), (0.229, 0.262), (r, 0.3), (0.2325, 0.342), (0.217, 0.376), (0.186, 0.4), (0.142, 0.4135), (0.08, 0.42), (0, 0.422)]
    k.lathe([*pied, *tete], (0, 0, 0), "tint_boucle", 44)
    k.tube([(math.cos(math.tau * i / 44) * (r + 0.0005), math.sin(math.tau * i / 44) * (r + 0.0005), 0.3) for i in range(44)], 0.0038, "tint_boucle", closed=True, seg=6)


@piece("pouf_tricot", "Pouf en grosse maille", "seating", "stool", variants=[("ecru", "Écru", "#e6ddcb"), ("gris", "Gris chiné", "#a3a29d"), ("terracotta", "Terracotta", "#bd7a5a"), ("canard", "Bleu canard", "#4f7a80")],
       styles=["scandinave"], tags=["chambre", "salon", "pouf", "tricot", "laine", "maille", "rond"])
def pouf_tricot(k):
    cotes, n, rangs = 24, 96, 15
    profil = [(0.06, 0.001), (0.15, 0.002), (0.205, 0.014), (0.238, 0.05), (0.254, 0.1), (0.259, 0.155), (0.254, 0.21), (0.238, 0.262), (0.208, 0.306), (0.165, 0.337), (0.118, 0.354), (0.07, 0.361), (0.03, 0.362)]
    tours = []
    for j in range(rangs * 2):
        t = j / (rangs * 2 - 1) * (len(profil) - 1)
        i0 = min(int(t), len(profil) - 2)
        r0, z0 = [a + (b - a) * (t - i0) for a, b in zip(profil[i0], profil[i0 + 1])]
        tour = []
        for i in range(n):                                   # côtes en torsade : deux brins qui se croisent
            a = math.tau * i / n
            c = math.cos(cotes * a + (0.9 if j % 2 else -0.9))
            q = r0 * (1 + 0.042 * c * min(1, r0 / 0.12)) + (0.0035 if j % 2 else -0.001)
            tour.append((q * math.cos(a), q * math.sin(a), z0 + 0.006 * c * (1 if z0 > 0.2 else 0)))
        tours.append(tour)
    k.loft(tours, "tint_wool", soft=True)
    k.sphere(0.026, (0, 0, 0.352), "tint_wool", scale=(1, 1, 0.5), sub=2)


# --------------------------------------------------------------------------- armoires fermées

def lames(k, w, h, at, mat, n=4, v=0.0035, t=0.018, nz=3, rot=(0, 0, 0)):
    """Panneau de planches verticales jointes par des rainures en V, chacune avec son veinage ; at = milieu du bas de la face avant."""
    p = w / n
    ligne = [(-w / 2, v)] + [(-w / 2 + p * i + dx, y) for i in range(n) for dx, y in ((v, 0), (p - v, 0), (p, v))]
    o = k.sheet([[(x, y, h * j / nz) for j in range(nz + 1)] for x, y in ligne], mat, at, thick=t - v, flip=True, rot=rot)
    decal, uv = [(k.rng.random() * 3, k.rng.random() * 3) for _ in range(n)], o.data.uv_layers[0].data
    for f in o.data.polygons:
        du, dv = decal[max(0, min(n - 1, int((f.center.x + w / 2) / p)))]
        for i in f.loop_indices:
            uv[i].uv = (uv[i].uv[0] + du, uv[i].uv[1] + dv)
    return o


def vantail(k, x, w, z, h, y, mat, garnir, montant=0.032, ep=0.024):
    """Vantail coulissant : cadre de métal dont les montants servent de prise ; garnir(x, w, z, h, y) pose le panneau. y = face avant du cadre."""
    for s in (-1, 1):
        k.box((montant, ep, h), (x + s * (w - montant) / 2, y + ep / 2, z), mat, r=0.0025, seg=1, grain=2)
    for zz, hh in ((z, 0.045), (z + h - 0.024, 0.024)):
        k.box((w - 2 * montant, ep - 0.003, hh), (x, y + ep / 2 + 0.0005, zz), mat, r=0.0015, seg=1)
    garnir(x, w - 2 * montant + 0.002, z + 0.0445, h - 0.068, y + 0.006)


@piece("armoire_coulissante_150", "Armoire coulissante à miroir", "storage", "wardrobe", variants=BOIS, styles=["scandinave", "industriel"],
       tags=["chambre", "entrée", "armoire", "penderie", "portes coulissantes", "miroir", "rangement linge"])
def armoire_coulissante_150(k):
    m, acier, w, d, h, e, zp = "tint_oak", "lib_steel", 1.5, 0.62, 2.1, 0.024, 0.07
    caisse(k, w, d, h - zp, (0, 0, zp), m, ep=e, r=0.003)
    k.box((w - 0.05, d - 0.07, zp + 0.001), (0, 0.02, 0), m, r=0, color="#5d564d")
    li, y = w - 2 * e, -d / 2
    lv, z0 = (li + 0.034) / 2, zp + e + 0.013
    hv = h - e - 0.02 - z0
    k.box((li, 0.068, 0.012), (0, y + 0.042, zp + e), acier, r=0.001, seg=1)
    k.box((li, 0.07, 0.034), (0, y + 0.043, h - e - 0.034), acier, r=0.001, seg=1)

    def planches(x, lw, z, hh, yf):
        lames(k, lw, hh, (x, yf, z), m, n=4)

    def glace(x, lw, z, hh, yf):
        k.box((lw, 0.005, hh), (x, yf + 0.0045, z), "lib_mirror", r=0)["sans_reflet"] = True
    vantail(k, -(li - lv) / 2, lv, z0, hv, y + 0.043, acier, planches)
    vantail(k, (li - lv) / 2, lv, z0, hv, y + 0.013, acier, glace)
    k.surface(h)


@piece("armoire_coulissante_200", "Grande armoire à trois vantaux", "storage", "wardrobe", variants=LAQUES, styles=["industriel", "scandinave"],
       tags=["chambre", "armoire", "penderie", "portes coulissantes", "verrière", "métal", "grand rangement"])
def armoire_coulissante_200(k):
    m, noir, bois, w, d, h, e, zp = "tint_lacquer", "lib_metal_black", "lib_oak", 2.0, 0.64, 2.2, 0.026, 0.06
    caisse(k, w, d, h - zp, (0, 0, zp), bois, ep=e, r=0.003)
    k.box((w - 0.05, d - 0.07, zp + 0.001), (0, 0.02, 0), noir, r=0)
    li, y = w - 2 * e, -d / 2
    lv, z0 = (li + 2 * 0.034) / 3, zp + e + 0.013
    hv = h - e - 0.02 - z0
    k.box((li, 0.068, 0.012), (0, y + 0.042, zp + e), noir, r=0.001, seg=1)
    k.box((li, 0.07, 0.034), (0, y + 0.043, h - e - 0.034), noir, r=0.001, seg=1)

    def carreaux(x, lw, z, hh, yf):                          # panneau laqué et trois petits bois : on dirait une verrière
        facade(k, lw, hh, (x, yf + 0.003, z), m, t=0.008, r=0.0004, nx=3, nz=6)
        for t in (0.37, 0.58, 0.79):
            k.box((lw, 0.011, 0.02), (x, yf + 0.0015, z + hh * t), noir, r=0.0012, seg=1)
    for i in (-1, 0, 1):
        vantail(k, i * (li - lv) / 2, lv, z0, hv, y + (0.043 if i else 0.013), noir, carreaux, montant=0.026)
    k.surface(h)


@piece("armoire_2_portes", "Armoire deux portes et tiroir", "storage", "wardrobe", variants=BOIS, styles=["scandinave"],
       tags=["chambre", "armoire", "penderie", "portes", "tiroir", "planches", "rangement linge"])
def armoire_2_portes(k):
    m, w, d, z, h, e, jeu = "tint_oak", 1.0, 0.55, 0.17, 1.73, 0.022, 0.003
    caisse(k, w, d, h, (0, 0, z), m, ep=e, r=0.006)
    y, ht = -d / 2 + 0.002, 0.235
    facade(k, w - 2 * e - 2 * jeu, ht, (0, y, z + e + jeu), m, creux=(0.15, 0.036), nx=5)
    k.box((0.2, 0.004, ht - 0.03), (0, y + 0.05, z + e + 0.01), m, r=0, color="#8b8073")
    zi = z + e + ht + 2 * jeu
    k.box((w - 2 * e, d - 0.03, 0.02), (0, 0.012, zi), m, r=0.002)
    zd = zi + 0.02 + jeu
    hd, lb, zc, r = z + h - e - jeu - zd, (w - 2 * e - 3 * jeu) / 6, 0.62, 0.043
    for s in (-1, 1):                                        # trois planches par porte ; la prise est une demi-lune taillée au bord
        for i in range(3):
            lune = [(-lb / 2 + r * math.cos(a), zc + r * math.sin(a)) for a in (math.pi * (0.5 - j / 10) for j in range(11))] if i == 0 else []
            planche = [(-lb / 2, 0), (lb / 2, 0), (lb / 2, hd), (-lb / 2, hd), *lune]
            k.prism([(s * a, b) for a, b in planche][::s], 0.02, (s * (jeu / 2 + lb * (i + 0.5)), y + 0.02, zd), m, r=0.0032, rot=(90, 0, 0))
    k.box((0.13, 0.004, 0.13), (0, y + 0.05, zd + zc - 0.065), m, r=0, color="#8b8073")
    k.legs(w, d, z + 0.004, m, 0.0245, 0.0145, splay=9, inset=0.085)
    for yy in (-0.165, 0.165):
        k.box((w - 0.15, 0.032, 0.026), (0, yy, z - 0.0255), m, r=0.003)
    k.surface(z + h)


@piece("armoire_miroir_3_portes", "Armoire à corniche et miroir", "storage", "wardrobe", variants=[("blanc", "Blanc", "#efece5"), ("sauge", "Vert sauge", "#a3ae97"), ("grege", "Grège", "#cdc1ae"), ("bleu", "Bleu gris", "#8497a6")],
       styles=["classique"], tags=["chambre", "armoire", "penderie", "miroir", "corniche", "mouluré", "portes", "tiroirs"])
def armoire_miroir_3_portes(k):
    m, w, d, h, zb = "tint_wood_painted", 1.5, 0.55, 2.12, 0.112
    caisse(k, w, d, h - zb - 0.05, (0, 0, zb), m, ep=0.022, r=0.002)
    moulure(k, w, d, 0, [(0.018, 0), (0.018, 0.084), (0.0145, 0.092), (0.0055, 0.099), (0.002, 0.113)], m)
    moulure(k, w, d, h - 0.115, [(0.002, 0), (0.007, 0.004), (0.009, 0.02), (0.0165, 0.033), (0.031, 0.051), (0.045, 0.061), (0.05, 0.067), (0.05, 0.094), (0.055, 0.098), (0.055, 0.115)], m)
    yf, t = -d / 2 - 0.0195, 0.02
    lt = (w - 0.006) / 2                                     # deux tiroirs larges sous les portes
    for s in (-1, 1):
        k.front(lt - 0.004, 0.205, (s * lt / 2, yf, zb + 0.008), m, t=t, frame=0.036, depth=0.006, r=0.0025)
        for q in (-1, 1):
            k.knob((s * lt / 2 + q * 0.2, yf + 0.006, zb + 0.11), r=0.0125)
    zp, hp = zb + 0.217, h - 0.118 - zb - 0.217

    def cadre(x, lw, ouvertures, montant=0.062):
        """Porte à cadre ; ouvertures = [(bas, haut)]. Rend les rectangles ouverts (x0, x1, z0, z1)."""
        a = lw / 2 - montant
        trous = [[(-a, z0), (a, z0), (a, z1), (-a, z1)] for z0, z1 in ouvertures]
        k.holes([(-lw / 2, 0), (lw / 2, 0), (lw / 2, hp), (-lw / 2, hp)], trous, t, (x, yf + t, zp), m, r=0.0035, rot=(90, 0, 0))
        return [(x - a, x + a, zp + z0, zp + z1) for z0, z1 in ouvertures]
    lc, ls = 0.56, (w - 0.56) / 2
    for s in (-1, 1):
        for x0, x1, z0, z1 in cadre(s * (lc + ls) / 2, ls - 0.004, [(0.062, 0.56), (0.622, hp - 0.062)]):
            tours = [[(x0 - 0.003 + r, y, z0 - 0.003 + r), (x1 + 0.003 - r, y, z0 - 0.003 + r), (x1 + 0.003 - r, y, z1 + 0.003 - r), (x0 - 0.003 + r, y, z1 + 0.003 - r)] for r, y in ((0, yf + 0.016), (0, yf + 0.0125), (0.012, yf + 0.0115), (0.04, yf + 0.004))]
            k.loft(tours, m, caps=(False, True), grain=2)    # panneau à plate-bande
        k.knob((s * (lc / 2 + 0.032), yf, zp + 0.78), r=0.0125)
    (x0, x1, z0, z1), = cadre(0, lc - 0.004, [(0.062, hp - 0.062)])
    k.tube([(x0 + 0.004, yf + 0.0065, z0 + 0.004), (x1 - 0.004, yf + 0.0065, z0 + 0.004), (x1 - 0.004, yf + 0.0065, z1 - 0.004), (x0 + 0.004, yf + 0.0065, z1 - 0.004)], 0.0055, "lib_brass", closed=True, seg=8)
    k.box((x1 - x0 + 0.004, 0.004, z1 - z0 + 0.004), (0, yf + 0.0105, z0 - 0.002), "lib_mirror", r=0)["sans_reflet"] = True
    k.surface(h)


@piece("armoire_cannage", "Armoire arrondie en cannage", "storage", "wardrobe", variants=BOIS, styles=["scandinave", "classique"],
       tags=["chambre", "armoire", "penderie", "cannage", "rotin", "arrondi", "portes"])
def armoire_cannage(k):
    m, w, d, z, h, e, rond, jeu = "tint_oak", 1.0, 0.5, 0.16, 1.64, 0.022, 0.2, 0.003
    dedans = [(x, zz + e) for x, zz in panneau(w - 2 * e, h - 2 * e, (0.004, rond - e, rond - e, 0.004), 9)]
    k.holes(panneau(w, h, (0.022, rond, rond, 0.022), 9), [dedans], d, (0, d / 2, z), m, r=0.005, seg=2, rot=(90, 0, 0))
    k.prism([(x * 1.01, (zz - h / 2) * 1.005 + h / 2) for x, zz in dedans], 0.006, (0, d / 2 - 0.012, z), m, r=0, rot=(90, 0, 0), color="#8b8073")
    lp, hp, c, y, zm = (w - 2 * e - 3 * jeu) / 2, h - 2 * e - 2 * jeu, 0.052, -d / 2 + 0.024, 0.58
    for s in (-1, 1):
        x, r1, r2 = s * (jeu + lp) / 2, rond - e - jeu, rond - e - jeu - c
        def coin(r):
            return (0, r, 0, 0) if s > 0 else (0, 0, r, 0)
        bas = [(a, b + c) for a, b in panneau(lp - 2 * c, zm - c, (0.006,) * 4, 2)]
        haut = [(a, b + zm + c) for a, b in panneau(lp - 2 * c, hp - zm - 2 * c, tuple(max(0.006, q) for q in coin(r2)), 9)]
        k.holes(panneau(lp, hp, coin(r1), 9), [bas, haut], 0.021, (x, y, z + e + jeu), m, r=0.003, rot=(90, 0, 0))
        for zone, zc, dz in ((bas, c + (zm - c) / 2, zm - c), (haut, zm + c + (hp - zm - 2 * c) / 2, hp - zm - 2 * c)):
            k.prism([(a * 1.03, (b - zc) * (1 + 0.012 / dz) + zc) for a, b in zone], 0.003, (x, y - 0.009, z + e + jeu), "lib_cane", r=0, rot=(90, 0, 0))
        k.knob((s * (jeu / 2 + c / 2), y - 0.021, z + e + zm + 0.23), r=0.0115)
    k.legs(w, d, z + 0.004, m, 0.0245, 0.0145, splay=10, inset=0.12)


# --------------------------------------------------------------------------- penderies garnies

# vêtement sur cintre : (distance sous la tringle, demi-largeur d'épaule à épaule, part de l'épaisseur)
COUPES = {
    "chemise": ((0.045, 0.062, 0.6), (0.07, 0.132, 0.8), (0.115, 0.206, 0.9), (0.34, 0.2, 1.0), (0.58, 0.208, 1.05), (0.78, 0.22, 0.95)),
    "veste": ((0.045, 0.068, 0.8), (0.075, 0.14, 1.0), (0.125, 0.216, 1.15), (0.36, 0.21, 1.3), (0.62, 0.219, 1.35), (0.85, 0.23, 1.2)),
    "robe": ((0.06, 0.075, 0.5), (0.085, 0.12, 0.6), (0.125, 0.156, 0.75), (0.48, 0.146, 0.95), (0.82, 0.196, 1.15), (1.16, 0.236, 1.25)),
    "manteau": ((0.045, 0.07, 0.9), (0.078, 0.146, 1.1), (0.13, 0.222, 1.3), (0.52, 0.216, 1.45), (0.88, 0.229, 1.5), (1.2, 0.24, 1.35)),
    "pantalon": ((0.14, 0.166, 0.25), (0.155, 0.174, 0.8), (0.42, 0.17, 0.9), (0.72, 0.163, 0.75)),
}
MANCHES = {"chemise": 0.62, "veste": 0.66, "manteau": 0.7}


def vetement(k, x, y, z, forme, color, ep=0.038, mat="lib_weave", n=10, devant=0, doublure="#cfc3ad"):
    """Vêtement pendu de profil à une tringle le long de X, en (x, y, z) : lame de tissu à plis souples, une manche devant.
    devant = -1 ou 1 : on voit sa face, tournée vers ce côté de X : revers, patte, boutons, poche et seconde manche. Rend la ligne du crochet."""
    ph, sens, coupe = [k.rng.uniform(0, 6) for _ in range(3)], k.rng.uniform(-0.012, 0.012), COUPES[forme]

    def flotte(py, d):                                       # plis verticaux, de plus en plus marqués vers l'ourlet
        return min(1, d / 0.5) * (0.007 * math.sin(21 * py + ph[0]) + 0.005 * math.sin(4 * d + 9 * py + ph[1])) + sens * d

    def peau(py, d, e=0.0):
        """Point de la face visible, à py du milieu et d sous la tringle, décollé de e."""
        j = next((j for j in range(1, len(coupe)) if coupe[j][0] >= d), len(coupe) - 1)
        (d0, a0, q0), (d1, a1, q1) = coupe[j - 1], coupe[j]
        t = (d - d0) / (d1 - d0)
        demi, part = a0 + (a1 - a0) * t, q0 + (q1 - q0) * t
        return (x + devant * (ep / 2 * part * (1 - min(0.98, abs(py / demi)) ** 2) ** 0.35 + e) + flotte(py, d), y + py, z - d)
    tours = []
    for d, demi, part in coupe[::-1]:
        tour = []
        for i in range(n):
            a = math.tau * i / n
            py = demi * math.cos(a)
            tour.append((x - ep / 2 * part * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a)) + flotte(py, d), y + py, z - d - 0.006 * math.sin(8 * py + ph[2]) * (d > 0.7)))
        tours.append(tour)
    k.loft(tours, mat, color=color, soft=True)
    if forme in MANCHES:
        bas = MANCHES[forme]
        for s in ((-1, 1) if devant else (-1,)):
            k.tube([(x + flotte(s * 0.2, 0.14), y + s * 0.194, z - 0.14), (x + flotte(s * 0.22, 0.36) + 0.003, y + s * 0.231, z - 0.36), (x + flotte(s * 0.22, bas), y + s * 0.224, z - bas)], [0.0235, 0.0255, 0.0205], mat, seg=6, color=color)
    if devant:
        for s in (-1, 1):                                    # col en V : doublure au fond, revers rabattus, poches
            k.sheet([[peau(s * q * 0.052 * (1 - d / 0.42), d, 0.0015) for q in (0, 1)] for d in (0.05, 0.12, 0.24, 0.36)], mat, flip=s * devant > 0, color=doublure)
            k.sheet([[peau(s * (0.052 * (1 - d / 0.42) + q * l), d, 0.006 - 0.003 * q) for q in (0, 1)] for d, l in ((0.05, 0.03), (0.1, 0.062), (0.15, 0.056), (0.27, 0.032), (0.38, 0.004))], mat, thick=0.003, flip=s * devant > 0, color=color)
            k.sheet([[peau(s * py, d, 0.004) for py in (0.075, 0.12, 0.165)] for d in (0.6, 0.645)], mat, thick=0.003, flip=s * devant > 0, color=color)
        k.strands([[peau(0.006, d, 0.001) for d in (0.38, 0.55, 0.7, 0.9, 1.1, coupe[-1][0]) if d <= coupe[-1][0]]], 0.0014, mat, seg=4, color="#6b5b48")
        for d in (0.42, 0.54, 0.66):
            k.disc(0.022, 0.022, 0.003, peau(-0.022, d, 0.0005), mat, r=0, n=8, rot=(0, 90 * devant, 0), color="#4b3c2f")
    return [(x, y - 0.006, z + 0.013), (x, y + 0.0135, z + 0.006), (x, y, z - 0.055)]


def penderie(k, x0, x1, y, z, garde_robe, r=0.0125, tringle="lib_metal_black"):
    """Tringle garnie de x0 à x1 ; garde_robe = [(forme, couleur)], répartis à peu près régulièrement."""
    k.tube([(x0, y, z), (x1, y, z)], r, tringle, seg=8)
    pas = (x1 - x0 - 0.09) / (len(garde_robe) - 0.1)          # marge d'un demi-vêtement à chaque bout, sinon les manteaux traversent les montants
    crochets = [vetement(k, x0 + 0.045 + pas * (i + 0.45) + k.rng.uniform(-0.12, 0.12) * pas, y, z + r, forme, c, ep=0.86 * pas, n=8) for i, (forme, c) in enumerate(garde_robe)]
    k.strands(crochets, 0.0016, tringle, seg=4)


def souliers(k, x, y, z, color, cap=0.0, semelle="#efe8da", mat="lib_weave"):
    """Paire de chaussures basses, pointes vers l'avant : semelle, dessus bombé, ouverture sombre. (x, y) = milieu de la paire."""
    debut = len(k.parts)
    for s in (-1, 1):
        x0 = s * 0.054
        def tour(yy, demi, haut, degs, e=0.0):
            return [(x0 + (demi + e) * math.cos(math.radians(a)), yy, 0.0135 + (haut + e) * math.sin(math.radians(a))) for a in degs]
        k.loft([tour(*q, range(0, 181, 30)) for q in ((-0.13, 0.024, 0.02), (-0.1, 0.039, 0.035), (-0.025, 0.04, 0.054), (0.05, 0.035, 0.07), (0.127, 0.022, 0.058))], mat, color=color, soft=True)
        k.sheet([tour(*q, (60, 90, 120), 0.0018) for q in ((0.022, 0.0369, 0.064), (0.05, 0.035, 0.07), (0.11, 0.0249, 0.0606))], mat, color="#40372f")
        k.prism([(x0 + a, b) for a, b in oval(0.085, 0.272, 10, 2.5)], 0.016, (0, 0, 0), mat, r=0, color=semelle)
    k.group(debut, (x, y, z), (0, 0, cap))


def sac(k, x, y, z, color, w=0.3, h=0.21, p=0.12, cap=0.0, mat="lib_weave"):
    """Sac à main souple, deux anses et rabat ; (x, y) = centre."""
    debut = len(k.parts)
    k.loft([[(a, b, zz) for a, b in rounded_rect(w - 2 * q, max(0.02, p - 2 * v), max(0.009, (p - 2 * v) * 0.4), 2)] for q, v, zz in ((0.012, 0.012, 0), (0, 0, 0.02), (0.012, 0.018, h * 0.6), (0.03, 0.046, h))], mat, color=color, soft=True)
    k.strands([[(sx * 0.062, s * 0.012, h - 0.012), (sx * 0.056, s * 0.018, h + 0.05), (sx * 0.03, s * 0.02, h + 0.09), (0, s * 0.02, h + 0.1)][::sx] for s in (-1, 1) for sx in (-1, 1)], 0.0042, mat, seg=4, color=color)
    k.group(debut, (x, y, z), (0, 0, cap))


def boite(k, x, y, z, w, d, h, color, mat="lib_paper", cap=0.0):
    """Boîte de rangement à couvercle et étiquette ; (x, y) = centre."""
    debut = len(k.parts)
    k.box((w - 0.007, d - 0.007, h - 0.002), (0, 0, 0), mat, r=0, color=color)
    k.box((w, d, 0.042), (0, 0, h - 0.042), mat, r=0.002, seg=1, color=color)
    k.box((0.062, 0.0014, 0.034), (0, -d / 2 + 0.0032, h * 0.32), mat, r=0, color="#f7f2e6")
    k.group(debut, (x, y, z), (0, 0, cap))


def corbeille(k, x, y, z, w, d, h, mat="lib_jute", color=None):
    """Corbeille tressée aux coins ronds, évasée et creuse ; (x, y) = centre."""
    r = min(w, d) * 0.28
    tours = [[(a, b, zz) for a, b in rounded_rect(w - 2 * q, d - 2 * q, r, 2)] for q, zz in ((0.026, 0), (0.01, 0.014), (0.002, h * 0.55), (0.001, h), (0.012, h - 0.002), (0.022, 0.05))]
    k.loft(tours, mat, (x, y, z), color=color, soft=True)


@piece("dressing_ouvert_200", "Dressing ouvert garni", "storage", "wardrobe", variants=BOIS, styles=["scandinave", "industriel"],
       tags=["chambre", "dressing", "penderie", "armoire", "ouvert", "vêtements", "chaussures", "tiroirs", "grand rangement"])
def dressing_ouvert_200(k):
    m, noir, w, d, h, e, y0 = "tint_oak", "lib_metal_black", 2.0, 0.5, 2.1, 0.02, 0.065
    ht, zs, yr = h - 0.29, y0 + e, 0.0                        # dessous de la grande tablette, dessus du bas, tringles au milieu
    xs = (-w / 2 + e / 2, -0.262, 0.262, w / 2 - e / 2)       # quatre montants, trois modules
    def tablette(x, lw, z):
        k.box((lw, d - 0.018, e), (x, -0.006, z), m, r=0.002, seg=1)
    k.box((w, d, e), (0, 0, h - e), m, r=0.0025, seg=1)
    for x in xs:
        k.box((e, d - 0.002, h - e - 0.0002), (x, 0, 0), m, r=0.0025, seg=1, grain=2)
    k.sheet([[(w * (i / 8 - 0.5) * 0.985, d / 2 - 0.014, y0 + (h - y0 - 0.01) * j / 5) for j in range(6)] for i in range(9)], m, flip=True)
    modules = [((a + b) / 2, b - a - e) for a, b in zip(xs, xs[1:])]
    for x, lw in modules:
        tablette(x, lw, y0)
        tablette(x, lw, ht)
        k.box((lw, 0.016, y0 - 0.001), (x, -d / 2 + 0.05, 0), m, r=0)
    (xa, la), (xb, lb), (xc, lc) = modules
    # à gauche, les longs : manteaux et robes, paires de chaussures dessous
    longs = [("manteau", "#c2a075"), ("manteau", "#3c4654"), ("robe", "#b9674c"), ("robe", "#e9dfcb"), ("manteau", "#7f8b78"), ("robe", "#56687a"), ("robe", "#d8b9a4"), ("manteau", "#4a443e")]
    penderie(k, xa - la / 2, xa + la / 2, yr, ht - 0.075, longs, tringle=noir)
    souliers(k, xa - 0.2, -0.05, zs, "#8a5a3c", semelle="#3f342b")
    souliers(k, xa + 0.02, -0.06, zs, "#efeae0", cap=3)
    corbeille(k, xa + 0.235, -0.03, zs, 0.2, 0.3, 0.17)
    # au milieu, trois tiroirs puis le linge plié
    hd = 0.215
    for i in range(3):
        facade(k, lb - 0.006, hd - 0.004, (xb, -d / 2 + 0.003, zs + 0.002 + i * hd), m, creux=(0.11, 0.03), nx=2, nz=1, nc=3)
        k.box((0.15, 0.003, 0.09), (xb, -d / 2 + 0.05, zs + (i + 1) * hd - 0.1), m, r=0, color="#8b8073")
    zt = [zs + 3 * hd + 0.002 + 0.35 * i for i in range(3)]
    for z in zt:
        tablette(xb, lb, z)
    linge_plie(k, xb - 0.115, -0.05, zt[0] + e, 0.225, 0.3, ("#f3ecdf", "#aeb8a4", "#d3a988"), 0.045)
    linge_plie(k, xb + 0.12, -0.045, zt[0] + e, 0.22, 0.3, ("#8b9bab", "#ece2cf"), 0.052)
    corbeille(k, xb - 0.115, -0.03, zt[1] + e, 0.21, 0.3, 0.15)
    boite(k, xb + 0.115, -0.03, zt[1] + e, 0.22, 0.3, 0.12, "#c9a58c")
    sac(k, xb - 0.03, -0.06, zt[2] + e, "#8a5638", cap=-8)
    corbeille(k, xb, -0.03, ht + e, 0.38, 0.34, 0.17)
    # à droite, chemises et vestes au-dessus des chaussures
    courts = [("chemise", "#f2eee4"), ("chemise", "#a9b9c6"), ("veste", "#39424d"), ("chemise", "#ddd3bf"), ("veste", "#a97f58"), ("chemise", "#8f9d8b"), ("chemise", "#f0ebe1"), ("pantalon", "#59636e"), ("pantalon", "#b8a68b")]
    penderie(k, xc - lc / 2, xc + lc / 2, yr, ht - 0.075, courts, tringle=noir)
    for z in (0.36, 0.64):
        tablette(xc, lc, z)
    souliers(k, xc - 0.17, -0.05, 0.64 + e, "#2f3236", cap=2, semelle="#e6dccb")
    souliers(k, xc + 0.1, -0.05, 0.36 + e, "#b98a5f", semelle="#4a3a2d")
    boite(k, xc - 0.17, -0.03, 0.36 + e, 0.24, 0.32, 0.13, "#a5b09a")
    boite(k, xc + 0.04, -0.03, zs, 0.44, 0.34, 0.2, "#d9cdb8")
    # grandes boîtes sur la tablette du haut
    for x, lw, hh, c in ((xa - 0.17, 0.33, 0.2, "#d9cdb8"), (xa + 0.18, 0.3, 0.16, "#a5b09a"), (xc + 0.08, 0.42, 0.19, "#d9cdb8")):
        boite(k, x, -0.02, ht + e, lw, 0.36, hh, c)
    k.surface(h)


@piece("portant_vetements", "Portant à vêtements garni", "storage", "wardrobe", variants=[("noir", "Noir", "#26282b"), ("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#93a089"), ("terracotta", "Terracotta", "#b87559")],
       styles=["industriel", "scandinave"], tags=["chambre", "entrée", "portant", "penderie", "dressing", "vêtements", "métal", "roulettes"])
def portant_vetements(k):
    m, w, d, h, zb, r = "tint_lacquer", 1.05, 0.44, 1.62, 0.13, 0.0135
    k.tube([(-w / 2, 0, zb)] + [(-w / 2 + 0.12 - 0.12 * math.cos(a), 0, h - 0.12 + 0.12 * math.sin(a)) for a in (math.pi / 2 * i / 6 for i in range(7))]
           + [(w / 2 - 0.12 + 0.12 * math.sin(a), 0, h - 0.12 + 0.12 * math.cos(a)) for a in (math.pi / 2 * i / 6 for i in range(7))] + [(w / 2, 0, zb)], r, m, seg=12)
    k.tube([(x, y, zb) for x, y in rounded_rect(w, d, 0.05, 5)], r, m, closed=True, seg=10)
    k.tube([(-w / 2, 0, 0.5), (w / 2, 0, 0.5)], 0.008, m, seg=8)
    k.plate(w + 0.006, d + 0.006, 0.02, (0, 0, zb + r - 0.002), "lib_oak", corner=0.055, r=0.004, n=5)
    for sx in (-1, 1):
        for sy in (-1, 1):                                   # roulettes pivotantes
            x, y, c = sx * (w / 2 - 0.045), sy * (d / 2 - 0.0005), 24 * sx * sy
            k.cyl(0.0085, 0.0085, 0.03, (x, y, zb - 0.034), "lib_steel", seg=10)
            debut = len(k.parts)
            k.cyl(0.026, 0.026, 0.02, (0.012, -0.01, 0.026), "lib_rubber", seg=18, rot=(90, 0, 0), bevel=0.004)
            for q in (-1, 1):
                k.prism([(-0.011, 0.1), (0.011, 0.1), (0.02, 0.03), (0.005, 0.022)], 0.002, (0, q * 0.0125 + 0.001, 0), "lib_steel", r=0, rot=(90, 0, 0))
            k.box((0.024, 0.028, 0.003), (0, 0, 0.0985), "lib_steel", r=0)
            k.group(debut, (x, y, 0), (0, 0, c))
    z = h + r
    tenues = [(-0.36, "manteau", "#c2a075", -1), (-0.285, "veste", "#39424d", 0), (-0.21, "chemise", "#f0ebe1", 0), (-0.15, "chemise", "#a9b9c6", 0), (-0.085, "robe", "#b9674c", 0), (-0.02, "robe", "#e4d9c4", 0), (0.12, "chemise", "#8d9a86", 0),
              (0.18, "chemise", "#dccfb7", 0), (0.24, "pantalon", "#59636e", 0), (0.325, "manteau", "#565049", 1)]
    k.strands([vetement(k, x, 0, z, forme, c, ep=0.05, n=20 if face else 12, devant=face) for x, forme, c, face in tenues], 0.0017, "lib_steel", seg=4)
    zp = zb + r + 0.018
    souliers(k, -0.3, -0.06, zp, "#efeae0", cap=6)
    souliers(k, -0.04, -0.05, zp, "#8a5a3c", cap=-4, semelle="#3f342b")
    corbeille(k, 0.29, 0.0, zp, 0.34, 0.3, 0.2)
    linge_plie(k, 0.29, 0.0, zp + 0.12, 0.24, 0.2, ("#d9b48f", "#f0e8da"), 0.05, cap=8)
