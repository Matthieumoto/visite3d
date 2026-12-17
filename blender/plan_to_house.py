#!/usr/bin/env python3
"""
plan_to_house.py : fiche "plan" (JSON) -> maison 3D vide, nommée selon la convention du projet -> .glb

Usage (Blender installé) :
    blender -b -P blender/plan_to_house.py -- blender/plans/maison-temoin.json public/models/maison-temoin.glb
Usage (module Python `bpy`, sans Blender installé) :
    pip install bpy && python blender/plan_to_house.py blender/plans/maison-temoin.json public/models/maison-temoin.glb

Options (après les 2 chemins) :  --blend  enregistre aussi le .blend à côté (dans blender/exports/)
                                  --no-draco  désactive la compression Draco

Conventions (détail dans docs/CONVENTIONS.md) :
  - repère plan : X = droite, Y = fond de la maison, Z = haut ; la FAÇADE est du côté -Y (vue "Face" de Blender)
  - un Empty `level_N` par niveau, parent de tout ce qui lui appartient
  - wall_* / floor_* / ceiling_* / roof_* / door_* / window_* / stairs_* / railing_* / furniture_* / spawn_*
  - UV en mètres (1 unité UV = 1 m) pour que les textures PBR aient la bonne échelle
Les outils internes de Blender sont utilisés pour des formes moins « cubiques » : Boolean (ouvertures,
arcs), Bevel (arêtes adoucies), Solidify (dalles, toit), bevel/sphères pour le mobilier.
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


# --------------------------------------------------------------------------- utilitaires

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    flags = {a for a in argv if a.startswith("--")}
    paths = [a for a in argv if not a.startswith("--")]
    if len(paths) < 2:
        sys.exit("Usage : plan_to_house.py <plan.json> <sortie.glb> [--blend] [--no-draco]")
    return paths[0], paths[1], flags


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


_MATS: dict[str, bpy.types.Material] = {}


def material(name: str, color="#cccccc", roughness=0.8, metallic=0.0, alpha=1.0):
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    h = color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Metallic"].default_value = metallic
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    m.diffuse_color = (*lin, alpha)
    _MATS[name] = m
    return m


def mats():
    # Les matériaux wall/floor/roof sont REMPLACÉS par le viewer web (sauf custom prop keepMaterial).
    return {
        "wall": material("wall_default", "#f2efe9", 0.9),
        "floor": material("floor_default", "#cfae82", 0.6),
        "ceiling": material("ceiling_default", "#fafafa", 0.95),
        "roof": material("roof_default", "#b5593a", 0.8),
        "stairs": material("stairs_wood", "#b99468", 0.6),
        "door": material("door_wood", "#e9e4da", 0.6),
        "frame": material("frame_alu", "#3a3d42", 0.5, 0.4),
        "glass": material("glass", "#cfe4f2", 0.05, 0.1, 0.28),
        "terrain": material("terrain_pad", "#e9ecef", 1.0),
        "leg": material("legs_dark", "#2b2d30", 0.6),
        "tint": material("tint_body", "#44474c", 0.9),
        "pot": material("pot_clay", "#d8d2c6", 0.9),
        "leaf": material("tint_leaves", "#4f7a46", 0.8),
        "light": material("fabric_light", "#f7f5f0", 0.95),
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
    for m in mats_:
        if m.name not in [x.name for x in mesh.materials if x]:
            mesh.materials.append(m)
    bpy.data.meshes.remove(old)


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


def box_uv_meters(obj, smooth=False):
    """Projection UV « boîte » en mètres, calculée après les modifiers."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            p = l.vert.co
            l[uv].uv = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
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


