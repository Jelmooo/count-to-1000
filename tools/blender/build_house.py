"""Builds the terraced house shell: two storeys, real staircase, openings, frames, skirting."""
exec(bpy.data.texts["ctt_lib"].as_string())

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
for blk in (bpy.data.meshes, bpy.data.materials):
    for d in list(blk):
        if d.users == 0: blk.remove(d)

M = dict(
    wall=mat("M_Wall_Plaster", 0xe6e1d6, 0.92), wall_k=mat("M_Wall_Kitchen", 0xdfe3e0, 0.9), wall_c=mat("M_Wall_ChildRoom", 0xdcd6dc, 0.92),
    ext=mat("M_Brick_Exterior", 0x8a5a44, 0.95), floor=mat("M_Floor_Oak", 0xb08f68, 0.55), tile=mat("M_Floor_Tile", 0xb9bcba, 0.35),
    carpet=mat("M_Floor_Carpet", 0x9a938c, 1.0), ceil=mat("M_Ceiling", 0xf2f0ea, 0.95), trim=mat("M_Trim_White", 0xf4f2ec, 0.45),
    glass=mat("M_Glass", 0xcfe0e8, 0.05, alpha=0.25), stair=mat("M_Stair_Oak", 0x9a7a55, 0.5), door=mat("M_Door_White", 0xefece4, 0.5),
    front=mat("M_Door_Front", 0x2f4a40, 0.4), metal=mat("M_Metal_Brushed", 0xb9bcc0, 0.35, 1.0),
)
House = coll("House"); G = coll("House_Ground", House); U = coll("House_Upper", House); C = coll("House_Ceilings", House)
DOOR = (0, 2.1)

# ---------------- floors and ceilings
box("Floor_Hall_Living", (10, 4, 0.1), (5, -2, -0.05), M["floor"], G)
box("Floor_Hall_Back", (3, 4, 0.1), (1.5, -6, -0.05), M["floor"], G)
box("Floor_Kitchen", (7, 4, 0.1), (6.5, -6, -0.05), M["tile"], G)
# slab between storeys, with the stair void (game x 0..1.15, z 1.6..4.2): the stairs start by the front door
# and climb towards the back, arriving on the landing. The void starts early enough for a 1.7 m body
# that is already a few steps up (the walk test in the Unreal runtime checks this).
box("Slab_A", (10, 1.6, SLAB), (5, -0.8, H + SLAB / 2), M["ceil"], C)
box("Slab_B", (8.85, 2.6, SLAB), (1.15 + 8.85 / 2, -2.9, H + SLAB / 2), M["ceil"], C)
box("Slab_C", (10, 3.8, SLAB), (5, -6.1, H + SLAB / 2), M["ceil"], C)
# upper floor finish leaves that same void open, or nobody gets up the stairs
box("Floor_Up_Front_Closet", (1.15, 1.6, 0.02), (0.575, -0.8, UP + 0.01), M["carpet"], U)
box("Floor_Up_Front", (8.85, 3, 0.02), (1.15 + 8.85 / 2, -1.5, UP + 0.01), M["carpet"], U)
box("Floor_Up_Landing", (8.85, 1.2, 0.02), (1.15 + 8.85 / 2, -3.6, UP + 0.01), M["carpet"], U)
box("Floor_Up_Landing_Top", (10, 0.8, 0.02), (5, -4.6, UP + 0.01), M["carpet"], U)
box("Floor_Up_Back", (10, 3, 0.02), (5, -6.5, UP + 0.01), M["carpet"], U)
box("Floor_Up_Bath", (3.4, 2.9, 0.025), (3.25, -1.5, UP + 0.0125), M["tile"], U)
box("Ceiling_Upper", (10, 8, 0.1), (5, -4, UP + H + 0.05), M["ceil"], C)

