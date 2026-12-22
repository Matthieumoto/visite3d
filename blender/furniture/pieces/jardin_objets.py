"""Objets de jardin : outils et arrosage, boîte aux lettres, plaque, oiseaux, pierre et eau. (Jeux : jardin_jeux.py. Bois : jardin_bois.py.)

Les outils à long manche sont dessinés debout, pointe à z = 0, face à -Y ; les objets muraux ont leur dos à y = 0.
"""
import math

import bmesh
from mathutils import Vector, noise

from kit import at_z, linear, oval, piece, rounded_rect, smooth_path
from pieces.exterieur import METAUX, TECK, nuance
from pieces.exterieur_decor import PIERRES
from pieces.repas import tourne
from pieces.salon import semis
from pieces.technique import vers

ZINCS = [("zinc", "Zinc", "#a3abae"), ("sauge", "Vert sauge", "#8fa189"), ("cuivre", "Cuivre", "#b8734b"), ("noir", "Noir", "#2f3133")]
OUTILS = [("vert", "Vert jardin", "#5d7a5e"), ("bleu", "Bleu", "#4d6c86"), ("terracotta", "Terracotta", "#b1603f"), ("noir", "Noir", "#2b2c2e")]
FRENE = "#f3dfbf"                                            # sur lib_oak : manche de frêne clair


# --------------------------------------------------------------------------- arrosage

@piece("arrosoir", "Arrosoir en zinc", "outdoor", "outdoor_decor", variants=ZINCS, styles=["jardin", "classique", "retro"],
       tags=["jardin", "terrasse", "arrosoir", "zinc", "métal", "arrosage", "pomme", "potager"])
def arrosoir(k):
    m, laiton, a, b = "tint_zinc", "lib_brass", 0.122, 0.102

    def tour(d, z):
        return at_z(oval(2 * (a + d), 2 * (b + d), 36), z)

    def jonc(z):                                             # moulure qui raidit la tôle
        return [(0, z - 0.0055), (0.003, z - 0.002), (0.003, z + 0.002), (0, z + 0.0055)]
    k.loft([tour(d, z) for d, z in ((-0.012, 0.006), (0, 0), (0.003, 0.002), (0.003, 0.012), (0, 0.0155), *jonc(0.062), *jonc(0.19), (0, 0.258), (0.003, 0.261), (0.003, 0.2655), (0, 0.268), (-0.003, 0.2655), (-0.0035, 0.19))], m, caps=(True, False))
    k.disc(2 * a - 0.008, 2 * b - 0.008, 0.002, (0, 0, 0.204), "lib_ceramic", r=0, n=36, color="#66817f")          # l'eau

    def capot(u, v):                                         # demi-couvercle bombé, côté bec
        x = -a + 0.0005 + (a + 0.012) * u
        return x, -b * math.sqrt(max(0, 1 - (x / a) ** 2)) * v, 0.2665 + 0.026 * math.sin(math.pi / 2 * min(1, 1.25 * u)) * max(0, 1 - v * v) ** 0.6
    q = (-1, -0.94, -0.78, -0.45, 0, 0.45, 0.78, 0.94, 1)
    k.sheet([[capot(u, v) for v in q] for u in (0.015, 0.08, 0.2, 0.42, 0.7, 1)], m, thick=0.0016)
    k.tube([capot(1, v) for v in q], 0.0034, m, seg=7)
    bec = [(-0.106, 0, 0.052), (-0.165, 0, 0.082), (-0.25, 0, 0.196), (-0.348, 0, 0.342)]
    k.taper(bec, 0.0265, 0.0125, m, step=0.03, seg=14)
    k.tube([(-0.1, 0, 0.0505), (-0.118, 0, 0.056)], [0.038, 0.0285], m, seg=16)
    k.sweep([(-0.108, 0, 0.247), (-0.155, 0, 0.243), (-0.205, 0, 0.225), (-0.262, 0, 0.215)], (0.015, 0.004), m, corner=0.0015, tip=0.002, n=1, smooth=0.03)      # tirant
    debut = len(k.parts)                                     # pomme : cône et grille de laiton percée
    k.lathe([(0.0125, -0.004), (0.0165, -0.002), (0.0165, 0.012), (0.0145, 0.014), (0.024, 0.036), (0.047, 0.066), (0.0495, 0.068), (0.0495, 0.0725), (0.0465, 0.074)], (0, 0, 0), m, 28)
    dome = [(0.0475, 0.0725), (0.036, 0.0785), (0.022, 0.0825), (0.009, 0.0842), (0, 0.0845)]
    k.lathe(dome, (0, 0, 0), laiton, 28)
    trous = []
    for r, n, z, pente in ((0.0405, 22, 0.0765, 0.5), (0.0305, 16, 0.0803, 0.36), (0.0205, 11, 0.083, 0.22), (0.0105, 6, 0.0842, 0.1), (0, 1, 0.0846, 0)):
        for i in range(n):
            c, s = math.cos(math.tau * i / n), math.sin(math.tau * i / n)
            trous.append((Vector((r * c, r * s, z)), Vector((pente * c, pente * s, 1)).normalized()))
    semis(k, trous, 0.0021, 0.0003, "lib_rubber", 5)
    k.group(debut, bec[-1], vers((-0.098, 0, 0.146)))
    anse = [(-0.05, 0, 0.286), (-0.052, 0, 0.335), (-0.02, 0, 0.385), (0.05, 0, 0.405), (0.122, 0, 0.372), (0.168, 0, 0.295), (0.172, 0, 0.215), (0.146, 0, 0.145), (0.121, 0, 0.105)]
    k.tube(anse, 0.0088, m, seg=10, smooth=0.022)
    for p, sens, r in (((-0.05, 0, 0.2895), (0, 0, 1), 0.021), ((0.1225, 0, 0.104), (1, 0, 0), 0.02)):                    # pattes rivées
        k.lathe([(r, -0.002), (r, 0.0015), (r - 0.002, 0.003), (0.009, 0.0045)], p, m, 16, rot=vers(sens))
    semis(k, [(Vector((0.126, y, z)), Vector((1, 0, 0))) for y, z in ((-0.0145, 0.104), (0.0145, 0.104))] + [(Vector((-0.05 + d, 0, 0.2918)), Vector((0, 0, 1))) for d in (-0.0145, 0.0145)], 0.0035, 0.002, laiton, 7)


@piece("tuyau_enrouleur", "Tuyau d'arrosage et son support", "outdoor", "outdoor_decor", mount="wall", mount_height=0.42, styles=["jardin", "classique"],
       variants=[("vert", "Vert jardin", "#5f8060"), ("bleu", "Bleu gris", "#6b8aa0"), ("ocre", "Ocre", "#c79a4c"), ("anthracite", "Anthracite", "#45494c")],
       tags=["jardin", "terrasse", "tuyau", "arrosage", "enrouleur", "dévidoir", "robinet", "mur", "eau"])
