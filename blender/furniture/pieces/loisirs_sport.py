"""Sport : vélo d'appartement, rameur, tapis de yoga, haltères, ballon de gym, sac de frappe, ballons, skateboard, trottinette, surf, sac de sport.

Avant vers -Y. Le vélo, le rameur et la trottinette s'allongent selon X, tournés vers +X comme le vélo de technique.py.
"""
import math

from mathutils import Vector

from kit import at_z, oval, piece, rounded_rect
from pieces.enfant import bariole, boudin, boule
from pieces.jardin_jeux import ballon, planche
from pieces.loisirs import BRIQUE, ENCRE, IVOIRE, NUIT, OCRE, adoucir, aplats, pave, rond
from pieces.rangements import BOIS
from pieces.technique import vers

METAL = [("blanc", "Blanc", "#e9e7e1"), ("noir", "Noir", "#2c2d30"), ("petrole", "Bleu pétrole", "#2f5a66"), ("rouge", "Rouge brique", "#9c3c31")]
CORAIL, LAGON = "#cf6f52", "#3f8f8c"


# --------------------------------------------------------------------------- vélo d'appartement

def courroie(c0, r0, c1, r1, n=11):
    """Contour (x, z) tendu autour de deux cercles, c0 à gauche : carter de la courroie."""
    a, b = math.atan2(c1[1] - c0[1], c1[0] - c0[0]), math.acos((r0 - r1) / math.dist(c0, c1))
    gauche = [(c0[0] + r0 * math.cos(t), c0[1] + r0 * math.sin(t)) for t in (a + b + (math.tau - 2 * b) * i / n for i in range(n + 1))]
    return gauche + [(c1[0] + r1 * math.cos(t), c1[1] + r1 * math.sin(t)) for t in (a - b + 2 * b * i / n for i in range(n + 1))]


def pedalier(k, x, z):
    """Axe, deux manivelles et leurs pédales à sangle."""
    k.tube([(x, -0.074, z), (x, 0.074, z)], 0.0105, "lib_chrome", seg=10)
    for s, a in ((-1, -28), (1, 152)):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
        px, pz = x + 0.17 * c, z + 0.17 * q
        k.tube([(x - 0.012 * c, s * 0.07, z - 0.012 * q), (x + 0.05 * c, s * 0.074, z + 0.05 * q), (x + 0.182 * c, s * 0.08, z + 0.182 * q)], [0.0145, 0.011, 0.012], "lib_chrome", seg=8)
        k.tube([(px, s * 0.078, pz), (px, s * 0.11, pz)], 0.006, "lib_chrome", seg=7)
        k.box((0.092, 0.084, 0.022), (px, s * 0.138, pz - 0.011), "lib_plastic_dark", r=0.005, seg=1)
        k.sweep([(px - 0.005, s * 0.138 - 0.047, pz), (px + 0.012, s * 0.138 - 0.044, pz + 0.045), (px + 0.018, s * 0.138, pz + 0.062), (px + 0.012, s * 0.138 + 0.044, pz + 0.045), (px - 0.005, s * 0.138 + 0.047, pz)],
                (0.026, 0.003), "lib_rubber", up=(1, 0, 0), smooth=0.022, tip=0, n=1)


def selle(k, x, z, mat):
    """Selle large, bec vers +X, centrée en x, dessus vers z."""
    k.loft([[(x + a, u, z + h + v) for u, v in oval(2 * b, e, 14, 2.5)] for a, b, e, h in ((-0.142, 0.045, 0.022, -0.016), (-0.136, 0.08, 0.042, -0.02), (-0.105, 0.098, 0.055, -0.026), (-0.06, 0.092, 0.056, -0.029), (-0.01, 0.066, 0.053, -0.03),
           (0.045, 0.039, 0.048, -0.029), (0.1, 0.028, 0.042, -0.027), (0.13, 0.022, 0.034, -0.026), (0.144, 0.011, 0.018, -0.026))], mat, soft=True)


@piece("velo_appartement", "Vélo d'appartement", "leisure", "decor", variants=METAL, styles=["contemporain", "industriel"],
       tags=["vélo d'appartement", "vélo", "fitness", "sport", "cardio", "biking", "salle de sport", "chambre", "garage", "salon"])
def velo_appartement(k):
    c, noir, chrome = "tint_lacquer", "lib_plastic_dark", "lib_chrome"
    for x, l in ((-0.44, 0.5), (0.41, 0.46)):                                                         # pieds, bouts en caoutchouc, vérins
        k.sweep([(x, -l / 2, 0.042), (x, l / 2, 0.042)], (0.062, 0.046), c, corner=0.012)
        for s in (-1, 1):
            k.box((0.068, 0.05, 0.053), (x, s * l / 2, 0.0145), "lib_rubber", r=0.012, seg=1)
            k.cyl(0.018, 0.02, 0.016, (x, s * l / 2, 0), "lib_rubber", seg=12)
    for s in (-1, 1):
        k.lathe([(0.008, -0.012), (0.03, -0.012), (0.032, 0), (0.03, 0.012), (0.008, 0.012)], (0.458, s * 0.15, 0.034), noir, 14, rot=(90, 0, 0))   # roulettes de transport
        k.box((0.05, 0.03, 0.02), (0.435, s * 0.15, 0.036), c, r=0.004, seg=1)
        k.sweep([(0.405, s * 0.064, 0.058), (0.3, s * 0.06, 0.34), (0.2, s * 0.05, 0.62)], (0.018, 0.052), c, corner=0.006, n=1)   # fourche
        k.cyl(0.013, 0.013, 0.012, (0.3, s * 0.068, 0.34), chrome, seg=6, rot=(-90 * s, 0, 0))
    k.box((0.075, 0.122, 0.052), (0.2, 0, 0.606), c, r=0.012, rot=(0, -20, 0))
    k.sweep([(0.172, 0, 0.69), (0.07, 0, 0.5), (-0.06, 0, 0.335), (-0.25, 0, 0.165), (-0.435, 0, 0.055)], (0.05, 0.076), c, corner=0.018, smooth=0.06)
    for (x0, z0), (x1, z1), (x2, z2) in (((0.19, 0.64), (0.122, 0.835), (0.07, 0.982)), ((-0.1, 0.3), (-0.224, 0.655), (-0.292, 0.852))):   # tubes réglables
        k.tube([(x0, 0, z0), (x1, 0, z1)], 0.031, c, seg=14)
        k.tube([(x1 + 0.004, 0, z1 - 0.012), (x1 - 0.003, 0, z1 + 0.008)], 0.0345, noir, seg=14)
        k.tube([(x1, 0, z1), (x2, 0, z2)], 0.0225, chrome, seg=12)
        k.lathe([(0.006, 0), (0.006, 0.02), (0.019, 0.022), (0.021, 0.03), (0.018, 0.04), (0, 0.042)], (x1 + 0.016, 0.0, z1 - 0.045), noir, 9, rot=(0, 72, 0))
    # volant d'inertie, carter, pédalier
    volant = k.lathe([(0.03, -0.014), (0.185, -0.006), (0.195, -0.013), (0.232, -0.013), (0.236, 0), (0.232, 0.013), (0.195, 0.013), (0.185, 0.006), (0.03, 0.014)], (0.3, 0, 0.34), chrome, 40, rot=(90, 0, 0))
    bariole(k, volant, lambda x, y, z: "#ffffff" if math.hypot(x, y) > 0.19 else "#4a4d50")
    k.tube([(0.3, -0.075, 0.34), (0.3, 0.075, 0.34)], 0.009, chrome, seg=8)
    k.prism(courroie((-0.06, 0.34), 0.108, (0.3, 0.34), 0.064), 0.031, (0, -0.017, 0), noir, r=0.007, rot=(90, 0, 0))
    k.prism(courroie((-0.06, 0.34), 0.076, (0.3, 0.34), 0.034), 0.0035, (0, -0.0475, 0), c, r=0.0012, rot=(90, 0, 0))
    k.prism(rond(-0.06, 0.34, 0.075, 20), 0.02, (0, 0.045, 0), noir, r=0.005, rot=(90, 0, 0))
    pedalier(k, -0.06, 0.34)
    # guidon à deux prises, compteur, selle, molette, gourde
    demi = [(0.078, 0.1, 0.99), (0.1, 0.19, 0.992), (0.165, 0.226, 1.0), (0.27, 0.226, 1.018), (0.33, 0.216, 1.06)]
    k.tube([(x, -y, z) for x, y, z in demi[::-1]] + [(0.07, 0, 0.99)] + demi, 0.0165, "lib_rubber", seg=8, smooth=0.045)
    k.box((0.055, 0.075, 0.04), (0.072, 0, 0.97), noir, r=0.01, seg=1)
    debut = len(k.parts)
    k.box((0.024, 0.13, 0.088), (0, 0, 0), noir, r=0.007)
    k.box((0.0015, 0.108, 0.062), (-0.0122, 0, 0.015), "lib_accent", r=0, color="#93a79d")
    k.group(debut, (0.085, 0, 1.008), (0, 28, 0))
    k.box((0.075, 0.034, 0.018), (-0.293, 0, 0.845), noir, r=0.005, seg=1)
    selle(k, -0.29, 0.918, noir)
    k.lathe([(0.007, 0), (0.007, 0.022), (0.021, 0.024), (0.023, 0.034), (0.02, 0.046), (0, 0.048)], (0.115, 0, 0.662), "lib_accent", 12, rot=vers((-0.88, 0, 0.47)), color=BRIQUE)
    sens = vers((0.57, 0, 0.82))
    k.lathe([(0, 0), (0.033, 0), (0.036, 0.006), (0.036, 0.075), (0.032, 0.085), (0.036, 0.095), (0.036, 0.145), (0.03, 0.158)], (-0.068, 0, 0.452), "lib_accent", 14, rot=sens, color="#dfe3e0")
    k.lathe([(0.031, 0.157), (0.031, 0.172), (0.014, 0.18), (0.01, 0.196), (0, 0.197)], (-0.068, 0, 0.452), noir, 12, rot=sens)
    k.lathe([(0.0375, 0.02), (0.039, 0.022), (0.039, 0.034), (0.0375, 0.036)], (-0.068, 0, 0.452), noir, 14, rot=sens)


