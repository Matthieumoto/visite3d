"""Végétation du jardin : arbres, haies taillées, buissons, fleurs et herbes, à planter autour de la maison.

Un feuillage est un nuage de feuilles d'un à quatre triangles posées sur des touffes irrégulières, autour d'un cœur sombre : des feuilles de
près, une masse pleine d'ombres de loin. Chaque feuille garde la normale de la touffe qui la porte (k.halo) : la houppe s'éclaire comme un
volume, un côté au soleil, un côté à l'ombre. La couleur du coloris se met sur le feuillage (ou sur les fleurs, les fruits) ; les nuances et
les ombres sont dans les sommets, en peu de tons différents : c'est ce qui garde le fichier léger.
"""
import math

import bmesh
from mathutils import Vector, noise

from kit import linear, piece, smooth_path
from pieces.plantes import OR

ERABLES = [("vert", "Vert", "#6f9a4a"), ("dore", "Doré d'automne", "#d9a43a"), ("rouge", "Rouge d'automne", "#bb5030"), ("pourpre", "Pourpre", "#7a3b42")]
TENDRES = [("tendre", "Vert tendre", "#9dbd62"), ("vert", "Vert", "#74a04f"), ("dore", "Doré d'automne", "#e3b843")]
HAIES = [("vert", "Vert", "#75a04d"), ("fonce", "Vert foncé", "#557f49"), ("rouge", "Rouge photinia", "#b55a41"), ("cuivre", "Hêtre cuivré", "#b27c45")]
BUIS = [("vert", "Vert", "#759c4c"), ("fonce", "Vert foncé", "#537a45"), ("argent", "Gris argenté", "#a4b096")]

# Contour d'une feuille : points (a, b) en part de la longueur et de la largeur, puis triangles.
LOSANGE = (((0, 0), (0.44, -0.5), (1, 0), (0.44, 0.5)), ((0, 1, 2), (0, 2, 3)))
DELTA = (((0, -0.5), (1, 0), (0, 0.5)), ((0, 1, 2),))
TRILOBEE = (((0, 0), (0.55, -0.55), (0.5, -0.2), (1, 0), (0.5, 0.2), (0.55, 0.55)), ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)))
OVALE = (((0, 0), (0.2, -0.36), (0.52, -0.5), (0.82, -0.28), (1, 0), (0.82, 0.28), (0.52, 0.5), (0.2, 0.36)), ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 6), (0, 6, 7)))
HAUT = Vector((0, 0, 1))


# --------------------------------------------------------------------------- feuillages et bois

def hasard(rng):
    """Vecteur tiré dans toutes les directions."""
    return Vector([rng.gauss(0, 1) for _ in range(3)])


