"""
Ouvertures de la maison : baies, fenêtres à vantaux, volets battants, portes à moulures et leurs poignées.

Repère d'une ouverture : X le long du mur, +Y vers la gauche du sens du mur (l'intérieur pour un mur extérieur),
Z à partir du seuil. Un nœud `door_<nom>` porte `openDeg` : le site ferme la porte en tournant de -openDeg.
"""
from __future__ import annotations

import math

import bmesh
from mathutils import Matrix, Vector

from house_kit import _merge, box_bm, box_uv_meters, cyl_bm, disc_xz, empty, frame_matrix, lib, mesh_obj, ring_xz, transform_bm

FRAME_DEPTH = 0.07        # dormant de fenêtre
INNER_REVEAL = 0.105      # retrait de la menuiserie depuis le mur intérieur (doublage)
THICK_WALL = 0.25         # au-delà : mur extérieur, menuiserie près de l'intérieur
HANDLE_Z = 1.02


def joinery_offset(t: float) -> float:
    """Décalage (vers l'intérieur) du plan des menuiseries dans un mur d'épaisseur t."""
    return t / 2 - INNER_REVEAL - FRAME_DEPTH / 2 if t >= THICK_WALL else 0.0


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


# --------------------------------------------------------------------------- quincaillerie

def rod(bm, a, b, r, seg=8):
    """Barre ronde de a à b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    m = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    _merge(bm, transform_bm(cyl_bm(r, r, d.length, seg=seg), m), smooth=True)


def lever_handle(bm, x, z, face_y, side, toward):
    """Béquille : plaque, col et levier. side = ±1 (face du vantail), toward = ±1 (sens du levier, vers la charnière)."""
    y0 = face_y * side
    _merge(bm, box_bm((0.038, 0.006, 0.17), (x, y0 + side * 0.003, z)))
    rod(bm, (x, y0, z + 0.02), (x, y0 + side * 0.05, z + 0.02), 0.0085)
    rod(bm, (x - toward * 0.008, y0 + side * 0.05, z + 0.02), (x + toward * 0.115, y0 + side * 0.05, z + 0.02), 0.0085)


def rect_frame(bm, w, h, bar, depth, center=(0, 0, 0)):
    """Cadre rectangulaire (4 barres) dans le plan XZ ; center = milieu du bas."""
    cx, cy, cz = center
    for size, c in (((w, depth, bar), (cx, cy, cz + bar / 2)), ((w, depth, bar), (cx, cy, cz + h - bar / 2)),
                    ((bar, depth, h - 2 * bar), (cx - w / 2 + bar / 2, cy, cz + h / 2)), ((bar, depth, h - 2 * bar), (cx + w / 2 - bar / 2, cy, cz + h / 2))):
        _merge(bm, box_bm(size, c))


def moulding(bm, x0, x1, z0, z1, face_y, side, width=0.03, proud=0.007):
    """Moulure en relief (profil triangulaire) posée sur une face du vantail."""
    def ring(inset, y):
        return [bm.verts.new((x, y, z)) for x, z in ((x0 + inset, z0 + inset), (x1 - inset, z0 + inset), (x1 - inset, z1 - inset), (x0 + inset, z1 - inset))]
    base = face_y * side
    rings = [ring(0, base), ring(width * 0.4, base + side * proud), ring(width, base + side * 0.0004)]
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            f = bm.faces.new([a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]])
            f.normal_update()
            if f.normal.y * side < 0:
                f.normal_flip()


# --------------------------------------------------------------------------- portes

def door_frame(name, pos, ang, o, t, z0, wall_h, ctx, M, exterior=False, cw=0.07, proud=0.015, lining=0.014):
    """Huisserie bois : habillage de l'épaisseur du mur et chambranles (côté intérieur seulement sur un mur extérieur)."""
    w = o["width"]
    h = min(o.get("height", 2.1), wall_h - 0.05)
    bm = bmesh.new()
    y_out = joinery_offset(t) - 0.03 if exterior else -t / 2
    for side in ((1,) if exterior else (-1, 1)):
        y = side * (t / 2 + proud / 2)
        for x in (-w / 2 - cw / 2, w / 2 + cw / 2):
            _merge(bm, box_bm((cw, proud, h + cw), (x, y, (h + cw) / 2)))
        _merge(bm, box_bm((w + 2 * cw, proud, cw), (0, y, h + cw / 2)))
    depth, yc = t / 2 + proud - y_out + (0 if exterior else proud), (t / 2 + proud + y_out - (0 if exterior else proud)) / 2
    for x in (-w / 2 + lining / 2, w / 2 - lining / 2):
        _merge(bm, box_bm((lining, depth, h), (x, yc, h / 2)))
    _merge(bm, box_bm((w, depth, lining), (0, yc, h - lining / 2)))
    transform_bm(bm, frame_matrix(pos, ang, 0))
    obj = mesh_obj(f"wall_chambranle_{name}", bm, [M["plinth"]], ctx["col"], ctx["empty"])
    obj.location = (0, 0, z0)
    obj["keepMaterial"] = True
    box_uv_meters(obj, upright=True)
    return obj