def tuyau_enrouleur(k):
    f, t, laiton, r, zc = "lib_metal_black", "tint_plastic", "lib_brass", 0.0098, 0.62

    def arche(r0, r1, a0=-8):                                # croissant vu de face
        angles = [math.radians(a0 + (180 - 2 * a0) * i / 18) for i in range(19)]
        return [(r1 * math.cos(a), r1 * math.sin(a)) for a in angles] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in angles[::-1]]
    k.prism([(-0.15, -0.085), (0.15, -0.085), (0.165, -0.07), (0.165, 0.09), *((0.165 * math.cos(math.radians(q)), 0.09 + 0.085 * math.sin(math.radians(q))) for q in range(15, 180, 15)), (-0.165, 0.09), (-0.165, -0.07)], 0.006, (0, 0, zc), f, r=0.002, rot=(90, 0, 0))
    k.prism(arche(0.126, 0.1295), 0.134, (0, -0.005, zc), f, r=0, rot=(90, 0, 0))            # berceau
    k.prism(arche(0.122, 0.168, 0), 0.006, (0, -0.134, zc), f, r=0.002, rot=(90, 0, 0))       # joue avant
    for s in (-1, 1):
        k.lathe([(0, 0), (0.011, 0), (0.0135, 0.006), (0.0115, 0.013), (0.005, 0.018), (0, 0.019)], (s * 0.145, -0.137, zc - 0.002), f, 12, rot=(180, 0, 0))
        k.sweep([(s * 0.0, -0.0085, zc + 0.012), (s * 0.052, -0.0085, zc + 0.03), (s * 0.078, -0.0085, zc + 0.075), (s * 0.05, -0.0085, zc + 0.1), (s * 0.03, -0.0085, zc + 0.078), (s * 0.048, -0.0085, zc + 0.064)], (0.007, 0.005), f, up=(0, 1, 0), corner=0.002, tip=0.002, n=1, smooth=0.02)      # volutes
    k.sphere(0.011, (0, -0.0085, zc + 0.001), f, scale=(1, 0.6, 1), sub=2)
    semis(k, [(Vector((sx * 0.145, -0.006, zc + z)), Vector((0, -1, 0))) for sx in (-1, 1) for z in (-0.063, 0.092)], 0.0075, 0.0035, "lib_steel", 8)

    spires = [(0.0, -0.0185, 0.0), (0.004, -0.039, 0.022), (-0.003, -0.0595, 0.008), (0.003, -0.08, 0.03), (-0.002, -0.1005, 0.014), (0.0185, -0.09, -0.012), (0.0185, -0.0655, 0.02), (0.019, -0.041, -0.004)]
    ligne = []
    for i, (gros, y, long) in enumerate(spires):              # chaque tour pend un peu plus ou un peu moins que son voisin
        haut, bas, pied, y1 = 0.14 + gros, 0.15 + 0.6 * gros + k.rng.uniform(-0.006, 0.006), 0.4 + long, spires[min(i + 1, len(spires) - 1)][1]
        tour = [(-haut * math.cos(math.radians(q)), haut * math.sin(math.radians(q))) for q in range(0, 181, 18)]
        tour += [(bas * math.cos(math.radians(q)), -pied - bas * math.sin(math.radians(q))) for q in range(0, 181, 18)]
        for j, (x, z) in enumerate(tour):
            creux = min(1, max(0, -z / 0.4))                  # en bas, les tours se rapprochent du mur
            ligne.append((x, (y + (y1 - y) * j / len(tour)) * (1 - 0.18 * creux) - 0.006 * creux, zc + z))
    depart = smooth_path([(-0.262, -0.066, 0.23), (-0.265, -0.068, 0.15), (-0.258, -0.064, 0.07), (-0.215, -0.045, 0.012), (-0.165, -0.03, 0.03), (-0.146, -0.0195, 0.13), (-0.141, -0.0185, 0.3)], 0.03)
    fin = [(0.163, -0.036, zc - 0.08), (0.169, -0.062, zc - 0.15), (0.179, -0.088, zc - 0.21), (0.188, -0.101, zc - 0.26), (0.192, -0.104, zc - 0.31)]
    k.tube([*depart, *ligne[:-11], *fin], r, t, seg=7)
    debut = len(k.parts)                                     # lance : raccord, corps de laiton, buse
    k.lathe([(0.0098, 0), (0.0145, 0.001), (0.0145, 0.026), (0.0115, 0.028)], (0, 0, 0), "lib_plastic_dark", 14)
    k.lathe([(0.0105, 0.026), (0.0105, 0.034), (0.0135, 0.037), (0.0135, 0.052), (0.011, 0.056), (0.0085, 0.09), (0.0095, 0.096), (0.0125, 0.099), (0.0125, 0.118), (0.0105, 0.121), (0.0065, 0.121), (0.005, 0.116), (0, 0.116)], (0, 0, 0), laiton, 16)
    k.group(debut, fin[-1], (180, 0, 0))
    x, z = -0.262, 0.295                                      # robinet de puisage
    k.lathe([(0, 0), (0.0255, 0), (0.026, 0.003), (0.022, 0.0065), (0.013, 0.008), (0.0115, 0.012), (0.0115, 0.05), (0.0145, 0.052), (0.0145, 0.075), (0.012, 0.078), (0, 0.079)], (x, 0, z), laiton, 18, rot=(90, 0, 0))
    k.tube([(x, -0.064, z), (x, -0.066, z - 0.018), (x, -0.066, z - 0.034)], [0.0105, 0.0105, 0.0105], laiton, seg=12)
    k.cyl(0.0148, 0.0148, 0.012, (x, -0.066, z - 0.041), laiton, seg=6)
    k.lathe([(0.0125, 0), (0.0155, 0.002), (0.0155, 0.026), (0.0125, 0.028)], (x, -0.066, z - 0.068), "lib_plastic_dark", 14)
    k.cyl(0.0075, 0.0065, 0.026, (x, -0.0635, z + 0.012), laiton, seg=10)
    k.sweep([(x - 0.034, -0.0635, z + 0.04), (x - 0.012, -0.0635, z + 0.0365), (x + 0.012, -0.0635, z + 0.0365), (x + 0.034, -0.0635, z + 0.04)], (0.013, 0.005), laiton, corner=0.002, tip=0.004, n=1)


# --------------------------------------------------------------------------- outils

def manche(k, z0, z1, r=0.0165):
    """Manche de frêne tourné, un peu renflé en bas."""
    h = z1 - z0
    tourne(k, [(0.85 * r, z0), (r, z0 + 0.12 * h), (0.9 * r, z0 + 0.6 * h), (0.96 * r, z1 - 0.015), (0.6 * r, z1 - 0.001), (0, z1)], (0, 0, 0), "lib_oak", 12, color=nuance(k, FRENE, 0.08))


def poignee_d(k, z, m):
    """Poignée en D au bout d'un manche : étrier de tôle et barrette de bois. z = bout du manche."""
    for s in (-1, 1):
        k.sweep([(s * 0.0165, 0, z - 0.075), (s * 0.0175, 0, z - 0.02), (s * 0.046, 0, z + 0.03), (s * 0.055, 0, z + 0.075), (s * 0.055, 0, z + 0.094)], (0.0045, 0.024), m, up=(0, 1, 0), corner=0.0016, tip=0.001, n=1, smooth=0.03)
        k.lathe([(0.0065, 0), (0.0055, 0.0025), (0, 0.003)], (s * 0.057, 0, z + 0.082), "lib_steel", 8, rot=(0, 90 * s, 0))
    k.tube([(-0.053, 0, z + 0.082), (-0.045, 0, z + 0.082), (0, 0, z + 0.082), (0.045, 0, z + 0.082), (0.053, 0, z + 0.082)], [0.0115, 0.0135, 0.0155, 0.0135, 0.0115], "lib_oak", seg=12, color=nuance(k, FRENE, 0.08))


