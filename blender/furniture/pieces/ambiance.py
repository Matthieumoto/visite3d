"""Ce qui fait vivre le salon : piano, platine, enceintes, poêle, panier à bûches, paravent."""
import math

from kit import at_z, piece, rounded_rect, smooth_path
from pieces.cuisine_objets import melange
from pieces.rangements import BOIS, buche

PIANO = [("noir", "Noir laqué", "#1d1c1e"), ("blanc", "Blanc laqué", "#f1efe9"), ("acajou", "Acajou", "#5e2c20"), ("noyer", "Noyer", "#5d4029")]


@piece("piano_droit", "Piano droit", "decor", "decor", variants=PIANO, styles=["classique"], tags=["salon", "piano", "musique", "instrument", "banquette", "laqué"], budget=7000)
def piano_droit(k):
    m, l, papier = "tint_lacquer", "lib_brass", "lib_paper"
    for s in (-1, 1):
        k.box((0.04, 0.34, 1.13), (s * 0.72, 0.1, 0), m, r=0.004)
        joue = [(-0.069, 0.58), (-0.325, 0.58), (-0.335, 0.59), (-0.335, 0.7), (-0.325, 0.718), (-0.27, 0.735), (-0.16, 0.765), (-0.1, 0.81), (-0.069, 0.87)]
        k.extrude(joue, 0.04, (s * 0.72, 0, 0), m)
        k.box((0.05, 0.25, 0.05), (s * 0.716, -0.195, 0), m, r=0.006)
        k.sweep([(s * 0.716, -0.285, 0.05), (s * 0.716, -0.285, 0.3), (s * 0.716, -0.285, 0.582)], (0.045, 0.05), m, up=(0, 1, 0), scale=[(0.8, 0.8), (0.72, 0.72), (1, 1)], corner=0.008)
        k.box((0.088, 0.162, 0.045), (s * 0.6565, -0.236, 0.6445), m, r=0.004)     # blocs de bout de clavier
    k.box((1.4, 0.27, 0.05), (0, -0.195, 0.595), m, r=0.003)                        # table de clavier
    k.box((1.4, 0.016, 0.062), (0, -0.326, 0.597), m, r=0.003)
    k.box((1.4, 0.02, 0.52), (0, -0.045, 0.07), m, r=0.002, seg=1)
    k.box((1.4, 0.16, 0.07), (0, 0.02, 0), m, r=0.003, seg=1)
    k.box((1.4, 0.02, 0.36), (0, -0.045, 0.77), m, r=0.002, seg=1)
    k.box((1.4, 0.02, 1.05), (0, 0.255, 0.07), m, r=0.001, seg=1)
    k.box((1.49, 0.37, 0.022), (0, 0.092, 1.13), m, r=0.005)
    k.box((1.396, 0.014, 0.125), (0, -0.13, 0.665), m, r=0.004, rot=(-14, 0, 0))   # cylindre relevé
    k.box((1.224, 0.007, 0.005), (0, -0.153, 0.6655), papier, r=0, color="#8e2b2e")
    pas, x0 = 0.0235, -0.611
    for i in range(52):
        x = x0 + pas * (i + 0.5)
        k.box((pas - 0.0009, 0.15, 0.021), (x, -0.234, 0.646), "lib_plastic", r=0)
        if "ABCDEFG"[i % 7] in "ACDFG" and i < 51:
            k.box((0.0105, 0.095, 0.012), (x + pas / 2, -0.2065, 0.6665), "lib_plastic_dark", r=0.0015, seg=1)
    k.box((0.92, 0.035, 0.012), (0, -0.07, 0.832), m, r=0.003, seg=1)               # pupitre et partition ouverte
    k.box((0.9, 0.009, 0.235), (0, -0.064, 0.844), m, r=0.003, seg=1, rot=(-3, 0, 0))
    for s in (-1, 1):
        k.sheet([[(s * 0.225 * u, -0.0725 - 0.011 * math.sin(math.pi * min(1, u * 1.15)) * (1 - 0.35 * v), 0.845 + 0.3 * v) for u in ((1, 0.8, 0.55, 0.3, 0.12, 0) if s < 0 else (0, 0.12, 0.3, 0.55, 0.8, 1))] for v in (0, 0.035, 0.09, 0.5, 1)], papier, thick=0.0012, soft=True)
        for j in range(6):
            for q in range(2):
                k.box((0.165, 0.0004, 0.0022), (s * 0.122, -0.0865 + 0.0009 * j, 0.878 + 0.043 * j + 0.011 * q), papier, r=0, color="#77736c")
    for x in (-0.085, 0, 0.085):
        k.sweep([(x, -0.05, 0.05), (x, -0.11, 0.058), (x, -0.165, 0.046)], (0.032, 0.01), l, scale=[(0.5, 1), (0.75, 1), (1, 1)], corner=0.0045, smooth=0.03)
    k.tube([(-0.69, -0.137, 0.784), (0.69, -0.137, 0.784)], 0.0035, l, seg=6)
    y = -0.47                                                # banquette, à moitié sous le clavier
    k.cushion(0.55, 0.33, 0.05, (0, y, 0.44), "lib_velvet", r=0.018, crown=0.012, res=0.08, color="#6f7472")
    k.box((0.54, 0.32, 0.06), (0, y, 0.382), m, r=0.003)
    for s in (-1, 1):
        for t in (-1, 1):
            k.sweep([(s * 0.243, y + t * 0.133, 0), (s * 0.243, y + t * 0.133, 0.384)], (0.036, 0.036), m, up=(0, 1, 0), scale=[(0.62, 0.62), (1, 1)], corner=0.005)
    k.surface(1.152)