def door_leaf(name, hinge, ang, o, z0, wall_h, ctx, M):
    """Un vantail et sa quincaillerie sous le nœud `door_<name>` placé sur la charnière."""
    w = o["width"]
    h = min(o.get("height", 2.1), wall_h - 0.05)
    col = ctx["col"]
    open_deg = o.get("open", 75)
    root = empty(f"door_{name}", col, ctx["empty"], (hinge.x, hinge.y, z0), ang + math.radians(open_deg))
    root["openDeg"] = open_deg
    lw, lh, face = w - 0.04, h - 0.022, 0.02
    bottom = 0.006
    hw = bmesh.new()
    if o.get("glazed"):
        # Vantail vitré des années 80-90 : montants larges, soubassement plein, petits bois.
        st, top, bot = min(0.13, lw * 0.22), 0.14, 0.42
        gw, gh = lw - 2 * st, lh - top - bot
        bm, gb = bmesh.new(), bmesh.new()
        for size, c in (((st, 0.04, lh), (st / 2, 0, lh / 2)), ((st, 0.04, lh), (lw - st / 2, 0, lh / 2)),
                        ((gw, 0.04, top), (lw / 2, 0, lh - top / 2)), ((gw, 0.04, bot), (lw / 2, 0, bot / 2))):
            _merge(bm, box_bm(size, c))
        rows = max(2, round(gh / 0.42))
        for r in range(1, rows):
            _merge(bm, box_bm((gw, 0.028, 0.024), (lw / 2, 0, bot + gh * r / rows)))
        if gw > 0.42:
            _merge(bm, box_bm((0.024, 0.028, gh), (lw / 2, 0, bot + gh / 2)))
        for side in (-1, 1):
            moulding(bm, st + 0.02, lw - st - 0.02, 0.09, bot - 0.07, face, side)
        _merge(gb, box_bm((gw, 0.008, gh), (lw / 2, 0, bot + gh / 2)))
        glass = mesh_obj(f"door_{name}_glass", gb, [M["glass"]], col, root)
        glass.location.z = bottom
        box_uv_meters(glass)
    else:
        bm = box_bm((lw, 0.04, lh), (lw / 2, 0, lh / 2))
        margin = 0.105 if lw > 0.5 else 0.075
        split = 0.86
        for side in (-1, 1):
            moulding(bm, margin, lw - margin, 0.15, split - 0.05, face, side)
            moulding(bm, margin, lw - margin, split + 0.07, lh - 0.13, face, side)
    leaf = mesh_obj(f"door_{name}_leaf", bm, [M["door"]], col, root)
    leaf.location.z = bottom
    box_uv_meters(leaf, upright=True)
    for side in (-1, 1):
        if name.startswith("placard"):
            rod(hw, (lw - 0.05, side * face, HANDLE_Z), (lw - 0.05, side * (face + 0.028), HANDLE_Z), 0.013, 10)
        else:
            lever_handle(hw, lw - 0.055, HANDLE_Z, face, side, -1)
    mesh_obj(f"door_{name}_handle", hw, [lib("steel")], col, root)
    return root


