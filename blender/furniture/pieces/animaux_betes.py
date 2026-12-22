"""Les bêtes elles-mêmes : têtes, yeux, corps assis ou couchés, robes. (Aucun meuble ici : voir animaux.py ; la pâte à modeler est dans animaux_formes.py.)

Chaque tête est modelée tournée vers -Y, autour du milieu du crâne ; le corps la place et la tourne. Cotes d'animaux adultes, poil compris.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from kit import smooth_path
from pieces.animaux_formes import UNI, Axe, Glaise, coiffe_axes, moire, ovale, rampe, suivre, ton, vers_local

ENCRE = "#241c18"                                            # bord des paupières, bouche, pupille
CORNEE = "lib_ceramic"                                       # yeux et truffes : seule matière brillante
MIROIR = Matrix.Diagonal((-1, 1, 1, 1))


# --------------------------------------------------------------------------- petites surfaces : yeux, oreilles, truffe

def nappe(k, lignes, tons, mat, ferme=False, envers=False, doux=True):
    """Surface tendue entre des lignes de points (monde) ; tons[i] = (couleur côté ligne i, couleur côté ligne i + 1) : nette quand elles diffèrent d'une bande à l'autre."""
    m = len(lignes[0])
    faces, couleurs = [], []
    for i in range(len(lignes) - 1):
        a, b = (ton(c) if isinstance(c, str) else c for c in tons[i])
        for j in range(m if ferme else m - 1):
            q = [(i, j), (i, (j + 1) % m), (i + 1, (j + 1) % m), (i + 1, j)]
            pts = []
            for r, s in q[::-1] if envers else q:
                if not any((lignes[r][s] - lignes[u][v]).length < 1e-6 for u, v in pts):
                    pts.append((r, s))
            if len(pts) > 2:
                faces.append([r * m + s for r, s in pts])
                couleurs += [(*(a if r == i else b), 1) for r, _ in pts]
    me = bpy.data.meshes.new("nappe")
    me.from_pydata([p for ligne in lignes for p in ligne], [], faces)
    uv = me.uv_layers.new(name="UVMap").data
    for boucle, u in zip(me.loops, uv):                      # poil couché de la première ligne vers la dernière, sans rayures
        i, j = divmod(boucle.vertex_index, m)
        u.uv = ((lignes[i][j] - lignes[0][j]).length + 0.37, UNI + (j - m / 2) * 0.004)
    o = k.add_mesh(me, mat, name="nappe", soft=doux)
    me.attributes["tone"].data.foreach_set("color", np.array(couleurs, float).ravel())
    return o


def solide(k, g: Glaise, budget, mat, couleur, jeter=None):
    """Petit volume uni modelé à part : truffe, langue."""
    return g.peau(k, budget, lambda P, N: np.tile(ton(couleur), (len(P), 1)), mat=mat, jeter=jeter)


def orbite(g: Glaise, s, x, z, vers):
    """Point de la peau où s'ouvre l'œil du côté s, et direction de son regard (repère de la tête)."""
    f = Vector((s * vers[0], vers[1], vers[2])).normalized()
    return g.toucher((s * x + f.x * 0.1, -0.12, z + f.z * 0.1), (-f.x * 0.1, 0.12, -f.z * 0.1)), f


def yeux(k, g: Glaise, x, z, vers, r, iris, pupille=(18, 34), ouvert=(38, -30), coin=52, bascule=0.0, saillie=0.30, fard=ENCRE, poil="#ffffff", mat="tint_fur",
         regard=(0.0, 0.0)):
    """Deux yeux en ±x, z : globe, iris (clair, foncé), pupille ovale (demi-angles en large et en haut), reflet, paupières au bord fardé.
    vers = direction de l'œil +x ; ouvert = hauteur des paupières (degrés) ; bascule = coin extérieur relevé ; saillie = part du rayon qui dépasse de la peau."""
    clair, fonce = iris
    for s in (-1, 1):
        peau, f = orbite(g, s, x, z, vers)
        c = peau - f * r * (1 - saillie)
        cote = Vector((-f.y, f.x, 0)).normalized()           # vers +x
        haut = f.cross(cote) if f.cross(cote).z > 0 else cote.cross(f)
        b = math.radians(bascule) * s
        cote, haut = cote * math.cos(b) + haut * math.sin(b), haut * math.cos(b) - cote * math.sin(b)

        def sur(u, e, rayon, f=f, c=c, cote=cote, haut=haut):
            u, e = math.radians(u), math.radians(e)
            return g.m @ (c + (f * math.cos(e) * math.cos(u) + cote * math.cos(e) * math.sin(u) + haut * math.sin(e)) * rayon)

        n, anneaux = 14, []
        for a, h in ((0, 0), pupille, (pupille[0] * 0.4 + 26, pupille[1] * 0.3 + 32), (52, 52), (66, 66)):
            anneaux.append([sur(a * math.cos(math.tau * i / n) + regard[0], h * math.sin(math.tau * i / n) + regard[1], r) for i in range(n)])
        nappe(k, anneaux, [(ENCRE, ENCRE), (clair, clair), (clair, fonce), (ENCRE, ENCRE)], CORNEE, ferme=True)
        u, e = regard[0] - 15, regard[1] + 19
        nappe(k, [[sur(u, e, r * 1.014)] * 6, [sur(u + 6.5 * math.cos(a), e + 8 * math.sin(a), r * 1.012) for a in (math.tau * i / 6 for i in range(6))]],
              [("#ffffff", "#ffffff")], CORNEE, ferme=True)
        pas = [-68, -coin, -coin * 0.86, -coin * 0.6, -coin * 0.3, 0, coin * 0.3, coin * 0.6, coin * 0.86, coin, 68]
        for sens, bord in ((1, ouvert[0]), (-1, ouvert[1])):
            tour = [(u, bord * max(0.0, 1 - abs(u / coin) ** 2.3) ** 0.8) for u in pas]
            lignes = [[sur(u, e, r * 0.99) for u, e in tour], [sur(u, e, r * 1.055) for u, e in tour], [sur(u, e + sens * 6, r * 1.065) for u, e in tour]]
            lignes += [[sur(u, e + (sens * 78 - e) * j, r * (1.065 - 0.05 * j)) for u, e in tour] for j in (0.4, 1)]
            nappe(k, lignes, [(fard, fard), (fard, poil), (poil, poil), (poil, poil)], mat, envers=sens > 0)