class Houppe:
    """Feuillage d'un arbre ou d'un buisson. touffe() pose les volumes, coeur() leur masse sombre, feuiller() les feuilles, poser() la pièce."""

    def __init__(self, k, centre=(0, 0, 0), bosse=0.17):
        self.k, self.centre, self.bosse, self.touffes = k, Vector(centre), bosse, []
        self.bm, self.tons, self.normales = bmesh.new(), [], []
        self.bm.loops.layers.uv.new("UVMap")
        self.graine = Vector([k.rng.uniform(-50, 50) for _ in range(3)])

    # ---- volumes
    def touffe(self, c, r):
        """Volume arrondi : centre, rayon(s)."""
        self.touffes.append((Vector(c), Vector(r if hasattr(r, "__len__") else (r, r, r))))

    def ramure(self, profil, n, r, plat=0.86, ecart=0.14, part=0.8):
        """n touffes de rayon r sur une silhouette [(hauteur, rayon), …] du bas vers le haut, en spirale autour du centre."""
        rng, (z0, z1) = self.k.rng, (profil[0][0], profil[-1][0])

        def silhouette(z):
            return next(a + (b - a) * (z - u) / (v - u) for (u, a), (v, b) in zip(profil, profil[1:]) if z <= v + 1e-6)
        pas = [z0 + (z1 - z0) * (j + 0.5) / 60 for j in range(60)]
        poids = [silhouette(z) + 0.35 * r for z in pas]
        for i in range(n):                                   # plus de touffes là où la houppe est large
            cible, j = sum(poids) * (i + 0.5) / n, 0
            while cible > poids[j]:
                cible, j = cible - poids[j], j + 1
            q, a = r * rng.uniform(1 - ecart, 1 + ecart), OR * i + rng.uniform(-0.25, 0.25)
            loin = max(0, silhouette(pas[j]) - q * part) * rng.uniform(0.9, 1.1)
            self.touffe((self.centre.x + loin * math.cos(a), self.centre.y + loin * math.sin(a), pas[j]), (q, q, q * plat))

    def peau(self, i, d):
        """Point de la surface bosselée de la touffe i, dans la direction d."""
        c, r = self.touffes[i]
        g = 1 + self.bosse * (noise.noise(d * 1.7 + self.graine + c) + 0.4 * noise.noise(d * 4.3 + c))
        return c + Vector((d.x * r.x, d.y * r.y, d.z * r.z)) * g

    def voisine(self, p, i):
        """Distance de p à la plus proche des autres touffes, en part de son rayon : moins de 1 = dedans."""
        return min((math.sqrt(sum(((a - b) / q) ** 2 for a, b, q in zip(p, c, r))) for j, (c, r) in enumerate(self.touffes) if j != i), default=9)

    def dehors(self, p, i, d):
        """Normale douce : celle de la touffe, mêlée à celle de la houppe entière."""
        r = self.touffes[i][1]
        return (Vector((d.x / r.x, d.y / r.y, d.z / r.z)).normalized() * 0.6 + (p - self.centre).normalized() * 0.4).normalized()

    # ---- feuilles
    def point(self, p, normale, ton):
        self.normales.append(normale)
        self.tons.append(tuple(round(min(1, c) * 40) / 40 for c in ton))
        return self.bm.verts.new(p)

    def face(self, points, normale, ton):
        """Facette posée telle quelle : points dans le sens direct, vus du dessus."""
        self.bm.faces.new([self.point(p, normale, ton) for p in points])

    def feuille(self, p, axe, face, long, large, ton, lum=None, forme=LOSANGE, creux=0.25, pied=0.72):
        """Feuille pliée sur sa nervure : p = attache, axe = vers la pointe, face = dessus ; lum = normale d'éclairage ; pied = ton de l'attache."""
        cote, contour = face.cross(axe), forme[0]
        V = [self.point(p + axe * long * a + cote * large * b + face * creux * large * abs(b), lum or face, tuple(c * (pied + (1 - pied) * min(1, 1.6 * a)) for c in ton)) for a, b in contour]
        for t in forme[1]:
            self.bm.faces.new([V[j] for j in t])

    def ecaille(self, p, n0, long, large, ton, forme=LOSANGE, ouvre=(-4, 40), pend=1.0, vent=0.45, roule=20, creux=0.25):
        """Feuille couchée sur une surface de normale n0, la pointe plutôt vers le bas. ouvre = angle avec la surface (degrés) ; vent = désordre."""
        rng = self.k.rng
        t = Vector((0, 0, -pend)) + hasard(rng) * vent
        t = (t - n0 * t.dot(n0)).normalized()
        o, b, g = math.radians(rng.uniform(*ouvre)), math.radians(rng.gauss(0, roule)), rng.uniform(0.75, 1.2)
        axe, face = t * math.cos(o) + n0 * math.sin(o), n0 * math.cos(o) - t * math.sin(o)
        face = face * math.cos(b) + face.cross(axe) * math.sin(b)
        lum = (n0 + hasard(rng) * 0.13 + HAUT * 0.12).normalized()
        self.feuille(p, axe, face, long * g, large * g * rng.uniform(0.85, 1.15), ton, lum, forme, creux)

    def coeur(self, part=0.7, ton=0.26, sub=2):
        """Masse sombre au fond du feuillage, sans les faces enfouies."""
        boule = bmesh.new()
        bmesh.ops.create_icosphere(boule, subdivisions=sub, radius=1)
        for i, (c, _) in enumerate(self.touffes):
            place = {v: c + (self.peau(i, v.co.normalized()) - c) * part for v in boule.verts}
            faits = {}
            for f in boule.faces:
                if all(self.voisine(place[v], i) < 0.8 * part for v in f.verts):
                    continue
                for v in f.verts:
                    if v not in faits:
                        q = ton * self.k.rng.uniform(0.7, 1.3)
                        faits[v] = self.point(place[v], self.dehors(place[v], i, v.co.normalized()), (q, q, q * 0.9))
                self.bm.faces.new([faits[v] for v in f.verts])
        boule.free()

    def sites(self, n, bas):
        """n directions bien réparties sur la peau visible des touffes ; bas = on ne garnit pas le dessous au-delà."""
        aires = [r.x * r.y + r.y * r.z + r.x * r.z for _, r in self.touffes]

        def semer(total):
            out = []
            for i, a in enumerate(aires):
                m = max(4, round(total * a / sum(aires)))
                for j in range(m):
                    z = 1 - 2 * (j + 0.5) / m
                    s, w = math.sqrt(1 - z * z), OR * j + i
                    d = Vector((s * math.cos(w), s * math.sin(w), z))
                    if z > bas and self.voisine(self.peau(i, d), i) > 0.86:
                        out.append((i, d))
            return out
        out = semer(n * n / max(1, len(semer(n))))
        return [out[int(q * len(out) / n)] for q in range(n)] if len(out) > n else out

    def feuiller(self, n, long, large, ton, forme=LOSANGE, rentre=0.24, bas=-0.85, fond=0.5, **pose):
        """n feuilles sur les touffes. rentre = part du rayon où elles s'enfoncent, fond = ton des plus enfoncées ; les creux entre deux touffes
        sont plus sombres. pose = réglages de ecaille()."""
        for i, d in self.sites(n, bas):
            c, prof = self.touffes[i][0], self.k.rng.random()
            p = c + (self.peau(i, d) - c) * (1 - rentre * prof)
            q = (1 - (1 - fond) * prof ** 1.5) * (0.62 + 0.38 * min(1, max(0, (self.voisine(p, i) - 0.85) / 0.4)))
            self.ecaille(p, self.dehors(p, i, d), long, large, tuple(x * q for x in ton(d)), forme, **pose)

    # ---- herbes et fleurs
    def brin(self, pied, cap, haut, loin, large, ton, segs=3, chute=0.35, bout=None):
        """Brin d'herbe en ruban : monte de `haut`, s'écarte de `loin` dans la direction cap (radians), retombe de `chute` (part de haut)."""
        out, cote = Vector((math.cos(cap), math.sin(cap), 0)), Vector((-math.sin(cap), math.cos(cap), 0))
        lum, prec = (out * 0.45 + HAUT).normalized(), None
        for i in range(segs + 1):
            t = i / segs
            p = Vector(pied) + out * loin * t ** 1.6 + HAUT * haut * (1 - (1 - t) ** 1.8 - chute * t ** 4)
            q = 0.5 + 0.5 * min(1, 1.5 * t)
            c = tuple(q * ((1 - t) * a + t * b) for a, b in zip(ton, bout or ton))
            w = large / 2 * (1 - t ** 2.2)
            rang = [self.point(p, lum, c)] if i == segs else [self.point(p - cote * w, lum, c), self.point(p + cote * w, lum, c)]
            if prec:
                self.bm.faces.new((*prec[::-1], *rang) if len(rang) == 2 else (prec[1], prec[0], rang[0]))
            prec = rang

    def gerbe(self, centre, n, haut, loin, large, ton, base=0.05, ouvert=1.0, **brin):
        """n brins serrés au pied, qui s'ouvrent tout autour ; ouvert = part des brins qui s'écartent."""
        rng, c = self.k.rng, Vector(centre)
        for i in range(n):
            t, a = math.sqrt((i + 0.5) / n), OR * i
            pied = c + Vector((math.cos(a), math.sin(a), 0)) * base * t
            h = haut * rng.uniform(0.72, 1.08) * (1 - 0.18 * t)
            self.brin(pied, a + rng.uniform(-0.5, 0.5), h, loin * t * ouvert * rng.uniform(0.7, 1.15), large * rng.uniform(0.8, 1.2), ton(HAUT), **brin)

    def corolle(self, p, face, r, n, ton, etroit=0.62, releve=0.12, forme=LOSANGE):
        """n pétales en étoile autour de p, un peu relevés."""
        face, u = face.normalized(), face.orthogonal().normalized()
        v, a0 = face.cross(u), self.k.rng.uniform(0, math.tau)
        for i in range(n):
            a = a0 + math.tau * i / n
            axe = ((u * math.cos(a) + v * math.sin(a)) + face * releve).normalized()
            dessus = (face - axe * face.dot(axe)).normalized()
            q = self.k.rng.uniform(0.86, 1)
            self.feuille(p, axe, dessus, r, math.tau * r / n * etroit * 1.6, tuple(c * q for c in ton), face, forme, 0.12, 0.8)

    def poser(self, mat, grain=0.004):
        """Crée la pièce. grain = pas (m) où l'on cale les sommets : invisible, et le fichier maigrit d'un quart."""
        for v in self.bm.verts:
            v.co = [round(x / grain) * grain for x in v.co]
        o = self.k.add(self.bm, mat, keep_uv=True, soft=True)
        for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
            d.color = (*self.tons[loop.vertex_index], 1)
        return self.k.halo(o, self.normales)


