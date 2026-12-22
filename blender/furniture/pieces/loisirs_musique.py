"""Musique et création : guitares, ukulélé, batterie, clavier, pupitre, chevalet de peintre, machine à coudre.

Une guitare se construit à plat (x en travers, y le long depuis le bas de la caisse, z vers l'avant depuis la table), puis se dresse d'un bloc.
"""
import math

from mathutils import Vector

from kit import at_z, piece, rounded_rect, smooth_path
from pieces.enfant import boule
from pieces.loisirs import BRIQUE, ENCRE, IVOIRE, NUIT, OCRE, SAPIN, adoucir, aplats, decale, pave, rond
from pieces.rangements import BOIS

EBENE = "#6b564a"                                                                                     # sur lib_walnut : touche et chevalet presque noirs
FINITIONS = [("naturel", "Naturel", "#d0a468"), ("acajou", "Acajou", "#7d452b"), ("noir", "Noir", "#2b2a2b"), ("nuit", "Bleu nuit", "#2f4562")]


# --------------------------------------------------------------------------- guitares

def lisse(points, pas: float) -> list[tuple[float, float]]:
    """Contour fermé (x, y) passant en douceur par les points."""
    return [(p.x, p.y) for p in smooth_path([(x, y, 0) for x, y in points], pas, True)]


def galbe(demi, pas=0.017) -> list[tuple[float, float]]:
    """Contour d'une caisse symétrique ; demi = [(y, demi-largeur), …] de bas en haut, nulle aux deux bouts."""
    return lisse([(w, y) for y, w in demi] + [(-w, y) for y, w in demi[-2:0:-1]], pas)


def symetrique(demi) -> list[tuple[float, float]]:
    """Contour (x, y) d'une tête symétrique, donné par sa moitié droite de bas en haut."""
    return list(demi) + [(-x, y) for x, y in reversed(demi) if x > 0]


def repere(base, lean: float):
    """Passe du plan de la guitare à la pièce : guitare posée en `base`, penchée de `lean` degrés vers l'arrière."""
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    return lambda x, y, z: Vector((base[0] + x, base[1] + y * s - z * c, base[2] + y * c + z * s))


def caisse(k, contour, ep, trou, rosace):
    """Caisse acoustique : dos et éclisses, table percée, rosace [(retrait, retrait, couleur), …], filets de bord."""
    y, r = trou
    k.prism(contour, ep - 0.005, (0, 0, -ep), "lib_walnut", r=0)
    k.holes(contour, [rond(0, y, r, 22)], 0.0046, (0, 0, -0.0046), "tint_oak", r=0)
    aplats(k, [(rond(0, y, r + 0.003, 22), "#15100c")], (0, 0, -0.0042))
    for a, b, couleur in rosace:
        k.ring(r + a, r + b, (0, y, 0.0006), "lib_accent", n=26, color=couleur)
    bord = decale(contour, 0.0009)
    for anneaux in ([at_z(bord, -0.0054), at_z(bord, 0.0005), at_z(decale(contour, -0.0022), 0.0006)], [at_z(bord, -ep - 0.0004), at_z(bord, 0.0034 - ep)]):
        k.loft(anneaux, "lib_accent", caps=(False, False), color=IVOIRE)


def manche(k, etapes, mat, dessus=0.001):
    """Manche au dos arrondi ; etapes = [(y, largeur, épaisseur), …], son dessus plat en z = dessus."""
    k.loft([[(w / 2 * math.cos(a), y, dessus + e * math.sin(a)) for a in (math.pi * (1 + i / 8) for i in range(9))] for y, w, e in etapes], mat, grain=1)


def touche(k, chevalet, sillet, y0, large, frettes, z=0.0006, reperes=(3, 5, 7, 9, 12, 15), bois="lib_walnut", ton=EBENE):
    """Touche trapézoïdale, frettes à leurs vraies places, repères, sillet ; large = (au sillet, au bout)."""
    w1, w0 = large
    k.prism([(-w0 / 2, y0), (w0 / 2, y0), (w1 / 2, sillet), (-w1 / 2, sillet)], 0.006, (0, 0, z), bois, r=0.0012, color=ton)
    case = [chevalet + (sillet - chevalet) * 2 ** (-i / 12) for i in range(frettes + 1)]
    bord = [(w1 + (w0 - w1) * (sillet - y) / (sillet - y0)) / 2 - 0.0006 for y in case]
    k.strands([[(-b, y, z + 0.0062), (b, y, z + 0.0062)] for b, y in zip(bord[1:], case[1:])], 0.0009, "lib_chrome", seg=3)
    if reperes:
        aplats(k, [(rond(dx, (case[i - 1] + case[i]) / 2, 0.003, 7), IVOIRE) for i in reperes for dx in ((-0.011, 0.011) if i == 12 else (0,))], (0, 0, z + 0.0067))
    k.box((w1, 0.0045, 0.0092), (0, sillet + 0.00225, z), "lib_accent", r=0.0008, seg=1, color=IVOIRE)


def tete(k, sillet, contour, postes, bord, bois, teinte, angle=14.0, ep=0.014, bouton=("lib_chrome", None)):
    """Tête à mécaniques sur les côtés, penchée vers l'arrière ; postes = [(x, y), …], bord = distance des boutons. Rend les points d'accroche des cordes."""
    debut, a = len(k.parts), math.radians(angle)
    k.prism(contour, ep, (0, 0, -ep), bois, r=0.002)
    aplats(k, [(decale(contour, -0.0021), None)], (0, 0, 0.0006), mat=teinte)                          # placage de la teinte de la table
    aplats(k, [(rond(x, y, 0.0058, 9), None) for x, y in postes], (0, 0, 0.0012), mat="lib_chrome")
    for x, y in postes:
        s = math.copysign(1, x)
        k.cyl(0.0031, 0.0028, 0.0115, (x, y, 0.001), "lib_chrome", seg=7, bevel=0.0008)
        k.box((0.02, 0.019, 0.009), (x + s * 0.004, y, -ep - 0.0092), "lib_chrome", r=0)
        k.tube([(x + s * 0.012, y, -ep - 0.005), (s * (bord - 0.004), y, -ep - 0.005)], 0.002, "lib_chrome", seg=6)
        k.box((0.011, 0.017, 0.013), (s * bord, y, -ep - 0.0115), bouton[0], r=0.0035, seg=1, color=bouton[1])
    k.group(debut, (0, sillet + 0.004, 0), (-angle, 0, 0))
    return [(x, sillet + 0.004 + y * math.cos(a) + 0.008 * math.sin(a), 0.008 * math.cos(a) - y * math.sin(a)) for x, y in postes]


def cordes(k, chevalet, sillet, ecart, z, fins, mat="lib_chrome", r=0.00065):
    """Cordes tendues du chevalet au sillet, puis jusqu'à leurs mécaniques ; ecart et z = (au sillet, au chevalet), fins = points d'arrivée."""
    rangs = [i / (len(fins) - 1) - 0.5 for i in range(len(fins))]
    k.strands([[(q * ecart[1], chevalet - 0.012, z[1] - 0.005), (q * ecart[1], chevalet, z[1]), (q * ecart[0], sillet, z[0]), fin] for q, fin in zip(rangs, fins)], r, mat, seg=3,
              color=None if mat == "lib_chrome" else "#efe6d2")


def stand(k, monde, x, y, ep, appui, tube="lib_metal_black", mousse="lib_rubber"):
    """Stand tubulaire gainé de mousse : la caisse, d'épaisseur ep, repose en (±x, y) et s'adosse à la hauteur `appui`."""
    dos, milieu = -ep - 0.0145, monde(0, 0, 0).x
    hauts = [monde(s * 0.066, appui, dos) for s in (-1, 1)]
    k.tube(hauts, 0.0135, mousse, seg=10)
    for s, haut in zip((-1, 1), hauts):
        bas = monde(s * x, y - 0.0225, dos + 0.006)
        k.tube([haut, monde(s * (x - 0.004), y + 0.1, dos - 0.002), bas, (milieu + s * (x + 0.035), bas.y - 0.09, 0.03), (milieu + s * (x + 0.055), bas.y - 0.19, 0.0115)], 0.008, tube, seg=8, smooth=0.045)
        k.tube([haut, (milieu + s * 0.13, haut.y + 0.2, 0.0115)], 0.008, tube, seg=8)
        for p, q in (((milieu + s * (x + 0.049), bas.y - 0.16, 0.0145), (milieu + s * (x + 0.057), bas.y - 0.2, 0.0112)), (haut.lerp(Vector((milieu + s * 0.13, haut.y + 0.2, 0.0115)), 0.93), (milieu + s * 0.131, haut.y + 0.203, 0.0112))):
            k.tube([p, q], 0.0112, "lib_rubber" if mousse == "lib_rubber" else tube, seg=8)           # embouts
        k.tube([monde(s * x, y - 0.0135, dos), monde(s * x, y - 0.0135, 0.004), monde(s * x, y - 0.004, 0.0145), monde(s * x, y + 0.026, 0.0165)], [0.0125, 0.0125, 0.0125, 0.0118], mousse, seg=9)


