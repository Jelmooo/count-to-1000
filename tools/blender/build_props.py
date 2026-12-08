"""Furniture and props. Each prop is modelled around its own origin (floor centre, front facing -Y),
kept once in the Props_Library collection, and placed in the house as linked copies."""
exec(bpy.data.texts["ctt_lib"].as_string())

for cn in ("Props_Library", "Props_Ground", "Props_Upper"):
    c = bpy.data.collections.get(cn)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
LIB = coll("Props_Library"); PG = coll("Props_Ground", bpy.data.collections["House"]); PU = coll("Props_Upper", bpy.data.collections["House"])
TMP = coll("_tmp")

P = dict(
    oak=mat("M_Wood_Oak", 0xa98558, 0.5), dark=mat("M_Wood_Dark", 0x4f3f33, 0.5), white=mat("M_Paint_White", 0xf0eee8, 0.45),
    cab=mat("M_Kitchen_Cabinet", 0xd9dcd8, 0.4), top=mat("M_Kitchen_Worktop", 0x2f3134, 0.3), steel=mat("M_Steel", 0xc4c7ca, 0.25, 1.0),
    black=mat("M_Black_Matte", 0x17181a, 0.6), sofa=mat("M_Fabric_Sofa", 0x66736f, 1.0), arm=mat("M_Fabric_Armchair", 0x8a6650, 1.0),
    linen=mat("M_Linen_White", 0xe9e6df, 1.0), duvet=mat("M_Duvet_Blue", 0x8f9aae, 1.0), duvet2=mat("M_Duvet_Grey", 0x767d8a, 1.0),
    rug=mat("M_Rug", 0x8a7f86, 1.0), mattr=mat("M_Mattress", 0xdedbd2, 1.0), ceramic=mat("M_Ceramic", 0xf4f4f1, 0.15),
    lampshade=mat("M_Lampshade", 0xf1e3c4, 0.8, emit=0.6), bulb=mat("M_Bulb", 0xffe2b8, 0.5, emit=4.0), plush=mat("M_Plush_Rabbit", 0xbfae98, 1.0),
    yellow=mat("M_Raincoat_Yellow", 0xd9b23a, 0.45), coat=mat("M_Coat_Dark", 0x4a4f55, 0.9), shoe=mat("M_Shoe_Leather", 0x7a3a2e, 0.5),
    card=mat("M_Cardboard", 0xa58a5f, 0.9), paper=mat("M_Paper", 0xf3f1ea, 0.8), mush=mat("M_Food_Mushroom", 0x7a6a55, 0.6),
    radiator=mat("M_Radiator", 0xeceae4, 0.4), curtain=mat("M_Curtain", 0xd8d2c6, 1.0), mirror=mat("M_Mirror", 0xdfe6ea, 0.02, 1.0),
    red=mat("M_Album_Red", 0x5a2f2a, 0.6), scarf=mat("M_Scarf_Grey", 0x8a8d92, 1.0), brush1=mat("M_Plastic_Orange", 0xd9a13a, 0.4),
    brush2=mat("M_Plastic_Blue", 0x3f5d7a, 0.4), brush3=mat("M_Plastic_Green", 0x4a7a5a, 0.4), mat_=mat("M_Doormat", 0x4a4032, 1.0),
    book=[mat(f"M_Book_{i}", c, 0.7) for i, c in enumerate([0x6f5a4a, 0x5a6a70, 0x7a6f58, 0x504a58, 0x7a4038, 0x3f5a50])],
    cloth=[mat(f"M_Cloth_{i}", c, 1.0) for i, c in enumerate([0x8a3d3a, 0x44506a, 0xd8d2c4, 0x56705c])],
)

def prop(name, parts):
    """Join freshly made parts (all in TMP) into one library object at the origin."""
    o = join(name, parts)
    for c in list(o.users_collection): c.objects.unlink(o)
    LIB.objects.link(o); o.location = (0, 0, 0)
    return o
