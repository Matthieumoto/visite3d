"""Cuisine : meubles bas, hauts et colonnes alignables, électroménager, îlot et objets de plan de travail.

Meubles bas : plan à 0,91 m, profondeur 0,60 m tout compris (le plan déborde de 35 mm, les poignées restent dessous) :
deux voisins posés côte à côte, dos au même mur, ont leurs plans et leurs façades exactement dans le même alignement.
"""
import math

from mathutils import Vector

from kit import at_z, bm_box, bm_prism, linear, oval, piece, rounded_rect, smooth_path, uv_box

FACADES = [("blanc", "Blanc", "#f2f1ec"), ("sauge", "Vert sauge", "#a2ad94"), ("sable", "Sable", "#d8ccb8"), ("bleu", "Bleu nuit", "#46566a")]
PLAN, EP = 0.91, 0.038              # dessus et épaisseur du plan de travail
Z0, Z1 = 0.12, PLAN - EP            # haut de la plinthe, dessous du plan
AVANT, DOS = -0.265, 0.30           # nu des façades, mur
JEU, CADRE = 0.003, 0.055
STYLES = ["scandinave", "industriel", "classique"]


# --------------------------------------------------------------------------- éléments communs

def decale(outline, dx, dy):
    return [(x + dx, y + dy) for x, y in outline]


def plan(k, x0, x1, trou=None):
    """Plan chêne : chant avant arrondi, bouts nets. trou = (x0, x1, y0, y1) : découpe pour un évier."""
    r, xc, w = 0.004, (x0 + x1) / 2, x1 - x0

    def bande(y0, y1, xa, xb):
        k.extrude([(y0, 0), (y1, 0), (y1, EP), (y0, EP)], xb - xa, ((xa + xb) / 2, 0, Z1), "lib_oak")

    fin = trou[2] if trou else DOS
    arcs = [(-DOS + r + r * math.cos(a), EP - r + r * math.sin(a)) for a in (math.pi / 2, 2.09, 2.62, math.pi)]
    arcs += [(-DOS + r + r * math.cos(a), r + r * math.sin(a)) for a in (math.pi, 3.67, 4.19, 1.5 * math.pi)]
    k.extrude([(fin, 0), (fin, EP)] + arcs, w, (xc, 0, Z1), "lib_oak")
    if trou:
        bande(trou[3], DOS, x0, x1)
        bande(trou[2], trou[3], x0, trou[0])
        bande(trou[2], trou[3], trou[1], x1)


def caisson(k, x0, x1, z0=Z0, z1=Z1, ouvert=False, socle=True, fond="lib_plastic_dark"):
    """Corps du meuble derrière les façades, fond sombre visible dans les jeux, plinthe en retrait."""
    w, xc, y0 = x1 - x0, (x0 + x1) / 2, AVANT + 0.0245
    if ouvert:                      # sous un évier : pas de dessus
        for s in (-1, 1):
            k.box((0.018, DOS - y0, z1 - z0), (xc + s * (w / 2 - 0.009), (DOS + y0) / 2, z0), "tint_lacquer", r=0.001, seg=1)
        k.box((w - 0.04, DOS - y0, 0.018), (xc, (DOS + y0) / 2, z0), "tint_lacquer", r=0, seg=1)
        k.box((w - 0.04, 0.008, z1 - z0 - 0.02), (xc, DOS - 0.006, z0 + 0.02), "tint_lacquer", r=0, seg=1)
    else:
        k.box((w, DOS - y0, z1 - z0), (xc, (DOS + y0) / 2, z0), "tint_lacquer", r=0.001, seg=1)
    k.box((w - 0.003, 0.0025, z1 - z0 - 0.003), (xc, y0 - 0.002, z0 + 0.0015), fond, r=0)
    if socle:
        ys = AVANT + 0.055
        k.box((w, DOS - ys, z0 + 0.001), (xc, (DOS + ys) / 2, 0), "tint_lacquer", r=0)


def portes(k, x0, x1, n, z0, z1, sens=None, prise="haut", cadre=CADRE, avant=AVANT):
    """n portes de front ; sens = côté de la poignée de chaque porte (-1 gauche, 1 droite) ; prise = en haut (meuble bas) ou en bas."""
    pas = (x1 - x0) / n
    sens = sens or ([1, -1] * n)[:n]
    for i in range(n):
        w, xc = pas - JEU, x0 + pas * (i + 0.5)
        k.front(w, z1 - z0 - JEU, (xc, avant, z0 + JEU / 2), "tint_lacquer", frame=cadre)
        z = z1 - 0.15 if prise == "haut" else z0 + 0.15 if prise == "bas" else (z0 + z1) / 2
        k.handle((xc + sens[i] * (w / 2 - CADRE / 2), avant, z), length=0.17, vertical=True)


def tiroirs(k, x0, x1, hauteurs, z1=Z1, avant=AVANT):
    """Tiroirs de haut en bas ; les bas sont plats, les hauts ont un cadre."""
    xc, w, z = (x0 + x1) / 2, x1 - x0 - JEU, z1
    for h in hauteurs:
        k.front(w, h - JEU, (xc, avant, z - h + JEU / 2), "tint_lacquer", frame=CADRE if h > 0.2 else 0)
        k.handle((xc, avant, z - CADRE / 2 - 0.002 if h > 0.2 else z - h / 2), length=min(0.32, w * 0.5))
        z -= h


def col_de_cygne(k, x, y, z, h=0.24, r=0.09, mat="lib_chrome"):
    """Mitigeur d'évier : bec haut, levier à droite."""
    k.lathe([(0, 0), (0.026, 0), (0.026, 0.006), (0.021, 0.010), (0.021, 0.055), (0.016, 0.062), (0, 0.062)], (x, y, z), mat, 24)
    arc = [(x, y - r + r * math.cos(a), z + h + r * math.sin(a)) for a in [math.pi * i / 12 for i in range(1, 13)]]
    k.tube([(x, y, z + 0.05), (x, y, z + h), *arc, (x, y - 2 * r, z + h - 0.045)], 0.0105, mat, seg=12)
    k.cyl(0.0128, 0.0128, 0.022, (x, y - 2 * r, z + h - 0.064), mat, seg=16)
    k.tube([(x + 0.017, y, z + 0.034), (x + 0.046, y, z + 0.034)], 0.0115, mat, seg=14)
    k.tube([(x + 0.041, y, z + 0.036), (x + 0.056, y - 0.012, z + 0.105)], 0.0042, mat, seg=8)


# --------------------------------------------------------------------------- évier

def cuve(k, xc, yc, w, d, z, fond, mat="lib_steel"):
    """Bac embouti : parois presque droites, angles ronds, fond vers la bonde."""
    def tranche(dw, coin, zz):
        return at_z(rounded_rect(w - dw, d - dw, coin, 5), zz, xc, yc)
    bas = rounded_rect(w - 0.09, d - 0.09, 0.04, 5)
    trou = [(0.043 * math.cos(math.atan2(y, x)), 0.043 * math.sin(math.atan2(y, x))) for x, y in bas]
    k.loft([tranche(0, 0.06, z), tranche(0.007, 0.057, z - 0.004), tranche(0.012, 0.055, z - 0.014), tranche(0.026, 0.052, z - fond + 0.028),
            tranche(0.042, 0.048, z - fond + 0.008), tranche(0.09, 0.04, z - fond), at_z(trou, z - fond - 0.004, xc, yc)], mat, caps=(False, False))
    zb = z - fond - 0.005
    k.lathe([(0, -0.006), (0.047, -0.006), (0.047, 0.0025), (0.041, 0.0035), (0.036, 0.001), (0.033, -0.003), (0.012, -0.004), (0.011, 0.003), (0.006, 0.005), (0, 0.005)],
            (xc, yc, zb), "lib_chrome", 24)
    for i in range(8):
        a = math.tau * i / 8
        k.prism(oval(0.008, 0.008, 6), 0.0012, (xc + 0.023 * math.cos(a), yc + 0.023 * math.sin(a), zb - 0.004), "lib_plastic_dark", r=0)


def egouttoir_raye(k, x0, x1, y0, y1, z, n=9):
    """Paillasse en creux : n nervures qui mènent à la cuve."""
    def doux(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)
    us, ny = (0, 0.03, 0.08, 0.16, 0.5, 0.84, 0.92, 0.97, 1), n * 4
    rows = []
    for j in range(ny + 1):
        v = j / ny
        row = []
        for u in us:
            bord = doux(min(u, 1 - u) / 0.13) * doux(min(v, 1 - v) / 0.05)
            row.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z - bord * (0.0048 - 0.0042 * (0.5 - 0.5 * math.cos(math.tau * n * v)))))
        rows.append(row)
    k.sheet(rows, "lib_steel")