# ---------------- ground floor walls (game coordinates)
EXT = 0.24
wall("Wall_G_Front", 'x', 0, -0.12, 10.12, 0, M["wall"], G, [(1.0, 2.0, 0, 2.45), (6.2, 8.0, 0.9, 2.2)], EXT)
wall("Wall_G_Back", 'x', 8, -0.12, 10.12, 0, M["wall_k"], G, [(3.6, 4.5, 0, 2.1)], EXT)
wall("Wall_G_Left", 'z', 0, 0, 8, 0, M["wall"], G, [], EXT)
wall("Wall_G_Right", 'z', 10, 0, 8, 0, M["wall"], G, [(5.25, 6.75, 1.0, 2.2)], EXT)
wall("Wall_G_Hall", 'z', 3, 0.12, 7.88, 0, M["wall"], G, [(1.0, 2.2, *DOOR), (5.0, 6.2, *DOOR)])
wall("Wall_G_Mid", 'x', 4, 3.06, 9.88, 0, M["wall"], G, [(6.0, 7.5, 0, 2.2)])
# ---------------- upper floor walls
wall("Wall_U_Front", 'x', 0, -0.12, 10.12, UP, M["wall"], U, [(2.5, 3.3, 1.3, 2.1), (6.8, 8.0, 1.0, 2.2)], EXT)
wall("Wall_U_Back", 'x', 8, -0.12, 10.12, UP, M["wall"], U, [(2.4, 3.6, 1.0, 2.2)], EXT)
wall("Wall_U_Left", 'z', 0, 0, 8, UP, M["wall"], U, [(3.6, 4.6, 1.2, 2.2)], EXT)
wall("Wall_U_Right", 'z', 10, 0, 8, UP, M["wall"], U, [(6.3, 7.5, 1.0, 2.2)], EXT)
wall("Wall_U_FrontRooms", 'x', 3, 1.21, 9.88, UP, M["wall"], U, [(3.0, 3.95, *DOOR), (6.0, 6.95, *DOOR)])
wall("Wall_U_BackRooms", 'x', 5, 0.12, 9.88, UP, M["wall"], U, [(3.0, 3.95, *DOOR), (6.0, 6.95, *DOOR)])
wall("Wall_U_Bath_Layla", 'z', 5, 0.12, 2.94, UP, M["wall_c"], U)
wall("Wall_U_Bath_Left", 'z', 1.5, 0.12, 2.94, UP, M["wall"], U)
wall("Wall_U_Study_Master", 'z', 5, 5.06, 7.88, UP, M["wall"], U)
wall("Wall_U_Stairwell", 'z', 1.15, 5.06, 7.88, UP, M["wall"], U)
wall("Wall_U_StairHead", 'z', 1.15, 0.12, 3.06, UP, M["wall"], U)      # side of the stairwell, upstairs
wall("Wall_U_StairCloset", 'x', 1.6, 0.12, 1.09, UP, M["wall"], U)    # closes the stairwell towards the front

# ---------------- frames, doors, windows
T = M["trim"]
frame("Frame_G_Living", 'z', 3, 1.0, 2.2, 0, 2.1, 0, T, G)
frame("Frame_G_Kitchen", 'z', 3, 5.0, 6.2, 0, 2.1, 0, T, G)
frame("Frame_G_Arch", 'x', 4, 6.0, 7.5, 0, 2.2, 0, T, G)
frame("Frame_G_FrontDoor", 'x', 0, 1.0, 2.0, 0, 2.45, 0, T, G, depth=0.28)
box("FrontDoor_Transom", (0.93, 0.012, 0.3), (1.5, 0, 2.27), M["glass"], G)
box("FrontDoor_TransomBar", (0.93, 0.06, 0.05), (1.5, 0, 2.1), T, G)
fd = box("Door_Front", (0.93, 0.05, 2.07), (1.5, -0.02, 1.035), M["front"], G, bevel=0.004, origin=(1.035, -0.02, 0))
box("Door_Front_Letterbox", (0.26, 0.012, 0.045), (1.5, -0.05, 0.95), M["metal"], G)
frame("Frame_G_BackDoor", 'x', 8, 3.6, 4.5, 0, 2.1, 0, T, G, depth=0.28, glass=M["glass"])
frame("Window_G_Living", 'x', 0, 6.2, 8.0, 0.9, 2.2, 0, T, G, depth=0.26, glass=M["glass"])
box("Sill_G_Living", (1.9, 0.2, 0.03), (7.1, -0.2, 0.885), T, G)
frame("Window_G_Kitchen", 'z', 10, 5.25, 6.75, 1.0, 2.2, 0, T, G, depth=0.26, glass=M["glass"])
for nm, ax, c, s, e, lo, hi in [("Window_U_Bath", 'x', 0, 2.5, 3.3, 1.3, 2.1), ("Window_U_Layla", 'x', 0, 6.8, 8.0, 1.0, 2.2), ("Window_U_Study", 'x', 8, 2.4, 3.6, 1.0, 2.2),
                                 ("Window_U_Stairs", 'z', 0, 3.6, 4.6, 1.2, 2.2), ("Window_U_Master", 'z', 10, 6.3, 7.5, 1.0, 2.2)]:
    frame(nm, ax, c, s, e, lo, hi, UP, T, U, depth=0.26, glass=M["glass"])
box("Sill_U_Layla", (1.3, 0.2, 0.03), (7.4, -0.2, UP + 0.985), T, U)
for nm, c, s in [("Bath", 3, 3.0), ("Layla", 3, 6.0), ("Study", 5, 3.0), ("Master", 5, 6.0)]:
    frame("Frame_U_" + nm, 'x', c, s, s + 0.95, 0, 2.1, UP, T, U)
    # door leaf, origin on the hinge so it can swing in engine
    d = box("Door_" + nm, (0.88, 0.04, 2.04), (s + 0.475, -c, UP + 1.02), M["door"], U, bevel=0.003, origin=(s + 0.035, -c, UP))
    box("Door_" + nm + "_Handle", (0.12, 0.09, 0.02), (s + 0.83, -c, UP + 1.02), M["metal"], U).parent = d
    for ch in d.children: ch.matrix_parent_inverse = d.matrix_world.inverted()