def beche(k, m):
    """Bêche : tranchant poli par la terre, fer laqué, marchepied. Hauteur 1,07."""
    def fer(q, z):
        w = 0.0885 - 0.012 * max(0, 1 - z / 0.04) ** 2 + 0.006 * z / 0.285
        return q * w, 0.013 * (1 - q * q) - 0.002, z + 0.016 * q * q * (1 - z / 0.285)
    q = (-1, -0.8, -0.45, 0, 0.45, 0.8, 1)
    k.sheet([[fer(x, z) for x in q] for z in (0, 0.015, 0.045, 0.1)], "lib_steel", thick=0.0026, color="#b9bcbd")
    k.sheet([[fer(x, z) for x in q] for z in (0.1, 0.19, 0.285)], m, thick=0.003)
    for s in (-1, 1):
        k.box((0.07, 0.021, 0.004), (s * 0.058, 0.0, 0.2835), m, r=0.0015, seg=1)
    k.tube([(0, 0.0115, 0.17), (0, 0.008, 0.25), (0, 0.002, 0.33), (0, 0, 0.42)], [0.004, 0.015, 0.0185, 0.0192], m, seg=12)
    k.cyl(0.0035, 0.0035, 0.042, (-0.021, 0, 0.395), "lib_steel", seg=8, rot=(0, 90, 0))
    manche(k, 0.38, 0.985)
    poignee_d(k, 0.985, m)


def fourche(k, m):
    """Fourche-bêche à quatre dents. Hauteur 1,07."""
    k.sweep([(-0.087, 0, 0.272), (-0.075, 0, 0.297), (-0.04, 0, 0.312), (0, 0, 0.318), (0.04, 0, 0.312), (0.075, 0, 0.297), (0.087, 0, 0.272)], (0.012, 0.017), m, up=(0, 1, 0), corner=0.004, tip=0.001, n=1)
    for x, z in ((-0.0865, 0.285), (-0.029, 0.312), (0.029, 0.312), (0.0865, 0.285)):
        k.tube([(x, 0, z), (x, -0.004, 0.2), (x, -0.002, 0.1), (x, 0.004, 0.028), (x, 0.0055, 0)], [0.0072, 0.007, 0.0062, 0.0048, 0.0012], m, seg=6)
    k.tube([(0, 0, 0.31), (0, 0, 0.345), (0, 0, 0.44)], [0.013, 0.0175, 0.0192], m, seg=12)
    k.cyl(0.0035, 0.0035, 0.042, (-0.021, 0, 0.415), "lib_steel", seg=8, rot=(0, 90, 0))
    manche(k, 0.4, 0.985)
    poignee_d(k, 0.985, m)


def rateau(k, m):
    """Râteau, tête en haut, dents vers le mur. Hauteur 1,55."""
    manche(k, 0, 1.44, 0.0145)
    k.tube([(0, 0, 1.4), (0, 0, 1.46), (0, 0.002, 1.505), (0, 0.004, 1.53)], [0.0165, 0.0165, 0.012, 0.0085], m, seg=12)
    k.box((0.42, 0.007, 0.024), (0, 0.004, 1.523), m, r=0.002, seg=1)
    k.strands([[(x, 0.004, 1.535), (x, 0.03, 1.5345), (x, 0.052, 1.529), (x, 0.066, 1.521)] for x in (-0.203 + 0.029 * i for i in range(15))], (0.0042, 0.0014), m, seg=5)


def petit_outil(k, m, griffe=False):
    """Transplantoir ou griffe à main, pendu par sa lanière : crochet à z = 0, outil dessous."""
    k.strands([[(0, -0.008, 0), (0.0085, -0.006, -0.022), (0.004, -0.004, -0.05)], [(0, -0.008, 0), (-0.0085, -0.006, -0.022), (-0.004, -0.004, -0.05)]], 0.0016, "lib_oak", seg=4, color="#8a5a34")
    tourne(k, [(0, -0.052), (0.01, -0.053), (0.0135, -0.062), (0.012, -0.1), (0.0145, -0.135), (0.011, -0.158), (0, -0.159)], (0, 0, 0), "lib_oak", 12, color=nuance(k, FRENE, 0.08))
    k.tube([(0, 0, -0.15), (0, 0, -0.18), (0, 0.007, -0.205), (0, 0.004, -0.225)], [0.0085, 0.006, 0.0055, 0.0055], m, seg=8)
    if griffe:
        k.strands([[(0, 0.004, -0.218), (x * 0.6, 0.002, -0.232), (x, 0, -0.262), (x, -0.004, -0.288), (x, -0.026, -0.306)] for x in (-0.028, 0, 0.028)], (0.0045, 0.0022), m, seg=5)
        return
    lame = [[(q * w, 0.011 * q * q - 0.007 * (1 - q * q), z) for q in (1, 0.55, 0, -0.55, -1)] for w, z in ((0.012, -0.215), (0.029, -0.232), (0.034, -0.262), (0.031, -0.31), (0.018, -0.35), (0.004, -0.366))]
    k.sheet(lame, m, thick=0.0018, flip=True)


@piece("outils_jardin", "Outils de jardin au mur", "outdoor", "outdoor_decor", mount="wall", mount_height=0, variants=OUTILS, styles=["jardin"],
       tags=["jardin", "garage", "outils", "bêche", "râteau", "fourche", "transplantoir", "griffe", "potager", "support mural"])
def outils_jardin(k):
    m, z = "tint_lacquer", 1.03
    k.box((0.98, 0.021, 0.095), (0, -0.0105, z - 0.0475), "lib_oak", r=0.004, color=nuance(k, TECK))
    semis(k, [(Vector((s * 0.455, -0.021, z + d)), Vector((0, -1, 0))) for s in (-1, 1) for d in (-0.024, 0.024)], 0.0045, 0.002, "lib_steel", 8)
    pose = ((beche, -0.335, -0.046, 1.0), (fourche, -0.1, -0.046, -1.2), (rateau, 0.165, -0.085, 0.6))
    for outil, x, y, biais in pose:
        debut = len(k.parts)
        outil(k, m)
        k.group(debut, (0, 0, 0), (0, biais, 0))
        k.group(debut, (x, y, 0.001))
    for x, y in ((-0.335 + 0.018, -0.082), (-0.1 - 0.021, -0.082), (0.165 - 0.0125, -0.122), (0.165 + 0.0345, -0.122), (0.345, -0.05), (0.435, -0.05)):      # chevilles
        k.tube([(x, -0.018, z - 0.002), (x, y * 0.6, z), (x, y, z + 0.006), (x, y - 0.006, z + 0.008)], [0.0085, 0.0085, 0.0085, 0.006], "lib_oak", seg=10, color=nuance(k, FRENE))
    for x, griffe, cap in ((0.345, False, 5), (0.435, True, -6)):
        debut = len(k.parts)
        petit_outil(k, m, griffe)
        k.group(debut, (0, 0, 0), (0, 0, cap))
        k.group(debut, (x, -0.036, z + 0.013))


# --------------------------------------------------------------------------- façade : boîte aux lettres, plaque

@piece("boite_lettres", "Boîte aux lettres sur poteau", "outdoor", "outdoor_decor", variants=[("anthracite", "Anthracite", "#3f4347"), ("sauge", "Vert sauge", "#8fa189"), ("terracotta", "Terracotta", "#b1603f"), ("blanc", "Blanc", "#f1f0ec")],
       styles=["contemporain", "scandinave", "jardin"], tags=["jardin", "entrée", "boîte aux lettres", "courrier", "journal", "poteau", "métal", "portail", "rue"])