def nuance(k, force=0.13, chaud=0.12, haut=0.08, couleur=None):
    """Ton d'une feuille selon sa direction : plus claire vers le haut, un peu plus jaune ou plus bleue au hasard. couleur = sur une matière blanche."""
    r, v, b0 = linear(couleur) if couleur else (1, 1, 1)

    def f(d):
        b, h = 1 - force + k.rng.uniform(-force, force) + haut * (d.z - 1), k.rng.uniform(-chaud, chaud)
        return r * min(1, b * (1 + h)), v * b, b0 * b * (1 - 1.4 * abs(h))
    return f


def bois(k, axe, r0, r1, seg=8, mat="lib_bark", pas=0.18, evase=0.0, noeuds=0.0, color=None):
    """Tronc ou branche le long de points de passage : s'affine de r0 à r1 ; evase = empattement au pied ; noeuds = bosses de l'écorce (m)."""
    ligne = smooth_path(axe, pas)
    n = len(ligne) - 1
    o = k.tube(ligne, [(r0 + (r1 - r0) * (i / n) ** 0.8) * (1 + evase * math.exp(-p.z / 0.16)) for i, p in enumerate(ligne)], mat, seg=seg, color=color)
    return k.rumple(o, noeuds, 0.22) if noeuds else o


def charpente(k, tronc, touffes, depart, r0, r1, seg=6, mat="lib_bark", part=0.85, color=None):
    """Branches du tronc vers le cœur de chaque touffe : partent à `depart` (de 0 à 1 le long du tronc, du bas vers le haut), se redressent."""
    axe = smooth_path(tronc, 0.1)
    ordre = sorted(touffes, key=lambda t: t[0].z)
    for i, (c, _) in enumerate(ordre):
        t = depart[0] + (depart[1] - depart[0]) * i / max(1, len(ordre) - 1)
        a = axe[int(t * (len(axe) - 1))]
        b = a.lerp(c, part)
        coude = a.lerp(b, 0.5) + Vector((0, 0, -0.1 * (b - a).length))
        bois(k, [a, coude, b], r0, r1, seg, mat, pas=0.3, color=color)


# --------------------------------------------------------------------------- arbres

@piece("arbre_erable", "Érable", "outdoor", "tree", variants=ERABLES, tags=["jardin", "arbre", "feuillu", "ombre", "automne", "grand"], budget=9000)
def arbre_erable(k):
    h = Houppe(k, (0, 0, 3.6))
    h.ramure([(1.95, 1.0), (2.5, 1.85), (3.3, 2.2), (4.2, 1.95), (5.0, 1.3), (5.5, 0.45)], 21, 0.66)
    tronc = [(0, 0, 0), (0.03, 0.02, 0.7), (-0.03, 0.0, 1.5), (0.04, 0.03, 2.4), (0, 0, 3.6)]
    bois(k, tronc, 0.115, 0.05, 10, evase=0.55, noeuds=0.018)
    charpente(k, tronc[1:], h.touffes[::2], (0.24, 0.95), 0.05, 0.018)
    h.coeur(0.56, 0.2, 1)
    h.feuiller(1870, 0.3, 0.3, nuance(k, 0.1), TRILOBEE, rentre=0.36, fond=0.42)
    h.poser("tint_leaf", 0.008)


