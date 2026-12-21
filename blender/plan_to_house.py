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

Modules : house_kit (briques de géométrie), house_openings (portes, fenêtres, volets), house_finishes (murs et sols par
pièce, plinthes, seuils), house_roof (toits, gouttières), house_outside (soubassement, marches, parcelle).
"""
from __future__ import annotations

import json
import math
import os
import sys

import bpy  # doit être importé AVANT bmesh/mathutils quand on utilise le module pip `bpy`
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from house_finishes import build_plinths, build_room_floors, build_switches, build_thresholds, paint_rooms  # noqa: E402
from house_kit import (  # noqa: E402
    ArcPath, StraightPath, _beam, _merge, add_bevel, apply_modifiers, arc_value, band_bm, blob, boolean_cut, box_bm, box_uv_meters, ccw,
    cyl, cyl_bm, densify_polygon, empty, frame_matrix, inset_polygon, level_collection, link, material, mesh_obj, poly_prism, prism_bm,
    rbox, shoelace, signed_area, slab_with_holes, srgb_to_linear, transform_bm,
)
from house_openings import build_door, build_garage_door, build_window, opening_cutter  # noqa: E402
from house_outside import GROUND_Z, build_base, build_site, build_steps  # noqa: E402
from house_roof import build_braces, build_chimney, build_eaves, build_roofs, trim_roofs  # noqa: E402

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


def mats():
    # Les matériaux wall/floor/roof sont REMPLACÉS par le viewer web (sauf custom prop keepMaterial).
    return {
        "wall": material("wall_default", "#f2efe9", 0.9),          # murs intérieurs (peinture)
        "facade": material("facade_default", "#e6dccb", 0.95),    # face extérieure (crépi) : matériau « façade » du viewer
        "floor": material("floor_default", "#cfae82", 0.6),
        "ceiling": material("ceiling_default", "#fafafa", 0.95),
        "roof": material("roof_default", "#b5593a", 0.8),
        "stairs": material("stairs_wood", "#b99468", 0.6),
        # Boiseries : le site les repeint d'après le nom de matière (WOODWORK dans src/three/house/Surfaces.ts).
        "door": material("door_wood", "#a27850", 0.55),
        "front_door": material("front_door_wood", "#a27850", 0.55),
        "shutter": material("shutter_wood", "#efece5", 0.55),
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


# --------------------------------------------------------------------------- murs + ouvertures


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
        add_bevel(wall, cfg.get("bevel", 0.012), 2, sharp=joined_corners(spec, path, t, ctx.get("walls", [])))
        apply_modifiers(wall)
    exterior = spec.get("exterior", False)
    if exterior:
        mark_facade(wall, path, M)
    paint_rooms(wall, path, t, ctx.get("rooms", []), M, exterior)
    box_uv_meters(wall)

    for o in openings:
        oname = o.get("name") or f"{name}_{int(o['at'] * 10)}"
        pos, ang = path.pos(o["at"]), path.ang(o["at"])
        if o["type"] == "window":
            build_window(oname, pos, ang, o, t, z0, h, ctx, M)
        elif o["type"] == "garage":
            build_garage_door(oname, pos, ang, o, t, z0, h, ctx, M, exterior)
        elif o["type"] == "door" and o.get("leaf", o.get("shape", "rect") == "rect"):
            build_door(oname, path, o, t, z0, h, ctx, M, exterior)
    return wall


def joined_corners(spec, path, t, walls, reach=0.006):
    """Coins de bout de mur appuyés contre un autre mur : arrondis, ils creuseraient une rainure dans l'angle de la pièce."""
    d = (path.b - path.a).normalized()
    side = Vector((-d.y, d.x)) * (t / 2)
    ext = spec.get("extend", (0, 0))
    corners = [end + s for end in (path.a - d * ext[0], path.b + d * ext[1]) for s in (side, -side)]

    def leans(p, other):
        a, b = Vector(other["from"]), Vector(other["to"])
        axis = (b - a).normalized()
        along = (p - a).dot(axis)
        away = abs((p - a).cross(axis))
        return -reach <= along <= (b - a).length + reach and away <= other["thickness"] / 2 + reach
    others = [w for w in walls if w["name"] != spec["name"]]
    return [(p.x, p.y) for p in corners if any(leans(p, w) for w in others)]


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


# --------------------------------------------------------------------------- dalles, escaliers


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


# --------------------------------------------------------------------------- mobilier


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
        ctx = {"col": col, "empty": root, "z": z, "wall_h": lh, "slab": S, "idx": idx, "rooms": lv.get("rooms", [])}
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
        outer = footprint_walls(fp_raw, ow, lv.get("edges", {}), arcs)
        inner = [{"thickness": int_t, **w} for w in lv.get("walls", [])]
        ctx["walls"] = [w for w in outer + inner if "from" in w and not w.get("arc")]
        for w in outer:
            if idx < n_levels - 1:
                w["height"] = lh + S  # le mur extérieur monte jusqu'au plancher du dessus
            build_wall(w, ctx, M, cfg)
        for w in inner:
            build_wall(w, ctx, M, cfg)
        for s in lv.get("stairs", []):
            build_stairs(s, ctx, M)
        build_room_floors(lv, holes, ctx)
        build_thresholds(lv, fp_raw, ctx, int_t, ow)
        build_switches(lv, fp_raw, ctx)
        if plan.get("plinths", True):
            build_plinths(lv, fp_raw, ctx, M, int_t, ow)
        for r in lv.get("railings", []):
            build_railing(r, ctx, M)
        for f in lv.get("furniture", []):
            build_furniture(f, ctx, M, catalog, used)
        for k, cpy in enumerate(lv.get("canopies", [])):  # auvents / marquises (toit seul, sans murs)
            cpy = dict(cpy, infill=False)
            build_roofs(cpy, [], z, ctx, M, ow, prefix=f"roof_canopy_{cpy.get('name', k)}", gable_prefix=f"wall_canopy_{k}")
            build_braces(cpy, z, ctx, M)
        if idx == ground:
            build_base(fp, ctx, M)
            build_steps(lv, fp_raw, ctx)
            build_site(plan.get("site"), ctx, M)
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
    trim_roofs(top_ctx, inset_polygon(top_footprint, plan.get("outerWall", ext_t) - 0.01), top_z)
    build_eaves(geos, plan.get("roof", {}), top_ctx, M, GROUND_Z)
    ridge_z = max([g.get("ridge_z", top_z) for g in geos] or [top_z])
    for i, c in enumerate(plan.get("chimneys", [])):
        build_chimney(c, i, ridge_z, top_z, top_ctx, M)  # part du plafond : jamais de bloc dans une pièce

    # Point d'apparition
    root0 = contexts[0]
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