# --------------------------------------------------------------------------- rameur

def traverse(k, x, contour, mat, r=0.016):
    """Planche dressée en travers (contour en y, z), 34 mm d'épaisseur vers +X."""
    k.prism(adoucir(contour, r, 3), 0.034, (x, 0, 0), mat, r=0.003, rot=(90, 0, 90))


def cuve(k, x):
    """Cuve à eau du rameur : l'eau, les pales, la coque transparente cerclée de noir."""
    noir = "lib_plastic_dark"
    k.lathe([(0, 0.056), (0.234, 0.056), (0.238, 0.066), (0.238, 0.132), (0, 0.133)], (x, 0, 0), "lib_glass_frosted", 32, color="#86bfd2")
    k.lathe([(0.24, 0.054), (0.245, 0.064), (0.245, 0.186), (0.236, 0.2), (0.06, 0.206)], (x, 0, 0), "lib_glass", 32)
    k.lathe([(0.245, 0.118), (0.263, 0.12), (0.263, 0.134), (0.245, 0.136), (0.245, 0.118)], (x, 0, 0), noir, 32)
    k.lathe([(0.018, 0.057), (0.018, 0.203), (0.075, 0.204), (0.075, 0.212), (0.026, 0.216), (0.026, 0.24), (0, 0.24)], (x, 0, 0), noir, 16)
    for a in (18, 108):
        k.box((0.4, 0.008, 0.055), (x, 0, 0.09), noir, r=0, rot=(0, 0, a))


@piece("rameur", "Rameur à eau en bois", "leisure", "decor", variants=BOIS, styles=["scandinave", "japandi", "contemporain"],
       tags=["rameur", "rameur à eau", "fitness", "sport", "cardio", "bois", "salle de sport", "salon", "chambre", "garage"])
def rameur(k):
    bois, noir = "tint_oak", "lib_plastic_dark"
    for s in (-1, 1):
        planche(k, (-0.956, s * 0.125, 0.265), (0.985, s * 0.125, 0.265), 0.036, 0.1, bois)
        k.box((1.3, 0.012, 0.004), (-0.3, s * 0.125, 0.3155), noir, r=0, )                            # chemin de roulement
        planche(k, (0.44, s * 0.15, 0.041), (0.985, s * 0.15, 0.041), 0.07, 0.022, bois)
        for x in (-0.93, 0.03, 0.43):
            for z in (0.243, 0.287):
                k.cyl(0.0075, 0.0075, 0.003, (x, s * 0.143, z), noir, seg=8, rot=(-90 * s, 0, 0), bevel=0)
        k.prism([(0.206, 0.316), (0.452, 0.316), (0.413, 0.584)], 0.02, (0, s * 0.15 + 0.01, 0), bois, r=0.002, rot=(90, 0, 0))
    traverse(k, -0.99, [(-0.21, 0), (-0.13, 0), (-0.11, 0.028), (0.11, 0.028), (0.13, 0), (0.21, 0), (0.17, 0.345), (-0.17, 0.345)], bois)
    traverse(k, 0.985, [(-0.28, 0), (-0.19, 0), (-0.17, 0.03), (0.17, 0.03), (0.19, 0), (0.28, 0), (0.28, 0.2, 0.05), (0.2, 0.43, 0.05), (-0.2, 0.43, 0.05), (-0.28, 0.2, 0.05)], bois)
    traverse(k, 0.41, [(-0.24, 0), (-0.16, 0), (-0.14, 0.028), (0.14, 0.028), (0.16, 0), (0.24, 0), (0.225, 0.213), (-0.225, 0.213)], bois)
    cuve(k, 0.715)
    # repose-pieds incliné, sangles
    debut = len(k.parts)
    k.box((0.345, 0.34, 0.018), (0.1725, 0, 0), bois, r=0.004, seg=1)
    for s in (-1, 1):
        k.prism(rounded_rect(0.28, 0.105, 0.03, 3), 0.011, (0.175, s * 0.086, 0.018), noir, r=0.003)
        k.box((0.018, 0.1, 0.042), (0.045, s * 0.086, 0.026), noir, r=0.006, seg=1)
        k.sweep([(0.215, s * 0.086 - 0.058, 0.02), (0.215, s * 0.086 - 0.05, 0.05), (0.215, s * 0.086, 0.068), (0.215, s * 0.086 + 0.05, 0.05), (0.215, s * 0.086 + 0.058, 0.02)], (0.036, 0.003), "lib_accent", up=(1, 0, 0),
                smooth=0.025, tip=0, n=1, color="#4a4d50")
    k.group(debut, (0.198, 0, 0.317), (0, -52, 0))
    # poignée au repos, sangle, compteur
    k.tube([(0.383, -0.215, 0.618), (0.402, -0.1, 0.628), (0.402, 0.1, 0.628), (0.383, 0.215, 0.618)], 0.0155, noir, seg=10, smooth=0.05)
    k.sweep([(0.405, 0, 0.622), (0.49, 0, 0.47), (0.575, 0, 0.318), (0.7, 0, 0.243)], (0.026, 0.003), "lib_accent", tip=0, n=1, color="#4a4d50")
    k.tube([(0.44, -0.15, 0.46), (0.44, 0.15, 0.46)], 0.012, noir, seg=8)
    k.tube([(0.44, 0, 0.46), (0.5, 0, 0.6), (0.5, 0, 0.68)], 0.009, noir, seg=8)
    debut = len(k.parts)
    k.box((0.03, 0.17, 0.12), (0, 0, 0), noir, r=0.01)
    k.box((0.0015, 0.14, 0.082), (-0.0154, 0, 0.022), "lib_accent", r=0, color="#93a79d")
    k.group(debut, (0.49, 0, 0.655), (0, 18, 0))
    # siège sur son chariot
    x = -0.34
    k.box((0.17, 0.215, 0.018), (x, 0, 0.342), bois, r=0.004, seg=1)
    for dx in (-0.06, 0.06):
        for s in (-1, 1):
            k.lathe([(0.006, -0.009), (0.02, -0.009), (0.022, -0.006), (0.022, 0.006), (0.02, 0.009), (0.006, 0.009)], (x + dx, s * 0.121, 0.3395), noir, 12, rot=(90, 0, 0))
    k.loft([[(x + a, b, z + 0.012 * (abs(b) / 0.15) ** 2) for a, b in rounded_rect(w, d, 0.06, 5)] for w, d, z in ((0.2, 0.27, 0.359), (0.228, 0.298, 0.364), (0.236, 0.306, 0.376), (0.23, 0.3, 0.391), (0.205, 0.275, 0.399), (0.12, 0.17, 0.396))], noir, soft=True)