@piece("arbre_bouleau", "Bouleau à trois troncs", "outdoor", "tree", variants=TENDRES, styles=["scandinave"], tags=["jardin", "arbre", "bouleau", "cépée", "écorce blanche", "léger", "grand"], budget=9000)
def arbre_bouleau(k):
    h, rng, ton = Houppe(k, (0, 0, 4.2)), k.rng, nuance(k, 0.12)
    for i, (cap, haut) in enumerate(((80, 6.85), (205, 6.1), (322, 5.5))):
        c, s = math.cos(math.radians(cap)), math.sin(math.radians(cap))
        axe = smooth_path([(0.1 * c, 0.1 * s, 0), (0.17 * c, 0.17 * s, 0.9), (0.34 * c, 0.34 * s, 2.6), (0.5 * c + 0.05, 0.5 * s, 4.4), (0.62 * c, 0.62 * s, haut - 0.25)], 0.24)
        m = len(axe) - 1
        k.tube(axe, [(0.066 - 0.056 * (j / m) ** 0.9) * (1 + 0.35 * math.exp(-p.z / 0.12)) for j, p in enumerate(axe)], "lib_birch", seg=9)
        for b in range(13):                                  # branches fines, montantes puis pleureuses, dehors plutôt que vers les voisins
            t = 0.3 + 0.7 * (b + 0.3) / 13
            p, a = axe[int(t * m)], OR * b + i
            d = (Vector((math.cos(a), math.sin(a), 0)) + Vector((c, s, 0)) * 0.55).normalized()
            long = (1.22 - 0.85 * ((t - 0.3) / 0.7) ** 1.3) * rng.uniform(0.85, 1.1)
            ligne = [p, p + d * long * 0.45 + HAUT * long * 0.36, p + d * long * 0.85 + HAUT * long * 0.3, p + d * long * 1.05 - HAUT * long * 0.12]
            k.tube(ligne, [0.012, 0.009, 0.006, 0.003], "lib_bark", seg=3, color="#8d7a6c")
            ligne = smooth_path(ligne, 0.05)
            for j in range(int(64 + 128 * long)):            # feuilles pendues sous la branche, en petits rideaux
                u = rng.random() ** 0.75
                q = ligne[int((0.18 + 0.82 * u) * (len(ligne) - 1))] + Vector((rng.gauss(0, 0.1), rng.gauss(0, 0.1), 0.05 - abs(rng.gauss(0, 0.2))))
                n0 = (q - Vector((0.45 * c, 0.45 * s, q.z - 0.25))).normalized()
                creux = 0.55 + 0.45 * min(1, (q - p).length / (0.75 * long))
                h.ecaille(q, n0, 0.125, 0.1, tuple(x * creux for x in ton(n0)), DELTA, ouvre=(-25, 45), vent=0.6)
    h.poser("tint_leaf", 0.008)


@piece("arbre_fruitier", "Arbre fruitier", "outdoor", "tree", variants=[("pomme", "Pommes rouges", "#c2402f"), ("jaune", "Pommes jaunes", "#dcbc4c"), ("abricot", "Abricots", "#e59a4d"), ("prune", "Prunes", "#694a7c")],
       tags=["jardin", "verger", "arbre", "pommier", "fruits", "potager"], budget=8500)
def arbre_fruitier(k):
    h = Houppe(k, (0, 0, 2.15))
    h.ramure([(1.3, 0.8), (1.7, 1.3), (2.25, 1.5), (2.8, 1.15), (3.1, 0.5)], 15, 0.47)
    tronc = [(0, 0, 0), (0.03, 0.01, 0.45), (-0.02, 0.02, 0.95), (0.02, 0, 1.5), (0.0, 0.0, 2.3)]
    bois(k, tronc, 0.075, 0.03, 9, evase=0.5, noeuds=0.016)
    charpente(k, tronc[1:], h.touffes[::2], (0.3, 0.95), 0.034, 0.012, 5)
    h.coeur(0.56, 0.05, 1)
    h.feuiller(2850, 0.16, 0.086, nuance(k, 0.13, couleur="#7ea458"), rentre=0.34, fond=0.42)
    h.poser("lib_foliage", 0.005)
    for i, d in h.sites(110, -0.75)[::3]:                    # fruits à la peau du feuillage, sous les feuilles
        r = k.rng.uniform(0.038, 0.046)
        g = k.lathe([(0, 0), (r * 0.62, r * 0.12), (r, r * 0.82), (r * 0.86, r * 1.4), (r * 0.3, r * 1.72), (0, r * 1.58)], h.peau(i, d) - HAUT * r * 1.6, "tint_wax", 8)
        q = k.rng.uniform(0.75, 1)
        k.paint(g, lambda x, y, z: (min(1, q * (1.05 + 2 * x)), q * (0.92 + 4 * x), q * 0.9))


@piece("arbre_pin", "Pin", "outdoor", "tree", variants=[("vert", "Vert", "#7a9c5f"), ("bleu", "Bleuté", "#8daaa4"), ("dore", "Vert doré", "#a9b45c")],
       tags=["jardin", "arbre", "pin", "conifère", "persistant", "aiguilles", "grand"], budget=9000)
