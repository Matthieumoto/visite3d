"""L'été au jardin : ombre (pergola et sa vigne, voile tendue), table de pique-nique, assises de détente.

La toile se teinte quand c'est elle qu'on voit, sinon le bois. Une pièce découpée dans une planche posée de champ passe par `chant` : le fil du bois
suit la pièce quelle que soit sa pente. Four, linge et gradin de plantes : jardin_ete_garni.py. Piscines, spa et douche : jardin_ete_eau.py.
"""
import math

from mathutils import Vector

from kit import Kit, at_z, bm_prism, linear, oval, piece, smooth_path
from pieces.exterieur import TECK, TECKS, TOILES, nappe, nuance
from pieces.jardin_abris import lame
from pieces.luminaires import eclaircir
from pieces.plantations import BACS, decoupe, le_long, rond
from pieces.plantes import OR
from pieces.repas import cercle, coudes
from pieces.salon import galette, semis
from pieces.vegetation import HAUT, LOSANGE, Houppe, bois, hasard
from pieces.vegetation import nuance as verdure

FER, INOX, ZINC = "lib_metal_black", "lib_steel", "lib_zinc"
VIGNE = decoupe((0.3, 0.58), (0.6, 0.3))       # feuille large aux épaules, à peine découpée : le lierre, lui, a trois pointes


# --------------------------------------------------------------------------- éléments communs

def chant(k: Kit, contour: list, ep: float, x: float, mat: str, cap: float = 0.0, r: float = 0.004, color: str | None = None) -> object:
    """Pièce découpée dans une planche de champ : contour (y, z) dans le sens trigo (y vers la droite), `ep` d'épaisseur centrée sur x,
    fil du bois à `cap` degrés de l'horizontale."""
    c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
    return k.add(bm_prism([(y * c + z * s, z * c - y * s) for y, z in contour], ep, r, 1), mat, (x - ep / 2, 0, 0), (90, -cap, 90), color or nuance(k), grain=0)


def vise(axe: Vector) -> tuple:
    """Rotation (degrés) qui couche l'axe Z d'une pièce le long de `axe`."""
    return 0, math.degrees(math.acos(max(-1, min(1, axe.normalized().z)))), math.degrees(math.atan2(axe.y, axe.x))


def anneau(k: Kit, p: Vector, r: float, fil: float, axe: Vector, mat: str = INOX, n: int = 12) -> None:
    """Anneau de métal de rayon r autour de p ; axe = la direction qu'il regarde."""
    k.tube(cercle(r, 0, n), fil, mat, p, seg=5, closed=True, rot=vise(axe))


# --------------------------------------------------------------------------- ombre

def ferme(portee: float, z: float, h: float) -> list:
    """Profil d'une poutre de pergola de -portee à +portee, bouts taillés en quart de rond avec un petit talon."""
    demi = [(portee - 0.17, 0), (portee - 0.095, 0.13), (portee - 0.045, 0.38), (portee - 0.032, 0.6), (portee, 0.6), (portee, 1)]
    return [(x, z + h * t) for x, t in demi] + [(-x, z + h * t) for x, t in demi[::-1]]


@piece("pergola_300", "Pergola et sa vigne", "outdoor", "outdoor_decor", variants=BACS, styles=["mediterraneen", "jardin", "classique"], budget=7000,
       tags=["jardin", "terrasse", "pergola", "tonnelle", "ombre", "bois", "vigne", "raisin", "grimpante", "treille"])