def clos(k, g: Glaise, x, z, vers, large, fleche, r=0.0011, couleur=ENCRE, bascule=0.0):
    """Paupières closes : un trait courbe, bombé vers le bas, posé sur la peau de chaque côté. L'œil enfoui dans le pelage n'est pas dessiné."""
    for s in (-1, 1):
        c, f = orbite(g, s, x, z, vers)
        if abs(c.x) > 2 * x:                                 # le regard bute sur le corps avant la tête
            continue
        cote = Vector((-f.y, f.x, 0)).normalized()
        g.trait(k, [c + cote * large * q + Vector((0, 0, -fleche * (1 - q * q) + bascule * q * s * large)) for q in (-1, -0.6, -0.2, 0.2, 0.6, 1)], r, couleur, leve=0.3)


def oreille(k, m, interne, externe, pointe, creux, ep=0.0030, bombe=(0.0020, 0.0045), tons=("#ffffff", "#ffffff"), rose=("#b98c80", "#f0cfc4"), mat="tint_fur", duvet=None):
    """Paire d'oreilles dressées, en cornet ouvert vers l'avant, tendues entre trois coins : bas intérieur, bas extérieur, pointe (oreille +x).
    Dos et bord en poil (tons = base, pointe), intérieur rosé, duvet clair à l'entrée."""
    A, B, T = Vector(interne), Vector(externe), Vector(pointe)
    n, large = (B - A).cross(T - A).normalized(), (B - A).normalized()
    n = -n if n.y > 0 else n                                 # vers l'avant
    vs = (-0.12, 0.04, 0.22, 0.4, 0.58, 0.74, 0.87, 0.95, 0.99)
    for s in (1, -1):
        w = m if s > 0 else m @ MIROIR

        def point(u, v, dos=0.0):
            t, rond = max(v, 0.0), 4 * v * (1 - v) if v > 0 else 0.0
            fin = 0.0006 + 0.0022 * rampe(0.7, 0.93, t) * (1 - rampe(0.93, 1.0, t))          # pointe arrondie
            p, q = A.lerp(T, v) - large * (bombe[0] * rond + fin), B.lerp(T, v) + large * (bombe[1] * rond + fin)
            l = (q - p).length / (B - A).length
            return w @ (p.lerp(q, (1 + u) / 2) - n * (creux * (1 - u * u) * (0.25 + 0.75 * l) + dos * ep * (1 - 0.5 * t) * (1 - rampe(0.88, 0.99, t)) * (1 - abs(u) ** 2.4) ** 0.7))

        teinte = [ton(tons[0]) + (ton(tons[1]) - ton(tons[0])) * max(v, 0) for v in vs]
        nappe(k, [[point(-0.8, v), *[point(u / 3, v, 1.0) for u in range(-3, 4)], point(0.8, v)] for v in vs], list(zip(teinte, teinte[1:])), mat, envers=s > 0, doux=False)
        chair = [ton(rose[0]) + (ton(rose[1]) - ton(rose[0])) * min(1, max(v, 0) * 2.2) for v in vs]
        nappe(k, [[point(u, v) for u in (0.8, 0.4, 0, -0.4, -0.8)] for v in vs], list(zip(chair, chair[1:])), "lib_fur", envers=s > 0)
        if duvet:                                            # touffe qui monte du bord intérieur
            avant = w.to_3x3() @ n
            brins = [[point(-0.95 + 0.17 * i, 0.03 + 0.02 * (i % 2)), point(-0.72 + 0.17 * i, 0.17 + 0.05 * (i % 3)) + avant * 0.002, point(-0.42 + 0.14 * i, 0.34 + 0.07 * (i % 3))]
                     for i in range(6)]
            k.strands(brins, (0.0012, 0.0002), "lib_fur", 3, color=duvet)


