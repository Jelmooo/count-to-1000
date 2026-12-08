"""Save the .blend and export everything for Unreal: one FBX per library prop (at its own origin),
plus assembled groups (house floors, placed props, market), the interior doors and a manifest.json
(door hinges, lamp positions, material values) that tools/unreal/build_level.py reads. Unreal import: scale 1.0, 'Convert Scene' on, combine meshes off."""
import bpy, os
ROOT = r"C:\Users\jelme\Documents\CountToAThousand"
EXP = os.path.join(ROOT, "export"); os.makedirs(os.path.join(EXP, "props"), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blender", "CountToAThousand.blend"))

def export(path, objs):
    vl = bpy.context.view_layer
    hidden = [(c, c.hide_viewport) for c in bpy.data.collections]
    for c in bpy.data.collections: c.hide_viewport = False
    bpy.ops.object.select_all(action='DESELECT')
    objs = [o for o in objs if o.type == 'MESH' and o.name in vl.objects]
    for o in objs: o.select_set(True)
    if objs:
        vl.objects.active = objs[0]
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                                 axis_forward='-Y', axis_up='Z', mesh_smooth_type='FACE', use_mesh_modifiers=True, bake_space_transform=False)
    for c, h in hidden: c.hide_viewport = h
    return len(objs)

n = {}
for lib in ("Props_Library", "Market_Library"):
    for o in bpy.data.collections[lib].objects:
        export(os.path.join(EXP, "props", o.name + ".fbx"), [o])
    n[lib] = len(bpy.data.collections[lib].objects)
# Assembled groups for the Unreal level (imported combined, pivot at the world origin). Interior door leaves are
# exported on their own with the hinge at the origin, so the level can swing them.
import json
from mathutils import Vector
C = bpy.data.collections
def is_door(o): return o.name.startswith("Door_") and not o.name.startswith("Door_Front")
groups = {
    "House_Ground": [o for o in C["House_Ground"].objects if not is_door(o)],
    "House_Upper": [o for o in C["House_Upper"].objects if not is_door(o)],
    "House_Ceilings": list(C["House_Ceilings"].objects),
    "Props_Ground": list(C["Props_Ground"].objects), "Props_Upper": list(C["Props_Upper"].objects),
    "Market": [o for c in ("Market_Square", "Market_Facades") for o in C[c].objects],
}
for name, objs in groups.items():
    n[name] = export(os.path.join(EXP, name + ".fbx"), objs)

manifest = {"doors": [], "lamps": [], "materials": {}}
for o in list(bpy.data.objects):
    if is_door(o) and not o.name.endswith("_Handle"):
        parts = [o] + [h for h in bpy.data.objects if h.name == o.name + "_Handle"]
        loc = o.location.copy(); moved = [(p, p.location.copy()) for p in parts]
        for p in parts: p.location = p.location - loc
        export(os.path.join(EXP, "SM_" + o.name + ".fbx"), parts)
        for p, l in moved: p.location = l
        manifest["doors"].append({"name": o.name, "loc": list(loc)})
for cn in ("Props_Ground", "Props_Upper", "Market_Square"):
    for o in C[cn].objects:
        if "Lamp" in o.data.name:
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo, hi = min(v.z for v in bb), max(v.z for v in bb); cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8
            kind = "pendant" if "Pendant" in o.data.name else ("street" if "Lamppost" in o.data.name else "stand")
            z = lo - 0.12 if kind == "pendant" else (hi - 0.35 if kind == "street" else hi + 0.06)
            manifest["lamps"].append({"name": o.name, "kind": kind, "loc": [cx, cy, z]})
for m in bpy.data.materials:
    b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
    if not b: continue
    manifest["materials"][m.name] = {"color": list(b.inputs["Base Color"].default_value)[:3], "rough": b.inputs["Roughness"].default_value,
        "metal": b.inputs["Metallic"].default_value, "emit": b.inputs["Emission Strength"].default_value, "alpha": b.inputs["Alpha"].default_value}
    maps = {k[3:]: m[k] for k in m.keys() if k.startswith("ph_")}   # scanned models bring their own texture files
    if maps: manifest["materials"][m.name]["maps"] = maps
json.dump(manifest, open(os.path.join(EXP, "manifest.json"), "w"), indent=1)
n["doors"] = len(manifest["doors"]); n["lamps"] = len(manifest["lamps"]); n["materials"] = len(manifest["materials"])
result = n