def pergola_300(k: Kit) -> None:
    m, a, c, zb, hb, hc, rng, k.net = "tint_oak", 1.24, 0.1, 2.02, 0.15, 0.11, k.rng, True      # axe et côté des poteaux ; dessous et hauteur des poutres, hauteur des chevrons
    zc, vis = zb + hb - 0.012, []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * a, sy * a
            lame(k, (x, y, 0.03), (x, y, zc - 0.004), c, c, m, bas=0.8, coin=0.006, coupes=(0.66, 0.92))
            lame(k, (x - sx * 0.05, y, zb - 0.54), (x - sx * 0.6, y, zb + 0.04), 0.075, 0.07, m, coin=0.004)           # jambes de force
            lame(k, (x, y - sy * 0.05, zb - 0.54), (x, y - sy * 0.68, zc + 0.02), 0.075, 0.07, m, up=(1, 0, 0), coin=0.004)
            k.box((0.17, 0.17, 0.006), (x, y, 0), ZINC, r=0)                                                           # pied de poteau
            for q in (-1, 1):
                k.box((0.075, 0.004, 0.13), (x, y + q * (c / 2 + 0.002), 0.004), ZINC, r=0)
                vis += [(Vector((x + dx, y + q * (c / 2 + 0.045), z)), Vector((0, q, 0))) for dx, z in ((-0.024, zb + 0.045), (0.024, zb + 0.105))]
                vis += [(Vector((x, y + q * (c / 2 + 0.004), z)), Vector((0, q, 0))) for z in (0.055, 0.1)]
                vis += [(Vector((x + q * 0.067, y + e * 0.067, 0.006)), HAUT) for e in (-1, 1)]
    semis(k, vis, 0.011, 0.007, ZINC, 6)
    for sy in (-1, 1):                                        # poutres moisées : une de chaque côté des poteaux
        for q in (-1, 1):
            k.add(bm_prism(ferme(1.5, zb, hb), 0.045, 0.004, 1), m, (0, sy * a + q * (c / 2 + 0.0225) + 0.0225, 0), (90, 0, 0), nuance(k), grain=0)
    for i in range(7):
        chant(k, ferme(1.5, zc, hc), 0.045, -a + a * i / 3, m)
    for i in range(9):
        y = -1.36 + 0.34 * i
        lame(k, (-1.49, y, zc + hc + 0.01), (1.49, y, zc + hc + 0.01), 0.045, 0.022, m, up=(0, 0, 1))

    zv = zc + hc + 0.035                                      # la vigne monte le long d'un poteau et s'étale sur les liteaux
    tronc = [(1.13, 1.12, 0), (1.158, 1.15, 0.35), (1.225, 1.16, 0.75), (1.262, 1.157, 1.1), (1.2, 1.152, 1.4), (1.145, 1.15, 1.71), (1.125, 1.1, 2.01), (1.08, 1.03, zv - 0.01), (1.0, 0.95, zv)]
    rond(bois(k, tronc, 0.025, 0.013, 7, "lib_bark", 0.15, evase=0.35, noeuds=0.007))
    depart = (1.08, 1.03, zv - 0.01)
    sarments = [smooth_path([depart, *((x, y, zv + dz) for x, y, dz in suite)], 0.13) for suite in (
        ((0.7, 1.15, 0), (0.0, 1.22, 0.01), (-0.75, 1.12, 0), (-1.36, 1.18, 0), (-1.51, 1.22, -0.16), (-1.53, 1.18, -0.48)),
        ((0.6, 0.75, 0), (-0.05, 0.62, 0.01), (-0.7, 0.42, 0), (-1.25, 0.55, 0)),
        ((0.75, 0.4, 0), (0.3, -0.1, 0.01), (-0.3, -0.35, 0), (-0.85, -0.25, 0)),
        ((0.95, 0.35, 0), (0.8, -0.35, 0.01), (0.45, -0.95, 0), (0.36, -1.38, 0), (0.33, -1.52, -0.14), (0.35, -1.54, -0.4)),
        ((1.26, 0.5, 0), (1.3, -0.2, 0.01), (1.12, -0.95, 0), (1.32, -1.36, 0), (1.47, -1.49, -0.14), (1.49, -1.48, -0.5)))]
    for ligne in sarments:
        pts = [*ligne[::2], ligne[-1]]
        rond(k.tube(pts, [0.0095 - 0.0065 * i / (len(pts) - 1) for i in range(len(pts))], "lib_bark", seg=3))
    h, vert = Houppe(k), verdure(k, 0.17, couleur="#86ad52")
    for n, forme, taille, ton, etage in ((380, VIGNE, 0.165, 1.0, 0), (480, LOSANGE, 0.16, 0.72, 1), (210, VIGNE, 0.145, 0.88, 2)):
        for _ in range(n):
            ligne = rng.choices(sarments, [len(s) for s in sarments])[0]
            p = le_long(ligne, rng.uniform(0.04, 1))[0]
            retombe = p.z < zv - 0.05                         # bout de sarment qui pend au bord du toit
            large = 0.05 if retombe else 0.17
            p = p + Vector((rng.gauss(0, large), rng.gauss(0, large), 0))
            if retombe or etage == 2:                         # feuilles pendues : on les voit de face, de côté et d'en dessous
                n0 = (hasard(rng) + Vector((p.x, p.y, 0)) * 0.5 - HAUT * 0.2).normalized()
                p.z += rng.gauss(0, 0.05) if retombe else -rng.uniform(0.02, 0.19)
                h.ecaille(p, n0, taille * 0.8, taille * 0.8, tuple(ton * v for v in vert(n0)), forme, ouvre=(0, 35), pend=1.2, vent=0.5, eclat=0.2)
                continue
            p.z += abs(rng.gauss(0, 0.03)) if etage == 0 else -rng.uniform(0, 0.035)
            n0 = (HAUT + hasard(rng) * 0.38).normalized()
            h.ecaille(p, n0, taille, taille, tuple(ton * v for v in vert(n0)), forme, ouvre=(-4, 26), pend=0.25, vent=1.1, eclat=0.25)
    h.poser("lib_leaves", 0.004)
    baies = []
    for i, (s, q) in enumerate(((0, 0.3), (1, 0.42), (2, 0.4), (3, 0.36), (4, 0.34), (1, 0.75), (0, 0.55))):           # grappes pendues entre les chevrons
        p, long = le_long(sarments[s], q)[0], rng.uniform(0.13, 0.17)
        p = Vector((round((p.x + a) / 0.4133 - 0.5) * 0.4133 + 0.2067 - a, p.y, zc + 0.02))
        k.lathe([(0, -long), (0.018, -0.7 * long), (0.03, -0.2 * long), (0, 0)], p, "lib_foliage", 6, color="#432c47")
        k.tube([p, p + HAUT * 0.13], 0.0025, "lib_foliage", seg=3, color="#7d8a4a")
        for j in range(19):
            t, g = (j + 0.4) / 19, OR * j
            r = 0.034 * (1 - t) ** 0.7 + 0.004
            baies.append((p + Vector((r * math.cos(g), r * math.sin(g), -long * t - 0.004)), Vector((math.cos(g), math.sin(g), -0.35)).normalized()))
    semis(k, baies, 0.0135, 0.0125, "lib_foliage", 5, "#6a456c")


