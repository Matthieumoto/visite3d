"""Tables et chaises : tables basses, bouts de canapé, tables de repas, chaises, banc et tabourets.

Bois : le fil suit toujours la longueur des pièces (`grain`, `k.sweep`). Plateaux : `plateau` et `rond` donnent le chant arrondi et le
dessous en biseau d'une vraie table. Les objets posés viennent de rangements.py (livres, vases, bougies).
"""
import math

from mathutils import Vector

from kit import at_z, bm_lathe, bm_prism, oval, piece, rounded_rect, smooth_path
from pieces.cuisine import bol
from pieces.cuisine_objets import feuille
from pieces.rangements import BOIS, LAQUES, boite, bougie, bouton, cache_pot, dessus, pile, plateau, rangee, roulette, vase
from pieces.salon import BOUCLES, CUIRS, TISSUS, VELOURS, boudin, doux, galette, patine, pied_galbe, pieds, semis

NOYER = [BOIS[1], BOIS[0], BOIS[2], BOIS[3]]
MARBRES = [("blanc", "Marbre blanc", "#f1efeb"), ("vert", "Marbre vert", "#5c7860"), ("rose", "Marbre rosé", "#dcbcae"), ("sable", "Marbre sable", "#e2d2b8")]
PIERRES = [("travertin", "Travertin", "#eadcc4"), ("ivoire", "Ivoire", "#f4eee2"), ("gris", "Gris pierre", "#bdb8b0"), ("terre", "Terre rosée", "#cfa38c")]


# --------------------------------------------------------------------------- éléments communs

def rond(k, r, z, ep, mat, n=52, biseau=0.012, ovale=1.0, grain=0, p=2.0, color=None):
    """Plateau rond (ou ovale : ovale = profondeur / largeur), même chant que `plateau`."""
    c = oval(2, 2 * ovale, n, p)
    rangs = ((biseau, z), (0.0015, z + ep * 0.5), (0, z + ep * 0.6), (0, z + ep - 0.004), (0.0012, z + ep - 0.0012), (0.004, z + ep), (0.007, z + ep))
    return k.loft([at_z(c, zz, k=r - e) for e, zz in rangs], mat, grain=grain, color=color)


def tourne(k, profil, at, mat, seg=28, rot=(0, 0, 0), color=None):
    """Bois tourné : profil [(rayon, z), …], fil du bois dans l'axe."""
    return k.add(bm_lathe(profil, seg), mat, at, rot, color, grain=2)


def cannele(k, r, h, at, mat, n=48, creux=0.006):
    """Tambour cannelé : n demi-ronds verticaux côte à côte."""
    c = []
    for i in range(4 * n):
        a, q = math.tau * i / (4 * n), r - creux + creux * abs(math.cos(math.pi * i / 4)) ** 0.8
        c.append((q * math.cos(a), q * math.sin(a)))
    return k.add(bm_prism(c, h, 0), mat, at, grain=2)


def cercle(r, z, n=40, x=0.0, y=0.0):
    return [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n), z) for i in range(n)]


# --------------------------------------------------------------------------- tables basses

@piece("table_basse_chene", "Table basse en chêne", "table", "coffee_table", variants=BOIS, styles=["scandinave"], tags=["salon", "table basse", "bois", "chêne", "rectangulaire", "tablette"])
def table_basse_chene(k):
    b = "tint_oak"
    plateau(k, 1.1, 0.6, 0.06, 0.373, 0.027, b)
    for s in (-1, 1):
        k.box((0.9, 0.018, 0.05), (0, s * 0.208, 0.325), b, r=0.003)
        k.box((0.018, 0.4, 0.05), (s * 0.452, 0, 0.325), b, r=0.003)
        k.box((0.022, 0.47, 0.018), (s * 0.48, 0, 0.134), b, r=0.003)
    pieds(k, (-0.46, 0.46), (-0.214, 0.214), 0.365, b, r0=0.022, r1=0.0125, ecart=0.036)
    for i in range(8):                                       # tablette à claire-voie
        k.box((0.968, 0.042, 0.011), (0, -0.18 + 0.0514 * i, 0.152), b, r=0.0025, seg=1)
    pile(k, -0.2, 0.0, 0.1635, [(0.3, 0.225, 0.008, "#d9cfc0"), (0.29, 0.21, 0.011, "#7f8f9b"), (0.25, 0.18, 0.024, "#b0674a")], cap=4)
    bol(k, 0.085, (0.3, 0.07, 0.4), "lib_stoneware", color="#f3ede2")
    k.surface(0.4)


@piece("table_basse_ronde", "Table basse ronde cannelée", "table", "coffee_table", variants=BOIS, styles=["scandinave", "classique"], tags=["salon", "table basse", "ronde", "cannelée", "bois", "tambour"])
def table_basse_ronde(k):
    b = "tint_oak"
    k.cyl(0.32, 0.32, 0.02, (0, 0, 0), "lib_plastic_dark", seg=40)
    cannele(k, 0.355, 0.335, (0, 0, 0.018), b, 56)
    rond(k, 0.4, 0.353, 0.027, b, biseau=0.016)
    haut = pile(k, -0.09, 0.07, 0.38, [(0.27, 0.205, 0.024, "#e6dcc6"), (0.23, 0.17, 0.019, "#66735f")], cap=-14)
    bougie(k, (-0.09, 0.07, haut), 0.032, 0.062, "#f1e6d2")
    k.surface(0.38)


@piece("table_basse_gigogne", "Tables gigognes rondes", "table", "coffee_table", variants=NOYER, styles=["scandinave", "industriel"], tags=["salon", "table basse", "gigogne", "ronde", "marbre", "métal", "lot de 2"])
def table_basse_gigogne(k):
    f = "lib_metal_black"
    for x, y, r, h, mat, angles in ((0.12, 0.07, 0.36, 0.42, "tint_oak", (28, 128, 268)), (-0.255, -0.14, 0.25, 0.33, "lib_marble", (60, 180, 300))):
        o = rond(k, r, h - 0.02, 0.02, mat, n=48, biseau=0.006)
        o.location = (x, y, 0)
        o.matrix_world.translation = (x, y, 0)
        k.tube(cercle(r * 0.86, h - 0.026, 36, x, y), 0.006, f, seg=8, closed=True)
        for a in angles:
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            k.tube([(x + c * r * 0.86, y + s * r * 0.86, h - 0.024), (x + c * r * 0.93, y + s * r * 0.93, 0.006)], 0.0065, f, seg=8)
            k.sphere(0.0085, (x + c * r * 0.932, y + s * r * 0.932, 0), f, sub=1)
        k.surface(h)
    k.tube(cercle(0.25 * 0.905, 0.12, 32, -0.255, -0.14), 0.0045, f, seg=6, closed=True)
    vase(k, (-0.31, -0.1, 0.33), 0.15, "boule", "lib_stoneware", "#d8cbb6", seg=32, fin=0.06)


@piece("table_basse_verre", "Table basse verre et bois", "table", "coffee_table", variants=NOYER, styles=["scandinave", "classique"], tags=["salon", "table basse", "verre", "bois cintré", "légère"])
def table_basse_verre(k):
    for s, dz in ((1, 0), (-1, -0.0015)):                    # deux arches de bois cintré croisées
        demi = [(0.45, 0.2, 0), (0.425, 0.189, 0.12), (0.36, 0.16, 0.255), (0.23, 0.102, 0.325), (0.1, 0.044, 0.34)]
        pts = [(-x, -y * s, z + dz) for x, y, z in demi] + [(0, 0, 0.342 + dz)] + [(x, y * s, z + dz) for x, y, z in reversed(demi)]
        k.sweep(pts, (0.058, 0.03), "tint_oak", scale=[(0.62, 0.8), (0.8, 0.9), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (1, 1), (0.8, 0.9), (0.62, 0.8)], corner=0.011, tip=0.005, smooth=0.05)
        for q in (-1, 1):
            k.cyl(0.011, 0.011, 0.013, (q * 0.2, q * s * 0.089, 0.3525), "lib_plastic", seg=12)
    k.add(bm_prism(rounded_rect(1.12, 0.64, 0.3, 14), 0.012, 0.003, 2), "lib_glass", (0, 0, 0.3655))
    bol(k, 0.1, (0.25, 0.03, 0.3778), "lib_stoneware", color="#f0e9dc", seg=34)
    k.surface(0.378)


