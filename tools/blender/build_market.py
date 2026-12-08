"""The market square (Day Four test, both flashbacks). Built in game coordinates (0..40 on both axes),
shifted by OFF so it sits next to the house in the same file. Library props live in Market_Library,
front facing -Y (the customer side)."""
exec(bpy.data.texts["ctt_lib"].as_string())
import random
random.seed(1000)

OFF = Vector((60.0, 0.0, 0.0))
old = bpy.data.collections.get("Market")
if old:
    for c in [old] + list(old.children_recursive):
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
    for c in list(old.children_recursive): bpy.data.collections.remove(c)
    bpy.data.collections.remove(old)
MK = coll("Market"); LIB = coll("Market_Library", MK); SQ = coll("Market_Square", MK); FA = coll("Market_Facades", MK); TMP = coll("_tmp")

P = dict(
    stone=mat("M_Paving_Stone", 0x6a6966, 0.9), joint=mat("M_Paving_Joint", 0x4d4c4a, 1.0), kerb=mat("M_Kerb", 0x8a8883, 0.85),
    table=mat("M_Stall_Table", 0x8a7a5c, 0.7), pole=mat("M_Stall_Pole", 0x9a9d98, 0.35, 1.0), white=mat("M_Awning_White", 0xe8e3d6, 0.9),
    crate=mat("M_Crate_Wood", 0xa88c5c, 0.8), orange=mat("M_Fruit_Orange", 0xe07a1e, 0.45), apple=mat("M_Fruit_Apple", 0xa83a2c, 0.35),
    pear=mat("M_Fruit_Pear", 0x9aa53e, 0.45), ice=mat("M_Ice", 0xdfe8ec, 0.2), fish=mat("M_Fish", 0x8b96a0, 0.25, 0.6),
    tray=mat("M_Tray_Plastic", 0xcfd6da, 0.4), bench=mat("M_Bench_Wood", 0x5b4a3a, 0.6), iron=mat("M_Iron_Dark", 0x2c2e31, 0.5, 0.8),
    car=mat("M_Car_Paint", 0x4e5c66, 0.3, 0.5), carglass=mat("M_Car_Glass", 0x1c2328, 0.05, 0.2), tyre=mat("M_Tyre", 0x16171a, 0.9),
    chrome=mat("M_Chrome", 0xd0d3d6, 0.15, 1.0), lamp=mat("M_Lamp_Glass", 0xfff0cf, 0.3, emit=1.5), tail=mat("M_Car_Taillight", 0x8a1f1a, 0.3),
    bark=mat("M_Bark", 0x4a3f36, 1.0), leaf=mat("M_Leaves_Autumn", 0x7a6a3a, 1.0), roof=mat("M_Roof_Tile", 0x4a3a36, 0.8),
    win=mat("M_Window_Dark", 0x26303a, 0.08, 0.3), trim=mat("M_Facade_Trim", 0xe6e1d6, 0.6), door=mat("M_Facade_Door", 0x2f4038, 0.5),
    shop=mat("M_Shopfront", 0x30363a, 0.2, 0.3), sack=mat("M_Sack", 0xb09a72, 1.0),
    awn=[mat(f"M_Awning_{n}", c, 0.9) for n, c in [("Rust", 0x9a5a3a), ("Blue", 0x4e6a7e), ("Green", 0x6a7a52), ("Red", 0x8a4a4a), ("Plum", 0x6a5a7a), ("Sand", 0x7a6a4a), ("Teal", 0x4a6a5a)]],
    brick=[mat(f"M_Brick_{i}", c, 0.9) for i, c in enumerate([0x6e4a3c, 0x7b5a48, 0x584038, 0x86705c, 0x5f4a44, 0x70564a])],
    goods=[mat(f"M_Goods_{i}", c, 0.8) for i, c in enumerate([0x9a8a5a, 0x7a8a4a, 0xb0a070, 0xc8b890, 0x7a6a8a, 0x5a6a8a, 0xd8c8a0, 0x8aa07a])],
)

def prop(name, parts):
    o = join(name, parts)
    for c in list(o.users_collection): c.objects.unlink(o)
    LIB.objects.link(o); o.location = (0, 0, 0); return o
def B(size, c, m, bevel=0.006): return box("p", size, c, m, TMP, bevel=bevel, origin=(0, 0, 0))
def Cy(r, h, c, m, axis='Z', r2=None, segs=16):
    o = cyl("p", r, h, (0, 0, 0), m, TMP, segs=segs, r2=r2, axis=axis); o.data.transform(Matrix.Translation(c)); return o
