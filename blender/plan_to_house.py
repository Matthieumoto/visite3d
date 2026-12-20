#!/usr/bin/env python3
"""
plan_to_house.py : fiche "plan" (JSON) -> maison 3D vide (+ meubles), nommée selon la convention du projet -> .glb

Usage (Blender installé) :
    blender -b -P blender/plan_to_house.py -- blender/plans/maison-temoin.json public/models/maison-temoin.glb
Usage (module Python `bpy`, sans Blender installé) :
    pip install bpy && python blender/plan_to_house.py blender/plans/maison-temoin.json public/models/maison-temoin.glb

Options (après les 2 chemins) :
    --blend      enregistre aussi le .blend (blender/exports/<id>.blend) pour retouche à la main
    --no-draco   désactive la compression Draco (make-house.mjs compresse ensuite avec gltf-transform)
    --preview    rend une vignette PNG (Cycles CPU) dans blender/exports/<id>.png

Conventions (détail dans docs/CONVENTIONS.md) :
  - repère plan : X = droite, Y = fond de la maison, Z = haut ; la FAÇADE est du côté -Y (vue "Face" de Blender)
  - un Empty `level_N` par niveau, parent de tout ce qui lui appartient
  - wall_* / floor_* / ceiling_* / roof_* / door_* / window_* / stairs_* / railing_* / furniture_* / spawn_*
  - UV en mètres (1 unité UV = 1 m) pour que les textures PBR aient la bonne échelle

Formes disponibles (schéma complet : blender/plans/plan.schema.json, exemples : blender/plans/*.json) :
  murs droits ou COURBES (`arc`), arêtes de contour courbes (`edgeArcs`), ouvertures rect / arch / round,
  toits gable / hip (croupe) / shed (appentis) / flat (+ acrotère), toits multiples (`roof` = liste, `rect` par pan),
  lucarnes, cheminées, annexes (garage, véranda…), escaliers droits ou tournants, meubles .glb réels ou factices.
Outils internes de Blender utilisés : Boolean (ouvertures, lucarnes), Bevel (arêtes adoucies), Solidify (toits),
import glTF + données liées (meubles instanciés, un seul mesh par modèle dans le .glb).
"""
from __future__ import annotations

import json
import math
import os
import sys

import bpy  # doit être importé AVANT bmesh/mathutils quand on utilise le module pip `bpy`
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FURNITURE_DIR = os.path.join(ROOT, "public", "models", "furniture")


# --------------------------------------------------------------------------- utilitaires

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    flags = {a for a in argv if a.startswith("--")}
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) < 2:
        sys.exit("Usage : plan_to_house.py <plan.json> <sortie.glb> [--blend] [--no-draco] [--preview]")
    return paths[0], paths[1], flags


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_MATS: dict[str, bpy.types.Material] = {}


def srgb_to_linear(hex_color: str):
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]


def material(name: str, color="#cccccc", roughness=0.8, metallic=0.0, alpha=1.0):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    lin = srgb_to_linear(color)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
    m.diffuse_color = (*lin, alpha)
    _MATS[name] = m
    return m


def mats():
    # Les matériaux wall/floor/roof sont REMPLACÉS par le viewer web (sauf custom prop keepMaterial).
    return {
        "wall": material("wall_default", "#f2efe9", 0.9),          # murs intérieurs (peinture)
        "facade": material("facade_default", "#e6dccb", 0.95),    # face extérieure (crépi) : matériau « façade » du viewer
        "floor": material("floor_default", "#cfae82", 0.6),
        "ceiling": material("ceiling_default", "#fafafa", 0.95),
        "roof": material("roof_default", "#b5593a", 0.8),
        "stairs": material("stairs_wood", "#b99468", 0.6),
        "door": material("door_wood", "#a27850", 0.55),             # vantaux chêne moyen : se détachent des murs
        "frame": material("frame_alu", "#3a3d42", 0.5, 0.4),
        "glass": material("glass", "#cfe4f2", 0.05, 0.1, 0.28),
        "terrain": material("terrain_pad", "#e9ecef", 1.0),
        "leg": material("legs_dark", "#2b2d30", 0.6),
        "tint": material("tint_body", "#44474c", 0.9),
        "pot": material("pot_clay", "#d8d2c6", 0.9),
        "leaf": material("tint_leaves", "#4f7a46", 0.8),
        "light": material("fabric_light", "#f7f5f0", 0.95),
        "metal": material("metal_dark", "#3a3d42", 0.45, 0.6),
        "garage": material("garage_door", "#7a3b2e", 0.6),
        "plinth": material("plinth_wood", "#cbb89a", 0.6),
    }


def level_collection(name: str):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    return col


def link(obj, col):
    col.objects.link(obj)
    return obj


def mesh_obj(name: str, bm: bmesh.types.BMesh, mat_list, col, parent=None):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    link(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def apply_modifiers(obj):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    old = obj.data
    obj.modifiers.clear()
    mats_ = list(old.materials)
    obj.data = mesh
    if not any(mesh.materials):
        mesh.materials.clear()
        for m in mats_:
            mesh.materials.append(m)
    bpy.data.meshes.remove(old)


def boolean_cut(obj, cutter_bm, name="cut"):
    """Soustrait `cutter_bm` (coordonnées MONDE) à `obj` avec le Boolean exact de Blender."""
    cutter = mesh_obj(f"_cut_{obj.name}_{name}", cutter_bm, [], obj.users_collection[0])
    m = obj.modifiers.new(name, "BOOLEAN")
    m.object, m.operation, m.solver = cutter, "DIFFERENCE", "EXACT"
    apply_modifiers(obj)
    bpy.data.objects.remove(cutter)


def add_bevel(obj, width=0.02, segments=2, angle=35):
    m = obj.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)


def box_bm(size, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * size[0] + center[0]
        v.co.y = v.co.y * size[1] + center[1]
        v.co.z = v.co.z * size[2] + center[2]
    return bm


def transform_bm(bm, matrix):
    bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts[:])
    return bm