@piece("table_basse_galet", "Table basse galet", "table", "coffee_table", variants=PIERRES, tags=["salon", "table basse", "pierre", "travertin", "organique", "forme libre"])
def table_basse_galet(k):
    m, n = "tint_travertine", 72
    forme = []
    for i in range(n):
        a = math.tau * i / n
        q = 1 + 0.075 * math.cos(2 * a + 0.7) + 0.055 * math.cos(3 * a - 0.8) + 0.02 * math.cos(5 * a)
        forme.append((0.485 * q * math.cos(a), 0.315 * q * math.sin(a)))
    k.loft([at_z(forme, z, k=q) for q, z in ((0.9, 0.3), (0.965, 0.303), (0.99, 0.312), (1, 0.326), (0.99, 0.34), (0.965, 0.349), (0.925, 0.352), (0.905, 0.352))], m, soft=True, grain=0)
    for x, y, r in ((-0.255, 0.075, 0.088), (0.265, 0.09, 0.095), (0.03, -0.15, 0.08)):
        k.loft([at_z(oval(2 * r * q, 1.8 * r * q, 32, 2.3), z, x, y) for q, z in ((0.93, 0), (0.99, 0.004), (1, 0.014), (0.95, 0.15), (0.98, 0.301))], m, soft=True)      # veines enroulées autour du pied
    k.surface(0.352)


@piece("table_basse_coffre", "Table basse coffre", "table", "coffee_table", variants=NOYER, styles=["industriel", "classique"], tags=["salon", "table basse", "coffre", "rangement", "bois", "ferrures", "malle"])
def table_basse_coffre(k):
    b, f, w, d = "tint_oak", "lib_metal_black", 1.0, 0.54
    k.box((w - 0.03, d - 0.03, 0.33), (0, 0, 0.04), "lib_plastic_dark", r=0)
    for i in range(3):
        z = 0.04 + 0.1105 * i
        for s in (-1, 1):
            k.box((w, 0.018, 0.108), (0, s * (d / 2 - 0.009), z), b, r=0.0025, seg=1)
            k.box((0.018, d - 0.038, 0.108), (s * (w / 2 - 0.009), 0, z), b, r=0.0025, seg=1)
    for i in range(4):
        k.box((w + 0.022, 0.1375, 0.024), (0, -0.2115 + 0.141 * i, 0.3765), b, r=0.003)
    clous = []
    for s in (-1, 1):
        k.box((w + 0.026, 0.004, 0.03), (0, s * 0.2835, 0.369), f, r=0.001, seg=1)
        k.box((0.004, d + 0.022, 0.03), (s * 0.513, 0, 0.369), f, r=0.001, seg=1)
        for t in (-1, 1):                                    # cornières d'angle et bandes, cloutées
            k.box((0.05, 0.003, 0.327), (s * (w / 2 - 0.0235), t * (d / 2 + 0.001), 0.04), f, r=0.0008, seg=1)
            k.box((0.003, 0.05, 0.327), (s * (w / 2 + 0.001), t * (d / 2 - 0.0235), 0.04), f, r=0.0008, seg=1)
            clous += [(Vector((s * (w / 2 - 0.022), t * (d / 2 + 0.0025), z)), Vector((0, t, 0))) for z in (0.065, 0.15, 0.255, 0.34)]
            clous += [(Vector((s * (w / 2 + 0.0025), t * (d / 2 - 0.022), z)), Vector((s, 0, 0))) for z in (0.065, 0.15, 0.255, 0.34)]
            k.box((0.034, 0.003, 0.327), (s * 0.27, t * (d / 2 + 0.001), 0.04), f, r=0.0008, seg=1)
            clous += [(Vector((s * 0.27, t * (d / 2 + 0.0025), z)), Vector((0, t, 0))) for z in (0.065, 0.2, 0.34)]
            k.box((0.05, 0.05, 0.042), (s * 0.45, t * 0.22, 0), b, r=0.004)
        k.box((0.034, d + 0.028, 0.0025), (s * 0.27, 0, 0.4), f, r=0.0008, seg=1)
        clous += [(Vector((s * 0.27, y, 0.4022)), Vector((0, 0, 1))) for y in (-0.24, -0.08, 0.08, 0.24)]
        for y in (-0.075, 0.075):                            # poignées de cuir
            k.box((0.004, 0.035, 0.05), (s * 0.5015, y, 0.2), f, r=0.001, seg=1)
        k.sweep([(s * 0.505, -0.075, 0.228), (s * 0.535, -0.045, 0.2), (s * 0.54, 0, 0.19), (s * 0.535, 0.045, 0.2), (s * 0.505, 0.075, 0.228)], (0.012, 0.024), "lib_leather", smooth=0.03, corner=0.004)
    k.box((0.062, 0.004, 0.075), (0, -d / 2 - 0.0015, 0.285), "lib_brass", r=0.0015, seg=1)
    k.tube([(0.018 * math.cos(math.tau * i / 18), -d / 2 - 0.0085, 0.305 + 0.02 * math.sin(math.tau * i / 18)) for i in range(18)], 0.0035, "lib_brass", seg=6, closed=True)
    semis(k, clous, 0.0065, 0.004, "lib_steel", 7)
    k.surface(0.4025)


@piece("table_basse_roulettes", "Table basse sur roulettes", "table", "coffee_table", variants=[BOIS[0], BOIS[1], BOIS[2]], styles=["industriel"], tags=["salon", "table basse", "roulettes", "industriel", "métal", "plateau épais", "atelier"])
def table_basse_roulettes(k):
    b, f = "tint_oak", "lib_metal_black"
    tons = ("#ffffff", "#ece3d6", "#f7f1e8", "#e2d7c8", "#f2ebdf", "#ffffff")
    for i in range(4):
        k.box((1.084, 0.1435, 0.045), (0, -0.2175 + 0.145 * i, 0.315), b, r=0.004, color=tons[i])
    for i in range(5):
        k.box((1.0, 0.1, 0.022), (0, -0.206 + 0.103 * i, 0.135), b, r=0.003, seg=1, color=tons[5 - i])
    for s in (-1, 1):
        k.box((1.1, 0.006, 0.05), (0, s * 0.297, 0.3085), f, r=0.0012, seg=1)
        k.box((0.006, 0.588, 0.05), (s * 0.547, 0, 0.3085), f, r=0.0012, seg=1)
        k.box((1.05, 0.032, 0.004), (0, s * 0.28, 0.3105), f, r=0, seg=1)
        k.box((1.05, 0.005, 0.032), (0, s * 0.266, 0.118), f, r=0.001, seg=1)
        k.box((0.005, 0.53, 0.032), (s * 0.525, 0, 0.118), f, r=0.001, seg=1)
        for t in (-1, 1):
            x, y = s * 0.515, t * 0.258
            k.box((0.034, 0.034, 0.2), (x, y, 0.114), f, r=0.0025, seg=1)
            roulette(k, x - s * 0.03, y - t * 0.03, 0.119, r=0.05, large=0.03, cap=0 if s < 0 else 34 * t, chape=f, bande="lib_zinc")
    pts = [(Vector((s * x, t * 0.3, 0.3335)), Vector((0, t, 0))) for s in (-1, 1) for t in (-1, 1) for x in (0.52, 0.26)] + [(Vector((s * 0.55, y, 0.3335)), Vector((s, 0, 0))) for s in (-1, 1) for y in (-0.255, 0.255)]
    semis(k, pts, 0.009, 0.006, "lib_zinc", 6)
    pile(k, 0.3, 0.02, 0.36, [(0.32, 0.24, 0.026, "#2f3b45"), (0.27, 0.2, 0.02, "#c7a05c")], cap=12)
    pile(k, -0.28, 0, 0.157, [(0.3, 0.22, 0.01, "#a7b3bc"), (0.3, 0.22, 0.008, "#efe8da"), (0.28, 0.21, 0.012, "#b0674a")], cap=-5)
    k.surface(0.36)