def crochet(k, y, dos, prise):
    """Support mural : platine de bois et fourche gainée sous la tête ; dos = plan du mur, prise = demi-écart."""
    k.plate(0.06, 0.11, 0.018, (0, y + 0.008, dos), "lib_oak", corner=0.014, r=0.003)
    for dy in (-0.034, 0.05):
        k.cyl(0.004, 0.004, 0.0015, (0, y + dy, dos + 0.0178), "lib_chrome", seg=8, bevel=0.0006)
    k.tube([(0, y, dos + 0.015), (0, y, dos + 0.045)], 0.0055, "lib_chrome", seg=8)
    f = [(prise + 0.007, y + 0.004, 0.015), (prise + 0.002, y, 0.002), (prise, y, dos + 0.062)]
    k.tube([(-a, b, c) for a, b, c in f] + [(0, y, dos + 0.045)] + f[::-1], 0.0062, "lib_rubber", seg=8, smooth=0.014)


FOLK = ((0, 0), (0.003, 0.05), (0.016, 0.105), (0.05, 0.158), (0.1, 0.19), (0.145, 0.198), (0.19, 0.19), (0.24, 0.163), (0.285, 0.1405), (0.325, 0.1345), (0.365, 0.139), (0.405, 0.1455), (0.44, 0.144), (0.47, 0.128), (0.492, 0.094), (0.5025, 0.05), (0.505, 0))
CLASSIQUE = ((0, 0), (0.003, 0.045), (0.015, 0.095), (0.045, 0.145), (0.09, 0.177), (0.135, 0.185), (0.18, 0.176), (0.225, 0.15), (0.265, 0.125), (0.3, 0.117), (0.335, 0.122), (0.375, 0.135), (0.41, 0.1395), (0.44, 0.131), (0.466, 0.103), (0.482, 0.06), (0.487, 0))
UKULELE = ((0, 0), (0.003, 0.035), (0.014, 0.066), (0.036, 0.09), (0.066, 0.1), (0.095, 0.0955), (0.125, 0.08), (0.15, 0.067), (0.172, 0.0655), (0.195, 0.071), (0.22, 0.0765), (0.243, 0.0745), (0.262, 0.062), (0.274, 0.038), (0.278, 0))


@piece("guitare_folk", "Guitare folk sur stand", "leisure", "decor", variants=FINITIONS, styles=["scandinave", "classique", "retro", "contemporain"],
       tags=["guitare", "guitare folk", "guitare acoustique", "musique", "instrument", "stand", "salon", "chambre", "bureau"])
def guitare_folk(k):
    chevalet, sillet, bois = 0.216, 0.864, "lib_walnut"
    caisse(k, galbe(FOLK), 0.1, (0.362, 0.0505), ((0.0025, 0.0042, "#2a1c14"), (0.0056, 0.0104, IVOIRE), (0.0118, 0.0136, "#2a1c14")))
    protege = lisse([(0.0668, 0.37), (0.065, 0.35), (0.0592, 0.331), (0.0482, 0.3155), (0.035, 0.304), (0.037, 0.275), (0.052, 0.244), (0.08, 0.223), (0.105, 0.232), (0.113, 0.262), (0.105, 0.302), (0.086, 0.34)], 0.014)
    k.prism(protege, 0.0014, (0, 0, 0.0001), "lib_accent", r=0.0004, color="#3a241b")
    k.prism(adoucir(symetrique([(0.074, -0.013), (0.082, -0.004), (0.078, 0.008), (0.04, 0.012), (0.026, 0.018)]), 0.006, 2), 0.0085, (0, chevalet - 0.006, 0.0002), bois, r=0.002, color=EBENE)
    k.box((0.074, 0.003, 0.0055), (0, chevalet, 0.0085), "lib_accent", r=0.0008, seg=1, color=IVOIRE)
    for i in range(6):
        k.cyl(0.0034, 0.0027, 0.0036, (0.011 * (i - 2.5), chevalet - 0.0125, 0.0086), "lib_accent", seg=6, bevel=0.0008, color=IVOIRE)
    k.lathe([(0.004, -0.004), (0.0035, 0.004), (0.0065, 0.006), (0.006, 0.0095), (0, 0.01)], (0, 0.001, -0.05), "lib_chrome", 9, rot=(90, 0, 0))     # attache de sangle
    manche(k, [(0.499, 0.057, 0.085), (0.512, 0.057, 0.07), (0.53, 0.0565, 0.036), (0.556, 0.0555, 0.0235), (0.7, 0.05, 0.021), (0.852, 0.0445, 0.019), (0.873, 0.0442, 0.016)], bois)
    touche(k, chevalet, sillet, 0.424, (0.0445, 0.058), 20)
    contour = adoucir(symetrique([(0.0215, 0), (0.0235, 0.016), (0.034, 0.04), (0.0378, 0.155), (0.03, 0.173), (0.012, 0.179), (0, 0.171)]), 0.007, 2)
    fins = tete(k, sillet, contour, [(-0.0205, y) for y in (0.052, 0.09, 0.128)] + [(0.0205, y) for y in (0.128, 0.09, 0.052)], 0.047, bois, "tint_oak")
    cordes(k, chevalet, sillet, (0.036, 0.055), (0.0102, 0.0144), fins)
    base = (0, -0.05, 0.115)
    k.group(0, base, (77, 0, 0))
    stand(k, repere(base, 13), 0.09, 0.0118, 0.1, 0.33)


@piece("guitare_murale", "Guitare classique au mur", "leisure", "decor", mount="wall", mount_height=0.95, variants=[("epicea", "Épicéa", "#dcb878"), ("cedre", "Cèdre", "#a8693f"), ("noyer", "Noyer", "#6d452b"), ("noir", "Noir", "#2b2a2b")],
       styles=["classique", "mediterraneen", "scandinave", "retro"], tags=["guitare", "guitare classique", "guitare murale", "support mural", "musique", "instrument", "décoration murale", "salon", "chambre", "bureau"])
def guitare_murale(k):
    chevalet, sillet, bois, ep = 0.158, 0.808, "lib_walnut", 0.096
    caisse(k, galbe(CLASSIQUE), ep, (0.326, 0.0425), ((0.0022, 0.004, "#2a1c14"), (0.005, 0.009, "#a5653a"), (0.0098, 0.0128, "#3d6b58"), (0.0136, 0.0176, "#a5653a"), (0.0186, 0.0204, "#2a1c14")))
    k.box((0.188, 0.028, 0.0045), (0, chevalet - 0.004, 0.0002), bois, r=0.0015, seg=1, color=EBENE)
    k.box((0.086, 0.028, 0.0095), (0, chevalet - 0.004, 0.0002), bois, r=0.002, seg=1, color=EBENE)
    for dy, h in ((0.0, 0.0128), (-0.0125, 0.0112)):                                                  # sillet du chevalet, bloc d'attache
        k.box((0.081, 0.0028, h), (0, chevalet + dy, 0.0002), "lib_accent", r=0.0007, seg=1, color=IVOIRE)
    manche(k, [(0.481, 0.063, 0.082), (0.494, 0.063, 0.068), (0.512, 0.0625, 0.036), (0.54, 0.0615, 0.0245), (0.68, 0.0565, 0.022), (0.798, 0.0525, 0.02), (0.817, 0.0522, 0.017)], bois)
    touche(k, chevalet, sillet, 0.373, (0.0525, 0.063), 19, reperes=())
    # tête ajourée : deux fentes, rouleaux d'ivoire, boutons vers l'arrière
    debut, angle = len(k.parts), 14
    contour = adoucir(symetrique([(0.026, 0), (0.0285, 0.02), (0.0378, 0.036), (0.0378, 0.172), (0.025, 0.187), (0.01, 0.182), (0, 0.191)]), 0.006, 2)
    fentes = [[(s * 0.0165 + x, 0.106 + y) for x, y in rounded_rect(0.016, 0.116, 0.0079, 3)] for s in (-1, 1)]
    for mat, h, z in ((bois, 0.018, -0.018), ("tint_oak", 0.0016, -0.0004)):
        k.holes(contour if mat == bois else decale(contour, -0.0006), fentes, h, (0, 0, z), mat, r=0.0006 if mat != bois else 0.002)
    for s in (-1, 1):
        k.box((0.0018, 0.118, 0.013), (s * 0.0386, 0.106, -0.0155), "lib_chrome", r=0.0006, seg=1)
        for y in (0.07, 0.106, 0.142):
            k.tube([(s * 0.0065, y, -0.009), (s * 0.0265, y, -0.009)], 0.0046, "lib_accent", seg=8, color=IVOIRE)
            k.tube([(s * 0.041, y, -0.004), (s * 0.041, y, -0.036)], 0.0021, "lib_chrome", seg=6)
            k.box((0.0105, 0.017, 0.012), (s * 0.041, y, -0.047), "lib_accent", r=0.0035, seg=1, color=IVOIRE)
    k.group(debut, (0, sillet + 0.004, 0), (-angle, 0, 0))
    c, q = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    accroches = [(-0.0205, 0.07), (-0.0165, 0.106), (-0.0125, 0.142), (0.0125, 0.142), (0.0165, 0.106), (0.0205, 0.07)]
    cordes(k, chevalet, sillet, (0.043, 0.058), (0.0104, 0.0136), [(x, sillet + 0.004 + y * c, -y * q - 0.0045 * c) for x, y in accroches], "lib_accent", 0.0008)
    crochet(k, sillet + 0.022, -ep - 0.014, 0.0375)
    k.group(0, rot=(90, 0, 0))


@piece("ukulele_mural", "Ukulélé à sa patère", "leisure", "decor", mount="wall", mount_height=1.25, variants=[("naturel", "Naturel", "#cc9c5e"), ("lagon", "Lagon", "#5d9aa0"), ("corail", "Corail", "#c86f54"), ("noir", "Noir", "#2c2b2c")],
       styles=["bord-de-mer", "scandinave", "retro"], tags=["ukulélé", "ukulele", "guitare", "musique", "instrument", "décoration murale", "enfant", "chambre", "salon"])
