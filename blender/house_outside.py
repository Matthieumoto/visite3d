"""
Pied de maison et parcelle : soubassement, marches, pelouse, terrasse, allées.

La forme de la parcelle est ILLUSTRATIVE (seule sa surface vient de l'annonce) : clé `site` de la fiche plan.
Sans clé `site`, on garde le simple socle rond de maquette.
"""
from __future__ import annotations

import math

import bmesh
from mathutils import Vector

from house_kit import _merge, box_bm, box_uv_meters, cyl, frame_matrix, lib, mesh_obj, poly_prism, transform_bm
from house_finishes import openings_on_floor

GROUND_Z = -0.15          # pelouse sous le niveau du rez-de-chaussée
SOIL_DEPTH = 0.45         # épaisseur du socle de terre


def rounded_rect(x0, y0, x1, y1, r, n=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _terrain(name, bm, mat, ctx):
    o = mesh_obj(f"terrain_{name}", bm, [mat], ctx["col"], ctx["empty"])
    o["keepMaterial"] = True
    box_uv_meters(o)
    return o


def build_base(footprint, ctx, M):
    """Soubassement : la façade descend sous le niveau du sol fini et dépasse d'un centimètre."""
    grown = []
    n = len(footprint)
    for i in range(n):
        p0, p1, p2 = (Vector(footprint[(i + k) % n]) for k in (-1, 0, 1))
        d1, d2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        out = (Vector((d1.y, -d1.x)) + Vector((d2.y, -d2.x)))
        grown.append(tuple(p1 + out * 0.012 / max(0.3, out.length_squared / 2)))
    o = mesh_obj("wall_soubassement", poly_prism(grown, GROUND_Z - 0.2, -0.004), [M["facade"]], ctx["col"], ctx["empty"])
    box_uv_meters(o)


def build_steps(lv, fp_raw, ctx, depth=0.95):
    """Une marche devant chaque porte ou porte-fenêtre extérieure, sauf si une terrasse la rattrape."""
    bm = bmesh.new()
    for c, d, w, o, exterior in openings_on_floor(lv, fp_raw):
        if not exterior or o["type"] == "garage" or o.get("step") is False:
            continue
        m = frame_matrix(c, math.atan2(d.y, d.x), 0)   # c est sur le nu extérieur ; -Y local = dehors
        _merge(bm, transform_bm(box_bm((w + 0.5, depth, 0.32), (0, -depth / 2 - 0.013, -0.16 - 0.025)), m))
    if bm.verts:
        _terrain("marches", bm, lib("concrete"), ctx)
    else:
        bm.free()


def build_site(site, ctx, M):
    """Parcelle : socle de terre, pelouse, terrasse et allées (`areas`)."""
    if not site:
        pad = bmesh.new()
        cyl(pad, 15, 15, 0.1, (0, 0, GROUND_Z - 0.05), seg=96)
        _terrain("pad", pad, M["terrain"], ctx)["keepMaterial"] = False
        return
    x0, y0, x1, y1 = site["rect"]
    r = site.get("corner", 1.2)
    _terrain("terre", poly_prism(rounded_rect(x0, y0, x1, y1, r), GROUND_Z - SOIL_DEPTH, GROUND_Z - 0.02), lib("soil"), ctx)
    lawn = bmesh.new()  # une seule face, posée sur la terre : pas de dessous invisible à calculer
    ring = [lawn.verts.new((x, y, GROUND_Z)) for x, y in rounded_rect(x0 + 0.01, y0 + 0.01, x1 - 0.01, y1 - 0.01, r)]
    lawn.faces.new(ring)
    edge = [lawn.verts.new((x, y, GROUND_Z - 0.05)) for x, y in rounded_rect(x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01, r)]
    for k in range(len(ring)):
        j = (k + 1) % len(ring)
        lawn.faces.new([ring[j], ring[k], edge[k], edge[j]])
    _terrain("pelouse", lawn, lib("grass"), ctx)
    for a in site.get("areas", []):
        top = a.get("top", GROUND_Z + 0.03)
        bm = poly_prism([tuple(p) for p in a["polygon"]], GROUND_Z - 0.1, top)
        slope = a.get("slope")   # [y0, z0, y1, z1] : rampe (allée de garage)
        if slope:
            sy0, z0, sy1, z1 = slope
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, sy1, 0), plane_no=(0, 1, 0))
            for v in bm.verts:
                if v.co.z > GROUND_Z - 0.05:
                    u = max(0.0, min(1.0, (v.co.y - sy0) / (sy1 - sy0)))
                    v.co.z = z0 + (z1 - z0) * u
        _terrain(a["name"], bm, lib(a.get("material", "pavers")), ctx)