def build_door(name, path, o, t, z0, wall_h, ctx, M, exterior):
    """Porte simple ou double (`leaves: 2`) avec son huisserie."""
    off = joinery_offset(t) if exterior else 0.0
    if exterior:
        M = dict(M, door=M["front_door"])

    def hinge(s):
        p, a = path.pos(s), path.ang(s)
        return Vector((p.x - math.sin(a) * off, p.y + math.cos(a) * off)), a

    p0, a0 = hinge(o["at"] - o["width"] / 2 + 0.02)
    if o.get("leaves", 1) == 2:
        # Deux vantaux de demi-largeur, charnières aux deux tableaux, ouverts du même côté. Fermés, 4 mm les séparent.
        half = dict(o, width=o["width"] / 2 + 0.018)
        p1, a1 = hinge(o["at"] + o["width"] / 2 - 0.02)
        door_leaf(name, p0, a0, half, z0, wall_h, ctx, M)
        door_leaf(f"{name}_2", p1, a1 + math.pi, dict(half, open=-o.get("open", 75)), z0, wall_h, ctx, M)
    else:
        door_leaf(name, p0, a0, o, z0, wall_h, ctx, M)
    door_frame(name, path.pos(o["at"]), path.ang(o["at"]), o, t, z0, wall_h, ctx, M, exterior)


def build_garage_door(name, pos, ang, o, t, z0, wall_h, ctx, M, exterior):
    """Porte de garage basculante : panneau rainuré verticalement, cadre et poignée."""
    _, h, w, _ = opening_dims(o, wall_h)
    off = -t / 2 + 0.06 if exterior else 0  # au nu extérieur (côté droit du sens du mur)
    root = empty(f"door_garage_{name}", ctx["col"], ctx["empty"], (pos.x, pos.y, z0), ang)
    bm = bmesh.new()
    n = max(6, round(w / 0.16))
    _merge(bm, box_bm((w, 0.028, h), (0, off + 0.008, h / 2)))
    for i in range(n):
        _merge(bm, box_bm((w / n - 0.012, 0.022, h - 0.02), (-w / 2 + (i + 0.5) * w / n, off - 0.008, h / 2)))
    panel = mesh_obj(f"door_garage_{name}_panel", bm, [M["garage"]], ctx["col"], root)
    box_uv_meters(panel)
    hb = bmesh.new()
    _merge(hb, box_bm((0.09, 0.012, 0.05), (0, off - 0.025, 0.95)))
    rod(hb, (0, off - 0.02, 0.95), (0, off - 0.06, 0.95), 0.008)
    rod(hb, (-0.05, off - 0.06, 0.95), (0.05, off - 0.06, 0.95), 0.009)
    mesh_obj(f"door_garage_{name}_handle", hb, [lib("metal_black")], ctx["col"], root)


# --------------------------------------------------------------------------- fenêtres

def _shaped_window(shape, w, h, y, fb, gb, f=0.05, d=FRAME_DEPTH):
    if shape == "round":
        r = w / 2
        _merge(fb, ring_xz(r, r - f, d), (0, y, r))
        _merge(fb, box_bm((w - f, d * 0.8, f * 0.6), (0, y, r)))  # croisillon
        _merge(gb, disc_xz(r - f, 0.02), (0, y, r))
        return
    body = h - w / 2
    for size, c in (((w, d, f), (0, y, f / 2)), ((f, d, body), (-w / 2 + f / 2, y, body / 2)), ((f, d, body), (w / 2 - f / 2, y, body / 2))):
        _merge(fb, box_bm(size, c))
    _merge(fb, ring_xz(w / 2, w / 2 - f, d, 24, 0, math.pi, closed=False), (0, y, body))
    _merge(gb, box_bm((w - 2 * f, 0.02, body - f), (0, y, f + (body - f) / 2)))
    _merge(gb, disc_xz(w / 2 - f, 0.02, 24, 0, math.pi), (0, y, body))


