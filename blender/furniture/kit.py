"""
Boîte à outils des meubles maison (Blender) : formes adoucies, tissus simulés, ombres de coin, export, vignette, fiche.

Un meuble = une fonction décorée par @piece dans blender/furniture/pieces/*.py :

    @piece("table_ronde", "Table ronde chêne", "table", "dining_table", tags=["repas"])
    def table_ronde(k):
        k.lathe([(0, 0), (0.55, 0), (0.55, 0.03), (0, 0.03)], (0, 0, 0.72), "lib_oak")
        ...

Repère : mètres, sol à z = 0, face avant vers -Y, dos vers +Y. `at` = (x, y, z) du CENTRE DE LA BASE de la forme.
Matériaux : « lib_<nom> » (fixe) ou « tint_<nom> » (couleur de la variante) ; <nom> pris dans public/data/lib-materials.json.
La texture n'est jamais dans le .glb : le site partage les mêmes matériaux entre tous les meubles.
"""
from __future__ import annotations

import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = json.load(open(os.path.join(ROOT, "public", "data", "lib-materials.json"), encoding="utf-8"))
TEX_DIR = os.path.join(ROOT, "public", LIB["textures"])
RAW_DIR = os.path.join(ROOT, "blender", "exports", "furniture")
REGISTRY: dict[str, dict] = {}
CATEGORIES = ("seating", "table", "bed", "storage", "kitchen", "bathroom", "textile", "lighting", "plant", "decor", "utility", "outdoor")
MOUNTS = ("floor", "rug", "wall", "ceiling", "surface")


def piece(pid, name, category, slot, mount="floor", mount_height=None, styles=(), variants=(), tags=(), budget=6000):
    """Déclare un meuble. variants = [(id, nom, "#couleur"), …] : la première est celle par défaut."""
    assert category in CATEGORIES and mount in MOUNTS, (pid, category, mount)
    assert pid not in REGISTRY, f"id en double : {pid}"

    def deco(fn):
        REGISTRY[pid] = dict(id=pid, name=name, category=category, slot=slot, mount=mount, mount_height=mount_height,
                             styles=list(styles), variants=list(variants), tags=list(tags), budget=budget, build=fn)
        return fn
    return deco


# --------------------------------------------------------------------------- couleurs, matériaux

def linear(hex_color: str):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]