def boite_lettres(k):
    m, inox, k.net = "tint_lacquer", "lib_steel", True
    w, av, ar, z0 = 0.38, -0.15, 0.11, 0.98
    pente = math.radians(11)

    def toit(y):                                             # dessous du toit à la profondeur y
        return z0 + 0.27 + (y - av) * math.tan(pente)
    k.prism([(ar, z0 + 0.002), (av + 0.014, z0 + 0.002), (av + 0.014, toit(av + 0.014)), (ar, toit(ar))][::-1], w - 0.018, (-(w - 0.018) / 2, 0, 0), m, r=0.0015, rot=(90, 0, 90), color="#8f8f8f")
    for s in (-1, 1):                                        # joues de tôle, en avant de la façade
        k.prism([(ar + 0.001, z0), (av, z0), (av, toit(av)), (ar + 0.001, toit(ar + 0.001))][::-1], 0.009, (s * (w / 2 - 0.0045) - 0.0045, 0, 0), m, r=0.002, rot=(90, 0, 90))
    lg = w - 0.023
    k.box((lg, 0.016, 0.009), (0, av + 0.009, z0), m, r=0.002, seg=1)
    k.front(lg, 0.178, (0, av + 0.0015, z0 + 0.0115), m, t=0.014, r=0.0025)                                       # porte
    k.box((lg, 0.016, 0.01), (0, av + 0.009, z0 + 0.192), m, r=0.002, seg=1)
    debut = len(k.parts)                                     # volet de la fente, entrouvert par une lettre
    k.box((lg - 0.03, 0.004, 0.054), (0, 0.002, -0.054), m, r=0.0015, seg=1)
    k.sweep([(-(lg - 0.03) / 2 + 0.002, -0.004, -0.052), ((lg - 0.03) / 2 - 0.002, -0.004, -0.052)], (0.011, 0.004), m, corner=0.0015, tip=0, n=1)
    k.group(debut, (0, av + 0.004, z0 + 0.2625), (-14, 0, 0))
    k.box((lg - 0.012, 0.002, 0.052), (0, av + 0.0128, z0 + 0.2055), "lib_rubber", r=0)
    for s in (-1, 1):
        k.box((0.0125, 0.016, 0.062), (s * (lg / 2 - 0.0065), av + 0.009, z0 + 0.202), m, r=0.0015, seg=1)
    k.box((0.19, 0.075, 0.0035), (0.02, av - 0.004, z0 + 0.2115), "lib_paper", r=0.0012, seg=1, rot=(8, 0, 2), color="#f3ede0")
    k.box((0.022, 0.0275, 0.0006), (0.095, av - 0.022, z0 + 0.2127), "lib_paper", r=0, rot=(8, 0, 2), color="#9c4f3b")                                                                  # timbre
    debord = 0.016
    k.prism([(av - 0.026, toit(av - 0.026)), (av - 0.026, toit(av - 0.026) - 0.012), (av - 0.0235, toit(av - 0.0235) - 0.012), (av - 0.0235, toit(av - 0.0235)), (ar + 0.004, toit(ar + 0.004)), (ar + 0.004, toit(ar + 0.004) + 0.0055), (av - 0.026, toit(av - 0.026) + 0.0055)][::-1],
            w + 2 * debord, (-(w + 2 * debord) / 2, 0, 0), m, r=0.0015, rot=(90, 0, 90))                          # toit à larmier
    k.lathe([(0, 0), (0.0115, 0), (0.0115, 0.0035), (0.0095, 0.005), (0.0078, 0.0036), (0, 0.0036)], (0.135, av + 0.0015, z0 + 0.1), inox, 18, rot=(90, 0, 0))                          # serrure
    k.box((0.0022, 0.001, 0.0075), (0.135, av - 0.0022, z0 + 0.0962), "lib_rubber", r=0)
    k.box((0.094, 0.0035, 0.03), (-0.1, av + 0.0002, z0 + 0.128), inox, r=0.0012, seg=1)                         # porte-nom, laissé vierge
    k.box((0.084, 0.0015, 0.021), (-0.1, av - 0.0018, z0 + 0.1325), "lib_paper", r=0)
    r, zt = 0.056, z0 - 0.062                                # tube à journal
    k.lathe([(0.0535, 0.004), (0.0555, 0), (0.0575, 0.0015), (0.0575, 0.232), (0.055, 0.235), (0, 0.235)], (0, av + 0.012, zt), m, 28, rot=(-90, 0, 0))
    k.lathe([(0.0535, 0.004), (0.0535, 0.2)], (0, av + 0.012, zt), "lib_rubber", 28, rot=(-90, 0, 0)).data.flip_normals()
    q = [((0.041 - 0.00075 * i) * math.cos(0.62 * i), (0.041 - 0.00075 * i) * math.sin(0.62 * i)) for i in range(52)]
    k.lathe([(0, 0), (0.04, 0), (0.042, 0.002), (0.042, 0.23)], (0.002, av - 0.028, zt - 0.0105), "lib_paper", 24, rot=(-90, 0, 0), color="#ece6d8")
    k.strands([[(0.002 + x, av - 0.0286, zt - 0.0105 + z) for x, z in q]], 0.0007, "lib_paper", seg=3, color="#a9a294")
    for x in (-0.03, 0.03):
        k.box((0.02, 0.05, 0.012), (x, 0.03, z0 - 0.011), m, r=0.001, seg=1)
    yp = ar + 0.0465                                         # poteau de bois biseauté en tête, tenu par un pied en U
    k.loft([at_z(rounded_rect(c, c, 0.006, 2), z, 0, yp) for c, z in ((0.09, 0.036), (0.09, 1.375), (0.084, 1.383), (0.03, 1.401))], "lib_oak", grain=2, color=nuance(k, TECK))
    k.box((0.16, 0.16, 0.007), (0, yp, 0), inox, r=0.002, seg=1)
    k.cyl(0.024, 0.024, 0.0255, (0, yp, 0.0065), inox, seg=14)
    k.box((0.1, 0.07, 0.004), (0, yp, 0.0318), inox, r=0.001, seg=1)
    for s in (-1, 1):
        k.box((0.004, 0.07, 0.125), (s * 0.0475, yp, 0.032), inox, r=0.0015, seg=1)
        semis(k, [(Vector((s * 0.0495, yp + d, z)), Vector((s, 0, 0))) for d, z in ((-0.018, 0.075), (0.018, 0.125))], 0.008, 0.005, inox, 6)
        semis(k, [(Vector((s * 0.06, yp + d, 0.007)), Vector((0, 0, 1))) for d in (-0.06, 0.06)], 0.0085, 0.006, inox, 6)


def echancre(w, d, c, n=5, m=4):
    """Contour (x, y) d'un rectangle de demi-côtés w et d, coins creusés en quart de rond ; m pas sur chaque côté droit."""
    arc = [(w + c * math.cos(math.radians(270 - 90 * i / n)), d + c * math.sin(math.radians(270 - 90 * i / n))) for i in range(n + 1)]
    quarts = [arc, [(-x, y) for x, y in arc[::-1]], [(-x, -y) for x, y in arc], [(x, -y) for x, y in arc[::-1]]]
    out = []
    for a, b in zip(quarts, quarts[1:] + quarts[:1]):
        (x0, y0), (x1, y1) = a[-1], b[0]
        out += a + [(x0 + (x1 - x0) * i / m, y0 + (y1 - y0) * i / m) for i in range(1, m)]
    return out


@piece("plaque_maison", "Plaque émaillée au rameau d'olivier", "outdoor", "outdoor_decor", mount="wall", mount_height=1.55, styles=["mediterraneen", "classique", "jardin"],
       variants=[("bleu", "Bleu émail", "#33517a"), ("vert", "Vert sapin", "#456350"), ("brique", "Brique", "#9c4f3b"), ("ardoise", "Ardoise", "#3f454a")], tags=["façade", "entrée", "plaque", "émail", "olivier", "mur", "maison"])