def shoelace(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2


# --------------------------------------------------------------------------- murs

def wall_frame(a, b, thickness, extend=(0.0, 0.0)):
    a, b = Vector(a), Vector(b)
    d = b - a
    length = d.length
    return a, math.atan2(d.y, d.x), length, extend


def build_wall(spec, level_ctx, M, cfg):
    name = spec["name"]
    a, ang, length, ext = wall_frame(spec["from"], spec["to"], spec["thickness"], spec.get("extend", (0, 0)))
    t, h = spec["thickness"], level_ctx["wall_h"]
    z0 = level_ctx["z"]
    col, parent = level_ctx["col"], level_ctx["empty"]

    x0, x1 = -ext[0], length + ext[1]
    bm = box_bm((x1 - x0, t, h), ((x0 + x1) / 2, 0, h / 2))
    wall = mesh_obj(f"wall_{name}", bm, [M["wall"]], col, parent)
    wall.location = (a.x, a.y, z0)
    wall.rotation_euler.z = ang

    # Ouvertures : un seul objet "cutter" Boolean pour toutes les ouvertures du mur.
    openings = spec.get("openings", [])
    if openings:
        cb = bmesh.new()
        for o in openings:
            sill = o.get("sill", 0.9 if o["type"] == "window" else 0.0)
            oh = o.get("height", 1.25 if o["type"] == "window" else 2.1)
            w = o["width"]
            at = o["at"]
            shape = o.get("shape", "rect")
            body_h = oh - (w / 2 if shape == "arch" else 0)
            part = box_bm((w, t * 3 + 0.2, body_h), (at, 0, sill + body_h / 2))
            _merge(cb, part)
            if shape == "arch":
                part = bmesh.new()
                bmesh.ops.create_cone(part, cap_ends=True, segments=32, radius1=w / 2, radius2=w / 2, depth=t * 3 + 0.2)
                bmesh.ops.rotate(part, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, "X"), verts=part.verts)
                for v in part.verts:
                    v.co += Vector((at, 0, sill + body_h))
                _merge(cb, part)
        cutter = mesh_obj(f"_cut_{name}", cb, [], col)
        cutter.location, cutter.rotation_euler.z = wall.location, ang
        bm_mod = wall.modifiers.new("cut", "BOOLEAN")
        bm_mod.object = cutter
        bm_mod.operation = "DIFFERENCE"
        bm_mod.solver = "EXACT"
        add_bevel(wall, cfg.get("bevel", 0.012), 2)
        apply_modifiers(wall)
        bpy.data.objects.remove(cutter)
    else:
        add_bevel(wall, cfg.get("bevel", 0.012), 2)
        apply_modifiers(wall)
    box_uv_meters(wall)

    # Menuiseries
    dirv = Vector((math.cos(ang), math.sin(ang)))
    for o in openings:
        oname = o.get("name") or f"{name}_{int(o['at'] * 10)}"
        pos = a + dirv * o["at"]
        if o["type"] == "window":
            _window(oname, pos, ang, o, t, z0, level_ctx, M)
        elif o["type"] == "door":
            _door(oname, a, dirv, ang, o, z0, level_ctx, M)
    return wall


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


def _window(name, pos, ang, o, t, z0, ctx, M):
    sill, h, w = o.get("sill", 0.9), o.get("height", 1.25), o["width"]
    col = ctx["col"]
    root = empty(f"window_{name}", col, ctx["empty"], (pos.x, pos.y, z0 + sill), ang)
    f = 0.05
    fb = bmesh.new()
    for size, c in (((w, t * 0.6, f), (0, 0, f / 2)), ((w, t * 0.6, f), (0, 0, h - f / 2)),
                    ((f, t * 0.6, h), (-w / 2 + f / 2, 0, h / 2)), ((f, t * 0.6, h), (w / 2 - f / 2, 0, h / 2))):
        _merge(fb, box_bm(size, c))
    frame = mesh_obj(f"window_{name}_frame", fb, [M["frame"]], col, root)
    box_uv_meters(frame)
    gb = box_bm((w - 2 * f, 0.02, h - 2 * f), (0, 0, h / 2))
    glass = mesh_obj(f"window_{name}_glass", gb, [M["glass"]], col, root)
    box_uv_meters(glass)


def _door(name, a, dirv, ang, o, z0, ctx, M):
    w, h = o["width"], o.get("height", 2.1)
    col = ctx["col"]
    hinge = a + dirv * (o["at"] - w / 2 + 0.02)
    root = empty(f"door_{name}", col, ctx["empty"], (hinge.x, hinge.y, z0), ang + 1.3)  # vantail ouvert ~75°
    bm = box_bm((w - 0.04, 0.04, h - 0.02), ((w - 0.04) / 2, 0, (h - 0.02) / 2))
    leaf = mesh_obj(f"door_{name}_leaf", bm, [M["door"]], col, root)
    box_uv_meters(leaf)


# --------------------------------------------------------------------------- dalles, escaliers, toit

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


def slab_with_holes(name, poly, holes, z_bottom, z_top, mat, ctx, cfg):
    bm = poly_prism(poly, z_bottom, z_top)
    obj = mesh_obj(name, bm, [mat], ctx["col"], ctx["empty"])
    if holes:
        hb = bmesh.new()
        for hole in holes:
            _merge(hb, poly_prism(hole, z_bottom - 0.5, z_top + 0.5))
        cutter = mesh_obj("_cut_" + name, hb, [], ctx["col"])
        m = obj.modifiers.new("holes", "BOOLEAN")
        m.object, m.operation, m.solver = cutter, "DIFFERENCE", "EXACT"
        apply_modifiers(obj)
        bpy.data.objects.remove(cutter)
    box_uv_meters(obj)
    return obj