@piece("voile_ombrage_300", "Voile d'ombrage tendue", "outdoor", "outdoor_decor", variants=TOILES, styles=["contemporain", "bord-de-mer", "mediterraneen", "jardin"],
       tags=["jardin", "terrasse", "voile", "ombrage", "ombre", "toile", "triangle", "tendue", "mât", "soleil"])
def voile_ombrage_300(k: Kit) -> None:
    t, coins = "tint_linen", (Vector((-1.5, -0.98, 2.44)), Vector((1.5, -0.98, 2.14)), Vector((0, 1.6, 2.5)))
    A, B, C = coins
    centre = (A + B + C) / 3

    def P(u: float, v: float, e: float = 0.0) -> Vector:      # v : de la pointe C (0) au bord AB (1) ; u : de A à B ; e = décalage vers le ciel
        creux = 0.25 * (1 - v)                                # les bords tendus se creusent en chaînette
        u = creux + (1 - 2 * creux) * u
        w = v * (1 - 0.28 * u * (1 - u) * v * v)
        return C + (A.lerp(B, u) - C) * w - HAUT * (1.7 * (1 - w) * w * w * u * (1 - u) - e)
    nappe(k, [[P(i / 12, 0.03 + 0.97 * j / 13) for i in range(13)] for j in range(14)], t, 0.0024)
    haut = (B - A).cross(C - A).normalized()
    for bord in ([P(0.016, 0.05 + 0.945 * i / 12) for i in range(13)], [P(0.984, 0.05 + 0.945 * i / 12) for i in range(13)], [P(0.01 + 0.98 * i / 12, 0.992) for i in range(13)]):
        k.sweep(bord, (0.045, 0.0062), t, up=haut, corner=0.0012, tip=0, n=1, color="#d3cbbd")      # sangle cousue sur l'ourlet
    for v in (0.3, 0.52, 0.76):                               # coutures des lés
        k.tube([P(i / 10, v) for i in range(11)], 0.0026, t, seg=4, color="#d9d2c5")
    for us, vs in (((0.002, 0.1), (0.865, 0.996)), ((0.9, 0.998), (0.865, 0.996)), ((0.02, 0.98), (0.032, 0.145))):       # renforts d'angle
        renfort = nappe(k, [[P(us[0] + (us[1] - us[0]) * i / 2, vs[0] + (vs[1] - vs[0]) * j / 2, -0.003) for i in range(3)] for j in range(3)], t, 0.0085)
        k.paint(renfort, lambda *_: linear("#d9d2c5"))

    for i, coin in enumerate(coins):                          # ridoir, mât penché vers l'extérieur, platine boulonnée
        dehors = Vector((coin.x - centre.x, coin.y - centre.y, 0)).normalized()
        axe, penche = (dehors + HAUT * 0.1).normalized(), math.radians(6)
        oeil, bout = coin + axe * 0.27, coin + axe * 0.018
        long, montant = (oeil - bout).length, dehors * math.sin(penche) + HAUT * math.cos(penche)
        anneau(k, bout, 0.02, 0.0042, HAUT.cross(axe))
        k.lathe([(0.0042, 0.02), (0.0042, 0.26 * long), (0.0105, 0.27 * long), (0.0105, 0.7 * long), (0.0042, 0.71 * long), (0.0042, long - 0.012)], bout, INOX, 9, rot=vise(axe))
        anneau(k, oeil, 0.015, 0.0042, HAUT.cross(axe))
        q = oeil + dehors * 0.041
        pied, tete = q - montant * (q.z / montant.z), q + montant * 0.13
        k.tube([pied, tete, tete + montant * 0.012, tete + montant * 0.017], [0.03, 0.03, 0.022, 0.006], FER, seg=16)
        k.tube([q - montant * 0.03, q + montant * 0.03], 0.0335, FER, seg=16)                                          # collier de l'œillet
        k.plate(0.21, 0.21, 0.01, (pied.x, pied.y, 0), FER, corner=0.018, r=0.002, n=3, rot=(0, 0, math.degrees(math.atan2(dehors.y, dehors.x))))
        k.lathe([(0.046, 0), (0.037, 0.02), (0.029, 0.026)], (pied.x, pied.y, 0.009), FER, 16)
        u = Vector((-dehors.y, dehors.x, 0))
        semis(k, [(Vector((pied.x, pied.y, 0.01)) + dehors * 0.074 * a + u * 0.074 * b, HAUT) for a in (-1, 1) for b in (-1, 1)], 0.0125, 0.011, INOX, 6)
        if i == 1:                                            # drisse lovée sur son taquet
            p = pied + montant * 1.12 - dehors * 0.036
            k.tube([p - montant * 0.05, p + montant * 0.05], 0.006, INOX, seg=6)
            for j in range(3):
                boucle = [p - dehors * (0.012 + 0.006 * j) + u * (0.032 + 0.007 * j) * math.sin(g) + montant * ((0.15 + 0.016 * j) * (math.cos(g) - 0.86)) for g in (math.tau * i / 14 for i in range(14))]
                k.tube(boucle, 0.0042, "lib_cotton", seg=4, closed=True, color="#e9dfc9")


# --------------------------------------------------------------------------- table de pique-nique

@piece("table_pique_nique_180", "Table de pique-nique", "outdoor", "outdoor_table", variants=BACS, styles=["jardin", "scandinave", "classique", "bord-de-mer"],
       tags=["jardin", "terrasse", "table", "pique-nique", "bancs", "bois", "repas", "6 places", "guinguette", "camping"])