def plaque_maison(k):
    m, creme, laiton = "tint_ceramic", "#f4eddc", "lib_brass"
    w, d, coin = 0.15, 0.105, 0.03
    contour = echancre(w, d, coin)

    def z(s):                                                # bombé de l'émail
        return 0.0045 + 0.0085 * (1 - s ** 2.2)

    def tranche(s, dz=0.0):
        return at_z(contour, z(s) + dz, k=s)
    debut = len(k.parts)
    k.loft([at_z(contour, 0, k=0.99), at_z(contour, 0.002), at_z(contour, 0.0038), tranche(0.985), tranche(0.9), tranche(0.7), tranche(0.45), tranche(0.2), [(0, 0, z(0))]], m, soft=True)
    for s0, s1 in ((0.945, 0.915), (0.89, 0.88)):             # double filet
        k.loft([tranche(s0, 0.0005), tranche(s1, 0.0005)], "lib_accent", caps=(False, False), color=creme)
    tige = smooth_path([(-0.092, -0.03, 0), (-0.045, -0.024, 0), (0.005, -0.004, 0), (0.05, 0.02, 0), (0.09, 0.034, 0)], 0.008)
    hauteur = [z(max(abs(p.x) / w, abs(p.y) / d)) for p in tige]
    k.tube([(p.x, p.y, h + 0.0002) for p, h in zip(tige, hauteur)], [0.0018 - 0.0009 * i / len(tige) for i in range(len(tige))], "lib_accent", seg=5, color=creme)
    feuille = [(0, 0), (0.18, -0.3), (0.45, -0.5), (0.75, -0.34), (1, 0), (0.75, 0.34), (0.45, 0.5), (0.18, 0.3)]
    n = len(tige)
    for i in range(9):                                       # feuilles par paires, une au bout
        p = tige[min(n - 1, round((0.06 + 0.115 * i) * (n - 1)))]
        a0 = math.degrees(math.atan2(0.52, 1)) * 0.9
        for s in (-1, 1) if i < 8 else (0,):
            long, large, cap = (0.036 - 0.0012 * i) * k.rng.uniform(0.92, 1.05), 0.0105, a0 + s * (42 - 2 * i) + k.rng.uniform(-4, 4)
            c, si = math.cos(math.radians(cap)), math.sin(math.radians(cap))
            bout = p + Vector((c, si, 0)) * long
            h = z(max(abs(p.x + bout.x) / 2 / w, abs(p.y + bout.y) / 2 / d))
            k.prism([(long * u * c - large * v * si, long * u * si + large * v * c) for u, v in feuille], 0.0016, (p.x, p.y, h - 0.0004), "lib_accent", r=0.0004, color=nuance(k, creme, 0.1))
    for t, s in ((0.2, -1), (0.42, 1), (0.55, -1), (0.78, 1)):       # olives au bout de leur pédoncule
        p = tige[round(t * (n - 1))]
        q = p + Vector((0.009, s * 0.013, 0))
        h = z(max(abs(q.x) / w, abs(q.y) / d))
        k.tube([(p.x, p.y, h + 0.0006), (q.x, q.y, h + 0.0012)], 0.0007, "lib_accent", seg=4, color=creme)
        k.sphere(0.0052, (q.x + 0.003, q.y + s * 0.003, h - 0.003), "lib_accent", scale=(1.3, 0.95, 0.75), sub=2, color="#e6dcb4", rot=(0, 0, s * 38 + 12))
    for s in (-1, 1):                                        # vis à cache de laiton
        k.lathe([(0, 0), (0.0055, 0), (0.0058, 0.0014), (0.0044, 0.0032), (0, 0.0042)], (s * 0.1255, 0, z(0.84) - 0.0004), laiton, 14)
    k.group(debut, (0, 0, 0), (90, 0, 0))


# --------------------------------------------------------------------------- oiseaux

def oiseau(k, at, cap=0.0, dos="#7b6c50", gorge="#cf6b33", ventre="#ece6d9", echelle=1.0):
    """Petit passereau posé, bec vers +x avant de tourner de `cap` degrés ; at = point entre ses pattes. Rouge-gorge par défaut."""
    debut, seg, m = len(k.parts), 14, "lib_accent"
    axe = ((-0.043, 0.029, 0.005), (-0.034, 0.032, 0.0125), (-0.02, 0.0345, 0.0195), (-0.004, 0.0385, 0.0238), (0.01, 0.0455, 0.0245), (0.0205, 0.0555, 0.0218), (0.0275, 0.066, 0.0185),
           (0.0325, 0.0755, 0.0172), (0.0375, 0.0835, 0.0158), (0.0435, 0.0885, 0.0122), (0.0485, 0.0903, 0.0076), (0.0515, 0.0906, 0.0036))
    corps = k.tube([(x, 0, z) for x, z, _ in axe], [r for *_, r in axe], m, seg=seg)
    me, zone = corps.data, range(4, 11)                       # orange de la gorge au front ; ventre clair, dos brun
    for loop, d in zip(me.loops, me.attributes["tone"].data):
        i, j = divmod(loop.vertex_index, seg)
        haut = math.cos(math.tau * j / seg)
        c = gorge if i in zone and haut < (0.1 if i < 8 else 0.42) and not (i == 4 and haut > -0.7) else ventre if haut < -0.15 else dos
        d.color = (*linear(c), 1)
    for s in (-1, 1):                                        # ailes repliées, yeux, pattes
        k.sphere(0.01, (-0.0125, s * 0.0195, 0.0265), m, scale=(3.3, 0.6, 1.35), sub=2, color=nuance(k, dos, 0.2), rot=(s * 7, -21, s * 4))
        k.sphere(0.0023, (0.0418, s * 0.0118, 0.0858), "lib_plastic_dark", sub=1)
        pied = Vector((0.007, s * 0.0095, 0.001))
        k.strands([[(0.002, s * 0.0085, 0.022), pied], *([pied, pied + Vector((0.0115 * math.cos(q), 0.0115 * math.sin(q), 0))] for q in (-0.5, 0, 0.5, math.pi))], 0.0011, "lib_plastic_dark", seg=4)
    k.taper([(0.0495, 0, 0.0905), (0.058, 0, 0.0898), (0.064, 0, 0.0882)], 0.0031, 0.0005, "lib_plastic_dark", seg=6)
    k.sweep([(-0.032, 0, 0.034), (-0.06, 0, 0.0285), (-0.09, 0, 0.0235)], (0.015, 0.0045), m, corner=0.0015, tip=0.002, n=1, scale=[(0.75, 1), (0.95, 1), (1.15, 0.8)], color=nuance(k, dos, 0.2))
    k.group(debut, at, (0, 0, cap), echelle)


@piece("nichoir", "Nichoir à mésanges", "outdoor", "outdoor_decor", mount="wall", mount_height=2.0, styles=["jardin", "scandinave", "bord-de-mer"],
       variants=[("sauge", "Vert sauge", "#93a58a"), ("bleu", "Bleu gris", "#7f9bb0"), ("terracotta", "Terracotta", "#c07f62"), ("blanc", "Blanc", "#f1eee6")],
       tags=["jardin", "nichoir", "oiseaux", "mésange", "mur", "arbre", "bois", "cabane à oiseaux"])