def build_stairs(spec, ctx, M):
    a, b = Vector(spec["from"]), Vector(spec["to"])
    n = spec.get("steps", 15)
    rise = spec.get("rise", ctx["wall_h"] + ctx["slab"])
    width = spec.get("width", 0.95)
    d = b - a
    tread = d.length / n
    ang = math.atan2(d.y, d.x)
    bm = bmesh.new()
    for i in range(n):
        h = rise * (i + 1) / n
        _merge(bm, box_bm((tread, width, h), ((i + 0.5) * tread, 0, h / 2)))
    obj = mesh_obj(f"stairs_{spec['name']}", bm, [M["stairs"]], ctx["col"], ctx["empty"])
    obj.location = (a.x, a.y, ctx["z"])
    obj.rotation_euler.z = ang
    box_uv_meters(obj)
    return obj


def build_roof(cfg, footprint, top_z, ctx, M):
    r = cfg
    xs, ys = [p[0] for p in footprint], [p[1] for p in footprint]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    ov, rise, th = r.get("overhang", 0.5), r.get("rise", 2.4), r.get("thickness", 0.12)
    axis = r.get("ridgeAxis", "x" if (maxx - minx) >= (maxy - miny) else "y")
    if r.get("type", "gable") == "flat":
        poly = [(minx - ov, miny - ov), (maxx + ov, miny - ov), (maxx + ov, maxy + ov), (minx - ov, maxy + ov)]
        o = slab_with_holes("roof_flat", poly, [], top_z, top_z + th, M["roof"], ctx, {})
        return [o]
    out = []
    if axis == "x":
        half, mid = (maxy - miny) / 2, (maxy + miny) / 2
        span0, span1 = minx - ov, maxx + ov
        def P(u, v, z):  # u = long axis, v = across
            return (u, v, z)
        lo, hi = miny - ov, maxy + ov
    else:
        half, mid = (maxx - minx) / 2, (maxx + minx) / 2
        span0, span1 = miny - ov, maxy + ov
        def P(u, v, z):
            return (v, u, z)
        lo, hi = minx - ov, maxx + ov
    slope = rise / half
    # Le toit est posé SUR les murs : sa sous-face (épaisseur `th` vers le bas) touche le haut des murs.
    z_eave = top_z - ov * slope + th
    z_ridge = top_z + rise + th
    for side, (v_eave, name) in enumerate(((lo, "roof_front"), (hi, "roof_back"))):
        bm = bmesh.new()
        q = [bm.verts.new(P(span0, v_eave, z_eave)), bm.verts.new(P(span1, v_eave, z_eave)),
             bm.verts.new(P(span1, mid, z_ridge)), bm.verts.new(P(span0, mid, z_ridge))]
        f = bm.faces.new(q if side == 0 else q[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=[f])
        if f.normal.z < 0:
            f.normal_flip()
        bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=th)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(name, bm, [M["roof"]], ctx["col"], ctx["empty"])
        add_bevel(o, 0.012, 2)
        apply_modifiers(o)
        box_uv_meters(o)
        out.append(o)
    # Pignons (triangles pleins, matériau mur)
    t = r.get("gableThickness", 0.25)
    for i, (u0, name) in enumerate(((minx if axis == "x" else miny, "wall_gable_a"), (maxx if axis == "x" else maxy, "wall_gable_b"))):
        sign = 1 if i == 1 else -1
        bm = bmesh.new()
        u_in = u0 - sign * t
        # Légèrement plus petit que le pan de toit pour ne pas le percer (évite le z-fighting).
        hh, dz = half - 0.1, 0.1 * slope
        ids = [P(u0, mid - hh, top_z), P(u0, mid + hh, top_z), P(u0, mid, top_z + rise - dz)]
        ids2 = [P(u_in, mid - hh, top_z), P(u_in, mid + hh, top_z), P(u_in, mid, top_z + rise - dz)]
        v1 = [bm.verts.new(p) for p in ids]
        v2 = [bm.verts.new(p) for p in ids2]
        bm.faces.new(v1)
        bm.faces.new(v2[::-1])
        for k in range(3):
            bm.faces.new([v1[k], v1[(k + 1) % 3], v2[(k + 1) % 3], v2[k]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(name, bm, [M["wall"]], ctx["col"], ctx["empty"])
        box_uv_meters(o)
        out.append(o)
    return out


# --------------------------------------------------------------------------- mobilier (placeholders arrondis)

def rbox(bm, size, center, radius=0.05, mat=0, seg=3):
    t = box_bm(size)
    r = max(0.002, min(radius, min(size) / 2 - 0.002))
    bmesh.ops.bevel(t, geom=t.verts[:] + t.edges[:], offset=r, offset_type="OFFSET", segments=seg, profile=0.5, affect="EDGES")
    _merge(bm, t, center, mat, smooth=True)


def cyl(bm, r1, r2, depth, center, mat=0, seg=32):
    t = bmesh.new()
    bmesh.ops.create_cone(t, cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=depth)
    _merge(bm, t, center, mat, smooth=True)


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
    rbox(bm, (1.7, 2.1, 0.22), (0, 0, 0.13), 0.04, mat=1)
    rbox(bm, (1.6, 2.0, 0.2), (0, 0, 0.34), 0.08, mat=2)
    rbox(bm, (1.66, 1.35, 0.1), (0, -0.33, 0.46), 0.045)
    rbox(bm, (1.7, 0.1, 0.95), (0, 1.06, 0.47), 0.045)
    for x in (-0.4, 0.4):
        rbox(bm, (0.62, 0.4, 0.14), (x, 0.72, 0.5), 0.065, mat=2)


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


FURNITURE_BUILDERS = {
    "sofa_01": furn_sofa, "coffee_table_01": furn_coffee_table, "dining_table_01": furn_dining_table,
    "bed_01": furn_bed, "tv_unit_01": furn_tv_unit, "plant_01": furn_plant(1.4), "plant_02": furn_plant(0.9),
}


def build_furniture(spec, ctx, M, catalog, used):
    fid = spec["id"]
    bm = bmesh.new()
    builder = FURNITURE_BUILDERS.get(fid)
    # Matériaux : 0 = tint (variante), 1 = pieds/sombre, 2 = tissu clair, 3 = pot, 4 = feuillage
    slot_mats = [M["tint"], M["leg"], M["light"], M["pot"], M["leaf"]]
    if builder:
        builder(bm)
    else:
        item = next((i for i in catalog if i["id"] == fid), None)
        w, hh, d = item["dimensions"] if item else (1, 1, 1)
        rbox(bm, (w, d, hh), (0, 0, hh / 2), 0.05)
    n = used.get(fid, 0)
    used[fid] = n + 1
    name = spec.get("name") or (f"furniture_{fid}" if n == 0 else f"furniture_{fid}_{chr(97 + n)}")
    if not name.startswith("furniture_"):
        name = "furniture_" + name
    obj = mesh_obj(name, bm, slot_mats, ctx["col"], ctx["empty"])
    obj.location = (spec["at"][0], spec["at"][1], ctx["z"])
    obj.rotation_euler.z = math.radians(spec.get("rot", 0))
    obj["furnitureId"] = fid
    return obj


# --------------------------------------------------------------------------- assemblage

def footprint_walls(footprint, thickness, edges):
    """Murs extérieurs : la face EXTÉRIEURE suit le polygone (sens anti-horaire)."""
    n = len(footprint)
    out = []
    for i in range(n):
        p, q = Vector(footprint[i]), Vector(footprint[(i + 1) % n])
        d = (q - p).normalized()
        inward = Vector((-d.y, d.x))  # normale gauche = intérieur pour un polygone anti-horaire
        off = inward * (thickness / 2)
        out.append({
            "name": f"ext_{i}", "from": list(p + off), "to": list(q + off), "thickness": thickness,
            "extend": (thickness / 2, thickness / 2),
            "openings": [dict(o, at=o["at"] + 0.0) for o in edges.get(str(i), [])],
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


def build(plan, M, catalog):
    cfg = {"bevel": plan.get("bevel", 0.012)}
    H = plan.get("wallHeight", 2.5)
    S = plan.get("slab", 0.2)
    ext_t = plan.get("outerWall", 0.25)
    int_t = plan.get("innerWall", 0.1)
    scene_col = level_collection("scene")
    report = {"levels": [], "triangles": 0}
    used: dict[str, int] = {}
    z = 0.0
    top_ctx = None
    top_footprint = None
    top_z = 0.0
    contexts = []

    for idx, lv in enumerate(plan["levels"]):
        col = level_collection(f"level_{idx}")
        lh = lv.get("height", H)
        if idx > 0:
            z = contexts[-1]["z"] + contexts[-1]["wall_h"] + S
        root = empty(f"level_{idx}", col)
        ctx = {"col": col, "empty": root, "z": z, "wall_h": lh, "slab": S, "idx": idx}
        contexts.append(ctx)
        fp = [tuple(p) for p in lv.get("footprint", plan.get("footprint"))]
        holes = [[tuple(p) for p in h] for h in lv.get("stairwell", [])]

        # Dalle du niveau (sol) : le RDC repose sur le terrain, les étages ont une dalle sous leur plancher.
        slab_with_holes(f"floor_slab_{idx}", fp, holes, z - S, z, M["floor"], ctx, cfg)
        if idx > 0:
            prev = contexts[idx - 1]
            slab_with_holes(f"ceiling_{idx - 1}", fp, holes, prev["z"] + prev["wall_h"] - 0.0, prev["z"] + prev["wall_h"] + 0.02, M["ceiling"], prev, cfg)
            # le plafond est un enfant du niveau inférieur
        for w in footprint_walls(fp, lv.get("outerWall", ext_t), lv.get("edges", {})):
            build_wall(w, ctx, M, cfg)
        for w in lv.get("walls", []):
            w = dict(w)
            w.setdefault("thickness", int_t)
            build_wall(w, ctx, M, cfg)
        for s in lv.get("stairs", []):
            build_stairs(s, ctx, M)
        for r in lv.get("railings", []):
            bm = box_bm((r["length"], 0.03, r.get("height", 1.0)), (r["length"] / 2, 0, r.get("height", 1.0) / 2))
            o = mesh_obj(f"railing_{r['name']}", bm, [M["glass"]], col, root)
            o.location = (r["at"][0], r["at"][1], z)
            o.rotation_euler.z = math.radians(r.get("rot", 0))
        for f in lv.get("furniture", []):
            build_furniture(f, ctx, M, catalog, used)
        top_ctx, top_footprint, top_z = ctx, fp, z + lh

        # Rapport pièces -> surface / volume (à copier dans properties.json)
        rooms = []
        for room in lv.get("rooms", []):
            area = shoelace(room["polygon"])
            rooms.append({"id": room["id"], "name": room["name"], "area": round(area, 1), "volume": round(area * lh, 1)})
        report["levels"].append({
            "index": idx, "name": lv.get("name", f"Niveau {idx}"), "ceilingHeight": lh,
            "area": round(shoelace(fp), 1), "rooms": rooms,
        })

    # Plafond du dernier niveau + toit (dans le dernier niveau : il se masque avec lui)
    assert top_ctx is not None
    ceil_poly = inset_polygon(top_footprint, plan.get("outerWall", ext_t))
    slab_with_holes(f"ceiling_{top_ctx['idx']}", ceil_poly, [], top_z - 0.02, top_z, M["ceiling"], top_ctx, cfg)
    if plan.get("roof", {"type": "gable"}).get("type") != "none":
        build_roof(plan.get("roof", {"type": "gable"}), top_footprint, top_z, top_ctx, M)

    # Terrain (socle de maquette) + point d'apparition
    root0 = contexts[0]
    pad_bm = bmesh.new()
    cyl(pad_bm, plan.get("padRadius", 15), plan.get("padRadius", 15), 0.1, (0, 0, -0.06), seg=96)
    pad = mesh_obj("terrain_pad", pad_bm, [M["terrain"]], root0["col"], root0["empty"])
    box_uv_meters(pad)
    sp = plan.get("spawn", {"at": [0, 0], "yaw": 0})
    empty("spawn_start", root0["col"], root0["empty"], (sp["at"][0], sp["at"][1], 0), math.radians(sp.get("yaw", 0)))
    return report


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


def main():
    plan_path, out_path, flags = parse_args()
    with open(plan_path, encoding="utf-8") as fh:
        plan = json.load(fh)
    catalog_path = os.path.join(ROOT, "public", "data", "furniture.json")
    catalog = json.load(open(catalog_path, encoding="utf-8"))["items"] if os.path.exists(catalog_path) else []

    clean_scene()
    M = mats()
    report = build(plan, M, catalog)

    tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    report["polygons"] = tris
    export_glb(out_path, draco="--no-draco" not in flags)
    exports = os.path.join(ROOT, "blender", "exports")
    os.makedirs(exports, exist_ok=True)
    base = os.path.splitext(os.path.basename(out_path))[0]
    with open(os.path.join(exports, f"{base}.levels.json"), "w", encoding="utf-8") as fh:
        json.dump(report["levels"], fh, ensure_ascii=False, indent=2)
    if "--blend" in flags:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(exports, f"{base}.blend"))
    size = os.path.getsize(out_path) / 1024
    print(f"[plan_to_house] {out_path} : {size:.0f} Ko, {tris} polygones")
    print(f"[plan_to_house] niveaux/pièces pour properties.json -> blender/exports/{base}.levels.json")


if __name__ == "__main__":
    main()