def preview_material(name: str, tint: str | None):
    """Matériau Blender équivalent à celui du site : sert à la vignette, seul son NOM part dans le .glb."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    kind, _, key = name.partition("_")
    assert kind in ("lib", "tint") and key in LIB["materials"], f"matériau inconnu : {name}"
    d = LIB["materials"][key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = d.get("roughness", 0.8)
    b.inputs["Metallic"].default_value = d.get("metalness", 0)
    color = tint if kind == "tint" and tint else d["color"]
    base = nt.nodes.new("ShaderNodeRGB")
    base.outputs[0].default_value = (*linear(color), 1)
    out = base.outputs[0]

    def mul(a, c):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1
        nt.links.new(a, mix.inputs[6])
        nt.links.new(c, mix.inputs[7])
        return mix.outputs[2]

    def image(file, data=False):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(TEX_DIR, file), check_existing=True)
        if data:
            tex.image.colorspace_settings.name = "Non-Color"
        uv, mp = nt.nodes.new("ShaderNodeUVMap"), nt.nodes.new("ShaderNodeMapping")
        tw, th = d.get("tileM", [1, 1])
        mp.inputs["Scale"].default_value = (1, 1, 1) if d.get("unit") else (1 / tw, 1 / th, 1)
        nt.links.new(uv.outputs[0], mp.inputs[0])
        nt.links.new(mp.outputs[0], tex.inputs[0])
        return tex.outputs[0]

    if d.get("map"):
        out = mul(out, image(d["map"]))
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    nt.links.new(mul(out, vc.outputs[0]), b.inputs["Base Color"])
    if d.get("normalMap"):
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = d.get("normalScale", 1)
        nt.links.new(image(d["normalMap"], True), nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if d.get("opacity", 1) < 1:
        b.inputs["Alpha"].default_value = d["opacity"]
    if d.get("emissive"):
        b.inputs["Emission Color"].default_value = (*linear(d["emissive"]), 1)
        b.inputs["Emission Strength"].default_value = d.get("lamp", 1) * 0.5
    return m


# --------------------------------------------------------------------------- maillages de base (bmesh)

def _merge(dst, src):
    me = bpy.data.meshes.new("_tmp")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def bm_box(w, d, h, r=0.004, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.transform(bm, matrix=Matrix.Translation((0, 0, h / 2)) @ Matrix.Diagonal((w, d, h, 1)), verts=bm.verts)
    r = min(r, min(w, d, h) / 2 - 1e-4)
    if r > 2e-4:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def bm_prism(poly, h, r=0.003, seg=2):
    """Polygone (x, y) extrudé vers le haut, arêtes du dessus et du dessous adoucies."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in poly])
    if face.calc_area() and face.normal.z == 0:
        face.normal_update()
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=[e for e in ext["geom"] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    r = min(r, h / 2 - 1e-4)
    if r > 2e-4:
        rims = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
        bmesh.ops.bevel(bm, geom=rims, offset=r, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True)
    return bm


def rounded_rect(w, d, corner, n=6):
    """Contour (x, y) d'un rectangle aux coins arrondis, centré."""
    c = min(corner, w / 2 - 1e-4, d / 2 - 1e-4)
    pts = []
    for cx, cy, a0 in ((w / 2 - c, d / 2 - c, 0), (-w / 2 + c, d / 2 - c, 90), (-w / 2 + c, -d / 2 + c, 180), (w / 2 - c, -d / 2 + c, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + c * math.cos(a), cy + c * math.sin(a)))
    return pts


def ellipse(w, d, n=40):
    return [(w / 2 * math.cos(math.tau * i / n), d / 2 * math.sin(math.tau * i / n)) for i in range(n)]


def smooth_path(points, step=0.02, closed=False):
    """Courbe douce (Catmull-Rom) passant par les points."""
    P = [Vector(p) for p in points]
    n = len(P)
    out = []
    for i in range(n if closed else n - 1):
        p0 = P[(i - 1) % n] if closed or i > 0 else P[0] * 2 - P[1]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed or i + 2 < n else P[-1] * 2 - P[-2]
        k = max(1, int((p2 - p1).length / step))
        for j in range(k):
            t = j / k
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return out


def bm_tube(points, r, seg=10, closed=False, caps=True):
    """Tube le long d'une ligne ; r = rayon ou liste de rayons (un par point). UV : u le long, v autour."""
    P = [Vector(p) for p in points]
    n = len(P)
    R = r if isinstance(r, (list, tuple)) else [r] * n
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    tang = []
    for i in range(n):
        a = P[(i - 1) % n] if closed or i > 0 else P[i]
        b = P[(i + 1) % n] if closed or i < n - 1 else P[i]
        tang.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(tang[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = (up - tang[0] * up.dot(tang[0])).normalized()
    rings, dist = [], [0.0]
    for i in range(n):
        if i:
            nrm = (nrm - tang[i] * nrm.dot(tang[i])).normalized()
            dist.append(dist[-1] + (P[i] - P[i - 1]).length)
        bi = tang[i].cross(nrm)
        rings.append([bm.verts.new(P[i] + (nrm * math.cos(math.tau * k / seg) + bi * math.sin(math.tau * k / seg)) * R[i]) for k in range(seg)])
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in range(seg):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[j][(k + 1) % seg], rings[j][k]))
            d1 = dist[j] if j else dist[-1] + (P[0] - P[-1]).length
            for loop, (u, v) in zip(f.loops, ((dist[i], k), (dist[i], k + 1), (d1, k + 1), (d1, k))):
                loop[uv].uv = (u, v / seg * math.tau * max(R))
    if caps and not closed:
        for ring in (rings[0][::-1], rings[-1]):
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_lathe(profile, seg=40):
    """Tourne un profil [(rayon, z), …] autour de Z (du bas vers le haut)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rings, dist = [], [0.0]
    for i, (r, z) in enumerate(profile):
        if i:
            dist.append(dist[-1] + math.hypot(r - profile[i - 1][0], z - profile[i - 1][1]))
        if r < 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(math.tau * k / seg), r * math.sin(math.tau * k / seg), z)) for k in range(seg)])
    rmax = max(r for r, _ in profile)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(seg):
            k2 = (k + 1) % seg
            vs = [A[0], B[k2], B[k]] if len(A) == 1 else [A[k], A[k2], B[0]] if len(B) == 1 else [A[k], A[k2], B[k2], B[k]]
            if len(A) == 1 and len(B) == 1:
                continue
            f = bm.faces.new(vs)
            for loop in f.loops:
                ring = i if loop.vert in A else i + 1
                kk = k + 1 if loop.vert in (A[k2 % len(A)], B[k2 % len(B)]) and len(rings[ring]) > 1 and loop.vert is rings[ring][k2] else k
                loop[uv].uv = (kk / seg * math.tau * rmax, dist[ring])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_cushion(w, d, h, r=0.05, crown=0.03, res=0.09):
    """Coussin d'assise : boîte aux bords ronds, dessus et dessous bombés de `crown`."""
    bm = bmesh.new()
    r = min(r, w / 2 - 1e-3, d / 2 - 1e-3, h / 2 - 1e-3)
    half = Vector((w / 2, d / 2, h / 2))
    core = half - Vector((r, r, r))

    def stations(k):
        """Positions le long d'un axe : serrées dans l'arrondi, régulières au milieu."""
        inner = max(1, round(2 * core[k] / res))
        edge = [half[k], half[k] - 0.42 * r]
        return [-e for e in edge] + [core[k] * (2 * i / inner - 1) for i in range(inner + 1)] + edge[::-1]

    X, Y, Z = stations(0), stations(1), stations(2)
    nx, ny, nz = len(X) - 1, len(Y) - 1, len(Z) - 1
    cache = {}

    def vert(i, j, k):
        key = (i, j, k)
        if key not in cache:
            q = Vector((X[i], Y[j], Z[k]))
            c = Vector((max(-core.x, min(core.x, q.x)), max(-core.y, min(core.y, q.y)), max(-core.z, min(core.z, q.z))))
            dlt = q - c
            p = c + dlt.normalized() * r if dlt.length > 1e-6 else q
            u, v = p.x / half.x, p.y / half.y
            p.z += math.copysign(crown, p.z) * max(0, 1 - abs(u) ** 2.6) * max(0, 1 - abs(v) ** 2.6) * min(1, abs(p.z) / max(core.z, 1e-3))
            cache[key] = bm.verts.new((p.x, p.y, p.z + h / 2))
        return cache[key]

    for i in range(nx):
        for j in range(ny):
            bm.faces.new((vert(i, j, nz), vert(i + 1, j, nz), vert(i + 1, j + 1, nz), vert(i, j + 1, nz)))
            bm.faces.new((vert(i, j, 0), vert(i, j + 1, 0), vert(i + 1, j + 1, 0), vert(i + 1, j, 0)))
    for i in range(nx):
        for k in range(nz):
            bm.faces.new((vert(i, 0, k), vert(i + 1, 0, k), vert(i + 1, 0, k + 1), vert(i, 0, k + 1)))
            bm.faces.new((vert(i, ny, k), vert(i, ny, k + 1), vert(i + 1, ny, k + 1), vert(i + 1, ny, k)))
    for j in range(ny):
        for k in range(nz):
            bm.faces.new((vert(0, j, k), vert(0, j, k + 1), vert(0, j + 1, k + 1), vert(0, j + 1, k)))
            bm.faces.new((vert(nx, j, k), vert(nx, j + 1, k), vert(nx, j + 1, k + 1), vert(nx, j, k + 1)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def uv_box(bm, offset=(0.0, 0.0)):
    """UV en mètres, projetées par face ; le fil (U) suit la plus grande dimension de la pièce."""
    uv = bm.loops.layers.uv.verify()
    co = [v.co for v in bm.verts]
    ext = [max(c[k] for c in co) - min(c[k] for c in co) for k in range(3)]
    grain = ext.index(max(ext))
    for f in bm.faces:
        n = [abs(c) for c in f.normal]
        axis = n.index(max(n))
        a, b = [k for k in range(3) if k != axis]
        if b == grain:
            a, b = b, a
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co[a] + offset[0], loop.vert.co[b] + offset[1])


# --------------------------------------------------------------------------- atelier

class Kit:
    """Accumule les formes d'un meuble. Toutes les méthodes rendent l'objet créé (déplaçable, duplicable)."""

    def __init__(self, pid: str, tint: str | None):
        self.rng = random.Random(pid)
        self.tint = tint
        self.parts: list = []
        self.lights: list = []
        self.surfaces: list[float] = []
        self.sheer: set[str] = {n for n, d in LIB["materials"].items() if d.get("opacity", 1) < 1}

    # ---- pose
    def add(self, bm, mat, at=(0, 0, 0), rot=(0, 0, 0), color=None, keep_uv=False, name="part", soft=False):
        """Transforme un bmesh en pièce du meuble. rot = degrés (x, y, z) autour du centre de la base."""
        if not keep_uv:
            uv_box(bm, (self.rng.random() * 3, self.rng.random() * 3))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return self.add_mesh(me, mat, at, rot, color, name, soft)

    def add_mesh(self, me, mat, at=(0, 0, 0), rot=(0, 0, 0), color=None, name="part", soft=True):
        for p in me.polygons:
            p.use_smooth = True
        if not soft:
            me.set_sharp_from_angle(angle=math.radians(44))
        me.materials.clear()
        me.materials.append(preview_material(mat, self.tint))
        layer = me.attributes.new("tone", "FLOAT_COLOR", "CORNER") if "tone" not in me.attributes else me.attributes["tone"]
        rgb = (*linear(color), 1) if color else (1, 1, 1, 1)
        layer.data.foreach_set("color", rgb * len(me.loops))
        o = bpy.data.objects.new(name, me)
        o.matrix_world = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        bpy.context.scene.collection.objects.link(o)
        self.parts.append(o)
        return o

    def copy(self, obj, at=None, rot=None, move=(0, 0, 0)):
        """Copie une pièce ailleurs (mêmes données)."""
        o = bpy.data.objects.new(obj.name, obj.data.copy())
        m = obj.matrix_world.copy()
        if at is not None or rot is not None:
            loc = at if at is not None else m.to_translation()
            e = Euler([math.radians(a) for a in rot]) if rot is not None else m.to_euler()
            m = Matrix.Translation(loc) @ e.to_matrix().to_4x4()
        o.matrix_world = Matrix.Translation(move) @ m
        bpy.context.scene.collection.objects.link(o)
        self.parts.append(o)
        return o

    # ---- formes dures
    def box(self, size, at, mat, r=0.004, seg=2, rot=(0, 0, 0), color=None):
        return self.add(bm_box(*size, r=r, seg=seg), mat, at, rot, color)

    def prism(self, poly, h, at, mat, r=0.003, rot=(0, 0, 0), color=None):
        return self.add(bm_prism(poly, h, r), mat, at, rot, color)

    def plate(self, w, d, h, at, mat, corner=0.03, r=0.003, rot=(0, 0, 0), color=None, n=6):
        """Plateau aux coins arrondis."""
        return self.add(bm_prism(rounded_rect(w, d, corner, n), h, r), mat, at, rot, color)

    def disc(self, w, d, h, at, mat, r=0.003, n=44, rot=(0, 0, 0), color=None):
        """Plateau rond ou ovale."""
        return self.add(bm_prism(ellipse(w, d, n), h, r), mat, at, rot, color)

    def cyl(self, r1, r2, h, at, mat, seg=28, bevel=0.0015, rot=(0, 0, 0), color=None):
        """Cylindre / cône : r1 en bas, r2 en haut."""
        b = min(bevel, h / 3, r1 * 0.8 if r1 > 0 else bevel, r2 * 0.8 if r2 > 0 else bevel)
        pr = [(0, 0), (max(r1 - b, 0), 0), (r1, b), (r2, h - b), (max(r2 - b, 0), h), (0, h)]
        return self.add(bm_lathe(pr, seg), mat, at, rot, color, keep_uv=True)

    def lathe(self, profile, at, mat, seg=40, rot=(0, 0, 0), color=None):
        return self.add(bm_lathe(profile, seg), mat, at, rot, color, keep_uv=True)

    def tube(self, points, r, mat, at=(0, 0, 0), seg=10, closed=False, smooth=None, rot=(0, 0, 0), color=None):
        """Tube ; smooth = pas (m) de lissage de la ligne, None = segments droits."""
        pts = smooth_path(points, smooth, closed) if smooth else points
        return self.add(bm_tube(pts, r, seg, closed), mat, at, rot, color, keep_uv=True)

    def sphere(self, radius, at, mat, scale=(1, 1, 1), sub=3, color=None, rot=(0, 0, 0)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radius)
        bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
        bmesh.ops.translate(bm, vec=(0, 0, radius * scale[2]), verts=bm.verts)
        return self.add(bm, mat, at, rot, color, soft=True)

    def legs(self, w, d, h, mat, r_top=0.022, r_bot=0.014, splay=6, inset=0.06, z=0.0, seg=16):
        """Quatre pieds fuselés, écartés de `splay` degrés, sous un plateau w × d posé à z + h."""
        out = []
        t = math.tan(math.radians(splay)) * h
        for sx in (-1, 1):
            for sy in (-1, 1):
                top = Vector((sx * (w / 2 - inset), sy * (d / 2 - inset), z + h))
                bot = Vector((top.x + sx * t * 0.7, top.y + sy * t * 0.7, z))
                out.append(self.tube([bot, top], [r_bot, r_top], mat, seg=seg))
        return out

    def handle(self, at, mat="lib_metal_black", length=0.14, vertical=False, r=0.005, stand=0.028):
        """Poignée barre sur une face avant (vers -Y) ; at = centre sur la façade."""
        x, y, z = at
        ax = Vector((0, 0, 1)) if vertical else Vector((1, 0, 0))
        c = Vector((x, y - stand, z))
        self.tube([c - ax * length / 2, c + ax * length / 2], r, mat, seg=10)
        for s in (-1, 1):
            p = c + ax * (length / 2 - 0.012) * s
            self.tube([p, p + Vector((0, stand, 0))], r * 0.8, mat, seg=8)

    def knob(self, at, mat="lib_brass", r=0.013):
        x, y, z = at
        self.lathe([(0, 0), (r * 0.45, 0), (r * 0.4, 0.012), (r, 0.018), (r, 0.024), (r * 0.6, 0.029), (0, 0.03)], (x, y, z), mat, 18, rot=(90, 0, 0))

    # ---- formes molles
    def cushion(self, w, d, h, at, mat, r=0.05, crown=0.03, res=0.09, rot=(0, 0, 0), color=None):
        return self.add(bm_cushion(w, d, h, r, crown, res), mat, at, rot, color, soft=True)

    def pillow(self, w, d, at, mat, puff=0.16, rot=(0, 0, 0), color=None, res=0.032, soft=0.5, budget=900):
        """Oreiller ou coussin gonflé (simulation : deux toiles cousues, sous pression). at = centre de la base."""
        me = simulate_pillow(w, d, puff, res, soft, self.rng.randint(0, 9999), budget)
        return self.add_mesh(me, mat, at, rot, color, "pillow")

    def drape(self, w, d, at, mat, colliders, res=0.035, frames=60, thick=0.008, stiffness=8.0, rot=0.0, budget=3500, color=None, wrinkle=0.012):
        """Tissu w × d lâché depuis `at` (centre) sur des pièces déjà posées. rot = degrés autour de Z."""
        me = simulate_drape(w, d, at, rot, colliders, res, frames, thick, stiffness, self.rng.randint(0, 9999), budget, wrinkle)
        return self.add_mesh(me, mat, (0, 0, 0), (0, 0, 0), color, "drape")

    # ---- informations
    def surface(self, z):
        """Hauteur d'un plateau où l'on peut poser des objets."""
        self.surfaces.append(round(z, 3))

    def light(self, at, color="#ffd2a1", intensity=6.0, distance=4.0):
        """Point lumineux d'une lampe (repère du meuble Blender)."""
        self.lights.append(dict(at=tuple(at), color=color, intensity=intensity, distance=distance))


# --------------------------------------------------------------------------- tissus

def _run_cloth(obj, frames, colliders=(), **settings):
    sc = bpy.context.scene
    mods = []
    for c in colliders:
        md = c.modifiers.new("col", "COLLISION")
        c.collision.thickness_outer = 0.006
        c.collision.cloth_friction = 25
        c.collision.damping = 0.6
        mods.append((c, md))
    cl = obj.modifiers.new("cloth", "CLOTH")
    s = cl.settings
    s.quality = settings.pop("quality", 7)
    cl.collision_settings.collision_quality = 3
    cl.collision_settings.distance_min = 0.004
    cl.collision_settings.use_self_collision = settings.pop("self_collision", False)
    cl.collision_settings.self_distance_min = 0.006
    gravity = settings.pop("gravity", 1.0)
    s.effector_weights.gravity = gravity
    for k, v in settings.items():
        setattr(s, k, v)
    cl.point_cache.frame_start, cl.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    for c, md in mods:
        c.modifiers.remove(md)
    old = obj.data
    bpy.data.objects.remove(obj)
    bpy.data.meshes.remove(old)
    sc.frame_set(1)
    return me


def _finish_soft(me, budget, thick=0.0, smooth=3, subdivide=False):
    """Lisse, épaissit et ramène un tissu simulé sous son budget de triangles."""
    o = bpy.data.objects.new("_soft", me)
    bpy.context.scene.collection.objects.link(o)
    if smooth:
        md = o.modifiers.new("s", "SMOOTH")
        md.factor, md.iterations = 0.5, smooth
    if subdivide:
        md = o.modifiers.new("sub", "SUBSURF")
        md.levels = md.render_levels = 1
    if thick:
        md = o.modifiers.new("t", "SOLIDIFY")
        md.thickness, md.offset, md.use_rim_only = thick, 1, True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    count = sum(len(p.vertices) - 2 for p in ev.data.polygons)
    if count > budget:
        md = o.modifiers.new("d", "DECIMATE")
        md.ratio = budget / count
        dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg)
    out = bpy.data.meshes.new_from_object(ev)
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    return out


def _grid_mesh(w, d, res, jitter, seed):
    nx, ny = max(4, round(w / res)), max(4, round(d / res))
    rng = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    V = [[bm.verts.new((w * (i / nx - 0.5), d * (j / ny - 0.5), rng.uniform(-jitter, jitter))) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
            for loop in f.loops:
                loop[uv].uv = (loop.vert.co.x, loop.vert.co.y)
    me = bpy.data.meshes.new("cloth")
    bm.to_mesh(me)
    bm.free()
    return me


def simulate_drape(w, d, at, rot, colliders, res, frames, thick, stiffness, seed, budget, wrinkle):
    me = _grid_mesh(w, d, res, wrinkle, seed)
    o = bpy.data.objects.new("cloth", me)
    o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot), 4, "Z")
    bpy.context.scene.collection.objects.link(o)
    world = o.matrix_world.copy()
    out = _run_cloth(o, frames, colliders, mass=0.35, tension_stiffness=stiffness, compression_stiffness=stiffness,
                     shear_stiffness=stiffness * 0.6, bending_stiffness=0.35, air_damping=2.0, self_collision=True)
    out.transform(world)
    return _finish_soft(out, budget, thick, 2)


def simulate_pillow(w, d, puff, res, soft, seed, budget):
    """Deux toiles cousues au bord, gonflées sans gravité ; l'épaisseur est ensuite ramenée à `puff`."""
    nx, ny = max(6, round(w / res)), max(6, round(d / res))
    rng = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    layers = []
    for s in (1, -1):
        V = []
        for j in range(ny + 1):
            row = []
            for i in range(nx + 1):
                edge = i in (0, nx) or j in (0, ny)
                if edge and s < 0:
                    row.append(layers[0][j][i])
                else:
                    z = 0 if edge else s * 0.012 + rng.uniform(-0.002, 0.002)
                    row.append(bm.verts.new((w * (i / nx - 0.5), d * (j / ny - 0.5), z)))
            V.append(row)
        layers.append(V)
        for j in range(ny):
            for i in range(nx):
                q = (V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i])
                f = bm.faces.new(q if s > 0 else q[::-1])
                for loop in f.loops:
                    loop[uv].uv = (loop.vert.co.x + (0 if s > 0 else 2), loop.vert.co.y)
    me = bpy.data.meshes.new("pillow")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("pillow", me)
    bpy.context.scene.collection.objects.link(o)
    out = _run_cloth(o, 34, (), gravity=0.0, mass=0.2, tension_stiffness=14, compression_stiffness=14, shear_stiffness=9,
                     bending_stiffness=soft, use_pressure=True, uniform_pressure_force=9.0, air_damping=3.0, quality=6)
    zs = [v.co.z for v in out.vertices]
    k = puff / max(1e-4, max(zs) - min(zs))
    sx = w / max(1e-4, max(v.co.x for v in out.vertices) - min(v.co.x for v in out.vertices))
    sy = d / max(1e-4, max(v.co.y for v in out.vertices) - min(v.co.y for v in out.vertices))
    out.transform(Matrix.Translation((0, 0, puff / 2)) @ Matrix.Diagonal((sx, sy, k, 1)))
    return _finish_soft(out, budget, 0, 1)


