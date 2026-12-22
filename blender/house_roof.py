"""
Toits de la maison : pans, pignons, lucarnes, cheminées, gouttières et planches de rive.

`trim_roofs` retire tout ce qui dépasse à l'intérieur des pièces ; `build_eaves` pose gouttières, descentes et rives.
"""
from __future__ import annotations

import math

import bpy
import bmesh
from mathutils import Vector

from house_kit import _merge, add_bevel, apply_modifiers, boolean_cut, box_bm, box_uv_meters, inset_polygon, lib, mesh_obj, poly_prism, rect_of, slab_with_holes
from house_openings import build_window, rod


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
    for f in bm.faces:
        f.normal_update()
        f.material_index = 1 if f.normal.z < -0.1 else 0   # sous-face des débords : voliges, pas des tuiles
    o = mesh_obj(name, bm, [M["roof"], lib("pine")], ctx["col"], ctx["empty"])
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
    skip = set(r.get("skipGables", []))  # "a" (début de l'axe) / "b" (fin) : pignon noyé dans un autre toit
    z_eave = top_z - ov * slope + th
    z_ridge = top_z + rise + th
    geo = {"kind": kind, "axis": axis, "P": P, "u": (u0, u1), "v": (v0, v1), "mid": mid, "slope": slope,
           "top_z": top_z, "th": th, "ridge_z": z_ridge, "ov": ov, "z_eave": z_eave, "skip": skip,
           "ends": (u0 - (0 if "a" in skip else ov), u1 + (0 if "b" in skip else ov))}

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

    # Deux pans (gable) + pignons triangulaires. Pas de débord du côté noyé dans un autre toit (`skipGables`).
    ua, ub = geo["ends"]
    objs = {}
    for v_eave, nm in ((v0 - ov, "front"), (v1 + ov, "back")):
        q = [P(ua, v_eave, z_eave), P(ub, v_eave, z_eave), P(ub, mid, z_ridge), P(ua, mid, z_ridge)]
        objs[nm] = solid_roof_obj(f"{prefix}_{nm}", [q], th, ctx, M)
        out.append(objs[nm])
    geo["objects"] = objs
    gt = r.get("gableThickness", wall_t)
    dz = th * (math.sqrt(1 + slope * slope) - 1) - 0.01  # le haut du pignon entre d'un centimètre dans l'épaisseur du toit
    hh = half - dz / slope
    tri = [(mid - hh, top_z), (mid + hh, top_z), (mid, top_z + rise - dz)]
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
    build_window(f"dormer_{name}", p2, ang, {"type": "window", "width": win_w, "height": win_h, "sill": 0.0, "mullion": False},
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
    o = mesh_obj(f"roof_chimney_{c.get('name', idx)}", bm, [M["facade"]], ctx["col"], ctx["empty"])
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
    merge_gables([g for g in results if g.get("kind") == "gable"])
    return results


def _under(geo):
    """Volume sous un toit à deux pans, débords compris."""
    (v0, v1), ov, P = geo["v"], geo["ov"], geo["P"]
    low, gap = geo["top_z"] - 3, 0.012
    outline = [(v0 - ov, low), (v1 + ov, low), (v1 + ov, geo["z_eave"] - gap), (geo["mid"], geo["ridge_z"] - gap), (v0 - ov, geo["z_eave"] - gap)]
    bm = bmesh.new()
    rings = [[bm.verts.new(P(u, v, z)) for v, z in outline] for u in geo["ends"]]
    n = len(outline)
    for k in range(n):
        bm.faces.new([rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def merge_gables(gables):
    """Toits croisés : chacun perd ce qui passe sous l'autre, il ne reste que l'enveloppe (noues nettes, rien qui flotte)."""
    for i, g in enumerate(gables):
        for j, other in enumerate(gables):
            if i == j:
                continue
            for o in g["objects"].values():
                boolean_cut(o, _under(other), f"noue_{j}")
                box_uv_meters(o)


def trim_roofs(ctx, interior, top_z):
    """Retire des toits et des pignons ce qui descend dans les pièces du dernier niveau (débords de toits croisés)."""
    for o in [o for o in ctx["col"].objects if o.type == "MESH" and o.name.startswith(("roof_", "wall_gable"))]:
        low = min((o.matrix_world @ Vector(c)).z for c in o.bound_box)
        if low < top_z - 0.001:
            boolean_cut(o, poly_prism(interior, top_z - 3, top_z + 0.004), "interieur")
            box_uv_meters(o)


# --------------------------------------------------------------------------- gouttières, rives, faîtières

GUTTER_R = 0.055
PIPE_R = 0.04


def _surface_z(geo, x, y):
    """Hauteur du dessus d'un toit à deux pans au point (x, y), ou None hors du toit."""
    u, v = (x, y) if geo["axis"] == "x" else (y, x)
    (ua, ub), (v0, v1), ov = geo["ends"], geo["v"], geo["ov"]
    if not (ua <= u <= ub and v0 - ov <= v <= v1 + ov):
        return None
    return geo["ridge_z"] - abs(v - geo["mid"]) * geo["slope"]


def _visible_runs(points, others, step_len, clearance=0.03):
    """Tronçons (début, fin) d'une ligne de points (x, y, z) qui ne passent pas sous un autre toit."""
    runs, start = [], None
    for i, (x, y, z) in enumerate(points):
        covered = any((h := _surface_z(g, x, y)) is not None and h > z + clearance for g in others)
        if not covered and start is None:
            start = i
        if covered and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(points) - 1))
    return [r for r in runs if (r[1] - r[0]) * step_len > 0.25]


def _sample(a, b, n):
    return [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n + 1)]