def arbre_pin(k):
    h, rng, ton = Houppe(k, (0, 0, 3.0)), k.rng, nuance(k, 0.12, 0.08)
    tronc = smooth_path([(0, 0, 0), (0.02, 0.02, 1.4), (-0.03, 0.0, 3.2), (0.02, -0.02, 4.9), (0, 0, 5.85)], 0.25)
    m = len(tronc) - 1
    k.rumple(k.tube(tronc, [(0.105 - 0.093 * j / m) * (1 + 0.45 * math.exp(-p.z / 0.14)) for j, p in enumerate(tronc)], "lib_bark", seg=9), 0.014, 0.2)

    def rameau(a, b, n, gros):
        """Bout de branche garni de n plumeaux d'aiguilles."""
        k.tube([a, a.lerp(b, 0.5) - HAUT * 0.04 * (b - a).length, b], [gros, gros * 0.7, gros * 0.4], "lib_bark", seg=4)
        axe = (b - a).normalized()
        for j in range(n):
            t = 0.22 + 0.78 * (j + 0.6) / n
            p = a.lerp(b, t) + hasard(rng) * 0.035
            n0 = (Vector((p.x, p.y, 0)).normalized() * 0.55 + HAUT * 0.75).normalized()
            u = (axe + HAUT * 0.55 + hasard(rng) * 0.35).normalized()
            q = 0.5 + 0.5 * min(1, Vector((p.x, p.y, 0)).length / (0.75 * portee))
            pied = h.point(p, n0, tuple(0.5 * q * x for x in ton(n0)))
            s, a0 = u.orthogonal().normalized(), rng.uniform(0, math.tau)
            w = u.cross(s)
            for i in range(7):                               # aiguilles par paquets, en étoile vers l'avant
                g, o = a0 + math.tau * (i + rng.uniform(-0.3, 0.3)) / 7, math.radians(rng.uniform(28, 74))
                d = u * math.cos(o) + (s * math.cos(g) + w * math.sin(g)) * math.sin(o)
                cote = d.cross(n0 + hasard(rng) * 0.2).normalized() * 0.026
                long, c = rng.uniform(0.17, 0.25), tuple(q * x for x in ton(n0))
                x, y = h.point(p + d * long * 0.8 - cote, n0, c), h.point(p + d * long + cote, n0, c)
                h.bm.faces.new((pied, x, y))

    for e in range(10):
        z = 1.05 + 4.55 * e / 9
        portee = 1.72 * (1 - e / 9.6) ** 0.85 + 0.16
        for b in range(5 if e < 8 else 4):
            a = math.tau * b / (5 if e < 8 else 4) + e * 1.13 + rng.uniform(-0.2, 0.2)
            long, d = portee * rng.uniform(0.82, 1.1), Vector((math.cos(a), math.sin(a), 0))
            p = Vector((0, 0, z + rng.uniform(-0.1, 0.1)))
            bout = p + d * long + HAUT * long * (0.1 + 0.05 * e)
            rameau(p, bout, max(4, round(9.5 * long)), 0.022 - 0.0012 * e)
            for s in (-1, 1) if long > 0.7 else ():
                g = a + s * 0.62
                q = p.lerp(bout, 0.5)
                rameau(q, q + Vector((math.cos(g), math.sin(g), 0.2)) * long * 0.42, max(3, round(3.4 * long)), 0.011)
    portee = 0.3
    rameau(tronc[-1] - HAUT * 0.3, tronc[-1] + HAUT * 0.05, 6, 0.01)
    h.poser("tint_leaf", 0.006)


@piece("arbre_olivier", "Olivier", "outdoor", "tree", variants=[("argent", "Vert argenté", "#adb996"), ("olive", "Vert olive", "#939f68"), ("gris", "Gris bleuté", "#a3b0a8")], styles=["classique"],
       tags=["jardin", "arbre", "olivier", "méditerranée", "persistant", "terrasse"], budget=9000)
def arbre_olivier(k):
    h = Houppe(k, (0, 0, 2.15))
    h.ramure([(1.35, 0.8), (1.75, 1.25), (2.25, 1.42), (2.7, 1.12), (3.0, 0.5)], 15, 0.45, plat=0.8)
    pieds = [(0, 0, 0), (0.05, 0.02, 0.35), (-0.05, 0.05, 0.75), (0.04, 0.0, 1.05)]
    bois(k, pieds, 0.15, 0.1, 11, pas=0.1, evase=0.5, noeuds=0.06)
    for i, (c, _) in enumerate(sorted(h.touffes, key=lambda t: t[0].z)[1::2]):      # charpentières tordues
        a = Vector((0.03, 0.02, 0.72 + 0.05 * i))
        g = a.lerp(c, 0.5) + Vector((0.09 * math.sin(3 * i), 0.09 * math.cos(2 * i), -0.05))
        bois(k, [a, a.lerp(g, 0.5) + HAUT * 0.06, g, a.lerp(c, 0.95)], 0.055 - 0.004 * i, 0.014, 6, pas=0.2, noeuds=0.012)
    h.coeur(0.56, 0.17, 1)
    ton, rng = nuance(k, 0.12, 0.05), k.rng
    h.feuiller(6500, 0.15, 0.043, lambda d: tuple(x * rng.choice((0.72, 0.8, 0.88, 1.12)) for x in ton(d)), DELTA, rentre=0.34, fond=0.45, ouvre=(-15, 60), pend=0.4, vent=0.7)
    h.poser("tint_leaf_olive", 0.005)


# --------------------------------------------------------------------------- haies et buis