def ruban(k, g: Glaise, points, large, couleur, mat, leve=0.0005, pas=0.006):
    """Marque du pelage : bande effilée aux deux bouts, posée sur la peau (repère courant de g)."""
    P = g.coller([g.m @ Vector(p) for p in smooth_path(points, pas)], 3)
    N = g.normale(P)
    T = np.gradient(P, axis=0)
    C = np.cross(N, T)
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    demi = large / 2 * g.taille * np.sin(np.pi * np.linspace(0.04, 0.96, len(P))) ** 0.7
    bords = [g.coller(P + s * demi[:, None] * C, 2) for s in (1, 0, -1)]
    lignes = [[Vector(b[i] + N[i] * (leve if j == 1 else leve * 0.5)) for j, b in enumerate(bords)] for i in range(len(P))]
    return nappe(k, lignes, [(couleur, couleur)] * (len(P) - 1), mat)


# --------------------------------------------------------------------------- le chat

def tete_chat(g: Glaise, at, rot=(0, 0, 0), taille=1.12):
    """Modèle la tête dans `g` et rend son repère."""
    with g.repere(at, rot, taille) as m:
        g.boule((0, 0.004, 0.002), (0.0395, 0.043, 0.0345), 0.018)
        g.boule((0.0225, -0.010, -0.0135), (0.0205, 0.0245, 0.0190), 0.014, paire=True)                     # joues
        g.boule((0, -0.016, -0.018), (0.027, 0.029, 0.0185), 0.014)
        g.membre([(0, -0.024, 0.0115), (0, -0.0465, -0.0085)], [0.0150, 0.0085], 0.011)                     # chanfrein
        g.boule((0.018, -0.029, 0.0155), (0.012, 0.009, 0.007), 0.010, paire=True)                          # arcades
        g.boule((0.0085, -0.0445, -0.0195), (0.0113, 0.0118, 0.0090), 0.005, paire=True)                    # babines
        g.boule((0, -0.0395, -0.0298), (0.0098, 0.0098, 0.0075), 0.005)                                     # menton
        g.membre([(0.0210, 0.013, 0.012), (0.0285, 0.0165, 0.032)], [0.0165, 0.0075], 0.010, paire=True)    # naissance des oreilles
    return m