# ---------------- staircase along the left wall: foot at game z=FOOT near the front door, top at z=TOP on the landing
N = 13; rise = UP / N; FOOT = 1.2; TOP = 4.2; RUN = TOP - FOOT; tread = RUN / (N - 1)
for i in range(N - 1):
    z = FOOT + tread * (i + 0.5)
    box(f"Stair_Tread_{i+1:02d}", (1.05, tread + 0.03, 0.04), (0.645, -z, rise * (i + 1) - 0.02), M["stair"], G, bevel=0.004)
    box(f"Stair_Riser_{i+1:02d}", (1.05, 0.02, rise - 0.04), (0.645, -(FOOT + tread * i) - 0.01, rise * i + (rise - 0.04) / 2), T, G)
# stringer and balustrade
ang = math.atan2(UP - rise, RUN); MIDZ = (FOOT + TOP) / 2; LEN = math.hypot(RUN, UP - rise) + 0.25
s1 = box("Stair_Stringer", (0.04, LEN, 0.3), (1.17, -MIDZ, UP / 2 - 0.12), T, G); s1.rotation_euler = (-ang, 0, 0)
r1 = box("Stair_Handrail", (0.05, LEN, 0.05), (1.17, -MIDZ, UP / 2 + 0.85), M["stair"], G, bevel=0.01); r1.rotation_euler = (-ang, 0, 0)
for i in range(0, N - 1):
    z = FOOT + tread * (i + 0.5)
    box(f"Stair_Baluster_{i+1:02d}", (0.025, 0.025, 0.9), (1.17, -z, rise * (i + 1) + 0.43), T, G)
box("Stair_Newel", (0.09, 0.09, 1.1), (1.17, -(FOOT - 0.05), 0.55), M["stair"], G, bevel=0.008)
# upstairs guard along the void
box("Landing_Guard_Rail", (0.05, TOP - 3.06, 0.05), (1.17, -(3.06 + TOP) / 2, UP + 0.95), M["stair"], U, bevel=0.01)
for i in range(7): box(f"Landing_Baluster_{i+1:02d}", (0.025, 0.025, 0.93), (1.17, -3.14 - i * 0.16, UP + 0.465), T, U)
box("Landing_Newel", (0.09, 0.09, 1.05), (1.17, -TOP, UP + 0.525), M["stair"], U, bevel=0.008)

# ---------------- skirting boards along interior faces (simple strips)
def skirt(nm, ax, c, a, b, z0, side, col):
    off = side * (0.06 + 0.006)
    if ax == 'x': box(nm, (b - a, 0.012, 0.08), ((a + b) / 2, -c - off, z0 + 0.04), T, col)
    else: box(nm, (0.012, b - a, 0.08), (c + off, -(a + b) / 2, z0 + 0.04), T, col)
for nm, ax, c, a, b, side in [("L1", 'x', 4, 3.06, 6.0, 1), ("L2", 'x', 4, 7.5, 9.94, 1), ("L3", 'x', 4, 3.06, 6.0, -1), ("L4", 'x', 4, 7.5, 9.94, -1),
                              ("H1", 'z', 3, 0.12, 1.0, 1), ("H2", 'z', 3, 2.2, 5.0, 1), ("H3", 'z', 3, 6.2, 7.88, 1), ("H4", 'z', 3, 0.12, 1.0, -1), ("H5", 'z', 3, 2.2, 5.0, -1), ("H6", 'z', 3, 6.2, 7.88, -1)]:
    skirt("Skirting_G_" + nm, ax, c, a, b, 0, side, G)
for nm, ax, c, a, b, side in [("C1", 'x', 3, 1.21, 3.0, -1), ("C2", 'x', 3, 3.95, 6.0, -1), ("C3", 'x', 3, 6.95, 9.88, -1), ("C4", 'x', 5, 1.21, 3.0, 1), ("C5", 'x', 5, 3.95, 6.0, 1), ("C6", 'x', 5, 6.95, 9.88, 1),
                              ("R1", 'x', 3, 6.95, 9.88, 1), ("R2", 'x', 3, 5.06, 6.0, 1), ("R3", 'z', 5, 0.12, 2.94, 1)]:
    skirt("Skirting_U_" + nm, ax, c, a, b, UP, side, U)

# light switch on the landing, by Layla's door (the last interaction of the game)
box("LightSwitch_Plate", (0.085, 0.012, 0.085), (5.55, -4.93, UP + 1.2), T, U, bevel=0.004)
box("LightSwitch_Rocker", (0.03, 0.012, 0.045), (5.55, -4.92, UP + 1.2), M["door"], U, bevel=0.003)

result = {"objects": len(bpy.data.objects), "materials": len(bpy.data.materials)}
