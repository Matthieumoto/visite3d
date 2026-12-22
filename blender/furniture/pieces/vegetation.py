"""Végétation du jardin : arbres, haies taillées, buissons, fleurs et herbes, à planter autour de la maison.

Un feuillage, ce sont des touffes irrégulières (touffe, ramure), un fond plein habillé de feuilles serrées (masse pour un arbre, coeur pour un
buisson ; matière « leaves ») et, par-dessus, des feuilles en relief d'un à quatre triangles (feuiller) : des feuilles de près, une masse pleine
d'ombres de loin. Chaque feuille garde la normale de la touffe qui la porte (k.halo) : la houppe s'éclaire comme un volume, un côté au soleil, un
côté à l'ombre. La couleur du coloris se met sur le feuillage (ou sur les fleurs, les fruits) ; nuances et ombres sont dans les sommets.

Ces matières ont deux faces et le moteur retourne la normale au dos : une facette vue par l'envers s'éclaire par en dessous et paraît noire.
Chaque facette est donc tournée du côté d'où on la voit.
"""
import math
from functools import lru_cache

import bmesh
from mathutils import Vector, noise

from kit import LIB, linear, piece, smooth_path
from pieces.feuillage_textures import MODELE, TUILE
from pieces.plantes import OR

ERABLES = [("vert", "Vert", "#7ba851"), ("dore", "Doré d'automne", "#e2ae44"), ("rouge", "Rouge d'automne", "#c4583a"), ("pourpre", "Pourpre", "#87434b")]
TENDRES = [("tendre", "Vert tendre", "#9dbd62"), ("vert", "Vert", "#74a04f"), ("dore", "Doré d'automne", "#e3b843")]
HAIES = [("vert", "Vert", "#7faa55"), ("fonce", "Vert foncé", "#5f8c52"), ("rouge", "Rouge photinia", "#c0644a"), ("cuivre", "Hêtre cuivré", "#bd884f")]
BUIS = [("vert", "Vert", "#82a956"), ("fonce", "Vert foncé", "#5c864c"), ("argent", "Gris argenté", "#b0bca2")]

# Forme d'une feuille : contour (a, b) en part de la longueur et de la largeur, triangles, puis ce qu'elle couvre de la feuille entière de
# l'image (début, part de la longueur, part de la largeur).
LOSANGE = (((0, 0), (0.44, -0.5), (1, 0), (0.44, 0.5)), ((0, 1, 2), (0, 2, 3)), (0.02, 0.96, 0.92))
DELTA = (((0, -0.5), (1, 0), (0, 0.5)), ((0, 1, 2),), (0.2, 0.78, 0.7))
TRILOBEE = (((0, 0), (0.55, -0.55), (0.5, -0.2), (1, 0), (0.5, 0.2), (0.55, 0.55)), ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)), (0.04, 0.92, 0.72))
AMANDE = (((0, 0), (0.28, -0.46), (0.68, -0.4), (1, 0), (0.68, 0.4), (0.28, 0.46)), ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)), (0.02, 0.96, 0.92))
OVALE = (((0, 0), (0.2, -0.36), (0.52, -0.5), (0.82, -0.28), (1, 0), (0.82, 0.28), (0.52, 0.5), (0.2, 0.36)),
         ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5), (0, 5, 6), (0, 6, 7)), (0.02, 0.96, 0.9))
HAUT = Vector((0, 0, 1))


# --------------------------------------------------------------------------- feuillages et bois

def largeur(profil, z):
    """Rayon d'une silhouette [(hauteur, rayon), …] à la hauteur z."""
    return next(a + (b - a) * (z - u) / (v - u) for (u, a), (v, b) in zip(profil, profil[1:]) if z <= v + 1e-6)


def hasard(rng):
    """Vecteur tiré dans toutes les directions."""
    return Vector([rng.gauss(0, 1) for _ in range(3)])


@lru_cache(None)
def habit(forme):
    """Place du contour d'une feuille sur la feuille entière de l'image (m)."""
    (u, v, l, w), cote = MODELE, TUILE["leaves"]
    contour, _, (debut, long, large) = forme
    return tuple((cote * (u + l * (debut + long * a)), cote * (v + w * large * b)) for a, b in contour)