# --------------------------------------------------------------------------- assemblage

def _hemisphere(n=44):
    dirs = []
    for i in range(n):
        u, a = (i + 0.5) / n, math.pi * (3 - math.sqrt(5)) * i
        r = math.sqrt(u)
        dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u))))
    return dirs


def _smooth_groups(me, groups, keys, values, passes=2):
    """Moyenne avec les voisins d'une même surface : efface les taches des tissus simulés."""
    index = {key: i for i, key in enumerate(keys)}
    of_loop = {li: index[key] for key, loops in groups.items() for li, _ in loops}
    near: list[set[int]] = [set() for _ in keys]
    for p in me.polygons:
        ids = [of_loop[li] for li in p.loop_indices]
        for a in ids:
            near[a].update(i for i in ids if i != a)
    for _ in range(passes):
        values = [0.5 * v + 0.5 * sum(values[j] for j in near[i]) / len(near[i]) if len(near[i]) > 3 else v for i, v in enumerate(values)]
    return values


def bake_shade(obj, sheer, near=0.07, far=0.42, strength=0.85):
    """Ombres de coin dans la couleur des sommets (couleur de la pièce × occlusion), deux échelles, sans texture."""
    me = obj.data
    verts = [v.co.copy() for v in me.vertices]
    names = [m.name.partition("_")[2] for m in me.materials]
    polys = [tuple(p.vertices) for p in me.polygons if names[p.material_index] not in sheer]
    tree = BVHTree.FromPolygons(verts, polys) if polys else None
    dirs = _hemisphere()
    tone = me.attributes["tone"].data
    col = me.attributes.new("Color", "FLOAT_COLOR", "CORNER")
    groups: dict[tuple, list[int]] = {}
    for p in me.polygons:
        n = p.normal
        for li, vi in zip(p.loop_indices, p.vertices):
            groups.setdefault((vi, round(n.x * 2), round(n.y * 2), round(n.z * 2), p.material_index), []).append((li, p.index))
    keys = list(groups)
    ao = []
    for key in keys:
        loops = groups[key]
        vi = key[0]
        n = sum((me.polygons[pi].normal for _, pi in loops), Vector()).normalized()
        c = sum((me.polygons[pi].center for _, pi in loops), Vector()) / len(loops)
        o = verts[vi] + (c - verts[vi]) * min(0.5, 0.012 / max(1e-5, (c - verts[vi]).length)) + n * 0.004
        value = 1.0
        if tree is not None and n.length > 0.5:
            t = n.orthogonal().normalized()
            b = n.cross(t)
            lost = 0.0
            for d in dirs:
                ray = t * d.x + b * d.y + n * d.z
                _, hn, _, dist = tree.ray_cast(o, ray, far)
                if dist is None or (dist < 0.02 and hn.dot(ray) > 0):   # sorti par l'envers d'une face voisine : pas une ombre
                    continue
                lost += 0.55 * max(0.0, 1 - dist / near) + 0.45 * (1 - dist / far)
            value = 1 - lost / len(dirs)
        ao.append(max(0.0, value))
    ao = _smooth_groups(me, groups, keys, ao)
    shade = [1.0] * len(me.loops)
    for key, value in zip(keys, ao):
        for li, _ in groups[key]:
            shade[li] = 1 - strength * (1 - value)
    buf = []
    for li, s in enumerate(shade):
        r, g, bl, _a = tone[li].color
        buf.extend((r * s, g * s, bl * s, 1.0))
    col.data.foreach_set("color", buf)
    me.attributes.remove(me.attributes["tone"])
    me.color_attributes.active_color = me.color_attributes["Color"]
    me.color_attributes.render_color_index = me.color_attributes.find("Color")