def haie(k, w, d, h, n, long, large, ton, rond=0.06, houle=0.02, maille=0.26, forme=LOSANGE, mat="tint_leaf"):
    """Haie taillée au carré, alignable par les bouts : un bloc sombre, des feuilles sur les cinq faces visibles. rond = arrondi des arêtes
    du dessus ; houle = irrégularité de la taille."""
    hp, rng, X, Y = Houppe(k, (0, 0, h / 2)), k.rng, Vector((1, 0, 0)), Vector((0, 1, 0))
    faces = ((Vector((-w / 2, -d / 2, 0)), X, HAUT, -Y, w, h), (Vector((w / 2, d / 2, 0)), -X, HAUT, Y, w, h), (Vector((-w / 2, -d / 2, h)), X, Y, HAUT, w, d),
             (Vector((-w / 2, d / 2, 0)), -Y, HAUT, -X, d, h), (Vector((w / 2, -d / 2, 0)), Y, HAUT, X, d, h))
    aire = sum(f[4] * f[5] for f in faces)

    def sur(f, a, b, creux):
        """Point et normale de la face à (a, b), enfoncé de creux : arêtes du dessus arrondies, taille ondulée."""
        p, n0 = f[0] + f[1] * a + f[2] * b, f[3].copy()
        y0, z0 = d / 2 - rond, h - rond
        if abs(p.y) > y0 and p.z > z0:
            c = Vector((p.x, math.copysign(y0, p.y), z0))
            v = Vector((0, p.y - c.y, p.z - c.z)).normalized()
            p, n0 = c + v * rond, (v if abs(f[3].x) < 0.5 else n0)
        return p + n0 * (houle * noise.noise(p * 2.6 + hp.graine) - creux), n0

    for f in faces:
        nu, nv = max(1, round(f[4] / maille)), max(1, round(f[5] / maille))
        grille = []
        for j in range(nv + 1):
            for i in range(nu + 1):
                p, n0 = sur(f, f[4] * i / nu, f[5] * j / nv, rng.uniform(0.035, 0.06))
                q = rng.uniform(0.14, 0.4)
                grille.append(hp.point(p, n0, (q, q, 0.9 * q)))
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i
                hp.bm.faces.new((grille[a], grille[a + 1], grille[a + nu + 2], grille[a + nu + 1]))
        m = n * f[4] * f[5] / aire
        nu = max(2, round(math.sqrt(m * f[4] / f[5])))
        nv = max(2, round(m / nu))
        for j in range(nv):
            for i in range(nu):
                prof = rng.random()
                p, n0 = sur(f, f[4] * (i + 0.5 + rng.uniform(-0.45, 0.45)) / nu, f[5] * (j + 0.5 + rng.uniform(-0.45, 0.45)) / nv, 0.045 * prof)
                q = (1 - 0.5 * prof) * (0.72 + 0.28 * min(1, p.z / (0.35 * h)))      # le pied reste dans l'ombre
                hp.ecaille(p, n0, long, large, tuple(q * x for x in ton(n0)), forme, ouvre=(4, 46), pend=0.7)
    for v in hp.bm.verts:                                     # bouts nets : la suivante se colle sans trou ni recouvrement
        v.co.x, v.co.z = max(-w / 2, min(w / 2, v.co.x)), max(0, v.co.z)
    return hp.poser(mat, 0.004)


@piece("haie_200", "Haie taillée", "outdoor", "hedge", variants=HAIES, tags=["jardin", "haie", "clôture", "brise-vue", "alignable"], budget=3000)
def haie_200(k):
    haie(k, 2.0, 0.6, 1.6, 1340, 0.135, 0.088, nuance(k, 0.14))


@piece("haie_basse_100", "Bordure de buis", "outdoor", "hedge", variants=BUIS, styles=["classique"], tags=["jardin", "haie", "bordure", "buis", "allée", "alignable"], budget=3000)
def haie_basse_100(k):
    haie(k, 1.0, 0.36, 0.45, 1330, 0.058, 0.044, nuance(k, 0.14), rond=0.05, houle=0.012, maille=0.12)


@piece("buis_boule", "Boule de buis", "outdoor", "hedge", variants=BUIS, styles=["classique"], tags=["jardin", "buis", "boule", "topiaire", "entrée", "allée"], budget=4000)
def buis_boule(k):
    h = Houppe(k, (0, 0, 0.27), 0.05)
    h.touffe((0, 0, 0.29), (0.3, 0.3, 0.29))
    h.coeur(0.9, 0.26, 3)
    h.feuiller(1700, 0.056, 0.042, nuance(k, 0.14, haut=0.14), rentre=0.09, bas=-0.92, fond=0.5, ouvre=(4, 48), pend=0.6)
    h.poser("tint_leaf", 0.002)


# --------------------------------------------------------------------------- fleurs et herbes

@piece("hortensia", "Hortensia", "outdoor", "hedge", variants=[("rose", "Rose", "#dd9aa9"), ("bleu", "Bleu", "#92a7d8"), ("blanc", "Blanc", "#f2eee2"), ("vert", "Vert anis", "#c3d09a")], styles=["classique"],
       tags=["jardin", "fleurs", "massif", "hortensia", "buisson", "ombre"], budget=6000)