def _casement(w, h, y, full_height, fb, gb, hb):
    """Dormant, un ou deux vantaux, vitrages et poignée. full_height = porte-fenêtre."""
    rect_frame(fb, w, h, 0.045, FRAME_DEPTH, (0, y, 0))
    n = 2 if w >= 0.8 else 1
    inner_w, z0, hh = w - 0.07, 0.03, h - 0.06
    sw = inner_w / n
    bar = 0.06 if n == 2 or full_height else 0.05
    ys = y + 0.014
    for i in range(n):
        cx = -inner_w / 2 + (i + 0.5) * sw
        rect_frame(fb, sw - 0.003, hh, bar, 0.058, (cx, ys, z0))
        if full_height:  # traverse basse plus haute des portes-fenêtres
            _merge(fb, box_bm((sw - 2 * bar, 0.056, 0.09), (cx, ys, z0 + bar + 0.044)))
        low = z0 + bar + (0.088 if full_height else 0)
        _merge(gb, box_bm((sw - 2 * bar + 0.01, 0.018, z0 + hh - bar - low + 0.01), (cx, ys, (low + z0 + hh - bar) / 2)))
    hx = 0.02 if n == 2 else inner_w / 2 - bar / 2
    hz = 1.0 if full_height else h * 0.47
    yi = ys + 0.029
    if n == 2:  # battement central
        _merge(fb, box_bm((0.035, 0.012, hh - 0.02), (0, yi + 0.005, z0 + hh / 2)))
        yi += 0.011
    _merge(hb, box_bm((0.026, 0.01, 0.065), (hx, yi + 0.005, hz)))
    rod(hb, (hx, yi, hz), (hx, yi + 0.042, hz), 0.007)
    rod(hb, (hx, yi + 0.042, hz + 0.007), (hx, yi + 0.042, hz - 0.11), 0.0075)


def _shutters(w, h, t, sb):
    """Volets battants à lames et barres, ouverts à plat contre la façade."""
    leaf = w / 2 - 0.004
    boards = max(3, round(leaf / 0.095))
    y = -t / 2 - 0.028
    for s in (-1, 1):
        cx = s * (w / 2 + leaf / 2 + 0.018)
        for i in range(boards):
            _merge(sb, box_bm((leaf / boards - 0.004, 0.024, h - 0.01), (cx - leaf / 2 + (i + 0.5) * leaf / boards, y, h / 2)))
        for z in (0.17, h - 0.17) if h < 1.6 else (0.2, h / 2, h - 0.2):
            _merge(sb, box_bm((leaf - 0.02, 0.022, 0.085), (cx, y - 0.022, z)))
        for z in (0.17, h - 0.17):  # gonds
            _merge(sb, box_bm((0.05, 0.03, 0.03), (s * (w / 2 + 0.012), y + 0.012, z)))


def build_window(name, pos, ang, o, t, z0, wall_h, ctx, M):
    sill, h, w, shape = opening_dims(o, wall_h)
    col = ctx["col"]
    root = empty(f"window_{name}", col, ctx["empty"], (pos.x, pos.y, z0 + sill), ang)
    y = joinery_offset(t)
    fb, gb, hb = bmesh.new(), bmesh.new(), bmesh.new()
    if shape != "rect":
        _shaped_window(shape, w, h, y, fb, gb)
    else:
        _casement(w, h, y, sill < 0.3 and h > 1.7, fb, gb, hb)
    if t >= THICK_WALL and shape == "rect":
        out_y, in_y = y - FRAME_DEPTH / 2, y + FRAME_DEPTH / 2
        if sill > 0.3:  # tablette intérieure
            _merge(fb, box_bm((w + 0.07, t / 2 + 0.028 - in_y, 0.02), (0, (t / 2 + 0.028 + in_y) / 2, 0.011)))
        ab = bmesh.new()  # appui extérieur, en pente vers le dehors
        part = box_bm((w + (0.1 if sill > 0.3 else 0), out_y + t / 2 + 0.045, 0.05), (0, (out_y - t / 2 - 0.045) / 2, -0.012))
        for v in part.verts:
            if v.co.y < -t / 2:
                v.co.z -= 0.014
        _merge(ab, part)
        appui = mesh_obj(f"window_{name}_appui", ab, [lib("concrete")], col, root)
        box_uv_meters(appui)
    if o.get("shutters"):
        sb = bmesh.new()
        _shutters(w, h, t, sb)
        volets = mesh_obj(f"window_{name}_volets", sb, [M["shutter"]], col, root)
        box_uv_meters(volets, upright=True)
    frame = mesh_obj(f"window_{name}_frame", fb, [M["frame"]], col, root)
    box_uv_meters(frame)
    glass = mesh_obj(f"window_{name}_glass", gb, [M["glass"]], col, root)
    box_uv_meters(glass)
    if hb.verts:
        mesh_obj(f"window_{name}_handle", hb, [lib("steel")], col, root)
    else:
        hb.free()
    return root