class Houppe:
    """Feuillage d'un arbre ou d'un buisson. touffe() pose les volumes, masse() ou coeur() leur fond, feuiller() les feuilles, poser() la pièce."""

    def __init__(self, k, centre=(0, 0, 0), bosse=0.17):
        self.k, self.centre, self.bosse, self.touffes = k, Vector(centre), bosse, []
        self.bm, self.tons, self.normales, self.uvs = bmesh.new(), [], [], []
        self.bm.loops.layers.uv.new("UVMap")
        self.graine = Vector([k.rng.uniform(-50, 50) for _ in range(3)])

    # ---- volumes
    def touffe(self, c, r):
        """Volume arrondi : centre, rayon(s)."""
        self.touffes.append((Vector(c), Vector(r if hasattr(r, "__len__") else (r, r, r))))

    def ramure(self, profil, n, r, plat=0.86, ecart=0.14, part=0.8):
        """n touffes de rayon r sur une silhouette [(hauteur, rayon), …] du bas vers le haut, en spirale autour du centre."""
        rng, (z0, z1) = self.k.rng, (profil[0][0], profil[-1][0])
        pas = [z0 + (z1 - z0) * (j + 0.5) / 60 for j in range(60)]
        poids = [largeur(profil, z) + 0.35 * r for z in pas]
        for i in range(n):                                   # plus de touffes là où la houppe est large
            cible, j = sum(poids) * (i + 0.5) / n, 0
            while cible > poids[j]:
                cible, j = cible - poids[j], j + 1
            q, a = r * rng.uniform(1 - ecart, 1 + ecart), OR * i + rng.uniform(-0.25, 0.25)
            loin = max(0, largeur(profil, pas[j]) - q * part) * rng.uniform(0.9, 1.1)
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

    def creux(self, p, i):
        """Clarté d'un point selon le vide autour de lui : 0 entre deux touffes, 1 à l'air libre."""
        return min(1, max(0, (self.voisine(p, i) - 0.8) / 0.45))

    # ---- feuilles
    def point(self, p, normale, ton, uv=(0, 0)):
        self.normales.append(normale)
        self.uvs.append(uv)
        self.tons.append(tuple(round(min(1, c) * 40) / 40 for c in ton))
        return self.bm.verts.new(p)

    def face(self, points, normale, ton):
        """Facette posée telle quelle : points dans le sens direct, vus du dessus."""
        self.bm.faces.new([self.point(p, normale, ton) for p in points])

    def feuille(self, p, axe, face, long, large, ton, lum=None, forme=LOSANGE, creux=0.25, pied=0.72):
        """Feuille pliée sur sa nervure : p = attache, axe = vers la pointe, face = dessus ; lum = normale d'éclairage ; pied = ton de l'attache."""
        cote = face.cross(axe)
        bouts = [self.point(p + axe * long * a + cote * large * b + face * creux * large * abs(b), lum or face, tuple(c * (pied + (1 - pied) * min(1, 1.6 * a)) for c in ton), uv)
                 for (a, b), uv in zip(forme[0], habit(forme))]
        for t in forme[1]:
            self.bm.faces.new([bouts[j] for j in t])
        return bouts

    def ecaille(self, p, n0, long, large, ton, forme=LOSANGE, ouvre=(-4, 40), pend=1.0, vent=0.45, roule=20, creux=0.25, eclat=0.13, vers=-HAUT):
        """Feuille couchée sur une surface de normale n0, la pointe plutôt vers le bas (ou `vers`, avec la force pend). ouvre = angle avec la
        surface (degrés) ; vent = désordre des directions ; eclat = désordre de la lumière d'une feuille à l'autre."""
        rng = self.k.rng
        t = vers * pend + hasard(rng) * vent
        t = (t - n0 * t.dot(n0)).normalized()
        o, b, g = math.radians(rng.uniform(*ouvre)), math.radians(rng.gauss(0, roule)), rng.uniform(0.75, 1.2)
        axe, face = t * math.cos(o) + n0 * math.sin(o), n0 * math.cos(o) - t * math.sin(o)
        face = face * math.cos(b) + face.cross(axe) * math.sin(b)
        lum = (n0 + hasard(rng) * eclat + HAUT * 0.12).normalized()
        return self.feuille(p, axe, face, long * g, large * g * rng.uniform(0.85, 1.15), ton, lum, forme, creux)

    def masse(self, profil, part=0.6, ton=0.36, maille=2.4, couleur=None, seg=14, etages=8):
        """Fond d'une houppe entière : la silhouette de ramure() réduite à `part`, bosselée et habillée de feuilles serrées. Voir coeur().
        Rend de quoi y tirer des points au hasard : place, normale."""
        teinte, z0, z1, rng = linear(couleur) if couleur else (1, 1, 1), profil[0][0], profil[-1][0], self.k.rng
        milieu, moyen = Vector((self.centre.x, self.centre.y, (z0 + z1) / 2)), sum(a for _, a in profil) / len(profil)

        def lieu(t, g):
            z = z0 + (z1 - z0) * t
            rond = math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.35
            d = Vector((math.cos(g) * largeur(profil, z) * part * rond, math.sin(g) * largeur(profil, z) * part * rond, (z - milieu.z) * (part + 0.1)))
            return milieu + d * (1 + 0.4 * noise.noise((milieu + d) * 1.1 + self.graine)), d.normalized()

        def pose(t, g):
            p, n0 = lieu(t, g)
            q = ton * rng.uniform(0.85, 1.15) * (0.75 + 0.25 * t)
            return self.point(p, n0, [q * x for x in teinte], (g * moyen * part / maille, p.z / maille))
        rangs = [[pose(j / etages, math.tau * i / seg) for i in range(seg + 1)] for j in range(etages + 1)]
        for bas, haut in zip(rangs, rangs[1:]):
            for i in range(seg):
                self.bm.faces.new((bas[i], bas[i + 1], haut[i + 1], haut[i]))
        for rang, n0 in ((rangs[0][::-1], -HAUT), (rangs[-1], HAUT)):
            c = sum((v.co for v in rang), Vector()) / len(rang)
            pole = self.point(c + n0 * 0.08 * moyen, n0, [ton * x for x in teinte], (0, c.z / maille))
            for a, b in zip(rang, rang[1:]):
                self.bm.faces.new((a, b, pole))
        return lambda: lieu(rng.uniform(0.03, 0.99), rng.uniform(0, math.tau))

    def coeur(self, part=0.76, ton=0.6, sub=2, maille=1.0, couleur=None):
        """Masse au fond du feuillage, sans les faces enfouies, habillée de feuilles serrées. ton = sa clarté ; maille = taille des feuilles
        dessinées (1 = 4 cm) ; couleur = sur une matière blanche."""
        teinte, boule = linear(couleur) if couleur else (1, 1, 1), bmesh.new()
        bmesh.ops.create_icosphere(boule, subdivisions=sub, radius=1)
        for i, (c, _) in enumerate(self.touffes):
            place = {v: c + (self.peau(i, v.co.normalized()) - c) * part for v in boule.verts}
            faits = {}
            for f in boule.faces:
                if all(self.voisine(place[v], i) < 0.8 * part for v in f.verts):
                    continue
                axe = max(range(3), key=lambda a: abs(f.normal[a]))      # dessin projeté à plat, face par face
                for v in f.verts:
                    if (v, axe) not in faits:
                        p = place[v]
                        q = ton * self.k.rng.uniform(0.85, 1.15) * (0.6 + 0.4 * self.creux(p, i))
                        faits[v, axe] = self.point(p, self.dehors(p, i, v.co.normalized()), [q * x for x in teinte], [p[a] / maille for a in range(3) if a != axe])
                self.bm.faces.new([faits[v, axe] for v in f.verts])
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

    def feuiller(self, n, long, large, ton, forme=LOSANGE, rentre=0.24, bas=-0.85, fond=0.6, **pose):
        """n feuilles sur les touffes. rentre = part du rayon où elles s'enfoncent, fond = ton des plus enfoncées ; les creux entre deux touffes
        sont plus sombres. pose = réglages de ecaille()."""
        for i, d in self.sites(n, bas):
            c, prof = self.touffes[i][0], self.k.rng.random()
            p = c + (self.peau(i, d) - c) * (1 - rentre * prof)
            q = (1 - (1 - fond) * prof ** 1.5) * (0.66 + 0.34 * self.creux(p, i))
            self.ecaille(p, self.dehors(p, i, d), long, large, tuple(x * q for x in ton(d)), forme, **pose)

    def tapisser(self, lieu, n, long, large, ton, sombre=0.55, vent=0.5):
        """n feuilles jetées sur le fond (voir masse) : on ne le voit plus nu entre les touffes."""
        for _ in range(n):
            p, n0 = lieu()
            self.ecaille(p, n0, long, large, tuple(sombre * x for x in ton(n0)), DELTA, ouvre=(4, 60), vent=vent, eclat=0.25)

    # ---- herbes et fleurs
    def brin(self, pied, cap, haut, loin, large, ton, segs=3, chute=0.35, bout=None, evase=0.45, dos=52):
        """Brin d'herbe en ruban : monte de `haut`, s'écarte de `loin` dans la direction cap (radians), retombe de `chute` (part de haut).
        evase = part de l'écart prise dès le pied. Un ruban dressé montre son dos, tourné vers dehors ; couché de plus de `dos` degrés, son dessus."""
        dehors, cote = Vector((math.cos(cap), math.sin(cap), 0)), Vector((-math.sin(cap), math.cos(cap), 0))
        pas = [i / segs for i in range(segs + 1)]
        ligne = [Vector(pied) + dehors * loin * (evase * t + (1 - evase) * t ** 1.9) + HAUT * haut * (1 - (1 - t) ** 1.8 - chute * t ** 4) for t in pas]
        prec = None
        for i, (t, p) in enumerate(zip(pas, ligne)):
            sens = ligne[min(i + 1, segs)] - ligne[max(i - 1, 0)]
            couche = min(1, max(0, (math.degrees(math.atan2(sens.dot(dehors), sens.z)) - 25) / 45))
            lum = (dehors * (1 - 0.8 * couche) + HAUT * (0.06 + 0.94 * couche)).normalized()
            q, w = 0.36 + 0.64 * min(1, 1.6 * t) ** 0.8, large / 2 * (1 - t ** 2.2)
            c = tuple(q * ((1 - t) * a + t * b) for a, b in zip(ton, bout or ton))
            rang = [self.point(p, lum, c)] if i == segs else [self.point(p - cote * w, lum, c), self.point(p + cote * w, lum, c)]
            if prec:
                pas_ = p - ligne[i - 1]
                tour = [prec[0], prec[1], *rang[::-1]]        # vu de dehors ; retourné quand le ruban est couché
                self.bm.faces.new(tour if math.degrees(math.atan2(pas_.dot(dehors), pas_.z)) < dos else tour[::-1])
            prec = rang

    def gerbe(self, centre, n, long, large, ton, base=0.05, couche=75, rase=0.25, **brin):
        """n brins longs de `long`, plantés sur un rond de rayon `base` : droits au milieu, penchés de `couche` degrés au bord et plus courts
        (rase = part de longueur perdue)."""
        rng, c = self.k.rng, Vector(centre)
        for i in range(n):
            t, a = math.sqrt((i + 0.5) / n), OR * i
            pied = c + Vector((math.cos(a), math.sin(a), 0)) * base * t
            g, l = math.radians(couche) * min(1, max(0, t + rng.gauss(0, 0.07))), long * rng.uniform(0.74, 1.08) * (1 - rase * t * t)
            self.brin(pied, a + rng.uniform(-0.45, 0.45), l * math.cos(g), l * math.sin(g), large * rng.uniform(0.8, 1.2), ton(HAUT), **brin)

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
        """Crée la pièce. grain = pas (m) où l'on cale les sommets : invisible, et le fichier maigrit d'un quart. Rien ne passe sous le sol."""
        for v in self.bm.verts:
            x, y, z = (round(c / grain) * grain for c in v.co)
            v.co = (x, y, max(0, z))
        o = self.k.add(self.bm, mat, keep_uv=True, soft=True)
        image, uv = "map" in LIB["materials"][mat.partition("_")[2]], o.data.uv_layers[0].data
        for loop, d in zip(o.data.loops, o.data.attributes["tone"].data):
            d.color = (*self.tons[loop.vertex_index], 1)
            if image:
                uv[loop.index].uv = self.uvs[loop.vertex_index]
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
    profil = [(1.95, 1.0), (2.5, 1.85), (3.3, 2.2), (4.2, 1.95), (5.0, 1.3), (5.5, 0.45)]
    h.ramure(profil, 26, 0.6, plat=0.75)
    tronc = [(0, 0, 0), (0.03, 0.02, 0.7), (-0.03, 0.0, 1.5), (0.04, 0.03, 2.4), (0, 0, 3.6)]
    bois(k, tronc, 0.115, 0.05, 10, evase=0.55, noeuds=0.018)
    charpente(k, tronc[1:], h.touffes[::2], (0.24, 0.95), 0.05, 0.018)
    ton, fond = nuance(k, 0.13), h.masse(profil)
    h.tapisser(fond, 900, 0.2, 0.18, ton)
    h.feuiller(1200, 0.2, 0.2, ton, TRILOBEE, rentre=0.2, fond=0.7, ouvre=(0, 48), eclat=0.2)
    h.feuiller(1700, 0.19, 0.17, ton, DELTA, rentre=0.6, fond=0.5, ouvre=(0, 48), eclat=0.2)
    h.poser("tint_leaves", 0.008)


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
    profil = [(1.3, 0.8), (1.7, 1.3), (2.25, 1.5), (2.8, 1.15), (3.1, 0.5)]
    h.ramure(profil, 20, 0.44, plat=0.8)
    tronc = [(0, 0, 0), (0.03, 0.01, 0.45), (-0.02, 0.02, 0.95), (0.02, 0, 1.5), (0.0, 0.0, 2.3)]
    bois(k, tronc, 0.075, 0.03, 9, evase=0.5, noeuds=0.016)
    charpente(k, tronc[1:], h.touffes[::2], (0.3, 0.95), 0.034, 0.012, 5)
    ton, fond = nuance(k, 0.13, couleur="#8ab462"), h.masse(profil, maille=1.7, couleur="#86ad5e")
    h.tapisser(fond, 1000, 0.14, 0.09, ton)
    h.feuiller(1500, 0.14, 0.085, ton, rentre=0.2, fond=0.7, ouvre=(0, 46), eclat=0.2)
    h.feuiller(2200, 0.14, 0.09, ton, DELTA, rentre=0.6, fond=0.45, ouvre=(0, 46), eclat=0.2)
    h.poser("lib_leaves", 0.005)
    for i, d in h.sites(96, -0.75)[::3]:                     # fruits à la peau du feuillage, sous les feuilles
        r = k.rng.uniform(0.038, 0.046)
        g = k.lathe([(0, 0), (r * 0.62, r * 0.12), (r, r * 0.82), (r * 0.86, r * 1.4), (r * 0.3, r * 1.72), (0, r * 1.58)], h.peau(i, d) - HAUT * r * 1.6, "tint_wax", 6)
        q = k.rng.uniform(0.75, 1)
        k.paint(g, lambda x, y, z: (min(1, q * (1.05 + 2 * x)), q * (0.92 + 4 * x), q * 0.9))