def visage_chat(k, g: Glaise, m: Matrix, eveille=True, iris=("#c6b85a", "#7c8a3e"), nez="#cf958b", oreilles=(0.0, 0.0, 0.0), poil="#ffffff", dos=("#f4f1ee", "#b9b3ae"), mat="tint_fur",
                 moustaches=0.050):
    """Yeux, oreilles, truffe, bouche et moustaches (longueur), une fois tout le corps modelé. oreilles = déplacement des pointes ; poil = ton autour des yeux ; dos = ton des oreilles."""
    with g.dans(m):
        if eveille:
            yeux(k, g, 0.0190, 0.0030, (0.30, -1, 0.04), 0.0112, iris, bascule=13, mat=mat, poil=poil)
        else:
            clos(k, g, 0.0190, 0.0010, (0.34, -1, 0.05), 0.0088, 0.0030, bascule=0.30)
        oreille(k, m, (0.0125, -0.0010, 0.0315), (0.0372, 0.0090, 0.0060), Vector((0.0395, 0.0080, 0.0640)) + Vector(oreilles), 0.0085, tons=dos, mat=mat, duvet="#efe5d8")
        pointe = g.toucher((0, -0.12, -0.0125), (0, 1, 0))
        truffe = Glaise(0.0007)
        with truffe.dans(m):
            truffe.boule((0.0029, pointe.y + 0.0016, pointe.z + 0.0012), (0.0030, 0.0032, 0.0023), 0.002, paire=True)
            truffe.boule((0, pointe.y + 0.0012, pointe.z - 0.0014), (0.0022, 0.0030, 0.0026), 0.003)
        solide(k, truffe, 110, CORNEE, nez)
        b = pointe.y
        g.trait(k, [(0, b, -0.0165), (0, b, -0.0215)], 0.0006, "#5a4038", leve=0.4)
        brins = []
        for s in (-1, 1):
            g.trait(k, [(0, b, -0.0215), (s * 0.0040, b, -0.0250), (s * 0.0085, b, -0.0258), (s * 0.0118, b + 0.004, -0.0246)], 0.0006, "#5a4038", leve=0.4)
            for h, monte in ((-0.0165, 0.20), (-0.0192, 0.0), (-0.0218, -0.20)):
                p = g.toucher((s * 0.0135, -0.12, h), (0, 1, 0))
                brins.append([m @ (p + Vector((s * t, -0.20 * math.sin(2.6 * t) + 0.12 * t, monte * t + 0.12 * t * (1 - t) - 0.08 * t * t)) * moustaches) for t in (0, 0.3, 0.65, 1)])
        k.strands(brins, (0.0004, 0.0001), CORNEE, 3, color="#fbf8f0")


QUEUE_ASSISE = [(0.010, 0.112, 0.030), (0.062, 0.118, 0.020), (0.105, 0.070, 0.0175), (0.112, 0.000, 0.0165), (0.090, -0.066, 0.0155), (0.047, -0.112, 0.0135), (0.010, -0.126, 0.0115)]
PATTE_ASSISE = [(0.030, -0.046, 0.158), (0.0265, -0.053, 0.105), (0.0235, -0.063, 0.048), (0.0225, -0.071, 0.020)]
ECHINE_ASSISE = [(0, -0.085, 0.38), (0, -0.050, 0.276), (0, -0.030, 0.215), (0, -0.004, 0.166), (0, 0.032, 0.115), (0, 0.060, 0.070), (0, 0.100, 0.020), (0, 0.170, -0.040)]


def chat_assis_corps(g: Glaise, tete=((0.003, -0.066, 0.303), (0, 0, 0))):
    """Chat assis, pattes avant jointes, queue ramenée devant. Rend le repère de la tête."""
    g.boule((0, 0.046, 0.076), (0.074, 0.073, 0.077), 0.02)                                                 # bassin
    g.membre([(0, 0.034, 0.110), (0, -0.010, 0.172), (0, -0.034, 0.218)], [0.0685, 0.0590, 0.0480], 0.034)  # tronc
    g.boule((0, -0.056, 0.192), (0.038, 0.033, 0.056), 0.022)                                               # poitrail
    g.boule((0.038, -0.036, 0.176), (0.0230, 0.034, 0.050), 0.016, (14, 0, 0), paire=True)                  # épaules
    g.membre([(0, -0.026, 0.226), (0, -0.050, 0.276)], [0.0460, 0.0365], 0.020)                             # cou
    g.boule((0.057, 0.014, 0.064), (0.034, 0.066, 0.060), 0.011, (18, 0, 8), paire=True)                    # cuisses
    g.membre(PATTE_ASSISE, [0.024, 0.0172, 0.0138, 0.0140], 0.009, paire=True)
    g.boule((0.0225, -0.084, 0.0125), (0.0154, 0.0205, 0.0128), 0.007, paire=True)
    g.membre([(0.068, 0.046, 0.017), (0.073, -0.018, 0.0155), (0.0695, -0.062, 0.0125)], [0.017, 0.0162, 0.0152], 0.007, paire=True)
    for x, y, l in ((0.0225, -0.0985, 1), (0.0695, -0.0725, 0.95)):                                         # doigts
        for i in range(4):
            u = i / 1.5 - 1
            g.boule((x + u * 0.0098 * l, y + abs(u) * 0.0055, 0.0085), (0.0058, 0.0085, 0.0078), 0.003, paire=True)
    g.membre(QUEUE_ASSISE, [0.0205, 0.0195, 0.0180, 0.0170, 0.0160, 0.0142, 0.0100], 0.006, lisse=0.012)
    return tete_chat(g, *tete)