def table_pique_nique_180(k: Kit) -> None:
    m, h, ep, xp, vis, boulons, k.net = "tint_oak", 0.745, 0.042, 0.6, [], [], True
    for i in range(5):
        y = 0.153 * (i - 2)
        if i == 2:                                            # planche du milieu, percée pour le parasol
            k.holes([(-0.9, -0.073), (0.9, -0.073), (0.9, 0.073), (-0.9, 0.073)], [oval(0.05, 0.05, 18)], ep, (0, 0, h - ep), m, r=0.004)
        else:
            lame(k, (-0.9, y, h - ep / 2), (0.9, y, h - ep / 2), 0.146, ep, m, up=(0, 0, 1), coin=0.006, coupes=(0.16, 0.84))
        vis += [(Vector((s * xp + dx, y + e, h)), HAUT) for s in (-1, 1) for dx in (0,) for e in (-0.045, 0.045)]
    k.lathe([(0.0245, -0.012), (0.0245, 0.0006), (0.026, 0.0016), (0.033, 0.0014), (0.034, -0.0005)], (0, 0, h), INOX, 20)
    for sy in (-1, 1):
        for dy in (-0.0735, 0.0735):
            y = sy * 0.603 + dy
            lame(k, (-0.9, y, 0.45 - ep / 2), (0.9, y, 0.45 - ep / 2), 0.14, ep, m, up=(0, 0, 1), coin=0.006, coupes=(0.16, 0.84))
            vis += [(Vector((s * xp, y + e, 0.45)), HAUT) for s in (-1, 1) for e in (-0.042, 0.042)]
    semis(k, vis, 0.0065, 0.0012, INOX, 6)

    yb, yh, pente = 0.62, 0.2, 58.4                           # pied en haut et en bas, sa pente
    for s in (-1, 1):
        x, dehors = s * xp, Vector((s, 0, 0))
        chant(k, [(-0.33, h - ep - 0.095), (0.33, h - ep - 0.095), (0.37, h - ep - 0.045), (0.37, h - ep), (-0.37, h - ep), (-0.37, h - ep - 0.045)], 0.044, x, m)
        chant(k, [(-0.7, 0.313), (0.7, 0.313), (0.745, 0.36), (0.745, 0.408), (-0.745, 0.408), (-0.745, 0.36)], 0.044, x, m)
        for sy in (-1, 1):
            coupe = [(sy * (yb + 0.056), 0), (sy * (yh + 0.056), h - ep), (sy * (yh - 0.056), h - ep), (sy * (yb - 0.056), 0)]
            chant(k, coupe if sy > 0 else coupe[::-1], 0.044, x + s * 0.0445, m, cap=-sy * pente, color=nuance(k))
            for z, e in ((0.36, 0.02), (0.36, -0.02), (0.655, 0.02), (0.655, -0.02)):
                y = sy * (yb + (yh - yb) * z / (h - ep) + e)
                boulons.append((Vector((x + s * 0.0665, y, z + sy * e * 0.8)), dehors))
        lame(k, (s * 0.034, 0, h - ep - 0.036), (s * (xp - 0.02), 0, 0.355), 0.075, 0.05, m, coin=0.004)               # écharpe, entaillée dans la traverse
    k.box((0.1, 0.7, 0.04), (0, 0, h - ep - 0.04), m, r=0.003, seg=1, grain=1)
    semis(k, boulons, 0.019, 0.0016, INOX, 12)
    semis(k, boulons, 0.0115, 0.0085, INOX, 6)
    k.surface(h)                                              # pas les bancs : un plateau vaut pour toute l'emprise, l'objet flotterait sous la table


# --------------------------------------------------------------------------- assises

def lambrequin(k: Kit, a: Vector, b: Vector, n: int, haut: float, mat: str, cintre: float = 0.0) -> None:
    """Bande festonnée qui tombe de a à b (sens trigo vu du dessus : elle regarde dehors) : n festons, liseré clair.
    cintre = flèche du bord du haut, cousu à un auvent bombé."""
    sens = (b - a).normalized()
    dehors = Vector((sens.y, -sens.x, 0))
    colonnes = [(i / (4 * n), haut + 0.034 * math.sqrt(1 - (2 * (i % 4) / 4 - 1) ** 2)) for i in range(4 * n + 1)]
    phase = k.rng.uniform(0, 6)

    def point(t: float, z: float, e: float) -> Vector:
        return a.lerp(b, t) + dehors * (e + 0.008 * z / haut * math.sin(9 * t * (b - a).length + phase)) - HAUT * z
    for e, sens_ in ((0.0, False), (-0.0022, True)):
        k.sheet([[point(t, z, e) for t, z in colonnes], [point(t, -cintre * (1 - (2 * t - 1) ** 2), e) for t, _ in colonnes]], mat, flip=sens_, soft=True)
    k.sheet([[point(t, z + 0.001, 0.0012) for t, z in colonnes], [point(t, z - 0.012, 0.0012) for t, z in colonnes]], "lib_cotton", soft=True, color="#f7f1e4")


@piece("balancelle", "Balancelle à auvent", "outdoor", "outdoor_seat", variants=TOILES, styles=["jardin", "retro", "classique", "bord-de-mer"],
       tags=["jardin", "terrasse", "balancelle", "balançoire", "banquette", "auvent", "3 places", "coussins", "sieste", "ombre"])