def ukulele_mural(k):
    chevalet, sillet, bois, ep = 0.082, 0.462, "lib_walnut", 0.064
    caisse(k, galbe(UKULELE, 0.0095), ep, (0.18, 0.0275), ((0.002, 0.0036, "#2a1c14"), (0.0048, 0.0078, IVOIRE), (0.009, 0.0104, "#2a1c14")))
    k.prism(adoucir(symetrique([(0.034, -0.011), (0.04, 0), (0.034, 0.009), (0.02, 0.011)]), 0.005, 2), 0.0075, (0, chevalet - 0.003, 0.0002), bois, r=0.0018, color=EBENE)
    k.box((0.05, 0.0026, 0.0042), (0, chevalet, 0.0076), "lib_accent", r=0.0006, seg=1, color=IVOIRE)
    manche(k, [(0.273, 0.043, 0.054), (0.283, 0.043, 0.044), (0.297, 0.0428, 0.026), (0.318, 0.042, 0.0185), (0.4, 0.039, 0.0165), (0.455, 0.0362, 0.0155), (0.47, 0.0358, 0.0125)], bois)
    touche(k, chevalet, sillet, 0.222, (0.036, 0.0435), 15, reperes=(5, 7, 10, 12))
    contour = adoucir(symetrique([(0.0178, 0), (0.0192, 0.012), (0.0275, 0.027), (0.0302, 0.094), (0.021, 0.111), (0.0085, 0.107), (0, 0.114)]), 0.006, 2)
    fins = tete(k, sillet, contour, [(-0.0165, 0.041), (-0.0165, 0.078), (0.0165, 0.078), (0.0165, 0.041)], 0.0385, bois, "tint_oak", ep=0.011, bouton=("lib_accent", IVOIRE))
    cordes(k, chevalet, sillet, (0.029, 0.041), (0.0102, 0.0124), fins, "lib_accent", 0.0008)
    # cordelette nouée sous la tête, passée sur une patère en bois tourné
    mur, haut = -ep - 0.008, sillet + 0.185
    k.lathe([(0, 0), (0.026, 0), (0.028, 0.003), (0.027, 0.008), (0.012, 0.012), (0.0095, 0.02), (0.0095, 0.045), (0.014, 0.05), (0.017, 0.058), (0.015, 0.066), (0, 0.069)], (0, haut, mur), "lib_oak", 20)
    k.tube([(0.0205, sillet + 0.017, 0.001), (0.0205, sillet + 0.018, -0.018), (-0.0205, sillet + 0.018, -0.018), (-0.0205, sillet + 0.017, 0.001)], 0.002, "lib_cord", seg=6, closed=True)
    k.tube([(-0.019, sillet + 0.018, -0.017), (-0.014, haut - 0.03, mur + 0.032), (-0.0112, haut + 0.002, mur + 0.034), (0, haut + 0.0118, mur + 0.034), (0.0112, haut + 0.002, mur + 0.034), (0.014, haut - 0.03, mur + 0.032), (0.019, sillet + 0.018, -0.017)],
           0.002, "lib_cord", seg=6, smooth=0.016)
    k.group(0, rot=(90, 0, 0))


# --------------------------------------------------------------------------- guitare électrique et son ampli

CORPS = ((0, 0), (0.07, 0.005), (0.125, 0.033), (0.157, 0.083), (0.159, 0.133), (0.137, 0.183), (0.118, 0.222), (0.119, 0.262), (0.136, 0.3), (0.1435, 0.328), (0.1405, 0.346), (0.126, 0.354), (0.104, 0.345), (0.068, 0.314), (0.03, 0.302),
         (-0.03, 0.318), (-0.066, 0.345), (-0.09, 0.378), (-0.112, 0.398), (-0.134, 0.4), (-0.149, 0.381), (-0.151, 0.345), (-0.138, 0.3), (-0.122, 0.255), (-0.122, 0.212), (-0.141, 0.165), (-0.163, 0.115), (-0.159, 0.065), (-0.125, 0.024), (-0.07, 0.004))
PLAQUE = ((0.029, 0.296), (0.06, 0.3), (0.092, 0.32), (0.114, 0.318), (0.11, 0.288), (0.099, 0.25), (0.101, 0.205), (0.119, 0.163), (0.132, 0.122), (0.124, 0.083), (0.095, 0.062), (0.06, 0.074), (0.044, 0.1), (0.041, 0.127),
          (-0.041, 0.127), (-0.064, 0.15), (-0.09, 0.2), (-0.096, 0.255), (-0.088, 0.3), (-0.064, 0.322), (-0.03, 0.31))


def caisse_pleine(k):
    """Guitare électrique à plat : corps, plaque, micros, chevalet, boutons, manche."""
    chrome = "lib_chrome"
    k.prism(lisse(CORPS, 0.021), 0.044, (0, 0, -0.044), "tint_lacquer", r=0.007)
    k.prism(lisse(PLAQUE, 0.019), 0.0024, (0, 0, 0.0002), "lib_accent", r=0, color="#ece5d3")
    for y, cap in ((0.15, -9), (0.196, 0), (0.242, 0)):
        k.box((0.084, 0.0175, 0.0064), (0, y, 0.0026), "lib_accent", r=0.003, seg=1, rot=(0, 0, cap), color=ENCRE)
        aplats(k, [(rond(-0.026 + 0.0104 * i, 0, 0.0022, 6), "#c9ccce") for i in range(6)], (0, y, 0.0094), (0, 0, cap))
    k.plate(0.08, 0.036, 0.004, (0, 0.108, 0.0002), chrome, corner=0.004, r=0.001, n=2)
    for i in range(6):
        k.box((0.0092, 0.02, 0.0078), (-0.026 + 0.0104 * i, 0.109, 0.004), chrome, r=0.001, seg=1)
    k.tube([(0.036, 0.112, 0.004), (0.04, 0.108, 0.024), (0.053, 0.14, 0.028), (0.057, 0.2, 0.024)], 0.0022, chrome, seg=6, smooth=0.018)              # vibrato
    boule(k, 0.0042, (0.0573, 0.203, 0.024), "lib_accent", seg=7, n=5, color=ENCRE)
    for x, y in ((0.083, 0.139), (0.104, 0.118), (0.108, 0.089)):
        k.lathe([(0.0115, 0), (0.0112, 0.004), (0.0085, 0.006), (0.008, 0.0135), (0, 0.014)], (x, y, 0.0026), "lib_accent", 12, color=ENCRE)
    k.tube([(0.062, 0.1, 0.002), (0.056, 0.108, 0.016)], [0.0028, 0.002], "lib_accent", seg=6, color=ENCRE)
    manche(k, [(0.285, 0.0565, 0.02), (0.345, 0.0555, 0.022), (0.5, 0.0505, 0.0205), (0.735, 0.0435, 0.0185), (0.772, 0.0425, 0.016)], "lib_oak", 0.0045)
    touche(k, 0.115, 0.763, 0.293, (0.0425, 0.0565), 22, z=0.0045, bois="lib_oak", ton="#5a3a28")
    contour = adoucir([(-0.0212, 0), (0.0212, 0), (0.0225, 0.02), (0.033, 0.036), (0.041, 0.066), (0.037, 0.1), (0.028, 0.145), (0.01, 0.182), (-0.018, 0.193), (-0.037, 0.178), (-0.0405, 0.15), (-0.0385, 0.035), (-0.026, 0.016)], 0.012, 3)
    fins = tete(k, 0.763, contour, [(-0.0225, 0.034 + 0.0245 * i) for i in range(6)], 0.053, "lib_oak", "tint_lacquer", angle=3, ep=0.013)
    cordes(k, 0.115, 0.763, (0.035, 0.052), (0.0142, 0.0152), fins)


def ampli(k, x, y, w=0.42, d=0.21, h=0.39):
    """Petit ampli : caisse gainée, toile de façade bordée d'un jonc, bandeau de réglages, poignée, coins de métal."""
    debut, noir, front = len(k.parts), "lib_plastic_dark", -d / 2
    k.box((w, d - 0.022, h - 0.014), (0, 0.011, 0.014), noir, r=0.012)
    k.holes(rounded_rect(w, h - 0.014, 0.012, 3), [pave(-w / 2 + 0.024, -0.164, w / 2 - 0.024, 0.09)], 0.022, (0, front + 0.022, 0.014 + (h - 0.014) / 2), noir, r=0.004, seg=2, rot=(90, 0, 0))
    zc = 0.014 + (h - 0.014) / 2
    k.box((w - 0.046, 0.004, 0.256), (0, front + 0.014, zc - 0.165), "lib_weave", r=0, color="#a69c86")
    jonc = [(sx * (w / 2 - 0.026), front + 0.0105, zc + z) for sx, z in ((-1, -0.162), (1, -0.162), (1, 0.088), (-1, 0.088))]
    k.tube(jonc, 0.0026, "lib_accent", seg=5, closed=True, color=IVOIRE)
    k.box((w - 0.05, 0.003, 0.05), (0, front - 0.0005, h - 0.074), "lib_chrome", r=0.001, seg=1)       # bandeau
    for i in range(5):
        k.lathe([(0.0115, 0), (0.0082, 0.005), (0.0074, 0.0155), (0, 0.016)], (-0.075 + 0.044 * i, front - 0.0018, h - 0.049), "lib_accent", 11, rot=(90, 0, 0), color=ENCRE)
    aplats(k, [([(0.044 * i + q * math.sin(a) + e * math.cos(a), q * math.cos(a) - e * math.sin(a)) for q, e in ((0.001, -0.0007), (0.0066, -0.0007), (0.0066, 0.0007), (0.001, 0.0007))], IVOIRE) for i, a in enumerate((-1.2, 0.3, 0.9, -0.4, 1.4))],
           (-0.075, front - 0.0184, h - 0.049), (90, 0, 0))
    aplats(k, [(rond(0.147, 0, 0.0036, 8), "#c5503f")], (0, front - 0.0032, h - 0.049), (90, 0, 0))     # voyant
    k.lathe([(0.009, 0), (0.009, 0.004), (0.0055, 0.005), (0.0045, 0.001)], (-0.152, front - 0.0018, h - 0.049), noir, 10, rot=(90, 0, 0))              # prise
    for sx in (-1, 1):
        for sz in (0.012, h - 0.026):
            k.box((0.03, 0.03, 0.028), (sx * (w / 2 - 0.0135), front + 0.0135, sz), "lib_chrome", r=0.0095, seg=1)
        k.box((0.026, 0.034, 0.007), (sx * 0.078, 0.01, h - 0.001), "lib_chrome", r=0.002, seg=1)
        for sy in (-1, 1):
            k.box((0.03, 0.03, 0.0145), (sx * (w / 2 - 0.045), sy * 0.07 + 0.005, 0), noir, r=0)
    k.sweep([(-0.078, 0.01, h + 0.004), (-0.062, 0.01, h + 0.02), (0, 0.01, h + 0.026), (0.062, 0.01, h + 0.02), (0.078, 0.01, h + 0.004)], (0.024, 0.008), noir, smooth=0.022, n=1)
    k.group(debut, (x, y, 0))