@piece("evier_140", "Meuble évier 2 bacs 140", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "évier", "inox", "meuble bas", "robinet", "plan de travail"])
def evier_140(k):
    caisson(k, -0.7, 0.7, ouvert=True)
    portes(k, -0.7, 0.7, 3, Z0, Z1, sens=(1, 1, -1))
    plan(k, -0.7, 0.7, trou=(-0.562, 0.562, -0.236, 0.226))
    yc, z, lw, lp = -0.005, PLAN, 1.16, 0.50
    bacs = [(-0.385, 0.34), (-0.015, 0.34)]
    trous = [decale(rounded_rect(w, 0.39, 0.06, 5), x, -0.035) for x, w in bacs]
    trous.append(decale(rounded_rect(0.36, 0.40, 0.012, 2), 0.363, -0.035))
    k.holes(decale(rounded_rect(lw - 0.012, lp - 0.012, 0.014, 4), 0, 0), trous, 0.0025, (0, yc, z), "lib_steel", r=0.0008)
    bord = [(0, 0), (0.001, 0.0045), (0.012, 0.0048), (0.018, 0.002)]
    k.loft([at_z(rounded_rect(lw - 2 * i, lp - 2 * i, 0.02, 5), z + h, 0, yc) for i, h in bord], "lib_steel", caps=(False, False))
    for x, w in bacs:
        cuve(k, x, yc - 0.035, w, 0.39, z + 0.0022, 0.155)
    egouttoir_raye(k, 0.363 - 0.184, 0.363 + 0.184, yc - 0.035 - 0.204, yc - 0.035 + 0.204, z + 0.0014)
    col_de_cygne(k, -0.2, 0.205, z + 0.002)
    k.surface(PLAN)


# --------------------------------------------------------------------------- meubles bas

