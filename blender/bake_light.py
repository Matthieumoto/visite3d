"""
Lumière intérieure précalculée d'une maison : une grille de sondes qui dit, en tout point, combien de lumière arrive
de chaque côté (6 directions). Deux jeux : « jour » (ciel par les fenêtres, plafonniers des pièces aveugles) et
« soir » (tous les plafonniers). Calcul Cycles, rebonds compris ; lu par src/three/render/lightVolume.ts.

    blender -b --factory-startup -P blender/bake_light.py -- <plan.json du site> <maison.raw.glb> <sortie.bin>
            [--cell 0.16] [--samples 768] [--debug dossier]

Lancé par `npm run light -- <id>`. Les meubles n'y sont pas : ils bougent, leur ombre de contact est faite à l'écran.
"""
from __future__ import annotations

import gzip
import json
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

MARGIN_XY = 0.6          # m de grille autour des murs extérieurs
CELL_Z = 0.2
Z_SHIFT = 0.05           # première couche de sondes juste au-dessus du sol
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]   # repère du plan (Z vers le haut)
LAMP_DROP = 0.35         # m sous le plafond
BIG_ROOM = 21.0          # m² : au-delà, deux plafonniers
LAMP_COLOR = (1.0, 0.9, 0.79)     # à peine chaud : l'œil s'y fait, sinon une pièce sans fenêtre paraît pêche. Le ton du soir est ajouté par le site
DAY_LAMP = 0.035         # part des plafonniers laissés allumés en journée dans les pièces aveugles
# Mise à l'échelle du regard : l'œil s'habitue à chaque pièce. Sans elle, une chambre est noire à côté d'une façade.
EYE_REF, EYE_GAIN, EYE_ADAPT = 0.02, 30.0, 0.7
NIGHT_GAIN = 1.15
ALBEDO = [               # premier motif trouvé dans le nom du matériau ; couleurs linéaires
    (r"^wall_default|^wall_", (0.76, 0.71, 0.63)), (r"^facade", (0.68, 0.6, 0.47)), (r"^ceiling", (0.84, 0.84, 0.82)),
    (r"^floor", (0.42, 0.34, 0.25)), (r"^roof", (0.2, 0.11, 0.08)), (r"grass", (0.1, 0.17, 0.045)),
    (r"pavers|gravel|concrete", (0.5, 0.46, 0.39)), (r"door_wood|plinth|stairs|pine", (0.42, 0.24, 0.11)),
    (r"garage_door", (0.3, 0.05, 0.04)),
]


def args_after_dashes():
    argv = sys.argv[sys.argv.index("--") + 1:]
    opts = {"--cell": 0.16, "--samples": 768, "--debug": None}
    files, i = [], 0
    while i < len(argv):
        if argv[i] in opts:
            opts[argv[i]] = argv[i + 1]
            i += 2
        else:
            files.append(argv[i])
            i += 1
    return files, float(opts["--cell"]), int(opts["--samples"]), opts["--debug"]


# ------------------------------------------------------------------ scène