def _swept(bm, profile, a, b, side):
    """Profil fermé [(largeur, hauteur)] tendu de a à b (points 3D) ; `side` = direction horizontale de la largeur."""
    rings = [[bm.verts.new(Vector(p) + side * w + Vector((0, 0, h))) for w, h in profile] for p in (a, b)]
    n = len(profile)
    for k in range(n):
        bm.faces.new([rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]])
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[1])


def _half_ring(r_out, r_in, a0, a1, n=8):
    arc = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    return [(r_out * math.cos(a), r_out * math.sin(a)) for a in arc] + [(r_in * math.cos(a), r_in * math.sin(a)) for a in arc[::-1]]


def _downpipe(bm, geo, at_start, v_wall, out, gutter, ground_z):
    """Descente : du bas de la gouttière au mur, puis jusqu'au sol, près de l'angle de la maison."""
    P = geo["P"]
    u = geo["u"][0] + 0.13 if at_start else geo["u"][1] - 0.13
    v_g, z_g = gutter
    top = Vector(P(u, v_g, z_g - GUTTER_R))
    knee = Vector(P(u, v_wall + out * (PIPE_R + 0.02), z_g - 0.42))
    rod(bm, top, top - Vector((0, 0, 0.07)), PIPE_R, 10)
    rod(bm, top - Vector((0, 0, 0.06)), knee, PIPE_R, 10)
    rod(bm, knee + Vector((0, 0, 0.02)), (knee.x, knee.y, ground_z), PIPE_R, 10)