@piece("guitare_electrique_ampli", "Guitare électrique et ampli", "leisure", "decor", variants=[("lagon", "Bleu lagon", "#4f8390"), ("rouge", "Rouge cerise", "#8f2f2a"), ("creme", "Crème", "#e6dabb"), ("noir", "Noir", "#26272a")],
       styles=["retro", "industriel", "contemporain"], tags=["guitare électrique", "guitare", "ampli", "amplificateur", "rock", "musique", "instrument", "stand", "chambre", "salon", "garage"])
def guitare_electrique_ampli(k):
    base, noir = (-0.22, -0.03, 0.115), "lib_plastic_dark"
    caisse_pleine(k)
    k.group(0, base, (76, 0, 0))
    monde = repere(base, 14)
    stand(k, monde, 0.085, 0.0085, 0.044, 0.25, noir, noir)
    ampli(k, 0.24, 0.02)
    sortie, prise = monde(0.153, 0.07, -0.022), Vector((0.24 - 0.152, 0.02 - 0.105, 0.341))
    k.tube([sortie, sortie + Vector((0.026, -0.004, -0.004))], 0.0052, "lib_chrome", seg=8)
    k.tube([prise + Vector((0, -0.004, 0)), prise + Vector((0, -0.036, -0.002))], 0.0052, "lib_chrome", seg=8)
    k.tube([sortie + Vector((0.024, -0.004, -0.004)), sortie + Vector((0.05, -0.016, -0.03)), (-0.02, -0.12, 0.05), (-0.03, -0.21, 0.006), (0.03, -0.285, 0.0045), (0.12, -0.27, 0.0045), (0.13, -0.2, 0.0045), (0.06, -0.19, 0.0085), (0.03, -0.25, 0.0125),
            (0.09, -0.29, 0.05), (0.094, -0.2, 0.25), prise + Vector((0, -0.055, -0.012)), prise + Vector((0, -0.034, -0.002))], 0.0032, noir, seg=5, smooth=0.038)


# --------------------------------------------------------------------------- batterie

PEAU = "#f0ece1"


def fut(k, r, h, tirants, seg=26, coquille=0.045):
    """Fût debout, base en z = 0 : coque teintée, peau, deux cercles, tirants et coquilles."""
    k.lathe([(0, 0.003), (r, 0.003), (r, h - 0.003), (0, h - 0.003)], (0, 0, 0), "tint_lacquer", seg)
    aplats(k, [(rond(0, 0, r + 0.001, seg), PEAU)], (0, 0, h - 0.0016))
    for z in (0, h - 0.013):
        k.lathe([(r + 0.0004, z), (r + 0.0095, z), (r + 0.0062, z + 0.016), (r - 0.0006, z + 0.0155)], (0, 0, 0), "lib_chrome", seg)
    tour = [math.tau * (i + 0.5) / tirants for i in range(tirants)]
    k.strands([[((r + 0.0115) * math.cos(a), (r + 0.0115) * math.sin(a), z) for z in (0.004, h + 0.001)] for a in tour], 0.0026, "lib_chrome", seg=4, caps=True)
    for a in tour:
        k.box((0.013, 0.017, coquille), ((r + 0.006) * math.cos(a), (r + 0.006) * math.sin(a), (h - coquille) / 2), "lib_chrome", r=0, rot=(0, 0, math.degrees(a)))


def cymbale(k, r, at, rot=(0, 0, 0), seg=28):
    """Cymbale : dôme, pente douce, tranche fine, feutre et papillon."""
    debut = len(k.parts)
    k.lathe([(0.004, 0.0185), (r, -0.0052), (r, -0.0038), (r * 0.58, 0.0032), (0.052, 0.01), (0.033, 0.0185), (0.004, 0.0212)], (0, 0, 0), "lib_brass", seg)
    k.lathe([(0.01, 0.0195), (0.0125, 0.0245), (0.0105, 0.029), (0, 0.0295)], (0, 0, 0), "lib_accent", 12, color="#8f8a7f")
    k.box((0.022, 0.005, 0.011), (0, 0, 0.0295), "lib_chrome", r=0)
    k.group(debut, at, rot)


def trepied(k, x, y, r, z, haut, tour=0.0, tube=0.0115):
    """Pied à trois jambes, entretoises et embouts ; colonne coulissante jusqu'à `haut`."""
    chrome = "lib_chrome"
    for i in range(3):
        cap = tour + 120 * i
        c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        k.sweep([(x + 0.01 * c, y + 0.01 * s, z), (x + r * c, y + r * s, 0.013)], (0.019, 0.007), chrome, tip=0, n=1)
        k.strands([[(x + 0.012 * c, y + 0.012 * s, z * 0.4), (x + r * 0.55 * c, y + r * 0.55 * s, 0.013 + (z - 0.013) * 0.45)]], 0.0035, chrome, seg=4)
        k.tube([(x + (r - 0.018) * c, y + (r - 0.018) * s, 0.022), (x + (r + 0.012) * c, y + (r + 0.012) * s, 0.0105)], [0.0115, 0.0105], "lib_plastic_dark", seg=6)
    k.tube([(x, y, z * 0.3), (x, y, haut * 0.62)], tube, chrome, seg=9)
    k.tube([(x, y, haut * 0.6), (x, y, haut)], tube * 0.66, chrome, seg=8)
    k.tube([(x, y, haut * 0.6), (x, y, haut * 0.6 + 0.032)], tube + 0.005, "lib_plastic_dark", seg=8)


def grosse_caisse(k, r=0.28, h=0.4, y=0.05):
    """Grosse caisse couchée, peau de timbre vers l'avant, cercles de bois, griffes, ergots, pédale."""
    debut, chrome = len(k.parts), "lib_chrome"
    k.lathe([(0, 0.012), (r, 0.012), (r, h - 0.012), (0, h - 0.012)], (0, 0, 0), "tint_lacquer", 36)
    tour = [math.tau * (i + 0.5) / 8 for i in range(8)]
    aplats(k, [(rond(0, 0, r + 0.002, 36), PEAU), (rond(0, 0, r - 0.012, 36), "#2a2a2c", 1), (rond(0, 0, r - 0.034, 36), PEAU, 2), (rond(0.12, -0.1, 0.052, 18), "#8e9194", 3), (rond(0.12, -0.1, 0.046, 18), "#1b1b1d", 4)], (0, 0, h - 0.0105))
    aplats(k, [(rond(0, 0, r + 0.002, 36), PEAU)], (0, 0, 0.0105), (180, 0, 0))
    for z in (0, h - 0.036):
        k.lathe([(r + 0.002, z), (r + 0.017, z), (r + 0.017, z + 0.036), (r + 0.002, z + 0.036), (r + 0.002, z)], (0, 0, 0), "lib_oak", 36, color="#c7a27c")
    for a in tour:
        c, s, cap = math.cos(a), math.sin(a), math.degrees(a)
        for z in (-0.003, h - 0.037):
            k.box((0.02, 0.022, 0.04), ((r + 0.0095) * c, (r + 0.0095) * s, z), chrome, r=0, rot=(0, 0, cap))
        k.box((0.014, 0.02, 0.1), ((r + 0.007) * c, (r + 0.007) * s, h / 2 - 0.05), chrome, r=0.003, seg=1, rot=(0, 0, cap))
    k.strands([[((r + 0.017) * math.cos(a), (r + 0.017) * math.sin(a), z) for z in (0.02, h - 0.02)] for a in tour], 0.003, chrome, seg=4)
    zc = r + 0.0185
    k.group(debut, (0, y, zc), (90, 0, 0))
    for s in (-1, 1):                                                                                 # ergots
        k.tube([(s * 0.268, y - 0.25, zc + 0.04), (s * 0.3, y - 0.29, zc - 0.05), (s * 0.385, y - 0.385, 0.012)], 0.0065, chrome, seg=7)
        k.tube([(s * 0.378, y - 0.377, 0.022), (s * 0.388, y - 0.388, 0.006)], 0.0105, "lib_plastic_dark", seg=8)
    # pédale : semelle, montants, batte de feutre
    k.box((0.1, 0.3, 0.006), (0, y + 0.19, 0.002), chrome, r=0.002, seg=1)
    k.box((0.085, 0.2, 0.008), (0, y + 0.19, 0.05), chrome, r=0.003, seg=1, rot=(-21, 0, 0))
    for s in (-1, 1):
        k.tube([(s * 0.052, y + 0.085, 0.006), (s * 0.052, y + 0.085, 0.21)], 0.006, chrome, seg=6)
    k.tube([(-0.056, y + 0.085, 0.205), (0.056, y + 0.085, 0.205)], 0.006, chrome, seg=6)
    k.tube([(0, y + 0.085, 0.2), (0, y + 0.06, 0.31)], 0.004, chrome, seg=6)
    k.cyl(0.024, 0.024, 0.034, (0, y + 0.074, 0.3), "lib_accent", seg=12, bevel=0.005, rot=(90, 0, 0), color="#d9d2c2")