@piece("arbre_pin", "Pin", "outdoor", "tree", variants=[("vert", "Vert", "#a5cb80"), ("bleu", "Bleuté", "#aecfc4"), ("dore", "Vert doré", "#d2dc84")],
       tags=["jardin", "arbre", "pin", "conifère", "persistant", "aiguilles", "grand"], budget=9000)
def arbre_pin(k):
    h, rng, ton = Houppe(k), k.rng, nuance(k, 0.12, 0.08)
    bois(k, [(0, 0, 0), (0.02, 0.02, 1.4), (-0.03, 0.0, 3.2), (0.02, -0.02, 4.9), (0, 0, 5.6)], 0.105, 0.014, 8, pas=0.45, evase=0.45, noeuds=0.014)

    def pousse(a, b, r, portee, m=14):
        """Pousse en goupillon, de a à b : un fuseau d'aiguilles serrées et m éventails pointus en spirale, ouverts au pied, serrés vers la pointe."""
        axe, u = (b - a).normalized(), (b - a).orthogonal().normalized()
        v, loin = axe.cross(u), Vector((b.x, b.y, 0))
        ombre = 0.5 + 0.5 * min(1, loin.length / (0.85 * portee))
        ciel = (loin.normalized() if loin.length > 0.05 else HAUT) * 0.4 + HAUT * 0.55
        pied, bout = h.point(a, ciel, (0.4 * ombre,) * 3, (0, 0)), h.point(b, ciel, (ombre,) * 3, ((b - a).length, 0))
        tour = []
        for j in range(3):
            d = u * math.cos(math.tau * j / 3) + v * math.sin(math.tau * j / 3)
            tour.append(h.point(a.lerp(b, 0.35) + d * 0.3 * r, (d * 0.6 + ciel).normalized(), (0.62 * ombre,) * 3, (0.1, 0.12 * j)))
        for j in range(3):
            h.bm.faces.new((pied, tour[(j + 1) % 3], tour[j]))
            h.bm.faces.new((bout, tour[j], tour[(j + 1) % 3]))
        for i in range(m):
            t, d = (i + rng.random()) / m, u * math.cos(OR * i) + v * math.sin(OR * i)
            o = math.radians(68 - 42 * t + rng.uniform(-10, 10))
            sens, p = axe * math.cos(o) + d * math.sin(o), a.lerp(b, t)
            long, demi, cote = r * rng.uniform(0.85, 1.25), rng.uniform(0.018, 0.034), d.cross(axe)
            c, lum, g = tuple(ombre * (0.8 + 0.2 * t) * x for x in ton(d)), (d * 0.55 + ciel).normalized(), 0.12 * (i % 4)
            h.bm.faces.new([h.point(p + sens * x - cote * y, lum, [q * z for z in c], uv)      # mêmes morceaux d'image partout : fichier léger
                            for x, y, q, uv in ((0, demi, 0.7, (0, g + 0.026)), (0, -demi, 0.7, (0, g - 0.026)), (long, 0, 1, (0.17, g)))])

    for e in range(11):
        z, portee = 0.9 + 4.5 * e / 10, 1.6 * (1 - e / 10.8) ** 0.85 + 0.16
        for b in range(6):
            a = math.tau * b / 6 + e * 1.13 + rng.uniform(-0.18, 0.18)
            long, d = portee * rng.uniform(0.84, 1.08), Vector((math.cos(a), math.sin(a), 0))
            p = Vector((0, 0, z + rng.uniform(-0.13, 0.13)))
            bout = p + d * long + HAUT * long * (0.12 + 0.05 * e)
            paires = round(long / 0.42)
            if long > 0.5:
                k.tube([p, p.lerp(bout, 0.5) - HAUT * 0.04 * long, bout], [0.022 - 0.0013 * e, 0.013, 0.005], "lib_bark", seg=3)
            pousse(bout - (bout - p).normalized() * min(0.4, 0.8 * long), bout + (bout - p).normalized() * 0.06, 0.17, portee)
            for q in range(paires):
                noeud = p.lerp(bout, 0.2 + 0.68 * (q + 0.5) / paires)
                for s in (-1, 1):
                    g, taille = a + s * rng.uniform(0.7, 1.0), rng.uniform(0.36, 0.48) * (0.75 + 0.25 * long / 1.8) * (1.1 - 0.35 * q / paires)
                    pousse(noeud, noeud + Vector((math.cos(g), math.sin(g), rng.uniform(0.1, 0.45))) * taille, 0.17, portee)
    pousse(Vector((0, 0, 5.4)), Vector((0, 0, 5.95)), 0.13, 0.05, 30)
    h.poser("tint_needles", 0.008)