def box_uv_meters(obj, smooth=False):
    """Projection UV « boîte » en mètres (coordonnées locales), calculée après les modifiers."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            p = lp.vert.co
            lp[uv].uv = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
        f.smooth = smooth
    bm.to_mesh(obj.data)
    bm.free()


def empty(name, col, parent=None, loc=(0, 0, 0), rot_z=0.0):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.3
    e.location = loc
    e.rotation_euler.z = rot_z
    link(e, col)
    if parent is not None:
        e.parent = parent
    return e


def signed_area(poly):
    return sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly))) / 2


def shoelace(poly):
    return abs(signed_area(poly))


def _merge(dst, src, offset=(0, 0, 0), mat=0, smooth=False):
    vmap = {}
    off = Vector(offset)
    for v in src.verts:
        vmap[v] = dst.verts.new(v.co + off)
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat
        nf.smooth = smooth
    src.free()


def ring_xz(r_out, r_in, depth, seg=40, a0=0.0, a1=2 * math.pi, closed=True):
    """Anneau (ou arc d'anneau) dans le plan XZ, épaisseur `depth` selon Y, centré en (0,0,0)."""
    bm = bmesh.new()
    n = seg if closed else seg + 1
    rings = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / seg
        c, s = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * c, y, r * s)) for r, y in
                      ((r_out, -depth / 2), (r_out, depth / 2), (r_in, depth / 2), (r_in, -depth / 2))])
    last = n if closed else n - 1
    for i in range(last):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(4):
            bm.faces.new([A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]])
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def disc_xz(r, depth, seg=40, a0=0.0, a1=2 * math.pi):
    """Disque (ou demi-disque) dans le plan XZ, épaisseur selon Y."""
    full = abs(a1 - a0) >= 2 * math.pi - 1e-6
    pts = [(r * math.cos(a0 + (a1 - a0) * i / seg), r * math.sin(a0 + (a1 - a0) * i / seg)) for i in range(seg if full else seg + 1)]
    bm = bmesh.new()
    back = [bm.verts.new((x, -depth / 2, z)) for x, z in pts]
    front = [bm.verts.new((x, depth / 2, z)) for x, z in pts]
    bm.faces.new(back[::-1])
    bm.faces.new(front)
    m = len(pts)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new([back[i], back[j], front[j], front[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def cyl_bm(r1, r2, depth, center=(0, 0, 0), seg=32):
    t = bmesh.new()
    bmesh.ops.create_cone(t, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
    for v in t.verts:
        v.co += Vector(center)
    return t


# --------------------------------------------------------------------------- chemins de murs (droits / courbes)

class StraightPath:
    curved = False

    def __init__(self, a, b):
        self.a, self.b = Vector(a), Vector(b)
        d = self.b - self.a
        self.length = d.length
        self.dir = d.normalized() if self.length > 1e-9 else Vector((1, 0))
        self.angle = math.atan2(self.dir.y, self.dir.x)

    def pos(self, s):
        return self.a + self.dir * s

    def ang(self, s):
        return self.angle

    def left_at(self, p):
        return Vector((-self.dir.y, self.dir.x))


class ArcPath:
    """Arc de cercle paramétré par l'abscisse curviligne s ∈ [0, length]."""
    curved = True

    def __init__(self, center, radius, th0, dth):
        self.c, self.r, self.th0, self.dth = Vector(center), radius, th0, dth
        self.length = abs(dth) * radius

    @staticmethod
    def from_chord(a, b, sagitta):
        """Arc de a vers b ; sagitta = flèche signée (positive = l'arc passe à GAUCHE du sens a→b)."""
        a, b = Vector(a), Vector(b)
        chord = (b - a).length
        d = (b - a).normalized()
        nl = Vector((-d.y, d.x))
        s = sagitta
        r = (chord * chord / 4 + s * s) / (2 * abs(s))
        apex = (a + b) / 2 + nl * s
        c = apex - nl * (math.copysign(1, s) * r)
        th_a = math.atan2(a.y - c.y, a.x - c.x)
        th_apex = math.atan2(apex.y - c.y, apex.x - c.x)
        half = (th_apex - th_a + math.pi) % (2 * math.pi) - math.pi
        return ArcPath(c, r, th_a, 2 * half)

    def theta(self, s):
        return self.th0 + self.dth * (s / self.length)

    def pos(self, s):
        t = self.theta(s)
        return self.c + Vector((math.cos(t), math.sin(t))) * self.r

    def ang(self, s):
        return self.theta(s) + math.copysign(math.pi / 2, self.dth)

    def left_at(self, p):
        d = (self.c - Vector((p.x, p.y))).normalized()
        return d if self.dth > 0 else -d

    def offset(self, left):
        """Arc concentrique décalé de `left` mètres vers la gauche du sens de parcours."""
        r = self.r - left if self.dth > 0 else self.r + left
        return ArcPath(self.c, r, self.th0, self.dth)

    def samples(self, step=0.25):
        n = max(8, math.ceil(self.length / step))
        return [self.pos(self.length * i / n) for i in range(n + 1)]


def prism_bm(poly, height):
    """Prisme droit : polygone 2D (anti-horaire) extrudé de 0 à height."""
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, 0)) for x, y in poly]
    hi = [bm.verts.new((x, y, height)) for x, y in poly]
    bm.faces.new(lo[::-1])
    bm.faces.new(hi)
    k = len(poly)
    for j in range(k):
        bm.faces.new([lo[j], lo[(j + 1) % k], hi[(j + 1) % k], hi[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def band_bm(points, thickness, height, angles):
    """Mur suivant une polyligne (murs courbes) : bande épaisse extrudée en hauteur."""
    bm = bmesh.new()
    rows = []
    for p, a in zip(points, angles):
        nl = Vector((-math.sin(a), math.cos(a))) * (thickness / 2)
        rows.append([bm.verts.new((q.x, q.y, z)) for q, z in
                     ((p + nl, 0), (p - nl, 0), (p - nl, height), (p + nl, height))])
    for i in range(len(rows) - 1):
        A, B = rows[i], rows[i + 1]
        for k in range(4):
            bm.faces.new([A[k], B[k], B[(k + 1) % 4], A[(k + 1) % 4]])
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def arc_value(arcs, i):
    return float(arcs.get(str(i), arcs.get(i, 0)) or 0)


def densify_polygon(poly, arcs):
    """Contour avec arêtes courbes -> polygone fin. arcs = {index_arête: flèche vers l'EXTÉRIEUR (m)}."""
    if not arcs:
        return [tuple(p) for p in poly]
    out = []
    n = len(poly)
    for i in range(n):
        out.append(tuple(poly[i]))
        bulge = arc_value(arcs, i)
        if abs(bulge) > 1e-6:
            path = ArcPath.from_chord(poly[i], poly[(i + 1) % n], -bulge)  # contour anti-horaire : extérieur = droite
            pts = path.samples(0.2)
            out.extend(tuple(p) for p in pts[1:-1])
    return out


# --------------------------------------------------------------------------- murs + ouvertures

def opening_dims(o, wall_h):
    kind = o["type"]
    shape = o.get("shape", "rect")
    w = o["width"]
    if shape == "round":
        sill = o.get("sill", 1.2 if kind == "window" else 0.0)
        return sill, w, w, shape
    sill = o.get("sill", 0.9 if kind == "window" else 0.0)
    h = o.get("height", 1.25 if kind == "window" else 2.0 if kind == "garage" else 2.1)
    h = min(h, wall_h - sill - 0.05)
    return sill, h, w, shape


def opening_cutter(bm_out, o, t, wall_h, M_world):
    sill, h, w, shape = opening_dims(o, wall_h)
    depth = t * 3 + 0.2
    if shape == "round":
        part = cyl_bm(w / 2, w / 2, depth, seg=40)
        transform_bm(part, Matrix.Translation((0, 0, sill + w / 2)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        _merge(bm_out, transform_bm(part, M_world))
        return
    body_h = h - (w / 2 if shape == "arch" else 0)
    _merge(bm_out, transform_bm(box_bm((w, depth, body_h), (0, 0, sill + body_h / 2)), M_world))
    if shape == "arch":
        part = cyl_bm(w / 2, w / 2, depth, seg=32)
        transform_bm(part, Matrix.Translation((0, 0, sill + body_h)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        _merge(bm_out, transform_bm(part, M_world))


def frame_matrix(p2, ang, z):
    return Matrix.Translation((p2.x, p2.y, z)) @ Matrix.Rotation(ang, 4, "Z")


def build_wall(spec, ctx, M, cfg):
    """Mur droit (`from`/`to`) ou courbe (`arc` = flèche, positive à gauche du sens from→to)."""
    name = spec["name"]
    t, h = spec["thickness"], spec.get("height", ctx["wall_h"])
    z0 = ctx["z"] + spec.get("z", 0)
    col, parent = ctx["col"], ctx["empty"]
    path = spec.get("_path")
    if path is None:
        arc = spec.get("arc", 0) or 0
        path = ArcPath.from_chord(spec["from"], spec["to"], arc) if abs(arc) > 1e-6 else StraightPath(spec["from"], spec["to"])

    if path.curved:
        pts = path.samples()
        n = len(pts) - 1
        angs = [path.ang(path.length * i / n) for i in range(n + 1)]
        bm = band_bm(pts, t, h, angs)
        transform_bm(bm, Matrix.Translation((0, 0, z0)))
    else:
        if spec.get("miter"):
            o0, o1, i0, i1 = spec["miter"]
            L = path.length
            bm = prism_bm([(-o0, -t / 2), (L + o1, -t / 2), (L + i1, t / 2), (-i0, t / 2)], h)
        else:
            ext = spec.get("extend", (0, 0))
            x0, x1 = -ext[0], path.length + ext[1]
            bm = box_bm((x1 - x0, t, h), ((x0 + x1) / 2, 0, h / 2))
        transform_bm(bm, frame_matrix(path.a, path.angle, z0))
    wall = mesh_obj(f"wall_{name}", bm, [M["wall"]], col, parent)

    openings = spec.get("openings", [])
    if openings:
        cb = bmesh.new()
        for o in openings:
            opening_cutter(cb, o, t, h, frame_matrix(path.pos(o["at"]), path.ang(o["at"]), z0))
        boolean_cut(wall, cb)
    if not path.curved and not spec.get("miter"):  # pas de chanfrein sur les onglets : il creuserait l'angle
        add_bevel(wall, cfg.get("bevel", 0.012), 2)
        apply_modifiers(wall)
    if spec.get("exterior"):
        mark_facade(wall, path, M)
    box_uv_meters(wall)

    for o in openings:
        oname = o.get("name") or f"{name}_{int(o['at'] * 10)}"
        pos, ang = path.pos(o["at"]), path.ang(o["at"])
        if o["type"] == "window":
            _window(oname, pos, ang, o, t, z0, h, ctx, M)
        elif o["type"] == "garage":
            _garage_door(oname, pos, ang, o, t, z0, h, ctx, M, spec.get("exterior", False))
        elif o["type"] == "door" and o.get("leaf", o.get("shape", "rect") == "rect"):
            s_h = o["at"] - o["width"] / 2 + 0.02
            if o.get("leaves", 1) == 2:
                # Porte double : deux vantaux de demi-largeur, charnières aux deux tableaux, ouverts du même côté.
                half = dict(o, width=o["width"] / 2 - 0.02)
                s_b = o["at"] + o["width"] / 2 - 0.02
                _door(oname, path.pos(s_h), path.ang(s_h), half, z0, h, ctx, M)
                _door(f"{oname}_2", path.pos(s_b), path.ang(s_b) + math.pi, dict(half, open=-o.get("open", 75)), z0, h, ctx, M)
            else:
                _door(oname, path.pos(s_h), path.ang(s_h), o, z0, h, ctx, M)
            _door_frame(oname, pos, ang, o, t, z0, h, ctx, M)
    return wall


def _door_frame(name, pos, ang, o, t, z0, wall_h, ctx, M, cw=0.07, proud=0.015):
    """Chambranle (bois) sur les deux faces du mur : deux montants et une traverse autour de la baie."""
    w = o["width"]
    h = min(o.get("height", 2.1), wall_h - 0.05)
    bm = bmesh.new()
    for side in (-1, 1):
        y = side * (t / 2 + proud / 2)
        for x in (-w / 2 - cw / 2, w / 2 + cw / 2):
            _merge(bm, box_bm((cw, proud, h + cw), (x, y, (h + cw) / 2)))
        _merge(bm, box_bm((w + 2 * cw, proud, cw), (0, y, h + cw / 2)))
    transform_bm(bm, frame_matrix(pos, ang, 0))
    obj = mesh_obj(f"wall_chambranle_{name}", bm, [M["plinth"]], ctx["col"], ctx["empty"])
    obj.location = (0, 0, z0)
    obj["keepMaterial"] = True
    return obj


def mark_facade(wall, path, M):
    """Murs extérieurs : faces tournées vers l'extérieur (et dessus) -> slot 1 = matériau façade ; le reste = intérieur."""
    me = wall.data
    while len(me.materials) < 2:
        me.materials.append(None)
    me.materials[1] = M["facade"]  # le Boolean peut avoir ajouté un slot vide
    while len(me.materials) > 2:
        me.materials.pop()
    mw = wall.matrix_world if wall.parent is None else wall.matrix_basis
    bm = bmesh.new()
    bm.from_mesh(me)
    for f in bm.faces:
        n = (mw.to_3x3() @ f.normal).normalized()
        c = mw @ f.calc_center_median()
        inward = path.left_at(c)
        horiz = Vector((n.x, n.y))
        along = abs(horiz.dot(Vector((inward.y, -inward.x))))  # bouts de mur, tableaux de fenêtres : couleur façade
        f.material_index = 1 if (n.z > 0.7 or horiz.dot(inward) < -0.3 or along > 0.7) else 0
    bm.to_mesh(me)
    bm.free()


def _garage_door(name, pos, ang, o, t, z0, wall_h, ctx, M, exterior):
    sill, h, w, _ = opening_dims(o, wall_h)
    off = -t / 2 + 0.06 if exterior else 0  # au nu extérieur (côté droit du sens du mur)
    root = empty(f"door_garage_{name}", ctx["col"], ctx["empty"], (pos.x, pos.y, z0), ang)
    bm = bmesh.new()
    n = max(4, round(h / 0.5))
    for i in range(n):  # panneaux horizontaux (porte sectionnelle)
        _merge(bm, box_bm((w, 0.05, h / n - 0.012), (0, off, (i + 0.5) * h / n)))
    panel = mesh_obj(f"door_garage_{name}_panel", bm, [M["garage"]], ctx["col"], root)
    box_uv_meters(panel)


def _window(name, pos, ang, o, t, z0, wall_h, ctx, M):
    sill, h, w, shape = opening_dims(o, wall_h)
    col = ctx["col"]
    root = empty(f"window_{name}", col, ctx["empty"], (pos.x, pos.y, z0 + sill), ang)
    f = 0.05
    d = t * 0.6
    fb, gb = bmesh.new(), bmesh.new()
    if shape == "round":
        r = w / 2
        _merge(fb, ring_xz(r, r - f, d), (0, 0, r))
        _merge(fb, box_bm((w - f, d * 0.8, f * 0.6), (0, 0, r)))  # croisillon
        _merge(gb, disc_xz(r - f, 0.02), (0, 0, r))
    elif shape == "arch":
        body = h - w / 2
        for size, c in (((w, d, f), (0, 0, f / 2)), ((f, d, body), (-w / 2 + f / 2, 0, body / 2)),
                        ((f, d, body), (w / 2 - f / 2, 0, body / 2))):
            _merge(fb, box_bm(size, c))
        _merge(fb, ring_xz(w / 2, w / 2 - f, d, 24, 0, math.pi, closed=False), (0, 0, body))
        _merge(gb, box_bm((w - 2 * f, 0.02, body - f), (0, 0, f + (body - f) / 2)))
        _merge(gb, disc_xz(w / 2 - f, 0.02, 24, 0, math.pi), (0, 0, body))
    else:
        for size, c in (((w, d, f), (0, 0, f / 2)), ((w, d, f), (0, 0, h - f / 2)),
                        ((f, d, h), (-w / 2 + f / 2, 0, h / 2)), ((f, d, h), (w / 2 - f / 2, 0, h / 2))):
            _merge(fb, box_bm(size, c))
        if o.get("mullion", w >= 1.3):
            _merge(fb, box_bm((f * 0.8, d * 0.8, h - 2 * f), (0, 0, h / 2)))
        _merge(gb, box_bm((w - 2 * f, 0.02, h - 2 * f), (0, 0, h / 2)))
    frame = mesh_obj(f"window_{name}_frame", fb, [M["frame"]], col, root)
    box_uv_meters(frame)
    glass = mesh_obj(f"window_{name}_glass", gb, [M["glass"]], col, root)
    box_uv_meters(glass)
    return root


def _door(name, hinge, ang, o, z0, wall_h, ctx, M):
    w = o["width"]
    h = min(o.get("height", 2.1), wall_h - 0.05)
    col = ctx["col"]
    root = empty(f"door_{name}", col, ctx["empty"], (hinge.x, hinge.y, z0), ang + math.radians(o.get("open", 75)))
    root["openDeg"] = o.get("open", 75)  # le viewer referme la porte en tournant de -openDeg autour de la charnière
    lw, lh = w - 0.04, h - 0.02
    if o.get("glazed"):
        # Vantail vitré : montants et traverses pleins, un vitrage au centre.
        st, top, bot = 0.24, 0.2, 0.42  # vitrage étroit, comme les portes de séjour des années 80-90
        bm, gb = bmesh.new(), bmesh.new()
        for size, c in (((st, 0.04, lh), (st / 2, 0, lh / 2)), ((st, 0.04, lh), (lw - st / 2, 0, lh / 2)),
                        ((lw - 2 * st, 0.04, top), (lw / 2, 0, lh - top / 2)), ((lw - 2 * st, 0.04, bot), (lw / 2, 0, bot / 2))):
            _merge(bm, box_bm(size, c))
        _merge(gb, box_bm((lw - 2 * st, 0.012, lh - top - bot), (lw / 2, 0, bot + (lh - top - bot) / 2)))
        glass = mesh_obj(f"door_{name}_glass", gb, [M["glass"]], col, root)
        box_uv_meters(glass)
    else:
        bm = box_bm((lw, 0.04, lh), (lw / 2, 0, lh / 2))
    leaf = mesh_obj(f"door_{name}_leaf", bm, [M["door"]], col, root)
    box_uv_meters(leaf)


# --------------------------------------------------------------------------- dalles, escaliers

def poly_prism(poly, z_bottom, z_top):
    bm = bmesh.new()
    verts = [bm.verts.new((x, y, z_bottom)) for x, y in poly]
    face = bm.faces.new(verts)
    bmesh.ops.recalc_face_normals(bm, faces=[face])
    if face.normal.z < 0:
        face.normal_flip()
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    for v in [e for e in ret["geom"] if isinstance(e, bmesh.types.BMVert)]:
        v.co.z = z_top
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def slab_with_holes(name, poly, holes, z_bottom, z_top, mat, ctx, cfg=None):
    bm = poly_prism(poly, z_bottom, z_top)
    obj = mesh_obj(name, bm, [mat], ctx["col"], ctx["empty"])
    if holes:
        hb = bmesh.new()
        for hole in holes:
            _merge(hb, poly_prism(hole, z_bottom - 0.5, z_top + 0.5))
        boolean_cut(obj, hb, "holes")
    box_uv_meters(obj)
    return obj


def build_stairs(spec, ctx, M):
    if spec.get("type") == "spiral":
        return build_spiral_stairs(spec, ctx, M)
    if spec.get("type") == "winder":
        return build_winder_stairs(spec, ctx, M)
    a, b = Vector(spec["from"]), Vector(spec["to"])
    n = spec.get("steps", 15)
    rise = spec.get("rise", ctx["wall_h"] + ctx["slab"])
    width = spec.get("width", 0.95)
    d = b - a
    tread = d.length / n
    ang = math.atan2(d.y, d.x)
    bm = bmesh.new()
    for i in range(n):
        hh = rise * (i + 1) / n
        _merge(bm, box_bm((tread, width, hh), ((i + 0.5) * tread, 0, hh / 2)))
    obj = mesh_obj(f"stairs_{spec['name']}", bm, [M["stairs"]], ctx["col"], ctx["empty"])
    obj.location = (a.x, a.y, ctx["z"])
    obj.rotation_euler.z = ang
    box_uv_meters(obj)
    return obj


# --------------------------------------------------------------------------- escalier balancé (quarts tournants)

def _poly_len(pts):
    return [0.0] + list(__import__("itertools").accumulate((Vector(b) - Vector(a)).length for a, b in zip(pts, pts[1:])))


def _poly_at(pts, cum, s):
    s = max(0.0, min(cum[-1], s))
    for i in range(len(pts) - 1):
        if s <= cum[i + 1] + 1e-9:
            seg = cum[i + 1] - cum[i]
            u = 0.0 if seg < 1e-9 else (s - cum[i]) / seg
            return Vector(pts[i]).lerp(Vector(pts[i + 1]), u), i
    return Vector(pts[-1]), len(pts) - 2


def _poly_param(pts, cum, p):
    """Abscisse curviligne du point de la polyligne le plus proche de p."""
    best, best_s = 1e9, 0.0
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i + 1])
        d = b - a
        L2 = d.length_squared
        u = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p - a).dot(d) / L2))
        q = a + d * u
        if (q - p).length < best:
            best, best_s = (q - p).length, cum[i] + u * math.sqrt(L2)
    return best_s


def _poly_sub(pts, cum, s0, s1):
    out = [_poly_at(pts, cum, s0)[0]]
    for i in range(1, len(pts) - 1):
        if s0 + 1e-6 < cum[i] < s1 - 1e-6:
            out.append(Vector(pts[i]))
    out.append(_poly_at(pts, cum, s1)[0])
    return out


def _ray_hit(origin, through, pts):
    """Intersection de la demi-droite origin→through (au-delà de through) avec la polyligne pts."""
    d = (through - origin)
    best = None
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-12:
            continue
        w = a - origin
        t = (w.x * e.y - w.y * e.x) / den
        u = (w.x * d.y - w.y * d.x) / den
        if t >= 1.0 - 1e-6 and -1e-6 <= u <= 1 + 1e-6 and (best is None or t < best):
            best = t
    return origin + d * best if best is not None else through


def _beam(bm, a, b, za, zb, w, h, mat=0):
    """Poutre droite (limon, main courante) de a(za) à b(zb), section w × h, haut à z."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    d = b - a
    if d.length < 1e-4:
        return
    n = Vector((-d.y, d.x, 0)).normalized() * (w / 2)
    vs = []
    for p, z in ((a, za), (b, zb)):
        for off in (n, -n):
            vs.append(bm.verts.new((p.x + off.x, p.y + off.y, z)))
            vs.append(bm.verts.new((p.x + off.x, p.y + off.y, z - h)))
    # vs : a+top, a+bot, a-top, a-bot, b+top, b+bot, b-top, b-bot
    F = [(0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5)]
    for f in F:
        try:
            face = bm.faces.new([vs[i] for i in f])
            face.material_index = mat
        except ValueError:
            pass


def build_winder_stairs(spec, ctx, M):
    """Escalier balancé : marches ouvertes découpées le long de la ligne de foulée.

    spec : outer / inner / walkline = polylignes (mêmes coins), flightWidth, steps (hauteurs).
    Dans un carré de quart tournant, chaque ligne de nez passe par le coin intérieur (marches
    balancées rayonnantes) ; ailleurs elle est perpendiculaire à la foulée (volée droite).
    """
    O = [tuple(p) for p in spec["outer"]]
    I = [tuple(p) for p in spec["inner"]]
    W = [tuple(p) for p in spec["walkline"]]
    n = spec.get("steps", 15)                       # nombre de hauteurs
    rise = spec.get("rise", ctx["wall_h"] + ctx["slab"])
    fw = spec.get("flightWidth", 0.85)
    tt = spec.get("treadThickness", 0.045)
    cO, cI, cW = _poly_len(O), _poly_len(I), _poly_len(W)
    zone = fw / 2
    cuts = []
    for k in range(n):                              # n-1 marches → n lignes de nez (0 = départ, n-1 = arrivée)
        s = cW[-1] * k / (n - 1)
        p, seg = _poly_at(W, cW, s)
        pivot = None
        for v in range(1, len(W) - 1):
            if abs(s - cW[v]) < zone - 1e-6:
                pivot = Vector(I[v])
        if pivot is not None:
            inner, outer = pivot, _ray_hit(pivot, p, O)
        else:
            d = (Vector(W[seg + 1]) - Vector(W[seg])).normalized()
            nrm = Vector((-d.y, d.x))
            a_, b_ = p + nrm * zone, p - nrm * zone   # bords de la volée, perpendiculaires à la foulée
            da = (a_ - _poly_at(I, cI, _poly_param(I, cI, a_))[0]).length
            db = (b_ - _poly_at(I, cI, _poly_param(I, cI, b_))[0]).length
            inner, outer = (a_, b_) if da < db else (b_, a_)
        cuts.append((_poly_param(I, cI, inner), _poly_param(O, cO, outer)))
    bm = bmesh.new()
    for k in range(n - 1):
        (si0, so0), (si1, so1) = cuts[k], cuts[k + 1]
        poly = _poly_sub(O, cO, so0, so1) + _poly_sub(I, cI, si0, si1)[::-1]
        clean = []
        for q in poly:
            if not clean or (q - clean[-1]).length > 1e-4:
                clean.append(q)
        if len(clean) > 2 and (clean[0] - clean[-1]).length < 1e-4:
            clean.pop()
        pts = [(q.x, q.y) for q in clean]
        if signed_area(pts) < 0:
            pts = pts[::-1]
        z1 = rise * (k + 1) / n
        _merge(bm, poly_prism(pts, z1 - tt, z1))
    # Limons (bois) le long des deux bords, sous les nez de marche ; poteaux aux coins intérieurs.
    hb = lambda k: rise * (k + 1) / n + 0.02  # noqa: E731
    for poly_pts, cum, side in ((O, cO, 1), (I, cI, 0)):
        samples = sorted({(cuts[k][side], hb(k)) for k in range(n - 1)})
        prev = None
        for s_, z_ in samples:
            q = _poly_at(poly_pts, cum, s_)[0]
            if prev is not None and (q - prev[0]).length > 1e-3:
                # suit les coins de la polyligne
                mids = _poly_sub(poly_pts, cum, prev[2], s_)
                zs = [prev[1] + (z_ - prev[1]) * i / (len(mids) - 1) for i in range(len(mids))]
                for (a, za), (b, zb2) in zip(zip(mids, zs), list(zip(mids, zs))[1:]):
                    _beam(bm, a, b, za, zb2, 0.04, 0.24)
            prev = (q, z_, s_)
    obj = mesh_obj(f"stairs_{spec['name']}", bm, [M["stairs"]], ctx["col"], ctx["empty"])
    obj.location = (0, 0, ctx["z"])
    box_uv_meters(obj)
    # Garde-corps de l'escalier (bois) : poteaux aux coins intérieurs + main courante côté jour.
    rb = bmesh.new()
    for v in range(1, len(I) - 1):
        k_at = [k for k in range(n - 1) if abs(cuts[k][0] - cI[v]) < 1e-3]
        top = min((hb(max(k_at)) if k_at else rise) + 0.95, rise + 0.95)  # jamais plus haut que le garde-corps du palier
        _merge(rb, box_bm((0.08, 0.08, top), (I[v][0], I[v][1], top / 2)))
    _merge(rb, box_bm((0.08, 0.08, hb(0) + 0.95), (I[0][0], I[0][1], (hb(0) + 0.95) / 2)))
    rails = spec.get("rails", ["inner"])
    for side_name, poly_pts, cum, side in (("inner", I, cI, 0), ("outer", O, cO, 1)):
        if side_name not in rails:
            continue
        upto = spec.get("outerRailUpTo", cO[-1]) if side == 1 else cI[-1]
        prev = None
        for k in range(n - 1):
            s_ = cuts[k][side]
            if s_ > upto + 1e-6:
                break
            q = _poly_at(poly_pts, cum, s_)[0]
            z_ = hb(k) + 0.9
            if hb(k) > rise - 0.05:  # marche au niveau du palier : le garde-corps de la trémie prend le relais
                break
            _merge(rb, box_bm((0.025, 0.025, 0.9), (q.x, q.y, hb(k) + 0.45)))  # balustre
            if prev is not None and (q - prev[0]).length > 1e-3:
                mids = _poly_sub(poly_pts, cum, prev[2], s_)
                zs = [prev[1] + (z_ - prev[1]) * i / (len(mids) - 1) for i in range(len(mids))]
                for (a, za), (b, zb2) in zip(zip(mids, zs), list(zip(mids, zs))[1:]):
                    _beam(rb, a, b, za, zb2, 0.05, 0.05)
            prev = (q, z_, s_)
    rail = mesh_obj(f"railing_{spec['name']}_escalier", rb, [M["stairs"]], ctx["col"], ctx["empty"])
    rail.location = obj.location
    return obj


def door_marks(lv, fp_raw):
    """Portes du niveau : (centre, direction du mur, largeur), pour couper les plinthes."""
    marks = []
    for w in lv.get("walls", []):
        a, b = Vector(w["from"]), Vector(w["to"])
        d = (b - a).normalized()
        for o in w.get("openings", []):
            if o.get("type") in ("door", "garage"):
                marks.append((a + d * o["at"], d, o["width"]))
    n = len(fp_raw)
    for k, ops in lv.get("edges", {}).items():
        a, b = Vector(fp_raw[int(k)]), Vector(fp_raw[(int(k) + 1) % n])
        d = (b - a).normalized()
        for o in ops:
            if o.get("type") in ("door", "garage") or (o.get("type") == "window" and o.get("sill", 1) < 0.1):
                marks.append((a + d * o["at"], d, o["width"]))
    return marks


def build_plinths(lv, fp_raw, ctx, M, h=0.08, t=0.012):
    """Plinthes le long des murs de chaque pièce (polygones `rooms`), coupées aux portes et portes-fenêtres."""
    marks = door_marks(lv, fp_raw)
    bm = bmesh.new()
    for room in lv.get("rooms", []):
        poly = [Vector(p) for p in room["polygon"]]
        if signed_area([tuple(p) for p in poly]) < 0:
            poly = poly[::-1]
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            L = (b - a).length
            if L < 0.05:
                continue
            d = (b - a) / L
            inward = Vector((-d.y, d.x))
            cuts = []
            for c, dd, w in marks:
                if abs(dd.dot(d)) < 0.9:
                    continue
                rel = c - a
                if abs(rel.x * inward.x + rel.y * inward.y) < 0.3:
                    u = rel.dot(d)
                    cuts.append((u - w / 2 - 0.05, u + w / 2 + 0.05))
            segs, cur = [], 0.0
            for c0, c1 in sorted(cuts):
                if c0 > cur:
                    segs.append((cur, min(c0, L)))
                cur = max(cur, c1)
            if cur < L:
                segs.append((cur, L))
            for u0, u1 in segs:
                if u1 - u0 < 0.04:
                    continue
                p0, p1 = a + d * u0 + inward * (t / 2), a + d * u1 + inward * (t / 2)
                _beam(bm, p0, p1, h, h, t, h)
    if not bm.verts:
        return None
    o = mesh_obj(f"wall_plinth_{ctx['idx']}", bm, [M["plinth"]], ctx["col"], ctx["empty"])
    o.location = (0, 0, ctx["z"])
    o["keepMaterial"] = True
    return o


def build_railing(r, ctx, M):
    """Garde-corps. style « wood » : lisses haute et basse + balustres (bois) ; sinon vitre."""
    if "from" in r:
        a, b = Vector(r["from"]), Vector(r["to"])
    else:
        a = Vector(r["at"])
        ang = math.radians(r.get("rot", 0))
        b = a + Vector((math.cos(ang), math.sin(ang))) * r["length"]
    h = r.get("height", 1.0)
    L = (b - a).length
    ang = math.atan2(b.y - a.y, b.x - a.x)
    bm = bmesh.new()
    if r.get("style", "glass") == "wood":
        _merge(bm, box_bm((L, 0.06, 0.05), (L / 2, 0, h - 0.025)))       # main courante
        _merge(bm, box_bm((L, 0.04, 0.04), (L / 2, 0, 0.08)))           # lisse basse
        for x in (0.04, L - 0.04):
            _merge(bm, box_bm((0.08, 0.08, h), (x, 0, h / 2)))           # poteaux
        nb = max(1, int(L / r.get("spacing", 0.12)))
        for i in range(1, nb):
            _merge(bm, box_bm((0.025, 0.025, h - 0.1), (L * i / nb, 0, 0.05 + (h - 0.1) / 2)))
        mat = M["stairs"]
    else:
        _merge(bm, box_bm((L, 0.03, h), (L / 2, 0, h / 2)))
        mat = M["glass"]
    o = mesh_obj(f"railing_{r['name']}", bm, [mat], ctx["col"], ctx["empty"])
    o.location = (a.x, a.y, ctx["z"])
    o.rotation_euler.z = ang
    return o


def build_spiral_stairs(spec, ctx, M):
    """Escalier hélicoïdal : marches en secteur + fût central + main courante hélicoïdale (garde-corps)."""
    c = Vector(spec["center"])
    r = spec.get("radius", 0.9)
    n = spec.get("steps", 14)
    turn = math.radians(spec.get("turn", 300))
    a0 = math.radians(spec.get("startAngle", 0))
    rise = spec.get("rise", ctx["wall_h"] + ctx["slab"])
    tread_t = spec.get("treadThickness", 0.06)
    seg = 4
    bm = bmesh.new()
    for i in range(n):
        th0, th1 = a0 + turn * i / n, a0 + turn * (i + 1) / n
        z1 = rise * (i + 1) / n
        arc = [(math.cos(th0 + (th1 - th0) * k / seg), math.sin(th0 + (th1 - th0) * k / seg)) for k in range(seg + 1)]
        pts = [(0.05 * arc[0][0], 0.05 * arc[0][1])] + [(r * x, r * y) for x, y in arc] + [(0.05 * arc[-1][0], 0.05 * arc[-1][1])]
        _merge(bm, poly_prism(pts, z1 - tread_t, z1))
    _merge(bm, cyl_bm(0.07, 0.07, rise + 0.9, (0, 0, (rise + 0.9) / 2), 24), smooth=True)
    obj = mesh_obj(f"stairs_{spec['name']}", bm, [M["stairs"]], ctx["col"], ctx["empty"])
    obj.location = (c.x, c.y, ctx["z"])
    box_uv_meters(obj)
    rb = bmesh.new()
    k_n = max(16, n * 3)
    prev = None
    for k in range(k_n + 1):
        a = a0 + turn * k / k_n
        p = Vector((math.cos(a) * (r - 0.03), math.sin(a) * (r - 0.03), rise * k / k_n + 0.9))
        if prev is not None:
            seg_v = p - prev
            m = Matrix.Translation((prev + p) / 2) @ seg_v.to_track_quat("Z", "Y").to_matrix().to_4x4()
            _merge(rb, transform_bm(cyl_bm(0.022, 0.022, seg_v.length + 0.01, seg=8), m), smooth=True)
        prev = p
    for k in range(0, n + 1, 2):  # balustres
        a = a0 + turn * k / n
        _merge(rb, cyl_bm(0.012, 0.012, 0.9, (math.cos(a) * (r - 0.03), math.sin(a) * (r - 0.03), rise * k / n + 0.45), 8))
    rail = mesh_obj(f"railing_{spec['name']}_spiral", rb, [M["metal"]], ctx["col"], ctx["empty"])
    rail.location = obj.location
    return obj


# --------------------------------------------------------------------------- toits

def rect_of(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return [min(xs), min(ys), max(xs), max(ys)]


def solid_roof_obj(name, faces_pts, th, ctx, M, bevel=True):
    """Pans de toit (polygones 3D) -> un objet épaissi vers le bas (équivalent Solidify), normales vers le haut."""
    bm = bmesh.new()
    vcache = {}

    def V(p):
        key = tuple(round(c, 5) for c in p)
        if key not in vcache:
            vcache[key] = bm.verts.new(p)
        return vcache[key]

    for pts in faces_pts:
        vs = []
        for p in pts:
            v = V(p)
            if v not in vs:
                vs.append(v)
        if len(vs) >= 3:
            bm.faces.new(vs)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:
        for f in bm.faces:
            f.normal_flip()
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=th)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm, [M["roof"]], ctx["col"], ctx["empty"])
    if bevel:
        add_bevel(o, 0.012, 2)
        apply_modifiers(o)
    box_uv_meters(o)
    return o


def prism_wall_obj(name, poly_uz, axis, fixed_val, thickness, ctx, M, sign=1):
    """Pignon / remplissage : polygone (u, z) dans le plan vertical `axis = fixed_val`, extrudé vers l'intérieur."""
    bm = bmesh.new()

    def P(u, z, off):
        return (fixed_val + off, u, z) if axis == "x" else (u, fixed_val + off, z)

    v1 = [bm.verts.new(P(u, z, 0)) for u, z in poly_uz]
    v2 = [bm.verts.new(P(u, z, -sign * thickness)) for u, z in poly_uz]
    bm.faces.new(v1)
    bm.faces.new(v2[::-1])
    n = len(poly_uz)
    for k in range(n):
        bm.faces.new([v1[k], v1[(k + 1) % n], v2[(k + 1) % n], v2[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(name, bm, [M["facade"]], ctx["col"], ctx["empty"])
    box_uv_meters(o)
    return o


def build_roof_part(r, rect, top_z, ctx, M, wall_t, prefix="roof", gable_prefix="wall_gable"):
    """Un toit sur un rectangle [x0,y0,x1,y1] (nu extérieur des murs). Retourne (objets, géométrie utile)."""
    kind = r.get("type", "gable")
    x0, y0, x1, y1 = rect
    ov, rise, th = r.get("overhang", 0.5), r.get("rise", 2.4), r.get("thickness", 0.12)
    out = []
    if kind == "flat":
        ov = r.get("overhang", 0.1)
        parapet = r.get("parapet", 0.0)
        poly = [(x0 - ov, y0 - ov), (x1 + ov, y0 - ov), (x1 + ov, y1 + ov), (x0 - ov, y1 + ov)]
        out.append(slab_with_holes(f"{prefix}_flat", poly, [], top_z, top_z + th, M["roof"], ctx))
        if parapet > 0:
            pt = r.get("parapetThickness", 0.2)
            inner = [(x0 - ov + pt, y0 - ov + pt), (x1 + ov - pt, y0 - ov + pt), (x1 + ov - pt, y1 + ov - pt), (x0 - ov + pt, y1 + ov - pt)]
            o = mesh_obj(f"{gable_prefix}_parapet", poly_prism(poly, top_z, top_z + th + parapet), [M["facade"]], ctx["col"], ctx["empty"])
            boolean_cut(o, poly_prism(inner, top_z - 1, top_z + th + parapet + 1), "inner")
            box_uv_meters(o)
            out.append(o)
        return out, {"kind": kind, "ridge_z": top_z + th + parapet}

    axis = r.get("ridgeAxis", "x" if (x1 - x0) >= (y1 - y0) else "y")
    if axis == "x":
        u0, u1, v0, v1 = x0, x1, y0, y1
        def P(u, v, z): return (u, v, z)  # noqa: E704
    else:
        u0, u1, v0, v1 = y0, y1, x0, x1
        def P(u, v, z): return (v, u, z)  # noqa: E704
    half, mid = (v1 - v0) / 2, (v1 + v0) / 2
    wall_axis = "x" if axis == "x" else "y"  # les pignons sont dans les plans u = u0 / u = u1

    if kind == "shed":
        # Appentis : pente unique ; `low` = côté bas ("front" = v min, soit -Y si ridgeAxis = x ; "back" = v max)
        low_front = r.get("low", "front") == "front"
        slope = rise / (v1 - v0)
        va, vb = (v0 - ov, v1 + ov) if low_front else (v1 + ov, v0 - ov)
        z_a = top_z - ov * slope + th
        z_b = top_z + rise + ov * slope + th
        quad = [P(u0 - ov, va, z_a), P(u1 + ov, va, z_a), P(u1 + ov, vb, z_b), P(u0 - ov, vb, z_b)]
        out.append(solid_roof_obj(f"{prefix}_shed", [quad], th, ctx, M))
        v_low, v_high = (v0, v1) if low_front else (v1, v0)
        tri = [(v_low, top_z), (v_high, top_z), (v_high, top_z + rise - 0.02)]
        for i, u in enumerate((u0, u1) if r.get("infill", True) else ()):
            out.append(prism_wall_obj(f"{gable_prefix}_shed_{'ab'[i]}", tri, wall_axis, u, wall_t, ctx, M, -1 if i == 0 else 1))
        return out, {"kind": kind, "ridge_z": z_b}

    slope = rise / half
    z_eave = top_z - ov * slope + th
    z_ridge = top_z + rise + th
    geo = {"kind": kind, "axis": axis, "P": P, "u": (u0, u1), "v": (v0, v1), "mid": mid, "slope": slope,
           "top_z": top_z, "th": th, "ridge_z": z_ridge}

    if kind == "hip":
        # Croupe : 4 pans à pente égale ; le faîtage est raccourci de `half` à chaque bout.
        hip_in = r.get("hipInset", half)
        ra, rb = u0 + hip_in, u1 - hip_in
        if rb < ra:
            ra = rb = (u0 + u1) / 2
        e_ov = ov
        E = [P(u0 - e_ov, v0 - ov, z_eave), P(u1 + e_ov, v0 - ov, z_eave), P(u1 + e_ov, v1 + ov, z_eave), P(u0 - e_ov, v1 + ov, z_eave)]
        R0, R1 = P(ra, mid, z_ridge), P(rb, mid, z_ridge)
        faces = [[E[0], E[1], R1, R0], [E[2], E[3], R0, R1], [E[1], E[2], R1], [E[3], E[0], R0]]
        o = solid_roof_obj(f"{prefix}_hip", faces, th, ctx, M)
        out.append(o)
        geo["objects"] = {"front": o, "back": o}
        return out, geo

    # Deux pans (gable) + pignons triangulaires
    objs = {}
    for v_eave, nm in ((v0 - ov, "front"), (v1 + ov, "back")):
        q = [P(u0 - ov, v_eave, z_eave), P(u1 + ov, v_eave, z_eave), P(u1 + ov, mid, z_ridge), P(u0 - ov, mid, z_ridge)]
        objs[nm] = solid_roof_obj(f"{prefix}_{nm}", [q], th, ctx, M)
        out.append(objs[nm])
    geo["objects"] = objs
    gt = r.get("gableThickness", wall_t)
    hh, dz = half - 0.1, 0.1 * slope  # légèrement plus petit que le toit : pas de z-fighting
    tri = [(mid - hh, top_z), (mid + hh, top_z), (mid, top_z + rise - dz)]
    skip = set(r.get("skipGables", []))  # "a" (début de l'axe) / "b" (fin) : pignon noyé dans un autre toit
    for i, u in enumerate((u0, u1) if r.get("infill", True) else ()):
        if "ab"[i] in skip:
            continue
        out.append(prism_wall_obj(f"{gable_prefix}_{'ab'[i]}", tri, wall_axis, u, gt, ctx, M, -1 if i == 0 else 1))
    return out, geo


def build_dormer(d, geo, idx, ctx, M, prefix):
    """Lucarne à deux pans sur un pan (front/back) d'un toit gable/hip, + trou dans le toit (Boolean)."""
    P, slope = geo["P"], geo["slope"]
    v0, v1 = geo["v"]
    mid = geo["mid"]
    front = d.get("side", "front") == "front"
    w, hgt = d.get("width", 1.3), d.get("height", 1.2)
    u = d["at"]
    setback = d.get("setback", 0.5)
    sgn = 1 if front else -1  # sens vers le faîtage
    v_face = v0 + setback if front else v1 - setback
    z_base = geo["top_z"] + setback * slope
    z_top = z_base + hgt
    pitch = d.get("pitch", 0.8)
    z_rd = z_top + (w / 2 + 0.1) * pitch
    depth = min(abs(mid - v_face), (z_rd - geo["top_z"]) / slope - setback + 0.1)
    v_back = v_face + sgn * depth
    lo_v, hi_v = sorted((v_face, v_back))
    wt = 0.12
    name = d.get("name") or str(idx)

    def box_uvz(ua, ub, va, vb, za, zb):
        us, vs = sorted((ua, ub)), sorted((va, vb))
        c = P((us[0] + us[1]) / 2, (vs[0] + vs[1]) / 2, (za + zb) / 2)
        s = P(us[1] - us[0], vs[1] - vs[0], zb - za)
        return box_bm(s, c)

    walls = mesh_obj(f"wall_dormer_{name}", box_uvz(u - w / 2, u + w / 2, lo_v, hi_v, z_base - 0.4, z_top), [M["facade"]], ctx["col"], ctx["empty"])
    hollow = box_uvz(u - w / 2 + wt, u + w / 2 - wt, lo_v + (wt if front else -1), hi_v + (1 if front else -wt), z_base - 1.0, z_top - 0.02)
    boolean_cut(walls, hollow, "hollow")
    win_w = min(d.get("windowWidth", w - 0.4), w - 2 * wt - 0.05)
    win_h = min(d.get("windowHeight", hgt - 0.3), hgt - 0.15)
    sill_z = z_base + 0.1
    boolean_cut(walls, box_uvz(u - win_w / 2, u + win_w / 2, v_face - 0.3, v_face + 0.3, sill_z, sill_z + win_h), "win")
    box_uv_meters(walls)
    # fronton triangulaire
    tri = [(u - w / 2, z_top), (u + w / 2, z_top), (u, z_rd - 0.05)]
    gbm = bmesh.new()
    va = [gbm.verts.new(P(uu, v_face, zz)) for uu, zz in tri]
    vb = [gbm.verts.new(P(uu, v_face + sgn * wt, zz)) for uu, zz in tri]
    gbm.faces.new(va)
    gbm.faces.new(vb[::-1])
    for k in range(3):
        gbm.faces.new([va[k], va[(k + 1) % 3], vb[(k + 1) % 3], vb[k]])
    bmesh.ops.recalc_face_normals(gbm, faces=gbm.faces[:])
    gab = mesh_obj(f"wall_dormer_{name}_gable", gbm, [M["facade"]], ctx["col"], ctx["empty"])
    box_uv_meters(gab)
    # mini toit à 2 pans, faîtage perpendiculaire au faîtage principal
    ovd = 0.12
    vf, vbk = v_face - sgn * ovd, v_back
    za = z_top - ovd * pitch + 0.06
    faces = [[P(u - w / 2 - ovd, vf, za), P(u, vf, z_rd), P(u, vbk, z_rd), P(u - w / 2 - ovd, vbk, za)],
             [P(u, vf, z_rd), P(u + w / 2 + ovd, vf, za), P(u + w / 2 + ovd, vbk, za), P(u, vbk, z_rd)]]
    solid_roof_obj(f"{prefix}_dormer_{name}", faces, 0.06, ctx, M, bevel=False)
    # fenêtre de la lucarne
    p2 = Vector(P(u, v_face + sgn * wt / 2, 0)[:2])
    ang = 0.0 if geo["axis"] == "x" else math.pi / 2
    _window(f"dormer_{name}", p2, ang, {"type": "window", "width": win_w, "height": win_h, "sill": 0.0, "mullion": False},
            wt, sill_z, 10, ctx, M)
    # trou dans le pan principal (on voit l'intérieur de la lucarne depuis les combles)
    roof_obj = geo["objects"]["front" if front else "back"]
    boolean_cut(roof_obj, box_uvz(u - w / 2 + wt, u + w / 2 - wt, lo_v + (wt if front else -0.5), hi_v + (0.5 if front else -wt),
                                  z_base - 0.6, z_top - 0.05), f"dormer_{idx}")
    box_uv_meters(roof_obj)


def build_chimney(c, idx, ridge_z, base_z, ctx, M):
    x, y = c["at"]
    sx, sy = c.get("size", [0.6, 0.5])
    top = c.get("top", ridge_z + c.get("aboveRidge", 0.6))
    bm = box_bm((sx, sy, top - base_z), (x, y, (base_z + top) / 2))
    _merge(bm, box_bm((sx + 0.1, sy + 0.1, 0.08), (x, y, top + 0.04)))
    o = mesh_obj(f"wall_chimney_{c.get('name', idx)}", bm, [M["facade"]], ctx["col"], ctx["empty"])
    box_uv_meters(o)
    return o


def build_roofs(roof_cfg, footprint, top_z, ctx, M, wall_t, prefix="roof", gable_prefix="wall_gable"):
    parts = roof_cfg if isinstance(roof_cfg, list) else [roof_cfg]
    results = []
    for i, r in enumerate(parts):
        if r.get("type", "gable") == "none":
            continue
        nm = r.get("name")
        pfx = f"{prefix}_{nm}" if nm else (prefix if len(parts) == 1 else f"{prefix}_{i}")
        gpfx = f"{gable_prefix}_{nm}" if nm else (gable_prefix if len(parts) == 1 else f"{gable_prefix}_{i}")
        rect = r.get("rect") or rect_of(footprint)
        base = ctx["z"] + r["z"] if "z" in r else top_z + r.get("zOffset", 0)
        objs, geo = build_roof_part(r, rect, base, ctx, M, wall_t, pfx, gpfx)
        for k, d in enumerate(r.get("dormers", [])):
            if geo.get("kind") in ("gable", "hip"):
                build_dormer(d, geo, k, ctx, M, pfx)
        results.append(geo)
    return results


# --------------------------------------------------------------------------- mobilier

def rbox(bm, size, center, radius=0.05, mat=0, seg=3):
    t = box_bm(size)
    r = max(0.002, min(radius, min(size) / 2 - 0.002))
    bmesh.ops.bevel(t, geom=t.verts[:] + t.edges[:], offset=r, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES")
    _merge(bm, t, center, mat, smooth=True)


def cyl(bm, r1, r2, depth, center, mat=0, seg=32):
    _merge(bm, cyl_bm(r1, r2, depth, seg=seg), center, mat, smooth=True)


def blob(bm, radius, center, mat=0):
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=2, radius=radius)
    _merge(bm, t, center, mat, smooth=True)


# Repère local : origine au sol, centre de l'objet ; face avant = -Y ; fond/tête = +Y.
def furn_sofa(bm):
    rbox(bm, (2.6, 0.95, 0.34), (0, 0, 0.27), 0.1)
    rbox(bm, (2.6, 0.24, 0.55), (0, 0.37, 0.6), 0.11)
    rbox(bm, (0.22, 0.95, 0.4), (-1.2, 0, 0.52), 0.1)
    rbox(bm, (0.95, 0.75, 0.34), (0.825, -0.8, 0.27), 0.1)
    for x in (-0.72, 0.35):
        rbox(bm, (1.0, 0.7, 0.14), (x, -0.08, 0.47), 0.06)
    rbox(bm, (0.85, 1.4, 0.14), (0.825, -0.42, 0.47), 0.06)
    for x in (-1.2, 1.2):
        for y in (-0.38, 0.38):
            rbox(bm, (0.05, 0.05, 0.12), (x, y, 0.06), 0.01, mat=1, seg=1)


def furn_coffee_table(bm):
    cyl(bm, 0.45, 0.45, 0.04, (0, 0, 0.36))
    cyl(bm, 0.22, 0.06, 0.34, (0, 0, 0.17), mat=1)


def furn_dining_table(bm):
    rbox(bm, (1.8, 0.9, 0.05), (0, 0, 0.725), 0.02)
    for x in (-0.8, 0.8):
        for y in (-0.36, 0.36):
            rbox(bm, (0.06, 0.06, 0.7), (x, y, 0.35), 0.01, mat=1, seg=1)


def furn_bed(bm):
    """Lit 160 × 200 : cadre bois sur pieds, matelas, couette qui retombe, oreillers, plaid, tête de lit capitonnée."""
    W, L = 1.66, 2.06
    rbox(bm, (W, L, 0.16), (0, 0, 0.22), 0.025, mat=3, seg=2)                    # cadre (bois clair)
    for x in (-W / 2 + 0.06, W / 2 - 0.06):
        for y in (-L / 2 + 0.06, L / 2 - 0.12):
            rbox(bm, (0.06, 0.06, 0.14), (x, y, 0.07), 0.01, mat=1, seg=1)       # pieds
    rbox(bm, (1.6, 2.0, 0.2), (0, -0.01, 0.4), 0.06, mat=2, seg=3)              # matelas
    rbox(bm, (1.7, 1.55, 0.06), (0, -0.26, 0.52), 0.03, mat=0, seg=3)           # couette (dessus)
    for x in (-0.84, 0.84):
        rbox(bm, (0.03, 1.55, 0.3), (x, -0.26, 0.4), 0.015, mat=0, seg=2)       # couette qui retombe
    rbox(bm, (1.7, 0.03, 0.3), (0, -1.035, 0.4), 0.015, mat=0, seg=2)
    rbox(bm, (1.7, 0.22, 0.09), (0, 0.49, 0.535), 0.04, mat=2, seg=3)           # revers du drap
    for x in (-0.4, 0.4):
        rbox(bm, (0.66, 0.42, 0.16), (x, 0.76, 0.6), 0.075, mat=2, seg=4)       # oreillers
        rbox(bm, (0.6, 0.36, 0.13), (x * 0.95, 0.66, 0.64), 0.06, mat=0, seg=3)  # coussins déco
    rbox(bm, (1.72, 0.5, 0.035), (0, -0.78, 0.565), 0.015, mat=4, seg=2)         # plaid au pied
    rbox(bm, (1.76, 0.08, 1.05), (0, 1.07, 0.525), 0.03, mat=3, seg=2)          # tête de lit (cadre)
    for k in range(6):                                                           # capitons verticaux
        x = -0.72 + k * 0.288
        rbox(bm, (0.27, 0.06, 0.62), (x, 1.02, 0.78), 0.03, mat=0, seg=3)


def furn_tv_unit(bm):
    rbox(bm, (1.8, 0.4, 0.4), (0, 0, 0.3), 0.03)
    for x in (-0.8, 0.8):
        rbox(bm, (0.05, 0.3, 0.1), (x, 0, 0.05), 0.01, mat=1, seg=1)
    rbox(bm, (1.3, 0.04, 0.75), (0, 0.1, 0.95), 0.015, mat=1)


def furn_plant(height):
    def f(bm):
        cyl(bm, 0.15, 0.2, 0.32, (0, 0, 0.16), mat=3)
        cyl(bm, 0.03, 0.025, height * 0.5, (0, 0, 0.32 + height * 0.25), mat=1, seg=8)
        for x, y, z, r in ((0, 0, 0.72, 0.3), (0.16, 0.1, 0.55, 0.22), (-0.15, -0.08, 0.6, 0.24), (0.02, -0.05, 0.9, 0.2)):
            blob(bm, r * height / 1.2, (x, y, 0.32 + z * height * 0.75), mat=4)
    return f


def furn_chair(bm):
    rbox(bm, (0.45, 0.45, 0.05), (0, 0, 0.45), 0.02)
    rbox(bm, (0.45, 0.04, 0.45), (0, 0.2, 0.7), 0.02)
    for x in (-0.19, 0.19):
        for y in (-0.19, 0.19):
            rbox(bm, (0.035, 0.035, 0.45), (x, y, 0.225), 0.008, mat=1, seg=1)


def furn_armchair(bm):
    rbox(bm, (0.8, 0.8, 0.3), (0, 0, 0.3), 0.08)
    rbox(bm, (0.8, 0.18, 0.5), (0, 0.31, 0.6), 0.08)
    for x in (-0.33, 0.33):
        rbox(bm, (0.14, 0.8, 0.25), (x, 0, 0.55), 0.06)
    for x in (-0.33, 0.33):
        for y in (-0.33, 0.33):
            rbox(bm, (0.04, 0.04, 0.15), (x, y, 0.075), 0.01, mat=1, seg=1)


FURNITURE_BUILDERS = {
    "sofa_01": furn_sofa, "coffee_table_01": furn_coffee_table, "dining_table_01": furn_dining_table,
    "bed_01": furn_bed, "tv_unit_01": furn_tv_unit, "plant_01": furn_plant(1.4), "plant_02": furn_plant(0.9),
    "chair_01": furn_chair, "armchair_01": furn_armchair,
}

_FILE_MESHES: dict = {}


def load_furniture_mesh(item):
    """Importe public/models/furniture/<file> UNE seule fois -> mesh partagé (origine au sol, centré, face avant -Y)."""
    fid = item["id"]
    if fid in _FILE_MESHES:
        return _FILE_MESHES[fid]
    path = os.path.join(FURNITURE_DIR, item["file"])
    if not os.path.exists(path):
        print(f"[plan_to_house] ⚠ {item['file']} absent (lancer `npm run assets`) : meuble factice pour {fid}")
        _FILE_MESHES[fid] = None
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        for o in new:
            bpy.data.objects.remove(o)
        _FILE_MESHES[fid] = None
        return None
    bm = bmesh.new()
    mat_list: list = []
    for o in meshes:  # fusion de toutes les pièces en un seul mesh, transformations appliquées
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(o.matrix_world)
        offset = len(mat_list)
        mat_list.extend(o.data.materials)
        for f in tmp.faces:
            f.material_index += offset
        mesh_tmp = bpy.data.meshes.new("_tmp")
        tmp.to_mesh(mesh_tmp)
        tmp.free()
        bm.from_mesh(mesh_tmp)
        bpy.data.meshes.remove(mesh_tmp)
    bm.transform(Matrix.Rotation(math.radians(item.get("fileRotation", 0)), 4, "Z") @ Matrix.Scale(item.get("fileScale", 1.0), 4))

    def bounds():
        xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]  # noqa: E702
        return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

    if item.get("fitDimensions"):
        x0, x1, y0, y1, z0, z1 = bounds()
        w, h, d = item["dimensions"]
        bm.transform(Matrix.Scale(min(w / max(1e-6, x1 - x0), d / max(1e-6, y1 - y0), h / max(1e-6, z1 - z0)), 4))
    x0, x1, y0, y1, z0, z1 = bounds()
    bm.transform(Matrix.Translation((-(x0 + x1) / 2, -(y0 + y1) / 2, -z0)))
    mesh = bpy.data.meshes.new(f"furniture_mesh_{fid}")
    bm.to_mesh(mesh)
    bm.free()
    tint_names = set(item.get("tintMaterials", []))
    for m in mat_list:
        if m is not None and m.name in tint_names and not m.name.startswith("tint"):
            m.name = f"tint_{m.name}"
        mesh.materials.append(m)
    for o in new:
        bpy.data.objects.remove(o)
    _FILE_MESHES[fid] = mesh
    return mesh


def build_furniture(spec, ctx, M, catalog, used):
    fid = spec["id"]
    item = next((i for i in catalog if i["id"] == fid), None)
    n = used.get(fid, 0)
    used[fid] = n + 1
    name = spec.get("name") or (f"furniture_{fid}" if n == 0 else f"furniture_{fid}_{n + 1}")
    if not name.startswith("furniture_"):
        name = "furniture_" + name
    mesh = load_furniture_mesh(item) if item and item.get("file") else None
    if mesh is not None:
        obj = bpy.data.objects.new(name, mesh)  # données LIÉES : un seul mesh exporté pour N copies
        link(obj, ctx["col"])
        obj.parent = ctx["empty"]
    else:
        bm = bmesh.new()
        builder = FURNITURE_BUILDERS.get(fid)
        # Matériaux : 0 = tint (variante), 1 = pieds/sombre, 2 = tissu clair, 3 = pot, 4 = feuillage
        slot_mats = [M["tint"], M["leg"], M["light"], M["pot"], M["leaf"]]
        if builder:
            builder(bm)
        else:
            w, hh, d = item["dimensions"] if item else (1, 1, 1)
            rbox(bm, (w, d, hh), (0, 0, hh / 2), 0.05)
        obj = mesh_obj(name, bm, slot_mats, ctx["col"], ctx["empty"])
    obj.location = (spec["at"][0], spec["at"][1], ctx["z"] + spec.get("z", 0))
    obj.rotation_euler.z = math.radians(spec.get("rot", 0))
    obj["furnitureId"] = fid
    return obj


# --------------------------------------------------------------------------- assemblage

def footprint_walls(footprint, thickness, edges, arcs=None, skip=()):
    """Murs extérieurs : la face EXTÉRIEURE suit le contour (anti-horaire). Arêtes courbes via `arcs`."""
    n = len(footprint)
    out = []
    arcs = arcs or {}
    skip = {int(s) for s in skip}
    inner = inset_polygon(footprint, thickness)
    for i in range(n):
        if i in skip:
            continue
        p, q = Vector(footprint[i]), Vector(footprint[(i + 1) % n])
        openings = [dict(o) for o in edges.get(str(i), [])]
        bulge = arc_value(arcs, i)
        if abs(bulge) > 1e-6:
            path = ArcPath.from_chord(p, q, -bulge).offset(thickness / 2)
            out.append({"name": f"ext_{i}", "_path": path, "thickness": thickness, "openings": openings, "exterior": True})
            continue
        d = (q - p).normalized()
        inward = Vector((-d.y, d.x))  # normale gauche = intérieur pour un polygone anti-horaire
        off = inward * (thickness / 2)
        c, L = p + off, (q - p).length
        # Angles en onglet : la face extérieure s'arrête au sommet du contour, la face intérieure au sommet
        # du contour décalé -> jonction propre quel que soit l'angle (saillant ou rentrant), sans chevauchement.
        e_in0 = -(Vector(inner[i]) - c).dot(d)
        e_in1 = (Vector(inner[(i + 1) % n]) - c).dot(d) - L
        miter = [0.0, 0.0, e_in0, e_in1]
        if (i - 1) % n in skip:  # voisin absent (annexe) : bout droit prolongé comme avant
            miter[0] = miter[2] = thickness / 2
        if (i + 1) % n in skip:
            miter[1] = miter[3] = thickness / 2
        out.append({
            "name": f"ext_{i}", "from": list(c), "to": list(q + off), "thickness": thickness,
            "miter": miter, "openings": openings, "exterior": True,
        })
    return out


def inset_polygon(poly, dist):
    """Polygone décalé vers l'intérieur (anti-horaire), avec angles vifs (miter)."""
    n = len(poly)
    res = []
    for i in range(n):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % n])
        d1, d2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
        bis = (n1 + n2).normalized()
        res.append(tuple(p1 + bis * dist / max(0.2, bis.dot(n1))))
    return res


def ccw(poly):
    poly = [tuple(p) for p in poly]
    if signed_area(poly) < 0:
        print("[plan_to_house] ⚠ contour en sens horaire : inversé (attention, les index d'arêtes `edges` changent).")
        return poly[::-1]
    return poly


def build_annex(a, ctx0, M, catalog, used, cfg, ext_t, S):
    """Annexe de plain-pied (garage, véranda, cellier) : rectangle + murs + dalle + plafond + toit propre."""
    name = a["name"]
    x0, y0, x1, y1 = a["rect"]
    fp = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    h = a.get("height", 2.5)
    t = a.get("wallThickness", ext_t)
    ctx = dict(ctx0, wall_h=h)
    slab_with_holes(f"floor_{name}", fp, [], ctx["z"] - S, ctx["z"] + a.get("floorOffset", 0), M["floor"], ctx, cfg)
    for w in footprint_walls(fp, t, a.get("edges", {}), skip=a.get("skipEdges", [])):
        w["name"] = f"{name}_{w['name']}"
        build_wall(w, ctx, M, cfg)
    slab_with_holes(f"ceiling_{name}", inset_polygon(fp, t), [], ctx["z"] + h - 0.02, ctx["z"] + h, M["ceiling"], ctx, cfg)
    build_roofs(a.get("roof", {"type": "flat"}), fp, ctx["z"] + h, ctx, M, t, prefix=f"roof_{name}", gable_prefix=f"wall_{name}_gable")
    for f in a.get("furniture", []):
        build_furniture(f, ctx, M, catalog, used)


def build(plan, M, catalog):
    cfg = {"bevel": plan.get("bevel", 0.012)}
    H = plan.get("wallHeight", 2.5)
    S = plan.get("slab", 0.2)
    ext_t = plan.get("outerWall", 0.25)
    int_t = plan.get("innerWall", 0.1)
    level_collection("scene")
    report = {"levels": []}
    used: dict[str, int] = {}
    z = 0.0
    top_ctx = top_footprint = None
    top_z = 0.0
    contexts = []

    ground = plan.get("groundLevel", 0)  # index du niveau au niveau du terrain (1 s'il y a un sous-sol)
    z = -sum(lv.get("height", H) + S for lv in plan["levels"][:ground])
    n_levels = len(plan["levels"])
    for idx, lv in enumerate(plan["levels"]):
        col = level_collection(f"level_{idx}")
        lh = lv.get("height", H)
        if idx > 0:
            z = contexts[-1]["z"] + contexts[-1]["wall_h"] + S
        root = empty(f"level_{idx}", col)
        ctx = {"col": col, "empty": root, "z": z, "wall_h": lh, "slab": S, "idx": idx}
        contexts.append(ctx)
        fp_raw = ccw(lv.get("footprint", plan.get("footprint")))
        arcs = lv.get("edgeArcs", {} if "footprint" in lv else plan.get("edgeArcs", {}))
        fp = densify_polygon(fp_raw, arcs)
        holes = [[tuple(p) for p in h] for h in lv.get("stairwell", [])]

        # Dalle du niveau (sol). Aux étages, elle est encastrée DANS les murs extérieurs (pas de bandeau visible en façade).
        ow = lv.get("outerWall", ext_t)
        slab_poly = fp if idx == 0 else inset_polygon(fp, ow - 0.01)
        slab_with_holes(f"floor_slab_{idx}", slab_poly, holes, z - S, z, M["floor"], ctx, cfg)
        if idx > 0:
            prev = contexts[idx - 1]  # plafond du niveau inférieur, enfant du niveau inférieur
            slab_with_holes(f"ceiling_{idx - 1}", slab_poly, holes, prev["z"] + prev["wall_h"] - 0.02, prev["z"] + prev["wall_h"], M["ceiling"], prev, cfg)
        for w in footprint_walls(fp_raw, ow, lv.get("edges", {}), arcs):
            if idx < n_levels - 1:
                w["height"] = lh + S  # le mur extérieur monte jusqu'au plancher du dessus
            build_wall(w, ctx, M, cfg)
        for w in lv.get("walls", []):
            w = dict(w)
            w.setdefault("thickness", int_t)
            build_wall(w, ctx, M, cfg)
        for s in lv.get("stairs", []):
            build_stairs(s, ctx, M)
        if plan.get("plinths", True):
            build_plinths(lv, fp_raw, ctx, M)
        for r in lv.get("railings", []):
            build_railing(r, ctx, M)
        for f in lv.get("furniture", []):
            build_furniture(f, ctx, M, catalog, used)
        for k, cpy in enumerate(lv.get("canopies", [])):  # auvents / marquises (toit seul, sans murs)
            cpy = dict(cpy, infill=False)
            build_roofs(cpy, [], z, ctx, M, ow, prefix=f"roof_canopy_{cpy.get('name', k)}", gable_prefix=f"wall_canopy_{k}")
        if idx == ground:
            for a in plan.get("annexes", []):
                build_annex(a, ctx, M, catalog, used, cfg, ext_t, S)
        top_ctx, top_footprint, top_z = ctx, fp, z + lh

        rooms = []  # Rapport pièces -> surface / volume (à copier dans properties.json)
        for room in lv.get("rooms", []):
            area = shoelace(room["polygon"])
            entry = {"id": room["id"], "name": room["name"], "area": round(area, 1), "volume": round(area * lh, 1)}
            if room.get("habitable") is False:
                entry["habitable"] = False
            rooms.append(entry)
        report["levels"].append({
            "index": idx, "name": lv.get("name", f"Niveau {idx}"), "ceilingHeight": lh,
            "area": round(shoelace(fp), 1), "rooms": rooms,
        })

    # Plafond du dernier niveau + toit(s) + cheminées (dans le dernier niveau : ils se masquent avec lui)
    ceil_poly = inset_polygon(top_footprint, plan.get("outerWall", ext_t))
    slab_with_holes(f"ceiling_{top_ctx['idx']}", ceil_poly, [], top_z - 0.02, top_z, M["ceiling"], top_ctx, cfg)
    geos = build_roofs(plan.get("roof", {"type": "gable"}), top_footprint, top_z, top_ctx, M, ext_t)
    ridge_z = max([g.get("ridge_z", top_z) for g in geos] or [top_z])
    for i, c in enumerate(plan.get("chimneys", [])):
        build_chimney(c, i, ridge_z, top_z - 0.5, top_ctx, M)

    # Terrain (socle de maquette) + point d'apparition
    root0 = contexts[0]
    pad_bm = bmesh.new()
    cyl(pad_bm, plan.get("padRadius", 15), plan.get("padRadius", 15), 0.1, (0, 0, -0.06), seg=96)
    pad = mesh_obj("terrain_pad", pad_bm, [M["terrain"]], root0["col"], root0["empty"])
    box_uv_meters(pad)
    sp = plan.get("spawn", {"at": [0, 0], "yaw": 0})
    empty("spawn_start", root0["col"], root0["empty"], (sp["at"][0], sp["at"][1], 0), math.radians(sp.get("yaw", 0)))
    return report


# --------------------------------------------------------------------------- export + vignette

def export_glb(path, draco=True):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    kwargs = dict(
        filepath=path, export_format="GLB", export_apply=False, export_yup=True,
        export_cameras=False, export_lights=False, export_extras=True,
        export_draco_mesh_compression_enable=draco, export_draco_mesh_compression_level=6,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        kwargs.pop("export_draco_mesh_compression_level", None)
        bpy.ops.export_scene.gltf(**kwargs)


def render_preview(path, view="front", samples=16, size=(960, 600)):
    """Vignette Cycles CPU (aucun GPU requis), vue 3/4 avant-gauche : contrôle visuel + image pour la liste des biens."""
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and not o.name.startswith("terrain")]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) / 2
    radius = (hi - lo).length / 2
    cam = bpy.data.objects.new("preview_cam", bpy.data.cameras.new("preview_cam"))
    cam.data.lens = 35
    scene.collection.objects.link(cam)
    dirs = {"front": Vector((-0.75, -1.0, 0.62)), "back": Vector((0.8, 1.0, 0.6)), "top": Vector((-0.15, -0.3, 1.0))}
    d = dirs.get(view, dirs["front"]).normalized()
    cam.location = center + d * radius * 2.6
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    sun = bpy.data.objects.new("preview_sun", bpy.data.lights.new("preview_sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("preview_world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.78, 0.84, 0.92, 1)
    bg.inputs[1].default_value = 0.9
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in (cam, sun):
        bpy.data.objects.remove(o)


def main():
    plan_path, out_path, flags = parse_args()
    with open(plan_path, encoding="utf-8") as fh:
        plan = json.load(fh)
    catalog_path = os.path.join(ROOT, "public", "data", "furniture.json")
    catalog = json.load(open(catalog_path, encoding="utf-8"))["items"] if os.path.exists(catalog_path) else []

    clean_scene()
    M = mats()
    for key, hex_color in plan.get("look", {}).get("colors", {}).items():  # couleurs réelles (vignette + Blender)
        if key in M:
            b = M[key].node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*srgb_to_linear(hex_color), 1)
    report = build(plan, M, catalog)

    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    export_glb(out_path, draco="--no-draco" not in flags)
    exports = os.path.join(ROOT, "blender", "exports")
    os.makedirs(exports, exist_ok=True)
    base = plan.get("id") or os.path.splitext(os.path.basename(out_path))[0]
    with open(os.path.join(exports, f"{base}.levels.json"), "w", encoding="utf-8") as fh:
        json.dump(report["levels"], fh, ensure_ascii=False, indent=2)
    if "--blend" in flags:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(exports, f"{base}.blend"))
    print(f"[plan_to_house] {out_path} : {os.path.getsize(out_path) / 1024:.0f} Ko, {tris} polygones")
    print(f"[plan_to_house] niveaux/pièces pour properties.json -> blender/exports/{base}.levels.json")
    if "--preview" in flags:
        png = os.path.join(exports, f"{base}.png")
        render_preview(png, view=next((f[7:] for f in flags if f.startswith("--view=")), "front"))
        print(f"[plan_to_house] vignette -> {png}")


if __name__ == "__main__":
    main()