@piece("batterie", "Batterie cinq fûts", "leisure", "decor", budget=9000, variants=[("bordeaux", "Bordeaux", "#7c2a30"), ("nuit", "Bleu nuit", "#2c4566"), ("noir", "Noir", "#232427"), ("nacre", "Blanc nacré", "#e8e4da")],
       styles=["industriel", "retro", "contemporain"], tags=["batterie", "tambour", "percussions", "cymbales", "rock", "musique", "instrument", "garage", "sous-sol", "chambre", "salon"])
def batterie(k):
    chrome = "lib_chrome"
    grosse_caisse(k)
    for r, h, n, at, rot in ((0.127, 0.17, 6, (0.158, -0.17, 0.652), (-17, 4, 0)), (0.1525, 0.19, 6, (-0.186, -0.17, 0.645), (-17, -4, 0)), (0.203, 0.38, 8, (-0.5, 0.21, 0.2), (0, 0, 0)), (0.178, 0.14, 8, (0.18, 0.36, 0.5), (-4, 0, 0))):
        debut = len(k.parts)
        fut(k, r, h, n, coquille=0.03 if h < 0.15 else 0.045)
        k.group(debut, at, rot)
    # support des toms, pieds du tom basse, panier de la caisse claire
    k.tube([(-0.012, -0.15, 0.57), (-0.012, -0.15, 0.735)], 0.0125, chrome, seg=10)
    k.box((0.05, 0.05, 0.03), (-0.012, -0.15, 0.7), "lib_plastic_dark", r=0.006, seg=1)
    for x in (0.045, -0.068):
        k.tube([(-0.012, -0.15, 0.715), (x, -0.155, 0.725)], 0.008, chrome, seg=7)
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k.tube([(-0.5 + q * c, 0.21 + q * s, z) for q, z in ((0.219, 0.44), (0.219, 0.13), (0.244, 0.075), (0.25, 0.012))], 0.0065, chrome, seg=7)
        k.box((0.024, 0.03, 0.05), (-0.5 + 0.214 * c, 0.21 + 0.214 * s, 0.34), chrome, r=0.004, seg=1, rot=(0, 0, a))
        k.tube([(-0.5 + 0.249 * c, 0.21 + 0.249 * s, 0.03), (-0.5 + 0.251 * c, 0.21 + 0.251 * s, 0.001)], 0.0105, "lib_plastic_dark", seg=8)
        k.tube([(0.18, 0.36, 0.42), (0.18 + 0.12 * c, 0.36 + 0.12 * s, 0.48), (0.18 + 0.192 * c, 0.36 + 0.192 * s, 0.492), (0.18 + 0.194 * c, 0.36 + 0.194 * s, 0.522)], 0.0055, chrome, seg=6)
    trepied(k, 0.18, 0.36, 0.23, 0.2, 0.43, 30)
    # trois cymbales : charleston (deux assiettes et sa pédale), crash, ride
    trepied(k, 0.55, 0.27, 0.23, 0.22, 0.97, 90)
    cymbale(k, 0.178, (0.55, 0.27, 0.858), (180, 0, 0))
    cymbale(k, 0.178, (0.55, 0.27, 0.874), (2, 1, 0))
    k.box((0.085, 0.24, 0.007), (0.55, 0.4, 0.045), chrome, r=0.003, seg=1, rot=(-15, 0, 0))
    trepied(k, 0.45, -0.25, 0.25, 0.26, 1.15, 20)
    cymbale(k, 0.205, (0.45, -0.243, 1.15), (-15, -6, 0))
    trepied(k, -0.53, -0.24, 0.26, 0.26, 0.99, 160)
    cymbale(k, 0.255, (-0.53, -0.232, 0.99), (-16, 8, 0), 32)
    # tabouret, baguettes posées sur la caisse claire
    trepied(k, 0.02, 0.84, 0.22, 0.2, 0.42, 90, 0.014)
    k.lathe([(0, 0.415), (0.15, 0.415), (0.165, 0.422), (0.17, 0.445), (0.166, 0.476), (0.148, 0.492), (0.08, 0.498), (0, 0.498)], (0.02, 0.84, 0), "lib_plastic_dark", 26)
    for y, cap in ((0.33, 24), (0.37, 33)):
        c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        k.tube([(0.2 + t * c, y + t * s, 0.6535 - 0.07 * (y + t * s - 0.36)) for t in (-0.19, -0.05, 0.13, 0.18, 0.196, 0.206)], [0.0072, 0.0072, 0.0066, 0.0036, 0.0052, 0.003], "lib_oak", seg=7)


# --------------------------------------------------------------------------- clavier

@piece("clavier_stand", "Clavier sur pied", "leisure", "decor", variants=[("noir", "Noir", "#2b2c2f"), ("blanc", "Blanc", "#eceae4"), ("rouge", "Rouge", "#94352e"), ("sauge", "Vert sauge", "#84947f")],
       styles=["contemporain", "retro", "industriel"], tags=["clavier", "synthétiseur", "synthé", "piano", "piano numérique", "musique", "instrument", "home studio", "chambre", "salon", "bureau"])
