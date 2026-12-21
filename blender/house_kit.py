"""
Briques communes de la fabrique de maisons (Blender) : matériaux, maillages de base, chemins de murs, dalles.

Utilisé par plan_to_house.py et les modules house_*.py. Aucune règle métier ici : seulement de la géométrie.
"""
from __future__ import annotations

import json
import math
import os

import bpy  # doit être importé AVANT bmesh/mathutils quand on utilise le module pip `bpy`
import bmesh
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = json.load(open(os.path.join(ROOT, "public", "data", "lib-materials.json"), encoding="utf-8"))["materials"]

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


def lib(name: str):
    """Matière partagée avec le site (public/data/lib-materials.json) : dans le .glb, seul le nom `lib_<name>` compte."""
    d = LIB[name]
    return material(f"lib_{name}", d["color"], d.get("roughness", 0.8), d.get("metalness", 0.0), d.get("opacity", 1.0))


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


def add_bevel(obj, width=0.02, segments=2, angle=35, sharp=()):
    """Arrondit les arêtes vives. `sharp` : points [x, y] dont l'arête verticale reste vive (bout de mur contre un autre)."""
    m = obj.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segments
    if not sharp:
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(angle)
        return
    m.limit_method = "WEIGHT"
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    weight = bm.edges.layers.float.new("bevel_weight_edge")
    for e in bm.edges:
        a, b = (v.co for v in e.verts)
        upright = math.hypot(a.x - b.x, a.y - b.y) < 1e-4
        kept = upright and any(math.hypot(a.x - x, a.y - y) < 1e-3 for x, y in sharp)
        e[weight] = float(not kept and len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle))
    bm.to_mesh(obj.data)
    bm.free()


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


def slope_axes(face):
    """Pan de toit : (horizontale, montée de la pente), pour que les tuiles suivent la pente. None pour une face droite."""
    n = face.normal
    if not 0.15 < abs(n.z) < 0.985 or face.calc_area() < 0.05:
        return None
    up = (Vector((0, 0, 1)) - n * n.z).normalized()
    return up.cross(n), up


def box_uv_meters(obj, smooth=False, upright=False):
    """Projection UV « boîte » en mètres (coordonnées locales), calculée après les modifiers.

    upright : fil du bois vertical (vantaux, volets) ; u suit alors la hauteur.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        slope = slope_axes(f)
        for lp in f.loops:
            p = lp.vert.co
            if slope:
                lp[uv].uv = (p.dot(slope[0]), p.dot(slope[1]))
            else:
                flat = (p.y, p.z) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)
                lp[uv].uv = flat[::-1] if upright and ax != 2 else flat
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


def frame_matrix(p2, ang, z):
    return Matrix.Translation((p2.x, p2.y, z)) @ Matrix.Rotation(ang, 4, "Z")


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


def rect_of(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return [min(xs), min(ys), max(xs), max(ys)]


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