# --------------------------------------------------------------------------- tapis de yoga

@piece("tapis_yoga", "Tapis de yoga", "leisure", "decor", mount="rug", variants=[("terracotta", "Terracotta", "#b5694f"), ("canard", "Bleu canard", "#3d6a76"), ("sauge", "Vert sauge", "#8b9c84"), ("prune", "Prune", "#6c4b5f")],
       styles=["scandinave", "japandi", "contemporain"], tags=["tapis de yoga", "yoga", "pilates", "stretching", "gym", "sport", "détente", "chambre", "salon", "terrasse"])
def tapis_yoga(k):
    e, r0, large, x0, x1 = 0.006, 0.043, 0.61, -0.7, 0.66
    trace = [(x0 + 0.02 * q, 0.011 * (1 - q) ** 2) for q in (0, 0.3, 0.7, 1)] + [(x0 + 0.02 + (x1 - x0 - 0.02) * i / 6, 0.0) for i in range(1, 7)]
    trace = [(x, e / 2 + z) for x, z in trace]
    tours = 2.35                                                                                      # le bout encore enroulé : une spirale posée au sol
    for i in range(1, 49):
        a = math.tau * tours * i / 48
        r = r0 - (e + 0.0012) * a / math.tau
        trace.append((x1 + r * math.sin(a), r0 + e / 2 - r * math.cos(a)))
    demi = [large / 2 - d for d in (0.02, 0.008, 0.0012)] + [large / 2] * (len(trace) - 3)
    P = [Vector((x, 0, z)) for x, z in trace]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    for s, color in ((1, None), (-1, "#969696")):                                                     # deux couches : le dessus, le dessous plus foncé
        rang = [[P[i] + Vector((-T[i].z, 0, T[i].x)) * (s * e / 2) + Vector((0, y * demi[i], 0)) for i in range(len(P))] for y in (-1, 0, 1)]
        k.sheet(rang, "tint_rubber", thick=e / 2 - 0.0001, flip=s < 0, color=color)
    d, coins = 0.0026, [(x, y) for x in (-0.38, 0.34) for y in (-0.17, 0.17)]                         # repères d'alignement gravés
    traits = [(-0.6, -d, 0.6, d), (-0.02 - d, -0.25, -0.02 + d, -d), (-0.02 - d, d, -0.02 + d, 0.25)]
    traits += [(x + a, y + b, x + c, y + f) for x, y in coins for a, b, c, f in ((-0.045, -d, 0.045, d), (-d, -0.045, d, -d), (-d, d, d, 0.045))]
    aplats(k, [(pave(*t), "#a2a2a2") for t in traits], (0, 0, e + 0.0008), mat="tint_rubber")


# --------------------------------------------------------------------------- haltères

def haltere(k, x, y, z, r, e, l, mat, color=None):
    """Haltère hexagonal couché selon Y, posé sur un plan : z = hauteur du plan, r = rayon des têtes, e = leur épaisseur, l = poignée."""
    z += r * math.cos(math.pi / 6)
    for y0 in (y - l / 2, y + l / 2 + e):
        k.prism(rond(0, 0, r, 6), e, (x, y0, z), mat, r=min(0.007, r * 0.16), rot=(90, 0, 0), color=color)
    k.lathe([(0.012, -l / 2), (0.0125, -l * 0.36), (0.0155, 0), (0.0125, l * 0.36), (0.012, l / 2)], (x, y, z), "lib_chrome", 10, rot=(90, 0, 0))


@piece("halteres", "Haltères sur râtelier", "leisure", "decor", variants=[METAL[1], METAL[0], METAL[2], METAL[3]], styles=["industriel", "contemporain"],
       tags=["haltères", "musculation", "poids", "fitness", "sport", "râtelier", "salle de sport", "garage", "chambre"])