def marques_chat(k, g: Glaise, m, mat="tint_tabby", couleur="#a98f80"):
    """Dessins de la tête d'un chat tigré : M du front, lignes des joues."""
    with g.dans(m):
        for s in (1, -1):
            for pts, l in (([(0.0045, -0.030, 0.024), (0.0050, -0.014, 0.034), (0.0045, 0.006, 0.038)], 0.0052),
                           ([(0.0118, -0.031, 0.0225), (0.0128, -0.022, 0.0285), (0.0125, -0.008, 0.036)], 0.0046),
                           ([(0.0185, -0.034, 0.0185), (0.0165, -0.028, 0.0255), (0.0125, -0.022, 0.0295)], 0.0040),
                           ([(0.0300, -0.022, 0.0045), (0.0385, -0.008, 0.0010), (0.0410, 0.010, -0.002)], 0.0048),
                           ([(0.0330, -0.024, -0.0080), (0.0420, -0.008, -0.0135), (0.0400, 0.010, -0.0170)], 0.0052)):
                ruban(k, g, [(s * x, y, z) for x, y, z in pts], l, couleur, mat)


def museau_blanc(P, m):
    """Babines, menton et liste du front (> 0 dedans), très négatif loin de la tête."""
    q = vers_local(P, m)
    bas, liste = ovale(q, (0, -0.045, -0.025), (0.0225, 0.030, 0.0180)), ovale(q, (0, -0.040, -0.003), (0.0056, 0.026, 0.0215))
    return np.maximum(bas, liste) + 0.04 * moire(P, 0.011)


def robe_chat_assis(g: Glaise, m):
    """Tigré et blanc : museau, bavette et gants blancs. Rend les réglages de `Glaise.peau`."""
    queue = smooth_path(QUEUE_ASSISE, 0.012)
    patte = [(0.031, -0.044, 0.20), *PATTE_ASSISE, (0.0225, -0.120, 0.004)]

    def blanc(P):
        (x, y, z), bord = P.T, moire(P, 0.011)
        bavette = ovale(P, (0.002, -0.100, 0.205), (0.039, 0.058, 0.094)) + 0.10 * bord
        gants = np.minimum((0.062 + 0.007 * bord - z) / 0.05, np.minimum((-0.036 - y) / 0.03, (0.047 - np.abs(x)) / 0.03))
        chaussons = np.minimum((0.030 + 0.004 * bord - z) / 0.03, np.minimum((-0.030 - y) / 0.03, (np.abs(x) - 0.047) / 0.02))
        return np.maximum.reduce([museau_blanc(P, m), bavette, np.maximum(gants, chaussons) - 1.5 * rampe(0.024, 0.019, suivre(P, queue)[1])])

    def couleur(P, N):
        return (0.94 + 0.05 * moire(P, 0.05) - 0.10 * rampe(0.2, 1.0, N[:, 1]))[:, None] * np.ones(3)
    axes = [Axe(ECHINE_ASSISE, 0.058, 0.055, (0, 1, 0.3)), Axe([*queue, Vector((-0.04, -0.13, 0.010))], 0.016, 0.018, (0, 0, 1)),
            Axe(patte, 0.013, 0.014, (0, -1, 0), 0.022), Axe([Vector(p) @ MIROIR.to_3x3() for p in patte], 0.013, 0.014, (0, -1, 0), 0.022)]
    return dict(couleur=couleur, blanc=blanc, coiffe=coiffe_axes(axes, (m, 0.046)), detail=[(m.translation, 0.075, 2.2)], mat="tint_tabby")