def B(size, c, m, bevel=0.006): return box("p", size, c, m, TMP, bevel=bevel, origin=(0, 0, 0))
def Cy(r, h, c, m, axis='Z', r2=None, segs=20):
    o = cyl("p", r, h, (0, 0, 0), m, TMP, segs=segs, r2=r2, axis=axis); o.data.transform(Matrix.Translation(c)); return o
def Lathe(profile, m, segs=32):
    """Solid of revolution about Z from (radius, height) points, listed bottom centre -> outside -> inside."""
    bm = bmesh.new(); rings = []
    for r, h in profile:
        rings.append([bm.verts.new((0, 0, h))] if r < 1e-6 else [bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), h)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(a) == 1: bm.faces.new((a[0], b[k2], b[k]))
            elif len(b) == 1: bm.faces.new((a[k], a[k2], b[0]))
            else: bm.faces.new((a[k], a[k2], b[k2], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish("p", bm, m, TMP, (0, 0, 0), smooth=True)
def S(r, c, m, scale=(1, 1, 1)):
    o = sphere("p", r, (0, 0, 0), m, TMP, scale=scale); o.data.transform(Matrix.Translation(c)); return o
def legs(w, d, h, m, t=0.045, inset=0.04):
    return [B((t, t, h), (sx * (w / 2 - inset), sy * (d / 2 - inset), h / 2), m, 0.004) for sx in (-1, 1) for sy in (-1, 1)]
def place(lib, col, x, z, rot=0.0, y=0.0, name=None):
    """Linked copy at game (x, z); rot in degrees about the vertical, 0 = front facing game -z (Blender +Y)... see FRONT note."""
    o = bpy.data.objects.new(name or lib.name.replace("SM_", "") , lib.data); col.objects.link(o)
    o.location = (x, -z, y); o.rotation_euler = (0, 0, math.radians(rot)); return o

L = {}
# ---------------------------------------------------------------- dining
L["table"] = prop("SM_DiningTable", [B((1.5, 0.9, 0.04), (0, 0, 0.73), P["oak"], 0.008), B((1.34, 0.74, 0.07), (0, 0, 0.675), P["oak"], 0.003)] + legs(1.4, 0.8, 0.71, P["oak"], 0.06))
L["chair"] = prop("SM_DiningChair", [B((0.42, 0.42, 0.035), (0, 0, 0.45), P["oak"], 0.008)] + legs(0.4, 0.4, 0.44, P["oak"], 0.035, 0.03)
    + [B((0.035, 0.035, 0.5), (sx * 0.17, 0.185, 0.7), P["oak"], 0.004) for sx in (-1, 1)] + [B((0.38, 0.02, 0.07), (0, 0.185, z), P["oak"], 0.004) for z in (0.62, 0.76, 0.9)])
L["plate"] = prop("SM_Plate", [Cy(0.125, 0.012, (0, 0, 0.006), P["ceramic"], r2=0.09, segs=32), Cy(0.09, 0.006, (0, 0, 0.013), P["ceramic"], segs=32)])
L["mushrooms"] = prop("SM_Mushrooms", [S(0.022, (math.cos(a * 2.4) * 0.03 * (1 + a % 3) / 2, math.sin(a * 2.4) * 0.03 * (1 + a % 3) / 2, 0.015), P["mush"], (1, 1, 0.6)) for a in range(9)])
L["fork"] = prop("SM_Fork", [B((0.012, 0.11, 0.004), (0, -0.035, 0.002), P["steel"], 0.001), B((0.024, 0.05, 0.004), (0, 0.045, 0.002), P["steel"], 0.001)])
L["pendant"] = prop("SM_PendantLamp", [Cy(0.17, 0.2, (0, 0, -0.1), P["lampshade"], r2=0.06), Cy(0.004, 0.75, (0, 0, 0.375), P["black"]), Cy(0.04, 0.03, (0, 0, 0.75), P["white"]), S(0.04, (0, 0, -0.16), P["bulb"])])
# ---------------------------------------------------------------- kitchen run: 4.6 m, front faces -Y
parts = [B((4.6, 0.58, 0.1), (0, 0.01, 0.05), P["black"], 0), B((4.6, 0.6, 0.78), (0, 0, 0.49), P["cab"], 0.003), B((4.64, 0.64, 0.04), (0, -0.01, 0.9), P["top"], 0.004),
         B((4.6, 0.02, 0.56), (0, 0.29, 1.2), P["white"], 0), B((4.6, 0.34, 0.7), (0, 0.13, 1.85), P["cab"], 0.003)]
for i in range(8):
    x = -2.3 + 0.2875 + i * 0.575
    if i not in (5, 6): parts.append(B((0.555, 0.018, 0.7), (x, -0.305, 0.5), P["cab"], 0.004)); parts.append(B((0.14, 0.02, 0.012), (x, -0.325, 0.8), P["steel"], 0.002))
    parts.append(B((0.555, 0.018, 0.66), (x, -0.045, 1.85), P["cab"], 0.004)); parts.append(B((0.012, 0.02, 0.12), (x + 0.22, -0.06, 1.6), P["steel"], 0.002))
# oven under the hob (units 5-6), hob, extractor. Placed turned 180, so local +x is game x below 7.2:
# hob at game x 5.9, sink at game x 8.2, where the story expects them
parts += [B((0.6, 0.02, 0.6), (1.3, -0.305, 0.52), P["black"], 0.004), B((0.46, 0.03, 0.02), (1.3, -0.33, 0.76), P["steel"], 0.003),
          B((0.58, 0.5, 0.01), (1.3, -0.02, 0.925), P["black"], 0.002), B((0.6, 0.45, 0.08), (1.3, 0.06, 1.46), P["steel"], 0.006)]
parts += [Cy(0.085, 0.004, (1.3 + sx * 0.14, -0.02 + sy * 0.12, 0.932), P["top"], segs=24) for sx in (-1, 1) for sy in (-1, 1)]
# sink and tap
parts += [B((0.62, 0.44, 0.012), (-1.0, -0.02, 0.925), P["steel"], 0.004), B((0.5, 0.32, 0.01), (-1.0, -0.03, 0.905), P["black"], 0),
          Cy(0.014, 0.26, (-1.0, 0.2, 1.05), P["steel"]), Cy(0.012, 0.18, (-1.0, 0.11, 1.18), P["steel"], axis='Y')]
L["kitchen"] = prop("SM_KitchenRun", parts)
# frying pan: a real open pan (lathed wall with an inside), handle, a little food in it
L["pan"] = prop("SM_FryingPan", [Lathe([(0, 0), (0.115, 0), (0.15, 0.05), (0.143, 0.052), (0.11, 0.008), (0, 0.008)], P["black"]),
                                 B((0.2, 0.025, 0.014), (0.245, 0, 0.05), P["black"], 0.004), Cy(0.1, 0.008, (0, 0, 0.012), P["mush"], segs=24)])
L["fridge"] = prop("SM_Fridge", [B((0.6, 0.62, 1.85), (0, 0, 0.925), P["steel"], 0.01), B((0.02, 0.02, 0.5), (-0.24, -0.325, 1.3), P["black"], 0.004), B((0.6, 0.004, 0.006), (0, -0.312, 0.75), P["black"], 0)])
L["phone"] = prop("SM_Phone", [B((0.072, 0.148, 0.009), (0, 0, 0.0045), P["black"], 0.003)])
L["lighter"] = prop("SM_Lighter", [B((0.024, 0.012, 0.06), (0, 0, 0.03), P["brush1"], 0.003), B((0.02, 0.012, 0.014), (0, 0, 0.067), P["steel"], 0.002)])
L["notebook"] = prop("SM_Notebook", [B((0.15, 0.21, 0.014), (0, 0, 0.007), P["black"], 0.003), B((0.144, 0.204, 0.01), (0.002, 0, 0.008), P["paper"], 0)])
L["drawing"] = prop("SM_Drawing", [B((0.297, 0.21, 0.001), (0, 0, 0.0005), P["paper"], 0)])
L["envelope"] = prop("SM_Envelope", [B((0.23, 0.162, 0.004), (0, 0, 0.002), P["paper"], 0.001)])
L["album"] = prop("SM_PhotoAlbum", [B((0.34, 0.26, 0.045), (0, 0, 0.0225), P["red"], 0.006), B((0.33, 0.25, 0.03), (0.004, 0, 0.0225), P["paper"], 0)])
# ---------------------------------------------------------------- living room
L["sofa"] = prop("SM_Sofa", [B((2.2, 0.92, 0.3), (0, 0, 0.21), P["sofa"], 0.03), B((2.2, 0.24, 0.52), (0, 0.34, 0.62), P["sofa"], 0.05),
    B((0.22, 0.92, 0.36), (-0.99, 0, 0.5), P["sofa"], 0.05), B((0.22, 0.92, 0.36), (0.99, 0, 0.5), P["sofa"], 0.05),
    B((0.86, 0.64, 0.14), (-0.44, -0.08, 0.42), P["sofa"], 0.04), B((0.86, 0.64, 0.14), (0.44, -0.08, 0.42), P["sofa"], 0.04)] + legs(2.1, 0.8, 0.07, P["dark"], 0.05))
L["armchair"] = prop("SM_Armchair", [B((0.82, 0.82, 0.28), (0, 0, 0.22), P["arm"], 0.04), B((0.82, 0.2, 0.55), (0, 0.31, 0.62), P["arm"], 0.05),
    B((0.16, 0.82, 0.3), (-0.33, 0, 0.5), P["arm"], 0.05), B((0.16, 0.82, 0.3), (0.33, 0, 0.5), P["arm"], 0.05)] + legs(0.74, 0.74, 0.08, P["dark"], 0.045))
L["coffee"] = prop("SM_CoffeeTable", [B((1.0, 0.5, 0.035), (0, 0, 0.4), P["dark"], 0.006)] + legs(0.94, 0.44, 0.385, P["dark"], 0.04, 0.03))
bk = [B((0.34, 1.6, 1.9), (0, 0, 0.95), P["dark"], 0.004)]
for sh in range(4):
    x0 = -0.72
    for i in range(11 + sh % 2):
        w = 0.035 + (i * 7 + sh * 3) % 5 * 0.012; hh = 0.2 + (i * 5 + sh) % 4 * 0.03
        bk.append(B((0.2, w, hh), (-0.08, x0 + w / 2, 0.14 + sh * 0.45 + hh / 2), P["book"][(i + sh) % 6], 0.002)); x0 += w + 0.004
        if x0 > 0.66: break
L["bookcase"] = prop("SM_Bookcase", bk)
L["floorlamp"] = prop("SM_FloorLamp", [Cy(0.13, 0.02, (0, 0, 0.01), P["black"]), Cy(0.012, 1.4, (0, 0, 0.71), P["black"]), Cy(0.2, 0.28, (0, 0, 1.5), P["lampshade"], r2=0.14)])
L["rug"] = prop("SM_Rug", [B((2.4, 1.6, 0.012), (0, 0, 0.006), P["rug"], 0.003)])
L["radiator"] = prop("SM_Radiator", [B((1.2, 0.06, 0.55), (0, 0, 0.4), P["radiator"], 0.008)] + [B((0.012, 0.075, 0.5), (-0.56 + i * 0.08, 0, 0.4), P["radiator"], 0.003) for i in range(15)])
L["curtain"] = prop("SM_Curtain", [B((0.05, 0.03, 2.25), (-0.2 + i * 0.045, (i % 2) * 0.03, 1.125), P["curtain"], 0.01) for i in range(10)])
# ---------------------------------------------------------------- hall
L["coatrack"] = prop("SM_CoatRack", [B((0.9, 0.025, 0.12), (0, 0, 1.65), P["oak"], 0.006)] + [Cy(0.008, 0.07, (x, -0.04, 1.63), P["steel"], axis='Y') for x in (-0.3, 0, 0.3)]
    + [B((0.42, 0.1, 0.95), (-0.28, -0.08, 1.12), P["coat"], 0.04), B((0.3, 0.09, 0.56), (0.3, -0.075, 1.32), P["yellow"], 0.035), S(0.09, (0.3, -0.075, 1.62), P["yellow"], (1, 0.6, 1))])
L["shoes"] = prop("SM_ChildShoes", [o for sx in (-1, 1) for o in (B((0.075, 0.2, 0.05), (sx * 0.055, 0, 0.025), P["shoe"], 0.018), B((0.07, 0.09, 0.05), (sx * 0.055, 0.05, 0.065), P["shoe"], 0.018))])
L["doormat"] = prop("SM_Doormat", [B((0.8, 0.5, 0.015), (0, 0, 0.0075), P["mat_"], 0.004)])
L["flyerbox"] = prop("SM_FlyerBox", [B((0.5, 0.36, 0.3), (0, 0, 0.15), P["card"], 0.004), B((0.44, 0.3, 0.02), (0, 0, 0.3), P["paper"], 0)])
L["flyer"] = prop("SM_Flyer", [B((0.21, 0.297, 0.001), (0, 0, 0.0005), P["paper"], 0)])
# ---------------------------------------------------------------- bedrooms
def bed(w, l, duvet, name):
    return prop(name, [B((w, l, 0.26), (0, 0, 0.17), P["oak"], 0.01)] + legs(w - 0.04, l - 0.04, 0.05, P["oak"], 0.06, 0.02)
        + [B((w + 0.04, 0.05, 0.85), (0, l / 2 + 0.01, 0.425), P["oak"], 0.012), B((w - 0.04, l - 0.04, 0.16), (0, 0, 0.38), P["mattr"], 0.04),
           B((w + 0.02, l * 0.68, 0.09), (0, -l * 0.15, 0.48), duvet, 0.04)]
        + [B((0.62, 0.38, 0.1), (x, l / 2 - 0.26, 0.5), P["linen"], 0.045) for x in ([0] if w < 1.2 else [-w / 4, w / 4])])
L["bed_s"] = bed(0.95, 1.95, P["duvet"], "SM_BedSingle"); L["bed_d"] = bed(1.8, 2.1, P["duvet2"], "SM_BedDouble")
L["nightstand"] = prop("SM_Nightstand", [B((0.42, 0.38, 0.45), (0, 0, 0.275), P["oak"], 0.006), B((0.36, 0.015, 0.16), (0, -0.195, 0.36), P["oak"], 0.004), Cy(0.012, 0.02, (0, -0.21, 0.36), P["steel"], axis='Y')] + legs(0.38, 0.34, 0.05, P["oak"], 0.035, 0.02))
L["wardrobe"] = prop("SM_Wardrobe", [B((1.8, 0.6, 2.0), (0, 0, 1.0), P["white"], 0.006)] + [B((0.585, 0.018, 1.9), (x, -0.305, 1.0), P["white"], 0.004) for x in (-0.6, 0, 0.6)] + [B((0.012, 0.02, 0.2), (x, -0.325, 1.05), P["steel"], 0.002) for x in (-0.34, 0.26, 0.34)])
L["desk"] = prop("SM_ChildDesk", [B((0.9, 0.5, 0.03), (0, 0, 0.645), P["white"], 0.006)] + legs(0.86, 0.46, 0.63, P["oak"], 0.04, 0.03) + [B((0.4, 0.42, 0.1), (0.2, 0, 0.57), P["white"], 0.004)])
L["schoolbook"] = prop("SM_SchoolBook", [B((0.21, 0.297, 0.01), (0, 0, 0.005), P["brush2"], 0.002)])
L["kidchair"] = prop("SM_ChildChair", [B((0.34, 0.34, 0.03), (0, 0, 0.36), P["white"], 0.008)] + legs(0.32, 0.32, 0.35, P["oak"], 0.03, 0.025)
    + [B((0.03, 0.03, 0.36), (sx * 0.14, 0.15, 0.55), P["oak"], 0.004) for sx in (-1, 1)] + [B((0.3, 0.02, 0.12), (0, 0.15, 0.66), P["white"], 0.006)])
L["clothes"] = prop("SM_FoldedClothes", [B((0.3, 0.26, 0.035), (0, 0, 0.0175 + i * 0.037), P["cloth"][i], 0.012) for i in range(4)])
L["shelf"] = prop("SM_WallShelf", [B((1.4, 0.24, 0.03), (0, 0, 0), P["white"], 0.004), B((0.03, 0.2, 0.16), (-0.55, 0.01, -0.09), P["white"], 0.004), B((0.03, 0.2, 0.16), (0.55, 0.01, -0.09), P["white"], 0.004)])
L["rabbit"] = prop("SM_MisterRabbit", [S(0.09, (0, 0, 0.1), P["plush"], (1, 0.9, 1.15)), S(0.065, (0, -0.01, 0.25), P["plush"]), S(0.03, (0, -0.07, 0.235), P["plush"], (1, 1, 0.8)),
    S(0.022, (-0.03, 0, 0.36), P["plush"], (0.9, 0.5, 3.2)), S(0.022, (0.03, 0, 0.36), P["plush"], (0.9, 0.5, 3.2)),
    S(0.03, (-0.085, -0.03, 0.1), P["plush"], (0.8, 1, 1.6)), S(0.03, (0.085, -0.03, 0.1), P["plush"], (0.8, 1, 1.6)),
    S(0.035, (-0.05, -0.08, 0.03), P["plush"], (0.8, 1.7, 0.8)), S(0.035, (0.05, -0.08, 0.03), P["plush"], (0.8, 1.7, 0.8)),
    S(0.008, (-0.024, -0.058, 0.265), P["black"]), S(0.008, (0.024, -0.058, 0.265), P["black"])])
L["shoebox"] = prop("SM_Shoebox", [B((0.32, 0.2, 0.11), (0, 0, 0.055), P["card"], 0.003), B((0.33, 0.21, 0.025), (0, 0, 0.115), P["card"], 0.003)])
L["scarf"] = prop("SM_Scarf", [B((0.3, 0.14, 0.03), (0, 0, 0.015), P["scarf"], 0.012), B((0.14, 0.12, 0.025), (0.1, 0.03, 0.04), P["scarf"], 0.01)])
# ---------------------------------------------------------------- bathroom
L["basin"] = prop("SM_Basin", [B((0.6, 0.44, 0.14), (0, 0, 0.83), P["ceramic"], 0.03), Cy(0.07, 0.76, (0, 0.05, 0.38), P["ceramic"]), B((0.44, 0.3, 0.02), (0, -0.02, 0.895), P["steel"], 0.006),
    Cy(0.012, 0.12, (0, 0.17, 0.96), P["steel"]), Cy(0.01, 0.1, (0, 0.125, 1.01), P["steel"], axis='Y')])
L["mirror"] = prop("SM_BathMirror", [B((0.5, 0.02, 0.7), (0, 0, 0), P["mirror"], 0.003)])
L["cup"] = prop("SM_ToothbrushCup", [Cy(0.035, 0.09, (0, 0, 0.045), P["ceramic"], r2=0.03), B((0.011, 0.011, 0.17), (0.01, 0, 0.11), P["brush2"], 0.003), B((0.011, 0.011, 0.17), (-0.012, 0.01, 0.11), P["brush3"], 0.003)])
L["toothbrush"] = prop("SM_Toothbrush_Layla", [B((0.01, 0.01, 0.14), (0, 0, 0.07), P["brush1"], 0.003), B((0.012, 0.008, 0.025), (0, -0.006, 0.13), P["paper"], 0.002)])
L["bath"] = prop("SM_Bathtub", [B((1.6, 0.75, 0.55), (0, 0, 0.275), P["ceramic"], 0.03), B((1.44, 0.59, 0.02), (0, 0, 0.545), P["steel"], 0.01)])
L["toilet"] = prop("SM_Toilet", [B((0.38, 0.2, 0.38), (0, 0.2, 0.6), P["ceramic"], 0.02), Cy(0.19, 0.4, (0, -0.08, 0.2), P["ceramic"], r2=0.14), Cy(0.2, 0.03, (0, -0.08, 0.415), P["ceramic"])])

# ================================================================ placement (game coordinates)
# rot: 0 keeps the prop front facing Blender -Y (= game +z). 180 turns it to face game -z.
# ---------------------------------------------------------------- scanned furniture instead of the block models
# (Poly Haven, CC0; each one is fitted onto the block it replaces, so plates, album and figures still sit right)
for key, model, yaw in (("sofa", "Sofa_01", 0), ("armchair", "modern_arm_chair_01", 0), ("coffee", "modern_coffee_table_01", 0), ("table", "WoodenTable_01", 0),
                        ("chair", "painted_wooden_chair_01", 0), ("nightstand", "painted_wooden_nightstand", 0), ("pendant", "modern_ceiling_lamp_01", 0),
                        ("flyerbox", "cardboard_box_01", 0)):
    L[key] = scan(model, LIB, like=L[key], yaw=yaw)
X = {k: scan(m, LIB, **kw) for k, m, kw in (
    ("sideboard", "modern_wooden_cabinet", {}), ("plant_big", "potted_plant_02", {"height": 0.75}), ("plant_small", "potted_plant_04", {"height": 0.22}),
    ("plant_landing", "potted_plant_01", {"height": 0.8}), ("frame_a", "hanging_picture_frame_02", {"wall": True, "height": 0.5}),
    ("frame_b", "hanging_picture_frame_03", {"wall": True, "height": 0.6}), ("clock", "wall_clock", {"wall": True, "height": 0.3}),
    ("books", "decorative_book_set_01", {"height": 0.24}), ("alarm", "alarm_clock_01", {"height": 0.13}))}
def top(o): return max(v.co.z for v in o.data.vertices)

place(L["table"], PG, 6.5, 5.8); place(L["pendant"], PG, 6.5, 5.8, y=1.82)
place(L["chair"], PG, 6.5, 5.12, 0, name="DiningChair_Layla"); place(L["chair"], PG, 6.5, 6.48, 180, name="DiningChair_Lisa"); place(L["chair"], PG, 7.52, 5.8, 90, name="DiningChair_Peter")
for nm, x, z in (("Layla", 6.5, 5.52), ("Lisa", 6.5, 6.08), ("Peter", 7.0, 5.8)): place(L["plate"], PG, x, z, y=0.75, name="Plate_" + nm)
place(L["mushrooms"], PG, 6.5, 5.52, y=0.765); place(L["fork"], PG, 6.66, 5.52, y=0.75)
place(L["kitchen"], PG, 7.2, 7.58, 180); place(L["pan"], PG, 5.9, 7.6, 30, y=0.94); place(L["fridge"], PG, 9.6, 4.45, 180)
place(L["phone"], PG, 7.7, 7.5, 20, y=0.925); place(L["lighter"], PG, 7.0, 7.45, y=0.925)
place(L["notebook"], PG, 6.4, 6.15, 8, y=0.75); place(L["drawing"], PG, 6.5, 5.5, -5, y=0.751, name="Drawing_Layla")
place(L["radiator"], PG, 9.84, 6.0, -90)
place(L["sofa"], PG, 7.1, 0.62, 0); place(L["coffee"], PG, 7.1, 1.95); place(L["album"], PG, 7.25, 1.95, 12, y=0.42)
place(L["armchair"], PG, 9.25, 2.6, -90); place(L["bookcase"], PG, 3.3, 3.0, 0); place(L["floorlamp"], PG, 9.45, 0.55); place(L["rug"], PG, 7.1, 2.0)
place(L["radiator"], PG, 5.0, 0.16, 0, name="Radiator_Living"); place(L["curtain"], PG, 6.0, 0.2, name="Curtain_Living_L"); place(L["curtain"], PG, 8.2, 0.2, name="Curtain_Living_R")
place(L["coatrack"], PG, 2.45, 0.14, 0); place(L["shoes"], PG, 2.62, 0.4); place(L["doormat"], PG, 1.5, 0.55)
place(L["flyerbox"], PG, 2.68, 3.3, 90); place(L["envelope"], PG, 1.45, 0.6, 17, y=0.016); place(L["flyer"], PG, 2.2, 3.35, 30, y=0.001)
# upstairs
place(L["bed_s"], PU, 8.95, 0.75, -90, UP, "Bed_Layla"); place(L["rug"], PU, 7.3, 1.7, 0, UP, "Rug_Layla")
place(L["kidchair"], PU, 5.7, 0.7, -90, UP); place(L["clothes"], PU, 5.7, 0.7, 0, UP + 0.375)
place(L["shelf"], PU, 9.82, 2.2, -90, UP + 1.4); place(L["rabbit"], PU, 9.8, 2.2, -90, UP + 1.415)
place(L["desk"], PU, 7.75, 2.68, 180, UP); place(L["schoolbook"], PU, 7.7, 2.66, 172, UP + 0.66)
place(L["shoebox"], PU, 8.5, 1.05, 4, UP); place(L["scarf"], PU, 9.3, 0.95, 0, UP + 0.5)
place(L["radiator"], PU, 7.4, 0.16, 0, UP, "Radiator_Layla"); place(L["curtain"], PU, 6.65, 0.2, 0, UP, "Curtain_Layla_L"); place(L["curtain"], PU, 8.15, 0.2, 0, UP, "Curtain_Layla_R")
place(L["bed_d"], PU, 8.85, 6.75, -90, UP, "Bed_Master"); place(L["nightstand"], PU, 9.7, 5.45, -90, UP, "Nightstand_Lisa"); place(L["nightstand"], PU, 9.7, 7.75, -90, UP, "Nightstand_Peter")
place(L["wardrobe"], PU, 5.42, 6.8, 90, UP); place(L["pendant"], PU, 4.6, 4.0, 0, UP + 1.82, "Pendant_Landing")
place(L["basin"], PU, 3.1, 0.3, 0, UP); place(L["mirror"], PU, 3.1, 0.13, 0, UP + 1.6); place(L["cup"], PU, 3.3, 0.22, 0, UP + 0.9); place(L["toothbrush"], PU, 3.3, 0.2, 0, UP + 0.905)
place(L["bath"], PU, 2.3, 2.5, 0, UP); place(L["toilet"], PU, 4.6, 0.4, 0, UP)

# dressing: things a lived-in house has (only when the scans are downloaded)
if X["sideboard"]:
    place(X["sideboard"], PG, 4.6, 3.94 - (max(v.co.y for v in X["sideboard"].data.vertices)), 180)
    if X["books"]: place(X["books"], PG, 4.25, 3.72, 180, top(X["sideboard"]))
    if X["plant_small"]: place(X["plant_small"], PG, 5.0, 3.72, 0, top(X["sideboard"]))
if X["frame_a"]: place(X["frame_a"], PG, 4.6, 3.935, 180, 1.55)
if X["frame_b"]: place(X["frame_b"], PG, 9.935, 1.5, -90, 1.55)
if X["clock"]: place(X["clock"], PG, 8.6, 4.065, 0, 2.0)
if X["plant_big"]: place(X["plant_big"], PG, 9.55, 3.6, 40)
if X["plant_landing"]: place(X["plant_landing"], PU, 9.6, 4.0, 0, UP)
if X["alarm"]: place(X["alarm"], PU, 9.7, 5.45, -90 + 25, UP + top(L["nightstand"]))
place(L["flyer"], PG, 2.68, 3.3, 100, top(L["flyerbox"]) + 0.002, name="Flyer_OnBox")

# closed cupboard under the stairs (trapkast)
House = bpy.data.collections["House_Ground"]
bm = bmesh.new()
pts = [(1.2, 0.0), (4.2, 0.0), (4.2, UP - 0.26)]   # under the staircase: foot at z 1.2, high end at z 4.2
vs = [bm.verts.new((x, -z, y)) for x in (0.12, 1.14) for z, y in pts]
bm.faces.new(vs[0:3]); bm.faces.new(vs[3:6][::-1])
for i in range(3): bm.faces.new((vs[i], vs[(i + 1) % 3], vs[3 + (i + 1) % 3], vs[3 + i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
_finish("Stair_Cupboard", bm, bpy.data.materials["M_Wall_Plaster"], House)
bpy.data.collections.remove(TMP)
LIB.hide_render = True
result = {"library": len(LIB.objects), "ground": len(PG.objects), "upper": len(PU.objects)}