def halteres(k):
    c = "tint_lacquer"
    for s in (-1, 1):                                                                                 # deux montants, leurs patins et leurs équerres
        x = s * 0.35
        k.sweep([(x, -0.2, 0.026), (x, 0.2, 0.026)], (0.04, 0.034), c, corner=0.006, n=1)
        for y in (-0.19, 0.19):
            k.box((0.046, 0.03, 0.034), (x, y, 0), "lib_rubber", r=0.006, seg=1)
        k.sweep([(x, 0.145, 0.04), (x, 0.145, 0.62)], (0.036, 0.036), c, up=(0, 1, 0), corner=0.006, n=1)
        k.box((0.04, 0.04, 0.008), (x, 0.145, 0.616), "lib_rubber", r=0.003, seg=1)
        for y0, z0 in ((-0.12, 0.4), (-0.165, 0.135)):
            k.sweep([(x, y0, z0), (x, 0.14, z0 + (0.14 - y0) * 0.364)], (0.03, 0.03), c, corner=0.005, n=1)
    k.sweep([(-0.332, 0.145, 0.585), (0.332, 0.145, 0.585)], (0.03, 0.03), c, corner=0.005, n=1)
    k.sweep([(-0.332, 0.145, 0.06), (0.332, 0.145, 0.06)], (0.03, 0.03), c, corner=0.005, n=1)
    charge = (((0.034, 0.044, "#8fa398"), (0.034, 0.044, "#8fa398"), (0.039, 0.051, "#a8705a"), (0.039, 0.051, "#a8705a"), (0.044, 0.057, "#4e647c"), (0.044, 0.057, "#4e647c")),
              ((0.053, 0.07, None), (0.053, 0.07, None), (0.06, 0.08, None), (0.06, 0.08, None)))
    for (y0, z0, pas), paires in zip(((-0.105, 0.422, 0.155), (-0.15, 0.157, 0.195)), charge):
        debut = len(k.parts)
        for y in (0, pas):                                                                            # deux cornières par étage, rebord devant
            k.box((0.665, 0.045, 0.004), (0, y, 0), c, r=0.0012, seg=1)
            k.box((0.665, 0.004, 0.024), (0, y - 0.0225 if y == 0 else y + 0.0225, -0.002 if y == 0 else -0.02), c, r=0.0012, seg=1)
        libre = 0.655 - sum(2 * r for r, _, _ in paires)
        x = -0.3275 + libre / (2 * len(paires))
        for r, e, color in paires:
            haltere(k, x + r, pas / 2, 0.0045, r, e, pas - e, "lib_rubber" if color is None else "lib_accent", color)
            x += 2 * r + libre / len(paires)
        k.group(debut, (0, y0, z0), (20, 0, 0))


# --------------------------------------------------------------------------- ballon de gym

@piece("ballon_gym", "Ballon de gym sur socle", "leisure", "decor", variants=[("gris", "Gris perle", "#a9adac"), ("canard", "Bleu canard", "#3d6a76"), ("prune", "Prune", "#6c4b5f"), ("sable", "Sable", "#cdb795")],
       styles=["contemporain", "scandinave"], tags=["ballon de gym", "swiss ball", "gym ball", "pilates", "yoga", "assise", "bureau", "sport", "chambre", "salon"])
def ballon_gym(k):
    r, pas, debut = 0.325, (math.pi - 1.3) / 15, len(k.parts)
    pole = [(0.0, r), (0.12, r), (0.28, r), (0.47, r)]
    nervures = [(0.65 + pas * i + d, r + h) for i in range(16) for d, h in ((-0.011, 0), (0, 0.0026), (0.011, 0), (pas / 2, 0))][:-1]   # fines nervures antidérapantes
    coupe = pole + nervures + [(math.pi - a, q) for a, q in pole[::-1]]
    k.lathe([(q * math.sin(a) if 0 < a < 3.14 else 0, -q * math.cos(a)) for a, q in coupe], (0, 0, 0), "tint_plastic", 36)
    k.lathe([(0.016, r - 0.001), (0.016, r + 0.0015), (0.009, r + 0.003), (0, r + 0.003)], (0, 0, 0), "lib_plastic_dark", 12)
    k.group(debut, (0, 0, 0.334), (24, 14, 0))
    k.lathe([(0.2 + 0.042 * math.cos(math.tau * i / 10), 0.035 + 0.035 * math.sin(math.tau * i / 10)) for i in range(11)], (0, 0, 0), "lib_plastic_dark", 36)


# --------------------------------------------------------------------------- sac de frappe

def gant(k, at, rot, color=BRIQUE):
    """Gant de boxe pendu par le poignet, le poing en bas."""
    debut = len(k.parts)
    anneaux = ((0.047, 0.043, 0, 0), (0.051, 0.047, 0, -0.01), (0.049, 0.045, 0, -0.07), (0.058, 0.05, 0, -0.1), (0.068, 0.056, -0.002, -0.145), (0.071, 0.061, -0.006, -0.195), (0.06, 0.055, -0.008, -0.24), (0.036, 0.036, -0.008, -0.264))
    k.loft([[(0, 0, -0.012)], *([(a * math.cos(t), y + b * math.sin(t), z) for t in (math.tau * i / 14 for i in range(14))] for a, b, y, z in anneaux), [(0, -0.008, -0.272)]], "lib_accent", color=color, soft=True)
    boudin(k, [(0.044, -0.012, -0.085), (0.075, -0.03, -0.13), (0.068, -0.05, -0.185)], 0.022, 0.021, "lib_accent", color=color, seg=9)
    k.loft([[(0.0525 * math.cos(t), 0.0485 * math.sin(t), z) for t in (math.tau * i / 14 for i in range(14))] for z in (-0.062, -0.022)], "lib_accent", caps=(False, False), color=IVOIRE)
    k.group(debut, at, rot)


@piece("sac_frappe", "Sac de frappe sur pied", "leisure", "decor", variants=[("noir", "Noir", "#302e2d"), ("cognac", "Cognac", "#8a5230"), ("rouge", "Rouge brique", "#8c3a30"), ("nuit", "Bleu nuit", "#2f4159")],
       styles=["industriel", "retro", "contemporain"], tags=["sac de frappe", "punching ball", "boxe", "gants de boxe", "sport", "fitness", "salle de sport", "garage", "sous-sol"])
def sac_frappe(k):
    noir, cuir = "lib_plastic_dark", "tint_leather"
    k.lathe([(0, 0.004), (0.262, 0.004), (0.27, 0), (0.284, 0.008), (0.29, 0.03), (0.288, 0.06), (0.268, 0.115), (0.225, 0.165), (0.15, 0.2), (0.098, 0.214), (0.088, 0.235), (0.084, 0.29), (0.06, 0.296)], (0, 0, 0), noir, 36)
    for i in range(8):                                                                                # renforts du socle à lester
        a = math.radians(22.5 + 45 * i)
        k.sweep([(q * math.cos(a), q * math.sin(a), z) for q, z in ((0.1, 0.212), (0.17, 0.196), (0.235, 0.16), (0.274, 0.108))], (0.024, 0.014), noir, corner=0.005, n=1, tip=0.004)
    k.lathe([(0.026, 0), (0.026, 0.01), (0.02, 0.014), (0, 0.014)], (0.0, -0.205, 0.178), "lib_accent", 12, rot=(38, 0, 0), color="#5a5d60")
    ressort = [p for i in range(6) for p in ((0.05, 0.296 + 0.02 * i), (0.06, 0.301 + 0.02 * i), (0.06, 0.309 + 0.02 * i), (0.05, 0.314 + 0.02 * i))]
    k.lathe(ressort, (0, 0, 0), "lib_chrome", 12, color="#8b8f92")
    k.lathe([(0.05, 0.412), (0.128, 0.418), (0.15, 0.43), (0.15, 0.446)], (0, 0, 0), noir, 24)
    profil = [(0, 0.44), (0.15, 0.44), (0.166, 0.452), (0.171, 0.475), (0.1735, 0.6), (0.171, 0.74), (0.174, 0.9), (0.172, 1.06), (0.1745, 1.22), (0.172, 1.38), (0.174, 1.54), (0.1715, 1.68), (0.166, 1.73), (0.148, 1.757), (0.09, 1.768), (0, 1.772)]
    k.rumple(k.lathe(profil, (0, 0, 0), cuir, 36), 0.0035, 0.16)
    for z in (0.49, 1.712):                                                                           # jonc des coutures
        k.tube([(0.1735 * math.cos(t), 0.1735 * math.sin(t), z) for t in (math.tau * i / 30 for i in range(30))], 0.0042, cuir, seg=4, closed=True, color="#8a8a8a")
    for z, h, q in ((0.71, 0.05, "#2b2c2e"), (0.78, 0.012, IVOIRE), (1.4, 0.012, IVOIRE), (1.44, 0.05, "#2b2c2e")):   # sangles cousues
        k.loft([at_z(rond(0, 0, 0.1785, 36), zz) for zz in (z, z + h)], "lib_accent", caps=(False, False), color=q)
    couture = [(0.1768 * math.cos(math.pi / 2 + 0.02 * s), 0.1768 * math.sin(math.pi / 2 + 0.02 * s)) for s in (-1, 1)]
    k.strands([[(x, y, 0.82 + 0.028 * i), (x, y, 0.838 + 0.028 * i)] for x, y in couture for i in range(20)], 0.0012, "lib_accent", seg=3, color=IVOIRE)
    k.tube([(-0.05, 0, 1.768), (-0.035, 0, 1.79), (0.035, 0, 1.79), (0.05, 0, 1.768)], 0.006, noir, seg=6, smooth=0.02)
    for a, long, tour in ((-68, 0.17, 12), (-34, 0.245, -26)):                                        # la paire de gants pend par ses lacets
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube([(0.02 * c, 0.02 * s, 1.782), (0.12 * c, 0.12 * s, 1.772), (0.18 * c, 0.18 * s, 1.72), (0.2 * c, 0.2 * s, 1.72 - long * 0.7), (0.232 * c, 0.232 * s, 1.722 - long)], 0.0028, "lib_accent", seg=5, smooth=0.05, color=IVOIRE)
        gant(k, (0.236 * c, 0.236 * s, 1.725 - long), (0, 0, a + 90 + tour))