@piece("table_basse_classique", "Table basse à pieds galbés", "table", "coffee_table", variants=NOYER, styles=["classique"], tags=["salon", "table basse", "classique", "pieds galbés", "tiroir", "merisier"])
def table_basse_classique(k):
    b = "tint_oak"
    k.loft([at_z(rounded_rect(1.1 - 2 * e, 0.6 - 2 * e, 0.045 - e, 5), z) for e, z in ((0.026, 0.392), (0.024, 0.397), (0.012, 0.402), (0.006, 0.408), (0.0055, 0.4105), (0.001, 0.412), (0, 0.416), (0.0015, 0.4195), (0.006, 0.421))], b, grain=0)

    def feston(demi, z1):                                    # ceinture chantournée : (x, z)
        bas = [(-demi + 2 * demi * i / 28) for i in range(29)]
        return [(x, 0.33 - 0.03 * abs(x / demi) ** 7 - 0.02 * math.exp(-(x / (0.3 * demi)) ** 2)) for x in bas] + [(demi, z1), (-demi, z1)]
    for s in (-1, 1):
        k.add(bm_prism(feston(0.475, 0.3925), 0.02, 0.003, 1), b, (0, s * 0.236 + 0.01, 0), (90, 0, 0), grain=0)
        k.add(bm_prism(feston(0.215, 0.3925), 0.02, 0.003, 1), b, (s * 0.478 - 0.01, 0, 0), (90, 0, 90), grain=0)
        for t in (-1, 1):
            pied_galbe(k, s * 0.474, t * 0.228, 0.392, b, math.degrees(math.atan2(t, s)), r=0.031, galbe=0.05)
    k.front(0.36, 0.05, (0, -0.2485, 0.336), b, t=0.006, frame=0.007, depth=0.002, r=0.001)
    for s in (-1, 1):
        bouton(k, (s * 0.1, -0.2475, 0.361), r=0.0105)
    k.surface(0.421)


# --------------------------------------------------------------------------- bouts de canapé

@piece("bout_canape_rond", "Bout de canapé en bois tourné", "table", "side_table", variants=BOIS, styles=["classique", "scandinave"], tags=["salon", "chambre", "bout de canapé", "rond", "bois tourné", "appoint"])
def bout_canape_rond(k):
    b = "tint_oak"
    boules = []
    for z, r, h in ((0.055, 0.047, 0.11), (0.165, 0.038, 0.08), (0.245, 0.056, 0.13), (0.375, 0.036, 0.075)):
        boules += [(0.017 + (r - 0.017) * math.sin(math.pi * i / 11) ** 0.75, z + h * i / 11) for i in range(1, 11)] + [(0.016, z + h)]
    tourne(k, [(0, 0), (0.138, 0), (0.144, 0.005), (0.144, 0.014), (0.137, 0.021), (0.09, 0.026), (0.045, 0.033), (0.02, 0.044), (0.016, 0.055), *boules, (0.03, 0.458), (0.075, 0.47), (0.12, 0.478), (0, 0.478)], (0, 0, 0), b, 30)
    k.add(bm_lathe([(0, 0.477), (0.18, 0.477), (0.203, 0.484), (0.21, 0.495), (0.21, 0.51), (0.2065, 0.514), (0.201, 0.512), (0.198, 0.501), (0, 0.5)], 44), b, grain=0)
    k.surface(0.501)


@piece("bout_canape_c", "Bout de canapé en C", "table", "side_table", variants=NOYER, styles=["industriel", "scandinave"], tags=["salon", "bout de canapé", "métal", "se glisse sous le canapé", "ordinateur", "porte-revues"])
def bout_canape_c(k):
    f, t = "lib_metal_black", 0.018
    for y in (-0.125, 0.125):
        k.box((0.42, t, t), (0, y, 0), f, r=0.0025, seg=1)
        k.box((t, t, 0.572), (0.201, y, 0.009), f, r=0.0025, seg=1)
        k.box((0.4, t, t), (0.01, y, 0.572), f, r=0.0025, seg=1)
        k.box((0.09, 0.006, 0.014), (0.15, y, 0.382), f, r=0.001, seg=1)
    for x, z in ((0.201, 0), (-0.201, 0), (0.201, 0.572)):
        k.box((t, 0.24, t), (x, 0, z), f, r=0.0025, seg=1)
    plateau(k, 0.46, 0.3, 0.035, 0.59, 0.02, "tint_oak", biseau=0.006)
    for x in (0.107, 0.197):                                 # porte-revues : poche de cuir entre deux tringles
        k.tube([(x, -0.125, 0.389), (x, 0.125, 0.389)], 0.0055, f, seg=8)
    poche = smooth_path([(0.107, 0, 0.395), (0.101, 0, 0.36), (0.108, 0, 0.28), (0.13, 0, 0.225), (0.152, 0, 0.212), (0.174, 0, 0.225), (0.194, 0, 0.28), (0.19, 0, 0.36), (0.19, 0, 0.395)], 0.03)
    k.sheet([[(p.x, y, p.z + 0.003 * math.sin(9 * y + p.x * 40)) for y in (-0.105, -0.05, 0, 0.05, 0.105)] for p in poche], "lib_leather", thick=0.0025, soft=True)
    for i, c in enumerate(("#e6dcc6", "#59697a", "#c7a05c")):
        k.box((0.005, 0.19, 0.24), (0.138 + 0.011 * i, 0.004 * i, 0.226 + 0.004 * i), "lib_paper", r=0, rot=(0, 5 - 4 * i, 0), color=c)
    k.surface(0.61)


def bac(k, w, d, h, z, mat, coin=0.03, ep=0.0025):
    """Bac de tôle à fond plat et bord roulé."""
    k.loft([at_z(rounded_rect(w - 2 * e, d - 2 * e, coin - e, 4), zz) for e, zz in ((0.004, z), (0, z + 0.004), (0, z + h), (ep, z + h), (ep, z + 0.006), (0.007, z + 0.003))], mat)
    k.tube([(x, y, z + h) for x, y in rounded_rect(w - ep, d - ep, coin, 4)], 0.004, mat, seg=6, closed=True)


@piece("desserte_roulettes", "Desserte à trois niveaux", "table", "side_table", variants=[LAQUES[1], LAQUES[0], ("noir", "Noir", "#2f3133"), ("terracotta", "Terracotta", "#b9704f")], styles=["industriel", "scandinave"],
       tags=["salon", "cuisine", "bureau", "desserte", "roulettes", "métal", "rangement"], budget=7000)
def desserte_roulettes(k):
    m, w, d = "tint_lacquer", 0.44, 0.33
    for s in (-1, 1):
        for t in (-1, 1):
            roulette(k, s * (w / 2 - 0.004), t * (d / 2 - 0.035), 0.076, r=0.028, large=0.018, cap=25 * s * t, bande="lib_metal_black")
        x = s * (w / 2 + 0.006)                              # montants cintrés en arceau : la poignée est au bout
        k.tube(coudes([(x, -d / 2 + 0.035, 0.07), (x, -d / 2 + 0.035, 0.775), (x, d / 2 - 0.035, 0.775), (x, d / 2 - 0.035, 0.07)], 0.07, 7), 0.0085, m, seg=9)
    for z in (0.1, 0.385, 0.665):
        bac(k, w, d, 0.07 if z < 0.6 else 0.055, z, m)
    haut = pile(k, 0.08, 0.02, 0.669, [(0.24, 0.17, 0.022, "#e6dcc6"), (0.21, 0.15, 0.017, "#59697a")], cap=8)
    bougie(k, (0.09, 0.03, haut), 0.027, 0.055)
    cache_pot(k, (-0.13, 0.02, 0.668), 0.058, 0.1, "lib_stoneware", "#f0e9dd")
    for i in range(11):
        a = 137.5 * i
        feuille(k, (-0.13 + 0.012 * math.cos(math.radians(a)), 0.02 + 0.012 * math.sin(math.radians(a)), 0.755), a, 82 - 4.5 * i, 0.15 - 0.004 * i, 0.034, "lib_leaf", n=3, tombe=0.9)
    fin = rangee(k, -0.19, 0.07, -0.12, 0.389, 0.225, prof=0.16, penche=1)
    vase(k, (max(0.135, fin + 0.05), -0.02, 0.389), 0.17, "jarre", "lib_stoneware", "#c98f6c", fin=0.08)
    boite(k, (-0.1, 0, 0.104), 0.2, 0.27, 0.13, "#d9c9ad")
    boite(k, (0.112, 0, 0.104), 0.19, 0.27, 0.11, "#efe6d6")
    k.surface(0.67)


