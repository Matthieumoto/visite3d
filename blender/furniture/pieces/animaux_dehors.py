"""Bêtes du dehors : la ruche. (La niche et le poulailler sont dans jardin_cabanes.py.)

Ruche Dadant : piètement, plateau et planche de vol, corps, hausse, toit plat de tôle et sa pierre contre le vent.
"""
from kit import piece
from pieces.exterieur import nuance

RUCHES = [("miel", "Jaune miel", "#e0ad48"), ("bleu", "Bleu lavande", "#8a9cc6"), ("sauge", "Vert sauge", "#93a58a"), ("blanc", "Blanc", "#f0ede4")]
PEINT, SOMBRE = "tint_wood_painted", "#2a2521"


def caisse_ruche(k, w, d, h, z, ton="#ffffff", poignee=True):
    """Caisse d'apiculteur : planches assemblées à queues droites aux angles, tasseaux de prise sur les côtés, joint creux en bas."""
    e, n = 0.024, max(3, round(h / 0.055) | 1)
    k.box((w - 0.004, d - 0.004, 0.004), (0, 0, z), "lib_foliage", r=0, color=SOMBRE)                         # ombre du joint
    z, h = z + 0.003, h - 0.003
    for s in (-1, 1):
        k.box((w - 2 * e, e, h), (0, s * (d - e) / 2, z), PEINT, r=0.0015, seg=1, grain=0, color=nuance(k, ton, 0.05))
        k.box((e, d - 2 * e, h), (s * (w - e) / 2, 0, z), PEINT, r=0.0015, seg=1, grain=1, color=nuance(k, ton, 0.05))
        for t in (-1, 1):                                    # queues droites : bouts de bois alternés, un peu plus sombres une fois sur deux
            for i in range(n):
                pas = h / n
                k.box((e, e, pas - 0.0012), (s * (w - e) / 2, t * (d - e) / 2, z + i * pas + 0.0006), PEINT, r=0, grain=0 if i % 2 else 1, color=nuance(k, ton, 0.03) if i % 2 else nuance(k, ton, 0.20))
    if poignee:
        for s in (-1, 1):
            k.box((0.022, d * 0.62, 0.030), (s * (w / 2 + 0.011), 0, z + h * 0.66), PEINT, r=0.004, grain=1, color=ton)
            k.box((w * 0.34, 0.006, 0.022), (0, s * (d / 2 - 0.0022), z + h * 0.66), "lib_foliage", r=0.002, seg=1, color="#3b332c")                        # prise creusée
            k.box((w * 0.36, 0.010, 0.008), (0, s * (d / 2 + 0.003), z + h * 0.66 + 0.021), PEINT, r=0.002, seg=1, grain=0, color=ton)


@piece("ruche", "Ruche", "outdoor", "outdoor_decor", variants=RUCHES, budget=6000, styles=["jardin", "classique"],
       tags=["jardin", "ruche", "abeilles", "apiculture", "miel", "bois", "potager", "verger", "animal"])