def nichoir(k):
    m, b, z0, w, cote, faite, av = "tint_wood_painted", "lib_oak", 0.075, 0.17, 0.165, 0.248, -0.182
    k.prism([(p[0], p[1]) for p in rounded_rect(0.105, 0.4, 0.03, 4)], 0.018, (0, 0, 0.2), b, r=0.002, rot=(90, 0, 0), color=nuance(k, TECK))                    # dosseret
    semis(k, [(Vector((0, -0.018, z)), Vector((0, -1, 0))) for z in (0.026, 0.379)], 0.0062, 0.003, "lib_steel", 10)
    trou = [(0.0165 * math.cos(math.tau * i / 20), 0.118 + 0.0165 * math.sin(math.tau * i / 20)) for i in range(20)]
    k.holes([(-w / 2, 0), (w / 2, 0), (w / 2, cote), (0, faite), (-w / 2, cote)], [trou], 0.017, (0, av + 0.017, z0), m, r=0.0015, rot=(90, 0, 0))
    k.box((w - 0.04, 0.004, 0.15), (0, av + 0.022, z0 + 0.03), "lib_plastic_dark", r=0)
    for s in (-1, 1):
        k.box((0.016, 0.146, cote + 0.008), (s * (w / 2 - 0.0085), -0.091, z0), m, r=0.0015, seg=1, grain=2)
    k.box((w - 0.036, 0.144, 0.014), (0, -0.091, z0 + 0.012), b, r=0, color=TECK)
    k.lathe([(0.0175, 0), (0.0265, 0), (0.0272, 0.0008), (0.0268, 0.0018), (0.018, 0.0018)], (0, av + 0.0002, z0 + 0.118), "lib_zinc", 24, rot=(90, 0, 0))      # plaque du trou d'envol
    k.tube([(0, av + 0.004, z0 + 0.062), (0, av - 0.05, z0 + 0.0635), (0, av - 0.054, z0 + 0.0635)], [0.0052, 0.0052, 0.0035], b, seg=10, color=nuance(k, TECK))
    pente, long, prof = math.degrees(math.atan2(faite - cote, w / 2)), 0.158, 0.215
    for s in (-1, 1):                                        # deux pans de voliges, tuiles de bois en trois rangs
        debut = len(k.parts)
        k.box((long, prof, 0.011), (s * long / 2, 0, 0), b, r=0.0015, seg=1, grain=1, color=nuance(k, TECK, 0.25))
        for rang in range(3):
            x0, larges = 0.0525 * rang, [k.rng.uniform(0.85, 1.2) for _ in range(5)]
            y, total = -prof / 2 - 0.004, sum(larges)
            for l in larges:
                q = (prof + 0.008) * l / total
                k.box((0.066, q - 0.0018, 0.004), (s * (x0 + 0.031 + k.rng.uniform(-0.0015, 0.0025)), y + q / 2, 0.0128), b, r=0.0008, seg=1, rot=(0, -s * 3.6, 0), grain=0, color=nuance(k, "#b9b1a4", 0.3))
                y += q
        k.group(debut, (0, -0.108, z0 + faite + 0.0015), (0, s * pente, 0))
    k.prism([(-0.02, -0.0165), (0, 0.0022), (0.02, -0.0165), (0.0212, -0.0152), (0, 0.0044), (-0.0212, -0.0152)][::-1], prof + 0.012, (0, -0.108 + (prof + 0.012) / 2, z0 + faite + 0.0155), "lib_zinc", r=0, rot=(90, 0, 0))      # faîtière
    oiseau(k, (0.004, -0.135, z0 + faite + 0.0195), 152, dos="#6d8296", gorge="#e0bd55", ventre="#ecdc9f", echelle=0.86)


@piece("bain_oiseaux", "Bain d'oiseaux en pierre", "outdoor", "outdoor_decor", variants=PIERRES, styles=["classique", "jardin", "mediterraneen"],
       tags=["jardin", "bain d'oiseaux", "vasque", "pierre", "eau", "oiseaux", "rouge-gorge", "massif"])
def bain_oiseaux(k):
    p, n = "tint_concrete", 12
    k.box((0.3, 0.3, 0.052), (0, 0, 0), p, r=0.007)
    k.lathe([(0.118, 0.05), (0.13, 0.056), (0.134, 0.068), (0.128, 0.08), (0.112, 0.084), (0.1, 0.092), (0.094, 0.106), (0.092, 0.118)], (0, 0, 0), p, 40)

    def fut(z, r, creux):                                    # colonne cannelée, amincie vers le haut
        return [((r - creux * abs(math.sin(n / 2 * a)) ** 1.3) * math.cos(a), (r - creux * abs(math.sin(n / 2 * a)) ** 1.3) * math.sin(a), z) for a in (math.tau * i / (4 * n) for i in range(4 * n))]
    k.loft([fut(z, r, c) for z, r, c in ((0.115, 0.0915, 0.0), (0.128, 0.09, 0.0065), (0.3, 0.079, 0.008), (0.5, 0.068, 0.007), (0.514, 0.067, 0.0), (0.53, 0.067, 0.0))], p, caps=(False, False))
    k.lathe([(0.066, 0.526), (0.081, 0.531), (0.085, 0.541), (0.081, 0.551), (0.072, 0.556), (0.078, 0.568), (0.13, 0.592), (0.2, 0.633), (0.25, 0.676), (0.268, 0.703), (0.283, 0.711), (0.286, 0.722), (0.281, 0.733), (0.268, 0.7365), (0.254, 0.733), (0.243, 0.722)], (0, 0, 0), p, 56)
    fond = k.lathe([(0.243, 0.722), (0.215, 0.704), (0.15, 0.688), (0.07, 0.682), (0, 0.681)], (0, 0, 0), p, 40)
    k.paint(fond, lambda x, y, z: "#c9d8d4" if z < 0.71 else "#e6ebe6")
    k.disc(0.478, 0.478, 0.001, (0, 0, 0.7165), "lib_glass", r=0, n=40)
    a = math.radians(222)
    oiseau(k, (0.269 * math.cos(a), 0.269 * math.sin(a), 0.7365), 20)
    k.strands([[(0.06 + 0.03 * math.cos(q), 0.05 + 0.03 * math.sin(q), 0.7178) for q in (math.tau * i / 14 for i in range(14))]], 0.0006, "lib_glass", seg=3, closed=True)


# --------------------------------------------------------------------------- brouette

def roue_gonflable(k, y, r):
    """Roue de brouette posée au sol, axe le long de X : pneu à crampons, jante de tôle percée, moyeu."""
    e = r / 0.2
    pneu = [(0.126, -0.031), (0.139, -0.04), (0.165, -0.0435), (0.186, -0.034), (0.197, -0.016), (0.197, 0.016), (0.186, 0.034), (0.165, 0.0435), (0.139, 0.04), (0.126, 0.031)]
    k.lathe([(a * e, b) for a, b in pneu], (0, y, r), "lib_rubber", 28, rot=(0, 90, 0))
    for i in range(30):                                      # crampons en chevron
        q = math.tau * i / 30
        k.box((0.027, 0.011, 0.0055), ((-1) ** i * 0.0125, y + 0.1945 * e * math.sin(q), r + 0.1945 * e * math.cos(q)), "lib_rubber", r=0, rot=(-math.degrees(q), 0, (-1) ** i * 14))
    jante = [(0.0, -0.041), (0.017, -0.041), (0.021, -0.038), (0.021, -0.014), (0.03, -0.009), (0.085, -0.006), (0.104, -0.021), (0.127, -0.034), (0.131, -0.031), (0.127, -0.0275)]
    k.lathe([(a * e, b) for a, b in jante + [(a, -b) for a, b in jante[::-1]]], (0, y, r), "lib_zinc", 20, rot=(0, 90, 0))
    for s in (-1, 1):
        semis(k, [(Vector((s * 0.0076, y + 0.055 * e * math.cos(q), r + 0.055 * e * math.sin(q))), Vector((s, 0, 0))) for q in (math.tau * i / 5 for i in range(5))], 0.0115, 0.0006, "lib_rubber", 10)


@piece("brouette", "Brouette de jardin", "outdoor", "outdoor_decor", variants=[OUTILS[0], ("bleu", "Bleu gris", "#6b8aa0"), OUTILS[2], ("creme", "Crème", "#e8e0cc")], styles=["jardin"],
       tags=["jardin", "brouette", "potager", "terreau", "pots", "transport", "roue", "jardinage"])
