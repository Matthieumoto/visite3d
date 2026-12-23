"""Cuisine : meubles bas, hauts et colonnes alignables, électroménager, îlot, vaisselle. Objets de plan de travail : cuisine_objets.py.

Meubles bas : plan à 0,91 m, profondeur 0,60 m tout compris (le plan déborde de 35 mm, les poignées restent dessous) :
deux voisins posés côte à côte, dos au même mur, ont leurs plans et leurs façades exactement dans le même alignement.
"""
import math

from kit import at_z, bm_box, bm_prism, oval, piece, rounded_rect, uv_box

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
       tags=["cuisine", "îlot", "plan de travail", "tiroirs", "snack"], legroom=0.25)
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