@piece("sellette", "Sellette porte-plante", "table", "side_table", variants=BOIS, styles=["scandinave", "classique"], tags=["salon", "entrée", "sellette", "support de plante", "haut", "bois"])
def sellette(k):
    b = "tint_oak"
    k.add(bm_lathe([(0, 0.726), (0.125, 0.726), (0.146, 0.733), (0.15, 0.742), (0.15, 0.757), (0.1465, 0.761), (0.142, 0.758), (0.1395, 0.748), (0, 0.747)], 40), b, grain=0)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.sweep([(c * 0.158, s * 0.158, 0), (c * 0.118, s * 0.118, 0.3), (c * 0.1, s * 0.1, 0.56), (c * 0.108, s * 0.108, 0.728)], (0.024, 0.024), b, up=(c, s, 0), scale=[(0.72, 0.72), (1, 1), (1.05, 1.05), (0.95, 0.95)], corner=0.009, smooth=0.055)
    rond(k, 0.118, 0.262, 0.016, b, n=36, biseau=0.004)
    laiton = "lib_brass"                                     # petit arrosoir sur la tablette
    k.lathe([(0, 0.001), (0.043, 0.001), (0.0465, 0.004), (0.045, 0.05), (0.038, 0.085), (0.03, 0.1), (0.0305, 0.103), (0.0285, 0.103), (0.036, 0.085), (0, 0.08)], (0.012, 0.012, 0.278), laiton, 24)
    k.taper([(-0.03, 0.012, 0.3), (-0.07, 0.012, 0.335), (-0.095, 0.012, 0.385), (-0.115, 0.012, 0.392)], 0.0085, 0.0035, laiton, 0.008, 9)
    k.tube([(0.0455, 0.012, 0.367), (0.06, 0.012, 0.386), (0.079, 0.012, 0.386), (0.088, 0.012, 0.363), (0.08, 0.012, 0.325), (0.057, 0.012, 0.301)], 0.0036, laiton, seg=7, smooth=0.007)
    k.surface(0.748)


# --------------------------------------------------------------------------- tables de repas

REPAS = ["salle à manger", "séjour", "cuisine", "table", "repas"]
BALUSTRE = [(0, 0), (0.017, 0), (0.0235, 0.008), (0.0255, 0.028), (0.0205, 0.044), (0.0165, 0.052), (0.0215, 0.058), (0.0215, 0.066), (0.0165, 0.072), (0.0185, 0.13), (0.0235, 0.25), (0.0305, 0.37),
            (0.0335, 0.43), (0.031, 0.465), (0.0225, 0.487), (0.02, 0.493), (0.0295, 0.5), (0.0295, 0.509), (0.021, 0.516), (0.024, 0.528), (0.0335, 0.543), (0.0345, 0.553), (0.028, 0.566), (0, 0.566)]


@piece("table_chene_160", "Table en chêne", "table", "dining_table", variants=BOIS, styles=["scandinave"], tags=[*REPAS, "6 personnes", "pieds fuselés", "chêne"])
def table_chene_160(k):
    b = "tint_oak"
    plateau(k, 1.6, 0.85, 0.11, 0.722, 0.028, b, biseau=0.02, n=8)
    for s in (-1, 1):
        k.box((1.2, 0.02, 0.07), (0, s * 0.268, 0.653), b, r=0.002, seg=1, grain=0)
        k.box((0.02, 0.5, 0.07), (s * 0.625, 0, 0.653), b, r=0.002, seg=1, grain=1)
        for t in (-1, 1):
            k.tube([(s * 0.687, t * 0.33, 0), (s * 0.687, t * 0.33, 0.005), (s * 0.625, t * 0.268, 0.7225)], [0.0145, 0.017, 0.031], b, seg=18)
    k.surface(0.75)


@piece("table_metal_180", "Table bois et acier", "table", "dining_table", variants=[BOIS[0], BOIS[1], BOIS[2]], styles=["industriel"], tags=[*REPAS, "8 personnes", "acier", "pieds trapèze", "plateau épais"])
def table_metal_180(k):
    b, f = "tint_oak", "lib_metal_black"
    for i, ton in enumerate(("#ffffff", "#ece3d6", "#f7f1e8", "#e2d7c8", "#f2ebdf")):
        k.box((1.662, 0.1785, 0.04), (0, -0.36 + 0.18 * i, 0.71), b, r=0.0035, color=ton, grain=0)
    for s in (-1, 1):
        k.box((0.067, 0.9, 0.04), (s * 0.8665, 0, 0.71), b, r=0.0035, color="#efe6d8", grain=1)      # emboîture
        k.holes([(-0.37, 0), (0.37, 0), (0.29, 0.7045), (-0.29, 0.7045)], [[(-0.343, 0.024), (0.343, 0.024), (0.2685, 0.6805), (-0.2685, 0.6805)]], 0.07, (s * 0.6 - 0.035, 0, 0), f, r=0.002, rot=(90, 0, 90))
        k.box((0.13, 0.56, 0.005), (s * 0.6, 0, 0.7047), f, r=0.001, seg=1)
    k.box((1.14, 0.05, 0.025), (0, 0, 0.68), f, r=0.002, seg=1)
    k.surface(0.75)


@piece("table_ronde_110", "Table ronde à pied central", "table", "dining_table", variants=NOYER, styles=["scandinave", "classique"], tags=[*REPAS, "ronde", "4 personnes", "pied central", "bois cintré"])
def table_ronde_110(k):
    b = "tint_oak"
    rond(k, 0.55, 0.722, 0.028, b, n=64, biseau=0.026)
    k.cyl(0.19, 0.2, 0.02, (0, 0, 0.7025), b, seg=40)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.sweep([(c * r, s * r, z) for r, z in ((0.135, 0.704), (0.084, 0.62), (0.053, 0.48), (0.051, 0.32), (0.076, 0.175), (0.15, 0.07), (0.26, 0.03), (0.365, 0.0128))], (0.092, 0.034), b, up=(c * 0.9, s * 0.9, 0.42),
                scale=[(1.3, 0.9), (1.05, 1), (0.92, 1), (0.92, 1), (0.96, 1), (0.96, 1), (0.82, 0.95), (0.62, 0.7)], corner=0.01, smooth=0.03, tip=0.004)
    k.surface(0.75)


@piece("table_tulipe_ovale", "Table ovale en marbre", "table", "dining_table", variants=MARBRES, styles=["classique", "scandinave"], tags=[*REPAS, "ovale", "marbre", "pied tulipe", "6 personnes"])
def table_tulipe_ovale(k):
    rond(k, 0.8, 0.728, 0.022, "tint_marble", n=76, biseau=0.05, ovale=0.6, p=2.2)
    pied = ((0.285, 0), (0.29, 0.005), (0.287, 0.011), (0.25, 0.018), (0.17, 0.034), (0.105, 0.068), (0.068, 0.13), (0.052, 0.23), (0.047, 0.36), (0.052, 0.48), (0.07, 0.58), (0.105, 0.655), (0.16, 0.702), (0.2, 0.7175), (0.205, 0.7275))
    k.loft([at_z(oval(2.5 * p.x, 1.8 * p.x, 48), p.y) for p in smooth_path([(r, z, 0) for r, z in pied], 0.032)], "lib_lacquer", soft=True)
    k.surface(0.75)


@piece("table_classique_160", "Table à pieds tournés", "table", "dining_table", variants=NOYER, styles=["classique"], tags=[*REPAS, "6 personnes", "pieds tournés", "tiroir", "campagne"])
def table_classique_160(k):
    b = "tint_oak"
    dessus(k, 1.6, 0.9, 0.7215, b, coin=0.03)
    for s in (-1, 1):
        k.box((1.336, 0.022, 0.097), (0, s * 0.3755, 0.625), b, r=0.002, seg=1, grain=0)
        k.box((0.022, 0.636, 0.097), (s * 0.7255, 0, 0.625), b, r=0.002, seg=1, grain=1)
        k.box((1.336, 0.006, 0.009), (0, s * 0.389, 0.631), b, r=0.002, seg=1, grain=0)
        k.box((0.006, 0.636, 0.009), (s * 0.739, 0, 0.631), b, r=0.002, seg=1, grain=1)
        for t in (-1, 1):
            k.box((0.075, 0.075, 0.157), (s * 0.705, t * 0.355, 0.5648), b, r=0.004, grain=2)
            tourne(k, BALUSTRE, (s * 0.705, t * 0.355, 0), b, 22)
    k.front(0.46, 0.066, (0, -0.392, 0.647), b, t=0.006, r=0.0015)
    bouton(k, (0, -0.392, 0.68), r=0.0125)
    k.surface(0.7505)