def hortensia(k):
    h, rng = Houppe(k, (0, 0, 0.3)), k.rng
    for i in range(6):
        a = math.tau * i / 6 + 0.3
        h.touffe((0.21 * math.cos(a), 0.21 * math.sin(a), 0.31 + 0.03 * math.sin(2 * i)), (0.25, 0.25, 0.27))
    h.touffe((0, 0, 0.44), (0.3, 0.3, 0.27))
    h.coeur(0.72, 0.06, 1)
    h.feuiller(270, 0.17, 0.115, nuance(k, 0.14, couleur="#7fa556"), OVALE, rentre=0.2, bas=-0.7, fond=0.5, ouvre=(5, 48), pend=0.8, vent=0.5)
    h.poser("lib_foliage", 0.002)
    f = Houppe(k, (0, 0, 0.3))
    for i, d in h.sites(46, -0.12)[::3]:                      # têtes rondes, faites de petites fleurs à quatre pétales
        c, r = h.peau(i, d) + d * 0.035, rng.uniform(0.07, 0.092)
        f.touffes.append((c, Vector((r, r, r * 0.86))))
    f.coeur(0.8, 0.6, 2)
    for t, (c, r) in enumerate(f.touffes):
        g = rng.uniform(0.86, 1)
        for j in range(46):
            z = 1 - 1.62 * (j + 0.5) / 46
            s, a = math.sqrt(1 - z * z), OR * j
            d = Vector((s * math.cos(a), s * math.sin(a), z))
            q = g * rng.uniform(0.82, 1)
            f.corolle(c + d * r.x * 0.93, (d + hasard(rng) * 0.2).normalized(), 0.021, 4, (q, q * rng.uniform(0.94, 1), q), 0.5, 0.2, DELTA)
    f.poser("tint_petal", 0.001)


@piece("lavande", "Lavande", "outdoor", "hedge", variants=[("lavande", "Lavande", "#9a86c8"), ("violet", "Violet", "#74579f"), ("rose", "Rose pâle", "#d3a3bd")], styles=["classique"],
       tags=["jardin", "fleurs", "lavande", "méditerranée", "massif", "bordure", "terrasse"], budget=4500)
def lavande(k):
    h, f, rng = Houppe(k, (0, 0, 0.1)), Houppe(k, (0, 0, 0.1)), k.rng
    gris = nuance(k, 0.14, 0.08, couleur="#a9b594")
    h.gerbe((0, 0, 0), 330, 0.27, 0.27, 0.012, gris, base=0.13, segs=2, chute=0.12)
    tiges = []
    for i in range(78):
        t, a = math.sqrt((i + 0.5) / 78), OR * i
        d = Vector((math.cos(a), math.sin(a), 0))
        haut = rng.uniform(0.42, 0.52) * (1 - 0.16 * t)
        p0, p1 = d * 0.11 * t + HAUT * 0.08, d * (0.32 * t + rng.uniform(-0.02, 0.02)) + HAUT * haut
        axe = (p1 - p0).normalized()
        tiges.append([p0, p0.lerp(p1, 0.55) - d * 0.02 * t, p1])
        u = axe.orthogonal().normalized()
        v, q = axe.cross(u), rng.uniform(0.78, 1)
        for e, (s, r) in enumerate(((-0.03, 0.007), (0.0, 0.0095), (0.026, 0.0085), (0.05, 0.006))):      # épi : quatre verticilles
            c, g = p1 + axe * s, 0.4 * e + a
            bas, haut_ = f.point(c - axe * 0.014, d, (0.55 * q, 0.5 * q, 0.6 * q)), f.point(c + axe * 0.017, HAUT, (q, q, q))
            tour = [f.point(c + (u * math.cos(g + math.tau * j / 5) + v * math.sin(g + math.tau * j / 5)) * r, (u * math.cos(g + math.tau * j / 5) + v * math.sin(g + math.tau * j / 5) + HAUT * 0.3).normalized(), (0.85 * q, 0.82 * q, 0.88 * q)) for j in range(5)]
            for j in range(5):
                f.bm.faces.new((tour[j], tour[(j + 1) % 5], haut_))
                f.bm.faces.new((tour[(j + 1) % 5], tour[j], bas))
    h.poser("lib_foliage", 0.002)
    f.poser("tint_petal", 0.001)
    k.strands(tiges, (0.0022, 0.0014), "lib_foliage", 3, color="#96a67e")


@piece("graminees", "Graminées", "outdoor", "hedge", variants=[("vert", "Vert", "#a3b872"), ("blond", "Blond", "#dcc48a"), ("rouge", "Rouge", "#a9553f")], styles=["scandinave"],
       tags=["jardin", "graminées", "herbes hautes", "massif", "naturel", "terrasse", "plumeaux"], budget=5000)
def graminees(k):
    h, rng, ton = Houppe(k, (0, 0, 0.2)), k.rng, nuance(k, 0.14, 0.1)
    h.gerbe((0, 0, 0), 330, 0.72, 0.5, 0.013, ton, base=0.12, segs=4, chute=0.42)
    h.poser("tint_leaf", 0.002)
    f, tiges, creme = Houppe(k, (0, 0, 0.6)), [], nuance(k, 0.12, 0.05, couleur="#eadcbc")
    for i in range(17):                                       # plumeaux souples au-dessus du feuillage
        t, a = math.sqrt((i + 0.5) / 17), OR * i + 0.4
        d, haut = Vector((math.cos(a), math.sin(a), 0)), rng.uniform(0.86, 1.02) * (1 - 0.14 * t)
        ligne = smooth_path([d * 0.05 * t, d * 0.12 * t + HAUT * 0.5 * haut, d * 0.3 * t + HAUT * 0.86 * haut, d * 0.46 * t + HAUT * haut], 0.04)
        tiges.append(ligne[::3] + [ligne[-1]])
        fin = ligne[-7:]
        for j in range(46):
            u = j / 45
            x = u * (len(fin) - 1)
            p = fin[int(min(x, len(fin) - 2))].lerp(fin[int(min(x, len(fin) - 2)) + 1], x - int(min(x, len(fin) - 2)))
            sens = ((fin[-1] - fin[0]).normalized() + hasard(rng) * 0.42).normalized()
            long = 0.055 * (0.55 + 0.45 * math.sin(math.pi * min(1, 0.15 + 0.9 * u)))
            cote = sens.cross(hasard(rng)).normalized() * 0.0045
            f.face((p - cote, p + cote, p + sens * long), (d * 0.4 + HAUT).normalized(), creme(HAUT))
    f.poser("lib_foliage", 0.001)
    k.strands(tiges, (0.0022, 0.0012), "lib_foliage", 3, color="#cdbd8c")