def clavier_stand(k):
    c, noir, metal, sol = "tint_plastic", "lib_plastic_dark", "lib_metal_black", 0.662
    for s in (-1, 1):                                                                                 # pied en X
        k.sweep([(-0.335 * s, 0.018 * s, 0.024), (0.335 * s, 0.018 * s, 0.632)], (0.032, 0.03), metal, up=(0, 1, 0), corner=0.005, n=1)
        for z, demi in ((0.019, 0.19), (0.641, 0.145)):
            k.sweep([(s * 0.345, -demi, z), (s * 0.345, demi, z)], (0.032, 0.03), metal, corner=0.005, n=1)
            for t in (-1, 1):
                k.box((0.038, 0.05, 0.0375), (s * 0.345, t * (demi - 0.008), z - 0.019 if z < 0.1 else z - 0.0165), noir, r=0.007, seg=1)
    k.lathe([(0.012, 0), (0.012, 0.012), (0.034, 0.014), (0.036, 0.022), (0.033, 0.032), (0.014, 0.034), (0, 0.034)], (0, -0.034, 0.328), noir, 10, rot=(90, 0, 0))
    k.cyl(0.024, 0.024, 0.072, (0, 0.036, 0.328), metal, seg=14, rot=(90, 0, 0))
    debut = len(k.parts)
    k.extrude([(-0.15, 0.004), (-0.143, 0), (0.143, 0), (0.15, 0.006), (0.15, 0.066), (0.142, 0.076), (0.004, 0.06), (0.004, 0.02), (-0.15, 0.02)], 0.96, (0, 0, 0), c)
    for s in (-1, 1):
        k.extrude([(-0.15, 0.0195), (0.0045, 0.0195), (0.0045, 0.06), (-0.136, 0.0475), (-0.15, 0.036)], 0.0545, (s * 0.45275, 0, 0), c)
        k.prism([(-0.151, 0.002), (0.151, 0.002), (0.151, 0.068), (0.143, 0.0775), (0.004, 0.0615), (-0.137, 0.049), (-0.151, 0.037)], 0.009, (0.48 if s > 0 else -0.489, 0, 0), noir, r=0.003, rot=(90, 0, 90))
        k.cyl(0.0165, 0.0165, 0.0085, (-0.4565 + s * 0.011, -0.07, 0.0415), noir, seg=14, rot=(0, 90, 0), bevel=0.0015)                              # molettes
    pas = 0.0235
    for i in range(36):                                                                               # cinq octaves, de do à do
        x = pas * (i - 17.5)
        k.box((pas - 0.001, 0.142, 0.0165), (x, -0.0745, 0.0215), "lib_plastic", r=0.0012, seg=1)
        if i % 7 in (0, 1, 3, 4, 5) and i < 35:
            k.box((0.0115, 0.092, 0.0125), (x + pas / 2, -0.05, 0.0365), noir, r=0.0022, seg=1)
    face = len(k.parts)                                                                               # façade : écran, boutons, pads, grilles
    k.box((0.128, 0.062, 0.0022), (0, 0.072, 0), noir, r=0.0008, seg=1)
    aplats(k, [(pave(-0.056, 0.048, 0.056, 0.096), "#5f968f")], (0, 0, 0.0029), mat="lib_pixel")
    aplats(k, [(pave(-0.049 + 0.0125 * i, 0.055, -0.0415 + 0.0125 * i, 0.063 + 0.006 * abs((i * 5) % 7 - 3)), "#1f3b3c") for i in range(8)], (0, 0, 0.0036))
    for i in range(8):
        x, y = -0.31 + 0.058 * (i % 4), 0.098 - 0.052 * (i // 4)
        k.lathe([(0.0115, 0), (0.0108, 0.0115), (0.009, 0.0132), (0, 0.0132)], (x, y, 0), noir, 11)
        aplats(k, [(pave(-0.0008, 0.002, 0.0008, 0.0088), IVOIRE)], (x, y, 0.0138), (0, 0, 60 - 23 * i))
        k.box((0.03, 0.03, 0.0045), (0.142 + 0.041 * (i % 4), 0.094 - 0.043 * (i // 4), 0), "lib_accent", r=0.0018, seg=1, color="#d29a4a" if i == 5 else "#6e9b95" if i == 2 else "#d9d6cd")
    aplats(k, [(pave(s * 0.42 - 0.032, 0.026 + 0.0115 * j, s * 0.42 + 0.032, 0.0305 + 0.0115 * j), "#17181a") for s in (-1, 1) for j in range(9)], (0, 0, 0.001))
    aplats(k, [(pave(-0.086 - 0.0, 0.05 + 0.017 * j, -0.074, 0.056 + 0.017 * j), "#c9c6bd") for j in range(3)] + [(pave(0.074, 0.05 + 0.017 * j, 0.086, 0.056 + 0.017 * j), "#c9c6bd") for j in range(3)], (0, 0, 0.001))
    k.group(face, (0, 0.004, 0.06), (6.6, 0, 0))
    k.group(debut, (0, 0, sol))
    # pédale de maintien et son fil
    k.box((0.072, 0.1, 0.018), (0.1, -0.03, 0), noir, r=0.006, seg=1)
    k.box((0.05, 0.085, 0.006), (0.1, -0.072, 0.024), "lib_accent", r=0.0025, seg=1, rot=(-7, 0, 0), color="#a9adaf")
    k.tube([(0.1, 0.02, 0.01), (0.11, 0.1, 0.004), (0.2, 0.19, 0.004), (0.26, 0.2, 0.1), (0.24, 0.165, 0.5), (0.22, 0.152, 0.69)], 0.0025, noir, seg=5, smooth=0.05)


# --------------------------------------------------------------------------- pupitre

def page_musique(k, s, large=0.205, haut=0.285):
    """Une page de partition (s = -1 à gauche, 1 à droite) : portées, barres de mesure, notes et ligatures, sans un mot."""
    debut, encre = len(k.parts), "#33312f"
    k.box((large, haut, 0.0022), (s * large / 2, haut / 2, 0), "lib_paper", r=0.0005, seg=1)
    x0, x1 = (0.014, large - 0.014) if s > 0 else (0.014 - large, -0.014)
    formes, e = [], 0.0025
    for j in range(6):
        y = haut - 0.045 - 0.042 * j
        formes += [(pave(x0, y + e * i - 0.00022, x1, y + e * i + 0.00022), "#8a8680") for i in range(5)]
        formes += [(pave(x - 0.0003, y, x + 0.0003, y + 4 * e), encre, 1) for x in (x0, x0 + (x1 - x0) * 0.36, x0 + (x1 - x0) * 0.68, x1)]
        n, hauteur = 11, 2
        tiges = []
        for i in range(n):
            hauteur = max(-1, min(6, hauteur + k.rng.choice((-2, -1, -1, 1, 1, 2))))
            x, yn = x0 + 0.016 + (x1 - x0 - 0.024) * i / (n - 1), y + hauteur * e / 2 + 0.002
            formes.append(([(x + 0.0021 * math.cos(t) * 1.15 + 0.0007 * math.sin(t), yn + 0.0016 * math.sin(t)) for t in (math.tau * q / 6 for q in range(6))], encre, 2))
            tiges.append((x + 0.0021, yn))
        for (xa, ya), (xb, yb) in zip(tiges[::2], tiges[1::2]):                                       # croches liées deux à deux
            sommet = max(ya, yb) + 0.0085
            formes += [(pave(xa - 0.0003, ya, xa + 0.0003, sommet), encre, 2), (pave(xb - 0.0003, yb, xb + 0.0003, sommet), encre, 2), (pave(xa - 0.0003, sommet - 0.0013, xb + 0.0003, sommet), encre, 3)]
    aplats(k, formes, (0, 0, 0.0027), mat="lib_paper")
    k.group(debut, (0, 0, 0.0075), (0, 1.8 * s, 0))


@piece("pupitre", "Pupitre et partition", "leisure", "decor", variants=[("noir", "Noir", "#2c2d30"), ("blanc", "Blanc", "#e9e7e1"), ("sauge", "Vert sauge", "#7f9078"), ("bordeaux", "Bordeaux", "#74333a")],
       styles=["classique", "contemporain", "industriel"], tags=["pupitre", "partition", "lutrin", "musique", "solfège", "instrument", "salon", "bureau", "chambre"])
def pupitre(k):
    c, chrome, noir = "tint_lacquer", "lib_chrome", "lib_rubber"
    for i in range(3):
        cap = math.radians(90 + 120 * i)
        x, y = math.cos(cap), math.sin(cap)
        k.sweep([(q * x, q * y, z) for q, z in ((0.018, 0.33), (0.09, 0.275), (0.19, 0.12), (0.262, 0.012))], (0.021, 0.008), c, smooth=0.05, n=1)
        k.sweep([(0.016 * x, 0.016 * y, 0.125), (0.158 * x, 0.158 * y, 0.176)], (0.013, 0.005), c, n=1, tip=0)
        k.tube([(0.25 * x, 0.25 * y, 0.03), (0.268 * x, 0.268 * y, 0.0065)], 0.0115, noir, seg=8)
    k.tube([(0, 0, 0.095), (0, 0, 0.7)], 0.0145, c, seg=14)
    k.tube([(0, 0, 0.315), (0, 0, 0.35)], 0.021, c, seg=14)
    k.tube([(0, 0, 0.69), (0, 0, 0.73)], 0.0195, noir, seg=14)
    k.lathe([(0.005, 0), (0.005, 0.016), (0.013, 0.018), (0.014, 0.03), (0, 0.032)], (0.015, 0, 0.71), noir, 9, rot=(0, 90, 0))
    k.tube([(0, 0, 0.72), (0, 0, 1.0)], 0.0098, chrome, seg=12)
    k.tube([(-0.036, 0, 1.0), (0.036, 0, 1.0)], 0.0135, noir, seg=12)
    debut = len(k.parts)
    k.prism(adoucir([(-0.25, 0), (0.25, 0), (0.25, 0.3, 0.03), (0.17, 0.348, 0.07), (-0.17, 0.348, 0.07), (-0.25, 0.3, 0.03)], 0.004), 0.0022, (0, 0, 0), c, r=0.0008)
    k.box((0.5, 0.0022, 0.058), (0, 0.0011, 0), c, r=0.0008, seg=1)
    k.tube([(-0.249, 0.001, 0.058), (0.249, 0.001, 0.058)], 0.003, c, seg=6)
    for s in (-1, 1):
        page_musique(k, s)
    k.box((0.09, 0.05, 0.012), (0, 0.13, -0.0122), noir, r=0.003, seg=1)
    k.tube([(0.085, 0.0065, 0.044), (0.237, 0.0065, 0.044)], 0.0036, "lib_accent", seg=6, color=OCRE)  # crayon
    k.tube([(0.085, 0.0065, 0.044), (0.069, 0.0065, 0.044)], [0.0036, 0.0006], "lib_accent", seg=6, color="#d9b98c")
    k.group(debut, (0, -0.066, 0.886), (66, 0, 0))


# --------------------------------------------------------------------------- chevalet de peintre

def tableau_commence(k, z):
    """Paysage à peine commencé : lavis, collines, un champ à moitié peint, le crayon encore visible. Repère : milieu du bas de la toile."""
    ciel = [(-0.225, 0.3), (-0.232, 0.36), (-0.221, 0.41), (-0.23, 0.47), (-0.222, 0.53), (-0.205, 0.572), (-0.12, 0.58), (-0.02, 0.572), (0.08, 0.582), (0.17, 0.573), (0.222, 0.56), (0.214, 0.5), (0.226, 0.44), (0.213, 0.38), (0.224, 0.31), (0.1, 0.29), (0, 0.285), (-0.1, 0.29)]
    loin = [(-0.224, 0.29), (-0.224, 0.372), (-0.16, 0.398), (-0.1, 0.385), (-0.04, 0.352), (0.03, 0.372), (0.09, 0.402), (0.15, 0.39), (0.217, 0.355), (0.217, 0.29), (0, 0.27)]
    pres = [(-0.226, 0.195), (-0.226, 0.31), (-0.15, 0.335), (-0.07, 0.312), (0, 0.285), (0.07, 0.3), (0.14, 0.285), (0.205, 0.262), (0.17, 0.243), (0.19, 0.228), (0.12, 0.215), (0.06, 0.222), (-0.02, 0.2), (-0.1, 0.205), (-0.16, 0.19)]
    champ = [(-0.222, 0.078), (-0.224, 0.2), (-0.14, 0.196), (-0.06, 0.205), (0.01, 0.19), (-0.02, 0.168), (0.035, 0.152), (-0.03, 0.132), (0.004, 0.11), (-0.07, 0.1), (-0.055, 0.083), (-0.15, 0.07)]
    touches = [(((-0.19, 0.17), (-0.1, 0.176), (-0.09, 0.168), (-0.18, 0.161)), "#dcb865"), (((-0.17, 0.128), (-0.06, 0.137), (-0.05, 0.128), (-0.165, 0.118)), "#b07f3f"), (((-0.12, 0.262), (-0.03, 0.247), (-0.035, 0.238), (-0.12, 0.25)), "#47645d")]
    aplats(k, [(lisse(ciel, 0.03), "#ead6b3"), (rond(0.092, 0.468, 0.036, 20), "#d98a57", 1), (lisse(loin, 0.025), "#93a9a5", 2), (lisse(pres, 0.025), "#5f7f78", 3), (lisse(champ, 0.02), "#c79a52", 4), *((lisse(p, 0.02), t, 5) for p, t in touches)], (0, 0, z))
    traits = [((0.03, 0.186), (0.1, 0.176), (0.17, 0.19), (0.224, 0.204)), ((0.02, 0.15), (0.09, 0.12), (0.13, 0.085), (0.12, 0.05)), ((0.07, 0.15), (0.14, 0.128), (0.185, 0.095), (0.19, 0.05)), ((-0.21, 0.05), (-0.1, 0.055), (0, 0.045)),
              ((0.165, 0.2), (0.163, 0.25), (0.168, 0.3)), ((0.168, 0.3), (0.145, 0.32), (0.15, 0.36), (0.172, 0.372), (0.195, 0.352), (0.19, 0.315), (0.168, 0.3))]
    k.strands([[(p.x, p.y, z + (0.0006 if p.y < 0.2 else 0.0018)) for p in smooth_path([(x, y, 0) for x, y in t], 0.014)] for t in traits], 0.0008, "lib_accent", seg=3, color="#8d857a")


def pinceaux(k, at, n=6):
    """Pot de grès et ses pinceaux, axe vers +Z."""
    x, y, z = at
    k.lathe([(0, 0), (0.026, 0), (0.03, 0.004), (0.031, 0.078), (0.0295, 0.081), (0.028, 0.078), (0.0275, 0.012), (0, 0.011)], at, "lib_stoneware", 18, color="#cfc6b4")
    for i in range(n):
        a, pente, long = math.tau * i / n + 0.4, 0.1 + 0.05 * ((i * 3) % 4) / 3, 0.16 + 0.018 * ((i * 5) % 4)
        d = Vector((math.cos(a) * pente, math.sin(a) * pente, 1)).normalized()
        p = Vector((x - 0.008 * math.cos(a), y - 0.008 * math.sin(a), z + 0.012))
        k.tube([p, p + d * long * 0.6, p + d * long], [0.0028, 0.0042, 0.0032], "lib_accent", seg=6, color=(BRIQUE, "#c9a06a", NUIT, "#c9a06a", SAPIN, "#2b2a2a")[i % 6])
        k.tube([p + d * long, p + d * (long + 0.026)], 0.0038, "lib_chrome", seg=6)
        k.tube([p + d * (long + 0.026), p + d * (long + 0.038), p + d * (long + 0.056)], [0.0038, 0.0052, 0.001], "lib_accent", seg=6, color=("#5a4636", "#d98a57", "#3d3029", "#6b8f88", "#5a4636", "#c79a52")[i % 6])


def palette(k, at, rot):
    """Palette de bois percée, huit noix de couleur et un mélange étalé."""
    debut = len(k.parts)
    contour = lisse([(-0.15, -0.02), (-0.13, -0.085), (-0.06, -0.112), (0.03, -0.108), (0.11, -0.082), (0.155, -0.02), (0.15, 0.05), (0.1, 0.1), (0.02, 0.112), (-0.03, 0.088), (-0.05, 0.05), (-0.085, 0.045), (-0.13, 0.035)], 0.024)
    k.holes(contour, [rond(-0.09, -0.02, 0.014, 12)], 0.005, (0, 0, 0), "lib_pine", r=0.0015)
    for i, couleur in enumerate(("#f3eee2", "#e0b04a", "#d1703f", "#a83a30", "#5f7f78", "#2c4f78", "#3f6b45", "#2b2725")):
        a = math.radians(112 - 26 * i)
        boule(k, 0.0125, (0.022 + 0.108 * math.cos(a), 0.0 + 0.082 * math.sin(a), 0.0055), "lib_accent", sx=1.1, sy=0.85 + 0.05 * (i % 3), sz=0.5, seg=8, n=5, color=couleur, rot=(0, 0, 40 * i))
    aplats(k, [(lisse([(-0.03, 0.0), (0.02, 0.024), (0.07, 0.018), (0.075, -0.014), (0.03, -0.03), (-0.02, -0.028)], 0.02), "#c4a184"), (lisse([(0.0, -0.002), (0.05, 0.01), (0.06, -0.008), (0.015, -0.018)], 0.02), "#8fa39b", 1)], (0, 0, 0.0056))
    k.group(debut, at, rot)


@piece("chevalet", "Chevalet et toile commencée", "leisure", "decor", variants=BOIS, styles=["classique", "scandinave", "mediterraneen", "retro"],
       tags=["chevalet", "peinture", "toile", "peintre", "palette", "pinceaux", "atelier", "dessin", "loisirs créatifs", "salon", "bureau", "chambre"])
def chevalet(k):
    bois, noir = "tint_oak", "lib_metal_black"
    for s in (-1, 1):                                                                                 # patins, contrefiches
        k.box((0.045, 0.6, 0.036), (s * 0.26, 0.06, 0.012), bois, r=0.004, seg=1)
        for y in (-0.21, 0.33):
            k.cyl(0.015, 0.017, 0.0135, (s * 0.26, y, 0), noir, seg=10)
        k.sweep([(s * 0.155, 0.152, 0.86), (s * 0.155, 0.318, 0.06)], (0.034, 0.02), bois, corner=0.003, n=1, tip=0)
        k.cyl(0.006, 0.006, 0.004, (s * 0.174, 0.156, 0.835), noir, seg=8, rot=(0, 90 * s, 0))
    for y in (0.045, 0.318):
        k.box((0.565, 0.04, 0.03), (0, y, 0.048), bois, r=0.003, seg=1)
    debut = len(k.parts)                                                                              # plan incliné : montants, mât, tablette, toile
    for s in (-1, 1):
        k.box((0.042, 1.2, 0.028), (s * 0.155, 0.6, -0.028), bois, r=0.004, seg=1)
    for y in (0.36, 1.15):
        k.box((0.352, 0.045, 0.02), (0, y, -0.048), bois, r=0.003, seg=1)
    k.box((0.05, 1.22, 0.02), (0, 1.13, 0.001), bois, r=0.003, seg=1)
    k.box((0.58, 0.02, 0.09), (0, 0.6, 0.0215), bois, r=0.003, seg=1)
    k.box((0.58, 0.032, 0.012), (0, 0.606, 0.1115), bois, r=0.003, seg=1)
    k.box((0.07, 0.05, 0.044), (0, 1.244, 0.0215), bois, r=0.004, seg=1)
    k.lathe([(0.005, 0), (0.005, 0.02), (0.016, 0.022), (0.018, 0.032), (0, 0.035)], (0, 1.244, 0.065), noir, 10)
    k.lathe([(0.005, 0), (0.005, 0.05), (0.016, 0.052), (0.018, 0.062), (0, 0.065)], (0, 0.655, 0.0), noir, 10, rot=(180, 0, 0))
    k.box((0.5, 0.61, 0.0195), (0, 0.6105 + 0.305, 0.0225), "lib_accent", r=0.002, seg=1, color="#f3eee1")
    depart = len(k.parts)                                                                             # toile en plusieurs carreaux : l'ombre de la tablette reste en bas
    k.sheet([[(x, y, 0.0426) for x in (-0.248, -0.17, 0, 0.17, 0.248)] for y in (0.002, 0.025, 0.07, 0.2, 0.42, 0.608)], "lib_accent", color="#f3eee1")
    tableau_commence(k, 0.0434)
    k.group(depart, (0, 0.6105, 0))
    depart = len(k.parts)
    pinceaux(k, (0, 0, 0))
    k.group(depart, (0.232, 0.6102, 0.0785), (-90, 0, 0))
    for i, couleur in enumerate(("#5f7f78", "#d1703f")):                                              # deux tubes de couleur sur la tablette
        depart = len(k.parts)
        k.loft([[(x, a * math.cos(t), 0.0115 + b * math.sin(t)) for t in (math.tau * q / 10 for q in range(10))] for x, a, b in ((-0.045, 0.0135, 0.0012), (-0.02, 0.0125, 0.0075), (0.02, 0.0112, 0.0105), (0.034, 0.0108, 0.0108), (0.038, 0.006, 0.006))], "lib_accent", color=couleur)
        k.tube([(0.037, 0, 0.0115), (0.052, 0, 0.0115)], [0.0062, 0.0055], "lib_accent", seg=8, color="#efeae0")
        k.group(depart, (-0.215 + 0.12 * i, 0.6102, 0.066 + 0.018 * i), (-90, 0, 0))
        k.group(depart)
    k.group(debut, (0, 0.03, 0.048), (82, 0, 0))
    # tablette basse, équerres, palette
    k.box((0.5, 0.25, 0.018), (0, -0.055, 0.31), bois, r=0.003, seg=1)
    for s in (-1, 1):
        k.prism([(0.055, 0.31), (-0.13, 0.31), (0.04, 0.18)], 0.018, (s * 0.155 - 0.009, 0, 0), bois, r=0.002, rot=(90, 0, 90))
    palette(k, (-0.03, -0.075, 0.329), (0, 0, 14))


# --------------------------------------------------------------------------- machine à coudre

def bras_couseuse(k, c):
    """Corps d'une machine des années soixante : colonne évasée, bras fuselé, tête."""
    k.loft([at_z(rounded_rect(w, d, q, 5), z, dx=0.122) for w, d, q, z in ((0.15, 0.152, 0.03, 0.062), (0.126, 0.134, 0.032, 0.078), (0.108, 0.118, 0.034, 0.112), (0.1, 0.11, 0.034, 0.17), (0.102, 0.112, 0.036, 0.23), (0.1, 0.11, 0.038, 0.27), (0.084, 0.094, 0.036, 0.292), (0.05, 0.06, 0.028, 0.3))], c, soft=True)
    k.loft([[(x, u, zc + v) for u, v in rounded_rect(d, h, min(d, h) * 0.36, 5)] for x, d, h, zc in ((0.162, 0.05, 0.044, 0.252), (0.155, 0.082, 0.07, 0.252), (0.13, 0.108, 0.09, 0.252), (0.05, 0.096, 0.08, 0.255), (-0.03, 0.089, 0.074, 0.256), (-0.09, 0.092, 0.08, 0.254),
            (-0.125, 0.1, 0.096, 0.249), (-0.168, 0.1, 0.098, 0.248), (-0.18, 0.084, 0.082, 0.248), (-0.185, 0.054, 0.052, 0.248))], c, soft=True)
    k.loft([at_z(rounded_rect(w, d, q, 5), z, dx=-0.143) for w, d, q, z in ((0.05, 0.06, 0.018, 0.153), (0.066, 0.08, 0.022, 0.156), (0.075, 0.092, 0.024, 0.168), (0.077, 0.096, 0.026, 0.21), (0.075, 0.094, 0.026, 0.26))], c, soft=True)


@piece("machine_coudre", "Machine à coudre rétro", "leisure", "decor", mount="surface", variants=[("eau", "Vert d'eau", "#9dbcb0"), ("creme", "Crème", "#e8dfc9"), ("rose", "Rose poudré", "#d0a397"), ("noir", "Noir", "#2a2b2e")],
       styles=["retro", "classique", "scandinave"], tags=["machine à coudre", "couture", "couturière", "tissu", "fil", "atelier", "loisirs créatifs", "bureau", "chambre"])
def machine_coudre(k):
    c, chrome, xa = "tint_lacquer", "lib_chrome", -0.143
    k.plate(0.425, 0.2, 0.034, (0, 0, 0), "lib_oak", corner=0.014, r=0.004)
    k.plate(0.408, 0.182, 0.031, (0, 0, 0.0335), c, corner=0.02, r=0.007)
    bras_couseuse(k, c)
    k.prism([(xa + x, y) for x, y in rounded_rect(0.052, 0.088, 0.006, 3)], 0.0012, (0, 0, 0.0643), chrome, r=0.0004)
    k.prism([(y, 0.249 + z) for y, z in rounded_rect(0.056, 0.062, 0.02, 4)], 0.004, (-0.1885, 0, 0), chrome, r=0.0012, rot=(90, 0, 90))                 # joue de tête
    # aiguille, pied presseur, tension, relevage
    k.tube([(xa, -0.012, 0.16), (xa, -0.012, 0.114)], 0.0044, chrome, seg=9)
    k.box((0.013, 0.012, 0.013), (xa, -0.012, 0.106), chrome, r=0.002, seg=1)
    k.tube([(xa, -0.012, 0.108), (xa, -0.012, 0.068)], [0.0011, 0.0006], chrome, seg=5)
    k.tube([(xa, 0.01, 0.16), (xa, 0.01, 0.082)], 0.0038, chrome, seg=8)
    k.box((0.014, 0.016, 0.011), (xa, 0.008, 0.074), chrome, r=0.002, seg=1)
    k.prism(adoucir([(-0.0095, -0.026), (-0.0025, -0.03), (-0.0025, -0.012), (0.0025, -0.012), (0.0025, -0.03), (0.0095, -0.026), (0.0095, 0.014), (-0.0095, 0.014)], 0.002, 2), 0.0022, (xa, 0, 0.0692), chrome, r=0.0006)
    k.lathe([(0.004, 0), (0.017, 0.001), (0.018, 0.006), (0.011, 0.008), (0.011, 0.012), (0.014, 0.013), (0.013, 0.022), (0, 0.023)], (xa - 0.006, -0.048, 0.205), chrome, 14, rot=(90, 0, 0))
    k.sweep([(xa + 0.02, -0.044, 0.262), (xa + 0.02, -0.056, 0.272), (xa + 0.02, -0.061, 0.28)], (0.006, 0.003), chrome, up=(1, 0, 0), n=1)
    # volant, molettes de point, bobine et son fil
    k.lathe([(0.0, 0), (0.03, 0), (0.032, 0.004), (0.05, 0.006), (0.0565, 0.01), (0.058, 0.018), (0.0545, 0.026), (0.043, 0.027), (0.036, 0.02), (0.02, 0.02), (0.018, 0.032), (0, 0.034)], (0.16, 0, 0.25), chrome, 26, rot=(0, 90, 0))
    k.lathe([(0.029, 0), (0.029, 0.003), (0.027, 0.0045), (0, 0.0045)], (0.122, -0.053, 0.19), "lib_accent", 24, rot=(90, 0, 0), color=IVOIRE)
    aplats(k, [([(q * math.cos(a) - e * math.sin(a), q * math.sin(a) + e * math.cos(a)) for q, e in ((0.021, -0.0006), (0.0255, -0.0006), (0.0255, 0.0006), (0.021, 0.0006))], ENCRE) for a in (math.tau * i / 10 for i in range(10))], (0.122, -0.0582, 0.19), (90, 0, 0))
    k.lathe([(0.013, 0), (0.0125, 0.01), (0.0095, 0.0125), (0, 0.0125)], (0.122, -0.0572, 0.19), chrome, 12, rot=(90, 0, 0))
    k.sweep([(0.122, -0.056, 0.128), (0.122, -0.07, 0.124), (0.122, -0.078, 0.116)], (0.009, 0.004), chrome, up=(1, 0, 0), n=1)
    for x, couleur in ((0.055, "#c86f54"), (0.1, "#e8dfc9")):
        k.tube([(x, 0.012, 0.288), (x, 0.012, 0.344)], 0.0018, chrome, seg=6)
        k.lathe([(0, 0), (0.0145, 0), (0.0145, 0.003), (0.0105, 0.0045), (0.0105, 0.033), (0.0145, 0.0345), (0.0145, 0.0375), (0.003, 0.0375)], (x, 0.012, 0.2945), "lib_oak", 14, color="#e2c79c")
        k.lathe([(0.0108, 0.005), (0.0128, 0.0065), (0.0132, 0.019), (0.0128, 0.031), (0.0108, 0.0325)], (x, 0.012, 0.2945), "lib_accent", 14, color=couleur)
    fil = [(0.044, 0.004, 0.322), (-0.05, -0.012, 0.3062), (-0.1, -0.031, 0.2985), (-0.118, -0.0468, 0.288), (-0.1225, -0.0525, 0.272), (xa + 0.009, -0.063, 0.21), (xa - 0.012, -0.063, 0.203), (xa + 0.018, -0.062, 0.277), (xa + 0.0105, -0.0575, 0.24),
           (xa + 0.004, -0.0505, 0.172), (xa + 0.001, -0.02, 0.148), (xa, -0.0135, 0.07)]
    k.strands([fil], 0.0007, "lib_accent", seg=3, color="#c86f54")
    k.tube([(-0.05, -0.012, 0.29), (-0.05, -0.012, 0.306)], 0.0018, chrome, seg=6)
    tissu_couture(k, xa)


def tissu_couture(k, xa):
    """Deux épaisseurs de coton sous l'aiguille : à plat sous le pied, plis souples en descendant devant la machine, couture déjà faite derrière."""
    chemin = [(0.082, 0.068), (0.04, 0.0672), (0, 0.067), (-0.045, 0.0672), (-0.085, 0.0688), (-0.103, 0.066), (-0.114, 0.052), (-0.12, 0.03), (-0.129, 0.012), (-0.15, 0.0062), (-0.178, 0.0085), (-0.205, 0.005), (-0.235, 0.0068), (-0.262, 0.0042)]
    ligne = [(p.x, p.y) for p in smooth_path([(y, z, 0) for y, z in chemin], 0.02)]
    X = [-0.2 + 0.158 * i / 10 for i in range(11)]

    def point(x, y, z, dz=0.0):
        q = max(0.0, min(1.0, (-y - 0.07) / 0.12))
        ond = 0.5 + 0.5 * math.sin((x + 0.2) * 78 + 9 * y)
        creux = q * 0.0085 * ond
        return x * (1 + 0.1 * q) + 0.012 * q * math.sin(y * 31), y - creux * (1 if -0.13 < y < -0.1 else 0.3), z + dz + creux * (0.25 if -0.13 < y < -0.1 else 1)
    k.sheet([[point(x, y, z) for x in X] for y, z in ligne[::-1]], "lib_cotton", thick=0.0012, color="#d9b8a0", soft=True)
    k.sheet([[point(x, y, z, 0.0016) for x in X[3:]] for y, z in ligne[::-1]], "lib_cotton", thick=0.0012, color="#7f9a96", soft=True)
    k.strands([[(xa, y, 0.0705), (xa, y + 0.0045, 0.0705)] for y in (0.02 + 0.007 * i for i in range(8))], 0.0006, "lib_accent", seg=3, color=IVOIRE)