@piece("table_bistrot_70", "Table bistrot en marbre", "table", "dining_table", variants=MARBRES, styles=["classique", "industriel"], tags=[*REPAS, "ronde", "2 personnes", "marbre", "fonte", "laiton", "bistrot"])
def table_bistrot_70(k):
    f = "lib_metal_black"
    rond(k, 0.3435, 0.722, 0.021, "tint_marble", n=52, biseau=0.004)
    k.lathe([(0.342, 0.7215), (0.3492, 0.7215), (0.35, 0.7225), (0.35, 0.7425), (0.3492, 0.7435), (0.342, 0.7435)], (0, 0, 0), "lib_brass", 52)
    k.lathe([(0, 0.118), (0.034, 0.118), (0.045, 0.128), (0.046, 0.14), (0.034, 0.152), (0.027, 0.16), (0.032, 0.168), (0.032, 0.176), (0.024, 0.186), (0.0215, 0.3), (0.019, 0.5), (0.021, 0.56), (0.031, 0.57), (0.031, 0.58),
             (0.022, 0.592), (0.026, 0.64), (0.046, 0.688), (0.1, 0.708), (0.17, 0.714), (0.17, 0.7218), (0, 0.7218)], (0, 0, 0), f, 20)
    for a in (45, 135, 225, 315):                            # patins de fonte en volute
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.sweep([(c * r, s * r, z) for r, z in ((0.03, 0.13), (0.075, 0.152), (0.13, 0.138), (0.185, 0.088), (0.232, 0.036), (0.29, 0.012))], (0.028, 0.026), f, scale=[(1.1, 1.3), (1, 1.15), (0.92, 1), (0.85, 0.85), (0.85, 0.8), (0.9, 0.5)], corner=0.009, smooth=0.016)
        k.cyl(0.022, 0.02, 0.021, (c * 0.284, s * 0.284, 0), f, seg=16, bevel=0.005)
        volute = ((0.034, 0.123), (0.046, 0.1), (0.066, 0.082), (0.092, 0.075), (0.117, 0.081), (0.132, 0.097), (0.134, 0.114), (0.122, 0.1255), (0.108, 0.121), (0.101, 0.109), (0.107, 0.0985), (0.1165, 0.101))
        k.tube([(c * r, s * r, z) for r, z in volute], 0.0055, f, seg=6, smooth=0.0095)      # du fût au dessous du patin
    k.surface(0.743)


# --------------------------------------------------------------------------- chaises, banc et tabourets

CHAISE = ["salle à manger", "séjour", "cuisine", "chaise"]
COQUES = [("blanc", "Blanc", "#f0eee8"), ("sauge", "Vert sauge", "#9aab90"), ("moutarde", "Moutarde", "#cf9f3f"), ("ardoise", "Gris ardoise", "#4b5258")]
METAUX = [("noir", "Noir mat", "#2b2c2e"), ("acier", "Gris acier", "#9aa0a3"), ("brique", "Rouge brique", "#9c4334"), ("sauge", "Vert sauge", "#8fa189")]
MEDAILLON = [TISSUS[0], ("bleu", "Bleu gris", "#7f92a0"), ("rose", "Rose poudré", "#cfa79c"), TISSUS[2]]


def coudes(points, r, n=5):
    """Ligne brisée dont les angles sont cintrés au rayon r : un tube plié."""
    P = [Vector(p) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b
        d = min(r / math.tan(u.angle(v) / 2), u.length * 0.49, v.length * 0.49)
        p, q = b + u.normalized() * d, b + v.normalized() * d
        out += [p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t for t in (i / n for i in range(n + 1))]
    return [*out, P[-1]]


def miroir(demi):
    """Ligne symétrique : la moitié gauche, du bout jusqu'à l'axe (dernier point sur x = 0)."""
    return list(demi) + [(-x, y, z) for x, y, z in list(demi)[-2::-1]]


def decoupe(contour, pas):
    """Contour fermé recoupé tous les `pas`, pour pouvoir le cintrer ou le galber ensuite."""
    out = []
    for (x0, y0), (x1, y1) in zip(contour, contour[1:] + contour[:1]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / pas))
        out += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    return out


def cintre(o, fn):
    """Galbe une pièce : fn(x, y, z) -> (x, y, z), dans le repère de la pièce avant `at` et `rot`."""
    for v in o.data.vertices:
        v.co = fn(*v.co)
    o.data.update()
    return o


def lisse(lignes, n):
    """Tableau de valeurs (une ligne par étape) adouci : n lignes par intervalle, qui passent par les lignes d'origine."""
    out, fin = [], len(lignes) - 1
    for i in range(fin):
        a, b, c, d = lignes[max(0, i - 1)], lignes[i], lignes[i + 1], lignes[min(fin, i + 2)]
        for t in (j / n for j in range(n)):
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    return [*out, lignes[-1]]


def arc(rx, ry, debut, fin, n):
    """Arc vu de dessus, de `debut` à `fin` (degrés) : n pas réguliers, resserrés aux deux bouts pour que `boudin` s'y arrondisse bien."""
    angles = [debut + e for e in (0, 1.2, 3.2, 6.5)] + [debut + 11 + (fin - debut - 22) * i / n for i in range(n + 1)] + [fin - e for e in (6.5, 3.2, 1.2, 0)]
    return [Vector((rx * math.cos(math.radians(a)), ry * math.sin(math.radians(a)), 0)) for a in angles]


def corde(k, coins, z, mat="lib_paper_cord", color=None):
    """Assise en corde tressée « en enveloppe » : quatre pans qui plongent vers le centre, brins perpendiculaires à leur traverse. coins = 4 (x, y), sens trigo."""
    C = [Vector(c) for c in coins]
    centre = sum(C, Vector((0, 0))) / 4
    for a, b in zip(C, C[1:] + C[:1]):
        d = (b - a).normalized()
        n = Vector((d.y, -d.x))
        rangs = []
        for t, e, dz in ((0, -0.012, -0.034), (0, 0.008, -0.03), (0, 0.0135, -0.016), (0, 0.007, -0.003), (0.06, 0, 0), (0.3, 0, -0.004), (0.62, 0, -0.01), (0.9985, 0, -0.014)):
            g, h = a.lerp(centre, t) + n * e, b.lerp(centre, t) + n * e
            rangs.append([(*g.lerp(h, i / 4), z + dz) for i in range(5)])
        o = k.sheet(rangs, mat, soft=True, color=color)
        uv = o.data.uv_layers.active.data
        for boucle in o.data.loops:                          # brins tous parallèles dans un même pan
            p = o.data.vertices[boucle.vertex_index].co.xy
            uv[boucle.index].uv = (p.dot(d), p.dot(n))


@piece("chaise_bois_courbe", "Chaise en bois courbé", "seating", "chair", variants=BOIS, styles=["scandinave"], tags=[*CHAISE, "bois", "corde tressée", "dossier cintré"])
def chaise_bois_courbe(k):
    b = "tint_oak"
    for s in (-1, 1):
        k.tube([(s * 0.226, -0.21, 0), (s * 0.217, -0.203, 0.1), (s * 0.2, -0.19, 0.34), (s * 0.196, -0.187, 0.463)], [0.0125, 0.0155, 0.0185, 0.0165], b, seg=12)
        k.sweep([(s * 0.2, 0.268, 0), (s * 0.186, 0.216, 0.22), (s * 0.178, 0.196, 0.43), (s * 0.184, 0.212, 0.6), (s * 0.196, 0.237, 0.762)], (0.03, 0.034), b, up=(0, 1, 0), scale=[(0.75, 0.75), (0.95, 0.95), (1.05, 1.05), (0.9, 0.9), (0.62, 0.62)], corner=0.0135, smooth=0.06)
        k.tube([(s * 0.208, -0.196, 0.25), (s * 0.186, 0.214, 0.235)], 0.0095, b, seg=9)
    k.tube([(-0.206, -0.194, 0.3), (0.206, -0.194, 0.3)], 0.0095, b, seg=9)
    corde(k, [(-0.205, -0.196), (0.205, -0.196), (0.178, 0.196), (-0.178, 0.196)], 0.455)
    for w, y, z, h, d in ((0.24, 0.198, 0.752, 0.082, 0.078), (0.186, 0.212, 0.6, 0.044, 0.03)):   # traverses cintrées du dossier
        k.sweep([(-w, y, z - 0.006), (-w * 0.56, y + d * 0.7, z + 0.004), (0, y + d, z + 0.008), (w * 0.56, y + d * 0.7, z + 0.004), (w, y, z - 0.006)], (0.018, h), b, up=(0, 0.2, 0.98),
                scale=[(0.75, 0.62), (1, 0.95), (1, 1.06), (1, 0.95), (0.75, 0.62)], corner=0.0078, tip=0.005, smooth=0.04)