def balancelle(k: Kit) -> None:
    f, t, xc = FER, "tint_linen", 0.96
    for s in (-1, 1):                                         # deux montants en A, d'un seul tube cintré
        ligne = coudes([(s * xc, 0, 0.021), (s * xc, -0.6, 0.021), (s * (xc - 0.02), -0.035, 1.6), (s * (xc - 0.02), 0.055, 1.6), (s * xc, 0.6, 0.021), (s * xc, 0, 0.021)], 0.075, 3)
        k.tube(ligne[:-1], 0.0205, f, seg=8, closed=True)
        for y in (-0.45, 0.45):
            k.box((0.05, 0.06, 0.02), (s * xc, y, 0), "lib_rubber", r=0.005, seg=1)
    k.tube([(-xc + 0.02, 0.01, 1.592), (xc - 0.02, 0.01, 1.592)], 0.0225, f, seg=10)
    k.tube([(-xc + 0.006, 0.487, 0.33), (xc - 0.006, 0.487, 0.33)], 0.014, f, seg=8)

    debut = len(k.parts)                                      # auvent : toile tendue sur trois arceaux, bande festonnée tout autour
    lx, ly = 1.03, 0.6

    def ciel(u: float, v: float, e: float = 0.0) -> tuple:
        return lx * u, ly * v, 0.075 * (1 - v * v) - 0.014 * math.sin(math.pi * abs(u) * 2) ** 2 * (1 - v ** 4) + e
    for e, dessous in ((0.0, False), (-0.003, True)):
        k.sheet([[ciel(-1 + i / 6, -1 + j / 4, e) for i in range(13)] for j in range(9)], t, flip=dessous, soft=True)
    k.tube([(x, y, -0.013) for x, y in ((-lx + 0.012, -ly + 0.012), (lx - 0.012, -ly + 0.012), (lx - 0.012, ly - 0.012), (-lx + 0.012, ly - 0.012))], 0.0105, f, seg=6, closed=True)
    for u in (-0.985, 0, 0.985):
        k.tube([Vector(ciel(u, -0.98 + 0.28 * j, -0.014)) for j in range(8)], 0.0085, f, seg=6)
    P = [Vector((x, y, 0.0005)) for x, y in ((-lx, -ly), (lx, -ly), (lx, ly), (-lx, ly))]
    for p, q, n, cintre in zip(P, P[1:] + P[:1], (8, 5, 8, 5), (0, 0.075, 0, 0.075)):
        lambrequin(k, p, q, n, 0.1, t, cintre)
    k.group(debut, (0, 0.0, 1.668), (7, 0, 0))
    for s in (-1, 1):
        k.tube([(s * 0.5, 0.01, 1.592), (s * 0.5, 0.01, 1.722)], 0.012, f, seg=6)

    xs, assise, dossier = 0.82, 0.4, math.radians(19)         # banquette suspendue
    for s in (-1, 1):
        k.tube(coudes([(s * xs, 0.23, assise), (s * xs, -0.29, assise), (s * xs, -0.31, 0.63), (s * xs, 0.35, 0.655)], 0.05, 3), 0.0135, f, seg=7)
        k.tube([(s * xs, 0.22, assise - 0.02), (s * xs, 0.22 + 0.53 * math.tan(dossier), 0.93)], 0.0135, f, seg=7)
        k.sweep([(s * xs, -0.325, 0.648), (s * xs, 0.0, 0.66), (s * xs, 0.29, 0.669)], (0.062, 0.02), "lib_oak", corner=0.006, tip=0.006, color=nuance(k, TECK))
        haut = Vector((s * (xs + 0.045), 0.01, 1.57))          # ressort, puis deux tiges en V jusqu'aux accotoirs
        noeud = haut - HAUT * 0.15
        k.lathe([(0.0135 if i % 2 else 0.0185, 0.012 + 0.0095 * i) for i in range(12)], noeud, INOX, 8)
        k.tube([noeud + HAUT * 0.012, noeud - HAUT * 0.012], 0.005, INOX, seg=6)
        for y in (-0.24, 0.27):
            k.tube([noeud, (s * (xs + 0.016), y, 0.645)], 0.0055, f, seg=6)
    for y, z in ((-0.28, assise), (0.22, assise), (0.22 + 0.53 * math.tan(dossier), 0.93)):
        k.tube([(-xs, y, z), (xs, y, z)], 0.0135, f, seg=7)
    k.box((1.6, 0.48, 0.008), (0, -0.03, assise - 0.014), f, r=0)                                                      # fonds de tôle, derrière les coussins gonflés
    k.add(bm_prism([(-0.8, 0), (0.8, 0), (0.8, 0.5), (-0.8, 0.5)], 0.006, 0), f, (0, 0.252, assise + 0.04), (90 - math.degrees(dossier), 0, 0))
    for i in (-1, 0, 1):                                      # trois assises, trois dossiers
        k.boxed(0.533, 0.53, 0.105, (0.535 * i, -0.055, assise + 0.013), t, soft=0.4, res=0.1, bow=0.03, piping=0.0052, both=False, rot=(-3, 0, 0))
        k.boxed(0.533, 0.5, 0.09, (0.535 * i, 0.188 + 0.33 * math.tan(dossier), assise + 0.345), t, soft=0.45, res=0.1, bow=0.03, piping=0.0052, both=False, rot=(90 - math.degrees(dossier), 0, 0))
    debut = len(k.parts)
    k.pillow(0.4, 0.4, (0, 0, 0), "lib_cotton", puff=0.13, color="#f3ebdb", budget=300, res=0.05, bow=0.3)
    k.group(debut, (0, 0, 0.2), (90, 0, 0))
    k.group(debut, (-0.6, 0.075, assise + 0.125), (-24, 9, 12))