@piece("bas_60_tiroirs", "Meuble bas 3 tiroirs 60", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble bas", "tiroirs", "casserolier", "plan de travail"])
def bas_60_tiroirs(k):
    caisson(k, -0.3, 0.3)
    tiroirs(k, -0.3, 0.3, (0.152, 0.3, 0.3))
    plan(k, -0.3, 0.3)
    k.surface(PLAN)


@piece("bas_80_portes", "Meuble bas 2 portes 80", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble bas", "portes", "plan de travail"])
def bas_80_portes(k):
    caisson(k, -0.4, 0.4)
    portes(k, -0.4, 0.4, 2, Z0, Z1)
    plan(k, -0.4, 0.4)
    k.surface(PLAN)


@piece("bas_40", "Meuble bas tiroir et porte 40", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble bas", "tiroir", "plan de travail"])
def bas_40(k):
    caisson(k, -0.2, 0.2)
    tiroirs(k, -0.2, 0.2, (0.152,))
    portes(k, -0.2, 0.2, 1, Z0, Z1 - 0.152, sens=(1,))
    plan(k, -0.2, 0.2)
    k.surface(PLAN)


def dalle(k, poly, vifs, z, h, mat, grain):
    """Plaque polygonale : seules les arêtes horizontales qui bordent le vide (vifs) sont arrondies."""
    import bmesh
    bm = bm_prism(poly, h, 0)
    bords = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and any(vif((e.verts[0].co + e.verts[1].co) / 2) for vif in vifs)]
    if bords:
        bmesh.ops.bevel(bm, geom=bords, offset=0.004, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    uv_box(bm, (0, 0), grain)
    return k.add(bm, mat, (0, 0, z), keep_uv=True)


@piece("bas_angle_90", "Meuble bas d'angle 90 x 90", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble bas", "angle", "coin", "plan de travail"])
def bas_angle_90(k):
    m, f = 0.45, 0.115                                    # demi-côté ; nu des deux façades du creux
    def equerre(c, bord=m):
        return [(-bord, bord), (-bord, -bord), (c, -bord), (c, -c), (bord, -c), (bord, bord)]
    c = f - 0.0245
    k.prism(equerre(c), Z1 - Z0, (0, 0, Z0), "tint_lacquer", r=0)
    k.prism([(c - 0.01, -m + 0.002), (c + 0.0025, -m + 0.002), (c + 0.0025, -c - 0.0025), (m - 0.002, -c - 0.0025), (m - 0.002, -c + 0.01), (c - 0.01, -c + 0.01)],
            Z1 - Z0 - 0.003, (0, 0, Z0 + 0.0015), "lib_plastic_dark", r=0)
    k.prism(equerre(f - 0.055), Z0 + 0.001, (0, 0, 0), "tint_lacquer", r=0)
    w, h = m - f - JEU * 1.5, Z1 - Z0 - JEU
    k.front(w, h, ((f + m) / 2 + JEU / 4, -f, Z0 + JEU / 2), "tint_lacquer", frame=CADRE)
    k.front(w, h, (f, -(f + m) / 2 - JEU / 4, Z0 + JEU / 2), "tint_lacquer", frame=CADRE, rot=(0, 0, 90))
    k.handle((m - JEU / 2 - CADRE / 2, -f, Z1 - 0.15), length=0.17, vertical=True)
    e = f + 0.035
    dalle(k, [(-m, m), (-m, -e), (e, -e), (m, -e), (m, m)], [lambda p: abs(p.y + e) < 1e-4 and p.x > e], Z1, EP, "lib_oak", 0)
    dalle(k, [(-m, -e), (-m, -m), (e, -m), (e, -e)], [lambda p: abs(p.x - e) < 1e-4], Z1, EP, "lib_oak", 1)
    k.surface(PLAN)


# --------------------------------------------------------------------------- four, plaque, lave-vaisselle

def plaque_induction(k, x, y, z):
    """Verre noir 58 x 51, quatre zones tracées, bandeau tactile."""
    k.plate(0.58, 0.51, 0.005, (x, y, z), "lib_screen", corner=0.006, r=0.0015, n=3)
    zt = z + 0.0058
    for dx, dy, r in ((-0.14, -0.095, 0.09), (-0.14, 0.13, 0.105), (0.14, -0.095, 0.105), (0.14, 0.13, 0.075)):
        k.ring(r - 0.0022, r, (x + dx, y + dy, zt), "lib_steel", n=44)
        k.ring(r * 0.62, r * 0.62 + 0.0012, (x + dx, y + dy, zt), "lib_steel", n=32)
    for i in range(-4, 5):
        k.box((0.008 if i else 0.016, 0.0016, 0.0006), (x + i * 0.026, y - 0.226, zt - 0.0003), "lib_steel", r=0)
        if abs(i) in (1, 3):
            k.box((0.0016, 0.008, 0.0006), (x + i * 0.026, y - 0.226, zt - 0.0002), "lib_steel", r=0)


def four(k, x, z, w=0.594, h=0.594):
    """Four encastré : bandeau inox à cadran et deux boutons, porte vitrée sur cavité à grilles."""
    y, bandeau = AVANT, 0.1
    k.box((w, 0.022, bandeau), (x, y + 0.011, z + h - bandeau), "lib_steel", r=0.002, seg=1)
    k.box((0.15, 0.002, 0.05), (x, y - 0.0005, z + h - bandeau / 2 - 0.025), "lib_screen", r=0.0006, seg=1)
    k.digits("12:30", (x, y - 0.0019, z + h - bandeau / 2 - 0.011), 0.022, "lib_steel")
    for s in (-1, 1):
        k.lathe([(0, 0), (0.024, 0), (0.024, 0.003), (0.0195, 0.004), (0.018, 0.02), (0.0165, 0.022), (0, 0.022)], (x + s * 0.185, y, z + h - bandeau / 2), "lib_steel", 24, rot=(90, 0, 0))
        k.box((0.0022, 0.002, 0.012), (x + s * 0.185, y - 0.0225, z + h - bandeau / 2 + 0.002), "lib_screen", r=0)
    hp = h - bandeau - 0.004
    porte = [(-w / 2, 0), (w / 2, 0), (w / 2, hp), (-w / 2, hp)]
    vitre = decale(rounded_rect(w - 0.15, hp - 0.19, 0.012, 4), 0, hp / 2 - 0.015)
    k.holes(porte, [vitre], 0.02, (x, y + 0.02, z), "lib_screen", r=0.002, rot=(90, 0, 0))
    k.box((w - 0.14, 0.003, hp - 0.18), (x, y + 0.008, z + 0.075), "lib_glass", r=0, color="#3a4146")
    cw, ch, cp, cz = w - 0.12, hp - 0.16, 0.34, z + 0.065
    cavite = [[(x + a * cw / 2, yy, cz + ch * (0.5 + b / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for yy in (y + 0.021, y + 0.021 + cp)]
    k.loft([cavite[1], cavite[0]], "lib_screen", caps=(True, False), flip=True)
    for zz in (0.09, 0.2):
        for i in range(9):
            k.box((0.003, cp - 0.04, 0.003), (x + (i / 8 - 0.5) * (cw - 0.03), y + 0.03 + cp / 2, cz + zz), "lib_steel", r=0)
        for dy in (0.05, cp - 0.02):
            k.box((cw - 0.004, 0.005, 0.005), (x, y + dy, cz + zz - 0.004), "lib_steel", r=0)
    zp = z + hp - 0.045
    k.tube([(x - w / 2 + 0.04, y - 0.018, zp), (x + w / 2 - 0.04, y - 0.018, zp)], 0.0065, "lib_steel", seg=12)
    for s in (-1, 1):
        k.box((0.012, 0.02, 0.012), (x + s * (w / 2 - 0.06), y - 0.009, zp - 0.006), "lib_steel", r=0.002, seg=1)
    return zp


@piece("four_plaque_60", "Four encastré et plaque induction 60", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "four", "plaque", "induction", "cuisson", "électroménager"])
def four_plaque_60(k):
    caisson(k, -0.3, 0.3, z1=Z0 + 0.15, fond="lib_screen")
    for s in (-1, 1):
        k.box((0.0028, DOS - AVANT - 0.02, Z1 - Z0 - 0.15), (s * 0.2986, (DOS + AVANT + 0.02) / 2, Z0 + 0.15), "tint_lacquer", r=0)
    k.front(0.597, 0.147, (0, AVANT, Z0 + JEU / 2), "tint_lacquer")
    zp = four(k, 0, Z0 + 0.153)
    k.hung(0.2, 0.31, 0.24, (0.12, AVANT - 0.018, zp), "lib_cotton", bar=0.0068, thick=0.0025, wave=0.003, nx=12)
    plan(k, -0.3, 0.3)
    plaque_induction(k, 0, 0.005, PLAN)


@piece("lave_vaisselle_60", "Lave-vaisselle intégrable 60", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "lave-vaisselle", "électroménager", "vaisselle"])
def lave_vaisselle_60(k):
    caisson(k, -0.3, 0.3)
    bandeau = 0.115
    zb = Z1 - JEU - bandeau
    k.box((0.597, 0.022, bandeau), (0, AVANT + 0.011, zb), "lib_steel", r=0.002, seg=1)
    k.box((0.2, 0.002, 0.034), (0.02, AVANT - 0.0005, zb + 0.055), "lib_screen", r=0.0006, seg=1)
    k.digits("1:25", (0.075, AVANT - 0.0019, zb + 0.063), 0.018, "lib_steel")
    for i in range(3):
        k.box((0.004, 0.0008, 0.004), (-0.055 + i * 0.03, AVANT - 0.0018, zb + 0.07), "lib_steel", r=0)
    k.cyl(0.0095, 0.0095, 0.004, (-0.235, AVANT, zb + 0.072), "lib_steel", seg=20, rot=(90, 0, 0))
    for i in range(3):
        k.cyl(0.006, 0.006, 0.003, (0.17 + i * 0.03, AVANT, zb + 0.072), "lib_steel", seg=16, rot=(90, 0, 0))
    k.box((0.26, 0.004, 0.018), (0, AVANT - 0.0005, zb + 0.014), "lib_plastic_dark", r=0.0015, seg=1)
    k.front(0.597, zb - Z0 - JEU, (0, AVANT, Z0 + JEU / 2), "tint_lacquer", frame=CADRE)
    plan(k, -0.3, 0.3)
    k.surface(PLAN)


# --------------------------------------------------------------------------- meubles hauts, étagère, hotte, crédence

def meuble_haut(k, w, n, h=0.70, p=0.35, sens=None):
    """Meuble mural : poignées en bas, réglette lumineuse sous la caisse."""
    av, dos = -p / 2 + 0.035, p / 2
    k.box((w, dos - av - 0.0245, h), (0, (dos + av + 0.0245) / 2, 0), "tint_lacquer", r=0.001, seg=1)
    k.box((w - 0.003, 0.0025, h - 0.003), (0, av + 0.0225, 0.0015), "lib_plastic_dark", r=0)
    portes(k, -w / 2, w / 2, n, 0, h, prise="bas", avant=av, sens=sens)
    k.box((w - 0.08, 0.024, 0.007), (0, av + 0.07, -0.0065), "lib_steel", r=0.001, seg=1)
    k.box((w - 0.084, 0.016, 0.003), (0, av + 0.07, -0.0085), "lib_bulb", r=0)


@piece("haut_60", "Meuble haut 1 porte 60", "kitchen", "kitchen_wall", mount="wall", mount_height=1.45, variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble haut", "placard", "porte"])
def haut_60(k):
    meuble_haut(k, 0.6, 1, sens=(1,))


@piece("haut_80", "Meuble haut 2 portes 80", "kitchen", "kitchen_wall", mount="wall", mount_height=1.45, variants=FACADES, styles=STYLES,
       tags=["cuisine", "meuble haut", "placard", "portes"])
def haut_80(k):
    meuble_haut(k, 0.8, 2)


@piece("etagere_cuisine", "Étagère de cuisine garnie 90", "kitchen", "kitchen_wall", mount="wall", mount_height=1.35, styles=["scandinave", "industriel"],
       tags=["cuisine", "étagère", "bols", "verres", "bocaux", "vaisselle"], budget=8000)
def etagere_cuisine(k):
    z, dos = 0.16, 0.12
    k.box((0.90, 0.215, 0.028), (0, 0.006, z), "lib_oak", r=0.003)
    for s in (-1, 1):
        x = s * 0.36
        k.box((0.028, 0.005, 0.2), (x, dos - 0.0025, z - 0.16), "lib_metal_black", r=0.001, seg=1)
        k.box((0.028, 0.19, 0.005), (x, dos - 0.1, z - 0.0055), "lib_metal_black", r=0.001, seg=1)
        k.tube([(x, dos - 0.005, z - 0.13), (x, dos - 0.16, z - 0.004)], 0.004, "lib_metal_black", seg=8)
    barre = (dos - 0.075, z - 0.062)
    k.tube([(-0.42, *barre), (0.42, *barre)], 0.005, "lib_metal_black", seg=10)
    for x, dy, couleur in ((-0.2, 4, None), (-0.05, -6, "#a9b29b"), (0.1, 3, None)):
        k.tube([(x, barre[0] - 0.007, barre[1] + 0.006), (x, barre[0], barre[1] + 0.0075), (x, barre[0] + 0.0075, barre[1]), (x, barre[0], barre[1] - 0.012),
                (x, barre[0] - 0.008, barre[1] - 0.022), (x, barre[0], barre[1] - 0.03), (x, barre[0] + 0.006, barre[1] - 0.024)], 0.0016, "lib_metal_black", seg=6)
        debut = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=couleur, seg=22)
        k.group(debut, (0, 0, -0.0665), (0, -90, 0))              # l'anse vers le haut, sous le crochet
        k.group(debut, (x + 0.04, barre[0], barre[1] - 0.024), (0, 0, dy))
    z += 0.028
    for i, couleur in enumerate((None, "#d9d2c4", None)):
        bol(k, 0.074, (-0.34, 0.0, z + i * 0.021), "lib_ceramic", color=couleur, seg=26)
    for x, h, plein, couleur in ((-0.185, 0.17, 0.72, "#d8b16a"), (-0.082, 0.135, 0.8, "#4a2f1e"), (0.018, 0.2, 0.55, "#eee4d0")):
        bocal(k, (x, 0.02, z), h, plein, couleur)
    for x, y in ((0.135, 0.045), (0.215, 0.05), (0.17, -0.03)):
        verre(k, (x, y, z))
    livres(k, 0.29, 0.02, z)


@piece("hotte_60", "Hotte inox cheminée 60", "kitchen", "kitchen_wall", mount="wall", mount_height=1.56, styles=STYLES,
       tags=["cuisine", "hotte", "inox", "aspiration", "électroménager"])
def hotte_60(k):
    dos = 0.24
    def tranche(w, d, z, coin=0.004):
        return at_z(rounded_rect(w, d, coin, 3), z, 0, dos - d / 2)
    k.loft([tranche(0.592, 0.472, 0.0), tranche(0.598, 0.48, 0.003), tranche(0.598, 0.48, 0.052), tranche(0.59, 0.472, 0.0545),
            tranche(0.29, 0.30, 0.255), tranche(0.272, 0.282, 0.262)], "lib_steel")
    k.box((0.262, 0.272, 0.64), (0, dos - 0.136, 0.25), "lib_steel", r=0.002, seg=1)
    k.box((0.256, 0.266, 0.004), (0, dos - 0.136, 0.262), "lib_plastic_dark", r=0)
    k.box((0.13, 0.002, 0.026), (0, -0.2415, 0.014), "lib_screen", r=0.0006, seg=1)
    for i in range(4):
        k.cyl(0.0055, 0.0055, 0.0012, (-0.045 + i * 0.03, -0.2425, 0.027), "lib_steel", seg=16, rot=(90, 0, 0))
    for s in (-1, 1):                                     # filtres et spots, vus d'en bas
        k.box((0.262, 0.33, 0.004), (s * 0.136, 0.03, -0.0025), "lib_steel", r=0.0015, seg=1)
        for i in range(12):
            k.box((0.25, 0.004, 0.002), (s * 0.136, -0.115 + i * 0.0265, -0.0045), "lib_plastic_dark", r=0)
        k.cyl(0.024, 0.024, 0.003, (s * 0.2, -0.185, -0.0028), "lib_bulb", seg=20)


def credence(k, w, h=0.55, ep=0.008):
    """Faïence 15 x 15 posée depuis le plan de travail, premier carreau entier en bas à gauche, listel inox en haut."""
    bm = bm_box(w, ep, h, 0.0006, 1)
    uv_box(bm, (w / 2, 0), 0)
    k.add(bm, "lib_tile_beige", keep_uv=True)
    k.box((w, 0.0105, 0.005), (0, -0.0008, h), "lib_steel", r=0.0012, seg=1)


def prise(k, x, z, y, n=2):
    """Prises de courant blanches."""
    centres = [(i - (n - 1) / 2) * 0.071 for i in range(n)]
    k.holes(rounded_rect(0.071 * n + 0.012, 0.083, 0.008, 3), [decale(oval(0.043, 0.043, 24), dx, 0) for dx in centres], 0.009, (x, y, z), "lib_plastic", r=0.0015, rot=(90, 0, 0))
    for dx in centres:
        xc = x + dx
        k.lathe([(0, 0), (0.0225, 0), (0.0225, 0.0085), (0.0195, 0.0085), (0.0190, 0.0015), (0, 0.0015)], (xc, y, z), "lib_plastic", 24, rot=(90, 0, 0), color="#dededa")
        for s in (-1, 1):
            k.cyl(0.0024, 0.0024, 0.0006, (xc + s * 0.0095, y - 0.0022, z), "lib_plastic_dark", seg=8, rot=(90, 0, 0), bevel=0)


@piece("credence_120", "Crédence faïence beige 120", "kitchen", "kitchen_wall", mount="wall", mount_height=0.915, styles=STYLES,
       tags=["cuisine", "crédence", "faïence", "carrelage", "mur"])
def credence_120(k):
    credence(k, 1.2)
    prise(k, 0.375, 0.225, -0.0045)


@piece("credence_60", "Crédence faïence beige 60", "kitchen", "kitchen_wall", mount="wall", mount_height=0.915, styles=STYLES,
       tags=["cuisine", "crédence", "faïence", "carrelage", "mur"])
def credence_60(k):
    credence(k, 0.6)


# --------------------------------------------------------------------------- réfrigérateur, colonne, îlot, tabouret

def trait(k, x, z, x2, z2, y, couleur, ep=0.0025):
    """Coup de crayon sur une feuille verticale, de (x, z) à (x2, z2)."""
    k.box((math.hypot(x2 - x, z2 - z), 0.0005, ep), ((x + x2) / 2, y, (z + z2) / 2 - ep / 2), "lib_accent", r=0,
          rot=(0, -math.degrees(math.atan2(z2 - z, x2 - x)), 0), color=couleur)


def aimants(k, y):
    """Dessin d'enfant (une maison) et liste de courses tenus par des aimants."""
    x, z = -0.075, 1.25
    k.box((0.2, 0.0006, 0.145), (x, y - 0.0009, z), "lib_paper", r=0)
    yt = y - 0.0016
    for a in ((-0.035, 0.03, -0.035, 0.07), (0.035, 0.03, 0.035, 0.07), (-0.035, 0.03, 0.035, 0.03), (-0.044, 0.068, 0, 0.105), (0, 0.105, 0.044, 0.068), (-0.035, 0.07, 0.035, 0.07)):
        trait(k, x + a[0], z + a[1], x + a[2], z + a[3], yt, "#b4553d")
    for a in ((0.005, 0.03, 0.005, 0.054), (0.018, 0.03, 0.018, 0.054), (0.005, 0.054, 0.018, 0.054)):
        trait(k, x + a[0], z + a[1], x + a[2], z + a[3], yt, "#3f5d86")
    for i in range(9):
        trait(k, x - 0.09 + i * 0.021, z + 0.026, x - 0.083 + i * 0.021, z + 0.018, yt, "#6d9650")
    k.cyl(0.011, 0.011, 0.0005, (x + 0.071, yt, z + 0.117), "lib_accent", seg=14, bevel=0, rot=(90, 0, 0), color="#e9b63c")
    for i in range(7):
        a = math.tau * i / 7
        trait(k, x + 0.071 + 0.014 * math.cos(a), z + 0.117 + 0.014 * math.sin(a), x + 0.071 + 0.021 * math.cos(a), z + 0.117 + 0.021 * math.sin(a), yt, "#e9b63c", 0.0018)
    xl, zl = 0.115, 1.29
    k.box((0.075, 0.0006, 0.135), (xl, y - 0.0009, zl), "lib_paper", r=0, rot=(0, 3, 0), color="#f3e9b8")
    for i, w in enumerate((0.036, 0.048, 0.03, 0.044, 0.04, 0.026)):
        trait(k, xl - 0.024, zl + 0.105 - i * 0.016, xl - 0.024 + w, zl + 0.105 - i * 0.016, yt, "#5b6470", 0.0016)
    for xa, za, c in ((x - 0.075, z + 0.137, "#c4573f"), (x + 0.078, z + 0.14, "#3f6f8c"), (xl + 0.006, zl + 0.127, "#5f7d4e")):
        k.cyl(0.0095, 0.0085, 0.0055, (xa, y - 0.0012, za), "lib_accent", seg=16, rot=(90, 0, 0), color=c)


@piece("frigo_60", "Réfrigérateur combiné 60", "kitchen", "appliance", styles=STYLES,
       variants=[("blanc", "Blanc", "#f4f5f4"), ("inox", "Gris inox", "#b4b8ba"), ("noir", "Noir mat", "#2b2d30")],
       tags=["cuisine", "frigo", "réfrigérateur", "congélateur", "électroménager"])
def frigo_60(k):
    l, av = 0.595, -0.262
    k.box((l, 0.497, 1.81), (0, 0.0515, 0.03), "tint_appliance", r=0.005)
    k.box((l - 0.016, 0.012, 1.78), (0, -0.2005, 0.05), "lib_plastic_dark", r=0)
    k.box((l - 0.03, 0.014, 0.03), (0, -0.2, 0.014), "lib_plastic_dark", r=0.002, seg=1)
    for sx in (-1, 1):
        for y in (-0.17, 0.25):
            k.cyl(0.02, 0.018, 0.032, (sx * 0.25, y, 0), "lib_plastic_dark", seg=16)
    for z, h in ((0.045, 0.66), (0.711, 1.129)):
        k.box((l, 0.056, h), (0, av + 0.028, z), "tint_appliance", r=0.009, seg=3)
    k.box((0.055, 0.05, 0.01), (-0.262, av + 0.05, 1.84), "lib_plastic_dark", r=0.002, seg=1)
    k.handle((0.248, av, 1.03), "lib_steel", 0.52, vertical=True, r=0.0075, stand=0.03)
    k.handle((0.248, av, 0.49), "lib_steel", 0.36, vertical=True, r=0.0075, stand=0.03)
    k.box((0.1, 0.0016, 0.03), (0, av - 0.0004, 1.7), "lib_screen", r=0.0005, seg=1)
    k.digits("4", (-0.022, av - 0.0014, 1.7065), 0.017, "lib_steel")
    for i in range(3):
        k.box((0.004, 0.0006, 0.004), (0.008 + i * 0.012, av - 0.0014, 1.713), "lib_steel", r=0)
    aimants(k, av)


@piece("colonne_60", "Colonne de rangement 60", "kitchen", "kitchen_tall", variants=FACADES, styles=STYLES,
       tags=["cuisine", "colonne", "placard", "garde-manger", "rangement"])
def colonne_60(k):
    h, coupe = 2.15, 1.32
    caisson(k, -0.3, 0.3, z1=h)
    portes(k, -0.3, 0.3, 1, Z0, coupe, sens=(1,))
    portes(k, -0.3, 0.3, 1, coupe, h, sens=(1,), prise="bas")


@piece("ilot_120", "Îlot de cuisine 120 x 90", "kitchen", "kitchen_base", variants=FACADES, styles=STYLES,
       tags=["cuisine", "îlot", "plan de travail", "tiroirs", "snack"])
def ilot_120(k):
    debut, m = len(k.parts), 0.57
    caisson(k, -m, 0)
    tiroirs(k, -m, 0, (0.152, 0.3, 0.3))
    ys, y0 = AVANT + 0.055, AVANT + 0.002
    k.box((m, DOS - ys, Z0 + 0.001), (m / 2, (DOS + ys) / 2, 0), "tint_lacquer", r=0)
    k.box((0.018, DOS - y0, Z1 - Z0), (m - 0.009, (DOS + y0) / 2, Z0), "tint_lacquer", r=0.001, seg=1)
    k.box((0.018, DOS - y0, Z1 - Z0), (0.0095, (DOS + y0) / 2, Z0), "tint_lacquer", r=0.001, seg=1)
    k.box((m - 0.02, 0.01, Z1 - Z0), (m / 2, DOS - 0.006, Z0), "tint_lacquer", r=0)
    for z in (Z0, Z0 + 0.375):
        k.box((m - 0.037, DOS - y0 - 0.014, 0.018), (m / 2, (DOS + y0) / 2 - 0.006, z), "lib_oak", r=0.0015, seg=1)
    # niche garnie : faitout en bas, vaisselle et livres au milieu
    x, y, z = 0.2, 0.0, Z0 + 0.018
    k.lathe([(0, 0), (0.112, 0), (0.12, 0.006), (0.122, 0.02), (0.122, 0.125), (0.125, 0.128), (0.125, 0.134), (0.116, 0.135), (0.06, 0.156), (0, 0.162)], (x, y, z), "lib_steel", 36)
    k.lathe([(0, 0), (0.006, 0), (0.006, 0.012), (0.018, 0.017), (0.016, 0.026), (0, 0.028)], (x, y, z + 0.16), "lib_metal_black", 16)
    for s in (-1, 1):
        k.tube([(x + s * 0.12, y - 0.035, z + 0.1), (x + s * 0.15, y - 0.03, z + 0.104), (x + s * 0.157, y, z + 0.105), (x + s * 0.15, y + 0.03, z + 0.104), (x + s * 0.12, y + 0.035, z + 0.1)],
               0.0055, "lib_metal_black", seg=8, smooth=0.02)
    for i in range(2):
        bol(k, 0.078, (0.46, -0.06, z + i * 0.023), "lib_ceramic", color=("#c9b79a", None)[i], seg=20)
    z = Z0 + 0.375 + 0.018
    for i in range(5):
        assiette(k, 0.128, (0.17, 0.0, z + i * 0.0085), "lib_ceramic", seg=22, color=(None, None, "#d6cbb7")[i % 3])
    for i in range(3):
        bol(k, 0.066, (0.4, -0.02, z + i * 0.02), "lib_ceramic", seg=18, color="#e3dccd" if i % 2 else None)
    for i in (0, 1):                                      # dos habillé côté tabourets
        k.front(m - JEU, Z1 - Z0 - JEU, (-m / 2 + i * m, DOS + 0.0195, Z0 + JEU / 2), "tint_lacquer", frame=0.07, rot=(0, 0, 180))
    k.group(debut, (0, -0.15, 0))
    for x in (-0.36, 0.36):
        k.box((0.03, 0.225, 0.006), (x, 0.283, Z1 - 0.0062), "lib_metal_black", r=0.001, seg=1)
        k.box((0.03, 0.006, 0.16), (x, 0.1725, Z1 - 0.165), "lib_metal_black", r=0.001, seg=1)
    k.box((1.2, 0.9, EP), (0, 0, Z1), "lib_oak", r=0.004)
    k.surface(PLAN)


@piece("tabouret_haut", "Tabouret haut bois et métal", "seating", "stool", styles=["scandinave", "industriel"],
       variants=[("noir", "Noir", "#26272a"), ("blanc", "Blanc", "#eeece6"), ("sauge", "Vert sauge", "#98a48a")],
       tags=["cuisine", "tabouret", "bar", "îlot", "assise"])
def tabouret_haut(k):
    h = 0.65
    dessus = []
    n = 40
    for r, dz in ((0, -0.011), (0.35, -0.0105), (0.7, -0.006), (0.92, 0.0), (0.985, -0.002), (1.0, -0.008)):
        dessus.append([(x * r, y * r, h - 0.0 + dz + (0.010 * (abs(x * r) / 0.18) ** 2 if r else 0)) for x, y in oval(0.36, 0.33, n, 2.8)] if r else [(0, 0, h + dz)])
    dessous = [at_z(oval(0.36, 0.33, n, 2.8), h - 0.030, k=q) for q in (0.99, 0.95)] + [[(0, 0, h - 0.031)]]
    k.loft(dessus + dessous, "lib_oak", caps=(False, False), grain=0)
    k.plate(0.24, 0.24, 0.005, (0, 0, h - 0.0365), "tint_lacquer", corner=0.02, r=0.0015)
    pieds = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        haut, bas = (sx * 0.1, sy * 0.1, h - 0.034), (sx * 0.172, sy * 0.172, 0.006)
        k.tube([bas, haut], 0.0095, "tint_lacquer", seg=12)
        k.cyl(0.0125, 0.0115, 0.014, (bas[0], bas[1], 0), "lib_rubber", seg=14)
        t = 0.36
        pieds.append(tuple(bas[i] + (haut[i] - bas[i]) * t for i in range(3)))
    for a, b in zip(pieds, pieds[1:] + pieds[:1]):
        k.tube([a, b], 0.0075, "tint_lacquer", seg=10)


# --------------------------------------------------------------------------- vaisselle (réutilisée par plusieurs objets)

def assiette(k, r, at, mat, color=None, seg=36, rot=(0, 0, 0)):
    return k.lathe([(0, 0.0005), (r * 0.52, 0.0005), (r * 0.56, 0), (r * 0.62, 0.003), (r * 0.985, 0.0175), (r, 0.0195), (r * 0.985, 0.0208), (r * 0.7, 0.0085), (r * 0.6, 0.0055), (0, 0.005)],
                   at, mat, seg, rot=rot, color=color)


def tasse(k, at, mat, color=None, r=0.040, h=0.088, seg=26):
    """Mug, anse vers +X."""
    x, y, z = at
    k.lathe([(0, 0.001), (r * 0.72, 0.001), (r * 0.8, 0), (r * 0.94, 0.006), (r, 0.02), (r, h - 0.001), (r - 0.0015, h), (r - 0.0035, h - 0.002), (r - 0.004, 0.02), (r * 0.7, 0.008), (0, 0.007)],
            at, mat, seg, color=color)
    k.tube([(x + r - 0.003, y, z + h * 0.8), (x + r + 0.014, y, z + h * 0.82), (x + r + 0.0265, y, z + h * 0.66), (x + r + 0.0265, y, z + h * 0.42), (x + r + 0.013, y, z + h * 0.24), (x + r - 0.003, y, z + h * 0.22)],
           0.0042, mat, seg=8, smooth=0.012, color=color)


def bol(k, r, at, mat, color=None, seg=30):
    h = r * 0.92
    k.lathe([(0, 0.002), (r * 0.42, 0.002), (r * 0.46, 0), (r * 0.5, 0.005), (r * 0.8, h * 0.34), (r * 0.96, h * 0.7), (r, h), (r - 0.003, h + 0.0005), (r * 0.91, h * 0.7), (r * 0.73, h * 0.38), (r * 0.4, 0.011), (0, 0.009)],
            at, mat, seg, color=color)


def verre(k, at, r=0.034, h=0.115, seg=20):
    k.lathe([(0, 0), (r * 0.8, 0), (r * 0.84, 0.003), (r, h), (r - 0.002, h), (r * 0.78, 0.012), (0, 0.011)], at, "lib_glass", seg)


def bocal(k, at, h, plein, couleur, r=0.043, seg=22):
    """Bocal en verre à couvercle de bois ; plein = part remplie, couleur du contenu."""
    x, y, z = at
    k.lathe([(0, 0), (r - 0.004, 0), (r, 0.005), (r, h - 0.02), (r - 0.007, h - 0.008), (r - 0.007, h)], at, "lib_glass", seg)
    contenu = k.lathe([(0, 0), (r - 0.006, 0), (r - 0.003, 0.004), (r - 0.003, (h - 0.03) * plein), (r * 0.5, (h - 0.03) * plein + 0.004), (0, (h - 0.03) * plein + 0.002)], (x, y, z + 0.004), "lib_accent", seg, color=couleur)
    k.rumple(contenu, 0.0016, 0.012)
    k.cyl(r - 0.003, r - 0.003, 0.018, (x, y, z + h), "lib_oak", seg=seg, bevel=0.003)


def livres(k, x, y, z, couleurs=("#8d9a86", "#e9dfca", "#b56a4c", "#59697a")):
    """Livres de cuisine debout, le dernier penché."""
    for i, c in enumerate(couleurs):
        ep, h, p = 0.017 + 0.006 * (i % 3), 0.215 - 0.018 * ((i * 2) % 3), 0.15
        penche = i == len(couleurs) - 1
        debut = len(k.parts)
        k.box((ep, p, h), (0, 0, 0), "lib_paper", r=0.0015, seg=1, color=c)
        k.box((ep - 0.004, p - 0.002, h - 0.006), (0, 0.004, 0.0035), "lib_paper", r=0, color="#f4efe2")
        k.group(debut, (x + (0.006 if penche else 0), y, z + (0.0015 if penche else 0)), (0, 9 if penche else 0, 0))
        x += ep + 0.0015


# --------------------------------------------------------------------------- objets de plan de travail

APPAREILS = [("creme", "Crème", "#ece4d2"), ("noir", "Noir mat", "#2b2c2e"), ("sauge", "Vert sauge", "#9dab92")]
TERRE = [("blanc", "Blanc", "#f3f1ea"), ("sauge", "Vert sauge", "#a5b09a"), ("terracotta", "Terracotta", "#bd7b5c"), ("bleu", "Bleu gris", "#8496a6")]


def melange(a, b, t):
    """Couleur linéaire entre deux teintes (#hex), t de 0 à 1."""
    t, p, q = max(0.0, min(1.0, t)), linear(a), linear(b)
    return tuple(p[i] + (q[i] - p[i]) * t for i in range(3))


def feuille(k, base, cap, monte, long, large, mat="lib_leaf", creux=0.16, tombe=0.9, color=None, n=6):
    """Feuille ovale et bombée. cap = direction (degrés), monte = angle de départ, tombe = courbure vers le sol (radians)."""
    a, angle = math.radians(cap), math.radians(monte)
    u, s, p = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)), Vector(base)
    rows = []
    for i in range(n + 1):
        w = large / 2 * max(0.03, math.sin(math.pi * (i / n) ** 0.72)) ** 0.75
        d, haut = u * math.cos(angle) + Vector((0, 0, math.sin(angle))), Vector((0, 0, math.cos(angle))) - u * math.sin(angle)
        rows.append([p + s * w - haut * w * creux, p + haut * w * creux * 0.4, p - s * w - haut * w * creux])
        p, angle = p + d * long / n, angle - tombe / n
    return k.sheet(rows, mat, color=color, soft=True)


def galet(k, rx, ry, h, at, mat, color=None, n=14, m=8):
    """Tête de cuillère : ovale aplati, plus large vers le haut."""
    tours = [math.pi * i / m for i in range(1, m)]
    tranches = [at_z(oval(2 * rx, 2 * ry, n), h * (1 - math.cos(a)) / 2, k=math.sin(a) * (0.9 - 0.16 * math.cos(a))) for a in tours]
    return k.loft([[(0, 0, 0)], *tranches, [(0, 0, h)]], mat, at, soft=True, grain=2, color=color)


@piece("bouilloire", "Bouilloire à bec fin", "kitchen", "worktop_decor", mount="surface", variants=APPAREILS, styles=STYLES,
       tags=["cuisine", "bouilloire", "thé", "électroménager"])
def bouilloire(k):
    k.cyl(0.083, 0.079, 0.018, (0, 0, 0), "lib_plastic_dark", seg=32, bevel=0.003)
    k.cyl(0.075, 0.075, 0.007, (0, 0, 0.0172), "lib_steel", seg=32)
    k.lathe([(0, 0), (0.074, 0), (0.078, 0.004), (0.0785, 0.02), (0.074, 0.085), (0.064, 0.128), (0.054, 0.146), (0.046, 0.152), (0, 0.152)], (0, 0, 0.0235), "tint_lacquer", 36)
    k.lathe([(0, 0), (0.0445, 0), (0.0445, 0.005), (0.036, 0.011), (0.014, 0.015), (0, 0.0155)], (0, 0, 0.1752), "tint_lacquer", 28)
    k.lathe([(0, 0), (0.006, 0), (0.006, 0.006), (0.013, 0.011), (0.012, 0.018), (0, 0.020)], (0, 0, 0.1895), "lib_plastic_dark", 16)
    k.taper([(-0.062, 0, 0.055), (-0.1, 0, 0.07), (-0.118, 0, 0.11), (-0.124, 0, 0.155), (-0.142, 0, 0.187), (-0.168, 0, 0.192)], 0.0145, 0.0062, "tint_lacquer", seg=12)
    k.tube([(0.045, 0, 0.172), (0.075, 0, 0.198), (0.11, 0, 0.192), (0.128, 0, 0.158), (0.13, 0, 0.11), (0.12, 0, 0.068)], 0.0085, "lib_plastic_dark", smooth=0.012, seg=10)


@piece("cafetiere", "Cafetière filtre", "kitchen", "worktop_decor", mount="surface", variants=[APPAREILS[1], APPAREILS[0], APPAREILS[2]], styles=STYLES,
       tags=["cuisine", "café", "cafetière", "machine à café", "électroménager"])
def cafetiere(k):
    y, z = -0.032, 0.036
    k.plate(0.19, 0.24, 0.032, (0, 0, 0), "tint_lacquer", corner=0.028, r=0.005)
    k.cyl(0.058, 0.058, 0.004, (0, y, 0.0315), "lib_steel", seg=32)
    k.plate(0.19, 0.088, 0.24, (0, 0.076, 0.03), "tint_lacquer", corner=0.022, r=0.003)
    k.plate(0.19, 0.24, 0.068, (0, 0, 0.262), "tint_lacquer", corner=0.028, r=0.008)
    k.plate(0.168, 0.218, 0.004, (0, 0, 0.3292), "lib_plastic_dark", corner=0.02, r=0.0015)
    k.plate(0.1915, 0.2415, 0.006, (0, 0, 0.268), "lib_steel", corner=0.0285, r=0.001)
    k.cyl(0.042, 0.062, 0.052, (0, y, 0.211), "lib_plastic_dark", seg=30)
    # sous le niveau du café, la paroi est peinte café (brillante) : deux verres superposés paraîtraient laiteux
    k.lathe([(0.0632, 0.052), (0.0614, 0.067), (0.048, 0.1), (0.045, 0.118), (0.049, 0.13), (0.0465, 0.13), (0.0425, 0.118), (0.0455, 0.1), (0.0585, 0.067), (0.0605, 0.052), (0.0632, 0.052)],
            (0, y, z), "lib_glass", 28)
    k.lathe([(0, 0), (0.048, 0), (0.056, 0.006), (0.064, 0.035), (0.0632, 0.0525), (0.0595, 0.054), (0, 0.054)], (0, y, z), "lib_ceramic", 28, color="#2f180c")
    k.lathe([(0.0465, 0), (0.0505, 0.001), (0.0488, 0.016), (0.0458, 0.018), (0.0465, 0)], (0, y, z + 0.1), "lib_plastic_dark", 28)
    k.lathe([(0, 0), (0.046, 0), (0.0465, 0.005), (0.04, 0.012), (0, 0.014)], (0, y, z + 0.129), "lib_plastic_dark", 28)
    d = (-0.42, -0.907)
    k.tube([(d[0] * r, y + d[1] * r, z + h) for r, h in ((0.047, 0.108), (0.078, 0.118), (0.1, 0.103), (0.103, 0.065), (0.09, 0.036), (0.062, 0.03))], 0.0075, "lib_plastic_dark", smooth=0.012, seg=10)
    k.cyl(0.0095, 0.0095, 0.0035, (0.058, -0.1195, 0.016), "lib_steel", seg=20, rot=(90, 0, 0))
    k.box((0.012, 0.001, 0.0025), (-0.058, -0.1201, 0.015), "lib_accent", r=0, color="#d8542e")


@piece("grille_pain", "Grille-pain 2 fentes", "kitchen", "worktop_decor", mount="surface", variants=APPAREILS, styles=STYLES,
       tags=["cuisine", "grille-pain", "toasts", "petit déjeuner", "électroménager"])
def grille_pain(k):
    def tranche(w, d, z, c):
        return at_z(rounded_rect(w, d, c, 6), z)
    k.plate(0.262, 0.142, 0.014, (0, 0, 0), "lib_plastic_dark", corner=0.034, r=0.002)
    k.loft([tranche(0.272, 0.152, 0.0135, 0.036), tranche(0.283, 0.163, 0.021, 0.04), tranche(0.286, 0.166, 0.06, 0.041), tranche(0.284, 0.164, 0.142, 0.04),
            tranche(0.277, 0.157, 0.164, 0.038), tranche(0.262, 0.142, 0.178, 0.035), tranche(0.236, 0.116, 0.1835, 0.03)], "tint_lacquer", soft=True)
    k.box((0.176, 0.094, 0.001), (0, 0, 0.1833), "lib_plastic_dark", r=0)
    k.holes(rounded_rect(0.222, 0.108, 0.02, 4), [decale(rounded_rect(0.166, 0.03, 0.004, 2), 0, y) for y in (-0.026, 0.026)], 0.0028, (0, 0, 0.183), "lib_steel", r=0.0008)
    mie = [(p.x, p.y) for p in smooth_path([(-0.05, 0, 0), (0, 0, 0), (0.05, 0, 0), (0.052, 0.055, 0), (0.059, 0.078, 0), (0.05, 0.1, 0), (0, 0.106, 0), (-0.05, 0.1, 0), (-0.059, 0.078, 0), (-0.052, 0.055, 0)], 0.011, True)]
    for y, z, dx in ((-0.026, 0.114, 0.006), (0.026, 0.119, -0.004)):
        k.prism(mie, 0.013, (dx, y + 0.0065, z), "lib_accent", r=0.0025, rot=(90, 0, 0), color="#a9672f")
        k.prism([(a * 0.9, 0.005 + b * 0.9) for a, b in mie], 0.0142, (dx, y + 0.0071, z), "lib_accent", r=0.0006, rot=(90, 0, 0), color="#dda965")
    k.box((0.002, 0.009, 0.082), (-0.1424, 0, 0.066), "lib_plastic_dark", r=0)
    k.box((0.02, 0.034, 0.011), (-0.15, 0, 0.128), "lib_plastic_dark", r=0.003)
    k.lathe([(0, 0), (0.0155, 0), (0.015, 0.012), (0.0135, 0.014), (0, 0.014)], (-0.1428, 0, 0.042), "lib_steel", 22, rot=(0, -90, 0))


def miche(k, at, cap=0.0):
    """Pain de campagne entamé : tranche nette à gauche, trois grignes."""
    lon, larg, haut, n, m = 0.125, 0.06, 0.088, 42, 24
    phi = math.radians(38)

    def grigne(x, y):
        return min(abs((x - c) * math.cos(phi) + y * math.sin(phi)) for c in (-0.02, 0.028, 0.076))

    def section(t, q=1.0):
        w, h = larg * (1 - abs(t) ** 2.6) ** 0.5 * q, haut * (1 - abs(t) ** 2.4) ** 0.45 * q
        z0 = h * 0.3
        out = []
        for j in range(m):
            c, s = math.cos(math.tau * j / m), math.sin(math.tau * j / m)
            out.append((w * math.copysign(abs(c) ** 0.85, c), z0 + (h - z0) * s if s > 0 else z0 * (1 - abs(s) ** 0.6)))
        return out

    rings = []
    for i in range(n + 1):
        t = -0.5 + 1.497 * i / n
        ring = []
        for y, z in section(t):
            x, d = t * lon, grigne(t * lon, y)
            k_haut = max(0.0, min(1.0, (z / haut - 0.55) * 4))
            ring.append((x, y, z + k_haut * (0.0035 * math.exp(-((d - 0.0085) / 0.004) ** 2) - 0.0075 * math.exp(-(d / 0.005) ** 2))))
        rings.append(ring)
    debut = len(k.parts)
    pain = k.loft(rings, "lib_accent", soft=True)

    def croute(x, y, z):
        d = grigne(x, y)
        base = melange("#c98f50", "#8a4a20", (z / haut - 0.25) * 1.3)
        clair = math.exp(-(d / 0.0055) ** 2) if z > haut * 0.55 else 0
        farine = 0.35 * max(0.0, math.sin(x * 190 + 1.7 * math.sin(y * 160)) * math.sin(y * 210 + x * 70))
        clair_lin, blanc = linear("#ecd2a0"), linear("#efe3cd")
        return tuple(b * (1 - clair) * (1 - farine) + clair_lin[i] * clair + blanc[i] * farine * (1 - clair) for i, b in enumerate(base))
    k.paint(pain, croute)
    k.rumple(pain, 0.002, 0.03)
    coupe = [(y, z + 0.003) for y, z in section(-0.5, 0.93)]
    k.prism(coupe, 0.002, (-0.5 * lon + 0.0007, 0, 0), "lib_accent", r=0.0004, rot=(90, 0, -90), color="#efdcb4")
    k.group(debut, at, (0, 0, cap))
    return [(y, z) for y, z in section(-0.5)], coupe


@piece("planche_pain", "Planche à pain et miche", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "pain", "planche", "couteau", "petit déjeuner"], budget=7000)
def planche_pain(k):
    k.holes(rounded_rect(0.43, 0.26, 0.035, 6), [decale(oval(0.03, 0.03, 20), 0.185, 0.0)], 0.02, (0, 0, 0), "lib_walnut", r=0.003)
    croute, mie = miche(k, (0.035, 0.035, 0.0195), 14)
    for x, y, z, rot in ((-0.125, 0.015, 0.0202, (0, 0, 24)), (-0.148, -0.012, 0.031, (0, -7, 58))):
        k.prism([(a, b - 0.04) for a, b in croute], 0.0115, (x, y, z), "lib_accent", r=0.002, rot=rot, color="#a8672f")
        k.prism([(a, b - 0.04) for a, b in mie], 0.0125, (x, y, z - 0.0002), "lib_accent", r=0.0005, rot=rot, color="#efdcb4")
    debut = len(k.parts)
    k.prism([(-0.1, -0.012), (0.075, -0.014), (0.098, -0.006), (0.105, 0.005), (0.09, 0.0125), (-0.1, 0.0125)], 0.0016, (0, 0, 0.006), "lib_steel", r=0.0005)
    k.plate(0.115, 0.023, 0.014, (-0.15, 0, 0), "lib_plastic_dark", corner=0.009, r=0.0035)
    for x in (-0.185, -0.152, -0.118):
        k.cyl(0.0032, 0.0032, 0.0008, (x, 0, 0.0136), "lib_steel", seg=10, bevel=0)
    k.group(debut, (0.07, -0.088, 0.0202), (0, 0, 6))
    for i in range(9):
        k.sphere(k.rng.uniform(0.0012, 0.0024), (k.rng.uniform(-0.12, -0.02), k.rng.uniform(-0.07, -0.02), 0.0195), "lib_accent", sub=1, color="#e4c48c")


def pomme(k, at, rouge, rot=(0, 0, 0)):
    o = k.lathe([(0, 0.006), (0.012, 0.0015), (0.021, 0), (0.0325, 0.011), (0.0385, 0.031), (0.0375, 0.047), (0.030, 0.061), (0.0185, 0.0665), (0.007, 0.0625), (0, 0.057)], at, "lib_plastic", 20, rot=rot)
    fond = "#c9c25a"
    k.paint(o, lambda x, y, z: melange(fond, rouge, 0.62 + 0.38 * math.sin(math.atan2(y, x) + 0.6) - max(0, (z - 0.055) * 45) - max(0, (0.008 - z) * 60)))
    debut = len(k.parts)
    k.taper([(0, 0, 0.056), (0.001, 0, 0.067), (0.005, 0, 0.077)], 0.0011, 0.0017, "lib_bark", seg=6)
    k.group(debut, at, rot)


def banane(k, at, cap, bascule=0, courbe=0.098):
    arc = [math.radians(200 + 128 * i / 12) for i in range(13)]
    rayons = [0.0042, 0.0052, 0.0095, 0.0145, 0.0165, 0.0172, 0.0174, 0.0172, 0.0166, 0.0152, 0.0115, 0.0065, 0.0042]
    debut = len(k.parts)
    o = k.tube([(courbe * math.cos(a), 0, courbe * math.sin(a) + courbe) for a in arc], rayons, "lib_plastic", seg=7)

    def teinte(x, y, z):
        t = (math.degrees(math.atan2(z - courbe, x)) % 360 - 200) / 128
        if t > 0.955:
            return melange("#3a2a1c", "#3a2a1c", 0)
        return melange("#e7c24b", "#a9a645", max(0, 0.17 - t) * 6) if t < 0.5 else melange("#e7c24b", "#d9ab3c", (t - 0.5) * 1.6)
    k.paint(o, teinte)
    k.group(debut, at, (bascule, 0, cap))


@piece("corbeille_fruits", "Coupe de fruits", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "fruits", "pommes", "oranges", "bananes", "coupe"])
def corbeille_fruits(k):
    k.lathe([(0, 0), (0.062, 0), (0.067, 0.004), (0.108, 0.026), (0.138, 0.052), (0.151, 0.075), (0.1475, 0.0775), (0.133, 0.057), (0.103, 0.032), (0.062, 0.012), (0, 0.009)], (0, 0, 0), "lib_walnut", 44)
    # cinq fruits en couronne (rayon 7 cm : ils touchent la paroi sans la traverser), une pomme et les bananes par-dessus
    for x, y, z in ((0.068, -0.016, 0.022), (-0.046, 0.053, 0.022)):
        k.sphere(0.0385, (x, y, z), "lib_plastic", scale=(1, 1, 0.94), sub=3, color="#e58a2c")
        k.cyl(0.0035, 0.003, 0.002, (x + 0.002, y, z + 0.0716), "lib_bark", seg=7, bevel=0)
    pomme(k, (0.006, -0.071, 0.028), "#a02a24", (6, 4, 20))
    pomme(k, (-0.066, -0.03, 0.028), "#ac3528", (4, -8, 130))
    pomme(k, (0.037, 0.061, 0.028), "#8fa548", (-6, 6, 60))
    pomme(k, (-0.004, -0.02, 0.077), "#a02a24", (-7, 9, 200))
    for i, (dy, b) in enumerate(((0.014, 14), (0.044, 4), (0.073, -8))):
        banane(k, (0.014, dy, 0.079 + 0.004 * i), 6 + 5 * i, b)
    k.tube([(-0.081, 0.013, 0.139), (-0.089, 0.036, 0.145), (-0.087, 0.063, 0.146)], 0.0048, "lib_bark", seg=7, color="#c9b27a")


@piece("pot_ustensiles", "Pot à ustensiles", "kitchen", "worktop_decor", mount="surface", variants=TERRE, styles=STYLES,
       tags=["cuisine", "ustensiles", "cuillère", "fouet", "spatule", "pot"])
def pot_ustensiles(k):
    k.lathe([(0, 0), (0.053, 0), (0.057, 0.004), (0.0595, 0.03), (0.0595, 0.142), (0.061, 0.146), (0.059, 0.15), (0.0545, 0.147), (0.054, 0.012), (0, 0.009)], (0, 0, 0), "tint_ceramic", 36)

    def manche(h, r=0.0052, mat="lib_pine"):
        k.tube([(0, 0, 0), (0, 0, h * 0.5), (0, 0, h)], [r * 0.85, r, r * 0.9], mat, seg=9)

    def pose(debut, x, y, rx, ry, rz):
        k.group(debut, (0, 0, 0), (0, 0, rz))
        k.group(debut, (x, y, 0.012), (rx, ry, 0))
    d = len(k.parts)
    manche(0.25)
    galet(k, 0.024, 0.0085, 0.075, (0, 0, 0.235), "lib_pine")
    pose(d, -0.012, 0.008, -2, -14, 25)
    d = len(k.parts)
    manche(0.23)
    fentes = [decale(rounded_rect(0.006, 0.05, 0.0029, 3), x, 0.048) for x in (-0.013, 0, 0.013)]
    k.holes(decale(rounded_rect(0.056, 0.092, 0.013, 4), 0, 0.044), fentes, 0.0055, (0, 0.0028, 0.222), "lib_pine", r=0.0016, rot=(90, 0, 0))
    pose(d, 0.006, 0.012, -7, 10, -18)
    d = len(k.parts)
    k.cyl(0.0085, 0.0075, 0.15, (0, 0, 0), "lib_steel", seg=14, bevel=0.003)
    for i in range(5):
        a = math.pi * i / 5
        boucle = [(-0.004, 0.148), (-0.017, 0.172), (-0.0295, 0.212), (-0.027, 0.24), (-0.0145, 0.257), (0, 0.262)]
        boucle += [(-x, z) for x, z in boucle[-2::-1]]
        k.tube([(x * math.cos(a), x * math.sin(a), z) for x, z in boucle], 0.0009, "lib_steel", seg=5)
    pose(d, -0.012, -0.012, 9, -5, 0)
    d = len(k.parts)
    k.box((0.013, 0.0022, 0.25), (0, 0, 0), "lib_steel", r=0.0006, seg=1)
    k.lathe([(0, 0.0012), (0.02, 0.005), (0.032, 0.016), (0.036, 0.03), (0.0375, 0.03), (0.0335, 0.0155), (0.021, 0.0035), (0, 0)], (0, -0.034, 0.243), "lib_steel", 22)
    pose(d, 0.01, -0.01, 8, 9, 35)
    d = len(k.parts)
    manche(0.21)
    k.prism([(-0.02, 0), (0.02, 0), (0.0245, 0.012), (0.0245, 0.066), (0.016, 0.079), (-0.0225, 0.083), (-0.0245, 0.07), (-0.0245, 0.012)], 0.009, (0, 0.0045, 0.196), "lib_accent", r=0.003, rot=(90, 0, 0), color="#b9694c")
    pose(d, 0.004, 0.002, 0, 16, 60)


@piece("egouttoir_vaisselle", "Égouttoir à vaisselle garni", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "égouttoir", "vaisselle", "assiettes", "tasses", "évier"], budget=7000)
def egouttoir_vaisselle(k):
    fil = "lib_metal_black"
    k.plate(0.43, 0.31, 0.004, (0, 0, 0.004), "lib_plastic", corner=0.02, r=0.0015, n=4)
    k.loft([at_z(rounded_rect(0.43 - 2 * i, 0.31 - 2 * i, 0.02, 4), z) for i, z in ((0.0, 0.006), (-0.004, 0.019), (-0.001, 0.0195), (0.004, 0.0075))], "lib_plastic", caps=(False, False))
    for z, w, d in ((0.034, 0.385, 0.265), (0.115, 0.4, 0.28)):
        k.tube([(x, y, z) for x, y in rounded_rect(w, d, 0.03, 4)], 0.0028, fil, seg=6, closed=True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.tube([(sx * 0.165, sy * 0.14, 0.115), (sx * 0.165, sy * 0.1325, 0.034), (sx * 0.165, sy * 0.128, 0.009)], 0.0028, fil, seg=6)
    for i in range(12):
        x = -0.172 + i * 0.0313
        k.tube([(x, -0.1385, 0.115), (x, -0.131, 0.034), (x, 0.131, 0.034), (x, 0.1385, 0.115)], 0.0018, fil, seg=5)
    for i in range(7):
        for y in (-0.045, 0.06):
            k.tube([(-0.166 + i * 0.0313, y, 0.034), (-0.166 + i * 0.0313, y, 0.1)], 0.0018, fil, seg=5)
    for i, c in enumerate((None, "#dfd6c4", None, None)):
        assiette(k, 0.122 if i % 3 else 0.105, (-0.158 + i * 0.0313, 0.008, 0.156 if i % 3 else 0.139), "lib_ceramic", color=c, seg=28, rot=(0, 82, 0))
    for x, y, c, cap in ((0.06, -0.07, "#a9b29b", 200), (0.062, 0.055, None, 150)):
        d = len(k.parts)
        tasse(k, (0, 0, 0), "lib_ceramic", color=c, seg=22)
        k.group(d, (x, y, 0.1235), (180, 0, cap))
    d = len(k.parts)
    verre(k, (0, 0, 0))
    k.group(d, (0.144, -0.085, 0.151), (180, 0, 0))
    k.lathe([(0, 0), (0.033, 0), (0.035, 0.004), (0.035, 0.1), (0.033, 0.1), (0.033, 0.006), (0, 0.004)], (0.146, 0.062, 0.037), "lib_steel", 22)
    for x, y, rx, ry, tete in ((0.138, 0.055, 6, -7, 1), (0.153, 0.052, 9, 6, 1), (0.142, 0.072, -7, -4, 0), (0.158, 0.07, -5, 9, 0)):
        d = len(k.parts)
        k.box((0.008, 0.0018, 0.165), (0, 0, 0), "lib_steel", r=0.0006, seg=1)
        k.sphere(0.02, (0, 0, 0.155), "lib_steel", scale=(0.95, 0.16, 1.45) if tete else (0.42, 0.13, 0.9), sub=2)
        k.group(d, (x, y, 0.044), (rx, ry, 25))


@piece("pile_assiettes", "Pile d'assiettes et bols", "kitchen", "worktop_decor", mount="surface", variants=TERRE, styles=STYLES,
       tags=["cuisine", "vaisselle", "assiettes", "bols"])
def pile_assiettes(k):
    z = 0.0
    for r, n in ((0.135, 6), (0.103, 4)):
        for i in range(n):
            at, mat = (k.rng.uniform(-0.0015, 0.0015), k.rng.uniform(-0.0015, 0.0015), z), "tint_ceramic" if r > 0.12 else "lib_stoneware"
            if i in (0, n - 1):
                assiette(k, r, at, mat)
            else:                                           # au milieu de la pile, seule l'aile se voit
                k.lathe([(r * 0.6, 0.002), (r * 0.985, 0.0165), (r, 0.0187), (r * 0.985, 0.0208), (r * 0.6, 0.0055), (r * 0.6, 0.002)], at, mat, 36)
            z += 0.0068
        z += 0.001
    for i in range(2):
        bol(k, 0.07, (0.004, 0.0, z + i * 0.0205), "tint_ceramic", seg=30)


@piece("micro_ondes", "Micro-ondes", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       variants=[("noir", "Noir", "#2c2e31"), ("blanc", "Blanc", "#f1f2f0"), ("inox", "Gris inox", "#b4b8ba")], tags=["cuisine", "micro-ondes", "électroménager", "four"])
def micro_ondes(k):
    l, h, p, z = 0.46, 0.262, 0.34, 0.012
    k.box((l, p, h), (0, 0.012, z), "tint_appliance", r=0.005)
    av = 0.012 - p / 2
    k.front(0.332, h - 0.012, (-0.058, av - 0.016, z + 0.006), "lib_screen", t=0.015, r=0.003)
    k.box((0.258, 0.001, 0.165), (-0.07, av - 0.0164, z + 0.048), "lib_plastic_dark", r=0)
    for i in range(1, 14):                                  # trame de la grille derrière la vitre
        k.box((0.25, 0.0004, 0.0012), (-0.07, av - 0.0172, z + 0.048 + i * 0.0118), "lib_screen", r=0)
    k.front(0.112, h - 0.012, (0.168, av - 0.016, z + 0.006), "tint_appliance", t=0.015, r=0.003)
    k.handle((0.09, av - 0.016, z + h / 2), "lib_steel", 0.19, vertical=True, r=0.0065, stand=0.026)
    k.box((0.084, 0.0016, 0.034), (0.17, av - 0.0164, z + 0.205), "lib_screen", r=0.0005, seg=1)
    k.digits("12:30", (0.17, av - 0.0175, z + 0.2135), 0.0165, "lib_steel")
    for i in range(6):
        k.box((0.024, 0.0022, 0.0125), (0.141 + (i % 3) * 0.029, av - 0.0166, z + 0.172 - (i // 3) * 0.019), "lib_plastic_dark", r=0.0008, seg=1)
    for zb, r in ((0.09, 0.0225), (0.035, 0.0145)):
        k.lathe([(0, 0), (r, 0), (r * 0.96, 0.013), (r * 0.85, 0.016), (0, 0.016)], (0.17, av - 0.016, z + zb), "lib_steel", 26, rot=(90, 0, 0))
    k.box((0.0016, 0.0012, 0.013), (0.17, av - 0.0324, z + 0.096), "lib_plastic_dark", r=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.cyl(0.013, 0.014, 0.0125, (sx * 0.19, 0.012 + sy * 0.13, 0), "lib_plastic_dark", seg=12)
    for i in range(9):
        k.box((0.0014, 0.05, 0.004), (-l / 2 - 0.0002, 0.1, z + 0.075 + i * 0.013), "lib_plastic_dark", r=0)
    k.surface(z + h)


@piece("plante_aromatique", "Basilic en pot", "kitchen", "worktop_decor", mount="surface", styles=STYLES,
       tags=["cuisine", "basilic", "aromates", "plante", "pot"])
def plante_aromatique(k):
    k.lathe([(0, 0), (0.05, 0), (0.0665, 0.002), (0.0705, 0.014), (0.068, 0.015), (0.064, 0.006), (0, 0.005)], (0, 0, 0), "lib_terracotta", 32)
    k.lathe([(0, 0), (0.042, 0), (0.044, 0.002), (0.055, 0.078), (0.0605, 0.079), (0.062, 0.1), (0.0595, 0.102), (0.0565, 0.1), (0.053, 0.086), (0, 0.086)], (0, 0, 0.005), "lib_terracotta", 32)
    k.rumple(k.cyl(0.053, 0.053, 0.008, (0, 0, 0.086), "lib_soil", seg=20), 0.003, 0.02)
    for i in range(13):
        a, r = i * 2.4, 0.036 * math.sqrt((i + 0.4) / 13)
        h, ecart = k.rng.uniform(0.11, 0.165) * (1.15 - r * 9), 0.2 + r * 9
        pied = Vector((r * math.cos(a), r * math.sin(a), 0.09))
        cime = pied + Vector((math.cos(a) * h * ecart, math.sin(a) * h * ecart, h))
        k.taper([pied, (pied + cime) / 2 + Vector((0, 0, h * 0.09)), cime], 0.0021, 0.0012, "lib_leaf", step=0.03, seg=5)
        noeuds = 4 if h > 0.11 else 3
        for j in range(noeuds):
            t = 0.35 + 0.65 * j / (noeuds - 1)
            p, long = pied.lerp(cime, t) + Vector((0, 0, h * 0.09 * (1 - abs(2 * t - 1)))), 0.056 - 0.024 * t
            for cote in (0, 180, 90, 270) if j == noeuds - 1 else (0, 180):
                teinte, petit = k.rng.choice((None, "#e4f0c8", "#cfe0bd", "#f4ffd8")), 0.75 if cote in (90, 270) else 1
                feuille(k, p, math.degrees(a) + j * 90 + cote + k.rng.uniform(-18, 18), 40 - 8 * t + 20 * (petit < 1) + k.rng.uniform(-8, 8),
                        long * petit * k.rng.uniform(0.95, 1.15), long * petit * 0.72, color=teinte, tombe=1.1, n=5)