def brouette(k):
    m, tube, caou = "tint_lacquer", "lib_zinc", "lib_rubber"
    demi = [(0.055, -0.737, 0.222), (0.085, -0.715, 0.224), (0.094, -0.665, 0.229), (0.094, -0.5, 0.25), (0.112, -0.33, 0.272), (0.165, -0.12, 0.3), (0.215, 0.09, 0.329), (0.252, 0.27, 0.404), (0.268, 0.43, 0.515), (0.273, 0.54, 0.585), (0.275, 0.62, 0.606), (0.275, 0.725, 0.61)]
    k.tube([(-x, y, z) for x, y, z in demi[::-1]] + [(0, -0.739, 0.2215)] + demi, 0.0155, tube, seg=8, smooth=0.055)
    roue_gonflable(k, -0.5, 0.2)
    k.cyl(0.008, 0.008, 0.216, (-0.108, -0.5, 0.2), "lib_zinc", seg=10, rot=(0, 90, 0))
    for s in (-1, 1):
        k.box((0.004, 0.05, 0.086), (s * 0.0795, -0.5, 0.176), tube, r=0.0015, seg=1)
        semis(k, [(Vector((s * 0.108, -0.5, 0.2)), Vector((s, 0, 0)))], 0.013, 0.007, tube, 6)
        k.tube([(s * 0.196, 0.015, 0.318), (s * 0.209, 0.07, 0.17), (s * 0.221, 0.112, 0.05), (s * 0.226, 0.15, 0.014), (s * 0.229, 0.215, 0.0125), (s * 0.232, 0.27, 0.016), (s * 0.24, 0.305, 0.055), (s * 0.254, 0.352, 0.24), (s * 0.266, 0.4, 0.49)], 0.0125, tube, seg=7, smooth=0.05)      # piétement
        k.tube([(s * 0.275, y, z) for y, z in ((0.6, 0.6035), (0.604, 0.604), (0.614, 0.6055), (0.634, 0.6066), (0.655, 0.6075), (0.676, 0.6084), (0.697, 0.609), (0.72, 0.61), (0.734, 0.61), (0.737, 0.61))],
               [0.017, 0.0215, 0.0215, 0.0185, 0.0202, 0.0185, 0.0202, 0.0188, 0.0165, 0.011], caou, seg=11)
        k.sweep([(s * 0.094, -0.52, 0.262), (s * 0.104, -0.47, 0.36), (s * 0.115, -0.43, 0.475)], (0.024, 0.004), tube, up=(0, -1, 0.35), corner=0.0015, tip=0.002, n=1)                                      # jambe de force
    k.tube([(-0.2125, 0.09, 0.15), (0.2125, 0.09, 0.15)], 0.0095, tube, seg=8)
    for y, x, z in ((-0.2, 0.145, 0.303), (0.1, 0.21, 0.3435)):
        k.box((2 * x + 0.02, 0.03, 0.004), (0, y, z + 0.0035), tube, r=0.001, seg=1)

    def cuve(u, jeu=0.0):                                    # u = 0 au fond, 1 au bord ; le nez monte et s'évase plus que l'arrière
        v = u ** 0.92
        out = []
        for x, y in rounded_rect(0.375 + 0.255 * v - 2 * jeu, 0.52 + 0.425 * v - 2 * jeu, 0.07 + 0.05 * v, 5):
            nez = max(0, -y / 0.47)
            out.append((x * (1 - 0.1 * nez * v), y - 0.035 - 0.035 * v, 0.339 + 0.255 * u + 0.06 * u * nez))
        return out
    niveaux = (0, 0.02, 0.1, 0.4, 0.75, 1)
    k.loft([[(x, y, 0.337) for x, y, _ in cuve(0, 0.03)], *(cuve(u) for u in niveaux), *(cuve(u, 0.0025) for u in (1, 0.8, 0.62))], m, caps=(True, False))
    k.tube(cuve(1), 0.0075, m, seg=7, closed=True)
    bord = cuve(0.76, 0.004)                                  # terreau en dôme, un peu creusé devant le transplantoir
    cx, cy = 0, sum(p[1] for p in bord) / len(bord)

    def tas(s):
        out = []
        for x, y, z in bord:
            q = Vector((cx + (x - cx) * s, cy + (y - cy) * s, 0))
            out.append((q.x, q.y, z * s + 0.545 * (1 - s) + 0.075 * (1 - s * s) + (0.026 * noise.noise(Vector((q.x * 13, q.y * 13, 3))) + 0.009 * noise.noise(Vector((q.x * 41, q.y * 41, 7)))) * min(1, 3 * (1 - s))))
        return out
    k.loft([*(tas(s) for s in (1, 0.88, 0.74, 0.6, 0.46, 0.32, 0.18, 0.07)), [(cx, cy, 0.622)]], "lib_soil", caps=(False, False), soft=True)
    for x, y, z, r, rot in ((-0.12, 0.085, 0.632, 0.062, (74, 0, 208)), (0.045, 0.16, 0.629, 0.056, (79, 0, 152))):                    # deux pots vides couchés
        debut = len(k.parts)
        k.lathe([(0, 0), (0.68 * r, 0), (0.93 * r, 1.42 * r), (0.945 * r, 1.44 * r), (1.04 * r, 1.44 * r), (1.08 * r, 1.47 * r), (1.08 * r, 1.84 * r), (1.04 * r, 1.88 * r), (0.96 * r, 1.88 * r), (0.93 * r, 1.84 * r), (0.62 * r, 0.12 * r), (0, 0.12 * r)], (0, 0, -0.95 * r), "lib_terracotta", 16)
        k.group(debut, (x, y, z), rot)
    debut = len(k.parts)                                     # transplantoir planté dans la terre
    tourne(k, [(0, 0.27), (0.01, 0.269), (0.0145, 0.258), (0.0125, 0.215), (0.0155, 0.175), (0.0115, 0.152), (0, 0.151)][::-1], (0, 0, 0), "lib_oak", 12, color=FRENE)
    k.tube([(0, 0, 0.158), (0, 0, 0.13), (0, 0.007, 0.105), (0, 0.004, 0.08)], [0.0085, 0.0062, 0.0056, 0.0056], tube, seg=8)
    k.sheet([[(q * w, 0.011 * q * q - 0.007 * (1 - q * q), z) for q in (1, 0.55, 0, -0.55, -1)] for w, z in ((0.012, 0.09), (0.03, 0.073), (0.036, 0.04), (0.033, -0.02))], tube, thick=0.0018, flip=True)
    k.group(debut, (0.13, -0.17, 0.594), (17, -13, 24))


# --------------------------------------------------------------------------- pierre et eau

@piece("banc_pierre", "Banc de pierre", "outdoor", "outdoor_decor", variants=PIERRES, styles=["classique", "mediterraneen", "jardin"],
       tags=["jardin", "banc", "pierre", "assise", "allée", "massif", "sculpté", "parc"])