@piece("platine_vinyle", "Platine vinyle", "decor", "decor", mount="surface", variants=[BOIS[1], BOIS[0], BOIS[2], BOIS[3]], tags=["salon", "platine", "vinyle", "tourne-disque", "musique", "hi-fi"])
def platine_vinyle(k):
    n, acier, xc, yc = "lib_plastic_dark", "lib_steel", -0.058, 0.0
    for x in (-0.18, 0.18):
        for y in (-0.135, 0.135):
            k.cyl(0.02, 0.017, 0.015, (x, y, 0), n, seg=16)
    k.box((0.45, 0.36, 0.055), (0, 0, 0.014), "tint_oak", r=0.006)
    k.box((0.434, 0.344, 0.0035), (0, 0, 0.0685), n, r=0.0012, seg=1)
    k.lathe([(0, 0), (0.146, 0), (0.15, 0.003), (0.15, 0.016), (0.1475, 0.0185), (0, 0.0185)], (xc, yc, 0.073), acier, 44)
    k.lathe([(0, 0), (0.1495, 0), (0.1505, 0.0012), (0.1495, 0.0024), (0, 0.0024)], (xc, yc, 0.092), n, 44)
    for r0, r1 in ((0.057, 0.0585), (0.082, 0.0835), (0.113, 0.1145), (0.1425, 0.1445)):
        k.ring(r0, r1, (xc, yc, 0.0948), n, 40, color="#7c7c7c")
    k.cyl(0.05, 0.05, 0.0006, (xc, yc, 0.0943), "lib_paper", seg=30, bevel=0, color="#b5603f")
    k.ring(0.02, 0.0215, (xc, yc, 0.0953), "lib_paper", 24, color="#f0e2c4")
    k.cyl(0.0032, 0.0025, 0.012, (xc, yc, 0.0945), acier, seg=10)
    px, py = 0.165, 0.105                                    # bras de lecture
    k.lathe([(0, 0), (0.032, 0), (0.032, 0.006), (0.02, 0.008), (0.019, 0.03), (0.012, 0.034), (0.011, 0.05), (0, 0.05)], (px, py, 0.072), acier, 24)
    k.tube([(px + 0.012, py + 0.05, 0.116), (px, py, 0.116), (px - 0.006, py - 0.07, 0.1155), (px - 0.03, py - 0.13, 0.113), (px - 0.075, py - 0.165, 0.1105)], 0.004, acier, seg=9, smooth=0.018)
    k.cyl(0.0135, 0.0135, 0.026, (px + 0.0145, py + 0.064, 0.116), n, seg=18, rot=(90, 0, -14))
    k.box((0.018, 0.034, 0.008), (px - 0.09, py - 0.177, 0.1035), n, r=0.0015, seg=1, rot=(4, 0, -52))
    k.box((0.004, 0.004, 0.0085), (px - 0.094, py - 0.179, 0.0955), acier, r=0)
    k.cyl(0.004, 0.004, 0.022, (px - 0.012, py - 0.052, 0.072), acier, seg=10)
    k.cyl(0.015, 0.014, 0.012, (0.175, -0.135, 0.072), acier, seg=22)
    k.cyl(0.007, 0.007, 0.005, (0.135, -0.14, 0.072), acier, seg=14)
    debut, c = len(k.parts), rounded_rect(0.446, 0.352, 0.008, 2)                   # capot relevé
    k.loft([at_z([(x * q, y * q) for x, y in c], z, 0, -0.178) for q, z in ((0.985, 0.055), (0.985, 0), (1, 0), (1, 0.055), (0.99, 0.058))], "lib_glass")
    k.group(debut, (0, 0.176, 0.076), (-64, 0, 0))
    for x in (-0.15, 0.15):
        k.cyl(0.006, 0.006, 0.034, (x - 0.017, 0.178, 0.077), acier, seg=10, rot=(0, 90, 0))