@piece("arbre_olivier", "Olivier", "outdoor", "tree", variants=[("argent", "Vert argenté", "#a9c48c"), ("olive", "Vert olive", "#9bb263"), ("gris", "Gris bleuté", "#a3bfb0")], styles=["mediterraneen", "classique"],
       tags=["jardin", "arbre", "olivier", "méditerranée", "persistant", "terrasse"], budget=9000)
def arbre_olivier(k):
    h = Houppe(k, (0, 0, 2.15))
    profil = [(1.35, 0.8), (1.75, 1.25), (2.25, 1.42), (2.7, 1.12), (3.0, 0.5)]
    h.ramure(profil, 19, 0.42, plat=0.8)
    pieds = [(0, 0, 0), (0.05, 0.02, 0.35), (-0.05, 0.05, 0.75), (0.04, 0.0, 1.05)]
    bois(k, pieds, 0.15, 0.1, 11, pas=0.1, evase=0.5, noeuds=0.06)
    for i, (c, _) in enumerate(sorted(h.touffes, key=lambda t: t[0].z)[1::2]):      # charpentières tordues
        a = Vector((0.03, 0.02, 0.72 + 0.05 * i))
        g = a.lerp(c, 0.5) + Vector((0.09 * math.sin(3 * i), 0.09 * math.cos(2 * i), -0.05))
        bois(k, [a, a.lerp(g, 0.5) + HAUT * 0.06, g, a.lerp(c, 0.95)], 0.055 - 0.004 * i, 0.014, 6, pas=0.2, noeuds=0.012)
    gris, rng = nuance(k, 0.12, 0.05), k.rng

    def ton(d):
        return tuple(x * rng.choice((0.76, 0.84, 0.92, 1.1)) for x in gris(d))
    h.tapisser(h.masse(profil, 0.56, 0.42, maille=1.2), 1100, 0.135, 0.042, ton, 0.68, vent=0.7)
    h.feuiller(5300, 0.135, 0.042, ton, DELTA, rentre=0.55, fond=0.6, ouvre=(-10, 62), pend=0.4, vent=0.7, eclat=0.2)
    h.poser("tint_leaves", 0.008)