# --------------------------------------------------------------------------- ballons

def ballon_basket(k, centre, r, rot):
    """Ballon orange et ses huit quartiers."""
    debut, lignes, n = len(k.parts), [], 28
    k.sphere(r, (0, 0, -r), "lib_accent", sub=3, color="#c0612c")
    q = r + 0.0004
    for i in (0, 1):
        lignes.append([(q * math.cos(t), q * math.sin(t) if i else 0, 0 if i else q * math.sin(t)) for t in (math.tau * j / n for j in range(n))])
    for s in (-1, 1):                                                                                 # les deux arcs qui se tournent le dos
        lignes.append([tuple(Vector((s * (0.62 + 0.22 * math.cos(2 * t)), math.cos(t) * 0.8, math.sin(t) * 0.8)).normalized() * q) for t in (math.tau * j / n for j in range(n))])
    k.strands(lignes, 0.0021, "lib_accent", seg=4, color=ENCRE, closed=True)
    k.group(debut, centre, rot)


def ballon_volley(k, centre, r, rot, tons=("#f1ead8", "#d8ab4a", "#3d5f86")):
    """Ballon de volley : six faces de trois bandes, chaque face tournée d'un quart de tour."""
    debut, n = len(k.parts), 6
    for axe in range(3):
        for s in (-1, 1):
            u, v, w = Vector([float(i == (axe + 1) % 3) for i in range(3)]), Vector([float(i == (axe + 2) % 3) for i in range(3)]), Vector([s * float(i == axe) for i in range(3)])
            for b in range(3):
                bords = [math.tan(math.pi / 4 * (-1 + 2 * (b + j / 2) / 3)) for j in range(3)]
                P = [[(w + u * math.tan(math.pi / 4 * (-1 + 2 * i / n)) + v * y).normalized() * r for i in range(n + 1)] for y in bords]
                k.sheet(P, "lib_accent", flip=s < 0, color=tons[0] if b != 1 else tons[1 + (axe + (s > 0)) % 2], soft=True)
    k.group(debut, centre, rot)


@piece("ballons", "Panier de ballons", "leisure", "decor", variants=[METAL[1], METAL[0], ("sauge", "Vert sauge", "#7f9078"), ("ocre", "Ocre", "#c08a3c")], styles=["scandinave", "industriel", "contemporain"],
       tags=["ballons", "ballon", "basket", "football", "volley", "panier", "rangement", "sport", "garage", "entrée", "chambre d'enfant", "jardin"])
def ballons(k):
    c, haut, r0, r1, n = "tint_lacquer", 0.36, 0.158, 0.2, 20
    for z, e in ((0.006, 0.0045), (0.125, 0.0028), (0.24, 0.0028), (haut, 0.0058)):                   # cercles de fil
        r = r0 + (r1 - r0) * z / haut
        k.tube([(r * math.cos(t), r * math.sin(t), z) for t in (math.tau * i / 28 for i in range(28))], e, c, seg=6, closed=True)
    k.strands([[((r0 + (r1 - r0) * z / haut + 0.004) * math.cos(t), (r0 + (r1 - r0) * z / haut + 0.004) * math.sin(t), z) for z in (0.006, haut)] for t in (math.tau * i / n for i in range(n))], 0.0024, c, seg=5)
    k.strands([[(x, -math.sqrt(r0 * r0 - x * x), 0.007), (x, math.sqrt(r0 * r0 - x * x), 0.007)] for x in (-0.12, -0.08, -0.04, 0, 0.04, 0.08, 0.12)], 0.0024, c, seg=4)
    for s in (-1, 1):                                                                                 # anses gainées de bois
        k.tube([(s * r1, -0.06, haut), (s * (r1 + 0.012), -0.052, haut + 0.05), (s * (r1 + 0.012), 0.052, haut + 0.05), (s * r1, 0.06, haut)], 0.0045, c, seg=6, smooth=0.03)
        k.tube([(s * (r1 + 0.012), -0.04, haut + 0.05), (s * (r1 + 0.012), 0.04, haut + 0.05)], [0.011, 0.011], "lib_oak", seg=10)
    ballon_basket(k, (-0.044, 0.02, 0.131), 0.12, (20, 35, 10))
    pose = len(k.parts)
    ballon(k, 0, 0, 0.11, "#2f3236")
    k.group(pose, (0.072, -0.032, 0.322 - 0.11))
    ballon_volley(k, (-0.105, 0.022, 0.4315), 0.105, (28, -22, 40))


# --------------------------------------------------------------------------- skateboard

def planche_skate(u: float, v: float, creux=0.0) -> tuple[float, float, float]:
    """Point du plateau (u le long, v de -1 à 1 en travers), à `creux` sous le dessus."""
    a = abs(u)
    demi = 0.1025 * math.sqrt(max(0.012, 1 - (max(0.0, a - 0.3) / 0.1005) ** 2))
    t = max(0.0, a - 0.225)
    return u, v * demi, 0.42 * t * t / (t + 0.03) + 0.007 * v * v - creux


@piece("skateboard", "Skateboard appuyé au mur", "leisure", "decor", variants=[("petrole", "Bleu pétrole", "#2f5a66"), ("rouge", "Rouge brique", "#a5402f"), ("ocre", "Ocre", "#d0973a"), ("noir", "Noir", "#2c2d30")],
       styles=["industriel", "retro", "contemporain"], tags=["skateboard", "skate", "planche à roulettes", "glisse", "sport", "ado", "chambre", "entrée", "garage", "extérieur"])