def haut_parleur(k, z, r, y):
    """Membrane en creux, anneau vissé, cache central : à poser devant un trou de rayon r."""
    k.lathe([(r * 1.1, 0), (r * 1.1, 0.003), (r * 1.02, 0.0048), (r * 0.97, 0.002)], (0, y, z), "lib_steel", 44, rot=(90, 0, 0))
    k.lathe([(r * 0.98, 0.001), (r * 0.9, 0.0055), (r * 0.8, -0.002)], (0, y, z), "lib_plastic_dark", 44, rot=(90, 0, 0))
    k.lathe([(r * 0.8, -0.002), (r * 0.3, -0.018), (r * 0.27, -0.012), (r * 0.15, -0.006), (0, -0.004)], (0, y, z), "lib_paper", 28, rot=(90, 0, 0), color="#4b4a48")


@piece("enceinte", "Enceinte colonne", "decor", "decor", variants=[BOIS[1], BOIS[0], BOIS[2], BOIS[3]], tags=["salon", "enceinte", "haut-parleur", "musique", "hi-fi", "son"])
def enceinte(k):
    n = "lib_plastic_dark"
    demi = [(0.1, -0.14), (0.105, -0.09), (0.106, -0.03), (0.102, 0.03), (0.092, 0.085), (0.077, 0.13), (0.06, 0.15)]
    contour = demi + [(-x, y) for x, y in demi[::-1]]
    k.loft([at_z(contour, z, k=q) for q, z in ((0.985, 0.035), (1, 0.038), (1, 0.957), (0.985, 0.96), (0.94, 0.96))], "tint_oak", grain=2)
    cx = [math.tau * i / 36 for i in range(36)]
    hps = [(0.845, 0.028), (0.725, 0.066), (0.55, 0.074), (0.37, 0.074)]

    def bord(dx, z0, z1):
        return [(-dx, z0), (dx, z0), (dx, z1), (-dx, z1)]
    k.holes(bord(0.094, 0.045, 0.95), [[(r * math.cos(a), z + r * math.sin(a)) for a in cx] for z, r in hps], 0.013, (0, -0.1405, 0), n, r=0.002, rot=(90, 0, 0))
    k.box((0.18, 0.001, 0.88), (0, -0.1415, 0.057), n, r=0)
    for z, r in hps[1:]:
        haut_parleur(k, z, r, -0.1535)
    k.lathe([(0.031, 0), (0.031, 0.002), (0.024, 0.003), (0.0155, -0.004), (0.013, -0.002), (0.008, 0.0015), (0, 0.003)], (0, -0.1535, 0.845), "lib_steel", 26, rot=(90, 0, 0))
    k.lathe([(0.038, 0), (0.038, 0.002), (0.034, 0.003), (0.028, -0.002), (0, -0.002)], (0, -0.1535, 0.15), "lib_paper", 24, rot=(90, 0, 0), color="#131314")   # évent
    k.plate(0.27, 0.35, 0.014, (0, 0.005, 0.012), n, corner=0.02, r=0.003, n=3)
    k.box((0.16, 0.24, 0.012), (0, 0.005, 0.025), n, r=0.001, seg=1)
    for x in (-0.115, 0.115):
        for y in (-0.15, 0.16):
            k.cyl(0.004, 0.009, 0.013, (x, y, 0), "lib_steel", seg=12)
    k.surface(0.96)