@piece("chaise_cannage", "Chaise en cannage et acier", "seating", "chair", variants=[BOIS[0], BOIS[2], BOIS[1]], styles=["scandinave", "industriel", "classique"], tags=[*CHAISE, "cannage", "tube d'acier", "porte-à-faux", "bois"])
def chaise_cannage(k):
    b, t = "tint_oak", "lib_chrome"
    g = [(-0.207, 0.262, 0.79), (-0.207, 0.2, 0.43), (-0.207, -0.24, 0.428), (-0.207, -0.262, 0.0125), (-0.207, 0.24, 0.0125)]
    k.tube(coudes(g + [(-x, y, z) for x, y, z in g[::-1]], 0.075, 6), 0.0125, t, seg=10)
    k.tube([(-0.205, 0.13, 0.428), (0.205, 0.13, 0.428)], 0.009, t, seg=8)
    k.holes(rounded_rect(0.46, 0.44, 0.065, 5), [rounded_rect(0.36, 0.34, 0.028, 3)], 0.027, (0, -0.02, 0.4415), b, r=0.007, seg=2)
    k.box((0.364, 0.344, 0.004), (0, -0.02, 0.459), "lib_cane", r=0)

    def galbe(x, y, z):                                      # bords du dossier vers l'avant
        return x, y, z + 0.66 * x * x
    pose = {"at": (0, 0.26, 0.685), "rot": (80.4, 0, 0)}
    cintre(k.holes(decoupe(rounded_rect(0.46, 0.3, 0.06, 5), 0.045), [decoupe(rounded_rect(0.37, 0.21, 0.024, 3), 0.045)], 0.024, pose["at"], b, r=0.0065, seg=2, rot=pose["rot"]), galbe)
    cintre(k.sheet([[(-0.189 + 0.0378 * i, y, 0.0135) for i in range(11)] for y in (-0.108, 0.108)], "lib_cane", thick=0.0035, **pose), galbe)
    semis(k, [(Vector((s * 0.207, 0.2075 + 0.169 * (z - 0.685), z)), Vector((s * 0.27, -0.95, 0.16)).normalized()) for s in (-1, 1) for z in (0.6, 0.76)], 0.006, 0.0025, t, 8)


@piece("chaise_coque", "Chaise coque et pieds bois", "seating", "chair", variants=COQUES, styles=["scandinave"], tags=[*CHAISE, "bureau", "coque", "moulée", "pieds bois", "légère"])
def chaise_coque(k):
    m, b, f = "tint_plastic", "lib_oak", "lib_metal_black"
    # une ligne par étape, du bord avant au haut du dossier : (y, z, demi-largeur, relevé des bords)
    axe = lisse(((-0.224, 0.427, 0.15, 0.0), (-0.2205, 0.4365, 0.176, 0.001), (-0.211, 0.4485, 0.2, 0.002), (-0.189, 0.4555, 0.217, 0.006), (-0.12, 0.452, 0.23, 0.016)), 2)
    axe += lisse(((-0.12, 0.452, 0.23, 0.016), (-0.03, 0.441, 0.235, 0.032), (0.06, 0.438, 0.234, 0.046), (0.125, 0.45, 0.23, 0.058), (0.168, 0.485, 0.224, 0.066), (0.192, 0.54, 0.217, 0.066), (0.21, 0.61, 0.211, 0.06), (0.226, 0.68, 0.205, 0.05)), 2)[1:]
    axe += lisse((axe[-1], (0.2385, 0.735, 0.196, 0.04), (0.2465, 0.77, 0.181, 0.031), (0.252, 0.795, 0.158, 0.021), (0.2555, 0.811, 0.128, 0.012), (0.2575, 0.8205, 0.09, 0.006), (0.258, 0.824, 0.045, 0.002)), 2)[1:]
    rangs = []
    for i, (y, z, w, e) in enumerate(axe):
        (y0, z0, *_), (y1, z1, *_) = axe[max(0, i - 1)], axe[min(len(axe) - 1, i + 1)]
        lon = math.hypot(y1 - y0, z1 - z0)
        rangs.append([(w * u, y - (z1 - z0) / lon * e * abs(u) ** 2.6, z + (y1 - y0) / lon * e * abs(u) ** 2.6) for u in (-1, -0.93, -0.8, -0.6, -0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 0.93, 1)])
    k.sheet(rangs, m, thick=0.0055, soft=True)
    bord = [r[0] for r in rangs] + rangs[-1][1:-1] + [r[-1] for r in rangs[::-1]] + rangs[0][-2:0:-1]
    k.tube([(x, y, z - 0.001) for x, y, z in bord], 0.0048, m, seg=6, closed=True)
    pattes = {(s, t): (Vector((s * 0.222, -0.212 if t < 0 else 0.236, 0)), Vector((s * 0.14, -0.1 if t < 0 else 0.082, 0.43))) for s in (-1, 1) for t in (-1, 1)}
    for bas, haut in pattes.values():
        k.tube([bas, bas.lerp(haut, 0.03), bas.lerp(haut, 0.55), haut], [0.009, 0.0112, 0.0145, 0.0125], b, seg=12)
        k.tube([bas.lerp(haut, 0.9), bas.lerp(haut, 0.985)], 0.0148, f, seg=10)
    coins = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for p, q in zip(coins, coins[1:] + coins[:1]):           # croisillons d'acier
        for u, v in ((p, q), (q, p)):
            k.tube([pattes[u][0].lerp(pattes[u][1], 0.5), pattes[v][0].lerp(pattes[v][1], 0.93)], 0.0032, f, seg=6)
    for p, q in ((coins[0], coins[2]), (coins[1], coins[3])):
        k.sweep([pattes[p][1] - Vector((0, 0, 0.012)), pattes[q][1] - Vector((0, 0, 0.012))], (0.03, 0.005), f)


@piece("chaise_velours", "Chaise en velours cannelé", "seating", "chair", variants=[VELOURS[0], VELOURS[3], VELOURS[1], VELOURS[2]], styles=["classique"], tags=[*CHAISE, "velours", "cannelée", "pieds dorés", "rembourrée"])
def chaise_velours(k):
    m, l, n, pas = "tint_velvet", "lib_brass", 15, 4
    rangs = []
    for i in range(n * pas + 1):                             # dossier en éventail, un bourrelet tous les 16°
        a = math.radians(-28 + 236 * i / (n * pas))
        c, s, bout = math.cos(a), math.sin(a), min(1.0, min(i, n * pas - i) / 4)
        f = 0.42 + 0.58 * math.sqrt(1 - (1 - bout) ** 2)
        creux = (1 - abs(math.sin(math.pi * i / pas)) ** 0.6) * min(1, 2 * bout)
        haut = 0.6 + 0.215 * doux((s + 0.25) / 1.15) - 0.007 * creux - 0.075 * (1 - f)
        rang = []
        for d, z in ((0.1, 0), (0, 0.025), (0, 0.06), (0, 0.45), (0, 0.86), (0.16, 0.96), (0.5, 1), (0.84, 0.96), (1, 0.86), (1, 0.45), (1, 0)):
            r = 0.238 + 0.026 * z - 0.05 * f * d + 0.015 * creux * d
            rang.append((c * r, s * r * 0.98, 0.376 + (haut - 0.376) * z))
        rangs.append(rang)
    k.loft(rangs, m, soft=True)
    galette(k, oval(0.45, 0.45, 42, 2.4), 0.369, 0.086, m, r=0.026, creme=0.015, dy=-0.015)
    k.cyl(0.18, 0.19, 0.022, (0, -0.01, 0.349), "lib_plastic_dark", seg=28)
    for s in (-1, 1):
        for y, yb in ((-0.14, -0.222), (0.13, 0.218)):
            k.tube([(s * 0.196, yb, 0), (s * 0.195, yb * 0.99, 0.006), (s * 0.135, y, 0.37)], [0.0055, 0.0068, 0.0125], l, seg=12)