def ruche(k):
    w, d, z = 0.500, 0.440, 0.330
    # piètement de pin : quatre pieds évasés, ceinture, deux entretoises
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.sweep([(sx * (w / 2 + 0.010), sy * (d / 2 - 0.004), 0), (sx * (w / 2 - 0.045), sy * (d / 2 - 0.050), z - 0.004)], (0.044, 0.044), "lib_pine", up=(0, 1, 0), corner=0.003)
    for s in (-1, 1):
        k.box((w + 0.010, 0.022, 0.070), (0, s * (d / 2 - 0.010), z - 0.070), "lib_pine", r=0.002, seg=1, grain=0)
        k.box((0.022, d - 0.042, 0.070), (s * (w / 2 - 0.012), 0, z - 0.070), "lib_pine", r=0.002, seg=1, grain=1)
        k.box((0.020, d - 0.060, 0.036), (s * (w / 2 - 0.016), 0, 0.105), "lib_pine", r=0.002, seg=1, grain=1)
    # plateau et planche de vol
    k.box((w, d + 0.004, 0.030), (0, 0, z), PEINT, r=0.002, seg=1, grain=0, color="#d9d9d9")
    k.box((w * 0.86, 0.105, 0.016), (0, -d / 2 - 0.050, z + 0.010), PEINT, r=0.003, grain=0, rot=(9, 0, 0), color="#e8e8e8")
    for s in (-1, 1):
        k.prism([(0, 0), (0.075, 0), (0, -0.055)], 0.018, (s * w * 0.33 - 0.009, -d / 2, z + 0.004), PEINT, r=0.001, rot=(90, 0, -90), color="#d9d9d9")
        k.box((0.024, d - 0.030, 0.022), (s * (w / 2 - 0.012), 0.013, z + 0.030), PEINT, r=0.001, seg=1, grain=1)
    k.box((w - 0.048, 0.024, 0.022), (0, d / 2 - 0.012, z + 0.030), PEINT, r=0.001, seg=1, grain=0)
    k.box((w - 0.050, 0.004, 0.022), (0, -d / 2 + 0.030, z + 0.030), "lib_foliage", r=0, color=SOMBRE)
    k.box((w - 0.050, 0.0014, 0.021), (0, -d / 2 + 0.006, z + 0.0305), "lib_zinc", r=0)                           # grille d'entrée à arches
    for i in range(9):
        x = (i - 4) * 0.034
        k.prism([(-0.0065, 0), (0.0065, 0), (0.0065, 0.007), (0.0045, 0.0115), (0, 0.0132), (-0.0045, 0.0115), (-0.0065, 0.007)], 0.0008, (x, -d / 2 + 0.0052, z + 0.0310), "lib_foliage", r=0, rot=(90, 0, 0), color=SOMBRE)
    # corps, hausse, toit
    corps_ = z + 0.052
    caisse_ruche(k, w, d, 0.310, corps_)
    hausse = corps_ + 0.310
    caisse_ruche(k, w, d, 0.170, hausse, "#e9e9e9")
    toit = hausse + 0.170
    k.box((w + 0.010, d + 0.010, 0.012), (0, 0, toit), PEINT, r=0.001, seg=1, grain=0, color="#cfcfcf")
    k.box((w + 0.034, d + 0.034, 0.078), (0, 0, toit - 0.030), "lib_zinc", r=0.004)
    for s in (-1, 1):
        for t in (-1, 1):                                    # plis soudés aux angles, vis
            k.box((0.030, 0.0016, 0.066), (s * (w / 2 - 0.002), t * (d / 2 + 0.0176), toit - 0.026), "lib_zinc", r=0.0006, seg=1, color="#d5d5d5")
            k.cyl(0.0042, 0.0036, 0.0016, (s * (w / 2 - 0.10), t * (d / 2 + 0.0172), toit - 0.012), "lib_steel", seg=8, bevel=0, rot=(90 * -t, 0, 0))
    pierre = k.sphere(0.085, (0.045, -0.015, toit + 0.043), "lib_stoneware", scale=(1.25, 0.86, 0.50), sub=3, color="#c9c6c0", rot=(0, 0, 24))
    k.rumple(pierre, 0.022, 0.075)
    for s in (-1, 1):                                        # attaches entre corps et hausse
        for z_ in (corps_ + 0.265,):
            k.box((0.0024, 0.026, 0.085), (s * (w / 2 + 0.0012), -d / 2 + 0.050, z_), "lib_steel", r=0.0008, seg=1)
            k.tube([(s * (w / 2 + 0.006), -d / 2 + 0.040, z_ + 0.012), (s * (w / 2 + 0.010), -d / 2 + 0.040, z_ + 0.048), (s * (w / 2 + 0.010), -d / 2 + 0.060, z_ + 0.048), (s * (w / 2 + 0.006), -d / 2 + 0.060, z_ + 0.012)],
                   0.0016, "lib_steel", seg=5, closed=True)
