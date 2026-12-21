"""
Finitions intérieures : murs et sols séparés pièce par pièce, seuils, plinthes, interrupteurs.

Le site peut ainsi repeindre UNE pièce : chaque face de mur porte le matériau `wall_default@<id de pièce>`, chaque sol
de pièce est un objet `floor_room_<id>` de matériau `floor_default@<id de pièce>`.
"""
from __future__ import annotations

import math

import bmesh
from mathutils import Vector

from house_kit import _beam, _merge, box_bm, box_uv_meters, frame_matrix, inset_polygon, lib, material, mesh_obj, signed_area, slab_with_holes, transform_bm
from house_openings import joinery_offset

WALL_COLOR = "#f2efe9"
FLOOR_COLOR = "#cfae82"
FLOOR_LIFT = 0.003          # sol de pièce posé sur la dalle : assez pour éviter le scintillement
SWITCH_Z = 1.1


def inside(poly, x, y) -> bool:
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def room_at(rooms, p):
    return next((r["id"] for r in rooms if inside([tuple(q) for q in r["polygon"]], p.x, p.y)), None)


def paint_rooms(wall, path, t, rooms, M, exterior):
    """Coupe les faces d'un mur droit aux limites des pièces et donne à chacune le matériau de sa pièce."""
    if path.curved or not rooms:
        return
    me = wall.data
    left = Vector((-path.dir.y, path.dir.x))
    cuts = set()
    for r in rooms:
        for p in r["polygon"]:
            rel = Vector(p) - path.a
            u, v = rel.dot(path.dir), rel.dot(left)
            if 0.02 < u < path.length - 0.02 and abs(v) < t / 2 + 0.12:
                cuts.add(round(u, 3))
    bm = bmesh.new()
    bm.from_mesh(me)
    y_split = joinery_offset(t) if exterior else None
    planes = [(path.a + path.dir * u, path.dir) for u in sorted(cuts)]
    if y_split is not None:
        planes.append((path.a + left * y_split, left))   # l'ébrasement intérieur des baies prend la peinture de la pièce
    for co, no in planes:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(co.x, co.y, 0), plane_no=(no.x, no.y, 0))
    slots = {m.name: i for i, m in enumerate(me.materials) if m}
    facade = slots.get("facade_default", -1)
    for f in bm.faces:
        n, c = f.normal, f.calc_center_median()
        side = Vector((n.x, n.y))
        along = Vector((c.x, c.y)) - path.a
        v = along.dot(left)
        reveal = exterior and v > y_split and -0.01 < along.dot(path.dir) < path.length + 0.01 and (abs(side.dot(path.dir)) > 0.7 or n.z < -0.7)
        if exterior and not reveal and f.material_index == facade:
            continue
        if abs(n.z) > 0.7 and not reveal:
            continue
        probe = Vector((c.x, c.y)) + (left * (t / 2 + 0.07 - v) if reveal else side * 0.07)
        room = room_at(rooms, probe)
        if room is None:
            if reveal:
                f.material_index = slots.get("wall_default", 0)
            continue
        key = f"wall_default@{room}"
        if key not in slots:
            me.materials.append(material(key, WALL_COLOR, 0.9))
            slots[key] = len(me.materials) - 1
        f.material_index = slots[key]
    bm.to_mesh(me)
    bm.free()


def build_room_floors(lv, holes, ctx):
    """Un sol fin par pièce : le site lui donne son propre revêtement."""
    for r in lv.get("rooms", []):
        poly = [tuple(p) for p in r["polygon"]]
        if signed_area(poly) < 0:
            poly = poly[::-1]
        mat = material(f"floor_default@{r['id']}", FLOOR_COLOR, 0.6)
        slab_with_holes(f"floor_room_{r['id']}", poly, holes, ctx["z"], ctx["z"] + FLOOR_LIFT, mat, ctx)


# --------------------------------------------------------------------------- repères des portes

def openings_on_floor(lv, fp_raw):
    """Baies qui descendent au sol : (centre, direction du mur, largeur, ouverture, mur extérieur ?)."""
    out = []
    for w in lv.get("walls", []):
        a, b = Vector(w["from"]), Vector(w["to"])
        d = (b - a).normalized()
        out += [(a + d * o["at"], d, o["width"], o, False) for o in w.get("openings", []) if o.get("type") in ("door", "garage")]
    n = len(fp_raw)
    for k, ops in lv.get("edges", {}).items():
        a, b = Vector(fp_raw[int(k)]), Vector(fp_raw[(int(k) + 1) % n])
        d = (b - a).normalized()
        out += [(a + d * o["at"], d, o["width"], o, True) for o in ops
                if o.get("type") in ("door", "garage") or (o.get("type") == "window" and o.get("sill", 1) < 0.1)]
    return out


def room_edges(lv):
    """Bords des pièces : (début, direction, longueur, normale vers l'intérieur de la pièce, id)."""
    for room in lv.get("rooms", []):
        poly = [Vector(p) for p in room["polygon"]]
        if signed_area([tuple(p) for p in poly]) < 0:
            poly = poly[::-1]
        for a, b in zip(poly, poly[1:] + poly[:1]):
            length = (b - a).length
            if length >= 0.05:
                d = (b - a) / length
                yield a, d, length, Vector((-d.y, d.x)), room["id"]