def diffuse_material(color):
    m = bpy.data.materials.new("bake")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    bsdf.inputs["Color"].default_value = (*color, 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m


def albedo_of(name):
    for pattern, color in ALBEDO:
        if re.search(pattern, name):
            return color
    return (0.5, 0.48, 0.45)


def load_house(path, plan):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    exterior = {o["name"]: o for lv in plan["levels"] for w in lv["walls"] if w.get("exterior") for o in w["openings"]}
    cache = {}
    for o in list(bpy.data.objects):
        base = re.sub(r"\.\d+$", "", o.name)
        door = re.match(r"^door_(.+?)(_leaf|_glass|_handle)?$", base)
        # Les vitres laissent passer la lumière ; les portes intérieures sont ouvertes (la lumière va d'une pièce à l'autre).
        inner_leaf = door and door.group(2) and re.sub(r"_2$", "", door.group(1)) not in exterior
        if base.endswith("_glass") or inner_leaf:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if door and not door.group(2) and door.group(1) in exterior and "openDeg" in o:
            o.rotation_mode = "QUATERNION"
            o.rotation_quaternion = o.rotation_quaternion @ Quaternion((0, 0, 1), -math.radians(o["openDeg"]))
        if o.type == "MESH":
            for slot in o.material_slots:
                color = albedo_of(slot.material.name if slot.material else "")
                slot.material = cache.setdefault(color, diffuse_material(color)) if color not in cache else cache[color]
    bpy.context.view_layer.update()
    return exterior


def add_portals(plan):
    """Portails de lumière aux ouvertures vitrées : le ciel est échantillonné là où il entre, sans bruit."""
    for lv in plan["levels"]:
        for w in lv["walls"]:
            if not w.get("exterior"):
                continue
            for o in w["openings"]:
                if o["type"] != "window" and not o.get("glazed"):
                    continue
                d = Vector((o["dir"][0], o["dir"][1], 0))
                inward = Vector((-d.y, d.x, 0))          # contour anti-horaire : l'intérieur est à gauche
                light = bpy.data.lights.new(f"portal_{o['name']}", "AREA")
                light.shape, light.size, light.size_y = "RECTANGLE", o["width"], o["height"]
                light.cycles.is_portal = True
                ob = bpy.data.objects.new(light.name, light)
                at = Vector((o["at"][0], o["at"][1], lv["z"] + o["sill"] + o["height"] / 2)) - inward * (o["thickness"] / 2 + 0.02)
                ob.matrix_world = basis(d, Vector((0, 0, 1)), at, inward)
                bpy.context.scene.collection.objects.link(ob)


def basis(right, up, at, forward):
    """Une lampe de surface éclaire vers son -Z local."""
    from mathutils import Matrix
    z = -forward
    x = up.cross(z).normalized()
    m = Matrix((x, up, z)).transposed().to_4x4()
    m.translation = at
    return m


def polygon_area(p):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


def inside(pt, poly):
    x, y = pt
    ok = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            ok = not ok
    return ok


def edge_distance(pt, poly):
    p = np.array(pt)
    best = 1e9
    for a, b in zip(poly, poly[1:] + poly[:1]):
        a, b = np.array(a), np.array(b)
        t = np.clip(np.dot(p - a, b - a) / max(np.dot(b - a, b - a), 1e-9), 0, 1)
        best = min(best, float(np.linalg.norm(p - (a + t * (b - a)))))
    return best


def lamp_points(room):
    """Centre de la pièce (point le plus loin des murs), ou deux points pour une grande pièce allongée."""
    poly = [tuple(p) for p in room["polygon"]]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    grid = [(x, y) for x in np.arange(min(xs) + 0.2, max(xs), 0.1) for y in np.arange(min(ys) + 0.2, max(ys), 0.1) if inside((x, y), poly)]

    def best(points):
        cx, cy = np.mean([p[0] for p in points]), np.mean([p[1] for p in points])
        return max(points, key=lambda p: edge_distance(p, poly) - 0.25 * math.hypot(p[0] - cx, p[1] - cy))
    if polygon_area(poly) < BIG_ROOM:
        return [best(grid)]
    axis = 0 if max(xs) - min(xs) > max(ys) - min(ys) else 1
    mid = (min(xs) + max(xs)) / 2 if axis == 0 else (min(ys) + max(ys)) / 2
    return [best([p for p in grid if p[axis] < mid]), best([p for p in grid if p[axis] >= mid])]


def has_daylight(lv, room):
    """La pièce a-t-elle une fenêtre ou une porte vitrée sur l'extérieur ?"""
    poly = [tuple(p) for p in room["polygon"]]
    for w in lv["walls"]:
        for o in w["openings"]:
            if w.get("exterior") and (o["type"] == "window" or o.get("glazed")):
                d = o["dir"]
                reach = o["thickness"] / 2 + 0.15
                if inside((o["at"][0] - d[1] * reach, o["at"][1] + d[0] * reach), poly):
                    return True
    return False


def add_lamps(plan):
    """Un plafonnier par pièce. Renvoie [(objet, pièce aveugle ?)]."""
    lamps = []
    for lv in plan["levels"]:
        for room in lv["rooms"]:
            points = lamp_points(room)
            watts = 9.0 * polygon_area(room["polygon"]) ** 0.75 / len(points)
            for i, (x, y) in enumerate(points):
                light = bpy.data.lights.new(f"lamp_{room['id']}_{i}", "POINT")
                light.energy, light.shadow_soft_size = max(watts, 9.0), 0.12
                light.color = LAMP_COLOR
                ob = bpy.data.objects.new(light.name, light)
                ob.location = (x, y, lv["z"] + lv["height"] - LAMP_DROP)
                bpy.context.scene.collection.objects.link(ob)
                lamps.append((ob, not has_daylight(lv, room)))
    return lamps


# ------------------------------------------------------------------ grille de sondes

def grid_of(plan, cell):
    pts = np.array([p for lv in plan["levels"] for p in lv["footprint"]])
    top = max(lv["z"] + lv["height"] for lv in plan["levels"])
    bottom = min(lv["z"] for lv in plan["levels"])
    x0, y0 = pts.min(0) - MARGIN_XY
    x1, y1 = pts.max(0) + MARGIN_XY
    n = (int(math.ceil((x1 - x0) / cell)), int(math.ceil((y1 - y0) / cell)), int(math.ceil((top - bottom + 0.1) / CELL_Z)))
    origin = (float(x0 + cell / 2), float(y0 + cell / 2), float(bottom + Z_SHIFT))   # centre de la première sonde
    return origin, n, (cell, cell, CELL_Z)


def probe_mesh(origin, n, step):
    """Un carré d'un millimètre par sonde et par direction, chacun posé sur son propre pixel."""
    nx, ny, nz = n
    ix, iy, iz = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")
    centers = np.stack([origin[0] + ix * step[0], origin[1] + iy * step[1], origin[2] + iz * step[2]], -1).reshape(-1, 3)
    count = len(centers) * 6
    side = int(math.ceil(math.sqrt(count)))
    verts = np.zeros((count, 4, 3), np.float32)
    h = 0.0005
    for k, d in enumerate(DIRS):
        d = np.array(d, float)
        a = np.array((0, 0, 1.0)) if abs(d[2]) < 0.5 else np.array((1.0, 0, 0))
        t = np.cross(a, d)
        b = np.cross(d, t)
        corner = np.stack([-t - b, t - b, t + b, -t + b]) * h
        verts[k::6] = centers[:, None, :] + corner[None]
    idx = np.arange(count)
    px, py = idx % side, idx // side
    uv = np.zeros((count, 4, 2), np.float32)
    for c, (du, dv) in enumerate(((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95))):
        uv[:, c, 0], uv[:, c, 1] = (px + du) / side, (py + dv) / side
    me = bpy.data.meshes.new("probes")
    me.vertices.add(count * 4)
    me.vertices.foreach_set("co", verts.reshape(-1))
    me.loops.add(count * 4)
    me.loops.foreach_set("vertex_index", np.arange(count * 4, dtype=np.int32))
    me.polygons.add(count)
    me.polygons.foreach_set("loop_start", np.arange(0, count * 4, 4, dtype=np.int32))
    me.uv_layers.new(name="uv").data.foreach_set("uv", uv.reshape(-1))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new("probes", me)
    bpy.context.scene.collection.objects.link(ob)
    for flag in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        setattr(ob, flag, False)
    return ob, centers, side


def bake(ob, side, samples):
    img = bpy.data.images.new("bake", side, side, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    m = diffuse_material((1, 1, 1))
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    m.node_tree.nodes.active = node
    ob.data.materials.clear()
    ob.data.materials.append(m)
    sc = bpy.context.scene
    sc.cycles.samples = samples
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True, target="IMAGE_TEXTURES")
    buf = np.empty(side * side * 4, np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape(-1, 4)[:, :3]


def setup_cycles():
    sc = bpy.context.scene
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        break
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = sc.cycles.diffuse_bounces = 8
    sc.cycles.sample_clamp_indirect = 4
    world = bpy.data.worlds.new("ciel")
    world.use_nodes = True
    if not world.node_tree.nodes.get("Background"):
        world.node_tree.nodes.new("ShaderNodeBackground")
    sc.world = world
    return world.node_tree.nodes["Background"]


# ------------------------------------------------------------------ cases dans les murs

def house_tree(probes):
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for o in bpy.data.objects:
        if o.type != "MESH" or o is probes:
            continue
        me = o.evaluated_get(dg).data
        base = len(verts)
        verts.extend(o.matrix_world @ v.co for v in me.vertices)
        polys.extend([base + i for i in p.vertices] for p in me.polygons)
    return BVHTree.FromPolygons(verts, polys)


def solid_cells(tree, centers, plan):
    """Sondes noyées dans un mur, une dalle ou les combles : elles ne valent rien, on les remplira avec leurs voisines."""
    levels = [(lv["z"] - 0.02, lv["z"] + lv["height"] + 0.02, [tuple(p) for p in lv["footprint"]], [[tuple(p) for p in r["polygon"]] for r in lv["rooms"]]) for lv in plan["levels"]]
    top = levels[-1][1]
    rays = [Vector(d) for d in DIRS]
    bad = np.zeros(len(centers), bool)
    for i, c in enumerate(centers):
        xy, z = (c[0], c[1]), c[2]
        covered = any(inside(xy, lv[2]) for lv in levels)
        if z > top and covered:
            bad[i] = True
            continue
        in_room = any(lv[0] <= z <= lv[1] and any(inside(xy, r) for r in lv[3]) for lv in levels)
        p = Vector(c)
        back = 0
        for d in rays:
            hit, normal, _, _ = tree.ray_cast(p, d, 1.5)
            if hit is not None and normal.dot(d) > 0.05:
                back += 1
        # Dans une pièce, une face vue de dos peut venir d'un objet mince ; dans l'épaisseur des murs, une seule suffit.
        bad[i] = back >= (3 if in_room or not covered else 1)
    return bad


def open_links(tree, centers, n, step):
    """Pour chaque axe : la sonde i voit-elle sa voisine i+1 ? (On ne lisse jamais à travers un mur, même mince.)"""
    links = []
    for axis in range(3):
        d = Vector([1.0 if k == axis else 0.0 for k in range(3)])
        seen = np.fromiter((tree.ray_cast(Vector(c), d, step[axis])[0] is None for c in centers), bool, len(centers)).reshape(n)
        last = [slice(None)] * 3
        last[axis] = -1
        seen[tuple(last)] = False
        links.append(seen)
    return links


def smooth(vol, ok, links, passes=3):
    """Lissage entre voisines qui se voient : efface le grain du calcul."""
    for _ in range(passes):
        acc, weight = vol * 2.0, np.full(ok.shape, 2.0)
        for axis, link in enumerate(links):
            fwd = link & ok & np.roll(ok, -1, axis)                 # i <-> i+1
            back = np.roll(fwd, 1, axis)
            acc += np.roll(vol, -1, axis) * fwd[..., None] + np.roll(vol, 1, axis) * back[..., None]
            weight += fwd.astype(float) + back
        vol = np.where(ok[..., None], acc / weight[..., None], vol)
    return vol


def fill(vol, ok, passes=5):
    """Remplit les cases invalides avec la moyenne de leurs voisines valides (de proche en proche)."""
    vol, ok = vol * ok[..., None], ok.copy()
    for _ in range(passes):
        acc, weight = np.zeros_like(vol), np.zeros(ok.shape)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if dx or dy or dz:
                        w = 1.0 / (dx * dx + dy * dy + 4 * dz * dz)
                        acc += np.roll(vol, (dx, dy, dz), (0, 1, 2)) * w
                        weight += np.roll(ok, (dx, dy, dz), (0, 1, 2)) * w
        new = (~ok) & (weight > 0)
        vol[new] = acc[new] / weight[new][:, None]
        ok = ok | new
    return vol


LUMA = np.array([0.2126, 0.7152, 0.0722])


def zones(centers, plan, n):
    """Numéro de pièce de chaque sonde (-1 = dehors ou dans un passage)."""
    out = np.full(len(centers), -1)
    rooms = [(lv["z"] - 0.1, lv["z"] + lv["height"] + 0.1, [tuple(p) for p in r["polygon"]]) for lv in plan["levels"] for r in lv["rooms"]]
    for i, c in enumerate(centers):
        for k, (z0, z1, poly) in enumerate(rooms):
            if z0 <= c[2] <= z1 and inside((c[0], c[1]), poly):
                out[i] = k
                break
    return out.reshape(n)


def adapt(vol, ok, links, zone, name):
    """
    Lumière physique (6 directions × RVB) -> valeur d'affichage 0..1 par direction. De jour, le gain dépend de la clarté
    moyenne de la pièce (l'œil s'habitue) ; le soir, tous les plafonniers se valent : gain fixe.
    """
    v = vol.reshape(*ok.shape, 6, 3)
    lum = v @ LUMA
    if name == "soir":
        return 1 - np.exp(-NIGHT_GAIN * lum)
    around = np.log(np.maximum(lum.mean(-1, keepdims=True), 1e-4))
    for k in range(zone.max() + 1):
        here = (zone == k) & ok
        if here.any():
            around[here] = around[here].mean()
    around = np.exp(smooth(around, ok, links, passes=10))        # transition douce aux portes
    gain = EYE_GAIN * np.power(around / EYE_REF, -EYE_ADAPT)
    return 1 - np.exp(-gain * lum)


# ------------------------------------------------------------------ fichier

def encode(shown, vol):
    """8 valeurs de 0 à 127 par sonde : 6 clartés d'affichage et 2 teintes (rouge et bleu rapportés à la luminance, ÷ 2)."""
    mean = vol.reshape(*shown.shape[:3], 6, 3).mean(3)
    luma = np.maximum(mean @ LUMA, 1e-6)
    tint = np.round(np.clip(np.stack([mean[..., 0] / luma, mean[..., 2] / luma], -1) / 2, 0, 1) * 63) / 63
    # Repère Three.js : x = x, y = z (haut), z = -y. Ordre des faces : +X -X +Y(haut) -Y(bas) +Z(-y du plan) -Z.
    faces = np.concatenate([shown[..., [0, 1, 4, 5, 3, 2]], tint], -1)[:, ::-1]   # z = -y : on retourne l'axe
    return (np.transpose(faces, (1, 2, 0, 3)) * 127 + 0.5).astype(np.uint8)       # [z][y][x] : ordre des textures 3D


def pack(sets, origin, n, step, path):
    nx, ny, nz = n
    header = {
        "version": 1,
        "size": [nx, nz, ny],
        "step": [round(step[0], 5), round(step[2], 5), round(step[1], 5)],
        "origin": [round(origin[0], 4), round(origin[2], 4), round(-(origin[1] + (ny - 1) * step[1]), 4)],
        "sets": [name for name, _, _ in sets],
    }
    payload = []
    for _, shown, vol in sets:
        data = encode(shown, vol)
        for part in (data[..., :4], data[..., 4:]):
            delta = part.astype(np.int16)
            for axis in (2, 1, 0):                                                      # écarts le long de x, y et z : moitié moins lourd
                delta = np.diff(delta, axis=axis, prepend=0)
            payload.append(np.transpose(delta, (3, 0, 1, 2)).astype(np.uint8).tobytes())   # canal par canal, modulo 256
    raw = json.dumps(header).encode() + b"\n" + b"".join(payload)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(gzip.compress(raw, 9, mtime=0))
    print(f"[bake_light] {path} : {nx}x{ny}x{nz} sondes, {os.path.getsize(path) / 1024:.0f} Ko")


def debug_slices(sets, n, folder):
    os.makedirs(folder, exist_ok=True)
    for name, shown, _ in sets:
        np.save(os.path.join(folder, f"{name}.npy"), shown.astype(np.float32))


def main():
    files, cell, samples, debug = args_after_dashes()
    plan = json.load(open(files[0], encoding="utf-8"))
    load_house(files[1], plan)
    background = setup_cycles()
    add_portals(plan)
    lamps = add_lamps(plan)
    origin, n, step = grid_of(plan, cell)
    probes, centers, side = probe_mesh(origin, n, step)
    print(f"[bake_light] {len(centers)} sondes, image {side}², {len(lamps)} plafonniers dont {sum(b for _, b in lamps)} dans des pièces aveugles")
    tree = house_tree(probes)
    ok = ~solid_cells(tree, centers, plan).reshape(n)
    zone = zones(centers, plan, n)
    links = open_links(tree, centers, n, step)
    power = {ob: ob.data.energy for ob, _ in lamps}
    sets = []
    for name, sky in (("jour", 1.0), ("soir", 0.0)):
        background.inputs["Color"].default_value = (1, 1, 1, 1)
        background.inputs["Strength"].default_value = sky
        for ob, blind in lamps:
            ob.hide_render = bool(sky) and not blind
            ob.data.energy = power[ob] * (DAY_LAMP if sky else 1)
        values = bake(probes, side, samples)[: len(centers) * 6].reshape(*n, 18).astype(np.float64)
        if sky:
            ok &= values.mean(-1) > 1e-4                          # vides sans ouverture (gaines, angles de cloisons)
        vol = smooth(values, ok, links, passes=4)
        tint = fill(smooth(vol, ok, links, passes=8), ok)
        sets.append((name, fill(adapt(vol, ok, links, zone, name), ok), tint))
    pack(sets, origin, n, step, files[2])
    if debug:
        debug_slices(sets, n, debug)
        json.dump({"origin": origin, "n": n, "step": step}, open(os.path.join(debug, "grid.json"), "w"))


main()
