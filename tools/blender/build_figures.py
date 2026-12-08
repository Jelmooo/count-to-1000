"""Placeholder people: simple stylised figures (coat, head, hair, legs, arms), front facing -Y, origin at the feet.
They stand in for the cast until real characters (MetaHuman) exist. Exports SM_Fig_<key>.fbx."""
exec(bpy.data.texts["ctt_lib"].as_string())
import os
old = bpy.data.collections.get("Figures")
if old:
    for o in list(old.objects): bpy.data.objects.remove(o, do_unlink=True)
FIG = coll("Figures"); TMP = coll("_tmp")
skin = mat("M_Fig_Skin", 0xd9b49a, 0.7); shoe = mat("M_Fig_Shoe", 0x2a2624, 0.6)
def Cy(r, h, c, m, r2=None, segs=16):
    o = cyl("p", r, h, (0, 0, 0), m, TMP, segs=segs, r2=r2); o.data.transform(Matrix.Translation(c)); return o
def S(r, c, m, scale=(1, 1, 1)):
    o = sphere("p", r, (0, 0, 0), m, TMP, scale=scale, segs=16); o.data.transform(Matrix.Translation(c)); return o
def figure(key, h, coat, hair, legs, long_hair=False, boots=None, skirt=False):
    k = h / 1.7; cm = mat("M_Fig_%s_Coat" % key, coat, 0.85); hm = mat("M_Fig_%s_Hair" % key, hair, 0.9); lm = mat("M_Fig_%s_Legs" % key, legs, 0.9)
    bm = mat("M_Fig_%s_Boots" % key, boots, 0.5) if boots else shoe
    hip, sh, head_r = 0.86 * k, 1.42 * k, 0.105 * k + 0.012
    parts = [Cy(0.19 * k, sh - hip + (0.25 * k if skirt else 0), (0, 0, (sh + hip) / 2 - (0.125 * k if skirt else 0)), cm, r2=0.15 * k),
             S(0.17 * k, (0, 0, sh - 0.02), cm, (1.12, 0.8, 0.5)), Cy(0.045 * k, 0.1 * k, (0, 0, sh + 0.06 * k), skin),
             S(head_r, (0, 0, sh + 0.1 * k + head_r), skin, (0.92, 1.0, 1.08)),
             S(head_r * 1.06, (0, 0.012, sh + 0.1 * k + head_r * 1.18), hm, (0.95, 1.02, 0.95))]
    if long_hair: parts.append(S(head_r * 1.0, (0, 0.05 * k, sh + 0.02 * k + head_r * 0.6), hm, (0.95, 0.6, 1.5)))
    for sx in (-1, 1):
        parts += [Cy(0.065 * k, hip - 0.08 * k, (sx * 0.085 * k, 0, (hip + 0.08 * k) / 2), lm, r2=0.075 * k),
                  S(0.07 * k, (sx * 0.085 * k, -0.04 * k, 0.05 * k), bm, (0.95, 1.7, 0.75)),
                  Cy(0.05 * k, 0.56 * k, (sx * 0.225 * k, 0, sh - 0.3 * k), cm, r2=0.058 * k), S(0.045 * k, (sx * 0.225 * k, 0, sh - 0.6 * k), skin)]
    o = join("SM_Fig_" + key, parts)
    for c in list(o.users_collection): c.objects.unlink(o)
    FIG.objects.link(o); o.location = (0, 0, 0); return o
figs = [figure("girl", 1.30, 0x7a8a96, 0x3a2a20, 0x39414d, long_hair=True), figure("small", 1.08, 0xd9b23a, 0x3a2a20, 0x39414d, long_hair=True, boots=0xa83228),
        figure("peter", 1.84, 0x4a5a4e, 0x4a3a2c, 0x2e3238), figure("mother", 1.62, 0x7a6a74, 0xb8b2aa, 0x3a3640, skirt=True),
        figure("vendor", 1.76, 0x4e5a48, 0x777068, 0x34363a), figure("psych", 1.70, 0x39414d, 0x5a4030, 0x2a2c30)]
bpy.data.collections.remove(TMP)
EXP = r"C:\Users\jelme\Documents\CountToAThousand\export"
for i, o in enumerate(figs):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXP, o.name + ".fbx"), use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE')
    o.location = (-4 + i * 0.8, 3, 0)   # parked beside the house in the .blend
bpy.ops.wm.save_mainfile()
result = {"figures": [o.name for o in figs]}