def wall_test(lv, fp_raw, int_t, ext_t):
    """Rend la question « ce point est-il dans un mur ? » : une cloison du niveau, ou au-delà du nu intérieur des façades."""
    inner = inset_polygon(fp_raw, ext_t)
    walls = [(Vector(w["from"]), Vector(w["to"]), w.get("thickness", int_t)) for w in lv.get("walls", [])]

    def test(p):
        if not inside(inner, p.x, p.y):
            return True
        for a, b, t in walls:
            d = (b - a).normalized()
            rel = p - a
            if -t / 2 <= rel.dot(d) <= (b - a).length + t / 2 and abs(rel.dot(Vector((-d.y, d.x)))) <= t / 2 + 0.005:
                return True
        return False
    return test


def build_plinths(lv, fp_raw, ctx, M, int_t, ext_t, h=0.08, t=0.012, reach=0.45):
    """Plinthes le long des murs de chaque pièce, coupées aux portes et portes-fenêtres. Rien devant un placard ouvert."""
    marks = openings_on_floor(lv, fp_raw)
    in_wall = wall_test(lv, fp_raw, int_t, ext_t)
    bm = bmesh.new()
    for a, d, length, inward, _ in room_edges(lv):
        cuts = []
        for c, dd, w, _o, _ext in marks:
            rel = c - a
            if abs(dd.dot(d)) >= 0.9 and abs(rel.dot(inward)) < reach:
                u = rel.dot(d)
                cuts.append((u - w / 2 - 0.07, u + w / 2 + 0.07))
        segs, cur = [], 0.0
        for c0, c1 in sorted(cuts):
            if c0 > cur:
                segs.append((cur, min(c0, length)))
            cur = max(cur, c1)
        if cur < length:
            segs.append((cur, length))
        for u0, u1 in segs:
            if u1 - u0 >= 0.04 and in_wall(a + d * ((u0 + u1) / 2) - inward * 0.03):
                _beam(bm, a + d * u0 + inward * (t / 2), a + d * u1 + inward * (t / 2), h, h, t, h)
    if not bm.verts:
        bm.free()
        return
    o = mesh_obj(f"wall_plinth_{ctx['idx']}", bm, [M["plinth"]], ctx["col"], ctx["empty"])
    o.location = (0, 0, ctx["z"])
    o["keepMaterial"] = True


def build_thresholds(lv, fp_raw, ctx, int_t, ext_t):
    """Barres de seuil entre deux pièces ; seuil de pierre sous les portes extérieures."""
    metal, stone = bmesh.new(), bmesh.new()
    for c, d, w, o, exterior in openings_on_floor(lv, fp_raw):
        m = frame_matrix(c, math.atan2(d.y, d.x), 0)
        if exterior and o["type"] == "door":
            _merge(stone, transform_bm(box_bm((w, ext_t / 2 + 0.16, 0.012), (0, -0.06 + ext_t / 4, 0.004)), m))
        elif not exterior:
            _merge(metal, transform_bm(box_bm((w - 0.03, 0.036, 0.007), (0, 0, 0.0025)), m))
    for name, bm, mat in (("seuils", metal, "steel"), ("seuils_pierre", stone, "concrete")):
        if not bm.verts:
            bm.free()
            continue
        obj = mesh_obj(f"floor_{name}_{ctx['idx']}", bm, [lib(mat)], ctx["col"], ctx["empty"])
        obj.location = (0, 0, ctx["z"])
        obj["keepMaterial"] = True
        box_uv_meters(obj)


def build_switches(lv, fp_raw, ctx, gap=0.17):
    """Interrupteurs à côté des portes intérieures, côté poignée, dans chaque pièce desservie."""
    bm = bmesh.new()
    edges = list(room_edges(lv))
    for c, d, w, o, exterior in openings_on_floor(lv, fp_raw):
        if o["type"] != "door" or str(o.get("name", "")).startswith("placard"):
            continue
        for a, e, length, inward, _ in edges:
            rel = c - a
            if abs(e.dot(d)) < 0.99 or abs(rel.dot(inward)) > 0.45:
                continue
            latch = 1 if o.get("leaves", 1) == 1 else -1
            u = rel.dot(e) + e.dot(d) * latch * (w / 2 + gap)
            if not 0.09 < u < length - 0.09 or not 0 < rel.dot(e) < length:
                continue
            m = frame_matrix(a + e * u, math.atan2(e.y, e.x), 0)
            _merge(bm, transform_bm(box_bm((0.08, 0.009, 0.08), (0, 0.0045, SWITCH_Z)), m))
            _merge(bm, transform_bm(box_bm((0.05, 0.005, 0.05), (0, 0.011, SWITCH_Z)), m))
    if not bm.verts:
        bm.free()
        return
    obj = mesh_obj(f"wall_interrupteurs_{ctx['idx']}", bm, [lib("plastic")], ctx["col"], ctx["empty"])
    obj.location = (0, 0, ctx["z"])
    obj["keepMaterial"] = True