def skateboard(k):
    U = [-0.4 * math.cos(math.pi * i / 26) for i in range(27)]
    V = [-1 + i / 3 for i in range(7)]
    k.sheet([[planche_skate(u, v) for u in U] for v in V], "lib_pine", thick=0.0105)                   # sept plis d'érable
    k.sheet([[planche_skate(u * 0.997, v * 0.99, -0.0006) for u in U] for v in V], "lib_rubber")       # antidérapant
    k.sheet([[planche_skate(u, v * 0.985, 0.0111) for v in V] for u in (-0.262, -0.235, -0.12, 0, 0.12, 0.235, 0.262)], "tint_lacquer")   # dessous peint, les deux bouts en bois nu
    for u0, large, couleur in ((-0.13, 0.03, IVOIRE), (-0.09, 0.03, OCRE), (-0.05, 0.03, CORAIL), (0.05, 0.03, CORAIL), (0.09, 0.03, OCRE), (0.13, 0.03, IVOIRE)):   # bandes en biais
        k.sheet([[planche_skate(u + 0.055 * v, v * 0.985, 0.0117) for v in V] for u in (u0 - large / 2, u0 + large / 2)], "lib_accent", color=couleur)
    for s in (-1, 1):                                                                                 # essieux, gommes, roues
        x = s * 0.19
        k.box((0.08, 0.056, 0.007), (x, 0, -0.018), "lib_chrome", r=0.0015, seg=1)
        k.prism([(-0.056, -0.05), (0.056, -0.05), (0.056, -0.041), (0.02, -0.03), (-0.02, -0.03), (-0.056, -0.041)], 0.02, (x - 0.01, 0, 0), "lib_chrome", r=0.003, rot=(90, 0, 90))
        k.cyl(0.013, 0.013, 0.0135, (x - s * 0.018, 0, -0.0315), "lib_accent", seg=10, color=OCRE)
        k.tube([(x - s * 0.018, 0, -0.018), (x - s * 0.018, 0, -0.046)], 0.0045, "lib_chrome", seg=6)
        k.prism([(x - s * 0.034, -0.018), (x - s * 0.002, -0.018), (x + s * 0.004, -0.044), (x - s * 0.026, -0.036)][::s], 0.016, (0, 0.008, 0), "lib_chrome", r=0.002, rot=(90, 0, 0))
        k.tube([(x, -0.103, -0.046), (x, 0.103, -0.046)], 0.004, "lib_chrome", seg=7)
        for q in (-1, 1):
            k.lathe([(0.006, -0.014), (0.012, -0.0165), (0.021, -0.0165), (0.0265, -0.011), (0.0265, 0.011), (0.021, 0.0165), (0.012, 0.0165), (0.006, 0.014)], (x, q * 0.083, -0.046), "lib_accent", 18, rot=(90, 0, 0), color="#efe8d6")
            k.cyl(0.006, 0.006, 0.006, (x, q * 0.097, -0.046), "lib_chrome", seg=6, rot=(-90 * q, 0, 0), bevel=0)
            for dx in (-0.027, 0.027):
                k.cyl(0.0042, 0.0042, 0.0012, (x + dx, q * 0.02, 0.0005), "lib_chrome", seg=7, bevel=0)
    k.group(0, rot=(0, -90, -90))                                                                     # debout, les roues vers la pièce
    k.group(0, rot=(-13, 0, 0))


# --------------------------------------------------------------------------- trottinette

def axe_direction(z: float, y=0.0, avance=0.0) -> tuple[float, float, float]:
    """Point de la colonne de direction à la hauteur z."""
    return 0.39 - 0.2126 * (z - 0.2) + avance, y, z


def roue_pleine(k, x, z, r=0.1):
    """Roue de trottinette : bandage noir, flasque percé de cinq trous."""
    k.lathe([(r * 0.7, -0.012), (r * 0.88, -0.0145), (r * 0.98, -0.008), (r, 0), (r * 0.98, 0.008), (r * 0.88, 0.0145), (r * 0.7, 0.012)], (x, 0, z), "lib_rubber", 30, rot=(90, 0, 0))
    trous = [rond(0.043 * math.cos(a), 0.043 * math.sin(a), 0.0135, 9) for a in (math.tau * i / 5 for i in range(5))]
    k.holes(rond(0, 0, 0.0725, 30), trous, 0.014, (x, 0.007, z), "lib_accent", r=0.0015, rot=(90, 0, 0), color="#e8e4d8")
    k.lathe([(0.006, -0.021), (0.014, -0.02), (0.017, -0.008), (0.017, 0.008), (0.014, 0.02), (0.006, 0.021)], (x, 0, z), "lib_chrome", 12, rot=(90, 0, 0))


@piece("trottinette", "Trottinette pliante", "leisure", "decor", variants=[METAL[2], METAL[1], METAL[0], METAL[3]], styles=["contemporain", "industriel"],
       tags=["trottinette", "trot", "glisse", "déplacement", "sport", "ado", "entrée", "garage", "couloir", "extérieur"])
def trottinette(k):
    c, noir, chrome = "tint_lacquer", "lib_plastic_dark", "lib_chrome"
    roue_pleine(k, 0.43, 0.1)
    roue_pleine(k, -0.385, 0.1)
    plateau = adoucir([(-0.29, -0.036), (-0.235, -0.0625), (0.17, -0.0625), (0.24, -0.028), (0.24, 0.028), (0.17, 0.0625), (-0.235, 0.0625), (-0.29, 0.036)], 0.03, 3)
    k.prism(plateau, 0.024, (0, 0, 0.074), c, r=0.004)
    k.prism([(x * 0.93 - 0.004, y * 0.88) for x, y in plateau], 0.0014, (0, 0, 0.0978), "lib_rubber", r=0)
    aplats(k, [([(x, -0.036), (x + 0.012, -0.036), (x + 0.036, 0), (x + 0.012, 0.036), (x, 0.036), (x + 0.024, 0)], IVOIRE) for x in (-0.17, -0.135, -0.1)], (0, 0, 0.0998))
    for s in (-1, 1):                                                                                 # pattes arrière, fourche
        k.prism(adoucir([(-0.41, 0.09), (-0.24, 0.074), (-0.24, 0.096), (-0.29, 0.1), (-0.41, 0.114)], 0.01, 2), 0.006, (0, s * 0.0255 + 0.003, 0), c, r=0.0012, rot=(90, 0, 0))
        k.sweep([axe_direction(0.216, s * 0.026), (0.405, s * 0.0275, 0.17), (0.43, s * 0.0275, 0.092)], (0.008, 0.032), c, corner=0.003, smooth=0.03, n=1)
        for x in (-0.385, 0.43):
            k.cyl(0.0085, 0.0085, 0.007, (x, s * 0.03, 0.1), chrome, seg=6, rot=(-90 * s, 0, 0), bevel=0)
    k.box((0.05, 0.068, 0.022), axe_direction(0.205), c, r=0.006, seg=1, rot=(0, -12, 0))
    for x, r, a0, a1, mat in ((-0.385, 0.112, 40, 158, noir), (0.43, 0.111, 88, 172, noir)):           # garde-boue ; l'arrière sert de frein
        n = round((a1 - a0) / 12)
        k.sheet([[(x + (r + h) * math.cos(t), y, 0.1 + (r + h) * math.sin(t)) for y, h in ((-0.023, -0.008), (-0.017, 0), (0.017, 0), (0.023, -0.008))] for t in (math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1))], mat, thick=0.0025)
    k.sweep([(0.19, 0, 0.086), (0.265, 0, 0.098), (0.325, 0, 0.165), axe_direction(0.27)], (0.046, 0.034), c, corner=0.01, smooth=0.03)
    k.tube([axe_direction(0.216), axe_direction(0.345)], 0.0235, c, seg=14)
    k.tube([axe_direction(0.34), axe_direction(0.68)], 0.0195, c, seg=14)
    k.tube([axe_direction(0.66), axe_direction(0.945)], 0.0155, chrome, seg=12)
    for z in (0.35, 0.678):                                                                           # colliers et leurs leviers
        k.tube([axe_direction(z - 0.014), axe_direction(z + 0.014)], 0.0265, noir, seg=14)
        k.box((0.012, 0.02, 0.048), axe_direction(z - 0.026, 0.034), noir, r=0.004, seg=1, rot=(0, -12, 0))
    k.box((0.055, 0.026, 0.02), (0.282, 0, 0.128), "lib_accent", r=0.006, seg=1, rot=(0, -38, 0), color=BRIQUE)      # verrou de pliage
    x, _, z = axe_direction(0.95)
    k.tube([(x, -0.2, z), (x, 0.2, z)], 0.0125, chrome, seg=10)
    k.tube([axe_direction(0.93), axe_direction(0.966)], 0.0205, noir, seg=12)
    for s in (-1, 1):
        k.lathe([(0.021, 0), (0.021, 0.004), (0.0165, 0.006), (0.0175, 0.03), (0.0165, 0.055), (0.0175, 0.08), (0.0165, 0.104), (0.0185, 0.112), (0.01, 0.116), (0, 0.116)], (x, s * 0.098, z), noir, 12, rot=(-90 * s, 0, 0))
    k.lathe([(0.021, 0), (0.0205, 0.006), (0.015, 0.0135), (0.006, 0.0175), (0, 0.018)], (x, -0.06, z + 0.013), chrome, 14)   # sonnette
    k.tube([(-0.12, 0.045, 0.078), (-0.13, 0.068, 0.056), (-0.165, 0.125, 0.004)], 0.0055, noir, seg=7)
    k.group(0, rot=(-3.5, 0, 0))                                                                      # penchée sur sa béquille