@piece("fauteuil_suspendu", "Fauteuil œuf suspendu", "outdoor", "outdoor_seat", variants=TOILES, styles=["japandi", "bord-de-mer", "jardin", "mediterraneen"],
       tags=["jardin", "terrasse", "véranda", "fauteuil", "œuf", "suspendu", "rotin", "tressé", "cocon", "balançoire", "lecture"])
def fauteuil_suspendu(k: Kit) -> None:
    t, osier, A, B, H, yc, zc = "tint_linen", "lib_rattan", 0.48, 0.42, 0.62, 0.05, 0.93      # demi-largeur, demi-profondeur, demi-hauteur de l'œuf et son centre

    def galbe(z: float) -> float:                             # rayon relatif de la coque à la hauteur z : un œuf, plus large en bas
        u = max(-1.0, min(1.0, (z - zc) / H))
        return math.sqrt(1 - u * u) * (1 - 0.12 * u)

    def bord(z: float) -> float:                              # plan de l'ouverture, un peu couché en arrière
        return -0.165 + 0.17 * (z - zc)

    def coque(a: float, z: float, e: float = 0.0) -> Vector:      # a = angle depuis le dos ; e = recul vers l'intérieur
        g = galbe(z)
        return Vector(((A * g - e) * math.sin(a), yc + (B * g - e) * math.cos(a), z))
    lignes = []
    for s in (-1, 1):                                         # deux nappes de brins croisés, arrêtées à l'ouverture
        for i in range(21):
            ligne, prec = [], None
            for j in range(11):
                f = 0.17 + (math.pi - 0.36) * j / 10
                p = coque(math.tau * (i + 0.5 * (s > 0)) / 21 + s * 1.15 * j / 10, zc - H * math.cos(f), s * 0.0024)
                dans = p.y - bord(p.z)
                if prec and dans * prec[1] < 0:
                    ligne.append(prec[0].lerp(p, prec[1] / (prec[1] - dans)))
                if dans >= 0:
                    ligne.append(p)
                elif len(ligne) > 1:
                    lignes.append(ligne)
                    ligne = []
                else:
                    ligne = []
                prec = (p, dans)
            if len(ligne) > 1:
                lignes.append(ligne)
    eclaircir(k.strands(lignes, 0.0046, osier, 3), 1.5)
    for z in (zc - 0.25, zc, zc + 0.25):                      # cerces
        ouvre = math.acos(max(-1, min(1, (bord(z) - yc) / (B * galbe(z)))))
        eclaircir(k.tube([coque(-ouvre + 2 * ouvre * i / 16, z, 0.006) for i in range(17)], 0.0055, osier, seg=4), 1.35)
    o, vers, rive = Vector((0, bord(zc + 0.03), zc + 0.03)), Vector((0, 0.17, 1)).normalized(), []
    for i in range(36):                                       # jonc de rive : là où le plan coupe la coque
        a = math.tau * i / 36
        d, bas, haut = Vector((math.cos(a), 0, 0)) + vers * math.sin(a), 0.0, 1.0
        for _ in range(22):
            q = (bas + haut) / 2
            p = o + d * q
            g = max(1e-4, galbe(p.z))
            dedans = abs(p.z - zc) < H and (p.x / (A * g)) ** 2 + ((p.y - yc) / (B * g)) ** 2 < 1
            bas, haut = (q, haut) if dedans else (bas, q)
        rive.append(o + d * bas)
    rond(k.tube(rive, 0.0165, osier, seg=7, closed=True))
    for f in (0.17, math.pi - 0.19):                          # rosaces du haut et du bas
        z = zc - H * math.cos(f)
        k.lathe([(0, -0.006), (A * galbe(z) + 0.004, -0.006), (A * galbe(z) + 0.008, 0), (A * galbe(z) + 0.004, 0.006), (0, 0.006)], (0, yc, z), osier, 18)

    rangs = []                                                # assise en coupe, posée au creux de la coque, puis cinq boudins qui montent le long du dos
    for dz, e in ((-0.562, 0.016), (-0.53, 0.012), (-0.49, 0.012), (-0.45, 0.014), (-0.425, 0.026), (-0.408, 0.06)):
        tour = [coque(math.tau * i / 26, zc + dz, e) for i in range(26)]
        rangs.append([Vector((p.x, max(p.y, bord(p.z) + 0.004), p.z)) for p in tour])
    rangs += [[Vector((p.x * q, yc - 0.02 + (p.y - yc + 0.02) * q, p.z + dz)) for p in rangs[-1]] for q, dz in ((0.65, 0.013), (0.3, 0.019))]
    k.rumple(k.loft(rangs, t, soft=True, grain=0), 0.012, 0.14)
    for i in range(5):
        z, demi = zc - 0.335 + 0.147 * i, 0.079
        ouvre = min(2.05, math.acos(max(-1, min(1, (bord(z) + 0.05 - yc) / (B * galbe(z))))) - 0.1)
        rangs = []
        for j in range(13):                                   # rangs serrés aux bouts, qui s'arrondissent
            v = -math.cos(math.pi * j / 12)
            q = max(0.16, (1 - v ** 8) ** 0.5)
            rangs.append([coque(ouvre * v, z + demi * q * math.sin(g), 0.058 - 0.05 * q * math.cos(g)) for g in (math.tau * n / 8 for n in range(8))])
        k.rumple(k.loft(rangs, t, soft=True), 0.006, 0.12)

    ht, sommet = 1.93, zc - H * math.cos(math.pi - 0.19)      # potence : cercle au sol, tube cintré d'un seul tenant, crochet, ressort, tige
    k.tube(cercle(0.5, 0.021, 30, 0, yc), 0.021, FER, seg=6, closed=True)
    k.tube([(-0.462, yc + 0.19, 0.021), (0.462, yc + 0.19, 0.021)], 0.017, FER, seg=6)
    bas = [(0, 0.52 + 0.14 * math.cos(g), 0.161 + 0.14 * math.sin(g)) for g in (math.radians(22.5 * i - 90) for i in range(5))]
    haut = [(0, 0.29 + 0.37 * math.cos(g), ht - 0.37 + 0.37 * math.sin(g)) for g in (math.radians(11.25 * i) for i in range(9))]
    k.tube([(0, yc + 0.19, 0.021), *bas, *haut, (0, yc - 0.035, ht)], 0.0235, FER, seg=9)
    for a in (40, 140, 220, 320):
        k.cyl(0.024, 0.024, 0.006, (0.5 * math.cos(math.radians(a)), yc + 0.5 * math.sin(math.radians(a)), 0), "lib_rubber", seg=8, bevel=0)
    k.tube(coudes([(0, yc, ht), (0, yc, ht - 0.068), (0, yc - 0.024, ht - 0.085), (0, yc, ht - 0.105), (0, yc + 0.016, ht - 0.09)], 0.014, 3), 0.0052, INOX, seg=6)
    k.lathe([(0.0175 if i % 2 else 0.0225, 0.0105 * i) for i in range(12)], (0, yc, ht - 0.22), INOX, 9)
    for z0, z1, r in ((sommet, ht - 0.215, 0.0062), (ht - 0.225, ht - 0.2, 0.0052), (ht - 0.13, ht - 0.095, 0.0052)):
        k.tube([(0, yc, z0), (0, yc, z1)], r, INOX, seg=6)