# --------------------------------------------------------------------------- couché en rond

def en_rond(points):
    """Points donnés autour d'un cercle vu de dessus : (angle en degrés, rayon, hauteur)."""
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z) for a, r, z in points]


def dehors(P):
    """Dos d'un animal couché en rond : vers l'extérieur du cercle et vers le haut."""
    r = P[:, :2] / np.maximum(np.linalg.norm(P[:, :2], axis=1), 1e-6)[:, None]
    return np.column_stack([0.8 * r, np.ones(len(P))])


ROND_CHAT = [(214, 0.080, 0.045, 0.047), (184, 0.087, 0.052, 0.057), (140, 0.092, 0.057, 0.061), (95, 0.093, 0.060, 0.063), (50, 0.092, 0.060, 0.061), (8, 0.090, 0.058, 0.056),
             (-26, 0.094, 0.057, 0.049), (-56, 0.103, 0.061, 0.041)]                                        # angle, rayon, hauteur, grosseur, de la croupe au cou
QUEUE_RONDE = [(206, 0.112, 0.028), (228, 0.138, 0.020), (252, 0.155, 0.017), (276, 0.163, 0.016), (300, 0.161, 0.015), (319, 0.150, 0.014)]
PATTE_RONDE = [(-34, 0.122, 0.022), (-66, 0.138, 0.017), (-88, 0.142, 0.0135)]


def chat_rond_corps(g: Glaise, tete=((0.006, -0.110, 0.067), (12, 12, -60))):
    """Chat endormi en rond, tête posée sur une patte, queue ramenée devant le nez."""
    g.membre(en_rond([p[:3] for p in ROND_CHAT]), [p[3] for p in ROND_CHAT], 0.02, lisse=0.022)
    g.boule((0.005, 0.0, 0.036), (0.070, 0.066, 0.034), 0.03)                                               # ventre et pattes repliées
    x, y, _ = en_rond([(212, 0.092, 0)])[0]
    g.boule((x, y, 0.046), (0.056, 0.037, 0.043), 0.012, (0, 0, 302))                                       # cuisse
    g.membre(en_rond(PATTE_RONDE), [0.0165, 0.0145, 0.0135], 0.009)
    g.membre(en_rond([(232, 0.120, 0.017), (256, 0.130, 0.014)]), [0.0165, 0.0145], 0.008)
    g.membre(en_rond(QUEUE_RONDE), [0.0185, 0.0180, 0.0170, 0.0158, 0.0142, 0.0100], 0.006, lisse=0.012)
    return tete_chat(g, *tete)


def robe_chat_rond(g: Glaise, m):
    queue, echine = smooth_path(en_rond(QUEUE_RONDE), 0.012), [Vector(p) for p in smooth_path(en_rond([(236, 0.075, 0.040), *[p[:3] for p in ROND_CHAT]]), 0.02)]
    patte = en_rond([(-20, 0.112, 0.026), *PATTE_RONDE, (-104, 0.145, 0.012)])

    def blanc(P):
        bord = moire(P, 0.011)
        s, d = suivre(P, patte)[:2]
        gant = np.minimum((s - 0.062 + 0.006 * bord) / 0.04, (0.0185 - d) / 0.006)
        gorge = ovale(P, (-0.004, -0.112, 0.022), (0.044, 0.040, 0.026)) + 0.10 * bord
        return np.maximum(museau_blanc(P, m), np.maximum(gant, gorge) - 1.5 * rampe(0.023, 0.018, suivre(P, queue)[1]))

    def couleur(P, N):
        return (0.95 + 0.05 * moire(P, 0.05))[:, None] * np.ones(3)
    axes = [Axe(echine, 0.058, 0.055, dehors), Axe([*queue, *[Vector(p) for p in en_rond([(332, 0.14, 0.012)])]], 0.016, 0.018), Axe(patte, 0.014, 0.014, (0, 0, 1), 0.02)]
    return dict(couleur=couleur, blanc=blanc, coiffe=coiffe_axes(axes, (m, 0.046)), detail=[(m.translation, 0.075, 2.0)], mat="tint_tabby", jeter=lambda P: P[:, 2] < 0.003)