def banc_pierre(k):
    p, w, d, h = "tint_concrete", 1.3, 0.42, 0.352
    assise = [(-0.066, 0), (-0.06, 0.003), (-0.044, 0.0045), (-0.036, 0.011), (-0.031, 0.021), (-0.018, 0.0275), (-0.006, 0.029), (-0.0015, 0.0335), (0, 0.042), (0, 0.062), (-0.003, 0.0695), (-0.011, 0.0735)]

    def patine(x, y, z):                                     # la pierre s'éclaircit sur les arêtes, garde un voile d'ombre et de mousse dans les creux
        t = 0.5 + 0.5 * noise.noise(Vector((x * 5, y * 5, z * 5 + 9)))
        c = 0.86 + 0.14 * t - 0.16 * max(0, 1 - z / 0.09)
        return c, c * (1.0 + 0.012 * (1 - t)), c * 0.985
    rangs = [at_z(rounded_rect(w + 2 * e, d + 2 * e, 0.012, 2), h + z) for e, z in assise]
    dessus = [at_z(rounded_rect(w * q - 0.022, d * q - 0.022, 0.012 * q, 2), h + 0.0738 + 0.0012 * (1 - q)) for q in (0.9, 0.55)]
    k.paint(k.loft([*rangs, *dessus], p), patine)
    courbe = smooth_path([(0.142, 0.052, 0), (0.118, 0.082, 0), (0.084, 0.125, 0), (0.07, 0.17, 0), (0.079, 0.215, 0), (0.108, 0.252, 0), (0.137, 0.282, 0), (0.148, 0.31, 0), (0.142, 0.331, 0)], 0.018)
    demi = [(0.166, 0), (0.166, 0.03), (0.16, 0.038), (0.147, 0.042), *((q.x, q.y) for q in courbe), (0.158, 0.337), (0.158, h + 0.002)]
    profil = demi + [(-y, z) for y, z in demi[::-1]]
    for s in (-1, 1):
        x0, e = s * 0.43, 0.062
        k.paint(k.prism(profil, 2 * e, (x0 - e, 0, 0), p, r=0.0045, rot=(90, 0, 90)), patine)
        for sy in (-1, 1):                                   # filets sculptés le long des volutes
            for dx in (-0.04, 0.04):
                k.sweep([(x0 + dx, sy * (q.x - 0.001), q.y) for q in courbe[1:-1]], (0.011, 0.009), p, up=(1, 0, 0), corner=0.003, tip=0.002, n=1)
        for sx in (-1, 1):                                   # rosace sur les deux joues
            debut = len(k.parts)
            k.lathe([(0.047, -0.002), (0.047, 0.002), (0.044, 0.005), (0.039, 0.0045), (0.036, 0.0015), (0, 0.001)], (0, 0, 0), p, 24)
            fleur = [((0.6 + 0.4 * abs(math.cos(4 * q)) ** 0.7) * math.cos(q), (0.6 + 0.4 * abs(math.cos(4 * q)) ** 0.7) * math.sin(q)) for q in (math.tau * i / 32 for i in range(32))]
            k.loft([at_z(fleur, z, k=f) for f, z in ((0.0335, 0.0005), (0.0315, 0.0045), (0.024, 0.0065), (0.0085, 0.004))], p, soft=True)
            k.lathe([(0.0085, 0.003), (0.008, 0.0065), (0.005, 0.0088), (0, 0.0095)], (0, 0, 0), p, 12)
            k.group(debut, (x0 + sx * (e + 0.0005), 0, 0.19), (0, 90 * sx, 0))
    k.surface(h + 0.075)


def galets(k, centres, mat, tons):
    """Galets posés : centres = [(x, y, z, rayon)]. Demi-ellipsoïdes tournés au hasard, une couleur par lot de `tons`."""
    lots = [bmesh.new() for _ in tons]
    for x, y, z, r in centres:
        bm, cap, a, b = lots[k.rng.randrange(len(tons))], k.rng.uniform(0, math.pi), k.rng.uniform(0.92, 1.18), k.rng.uniform(0.72, 0.95)
        c, s, haut, n, rangs = math.cos(cap), math.sin(cap), r * k.rng.uniform(0.5, 0.68), 8, []
        for q in (-0.2, 0.58):
            rangs.append([bm.verts.new((x + r * math.cos(q) * (a * math.cos(t) * c - b * math.sin(t) * s), y + r * math.cos(q) * (a * math.cos(t) * s + b * math.sin(t) * c), z + haut * math.sin(q))) for t in (math.tau * i / n for i in range(n))])
        rangs.append([bm.verts.new((x, y, z + haut))])
        for bas, sup in zip(rangs, rangs[1:]):
            for i in range(n):
                j = (i + 1) % n
                bm.faces.new((bas[i], bas[j], sup[j], sup[i]) if len(sup) > 1 else (bas[i], bas[j], sup[0])).smooth = True
    return [k.add(bm, mat, color=ton, soft=True) for bm, ton in zip(lots, tons)]


@piece("fontaine_boule", "Fontaine à boule de pierre", "outdoor", "outdoor_decor", variants=PIERRES, styles=["contemporain", "japandi", "mediterraneen", "jardin"],
       tags=["jardin", "terrasse", "fontaine", "boule", "pierre", "eau", "galets", "bassin", "zen"], budget=6000)
def fontaine_boule(k):
    p, r, zb = "tint_concrete", 0.225, 0.335
    k.lathe([(0, 0), (0.33, 0), (0.345, 0.004), (0.35, 0.014), (0.352, 0.03), (0.385, 0.055), (0.42, 0.095), (0.436, 0.135), (0.444, 0.148), (0.4455, 0.166), (0.439, 0.176), (0.427, 0.179), (0.413, 0.176), (0.405, 0.166), (0.395, 0.13)], (0, 0, 0), p, 52)
    fond = k.disc(0.8, 0.8, 0.002, (0, 0, 0.134), p, r=0, n=32)
    k.paint(fond, lambda *_: "#4d5a58")
    k.disc(0.798, 0.798, 0.001, (0, 0, 0.1445), "lib_glass", r=0, n=36)
    boule = k.lathe([(r * math.sin(math.radians(q)), zb + r * math.cos(math.radians(q))) for q in (150, 136, 122, 108, 95, 82, 69, 56, 43, 30, 18, 8, 0)], (0, 0, 0), p, 40)
    k.paint(boule, lambda x, y, z: (lambda t: (t, t, t))(0.8 + 0.2 * noise.noise(Vector((x * 9, y * 9, z * 14)))))
    places, essais = [], 0
    while essais < 9000 and len(places) < 104:               # galets serrés entre la boule et le bord, les gros d'abord
        essais += 1
        gros = (0.044, 0.035, 0.026)[min(2, essais // 2600)] * k.rng.uniform(0.9, 1.12)
        a, q = k.rng.uniform(0, math.tau), k.rng.uniform(0.145 + gros, 0.398 - gros)
        x, y = q * math.cos(a), q * math.sin(a)
        if all((x - u) ** 2 + (y - v) ** 2 > (0.9 * (gros + g)) ** 2 for u, v, _, g in places):
            places.append((x, y, 0.137 + k.rng.uniform(0, 0.006), gros))
    galets(k, places, "lib_accent", ("#8d8f8d", "#b9b4a8", "#6f7475", "#d8d2c4"))
    # l'eau : bouillon au sommet, film brillant qui coule sur la boule
    film = [(r * 1.012 * math.sin(math.radians(q)), zb + r * 1.012 * math.cos(math.radians(q))) for q in (122, 108, 95, 82, 69, 56, 43, 30, 18)]
    k.lathe([*film, (0.056, zb + r + 0.004), (0.046, zb + r + 0.014), (0.03, zb + r + 0.025), (0.014, zb + r + 0.031), (0, zb + r + 0.032)], (0, 0, 0), "lib_glass", 40)
    for i in range(9):
        q, d = k.rng.uniform(0, math.tau), k.rng.uniform(0.01, 0.055)
        k.sphere(k.rng.uniform(0.0035, 0.006), (d * math.cos(q), d * math.sin(q), zb + r + 0.036 - 0.35 * d + k.rng.uniform(0, 0.014)), "lib_glass", sub=1)