# --------------------------------------------------------------------------- planche de surf

GABARIT = ((0, 0.066, 0.014, 0.044), (0.008, 0.09, 0.02, 0.043), (0.04, 0.122, 0.028, 0.038), (0.1, 0.16, 0.039, 0.027), (0.2, 0.205, 0.052, 0.014), (0.32, 0.238, 0.061, 0.005), (0.45, 0.256, 0.066, 0), (0.56, 0.26, 0.067, 0.001),
           (0.67, 0.25, 0.064, 0.007), (0.77, 0.224, 0.057, 0.021), (0.86, 0.176, 0.046, 0.044), (0.925, 0.126, 0.035, 0.07), (0.968, 0.08, 0.025, 0.092), (0.991, 0.041, 0.016, 0.107), (1, 0.01, 0.008, 0.113))
LONG = 2.02


def gabarit(s: float) -> tuple[float, float, float]:
    """Demi-largeur, épaisseur et cambrure du surf à la fraction s de sa longueur (0 = arrière), sans cassure."""
    i = max(j for j, g in enumerate(GABARIT[:-1]) if g[0] <= s)
    p, a, b, q = (GABARIT[min(max(j, 0), len(GABARIT) - 1)] for j in (i - 1, i, i + 1, i + 2))
    h = b[0] - a[0]
    t = (s - a[0]) / h
    pente = lambda u, v, j: (v[j] - u[j]) / (v[0] - u[0]) * h
    return tuple((2 * t ** 3 - 3 * t * t + 1) * a[j] + (t ** 3 - 2 * t * t + t) * pente(p, b, j) + (3 * t * t - 2 * t ** 3) * b[j] + (t ** 3 - t * t) * pente(a, q, j) for j in (1, 2, 3))


def tranche(s: float, e=0.0, n=18):
    """Coupe du surf à la fraction s : pont bombé, bords ronds ; e = surépaisseur."""
    w, h, b = gabarit(s)
    return [(LONG * s, (w + e) * math.copysign(abs(c) ** 0.86, c), b + h / 2 + (h / 2 + e) * math.copysign(abs(q) ** 0.8, q)) for c, q in ((math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n))]


def pont(s: float, v: float, e=0.0008) -> tuple[float, float, float]:
    """Point du dessus du surf, v de -1 à 1 en travers."""
    w, h, b = gabarit(s)
    return LONG * s, v * w, b + h / 2 + h / 2 * (1 - min(1.0, abs(v)) ** 2.33) ** 0.4 + e


@piece("planche_surf", "Planche de surf", "leisure", "decor", variants=[("ecume", "Écume", "#efeee6"), ("lagon", "Lagon", "#5f9ba3"), ("corail", "Corail", "#cc7357"), ("soleil", "Soleil", "#dcae52")],
       styles=["bord-de-mer", "contemporain", "retro"], tags=["surf", "planche de surf", "plage", "océan", "glisse", "sport", "déco murale", "salon", "chambre", "entrée", "garage"])
def planche_surf(k):
    resine = "tint_lacquer"
    pas = [0, 0.004, 0.014, 0.03, 0.055, 0.09, 0.13, 0.18, 0.24, 0.3, 0.37, 0.44, 0.51, 0.58, 0.65, 0.71, 0.77, 0.82, 0.865, 0.9, 0.93, 0.955, 0.975, 0.989, 1]
    k.loft([tranche(s) for s in pas], resine, soft=True)
    for s0, s1, couleur in ((0.6, 0.606, NUIT), (0.614, 0.66, CORAIL), (0.668, 0.7, OCRE), (0.708, 0.73, IVOIRE), (0.738, 0.744, NUIT)):
        k.loft([tranche(s0 + (s1 - s0) * i / 2, 0.0008) for i in range(3)], "lib_accent", caps=(False, False), color=couleur, soft=True)
    axe = [0.004, 0.03, 0.08, 0.15, 0.24, 0.34, 0.44, 0.54, 0.64, 0.73, 0.81, 0.88, 0.93, 0.965, 0.99]
    k.sheet([[(x, y, z) for x, _, z in (pont(s, 0, 0.0013) for s in axe)] for y in (-0.0028, 0.0028)], "lib_walnut", )      # latte centrale
    for v0, v1 in ((-0.86, -0.3), (-0.26, 0.26), (0.3, 0.86)):                                        # patin antidérapant en trois morceaux
        for s0, s1 in ((0.035, 0.085), (0.09, 0.14)):
            k.sheet([[pont(s0 + (s1 - s0) * i / 3, v0 + (v1 - v0) * j / 3, 0.0055 + (0.012 * (1 - i / 1.5) if s0 < 0.05 and i < 2 else 0)) for i in range(4)] for j in range(4)], "lib_rubber", thick=0.0052)
    for y, s0, cap in ((0, 0.055, 0), (-0.115, 0.135, 4), (0.115, 0.135, -4)):                        # trois dérives
        _, _, b = gabarit(s0 + 0.03)
        aileron = adoucir([(0, 0), (0.115, 0), (0.075, -0.05), (0.028, -0.105), (-0.012, -0.112), (0.006, -0.05)], 0.018, 3)
        k.prism(aileron[::-1], 0.007, (LONG * s0, y + 0.0035, b + 0.004), "lib_plastic_dark", r=0.0022, rot=(90, 0, cap))
    k.lathe([(0.013, 0), (0.013, 0.0014), (0.009, 0.0018), (0.008, -0.001), (0, -0.001)], pont(0.026, 0, 0.0004), "lib_plastic_dark", 12)
    k.group(0, rot=(0, -90, 90))                                                                      # debout, le pont vers la pièce
    k.group(0, rot=(-9, 0, 0))
    # la cordelette de sécurité, enroulée au sol
    boucle = [(0.12 * math.cos(t) + 0.1, 0.075 * math.sin(t) - 0.12 - 0.006 * t, 0.0045 + 0.0006 * t) for t in (math.pi * 0.9 + math.tau * 1.6 * i / 26 for i in range(27))]
    k.tube([pt for pt in ((0.0, -0.05, 0.07), (-0.012, -0.085, 0.05), (-0.03, -0.11, 0.012))] + boucle, 0.0036, "lib_rubber", seg=6)
    x, y, _ = boucle[-1]
    k.loft([[(x + 0.03 + a, y - 0.012 + b, z) for a, b in ((0.036 * math.cos(t), 0.03 * math.sin(t)) for t in (math.tau * i / 16 for i in range(16)))] for z in (0, 0.048)] + [
        [(x + 0.03 + a, y - 0.012 + b, z) for a, b in ((0.031 * math.cos(t), 0.025 * math.sin(t)) for t in (math.tau * i / 16 for i in range(16)))] for z in (0.048, 0.001)], "lib_rubber", caps=(False, False))