POELES = [("noir", "Noir mat", "#2a2b2d"), ("ivoire", "Ivoire émaillé", "#e9e1cf"), ("sauge", "Vert sauge", "#87957d"), ("rouille", "Rouille", "#8a4a32")]


def flamme(k, x, y, z, h, w, cap=0.0, phase=0.0):
    """Langue de feu : ruban qui ondule et s'effile, du jaune clair au pied à l'orange rouge en pointe."""
    (c, s), rangs = (math.cos(math.radians(cap)), math.sin(math.radians(cap))), []
    for i in range(7):
        t = i / 6
        demi = w / 2 * math.sin(math.pi * (0.12 + 0.88 * t) ** 0.62) + 0.0004
        dx = w * 0.42 * math.sin(phase + 4.4 * t) * t
        rangs.append([(x + c * (dx + q * demi) - s * abs(q) * demi * 0.5, y + s * (dx + q * demi) + c * abs(q) * demi * 0.5, z + h * t) for q in (-1, 0, 1)])
    return k.paint(k.sheet(rangs, "lib_flame", soft=True), lambda _x, _y, zz: melange("#fff0b4", "#ff5312", min(1, max(0, (zz - z) / h)) ** 0.8))


@piece("poele_bois", "Poêle à bois rond", "decor", "decor", variants=POELES, styles=["scandinave", "industriel"], tags=["salon", "poêle", "bois", "feu", "cheminée", "conduit", "chauffage"], budget=7000)
def poele_bois(k):
    m, f, r = "tint_lacquer", "lib_metal_black", 0.24

    def tole(a0, a1, z0, z1, rr=r, ep=0.006, mat=m, n=None, dedans=False):
        """Tôle cintrée, angles en degrés comptés depuis l'avant (-Y)."""
        n = n or max(2, round(abs(a1 - a0) / 11))
        pts = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        return k.sheet([[(rr * math.sin(a), -rr * math.cos(a), z) for a in (pts[::-1] if dedans else pts)] for z in (z0, z1)], mat, thick=ep)
    k.cyl(0.36, 0.36, 0.006, (0, -0.06, 0), f, seg=44)       # plaque de sol
    k.cyl(0.215, 0.215, 0.05, (0, 0, 0.006), f, seg=40)
    k.cyl(r + 0.002, r + 0.002, 0.016, (0, 0, 0.05), m, seg=44, bevel=0.004)
    tole(52, 308, 0.066, 1.02)
    for a0, a1, z0, z1 in ((-52, 52, 0.066, 0.1), (-52, -40, 0.1, 0.4), (40, 52, 0.1, 0.4), (-52, 52, 0.4, 0.455), (-52, 52, 0.915, 1.02)):
        tole(a0, a1, z0, z1)
    tole(68, 292, 0.1, 0.4, 0.228, 0.004, f, dedans=True)    # niche à bûches
    for z in (0.1, 0.396):
        k.cyl(0.232, 0.232, 0.004, (0, 0, z), f, seg=36, bevel=0)
    for i, (x, z, rr) in enumerate(((-0.085, 0.147, 0.041), (0.0, 0.143, 0.038), (0.083, 0.148, 0.042), (-0.045, 0.22, 0.04), (0.042, 0.222, 0.041), (0.0, 0.295, 0.038))):
        buche(k, (x, -0.2 + 0.006 * (i % 3), z), (x, -0.02, z + 0.002), rr, fendue=i % 2)
    for i in range(6):                                       # foyer en briques réfractaires, un pan toutes les 40°
        a = math.radians(80 + 40 * i)
        k.box((0.142, 0.02, 0.446), (0.202 * math.sin(a), -0.202 * math.cos(a), 0.464), "lib_paper", r=0.003, seg=1, rot=(0, 0, math.degrees(a)), color="#4d443c")
    k.cyl(0.226, 0.226, 0.012, (0, 0, 0.452), "lib_paper", seg=36, bevel=0, color="#332c27")
    k.cyl(0.226, 0.226, 0.006, (0, 0, 0.908), f, seg=36, bevel=0)
    for a0, a1, z0, z1 in ((-51, 51, 0.458, 0.496), (-51, 51, 0.874, 0.912), (-51, -43, 0.496, 0.874), (43, 51, 0.496, 0.874)):
        tole(a0, a1, z0, z1, r + 0.007, 0.01, f)             # cadre de porte ; pas de vitre : son voile gris éteindrait le feu
    c, s = math.cos(math.radians(47)), math.sin(math.radians(47))
    k.tube([((r + 0.008) * s, -(r + 0.008) * c, 0.61), ((r + 0.036) * s, -(r + 0.036) * c, 0.615), ((r + 0.036) * s, -(r + 0.036) * c, 0.755), ((r + 0.008) * s, -(r + 0.008) * c, 0.76)], 0.006, "lib_zinc", seg=8)
    for a, b, rr in (((-0.13, -0.05, 0.492), (0.11, -0.11, 0.494), 0.028), ((-0.11, -0.13, 0.49), (0.13, -0.03, 0.496), 0.026), ((-0.08, -0.07, 0.536), (0.1, -0.085, 0.543), 0.024)):
        k.tube([a, b], rr, "lib_bark", seg=9, color="#6b554a")
    k.disc(0.26, 0.15, 0.012, (0, -0.075, 0.464), "lib_flame", r=0.004, n=16, color="#d0481a")      # braises
    for x, y, h, w, cap, ph in ((-0.075, -0.085, 0.17, 0.06, 12, 0.4), (-0.036, -0.06, 0.27, 0.078, -14, 2.6), (0.012, -0.095, 0.21, 0.066, 8, 4.1), (0.03, -0.055, 0.31, 0.084, 20, 0.9),
                                (0.074, -0.08, 0.2, 0.062, -10, 3.4), (-0.012, -0.11, 0.13, 0.05, 30, 5.2), (0.104, -0.05, 0.13, 0.046, 24, 1.8), (-0.1, -0.05, 0.12, 0.046, -26, 3.0), (0.045, -0.115, 0.12, 0.044, -18, 0.2)):
        flamme(k, x, y, 0.488, h * 1.06, w, cap, ph)
    k.lathe([(0, 0), (r + 0.004, 0), (r + 0.007, 0.004), (r + 0.007, 0.014), (r + 0.003, 0.018), (0, 0.018)], (0, 0, 1.02), m, 48)
    k.lathe([(0.1, 0), (0.1, 0.006), (0.084, 0.012), (0.082, 0.03), (0.076, 0.032)], (0, 0.03, 1.038), f, 32)
    k.tube([(0, 0.03, 1.04), (0, 0.03, 2.45)], 0.075, f, seg=30)
    for z in (1.42, 1.93):
        k.tube([(0, 0.03, z), (0, 0.03, z + 0.035)], 0.0775, f, seg=30)
    k.lathe([(0.076, 0), (0.15, 0.004), (0.15, 0.01), (0.076, 0.01)], (0, 0.03, 2.44), f, 36)
    k.tube([(0.06, 0.03, 1.27), (0.1, 0.03, 1.27)], 0.004, "lib_zinc", seg=7)
    k.sphere(0.011, (0.104, 0.03, 1.259), "lib_zinc", sub=2)
    k.light((0, -0.16, 0.66), "#ff9d57", 5.0, 3.6)