def build_eaves(geos, roof_cfg, ctx, M, ground_z):
    """Gouttières et descentes sous les égouts, planches de rive en pignon, tuiles faîtières."""
    gables = [g for g in geos if g.get("kind") == "gable"]
    if not gables or (isinstance(roof_cfg, dict) and roof_cfg.get("gutters") is False):
        return
    zinc, rive, ridge = bmesh.new(), bmesh.new(), bmesh.new()
    for g in gables:
        others = [o for o in gables if o is not g]
        P, ov = g["P"], g["ov"]
        (u0, u1), (v0, v1) = g["u"], g["v"]
        ua, ub = g["ends"]
        n = max(8, int((ub - ua) / 0.05))
        step = (ub - ua) / n
        for v_wall, out in ((v0, -1), (v1, 1)):
            side = Vector(P(0, out, 0))
            v_g, z_g = v_wall + out * (ov + 0.03), g["z_eave"] - 0.062
            line = _sample(P(ua, v_g, z_g), P(ub, v_g, z_g), n)
            for i, j in _visible_runs(line, others, step):
                _swept(zinc, _half_ring(GUTTER_R, GUTTER_R - 0.007, math.pi, 2 * math.pi), line[i], line[j], side)
                for k in (i, j):   # fonds de gouttière
                    ring = [zinc.verts.new(Vector(line[k]) + side * GUTTER_R * math.cos(a) + Vector((0, 0, GUTTER_R * math.sin(a))))
                            for a in (math.pi + math.pi * m / 8 for m in range(9))]
                    zinc.faces.new(ring)
                shift = -side * 0.115 + Vector((0, 0, -0.13))
                _swept(rive, [(-0.011, 0), (0.011, 0), (0.011, 0.115), (-0.011, 0.115)], Vector(line[i]) + shift, Vector(line[j]) + shift, side)
                if i == 0 or j == n:
                    _downpipe(zinc, g, i == 0, v_wall, out, (v_g, z_g), ground_z)
        along = Vector(P(1, 0, 0))
        for tag, u, out in (("a", ua, -1), ("b", ub, 1)):
            if tag in g["skip"]:
                continue
            for v_e in (v0 - ov, v1 + ov):
                line = _sample(P(u + out * 0.012, v_e, g["z_eave"]), P(u + out * 0.012, g["mid"], g["ridge_z"]), 40)
                for i, j in _visible_runs(line, others, 0.1):
                    _swept(rive, [(-0.012, -0.17), (0.012, -0.17), (0.012, -0.004), (-0.012, -0.004)], line[i], line[j], along)
        crest = _sample(P(ua, g["mid"], g["ridge_z"] - 0.045), P(ub, g["mid"], g["ridge_z"] - 0.045), n)
        for i, j in _visible_runs(crest, others, step, 0.0):
            _swept(ridge, _half_ring(0.1, 0.085, 0, math.pi), crest[i], crest[j], Vector(P(0, 1, 0)))
    for name, bm, mat in (("gouttieres", zinc, lib("zinc")), ("rives", rive, lib("wood_painted")), ("faitieres", ridge, M["roof"])):
        if not bm.verts:
            bm.free()
            continue
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        o = mesh_obj(f"roof_{name}", bm, [mat], ctx["col"], ctx["empty"])
        o["keepMaterial"] = name != "faitieres"
        box_uv_meters(o)


def build_braces(canopy, level_z, ctx, M, size=0.08, drop=0.75):
    """Consoles en bois sous un auvent contre la façade avant : `braces` = liste d'abscisses."""
    if not canopy.get("braces"):
        return
    _, y0, _, y1 = canopy["rect"]
    top = level_z + canopy["z"] - 0.05
    bm = bmesh.new()
    square = [(-size / 2, -size / 2), (size / 2, -size / 2), (size / 2, size / 2), (-size / 2, size / 2)]
    side = Vector((1, 0, 0))
    for x in canopy["braces"]:
        wall_y, tip = y1 - size / 2, y0 + 0.12
        _merge(bm, box_bm((size, size, drop + size), (x, wall_y, top - drop / 2)))
        _merge(bm, box_bm((size, wall_y - tip, size), (x, (wall_y + tip) / 2, top)))
        _swept(bm, square, (x, wall_y, top - drop + 0.06), (x, tip + 0.12, top - 0.03), side)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = mesh_obj(f"roof_consoles_{canopy.get('name', 'auvent')}", bm, [M["stairs"]], ctx["col"], ctx["empty"])
    o["keepMaterial"] = True
    box_uv_meters(o)