def S(r, c, m, scale=(1, 1, 1), segs=10):
    o = sphere("p", r, (0, 0, 0), m, TMP, scale=scale, segs=segs); o.data.transform(Matrix.Translation(c)); return o
def tilt(o, ang, pivot):
    o.data.transform(Matrix.Translation(pivot) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Translation(-Vector(pivot))); return o
def place(lib, col, x, z, rot=0.0, y=0.0, name=None):
    o = bpy.data.objects.new(name or lib.name.replace("SM_", ""), lib.data); col.objects.link(o)
    o.location = Vector((x, -z, y)) + OFF; o.rotation_euler = (0, 0, math.radians(rot)); return o

L = {}
# ---------------------------------------------------------------- stalls: trestle table, four poles, striped sloping awning
def stall(name, colour):
    parts = [B((3.0, 1.1, 0.04), (0, 0, 0.88), P["table"], 0.008), B((2.96, 0.02, 0.5), (0, -0.54, 0.61), colour, 0.0)]
    for sx in (-1.2, 1.2):  # trestles
        parts += [B((0.05, 0.9, 0.05), (sx, 0, 0.83), P["iron"], 0.0), B((0.05, 0.05, 0.84), (sx, -0.4, 0.42), P["iron"], 0.0), B((0.05, 0.05, 0.84), (sx, 0.4, 0.42), P["iron"], 0.0)]
    for sx in (-1.6, 1.6):
        parts += [Cy(0.022, 2.5, (sx, 0.7, 1.25), P["pole"], segs=10), Cy(0.022, 2.2, (sx, -1.3, 1.1), P["pole"], segs=10)]
        parts.append(tilt(Cy(0.018, 2.03, (sx, -0.3, 2.3), P["pole"], axis='Y', segs=8), -0.149, (sx, -0.3, 2.3)))
    n = 10; w = 3.4 / n
    for i in range(n):  # stripes, sloping down toward the customer
        m = colour if i % 2 == 0 else P["white"]; x = -1.7 + w * (i + 0.5)
        parts.append(tilt(B((w, 2.2, 0.025), (x, -0.3, 2.34), m, 0.0), -0.149, (x, -0.3, 2.34)))
        parts.append(B((w, 0.02, 0.22), (x, -1.39, 2.08), m, 0.0))
    return prop(name, parts)
for i, n in enumerate(["Rust", "Blue", "Green", "Red", "Plum", "Sand", "Teal"]):
    L["stall" + n] = stall("SM_Stall_" + n, P["awn"][i])

def crate_parts(z0=0.0):
    w, d, h, t = 0.85, 0.75, 0.14, 0.015
    return [B((w, d, t), (0, 0, z0 + t / 2), P["crate"], 0.0), B((w, t, h), (0, -d / 2 + t / 2, z0 + h / 2), P["crate"], 0.0), B((w, t, h), (0, d / 2 - t / 2, z0 + h / 2), P["crate"], 0.0),
            B((t, d, h), (-w / 2 + t / 2, 0, z0 + h / 2), P["crate"], 0.0), B((t, d, h), (w / 2 - t / 2, 0, z0 + h / 2), P["crate"], 0.0)]
L["crate"] = prop("SM_Crate_Empty", crate_parts())
def fruit_crate(name, m, r=0.052, sc=(1, 1, 0.95)):
    parts = crate_parts()
    for row in range(5):
        for c in range(7):
            parts.append(S(r, (-0.345 + c * 0.115 + random.uniform(-.008, .008), -0.25 + row * 0.125 + random.uniform(-.008, .008), 0.015 + r), m, sc))
    for row in range(4):
        for c in range(6):
            if random.random() < 0.8: parts.append(S(r, (-0.29 + c * 0.115 + random.uniform(-.01, .01), -0.19 + row * 0.125, 0.015 + r * 2.55), m, sc))
    return prop(name, parts)