@piece("chaise_metal", "Chaise en métal d'atelier", "seating", "chair", variants=METAUX, styles=["industriel"], tags=[*CHAISE, "métal", "tôle emboutie", "atelier", "terrasse"])
def chaise_metal(k):
    m = "tint_lacquer"
    k.loft([at_z(rounded_rect(0.37, 0.36, 0.06, 6), z, k=q) for q, z in ((0.955, 0.418), (1, 0.418), (1, 0.44), (0.986, 0.449), (0.955, 0.452), (0.9, 0.449), (0.8, 0.445), (0.5, 0.4425))], m)
    for i in range(7):                                       # trous d'écoulement
        a, r = math.tau * i / 6, 0.034 if i < 6 else 0
        k.disc(0.009, 0.009, 0.0006, (r * math.cos(a), r * math.sin(a), 0.4424), "lib_paper", r=0, n=10, color="#141414")
    arc = [math.radians(-75 + 25 * i) for i in range(7)]
    gouttiere = [(0.03 * math.sin(a), 0.03 * math.cos(a) - 0.03) for a in arc] + [(0.0272 * math.sin(a), 0.0272 * math.cos(a) - 0.03) for a in arc[::-1]]
    for s in (-1, 1):
        for t in (-1, 1):
            k.sweep([(s * 0.168, t * 0.163, 0.436), (s * 0.186, t * 0.182, 0.25), (s * 0.211, t * 0.21, 0.01)], gouttiere, m, up=(s, t, 0), scale=[(1, 1), (0.88, 0.88), (0.62, 0.62)], tip=0)
            k.cyl(0.0165, 0.0185, 0.013, (s * 0.206, t * 0.205, 0), "lib_rubber", seg=10)
    for s in (-1, 1):                                        # arceaux de tôle entre les pieds
        demi = [(-0.169, 0, 0.3), (-0.143, 0, 0.368), (-0.08, 0, 0.411), (0, 0, 0.424)]
        k.sweep([(x, s * (0.169 - 0.05 * (z - 0.3)), z) for x, _, z in miroir(demi)], (0.0028, 0.02), m, corner=0.0008, n=1, smooth=0.04)
        k.sweep([(s * (0.173 - 0.05 * (z - 0.3)), x, z) for x, _, z in miroir(demi)], (0.0028, 0.02), m, corner=0.0008, n=1, smooth=0.04)
    k.tube(miroir([(-0.166, 0.16, 0.44), (-0.178, 0.19, 0.6), (-0.172, 0.22, 0.74), (-0.127, 0.241, 0.825), (-0.055, 0.249, 0.852), (0, 0.25, 0.856)]), 0.0115, m, seg=9, smooth=0.026)
    rangs = [[(w * u, y + 0.007 * math.cos(math.pi * u), z) for u in (-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1)] for y, z, w in ((0.164, 0.446, 0.05), (0.18, 0.53, 0.052), (0.2, 0.63, 0.057), (0.224, 0.74, 0.066), (0.246, 0.852, 0.076))]
    k.sheet(rangs, m, thick=0.003, soft=True)


@piece("chaise_medaillon", "Chaise médaillon", "seating", "chair", variants=MEDAILLON, styles=["classique"], tags=[*CHAISE, "chambre", "médaillon", "lin", "bois sculpté", "clous", "ancienne"], budget=7000)
def chaise_medaillon(k):
    b, m = "lib_oak", "tint_linen"
    contour = []
    for x, y in decoupe(rounded_rect(0.46, 0.43, 0.04, 4), 0.045):       # trapèze à face avant bombée
        avant = max(0, -y / 0.215)
        contour.append((x * (0.9 + 0.1 * avant - 0.08 * max(0, y / 0.215)), y - 0.02 * avant * (1 - (x / 0.23) ** 2)))
    k.loft([at_z(contour, z, k=q) for q, z in ((0.975, 0.355), (1, 0.359), (1.004, 0.367), (1, 0.375), (0.985, 0.379), (0.985, 0.413), (0.98, 0.416))], b)
    garni = ((0.988, 0.414), (0.994, 0.42), (0.996, 0.431), (0.986, 0.443), (0.955, 0.4525), (0.89, 0.4595), (0.74, 0.465), (0.45, 0.4685), (0.18, 0.4695))
    k.rumple(k.loft([at_z(contour, z, k=q) for q, z in garni], m, soft=True, grain=0), 0.002, 0.14)        # garniture clouée sur la ceinture
    clous = [(Vector((x * 0.9935, y * 0.9935, 0.4215)), Vector((x, y, 0)).normalized()) for x, y in decoupe(contour, 0.019)[::2]]
    for s in (-1, 1):
        x, y = s * 0.197, -0.188
        k.box((0.047, 0.047, 0.072), (x, y, 0.341), b, r=0.003, seg=1, grain=2)
        k.lathe([(0, 0), (0.0165, 0), (0.0165, 0.002), (0.013, 0.003), (0.011, 0.001), (0.006, 0.0045), (0, 0.0055)], (x, y - 0.0235, 0.378), b, 14, rot=(90, 0, 0))
        tourne(k, [(0, 0), (0.0105, 0), (0.0135, 0.005), (0.0145, 0.016), (0.0105, 0.028), (0.009, 0.033), (0, 0.033)], (x, y, 0), b, 14)
        cote = [(math.cos(math.tau * i / 27) * (1 if i % 3 else 0.86), math.sin(math.tau * i / 27) * (1 if i % 3 else 0.86)) for i in range(27)]
        k.loft([at_z(cote, z, x, y, r) for r, z in ((0.0105, 0.032), (0.0125, 0.05), (0.0195, 0.305), (0.0205, 0.312))], b, grain=2)    # fût cannelé
        tourne(k, [(0, 0.31), (0.0195, 0.31), (0.0235, 0.316), (0.0235, 0.324), (0.018, 0.33), (0.02, 0.342), (0, 0.342)], (x, y, 0), b, 16)
        k.sweep([(s * 0.176, 0.273, 0), (s * 0.168, 0.219, 0.23), (s * 0.166, 0.19, 0.41), (s * 0.153, 0.216, 0.54), (s * 0.142, 0.235, 0.63)], (0.034, 0.034), b, up=(0, 1, 0), scale=[(0.7, 0.75), (0.95, 1), (1.1, 1.1), (0.85, 0.85), (0.75, 0.75)], corner=0.009, smooth=0.05)
    at, rot = Vector((0, 0.272, 0.765)), (81, 0, 0)
    c, d = math.cos(math.radians(81)), math.sin(math.radians(81))
    k.holes(oval(0.41, 0.462, 44), [oval(0.342, 0.394, 44)], 0.03, at, b, r=0.009, seg=2, rot=rot)
    k.loft([at_z(oval(0.352, 0.404, 36), z, k=q) for q, z in ((1, 0.016), (1, 0.023), (0.95, 0.034), (0.78, 0.045), (0.48, 0.052), (0.18, 0.054))], m, at, rot=rot, soft=True)
    k.loft([at_z(oval(0.352, 0.404, 36), z, k=q) for q, z in ((0.18, -0.012), (0.48, -0.0105), (0.78, -0.005), (0.95, 0.003), (1, 0.009), (1, 0.014))], m, at, rot=rot, soft=True)
    clous += [(at + Vector((x, y * c - 0.0245 * d, y * d + 0.0245 * c)), Vector((0, -d, c))) for x, y in oval(0.345, 0.397, 46)]
    semis(k, clous, 0.0048, 0.003, "lib_brass", 6)