def assemble(kit: Kit, pid: str):
    """Joint les pièces, corrige les normales, centre l'objet (base à z = 0) et cuit les ombres de coin."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in kit.parts:
        o.select_set(True)
        for uv in list(o.data.uv_layers)[1:]:
            o.data.uv_layers.remove(uv)
        o.data.uv_layers[0].name = "UVMap"
    bpy.context.view_layer.objects.active = kit.parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    co = [v.co for v in obj.data.vertices]
    lo = Vector([min(c[k] for c in co) for k in range(3)])
    hi = Vector([max(c[k] for c in co) for k in range(3)])
    shift = Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
    obj.data.transform(Matrix.Translation(shift))
    obj.name = obj.data.name = pid
    md = obj.modifiers.new("wn", "WEIGHTED_NORMAL")
    md.keep_sharp = True
    md = obj.modifiers.new("tri", "TRIANGULATE")
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    obj.modifiers.clear()
    obj.data = me
    bake_shade(obj, kit.sheer)
    return obj, shift, hi - lo


def export(obj, pid):
    os.makedirs(RAW_DIR, exist_ok=True)
    path = os.path.join(RAW_DIR, f"{pid}.glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
                              export_image_format="NONE", export_vertex_color="ACTIVE", export_all_vertex_colors=False,
                              export_animations=False, export_cameras=False, export_lights=False, export_extras=False)
    return path


def thumbnail(obj, pid, mount, size=240, samples=40, path=None):
    """Vignette PNG sur fond transparent, même éclairage pour tous."""
    sc = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("METAL", "OPTIX", "CUDA", "HIP"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            sc.cycles.device = "GPU"
            break
        except TypeError:
            continue
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = samples, True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.95, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.62
    sc.world = world
    dims = obj.dimensions
    center = Vector((0, 0, dims.z / 2))
    radius = max(0.05, dims.length / 2)
    for loc, energy, sz in (((-1.6, -2.2, 2.4), 62, 1.6), ((2.4, -1.0, 1.2), 20, 2.2), ((0.4, 2.2, 2.6), 26, 1.8)):
        li = bpy.data.lights.new("a", "AREA")
        li.energy, li.size = energy * radius ** 2, sz * radius
        lo = bpy.data.objects.new("a", li)
        lo.location = center + Vector(loc) * radius
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)
    view = {"rug": Vector((-0.45, -0.9, 1.25)), "wall": Vector((-0.42, -1, 0.12)), "ceiling": Vector((-0.5, -1, -0.12))}.get(mount, Vector((-0.62, -1, 0.42)))
    cam = bpy.data.cameras.new("c")
    cam.type, cam.lens = "PERSP", 85
    co = bpy.data.objects.new("c", cam)
    d = view.normalized()
    co.location = center + d * radius * 6
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(co)
    sc.camera = co
    bpy.context.view_layer.update()
    # cadrage : la vraie boîte de l'objet vue par la caméra remplit 92 % de l'image
    inv = co.matrix_world.inverted()
    tan = max(max(abs(p.x), abs(p.y)) / -p.z for p in (inv @ Vector(c) for c in obj.bound_box))
    cam.angle = 2 * math.atan(tan / 0.92)
    sc.render.filepath = path or os.path.join(RAW_DIR, f"{pid}.png")
    bpy.ops.render.render(write_still=True)


def build_piece(pid: str, thumb=True, size=240, samples=40, thumb_path=None):
    """Construit un meuble dans une scène vide, l'exporte et rend sa fiche de catalogue."""
    spec = REGISTRY[pid]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.gravity = (0, 0, -9.81)
    variants = [dict(id=i, name=n, color=c) for i, n, c in spec["variants"]]
    k = Kit(pid, variants[0]["color"] if variants else None)
    spec["build"](k)
    assert k.parts, f"{pid} : aucune forme"
    obj, shift, dims = assemble(k, pid)
    tris = len(obj.data.polygons)
    tinted = any(m.name.startswith("tint_") for m in obj.data.materials)
    assert tinted == bool(variants), f"{pid} : variantes et matériau tint_* doivent aller ensemble"
    if tris > spec["budget"]:
        print(f"[meubles] ATTENTION {pid} : {tris} triangles > budget {spec['budget']}")
    export(obj, pid)
    if thumb:
        thumbnail(obj, pid, spec["mount"], size, samples, thumb_path)
    entry = {
        "id": pid, "name": spec["name"], "category": spec["category"], "slot": spec["slot"], "mount": spec["mount"],
        "file": f"{pid}.glb", "thumb": f"{pid}.webp", "dimensions": [round(dims.x, 3), round(dims.z, 3), round(dims.y, 3)],
        "triangles": tris, "variants": variants, "defaultVariant": variants[0]["id"] if variants else "",
        "brand": "Modèle maison", "price": None, "currency": "EUR", "styles": spec["styles"], "tags": spec["tags"],
    }
    if len(spec["styles"]) == 1:
        entry["style"] = spec["styles"][0]
    if spec["mount_height"] is not None:
        entry["mountHeight"] = spec["mount_height"]
    if k.surfaces:
        entry["surfaces"] = sorted(set(round(s + shift.z, 3) for s in k.surfaces))
    if k.lights:
        li = k.lights[0]
        p = Vector(li["at"]) + shift
        entry["light"] = {"at": [round(p.x, 3), round(p.z, 3), round(-p.y, 3)], "color": li["color"], "intensity": li["intensity"], "distance": li["distance"]}
    print(f"[meubles] {pid:28s} {tris:6d} tri  {dims.x:.2f} x {dims.z:.2f} x {dims.y:.2f} m  {len(obj.data.materials)} mat")
    return entry