@piece("massif_fleurs_150", "Massif de fleurs", "outdoor", "hedge", variants=[("rose", "Rose", "#d987a3"), ("blanc", "Blanc", "#f5f0e4"), ("jaune", "Jaune", "#eac14c"), ("corail", "Corail", "#e07a58")],
       tags=["jardin", "fleurs", "massif", "plate-bande", "bordure", "coloré"], budget=6000)
def massif_fleurs_150(k):
    rng, w, d = k.rng, 1.5, 0.55
    contour = [(w / 2 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), d / 2 * math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a))) for a in (math.tau * i / 32 for i in range(32))]
    terre = k.loft([[(x * s, y * s, z) for x, y in contour] for s, z in ((1, 0), (0.985, 0.022), (0.86, 0.045), (0.5, 0.056), (0.15, 0.058))], "lib_soil", caps=(False, True), soft=True)
    k.rumple(terre, 0.012, 0.09)
    h, f = Houppe(k, (0, 0, 0.1)), Houppe(k, (0, 0, 0.1))
    vert, gris, violet = nuance(k, 0.14, couleur="#83a45a"), nuance(k, 0.12, 0.06, couleur="#aab798"), nuance(k, 0.13, 0.05, couleur="#8872b4")
    for x in (-0.56, -0.02, 0.5):                             # sauges violettes au fond
        c = Vector((x, 0.13, 0.05))
        h.gerbe(c, 46, 0.24, 0.17, 0.026, vert, base=0.07, segs=2, chute=0.3)
        for i in range(12):
            a, t = OR * i, math.sqrt((i + 0.5) / 12)
            pied, bout = c + Vector((math.cos(a), math.sin(a), 0)) * 0.05 * t, c + Vector((0.13 * t * math.cos(a), 0.11 * t * math.sin(a), rng.uniform(0.44, 0.58)))
            axe = (bout - pied).normalized()
            h.brin(pied, a, (bout - pied).z * 0.62, 0.05 * t, 0.007, vert(HAUT), segs=1, chute=0)
            for j in range(20):
                u, g = 0.36 + 0.64 * j / 19, OR * j
                e = Vector((math.cos(g), math.sin(g), 0.35)).normalized()
                h.feuille(pied.lerp(bout, u), e, (HAUT - e * e.z).normalized(), 0.03 * (1.25 - 0.8 * (u - 0.36) / 0.64), 0.016, violet(HAUT), (e + HAUT * 0.4).normalized(), DELTA)
    for i in range(27):                                       # échinacées au milieu : la couleur du coloris
        x, y = -0.66 + 1.32 * (i + 0.5) / 27 + rng.uniform(-0.03, 0.03), rng.uniform(-0.1, 0.07)
        haut, a = rng.uniform(0.25, 0.4) + 0.4 * (y + 0.1), rng.uniform(0, math.tau)
        pied, bout = Vector((x, y, 0.045)), Vector((x + 0.03 * math.cos(a), y + 0.03 * math.sin(a) - 0.015, haut))
        k.tube([pied, bout], 0.0024, "lib_foliage", seg=3, color="#7f9a58")
        face = (HAUT + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.65, 0.05), 0))).normalized()
        q = rng.uniform(0.86, 1)
        f.corolle(bout, face, rng.uniform(0.036, 0.045), 10, (q, q, q), 0.5, rng.uniform(-0.3, 0.12))
        h.corolle(bout + face * 0.004, face, 0.013, 6, linear("#8a4a24"), 0.95, 0.75, DELTA)
        for j in range(3):
            h.brin(pied, a + 2.1 * j, 0.13, 0.09, 0.03, vert(HAUT), segs=2, chute=0.4)
    for i in range(9):                                        # coussins gris et petites fleurs claires devant
        c = Vector((-0.64 + 0.16 * i, -0.19 + 0.02 * math.sin(4 * i), 0.03))
        h.touffes.append((c, Vector((0.095, 0.07, 0.075 + 0.01 * math.sin(5 * i)))))
    for i, e in h.sites(330, -0.05):
        p, n0 = h.peau(i, e), h.touffes[i][0]
        lum = (p - n0).normalized()
        h.ecaille(p, lum, 0.032, 0.02, gris(e), DELTA, ouvre=(20, 70), pend=-0.4)
        if (i + int(40 * e.x)) % 3 == 0 and e.z > 0.25:
            h.corolle(p + lum * 0.014, lum, 0.011, 4, (0.95, 0.92, 0.8), 0.7, 0.15, DELTA)
    h.poser("lib_foliage", 0.001)
    f.poser("tint_petal", 0.001)


@piece("touffe_herbe", "Touffe d'herbe", "outdoor", "hedge", variants=[("vert", "Vert", "#86a94f"), ("tendre", "Vert tendre", "#a9c36a"), ("seche", "Herbe sèche", "#cbb779")],
       tags=["jardin", "herbe", "pelouse", "prairie", "naturel"], budget=300)
def touffe_herbe(k):
    h = Houppe(k, (0, 0, 0.05))
    h.gerbe((0, 0, 0), 98, 0.25, 0.17, 0.0125, nuance(k, 0.16, 0.12), base=0.085, segs=2, chute=0.25)
    h.poser("tint_leaf", 0.002)