@piece("chaise_accoudoirs", "Chaise à accoudoirs bouclette", "seating", "chair", variants=BOUCLES, styles=["scandinave"], tags=[*CHAISE, "bureau", "accoudoirs", "bouclette", "enveloppante", "pieds bois"])
def chaise_accoudoirs(k):
    m, b = "tint_curl", "lib_oak"
    ligne = arc(0.276, 0.262, -28, 208, 26)
    boudin(k, ligne, lambda p: 0.69 + 0.095 * doux((p.y - 0.01) / 0.22), 0.585, 0.031, m, bout=0.06, nv=14, bosses=0.0025)
    galette(k, rounded_rect(0.452, 0.44, 0.12, 6), 0.387, 0.068, m, r=0.026, creme=0.014, dy=-0.005)
    k.loft([at_z(rounded_rect(0.45, 0.43, 0.115, 6), z, 0, -0.005, q) for q, z in ((0.97, 0.345), (1, 0.349), (1, 0.386), (0.985, 0.389))], b)
    for s in (-1, 1):
        k.tube([(s * 0.25, -0.23, 0), (s * 0.249, -0.228, 0.008), (s * 0.244, -0.16, 0.3), (s * 0.234, -0.082, 0.615)], [0.0105, 0.0125, 0.0175, 0.0135], b, seg=12)
        k.tube([(s * 0.206, 0.272, 0), (s * 0.2055, 0.27, 0.008), (s * 0.18, 0.232, 0.3), (s * 0.142, 0.19, 0.615)], [0.0105, 0.0125, 0.0175, 0.0135], b, seg=12)


@piece("chaise_bistrot", "Chaise bistrot en bois cintré", "seating", "chair", variants=[BOIS[1], BOIS[2], BOIS[0], BOIS[3]], styles=["classique", "industriel"], tags=[*CHAISE, "bistrot", "bois cintré", "cannage", "ronde", "café"])
def chaise_bistrot(k):
    b = "tint_oak"
    k.tube(miroir([(-0.2, 0.235, 0), (-0.18, 0.192, 0.22), (-0.171, 0.17, 0.44), (-0.178, 0.196, 0.62), (-0.16, 0.233, 0.78), (-0.092, 0.257, 0.873), (0, 0.264, 0.898)]), 0.0125, b, seg=10, smooth=0.021)
    k.tube(miroir([(-0.106, 0.162, 0.45), (-0.109, 0.187, 0.6), (-0.108, 0.209, 0.69), (-0.0935, 0.2245, 0.745), (-0.054, 0.236, 0.785), (0, 0.241, 0.8)]), 0.0092, b, seg=9, smooth=0.018)
    for s in (-1, 1):
        k.tube([(s * 0.177, -0.187, 0), (s * 0.155, -0.16, 0.2), (s * 0.13, -0.133, 0.445)], [0.0105, 0.0125, 0.0155], b, seg=12)
    k.lathe([(0.16, 0.44), (0.2, 0.44), (0.2085, 0.446), (0.211, 0.456), (0.2075, 0.466), (0.198, 0.4705), (0.172, 0.469), (0.16, 0.463), (0.16, 0.44)], (0, 0, 0), b, 44)
    k.disc(0.323, 0.323, 0.003, (0, 0, 0.4595), "lib_cane", r=0, n=36)
    k.tube(at_z(oval(0.43, 0.45, 44, 2.5), 0.2, 0, 0.012), 0.0078, b, seg=7, closed=True)


@piece("banc_repas_140", "Banc en bois à traverse", "seating", "bench", variants=BOIS, styles=["scandinave", "classique", "industriel"], tags=["salle à manger", "séjour", "entrée", "banc", "repas", "bois massif", "3 personnes"])
def banc_repas_140(k):
    b = "tint_oak"
    plateau(k, 1.4, 0.34, 0.035, 0.416, 0.034, b, biseau=0.008, n=4)
    for s in (-1, 1):                                        # pieds pleins, évasés, échancrés au sol
        arche = [(0.062 * math.cos(math.pi * i / 8), 0.055 * math.sin(math.pi * i / 8)) for i in range(9)]
        contour = [(0.152, 0), (0.125, 0.4165), (-0.125, 0.4165), (-0.152, 0), (-0.075, 0), *arche[::-1], (0.075, 0)]
        k.add(bm_prism(contour, 0.034, 0.003, 1), b, (s * 0.47 - 0.017, 0, 0), (90, 0, 90), grain=1)
        k.box((0.075, 0.026, 0.05), (s * 0.522, 0, 0.205), b, r=0.003, seg=1, grain=0)            # tenon qui dépasse, et sa clé
        k.prism([(-0.009, 0), (0.007, 0), (0.0105, 0.095), (-0.009, 0.095)], 0.012, (s * 0.5025, 0.006, 0.182), b, r=0.0015, rot=(90, 0, 0 if s > 0 else 180), color="#b9a58f")
    k.box((0.908, 0.026, 0.09), (0, 0, 0.185), b, r=0.003, seg=1, grain=0)
    k.surface(0.45)


@piece("tabouret_bas", "Tabouret à trois pieds", "seating", "stool", variants=BOIS, styles=["scandinave", "classique"], tags=["salon", "salle de bains", "chambre", "tabouret", "bas", "appoint", "chevet", "bois tourné"])
def tabouret_bas(k):
    b = "tint_oak"
    k.add(bm_lathe([(0, 0.422), (0.12, 0.422), (0.152, 0.43), (0.1645, 0.442), (0.1645, 0.4545), (0.1605, 0.4582), (0.154, 0.4612), (0.148, 0.4615), (0.11, 0.4565), (0.055, 0.4525), (0, 0.4515)], 44), b, grain=0)
    pattes = []
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pattes.append([Vector((c * r, s * r, z)) for r, z in ((0.196, 0), (0.194, 0.008), (0.152, 0.2), (0.12, 0.35), (0.1005, 0.4556))])
        k.tube(pattes[-1], [0.0105, 0.0125, 0.0185, 0.016, 0.0135], b, seg=14)
        k.disc(0.027, 0.027, 0.0012, (c * 0.1005, s * 0.1005, 0.4552), b, r=0, n=18, rot=(0, -4.2, a), color="#cbb9a5")      # tenon apparent, et son coin
        k.box((0.0025, 0.026, 0.0016), (c * 0.1005, s * 0.1005, 0.4552), b, r=0, rot=(0, -4.2, a), color="#7d6650")
    for p, q in zip(pattes, pattes[1:] + pattes[:1]):
        u, v = p[1].lerp(p[2], 0.75), q[1].lerp(q[2], 0.75)
        k.tube([u, u.lerp(v, 0.5), v], [0.007, 0.0105, 0.007], b, seg=9)
    k.surface(0.46)


@piece("tabouret_bar_dossier", "Tabouret de bar à dossier", "seating", "stool", variants=CUIRS + [("vert", "Vert bouteille", "#3f4a3b")], styles=["industriel", "scandinave"], tags=["cuisine", "bar", "îlot", "tabouret haut", "dossier", "cuir", "repose-pieds"])
def tabouret_bar_dossier(k):
    m, f = "tint_leather", "lib_metal_black"
    patine(k, galette(k, rounded_rect(0.4, 0.38, 0.1, 6), 0.645, 0.056, m, r=0.022, creme=0.014), 0.12)
    k.plate(0.35, 0.33, 0.014, (0, 0, 0.632), f, corner=0.08, r=0.003)
    for s in (-1, 1):
        k.tube([(s * 0.215, -0.205, 0), (s * 0.155, -0.142, 0.64)], 0.0105, f, seg=10)
        k.tube([(s * 0.215, 0.215, 0), (s * 0.164, 0.176, 0.56), (s * 0.16, 0.183, 0.7), (s * 0.156, 0.203, 0.89)], 0.0105, f, seg=10, smooth=0.07)
        k.tube([(s * 0.1935, -0.182, 0.235), (s * 0.194, 0.199, 0.235)], 0.0085, f, seg=8)
        for y in (-0.205, 0.215):
            k.cyl(0.0125, 0.0125, 0.008, (s * 0.215, y, 0), "lib_rubber", seg=10)
    for y, z in ((-0.1795, 0.26), (0.197, 0.26)):
        k.tube([(-0.191, y, z), (0.191, y, z)], 0.0085 if y > 0 else 0.0115, f, seg=8)
    ligne = arc(0.246, 0.246, 18, 162, 9)
    patine(k, boudin(k, ligne, lambda p: 0.93 + 0.012 * doux((p.y - 0.08) / 0.16), 0.795, 0.024, m, bout=0.05, nv=14, bosses=0.002), 0.12)
    k.tube([(p.x * 1.004, p.y * 1.004, 0.8675) for p in ligne[3:-3]], 0.0018, m, seg=5, color="#c9b9a4")     # couture au dos