# --------------------------------------------------------------------------- sac de sport

def flanc_sac(x: float, e=0.0, n=24):
    """Coupe du sac à l'abscisse x : fond posé à plat, dessus un peu affaissé au milieu ; e = distance à la toile."""
    bout = max(0.0, (abs(x) - 0.235) / 0.04)
    a, h = 0.142 * (1 - 0.1 * bout ** 2) + e, 0.268 - 0.02 * math.cos(math.pi * x / 0.56) ** 2 - 0.02 * bout ** 2
    return [(x, a * math.copysign(abs(c) ** 0.78, c), max(0.0025 - e, h / 2 + (h / 2 + e) * math.copysign(abs(q) ** 0.82, q))) for c, q in ((math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n))]


@piece("sac_sport", "Sac de sport en toile", "leisure", "decor", variants=[("marine", "Bleu marine", "#33445c"), ("kaki", "Kaki", "#6d7055"), ("anthracite", "Anthracite", "#3d3f42"), ("terracotta", "Terracotta", "#a8624a")],
       styles=["contemporain", "industriel"], tags=["sac de sport", "sac", "sac de voyage", "week-end", "sport", "gym", "bagage", "entrée", "chambre", "garage"])
def sac_sport(k):
    toile, sangle = "tint_weave", "#2b2c2f"
    corps = k.loft([flanc_sac(x) for x in (-0.275, -0.268, -0.252, -0.22, -0.17, -0.11, -0.055, 0, 0.055, 0.11, 0.17, 0.22, 0.252, 0.268, 0.275)], toile, soft=True)
    k.rumple(corps, 0.007, 0.085)
    for x in (-0.262, 0.262):                                                                         # passepoil des bouts
        k.tube(flanc_sac(x, 0.0015), 0.0038, "lib_accent", seg=6, closed=True, color=sangle)
    for s in (-1, 1):                                                                                 # sangles qui font le tour, puis les poignées
        k.loft([flanc_sac(s * 0.115 + d, 0.0048) for d in (-0.018, 0, 0.018)], "lib_accent", caps=(False, False), color=sangle)
        k.sweep([(-0.115, s * 0.093, 0.236), (-0.112, s * 0.082, 0.285), (-0.075, s * 0.045, 0.345), (0, s * 0.017, 0.366), (0.075, s * 0.045, 0.345), (0.112, s * 0.082, 0.285), (0.115, s * 0.093, 0.236)], (0.034, 0.0035), "lib_accent",
                up=(0, -s, 0.6), smooth=0.035, tip=0, n=1, color=sangle)
    k.loft([[(x, a * 0.5, 0.366 + b * 0.5) for a, b in oval(w, h, 12, 2.6)] for x, w, h in ((-0.055, 0.07, 0.03), (-0.052, 0.084, 0.042), (0.052, 0.084, 0.042), (0.055, 0.07, 0.03))], "lib_rubber")
    haut = [(x, max(z for _, _, z in flanc_sac(x))) for x in (-0.262, -0.24, -0.2, -0.15, -0.1, -0.05, 0, 0.05, 0.1, 0.15, 0.2, 0.24, 0.262)]
    for demi, e, mat, color in ((0.019, 0.0068, "lib_accent", sangle), (0.0036, 0.0078, "lib_chrome", "#b9bcbe")):   # fermeture à glissière
        k.sheet([[(x, y, z + e - 0.0012 * (abs(y) / 0.019)) for x, z in haut] for y in (-demi, 0, demi)], mat, color=color)
    k.box((0.02, 0.013, 0.006), (0.19, 0, haut[10][1] + 0.0072), "lib_chrome", r=0.002, seg=1)
    k.box((0.034, 0.007, 0.0025), (0.215, 0.002, haut[10][1] + 0.0098), "lib_chrome", r=0.001, seg=1, rot=(0, 9, 8))
    # poche avant à rabat, anneaux, bandoulière posée devant
    debut = len(k.parts)
    k.box((0.178, 0.02, 0.118), (0, 0, 0), toile, r=0.009)
    k.box((0.184, 0.024, 0.045), (0, -0.0015, 0.078), toile, r=0.008, seg=1, color="#d8d8d8")
    k.box((0.022, 0.003, 0.06), (0, -0.0148, 0.052), "lib_accent", r=0.001, seg=1, color=sangle)
    k.box((0.03, 0.006, 0.018), (0, -0.0165, 0.06), "lib_rubber", r=0.002, seg=1)
    k.group(debut, (0, -0.136, 0.068), (-4, 0, 0))
    for s in (-1, 1):
        k.tube([(s * 0.281, 0.017 * math.cos(t), 0.205 + 0.013 * math.sin(t)) for t in (math.tau * i / 14 for i in range(14))], 0.0024, "lib_chrome", seg=6, closed=True)
        k.box((0.012, 0.03, 0.05), (s * 0.276, 0, 0.212), "lib_accent", r=0.002, seg=1, color=sangle)
    demi = [(0.284, -0.004, 0.192), (0.302, -0.05, 0.13), (0.312, -0.12, 0.05), (0.27, -0.2, 0.007), (0.15, -0.238, 0.0035)]
    k.sweep([(-x, y, z) for x, y, z in demi] + [(0, -0.246, 0.0035)] + demi[::-1], (0.034, 0.003), "lib_accent", up=(0, -0.35, 1), smooth=0.028, tip=0, n=1, color=sangle)
    k.prism(rounded_rect(0.17, 0.062, 0.028, 4), 0.012, (0, -0.246, 0.0045), "lib_rubber", r=0.004)
    boule(k, 0.006, (0.05, -0.246, 0.016), "lib_chrome", sz=0.4, seg=8, n=5)