@piece("panier_buches", "Panier à bûches en cuir", "decor", "decor", variants=[("cognac", "Cuir cognac", "#a5663a"), ("noir", "Cuir noir", "#2d2a28"), ("brun", "Cuir brun", "#5d3d2b"), ("sable", "Cuir sable", "#c4a57e")],
       styles=["scandinave", "industriel"], tags=["salon", "bûches", "bois", "panier", "cheminée", "poêle", "cuir"])
def panier_buches(k):
    f, m = "lib_metal_black", "tint_leather"
    for x in (-0.225, 0.225):                                # deux arceaux fermés, réunis par les tringles
        k.tube([(x, y, 0.23 + z) for y, z in rounded_rect(0.4, 0.45, 0.05, 7)], 0.0065, f, seg=8, closed=True)
    for y in (-0.2, 0.2):
        k.tube([(-0.225, y, 0.4), (0.225, y, 0.4)], 0.0065, f, seg=8)
        k.tube([(-0.225, y * 0.6, 0.012), (0.225, y * 0.6, 0.012)], 0.005, f, seg=7)
    demi = [(-0.2, 0.41), (-0.21, 0.4), (-0.2, 0.37), (-0.185, 0.25), (-0.16, 0.14), (-0.11, 0.075), (-0.05, 0.052), (0, 0.048)]
    profil = smooth_path([(0, y, z) for y, z in demi + [(-y, z) for y, z in demi[-2::-1]]], 0.035)
    k.sheet([[(x, p.y, p.z + 0.004 * math.sin(11 * x + 14 * p.y)) for p in profil] for x in (0.205, 0.1, 0, -0.1, -0.205)], m, thick=0.004, soft=True)
    for y in (-0.21, 0.21):                                  # rivets du rabat
        for x in (-0.16, -0.05, 0.05, 0.16):
            k.cyl(0.006, 0.006, 0.003, (x, y, 0.365) if y < 0 else (x, y - 0.0, 0.365), "lib_brass", seg=10, bevel=0.001, rot=(90 if y < 0 else -90, 0, 0))
    pos = [(-0.085, 0.112, 0.05, 0), (0.02, 0.108, 0.048, 1), (0.105, 0.128, 0.044, 0), (-0.125, 0.2, 0.043, 0), (-0.03, 0.202, 0.05, 0), (0.068, 0.208, 0.046, 1), (0.142, 0.222, 0.036, 0), (-0.125, 0.288, 0.045, 1), (-0.03, 0.298, 0.045, 0), (0.06, 0.302, 0.046, 0), (0.138, 0.31, 0.034, 0), (-0.075, 0.378, 0.041, 0), (0.02, 0.386, 0.042, 1), (0.105, 0.378, 0.036, 0)]
    for y, z, r, q in pos:
        d = k.rng.uniform(-0.02, 0.02)
        buche(k, (-0.21 + d, y, z), (0.21 + d, y + k.rng.uniform(-0.006, 0.006), z), r, fendue=q, n=15)