# --------------------------------------------------------------------------- haies et buis

def haie(k, w, d, h, n, long, large, ton, rond=0.07, houle=0.02, pas=0.25, maille=1.6, forme=AMANDE, mat="tint_leaves"):
    """Haie taillée au carré, alignable par les bouts : un cœur fermé, ondulé, habillé de feuilles serrées, puis n feuilles en relief.
    w, d, h = cotes du cœur (w = largeur exacte) ; rond = arrondi des arêtes du dessus ; houle = irrégularité de la taille ; pas = maille du
    cœur ; maille = taille des feuilles dessinées, avec w / (0,25 × maille) entier. Ondes et dessin se suivent d'une haie à la suivante."""
    hp, rng = Houppe(k, (0, 0, h / 2)), k.rng
    z0, plat = h - rond, d / 2 - rond
    tour = 2 * (z0 + rond * math.pi / 2 + plat)              # du pied avant au pied arrière, en passant par le dessus

    def peau(x, s, creux=0.0):
        """Point et normale à l'abscisse x et à la distance s du pied avant."""
        cote, s = (-1, s) if s <= tour / 2 else (1, tour - s)
        a = min(math.pi / 2, max(0, s - z0) / rond)
        y, z = plat + rond * math.cos(a) - max(0, s - z0 - rond * math.pi / 2), min(s, z0) + rond * math.sin(a)
        n0, q = Vector((0, cote * math.cos(a), math.sin(a))), math.tau * x / w
        onde = noise.noise(Vector((math.cos(q), math.sin(q), 0)) * 2.6 * w / math.tau + Vector((0, 2.6 * cote * y, 2.6 * z)) + hp.graine)
        return Vector((x, cote * y, z)) + n0 * (houle * onde - creux), n0

    def masse(z):
        return rng.uniform(0.5, 0.66) * (0.68 + 0.32 * min(1, z / (0.35 * h)))        # le pied reste dans l'ombre

    def retenir(feuille):
        """Rentre une feuille qui dépasse d'un bout : la haie suivante se colle contre celle-ci."""
        x = [v.co.x for v in feuille]
        glisse = max(0, -w / 2 - min(x)) - max(0, max(x) - w / 2)
        for v in feuille:
            v.co.x += glisse
    nx, nz, ny = round(w / pas), max(1, round(z0 / pas)), 2 * max(1, round(plat / pas))
    arc = rond * math.pi / 2
    montee = [z0 * j / nz for j in range(nz + 1)] + [z0 + arc / 2]
    dessus = [z0 + arc + 2 * plat * j / ny for j in range(ny + 1)]
    pas_s = montee + dessus + [tour - s for s in reversed(montee)]
    peaux = [[peau(-w / 2 + w * i / nx, s) for i in range(nx + 1)] for s in pas_s]
    grille = [[hp.point(p, n0, (masse(p.z),) * 3, (p.x / maille, s / maille)) for p, n0 in rang] for s, rang in zip(pas_s, peaux)]
    for bas, haut in zip(grille, grille[1:]):
        for i in range(nx):
            hp.bm.faces.new((bas[i], bas[i + 1], haut[i + 1], haut[i]))
    m = len(pas_s) - 1
    for e, i in ((-1, 0), (1, nx)):                           # bouts en cuvette : le bord touche la haie voisine, les feuilles restent dedans
        lisiere = [rang[i] for rang in peaux]
        bord = [hp.point(p, n0 + Vector((e, 0, 0)), (masse(p.z),) * 3, (p.y / maille, p.z / maille)) for p, n0 in lisiere]
        fond = [hp.point((e * (w / 2 - 0.04), p.y * 0.84, p.z * 0.95), Vector((e, 0, 0)), (masse(p.z),) * 3, (p.y * 0.84 / maille, p.z * 0.95 / maille)) for p, _ in lisiere]
        faces = [(bord[j], fond[j], fond[j + 1], bord[j + 1]) for j in range(m)] + [(fond[j], fond[m - j], fond[m - j - 1], fond[j + 1]) for j in range(m // 2)]
        for f in faces:
            f = list(dict.fromkeys(f))
            hp.bm.faces.new(f if e > 0 else f[::-1])

    def garnir(ouvert, p, n0, prof):
        q = (1 - 0.4 * prof) * (0.7 + 0.3 * min(1, p.z / (0.35 * h)))
        vers = Vector((0, -math.copysign(n0.z, p.y), n0.z - 1))      # sur le dessus, la pointe va vers le milieu : on voit la face claire
        retenir(hp.ecaille(p, n0, long, large, tuple(q * x for x in ton(n0)), forme, ouvre=ouvert, pend=0.6, eclat=0.25, vers=vers))
    bouts = 2 * h * d
    m = n * w * tour / (w * tour + bouts)
    nx, ns = round(math.sqrt(m * w / tour)), round(math.sqrt(m * tour / w))
    for j in range(ns):
        ouvert = (6, 30 if z0 < tour * (j + 0.5) / ns < tour - z0 else 50)      # moins dressées sur le dessus
        for i in range(nx):
            x, s, prof = w * ((i + rng.uniform(0.05, 0.95)) / nx - 0.5), tour * (j + rng.uniform(0.05, 0.95)) / ns, rng.random()
            garnir(ouvert, *peau(x, s, 0.25 * long * prof), prof)
    m = (n - nx * ns) / 2
    ny, nz = max(2, round(math.sqrt(m * d / h))), max(2, round(math.sqrt(m * h / d)))
    for e in (-1, 1):
        for j in range(nz * ny):
            y, z = 0.9 * d * ((j % ny + rng.uniform(0.1, 0.9)) / ny - 0.5), 0.96 * h * (j // ny + rng.uniform(0.1, 0.9)) / nz
            garnir((0, 24), Vector((e * (w / 2 - 0.045), y, z)), Vector((e, 0, 0)), rng.random())
    return hp.poser(mat, 0.004)


@piece("haie_200", "Haie taillée", "outdoor", "hedge", variants=HAIES, tags=["jardin", "haie", "clôture", "brise-vue", "alignable"], budget=4000)
def haie_200(k):
    haie(k, 2.0, 0.5, 1.58, 760, 0.1, 0.05, nuance(k, 0.14), rond=0.09, houle=0.03)


@piece("haie_400", "Grande haie taillée", "outdoor", "hedge", variants=HAIES, tags=["jardin", "haie", "clôture", "brise-vue", "alignable", "grand"], budget=3500)
def haie_400(k):
    """Pour clore tout un terrain : autant de feuilles que la haie de 2 m, plus larges."""
    haie(k, 4.0, 0.5, 1.58, 660, 0.125, 0.066, nuance(k, 0.14), rond=0.09, houle=0.04, pas=0.45)


@piece("haie_basse_100", "Bordure de buis", "outdoor", "hedge", variants=BUIS, styles=["classique"], tags=["jardin", "haie", "bordure", "buis", "allée", "alignable"], budget=3500)
def haie_basse_100(k):
    haie(k, 1.0, 0.34, 0.41, 1300, 0.046, 0.027, nuance(k, 0.14), rond=0.06, houle=0.016, pas=0.125, maille=0.5, forme=LOSANGE)


@piece("haie_basse_200", "Longue bordure de buis", "outdoor", "hedge", variants=BUIS, styles=["classique"], tags=["jardin", "haie", "bordure", "buis", "allée", "alignable"], budget=3500)
def haie_basse_200(k):
    haie(k, 2.0, 0.34, 0.41, 1050, 0.07, 0.04, nuance(k, 0.14), rond=0.06, houle=0.02, pas=0.22, maille=0.8, forme=LOSANGE)


@piece("buis_boule", "Boule de buis", "outdoor", "hedge", variants=BUIS, styles=["classique"], tags=["jardin", "buis", "boule", "topiaire", "entrée", "allée"], budget=4000)
def buis_boule(k):
    h = Houppe(k, (0, 0, 0.25), 0.05)
    h.touffe((0, 0, 0.25), (0.31, 0.31, 0.3))                 # posée sur un disque de 35 cm : pas de jour au ras du sol
    h.coeur(0.95, 0.6, 3, maille=0.5)
    h.feuiller(1750, 0.046, 0.028, nuance(k, 0.14, haut=0.14), rentre=0.06, bas=-0.95, fond=0.6, ouvre=(6, 52), pend=0.5, eclat=0.3)
    h.poser("tint_leaves", 0.002)


# --------------------------------------------------------------------------- fleurs et herbes

@piece("hortensia", "Hortensia", "outdoor", "hedge", variants=[("rose", "Rose", "#dd9aa9"), ("bleu", "Bleu", "#92a7d8"), ("blanc", "Blanc", "#f2eee2"), ("vert", "Vert anis", "#c3d09a")], styles=["classique"],
       tags=["jardin", "fleurs", "massif", "hortensia", "buisson", "ombre"], budget=6000)
def hortensia(k):
    h, rng = Houppe(k, (0, 0, 0.3)), k.rng
    for i in range(6):
        a = math.tau * i / 6 + 0.3
        h.touffe((0.21 * math.cos(a), 0.21 * math.sin(a), 0.31 + 0.03 * math.sin(2 * i)), (0.25, 0.25, 0.27))
    h.touffe((0, 0, 0.44), (0.3, 0.3, 0.27))
    h.coeur(0.84, 0.55, 2, maille=2, couleur="#7fa85a")
    h.feuiller(300, 0.16, 0.11, nuance(k, 0.14, couleur="#8ab463"), OVALE, rentre=0.16, bas=-0.8, fond=0.6, ouvre=(5, 48), pend=0.8, vent=0.5, eclat=0.25)
    h.poser("lib_leaves", 0.002)
    f = Houppe(k, (0, 0, 0.3))
    for i, d in h.sites(46, -0.12)[::3]:                      # têtes rondes, faites de petites fleurs à quatre pétales
        c, r = h.peau(i, d) + d * 0.035, rng.uniform(0.07, 0.092)
        f.touffe(c, (r, r, r * 0.86))
    f.coeur(0.88, 0.55, 2)
    for c, r in f.touffes:
        g = rng.uniform(0.86, 1)
        for j in range(38):
            z = 1 - 1.62 * (j + 0.5) / 38
            s, a = math.sqrt(1 - z * z), OR * j
            d = Vector((s * math.cos(a), s * math.sin(a), z))
            q = g * rng.uniform(0.7, 1)
            f.corolle(c + d * r.x * 0.93, (d + hasard(rng) * 0.2).normalized(), 0.021, 4, (q, q * rng.uniform(0.94, 1), q), 0.5, 0.2, DELTA)
    f.poser("tint_petal", 0.001)


@piece("lavande", "Lavande", "outdoor", "hedge", variants=[("lavande", "Lavande", "#9a86c8"), ("violet", "Violet", "#74579f"), ("rose", "Rose pâle", "#d3a3bd")], styles=["mediterraneen", "jardin", "classique"],
       tags=["jardin", "fleurs", "lavande", "méditerranée", "massif", "bordure", "terrasse"], budget=4500)
def lavande(k):
    h, f, rng = Houppe(k, (0, 0, 0.1)), Houppe(k, (0, 0, 0.1)), k.rng
    gris = nuance(k, 0.14, 0.08, couleur="#a9b594")
    h.gerbe((0, 0, 0), 330, 0.33, 0.012, gris, base=0.07, couche=84, segs=2, chute=0.1, evase=0.7)
    tiges = []
    for i in range(76):
        t, a = math.sqrt((i + 0.5) / 76), OR * i
        d = Vector((math.cos(a), math.sin(a), 0))
        haut = rng.uniform(0.42, 0.52) * (1 - 0.16 * t)
        p0, p1 = d * 0.11 * t + HAUT * 0.08, d * (0.32 * t + rng.uniform(-0.02, 0.02)) + HAUT * haut
        axe = (p1 - p0).normalized()
        tiges.append([p0, p0.lerp(p1, 0.55) - d * 0.02 * t, p1])
        u = axe.orthogonal().normalized()
        v, q = axe.cross(u), rng.uniform(0.78, 1)
        for e, (s, r) in enumerate(((-0.03, 0.0075), (0.0, 0.0105), (0.026, 0.009), (0.05, 0.006))):      # épi : quatre verticilles
            c, g = p1 + axe * s, 0.4 * e + a
            bas, haut_ = f.point(c - axe * 0.014, d, (0.6 * q, 0.55 * q, 0.65 * q)), f.point(c + axe * 0.017, HAUT, (q, q, q))
            tour = []
            for j in range(4):
                w = u * math.cos(g + math.tau * j / 4) + v * math.sin(g + math.tau * j / 4)
                tour.append(f.point(c + w * r, (w + HAUT * 0.3).normalized(), (0.88 * q, 0.85 * q, 0.9 * q)))
            for j in range(4):
                f.bm.faces.new((tour[j], tour[(j + 1) % 4], haut_))
                f.bm.faces.new((tour[(j + 1) % 4], tour[j], bas))
    h.poser("lib_foliage", 0.002)
    f.poser("tint_petal", 0.001)
    k.strands(tiges, (0.0022, 0.0014), "lib_foliage", 3, color="#96a67e")


@piece("graminees", "Graminées", "outdoor", "hedge", variants=[("vert", "Vert", "#a3b872"), ("blond", "Blond", "#dcc48a"), ("rouge", "Rouge", "#a9553f")], styles=["contemporain", "japandi", "scandinave", "bord-de-mer"],
       tags=["jardin", "graminées", "herbes hautes", "massif", "naturel", "terrasse", "plumeaux"], budget=5000)
def graminees(k):
    h, rng, ton = Houppe(k, (0, 0, 0.2)), k.rng, nuance(k, 0.22, 0.1)
    h.gerbe((0, 0, 0), 340, 0.92, 0.013, ton, base=0.08, couche=70, segs=4, chute=0.42)
    h.poser("tint_leaf", 0.002)
    f, tiges = Houppe(k, (0, 0, 0.6)), []
    for i in range(17):                                       # plumeaux souples au-dessus du feuillage
        t, a = math.sqrt((i + 0.5) / 17), OR * i + 0.4
        d, haut = Vector((math.cos(a), math.sin(a), 0)), rng.uniform(0.86, 1.02) * (1 - 0.14 * t)
        ligne = smooth_path([d * 0.05 * t, d * 0.12 * t + HAUT * 0.5 * haut, d * 0.3 * t + HAUT * 0.86 * haut, d * 0.46 * t + HAUT * haut], 0.04)
        tiges.append(ligne[::3] + [ligne[-1]])
        plumeau(f, ligne[-7:], d, 46, nuance(k, 0.12, 0.05, couleur="#eadcbc"))
    f.poser("lib_foliage", 0.001)
    k.strands(tiges, (0.0022, 0.0012), "lib_foliage", 3, color="#cdbd8c")


def plumeau(f, ligne, dehors, n, ton, long=0.055):
    """Plumeau de graminée : n fines écailles le long du bout de la tige (ligne), ébouriffées vers la pointe."""
    rng, fil = f.k.rng, (ligne[-1] - ligne[0]).normalized()
    for j in range(n):
        u = j / (n - 1)
        x = u * (len(ligne) - 1)
        i = min(int(x), len(ligne) - 2)
        p, sens = ligne[i].lerp(ligne[i + 1], x - i), (fil + hasard(rng) * 0.42).normalized()
        cote = sens.cross(hasard(rng)).normalized() * 0.0045
        f.face((p - cote, p + cote, p + sens * long * (0.55 + 0.45 * math.sin(math.pi * min(1, 0.15 + 0.9 * u)))), (dehors * 0.4 + HAUT).normalized(), ton(HAUT))


def epi(x, bas, bout, r, ton, n=8):
    """Épi fleuri (sauge, véronique) de bas à bout : 3 n fleurons évasés autour de la tige, en désordre, plus petits vers la pointe."""
    axe, rng, pas = (bout - bas).normalized(), x.k.rng, (bout - bas).length / n
    u = axe.orthogonal().normalized()
    v, c = axe.cross(u), ton(HAUT)
    for q in range(3 * n):
        z, a = (q + rng.random()) / (3 * n), 2.1 * q + rng.uniform(-0.3, 0.3)
        o, t = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
        p, g, clair = bas.lerp(bout, z), r * (1.3 - 0.8 * z), rng.uniform(0.7, 1)
        lum, bord = (o + HAUT * 0.4).normalized(), p + o * g + axe * pas * 0.62
        x.bm.faces.new([x.point(e, lum, [f * clair * y for y in c]) for e, f in ((p - axe * pas * 0.3, 0.6), (bord + t * g, 1), (bord - t * g, 1))])


def etoile(x, p, face, r, ton):
    """Toute petite fleur à six branches : deux triangles."""
    u = face.orthogonal().normalized()
    v, a = face.cross(u), x.k.rng.uniform(0, 2)
    for o in (a, a + math.pi):
        x.face([p + (u * math.cos(o + math.tau * j / 3) + v * math.sin(o + math.tau * j / 3)) * r for j in range(3)], face, ton)


@piece("massif_fleurs_150", "Massif de fleurs", "outdoor", "hedge", variants=[("rose", "Rose", "#d987a3"), ("blanc", "Blanc", "#f5f0e4"), ("jaune", "Jaune", "#eac14c"), ("corail", "Corail", "#e07a58")],
       tags=["jardin", "fleurs", "massif", "plate-bande", "bordure", "coloré"], budget=6000)
def massif_fleurs_150(k):
    rng, w, d = k.rng, 1.46, 0.54
    contour = [(w / 2 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), d / 2 * math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a))) for a in (math.tau * i / 32 for i in range(32))]
    terre = k.loft([[(x * s, y * s, z) for x, y in contour] for s, z in ((1, 0), (0.985, 0.022), (0.86, 0.045), (0.15, 0.058))], "lib_soil", caps=(False, True), soft=True)
    k.rumple(terre, 0.012, 0.09)
    vert, gris, violet = nuance(k, 0.14, couleur="#8db463"), nuance(k, 0.12, 0.06, couleur="#9fb585"), nuance(k, 0.13, 0.05, couleur="#9d85cc")
    h, g, x, f = (Houppe(k) for _ in range(4))               # feuillage vert, tapis gris-vert, tiges et petites fleurs, fleurs du coloris
    for i in range(6):                                        # feuillage touffu, plus haut au fond
        h.touffe((-0.56 + 0.224 * i, 0.12 + 0.02 * math.sin(3 * i), 0.11), (0.15, 0.13, 0.13 + 0.015 * math.sin(5 * i)))
        h.touffe((-0.5 + 0.2 * i, -0.04 + 0.02 * math.cos(4 * i), 0.09), (0.135, 0.12, 0.095 + 0.012 * math.cos(3 * i)))
    h.coeur(0.86, 0.6, 2, couleur="#86ac5c")
    h.feuiller(620, 0.085, 0.045, vert, rentre=0.2, bas=-0.3, ouvre=(12, 70), pend=0.1, vent=0.6, eclat=0.25)
    for i in range(10):                                       # tapis de petites fleurs blanches sur le devant
        g.touffe((-0.6 + 0.133 * i, -0.185 + 0.028 * math.cos(math.pi * i) + 0.012 * math.sin(4 * i), 0.026), (0.12 + 0.018 * math.sin(3 * i), 0.085, 0.056 + 0.014 * math.sin(5 * i)))
    g.coeur(0.9, 0.5, 2, maille=0.4, couleur="#93aa78")
    for i, e in g.sites(260, -0.1):
        p = g.peau(i, e)
        g.ecaille(p, g.dehors(p, i, e), 0.034, 0.015, gris(e), DELTA, ouvre=(20, 70), pend=-0.4)
    for i, e in g.sites(150, 0.0):
        p, q = g.peau(i, e), rng.uniform(0.82, 1)
        n0 = (g.dehors(p, i, e) + hasard(rng) * 0.25 + HAUT * 0.2).normalized()
        etoile(x, p + n0 * 0.013, n0, rng.uniform(0.0095, 0.0135), (0.96 * q, 0.94 * q, 0.86 * q))
    for i in range(5):                                        # sauges violettes au fond
        c = Vector((-0.54 + 0.27 * i, 0.14, 0.05))
        for j in range(8):
            a, t = OR * j + i, math.sqrt((j + 0.5) / 8)
            cap = Vector((math.cos(a), math.sin(a), 0))
            pied, bout = c + cap * 0.04 * t, c + Vector((0.11 * t * cap.x, 0.09 * t * cap.y, rng.uniform(0.44, 0.56)))
            x.brin(pied, a, (bout - pied).z * 0.95, 0.09 * t, 0.007, vert(HAUT), segs=1, chute=0)
            epi(x, bout - (bout - pied).normalized() * rng.uniform(0.17, 0.24), bout, rng.uniform(0.013, 0.017), violet)
    for i in range(27):                                       # échinacées au milieu : la couleur du coloris
        px, y = -0.62 + 1.24 * (i + 0.5) / 27 + rng.uniform(-0.03, 0.03), rng.uniform(-0.12, 0.06)
        haut, a = rng.uniform(0.27, 0.4) + 0.4 * (y + 0.12), rng.uniform(0, math.tau)
        pied, bout = Vector((px, y, 0.1)), Vector((px + 0.03 * math.cos(a), y + 0.03 * math.sin(a) - 0.015, haut))
        k.tube([pied, bout], 0.0024, "lib_foliage", seg=3, color="#8aa562")
        face = (HAUT + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.65, 0.05), 0))).normalized()
        q = rng.uniform(0.86, 1)
        f.corolle(bout, face, rng.uniform(0.036, 0.045), 10, (q, q, q), 0.5, rng.uniform(-0.3, 0.12))
        x.corolle(bout + face * 0.004, face, 0.013, 6, linear("#9a5428"), 0.95, 0.75, DELTA)
    h.poser("lib_leaves", 0.001)
    g.poser("lib_leaves", 0.001)
    x.poser("lib_foliage", 0.001)
    f.poser("tint_petal", 0.001)


@piece("touffe_herbe", "Touffe d'herbe", "outdoor", "hedge", variants=[("vert", "Vert", "#86a94f"), ("tendre", "Vert tendre", "#a9c36a"), ("seche", "Herbe sèche", "#cbb779")],
       tags=["jardin", "herbe", "pelouse", "prairie", "naturel"], budget=300)
def touffe_herbe(k):
    h = Houppe(k, (0, 0, 0.05))
    h.gerbe((0, 0, 0), 99, 0.3, 0.0105, nuance(k, 0.16, 0.12), base=0.09, couche=80, segs=2, chute=0.34, dos=40)
    h.poser("tint_leaf", 0.002)