L["oranges"] = fruit_crate("SM_Crate_Oranges", P["orange"])
L["apples"] = fruit_crate("SM_Crate_Apples", P["apple"], 0.047)
L["pears"] = fruit_crate("SM_Crate_Pears", P["pear"], 0.045, (0.9, 0.9, 1.25))
L["orange"] = prop("SM_Orange", [S(0.052, (0, 0, 0.052), P["orange"], segs=16)])
def fish_tray():
    parts = [B((0.8, 0.7, 0.1), (0, 0, 0.05), P["tray"], 0.01), B((0.76, 0.66, 0.03), (0, 0, 0.105), P["ice"], 0.012)]
    for i in range(8):
        x, y = -0.28 + (i % 4) * 0.19, -0.16 + (i // 4) * 0.32
        f = S(0.05, (0, 0, 0), P["fish"], (0.55, 2.6, 0.32)); f.data.transform(Matrix.Translation((x, y, 0.135)) @ Matrix.Rotation(0.35, 4, 'Z')); parts.append(f)
        t = B((0.05, 0.05, 0.008), (0, 0, 0), P["fish"], 0.0); t.data.transform(Matrix.Translation((x + 0.05, y - 0.14, 0.135)) @ Matrix.Rotation(0.35 + 0.785, 4, 'Z')); parts.append(t)
    return prop("SM_FishTray", parts)
L["fish"] = fish_tray()
for i, gm in enumerate(P["goods"]):
    L[f"goods{i}"] = prop(f"SM_GoodsTray_{i}", crate_parts() + [B((0.8, 0.7, 0.05), (0, 0, 0.12), gm, 0.02)]
        + [B((0.22, 0.3, 0.06), (-0.26 + (k % 3) * 0.26, -0.17 + (k // 3) * 0.34, 0.17), gm, 0.02) for k in range(6)])
L["sack"] = prop("SM_Sack", [S(0.24, (0, 0, 0.26), P["sack"], (1, 0.8, 1.15), 14), Cy(0.06, 0.1, (0, 0, 0.56), P["sack"], r2=0.09, segs=10)])
L["scale"] = prop("SM_Scale", [B((0.26, 0.3, 0.08), (0, 0, 0.04), P["iron"], 0.01), Cy(0.012, 0.3, (0, 0.08, 0.23), P["pole"], segs=8), Cy(0.13, 0.015, (0, -0.02, 0.1), P["chrome"], r2=0.15, segs=20), Cy(0.09, 0.03, (0, 0.08, 0.4), P["trim"], axis='Y', segs=20)])

# ---------------------------------------------------------------- street furniture
L["bench"] = prop("SM_Bench", [B((1.5, 0.11, 0.035), (0, y, 0.45), P["bench"], 0.008) for y in (-0.15, -0.02, 0.11)]
    + [tilt(B((1.5, 0.03, 0.1), (0, 0.2, z), P["bench"], 0.008), -0.12, (0, 0.2, 0.45)) for z in (0.62, 0.78)]
    + sum([[B((0.05, 0.4, 0.05), (sx, -0.02, 0.41), P["iron"], 0.0), B((0.05, 0.05, 0.41), (sx, -0.19, 0.205), P["iron"], 0.0),
            tilt(B((0.05, 0.05, 0.88), (sx, 0.17, 0.44), P["iron"], 0.0), -0.12, (sx, 0.17, 0.45))] for sx in (-0.65, 0.65)], []))
L["lamp"] = prop("SM_Lamppost", [Cy(0.09, 0.5, (0, 0, 0.25), P["iron"], r2=0.06), Cy(0.045, 3.2, (0, 0, 2.1), P["iron"], segs=12), Cy(0.07, 0.06, (0, 0, 3.72), P["iron"]),
    Cy(0.11, 0.34, (0, 0, 3.92), P["lamp"], r2=0.17, segs=8), Cy(0.2, 0.1, (0, 0, 4.14), P["iron"], r2=0.03, segs=8)])
L["lamp"] = scan("street_lamp_01", LIB, like=L["lamp"])
L["bollard"] = prop("SM_Bollard", [Cy(0.07, 0.85, (0, 0, 0.425), P["iron"], r2=0.06, segs=12), S(0.075, (0, 0, 0.87), P["iron"])])
def tree():
    parts = [Cy(0.16, 3.2, (0, 0, 1.6), P["bark"], r2=0.1, segs=10), B((1.3, 1.3, 0.02), (0, 0, 0.01), P["iron"], 0.0)]
    for i in range(7):
        a = i * 2.4; r = 0.9 * (i > 0)
        parts.append(S(1.0 + 0.25 * random.random(), (math.cos(a) * r, math.sin(a) * r, 4.1 + 0.5 * random.random() + (0.9 if i == 0 else 0)), P["leaf"], (1, 1, 0.8), 12))
    return prop("SM_Tree", parts)
L["tree"] = tree()

def car():
    pt, gl = P["car"], P["carglass"]
    parts = [B((1.72, 4.1, 0.52), (0, 0, 0.56), pt, 0.09), B((1.76, 4.14, 0.08), (0, 0, 0.3), P["iron"], 0.03),
             B((1.5, 2.1, 0.5), (0, 0.25, 1.06), pt, 0.12), B((1.54, 1.5, 0.3), (0, 0.25, 1.05), gl, 0.02),
             B((1.36, 0.02, 0.3), (0, -0.74, 1.05), gl, 0.0), B((1.36, 0.02, 0.3), (0, 1.24, 1.05), gl, 0.0)]
    for sx in (-1, 1):
        for sy in (-1.3, 1.3):
            parts += [Cy(0.31, 0.2, (sx * 0.8, sy, 0.31), P["tyre"], axis='X', segs=20), Cy(0.17, 0.21, (sx * 0.8, sy, 0.31), P["chrome"], axis='X', segs=12)]
        parts += [B((0.3, 0.03, 0.12), (sx * 0.6, -2.05, 0.66), P["lamp"], 0.01), B((0.3, 0.03, 0.1), (sx * 0.6, 2.05, 0.68), P["tail"], 0.01),
                  B((0.06, 0.1, 0.07), (sx * 0.9, -0.55, 0.86), pt, 0.015), B((0.02, 0.12, 0.025), (sx * 0.865, 0.1, 0.72), P["chrome"], 0.0), B((0.02, 0.12, 0.025), (sx * 0.865, 0.95, 0.72), P["chrome"], 0.0)]
    parts += [B((0.5, 0.02, 0.11), (0, -2.06, 0.46), P["trim"], 0.0), B((0.5, 0.02, 0.11), (0, 2.06, 0.46), P["trim"], 0.0)]
    return prop("SM_Car", parts)
L["car"] = car()

# ---------------------------------------------------------------- facades: narrow Dutch canal-house fronts, modelled facing -Y
def facade(name, w, hh, brick, kind):
    parts = [B((w - 0.04, 3.0, hh), (0, 1.5, hh / 2), brick, 0.0)]
    floors = int((hh - 3.2) // 2.9); cols = 2 if w < 3.6 else 3
    # ground floor: shopfront or door + window
    if kind % 2 == 0:
        parts += [B((w - 0.5, 0.06, 2.3), (0, -0.02, 1.35), P["shop"], 0.0), B((w - 0.3, 0.14, 0.14), (0, -0.05, 2.6), P["trim"], 0.01), B((w - 0.3, 0.12, 0.2), (0, -0.04, 0.1), P["kerb"], 0.01),
                  B((0.9, 0.08, 2.1), (w / 2 - 0.85, -0.04, 1.15), P["door"], 0.01)]
    else:
        parts += [B((1.0, 0.08, 2.2), (-w / 2 + 0.85, -0.03, 1.1), P["door"], 0.015), B((1.14, 0.1, 0.1), (-w / 2 + 0.85, -0.04, 2.27), P["trim"], 0.01),
                  B((1.2, 0.06, 1.6), (w / 2 - 1.0, -0.02, 1.6), P["win"], 0.0), B((1.34, 0.1, 0.08), (w / 2 - 1.0, -0.04, 0.78), P["trim"], 0.01),
                  B((1.2, 0.3, 0.16), (-w / 2 + 0.85, -0.15, 0.08), P["kerb"], 0.01)]
    for f in range(floors):
        z = 3.2 + f * 2.9 + 1.0
        for c in range(cols):
            x = (c - (cols - 1) / 2) * (w - 0.9) / cols * 1.15
            parts += [B((0.72, 0.06, 1.7), (x, -0.02, z), P["win"], 0.0), B((0.84, 0.1, 0.07), (x, -0.04, z - 0.88), P["trim"], 0.01),
                      B((0.84, 0.08, 0.1), (x, -0.03, z + 0.9), P["trim"], 0.0), B((0.74, 0.075, 0.035), (x, -0.03, z + 0.1), P["trim"], 0.0)]
    # gable
    if kind % 3 == 0:    # step gable
        for s in range(3): parts.append(B((w - 0.04 - (s + 1) * 0.8, 0.5, 0.6), (0, 0.25, hh + 0.3 + s * 0.6), brick, 0.0))
        parts.append(B((0.5, 0.52, 0.12), (0, 0.25, hh + 1.86), P["trim"], 0.0))
    elif kind % 3 == 1:  # cornice with pitched roof behind
        parts += [B((w + 0.06, 0.3, 0.3), (0, 0.05, hh - 0.15), P["trim"], 0.02)]
        r = B((w - 0.04, 3.2, 0.14), (0, 1.5, hh + 0.75), P["roof"], 0.0); tilt(r, 0.5, (0, 1.5, hh + 0.75)); parts.append(r)
    else:                # neck gable
        parts += [B((1.4, 0.5, 1.5), (0, 0.25, hh + 0.75), brick, 0.0), B((1.6, 0.54, 0.14), (0, 0.25, hh + 1.55), P["trim"], 0.01),
                  B((0.5, 0.06, 0.8), (0, -0.02, hh + 0.7), P["win"], 0.0), B((w - 0.04, 0.3, 0.2), (0, 0.1, hh - 0.1), P["trim"], 0.01)]
    return prop(name, parts)

FL = []
for i in range(6):
    for wv, tag in ((3.3, "A"), (3.3, "B")):
        hh = 8.0 + ((i * 37 + (5 if tag == "B" else 0)) % 5) * 0.9
        FL.append(facade(f"SM_Facade_{i}{tag}", wv, hh, P["brick"][i], i + (1 if tag == "B" else 0)))
for i in range(12):
    c = 1 + i * 3.4
    place(FL[i], FA, c, 2.0, 0)                 # north row (game z small), fronts face +z
    place(FL[(i + 5) % 12], FA, c, 38.0, 180)   # south row
    place(FL[(i + 3) % 12], FA, 2.0, c, 90)    # west row
    place(FL[(i + 8) % 12], FA, 38.0, c, -90)    # east row

# ---------------------------------------------------------------- the square itself
box("Market_Ground", (44, 44, 0.1), Vector((20, -20, -0.05)) + OFF, P["stone"], SQ)
for i in range(18):
    box("Paving_Joint", (36, 0.04, 0.004), Vector((20, -(3 + i * 2), 0.002)) + OFF, P["joint"], SQ)
    box("Paving_Joint", (0.04, 36, 0.004), Vector((3 + i * 2, -20, 0.002)) + OFF, P["joint"], SQ)
join("Market_Paving", [o for o in SQ.objects if o.name.startswith("Paving_Joint")])
for nm, sz, c in (("N", (36, 0.5, 0.12), (20, -2.25, 0.06)), ("S", (36, 0.5, 0.12), (20, -37.75, 0.06)), ("W", (0.5, 36, 0.12), (2.25, -20, 0.06)), ("E", (0.5, 36, 0.12), (37.75, -20, 0.06))):
    box("Market_Kerb_" + nm, sz, Vector(c) + OFF, P["kerb"], SQ, bevel=0.02)

def put_stall(key, x, z, goods, n=3, tag=None):
    place(L[key], SQ, x, z, 0, name=tag or None)
    for i, gk in enumerate(goods):
        place(L[gk], SQ, x - (len(goods) - 1) * 0.5 + i * 1.0, z, 0, 0.9)

# the fruit stall (Day Four test and flashbacks): oranges in the middle
put_stall("stallRust", 20, 14, ["pears", "oranges", "apples"], tag="Stall_Fruit")
place(L["crate"], SQ, 21.9, 14.2, 20); place(L["crate"], SQ, 21.9, 14.2, 20, 0.14); place(L["oranges"], SQ, 18.1, 14.3, -12)
place(L["scale"], SQ, 21.2, 13.75, 0, 0.9)
place(L["bench"], SQ, 22.6, 16.4, 180, name="Bench_Fruit")
# the fish stall and the bench where she was found
put_stall("stallBlue", 9, 21, ["fish", "fish", "fish"], tag="Stall_Fish")
place(L["bench"], SQ, 9, 23.6, 180, name="Bench_Fish")
for key, x, z, goods in (("stallGreen", 14, 9, ["goods0", "goods1", "goods2"]), ("stallRed", 27, 9, ["goods3", "goods0"]), ("stallPlum", 28, 21, ["goods4", "goods5", "goods2"]),
                         ("stallSand", 15, 29, ["goods6", "goods3"]), ("stallTeal", 24, 30, ["goods7"])):
    put_stall(key, x, z, goods)
for x, z in ((13.0, 8.3), (28.4, 8.4), (29.6, 20.4), (16.4, 28.3), (25.2, 29.3), (26.4, 9.4)):
    place(L["sack"], SQ, x, z, random.uniform(0, 360))
for x, z in ((6, 6), (34, 6), (6, 34), (34, 34), (20, 4.2), (20, 35.8), (4.2, 20), (35.8, 20)):
    place(L["lamp"], SQ, x, z)
for x, z in ((6.5, 12), (6.5, 30), (33.5, 12), (20, 20), (12, 35)):
    place(L["tree"], SQ, x, z, random.uniform(0, 360))
for i in range(5):
    place(L["bollard"], SQ, 30.6, 28.6 + i * 1.2)
place(L["car"], SQ, 33, 31, 0, name="Car")

bpy.data.collections.remove(TMP)
LIB.hide_render = True
result = {"library": len(LIB.objects), "square": len(SQ.objects), "facades": len(FA.objects)}