@piece("paravent", "Paravent en cannage", "decor", "decor", variants=BOIS, styles=["scandinave", "classique"], tags=["salon", "chambre", "paravent", "cannage", "séparation", "trois panneaux", "arche"])
def paravent(k):
    b, w, h, haut = "tint_oak", 0.46, 1.52, 0.2

    def arche(a, bb, n=24):
        return [(a * math.cos(math.pi * i / n), h + bb * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for i, (x, cap) in enumerate(((-0.415, 27), (0, -27), (0.415, 27))):
        debut, a = len(k.parts), w / 2 - 0.012
        k.sweep([(a, 0, 0), (a, 0, h * 0.5), *[(x1, 0, z1) for x1, z1 in arche(a, haut)], (-a, 0, h * 0.5), (-a, 0, 0)], (0.02, 0.024), b, up=(0, 1, 0), corner=0.005, n=1)
        for z, ep in ((0.1, 0.03), (0.62, 0.03)):
            k.box((2 * a - 0.022, 0.018, ep), (0, 0, z), b, r=0.002, seg=1, grain=0)
        for q in range(6):                                   # bas à claire-voie
            k.box((0.05, 0.009, 0.491), (-0.1775 + 0.071 * q, 0, 0.1295), b, r=0.002, seg=1, grain=2)
        contour = [(-a + 0.006, 0.64), (a - 0.006, 0.64), *arche(a - 0.006, haut - 0.006)]
        k.prism(contour, 0.004, (0, 0.002, 0), "lib_cane", r=0, rot=(90, 0, 0))
        k.group(debut, (x, 0, 0), (0, 0, cap))
    s = w / 2 * math.sin(math.radians(27))
    for x, y in ((-0.2075, 1), (0.2075, -1)):
        for z in (0.35, 0.95, 1.45):
            k.cyl(0.005, 0.005, 0.05, (x, y * s * 1.03, z), "lib_brass", seg=10)