@piece("pouf_jardin", "Pouf en cordage", "outdoor", "outdoor_seat", variants=TOILES, styles=["bord-de-mer", "contemporain", "mediterraneen", "jardin"],
       tags=["jardin", "terrasse", "pouf", "repose-pieds", "tabouret", "cordage", "corde", "tressé", "rond", "appoint"])
def pouf_jardin(k: Kit) -> None:
    t, z0, h, n, pas = "tint_linen", 0.034, 0.315, 26, 7      # n cordes par nappe, qui se croisent `pas` fois

    def r(q: float) -> float:
        return 0.228 + 0.044 * math.sin(math.pi * q) ** 0.8
    k.lathe([(r(q) - 0.013, z0 + h * q) for q in (0, 0.2, 0.5, 0.8, 1)], (0, 0, 0), t, 28, color="#8f877b")            # doublure
    brins = []
    for s in (-1, 1):                                         # deux nappes de cordes qui se croisent, dessus puis dessous
        for i in range(n):
            brin = []
            for j in range(pas + 1):
                q = j / pas
                a = math.tau * (i + 0.5 * (s > 0)) / n + s * math.pi * pas / n * q
                e = 0.0042 * s * math.cos(math.pi * j)
                brin.append(((r(q) + e) * math.cos(a), (r(q) + e) * math.sin(a), z0 + h * q))
            brins.append(brin)
    o = k.strands(brins, 0.0088, t, seg=4, color="#e6ded0")
    for e in o.data.edges:
        e.use_edge_sharp = False
    for q in (0.0, 1.0):
        k.tube(cercle(r(q) + 0.001, z0 + h * q, 36), 0.0125, t, seg=6, closed=True, color="#e6ded0")
    k.disc(0.44, 0.44, 0.012, (0, 0, z0 - 0.006), "lib_oak", r=0.002, n=28, color=nuance(k, TECK))
    for a in range(45, 360, 90):
        k.cyl(0.016, 0.02, z0 - 0.004, (0.17 * math.cos(math.radians(a)), 0.17 * math.sin(math.radians(a)), 0), "lib_oak", seg=12, color=nuance(k, TECK))
    z = z0 + h + 0.006                                        # coussin rebondi, passepoil, bouton au creux
    contour = oval(0.5, 0.5, 36)
    o = galette(k, contour, z, 0.075, t, r=0.034, creme=0.026, passepoil=False, bosses=0.006)
    for v in o.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        v.co.z -= 0.022 * math.exp(-(d / 0.045) ** 2) if v.co.z > z + 0.05 else 0
    k.tube(at_z(contour, z + 0.063, k=0.985), 0.0046, t, seg=5, closed=True)
    semis(k, [(Vector((0, 0, z + 0.0775)), HAUT)], 0.017, 0.007, t, 12, "#d8d0c2")


@piece("fauteuil_adirondack", "Fauteuil Adirondack", "outdoor", "outdoor_seat", variants=[TECKS[0], ("blanc", "Blanc", "#efece5"), ("sauge", "Vert sauge", "#93a58a"), ("bleu", "Bleu marine", "#3f5c78")],
       styles=["bord-de-mer", "jardin", "classique", "scandinave"], tags=["jardin", "terrasse", "ponton", "fauteuil", "adirondack", "lattes", "bois", "bas", "canadien", "détente"])
def fauteuil_adirondack(k: Kit) -> None:
    m, ep, vis, k.net = "tint_oak", 0.021, [], True

    def dessus(y: float) -> float:                            # chant des longerons : l'assise descend vers le dossier
        return 0.365 - 0.3 * (y + 0.41)
    pente = Vector((0, 0.2873, 0.9578))
    for s in (-1, 1):
        chant(k, [(-0.425, 0.245), (0.33, 0), (0.47, 0), (0.487, 0.016), (0.487, dessus(0.487)), (-0.41, dessus(-0.41)), (-0.425, 0.352)], 0.022, s * 0.256, m, cap=-17)
        lame(k, (s * 0.279, -0.37, 0), (s * 0.279, -0.37, 0.534), 0.095, 0.022, m, up=(1, 0, 0), bas=0.85, coin=0.004)
        accotoir = [(0.262, -0.44), (0.274, -0.455), (0.352, -0.455), (0.38, -0.443), (0.395, -0.415), (0.395, -0.24), (0.383, -0.1), (0.362, 0.06), (0.345, 0.25), (0.335, 0.262), (0.292, 0.262), (0.284, 0.25)]
        k.prism([(s * x, y) for x, y in accotoir][::s], 0.022, (0, 0, 0.5345), m, 0.004, color=nuance(k))
        console = [(0.2905, 0.534), (0.2905, 0.405), (0.303, 0.41), (0.325, 0.44), (0.352, 0.492), (0.378, 0.534)]
        k.add(bm_prism([(s * x, z) for x, z in console][::s], 0.022, 0.003, 1), m, (0, -0.359, 0), (90, 0, 0), nuance(k), grain=1)
        vis += [(Vector((s * x, y, 0.5565)), HAUT) for x, y in ((0.279, -0.4), (0.279, -0.34), (0.315, 0.225))]
        vis += [(Vector((s * 0.29, y, z)), Vector((s, 0, 0))) for y, z in ((-0.39, 0.3), (-0.35, 0.33))]
    for i in range(6):                                        # assise
        y = -0.364 + 0.0775 * i
        p = Vector((0, y, dessus(y))) + pente * (ep / 2 + 0.0005)
        lame(k, p - Vector((0.266, 0, 0)), p + Vector((0.266, 0, 0)), 0.0745, ep, m, up=pente, coin=0.005)
        vis += [(p + Vector((s * 0.246, 0, 0)) + pente * ep / 2 + Vector((0, 0.9578, -0.2873)) * e, pente) for s in (-1, 1) for e in (-0.019, 0.019)]
    lame(k, (-0.266, -0.4285, 0.3685), (0.266, -0.4285, 0.3685), 0.05, ep, m, up=(0, -0.42, 0.91), coin=0.007)          # nez arrondi qui coiffe le bandeau
    k.box((0.532, 0.02, 0.1), (0, -0.4365, 0.253), m, r=0.004, seg=1, color=nuance(k))

    penche = math.radians(24)                                 # dossier en éventail
    pied = Vector((0, 0.078, dessus(0.078) + 0.012))
    d, n = Vector((0, math.sin(penche), math.cos(penche))), Vector((0, -math.cos(penche), math.sin(penche)))
    for i in range(-3, 4):
        a = math.radians(1.62 * i)

        def cote(v: float, s: int, i: int = i, a: float = a) -> tuple:
            w = s * (0.0625 + 0.023 * v / 0.8) / 2
            return 0.0675 * i + v * math.sin(a) + w * math.cos(a), v * math.cos(a) - w * math.sin(a)

        def coupe(s: int) -> float:                           # hauteur où ce bord rencontre l'arrondi du dossier
            bas, haut = 0.4, 0.9
            for _ in range(20):
                v = (bas + haut) / 2
                bas, haut = (v, haut) if math.hypot(cote(v, s)[0], cote(v, s)[1] - 0.355) < 0.445 else (bas, v)
            return bas
        g, dr = coupe(-1), coupe(1)
        (x0, y0), (x1, y1) = cote(dr, 1), cote(g, -1)
        milieu = (x0 + x1) / 2
        haut = [(x0 * 0.88 + x1 * 0.12, y0 * 0.88 + y1 * 0.12 + 0.0012), (milieu, 0.355 + math.sqrt(0.445 ** 2 - milieu ** 2)), (x0 * 0.12 + x1 * 0.88, y0 * 0.12 + y1 * 0.88 + 0.0012)]
        k.add(bm_prism([cote(-0.05, -1), cote(-0.05, 1), cote(dr - 0.01, 1), *haut, cote(g - 0.01, -1)], ep, 0.004, 1), m, pied, (90 - math.degrees(penche), 0, 0), nuance(k, force=0.15), grain=1)
        for v in (0.0, 0.3, 0.62):
            x, y = (cote(v, 1)[0] + cote(v, -1)[0]) / 2, (cote(v, 1)[1] + cote(v, -1)[1]) / 2
            vis.append((pied + Vector((x, 0, 0)) + d * y + n * ep, n))
    for v, demi, large in ((0.0, 0.244, 0.07), (0.298, 0.352, 0.072), (0.62, 0.25, 0.05)):                             # traverses derrière les lattes
        p = pied + d * v - n * 0.0115
        lame(k, p - Vector((demi, 0, 0)), p + Vector((demi, 0, 0)), large, 0.022, m, up=n, coin=0.004)
    semis(k, vis, 0.0052, 0.0013, INOX, 7)
